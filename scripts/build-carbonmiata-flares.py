"""Build CarbonMiata widebody inspired bolted overfenders for the NB and NB2, front and rear.

python3 scripts/build-carbonmiata-flares.py public

The outlines, bolts and creases were read from the seller's side, front and close-up photos of two cars,
scaled by the lamps, the wheelbase and the door gap; the reach is the seller's 70 and 80 mm.
Run it after cut-nb-arches.py: the arches are cut inside these outlines.
"""
import sys
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from arch_curves import NB_FRONT_CUT, NB_REAR_CUT, ear_clip, inside, smooth_curve  # noqa: E402
from flare_panels import (PAINT, UNDERSIDE, UNDERSIDE_STRIDE, BodySide, Sheets, bolt, grid_normals,  # noqa: E402
                          hermite, monotone, unit)

THICKNESS, STATION_STEP, FACE_POINTS = .16, .42, 26
OUTLINE_SMOOTHING, WHEEL_SMOOTHING = .7, .8
# How the face leaves the body and arrives at the wheel edge: pulls as shares of its width, up to a limit.
LEAVE_PULL, LEAVE_OUT, LEAVE_LIMIT = .55, .3, 4.5
ARRIVE_PULL, ARRIVE_OUT, ARRIVE_LIMIT = .95, .22, 5.5
LEAVE_PROBE, FACE_CROWDING = .6, 1.3
BOLT_INSET = .65
FLAT_WIDTH = 2.2
# The panel seam between the front piece's fender and bumper halves: a narrow groove along one station.
# The rolled lip along the wheel edge, and how far in it runs where no metal is found behind it.
RETURN_DEPTH, RETURN_ROLL, LEAST_METAL = 1.1, .16, 30
# The kit's bumper corner is full down to its lower edge, so the front foot is shaped for that.
CORNER_FULL_TO, CORNER_BEHIND = -17.2, -134
GROOVE_DEPTH, GROOVE_OFFSETS = .13, (-.16, -.07, 0, .07, .16)
SHELL = ('nb_render.glb', 'body/nb/skirts/stock.glb')


@dataclass(frozen=True)
class Overfender:
    body_edge: list
    wheel_edge: list
    cut: list
    # Points on the body edge and the wheel edge that face each other.
    pairs: list
    # (point on the wheel edge, its distance from the car's centreline)
    reach: list
    # Points on the body edge with a bolt beside them.
    bolts: list
    # How deep the body edge dips under the paint, by point on it: deepest over a bumper that can be swapped.
    sink: list
    # A crease across the face: the pair it runs along, and how far each end of the panel beyond it steps in.
    ledge: tuple = ()
    ledge_reach: list = field(default_factory=list)
    groove: tuple = ()


