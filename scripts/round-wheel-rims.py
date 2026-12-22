"""Rebuild the rims (Lip and Barrel) of the wheel designs with enough segments to look round.

blender -b --python-exit-code 1 --python scripts/round-wheel-rims.py -- <repo root> <output folder> [designs...]

Reads models/wheels/<design>.glb for the rim and public/<design>.glb for where
split-wheel-parts.py cut it, and writes <output>/<design>.glb holding only the
new Lip and Barrel, in the coordinates they had. With no designs named, does
every design in models/wheels except the ones in SKIPPED_DESIGNS.

Every rim is one sheet of 24 or 30 flat sides, made of rings of vertices joined
into bands. Each ring is resampled round the axle rather than replaced by a
perfect circle, because the rings aren't all perfect: the 24-sided rims have a
valve recess modelled into them, and some have a ring that is off centre. Those
survive, and an ordinary ring comes out as a circle through its old corners.
"""
import math
import sys
from pathlib import Path

import bmesh
import bpy
from mathutils import Vector

SKIPPED_DESIGNS = {'Daisy'}

# Three new sides for each old one, so every old corner is still a corner and
# the face goes on touching the rim where it did. 30-sided rims get 90 rather
# than 60 or 120 because those have corners on both radial axes, which grows
# the bounding box past the half percent a refit can absorb.
SIDES_PER_ORIGINAL_SIDE = 3
KNOWN_SIDE_COUNTS = (24, 30)

# Model units are roughly an inch: a wheel is about 16 across.
WELD_DISTANCE_UNITS = 1e-3

# A bend sharper than this between two bands is a crease. Reproduces the hard
# edges of the source models, whose sharpest smooth bend is 30 and whose
# gentlest hard one is 32.
CREASE_ANGLE_DEG = 31

# An old vertex this close to one of the new sides' corners, as a fraction of a
# side, simply is that corner.
CORNER_MATCH_FRACTION = 0.25

# One further off is kept only if the ring visibly bends there. This skips the
# extra vertices some back flanges have halfway along their sides.
FEATURE_DEVIATION_UNITS = 0.01

# A ring this close to the cut becomes the cut, which avoids a sliver of a band.
CUT_SNAP_UNITS = 0.01


def import_meshes(path):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(path))
    return [obj for obj in set(bpy.data.objects) - before if obj.type == 'MESH']


def world_points(obj):
    return [obj.matrix_world @ v.co for v in obj.data.vertices]


def span_along(points, axis):
    values = [p[axis] for p in points]
    return max(values) - min(values)


def find_axle_axis(meshes):
    points = [p for obj in meshes for p in world_points(obj)]
    return min(range(3), key=lambda axis: span_along(points, axis))


def find_rim(meshes, axle):
    # Same rule as split-wheel-parts.py: the rim runs deepest along the axle.
    return max(meshes, key=lambda obj: span_along(world_points(obj), axle))


def find_cut(split_meshes, axle):
    # Lip and barrel only share the plane they were cut apart at, so it is where
    # their extents along the axle meet. Returns None for a rim with no lip,
    # else the plane and which way along the axle the lip lies.
    parts = {obj.name.split('.')[0]: [p[axle] for p in world_points(obj)] for obj in split_meshes}
    if 'Lip' not in parts:
        return None
    lip, barrel = parts['Lip'], parts['Barrel']
    if sum(lip) / len(lip) < sum(barrel) / len(barrel):
        return max(lip), -1
    return min(lip), 1


def weld_rim(rim):
    bm = bmesh.new()
    bm.from_mesh(rim.data)
    bm.transform(rim.matrix_world)
    bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=WELD_DISTANCE_UNITS)
    return bm


def follow_boundary(start):
    ring, pending = {start}, [start]
    while pending:
        for edge in pending.pop().link_edges:
            if not edge.is_boundary:
                continue
            for vert in edge.verts:
                if vert not in ring:
                    ring.add(vert)
                    pending.append(vert)
    return ring


def split_into_rings(bm):
    # The rim is a tube, so stepping across it from one open end visits it ring
    # by ring.
    ring = follow_boundary(next(v for v in bm.verts if v.is_boundary))
    seen, rings = set(), []
    while ring:
        rings.append(ring)
        seen |= ring
        ring = {edge.other_vert(vert) for vert in ring for edge in vert.link_edges} - seen
    if len(seen) != len(bm.verts):
        raise ValueError(f'{len(bm.verts) - len(seen)} rim vertices are not joined to the rest')
    return rings


