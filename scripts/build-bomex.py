"""Create a Bomex inspired kit on the NA stock mounting surfaces.

blender -b --python-exit-code 1 --python scripts/build-bomex.py -- build/bomex

Bomex (Saitama, Japan) sold these for the 1989-97 Eunos Roadster: the Big Mouth front bumper,
the 2Light front bumper with a round lamp in each corner, side steps and a rear under spoiler that is stuck on below the stock bumper's crease line.
Shapes are read from owners' photos. Each photo's camera was fitted to the stock lamps and
body lines, then the same points were read from two to four cars and averaged.
"""
import math
import sys
from pathlib import Path

import bpy
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from kit_panels import (  # noqa: E402
    FRONT_ARCH, FRONT_TOP_Z, REAR_ARCH, Edge, add_mesh, backing, build_kit, bumper_plan, clone_stock, gaussian_smooth, panel, rolled_edge, rounded_loop,
    smoothstep, station_at, surface_frame, triangulate, valance_outline,
)
from skirt_panels import BODY_LINE, DOOR_SILL, SEAT, add_skirts, end_panel, line, rises_to, scooped, section, upper_of  # noqa: E402

# Front bumpers -------------------------------------------------------------------------

FRONT_SPACING, FRONT_EDGE, FRONT_RETURN = (.3, .17), Edge(radius=.1, clearance=.1), 1.5
# Columns of points are this many times further apart away from the openings, as (station, factor).
FRONT_COLUMNS = [(0, 2), (10, 2), (12.5, 1), (32, 1), (35, 1.7), (80, 1.7)]
SKIN_SOFTNESS = (1, .4)

# The skin as inches outside the stock plan curve, by distance round the nose (rows, centre to
# wheel arch) and height (columns). Values inside an opening only steer the skin around it.
MOUTH_STATIONS = [0, 8, 12.5, 14.3, 16, 18, 22, 26, 30, 33.5, 37, 41]
MOUTH_HEIGHTS = [-8, -8.8, -10.5, -11.6, -12.4, -13.2, -14.5, -16, -17.2, -18.3, -19.2, -20.2, -21.4]
MOUTH_FACE = [
    [0, 0, 0, -.08, -.3, -.6, -1.2, -2, -2.4, -2, -1.35, -1.15, -1.25],
    [0, 0, 0, -.08, -.3, -.6, -1.2, -2, -2.3, -1.9, -1.3, -1.15, -1.3],
    [0, 0, 0, -.1, -.5, -1.4, -2.6, -2.5, -1.9, -1.25, -1.05, -1.15, -1.4],
    [0, 0, 0, -.15, -.9, -2.6, -2.9, -2.1, -1.25, -.85, -.95, -1.2, -1.45],
    [0, 0, 0, -.2, -1.2, -2.8, -2.3, -1.8, -1.6, -1.3, -1.15, -1.2, -1.4],
    [0, 0, 0, -.15, -.9, -2.7, -3, -2.8, -2.4, -1.9, -1.3, -1.05, -1.1],
    [0, 0, 0, -.1, -.45, -1, -1.6, -2.1, -2.2, -1.7, -.9, -.5, -.5],
    [0, 0, 0, -.06, -.2, -.5, -1, -1.6, -1.7, -1.1, -.35, .05, .02],
    [0, 0, -.02, -.08, -.17, -.3, -.6, -1, -1.1, -.6, .05, .32, .3],
    [0, 0, -.02, -.08, -.16, -.26, -.46, -.72, -.72, -.25, .22, .42, .42],
    [0, 0, -.02, -.06, -.12, -.2, -.38, -.58, -.52, -.1, .25, .4, .42],
    [0, 0, 0, -.04, -.08, -.14, -.25, -.4, -.3, .05, .32, .45, .45],
]
FRONT_BOTTOM_Z = -21.15
# The lower edge lifts a little over the last few inches before the wheel.
CORNER_LIFT, CORNER_LIFT_FROM = .3, 33

