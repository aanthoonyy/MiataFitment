"""Create the Vitaloni Californian inspired door mirrors for the NA.

blender -b --python-exit-code 1 --python scripts/build-vitaloni-mirrors.py -- build/vitaloni

Run scripts/split-na-stock-mirrors.py into the same folder first. The mirror is one closed
form: an oval bowl that turns inboard and narrows into its own arm, on a separate hinged
foot over a rubber gasket. Published sizes are the foot (93 x 31 mm, holes 66 mm apart), the
glass (5 x 3 in) and the rim (about 150 x 95 mm); the rest is read from product photos.

The housing is drawn in its own plan axes, in inches from the centre of its rim:
a runs inboard, f runs forward and c runs up.
"""
import math
import sys
from pathlib import Path

import bmesh
import bpy
import numpy as np
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from kit_panels import build_kit, reference  # noqa: E402

AROUND = 40
STEPS_PER_STATION = 3
SHARP_ANGLE_DEG = 38

# Stations from rim to arm end: outer and inner plan points (a, f), half height, and the
# superellipse powers of the outer and inner halves. The inner half squares up first, which
# gives the bowl its upright inboard wall; the height then drops quickly to the arm.
HOUSING = np.array([
    # outer a, f     inner a, f   height  outer, inner power
    (-3.00, 0.00,    3.00, 0.00,  1.90,   2.0, 2.0),
    (-2.80, 0.75,    3.05, 0.50,  1.92,   2.0, 2.1),
    (-2.28, 1.65,    3.10, 1.00,  1.88,   2.0, 2.3),
    (-1.35, 2.62,    3.14, 1.40,  1.74,   2.0, 2.6),
    (-0.20, 3.38,    3.16, 1.66,  1.57,   2.0, 3.0),
    (1.00, 3.90,     3.19, 1.84,  1.39,   2.0, 3.4),
    (1.95, 4.10,     3.23, 1.95,  1.20,   2.1, 3.8),
    (2.62, 4.13,     3.33, 2.01,  0.93,   2.5, 4.2),
    (3.12, 4.05,     3.58, 2.04,  0.66,   3.6, 4.6),
    (3.60, 3.94,     3.95, 2.08,  0.575,  4.8, 5.0),
    (4.30, 3.75,     4.50, 2.16,  0.57,   5.0, 5.0),
    (5.25, 3.42,     5.30, 2.27,  0.55,   5.0, 5.0),
])
RIM_HALF_WIDTH, RIM_HALF_HEIGHT = 3.0, 1.9
# (inset from the rim outline, forward): the bead, then the black cup that holds the glass.
RIM_BEAD = [(0, 0), (.03, -.08), (.1, -.13), (.18, -.12)]
GLASS_CUP = [(.18, -.12), (.25, -.03), (.29, .1), (.33, .68), (.8, .78)]
GLASS_HALF_WIDTH, GLASS_HALF_HEIGHT = 2.6, 1.52
GLASS_DEPTH, GLASS_BULGE = .37, .07
GLASS_RINGS = 3
# The glass tilts inside the cup until its edge has moved this far in or out.
GLASS_EDGE_TRAVEL = .32

# Foot axes: u forward from the rear tip, v up the door, w out of it.
FOOT_LENGTH = 3.66
FOOT_REAR_AT = np.array([4.34, .2])
FOOT_FORWARD = np.array([math.sin(math.radians(28.7)), math.cos(math.radians(28.7))])
FOOT_OUTWARD = np.array([-FOOT_FORWARD[1], FOOT_FORWARD[0]])
# u, half width, top height: a flat tail, a ramp up to the hinge, then the saddle the arm sits in.
FOOT = np.array([
    (.00, .10, .10), (.03, .22, .12), (.10, .33, .135), (.22, .42, .145), (.5, .49, .15), (.9, .53, .17),
    (1.3, .565, .27), (1.7, .59, .46), (2.0, .605, .64), (2.14, .61, .70), (2.2, .61, .66), (2.22, .61, .2),
    (2.7, .58, .2), (3.2, .47, .2), (3.45, .37, .18), (3.6, .2, .14), (3.66, .1, .1),
])
FOOT_EDGE = .08
FOOT_POWER = 5
HINGE_HEIGHT, HINGE_RADIUS = .52, .3
HINGE_LUG_U = (3.27, 3.52)
HINGE_BEVEL = .05
# The lug's foot runs this much further forward than its head.
HINGE_TOE = .1
HINGE_SCREW_RADIUS, HINGE_SLOT_HALF_WIDTH = .2, .03
FIXING_SCREW_U, FIXING_SCREW_RADIUS = .5, .15
GASKET_MARGIN, GASKET_THICKNESS = .05, .09
# How far the gasket reaches past the skin, so its edge never shows a gap.
GASKET_SINK = .03

