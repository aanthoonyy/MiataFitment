"""Create a front bumper inspired by the Garage Hundred One "Narrow" on the NA stock mounting surfaces.

blender -b --python-exit-code 1 --python scripts/build-hundred-one.py -- build/hundred-one

One very wide mouth falls in a smooth scoop to an opening along its top, and a dished brake duct
opens at each corner. Shapes are measured from Garage Hundred One's photos of the bare bumper and
of one car wearing it, by fitting each camera to the turn signals and the seam above the bumper.
"""
import math
import sys
from pathlib import Path

import bpy
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from kit_panels import FRONT_ARCH, FRONT_TOP_Z, build_kit, bumper_plan, clone_stock, gaussian_smooth, resample, smoothstep, station_at  # noqa: E402
from nose_panels import (  # noqa: E402
    ColumnSpacing, Funnel, arch_ends, dark_hole, eased, either_side, mirrored, moved_out, skin_outline, skin_panel, smooth_table,
)

SPACING = (.32, .2)
COLUMNS = [(0, 1.9), (17, 1.7), (21, 1), (34, 1), (37, 1.6), (80, 1.8)]
# Inches outside the stock plan curve, by distance round the nose (rows, centre to wheel arch)
# and height (columns). Below the ducts the lower lip stands proud of the face above it.
STATIONS = [0, 14, 20, 25, 30, 35, 42]
HEIGHTS = [-8, -8.8, -10, -12, -14, -16, -18, -19.6, -20.8, -22]
FACE = [
    [0, 0, 0, -.1, -.35, -.65, -.95, -1.1, -1.25, -1.75],
    [0, 0, 0, -.1, -.35, -.7, -1.0, -1.1, -1.25, -1.75],
    [0, 0, 0, -.12, -.4, -.85, -1.2, -1.15, -1.2, -1.7],
    [.05, .05, 0, -.15, -.5, -1.05, -1.5, -1.3, -1.15, -1.6],
    [.08, .08, 0, -.15, -.5, -1.05, -1.5, -1.3, -1.05, -1.45],
    [.03, .05, -.02, -.15, -.45, -.9, -1.25, -1.1, -.9, -1.25],
    [-.05, 0, 0, -.12, -.35, -.65, -.85, -.8, -.75, -1.0],
]
LOWER_EDGE = [(0, -22.1), (14, -22.1), (24, -21.9), (30, -21.6), (36, -21.2), (42, -20.9)]

# The mouth: its crest, by distance from the centreline and height, and the dark opening within.
MOUTH_HALF_WIDTH, MOUTH_TOP_Z, MOUTH_TIP_Z, MOUTH_LOW_Z, MOUTH_SHOULDER = 21.8, -11.4, -14.6, -20.2, 3.8
MOUTH_BOW = .84
OPENING_HALF_WIDTH, OPENING_TOP_Z, OPENING_TIP_Z, OPENING_LOW_Z, OPENING_SHOULDER = 18.8, -11.55, -13.2, -15.3, 2.2
MOUTH_DEPTH, MOUTH_TOP_DEPTH, MOUTH_BACK = 5.2, .3, 3

# The brake ducts: an oval dish, wide open outwards, round a hole towards its inner end.
DUCT_X, DUCT_Z, DUCT_HALF_WIDTH, DUCT_HALF_HEIGHT, DUCT_RISE = 26.0, -18.35, 4.8, 1.95, .12
HOLE_X, HOLE_Z, HOLE_HALF_WIDTH, HOLE_HALF_HEIGHT, HOLE_DEPTH, DUCT_BACK = 24.4, -18.4, 1.85, 1.25, 2.3, 2.6


