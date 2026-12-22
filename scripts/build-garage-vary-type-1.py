"""Create Garage Vary Type I inspired parts on the NA stock mounting surfaces.

blender -b --python-exit-code 1 --python scripts/build-garage-vary-type-1.py -- build/garage-vary-1

Front bumper T-1, side steps T-1 and the Stylish rear bumper the maker shows with them.
Positions come from the maker's and owners' photos: each camera was fitted to the car's
lamps and seams, and points seen in two or more photos were triangulated.
"""
import math
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from kit_panels import (  # noqa: E402
    BODY_EDGE, FRONT_ARCH, FRONT_TOP_Z, REAR_ARCH, REAR_TOP_Z, add_mesh, backing, build_kit, bumper_plan, clone_stock,
    gaussian_smooth, panel, resample, rolled_edge, rounded_loop, smoothstep, station_at, triangulate, valance_outline,
)
from skirt_panels import (  # noqa: E402
    BODY_LINE, DOOR_SILL, RETURN_DEPTH, SEAT, SKIRT_EDGE, SKIRT_SPACING, body_side, line,
    scooped, section, skirt_outline, smooth_arches, underside, upper_of,
)

# Bumper faces as inches outside the stock plan curve, by distance round the bumper from
# the centre (rows) and height (columns).
FRONT_STATIONS = [0, 17.5, 25, 32.5, 41]
FRONT_HEIGHTS = [-8.8, -10, -12.4, -15, -17.5, -20, -22.5]
FRONT_FACE = [
    [0, -.10, -.75, -1.35, -1.80, -2.15, -2.40],
    [0, -.10, -.75, -1.35, -1.80, -2.15, -2.40],
    [0, -.08, -.60, -1.10, -1.55, -1.95, -2.20],
    [0, -.05, -.35, -.75, -1.10, -1.45, -1.70],
    [0, 0, -.20, -.70, -1.15, -1.30, -1.40],
]
# The lower lip stands out from the pods. Its top edge climbs towards the wheel.
FRONT_LIP_STATIONS, FRONT_LIP_TOP_Z = [18, 25, 32, 41], [-20.0, -19.5, -18.5, -17.0]
FRONT_LIP_REACH, FRONT_LIP_SHELF = .38, .55
# The recess sinks from nothing beside the mouth to the slot at its outer end.
RECESS_START, RECESS_DEPTH = 19.0, 1.55
RECESS_TOP_Z, RECESS_ABOVE_LIP = -12.0, .55
# Slot edges as (station, z), inner edge then the width of the gap. The skin steps back
# out to full height inside the gap, so the slot faces straight ahead.
SLOT_TOP, SLOT_BOTTOM, SLOT_GAP = (31.9, -12.2), (33.3, -17.4), 1.35
SLOT_DEPTH, SLOT_LINER_DEPTH = .35, 3.0
# Right half of the mouth's edge, from the beam to the foot of the pod.
MOUTH_EDGE = [(0, -12.3), (9, -12.35), (12.6, -12.6), (14.6, -13.15), (15.8, -14.2), (16.6, -15.8), (17.2, -17.8), (17.8, -20), (18.3, -21.95)]
FRONT_BOTTOM = [(18.3, -21.95), (22, -21.95), (27, -21.7), (32, -21.3), (37, -20.9)]
FRONT_BOTTOM_END_Z = -20.6
FRONT_SPACING = (.55, .22)
# How far the corners of either bumper's opening are eased.
OPENING_SOFTNESS = .8
# The mouth narrows into a painted throat with a tray for its floor.
THROAT_BACK_Y, THROAT_PINCH = 141.0, .30
TRAY_CENTER_Y, TRAY_SWEEP, TRAY_HALF_WIDTH = 147.6, 1.2, 17.5
TRAY_BACK_Y, TRAY_BACK_SWEEP = 145.6, 1.8
TRAY_BOTTOM_Z, TRAY_END_RISE, TRAY_BACK_Z, TRAY_NOSE_RADIUS, TRAY_UNDERSIDE = -22.0, .7, -16.1, .5, 3.5

