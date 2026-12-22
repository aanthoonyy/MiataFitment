"""Create an East Bear inspired kit on the NA stock mounting surfaces.

blender -b --python-exit-code 1 --python scripts/build-east-bear.py -- build/east-bear

East Bear Sports (Japan, closed) sold the "Master Piece" kit for the 1989-97 Eunos Roadster from
2007: front bumper, side steps and rear bumper. Heights, stations and offsets are read from photos
of the maker's two demo cars and one owner's car, by fitting each camera to the stock lamps and
body lines and averaging the same points over all views.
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
    FRONT_ARCH, FRONT_TOP_Z, REAR_ARCH, REAR_TOP_Z, Edge, add_mesh, build_kit, bumper_plan, clone_stock, gaussian_smooth, panel,
    resample, rolled_edge, rounded_loop, smoothstep, station_at, sunk, surface_frame, triangulate,
)
from skirt_panels import (  # noqa: E402
    DOOR_SILL, REAR_SEAM, SEAT, add_skirts, end_panel, facet_edge, line, lower_of, ramp, section, upper_of,
)

# Front bumper -------------------------------------------------------------------------

FRONT_SPACING, FRONT_EDGE, FRONT_RETURN = (.36, .2), Edge(radius=.11, clearance=.1), 1.6
# The upright face as (height, inches outside the stock plan curve).
FRONT_FACE = [(-8, 0), (-9.5, 0), (-12, -.05), (-15, -.16), (-17, -.27), (-19, -.36), (-23, -.4)]
# Below this crease, as (station, height), a lip turns out: high beside the wheel, running down
# into the mouth. Then how far out it reaches at the lower edge.
FRONT_CREASE = [(0, -19.5), (14, -19.4), (17, -19.2), (22, -18.9), (31, -18.3), (36, -17.75), (41, -17.1)]
FRONT_FLARE = [(0, 1.0), (14, 1.05), (22, 1.1), (31, 1.0), (41, .75)]
FRONT_LOWER_EDGE = [(0, -22.1), (12, -22.05), (21.6, -21.9), (30, -21.35), (36, -20.8), (42, -20.3)]
CREASE_SOFTNESS = .12
# The mouth's edge from the end of the stock groove down and round to the middle of the lip.
MOUTH_EDGE = [(19.2, FRONT_TOP_Z), (18.95, -11), (18.65, -13), (18.1, -15), (17.4, -17), (16.6, -18.4), (15.5, -19.45), (13.8, -20.3), (11.6, -20.7), (0, -20.8)]

# In the middle the nose runs smoothly on from the stock one, whose groove stops at the corners.
NOSE_CUT_Z, NOSE_HALF_WIDTH = -8.1, 19.15
# Its lower edge as (station, height), with a step up in the middle, and how far it falls back.
BROW = [(0, -10.95), (7.7, -10.95), (9.9, -13.4), (19.6, -12.85)]
BROW_SOFTNESS = .22
BROW_FACE = [(-8, -.18), (-9, -.06), (-10, -.12), (-11, -.36), (-12, -.74), (-13, -1.17), (-14, -1.6)]
# Height over which the stock nose's own slope is carried on, and its lamps' hollows die out.
NOSE_BLEND = 2.2
NOSE_COLUMN, NOSE_ROWS = .22, 22
BROW_RETURN = .5

MOUTH_BACK_Y, TRAY_LIFT = 142.5, .03
HUMP_CENTRE, HUMP_SIZE = (0, 149.2, -20.75), (3.3, 2.3, 1.25)

# The oval lamp pod in each corner. Its hollow as (station, height) and half sizes; the pod's
# centre along the nose, how far it sits back, the way it faces and its half sizes.
HOLLOW_CENTRE, HOLLOW_SIZE = (25.5, -14.05), (3.95, 2.85)
POD_STATION, POD_Z, POD_SINK, POD_TURN_DEG = 25.95, -14.0, .3, 29
POD_SIZE = (2.55, 2.16)
# From the pod's rim in to the lamp, as (forward, share of the way from the oval to the lamp's circle).
POD_PROFILE = [(-.16, 0), (-.07, .02), (-.015, .07), (0, .13), (-.02, .3), (-.06, .37), (-.13, .42), (-.45, .74), (-.72, .97), (-.78, 1)]
POD_FOOT, POD_SEGMENTS, HOLLOW_ROWS = .3, 72, 10
LAMP_RADIUS, LAMP_SEAT = 1.42, -.78
LAMP_BEZEL = [(-.02, 1), (.05, .985), (.07, .95), (.04, .91), (-.03, .9)]
GLASS_DOME, GLASS_SPACING, FLUTE_PITCH, FLUTE_HEIGHT = .3, (.05, .22), .2, .014

# Side skirts --------------------------------------------------------------------------

# A slope falls from the sill to a thin lip. It ends in a crease from the door's rear corner down
# to the skirt's rear tip.
SKIRT_BOTTOM_Z, SKIRT_LIP_Z, SKIRT_X = -19.45, -18.95, 33.55
SLOPE_REAR_TIP_Y = 41.4
SKIRT_SPACING = (.36, .17)
# A narrow strip along the front wheel arch turns out ahead of this line, as (height, y).
STRIP_LINE, STRIP_RISE = [(-19.4, 101.9), (-16.5, 103.3), (-12.5, 104.9), (-8.5, 107.2)], .95

# Rear bumper --------------------------------------------------------------------------

REAR_SPACING, REAR_EDGE, REAR_RETURN = (.62, .24), Edge(radius=.12, clearance=.14), 2.0
REAR_FACE = [(-6, -.4), (-6.8, -.16), (-7.8, 0), (-10, 0), (-12, -.08), (-14, -.2), (-16, -.36), (-18, -.46), (-21, -.5)]
REAR_CREASE = [(0, -16.4), (12, -16.2), (22, -15.5), (32, -15.35), (40, -15.2)]
REAR_FLARE = [(0, .7), (14, .75), (22, .85), (32, .85), (41, .75)]
REAR_LOWER_EDGE = [(0, -19.55), (12, -19.55), (22, -19.45), (30, -19.1), (41, -18.65)]
# The plate's hollow, wider at the top, as (station, height).
PLATE = [(-8.8, -15.1), (8.8, -15.1), (11.3, -8.7), (-11.3, -8.7)]
# Its floor leans: this deep at the lower edge and at the top.
PLATE_DEPTHS = .35, 1.2
# A round hole for the tail pipe on the right and a round blank to match on the left.
PIPE_STATION, PIPE_Z, PIPE_HOLE_RADIUS = 19.7, -16.35, 2.3
BLANK_DEPTH, PIPE_HOLE_DEPTH, PIPE_HOLE_WALL = .35, .5, 5
TIP_RADIUS, TIP_LENGTH, TIP_WALL, TIP_INSET = 1.6, 6.0, .13, .25


def eased(points, softness):
    """A smooth curve through (position, value) points, rising in position."""
    at, values = np.array(sorted(points), dtype=float).T
    fine = np.arange(at[0] - 12, at[-1] + 12, .05)
    smooth = gaussian_smooth(np.interp(fine, at, values), softness / .05, False)
    return lambda position: np.interp(position, fine, smooth)


def even(points, softness):
    """The same for a curve that is alike on both sides of the car's middle."""
    mirrored = [(-at, value) for at, value in points if at]
    curve = eased([*points, *mirrored], softness)
    return lambda s: curve(np.abs(s))


