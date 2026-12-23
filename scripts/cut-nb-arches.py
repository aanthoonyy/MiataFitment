"""Open up the NB's wheel arches for wide flares. The NB1 and NB2 share this shell, front fenders included.

python3 scripts/cut-nb-arches.py public

wheel_arches.py explains how. Safe to repeat; run it again whenever split-nb-body.py has written the shell.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from arch_curves import NB_FRONT_CUT, NB_REAR_CUT  # noqa: E402
from wheel_arches import Arch, cut_arches  # noqa: E402

# Smoothing left the painted inner walls slightly uneven, so they are told apart more loosely than the NA's.
WALL = {'wall_tolerance': .15, 'wall_standoff': .3, 'floor_y': -20.6}
FRONT = Arch(
    'front', NB_FRONT_CUT, centre=(-118.8, -11), inner_wall_x=21.6, **WALL,
    legs=([(-130, -5.9), (-130.8, -7.4), (-131.7, -9.5), (-132.6, -12.5), (-133.1, -15.5), (-133.3, -18), (-133.2, -20)],
          [(-105.6, -5.9), (-105.3, -7.4), (-105.8, -8.8), (-105.3, -10.8), (-104.6, -13.5), (-104.2, -16.5), (-104, -19), (-103.8, -20.4)]))
REAR = Arch(
    'rear', NB_REAR_CUT, centre=(-26.4, -11), inner_wall_x=22.03, **WALL,
    legs=([(-39.9, -4.6), (-39.6, -6.4), (-38.6, -7.7), (-39.3, -9.8), (-40, -13), (-40.3, -16), (-40.5, -19), (-40.3, -20.4)],
          [(-17.2, -4.6), (-16.2, -5.6), (-14.8, -7.2), (-13.4, -10), (-12.6, -13), (-12.2, -16), (-12.4, -19)]))

cut_arches(Path(sys.argv[1]), 'nb_render.glb', 'body/nb/arches', [FRONT, REAR])
