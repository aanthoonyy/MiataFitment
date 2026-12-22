"""Create the D'Cuatro (Daytona) inspired NB kit: front bumper, side skirts, rear half spoiler and wing.

blender -b --python-exit-code 1 --python scripts/build-dcuatro-nb.py -- build/dcuatro-nb/public

Measured from five photos of one car wearing the whole kit, with cameras fitted to its lamps
and lid. The skirts come from one magazine photo of the maker's own car, so they are looser.
"""
import math
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from mathutils.interpolate import poly_3d_calc

sys.path.insert(0, str(Path(__file__).resolve().parent))
from kit_panels import Edge, add_mesh, backing, clone_stock, gaussian_smooth, panel, reference, resample, rounded_loop, smoothstep  # noqa: E402
from nb_panels import NB_SHELL, build_nb_kit, bumper_arch, side_arches  # noqa: E402
from nose_panels import dark_hole, eased, mirrored, rolled_rim, smooth_table  # noqa: E402

VALUE = 'dcuatro-nb'

# The new front starts at the stock nose's widest line, where the photos show a crease.
FRONT_TOP_Z, FRONT_BOTTOM_Z = -9.4, -20.6
FRONT_ARCH_LOW_Z = -17.5
SEAM_BLEND = 1.3
# The new skin lies a hair behind the stock nose, and its rolled top edge carries on up behind it.
SEAM_SINK = .035
# Behind its lower edge a dark sheet runs back to the stock floor's front edge, at (x, y, z).
FLOOR = [(0, 133.3, -20.2), (21.5, 133.3, -20.9), (28.8, 133.4, -20.2)]
FRONT_SPACING = (.42, .24)
FRONT_EDGE = Edge(radius=.14, clearance=.12)
# How far the skin stands outside the stock nose line, by distance round from the middle (rows) and height.
FRONT_HEIGHTS = (-9.4, -10.3, -11.3, -13.0, -15.0, -17.0, -18.1, -18.8, -19.5, -20.6)
FRONT_STATIONS = (0, 12, 18, 25, 32, 38, 46)
FRONT_OFFSETS = (
    (0, -.28, -.62, -.85, -.95, -.90, -.60, .02, .22, .02),
    (0, -.28, -.62, -.85, -.95, -.90, -.60, .02, .22, .02),
    (0, -.24, -.52, -.72, -.82, -.78, -.52, .02, .22, .02),
    (0, -.15, -.32, -.45, -.52, -.50, -.34, .02, .20, .02),
    (0, -.10, -.22, -.34, -.42, -.42, -.28, .00, .16, .00),
    (0, -.08, -.18, -.30, -.40, -.42, -.30, -.04, .10, -.04),
    (0, -.08, -.18, -.32, -.44, -.50, -.42, -.22, -.10, -.20),
)
FRONT_SOFTNESS = (3, .5)
# (x, z) of the right half of the mouth, from the middle of its lower edge round to the middle of its top.
MOUTH = [(0, -18.0), (6, -17.95), (11, -17.65), (14.8, -16.8), (17.2, -15.2), (18.3, -13.3), (18.15, -12.1), (17.0, -11.8), (10, -11.9), (0, -11.95)]
MOUTH_SOFTNESS, MOUTH_DEPTH = .55, 3.2
# Openings are painted this far in, then dark.
PAINTED_DEPTH = .45
# The brake ducts, as seen from the front, in a dish that spreads inwards and down.
DUCT_X, DUCT_Z, DUCT_HALF_WIDTH, DUCT_HALF_HEIGHT = 24.9, -14.95, 3.3, 2.85
DISH_X, DISH_Z, DISH_HALF_WIDTH, DISH_HALF_HEIGHT, DISH_DEPTH = 24.1, -15.0, 5.6, 4.0, .95
DUCT_DEPTH = 3.4

