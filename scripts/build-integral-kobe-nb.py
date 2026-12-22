"""Create the Integral Kobe inspired NB1 front under spoiler, side steps and rear spoiler.

blender -b --python-exit-code 1 --python scripts/build-integral-kobe-nb.py -- public

Measured from a 1998 magazine feature on the shop's own car, a front and a rear three-quarter,
with each photo's camera fitted to the NB's lamps. All three pieces are add-ons with flowing,
crossing ridges. The car's loose riveted winglets are not part of the under spoiler.
"""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from nb_panels import build_nb_kit, bumper_arch  # noqa: E402
from nb_addons import (  # noqa: E402
    ARCH_LAP, PLUMB_Z, SEAT, SKIN_DROPS, add_skirts, darken_mouth, drop_faces, lift, relaxed, seat_curve, skin_offsets,
)
from kit_panels import Edge, bumper_plan, clone_stock, gaussian_smooth, panel, rounded_loop, smoothstep, station_at  # noqa: E402

PLAN_Z = -9.5

# Front. Every row below starts with the distance from the car's centre.
FRONT_SPACING = (.34, .14)
FRONT_EDGE = Edge(radius=.09, clearance=.1)
FRONT_RETURN = 1.6
PROFILE_HEIGHT = 8.0
FRONT_ARCH_Y = 133.4
# (x, z) of the edge against the stock bumper: under the mouth, then climbing to the wheel arch.
FRONT_SEAM = [(0, -18.7), (6, -18.68), (12, -18.45), (17, -18.05), (22, -17.0), (25, -16.2), (27.3, -15.2), (29.4, -14.0), (31.3, -13.4)]
# (x, z, offset from the plan curve) of the upper ridge, the front lip proper.
UPPER_RIDGE = [(0, -19.85, -.7), (5, -19.75, -.65), (10.4, -19.35, -.45), (18, -18.45, -.25), (24.4, -17.2, -.4), (31.3, -15.0, -.3)]
# The same for the lower one, a shelf that sweeps down from the arch and fades out under the nose.
LOWER_RIDGE = [(0, -20.5, -1.3), (5, -20.5, -1.2), (12.1, -20.42, -.25), (18.9, -20.15, .7), (23.3, -19.4, 1.05), (27.3, -17.7, .75), (29.4, -15.95, .25), (31.3, -14.6, -.02)]
# The same for the bottom edge.
FRONT_BOTTOM = [(0, -20.9, -1.8), (5, -20.9, -1.75), (12, -21.1, -1.0), (16.6, -21.35, -.3), (25, -22.1, -.15), (30.1, -21.9, -.4), (31.3, -21.0, -.42)]
# Shares of the profile at which the lines above are reached.
UNDER_SHARE, LOWER_SHARE, VALLEY_SHARE, UPPER_SHARE, SWEEP_SHARE = .3, .34, .52, .68, .84
# The channel between the ridges, and the distances out over which it opens into one sweep.
CHANNEL_DEPTH, CHANNEL_END, SWEEP_START = .5, 17.5, 28.0
TAB_FRONT_Y, TAB_TOP_Z = 136.5, -16.5

# Side steps, two blades that cross under the door: (y, crease z, reach).
REAR_BLADE = [(36, -19.2, 1.7), (40, -19.3, 1.75), (47, -19.45, 1.6), (57, -19.1, 1.1), (70, -18.55, .4), (79, -18.3, 0), (110, -18.3, 0)]
FRONT_BLADE = [(36, -16.6, 0), (63, -16.6, 0), (75.4, -18.2, .6), (87, -19.25, 1.15), (97, -19.45, 1.5), (103, -18.7, 1.5), (110, -18.0, 1.5)]
STEP_BOTTOM = [(36, -20.9), (40, -21.1), (50, -21.5), (71, -21.25), (89, -20.95), (104, -21.0), (110, -21.0)]
BLADE_SWEEP, BLADE_ROUNDING, BLADE_TUCK, BLADE_BLEND = 3.1, .04, .55, .06

