"""Create NoPro inspired parts on the NA stock mounting surfaces.

blender -b --python-exit-code 1 --python scripts/build-nopro.py -- build/nopro

NoPro (Hiroshima, Japan) showed the S/S kit at the 1998 Tokyo Auto Salon: a smooth nose, a vented
rear bumper and a ducktail. Its GT front is the round duct one, here in the width that meets stock
fenders. Heights, stations and offsets are read from photos whose cameras were fitted to the lamps.
"""
import math
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector
from mathutils.geometry import delaunay_2d_cdt

sys.path.insert(0, str(Path(__file__).resolve().parent))
from kit_panels import (  # noqa: E402
    FRONT_ARCH, FRONT_TOP_Z, REAR_ARCH, REAR_TOP_Z, Edge, add_mesh, backing, build_kit, bumper_plan, clone_stock,
    gaussian_smooth, inside, panel, reference, resample, rolled_edge, rounded_loop, smoothstep, station_at, surface_frame, triangulate,
    valance_outline,
)

EDGE = Edge(radius=.13, clearance=.13)
RETURN = 1.5
ARCH_END_SAMPLES = 30

# S/S nose ------------------------------------------------------------------------------

SS_SPACING = (.62, .3)
# Inches outside the stock plan curve, by distance round the nose (rows) and height (columns).
SS_STATIONS = [0, 13, 19, 24, 30, 36, 42]
SS_HEIGHTS = [-8.0, -9.0, -10.5, -12.0, -13.5, -15.0, -16.5, -18.0, -19.3, -20.6]
SS_FACE = [
    [.05, .06, .02, -.12, -.3, -.5, -.72, -.95, -1.25, -1.6],
    [.05, .06, .02, -.12, -.3, -.5, -.72, -.95, -1.25, -1.6],
    [.08, .1, .03, -.16, -.4, -.68, -.98, -1.3, -1.62, -1.95],
    [.12, .15, .03, -.22, -.52, -.9, -1.3, -1.7, -2.05, -2.35],
    [.16, .18, .04, -.22, -.5, -.85, -1.22, -1.6, -1.9, -2.15],
    [.12, .13, .03, -.16, -.36, -.6, -.86, -1.1, -1.3, -1.45],
    [.03, .05, 0, -.1, -.22, -.38, -.54, -.7, -.82, -.92],
]
# The chin's face, over the plain skin and only between its two raked ends, as (height, offset).
CHIN_FACE = [(-16.6, -.74), (-17.6, -.62), (-18.4, -.42), (-19.4, -.34), (-20.6, -.42)]
CHIN_TOP_Z, CHIN_RISE = -17.0, 1.3
CHIN_END, CHIN_FACET = [(-20.4, 22.1), (-17.9, 23.7)], 1.7
SS_BOTTOM_Z = -20.35
# The nose has no molding line, so the new skin runs up over the stock one, to this top edge by station.
SMOOTH_TOP = [(0, -6.95), (31.5, -6.95), (34, -7.45), (35.8, -7.85), (36.7, -8.8), (50, -8.8)]
# There it is the stock profile with its groove smoothed out, this far proud, and easing into the new face
# between two heights. The top edge itself sinks just under the stock paint.
SMOOTH_PROUD, SMOOTH_SINK, SMOOTH_EDGE = .025, .05, .5
NOSE_EASE, REAR_EASE = (-10.8, -9.1), (-9.0, -7.7)
# Half of the mouth and the lamp recess over it, from the bottom centre round to the top centre.
SS_MOUTH = [(0, -17.4), (6, -17.3), (11, -16.95), (14.6, -16.5), (16.1, -15.7), (16.65, -14.65), (16.0, -13.55),
            (14.6, -13.0), (12, -12.92), (5.62, -12.92), (5.62, -9.0), (0, -9.0)]
SS_THROAT = {'floor': (3.4, .75, .85), 'roof': (3.4, .1, 0)}
SS_BACK_OFFSET = -4.6
# The two vanes in the mouth: place along the car's width, then depth behind the stock face at each end.
VANE_X, VANE_TOP, VANE_BASE, VANE_CHORD, VANE_WIDTH = 5.95, (-12.5, -2.3), (-17.1, -3.6), 1.9, .8
# Rectangular fog lamps: centre across, height, half sizes, corner radius, and face depth.
FOG_X, FOG_Z, FOG_HALF, FOG_RADIUS, FOG_FACE_OFFSET, FOG_BODY = 2.76, -11.05, (2.48, 1.85), .5, -.3, 2.6
FOG_FRAME = .3
# The canard's fixing line as (station, height), and its free tip.
CANARD_REAR, CANARD_FRONT, CANARD_TIP = (37.5, -12.65), (24.7, -17.55), (29.3, 144.5, -18.55)
CANARD_THICKNESS, CANARD_TIP_SHARE = .13, .52

# GT front ------------------------------------------------------------------------------

GT_SPACING = (.62, .3)
GT_STATIONS = [0, 14, 20, 25, 30, 36, 42]
GT_HEIGHTS = [-8.0, -9.0, -10.5, -12.0, -14.0, -16.0, -18.0, -20.0, -22.6]
GT_FACE = [
    [0, .05, .05, 0, -.3, -.7, -1.1, -1.55, -2.1],
    [0, .05, .05, 0, -.3, -.7, -1.1, -1.55, -2.1],
    [0, .05, .05, 0, -.3, -.65, -1.05, -1.45, -1.9],
    [0, .05, .04, -.02, -.28, -.6, -.95, -1.3, -1.7],
    [0, .04, .03, -.05, -.25, -.5, -.8, -1.1, -1.4],
    [0, .03, 0, -.08, -.22, -.4, -.55, -.7, -.85],
    [0, .02, 0, -.06, -.16, -.28, -.38, -.46, -.55],
]
GT_MOUTH = [(0, -20.05), (7, -20.0), (11.6, -19.75), (14.7, -18.2), (16.3, -15.4), (16.0, -13.2), (14.4, -12.05), (9, -11.8), (0, -11.75)]
GT_THROAT = {'floor': (4.2, .85, .7), 'roof': (4.0, .14, 0)}
GT_BACK_OFFSET = -7.5
DUCT_X, DUCT_Z, DUCT_RADIUS, DUCT_DEPTH = 20.75, -15.75, 3.3, 3.2
# The raised ring's outer edge, from over the duct, round it and down into the lip.
RING = [(0, -10.3), (12, -10.35), (18.0, -10.5), (21.4, -10.75), (24.2, -11.7), (26.1, -13.6), (26.75, -15.8),
        (26.1, -18.1), (24.2, -20.2), (21.8, -21.45), (18.6, -22.4), (13, -23.6), (0, -24.5)]
