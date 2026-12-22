"""Create six product inspired door mirrors for the NA.

blender -b --python-exit-code 1 --python scripts/build-na-mirrors.py -- build/mirrors

The Baby Turbo follows a published size sheet and the APR a published lens width. The other
sizes are read from product photos and photos of them on NA doors, scaled by the stock
fixing holes and door handle.

Every head is drawn in its own axes, in inches from the centre of its face: x runs
outboard, f forward and c up. One mirror is built for the +X door and copied to the other.
"""
import math
import sys
from pathlib import Path

import bpy
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from kit_panels import build_kit, reference  # noqa: E402
from mirror_parts import DoorMount, add_part, eased, finish, join_parts, loft, mirror_materials, ring  # noqa: E402

AROUND = 48
SHELL_STEPS = 16
LIMB_STEPS = 14
GLASS_RINGS = 3
GASKET_MARGIN = .05
# The heads turn towards the driver by this much.
HEAD_YAW_DEG = 14
SCREW_SIDES = 16
WEAVE_PIXELS = 32
WEAVE_TILE = .5


def rounded_box(half_width, half_height, power):
    """An outline function of its inset, in head axes (x, c)."""
    return lambda inset: ring(half_width - inset, half_height - inset, power, power)


def cut_disc(radius, cut_distance, cut_from_vertical_deg, sharpness=16):
    """A disc whose lower inboard edge is cut straight, parallel to the door."""
    angles = np.linspace(0, 2 * math.pi, AROUND, endpoint=False)
    down = math.radians(270 - cut_from_vertical_deg)

    def outline(inset):
        towards_cut = np.maximum(np.cos(angles - down), 1e-3)
        reach = ((radius - inset) ** -sharpness + ((cut_distance - inset) / towards_cut) ** -sharpness) ** (-1 / sharpness)
        return np.stack([np.cos(angles) * reach, np.sin(angles) * reach], axis=1)
    return outline


def disc(radius):
    angles = np.linspace(0, 2 * math.pi, AROUND, endpoint=False)
    return lambda inset: np.stack([np.cos(angles), np.sin(angles)], axis=1) * (radius - inset)


def lug_plate(lug_at, lug_radius, waist_at, waist_radius):
    """The outline of a diamond plate: straight edges around two end lugs and a wider middle."""
    angles = np.linspace(0, 2 * math.pi, AROUND, endpoint=False)
    normals = np.stack([np.cos(angles), np.sin(angles)], axis=1)
    centers = np.array([(lug_at, 0), (-lug_at, 0), (0, waist_at), (0, -waist_at)])
    radii = np.array([lug_radius, lug_radius, waist_radius, waist_radius])
    outermost = np.argmax(normals @ centers.T + radii, axis=1)
    return lambda inset: centers[outermost] + normals * (radii[outermost] - inset)[:, None]