# The rear skin hangs this far outside the stock bumper, which stays whole behind it.
REAR_STAND, REAR_SPACING = .34, (.5, .3)
REAR_EDGE = Edge(radius=.12, clearance=.12)
# Its upper edge as (x or, past the corner, y, height), from the middle to the arch.
REAR_SEAM = [(0, -13.35), (12, -13.2), (20, -12.95), (24.5, -12.75), (26.6, -12.45), (28.0, -11.2), (28.9, -9.6), (29.8, -8.2), (31.0, -7.35), (33.0, -7.0), (37, -6.85), (48, -6.8)]
REAR_BOTTOM = [(0, -17.0), (22, -17.0), (30, -17.5), (38, -18.6), (48, -19.3)]
REAR_TUCK = 1.0
# A slim reflector sits on the stock bumper, on each lower corner of that edge: from, to, half its height.
REFLECTOR, REFLECTOR_STAND = (23.4, 26.4, .17), .1

# Side skirts: (y, z) from under the door, stepping up ahead of the rear wheel.
SKIRT_TOP = [(36, -13.4), (45.2, -13.4), (48.6, -17.25), (110, -17.45)]
SKIRT_BOTTOM_Z, SKIRT_FACE_X = -22.2, 32.95
SKIRT_SEAT, SKIRT_KICK, SKIRT_KICK_Y = .16, .6, (52, 41)
SKIRT_EDGE = Edge(radius=.13, level=(1, 0, 0), clearance=.16)
SKIRT_RETURN = 3.2

# Wing: half of its front edge from the middle to the tip, as (x, y).
WING_FRONT = [(0, 2.3), (7, 2.75), (13, 3.9), (18, 5.3), (22, 6.8), (24.6, 8.3), (26.6, 9.9), (28.5, 12.0)]
# Half of its trailing edge from the middle out, curling down on to the top of the lamp, as (x, y, z).
WING_REAR = [(0, -6.45, 7.55), (6, -6.35, 7.55), (11, -6.05, 7.5), (16, -5.5, 7.4), (20, -4.75, 7.2), (22.8, -3.85, 6.85), (24.8, -2.6, 6.2), (26.4, -.9, 5.0), (27.5, 1.1, 3.6), (28.15, 3.1, 2.35)]
# The top of the lamp and the lid's lower edge, which the rear face stops just above.
WING_LOWER = [(0, 1.95), (11.9, 1.62), (16.6, 1.6), (17.5, 2.15), (18.6, 2.5), (20.6, 2.74), (24.6, 2.9), (26.5, 2.7), (27.5, 2.42), (28.15, 2.15)]
WING_HALF_SHEET, WING_CHORD = 31.0, 11.0
WING_LIP, WING_TIP_LIP, WING_SEAT = .62, .2, .14
# The top is slightly crowned, more so over the quarter panels and their studs.
WING_CROWN, WING_END_CROWN = .12, .5
WING_SPACING = (.55, .3)
WING_EDGE = Edge(radius=.13, level=(1, 1, 1), clearance=.12)
# How much the top rounds over before the trailing edge, and how far the face below it is hollowed.
WING_ROUND, WING_HOLLOW = .55, .2
# The recess at each tip surrounds the stud standing on the stock quarter panel.
WING_HOLE, WING_HOLE_SIZE = (27.12, 7.1), (.95, .68)
HOLE_DEPTH = .2


def curve_through(points, softness, spacing=.1):
    """A smooth function (distance -> point) through half a symmetric line, mirrored about the middle."""
    half = np.array(points, dtype=float)
    whole = resample(np.vstack([half[:0:-1] * (-1, *[1] * (half.shape[1] - 1)), half]), spacing)
    whole = gaussian_smooth(whole, softness / spacing, False)
    stations = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(whole, axis=0), axis=1))])
    stations -= stations[-1] / 2
    return stations, whole


