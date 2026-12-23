"""Create a Racing Beat Type I inspired front nose on the NA stock mounting surfaces.

blender -b --python-exit-code 1 --python scripts/build-racing-beat-type-1.py -- build/racing-beat-type-1

Racing Beat's nose 57100 for the 1990-97 Miata is a half shell over the stock nose: a mouth with
a round driving lamp in each end, a brake slot in each corner and the stock side markers. It is
measured from three of the maker's photos of one car, with the cameras fitted together to the
stock lamps, the side markers and points seen in all three.
"""
import math
import sys
from pathlib import Path

import bpy
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from kit_panels import FRONT_ARCH, FRONT_TOP_Z, Edge, add_mesh, build_kit, bumper_plan, clone_stock, gaussian_smooth, resample, smoothstep, station_at  # noqa: E402
from nose_panels import (  # noqa: E402
    ColumnSpacing, Funnel, arch_ends, dark_hole, eased, either_side, lenses, mirrored, moved_out, round_ended, skin_outline, skin_panel, smooth_table,
)

SPACING, SKIN_EDGE, RETURN_DEPTH = (.34, .19), Edge(radius=.13, clearance=.12), 1.5
# Columns of points are this many times further apart away from the openings, as (station, factor).
COLUMNS = [(0, 1.9), (9, 1.7), (12, 1), (31, 1), (34, 1.6), (80, 1.8)]

# Inches outside the stock plan curve, by distance round the nose (rows, centre to wheel arch) and
# height (columns). Below the bumper's widest line the whole face leans back in to the lower edge.
STATIONS = [0, 13, 16, 21, 25, 28, 33, 39, 43]
HEIGHTS = [-8, -8.8, -10, -11, -12, -13.5, -15.3, -17.6, -18.8, -19.7, -21]
FACE = [
    [0, 0, .03, -.35, -.9, -1.55, -2.25, -2.85, -3.15, -3.45, -4.0],
    [0, 0, .03, -.35, -.9, -1.55, -2.25, -2.85, -3.15, -3.45, -4.0],
    [0, 0, .03, -.33, -.85, -1.5, -2.3, -3.0, -3.35, -3.6, -4.15],
    [0, 0, .03, -.3, -.75, -1.4, -2.15, -2.85, -3.2, -3.45, -3.95],
    [0, 0, .02, -.25, -.65, -1.25, -1.9, -2.55, -2.85, -3.05, -3.45],
    [0, 0, .02, -.2, -.5, -1.05, -1.6, -2.15, -2.45, -2.65, -2.95],
    [0, 0, 0, -.15, -.4, -.8, -1.2, -1.65, -1.9, -2.05, -2.3],
    [0, 0, 0, -.1, -.3, -.55, -.85, -1.2, -1.35, -1.45, -1.6],
    [0, 0, 0, -.1, -.3, -.55, -.85, -1.2, -1.35, -1.45, -1.6],
]
# Level across the middle, then a step down to the corners, as (station, z).
LOWER_EDGE = [(0, -19.65), (21, -19.7), (23.5, -20.05), (26.5, -20.5), (31, -20.7), (36, -20.65), (38.3, -20.45), (39.5, -20.0), (40.4, -19.35), (45, -19.3)]
LOWER_EDGE_SOFTNESS = .8

# Openings, anticlockwise: the crest in the skin (x, z), the dark hole's edge (x, z) and how far
# behind the skin that edge lies. Half of the mouth, from the middle of its floor to its top.
MOUTH = [
    ((0, -17.85), (0, -16.5), 2.8), ((6, -17.75), (5.6, -16.45), 2.8), ((9.5, -17.5), (8.6, -16.35), 2.8),
    ((11.8, -16.95), (10.6, -16.1), 2.7), ((13.3, -16.3), (11.9, -15.7), 2.6), ((14.2, -15.65), (13.2, -15.3), 2.5),
    ((14.5, -14.95), (13.5, -14.75), 2.4), ((14.3, -14.15), (13.2, -14.1), 2.2), ((13.6, -13.35), (12.6, -13.4), 1.7),
    ((12.5, -12.75), (11.4, -12.9), .8), ((11, -12.5), (10.4, -12.65), .2), ((0, -12.5), (0, -12.65), .14),
]
MOUTH_BACK, MOUTH_SPACING = 3.2, .3
# The brake slot on one side. A dish starts inboard as nothing and falls away to the slot.
SLOT = [
    ((15.9, -17.0), (19.9, -16.0), 1.35), ((17.2, -17.5), (20.0, -16.35), 1.3), ((19.8, -17.75), (20.6, -16.5), 1.15),
    ((22.4, -17.6), (22.4, -16.55), .85), ((23.9, -17.15), (23.9, -16.5), .6), ((24.65, -16.35), (24.35, -16.15), .35),
    ((24.65, -15.7), (24.35, -15.75), .25), ((24.1, -15.25), (23.9, -15.45), .2), ((22.2, -15.2), (22.2, -15.4), .25),
    ((20.4, -15.3), (20.6, -15.5), .5), ((18.7, -15.6), (20.1, -15.65), .95), ((17.2, -16.15), (19.95, -15.8), 1.25),
]
SLOT_BACK, SLOT_SPACING = 2.2, .2
# How far the corners between the listed points are relaxed.
OPENING_SOFTNESS = .4