class Pair:
    """Collects one mirror's parts in world inches and writes them for both doors."""

    def __init__(self, collection, materials, center_y, head_offset, yaw_deg=HEAD_YAW_DEG):
        self.collection = collection
        self.materials = materials
        self.mount = DoorMount(1, reference(['NA • Fixed shell']), center_y)
        self.center = self.mount.origin + np.array(head_offset)
        yaw = math.radians(yaw_deg)
        self.axes = np.array([(math.cos(yaw), -math.sin(yaw), 0), (math.sin(yaw), math.cos(yaw), 0), (0, 0, 1)])

    def head(self, x, f, c):
        columns = np.broadcast_arrays(np.asarray(x, float), np.asarray(f, float), np.asarray(c, float))
        return self.center + np.stack(np.atleast_1d(*columns), axis=-1) @ self.axes

    def add(self, name, shape, material, facing=None):
        points, faces = shape
        for side, letter in ((-1, 'L'), (1, 'R')):
            flip = np.array((side, 1, 1))
            add_part(f'{self.collection.name}_{letter}_{name}', self.collection, points * flip, faces,
                     self.materials[material], facing=None if facing is None else facing * flip)

    def face(self, outline, bead, cup, glass_inset, glass_f, bulge, glass='glass', bead_material='black'):
        """The rim bead, the cup behind it and a slightly domed glass. Steps are (inset, f)."""
        rearward = -self.axes[1]

        def steps(rows):
            return [self.head(outline(inset)[:, 0], f, outline(inset)[:, 1]) for inset, f in rows]

        self.add('Bead', loft(steps(bead)), bead_material, rearward)
        self.add('Cup', loft(steps(cup), cap_end=True), 'black', rearward)
        edge = outline(glass_inset)
        rings = [
            self.head(edge[:, 0] * share, glass_f - bulge * (1 - share ** 2), edge[:, 1] * share)
            for share in np.arange(GLASS_RINGS, 0, -1) / GLASS_RINGS
        ]
        points, faces = loft(rings)
        size, last = len(edge), len(edge) * (GLASS_RINGS - 1)
        tip = self.head(0, glass_f - bulge, 0)
        faces += [(len(points), last + (i + 1) % size, last + i) for i in range(size)]
        self.add('Glass', (np.vstack([points, tip]), faces), glass, rearward)

    def foot(self, outline, levels, material, gasket=True):
        """A flat foot from rings of (inset, height), over a gasket that follows the door."""
        def at(inset, w):
            u, v = outline(inset).T
            return self.mount.world(u, v, np.full(len(u), w))

        self.add('Foot', loft([at(*level) for level in levels], cap_start=True, cap_end=True), material)
        if gasket:
            u, v = outline(-GASKET_MARGIN).T
            self.add('Gasket', loft([self.mount.on_skin(u, v), at(-GASKET_MARGIN, -.02), at(0, .005)], cap_end=True),
                     'backing', self.mount.out)

    def limb(self, name, path, halves, material, power=2, around=24):
        """A tube along `path`; `halves` is (half length along the car, half thickness) per point."""
        tangents = np.gradient(path, axis=0)
        tangents /= np.linalg.norm(tangents, axis=1)[:, None]
        angles = np.linspace(0, 2 * math.pi, around, endpoint=False)
        across = np.sign(np.cos(angles)) * np.abs(np.cos(angles)) ** (2 / power)
        thick = np.sign(np.sin(angles)) * np.abs(np.sin(angles)) ** (2 / power)
        rings = []
        for center, tangent, (long_half, thin_half) in zip(path, tangents, halves):
            side = np.cross(tangent, (0, 1, 0))
            side /= np.linalg.norm(side)
            along = np.cross(side, tangent)
            rings.append(center + np.outer(across * long_half, along) + np.outer(thick * thin_half, side))
        self.add(name, loft(rings, cap_start=True, cap_end=True), material)

    def screw(self, name, u, v, w, radius):
        """A socket head screw standing on the foot."""
        angles = np.linspace(0, 2 * math.pi, SCREW_SIDES, endpoint=False)

        def at(size, height):
            return self.mount.world(u + np.cos(angles) * size, v + np.sin(angles) * size, np.full(SCREW_SIDES, height))

        self.add(name, loft([at(radius, w - .06), at(radius, w + .07), at(radius - .03, w + .1),
                             at(radius * .5, w + .1), at(radius * .5, w + .02)], cap_end=True), 'steel', self.mount.out)


def hermite(start, start_slope, end, end_slope, steps=LIMB_STEPS):
    t = np.linspace(0, 1, steps)[:, None]
    start, end = np.asarray(start, float), np.asarray(end, float)
    return ((2 * t ** 3 - 3 * t ** 2 + 1) * start + (t ** 3 - 2 * t ** 2 + t) * np.asarray(start_slope, float)
            + (3 * t ** 2 - 2 * t ** 3) * end + (t ** 3 - t ** 2) * np.asarray(end_slope, float))


def bullet(pair, outline, depth, power, fullness, start_f=0., drift=(0., 0.)):
    """Rings from the rim to a rounded nose; the nose drifts by `drift` in head axes."""
    edge = outline(0)
    rings = []
    for t in np.sin(np.linspace(0, math.pi / 2, SHELL_STEPS + 1))[:-1]:
        size = (1 - t ** power) ** fullness
        shift = 1 - size
        rings.append(pair.head(edge[:, 0] * size + drift[0] * shift, start_f + depth * t, edge[:, 1] * size + drift[1] * shift))
    rings.append(pair.head(edge[:, 0] * .02 + drift[0], start_f + depth, edge[:, 1] * .02 + drift[1]))
    return loft(rings, cap_end=True)


