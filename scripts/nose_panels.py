"""Shared tools for authoring NA bumper skins with scooped openings, on top of kit_panels.

A skin is a table of offsets from the stock bumper's plan curve, by distance round the car
from its centreline (`station`) and height. Lengths are inches: X spans the car, +Y is
forward, Z is up.
"""
import math

import numpy as np

from kit_panels import (
    Edge, add_mesh, backing, gaussian_smooth, panel, resample, rolled_edge, rounded_loop, sunk, surface_frame, triangulate,
)

SKIN_EDGE = Edge(radius=.13, clearance=.12)
# Share of the way into a funnel over which its crest rounds over, and rows of points across it.
FUNNEL_CREST, FUNNEL_ROWS = .4, 13
LENS_SINK = .05


def smooth_table(rows, columns, table, softness=(1.2, .45)):
    """A function (row, column) running smoothly through a table, by cubic B-spline.

    Columns are heights listed from the top down, as they read on the car.
    """
    columns, table = columns[::-1], np.array(table)[:, ::-1]
    steps = np.array(softness) / 2
    grids = [np.arange(axis[0] - 3, axis[-1] + 3, step) for axis, step in zip((rows, columns), steps)]
    dense = np.array([np.interp(grids[1], columns, row) for row in table])
    dense = np.array([np.interp(grids[0], rows, column) for column in dense.T]).T
    dense = gaussian_smooth(gaussian_smooth(dense, 2, False).T, 2, False).T

    def value(row, column):
        cells, weights = [], []
        for at, grid, step in zip((row, column), grids, steps):
            position = np.clip((at - grid[0]) / step, 1, len(grid) - 3.001)
            cell = position.astype(int)
            f = position - cell
            cells.append(cell)
            weights.append([(1 - f) ** 3 / 6, (3 * f ** 3 - 6 * f ** 2 + 4) / 6, (-3 * f ** 3 + 3 * f ** 2 + 3 * f + 1) / 6, f ** 3 / 6])
        return sum(weights[0][i] * weights[1][j] * dense[cells[0] + i - 1, cells[1] + j - 1] for i in range(4) for j in range(4))
    return value


def eased(positions, values, softness):
    """A smooth curve through values measured at rising positions."""
    at = np.arange(positions[0] - 4 * softness, positions[-1] + 4 * softness, softness / 8)
    smooth = gaussian_smooth(np.interp(at, positions, values), 8, False)
    return lambda position: np.interp(position, at, smooth)


def either_side(half):
    """A function of (station, z) read the same on both sides of the car."""
    return lambda s, z: half(np.abs(s), z)


def across_at(surface, x, heights, reach):
    """Stations at which the skin itself lies x inches from the centreline, at each height."""
    stations = np.linspace(*reach, 600)
    return [(float(stations[np.argmin(np.abs(surface(stations, np.full_like(stations, z))[:, 0] - x))]), float(z)) for z in heights]


def moved_out(plan, offset, forward):
    """The stock plan curve moved outwards by offset(station, z)."""
    def surface(s, z):
        point, normal = plan(s)
        flat = point + normal * offset(s, z)[:, None]
        return np.stack([flat[:, 0] * -forward, flat[:, 1], z], axis=1)
    return surface


def arch_ends(surface, arch, heights, reach):
    """Stations where the skin itself, not the plan curve, meets the wheel arch at each height."""
    arch_z, arch_y = np.array(arch).T
    stations = np.linspace(*reach, 600)
    ends = []
    for z in heights:
        y = surface(stations, np.full_like(stations, z))[:, 1]
        ends.append((float(stations[np.argmin(np.abs(y - np.interp(z, arch_z, arch_y)))]), float(z)))
    return ends


def skin_outline(ends, bottom_edge, softness=.16):
    """Arch to arch along `bottom_edge` (left to right), then up the ends and across the top."""
    return rounded_loop([*bottom_edge, *ends, *((-s, z) for s, z in reversed(ends))], softness)


class ColumnSpacing:
    """Sheet columns spread apart where a panel is plain, so its openings can afford more points."""

    def __init__(self, factors):
        stations, factor = np.array(factors).T
        self.true = np.linspace(-stations[-1], stations[-1], 8001)
        density = 1 / np.interp(np.abs(self.true), stations, factor)
        packed = np.concatenate([[0], np.cumsum((density[1:] + density[:-1]) / 2 * np.diff(self.true))])
        self.packed = packed - packed[-1] / 2

    def loop(self, points):
        return np.stack([np.interp(points[:, 0], self.true, self.packed), points[:, 1]], axis=1)

    def surface(self, surface):
        return lambda u, z: surface(np.interp(u, self.packed, self.true), z)


def mirrored(loop):
    return (loop * (-1, 1))[::-1]


def round_ended(center, half_width, half_height, spacing=.2):
    turn = np.linspace(-math.pi / 2, math.pi / 2, 40)
    end = np.stack([half_width - half_height + half_height * np.cos(turn), half_height * np.sin(turn)], axis=1)
    loop = np.vstack([end, -end, end[:1]]) + center
    return resample(loop, spacing)[:-1]