# The stock side marker, seated in its own opening: centre along the body, height, half sizes.
MARKER_Y, MARKER_Z, MARKER_HALF_WIDTH, MARKER_HALF_HEIGHT = 138.2, -9.94, 3.1, .88

# The driving lamps: the middle of the glass, and how far each turns outwards. Their profiles run
# along the lamp's axis as (forward, radius).
LAMP_CENTRE, LAMP_TURN_DEG, LAMP_SEGMENTS = (10.1, 148.3, -14.95), 4, 160
LAMP_SHELL = [(-2.7, .01), (-2.7, .7), (-2.45, 1.15), (-1.9, 1.62), (-1.2, 1.95), (-.5, 2.12), (-.24, 2.15)]
LAMP_BEZEL = [(-.24, 2.15), (-.22, 2.23), (-.12, 2.25), (0, 2.23), (.05, 2.16), (.02, 2.08), (-.05, 2.05)]
# A dark ring seats the glass in the bezel.
LAMP_SEAL = [(-.05, 2.06), (-.1, 1.97), (-.1, 1.8)]
GLASS_RADIUS, GLASS_DOME, GLASS_ROWS = 1.88, .32, 26
# Upright flutes moulded in the glass.
FLUTE_PITCH, FLUTE_HEIGHT = .29, .024


def stations_on(surface, points):
    """Sheet points for (x, z) points on the skin, on the side where stations are positive."""
    stations = np.linspace(-1, 45, 4601)
    rows = []
    for x, z in points:
        across = np.abs(surface(stations, np.full_like(stations, z))[:, 0])
        rows.append((np.interp(x, across[100:], stations[100:]), z))
    return np.array(rows)


def opening(surface, rows, spacing):
    """A scooped opening through paired points, evenly spaced round its crest."""
    crest, edge, depth = (np.array(column, dtype=float) for column in zip(*rows))
    side = np.sign(crest[:, :1] + 1e-9)
    crest, edge = (stations_on(surface, np.abs(loop) * (1, -1)) * np.hstack([side, side ** 2]) for loop in (crest, edge))
    paired = np.column_stack([crest, edge, depth])
    paired = resample(np.vstack([paired, paired[:1]]), .05)[:-1]
    paired = gaussian_smooth(paired, OPENING_SOFTNESS / .05, True)
    closed = np.vstack([paired, paired[:1]])
    length = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(closed[:, :2], axis=0), axis=1))])
    at = np.linspace(0, length[-1], int(length[-1] / spacing) + 1)[:-1]
    even = np.stack([np.interp(at, length, column) for column in closed.T], axis=1)
    return Funnel(even[:, :2], even[:, 2:4], even[:, 4])


def both_halves(rows):
    """The mouth's rows carried on round the other side of the car."""
    return rows + [((-x, z), (-edge_x, edge_z), depth) for (x, z), (edge_x, edge_z), depth in rows[-2:0:-1]]


