"""Shared tools for authoring NA front bumpers as one sculpted skin with real openings.

The skin is a sheet in (station along the stock plan curve, height), standing offset(s, z) inches
outside that curve. Openings cut through it: walls run straight back from their rims to a dark
floor. Lengths are inches: X spans the car, +Y is forward, Z is up.
"""
import bmesh
import bpy
import numpy as np
from mathutils import Vector
from mathutils.geometry import delaunay_2d_cdt

from kit_panels import (
    FRONT_ARCH, FRONT_TOP_Z, Edge, add_mesh, backing, clone_stock, gaussian_smooth, inside, reference, resample, rolled_edge, rounded_loop, smoothstep, station_at,
    surface_frame, triangulate,
)

NOSE_EDGE = Edge(radius=.13, clearance=.1)
NOSE_SPACING = (.44, .22)
# Columns of points are this many times further apart where the skin is plain, as (station, factor).
NOSE_COLUMNS = [(0, 2), (9, 2), (11, 1), (31, 1), (36, 1.4), (80, 1.4)]
OUTER_RETURN = 1.5
OPENING_ROLL = .001
# Rows of points either side of a crease, and how close other points may come to them.
CREASE_ROWS, CREASE_CLEARANCE, ROW_CLEARANCE = (-.05, .05, -.13, .13, -.25, .25, -.4, .4, -.55, .55), .12, .07


def smooth_table(rows, columns, table, softness):
    """A function (row, column) running smoothly through a table, by cubic B-spline. Both axes rise."""
    steps = np.array(softness) / 2
    grids = [np.arange(axis[0] - 3, axis[-1] + 3, step) for axis, step in zip((rows, columns), steps)]
    dense = np.array([np.interp(grids[1], columns, row) for row in np.asarray(table, dtype=float)])
    dense = np.array([np.interp(grids[0], rows, column) for column in dense.T]).T
    dense = gaussian_smooth(gaussian_smooth(dense, 2, False).T, 2, False).T

    def value(row, column):
        cells, weights = [], []
        for at, grid, step in zip((row, column), grids, steps):
            position = np.clip((at - grid[0]) / step, 1, len(grid) - 3.001)
            cell = position.astype(int)
            f = position - cell
            cells.append(cell)
            weights.append([(1 - f) ** 3 / 6, (3 * f ** 3 - 6 * f ** 2 + 4) / 6, (-3 * f ** 3 + 3 * f ** 2 + 3 * f + 1) / 6, f ** 3 / 6])
        return sum(weights[0][i] * weights[1][j] * dense[cells[0] + i - 1, cells[1] + j - 1] for i in range(4) for j in range(4))
    return value


def along(points, softness=1.5):
    """A smooth even curve through (station, value) points, by distance from the centreline."""
    stations, values = np.array(points, dtype=float).T
    grid = np.arange(-60, 60.01, .1)
    smooth = gaussian_smooth(np.interp(np.abs(grid), stations, values), softness / .1, False)
    return lambda s: np.interp(np.abs(s), grid, smooth)


def moved_out(plan, offset, front=True):
    """The stock plan curve, at the front or rear, moved outwards by offset(station, z)."""
    def surface(s, z):
        point, normal = plan(s)
        flat = point + normal * offset(s, z)[:, None]
        return np.stack([-flat[:, 0] if front else flat[:, 0], flat[:, 1], z], axis=1)
    return surface


def mirrored(loop):
    return (loop * (-1, 1))[::-1]


def both_sides(loop):
    return [loop, mirrored(loop)]


class ColumnSpacing:
    """Sheet columns spread apart where a panel is plain, so its openings can afford more points."""

    def __init__(self, factors):
        stations, factor = np.array(factors).T
        self.true = np.linspace(-stations[-1], stations[-1], 8001)
        density = 1 / np.interp(np.abs(self.true), stations, factor)
        packed = np.concatenate([[0], np.cumsum((density[1:] + density[:-1]) / 2 * np.diff(self.true))])
        self.packed = packed - packed[-1] / 2

    def loop(self, points):
        return np.stack([np.interp(points[:, 0], self.true, self.packed), points[:, 1]], axis=1)

    def surface(self, surface):
        return lambda u, z: surface(np.interp(u, self.packed, self.true), z)


