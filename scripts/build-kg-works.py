"""Create KG Works inspired parts for the NB2 on its stock mounting surfaces.

blender -b --python-exit-code 1 --python scripts/build-kg-works.py -- public

Front bumper, side skirts and rear bumper with its mesh garnish. The outlines were measured
from the maker's photos, with each camera fitted to the car's lamps and seams. Lengths are the
model's inches: X spans the car, +Y is forward, Z is up.
"""
import math
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from crease_panels import creased_sheet, ellipse, mirrored, moved_out, nose_skin, smooth_table, stations_of, tunnel  # noqa: E402
from kit_panels import (  # noqa: E402
    ROOT, Edge, add_mesh, bumper_plan, clone_stock, fresh_collection, gaussian_smooth, inside, kit_materials, load_exporter,
    panel, reference, resample, rolled_edge, rounded_loop, smoothstep, station_at, surface_frame, triangulate,
)
from nb_addons import (  # noqa: E402
    SKIRT_RETURN, body_side, close_skirt_ends, skirt_outline, skirt_underside,
)
from nb_panels import NB_SHELL, SHARED_MATERIALS, STOCK_SLOTS, bumper_arch, import_part, side_arches  # noqa: E402

VALUE = 'kg-works'
REACH, RAIL_STEP = 60, .1
SKIN_EDGE = Edge(radius=.12, clearance=.1)

# The stock face, lamp surrounds and seams stay above these heights. The new skin starts on the
# cut's own edge, and takes up the stock shading over the first couple of inches.
FRONT_CUT_Z, REAR_CUT_Z = -6.6, -7.5
SEAM_FADE, SHADE_FADE = .7, 1.0

# Front, by distance from the centreline: the edge under the lamps, how far it stands off the stock
# face, and how far the face lies outside the stock plan curve at its fullest and at its lower edge.
BROW_Z = [(0, -7.55), (13, -7.5), (22, -7.35), (28, -7.45), (32.6, -7.75)]
BROW_STAND = [(0, .42), (22, .42), (28, .5), (31, .4), (33, .25)]
BROW_POWER, BROW_ROUND = 2.0, .34
FACE_FULLNESS = [(0, .42), (20, .42), (28, .3), (33, .15)]
FRONT_BOTTOM = [(0, -1.1), (14, -1.0), (24, -.8), (29, -.7), (33, -.55)]
FRONT_BOTTOM_Z = [(0, -20.5), (20, -20.55), (28, -20.65), (33, -20.7)]
# The meshed openings as (x, z), and the hollow around them: a long lead-in towards the centre, a
# shelf below and hardly anything above.
FRONT_OPENING = [(10.6, -13.15), (14, -13.0), (18.5, -12.95), (23.4, -13.1), (24.7, -13.5), (25.15, -14.4), (25.1, -15.7), (24.5, -16.95),
                 (23.2, -17.5), (18.5, -17.6), (15.2, -17.4), (13.3, -16.6), (12.0, -15.3)]
# These are (reach, depth) towards the centre, below, outwards and above.
HOLLOW = (3.3, 1.35), (.85, 1.0), (.5, .3), (.3, .12)
# The shelf runs on past the opening as a fold that dies out ahead of the wheel.
FOLD_Z, FOLD_X, FOLD_DEPTH, FOLD_REACH = -18.35, (19.5, 23.5, 25.5, 30.0), .34, 1.7
FINE_AREAS, FINE_STEP = [((6.9, -18.7), (14.6, -12.5)), ((21.5, -18.9), (27.2, -16.6))], .22
MESH_SUNK, FLOOR_SUNK = 1.75, 2.9
# The groove around the centre panel with the driving lamps.
CENTRE_PANEL = [(0, -13.9), (5.9, -13.9), (6.9, -14.1), (7.7, -14.75), (8.3, -15.6), (11.2, -20.7)]
GROOVE_DEPTH, GROOVE_WIDTH = .1, .075
LAMP_CENTRE, LAMP_RADIUS = (5.2, -16.75), 2.12
FRONT_COLUMNS = [(0, 1.2), (12, 1), (30, 1), (34, .8), (41, .8), (80, 1.2)]
FRONT_SPACING = (.46, .27)

# Rear: the lower edge by distance from the centreline, and how far the face draws in towards it.
REAR_BOTTOM_Z = [(0, -19.0), (17, -19.05), (26, -19.3), (31, -19.95), (33.4, -20.3)]
REAR_TUCK = [(0, .75), (20, .75), (28, .6), (33, .3)]
REAR_FULLNESS = [(0, .1), (28, .15), (33, .1)]
# The recess for the plate, over a slot, and the cut-outs for the twin pipes.
RECESS = [(11.75, -17.95), (12.2, -14.0), (13.0, -9.0), (12.6, -8.75)]
RECESS_X, RECESS_Y, RECESS_TOP_Z, SHELF_Z, SHELF_Y, SLOT_Z = 11.7, -6.15, -9.0, (-16.15, -16.85), -7.35, -17.9
PIPE_OPENING = [(17.2, -18.1), (25.7, -18.15), (24.75, -15.2), (24.1, -14.75), (18.75, -14.7), (18.1, -15.15)]
PIPES, PIPE_RADIUS, PIPE_LENGTH = ((20.2, -5.95, -16.45), (23.4, -5.1, -16.45)), 1.42, 6.0
REAR_COLUMNS = [(0, 1.6), (10, 1.2), (16, 1), (45, 1), (80, 1.2)]
# The mesh garnish between the tail lights: (half width, height) corners, then its (z, y) in the
# stock number plate recess and on the shoulders beside it.
GARNISH = [(15.45, -3.35), (15.15, 1.35)]
GARNISH_MIDDLE, GARNISH_SHOULDER = [(-3.4, -5.9), (-1, -5.1), (1.35, -3.9)], [(-3.4, -5.55), (-1, -5.62), (1.35, -5.2)]
GARNISH_WING = [(0, 0), (12.6, 0), (15.6, .62)]
GARNISH_LAMPS, GARNISH_LAMP_RADIUS = ((-3.55, .3), (3.55, .3)), .78
# Below it the recess is filled in from the stock shoulders beside it, bowed like the bumper.
FILLER_HALF, FILLER_BOW, FILLER_Z = 12.5, .0045, (-3.2, -7.45)
RIVETS = [(x, z) for z in (.75, -3.05) for x in (-14.4, -9.6, -5.6, 0, 5.6, 9.6, 14.4)]

