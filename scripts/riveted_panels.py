"""Shared pieces for riveted add-on panels: skins swept through sections, crisp section corners and bolts.

A section is a row of points across the panel, in the same number and order at every station along it.
Lengths are inches: X spans the car, +Y is forward, Z is up.
"""
import math
import sys
from pathlib import Path

import bpy
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from kit_panels import add_mesh  # noqa: E402

# Button heads over washers, as (radius, height), low enough in points to use by the dozen.
WASHER, HEAD = (.3, .045), (.2, .15)
BOLT_SIDES, HEAD_CROWN = 14, .72
# How far a washer's rim runs down into the panel.
WASHER_SINK = .08


def steel():
    material = bpy.data.materials.get('Miata_Trim_Bolt') or bpy.data.materials.new('Miata_Trim_Bolt')
    material.use_nodes = True
    shader = material.node_tree.nodes['Principled BSDF']
    shader.inputs['Base Color'].default_value = (.35, .35, .36, 1)
    shader.inputs['Metallic'].default_value = 1
    shader.inputs['Roughness'].default_value = .35
    return material


def rounded_corners(corners, radii, steps):
    """A 2D line through `corners` with each inner corner rounded; the count of points depends only on `steps`."""
    corners = np.array(corners, dtype=float)
    line = [corners[:1]]
    for before, corner, after, radius, count in zip(corners, corners[1:], corners[2:], radii, steps):
        back, ahead = before - corner, after - corner
        reach = min(np.linalg.norm(back), np.linalg.norm(ahead)) * .49
        back, ahead = back / np.linalg.norm(back), ahead / np.linalg.norm(ahead)
        half = math.acos(np.clip(back @ ahead, -1, 1)) / 2
        cut = min(radius / math.tan(half), reach)
        start, end = corner + back * cut, corner + ahead * cut
        middle = corner + (back + ahead) / np.linalg.norm(back + ahead) * cut / math.cos(half)
        spokes = start - middle, end - middle
        opening = math.pi - 2 * half
        turn = np.linspace(0, opening, count)[:, None]
        line.append(middle + (np.sin(opening - turn) * spokes[0] + np.sin(turn) * spokes[1]) / math.sin(opening))
    return np.vstack([*line, corners[-1:]])


def swept_normals(grid):
    """Normals of a (stations, points, 3) grid, taken across each point's neighbours."""
    along, across = np.gradient(grid, axis=0), np.gradient(grid, axis=1)
    normals = np.cross(along, across)
    return normals / np.maximum(np.linalg.norm(normals, axis=2, keepdims=True), 1e-9)


def swept_skin(name, collection, grid, outward, material):
    """A skin through a (stations, points, 3) grid; `outward` is a direction its middle point faces."""
    rows, columns = grid.shape[:2]
    normals = swept_normals(grid)
    faces = [(i * columns + j, (i + 1) * columns + j, (i + 1) * columns + j + 1, i * columns + j + 1)
             for i in range(rows - 1) for j in range(columns - 1)]
    if normals[rows // 2, columns // 2] @ np.array(outward) < 0:
        normals, faces = -normals, [face[::-1] for face in faces]
    return add_mesh(name, collection, grid.reshape(-1, 3), normals.reshape(-1, 3), faces, material)


def bolts(name, collection, seats, material):
    """A button head and washer at each (point, normal) seat."""
    turn = np.linspace(0, 2 * math.pi, BOLT_SIDES, endpoint=False)
    flat = 1 / math.sqrt(2)
    # (radius, height, lean of the normal outwards, and upwards), from the panel to the crown.
    rings = [(WASHER[0], -WASHER_SINK, 1, 0), (WASHER[0], WASHER[1], 1, 0), (WASHER[0], WASHER[1], 0, 1), (HEAD[0], WASHER[1], 0, 1),
             (HEAD[0], WASHER[1], 1, 0), (HEAD[0], HEAD[1] * .6, 1, 0), (HEAD[0] * HEAD_CROWN, HEAD[1], flat, flat), (0, HEAD[1] + .02, 0, 1)]
    positions, normals, faces = [], [], []
    for centre, normal in seats:
        across = np.cross(normal, (0, 0, 1))
        across /= np.linalg.norm(across)
        spokes = np.cos(turn)[:, None] * across + np.sin(turn)[:, None] * np.cross(normal, across)
        start = len(positions) * BOLT_SIDES
        for radius, height, sideways, up in rings:
            positions.append(centre + normal * height + spokes * radius)
            normals.append(spokes * sideways + np.array(normal) * up)
        for ring in range(len(rings) - 1):
            first = start + ring * BOLT_SIDES
            faces += [(first + i, first + (i + 1) % BOLT_SIDES, first + BOLT_SIDES + (i + 1) % BOLT_SIDES, first + BOLT_SIDES + i)
                      for i in range(BOLT_SIDES)]
    return add_mesh(name, collection, np.vstack(positions), np.vstack(normals), faces, material)
