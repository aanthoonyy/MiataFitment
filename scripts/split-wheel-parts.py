"""Split wheel designs into separately colourable parts: face, lip, barrel and hardware.

blender -b --python scripts/split-wheel-parts.py -- BBSRS [more designs...]

Reads models/wheels/<design>.glb and writes public/<design>.glb with one mesh,
and one material, per part. The app colours a part by its mesh name, so these
names are the contract: Face, Lip, Barrel, Hardware.

Parts are recognised from the geometry, so most designs need no configuration:
- The outer shell is the mesh that runs deepest along the axle. Everything of
  it outboard of where the face meets it is the lip, the rest is the barrel.
  The outboard end is the one the hub sits nearer, as in the app's fitter.
- Every other mesh is welded and broken into connected pieces. Small pieces
  that repeat round the wheel are hardware (rivets, bolts); the rest is face.
models/wheels-parts-manifest.json overrides any of this per design, for when
the rules guess wrong.
"""
import json
import sys
from collections import defaultdict
from pathlib import Path

import bmesh
import bpy
from mathutils import Vector

ROLES = ('Face', 'Lip', 'Barrel', 'Hardware')

# Welding tolerance, in model units, for exports that came out as triangle soup.
WELD_DISTANCE = 1e-4

# A piece is hardware when it is this small against the wheel's diameter and
# appears at least this many times. Spokes repeat too, but are far bigger.
HARDWARE_MAX_SIZE_FRACTION = 0.05
HARDWARE_MIN_REPEATS = 4

# Matches HUB_RADIUS_THRESHOLD in src/assets/wheels.ts.
HUB_RADIUS_FRACTION = 0.15

# How far out, as a fraction of the face's own radius, face geometry counts as
# its rim. Relative to the face rather than the wheel, since some faces stop
# well short of the barrel.
FACE_RIM_FRACTION = 0.9


def world_bounds(objects):
    corners = [obj.matrix_world @ Vector(corner) for obj in objects for corner in obj.bound_box]
    low = Vector(min(c[i] for c in corners) for i in range(3))
    high = Vector(max(c[i] for c in corners) for i in range(3))
    return low, high


def axle_axis(objects):
    low, high = world_bounds(objects)
    return min(range(3), key=lambda i: high[i] - low[i])


def depth_along(obj, axis):
    low, high = world_bounds([obj])
    return high[axis] - low[axis]


def separate_loose(obj, weld):
    bpy.ops.object.select_all(action='DESELECT')
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.mesh.select_all(action='SELECT')
    if weld:
        bpy.ops.mesh.remove_doubles(threshold=WELD_DISTANCE)
    bpy.ops.mesh.separate(type='LOOSE')
    bpy.ops.object.mode_set(mode='OBJECT')
    return list(bpy.context.selected_objects)


def world_points(objects):
    return [obj.matrix_world @ v.co for obj in objects for v in obj.data.vertices]


def radius_about(point, centre, axis):
    offset = point - centre
    offset[axis] = 0
    return offset.length


def outboard_sign(meshes, axis, centre, wheel_radius):
    # Same rule as normalizeWheelModel: the hub plate leans towards the face.
    hub = sorted(
        p[axis] for p in world_points(meshes)
        if radius_about(p, centre, axis) < HUB_RADIUS_FRACTION * wheel_radius
    )
    return 1 if hub[len(hub) // 2] >= centre[axis] else -1


def face_seat(face_pieces, axis, centre, sign):
    # Where the outer edge of the face meets the shell, measured along the axle
    # towards the outboard end. Only the face's rim counts, so a centre cap
    # standing proud of the face can't move it.
    points = world_points(face_pieces)
    outer = max(radius_about(p, centre, axis) for p in points)
    rim = [
        p[axis] * sign for p in points
        if radius_about(p, centre, axis) > FACE_RIM_FRACTION * outer
    ]
    return max(rim) * sign


def split_outer_shell(shell, axis, seat, sign):
    # Cut where the face sits: outboard of it is the lip, inboard is the barrel.
    bm = bmesh.new()
    bm.from_mesh(shell.data)
    bm.transform(shell.matrix_world)
    normal = Vector((0, 0, 0))
    normal[axis] = sign
    point = Vector((0, 0, 0))
    point[axis] = seat
    bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=point, plane_no=normal)

    lip = shell.copy()
    lip.data = shell.data.copy()
    bpy.context.collection.objects.link(lip)
    for obj, keep_outboard in ((lip, True), (shell, False)):
        part = bm.copy()
        doomed = [f for f in part.faces if ((f.calc_center_median()[axis] - seat) * sign > 0) != keep_outboard]
        bmesh.ops.delete(part, geom=doomed, context='FACES')
        part.to_mesh(obj.data)
        obj.matrix_world.identity()
        part.free()
    bm.free()
    return {lip: 'Lip', shell: 'Barrel'}