# Skirts, by distance along the car: how far the face stands off the body side, the fold below the
# door and the lower edge.
SKIRT_STAND = [(36, .95), (48, .95), (58, .8), (88, .8), (96, .9), (107, .9)]
SKIRT_TOP_STAND = .3
# Its upper edge, round the door, and how far below that it has swelled to the full stand-off.
SKIRT_TOP = [(36, -12.8), (48, -12.8), (54, -16.2), (60, -17.2), (88, -17.2), (92.5, -16.3), (96, -12.8), (107, -12.6)]
SKIRT_SWELL = [(36, 3.6), (50, 3.6), (60, 1.5), (88, 1.5), (96, 3.6), (107, 3.6)]
SILL_FOLD_Z, SILL_FOLD_Y, SILL_FOLD_DEPTH = -19.55, (53.2, 56.6, 89.6, 92.2), .4
SKIRT_BOTTOM = [(36, -22.45), (72, -22.0), (107, -21.5)]
SKIRT_TUCK = .35
# The scoops as (y, z), at the front and rear of the sill.
SKIRT_OPENINGS = [[(95.4, -17.55), (103.3, -17.45), (102.0, -20.05), (95.9, -20.2)], [(42.4, -17.65), (50.7, -17.6), (49.0, -20.6), (43.0, -20.75)]]
SKIRT_HOLLOW, SKIRT_MESH_SUNK = ((.5, .3), (.7, .45), (.5, .3), (.25, .06)), .5
SKIRT_EDGE = Edge(radius=.09, level=(1, 0, 0), clearance=.12)

WIRE_STEP = 1.2


# The NB2 scene ------------------------------------------------------------------------------

def open_nb2_scene(public=ROOT / 'public'):
    """Like open_nb_scene in nb_panels, with the NB2's own front bumper."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    import_part(public / 'nb_render.glb', NB_SHELL)
    for slot in STOCK_SLOTS:
        car = 'nb2' if slot == 'bumper-front' else 'nb'
        import_part(public / f'body/{car}/{slot}/stock.glb', 'Stock • ' + slot)
    with bpy.data.libraries.load(str(ROOT / 'models/na/na-body-customization.blend')) as (_, target):
        target.materials = [name for name in SHARED_MATERIALS if name not in bpy.data.materials]
    return kit_materials()


def build_nb2_kit(builders):
    output = Path(sys.argv[sys.argv.index('--') + 1]).resolve()
    materials = open_nb2_scene() | lamp_materials()
    export_collection = load_exporter()
    for (name, slot), build in builders.items():
        collection = fresh_collection(name)
        build(collection, materials)
        export_collection(collection, output / f'body/nb2/{slot}/{VALUE}.glb')


# Curves and surfaces ------------------------------------------------------------------------

def relaxed(points, softness, mirror=False):
    """A smooth function through (position, value) points, held flat past its ends."""
    at, values = np.array(sorted(points), dtype=float).T
    grid = np.arange(-REACH if mirror else at[0] - 4 * softness, (REACH if mirror else at[-1] + 4 * softness) + .01, RAIL_STEP)
    curve = gaussian_smooth(np.interp(np.abs(grid) if mirror else grid, at, values), softness / RAIL_STEP, False)
    return lambda position: np.interp(np.abs(position) if mirror else position, grid, curve)


def by_station(plan, points, softness=1.5):
    """A smooth function of the station, from (distance from the centreline, value) points."""
    return relaxed([(station_at(plan, 0, x) if x else 0, value) for x, value in points], softness, True)


class StockFace:
    """The stock bumper as offset(station, z) from its plan curve, exact along the height it is cut at."""

    STEP, ROWS = .25, .3

    def __init__(self, slot, plan, cut_z, low_z, reach, front):
        self.tree, self.plan, self.cut_z = reference(['Stock • ' + slot]), plan, cut_z
        self.side = -1 if front else 1
        self.stations = np.arange(0, reach, self.STEP)
        self.heights = np.arange(low_z, cut_z + .31, self.ROWS)
        table = np.array([[self.measure(s, z) for z in self.heights] for s in self.stations])
        for column in table.T:
            known = ~np.isnan(column)
            column[~known] = np.interp(self.stations[~known], self.stations[known], column[known])
        whole = np.vstack([table[:0:-1], table])
        whole = gaussian_smooth(gaussian_smooth(whole, 1.8 / self.STEP, False).T, .8 / self.ROWS, False).T
        self.table = whole[len(table) - 1:]

    def measure(self, s, z):
        point, normal = self.plan(s)
        outward = Vector((self.side * normal[0], normal[1], 0))
        origin = Vector((self.side * point[0], point[1], z)) + outward * 6
        hit, *_ = self.tree.ray_cast(origin, -outward, 9)
        return np.nan if hit is None else float((np.array([abs(hit.x), hit.y]) - point) @ normal)

    def smooth(self, s, z):
        row = np.clip(np.abs(s) / self.STEP, 0, len(self.stations) - 1.001)
        column = np.clip((z - self.heights[0]) / self.ROWS, 0, len(self.heights) - 1.001)
        i, j = row.astype(int), column.astype(int)
        a, b = row - i, column - j
        t = self.table
        return (1 - a) * (1 - b) * t[i, j] + a * (1 - b) * t[i + 1, j] + (1 - a) * b * t[i, j + 1] + a * b * t[i + 1, j + 1]

    def seated(self, offset):
        """offset(s, z), brought exactly onto the stock face where that is cut."""
        stations = np.arange(0, self.stations[-1], .02)
        exact = np.array([self.measure(s, self.cut_z) for s in stations])
        known = ~np.isnan(exact)
        exact = np.interp(stations, stations[known], exact[known])
        missing = exact - offset(stations, np.full_like(stations, self.cut_z))

        def fitted(s, z):
            return offset(s, z) + np.interp(np.abs(s), stations, missing) * np.exp(-((self.cut_z - z) / SEAM_FADE) ** 2)
        return fitted


class StockShading:
    """The stock bumper's own smooth normals, read anywhere on or near its painted skin."""

    def __init__(self, slot):
        self.tree = reference(['Stock • ' + slot])
        self.corners, self.normals = [], []
        for obj in bpy.data.collections['Stock • ' + slot].objects:
            if obj.type != 'MESH':
                continue
            points = [np.array(obj.matrix_world @ vertex.co) for vertex in obj.data.vertices]
            normals = [np.array(normal.vector) for normal in obj.data.corner_normals]
            for polygon in obj.data.polygons:
                self.corners.append(np.array([points[i] for i in polygon.vertices]))
                self.normals.append(np.array([normals[i] for i in polygon.loop_indices]))

    def face_at(self, point, reach=1.2):
        return self.tree.find_nearest(Vector(point), reach)[2]

    def normal(self, face, point):
        corners, normals = self.corners[face], self.normals[face]
        best = None
        for i in range(1, len(corners) - 1):
            fan = [0, i, i + 1]
            weights = barycentric(corners[fan], point)
            miss = np.linalg.norm(weights @ corners[fan] - point)
            if best is None or miss < best[0]:
                best = miss, weights / weights.sum() @ normals[fan]
        return best[1] / np.linalg.norm(best[1])