# From the foot on the bumper's corner, up behind the lamp, back along the fender's top and down the door gap.
FRONT = Overfender(
    body_edge=[(-141.6, -20.7), (-140.6, -17), (-139.5, -13), (-138.4, -9), (-137.3, -5.8), (-136, -3.2), (-135.2, -1.6),
               (-134, -.2), (-131.5, 1.1), (-128, 2.2), (-124, 3.05), (-119, 3.65), (-113, 4), (-106, 4.15), (-99, 4.2),
               (-94.3, 4.15), (-93.95, 3.6), (-94.7, 1.2), (-95.1, -2), (-95.15, -6), (-95, -10), (-94.6, -13.6),
               (-94.3, -16.6), (-94.3, -20.4)],
    wheel_edge=[(-133, -20.7), (-132.9, -16.5), (-132.1, -11.5), (-130.6, -7.2), (-128.9, -3.9), (-125.4, -1.8),
                (-120.8, -.9), (-116.4, -1.1), (-112, -2.4), (-108.9, -4), (-106.9, -5.4), (-106.6, -7.4), (-105.6, -10.4),
                (-104.7, -14), (-104.4, -17), (-104.2, -20.4)],
    cut=NB_FRONT_CUT,
    pairs=[((-138.4, -9), (-132.5, -9.3)), ((-137.4, -6.2), (-131.3, -6.4)), ((-134, -.2), (-127.6, -2.8)),
           ((-119, 3.65), (-118.6, -.9)), ((-106, 4.15), (-112.4, -2.2)), ((-94.1, 4), (-109.4, -3.7)),
           ((-94.9, -.6), (-107.2, -5.1)), ((-95.1, -7.5), (-105.6, -8.6)), ((-94.6, -13.6), (-104.3, -14))],
    reach=[((-133, -20.7), 35.4), ((-133.5, -12.5), 36.2), ((-131, -6), 36.6), ((-125, -1.7), 36.9), ((-116, -1.2), 36.95),
           ((-110, -3.4), 36.7), ((-107, -5.3), 36.4), ((-105, -10.4), 36), ((-104.2, -20.4), 34.8)],
    ledge=((-94.9, -.6), 1.5),
    ledge_reach=[((-107, -5.3), 34.7), ((-105, -10.4), 34.5), ((-104.2, -15), 34.9), ((-104.2, -20.4), 35)],
    groove=(-137.4, -6.2),
    bolts=[(-140.1, -15.2), (-138.6, -9.8), (-137.1, -5.2), (-134.6, -.8), (-128.4, 2.1), (-121.6, 3.4), (-114.6, 3.9),
           (-107.7, 4.1), (-100.9, 4.2), (-95.6, 4.17), (-94.8, .5), (-95.1, -6.2), (-94.7, -12.4), (-94.3, -17.6)],
    sink=[((-141.6, -20.7), 3.4), ((-138, -7.6), 2), ((-136.2, -3.6), .5), ((-94.3, -20.4), .5)])
# From the sill behind the door, over the wheel, to a point under the tail lamp and back along the bumper's top.
REAR = Overfender(
    body_edge=[(-51.4, -20.4), (-50.4, -17.4), (-48.4, -13), (-46.3, -8.8), (-44.3, -4.8), (-42.2, -1.4), (-39.2, 1.4),
               (-35.4, 3.3), (-31, 4.2), (-26.4, 4.4), (-21.8, 4), (-17.6, 3.1), (-13.6, 1.7), (-10.2, 0), (-7.4, -1.9),
               (-5.6, -3.4), (-4.7, -4.4)],
    wheel_edge=[(-40.2, -20.4), (-39.9, -15), (-39, -10.4), (-37.5, -6.4), (-35, -3.4), (-31, -1.6), (-26.6, -1),
                (-22.4, -1.3), (-19, -2.5), (-16.2, -4.2), (-14.6, -4.95), (-12, -4.95), (-8, -4.85), (-4.9, -4.6)],
    cut=NB_REAR_CUT,
    pairs=[((-48.4, -13), (-40.9, -13)), ((-44.3, -4.8), (-38.1, -6.4)), ((-39.2, 1.4), (-34.4, -3)),
           ((-26.4, 4.4), (-26, -1)), ((-13.6, 1.7), (-17.6, -3.3)), ((-10.2, 0), (-14, -4.95)), ((-7.4, -1.9), (-9, -4.9))],
    reach=[((-40.2, -20.4), 35.2), ((-40.2, -10.4), 36.5), ((-35, -3.4), 37.25), ((-26.6, -1), 37.3), ((-19, -2.5), 37.1),
           ((-14.6, -4.95), 35.6), ((-9, -4.9), 32.7), ((-4.9, -4.6), 30.7)],
    bolts=[(-50.4, -17.5), (-48.6, -13.4), (-46.1, -8.4), (-43.4, -3.2), (-38.7, 1.7), (-32.4, 3.95), (-25.4, 4.35),
           (-18.8, 3.4), (-12.6, 1.25), (-7.6, -1.75)],
    sink=[((-51.4, -20.4), .5), ((-4.7, -4.4), .5)])


class Edge:
    """A smoothed side-view curve, addressed by distance along it."""

    def __init__(self, points, smoothing):
        self.points = smooth_curve(points, smoothing, .1)
        self.lengths = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(self.points, axis=0), axis=1))])

    def nearest(self, point):
        return self.lengths[np.linalg.norm(self.points - point, axis=1).argmin()]

    def at(self, places):
        return np.column_stack([np.interp(places, self.lengths, column) for column in self.points.T])

    def table(self, rows):
        return np.array([(self.nearest(point), value) for point, value in rows]).T


