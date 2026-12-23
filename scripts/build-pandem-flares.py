"""Build Rocket Bunny / Pandem V1 inspired riveted overfenders for the NA, front and rear.

python3 scripts/build-pandem-flares.py public

The outlines, bolts and reach were measured in the sellers' photos of one car, with cameras fitted to its
stock panels: the outline is where two views agree on the body, the wheel edge where they cross. The rear
outline stands up to an inch higher than the real one, so that it covers the shared cut in arch_curves.py.
Run it after cut-na-arches.py.
"""
import sys
from dataclasses import dataclass
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from arch_curves import ear_clip, smooth_curve  # noqa: E402
from flare_panels import (EDGE_SINK, PAINT, UNDERSIDE, UNDERSIDE_STRIDE, Sheets, at, bolt, hermite,  # noqa: E402
                          smooth_reach, stock_body_side, unit)

THICKNESS = .15
STATION_STEP, BOLT_STATION_STEP = .8, .16
BOLTS, FIRST_BOLT, BOLT_INSET = 7, .022, .5
# A flat band runs along the wheel edge below a crisp fold: its width, its share of a narrow foot, and how far it tucks in.
BAND, BAND_SHARE, BAND_TUCK = .95, .4, .14
FOLD_RADIUS = .07
# How the bubble leaves the body and meets the fold: its pull as a share of its width, and how far it heads outwards.
LEAVE_PULL, LEAVE_OUT, ARRIVE_PULL, ARRIVE_OUT = .7, .35, .9, .4
BUBBLE_POINTS, FOLD_POINTS, BAND_POINTS = 30, 5, 3
# A dimple gives each bolt its flat seat, and fades where the bubble has risen away from the body.
DIMPLE_RADIUS, DIMPLE_LIFT_SHARE = .95, .55
BODY_SMOOTHING, WHEEL_SMOOTHING = 1.4, 1


@dataclass(frozen=True)
class Overfender:
    body_edge: list
    wheel_edge: list
    # (share of the length, distance of the wheel edge from the car's centreline)
    reach: list


# From the pointed foot on the front bumper's corner, over the wheel, to the foot on the sill.
FRONT = Overfender(
    body_edge=[(-134.9, -9.3), (-134.6, -7.1), (-133.9, -5.2), (-132.9, -3.4), (-131.7, -1.6), (-130.2, -.2), (-128.3, 1),
               (-126.2, 1.9), (-123.8, 2.6), (-121.4, 2.95), (-118.6, 3.05), (-116, 2.95), (-113.6, 2.6), (-111, 1.9),
               (-108.6, .8), (-106.6, -.5), (-105, -2.1), (-103.7, -3.9), (-102.8, -5.7), (-102.1, -7.5), (-101.6, -9.6),
               (-101.2, -12), (-100.8, -14.6), (-100.4, -17)],
    wheel_edge=[(-133.6, -9.5), (-132.6, -8.4), (-131.7, -6.9), (-130.6, -5), (-129.3, -3.3), (-127.6, -2.1), (-124.8, -1.05),
                (-121.7, -.6), (-118.6, -.5), (-115.4, -.8), (-112.7, -1.7), (-110.1, -3), (-108, -4.7), (-106.3, -7),
                (-105.2, -9), (-104.6, -11.4), (-104.2, -13.8), (-104, -17)],
    reach=[(0, 34.3), (.075, 34.9), (.155, 35.8), (.23, 36.5), (.31, 36.8), (.42, 36.6), (.55, 36), (.7, 35.35), (.85, 34.7), (1, 33.4)])
# From the foot on the sill, over the wheel, to the pointed foot on the rear bumper's corner.
REAR = Overfender(
    body_edge=[(-44.4, -16.6), (-44.2, -13.4), (-43.8, -10.2), (-43, -7.2), (-42.1, -4.9), (-41, -2.9), (-39.6, -1),
               (-37.6, .9), (-35, 2.6), (-32, 3.8), (-28.8, 4.4), (-25.4, 4.55), (-22, 4.25), (-19, 3.45), (-16.4, 2.2),
               (-14.5, .5), (-13.1, -1.4), (-12, -3.4), (-11.2, -5.1), (-10.6, -6.6), (-10.1, -7.9)],
    wheel_edge=[(-41.4, -16.6), (-41, -14), (-40.8, -12), (-40.3, -9.7), (-39.5, -7.8), (-38.3, -5.8), (-36.5, -3.9),
                (-34, -2.2), (-31.4, -1), (-28.7, -.3), (-25.8, -.05), (-23.1, -.1), (-20.5, -.7), (-18.4, -1.6),
                (-16.4, -3), (-14.8, -4.7), (-13.6, -6.6), (-13, -8)],
    reach=[(0, 33.8), (.12, 35.2), (.28, 36.9), (.42, 37.6), (.58, 37.7), (.75, 37), (.9, 35.6), (1, 34.6)])
AXLES = (('front', FRONT, (-141, -21), (-95, 7)), ('rear', REAR, (-52, -21), (-2, 7)))


def slope(grid, axis):
    """Directions along one axis of a grid, trusting the nearer neighbour more, so tight folds stay crisp."""
    step = np.diff(grid, axis=axis)
    weighed = step / np.maximum((step ** 2).sum(axis=-1, keepdims=True), 1e-12)
    ends = [(1, 0), (0, 1)]
    before, after = (np.pad(weighed, [end if i == axis else (0, 0) for i in range(3)]) for end in ends)
    return unit(before + after)


