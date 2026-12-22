"""Create RS Active (Racing Sports Active) inspired parts on the NA stock mounting surfaces.

blender -b --python-exit-code 1 --python scripts/build-rs-active.py -- build/rs-active

Shapes are read from the maker's own catalogue photos (rs-active.jp, archived): front
spoilers Type I and III, the side step shared by every type, rear bumper Type I and rear
spoiler Type I. The Type II front follows a magazine photo of the maker's demo car.
"""
import math
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from kit_panels import (  # noqa: E402
    FRONT_ARCH, FRONT_TOP_Z, OUTLINE_SPACING, REAR_ARCH, REAR_TOP_Z, Edge, add_mesh, backing, build_kit,
    bumper_plan, clone_stock, gaussian_smooth, panel, reference, resample, rounded_loop,
    smoothstep, station_at, sunk, valance_outline,
)
from skirt_panels import (  # noqa: E402
    BODY_LINE, DOOR_SILL, SEAT, add_skirts, end_panel, line, ramp, rises_to, scooped, section, upper_of,
)

GENERATOR = 'scripts/build-rs-active.py'

# Level across the nose, a little deeper beside the wheels, as in the maker's side views.
FRONT_BOTTOM_Z, FRONT_END_BOTTOM_Z = -19.9, -20.5
FRONT_SPACING = (.62, .27)
# The Type III pocket needs closer rows, paid for with wider columns elsewhere.
POCKET_SPACING = (.95, .19)
MOUTH_DEPTH = 3.0
# Extra columns of points where a lamp pocket turns sharply: how many times denser, and how wide.
POCKET_DENSITY, POCKET_REACH = 4.2, 3.0

FOG_X, FOG_Z = 24.0, -14.4
FOG_HALF_WIDTH, FOG_HALF_HEIGHT = 3.9, 1.7
FOG_LENS_INSET = .22
FLUTE_PITCH, FLUTE_DEPTH = .5, .05

# Front faces as inches outside the stock nose line, by distance round the bumper (rows,
# from the centre to the wheel arch) and height (columns). The nose falls back to a
# waist at the mouth, and only a thin lip returns towards the nose line.
FACE_STATIONS = [0, 9, 17, 23, 28, 34, 41]
FACE_HEIGHTS = [-8.8, -10.3, -12.0, -13.8, -15.3, -16.5, -17.4, -18.3, -19.2, -20.5]
FACE_1 = [
    [0, -.10, -.60, -1.35, -1.75, -1.55, -1.00, -.65, -.80, -1.55],
    [0, -.10, -.60, -1.35, -1.75, -1.55, -1.00, -.65, -.80, -1.55],
    [0, -.10, -.55, -1.25, -1.65, -1.45, -.95, -.60, -.75, -1.50],
    [0, -.10, -.50, -1.10, -1.45, -1.30, -.85, -.55, -.70, -1.45],
    [0, -.10, -.45, -.95, -1.25, -1.20, -.90, -.70, -.80, -1.45],
    [0, -.10, -.35, -.75, -1.05, -1.15, -1.10, -1.05, -1.10, -1.40],
    [0, -.05, -.15, -.30, -.45, -.60, -.70, -.75, -.85, -1.00],
]
# Flatter than Type I: its lamps sit almost flush with the skin.
FACE_2 = [
    [0, -.10, -.45, -1.00, -1.35, -1.20, -.85, -.60, -.75, -1.45],
    [0, -.10, -.45, -1.00, -1.35, -1.20, -.85, -.60, -.75, -1.45],
    [0, -.10, -.45, -.95, -1.25, -1.15, -.80, -.55, -.70, -1.40],
    [0, -.10, -.40, -.80, -1.05, -1.00, -.75, -.50, -.65, -1.40],
    [0, -.10, -.35, -.75, -1.00, -1.00, -.80, -.70, -.80, -1.45],
    [0, -.10, -.30, -.65, -.95, -1.05, -1.05, -1.00, -1.05, -1.35],
    [0, -.05, -.15, -.30, -.45, -.60, -.70, -.75, -.85, -1.00],
]
# The deepest waist, with the lip standing under it as a shelf.
FACE_3 = [
    [0, -.15, -.85, -1.95, -2.60, -2.20, -1.25, -.75, -.90, -1.65],
    [0, -.15, -.85, -1.95, -2.60, -2.20, -1.25, -.75, -.90, -1.65],
    [0, -.15, -.80, -1.80, -2.45, -2.15, -1.25, -.75, -.90, -1.65],
    [0, -.15, -.65, -1.40, -1.95, -1.80, -1.15, -.75, -.90, -1.60],
    [0, -.10, -.50, -1.05, -1.45, -1.40, -1.10, -.90, -1.00, -1.60],
    [0, -.10, -.35, -.75, -1.05, -1.15, -1.10, -1.05, -1.10, -1.40],
    [0, -.05, -.15, -.30, -.45, -.60, -.70, -.75, -.85, -1.00],
]

