"""Create a VeilSide Combat Model inspired kit on the NA stock mounting surfaces.

blender -b --python-exit-code 1 --python scripts/build-veilside.py -- build/veilside

VeilSide (Japan) advertised this kit for the Eunos Roadster in the mid 1990s: front bumper spoiler,
side steps, rear under spoiler and trunk spoiler. Lines are read from that advertisement, five photos
of the 1995 show car and four of an owner's car, with each camera fitted to body seams. The nose is a
whole replacement: its lamps sit below the stock ones, whose openings are gone.
"""
import math
import sys
from pathlib import Path

import numpy as np
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from kit_panels import (  # noqa: E402
    FRONT_ARCH, FRONT_TOP_Z, REAR_ARCH, Edge, add_mesh, backing, build_kit, bumper_plan, clone_stock, gaussian_smooth, panel, reference, resample,
    rounded_loop, smoothstep, station_at, valance_outline,
)
from crease_panels import (  # noqa: E402
    Scoop, StockNose, along, bare_nose, both_sides, crease_line, cut_from_stock, mirrored, moved_out, nose_skin, smooth_table, stations_of,
    stock_paint, tunnel,
)
from skirt_panels import SEAT, add_skirts, ramp, section, upper_of  # noqa: E402

# Nose ----------------------------------------------------------------------------------

# Inches outside the stock plan curve below the old groove, by station (rows) and height: a full brow
# over the mouth and lamps, then upright cheeks.
FACE_STATIONS = [0, 9, 13, 18, 24, 30, 36, 42]
FACE_HEIGHTS = [-23, -20, -18, -15, -12.5, -10.8, -9.5, -8.6, -7.6]
FACE = [
    [-.2, -.2, -.1, .2, .7, .95, .85, .6, .2],
    [-.2, -.2, -.1, .2, .7, .95, .85, .6, .2],
    [-.2, -.2, -.05, .2, .5, .7, .65, .5, .15],
    [-.2, -.2, -.05, .12, .32, .42, .42, .36, .12],
    [-.15, -.15, -.05, .05, .15, .2, .22, .2, .08],
    [-.1, -.1, -.05, 0, .04, .05, .08, .18, .22],
    [-.05, -.05, 0, 0, 0, 0, .05, .18, .22],
    [0, 0, 0, 0, 0, 0, 0, 0, 0],
]
FACE_SOFTNESS = (2.5, .5)
# The stock nose above runs into that face between these heights.
BROW_TOP_Z, BROW_BOTTOM_Z, STOCK_FOOT_Z = -5.2, -8.4, -7.4
# The lip: a thin blade standing out under the mouth and running back to the wheel arch.
CREASE_Z = along([(0, -20.45), (15, -20.3), (22, -19.9), (28, -19.3), (34, -18.6), (43, -17.7)])
CREST_Z = along([(0, -21.05), (15, -20.95), (22, -20.6), (28, -20.05), (34, -19.4), (43, -18.6)])
LIP_REACH = along([(0, 1.9), (5, 2.1), (9, 2.7), (15, 2.75), (22, 2.3), (29, 1.7), (36, 1.0), (41, .5), (44, .4)])
LIP_TUCK = .25
SHELF_RADII = (.35, .14)
LOWER_EDGE = along([(0, -21.75), (6, -21.8), (12, -22.0), (24, -22.0), (34, -21.7), (42, -21.4)])
END_BOTTOM_Z = -21.4