def stations(length, bolt_places):
    """Shares of the length to put a section at, closer together around the bolts."""
    even = np.linspace(0, length, round(length / STATION_STEP) + 1)
    even = even[(np.abs(even[:, None] - bolt_places) > DIMPLE_RADIUS).all(axis=1)]
    near = (bolt_places[:, None] + np.arange(-DIMPLE_RADIUS, DIMPLE_RADIUS + .01, BOLT_STATION_STEP)).ravel()
    joined = np.sort(np.concatenate([even, near]))
    return joined[(joined >= 0) & (joined <= length)] / length


def bubble(seat, leave, fold, arrive, width):
    """The curve from the body to just before the fold, as (stations, points, 3)."""
    # The rows are closer together near the body, where the dimples are.
    share = np.linspace(0, 1, BUBBLE_POINTS)[None, :, None] ** 1.4
    return hermite(share, seat[:, None], fold[:, None], (leave * width * LEAVE_PULL)[:, None],
                   (arrive * width * ARRIVE_PULL)[:, None])


def build_overfender(shape, body):
    """The painted bubble with its fold and band, the edges and closed feet, the dark underside and the bolts."""
    outer_curve = smooth_curve(shape.body_edge, BODY_SMOOTHING, .1)
    inner_curve = smooth_curve(shape.wheel_edge, WHEEL_SMOOTHING, .1)
    length = np.linalg.norm(np.diff(outer_curve, axis=0), axis=1).sum()
    bolt_shares = np.linspace(FIRST_BOLT, 1 - FIRST_BOLT, BOLTS)
    shares = stations(length, bolt_shares * length)

    outer, inner = at(outer_curve, shares), at(inner_curve, shares)
    width = np.linalg.norm(inner - outer, axis=1)[:, None]
    inwards = (inner - outer) / width
    band = np.minimum(BAND, width * BAND_SHARE)
    down = np.column_stack([np.zeros(len(inwards)), inwards[:, ::-1]])
    edge = np.column_stack([smooth_reach(shape.reach, shares), inner[:, ::-1]])
    fold = edge - down * band + (BAND_TUCK, 0, 0)
    seat = body.points(outer) + body.normals(outer) * THICKNESS

    along_body = unit(body.points(outer + inwards * .6) - body.points(outer))
    span = np.linalg.norm(fold - seat, axis=1)[:, None]
    arrive = unit(down + (ARRIVE_OUT, 0, 0))
    into_band = unit(edge - fold)
    face = bubble(seat, unit(along_body + (LEAVE_OUT, 0, 0)), fold - arrive * FOLD_RADIUS, arrive, span)
    turn = np.linspace(0, 1, FOLD_POINTS)[None, 1:, None]
    corner = [(fold + direction * FOLD_RADIUS)[:, None] for direction in (-arrive, into_band)]
    rounded = (1 - turn) ** 2 * corner[0] + 2 * turn * (1 - turn) * fold[:, None] + turn ** 2 * corner[1]
    flat_band = corner[1] + np.linspace(0, 1, BAND_POINTS + 1)[None, 1:, None] * (edge[:, None] - corner[1])

    bolt_seats = at(outer_curve, bolt_shares)
    bolt_seats = bolt_seats + unit(at(inner_curve, bolt_shares) - bolt_seats) * BOLT_INSET
    resting = body.points(face[..., [2, 1]]) + body.normals(face[..., [2, 1]]) * THICKNESS
    for centre in bolt_seats:
        beside = np.linalg.norm(resting - (body.points(centre) + body.normals(centre) * THICKNESS), axis=-1)
        above = np.linalg.norm(face - resting, axis=-1)
        away = np.hypot(beside, above * DIMPLE_LIFT_SHARE) / DIMPLE_RADIUS
        weight = np.clip(1.35 * (1 - away), 0, 1)
        weight = (weight ** 2 * (3 - 2 * weight))[..., None]
        face = face + (resting - face) * weight
    face = np.concatenate([face, rounded, flat_band], axis=1)

    normals = unit(np.cross(slope(face, 0), slope(face, 1)))
    normals *= np.sign((normals * (np.array((1, 0, 0)) - .6 * down)[:, None]).sum(axis=-1, keepdims=True))
    under = face - normals * THICKNESS
    under[:, 0] = face[:, 0] - body.normals(outer) * EDGE_SINK

    sheets = Sheets()
    sheets.add_grid(PAINT, face, normals)
    # The last column is the wheel edge, which the dark side has to reach.
    columns = [*range(0, face.shape[1] - 1, UNDERSIDE_STRIDE), -1]
    sheets.add_grid(UNDERSIDE['name'], under[:, columns], -normals[:, columns])
    for column, normal in ((0, -down), (-1, down)):
        sheets.add_grid(PAINT, np.stack([under[:, column], face[:, column]], axis=1), np.stack([normal, normal], axis=1))
    for end in (0, -1):
        loop = np.vstack([under[end, 0], face[end]])
        flat = np.column_stack([loop @ (0, *inwards[end, ::-1]), loop[:, 0]])
        sheets.add(PAINT, loop, np.tile((0., -1, 0), (len(loop), 1)), ear_clip(flat))
    for centre in bolt_seats:
        normal = body.normals(centre)
        bolt(sheets, body.points(centre) + normal * THICKNESS, normal)
    return sheets


def main(public):
    for axle, shape, low, high in AXLES:
        sheets = build_overfender(shape, stock_body_side(public, low, high))
        sheets.write(public / f'body/na/flares-{axle}/pandem-v1.glb', f'Miata_Aero_PandemV1{axle.capitalize()}Flare')


main(Path(sys.argv[1]))
