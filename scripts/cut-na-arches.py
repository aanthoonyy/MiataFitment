"""Open up the NA's wheel arches for wide flares: the stock front fenders' and the shell's rear ones.

python3 scripts/cut-na-arches.py public

wheel_arches.py explains how. Safe to repeat; run it again after exporting the .blend.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from arch_curves import FRONT_CUT, REAR_CUT  # noqa: E402
from wheel_arches import Arch, cut_arches  # noqa: E402

FRONT = Arch(
    'front', FRONT_CUT, centre=(-118.4, -10), inner_wall_x=20.963,
    legs=([(-129.6, -7.1), (-130.3, -7.7), (-131.8, -11.2), (-132.7, -14.5), (-132.9, -15.6)],
          [(-109.8, -5.7), (-107.6, -8.4), (-107, -9.5), (-106.2, -11.4), (-105.3, -14.8), (-104.9, -16.8),
           (-104.6, -18.8)]))
REAR = Arch(
    'rear', REAR_CUT, centre=(-26.6, -10), inner_wall_x=22.51,
    legs=([(-37, -5.7), (-37.7, -6.7), (-39.2, -10.4), (-39.9, -14), (-40.4, -18.8)],
          [(-17.4, -4.6), (-16.3, -5.1), (-15.1, -6.6), (-13.7, -8.9), (-12.5, -11.6), (-11.8, -14.5),
           (-11.7, -15.4)]))

public = Path(sys.argv[1])
cut_arches(public, 'body/na/fenders-front/stock.glb', 'body/na/arches', [FRONT])
cut_arches(public, 'na_render.glb', 'body/na/arches', [REAR])
