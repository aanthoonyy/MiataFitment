"""Create a Goda Bankin inspired front bumper on the NA stock mounting surfaces.

blender -b --python-exit-code 1 --python scripts/build-goda.py -- build/goda

Goda Bankin (Okaya, Japan) sold this bumper from about 2003. Lines are read from three photos of
two cars whose cameras were fitted to the stock lamps and body seams.
"""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from kit_panels import build_kit, bumper_plan, rounded_loop  # noqa: E402
from crease_panels import along, bare_nose, both_sides, crease_line, ellipse, lower_outline, moved_out, nose_skin, tunnel  # noqa: E402
from skirt_panels import section  # noqa: E402

# The face stands upright below the groove, as (station, offset at the crease).
FACE = along([(0, -.15), (16, -.15), (24, -.2), (32, -.12), (42, 0)], 2)
FACE_TOP_Z = -8.0
# The blade: a crease in the face, a hollow shelf out to a crisp crest, then an upright lip.
# It falls from the end of the stock groove at the wheel arch and runs level under the mouth.
CREASE_Z = along([(0, -19.75), (14, -19.7), (20, -19.35), (25, -18.75), (29, -17.65), (32.5, -15.9), (35.5, -13.4), (38, -11.1), (40.5, -9.3), (43, -8.0)], .8)
CREST_Z = along([(0, -20.75), (5, -20.35), (14, -20.05), (20, -20.05), (26, -19.7), (30, -18.55), (33, -16.6), (35.5, -14.3), (38, -11.9), (40.5, -10.0), (43, -8.7)], .8)
BLADE_REACH = along([(0, 1.9), (10, 2.3), (18, 2.7), (26, 2.75), (31, 2.45), (35, 1.75), (38.5, .85), (41, .22), (44, .1)], 1.5)
LIP_TUCK = along([(0, .3), (30, .3), (36, .15), (42, .1)])
LOWER_EDGE = along([(0, -22.0), (12, -21.95), (24, -22.1), (32, -22.4), (42, -22.5)])
END_BOTTOM_Z = -22.5
SHELF_RADII = (.45, .16)
CREASE_REACH = 40.0
MOUTH = [(-13.2, -19.5), (13.2, -19.5), (14.6, -12.85), (-14.6, -12.85)]
MOUTH_CORNER_SOFTNESS = .3
MOUTH_BACK, MOUTH_FLOOR_DEPTH, MOUTH_WALL_DEPTH, MOUTH_TOP_DEPTH = -6.5, 5.2, 3.6, .5
HOLE, HOLE_RADIUS, HOLE_WALL, HOLE_BACK = (19.95, -15.3), 2.1, 1.2, -4.0


def nose_offset(s, z):
    crease, crest = CREASE_Z(s), CREST_Z(s)
    face, reach = FACE(s), BLADE_REACH(s)
    return section(z, [(FACE_TOP_Z + 0 * z, 0 * z), (crease, face), (crest, face + reach), (END_BOTTOM_Z + 0 * z, face + reach - LIP_TUCK(s))], SHELF_RADII)


def mouth_wall_depth(s, z):
    low = np.clip((-18.6 - z) / .6, 0, 1)
    high = np.clip((z + 13.6) / .5, 0, 1)
    return MOUTH_WALL_DEPTH + (MOUTH_FLOOR_DEPTH - MOUTH_WALL_DEPTH) * low + (MOUTH_TOP_DEPTH - MOUTH_WALL_DEPTH) * high


def front(collection, materials):
    bare_nose(collection)
    plan = bumper_plan('bumper-front', -9.5, 1, 132.5)
    surface = moved_out(plan, nose_offset)
    mouth = rounded_loop(MOUTH, MOUTH_CORNER_SOFTNESS, .22)
    holes = both_sides(ellipse(HOLE, HOLE_RADIUS, HOLE_RADIUS))
    outline = lower_outline(plan, LOWER_EDGE, END_BOTTOM_Z)
    nose_skin(collection.name + '_Bumper', collection, surface, outline, [mouth, *holes], materials['paint'],
              creases=[crease_line(CREST_Z, CREASE_REACH), crease_line(CREASE_Z, CREASE_REACH)])
    tunnel('Mouth', collection, surface, mouth, mouth_wall_depth, moved_out(plan, lambda s, z: 0 * z + MOUTH_BACK), materials)
    for side, hole in zip('RL', holes):
        tunnel('Hole' + side, collection, surface, hole, lambda s, z: 0 * z + HOLE_WALL, moved_out(plan, lambda s, z: 0 * z + HOLE_BACK), materials)


build_kit({('GodaFront', 'bumper-front'): front}, 'goda', 'Goda Inspired', 'scripts/build-goda.py')
