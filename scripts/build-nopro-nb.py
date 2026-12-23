"""Create NoPro inspired parts for the NB1 on its stock mounting surfaces.

blender -b --python-exit-code 1 --python scripts/build-nopro-nb.py -- public

Front bumper, side steps and rear bumper. Cameras were fitted to the lamps, seams and arches in
photos of two cars wearing the front and of one wearing all three; the points listed here were
triangulated between those photos. Lengths are inches: X spans the car, +Y is forward, Z is up.
"""
import math
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from crease_panels import creased_sheet, mirrored, moved_out, nose_skin, smooth_table, stations_of  # noqa: E402
from kit_panels import (  # noqa: E402
    Edge, add_mesh, body_skin, bumper_plan, clone_stock, gaussian_smooth, inside, reference, resample, rolled_edge,
    rounded_loop, smoothstep, surface_frame,
)
from nb_panels import build_nb_kit, bumper_arch, side_arches  # noqa: E402

VALUE = 'nopro-nb'
REACH = 60
RAIL_STEP = .1

# The stock face, lamps' surrounds and seams stay above these heights. The new skin starts on the
# cut's own edge, and takes up the stock shading over the first couple of inches.
FRONT_CUT_Z, REAR_CUT_Z = -8.2, -9.2
SEAM_FADE, SHADE_FADE = 1.3, 2.2
# How far the stock face's own facets are smoothed away: round the bumper, and in height.
FACE_SOFTNESS = (1.6, .8)
# Below these heights the stock faces turn in under the car, and the skins no longer follow them.
FACE_LOW_Z, REAR_LOW_Z, LEVELLING = -12, -14.2, .4

# Front: (x, y, z) along the rim over the openings and the crease over the cheek, the foot of the
# face, the lip's leading edge and its lower edge, from the centre to the wheel arch.
BROW = [(0, 152.1, -10.2), (8, 151.6, -10.3), (13, 150.9, -10.8), (15.5, 150.5, -11.4), (18, 150.0, -12.0), (21, 149.2, -12.4),
        (23.1, 147.8, -13.0), (24.4, 146.0, -13.8), (26.5, 143.5, -14.4), (29, 139.7, -14.7), (31.2, 133.8, -14.8)]
FOOT = [(0, 152.5, -19.1), (8, 152.1, -19.1), (13, 151.4, -19.2), (16, 150.9, -19.3), (20, 150.1, -19.5), (22.2, 149.0, -19.9),
        (23.5, 147.0, -20.2), (25.4, 143, -20.3), (28.3, 138.8, -19.8), (31.0, 134.2, -19.1)]
LIP = [(0, 153.5, -19.6), (8, 153.2, -19.65), (16, 152.3, -19.9), (21, 151.2, -20.4), (25, 149.4, -21.0), (28.4, 147.0, -21.3),
       (31.0, 144.9, -21.3), (31.9, 141.6, -20.8), (32.6, 138.2, -20.2), (32.8, 134, -19.7)]
LOWER_EDGE = [(0, 153.4, -20.3), (8, 153.1, -20.35), (16, 152.2, -20.6), (21, 151.1, -21.1), (25, 149.3, -21.7), (28.4, 146.9, -22),
              (31.0, 144.8, -22), (31.9, 141.5, -21.8), (32.6, 138.1, -21.6), (32.8, 134, -21.5)]
RAIL_SOFTNESS = .6
# Creases turn over this height.
CREASE_WIDTH = .16
# Points along a crease lie close enough that none of the coarser grid slips in between two rows.
ROW_SPACING = .2
# How far above the rim the stock face starts to swell out to it.
BROW_RISE, BROW_POWER = 3.4, 2.0
# The cheek steps in under its crease, from just behind the outer opening's rim.
CHEEK_STEP, CHEEK_DROP = 1.1, .8
BROW_ROWS = (2.1, 1.7, 1.3, .95, .65, .4, .25, .1, 0, -.1, -.24, -.4, -.56, -.72, -.88)
CHEEK_FROM, CHEEK_FADE = 25.0, 2.2
FRONT_MOUTH = [(0, -10.7), (8, -10.75), (12.5, -11.1), (14.6, -12), (15.2, -13.4), (15.1, -16.5), (14.4, -18.2), (12.6, -18.9), (6, -18.85), (0, -18.85)]
# The outer opening, by station round the bumper rather than x: its face turns away from the centre.
SIDE_OPENING = [(17.3, -12.75), (20.5, -13.1), (23.5, -13.9), (23.7, -17.4), (22.7, -19.0), (17.0, -19.0)]
# The mouth's painted duct: how it narrows on its way back to a dark radiator opening.
DUCT_BACK_Y, DUCT_NARROWING = 143.6, .92
DUCT_TOP_Z, DUCT_FLOOR_Z = -10.9, -17.2
SIDE_DUCT_PAINT, DARK_DEPTH = 1.7, .35
FRONT_COLUMNS = [(0, 1.7), (11, 1.4), (15, .9), (30, .9), (32, .7), (42, .7), (44, 1), (80, 1.2)]
FRONT_SPACING = (.45, .26)
SKIN_EDGE = Edge(radius=.12, clearance=.1)

