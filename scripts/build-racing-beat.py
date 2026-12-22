"""Create a Racing Beat inspired kit on the NA stock mounting surfaces.

blender -b --python-exit-code 1 --python scripts/build-racing-beat.py -- build/racing-beat

Racing Beat (Anaheim, California) sells these for the 1990-97 Miata: Type II nose 57104,
rear bumper 57109, lower side skirts 57107 and Type I rear wing 57101. Heights, stations and
offsets are measured from the maker's product photos, by fitting each camera to the stock lamps
and body lines and reading several views of the same car against each other.
"""
import math
import sys
from pathlib import Path

import numpy as np
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from kit_panels import (  # noqa: E402
    FRONT_ARCH, FRONT_TOP_Z, REAR_ARCH, REAR_TOP_Z, Edge, add_mesh, backing, build_kit, bumper_plan, clone_stock, gaussian_smooth, panel, resample,
    rolled_edge, rounded_loop, smoothstep, station_at, sunk, surface_frame, reference, triangulate, valance_outline,
)
from skirt_panels import (  # noqa: E402
    DOOR_SILL, RETURN_DEPTH, SEAT, SKIRT_EDGE, SKIRT_SPACING, body_side, line, section, skirt_outline, smooth_arches,
    underside, upper_of,
)

# Nose ----------------------------------------------------------------------------------

NOSE_SPACING = (.32, .19)
# Columns of points are this many times further apart away from the openings, as (station, factor).
NOSE_COLUMNS = [(0, 2.2), (10, 2.2), (12.5, 1), (29, 1), (31, 1.8), (80, 1.8)]
NOSE_EDGE = Edge(radius=.13, clearance=.12)
NOSE_RETURN = 1.5
# The lower edge as (station, z): level under the mouth, then a step down to the corners.
NOSE_LOWER_EDGE = [(0, -20.2), (16, -20.25), (18.5, -20.4), (22, -20.85), (26, -20.98), (45, -20.98)]
NOSE_END_BOTTOM_Z = -20.98
# The plain skin as inches outside the stock plan curve, by distance round the nose (rows, centre
# to wheel arch) and height (columns). It stands upright where the stock nose falls away.
NOSE_STATIONS = [0, 13, 18, 24, 30, 36, 41]
NOSE_HEIGHTS = [-8.0, -8.8, -10.5, -12.0, -13.5, -15.0, -16.5, -18.0, -19.0, -20.0, -21.0]
NOSE_FACE = [
    [0, 0, .03, 0, -.15, -.35, -.55, -.70, -.85, -1.25, -1.9],
    [0, 0, .03, 0, -.15, -.35, -.55, -.70, -.85, -1.25, -1.9],
    [0, 0, .03, -.02, -.15, -.35, -.52, -.66, -.80, -1.10, -1.7],
    [0, 0, .02, -.08, -.25, -.45, -.60, -.70, -.80, -1.00, -1.45],
    [0, 0, 0, -.10, -.30, -.50, -.62, -.70, -.78, -.92, -1.2],
    [0, 0, 0, -.10, -.26, -.42, -.52, -.58, -.62, -.70, -.9],
    [0, 0, 0, -.08, -.20, -.32, -.40, -.45, -.48, -.55, -.7],
]
# The dark opening. Between a soft crest in the skin and its edge a funnel falls inwards: deep at
# the ends, a long sloping floor below, and nothing but a crisp rolled edge along the top.
MOUTH_TOP_Z, MOUTH_BOTTOM_Z, MOUTH_HALF_WIDTH = -12.35, -17.0, 15.4
FUNNEL_DEPTH = {'top': .14, 'end': 3.5, 'floor': 2.6}
FUNNEL_REACH = {'top': .14, 'end': 2.4, 'floor': 1.5}
# Share of the way in over which the crest rounds over, and rows of points across the funnel.
FUNNEL_CREST, FUNNEL_ROWS = .4, 13
MOUTH_BACKING_OFFSET = -5.5
# A brake duct and a slot in each corner: round-ended outboard, running out to a point inboard.
DUCT = [(17.9, -12.87), (27.2, -12.87), (28.1, -13.5), (28.35, -14.4), (28.1, -15.2), (27.3, -15.6), (22.4, -15.6)]
SLOT = [(21.8, -17.1), (28.2, -17.1), (28.55, -17.5), (28.2, -17.92), (23.8, -17.92)]
# How far each opening's walls run straight back: first painted, then dark.
WALL_PAINTED, WALL_DARK = 1.3, 2.4
# A painted facet closes the inboard point of each. It hinges on the opening's lower edge there and
# falls away towards the brow. As: where the dark starts along the top, how much further outboard
# at the bottom, and the facet's depth per inch away from its hinge.
DUCT_FACET, SLOT_FACET = (3.3, .66, 1.1), (1.9, .8, .9)
FACET_GAP = .02
# The stock side marker, seated in its own opening: centre along the body, height, half sizes.
MARKER_Y, MARKER_Z, MARKER_HALF_WIDTH, MARKER_HALF_HEIGHT = 138.2, -9.94, 3.1, .88
MARKER_SINK = .05

