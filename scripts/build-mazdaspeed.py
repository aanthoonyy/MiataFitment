"""Create a Mazdaspeed A-spec Aero Kit Type II inspired set on the NA stock surfaces.

blender -b --python-exit-code 1 --python scripts/build-mazdaspeed.py -- build/mazdaspeed

Shapes are read from Mazdaspeed's mid-1990s Japanese adverts and catalogue: front spoiler
9EP5 50 910, side skirts 9EP5 70 900 and high rear wing 9EP5 50 970. The set never had a
rear bumper, so the car keeps its stock one.
"""
import math
import sys
from pathlib import Path

import bmesh
import bpy
import numpy as np
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from kit_panels import (  # noqa: E402
    FRONT_ARCH, Edge, add_mesh, backing, build_kit, bumper_plan, clone_stock, gaussian_smooth, panel, reference,
    rocker_surface, rounded_loop, smoothstep, station_at, triangulate,
    arch_edges, resample,
)

# Heights, stations and offsets below are measured from the advert photo, by fitting its camera to
# the headlights, side marker and bumper line. Stations run along the bumper from the centre.
SPOILER_TOP_Z, SPOILER_BOTTOM_Z = -13.9, -20.45
# The upper edge follows the lower half of the stock mouth, as (station, z).
MOUTH_EDGE = [(16.4, -14.0), (15.6, -14.55), (14.2, -15.0), (11, -15.4), (7, -15.65), (3, -15.75)]
# How far the stock bumper has already tucked in at the seam, as (station, offset from its plan curve).
SEAM_TUCK = [(0, -1.75), (17, -1.75), (20, -1.92), (24, -2.16), (28, -2.0), (30, -1.76), (32, -1.47), (34, -1.17), (36, -.97), (38, -.81), (40, -.58)]
SPOILER_THICKNESS = .3
# From the seam the face drops straight, then hollows out into a thin lip under the stock nose.
SPOILER_FACE = [(-12, 0), (-15.5, 0), (-17.2, .03), (-18.2, .4), (-19.1, 1.05), (-19.9, 1.68), (-20.3, 1.8), (-22, 1.85)]
# Only this share of the lip's reach is left where it meets the wheel arch.
LIP_AT_ARCH = .22
# Below a crisp brow the face is let in, from the brake duct out to a flange beside the wheel.
BROW_INNER_Z, BROW_OUTER_Z = -14.55, -15.1
POCKET_DEPTH_DUCT, POCKET_DEPTH_FLANGE = .3, .62
FLANGE_TOP_S, FLANGE_LEAN = 37.2, .45
# Under the number plate the skin is dished back towards the mouth.
DISH_DEPTH, DISH_HALF_WIDTH = .9, 16.8
DUCT_S, DUCT_Z, DUCT_HALF_WIDTH, DUCT_HALF_HEIGHT = 22.25, -17.2, 2.05, .95
DUCT_DEPTH = 1.1
SPOILER_RETURN = 2.6
MOUTH_BACKING_OFFSET = -4.2
# Stock faces wholly behind and below these would hang out under the slimmer spoiler.
TAB_FRONT_Y, TAB_TOP_Z = 136.5, -16.6
# Ends the spoiler just inside the stock wheel arch, leaving room for its rolled edge.
ARCH_SETBACK = .3
FRONT_SPACING = (.32, .16)
# Mostly across the car at the wheel arches, so the deep return stays clear of the tyre.
SPOILER_EDGE = Edge(radius=.12, level=(1, .3, 0), clearance=.12)

# The skirt's upper edge: along the door's lower cut, dipping under the front fender, and
# sweeping up a narrow fin behind the door to just below the body crease. As (y, z).
SKIRT_FIN = [(39.2, -8.0), (40.7, -8.0), (41.8, -8.4), (43.1, -9.5), (45.0, -11.4), (47.0, -13.1), (49.2, -14.6), (51.6, -15.7)]
SKIRT_SILL_Z, SKIRT_FENDER_Z = -15.98, -16.9
# Nominal height of the sill face in sheet units; the real height varies along the car.
SKIRT_FACE = 5.2
# Below this height the skirt's wall stops following the rocker inwards.
WALL_Z = -16.6
# Sections measured along the car, rear to front: how far the upper edge stands off the body,
# how close the hollow below it comes, how far out the lower edge flares and how low it hangs.
SKIRT_STATIONS = [39, 44, 52, 72, 88, 98, 104.5]
SKIRT_STANDOFF = [.42, .5, .75, .9, 1.05, .8, .45]
SKIRT_HOLLOW = [.22, .22, .3, .36, .4, .32, .2]
SKIRT_LIP_X = [33.5, 32.95, 32.55, 32.45, 32.7, 33.2, 33.65]
SKIRT_BOTTOM_Z = [-21.35, -21.25, -21.15, -21.15, -21.35, -21.75, -21.95]
SKIRT_FIN_STANDOFF = .2
# Where the hollow is deepest, as a share of the way down the face.
SKIRT_WAIST = .42
# The upper edge is square: its level return is the narrow shelf the real part has.
SKIRT_EDGE = Edge(radius=.09, level=(1, 0, 0), clearance=.12)
SKIRT_RETURN = 4.2
SKIRT_SPACING = (.7, .2)
# How far the rolled ends pass the arch line, covering the stock panel's own edge.
SKIRT_ARCH_LAP = .08