# Rear: right half of the lower edge, (x, z): level across the back, down past the corner to the
# ledge, which falls towards the wheel.
REAR_EDGE = [(0, -11.35), (14, -11.3), (21.6, -11.3), (23.2, -11.75), (24.6, -12.9), (25.6, -13.75), (28.0, -14.25), (30.6, -15.0)]
REAR_POINT_Z = -15.55
# The ledge: inches it stands outside the bumper by distance round it, and how it comes in from above.
LEDGE = [(0, 0), (23.5, 0), (26.0, .85), (30, 1.15), (38, 1.1), (44, .85)]
LEDGE_RISE, LEDGE_POWER = 2.2, 3.2
REAR_COLUMNS = [(0, 2), (15, 1.6), (20, 1), (45, 1), (80, 1.2)]
# The painted return under the back's edge: (forward, down).
RETURN = [(0, 0), (.4, .05), (1.0, .12), (1.8, .16)]
# The side fins: flat plates (y, z) under the ledges, and x at their rear and front edges.
FIN = [(-3.7, -13.95), (-2.6, -19.9), (12.2, -20.9), (12.4, -14.7)]
FIN_X, FIN_THICKNESS = ((-4, 25.0), (12.6, 23.4)), .34

# Side steps: (y, value) from the rear wheel to the front one.
STEP_TOP_Z = -12.35
REAR_DOOR_SEAM = [(48.95, -12.6), (49.4, -13.35), (50.0, -13.9), (50.45, -14.3), (50.95, -14.7), (51.6, -15.1), (52.2, -15.5), (52.95, -15.9), (53.9, -16.35), (55.3, -16.8), (57.3, -17.25)]
SILL_TOP = [(60, -17.32), (76, -17.35), (90, -17.35), (92.4, -17.3), (93.7, -16.6)]
FRONT_DOOR_SEAM = [(94.15, -15.2), (94.3, -12.6)]
# The ridge between the blocks and the hollow over the sill.
RIDGE = [(48.3, -12.0), (48.9, -14.4), (49.9, -17.2), (51.3, -19.5), (53.2, -20.55), (57, -20.95), (72, -21.15), (88.6, -21.2), (90.6, -20.9), (91.9, -19.4),
         (93.1, -16.4), (94.6, -12.0)]
RIDGE_SOFTNESS, RIDGE_BEVEL = .45, .85
CHAMFER_Z, BLOCK_X, BLOCK_FOOT_X = -14.0, 33.75, 33.45
SHELF_TOP_Z, SHELF_Z, HOLLOW_X, HOLLOW_FOOT_X = -17.25, -18.05, 32.85, 32.5
STEP_BOTTOM = [(38, -22.25), (72, -22.2), (106, -22.2)]
# The front block's lower half kicks out towards the wheel: crease height, inches, and where it has faded.
KICK_Z, KICK, KICK_FROM, KICK_TO = -18.0, .42, 98.5, 104.5
# Rows of points along the level creases: height, from, to, and the rows' distances from it.
STEP_ROWS = [(CHAMFER_Z, 40, 48, (-.115, 0, .115)), (CHAMFER_Z, 94.8, 105.2, (-.115, 0, .115)), (KICK_Z, 98, 105.2, (-.3, -.15, 0, .15, .3)),
             (SHELF_Z, 51.2, 92.2, (-.115, 0, .115, .25, .4)), (SHELF_TOP_Z, 51.2, 60, (.115, 0, -.12, -.25))]