# Side skirts ---------------------------------------------------------------------------

# Under the door the skin leaves the sill over a soft shoulder, never past the body's crease line
# above, and drops upright to the lower edge. Each section is (inches below the sill, how much of
# the way from sill to full width), then the lower edge's own tuck.
SKIRT_STATIONS, SKIRT_WIDEST_X = [39, 44, 54, 72, 92, 100, 107], [33.55, 33.5, 33.35, 33.25, 33.25, 33.35, 33.45]
SHOULDER_DROP, SHOULDER_SHARE, WIDEST_DROP, LOWER_TUCK = .75, .8, 1.9, .5
SHOULDER_RADII = (.7, .6)
# How softly the body side runs into the shoulder, by station: crisp under the door, and one
# broad sweep into the panels beside the wheels.
SHOULDER_BLEND = [1.3, 1.1, .5, .4, .5, 1.6, 2.2]
# The shoulder curls up a little towards each wheel: how far, and over what length.
SHOULDER_RISE, SHOULDER_RISE_LENGTH = .3, 9
SKIRT_BOTTOM_Z = -20.2
# The rear lower corner is rounded off ahead of the wheel.
SKIRT_CORNER_Y, SKIRT_CORNER_RISE = 45.5, 1.0
# A shallow scoop behind the door, as (y, z): square at the rear, running out along a slant ahead.
SCOOP = [(46.7, -18.35), (59.3, -18.35), (55.0, -16.85), (46.7, -16.85)]
SCOOP_SLOPE, SCOOP_DARK_LENGTH, SCOOP_WALL = .1, .4, 1.25

# Rear wing ----------------------------------------------------------------------------

# Half of the wing, centre to tip: front edge (x, y), rear edge (x, y), top of the rear edge.
WING_STATIONS = np.array([
    (0, .9, 0, -5.4, 8.0), (8, 1.2, 8.5, -5.0, 7.98), (13, 1.9, 14, -4.0, 7.85), (16.6, 3.0, 18.2, -2.4, 7.55),
    (19.3, 4.6, 21.8, -.1, 7.1), (21.5, 6.2, 24.2, 2.3, 6.55), (23.3, 7.3, 25.6, 4.9, 6.1), (24.5, 7.9, 26.0, 6.4, 5.95),
])
WING_STATION_COUNT = 91
# Clear of the lid in the middle, then let into the body from the lid's side gap outwards.
WING_GAP, WING_SINK, WING_LANDING = .85, .3, (11.5, 22)
WING_REAR_THICKNESS, WING_FRONT_THICKNESS, WING_CAMBER = .68, .38, .16
WING_CORNER_RADIUS, WING_TIP_LENGTH = .13, .7
# The two feet under the blade: centre, half width and length at the lid, and how much slimmer at the top.
FOOT_X, FOOT_Y, FOOT_HALF_SIZE, FOOT_TAPER = 10, -1.4, (.45, 1.5), .75

# Rear bumper --------------------------------------------------------------------------

# The face, as offsets from the stock bumper's plan curve at stations from the centreline out. It
# rolls in under the stock groove to a fold, then a band kicks back out; the fold fades to the wheel.
REAR_FACE_STATIONS = [0, 15, 24, 30, 35, 40, 47]
REAR_FACE_HEIGHTS = [-6, -9.5, -11, -12, -13, -13.9, -14.5, -15.2, -16.2, -17.2, -18.2, -20]
REAR_FACE = [
    [0, -.05, -.32, -.8, -1.85, -3.0, -3.25, -2.95, -2.65, -2.5, -2.45, -2.45],
    [0, -.05, -.32, -.8, -1.85, -3.0, -3.25, -2.95, -2.65, -2.5, -2.45, -2.45],
    [0, -.05, -.32, -.75, -1.6, -2.55, -2.85, -2.65, -2.4, -2.25, -2.2, -2.2],
    [0, -.05, -.3, -.65, -1.2, -1.8, -2.1, -2.1, -2.0, -1.95, -1.95, -1.95],
    [0, -.05, -.25, -.5, -.85, -1.2, -1.45, -1.65, -1.75, -1.8, -1.8, -1.8],
    [0, -.05, -.2, -.4, -.65, -.95, -1.15, -1.35, -1.55, -1.7, -1.8, -1.9],
    [0, -.05, -.2, -.4, -.65, -.95, -1.15, -1.35, -1.55, -1.7, -1.8, -1.9],
]
REAR_FACE_SOFTNESS = (2.5, .22)
REAR_LOWER_EDGE = [(0, -16.5), (15, -16.5), (20, -16.6), (25, -17.0), (30, -17.75), (35, -18.1), (42, -18.1)]
REAR_SPACING, REAR_EDGE = (.8, .24), Edge(radius=.12)
# The stock sidelight's place, as (y, z), with its lens rebuilt in this skin.
SIDELIGHT_Y, SIDELIGHT_Z, SIDELIGHT_HALF_WIDTH, SIDELIGHT_HALF_HEIGHT = 7.55, -8.85, 2.95, .82
EXHAUST_STATION, NOTCH_HALF_WIDTH, NOTCH_TOP_Z = 21.9, 2.85, -13.3
NOTCH_DEPTH = 2.6
# The rear edge of the car's floor, as (y, z), and the height the dark sheet to it starts at.
FLOOR_EDGE, FLOOR_HALF_WIDTH, UNDERTRAY_Z = (8.9, -19.2), 23.4, -16.4
TIP_Z, TIP_INSET, TIP_RADIUS, TIP_LENGTH, TIP_WALL = -15.85, .3, 1.5, 7.0, .14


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


