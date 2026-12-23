"""Create a photo-inspired W-Type kit on the NA stock mounting surfaces.

blender -b --python scripts/build-wings-west.py -- build/wings-west
"""
import math
import sys
from collections import Counter
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from kit_panels import (  # noqa: E402
    BACKING_DEPTH, FRONT_ARCH, FRONT_TOP_Z, REAR_ARCH, REAR_TOP_Z, Edge, build_kit, bumper_plan, clone_stock,
    gaussian_smooth, grille, panel, rounded_loop, smoothstep, station_at, sunk, trapezoid,
    valance_outline,
)
from skirt_panels import BODY_LINE, DOOR_SILL, SEAT, add_skirts, end_panel, line, lower_of, ramp, rises_to, scooped, section, upper_of  # noqa: E402

# The rear face as (z, offset from the stock plan curve): it rolls under with the stock bumper, then
# turns out to a thin lip that stays inside the moulding above it.
REAR_FACE = [(-5, 0), (-8, 0), (-9.5, -.05), (-11.4, -.4), (-13.2, -1.2), (-14.8, -2.1), (-15.9, -2.45), (-16.8, -2.2), (-17.6, -1.8), (-18.2, -1.75), (-20, -2.3)]
# Beside the wheel the stock side is flatter, so only this share of that shape is left.
REAR_SHAPE_AT_ARCH = .7
REAR_SPACING = (.8, .3)
REAR_BOTTOM_Z, REAR_END_BOTTOM_Z = -18.75, -18.55

# Heights, stations and offsets are measured from Wings West's own photo of the front lip, by fitting
# its camera to the headlights, side marker and bumper line. Stations run along the bumper.
FRONT_BOTTOM_Z, FRONT_END_BOTTOM_Z = -19.6, -18.85
FRONT_SPACING = (.38, .19)
FRONT_EDGE = Edge(radius=.14, clearance=.12)
# The face as (z, offset from the stock plan curve): it tucks in below the nose, then turns out to a
# low lip that stops short of the nose above it.
FRONT_FACE = [(-7, .05), (-10, .05), (-11.4, -.12), (-12.8, -.6), (-14.3, -1.15), (-15.6, -1.6), (-16.6, -1.55), (-17.6, -.95), (-18.5, -.5), (-19, -.5), (-20, -.9), (-22, -1.6)]
# Beside the wheel only this share of that shape is left.
FACE_SHAPE_AT_ARCH = .5
FRONT_MOUTH = [(-14.9, -11.95), (0, -11.65), (14.9, -11.95), (14.6, -14.4), (13.1, -16.5), (10.8, -17.0), (4.5, -17.4), (-4.5, -17.4), (-10.8, -17.0), (-13.1, -16.5), (-14.6, -14.4)]
# A wedge-shaped pocket beside the mouth slants back to a mesh opening in its outer half.
DUCT_POCKET = [(15.3, -12.3), (22.0, -12.1), (24.1, -13.2), (23.9, -14.9), (22.4, -16.1), (14.4, -16.9)]
DUCT_POCKET_DEPTH = 1.5
# The mesh opening's inner side leans outwards as it drops, as (z, station), to its lower edge.
DUCT_MESH_SIDE, DUCT_MESH_LOW_Z = [(-15.2, 19.3), (-12.1, 17.2)], -15.15
# The crease where the pocket's sides meet, rounded over this share of the depth. The sheet's rows
# climb with the crease; level rows would cross it and turn it into a row of teeth.
DUCT_CREASE = .1
DUCT_CREASE_CLIMB = (DUCT_MESH_SIDE[0][0] - DUCT_POCKET[-1][1]) / (DUCT_MESH_SIDE[0][1] - DUCT_POCKET[-1][0])
DUCT_POCKET_SPACING = (.2, .12)
# How far the mesh and its backing carry on behind the pocket's floor and the bumper skin, so
# there is no looking past them from above or from the side.
DUCT_MESH_OVERLAP = 1.4

SKIRT_REAR_Y = 42.0
SKIRT_LENGTH = 60.0
SKIRT_SILL_Z = -16.6
SKIRT_BOTTOM_Z = -20.0

# Side skirt: tall panels at both wheels and, under the door, one broad slope falling
# from the sill to a thin lower lip. X values are distances from the centreline.
SKIRT_BOTTOM_Z, SKIRT_LIP_Z = -19.8, -19.3
SKIRT_REAR_X, SKIRT_FRONT_X = 33.6, 33.5
# The slope is cut off by straight diagonals from the door's lower corners down to these.
SLOPE_TIPS = (41.5, 98.8)
# Beside the front wheel the panel turns in along the arch.
FOLD_WIDTH, FOLD_DEPTH = 3.0, 1.2
# The wall behind the skirt's rear end leans out over the stock arch by this much at its hidden edge.
# Running straight in, it lies within a hair of the stock wall and the two show through each other.
ARCH_WALL_LEAN = .2


