"""Shared tools for authoring NA wheel arch flares without Blender.

A flare is a thin shell between two side-view curves: the body edge, which lies on the stock body, and the
wheel edge, which stands out at a given distance from the car's centreline. Points are in the GLB files'
axes: x spans the car, y is up, the nose is towards -z. Side-view curves are (z, y).
"""
from dataclasses import dataclass
from pathlib import Path

import numpy as np

from arch_curves import ear_clip, resample, smooth_curve
from glb_mesh import ATTRIBUTES, GlbWriter, read_accessor, read_glb

PAINT = 'Miata_Paint_ClassicRed'
UNDERSIDE = {'name': 'Miata_Wheelhouse', 'doubleSided': True, 'pbrMetallicRoughness': {
    'baseColorFactor': [.005, .005, .005, 1], 'metallicFactor': 0, 'roughnessFactor': 1}}
STEEL = {'name': 'Miata_Trim_Bolt', 'doubleSided': True, 'pbrMetallicRoughness': {
    'baseColorFactor': [.35, .35, .36, 1], 'roughnessFactor': .35}}
STOCK_BODY = ('na_render.glb', 'body/na/fenders-front/stock.glb', 'body/na/bumper-front/stock.glb',
              'body/na/bumper-rear/stock.glb', 'body/na/skirts/stock.glb')

THICKNESS = .18
# How deep the body edge dips under the paint, so no light shows where another bumper sits lower.
EDGE_SINK = .5
STATION_STEP = .55
FACE_POINTS, UNDERSIDE_STRIDE = 19, 3
# How strongly the face leaves along the body and arrives turned down, as shares of its width.
LEAVE_PULL, ARRIVE_PULL = .8, 1.15
# Where that first direction is read off the body, and how closely points crowd towards the body edge.
LEAVE_PROBE, FACE_CROWDING = .6, 1.25
BOLT_INSET = .62
WASHER, HEAD = (.33, .05), (.21, .17)
BOLT_SIDES = 16


@dataclass(frozen=True)
class Flare:
    body_edge: list
    wheel_edge: list
    # (share of the length, distance of the wheel edge from the car's centreline)
    reach: list
    bolts: int
    first_bolt: float = .05
    smoothing: float = 1.6


def triangle_corners(path):
    """Corner positions of every triangle in a GLB."""
    document, binary = read_glb(path)
    corners = []
    for node in document['nodes']:
        for primitive in document['meshes'][node['mesh']]['primitives'] if 'mesh' in node else []:
            positions = read_accessor(document, binary, primitive['attributes'][ATTRIBUTES[0]])
            corners.append(positions[read_accessor(document, binary, primitive['indices']).reshape(-1, 3)])
    return np.concatenate(corners).astype(float)


class BodySide:
    """How far out the body reaches at each (z, y), seen from the side and bridged over the panel gaps."""
    PIXELS, GAP, SOFTNESS = 20, .3, .3

    def __init__(self, files, low, high):
        self.low, self.high = np.array(low, float), np.array(high, float)
        size = np.ceil((self.high - self.low) * self.PIXELS).astype(int) + 1
        self.depth = np.full(size, -np.inf)
        for path in files:
            self._draw(triangle_corners(path))
        self.depth = self._soften(self._close(self.depth))

    def _draw(self, corners):
        side_view = (corners[:, :, [2, 1]] - self.low) * self.PIXELS
        for flat, x in zip(side_view, corners[:, :, 0]):
            first = np.maximum(np.ceil(flat.min(axis=0)), 0).astype(int)
            last = np.minimum(np.floor(flat.max(axis=0)), np.array(self.depth.shape) - 1).astype(int) + 1
            along, up = flat[1] - flat[0], flat[2] - flat[0]
            area = along[0] * up[1] - along[1] * up[0]
            if x.max() < 0 or (first >= last).any() or abs(area) < 1e-9:
                continue
            z, y = np.meshgrid(*(np.arange(a, b) for a, b in zip(first, last)), indexing='ij')
            z, y = z - flat[0, 0], y - flat[0, 1]
            b, c = (z * up[1] - y * up[0]) / area, (along[0] * y - along[1] * z) / area
            covered = (b >= -1e-9) & (c >= -1e-9) & (b + c <= 1 + 1e-9)
            patch = self.depth[first[0]:last[0], first[1]:last[1]]
            depth = x[0] + b * (x[1] - x[0]) + c * (x[2] - x[0])
            patch[covered] = np.maximum(patch[covered], depth[covered])

    def _slide(self, values, reach, pick):
        for axis in (0, 1):
            padded = np.pad(values, [(reach, reach) if i == axis else (0, 0) for i in (0, 1)], mode='edge')
            values = pick(np.lib.stride_tricks.sliding_window_view(padded, 2 * reach + 1, axis=axis), axis=-1)
        return values

    def _close(self, depth):
        reach = round(self.GAP * self.PIXELS)
        return self._slide(self._slide(depth, reach, np.max), reach, np.min)

    def _soften(self, depth):
        reach = round(2.5 * self.SOFTNESS * self.PIXELS)
        kernel = np.exp(-.5 * (np.arange(-reach, reach + 1) / (self.SOFTNESS * self.PIXELS)) ** 2)
        known = np.isfinite(depth).astype(float)
        weigh = lambda window, axis: window @ kernel  # noqa: E731
        weight = self._slide(known, reach, weigh)
        total = self._slide(np.where(known, depth, 0), reach, weigh)
        return np.where(weight > 0, total / np.maximum(weight, 1e-12), 0)

    def reach(self, side_view):
        """Distance from the centreline at (z, y) points."""
        place = np.clip((np.asarray(side_view) - self.low) * self.PIXELS, 0, np.array(self.depth.shape) - 1.001)
        cell, share = place.astype(int), place % 1
        value = 0
        for i in (0, 1):
            for j in (0, 1):
                weight = np.abs(1 - i - share[..., 0]) * np.abs(1 - j - share[..., 1])
                value = value + weight * self.depth[cell[..., 0] + i, cell[..., 1] + j]
        return value

    def points(self, side_view):
        return np.stack([self.reach(side_view), side_view[..., 1], side_view[..., 0]], axis=-1)

    def normals(self, side_view):
        step = .15
        slope = [(self.reach(side_view + offset) - self.reach(side_view - offset)) / (2 * step)
                 for offset in (np.array((step, 0)), np.array((0, step)))]
        return unit(np.stack([np.ones_like(slope[0]), -slope[1], -slope[0]], axis=-1))