def barycentric(triangle, point):
    a, b, c = triangle
    u, v = np.linalg.lstsq(np.stack([b - a, c - a], axis=1), point - a, rcond=None)[0]
    return np.clip([1 - u - v, u, v], 0, 1)


def is_painted(obj):
    return obj.type == 'MESH' and any(m and m.name.startswith('Miata_Paint_') for m in obj.data.materials)


def stock_above(slot, collection, cut_z, shading):
    """The stock bumper's paint above a level cut, which would otherwise lose its smooth shading there."""
    clone_stock(slot, collection, cut_z)
    for obj in list(collection.objects):
        if not is_painted(obj):
            # The stock mouth, fog lights and their ducts.
            bpy.data.objects.remove(obj, do_unlink=True)
            continue
        normals = [None] * len(obj.data.loops)
        for polygon in obj.data.polygons:
            points = [np.array(obj.matrix_world @ obj.data.vertices[i].co) for i in polygon.vertices]
            face = shading.face_at(np.mean(points, axis=0))
            for loop, point in zip(polygon.loop_indices, points):
                normals[loop] = shading.normal(face, point).tolist()
        obj.data.normals_split_custom_set(normals)


def shade_like_stock(obj, shading, cut_z):
    """Ease the skin's normals into the stock part's along the cut, so the join takes one reflection."""
    normals = np.zeros((len(obj.data.vertices), 3))
    for loop, normal in zip(obj.data.loops, obj.data.corner_normals):
        normals[loop.vertex_index] = normal.vector[:]
    for index, vertex in enumerate(obj.data.vertices):
        below = cut_z - vertex.co.z
        face = shading.face_at(vertex.co) if below < SHADE_FADE else None
        if face is None:
            continue
        blended = normals[index] + (shading.normal(face, np.array(vertex.co)) - normals[index]) * (1 - smoothstep(below / SHADE_FADE))
        normals[index] = blended / np.linalg.norm(blended)
    obj.data.normals_split_custom_set_from_vertices(normals.tolist())


def arch_stations(surface, arch, heights):
    """Stations where the skin itself reaches the stock wheel arch."""
    arch_z, arch_y = np.array(sorted(arch)).T
    stations = np.linspace(20, 56, 3601)
    ends = []
    for z in heights:
        y = surface(stations, np.full_like(stations, z))[:, 1]
        ends.append((float(stations[np.argmin(np.abs(y - np.interp(z, arch_z, arch_y)))]), float(z)))
    return ends


def skin_outline(ends, bottom, cut_z):
    """Arch to arch along `bottom`, up both ends, and along the cut without rounding its corners."""
    path = np.array([*[(-s, z) for s, z in reversed(ends)], *bottom, *ends], dtype=float)
    path = path[np.concatenate([[True], np.linalg.norm(np.diff(path, axis=0), axis=1) > 1e-6])]
    dense = resample(path, .05)
    smooth = gaussian_smooth(dense, .14 / .05, False)
    smooth[[0, -1]] = path[[0, -1]]
    side = resample(smooth, .3)
    count = int(2 * side[-1, 0] / .3)
    top = np.column_stack([np.linspace(side[-1, 0], side[0, 0], count), np.full(count, cut_z)])[1:-1]
    return np.vstack([side, top]), np.concatenate([np.isclose(side[:, 1], cut_z), np.ones(len(top), dtype=bool)])


def on_skin(surface, points):
    """(x, z) points as sheet points on the car's +station side."""
    loop = stations_of(surface, points)
    return np.column_stack([np.abs(loop[:, 0]), loop[:, 1]])


def lofted(name, collection, grid, facing, material, closed=False):
    """A smooth sheet through rows of points, turned to face the point `facing`."""
    grid = np.asarray(grid, dtype=float)
    across = (np.roll(grid, -1, axis=1) - np.roll(grid, 1, axis=1)) if closed else np.gradient(grid, axis=1)
    normals = np.cross(np.gradient(grid, axis=0), across)
    normals /= np.maximum(np.linalg.norm(normals, axis=2, keepdims=True), 1e-9)
    rows, columns = grid.shape[:2]
    faces = [(i * columns + j, (i + 1) * columns + j, (i + 1) * columns + (j + 1) % columns, i * columns + (j + 1) % columns)
             for i in range(rows - 1) for j in range(columns if closed else columns - 1)]
    if np.sum(normals * (np.asarray(facing) - grid)) < 0:
        normals, faces = -normals, [face[::-1] for face in faces]
    add_mesh(name, collection, grid.reshape(-1, 3), normals.reshape(-1, 3), faces, material)