def face_curve(knots, softness):
    """A smooth offset(z) through (z, offset) knots; a smaller softness keeps a crisper line."""
    heights, offsets = np.array(sorted(knots)).T
    grid = np.arange(heights[0] - 2, heights[-1] + 2, .05)
    smooth = gaussian_smooth(np.interp(grid, heights, offsets), softness / .05, False)
    return lambda z: np.interp(z, grid, smooth)


def bumper_surface(plan, offset, forward=1):
    """A stock bumper's plan curve moved outwards by offset(distance along the bumper, z)."""
    def surface(s, z):
        point, normal = plan(s)
        flat = point + normal * offset(np.abs(s), z)[:, None]
        # Run right to left at the front so both ends of the car face outwards.
        return np.stack([flat[:, 0] * -forward, flat[:, 1], z], axis=1)
    return surface


def front_offset(s, z, face=face_curve(FRONT_FACE, .3)):
    return face(z) * (1 - (1 - FACE_SHAPE_AT_ARCH) * smoothstep((s - 27) / 13))


def pocket_offset(s, z):
    """The pocket's painted sides, sloping in from its inner and lower edges to the mesh."""
    corners = np.array(DUCT_POCKET)
    inner_s = np.interp(z, corners[[5, 0], 1], corners[[5, 0], 0])
    # Level past the lower corner, so the floor meets the opening's end wall at a clear angle.
    low_z = np.interp(s, corners[[5, 4], 0], corners[[5, 4], 1])
    mesh_s = np.interp(z, *np.array(DUCT_MESH_SIDE).T)
    from_side = (s - inner_s) / (mesh_s - inner_s)
    from_below = (z - low_z) / (DUCT_MESH_LOW_Z - low_z)
    return front_offset(s, z) - .06 - DUCT_POCKET_DEPTH * np.clip(lower_of(from_side, from_below, DUCT_CREASE), 0, 1.1)


def climbing(surface):
    """The same surface on a sheet whose rows run level with the pocket's crease."""
    return lambda s, row: surface(s, row + DUCT_CREASE_CLIMB * np.abs(s))


def duct_pocket(name, collection, plan, side, materials):
    (low_z, low_s), (top_z, top_s) = DUCT_MESH_SIDE
    # Its hidden edges run on a little behind the bumper skin.
    painted = [(15.1, top_z), (top_s, top_z), (low_s, low_z), (24.5, DUCT_MESH_LOW_Z), (22.9, -16.6), (14.2, -17.1)]
    mesh_low_z, mesh_end_s = low_z - DUCT_MESH_OVERLAP, 24.6 + DUCT_MESH_OVERLAP
    mesh = [(top_s - .5, top_z + .2), (low_s - .5, mesh_low_z), (mesh_end_s, mesh_low_z), (mesh_end_s, top_z + .2)]
    painted, mesh = (rounded_loop([(side * s, z) for s, z in loop], .08) for loop in (painted, mesh))
    painted[:, 1] -= DUCT_CREASE_CLIMB * np.abs(painted[:, 0])
    panel(f'{collection.name}_{name}Pocket', collection, climbing(bumper_surface(plan, pocket_offset)), painted, [],
          materials['paint'], .3, spacing=DUCT_POCKET_SPACING, edge=Edge(radius=.05, clearance=.12))
    behind = bumper_surface(plan, lambda s, z: front_offset(s, z) - DUCT_POCKET_DEPTH + .7)
    grille(f'{collection.name}_{name}', collection, behind, mesh, materials)


def rear_offset(s, z, face=face_curve(REAR_FACE, .3)):
    return face(z) * (1 - (1 - REAR_SHAPE_AT_ARCH) * smoothstep((s - 24) / 13))


def side_markers(collection, plan, surface, center_y, center_z, material, softness=.4):
    """Marker lenses shaped to the valance, at the stock marker positions."""
    station = station_at(plan, 1, center_y)
    for side, center in (('A', station), ('B', -station)):
        lens = trapezoid((center, center_z), 2.9, 2.9, .8, softness)
        panel(f'{collection.name}_Marker{side}', collection, sunk(surface, -.18), lens, [], material, .2)


def front_bumper(collection, materials):
    clone_stock('bumper-front', collection, FRONT_TOP_Z)
    # The stock amber lenses lean in with the stock skin and would sink into this one.
    for obj in [obj for obj in collection.objects if 'Lamp_Amber' in obj.name]:
        bpy.data.objects.remove(obj, do_unlink=True)
    plan = bumper_plan('bumper-front', -9.5, 1, 132.5)
    surface = bumper_surface(plan, front_offset)
    openings = [
        rounded_loop(FRONT_MOUTH, .4),
        rounded_loop(DUCT_POCKET, .5),
        rounded_loop([(-s, z) for s, z in DUCT_POCKET[::-1]], .5),
    ]
    reach = station_at(plan, 1, FRONT_ARCH[0][1])
    bottom = [(s, FRONT_BOTTOM_Z + (FRONT_END_BOTTOM_Z - FRONT_BOTTOM_Z) * smoothstep((abs(s) - 6) / 28))
              for s in np.linspace(1 - reach, reach - 1, 60)]
    outline = valance_outline(plan, FRONT_TOP_Z, FRONT_END_BOTTOM_Z, FRONT_ARCH, bottom)
    panel(collection.name + '_LowerValance', collection, surface, outline, openings, materials['paint'], 1.2, BACKING_DEPTH, FRONT_SPACING, FRONT_EDGE)
    grille(collection.name + '_Center', collection, surface, openings[0], materials)
    for name, side in (('DuctL', 1), ('DuctR', -1)):
        duct_pocket(name, collection, plan, side, materials)
    side_markers(collection, plan, surface, 138.0, -10.1, materials['amber'], .75)


