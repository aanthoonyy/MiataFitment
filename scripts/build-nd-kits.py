"""Draw the ND's bolt-on kits: MS Aero, CS and GV inspired.

blender -b --python-exit-code 1 --python scripts/build-nd-kits.py -- public

Drawn by eye from the makers' and shops' photos, as add-ons over the stock panels; none of the three
publishes sizes, so how far each part drops and stands out is an estimate, good to about half an inch.
Exhaust cut-outs are left out, since the cars on the site have no exhaust.
"""
import sys
from pathlib import Path

import numpy as np
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from nd_panels import (GLOSS_BLACK, PAINT, BumperEdge, curve, mirrored, outwards, surfaces_tree, sweep,  # noqa: E402
                       write_part)

FRONT_ARCH_Y, REAR_ARCH_Y = 133.4, 12.2
FRONT_HEIGHTS, REAR_HEIGHTS = (-19.6, -19, -18.5, -20.2), (-15, -16, -17, -18, -19, -14)
# The stock rear bumper's painted lower edge, by distance from the middle: an arch over the plate.
REAR_EDGE = [(0, -15.2), (12, -15.3), (16, -15.8), (20, -17.3), (24, -19), (28, -19.8), (33, -19.9)]
# The sill between the wheel arches, and where its underside turns in.
SILL_REAR_Y, SILL_FRONT_Y, SILL_Z = 41.6, 104.6, -20.9
SILL_STATIONS = 80
SEAT = .06

front = BumperEdge('bumper-front', FRONT_ARCH_Y, FRONT_HEIGHTS)
rear = BumperEdge('bumper-rear', REAR_ARCH_Y, REAR_HEIGHTS)
side = surfaces_tree(['nd_render.glb', 'body/nd/skirts/stock.glb'], (PAINT,))
lid = surfaces_tree(['nd_render.glb'], (PAINT,))


def by_x(edge, rows):
    """A curve given by distance from the middle, read at each share of the way round the bumper."""
    return curve([(edge.at_x(x), value) for x, value in rows])(edge.share)


def round_bumper(edge, section, first=0, last=1, radius=.12):
    middle_y = 100 if edge is front else 20
    skins = sweep(edge.corners(section, first, last), radius)
    skins[0] = outwards(skins[0], lambda points: np.array([0, middle_y, points[:, 2].mean() + 2]))
    return mirrored([skins[0], skins[2]])


def ms_front():
    """A thin band across the middle that steps down outside the grille into deeper, scooped wings."""
    top = by_x(front, [(0, -19.7), (17, -19.6), (20, -19.5), (25, -19), (29, -18.2), (31.2, -16.8), (33, -14.6)])
    low = by_x(front, [(0, -21.1), (15, -21), (18, -21.1), (21, -21.9), (25, -21.8), (29, -21.5), (31.2, -21), (33, -20.4)])
    out = by_x(front, [(0, .55), (17, .55), (21, .95), (27, .95), (31, .6), (33, .3)])
    scoop = by_x(front, [(0, 0), (20, 0), (22, .5), (28, .5), (30, 0), (33, 0)])
    skin, depth = front.skin(top), low - top
    return {GLOSS_BLACK: round_bumper(front, [
        (skin - .3, top), (skin + SEAT + .1, top + .02), (np.maximum(out, skin + .2) - .1, top + depth * .35),
        (out - scoop, top + depth * .42), (out - scoop, top + depth * .62),
        (out + .05, top + depth * .7), (out, low), (out - 3, low + .1), (out - 3.2, low + 1.6)], radius=.08)}


def cs_front():
    """One even curve: an upright face with a flat blade under it, flicked up ahead of the tyre."""
    flick = by_x(front, [(0, 0), (28.5, 0), (31, .35), (33, 1.3)])
    top = np.full(len(front.share), -19.2) + flick * .8
    out = by_x(front, [(0, .4), (28, .4), (33, .45)])
    reach = by_x(front, [(0, 1.35), (24, 1.5), (30, 1.75), (33, 1.6)])
    skin = front.skin(top)
    return {GLOSS_BLACK: round_bumper(front, [
        (skin - .3, top), (skin + SEAT + .1, top), (out, top - .35), (out + .08, -21 + flick),
        (reach, -21.3 + flick), (reach, -21.65 + flick), (reach - 4, -21.7 + flick), (reach - 4.2, -20 + flick)])}