class StockLine:
    """A stock bumper's outline at one height: the true faceted line and a smooth one through it."""

    def __init__(self, slot, z, forward, arch_y, softness=2.2):
        stock = reference(['Stock • ' + slot])
        half = []
        for x in np.arange(0, 26.01, .25):
            hit, *_ = stock.ray_cast(Vector((x, 75 + forward * 100, z)), Vector((0, -forward, 0)), 90)
            half.append((x, hit.y))
        for y in np.arange(half[-1][1] - forward * .25, arch_y - forward * .01, -forward * .25):
            hit, *_ = stock.ray_cast(Vector((50, y, z)), Vector((-1, 0, 0)), 50)
            half.append((hit.x, y))
        self.true = np.array(half)
        self.forward = forward
        # Carried on straight past the arch, so smoothing doesn't shorten the ends.
        ahead = half[-1] + (np.subtract(half[-1], half[-9]) / np.linalg.norm(np.subtract(half[-1], half[-9]))) * np.arange(.25, 8, .25)[:, None]
        self.stations, self.line = curve_through(np.vstack([half, ahead]), softness)

    def __call__(self, s):
        s = np.asarray(s, dtype=float)
        at = lambda t: np.stack([np.interp(t, self.stations, self.line[:, i]) for i in (0, 1)], axis=-1)
        # A cubic B-spline over the samples keeps the slope smooth between them.
        point = sum(weight * at(s + step) for step, weight in ((-.1, 1 / 6), (0, 2 / 3), (.1, 1 / 6)))
        tangent = at(s + .4) - at(s - .4)
        tangent /= np.linalg.norm(tangent, axis=-1, keepdims=True)
        return point, np.stack([-tangent[..., 1], tangent[..., 0]], axis=-1) * self.forward

    def station_of(self, axis, value):
        half = self.stations >= 0
        return float(self.stations[half][np.argmin(np.abs(self.line[half, axis] - value))])

    def to_true(self, point, normal):
        """How far along `normal` the true faceted line lies from each point of the smooth one."""
        a, b = self.true[:-1], self.true[1:]
        side = np.sign(point[:, :1]) + (point[:, :1] == 0)
        p, n = point * np.hstack([side, np.ones_like(side)]), normal * np.hstack([side, np.ones_like(side)])
        edge = b - a
        cross = lambda u, v: u[..., 0] * v[..., 1] - u[..., 1] * v[..., 0]
        across = cross(n[:, None], edge[None])
        gap = a[None] - p[:, None]
        with np.errstate(divide='ignore', invalid='ignore'):
            reach, along = cross(gap, edge[None]) / across, cross(gap, n[:, None]) / across
        reach = np.where((along > -.02) & (along < 1.02) & (np.abs(reach) < 1.5), reach, np.inf)
        best = reach[np.arange(len(p)), np.abs(reach).argmin(axis=1)]
        return np.where(np.isfinite(best), best, 0)


def shifted(obj, move):
    """Move a panel's points without disturbing its smooth shading."""
    data = obj.data
    normals = [tuple(corner.vector) for corner in data.corner_normals]
    points = np.array([v.co for v in data.vertices])
    data.vertices.foreach_set('co', move(points).ravel())
    data.update()
    data.normals_split_custom_set(normals)


def reshade(collection, slot):
    """Give a cut stock panel back the smooth shading of the whole one; cutting it disturbs that."""
    for original in bpy.data.collections['Stock • ' + slot].objects:
        data = original.data
        tree = BVHTree.FromPolygons([v.co for v in data.vertices], [polygon.vertices for polygon in data.polygons])
        corners = [Vector(corner.vector) for corner in data.corner_normals]
        cut = bpy.data.objects[collection.name + '_' + original.name].data
        normals = []
        for polygon in cut.polygons:
            for index in polygon.vertices:
                point = cut.vertices[index].co
                # A hair towards the face's middle, so an edge point reads its own side of a crease.
                _, _, face, _ = tree.find_nearest(point.lerp(polygon.center, .01))
                loops = data.polygons[face].loop_indices
                weights = poly_3d_calc([data.vertices[v].co for v in data.polygons[face].vertices], point)
                normals.append(sum((corners[loop] * weight for loop, weight in zip(loops, weights)), Vector()).normalized())
        cut.normals_split_custom_set(normals)


def flat_to(line, s, z, offset):
    point, normal = line(s)
    flat = point + normal * np.asarray(offset)[..., None]
    return np.stack([flat[:, 0] * -line.forward, flat[:, 1], z], axis=1)


def held(points):
    """Interpolates (position, value) rows with rounded corners."""
    at, values = np.array(points, dtype=float).T
    return eased(at, values, .5)


# ---------------------------------------------------------------- front bumper

def dish(across, z):
    distance = np.hypot((across - DISH_X) / DISH_HALF_WIDTH, (z - DISH_Z) / DISH_HALF_HEIGHT)
    return DISH_DEPTH * smoothstep((1 - distance) / .5)