def moved_out(plan, offset, forward):
    """The stock plan curve moved outwards by offset(station, z)."""
    def surface(s, z):
        point, normal = plan(s)
        flat = point + normal * offset(s, z)[:, None]
        return np.stack([flat[:, 0] * -forward, flat[:, 1], z], axis=1)
    return surface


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


def mouth_outline():
    """Flat along the top, with round ends running into a long bow below."""
    turn = np.linspace(0, math.pi, 181)[1:-1]
    middle_z = MOUTH_TOP_Z - 1.75
    bow = np.stack([MOUTH_HALF_WIDTH * np.sign(np.cos(turn)) * np.abs(np.cos(turn)) ** .8,
                    middle_z - (middle_z - MOUTH_BOTTOM_Z) * np.sin(turn) ** .8], axis=1)
    side = math.pi / 2 * np.linspace(0, 1, 30)[1:]
    shoulder = np.stack([MOUTH_HALF_WIDTH - 2.6 * (1 - np.cos(side)), middle_z + 1.75 * np.sin(side)], axis=1)
    return rounded_loop([*bow[::-1], *shoulder, *(shoulder[::-1] * (-1, 1))], .25, .3)


def loop_outward(loop):
    tangent = np.roll(loop, -1, axis=0) - np.roll(loop, 1, axis=0)
    outward = np.stack([tangent[:, 1], -tangent[:, 0]], axis=1)
    return outward / np.linalg.norm(outward, axis=1, keepdims=True)


class Funnel:
    """The scooped surround between the mouth's edge and its crest in the skin."""

    def __init__(self, mouth):
        self.mouth = mouth
        end = np.maximum(smoothstep((MOUTH_TOP_Z - mouth[:, 1]) / 1.7), smoothstep((np.abs(mouth[:, 0]) - 12.3) / 2.2))
        floor = smoothstep((-14.2 - mouth[:, 1]) / 2.2)

        def around(values):
            blend = values['top'] + (values['end'] - values['top']) * end + (values['floor'] - values['end']) * floor
            return gaussian_smooth(blend, 1.5, True)
        self.depth = around(FUNNEL_DEPTH)
        crest = mouth + loop_outward(mouth) * around(FUNNEL_REACH)[:, None]
        # The brow runs on level over the ends.
        crest[:, 1] = np.minimum(crest[:, 1], MOUTH_TOP_Z + FUNNEL_REACH['top'])
        self.crest = gaussian_smooth(crest, 1, True)

    def build(self, name, collection, plan, skin, material):
        """Loft from the crest, whose points the skin shares, in to the mouth; returns the mouth's rim."""
        rows = []
        for share in np.linspace(0, 1, FUNNEL_ROWS):
            sheet = self.crest + (self.mouth - self.crest) * share
            fall = share ** 2 / (2 * FUNNEL_CREST) if share < FUNNEL_CREST else share - FUNNEL_CREST / 2
            sunken = moved_out(plan, lambda s, z: skin(s, z) - self.depth * fall / (1 - FUNNEL_CREST / 2), 1)
            rows.append(sunken(sheet[:, 0], sheet[:, 1]))
        grid = np.array(rows)
        around = np.roll(grid, -1, axis=1) - np.roll(grid, 1, axis=1)
        normals = np.cross(np.gradient(grid, axis=0), around)
        normals /= np.linalg.norm(normals, axis=2, keepdims=True)
        # Loops run anticlockwise and rows run inwards, so this makes them face out of the car.
        normals = -normals
        normals[0] = surface_frame(moved_out(plan, skin, 1), self.crest)[1]
        count = len(self.mouth)
        faces = [(r * count + i, r * count + (i + 1) % count, (r + 1) * count + (i + 1) % count, (r + 1) * count + i)
                 for r in range(len(grid) - 1) for i in range(count)]
        add_mesh(name, collection, grid.reshape(-1, 3), normals.reshape(-1, 3), faces, material)
        return grid[-1]