def piece_span(piece):
    # Largest distance from the piece's centre, which unlike its bounding box
    # stays the same however far round the wheel the copy is turned.
    points = [piece.matrix_world @ v.co for v in piece.data.vertices]
    centre = sum(points, Vector()) / len(points)
    return 2 * max((p - centre).length for p in points)


def classify_face_pieces(pieces, wheel_diameter):
    # Copies of the same part have the same topology and span.
    groups = defaultdict(list)
    for piece in pieces:
        groups[(len(piece.data.polygons), round(piece_span(piece), 2))].append(piece)
    roles = {}
    for (_, span), members in groups.items():
        small = span < wheel_diameter * HARDWARE_MAX_SIZE_FRACTION
        repeated = len(members) >= HARDWARE_MIN_REPEATS
        for piece in members:
            roles[piece] = 'Hardware' if small and repeated else 'Face'
    return roles


def assign_roles(overrides):
    meshes = [obj for obj in bpy.context.scene.objects if obj.type == 'MESH']
    axis = axle_axis(meshes)
    low, high = world_bounds(meshes)
    wheel_diameter = max(high[i] - low[i] for i in range(3) if i != axis)

    centre = (low + high) / 2
    wheel_radius = wheel_diameter / 2
    sign = outboard_sign(meshes, axis, centre, wheel_radius)

    shell = bpy.data.objects[overrides.get('shell') or max(meshes, key=lambda obj: depth_along(obj, axis)).name]
    roles = {}
    for obj in meshes:
        fixed = overrides.get('meshes', {}).get(obj.name)
        if fixed:
            roles[obj] = fixed
        elif obj is not shell:
            roles.update(classify_face_pieces(separate_loose(obj, weld=True), wheel_diameter))

    face = [obj for obj, role in roles.items() if role == 'Face']
    seat = overrides.get('seat') or face_seat(face, axis, centre, sign)
    roles.update(split_outer_shell(shell, axis, seat, sign))
    report_rim_hardware(roles, axis, centre, face)
    return roles


def report_rim_hardware(roles, axis, centre, face):
    # Hardware round the face's rim (the bolts holding a multi-piece wheel
    # together), as opposed to lug nuts or centre-cap bolts near the hub.
    # Printed to help judge which designs are three piece.
    outer = max(radius_about(p, centre, axis) for p in world_points(face))
    rim = 0
    for obj, role in roles.items():
        if role != 'Hardware':
            continue
        points = world_points([obj])
        middle = sum(points, Vector()) / len(points)
        if radius_about(middle, centre, axis) > FACE_RIM_FRACTION * 0.8 * outer:
            rim += 1
    print(f'RIM_HARDWARE {rim}')


def join_by_role(roles):
    for role in ROLES:
        members = [obj for obj, assigned in roles.items() if assigned == role]
        if not members:
            continue
        bpy.ops.object.select_all(action='DESELECT')
        for obj in members:
            obj.select_set(True)
        bpy.context.view_layer.objects.active = members[0]
        if len(members) > 1:
            bpy.ops.object.join()
        joined = bpy.context.view_layer.objects.active
        joined.name = joined.data.name = role
        material = bpy.data.materials.get(f'Wheel_{role}') or bpy.data.materials.new(f'Wheel_{role}')
        joined.data.materials.clear()
        joined.data.materials.append(material)


def split_design(design, manifest, root):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(root / 'models/wheels' / f'{design}.glb'))
    roles = assign_roles(manifest.get(design, {}))
    join_by_role(roles)
    counts = defaultdict(int)
    for role in roles.values():
        counts[role] += 1
    print(f'{design}: ' + ', '.join(f'{role} {counts[role]}' for role in ROLES))
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.export_scene.gltf(
        filepath=str(root / 'public' / f'{design}.glb'),
        export_format='GLB', use_selection=True, export_apply=True, export_yup=True,
    )


def main():
    root = Path(__file__).resolve().parents[1]
    designs = sys.argv[sys.argv.index('--') + 1:]
    if not designs:
        raise SystemExit('Name at least one design, e.g. -- BBSRS')
    manifest_path = root / 'models/wheels-parts-manifest.json'
    manifest = json.loads(manifest_path.read_text()) if manifest_path.exists() else {}
    for design in designs:
        split_design(design, manifest, root)


main()
