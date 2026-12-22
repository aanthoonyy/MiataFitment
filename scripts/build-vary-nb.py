"""Create Garage Vary Type-N inspired parts for the NB1 on its stock mounting surfaces.

blender -b --python-exit-code 1 --python scripts/build-vary-nb.py -- public

Front bumper, side steps and rear bumper. Each photo's camera was fitted to the car's lamps,
seams and arches; the points listed here were then triangulated between the maker's photos
and three owners' cars. Lengths are the model's inches: X spans the car, +Y is forward, Z is up.
"""
import math
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from crease_panels import both_sides, creased_sheet, moved_out, nose_skin, stations_of  # noqa: E402
from kit_panels import (  # noqa: E402
    Edge, add_mesh, body_skin, bumper_plan, clone_stock, gaussian_smooth, panel, reference, resample, rolled_edge,
    rounded_loop, smoothstep, surface_frame,
)
from nb_panels import build_nb_kit, bumper_arch, side_arches  # noqa: E402

VALUE = 'garage-vary-n-nb'
REACH = 60
RAIL_STEP = .1

# The stock face, lamps' surrounds and seams stay above these heights. The new skin starts on the
# cut's own edge, and takes up the stock shading over the first couple of inches.
FRONT_CUT_Z, REAR_CUT_Z = -8.2, -9.2
SEAM_FADE, SHADE_FADE = 1.3, 2.2

# Front: (x, y, z) along the crease of the canard, the crease of the skirt below it and the lower
# edge, from the wheel arch to the centre. In the middle they are the lip's edges.
CANARD = [(32.6, 136.8, -10.9), (31.9, 138.2, -13.5), (30.9, 140.2, -15.6), (29.4, 142.8, -17.0), (27.5, 145.4, -17.8), (25.1, 147.8, -18.2),
          (22.3, 149.8, -18.4), (19.5, 151.2, -18.4), (16, 152.1, -18.3), (8, 153.1, -18.2), (0, 153.4, -18.2)]
SKIRT = [(33.5, 134, -18.3), (33, 139, -18.4), (32.1, 142.2, -18.8), (30.8, 144.6, -19.2), (29, 146.8, -19.5), (27, 148.8, -19.7), (24.5, 150.4, -19.7),
         (21.5, 151.6, -19.6), (18, 152.4, -19.35), (8, 153.55, -18.95), (0, 153.8, -18.8)]
LOWER_EDGE = [(33.7, 134, -21.5), (33.1, 139.5, -21.35), (31.9, 143.2, -21.2), (30.2, 146.2, -21.05), (27.5, 149, -21), (24, 151, -20.95), (20, 152.1, -20.9),
              (17.5, 152.5, -20.7), (14, 152.8, -20.35), (8, 153.5, -19.95), (0, 153.8, -19.7)]
RAIL_SOFTNESS = 1.3
# How far above the canard's crease the skin starts to swell, and what share of that it falls back under it.
CANARD_SWELL, CANARD_POWER = (3.6, 4.6), 2.3
CANARD_UNDERCUT = [(0, 0), (18, 0), (22, .18), (27, .5), (31, .85), (34, 1), (41, 1)]
UNDERCUT_DROP = .45
# Behind its point the canard is gone again.
CANARD_END_Y, CANARD_END = 136.4, 1.6
# The nose above the mouth stands out a little from the stock one: (distance round the nose, inches).
NOSE_SWELL = [(0, .55), (16, .75), (23, .8), (30, .35), (36, 0), (41, 0)]
FRONT_MOUTH = [(0, -10.0), (8, -10.05), (13, -10.15), (17, -10.35), (20, -10.8), (21.5, -11.9), (21.4, -13.3), (20.4, -14.9), (18.8, -16.6), (17.2, -17.7), (15, -18.35), (8, -18.4), (0, -18.4)]
# The mouth's painted duct: how it narrows on its way back to a dark radiator opening.
DUCT_BACK_Y, DUCT_NARROWING = 144.9, .885
DUCT_TOP_Z, DUCT_FLOOR_Z = -10.5, -16.0
FRONT_COLUMNS = [(0, 1.7), (12, 1.5), (18, 1), (29, 1), (32, .5), (39, .5), (41, 1), (80, 1.2)]
FRONT_SPACING = (.42, .24)
SKIN_EDGE = Edge(radius=.12, clearance=.1)

