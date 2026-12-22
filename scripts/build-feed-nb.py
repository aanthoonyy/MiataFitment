"""Create the FEED AFFLUX inspired NB1 front spoiler.

blender -b --python-exit-code 1 --python scripts/build-feed-nb.py -- build/feed-nb/public

A half spoiler over the lower part of the stock bumper. Measured from two magazine photos of
FEED's white Type R car, with each photo's camera fitted to the stock lamps, badge and mouth.
Both photos look from the car's right front, so how far the skin stands out is estimated.
"""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from kit_panels import add_mesh, backing, surface_frame, triangulate  # noqa: E402
from nb_half_spoiler import EDGE, HalfSpoiler  # noqa: E402
from nb_panels import build_nb_kit  # noqa: E402
from nose_panels import dark_hole, rolled_rim  # noqa: E402

VALUE = 'feed'

# Slots as seen from the front, (x, z). The photographed car has the upper one on its right side only.
UPPER_SLOT = [(24.4, -16.45), (19.4, -16.5), (18.4, -17.0), (17.6, -17.85), (17.9, -18.15), (24.0, -18.1), (24.65, -17.3)]
LOWER_SLOT = [(24.4, -18.95), (18.4, -18.9), (17.0, -19.2), (15.9, -19.85), (16.6, -20.25), (18, -20.42), (24.0, -20.45), (24.65, -19.6)]
SLOT_DEPTH, SLOT_PAINTED = 2.0, .35
# The lower slot's floor ramps in from its inner tip as far as x, and is open behind that.
RAMP_START_X, RAMP_END_X, RAMP_DEPTH = 15.7, 21.6, 1.35


class Feed(HalfSpoiler):
    SEAM = [(0, -14.85), (17, -14.85), (23, -15.0), (25.8, -15.0), (27, -14.85), (28.1, -14.45), (29.1, -13.85), (29.9, -13.25), (30.7, -12.75), (31.6, -12.5), (32, -12.5)]
    BOTTOM = [(0, -20.85), (11.4, -20.95), (12.6, -21.15), (14.2, -21.65), (15.4, -21.8), (26, -21.9), (32, -21.85)]
    MOUTH = [(16.95, -14.85), (16.5, -15.3), (15.6, -16.0), (14.4, -16.6), (12.4, -17.2), (10, -17.6), (6, -17.85), (0, -17.95)]
    RIDGE = [(18.3, -13.6), (18.1, -14.8), (17.6, -16.2), (16.6, -17.4), (14.6, -18.3), (11, -18.8), (6, -19.05), (0, -19.1)]
    # How deep the shelf's inner edge lies, by distance from the middle.
    SHELF_DEPTH = [(0, 3.3), (10, 3.1), (13, 2.7), (15, 2.15), (16.2, 1.35), (17, 0.6)]
    HEIGHTS = (-12.5, -15.0, -17.0, -18.6, -19.9, -20.8, -21.9)
    STATIONS = (0, 17, 26, 32, 40)
    OFFSETS = (
        (-.2, -.1, .1, .45, .62, .5, .15),
        (-.9, -.5, .0, .42, .66, .56, .1),
        (-.7, -.3, .12, .46, .68, .56, .1),
        (-.3, -.05, .2, .44, .6, .48, .06),
        (.0, .12, .26, .4, .5, .4, .06),
    )
    ARCH_HOLLOW = .3


def scooped_slot(name, collection, skin, loop, materials):
    """A slot whose floor slopes in from its inner tip, with the open duct behind its outer half."""
    surface, behind = skin.surface, skin.behind(SLOT_DEPTH)
    rim = rolled_rim(surface, loop, EDGE)
    turned = loop[::-1]
    _, normals, _, _ = surface_frame(surface, turned)
    across = np.abs(surface(*turned.T)[:, 0])
    ramp = lambda x: RAMP_DEPTH * np.clip((x - RAMP_START_X) / (RAMP_END_X - RAMP_START_X), .06, 1.2) ** 1.4
    # The ramp ends in a rounded edge, above the duct.
    middle = loop[:, 1].mean()
    end = lambda z: RAMP_END_X - .9 * np.clip((z - middle) / .8, 0, 1) ** 2
    around = np.roll(np.arange(len(turned)), -1)
    tangent = np.roll(rim, -1, axis=0) - np.roll(rim, 1, axis=0)
    facing = np.cross(-normals, tangent)
    facing *= -1 if np.sum(facing * (rim - rim.mean(axis=0))) > 0 else 1
    facing /= np.linalg.norm(facing, axis=1, keepdims=True)
    on_ramp = across < end(turned[:, 1])
    painted = rim - normals * np.where(on_ramp, ramp(across), SLOT_PAINTED)[:, None]
    deep = behind(*turned.T)
    faces = [(i, len(rim) + i, len(rim) + around[i], around[i]) for i in range(len(rim))]
    for part, rings, chosen, material in (('Wall', (rim, painted), faces, materials['paint']),
                                          ('Tunnel', (painted, deep), [face for i, face in enumerate(faces) if not (on_ramp[i] and on_ramp[around[i]])], materials['backing'])):
        add_mesh(f'{collection.name}_{name}_{part}', collection, np.vstack(rings), np.vstack([facing, facing]), chosen, material)
    backing(f'{collection.name}_{name}', collection, behind, loop, 0, materials)

    def floor(s, z):
        on = surface(s, z)
        _, out, _, _ = surface_frame(surface, np.stack([s, z], axis=1))
        return on - out * (ramp(np.abs(on[:, 0])) + EDGE.radius)[:, None]
    first = next(i for i in range(len(turned)) if on_ramp[i] and not on_ramp[i - 1])
    shore = np.roll(turned, -first, axis=0)[:on_ramp.sum()]
    heights = np.linspace(shore[-1, 1], shore[0, 1], 14)[1:-1]
    stations = np.linspace(turned[:, 0].min(), turned[:, 0].max(), 800)
    edge = [(np.interp(end(z), *sorted_pair(np.abs(surface(stations, np.full_like(stations, z))[:, 0]), stations)), z) for z in heights]
    sheet, triangles = triangulate(np.vstack([shore, edge])[::-1], [], (.3, .2), .1)
    positions, out, _, _ = surface_frame(floor, sheet)
    add_mesh(f'{collection.name}_{name}_Ramp', collection, positions, out, triangles, materials['paint'])


def sorted_pair(keys, values):
    order = np.argsort(keys)
    return keys[order], values[order]


def front(collection, materials):
    skin = Feed()
    upper = skin.in_sheet(UPPER_SLOT, 1)
    lower = [skin.in_sheet(LOWER_SLOT, side) for side in (1, -1)]
    skin.build(collection, [upper, *lower], materials)
    dark_hole('UpperSlot', collection, rolled_rim(skin.surface, upper, EDGE), skin.behind(SLOT_DEPTH), upper, SLOT_PAINTED, materials)
    for name, loop in zip(('LowerSlotR', 'LowerSlotL'), lower):
        scooped_slot(name, collection, skin, loop, materials)


build_nb_kit({('FeedNb', 'bumper-front'): front}, VALUE)
