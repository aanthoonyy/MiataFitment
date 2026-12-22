"""Create the Eunos shop-option parts for the NA: two front air dam skirts and the floating trunk spoiler.

blender -b --python-exit-code 1 --python scripts/build-factory-options.py -- build/factory-options

Measured from Mazda's own option catalogue, owners' photos of the spoiler and Moss's photo of
the reproduction lip, with each catalogue camera fitted to the car's lamps. Skirt B is the lip
the US R package wore.
"""
import math
import sys
from pathlib import Path

import bmesh
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from kit_panels import (  # noqa: E402
    FRONT_ARCH, Edge, backing, build_kit, bumper_plan, clone_stock, gaussian_smooth, panel, reference, rounded_loop,
    smoothstep, station_at,
)
from mathutils import Vector  # noqa: E402
from wing_parts import deck_height, loft, rounded_section, standing_leg  # noqa: E402

GENERATOR = 'scripts/build-factory-options.py'

# Front lips ---------------------------------------------------------------------------

STATION_STEP, HEIGHT_STEP = .25, .05
# The lower edge of the stock face is searched for between these heights.
SCAN_TOP_Z, SCAN_BOTTOM_Z = -16.5, -19.6
# A step inwards larger than this means the ray has passed the face and met the edge's return.
SKIN_JUMP = .2
# Behind this station the edge already turns into the wheel arch.
LAST_EDGE_STATION = 37.5
# A ragged step in the return behind the stock edge would hang into the duct: these distances
# out, below this height and further than this behind the face.
RAGGED_X, RAGGED_Z, RAGGED_DEPTH = (17, 21), -18.12, .3
LIP_SPACING = (.28, .13)
# The lip is tucked up behind the bumper's lower edge by this much, so the edge covers its top.
TUCK_HEIGHT, TUCK_DEPTH = .45, .16
# Height below the bumper by station from the centre out; the ends run out at the wheel arch.
LIP_DROP = [(0, 2.3), (12, 2.35), (22, 2.4), (30, 2.35), (34, 2.0), (37, 1.45), (39.5, .75)]
ARCH_GAP = .3
# The recess (A) and the scoop (B) fill the same place on each flank.
DUCT_INNER, DUCT_OUTER, DUCT_DEPTH = 18.6, 30.0, 1.4

# A: a near-flat face with a crisp lower edge. (share of the drop, offset from the bumper face)
FACE_A = [(-.3, -.16), (0, -.06), (.15, .02), (.6, .12), (1, .14)]
EDGE_A = Edge(radius=.09, clearance=.1)
RECESS_DEPTH, RECESS_WALL = .42, .12
# B: a full, rounded face that turns under, with a cut scoop.
FACE_B = [(-.3, -.16), (0, -.05), (.18, .3), (.42, .5), (.68, .42), (.88, .12), (1, -.16)]
EDGE_B = Edge(radius=.16, clearance=.1)
SCOOP_SLANT, SCOOP_SOFTNESS, SCOOP_BACK = 1.3, .22, 1.5
FACE_SOFTNESS = .05

# Floating spoiler ---------------------------------------------------------------------

# From the centre out: x, front y, rear y, top of the front edge, top of the rear edge, thickness.
SPOILER_STATIONS = np.array([
    (0, -.7, -5.7, 9.85, 10.65, 1.8), (6, -.4, -5.4, 9.75, 10.5, 1.78), (11, .3, -4.55, 9.5, 10.15, 1.7),
    (15, 1.4, -3.3, 9.1, 9.65, 1.6), (18.5, 2.9, -1.5, 8.6, 9.05, 1.4), (21.5, 4.5, .55, 8.0, 8.35, 1.15),
    (23.6, 5.75, 2.4, 7.45, 7.7, .92), (25, 6.3, 3.7, 7.1, 7.25, .74),
])
SPOILER_ROWS = 60
SPOILER_POINTS, SPOILER_SOFTNESS = 48, .24
FRONT_THICKNESS_SHARE, TOP_CAMBER = .55, .12
TIP_LENGTH, TIP_ROWS = 1.1, 9
# Corners (x, y) of each support, at the lid and where it runs into the blade: rear pair, then front pair.
CENTRE_FOOT = [(-.72, -2.9), (.72, -2.9), (.72, .2), (-.72, .2)]
CENTRE_TOP = [(-.95, -4.7), (.95, -4.7), (.95, -1.4), (-.95, -1.4)]
END_FOOT = [(17.9, -.7), (19.9, 0), (20.1, 2.7), (18.1, 2.3)]
END_TOP = [(15.2, -2.3), (22.2, 2.0), (22.2, 4.2), (15.2, .9)]
SUPPORT_ROWS, SUPPORT_SINK, SUPPORT_SOFTNESS = 14, .3, .26


def symmetric_curve(rows, softness, reach):
    """A smooth even curve(s) through (distance from centre, value) rows."""
    at, values = np.array(rows).T
    stations = np.arange(0, reach, STATION_STEP)
    half = np.interp(stations, at, values)
    whole = gaussian_smooth(np.concatenate([half[:0:-1], half]), softness / STATION_STEP, False)[len(half) - 1:]
    return lambda s: np.interp(np.abs(s), stations, whole)


