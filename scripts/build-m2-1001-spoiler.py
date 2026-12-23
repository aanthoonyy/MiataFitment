"""Create the M2 1001's low trunk spoiler for the NA: a thin strip that rises to a crisp lip along the lid's rear edge.

blender -b --python-exit-code 1 --python scripts/build-m2-1001-spoiler.py -- build/m2-1001-spoiler

M2's spec sheet for the 1001 lists Mazda's own "B type" spoiler. It is measured from a dealer's five
photos of one car, with a camera fitted to each from the lid's gaps, the lamps and the brake light.
The nose of the same car is scripts/build-m2-1001.py.
"""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from kit_panels import build_kit  # noqa: E402
from nose_panels import eased  # noqa: E402
from wing_parts import deck_height, loft, rounded_section  # noqa: E402

# Distance from the centreline, then the front edge's y, the lip's y and z, and where the rear face
# lands on the body, y and z. Past the lid's gap at 21 the front edge turns forward to a pointed tip.
STATIONS = np.array([
    (0, 1.35, -4.4, 7.9, -4.0, 5.85),
    (6, 1.6, -4.15, 7.78, -3.65, 5.75),
    (12, 2.15, -3.45, 7.45, -2.95, 5.4),
    (16, 2.6, -2.65, 7.05, -2.15, 5.1),
    (19, 2.95, -1.55, 6.65, -1.2, 4.8),
    (21, 3.2, -.35, 6.2, -.1, 4.62),
    (22.6, 3.7, .85, 5.78, .95, 4.6),
    (23.7, 4.05, 1.95, 5.48, 2.0, 4.65),
    (24.5, 4.2, 2.9, 5.25, 2.9, 4.7),
])
STATION_SOFTNESS, ROWS = .7, 90
# The top runs on from the lid and curls up towards the lip.
TOP_CURL, TOP_POINTS = 1.75, 14
LIP_THICKNESS, REAR_HOLLOW = .22, .12
# The front edge stands this proud of the lid, and of the quarter panel at the tips.
FRONT_STEP, TIP_STEP = .05, .22
# How far the hidden underside is let into the body.
UNDERSIDE_SINK = .3
SECTION_SOFTNESS, SECTION_POINTS = .06, 80
END_RADIUS, END_ROWS = .16, 5


def section(x, curves, deck):
    """The strip's ring at x, starting from its front edge."""
    front_y, lip_y, lip_z, rear_y, rear_z = (float(curve(x)) for curve in curves)
    step = np.interp(x, [20.5, 22.5], [FRONT_STEP, TIP_STEP])
    front_z = deck(x, front_y) + step
    share = np.linspace(0, 1, TOP_POINTS)
    # The curl starts along the lid's own slope, so the front edge shows no hollow.
    slope = (deck(x, front_y) - deck(x, front_y - 1)) * (front_y - lip_y)
    top = front_z - slope * share + (lip_z - front_z + slope) * share ** TOP_CURL
    crown = np.column_stack([front_y + (lip_y - front_y) * share, top])
    middle = ((lip_y + rear_y) / 2 + REAR_HOLLOW, (lip_z + rear_z) / 2)
    under_y = np.linspace(rear_y + .25, front_y, 8)
    under = np.column_stack([under_y, [min(deck(x, y), front_z) - UNDERSIDE_SINK for y in under_y]])
    corners = np.vstack([crown, (lip_y + .03, lip_z - LIP_THICKNESS), middle, (rear_y, rear_z), under])
    ring = rounded_section(corners, SECTION_SOFTNESS, SECTION_POINTS)
    return np.column_stack([np.full(len(ring), x), ring])


def spoiler(collection, materials):
    deck = deck_height()
    at = np.concatenate([-STATIONS[:0:-1, 0], STATIONS[:, 0]])
    curves = [eased(at, np.concatenate([column[:0:-1], column]), STATION_SOFTNESS) for column in STATIONS[:, 1:].T]
    half = [section(x, curves, deck) for x in STATIONS[-1, 0] * np.linspace(0, 1, ROWS) ** .8]
    last = half[-1]
    # The tips are rounded off by shrinking the last ring as it runs out.
    for turn in np.linspace(0, np.radians(80), END_ROWS)[1:]:
        half.append(last.mean(axis=0) + (last - last.mean(axis=0)) * (1, np.cos(turn), np.cos(turn)) + (END_RADIUS * np.sin(turn), 0, 0))
    half = np.array(half)
    loft(collection.name + '_Strip', collection, np.concatenate([half[:0:-1] * (-1, 1, 1), half]), materials['paint'])


build_kit({('M21001Spoiler', 'wing'): spoiler}, 'm2-1001-spoiler', 'M2 1001 Inspired', 'scripts/build-m2-1001-spoiler.py')
