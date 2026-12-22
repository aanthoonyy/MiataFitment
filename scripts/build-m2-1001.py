"""Create an M2 1001 inspired front bumper on the NA stock mounting surfaces.

blender -b --python-exit-code 1 --python scripts/build-m2-1001.py -- build/m2-1001

M2, Mazda's own workshop in Tokyo, sold 300 of the "Cafe Racer" M2 1001 in 1991: a Eunos
Roadster whose front spoiler has a smile shaped mouth between two big round fog lamps.
Shapes are read from photos of six genuine cars, with each camera fitted to the stock turn
signals and body lines, and from bare photos of Garage Hundred One's reprint for the hollows.
"""
import math
import sys
from pathlib import Path

import bpy
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from kit_panels import (  # noqa: E402
    FRONT_TOP_Z, Edge, add_mesh, build_kit, bumper_plan, clone_stock, gaussian_smooth, rolled_edge, rounded_loop, smoothstep, station_at,
    surface_frame, triangulate, valance_outline,
)

SPACING, EDGE, RETURN_DEPTH = (.3, .17), Edge(radius=.1, clearance=.1), 1.5
# Columns of points are this many times further apart away from the openings, as (station, factor).
COLUMNS = [(0, 2), (10, 2), (12.5, 1), (32, 1), (36, 1.5), (80, 1.5)]

# The upper face as inches outside the stock plan curve, by distance round the nose (rows,
# centre to wheel arch) and height (columns). Values inside an opening only steer the skin
# around it. It swells into a cheek round each fog lamp and tucks in below that.
FACE_STATIONS = [0, 12, 15, 17.5, 21.4, 25, 28, 32, 36, 41]
FACE_HEIGHTS = [-8, -8.8, -10, -11.2, -12.4, -14.4, -16.4, -17.8, -19, -20, -21.2]
FACE = [
    [0, 0, .05, .08, .05, -.3, -.5, -.5, -.35, -.3, -.4],
    [0, 0, .05, .08, .05, -.3, -.5, -.5, -.35, -.3, -.4],
    [0, 0, .08, .2, .3, .2, 0, -.1, -.2, -.3, -.5],
    [0, 0, .2, .6, .72, .7, .55, .4, 0, -.3, -.6],
    [0, .1, .85, 1.6, 1.75, 1.75, 1.6, 1.3, .35, -.3, -.8],
    [0, .1, .87, 1.75, 2.25, 2.42, 2.05, 1.25, .25, -.45, -1],
    [0, .05, .62, 1.2, 1.52, 1.52, 1.1, .45, -.15, -.6, -1.1],
    [0, 0, .25, .55, .75, .7, .3, -.2, -.6, -.9, -1.4],
    [0, 0, .1, .22, .3, .2, -.15, -.5, -.9, -1.2, -1.6],
    [0, 0, 0, .04, .04, -.1, -.45, -.8, -1.1, -1.4, -1.7],
]
FACE_SOFTNESS = (2, .6)
# The lower lip stands clear of that tuck, below a soft crease climbing from under the lamp to
# the wheel arch: by station, the crease's height and the lip's distance outside the plan curve.
LIP_STATIONS = [0, 15, 21, 25, 30, 35, 41]
LIP_CREASE_Z = [-19.1, -19.1, -18.7, -18, -16.6, -15.4, -14.4]
LIP_FACE = [-.15, .1, .45, .55, .47, .2, -.2]
LIP_SOFTNESS, LIP_SLOPE, LIP_BLEND = .3, .9, .12
# (z, y) of the bumper's rear edge, which leans forward of the stock one towards the bottom.
REAR_EDGE = [(-20.5, 135.4), (-19, 134.9), (-17, 134.1), (-15, 133.4), (-13, 132.8), (-11, 132), (-9.5, 131.4), (-8.8, 131.1)]
LOWER_EDGE = [(0, -20.95), (12, -20.9), (22, -20.75), (30, -20.45), (36, -20.25), (45, -20.1)]