def rear_bumper(collection, materials):
    clone_stock('bumper-rear', collection, REAR_TOP_Z)
    plan = bumper_plan('bumper-rear', -7.5, -1, 13.0)
    surface = bumper_surface(plan, rear_offset, -1)
    exhaust = station_at(plan, 0, 18)
    angles = np.linspace(math.pi, 0, 25)
    notch = [(exhaust + 2.8 * math.cos(a), REAR_BOTTOM_Z + 2.7 * math.sin(a)) for a in angles]
    reach = station_at(plan, 1, REAR_ARCH[0][1])
    ends = [(s, REAR_BOTTOM_Z + (REAR_END_BOTTOM_Z - REAR_BOTTOM_Z) * smoothstep((s - 23) / 14)) for s in np.linspace(23, reach - 1, 16)]
    left = [(-s, z) for s, z in ends[::-1]]
    outline = valance_outline(plan, REAR_TOP_Z, REAR_END_BOTTOM_Z, REAR_ARCH, [*left, *notch, *ends])
    panel(collection.name + '_LowerValance', collection, surface, outline, [], materials['paint'], 2.4,
          spacing=REAR_SPACING, edge=FRONT_EDGE)
    side_markers(collection, plan, surface, 7.5, -9.6, materials['tail'])


def skirt_bottom(y):
    return SKIRT_BOTTOM_Z + 0 * np.asarray(y, dtype=float)


def skirt_shape(y, z, body, arches):
    bottom, sill = skirt_bottom(y), line(DOOR_SILL, y)
    bottom_x = SKIRT_REAR_X + (SKIRT_FRONT_X - SKIRT_REAR_X) * smoothstep((y - 45) / 52)
    panel_x = end_panel(y, z, body, bottom, bottom_x)
    lip_x = end_panel(y, SKIRT_LIP_Z, body, bottom, bottom_x)
    sill_x = body(y, sill) + SEAT
    slope = section(z, [(sill, sill_x), (SKIRT_LIP_Z + 0 * y, lip_x), (bottom, bottom_x)], (.15,))
    skin = scooped(y, z, body, panel_x, slope, rises_to(SLOPE_TIPS, lip_x - sill_x), crease=.22)
    down = smoothstep((line(BODY_LINE, y) - z) / 9)
    width = FOLD_WIDTH * (.3 + .7 * down)
    fold = FOLD_DEPTH * down / width * ramp(y - arches[1](z) + width, .6)
    return upper_of(skin - fold, body(y, z) + SEAT, .1)


def lean_over_arch(skirt):
    """Tip the wall beside the rear wheel out over the stock arch, so it covers it."""
    mesh = skirt.data
    uses = Counter(key for face in mesh.polygons for key in face.edge_keys)
    hidden_edge = {vertex for key, count in uses.items() if count == 1 for vertex in key}
    facing_y = {loop.vertex_index: mesh.corner_normals[loop.index].vector.y for loop in mesh.loops}
    for index in hidden_edge:
        position = mesh.vertices[index].co
        # The wall along the door's front shut line faces the same way and has to stay put.
        if position.y < DOOR_SILL[0][0]:
            position.y += ARCH_WALL_LEAN * min(facing_y[index], 0)


def skirts(collection, materials):
    clone_stock('skirts', collection)
    add_skirts(collection, materials, skirt_shape, skirt_bottom)
    for side in 'LR':
        lean_over_arch(bpy.data.objects[f'{collection.name}_Skirt{side}'])


def render_previews(output):
    scene = bpy.context.scene
    camera = scene.camera
    scene.display.shading.color_type = 'SINGLE'
    scene.display.shading.single_color = (.5, .5, .5)
    scene.render.resolution_x, scene.render.resolution_y = 1200, 850
    for name, position, target, scale in [
        ('front', (130, 225, 65), (0, 120, -6), 100),
        ('rear', (125, -100, 45), (0, 10, -6), 100),
        ('side', (180, 70, 20), (0, 72, -5), 170),
    ]:
        camera.location = position
        camera.rotation_euler = (Vector(target) - camera.location).to_track_quat('-Z', 'Y').to_euler()
        camera.data.ortho_scale = scale
        scene.render.filepath = str(output / f'{name}.png')
        bpy.ops.render.render(write_still=True)


KIT = {
    ('WingsWestFront', 'bumper-front'): front_bumper,
    ('WingsWestRear', 'bumper-rear'): rear_bumper,
    ('WingsWestSkirts', 'skirts'): skirts,
}
render_previews(build_kit(KIT, 'wings-west', 'Wings West W-Type Inspired', 'scripts/build-wings-west.py'))