# Openings, as rows from the crest in the skin (station, z) in to the dark hole behind it
# (x, y, z), then how far the surface runs on level at the crest and straight back at the hole,
# as shares of the distance between them. The mouth is half a loop, top centre to chin.
MOUTH = [
    ((0, -12.3), (0, 150.2, -12.55), .1, .3), ((8, -12.3), (7.7, 149.8, -12.55), .1, .3),
    ((13.5, -12.45), (13.2, 148.5, -12.75), .12, .3), ((15.5, -12.72), (14.8, 147.3, -13), .12, .3), ((16.3, -13.3), (15.3, 145.7, -13.5), .15, .3),
    ((15.75, -14.5), (14.6, 143.8, -14.6), .3, .3), ((15.15, -16), (13.7, 143.2, -15.8), .32, .3),
    ((14.25, -17.4), (12.4, 143, -16.7), .35, .3), ((12.7, -18.3), (10.7, 143, -17.2), .4, .3),
    ((10.2, -18.75), (8.5, 143.2, -17.6), .42, .3), ((5.8, -18.95), (4.8, 143.4, -17.75), .42, .3),
    ((0, -19), (0, 143.5, -17.8), .42, .3),
]
CORNER = [
    ((17.2, -12.75), (18.6, 143, -13.7), .15, .35), ((19.5, -12.4), (19.9, 143, -13.35), .1, .35),
    ((24.2, -12.35), (22.6, 142.2, -13.2), .1, .35), ((28.8, -12.65), (25.2, 140.8, -13.35), .12, .35),
    ((31.5, -13.4), (26.3, 139.9, -14.1), .2, .35), ((32.6, -14.8), (26.7, 139.5, -15.2), .35, .35),
    ((32.7, -16.3), (26.5, 139.5, -16.4), .4, .35), ((31.8, -17.5), (25.8, 139.7, -17.6), .42, .35),
    ((29.3, -18.4), (24.3, 140.3, -18.5), .42, .35), ((25.5, -18.95), (21.8, 141, -18.9), .42, .35),
    ((21, -19.25), (19.2, 141.5, -18.95), .34, .35), ((17, -19.35), (17.5, 142, -18.7), .28, .35),
    ((15.1, -18.95), (16.8, 142.2, -18.2), .28, .35), ((14.35, -18.1), (16.5, 142.5, -17.4), .3, .35),
    ((14.75, -17.1), (16.4, 142.7, -16.7), .32, .35), ((15.5, -15.9), (16.7, 142.8, -15.8), .3, .35),
    ((16.1, -14.6), (17.3, 142.9, -14.9), .3, .35), ((16.65, -13.5), (17.9, 143, -14.2), .25, .35),
]
# The 2Light: a wide mouth over a slim bar, and in each corner a round lamp deep in its own bowl
# beside a D shaped duct. The corners hang lower than the bar and step up to it.
LIGHT_STATIONS = [0, 9, 13, 15.4, 17, 20, 23, 24.4, 26, 30, 33, 36, 41]
LIGHT_HEIGHTS = [-8, -10.5, -11.6, -12.4, -13.5, -14.8, -16, -17.2, -18.3, -19.2, -20.2, -21.4]
LIGHT_FACE = [
    [0, 0, 0, -.08, -.25, -.45, -.5, -.35, -.12, -.05, -.1, -.2],
    [0, 0, 0, -.08, -.25, -.45, -.5, -.35, -.12, -.05, -.1, -.2],
    [0, 0, 0, -.08, -.3, -.55, -.6, -.45, -.2, -.08, -.08, -.15],
    [0, 0, 0, -.1, -.4, -.7, -.8, -.7, -.35, 0, .1, .02],
    [0, 0, 0, -.1, -.35, -.65, -.85, -.85, -.45, .05, .2, .12],
    [0, 0, 0, -.08, -.25, -.55, -.85, -.85, -.45, .1, .27, .2],
    [0, 0, 0, -.08, -.25, -.55, -.85, -.85, -.45, .12, .3, .25],
    [0, 0, 0, -.08, -.25, -.55, -.85, -.82, -.4, .14, .32, .27],
    [0, 0, 0, -.07, -.22, -.5, -.78, -.75, -.35, .17, .34, .3],
    [0, 0, -.02, -.07, -.18, -.38, -.58, -.55, -.2, .22, .38, .36],
    [0, 0, -.02, -.07, -.16, -.32, -.46, -.42, -.1, .26, .42, .42],
    [0, 0, -.02, -.06, -.13, -.25, -.36, -.32, -.02, .3, .44, .45],
    [0, 0, 0, -.04, -.1, -.2, -.28, -.22, .05, .33, .45, .46],
]
LIGHT_COLUMNS = [(0, 2), (8, 2), (11, 1), (31.5, 1), (35, 1.7), (80, 1.7)]
LIGHT_LOWER_EDGE = [(0, -19), (11.9, -19.05), (14.5, -20.75), (17, -20.9), (24, -21.05), (33, -21.2), (41, -20.95)]
LIGHT_MOUTH = [
    ((0, -12.1), (0, 150.2, -12.35), .1, .3), ((8, -12.1), (7.7, 149.8, -12.35), .1, .3),
    ((12.8, -12.15), (12.5, 148.8, -12.45), .12, .3), ((14.4, -12.45), (13.7, 147.3, -12.85), .15, .3),
    ((14.95, -13.25), (13.8, 146.2, -13.5), .12, .3), ((14.75, -14.3), (13.1, 145.3, -14.3), .1, .3),
    ((13.8, -15.5), (11.8, 144.8, -15.15), .12, .3), ((11.6, -16.6), (9.6, 144.6, -16), .22, .3),
    ((7, -17.25), (6.2, 144.7, -16.7), .34, .3), ((0, -17.4), (0, 145, -16.9), .36, .3),
]
DUCT = [
    ((25, -12.95), (22.3, 141.9, -13.7), .1, .35), ((27, -12.9), (23.5, 141.6, -13.6), .1, .35), ((29.4, -13.05), (24.9, 141.1, -13.65), .12, .35),
    ((31.4, -13.75), (26.2, 140.5, -14.1), .2, .35), ((32.2, -15.2), (26.9, 140.1, -15.2), .3, .35), ((31.9, -16.7), (26.7, 140.1, -16.4), .35, .35),
    ((30.4, -17.8), (25.7, 140.4, -17.4), .4, .35), ((27.6, -18.2), (24, 140.9, -17.7), .4, .35), ((25.3, -18.05), (22.4, 141.7, -17.6), .35, .35),
    ((24.75, -17.1), (22.2, 141.8, -16.8), .25, .35), ((24.7, -15.4), (22.2, 141.8, -15.5), .2, .35), ((24.75, -13.7), (22.2, 141.9, -14.3), .15, .35),
]
# The lamp's bowl: its crest every 30 degrees from the top outwards, round a circle at the lamp.
LAMP_CENTRE, LAMP_HOLE_RADIUS = (18.7, 143.9, -16.3), 2.6
BOWL = [(19.5, -12.65), (21.9, -12.85), (23.5, -13.9), (23.95, -15.6), (23.6, -17.3), (22.2, -18.5),
        (19.9, -19), (17.6, -18.9), (16.2, -18.05), (15.75, -16.4), (16.2, -14.5), (17.5, -13.05)]
