"""Create a kit inspired by the 1991 MX-5 Le Mans edition on the NA stock mounting surfaces.

blender -b --python-exit-code 1 --python scripts/build-le-mans.py -- build/le-mans

Mazda UK's 24 Le Mans cars wore the "Finish Line" dealer kit: front aerobumper NA10 V4 050F,
side sills NA10 V4 910F and rear aerobumper NA10 V4 930F. Heights and offsets are measured from
eight photos of one car, by fitting each camera to the stock lamps, markers and door lines. The
skins keep the stock face where the photos match it.
"""
import math
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from kit_panels import (  # noqa: E402
    FRONT_ARCH, FRONT_TOP_Z, REAR_ARCH, REAR_TOP_Z, Edge, add_mesh, build_kit, bumper_plan, clone_stock, gaussian_smooth, panel,
    rounded_loop, smoothstep, station_at, surface_frame, triangulate,
)
from nose_panels import (  # noqa: E402
    ColumnSpacing, Funnel, across_at, arch_ends, dark_hole, eased, either_side, lenses, mirrored, moved_out, rolled_rim, round_ended,
    skin_outline, skin_panel, smooth_table,
)
from skirt_panels import (  # noqa: E402
    BODY_LINE, DOOR_SILL, RETURN_DEPTH, SEAT, SKIRT_EDGE, SKIRT_SPACING, body_side, line, ramp, section, skirt_outline, smooth_arches,
    underside, upper_of,
)

# Front bumper -------------------------------------------------------------------------

NOSE_SPACING = (.32, .2)
NOSE_COLUMNS = [(0, 1.2), (14, 1), (17, 1), (19, 1.8), (31, 1.8), (80, 1.8)]
# Inches outside the stock plan curve, by distance round the nose (rows, centre to wheel arch)
# and height (columns): the stock face, carried on down to the shelf.
NOSE_STATIONS = [0, 16, 20, 24, 27, 30, 33, 36, 39, 42]
NOSE_HEIGHTS = [-8, -8.8, -10, -11.5, -13, -14.5, -16, -17.7, -19.4, -21]
NOSE_FACE = [
    [0, 0, 0, -.33, -1.08, -2.15, -3.28, -4.4, -5.5, -6.6],
    [0, 0, 0, -.33, -1.08, -2.15, -3.28, -4.4, -5.5, -6.6],
    [0, 0, -.03, -.39, -1.16, -2.31, -3.45, -4.6, -5.7, -6.8],
    [.05, .06, -.04, -.46, -1.37, -2.57, -3.76, -4.95, -6.1, -7.2],
    [.08, .08, -.04, -.44, -1.31, -2.48, -3.65, -4.85, -6.0, -7.1],
    [.06, .02, -.13, -.42, -1.07, -2.11, -3.2, -4.4, -5.5, -6.5],
    [.04, .02, -.13, -.28, -.78, -1.6, -2.5, -3.6, -4.7, -5.7],
    [0, .05, -.06, -.19, -.6, -1.16, -1.85, -2.75, -3.75, -4.7],
    [-.03, .03, -.02, -.2, -.48, -.85, -1.35, -2.1, -3.0, -3.8],
    [-.05, 0, 0, -.18, -.42, -.75, -1.2, -1.85, -2.7, -3.5],
]
# One of the two mouth openings, either side of an upright bar: the crest its surround falls in from.
MOUTH_TOP_Z, MOUTH_TIP_Z, MOUTH_LOW_Z = -12.3, -13.6, -18.15
BAR_HALF_WIDTH, MOUTH_HALF_WIDTH, MOUTH_SHOULDER = .72, 16.3, 2.6
# How full the bow along the bottom is; 1 would be an ellipse.
MOUTH_BOW, MOUTH_SOFTNESS = .9, .16
# How far the dark edge lies inside the crest, and how far behind it: nearly nothing along the top and bar.
MOUTH_LIP, MOUTH_END_REACH, MOUTH_FLOOR_REACH, MOUTH_DEPTH = .14, 1.7, 1.55, 2.4
MOUTH_BACK_OFFSET = -8.6
# The opening the stock side marker sits in: centre along the body, height, half sizes.
MARKER_Y, MARKER_Z, MARKER_HALF_WIDTH, MARKER_HALF_HEIGHT = 138.05, -9.94, 3.22, 1.03

