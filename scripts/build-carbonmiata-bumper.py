"""Build the CarbonMiata widebody inspired front bumper, one file for the NB and NB2.

python3 scripts/build-carbonmiata-bumper.py public

The stock bumper stays down to the brow under the lamps and around the corners, so every seam is the stock
one and the overfenders sit on it. Between them a new skin runs from the brow to a short chin, with the
mouth, a round hole and a creased scoop each side. The outlines are read from dead-front and corner photos,
scaled by the lamps. The nose is drawn as a distance from an upright axis behind it, at (degrees, height)
points: 0 is the middle of the car. Heights and distances are in the GLB files' units.
"""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from arch_curves import cut_triangles, ear_clip, inside, resample, smooth_curve  # noqa: E402
from flare_panels import PAINT, UNDERSIDE, BodySide, Sheets, grid_normals, monotone, unit  # noqa: E402
from glb_mesh import GlbWriter, read_glb, read_surfaces  # noqa: E402

STOCK = 'body/nb/bumper-front/stock.glb'
AXIS_Z = -118
# The new skin's top edge and outer end, on the stock surface.
SKIN_TOP, SKIN_END = -7.8, 58
DARK = UNDERSIDE['name']
MESH = {'name': 'Miata_Trim_Mesh', 'doubleSided': True, 'pbrMetallicRoughness': {
    'baseColorFactor': [.045, .045, .05, 1], 'metallicFactor': .4, 'roughnessFactor': .45}}

# Each table is (degrees, value). The crease falls from above the round hole to the mouth's corner; the fin
# rises from the chin's corner to below the hole.
CREASE_Y = [(0, -14.7), (31, -14.7), (38, -13.2), (44, -11.5), (50, -10.6), (58, -10.3)]
FIN_Y = [(0, -20.15), (31, -20.15), (36, -18.9), (41, -17.4), (46, -16.1), (52, -15.2), (58, -14.9)]
CHIN_Y = [(0, -20.9), (36, -20.95), (53, -20.85), (58, -20.2)]
# How far each line stands out from the brow above it.
CREASE_OUT = [(0, -.8), (31, -.75), (38, -.4), (44, -.05), (50, 0), (58, 0)]
FIN_OUT = [(0, .3), (31, .35), (36, .2), (41, 0), (46, -.3), (52, -.6), (58, -.8)]
CHIN_OUT = [(0, .1), (31, .15), (36, -.1), (41, -.5), (46, -1.1), (52, -1.8), (58, -2.2)]
# The undercut below the brow, and the step down from the crease into the scoop.
UNDERCUT = [(0, .6), (24, .6), (34, .45), (46, 0), (58, 0)]
STEP = [(0, .3), (31, .3), (38, .85), (45, 1.3), (50, .5), (53, 0), (58, 0)]
SCOOP_HOLLOW = .35
# Where the new shape has faded back into the stock corner.
FADE = (46.5, 53.5)
# Its side runs straight down from this height, where the stock one tucks under, up to the hidden outer end.
FULL_TO, FULL_END = -17.2, (51, 58)
COLUMN_STEP = .5

# Seen from the front, as (x, y).
MOUTH = [(0, -9.5), (13.2, -9.5), (14.9, -10.1), (18.2, -14.6), (18.25, -15.3), (17.35, -19.6), (16.8, -20), (0, -20)]
HOLE, HOLE_RADIUS = (26.5, -13.55), 1.6
MOUTH_LIP, MOUTH_DEPTH, HOLE_LIP, HOLE_DEPTH = 1.1, 5, .5, 4
WIRE_GAP, WIRE_WIDTH, WIRE_SLOPE, WIRE_DEPTH = .95, .1, .6, 1.0
# Degrees are stretched to about inches wherever a curve is cut or measured.
INCHES_PER_DEGREE = .6


def to_nose(points):
    """(distance, height, degrees) of (x, y, z) points."""
    x, z = np.abs(points[..., 0]), AXIS_Z - points[..., 2]
    return np.stack([np.hypot(x, z), points[..., 1], np.degrees(np.arctan2(x, z))], axis=-1)


def from_nose(distance, degrees, height):
    turn = np.radians(degrees)
    return np.stack(np.broadcast_arrays(distance * np.sin(turn), height, AXIS_Z - distance * np.cos(turn)), axis=-1)


class StockNose(BodySide):
    PIXELS = 10

    def _draw(self, corners):
        ahead = (corners[:, :, 2] < AXIS_Z - 5).all(axis=1) & (corners[:, :, 0] > -2).all(axis=1)
        turned = to_nose(corners[ahead])
        super()._draw(turned * (1, 1, INCHES_PER_DEGREE))

    def distance(self, degrees, height):
        return self.reach(np.stack(np.broadcast_arrays(np.multiply(degrees, INCHES_PER_DEGREE), height), axis=-1).astype(float))


