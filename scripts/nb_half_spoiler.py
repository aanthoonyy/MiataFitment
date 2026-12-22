"""Half spoilers for the NB: thin skins over the lower half of the stock front bumper.

A skin starts on the stock bumper along a seam, takes its own line from a table of offsets
below that, and runs in to the mouth's lower edge over a shelf with a soft ridge around it.
"""
import bmesh
import numpy as np
from mathutils import Vector
from mathutils.geometry import delaunay_2d_cdt

from kit_panels import (
    Edge, add_mesh, bumper_plan, clone_stock, gaussian_smooth, inside, reference, resample, rolled_edge, rounded_loop, smoothstep,
    station_at, sunk, surface_frame,
)
from nb_panels import bumper_arch
from nose_panels import eased, moved_out, smooth_table

PLAN_Z, ARCH_PLAN_Y, ARCH_Y = -10.0, 131.9, 133.4
SPACING = (.42, .22)
EDGE = Edge(radius=.13, clearance=.13)
EDGE_RETURN, MOUTH_RETURN = 2.4, 3.0
SKIN_STEP = .25
# Sheet points follow the ridge at these shares of the way from the mouth to it, so it stays smooth.
SHELF_ROWS = (.12, .26, .4, .54, .66, .77, .87, .96, 1.05, 1.15, 1.27, 1.42, 1.6, 1.85)
# Stock faces of the mouth's floor and back, and all those under the spoiler, make way for it.
MOUTH_BACK_Y, HIDDEN_Z = 145.9, -15.6
# Underneath, a dark sheet runs back from the lower edge to the stock floor, at (x, y, z).
FLOOR = [(0, 133.2, -19.85), (21.5, 133.2, -20.6), (28.8, 133.4, -20.1)]


class SmoothLine:
    """A smooth open line and the distance to it."""

    def __init__(self, half, softness=.5):
        half = np.array(half, dtype=float)
        points = resample(np.vstack([half, half[-2::-1] * (-1, 1)]), .05)
        self.points = gaussian_smooth(points, softness / .05, False)

    def distance(self, x, z):
        a, b = self.points[:-1], self.points[1:]
        edge, at = b - a, np.stack([x, z], axis=1)[:, None]
        share = np.clip(np.sum((at - a) * edge, axis=2) / np.sum(edge * edge, axis=1), 0, 1)
        return np.linalg.norm(at - a - edge * share[..., None], axis=2).min(axis=1)

    def under(self, x, z):
        """Whether points lie outside the line, on its lower side."""
        return ~inside(np.stack([x, z], axis=1), np.vstack([self.points, [(-30, 0), (30, 0)]]))

    def half(self):
        return self.points[self.points[:, 0] >= 0]


def smooth_plan(plan, reach, step=.5):
    """The plan curve as a cubic spline; its straight samples would show in reflections."""
    knots = np.arange(-reach - 4 * step, reach + 4 * step, step)
    table = np.hstack(plan(knots))

    def spline(s):
        place = np.clip((np.asarray(s, dtype=float) - knots[0]) / step, 1, len(knots) - 2.001)
        index = place.astype(int)
        t = (place - index)[..., None]
        a, b, c, d = (table[index + k] for k in (-1, 0, 1, 2))
        value = ((1 - t) ** 3 * a + (3 * t ** 3 - 6 * t ** 2 + 4) * b + (-3 * t ** 3 + 3 * t ** 2 + 3 * t + 1) * c + t ** 3 * d) / 6
        normal = value[..., 2:]
        return value[..., :2], normal / np.linalg.norm(normal, axis=-1, keepdims=True)
    return spline


