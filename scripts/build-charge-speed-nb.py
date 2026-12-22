"""Create a Charge Speed inspired NB1 half-spoiler set: front, side skirts and rear.

blender -b --python-exit-code 1 --python scripts/build-charge-speed-nb.py -- build/charge-speed-nb/public

Charge Speed sells the front and rear as half spoilers, so each is a thin shell over the
lower half of the stock bumper. Heights are measured from the maker's two photos of its
yellow car, with each photo's camera fitted to the stock lamps and windows; the loose front
spoiler was also seen in an auction. No photo shows the car straight from the side, front
or rear, so how far the parts stand out is read from their edges in those photos.
"""
import sys
from pathlib import Path

import bmesh
import numpy as np
from mathutils import Vector
from mathutils.geometry import delaunay_2d_cdt

sys.path.insert(0, str(Path(__file__).resolve().parent))
from kit_panels import (  # noqa: E402
    EDGE_ROLL_DEG, add_mesh, backing, body_skin, bumper_plan, clone_stock, gaussian_smooth, inside, reference,
    rounded_loop, smoothstep, station_at, surface_frame,
)
from nb_panels import build_nb_kit, bumper_arch, side_arches  # noqa: E402

VALUE = 'charge-speed'
SPACING = (.45, .24)
CLEARANCE, ROW_CLEARANCE = .15, .26
SKIN_STEP = .25
# How far the shells stand off the stock bumper at their upper edge.
FRONT_SEAT, REAR_SEAT = .26, .16
EDGE_RADIUS = .11

# Front, as (x, z) from the centre outwards; the far end is the wheel arch.
FRONT_PLAN_Z, FRONT_ARCH_PLAN_Y = -10.0, 131.9
FRONT_SEAM = [(0, -14.5), (18, -14.5), (24, -14.35), (29, -14.0), (32, -13.5)]
FRONT_CREASE = [(0, -20.0), (12, -20.0), (24, -19.75), (32, -19.4)]
FRONT_BOTTOM = [(0, -22.25), (12, -22.2), (20, -22.05), (26, -21.8), (32, -21.25)]
# The visible lower edge of the mouth, where the shell rolls over the stock lip.
MOUTH_EDGE = [(0, -18.05), (5, -18.0), (9, -17.85), (12, -17.5), (14.2, -16.9), (15.8, -16.0), (16.7, -15.1), (17.0, -14.3)]
MOUTH_HALF_WIDTH = 17.0
MOUTH_ROLL, MOUTH_RETURN = .55, 3.2
# The stock face is missing in the mouth, so the flank's line is carried across from here.
FLANK_START_X = 18.5
CENTER_SETBACK = -1.35
# (share of the way down from the crease, projection) of the band along the bottom edge.
KICK = [(-1.5, 0), (-.6, .02), (-.2, .1), (.05, .28), (.3, .62), (.55, .84), (.8, .92), (1.2, .92)]
KICK_ARCH_SHARE = .45
# Stock faces of the mouth's floor and back, which the shell and its shadow replace.
MOUTH_BACK_Y, MOUTH_FLOOR_Z = 145.9, -16.9

# Rear, as (x, z); +x is the exhaust's side.
REAR_PLAN_Z, REAR_ARCH_PLAN_Y = -11.0, 13.0
REAR_SEAM = [(0, -11.4), (20, -11.3), (28, -11.05), (32.2, -10.7)]
REAR_TUCK, REAR_TUCK_Z = .75, -14.5
REAR_CUT_Z = -12.4
# The inset centre panel: its top line, left end and corner radius, and how deep it lies.
INSET_TOP_Z, INSET_LEFT_X, INSET_RIGHT_X, INSET_RADIUS, INSET_DEPTH, INSET_EDGE = -14.4, -25.3, 19.5, 3.6, .24, .42
# It runs out just before the notch.
INSET_FADE_X, INSET_FADE = 14.5, 2.6
# Rows of sheet points along the inset's edge, by distance outside it.
INSET_ROWS = (.12, 0, -.1, -.21, -.32, -.42, -.54)
# From the left arch to the right one, around the exhaust notch.
REAR_BOTTOM_LEFT = [(-31.3, -21.05), (-30.6, -21.2), (-28.5, -20.6), (-25.4, -19.7), (-20, -19.15), (-11, -18.85), (0, -18.75), (9, -18.85), (15.0, -19.0)]
NOTCH = [(16.3, -18.75), (17.1, -18.0), (17.35, -17.0), (17.8, -15.7), (18.8, -14.85), (20.0, -14.6), (21.2, -14.85), (22.2, -15.7), (22.65, -17.0), (22.4, -18.4), (21.6, -19.4)]
# (x, z) of the dark panel behind the notch, and how far in it lies.
NOTCH_SHADOW, NOTCH_DEPTH = [(14.0, -18.7), (24.5, -19.3), (25.5, -13.2), (13.5, -13.2)], 1.1
REAR_RETURN = 1.6
REAR_BOTTOM_RIGHT = [(22.4, -19.85), (25.4, -20.1), (28.5, -20.7), (30.6, -21.2), (31.3, -21.05)]