STEP_EDGE = Edge(radius=.11, level=(1, 0, 0), clearance=.12)
STEP_RETURN, STEP_SEAT = 2.6, .1
# Above this height the rolled edge stops just inside the body side, so it cannot show in the wheel arch.
TUCK_Z, TUCK_DEPTH = -17, .25
# Heights clear of the door's lower shut line, and the gap it leaves in the body side.
SIDE_HEIGHTS = np.array([-18.6, -18.1, -17.6, -15.8, -15.2, -14.6, -14.0, -13.4, -12.8, -12.2])
FLOOR = [(27.4, -21.9), (21.8, -22.2)]


# Curves and surfaces -------------------------------------------------------------------

def relaxed(points, softness, mirror=False):
    """A smooth function through (position, value) points, held flat past its ends."""
    at, values = np.array(sorted(points), dtype=float).T
    grid = np.arange(-REACH if mirror else at[0] - 4 * softness, (REACH if mirror else at[-1] + 4 * softness) + .01, RAIL_STEP)
    curve = gaussian_smooth(np.interp(np.abs(grid) if mirror else grid, at, values), softness / RAIL_STEP, False)
    return lambda position: np.interp(np.abs(position) if mirror else position, grid, curve)


def rail(plan, points, softness=RAIL_SOFTNESS):
    """A line drawn over the bumper, as (height, distance outside the plan curve) by station."""
    stations = np.linspace(0, 55, 5501)
    line, normals = plan(stations)
    dense = resample(np.array(points, dtype=float), .25)
    nearest = [int(np.argmin(np.linalg.norm(line - point[:2], axis=1))) for point in dense]
    outside = [float((point[:2] - line[i]) @ normals[i]) for point, i in zip(dense, nearest)]
    at = stations[nearest]
    return relaxed(list(zip(at, dense[:, 2])), softness, True), relaxed(list(zip(at, outside)), softness, True)


class StockFace:
    """The stock bumper as offset(station, z) from its plan curve, exact along the height it is cut at."""

    STEP, ROWS = .25, .4

    def __init__(self, slot, plan, cut_z, low_z, reach, front):
        self.tree, self.plan, self.cut_z = reference(['Stock • ' + slot]), plan, cut_z
        self.side = -1 if front else 1
        self.stations = np.arange(0, reach, self.STEP)
        self.heights = np.arange(low_z, cut_z + 1.61, self.ROWS)
        table = np.array([[self.measure(s, z) for z in self.heights] for s in self.stations])
        for column in table.T:
            known = ~np.isnan(column)
            column[~known] = np.interp(self.stations[~known], self.stations[known], column[known])
        whole = np.vstack([table[:0:-1], table])
        self.table = smooth_table(np.concatenate([-self.stations[:0:-1], self.stations]), self.heights, whole, FACE_SOFTNESS)

    def measure(self, s, z):
        hit = self.hit(s, z)[0]
        if hit is None:
            return np.nan
        point, normal = self.plan(s)
        return float((np.array([abs(hit.x), hit.y]) - point) @ normal) if s >= 0 else np.nan

    def hit(self, s, z):
        point, normal = self.plan(s)
        outward = Vector((self.side * normal[0], normal[1], 0))
        origin = Vector((self.side * point[0], point[1], z)) + outward * 6
        return self.tree.ray_cast(origin, -outward, 9)

    def smooth(self, s, z):
        return self.table(s, np.clip(z, self.heights[0], self.heights[-1]))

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
        _, _, face, _ = self.tree.find_nearest(Vector(point), reach)
        return face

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


def stock_above(slot, collection, cut_z, shading):
    """The stock bumper above a level cut, which would otherwise lose its smooth shading there."""
    clone_stock(slot, collection, cut_z)
    for obj in collection.objects:
        if obj.type != 'MESH':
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


def barycentric(triangle, point):
    a, b, c = triangle
    matrix = np.stack([b - a, c - a], axis=1)
    u, v = np.linalg.lstsq(matrix, point - a, rcond=None)[0]
    return np.clip([1 - u - v, u, v], 0, 1)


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
    right = [(s, z) for s, z in ends]
    path = np.array([*[(-s, z) for s, z in reversed(right)], *bottom, *right], dtype=float)
    path = path[np.concatenate([[True], np.linalg.norm(np.diff(path, axis=0), axis=1) > 1e-6])]
    dense = resample(path, .05)
    smooth = gaussian_smooth(dense, .14 / .05, False)
    smooth[[0, -1]] = path[[0, -1]]
    side = resample(smooth, .3)
    top = np.column_stack([np.linspace(side[-1, 0], side[0, 0], int(2 * side[-1, 0] / .3)), np.full(int(2 * side[-1, 0] / .3), cut_z)])[1:-1]
    return np.vstack([side, top]), np.concatenate([np.isclose(side[:, 1], cut_z), np.ones(len(top), dtype=bool)])