MOUTH = [(0, -10.7), (6, -10.85), (9.2, -11.6), (11, -13.1), (12, -15.6), (12.5, -18.4), (12.7, -20.2), (0, -20.3)]
MOUTH_REACH, MOUTH_FALL = {'top': .16, 'end': 1.5}, {'top': 0, 'end': .95}
MOUTH_BACK, MOUTH_END_DEPTH, MOUTH_FLOOR_DEPTH = -6.5, 3.0, 5.0
# The dark slot under each lamp and the opening low in the corner. Each lies at the outer end of a
# painted ramp falling away from the mouth's cheek.
SLOT = [(17.0, -15.7), (23.2, -15.5), (23.9, -14.8), (23.8, -12.45), (23.4, -12.15), (17.6, -12.15)]
CORNER = [(17.6, -19.75), (24.0, -19.45), (24.6, -18.8), (24.5, -17.4), (18.3, -17.3)]
SLOT_RAMP, CORNER_RAMP = ((13.0, 17.0), (-15.8, -12.2), 1.5, (22.8, 23.5)), ((13.7, 17.8), (-21, -17.35), 1.1, (22.9, 23.8))
RAMP_EDGE, RAMP_ROWS = .45, (-.06, .06, -.18, .18, -.3, .3)
OPENING_BACK, OPENING_WALL = -4.0, .7
# A soft eyelid carries the old groove's line from the fender in over the lamp: height, half height,
# how far it stands out, and the stations it fades between.
EYELID = -8.35, .5, .26, ((12, 18), (26, 29))
SHELF = -16.5, .42, .3, ((13.5, 15.5), (26, 32))
NOSE_SPACING, OPENING_EDGE = (.56, .27), Edge(radius=.09, clearance=.1)

# How far the stock lamps move inboard along the nose and down, and the gap round their lenses.
# The stock groove runs on from the fender and fades out between these stations.
GROOVE_TOP_Z, GROOVE_BOTTOM_Z, GROOVE_FADE, GROOVE_ROWS = -7.2, -8.95, (26.5, 30.5), np.arange(-7.3, -9.5, -.14)
LAMP_SHIFT, LAMP_GAP, LAMP_EDGE_RADIUS = (-2.15, -5.15), .05, .06
# The stock skin this nose replaces, as (x, z), ending just inside the seams to the fenders.
SEAM_SIDE = [(29.5, -9.0), (28.9, -6.7), (27.5, -4.5), (25.9, -2.7)]
REPLACED = [*SEAM_SIDE, *((-x, z) for x, z in reversed(SEAM_SIDE))]
REPLACED_FRONT_Y, OVERLAP = 135, .05


def ramp_fall(s, z, place):
    """A ramp sinking outboard between two stations, walled in above and below."""
    (start, end), (low, high), depth, (fade, gone) = place
    s = np.abs(s)
    within = smoothstep((high - z) / RAMP_EDGE + .5) * smoothstep((z - low) / RAMP_EDGE + .5) * (1 - smoothstep((s - fade) / (gone - fade)))
    above_lip = smoothstep((z - CREASE_Z(s)) / RAMP_EDGE + .5)
    return depth * np.clip((s - start) / (end - start), 0, 1) * within * above_lip


def faded(away, ends):
    (start, full), (fade, end) = ends
    return smoothstep((away - start) / (full - start)) * (1 - smoothstep((away - fade) / (end - fade)))


def detail_rows(side):
    """Sheet points along the ramps' upper and lower edges, and along the groove. The lower ramp ends at the lip."""
    s = np.arange(12.2, 25, .24)
    levels = [*SLOT_RAMP[1], CORNER_RAMP[1][1]]
    rows = [np.stack([s * side, 0 * s + level + step], axis=1) for level in levels for step in RAMP_ROWS]
    s = np.arange(GROOVE_FADE[0] - 1.5, 35, .4)
    return rows + [np.stack([s * side, 0 * s + z], axis=1) for z in GROOVE_ROWS]


def groove_profile(plan, station=31.5):
    """The stock skin's offset(z) through its groove, read beside the fender."""
    nose, (point, normal) = reference(['Stock • bumper-front']), plan(station)
    direction, heights, offsets = Vector((-normal[0], normal[1], 0)), np.arange(-9.2, -6.79, .05), []
    for z in heights:
        start = Vector((-point[0], point[1], z)) + direction * 20
        offsets.append(20 - (nose.ray_cast(start, -direction, 40)[0] - start).length)
    return lambda z: np.interp(z, heights, offsets)