RING_FALL, RING_OVERSHOOT = 1.6, .16
# How far the corner falls behind the ring, by height; it comes back out towards the wheel.
CORNER_SINK = [(-10.6, 0), (-12, .5), (-14, 1.35), (-17, 2.3), (-20, 2.9), (-22, 3.0)]
CORNER_RETURN = (31, 41.5, .62)
# The flat shelf along the foot of the corner: top edge by station, how far out its edge stands.
SHELF_TOP = [(17, -21.9), (24, -21.7), (30, -21.4), (36, -21.05), (44, -20.7)]
SHELF_FACE = [(17, -2.6), (20, -1.75), (25, -.85), (30, -.35), (36, -.15), (44, -.3)]
SHELF_START, SHELF_SLOPE, SHELF_ROOT, SHELF_COLUMNS = 17.5, .32, .5, 60
GT_LOWER_EDGE = [(0, -22.4), (20, -22.38), (30, -22.2), (42, -21.95)]

# S/S rear bumper -----------------------------------------------------------------------

REAR_SPACING = (.75, .34)
REAR_STATIONS = [0, 15, 24, 30, 36, 46]
REAR_HEIGHTS = [-6.3, -7.2, -9, -10.5, -12, -13, -14.5, -15.5, -16.8]
REAR_FACE = [
    [-.55, .02, .02, -.08, -.28, -.5, -.9, -1.35, -2.1],
    [-.55, .02, .02, -.08, -.28, -.5, -.9, -1.35, -2.1],
    [-.55, .02, .02, -.1, -.32, -.56, -1.0, -1.45, -2.15],
    [-.4, .02, .02, -.12, -.36, -.6, -1.05, -1.45, -2.0],
    [-.3, .02, .02, -.12, -.34, -.55, -.95, -1.25, -1.7],
    [-.25, .02, 0, -.12, -.3, -.48, -.8, -1.05, -1.4],
]
REAR_SMOOTH_TOP_Z = -6.45
# A raised panel across the back, cut off below by a long wedge shaped channel round a black slot.
PANEL_HALF_WIDTH, PANEL_HEIGHT, PANEL_EDGE = 24.5, .24, 1.3
CHANNEL_HALF_WIDTH, CHANNEL_TOP_Z, CHANNEL_BOTTOM_Z, CHANNEL_END_BOTTOM_Z = 24.1, -12.0, -12.95, -12.6
CHANNEL_DEPTH, SLOT_HALF_WIDTH, SLOT_DEPTH = (.12, 1.15), 6.5, 2.3
# Four slanted vents behind each wheel, as (station at the top, station at the bottom).
VENTS = [(42.1, 40.0), (40.2, 38.05), (38.35, 36.15), (36.5, 34.3)]
VENT_TOP_Z, VENT_BOTTOM_Z, VENT_WIDTH, VENT_BOW, VENT_DEPTH = -9.75, -14.95, 1.12, .22, 1.1
REAR_LOWER_EDGE = [(-46, -16.75), (-34, -16.4), (-25, -16.05), (0, -16.1), (8, -16.0), (15.5, -14.75), (18.6, -13.75),
                   (21.9, -13.35), (24.4, -13.8), (25.6, -15.2), (26.3, -16.1), (34, -16.4), (46, -16.75)]
EXHAUST_STATION = 21.9
TIP_Z, TIP_INSET, TIP_RADIUS, TIP_LENGTH, TIP_WALL = -15.75, .3, 1.7, 7.0, .14
FLOOR_EDGE, FLOOR_HALF_WIDTH, UNDERTRAY_Z = (8.9, -19.2), 23.4, -15.9

# Ducktail ------------------------------------------------------------------------------

TAIL_HALF_WIDTH, TAIL_COLUMNS = 20.55, 60
# Height of the trailing edge from the centre out, and how far it hangs behind the lid's rear face.
TAIL_EDGE = [(0, 7.82), (4, 7.79), (8, 7.65), (12, 7.38), (15.5, 6.98), (18, 6.42), (19.6, 5.85), (20.55, 5.42)]
TAIL_HANG = [(0, .85), (12, .85), (17, .7), (19.5, .35), (20.55, .12)]
# Length on the lid ahead of its rear face, and how sharply it kicks up.
TAIL_LENGTH, TAIL_KICK = [(0, 6.4), (12, 6.0), (18, 4.6), (20.55, 3.0)], 2.1
TAIL_EDGE_RADIUS, TAIL_SKIN, TAIL_SEAT = .13, .05, .04
# Below this the tail only skins the lid's rear face. The brake light is set in that skin, over the stock one.
TAIL_ROOT_Z, TAIL_END_SINK = 5.62, .14
BRAKE_Z, BRAKE_HALF_WIDTH, BRAKE_HALF_HEIGHT, BRAKE_PROUD = 4.76, 3.0, .5, .07


def table(rows, columns, values, softness):
    """A function (row, column) running smoothly through a table; columns run from the top down."""
    columns, values = columns[::-1], np.array(values)[:, ::-1]
    grids = [np.arange(axis[0] - 4, axis[-1] + 4, step / 4) for axis, step in zip((rows, columns), softness)]
    dense = np.array([np.interp(grids[1], columns, row) for row in values])
    dense = np.array([np.interp(grids[0], rows, column) for column in dense.T]).T
    dense = gaussian_smooth(gaussian_smooth(dense, 4, False).T, 4, False).T
    slopes = [grid[1] - grid[0] for grid in grids]

    def value(row, column):
        cells, weights = [], []
        for at, grid, step in zip((row, column), grids, slopes):
            position = np.clip((at - grid[0]) / step, 1, len(grid) - 3.001)
            cell = position.astype(int)
            f = position - cell
            cells.append(cell)
            weights.append([(1 - f) ** 3 / 6, (3 * f ** 3 - 6 * f ** 2 + 4) / 6, (-3 * f ** 3 + 3 * f ** 2 + 3 * f + 1) / 6, f ** 3 / 6])
        return sum(weights[0][i] * weights[1][j] * dense[cells[0] + i - 1, cells[1] + j - 1] for i in range(4) for j in range(4))
    return value


def curve(points, softness):
    """A smooth curve through (position, value) pairs."""
    at, values = np.array(sorted(points)).T
    grid = np.arange(at[0] - 5, at[-1] + 5, .05)
    # Mirrored ends keep the slope, so the curve still reaches its last points.
    smooth = gaussian_smooth(np.interp(grid, at, values), softness / .05, False)
    return lambda x: np.interp(x, grid, smooth)


def place(plan, s, offset, z, forward):
    point, normal = plan(s)
    flat = point + normal * np.asarray(offset)[..., None]
    return np.stack([flat[..., 0] * -forward, flat[..., 1], np.broadcast_to(z, flat[..., 0].shape)], axis=-1)


def moved_out(plan, offset, forward):
    """The stock plan curve moved outwards by offset(station, z)."""
    return lambda s, z: place(plan, s, offset(s, z), z, forward)


def mirrored(loop):
    return (loop * (-1, 1))[::-1]


def whole(half):
    """A symmetric closed outline from its bottom centre to its top centre on one side."""
    half = np.array(half, dtype=float)
    return [*half, *((half * (-1, 1))[::-1][1:-1])]


def spread(points, spacing):
    """Points kept only where they are `spacing` clear of the ones before them."""
    kept = []
    for point in points:
        if not kept or np.min(np.linalg.norm(np.array(kept) - point, axis=1)) > spacing:
            kept.append(point)
    return np.array(kept)