def creased_sheet(outline, holes, creases, rings, spacing, clearance):
    """Like triangulate(), with rows of points following each crease and further `rings` of points as given."""
    points, triangles = triangulate(outline, holes, spacing, clearance)
    border = sum(map(len, (outline, *holes)))
    rows = list(rings)
    for crease in creases:
        slope = np.gradient(crease, axis=0)
        across = np.stack([-slope[:, 1], slope[:, 0]], axis=1) / np.linalg.norm(slope, axis=1, keepdims=True)
        rows += [crease + across * step for step in CREASE_ROWS]
    loops = points[:border]
    near, runs = np.empty((0, 2)), []
    for row in rows:
        kept = inside(row, outline)
        for hole in holes:
            kept &= ~inside(row, hole)
        kept &= np.array([np.min(np.linalg.norm(loops - point, axis=1)) > clearance for point in row], dtype=bool)
        if len(near):
            kept &= np.array([np.min(np.linalg.norm(near - point, axis=1)) > ROW_CLEARANCE for point in row], dtype=bool)
        # Neighbours along a row are tied together, so that the triangles never cut across it.
        kept = np.nonzero(kept)[0]
        runs += [(len(near) + i, len(near) + i + 1) for i in np.nonzero(np.diff(kept) == 1)[0]]
        near = np.vstack([near, row[kept]])
    grid = points[border:]
    grid = grid[[np.min(np.linalg.norm(near - point, axis=1)) > CREASE_CLEARANCE for point in grid]]
    points = np.vstack([loops, near, grid])
    edges, start = [], 0
    for loop in (outline, *holes):
        edges += [(start + i, start + (i + 1) % len(loop)) for i in range(len(loop))]
        start += len(loop)
    edges += [(border + i, border + j) for i, j in runs]
    placed, _, faces, origins, _, _ = delaunay_2d_cdt([Vector(point) for point in points], edges, [], 0, 1e-6)
    # Rows of two creases may cross: the points made there are new.
    crossings = [i for i, origin in enumerate(origins) if not origin]
    numbers = {i: len(points) + k for k, i in enumerate(crossings)} | {i: origin[0] for i, origin in enumerate(origins) if origin}
    points = np.vstack([points, *(np.array(placed[i])[None] for i in crossings)])
    triangles = np.array([[numbers[i] for i in face] for face in faces])
    centers = points[triangles].mean(axis=1)
    kept = inside(centers, outline)
    for hole in holes:
        kept &= ~inside(centers, hole)
    return points, triangles[kept]


def nose_skin(name, collection, surface, outline, openings, material, flush=None, creases=(), rings=(), columns=NOSE_COLUMNS,
              spacing=NOSE_SPACING, edge=NOSE_EDGE):
    """The painted skin, rolled at its outer edge and openings.

    `flush` marks outline points that meet the stock nose, where the skin runs on without a rolled edge.
    """
    packing = ColumnSpacing(columns)
    packed = packing.surface(surface)
    loops = [packing.loop(loop) for loop in (outline, *openings)]
    if len(creases) or len(rings):
        sheet, triangles = creased_sheet(loops[0], loops[1:], [packing.loop(crease) for crease in creases],
                                         [packing.loop(ring) for ring in rings], spacing, edge.clearance)
    else:
        sheet, triangles = triangulate(loops[0], loops[1:], spacing, edge.clearance)
    positions, normals, _, _ = surface_frame(packed, sheet)
    all_positions, all_normals, faces = [positions], [normals], triangles.tolist()
    total, start = len(sheet), 0
    for index, loop in enumerate(loops):
        order = np.arange(len(loop)) if index == 0 else np.arange(len(loop))[::-1]
        plain = flush if index == 0 and flush is not None else np.zeros(len(loop), dtype=bool)
        previous = start + order
        for ring_positions, ring_normals in rolled_edge(loop[order], packed, OUTER_RETURN if index == 0 else OPENING_ROLL, edge):
            ring = total + np.arange(len(loop))
            total += len(loop)
            all_positions.append(ring_positions)
            all_normals.append(ring_normals)
            following = np.roll(np.arange(len(loop)), -1)
            faces += [(previous[i], ring[i], ring[j], previous[j]) for i, j in enumerate(following) if not (plain[i] or plain[j])]
            previous = ring
        start += len(loop)
    add_mesh(name, collection, np.vstack(all_positions), np.vstack(all_normals), faces, material)


