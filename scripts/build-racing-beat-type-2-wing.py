"""Create a Racing Beat Type II inspired rear wing for the NA: one crescent blade that comes down onto the body at its ends.

blender -b --python-exit-code 1 --python scripts/build-racing-beat-type-2-wing.py -- build/racing-beat-type-2-wing

Racing Beat's part 57102 is the NB wing adapted to the 1990-97 car. It is measured from the maker's
photo of one on an NA, with the camera fitted to the car's lamps, and its side view on an NB gave
the end's profile. The wing covers no lamp: the third brake light stays in the lid below it.
"""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from kit_panels import build_kit, smoothstep  # noqa: E402
from nose_panels import eased  # noqa: E402
from wing_parts import deck_height, loft, rounded_section, standing_leg  # noqa: E402

# The blade's section at stations from the middle out to the end, as five (x, y, z) corners: the
# rear edge's top and bottom, the belly, then the front edge's bottom and top. The ends sweep
# forward and the belly drops there, so each end becomes a fin that runs down onto the body.
BLADE = [
    [(0, -5.3, 10.7), (0, -5.15, 10.2), (0, -2.0, 9.55), (0, 1.5, 9.15), (0, 1.9, 9.65)],
    [(8, -4.9, 10.7), (8, -4.75, 10.2), (8, -1.6, 9.45), (8, 2.0, 9.0), (8, 2.4, 9.6)],
    [(14, -4.1, 10.4), (14, -3.95, 9.9), (14, -.7, 8.9), (14, 3.1, 8.35), (14, 3.6, 9.4)],
    [(18, -2.9, 9.75), (18, -2.75, 9.25), (17.7, .2, 8.3), (17.3, 4.5, 8.0), (17.3, 5.0, 9.0)],
    [(20, -2.05, 9.25), (20, -1.9, 8.7), (19.6, .8, 7.75), (19, 5.6, 7.6), (19, 6.0, 8.4)],
    [(21.3, -1.45, 8.95), (21.3, -1.3, 8.15), (20.9, 1.1, 6.75), (20, 6.4, 6.75), (20, 6.7, 7.75)],
    [(22.7, -.5, 8.6), (22.7, -.35, 7.2), (22.3, 1.4, 6.3), (20.8, 7.2, 6.3), (20.8, 7.4, 7.05)],
    [(24.0, .55, 8.0), (24.0, .65, 6.35), (23.6, 1.9, 6.15), (21.4, 7.7, 6.15), (21.4, 7.85, 6.5)],
]
STATION_SOFTNESS, SECTION_SOFTNESS = .8, .07
BLADE_ROWS, SECTION_POINTS = 64, 72
# The outer face is rounded off over this radius.
END_RADIUS, END_ROWS = .12, 5

# Plans of the pieces that carry the blade, as (x, y) corners on the lid: the slim feet toe outwards,
# and the fin's root carries its front half. Behind the root the body falls away and leaves a gap, as
# it does in the photo: the wing's ends were shaped for the NB.
FOOT = np.array([(9.3, -2.45), (10.6, -2.65), (13.9, 3.0), (13.2, 3.25)])
FOOT_SOFTNESS, FOOT_ROWS = .22, 20
# The feet widen inboard as they run into the blade.
FOOT_FLARE = np.array([(-1.3, -.25), (.35, -.25), (.35, .15), (-1.0, .15)])
ROOT = np.array([(20.75, 3.5), (22.6, 3.6), (21.35, 7.45), (20.7, 7.2)])
ROOT_FLARE = np.array([(0, -.3), (.3, -.3), (.05, .1), (0, 0)])
ROOT_SOFTNESS, ROOT_ROWS = .16, 8
# How far the feet and roots run up inside the blade.
BLADE_SINK = .2


def blade_corners():
    """The five corners at a station, running smoothly from the middle to the end."""
    table = np.array(BLADE)
    stations = table[:, 0, 0]
    mirrored = np.concatenate([(table * (-1, 1, 1))[:0:-1], table])
    along = np.concatenate([-stations[:0:-1], stations])
    curves = [eased(along, column, STATION_SOFTNESS) for column in mirrored.reshape(len(along), -1).T]
    return lambda station: np.array([curve(station) for curve in curves]).reshape(-1, 3)


def ring(corners):
    """The rounded section, worked out in (y, z) and laid back over the sweep in x."""
    section = rounded_section(corners[:, 1:], SECTION_SOFTNESS, SECTION_POINTS)
    rear, front = (corners[0] + corners[1]) / 2, (corners[3] + corners[4]) / 2
    forward = (section[:, 0] - rear[1]) / (front[1] - rear[1])
    return np.column_stack([rear[0] + (front[0] - rear[0]) * forward, section])


def rounded_end(last):
    """Rows that turn the blade's outer face in over a small radius."""
    outwards = np.array([1.0, .35, 0]) / np.hypot(1, .35)
    around = np.roll(last, -1, axis=0) - np.roll(last, 1, axis=0)
    inwards = np.cross(around, outwards)
    inwards /= np.linalg.norm(inwards, axis=1, keepdims=True)
    inwards *= np.sign(np.sum(inwards * (last.mean(axis=0) - last)))
    return [last + END_RADIUS * (np.sin(turn) * outwards + (1 - np.cos(turn)) * inwards)
            for turn in np.linspace(0, np.pi / 2, END_ROWS)[1:]]


def underside(corners_at):
    """Height of the blade's belly, read off the straight lines between its lower corners."""
    stations = np.linspace(0, BLADE[-1][0][0], 200)
    lower = np.array([corners_at(station)[1:4] for station in stations])

    def height(x, y):
        rows = [[np.interp(abs(x), lower[:, k, 0], lower[:, k, axis]) for axis in (1, 2)] for k in range(3)]
        return float(np.interp(y, *np.array(rows).T))
    return height


def wing(collection, materials):
    deck, corners_at = deck_height(), blade_corners()
    end = BLADE[-1][0][0]
    half = [ring(corners_at(station)) for station in end * np.linspace(0, 1, BLADE_ROWS) ** .8]
    half = np.array(half + rounded_end(half[-1]))
    loft(collection.name + '_Blade', collection, np.concatenate([half[:0:-1] * (-1, 1, 1), half]), materials['paint'])

    belly = underside(corners_at)
    heights = deck, lambda x, y: belly(x, y) + BLADE_SINK
    pieces = ('Foot', FOOT, FOOT_FLARE, FOOT_ROWS, FOOT_SOFTNESS), ('Root', ROOT, ROOT_FLARE, ROOT_ROWS, ROOT_SOFTNESS)
    for name, plan, flare, rows, softness in pieces:
        for side, letter in ((1, 'R'), (-1, 'L')):
            sections = [((plan + flare * smoothstep((share - .2) / .8) ** 1.5) * (side, 1), share) for share in np.linspace(0, 1, rows)]
            standing_leg(f'{collection.name}_{name}{letter}', collection, materials['paint'], sections, heights, softness)


build_kit({('RacingBeatType2Wing', 'wing'): wing}, 'racing-beat-type-2', 'Racing Beat Type II Inspired', 'scripts/build-racing-beat-type-2-wing.py')