def guided_sheet(outline, holes, spacing, edge, guides):
    """The panel's sheet with rows of points along the surface's own creases."""
    points, triangles = triangulate(outline, holes, spacing, edge.clearance)
    if not len(guides):
        return points, triangles
    border = np.vstack([outline, *holes])
    guides = spread(guides, .11)
    near = np.array([np.min(np.linalg.norm(border - point, axis=1)) for point in guides])
    guides = guides[near > edge.clearance]
    loose = points[len(border):]
    clear = np.array([np.min(np.linalg.norm(guides - point, axis=1)) for point in loose])
    return retriangulate(outline, holes, np.vstack([guides, loose[clear > .2]]))


def retriangulate(outline, holes, loose):
    loops = [outline, *holes]
    inner = inside(loose, outline)
    for hole in holes:
        inner &= ~inside(loose, hole)
    points = np.vstack([*loops, loose[inner]])
    edges, start = [], 0
    for loop in loops:
        edges += [(start + i, start + (i + 1) % len(loop)) for i in range(len(loop))]
        start += len(loop)
    _, _, faces, origins, _, _ = delaunay_2d_cdt([Vector(p) for p in points], edges, [], 0, 1e-6)
    triangles = np.array([[origins[i][0] for i in face] for face in faces])
    centers = points[triangles].mean(axis=1)
    keep = inside(centers, outline)
    for hole in holes:
        keep &= ~inside(centers, hole)
    return points, triangles[keep]


def skin_panel(name, collection, surface, outline, holes, spacing, guides, material):
    """The painted skin: its outer edge rolls and returns, its openings only roll, as they carry on into walls."""
    sheet, triangles = guided_sheet(outline, holes, spacing, EDGE, guides)
    positions, normals, _, _ = surface_frame(surface, sheet)
    all_positions, all_normals, faces = [positions], [normals], triangles.tolist()
    total, start = len(sheet), 0
    for index, loop in enumerate([outline, *holes]):
        order = np.arange(len(loop)) if index == 0 else np.arange(len(loop))[::-1]
        previous = start + order
        rings = rolled_edge(loop[order], surface, RETURN, EDGE)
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


def loft(name, collection, rows, material, towards=None):
    """A closed tube through rows of rings, shaded to face its own middle (or a given way)."""
    grid = np.array(rows)
    count = grid.shape[1]
    around = np.roll(grid, -1, axis=1) - np.roll(grid, 1, axis=1)
    normals = np.cross(around, np.gradient(grid, axis=0))
    normals /= np.maximum(np.linalg.norm(normals, axis=2, keepdims=True), 1e-9)
    inwards = grid.mean(axis=1, keepdims=True) - grid if towards is None else np.broadcast_to(towards, grid.shape)
    faces = [(r * count + i, r * count + (i + 1) % count, (r + 1) * count + (i + 1) % count, (r + 1) * count + i)
             for r in range(len(grid) - 1) for i in range(count)]
    if np.sum(normals * inwards) < 0:
        normals = -normals
        faces = [face[::-1] for face in faces]
    add_mesh(name, collection, grid.reshape(-1, 3), normals.reshape(-1, 3), faces, material)


def rim_of(surface, opening):
    """Where the skin's roll into an opening ends, in the opening's own order."""
    return rolled_edge(opening[::-1], surface, 0, EDGE)[-1][0][::-1]


def throat(name, collection, plan, surface, opening, values, back_offset, materials):
    """An opening's painted walls and dark depth. `values`: for floor and roof, how deep the walls run,
    how much of that is painted, and how far the floor climbs on the way in."""
    middle = (opening[:, 1].max() + opening[:, 1].min()) / 2
    low = gaussian_smooth(smoothstep((middle - opening[:, 1]) / (middle - opening[:, 1].min()) * 1.2), 5, True)
    depth, share, climb = (values['roof'][i] + (values['floor'][i] - values['roof'][i]) * low for i in range(3))
    rim = rim_of(surface, opening)
    inner = np.stack([opening[:, 0] * (1 - .05 * low), opening[:, 1] + climb], axis=1)
    frame = surface_frame(surface, opening)[1] * (1, 1, 0)
    inward = -frame / np.linalg.norm(frame, axis=1, keepdims=True)
    flat = surface(inner[:, 0], opening[:, 1]) * (1, 1, 0) + np.stack([0 * climb, 0 * climb, inner[:, 1]], axis=1)
    end = flat + inward * depth[:, None]
    split = rim + (end - rim) * share[:, None]
    loft(f'{collection.name}_{name}_Wall', collection, [rim + (split - rim) * u for u in np.linspace(0, 1, 5)], materials['paint'])
    back = place(plan, inner[:, 0], np.full(len(inner), back_offset), inner[:, 1], 1)
    loft(f'{collection.name}_{name}_Tunnel', collection, [split, (split + back) / 2, back], materials['backing'])
    backing(f'{collection.name}_{name}', collection, moved_out(plan, lambda s, z: 0 * z + back_offset, 1), rounded_loop(inner, .02, .4), 0, materials)


def filleted(corners, radius, along=6, around=5):
    """A closed ring through corners (n, 3) with rounded corners, always the same number of points."""
    ring = []
    for i, corner in enumerate(corners):
        before, after = corners[i - 1] - corner, corners[(i + 1) % len(corners)] - corner
        reach = [min(radius, np.linalg.norm(side) * .45) / max(np.linalg.norm(side), 1e-6) for side in (before, after)]
        start, end = corner + before * reach[0], corner + after * reach[1]
        ring += [(1 - u) ** 2 * start + 2 * u * (1 - u) * corner + u * u * end for u in np.linspace(0, 1, around)]
        far = corners[(i + 1) % len(corners)] - after * min(radius / max(np.linalg.norm(after), 1e-6), .45)
        ring += [end + (far - end) * u for u in np.linspace(0, 1, along + 2)[1:-1]]
    return np.array(ring)


def ring_mesh(name, collection, grid, material, capped=True):
    """A skin through closed rings (rows, points, 3), facing out, with a flat fan over each end."""
    grid = np.array(grid)
    rows, columns = grid.shape[:2]
    around = np.roll(grid, -1, axis=1) - np.roll(grid, 1, axis=1)
    normals = np.cross(around, np.gradient(grid, axis=0))
    normals /= np.maximum(np.linalg.norm(normals, axis=2, keepdims=True), 1e-9)
    outward = np.sum(normals * (grid - grid.mean(axis=1, keepdims=True)))
    normals *= np.sign(outward)
    faces = [(i * columns + j, i * columns + (j + 1) % columns, (i + 1) * columns + (j + 1) % columns, (i + 1) * columns + j)
             for i in range(rows - 1) for j in range(columns)]
    positions, shading = [grid.reshape(-1, 3)], [normals.reshape(-1, 3)]
    for row, inner in ((0, 1), (rows - 1, rows - 2)) if capped else ():
        start = sum(map(len, positions))
        centre = grid[row].mean(axis=0)
        direction = centre - grid[inner].mean(axis=0)
        positions.append(np.vstack([grid[row], centre]))
        shading.append(np.tile(direction / np.linalg.norm(direction), (columns + 1, 1)))
        fan = [(start + columns, start + j, start + (j + 1) % columns) for j in range(columns)]
        faces += [face[::-1] for face in fan] if row == 0 else fan
    if outward < 0:
        faces = [face[::-1] for face in faces]
    add_mesh(name, collection, np.vstack(positions), np.vstack(shading), faces, material)


