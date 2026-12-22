"""Create a US Racing Sports inspired kit on the NA stock mounting surfaces.

blender -b --python-exit-code 1 --python scripts/build-us-racing-sports.py -- build/us-racing-sports

US Racing Sports (アスレーシングスポーツ, Shimotsuke, Japan) sells these for the NA6/NA8
roadster. Shapes are read from its catalogue photos of one car wearing the whole set and from
owners' photos: Front Bumper Type 4, rear bumper, side steps and one-piece ducktail trunk.
"""
import math
import sys
from pathlib import Path

import numpy as np
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from kit_panels import (  # noqa: E402
    FRONT_ARCH, FRONT_TOP_Z, REAR_ARCH, REAR_TOP_Z, Edge, add_mesh, arch_edges, backing, build_kit, bumper_plan,
    clone_stock, gaussian_smooth, panel, reference, resample, rocker_surface, rounded_loop, smoothstep, station_at,
    surface_frame, valance_outline,
)

# Returns run mostly across the car at the wheel arches, which keeps them off the tyres.

# Heights, stations and offsets are measured from two owners' photos, by fitting each camera to the
# headlights and bumper line. Stations run along the bumper from the centre.
FRONT_BOTTOM_Z, FRONT_END_BOTTOM_Z = -19.75, -19.45
FRONT_RETURN = 1.5
FRONT_EDGE = Edge(radius=.14, clearance=.12)
FRONT_SPACING = (.38, .19)
# The face as (z, offset from the stock plan curve): it falls back under the nose like the stock bumper.
FRONT_FACE = [(-7, .06), (-10, .06), (-11, -.14), (-12, -.5), (-13, -.95), (-14, -1.4), (-15, -1.8), (-16, -2.1), (-17, -2.25), (-22, -2.3)]
# Beside the wheel only this share of that tuck is left.
FACE_TUCK_AT_ARCH = .4
# A crisp crease, as (station, z), from which the thin lip ramps out to its edge.
LIP_CREASE = [(0, -17.95), (13, -17.9), (17.5, -17.3), (21, -16.8), (27, -16.6), (34, -16.1), (41, -15.8)]
LIP_EDGE_Z = -18.8
LIP_REACH, LIP_REACH_AT_ARCH = 1.95, .8
MOUTH = [(-16.3, -11.35), (0, -11.05), (16.3, -11.35), (16.0, -13.3), (14.7, -15.2), (11.7, -16.7), (6.9, -17.35), (0, -17.5), (-6.9, -17.35), (-11.7, -16.7), (-14.7, -15.2), (-16.0, -13.3)]
MOUTH_BACKING_OFFSET = -5.8
# A painted floor climbs back from the mouth's lower edge to the radiator opening.
FLOOR_BACK_OFFSET, FLOOR_RISE, FLOOR_TOP_Z, FLOOR_TAPER = -5.1, 1.7, -11.65, .05
# Each round duct lies in a flat plate let into the corner, turned this far from straight ahead.
DUCT_S, DUCT_Z, DUCT_RADIUS, DUCT_TURN_DEG = 24.2, -13.75, 2.2, 24
DUCT_DEPTH, DUCT_PLATE_OFFSET = 1.4, -2.85
# A shallow hollow trails off from the duct towards the wheel.
TRAIL_DEPTH = .45
DUCT_BACKING_DEPTH = .75