def lofted(name, collection, grid, facing, material, closed=False, away_from=None):
    """A smooth sheet through rows of points, turned to face the point `facing`, or away from one inside it."""
    along = np.gradient(grid, axis=0)
    across = (np.roll(grid, -1, axis=1) - np.roll(grid, 1, axis=1)) if closed else np.gradient(grid, axis=1)
    normals = np.cross(along, across)
    normals /= np.maximum(np.linalg.norm(normals, axis=2, keepdims=True), 1e-9)
    rows, columns = grid.shape[:2]
    faces = [(i * columns + j, (i + 1) * columns + j, (i + 1) * columns + (j + 1) % columns, i * columns + (j + 1) % columns)
             for i in range(rows - 1) for j in range(columns if closed else columns - 1)]
    towards = grid - away_from if away_from is not None else np.asarray(facing) - grid
    if np.sum(normals * towards) < 0:
        normals, faces = -normals, [face[::-1] for face in faces]
    add_mesh(name, collection, grid.reshape(-1, 3), normals.reshape(-1, 3), faces, material)


# Front bumper --------------------------------------------------------------------------

def held_above(z, floor):
    """The height z, levelling off smoothly on its way down to `floor`."""
    return floor + LEVELLING * np.log1p(np.exp(np.clip((z - floor) / LEVELLING, -50, 50)))


def front_offset(plan, stock):
    brow_z, brow_out = rail(plan, BROW)
    foot_z, foot_out = rail(plan, FOOT)
    lip_z, lip_out = rail(plan, LIP)
    lower_z, lower_out = rail(plan, LOWER_EDGE)

    def offset(s, z):
        a = np.abs(s)
        brow, foot, lip, lower = brow_z(a), foot_z(a), lip_z(a), lower_z(a)
        stand = brow_out(a) - stock.smooth(s, held_above(brow, FACE_LOW_Z))
        reach = np.minimum(BROW_RISE, FRONT_CUT_Z - brow)
        rise = np.clip((brow + reach - z) / reach, 0, 1.1)
        above = stock.smooth(s, held_above(z, FACE_LOW_Z)) + stand * rise ** BROW_POWER
        share = np.clip((brow - z) / (brow - foot), -.1, 1.1)
        cheek = CHEEK_STEP * smoothstep((a - CHEEK_FROM) / CHEEK_FADE + .5)
        between = brow_out(a) + (foot_out(a) - brow_out(a)) * share - cheek * smoothstep((brow - z) / CHEEK_DROP) * (1 - share)
        shelf = foot_out(a) + (lip_out(a) - foot_out(a)) * np.clip((foot - z) / np.maximum(foot - lip, .2), -.3, 1.3)
        edge = lip_out(a) + (lower_out(a) - lip_out(a)) * np.clip((lip - z) / np.maximum(lip - lower, .3), -.3, 1.2)
        skin = above
        for height, below in ((brow, between), (foot, shelf), (lip, edge)):
            skin = skin + (below - skin) * smoothstep((height - z) / CREASE_WIDTH + .5)
        return skin
    return offset, brow_z, foot_z, lip_z, lower_z


def opening_duct(name, collection, rim, back, shares, materials):
    """An opening's painted walls from its rolled rim back to a dark hole."""
    towards = rim.mean(axis=0) + (0, -2, 0)
    grid = []
    for t in shares:
        row = rim + (back - rim) * t
        # The cheeks turn in at once and then run straight back; the floor climbs evenly.
        row[:, 0] = rim[:, 0] + (back[:, 0] - rim[:, 0]) * math.sin(t * math.pi / 2)
        grid.append(row)
    lofted(f'{collection.name}_{name}_Duct', collection, np.array(grid), towards, materials['paint'], True)
    middle = back.mean(axis=0)
    dark = np.stack([back, middle + (back - middle) * (.98, 1, .98) - (0, DARK_DEPTH, 0)])
    lofted(f'{collection.name}_{name}_Tunnel', collection, dark, middle, materials['backing'], True)
    plug = np.stack([dark[1], dark[1].mean(axis=0) + (dark[1] - dark[1].mean(axis=0)) * .001])
    lofted(f'{collection.name}_{name}_Back', collection, plug, middle + (0, 30, 0), materials['backing'], True)