class StockProfile:
    """How far the stock bumper stands outside its own plan curve near its molding line, by (station, z)."""

    def __init__(self, slot, plan, forward, top_z, bottom_z, reach):
        stock = reference(['Stock • ' + slot])
        self.bottom_z = bottom_z
        stations, heights = np.arange(0, reach + .1, .25), np.arange(bottom_z, top_z + .01, .05)
        offsets = np.zeros((len(stations), len(heights)))
        for i, s in enumerate(stations):
            point, normal = plan(s)
            row = np.full(len(heights), np.nan)
            for j, z in enumerate(heights):
                start = Vector((*(point + normal * 5), z))
                hit, *_ = stock.ray_cast(start, Vector((*-normal, 0)), 9)
                row[j] = 5 - (hit - start).length if hit else np.nan
            known = ~np.isnan(row)
            offsets[i] = np.interp(heights, heights[known], row[known]) if known.any() else offsets[i - 1]
        both = lambda values, along, up: gaussian_smooth(gaussian_smooth(values, along / .25, False).T, up / .05, False).T
        smooth = both(offsets, 1.0, .32)
        # Lift the smoothed profile wherever the stock paint would still show through it.
        short = np.maximum(offsets - smooth, 0)
        for axis, reach_cells in ((0, 6), (1, 5)):
            short = np.max([np.roll(np.pad(short, [(reach_cells, reach_cells) if a == axis else (0, 0) for a in (0, 1)], 'edge'), k, axis=axis)
                            for k in range(-reach_cells, reach_cells + 1)], axis=0)
            short = short[reach_cells:-reach_cells] if axis == 0 else short[:, reach_cells:-reach_cells]
        self.paint, self.smooth = both(offsets, .4, .05), smooth + both(short, .8, .15) + SMOOTH_PROUD

    def read(self, values, s, z):
        row = np.clip(np.abs(s) / .25, 0, len(values) - 1.001)
        column = np.clip((z - self.bottom_z) / .05, 0, values.shape[1] - 1.001)
        i, j = row.astype(int), column.astype(int)
        a, b = row - i, column - j
        return ((1 - a) * (1 - b) * values[i, j] + a * (1 - b) * values[i + 1, j]
                + (1 - a) * b * values[i, j + 1] + a * b * values[i + 1, j + 1])


def bottom_run(plan, arch, lower, count=130):
    reach = station_at(plan, 1, arch[0][1]) - 1
    stations, heights = np.array(lower).T
    signed = stations[0] < 0
    return [(s, float(np.interp(s if signed else abs(s), stations, heights))) for s in np.linspace(-reach, reach, count)]


# S/S nose ------------------------------------------------------------------------------

def over_molding(offset, stock, top, ease):
    """The new face, easing into the smoothed stock profile above, with its top edge sunk under the paint."""
    low, high = ease

    def value(s, z):
        upper = smoothstep((z - low) / (high - low))
        edge = smoothstep((z - top(np.abs(s))) / SMOOTH_EDGE + 1)
        skin = offset(s, z) * (1 - upper) + stock.read(stock.smooth, s, z) * upper
        return skin * (1 - edge) + (stock.read(stock.paint, s, z) - SMOOTH_SINK) * edge
    return value


def molding_guides(top, reach):
    """Close rows of points where the skin comes out from under the stock paint."""
    s = np.arange(-reach, reach, .24)
    return np.vstack([np.stack([s, top(np.abs(s)) - drop], axis=1) for drop in (.1, .22, .34, .46, .58, .75, .95)])


def ss_offset():
    plain = table(SS_STATIONS, SS_HEIGHTS, SS_FACE, (3.0, .7))
    chin = curve(CHIN_FACE, .3)
    end_heights, ends = np.array(CHIN_END).T

    def value(s, z):
        s = np.abs(s)
        inboard = smoothstep((np.interp(z, end_heights, ends) - s) / CHIN_FACET + .5)
        share = inboard * smoothstep((CHIN_TOP_Z - z) / CHIN_RISE + .15)
        return plain(s, z) * (1 - share) + chin(z) * share
    return value


def chin_guides():
    heights = np.linspace(-20.2, -17.2, 20)
    line = np.interp(heights, *np.array(CHIN_END).T)
    rows = [np.stack([side * (line + CHIN_FACET * step), heights], axis=1) for step in (-.5, -.25, 0, .25, .5) for side in (1, -1)]
    return np.vstack(rows)


def ss_outline(plan, top):
    arch_z, arch_y = zip(*FRONT_ARCH)
    ends = [(station_at(plan, 1, np.interp(z, arch_z, arch_y)), z) for z in np.linspace(SS_BOTTOM_Z, FRONT_TOP_Z, ARCH_END_SAMPLES)]
    crown = [(s, float(top(abs(s)))) for s in np.linspace(ends[-1][0] - .4, -ends[-1][0] + .4, 200)]
    bottom = bottom_run(plan, FRONT_ARCH, [(0, SS_BOTTOM_Z), (45, SS_BOTTOM_Z)])
    return rounded_loop([*bottom, *ends, *crown, *((-s, z) for s, z in reversed(ends))], .14)


def rounded_rectangle(half_width, half_height, radius, count=9):
    turn = np.linspace(0, math.pi / 2, count)
    corner = np.stack([half_width - radius + radius * np.cos(turn), half_height - radius + radius * np.sin(turn)], axis=1)
    quarters = [corner, corner[::-1] * (-1, 1), -corner, corner[::-1] * (1, -1)]
    return np.vstack(quarters)


def fog_glass():
    """The clear lens the kits' other lamps use."""
    glass = bpy.data.materials.get('Miata_Lens_Driving') or bpy.data.materials.new('Miata_Lens_Driving')
    glass.use_nodes = True
    shader = glass.node_tree.nodes['Principled BSDF']
    shader.inputs['Base Color'].default_value = (.93, .95, .97, 1)
    shader.inputs['Metallic'].default_value = .15
    shader.inputs['Roughness'].default_value = .16
    return glass