REAR_SPACING = (.55, .2)
REAR_EDGE = Edge(radius=.14, level=(1, .3, 0), clearance=.12)
# Heights and offsets are measured from the catalogue's rear photo, by fitting its camera to both
# tail lights and the bumper line. The faces are (z, offset from the stock plan curve).
REAR_BOTTOM_Z, REAR_END_BOTTOM_Z = -16.75, -17.35
REAR_RETURN = 2.4
# Between the wheels the skin turns in under a ridge to hold the slot, then runs out to a thin lip.
REAR_MIDDLE_FACE = [(-5, .05), (-9.5, .05), (-10.5, -.12), (-11.5, -.95), (-12.7, -1.85), (-13.7, -1.95), (-14.5, -1.5), (-15.3, -1.1), (-15.9, -1.1), (-17, -1.5), (-19, -1.9)]
# The corners roll under with the stock bumper and carry only the lip's edge.
REAR_CORNER_FACE = [(-5, .05), (-9, .05), (-11, -.3), (-13, -1.0), (-14.2, -1.6), (-15, -1.75), (-15.9, -1.35), (-16.6, -1.25), (-17.6, -1.5), (-19, -1.9)]
NOTCH_OFFSET, NOTCH_DEPTH = -1.7, .9
SLOT_HALF_WIDTH, SLOT_Z, SLOT_HALF_HEIGHT, SLOT_DEPTH = 18.3, -12.75, .85, 1.6
# The lip stops short on the right to let the tailpipe through.
EXHAUST_X, EXHAUST_HALF_WIDTH, EXHAUST_TOP_Z = 22.0, 2.4, -14.4

# The step's upper edge: along the door's lower cut, dipping under the front fender, and
# sweeping up behind the door to a broad flat top just below the body crease. As (y, z).
STEP_SWEEP = [(38.6, -7.95), (42.0, -7.95), (42.8, -8.3), (43.8, -9.7), (45.1, -11.5), (46.8, -13.3), (48.8, -14.8), (51.0, -15.75)]
STEP_SILL_Z, STEP_FENDER_Z, STEP_BOTTOM_Z = -15.98, -16.35, -21.3
# How far down the sill face (0 to 1) each sheet row lies. Rows crowd around the fold and the
# lip's upper corner, so their shading turns within a fraction of an inch.
STEP_ROWS = [0, 1.9, 3.9, 4.8, 6.6, 7.4, 8.2]
STEP_SHARES = [0, .56, .71, .82, .93, 1, 1.07]
# Below this height the step's wall stops following the rocker inwards.
WALL_Z = -16.6
STEP_STANDOFF = .36
# Sections measured along the car, rear to front: below the fold a shelf juts out to LIP_X, never
# past the body crease above, and ends in a thin upright lip. The fold eases slightly forwards.
STEP_STATIONS = [39, 44, 52, 72, 90, 100, 104.5]
STEP_LIP_X = [33.75, 33.65, 33.5, 33.4, 33.5, 33.65, 33.7]
STEP_FOLD_SOFTNESS = [.05, .05, .06, .08, .1, .12, .12]
STEP_SHELF_START, STEP_SHELF_END, STEP_LIP_SOFTNESS = .65, .88, .035
# The wall turns out over the last couple of inches before the front wheel.
STEP_FLARE_Y, STEP_FLARE = 102, .25
STEP_CORNER_RADIUS = 1.3
STEP_EDGE = Edge(radius=.12, level=(1, 0, 0), clearance=.12)
STEP_RETURN = 4.2
STEP_SPACING = (.7, .18)
# How far the rolled ends pass the arch line, covering the stock panel's own edge.
STEP_ARCH_LAP = .08

DUCKTAIL_HALF_WIDTH = 20.7
DUCKTAIL_BOTTOM_Z = 3.6
DUCKTAIL_REACH = 9.5
DUCKTAIL_RISE, DUCKTAIL_OVERHANG = 1.55, 1.5


def lifted(plan, projection, forward):
    """A bumper surface: the stock plan curve pushed out by projection(across, facing, z)."""
    def surface(s, z):
        point, normal = plan(s)
        facing = smoothstep(np.abs(normal[:, 1]) * 1.3)
        flat = point + normal * projection(np.abs(point[:, 0]), facing, z)[:, None]
        return np.stack([flat[:, 0] * -forward, flat[:, 1], z], axis=1)
    return surface


