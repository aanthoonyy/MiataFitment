"""Create NUE and TRAP inspired NA front lips under the stock front bumper.

blender -b --python-exit-code 1 --python scripts/build-street-lips.py -- build/street-lips

Both are measured from the seller's photos, with each photo's camera fitted to the stock
turn signals and side markers: NUE's from the front and the side, TRAP's from four cars.
"""
import sys
from pathlib import Path

import numpy as np
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from kit_panels import (  # noqa: E402
    FRONT_ARCH, Edge, add_mesh, build_kit, bumper_plan, clone_stock, gaussian_smooth, panel, reference, rounded_loop,
    smoothstep, station_at, surface_frame, triangulate,
)

GENERATOR = 'scripts/build-street-lips.py'
SKIN_MISS = -9.0
SKIN_STEP = .25

# NUE: a deep apron from arch to arch, with the stock mouth's floor carried out to its edge.
NUE_SPACING = (.3, .2)
NUE_EDGE = Edge(radius=.2)
NUE_HEIGHT = 8.0
NUE_TOP_Z, NUE_BOTTOM_Z = -14.4, -20.75
NUE_CONTACT_GAP = .1
# Held clear of the stock bumper's end, so the rounded edge stays off the tire.
NUE_END_GAP = .3
# Between these distances from the centre the floor turns up into the flanks, along a
# quarter ellipse that rises before it comes forward, then a small round at the corner.
MOUTH_FLOOR_X, MOUTH_CORNER_X, MOUTH_EASE, MOUTH_ROUNDING = 9.6, 15.1, 1.1, .3
# The stock face is solid from here outwards.
FLANK_START_X = 16.3
# (offset from the plan curve, z) from the bottom edge back over the mouth's lower lip.
NUE_FLOOR = [(-.42, -20.75), (-.3, -20.3), (-.45, -19.7), (-1.0, -18.9), (-2.3, -17.75), (-4.3, -16.55), (-5.9, -16.1), (-7.3, -15.9)]
# (y, offset from the plan curve) of the flanks' bottom edge.
NUE_BOTTOM_EDGE = [(131, -2.2), (133, -2.1), (138, -1.75), (143, -1.35), (148, -.55), (149.7, -.42), (152, -.42)]
# (height share, share of the flare) down a flank: upright, a sweep outwards, an upright edge.
NUE_SWEEP = [(0, 1), (.08, 1.02), (.2, .9), (.38, .5), (.55, .16), (.75, .0), (1, 0)]
# The hollow ahead of the wheel arch: rear edge y, lower and upper z, corner radius, depth.
HOLLOW_REAR_Y, HOLLOW_LOW_Z, HOLLOW_HIGH_Z, HOLLOW_CORNER, HOLLOW_DEPTH = 135.6, -18.7, -14.8, 1.9, .27
HOLLOW_EDGE, HOLLOW_FADE = .85, 4

# TRAP: a thin blade riveted along the bumper below the mouth, the 100 mm size.
TRAP_SPACING = (.3, .24)
TRAP_EDGE = Edge(radius=.05, level=(1, 1, 1), clearance=.08)
TRAP_SKIN = .06
FLANGE_HEIGHT, BLADE_HEIGHT = .65, 4.2
BLADE_HOLLOW = .12
# (x, z) of the crease between flange and blade, and (x, y, z) of the blade's lower edge.
TRAP_CREASE = [(0, -18.8), (9, -18.75), (17, -18.4), (20.5, -18.15), (23, -17.9)]
TRAP_BOTTOM = [(0, 149.6, -21.95), (6, 149.35, -21.85), (11.5, 148.4, -21.65), (17.5, 146.5, -21.35), (21.45, 144.2, -21.05)]
# The ends fold back under the bumper to this point.
TRAP_TAIL = (25.3, 138.5, -18.25)
TRAP_FRONT_LENGTH, TRAP_END_LENGTH = 24.0, 4.6
TRAP_END_REACH = .9
FOLD_ROUNDING = .12
RIVETS_X = (0, 8.7, 16.4, 22.6)
RIVET_RADIUS, RIVET_HEIGHT = .15, .07
RIVET_SIDES, RIVET_RINGS = 14, 4