REAR_STATIONS = [0, 14, 22.5, 28, 34, 44]
REAR_HEIGHTS = [-6.8, -9, -10.8, -12.5, -15, -17.5, -20]
REAR_FACE = [
    [0, .05, -.15, -.70, -1.50, -2.00, -2.40],
    [0, .05, -.15, -.70, -1.50, -2.00, -2.40],
    [0, .05, -.15, -.65, -1.40, -2.00, -2.40],
    [0, .05, -.15, -.55, -1.10, -1.50, -1.80],
    [0, 0, -.20, -.50, -.85, -1.05, -1.15],
    [0, 0, -.15, -.35, -.55, -.55, -.50],
]
REAR_LIP_STATIONS, REAR_LIP_TOP_Z, REAR_LIP_REACHES = [26, 34, 44], [-17.8, -16.8, -15.5], [.05, .28, .55]
REAR_LIP_SHELF = .8
OPENING_EDGE = [(0, -12.4), (17.5, -12.4), (20.4, -12.5), (22.2, -13.1), (23.2, -14.4), (23.7, -16.3), (24.0, -18), (24.3, -19.7)]
REAR_BOTTOM = [(24.3, -19.7), (29, -20.05), (34, -20.15), (39, -20.0)]
REAR_BOTTOM_END_Z = -19.75
REAR_SPACING = (.7, .27)
# How far back the opening's dark box runs, and where its floor starts behind the bar.
BOX_BACK_Y, BOX_HALF_WIDTH, BOX_TOP_Z, BOX_FLOOR_Z = 2.0, 25.0, -11.0, -19.0
# The bar along the foot of the opening, dipping under the tail pipe on the car's right.
BAR_HALF_WIDTH, BAR_OFFSET, BAR_DEPTH = 24.4, -2.5, 2.2
BAR_TOP_Z, BAR_BOTTOM_Z, BAR_END_DROP, BAR_LEAN = -17.75, -19.25, .4, .45
BAR_DIP, BAR_DIP_HALF_WIDTH = 1.0, 2.1
TIP_CENTER, TIP_LENGTH, TIP_RADIUS = (20.2, -.8, -15.95), 7.0, 1.45

# Side step: (y, z) of the lower edge.
STEP_BOTTOM = [(38, -21.7), (43, -21.5), (50, -20.7), (58, -20.05), (68, -19.65), (80, -19.6), (92, -20.35), (105, -21.05), (110, -21.3)]
# The tops of the front and rear blocks, and how far the panels above them lean out.
STEP_TOP_Z, STEP_TOP_X, STEP_X = -17.0, 32.75, 33.55
# How steeply the rear and front panels climb away from the door, in inches per inch.
PANEL_RISES = (.16, .24)
# The rear panel stops short of the block under it; the front one runs out flush with it.
PANEL_BOTTOM_X, FRONT_PANEL_BOTTOM_X = 32.7, 33.45
# A groove opens rearwards along the step and ends in a duct ahead of the rear wheel.
GROOVE_TOP_Z, GROOVE_BOTTOM_Z, GROOVE_DEPTH = -17.55, -19.35, 1.5
GROOVE_FRONT_Y, GROOVE_REAR_Y = 97.0, 57.0
DUCT = [(52.0, -17.65), (52.7, -19.25), (56.3, -19.3), (58.0, -18.5), (58.6, -17.7)]


# Shape helpers -------------------------------------------------------------------------

def smooth_table(stations, heights, values, softness=(2.2, .45)):
    """offset(s, z) through a table of offsets, eased in both directions, alike on both sides."""
    along, up = np.arange(-60, 60.01, .25), np.arange(-26, -4, .05)
    columns = np.array([np.interp(np.abs(along), stations, column) for column in np.array(values).T])
    grid = np.array([np.interp(-up, -np.array(heights), column) for column in columns.T])
    grid = gaussian_smooth(gaussian_smooth(grid, softness[0] / .25, False).T, softness[1] / .05, False).T

    def offset(s, z):
        row = np.clip((s - along[0]) / .25, 0, len(along) - 1.001)
        column = np.clip((z - up[0]) / .05, 0, len(up) - 1.001)
        i, j = row.astype(int), column.astype(int)
        a, b = row - i, column - j
        return ((1 - a) * (1 - b) * grid[i, j] + a * (1 - b) * grid[i + 1, j]
                + (1 - a) * b * grid[i, j + 1] + a * b * grid[i + 1, j + 1])
    return offset