def lipped(face_points, crease_points, flare_points, edge_points):
    """An upright face that turns out below a crease, as offset(station, height)."""
    face = eased(face_points, .5)
    crease, flare, edge = (even(points, 2) for points in (crease_points, flare_points, edge_points))

    def offset(s, z):
        fold = crease(s)
        below = np.logaddexp(0, (fold - z) / CREASE_SOFTNESS) * CREASE_SOFTNESS
        return face(z) + flare(s) * below / (fold - edge(s))
    return offset


def moved_out(plan, offset, forward):
    """The stock plan curve moved outwards by offset(station, z)."""
    def surface(s, z):
        point, normal = plan(s)
        flat = point + normal * offset(s, z)[:, None]
        return np.stack([flat[:, 0] * -forward, flat[:, 1], z], axis=1)
    return surface


def unit(vectors):
    return vectors / np.maximum(np.linalg.norm(vectors, axis=-1, keepdims=True), 1e-9)


def grid_mesh(name, collection, grid, material, facing, closed=True, exact=False, shading=None):
    """A skin over rows of points, turned to face the way `facing` does at its first row.

    With `exact` the first row takes those normals as they are, to run on from another panel.
    """
    rows, count = grid.shape[:2]
    around = np.roll(grid, -1, axis=1) - np.roll(grid, 1, axis=1) if closed else np.gradient(grid, axis=1)
    normals = unit(np.cross(np.gradient(grid, axis=0), around))
    flipped = np.sum(normals[0] * facing) < 0
    normals = -normals if flipped else normals
    if exact:
        normals[0] = facing
    if shading:
        normals = np.broadcast_to(np.array(shading, dtype=float), normals.shape)
    faces = [(r * count + i, r * count + (i + 1) % count, (r + 1) * count + (i + 1) % count, (r + 1) * count + i)
             for r in range(rows - 1) for i in range(count if closed else count - 1)]
    return add_mesh(name, collection, grid.reshape(-1, 3), normals.reshape(-1, 3), faces if flipped else [face[::-1] for face in faces], material)


