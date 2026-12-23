"""Build Mazdaspeed N2 style bolt-on flares for the NA, front and rear.

python3 scripts/build-n2-flares.py public

The outlines were read from a pure side photo of a silver car with black flares, scaled by its wheelbase
and lined up on the body's moldings; the section comes from close-ups of the edge and of the loose parts.
Run it after cut-na-arches.py: the arches are cut inside these outlines.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from flare_panels import Flare, build_flare, stock_body_side  # noqa: E402

# From the foot on the front bumper's corner, over the wheel, to the foot on the sill.
FRONT = Flare(
    body_edge=[(-134.2, -16.4), (-134.8, -12.6), (-134.9, -8.6), (-134.4, -4.8), (-133.2, -1.7), (-131, .4),
               (-128, 1.65),
               (-124, 2.6), (-120, 3.25), (-116.5, 3.5), (-113.4, 3.1), (-110.4, 1.6), (-107.9, -.8), (-105.7, -4.1),
               (-103.9, -7.7), (-102.4, -11.6), (-100.8, -16.6)],
    wheel_edge=[(-131.4, -16.6), (-131.6, -12.2), (-131, -8.2), (-129.9, -4.9), (-127.2, -2.1), (-123.5, -.9),
                (-120.2, -.55), (-116.4, -1), (-113.1, -2.6), (-110, -5.3), (-107.3, -9.4), (-105.4, -13.6),
                (-104.3, -16.6)],
    reach=[(0, 32.3), (.1, 34), (.2, 35.5), (.32, 36.1), (.5, 36.15), (.72, 36.1), (.86, 35.4), (1, 33.7)],
    bolts=6)
# From the foot behind the door gap, over the wheel, to the foot on the rear bumper's corner.
REAR = Flare(
    body_edge=[(-47.4, -16.4), (-46.1, -12.2), (-44.6, -8.2), (-42.6, -4.5), (-38.8, .4), (-34.6, 3.6), (-30.8, 4.9),
               (-27.2, 5.3), (-24.2, 5.25), (-20.8, 4.7), (-17.4, 3.6), (-14, 1.9), (-11.2, -.4), (-8.9, -3.3),
               (-7.6, -6.2), (-7, -9.6), (-7.2, -13), (-7.9, -16.3)],
    wheel_edge=[(-40.6, -16.6), (-40.1, -12.4), (-38.7, -8.8), (-36.9, -5.8), (-34.5, -3.3), (-31.1, -1), (-27.1, .1),
                (-24.4, .2), (-21, -.3), (-17.7, -1.8), (-15.6, -4.3), (-14.2, -7.2), (-12.8, -10.4), (-12, -13.8),
                (-11.9, -16.9)],
    reach=[(0, 33.4), (.12, 35), (.26, 36.1), (.5, 36.2), (.7, 36.1), (.82, 35.4), (.92, 34.2), (1, 33)],
    bolts=6)
AXLES = (('front', FRONT, (-140, -20), (-96, 7)), ('rear', REAR, (-52, -20), (-2, 7)))


def main(public):
    for axle, flare, low, high in AXLES:
        sheets = build_flare(flare, stock_body_side(public, low, high))
        sheets.write(public / f'body/na/flares-{axle}/n2.glb', f'Miata_Aero_N2{axle.capitalize()}Flare')


main(Path(sys.argv[1]))