def build_m2_1028(collection, materials):
    """Gloss black bullet, its face cut flat along the door, on a flared pedestal."""
    cut, lean = 1.66, 27
    towards = np.array((math.sin(math.radians(lean)), 0, math.cos(math.radians(lean))))
    pair = Pair(collection, materials, 74.6, towards * (cut + 1.35) + (0, -1.9, 0))
    outline = cut_disc(2.45, cut, lean)
    drift = -1.1 * towards
    pair.add('Shell', bullet(pair, outline, 4.8, 1.75, .56, drift=(drift[0], drift[2])), 'gloss', pair.axes[1])
    pair.face(outline, [(0, 0), (.03, -.07), (.1, -.12), (.2, -.12), (.27, -.05)], [(.27, -.05), (.3, .22), (.7, .3)],
              .29, .12, .06, bead_material='gloss')
    top = pair.head(-towards[0] * 1.5, 1.75, -towards[2] * 1.5)[0]
    path = hermite(pair.mount.origin, pair.mount.out * 1.0, top, towards * 1.0)
    share = np.linspace(0, 1, len(path))
    flare = np.stack([.36 + 1.3 * (1 - share) ** 4, .33 + .24 * (1 - share) ** 4], axis=1)
    pair.limb('Pedestal', path, flare, 'gloss')
    pair.foot(rounded_box(1.95, .64, 2.3), [(0, 0), (0, .11), (.05, .16), (.4, .2)], 'gloss')
    for u in (-1.45, 1.45):
        pair.screw(f'Screw{u:+.0f}', u, 0, .17, .15)


def build_runabout(collection, materials):
    """Polished round bullet with blue glass on a cast oval foot."""
    pair = Pair(collection, materials, 74.8, (1.6, -1.25, 2.8))
    outline = disc(2.15)
    pair.add('Shell', bullet(pair, outline, 3.75, 2.25, .55), 'polished', pair.axes[1])
    pair.face(outline, [(0, 0), (.02, -.06), (.07, -.09), (.12, -.06)], [(.12, -.06), (.2, -.03), (.25, .06), (.6, .16)],
              .2, .05, .1, glass='blue', bead_material='polished')
    top = pair.head(-.35, 1.35, -1.85)[0]
    path = hermite(pair.mount.world([.15], [0], [.1])[0], pair.mount.out * 1.1, top, (.35, -.1, 1.1))
    share = np.linspace(0, 1, len(path))
    flare = np.stack([.42 + 1.0 * (1 - share) ** 3, .4 + .32 * (1 - share) ** 3], axis=1)
    pair.limb('Neck', path, flare, 'polished')
    pair.foot(rounded_box(2.05, .88, 2.1), [(0, 0), (0, .1), (.05, .17), (.2, .22), (.5, .24)], 'polished')
    for u in (-1.5, 1.5):
        pair.screw(f'Screw{u:+.0f}', u, 0, .2, .17)


def build_jass(collection, materials):
    """Round head with a separate rim band, a deep parabolic shell, a ball neck and a boat plate."""
    pair = Pair(collection, materials, 74.8, (1.6, -1.15, 3.05))
    band = disc(2.12)
    pair.add('Shell', bullet(pair, disc(2.02), 3.35, 1.7, .6, start_f=.62), 'powder', pair.axes[1])
    rows = [(0, 0), (-.02, .06), (-.02, .56), (.02, .62), (.12, .63)]
    pair.add('Band', loft([pair.head(band(inset)[:, 0], f, band(inset)[:, 1]) for inset, f in rows]), 'powder')
    pair.face(band, [(0, 0), (.04, -.05), (.12, -.07), (.2, -.03)], [(.2, -.03), (.23, .1), (.6, .2)],
              .22, .05, .1, bead_material='powder')
    screw_top = pair.head(0, .32, 2.1)[0]
    pair.limb('BandScrew', np.linspace(screw_top, screw_top + (0, 0, .16), 3), [(.1, .1)] * 3, 'powder', around=12)

    top = pair.head(-.3, 1.45, -1.68)[0]
    base = pair.mount.world([0], [0], [.12])[0]
    axis = (top - base) / np.linalg.norm(top - base)
    length = np.linalg.norm(top - base)
    # (distance along the neck, radius): a turned cone, the ball, then the socket under the shell.
    turned = eased(np.array([(0, .62), (.12, .6), (.34, .42), (.5, .33), (.6, .37), (.76, .47), (.92, .47), (1.06, .36),
                             (1.14, .38), (max(length, 1.3) + .1, .5)]), 2)
    pair.limb('Neck', base + np.outer(turned[:, 0], axis), np.repeat(turned[:, 1:], 2, axis=1), 'powder', around=24)
    pair.foot(rounded_box(1.98, .66, 1.75), [(0, 0), (0, .09), (.03, .12), (.3, .13)], 'powder')
    for u in (-1.45, 1.45):
        pair.screw(f'Screw{u:+.0f}', u, 0, .1, .13)