def unit(vectors):
    return vectors / np.maximum(np.linalg.norm(vectors, axis=-1, keepdims=True), 1e-12)


def at(curve, shares):
    """Points on a polyline at shares of its length."""
    dense = resample(curve, .05)
    places = np.asarray(shares) * (len(dense) - 1)
    return np.column_stack([np.interp(places, np.arange(len(dense)), column) for column in dense.T])


class Sheets:
    """Collects the surfaces of one part, with both sides of the car."""

    def __init__(self):
        self.pieces = {}

    def add(self, material, positions, normals, triangles):
        """Triangles are wound to agree with the normals."""
        corners = positions[triangles]
        facing = np.cross(corners[:, 1] - corners[:, 0], corners[:, 2] - corners[:, 0])
        turned = (facing * normals[triangles].mean(axis=1)).sum(axis=1) < 0
        triangles = np.where(turned[:, None], triangles[:, ::-1], triangles)
        for side in (1, -1):
            vertices = np.hstack([positions * (side, 1, 1), normals * (side, 1, 1), np.zeros((len(positions), 2))])
            self.pieces.setdefault(material, []).append((vertices, triangles[:, ::side]))

    def add_grid(self, material, positions, normals):
        rows, columns = positions.shape[:2]
        index = np.arange(rows * columns).reshape(rows, columns)
        a, b, c, d = (corner.ravel() for corner in (index[:-1, :-1], index[1:, :-1], index[1:, 1:], index[:-1, 1:]))
        self.add(material, positions.reshape(-1, 3), normals.reshape(-1, 3),
                 np.vstack([np.column_stack([a, b, c]), np.column_stack([a, c, d])]))

    def write(self, path, node):
        paint = read_glb(path.parents[3] / STOCK_BODY[1])
        surfaces = []
        for material, pieces in self.pieces.items():
            starts = np.cumsum([0, *(len(vertices) for vertices, _ in pieces)])
            surfaces.append((material, np.vstack([vertices for vertices, _ in pieces]),
                             np.vstack([triangles + start for (_, triangles), start in zip(pieces, starts)])))
        GlbWriter(*paint, [UNDERSIDE, STEEL]).write(path, node, surfaces)


def grid_normals(grid, outward):
    along, across = np.gradient(grid, axis=0), np.gradient(grid, axis=1)
    normals = unit(np.cross(along, across))
    return normals * np.sign((normals * outward).sum(axis=-1, keepdims=True))


def bolt(sheets, centre, normal):
    across = unit(np.cross(normal, (0, 0, 1)))
    around = np.linspace(0, 2 * np.pi, BOLT_SIDES + 1)
    ring = np.outer(np.cos(around), across) + np.outer(np.sin(around), np.cross(normal, across))
    base = centre
    for radius, height in (WASHER, HEAD):
        crown = radius * .8 if height == HEAD[1] else radius
        top = base + normal * height
        shoulder = base + normal * height * .6 if crown < radius else top
        sheets.add_grid(STEEL['name'], np.stack([base - normal * .2 + ring * radius, shoulder + ring * radius], axis=1),
                        np.stack([ring, ring], axis=1))
        slope = unit(ring + normal)
        if crown < radius:
            sheets.add_grid(STEEL['name'], np.stack([shoulder + ring * radius, top + ring * crown], axis=1),
                            np.stack([slope, slope], axis=1))
        disc = np.vstack([top, top + ring * crown])
        sheets.add(STEEL['name'], disc, np.tile(normal, (len(disc), 1)),
                   np.array([(0, i, i + 1) for i in range(1, len(ring))]))
        base = top