def nose_skin(name, collection, surface, outline, crest, openings, columns, material):
    """The main panel: rolled at its outer edge and small openings, plain where the funnel joins it."""
    packed = columns.surface(surface)
    loops = [columns.loop(loop) for loop in (outline, *openings, crest)]
    sheet, triangles = triangulate(loops[0], loops[1:], NOSE_SPACING, NOSE_EDGE.clearance)
    positions, normals, _, _ = surface_frame(packed, sheet)
    all_positions, all_normals, faces = [positions], [normals], triangles.tolist()
    total, start = len(sheet), 0
    for index, loop in enumerate(loops[:-1]):
        order = np.arange(len(loop)) if index == 0 else np.arange(len(loop))[::-1]
        previous = start + order
        rings = rolled_edge(loop[order], packed, NOSE_RETURN, NOSE_EDGE)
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


def opening_rim(surface, opening):
    """Where the skin's roll into an opening ends, running clockwise."""
    return rolled_edge(opening[::-1], surface, 0, NOSE_EDGE)[-1][0]


def tunnel(name, collection, rim, floor, painted_depth, materials, open_side=None):
    """An opening's walls: painted for a little way straight back, then dark down to `floor`.

    `open_side` marks rim points where a facet meets the skin and leaves no wall.
    """
    count = len(rim)
    painted = rim - (0, painted_depth, 0)
    tangent = np.roll(rim, -1, axis=0) - np.roll(rim, 1, axis=0)
    normals = np.cross((0, 1, 0), tangent)
    normals /= np.linalg.norm(normals, axis=1, keepdims=True)
    faces = [(i, count + i, count + (i + 1) % count, (i + 1) % count) for i in range(count)
             if open_side is None or not (open_side[i] and open_side[(i + 1) % count])]
    for part, material, rings in (('Wall', materials['paint'], [rim, painted]), ('Tunnel', materials['backing'], [painted, floor])):
        add_mesh(f'{collection.name}_{name}_{part}', collection, np.vstack(rings), np.vstack([normals, normals]), faces, material)


def nose_offset():
    face = smooth_table(NOSE_STATIONS, NOSE_HEIGHTS, NOSE_FACE)
    return lambda s, z: face(np.abs(s), z)


def mirrored(loop):
    return (loop * (-1, 1))[::-1]


def round_ended(center, half_width, half_height, spacing=.2):
    turn = np.linspace(-math.pi / 2, math.pi / 2, 40)
    end = np.stack([half_width - half_height + half_height * np.cos(turn), half_height * np.sin(turn)], axis=1)
    loop = np.vstack([end, -end, end[:1]]) + center
    return resample(loop, spacing)[:-1]


def corner_intake(name, collection, plan, skin, opening, facet, side, materials):
    """The painted facet and the dark depth behind one of the nose's corner openings."""
    dark_from, lean, slope = facet
    tip, top, bottom = opening[:, 0].min(), opening[:, 1].max(), opening[:, 1].min()
    edge_s = tip + dark_from + lean * (top - opening[:, 1])
    heel = tip + dark_from + lean * (top - bottom)
    hinge = np.array([heel - tip, bottom - top]) / math.hypot(heel - tip, bottom - top)

    def above_hinge(s, z):
        return hinge[0] * (z - top) - hinge[1] * (np.abs(s) - tip)

    surface = moved_out(plan, skin, 1)
    # Level with the bottom of the skin's rolled edge where it meets it.
    rolled = NOSE_EDGE.radius + FACET_GAP
    facet_surface = moved_out(plan, lambda s, z: skin(s, z) - rolled - slope * (above_hinge(s, z) - NOSE_EDGE.radius), 1)
    floor = moved_out(plan, lambda s, z: skin(s, z) - WALL_DARK, 1)
    flat = rounded_loop(np.stack([np.minimum(opening[:, 0], edge_s), opening[:, 1]], axis=1), .03, .2)
    if side < 0:
        flat, opening = mirrored(flat), mirrored(opening)
    sheet, triangles = triangulate(flat, [], (.5, .4), .15)
    positions, normals, _, _ = surface_frame(facet_surface, sheet)
    add_mesh(f'{collection.name}_{name}_Facet', collection, positions, normals, triangles, materials['paint'])
    behind = opening[::-1]
    on_hinge = (above_hinge(*behind.T) < .3) & (np.abs(behind[:, 0]) < heel - 1)
    tunnel(name, collection, opening_rim(surface, opening), floor(behind[:, 0], behind[:, 1]), WALL_PAINTED, materials, on_hinge)
    backing(f'{collection.name}_{name}', collection, floor, opening, 0, materials)
    # Where the facet ends it drops away to the dark floor, so nothing shows through behind it.
    z = np.linspace(top + .1, bottom - .04, 12)
    end = side * (tip + dark_from + lean * (top - z) - .02)
    brink, foot = facet_surface(end, z), floor(end, z)
    drop = np.vstack([brink, foot])
    count = len(z)
    faces = [(i, i + 1, count + i + 1, count + i) for i in range(count - 1)]
    outboard = surface(end + side, z)[0] - surface(end, z)[0]
    if np.cross(drop[1] - drop[0], drop[count] - drop[0]) @ outboard < 0:
        faces = [face[::-1] for face in faces]
    add_mesh(f'{collection.name}_{name}_Drop', collection, drop, np.tile(outboard / np.linalg.norm(outboard), (2 * count, 1)), faces, materials['backing'])


