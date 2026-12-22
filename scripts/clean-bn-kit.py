"""Repair the fitted BN bumpers without changing their design.

blender -b --python scripts/clean-bn-kit.py -- build/bn-clean

Run once after refit-na-body-parts.py, which restores the untouched skins. All lengths
are inches: X spans the car, +Y is forward, Z is up.
"""
import ast
import json
import math
import sys
from pathlib import Path

import bmesh
import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

ROOT = Path(__file__).resolve().parents[1]
CLEANED_FLAG = 'bn_cleaned'
PARTS = {'FrontBarBN': 'bumper-front', 'RearBarBN': 'bumper-rear'}

# The fitted mounting returns fold over themselves beside the front wheel arches.
FRONT_FOLD_MAX_Y = 133.4

# The BN skin stops short of the fender at each front corner. This patch spans the gap,
# running under both neighbours by the inset.
SEAM_PATCH_Y = (134.6, 140.4)
SEAM_PATCH_Z = (-7.9, -4.9)
SEAM_PATCH_INSET = .07

# Smallest rounded arch that swallows the faceted exhaust cutout.
EXHAUST_LEFT_X, EXHAUST_RIGHT_X = 14.2, 23.45
EXHAUST_TOP_Z, EXHAUST_BOTTOM_Z = -13.35, -24
EXHAUST_CORNER_RADIUS = 2.4
EXHAUST_FLANGE_DEPTH = 1.6

FRONT_LINER_DEPTH = 4.5
REAR_LINER_DEPTH = 3.5


def skin_tree(obj):
    points = [obj.matrix_world @ v.co for v in obj.data.vertices]
    return BVHTree.FromPolygons(points, [list(p.vertices) for p in obj.data.polygons])


def skin_y(tree, x, z, forward):
    hit, *_ = tree.ray_cast(Vector((x, 75 + forward * 120, z)), Vector((0, -forward, 0)), 120)
    return None if hit is None else hit.y


def add_strip(name, collection, rows, material):
    """A smooth sheet through equal-length rows of points."""
    width = len(rows[0])
    faces = [
        (r * width + i, r * width + i + 1, (r + 1) * width + i + 1, (r + 1) * width + i)
        for r in range(len(rows) - 1) for i in range(width - 1)
    ]
    data = bpy.data.meshes.new(name)
    data.from_pydata([p for row in rows for p in row], [], faces)
    data.materials.append(material)
    data.polygons.foreach_set('use_smooth', [True] * len(faces))
    data.update()
    obj = bpy.data.objects.new(name, data)
    collection.objects.link(obj)
    obj['fitted'] = True
    return obj


def remove_folded_returns(obj, is_folded):
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    layer = bm.verts.layers.float['mount_return']
    folded = [f for f in bm.faces if any(v[layer] > .5 and is_folded(v.co) for v in f.verts)]
    bmesh.ops.delete(bm, geom=folded, context='FACES')
    bm.to_mesh(obj.data)
    bm.free()


def side_x(tree, side, y, z):
    hit, *_ = tree.ray_cast(Vector((side * 50, y, z)), Vector((-side, 0, 0)), 30)
    return math.nan if hit is None else abs(hit.x)