def nose_offset(stock, scoop, groove):
    face = smooth_table(FACE_STATIONS, FACE_HEIGHTS, FACE, FACE_SOFTNESS)

    def offset(s, z):
        away = np.abs(s)
        lower = smoothstep((BROW_TOP_Z - z) / (BROW_TOP_Z - BROW_BOTTOM_Z))
        skin = stock(away, np.maximum(z, STOCK_FOOT_Z)) * (1 - lower) + face(away, z) * lower
        beside_fender = smoothstep((away - GROOVE_FADE[0]) / (GROOVE_FADE[1] - GROOVE_FADE[0]))
        beside_fender = beside_fender * smoothstep((GROOVE_TOP_Z + .3 - z) / .6) * smoothstep((z - GROOVE_BOTTOM_Z) / .3 + .5)
        skin = skin + (groove(z) - skin) * beside_fender
        for height, half_height, reach, ends in (SHELF, EYELID):
            skin = skin + reach * np.exp(-((z - height) / half_height) ** 4) * faded(away, ends)
        skin = skin - ramp_fall(s, z, SLOT_RAMP) - ramp_fall(s, z, CORNER_RAMP) - scoop(s, z)
        crease, crest = CREASE_Z(s), CREST_Z(s)
        rise = LIP_REACH(s) / (crease - crest)
        return skin + rise * ramp(crease - z, SHELF_RADII[0]) - (rise + LIP_TUCK) * ramp(crest - z, SHELF_RADII[1])
    return offset


def mouth_loop():
    half = resample(np.array(MOUTH, dtype=float), .1)
    return rounded_loop([*half, *(half[-2:0:-1] * (-1, 1))], .7, .22)


def mouth_scoop(loop):
    def around(values):
        return lambda z: values['top'] + (values['end'] - values['top']) * smoothstep((-12.0 - z) / 2.2) * smoothstep((z + 20.2) / 1.2)
    return Scoop(loop, around(MOUTH_REACH), around(MOUTH_FALL))


def mouth_wall_depth(s, z):
    end = smoothstep((-11.4 - z) / 2)
    floor = smoothstep((-19.7 - z) / .5)
    return .3 + (MOUTH_END_DEPTH - .3) * end + (MOUTH_FLOOR_DEPTH - MOUTH_END_DEPTH) * floor


def lamp_places(obj, plan, stock):
    """A stock lamp's points as (station, height, distance outside the stock nose), with its normals there."""
    stations = np.linspace(-34, 34, 13601)
    curve, outward = plan(stations)
    curve, outward = curve * (-1, 1), outward * (-1, 1)

    def place(points):
        nearest = np.array([np.argmin(np.sum((curve - point[:2]) ** 2, axis=1)) for point in points])
        s, z = stations[nearest], points[:, 2]
        return s, z, np.sum((points[:, :2] - curve[nearest]) * outward[nearest], axis=1) - stock(np.abs(s), z)

    points = np.array([obj.matrix_world @ vertex.co for vertex in obj.data.vertices])
    return points, place


def move_lamp(obj, plan, stock, offset):
    """Carry a stock lamp to its new place, as deep in the new skin as it sat in the stock one. Returns its outline."""
    points, place = lamp_places(obj, plan, stock)

    def moved(at):
        s, z, proud = place(at)
        s, z = s + np.sign(s) * LAMP_SHIFT[0], z + LAMP_SHIFT[1]
        return s, z, moved_out(plan, lambda u, v: offset(u, v) + proud)(s, z)

    s, z, positions = moved(points)
    corners = np.array([corner.vector for corner in obj.data.corner_normals])
    at = np.array([loop.vertex_index for loop in obj.data.loops])
    _, _, ahead = moved(points[at] + corners * .05)
    normals = ahead - positions[at]
    normals /= np.linalg.norm(normals, axis=1, keepdims=True)
    data = obj.data.copy()
    obj.data = data
    obj.matrix_world.identity()
    data.vertices.foreach_set('co', positions.ravel())
    data.normals_split_custom_set(normals.tolist())
    data.update()
    return np.stack([s, z], axis=1)