def flare_face(flare, body):
    """The painted face as a grid of points from body edge to wheel edge, and each row's way inwards."""
    outer_curve = smooth_curve(flare.body_edge, flare.smoothing, .1)
    inner_curve = smooth_curve(flare.wheel_edge, flare.smoothing, .1)
    length = np.linalg.norm(np.diff(outer_curve, axis=0), axis=1).sum()
    shares = np.linspace(0, 1, round(length / STATION_STEP) + 1)
    outer, inner = at(outer_curve, shares), at(inner_curve, shares)
    width = np.linalg.norm(inner - outer, axis=1)[:, None]
    inwards = (inner - outer) / width

    seat = body.points(outer) + body.normals(outer) * THICKNESS
    edge = np.column_stack([smooth_reach(flare.reach, shares), inner[:, ::-1]])
    # The face leaves along the body and arrives at the wheel edge heading straight for the hub.
    leave = unit(body.points(outer + inwards * LEAVE_PROBE) - body.points(outer))
    leave = leave * np.linalg.norm(edge - seat, axis=1)[:, None] * LEAVE_PULL
    arrive = np.column_stack([np.zeros(len(inwards)), inwards[:, ::-1]]) * width * ARRIVE_PULL
    travel = np.linspace(0, 1, FACE_POINTS)[:, None] ** FACE_CROWDING
    face = hermite(travel, seat[:, None], edge[:, None], leave[:, None], arrive[:, None])
    return face, outer, inwards


def build_flare(flare, body):
    """The painted face and its edges, the bolts, and the dark underside and feet."""
    face, outer, inwards = flare_face(flare, body)
    outwards = np.column_stack([np.zeros(len(inwards)), -inwards[:, ::-1]])
    normals = grid_normals(face, ((1, 0, 0) + .6 * outwards)[:, None])
    under = face - normals * THICKNESS
    under[:, 0] = face[:, 0] - body.normals(outer) * EDGE_SINK

    sheets = Sheets()
    sheets.add_grid(PAINT, face, normals)
    sheets.add_grid(UNDERSIDE['name'], under[:, ::UNDERSIDE_STRIDE], -normals[:, ::UNDERSIDE_STRIDE])
    for column, facing in ((0, outwards), (-1, -outwards)):
        sheets.add_grid(PAINT, np.stack([under[:, column], face[:, column]], axis=1),
                        np.stack([facing, facing], axis=1))
    for end in (0, -1):
        close_foot(sheets, face[end], under[end, 0], inwards[end])
    for share in np.linspace(flare.first_bolt, 1 - flare.first_bolt, flare.bolts):
        station = round(share * (len(face) - 1))
        across = np.linalg.norm(face[station] - face[station, 0], axis=1)
        seat, normal = (np.array([np.interp(BOLT_INSET, across, column) for column in rows[station].T])
                        for rows in (face, normals))
        bolt(sheets, seat, unit(normal))
    return sheets


def hermite(share, start, end, leave, arrive):
    """A curve between two points with a given direction and pull at each."""
    square, cube = share ** 2, share ** 3
    return ((2 * cube - 3 * square + 1) * start + (cube - 2 * square + share) * leave
            + (3 * square - 2 * cube) * end + (cube - square) * arrive)


def monotone(places, knots, values):
    """A smooth curve through the knots that never overshoots them (Fritsch and Carlson)."""
    steps, rises = np.diff(knots), np.diff(values) / np.diff(knots)
    before, after = rises[:-1], rises[1:]
    weights = 2 * steps[1:] + steps[:-1], steps[1:] + 2 * steps[:-1]
    same_way = before * after > 0
    inner = np.zeros(len(before))
    inner[same_way] = sum(weights)[same_way] / (weights[0][same_way] / before[same_way] + weights[1][same_way] / after[same_way])
    slopes = np.concatenate([rises[:1], inner, rises[-1:]])
    index = np.clip(np.searchsorted(knots, places, side='right') - 1, 0, len(steps) - 1)
    step = steps[index]
    return hermite((places - knots[index]) / step, values[index], values[index + 1],
                   slopes[index] * step, slopes[index + 1] * step)


def smooth_reach(table, shares):
    """The wheel edge's distance from the centreline, run smoothly through the table's stations."""
    places, reach = np.array(table, float).T
    slopes = np.gradient(reach, places)
    index = np.clip(np.searchsorted(places, shares, side='right') - 1, 0, len(places) - 2)
    step = places[index + 1] - places[index]
    return hermite((shares - places[index]) / step, reach[index], reach[index + 1],
                   step * slopes[index], step * slopes[index + 1])


def close_foot(sheets, section, sunk, inwards):
    """A flat end between the face and the body, so the foot doesn't look hollow."""
    across = np.array((0, *inwards[::-1]))
    behind_edge = section[-1] * (0, 1, 1) + (sunk[0], 0, 0)
    loop = np.vstack([sunk, section, behind_edge])
    side_on = np.column_stack([loop @ across, loop[:, 0]])
    sheets.add(UNDERSIDE['name'], loop, np.tile((0., -1, 0), (len(loop), 1)), ear_clip(side_on))


def stock_body_side(public, low, high):
    return BodySide([Path(public) / name for name in STOCK_BODY], low, high)
