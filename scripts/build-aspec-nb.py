"""Create the Mazdaspeed A-Spec inspired NB1 front spoiler, side skirts and rear skirt.

blender -b --python-exit-code 1 --python scripts/build-aspec-nb.py -- public

Read from Mazdaspeed's own brochure photos, a front and a rear three-quarter, with each
photo's camera fitted to the NB's lamps. All three pieces are add-ons: the front spoiler
laps over the lower half of the stock bumper and the bottom of its mouth, and the rear
skirt hangs from the stock bumper's lower crease.
"""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from nb_panels import build_nb_kit, bumper_arch  # noqa: E402
from nb_addons import (  # noqa: E402
    ARCH_LAP, PLUMB_Z, SEAT, SKIN_DROPS, add_skirts, darken_mouth, drop_faces, lift, relaxed, seat_curve, skin_offsets,
)
from kit_panels import (  # noqa: E402
    Edge, add_mesh, bumper_plan, clone_stock, gaussian_smooth, panel, rounded_loop, smoothstep, station_at,
)

PLAN_Z = -9.5

# Front spoiler. Profiles run from the bottom edge upwards over PROFILE_HEIGHT.
FRONT_SPACING = (.32, .17)
FRONT_EDGE = Edge(radius=.09, clearance=.1)
# Kept short: at the blades' raked ends the return runs sideways, behind the blade's own face.
FRONT_RETURN = .6
PROFILE_HEIGHT = 9.0
FRONT_ARCH_Y = 133.4
# (distance from the centre, z) of the upper edge, from the tips of the stock mouth to the arch.
FRONT_SEAM = [(0, -14.5), (17.7, -14.5), (22, -13.9), (27, -13.45), (32, -13.7)]
# The stock face is solid from here outwards.
FLANK_START_X = 18.4
# (share of the profile, z, share of the blade's reach, share of the tuck) down a flank.
FLANK = [
    (0, -21.95, .8, 1), (.2, -20.12, 1, 1), (.225, -19.93, .93, 1), (.27, -19.72, .62, 1), (.33, -19.4, .3, 1),
    (.4, -18.9, .08, .96), (.47, -18.3, 0, .72), (.62, -16.95, 0, .3), (.7, -16.2, 0, .1), (1, None, 0, 0),
]
# (share of the profile, z, offset from the plan curve) over the mouth's lower lip.
MIDDLE = [
    (0, -20.35, -2.05), (.2, -19.55, -1.75), (.4, -18.65, -1.5), (.58, -17.6, -1.3), (.68, -17.02, -1.35),
    (.75, -16.7, -1.65), (.82, -16.5, -2.3), (.9, -16.4, -3.6), (1, -16.35, -5.9),
]
# (y, inches) of the blade's reach and of the face's tuck below the seam, from the arch to the nose.
BLADE_REACH = [(133, .75), (137, 1.1), (142, 1.55), (146, 1.6), (150, 1.35)]
FACE_TUCK = [(133, .3), (137, .45), (142, .75), (147, .85), (150, .85)]
# The blades stop short of the middle in a raked end: its distance out at the crease and the bottom.
BLADE_END_TOP_X, BLADE_END_BOTTOM_X, BLADE_END_RUN = 15.6, 16.5, .4
BLADE_END_DEPTH = 2.6
# Between these distances from the centre the mouth's lip turns up into the flanks.
LIP_LEVEL_X, LIP_END_X = 11.8, 18.0
# The bottom edge rises a little towards the wheel.
ARCH_RISE, ARCH_RISE_FROM_Y = .35, 141.0
# Stock faces wholly behind and below these lie under the spoiler's ends.
TAB_FRONT_Y, TAB_TOP_Z = 136.5, -16.5

# Side skirts.
SKIRT_BOTTOM_Z = -21.3
FOOT_FLARE = .22
# The wedge ahead of the rear wheel: (y, z) ends of its crease, its reach, and the sweep above it.
WEDGE_FRONT, WEDGE_REAR = (57.0, -20.4), (40.0, -15.9)
WEDGE_REACH, WEDGE_SWEEP, WEDGE_ROUNDING = 1.4, 4.2, .035

# Rear skirt.
REAR_SPACING = (.4, .26)
REAR_EDGE = Edge(radius=.1, clearance=.14)
REAR_SEAM_Z = -12.1
# (y, z) of the lower edge, from the arch round to the back of the car.
REAR_BOTTOM = [(14, -20.55), (8, -20.15), (0, -19.45), (-5, -19.0), (-8, -18.75), (-10, -18.7)]
# How far the lower edge has tucked in from the plan curve, by y.
REAR_TUCK = [(13, .1), (5, .45), (-4, .7), (-9, .75)]
# The cut-out over the tailpipe, on the car's right.
PIPE_X, PIPE_HALF_WIDTH, PIPE_RISE = 17.4, 2.3, 1.35
REAR_TAB_Y, REAR_TAB_TOP_Z = 9.5, -15.6