def eased(points, softness):
    """A smooth curve near (x, value) points."""
    xs, values = np.array(points, dtype=float).T
    grid = np.arange(xs[0], xs[-1] + .01, .1)
    curve = gaussian_smooth(np.interp(grid, xs, values), softness / .1, False)
    return lambda x: np.interp(x, grid, curve)


def pushed(plan, projection, forward):
    """A bumper surface: the stock plan curve moved out by projection(s, z)."""
    def surface(s, z):
        point, normal = plan(s)
        flat = point + normal * projection(s, z)[:, None]
        return np.stack([flat[:, 0] * -forward, flat[:, 1], z], axis=1)
    return surface


class CreaseWarp:
    """Sheet rows bent to run along a bumper's lip, so its crease follows the triangles."""

    def __init__(self, crease_z, level_z, rise):
        self.shift = lambda s: crease_z(np.abs(s)) - level_z
        self.share = lambda v: 1 - smoothstep((v - level_z - .6) / rise)

    def height(self, s, v):
        return v + self.shift(s) * self.share(v)

    def loop(self, points):
        levels = np.arange(-30, 0, .02)
        return np.array([(s, np.interp(z, self.height(s, levels), levels)) for s, z in points])

    def surface(self, surface):
        return lambda s, v: surface(s, self.height(s, v))


def notched(edge, bottom):
    """A bumper's lower edge from one wheel to the other, round an opening in the middle."""
    opening = np.array([(-s, z) for s, z in edge[:0:-1]] + edge)
    opening = gaussian_smooth(resample(opening, .1), OPENING_SOFTNESS / .1, False)
    return [(-s, z) for s, z in bottom[:0:-1]] + [tuple(point) for point in opening] + bottom[1:]


def lofted(name, collection, grid, visible_from, material):
    """A smooth sheet through a grid of points, facing towards `visible_from`."""
    normals = np.cross(np.gradient(grid, axis=0), np.gradient(grid, axis=1))
    normals /= np.maximum(np.linalg.norm(normals, axis=2, keepdims=True), 1e-9)
    rows, columns = grid.shape[:2]
    faces = [(i * columns + j, (i + 1) * columns + j, (i + 1) * columns + j + 1, i * columns + j + 1)
             for i in range(rows - 1) for j in range(columns - 1)]
    if np.sum(normals * (np.asarray(visible_from) - grid)) < 0:
        normals, faces = -normals, [face[::-1] for face in faces]
    add_mesh(name, collection, grid.reshape(-1, 3), normals.reshape(-1, 3), faces, material)


def opening_wall(outline, surface, corner, depth):
    """The inner end of the panel's return round an opening, from one lower corner to the other."""
    returned = rolled_edge(outline, surface, depth, BODY_EDGE)[-1][0]
    corner_s, corner_z = corner
    order = np.nonzero((np.abs(outline[:, 0]) < corner_s + .1) & (outline[:, 1] < -11) & (outline[:, 1] > corner_z))[0]
    # Start the run where it leaves the lower edge, wherever the loop itself begins.
    gap = np.nonzero(np.diff(order) > 1)[0]
    if len(gap):
        order = np.concatenate([order[gap[0] + 1:], order[:gap[0] + 1]])
    return returned[order]


def lathe(name, collection, center, profile, material, segments=36):
    """A round part along Y from (y, radius) points running so that its outside faces out."""
    angles = np.linspace(0, 2 * math.pi, segments, endpoint=False)
    profile = np.array(profile, dtype=float)
    slope = np.gradient(profile, axis=0)
    rings = np.stack([np.cos(angles), 0 * angles, np.sin(angles)], axis=1)
    positions = np.vstack([rings * radius + (0, y, 0) for y, radius in profile]) + center
    normals = np.vstack([rings * -step_y + (0, step_radius, 0) for step_y, step_radius in slope])
    normals /= np.maximum(np.linalg.norm(normals, axis=1, keepdims=True), 1e-9)
    faces = [(i * segments + j, i * segments + (j + 1) % segments, (i + 1) * segments + (j + 1) % segments, (i + 1) * segments + j)
             for i in range(len(profile) - 1) for j in range(segments)]
    add_mesh(name, collection, positions, normals, faces, material)