def to_polar(point, centre, axle):
    # (angle in degrees, radius, distance along the axle)
    across, up = (axle + 1) % 3, (axle + 2) % 3
    x, y = point[across] - centre[across], point[up] - centre[up]
    return math.degrees(math.atan2(y, x)) % 360, math.hypot(x, y), point[axle]


def from_polar(polar, centre, axle):
    angle_deg, radius, along = polar
    point = Vector(centre)
    point[(axle + 1) % 3] += radius * math.cos(math.radians(angle_deg))
    point[(axle + 2) % 3] += radius * math.sin(math.radians(angle_deg))
    point[axle] = along
    return point


def signed_turn_deg(angle_deg):
    return (angle_deg + 180) % 360 - 180


def interpolate_ring(ring, angle_deg):
    # `ring` is sorted by angle. Blending radius rather than position is what
    # turns a flat side into an arc.
    after = next((i for i, vertex in enumerate(ring) if vertex[0] > angle_deg), 0)
    start, end = ring[after - 1], ring[after]
    share = ((angle_deg - start[0]) % 360) / ((end[0] - start[0]) % 360)
    return (
        angle_deg,
        start[1] + share * (end[1] - start[1]),
        start[2] + share * (end[2] - start[2]),
    )


def drop_strays(ring, min_gap_deg):
    # Monoblock has a spare vertex in the middle of a barrel facet, straight
    # inboard of a corner. It shapes nothing, but the walk lands on it in the
    # same step as the back flange, where it would drag a corner out of place.
    middle_along = sorted(vertex[2] for vertex in ring)[len(ring) // 2]
    kept = []
    for vertex in ring:
        if kept and vertex[0] - kept[-1][0] < min_gap_deg:
            kept[-1] = min(kept[-1], vertex, key=lambda v: abs(v[2] - middle_along))
        else:
            kept.append(vertex)
    return kept


def bends_at(ring, index):
    angle_deg, radius, along = ring[index]
    others = ring[:index] + ring[index + 1:]
    _, straight_radius, straight_along = interpolate_ring(others, angle_deg)
    return math.hypot(radius - straight_radius, along - straight_along) > FEATURE_DEVIATION_UNITS


def resample_ring(ring, first_angle_deg, side_count):
    side_deg = 360 / side_count
    ring = drop_strays(ring, side_deg * CORNER_MATCH_FRACTION)
    angles_deg = [(first_angle_deg + i * side_deg) % 360 for i in range(side_count)]
    resampled = [interpolate_ring(ring, angle) for angle in angles_deg]
    kept = set()
    for index, vertex in enumerate(ring):
        corner = round(signed_turn_deg(vertex[0] - first_angle_deg) / side_deg) % side_count
        distance_sides = abs(signed_turn_deg(vertex[0] - angles_deg[corner])) / side_deg
        if distance_sides > CORNER_MATCH_FRACTION and not bends_at(ring, index):
            continue
        if corner in kept:
            raise ValueError(f'Two rim vertices compete for the corner at {angles_deg[corner]:.1f} degrees')
        kept.add(corner)
        resampled[corner] = vertex
    return resampled


def find_centre(ring):
    return sum((vert.co for vert in ring), Vector()) / len(ring)


def resample_rings(rings, axle):
    # The open end the walk began at or finished at: whichever has one vertex a
    # side sets the side count and where the corners fall.
    outline = min(rings[0], rings[-1], key=len)
    if len(outline) not in KNOWN_SIDE_COUNTS:
        raise ValueError(f'Expected a rim of {KNOWN_SIDE_COUNTS} sides, found {len(outline)}')
    centre = find_centre(outline)
    polar_rings = [sorted(to_polar(vert.co, centre, axle) for vert in ring) for ring in rings]
    first_angle_deg = min(to_polar(vert.co, centre, axle)[0] for vert in outline)
    side_count = len(outline) * SIDES_PER_ORIGINAL_SIDE
    return [
        [from_polar(polar, centre, axle) for polar in resample_ring(ring, first_angle_deg, side_count)]
        for ring in polar_rings
    ]


def profile_point(ring, centre, axle):
    polar = [to_polar(point, centre, axle) for point in ring]
    middle = len(ring) // 2
    return Vector((sorted(p[1] for p in polar)[middle], sorted(p[2] for p in polar)[middle]))


def find_creases(rings, axle):
    # Judged on each ring as a whole, so a crease never fades out partway round.
    centre = sum(rings[0], Vector()) / len(rings[0])
    profile = [profile_point(ring, centre, axle) for ring in rings]
    return [
        0 < i < len(profile) - 1
        and math.degrees((profile[i] - profile[i - 1]).angle(profile[i + 1] - profile[i])) > CREASE_ANGLE_DEG
        for i in range(len(profile))
    ]


def build_sheet(rings, creases):
    bm = bmesh.new()
    rows = [[bm.verts.new(point) for point in ring] for ring in rings]
    side_count = len(rows[0])
    for near, far in zip(rows, rows[1:]):
        for i in range(side_count):
            j = (i + 1) % side_count
            bm.faces.new((near[i], near[j], far[j], far[i])).smooth = True
    for row, crease in zip(rows, creases):
        for i in range(side_count):
            bm.edges.get((row[i], row[(i + 1) % side_count])).smooth = not crease
    bm.normal_update()
    return bm


def match_facing(sheet, original):
    # The rim is a single skin whose front is the side you see from outside the
    # car. Triangle count is irrelevant, so compare area-weighted flux instead.
    if inward_flux(sheet) * inward_flux(original) < 0:
        bmesh.ops.reverse_faces(sheet, faces=sheet.faces[:])


def inward_flux(bm):
    centre = sum((v.co for v in bm.verts), Vector()) / len(bm.verts)
    return sum(f.calc_area() * f.normal.dot(centre - f.calc_center_median()) for f in bm.faces)


def cut_sheet(sheet, axle, cut):
    plane_along, lip_direction = cut
    normal, point = Vector(), Vector()
    normal[axle], point[axle] = 1, plane_along
    bmesh.ops.bisect_plane(
        sheet, geom=sheet.verts[:] + sheet.edges[:] + sheet.faces[:],
        plane_co=point, plane_no=normal, dist=CUT_SNAP_UNITS,
    )

    def in_lip(face):
        return (face.calc_center_median()[axle] - plane_along) * lip_direction > 0

    return {'Lip': keep_faces(sheet, in_lip), 'Barrel': keep_faces(sheet, lambda face: not in_lip(face))}


def keep_faces(sheet, wanted):
    part = sheet.copy()
    bmesh.ops.delete(part, geom=[f for f in part.faces if not wanted(f)], context='FACES')
    return part


def link_part(role, bm):
    # Triangulated here so the file holds the same diagonals whatever exports it.
    bmesh.ops.triangulate(bm, faces=bm.faces[:], quad_method='FIXED')
    mesh = bpy.data.meshes.new(role)
    bm.to_mesh(mesh)
    mesh.materials.append(bpy.data.materials.new(f'Wheel_{role}'))
    obj = bpy.data.objects.new(role, mesh)
    bpy.context.collection.objects.link(obj)


def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def export_scene(path):
    bpy.ops.export_scene.gltf(filepath=str(path), export_format='GLB', export_yup=True)


def round_rim(design, root, output):
    clear_scene()
    source_meshes = import_meshes(root / 'models/wheels' / f'{design}.glb')
    split_meshes = import_meshes(root / 'public' / f'{design}.glb')
    axle = find_axle_axis(source_meshes)
    cut = find_cut(split_meshes, axle)
    original = weld_rim(find_rim(source_meshes, axle))

    rings = resample_rings(split_into_rings(original), axle)
    sheet = build_sheet(rings, find_creases(rings, axle))
    match_facing(sheet, original)
    parts = cut_sheet(sheet, axle, cut) if cut else {'Barrel': sheet}

    clear_scene()
    for role, part in parts.items():
        link_part(role, part)
    export_scene(output / f'{design}.glb')
    print(f'ROUNDED {design}: {len(rings)} rings of {len(rings[0])} sides')


def main():
    root, output, *designs = sys.argv[sys.argv.index('--') + 1:]
    root, output = Path(root), Path(output)
    output.mkdir(parents=True, exist_ok=True)
    if not designs:
        designs = sorted({p.stem for p in (root / 'models/wheels').glob('*.glb')} - SKIPPED_DESIGNS)
    for design in designs:
        round_rim(design, root, output)


main()