def front_curve(knots, softness):
    """A smooth offset(z) through (z, offset) knots; a smaller softness keeps a crisper line."""
    heights, offsets = np.array(sorted(knots)).T
    grid = np.arange(heights[0] - 2, heights[-1] + 2, .05)
    smooth = gaussian_smooth(np.interp(grid, heights, offsets), softness / .05, False)
    return lambda z: np.interp(z, grid, smooth)


def front_surface(plan, offset):
    """The stock front's plan curve moved outwards by offset(distance along the bumper, z)."""
    def surface(s, z):
        point, normal = plan(s)
        flat = point + normal * offset(np.abs(s), z)[:, None]
        return np.stack([-flat[:, 0], flat[:, 1], z], axis=1)
    return surface


def duct_plate(plan):
    """The plate around a duct, as its offset(s) and its own flat coordinate across(s)."""
    along = np.arange(0, 40, .1)
    points, normals = plan(along)
    center, normal = plan(DUCT_S)
    center = center + normal * DUCT_PLATE_OFFSET
    turn = math.radians(DUCT_TURN_DEG)
    ahead, sideways = np.array([math.sin(turn), math.cos(turn)]), np.array([math.cos(turn), -math.sin(turn)])
    offsets = (center - points) @ ahead / np.maximum(normals @ ahead, .2)
    across = (points + normals * offsets[:, None] - center) @ sideways
    return (lambda s: np.interp(s, along, offsets)), along, across


def duct_opening(plan):
    _, along, across = duct_plate(plan)
    angles = np.linspace(0, 2 * math.pi, 48, endpoint=False)
    return np.column_stack([np.interp(np.cos(angles) * DUCT_RADIUS, across, along), DUCT_Z + np.sin(angles) * DUCT_RADIUS])


def front_offset(plan):
    plate, plate_along, plate_across = duct_plate(plan)
    face = front_curve(FRONT_FACE, .35)
    stations, creases = np.array(LIP_CREASE).T
    along = np.arange(0, 45, .1)
    crease_line = gaussian_smooth(np.interp(along, stations, creases), 12, False)

    def offset(s, z):
        beside_wheel = smoothstep((s - 27) / 13)
        tuck = face(z) * (1 - (1 - FACE_TUCK_AT_ARCH) * beside_wheel)
        crease_z = np.interp(s, along, crease_line)
        ramp = (crease_z - z) / (crease_z - LIP_EDGE_Z)
        # Straight from a tight crease to the edge, where it turns under.
        softness = .07
        ramp = softness * (np.logaddexp(0, ramp / softness) - np.logaddexp(0, (ramp - 1) / softness))
        lip = (LIP_REACH + (LIP_REACH_AT_ARCH - LIP_REACH) * beside_wheel) * ramp
        beside = s - DUCT_S
        trail = TRAIL_DEPTH * smoothstep(beside / 2.5) * smoothstep((11 - beside) / 8) * smoothstep(1.2 - np.abs(z - DUCT_Z + .7) / 2.6)
        skin = tuck + lip - trail
        # Sink to the duct's plate, leaving a crisp brow wherever the plate lies deeper than the skin.
        from_duct = np.hypot(np.interp(s, plate_along, plate_across), z - DUCT_Z)
        return skin - smoothstep((DUCT_RADIUS + 1.6 - from_duct) / 1.45) * np.maximum(skin - plate(s), 0)
    return offset


