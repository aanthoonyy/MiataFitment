"""Render the picture each bumper, skirt, spoiler and mirror shows in the part picker.

blender -b --python-exit-code 1 --python scripts/render-body-thumbnails.py [-- na/wing nb/skirts/autoexe ...]

Writes public/body-thumbs/<car>/<slot>/<name>.webp from public/body/<car>/<slot>/<name>.glb, for every
part or just the folders and parts named. A slot whose stock car has no part, such as the spoiler, gets
a picture of the bare car as `bare.webp`.

Every part is rendered in place on its car, so the car hides what isn't seen from outside. Bumpers and
mirrors are easy to tell apart on their own, so there the car itself is left out of the picture. Skirts
and spoilers say little without a car, so there it stays, pale.
"""
import subprocess
import sys
from pathlib import Path
from typing import NamedTuple

import bmesh
import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[1]
BODY = ROOT / 'public/body'
OUTPUT = ROOT / 'public/body-thumbs'
WIDTH_PX, HEIGHT_PX = 336, 224
SAMPLES = 48
# The camera looks through a long lens from this many inches away, so nothing is distorted.
CAMERA_DISTANCE_IN = 400

PAINT = 'Miata_Paint'
PART_COLOR = (.52, .02, .025, 1)
CAR_COLOR = (.42, .46, .5, 1)
CAR_GLASS_COLOR = (.2, .23, .27, 1)
LENS = 'Miata_Lens_Running'
LENS_COLOR = (.7, .74, .78, 1)
# The pale car is moved this much closer, to cover the parts' hidden edges lying in the same plane.
CAR_NUDGE_IN = .15


class View(NamedTuple):
    """How one slot is looked at. Inches: x across the car, y towards the nose, z up."""
    towards_camera: tuple
    width_in: float
    car_shown: bool
    # What the picture centres on; without it, the middle of the stock part as the camera sees it.
    centre: tuple | None = None
    one_side: bool = False


VIEWS = {
    'bumper-front': View((-.5, 1, .2), 67, False),
    'bumper-rear': View((-.5, -1, .25), 67, False),
    'skirts': View((-1, .42, .2), 84, True, centre=(-33, 74, -5)),
    'wing': View((-.75, -1, .55), 84, True, centre=(0, 8, 14)),
    'mirrors': View((-.75, 1, .2), 15, False, one_side=True),
}
SHELLS = {'na': 'na', 'nb': 'nb', 'nb2': 'nb', 'nd': 'nd'}


def import_glb(path):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(path))
    return [found for found in bpy.data.objects if found not in before]


def middle_seen_from(objects, towards):
    """The middle of these objects as a camera in that direction sees them."""
    turn = towards.to_track_quat('Z', 'Y').to_matrix()
    points = [turn.transposed() @ (found.matrix_world @ vertex.co)
              for found in objects if found.type == 'MESH' for vertex in found.data.vertices]
    return turn @ Vector((min(point[axis] for point in points) + max(point[axis] for point in points)) / 2 for axis in range(3))


def keep_near_side(objects):
    """Drop the other side's copy, which would show up behind the near one."""
    for found in objects:
        if found.type == 'MESH':
            mesh = bmesh.new()
            mesh.from_mesh(found.data)
            far = [vertex for vertex in mesh.verts if (found.matrix_world @ vertex.co).x > 0]
            bmesh.ops.delete(mesh, geom=far, context='VERTS')
            mesh.to_mesh(found.data)
            mesh.free()


def plain_material(name, color, roughness=.45):
    material = bpy.data.materials.new(name)
    material.use_nodes = True
    shader = material.node_tree.nodes['Principled BSDF']
    shader.inputs['Base Color'].default_value = color
    shader.inputs['Roughness'].default_value = roughness
    return material


def light_from(name, direction, strength, size_in, scene):
    lamp = bpy.data.lights.new(name, 'AREA')
    lamp.energy, lamp.size = strength, size_in
    found = bpy.data.objects.new(name, lamp)
    found.rotation_euler = Vector(direction).to_track_quat('Z', 'Y').to_euler()
    scene.collection.objects.link(found)
    return found