def hull(points):
    """The convex outline around sheet points, counter-clockwise."""
    ordered = sorted(map(tuple, points))

    def chain(sequence):
        kept = []
        for point in sequence:
            while len(kept) > 1 and np.cross(np.subtract(kept[-1], kept[-2]), np.subtract(point, kept[-2])) <= 0:
                kept.pop()
            kept.append(point)
        return kept[:-1]
    return np.array(chain(ordered) + chain(ordered[::-1]))


def lamp_opening(outline):
    loop = rounded_loop(hull(outline), .08, .2)
    tangent = np.roll(loop, -1, axis=0) - np.roll(loop, 1, axis=0)
    outward = np.stack([tangent[:, 1], -tangent[:, 0]], axis=1)
    return loop + outward / np.linalg.norm(outward, axis=1, keepdims=True) * (LAMP_GAP + LAMP_EDGE_RADIUS)


def nose_outline(plan, surface):
    """Arch to arch below the old groove, and up over the brow to the replaced skin's edge."""
    side_x, side_z = np.array(SEAM_SIDE).T
    rising = [(float(np.interp(z, side_z, side_x)) + OVERLAP, z) for z in np.linspace(FRONT_TOP_Z, side_z[-1] + OVERLAP, 24)]
    rising = stations_of(surface, rising)
    arch_z, arch_y = zip(*FRONT_ARCH)
    ends = [(station_at(plan, 1, np.interp(z, arch_z, arch_y)), z) for z in np.linspace(END_BOTTOM_Z, FRONT_TOP_Z, 34)]
    reach = ends[0][0]
    bottom = [(s, float(LOWER_EDGE(s))) for s in np.linspace(1 - reach, reach - 1, 120)]
    half = [*ends, *rising.tolist()]
    outline = rounded_loop(bottom + half + [(-s, z) for s, z in reversed(half)], .05, .2)
    corner = rising[0][0]
    return outline, (outline[:, 1] > FRONT_TOP_Z + .05) | ((np.abs(outline[:, 0]) < corner) & (outline[:, 1] > -10))


def front(collection, materials):
    bare_nose(collection)
    plan = bumper_plan('bumper-front', -9.5, 1, 132.5)
    stock = StockNose(plan).offset
    cut_from_stock(collection, [REPLACED], REPLACED_FRONT_Y)
    mouth = mouth_loop()
    scoop = mouth_scoop(mouth)
    offset = nose_offset(stock, scoop, groove_profile(plan))
    surface = moved_out(plan, offset)

    lamps = {np.sign(obj.data.vertices[0].co.x): obj for obj in collection.objects if 'Lamp_Running' in obj.name}
    outline = move_lamp(lamps[1], plan, stock, offset)
    move_lamp(lamps[-1], plan, stock, offset)
    facing = np.sign(outline[:, 0].mean())
    lens = lamp_opening(outline * (facing, 1))
    slot, corner = (rounded_loop(loop, .12, .2) for loop in (SLOT, CORNER))

    border, flush = nose_outline(plan, surface)
    paint = stock_paint(collection)
    openings = [mouth, *(loop for one in (lens, slot, corner) for loop in both_sides(one))]
    rows = [*scoop.rings(.32), *detail_rows(1), *detail_rows(-1)]
    nose_skin(collection.name + '_Bumper', collection, surface, border, openings, paint, flush=flush, spacing=NOSE_SPACING,
              creases=[crease_line(CREST_Z, 40.5), crease_line(CREASE_Z, 40.5)], rings=rows, edge=OPENING_EDGE)

    def level(back):
        return moved_out(plan, lambda s, z: 0 * z + back)
    parts = {**materials, 'paint': paint}
    tunnel('Mouth', collection, surface, mouth, mouth_wall_depth, level(MOUTH_BACK), parts, OPENING_EDGE)
    for side, turned in (('R', lambda loop: loop), ('L', mirrored)):
        for name, loop in (('Slot', slot), ('Corner', corner)):
            tunnel(name + side, collection, surface, turned(loop), lambda s, z: 0 * z + OPENING_WALL, level(OPENING_BACK), parts, OPENING_EDGE)
        tunnel('Lamp' + side, collection, surface, turned(lens), lambda s, z: 0 * z + .3, level(-1.8), parts, OPENING_EDGE)


