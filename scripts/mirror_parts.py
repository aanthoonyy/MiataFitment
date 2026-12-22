"""Shared tools for authoring door mirrors in Blender: lofts, finishes and the door mount.

Lengths are inches: X spans the car, +Y is forward, Z is up. A mirror is drawn for the
+X door and then mirrored to the other side.
"""
import math

import bmesh
import bpy
import numpy as np
from mathutils import Vector

AROUND = 40
SHARP_ANGLE_DEG = 38
GASKET_THICKNESS = .09
# How far the gasket reaches past the skin, so its edge never shows a gap.
GASKET_SINK = .03
# Height of the stock mirror's fixing holes.
MOUNT_Z = 3.85
DOOR_PROBE = .55


def finish(name, color, metallic, roughness):
    material = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    material.use_nodes = True
    shader = material.node_tree.nodes['Principled BSDF']
    shader.inputs['Base Color'].default_value = (*color, 1)
    shader.inputs['Metallic'].default_value = metallic
    shader.inputs['Roughness'].default_value = roughness
    return material


def mirror_materials(materials):
    return {
        **materials,
        'black': finish('Miata_Mirror_BlackPlastic', (.012, .012, .013), 0, .42),
        'polished': finish('Miata_Mirror_Chrome', (.78, .78, .8), 1, .09),
        'steel': finish('Miata_Mirror_Screw', (.35, .35, .36), 1, .35),
        'glass': bpy.data.materials['Miata_Mirror_Glass'],
    }


def ring(half_width, half_height, outer_power=2, inner_power=2):
    """A closed superellipse as (across, up) pairs; its two halves may differ in power."""
    angles = np.linspace(0, 2 * math.pi, AROUND, endpoint=False)
    across, up = np.cos(angles), np.sin(angles)
    power = np.where(across > 0, inner_power, outer_power)
    return np.stack([
        np.sign(across) * np.abs(across) ** (2 / power) * half_width,
        np.sign(up) * np.abs(up) ** (2 / power) * half_height,
    ], axis=1)


def eased(table, steps):
    """Catmull-Rom interpolation down the rows of a station table."""
    padded = np.vstack([2 * table[0] - table[1], table, 2 * table[-1] - table[-2]])
    rows = []
    for before, start, end, after in zip(padded, padded[1:], padded[2:], padded[3:]):
        for t in np.arange(steps) / steps:
            rows.append(.5 * (2 * start + (end - before) * t + (2 * before - 5 * start + 4 * end - after) * t ** 2
                              + (3 * start - before - 3 * end + after) * t ** 3))
    return np.array(rows + [table[-1]])


def loft(rings, cap_start=False, cap_end=False):
    """Points and faces through equal-length closed rings."""
    size = len(rings[0])
    faces = [
        (start + i, start + (i + 1) % size, start + size + (i + 1) % size, start + size + i)
        for start in range(0, size * (len(rings) - 1), size) for i in range(size)
    ]
    if cap_start:
        faces.append(tuple(range(size))[::-1])
    if cap_end:
        faces.append(tuple(range(size * (len(rings) - 1), size * len(rings))))
    return np.vstack(rings), faces


class NaDoor:
    """The NA's rounded door top, with feet over the stock mirror's fixing holes."""

    # How far a foot moves along the car from where it sits on an NA.
    foot_shift_y = 0

    def __init__(self, skin):
        self.skin = skin

    def seat(self, y):
        """The skin point under the middle of a foot, and the direction up the door there."""
        slope = self._point(y, MOUNT_Z + DOOR_PROBE) - self._point(y, MOUNT_Z - DOOR_PROBE)
        return np.array(self._point(y, MOUNT_Z)), np.array(slope) / np.linalg.norm(slope)

    def _point(self, y, z):
        hit, *_ = self.skin.ray_cast(Vector((60, y, z)), Vector((-1, 0, 0)), 60)
        return hit


class DoorMount:
    """Where a foot sits: places its points on the +X door, then mirrors them.

    u runs forward from half the foot's length behind center_y, v up the door, w out of it.
    """

    def __init__(self, side, door, center_y, foot_length=0):
        self.side = side
        self.door = door
        point, self.up = door.seat(center_y + door.foot_shift_y)
        self.out = np.cross((0, 1, 0), self.up)
        # A flat foot on a crowned door: its middle clears the skin by the whole gasket.
        self.origin = point + self.out * GASKET_THICKNESS - np.array((0, foot_length / 2, 0))

    def world(self, u, v, w):
        points = self.origin + np.outer(u, (0, 1, 0)) + np.outer(v, self.up) + np.outer(w, self.out)
        return points * (self.side, 1, 1)

    def on_skin(self, u, v):
        """Foot plan points dropped along the foot's normal onto the door."""
        points = self.world(u, v, np.full(len(u), 1.0)) * (self.side, 1, 1)
        inward = Vector(-self.out)
        dropped = [self.door.skin.ray_cast(Vector(point), inward, 4)[0] for point in points]
        return (np.array(dropped) - self.out * GASKET_SINK) * (self.side, 1, 1)


def add_part(name, collection, points, faces, material, facing=None):
    """A smooth mesh with creases kept sharp; open sheets are turned towards `facing`."""
    data = bpy.data.meshes.new(name)
    data.from_pydata(points.tolist(), [], faces)
    data.materials.append(material)
    bm = bmesh.new()
    bm.from_mesh(data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=.0005)
    bmesh.ops.dissolve_degenerate(bm, edges=bm.edges, dist=.0005)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    if facing is not None and sum(face.normal.dot(Vector(facing)) * face.calc_area() for face in bm.faces) < 0:
        bmesh.ops.reverse_faces(bm, faces=bm.faces)
    bmesh.ops.triangulate(bm, faces=[face for face in bm.faces if len(face.verts) > 4])
    bm.to_mesh(data)
    bm.free()
    data.polygons.foreach_set('use_smooth', [True] * len(data.polygons))
    data.set_sharp_from_angle(angle=math.radians(SHARP_ANGLE_DEG))
    obj = bpy.data.objects.new(name, data)
    collection.objects.link(obj)
    obj['fitted'] = True
    obj['authored'] = True


def join_parts(collection):
    """One mesh for the pair, so the app draws it once per material instead of once per piece."""
    pieces = list(collection.objects)
    pieces[0].name = pieces[0].data.name = collection.name
    with bpy.context.temp_override(active_object=pieces[0], object=pieces[0], selected_editable_objects=pieces):
        bpy.ops.object.join()
