"""Seat the stock nose lamps in the authoring scene and pull down a stray point beside them.

blender -b --python-exit-code 1 --python scripts/repair-na-stock-nose.py -- <output folder>

The scene's stock running lamps had been shifted for the BN bumper, so every kit that copies the
stock nose got lamps sunk an inch into their openings. The exported stock.glb kept the right
place, so the lamps go back to where that file has them, with the move baked into their vertices.
One corner of a hidden triangle also stood up beside the hood; it drops to the points around
it. Writes the authoring scene, its manifest and the stock front bumper. Rebuild the kit fronts
afterwards: they copy these parts.
"""
import shutil
import sys
from pathlib import Path

import bpy
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from kit_panels import ROOT, load_exporter  # noqa: E402

STOCK_FRONT = 'body/na/bumper-front/stock.glb'
LAMPS = ('Miata_Lamp_Running_L', 'Miata_Lamp_Running_R')
# A lamp is the same mesh in both places, so after the move it must fill the same box.
LAMP_TOLERANCE_IN = .001
NOSE = 'Miata_Stock_bumper-front.001'
STRAY_POINT, STRAY_REACH_IN = (-15.52, 142.37, -.25), .05


def world_points(obj):
    return np.array([obj.matrix_world @ v.co for v in obj.data.vertices])


def exported_lamps():
    """Points of each lamp in the exported stock bumper, by object name."""
    scene = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(ROOT / 'public' / STOCK_FRONT))
    imported = set(bpy.data.objects) - scene
    points = {name: world_points(obj) for obj in imported for name in LAMPS if obj.name.startswith(name)}
    for obj in imported:
        bpy.data.objects.remove(obj, do_unlink=True)
    bpy.data.orphans_purge(do_recursive=True)
    return points


def seat_lamps():
    for name, target in exported_lamps().items():
        lamp = bpy.data.objects[name]
        points = world_points(lamp)
        move = target.min(axis=0) - points.min(axis=0)
        if np.abs(points.max(axis=0) + move - target.max(axis=0)).max() > LAMP_TOLERANCE_IN:
            raise RuntimeError(f'{name} has a different shape in {STOCK_FRONT}')
        lamp.data.transform(lamp.matrix_world)
        lamp.matrix_world.identity()
        for vert in lamp.data.vertices:
            vert.co.x += move[0]
            vert.co.y += move[1]
            vert.co.z += move[2]
        print(f'{name} moved by', move.round(3))


def lower_stray_point():
    vertices = bpy.data.objects[NOSE].data.vertices
    points = np.array([v.co for v in vertices])
    above = np.linalg.norm(points[:, :2] - STRAY_POINT[:2], axis=1) < STRAY_REACH_IN
    stray = above & (np.abs(points[:, 2] - STRAY_POINT[2]) < STRAY_REACH_IN)
    if stray.sum() != 1:
        print('no stray point')
        return
    vertices[int(np.flatnonzero(stray)[0])].co.z = points[above & ~stray, 2].max()
    print('stray point lowered')


def main():
    output = Path(sys.argv[sys.argv.index('--') + 1]).resolve()
    source = output if (output / 'models/na/na-body-customization.blend').exists() else ROOT
    bpy.ops.wm.open_mainfile(filepath=str(source / 'models/na/na-body-customization.blend'))
    seat_lamps()
    lower_stray_point()
    (output / 'models/na').mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(output / 'models/na/na-body-customization.blend'), compress=True)
    if source != output:
        shutil.copyfile(source / 'models/na-parts-manifest.json', output / 'models/na-parts-manifest.json')
    load_exporter()(bpy.data.collections['Stock • bumper-front'], output / 'public' / STOCK_FRONT)


main()