def front_bumper(collection, materials):
    clone_stock('bumper-front', collection, FRONT_TOP_Z)
    # The Type 4 has no side markers.
    for obj in [obj for obj in collection.objects if 'Lamp_Amber' in obj.name]:
        collection.objects.unlink(obj)
    plan = bumper_plan('bumper-front', -9.5, 1, 132.5)
    surface = front_surface(plan, front_offset(plan))
    duct = duct_opening(plan)
    openings = {
        'Mouth': rounded_loop(MOUTH, .75),
        'DuctL': duct,
        'DuctR': (duct * (-1, 1))[::-1],
    }
    # The lower edge rises slightly from the nose to the wheels.
    reach = station_at(plan, 1, FRONT_ARCH[0][1])
    bottom = [(s, FRONT_BOTTOM_Z + (FRONT_END_BOTTOM_Z - FRONT_BOTTOM_Z) * smoothstep((abs(s) - 12) / 24))
              for s in np.linspace(1 - reach, reach - 1, 60)]
    outline = valance_outline(plan, FRONT_TOP_Z, FRONT_END_BOTTOM_Z, FRONT_ARCH, bottom)
    panel(collection.name + '_Bumper', collection, surface, outline, list(openings.values()),
          materials['paint'], FRONT_RETURN, DUCT_DEPTH, FRONT_SPACING, FRONT_EDGE)
    mouth_floor(collection, plan, materials['paint'])
    for name, opening in openings.items():
        if name == 'Mouth':
            behind = front_surface(plan, lambda s, z: 0 * z + MOUTH_BACKING_OFFSET)
            backing(f'{collection.name}_{name}', collection, behind, opening * (1.02, 1), 0, materials)
        else:
            backing(f'{collection.name}_{name}', collection, surface, opening, DUCT_BACKING_DEPTH, materials)


def mouth_floor(collection, plan, material):
    skin = front_offset(plan)
    mouth = rounded_loop(MOUTH, .75)
    # The rim from one side of the mouth, down around its lower edge and up the other side.
    middle = int(np.argmax(mouth[:, 1]))
    rim = np.roll(mouth, -middle, axis=0)
    rim = resample(rim[rim[:, 1] < FLOOR_TOP_Z], .3)
    rim = rim[np.argsort(rim[:, 0])] if rim[0, 0] > rim[-1, 0] else rim
    lowest = rim[:, 1].min()
    count = np.arange(len(rim))

    def surface(position, back):
        s, z = (np.interp(position, count, rim[:, i]) for i in (0, 1))
        start = skin(np.abs(s), z) - .1
        offset = start + (FLOOR_BACK_OFFSET - start) * back
        rise = FLOOR_RISE * smoothstep((FLOOR_TOP_Z - z) / (FLOOR_TOP_Z - lowest))
        s = s * (1 - FLOOR_TAPER * back)
        point, normal = plan(s)
        flat = point + normal * offset[:, None]
        return np.stack([-flat[:, 0], flat[:, 1], z + .03 + rise * back], axis=1)

    steps = np.linspace(0, 1, 9)
    sheet = np.stack(np.meshgrid(count.astype(float), steps, indexing='ij'), axis=-1).reshape(-1, 2)
    positions, normals, _, _ = surface_frame(surface, sheet)
    size = len(steps)
    faces = [(i * size + j, (i + 1) * size + j, (i + 1) * size + j + 1, i * size + j + 1)
             for i in range(len(count) - 1) for j in range(size - 1)]
    add_mesh(collection.name + '_MouthFloor', collection, positions, normals, faces, material)


def rear_projection():
    middle, corner = front_curve(REAR_MIDDLE_FACE, .25), front_curve(REAR_CORNER_FACE, .3)

    def projection(across, facing, z):
        share = smoothstep((across - 15) / 10)
        return middle(z) * (1 - share) + corner(z) * share
    return projection


def rear_lower_edge(plan, notch):
    """The lower edge from left to right, dropping slightly towards the wheels."""
    def edge(start, end):
        return [(s, REAR_BOTTOM_Z + (REAR_END_BOTTOM_Z - REAR_BOTTOM_Z) * smoothstep((abs(s) - 14) / 20)) for s in np.linspace(start, end, 40)]
    reach = station_at(plan, 1, REAR_ARCH[0][1]) - 1
    return [*edge(-reach, notch[0][0] - .4), *notch, *edge(notch[-1][0] + .4, reach)]