def add_seam_patch(collection, skin, side, material):
    """Continue the BN skin's curve across the open fender seam."""
    fender = skin_tree(bpy.data.objects['Miata_Stock_fenders-front'])
    ys, zs = np.meshgrid(np.linspace(*SEAM_PATCH_Y, 25), np.linspace(*SEAM_PATCH_Z, 19))
    skin_x = np.array([side_x(skin, side, y, z) for y, z in zip(ys.flat, zs.flat)])
    fender_x = np.array([side_x(fender, side, y, z) for y, z in zip(ys.flat, zs.flat)])
    y, z = ys.ravel() - ys.mean(), zs.ravel() - zs.mean()
    terms = np.stack([np.ones_like(y), y, z, y * y, y * z, z * z], axis=1)
    # Rays through the gap land deep inside the car, so fit only the outer skin.
    outer = skin_x > np.nanmax(np.where(np.isnan(skin_x), 0, skin_x)) - 7
    for _ in range(4):
        fit, *_ = np.linalg.lstsq(terms[outer], skin_x[outer], rcond=None)
        outer = np.abs(skin_x - terms @ fit) < .35
    x = np.nanmin(np.stack([terms @ fit, skin_x + 0 * y, fender_x]) - SEAM_PATCH_INSET
                  + np.stack([0 * y, np.where(outer, 0, np.nan), np.where(fender_x > 26, 0, np.nan)]), axis=0)
    points = np.stack([side * x, ys.ravel(), zs.ravel()], axis=1).reshape(*ys.shape, 3)
    rows = points if side > 0 else points[:, ::-1]
    add_strip(f"{collection.name}_SeamPatch{'R' if side > 0 else 'L'}", collection, rows.tolist(), material)


def exhaust_outline(margin=0):
    """The arch from its lower left, over the top, to its lower right, as (x, z)."""
    radius = EXHAUST_CORNER_RADIUS
    points = [(EXHAUST_LEFT_X - margin, z) for z in np.arange(EXHAUST_BOTTOM_Z, EXHAUST_TOP_Z - radius, .3)]
    for center_x, start_deg in ((EXHAUST_LEFT_X + radius, 180), (EXHAUST_RIGHT_X - radius, 90)):
        for angle in np.radians(np.linspace(start_deg, start_deg - 90, 13)):
            points.append((
                center_x + (radius + margin) * math.cos(angle),
                EXHAUST_TOP_Z - radius + (radius + margin) * math.sin(angle),
            ))
    points += [(EXHAUST_RIGHT_X + margin, z) for z in np.arange(EXHAUST_TOP_Z - radius, EXHAUST_BOTTOM_Z, -.3)]
    return points


def cut_exhaust(obj):
    outline = exhaust_outline()
    count = len(outline)
    points = [(x, y, z) for y in (-14, 0) for x, z in outline]
    faces = [tuple(range(count)), tuple(range(2 * count - 1, count - 1, -1))]
    faces += [(i, count + i, count + (i + 1) % count, (i + 1) % count) for i in range(count)]
    data = bpy.data.meshes.new('ExhaustCutter')
    data.from_pydata(points, [], faces)
    bm = bmesh.new()
    bm.from_mesh(data)
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    bm.to_mesh(data)
    bm.free()
    cutter = bpy.data.objects.new('ExhaustCutter', data)
    bpy.context.scene.collection.objects.link(cutter)
    modifier = obj.modifiers.new('Round exhaust cutout', 'BOOLEAN')
    modifier.operation, modifier.solver, modifier.object = 'DIFFERENCE', 'EXACT', cutter
    apply_modifier(obj, modifier)
    bpy.data.objects.remove(cutter, do_unlink=True)


def add_exhaust_flange(collection, tree, material):
    """Give the thin cut edge a wall running into the car."""
    outer = [(x, skin_y(tree, x, z, -1), z) for x, z in exhaust_outline(.04)]
    outer = [p for p in outer if p[1] is not None and p[1] < 0]
    rows = [[(x, y + depth, z) for x, y, z in outer] for depth in (.02, EXHAUST_FLANGE_DEPTH / 2, EXHAUST_FLANGE_DEPTH)]
    add_strip(collection.name + '_ExhaustFlange', collection, rows, material)


def add_liner(collection, tree, forward, stations, skin_z, top_z, bottom_z, depth, material):
    """A dark panel behind the openings, following the bumper's own curve."""
    curve = [(x, skin_y(tree, x, skin_z, forward) - forward * depth) for x in stations]
    add_strip(collection.name + '_Liner', collection, [[(x, y, z) for x, y in curve] for z in (top_z, bottom_z)], material)


def apply_modifier(obj, modifier):
    bpy.ops.object.select_all(action='DESELECT')
    obj.hide_set(False)
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.modifier_apply(modifier=modifier.name)