ROUND_LAMP_X, ROUND_LAMP_Z, ROUND_LAMP_RADIUS = 26.6, -14.3, 1.75
ROUND_POCKET_DEPTH = 2.4
# The lamp stands this far off the pocket floor, and turns this much of the way from
# straight ahead to square with the skin, so the pocket's outer wall hides its side.
ROUND_LAMP_STANDOFF, ROUND_LAMP_TURN = .45, .7

REAR_BOTTOM_Z = -19.0
REAR_CORNER_Z = -19.2
# Measured from the maker's side photo of the yellow car, by fitting its camera to the tail light,
# arch and bumper line. Offsets from the stock plan curve: below the round face the middle falls
# deep under the car to a thin lip, well ahead of the bumper's widest line.
REAR_FACE_HEIGHTS = [-5, -9.5, -11.5, -13, -14.2, -15.2, -16.4, -17.3, -17.75, -18.25, -19, -20.5]
REAR_MIDDLE_FACE = [.05, .05, -.1, -.5, -1.35, -2.4, -3.5, -4.35, -4.45, -3.45, -3.4, -3.9]
REAR_CORNER_FACE = [.05, .03, -.3, -.85, -1.45, -1.95, -2.5, -2.85, -2.95, -3.0, -3.05, -3.1]
# Beside the wheel the lower corner turns back out by this much, to just inside the body side.
REAR_FLARE = 2.75
REAR_SPACING = (.8, .3)
EXHAUST_X, EXHAUST_NOTCH_RADIUS = 18.0, 2.7
TIP_LENGTH, TIP_RADIUS = 7.0, 1.4

# Side step: two tall panels, near upright, joined by a step whose top falls to a ridge
# and then turns down into a flat face. X values are distances from the centreline.
STEP_RIDGE_Z = -17.9
STEP_REAR_X, STEP_FRONT_X = 33.7, 33.2
STEP_MIDDLE_Z, STEP_REAR_DROP, STEP_FRONT_DROP = -20.05, .45, .85
# The step's top runs out into the panels: to a point behind the door, a blunt nose ahead.
STEP_TIPS = (45.2, 97.4)
# The front panel is folded in towards the wheel along a line sweeping down from the arch.
FOLD_WIDTH_TOP, FOLD_WIDTH, FOLD_DEPTH = .5, 3.2, 1.35

# Rear spoiler stations from the centreline to the tip on the fender: leading edge (x, y),
# trailing edge (x, y), height of the trailing edge, and thickness there.
WING_STATIONS = np.array([
    # t     lead x  lead y  trail x trail y  top z  thick
    [0.00,  0.0,    1.8,    0.0,    -7.7,    9.5,   1.85],
    [0.25,  8.0,    2.0,    8.2,    -7.4,    9.4,   1.85],
    [0.50,  15.8,   2.9,    16.6,   -6.1,    9.1,   1.80],
    [0.70,  20.8,   4.7,    22.4,   -3.1,    8.4,   1.60],
    [0.85,  23.9,   7.2,    25.7,   1.9,     7.2,   1.20],
    [0.95,  25.7,   10.0,   27.0,   7.4,     6.0,   .65],
    [1.00,  26.9,   12.4,   27.3,   11.9,    5.35,  .12],
])
WING_STATION_COUNT = 97
# How far back along the section the spoiler sits on the body before it overhangs.
WING_SEAT = .46
WING_LEADING_STEP = .6
WING_SINK = .25


# Shape helpers -------------------------------------------------------------------------