# Front bumper -------------------------------------------------------------------------

def cut_middle(collection, half_width):
    """Take the stock nose's groove out between the corners, above the cut every kit makes."""
    for obj in [obj for obj in collection.objects if obj.type == 'MESH' and any(m.name.startswith('Miata_Paint_') for m in obj.data.materials)]:
        bm = bmesh.new()
        bm.from_mesh(obj.data)
        for point, normal in (((half_width, 0, 0), (1, 0, 0)), ((-half_width, 0, 0), (1, 0, 0)), ((0, 0, NOSE_CUT_Z), (0, 0, 1))):
            bmesh.ops.bisect_plane(bm, geom=[*bm.verts, *bm.edges, *bm.faces], dist=.00001, plane_co=point, plane_no=normal)
        middle = [face for face in bm.faces if abs(face.calc_center_median().x) < half_width and face.calc_center_median().z < NOSE_CUT_Z]
        bmesh.ops.delete(bm, geom=middle, context='FACES')
        bm.to_mesh(obj.data)
        bm.free()


def stock_nose(collection_name):
    """Offset from the plan curve and normal of the stock nose, by ray along the plan's normal."""
    painted = [obj for obj in bpy.data.collections[collection_name].objects
               if obj.type == 'MESH' and any(m.name.startswith('Miata_Paint_') for m in obj.data.materials)]

    def read(point, normal, z):
        best = None
        for obj in painted:
            hit, position, _, index = obj.ray_cast(Vector((*(point + normal * 6), z)), Vector((*-normal, 0)), distance=12)
            if hit and (best is None or (position - Vector((*(point + normal * 6), z))).length < best[0]):
                loops = obj.data.polygons[index].loop_indices
                corners = np.array([obj.data.vertices[obj.data.loops[i].vertex_index].co for i in loops])
                weights = 1 / np.maximum(np.linalg.norm(corners - np.array(position), axis=1), 1e-4)
                shading = np.array([obj.data.corner_normals[i].vector for i in loops])
                best = (position - Vector((*(point + normal * 6), z))).length, unit(weights @ shading)
        return 6 - best[0], best[1]
    return read