# Side steps ----------------------------------------------------------------------------

# A crease falling from high beside the rear wheel to a low blade at the front one, as (y, z).
CREASE_STATIONS, STEP_CREASE_Z = [39, 46.5, 55, 68, 80, 91, 100], [-13.8, -14.3, -16.2, -18.0, -18.5, -18.7, -18.7]
STEP_CREASE_X, STEP_BOTTOM_Z, STEP_TUCK = 33.2, -21.3, .75
# The skin leaves the body this far above the crease and is rounded this tightly there and at the crease.
STEP_RISE, STEP_SHOULDER, STEP_RADII, STEP_BLEND = 1.5, .3, (.22, .3), .5


def eased(stations, values, softness=3.0):
    """A smooth curve along the car through values measured at stations (y, rising)."""
    ys = np.arange(stations[0] - 15, stations[-1] + 15, .25)
    smooth = gaussian_smooth(np.interp(ys, stations, values), softness / .25, False)
    return lambda y: np.interp(y, ys, smooth)


def step_shape(y, z, body, arches):
    crease = eased(CREASE_STATIONS, STEP_CREASE_Z)(y)
    top = crease + STEP_RISE
    skin = section(z, [(top, body(y, top) + SEAT), (crease + STEP_SHOULDER, STEP_CREASE_X - .06 + 0 * y), (crease, STEP_CREASE_X + 0 * y),
                       (STEP_BOTTOM_Z + 0 * y, STEP_CREASE_X - STEP_TUCK + 0 * y)], STEP_RADII)
    return upper_of(body(y, z) + SEAT, skin, STEP_BLEND)


def side_steps(collection, materials):
    clone_stock('skirts', collection)
    add_skirts(collection, materials, step_shape, lambda y: STEP_BOTTOM_Z + 0 * np.asarray(y, dtype=float))


# Rear under spoiler --------------------------------------------------------------------

# A spat below the stock ledge at each corner, standing out at its foot beside the wheel. The show car's
# photos leave the middle in shadow: the plain valance there is an estimate.
UNDER_STATIONS = [0, 24, 30, 34, 38, 41, 46]
UNDER_HEIGHTS = [-19.5, -18, -16.5, -15, -13.5, -12, -10, -6.5]
UNDER_FACE = [
    [-1.3, -1, -.7, -.35, -.1, .05, .12, .13],
    [-1.3, -1, -.7, -.35, -.1, .05, .12, .13],
    [-.5, -.4, -.25, -.1, .02, .1, .13, .13],
    [.35, .3, .25, .2, .15, .13, .13, .13],
    [1.0, .8, .55, .35, .2, .14, .13, .13],
    [1.25, 1.0, .7, .42, .22, .14, .13, .13],
    [1.25, 1.0, .7, .42, .22, .14, .13, .13],
]
UNDER_SOFTNESS, UNDER_SPACING, UNDER_EDGE, UNDER_RETURN = (1.6, .3), (.75, .26), Edge(radius=.08, clearance=.12), 2.2
UNDER_TOP_Z = -7.3
UNDER_LOWER_EDGE = along([(0, -15.6), (20, -15.5), (28, -15.2), (32, -15.5), (35, -16.7), (38, -18.1), (41, -18.9), (45, -19.1)], 1.0)
EXHAUST_STATION, NOTCH_HALF_WIDTH, NOTCH_TOP_Z = 22, 2.9, -13.8
# The round tail pipe in the notch, as (distance forward from its end, radius), and the dark sheet behind it.
TIP_Z, TIP_INSET, PIPE = -15.75, .6, [(7, 1.45), (.12, 1.45), (.03, 1.43), (0, 1.38), (.03, 1.33), (.12, 1.31), (.5, 1.31)]
BORE = [(.5, 1.31), (2.5, 1.31), (2.5, .01)]
NOTCH_SHADE_DEPTH, NOTCH_SHADE = 2.7, [(18.4, -16), (25.6, -16.4), (25.6, -13.2), (18.4, -13.2)]


