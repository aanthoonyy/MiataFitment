"""Create a D'Cuatro (Daytona) inspired NA front bumper with two large round lamps.

blender -b --python-exit-code 1 --python scripts/build-dcuatro.py -- build/dcuatro

Proportions are read from a head-on photo of the bare bumper and three-quarter photos of
two cars wearing it: a wide dished mouth with a blade and slot below it, 6.7 inch lamps
facing forward from the corners, and a deep, nearly vertical apron without side markers.
"""
import math
import sys
from pathlib import Path

import bpy
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from kit_panels import (  # noqa: E402
    FRONT_ARCH, FRONT_TOP_Z, add_mesh, backing, build_kit, bumper_plan, clone_stock, panel,
    rounded_loop, smoothstep, station_at, trapezoid,
)

SPACING = (.42, .28)
BOTTOM_Z = -20.4
END_BOTTOM_Z = -20.4

# Mouth, blade and slot sit in one shallow dish.
DISH_CENTER_Z, DISH_HALF_WIDTH, DISH_HALF_HEIGHT, DISH_DEPTH = -15.3, 18.0, 4.1, 1.5
MOUTH_Z, MOUTH_HALF_WIDTH, MOUTH_HALF_HEIGHT = -13.95, 15.9, 1.6
SLOT_Z, SLOT_HALF_WIDTH, SLOT_HALF_HEIGHT = -16.95, 12.3, .36
# The blade between them stands proud of the dish.
BLADE_Z = -16.0
OPENING_DEPTH = 2.6
MOUTH_RETURN = 2.4
# Between its lamps the face stands this far behind the stock nose line. Each corner is
# squared off to carry its lamp, then falls away behind it towards the wheel.
NOSE_SETBACK, CORNER_REACH, FLANK_SETBACK, ARCH_SETBACK = -1.15, .85, -.85, -.6
CORNER_END, FLANK_START, ARCH_START = 25.0, 34.5, 35.0
SETBACK_BLEND = .22
# The squared corner melts back into a plain curve below its lamp, so the lower edge sweeps cleanly.
CORNER_FADE_Z, CORNER_FADE_DROP = -16.6, 4.2
# The stock nose line gives way to that lower face between these heights.
# Quickly above the lamps, slowly along the flank so it stays one clean panel.
SHOULDER_Z, SHOULDER_DROP, FLANK_SHOULDER_DROP = -9.0, 4.0, 9.5

# Triangulated from two photos of cars wearing it, and scaled from the bare part head-on.
LAMP_X, LAMP_Y, LAMP_Z = 22.0, 146.7, -15.3
LAMP_RADIUS = 3.35
LAMP_GAP = .14
LAMP_SPLAY = math.radians(12)
LAMP_DEPTH = 1.6
# The skin follows the lamp's rim this closely out to the first radius, then lets go.
SEAT_FLAT_RADIUS, SEAT_FADE_RADIUS, SEAT_SHARE = 3.5, 5.8, .6
LENS_SEGMENTS, LENS_FLUTE_PITCH, LENS_FLUTE_TILT = 64, .5, .22
LENS_DOME, BOWL_TILT = .4, 1.6
BULB_CAP_RADIUS = .5


def smoothed(plan, reach):
    """The plan curve with continuous slope; its straight samples would show in reflections."""
    step = .5
    knots = np.arange(-reach - 4 * step, reach + 4 * step, step)
    table = np.hstack(plan(knots))

    def curve(s):
        s = np.asarray(s, dtype=float)
        place = np.clip((s - knots[0]) / step, 1, len(knots) - 2.001)
        index = place.astype(int)
        t = (place - index)[..., None]
        a, b, c, d = (table[index + k] for k in (-1, 0, 1, 2))
        # Uniform cubic B-spline: the bend stays continuous too.
        value = ((1 - t) ** 3 * a + (3 * t ** 3 - 6 * t ** 2 + 4) * b + (-3 * t ** 3 + 3 * t ** 2 + 3 * t + 1) * c + t ** 3 * d) / 6
        normal = value[..., 2:]
        return value[..., :2], normal / np.linalg.norm(normal, axis=-1, keepdims=True)
    return curve


def smootherstep(value):
    value = np.clip(value, 0, 1)
    return value ** 3 * (value * (6 * value - 15) + 10)


def dish_recess(across, z):
    """Depth of the dish around the mouth, 0 at its rim."""
    distance = (np.abs(across / DISH_HALF_WIDTH) ** 3 + np.abs((z - DISH_CENTER_Z) / DISH_HALF_HEIGHT) ** 3) ** (1 / 3)
    return DISH_DEPTH * smoothstep((1 - distance) / .34)


def lamp_plane_y(across):
    return LAMP_Y - (across - LAMP_X) * math.tan(LAMP_SPLAY)