def smooth_curve(points, step, softness):
    """A curve through (position, value...) rows, relaxed by `softness`."""
    points = np.array(points, dtype=float)
    positions = np.arange(points[0, 0], points[-1, 0] + step / 2, step)
    values = np.stack([np.interp(positions, points[:, 0], column) for column in points[:, 1:].T], axis=1)
    values = gaussian_smooth(values, softness / step, False)
    return lambda at: np.stack([np.interp(at, positions, column) for column in values.T], axis=-1)


def skin_offsets(plan, height_at):
    """How far the stock face lies outside the plan curve at height_at(x), by station."""
    stock = reference(['Stock • bumper-front'])
    stations = np.arange(0, station_at(plan, 1, 133), SKIN_STEP)
    offsets = np.full(len(stations), SKIN_MISS)
    for i, (point, normal) in enumerate(zip(*plan(stations))):
        outward = Vector((normal[0], normal[1], 0))
        origin = Vector((point[0], point[1], height_at(abs(point[0])))) + outward * 5
        hit, *_ = stock.ray_cast(origin, -outward, 5 - SKIN_MISS)
        if hit is not None:
            offsets[i] = 5 - (hit - origin).length
    return stations, plan(stations)[0], offsets


def even_curve(stations, offsets, softness):
    """A symmetric, smoothed offset(s) from values on one side."""
    mirrored = np.concatenate([offsets[:0:-1], offsets])
    smooth = gaussian_smooth(mirrored, softness / SKIN_STEP, False)[len(offsets) - 1:]
    return lambda s: np.interp(np.abs(s), stations, smooth)


def lift(plan, s, offset, z):
    point, normal = plan(s)
    flat = point + normal * offset[:, None]
    return np.stack([-flat[:, 0], flat[:, 1], z], axis=1)


def hollow(y, z):
    """Depth of the pressed hollow ahead of the wheel arch."""
    middle, half = (HOLLOW_LOW_Z + HOLLOW_HIGH_Z) / 2, (HOLLOW_HIGH_Z - HOLLOW_LOW_Z) / 2
    behind = np.maximum(HOLLOW_REAR_Y + HOLLOW_CORNER - y, 0)
    above = np.maximum(np.abs(z - middle) - half + HOLLOW_CORNER, 0)
    within = HOLLOW_CORNER - np.hypot(behind, above)
    return HOLLOW_DEPTH * smoothstep(within / HOLLOW_EDGE) * (1 - smoothstep((y - HOLLOW_REAR_Y - 1) / HOLLOW_FADE))


def mouth_corner():
    """How far the floor has come (forward, up) into the flank, by distance from the centre."""
    across = np.arange(0, 40, .1)
    turned = np.clip((across - MOUTH_FLOOR_X) / (MOUTH_CORNER_X - MOUTH_FLOOR_X), 0, 1) ** MOUTH_EASE * np.pi / 2
    return smooth_curve(np.column_stack([across, 1 - np.cos(turned), np.sin(turned)]), .05, MOUTH_ROUNDING)


def nue_surface(plan):
    stations, points, offsets = skin_offsets(plan, lambda x: NUE_TOP_Z)
    # The mouth has no face to rest on, so carry the flank's line in across it.
    solid = points[:, 0] > FLANK_START_X
    offsets[~solid] = offsets[solid][0]
    # The same past the bumper's end, where the lip rounds into the wheel arch.
    seated = offsets > SKIN_MISS + 2
    offsets = np.interp(stations, stations[seated], offsets[seated])
    top = even_curve(stations, offsets, .8)
    edge_y, edge_offset = np.array(NUE_BOTTOM_EDGE).T
    bottom = even_curve(stations, np.interp(points[:, 1], edge_y, edge_offset), 1.5)
    sweep = smooth_curve(NUE_SWEEP, .01, .06)
    corner = mouth_corner()
    floor_points = np.array(NUE_FLOOR)
    lengths = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(floor_points, axis=0), axis=1))])
    floor = smooth_curve(np.column_stack([lengths / lengths[-1], floor_points]), .01, .05)

    def surface(s, v):
        share = v / NUE_HEIGHT
        point, normal = plan(s)
        # Beside the wheel the apron falls straight; the sweep belongs to the nose.
        facing = smoothstep(np.abs(normal[:, 1]) * 1.4 - .15)
        flare = facing * sweep(share)[:, 0] + (1 - facing) * (1 - share)
        flank_z = NUE_BOTTOM_Z + (NUE_TOP_Z - NUE_BOTTOM_Z) * share
        resting = top(s) + NUE_CONTACT_GAP
        flank = resting + (bottom(s) - resting) * flare - hollow(point[:, 1], flank_z) * smoothstep((1 - share) / .25)
        scoop, turn = floor(share), corner(np.abs(point[:, 0]))
        return lift(plan, s, scoop[:, 0] + (flank - scoop[:, 0]) * turn[:, 0], scoop[:, 1] + (flank_z - scoop[:, 1]) * turn[:, 1])
    return surface