def exhaust_notch(plan):
    """An arch in the lower edge, listed from the centreline outwards."""
    exhaust, shoulder = station_at(plan, 0, EXHAUST_X), EXHAUST_TOP_Z - EXHAUST_HALF_WIDTH * .8
    arch = [(exhaust - EXHAUST_HALF_WIDTH * math.cos(a), shoulder + (EXHAUST_TOP_Z - shoulder) * math.sin(a)) for a in np.linspace(0, math.pi, 17)]
    return [(exhaust - EXHAUST_HALF_WIDTH, REAR_BOTTOM_Z), *arch, (exhaust + EXHAUST_HALF_WIDTH, REAR_BOTTOM_Z)]


def slot_outline():
    """A wide lens: nearly flat on top, bowed below, pointed at both ends."""
    t = np.linspace(-1, 1, 41)
    lower = list(zip(t * SLOT_HALF_WIDTH, SLOT_Z + SLOT_HALF_HEIGHT * (1 - 2 * (1 - t ** 4))))
    return rounded_loop([*lower, (SLOT_HALF_WIDTH - 1, SLOT_Z + SLOT_HALF_HEIGHT + .3), (-SLOT_HALF_WIDTH + 1, SLOT_Z + SLOT_HALF_HEIGHT + .3)], .2)


def rear_bumper(collection, materials):
    clone_stock('bumper-rear', collection, REAR_TOP_Z)
    plan = bumper_plan('bumper-rear', -7.5, -1, 13.0)
    surface = lifted(plan, rear_projection(), -1)
    slot, notch = slot_outline(), exhaust_notch(plan)
    outline = valance_outline(plan, REAR_TOP_Z, REAR_END_BOTTOM_Z, REAR_ARCH, rear_lower_edge(plan, notch))
    panel(collection.name + '_Bumper', collection, surface, outline, [slot],
          materials['paint'], REAR_RETURN, SLOT_DEPTH, REAR_SPACING, REAR_EDGE)
    backing(collection.name + '_Slot', collection, surface, slot, SLOT_DEPTH - .1, materials)
    plain_face = lifted(plan, lambda across, facing, z: 0 * z + NOTCH_OFFSET, -1)
    backing(collection.name + '_Notch', collection, plain_face, rounded_loop(notch, .2), NOTCH_DEPTH, materials)


def eased(stations, values, softness=3.0):
    """A smooth curve along the car through values measured at stations (y, rising)."""
    ys = np.arange(stations[0] - 15, stations[-1] + 15, .25)
    smooth = gaussian_smooth(np.interp(ys, stations, values), softness / .25, False)
    return lambda y: np.interp(y, ys, smooth)


def body_side(rocker, y, z):
    """The body side, carried on straight down where the rocker starts to tuck under."""
    drop = z - WALL_Z
    return rocker(y, WALL_Z + (drop + np.sqrt(drop * drop + .25)) / 2)


def flowing(points, softness):
    """Hand-measured (y, z) points as one smooth curve."""
    return gaussian_smooth(resample(np.array(points, dtype=float), .1), softness / .1, False)


def soft_ramp(value, start_softness, end_softness):
    """0 below 0, 1 above 1 and straight between, with both corners rounded."""
    bend = lambda a, softness: (a + np.sqrt(a * a + softness * softness)) / 2
    return bend(value, start_softness) - bend(value - 1, end_softness)


def step_sill(y):
    return STEP_SILL_Z + (STEP_FENDER_Z - STEP_SILL_Z) * smoothstep((y - 100) / 2.6)


def step_height(y, share):
    """Height of a point `share` of the way down the face; only the wall follows the sill line."""
    dip = (step_sill(y) - STEP_SILL_Z) * np.clip(1 - share / STEP_SHARES[1], 0, 1)
    return STEP_SILL_Z + (STEP_BOTTOM_Z - STEP_SILL_Z) * share + dip


