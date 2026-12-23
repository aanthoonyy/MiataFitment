"""Create the GT wing of Tuckin99's NB1: a slim blade between flared end plates, on two trussed stands.

blender -b --python-exit-code 1 --python scripts/build-tuckin99-nb.py -- public

Measured from one rear three-quarter photo, with the camera fitted to the car's tail lights, arches
and door. Its two sides gave each point twice, and the stands' feet landed on the model's trunk lid.
Lengths are inches: X spans the car, +Y is forward, Z is up.
"""
import sys
from pathlib import Path

import numpy as np
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from kit_panels import add_mesh, reference, resample, rounded_loop, triangulate  # noqa: E402
from nb_panels import NB_SHELL, build_nb_kit  # noqa: E402
from wing_parts import loft, rounded_section  # noqa: E402

VALUE = 'tuckin99'
# The blade's section as (y, z): leading edge, belly, thin trailing edge, then the hollow top.
SECTION = np.array([(7.45, 12.75), (7.2, 12.3), (5.6, 12.45), (3.0, 13.15), (.2, 14.2), (-2.15, 15.5), (-2.1, 15.62),
                    (.3, 14.75), (3.0, 13.95), (5.4, 13.4), (7.0, 13.2)])
SECTION_SOFTNESS, SECTION_POINTS = .12, 72
HALF_SPAN, SPAN_ROWS = 25.6, 9

# The end plates as (y, z): tall at the back, waisted, narrow at the front.
END_PLATE = [(-2.8, 11.5), (-.9, 11.2), (.6, 11.75), (3.2, 12.25), (7.3, 12.2), (7.95, 12.7), (7.9, 14.5), (7.3, 15.0), (3.4, 16.5), (1.6, 17.45), (-2.2, 17.85), (-2.8, 17.4)]
END_PLATE_SOFTNESS, END_PLATE_THICKNESS = .22, .24

# The stands: rear and front edges from the lid up into the blade, and the openings of their truss.
STAND_X, STAND_THICKNESS = 8.35, .28
STAND_FOOT, STAND_TOP = (2.0, 10.1), [(7.3, 12.65), (3.5, 13.35), (.05, 14.5)]
STAND_OPENINGS = [[(3.05, 8.4), (5.35, 12.15), (1.65, 13.25)], [(3.7, 7.45), (8.45, 7.8), (6.35, 11.75)]]
STAND_SOFTNESS, OUTLINE_STEP = .1, .3
FLANGE_HALF_WIDTH, FLANGE_THICKNESS, FLANGE_ROWS = .62, .16, 24
# How far a foot is let into the lid, so no gap shows under its edge.
FOOT_SINK = .1


def lid_height():
    """The trunk lid's height at (x, y)."""
    lid = reference([NB_SHELL])
    return lambda x, y: lid.ray_cast(Vector((x, y, 40)), Vector((0, 0, -1)), 60)[0].z


def blade(collection, material):
    ring = rounded_section(SECTION, SECTION_SOFTNESS, SECTION_POINTS)
    rings = np.array([np.column_stack([np.full(len(ring), x), ring]) for x in np.linspace(-HALF_SPAN, HALF_SPAN, SPAN_ROWS)])
    loft(collection.name + '_Blade', collection, rings, material)


def flat_plate(name, collection, x, thickness, outline, holes, material):
    """An upright plate across x, cut from an outline of (y, z) points, with square edges."""
    sheet, triangles = triangulate(outline, holes, (1.2, 1.2))
    positions, normals, faces, total = [], [], [], 0
    for side in (-1, 1):
        positions.append(np.column_stack([np.full(len(sheet), x + side * thickness / 2), sheet]))
        normals.append(np.tile((side, 0, 0), (len(sheet), 1)))
        faces += (triangles[:, ::side] + total).tolist()
        total += len(sheet)
    for loop, inwards in ((outline, 1), *((hole, -1) for hole in holes)):
        count, following = len(loop), np.roll(np.arange(len(loop)), -1)
        tangent = np.roll(loop, -1, axis=0) - np.roll(loop, 1, axis=0)
        outward = np.column_stack([np.zeros(count), tangent[:, 1], -tangent[:, 0]]) * inwards
        outward /= np.linalg.norm(outward, axis=1, keepdims=True)
        for side in (-1, 1):
            positions.append(np.column_stack([np.full(count, x + side * thickness / 2), loop]))
            normals.append(outward)
        rim = [(i, j, count + j, count + i) for i, j in enumerate(following)]
        faces += [tuple(total + i for i in face[::inwards]) for face in rim]
        total += 2 * count
    add_mesh(name, collection, np.vstack(positions), np.vstack(normals), faces, material)


def stand(name, collection, side, lid, material):
    x = side * STAND_X
    feet = [(y, lid(x, y) - FOOT_SINK) for y in np.linspace(*STAND_FOOT, 12)]
    corners = np.array(feet + STAND_TOP + feet[:1])
    outline = resample(corners, OUTLINE_STEP)[:-1]
    holes = [rounded_loop(opening, STAND_SOFTNESS, OUTLINE_STEP) for opening in STAND_OPENINGS]
    flat_plate(name, collection, x, STAND_THICKNESS, outline, holes, material)

    ys = np.linspace(STAND_FOOT[0] - .1, STAND_FOOT[1] + .1, FLANGE_ROWS)
    rings = []
    for y in ys:
        across = np.array([-1, 1, 1, -1]) * FLANGE_HALF_WIDTH + x
        seat = np.array([lid(at, y) for at in across])
        rings.append(np.column_stack([across, np.full(4, y), seat + (-FOOT_SINK, -FOOT_SINK, FLANGE_THICKNESS, FLANGE_THICKNESS)]))
    square_bar(name + '_Flange', collection, np.array(rings), material)


def square_bar(name, collection, rings, material):
    """A closed bar through four-cornered rings, each side flat."""
    middle = rings.mean(axis=(0, 1))
    strips = [np.stack([rings[:, i], rings[:, (i + 1) % 4]], axis=1) for i in range(4)]
    strips += [rings[end][[[0, 1], [3, 2]]] for end in (0, -1)]
    positions, normals, faces, total = [], [], [], 0
    for strip in strips:
        rows = len(strip)
        normal = np.cross(strip[-1, 0] - strip[0, 0], strip[0, 1] - strip[0, 0])
        turned = normal @ (strip.mean(axis=(0, 1)) - middle) < 0
        positions.append(strip.reshape(-1, 3))
        normals.append(np.tile(normal / np.linalg.norm(normal) * (-1 if turned else 1), (2 * rows, 1)))
        quads = [(total + 2 * i, total + 2 * i + 2, total + 2 * i + 3, total + 2 * i + 1) for i in range(rows - 1)]
        faces += [quad[::-1] for quad in quads] if turned else quads
        total += 2 * rows
    add_mesh(name, collection, np.vstack(positions), np.vstack(normals), faces, material)


def wing(collection, materials):
    lid = lid_height()
    blade(collection, materials['paint'])
    outline = rounded_loop(END_PLATE, END_PLATE_SOFTNESS, OUTLINE_STEP)
    for side, letter in ((1, 'R'), (-1, 'L')):
        flat_plate(f'{collection.name}_EndPlate{letter}', collection, side * HALF_SPAN, END_PLATE_THICKNESS, outline, [], materials['paint'])
        stand(f'{collection.name}_Stand{letter}', collection, side, lid, materials['chrome'])


build_nb_kit({('Tuckin99NBWing', 'wing'): wing}, VALUE)
