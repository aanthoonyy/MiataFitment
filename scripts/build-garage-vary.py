"""Create a Garage Vary Type-N inspired kit on the NA stock mounting surfaces.

blender -b --python scripts/build-garage-vary.py -- build/garage-vary

Shapes and proportions are read from the manufacturer's front and rear three-quarter
photos of the NA6CE/NA8C kit (front 4005, side steps 4087, rear 4088).
"""
import math
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from kit_panels import (  # noqa: E402
    FRONT_ARCH, FRONT_TOP_Z, REAR_ARCH, REAR_TOP_Z, add_mesh, backing, build_kit, bumper_plan,
    clone_stock, panel, rounded_loop, smoothstep, station_at, surface_frame,
    trapezoid, valance_outline,
)
from skirt_panels import BODY_LINE, DOOR_SILL, SEAT, add_skirts, line, scooped, section, upper_of  # noqa: E402

# The sculpted front needs closer rows than the plain valances.
FRONT_SPACING = (.6, .22)
FRONT_BOTTOM_Z = -21.4
BROW_Z = -11.3
MOUTH_DEPTH = 3.2

# Measured from the rear photo, by fitting its camera to both tail lights, the brake light and the arch.
REAR_EDGE_Z = -12.35
POD_BOTTOM_Z = -19.5
POD_INNER_TOP_X, POD_INNER_BOTTOM_X = 18.5, 22.3
# The pods stop short of the wheel, leaving the step seen in the side view.
POD_FRONT_Y = 7.0
POD_DEPTH = 2.2
# The pods hang well inside the bumper and lean further in as they drop, as offsets from the
# stock plan curve at their top and bottom. Beside the wheel they lean only this share as much.
POD_TOP_OFFSET, POD_BOTTOM_OFFSET, POD_LEAN_AT_SIDE = -1.35, -3.7, .45
# The dark underside runs forward from the bumper's return to the stock floor, as
# (distance ahead of the bumper face, z), so no edge hangs in view.
UNDERSIDE_PROFILE = [(1.5, -12.0), (4, -12.6), (9, -14.4), (16, -17.0), (24, -19.2), (31, -20.2)]
UNDERSIDE_HALF_WIDTH = 23.0
# Exhaust seen through the cutaway in the rear photo: an oval muffler and one tip.
MUFFLER_CENTER, MUFFLER_LENGTH, MUFFLER_RADIUS = (9.0, 3.5, -16.4), 17.0, 2.9
MUFFLER_SQUASH = .72
TIP_CENTER, TIP_LENGTH, TIP_RADIUS = (15.2, -.2, -16.4), 7.0, 1.35

# Side step: a tall panel behind the door, and a sill with a narrow ledge under the door
# and a lip that deepens forwards. X values are distances from the centreline.
STEP_BOTTOM_Z = -21.05
# The rear panel tucks in with the body down to its waist, then kicks out to the ground.
REAR_WAIST_Z, REAR_WAIST_REACH, REAR_PANEL_X = -15.8, .75, 32.95
LEDGE_REACH, LEDGE_DROP = .85, .65
LIP_REACH, LIP_REAR_Z, LIP_FRONT_Z = .75, -20.1, -19.2
# How steeply the rear panel climbs away from the door. There is no front panel.
PANEL_RISES = (.13, 0)
# The sill draws in over its last inches, so its end by the front wheel is not a blunt block.
TAPER_LENGTH, TAPER = 3.0, .45


def window(value, start, end, softness):
    """1 between start and end, easing to 0 over `softness` outside."""
    return smoothstep((value - start) / softness + 1) * smoothstep((end - value) / softness + 1)


def lifted(plan, projection, forward):
    """A bumper surface: the stock plan curve pushed out by projection(across, facing, z)."""
    def surface(s, z):
        point, normal = plan(s)
        facing = smoothstep(np.abs(normal[:, 1]) * 1.3)
        flat = point + normal * projection(np.abs(point[:, 0]), facing, z)[:, None]
        return np.stack([flat[:, 0] * -forward, flat[:, 1], z], axis=1)
    return surface


def front_base(across, facing, z):
    """Brow, face and flared lip, without the duct pockets."""
    brow = .25 * smoothstep((FRONT_TOP_Z - z) / 1.6) - .5 * smoothstep((BROW_Z - z) / .9)
    # The lip's crease starts high at the wheel arch and sweeps down across the nose.
    crease_z = -16.9 - 1.5 * smoothstep((31 - across) / 17)
    lip = 1.3 * smoothstep((crease_z - z) / 1.5) + .4 * smoothstep((crease_z - 1 - z) / 2.8)
    return brow + lip * (.55 + .45 * facing)


def front_projection(across, facing, z):
    # The face slants in from the mouth to each duct's inner edge. It returns to full
    # height inside the duct opening, so the outer edge is cut straight into the face.
    slant = 1.5 * smoothstep((across - 15.9) / 3.8) * (1 - smoothstep((across - 20) / 4.2))
    return front_base(across, facing, z) - slant * window(z, -16.7, -12.6, .8)