def gv_front():
    """A shallow W: a bowed middle, humps under the grille's corners and wings that flare to a point."""
    top = by_x(front, [(0, -19.8), (10, -19.5), (15, -18.9), (18, -18.9), (22, -18.9), (26, -18.5), (30, -17.6), (33, -16.2)])
    low = by_x(front, [(0, -21.8), (9, -21.5), (15.5, -21), (20, -21.5), (26, -22.1), (29, -21.9), (33, -20.9)])
    out = by_x(front, [(0, 1.25), (9, 1.05), (15.5, .75), (20, 1.2), (26.5, 1.9), (29.5, 1.5), (33, .5)])
    skin = front.skin(top)
    crease = top + (low - top) * .3
    return {PAINT: round_bumper(front, [
        (skin - .3, top), (skin + SEAT, top), (skin + .15 + out * .2, crease), (skin * .4 + out * .55, crease * .4 + low * .6),
        (out, low + .4), (out - .05, low), (out - 4, low + .1), (out - 4.2, low + 1.8)], radius=.1)}


def rear_edge(rise=0):
    return by_x(rear, REAR_EDGE) + rise


def ms_rear():
    """A flat-topped block across the middle whose shoulders fall to thin arms with upturned tips."""
    edge = rear_edge()
    top = by_x(rear, [(0, -14.3), (14.5, -14.4), (17, -15.2), (21, -17.2), (24, -18.5), (28, -19.1), (31, -18.8), (33, -17.6)])
    low = by_x(rear, [(0, -18.9), (15, -19), (20, -19.9), (24, -20.5), (28, -20.7), (31, -20.4), (33, -19.4)])
    out = by_x(rear, [(0, .75), (16, .7), (22, .6), (30, .65), (33, .4)])
    skin = rear.skin(np.maximum(top, edge + .3))
    return {GLOSS_BLACK: round_bumper(rear, [
        (skin - .3, top), (skin + SEAT + .15, top), (out + .1, top - .3), (out, low), (out - 3.5, low + .1),
        (out - 3.7, low + 1.2)])}


def blade_rear(reach, flick, material):
    """A thin blade following the bumper's lower arch."""
    top = rear_edge(.35) + flick
    skin = rear.skin(np.maximum(top, rear_edge(.35)))
    return {material: round_bumper(rear, [
        (skin - .3, top), (skin + SEAT + .1, top), (skin + .3, top - .4), (reach, top - .75), (reach, top - 1.05),
        (reach - 4, top - 1.15), (reach - 4.2, top - .3)], radius=.08)}


def cs_rear():
    return blade_rear(by_x(rear, [(0, .95), (18, 1.05), (26, 1.35), (30.5, 2.1), (33, 1.5)]),
                      by_x(rear, [(0, 0), (25, 0), (30, .35), (33, .9)]), GLOSS_BLACK)


def gv_rear():
    return blade_rear(by_x(rear, [(0, .7), (18, .75), (25, .9), (30, 1.25), (33, .9)]),
                      by_x(rear, [(0, 0), (33, 0)]), GLOSS_BLACK)


def skirt(top_rows, low_rows, section, radius=.1):
    """A skirt from arch to arch; section(skin, top, low) gives its corners as (x, z)."""
    y = np.linspace(SILL_REAR_Y, SILL_FRONT_Y, SILL_STATIONS)
    top, low = curve(top_rows)(y), curve(low_rows)(y)

    def skin(z):
        found = [side.ray_cast(Vector((60, a, max(b, SILL_Z + .2))), Vector((-1, 0, 0)), 35)[0] for a, b in zip(y, z)]
        depth = np.array([hit.x if hit else np.nan for hit in found])
        solid = ~np.isnan(depth)
        depth = np.interp(y, y[solid], depth[solid])
        # The door's shut lines are narrow, so the widest neighbour bridges them.
        depth = np.max([np.pad(depth, 2, 'edge')[k:len(y) + k] for k in range(5)], axis=0)
        for _ in range(6):
            depth[1:-1] = (depth[:-2] + 2 * depth[1:-1] + depth[2:]) / 4
        return depth
    corners = np.stack([np.c_[np.broadcast_to(x, y.shape), y, np.broadcast_to(z, y.shape)]
                        for x, z in section(skin, top, low, y)], axis=1)
    skins = sweep(corners, radius)
    skins[0] = outwards(skins[0], lambda points: np.c_[np.full(len(points), 20.), points[:, 1], np.full(len(points), -15.)])
    return mirrored(skins)


def ms_skirt():
    """A thin straight blade that swells into a square-ended kick at the rear wheel."""
    def section(skin, top, low, y):
        out = skin(np.full(len(y), SILL_Z)) + curve([(41, .85), (56, .6), (105, .55)])(y)
        upper = skin(top)
        return [(upper - .3, top), (upper + SEAT + .12, top), (np.maximum(out, upper + .25), top - .3),
                (out + .1, low), (out - 4, low + .1), (out - 4.2, low + .8)]
    return {GLOSS_BLACK: skirt([(41, -16.6), (46, -16.8), (51, -18.2), (56, -19.6), (62, -20.1), (105, -20.2)],
                               [(41, -21.5), (105, -21.5)], section)}