def mouth_loop(station, half_width, top, tip, low, shoulder, count):
    """A flat top, rounded shoulders and one long bow beneath, with evenly spaced points."""
    turn = np.linspace(0, math.pi / 2, 200)
    bow = np.stack([half_width * np.sin(turn) ** MOUTH_BOW, tip - (tip - low) * np.cos(turn) ** MOUTH_BOW], axis=1)
    end = np.stack([half_width - shoulder * (1 - np.cos(turn)), tip + (top - tip) * np.sin(turn)], axis=1)
    half = np.vstack([bow, end[1:], [(0, top)]])
    half[:, 0] = station(half[:, 0])
    length = np.linalg.norm(np.diff(half, axis=0), axis=1).sum()
    half = resample(half, length / count)
    return np.vstack([half, (half * (-1, 1))[::-1][1:-1]])


def mouth(station):
    """The scoop from the crest in to the opening, deepest along the floor."""
    crest = mouth_loop(station, MOUTH_HALF_WIDTH, MOUTH_TOP_Z, MOUTH_TIP_Z, MOUTH_LOW_Z, MOUTH_SHOULDER, 170)
    edge = mouth_loop(station, OPENING_HALF_WIDTH, OPENING_TOP_Z, OPENING_TIP_Z, OPENING_LOW_Z, OPENING_SHOULDER, 170)
    depth = MOUTH_TOP_DEPTH + (MOUTH_DEPTH - MOUTH_TOP_DEPTH) * smoothstep((MOUTH_TOP_Z - crest[:, 1]) / 3.6)
    return Funnel(crest, edge, gaussian_smooth(depth, 4, True))


def duct(station):
    turn = np.linspace(0, 2 * math.pi, 90, endpoint=False)
    across, up = np.cos(turn), np.sin(turn)
    x = DUCT_X + DUCT_HALF_WIDTH * across
    crest = np.stack([station(x), DUCT_Z + DUCT_HALF_HEIGHT * up + DUCT_RISE * (x - DUCT_X)], axis=1)
    edge = np.stack([station(HOLE_X + HOLE_HALF_WIDTH * across), HOLE_Z + HOLE_HALF_HEIGHT * up], axis=1)
    return Funnel(crest, edge, np.full(len(turn), HOLE_DEPTH))


def front_bumper(collection, materials):
    """The stock nose with its turn signals. Like the real bumper, it has no side markers."""
    clone_stock('bumper-front', collection, FRONT_TOP_Z)
    for obj in [o for o in collection.objects if 'Lamp_Amber' in o.name]:
        bpy.data.objects.remove(obj)
    plan = bumper_plan('bumper-front', -9.5, 1, 132.5)
    skin = either_side(smooth_table(STATIONS, HEIGHTS, FACE))
    surface = moved_out(plan, skin, 1)
    across = np.linspace(0, 32, 65)
    stations = [station_at(plan, 0, x) for x in across]
    station = lambda x: np.interp(x, across, stations)

    lower = eased(*np.array(LOWER_EDGE).T, 2)
    ends = arch_ends(surface, FRONT_ARCH, np.linspace(-20.8, FRONT_TOP_Z, 30), (34, 46))
    reach = ends[0][0] - .4
    bottom = [(s, float(lower(abs(s)))) for s in np.linspace(-reach, reach, 120)]
    middle, side = mouth(station), duct(station)
    funnels = [('Mouth', middle, MOUTH_BACK), ('DuctL', side, DUCT_BACK), ('DuctR', side.mirrored(), DUCT_BACK)]
    skin_panel(collection.name + '_Bumper', collection, surface, skin_outline(ends, bottom), [], [f.crest for _, f, _ in funnels],
               ColumnSpacing(COLUMNS), materials['paint'], SPACING, 1.5)
    for name, funnel, back in funnels:
        rim = funnel.build(f'{collection.name}_{name}Scoop', collection, plan, skin, materials['paint'])
        deepest = float(funnel.depth.max())
        behind = moved_out(plan, lambda s, z: skin(s, 0 * z + funnel.edge[:, 1].mean()) - deepest - back, 1)
        dark_hole(name, collection, rim[::-1], behind, funnel.edge, .05, materials)


KIT = {('HundredOneFront', 'bumper-front'): front_bumper}
if __name__ == '__main__':
    build_kit(KIT, 'hundred-one', '101 Narrow Inspired', 'scripts/build-hundred-one.py')