# The lamp in profile, as (distance forward of the hole, radius): a chrome rim standing clear of
# the socket, then a chrome dish round a domed projector lens.
LAMP_RIM = [(-3, 2.3), (-.5, 2.3), (-.4, 2.26), (-.36, 2.18), (-.4, 2.1), (-.55, 2.06)]
LAMP_DISH = [(-.55, 2.06), (-.75, 1.9), (-.95, 1.65), (-1.1, 1.4), (-1.2, 1.15), (-1.22, 1.0)]
LAMP_LENS = [(-1.22 + .75 * math.sin(a), 1.12 * math.cos(a)) for a in np.linspace(0, 1.5707, 8)]
OPENING_SPACING, OPENING_ROWS = .28, 16
CREST_SQUARENESS = .4
HOLE_WALL = .25
MOUTH_DEPTH_Y, CORNER_DEPTH = 138.0, 3.0

# Side steps ---------------------------------------------------------------------------

# By station along the car: the lower edge, and how far out it stands. It arches up under the
# door, and kicks out and down ahead of the door to meet the front wheel.
STEP_STATIONS = [38, 42, 47, 56, 72, 86, 93, 99, 106]
STEP_BOTTOM_Z = [-21.25, -21.15, -20.95, -20.65, -20.45, -20.45, -20.6, -20.95, -21.35]
STEP_BOTTOM_X = [33.7, 33.65, 33.5, 33.3, 33.2, 33.2, 33.35, 33.7, 34.05]
# Under the door a ledge slopes out from the sill to a soft crest, and the face below is waisted.
# The ledge runs on into both end panels as a long point: y of each tip.
LEDGE_CREST_Z, LEDGE_CREST_X, LEDGE_SOFTNESS = -18.05, 33.05, (.4, .7)
LEDGE_WAIST_Z, LEDGE_WAIST_X = -19.5, 32.85
LEDGE_TIPS, LEDGE_CREASE = (45.8, 98.8), .2
# How far the front panel is hollowed between the crease line and its foot.
PANEL_HOLLOW, PANEL_HOLLOW_FROM = .3, 92