# Front bumper --------------------------------------------------------------------------

front_lip_top = eased(list(zip(FRONT_LIP_STATIONS, FRONT_LIP_TOP_Z)), 2)


def slot_edge(z):
    """Station of the slot's inner edge."""
    (top_s, top_z), (bottom_s, bottom_z) = SLOT_TOP, SLOT_BOTTOM
    return top_s + (bottom_s - top_s) * (top_z - z) / (top_z - bottom_z)


def front_projection():
    face = smooth_table(FRONT_STATIONS, FRONT_HEIGHTS, FRONT_FACE)
    lip_top = front_lip_top

    def projection(s, z):
        across = np.abs(s)
        lip = FRONT_LIP_REACH * smoothstep((lip_top(across) - z) / FRONT_LIP_SHELF + .5)
        edge = slot_edge(z)
        sink = np.clip((across - RECESS_START) / (edge - RECESS_START), 0, 1) ** 1.25
        step_back = 1 - smoothstep((across - edge - .22) / (SLOT_GAP - .44))
        window = smoothstep((RECESS_TOP_Z - z) / .4) * smoothstep((z - lip_top(across) - RECESS_ABOVE_LIP) / 1.5)
        return face(s, z) + lip - RECESS_DEPTH * sink * step_back * window
    return projection


def tray(collection, material):
    """The mouth's floor: a rounded front edge, then a slope climbing to the radiator."""
    across = np.linspace(-1, 1, 61)
    columns = []
    nose = [(TRAY_NOSE_RADIUS * (1 - math.sin(a)), -TRAY_NOSE_RADIUS * math.cos(a)) for a in np.linspace(0, math.pi * .74, 12)]
    slope = np.linspace(0, 1, 26)[1:]
    for u in across:
        front_y = TRAY_CENTER_Y - TRAY_SWEEP * u * u
        nose_z = TRAY_BOTTOM_Z + TRAY_NOSE_RADIUS + TRAY_END_RISE * u * u
        back_y = TRAY_BACK_Y - TRAY_BACK_SWEEP * u * u
        half_width = lambda y: TRAY_HALF_WIDTH + .25 - THROAT_PINCH * (front_y - y)
        profile = [(front_y - TRAY_UNDERSIDE, nose_z - TRAY_NOSE_RADIUS), (front_y - 1.5, nose_z - TRAY_NOSE_RADIUS)]
        profile += [(front_y - back, nose_z + up) for back, up in nose]
        start_y, start_z = profile[-1]
        profile += [(start_y + (back_y - start_y) * t, start_z + (TRAY_BACK_Z - start_z) * (.86 * t + .14 * t * t)) for t in slope]
        # Rolls over at the back, so no bare edge shows in front of the radiator.
        profile += [(back_y - .25, TRAY_BACK_Z + .12), (back_y - .5, TRAY_BACK_Z), (back_y - .6, TRAY_BACK_Z - .5)]
        columns.append([(u * half_width(y), y, z) for y, z in profile])
    grid = np.array(columns)
    normals = np.cross(np.gradient(grid, axis=1), np.gradient(grid, axis=0))
    normals /= np.linalg.norm(normals, axis=2, keepdims=True)
    # Outward is up along the slope.
    if normals[30, -8, 2] < 0:
        normals = -normals
    rows, count = grid.shape[:2]
    faces = [(i * count + j, (i + 1) * count + j, (i + 1) * count + j + 1, i * count + j + 1) for i in range(rows - 1) for j in range(count - 1)]
    a, b, c = (grid.reshape(-1, 3)[faces[30 * (count - 1) + count - 8][k]] for k in range(3))
    if np.cross(b - a, c - b)[2] < 0:
        faces = [face[::-1] for face in faces]
    add_mesh(collection.name + '_Tray', collection, grid.reshape(-1, 3), normals.reshape(-1, 3), faces, material)