TAIL_EDGE_Y, TAIL_CURVE = -3.7, .0095
BASE_HALF_WIDTH = 21.1
BASE_FRONT_REACH, BASE_OVERHANG, BASE_LIP_RISE = 4.6, .7, 1.0
# Uprights and blade are measured from two owner photos, from above the tail and from the side, by
# fitting each camera to the tail lights. The feet stand on the body just outside the lid.
UPRIGHT_X, UPRIGHT_THICKNESS = 21.65, 1.0
# Side profile of an upright as (y, z): its foot is let into the body along the lower edge, and
# behind that it sweeps up and back over the tail.
UPRIGHT_PROFILE = [(4.7, 5.6), (1.5, 4.75), (.5, 4.3), (-.4, 5.6), (-2.6, 8.3), (-3.6, 10.0), (-3.9, 13.0), (1.3, 13.0), (2.3, 9.6), (3.4, 7.2)]
# How far the foot of an upright curves in to meet the base.
UPRIGHT_TUCK = .3
BLADE_CENTER_Y, BLADE_CENTER_Z = -1.4, 11.75
BLADE_CHORD, BLADE_THICKNESS, BLADE_PITCH_DEG = 4.8, .55, 6


def front_curve(knots, softness):
    """A smooth offset(z) through (z, offset) knots; a smaller softness keeps a crisper line."""
    heights, offsets = np.array(sorted(knots)).T
    grid = np.arange(heights[0] - 2, heights[-1] + 2, .05)
    smooth = gaussian_smooth(np.interp(grid, heights, offsets), softness / .05, False)
    return lambda z: np.interp(z, grid, smooth)


def front_surface(plan, offset):
    """The stock front's plan curve moved outwards by offset(distance along the bumper, z)."""
    def surface(s, z):
        point, normal = plan(s)
        flat = point + normal * offset(np.abs(s), z)[:, None]
        return np.stack([-flat[:, 0], flat[:, 1], z], axis=1)
    return surface


def spoiler_offset():
    face = front_curve(SPOILER_FACE, .22)
    stations, tuck = np.array(SEAM_TUCK).T
    along = np.arange(0, 45, .1)
    seam = gaussian_smooth(np.interp(along, stations, tuck), 12, False)

    def offset(s, z):
        reach = 1 - (1 - LIP_AT_ARCH) * smoothstep((s - 29) / 10)
        brow_z = BROW_INNER_Z + (BROW_OUTER_Z - BROW_INNER_Z) * smoothstep((s - 20) / 16)
        flange_s = FLANGE_TOP_S + FLANGE_LEAN * (z - BROW_OUTER_Z)
        depth = POCKET_DEPTH_DUCT * smoothstep((s - 18.3) / 1.2)
        depth = depth + (POCKET_DEPTH_FLANGE - POCKET_DEPTH_DUCT) * smoothstep((s - 25) / 10)
        pocket = depth * smoothstep((brow_z - z) / .45) * smoothstep((z + 19.4) / 2) * smoothstep((flange_s - s) / 1.3)
        dish = DISH_DEPTH * smoothstep((DISH_HALF_WIDTH - s) / 2.4) * smoothstep((z + 19.6) / 3.4)
        return np.interp(s, along, seam) + SPOILER_THICKNESS + face(z) * reach - pocket - dish
    return offset


def spoiler_outline(plan):
    arch_z, arch_y = zip(*FRONT_ARCH)
    ends = [(station_at(plan, 1, np.interp(z, arch_z, arch_y) + ARCH_SETBACK), z) for z in np.linspace(SPOILER_BOTTOM_Z, SPOILER_TOP_Z, 24)]
    mirrored = [(-s, z) for s, z in reversed(MOUTH_EDGE)]
    return rounded_loop([*ends, (17.6, SPOILER_TOP_Z), *MOUTH_EDGE, *mirrored, (-17.6, SPOILER_TOP_Z),
                         *[(-s, z) for s, z in reversed(ends)]], .16)