# Skirts, as (y, z). The door's rear shut line from the top down, then its lower one.
SKIRT_TOP_Z, SKIRT_SILL_Z = -9.15, -17.4
DOOR_SEAM = [(47.2, -9.15), (47.8, -10), (48.3, -11), (48.8, -12), (49.4, -13), (50.3, -14), (51.6, -15), (53.3, -16), (55.0, -16.8), (57.0, -17.4)]
SKIRT_BOTTOM = [(40, -21.05), (46, -20.85), (56, -20.5), (73, -20.4), (87, -20.75), (105, -21.5)]
# The crease where the panel leaves the body, running down from the arch to the door's corner.
SKIRT_CREASE = [(36, -8.2), (39.5, -9.6), (44, -11.2), (49, -14.1), (53, -16.5), (57, -17.3), (110, -17.35)]
SKIRT_WIDTH = [(40, 34.3), (46, 34.05), (52, 33.6), (60, 33.2), (75, 33.05), (95, 33.0), (105, 32.85)]
SKIRT_CLIMB = [(40, .42), (47, .42), (60, 1.0), (105, 1.0)]
# How much the panel turns under towards its lower edge.
SKIRT_TUCK = [(40, .15), (50, .3), (65, .6), (105, .65)]
SKIRT_SEAT, SKIRT_BLEND, SKIRT_TUCK_Z = .14, .36, -18.9
SKIRT_EDGE_RADIUS = .12
# The rear end stays just inside the arch line, so its return can't break through the wheel
# well; the front end laps the well's lower corner.
REAR_END_GAP, FRONT_END_LAP = .06, .07
# The ends run further in, to close the wheel wells behind them.
SKIRT_RETURN, SKIRT_END_RETURN = 3.0, 6.0
BODY_Y, BODY_Z = np.arange(37.0, 107.01, .5), np.arange(-16.4, -7.9, .4)


def curve(points, softness, step=.05):
    """A function through (position, value) rows, relaxed by `softness`."""
    positions, values = np.array(points, dtype=float).T
    grid = np.arange(positions[0], positions[-1] + step / 2, step)
    smooth = gaussian_smooth(np.interp(grid, positions, values), softness / step, False)
    return lambda at: np.interp(at, grid, smooth)


def mirrored_curve(points, softness):
    points = np.array(points, dtype=float)
    return curve(np.vstack([points[:0:-1] * (-1, 1), points]), softness)


def smooth_plan(plan, reach):
    """The plan curve as a cubic spline; its straight samples would show in reflections."""
    step = .5
    knots = np.arange(-reach - 4 * step, reach + 4 * step, step)
    table = np.hstack(plan(knots))

    def spline(s):
        place = np.clip((np.asarray(s, dtype=float) - knots[0]) / step, 1, len(knots) - 2.001)
        index = place.astype(int)
        t = (place - index)[..., None]
        a, b, c, d = (table[index + k] for k in (-1, 0, 1, 2))
        value = ((1 - t) ** 3 * a + (3 * t ** 3 - 6 * t ** 2 + 4) * b + (-3 * t ** 3 + 3 * t ** 2 + 3 * t + 1) * c + t ** 3 * d) / 6
        normal = value[..., 2:]
        return value[..., :2], normal / np.linalg.norm(normal, axis=-1, keepdims=True)
    return spline