def smooth_step(share):
    share = np.clip(share, 0, 1)
    return share ** 2 * (3 - 2 * share)


def stations(shape, outer):
    """Places along the body edge to put a section at, closer together at the groove and the ledge."""
    even = np.linspace(0, outer.lengths[-1], round(outer.lengths[-1] / STATION_STEP) + 1)
    for centre, offsets in ([(shape.groove, GROOVE_OFFSETS)] if shape.groove else []) + (
            [(shape.ledge[0], np.linspace(-.3, shape.ledge[1] + .3, 13))] if shape.ledge else []):
        places = outer.nearest(centre) + np.array(offsets)
        even = np.concatenate([even[(even < places[0] - .1) | (even > places[-1] + .1)], places])
    return np.sort(even)


class Face:
    """The painted face as a grid from body edge to wheel edge."""

    def __init__(self, shape, body):
        self.body = body
        outer, inner = Edge(shape.body_edge, OUTLINE_SMOOTHING), Edge(shape.wheel_edge, WHEEL_SMOOTHING)
        self.outer_edge, self.places = outer, stations(shape, outer)
        pairs = [(0, 0), *((outer.nearest(a), inner.nearest(b)) for a, b in shape.pairs),
                 (outer.lengths[-1], inner.lengths[-1])]
        facing = monotone(self.places, *np.array(pairs).T)
        self.outer, self.inner = outer.at(self.places), inner.at(facing)
        across = self.inner - self.outer
        self.width = np.linalg.norm(across, axis=1)[:, None]
        self.inwards = across / np.maximum(self.width, 1e-9)
        # Which way the wheel lies, taken from the wheel edge itself.
        along = np.gradient(self.inner, axis=0)
        self.to_wheel = unit(np.column_stack([along[:, 1], -along[:, 0]]))

        grid = self._sweep(monotone(facing, *inner.table(shape.reach)))
        if shape.ledge:
            start = outer.nearest(shape.ledge[0])
            lower = self._sweep(monotone(np.maximum(facing, inner.nearest(shape.ledge_reach[0][0])),
                                         *inner.table(shape.ledge_reach)))
            weight = smooth_step((self.places - start) / shape.ledge[1])[:, None, None]
            grid = grid + (lower - grid) * weight
        if shape.groove:
            beside = np.abs(self.places - outer.nearest(shape.groove)) / GROOVE_OFFSETS[-1]
            depth = GROOVE_DEPTH * np.clip(1 - beside, 0, 1)[:, None, None]
            grid = grid - grid_normals(grid, np.array((1, 0, 0))) * depth
        self.grid = grid
        self.normals = grid_normals(grid, (np.array((1, 0, 0)) + .6 * self._flat(-self.to_wheel))[:, None])
        # Where the panel runs out to a point it lies flat, and its cramped rows are no guide to its slope.
        lift = smooth_step(self.width / FLAT_WIDTH)[:, None]
        resting = body.normals(grid[..., [2, 1]])
        self.normals = unit(resting + (self.normals - resting) * lift)
        self.sink = np.interp(self.places, *outer.table(shape.sink))

    @staticmethod
    def _flat(directions):
        return np.column_stack([np.zeros(len(directions)), directions[:, ::-1]])

    def _sweep(self, reach):
        seat = self.body.points(self.outer) + self.body.normals(self.outer) * THICKNESS
        edge = np.column_stack([reach, self.inner[:, ::-1]])
        span = np.linalg.norm(edge - seat, axis=1)[:, None]
        along_body = unit(self.body.points(self.outer + self.inwards * LEAVE_PROBE) - self.body.points(self.outer))
        leave = unit(along_body + (LEAVE_OUT, 0, 0)) * np.minimum(span * LEAVE_PULL, LEAVE_LIMIT)
        arrive = unit(self._flat(self.to_wheel + self.inwards) + (ARRIVE_OUT, 0, 0))
        arrive = arrive * np.minimum(span * ARRIVE_PULL, ARRIVE_LIMIT)
        share = np.linspace(0, 1, FACE_POINTS)[None, :, None] ** FACE_CROWDING
        return hermite(share, seat[:, None], edge[:, None], leave[:, None], arrive[:, None])

    def bolt_seats(self, bolts):
        """Where each bolt sits on the face, with the face's normal there."""
        for point in bolts:
            row = np.abs(self.places - self.outer_edge.nearest(point)).argmin()
            across = np.linalg.norm(self.grid[row] - self.grid[row, 0], axis=1)
            seat, normal = (np.array([np.interp(BOLT_INSET, across, column) for column in rows[row].T])
                            for rows in (self.grid, self.normals))
            yield seat, unit(normal)