def nue_outline(plan):
    arch_z, arch_y = np.array(FRONT_ARCH).T
    arch_y = arch_y + NUE_END_GAP
    shares = np.linspace(0, 1, 30)
    heights = NUE_BOTTOM_Z + (NUE_TOP_Z - NUE_BOTTOM_Z) * shares
    end = [(station_at(plan, 1, np.interp(z, arch_z, arch_y)), share * NUE_HEIGHT) for z, share in zip(heights, shares)]
    return rounded_loop([*end, *[(-s, v) for s, v in reversed(end)]], .2)


def nue_lip(collection, materials):
    clone_stock('bumper-front', collection)
    plan = bumper_plan('bumper-front', -9.5, 1, 132.5)
    panel(collection.name + '_Lip', collection, nue_surface(plan), nue_outline(plan), [], materials['paint'], 1.2, 0,
          NUE_SPACING, NUE_EDGE)


def on_stock(plan, height_at):
    """Points on the stock face at height_at(x), as (x, y, z) by distance from the centre."""
    stations, points, offsets = skin_offsets(plan, height_at)
    seated = offsets > SKIN_MISS + 2
    stations, points, offsets = stations[seated], points[seated], offsets[seated]
    faces = points + plan(stations)[1] * (gaussian_smooth(offsets, 2, False) + TRAP_SKIN)[:, None]
    return np.column_stack([faces, height_at(points[:, 0])])


def trap_rail(points, tail, softness):
    """One long edge of the blade: out to its corner, then folded back to the tail."""
    main = np.column_stack([points[:, 0] / points[-1, 0] * TRAP_FRONT_LENGTH, points])
    folded = [TRAP_FRONT_LENGTH + TRAP_END_LENGTH, *tail]
    # Mirrored past the centre, so smoothing leaves no kink there.
    return smooth_curve(np.vstack([main[:0:-1] * (-1, -1, 1, 1), main, folded]), .02, softness)


def trap_crease_height():
    x, z = np.array(TRAP_CREASE).T
    across = np.arange(0, x[-1] + 4, .1)
    # Relaxed over a few inches and level at the centre.
    heights = np.interp(across, x, z) + np.maximum(across - x[-1], 0) * (z[-1] - z[-2]) / (x[-1] - x[-2])
    smooth = gaussian_smooth(np.concatenate([heights[:0:-1], heights]), 15, False)[len(heights) - 1:]
    return lambda at: np.interp(at, across, smooth)


def trap_surface(plan):
    crease_height = trap_crease_height()
    reach = TRAP_CREASE[-1][0]

    def seated(lift_z):
        points = on_stock(plan, lambda x: crease_height(x) + lift_z)
        return points[points[:, 0] <= reach]
    tail = np.array(TRAP_TAIL)
    crease = trap_rail(seated(0), tail, FOLD_ROUNDING)
    flange = trap_rail(seated(FLANGE_HEIGHT), tail + (0, 0, .15), FOLD_ROUNDING)
    x, y, z = np.array(TRAP_BOTTOM).T
    across = np.linspace(0, x[-1], 60)
    # Relax the measured points into one bow, mirrored so the middle stays level.
    bow = np.column_stack([np.interp(across, x, y), np.interp(across, x, z)])
    bow = gaussian_smooth(np.vstack([bow[:0:-1], bow]), 6, False)[len(bow) - 1:]
    bottom = trap_rail(np.column_stack([across, bow]), tail - (0, 0, .1), FOLD_ROUNDING)

    def surface(u, v):
        side = np.where(u < 0, -1, 1)
        held = np.minimum(v / BLADE_HEIGHT, 1)[:, None]
        # A softened corner between blade and flange.
        climb = (np.logaddexp(0, (v - BLADE_HEIGHT) / .05) * .05 / FLANGE_HEIGHT)[:, None]
        out = np.abs(u)
        low, bend, high = bottom(out), crease(out), flange(out)
        positions = low + (bend - low) * held + (high - bend) * climb
        end_fade = 1 - smoothstep((out - TRAP_FRONT_LENGTH + 1.5) / 1.5)
        positions[:, 2] -= BLADE_HOLLOW * 4 * held[:, 0] * (1 - held[:, 0]) * end_fade
        return positions * np.column_stack([-side, np.ones_like(side), np.ones_like(side)])
    return surface