def fog_lamp(name, collection, centre, materials):
    """A rectangular lamp: rounded bright frame, fluted glass and a dark body behind."""
    def ring(inset, depth):
        loop = rounded_rectangle(FOG_HALF[0] - inset, FOG_HALF[1] - inset, max(FOG_RADIUS - inset, .12))
        return centre + np.stack([loop[:, 0], 0 * loop[:, 0] + depth, loop[:, 1]], axis=1)
    frame = [(0, -.45), (0, -.05), (.03, .05), (.1, .1), (.18, .09), (.25, 0), (FOG_FRAME, -.14)]
    ring_mesh(name + '_Frame', collection, [ring(*step) for step in frame], materials['chrome'], capped=False)
    ring_mesh(name + '_Body', collection, [ring(.04, -.45), ring(.3, -1.4), ring(.7, -FOG_BODY)], materials['backing'])
    half = np.array(FOG_HALF) - FOG_FRAME + .02
    x, z = np.meshgrid(np.linspace(-half[0], half[0], 61), np.linspace(-half[1], half[1], 13), indexing='ij')
    bulge = .1 * (1 - (x / half[0]) ** 2) * (1 - (z / half[1]) ** 2) - .13
    positions = centre + np.stack([x, bulge, z], axis=-1).reshape(-1, 3)
    # The flutes are in the shading only.
    flute = .38 * np.sin(x * 2 * math.pi / .42)
    normals = np.stack([flute + .06 * x, 1 + 0 * x, .1 * z], axis=-1).reshape(-1, 3)
    normals /= np.linalg.norm(normals, axis=1, keepdims=True)
    columns = z.shape[1]
    faces = [(i * columns + j, i * columns + j + 1, (i + 1) * columns + j + 1, (i + 1) * columns + j)
             for i in range(len(x) - 1) for j in range(columns - 1)]
    add_mesh(name + '_Lens', collection, positions, normals, faces, fog_glass())


def vane(name, collection, side, front_y, material):
    rows = []
    for u in np.linspace(0, 1, 6):
        z = VANE_TOP[0] + (VANE_BASE[0] - VANE_TOP[0]) * u
        front = front_y + VANE_TOP[1] + (VANE_BASE[1] - VANE_TOP[1]) * u
        half = VANE_WIDTH / 2 * (1 + .25 * u)
        corners = [(-half, 0), (half, 0), (half * .8, -VANE_CHORD), (-half * .8, -VANE_CHORD)]
        rows.append(filleted(np.array([(side * VANE_X + x, front + y, z) for x, y in corners]), .18, 3, 5))
    ring_mesh(name, collection, rows, material)


def canard(name, collection, surface, side, materials):
    """A flat triangular plate screwed to the corner along its long edge, its tip standing free."""
    shares = np.linspace(.012, .988, 41)
    station = CANARD_REAR[0] + (CANARD_FRONT[0] - CANARD_REAR[0]) * shares
    height = CANARD_REAR[1] + (CANARD_FRONT[1] - CANARD_REAR[1]) * shares
    fixed, outward, _, _ = surface_frame(surface, np.stack([-side * station, height], axis=1))
    tip = np.array([side * CANARD_TIP[0], *CANARD_TIP[1:]])
    knee = np.interp(shares, [0, CANARD_TIP_SHARE, 1], [0, 1, 0])
    # Round the free corner off a little.
    knee = gaussian_smooth(knee, 1.2, False)
    anchor = np.where((shares < CANARD_TIP_SHARE)[:, None], fixed[0], fixed[-1])
    rows = []
    for foot, out, start, reach in zip(fixed, outward, anchor, knee):
        free = start + (tip - start) * reach
        free = free if np.linalg.norm(free - foot) > .3 else foot + (free - foot) / max(np.linalg.norm(free - foot), 1e-6) * .3
        span = free - foot
        up = np.cross(span, fixed[-1] - fixed[0])
        up *= np.sign(up[2]) / np.linalg.norm(up) * CANARD_THICKNESS / 2
        root = foot - out * .12
        rows.append(filleted(np.array([root + up, free + up, free - up, root - up]), .05, 8, 4))
    ring_mesh(name, collection, rows, materials['paint'])
    for index, share in enumerate((.1, .5, .9)):
        at = int(round(share * 40))
        turn = np.linspace(0, 2 * math.pi, 14, endpoint=False)
        out = outward[at]
        across = np.cross(out, (0, 0, 1))
        across /= np.linalg.norm(across)
        rise = np.cross(across, out)
        centre = fixed[at] + rise * .36
        disc = across[None] * np.cos(turn)[:, None] + rise[None] * np.sin(turn)[:, None]
        ring_mesh(f'{name}_Screw{index}', collection, [centre + disc * r + out * d for r, d in ((.17, -.05), (.17, .05), (.1, .1), (.01, .11))],
                  materials['mesh'], capped=False)


def ss_nose(collection, materials):
    clone_stock('bumper-front', collection, FRONT_TOP_Z)
    remove_side_markers(collection)
    plan = bumper_plan('bumper-front', -9.5, 1, 132.5)
    top = curve(SMOOTH_TOP, .25)
    skin = over_molding(ss_offset(), StockProfile('bumper-front', plan, 1, -6.6, -11.0, 41), top, NOSE_EASE)
    surface = moved_out(plan, skin, 1)
    mouth = rounded_loop(whole(SS_MOUTH), .28, .3)
    guides = np.vstack([chin_guides(), molding_guides(top, 42)])
    skin_panel(collection.name + '_Bumper', collection, surface, ss_outline(plan, top), [mouth], SS_SPACING, guides,
               materials['paint'])
    throat('Mouth', collection, plan, surface, mouth, SS_THROAT, SS_BACK_OFFSET, materials)
    front_y = plan(0.)[0][1]
    for name, side in (('R', 1), ('L', -1)):
        vane(f'{collection.name}_Vane{name}', collection, side, front_y, materials['paint'])
        fog_lamp(f'{collection.name}_Fog{name}', collection, np.array([side * FOG_X, front_y + FOG_FACE_OFFSET, FOG_Z]), materials)
        canard(f'{collection.name}_Canard{name}', collection, surface, side, materials)


def remove_side_markers(collection):
    """Neither front has the US side marker."""
    for obj in [obj for obj in collection.objects if 'Lamp_Amber' in obj.name]:
        collection.objects.unlink(obj)


# GT front ------------------------------------------------------------------------------

def ring_line():
    return resample(gaussian_smooth(resample(np.array(RING), .1), 6, False), .1)


def beyond_ring(s, z, line):
    """Distance outboard of the ring's edge, negative inside it."""
    flat = np.stack([np.abs(s).ravel(), np.asarray(z, dtype=float).ravel()], axis=1)
    tangent = np.gradient(line, axis=0)
    outward = np.stack([-tangent[:, 1], tangent[:, 0]], axis=1)
    outward /= np.linalg.norm(outward, axis=1, keepdims=True)
    distance = np.zeros(len(flat))
    for i in range(0, len(flat), 4096):
        gaps = flat[i:i + 4096, None] - line[None]
        lengths = np.linalg.norm(gaps, axis=2)
        nearest = lengths.argmin(axis=1)
        rows = np.arange(len(nearest))
        side = np.sum(gaps[rows, nearest] * outward[nearest], axis=1)
        distance[i:i + 4096] = lengths[rows, nearest] * np.sign(side)
    return distance.reshape(np.shape(s))