# Rear: right half of the opening's edge, then the lower edge out to its point at the wheel.
REAR_OPENING = [(0, -11.3), (12, -11.35), (19.6, -11.45), (21.9, -11.75), (23.4, -12.4), (24.4, -13.4), (25.0, -14.6)]
REAR_LOWER = [(26.4, -15.6), (28.6, -16.15), (31.0, -16.35)]
REAR_POINT_Z = -16.4
# Inches outside the stock plan curve at the lower edge, by distance round the bumper; the flare starts at this height.
REAR_FLARE = [(0, 0), (24, 0), (27, .15), (31, .5), (36, .85), (44, 1.15)]
REAR_FLARE_TOP_Z, REAR_FLARE_POWER = -11.6, 2.0
REAR_COLUMNS = [(0, 2), (15, 1.6), (20, 1), (45, 1), (80, 1.2)]
# The painted return curling down and forward behind the opening's top edge: (forward, down).
RETURN = [(0, 0), (.5, .1), (1.1, .35), (1.9, .8), (2.6, 1.3), (2.85, 1.38), (3.1, 1.25)]
# Where the return shrinks away into the opening's corners.
RETURN_ENDS = [(0, 1), (19.5, 1), (24.6, .1), (30, .1)]
# The hollow fins, as sections at their top and foot: a flat rear face that widens downwards from the
# opening's corner, an outer side and a longer inner one.
FIN_TOP = [(24.35, -3.6, -13.7), (24.75, -3.55, -13.7), (28.0, 4.0, -14.6), (24.6, 12.4, -15.2)]
FIN_FOOT = [(22.3, -1.5, -21.0), (28.0, -.9, -20.8), (28.4, 4.2, -20.7), (23.0, 12.6, -20.7)]
FIN_CORNER, FIN_LIP = .16, .22
TIP_CENTER, TIP_LENGTH, TIP_RADIUS = (18.2, -1.6, -15.9), 7.0, 1.35

# Side steps: (y, value) from the rear wheel to the front one.
STEP_TOP = [(39.6, -13.35), (49.5, -13.35)]
DOOR_SEAM = [(49.75, -13.6), (50.0, -13.9), (50.45, -14.3), (50.95, -14.7), (51.6, -15.1), (52.2, -15.5), (52.95, -15.9), (53.9, -16.35), (55.3, -16.8), (57.3, -17.25)]
SILL_TOP = [(60, -17.32), (76, -17.35), (90, -17.35), (94, -17.2), (98, -17.05), (105, -17.0)]
SHELF_Z = [(38, -15.4), (42, -15.75), (46, -16.5), (50, -17.45), (55, -18.35), (62, -18.8), (72, -18.95), (90, -18.75), (106, -18.6)]
BLADE_Z = [(38, -20.35), (46, -20.6), (56, -20.75), (68, -20.55), (82, -20.15), (94, -19.75), (106, -19.35)]
STEP_BOTTOM = [(38, -22.6), (72, -22.45), (106, -22.3)]
SHELF_X = [(38, 33.55), (46, 33.2), (54, 32.65), (64, 32.4), (84, 32.55), (106, 32.95)]
HOLLOW_X = [(38, 32.7), (46, 32.25), (56, 31.75), (76, 31.75), (92, 32.05), (106, 32.45)]
BLADE_X = [(38, 33.0), (50, 32.45), (72, 32.25), (92, 32.6), (106, 32.95)]
BOTTOM_X = [(38, 33.8), (46, 33.45), (60, 33.05), (76, 33.05), (94, 33.4), (106, 33.75)]
STEP_EDGE = Edge(radius=.11, level=(1, 0, 0), clearance=.12)
STEP_RETURN, STEP_SEAT = 2.6, .12
# Heights clear of the door's lower shut line, and the gap it leaves in the body side.
SIDE_HEIGHTS = np.array([-18.6, -18.1, -17.6, -15.8, -15.2, -14.6, -14.0, -13.4, -12.8, -12.2])
FLOOR = [(27.4, -22.15), (21.8, -22.3)]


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
        whole = gaussian_smooth(gaussian_smooth(whole, 1.6 / self.STEP, False).T, .8 / self.ROWS, False).T
        self.table = whole[len(table) - 1:]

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