def capsule(center, half_width, half_height, exponent):
    """A closed superellipse loop: 2 is an ellipse, larger values are squarer."""
    angles = np.linspace(0, 2 * math.pi, 1441)
    cosine, sine = np.cos(angles), np.sin(angles)
    dense = np.stack([
        center[0] + half_width * np.sign(cosine) * np.abs(cosine) ** (2 / exponent),
        center[1] + half_height * np.sign(sine) * np.abs(sine) ** (2 / exponent),
    ], axis=1)
    return resample(dense, OUTLINE_SPACING)[:-1]


def capsule_distance(s, z, center, half_width, half_height):
    """Distance outside a round-ended slot, 0 anywhere within it."""
    beyond = np.maximum(np.abs(s - center[0]) - (half_width - half_height), 0)
    return np.maximum(np.hypot(beyond, z - center[1]) - half_height, 0)


def pushed(plan, projection, forward):
    """A bumper surface: the stock plan curve moved out by projection(s, z)."""
    def surface(s, z):
        point, normal = plan(s)
        flat = point + normal * projection(s, z)[:, None]
        return np.stack([flat[:, 0] * -forward, flat[:, 1], z], axis=1)
    return surface


class PocketWarp:
    """Sheet columns packed closer together around two mirrored stations.

    The panel tools lay points on an even grid, so the grid is stretched instead: a
    pocket's tight walls get the points they need without refining the whole bumper.
    """

    def __init__(self, station):
        self.true = np.linspace(-80, 80, 6401)
        near = np.exp(-.5 * ((np.abs(self.true) - station) / POCKET_REACH) ** 2)
        density = 1 + (POCKET_DENSITY - 1) * near
        stretched = np.concatenate([[0], np.cumsum((density[1:] + density[:-1]) / 2 * np.diff(self.true))])
        self.stretched = stretched - stretched[-1] / 2

    def loop(self, points):
        return np.stack([np.interp(points[:, 0], self.true, self.stretched), points[:, 1]], axis=1)

    def surface(self, surface):
        return lambda u, z: surface(np.interp(u, self.stretched, self.true), z)


def lathe(name, collection, center, profile, material, axis=(0, 1, 0), inward=False, segments=36):
    """A round part from (distance along `axis`, radius) points; `inward` faces the inside of a bore."""
    profile = np.array(profile, dtype=float)
    slope = np.gradient(profile, axis=0)
    angles = np.linspace(0, 2 * math.pi, segments, endpoint=False)
    along = np.array(axis, dtype=float)
    across = np.cross(along, (0, 0, 1))
    circle = np.outer(np.cos(angles), across) + np.outer(np.sin(angles), (0, 0, 1))
    positions = np.vstack([circle * radius + along * distance for distance, radius in profile]) + center
    normals = np.vstack([circle * step_along - along * step_radius for step_along, step_radius in slope])
    normals /= np.maximum(np.linalg.norm(normals, axis=1, keepdims=True), 1e-9)
    faces = [(i * segments + (j + 1) % segments, i * segments + j, (i + 1) * segments + j, (i + 1) * segments + (j + 1) % segments)
             for i in range(len(profile) - 1) for j in range(segments)]
    runs_backwards = profile[-1, 0] < profile[0, 0]
    if runs_backwards != inward:
        faces, normals = [face[::-1] for face in faces], -normals
    add_mesh(name, collection, positions, normals, faces, material)


def lamp_glass():
    """Clear moulded glass: pale enough to read as a lens over its reflector."""
    glass = bpy.data.materials.get('Miata_Lens_Fog') or bpy.data.materials.new('Miata_Lens_Fog')
    glass.use_nodes = True
    shader = glass.node_tree.nodes['Principled BSDF']
    shader.inputs['Base Color'].default_value = (.85, .87, .9, 1)
    shader.inputs['Metallic'].default_value = .1
    shader.inputs['Roughness'].default_value = .16
    return glass


# Front spoilers ------------------------------------------------------------------------

