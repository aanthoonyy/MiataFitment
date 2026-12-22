"""Create an RS Aizawa inspired front bumper and nose duct on the NA stock mounting surfaces.

blender -b --python-exit-code 1 --python scripts/build-rs-aizawa.py -- build/rs-aizawa

RS Aizawa (Japan) built this for its track Roadsters. Lines are read from a magazine photo of the
white circuit car and an owner day photo of the green shop car, whose stock fenders give the wheel arch.
The white car's splitter, its stays and its overfenders are other parts and are left out.
"""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from kit_panels import FRONT_TOP_Z, Edge, build_kit, bumper_plan, grille, resample, rounded_loop, smoothstep, sunk  # noqa: E402
from crease_panels import (  # noqa: E402
    Scoop, StockNose, along, bare_nose, both_sides, cut_from_stock, dimple, ellipse, lower_outline, moved_out, nose_skin, smooth_table, stations_of,
    stock_paint, tunnel,
)

# The skin as inches outside the stock plan curve, by station (rows) and height: upright, tucked in
# under the mouth, then a thin lip kicking out along the lower edge.
FACE_STATIONS = [0, 14, 22, 30, 36, 42]
FACE_HEIGHTS = [-20.0, -19.2, -18.8, -18.4, -17.7, -16.5, -15, -13, -11, -8.8, -8]
FACE = [
    [.35, .3, .05, -.35, -.55, -.5, -.3, -.05, .02, 0, 0],
    [.35, .3, .05, -.35, -.55, -.5, -.3, -.05, .02, 0, 0],
    [.3, .25, .0, -.35, -.5, -.42, -.25, -.05, .02, 0, 0],
    [.2, .15, -.05, -.3, -.4, -.35, -.22, -.05, 0, 0, 0],
    [.1, .05, -.08, -.2, -.28, -.25, -.16, -.05, 0, 0, 0],
    [.05, 0, -.05, -.12, -.18, -.16, -.1, -.03, 0, 0, 0],
]
FACE_SOFTNESS = (2.5, .25)
LOWER_EDGE = along([(0, -19.5), (14, -19.5), (24, -19.4), (32, -19.2), (42, -19.0)])
END_BOTTOM_Z = -19.0

# The mouth's dark edge: level under the brow, bowed below, with a painted scoop around its ends and floor.
MOUTH = [(0, -16.0), (5, -15.9), (9, -15.55), (11.8, -15.1), (13.8, -14.2), (14.6, -13.2), (14.5, -12.5), (13.9, -12.15), (0, -12.05)]
MOUTH_REACH = {'top': .16, 'end': 1.3, 'floor': 2.2}
MOUTH_FALL = {'top': 0, 'end': 1.7, 'floor': 2.3}
MOUTH_BACK = -6.0
# A round meshed duct in a soft hollow either side, and a slit below it that runs out inboard.
DUCT, DUCT_RADIUS, DUCT_BACK = (23.0, -14.85), 2.1, -4.2
HOLLOW, HOLLOW_RADII, HOLLOW_DEPTH = (22.2, -14.3), (5.2, 3.6), .75
SLIT, SLIT_HALF_WIDTH, SLIT_HALF_HEIGHT, SLIT_BACK = (22.6, -18.15), 2.4, .42, -3.0
TROUGH, TROUGH_RADII, TROUGH_DEPTH = (20.6, -18.2), (5.6, .95), .55
OPENING_EDGE = Edge(radius=.09, clearance=.1)

# The nose duct, let into the stock nose between the lamps: a floor sloping in from its foot up to a
# slot under a crisp upper edge. The patch is as large as it needs to be and joins the stock skin flush.
PATCH = [(-10.6, -7.25), (10.6, -7.25), (10.6, -3.45), (-10.6, -3.45)]
PATCH_OVERLAP, PATCH_FRONT_Y = .04, 140
NOSE_FOOT_Z, NOSE_SLOT_BOTTOM_Z, NOSE_SLOT_TOP_Z = -6.85, -4.85, -4.0
NOSE_HALF_WIDTH, NOSE_SIDE_BLEND, NOSE_DEPTH, NOSE_DARK_DEPTH = 9.45, .7, 1.65, 3.4
NOSE_SPACING, NOSE_COLUMNS = (.3, .13), [(0, 2.5), (8, 2.5), (8.8, .7), (10, .7), (60, 1)]


def mouth_loop():
    half = resample(np.array(MOUTH, dtype=float), .1)
    return rounded_loop([*half, *(half[-2:0:-1] * (-1, 1))], .22, .24)