# Half the mouth, top centre to chin, as rows from the crest in the skin (station, z) in to the
# dark hole behind it (x, y, z), then how far the surface runs on level at the crest and
# straight back at the hole, as shares of the distance between them.
MOUTH = [
    ((0, -12.3), (0, 150.2, -12.55), .1, .3), ((8, -12.3), (7.6, 149.8, -12.55), .1, .3),
    ((13.2, -12.4), (12.5, 148.2, -12.75), .12, .3), ((15.6, -12.75), (14.2, 147.1, -13.05), .15, .3),
    ((16.4, -13.8), (14.7, 146.4, -13.8), .22, .3), ((16.05, -15.4), (14.1, 146, -15.1), .3, .3),
    ((14.5, -17.1), (12.3, 145.9, -16.3), .35, .3), ((11.8, -18.3), (9.7, 146, -17.05), .4, .3),
    ((6.3, -18.95), (5.2, 146.3, -17.45), .42, .3), ((0, -19.1), (0, 146.4, -17.55), .42, .3),
]
MOUTH_DEPTH_Y = 144.0
OPENING_SPACING, OPENING_ROWS = .28, 16
CREST_SQUARENESS = .4
# The dark walls spread out behind the opening, so its floor never shows.
HOLE_WALL, HOLE_SPREAD = .25, 2.5

# The fog lamps, measured from both sides of six cars: the centre and radius of each round
# opening, and how far it turns outwards and leans down.
FOG_CENTRE, FOG_RADIUS, FOG_TURN_DEG, FOG_LEAN_DEG = (21.05, 148.95, -14.42), 3.5, 13, -2
# The skin is lifted to meet that rim, easing out over this distance round it, and over this
# height below the seam.
CHEEK_EASE, BROW_EASE = 5, 2.2
FOG_SEGMENTS = 72
# The opening in profile, as (distance forward of its rim, radius): a rolled painted edge and
# the narrow seat for the lamp's cover, then a dark tunnel.
FOG_EDGE = [(0, 3.5), (-.02, 3.45), (-.07, 3.41), (-.15, 3.39), (-.3, 3.39), (-.33, 3.36), (-.34, 3.2)]
FOG_TUNNEL = [(-.34, 3.2), (-.36, 3.16), (-2.2, 3.05), (-2.2, .01)]
# The lamp stands this far back on the opening's axis, facing a little less outwards.
LAMP_DEPTH, LAMP_TURN_DEG = .9, 9
LAMP_SHELL = [(-1.3, 2.58), (-.14, 2.6), (-.13, 2.62)]
LAMP_BEZEL = [(-.13, 2.62), (-.08, 2.62), (-.03, 2.59), (0, 2.52), (-.03, 2.44), (-.1, 2.4)]
GLASS_RADIUS, GLASS_DOME, GLASS_SEAT = 2.41, .36, -.07
GLASS_SPACING = (.055, .25)
# Upright flutes moulded in the glass.
FLUTE_PITCH, FLUTE_HEIGHT = .24, .02
# The bulb's square shield shows through the middle of the glass.
SHIELD_HALF, SHIELD_LIFT = .4, .025


def smooth_table(rows, columns, table, softness):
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


def closed_curve(rows, at):
    """A smooth closed curve through rows, at positions given in rows (Catmull-Rom)."""
    count = len(rows)
    i = np.floor(at).astype(int)
    f = (at - i)[:, None]
    before, start, end, after = (rows[(i + step) % count] for step in (-1, 0, 1, 2))
    return start + f / 2 * (end - before + f * (2 * before - 5 * start + 4 * end - after + f * (3 * (start - end) + after - before)))