# The shelf under the bumper: a blade across the middle and a deeper winglet out to each wheel.
SHELF_SPACING, SHELF_EDGE = (.45, .12), Edge(radius=.08, clearance=.08)
SHELF_RETURN = 1.6
# (station, height) of the crease where the shelf leaves the bumper, and the bottom edge's height.
SHELF_CREASE = [(0, -19.25), (14, -19.25), (22, -19.4), (30, -19.15), (36, -18.9), (42, -18.75)]
SHELF_BOTTOM_Z, SHELF_TUCK = -21.4, .32
# The bumper's own edge stops this far above the crease, so its roll ends where the shelf comes out.
NOSE_EDGE_RISE = .05
# (station, offset from the plan curve) of the outer edges.
BLADE_EDGE = [(0, -4.6), (7, -4.2), (14, -3.15)]
WINGLET_EDGE = [(14, -2.8), (18, -3.35), (22, -3.95), (26, -4.25), (30, -4.0), (34, -3.15), (38, -2.35), (42, -1.8)]
BLADE_REACH, WINGLET_START = 14.05, 13.8
# Share of the shelf's drop after which its face turns upright.
BLADE_BEVEL, WINGLET_BEVEL = .72, .86
# Openings (from, to, top, bottom) through the shelf.
BLADE_SLOTS = [(.35, 6.4, -19.42, -20.12), (7.1, 13.15, -19.42, -20.12)]
WINGLET_SLOT = (15.3, 21.3, -19.6, -20.55)
SLOT_BACK = 1.5

# Side sills ---------------------------------------------------------------------------

# The ledge under the door: how far it drops from the sill, how far it stands out, and how upright it falls.
LEDGE_DROP, LEDGE_REACH, LEDGE_TUCK, LEDGE_RADII = .55, .85, .3, (.22, .2)
LEDGE_FADE = (46, 57)
SILL_BOTTOM = [(41, -20.5), (50, -20.7), (60, -20.95), (75, -21.2), (95, -21.4), (100, -21.6), (105, -21.75)]
# A soft crease climbs rearwards, and below it the sill kicks out: (y, z) and slope by y.
KICK_CREASE = [(41, -17.1), (50.5, -17.8), (81, -19.96), (105, -21.6)]
KICK_SLOPE = [(41, .3), (55, .3), (72, .2), (90, 0), (105, 0)]
KICK_RADIUS = .2
# The rear panel stands further off the body towards the wheel, starting from (y, y) and the body line.
PANEL_RISE, PANEL_RISE_Y, PANEL_RISE_DROP = .7, (50.5, 43.2), 1.5
# A recess in it, as (y, z), stays by the body: open ahead, ending rearwards in a leaning black slot.
RECESS = [(43.0, -17.0), (47.7, -16.55), (49.2, -10.3), (41.75, -10.55)]
EVEN_COLUMNS = ColumnSpacing([(0, 1), (115, 1)])
RECESS_HINGE, RECESS_EASE = ((47.7, -16.55), (49.2, -10.3)), 3.5
SLOT_FRONT = ((45.5, -16.8), (43.6, -10.5))

# Rear bumper --------------------------------------------------------------------------

