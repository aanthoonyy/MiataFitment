"""Create the AutoExe NB-04 inspired front bumper for the NB2 on its stock mounting surfaces.

blender -b --python-exit-code 1 --python scripts/build-autoexe-nb04.py -- public

The outlines were measured from the maker's two front three-quarter photos, one of each side of
the car, with each camera fitted to the lamps, hood line, windshield and door handle. Every corner
shows twice in each photo pair, near and far, which gives its depth too. Lengths are the model's
inches: X spans the car, +Y is forward, Z is up.
"""
import math
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from crease_panels import ellipse, mirrored, moved_out, nose_skin, smooth_table, tunnel  # noqa: E402
from kit_panels import (  # noqa: E402
    ROOT, Edge, add_mesh, bumper_plan, clone_stock, fresh_collection, gaussian_smooth, inside, kit_materials, load_exporter,
    reference, resample, rolled_edge, rounded_loop, smoothstep, triangulate,
)
from nb_panels import NB_SHELL, SHARED_MATERIALS, STOCK_SLOTS, bumper_arch, import_part  # noqa: E402

VALUE = 'autoexe-nb04'
REACH, RAIL_STEP = 60, .1
SKIN_EDGE = Edge(radius=.09, clearance=.1)

# The stock face, lamp surrounds and seams stay above this height. The new skin starts on the
# cut's own edge, and takes up the stock shading over the first couple of inches.
CUT_Z = -6.6
SEAM_FADE, SHADE_FADE = .7, 1.0
SEAM_STRIP, SEAM_SUNK = .15, .03
# Between these heights the stock face gives way to the table below.
FACE_BLEND = -9.4, -11.2

# How far the skin stands outside the stock plan curve, by station along that curve and height.
STATIONS = (0, 12, 15.2, 17.4, 22, 26, 28.4, 31, 35, 40, 46)
HEIGHTS = (-9, -12, -15, -17, -18.2, -19.2, -20.4, -21.4)
OFFSETS = (
    (0, -.05, -.25, -.6, -.95, -1.45, -2.5, -3.4),
    (0, -.05, -.25, -.6, -.95, -1.45, -2.5, -3.4),
    (0, -.05, -.25, -.6, -.95, -1.45, -2.4, -3.2),
    (0, -.05, -.2, -.55, -.9, -1.35, -2.2, -3.0),
    (0, -.05, -.1, -.35, -.65, -1.05, -1.9, -2.7),
    (0, -.05, -.08, -.2, -.4, -.8, -1.6, -2.4),
    (0, -.05, -.05, -.05, -.05, -.05, -.05, -.1),
    (0, -.05, -.05, -.05, -.05, -.05, -.05, -.1),
    (-.05, -.1, -.1, -.15, -.2, -.25, -.3, -.4),
    (-.1, -.1, -.2, -.3, -.4, -.5, -.6, -.7),
    (-.1, -.1, -.2, -.3, -.4, -.5, -.6, -.7),
)
OFFSET_SOFTNESS = (1.1, .7)
# The blade under the fog lamp stands out ahead of the skin's own tuck. It starts at a short slanted
# end beside the mouth, as (height, station), and these are its offsets by station.
BLADE_START, BLADE_RISE = [(-21.5, 17.2), (-20.8, 16.9), (-19.6, 15.9), (-18.4, 15.0)], 1.0
BLADE_FACE = [(15, -1.05), (17.4, -.95), (22, -.42), (26, -.18), (28.4, 0), (46, 0)]
BLADE_TOP_Z = -17.8, -18.9
# The lower edge: level under the mouth, stepping down to the blade and rising again to the wheel.
BOTTOM_Z = [(0, -20.45), (16.0, -20.45), (17.1, -20.82), (28.1, -20.85), (32.8, -20.5), (39, -20.3), (46, -20.2)]

# The stepped line round the grille frame, and the mouth inside it, as (station, height).
FRAME = [(0, -9.95), (6, -9.98), (12.4, -10.25), (16.9, -10.62), (17.3, -11.9), (17.25, -13.5), (16.85, -15.7), (15.9, -17.35), (14.7, -18.2), (11.7, -18.75),
         (6.2, -18.98), (0, -19.05)]