# Rear under spoiler --------------------------------------------------------------------

# A thin skin stuck on below the stock bumper's crease line, as inches outside its plan curve.
# The stock face behind it reaches .05. It hangs almost upright beside the wheel, and from a
# soft fold that climbs inboard its lower part tucks under more and more.
UNDER_STATIONS = [0, 12, 20, 26, 30, 34, 38, 45]
UNDER_HEIGHTS = [-6.5, -9, -10.5, -12, -13.5, -15, -16.5, -18, -19.5]
UNDER_FACE = [
    [.13, .12, .02, -.25, -.7, -1.3, -2, -2.7, -3.4],
    [.13, .12, .02, -.25, -.7, -1.3, -2, -2.7, -3.4],
    [.13, .12, .03, -.22, -.65, -1.2, -1.8, -2.4, -3],
    [.13, .13, .06, -.15, -.5, -1, -1.55, -2.1, -2.7],
    [.13, .13, .12, .06, -.35, -.95, -1.55, -2.15, -2.7],
    [.13, .13, .13, .12, .07, -.4, -1.05, -1.7, -2.3],
    [.13, .13, .13, .13, .12, .08, -.12, -.85, -1.6],
    [.13, .13, .13, .13, .13, .1, .1, 0, -.3],
]
UNDER_SOFTNESS, UNDER_SPACING, UNDER_EDGE, UNDER_RETURN = (1.6, .28), (.75, .26), Edge(radius=.07, clearance=.12), 2.4
# Just below the crease line.
UNDER_TOP_Z = -7.3
# The lower edge as (station, z): a blade beside each wheel, sweeping up to the middle.
UNDER_LOWER_EDGE = [(0, -15.1), (8, -15.2), (14, -15.5), (19, -15.9), (26, -16.5), (30, -17), (34, -17.6), (38.5, -18.4), (42.5, -18.95)]
EXHAUST_STATION, NOTCH_HALF_WIDTH, NOTCH_TOP_Z = 22, 2.9, -13.8
# The round tail pipe in the notch, as (distance forward from its end, radius) down the outside
# and back into the bore. It hides the stock bumper's own cut-out with a dark sheet behind it.
TIP_Z, TIP_INSET, PIPE = -15.75, .6, [(7, 1.45), (.12, 1.45), (.03, 1.43), (0, 1.38), (.03, 1.33), (.12, 1.31), (.5, 1.31)]
BORE = [(.5, 1.31), (2.5, 1.31), (2.5, .01)]
NOTCH_SHADE_DEPTH, NOTCH_SHADE = 2.7, [(18.4, -16), (25.6, -16.4), (25.6, -13.2), (18.4, -13.2)]


def smooth_table(rows, columns, table, softness):
    """A function (row, column) running smoothly through a table, by cubic B-spline.

    Columns are heights listed from the top down, as they read on the car.
    """
    columns, table = columns[::-1], np.array(table)[:, ::-1]
    steps = np.array(softness) / 2
    grids = [np.arange(axis[0] - 3, axis[-1] + 3, step) for axis, step in zip((rows, columns), steps)]
    dense = np.array([np.interp(grids[1], columns, row) for row in table])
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