def spline_weights(knots):
    """A natural cubic spline through `knots` as weights(x), one column per knot."""
    knots = np.array(knots, dtype=float)
    count, gap = len(knots), np.diff(knots)
    bend, rise = np.eye(count), np.zeros((count, count))
    for i in range(1, count - 1):
        bend[i, i - 1:i + 2] = gap[i - 1], 2 * (gap[i - 1] + gap[i]), gap[i]
        rise[i, i - 1:i + 2] = 6 / gap[i - 1], -6 / gap[i - 1] - 6 / gap[i], 6 / gap[i]
    second = np.linalg.solve(bend, rise)

    def weights(x):
        x = np.clip(x, knots[0], knots[-1])
        i = np.clip(np.searchsorted(knots, x, 'right') - 1, 0, count - 2)
        b = ((x - knots[i]) / gap[i])[:, None]
        a = 1 - b
        rows = np.eye(count)
        return (a * rows[i] + b * rows[i + 1]
                + ((a ** 3 - a) * second[i] + (b ** 3 - b) * second[i + 1]) * gap[i][:, None] ** 2 / 6)
    return weights


def sculpted_face(table):
    """projection(s, z) running smoothly through a table of offsets, alike on both sides."""
    table = np.array(table)[:, ::-1]
    stations = np.array(FACE_STATIONS)
    along = spline_weights(np.concatenate([-stations[:0:-1], stations]))
    up = spline_weights(FACE_HEIGHTS[::-1])
    whole = np.vstack([table[:0:-1], table])
    return lambda s, z: np.sum((along(s) @ whole) * up(z), axis=1)


def scoop(s, z, mouth, reach, depth):
    """The skin rolling in towards the mouth."""
    return -depth * (1 - smoothstep(capsule_distance(s, z, *mouth) / reach))


def front_spoiler(collection, materials, projection, mouth, mouth_exponent, lamp_openings=(), warp=None, spacing=FRONT_SPACING):
    """Stock nose above the moulding, an authored spoiler with a mouth below it."""
    clone_stock('bumper-front', collection, FRONT_TOP_Z)
    # These parts have no side marker, and the stock amber lens would hang in front of them.
    for obj in [obj for obj in collection.objects if 'Lamp_Amber' in obj.name]:
        collection.objects.unlink(obj)
    plan = bumper_plan('bumper-front', -9.5, 1, 132.5)
    surface = pushed(plan, projection, 1)
    opening = capsule(*mouth, mouth_exponent)
    outline = valance_outline(plan, FRONT_TOP_Z, FRONT_END_BOTTOM_Z, FRONT_ARCH, [
        (s, FRONT_BOTTOM_Z + (FRONT_END_BOTTOM_Z - FRONT_BOTTOM_Z) * smoothstep((abs(s) - 22) / 14)) for s in np.linspace(-36, 36, 37)])
    holes = [opening, *lamp_openings]
    skin = surface
    if warp:
        outline, holes, skin = warp.loop(outline), [warp.loop(hole) for hole in holes], warp.surface(surface)
    panel(collection.name + '_Spoiler', collection, skin, outline, holes, materials['paint'], 1.4, MOUTH_DEPTH, spacing)
    level_face = pushed(plan, lambda s, z: 0 * z - 2.0, 1)
    backing(collection.name + '_Mouth', collection, level_face, opening * (1.03, 1), MOUTH_DEPTH - .6, materials)
    return plan, surface


MOUTH_1 = ((0, -13.35), 16.6, 2.5)
MOUTH_2 = ((0, -13.6), 16.0, 2.6)
MOUTH_3 = ((0, -13.8), 15.8, 2.35)


def front_type_1(collection, materials):
    face = sculpted_face(FACE_1)

    def projection(s, z):
        return face(s, z) + scoop(s, z, MOUTH_1, 1.3, .5)
    front_spoiler(collection, materials, projection, MOUTH_1, 3.2)


def front_type_2(collection, materials):
    face = sculpted_face(FACE_2)

    def projection(s, z):
        return face(s, z) + scoop(s, z, MOUTH_2, 1.2, .4)

    fog_s = station_at(bumper_plan('bumper-front', -9.5, 1, 132.5), 0, FOG_X)
    fogs = [capsule((side * fog_s, FOG_Z), FOG_HALF_WIDTH, FOG_HALF_HEIGHT, 6) for side in (1, -1)]
    _, surface = front_spoiler(collection, materials, projection, MOUTH_2, 3.0, fogs)

    def lens(s, z):
        # The inner chamber is fluted; the outer one, past a groove, is plain.
        across = np.abs(s) - fog_s
        flutes = FLUTE_DEPTH * np.cos(across * 2 * math.pi / FLUTE_PITCH) * smoothstep((.2 - across) / .3)
        groove = .22 * np.exp(-.5 * ((across - .5) / .1) ** 2)
        positions = sunk(surface, FOG_LENS_INSET)(s, z)
        return positions - np.stack([0 * s, flutes + groove, 0 * s], axis=1)

    glass = lamp_glass()
    for name, side in (('L', 1), ('R', -1)):
        # Slightly oversize, so its edge hides behind the opening's rolled lip.
        outline = capsule((side * fog_s, FOG_Z), FOG_HALF_WIDTH - .03, FOG_HALF_HEIGHT - .03, 6)
        panel(f'{collection.name}_Fog{name}', collection, lens, outline, [], glass, .5, spacing=(.13, .4), edge=Edge(.05, clearance=.08))