# Rear. Rows start with the distance from the centre again.
REAR_SPACING = (.4, .2)
REAR_EDGE = Edge(radius=.1, clearance=.13)
REAR_SEAM_Z = -11.2
# (x, z where the lip starts to flare, z of the lower edge, flare).
REAR_LIP = [
    (0, -13.2, -15.8, .95), (14, -13.2, -15.8, .95), (20, -13.35, -15.85, 1.0), (24, -13.8, -16.3, 1.1), (27, -14.6, -17.5, 1.2),
    (29.4, -15.7, -19.1, 1.15), (31, -16.9, -20.3, .85), (32.4, -17.6, -20.8, .5),
]
# The stock bumper is cut off above the arched lower edge, leaving the dark underside open.
REAR_CUT_Z = -14.6


def rows(points, softness):
    """Curves through (x, values...) rows, mirrored so they run level through the centre."""
    points = [*points, *[(-x, *values) for x, *values in points if x]]
    return relaxed(points, .1, softness)


def front_surface(plan):
    seam, bottom = rows(FRONT_SEAM, .8), rows(FRONT_BOTTOM, .9)
    upper, lower = rows(UPPER_RIDGE, .9), rows(LOWER_RIDGE, .8)
    seat = seat_curve(*skin_offsets('bumper-front', plan, lambda x: float(seam(x)[0]), FRONT_ARCH_Y, SKIN_DROPS[:3])[::2], .8)
    shares = np.array([0, UNDER_SHARE, LOWER_SHARE, VALLEY_SHARE, UPPER_SHARE, SWEEP_SHARE, 1])

    # Weights that turn the seven lines into one smooth profile, sharpest at the two ridges.
    fine = np.arange(-.1, 1.1001, .001)
    hats = np.stack([np.interp(fine, shares, row) for row in np.eye(len(shares))], axis=1)
    hats[fine < 0] = hats[100] + (hats[101] - hats[100]) * (fine[fine < 0, None] / .001)
    hats[fine > 1] = hats[1100] + (hats[1100] - hats[1099]) * ((fine[fine > 1, None] - 1) / .001)
    crisp, soft = gaussian_smooth(hats, 9, False), gaussian_smooth(hats, 38, False)
    near = np.min(np.abs(fine[:, None] - np.array([LOWER_SHARE, UPPER_SHARE])), axis=1)
    blend = smoothstep(near / .09)[:, None]
    weights = crisp * (1 - blend) + soft * blend

    def surface(s, v):
        point, _ = plan(s)
        across = np.abs(point[:, 0])
        top_z, top = seam(across)[:, 0], seat(s)
        (low_z, low), (shelf_z, shelf), (lip_z, lip) = (line(across).T for line in (bottom, lower, upper))
        flank = smoothstep((across - CHANNEL_END) / (SWEEP_START - CHANNEL_END))
        mix = lambda nose, side: nose + (side - nose) * flank
        up = lambda share: shelf_z + (top_z - shelf_z) * share
        heights = [low_z, shelf_z - .3, shelf_z, mix((shelf_z + lip_z) / 2, up(.27)), mix(lip_z, up(.55)), mix((lip_z + top_z) / 2, up(.8)), top_z]
        offsets = [low, shelf - .1, shelf, mix((shelf + lip) / 2 - CHANNEL_DEPTH, top + (shelf - top) * .42), mix(lip, top + (shelf - top) * .13),
                   mix(top + (lip - top) * .4, top + (shelf - top) * .02), top]
        share = np.stack([np.interp(v / PROFILE_HEIGHT, fine, column) for column in weights.T])
        return lift(plan, s, np.sum(share * np.stack(offsets), axis=0), np.sum(share * np.stack(heights), axis=0), -1)
    return surface


def front_outline(plan):
    heights = np.linspace(-21.0, -13.4, 30)
    arch_z, arch_y = np.array(bumper_arch('bumper-front', np.arange(-20, -12.9, .5))).T
    arch_y = gaussian_smooth(arch_y, 1.5, False) + FRONT_EDGE.radius - ARCH_LAP
    end = [(station_at(plan, 1, np.interp(z, arch_z, arch_y)), v) for z, v in zip(heights, np.linspace(0, PROFILE_HEIGHT, 30))]
    return rounded_loop([*end, *[(-s, v) for s, v in reversed(end)]], .08)