def lower_face(s, z, across, point, normal):
    """How far the face below the shoulder stands outside the stock nose line.

    Square corners come from following the lamps' own plane, held between the plain
    setback on one side and a limit that shrinks towards the flank on the other.
    """
    station = np.abs(s)
    plain = NOSE_SETBACK + (FLANK_SETBACK - NOSE_SETBACK) * smootherstep((station - 20) / (FLANK_START - 20))
    plain += (ARCH_SETBACK - FLANK_SETBACK) * smootherstep((station - ARCH_START) / 5)
    slope = math.tan(LAMP_SPLAY)
    to_plane = (lamp_plane_y(across) - point[:, 1]) / (normal[:, 1] + slope * np.abs(normal[:, 0])) - plain
    # Only the outer face turns towards that plane; carried to the middle it would crease.
    to_plane = to_plane * smoothstep((across - 14) / 4)
    limit = (CORNER_REACH - plain) * (1 - smootherstep((station - CORNER_END) / (FLANK_START - CORNER_END)))
    corner = SETBACK_BLEND * np.logaddexp(0, to_plane / SETBACK_BLEND)
    corner = limit - SETBACK_BLEND * np.logaddexp(0, (limit - corner) / SETBACK_BLEND)
    return plain + corner * (1 - smootherstep((CORNER_FADE_Z - z) / CORNER_FADE_DROP))


def bumper_surface(plan):
    def surface(s, z):
        point, normal = plan(s)
        across = np.abs(point[:, 0])
        drop = SHOULDER_DROP + (FLANK_SHOULDER_DROP - SHOULDER_DROP) * smootherstep((np.abs(s) - CORNER_END) / (FLANK_START - CORNER_END))
        shoulder = smootherstep((SHOULDER_Z - z) / drop)
        blade = .55 * np.exp(-((z - BLADE_Z) / .5) ** 2) * smoothstep((MOUTH_HALF_WIDTH + 1 - across) / 3)
        roll_under = -.7 * smoothstep((-z - 18.4) / 2.2) ** 2
        projection = shoulder * lower_face(s, z, across, point, normal) + blade + roll_under - dish_recess(across, z)
        flat = point + normal * projection[:, None]
        radius = np.hypot(np.abs(flat[:, 0]) - LAMP_X, z - LAMP_Z)
        seat = SEAT_SHARE * (1 - smootherstep((radius - SEAT_FLAT_RADIUS) / (SEAT_FADE_RADIUS - SEAT_FLAT_RADIUS)))
        y = flat[:, 1] + seat * (lamp_plane_y(np.abs(flat[:, 0])) - flat[:, 1])
        return np.stack([-flat[:, 0], y, z], axis=1)
    return surface


def bumper_outline(plan):
    arch_z, arch_y = zip(*FRONT_ARCH)
    ends = [(station_at(plan, 1, np.interp(z, arch_z, arch_y)), z) for z in np.linspace(END_BOTTOM_Z, FRONT_TOP_Z, 30)]
    end = ends[0][0]
    bottom = [(s, BOTTOM_Z + (END_BOTTOM_Z - BOTTOM_Z) * smoothstep((abs(s) - 20) / (end - 20)))
              for s in np.linspace(-end + 1, end - 1, 60)]
    return rounded_loop([*bottom, *ends, *[(-s, z) for s, z in reversed(ends)]], .2)


def lamp_opening(surface, side):
    """The lamp hole as a true circle in front view, mapped back to the sheet."""
    radius = LAMP_RADIUS + LAMP_GAP
    angles = np.linspace(0, 2 * math.pi, 72, endpoint=False)
    stations = np.arange(12, 36, .1)
    points = []
    for x, z in zip(LAMP_X + radius * np.cos(angles), LAMP_Z + radius * np.sin(angles)):
        reach = np.abs(surface(stations, np.full(len(stations), z))[:, 0])
        points.append((side * np.interp(x, reach, stations), z))
    return np.array(points[::side])