def step_skin():
    """The outer face as (x, z) of (y, v): v is height above the sill line, or minus the row below."""
    rocker = rocker_surface()
    lip, fold = eased(STEP_STATIONS, STEP_LIP_X), eased(STEP_STATIONS, STEP_FOLD_SOFTNESS)

    def skin(y, v):
        share = np.interp(-v, STEP_ROWS, STEP_SHARES)
        z = np.where(v > 0, step_sill(y) + v, step_height(y, share))
        # An upright wall carries the body's line straight down to the fold.
        wall = body_side(rocker, y, z) + STEP_STANDOFF + STEP_FLARE * smoothstep((y - STEP_FLARE_Y) / 2.7)
        shelf = (share - STEP_SHELF_START) / (STEP_SHELF_END - STEP_SHELF_START)
        return wall + (lip(y) - wall) * soft_ramp(shelf, fold(y), STEP_LIP_SOFTNESS), z

    return skin


def step_outline():
    """The step's edge in (y, v), ending along both wheel arches."""
    rear, front = arch_edges()
    inset = STEP_EDGE.radius - STEP_ARCH_LAP

    def sheet(y, z):
        if z > step_sill(y):
            return (y, z - step_sill(y))
        shares = np.linspace(0, 1, 201)
        share = np.interp(-z, -step_height(y, shares), shares)
        return (y, -np.interp(share, STEP_SHARES, STEP_ROWS))

    front_y = front(-20) - inset
    turn = [(front_y - STEP_CORNER_RADIUS * (1 - math.sin(a)), STEP_BOTTOM_Z + STEP_CORNER_RADIUS * (1 - math.cos(a)))
            for a in np.linspace(0, math.pi / 2, 9)]
    front_end = [(front(z) - inset, z) for z in np.linspace(-19.8, STEP_FENDER_Z, 10)]
    along_sill = [(y, step_sill(y)) for y in np.linspace(front(STEP_FENDER_Z) - inset - .4, 53, 60)]
    rear_end = flowing([(rear(z) + inset, z) for z in np.linspace(STEP_SWEEP[0][1], STEP_BOTTOM_Z, 27)], 1)
    corners = [*turn, *front_end, *along_sill, *flowing(STEP_SWEEP, .5)[:5:-1], *rear_end]
    return rounded_loop([sheet(y, z) for y, z in corners], .1, .25)


def side_steps(collection, materials):
    clone_stock('skirts', collection)
    skin, outline = step_skin(), step_outline()

    def right(y, v):
        x, z = skin(y, v)
        return np.stack([x, y, z], axis=1)

    def left(y, v):
        return right(-y, v) * (-1, 1, 1)

    mirrored = (outline * (-1, 1))[::-1]
    for side, surface, loop in (('R', right, outline), ('L', left, mirrored)):
        panel(f'{collection.name}_Step{side}', collection, surface, loop, [], materials['paint'],
              STEP_RETURN, spacing=STEP_SPACING, edge=STEP_EDGE)


def fitted(terms, samples, values):
    """The least-squares blend of `terms` through noisy samples, skipping the panel seams."""
    known = np.isfinite(values)
    weights = np.linalg.lstsq(terms(*samples)[known], values[known], rcond=None)[0]
    return lambda *at: terms(*at) @ weights


def across_terms(x):
    return (np.asarray(x) / 20)[..., None] ** np.array([0, 2, 4])


def lid_terms(x, ahead):
    along = (np.asarray(ahead) / 10)[..., None] ** np.arange(4)
    return np.concatenate([across_terms(x) * along[..., i:i + 1] for i in range(4)], axis=-1)