def mouth_back(rim):
    top, floor = rim[:, 2].max(), rim[:, 2].min()
    height = (rim[:, 2] - floor) / (top - floor)
    return np.column_stack([rim[:, 0] * DUCT_NARROWING, np.full(len(rim), DUCT_BACK_Y), DUCT_FLOOR_Z + (DUCT_TOP_Z - DUCT_FLOOR_Z) * height])


def under_tray(collection, edge, inner_y, inner_z, material):
    """A dark floor from the lower edge back to the wheel wells, for low views."""
    inner = np.column_stack([edge[:, 0] * .9, np.full(len(edge), inner_y), np.full(len(edge), inner_z)])
    grid = np.array([edge + (inner - edge) * t for t in np.linspace(0, 1, 5)])
    lofted(collection.name + '_Under', collection, grid, (0, inner_y, -90), material)


def crease_rows(brow_z, foot_z, lip_z, reach):
    """Rows of points along the skin's creases and across the shelf, which is nearly level."""
    heights = [lambda s, step=step: brow_z(s) + step for step in BROW_ROWS]
    heights += [lambda s, step=step, line=line: line(s) + step for line in (foot_z, lip_z) for step in (.1, 0, -.1)]
    heights += [lambda s, share=share: foot_z(s) + (lip_z(s) - foot_z(s)) * share for share in (.38, .62)]
    s = np.linspace(-reach, reach, int(2 * reach / ROW_SPACING) | 1)
    return [np.stack([s, height(s)], axis=1) for height in heights]


def front_bumper(collection, materials):
    shading = StockShading('bumper-front')
    stock_above('bumper-front', collection, FRONT_CUT_Z, shading)
    plan = bumper_plan('bumper-front', -9.5, 1, 132.5)
    stock = StockFace('bumper-front', plan, FRONT_CUT_Z, -14, 42, True)
    raw, brow_z, foot_z, lip_z, lower_z = front_offset(plan, stock)
    surface = moved_out(plan, stock.seated(raw))
    ends = arch_stations(surface, bumper_arch('bumper-front', np.arange(-20, -7.4, .5)), np.linspace(float(lower_z(41)), FRONT_CUT_Z, 44))
    bottom = [(s, float(lower_z(s))) for s in np.linspace(.6 - ends[0][0], ends[0][0] - .6, 200)]
    outline, flush = skin_outline(ends, bottom, FRONT_CUT_Z)
    half = stations_of(surface, FRONT_MOUTH)[:, 0]
    right = [(abs(s), z) for s, (_, z) in zip(half, FRONT_MOUTH)]
    mouth = rounded_loop([(-s, z) for s, z in right[1:]] + [(s, z) for s, z in reversed(right[:-1])] + [(0, right[0][1])], .45, .3)
    side = rounded_loop(SIDE_OPENING, .65, .26)
    openings = [mouth, side, mirrored(side)]
    reach = ends[0][0] - .25
    name = collection.name + '_Bumper'
    nose_skin(name, collection, surface, outline, openings, materials['paint'], flush, (), crease_rows(brow_z, foot_z, lip_z, reach), columns=FRONT_COLUMNS, spacing=FRONT_SPACING, edge=SKIN_EDGE)
    shade_like_stock(collection.objects[name], shading, FRONT_CUT_Z)
    for (label, back_of), rim in zip((('Mouth', mouth_back), ('DuctA', side_back), ('DuctB', side_back)), rolled_rims(openings, surface)):
        opening_duct(label, collection, rim, back_of(rim), np.linspace(0, 1, 15 if label == 'Mouth' else 4), materials)
    stations = np.linspace(.3 - ends[0][0], ends[0][0] - .3, 161)
    edge = surface(stations, lower_z(stations)) - (0, .4, 0)
    under_tray(collection, edge * (.985, 1, 1) + (0, 0, .02), 133.6, -20.6, materials['backing'])


def side_back(rim):
    middle = rim.mean(axis=0)
    return middle + (rim - middle) * (.95, .35, .95) - (0, SIDE_DUCT_PAINT, 0)


def rolled_rims(openings, surface):
    """The inner end of each opening's rolled edge, as the skin leaves it."""
    return [rolled_edge(loop[::-1], surface, 0, SKIN_EDGE)[-1][0] for loop in openings]


# Rear bumper ---------------------------------------------------------------------------