def throat(collection, outline, surface, corner, materials):
    """The painted walls of the mouth, running back from the bumper's edge to the radiator."""
    front = opening_wall(outline, surface, corner, 1.4)
    back = front.copy()
    back[:, 0] *= 1 - THROAT_PINCH * (front[:, 1] - THROAT_BACK_Y) / TRAY_HALF_WIDTH
    back[:, 1] = THROAT_BACK_Y
    grid = np.stack([front + (back - front) * t for t in np.linspace(0, 1, 6)], axis=1)
    lofted(collection.name + '_Throat', collection, grid, (0, 145, -17), materials['paint'])
    shade = rounded_loop([(-16.5, -19), (16.5, -19), (16.5, -11), (-16.5, -11)], .2)
    sheet, triangles = triangulate(shade, [], (2, 1))
    positions = np.stack([sheet[:, 0], np.full(len(sheet), THROAT_BACK_Y + .3), sheet[:, 1]], axis=1)
    add_mesh(collection.name + '_Radiator', collection, positions, np.tile([0, 1, 0], (len(sheet), 1)), triangles[:, ::-1], materials['backing'])


def slot_liner(name, collection, surface, loop, material):
    """Dark walls running straight back from a slot's rolled edge."""
    rim = rolled_edge(loop[::-1], surface, SLOT_DEPTH, BODY_EDGE)[-1][0]
    rim = np.vstack([rim, rim[:1]])
    grid = np.stack([rim - (0, back, 0) for back in (0, SLOT_LINER_DEPTH)], axis=1)
    lofted(name, collection, grid, grid[:, 0].mean(axis=0), material)


def front_bumper(collection, materials):
    clone_stock('bumper-front', collection, FRONT_TOP_Z)
    # The T-1 has no side marker, and the stock amber lens would hang in front of it.
    for obj in [obj for obj in collection.objects if 'Lamp_Amber' in obj.name]:
        collection.objects.unlink(obj)
    plan = bumper_plan('bumper-front', -9.5, 1, 132.5)
    surface = pushed(plan, front_projection(), 1)
    outline = valance_outline(plan, FRONT_TOP_Z, FRONT_BOTTOM_END_Z, FRONT_ARCH, notched(MOUTH_EDGE, FRONT_BOTTOM))
    (_, top_z), (_, bottom_z) = SLOT_TOP, SLOT_BOTTOM
    slot = rounded_loop([
        (slot_edge(bottom_z), bottom_z), (slot_edge(bottom_z) + SLOT_GAP, bottom_z),
        (slot_edge(top_z) + SLOT_GAP, top_z), (slot_edge(top_z), top_z)], .12, .22)
    warp = CreaseWarp(front_lip_top, -18.6, 5.2)
    skin, edge = warp.surface(surface), warp.loop(outline)
    slots = {'L': warp.loop((slot * (-1, 1))[::-1]), 'R': warp.loop(slot)}
    panel(collection.name + '_Bumper', collection, skin, edge, list(slots.values()), materials['paint'], 1.4, SLOT_DEPTH, FRONT_SPACING)
    throat(collection, edge, skin, warp.loop(MOUTH_EDGE[-1:])[0], materials)
    for name, loop in slots.items():
        slot_liner(f'{collection.name}_Slot{name}Liner', collection, skin, loop, materials['backing'])
    tray(collection, materials['paint'])
    level_face = pushed(plan, lambda s, z: 0 * z - 2.2, 1)
    for name, side in (('L', -1), ('R', 1)):
        middle = side * (SLOT_TOP[0] + SLOT_BOTTOM[0] + SLOT_GAP) / 2
        shade = rounded_loop([(middle - 2.4, -18.4), (middle + 2.4, -18.4), (middle + 2.4, -11.4), (middle - 2.4, -11.4)], .2)
        backing(f'{collection.name}_Slot{name}', collection, level_face, shade, 1.0, materials)


# Rear bumper ---------------------------------------------------------------------------

rear_lip_top = eased(list(zip(REAR_LIP_STATIONS, REAR_LIP_TOP_Z)), 2)


def rear_projection():
    face = smooth_table(REAR_STATIONS, REAR_HEIGHTS, REAR_FACE)
    lip_top = rear_lip_top
    lip_reach = eased([(20, 0), *zip(REAR_LIP_STATIONS, REAR_LIP_REACHES)], 4)

    def projection(s, z):
        across = np.abs(s)
        return face(s, z) + lip_reach(across) * smoothstep((lip_top(across) - z) / REAR_LIP_SHELF + .5)
    return projection