REAR_FACE_STATIONS = [0, 15, 24, 30, 36, 40, 45]
REAR_FACE_HEIGHTS = [-6, -8, -9.5, -11, -12.5, -14, -15.5, -16.4, -16.95, -17.35, -17.8, -18.5, -20.4]
REAR_FACE = [
    [0, 0, -.03, -.3, -.9, -2.2, -3.95, -4.85, -4.95, -4.3, -3.4, -3.1, -3.1],
    [0, 0, -.05, -.33, -.95, -2.25, -3.95, -4.85, -4.95, -4.3, -3.4, -3.1, -3.1],
    [0, 0, -.06, -.38, -1.05, -2.3, -3.85, -4.65, -4.75, -4.15, -3.35, -3.05, -3.05],
    [0, 0, -.12, -.45, -1.05, -2.05, -3.25, -3.95, -4.1, -3.75, -3.1, -2.65, -2.55],
    [0, 0, -.12, -.4, -.85, -1.45, -2.15, -2.65, -2.85, -2.75, -2.35, -1.9, -1.65],
    [0, 0, -.12, -.35, -.7, -1.1, -1.55, -1.9, -2.1, -2.1, -1.9, -1.55, -1.2],
    [0, 0, -.1, -.3, -.55, -.85, -1.2, -1.5, -1.65, -1.7, -1.55, -1.3, -1.0],
]
REAR_FACE_SOFTNESS = (2.5, .2)
REAR_LOWER_EDGE = [(0, -18.45), (24, -18.5), (30, -18.8), (36, -19.3), (40, -19.75), (45, -20.15)]
REAR_SPACING, REAR_EDGE = (.8, .2), Edge(radius=.12)
REAR_RETURN, REAR_NOTCH_RETURN = 2.4, .2
# Three level grooves across the tuck, up to the exhaust on one side.
RIB_HEIGHTS, RIB_HALF_HEIGHT, RIB_DEPTH = (-14.05, -14.9, -15.7), .3, .26
RIB_ENDS, RIB_FADE = (-25.2, 20.2), .5
SIDELIGHT_Y, SIDELIGHT_Z, SIDELIGHT_HALF_WIDTH, SIDELIGHT_HALF_HEIGHT = 7.55, -8.85, 2.95, .82
EXHAUST_X, NOTCH_HALF_WIDTH, NOTCH_TOP_Z, NOTCH_BACK_Y = 19.8, 2.85, -13.15, 5.0
# Its dark walls draw in to clear the car's inner panels: (how far in, or 0 for the end, share of the notch).
NOTCH_LINER = [(.9, .95), (0, .9)]
PIPE_Z, PIPE_RADIUS, PIPE_WALL, PIPE_LENGTH, PIPE_INSET = -16.55, 1.45, .13, 7, .9
# The floor's rear edge, as (y, z), which the dark sheet under the bumper runs forward to.
FLOOR_EDGE, FLOOR_HALF_WIDTH, UNDERTRAY_Z = (8.9, -19.2), 23.4, -18.2


def mouth_funnel():
    turn = np.linspace(0, math.pi / 2, 90)
    low = np.stack([MOUTH_HALF_WIDTH * np.cos(turn) ** MOUTH_BOW, MOUTH_TIP_Z - (MOUTH_TIP_Z - MOUTH_LOW_Z) * np.sin(turn) ** MOUTH_BOW], axis=1)
    shoulder = np.stack([MOUTH_HALF_WIDTH - MOUTH_SHOULDER * (1 - np.cos(turn)), MOUTH_TIP_Z + (MOUTH_TOP_Z - MOUTH_TIP_Z) * np.sin(turn)], axis=1)
    low = low[low[:, 0] > BAR_HALF_WIDTH + .1]
    bar = [(BAR_HALF_WIDTH, MOUTH_TOP_Z), (BAR_HALF_WIDTH, MOUTH_LOW_Z)]
    crest = rounded_loop([*bar, *low[::-1], *shoulder[1:]], MOUTH_SOFTNESS, .26)
    s, z = crest.T
    end = smoothstep((s - 12.2) / 4)
    floor = smoothstep((-13.4 - z) / 4.4)
    edge = np.stack([s - MOUTH_END_REACH * end + MOUTH_LIP * smoothstep((BAR_HALF_WIDTH + 1 - s) / .8),
                     z + MOUTH_FLOOR_REACH * floor - MOUTH_LIP * smoothstep((z - MOUTH_TOP_Z + .6) / .5)], axis=1)
    depth = MOUTH_LIP + (MOUTH_DEPTH - MOUTH_LIP) * np.maximum(smoothstep((s - 11.5) / 4) * smoothstep((MOUTH_TOP_Z - .02 - z) / 1.5), floor)
    return Funnel(crest, edge, gaussian_smooth(depth, 3, True))


def shelf_offset(skin, edge_points, bevel):
    """The shelf's face: from the crease out to its edge, then upright."""
    crease = eased(*np.array(SHELF_CREASE).T, 1.5)
    edge = eased(*np.array(edge_points).T, 1.2)
    face = eased([-.3, bevel * .4, bevel, 1, 1.3], [-.3 / bevel * .9, .36, 1, 1, .98], .035)

    def offset(s, z):
        away = np.abs(s)
        top = crease(away)
        foot = skin(away, top) - SHELF_TUCK
        return foot + (edge(away) - foot) * face((top - z) / (top - SHELF_BOTTOM_Z))
    return offset, crease