class HalfSpoiler:
    """The skin's shape, from tables a subclass sets.

    SEAM and BOTTOM are heights as (x, z) from the middle out to the wheel arch at x 32; MOUTH is
    the opening's lower edge from its corner to the middle, and RIDGE the soft ridge around the
    shelf below it. OFFSETS say how far the skin stands outside the stock bumper's widest line,
    by distance round from the middle (STATIONS) and by height.
    """
    SEAM = BOTTOM = MOUTH = RIDGE = SHELF_DEPTH = STATIONS = HEIGHTS = OFFSETS = ()
    SHELF_ROUND, SOFTNESS = .2, (4, .7)
    # How far the upper edge stands off the stock bumper, and how soon the skin takes its own line below it.
    SEAT, SEAT_BLEND = .22, 2.5
    # Sides of the stock mouth, within x and below z, that the spoiler's own opening replaces.
    MOUTH_SIDES = (0, 0)
    # The end by the wheel may be slightly hollow, around a height.
    ARCH_HOLLOW, ARCH_HOLLOW_Z = 0, (-17.4, 3.2)

    def __init__(self):
        self.plan = smooth_plan(bumper_plan('bumper-front', PLAN_Z, 1, ARCH_PLAN_Y), 62)
        self.reach = station_at(self.plan, 1, ARCH_Y)
        self.seam = self.by_station(self.SEAM, 1.2)
        self.seat = self.stock_seat()
        self.table = smooth_table(self.STATIONS, self.HEIGHTS, self.OFFSETS, self.SOFTNESS)
        self.mouth, self.ridge = SmoothLine(self.MOUTH), SmoothLine(self.RIDGE)
        self.shelf = eased(*np.array(self.SHELF_DEPTH).T, .5)
        self.surface = moved_out(self.plan, self.offset, 1)

    def by_station(self, rows, softness):
        """A curve given at distances x from the middle, as a function of the station along the bumper."""
        curve = eased([station_at(self.plan, 0, x) for x, _ in rows], [value for _, value in rows], softness)
        return lambda s: curve(np.abs(s))

    def stock_seat(self):
        """How far the stock bumper stands outside the plan curve along the seam."""
        stock = reference(['Stock • bumper-front'])
        stations = np.arange(station_at(self.plan, 0, self.MOUTH[0][0] + 1.35), self.reach, SKIN_STEP)
        points, normals = self.plan(stations)
        offsets = []
        for point, normal, z in zip(points, normals, self.seam(stations)):
            outward = Vector((normal[0], normal[1], 0))
            origin = Vector((point[0], point[1], z)) + outward * 5
            hit, *_ = stock.ray_cast(origin, -outward, 8)
            offsets.append(5 - (hit - origin).length)
        # Widen first, so smoothing over the facets can't sink the skin into them.
        padded = np.pad(offsets, 3, 'edge')
        widest = np.max([padded[k:len(offsets) + k] for k in range(7)], axis=0)
        return eased(stations, widest, 1.4)

    def face(self, s, z):
        """The skin's own line below the seam."""
        return self.table(np.abs(s), z)

    def offset(self, s, z):
        x = self.plan(s)[0][:, 0]
        own = np.clip((self.seam(s) - z) / self.SEAT_BLEND, 0, 1)
        own = own ** 3 * (own * (own * 6 - 15) + 10)
        offset = (self.seat(np.abs(s)) + self.SEAT) * (1 - own) + self.face(s, z) * own
        near = (np.abs(x) < 20) & (z > -20.8)
        if near.any():
            at = x[near], z[near]
            to_mouth, to_ridge = self.mouth.distance(*at), self.ridge.distance(*at)
            share = np.where(self.ridge.under(*at), 1 + to_ridge / 1.3, to_mouth / (to_mouth + to_ridge))
            # Ahead of its edge, over the mouth, the shelf carries straight on.
            share = np.where(self.mouth.under(*at), share, -to_mouth / 1.3)
            rise = share - self.SHELF_ROUND * np.logaddexp(0, (share - 1) / self.SHELF_ROUND)
            offset[near] -= self.shelf(np.abs(at[0])) * (1 - rise)
        return offset

    def behind(self, depth):
        return moved_out(self.plan, lambda s, z: self.offset(s, z) - depth, 1)

    def rows(self):
        """Sheet points along the shelf, from the mouth out over the ridge."""
        mouth, ridge = resample(self.mouth.points, .26), self.ridge.points
        # Each point of the mouth leads to its nearest one on the ridge, so the rows run along the shelf.
        nearest = np.array([np.argmin(np.linalg.norm(ridge - point, axis=1)) for point in mouth], dtype=float)
        ridge = ridge[gaussian_smooth(nearest[:, None], 3, False)[:, 0].round().astype(int)]
        points = np.vstack([mouth + (ridge - mouth) * share for share in SHELF_ROWS])
        stations = np.linspace(-26, 26, 5201)
        points[:, 0] = np.interp(points[:, 0], self.plan(stations)[0][:, 0], stations)
        return points

    def outline(self):
        bottom = self.by_station(self.BOTTOM, .5)
        arch_z, arch_y = np.array(bumper_arch('bumper-front', np.arange(-19.5, -8.9, .5))).T
        roll = EDGE.radius
        stations = np.linspace(self.reach - 7, self.reach + 3, 900)

        def end_at(z):
            middle, half = self.ARCH_HOLLOW_Z
            target = np.interp(z, arch_z, arch_y) + roll + self.ARCH_HOLLOW * smoothstep(1 - abs(z - middle) / half)
            return float(stations[np.argmin(np.abs(self.surface(stations, np.full_like(stations, z))[:, 1] - target))])

        ends = [(end_at(z), z) for z in np.linspace(float(bottom(self.reach)) + roll, float(self.seam(self.reach)) - roll, 36)]
        corner = station_at(self.plan, 0, self.MOUTH[0][0])
        lower = [(s, float(bottom(s)) + roll) for s in np.linspace(0, ends[0][0] - .3, 130)]
        upper = [(s, float(self.seam(s)) - roll) for s in np.linspace(ends[-1][0] - .3, corner + .15, 60)]
        lip = self.mouth.points[self.mouth.points[:, 0] >= 0]
        if lip[0, 0] < lip[-1, 0]:
            lip = lip[::-1]
        mouth = [(station_at(self.plan, 0, x), z - roll) for x, z in lip if z < self.MOUTH[0][1] - .1]
        half = [*lower, *ends, *upper, *mouth]
        return rounded_loop([*half, *((-s, z) for s, z in half[:0:-1])], .1, .24)

    def in_sheet(self, loop, side, softness=.26, spacing=.14):
        """A hole drawn as seen from the front, (x, z), as sheet points on the car's right (1) or left (-1)."""
        stations = np.linspace(10, 36, 1500)
        points = [(-side * float(np.interp(x, np.abs(self.surface(stations, np.full_like(stations, z))[:, 0]), stations)), z) for x, z in loop]
        return rounded_loop(points, softness, spacing)

    def build(self, collection, holes, materials):
        """The skin over a cut copy of the stock bumper, closed underneath."""
        clone_stock('bumper-front', collection)
        drop_hidden(collection, *self.MOUTH_SIDES)
        outline = self.outline()
        _, normals, _, _ = surface_frame(self.surface, outline)
        inward = -normals * (1, 1, 0)
        at_mouth = (np.abs(self.surface(*outline.T)[:, 0]) < max(x for x, _ in self.MOUTH) + .1) & (outline[:, 1] > -19)
        inward[at_mouth] = (0, -1, 0)
        inward /= np.linalg.norm(inward, axis=1, keepdims=True)
        shell(collection.name + '_Spoiler', collection, self.surface, outline, holes, self.rows(), inward,
              np.where(at_mouth, MOUTH_RETURN, EDGE_RETURN), materials['paint'])
        floor_sheet(collection, self.surface, outline, materials['backing'])