def lathe(name, collection, center, profile, material, forward=1, segments=40):
    """A round part from (distance out along `forward`, radius) points, listed from its middle outwards."""
    angles = np.linspace(0, 2 * math.pi, segments, endpoint=False)
    rings = np.stack([np.cos(angles), 0 * angles, np.sin(angles)], axis=1)
    profile = np.array(profile, dtype=float) * (forward, 1)
    slope = np.gradient(profile, axis=0)
    positions = np.vstack([rings * radius + (0, y, 0) for y, radius in profile]) + center
    normals = np.vstack([forward * (rings * -dy + (0, dr, 0)) for dy, dr in slope])
    normals /= np.maximum(np.linalg.norm(normals, axis=1, keepdims=True), 1e-9)
    faces = [(i * segments + j, i * segments + (j + 1) % segments, (i + 1) * segments + (j + 1) % segments, (i + 1) * segments + j)
             for i in range(len(profile) - 1) for j in range(segments)]
    if forward > 0:
        faces = [face[::-1] for face in faces]
    add_mesh(name, collection, positions, normals, faces, material)


def wire_mesh(name, collection, surface, opening, pitch, width, material, slope=.6):
    """Fine diamond mesh over an opening, as flat wires on `surface`."""
    positions, normals, faces, total = [], [], [], 0
    dense = resample(np.vstack([opening, opening[:1]]), .06)[:-1]
    for lean in (slope, -slope):
        across = np.array([-lean, 1]) / math.hypot(lean, 1) * width / 2
        levels = dense[:, 1] - lean * dense[:, 0]
        for level in np.arange(levels.min() + pitch / 2, levels.max(), pitch):
            ends = np.nonzero((levels > level) != (np.roll(levels, -1) > level))[0]
            if len(ends) < 2:
                continue
            start, end = sorted((dense[ends[0]], dense[ends[-1]]), key=lambda point: point[0])
            if np.linalg.norm(end - start) < pitch:
                continue
            line = resample(np.array([start, end]), WIRE_STEP)
            strip = np.stack([line - across, line + across], axis=1).reshape(-1, 2)
            strip_positions, strip_normals, _, _ = surface_frame(surface, strip)
            positions.append(strip_positions)
            normals.append(strip_normals)
            faces += [(total + i, total + i + 2, total + i + 3, total + i + 1) for i in range(0, len(strip) - 2, 2)]
            total += len(strip)
    add_mesh(name, collection, np.vstack(positions), np.vstack(normals), faces, material)


def under_tray(collection, edge, inner_y, inner_z, material):
    """A dark floor from the lower edge back to the wheel wells, for low views."""
    inner = np.column_stack([edge[:, 0] * .9, np.full(len(edge), inner_y), np.full(len(edge), inner_z)])
    grid = [edge + (inner - edge) * t for t in np.linspace(0, 1, 5)]
    lofted(collection.name + '_Under', collection, grid, (0, inner_y, -90), material)


# Front bumper -------------------------------------------------------------------------------

def front_offset(plan, stock):
    brow_z, stand, fullness, bottom, bottom_z = (
        by_station(plan, points) for points in (BROW_Z, BROW_STAND, FACE_FULLNESS, FRONT_BOTTOM, FRONT_BOTTOM_Z))

    def offset(s, z):
        crest = brow_z(s)
        top = stock.smooth(s, crest) + stand(s)
        # A shallow flute under the lamps that kicks out to the edge.
        climb = np.clip((FRONT_CUT_Z + .1 - z) / (FRONT_CUT_Z + .1 - crest), 0, 1.4)
        above = stock.smooth(s, z) + stand(s) * climb ** BROW_POWER
        share = np.clip((crest - z) / (crest - bottom_z(s)), -.05, 1.1)
        below = top + (bottom(s) - top) * share ** 2 * np.sign(share) + fullness(s) * 4 * share * (1 - share)
        mix = smoothstep((crest - z) / BROW_ROUND + .5)
        return above * (1 - mix) + below * mix
    return offset, brow_z, bottom_z