def rivet_heads(centers, outward):
    """Low domed rivet heads standing on the flange, as one mesh's points, normals and faces."""
    around = np.linspace(0, 2 * np.pi, RIVET_SIDES, endpoint=False)
    rings = [(np.sin(tilt) * np.cos(around), np.sin(tilt) * np.sin(around), np.full(RIVET_SIDES, np.cos(tilt)))
             for tilt in np.linspace(np.pi / 2, 0, RIVET_RINGS, endpoint=False)]
    dome = np.vstack([np.hstack(rings).T, (0, 0, 1)])
    crown, shape = len(dome) - 1, np.array([RIVET_RADIUS, RIVET_RADIUS, RIVET_HEIGHT])
    following = np.roll(np.arange(RIVET_SIDES), -1)
    starts = np.arange(RIVET_RINGS) * RIVET_SIDES
    dome_faces = [(a + k, a + n, a + RIVET_SIDES + n, a + RIVET_SIDES + k) for a in starts[:-1] for k, n in enumerate(following)]
    dome_faces += [(starts[-1] + k, starts[-1] + n, crown) for k, n in enumerate(following)]

    positions, normals, faces = [], [], []
    for index, (center, normal) in enumerate(zip(centers, outward)):
        turn = np.array(Vector((0, 0, 1)).rotation_difference(Vector(normal)).to_matrix())
        faces += [[index * len(dome) + corner for corner in face] for face in dome_faces]
        positions.append(center + dome * shape @ turn.T)
        normals.append(dome / shape @ turn.T)
    normals = np.vstack(normals)
    return np.vstack(positions), normals / np.linalg.norm(normals, axis=1, keepdims=True), faces


def trap_lip(collection, materials):
    clone_stock('bumper-front', collection)
    plan = bumper_plan('bumper-front', -9.5, 1, 132.5)
    surface = trap_surface(plan)
    reach = TRAP_FRONT_LENGTH + TRAP_END_LENGTH * TRAP_END_REACH
    top = BLADE_HEIGHT + FLANGE_HEIGHT
    outline = rounded_loop([(-reach, 0), (reach, 0), (reach, top), (-reach, top)], .08)
    panel(collection.name + '_Lip', collection, surface, outline, [], materials['paint'], .05, 0, TRAP_SPACING, TRAP_EDGE)

    # The blade leans forward, so its underside can be seen from low down.
    sheet, triangles = triangulate(outline, [], TRAP_SPACING, TRAP_EDGE.clearance)
    positions, normals, _, _ = surface_frame(surface, sheet)
    add_mesh(collection.name + '_Lip_Underside', collection, positions - normals * .1, -normals, triangles[:, ::-1], materials['paint'])

    crease_length = TRAP_FRONT_LENGTH / TRAP_CREASE[-1][0]
    places = [x * side for x in RIVETS_X for side in ((1, -1) if x else (1,))]
    seats, facing, _, _ = surface_frame(surface, np.array([(x * crease_length, BLADE_HEIGHT + FLANGE_HEIGHT * .55) for x in places]))
    add_mesh(collection.name + '_Rivets', collection, *rivet_heads(seats, facing), materials['chrome'])


build_kit({('NueLip', 'bumper-front'): nue_lip}, 'nue-lip', 'NUE Front Lip Inspired', GENERATOR)
build_kit({('TrapLip', 'bumper-front'): trap_lip}, 'trap-lip', 'TRAP Front Lip Inspired', GENERATOR)