def gt_offset():
    plain = table(GT_STATIONS, GT_HEIGHTS, GT_FACE, (3.0, .8))
    line = ring_line()
    sink = curve(CORNER_SINK, .5)
    start, end, back = CORNER_RETURN

    def value(s, z):
        s, z = np.broadcast_arrays(np.abs(np.asarray(s, dtype=float)), np.asarray(z, dtype=float))
        face = plain(s, z)
        beyond = beyond_ring(s, z, line)
        fall = smoothstep(beyond / RING_FALL)
        crest = RING_OVERSHOOT * np.exp(-((beyond + .35) / .5) ** 2) * smoothstep((-11.5 - z) / 2)
        towards_wheel = 1 - back * smoothstep((s - start) / (end - start))
        return face + crest - fall * np.maximum(sink(z), 0) * towards_wheel
    return value


def splitter(name, collection, plan, offset, side, material):
    """The shelf along the foot of a corner, growing out of the lip and ending at the wheel arch."""
    top, face = curve(SHELF_TOP, 1.0), curve(SHELF_FACE, 1.0)
    bottom_at, bottom = np.array(GT_LOWER_EDGE).T
    end = station_at(plan, 1, FRONT_ARCH[0][1])
    rows = []
    for s in np.linspace(SHELF_START, end, SHELF_COLUMNS):
        high, low, out = float(top(s)), float(np.interp(s, bottom_at, bottom)) - EDGE.radius, float(face(s))
        root = float(offset(np.array([s]), np.array([high]))[0]) - SHELF_ROOT
        depths = np.array([root, out, out - .06, root])
        heights = np.array([high + SHELF_SLOPE * (out - root), high, low, low])
        rows.append(filleted(place(plan, np.full(4, -side * s), depths, heights, 1), .11, 8, 5))
    ring_mesh(name, collection, rows, material)


def gt_guides():
    line = ring_line()
    tangent = np.gradient(line, axis=0)
    outward = np.stack([-tangent[:, 1], tangent[:, 0]], axis=1)
    outward /= np.linalg.norm(outward, axis=1, keepdims=True)
    rows = [(line + outward * step)[::2] for step in (0, .3, .6, .9, 1.3, 1.7, -.35, -.7)]
    half = np.vstack(rows)
    return np.vstack([half, half * (-1, 1)])


def duct_opening(surface, side):
    """A true circle in front view, mapped back to the sheet."""
    angles = np.linspace(0, 2 * math.pi, 72, endpoint=False)
    stations = np.arange(12, 34, .1)
    points = []
    for x, z in zip(DUCT_X + DUCT_RADIUS * np.cos(angles), DUCT_Z + DUCT_RADIUS * np.sin(angles)):
        reach = np.abs(surface(stations, np.full(len(stations), z))[:, 0])
        points.append((side * np.interp(x, np.maximum.accumulate(reach), stations), z))
    return np.array(points[::side])


def round_duct(name, collection, surface, opening, materials):
    """A short tube running straight back: painted at its mouth, then dark."""
    rim = rim_of(surface, opening)
    deepest = rim[:, 1].min() - DUCT_DEPTH
    centre = np.array([rim[:, 0].mean(), 0, rim[:, 2].mean()])
    end = centre + (rim - centre) * (.8, 0, .8) + (0, deepest, 0)
    painted = rim + (end - rim) * .12
    loft(f'{collection.name}_{name}_Wall', collection, [rim, (rim + painted) / 2, painted], materials['paint'])
    loft(f'{collection.name}_{name}_Tunnel', collection, [painted, (painted + end) / 2, end], materials['backing'])
    count = len(end)
    middle = end.mean(axis=0)
    fan = [(count, i, (i + 1) % count) for i in range(count)]
    if np.cross(end[0] - middle, end[1] - middle)[1] < 0:
        fan = [face[::-1] for face in fan]
    add_mesh(f'{collection.name}_{name}_Backing', collection, np.vstack([end, middle]), np.tile([0., 1, 0], (count + 1, 1)), fan, materials['backing'])


def gt_front(collection, materials):
    clone_stock('bumper-front', collection, FRONT_TOP_Z)
    remove_side_markers(collection)
    plan = bumper_plan('bumper-front', -9.5, 1, 132.5)
    offset = gt_offset()
    surface = moved_out(plan, offset, 1)
    mouth = rounded_loop(whole(GT_MOUTH), .75, .3)
    ducts = {'DuctR': duct_opening(surface, -1), 'DuctL': duct_opening(surface, 1)}
    outline = valance_outline(plan, FRONT_TOP_Z, GT_LOWER_EDGE[-1][1], FRONT_ARCH, bottom_run(plan, FRONT_ARCH, GT_LOWER_EDGE))
    skin_panel(collection.name + '_Bumper', collection, surface, outline, [mouth, *ducts.values()], GT_SPACING, gt_guides(), materials['paint'])
    throat('Mouth', collection, plan, surface, mouth, GT_THROAT, GT_BACK_OFFSET, materials)
    for name, opening in ducts.items():
        round_duct(name, collection, surface, opening, materials)
    for name, side in (('R', 1), ('L', -1)):
        splitter(f'{collection.name}_Splitter{name}', collection, plan, offset, side, materials['paint'])


# S/S rear bumper -----------------------------------------------------------------------

def rear_offset():
    face = table(REAR_STATIONS, REAR_HEIGHTS, REAR_FACE, (3.0, .5))

    def value(s, z):
        s = np.abs(s)
        panel = smoothstep((PANEL_HALF_WIDTH - s) / PANEL_EDGE + .5) * smoothstep((-7.4 - z) / 3.6) * smoothstep((z + 12.9) / .5)
        return face(s, z) + PANEL_HEIGHT * panel
    return value


def vent_opening(top, bottom):
    share = np.linspace(0, 1, 24)
    line = np.stack([top + (bottom - top) * share - VENT_BOW * np.sin(math.pi * share), VENT_TOP_Z + (VENT_BOTTOM_Z - VENT_TOP_Z) * share], axis=1)
    tangent = np.gradient(line, axis=0)
    tangent /= np.linalg.norm(tangent, axis=1, keepdims=True)
    across = np.stack([-tangent[:, 1], tangent[:, 0]], axis=1) * VENT_WIDTH / 2
    turn = np.linspace(0, math.pi, 9)[1:-1]
    caps = [line[i] + across[i] * side * np.cos(turn)[:, None] + tangent[i] * side * VENT_WIDTH / 2 * np.sin(turn)[:, None] for i, side in ((-1, 1), (0, -1))]
    return rounded_loop([*(line + across), *caps[0], *(line - across)[::-1], *caps[1]], .04, .2)


def dark_opening(name, collection, surface, opening, depth, materials, painted=.3):
    """Walls straight back behind an opening's roll, and a dark floor."""
    rim = rim_of(surface, opening)
    normal = surface_frame(surface, opening)[1] * (1, 1, 0)
    end = rim - normal / np.linalg.norm(normal, axis=1, keepdims=True) * depth
    split = rim + (end - rim) * painted
    loft(f'{collection.name}_{name}_Wall', collection, [rim, split], materials['paint'])
    loft(f'{collection.name}_{name}_Tunnel', collection, [split, end], materials['backing'])
    sheet, triangles = triangulate(opening, [], (.8, .8), .2)
    positions, normals, _, _ = surface_frame(surface, sheet)
    level = normals * (1, 1, 0)
    level /= np.linalg.norm(level, axis=1, keepdims=True)
    add_mesh(f'{collection.name}_{name}_Backing', collection, positions - level * (depth + EDGE.radius - .01), level, triangles, materials['backing'])


