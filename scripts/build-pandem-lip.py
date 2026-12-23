"""Create a Rocket Bunny / Pandem V1 inspired front lip over the lower half of the NA's stock bumper.

blender -b --python-exit-code 1 --python scripts/build-pandem-lip.py -- build/pandem-lip

TRA Kyoto's lip is riveted on under the stock mouth. Its strap falls straight from the seam to a
blade, and its ends climb behind the side markers and kick out to the front overfenders. It is
measured from the sellers' photos of one car, with five cameras fitted to the stock lamps, side
markers, door gaps and moldings.
"""
import sys
from pathlib import Path

import bmesh
import numpy as np
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from kit_panels import build_kit, bumper_plan, clone_stock, gaussian_smooth, reference, smoothstep  # noqa: E402
from nose_panels import eased  # noqa: E402
from riveted_panels import bolts, rounded_corners, steel, swept_skin  # noqa: E402

# Everything is listed by station, the distance round the bumper from its middle. The seam's height:
SEAM = [(0, -17.6), (4.2, -17.55), (8.5, -17.4), (13.6, -17.0), (18.4, -16.45), (24, -15.8), (30, -15.05), (33, -14.3),
        (34.9, -13.4), (36.8, -12.1), (37.8, -11.0), (38.7, -9.95), (39.4, -9.45), (40.1, -9.3), (40.6, -9.45), (41.05, -9.95)]
# The blade's lower edge: how far it stands outside the bumper's plan curve, and its height.
BLADE = [(0, -2.95, -19.85), (6, -3.0, -19.88), (12, -2.95, -19.95), (18, -2.2, -20.0), (23.8, -1.55, -20.08), (28.4, 0, -20.18),
         (32.2, .95, -20.3), (35.9, 1.45, -20.42), (38.8, 1.5, -20.58), (41, 1.45, -20.7)]
BLADE_THICKNESS, BLADE_RAKE = [(0, .62), (18, .68), (30, .8), (41, .9)], .1
# Where the strap turns out into the blade, and how softly.
FOLD, FOLD_RADIUS, END_FOLD_RADIUS = [(0, -18.62), (18, -18.5), (30, -18.3), (41, -18.1)], .8, 2.2
# The strap falls straighter than the bumper: inches it draws in per inch of drop.
STRAP_TUCK = .12
# The ends stand off the bumper by the time they reach the arch, as (height, distance outside the plan curve).
END_STRAP = [(-9.4, .12), (-11, .3), (-13, .5), (-15, .6), (-16.6, .62), (-18, .7)]
END_START, END_FULL = 32.5, 40
# The arch edge leans, as (height, station).
END_EDGE = [(-9.4, 40.25), (-12, 40.0), (-14.4, 39.8), (-16.5, 39.8), (-18.2, 40.05), (-19.3, 40.45), (-20.7, 40.95)]
LEAN_START = 34

SHEET, SOFTNESS = .1, 1.1
STRAP_POINTS, STATIONS = 16, 108
UNDERSIDE_DEPTH = 3.2
# The arch edge returns into the car as far as this distance from its middle.
END_RETURN_X = 29.6
EDGE_RADIUS = .05
BOLTS = [(3.6, -18.12), (11.5, -18.02), (19.3, -17.4), (27.5, -16.2), (35, -14.9), (39.5, -10.35)]
# Stock faces wholly behind and below these lie under the lip's ends.
TAB_FRONT_Y, TAB_TOP_Z = 136.5, -16.6

SKIN_STATIONS, SKIN_HEIGHTS = np.arange(0, 42, .25), np.arange(-19, -8.8, .15)
SKIN_LIMIT = -6


def stock_skin(plan):
    """How far the stock bumper's face lies outside its plan curve, as offset(station, z)."""
    stock = reference(['Stock • bumper-front'])
    offsets = np.full((len(SKIN_STATIONS), len(SKIN_HEIGHTS)), np.nan)
    for i, (point, normal) in enumerate(zip(*plan(SKIN_STATIONS))):
        outward = Vector((normal[0], normal[1], 0))
        for j, z in enumerate(SKIN_HEIGHTS):
            start = Vector((point[0], point[1], z)) + outward * 5
            hit, *_ = stock.ray_cast(start, -outward, 5 - SKIN_LIMIT)
            if hit is not None:
                offsets[i, j] = 5 - (hit - start).length
    # Past the arch and below the lower edge the last surface carries on.
    for i in range(1, len(offsets)):
        gaps = np.isnan(offsets[i])
        offsets[i, gaps] = offsets[i - 1, gaps]
    for j in range(offsets.shape[1] - 2, -1, -1):
        gaps = np.isnan(offsets[:, j])
        offsets[gaps, j] = offsets[gaps, j + 1]
    offsets = np.nan_to_num(offsets, nan=SKIN_LIMIT)
    offsets = gaussian_smooth(gaussian_smooth(offsets, 1.2, False).T, .8, False).T

    def offset(s, z):
        row = np.clip(np.abs(s) / .25, 0, len(SKIN_STATIONS) - 1.001)
        column = np.clip((z - SKIN_HEIGHTS[0]) / .15, 0, len(SKIN_HEIGHTS) - 1.001)
        i, j = np.asarray(row, int), np.asarray(column, int)
        a, b = row - i, column - j
        return ((1 - a) * (1 - b) * offsets[i, j] + a * (1 - b) * offsets[i + 1, j]
                + (1 - a) * b * offsets[i, j + 1] + a * b * offsets[i + 1, j + 1])
    return offset


def mirrored_curve(rows, column, softness):
    """A curve through one column of a half table, level where it crosses the car's middle."""
    table = np.array(rows, dtype=float)
    half = table[1:] if table[0, 0] == 0 else table
    at = np.concatenate([-half[::-1, 0], [0], half[:, 0]])
    values = np.concatenate([half[::-1, column], table[:1, column], half[:, column]])
    return eased(at, values, softness)