def nose(collection, materials):
    clone_stock('bumper-front', collection, FRONT_TOP_Z)
    # The marker is rebuilt to sit in this skin, which stands further out than the stock one.
    for obj in [obj for obj in collection.objects if 'Lamp_Amber' in obj.name]:
        collection.objects.unlink(obj)
    plan = bumper_plan('bumper-front', -9.5, 1, 132.5)
    skin = nose_offset()
    surface = moved_out(plan, skin, 1)
    duct, slot = rounded_loop(DUCT, .16, .22), rounded_loop(SLOT, .1, .2)
    marker = round_ended((station_at(plan, 1, MARKER_Y), MARKER_Z), MARKER_HALF_WIDTH, MARKER_HALF_HEIGHT)
    mouth = mouth_outline()

    reach = station_at(plan, 1, FRONT_ARCH[0][1])
    stations, heights = np.array(NOSE_LOWER_EDGE).T
    bottom = [(s, float(np.interp(abs(s), stations, heights))) for s in np.linspace(1 - reach, reach - 1, 120)]
    outline = valance_outline(plan, FRONT_TOP_Z, NOSE_END_BOTTOM_Z, FRONT_ARCH, bottom)
    corner = [duct, slot, marker]
    funnel = Funnel(mouth)
    nose_skin(collection.name + '_Bumper', collection, surface, outline, funnel.crest, [*corner, *map(mirrored, corner)],
              ColumnSpacing(NOSE_COLUMNS), materials['paint'])
    rim = funnel.build(collection.name + '_Funnel', collection, plan, skin, materials['paint'])
    behind = moved_out(plan, lambda s, z: 0 * z + MOUTH_BACKING_OFFSET, 1)
    tunnel('Mouth', collection, rim[::-1], behind(*mouth[::-1].T), .05, materials)
    backing(collection.name + '_Mouth', collection, behind, mouth, 0, materials)
    # Stations run from +X to -X along the front, and the stock parts call +X the right.
    for name, side in (('L', 1), ('R', -1)):
        corner_intake('Duct' + name, collection, plan, skin, duct, DUCT_FACET, side, materials)
        corner_intake('Slot' + name, collection, plan, skin, slot, SLOT_FACET, side, materials)
        lens = marker if side > 0 else mirrored(marker)
        panel(f'{collection.name}_Marker{name}', collection, sunk(surface, MARKER_SINK), lens, [], materials['amber'], .3,
              spacing=(.4, .25), edge=Edge(radius=.02, clearance=.1))


# Side skirts ---------------------------------------------------------------------------

def eased(stations, values, softness=3.0):
    """A smooth curve along the car through values measured at stations (y, rising)."""
    ys = np.arange(stations[0] - 15, stations[-1] + 15, .25)
    smooth = gaussian_smooth(np.interp(ys, stations, values), softness / .25, False)
    return lambda y: np.interp(y, ys, smooth)


def skirt_bottom(y):
    return SKIRT_BOTTOM_Z + SKIRT_CORNER_RISE * np.maximum((SKIRT_CORNER_Y - np.asarray(y, dtype=float)) / 6, 0) ** 2


def skirt_skin(body, arches):
    """The skirt's distance from the centreline, as x(y, z)."""
    widest, blend = eased(SKIRT_STATIONS, SKIRT_WIDEST_X), eased(SKIRT_STATIONS, SHOULDER_BLEND)

    def skin(y, z):
        side = body(y, z) + SEAT
        to_wheel = np.minimum(y - arches[0](-16), arches[1](-16) - y)
        shoulder = line(DOOR_SILL, y) + SHOULDER_RISE * smoothstep(1 - to_wheel / SHOULDER_RISE_LENGTH) ** 2
        sill_x, full_x = body(y, shoulder) + SEAT, widest(y)
        bulge = section(z, [
            (shoulder, sill_x), (shoulder - SHOULDER_DROP, sill_x + (full_x - sill_x) * SHOULDER_SHARE),
            (shoulder - WIDEST_DROP, full_x), (SKIRT_BOTTOM_Z + 0 * y, full_x - LOWER_TUCK),
        ], SHOULDER_RADII)
        return upper_of(side, bulge, blend(y))
    return skin