def shelf_part(name, collection, plan, offset, outline, slots, materials):
    surface = moved_out(plan, offset, 1)
    holes = [rounded_loop([(a, low), (b, low), (b, top), (a, top)], .09, .16) for a, b, top, low in slots]
    panel(f'{collection.name}_{name}', collection, surface, outline, holes, materials['paint'], SHELF_RETURN, 0,
          spacing=SHELF_SPACING, edge=SHELF_EDGE)
    behind = moved_out(plan, lambda s, z: offset(s, 0 * z - 19.5) - SLOT_BACK, 1)
    for index, hole in enumerate(holes):
        dark_hole(f'{name}Slot{index + 1}', collection, rolled_rim(surface, hole, SHELF_EDGE), behind, hole, .04, materials)


def shelf(collection, plan, skin, materials):
    blade, crease = shelf_offset(skin, BLADE_EDGE, BLADE_BEVEL)
    stations = np.linspace(-BLADE_REACH, BLADE_REACH, 60)
    middle = rounded_loop([(-BLADE_REACH, SHELF_BOTTOM_Z), (BLADE_REACH, SHELF_BOTTOM_Z), *((s, float(crease(abs(s)))) for s in stations[::-1])], .06, .25)
    slots = [*BLADE_SLOTS, *((-b, -a, top, low) for a, b, top, low in BLADE_SLOTS)]
    shelf_part('Blade', collection, plan, blade, middle, slots, materials)

    winglet, _ = shelf_offset(skin, WINGLET_EDGE, WINGLET_BEVEL)
    ends = arch_ends(moved_out(plan, winglet, 1), FRONT_ARCH, np.linspace(SHELF_BOTTOM_Z, float(crease(41)), 14), (34, 46))
    top = [(s, float(crease(s))) for s in np.linspace(WINGLET_START, ends[-1][0] - .3, 50)]
    half = rounded_loop([(WINGLET_START, SHELF_BOTTOM_Z), *ends, *top[::-1]], .06, .25)
    a, b, high, low = WINGLET_SLOT
    shelf_part('WingletL', collection, plan, winglet, half, [(a, b, high, low)], materials)
    shelf_part('WingletR', collection, plan, winglet, mirrored(half), [(-b, -a, high, low)], materials)


def nose(collection, materials):
    clone_stock('bumper-front', collection, FRONT_TOP_Z)
    plan = bumper_plan('bumper-front', -9.5, 1, 132.5)
    skin = either_side(smooth_table(NOSE_STATIONS, NOSE_HEIGHTS, NOSE_FACE))
    surface = moved_out(plan, skin, 1)
    crease = eased(*np.array(SHELF_CREASE).T, 1.5)
    marker = round_ended((station_at(plan, 1, MARKER_Y), MARKER_Z), MARKER_HALF_WIDTH, MARKER_HALF_HEIGHT)

    ends = arch_ends(surface, FRONT_ARCH, np.linspace(-19.0, FRONT_TOP_Z, 30), (34, 46))
    reach = ends[0][0] - .6
    bottom = [(s, float(crease(abs(s))) + NOSE_EDGE_RISE) for s in np.linspace(-reach, reach, 120)]
    funnels = [mouth_funnel()]
    funnels.append(funnels[0].mirrored())
    skin_panel(collection.name + '_Bumper', collection, surface, skin_outline(ends, bottom), [marker, mirrored(marker)],
               [funnel.crest for funnel in funnels], ColumnSpacing(NOSE_COLUMNS), materials['paint'], NOSE_SPACING, 1.5)
    behind = moved_out(plan, lambda s, z: 0 * z + MOUTH_BACK_OFFSET, 1)
    for name, funnel in zip('LR', funnels):
        rim = funnel.build(f'{collection.name}_Funnel{name}', collection, plan, skin, materials['paint'])
        dark_hole('Mouth' + name, collection, rim[::-1], behind, funnel.edge, .05, materials)
    shelf(collection, plan, skin, materials)


# Side sills ---------------------------------------------------------------------------