def bar(collection, plan, material):
    """The slim bar closing the foot of the opening."""
    stations = np.linspace(-BAR_HALF_WIDTH, BAR_HALF_WIDTH, 121)
    points, normals = plan(stations)
    rows = []
    for s, point, normal in zip(stations, points, normals):
        across = point[0]
        ends = BAR_END_DROP * (abs(s) / BAR_HALF_WIDTH) ** 2
        dip = BAR_DIP * smoothstep((BAR_DIP_HALF_WIDTH - abs(across - TIP_CENTER[0])) / 2.4 + .5)
        top, bottom = BAR_TOP_Z - ends - dip, BAR_BOTTOM_Z - ends - .55 * dip
        nose, foot = .28, .2
        section_points = [(-BAR_DEPTH, top), (-1.4, top), (-.7, top)]
        section_points += [(-nose + nose * math.sin(a), top - nose + nose * math.cos(a)) for a in np.linspace(0, math.pi / 2, 6)]
        section_points += [(-BAR_LEAN * t, top - nose + (bottom + foot - top + nose) * t) for t in (.35, .7)]
        section_points += [(-BAR_LEAN - foot + foot * math.cos(a), bottom + foot - foot * math.sin(a)) for a in np.linspace(0, math.pi / 2, 5)]
        section_points += [(-1.4, bottom), (-BAR_DEPTH, bottom)]
        rows.append([(*(point + normal * (BAR_OFFSET + out)), z) for out, z in section_points])
    grid = np.array(rows)
    lofted(collection.name + '_Bar', collection, grid, (0, -100, -18), material)


def exhaust(collection, materials):
    half, radius = TIP_LENGTH / 2, TIP_RADIUS
    pipe = [(half, radius), (-half + .3, radius), (-half + .08, radius - .03), (-half, radius - .1), (-half + .08, radius - .16), (-half + .3, radius - .18)]
    lathe(collection.name + '_Tip', collection, TIP_CENTER, pipe, materials['chrome'])
    bore = [(-half + .3, radius - .18), (-half + 2.4, radius - .18), (-half + 2.41, .01)]
    lathe(collection.name + '_TipBore', collection, TIP_CENTER, bore, materials['backing'])


def opening_box(collection, plan, material):
    """The dark back and floor of the opening."""
    points, normals = plan(np.linspace(-BOX_HALF_WIDTH, BOX_HALF_WIDTH, 41))
    behind_bar = points + normals * (BAR_OFFSET - BAR_DEPTH + .2)
    back = np.column_stack([np.linspace(-BOX_HALF_WIDTH, BOX_HALF_WIDTH, 41), np.full(41, BOX_BACK_Y - .1)])
    for name, rows in (('Floor', [(behind_bar, BOX_FLOOR_Z), (back, BOX_FLOOR_Z)]), ('Back', [(back, BOX_FLOOR_Z), (back, BOX_TOP_Z)])):
        grid = np.stack([np.column_stack([flat, np.full(41, z)]) for flat, z in rows], axis=1)
        lofted(f'{collection.name}_{name}', collection, grid, (0, -60, -15), material)


def rear_bumper(collection, materials):
    clone_stock('bumper-rear', collection, REAR_TOP_Z)
    plan = bumper_plan('bumper-rear', -7.5, -1, 13.0)
    surface = pushed(plan, rear_projection(), -1)
    outline = valance_outline(plan, REAR_TOP_Z, REAR_BOTTOM_END_Z, REAR_ARCH, notched(OPENING_EDGE, REAR_BOTTOM))
    warp = CreaseWarp(rear_lip_top, -16.8, 4.6)
    skin, loop = warp.surface(surface), warp.loop(outline)
    panel(collection.name + '_Bumper', collection, skin, loop, [], materials['paint'], 1.4, spacing=REAR_SPACING)
    edge = opening_wall(loop, skin, warp.loop(OPENING_EDGE[-1:])[0], 1.4)
    back = np.column_stack([edge[:, 0], np.full(len(edge), BOX_BACK_Y), edge[:, 2]])
    grid = np.stack([edge + (back - edge) * t for t in np.linspace(0, 1, 4)], axis=1)
    lofted(collection.name + '_Throat', collection, grid, (0, -5, -16), materials['backing'])
    bar(collection, plan, materials['paint'])
    opening_box(collection, plan, materials['backing'])
    exhaust(collection, materials)