def build_overfender(shape, body):
    face = Face(shape, body)
    grid, normals = face.grid, face.normals
    under = grid - normals * THICKNESS
    under[:, 0] = grid[:, 0] - body.normals(face.outer) * face.sink[:, None]

    sheets = Sheets()
    sheets.add_grid(PAINT, grid, normals)
    columns = [*range(0, FACE_POINTS - 1, UNDERSIDE_STRIDE), FACE_POINTS - 1]
    sheets.add_grid(UNDERSIDE['name'], under[:, columns], -normals[:, columns])
    outwards = np.column_stack([np.zeros(len(grid)), -face.inwards[:, ::-1]])
    sheets.add_grid(PAINT, np.stack([under[:, 0], grid[:, 0]], axis=1), np.stack([outwards, outwards], axis=1))
    add_return(sheets, face, body, smooth_curve(shape.cut))
    for end in (0, -1):
        loop = np.vstack([under[end, 0], grid[end], grid[end, -1] * (0, 1, 1) + (under[end, 0, 0], 0, 0)])
        if np.ptp(loop[:, 2]) > .3:
            sheets.add(UNDERSIDE['name'], loop, np.tile((0., -1, 0), (len(loop), 1)), ear_clip(loop[:, [2, 0]]))
    for seat, normal in face.bolt_seats(shape.bolts):
        bolt(sheets, seat, normal)
    return sheets


def add_return(sheets, face, body, cut):
    """The rolled lip along the wheel edge. Beside the cut it is short; elsewhere it runs in to the metal."""
    edge = face.grid[:, -1]
    to_wheel = face._flat(face.to_wheel)
    metal = np.maximum(body.reach(face.inner - face.to_wheel * .5) - .5, LEAST_METAL)
    depth = np.where(inside(face.inner, cut), RETURN_DEPTH, np.maximum(edge[:, 0] - metal, .2))
    roll = np.minimum(RETURN_ROLL, depth * .4)[:, None]
    inward = np.array((-1., 0, 0))
    turn = np.linspace(0, np.pi / 2, 4)[None, :, None]
    rounded = edge[:, None] + roll[:, None] * (np.sin(turn) * to_wheel[:, None] + (1 - np.cos(turn)) * inward)
    normals = np.cos(turn) * face.normals[:, -1:] + np.sin(turn) * to_wheel[:, None]
    back = rounded[:, -1] + inward * (depth[:, None] - roll)
    sheets.add_grid(PAINT, np.concatenate([rounded, back[:, None]], axis=1),
                    unit(np.concatenate([normals, to_wheel[:, None]], axis=1)))


def fill_corner(body):
    """Read the front bumper's corner as if its side ran straight down, where the stock one tucks under."""
    ahead = round((CORNER_BEHIND - body.low[0]) * body.PIXELS)
    level = round((CORNER_FULL_TO - body.low[1]) * body.PIXELS)
    body.depth[:ahead, :level] = body.depth[:ahead, level][:, None]


def main(public):
    sides = {'front': (FRONT, ('body/nb/bumper-front/stock.glb', 'body/nb2/bumper-front/stock.glb'), (-146, -21.5), (-90, 7)),
             'rear': (REAR, ('body/nb/bumper-rear/stock.glb',), (-56, -21.5), (0, 7))}
    for axle, (shape, bumpers, low, high) in sides.items():
        body = BodySide([public / name for name in (*SHELL, *bumpers)], low, high)
        if axle == 'front':
            fill_corner(body)
        sheets = build_overfender(shape, body)
        sheets.write(public / f'body/nb/flares-{axle}/carbonmiata.glb', f'Miata_Aero_CarbonMiata{axle.capitalize()}Flare')


main(Path(sys.argv[1]))