def build_corns(collection, materials):
    """Chrome rounded rectangle with a shallow pyramid back on a long blade arm."""
    pair = Pair(collection, materials, 75.4, (3.1, -4.6, 2.55))
    outline = rounded_box(2.92, 1.92, 3.5)
    # f, half width, half height, power: the rim band, then flat faces running in to the hub.
    back = eased(np.array([
        (0, 2.92, 1.92, 3.5), (.16, 2.94, 1.94, 3.5), (.32, 2.91, 1.91, 3.5), (.42, 2.76, 1.78, 3.5), (.75, 2.08, 1.36, 3.2),
        (1.1, 1.4, .97, 2.8), (1.4, .85, .66, 2.3), (1.55, .6, .56, 2.0), (1.75, .52, .52, 2.0), (2.05, .5, .5, 2.0),
        (2.12, .44, .44, 2.0),
    ]), 2)
    rings = [pair.head(points[:, 0], f, points[:, 1])
             for f, width, height, power in back for points in [ring(width, height, power, power)]]
    pair.add('Shell', loft(rings, cap_end=True), 'polished', pair.axes[1])
    pair.face(outline, [(0, 0), (.03, -.05), (.09, -.06), (.13, -.02)], [(.13, -.02), (.15, .06), (.6, .16)],
              .14, .02, .03, glass='blue', bead_material='polished')
    hub = pair.head(0, 1.85, 0)[0]
    # The blade stands on the door along its whole foot, then sweeps back and out to the hub.
    root = pair.mount.world([-.2], [0], [.02])[0]
    path = hermite(root, pair.mount.out * 2.4, hub, (1.6, -1.9, .9), 18)
    share = np.linspace(0, 1, len(path))
    halves = np.stack([.36 + 2.3 * (1 - share) ** 2.6, .3 + .1 * (1 - share) ** 2], axis=1)
    pair.limb('Arm', path, halves, 'polished', power=2.6, around=28)
    pair.foot(rounded_box(2.85, .47, 4), [(0, 0), (0, .1), (.06, .17), (.2, .2)], 'polished')
    pair.screw('ArmScrew', -1.35, 0, .28, .13)


