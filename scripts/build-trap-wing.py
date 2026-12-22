"""Create a TRAP inspired trunk wing for the NA: a flat plank on two legs, sharply pitched up.

blender -b --python-exit-code 1 --python scripts/build-trap-wing.py -- build/trap-wing

Measured from one rear three-quarter photo of three cars wearing it, with the camera fitted
to the first car's lamps. Its two sides gave each point twice, agreeing within .2 inch.
"""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from kit_panels import build_kit, smoothstep  # noqa: E402
from wing_parts import deck_height, loft, rounded_section, standing_leg  # noqa: E402

# The blade's section as (y, z): front edge, belly, then the thin rear edge. The top is one flat plane.
SECTION = np.array([(.42, 7.72), (.3, 7.62), (-1.05, 7.95), (-4.34, 11.08), (-4.24, 11.27)])
SECTION_SOFTNESS, SECTION_POINTS = .035, 72
# Half the span along the front edge; the ends are cut in towards the rear edge.
FRONT_HALF_SPAN, REAR_HALF_SPAN = 21.75, 20.75
SPAN_ROWS = 13

LEG_X, LEG_HALF_WIDTH = 11.3, .27
LEG_REAR_Y, LEG_FRONT_Y = -2.6, .72
# The rear edge stands upright to here, then sweeps back along the blade's underside.
SWEEP_START_Z, SWEEP_END_Z, SWEEP_BACK = 8.0, 10.75, 1.5
# Above the lid the front edge follows the blade's underside, this far inside it.
LEG_INSET = .1
# The leg widens as it runs into the blade, and a little where it stands on the lid.
TOP_FLARE, FOOT_FLARE = .3, .1
LEG_ROWS = 18


def blade(collection, material):
    ring = rounded_section(SECTION, SECTION_SOFTNESS, SECTION_POINTS)
    front_y, rear_y = SECTION[:, 0].max(), SECTION[:, 0].min()
    half_span = FRONT_HALF_SPAN + (REAR_HALF_SPAN - FRONT_HALF_SPAN) * (front_y - ring[:, 0]) / (front_y - rear_y)
    rings = np.array([np.column_stack([share * half_span, ring]) for share in np.linspace(-1, 1, SPAN_ROWS)])
    loft(collection.name + '_Blade', collection, rings, material)


def leg_sections(side, seat):
    under_y, under_z = SECTION[1:4].T
    sections = []
    for z in np.linspace(seat, SWEEP_END_Z, LEG_ROWS):
        swept = np.clip((z - SWEEP_START_Z) / (SWEEP_END_Z - SWEEP_START_Z), 0, 1)
        rear_y = LEG_REAR_Y - SWEEP_BACK * swept ** 1.6
        front_y = np.interp(z, [seat, *under_z], [LEG_FRONT_Y, *(under_y + LEG_INSET)])
        half = LEG_HALF_WIDTH + TOP_FLARE * swept ** 2 + FOOT_FLARE * (1 - smoothstep((z - seat) / .7))
        inner, outer = side * LEG_X - half, side * LEG_X + half
        sections.append(([(inner, rear_y), (outer, rear_y), (outer, front_y), (inner, front_y)], (z - seat) / (SWEEP_END_Z - seat)))
    return sections


def wing(collection, materials):
    deck = deck_height()
    seat = deck(LEG_X, (LEG_REAR_Y + LEG_FRONT_Y) / 2)
    heights = deck, lambda x, y: SWEEP_END_Z
    blade(collection, materials['paint'])
    for side, name in ((1, 'R'), (-1, 'L')):
        standing_leg(f'{collection.name}_Leg{name}', collection, materials['paint'], leg_sections(side, seat), heights, .07)


build_kit({('TrapWing', 'wing'): wing}, 'trap-wing', 'TRAP Inspired', 'scripts/build-trap-wing.py')
