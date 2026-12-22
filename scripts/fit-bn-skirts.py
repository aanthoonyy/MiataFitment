"""Fit the BN side skirts to the body without changing their design.

blender -b --python-exit-code 1 --python scripts/fit-bn-skirts.py -- build/bn-skirts

Safe to run again: the untouched skirt is kept in the .blend and every run starts from it.
Builds on whatever the output folder already holds. Lengths are inches: X spans the car,
+Y is forward, Z is up.
"""
import json
import sys
from pathlib import Path

import bmesh
import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

sys.path.insert(0, str(Path(__file__).resolve().parent))
from kit_panels import ROOT, load_exporter, smoothstep  # noqa: E402
from skirt_panels import (  # noqa: E402
    ARCH_LAP, BODY_LINE, DOOR_SILL, FRONT_SEAM, REAR_SEAM, SEAT, body_side, line, seam_y, smooth_arches,
)

COLLECTION, SKIRT = 'SideskirtsBN', 'Miata_Aero_SideskirtsBN'
ORIGINAL, FITTED_FLAG = 'BN_Skirts_Original', 'bn_skirts_fitted'

# The panels beside the door end here; below, the skirt runs through in one piece.
PANEL_BOTTOM_Z = -16.5
# Heights the skirt's own edges are measured at, clear of its rounded corners.
EDGE_Z = np.arange(-15.8, -8.5, .4)
REAR_END_Z, FRONT_END_Z = np.arange(-22.0, -7.8, .5), np.arange(-22.0, -8.4, .5)
# The front panel's top edge, as (y, z), which slopes away from the body line.
FRONT_TOP = ((95.5, -7.78), (106.5, -8.38))
# The ends are sliced this finely over this length, then rolled in towards the wheel well.
SLICE, SLICED_LENGTH = .3, 5.0
ROLL_LENGTH, ROLL_SHARE, ROLL_MAX = 1.6, .5, 1.6


def original_mesh(skirt):
    """The skirt as it was before any fitting, kept so that reruns don't add up."""
    if not skirt.data.get(FITTED_FLAG):
        stale = bpy.data.meshes.get(ORIGINAL)
        if stale:
            bpy.data.meshes.remove(stale)
        kept = skirt.data.copy()
        kept.name = ORIGINAL
        kept.use_fake_user = True
    return bpy.data.meshes[ORIGINAL]


def measured_edges(mesh):
    """The skirt's own ends and door-side edges as smooth y(z), read off its right side."""
    tree = BVHTree.FromPolygons([v.co for v in mesh.vertices], [list(p.vertices) for p in mesh.polygons])

    def is_skirt(y, z):
        return tree.ray_cast(Vector((50, y, z)), Vector((-1, 0, 0)), 22)[0] is not None

    def edge(start, step, heights, degree):
        found = []
        for z in heights:
            y = start
            while not is_skirt(y, z):
                y += step
            found.append(y)
        curve = np.polynomial.Polynomial.fit(heights, found, degree)
        return lambda z: curve(np.clip(z, heights.min(), heights.max()))

    return (edge(37, .02, REAR_END_Z, 5), edge(60, -.02, EDGE_Z, 2), edge(80, .02, EDGE_Z, 2), edge(110, -.02, FRONT_END_Z, 5))


def slice_ends(bm):
    """Add enough rows beside each wheel for the ends to bend smoothly."""
    for start in (38.6, 107.0 - SLICED_LENGTH):
        for y in np.arange(start, start + SLICED_LENGTH, SLICE):
            geometry = [*bm.verts, *bm.edges, *bm.faces]
            bmesh.ops.bisect_plane(bm, geom=geometry, dist=.02, plane_co=(0, y, 0), plane_no=(0, 1, 0))


def interpolate(value, sources, targets):
    """Piecewise-linear map from sources to targets, each an array per point."""
    result = value + targets[0] - sources[0]
    for a, b, c, d in zip(sources, sources[1:], targets, targets[1:]):
        blend = (value - a) / (b - a)
        result = np.where(value > a, c + (d - c) * blend, result)
    return np.where(value > sources[-1], value + targets[-1] - sources[-1], result)