def moved_out(plan, offset, forward):
    """The stock plan curve moved outwards by offset(station, z)."""
    def surface(s, z):
        point, normal = plan(s)
        flat = point + normal * offset(s, z)[:, None]
        return np.stack([flat[:, 0] * -forward, flat[:, 1], z], axis=1)
    return surface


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


def closed_curve(rows, at):
    """A smooth closed curve through rows, at positions given in rows (Catmull-Rom)."""
    count = len(rows)
    i = np.floor(at).astype(int)
    f = (at - i)[:, None]
    before, start, end, after = (rows[(i + step) % count] for step in (-1, 0, 1, 2))
    return start + f / 2 * (end - before + f * (2 * before - 5 * start + 4 * end - after + f * (3 * (start - end) + after - before)))


class Opening:
    """A scooped opening: a surface curving from its crest in the skin back to a dark hole."""

    def __init__(self, rows):
        flat = np.array([(*crest, *hole, *shape) for crest, hole, *shape in rows], dtype=float)
        dense_at = np.linspace(0, len(flat), len(flat) * 60 + 1)
        dense = closed_curve(flat, dense_at)
        # Even steps along the crest, so the skin's triangles match all the way round.
        length = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(dense[:, :2], axis=0), axis=1))])
        steps = np.linspace(0, length[-1], int(length[-1] / OPENING_SPACING) + 1)[:-1]
        around = np.stack([np.interp(steps, length, column) for column in dense.T], axis=1)
        if area(around[:, :2]) < 0:
            around = around[::-1]
        self.crest, self.hole, self.run_on, self.run_back = around[:, :2], around[:, 2:5] * (-1, 1, 1), around[:, 5:6], around[:, 6:7]

    def build(self, name, collection, surface, material):
        """Returns the rim of the hole, running with the crest."""
        start, normals, along_s, along_z = surface_frame(surface, self.crest)
        tangent = np.roll(self.crest, -1, axis=0) - np.roll(self.crest, 1, axis=0)
        around = along_s * tangent[:, :1] + along_z * tangent[:, 1:]
        inward = np.cross(normals, around)
        inward /= np.linalg.norm(inward, axis=1, keepdims=True)
        reach = np.linalg.norm(self.hole - start, axis=1, keepdims=True)
        # Leaning towards the hole keeps the surface from folding where the crest turns tightly.
        towards = self.hole - start
        towards -= normals * np.sum(towards * normals, axis=1, keepdims=True)
        inward = inward * CREST_SQUARENESS + towards / np.linalg.norm(towards, axis=1, keepdims=True)
        inward /= np.linalg.norm(inward, axis=1, keepdims=True)
        controls = start, start + inward * reach * self.run_on, self.hole + (0, 1, 0) * reach * self.run_back, self.hole
        t = np.linspace(0, 1, OPENING_ROWS) ** 1.25
        grid = np.array([sum(math.comb(3, k) * u ** k * (1 - u) ** (3 - k) * point for k, point in enumerate(controls)) for u in t])
        grid_mesh(name, collection, grid, material, normals)
        return grid[-1]


def area(loop):
    following = np.roll(loop, -1, axis=0)
    return np.sum(loop[:, 0] * following[:, 1] - following[:, 0] * loop[:, 1]) / 2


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


def dark_hole(name, collection, rim, back_y, materials):
    """Straight walls behind an opening's rim, painted at first, down to a dark end."""
    centre = rim.mean(axis=0)
    inward = (centre - rim) * (1, 0, 1)
    inward /= np.linalg.norm(inward, axis=1, keepdims=True)
    edge, end = rim - (0, HOLE_WALL, 0), np.column_stack([rim[:, 0], np.minimum(back_y, rim[:, 1] - 1), rim[:, 2]])
    grid_mesh(name + '_Wall', collection, np.array([rim, edge]), materials['paint'], inward)
    grid_mesh(name + '_Tunnel', collection, np.array([edge, end]), materials['backing'], inward)
    count = len(rim)
    faces = [(count, i, (i + 1) % count) for i in range(count)]
    middle = end.mean(axis=0)
    if np.cross(end[0] - middle, end[1] - middle)[1] < 0:
        faces = [face[::-1] for face in faces]
    add_mesh(name + '_Backing', collection, np.vstack([end, middle]), np.tile([0, 1, 0], (count + 1, 1)), faces, materials['backing'])