def triangulated(outline, rows):
    """Sheet points (outline first) and their triangles, with extra points along `rows`."""
    low, high = outline.min(axis=0), outline.max(axis=0)
    axes = [np.arange(low[i] + SPACING[i] / 2, high[i], SPACING[i]) for i in range(2)]
    grid = np.stack(np.meshgrid(*axes, indexing='ij'), axis=-1).reshape(-1, 2)
    points = outline
    for candidates, clearance in ((rows, CLEARANCE), (grid, ROW_CLEARANCE if len(rows) else CLEARANCE)):
        candidates = candidates[inside(candidates, outline)]
        gaps = np.array([np.min(np.linalg.norm(points - point, axis=1)) for point in candidates])
        points = np.vstack([points, candidates[gaps > clearance]]) if len(candidates) else points
    edges = [(i, (i + 1) % len(outline)) for i in range(len(outline))]
    _, _, faces, origins, _, _ = delaunay_2d_cdt([Vector(p) for p in points], edges, [], 0, 1e-6)
    triangles = np.array([[origins[i][0] for i in face] for face in faces])
    return points, triangles[inside(points[triangles].mean(axis=1), outline)]


def seated_offsets(slot, plan, reach, height_at, seat):
    """How far a shell stands outside the plan curve where it rests on the stock bumper."""
    stock = reference(['Stock • ' + slot])
    stations = np.arange(0, reach, SKIN_STEP)
    points, normals = plan(stations)
    offsets = np.full(len(stations), np.nan)
    for i, (point, normal) in enumerate(zip(points, normals)):
        outward = Vector((normal[0], normal[1], 0))
        origin = Vector((point[0], point[1], height_at(abs(point[0])))) + outward * 5
        hit, *_ = stock.ray_cast(origin, -outward, 8)
        if hit is not None:
            offsets[i] = 5 - (hit - origin).length
    if slot == 'bumper-front':
        center = points[:, 0] < FLANK_START_X
        flank = offsets[~center][0]
        offsets[center] = CENTER_SETBACK + (flank - CENTER_SETBACK) * (points[center, 0] / FLANK_START_X) ** 2
    known = ~np.isnan(offsets)
    offsets = np.interp(stations, stations[known], offsets[known])
    # Widen first, so smoothing over the facets can't sink the shell into them.
    padded = np.pad(offsets, 3, 'edge')
    widest = np.max([padded[k:len(offsets) + k] for k in range(7)], axis=0)
    whole = gaussian_smooth(np.concatenate([widest[:0:-1], widest]), 1.4 / SKIN_STEP, False)[len(offsets) - 1:]
    return lambda s: np.interp(np.abs(s), stations, whole) + seat


def shell(name, collection, surface, outline, radius, depth, inward, material, rows=np.empty((0, 2))):
    """A sheet whose edge roll and return may change along its outline."""
    sheet, triangles = triangulated(outline, rows)
    positions, normals, _, _ = surface_frame(surface, sheet)
    edge, face, along_u, along_v = surface_frame(surface, outline)
    tangent = np.roll(outline, -1, axis=0) - np.roll(outline, 1, axis=0)
    out = along_u * tangent[:, 1:] - along_v * tangent[:, :1]
    out -= face * np.sum(out * face, axis=1, keepdims=True)
    out /= np.linalg.norm(out, axis=1, keepdims=True)
    radius, depth = radius[:, None], depth[:, None]
    rings = [(edge + out * radius * np.sin(a) - face * radius * (1 - np.cos(a)), face * np.cos(a) + out * np.sin(a))
             for a in np.radians(EDGE_ROLL_DEG)]
    rings.append((rings[-1][0] + inward * depth, out))
    count, total = len(outline), len(sheet)
    faces, previous, following = triangles.tolist(), np.arange(count), np.roll(np.arange(count), -1)
    for _ in rings:
        ring = total + np.arange(count)
        total += count
        faces += [(previous[i], ring[i], ring[j], previous[j]) for i, j in enumerate(following)]
        previous = ring
    add_mesh(name, collection, np.vstack([positions, *[p for p, _ in rings]]), np.vstack([normals, *[n for _, n in rings]]), faces, material)


def level_inward(surface, outline):
    _, normals, _, _ = surface_frame(surface, outline)
    level = -normals * (1, 1, 0)
    return level / np.linalg.norm(level, axis=1, keepdims=True)


def arch_stations(slot, plan, heights, inset):
    """Where the stock bumper ends at the wheel, as a station at each height."""
    arch_z, arch_y = np.array(bumper_arch(slot, np.arange(-18.0, -8.9, .5))).T
    return [station_at(plan, 1, np.interp(z, arch_z, arch_y)) - inset for z in heights]