def front_type_3(collection, materials):
    lamp_s = station_at(bumper_plan('bumper-front', -9.5, 1, 132.5), 0, ROUND_LAMP_X)

    def pocket(s, z):
        """A teardrop: steep round the lamp's outer half, running out flat towards the mouth."""
        inboard = lamp_s - np.abs(s)
        half_height = 2.0 - .5 * smoothstep(inboard / 9)
        center_z = ROUND_LAMP_Z - .25 * smoothstep(inboard / 6)
        beyond = np.hypot(np.minimum(inboard, 0), z - center_z)
        walls = smoothstep((half_height + .95 - beyond) / 1.8)
        return -ROUND_POCKET_DEPTH * walls * smoothstep((10.0 - inboard) / 8.5)

    face = sculpted_face(FACE_3)

    def projection(s, z):
        return face(s, z) + scoop(s, z, MOUTH_3, 1.4, .6) + pocket(s, z)

    plan, surface = front_spoiler(collection, materials, projection, MOUTH_3, 2.8, warp=PocketWarp(lamp_s), spacing=POCKET_SPACING)
    glass = lamp_glass()
    radius = ROUND_LAMP_RADIUS
    for name, side in (('L', 1), ('R', -1)):
        square = plan(np.array([-side * lamp_s]))[1][0]
        axis = np.array([square[0], square[1], 0]) * ROUND_LAMP_TURN + np.array([0, 1 - ROUND_LAMP_TURN, 0])
        axis /= np.linalg.norm(axis)
        seat = surface(np.array([side * lamp_s]), np.array([ROUND_LAMP_Z]))[0] + axis * ROUND_LAMP_STANDOFF
        dome = [(.25 + .4 * math.sin(a), radius * .93 * math.cos(a)) for a in np.linspace(0, math.pi / 2 - .01, 9)]
        bezel = [(-2.6, radius), (.1, radius), (.32, radius * .985), (.36, radius * .955), (.3, radius * .92), (.1, radius * .9)]
        lathe(f'{collection.name}_Lamp{name}', collection, seat, dome, glass, axis)
        lathe(f'{collection.name}_Bezel{name}', collection, seat, bezel, materials['chrome'], axis)


# Rear bumper ---------------------------------------------------------------------------

def rear_curve(offsets):
    """A smooth offset(z) through one face's offsets at REAR_FACE_HEIGHTS."""
    grid = np.arange(-24, -2, .05)
    smooth = gaussian_smooth(np.interp(grid, REAR_FACE_HEIGHTS[::-1], offsets[::-1]), 4, False)
    return lambda z: np.interp(z, grid, smooth)