def nose_middle(collection, plan, materials):
    """The nose between the corners: on from the stock cut, down to the brow over the mouth."""
    read = stock_nose('Stock • bumper-front')
    half = np.arange(0, NOSE_HALF_WIDTH + NOSE_COLUMN / 2, NOSE_COLUMN)
    columns = np.concatenate([-half[:0:-1], half]) * NOSE_HALF_WIDTH / half[-1]
    point, normal = plan(columns)
    # Along the front the plan runs the other way to X.
    stock = [read(p * (-1, 1), n * (-1, 1), NOSE_CUT_Z) for p, n in zip(point, normal)]
    top, shading = np.array([offset for offset, _ in stock]), np.array([n for _, n in stock])
    higher = np.array([read(p * (-1, 1), n * (-1, 1), NOSE_CUT_Z + .5)[0] for p, n in zip(point, normal)])
    slope = gaussian_smooth((top - higher) / .5, 6, False)
    face, brow = eased(BROW_FACE, .4), even(BROW, BROW_SOFTNESS)

    share = np.linspace(0, 1, NOSE_ROWS) ** 1.1
    rows = []
    for u in share:
        z = NOSE_CUT_Z + (brow(columns) - NOSE_CUT_Z) * u
        down = NOSE_CUT_Z - z
        carried = top + slope * down * np.exp(-down / NOSE_BLEND)
        blend = smoothstep(down / NOSE_BLEND)
        offset = carried * (1 - blend) + face(z) * blend
        flat = point + normal * offset[:, None]
        rows.append(np.column_stack([-flat[:, 0], flat[:, 1], z]))
    grid = np.array(rows)
    normals = unit(np.cross(np.gradient(grid, axis=1), np.gradient(grid, axis=0)))
    normals *= np.sign(np.sum(normals * shading))
    for r in range(3):
        weight = 1 - r / 3
        normals[r] = unit(normals[r] * (1 - weight) + shading * weight)

    # The brow's edge: rolled under, then straight back, dark once out of sight.
    last, facing = grid[-1], normals[-1]
    along = unit(np.gradient(last, axis=0))
    under = np.cross(along, facing)
    under *= np.sign(under[:, 2:3].mean()) * -1
    rolled, turned = [], []
    radius = FRONT_EDGE.radius
    for angle in np.radians((22.5, 45, 67.5, 90)):
        rolled.append(last + under * radius * math.sin(angle) - facing * radius * (1 - math.cos(angle)))
        turned.append(facing * math.cos(angle) + under * math.sin(angle))
    rolled.append(rolled[-1] - (0, BROW_RETURN, 0))
    turned.append(under)
    grid, normals = np.vstack([grid, rolled]), np.vstack([normals, turned])
    # Close both ends, so the stock groove stops against a wall.
    ends = [(grid[:, :1] + (sign * .02, -.6, 0), np.tile([[(sign, 0, 0)]], (len(grid), 1, 1))) for sign in (1, -1)]
    left, right = (ends[0], ends[1]) if grid[0, 0, 0] > 0 else (ends[1], ends[0])
    right = grid[:, -1:] + (np.sign(grid[0, -1, 0]) * .02, -.6, 0), right[1]
    grid, normals = np.hstack([left[0], grid, right[0]]), np.hstack([left[1], normals, right[1]])
    count = grid.shape[1]
    faces = [(r * count + i, (r + 1) * count + i, (r + 1) * count + i + 1, r * count + i + 1) for r in range(len(grid) - 1) for i in range(count - 1)]
    a, b, c = (grid.reshape(-1, 3)[faces[count // 2][k]] for k in (0, 1, 3))
    if np.cross(b - a, c - a) @ normals[0, count // 2] < 0:
        faces = [face[::-1] for face in faces]
    add_mesh(collection.name + '_Nose', collection, grid.reshape(-1, 3), normals.reshape(-1, 3), faces, materials['paint'])
    rim = grid[-1, 1:-1]
    roof = np.array([rim, np.column_stack([rim[:, 0], 0 * rim[:, 1] + MOUTH_BACK_Y, rim[:, 2]])])
    grid_mesh(collection.name + '_Roof', collection, roof, materials['backing'], np.tile([0, 0, -1], (len(rim), 1)), closed=False)


def mouth_path():
    """The mouth's edge as (station, height), from one corner's top round the lip to the other's."""
    half = np.array(MOUTH_EDGE, dtype=float)
    path = resample(np.vstack([half, half[-2::-1] * (-1, 1)]), .05)
    return resample(gaussian_smooth(path, 12, False), .3)


def chin_outline(plan):
    """Both corners and the lip as one panel, open at the top between the corners."""
    arch_z, arch_y = zip(*FRONT_ARCH)
    lowest = even(FRONT_LOWER_EDGE, 1.5)
    reach = station_at(plan, 1, FRONT_ARCH[0][1])
    bottom = [(s, float(lowest(s))) for s in np.linspace(.6 - reach, reach - .6, 200)]
    heights = np.linspace(float(lowest(reach)), FRONT_TOP_Z, 34)
    ends = [(station_at(plan, 1, np.interp(z, arch_z, arch_y)), z) for z in heights]
    return rounded_loop([*bottom, *ends, *mouth_path(), *((-s, z) for s, z in ends[::-1])], .11, .28)


def chin_panel(collection, surface, outline, hollows, material):
    """The corners and lip: rolled along the outer edge, plain where a lamp's hollow joins."""
    sheet, triangles = triangulate(outline, hollows, FRONT_SPACING, FRONT_EDGE.clearance)
    positions, normals, _, _ = surface_frame(surface, sheet)
    all_positions, all_normals, faces = [positions], [normals], triangles.tolist()
    count, total = len(outline), len(sheet)
    previous, following = np.arange(count), np.roll(np.arange(count), -1)
    for ring_positions, ring_normals in rolled_edge(outline, surface, FRONT_RETURN, FRONT_EDGE):
        ring = total + np.arange(count)
        total += count
        all_positions.append(ring_positions)
        all_normals.append(ring_normals)
        faces += [(previous[i], ring[i], ring[j], previous[j]) for i, j in enumerate(following)]
        previous = ring
    add_mesh(collection.name + '_Bumper', collection, np.vstack(all_positions), np.vstack(all_normals), faces, material)


def ellipse(half_width, half_height):
    angle = np.linspace(0, 2 * math.pi, POD_SEGMENTS, endpoint=False)
    return np.column_stack([half_width * np.cos(angle), half_height * np.sin(angle)])


def hollow_loop():
    return ellipse(*HOLLOW_SIZE) + HOLLOW_CENTRE


def lamp_glass():
    glass = bpy.data.materials.get('Miata_Lens_Driving') or bpy.data.materials.new('Miata_Lens_Driving')
    glass.use_nodes = True
    shader = glass.node_tree.nodes['Principled BSDF']
    # The same clear glass as the D'Cuatro lamps.
    shader.inputs['Base Color'].default_value = (.93, .95, .97, 1)
    shader.inputs['Metallic'].default_value = .15
    shader.inputs['Roughness'].default_value = .16
    return glass


def lamp_pod(collection, plan, surface, side, materials):
    """A lamp pod standing in its hollow. Worked out for stations above zero, then mirrored."""
    mirror = np.array([side, 1, 1])
    name = f"{collection.name}_{{}}{'L' if side > 0 else 'R'}"
    turn = math.radians(POD_TURN_DEG)
    # Stations above zero lie at -X.
    forward, across, up = np.array([-math.sin(turn), math.cos(turn), 0]), np.array([-math.cos(turn), -math.sin(turn), 0]), np.array([0, 0, 1])
    centre = surface_frame(sunk(surface, POD_SINK), np.array([[POD_STATION, POD_Z]]))[0][0]

    def placed(loop, ahead):
        ahead = np.broadcast_to(ahead, len(loop))
        return centre + across * loop[:, :1] + up * loop[:, 1:] + forward * ahead[:, None]

    # The pod's foot stands just below the skin around it, or at least a little behind its rim.
    rim = placed(ellipse(*POD_SIZE), 0)
    stations = np.linspace(12, 40, 2801)
    level = surface(stations, 0 * stations + POD_Z)
    nearest = np.array([np.argmin(np.hypot(*(level[:, :2] - point[:2]).T)) for point in rim])
    outward = surface_frame(surface, np.column_stack([stations[nearest], rim[:, 2]]))
    proud = np.sum((rim - outward[0]) * outward[1], axis=1)
    foot = placed(ellipse(*POD_SIZE), -np.maximum(POD_FOOT, proud + POD_FOOT))

    start, normals, along_s, along_z = surface_frame(surface, hollow_loop())
    reach = np.linalg.norm(foot - start, axis=1, keepdims=True)
    towards = foot - start
    towards = unit(towards - normals * np.sum(towards * normals, axis=1, keepdims=True))
    controls = start, start + towards * reach * .5, foot - towards * reach * .3, foot
    hollow = np.array([sum(math.comb(3, k) * u ** k * (1 - u) ** (3 - k) * point for k, point in enumerate(controls)) for u in np.linspace(0, 1, HOLLOW_ROWS)])
    grid_mesh(name.format('Hollow'), collection, hollow * mirror, materials['paint'], normals * mirror, exact=True)

    lamp = ellipse(LAMP_RADIUS, LAMP_RADIUS)
    oval = ellipse(*POD_SIZE)
    pod = np.array([foot, *(placed(oval + (lamp - oval) * share, ahead) for ahead, share in POD_PROFILE)])
    grid_mesh(name.format('Pod'), collection, pod * mirror, materials['paint'], (rim - centre) * mirror)
    bezel = np.array([placed(lamp * share, LAMP_SEAT + ahead) for ahead, share in LAMP_BEZEL])
    grid_mesh(name.format('Bezel'), collection, bezel * mirror, materials['chrome'], (rim - centre) * mirror)

    radius = LAMP_RADIUS * .91

    def domed(u, v):
        flutes = FLUTE_HEIGHT * np.cos(u * 2 * math.pi / FLUTE_PITCH) * smoothstep((radius - np.hypot(u, v)) / .15)
        return (placed(np.column_stack([u, v]), LAMP_SEAT + GLASS_DOME * (1 - (u ** 2 + v ** 2) / radius ** 2) + flutes)) * mirror
    sheet, triangles = triangulate(ellipse(radius, radius), [], GLASS_SPACING, .03)
    positions, normals, _, _ = surface_frame(domed, sheet)
    if normals[0] @ (forward * mirror) < 0:
        normals, triangles = -normals, triangles[:, ::-1]
    add_mesh(name.format('Glass'), collection, positions, normals, triangles, lamp_glass())


def mouth_inside(collection, surface, materials):
    """The dark box behind the mouth, with the hump in its floor."""
    path = mouth_path()
    middle = np.array([0, -15])
    inner = path + unit(middle - path) * (FRONT_EDGE.radius + TRAY_LIFT)
    rim = surface_frame(sunk(surface, FRONT_EDGE.radius + .12), inner)[0]
    back = np.column_stack([rim[:, 0], 0 * rim[:, 1] + MOUTH_BACK_Y, rim[:, 2]])
    # Shaded as if it faced out of the mouth: lying flat, it would shine with the sky.
    grid_mesh(collection.name + '_Tray', collection, np.array([rim, back]), materials['backing'],
              unit(np.column_stack([-rim[:, 0], 0 * rim[:, 0], -15 - rim[:, 2]])), closed=False, shading=(0, 1, 0))
    x, low, high = 21.5, -21.2, NOSE_CUT_Z - .6
    corners = np.array([(-x, MOUTH_BACK_Y, low), (x, MOUTH_BACK_Y, low), (x, MOUTH_BACK_Y, high), (-x, MOUTH_BACK_Y, high)])
    add_mesh(collection.name + '_Mouth_Backing', collection, corners, np.tile([0, 1, 0], (4, 1)), [(3, 2, 1, 0)], materials['backing'])

    turn = np.linspace(0, 2 * math.pi, 36, endpoint=False)
    rise = np.linspace(0, math.pi / 2, 12)
    circle = np.column_stack([np.cos(turn), np.sin(turn), 0 * turn])
    dome = np.array([HUMP_CENTRE + circle * np.array(HUMP_SIZE) * math.cos(a) + (0, 0, HUMP_SIZE[2] * math.sin(a)) for a in rise * .999])
    grid_mesh(collection.name + '_Hump', collection, dome, bpy.data.materials['Miata_Trim_Satin'], circle)


def front_bumper(collection, materials):
    clone_stock('bumper-front', collection, FRONT_TOP_Z)
    # Like the real car, it has no side markers.
    for obj in [obj for obj in collection.objects if 'Lamp_Amber' in obj.name]:
        collection.objects.unlink(obj)
    plan = bumper_plan('bumper-front', -9.5, 1, 132.5)
    cut_middle(collection, abs(float(plan(NOSE_HALF_WIDTH)[0][0])))
    nose_middle(collection, plan, materials)

    surface = moved_out(plan, lipped(FRONT_FACE, FRONT_CREASE, FRONT_FLARE, FRONT_LOWER_EDGE), 1)
    hollow = hollow_loop()
    chin_panel(collection, surface, chin_outline(plan), [hollow, (hollow * (-1, 1))[::-1]], materials['paint'])
    for side in (1, -1):
        lamp_pod(collection, plan, surface, side, materials)
    mouth_inside(collection, surface, materials)


# Side skirts --------------------------------------------------------------------------

def skirt_bottom(y):
    return SKIRT_BOTTOM_Z + 0 * np.asarray(y, dtype=float)


def skirt_shape(y, z, body, arches):
    bottom, sill = skirt_bottom(y), line(DOOR_SILL, y)
    sill_x, side = body(y, sill) + SEAT, body(y, z) + SEAT
    slope = section(z, [(sill, sill_x), (SKIRT_LIP_Z + 0 * y, SKIRT_X + 0 * y), (bottom, SKIRT_X + 0 * y)], (.12,))
    climb = (SKIRT_X - sill_x) / (REAR_SEAM[-1][0] - SLOPE_REAR_TIP_Y)
    strip = np.polynomial.Polynomial.fit(*np.array(STRIP_LINE).T, 2)
    facets = climb * ramp(facet_edge(REAR_SEAM, z) - y, .25) + STRIP_RISE * ramp(y - strip(z), .4)
    # Softer where the strip's steep foot crosses the slope.
    crease = .1 + .22 * smoothstep((y - 98) / 4)
    return upper_of(lower_of(end_panel(y, z, body, SKIRT_LIP_Z, SKIRT_X), upper_of(side + facets, slope, crease), .2), side, .1)


def skirts(collection, materials):
    clone_stock('skirts', collection)
    add_skirts(collection, materials, skirt_shape, skirt_bottom, spacing=SKIRT_SPACING)


# Rear bumper --------------------------------------------------------------------------

def rear_outline(plan):
    arch_z, arch_y = zip(*REAR_ARCH)
    lowest = even(REAR_LOWER_EDGE, 1.5)
    reach = station_at(plan, 1, np.interp(-18.6, arch_z, arch_y))
    bottom = [(s, float(lowest(s))) for s in np.linspace(.6 - reach, reach - .6, 160)]
    heights = np.linspace(float(lowest(reach)), REAR_TOP_Z, 34)
    ends = [(station_at(plan, 1, np.interp(z, arch_z, arch_y)), z) for z in heights]
    return rounded_loop([*bottom, *ends, *((-s, z) for s, z in ends[::-1])], .13)


def tail_pipe(collection, centre, materials):
    """A plain round tail pipe with an open, dark bore, pointing rearwards."""
    turn = np.linspace(0, 2 * math.pi, 44, endpoint=False)
    circle = np.column_stack([np.cos(turn), 0 * turn, np.sin(turn)])
    outside = [(TIP_LENGTH, TIP_RADIUS), (.12, TIP_RADIUS), (.03, TIP_RADIUS - .02), (0, TIP_RADIUS - TIP_WALL / 2),
               (.03, TIP_RADIUS - TIP_WALL + .02), (.12, TIP_RADIUS - TIP_WALL), (.6, TIP_RADIUS - TIP_WALL)]
    bore = [(.6, TIP_RADIUS - TIP_WALL), (4, TIP_RADIUS - TIP_WALL), (4, .01)]
    for part, profile, material, way in (('Tip', outside, 'chrome', 1), ('TipBore', bore, 'backing', -1)):
        grid = np.array([centre + circle * radius + (0, ahead, 0) for ahead, radius in profile])
        grid_mesh(f'{collection.name}_{part}', collection, grid, materials[material], circle * way)


def rear_bumper(collection, materials):
    clone_stock('bumper-rear', collection, REAR_TOP_Z)
    plan = bumper_plan('bumper-rear', -7.5, -1, 13.0)
    skin = lipped(REAR_FACE, REAR_CREASE, REAR_FLARE, REAR_LOWER_EDGE)
    surface = moved_out(plan, skin, -1)
    plate = rounded_loop(PLATE, .22, .3)
    turn = np.linspace(0, 2 * math.pi, 48, endpoint=False)
    ring = PIPE_HOLE_RADIUS * np.column_stack([np.cos(turn), np.sin(turn)])
    pipe, blank = ring + (PIPE_STATION, PIPE_Z), ring + (-PIPE_STATION, PIPE_Z)
    panel(collection.name + '_Bumper', collection, surface, rear_outline(plan), [plate, pipe, blank], materials['paint'],
          REAR_RETURN, PLATE_DEPTHS[1] + .1, spacing=REAR_SPACING, edge=REAR_EDGE)
    lean = (PLATE_DEPTHS[1] - PLATE_DEPTHS[0]) / (PLATE[2][1] - PLATE[0][1])
    floor = moved_out(plan, lambda s, z: skin(s, z) - PLATE_DEPTHS[0] - lean * (z - PLATE[0][1]), -1)
    for part, loop, base in (('Plate', plate, floor), ('Blank', blank, sunk(surface, BLANK_DEPTH))):
        sheet, triangles = triangulate(loop, [], REAR_SPACING, .14)
        positions, normals, _, _ = surface_frame(base, sheet)
        add_mesh(f'{collection.name}_{part}', collection, positions, normals, triangles, materials['paint'])

    rim = surface_frame(sunk(surface, PIPE_HOLE_DEPTH), pipe)[0]
    deep = rim + (0, PIPE_HOLE_WALL, 0)
    middle = rim.mean(axis=0)
    grid_mesh(collection.name + '_PipeHole', collection, np.array([rim, deep, deep * .001 + deep.mean(axis=0) * .999]), materials['backing'], middle - rim)
    lip = surface(np.array([PIPE_STATION]), np.array([PIPE_Z]))[0]
    tail_pipe(collection, lip + (0, TIP_INSET, 0), materials)


KIT = {
    ('EastBearFront', 'bumper-front'): front_bumper,
    ('EastBearSkirts', 'skirts'): skirts,
    ('EastBearRear', 'bumper-rear'): rear_bumper,
}
build_kit(KIT, 'east-bear', 'EB Inspired', 'scripts/build-east-bear.py')