# Over the stock mirror's fixing holes, directly below the belt moulding, where the NA
# owners' photos show the foot.
MOUNT_Y, MOUNT_Z = 75.0, 3.85
DOOR_PROBE = .55
# The door leans back about 50 degrees here; the hinge lets the arm down to this rise,
# read from a photo of an NA taken straight from the front.
ARM_RISE_DEG = 30.0
# Seated eye point of a left hand drive car, estimated from the shell.
DRIVER_EYE = Vector((-14.5, 50.0, 14.0))

VARIANTS = [
    ('VitaloniCalifornia', 'vitaloni-california', 'Vitaloni Californian Inspired', 'paint'),
    ('VitaloniCaliforniaBlack', 'vitaloni-california-black', 'Vitaloni Californian Black Inspired', 'black'),
    ('VitaloniCaliforniaChrome', 'vitaloni-california-chrome', 'Vitaloni Californian Chrome Inspired', 'polished'),
]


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


class Mount:
    """Where one mirror sits: places foot and housing points on the +X door, then mirrors them."""

    def __init__(self, side, door):
        self.side = side
        self.door = door
        point = self._skin(MOUNT_Z)
        slope = self._skin(MOUNT_Z + DOOR_PROBE) - self._skin(MOUNT_Z - DOOR_PROBE)
        self.up = np.array(slope) / np.linalg.norm(slope)
        self.out = np.cross((0, 1, 0), self.up)
        # A flat foot on a crowned door: its middle clears the skin by the whole gasket.
        self.origin = np.array(point) + self.out * GASKET_THICKNESS - np.array((0, FOOT_LENGTH / 2, 0))
        self.lean_rad = math.atan2(self.out[2], self.out[0]) - math.radians(ARM_RISE_DEG)

    def _skin(self, z):
        hit, *_ = self.door.ray_cast(Vector((60, MOUNT_Y, z)), Vector((-1, 0, 0)), 60)
        return hit

    def world(self, u, v, w):
        points = self.origin + np.outer(u, (0, 1, 0)) + np.outer(v, self.up) + np.outer(w, self.out)
        return points * (self.side, 1, 1)

    def on_skin(self, u, v):
        """Foot plan points dropped along the foot's normal onto the door."""
        points = self.world(u, v, np.full(len(u), 1.0)) * (self.side, 1, 1)
        inward = Vector(-self.out)
        dropped = [self.door.ray_cast(Vector(point), inward, 4)[0] for point in points]
        return (np.array(dropped) - self.out * GASKET_SINK) * (self.side, 1, 1)

    def housing(self, a, f, c):
        plan = np.stack([a, f], axis=1) - FOOT_REAR_AT
        u, w = plan @ FOOT_FORWARD, plan @ FOOT_OUTWARD - HINGE_HEIGHT
        cos, sin = math.cos(self.lean_rad), math.sin(self.lean_rad)
        return self.world(u, c * cos - w * sin, HINGE_HEIGHT + w * cos + c * sin)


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


def rim_ring(mount, inset, forward):
    outline = ring(RIM_HALF_WIDTH - inset, RIM_HALF_HEIGHT - inset)
    return mount.housing(outline[:, 0], np.full(AROUND, forward), outline[:, 1])