class Skin:
    """The new surface: its distance at any (degrees, height), and its grid."""

    def __init__(self, stock):
        self.stock = stock

    def lines(self, degrees):
        return {name: monotone(degrees, *np.array(table, float).T) for name, table in (
            ('crease', CREASE_Y), ('fin', FIN_Y), ('chin', CHIN_Y), ('crease_out', CREASE_OUT), ('fin_out', FIN_OUT),
            ('chin_out', CHIN_OUT), ('undercut', UNDERCUT), ('step', STEP))}

    def distance(self, degrees, height):
        degrees, height = np.broadcast_arrays(np.asarray(degrees, float), np.asarray(height, float))
        at = self.lines(degrees)
        brow = self.stock.distance(degrees, SKIN_TOP)
        # Down to the crease: the brow rolls under, then the face runs straight to the crease.
        down = np.clip((SKIN_TOP - height) / (SKIN_TOP - at['crease']), 0, 1)
        roll = np.clip((SKIN_TOP - height) / 2, 0, 1)
        upper = .25 * roll * (1 - roll) * 4 * .6 - at['undercut'] * roll ** 2 * (3 - 2 * roll) * (1 - down)
        upper = upper + at['crease_out'] * down ** 1.3
        into = np.clip((at['crease'] - height) / STEP_HEIGHT, 0, 1)
        across = np.clip((at['crease'] - STEP_HEIGHT - height) / (at['crease'] - STEP_HEIGHT - at['fin']), 0, 1)
        floor = at['crease_out'] - at['step']
        scoop = floor + (at['fin_out'] - floor) * across ** 1.25 - SCOOP_HOLLOW * at['step'] * np.sin(np.pi * across)
        below = np.clip((at['fin'] - height) / (at['fin'] - at['chin']), 0, 1)
        under = at['fin_out'] + (at['chin_out'] - at['fin_out']) * below ** 1.6
        kit = np.where(height > at['crease'], upper, at['crease_out'] + (scoop - at['crease_out']) * into)
        kit = brow + np.where(height < at['fin'], under, kit)
        fade = np.clip((degrees - FADE[0]) / (FADE[1] - FADE[0]), 0, 1)
        fade = np.maximum(fade, np.clip(1 - (SKIN_TOP - height) / .9, 0, 1))
        fade = fade ** 2 * (3 - 2 * fade)
        tuck = np.clip((degrees - FULL_END[0]) / (FULL_END[1] - FULL_END[0]), 0, 1)
        corner = self.stock.distance(degrees, np.maximum(height, FULL_TO))
        corner = corner + (self.stock.distance(degrees, height) - corner) * tuck ** 2 * (3 - 2 * tuck)
        return kit + (corner - kit) * fade

    def points(self, degrees, height):
        return from_nose(self.distance(degrees, height), degrees, height)

    def rows(self):
        """Heights from the brow to the chin at every column, close together at the crease and the fin."""
        degrees = np.linspace(0, SKIN_END, round(SKIN_END * INCHES_PER_DEGREE / COLUMN_STEP) + 1)
        at = self.lines(degrees)
        top, crease, fin, chin = (np.asarray(line)[:, None] for line in (np.full(len(degrees), SKIN_TOP), at['crease'], at['fin'], at['chin']))
        share = lambda count: np.linspace(0, 1, count)[None]  # noqa: E731
        heights = np.concatenate([
            top + (crease + .12 - top) * share(18) ** 1.15, crease - STEP_HEIGHT * share(4),
            crease - STEP_HEIGHT + (fin + STEP_HEIGHT + .12 - crease) * share(14)[:, 1:],
            fin + (chin - fin) * share(8)], axis=1)
        return degrees[:, None], heights


STEP_HEIGHT = .32


def front_view(skin, points):
    """(degrees, height) of points given as they are seen from the front."""
    x, y = np.array(points, float).T
    degrees = np.degrees(np.arcsin(x / 36))
    for _ in range(12):
        degrees = np.degrees(np.arcsin(np.clip(x / skin.distance(degrees, y), -1, 1)))
    return np.column_stack([degrees, y])


def mouth_outline():
    """The half mouth with softened corners, from the middle at the top to the middle at the bottom."""
    return smooth_curve(MOUTH, .3, .3)


def hole_outline():
    turn = np.linspace(0, 2 * np.pi, 49)
    return np.column_stack([HOLE[0] + HOLE_RADIUS * np.cos(turn), HOLE[1] + HOLE_RADIUS * np.sin(turn)])


def stretched(loop):
    return loop * (INCHES_PER_DEGREE, 1)


