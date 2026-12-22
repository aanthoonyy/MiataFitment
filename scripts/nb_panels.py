"""The NB's side of the shared kit tools: its scene, wheel arches and exporter.

`build_nb_kit` works like `build_kit` in kit_panels, but starts from the stock parts in
public/ instead of a Blender scene, and saves only GLBs. The stock collections carry the same
names as the NA's, so `clone_stock`, `bumper_plan` and `reference` work unchanged.
"""
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from kit_panels import ROOT, body_skin, fresh_collection, kit_materials, load_exporter, reference  # noqa: E402

NB_SHELL = 'NB • Fixed shell'
STOCK_SLOTS = ('bumper-front', 'bumper-rear', 'skirts', 'mirrors', 'roof')
# Finishes the NB body doesn't wear itself, borrowed from the NA scene.
SHARED_MATERIALS = ('Miata_Seal_Rubber', 'Miata_Lens_Amber', 'Miata_Reflector_Chrome')
ARCH_STEP = .1
# A bumper's side lies further out than this; anything nearer the middle is its underside.
SIDE_MIN_X = 27
# Points on the body side sit further out than this, above and below the wheel centres.
SKIN_MIN_X = 29.5
REAR_WHEEL_Y, FRONT_WHEEL_Y = 27, 117


def import_part(path, name):
    """Import a GLB as the collection `name`, sharing materials with the parts already loaded."""
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(path))
    collection = fresh_collection(name)
    for obj in set(bpy.data.objects) - before:
        for owner in list(obj.users_collection):
            owner.objects.unlink(obj)
        collection.objects.link(obj)
        for slot in obj.material_slots if obj.type == 'MESH' else ():
            shared = bpy.data.materials.get(slot.material.name.partition('.')[0])
            slot.material = shared or slot.material


def open_nb_scene(public=ROOT / 'public'):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    import_part(public / 'nb_render.glb', NB_SHELL)
    for slot in STOCK_SLOTS:
        import_part(public / f'body/nb/{slot}/stock.glb', 'Stock • ' + slot)
    with bpy.data.libraries.load(str(ROOT / 'models/na/na-body-customization.blend')) as (_, target):
        target.materials = list(SHARED_MATERIALS)
    return kit_materials()


def bumper_arch(slot, heights):
    """Where the stock bumper's side ends at the wheel, as (z, y) rows like FRONT_ARCH in kit_panels."""
    stock = reference(['Stock • ' + slot])
    towards_wheel = -1 if slot == 'bumper-front' else 1
    middle = 137 if slot == 'bumper-front' else 7
    rows = []
    for z in heights:
        last = None
        for y in np.arange(middle, middle + towards_wheel * 20, towards_wheel * ARCH_STEP):
            hit, *_ = stock.ray_cast(Vector((50, y, z)), Vector((-1, 0, 0)), 50)
            if hit is None or hit.x < SIDE_MIN_X:
                break
            last = y
        if last is not None:
            rows.append((float(z), float(last)))
    return rows


def side_arches(heights):
    """The body side's ends between the wheels, as (z, rear y, front y) rows.

    Traced from each wheel towards the door: from the door outwards, its open shut lines
    would be taken for the arch.
    """
    body = body_skin()

    def first_skin(z, y, step):
        while 20 < y < 125:
            hit, *_ = body.ray_cast(Vector((50, y, z)), Vector((-1, 0, 0)), 50)
            if hit and hit.x > SKIN_MIN_X:
                return float(y)
            y += step
        raise RuntimeError(f'No wheel arch found at height {z}')
    return [(float(z), first_skin(z, REAR_WHEEL_Y, ARCH_STEP), first_skin(z, FRONT_WHEEL_Y, -ARCH_STEP)) for z in heights]


def build_nb_kit(builders, value):
    """Build one authored kit from {(collection, slot): build} into the folder given after `--`."""
    output = Path(sys.argv[sys.argv.index('--') + 1]).resolve()
    materials = open_nb_scene()
    export_collection = load_exporter()
    for (name, slot), build in builders.items():
        collection = fresh_collection(name)
        build(collection, materials)
        export_collection(collection, output / f'body/nb/{slot}/{value}.glb')