class Lip:
    def __init__(self, plan):
        self.plan, self.skin = plan, stock_skin(plan)
        self.seam = mirrored_curve(SEAM, 1, .5)
        self.reach, self.floor = (mirrored_curve(BLADE, column, 1.6) for column in (1, 2))
        self.thickness, self.fold = (mirrored_curve(table, 1, 2) for table in (BLADE_THICKNESS, FOLD))
        heights, offsets = np.array(END_STRAP[::-1]).T
        self.end_strap = eased(heights, offsets, .5)

    def strap(self, s, z):
        """The strap's offset: on the bumper at the seam, then falling straighter than the bumper does."""
        top = float(self.seam(s))
        falling = self.skin(s, top) + SHEET - STRAP_TUCK * (top - z)
        resting = self.skin(s, z) + SHEET
        blend = .12
        straight = blend * np.logaddexp(falling / blend, resting / blend)
        # Exactly one sheet proud at the seam itself.
        straight = resting + (straight - resting) * smoothstep((top - z) / .6)
        share = smoothstep((s - END_START) / (END_FULL - END_START))
        return np.maximum(straight + (self.end_strap(z) - straight) * share, resting)

    def section(self, s):
        """(offset, z) from inside the body at the seam, down the strap, round the blade and back under it."""
        top, reach, floor = float(self.seam(s)), float(self.reach(s)), float(self.floor(s))
        share = float(smoothstep((s - END_START) / (END_FULL - END_START)))
        z = np.linspace(top, float(self.fold(s)), STRAP_POINTS)
        strap = np.column_stack([self.strap(s, z), z])
        crest = (reach - BLADE_RAKE, floor + float(self.thickness(s)))
        turned = rounded_corners([strap[-2], strap[-1], crest, (reach, floor), (reach - UNDERSIDE_DEPTH, floor + .3)],
                                 [FOLD_RADIUS + (END_FOLD_RADIUS - FOLD_RADIUS) * share, .16, .2], [11, 7, 7])
        rim = rounded_corners([strap[0] - (.5, 0), strap[0], strap[1]], [EDGE_RADIUS], [5])
        # The underside turns up behind the strap, except at the arch, where that would show.
        return np.vstack([rim[:-1], strap[1:-2], turned, (reach - UNDERSIDE_DEPTH, floor + 2 - 1.6 * share)])

    def lifted(self, s, section):
        """A section's points on the car, leaning with the arch edge near the end."""
        heights, stations = np.array(END_EDGE[::-1]).T
        lean = eased(heights, stations, .5)(section[:, 1]) - END_EDGE[-1][1]
        station = s + lean * smoothstep((s - LEAN_START) / (END_EDGE[-1][1] - LEAN_START))
        point, normal = self.plan(station)
        flat = point + normal * section[:, :1]
        return np.column_stack([-flat[:, 0], flat[:, 1], section[:, 1]])

    def seat(self, s, z):
        """A point on the strap and the way it faces."""
        step = .05
        at = lambda a, b: self.lifted(a, np.column_stack([self.strap(a, np.array([b])), [b]]))[0]  # noqa: E731
        normal = np.cross(at(s + step, z) - at(s - step, z), at(s, z + step) - at(s, z - step))
        normal /= np.linalg.norm(normal)
        return at(s, z), normal * np.sign(normal[1])


def drop_hidden_tabs(collection):
    """Remove the stock bumper's lower rear tabs, which would show under the lip's ends."""
    for obj in collection.objects:
        bm = bmesh.new()
        bm.from_mesh(obj.data)
        hidden = [face for face in bm.faces if all(v.co.y < TAB_FRONT_Y and v.co.z < TAB_TOP_Z for v in face.verts)]
        bmesh.ops.delete(bm, geom=hidden, context='FACES')
        bm.to_mesh(obj.data)
        bm.free()


def front_lip(collection, materials):
    clone_stock('bumper-front', collection)
    drop_hidden_tabs(collection)
    lip = Lip(bumper_plan('bumper-front', -9.5, 1, 132.5))
    end = END_EDGE[-1][1]
    # Stations gather towards the end, where the seam climbs.
    share = np.linspace(0, 1, STATIONS)
    half = [lip.lifted(s, lip.section(s)) for s in end * (1.35 * share - .35 * share ** 2.2)]
    # The arch edge rolls over and returns into the car.
    last, before = half[-1], half[-3]
    ahead = (last - before) / np.maximum(np.linalg.norm(last - before, axis=1, keepdims=True), 1e-9)
    inwards = np.array([np.sign(-last[0, 0]), 0, 0])
    for turn in np.radians([30, 60, 90]):
        half.append(last + EDGE_RADIUS * (np.sin(turn) * ahead + (1 - np.cos(turn)) * inwards))
    half.append(np.column_stack([inwards[0] * -np.minimum(np.abs(half[-1][:, 0]), END_RETURN_X), half[-1][:, 1:]]))
    half = np.array(half)
    grid = np.concatenate([half[:0:-1] * (-1, 1, 1), half])
    swept_skin(collection.name + '_Lip', collection, grid, (0, 1, 0), materials['paint'])
    seats = [lip.seat(*bolt) for bolt in BOLTS]
    seats += [(point * (-1, 1, 1), normal * (-1, 1, 1)) for point, normal in seats]
    bolts(collection.name + '_Bolts', collection, seats, steel())


build_kit({('PandemV1Front', 'bumper-front'): front_lip}, 'pandem-v1-lip', 'Pandem V1 Inspired', 'scripts/build-pandem-lip.py')