def lofted(name, collection, grid, facing, material, closed=False):
    """A smooth sheet through rows of points, turned to face the point `facing`."""
    along = np.gradient(grid, axis=0)
    across = (np.roll(grid, -1, axis=1) - np.roll(grid, 1, axis=1)) if closed else np.gradient(grid, axis=1)
    normals = np.cross(along, across)
    normals /= np.maximum(np.linalg.norm(normals, axis=2, keepdims=True), 1e-9)
    rows, columns = grid.shape[:2]
    faces = [(i * columns + j, (i + 1) * columns + j, (i + 1) * columns + (j + 1) % columns, i * columns + (j + 1) % columns)
             for i in range(rows - 1) for j in range(columns if closed else columns - 1)]
    if np.sum(normals * (np.asarray(facing) - grid)) < 0:
        normals, faces = -normals, [face[::-1] for face in faces]
    add_mesh(name, collection, grid.reshape(-1, 3), normals.reshape(-1, 3), faces, material)


def lathe(name, collection, center, profile, material, segments=36):
    """A round part along Y from (y, radius) points."""
    angles = np.linspace(0, 2 * math.pi, segments, endpoint=False)
    rings = np.stack([np.cos(angles), 0 * angles, np.sin(angles)], axis=1)
    profile = np.array(profile, dtype=float)
    slope = np.gradient(profile, axis=0)
    positions = np.vstack([rings * radius + (0, y, 0) for y, radius in profile]) + center
    normals = np.vstack([rings * -dy + (0, dr, 0) for dy, dr in slope])
    normals /= np.maximum(np.linalg.norm(normals, axis=1, keepdims=True), 1e-9)
    faces = [(i * segments + j, i * segments + (j + 1) % segments, (i + 1) * segments + (j + 1) % segments, (i + 1) * segments + j)
             for i in range(len(profile) - 1) for j in range(segments)]
    add_mesh(name, collection, positions, normals, faces, material)


# Front bumper --------------------------------------------------------------------------

def front_offset(plan, stock):
    canard_z, canard_out = rail(plan, CANARD)
    skirt_z, skirt_out = rail(plan, SKIRT)
    lower_z, lower_out = rail(plan, LOWER_EDGE)
    undercut = relaxed(CANARD_UNDERCUT, 1.5, True)
    swell = relaxed(NOSE_SWELL, 2, True)
    swell_height = relaxed([(0, CANARD_SWELL[0]), (24, CANARD_SWELL[0]), (32, CANARD_SWELL[1]), (41, CANARD_SWELL[1])], 2, True)

    def offset(s, z):
        a = np.abs(s)
        face = stock.smooth(s, np.maximum(z, -12)) + swell(a) * smoothstep((-9 - z) / 2.6)
        ahead = smoothstep((plan(a)[0][:, 1] - CANARD_END_Y) / CANARD_END + .5)
        crease, foot, bottom = canard_z(a), skirt_z(a), lower_z(a)
        face_at_crease = stock.smooth(s, np.maximum(crease, -12)) + swell(a) * smoothstep((-9 - crease) / 2.6)
        stand = (canard_out(a) - face_at_crease) * ahead
        rise = np.clip((crease + swell_height(a) - z) / swell_height(a), 0, 1.15)
        above = face + stand * rise ** CANARD_POWER
        # Below the crease: back under it, then out again to the skirt's own crease.
        crest, tuck = face_at_crease + stand, stand * undercut(a)
        reach = np.maximum(crease - foot, .5)
        share = np.clip((crease - z) / reach, 0, 1)
        step = smoothstep((crease - z) / np.minimum(UNDERCUT_DROP, reach * .6))
        between = crest - tuck * step + (skirt_out(a) - crest + tuck) * share ** (1 + .7 * smoothstep((a - 17) / 7))
        below = skirt_out(a) + (lower_out(a) - skirt_out(a)) * np.clip((foot - z) / np.maximum(foot - bottom, .3), 0, 1.3)
        skin = np.where(z > crease, above, between)
        mix = smoothstep((foot - z) / .3 + .5)
        return skin * (1 - mix) + below * mix
    return offset, canard_z, skirt_z, lower_z


def crease_rows(height, reach, start=0.0):
    s = np.linspace(start, reach, 1201)
    right = resample(np.stack([s, height(s)], axis=1), .24)
    return [np.vstack([right[:0:-1] * (-1, 1), right])] if start == 0 else [right, right[::-1] * (-1, 1)]