def front_surface(line):
    offsets = smooth_table(FRONT_STATIONS, FRONT_HEIGHTS, FRONT_OFFSETS, FRONT_SOFTNESS)

    def surface(s, z):
        reach = np.clip(np.abs(s), 0, FRONT_STATIONS[-1])
        across = np.abs(line(s)[0][:, 0])
        return flat_to(line, s, z, offsets(reach, np.clip(z, FRONT_HEIGHTS[-1] - .5, FRONT_HEIGHTS[0] + .5)) - dish(across, z))
    return surface


def in_sheet(surface, loop, reach):
    """An opening drawn as seen from the front, (x, z), as sheet points (station, z)."""
    stations = np.linspace(*reach, 1500)
    out = []
    for x, z in loop:
        across = np.abs(surface(stations, np.full_like(stations, z))[:, 0])
        out.append((math.copysign(np.interp(abs(x), across, stations), -x), z))
    out = np.array(out)
    area = np.sum(out[:, 0] * np.roll(out[:, 1], -1) - np.roll(out[:, 0], -1) * out[:, 1])
    return out if area > 0 else out[::-1]


def arch_outline(surface, arch, top_z, bottom, reach, softness=.08):
    """The panel's edge: along `bottom`, up the wheel arches and level across the top."""
    arch_z, arch_y = np.array(arch).T
    heights = np.linspace(bottom(reach[1]), top_z(reach[1]) if callable(top_z) else top_z, 34)
    stations = np.linspace(*reach, 900)
    ends = []
    for z in heights:
        y = surface(stations, np.full_like(stations, z))[:, 1]
        ends.append((float(stations[np.argmin(np.abs(y - np.interp(z, arch_z, arch_y)))]), float(z)))
    end = ends[0][0]
    low = [(s, float(bottom(abs(s)))) for s in np.linspace(-end + .6, end - .6, 120)]
    high = [(s, float(top_z(abs(s)))) for s in np.linspace(ends[-1][0] - .4, -ends[-1][0] + .4, 160)] if callable(top_z) else []
    return rounded_loop([*low, *ends, *high, *((-s, z) for s, z in reversed(ends))], softness)


def front_bumper(collection, materials):
    clone_stock('bumper-front', collection, FRONT_TOP_Z)
    reshade(collection, 'bumper-front')
    arch = [row for row in bumper_arch('bumper-front', np.arange(FRONT_ARCH_LOW_Z, FRONT_TOP_Z + .01, .3))]
    line = StockLine('bumper-front', FRONT_TOP_Z - .03, 1, arch[-1][1])
    surface = front_surface(line)
    end = line.station_of(1, arch[-1][1])
    outline = arch_outline(surface, arch, FRONT_TOP_Z, lambda s: FRONT_BOTTOM_Z, (end - 6, end + 3))
    half = np.array(MOUTH)
    mouth = in_sheet(surface, rounded_loop([*half, *(half[-2:0:-1] * (-1, 1))], MOUTH_SOFTNESS, .3), (0, 26))
    turn = np.linspace(0, 2 * math.pi, 56, endpoint=False)
    duct = in_sheet(surface, np.stack([DUCT_X + DUCT_HALF_WIDTH * np.cos(turn), DUCT_Z + DUCT_HALF_HEIGHT * np.sin(turn)], axis=1), (15, 42))
    ducts = [duct, mirrored(duct)]
    skin = panel(collection.name + '_Bumper', collection, surface, outline, [mouth, *ducts], materials['paint'], 1.6, .02, FRONT_SPACING, FRONT_EDGE)
    stitch(skin, line, surface)

    floor(collection, line, surface, end, materials['backing'])

    behind = lambda depth: lambda s, z: flat_to(line, s, z, np.full(len(s), -depth))
    for name, loop, depth in (('Mouth', mouth, MOUTH_DEPTH), ('DuctR', ducts[0], DUCT_DEPTH), ('DuctL', ducts[1], DUCT_DEPTH)):
        dark_hole(name, collection, rolled_rim(surface, loop, FRONT_EDGE), behind(depth), loop, PAINTED_DEPTH, materials)