def skin_panel(name, collection, surface, outline, crests, columns, material):
    """The main panel: rolled along its outer edge, plain where an opening's surface joins it."""
    packed = columns.surface(surface)
    loops = [columns.loop(loop) for loop in (outline, *crests)]
    sheet, triangles = triangulate(loops[0], loops[1:], FRONT_SPACING, FRONT_EDGE.clearance)
    positions, normals, _, _ = surface_frame(packed, sheet)
    all_positions, all_normals, faces = [positions], [normals], triangles.tolist()
    count, total = len(outline), len(sheet)
    previous, following = np.arange(count), np.roll(np.arange(count), -1)
    for ring_positions, ring_normals in rolled_edge(loops[0], packed, FRONT_RETURN, FRONT_EDGE):
        ring = total + np.arange(count)
        total += count
        all_positions.append(ring_positions)
        all_normals.append(ring_normals)
        faces += [(previous[i], ring[i], ring[j], previous[j]) for i, j in enumerate(following)]
        previous = ring
    add_mesh(name, collection, np.vstack(all_positions), np.vstack(all_normals), faces, material)


def mirrored_rows(rows):
    return [((-s, z), (-x, y, hole_z), *shape) for (s, z), (x, y, hole_z), *shape in rows]


def front_base(collection):
    """The stock nose with its turn signals. Like the real cars, it has no side markers."""
    clone_stock('bumper-front', collection, FRONT_TOP_Z)
    for obj in [obj for obj in collection.objects if 'Lamp_Amber' in obj.name]:
        collection.objects.unlink(obj)
    return bumper_plan('bumper-front', -9.5, 1, 132.5)


def front_outline(plan, bottom_z, points=120):
    reach = station_at(plan, 1, FRONT_ARCH[0][1])
    bottom = [(s, bottom_z(abs(s))) for s in np.linspace(1 - reach, reach - 1, points)]
    return valance_outline(plan, FRONT_TOP_Z, bottom_z(reach), FRONT_ARCH, bottom)


def mouth_bottom(s):
    return FRONT_BOTTOM_Z + CORNER_LIFT * smoothstep((s - CORNER_LIFT_FROM) / 8)


def big_mouth(collection, materials):
    plan = front_base(collection)
    face = smooth_table(MOUTH_STATIONS, MOUTH_HEIGHTS, MOUTH_FACE, SKIN_SOFTNESS)
    surface = moved_out(plan, lambda s, z: face(np.abs(s), z), 1)
    mouth = Opening([*MOUTH, *mirrored_rows(MOUTH)[-2:0:-1]])
    corners = {'L': Opening(CORNER), 'R': Opening(mirrored_rows(CORNER))}
    skin_panel(collection.name + '_Bumper', collection, surface, front_outline(plan, mouth_bottom),
               [mouth.crest, *(corner.crest for corner in corners.values())], ColumnSpacing(FRONT_COLUMNS), materials['paint'])
    rim = mouth.build(collection.name + '_MouthScoop', collection, surface, materials['paint'])
    dark_hole(collection.name + '_Mouth', collection, rim, MOUTH_DEPTH_Y, materials)
    for side, corner in corners.items():
        rim = corner.build(f'{collection.name}_Scoop{side}', collection, surface, materials['paint'])
        dark_hole(f'{collection.name}_Hole{side}', collection, rim, rim[:, 1] - CORNER_DEPTH, materials)


def turned(name, collection, centre, profile, material, facing):
    """A round part about the car's length, from (forward, radius) points. `facing` is the way
    its first ring faces, as (forward, outward)."""
    turn = np.linspace(0, 2 * math.pi, 40, endpoint=False)
    circle = np.column_stack([np.cos(turn), 0 * turn, np.sin(turn)])
    grid = np.array([centre + circle * radius + (0, forward, 0) for forward, radius in profile])
    grid_mesh(name, collection, grid, material, circle * facing[1] + (0, facing[0], 0))


