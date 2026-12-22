"""Build the NA's aftermarket door mirrors again for the NB's door.

blender -b --python-exit-code 1 --python scripts/build-nb-mirrors.py -- public

Run scripts/split-nb-body.py into the same folder first: the feet are seated on its
nb_render.glb. The top of the NB's door is a shelf with a sharp outer edge where the NA's is
round, so a foot at the NA's angle would straddle that edge. Here it lies flat on the shelf,
over the stock mirror's base, and each arm reaches from there to a head that stays as level
as it is on the NA. The shapes come from the NA generators; only the seat differs.
"""
import importlib.util
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from kit_panels import ROOT, fresh_collection, kit_materials, load_exporter, reference  # noqa: E402

NB_SHELL = 'NB • Fixed shell'
# Middle of the shelf, and how far either side of it the slope is read.
SHELF_X = 30.6
SHELF_PROBE = .85


class NbDoor:
    """The shelf along the top of the NB's door."""

    # The NB's stock mirror base is this much further forward than the NA's.
    foot_shift_y = 1.4

    def __init__(self, skin):
        self.skin = skin

    def seat(self, y):
        slope = self._point(SHELF_X - SHELF_PROBE, y) - self._point(SHELF_X + SHELF_PROBE, y)
        return np.array(self._point(SHELF_X, y)), np.array(slope) / np.linalg.norm(slope)

    def _point(self, x, y):
        hit, *_ = self.skin.ray_cast(Vector((x, y, 60)), Vector((0, 0, -1)), 60)
        return hit


def generator(file_name):
    spec = importlib.util.spec_from_file_location(file_name.replace('-', '_'), ROOT / f'scripts/{file_name}.py')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def import_shell(path):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(path))
    collection = fresh_collection(NB_SHELL)
    for obj in set(bpy.data.objects) - before:
        collection.objects.link(obj)


def main():
    output = Path(sys.argv[sys.argv.index('--') + 1]).resolve()
    bpy.ops.wm.open_mainfile(filepath=str(ROOT / 'models/na/na-body-customization.blend'))
    materials = kit_materials()
    import_shell(output / 'nb_render.glb')
    door = NbDoor(reference([NB_SHELL]))

    products, vitaloni = generator('build-na-mirrors'), generator('build-vitaloni-mirrors')
    builders = [(value, products.product_builder(build, lambda: door)) for _, value, _, build in products.PRODUCTS]
    builders += [(value, vitaloni.mirrors_builder(finish, lambda: door)) for _, value, _, finish in vitaloni.VARIANTS]
    export_collection = load_exporter()
    for value, build in builders:
        collection = fresh_collection(f'NB {value}')
        build(collection, materials)
        export_collection(collection, output / f'body/nb/mirrors/{value}.glb')


main()