def floor(collection, line, surface, end, material):
    """Closes the bumper from below, where the stock one turned under."""
    s = np.linspace(-end + 1.2, end - 1.2, 80)
    rim = surface(s, np.full(len(s), FRONT_BOTTOM_Z + .3)) - np.stack([-line(s)[1][:, 0], line(s)[1][:, 1], np.zeros(len(s))], axis=1) * 1.2
    xs, ys, zs = np.array(FLOOR).T
    x = np.clip(rim[:, 0], -xs[-1], xs[-1])
    back = np.stack([x, np.interp(np.abs(x), xs, ys), np.interp(np.abs(x), xs, zs)], axis=1)
    count = len(s)
    faces = [(i, i + 1, count + i + 1, count + i) for i in range(count - 1)]
    add_mesh(collection.name + '_Floor', collection, np.vstack([rim, back]), np.tile((0, 0, -1.0), (2 * count, 1)), faces, material)


def stitch(skin, line, surface):
    """Bend the top of the skin on to the stock nose's own faceted edge, so the two meet without a step."""
    def move(points):
        moved = points.copy()
        near = np.nonzero(points[:, 2] > FRONT_TOP_Z - SEAM_BLEND)[0]
        stations = np.linspace(-60, 60, 6001)
        plan = line(stations)[0] * (-1, 1)
        s = stations[[int(np.argmin(np.sum((plan - points[i, :2]) ** 2, axis=1))) for i in near]]
        point, normal = line(s)
        gap = line.to_true(point, normal) - line_offset(surface, line, s) - SEAM_SINK
        share = 1 - smoothstep((FRONT_TOP_Z - points[near, 2]) / SEAM_BLEND)
        shift = normal * (gap * share)[:, None]
        moved[near, 0] -= shift[:, 0]
        moved[near, 1] += shift[:, 1]
        return moved
    shifted(skin, move)


def line_offset(surface, line, s):
    """How far the finished surface stands off the smooth line along the seam."""
    on = surface(s, np.full(len(s), FRONT_TOP_Z))[:, :2] * (-1, 1)
    point, normal = line(s)
    return np.sum((on - point) * normal, axis=1)


# ---------------------------------------------------------------- rear half spoiler

def stock_bulge(slot, line, reach):
    """How far the stock bumper bulges past `line`, as a smooth function of station and height."""
    stock = reference(['Stock • ' + slot])
    stations, heights = np.arange(0, reach, .5), np.arange(-15.0, -5.9, .3)
    point, normal = line(stations)
    out = np.zeros((len(stations), len(heights)))
    for i, (p, n) in enumerate(zip(point, normal)):
        for j, z in enumerate(heights):
            hit, *_ = stock.ray_cast(Vector((*(p + n * 5), z)), Vector((*-n, 0)), 6.5)
            out[i, j] = max(0, (Vector((hit.x, hit.y)) - Vector(p)).dot(Vector(n))) if hit else np.nan
    for row in range(len(out)):
        good = np.isfinite(out[row])
        out[row] = np.interp(heights, heights[good], out[row, good]) if good.any() else out[row - 1]
    # Past its lower crease the bumper turns under; the skin carries straight on down instead.
    out = gaussian_smooth(gaussian_smooth(out, 2, False).T, 2, False).T

    def bulge(s, z):
        row, column = np.clip(np.abs(s) / .5, 0, len(stations) - 1.001), np.clip((z - heights[0]) / .3, 0, len(heights) - 1.001)
        i, j = row.astype(int), column.astype(int)
        a, b = row - i, column - j
        return (1 - a) * ((1 - b) * out[i, j] + b * out[i, j + 1]) + a * ((1 - b) * out[i + 1, j] + b * out[i + 1, j + 1])
    return bulge


def rear_surface(line, bottom, bulge, stand=REAR_STAND):
    def surface(s, z):
        tuck = np.clip((bottom(np.abs(s)) + 2.4 - z) / 2.4, 0, 1.3)
        return flat_to(line, s, z, stand + bulge(s, z) - REAR_TUCK * tuck ** 2)
    return surface