def round_lamp(name, collection, centre, materials):
    # The same clear glass as the D'Cuatro lamps.
    glass = bpy.data.materials.get('Miata_Lens_Driving') or bpy.data.materials.new('Miata_Lens_Driving')
    glass.use_nodes = True
    shader = glass.node_tree.nodes['Principled BSDF']
    shader.inputs['Base Color'].default_value = (.93, .95, .97, 1)
    shader.inputs['Metallic'].default_value = .15
    shader.inputs['Roughness'].default_value = .16
    turned(name + '_Rim', collection, centre, LAMP_RIM, materials['chrome'], (0, 1))
    turned(name + '_Dish', collection, centre, LAMP_DISH, materials['chrome'], (.6, -.8))
    turned(name + '_Lens', collection, centre, LAMP_LENS, glass, (0, 1))


def two_light(collection, materials):
    plan = front_base(collection)
    face = smooth_table(LIGHT_STATIONS, LIGHT_HEIGHTS, LIGHT_FACE, SKIN_SOFTNESS)
    surface = moved_out(plan, lambda s, z: face(np.abs(s), z), 1)
    stations, heights = np.array(LIGHT_LOWER_EDGE).T
    # Smoothed just enough to round the corners of the step.
    fine = np.arange(-60, 60, .1)
    edge = gaussian_smooth(np.interp(np.abs(fine), stations, heights), 3.5, False)
    outline = front_outline(plan, lambda s: float(np.interp(s, fine, edge)), 240)

    centre = np.array(LAMP_CENTRE)
    ring = [centre + (LAMP_HOLE_RADIUS * math.sin(a), 0, LAMP_HOLE_RADIUS * math.cos(a)) for a in np.linspace(0, 2 * math.pi, 12, endpoint=False)]
    bowl_rows = [(crest, tuple(hole), .22, .35) for crest, hole in zip(BOWL, ring)]

    mouth = Opening([*LIGHT_MOUTH, *mirrored_rows(LIGHT_MOUTH)[-2:0:-1]])
    bowls = {'L': Opening(bowl_rows), 'R': Opening(mirrored_rows(bowl_rows))}
    ducts = {'L': Opening(DUCT), 'R': Opening(mirrored_rows(DUCT))}
    skin_panel(collection.name + '_Bumper', collection, surface, outline,
               [opening.crest for opening in (mouth, *bowls.values(), *ducts.values())], ColumnSpacing(LIGHT_COLUMNS), materials['paint'])
    rim = mouth.build(collection.name + '_MouthScoop', collection, surface, materials['paint'])
    dark_hole(collection.name + '_Mouth', collection, rim, MOUTH_DEPTH_Y, materials)
    for side in 'LR':
        rim = ducts[side].build(f'{collection.name}_Duct{side}', collection, surface, materials['paint'])
        dark_hole(f'{collection.name}_Hole{side}', collection, rim, rim[:, 1] - CORNER_DEPTH, materials)
        rim = bowls[side].build(f'{collection.name}_Bowl{side}', collection, surface, materials['paint'])
        dark_hole(f'{collection.name}_Socket{side}', collection, rim, rim[:, 1] - CORNER_DEPTH, materials)
        middle = centre * (np.sign(rim[:, 0].mean()), 1, 1)
        round_lamp(f'{collection.name}_Lamp{side}', collection, middle, materials)


# Side steps ---------------------------------------------------------------------------

def eased(stations, values, softness=2.5):
    """A smooth curve along the car through values measured at stations (y, rising)."""
    ys = np.arange(stations[0] - 15, stations[-1] + 15, .25)
    smooth = gaussian_smooth(np.interp(ys, stations, values), softness / .25, False)
    return lambda y: np.interp(y, ys, smooth)


step_bottom, step_foot = eased(STEP_STATIONS, STEP_BOTTOM_Z), eased(STEP_STATIONS, STEP_BOTTOM_X)