def drop_hidden_tabs(collection):
    """Remove the stock bumper's lower rear tabs, which would show beneath the spoiler."""
    for obj in collection.objects:
        bm = bmesh.new()
        bm.from_mesh(obj.data)
        hidden = [face for face in bm.faces if all(v.co.y < TAB_FRONT_Y and v.co.z < TAB_TOP_Z for v in face.verts)]
        bmesh.ops.delete(bm, geom=hidden, context='FACES')
        bm.to_mesh(obj.data)
        bm.free()


def front_spoiler(collection, materials):
    clone_stock('bumper-front', collection)
    drop_hidden_tabs(collection)
    plan = bumper_plan('bumper-front', -9.5, 1, 132.5)
    surface = front_surface(plan, spoiler_offset())
    corners = [(-1, -1), (1, -1), (1, 1), (-1, 1)]
    ducts = {side: rounded_loop([(center + DUCT_HALF_WIDTH * i, DUCT_Z + DUCT_HALF_HEIGHT * j) for i, j in corners], .7, .2)
             for side, center in (('L', DUCT_S), ('R', -DUCT_S))}
    panel(collection.name + '_Spoiler', collection, surface, spoiler_outline(plan), list(ducts.values()),
          materials['paint'], SPOILER_RETURN, DUCT_DEPTH, FRONT_SPACING, SPOILER_EDGE)
    for side, opening in ducts.items():
        backing(f'{collection.name}_Duct{side}', collection, surface, opening * (1.0, 1), DUCT_DEPTH - .1, materials)
    # The stock grille opening is black behind the number plate.
    inside_mouth = front_surface(plan, lambda s, z: 0 * z + MOUTH_BACKING_OFFSET)
    mouth = rounded_loop([(-15.4, -16.8), (15.4, -16.8), (16, -12.7), (-16, -12.7)], .5)
    backing(collection.name + '_Mouth', collection, inside_mouth, mouth, 0, materials)


def eased(stations, values, softness=3.0):
    """A smooth curve along the car through values measured at stations (y, rising)."""
    ys = np.arange(stations[0] - 15, stations[-1] + 15, .25)
    smooth = gaussian_smooth(np.interp(ys, stations, values), softness / .25, False)
    return lambda y: np.interp(y, ys, smooth)


def body_side(rocker, y, z):
    """The body side, carried on straight down where the rocker starts to tuck under."""
    drop = z - WALL_Z
    return rocker(y, WALL_Z + (drop + np.sqrt(drop * drop + .25)) / 2)


def flowing(points, softness):
    """Hand-measured (y, z) points as one smooth curve."""
    return gaussian_smooth(resample(np.array(points, dtype=float), .1), softness / .1, False)


def skirt_heights():
    """The sill line and lower edge, as heights along the car."""
    bottom = eased(SKIRT_STATIONS, SKIRT_BOTTOM_Z)
    return lambda y: SKIRT_SILL_Z + (SKIRT_FENDER_Z - SKIRT_SILL_Z) * smoothstep((y - 97.5) / 3.8), bottom


def skirt_skin():
    """The outer face as x(y, v): v is height above the sill line, or share of the face below it."""
    rocker = rocker_surface()
    sill, bottom = skirt_heights()
    standoff, hollow = eased(SKIRT_STATIONS, SKIRT_STANDOFF), eased(SKIRT_STATIONS, SKIRT_HOLLOW)
    lip = eased(SKIRT_STATIONS, SKIRT_LIP_X)

    def skin(y, v):
        z = np.where(v > 0, sill(y) + v, sill(y) + (sill(y) - bottom(y)) * v / SKIRT_FACE)
        rise = smoothstep(v / 7)
        body = body_side(rocker, y, z)
        fin = body + standoff(y) * (1 - rise) + SKIRT_FIN_STANDOFF * rise
        # One continuous hollow falls in from the upper edge, then flares out to the lower one.
        down = np.maximum(-v / SKIRT_FACE, 0)
        fall = 1 - smoothstep(down / SKIRT_WAIST)
        flare = np.maximum((down - SKIRT_WAIST) / (1 - SKIRT_WAIST), 0) ** 2
        waist = body + hollow(y)
        face = waist + (standoff(y) - hollow(y)) * fall + (lip(y) - waist) * flare
        return np.where(v > 0, fin, face), z

    return skin