def bumper_edge(plan, reach):
    """The stock face's lower edge, as height(s), and how far it lies outside the plan curve, as offset(s)."""
    stock = reference(['Stock • bumper-front'])
    rows = []
    for station in np.arange(0, LAST_EDGE_STATION, STATION_STEP):
        point, normal = plan(station)
        outward, last = Vector((*normal, 0)), None
        for z in np.arange(SCAN_TOP_Z, SCAN_BOTTOM_Z, -HEIGHT_STEP):
            origin = Vector((*point, z)) + outward * 5
            hit, *_ = stock.ray_cast(origin, -outward, 20)
            offset = 5 - (hit - origin).length if hit else -20
            if last and offset < last[1] - SKIN_JUMP:
                break
            last = (z, offset)
        rows.append((station, *last))
    stations, heights, offsets = np.array(rows).T
    return (symmetric_curve(np.column_stack([stations, heights]), 2, reach),
            symmetric_curve(np.column_stack([stations, offsets]), 2, reach))


def trim_ragged_return(collection, plan, edge_offset):
    stations = np.arange(-LAST_EDGE_STATION, LAST_EDGE_STATION, STATION_STEP)
    points, normals = plan(stations)
    face_line = points + normals * (edge_offset(stations) - RAGGED_DEPTH)[:, None]

    def is_ragged(face):
        center = np.array(face.calc_center_median()[:2])
        if not RAGGED_X[0] < abs(center[0]) < RAGGED_X[1] or any(v.co.z > RAGGED_Z for v in face.verts):
            return False
        nearest = np.argmin(np.linalg.norm(face_line - center, axis=1))
        return (center - face_line[nearest]) @ normals[nearest] < 0
    for obj in collection.objects:
        bm = bmesh.new()
        bm.from_mesh(obj.data)
        ragged = [face for face in bm.faces if is_ragged(face)]
        if ragged:
            bmesh.ops.delete(bm, geom=ragged, context='FACES')
            bm.to_mesh(obj.data)
        bm.free()


def face_curve(points):
    shares, offsets = np.array(points).T
    fine = np.arange(shares[0], shares[-1] + .3, .005)
    smooth = gaussian_smooth(np.interp(fine, shares, offsets), FACE_SOFTNESS / .005, False)
    return lambda share: np.interp(share, fine, smooth)


def lip_surface(plan, edge, face, recess):
    """The lip over (station, inches below the bumper edge, downwards negative)."""
    edge_height, edge_offset = edge
    drop = symmetric_curve(LIP_DROP, 1.0, 45)

    def surface(s, v):
        point, normal = plan(s)
        share = np.where(v > 0, -v / 1.5, -v / drop(s))
        # The bulge dies away with the lip's height towards the wheel.
        fullness = smoothstep(drop(s) / LIP_DROP[0][1] - .1)
        offset = edge_offset(s) + face(share) * np.where(v > 0, 1, fullness) - recess(np.abs(s), v)
        flat = point + normal * offset[:, None]
        return np.stack([-flat[:, 0], flat[:, 1], edge_height(s) + v], axis=1)
    return surface


def lip_outline(plan):
    drop = symmetric_curve(LIP_DROP, 1.0, 45)
    end = station_at(plan, 1, FRONT_ARCH[1][1] + ARCH_GAP)
    stations = np.linspace(-end, end, 260)
    bottom = [(s, -drop(s)) for s in stations]
    return rounded_loop([*bottom, (end, TUCK_HEIGHT), (-end, TUCK_HEIGHT)], .14, .22)


def no_recess(s, v):
    return 0 * v


def flush_recess(s, v):
    """Skirt A's shallow pocket, open to the bumper's edge above it."""
    across = np.minimum(s - DUCT_INNER, DUCT_OUTER - s)
    return RECESS_DEPTH * smoothstep(across / RECESS_WALL) * smoothstep((v + DUCT_DEPTH) / RECESS_WALL)


def lip_a(collection, materials):
    clone_stock('bumper-front', collection)
    plan = bumper_plan('bumper-front', -9.5, 1, 132.5)
    edge = bumper_edge(plan, 41)
    trim_ragged_return(collection, plan, edge[1])
    surface = lip_surface(plan, edge, face_curve(FACE_A), flush_recess)
    panel(collection.name + '_Lip', collection, surface, lip_outline(plan), [], materials['paint'], 1.2, 0, LIP_SPACING, EDGE_A)