def front_spoiler(collection, materials):
    plan = bumper_plan('bumper-front', PLAN_Z, 1, 132.5)
    surface, outline = front_surface(plan), front_outline(plan)
    clone_stock('bumper-front', collection)
    darken_mouth(collection, materials['backing'])
    drop_faces(collection, lambda corner: corner.y < TAB_FRONT_Y and corner.z < TAB_TOP_Z)
    panel(collection.name + '_Spoiler', collection, surface, outline, [], materials['paint'], FRONT_RETURN, 0, FRONT_SPACING, FRONT_EDGE)


def step_shape(side):
    lines = [relaxed(rows_, .1, 1.6) for rows_ in (REAR_BLADE, FRONT_BLADE)]
    bottom = relaxed(STEP_BOTTOM, .1, 2)

    def shape(y, z):
        reaches = []
        for line in lines:
            crease, reach = line(y).T
            # Above the crease a blade sweeps up into the body; below it falls and tucks in a little.
            rise = (z - crease) / BLADE_SWEEP
            above = np.minimum(np.logaddexp(0, rise / BLADE_ROUNDING) * BLADE_ROUNDING, 1)
            below = np.logaddexp(0, -rise / BLADE_ROUNDING) * BLADE_ROUNDING * BLADE_SWEEP / (crease - bottom(y)[:, 0])
            reaches.append(reach * ((1 - above) ** 2.2 - BLADE_TUCK * below / 1.6))
        blade = np.logaddexp(*[reach / BLADE_BLEND for reach in reaches]) * BLADE_BLEND
        return side(y, z) + SEAT + np.maximum(blade - BLADE_BLEND * np.log(2), 0)
    return shape


def side_steps(collection, materials):
    bottom = relaxed(STEP_BOTTOM, .1, 2)
    add_skirts(collection, materials, step_shape, lambda y: bottom(y)[..., 0])


def rear_spoiler(collection, materials):
    plan = bumper_plan('bumper-rear', PLAN_Z, -1, 12.5)
    seat = seat_curve(*skin_offsets('bumper-rear', plan, lambda x: REAR_SEAM_Z, 12, SKIN_DROPS)[::2], 1.2)
    lip = rows(REAR_LIP, 1.2)

    def surface(s, z):
        start, edge, flare = lip(np.abs(plan(s)[0][:, 0])).T
        down = np.logaddexp(0, (start - z) / (start - edge) / .08) * .08
        return lift(plan, s, seat(s) + flare * np.minimum(down, 1.2) ** 1.35, z, 1)

    arch_z, arch_y = np.array(bumper_arch('bumper-rear', np.arange(-18, -9.9, .5))).T
    arch_y = gaussian_smooth(arch_y, 1.5, False) + ARCH_LAP - REAR_EDGE.radius
    end = [(station_at(plan, 1, np.interp(z, arch_z, arch_y)), z) for z in np.linspace(REAR_LIP[-1][2], REAR_SEAM_Z, 30)]
    stations = np.linspace(-end[0][0], end[0][0], 260)[1:-1]
    lower = lip(np.abs(plan(stations)[0][:, 0]))[:, 1]
    outline = rounded_loop([*zip(stations, lower), *end, *[(-s, z) for s, z in reversed(end)]], .12)
    clone_stock('bumper-rear', collection, REAR_CUT_Z)
    panel(collection.name + '_Spoiler', collection, surface, outline, [], materials['paint'], 1.4, 0, REAR_SPACING, REAR_EDGE)


if __name__ == '__main__':
    build_nb_kit({
        ('IntegralKobeNbFront', 'bumper-front'): front_spoiler,
        ('IntegralKobeNbSteps', 'skirts'): side_steps,
        ('IntegralKobeNbRear', 'bumper-rear'): rear_spoiler,
    }, 'integral-kobe-nb')