def build_apr(collection, materials):
    """Carbon box with blue glass on a bent rod, over two stacked diamond plates."""
    materials = {**materials, 'carbon': carbon()}
    pair = Pair(collection, materials, 75.2, (4.1, -1.7, 4.15))
    half_width, half_height, power = 2.95, 1.7, 4.2
    outline = rounded_box(half_width, half_height, power)
    rings = []
    for t in np.sin(np.linspace(0, math.pi / 2, SHELL_STEPS + 1)):
        size = max(.02, (1 - t ** 2.7) ** .42)
        # Wide faces pull in less than they are deep, so the back stays a rounded box.
        points = ring(half_width - 1.25 * (1 - size), half_height * size, power - 1.4 * (1 - size), power - 1.4 * (1 - size))
        rings.append(pair.head(points[:, 0], 2.75 * t, points[:, 1]))
    pair.add('Shell', loft(rings, cap_end=True), 'carbon', pair.axes[1])
    weave(pair)
    pair.face(outline, [(0, 0), (.03, -.05), (.1, -.08), (.18, -.05)], [(.18, -.05), (.22, .04), (.6, .16)],
              .2, .02, .05, glass='blue')
    boss = pair.mount.world([0, 0], [0, 0], [.4, 1.0])
    pair.limb('Boss', np.linspace(boss[0], boss[1], 5), [(.44, .44), (.44, .44), (.42, .42), (.34, .34), (.24, .24)], 'black')
    under = pair.head(-.5, 1.15, -1.6)[0]
    path = hermite(boss[1] - pair.mount.out * .1, pair.mount.out * 2.2 + (1.6, 0, -.6), under, (-.3, 0, 2.6), 18)
    pair.limb('Rod', path, [(.17, .17)] * len(path), 'black', around=16)
    clamp = pair.head([-.5, -.5], [1.15, 1.15], [-1.95, -1.5])
    pair.limb('Clamp', np.linspace(clamp[0], clamp[1], 3), [(.36, .3)] * 3, 'black', power=4)
    pair.foot(lug_plate(1.55, .4, .22, .72), [(0, 0), (0, .2), (.03, .23), (.4, .23)], 'black')
    upper = lug_plate(.88, .3, .16, .58)
    rings = [pair.mount.world(*upper(inset).T, np.full(len(upper(inset)), w)) for inset, w in [(0, .2), (0, .42), (.03, .45), (.3, .45)]]
    pair.add('Plate', loft(rings, cap_end=True), 'black', pair.mount.out)
    for u, height in ((-1.6, .22), (1.6, .22), (-.88, .44), (.88, .44)):
        pair.screw(f'Screw{u:+.1f}', u, 0, height, .14)


def build_baby_turbo(collection, materials):
    """Matte black wedge on a ribbed boot; the boot stands on the front of a long slanted base."""
    pair = Pair(collection, materials, 74.2, (4.05, .15, 2.1), yaw_deg=8)
    outline = rounded_box(2.83, 1.74, 4.6)
    # Inner x, f, then outer x, f, half height and power: deep beside the boot, thin at the tip.
    body = eased(np.array([
        (-2.83, 0, 2.83, 0, 1.74, 4.6), (-2.87, .4, 2.87, .28, 1.77, 4.4), (-2.87, 1.0, 2.76, .66, 1.68, 4.0),
        (-2.82, 1.55, 2.4, 1.02, 1.48, 3.6), (-2.7, 1.98, 1.6, 1.5, 1.18, 3.2), (-2.45, 2.24, .3, 1.98, .8, 2.8),
        (-2.1, 2.36, -.8, 2.26, .4, 2.4), (-1.75, 2.4, -1.35, 2.38, .1, 2.0),
    ]), 3)
    rings = []
    for inner_x, inner_f, outer_x, outer_f, height, power in body:
        points = ring(1, height, power, power)
        blend = (points[:, 0] + 1) / 2
        rings.append(pair.head(inner_x + (outer_x - inner_x) * blend, inner_f + (outer_f - inner_f) * blend, points[:, 1]))
    pair.add('Shell', loft(rings, cap_end=True), 'matte', pair.axes[1])
    pair.face(outline, [(0, 0), (.04, -.07), (.12, -.1), (.2, -.06)], [(.2, -.06), (.23, .1), (.6, .2)],
              .22, .06, .02, bead_material='matte')

    neck = pair.head(-2.7, 1.12, 0)[0]
    # The base reaches 4 3/4 in along the car with the boot near its front end.
    boot_u = 1.35
    root = pair.mount.world([boot_u], [0], [.35])[0]
    path = hermite(root, pair.mount.out * 1.3, neck, (1.7, -.15, .1), 41)
    share = np.linspace(0, 1, len(path))
    ribs = .075 * np.cos((share - .42) * 2 * math.pi * 4 / .5) * (np.abs(share - .67) < .27)
    plain = np.interp(share, [0, .25, .42, 1], [.86, .8, .74, .8])
    pair.limb('Boot', path, np.stack([plain + ribs, plain * .92 + ribs], axis=1), 'matte', power=2.6, around=20)
    # Slanted block: tall under the boot, thin at the rear tip.
    rows = []
    for u, half, height in eased(np.array([
        (-2.37, .3, .22), (-2.3, .42, .3), (-1.6, .5, .42), (-.4, .6, .62), (.6, .7, .8), (1.6, .74, .86), (2.2, .7, .8), (2.37, .58, .62),
    ]), 2):
        profile = ring(half, 1, 5, 5)
        rows.append(pair.mount.world(np.full(len(profile), u), profile[:, 0], np.where(profile[:, 1] > 0, profile[:, 1] * height, 0)))
    pair.add('Base', loft(rows, cap_start=True, cap_end=True), 'matte')
    pair.foot(rounded_box(2.42, .74, 5), [(0, 0), (0, .09), (.03, .11)], 'matte')