def fitted(points, edges, arches, body):
    side, x = np.sign(points[:, 0]), np.abs(points[:, 0])
    y, z = points[:, 1], points[:, 2]
    rear, rear_door, front_door, front = (edge(z) for edge in edges)
    rear_goal, front_goal = arches[0](z) - ARCH_LAP, arches[1](z) + ARCH_LAP

    along_sill = interpolate(y, (rear, front), (rear_goal, front_goal))
    beside_door = interpolate(y, (rear, rear_door, front_door, front),
                              (rear_goal, seam_y(REAR_SEAM, z) - .03, seam_y(FRONT_SEAM, z) + .03, front_goal))
    in_panel = smoothstep((z - PANEL_BOTTOM_Z) / .7 + .5)
    new_y = np.clip(along_sill + (beside_door - along_sill) * in_panel, rear_goal, front_goal)

    lift = (line(BODY_LINE, new_y) - line(FRONT_TOP, y)) * smoothstep((z + 12) / 3.5) * (y > 80)
    new_z = z + lift

    # The panels stood off the body by the same step all the way up. Close that to a
    # flush top edge, keeping the skirt's full width where it meets the sill.
    base = body(new_y, new_z) + SEAT
    standoff = np.maximum(x - base, 0)
    height = np.clip((new_z - line(DOOR_SILL, new_y)) / (line(BODY_LINE, new_y) - line(DOOR_SILL, new_y)), 0, 1)
    inwards = standoff * height

    from_end = np.minimum(new_y - rear_goal, front_goal - new_y)
    turn = 1 - np.clip(from_end / ROLL_LENGTH, 0, 1)
    inwards += np.minimum((standoff - inwards) * ROLL_SHARE, ROLL_MAX) * (1 - np.sqrt(1 - turn ** 2))
    return np.stack([side * (x - inwards), new_y, new_z], axis=1)


def restore_panel_normals(obj):
    """Same weighting as the refit script, since cutting disturbs stored normals."""
    bpy.ops.object.select_all(action='DESELECT')
    obj.hide_set(False)
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    modifier = obj.modifiers.new('Panel normals', 'WEIGHTED_NORMAL')
    modifier.keep_sharp, modifier.weight = True, 40
    bpy.ops.object.modifier_apply(modifier=modifier.name)


def fit_skirts():
    skirt = bpy.data.objects[SKIRT]
    source = original_mesh(skirt)
    arches = smooth_arches()
    body, edges = body_side(arches), measured_edges(source)

    bm = bmesh.new()
    bm.from_mesh(source)
    slice_ends(bm)
    moved = fitted(np.array([v.co for v in bm.verts]), edges, arches, body)
    for vertex, position in zip(bm.verts, moved):
        vertex.co = position
    bmesh.ops.dissolve_degenerate(bm, dist=.0005, edges=bm.edges)
    bmesh.ops.triangulate(bm, faces=[face for face in bm.faces if len(face.verts) > 4])
    mesh = source.copy()
    mesh.name = SKIRT
    mesh.use_fake_user = False
    bm.to_mesh(mesh)
    bm.free()
    mesh[FITTED_FLAG] = True
    previous, skirt.data = skirt.data, mesh
    if previous != source and previous.users == 0:
        bpy.data.meshes.remove(previous)
    restore_panel_normals(skirt)


def update_manifest(manifest):
    [part] = [part for part in manifest if part['value'] == 'bn' and part['slot'] == 'skirts']
    meshes = [obj for obj in bpy.data.collections[COLLECTION].objects if obj.type == 'MESH']
    points = np.array([obj.matrix_world @ v.co for obj in meshes for v in obj.data.vertices])
    part['bounds_inches'] = [[float(points[:, i].min()), float(points[:, i].max())] for i in range(3)]
    part['vertices'] = sum(len(obj.data.vertices) for obj in meshes)
    part['faces'] = sum(len(obj.data.polygons) for obj in meshes)
    part['cleanup'] = 'scripts/fit-bn-skirts.py'


def main():
    output = Path(sys.argv[sys.argv.index('--') + 1]).resolve()
    (output / 'models/na').mkdir(parents=True, exist_ok=True)
    source = output if (output / 'models/na/na-body-customization.blend').exists() else ROOT
    bpy.ops.wm.open_mainfile(filepath=str(source / 'models/na/na-body-customization.blend'))
    fit_skirts()

    manifest = json.loads((source / 'models/na-parts-manifest.json').read_text())
    update_manifest(manifest)
    (output / 'models/na-parts-manifest.json').write_text(json.dumps(manifest, indent=2) + '\n')
    bpy.ops.wm.save_as_mainfile(filepath=str(output / 'models/na/na-body-customization.blend'), compress=True)
    load_exporter()(bpy.data.collections[COLLECTION], output / 'public/body/na/skirts/bn.glb')


main()