def mouth_duct(collection, rim, materials):
    """The painted floor, cheeks and roof of the mouth, running back to a dark opening."""
    top, floor = rim[:, 2].max(), rim[:, 2].min()
    height = (rim[:, 2] - floor) / (top - floor)
    back = np.column_stack([rim[:, 0] * DUCT_NARROWING, np.full(len(rim), DUCT_BACK_Y), DUCT_FLOOR_Z + (DUCT_TOP_Z - DUCT_FLOOR_Z) * height])
    # The cheeks turn in at once and then run straight back; the floor climbs evenly.
    shares = np.linspace(0, 1, 15)
    grid = []
    for t in shares:
        row = rim + (back - rim) * t
        row[:, 0] = rim[:, 0] + (back[:, 0] - rim[:, 0]) * math.sin(t * math.pi / 2)
        grid.append(row)
    lofted(collection.name + '_Mouth_Duct', collection, np.array(grid), (0, 150, -14), materials['paint'], True)
    dark = np.stack([back, back * (.99, 1, 1) - (0, 2.4, 0)])
    lofted(collection.name + '_Mouth_Tunnel', collection, dark, (0, 143, -13.5), materials['backing'], True)
    plug = np.stack([dark[1], dark[1].mean(axis=0) + (dark[1] - dark[1].mean(axis=0)) * .02])
    lofted(collection.name + '_Mouth_Back', collection, plug, (0, 160, -13.5), materials['backing'], True)


def under_tray(collection, edge, inner_y, inner_z, material):
    """A dark floor from the lower edge back to the wheel wells, for low views."""
    inner = np.column_stack([edge[:, 0] * .93, np.full(len(edge), inner_y), np.full(len(edge), inner_z)])
    grid = np.array([edge + (inner - edge) * t for t in np.linspace(0, 1, 5)])
    lofted(collection.name + '_Under', collection, grid, (0, inner_y, -90), material)


def front_bumper(collection, materials):
    shading = StockShading('bumper-front')
    stock_above('bumper-front', collection, FRONT_CUT_Z, shading)
    plan = bumper_plan('bumper-front', -9.5, 1, 132.5)
    stock = StockFace('bumper-front', plan, FRONT_CUT_Z, -14, 42, True)
    raw, canard_z, skirt_z, lower_z = front_offset(plan, stock)
    surface = moved_out(plan, stock.seated(raw))
    ends = arch_stations(surface, bumper_arch('bumper-front', np.arange(-20, -7.4, .5)), np.linspace(-21.4, FRONT_CUT_Z, 40))
    bottom = [(s, float(lower_z(s))) for s in np.linspace(.6 - ends[0][0], ends[0][0] - .6, 160)]
    outline, flush = skin_outline(ends, bottom, FRONT_CUT_Z)
    half = stations_of(surface, FRONT_MOUTH)[:, 0]
    right = [(abs(s), z) for s, (_, z) in zip(half, FRONT_MOUTH)]
    mouth = rounded_loop([(-s, z) for s, z in right[1:]] + [(s, z) for s, z in reversed(right[:-1])] + [(0, right[0][1])], .8, .3)
    canard_end = float(np.interp(-(CANARD_END_Y - .4), -plan(np.linspace(0, 50, 2001))[0][:, 1], np.linspace(0, 50, 2001)))
    creases = [*crease_rows(canard_z, canard_end, 17), *crease_rows(lambda s: canard_z(s) - UNDERCUT_DROP, canard_end, 17), *crease_rows(skirt_z, ends[0][0] - .2)]
    name = collection.name + '_Bumper'
    nose_skin(name, collection, surface, outline, [mouth], materials['paint'], flush, creases, columns=FRONT_COLUMNS, spacing=FRONT_SPACING, edge=SKIN_EDGE)
    shade_like_stock(collection.objects[name], shading, FRONT_CUT_Z)
    # The skin's last ring of points is the mouth's rolled rim.
    rim = np.array([vertex.co for vertex in collection.objects[name].data.vertices[-len(mouth):]])
    mouth_duct(collection, rim, materials)
    stations = np.linspace(.3 - ends[0][0], ends[0][0] - .3, 121)
    edge = surface(stations, lower_z(stations)) - (0, .5, 0)
    under_tray(collection, edge * (.985, 1, 1) + (0, 0, .02), 133.6, -20.6, materials['backing'])