def rear_offset(stock, lower_z):
    ledge = relaxed(LEDGE, .9, True)

    def offset(s, z):
        rise = np.clip((lower_z(s) + LEDGE_RISE - z) / LEDGE_RISE, 0, 1.1)
        return stock.smooth(s, held_above(z, REAR_LOW_Z)) + ledge(s) * rise ** LEDGE_POWER
    return offset


def fin(name, collection, side, materials):
    """One flat plate with crisp round edges, hung just inside the ledge."""
    outline = rounded_loop(FIN, .18, .5)
    x = np.interp(outline[:, 0], *np.array(FIN_X).T)
    middle = outline.mean(axis=0)
    rings = []
    for inset, across in ((1, 0), (.03, 0), (0, .06), (0, .94), (.03, 1), (1, 1)):
        ring = outline + (middle - outline) * (inset if inset == 1 else inset * 1.2) * (.999 if inset == 1 else 1)
        rings.append(np.column_stack([x if inset != 1 else np.interp(ring[:, 0], *np.array(FIN_X).T), ring]) - np.array([FIN_THICKNESS * across, 0, 0]))
    rings = np.array(rings) * (side, 1, 1)
    lofted(name, collection, rings[2:4], None, materials['paint'], True, rings.mean(axis=(0, 1)))
    lofted(name + '_Outer', collection, rings[:3], (side * 90, 4, -17), materials['paint'], True)
    lofted(name + '_Inner', collection, rings[3:], (-side * 90, 4, -17), materials['paint'], True)


def rear_bumper(collection, materials):
    shading = StockShading('bumper-rear')
    stock_above('bumper-rear', collection, REAR_CUT_Z, shading)
    plan = bumper_plan('bumper-rear', -9.5, -1, 13.0)
    stock = StockFace('bumper-rear', plan, REAR_CUT_Z, -15, 43, False)
    level = moved_out(plan, lambda s, z: stock.smooth(s, held_above(z, REAR_LOW_Z)), False)
    stations = [abs(s) for s in stations_of(level, REAR_EDGE)[:, 0]]
    lower_z = relaxed([*zip(stations, (z for _, z in REAR_EDGE)), (max(stations) + 9, REAR_POINT_Z), (50, REAR_POINT_Z)], .4, True)
    surface = moved_out(plan, stock.seated(rear_offset(stock, lower_z)), False)
    ends = arch_stations(surface, bumper_arch('bumper-rear', np.arange(-18, -7.4, .5)), np.linspace(float(lower_z(41)), REAR_CUT_Z, 26))
    bottom = [(s, float(lower_z(s))) for s in np.linspace(.5 - ends[0][0], ends[0][0] - .5, 420)]
    outline, flush = skin_outline(ends, bottom, REAR_CUT_Z)
    name = collection.name + '_Bumper'
    nose_skin(name, collection, surface, outline, [], materials['paint'], flush, columns=REAR_COLUMNS, spacing=(.5, .28), edge=SKIN_EDGE)
    shade_like_stock(collection.objects[name], shading, REAR_CUT_Z)

    across = np.linspace(-1, 1, 141) * (stations[3] + .4)
    foot = surface(across, lower_z(across))
    inward = np.column_stack([-foot[:, 0] * .03, np.ones(len(foot)), np.zeros(len(foot))])
    grid = np.array([foot + (0, .1, -.1) + inward * forward - (0, 0, down) for forward, down in RETURN])
    lofted(collection.name + '_Return', collection, grid, (0, -5, -60), materials['paint'])
    # Behind the cut everything is dark: a roof, then a wall down to the floor.
    wide = np.linspace(-24.2, 24.2, len(foot))
    roof = np.array([grid[-1], np.column_stack([wide, np.full(len(foot), 11.8), np.full(len(foot), -11.6)])])
    lofted(collection.name + '_Roof', collection, roof, (0, 0, -60), materials['backing'])
    wall = np.array([roof[-1], np.column_stack([wide * .97, np.full(len(foot), 12.6), np.full(len(foot), -20.2)])])
    lofted(collection.name + '_Back', collection, wall, (0, -60, -20), materials['backing'])

    outer = np.linspace(stations[3], ends[0][0] - .3, 50)
    for side, letter in ((1, 'R'), (-1, 'L')):
        edge = surface(outer, lower_z(outer)) * (.988, 1, 1) + (0, .25, -.08)
        inner = np.column_stack([np.linspace(23.6, 23.2, 50), np.maximum(edge[:, 1] + .6, np.linspace(-3.4, 12.7, 50)), edge[:, 2] + .15])
        lofted(f'{collection.name}_Under{letter}', collection, np.array([edge, inner]) * (side, 1, 1), (side * 28, 5, -90), materials['paint'])
        fin(f'{collection.name}_Fin{letter}', collection, side, materials)