def rear_bumper(collection, materials):
    clone_stock('bumper-rear', collection, REAR_TOP_Z)
    plan = bumper_plan('bumper-rear', -7.5, -1, 13.0)
    exhaust = station_at(plan, 0, EXHAUST_X)
    wheel_end = station_at(plan, 1, 11.5)
    middle_face, corner_face = rear_curve(REAR_MIDDLE_FACE), rear_curve(REAR_CORNER_FACE)

    def projection(s, z):
        middle = 1 - smoothstep((np.abs(s) - 19) / 8)
        flare = REAR_FLARE * smoothstep((np.abs(s) - wheel_end + 7.5) / 7) * smoothstep((-z - 8.5) / 9.5)
        return middle_face(z) * middle + corner_face(z) * (1 - middle) + flare

    surface = pushed(plan, projection, -1)
    angles = np.linspace(math.pi, 0, 25)
    notch = [(exhaust + EXHAUST_NOTCH_RADIUS * math.cos(a), REAR_BOTTOM_Z + .4 + 3.0 * math.sin(a)) for a in angles]
    left = [(-34, REAR_CORNER_Z), (-27, -19.1), (-21, REAR_BOTTOM_Z)]
    right = [(exhaust + 2.8, REAR_BOTTOM_Z), (27, -19.1), (34, REAR_CORNER_Z)]
    outline = valance_outline(plan, REAR_TOP_Z, REAR_CORNER_Z, REAR_ARCH, [*left, (exhaust - 2.8, REAR_BOTTOM_Z), *notch, *right])
    panel(collection.name + '_Bumper', collection, surface, outline, [], materials['paint'], 2.4, spacing=REAR_SPACING)
    behind_notch = rounded_loop([(exhaust - 7, -19.0), (exhaust + 7, -19.0), (exhaust + 7, -14.5), (exhaust - 7, -14.5)], .4)
    backing(collection.name + '_Exhaust', collection, pushed(plan, lambda s, z: 0 * z - 3.4, -1), behind_notch, 2.6, materials)
    exhaust_tip(collection, surface(np.array([exhaust]), np.array([-18.0]))[0], materials)


def exhaust_tip(collection, center, materials):
    """A plain tail pipe filling the cutout; its open end points rearwards."""
    half, radius, wall = TIP_LENGTH / 2, TIP_RADIUS, .16
    center = center + (0, half - .5, 0)
    pipe = [(half, radius), (-half + .3, radius), (-half + .08, radius - .02), (-half, radius - .08), (-half + .08, radius - .14), (-half + .3, radius - wall)]
    lathe(collection.name + '_Tip', collection, center, pipe, materials['chrome'])
    lathe(collection.name + '_TipBore', collection, center, [(-half + 2.4, radius - wall), (-half + .3, radius - wall)], materials['backing'], inward=True)
    lathe(collection.name + '_TipShade', collection, center, [(-half + 2.4, radius - wall), (-half + 2.39, .01)], materials['backing'])


# Side steps ----------------------------------------------------------------------------

def step_bottom(y):
    """The lower edge: arched under the door, dropping to a point beside each wheel."""
    along = np.clip((np.asarray(y, dtype=float) - 72.5) / 32.5, -1, 1)
    return STEP_MIDDLE_Z - np.where(along < 0, STEP_REAR_DROP, STEP_FRONT_DROP) * np.abs(along) ** 3


def step_shape(y, z, body, arches):
    bottom, sill = step_bottom(y), line(DOOR_SILL, y)
    bottom_x = STEP_REAR_X + (STEP_FRONT_X - STEP_REAR_X) * smoothstep((y - 45) / 52)
    panel_x = end_panel(y, z, body, bottom, bottom_x)
    ridge_x = end_panel(y, STEP_RIDGE_Z, body, bottom, bottom_x)
    sill_x = body(y, sill) + SEAT
    floor = section(z, [(sill, sill_x), (STEP_RIDGE_Z + 0 * y, ridge_x), (bottom, bottom_x)], (.35,))
    skin = scooped(y, z, body, panel_x, floor, rises_to(STEP_TIPS, ridge_x - sill_x), crease=.3)
    down = smoothstep((line(BODY_LINE, y) - z) / 9)
    width = FOLD_WIDTH_TOP + (FOLD_WIDTH - FOLD_WIDTH_TOP) * down
    fold = FOLD_DEPTH * down / width * ramp(y - arches[1](z) + width, .3)
    return upper_of(skin - fold, body(y, z) + SEAT, .1)


def skirts(collection, materials):
    clone_stock('skirts', collection)
    add_skirts(collection, materials, step_shape, step_bottom)


# Rear spoiler --------------------------------------------------------------------------

def wing_section(lead, trail, seat, deck, top_z, thickness):
    """One closed fore-aft slice as rings of (blend from lead to trail, z)."""
    lead_deck, seat_deck = deck
    ease = np.linspace(0, 1, 26)
    lead_top = lead_deck + WING_LEADING_STEP * min(1, thickness)
    top = [(u, lead_top + (top_z - lead_top) * (.72 * u + .28 * u * u)) for u in ease]
    reach = max(np.linalg.norm(trail - lead), .1)
    lip = [(1 + (thickness / 2) * math.sin(a) * .8 / reach, top_z - thickness / 2 + (thickness / 2) * math.cos(a))
           for a in np.linspace(.35, math.pi - .35, 8)]
    # Sweeps up from the seat, then flattens under the trailing edge.
    under = [(1 + (seat - 1) * u, (top_z - thickness) + (seat_deck - WING_SINK - top_z + thickness) * u ** 1.6) for u in np.linspace(0, 1, 16)]
    base = [(seat * (1 - u), (seat_deck + (lead_deck - seat_deck) * u) - WING_SINK) for u in np.linspace(.12, 1, 8)]
    return np.array(top + lip + under + base)