def carbon():
    """A clear coated 2x2 twill, drawn small so the file stays light."""
    image = bpy.data.images.get('Miata_Carbon_Weave') or bpy.data.images.new('Miata_Carbon_Weave', WEAVE_PIXELS, WEAVE_PIXELS)
    tow = WEAVE_PIXELS // 4
    row, column = np.mgrid[0:WEAVE_PIXELS, 0:WEAVE_PIXELS]
    over = ((row // tow) + (column // tow)) % 4 < 2
    across = np.where(over, column % tow, row % tow) + .5
    sheen = .55 + .45 * np.sin(math.pi * across / tow)
    shade = np.where(over, .2, .09) * sheen
    image.pixels = np.dstack([shade, shade, shade * 1.03, np.ones_like(shade)]).ravel().tolist()
    image.pack()
    material = finish('Miata_Mirror_Carbon', (.02, .02, .021), 0, .32)
    shader = material.node_tree.nodes['Principled BSDF']
    shader.inputs['Coat Weight'].default_value = 1
    shader.inputs['Coat Roughness'].default_value = .05
    texture = material.node_tree.nodes.get('Weave') or material.node_tree.nodes.new('ShaderNodeTexImage')
    texture.name = 'Weave'
    texture.image = image
    material.node_tree.links.new(texture.outputs['Color'], shader.inputs['Base Color'])
    return material


def weave(pair):
    """Lay the twill over both shells: across the top and back, and wrapped at the two ends."""
    for obj in pair.collection.objects:
        if not obj.name.endswith('_Shell'):
            continue
        side = 1 if '_R_' in obj.name else -1
        layer = obj.data.uv_layers.new(name='UVMap')
        for polygon in obj.data.polygons:
            normal = pair.axes @ (np.array(polygon.normal) * (side, 1, 1))
            for loop in polygon.loop_indices:
                point = np.array(obj.data.vertices[obj.data.loops[loop].vertex_index].co) * (side, 1, 1)
                x, f, c = pair.axes @ (point - pair.center)
                is_end = abs(normal[0]) > .75
                layer.data[loop].uv = ((f if is_end else x) / WEAVE_TILE, (c if is_end else f - abs(c)) / WEAVE_TILE)


def na_mirror_materials(materials):
    blue = finish('Miata_Mirror_BlueGlass', (.045, .13, .28), .55, .06)
    gloss = finish('Miata_Mirror_GlossBlack', (.008, .008, .009), 0, .16)
    gloss.node_tree.nodes['Principled BSDF'].inputs['Coat Weight'].default_value = 1
    return {
        **mirror_materials(materials),
        'blue': blue,
        'gloss': gloss,
        'powder': finish('Miata_Mirror_PowderBlack', (.014, .014, .015), .1, .34),
        'matte': finish('Miata_Mirror_MatteBlack', (.022, .022, .023), 0, .62),
    }


PRODUCTS = [
    ('MirrorM21028', 'm2-1028', 'M2 1028 Inspired', build_m2_1028),
    ('MirrorRunaboutM2', 'runabout-m2', 'Runabout M2 Inspired', build_runabout),
    ('MirrorAPRGT3', 'apr-gt3', 'APR GT3 Inspired', build_apr),
    ('MirrorCornsV2', 'corns-v2', "Corn's V2 Inspired", build_corns),
    ('MirrorJassClassic', 'jass-classic', 'Jass Classic Inspired', build_jass),
    ('MirrorBabyTurbo', 'vitaloni-baby-turbo', 'Vitaloni Baby Turbo Inspired', build_baby_turbo),
]


def product_builder(build):
    def build_pair(collection, materials):
        build(collection, na_mirror_materials(materials))
        join_parts(collection)
    return build_pair


def main():
    for collection, value, label, build in PRODUCTS:
        build_kit({(collection, 'mirrors'): product_builder(build)}, value, label, 'build-na-mirrors.py')


main()