class Studio:
    """One car, one slot's camera and the lights; parts are put on it one after another."""

    def __init__(self, car, slot):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        self.view = VIEWS[slot]
        self.scene = bpy.context.scene
        self._load_car(car, slot)
        self.materials = {PAINT: plain_material('part', PART_COLOR, .3), LENS: plain_material('lens', LENS_COLOR, .2)}
        self.towards = Vector(self.view.towards_camera).normalized()
        self.centre = Vector(self.view.centre) if self.view.centre else self._stock_middle(car, slot)
        self._place_camera()
        self._light()
        self._configure()

    def _stock_middle(self, car, slot):
        objects = import_glb(stock_path(car, slot))
        if self.view.one_side:
            keep_near_side(objects)
        middle = middle_seen_from(objects, self.towards)
        for found in objects:
            bpy.data.objects.remove(found)
        return middle

    def _load_car(self, car, slot):
        shell = SHELLS[car]
        objects = import_glb(ROOT / f'public/{shell}_render.glb')
        others = {folder.name for folder in (BODY / shell).iterdir() if (folder / 'stock.glb').exists()} - {slot}
        for other in sorted(others):
            objects += import_glb(stock_path(car, other))
        body, glass = plain_material('car', CAR_COLOR), plain_material('car glass', CAR_GLASS_COLOR, .2)
        for found in objects:
            found.is_holdout = not self.view.car_shown
            if self.view.car_shown:
                found.location += Vector(self.view.towards_camera).normalized() * CAR_NUDGE_IN
            for slot_on_mesh in found.material_slots:
                slot_on_mesh.material = body if slot_on_mesh.material.name.startswith(PAINT) else glass

    def _place_camera(self):
        lens = bpy.data.cameras.new('camera')
        lens.angle, lens.clip_end = self.view.width_in / CAMERA_DISTANCE_IN, 10 * CAMERA_DISTANCE_IN
        camera = bpy.data.objects.new('camera', lens)
        camera.location = self.centre + self.towards * CAMERA_DISTANCE_IN
        camera.rotation_euler = self.towards.to_track_quat('Z', 'Y').to_euler()
        self.scene.collection.objects.link(camera)
        self.scene.camera = camera

    def _light(self):
        """A large light above and beside the camera, and an even sky."""
        reach = self.view.width_in * 1.5
        beside = self.towards.cross(Vector((0, 0, 1)))
        for name, direction, share in (('key', self.towards + Vector((0, 0, 1.1)) - beside * .7, 1),
                                       ('fill', self.towards + beside, .35)):
            lamp = light_from(name, direction.normalized(), share * 9 * reach ** 2, reach * .7, self.scene)
            lamp.location = self.centre + direction.normalized() * reach
        world = bpy.data.worlds.new('sky')
        world.use_nodes = True
        world.node_tree.nodes['Background'].inputs['Color'].default_value = (.8, .87, 1, 1)
        world.node_tree.nodes['Background'].inputs['Strength'].default_value = .55
        self.scene.world = world

    def _configure(self):
        render = self.scene.render
        render.engine = 'CYCLES'
        self.scene.cycles.samples = SAMPLES
        self.scene.cycles.use_denoising = True
        self.scene.cycles.max_bounces = 3
        self.scene.view_settings.view_transform = 'Standard'
        render.film_transparent = True
        render.use_persistent_data = True
        render.resolution_x, render.resolution_y = WIDTH_PX, HEIGHT_PX

    def shoot(self, part, destination):
        objects = import_glb(part) if part else []
        if self.view.one_side:
            keep_near_side(objects)
        for found in objects:
            for slot in found.material_slots:
                for name, material in self.materials.items():
                    if slot.material.name.startswith(name):
                        slot.material = material
        destination.parent.mkdir(parents=True, exist_ok=True)
        png = destination.with_suffix('.png')
        self.scene.render.filepath = str(png)
        bpy.ops.render.render(write_still=True)
        # The picker loads a whole slot at once, so a few KB each matters.
        subprocess.run(['magick', png, '-quality', '82', destination], check=True)
        png.unlink()
        for found in objects:
            bpy.data.objects.remove(found)


def stock_path(car, slot):
    """The car's own stock part, or that of the car it shares a shell with."""
    for owner in (car, SHELLS[car]):
        path = BODY / owner / slot / 'stock.glb'
        if path.exists():
            return path
    return None


def main():
    named = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []

    def wanted(car, slot, name):
        return not named or f'{car}/{slot}' in named or f'{car}/{slot}/{name}' in named

    for car in SHELLS:
        for slot in VIEWS:
            parts = {path.stem: path for path in sorted((BODY / car / slot).glob('*.glb'))}
            if parts and stock_path(car, slot) is None:
                parts['bare'] = None
            chosen = {name: path for name, path in parts.items() if wanted(car, slot, name)}
            if not chosen:
                continue
            studio = Studio(car, slot)
            for name, path in chosen.items():
                studio.shoot(path, OUTPUT / car / slot / f'{name}.webp')


main()