MOUTH = [(0, -12.6), (5, -12.62), (10.5, -12.72), (16.35, -12.95), (16.2, -14.7), (15.4, -16.2), (13.6, -16.8), (10.5, -17.15), (5, -17.33), (0, -17.38)]
# The band above the mouth steps in from the line and leans back; beside and below, the skin falls
# away to the mouth in a dish.
STEP, STEP_WIDTH, BAND_LEAN, DISH, BAND_FOOT_Z = .4, .2, .75, 1.95, (-12.75, -13.7)
MOUTH_FLOOR = 7.0

# The hollow round the fog lamp: a ramp from beside the mouth, a roof, a floor and an outer wall
# that ends at the blade's upright edge.
HOLLOW_RAMP, HOLLOW_DEPTH, HOLLOW_WAY = (17.3, 22.0), 2.5, (.4, .917)
HOLLOW_TOP = [(17, -12.7), (18, -12.62), (21.7, -12.25), (26, -12.05), (30.1, -12.12)]
HOLLOW_FLOOR = [(17, -18.3), (22.6, -18.12), (29, -18.05)]
ROOF, FLOOR, WALL = .46, .54, .4
WALL_ROWS = (0, -.06, -.14, -.22, -.3, -.38, -.46, -.56, .07, .16, .3, .5)
# That edge, as (height, station), and the fin it stands up into.
BLADE_EDGE = [(-21.5, 27.95), (-20.85, 28.1), (-18, 28.8), (-15, 29.5), (-12.1, 30.1)]
FIN, FIN_REACH, FIN_TOP_Z = .3, (1.3, 2.2), (-12.2, -14.0)
# The black fog lamp surround closes the hollow; its lamp looks straight ahead.
SURROUND = [(22.15, -13.0), (25.5, -12.62), (29.35, -12.62), (28.95, -15), (28.4, -17.12), (25.5, -17.2), (21.9, -17.1)]
LAMP_CENTRE, LAMP_RADIUS, CUP_RADIUS = (23.6, 142.6, -15.15), 1.42, 1.78

COLUMNS = [(0, 1.3), (12, 1.1), (15, 1), (30, 1), (33, 1.2), (80, 1.4)]
SPACING = (.42, .3)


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


# Curves and surfaces ------------------------------------------------------------------------

def relaxed(points, softness, mirror=False):
    """A smooth function through (position, value) points, held flat past its ends."""
    at, values = np.array(sorted(points), dtype=float).T
    grid = np.arange(-REACH if mirror else at[0] - 4 * softness, (REACH if mirror else at[-1] + 4 * softness) + .01, RAIL_STEP)
    curve = gaussian_smooth(np.interp(np.abs(grid) if mirror else grid, at, values), softness / RAIL_STEP, False)
    return lambda position: np.interp(np.abs(position) if mirror else position, grid, curve)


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


def under_tray(collection, edge, inner_y, inner_z, material):
    """A dark floor from the lower edge back to the wheel wells, for low views."""
    inner = np.column_stack([edge[:, 0] * .9, np.full(len(edge), inner_y), np.full(len(edge), inner_z)])
    grid = [edge + (inner - edge) * t for t in np.linspace(0, 1, 5)]
    lofted(collection.name + '_Under', collection, grid, (0, inner_y, -90), material)


# Front bumper -------------------------------------------------------------------------------

def whole_loop(half):
    """A closed loop from its right half, listed from the top of the centreline to the bottom."""
    half = np.array(half, dtype=float)
    return np.vstack([half, half[-2:0:-1] * (-1, 1)])