def tunnel(name, collection, surface, opening, painted_depth, back, materials, edge=NOSE_EDGE):
    """Behind an opening: painted walls `painted_depth(s, z)` deep, then dark ones to the floor `back` outside the plan."""
    behind = opening[::-1]
    rim = rolled_edge(behind, surface, 0, edge)[-1][0]
    count = len(rim)
    painted = rim - np.stack([0 * rim[:, 0], painted_depth(behind[:, 0], behind[:, 1]), 0 * rim[:, 0]], axis=1)
    floor = back(behind[:, 0], behind[:, 1])
    floor = np.stack([floor[:, 0], np.minimum(floor[:, 1], painted[:, 1] - .05), floor[:, 2]], axis=1)
    tangent = np.roll(rim, -1, axis=0) - np.roll(rim, 1, axis=0)
    normals = np.cross((0, 1, 0), tangent)
    normals /= np.linalg.norm(normals, axis=1, keepdims=True)
    # The walls are seen from inside the opening.
    normals *= np.sign(np.sum(normals * (rim.mean(axis=0) - rim)))
    faces = [(i, (i + 1) % count, count + (i + 1) % count, count + i) for i in range(count)]
    corners = [np.vstack([rim, painted])[list(face[:3])] for face in faces]
    if sum(np.cross(b - a, c - a) @ normals[i] for i, (a, b, c) in enumerate(corners)) < 0:
        faces = [face[::-1] for face in faces]
    for part, material, rings in (('Wall', materials['paint'], [rim, painted]), ('Tunnel', materials['backing'], [painted, floor])):
        add_mesh(f'{collection.name}_{name}_{part}', collection, np.vstack(rings), np.vstack([normals, normals]), faces, material)
    backing(f'{collection.name}_{name}', collection, back, opening, 0, materials)


def ellipse(center, half_width, half_height, spacing=.2, power=2.0):
    turn = np.linspace(0, 2 * np.pi, 361)[:-1]
    x, y = np.cos(turn), np.sin(turn)
    loop = np.stack([half_width * np.sign(x) * np.abs(x) ** (2 / power), half_height * np.sign(y) * np.abs(y) ** (2 / power)], axis=1)
    return rounded_loop(loop + center, .05, spacing)


def dimple(s, z, center, radii, power=2.0):
    """1 at an ellipse's centre, 0 outside it, with soft shoulders."""
    reach = (np.abs((np.abs(s) - center[0]) / radii[0]) ** power + np.abs((z - center[1]) / radii[1]) ** power) ** (1 / power)
    return 1 - smoothstep(reach)


def lower_outline(plan, lower_edge, end_z, points=120):
    """The skin below the stock groove: a lower edge, both wheel arches and the level top."""
    arch_z, arch_y = zip(*FRONT_ARCH)
    # The deepest noses hang lower than the traced arch, which carries on straight down.
    heights = np.linspace(end_z, FRONT_TOP_Z, 34)
    ends = [(station_at(plan, 1, np.interp(z, arch_z, arch_y)), z) for z in heights]
    reach = ends[0][0]
    bottom = [(s, float(lower_edge(s))) for s in np.linspace(1 - reach, reach - 1, points)]
    return rounded_loop(bottom + ends + [(-s, z) for s, z in reversed(ends)], .16)