def crowded(center, reach, density):
    """A sheet coordinate that gives the lengths around +-center `density` times more points."""
    stations = np.arange(0, 90, .02)
    rate = 1 + (density - 1) * np.exp(-((stations - center) / reach) ** 2)
    sheet = np.concatenate([[0], np.cumsum((rate[1:] + rate[:-1]) / 2 * .02)])
    return (lambda s: np.sign(s) * np.interp(np.abs(s), stations, sheet),
            lambda u: np.sign(u) * np.interp(np.abs(u), sheet, stations))


def front_surface(plan, station):
    seam_z = relaxed(FRONT_SEAM, .1, 1.2)
    stations, points, offsets = skin_offsets('bumper-front', plan, lambda x: float(seam_z(x)[0]), FRONT_ARCH_Y, SKIN_DROPS)
    offsets[points[:, 0] < FLANK_START_X] = np.nan
    seat = seat_curve(stations, offsets, 1.0)
    shares, heights, blade, tuck = zip(*FLANK)
    # The top height varies along the car, so it is kept as the share of the way up to it.
    base = [-16.2 if z is None else z for z in heights]
    rising = [0] * (len(FLANK) - 1) + [1]
    flank, pulls = relaxed(list(zip(shares, base, blade, rising)), .001, .006), relaxed(list(zip(shares, tuck)), .001, .05)
    middle = relaxed(MIDDLE, .001, .02)
    reach, tucked = relaxed(BLADE_REACH, .1, 1.5), relaxed(FACE_TUCK, .1, 1.5)

    def surface(u, v):
        s, share = station(u), v / PROFILE_HEIGHT
        point, _ = plan(s)
        across = np.abs(point[:, 0])
        height, out, climb = flank(share).T
        pulled = pulls(share)[:, 0]
        raked = BLADE_END_BOTTOM_X + (BLADE_END_TOP_X - BLADE_END_BOTTOM_X) * np.clip(share / .2, 0, 1.6)
        ended = smoothstep((across - raked) / BLADE_END_RUN + .5)
        centre_z, centre_out = middle(share).T
        # Inboard of the blades the flank keeps its plain face down to the middle's bottom edge.
        height = np.where(share < .4, centre_z + (height - centre_z) * ended, height)
        height = height + climb * (seam_z(across)[:, 0] + 16.2)
        height = height + ARCH_RISE * smoothstep((ARCH_RISE_FROM_Y - point[:, 1]) / 8) * (1 - smoothstep(share / .4))
        offset = seat(s) - tucked(point[:, 1])[:, 0] * pulled + reach(point[:, 1])[:, 0] * out * ended
        turn = smoothstep((across - LIP_LEVEL_X) / (LIP_END_X - LIP_LEVEL_X))
        # Below the lip the face is one sweep; only the lip itself turns up at the mouth's ends.
        return lift(plan, s, centre_out + (offset - centre_out) * turn, centre_z + (height - centre_z) * turn, -1)
    return surface


def front_outline(plan, sheet):
    heights = np.linspace(-21.6, -13.7, 30)
    arch_z, arch_y = np.array(bumper_arch('bumper-front', np.arange(-20, -12.9, .5))).T
    arch_y = gaussian_smooth(arch_y, 1.5, False) + FRONT_EDGE.radius - ARCH_LAP
    end = [(float(sheet(station_at(plan, 1, np.interp(z, arch_z, arch_y)))), v)
           for z, v in zip(heights, np.linspace(0, PROFILE_HEIGHT, 30))]
    return rounded_loop([*end, *[(-u, v) for u, v in reversed(end)]], .06)


def close_blade_ends(collection, surface, sheet, plan, material):
    """Walls running back from the blades' raked ends, which are open shells otherwise."""
    shares = np.linspace(0, .24, 14)
    across = BLADE_END_BOTTOM_X + (BLADE_END_TOP_X - BLADE_END_BOTTOM_X) * shares / .2 + BLADE_END_RUN * .45
    sheets = np.array([float(sheet(station_at(plan, 0, x))) for x in across])
    for side in (1, -1):
        edge = surface(side * sheets, shares * PROFILE_HEIGHT)
        positions = np.vstack([edge, edge - (0, BLADE_END_DEPTH, 0)])
        faces = [(i, i + 1, 15 + i, 14 + i) for i in range(13)]
        inboard = -np.sign(edge[0, 0])
        if inboard < 0:
            faces = [face[::-1] for face in faces]
        normals = np.tile(np.array([inboard * .9, 0, -np.sqrt(1 - .81)]), (len(positions), 1))
        add_mesh(f"{collection.name}_BladeEnd{'R' if inboard < 0 else 'L'}", collection, positions, normals, faces, material)