def mouth_scoop(loop):
    def around(values):
        def at(z):
            floor = smoothstep((-13.7 - z) / 1.5)
            end = np.maximum(smoothstep((-12.1 - z) / .7), floor)
            return values['top'] + (values['end'] - values['top']) * end + (values['floor'] - values['end']) * floor
        return at
    return Scoop(loop, around(MOUTH_REACH), around(MOUTH_FALL))


def lower_skin(scoop):
    face = smooth_table(FACE_STATIONS, FACE_HEIGHTS, FACE, FACE_SOFTNESS)

    def offset(s, z):
        return (face(np.abs(s), z) - scoop(s, z) - HOLLOW_DEPTH * dimple(s, z, HOLLOW, HOLLOW_RADII)
                - TROUGH_DEPTH * dimple(s, z, TROUGH, TROUGH_RADII))
    return offset


def nose_duct(collection, plan, materials):
    cut_from_stock(collection, [PATCH], PATCH_FRONT_Y)
    stock = StockNose(plan).offset

    def offset(s, z):
        climb = np.clip((z - NOSE_FOOT_Z) / (NOSE_SLOT_BOTTOM_Z - NOSE_FOOT_Z), 0, None)
        floor = climb ** 2 / (climb + .12) * 1.12
        under_brow = 1 - smoothstep((z - NOSE_SLOT_BOTTOM_Z - .15) / (NOSE_SLOT_TOP_Z - NOSE_SLOT_BOTTOM_Z - .3))
        across = 1 - smoothstep((np.abs(s) - NOSE_HALF_WIDTH) / NOSE_SIDE_BLEND + .5)
        return stock(np.abs(s), z) - NOSE_DEPTH * floor * under_brow * across

    surface = moved_out(plan, offset)
    edge = resample(np.array([*PATCH, PATCH[0]], dtype=float), .3)[:-1]
    edge += np.sign(edge) * PATCH_OVERLAP * (np.abs(edge) >= (10.59, 0)) * (1, 0)
    outline = stations_of(moved_out(plan, lambda s, z: stock(np.abs(s), z)), edge)
    slot = rounded_loop([(-NOSE_HALF_WIDTH, NOSE_SLOT_BOTTOM_Z), (NOSE_HALF_WIDTH, NOSE_SLOT_BOTTOM_Z),
                         (NOSE_HALF_WIDTH, NOSE_SLOT_TOP_Z), (-NOSE_HALF_WIDTH, NOSE_SLOT_TOP_Z)], .1, .2)
    nose_skin(collection.name + '_NoseDuct', collection, surface, outline, [slot], stock_paint(collection), flush=np.ones(len(outline), dtype=bool),
              columns=NOSE_COLUMNS, spacing=NOSE_SPACING, edge=OPENING_EDGE)
    tunnel('NoseSlot', collection, surface, slot, lambda s, z: 0 * z + .05, moved_out(plan, lambda s, z: stock(np.abs(s), z) - NOSE_DARK_DEPTH),
           materials, OPENING_EDGE)


def front(collection, materials):
    bare_nose(collection, FRONT_TOP_Z)
    plan = bumper_plan('bumper-front', -9.5, 1, 132.5)
    mouth = mouth_loop()
    scoop = mouth_scoop(mouth)
    surface = moved_out(plan, lower_skin(scoop))
    ducts = both_sides(ellipse(DUCT, DUCT_RADIUS, DUCT_RADIUS))
    slits = both_sides(ellipse(SLIT, SLIT_HALF_WIDTH, SLIT_HALF_HEIGHT, power=3))
    nose_skin(collection.name + '_Bumper', collection, surface, lower_outline(plan, LOWER_EDGE, END_BOTTOM_Z), [mouth, *ducts, *slits],
              materials['paint'], rings=scoop.rings(), edge=OPENING_EDGE)

    def level(back):
        return moved_out(plan, lambda s, z: 0 * z + back)
    tunnel('Mouth', collection, surface, mouth, lambda s, z: 0 * z + .1, level(MOUTH_BACK), materials, OPENING_EDGE)
    for side, duct, slit in zip('RL', ducts, slits):
        tunnel('Duct' + side, collection, surface, duct, lambda s, z: 0 * z + .4, level(DUCT_BACK), materials, OPENING_EDGE)
        grille(f'{collection.name}_Duct{side}', collection, sunk(surface, -.45), duct, materials)
        tunnel('Slit' + side, collection, surface, slit, lambda s, z: 0 * z + .15, level(SLIT_BACK), materials, OPENING_EDGE)
    nose_duct(collection, plan, materials)


build_kit({('RSAizawaFront', 'bumper-front'): front}, 'rs-aizawa', 'Aizawa Inspired', 'scripts/build-rs-aizawa.py')
