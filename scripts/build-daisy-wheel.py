"""Create the 1990-93 Miata's stock 14x5.5 "daisy" wheel.

blender -b --python scripts/build-daisy-wheel.py

Writes models/wheels/Daisy.glb and public/Daisy.glb. Proportions are read from photos
of an original wheel. Lengths are inches at the real size: the axle runs along Y with
the face towards -Y, and heights are measured outboard from the wheel's centreline.
"""
import math
import sys
from pathlib import Path

import bpy
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from kit_panels import ROOT, Edge, panel, rounded_loop, smoothstep  # noqa: E402

PETALS = 7
PETAL_ANGLE = 2 * math.pi / PETALS
SEGMENTS = 72

HUB_RADIUS = 2.8
FACE_RADIUS = 6.34
WINDOW_INNER, WINDOW_OUTER = 3.85, 5.68
WINDOW_DEPTH = 1.1
# Petals start under the cap and stand on a base just below the face around them.
PETAL_INNER, PETAL_OUTER, PETAL_BASE = 2.75, 6.42, 1.2
PETAL_ROUNDNESS = 2.4
FLUTE_INNER, FLUTE_OUTER, FLUTE_HALF_WIDTH = 3.1, 6.02, .17
FLUTE_PROUD = .035

# (radius, height) from the face's edge out over the front flange.
LIP_PROFILE = [
    (6.26, 1.36), (6.40, 1.44), (6.49, 1.6), (6.55, 1.9), (6.63, 2.35), (6.72, 2.68), (6.84, 2.84), (7.0, 2.88),
    (7.14, 2.91), (7.24, 3.0), (7.33, 3.14), (7.44, 3.23), (7.55, 3.24), (7.64, 3.17), (7.68, 3.05), (7.68, 2.85),
]
BARREL_PROFILE = [
    (6.42, 1.5), (6.44, 1.0), (6.46, .2), (6.5, -1.0), (6.6, -2.2), (6.72, -2.65), (6.9, -2.85), (7.14, -2.91),
    (7.33, -3.14), (7.44, -3.23), (7.55, -3.24), (7.64, -3.17), (7.68, -3.05), (7.68, -2.85),
]
CAP_PROFILE = [(.01, 2.98), (.6, 2.97), (1.2, 2.94), (1.8, 2.88), (2.3, 2.8), (2.55, 2.73), (2.67, 2.66), (2.72, 2.56), (2.72, 2.2)]

# The app reads a wheel's mounting pad off the deepest point near the axle and places it
# by offset. Hidden behind the cap, this marks the original's +45 mm pad.
HUB_CORE_HEIGHT = 45 / 25.4
HUB_CORE_RADII = np.linspace(.05, 1.1, 8)


def petal_half_width(along):
    return np.interp(along, [2.8, 3.3, 3.9, 4.6, 5.2, 5.7, 6.1, 6.4], [.72, .78, .92, 1.08, 1.13, 1.08, .92, .8])


def petal_crest(along):
    """Height of a petal's ridge: level off the hub, then rounding down into the rim."""
    level = 2.56 + .16 * smoothstep((along - 2.8) / 1.6)
    end = np.clip((along - 4.9) / (PETAL_OUTER - 4.9), 0, 1)
    return PETAL_BASE + (level - PETAL_BASE) * (1 - end ** 2.6) ** .6


def face_surface(x, z):
    height = 1.42 + 1.12 * (1 - smoothstep((np.hypot(x, z) - 2.7) / 1.5))
    return np.stack([x, -height, z], axis=1)


def turned_to(petal, along, across):
    """Sheet coordinates of a point given in one petal's own frame."""
    angle = petal * PETAL_ANGLE
    return along * math.sin(angle) + across * math.cos(angle), along * math.cos(angle) - across * math.sin(angle)


def window_outline(index):
    sides = np.linspace(WINDOW_INNER, WINDOW_OUTER - .25, 14)
    margin = petal_half_width(sides) + .05
    first = [turned_to(index, a, w) for a, w in zip(sides, margin)]
    second = [turned_to(index + 1, a, -w) for a, w in zip(sides, margin)]
    start, end = (math.atan2(*point) for point in (first[-1], second[-1]))
    end += 2 * math.pi if end < start else 0
    rim = [(WINDOW_OUTER * math.sin(a), WINDOW_OUTER * math.cos(a)) for a in np.linspace(start, end, 14)]
    return rounded_loop([*first, *rim, *second[::-1]], .14, .2)


def circle(radius, count):
    return np.array([(radius * math.cos(a), radius * math.sin(a)) for a in np.linspace(0, 2 * math.pi, count, endpoint=False)])