def trunk_fits():
    """Smooth stand-ins for the tail face y(x) and the lid height z(x, distance ahead of the tail)."""
    shell = reference(['NA • Fixed shell'])

    def cast(origin, direction, axis):
        hit = shell.ray_cast(Vector(origin), Vector(direction), 60)[0]
        return np.nan if hit is None else hit[axis]

    xs = np.arange(0, 20.6, .5)
    faces = np.array([cast((x, -30, 4.2 if x < 10 else 3.6), (0, 1, 0), 1) for x in xs])
    faces[faces > 1] = np.nan
    tail = fitted(across_terms, (xs,), faces)

    x, ahead = (grid.ravel() for grid in np.meshgrid(xs, np.arange(2.5, 15, .5), indexing='ij'))
    heights = np.array([cast((a, tail(a) + d, 30), (0, 0, -1), 2) for a, d in zip(x, ahead)])
    # Below this a ray has slipped through the lid's shut line.
    heights[heights < 4] = np.nan
    return tail, fitted(lid_terms, (x, ahead), heights)


def ducktail_surface():
    tail, lid_height = trunk_fits()

    def controls(x):
        """Profile control points, from the foot of the tail face over the lip to the lid.

        The real trunk is one piece. Here the front edge lies just proud of the stock lid: letting it
        fade into the lid instead leaves a ragged line where the two nearly flat skins cross.
        """
        rear = tail(x)
        lid = lambda ahead: lid_height(x, np.full_like(x, ahead))
        lift = 1 - .7 * smoothstep((np.abs(x) - 13) / 8)
        tip_y, tip_z = rear - .35 - DUCKTAIL_OVERHANG * lift, lid(0) + DUCKTAIL_RISE * lift
        points = [
            (rear - .3, 0 * x + DUCKTAIL_BOTTOM_Z), (rear - .35, 0 * x + DUCKTAIL_BOTTOM_Z + .8), (rear - .6, lid(0) - .5),
            (tip_y + .1, tip_z - .3), (tip_y, tip_z), (tip_y + .35, tip_z + .05), (rear + 1.6, lid(1.6) + .95 * lift + .1),
            (rear + 4.2, lid(4.2) + .3 * lift + .12), (rear + 7, lid(7) + .07), (rear + DUCKTAIL_REACH, lid(DUCKTAIL_REACH) + .05),
        ]
        points = np.stack([np.stack(p, axis=-1) for p in points])
        # Reflected end points make the spline start and finish on the real ones.
        return np.concatenate([2 * points[:1] - points[1:2], points, 2 * points[-1:] - points[-2:-1]])

    def surface(x, t):
        """`t` runs over the profile's spans, one unit per control point."""
        points = controls(x)
        spans = len(points) - 3
        span = np.clip(np.floor(t), 0, spans - 1).astype(int)
        f = t - span
        weights = np.stack([(1 - f) ** 3, 3 * f ** 3 - 6 * f ** 2 + 4, -3 * f ** 3 + 3 * f ** 2 + 3 * f + 1, f ** 3]) / 6
        each = np.arange(len(x))
        flat = sum(weights[i][:, None] * points[span + i, each] for i in range(4))
        return np.stack([x, flat[:, 0], flat[:, 1]], axis=1)
    return surface


def ducktail(collection, materials):
    half = DUCKTAIL_HALF_WIDTH
    # Sheet height counts spline spans, not inches, hence the tight rows and small corners.
    outline = rounded_loop([(-half, .05), (half, .05), (half, 8.9), (-half, 8.9)], .12, .2)
    panel(collection.name + '_Trunk', collection, ducktail_surface(), outline, [], materials['paint'],
          .5, spacing=(.9, .14), edge=Edge(radius=.08, level=(1, 1, 1), clearance=.1))


KIT = {
    ('USRacingFront', 'bumper-front'): front_bumper,
    ('USRacingRear', 'bumper-rear'): rear_bumper,
    ('USRacingSkirts', 'skirts'): side_steps,
    ('USRacingTrunk', 'wing'): ducktail,
}
build_kit(KIT, 'us-racing-sports', 'US Racing Sports Inspired', 'scripts/build-us-racing-sports.py')