def front_spoiler(collection, materials):
    plan = bumper_plan('bumper-front', PLAN_Z, 1, 132.5)
    sheet, station = crowded(station_at(plan, 0, (BLADE_END_TOP_X + BLADE_END_BOTTOM_X) / 2), 1.1, 7)
    surface, outline = front_surface(plan, station), front_outline(plan, sheet)
    clone_stock('bumper-front', collection)
    darken_mouth(collection, materials['backing'])
    drop_faces(collection, lambda corner: corner.y < TAB_FRONT_Y and corner.z < TAB_TOP_Z)
    panel(collection.name + '_Spoiler', collection, surface, outline, [], materials['paint'], FRONT_RETURN, 0, FRONT_SPACING, FRONT_EDGE)
    close_blade_ends(collection, surface, sheet, plan, materials['paint'])


def skirt_shape(side):
    (y0, z0), (y1, z1) = WEDGE_FRONT, WEDGE_REAR

    def shape(y, z):
        back = (y0 - y) / (y0 - y1)
        crease = z0 + (z1 - z0) * back
        reach = WEDGE_REACH * smoothstep(back / 1.05) * np.clip(back, 0, 1) ** .3
        # Above the crease the wedge sweeps up into the body; below it falls plumb.
        rise = (z - crease) / (WEDGE_SWEEP * np.clip(back, .15, 1))
        rise = np.minimum(np.logaddexp(0, rise / WEDGE_ROUNDING) * WEDGE_ROUNDING, 1)
        wedge = reach * (1 - rise) ** 2.4
        foot = FOOT_FLARE * smoothstep((PLUMB_Z - z) / (PLUMB_Z - SKIRT_BOTTOM_Z))
        return side(y, z) + SEAT + wedge + foot
    return shape


def side_skirts(collection, materials):
    add_skirts(collection, materials, skirt_shape, lambda y: np.full_like(np.asarray(y, dtype=float), SKIRT_BOTTOM_Z))


def rear_skirt(collection, materials):
    clone_stock('bumper-rear', collection)
    drop_faces(collection, lambda corner: corner.y > REAR_TAB_Y and corner.z < REAR_TAB_TOP_Z)
    plan = bumper_plan('bumper-rear', PLAN_Z, -1, 12.5)
    seat = seat_curve(*skin_offsets('bumper-rear', plan, lambda x: REAR_SEAM_Z, 12, SKIN_DROPS)[::2], 1.2)
    tuck, bottom = relaxed(REAR_TUCK, .1, 2), relaxed(REAR_BOTTOM, .1, 2)

    def surface(s, z):
        point, _ = plan(s)
        drop = np.clip((REAR_SEAM_Z - z) / 7, 0, 1.3)
        return lift(plan, s, seat(s) - tuck(point[:, 1])[:, 0] * drop ** 1.6, z, 1)

    arch_z, arch_y = np.array(bumper_arch('bumper-rear', np.arange(-18, -10.9, .5))[::1]).T
    arch_y = gaussian_smooth(arch_y, 1.5, False) + ARCH_LAP - REAR_EDGE.radius
    end = [(station_at(plan, 1, np.interp(z, arch_z, arch_y)), z) for z in np.linspace(REAR_BOTTOM[0][1], REAR_SEAM_Z, 30)]
    stations = np.linspace(-end[0][0], end[0][0], 260)[1:-1]
    points = plan(stations)[0]
    lower = bottom(points[:, 1])[:, 0]
    # The tailpipe leaves through a round-shouldered notch in the lower edge.
    beside = np.clip(np.abs(points[:, 0] - PIPE_X) / PIPE_HALF_WIDTH, 0, 1)
    lower = lower + PIPE_RISE * np.sqrt(1 - beside ** 2.6)
    outline = rounded_loop([*zip(stations, lower), *end, *[(-s, z) for s, z in reversed(end)]], .12)
    panel(collection.name + '_Skirt', collection, surface, outline, [], materials['paint'], 1.4, 0, REAR_SPACING, REAR_EDGE)


if __name__ == '__main__':
    build_nb_kit({
        ('ASpecNbFront', 'bumper-front'): front_spoiler,
        ('ASpecNbSkirts', 'skirts'): side_skirts,
        ('ASpecNbRear', 'bumper-rear'): rear_skirt,
    }, 'mazdaspeed-a-spec-nb')