def revolved(name, collection, centre, axes, profile, material, height=None):
    """A round skin about a lamp's axis, facing forwards and outwards."""
    forward, across, up = axes
    angle = np.linspace(0, 2 * math.pi, LAMP_SEGMENTS, endpoint=False)[:, None]
    circle = np.cos(angle) * across + np.sin(angle) * up
    rows = [centre + circle * radius + forward * ahead for ahead, radius in profile]
    if height is not None:
        rows = [row + forward * height((row - centre) @ across, radius)[:, None] for row, (_, radius) in zip(rows, profile)]
    grid = np.array(rows)
    along = np.gradient(np.array(profile, dtype=float), axis=0)
    along /= np.linalg.norm(along, axis=1, keepdims=True)
    normals = np.array([circle * ahead - forward * outwards for ahead, outwards in along])
    if height is not None:
        step = 1e-3
        for row, (_, radius) in enumerate(profile):
            sideways = (grid[row] - centre) @ across
            lean = (height(sideways + step, radius) - height(sideways - step, radius)) / (2 * step)
            normals[row] += lean[:, None] * across * np.sign(normals[row] @ -forward)[:, None]
        normals /= np.linalg.norm(normals, axis=2, keepdims=True)
    count = LAMP_SEGMENTS
    faces = [(r * count + i, r * count + (i + 1) % count, (r + 1) * count + (i + 1) % count, (r + 1) * count + i)
             for r in range(len(grid) - 1) for i in range(count)]
    corners = grid.reshape(-1, 3)[list(faces[len(faces) // 2][:3])]
    if np.cross(corners[1] - corners[0], corners[2] - corners[0]) @ normals.reshape(-1, 3)[faces[len(faces) // 2][0]] < 0:
        faces = [face[::-1] for face in faces]
    add_mesh(name, collection, grid.reshape(-1, 3), normals.reshape(-1, 3), faces, material)


def clear_glass():
    glass = bpy.data.materials.get('Miata_Lens_Driving') or bpy.data.materials.new('Miata_Lens_Driving')
    glass.use_nodes = True
    shader = glass.node_tree.nodes['Principled BSDF']
    # The same clear glass as the M2 1001's lamps.
    shader.inputs['Base Color'].default_value = (.93, .95, .97, 1)
    shader.inputs['Metallic'].default_value = .15
    shader.inputs['Roughness'].default_value = .16
    return glass


def driving_lamp(name, collection, side, materials):
    turn = math.radians(LAMP_TURN_DEG)
    forward = np.array([side * math.sin(turn), math.cos(turn), 0])
    axes = forward, np.cross(forward, (0, 0, 1)), np.array([0, 0, 1.0])
    centre = np.array(LAMP_CENTRE) * (side, 1, 1)
    revolved(name + '_Shell', collection, centre, axes, LAMP_SHELL, materials['chrome'])
    revolved(name + '_Bezel', collection, centre, axes, LAMP_BEZEL, materials['chrome'])
    revolved(name + '_Seal', collection, centre, axes, LAMP_SEAL, materials['backing'])
    radii = GLASS_RADIUS * np.linspace(1, .002, GLASS_ROWS)
    dome = [(-.05 + GLASS_DOME * (1 - (radius / GLASS_RADIUS) ** 2), radius) for radius in radii]
    flutes = lambda across, radius: FLUTE_HEIGHT * np.cos(across * 2 * math.pi / FLUTE_PITCH) * smoothstep((GLASS_RADIUS - radius) / .2)
    revolved(name + '_Glass', collection, centre, axes, dome, clear_glass(), flutes)


def nose(collection, materials):
    clone_stock('bumper-front', collection, FRONT_TOP_Z)
    # The marker is rebuilt to sit in this skin.
    for obj in [obj for obj in collection.objects if 'Lamp_Amber' in obj.name]:
        bpy.data.objects.remove(obj)
    plan = bumper_plan('bumper-front', -9.5, 1, 132.5)
    skin = either_side(smooth_table(STATIONS, HEIGHTS, FACE))
    surface = moved_out(plan, skin, 1)

    lower = eased(*np.array(LOWER_EDGE).T, LOWER_EDGE_SOFTNESS)
    ends = arch_ends(surface, FRONT_ARCH, np.linspace(LOWER_EDGE[-1][1] + .1, FRONT_TOP_Z, 30), (34, 46))
    reach = ends[0][0] - .3
    bottom = [(s, float(lower(abs(s)))) for s in np.linspace(-reach, reach, 160)]
    marker = round_ended((station_at(plan, 1, MARKER_Y), MARKER_Z), MARKER_HALF_WIDTH, MARKER_HALF_HEIGHT)
    mouth, slot = opening(surface, both_halves(MOUTH), MOUTH_SPACING), opening(surface, SLOT, SLOT_SPACING)
    funnels = [('Mouth', mouth, MOUTH_BACK), ('SlotL', slot, SLOT_BACK), ('SlotR', slot.mirrored(), SLOT_BACK)]
    skin_panel(collection.name + '_Bumper', collection, surface, skin_outline(ends, bottom), [marker, mirrored(marker)],
               [funnel.crest for _, funnel, _ in funnels], ColumnSpacing(COLUMNS), materials['paint'], SPACING, RETURN_DEPTH, SKIN_EDGE)
    lenses('Marker', collection, surface, marker, materials['amber'])
    for name, funnel, back in funnels:
        rim = funnel.build(f'{collection.name}_{name}Scoop', collection, plan, skin, materials['paint'])
        deepest, level = float(funnel.depth.max()), funnel.edge[:, 1].mean()
        behind = moved_out(plan, lambda s, z: skin(s, 0 * z + level) - deepest - back, 1)
        dark_hole(name, collection, rim[::-1], behind, funnel.edge, .05, materials)
    for side, name in ((1, 'R'), (-1, 'L')):
        driving_lamp(f'{collection.name}_Lamp{name}', collection, side, materials)


build_kit({('RacingBeatType1Front', 'bumper-front'): nose}, 'racing-beat-type-1', 'Racing Beat Type I Inspired', 'scripts/build-racing-beat-type-1.py')