def shell(name, collection, surface, outline, holes, rows, inward, depth, material):
    """A sheet with every edge rolled in, whose outer edge returns along its own direction."""
    # Rows crowd together near the mouth's corners; keep them apart there.
    def thinned(points, gap):
        kept = []
        for point in points:
            if not kept or np.min(np.linalg.norm(np.array(kept) - point, axis=1)) > gap:
                kept.append(point)
        return np.array(kept)
    clear = lambda points, to, gap: points[[np.min(np.linalg.norm(to - point, axis=1)) > gap for point in points]]
    within = lambda points: inside(points, outline) & ~np.any([inside(points, hole) for hole in holes], axis=0)
    border = np.vstack([outline, *holes])
    rows = clear(rows[within(rows)], border, EDGE.clearance)
    low, high = outline.min(axis=0), outline.max(axis=0)
    grid = np.stack(np.meshgrid(*(np.arange(low[i] + SPACING[i] / 2, high[i], SPACING[i]) for i in range(2)), indexing='ij'), axis=-1).reshape(-1, 2)
    rows = thinned(rows, .06)
    grid = clear(clear(grid[within(grid)], border, EDGE.clearance), rows, .22)
    sheet, edges, start = np.vstack([border, rows, grid]), [], 0
    for loop in (outline, *holes):
        edges += [(start + i, start + (i + 1) % len(loop)) for i in range(len(loop))]
        start += len(loop)
    _, _, faces, origins, _, _ = delaunay_2d_cdt([Vector(p) for p in sheet], edges, [], 0, 1e-6)
    triangles = np.array([[origins[i][0] for i in face] for face in faces])
    triangles = triangles[within(sheet[triangles].mean(axis=1))]
    positions, normals, _, _ = surface_frame(surface, sheet)
    points, facing, faces, total, start = [positions], [normals], triangles.tolist(), len(sheet), 0
    for index, loop in enumerate((outline, *holes)):
        # Holes run clockwise, so the edge always rolls away from the material.
        order = np.arange(len(loop))[::1 if index == 0 else -1]
        previous, around = start + order, np.roll(np.arange(len(loop)), -1)
        rings = rolled_edge(loop[order], surface, .02, EDGE)
        if index == 0:
            rings[-1] = (rings[-2][0] + inward * depth[:, None], rings[-1][1])
        for ring_points, ring_normals in rings:
            ring = total + np.arange(len(loop))
            total += len(loop)
            points.append(ring_points)
            facing.append(ring_normals)
            faces += [(previous[i], ring[i], ring[j], previous[j]) for i, j in enumerate(around)]
            previous = ring
        start += len(loop)
    add_mesh(name, collection, np.vstack(points), np.vstack(facing), faces, material)