def restore_panel_normals(obj):
    """Same weighting as the refit script, since cutting disturbs stored normals."""
    modifier = obj.modifiers.new('Panel normals', 'WEIGHTED_NORMAL')
    modifier.keep_sharp, modifier.weight = True, 40
    apply_modifier(obj, modifier)


def clean_front(collection, liner_material):
    skin = bpy.data.objects['Miata_Aero_FrontBarBN']
    tree = skin_tree(skin)
    remove_folded_returns(skin, lambda p: p.y < FRONT_FOLD_MAX_Y and p.z > -9)
    restore_panel_normals(skin)
    for side in (1, -1):
        add_seam_patch(collection, tree, side, skin.data.materials[0])
    add_liner(collection, tree, 1, np.linspace(-28, 28, 57), -9, -8.6, -20.5, FRONT_LINER_DEPTH, liner_material)


def clean_rear(collection, liner_material):
    skin = bpy.data.objects['Miata_Aero_RearBarBN']
    tree = skin_tree(skin)
    cut_exhaust(skin)
    restore_panel_normals(skin)
    add_exhaust_flange(collection, tree, skin.data.materials[0])
    add_liner(collection, tree, -1, np.linspace(10, 26, 17), -12.5, -12.6, -17.1, REAR_LINER_DEPTH, liner_material)


def update_manifest(manifest):
    for part in manifest:
        name = Path(part['source']).stem
        if name not in PARTS:
            continue
        meshes = [obj for obj in bpy.data.collections[name].objects if obj.type == 'MESH']
        points = np.array([obj.matrix_world @ v.co for obj in meshes for v in obj.data.vertices])
        part['bounds_inches'] = [[float(points[:, i].min()), float(points[:, i].max())] for i in range(3)]
        part['vertices'] = sum(len(obj.data.vertices) for obj in meshes)
        part['faces'] = sum(len(obj.data.polygons) for obj in meshes)
        part['materials'] = sorted({m.name for obj in meshes for m in obj.data.materials if m})
        part['cleanup'] = 'scripts/clean-bn-kit.py'


def load_exporter():
    """`export_collection` from the exporter script, without running its main()."""
    tree = ast.parse((ROOT / 'scripts/export-na-body-parts.py').read_text(encoding='utf-8'))
    definitions = [node for node in tree.body if isinstance(node, (ast.Import, ast.ImportFrom, ast.FunctionDef))]
    namespace = {}
    exec(compile(ast.Module(body=definitions, type_ignores=[]), 'export', 'exec'), namespace)
    return namespace['export_collection']


def main():
    output = Path(sys.argv[sys.argv.index('--') + 1]).resolve()
    (output / 'models/na').mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.open_mainfile(filepath=str(ROOT / 'models/na/na-body-customization.blend'))
    skins = [bpy.data.objects['Miata_Aero_' + name] for name in PARTS]
    if any(skin.data.get(CLEANED_FLAG) for skin in skins):
        raise RuntimeError('BN kit is already cleaned; run refit-na-body-parts.py first to start over')
    for name in PARTS:
        for obj in list(bpy.data.collections[name].objects):
            if obj.name.startswith(name + '_'):
                bpy.data.objects.remove(obj, do_unlink=True)

    liner_material = bpy.data.materials['Miata_Seal_Rubber']
    clean_front(bpy.data.collections['FrontBarBN'], liner_material)
    clean_rear(bpy.data.collections['RearBarBN'], liner_material)
    for skin in skins:
        skin.data[CLEANED_FLAG] = True

    manifest = json.loads((ROOT / 'models/na-parts-manifest.json').read_text())
    update_manifest(manifest)
    (output / 'models/na-parts-manifest.json').write_text(json.dumps(manifest, indent=2) + '\n')
    bpy.ops.wm.save_as_mainfile(filepath=str(output / 'models/na/na-body-customization.blend'))
    export_collection = load_exporter()
    for name, slot in PARTS.items():
        export_collection(bpy.data.collections[name], output / f'public/body/na/{slot}/bn.glb')


main()