def channel_loop():
    half = [(0, CHANNEL_BOTTOM_Z), (SLOT_HALF_WIDTH + 1.5, CHANNEL_BOTTOM_Z), (CHANNEL_HALF_WIDTH, CHANNEL_END_BOTTOM_Z),
            (CHANNEL_HALF_WIDTH, CHANNEL_TOP_Z - .04), (SLOT_HALF_WIDTH, CHANNEL_TOP_Z), (0, CHANNEL_TOP_Z)]
    return rounded_loop(whole(half), .06, .25)


def channel(collection, surface, opening, materials):
    """The wedge under the raised panel: painted floors that deepen inwards to a black slot."""
    rim = rim_of(surface, opening)
    stations = np.abs(opening[:, 0])

    def depth_at(s):
        shallow, deep = CHANNEL_DEPTH
        wedge = shallow + (deep - shallow) * np.clip((CHANNEL_HALF_WIDTH - s) / (CHANNEL_HALF_WIDTH - SLOT_HALF_WIDTH), 0, 1)
        return np.where(s < SLOT_HALF_WIDTH, SLOT_DEPTH, wedge)
    normal = surface_frame(surface, opening)[1] * (1, 1, 0)
    normal /= np.linalg.norm(normal, axis=1, keepdims=True)
    end = rim - normal * depth_at(stations)[:, None]
    in_slot = stations < SLOT_HALF_WIDTH
    split = np.where(in_slot[:, None], rim - normal * .5, end)
    loft(f'{collection.name}_Channel_Wall', collection, [rim, split], materials['paint'])
    loft(f'{collection.name}_Channel_Tunnel', collection, [split, end], materials['backing'])
    for name, low, high in (('L', -CHANNEL_HALF_WIDTH, -SLOT_HALF_WIDTH), ('Slot', -SLOT_HALF_WIDTH, SLOT_HALF_WIDTH),
                            ('R', SLOT_HALF_WIDTH, CHANNEL_HALF_WIDTH)):
        s = np.linspace(low, high, 40)
        drop = np.interp(np.abs(s), [SLOT_HALF_WIDTH, CHANNEL_HALF_WIDTH], CHANNEL_DEPTH[::-1]) if name != 'Slot' else np.full(40, SLOT_DEPTH)
        z = np.linspace(CHANNEL_TOP_Z + .1, CHANNEL_BOTTOM_Z - .1, 5)
        rows = []
        for height in z:
            face = surface_frame(surface, np.stack([s, 0 * s + height], axis=1))
            level = face[1] * (1, 1, 0)
            rows.append(face[0] - level / np.linalg.norm(level, axis=1, keepdims=True) * (drop + EDGE.radius)[:, None])
        sheet_mesh(f'{collection.name}_Channel_Floor{name}', collection, rows, (0, -1, 0), materials['backing' if name == 'Slot' else 'paint'])
        if name != 'Slot':
            inner = 0 if name == 'R' else -1
            edge = np.array(rows)[:, inner]
            back = edge + np.array([0, SLOT_DEPTH, 0])
            sheet_mesh(f'{collection.name}_Channel_Cheek{name}', collection, [edge, back], (-1 if name == 'R' else 1, 0, 0), materials['paint'])


def sheet_mesh(name, collection, rows, facing, material):
    """An open grid of points shaded to face one way."""
    grid = np.array(rows)
    count = grid.shape[1]
    normals = np.cross(np.gradient(grid, axis=1), np.gradient(grid, axis=0))
    normals /= np.maximum(np.linalg.norm(normals, axis=2, keepdims=True), 1e-9)
    faces = [(r * count + i, r * count + i + 1, (r + 1) * count + i + 1, (r + 1) * count + i) for r in range(len(grid) - 1) for i in range(count - 1)]
    if np.sum(normals @ np.array(facing, dtype=float)) < 0:
        normals = -normals
        faces = [face[::-1] for face in faces]
    add_mesh(name, collection, grid.reshape(-1, 3), normals.reshape(-1, 3), faces, material)


def exhaust_tip(collection, centre, materials):
    """A plain round tail pipe with an open, dark bore."""
    turn = np.linspace(0, 2 * math.pi, 40, endpoint=False)

    def pipe(profile):
        return [centre + np.column_stack([radius * np.cos(turn), 0 * turn + y, radius * np.sin(turn)]) for y, radius in profile]
    wall = TIP_RADIUS - TIP_WALL
    outside = [(TIP_LENGTH, TIP_RADIUS), (.12, TIP_RADIUS), (.03, TIP_RADIUS - .02), (0, TIP_RADIUS - TIP_WALL / 2), (.03, wall + .02), (.12, wall)]
    ring_mesh(collection.name + '_Tip', collection, pipe(outside), materials['chrome'], capped=False)
    loft(collection.name + '_TipBore', collection, pipe([(.1, wall), (2.5, wall), (2.5, .01)]), materials['backing'], (0, -.4, 0))


def undertray(collection, surface, materials):
    """A dark sheet from behind the lower edge forward to the car's floor, which hangs lower than this bumper."""
    stations = np.linspace(-FLOOR_HALF_WIDTH, FLOOR_HALF_WIDTH, 60)
    edge = surface(stations, 0 * stations + UNDERTRAY_Z)
    start = np.column_stack([edge[:, 0], edge[:, 1] + 1.0, edge[:, 2] + 2.6 * np.exp(-((stations - EXHAUST_STATION + 1.5) / 4) ** 4)])
    end = np.column_stack([stations, 0 * stations + FLOOR_EDGE[0], 0 * stations + FLOOR_EDGE[1]])
    sheet_mesh(collection.name + '_Under', collection, [start, end], (0, -.6, -.8), materials['backing'])


def ss_rear(collection, materials):
    clone_stock('bumper-rear', collection, REAR_TOP_Z)
    plan = bumper_plan('bumper-rear', -7.5, -1, 13.0)
    top = lambda s: 0 * s + REAR_SMOOTH_TOP_Z
    skin = over_molding(rear_offset(), StockProfile('bumper-rear', plan, -1, -5.6, -9.2, 45), top, REAR_EASE)
    surface = moved_out(plan, skin, -1)
    arch = [*REAR_ARCH[:-1], (-6.8, 14.4), (REAR_SMOOTH_TOP_Z, 14.6)]
    outline = valance_outline(plan, REAR_SMOOTH_TOP_Z, REAR_LOWER_EDGE[0][1], arch, bottom_run(plan, REAR_ARCH, REAR_LOWER_EDGE, 220))
    vents = {f'Vent{side}{i}': loop if side == 'R' else mirrored(loop)
             for side in 'RL' for i, loop in enumerate(vent_opening(*vent) for vent in VENTS)}
    wedge = channel_loop()
    edges = np.array([(side * (PANEL_HALF_WIDTH + PANEL_EDGE * step), z)
                      for side in (1, -1) for step in (-.5, -.15, .2, .5) for z in np.arange(-12.8, -7, .35)])
    skin_panel(collection.name + '_Bumper', collection, surface, outline, [*vents.values(), wedge], REAR_SPACING,
               np.vstack([edges, molding_guides(top, 48)]), materials['paint'])
    for name, opening in vents.items():
        dark_opening(name, collection, surface, opening, VENT_DEPTH, materials)
    channel(collection, surface, wedge, materials)
    undertray(collection, surface, materials)
    lip = surface(np.array([EXHAUST_STATION]), np.array([-14.5]))[0]
    exhaust_tip(collection, np.array([lip[0], lip[1] - TIP_INSET, TIP_Z]), materials)