def cut(corners, loop):
    """Triangles of vertex rows (position, normal, uv), without what lies inside a (degrees, height) loop."""
    nose = to_nose(corners[..., :3]) * (1, 1, INCHES_PER_DEGREE)
    return cut_triangles(np.concatenate([nose, corners], axis=2), stretched(loop))[..., 3:]


def add_rows(sheets, material, corners, both_sides=True):
    if both_sides:
        flat = corners.reshape(-1, corners.shape[-1])
        sheets.add(material, flat[:, :3], flat[:, 3:6], np.arange(len(flat)).reshape(-1, 3))
    else:
        vertices = corners.reshape(-1, 8)
        sheets.pieces.setdefault(material, []).append((vertices, np.arange(len(vertices)).reshape(-1, 3)))


def add_stock(sheets, public):
    """The stock bumper's brow and corners, on both sides."""
    removed = np.array([(-20, SKIN_TOP), (SKIN_END, SKIN_TOP), (SKIN_END, -40), (-20, -40)], float)
    for material, vertices, triangles in read_surfaces(*read_glb(public / STOCK)):
        kept = cut(vertices[triangles].astype(float), removed)
        if len(kept):
            add_rows(sheets, material, kept, both_sides=False)


def add_skin(sheets, skin, holes):
    degrees, heights = skin.rows()
    grid = skin.points(degrees, heights)
    normals = grid_normals(grid, from_nose(1, degrees, 0) - (0, 0, AXIS_Z))
    normals[0, :, 0] = 0
    # Along the stock surface the skin takes its normals, so the paint runs on without a line.
    for edge in ((slice(None), 0), (-1, slice(None))):
        normals[edge] = stock_normals(skin.stock, np.broadcast_to(degrees, heights.shape)[edge], heights[edge])
    normals = unit(normals)
    rows, columns = heights.shape
    index = np.arange(rows * columns).reshape(rows, columns)
    a, b, c, d = (corner.ravel() for corner in (index[:-1, :-1], index[1:, :-1], index[1:, 1:], index[:-1, 1:]))
    triangles = np.vstack([np.column_stack([a, b, c]), np.column_stack([a, c, d])])
    table = np.hstack([grid.reshape(-1, 3), normals.reshape(-1, 3), np.zeros((rows * columns, 2))])
    corners = table[triangles]
    for hole in holes:
        corners = cut(corners, hole)
    add_rows(sheets, PAINT, corners)

    # Tucked behind the stock metal, so no light shows through the joint.
    inwards = unit((0, 0, AXIS_Z) - grid * (1, 0, 1))
    past_end = from_nose(36, SKIN_END + .4, 0) - from_nose(36, SKIN_END, 0)
    for edge, beyond in ((np.s_[:, 0], (0, .2, 0)), (np.s_[-1], past_end)):
        tucked = grid[edge] + beyond + inwards[edge] * .25
        sheets.add_grid(PAINT, np.stack([grid[edge], tucked], axis=1), np.stack([normals[edge]] * 2, axis=1))

    # The chin's rounded lower edge, and the dark floor behind it.
    chin, below = grid[:, -1], np.array((0, -1., 0))
    outwards = unit(normals[:, -1] * (1, 0, 1))
    turn = np.linspace(0, np.pi / 2, 4)[None, :, None]
    roll = chin[:, None] + CHIN_ROLL * (np.sin(turn) * below - (1 - np.cos(turn)) * outwards[:, None])
    sheets.add_grid(PAINT, roll, np.cos(turn) * outwards[:, None] + np.sin(turn) * below)
    inner = roll[:, -1] - outwards * np.array((CHIN_FLOOR, 0, CHIN_FLOOR))
    sheets.add_grid(DARK, np.stack([roll[:, -1], inner], axis=1), np.broadcast_to(below, (len(chin), 2, 3)))


CHIN_ROLL, CHIN_FLOOR = .22, 7


def stock_normals(stock, degrees, height, step=.4):
    around = from_nose(stock.distance(degrees + step, height), degrees + step, height) - from_nose(
        stock.distance(degrees - step, height), degrees - step, height)
    upwards = from_nose(stock.distance(degrees, height + step), degrees, height + step) - from_nose(
        stock.distance(degrees, height), degrees, height)
    normals = np.cross(around, upwards)
    outwards = from_nose(1, degrees, 0) - (0, 0, AXIS_Z)
    return unit(normals * np.sign((normals * outwards).sum(axis=-1, keepdims=True)))