def drop_hidden(collection, side_x, side_z):
    """Remove the stock mouth's painted back and floor, and the skin behind the spoiler's slots."""
    for obj in collection.objects:
        bm = bmesh.new()
        bm.from_mesh(obj.data)
        in_mouth = lambda v: abs(v.co.x) < 16.4 and v.co.y > 143 and -18.4 < v.co.z < -12.4
        hidden = [face for face in bm.faces if all(in_mouth(v) and v.co.y < MOUTH_BACK_Y for v in face.verts) or face.calc_center_median().z < HIDDEN_Z
                  or (all(abs(v.co.x) < side_x for v in face.verts) and face.calc_center_median().z < side_z)]
        bmesh.ops.delete(bm, geom=hidden, context='FACES')
        bm.to_mesh(obj.data)
        bm.free()


def floor_sheet(collection, surface, outline, material):
    """Closes the spoiler from below."""
    s = np.linspace(-outline[:, 0].max() + 1.5, outline[:, 0].max() - 1.5, 80)
    lowest = np.array([outline[np.argsort(np.abs(outline[:, 0] - at))[:8], 1].min() for at in s])
    rim = sunk(surface, EDGE_RETURN - .2)(s, lowest)
    rim[:, 2] = lowest - EDGE.radius + .03
    xs, ys, zs = np.array(FLOOR).T
    x = np.clip(rim[:, 0], -xs[-1], xs[-1])
    back = np.stack([x, np.interp(np.abs(x), xs, ys), np.interp(np.abs(x), xs, zs)], axis=1)
    faces = [(i, i + 1, len(s) + i + 1, len(s) + i) for i in range(len(s) - 1)]
    add_mesh(collection.name + '_Floor', collection, np.vstack([rim, back]), np.tile((0, 0, -1.0), (2 * len(s), 1)), faces, material)