def step_shape(y, z, body, arches):
    bottom, foot_x, sill = step_bottom(y), step_foot(y), line(DOOR_SILL, y)
    down = (line(BODY_LINE, y) - z) / (line(BODY_LINE, y) - bottom)
    hollow = PANEL_HOLLOW * smoothstep((y - PANEL_HOLLOW_FROM) / 8) * np.sin(math.pi * np.clip(down, 0, 1)) ** 2
    panel_x = end_panel(y, z, body, bottom, foot_x) - hollow
    sill_x = body(y, sill) + SEAT
    ledge = section(z, [(sill, sill_x), (LEDGE_CREST_Z + 0 * y, LEDGE_CREST_X + 0 * y), (LEDGE_WAIST_Z + 0 * y, LEDGE_WAIST_X + 0 * y),
                        (bottom, foot_x)], LEDGE_SOFTNESS)
    skin = scooped(y, z, body, panel_x, ledge, rises_to(LEDGE_TIPS, LEDGE_CREST_X - sill_x), crease=LEDGE_CREASE)
    return upper_of(skin, body(y, z) + SEAT, .1)


def side_steps(collection, materials):
    clone_stock('skirts', collection)
    add_skirts(collection, materials, step_shape, step_bottom)


# Rear under spoiler --------------------------------------------------------------------

def under_outline(plan):
    stations, heights = np.array(UNDER_LOWER_EDGE).T
    lowest = lambda s: float(np.interp(abs(s), stations, heights))
    shoulder = NOTCH_TOP_Z - NOTCH_HALF_WIDTH * .8
    arch = [(EXHAUST_STATION - NOTCH_HALF_WIDTH * math.cos(a), shoulder + (NOTCH_TOP_Z - shoulder) * math.sin(a)) for a in np.linspace(0, math.pi, 25)]
    start, end = arch[0][0], arch[-1][0]
    reach = station_at(plan, 1, np.interp(heights[-1], *np.array(REAR_ARCH).T)) - .4
    bottom = [(s, lowest(s)) for s in np.linspace(-reach, start - .3, 100)]
    bottom += [(start, lowest(start)), *arch, (end, lowest(end)), *((s, lowest(s)) for s in np.linspace(end + .3, reach, 30))]
    return valance_outline(plan, UNDER_TOP_Z, lowest(reach), REAR_ARCH, bottom)


def under_spoiler(collection, materials):
    clone_stock('bumper-rear', collection)
    # Like on the Japanese cars, the spoiler lies flat over the US sidelights.
    plan = bumper_plan('bumper-rear', -7.5, -1, 13.0)
    face = smooth_table(UNDER_STATIONS, UNDER_HEIGHTS, UNDER_FACE, UNDER_SOFTNESS)
    surface = moved_out(plan, lambda s, z: face(np.abs(s), z), -1)
    panel(collection.name + '_Spoiler', collection, surface, under_outline(plan), [], materials['paint'], UNDER_RETURN,
          spacing=UNDER_SPACING, edge=UNDER_EDGE)
    shade = moved_out(plan, lambda s, z: face(np.abs(s), 0 * z - 15) - NOTCH_SHADE_DEPTH, -1)
    backing(collection.name + '_Notch', collection, shade, rounded_loop(NOTCH_SHADE, .3), 0, materials)
    centre = surface(np.array([EXHAUST_STATION]), np.array([TIP_Z]))[0] + (0, TIP_INSET, 0)
    turned(collection.name + '_Tip', collection, centre, PIPE, materials['chrome'], (0, 1))
    turned(collection.name + '_TipBore', collection, centre, BORE, materials['backing'], (0, -1))


GENERATOR = 'scripts/build-bomex.py'
build_kit({('BomexBigMouth', 'bumper-front'): big_mouth}, 'bomex-big-mouth', 'Bomex Big Mouth Inspired', GENERATOR)
build_kit({('BomexSkirts', 'skirts'): side_steps, ('BomexRear', 'bumper-rear'): under_spoiler}, 'bomex', 'Bomex Inspired', GENERATOR)
build_kit({('Bomex2Light', 'bumper-front'): two_light}, 'bomex-2light', 'Bomex 2Light Inspired', GENERATOR)