def rear_spoiler(collection, materials):
    clone_stock('bumper-rear', collection)
    arch = bumper_arch('bumper-rear', np.arange(-16.5, -6.4, .3))
    line = StockLine('bumper-rear', -13.4, -1, arch[0][1], 2.6)
    seam, bottom = held(REAR_SEAM), held(REAR_BOTTOM)
    end = line.station_of(1, arch[0][1])
    bulge = stock_bulge('bumper-rear', line, end)
    surface = rear_surface(line, bottom, bulge)
    outline = arch_outline(surface, arch, seam, bottom, (end - 6, end + 6), .16)
    panel(collection.name + '_Spoiler', collection, surface, outline, [], materials['paint'], 1.4, spacing=REAR_SPACING, edge=REAR_EDGE)
    low, high, half = REFLECTOR
    middle = (low + high) / 2
    strip = rear_surface(line, bottom, bulge, REFLECTOR_STAND)
    for side in (1, -1):
        z = float(seam(middle)) + .42
        loop = rounded_loop([(side * middle - (high - low) / 2, z - half), (side * middle + (high - low) / 2, z - half),
                             (side * middle + (high - low) / 2, z + half), (side * middle - (high - low) / 2, z + half)], .05, .12)
        panel(f"{collection.name}_Reflector{'R' if side > 0 else 'L'}", collection, strip, loop, [], materials['tail'], .15, spacing=(.4, .2), edge=Edge(radius=.03, clearance=.05))


# ---------------------------------------------------------------- side skirts

def body_face(z_rows, y_rows):
    """The body side as a smooth x(y, z), without the door's shut lines; straight on below the sill."""
    body = reference([NB_SHELL])
    xs = np.empty((len(y_rows), len(z_rows)))
    for i, y in enumerate(y_rows):
        for j, z in enumerate(z_rows):
            hit, *_ = body.ray_cast(Vector((50, y, z)), Vector((-1, 0, 0)), 50)
            xs[i, j] = hit.x if hit and hit.x > 30.5 else np.nan
    for j in range(len(z_rows)):
        good = np.isfinite(xs[:, j])
        xs[:, j] = np.interp(y_rows, y_rows[good], xs[good, j])
    widest = np.max([np.roll(np.pad(xs, ((3, 3), (0, 0)), 'edge'), k, axis=0)[3:-3] for k in range(-2, 3)], axis=0)
    smooth = gaussian_smooth(widest, 3, False)

    def side(y, z):
        row = np.clip((y - y_rows[0]) / (y_rows[1] - y_rows[0]), 0, len(y_rows) - 1.001)
        column = np.clip((z - z_rows[0]) / (z_rows[1] - z_rows[0]), 0, len(z_rows) - 1.001)
        i, j = row.astype(int), column.astype(int)
        a, b = row - i, column - j
        return ((1 - a) * ((1 - b) * smooth[i, j] + b * smooth[i, j + 1]) + a * ((1 - b) * smooth[i + 1, j] + b * smooth[i + 1, j + 1]))
    return side


def skirts(collection, materials):
    clone_stock('skirts', collection)
    side = body_face(np.arange(-17.6, -11.9, .4), np.arange(41, 103.01, .5))
    rows = np.array(side_arches(np.arange(-18.5, -11.9, .5)))
    rear, front = (np.polynomial.Polynomial.fit(rows[:, 0], rows[:, k], 3) for k in (1, 2))
    clamp = lambda z: np.clip(z, rows[0, 0], rows[-1, 0])
    top = eased(*np.array(SKIRT_TOP).T, .8)

    def shape(y, z):
        # The body tucks under below the door; the panel carries straight on down.
        seat = side(y, -16.6 + .5 * np.logaddexp(0, (z + 16.6) / .5)) + SKIRT_SEAT
        drop = np.clip((top(y) - z) / (top(y) - SKIRT_BOTTOM_Z), 0, 1.1)
        kick = SKIRT_KICK * smoothstep((SKIRT_KICK_Y[0] - y) / (SKIRT_KICK_Y[0] - SKIRT_KICK_Y[1]))
        return seat + (SKIRT_FACE_X + kick - seat) * drop ** 1.15

    roll = SKIRT_EDGE.radius
    forward = [(float(front(clamp(z))) - roll + .05, z) for z in np.linspace(SKIRT_BOTTOM_Z + roll, float(top(103)) - roll, 24)]
    back = [(float(rear(clamp(z))) + roll - .05, z) for z in np.linspace(float(top(41)) - roll, SKIRT_BOTTOM_Z + roll, 34)]
    low = [(y, SKIRT_BOTTOM_Z + roll) for y in np.linspace(back[-1][0] + .5, forward[0][0] - .5, 90)]
    high = [(y, float(top(y)) - roll) for y in np.linspace(forward[-1][0] - .4, back[0][0] + .4, 160)]
    outline = rounded_loop([*low, *forward, *high, *back], .1)
    right = lambda y, z: np.stack([shape(y, z), y, z], axis=1)
    left = lambda y, z: np.stack([-shape(-y, z), -y, z], axis=1)
    for name, surface, loop in (('R', right, outline), ('L', left, mirrored(outline))):
        panel(f'{collection.name}_Skirt{name}', collection, surface, loop, [], materials['paint'], SKIRT_RETURN, spacing=(.5, .3), edge=SKIRT_EDGE)