def sill_skin(body):
    """The sill's distance from the centreline, as x(y, z)."""
    bottom, crease = eased(*np.array(SILL_BOTTOM).T, 2), eased(*np.array(KICK_CREASE).T, 3)
    slope = eased(*np.array(KICK_SLOPE).T, 3)

    def skin(y, z):
        ledge = LEDGE_REACH * smoothstep((y - LEDGE_FADE[0]) / (LEDGE_FADE[1] - LEDGE_FADE[0]))
        sill = line(DOOR_SILL, y)
        sill_x = body(y, sill) + SEAT
        shelf_x = body(y, sill - LEDGE_DROP) + SEAT
        face = section(z, [(sill, sill_x), (sill - LEDGE_DROP, shelf_x + ledge), (bottom(y), shelf_x + ledge - LEDGE_TUCK)], LEDGE_RADII[:1])
        rise = smoothstep((PANEL_RISE_Y[0] - y) / (PANEL_RISE_Y[0] - PANEL_RISE_Y[1])) * smoothstep((line(BODY_LINE, y) - .2 - z) / PANEL_RISE_DROP)
        side = body(y, z) + SEAT + PANEL_RISE * rise
        return upper_of(side, face, LEDGE_RADII[1]) + slope(y) * ramp(crease(y) - z, KICK_RADIUS)
    return skin, bottom


def ahead_of(edge, y, z):
    """Distance forward of a straight (y, z) line, along the car."""
    (low_y, low_z), (high_y, high_z) = edge
    return y - (low_y + (z - low_z) * (high_y - low_y) / (high_z - low_z))


def recess(name, collection, lifted, facing, skin, body, opening, materials):
    """The rear panel's recess: its step, a painted floor, and the flat black slot it ends in."""
    split = ahead_of(SLOT_FRONT, *opening.T)
    along, high = opening.T
    painted = np.stack([along + np.maximum(-split, 0), high], axis=1)
    slot = np.stack([along - np.maximum(split, 0), high], axis=1)

    def fall(y, z):
        flush = body(y, z) + SEAT
        return flush + (skin(y, z) - flush) * (1 - smoothstep(-ahead_of(RECESS_HINGE, y, z) / RECESS_EASE))
    floor = lifted(fall)
    for part, loop, material in (('Floor', painted, 'paint'), ('Slot', slot, 'backing')):
        sheet, triangles = triangulate(facing(rounded_loop(loop, .02, .22)), [], (.8, .5), .2)
        positions, normals, _, _ = surface_frame(floor, sheet)
        add_mesh(f'{collection.name}_{part}{name}', collection, positions, normals, triangles, materials[material])
    edge = facing(opening)[::-1]
    rim, foot = lifted(skin)(*edge.T), floor(*edge.T) - (np.sign(floor(*edge.T)[:, :1]) * (.02, 0, 0))
    tangent = np.roll(rim, -1, axis=0) - np.roll(rim, 1, axis=0)
    normals = np.cross(rim * (1, 0, 0), tangent)
    normals /= np.linalg.norm(normals, axis=1, keepdims=True)
    count = len(rim)
    faces = [(i, count + i, count + (i + 1) % count, (i + 1) % count) for i in range(count)]
    add_mesh(f'{collection.name}_Step{name}', collection, np.vstack([rim, foot]), np.vstack([normals, normals]), faces, materials['paint'])


def skirts(collection, materials):
    clone_stock('skirts', collection)
    arches = smooth_arches()
    body = body_side(arches)
    skin, bottom = sill_skin(body)
    outline, opening = skirt_outline(arches, bottom, True), rounded_loop(RECESS, .1, .22)
    span = float(arches[0](-18)) + 1.8, float(arches[1](-18)) - 1.8
    for side, name in ((1, 'R'), (-1, 'L')):
        def lifted(shape):
            return lambda along, z: np.stack([side * shape(side * along, z), side * along, z], axis=1)
        facing = (lambda loop: loop) if side > 0 else mirrored
        skin_panel(f'{collection.name}_Skirt{name}', collection, lifted(skin), facing(outline), [], [facing(opening)], EVEN_COLUMNS,
                   materials['paint'], SKIRT_SPACING, RETURN_DEPTH, SKIRT_EDGE)
        recess(name, collection, lifted, facing, skin, body, opening, materials)
        underside(collection, side, bottom, lambda y: skin(y, bottom(y)), span, materials['backing'])


# Rear bumper --------------------------------------------------------------------------

def ribs(s, z):
    """Depth of the level grooves: a square upper edge fading out below it."""
    along = smoothstep((s - RIB_ENDS[0]) / RIB_FADE) * smoothstep((RIB_ENDS[1] - s) / RIB_FADE)
    depth = 0
    for height in RIB_HEIGHTS:
        below = (height + RIB_HALF_HEIGHT - z) / (2 * RIB_HALF_HEIGHT)
        depth = depth + smoothstep(below / .22) * (1 - smoothstep((below - .3) / .7))
    return RIB_DEPTH * along * depth