def scoop_floor(skin):
    """The scoop's flat floor, falling away rearwards from its slanted front end."""
    (_, low), (front_low_y, _), (front_high_y, high) = SCOOP[:3]
    slant = math.hypot(front_low_y - front_high_y, high - low)

    def floor(y, z):
        behind = ((front_low_y - y) * (high - low) - (z - low) * (front_low_y - front_high_y)) / slant
        return skin(y, z) - SKIRT_EDGE.radius - FACET_GAP - SCOOP_SLOPE * (behind - SKIRT_EDGE.radius)
    return floor


def skirts(collection, materials):
    clone_stock('skirts', collection)
    arches = smooth_arches()
    skin = skirt_skin(body_side(arches), arches)
    floor = scoop_floor(skin)
    outline, scoop = skirt_outline(arches, skirt_bottom, True), rounded_loop(SCOOP, .12, .25)
    painted = np.stack([np.maximum(scoop[:, 0], SCOOP[0][0] + SCOOP_DARK_LENGTH), scoop[:, 1]], axis=1)
    painted = rounded_loop(painted, .02, .3)
    span = float(arches[0](-18)) + 1.8, float(arches[1](-18)) - 1.8
    for side, name in ((1, 'R'), (-1, 'L')):
        def lifted(shape):
            return lambda along, z: np.stack([side * shape(side * along, z), side * along, z], axis=1)
        facing = (lambda loop: loop) if side > 0 else mirrored
        panel(f'{collection.name}_Skirt{name}', collection, lifted(skin), facing(outline), [facing(scoop)], materials['paint'],
              RETURN_DEPTH, SCOOP_WALL, spacing=SKIRT_SPACING, edge=SKIRT_EDGE)
        sheet, triangles = triangulate(facing(painted), [], (1.2, .4), .2)
        positions, normals, _, _ = surface_frame(lifted(floor), sheet)
        add_mesh(f'{collection.name}_Scoop{name}', collection, positions, normals, triangles, materials['paint'])
        deepest = lifted(lambda y, z: skin(y, z) - SCOOP_WALL)
        backing(f'{collection.name}_Scoop{name}', collection, deepest, facing(scoop), 0, materials)
        underside(collection, side, skirt_bottom, lambda y: skin(y, skirt_bottom(y)), span, materials['backing'])


# Rear wing ----------------------------------------------------------------------------

def spline(stations, values, at):
    """The natural cubic through values at stations."""
    h, count = np.diff(stations), len(stations)
    system, slopes = np.eye(count), np.diff(values) / h
    for i in range(1, count - 1):
        system[i, i - 1:i + 2] = h[i - 1], 2 * (h[i - 1] + h[i]), h[i]
    bend = np.linalg.solve(system, np.concatenate([[0], 6 * np.diff(slopes), [0]]))
    i = np.clip(np.searchsorted(stations, at) - 1, 0, count - 2)
    u = at - stations[i]
    return values[i] + u * (slopes[i] - h[i] * (2 * bend[i] + bend[i + 1]) / 6 + u * (bend[i] / 2 + u * (bend[i + 1] - bend[i]) / (6 * h[i])))


def deck_height(body, x, y):
    """The body's height at a point, read across a few points so the gap beside the lid doesn't count."""
    hits = [body.ray_cast(Vector((x + step, y, 40)), Vector((0, 0, -1)), 60)[0] for step in (-.8, -.4, 0, .4, .8)]
    return float(np.median([hit.z if hit else -40.0 for hit in hits]))


def filleted(corners, radius, along=8, around=5):
    """A closed ring through corners (n, 3) with rounded corners, always the same number of points."""
    ring = []
    for i, corner in enumerate(corners):
        before, after = corners[i - 1] - corner, corners[(i + 1) % len(corners)] - corner
        reach = [min(radius, np.linalg.norm(edge) * .45) / max(np.linalg.norm(edge), 1e-6) for edge in (before, after)]
        start, end = corner + before * reach[0], corner + after * reach[1]
        ring += [(1 - u) ** 2 * start + 2 * u * (1 - u) * corner + u * u * end for u in np.linspace(0, 1, around)]
        following = corners[(i + 1) % len(corners)]
        far = following - after * min(radius / max(np.linalg.norm(after), 1e-6), .45)
        ring += [end + (far - end) * u for u in np.linspace(0, 1, along + 2)[1:-1]]
    return np.array(ring)


def ring_mesh(name, collection, grid, material, capped=True, inward=False):
    """A skin through closed rings (rows, points, 3), facing out, with a flat fan over each end."""
    rows, columns = grid.shape[:2]
    around = np.roll(grid, -1, axis=1) - np.roll(grid, 1, axis=1)
    normals = np.cross(around, np.gradient(grid, axis=0))
    normals /= np.maximum(np.linalg.norm(normals, axis=2, keepdims=True), 1e-9)
    outward = np.sum(normals * (grid - grid.mean(axis=1, keepdims=True))) * (-1 if inward else 1)
    normals *= np.sign(outward)
    faces = []
    for i in range(rows - 1):
        for j in range(columns):
            k = (j + 1) % columns
            faces.append((i * columns + j, i * columns + k, (i + 1) * columns + k, (i + 1) * columns + j))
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