# Ducktail ------------------------------------------------------------------------------

class Lid:
    """The stock trunk lid's top as z(x, y) and its rear face, over the brake light, as y(x, z)."""

    def __init__(self):
        self.body = reference(['NA • Fixed shell'])

    def face(self, x, heights):
        return np.array([self.hit((abs(x), -40, z), (0, 1, 0)).y for z in heights])

    def bottom(self, x):
        """The height of the seam under the lid's rear face."""
        last = self.hit((abs(x), -40, 4.0), (0, 1, 0)).y
        for z in np.arange(3.96, 2.3, -.04):
            point, *_ = self.body.ray_cast(Vector((abs(x), -40, z)), Vector((0, 1, 0)), 80)
            if point is None or point.y - last > .12:
                return z + .08
            last = point.y
        return 2.3

    def top(self, x, y):
        return self.hit((abs(x), y, 40), (0, 0, -1)).z

    def hit(self, start, direction):
        # A step aside when a ray slips through the seam between two panels.
        for aside in (0, -.03, .03, -.1, .1):
            point, *_ = self.body.ray_cast(Vector((start[0] + aside, *start[1:])), Vector(direction), 80)
            if point:
                return point
        raise RuntimeError(f'No trunk lid found from {start}')


def tail_profile(lid, x, bottom_z):
    """One section of the tail, from its front edge over the top, round its rear edge and down the lid."""
    value = lambda pairs: float(curve(pairs, .8)(abs(x)))
    heights = np.linspace(bottom_z + .15, 5.0, 12)
    face = gaussian_smooth(lid.face(x, heights), 1.2, False)
    rear = float(np.interp(4.6, heights, face))
    edge_y, edge_z = rear - value(TAIL_HANG), value(TAIL_EDGE)
    front_y = rear + value(TAIL_LENGTH)
    # The lid's top without its own rounded rear edge.
    deck_y = np.linspace(rear + 2.2, front_y + 1, 8)
    slope, level = np.polyfit(deck_y, [lid.top(x, y) for y in deck_y], 1)
    deck = lambda y: level + slope * y
    share = np.linspace(0, 1, 26)
    top_y = front_y + (edge_y - front_y) * share
    actual = np.array([lid.top(x, y) if y > rear + 1.6 else deck(y) for y in top_y])
    rise = (edge_z - deck(edge_y)) * share ** TAIL_KICK
    # The ends settle into the lid, leaving only the trailing edge's own thickness.
    actual = actual - TAIL_END_SINK * smoothstep((abs(x) - 19.2) / 1.3) * (1 - smoothstep((share - .6) / .4))
    top = np.stack([top_y, actual + rise + TAIL_SEAT * smoothstep(share / .12) - .03 * (1 - smoothstep(share / .12))], axis=1)
    turn = np.linspace(math.pi / 2, math.pi * 1.35, 8)[1:]
    radius = TAIL_EDGE_RADIUS
    lip = np.stack([edge_y + radius * np.cos(turn), edge_z - radius + radius * np.sin(turn)], axis=1)
    root_z = min(TAIL_ROOT_Z, edge_z - .5)
    root = np.array([np.interp(root_z, heights, face) - TAIL_SKIN, root_z])
    bend = np.array([root[0] - .02, root_z + (lip[-1, 1] - root_z) * .55])
    u = np.linspace(0, 1, 12)[1:, None]
    under = (1 - u) ** 2 * lip[-1] + 2 * u * (1 - u) * bend + u * u * root
    down_z = np.linspace(root_z, bottom_z, 10)[1:]
    down = np.stack([np.interp(down_z, heights, face) - TAIL_SKIN, down_z], axis=1)
    hidden = np.array([(down[-1, 0] + .3, bottom_z), (rear + .9, 4.2), (front_y - .3, actual[0] - .5)])
    section = np.vstack([top, lip, under, down, hidden])
    return np.column_stack([np.full(len(section), x), section])


def ducktail(collection, materials):
    lid = Lid()
    # Columns gather towards the ends, where the tail comes down to the lid.
    reach = TAIL_HALF_WIDTH * np.sin(np.linspace(0, math.pi / 2, TAIL_COLUMNS // 2 + 1))
    bottoms = gaussian_smooth(np.array([lid.bottom(x) for x in reach]), 2, False)
    half = np.array([tail_profile(lid, x, bottom) for x, bottom in zip(reach, bottoms)])
    half[:, :, 1:] = gaussian_smooth(half[:, :, 1:], 1, False)
    ring_mesh(collection.name + '_Tail', collection, np.concatenate([half[:0:-1] * (-1, 1, 1), half]), materials['paint'])
    brake_light(collection, half, materials)


def brake_light(collection, half, materials):
    """The third brake light, set in the tail's own rear face where the stock one sits."""
    rear = half[(half[:, 0, 0] < BRAKE_HALF_WIDTH + 1.5)].reshape(-1, 3)
    x, y, z = rear[(rear[:, 1] < -3.8) & (np.abs(rear[:, 2] - BRAKE_Z) < .85)].T
    terms = lambda across, height: np.stack([1 + 0 * across, height, height ** 2, height ** 3, across ** 2, across ** 2 * height], axis=-1)
    fit = np.linalg.lstsq(terms(x, z), y, rcond=None)[0]
    surface = lambda across, height: np.stack([across, terms(across, height) @ fit - BRAKE_PROUD, height], axis=1)
    loop = rounded_loop(rounded_rectangle(BRAKE_HALF_WIDTH, BRAKE_HALF_HEIGHT, .3) + (0, BRAKE_Z), .02, .2)
    panel(collection.name + '_ThirdBrake', collection, surface, loop, [], materials['tail'], .2, spacing=(.4, .25), edge=Edge(radius=.05, clearance=.1))


GENERATOR = 'scripts/build-nopro.py'
SS_KIT = {('NoProSSFront', 'bumper-front'): ss_nose, ('NoProSSRear', 'bumper-rear'): ss_rear, ('NoProSSTail', 'wing'): ducktail}
GT_KIT = {('NoProGTFront', 'bumper-front'): gt_front}
build_kit(SS_KIT, 'nopro-ss', 'NoPro S/S Inspired', GENERATOR)
build_kit(GT_KIT, 'nopro-gt', 'NoPro GT Inspired', GENERATOR)
