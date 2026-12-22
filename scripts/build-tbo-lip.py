"""Create a TBO inspired NA front lip over the stock front bumper.

blender -b --python-exit-code 1 --python scripts/build-tbo-lip.py -- build/tbo-lip

Read from TBO's own photos of the bare FRP lip and of a car wearing it: a deep flared
apron whose centre laps over the bottom of the stock mouth, and whose ends sweep up the
wheel arch in a narrowing strip behind the side markers.
"""
import sys
from pathlib import Path

import bmesh
import numpy as np
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from kit_panels import (  # noqa: E402
    FRONT_ARCH, build_kit, bumper_plan, clone_stock, gaussian_smooth, panel, reference, rounded_loop,
    smoothstep, station_at,
)

SPACING = (.6, .22)
BOTTOM_Z, END_BOTTOM_Z = -21.5, -21.15
TOP_Z = -9.0
FLANK_TOP_Z = -16.7
# The centre section laps over the mouth's lower edge between these limits.
TONGUE_TOP_Z, TONGUE_HALF_WIDTH = -15.95, 13.6
# The lip's upper edge leaves the tip at this y and eases onto the flank line.
SWEEP_TIP_Y, SWEEP_LENGTH, SWEEP_POWER = 133.2, 12.0, 4
# The apron falls almost straight from the stock bumper at the flank line. It gains this
# much projection by the bottom edge, most across the nose and least along the sides.
APRON_RISE_FRONT, APRON_RISE_SIDE = 1.5, -.35
# Beside the wheel it stands further off the stock tuck, so the end strip runs down straight.
SIDE_LIFT = .35
# The share of that gain held back for a gentle flare over the lower third.
FLARE_SHARE, FLARE_START = .28, .6
# How far outside its plan curve the stock bumper sits below the mouth, where the lip starts.
CENTER_START = -4.15
START_SMOOTHING = 2.4
# (z, inward distance): the upper edge curling over the mouth's lower lip.
LAP = [(-17.4, 0), (-17, .12), (-16.6, .6), (-16.3, 1.35), (-16, 2.5), (-15.6, 4.3)]
# Stock faces wholly behind and below these lie under the lip's ends.
TAB_FRONT_Y, TAB_TOP_Z = 136.5, -16.6
CONTACT_GAP = .14
# Blend width where the apron leaves the bumper, across the nose and along the sides.
BLEND_FRONT, BLEND_SIDE = .25, .5

SKIN_S_STEP, SKIN_Z_STEP = .25, .2
SKIN_LOW_Z, SKIN_HIGH_Z = -18.0, -8.6
SKIN_MISS = -9.0


def stock_skin(plan):
    """How far the stock bumper's face lies outside its plan curve, as offset(s, z)."""
    stock = reference(['Stock • bumper-front'])
    limit = station_at(plan, 1, 131.4)
    # One half only, so the lip stays symmetric.
    stations = np.arange(0, limit + SKIN_S_STEP, SKIN_S_STEP)
    heights = np.arange(SKIN_LOW_Z, SKIN_HIGH_Z + SKIN_Z_STEP / 2, SKIN_Z_STEP)
    points, normals = plan(stations)
    offsets = np.full((len(stations), len(heights)), np.nan)
    for i, (point, normal) in enumerate(zip(points, normals)):
        outward = Vector((normal[0], normal[1], 0))
        for j, z in enumerate(heights):
            origin = Vector((point[0], point[1], z)) + outward * 5
            hit, *_ = stock.ray_cast(origin, -outward, 5 - SKIN_MISS)
            if hit is not None:
                offsets[i, j] = 5 - (hit - origin).length
    # Carry the last surface on past the wheel arch first, then below the lower edge.
    for i in range(1, len(stations)):
        gaps = np.isnan(offsets[i])
        offsets[i, gaps] = offsets[i - 1, gaps]
    for j in range(len(heights) - 2, -1, -1):
        gaps = np.isnan(offsets[:, j])
        offsets[gaps, j] = offsets[gaps, j + 1]
    offsets = np.nan_to_num(offsets, nan=SKIN_MISS)
    # Widen before smoothing, so rounding the mouth's edge can't let it poke through.
    padded = np.pad(offsets, 1, 'edge')
    widest = np.max([padded[1 + a:len(stations) + 1 + a, 1 + b:len(heights) + 1 + b] for a in (-1, 0, 1) for b in (-1, 0, 1)], axis=0)
    smooth = gaussian_smooth(gaussian_smooth(widest, 1.6, False).T, 1.4, False).T

    def offset(s, z):
        row = np.clip(np.abs(s) / SKIN_S_STEP, 0, len(stations) - 1.001)
        column = np.clip((z - SKIN_LOW_Z) / SKIN_Z_STEP, 0, len(heights) - 1.001)
        i, j = row.astype(int), column.astype(int)
        a, b = row - i, column - j
        return ((1 - a) * (1 - b) * smooth[i, j] + a * (1 - b) * smooth[i + 1, j]
                + (1 - a) * b * smooth[i, j + 1] + a * b * smooth[i + 1, j + 1])
    return offset