class Opening:
    """A scooped opening: a surface curving from its crest in the skin back to a dark hole."""

    def __init__(self, rows):
        flat = np.array([(*crest, *hole, *shape) for crest, hole, *shape in rows], dtype=float)
        dense_at = np.linspace(0, len(flat), len(flat) * 60 + 1)
        dense = closed_curve(flat, dense_at)
        # Even steps along the crest, so the skin's triangles match all the way round.
        length = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(dense[:, :2], axis=0), axis=1))])
        steps = np.linspace(0, length[-1], int(length[-1] / OPENING_SPACING) + 1)[:-1]
        around = np.stack([np.interp(steps, length, column) for column in dense.T], axis=1)
        if area(around[:, :2]) < 0:
            around = around[::-1]
        self.crest, self.hole, self.run_on, self.run_back = around[:, :2], around[:, 2:5] * (-1, 1, 1), around[:, 5:6], around[:, 6:7]

    def build(self, name, collection, surface, material):
        """Returns the rim of the hole, running with the crest."""
        start, normals, along_s, along_z = surface_frame(surface, self.crest)
        tangent = np.roll(self.crest, -1, axis=0) - np.roll(self.crest, 1, axis=0)
        around = along_s * tangent[:, :1] + along_z * tangent[:, 1:]
        inward = np.cross(normals, around)
        inward /= np.linalg.norm(inward, axis=1, keepdims=True)
        reach = np.linalg.norm(self.hole - start, axis=1, keepdims=True)
        # Leaning towards the hole keeps the surface from folding where the crest turns tightly.
        towards = self.hole - start
        towards -= normals * np.sum(towards * normals, axis=1, keepdims=True)
        inward = inward * CREST_SQUARENESS + towards / np.linalg.norm(towards, axis=1, keepdims=True)
        inward /= np.linalg.norm(inward, axis=1, keepdims=True)
        controls = start, start + inward * reach * self.run_on, self.hole + (0, 1, 0) * reach * self.run_back, self.hole
        t = np.linspace(0, 1, OPENING_ROWS) ** 1.25
        grid = np.array([sum(math.comb(3, k) * u ** k * (1 - u) ** (3 - k) * point for k, point in enumerate(controls)) for u in t])
        grid_mesh(name, collection, grid, material, normals)
        return grid[-1]


def area(loop):
    following = np.roll(loop, -1, axis=0)
    return np.sum(loop[:, 0] * following[:, 1] - following[:, 0] * loop[:, 1]) / 2


def grid_mesh(name, collection, grid, material, first_normals):
    """A skin over rows of closed rings, facing the way its first ring faces."""
    rows, count = grid.shape[:2]
    around = np.roll(grid, -1, axis=1) - np.roll(grid, 1, axis=1)
    normals = np.cross(np.gradient(grid, axis=0), around)
    normals /= np.maximum(np.linalg.norm(normals, axis=2, keepdims=True), 1e-9)
    flipped = np.sum(normals[0] * first_normals) < 0
    normals = -normals if flipped else normals
    normals[0] = first_normals
    faces = [(r * count + i, r * count + (i + 1) % count, (r + 1) * count + (i + 1) % count, (r + 1) * count + i)
             for r in range(rows - 1) for i in range(count)]
    add_mesh(name, collection, grid.reshape(-1, 3), normals.reshape(-1, 3), faces if flipped else [face[::-1] for face in faces], material)


def dark_hole(name, collection, rim, back_y, materials):
    """Walls behind an opening's rim, straight and painted at first, down to a dark end."""
    centre = rim.mean(axis=0)
    inward = (centre - rim) * (1, 0, 1)
    inward /= np.linalg.norm(inward, axis=1, keepdims=True)
    edge, end = rim - (0, HOLE_WALL, 0), np.column_stack([rim[:, 0], np.minimum(back_y, rim[:, 1] - 1), rim[:, 2]]) - inward * HOLE_SPREAD
    grid_mesh(name + '_Wall', collection, np.array([rim, edge]), materials['paint'], inward)
    grid_mesh(name + '_Tunnel', collection, np.array([edge, end]), materials['backing'], inward)
    count = len(rim)
    faces = [(count, i, (i + 1) % count) for i in range(count)]
    middle = end.mean(axis=0)
    if np.cross(end[0] - middle, end[1] - middle)[1] < 0:
        faces = [face[::-1] for face in faces]
    add_mesh(name + '_Backing', collection, np.vstack([end, middle]), np.tile([0, 1, 0], (count + 1, 1)), faces, materials['backing'])


def skin_panel(name, collection, surface, outline, crests, columns, material):
    """The main panel: rolled along its outer edge, plain where an opening's surface joins it."""
    packed = columns.surface(surface)
    loops = [columns.loop(loop) for loop in (outline, *crests)]
    sheet, triangles = triangulate(loops[0], loops[1:], SPACING, EDGE.clearance)
    positions, normals, _, _ = surface_frame(packed, sheet)
    all_positions, all_normals, faces = [positions], [normals], triangles.tolist()
    count, total = len(outline), len(sheet)
    previous, following = np.arange(count), np.roll(np.arange(count), -1)
    for ring_positions, ring_normals in rolled_edge(loops[0], packed, RETURN_DEPTH, EDGE):
        ring = total + np.arange(count)
        total += count
        all_positions.append(ring_positions)
        all_normals.append(ring_normals)
        faces += [(previous[i], ring[i], ring[j], previous[j]) for i, j in enumerate(following)]
        previous = ring
    add_mesh(name, collection, np.vstack(all_positions), np.vstack(all_normals), faces, material)