def front_bumper(collection, materials):
    clone_stock('bumper-front', collection, FRONT_TOP_Z)
    for obj in [obj for obj in collection.objects if 'Lamp_Amber' in obj.name]:
        collection.objects.unlink(obj)
    plan = bumper_plan('bumper-front', -9.5, 1, 132.5)
    surface = lifted(plan, front_projection, 1)
    duct = station_at(plan, 0, 22.7)
    openings = {
        'Mouth': trapezoid((0, -14.4), 14.9, 14.3, 3.9, 1.8),
        'DuctL': trapezoid((duct, -14.65), 3.9, 3.5, 1.95, .5),
        'DuctR': trapezoid((-duct, -14.65), 3.9, 3.5, 1.95, .5),
    }
    outline = valance_outline(plan, FRONT_TOP_Z, FRONT_BOTTOM_Z, FRONT_ARCH, [])
    panel(collection.name + '_Bumper', collection, surface, outline, list(openings.values()),
          materials['paint'], 1.4, MOUTH_DEPTH, FRONT_SPACING)
    smooth_face = lifted(plan, lambda across, facing, z: 0 * z - .2, 1)
    for name, opening in openings.items():
        backing(f'{collection.name}_{name}', collection, smooth_face, opening * (1.03, 1), MOUTH_DEPTH, materials)


def rear_projection(across, facing, z):
    return .12 * smoothstep((REAR_TOP_Z - z) / 1.5) - .75 * smoothstep((-z - 9.6) / 3.2)


def pod_projection(across, facing, z):
    lean = np.clip((REAR_EDGE_Z - z) / (REAR_EDGE_Z - POD_BOTTOM_Z), 0, 1.1) ** .8
    return POD_TOP_OFFSET + (POD_BOTTOM_OFFSET - POD_TOP_OFFSET) * lean * (POD_LEAN_AT_SIDE + (1 - POD_LEAN_AT_SIDE) * facing)


def pod_outline(plan):
    top_z = REAR_EDGE_Z + 1.2
    inner_top, inner_bottom = (station_at(plan, 0, x) for x in (POD_INNER_TOP_X, POD_INNER_BOTTOM_X))
    front = station_at(plan, 1, POD_FRONT_Y)
    sweep = [
        (inner_top + (inner_bottom - inner_top) * math.sin(angle), REAR_EDGE_Z - (REAR_EDGE_Z - POD_BOTTOM_Z) * (1 - math.cos(angle)))
        for angle in np.linspace(0, math.pi / 2, 24)
    ]
    return rounded_loop([(inner_top, top_z), *sweep, (front + .3, POD_BOTTOM_Z), (front, top_z)], .12)


def underside(collection, plan, material):
    ahead, heights = np.array(UNDERSIDE_PROFILE).T
    steps = np.linspace(ahead[0], ahead[-1], 24)

    def surface(x, distance):
        z = np.interp(distance, ahead, heights)
        center_y = plan(0.0)[0][1]
        # Follow the bumper's curve at its return, then straighten out under the car.
        curve = np.interp(np.abs(x), *plan(np.linspace(0, 30, 61))[0].T) - center_y
        fade = 1 - smoothstep((distance - ahead[0]) / 14)
        return np.stack([x, center_y + curve * fade + distance, z], axis=1)

    across = np.linspace(-UNDERSIDE_HALF_WIDTH, UNDERSIDE_HALF_WIDTH, 25)
    grid = np.stack(np.meshgrid(across, steps, indexing='ij'), axis=-1).reshape(-1, 2)
    rows, columns = len(across), len(steps)
    faces = [(i * columns + j, i * columns + j + 1, (i + 1) * columns + j + 1, (i + 1) * columns + j)
             for i in range(rows - 1) for j in range(columns - 1)]
    positions, normals, _, _ = surface_frame(surface, grid)
    add_mesh(collection.name + '_Underside', collection, positions, -normals, faces, material)


def turned(name, collection, center, axis, profile, squash, material):
    """A round part turned about X or Y from (along, radius) points, flattened in Z."""
    profile = np.array(profile, dtype=float)
    slope = np.gradient(profile, axis=0)
    angles = np.linspace(0, 2 * math.pi, 40, endpoint=False)
    along, radius = profile.T
    ring = np.stack([np.cos(angles), np.sin(angles)], axis=1)
    side = np.outer(radius, ring[:, 0])
    up = np.outer(radius, ring[:, 1]) * squash
    length = np.repeat(along[:, None], len(angles), axis=1)
    side_normal = np.outer(slope[:, 0], ring[:, 0])
    up_normal = np.outer(slope[:, 0], ring[:, 1]) / squash
    length_normal = np.repeat(-slope[:, 1][:, None], len(angles), axis=1)
    order = (length, side, up) if axis == 'x' else (side, length, up)
    normal_order = (length_normal, side_normal, up_normal) if axis == 'x' else (side_normal, length_normal, up_normal)
    positions = np.stack(order, axis=-1).reshape(-1, 3) + center
    normals = np.stack(normal_order, axis=-1).reshape(-1, 3)
    normals /= np.maximum(np.linalg.norm(normals, axis=1, keepdims=True), 1e-9)
    count = len(angles)
    faces = [(i * count + j, i * count + (j + 1) % count, (i + 1) * count + (j + 1) % count, (i + 1) * count + j)
             for i in range(len(along) - 1) for j in range(count)]
    if axis == 'y':
        faces = [face[::-1] for face in faces]
    add_mesh(name, collection, positions, normals, faces, material)