# Rear bumper ---------------------------------------------------------------------------

def rear_offset(stock, lower_z):
    flare = relaxed(REAR_FLARE, 1.5, True)

    def offset(s, z):
        face = stock.smooth(s, np.maximum(z, -12.6))
        # Over the opening there is nothing to flare, and beside it the flare comes in gently.
        depth = REAR_FLARE_TOP_Z - lower_z(np.abs(s))
        height = np.clip((REAR_FLARE_TOP_Z - z) / np.maximum(depth, 3), 0, 1.2)
        low = stock.smooth(s, np.full_like(z, -12.6))
        share = smoothstep((np.abs(s) - 23.5) / 5)
        return face + (flare(s) - low) * share * height ** REAR_FLARE_POWER
    return offset


def fin(name, collection, side, materials):
    """One upright wedge with crisp corners, dark inside its foot."""
    shares = np.linspace(0, 1, 9)
    corners = np.array([np.array(FIN_TOP) + (np.array(FIN_FOOT) - FIN_TOP) * t for t in shares])
    rings = np.array([section_ring(section) for section in corners])
    middle = rings[-1].mean(axis=0)
    lip = middle + (rings[-1] - middle) * (1 - FIN_LIP / 4) + (0, 0, .02)
    lofted(name, collection, rings * (side, 1, 1), (side * 60, -60, -17), materials['paint'], True)
    lofted(name + '_Lip', collection, np.stack([rings[-1], lip]) * (side, 1, 1), (side * 25, 4, -90), materials['paint'], True)
    floor = np.stack([lip, middle + (lip - middle) * .02]) * (side, 1, 1)
    lofted(name + '_Floor', collection, floor, (side * 25, 4, -90), materials['backing'], True)


def section_ring(corners):
    """A four-cornered section with small round corners, the same number of points on every one."""
    points = []
    for before, corner, after in zip(np.roll(corners, 1, axis=0), corners, np.roll(corners, -1, axis=0)):
        size = [min(FIN_CORNER, .4 * float(np.linalg.norm(other - corner))) for other in (before, after)]
        start, end = (corner + (other - corner) / np.linalg.norm(other - corner) * length for other, length in zip((before, after), size))
        points += [start * (1 - t) ** 2 + 2 * corner * t * (1 - t) + end * t ** 2 for t in np.linspace(0, 1, 7)]
    return np.array(points)