class RowSpacing:
    """Sheet rows packed closer across a band of heights, so shallow detail there stays smooth."""

    def __init__(self, low, high, factor):
        self.true = np.linspace(-30, 0, 6001)
        density = np.where((self.true > low) & (self.true < high), factor, 1.0)
        self.packed = np.concatenate([[0], np.cumsum(density[1:] * np.diff(self.true))])

    def loop(self, points):
        return np.stack([points[:, 0], np.interp(points[:, 1], self.true, self.packed)], axis=1)

    def surface(self, surface):
        return lambda s, v: surface(s, np.interp(v, self.packed, self.true))


def ring_mesh(name, collection, center, profile, material, inward=False):
    """A pipe round the car's length through (y, radius) points."""
    turn = np.linspace(0, 2 * math.pi, 40, endpoint=False)
    grid = np.array([center + np.column_stack([radius * np.cos(turn), 0 * turn + y, radius * np.sin(turn)]) for y, radius in profile])
    along, around = np.gradient(grid, axis=0), np.roll(grid, -1, axis=1) - np.roll(grid, 1, axis=1)
    normals = np.cross(along, around)
    normals /= np.maximum(np.linalg.norm(normals, axis=2, keepdims=True), 1e-9)
    spokes = grid - center
    turned = np.sum(normals * (spokes * (1, 0, 1))) < 0
    if turned != inward:
        normals = -normals
    count = len(turn)
    faces = [(r * count + i, r * count + (i + 1) % count, (r + 1) * count + (i + 1) % count, (r + 1) * count + i)
             for r in range(len(grid) - 1) for i in range(count)]
    a, b, c = (grid.reshape(-1, 3)[k] for k in faces[0][:3])
    if np.cross(b - a, c - a) @ normals.reshape(-1, 3)[faces[0][0]] < 0:
        faces = [face[::-1] for face in faces]
    add_mesh(name, collection, grid.reshape(-1, 3), normals.reshape(-1, 3), faces, material)


def exhaust(collection, center, materials):
    """A plain round tail pipe with an open, dark bore, pointing rearwards."""
    outer, inner = PIPE_RADIUS, PIPE_RADIUS - PIPE_WALL
    ring_mesh(collection.name + '_Tip', collection, center,
              [(PIPE_LENGTH, outer), (.12, outer), (.03, outer - .02), (0, outer - PIPE_WALL / 2), (.03, inner + .02), (.12, inner), (.5, inner)],
              materials['chrome'])
    ring_mesh(collection.name + '_TipBore', collection, center, [(.5, inner), (2.5, inner), (2.5, .01)], materials['backing'], True)


def undertray(collection, surface, materials):
    """A dark sheet from the lower lip forward to the car's floor."""
    stations = np.linspace(-FLOOR_HALF_WIDTH, FLOOR_HALF_WIDTH, 60)
    edge = surface(stations, 0 * stations + UNDERTRAY_Z)
    start = edge + (0, .5, 0)
    end = np.column_stack([edge[:, 0], 0 * stations + FLOOR_EDGE[0], 0 * stations + FLOOR_EDGE[1]])
    count = len(stations)
    faces = [(i, i + 1, count + i + 1, count + i) for i in range(count - 1)]
    if np.cross(start[1] - start[0], end[0] - start[0])[2] > 0:
        faces = [face[::-1] for face in faces]
    add_mesh(collection.name + '_Under', collection, np.vstack([start, end]), np.tile([0, -.6, -.8], (2 * count, 1)), faces, materials['backing'])


def exhaust_notch(surface, lowest):
    """An arch that looks upright from behind, though the skin it is cut from folds in and out."""
    shoulder = NOTCH_TOP_Z - NOTCH_HALF_WIDTH
    turn = np.linspace(0, math.pi, 25)
    arch = [(EXHAUST_X - NOTCH_HALF_WIDTH * math.cos(a), shoulder + NOTCH_HALF_WIDTH * math.sin(a)) for a in turn]
    foot = lowest(EXHAUST_X)
    legs = np.linspace(foot, shoulder, 14)[:-1]
    outline = [*((EXHAUST_X - NOTCH_HALF_WIDTH, z) for z in legs), *arch, *((EXHAUST_X + NOTCH_HALF_WIDTH, z) for z in legs[::-1])]
    return [across_at(surface, x, [z], (10, 34))[0] for x, z in outline]