def wing(collection, materials):
    body = reference(['NA • Fixed shell'])
    # Half the wing from its tip to the centre, then mirrored, so both sides are the same.
    t = 1 - (1 - np.linspace(0, 1, WING_STATION_COUNT // 2 + 1)) ** 1.3
    mirror = np.array([-1, 1, -1, 1, 1])
    stations = np.concatenate([WING_STATIONS[:0:-1] * mirror, WING_STATIONS])
    reach = np.cumsum(np.concatenate([[0], np.hypot(*np.diff(stations[:, 2:4], axis=0).T)]))
    reach = 2 * reach / reach[-1] - 1
    curves = [spline(reach, column, t) for column in stations.T]
    rings = []
    for lead_x, lead_y, trail_x, trail_y, top in zip(*curves):
        lead, trail = np.array([lead_x, lead_y]), np.array([trail_x, trail_y])
        landed = smoothstep((trail_x - WING_LANDING[0]) / (WING_LANDING[1] - WING_LANDING[0]))
        deck = deck_height(body, *lead)
        lead_low = deck + WING_GAP * (1 - landed) - WING_SINK * landed
        lead_top = deck + WING_GAP * (1 - landed) + WING_FRONT_THICKNESS
        # Behind the lid there is no body to rest on: the rear edge hangs level there.
        rest = max(deck_height(body, *(trail + (lead - trail) * u)) for u in (0, .04, .08)) - WING_SINK
        trail_low = (top - WING_REAR_THICKNESS) * (1 - landed) + min(top - WING_REAR_THICKNESS, max(rest, top - 2.6)) * landed
        rings.append((lead, trail, lead_low, lead_top, trail_low, top))
    lows = gaussian_smooth(np.array([[ring[2], ring[3], ring[4]] for ring in rings]), 2, False)
    grid = []
    for (lead, trail, *_, top), (lead_low, lead_top, trail_low) in zip(rings, lows):
        corners = np.array([(*lead, lead_low), (*lead, lead_top), (*trail, top), (*trail, trail_low)])
        ring = filleted(corners, WING_CORNER_RADIUS)
        span = trail - lead
        u = np.clip((ring[:, :2] - lead) @ span / (span @ span), 0, 1)
        upper = ring[:, 2] > (lead_low + lead_top) / 2 + ((trail_low + top - lead_low - lead_top) / 2) * u
        ring[:, 2] += np.where(upper, WING_CAMBER * 4 * u * (1 - u), 0)
        grid.append(ring)
    # A blunt round tip lying on the body.
    end, centre = grid[-1], grid[-1].mean(axis=0)
    heading = centre - grid[-4].mean(axis=0)
    heading /= np.linalg.norm(heading)
    for angle in np.linspace(0, math.radians(84), 10)[1:]:
        grid.append(centre + (end - centre) * math.cos(angle) + heading * WING_TIP_LENGTH * math.sin(angle))
    half = np.array(grid)
    grid = np.concatenate([half[:0:-1] * (-1, 1, 1), half])
    ring_mesh(collection.name + '_Wing', collection, grid, materials['paint'])
    for side, name in ((1, 'R'), (-1, 'L')):
        rows = []
        for u in np.linspace(0, 1, 8):
            half_x, half_y = np.array(FOOT_HALF_SIZE) * (1 - (1 - FOOT_TAPER) * u)
            plan = [(FOOT_X - half_x, FOOT_Y - half_y), (FOOT_X + half_x, FOOT_Y - half_y),
                    (FOOT_X + half_x * .6, FOOT_Y + half_y), (FOOT_X - half_x * .6, FOOT_Y + half_y)]
            row = filleted(np.array([(x, y, deck_height(body, x, y) - .15 + (WING_GAP + .35) * u) for x, y in plan]), .2, 6, 5)
            rows.append(row * (side, 1, 1))
        ring_mesh(f'{collection.name}_Foot{name}', collection, np.array(rows), materials['paint'])


# Rear bumper --------------------------------------------------------------------------

def exhaust_tip(collection, center, materials):
    """A plain round tail pipe with an open, dark bore, pointing rearwards."""
    turn = np.linspace(0, 2 * math.pi, 40, endpoint=False)

    def pipe(profile):
        return np.array([center + np.column_stack([radius * np.cos(turn), 0 * turn + y, radius * np.sin(turn)]) for y, radius in profile])
    outside = [(TIP_LENGTH, TIP_RADIUS), (.12, TIP_RADIUS), (.03, TIP_RADIUS - .02), (0, TIP_RADIUS - TIP_WALL / 2),
               (.03, TIP_RADIUS - TIP_WALL + .02), (.12, TIP_RADIUS - TIP_WALL), (.5, TIP_RADIUS - TIP_WALL)]
    ring_mesh(collection.name + '_Tip', collection, pipe(outside), materials['chrome'], capped=False)
    bore = [(.5, TIP_RADIUS - TIP_WALL), (2.5, TIP_RADIUS - TIP_WALL), (2.5, .01)]
    ring_mesh(collection.name + '_TipBore', collection, pipe(bore), materials['backing'], capped=False, inward=True)


def undertray(collection, surface, materials):
    """A dark sheet from the lower edge forward to the car's floor, which hangs lower than this bumper."""
    stations = np.linspace(-FLOOR_HALF_WIDTH, FLOOR_HALF_WIDTH, 60)
    edge = surface(stations, 0 * stations + UNDERTRAY_Z)
    start = np.column_stack([edge[:, 0], edge[:, 1] + .5, edge[:, 2]])
    end = np.column_stack([stations * np.sign(edge[-1, 0]), 0 * stations + FLOOR_EDGE[0], 0 * stations + FLOOR_EDGE[1]])
    count = len(stations)
    faces = [(i, i + 1, count + i + 1, count + i) for i in range(count - 1)]
    if np.cross(start[1] - start[0], end[0] - start[0])[2] > 0:
        faces = [face[::-1] for face in faces]
    add_mesh(collection.name + '_Under', collection, np.vstack([start, end]), np.tile([0, -.6, -.8], (2 * count, 1)), faces, materials['backing'])


def rear_bumper(collection, materials):
    clone_stock('bumper-rear', collection, REAR_TOP_Z)
    plan = bumper_plan('bumper-rear', -7.5, -1, 13.0)
    face = smooth_table(REAR_FACE_STATIONS, REAR_FACE_HEIGHTS, REAR_FACE, REAR_FACE_SOFTNESS)
    skin = lambda s, z: face(np.abs(s), z)
    surface = moved_out(plan, skin, -1)

    exhaust = EXHAUST_STATION
    shoulder = NOTCH_TOP_Z - NOTCH_HALF_WIDTH * .9
    arch = [(exhaust - NOTCH_HALF_WIDTH * math.cos(a), shoulder + (NOTCH_TOP_Z - shoulder) * math.sin(a)) for a in np.linspace(0, math.pi, 25)]
    stations, heights = np.array(REAR_LOWER_EDGE).T
    lowest = lambda s: float(np.interp(abs(s), stations, heights))
    notch = [(arch[0][0], lowest(arch[0][0])), *arch, (arch[-1][0], lowest(arch[-1][0]))]
    reach = station_at(plan, 1, REAR_ARCH[0][1]) - 1
    bottom = [(s, lowest(s)) for s in np.linspace(-reach, notch[0][0] - .4, 90)]
    bottom += [*notch, *((s, lowest(s)) for s in np.linspace(notch[-1][0] + .4, reach, 24))]
    outline = valance_outline(plan, REAR_TOP_Z, REAR_LOWER_EDGE[-1][1], REAR_ARCH, bottom)
    lens = round_ended((station_at(plan, 1, SIDELIGHT_Y), SIDELIGHT_Z), SIDELIGHT_HALF_WIDTH, SIDELIGHT_HALF_HEIGHT)
    panel(collection.name + '_Bumper', collection, surface, outline, [lens, mirrored(lens)], materials['paint'], 2.4, .3,
          spacing=REAR_SPACING, edge=REAR_EDGE)
    for name, loop in (('R', lens), ('L', mirrored(lens))):
        panel(f'{collection.name}_Sidelight{name}', collection, sunk(surface, MARKER_SINK), loop, [], materials['tail'], .3,
              spacing=(.4, .25), edge=Edge(radius=.02, clearance=.1))

    # Dark depth behind the notch, wide enough to close the view past the pipe.
    behind = moved_out(plan, lambda s, z: 0 * z + skin(s, 0 * z - 16) - NOTCH_DEPTH, -1)
    around = [(exhaust - 4.5, -16.6), (exhaust + 4.5, -16.9), (exhaust + 4.5, -12.6), (exhaust - 4.5, -12.6)]
    backing(collection.name + '_Exhaust', collection, behind, rounded_loop(around, .3), 0, materials)
    undertray(collection, surface, materials)
    lip = surface(np.array([exhaust]), np.array([TIP_Z]))[0]
    exhaust_tip(collection, lip + (-TIP_INSET, .15, 0), materials)


KIT = {
    ('RacingBeatFront', 'bumper-front'): nose,
    ('RacingBeatSkirts', 'skirts'): skirts,
    ('RacingBeatRear', 'bumper-rear'): rear_bumper,
    ('RacingBeatWing', 'wing'): wing,
}
build_kit(KIT, 'racing-beat', 'Racing Beat Inspired', 'scripts/build-racing-beat.py')
