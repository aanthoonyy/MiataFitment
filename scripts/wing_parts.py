"""Shared pieces for wings that stand on the NA trunk lid: closed lofts and their seats.

All lengths are inches: X spans the car, +Y is forward, Z is up.
"""
import sys
from pathlib import Path

import numpy as np
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from kit_panels import add_mesh, gaussian_smooth, reference  # noqa: E402

SHELL = 'NA • Fixed shell'
# How far a foot is let into the lid, so no gap shows under its edge.
FOOT_SINK = .12
SECTION_STEPS = 600


def deck_height():
    """The body's height at (x, y), read across a few points so the gap beside the lid doesn't count."""
    body = reference([SHELL])

    def height(x, y):
        hits = [body.ray_cast(Vector((x + step, y, 40)), Vector((0, 0, -1)), 60)[0] for step in (-.4, -.2, 0, .2, .4)]
        return float(np.median([hit.z if hit else -40.0 for hit in hits]))
    return height


def rounded_section(corners, softness, count):
    """A closed ring of `count` points through 2D corners, relaxed by `softness`."""
    closed = np.vstack([corners, corners[:1]])
    lengths = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(closed, axis=0), axis=1))])
    at = np.linspace(0, lengths[-1], SECTION_STEPS, endpoint=False)
    ring = np.column_stack([np.interp(at, lengths, column) for column in closed.T])
    ring = gaussian_smooth(ring, max(softness / (lengths[-1] / SECTION_STEPS), .01), True)
    # Points gather where the ring bends, so small edges stay round and flats stay light.
    ahead, behind = np.roll(ring, -4, axis=0) - ring, ring - np.roll(ring, 4, axis=0)
    turn = np.abs(ahead[:, 0] * behind[:, 1] - ahead[:, 1] * behind[:, 0])
    turn /= np.linalg.norm(ahead, axis=1) * np.linalg.norm(behind, axis=1)
    weight = np.cumsum(1 + SECTION_STEPS * turn / turn.sum())
    picks = np.interp(np.arange(count) / count, np.concatenate([[0], weight / weight[-1]]), np.arange(SECTION_STEPS + 1))
    wrapped = np.vstack([ring, ring[:1]])
    return np.column_stack([np.interp(picks, np.arange(SECTION_STEPS + 1), column) for column in wrapped.T])


def loft(name, collection, rings, material, capped=True):
    """A closed skin through rings (rows, points, 3), facing out, with a flat cap over each end."""
    rows, columns = rings.shape[:2]
    around = np.roll(rings, -1, axis=1) - np.roll(rings, 1, axis=1)
    normals = np.cross(around, np.gradient(rings, axis=0))
    normals /= np.maximum(np.linalg.norm(normals, axis=2, keepdims=True), 1e-9)
    facing_out = np.sum(normals * (rings - rings.mean(axis=1, keepdims=True))) > 0
    faces = [(i * columns + j, i * columns + (j + 1) % columns, (i + 1) * columns + (j + 1) % columns, (i + 1) * columns + j)
             for i in range(rows - 1) for j in range(columns)]
    positions, shading, total = [rings.reshape(-1, 3)], [normals.reshape(-1, 3) * (1 if facing_out else -1)], rows * columns
    for row, inner in ((0, 1), (rows - 1, rows - 2)) if capped else ():
        centre = rings[row].mean(axis=0)
        spokes = rings[row] - centre
        flat = np.sum(np.cross(spokes, np.roll(spokes, -1, axis=0)), axis=0)
        flat *= np.sign(flat @ (centre - rings[inner].mean(axis=0))) / np.linalg.norm(flat)
        positions.append(np.vstack([rings[row], centre]))
        shading.append(np.tile(flat, (columns + 1, 1)))
        fan = [(total + columns, total + j, total + (j + 1) % columns) for j in range(columns)]
        faces += [face[::-1] for face in fan] if row == 0 else fan
        total += columns + 1
    if not facing_out:
        faces = [face[::-1] for face in faces]
    return add_mesh(name, collection, np.vstack(positions), np.vstack(shading), faces, material)


def standing_leg(name, collection, material, sections, heights, softness, count=40):
    """A leg through (four (x, y) corners, share of the way up) sections, from the lid into the blade.

    `heights` holds the lid's height(x, y) and the blade's; the first section must stand on the lid.
    """
    deck, blade = heights
    plans = np.array([rounded_section(np.array(corners), softness, count) for corners, _ in sections])
    seat = np.array([deck(x, y) for x, y in plans[0]]) - FOOT_SINK
    goals = np.array([[blade(x, y) for x, y in plan] for plan in plans])
    rises = np.array([share for _, share in sections])[:, None]
    return loft(name, collection, np.dstack([plans, seat + (goals - seat) * rises]), material)