# Side steps ----------------------------------------------------------------------------

step_bottom = eased(STEP_BOTTOM, 3)


def groove(y, z):
    """How far the step's face is cut in: deeper rearwards, gone again behind the duct."""
    along = np.clip((GROOVE_FRONT_Y - y) / (GROOVE_FRONT_Y - GROOVE_REAR_Y), 0, 1) ** 1.3
    rear_edge = DUCT[0][0] + (DUCT[1][0] - DUCT[0][0]) * (DUCT[0][1] - z) / (DUCT[0][1] - DUCT[1][1])
    closed = smoothstep((y - rear_edge - .15) / .5)
    window = smoothstep((GROOVE_TOP_Z - z) / .35 + .5) * smoothstep((z - GROOVE_BOTTOM_Z) / 1.3 + .35)
    return GROOVE_DEPTH * along * closed * window


def step_shape(y, z, body, arches):
    bottom, sill = step_bottom(y), line(DOOR_SILL, y)
    sill_x = body(y, sill) + SEAT
    top_z = line(BODY_LINE, y)
    panel_foot = PANEL_BOTTOM_X + (FRONT_PANEL_BOTTOM_X - PANEL_BOTTOM_X) * smoothstep((y - 70) / 22)
    panel_x = section(z, [(top_z, body(y, top_z) + SEAT), (STEP_TOP_Z + 0 * y, panel_foot), (STEP_TOP_Z - .55, STEP_X), (bottom, STEP_X - .05)], (.3, .25))
    floor = section(z, [(sill, sill_x), (STEP_TOP_Z - .1 + 0 * y, STEP_TOP_X), (STEP_TOP_Z - .55, STEP_X), (bottom, STEP_X - .05)], (.25, .25))
    skin = scooped(y, z, body, panel_x, floor, PANEL_RISES, radius=.6, crease=.18)
    return upper_of(skin - groove(y, z), body(y, z) + SEAT - 2 * smoothstep((-16.8 - z) / .5), .1)


def skirts(collection, materials):
    clone_stock('skirts', collection)
    arches = smooth_arches()
    body = body_side(arches)
    skin = lambda y, z: step_shape(y, z, body, arches)
    outline = skirt_outline(arches, step_bottom, True)
    duct = rounded_loop(DUCT, .15, .2)
    span = float(arches[0](-18)) + 1.8, float(arches[1](-18)) - 1.8
    right = lambda y, z: np.stack([skin(y, z), y, z], axis=1)
    left = lambda y, z: np.stack([-skin(-y, z), -y, z], axis=1)
    for side, surface, sign in (('R', right, 1), ('L', left, -1)):
        loop, hole = (outline, duct) if sign > 0 else ((outline * (-1, 1))[::-1], (duct * (-1, 1))[::-1])
        panel(f'{collection.name}_Skirt{side}', collection, surface, loop, [hole], materials['paint'], RETURN_DEPTH, 1.6, SKIRT_SPACING, SKIRT_EDGE)
        shade = rounded_loop([(50.5, -20), (60.5, -20), (60.5, -16.8), (50.5, -16.8)], .2)
        shade = shade if sign > 0 else (shade * (-1, 1))[::-1]
        backing(f'{collection.name}_Duct{side}', collection, lambda u, z, sign=sign: np.stack([0 * u + sign * 31.6, sign * u, z], axis=1), shade, .3, materials)
        underside(collection, sign, step_bottom, lambda y: skin(y, step_bottom(y)), span, materials['backing'])


KIT = {
    ('GarageVary1Front', 'bumper-front'): front_bumper,
    ('GarageVary1Rear', 'bumper-rear'): rear_bumper,
    ('GarageVary1Skirts', 'skirts'): skirts,
}
build_kit(KIT, 'garage-vary-1', 'Garage Vary Type I Inspired', 'scripts/build-garage-vary-type-1.py')