def cs_skirt():
    """A long flat blade standing out under the sill, with a small fin at its rear end."""
    def section(skin, top, low, y):
        sill, upper = skin(np.full(len(y), SILL_Z)), skin(top)
        reach = sill + curve([(41, 1.35), (52, 1.25), (98, 1.2), (105, .8)])(y)
        return [(upper - .3, top), (upper + SEAT + .1, top), (np.minimum(upper + .3, reach - .3), np.minimum(top - .15, low + .75)),
                (reach, low + .4), (reach, low), (reach - 5, low), (reach - 5.2, low + .8)]
    return {GLOSS_BLACK: skirt([(41, -18.4), (43.5, -18.8), (47, -20.3), (50, -20.4), (105, -20.4)],
                               [(41, -21.7), (105, -21.7)], section, .08)}


def gv_skirt():
    """The whole sill, leaning out towards the ground, with a tall point against the rear arch."""
    def section(skin, top, low, y):
        upper, sill = skin(top), skin(np.full(len(y), SILL_Z))
        lean = curve([(41, 1.1), (60, 1.05), (96, 1), (105, .65)])(y)
        shoulder = -18.9 + curve([(41, 1.6), (50, .3), (58, 0), (105, 0)])(y)
        kick = SEAT + curve([(41, .55), (47, .4), (55, 0), (105, 0)])(y)
        at_shoulder = np.maximum(skin(shoulder), sill) + lean * .45
        return [(upper - .3, top), (upper + kick, top), (at_shoulder - .1, shoulder), (sill + lean, low + .35),
                (sill + lean - .1, low), (sill + lean - 5, low + .1), (sill + lean - 5.2, low + 1.4)]
    return {PAINT: skirt([(41, -10.2), (43, -11.8), (46, -14.6), (50, -16.3), (56, -17.1), (105, -17.3)],
                         [(41, -22.2), (105, -22.2)], section)}


# Where the boot lid turns down at the tail, by distance from the middle.
LID_EDGE = [(0, -3.05), (6, -2.9), (10, -2.45), (14, -1.85), (17, -1), (19, -.2), (20.5, .7)]


def spoiler(half_width, base, height_rows, rearward_rows, crest):
    """A strip on the boot lid's rear edge, `base` inches deep where it meets the lid."""
    x = np.linspace(0, half_width, 60)
    y = curve(LID_EDGE)(x)

    def deck(at):
        found = [lid.ray_cast(Vector((a, b, 40)), Vector((0, 0, -1)), 60)[0].z for a, b in zip(x, at)]
        # The brake lamp stands proud of the lid in the middle; the lid itself is an even curve.
        beside = x > 6
        return np.polyval(np.polyfit(x[beside] ** 2, np.array(found)[beside], 2), x ** 2)
    height, rearward = curve(height_rows)(x), curve(rearward_rows)(x)
    start, foot = deck(y + base), deck(y + .5)
    points = [(y + base, start - .15), (y + base - .1, start + .06), (y + base * .35 - rearward * .3, foot + height * .45),
              (y - rearward + crest, foot + height), (y - rearward, foot + height), (y - rearward + .06, foot + height - .28),
              (y - .25, foot - .75), (y + .4, foot - 1.1)]
    skins = sweep(np.stack([np.c_[x, a, b] for a, b in points], axis=1), .1)
    skins[0] = outwards(skins[0], lambda found: np.c_[found[:, 0], np.interp(found[:, 0], x, y) + .8, np.interp(found[:, 0], x, foot) - .2])
    return mirrored([skins[0], skins[2]])


def ms_wing():
    """A low arched strip that tapers to its ends."""
    return {GLOSS_BLACK: spoiler(18.8, 2.4, [(0, 1.05), (11, .95), (16, .6), (18.8, .12)], [(0, .75), (12, .65), (18.8, .1)], .35)}


def gv_wing():
    """A tall slab with a level top edge and corners cut at an angle."""
    return {GLOSS_BLACK: spoiler(19.6, 3.6, [(0, 2.7), (12, 2.95), (16, 3.1), (17.2, 2.7), (19.6, .3)],
                                 [(0, 1.7), (15, 1.6), (17.2, 1.4), (19.6, .3)], .22)}


KITS = {
    'ms-aero': {'bumper-front': ms_front, 'bumper-rear': ms_rear, 'skirts': ms_skirt, 'wing': ms_wing},
    'charge-speed-nd': {'bumper-front': cs_front, 'bumper-rear': cs_rear, 'skirts': cs_skirt},
    'garage-vary-nd': {'bumper-front': gv_front, 'bumper-rear': gv_rear, 'skirts': gv_skirt, 'wing': gv_wing},
}

if __name__ == '__main__':
    output = Path(sys.argv[sys.argv.index('--') + 1])
    for value, slots in KITS.items():
        for slot, build in slots.items():
            write_part(slot, value, build(), output, stock=slot != 'wing')