def add_duct(sheets, rim, inwards, lip, depth):
    """Walls straight back from an opening's rim: a painted lip, then dark, with a dark end."""
    back = np.array((0, 0, 1.))
    edge = .1
    rows = [rim, rim + inwards * edge * .3 + back * edge * .3, rim + inwards * edge + back * edge, rim + inwards * edge + back * lip]
    front = unit(inwards - back)
    normals = np.stack([unit(front - back * .8), front, inwards, inwards], axis=1)
    sheets.add_grid(PAINT, np.stack(rows, axis=1), normals)
    end = rows[-1] + back * depth
    sheets.add_grid(DARK, np.stack([rows[-1], end], axis=1), np.stack([inwards, inwards], axis=1))
    if np.allclose(rim[0], rim[-1]):
        loop = end[:-1]
        sheets.add(DARK, loop, np.tile(-back, (len(loop), 1)), ear_clip(loop[:, :2]))


def inward_ways(outline):
    """Across an outline seen from the front, towards its inside."""
    along = np.gradient(outline, axis=0)
    if np.allclose(outline[0], outline[-1]):
        along[0] = along[-1] = outline[1] - outline[-2]
    ways = np.column_stack([along[:, 1], -along[:, 0], np.zeros(len(along))])
    middle = (outline.min(axis=0) + outline.max(axis=0)) / 2
    towards = middle - outline
    return unit(ways * np.sign((ways[:, :2] * towards).sum()))


def add_mouth_mesh(sheets, skin, outline):
    """Expanded metal across the mouth, set back behind the lip, with darkness behind it."""
    loop = np.vstack([outline, outline[::-1] * (-1, 1)])
    behind = lambda points, depth: from_front(skin, points) + (0, 0, depth)  # noqa: E731
    for slope in (WIRE_SLOPE, -WIRE_SLOPE):
        across = np.array((-slope, 1)) / np.hypot(slope, 1) * WIRE_WIDTH / 2
        for start in np.arange(-34, 18, WIRE_GAP):
            line = np.array([(x, start + slope * x) for x in np.arange(0, 19.01, .25)])
            covered = inside(line, loop)
            for run in np.split(np.arange(len(line)), np.flatnonzero(np.diff(covered.astype(int))) + 1):
                if covered[run[0]] and len(run) > 1:
                    wire = line[[*run[::4], run[-1]]] if (len(run) - 1) % 4 else line[run[::4]]
                    strip = np.stack([behind(wire + across, WIRE_DEPTH), behind(wire - across, WIRE_DEPTH)], axis=1)
                    sheets.add_grid(MESH['name'], strip, np.broadcast_to((0, 0, -1.), strip.shape))
    columns = np.linspace(0, 1, 12)[:, None] * 19
    rows = np.linspace(-8.8, -20.6, 5)[None]
    flat = np.stack(np.broadcast_arrays(columns, rows), axis=-1)
    wall = behind(flat.reshape(-1, 2), MOUTH_DEPTH).reshape(*flat.shape[:2], 3)
    sheets.add_grid(DARK, wall, np.broadcast_to((0, 0, -1.), wall.shape))


def from_front(skin, points):
    degrees, heights = front_view(skin, points).T
    return skin.points(degrees, heights)


def main(public):
    skin = Skin(StockNose([public / STOCK], (-4, -22), (SKIN_END * INCHES_PER_DEGREE + 4, -3)))
    mouth, hole = resample(mouth_outline(), .3), hole_outline()
    # The mouth's cut runs past the middle, where the two halves meet.
    seen_mouth = np.vstack([mouth, (-3, mouth[-1, 1]), (-3, mouth[0, 1])])
    loops = [front_view(skin, loop) for loop in (seen_mouth, hole[:-1])]

    sheets = Sheets()
    add_stock(sheets, public)
    add_skin(sheets, skin, loops)
    add_duct(sheets, from_front(skin, mouth), inward_ways(mouth), MOUTH_LIP, MOUTH_DEPTH)
    add_duct(sheets, from_front(skin, hole), inward_ways(hole), HOLE_LIP, HOLE_DEPTH)
    add_mouth_mesh(sheets, skin, mouth)
    write(sheets, public / 'body/nb/bumper-front/carbonmiata.glb', public)


def write(sheets, path, public):
    """One surface per material, with the vertices the cuts left doubled welded again."""
    surfaces = []
    for material, pieces in sheets.pieces.items():
        rows = np.vstack([vertices[triangles].reshape(-1, 8) for vertices, triangles in pieces]).round(4) + 0.
        vertices, index = np.unique(rows, axis=0, return_inverse=True)
        triangles = index.reshape(-1, 3)
        sides = vertices[triangles][:, :, :3]
        area = np.linalg.norm(np.cross(sides[:, 1] - sides[:, 0], sides[:, 2] - sides[:, 0]), axis=1)
        surfaces.append((material, vertices, triangles[area > 1e-6]))
    GlbWriter(*read_glb(public / STOCK), [UNDERSIDE, MESH]).write(path, 'Miata_Aero_CarbonMiataFront', surfaces)


main(Path(sys.argv[1]))