def housing_rings(mount):
    for outer_a, outer_f, inner_a, inner_f, half_height, *powers in eased(HOUSING, STEPS_PER_STATION):
        outline = ring(1, half_height, *powers)
        # +1 is the inboard end of the section, -1 the outboard end.
        blend = (outline[:, 0] + 1) / 2
        yield mount.housing(
            outer_a + (inner_a - outer_a) * blend, outer_f + (inner_f - outer_f) * blend, outline[:, 1])


def build_housing(name, collection, mount, finish_key, materials):
    # The bead's first ring is the housing's first ring.
    rings = [rim_ring(mount, *step) for step in RIM_BEAD[:0:-1]] + list(housing_rings(mount))
    add_part(name + '_Housing', collection, *loft(rings, cap_end=True), materials[finish_key],
             facing=mount.world([0], [0], [1])[0] - mount.world([0], [0], [0])[0])
    cup = [rim_ring(mount, *step) for step in GLASS_CUP]
    add_part(name + '_Cup', collection, *loft(cup, cap_end=True), materials['black'], facing=rearward(mount))


def rearward(mount):
    """The unit normal of the rim, out through the glass."""
    here, behind = mount.housing(np.zeros(2), np.array([0., -1.]), np.zeros(2))
    return behind - here


def glass_normal(center, across, up, outward):
    """The normal that shows the driver the road behind, as far as the glass can turn."""
    ideal = ((DRIVER_EYE - Vector(center)).normalized() + Vector((0, -1, 0))).normalized()
    slope_across, slope_up = (np.dot(ideal, axis) / np.dot(ideal, outward) for axis in (across, up))
    edge_travel = math.hypot(slope_across * GLASS_HALF_WIDTH, slope_up * GLASS_HALF_HEIGHT)
    share = min(1, GLASS_EDGE_TRAVEL / edge_travel)
    normal = outward + (across * slope_across + up * slope_up) * share
    return normal / np.linalg.norm(normal)


def build_glass(name, collection, mount, materials):
    axes = mount.housing(np.array([0., 1., 0.]), np.full(3, GLASS_DEPTH), np.array([0., 0., 1.]))
    center, across = axes[0], axes[1] - axes[0]
    normal = glass_normal(center, across, axes[2] - center, rearward(mount))
    across = across - normal * np.dot(across, normal)
    across /= np.linalg.norm(across)
    up = np.cross(normal, across)
    outline = ring(GLASS_HALF_WIDTH, GLASS_HALF_HEIGHT)
    rings = []
    for share in np.arange(1, GLASS_RINGS + 1) / GLASS_RINGS:
        flat = outline * share
        rings.append(center + np.outer(flat[:, 0], across) + np.outer(flat[:, 1], up)
                     + normal * GLASS_BULGE * (1 - share ** 2))
    points, faces = loft(rings)
    tip = len(points)
    faces += [(tip, i, (i + 1) % AROUND) for i in range(AROUND)]
    add_part(name + '_Glass', collection, np.vstack([points, center + normal * GLASS_BULGE]), faces,
             materials['glass'], facing=normal)


def build_foot(name, collection, mount, materials):
    angles = np.linspace(0, math.pi, 15)
    side = np.sign(np.cos(angles)) * np.abs(np.cos(angles)) ** (2 / FOOT_POWER)
    crown = np.sin(angles).clip(0) ** (2 / FOOT_POWER)
    rings = []
    for u, half_width, top in FOOT:
        v = np.concatenate([[half_width], side * half_width, [-half_width]])
        w = np.concatenate([[0], FOOT_EDGE + (top - FOOT_EDGE) * crown, [0]])
        rings.append(mount.world(np.full(len(v), u), v, w))
    add_part(name + '_Foot', collection, *loft(rings, cap_start=True, cap_end=True), materials['black'])