def apron_start(plan, skin):
    """The apron's offset at the flank line, smoothed along the bumper, as start(s)."""
    stations = np.arange(0, station_at(plan, 1, 131.4), SKIN_S_STEP)
    across = plan(stations)[0][:, 0]
    resting = skin(stations, np.full(len(stations), FLANK_TOP_Z))
    # The stock face is missing at the mouth, so bridge it from the centre to the flank.
    center = 1 - smoothstep((across - TONGUE_HALF_WIDTH) / 3.5)
    offsets = resting + center * (CENTER_START - resting)
    mirrored = np.concatenate([offsets[:0:-1], offsets])
    smooth = gaussian_smooth(mirrored, START_SMOOTHING / SKIN_S_STEP, False)[len(offsets) - 1:]
    return lambda s: np.interp(np.abs(s), stations, smooth)


def lip_surface(plan):
    skin = stock_skin(plan)
    start = apron_start(plan, skin)
    lap_z, lap_depth = np.array(LAP).T
    lap_heights = np.arange(BOTTOM_Z - 1, lap_z[-1] + .05, .05)
    lap_curve = gaussian_smooth(np.interp(lap_heights, lap_z, lap_depth), 5, False)

    def surface(s, z):
        point, normal = plan(s)
        drop = (FLANK_TOP_Z - z) / (FLANK_TOP_Z - BOTTOM_Z)
        gain = (1 - FLARE_SHARE) * drop + FLARE_SHARE * smoothstep((drop - FLARE_START) / (1.15 - FLARE_START))
        facing = smoothstep(np.abs(normal[:, 1]) * 1.3 - .25)
        rise = APRON_RISE_SIDE + (APRON_RISE_FRONT - APRON_RISE_SIDE) * facing
        blend = BLEND_SIDE + (BLEND_FRONT - BLEND_SIDE) * facing
        lapping = 1 - smoothstep((np.abs(point[:, 0]) - TONGUE_HALF_WIDTH - 1) / 4)
        apron = start(s) + SIDE_LIFT * (1 - facing) + rise * gain - lapping * np.interp(z, lap_heights, lap_curve)
        # A smooth maximum: rest on the stock bumper, then leave it along the apron.
        offset = CONTACT_GAP + blend * np.logaddexp(skin(s, z) / blend, apron / blend)
        flat = point + normal * offset[:, None]
        return np.stack([-flat[:, 0], flat[:, 1], z], axis=1)
    return surface


def lip_outline(plan):
    arch_z, arch_y = zip(*FRONT_ARCH)
    end = [(station_at(plan, 1, np.interp(z, arch_z, arch_y)), z) for z in np.linspace(END_BOTTOM_Z, TOP_Z, 30)]
    # Steep beside the arch, then running out level along the flank.
    sweep = [(station_at(plan, 1, SWEEP_TIP_Y + SWEEP_LENGTH * t), FLANK_TOP_Z + (TOP_Z - FLANK_TOP_Z) * (1 - t) ** SWEEP_POWER)
             for t in np.linspace(0, 1, 40) ** 1.5]
    tongue = station_at(plan, 0, TONGUE_HALF_WIDTH)
    upper = [*end, *sweep, (tongue + .3, FLANK_TOP_Z), (tongue, TONGUE_TOP_Z)]
    reach = end[0][0]
    bottom = [(s, BOTTOM_Z + (END_BOTTOM_Z - BOTTOM_Z) * smoothstep((abs(s) - 18) / (reach - 18)))
              for s in np.linspace(-reach + 1, reach - 1, 60)]
    return rounded_loop([*bottom, *upper, *[(-s, z) for s, z in reversed(upper)]], .2)


def drop_hidden_tabs(collection):
    """Remove the stock bumper's lower rear tabs, which would show through the thinner lip."""
    for obj in collection.objects:
        bm = bmesh.new()
        bm.from_mesh(obj.data)
        hidden = [face for face in bm.faces if all(v.co.y < TAB_FRONT_Y and v.co.z < TAB_TOP_Z for v in face.verts)]
        bmesh.ops.delete(bm, geom=hidden, context='FACES')
        bm.to_mesh(obj.data)
        bm.free()


def front_lip(collection, materials):
    clone_stock('bumper-front', collection)
    drop_hidden_tabs(collection)
    plan = bumper_plan('bumper-front', -9.5, 1, 132.5)
    panel(collection.name + '_Lip', collection, lip_surface(plan), lip_outline(plan), [], materials['paint'], 1.2, 0, SPACING)


build_kit({('TboLip', 'bumper-front'): front_lip}, 'tbo-lip', 'TBO Front Lip Inspired', 'scripts/build-tbo-lip.py')