def notch_liner(collection, rim, materials):
    """Dark walls running straight forward from the notch, and a dark end to them."""
    centre = np.array([EXHAUST_X, 0, NOTCH_TOP_Z - NOTCH_HALF_WIDTH])
    rows = [rim + (0, .3, 0)]
    for step_y, share in NOTCH_LINER:
        row = centre + (rim - centre) * (share, 0, 1)
        row[:, 1] = rim[:, 1] + step_y if step_y else NOTCH_BACK_Y
        rows.append(row)
    inward = (centre - rows[-1]) * (1, 0, 1)
    inward /= np.linalg.norm(inward, axis=1, keepdims=True)
    count = len(rim)
    walls = [(r * count + i, (r + 1) * count + i, (r + 1) * count + i + 1, r * count + i + 1) for r in range(len(NOTCH_LINER)) for i in range(count - 1)]
    add_mesh(collection.name + '_NotchWall', collection, np.vstack(rows), np.tile(inward, (len(rows), 1)), walls, materials['backing'])
    end = [(count, (i + 1) % count, i) for i in range(count)]
    add_mesh(collection.name + '_NotchEnd', collection, np.vstack([rows[-1], centre * (1, 0, 1) + (0, NOTCH_BACK_Y, 0)]),
             np.tile([0., -1, 0], (count + 1, 1)), end, materials['backing'])


def rear_bumper(collection, materials):
    clone_stock('bumper-rear', collection, REAR_TOP_Z)
    plan = bumper_plan('bumper-rear', -7.5, -1, 13.0)
    face = either_side(smooth_table(REAR_FACE_STATIONS, REAR_FACE_HEIGHTS, REAR_FACE, REAR_FACE_SOFTNESS))
    surface = moved_out(plan, lambda s, z: face(s, z) - ribs(s, z), -1)

    lower = eased(*np.array(REAR_LOWER_EDGE).T, 1.5)
    lowest = lambda s: float(lower(abs(s)))
    notch = exhaust_notch(surface, lowest)
    middle = station_at(plan, 0, EXHAUST_X)
    ends = arch_ends(surface, REAR_ARCH, np.linspace(-20.1, REAR_TOP_Z, 30), (36, 50))
    reach = ends[0][0] - .5
    bottom = [(s, lowest(s)) for s in np.linspace(-reach, notch[0][0] - .4, 90)]
    bottom += [*notch, *((s, lowest(s)) for s in np.linspace(notch[-1][0] + .4, reach, 30))]
    lens = round_ended((station_at(plan, 1, SIDELIGHT_Y), SIDELIGHT_Z), SIDELIGHT_HALF_WIDTH, SIDELIGHT_HALF_HEIGHT)
    rows = RowSpacing(-16.3, -13.4, 2.2)
    outline = skin_outline(ends, bottom)
    around_notch = (outline[:, 0] > notch[0][0] - 1) & (outline[:, 0] < notch[-1][0] + 3.5) & (outline[:, 1] < NOTCH_TOP_Z + 1)
    # The notch's edge is thin, and dark behind; everywhere else the skin returns deep into the car.
    depth = np.where(around_notch, REAR_NOTCH_RETURN, REAR_RETURN)[:, None]
    panel(collection.name + '_Bumper', collection, rows.surface(surface), rows.loop(outline),
          [rows.loop(lens), rows.loop(mirrored(lens))], materials['paint'], depth, .3, spacing=REAR_SPACING, edge=REAR_EDGE)
    lenses('Sidelight', collection, surface, lens, materials['tail'])

    notch_liner(collection, surface(*np.array(notch).T), materials)
    undertray(collection, surface, materials)
    lip = surface(np.array([middle]), np.array([-17.9]))[0]
    exhaust(collection, np.array([lip[0], lip[1] + PIPE_INSET, PIPE_Z]), materials)


KIT = {
    ('LeMansFront', 'bumper-front'): nose,
    ('LeMansSkirts', 'skirts'): skirts,
    ('LeMansRear', 'bumper-rear'): rear_bumper,
}
if __name__ == '__main__':
    build_kit(KIT, 'le-mans', 'Le Mans Inspired', 'scripts/build-le-mans.py')