class Hollow:
    """How far the skin falls away round an opening, by the direction it is left in."""

    RING_SHARES = (.07, .16, .27, .4, .55, .72, .9, 1.06)
    STEP, SOFTNESS = .08, (.2, .14)

    def __init__(self, loop, sizes, lead=None):
        """`sizes` are (reach, depth) towards the centreline, below, outwards and above; `lead(z)` scales the first reach."""
        self.loop = resample(np.vstack([loop, loop[:1]]), .06)[:-1]
        self.sizes, self.lead, self.inwards = np.array(sizes), lead or np.ones_like, -np.sign(loop[:, 0].mean())
        tangent = np.roll(self.loop, -3, axis=0) - np.roll(self.loop, 3, axis=0)
        outward = np.stack([tangent[:, 1], -tangent[:, 0]], axis=1)
        self.outward = outward / np.linalg.norm(outward, axis=1, keepdims=True)
        # The fall itself is read from a softened table: straight from the outline, its many short sides would show.
        low, high = self.loop.min(axis=0) - self.sizes[:, 0].max() - .8, self.loop.max(axis=0) + self.sizes[:, 0].max() + .8
        rows, columns = (np.arange(a, b, self.STEP) for a, b in zip(low, high))
        s, z = (grid.ravel() for grid in np.meshgrid(rows, columns, indexing='ij'))
        self.table = smooth_table(rows, columns, self.fall(s, z).reshape(len(rows), len(columns)), self.SOFTNESS)

    def size(self, direction, z):
        across, up = direction[:, 0] * self.inwards, direction[:, 1]
        shares = np.stack([np.clip(way, 0, 1) ** 2 for way in (across, -up, -across, up)], axis=1)
        reach = shares * self.sizes[:, 0]
        reach[:, 0] *= self.lead(z)
        return reach.sum(axis=1), shares @ self.sizes[:, 1]

    def rings(self, spacing=.26):
        """Sheet points spreading out from the opening, so the fall is evenly drawn."""
        reach = self.size(self.outward, self.loop[:, 1])[0]
        rings = []
        for share in self.RING_SHARES:
            kept = (self.loop + self.outward * (reach * share)[:, None])[reach * share > .16]
            rings.append(kept[::max(1, round(spacing / .06))])
        return rings

    def __call__(self, s, z):
        return np.maximum(self.table(s, z), 0)

    def fall(self, s, z):
        points, fall = np.stack([s, z], axis=1), np.zeros(len(s))
        reach = self.sizes[:, 0].max() + .3
        close = np.nonzero(np.all((points > self.loop.min(axis=0) - reach) & (points < self.loop.max(axis=0) + reach), axis=1))[0]
        span = np.roll(self.loop, -1, axis=0) - self.loop
        length = np.sum(span ** 2, axis=1)
        for some in np.array_split(close, max(1, len(close) // 1500)):
            to_point = points[some, None] - self.loop[None]
            share = np.clip(np.sum(to_point * span, axis=2) / length, 0, 1)
            away = to_point - share[..., None] * span
            distance = np.linalg.norm(away, axis=2)
            i, row = np.argmin(distance, axis=1), np.arange(len(some))
            sign = np.where(inside(points[some], self.loop), -1, 1)
            # On the opening's own edge the way out is the edge's; further off it is the straight line there.
            j, at = (i + 1) % len(self.loop), share[row, i][:, None]
            direction = away[row, i] * sign[:, None] + (self.outward[i] * (1 - at) + self.outward[j] * at) * .05
            direction /= np.linalg.norm(direction, axis=1, keepdims=True)
            reach, depth = self.size(direction, (self.loop[i] + at * span[i])[:, 1])
            fall[some] = depth * np.clip(1 - distance[row, i] * sign / reach, 0, 1.4) ** 2
        return fall


def deepest(*falls):
    """The deepest of several falls, run into each other without a kink."""
    return np.sum(np.stack(falls) ** 4, axis=0) ** .25


def distance_to(line, points):
    """Distance from each point to a polyline."""
    starts, spans = line[:-1], np.diff(line, axis=0)
    to_point = points[:, None] - starts[None]
    share = np.clip(np.sum(to_point * spans, axis=2) / np.sum(spans ** 2, axis=1), 0, 1)
    return np.linalg.norm(to_point - share[..., None] * spans, axis=2).min(axis=1)


def front_bumper(collection, materials):
    shading = StockShading('bumper-front')
    stock_above('bumper-front', collection, FRONT_CUT_Z, shading)
    plan = bumper_plan('bumper-front', -9.5, 1, 132.5)
    stock = StockFace('bumper-front', plan, FRONT_CUT_Z, -11.5, 42, True)
    raw, brow_z, bottom_z = front_offset(plan, stock)
    plain = moved_out(plan, raw)
    right = on_skin(plain, FRONT_OPENING)
    openings = [rounded_loop(loop, .34, .2) for loop in (right, mirrored(right))]
    hollows = [Hollow(loop, HOLLOW, lambda z: 1 - .55 * smoothstep((-13.3 - z) / 3.5)) for loop in openings]
    groove = resample(gaussian_smooth(resample(on_skin(plain, CENTRE_PANEL), .05), 6, False), .1)
    fold_s = [station_at(plan, 0, x) for x in FOLD_X]

    def offset(s, z):
        a = np.abs(s)
        fold = smoothstep((a - fold_s[0]) / (fold_s[1] - fold_s[0])) * (1 - smoothstep((a - fold_s[2]) / (fold_s[3] - fold_s[2])))
        height = np.clip((z - FOLD_Z) / FOLD_REACH, 0, 1)
        fall = FOLD_DEPTH * fold * smoothstep((z - FOLD_Z) / .4) * (1 - height) ** 2
        cut = GROOVE_DEPTH * np.exp(-(distance_to(groove, np.column_stack([a, z])) / GROOVE_WIDTH) ** 2)
        return raw(s, z) - deepest(fall, *(hollow(s, z) for hollow in hollows)) - cut
    surface = moved_out(plan, stock.seated(offset))
    ends = arch_stations(surface, bumper_arch('bumper-front', np.arange(-20, -6.4, .5)), np.linspace(float(bottom_z(40)) + .1, FRONT_CUT_Z, 40))
    reach = ends[0][0]
    bottom = [(s, float(bottom_z(s))) for s in np.linspace(.6 - reach, reach - .6, 180)]
    outline, flush = skin_outline(ends, bottom, FRONT_CUT_Z)
    lamp_s = on_skin(plain, [LAMP_CENTRE])[0, 0]
    lamps = [ellipse((side * lamp_s, LAMP_CENTRE[1]), LAMP_RADIUS, LAMP_RADIUS) for side in (1, -1)]
    s = np.linspace(-reach, reach, 1201)
    creases = [resample(np.column_stack([s, brow_z(s) + step]), .3) for step in (.17, -.17)]
    creases += [resample(line, .2) for line in (groove, groove * (-1, 1))]
    fold = np.linspace(fold_s[2], fold_s[3], 200)
    creases += [resample(np.column_stack([side * fold, np.full(200, FOLD_Z + .08)]), .3) for side in (1, -1)]
    # Evenly spread points where the hollows turn, at the lead-in and where the shelf meets its fold.
    corners = [(on_skin(plain, [(x0, z0)])[0], on_skin(plain, [(x1, z1)])[0]) for (x0, z0), (x1, z1) in FINE_AREAS]
    fine = [np.column_stack([side * np.arange(low[0], high[0], FINE_STEP), np.full(len(np.arange(low[0], high[0], FINE_STEP)), z)])
            for low, high in corners for z in np.arange(low[1], high[1], FINE_STEP) for side in (1, -1)]
    fine = [row[distance_to(groove, np.abs(row) * (1, -1)) > .8] for row in fine]
    name = collection.name + '_Bumper'
    nose_skin(name, collection, surface, outline, [*openings, *lamps], materials['paint'], flush, creases,
              rings=[*(ring for hollow in hollows for ring in hollow.rings()), *fine], columns=FRONT_COLUMNS, spacing=FRONT_SPACING, edge=SKIN_EDGE)
    shade_like_stock(collection.objects[name], shading, FRONT_CUT_Z)

    behind = lambda depth: moved_out(plan, lambda s, z: raw(s, z) - depth)  # noqa: E731
    for letter, loop in zip('LR', openings):
        tunnel('Duct' + letter, collection, surface, loop, lambda s, z: 0 * s + .3, behind(FLOOR_SUNK), materials, SKIN_EDGE)
        wire_mesh(f'{collection.name}_Mesh{letter}', collection, behind(MESH_SUNK), loop, .34, .085, materials['mesh'])
    for letter, side in (('R', 1), ('L', -1)):
        driving_lamp(collection, letter, surface, side * lamp_s, materials)
    stations = np.linspace(.3 - reach, reach - .3, 121)
    under_tray(collection, surface(stations, bottom_z(stations)) * (.985, 1, 1) - (0, .5, .02), 133.4, -20.3, materials['backing'])


def lamp_material(name, colour, metallic, roughness, **inputs):
    material = bpy.data.materials.new(name)
    material.use_nodes = True
    shader = material.node_tree.nodes['Principled BSDF']
    values = {'Base Color': (*colour, 1), 'Metallic': metallic, 'Roughness': roughness}
    for key, value in (values | {key.replace('_', ' '): value for key, value in inputs.items()}).items():
        shader.inputs[key].default_value = value
    return material


def lamp_materials():
    """The reflector and clear glass of the two round lamps."""
    reflector = lamp_material('Miata_Headlight_Reflector', (.66, .68, .71), 1, .2,
                              Emission_Color=(.02, .021, .022, 1), Emission_Strength=1)
    glass = lamp_material('Miata_Headlight_Cover', (.9, .93, .96), 0, .03, Alpha=.1, Coat_Weight=1, Coat_Roughness=.02)
    glass.surface_render_method = 'BLENDED'
    return {'reflector': reflector, 'glass': glass}


def driving_lamp(collection, letter, surface, station, materials):
    """A round lamp upright in its hole: painted sleeve, chrome rim, reflector, bulb cap and clear glass."""
    ring = ellipse((station, LAMP_CENTRE[1]), LAMP_RADIUS, LAMP_RADIUS)
    rim = rolled_edge(ring[::-1], surface, 0, SKIN_EDGE)[-1][0]
    centre = surface(np.array([station]), np.array([LAMP_CENTRE[1]]))[0] - (0, .55, 0)
    inner = centre + (rim - rim.mean(axis=0)) * (.985, 0, .985)
    lofted(f'{collection.name}_Lamp{letter}_Sleeve', collection, [rim, inner - (0, .3, 0)], centre + (0, 1, 0), materials['paint'], True)
    part = lambda name, profile, material: lathe(f'{collection.name}_Lamp{letter}_{name}', collection, centre, profile, material)  # noqa: E731
    part('Gap', [(-.2, 1.6), (-.2, 2.12)], materials['backing'])
    part('Rim', [(-.1, 1.62), (.12, 1.7), (.2, 1.8), (.14, 1.9), (-.2, 1.94)], materials['chrome'])
    part('Bowl', [(-1.0, .02), (-.92, .5), (-.7, .95), (-.4, 1.35), (0, 1.66)], materials['reflector'])
    part('Cap', [(-.25, .01), (-.28, .25), (-.42, .4), (-.95, .44)], materials['chrome'])
    part('Glass', [(.3, .01), (.28, .5), (.22, .95), (.12, 1.35), (0, 1.67)], materials['glass'])


# Rear bumper --------------------------------------------------------------------------------

def rear_bumper(collection, materials):
    shading = StockShading('bumper-rear')
    stock_above('bumper-rear', collection, REAR_CUT_Z, shading)
    plan = bumper_plan('bumper-rear', -9.5, -1, 13.0)
    stock = StockFace('bumper-rear', plan, REAR_CUT_Z, -11.5, 43, False)
    bottom_z, tuck, fullness = (by_station(plan, points) for points in (REAR_BOTTOM_Z, REAR_TUCK, REAR_FULLNESS))

    def offset(s, z):
        share = np.clip((-9 - z) / (-9 - bottom_z(s)), 0, 1.05)
        return stock.smooth(s, np.maximum(z, -9.5)) - tuck(s) * share ** 2 + fullness(s) * 4 * share * (1 - share)
    surface = moved_out(plan, stock.seated(offset), False)
    ends = arch_stations(surface, bumper_arch('bumper-rear', np.arange(-18, -6.9, .5)), np.linspace(float(bottom_z(42)) + .1, REAR_CUT_Z, 34))
    reach = ends[0][0]
    bottom = [(s, float(bottom_z(s))) for s in np.linspace(.6 - reach, reach - .6, 180)]
    outline, flush = skin_outline(ends, bottom, REAR_CUT_Z)
    half = on_skin(surface, RECESS)
    recess = rounded_loop([*half, *[(-s, z) for s, z in half[::-1]]], .16, .22)
    right = on_skin(surface, PIPE_OPENING)
    pipes = [rounded_loop(loop, .2, .2) for loop in (right, mirrored(right))]
    name = collection.name + '_Bumper'
    nose_skin(name, collection, surface, outline, [recess, *pipes], materials['paint'], flush, columns=REAR_COLUMNS, spacing=(.5, .3), edge=SKIN_EDGE)
    shade_like_stock(collection.objects[name], shading, REAR_CUT_Z)
    plate_recess(collection, surface, recess, materials)
    for letter, side, loop in (('R', 1, pipes[0]), ('L', -1, pipes[1])):
        pipe_bay(collection, letter, side, surface, loop, materials)
    garnish(collection, shading, materials)
    stations = np.linspace(.3 - reach, reach - .3, 121)
    under_tray(collection, surface(stations, bottom_z(stations)) * (.985, 1, 1) + (0, .5, -.02), 12.3, -17.6, materials['backing'])


def plate_recess(collection, surface, loop, materials):
    """The recess for the number plate: sloping sides, an upright floor on a small shelf, and a dark slot under it."""
    rim = rolled_edge(loop[::-1], surface, 0, SKIN_EDGE)[-1][0]
    back = np.column_stack([np.clip(rim[:, 0], -RECESS_X, RECESS_X), np.full(len(rim), RECESS_Y), np.clip(rim[:, 2], SLOT_Z, RECESS_TOP_Z)])
    name = collection.name + '_Recess'
    middle = (0, -30, -13)
    lofted(name, collection, [rim, rim + (back - rim) * .5, back], middle, materials['paint'], True)
    wide = np.linspace(-RECESS_X, RECESS_X, 25)
    row = lambda y, z: np.column_stack([wide, np.full(25, y), np.full(25, z)])  # noqa: E731
    lofted(name + '_Floor', collection, [row(RECESS_Y, RECESS_TOP_Z), row(RECESS_Y, SHELF_Z[0])], middle, materials['paint'])
    lofted(name + '_ShelfTop', collection, [row(RECESS_Y, SHELF_Z[0]), row(SHELF_Y + .08, SHELF_Z[0])], (0, -7, 40), materials['paint'])
    lofted(name + '_ShelfFace', collection, [row(SHELF_Y + .08, SHELF_Z[0]), row(SHELF_Y, SHELF_Z[0] - .08), row(SHELF_Y, SHELF_Z[1])], middle, materials['paint'])
    lofted(name + '_ShelfFoot', collection, [row(SHELF_Y, SHELF_Z[1]), row(RECESS_Y + 1, SHELF_Z[1])], (0, -7, -60), materials['paint'])
    lofted(name + '_Slot', collection, [row(RECESS_Y - .05, SHELF_Z[1]), row(RECESS_Y - .05, SLOT_Z - .1)], middle, materials['backing'])


def pipe_bay(collection, letter, side, surface, loop, materials):
    """A dark cut-out with two chrome tailpipes."""
    rim = rolled_edge(loop[::-1], surface, 0, SKIN_EDGE)[-1][0]
    middle = rim.mean(axis=0)
    back = middle + (rim - middle) * (.95, 0, .95) + (0, 4.5, 0)
    name = f'{collection.name}_Bay{letter}'
    lofted(name + '_Lip', collection, [rim, rim + (0, .35, 0)], middle, materials['paint'], True)
    lofted(name, collection, [rim + (0, .35, 0), back], middle, materials['backing'], True)
    lofted(name + '_Back', collection, [back, middle + (back - middle) * (.02, 1, .02)], middle - (0, 30, 0), materials['backing'], True)
    r = PIPE_RADIUS
    for index, (x, y, z) in enumerate(PIPES):
        part = lambda tag, profile, material: lathe(  # noqa: E731
            f'{name}_Pipe{index}{tag}', collection, (side * x, y, z), profile, material, -1)
        part('', [(-2.4, r - .2), (-.3, r - .18), (-.07, r - .14), (0, r - .07), (-.07, r - .01), (-.3, r), (-PIPE_LENGTH, r)], materials['chrome'])
        part('Bore', [(-2.4, .01), (-2.39, r - .2)], materials['backing'])


def garnish(collection, shading, materials):
    """The mesh panel between the tail lights, filling the stock number plate recess."""
    middle, shoulder, wing = (relaxed(points, .4) for points in (GARNISH_MIDDLE, GARNISH_SHOULDER, GARNISH_WING))

    def surface(x, z):
        out = np.abs(x)
        y = middle(z) + (shoulder(z) - middle(z)) * smoothstep(out / 11.4) + wing(out)
        return np.stack([x, y, z], axis=1)
    raised = lambda x, z: surface(x, z) - np.array([0, .05, 0])  # noqa: E731
    corners = [(-GARNISH[0][0], GARNISH[0][1]), GARNISH[0], GARNISH[1], (-GARNISH[1][0], GARNISH[1][1])]
    outline = rounded_loop(corners, .16)
    edge = Edge(radius=.05, clearance=.12)
    name = collection.name + '_Garnish'
    panel(name, collection, surface, outline, [], materials['paint'], .9, spacing=(.9, .6), edge=edge)
    stock = reference(['Stock • bumper-rear'])
    across, rows, shades = np.linspace(-FILLER_HALF, FILLER_HALF, 60), [], []
    for z in np.linspace(*FILLER_Z, 44):
        left, middle_y, right = (stock.ray_cast(Vector((x, -50, z)), Vector((0, 1, 0)))[0].y for x in (-FILLER_HALF, 0, FILLER_HALF))
        # Its foot settles onto the stock bumper.
        settled = smoothstep((-6.4 - z) / .9)
        bow = FILLER_BOW + ((left + right - 2 * middle_y) / 2 / FILLER_HALF ** 2 - FILLER_BOW) * settled
        y = np.interp(across, (-FILLER_HALF, FILLER_HALF), (left, right)) - bow * (FILLER_HALF ** 2 - across ** 2)
        rows.append(np.column_stack([across, y, np.full(60, z)]))
        # It is shaded from one shoulder's own normal to the other's, so no line shows where they meet.
        edges = [shading.normal(shading.face_at(rows[-1][i]), rows[-1][i]) for i in (0, -1)]
        blend = np.linspace(0, 1, 60)[:, None]
        row = edges[0] * (1 - blend) + edges[1] * blend
        shades += (row / np.linalg.norm(row, axis=1, keepdims=True)).tolist()
    lofted(name + '_Filler', collection, rows, (0, -40, 10), materials['paint'])
    collection.objects[name + '_Filler'].data.normals_split_custom_set_from_vertices(shades)
    inner = rounded_loop([(x - math.copysign(.18, x), z - math.copysign(.18, z + 1)) for x, z in corners], .12)
    wire_mesh(name + '_Mesh', collection, raised, inner, .36, .1, materials['chrome'])
    for index, (x, z) in enumerate((*RIVETS, *GARNISH_LAMPS)):
        at = raised(np.array([x]), np.array([z]))[0]
        if index < len(RIVETS):
            lathe(f'{name}_Rivet{index}', collection, at, [(.09, .01), (.07, .06), (0, .11)], materials['chrome'], -1, 10)
        else:
            turn = np.linspace(0, 2 * math.pi, 32, endpoint=False)
            rings = []
            for radius, lift in ((.01, 0), (.6, .01), (.85, .05), (.95, .1), (1, .05), (1, -.1)):
                ring = np.column_stack([x + GARNISH_LAMP_RADIUS * radius * np.cos(turn), z + GARNISH_LAMP_RADIUS * radius * np.sin(turn)])
                rings.append(raised(*ring.T) - (0, lift, 0))
            lofted(f'{name}_Dish{index}', collection, rings, at - (0, 30, 0), materials['chrome'], True)


# Side skirts --------------------------------------------------------------------------------

def skirts(collection, materials):
    arches = np.array(side_arches(np.arange(-19, -10.9, .5))).T
    arches[1:] = [gaussian_smooth(edge, 1.5, False) for edge in arches[1:]]
    body = body_side(arches)
    stand, bottom_z = relaxed(SKIRT_STAND, 3), relaxed(SKIRT_BOTTOM, 3)
    top_z, swell_reach = relaxed(SKIRT_TOP, 2), relaxed(SKIRT_SWELL, 2)
    openings = [rounded_loop(loop, .3, .2) for loop in SKIRT_OPENINGS]
    hollows = [Hollow(loop, SKIRT_HOLLOW) for loop in openings]
    # The fold under the door turns down at both ends and runs out at the lower edge.
    y0, y1, y2, y3 = SILL_FOLD_Y
    low = [float(bottom_z(y)) - .5 for y in (y0, y3)]
    fold = resample(gaussian_smooth(resample(np.array([(y0, low[0]), (y1, SILL_FOLD_Z), (y2, SILL_FOLD_Z + .2), (y3, low[1])]), .05), 10, False), .1)

    def shape(y, z):
        swell = smoothstep((top_z(y) - z) / swell_reach(y))
        x = body(y, z) + SKIRT_TOP_STAND + (stand(y) - SKIRT_TOP_STAND) * swell
        points = np.column_stack([y, z])
        below = np.interp(y, *fold.T, left=-99, right=-99) - z
        apart = np.where(below > 0, 1, -1) * distance_to(fold, points)
        x = x - SILL_FOLD_DEPTH * smoothstep(apart / .4 + .5)
        x = x - SKIRT_TUCK * np.clip((-19.5 - z) / 2.6, 0, 1.2) ** 2
        return x - deepest(*(hollow(y, z) for hollow in hollows))
    outline = skirt_outline(arches, bottom_z)
    right = lambda y, z: np.stack([shape(y, z), y, z], axis=1)
    left = lambda y, z: np.stack([-shape(-y, z), -y, z], axis=1)
    rows = [resample(fold, .3), *(ring for hollow in hollows for ring in hollow.rings())]
    for letter, surface, turn in (('R', right, lambda loop: loop), ('L', left, mirrored)):
        side = 1 if letter == 'R' else -1
        skirt_panel(f'{collection.name}_Skirt{letter}', collection, surface, turn(outline), [turn(loop) for loop in openings], turn(rows[0]),
                    [turn(row) for row in rows[1:]], materials['paint'])
        for index, loop in enumerate(openings):
            skirt_scoop(f'{collection.name}_Scoop{letter}{index}', collection, side, surface, body, turn(loop), materials)
        skirt_underside(collection, side, shape, bottom_z, arches, materials['backing'])
        close_skirt_ends(collection, side, shape, bottom_z, arches, materials['paint'])


def skirt_panel(name, collection, surface, outline, holes, crease, rings, material):
    """A sill with openings and rows of points along its fold, its edges rolled straight into the car."""
    sheet, triangles = creased_sheet(outline, holes, [crease], rings, (.45, .25), SKIRT_EDGE.clearance)
    positions, normals, _, _ = surface_frame(surface, sheet)
    stacked, shaded, faces, total, start = [positions], [normals], triangles.tolist(), len(sheet), 0
    for index, loop in enumerate((outline, *holes)):
        order = np.arange(len(loop)) if index == 0 else np.arange(len(loop))[::-1]
        previous, following = start + order, np.roll(np.arange(len(loop)), -1)
        for ring_positions, ring_normals in rolled_edge(loop[order], surface, SKIRT_RETURN if index == 0 else .3, SKIRT_EDGE):
            ring = total + np.arange(len(loop))
            total += len(loop)
            stacked.append(ring_positions)
            shaded.append(ring_normals)
            faces += [(previous[i], ring[i], ring[j], previous[j]) for i, j in enumerate(following)]
            previous = ring
        start += len(loop)
    add_mesh(name, collection, np.vstack(stacked), np.vstack(shaded), faces, material)


def skirt_scoop(name, collection, side, surface, body, loop, materials):
    """The mesh set back in a scoop, with dark walls and floor behind it."""
    def floor(depth):
        return lambda u, z: np.stack([side * (body(side * u, np.full_like(z, -17.5)) + .7 - depth), side * u, z], axis=1)
    rim = rolled_edge(loop[::-1], surface, .3, SKIRT_EDGE)[-1][0]
    back = floor(SKIRT_MESH_SUNK + .1)(loop[::-1][:, 0], loop[::-1][:, 1])
    lofted(name + '_Wall', collection, [rim, back], rim.mean(axis=0), materials['backing'], True)
    sheet, triangles = triangulate(loop, [], (1, .6))
    positions, normals, _, _ = surface_frame(floor(SKIRT_MESH_SUNK + .1), sheet)
    add_mesh(name + '_Backing', collection, positions, normals, triangles, materials['backing'])
    wire_mesh(name + '_Mesh', collection, floor(SKIRT_MESH_SUNK), loop, .34, .085, materials['mesh'])


KIT = {
    ('KGWorksFront', 'bumper-front'): front_bumper,
    ('KGWorksRear', 'bumper-rear'): rear_bumper,
    ('KGWorksSkirts', 'skirts'): skirts,
}
build_nb2_kit(KIT)
