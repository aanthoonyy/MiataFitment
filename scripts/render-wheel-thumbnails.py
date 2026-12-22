"""Render the picture each wheel design shows in the design picker.

blender -b --python scripts/render-wheel-thumbnails.py [-- Daisy ...]

Writes public/wheel-thumbs/<name>.webp from public/<name>.glb for every wheel in models/wheels, or just
the ones named,
looking at the face from slightly off-axis so the dish reads. The outboard side
is found the same way the app's fitter finds it: the hub leans towards it.
"""
import statistics
import subprocess
import sys
from pathlib import Path

import bpy
from mathutils import Vector

SIZE_PX = 192
HUB_RADIUS_FRACTION = 0.15
# Mostly face-on, tilted just enough to show the lip's depth.
VIEW_TILT = 0.3
CAMERA_DISTANCE_RADII = 4.2


def render(source, destination):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(source))
    meshes = [obj for obj in bpy.context.scene.objects if obj.type == 'MESH']
    points = [obj.matrix_world @ v.co for obj in meshes for v in obj.data.vertices]
    low = Vector(min(p[i] for p in points) for i in range(3))
    high = Vector(max(p[i] for p in points) for i in range(3))
    size, centre = high - low, (low + high) / 2
    axis = min(range(3), key=lambda i: size[i])
    radius = max(size[i] for i in range(3) if i != axis) / 2

    def radial(p):
        offset = p - centre
        offset[axis] = 0
        return offset.length

    hub = [p[axis] for p in points if radial(p) < HUB_RADIUS_FRACTION * radius]
    sign = 1 if statistics.median(hub) >= centre[axis] else -1

    scene = bpy.context.scene
    scene.render.engine = 'BLENDER_WORKBENCH'
    scene.display.shading.light = 'MATCAP'
    scene.display.shading.studio_light = 'fullmetal.exr'
    scene.display.shading.show_cavity = True
    scene.render.film_transparent = True
    scene.render.resolution_x = scene.render.resolution_y = SIZE_PX
    scene.render.filepath = str(destination)

    camera = bpy.data.objects.new('camera', bpy.data.cameras.new('camera'))
    scene.collection.objects.link(camera)
    scene.camera = camera
    direction = Vector((0, 0, 0))
    direction[axis] = sign
    direction[(axis + 2) % 3] = VIEW_TILT
    camera.location = centre + direction.normalized() * radius * CAMERA_DISTANCE_RADII
    camera.rotation_euler = (centre - camera.location).to_track_quat('-Z', 'Y').to_euler()
    bpy.ops.render.render(write_still=True)


def main():
    root = Path(__file__).resolve().parents[1]
    output = root / 'public/wheel-thumbs'
    output.mkdir(exist_ok=True)
    named = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    for source in sorted((root / 'models/wheels').glob('*.glb')):
        if named and source.stem not in named:
            continue
        png = output / f'{source.stem}.png'
        # The app's own copy, which has had its rims rounded and faces cleaned.
        render(root / 'public' / source.name, png)
        # A few KB as WebP against ~45 KB as PNG; the picker loads all of them.
        subprocess.run(['magick', png, '-quality', '80', png.with_suffix('.webp')], check=True)
        png.unlink()


main()