# Side steps ----------------------------------------------------------------------------

def body_side(arches):
    """The stock body side beside and below the door as a smooth x(y, z), without its shut lines."""
    body = body_skin()
    ys = np.arange(39.0, 106.01, .5)
    depths = np.empty((len(ys), len(SIDE_HEIGHTS)))
    for j, z in enumerate(SIDE_HEIGHTS):
        rear, front = (float(np.interp(z, arches[:, 0], arches[:, i])) for i in (1, 2))
        on_body = (ys > rear + .4) & (ys < front - .4)
        xs = np.array([(body.ray_cast(Vector((50, y, z)), Vector((-1, 0, 0)), 50)[0] or Vector()).x for y in ys[on_body]])
        padded = np.pad(xs, 3, 'edge')
        widest = np.max([padded[k:len(xs) + k] for k in range(7)], axis=0)
        depths[:, j] = np.interp(ys, ys[on_body], gaussian_smooth(widest, 3, False))
    middle = SIDE_HEIGHTS.mean()
    curves = np.polynomial.polynomial.polyfit(SIDE_HEIGHTS - middle, depths.T, 2)
    return lambda y, z: sum(np.interp(y, ys, curve) * (z - middle) ** power for power, curve in enumerate(curves))


class Ridge:
    """How far a point lies from the ridge: positive on the blocks and below, negative in the hollow over the sill."""

    def __init__(self):
        dense = resample(np.array(RIDGE, dtype=float), .05)
        self.line = gaussian_smooth(dense, RIDGE_SOFTNESS / .05, False)
        self.region = np.vstack([self.line, (94.6, 0), (48.3, 0)])

    def rows(self):
        """Rows of points along the bevel, evenly across it."""
        line = resample(self.line, .35)
        slope = np.gradient(line, axis=0)
        across = np.stack([-slope[:, 1], slope[:, 0]], axis=1) / np.linalg.norm(slope, axis=1, keepdims=True)
        return [line + across * RIDGE_BEVEL * share for share in (-.66, -.5, -.33, -.16, 0, .16, .33, .5, .66)]

    def __call__(self, y, z):
        points = np.stack([y, z], axis=1)
        start, span = self.line[:-4:4], self.line[4::4] - self.line[:-4:4]
        distance = []
        for some in np.array_split(points, len(points) // 3000 + 1):
            to_point = some[:, None] - start
            share = np.clip(np.sum(to_point * span, axis=2) / np.sum(span ** 2, axis=1), 0, 1)
            distance.append(np.min(np.linalg.norm(to_point - share[..., None] * span, axis=2), axis=1))
        distance = np.concatenate(distance)
        return np.where(inside(points, self.region), -distance, distance)


def step_shape(body, ridge):
    bottom_z = relaxed(STEP_BOTTOM, 2.5)

    def shape(y, z):
        seat = body(y, np.maximum(z, -17.6)) + STEP_SEAT
        # The blocks: a chamfer off the body, then a face that leans in a little to its foot.
        chamfer = seat + (BLOCK_X - seat) * np.clip((STEP_TOP_Z - z) / (STEP_TOP_Z - CHAMFER_Z), 0, 1.1)
        face = BLOCK_X + (BLOCK_FOOT_X - BLOCK_X) * np.clip((CHAMFER_Z - z) / 8, -.1, 1.1)
        block = chamfer + (face - chamfer) * smoothstep((CHAMFER_Z - z) / CREASE_WIDTH + .5)
        block = block + KICK * smoothstep((y - KICK_FROM) / (KICK_TO - KICK_FROM)) * smoothstep((KICK_Z - z) / .55 + .5)
        # The hollow: a shelf out from under the door, then a face leaning in to the ridge.
        shelf = seat + (HOLLOW_X - seat) * smoothstep(np.clip((SHELF_TOP_Z - z) / (SHELF_TOP_Z - SHELF_Z), 0, 1.1) * .5) * 2
        wall = HOLLOW_X + (HOLLOW_FOOT_X - HOLLOW_X) * np.clip((SHELF_Z - z) / 3, -.1, 1)
        hollow = shelf + (wall - shelf) * smoothstep((SHELF_Z - z) / CREASE_WIDTH + .5)
        return hollow + (block - hollow) * smoothstep(ridge(y, z) / RIDGE_BEVEL + .5)
    return shape, bottom_z


def skirts(collection, materials):
    arches = np.array(sorted(side_arches(np.arange(-18.5, -11.4, .5))))
    rear = lambda z: float(np.interp(z, arches[:, 0], arches[:, 1])) - .05
    front = lambda z: float(np.interp(z, arches[:, 0], arches[:, 2])) + .05
    ridge = Ridge()
    body = body_side(arches)
    shape, bottom_z = step_shape(body, ridge)
    inset = STEP_EDGE.radius
    low, high = float(bottom_z(72)) + inset, STEP_TOP_Z - inset
    ends = [[(edge(z) + side * (inset - .02), z) for z in np.linspace(low, high, 34)] for edge, side in ((rear, 1), (front, -1))]
    bottom = [(y, float(bottom_z(y)) + inset) for y in np.linspace(ends[0][0][0], ends[1][0][0], 200)]
    rear_seam = [(y - inset * .8, z - inset * .4) for y, z in REAR_DOOR_SEAM]
    front_seam = [(y + inset * .8, z - inset * .4) for y, z in FRONT_DOOR_SEAM]
    top = front_seam[::-1] + [(y, z - inset) for y, z in SILL_TOP][::-1] + rear_seam[::-1]
    outline = rounded_loop([*bottom[1:-1], *ends[1], *top, *ends[0][::-1]], .07, .3)
    # Rows of points along the ridge's bevel and the level creases of the blocks and the shelf.
    level = lambda z, start, end: np.column_stack([np.arange(start, end, ROW_SPACING), np.full(len(np.arange(start, end, ROW_SPACING)), z)])
    lines = ridge.rows() + [level(z + step, start, end) for z, start, end, steps in STEP_ROWS for step in steps]
    right = lambda y, z: np.stack([shape(y, z), y, z], axis=1)
    left = lambda y, z: np.stack([-shape(-y, z), -y, z], axis=1)
    for letter, surface, turn, side in (('R', right, lambda loop: loop, 1), ('L', left, mirrored, -1)):
        step_panel(f'{collection.name}_Skirt{letter}', collection, surface, turn(outline), [turn(line) for line in lines], materials['paint'], body)
        ys = np.linspace(ends[0][0][0] + .1, ends[1][0][0] - .1, 60)
        edge = np.column_stack([shape(ys, bottom_z(ys)) - .35, ys, bottom_z(ys) + .06])
        rows = [edge, *(np.column_stack([np.full(60, x), 72 + (ys - 72) * .95, np.full(60, z)]) for x, z in FLOOR)]
        lofted(f'{collection.name}_Under{letter}', collection, np.array(rows) * (side, 1, 1), (side * 27, 72, -90), materials['backing'])


def step_panel(name, collection, surface, outline, rows, material, body):
    """A panel with `rows` of points along its creases, its edge rolled straight into the car."""
    sheet, triangles = creased_sheet(outline, [], (), rows, (.8, .3), STEP_EDGE.clearance)
    positions, normals, _, _ = surface_frame(surface, sheet)
    stacked, shaded, faces, count = [positions], [normals], triangles.tolist(), len(outline)
    total, previous, following = len(sheet), np.arange(count), np.roll(np.arange(count), -1)
    for ring_positions, ring_normals in rolled_edge(outline, surface, STEP_RETURN, STEP_EDGE):
        x, y, z = ring_positions.T
        ring_positions[:, 0] = np.where(z > TUCK_Z, np.sign(x) * np.maximum(np.abs(x), body(y, z) - TUCK_DEPTH), x)
        ring = total + np.arange(count)
        total += count
        stacked.append(ring_positions)
        shaded.append(ring_normals)
        faces += [(previous[i], ring[i], ring[j], previous[j]) for i, j in enumerate(following)]
        previous = ring
    add_mesh(name, collection, np.vstack(stacked), np.vstack(shaded), faces, material)


KIT = {
    ('NoProNBFront', 'bumper-front'): front_bumper,
    ('NoProNBRear', 'bumper-rear'): rear_bumper,
    ('NoProNBSkirts', 'skirts'): skirts,
}
build_nb_kit(KIT, VALUE)