def rear_bumper(collection, materials):
    shading = StockShading('bumper-rear')
    stock_above('bumper-rear', collection, REAR_CUT_Z, shading)
    plan = bumper_plan('bumper-rear', -9.5, -1, 13.0)
    stock = StockFace('bumper-rear', plan, REAR_CUT_Z, -14, 43, False)
    level = moved_out(plan, lambda s, z: stock.smooth(s, np.maximum(z, -12.6)), False)
    edge_points = REAR_OPENING + REAR_LOWER
    stations = [abs(s) for s in stations_of(level, edge_points)[:, 0]]
    reach = max(stations)
    lower_z = relaxed([*zip(stations, (z for _, z in edge_points)), (reach + 4, REAR_POINT_Z), (50, REAR_POINT_Z)], .45, True)
    surface = moved_out(plan, stock.seated(rear_offset(stock, lower_z)), False)
    ends = arch_stations(surface, bumper_arch('bumper-rear', np.arange(-18, -7.4, .5)), np.linspace(REAR_POINT_Z, REAR_CUT_Z, 26))
    bottom = [(s, float(lower_z(s))) for s in np.linspace(.5 - ends[0][0], ends[0][0] - .5, 420)]
    outline, flush = skin_outline(ends, bottom, REAR_CUT_Z)
    name = collection.name + '_Bumper'
    nose_skin(name, collection, surface, outline, [], materials['paint'], flush, columns=REAR_COLUMNS, spacing=(.5, .3), edge=SKIN_EDGE)
    shade_like_stock(collection.objects[name], shading, REAR_CUT_Z)

    across = np.linspace(-1, 1, 141) * (stations[REAR_OPENING.index((24.4, -13.4))] + .3)
    foot = surface(across, lower_z(across))
    inward = np.column_stack([-foot[:, 0] * .035, np.ones(len(foot)), np.zeros(len(foot))])
    hang = relaxed(RETURN_ENDS, .8, True)(foot[:, 0])
    grid = np.array([foot + (0, .1, -.1) + inward * forward - np.outer(hang * down, (0, 0, 1)) for forward, down in RETURN])
    lofted(collection.name + '_Return', collection, grid, (0, -40, -40), materials['paint'])
    roof = np.array([grid[-1] * (.985, 1, 1), np.column_stack([grid[-1][:, 0] * .96, np.full(len(foot), 4.0), np.full(len(foot), -11.6)])])
    lofted(collection.name + '_Roof', collection, roof, (0, 0, -60), materials['backing'])
    wall = np.array([roof[-1], np.column_stack([grid[-1][:, 0] * .92, np.full(len(foot), 12.3), np.full(len(foot), -19.8)])])
    lofted(collection.name + '_Back', collection, wall, (0, -60, -20), materials['backing'])

    outer = np.linspace(stations[REAR_OPENING.index((25.0, -14.6))], ends[0][0] - .3, 40)
    for side, letter in ((1, 'R'), (-1, 'L')):
        edge = surface(outer, lower_z(outer)) * (.985, 1, 1) + (0, .35, 0)
        inner = np.column_stack([np.linspace(25.6, 25.2, 40), np.maximum(edge[:, 1] + 1, np.linspace(1, 12.6, 40)), np.linspace(-14.8, -16.5, 40)])
        grid = np.array([edge, inner]) * (side, 1, 1)
        lofted(f'{collection.name}_Under{letter}', collection, grid, (side * 26, 5, -90), materials['backing'])
        fin(f'{collection.name}_Fin{letter}', collection, side, materials)
    half, radius = TIP_LENGTH / 2, TIP_RADIUS
    pipe = [(half, radius), (.3 - half, radius), (.08 - half, radius - .03), (-half, radius - .1), (.08 - half, radius - .16), (.3 - half, radius - .18)]
    lathe(collection.name + '_Tip', collection, TIP_CENTER, pipe, materials['chrome'])
    lathe(collection.name + '_TipBore', collection, TIP_CENTER, [(.3 - half, radius - .18), (2.4 - half, radius - .18), (2.41 - half, .01)], materials['backing'])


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


def step_shape(body, top_z):
    shelf_z, blade_z, bottom_z = (relaxed(points, 2.5) for points in (SHELF_Z, BLADE_Z, STEP_BOTTOM))
    shelf_x, hollow_x, blade_x, bottom_x = (relaxed(points, 3) for points in (SHELF_X, HOLLOW_X, BLADE_X, BOTTOM_X))

    def shape(y, z):
        shelf, blade, bottom, top = shelf_z(y), blade_z(y), bottom_z(y), top_z(y)
        seat = body(y, np.maximum(z, shelf)) + STEP_SEAT
        stand = np.maximum(shelf_x(y) - body(y, shelf) - STEP_SEAT, 0)
        climb = np.clip((top - z) / np.maximum(top - shelf, .4), 0, 1)
        upper = seat + stand * smoothstep(climb * .5) * 2
        # A hollow face from the shelf's edge down to the blade, which kicks out to its own edge.
        fall = np.clip((shelf - z) / np.maximum(shelf - blade, .3), 0, 1)
        between = shelf_x(y) + (hollow_x(y) - shelf_x(y)) * smoothstep(fall / .62) + (blade_x(y) - hollow_x(y)) * smoothstep((fall - .55) / .45 * .5) * 2
        kick = np.clip((blade - z) / (blade - bottom), 0, 1.1)
        lower = blade_x(y) + (bottom_x(y) - blade_x(y)) * (.55 * kick + .45 * kick ** 2)
        x = np.where(z > shelf, upper, between)
        mix = smoothstep((blade - z) / .3 + .5)
        x = x * (1 - mix) + lower * mix
        crest = smoothstep((shelf - z) / .4 + .5)
        rounded = np.where(np.abs(z - shelf) < .2, upper * (1 - crest) + between * crest, x)
        return np.where(z > blade + .3, rounded, x)
    return shape, shelf_z, blade_z, bottom_z