# ---------------------------------------------------------------- wing

class Wing:
    """One skin over (u, v): v runs back from the front edge (0) over the trailing edge and down the rear face.

    u counts inches along the trailing edge; the side edges join the front tips to the lamps.
    """

    def __init__(self):
        self.lid = reference([NB_SHELL])
        self.rear_at, self.rear = curve_through(WING_REAR, 1.0)
        self.front_at, self.front = curve_through(WING_FRONT, 1.0)
        self.half = self.rear_at[-1]
        self.lower = held(WING_LOWER)
        self.front_z = gaussian_smooth(self.lid_line(self.front)[:, None], 12, False)[:, 0]
        shares = np.linspace(0, 1, 60)
        tip, foot = np.array([*WING_FRONT[-1]]), np.array(WING_REAR[-1][:2])
        plan = tip + (foot - tip) * shares[:, None]
        self.side = np.column_stack([plan, gaussian_smooth(self.lid_line(plan)[:, None], 4, False)[:, 0] + WING_SEAT])
        self.side[-1] = WING_REAR[-1]

    def lid_line(self, plan):
        """The body's height under each point, over shut lines and small pits."""
        heights = []
        for x, y in plan:
            hits = [self.lid.ray_cast(Vector((x + dx, y + dy, 30)), Vector((0, 0, -1)), 60)[0] for dx in (-.4, 0, .4) for dy in (-.4, 0, .4)]
            heights.append(np.median([hit.z for hit in hits if hit]))
        return np.array(heights)

    def front_edge(self, share):
        at = share * self.front_at[-1]
        x, y = (np.interp(at, self.front_at, self.front[:, i]) for i in (0, 1))
        lip = WING_TIP_LIP + (WING_LIP - WING_TIP_LIP) * smoothstep((1 - np.abs(share)) / .22)
        return np.stack([x, y, np.interp(at, self.front_at, self.front_z) + lip], axis=-1)

    def rear_edge(self, share):
        at = share * self.half
        return np.stack([np.interp(at, self.rear_at, self.rear[:, i]) for i in range(3)], axis=-1)

    def side_edge(self, v, side):
        line = np.stack([np.interp(v, np.linspace(0, 1, len(self.side)), self.side[:, i]) for i in range(3)], axis=-1)
        return line * np.stack([side, np.ones_like(side), np.ones_like(side)], axis=-1)

    def top(self, share, v):
        """A Coons patch between the front, trailing and side edges."""
        v, across = v[..., None], ((share + 1) / 2)[..., None]
        one = np.ones_like(share)
        rows = (1 - v) * self.front_edge(share) + v * self.rear_edge(share)
        columns = (1 - across) * self.side_edge(v[..., 0], -one) + across * self.side_edge(v[..., 0], one)
        corners = sum(a * b * edge(k * one) for k, a in ((-1, 1 - across), (1, across)) for b, edge in ((1 - v, self.front_edge), (v, self.rear_edge)))
        crown = WING_CROWN + (WING_END_CROWN - WING_CROWN) * smoothstep((np.abs(share) - .6) / .25)
        crown = crown * (1 - np.abs(share) ** 8) * np.sin(math.pi * np.clip(v[..., 0], 0, 1))
        return rows + columns - corners + crown[..., None] * (0, 0, 1)

    def drop(self, share):
        """Height of the rear face under the trailing edge."""
        edge = self.rear_edge(share)
        return np.maximum(edge[..., 2] - self.lower(np.abs(edge[..., 0])), 0)

    def face(self, share, down):
        """The rear face, `down` inches under the trailing edge: hollowed under the edge, then back to the lid."""
        edge = self.rear_edge(share)
        drop = np.maximum(self.drop(share), .05)
        t = np.clip(down / drop, 0, 1.3)
        foot = self.foot_y(edge[..., 0])
        straight = edge[..., 1] + (foot - edge[..., 1]) * t
        hollow = WING_HOLLOW * np.clip(drop / 5, 0, 1) * np.sin(math.pi * np.clip(t, 0, 1)) ** 1.0
        return np.stack([edge[..., 0], straight + hollow, edge[..., 2] - down], axis=-1)

    def foot_y(self, x):
        """Where the lid's back stands behind the lower edge."""
        if not hasattr(self, 'foot'):
            xs = np.arange(0, 28.2, .3)
            ys = []
            for at in xs:
                hits = [self.lid.ray_cast(Vector((at, -40, float(self.lower(at)) + dz)), Vector((0, 1, 0)), 80)[0] for dz in (.1, .3, .5)]
                ys.append(min(hit.y for hit in hits if hit) - WING_SEAT)
            ys = np.array(ys)
            self.foot = xs, gaussian_smooth(ys[:, None], 4, False)[:, 0]
        return np.interp(np.abs(x), *self.foot)

    def skin(self, u, v):
        """The whole skin: v in 0..WING_CHORD is the top, beyond it inches down the rear face, rounded where they meet."""
        share = np.clip(u / WING_HALF_SHEET, -1, 1)

        def raw(at):
            over = np.clip(at / WING_CHORD, -.02, 1)
            return np.where((at <= WING_CHORD)[..., None], self.top(share, over), self.face(share, np.maximum(at - WING_CHORD, 0)))
        # Averaging along v rounds the trailing edge over; it narrows towards the lamps.
        reach = WING_ROUND * np.clip(self.drop(share) / 1.5, .02, 1) * smoothstep(2 - np.abs(v - WING_CHORD) / WING_ROUND)
        steps = np.linspace(-1, 1, 9)
        weights = (1 - steps ** 2 * .9)
        return sum(w * raw(v + step * reach) for step, w in zip(steps, weights)) / weights.sum()