def stock_paint(collection):
    """The stock nose's own paint, for skin that meets it without a seam."""
    skins = [obj for obj in collection.objects if obj.type == 'MESH' and any(m and m.name.startswith('Miata_Paint_') for m in obj.data.materials)]
    return max(skins, key=lambda obj: len(obj.data.vertices)).data.materials[0]


def bare_nose(collection, cut_z=FRONT_TOP_Z):
    """The stock nose above its groove, without the side markers these bumpers do away with."""
    clone_stock('bumper-front', collection, cut_z)
    for obj in [obj for obj in collection.objects if 'Lamp_Amber' in obj.name]:
        collection.objects.unlink(obj)


def cut_from_stock(collection, regions, behind_y):
    """Cut convex (x, z) regions, listed counter-clockwise, out of the painted skin ahead of `behind_y`."""
    for obj in collection.objects:
        if obj.type != 'MESH' or not any(m and m.name.startswith('Miata_Paint_') for m in obj.data.materials):
            continue
        bm = bmesh.new()
        bm.from_mesh(obj.data)
        planes = []
        for region in regions:
            corners = [Vector((x, 0, z)) for x, z in region]
            sides = [(a, Vector((b.z - a.z, 0, a.x - b.x)).normalized()) for a, b in zip(corners, corners[1:] + corners[:1])]
            planes.append(sides)
            for point, outward in sides:
                geometry = list(bm.verts) + list(bm.edges) + list(bm.faces)
                bmesh.ops.bisect_plane(bm, geom=geometry, dist=.00001, plane_co=point, plane_no=outward)
        doomed = [face for face in bm.faces for sides in planes
                  if face.calc_center_median().y > behind_y and all((face.calc_center_median() - point).dot(outward) < 0 for point, outward in sides)]
        bmesh.ops.delete(bm, geom=list(set(doomed)), context='FACES')
        bm.to_mesh(obj.data)
        bm.free()


class StockNose:
    """The stock nose above its groove as an even offset(s, z), carried smoothly across the lamps."""

    STATIONS, HEIGHTS = np.arange(0, 32.01, .5), np.arange(-9.0, -1.19, .2)
    LAMP_STATIONS, LAMP_HEIGHTS = (12.6, 28.6), (-7.3, -3.05)
    GROOVE_Z, SEAM_DROP = -7.4, .3

    def __init__(self, plan):
        stock = reference(['Stock • bumper-front'])
        rows, columns = len(self.STATIONS), len(self.HEIGHTS)
        known, values = np.zeros((rows, columns), dtype=bool), np.zeros((rows, columns))
        for i, s in enumerate(self.STATIONS):
            point, normal = plan(s)
            for j, z in enumerate(self.HEIGHTS):
                in_lamp = self.LAMP_STATIONS[0] < s < self.LAMP_STATIONS[1] and self.LAMP_HEIGHTS[0] < z < self.LAMP_HEIGHTS[1]
                if in_lamp or z < self.GROOVE_Z:
                    continue
                direction = Vector((-normal[0], normal[1], 0))
                hit, *_ = stock.ray_cast(Vector((-point[0], point[1], z)) + direction * 20, -direction, 40)
                if not hit:
                    continue
                found = 20 - (Vector((-point[0], point[1], z)) + direction * 20 - hit).length
                # A ray through the seam at the fender lands on something far behind the nose.
                if not known[:i, j].any() or found > values[:i, j][known[:i, j]][-1] - self.SEAM_DROP:
                    known[i, j], values[i, j] = True, found
        self.offset = smooth_table(self.STATIONS, self.HEIGHTS, self._filled(known, values), (.35, .14))

    @staticmethod
    def _filled(known, values):
        """Unknown cells bent as little as possible between the known ones."""
        rows, columns = known.shape
        index = np.arange(rows * columns).reshape(rows, columns)
        equations = []
        for shift in ((1, 0), (0, 1)):
            before, middle, after = (index[shift[0] * k:rows - shift[0] * (2 - k), shift[1] * k:columns - shift[1] * (2 - k)].ravel() for k in range(3))
            block = np.zeros((len(middle), rows * columns))
            block[np.arange(len(middle)), before], block[np.arange(len(middle)), middle], block[np.arange(len(middle)), after] = 1, -2, 1
            equations.append(block)
        bend = np.vstack(equations)
        free, fixed = ~known.ravel(), known.ravel()
        solved = values.ravel().copy()
        solved[free] = np.linalg.lstsq(bend[:, free], -bend[:, fixed] @ solved[fixed], rcond=None)[0]
        return solved.reshape(rows, columns)