def distance_to(line, points):
    """Distance from each point to a polyline."""
    starts, spans = line[:-1], np.diff(line, axis=0)
    result = []
    for some in np.array_split(points, max(1, len(points) // 2000)):
        to_point = some[:, None] - starts[None]
        share = np.clip(np.sum(to_point * spans, axis=2) / np.sum(spans ** 2, axis=1), 0, 1)
        result.append(np.linalg.norm(to_point - share[..., None] * spans, axis=2).min(axis=1))
    return np.concatenate(result)


def closed(loop):
    return np.vstack([loop, loop[:1]])


def soft_ramp(value):
    """0 to 1 with its corners rounded over the first and last fifth."""
    return smoothstep(value) * .35 + np.clip(value, 0, 1) * .65


class Nose:
    """The skin as sheet points (station, height), with everything that is let into it."""

    def __init__(self, plan, stock):
        self.plan, self.stock = plan, stock
        across = np.array([*[-s for s in STATIONS[:0:-1]], *STATIONS])
        rows = np.array([*OFFSETS[:0:-1], *OFFSETS])[:, ::-1]
        self.table = smooth_table(across, np.array(HEIGHTS[::-1]), rows, OFFSET_SOFTNESS)
        self.edge, self.blade_start, self.blade = relaxed(BLADE_EDGE, .3), relaxed(BLADE_START, .2), relaxed(BLADE_FACE, 1, True)
        self.top, self.floor = relaxed(HOLLOW_TOP, .4), relaxed(HOLLOW_FLOOR, .4)
        self.frame = rounded_loop(whole_loop(FRAME), .3, .1)
        self.mouth = rounded_loop(whole_loop(MOUTH), .28, .24)
        self.dish = self.dish_table()

    def base(self, s, z):
        """The plain skin, with the fin along the blade's outer edge."""
        share = smoothstep((FACE_BLEND[0] - z) / (FACE_BLEND[0] - FACE_BLEND[1]))
        plain = self.stock.smooth(s, np.maximum(z, -11.4)) * (1 - share) + self.table(s, z) * share
        # The blade's face carries straight down where the skin tucks under.
        height = smoothstep((BLADE_TOP_Z[0] - z) / (BLADE_TOP_Z[0] - BLADE_TOP_Z[1]))
        rise = height * smoothstep((np.abs(s) - self.blade_start(z)) / BLADE_RISE) * (1 - smoothstep((np.abs(s) - 31) / 6))
        plain = plain + np.maximum(self.blade(s) - plain, 0) * rise
        apart = np.abs(s) - self.edge(z)
        fin = np.exp(-np.abs(apart) / np.where(apart < 0, *FIN_REACH)) * smoothstep((FIN_TOP_Z[0] - z) / (FIN_TOP_Z[0] - FIN_TOP_Z[1]))
        return plain + FIN * fin

    def dish_table(self):
        """How far the skin falls from the frame's line to the mouth."""
        rows, columns = np.arange(-19, 19.01, .08), np.arange(-20, -9, .08)
        s, z = (grid.ravel() for grid in np.meshgrid(rows, columns, indexing='ij'))
        points = np.column_stack([s, z])
        within, beyond = inside(points, self.frame), inside(points, self.mouth)
        from_frame, to_mouth = distance_to(closed(self.frame), points), distance_to(closed(self.mouth), points)
        share = np.where(beyond, 1, from_frame / np.maximum(from_frame + to_mouth, 1e-6))
        band = smoothstep((z - BAND_FOOT_Z[1]) / (BAND_FOOT_Z[0] - BAND_FOOT_Z[1]))
        lean = STEP * smoothstep(from_frame / STEP_WIDTH) + BAND_LEAN * share
        fall = np.where(within, band * lean + (1 - band) * DISH * np.sin(share * math.pi / 2), 0)
        return smooth_table(rows, columns, fall.reshape(len(rows), len(columns)), (.13, .1))

    def hollow(self, s, z):
        """How far the skin falls back round the fog lamp."""
        out = np.abs(s)
        ramp = soft_ramp((out - HOLLOW_RAMP[0]) / (HOLLOW_RAMP[1] - HOLLOW_RAMP[0]))
        return (HOLLOW_DEPTH * ramp * smoothstep((self.top(out) - z) / ROOF) * smoothstep((z - self.floor(out)) / FLOOR)
                * smoothstep((self.edge(z) - .06 - out) / WALL))

    def offset(self, s, z):
        near = (np.abs(s) < 18.5) & (z > -19.6) & (z < -9.3)
        return self.base(s, z) - np.where(near, np.maximum(self.dish(s, z), 0), 0)

    def surface(self, offset):
        flat = moved_out(self.plan, offset)

        def shape(s, z):
            # moved_out counts stations towards the car's left.
            way = np.stack([np.sign(s) * HOLLOW_WAY[0], np.full_like(s, -HOLLOW_WAY[1]), 0 * s], axis=1)
            return flat(s, z) + way * self.hollow(s, z)[:, None]
        return shape

    def creases(self):
        """Lines that the sheet's points follow, so the narrow steps stay crisp."""
        frame = resample(closed(self.frame), .24)
        heights = np.arange(-20.7, -18.6, .05)
        blade_end = resample(np.column_stack([self.blade_start(heights) + BLADE_RISE / 2, heights]), .24)
        return [frame, blade_end, blade_end * (-1, 1)]


    def shelves(self):
        """Rows of points along the hollow's outer wall, roof and floor, close enough together to turn smoothly."""
        heights = np.arange(-20.7, -11.4, .2)
        rows = [np.column_stack([side * (self.edge(heights) + step), heights]) for step in WALL_ROWS for side in (1, -1)]
        for line, end, steps in ((self.top, 29.2, np.arange(-ROOF - .08, .17, .085)), (self.floor, 28.2, np.arange(-.36, FLOOR + .1, .09))):
            out = np.arange(HOLLOW_RAMP[0] - .3, end, .22)
            for step in steps:
                row = np.column_stack([out, line(out) + step])
                rows += [row, row * (-1, 1)]
        return rows


def cut_end(collection):
    """Where the stock bumper kept above the cut ends at the wheel, along the cut."""
    points = np.array([obj.matrix_world @ vertex.co for obj in collection.objects for vertex in obj.data.vertices])
    return float(points[np.abs(points[:, 2] - CUT_Z) < .001, 1].min())


def clear_of_wheel(obj, arch):
    """The edge returns square to the skin, which leans towards the tire: hold it to the stock arch."""
    arch_z, arch_y = np.array(sorted(arch)).T
    for vertex in obj.data.vertices:
        vertex.co.y = max(vertex.co.y, float(np.interp(vertex.co.z, arch_z, arch_y)))


def seam_backing(collection, plan, stock, reach, material):
    """A painted strip just behind the cut: the two edges' points differ, and light would show between them."""
    stations = np.linspace(-reach, reach, 321)
    rows = []
    for z in (CUT_Z + SEAM_STRIP, CUT_Z, CUT_Z - SEAM_STRIP):
        offsets = np.array([stock.measure(abs(s), z) for s in stations])
        known = ~np.isnan(offsets)
        offsets = np.interp(stations, stations[known], offsets[known]) - SEAM_SUNK
        rows.append(moved_out(plan, lambda s, _, offsets=offsets: offsets)(stations, np.full_like(stations, z)))
    lofted(collection.name + '_Seam', collection, rows, (0, 400, CUT_Z), material)


def front_bumper(collection, materials):
    shading = StockShading('bumper-front')
    stock_above('bumper-front', collection, CUT_Z, shading)
    plan = bumper_plan('bumper-front', -9.5, 1, 132.5)
    nose = Nose(plan, StockFace('bumper-front', plan, CUT_Z, -11.5, 42, True))
    surface = nose.surface(nose.stock.seated(nose.offset))
    bottom_z = relaxed(BOTTOM_Z, .2, True)
    arch = [*bumper_arch('bumper-front', np.arange(-20, CUT_Z - .4, .5)), (CUT_Z, cut_end(collection))]
    ends = arch_stations(surface, arch, np.linspace(float(bottom_z(40)) + .1, CUT_Z, 40))
    # The rolled edge adds its own radius at the wheel.
    ends = [(station - SKIN_EDGE.radius, height) for station, height in ends]
    reach = ends[0][0]
    bottom = [(s, float(bottom_z(s))) for s in np.linspace(.6 - reach, reach - .6, 260)]
    outline, flush = skin_outline(ends, bottom, CUT_Z)
    right = rounded_loop(SURROUND, .22, .22)
    surrounds = [right, mirrored(right)]
    name = collection.name + '_Bumper'
    nose_skin(name, collection, surface, outline, [nose.mouth, *surrounds], materials['paint'], flush, nose.creases(), nose.shelves(),
              columns=COLUMNS, spacing=SPACING, edge=SKIN_EDGE)
    shade_like_stock(collection.objects[name], shading, CUT_Z)
    clear_of_wheel(collection.objects[name], arch)
    seam_backing(collection, plan, nose.stock, reach - .15, materials['paint'])

    tunnel('Mouth', collection, surface, nose.mouth, lambda s, z: 0 * s + .25, moved_out(plan, lambda s, z: 0 * s - MOUTH_FLOOR), materials, SKIN_EDGE)
    for letter, side, loop in (('L', -1, surrounds[0]), ('R', 1, surrounds[1])):
        fog_lamp(collection, letter, side, surface, loop, materials)
    stations = np.linspace(.3 - reach, reach - .3, 161)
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
    """The reflector and clear glass of the two round lamps, and the black surround."""
    reflector = lamp_material('Miata_Headlight_Reflector', (.66, .68, .71), 1, .2,
                              Emission_Color=(.02, .021, .022, 1), Emission_Strength=1)
    glass = lamp_material('Miata_Headlight_Cover', (.9, .93, .96), 0, .03, Alpha=.1, Coat_Weight=1, Coat_Roughness=.02)
    glass.surface_render_method = 'BLENDED'
    surround = lamp_material('Miata_Trim_FogSurround', (.02, .02, .022), 0, .5)
    return {'reflector': reflector, 'glass': glass, 'surround': surround}


def fog_lamp(collection, letter, side, surface, loop, materials):
    """The black surround filling the hollow's opening, cupped round a lamp that looks straight ahead."""
    name = f'{collection.name}_Fog{letter}'
    rim = rolled_edge(loop[::-1], surface, .12, SKIN_EDGE)[-1][0][::-1]
    centre = np.array(LAMP_CENTRE) * (side, 1, 1)
    # A flat plate through the opening's rim.
    middle = rim.mean(axis=0)
    slope = np.linalg.lstsq(np.column_stack([rim[:, 0] - middle[0], rim[:, 2] - middle[2]]), rim[:, 1] - middle[1], rcond=None)[0]
    plate = lambda x, z: np.stack([x, middle[1] + slope[0] * (x - middle[0]) + slope[1] * (z - middle[2]) - .1, z], axis=1)  # noqa: E731
    outline = rounded_loop(middle[[0, 2]] + (rim[:, [0, 2]] - middle[[0, 2]]) * 1.03, .05, .3)
    cup = ellipse(centre[[0, 2]], CUP_RADIUS, CUP_RADIUS, .2)
    sheet, triangles = triangulate(outline, [cup], (1, 1), .1)
    positions = plate(*sheet.T)
    facing = np.array([-slope[0], 1, -slope[1]]) / math.sqrt(1 + slope @ slope)
    corners = positions[triangles[0]]
    if np.cross(corners[1] - corners[0], corners[2] - corners[0]) @ facing < 0:
        triangles = triangles[:, ::-1]
    add_mesh(name + '_Surround', collection, positions, np.tile(facing, (len(positions), 1)), triangles, materials['surround'])
    front = plate(*cup.T)
    back = centre + np.column_stack([cup[:, 0] - centre[0], np.zeros(len(cup)), cup[:, 1] - centre[2]]) * (LAMP_RADIUS + .08) / CUP_RADIUS
    lofted(name + '_Cup', collection, [front, front + (back - front) * .5, back], centre + (0, 3, 0), materials['surround'], True)

    r = LAMP_RADIUS
    part = lambda tag, profile, material: lathe(f'{name}_{tag}', collection, centre, profile, material)  # noqa: E731
    part('Gap', [(-.12, r - .1), (-.12, r + .12)], materials['backing'])
    part('Rim', [(-.08, r - .16), (.04, r - .1), (.07, r - .03), (.03, r + .03), (-.12, r + .05)], materials['chrome'])
    part('Bowl', [(-.8, .02), (-.74, .35), (-.55, .7), (-.3, 1.0), (0, r - .13)], materials['reflector'])
    part('Cap', [(-.2, .01), (-.22, .18), (-.34, .28), (-.75, .31)], materials['chrome'])
    part('Glass', [(.2, .01), (.19, .4), (.15, .75), (.08, 1.05), (0, r - .12)], materials['glass'])


if __name__ == '__main__':
    destination = Path(sys.argv[sys.argv.index('--') + 1]).resolve()
    finishes = open_nb2_scene() | lamp_materials()
    # The stock bumper's own dark finish, which stays black in the sun.
    finishes['backing'] = bpy.data.materials['Miata_Duct_Dark']
    export_collection = load_exporter()
    kit = fresh_collection('AutoExeNb04Front')
    front_bumper(kit, finishes)
    export_collection(kit, destination / f'body/nb2/bumper-front/{VALUE}.glb')