def front_surface(plan, reach):
    seam, crease, bottom = (mirrored_curve(points, 1.5) for points in (FRONT_SEAM, FRONT_CREASE, FRONT_BOTTOM))
    resting = seated_offsets('bumper-front', plan, reach, seam, FRONT_SEAT)
    kick = curve(KICK, .12, .01)

    def surface(s, z):
        point, normal = plan(s)
        x = np.abs(point[:, 0])
        share = (crease(x) - z) / (crease(x) - bottom(x))
        strength = KICK_ARCH_SHARE + (1 - KICK_ARCH_SHARE) * smoothstep(np.abs(normal[:, 1]) * 1.3 - .2)
        flat = point + normal * (resting(s) + strength * kick(share))[:, None]
        return np.stack([-flat[:, 0], flat[:, 1], z], axis=1)
    return surface


def front_outline(plan):
    station = lambda x: station_at(plan, 0, x)
    seam, bottom, mouth = (mirrored_curve(points, softness) for points, softness in ((FRONT_SEAM, 1.5), (FRONT_BOTTOM, 1.5), (MOUTH_EDGE, .3)))
    end_x = 32.0
    ends = np.linspace(bottom(end_x) + .11, seam(end_x) - .11, 25)
    arch = list(zip(arch_stations('bumper-front', plan, ends, .11), ends))
    upper = [(station(x), seam(x) - .11) for x in np.linspace(30.8, MOUTH_HALF_WIDTH + 1.0, 30)]
    lip = [(station(x) + (.35 if x > 14 else 0) * smoothstep((x - 14) / 2.5), mouth(x) - MOUTH_ROLL * (1 - .5 * smoothstep((x - 14) / 3)))
           for x in MOUTH_HALF_WIDTH * np.sin(np.linspace(np.pi / 2, .02, 40))]
    lower = [(station(x), bottom(x) + .11) for x in np.linspace(.3, 31.0, 50)]
    half = [*lower, *arch, *upper, *lip]
    return rounded_loop([*half, *[(-s, z) for s, z in half[::-1]]], .1, .25)


def drop_mouth(collection):
    """Remove the stock mouth's painted back and floor, leaving its upper rim."""
    for obj in collection.objects:
        bm = bmesh.new()
        bm.from_mesh(obj.data)
        in_mouth = lambda v: abs(v.co.x) < 16.4 and v.co.y > 143 and -18.4 < v.co.z < -12.4
        hidden = [face for face in bm.faces
                  if all(in_mouth(v) and v.co.y < MOUTH_BACK_Y for v in face.verts)]
        bmesh.ops.delete(bm, geom=hidden, context='FACES')
        bm.to_mesh(obj.data)
        bm.free()


def front(collection, materials):
    clone_stock('bumper-front', collection)
    drop_mouth(collection)
    plan = smooth_plan(bumper_plan('bumper-front', FRONT_PLAN_Z, 1, FRONT_ARCH_PLAN_Y), 62)
    outline = front_outline(plan)
    surface = front_surface(plan, station_at(plan, 1, 133.6))
    x, z = np.abs(plan(outline[:, 0])[0][:, 0]), outline[:, 1]
    in_mouth = smoothstep((MOUTH_HALF_WIDTH + 1.1 - x) / 1.2) * (z > -20)
    radius = EDGE_RADIUS + (MOUTH_ROLL - EDGE_RADIUS) * in_mouth * (1 - .5 * smoothstep((x - 14) / 3))
    depth = 1.6 + (MOUTH_RETURN - 1.6) * in_mouth
    inward = level_inward(surface, outline)
    inward += (np.array([0, -1, 0]) - inward) * in_mouth[:, None]
    shell(collection.name + '_Half', collection, surface, outline, radius, depth, inward, materials['paint'])


def inset(x, z):
    """Depth of the rear's centre panel, 0 outside its rounded outline."""
    beside = np.maximum(INSET_LEFT_X + INSET_RADIUS - x, x - INSET_RIGHT_X + INSET_RADIUS)
    above = z - INSET_TOP_Z + INSET_RADIUS
    outside = np.hypot(np.maximum(beside, 0), np.maximum(above, 0)) + np.minimum(np.maximum(beside, above), 0) - INSET_RADIUS
    return INSET_DEPTH * smoothstep(-outside / INSET_EDGE) * smoothstep((INSET_FADE_X + INSET_FADE - x) / INSET_FADE)