def stations_of(surface, points):
    """Sheet loop for points given as (x, z) on a surface."""
    s = np.linspace(-50, 50, 4001)
    loop = []
    for x, z in points:
        across = surface(s, np.full_like(s, z))[:, 0]
        loop.append((float(s[np.argmin(np.abs(across - x))]), z))
    return np.array(loop)


def crease_line(height, reach, spacing=.24):
    """Sheet points along a crease at height(s), from arch to arch."""
    s = np.linspace(-reach, reach, 1201)
    return resample(np.stack([s, height(s)], axis=1), spacing)


class Scoop:
    """How far the skin falls away around an opening."""

    RING_SHARES = (.06, .14, .24, .36, .5, .66, .84, 1.02)

    def __init__(self, loop, reach, depth):
        """`reach` and `depth` are functions of a point's height on the loop."""
        self.loop = resample(np.vstack([loop, loop[:1]]), .06)[:-1]
        self.reach, self.depth = (gaussian_smooth(values(self.loop[:, 1]), 5, True) for values in (reach, depth))

    def rings(self, spacing=.26):
        """Sheet points spreading out from the opening, so the fall is evenly drawn."""
        tangent = np.roll(self.loop, -2, axis=0) - np.roll(self.loop, 2, axis=0)
        outward = np.stack([tangent[:, 1], -tangent[:, 0]], axis=1)
        outward /= np.linalg.norm(outward, axis=1, keepdims=True)
        rings = []
        for share in self.RING_SHARES:
            ring = self.loop + outward * (self.reach * share)[:, None]
            far_enough = self.reach * share > .2
            thinned = resample(np.vstack([ring, ring[:1]]), spacing)[:-1]
            nearest = np.argmin(np.linalg.norm(thinned[:, None] - ring[None], axis=2), axis=1)
            rings.append(thinned[far_enough[nearest]])
        return rings

    def __call__(self, s, z):
        points = np.stack([s, z], axis=1)
        low, high = self.loop.min(axis=0) - self.reach.max(), self.loop.max(axis=0) + self.reach.max()
        close = np.nonzero(np.all((points > low) & (points < high), axis=1))[0]
        fall = np.zeros(len(points))
        span = np.roll(self.loop, -1, axis=0) - self.loop
        length = np.sum(span ** 2, axis=1)
        for some in np.array_split(close, max(1, len(close) // 1500)):
            to_point = points[some, None] - self.loop[None]
            share = np.clip(np.sum(to_point * span, axis=2) / length, 0, 1)
            distance = np.linalg.norm(to_point - share[..., None] * span, axis=2)
            i, row = np.argmin(distance, axis=1), np.arange(len(some))
            # Inside the opening the fall carries on, so the rim's shading has no kink.
            apart = distance[row, i] * np.where(inside(points[some], self.loop), -1, 1)
            at, j = share[row, i], (i + 1) % len(self.loop)
            reach = self.reach[i] * (1 - at) + self.reach[j] * at
            depth = self.depth[i] * (1 - at) + self.depth[j] * at
            fall[some] = depth * np.clip(1 - apart / reach, 0, 1.6) ** 2
        return fall