def under_outline(plan):
    lowest = lambda s: float(UNDER_LOWER_EDGE(s))
    shoulder = NOTCH_TOP_Z - NOTCH_HALF_WIDTH * .8
    arch = [(EXHAUST_STATION - NOTCH_HALF_WIDTH * math.cos(a), shoulder + (NOTCH_TOP_Z - shoulder) * math.sin(a))
            for a in np.linspace(0, math.pi, 25)]
    start, end = arch[0][0], arch[-1][0]
    reach = station_at(plan, 1, np.interp(lowest(42), *np.array(REAR_ARCH).T)) - .4
    bottom = [(s, lowest(s)) for s in np.linspace(-reach, start - .3, 100)]
    bottom += [(start, lowest(start)), *arch, (end, lowest(end)), *((s, lowest(s)) for s in np.linspace(end + .3, reach, 30))]
    return valance_outline(plan, UNDER_TOP_Z, lowest(reach), REAR_ARCH, bottom)


def grid_mesh(name, collection, grid, material, first_normals):
    """A skin over rows of closed rings, facing the way its first ring faces."""
    rows, count = grid.shape[:2]
    around = np.roll(grid, -1, axis=1) - np.roll(grid, 1, axis=1)
    normals = np.cross(np.gradient(grid, axis=0), around)
    normals /= np.maximum(np.linalg.norm(normals, axis=2, keepdims=True), 1e-9)
    flipped = np.sum(normals[0] * first_normals) < 0
    normals = -normals if flipped else normals
    normals[0] = first_normals
    faces = [(r * count + i, r * count + (i + 1) % count, (r + 1) * count + (i + 1) % count, (r + 1) * count + i)
             for r in range(rows - 1) for i in range(count)]
    add_mesh(name, collection, grid.reshape(-1, 3), normals.reshape(-1, 3), faces if flipped else [face[::-1] for face in faces], material)


def turned(name, collection, centre, profile, material, facing):
    """A round part about the car's length, from (forward, radius) points. `facing` is the way
    its first ring faces, as (forward, outward)."""
    turn = np.linspace(0, 2 * math.pi, 40, endpoint=False)
    circle = np.column_stack([np.cos(turn), 0 * turn, np.sin(turn)])
    grid = np.array([centre + circle * radius + (0, forward, 0) for forward, radius in profile])
    grid_mesh(name, collection, grid, material, circle * facing[1] + (0, facing[0], 0))


def under_spoiler(collection, materials):
    clone_stock('bumper-rear', collection)
    # Like on the Japanese cars, the spoiler lies flat over the US sidelights.
    plan = bumper_plan('bumper-rear', -7.5, -1, 13.0)
    face = smooth_table(UNDER_STATIONS, UNDER_HEIGHTS, UNDER_FACE, UNDER_SOFTNESS)
    surface = moved_out(plan, lambda s, z: face(np.abs(s), z), False)
    panel(collection.name + '_Spoiler', collection, surface, under_outline(plan), [], materials['paint'], UNDER_RETURN,
          spacing=UNDER_SPACING, edge=UNDER_EDGE)
    shade = moved_out(plan, lambda s, z: face(np.abs(s), 0 * z - 15) - NOTCH_SHADE_DEPTH, False)
    backing(collection.name + '_Notch', collection, shade, rounded_loop(NOTCH_SHADE, .3), 0, materials)
    centre = surface(np.array([EXHAUST_STATION]), np.array([TIP_Z]))[0] + (0, TIP_INSET, 0)
    turned(collection.name + '_Tip', collection, centre, PIPE, materials['chrome'], (0, 1))
    turned(collection.name + '_TipBore', collection, centre, BORE, materials['backing'], (0, -1))