def inset_rows(plan):
    """Sheet points along the inset's edge, so its bend stays crisp."""
    rows = []
    turn = np.linspace(np.pi, np.pi / 2, 20)
    center = np.array([INSET_LEFT_X + INSET_RADIUS, INSET_TOP_Z - INSET_RADIUS])
    stations = np.linspace(-62, 62, 2481)
    # Every row uses the same steps, so the rows pair up into even triangles.
    up, along = np.arange(-20, center[1], .3), np.arange(center[0] + .3, INSET_FADE_X + INSET_FADE, .3)
    for outside in INSET_ROWS:
        radius = INSET_RADIUS + outside
        path = np.vstack([
            np.stack([np.full(len(up), center[0] - radius), up], axis=1),
            center + radius * np.stack([np.cos(turn), np.sin(turn)], axis=1),
            np.stack([along, np.full(len(along), center[1] + radius)], axis=1),
        ])
        path[:, 0] = np.interp(path[:, 0], plan(stations)[0][:, 0], stations)
        rows.append(path)
    return np.vstack(rows)


def rear_surface(plan, reach):
    seam = mirrored_curve(REAR_SEAM, 1.5)
    at_seam = seated_offsets('bumper-rear', plan, reach, seam, REAR_SEAT)

    def surface(s, z):
        point, normal = plan(s)
        tuck = REAR_TUCK * np.maximum((REAR_TUCK_Z - z) / 5, 0) ** 2 * smoothstep(np.abs(normal[:, 1]) * 1.3 - .1)
        flat = point + normal * (at_seam(s) - tuck - inset(point[:, 0], z))[:, None]
        return np.stack([flat[:, 0], flat[:, 1], z], axis=1)
    return surface


def rear_outline(plan):
    station = lambda x: np.sign(x) * station_at(plan, 0, abs(x))
    seam = mirrored_curve(REAR_SEAM, 1.5)
    ends = np.linspace(-20.4, seam(32.2) - .11, 24)
    arch = list(zip(arch_stations('bumper-rear', plan, ends, .11), ends))
    lower = [(station(x), z + .11) for x, z in [*REAR_BOTTOM_LEFT, *NOTCH, *REAR_BOTTOM_RIGHT]]
    upper = [(station(x), seam(x) - .11) for x in np.linspace(31.6, -31.6, 90)]
    return rounded_loop([*lower, *arch, *upper, *[(-s, z) for s, z in arch[::-1]]], .28, .25)


def rear(collection, materials):
    clone_stock('bumper-rear', collection, REAR_CUT_Z)
    plan = smooth_plan(bumper_plan('bumper-rear', REAR_PLAN_Z, -1, REAR_ARCH_PLAN_Y), 62)
    outline = rear_outline(plan)
    surface = rear_surface(plan, station_at(plan, 1, 12.2))
    x, z = plan(outline[:, 0])[0][:, 0], outline[:, 1]
    at_notch = (x > 15.5) & (x < 23.5) & (z < -13) & (z > -19.2)
    shell(collection.name + '_Half', collection, surface, outline, np.full(len(outline), EDGE_RADIUS), np.where(at_notch, NOTCH_DEPTH, REAR_RETURN),
          level_inward(surface, outline), materials['paint'], inset_rows(plan))
    shadow = rounded_loop([(station_at(plan, 0, x), z) for x, z in NOTCH_SHADOW], .1)
    backing(collection.name + '_Notch', collection, surface, shadow, NOTCH_DEPTH, materials)


def body_side():
    """The stock body side as a smooth x(y, z) without its shut lines."""
    body = body_skin()
    arches = {z: (rear_y, front_y) for z, rear_y, front_y in side_arches(BODY_Z)}
    depths = np.empty((len(BODY_Y), len(BODY_Z)))
    for j, (z, (rear_y, front_y)) in enumerate(arches.items()):
        on_body = (BODY_Y > rear_y + .4) & (BODY_Y < front_y - .4)
        xs = np.array([body.ray_cast(Vector((50, y, z)), Vector((-1, 0, 0)), 50)[0].x for y in BODY_Y[on_body]])
        padded = np.pad(xs, 3, 'edge')
        widest = np.max([padded[k:len(xs) + k] for k in range(7)], axis=0)
        depths[:, j] = np.interp(BODY_Y, BODY_Y[on_body], gaussian_smooth(widest, 2.5, False))
    smooth = gaussian_smooth(depths.T, 1.5, False).T
    slope = np.minimum((smooth[:, 0] - smooth[:, 3]) / (BODY_Z[3] - BODY_Z[0]), 0)

    def side(y, z):
        row = np.clip((y - BODY_Y[0]) / .5, 0, len(BODY_Y) - 1.001)
        column = np.clip((z - BODY_Z[0]) / .4, 0, len(BODY_Z) - 1.001)
        i, j = row.astype(int), column.astype(int)
        a, b = row - i, column - j
        held = ((1 - a) * (1 - b) * smooth[i, j] + a * (1 - b) * smooth[i + 1, j]
                + (1 - a) * b * smooth[i, j + 1] + a * b * smooth[i + 1, j + 1])
        return held + np.interp(y, BODY_Y, slope) * np.maximum(BODY_Z[0] - z, 0)
    return side