def lip_b(collection, materials):
    clone_stock('bumper-front', collection)
    plan = bumper_plan('bumper-front', -9.5, 1, 132.5)
    edge = bumper_edge(plan, 41)
    trim_ragged_return(collection, plan, edge[1])
    surface = lip_surface(plan, edge, face_curve(FACE_B), no_recess)
    above = TUCK_HEIGHT - .2
    scoop = rounded_loop([(DUCT_INNER + SCOOP_SLANT, -DUCT_DEPTH), (DUCT_OUTER - SCOOP_SLANT, -DUCT_DEPTH),
                          (DUCT_OUTER, above), (DUCT_INNER, above)], SCOOP_SOFTNESS, .16)
    scoops = [scoop, (scoop * (-1, 1))[::-1]]
    panel(collection.name + '_Lip', collection, surface, lip_outline(plan), scoops, materials['paint'], 1.2, SCOOP_BACK, LIP_SPACING, EDGE_B)
    behind = lip_surface(plan, edge, lambda share: 0 * share - SCOOP_BACK, no_recess)
    for name, loop in zip('RL', scoops):
        backing(f'{collection.name}_Scoop{name}', collection, behind, loop * (1, 1.15), 0, materials)


def spline(stations, values, at):
    """The cubic through values at stations, level at the first one and free at the last."""
    h, count = np.diff(stations), len(stations)
    system, slopes = np.eye(count), np.diff(values) / h
    system[0, :2] = 2 * h[0], h[0]
    for i in range(1, count - 1):
        system[i, i - 1:i + 2] = h[i - 1], 2 * (h[i - 1] + h[i]), h[i]
    bend = np.linalg.solve(system, np.concatenate([[6 * slopes[0]], 6 * np.diff(slopes), [0]]))
    i = np.clip(np.searchsorted(stations, at) - 1, 0, count - 2)
    u = at - stations[i]
    return values[i] + u * (slopes[i] - h[i] * (2 * bend[i] + bend[i + 1]) / 6 + u * (bend[i] / 2 + u * (bend[i + 1] - bend[i]) / (6 * h[i])))


def spoiler_station(x):
    return [float(spline(SPOILER_STATIONS[:, 0], column, x)) for column in SPOILER_STATIONS[:, 1:].T]


def spoiler_section(x):
    """The blade's ring at x: a full rear edge, a slimmer front one and a slightly crowned top."""
    front_y, rear_y, front_z, rear_z, thickness = spoiler_station(x)
    middle = ((front_y + rear_y) / 2, (front_z + rear_z) / 2 + TOP_CAMBER)
    corners = np.array([
        (front_y, front_z - thickness * FRONT_THICKNESS_SHARE), (front_y, front_z), middle, (rear_y, rear_z),
        (rear_y + .1, rear_z - thickness * .55), (rear_y + .75, rear_z - thickness),
    ])
    ring = rounded_section(corners, SPOILER_SOFTNESS * thickness / 1.2, SPOILER_POINTS)
    return np.column_stack([np.full(len(ring), x), ring])


def blade_underside(x, y):
    front_y, rear_y, front_z, rear_z, thickness = spoiler_station(abs(x))
    along = np.clip((front_y - y) / (front_y - rear_y), 0, 1)
    front = front_z - thickness * FRONT_THICKNESS_SHARE
    return front + (rear_z - thickness - front) * along


def support(name, collection, material, foot, top, deck):
    """A support that widens smoothly as it runs up into the blade."""
    foot, top = np.array(foot, dtype=float), np.array(top, dtype=float)
    # The sides stay upright and flare near the top, while the rear and front edges lean steadily.
    sections = [(foot + (top - foot) * (share ** 3.2, share), share) for share in np.linspace(0, 1, SUPPORT_ROWS)]
    heights = deck, lambda x, y: blade_underside(x, y) + SUPPORT_SINK
    standing_leg(name, collection, material, sections, heights, SUPPORT_SOFTNESS)


def floating_spoiler(collection, materials):
    deck = deck_height()
    reach = SPOILER_STATIONS[-1, 0]
    half = [spoiler_section(x) for x in reach * np.linspace(0, 1, SPOILER_ROWS)]
    end, before = half[-1], half[-2]
    centre = end.mean(axis=0)
    heading = centre - before.mean(axis=0)
    heading /= np.linalg.norm(heading)
    for angle in np.linspace(0, math.radians(85), TIP_ROWS)[1:]:
        half.append(centre + (end - centre) * math.cos(angle) + heading * TIP_LENGTH * math.sin(angle))
    half = np.array(half)
    loft(collection.name + '_Blade', collection, np.concatenate([half[:0:-1] * (-1, 1, 1), half]), materials['paint'])
    support(collection.name + '_SupportC', collection, materials['paint'], CENTRE_FOOT, CENTRE_TOP, deck)
    support(collection.name + '_SupportR', collection, materials['paint'], END_FOOT, END_TOP, deck)
    left = [np.array(corners) * (-1, 1) for corners in (END_FOOT, END_TOP)]
    support(collection.name + '_SupportL', collection, materials['paint'], *left, deck)


build_kit({('OemLipA', 'bumper-front'): lip_a}, 'oem-lip-a', 'OEM Lip A Inspired', GENERATOR)
build_kit({('OemLipB', 'bumper-front'): lip_b}, 'oem-lip-b', 'R-Package Lip Inspired', GENERATOR)
build_kit({('OemSpoiler', 'wing'): floating_spoiler}, 'oem-spoiler', 'OEM Spoiler Inspired', GENERATOR)