def skirt_outline():
    """The skirt's edge in (y, v), ending along both wheel arches."""
    rear, front = arch_edges()
    sill, bottom = skirt_heights()
    inset = SKIRT_EDGE.radius - SKIRT_ARCH_LAP
    fin_top = SKIRT_FIN[0][1]

    def sheet(y, z):
        height = z - sill(y)
        return (y, height if height > 0 else height * SKIRT_FACE / (sill(y) - bottom(y)))

    lower = [(y, bottom(y)) for y in np.linspace(rear(-20) + inset, front(-20) - inset, 50)]
    front_end = [(front(z) - inset, z) for z in np.linspace(-21, SKIRT_FENDER_Z, 14)]
    along_sill = [(y, sill(y)) for y in np.linspace(front(SKIRT_FENDER_Z) - inset - .4, 53, 60)]
    rear_end = flowing([(rear(z) + inset, z) for z in np.linspace(fin_top, -21, 27)], 1)
    corners = [*lower, *front_end, *along_sill, *flowing(SKIRT_FIN, .6)[:5:-1], *rear_end]
    return rounded_loop([sheet(y, z) for y, z in corners], .1, .25)


def skirts(collection, materials):
    clone_stock('skirts', collection)
    skin, outline = skirt_skin(), skirt_outline()

    def right(y, v):
        x, z = skin(y, v)
        return np.stack([x, y, z], axis=1)

    def left(y, v):
        return right(-y, v) * (-1, 1, 1)

    mirrored = (outline * (-1, 1))[::-1]
    for side, surface, loop in (('R', right, outline), ('L', left, mirrored)):
        panel(f'{collection.name}_Skirt{side}', collection, surface, loop, [], materials['paint'],
              SKIRT_RETURN, spacing=SKIRT_SPACING, edge=SKIRT_EDGE)


def tail_edge(x):
    """Where the trunk lid turns down into the tail."""
    return TAIL_EDGE_Y + TAIL_CURVE * np.square(x)


def trunk_heights():
    """The trunk lid's height z(x, y), carried straight on past its rear edge."""
    shell = reference(['NA • Fixed shell'])
    xs, ahead = np.arange(0, 24.01, .5), np.arange(1.6, 8.01, .4)
    heights = np.array([[shell.ray_cast(Vector((x, tail_edge(x) + d, 30)), Vector((0, 0, -1)))[0].z for d in ahead] for x in xs])
    # Take the seams either side out by keeping the higher neighbour, then smooth.
    highest = np.max([np.roll(np.pad(heights, ((2, 2), (0, 0)), 'edge'), k, axis=0)[2:-2] for k in (-2, -1, 0, 1, 2)], axis=0)
    line = np.array([np.polyfit(ahead, row, 1) for row in highest])
    line = gaussian_smooth(line, 2.5, False)

    def height(x, y):
        slope, crown = (np.interp(np.abs(x), xs, line[:, i]) for i in (0, 1))
        return crown + slope * (y - tail_edge(x))
    return height


def wing_base(collection, material):
    trunk = trunk_heights()

    def surface(x, y):
        # Flush with the lid at the front, sweeping up to a lip over the tail.
        behind = 1 - (y - tail_edge(x) + BASE_OVERHANG) / (BASE_FRONT_REACH + BASE_OVERHANG)
        sweep = np.clip(behind, 0, 1.2) ** 2
        return np.stack([x, y, trunk(x, y) + .12 + BASE_LIP_RISE * sweep], axis=1)

    across = np.linspace(-BASE_HALF_WIDTH, BASE_HALF_WIDTH, 60)
    rear = list(zip(across, tail_edge(across) - BASE_OVERHANG))
    front = list(zip(across, tail_edge(across) + BASE_FRONT_REACH))
    # Vertical returns, so the strip closes down onto the lid.
    panel(collection.name + '_Base', collection, surface, rounded_loop(rear + front[::-1], .25), [], material,
          1.7, spacing=(.8, .3), edge=Edge(radius=.2, level=(0, 0, 1)))