def skirt_surface(body):
    crease, width, climb, tuck = (curve(points, softness) for points, softness in ((SKIRT_CREASE, 1.2), (SKIRT_WIDTH, 3), (SKIRT_CLIMB, 3), (SKIRT_TUCK, 3)))

    def skin(y, z):
        below = crease(y) - z
        # The crease eases in, so the dish above it runs into the panel without a hard line.
        rise = climb(y) * SKIRT_BLEND * np.logaddexp(0, below / SKIRT_BLEND)
        outer = width(y) - tuck(y) * np.maximum((SKIRT_TUCK_Z - z) / 2, 0) ** 2
        seated = body(y, z) + SKIRT_SEAT + rise
        return outer - SKIRT_BLEND * np.logaddexp(0, (outer - seated) / SKIRT_BLEND)
    return skin


def skirt_outline():
    inset_by = SKIRT_EDGE_RADIUS
    rows = side_arches(np.arange(-19.0, SKIRT_TOP_Z + .01, .5))
    zs, rear_y, front_y = (np.array(column) for column in zip(*rows))
    rear_end = lambda z: np.interp(z, zs, rear_y) + inset_by + REAR_END_GAP
    front_end = lambda z: np.interp(z, zs, front_y) - inset_by + FRONT_END_LAP
    bottom = curve(SKIRT_BOTTOM, 2)
    low = [(y, bottom(y) + inset_by) for y in np.linspace(rear_end(-20) + .1, front_end(-20) - .1, 80)]
    forward = [(front_end(z), z) for z in np.linspace(bottom(104) + .3, SKIRT_SILL_Z - inset_by, 16)]
    seam = [(y - inset_by, z - inset_by * .6) for y, z in DOOR_SEAM[::-1]]
    rearward = [(rear_end(z), z) for z in np.linspace(SKIRT_TOP_Z - inset_by, bottom(41) + .3, 40)]
    return rounded_loop([*low, *forward, *seam, *rearward], .12, .25)


def shaded_sill(collection, materials):
    """Keep the stock sill behind the skirt, darkened where it hangs in the skirt's shadow."""
    clone_stock('skirts', collection)
    for obj in collection.objects:
        obj.data.materials.append(materials['backing'])
        for face in obj.data.polygons:
            if abs(face.normal.y) < .7:
                face.material_index = len(obj.data.materials) - 1


def skirts(collection, materials):
    shaded_sill(collection, materials)
    skin, outline = skirt_surface(body_side()), skirt_outline()
    right = lambda y, z: np.stack([skin(y, z), y, z], axis=1)
    left = lambda y, z: np.stack([-skin(-y, z), -y, z], axis=1)
    for side, surface, loop in ((1, right, outline), (-1, left, (outline * (-1, 1))[::-1])):
        tangent = np.roll(loop, -1, axis=0) - np.roll(loop, 1, axis=0)
        upright = smoothstep(np.abs(tangent[:, 1]) / np.linalg.norm(tangent, axis=1) * 2 - .8) * (loop[:, 1] < -12)
        shell(collection.name + ('_SkirtR' if side > 0 else '_SkirtL'), collection, surface, loop, np.full(len(loop), SKIRT_EDGE_RADIUS),
              SKIRT_RETURN + (SKIRT_END_RETURN - SKIRT_RETURN) * upright, np.tile([-side, 0, 0], (len(loop), 1)), materials['paint'])


build_nb_kit({
    ('ChargeSpeedNb', 'bumper-front'): front,
    ('ChargeSpeedNbRear', 'bumper-rear'): rear,
    ('ChargeSpeedNbSkirts', 'skirts'): skirts,
}, VALUE)