def wing(collection, materials):
    shape = Wing()
    surface = lambda u, v: shape.skin(u, WING_CHORD - v)
    # The sheet's second axis runs forwards, so normals face out: 0 at the trailing edge.
    us = np.linspace(-WING_HALF_SHEET, WING_HALF_SHEET, 240)
    lower = [(u, -max(float(shape.drop(np.array(u / WING_HALF_SHEET))), .02)) for u in us]
    side = [(WING_HALF_SHEET, v) for v in np.linspace(.2, WING_CHORD - .2, 30)]
    front = [(u, WING_CHORD) for u in us[::-1]]
    outline = rounded_loop([*lower, *side, *front, *((-u, v) for u, v in reversed(side))], .06, .3)
    holes = [hole_loop(surface, sign) for sign in (1, -1)]
    skin = panel(collection.name + '_Blade', collection, surface, outline, holes, materials['paint'], .34, HOLE_DEPTH, WING_SPACING, WING_EDGE)
    for name, loop in zip('RL', holes):
        middle = loop.mean(axis=0)
        backing(f'{collection.name}_Hole{name}', collection, surface, middle + (loop - middle) * 1.12, HOLE_DEPTH, materials)
    return skin


def hole_loop(surface, side):
    """The small oval recess near each tip, placed on the sheet from its (x, y) on the car."""
    us, vs = np.meshgrid(np.linspace(18, 30.5, 120), np.linspace(.5, 10.5, 100))
    points = surface(us.ravel(), vs.ravel())
    nearest = np.argmin(np.sum((points[:, :2] - WING_HOLE) ** 2, axis=1))
    centre = np.array([us.ravel()[nearest], vs.ravel()[nearest]])
    turn = np.linspace(0, 2 * math.pi, 28, endpoint=False)
    loop = centre + np.stack([WING_HOLE_SIZE[0] * np.cos(turn), WING_HOLE_SIZE[1] * np.sin(turn)], axis=1)
    return loop if side > 0 else mirrored(loop)


if __name__ == '__main__':
    build_nb_kit({
        ('DcuatroNbFront', 'bumper-front'): front_bumper,
        ('DcuatroNbRear', 'bumper-rear'): rear_spoiler,
        ('DcuatroNbSkirts', 'skirts'): skirts,
        ('DcuatroNbWing', 'wing'): wing,
    }, VALUE)