def loft(name, collection, sections, place, material, capped=True):
    """A closed skin through (offset, counter-clockwise (y, z) loop) sections, running along +X.

    `place(offset, loop)` puts a section in space; the same call shapes the flat ends.
    """
    rings = np.array([place(offset, loop) for offset, loop in sections])
    count, size = rings.shape[:2]
    around = np.roll(rings, -1, axis=1) - np.roll(rings, 1, axis=1)
    normals = np.cross(around, np.gradient(rings, axis=0))
    normals /= np.linalg.norm(normals, axis=2, keepdims=True)
    faces = [(i * size + j, i * size + (j + 1) % size, (i + 1) * size + (j + 1) % size, (i + 1) * size + j)
             for i in range(count - 1) for j in range(size)]
    add_mesh(name, collection, rings.reshape(-1, 3), normals.reshape(-1, 3), faces, material)
    if not capped:
        return
    for label, facing, (offset, loop) in (('R', -1, sections[0]), ('L', 1, sections[-1])):
        points, triangles = triangulate(loop, [], (.8, .5), .3)
        rise = (place(offset, points + (0, .02)) - place(offset, points - (0, .02))) / .04
        flat = np.column_stack([rise[:, 2], np.zeros(len(points)), -rise[:, 0]]) * facing
        flat /= np.linalg.norm(flat, axis=1, keepdims=True)
        add_mesh(f'{name}_End{label}', collection, place(offset, points), flat,
                 triangles if facing > 0 else triangles[:, ::-1], material)


def inset(loop, distance):
    tangent = np.roll(loop, -1, axis=0) - np.roll(loop, 1, axis=0)
    tangent /= np.linalg.norm(tangent, axis=1, keepdims=True)
    return loop - np.stack([tangent[:, 1], -tangent[:, 0]], axis=1) * distance


def upright(name, collection, side, material):
    profile = rounded_loop(UPRIGHT_PROFILE, .5, .25)
    half, radius = UPRIGHT_THICKNESS / 2, .22
    angles = np.radians([0, 22.5, 45, 67.5, 90])
    edge = [(-half + radius * (1 - math.cos(a)), radius * (1 - math.sin(a))) for a in angles]
    edge += [(-offset, trim) for offset, trim in edge[::-1]]

    def place(offset, loop):
        heights = loop[:, 1]
        lean = UPRIGHT_TUCK * (1 - smoothstep((heights - 4.6) / 3.2)) - .2 * smoothstep((heights - 7) / 4.5)
        return np.column_stack([side * (UPRIGHT_X - lean) + offset, loop])

    loft(name, collection, [(offset, inset(profile, trim)) for offset, trim in edge], place, material)


def blade_profile():
    """A thin inverted aerofoil: flat on top, bellied underneath."""
    t = (1 - np.cos(np.linspace(0, math.pi, 28))) / 2
    thickness = BLADE_THICKNESS * (2.6 * np.sqrt(t) * (1 - t) + .16 * (1 - t) + .1)
    upper = np.column_stack([t * BLADE_CHORD, .25 * thickness - .12 * np.sin(math.pi * t)])
    lower = np.column_stack([t * BLADE_CHORD, -.75 * thickness - .12 * np.sin(math.pi * t)])
    # From the leading edge at the front (+Y) back over the tail.
    loop = np.vstack([upper, lower[::-1]]) * (-1, 1) + (BLADE_CHORD / 2, 0)
    pitch = math.radians(BLADE_PITCH_DEG)
    turn = np.array([[math.cos(pitch), -math.sin(pitch)], [math.sin(pitch), math.cos(pitch)]])
    return rounded_loop(loop @ turn + (BLADE_CENTER_Y, BLADE_CENTER_Z), .05, .16)


def aluminium():
    """The blade was bare aluminium between painted FRP uprights."""
    material = bpy.data.materials.get('Miata_Trim_Aluminium') or bpy.data.materials.new('Miata_Trim_Aluminium')
    material.use_nodes = True
    shader = material.node_tree.nodes['Principled BSDF']
    shader.inputs['Base Color'].default_value = (.72, .73, .74, 1)
    shader.inputs['Metallic'].default_value = 1
    shader.inputs['Roughness'].default_value = .32
    return material


def rear_wing(collection, materials):
    wing_base(collection, materials['paint'])
    for name, side in (('R', 1), ('L', -1)):
        upright(f'{collection.name}_Upright{name}', collection, side, materials['paint'])
    profile = blade_profile()
    sections = [(x, profile) for x in np.linspace(-UPRIGHT_X, UPRIGHT_X, 12)]
    # Its ends are buried in the uprights, so they need no caps.
    loft(collection.name + '_Blade', collection, sections,
         lambda x, loop: np.column_stack([np.full(len(loop), x), loop]), aluminium(), capped=False)


KIT = {
    ('MazdaspeedFront', 'bumper-front'): front_spoiler,
    ('MazdaspeedSkirts', 'skirts'): skirts,
    ('MazdaspeedWing', 'wing'): rear_wing,
}
build_kit(KIT, 'mazdaspeed-type-2', 'Mazdaspeed A-Spec Type II Inspired', 'scripts/build-mazdaspeed.py')