# Trunk spoiler -------------------------------------------------------------------------

# Half of the blade, centre to tip: front edge (x, y), rear edge (x, y), top of the rear edge. Raised over
# the lid, dipping beside it, with its tips turned up over the quarter panels.
WING_STATIONS = np.array([
    (0, 1.2, 0, -5.0, 8.9), (8, 1.5, 8.2, -4.7, 8.75), (13.5, 2.2, 14.2, -3.4, 8.05), (17.5, 3.4, 18.4, -1.2, 6.95),
    (20.4, 5.0, 21.7, .7, 6.45), (22.6, 6.7, 24.3, 2.0, 6.75), (24.2, 8.1, 26.1, 3.2, 7.3),
])
WING_STATION_COUNT, WING_SINK, WING_LANDING = 91, .3, (14, 22)
WING_REAR_THICKNESS, WING_FRONT_THICKNESS, WING_CAMBER, WING_CORNER_RADIUS, WING_TIP_LENGTH = .85, .3, .2, .16, .6


def spline(stations, values, at):
    """The natural cubic through values at stations."""
    h, count = np.diff(stations), len(stations)
    system, slopes = np.eye(count), np.diff(values) / h
    for i in range(1, count - 1):
        system[i, i - 1:i + 2] = h[i - 1], 2 * (h[i - 1] + h[i]), h[i]
    bend = np.linalg.solve(system, np.concatenate([[0], 6 * np.diff(slopes), [0]]))
    i = np.clip(np.searchsorted(stations, at) - 1, 0, count - 2)
    u = at - stations[i]
    return values[i] + u * (slopes[i] - h[i] * (2 * bend[i] + bend[i + 1]) / 6 + u * (bend[i] / 2 + u * (bend[i + 1] - bend[i]) / (6 * h[i])))


def deck_height(body, x, y):
    """The body's height at a point, read across a few points so the gap beside the lid doesn't count."""
    hits = [body.ray_cast(Vector((x + step, y, 40)), Vector((0, 0, -1)), 60)[0] for step in (-.8, -.4, 0, .4, .8)]
    return float(np.median([hit.z if hit else -40.0 for hit in hits]))


def filleted(corners, radius, along=8, around=5):
    """A closed ring through corners (n, 3) with rounded corners, always the same number of points."""
    ring = []
    for i, corner in enumerate(corners):
        before, after = corners[i - 1] - corner, corners[(i + 1) % len(corners)] - corner
        reach = [min(radius, np.linalg.norm(edge) * .45) / max(np.linalg.norm(edge), 1e-6) for edge in (before, after)]
        start, end = corner + before * reach[0], corner + after * reach[1]
        ring += [(1 - u) ** 2 * start + 2 * u * (1 - u) * corner + u * u * end for u in np.linspace(0, 1, around)]
        following = corners[(i + 1) % len(corners)]
        far = following - after * min(radius / max(np.linalg.norm(after), 1e-6), .45)
        ring += [end + (far - end) * u for u in np.linspace(0, 1, along + 2)[1:-1]]
    return np.array(ring)


def ring_mesh(name, collection, grid, material, capped=True, inward=False):
    """A skin through closed rings (rows, points, 3), facing out, with a flat fan over each end."""
    rows, columns = grid.shape[:2]
    around = np.roll(grid, -1, axis=1) - np.roll(grid, 1, axis=1)
    normals = np.cross(around, np.gradient(grid, axis=0))
    normals /= np.maximum(np.linalg.norm(normals, axis=2, keepdims=True), 1e-9)
    outward = np.sum(normals * (grid - grid.mean(axis=1, keepdims=True))) * (-1 if inward else 1)
    normals *= np.sign(outward)
    faces = []
    for i in range(rows - 1):
        for j in range(columns):
            k = (j + 1) % columns
            faces.append((i * columns + j, i * columns + k, (i + 1) * columns + k, (i + 1) * columns + j))
    positions, shading = [grid.reshape(-1, 3)], [normals.reshape(-1, 3)]
    for row, inner in ((0, 1), (rows - 1, rows - 2)) if capped else ():
        start = sum(map(len, positions))
        centre = grid[row].mean(axis=0)
        direction = centre - grid[inner].mean(axis=0)
        positions.append(np.vstack([grid[row], centre]))
        shading.append(np.tile(direction / np.linalg.norm(direction), (columns + 1, 1)))
        fan = [(start + columns, start + j, start + (j + 1) % columns) for j in range(columns)]
        faces += [face[::-1] for face in fan] if row == 0 else fan
    if outward < 0:
        faces = [face[::-1] for face in faces]
    add_mesh(name, collection, np.vstack(positions), np.vstack(shading), faces, material)