def lathe(name, collection, center, splay, profile, material, reflector=False):
    """A round part facing +Y from (radius, forward) points, turned outwards by `splay`."""
    profile = np.array(profile, dtype=float)
    slope = np.gradient(profile, axis=0)
    angles = np.linspace(0, 2 * math.pi, LENS_SEGMENTS, endpoint=False)
    radius, forward = profile.T
    x, z = np.outer(radius, np.cos(angles)), np.outer(radius, np.sin(angles))
    y = np.repeat(forward[:, None], LENS_SEGMENTS, axis=1)
    out, ahead = -slope[:, 1], slope[:, 0]
    normals = np.stack([np.outer(out, np.cos(angles)), np.repeat(ahead[:, None], LENS_SEGMENTS, axis=1), np.outer(out, np.sin(angles))], axis=-1)
    if reflector:
        # Shade the lens like the bowl behind it, with moulded vertical ribs.
        normals[..., 0::2] *= -BOWL_TILT
        normals[..., 0] += LENS_FLUTE_TILT * np.abs(ahead)[:, None] * np.sin(2 * math.pi * x / LENS_FLUTE_PITCH)
    turn = np.array([[math.cos(splay), math.sin(splay), 0], [-math.sin(splay), math.cos(splay), 0], [0, 0, 1]])
    positions = np.stack([x, y, z], axis=-1).reshape(-1, 3) @ turn.T + center
    normals = normals.reshape(-1, 3) @ turn.T
    normals /= np.linalg.norm(normals, axis=1, keepdims=True)
    count = LENS_SEGMENTS
    faces = [(i * count + j, (i + 1) * count + j, (i + 1) * count + (j + 1) % count, i * count + (j + 1) % count)
             for i in range(len(profile) - 1) for j in range(count)]
    add_mesh(name, collection, positions, normals, [face[::-1] for face in faces], material)


def lamps(collection, materials):
    # Brighter than the stock running lens: a clear lens over a full-face reflector.
    glass = bpy.data.materials.get('Miata_Lens_Driving') or bpy.data.materials.new('Miata_Lens_Driving')
    glass.use_nodes = True
    shader = glass.node_tree.nodes['Principled BSDF']
    shader.inputs['Base Color'].default_value = (.93, .95, .97, 1)
    shader.inputs['Metallic'].default_value = .15
    shader.inputs['Roughness'].default_value = .16
    outer, inner = LAMP_RADIUS, LAMP_RADIUS - .28
    # From the lens edge over the bezel's rounded face and back along its barrel.
    bezel = [(inner, -.12), (inner + .02, .1), (inner + .08, .2), (inner + .15, .23), (outer - .06, .19), (outer - .01, .1), (outer, -.05), (outer, -LAMP_DEPTH)]
    lens = [(r, LENS_DOME * (1 - (r / inner) ** 2)) for r in np.linspace(.02, inner, 13)]
    cap = [(BULB_CAP_RADIUS * math.sin(a), LENS_DOME + .14 * math.cos(a)) for a in np.linspace(.03, math.pi / 2, 5)]
    for side, name in ((1, 'L'), (-1, 'R')):
        center = np.array([side * LAMP_X, LAMP_Y, LAMP_Z])
        lathe(f'{collection.name}_LampBezel{name}', collection, center, side * LAMP_SPLAY, bezel, materials['chrome'])
        lathe(f'{collection.name}_LampLens{name}', collection, center, side * LAMP_SPLAY, lens, glass, True)
        lathe(f'{collection.name}_LampCap{name}', collection, center, side * LAMP_SPLAY, cap, materials['chrome'])


def front_bumper(collection, materials):
    clone_stock('bumper-front', collection, FRONT_TOP_Z)
    # The apron is smooth where the stock side markers sit.
    for obj in [obj for obj in collection.objects if 'Lamp_Amber' in obj.name]:
        collection.objects.unlink(obj)
    plan = bumper_plan('bumper-front', -9.5, 1, 132.5)
    plan = smoothed(plan, station_at(plan, 1, 131.0) + 1)
    surface = bumper_surface(plan)
    mouth = trapezoid((0, MOUTH_Z), MOUTH_HALF_WIDTH, MOUTH_HALF_WIDTH - 1.3, MOUTH_HALF_HEIGHT, 1.35)
    slot = trapezoid((0, SLOT_Z), SLOT_HALF_WIDTH, SLOT_HALF_WIDTH - .5, SLOT_HALF_HEIGHT, .16)
    holes = [mouth, slot, lamp_opening(surface, 1), lamp_opening(surface, -1)]
    panel(collection.name + '_Bumper', collection, surface, bumper_outline(plan), holes, materials['paint'], 1.6, MOUTH_RETURN, SPACING)

    def behind(s, z):
        point, normal = plan(s)
        flat = point - normal * (DISH_DEPTH - NOSE_SETBACK)
        return np.stack([-flat[:, 0], flat[:, 1], z], axis=1)
    # One dark sheet hides the engine bay behind both the mouth and the slot.
    shade = trapezoid((0, (MOUTH_Z + SLOT_Z) / 2), MOUTH_HALF_WIDTH + 3.5, MOUTH_HALF_WIDTH + 3.5, 4.3, .5)
    backing(collection.name + '_Mouth', collection, behind, shade, OPENING_DEPTH, materials)
    lamps(collection, materials)


build_kit({('DcuatroFront', 'bumper-front'): front_bumper}, 'dcuatro', "D'Cuatro Inspired", 'scripts/build-dcuatro.py')