def mirrored_rows(rows):
    return [((-s, z), (-x, y, hole_z), *shape) for (s, z), (x, y, hole_z), *shape in rows]


def front_base(collection):
    """The stock nose with its turn signals. Like the real car, it has no side markers."""
    clone_stock('bumper-front', collection, FRONT_TOP_Z)
    for obj in [obj for obj in collection.objects if 'Lamp_Amber' in obj.name]:
        collection.objects.unlink(obj)
    return bumper_plan('bumper-front', -9.5, 1, 132.5)


def front_outline(plan, bottom_z, points=120):
    reach = station_at(plan, 1, REAR_EDGE[0][1])
    bottom = [(s, bottom_z(abs(s))) for s in np.linspace(1 - reach, reach - 1, points)]
    return valance_outline(plan, FRONT_TOP_Z, bottom_z(reach), REAR_EDGE, bottom)


def turned_frame(turn_deg, lean_deg, side):
    """Forward, sideways and upward axes of something round, on the car's left (-1) or right."""
    turn, lean = math.radians(turn_deg), math.radians(lean_deg)
    forward = np.array([side * math.sin(turn) * math.cos(lean), math.cos(turn) * math.cos(lean), math.sin(lean)])
    across = np.cross(forward, (0, 0, 1))
    across /= np.linalg.norm(across)
    return forward, across, np.cross(across, forward)


def rings(centre, frame, profile):
    """Circles about an axis, from (forward, radius) points."""
    forward, across, up = frame
    angle = np.linspace(0, 2 * math.pi, FOG_SEGMENTS, endpoint=False)[:, None]
    circle = np.cos(angle) * across + np.sin(angle) * up
    return np.array([centre + circle * radius + forward * ahead for ahead, radius in profile]), circle


def fog_rim(plan):
    """The round opening's rim on the car's left: (station, z) round it, and inches outside the plan curve."""
    ring = rings(FOG_CENTRE, turned_frame(FOG_TURN_DEG, FOG_LEAN_DEG, 1), [(0, FOG_RADIUS)])[0][0]
    stations = np.linspace(10, 40, 30001)
    points, normals = plan(stations)
    tangents = np.column_stack([normals[:, 1], -normals[:, 0]])
    along = np.array([np.interp(0, np.sum((points - point[:2]) * tangents, axis=1), stations) for point in ring])
    point, normal = plan(along)
    return np.column_stack([along, ring[:, 2]]), np.sum((ring[:, :2] - point) * normal, axis=1)


def front_surface(plan):
    face = smooth_table(FACE_STATIONS, FACE_HEIGHTS, FACE, FACE_SOFTNESS)
    stations = np.arange(0, 70, .1)
    crease, lip = (gaussian_smooth(np.interp(stations, LIP_STATIONS, values), 15, False) for values in (LIP_CREASE_Z, LIP_FACE))

    def free(away, z):
        above = np.logaddexp(0, (z - np.interp(away, stations, crease)) / LIP_SOFTNESS) * LIP_SOFTNESS
        lower = np.interp(away, stations, lip) - LIP_SLOPE * above
        return LIP_BLEND * np.logaddexp(face(away, z) / LIP_BLEND, lower / LIP_BLEND)

    # The skin meets the fog lamp's flat rim all the way round, easing away from it.
    rim, rim_offset = fog_rim(plan)
    middle = rim.mean(axis=0)
    bearing = np.arctan2(*(rim - middle).T[::-1])
    order = np.argsort(bearing)
    reach, lift = np.linalg.norm(rim - middle, axis=1)[order], (rim_offset - free(*rim.T))[order]

    def surface(s, z):
        away = np.abs(s)
        angle, distance = np.arctan2(z - middle[1], away - middle[0]), np.hypot(away - middle[0], z - middle[1])
        past = distance - np.interp(angle, bearing[order], reach, period=2 * math.pi)
        ease = (1 - smoothstep(past / CHEEK_EASE)) * smoothstep((FRONT_TOP_Z - z) / BROW_EASE)
        offset = free(away, z) + ease * np.interp(angle, bearing[order], lift, period=2 * math.pi)
        point, normal = plan(away)
        placed = point + normal * offset[:, None]
        return np.column_stack([-placed[:, 0] * np.where(s < 0, -1, 1), placed[:, 1], z])
    return surface