def trunk_spoiler(collection, materials):
    body = reference(['NA • Fixed shell'])
    # Half the blade from its tip to the centre, then mirrored, so both sides are the same.
    t = 1 - (1 - np.linspace(0, 1, WING_STATION_COUNT // 2 + 1)) ** 1.3
    stations = np.concatenate([WING_STATIONS[:0:-1] * (-1, 1, -1, 1, 1), WING_STATIONS])
    reach = np.cumsum(np.concatenate([[0], np.hypot(*np.diff(stations[:, 2:4], axis=0).T)]))
    reach = 2 * reach / reach[-1] - 1
    edges = np.stack([spline(reach, column, t) for column in stations.T], axis=1)
    levels = []
    for lead_x, lead_y, trail_x, trail_y, top in edges:
        lead, trail = np.array([lead_x, lead_y]), np.array([trail_x, trail_y])
        landed = smoothstep((trail_x - WING_LANDING[0]) / (WING_LANDING[1] - WING_LANDING[0]))
        deck = deck_height(body, *lead)
        # Behind the lid there is no body to rest on: the rear edge hangs level there.
        rest = max(deck_height(body, *(trail + (lead - trail) * u)) for u in (0, .04, .08)) - WING_SINK
        hanging = top - WING_REAR_THICKNESS
        levels.append((deck - WING_SINK, deck + WING_FRONT_THICKNESS, hanging * (1 - landed) + min(hanging, max(rest, top - 2.6)) * landed))
    grid = []
    for (lead_x, lead_y, trail_x, trail_y, top), (lead_low, lead_top, trail_low) in zip(edges, gaussian_smooth(np.array(levels), 2, False)):
        lead, trail = np.array([lead_x, lead_y]), np.array([trail_x, trail_y])
        ring = filleted(np.array([(*lead, lead_low), (*lead, lead_top), (*trail, top), (*trail, trail_low)]), WING_CORNER_RADIUS)
        span = trail - lead
        u = np.clip((ring[:, :2] - lead) @ span / (span @ span), 0, 1)
        upper = ring[:, 2] > (lead_low + lead_top) / 2 + ((trail_low + top - lead_low - lead_top) / 2) * u
        # The top runs out level with the lid before it climbs.
        ring[:, 2] -= np.where(upper, WING_CAMBER * 4 * u * (1 - u), 0)
        grid.append(ring)
    end, centre = grid[-1], grid[-1].mean(axis=0)
    heading = centre - grid[-4].mean(axis=0)
    heading /= np.linalg.norm(heading)
    for angle in np.linspace(0, math.radians(84), 10)[1:]:
        grid.append(centre + (end - centre) * math.cos(angle) + heading * WING_TIP_LENGTH * math.sin(angle))
    half = np.array(grid)
    ring_mesh(collection.name + '_Spoiler', collection, np.concatenate([half[:0:-1] * (-1, 1, 1), half]), materials['paint'])


KIT = {
    ('VeilSideFront', 'bumper-front'): front,
    ('VeilSideSkirts', 'skirts'): side_steps,
    ('VeilSideRear', 'bumper-rear'): under_spoiler,
    ('VeilSideWing', 'wing'): trunk_spoiler,
}
build_kit(KIT, 'veilside', 'VS Combat Inspired', 'scripts/build-veilside.py')