class Funnel:
    """The scooped surround from a crest in the skin inwards to an opening's edge.

    `edge` has one point for each crest point, and `depth` says how far behind the skin it lies.
    """

    def __init__(self, crest, edge, depth):
        self.crest, self.edge, self.depth = crest, edge, depth

    def mirrored(self):
        return Funnel(mirrored(self.crest), mirrored(self.edge), self.depth[::-1])

    def build(self, name, collection, plan, skin, material):
        """Loft from the crest, whose points the skin shares, in to the edge; returns that rim."""
        rows = []
        for share in np.linspace(0, 1, FUNNEL_ROWS):
            sheet = self.crest + (self.edge - self.crest) * share
            fall = share ** 2 / (2 * FUNNEL_CREST) if share < FUNNEL_CREST else share - FUNNEL_CREST / 2
            sunken = moved_out(plan, lambda s, z: skin(s, z) - self.depth * fall / (1 - FUNNEL_CREST / 2), 1)
            rows.append(sunken(sheet[:, 0], sheet[:, 1]))
        grid = np.array(rows)
        around = np.roll(grid, -1, axis=1) - np.roll(grid, 1, axis=1)
        # Loops run anticlockwise and rows run inwards, so this makes the normals face out of the car.
        normals = -np.cross(np.gradient(grid, axis=0), around)
        normals /= np.linalg.norm(normals, axis=2, keepdims=True)
        normals[0] = surface_frame(moved_out(plan, skin, 1), self.crest)[1]
        count = len(self.edge)
        faces = [(r * count + i, r * count + (i + 1) % count, (r + 1) * count + (i + 1) % count, (r + 1) * count + i)
                 for r in range(len(grid) - 1) for i in range(count)]
        add_mesh(name, collection, grid.reshape(-1, 3), normals.reshape(-1, 3), faces, material)
        return grid[-1]


def skin_panel(name, collection, surface, outline, openings, crests, columns, material, spacing, depth, edge=SKIN_EDGE):
    """A panel rolled in at its outer edge and its small openings, plain where funnels join it."""
    packed = columns.surface(surface)
    loops = [columns.loop(loop) for loop in (outline, *openings, *crests)]
    sheet, triangles = triangulate(loops[0], loops[1:], spacing, edge.clearance)
    positions, normals, _, _ = surface_frame(packed, sheet)
    all_positions, all_normals, faces = [positions], [normals], triangles.tolist()
    total, start = len(sheet), 0
    for index, loop in enumerate(loops[:len(openings) + 1]):
        order = np.arange(len(loop)) if index == 0 else np.arange(len(loop))[::-1]
        previous = start + order
        rings = rolled_edge(loop[order], packed, depth, edge)
        # The openings' own walls carry on from the roll.
        for ring_positions, ring_normals in rings if index == 0 else rings[:-1]:
            ring = total + np.arange(len(loop))
            total += len(loop)
            all_positions.append(ring_positions)
            all_normals.append(ring_normals)
            following = np.roll(np.arange(len(loop)), -1)
            faces += [(previous[i], ring[i], ring[j], previous[j]) for i, j in enumerate(following)]
            previous = ring
        start += len(loop)
    add_mesh(name, collection, np.vstack(all_positions), np.vstack(all_normals), faces, material)


def tunnel(name, collection, rim, floor, painted_depth, materials):
    """An opening's walls, from a clockwise rim: painted for a little way straight back, then dark to `floor`."""
    count = len(rim)
    painted = rim - (0, painted_depth, 0)
    tangent = np.roll(rim, -1, axis=0) - np.roll(rim, 1, axis=0)
    normals = np.cross((0, 1, 0), tangent)
    normals /= np.maximum(np.linalg.norm(normals, axis=1, keepdims=True), 1e-9)
    faces = [(i, count + i, count + (i + 1) % count, (i + 1) % count) for i in range(count)]
    for part, material, rings in (('Wall', materials['paint'], [rim, painted]), ('Tunnel', materials['backing'], [painted, floor])):
        add_mesh(f'{collection.name}_{name}_{part}', collection, np.vstack(rings), np.vstack([normals, normals]), faces, material)


def dark_hole(name, collection, rim, behind, opening, painted_depth, materials):
    """Closes an opening with walls and a dark back at the surface `behind`; the rim matches the opening's points."""
    tunnel(name, collection, rim, behind(*opening[::-1].T), painted_depth, materials)
    backing(f'{collection.name}_{name}', collection, behind, opening, 0, materials)


def rolled_rim(surface, opening, edge):
    """Where a panel's roll into an opening ends, running clockwise."""
    return rolled_edge(opening[::-1], surface, 0, edge)[-1][0]


def lenses(name, collection, surface, loop, material):
    """A flush lens in the same opening on both sides of the car."""
    for side, shape in (('L', loop), ('R', mirrored(loop))):
        panel(f'{collection.name}_{name}{side}', collection, sunk(surface, LENS_SINK), shape, [], material, .3,
              spacing=(.4, .25), edge=Edge(radius=.02, clearance=.1))