def exhaust(collection, materials):
    half, radius = MUFFLER_LENGTH / 2, MUFFLER_RADIUS
    shell = [(-half, .05), (-half, radius - .5), (-half + .15, radius - .15), (-half + .5, radius), (-half + 1, radius),
             (half - 1, radius), (half - .5, radius), (half - .15, radius - .15), (half, radius - .5), (half, .05)]
    turned(collection.name + '_Muffler', collection, MUFFLER_CENTER, 'x', shell, MUFFLER_SQUASH, materials['mesh'])
    half, radius = TIP_LENGTH / 2, TIP_RADIUS
    # Outside wall, rolled lip, then the inside wall running back in.
    pipe = [(half, radius), (-half + .6, radius), (-half + .1, radius), (-half, radius - .08), (-half + .1, radius - .16), (-half + .6, radius - .16), (half - .5, radius - .16)]
    turned(collection.name + '_Tip', collection, TIP_CENTER, 'y', pipe[::-1], 1, materials['chrome'])
    turned(collection.name + '_TipShade', collection, TIP_CENTER, 'y', [(-half + 2.2, .05), (-half + 2.2, radius - .1)], 1, materials['backing'])


def rear_bumper(collection, materials):
    clone_stock('bumper-rear', collection, REAR_TOP_Z)
    plan = bumper_plan('bumper-rear', -7.5, -1, 13.0)
    upper = lifted(plan, rear_projection, -1)
    panel(collection.name + '_Bumper', collection, upper,
          valance_outline(plan, REAR_TOP_Z, REAR_EDGE_Z, REAR_ARCH, []), [], materials['paint'], 3.0)
    pod = pod_outline(plan)
    mirrored = (pod * (-1, 1))[::-1]
    for side, outline in (('R', pod), ('L', mirrored)):
        panel(f'{collection.name}_Pod{side}', collection, lifted(plan, pod_projection, -1), outline, [], materials['paint'], POD_DEPTH)
    underside(collection, plan, materials['backing'])
    exhaust(collection, materials)


def step_bottom(y):
    return STEP_BOTTOM_Z + 0 * np.asarray(y, dtype=float)


def step_shape(y, z, body, arches):
    bottom, sill = step_bottom(y), line(DOOR_SILL, y)
    sill_x = body(y, sill) + SEAT
    ledge_z, face_x = sill - LEDGE_DROP, sill_x + LEDGE_REACH - .1
    lip_x = face_x + LIP_REACH * smoothstep((y - 47) / 22)
    lip_z = LIP_REAR_Z + (LIP_FRONT_Z - LIP_REAR_Z) * np.clip((y - 50) / 54, 0, 1)
    sill_step = section(z, [
        (sill, sill_x), (ledge_z, sill_x + LEDGE_REACH), (lip_z, face_x), (lip_z - .4, lip_x), (bottom, lip_x - .05),
    ], (.18, .15, .18))
    top = line(BODY_LINE, y)
    panel_x = section(z, [(top, body(y, top) + SEAT), (REAR_WAIST_Z + 0 * y, body(y, REAR_WAIST_Z) + REAR_WAIST_REACH), (bottom, REAR_PANEL_X)], (1.8,))
    panel_x = upper_of(panel_x, body(y, z) + SEAT, .2)
    # Ahead of the door there is no panel for the sill to be let into.
    panel_x = panel_x + 5 * smoothstep((y - 56) / 10)
    skin = scooped(y, z, body, panel_x, sill_step, PANEL_RISES)
    drawn_in = TAPER * smoothstep((y - arches[1](z)) / TAPER_LENGTH + 1)
    return skin - np.maximum(skin - body(y, z) - SEAT, 0) * drawn_in


def skirts(collection, materials):
    clone_stock('skirts', collection)
    add_skirts(collection, materials, step_shape, step_bottom, has_front_panel=False)


KIT = {
    ('GarageVaryFront', 'bumper-front'): front_bumper,
    ('GarageVaryRear', 'bumper-rear'): rear_bumper,
    ('GarageVarySkirts', 'skirts'): skirts,
}
build_kit(KIT, 'garage-vary-n', 'Garage Vary Type-N Inspired', 'scripts/build-garage-vary.py')