def skirts(collection, materials):
    arches = np.array(sorted(side_arches(np.arange(-18.5, -11.9, .5))))
    rear = lambda z: float(np.interp(z, arches[:, 0], arches[:, 1])) - .05
    front = lambda z: float(np.interp(z, arches[:, 0], arches[:, 2])) + .05
    upper = np.array(STEP_TOP + DOOR_SEAM + SILL_TOP)
    top_z = lambda y: np.interp(y, *upper.T)
    shape, shelf_z, blade_z, bottom_z = step_shape(body_side(arches), top_z)
    inset = STEP_EDGE.radius
    # The blade runs a little past the arches at its foot.
    past = lambda z: .75 * float(smoothstep((-18.8 - z) / 3.4))
    low = float(bottom_z(72)) + inset
    ends = [[(edge(z) + side * (inset - .02 - past(z) * share), z) for z in np.linspace(low, high, 34)]
            for edge, side, share, high in ((rear, 1, .5, STEP_TOP[0][1] - inset), (front, -1, 1, SILL_TOP[-1][1] - inset))]
    bottom = [(y, float(bottom_z(y)) + inset) for y in np.linspace(ends[0][0][0], ends[1][0][0], 200)]
    seam = [(y - inset * .8, z - inset * .4) for y, z in DOOR_SEAM]
    top = [(y, z - inset) for y, z in SILL_TOP[:-1]][::-1] + seam[::-1] + [(y, z - inset) for y, z in STEP_TOP[::-1][:1]]
    outline = rounded_loop([*bottom[1:-1], *ends[1], *top, *ends[0][::-1]], .07, .3)
    # Rows of points on both sides of the two creases, and where the hollow turns.
    ys = np.linspace(ends[0][0][0], ends[1][0][0], 800)
    shelf, blade = shelf_z(ys), blade_z(ys)
    levels = [top_z(ys) * .65 + shelf * .35, shelf + .42, shelf + .2, shelf - .2, (shelf + blade) / 2, blade + .17, blade - .17]
    lines = [resample(np.stack([ys, level], axis=1), .4) for level in levels]
    right = lambda y, z: np.stack([shape(y, z), y, z], axis=1)
    left = lambda y, z: np.stack([-shape(-y, z), -y, z], axis=1)
    for letter, surface, mirror in (('R', right, False), ('L', left, True)):
        turn = both_sides if mirror else (lambda loop: [loop])
        step_panel(f'{collection.name}_Skirt{letter}', collection, surface, turn(outline)[-1], [turn(line)[-1] for line in lines], materials['paint'])
        side = -1 if mirror else 1
        ys = np.linspace(ends[0][0][0] + .1, ends[1][0][0] - .1, 60)
        edge = np.column_stack([shape(ys, bottom_z(ys)) - .35, ys, bottom_z(ys) + .06])
        rows = [edge, *(np.column_stack([np.full(60, x), 72 + (ys - 72) * .95, np.full(60, z)]) for x, z in FLOOR)]
        lofted(f'{collection.name}_Under{letter}', collection, np.array(rows) * (side, 1, 1), (side * 27, 72, -90), materials['backing'])


def step_panel(name, collection, surface, outline, creases, material):
    """A panel with rows of points along its creases, its edge rolled straight into the car."""
    sheet, triangles = creased_sheet(outline, [], creases, [], (.8, .3), STEP_EDGE.clearance)
    positions, normals, _, _ = surface_frame(surface, sheet)
    stacked, shaded, faces, count = [positions], [normals], triangles.tolist(), len(outline)
    total, previous, following = len(sheet), np.arange(count), np.roll(np.arange(count), -1)
    for ring_positions, ring_normals in rolled_edge(outline, surface, STEP_RETURN, STEP_EDGE):
        ring = total + np.arange(count)
        total += count
        stacked.append(ring_positions)
        shaded.append(ring_normals)
        faces += [(previous[i], ring[i], ring[j], previous[j]) for i, j in enumerate(following)]
        previous = ring
    add_mesh(name, collection, np.vstack(stacked), np.vstack(shaded), faces, material)


KIT = {
    ('GarageVaryNBFront', 'bumper-front'): front_bumper,
    ('GarageVaryNBRear', 'bumper-rear'): rear_bumper,
    ('GarageVaryNBSkirts', 'skirts'): skirts,
}
build_nb_kit(KIT, VALUE)