def rear_spoiler(collection, materials):
    body = reference(['NA • Fixed shell'])

    def deck_heights(points):
        heights = []
        for x, y in points:
            hit, *_ = body.ray_cast(Vector((x, y, 40)), Vector((0, 0, -1)), 60)
            heights.append(hit.z)
        # Seams and the lid's gap would otherwise print through to the spoiler.
        return gaussian_smooth(np.array(heights), 1.5, False)

    t = np.linspace(-1, 1, WING_STATION_COUNT)
    # Crowd stations towards the tips, where the plan curves hardest.
    t = np.sign(t) * (1 - (1 - np.abs(t)) ** 1.35)
    lead_x, lead_y, trail_x, trail_y, top_z, thickness = (
        gaussian_smooth(np.interp(np.abs(t), WING_STATIONS[:, 0], column), 3, False) for column in WING_STATIONS[:, 1:].T)
    lead = np.stack([lead_x * np.sign(t), lead_y], axis=1)
    trail = np.stack([trail_x * np.sign(t), trail_y], axis=1)
    seat = np.full(len(t), WING_SEAT)
    lead_deck = deck_heights(lead)
    seat_deck = deck_heights(lead + (trail - lead) * seat[:, None])
    grid = []
    for i in range(len(t)):
        section = wing_section(lead[i], trail[i], seat[i], (lead_deck[i], seat_deck[i]), top_z[i], thickness[i])
        flat = lead[i] + (trail[i] - lead[i]) * section[:, :1]
        grid.append(np.column_stack([flat, section[:, 1]]))
    grid = np.array(grid)
    grid = np.stack([gaussian_smooth(ring, .8, True) for ring in grid])
    along = np.gradient(grid, axis=0)
    around = np.roll(grid, -1, axis=1) - np.roll(grid, 1, axis=1)
    normals = np.cross(around, along)
    normals /= np.maximum(np.linalg.norm(normals, axis=2, keepdims=True), 1e-9)
    rows, columns = grid.shape[:2]
    faces = [(i * columns + j, i * columns + (j + 1) % columns, (i + 1) * columns + (j + 1) % columns, (i + 1) * columns + j)
             for i in range(rows - 1) for j in range(columns)]
    positions, shading = [grid.reshape(-1, 3)], [normals.reshape(-1, 3)]
    # Close both tips with a fan of their own, so the cap keeps a crisp edge.
    for row, outward in ((0, -1), (rows - 1, 1)):
        start = sum(len(block) for block in positions)
        ring = grid[row]
        positions.append(np.vstack([ring, ring.mean(axis=0)]))
        shading.append(np.tile([outward * .8, .6, 0], (columns + 1, 1)))
        fan = [(start + columns, start + j, start + (j + 1) % columns) for j in range(columns)]
        faces += [face[::-1] for face in fan] if outward < 0 else fan
    add_mesh(collection.name + '_Spoiler', collection, np.vstack(positions), np.vstack(shading), faces, materials['paint'])


PRODUCTS = [
    ({('RSActiveFront1', 'bumper-front'): front_type_1, ('RSActiveRear1', 'bumper-rear'): rear_bumper,
      ('RSActiveWing1', 'wing'): rear_spoiler}, 'rs-active-1', 'RS Active Type I Inspired'),
    ({('RSActiveFront2', 'bumper-front'): front_type_2}, 'rs-active-2', 'RS Active Type II Inspired'),
    ({('RSActiveFront3', 'bumper-front'): front_type_3}, 'rs-active-3', 'RS Active Type III Inspired'),
    ({('RSActiveSkirts', 'skirts'): skirts}, 'rs-active', 'RS Active Inspired'),
]
for parts, value, label in PRODUCTS:
    build_kit(parts, value, label, GENERATOR)