def fog_crest(plan, side):
    loop = fog_rim(plan)[0] * (side, 1)
    return loop if area(loop) > 0 else loop[::-1]


def lamp_glass(name, collection, centre, frame, glass, shield):
    forward, across, up = frame

    def domed(lift):
        def surface(u, v):
            flutes = FLUTE_HEIGHT * np.cos(u * 2 * math.pi / FLUTE_PITCH) * smoothstep((GLASS_RADIUS - np.hypot(u, v)) / .15)
            ahead = GLASS_SEAT + GLASS_DOME * (1 - (u ** 2 + v ** 2) / GLASS_RADIUS ** 2) + flutes * (lift == 0) + lift
            return centre + across * u[:, None] + up * v[:, None] + forward * ahead[:, None]
        return surface

    angle = np.linspace(0, 2 * math.pi, FOG_SEGMENTS, endpoint=False)
    disc = GLASS_RADIUS * np.column_stack([np.cos(angle), np.sin(angle)])
    square = rounded_loop(np.array([(-1, -1), (1, -1), (1, 1), (-1, 1)]) * SHIELD_HALF, .04, .1)
    for part, outline, lift, material in (('Glass', disc, 0, glass), ('Shield', square, SHIELD_LIFT, shield)):
        sheet, triangles = triangulate(outline, [], GLASS_SPACING, .03)
        positions, normals, _, _ = surface_frame(domed(lift), sheet)
        if normals[0] @ forward < 0:
            normals, triangles = -normals, triangles[:, ::-1]
        add_mesh(f'{name}_{part}', collection, positions, normals, triangles, material)


def fog_lamp(name, collection, side, materials):
    # The nose is authored with its right side at -X.
    outwards = 1 if side == 'L' else -1
    glass = bpy.data.materials.get('Miata_Lens_Driving') or bpy.data.materials.new('Miata_Lens_Driving')
    glass.use_nodes = True
    shader = glass.node_tree.nodes['Principled BSDF']
    # The same clear glass as the D'Cuatro lamps.
    shader.inputs['Base Color'].default_value = (.93, .95, .97, 1)
    shader.inputs['Metallic'].default_value = .15
    shader.inputs['Roughness'].default_value = .16

    frame = turned_frame(FOG_TURN_DEG, FOG_LEAN_DEG, outwards)
    centre = np.array(FOG_CENTRE) * (outwards, 1, 1)
    edge, circle = rings(centre, frame, FOG_EDGE)
    grid_mesh(name + '_Rim', collection, edge, materials['paint'], np.tile(frame[0], (FOG_SEGMENTS, 1)))
    tunnel, _ = rings(centre, frame, FOG_TUNNEL)
    grid_mesh(name + '_Tunnel', collection, tunnel, materials['backing'], frame[0] - circle)

    centre = centre - frame[0] * LAMP_DEPTH
    frame = turned_frame(LAMP_TURN_DEG, 0, outwards)
    for part, profile, material in (('Shell', LAMP_SHELL, 'backing'), ('Bezel', LAMP_BEZEL, 'chrome')):
        body, circle = rings(centre, frame, profile)
        grid_mesh(f'{name}_{part}', collection, body, materials[material], circle)
    lamp_glass(name, collection, centre, frame, glass, materials['chrome'])


def front_bumper(collection, materials):
    plan = front_base(collection)
    surface = front_surface(plan)
    stations, heights = np.array(LOWER_EDGE).T
    outline = front_outline(plan, lambda s: float(np.interp(s, stations, heights)))
    mouth = Opening([*MOUTH, *mirrored_rows(MOUTH)[-2:0:-1]])
    skin_panel(collection.name + '_Bumper', collection, surface, outline,
               [mouth.crest, fog_crest(plan, 1), fog_crest(plan, -1)], ColumnSpacing(COLUMNS), materials['paint'])
    rim = mouth.build(collection.name + '_MouthScoop', collection, surface, materials['paint'])
    dark_hole(collection.name + '_Mouth', collection, rim, MOUTH_DEPTH_Y, materials)
    for side in 'LR':
        fog_lamp(f'{collection.name}_Fog{side}', collection, side, materials)


build_kit({('M21001', 'bumper-front'): front_bumper}, 'm2-1001', 'M2 1001 Inspired', 'scripts/build-m2-1001.py')