def build_hinge(name, collection, mount, materials):
    """The front lug, with the slotted screw the arm pivots on."""
    def lug(radius):
        arc = np.linspace(0, math.pi, 17)
        v = np.concatenate([[radius], np.cos(arc) * radius, [-radius]])
        w = np.concatenate([[.05], HINGE_HEIGHT + np.sin(arc) * radius, [.05]])
        return v, w

    start, end = HINGE_LUG_U
    rings = []
    for u, radius, toe in [(start, HINGE_RADIUS, 0), (end - HINGE_BEVEL, HINGE_RADIUS, HINGE_TOE),
                           (end, HINGE_RADIUS - HINGE_BEVEL, HINGE_TOE)]:
        v, w = lug(radius)
        rings.append(mount.world(u + toe * (1 - w / HINGE_HEIGHT).clip(0), v, w))
    add_part(name + '_Lug', collection, *loft(rings, cap_start=True, cap_end=True), materials['black'])

    arc = np.linspace(0, 2 * math.pi, 20, endpoint=False)
    head = [
        mount.world(np.full(len(arc), u), np.cos(arc) * radius, HINGE_HEIGHT + np.sin(arc) * radius)
        for u, radius in [(end - .01, HINGE_SCREW_RADIUS), (end + .04, HINGE_SCREW_RADIUS), (end + .06, HINGE_SCREW_RADIUS - .03)]
    ]
    add_part(name + '_Pivot', collection, *loft(head, cap_end=True), materials['steel'], facing=(0, 1, 0))
    reach, half = HINGE_SCREW_RADIUS - .04, HINGE_SLOT_HALF_WIDTH
    slot = mount.world(np.full(4, end + .064), np.array([-reach, reach, reach, -reach]),
                       HINGE_HEIGHT + np.array([-half, -half, half, half]))
    add_part(name + '_Slot', collection, slot, [(0, 1, 2, 3)], materials['backing'], facing=(0, 1, 0))


def build_fixing_screw(name, collection, mount, materials):
    arc = np.linspace(0, 2 * math.pi, 16, endpoint=False)
    top = np.interp(FIXING_SCREW_U, FOOT[:, 0], FOOT[:, 2])
    rings = [
        mount.world(FIXING_SCREW_U + np.cos(arc) * radius, np.sin(arc) * radius, np.full(len(arc), w))
        for w, radius in [(top - .02, FIXING_SCREW_RADIUS), (top + .02, FIXING_SCREW_RADIUS - .01), (top + .035, .08)]
    ]
    add_part(name + '_Screw', collection, *loft(rings, cap_end=True), materials['black'],
             facing=mount.world([0], [0], [1])[0] - mount.world([0], [0], [0])[0])


def build_gasket(name, collection, mount, materials):
    u = np.concatenate([FOOT[:, 0], FOOT[::-1, 0]])
    v = np.concatenate([FOOT[:, 1], -FOOT[::-1, 1]])
    middle = FOOT_LENGTH / 2
    wide_u, wide_v = middle + (u - middle) * (1 + GASKET_MARGIN / middle), v + np.sign(v) * GASKET_MARGIN
    rings = [
        mount.on_skin(wide_u, wide_v),
        mount.world(wide_u, wide_v, np.full(len(u), -.02)),
        mount.world(u, v, np.full(len(u), .005)),
    ]
    add_part(name + '_Gasket', collection, *loft(rings, cap_end=True), materials['backing'],
             facing=mount.world([0], [0], [1])[0] - mount.world([0], [0], [0])[0])


def mirrors_builder(finish_key):
    def build(collection, materials):
        materials = mirror_materials(materials)
        door = reference(['NA • Fixed shell'])
        for side, letter in ((-1, 'L'), (1, 'R')):
            name = f'{collection.name}_{letter}'
            mount = Mount(side, door)
            build_housing(name, collection, mount, finish_key, materials)
            build_glass(name, collection, mount, materials)
            build_foot(name, collection, mount, materials)
            build_hinge(name, collection, mount, materials)
            build_fixing_screw(name, collection, mount, materials)
            build_gasket(name, collection, mount, materials)
        join_parts(collection)
    return build


def main():
    for collection, value, label, finish_key in VARIANTS:
        build_kit({(collection, 'mirrors'): mirrors_builder(finish_key)}, value, label, 'build-vitaloni-mirrors.py')


main()