def flute_outline(index):
    corners = [(FLUTE_INNER, -FLUTE_HALF_WIDTH), (FLUTE_OUTER, -FLUTE_HALF_WIDTH), (FLUTE_OUTER, FLUTE_HALF_WIDTH), (FLUTE_INNER, FLUTE_HALF_WIDTH)]
    return rounded_loop([turned_to(index, a, w) for a, w in corners], .03, .14)


def flute_surface(index):
    def surface(x, z):
        # Flat across, so it reads as the machined strip rather than the petal's curve.
        angle = index * PETAL_ANGLE
        along = x * math.sin(angle) + z * math.cos(angle)
        return np.stack([x, -(petal_crest(along) + FLUTE_PROUD), z], axis=1)
    return surface


def petal(index, collection, material):
    """A rounded ridge, lofted from sections that are spaced evenly round their curve."""
    # Stations bunch up towards the outer end, where the ridge turns down steeply.
    stations = PETAL_INNER + (PETAL_OUTER - PETAL_INNER) * np.sin(np.linspace(0, math.pi / 2, 24))
    around = np.linspace(math.pi, 0, 25)
    power = 2 / PETAL_ROUNDNESS
    points = []
    for along in stations:
        across = petal_half_width(along) * np.sign(np.cos(around)) * np.abs(np.cos(around)) ** power
        height = PETAL_BASE + (petal_crest(along) - PETAL_BASE) * np.abs(np.sin(around)) ** power
        for a, h in zip(across, height):
            x, z = turned_to(index, along, a)
            points.append((x, -h, z))
    return add_grid(f'Petal{index}', collection, points, len(stations), len(around), False, material)


def add_grid(name, collection, points, rows, columns, closed, material):
    faces = [
        (i * columns + j, i * columns + (j + 1) % columns, (i + 1) * columns + (j + 1) % columns, (i + 1) * columns + j)
        for i in range(rows - 1) for j in range(columns if closed else columns - 1)
    ]
    data = bpy.data.meshes.new(name)
    data.from_pydata(points, [], faces)
    data.materials.append(material)
    data.polygons.foreach_set('use_smooth', [True] * len(faces))
    data.update()
    obj = bpy.data.objects.new(name, data)
    collection.objects.link(obj)
    return obj


def turned(name, collection, profile, material):
    angles = np.linspace(0, 2 * math.pi, SEGMENTS, endpoint=False)
    points = [(r * math.cos(a), -h, r * math.sin(a)) for r, h in profile for a in angles]
    return add_grid(name, collection, points, len(profile), SEGMENTS, True, material)


def join_as(name, objects):
    bpy.ops.object.select_all(action='DESELECT')
    for obj in objects:
        obj.select_set(True)
    bpy.context.view_layer.objects.active = objects[0]
    bpy.ops.object.join()
    objects[0].name = objects[0].data.name = name


def build_wheel(collection):
    materials = {name: bpy.data.materials.new(f'Wheel_{name}') for name in ('Face', 'Lip', 'Barrel')}
    casting_edge = Edge(radius=.07, level=(0, 1, 0), clearance=.09)
    holes = [window_outline(i) for i in range(PETALS)] + [circle(HUB_RADIUS, 64)]
    face = [panel('Casting', collection, face_surface, circle(FACE_RADIUS, 128), holes, materials['Face'],
                  .3, WINDOW_DEPTH, (.24, .24), casting_edge)]
    face += [petal(i, collection, materials['Face']) for i in range(PETALS)]
    flute_edge = Edge(radius=.03, level=(0, 1, 0), clearance=.05)
    face += [panel(f'Flute{i}', collection, flute_surface(i), flute_outline(i), [], materials['Face'],
                   .12, 0, (.2, .2), flute_edge) for i in range(PETALS)]
    face.append(turned('Cap', collection, CAP_PROFILE, materials['Face']))
    face.append(turned('HubCore', collection, [(r, HUB_CORE_HEIGHT) for r in HUB_CORE_RADII], materials['Face']))
    join_as('Face', face)
    turned('Lip', collection, LIP_PROFILE, materials['Lip'])
    turned('Barrel', collection, BARREL_PROFILE, materials['Barrel'])


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    build_wheel(bpy.context.scene.collection)
    bpy.ops.object.select_all(action='SELECT')
    for folder in ('models/wheels', 'public'):
        bpy.ops.export_scene.gltf(filepath=str(ROOT / folder / 'Daisy.glb'), export_format='GLB', use_selection=True, export_apply=True, export_yup=True)


main()
