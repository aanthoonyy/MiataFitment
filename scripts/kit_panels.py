"""Shared tools for authoring NA body panels in Blender.

Every panel is a flat outline triangulated in two "sheet" coordinates and lifted onto
a smooth surface function, so its shading normals come from that function instead of
from the triangles. All lengths are inches: X spans the car, +Y is forward, Z is up.
"""
import ast
import json
import math
import sys
from dataclasses import dataclass
from pathlib import Path

import bmesh
import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from mathutils.geometry import delaunay_2d_cdt

ROOT = Path(__file__).resolve().parents[1]

OUTLINE_SPACING = .32
SHEET_SPACING = (.85, .4)
EDGE_ROLL_DEG = (22.5, 45, 67.5, 90)
NORMAL_STEP = .02
# Heights the wheel arches are traced over, from below the door towards the belt line,
# and how far out a point must be to count as body side rather than wheel well.
ARCH_BOTTOM_Z, ARCH_TOP_Z = -18.0, -4.0
ARCH_SCAN_START_Y = 72.0
ARCH_SKIN_MIN_X = 29.5


@dataclass(frozen=True)
class Edge:
    """How a panel's edges finish: roll radius, then the axes the return may run along."""
    radius: float = .16
    # Body panels return level into the car, so a tilted lip can't twist its edge.
    level: tuple = (1, 1, 0)
    # Loose sheet points closer to an edge than this are dropped.
    clearance: float = .22


BODY_EDGE = Edge()

# The valances start directly below the stock bumper moldings, matching the user's
# annotated mounting lines; no stock lower band remains.
FRONT_TOP_Z = -8.8
REAR_TOP_Z = -6.8
# (z, y) of the stock bumper ends, so the panels follow the original wheel arches.
FRONT_ARCH = [(-20, 133.0), (-17, 133.0), (-15, 132.7), (-13, 132.3), (-11, 131.8), (-9.5, 131.4), (-8.8, 131.1)]
REAR_ARCH = [(-20, 12.2), (-17, 11.5), (-15, 11.5), (-13, 11.7), (-11, 12.2), (-9.5, 12.8), (-8.8, 13.4), (-6.8, 14.4)]

GRILLE_PITCH = .85
GRILLE_WIRE_WIDTH = .13
GRILLE_DEPTH = .9
BACKING_DEPTH = 2.0

# The rocker tucks under below this height; the sill carries straight down from it.
ROCKER_TUCK_Z = -17.2


def smoothstep(value):
    value = np.clip(value, 0, 1)
    return value * value * (3 - 2 * value)


def gaussian_smooth(values, sigma, closed):
    reach = max(1, int(math.ceil(sigma * 3)))
    kernel = np.exp(-.5 * (np.arange(-reach, reach + 1) / sigma) ** 2)
    kernel /= kernel.sum()
    padding = [(reach, reach)] + [(0, 0)] * (values.ndim - 1)
    padded = np.pad(values, padding, mode='wrap') if closed else np.pad(values, padding, mode='reflect', reflect_type='odd')
    return np.apply_along_axis(lambda column: np.convolve(column, kernel, 'valid'), 0, padded)


def resample(points, spacing):
    lengths = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(points, axis=0), axis=1))])
    count = max(2, int(round(lengths[-1] / spacing)) + 1)
    stations = np.linspace(0, lengths[-1], count)
    return np.stack([np.interp(stations, lengths, points[:, axis]) for axis in range(points.shape[1])], axis=1)


def rounded_loop(corners, softness, spacing=OUTLINE_SPACING):
    """A counter-clockwise closed loop with its corners relaxed by `softness`."""
    points = np.array(list(corners) + [corners[0]], dtype=float)
    dense = resample(points, .05)[:-1]
    loop = resample(np.vstack([smooth := gaussian_smooth(dense, softness / .05, True), smooth[:1]]), spacing)[:-1]
    following = np.roll(loop, -1, axis=0)
    area = np.sum(loop[:, 0] * following[:, 1] - following[:, 0] * loop[:, 1])
    return loop if area > 0 else loop[::-1]


def inside(points, loop):
    result = np.zeros(len(points), dtype=bool)
    for (ax, ay), (bx, by) in zip(loop, np.roll(loop, -1, axis=0)):
        if ay == by:
            continue
        crosses = (ay > points[:, 1]) != (by > points[:, 1])
        result ^= crosses & (points[:, 0] < (bx - ax) * (points[:, 1] - ay) / (by - ay) + ax)
    return result


def triangulate(outline, holes, spacing, clearance=BODY_EDGE.clearance):
    """Sheet points (loops first, in order) and the triangles between them."""
    loops = [outline, *holes]
    border = np.vstack(loops)
    low, high = outline.min(axis=0), outline.max(axis=0)
    axes = [np.arange(low[i] + spacing[i] / 2, high[i], spacing[i]) for i in range(2)]
    grid = np.stack(np.meshgrid(*axes, indexing='ij'), axis=-1).reshape(-1, 2)
    keep = inside(grid, outline)
    for hole in holes:
        keep &= ~inside(grid, hole)
    grid = grid[keep]
    distance = np.array([np.min(np.linalg.norm(border - point, axis=1)) for point in grid])
    points = np.vstack([border, grid[distance > clearance]])

    edges, start = [], 0
    for loop in loops:
        edges += [(start + i, start + (i + 1) % len(loop)) for i in range(len(loop))]
        start += len(loop)
    _, _, faces, origins, _, _ = delaunay_2d_cdt([Vector(p) for p in points], edges, [], 0, 1e-6)
    triangles = np.array([[origins[i][0] for i in face] for face in faces])
    centers = points[triangles].mean(axis=1)
    keep = inside(centers, outline)
    for hole in holes:
        keep &= ~inside(centers, hole)
    return points, triangles[keep]


def surface_frame(surface, sheet):
    """Positions, outward normals and sheet-axis derivatives on a surface."""
    u, v = sheet[:, 0], sheet[:, 1]
    along_u = (surface(u + NORMAL_STEP, v) - surface(u - NORMAL_STEP, v)) / (2 * NORMAL_STEP)
    along_v = (surface(u, v + NORMAL_STEP) - surface(u, v - NORMAL_STEP)) / (2 * NORMAL_STEP)
    normals = np.cross(along_u, along_v)
    normals /= np.linalg.norm(normals, axis=1, keepdims=True)
    return surface(u, v), normals, along_u, along_v


def rolled_edge(loop, surface, depth, edge):
    """Rings that round a loop's edge over and return it into the car."""
    positions, normals, along_u, along_v = surface_frame(surface, loop)
    tangent = np.roll(loop, -1, axis=0) - np.roll(loop, 1, axis=0)
    outward = np.stack([tangent[:, 1], -tangent[:, 0]], axis=1)
    direction = along_u * outward[:, :1] + along_v * outward[:, 1:]
    direction -= normals * np.sum(direction * normals, axis=1, keepdims=True)
    direction /= np.linalg.norm(direction, axis=1, keepdims=True)
    rings = []
    for angle in np.radians(EDGE_ROLL_DEG):
        rings.append((
            positions + direction * edge.radius * math.sin(angle) - normals * edge.radius * (1 - math.cos(angle)),
            normals * math.cos(angle) + direction * math.sin(angle),
        ))
    # Return level into the car; following the lip's own tilt would twist the exhaust notch.
    level = normals * edge.level
    level /= np.linalg.norm(level, axis=1, keepdims=True)
    rings.append((rings[-1][0] - level * depth, direction))
    return rings


def add_mesh(name, collection, positions, normals, faces, material):
    data = bpy.data.meshes.new(name)
    data.from_pydata(positions.tolist(), [], [list(map(int, face)) for face in faces])
    data.materials.append(material)
    data.update()
    data.polygons.foreach_set('use_smooth', [True] * len(data.polygons))
    data.normals_split_custom_set_from_vertices(normals.tolist())
    obj = bpy.data.objects.new(name, data)
    collection.objects.link(obj)
    obj['fitted'] = True
    obj['authored'] = True
    return obj


def panel(name, collection, surface, outline, holes, material, depth, hole_depth=0, spacing=SHEET_SPACING, edge=BODY_EDGE):
    """A sheet lifted onto `surface`, with every edge rolled inwards."""
    sheet, triangles = triangulate(outline, holes, spacing, edge.clearance)
    positions, normals, _, _ = surface_frame(surface, sheet)
    all_positions, all_normals, faces = [positions], [normals], triangles.tolist()
    total, start = len(sheet), 0
    for index, loop in enumerate([outline, *holes]):
        # Holes run clockwise so "outward" always means away from the material.
        order = np.arange(len(loop)) if index == 0 else np.arange(len(loop))[::-1]
        previous = start + order
        for ring_positions, ring_normals in rolled_edge(loop[order], surface, depth if index == 0 else hole_depth, edge):
            ring = total + np.arange(len(loop))
            total += len(loop)
            all_positions.append(ring_positions)
            all_normals.append(ring_normals)
            following = np.roll(np.arange(len(loop)), -1)
            faces += [(previous[i], ring[i], ring[j], previous[j]) for i, j in enumerate(following)]
            previous = ring
        start += len(loop)
    return add_mesh(name, collection, np.vstack(all_positions), np.vstack(all_normals), faces, material)


def sunk(surface, depth):
    """The same surface moved `depth` into the car."""
    def lowered(u, v):
        positions, normals, _, _ = surface_frame(surface, np.stack([u, v], axis=1))
        return positions - normals * depth
    return lowered


def wire_spans(opening, slope):
    """Diagonal grille wires clipped to a convex opening, in sheet coordinates."""
    offsets = opening[:, 1] - slope * opening[:, 0]
    following = np.roll(offsets, -1)
    for offset in np.arange(offsets.min() + GRILLE_PITCH / 2, offsets.max(), GRILLE_PITCH):
        crossing = np.nonzero((offsets > offset) != (following > offset))[0]
        ends = []
        for i in crossing:
            blend = (offset - offsets[i]) / (following[i] - offsets[i])
            ends.append(opening[i] * (1 - blend) + opening[(i + 1) % len(opening)] * blend)
        if len(ends) == 2:
            # Always left to right, so every wire's faces wind outwards.
            yield sorted(ends, key=lambda end: end[0])


def backing(name, collection, surface, opening, depth, materials):
    """A dark panel behind an opening, hiding the engine bay."""
    sheet, triangles = triangulate(opening, [], (2, 1))
    positions, normals, _, _ = surface_frame(sunk(surface, depth), sheet)
    add_mesh(name + '_Backing', collection, positions, normals, triangles, materials['backing'])


def grille(name, collection, surface, opening, materials):
    """Diamond wire mesh across an opening, in front of a dark backing."""
    mesh_surface = sunk(surface, GRILLE_DEPTH)
    positions, normals, faces, total = [], [], [], 0
    for slope in (.6, -.6):
        across = np.array([-slope, 1]) / math.hypot(slope, 1) * GRILLE_WIRE_WIDTH / 2
        for start, end in wire_spans(opening, slope):
            line = resample(np.array([start, end]), 1.2)
            strip = np.stack([line - across, line + across], axis=1).reshape(-1, 2)
            strip_positions, strip_normals, _, _ = surface_frame(mesh_surface, strip)
            positions.append(strip_positions)
            normals.append(strip_normals)
            faces += [(total + i, total + i + 2, total + i + 3, total + i + 1) for i in range(0, len(strip) - 2, 2)]
            total += len(strip)
    add_mesh(name + '_Mesh', collection, np.vstack(positions), np.vstack(normals), faces, materials['mesh'])

    backing(name, collection, surface, opening, BACKING_DEPTH, materials)


def fresh_collection(name):
    old = bpy.data.collections.get(name)
    if old:
        for obj in list(old.objects):
            bpy.data.objects.remove(obj, do_unlink=True)
        bpy.data.collections.remove(old)
    collection = bpy.data.collections.new(name)
    bpy.context.scene.collection.children.link(collection)
    return collection


def clone_stock(slot, collection, cut_z=None):
    """Copy the stock panel, dropping its painted skin below `cut_z`."""
    for original in bpy.data.collections['Stock • ' + slot].objects:
        obj = original.copy()
        obj.data = original.data.copy()
        obj.name = collection.name + '_' + original.name
        collection.objects.link(obj)
        is_painted = obj.type == 'MESH' and any(m and m.name.startswith('Miata_Paint_') for m in obj.data.materials)
        if cut_z is None or not is_painted:
            continue
        bm = bmesh.new()
        bm.from_mesh(obj.data)
        geometry = list(bm.verts) + list(bm.edges) + list(bm.faces)
        bmesh.ops.bisect_plane(bm, geom=geometry, dist=.00001, plane_co=(0, 0, cut_z), plane_no=(0, 0, 1), clear_inner=True)
        bm.to_mesh(obj.data)
        bm.free()


def reference(collection_names):
    points, faces = [], []
    for name in collection_names:
        for obj in bpy.data.collections[name].objects:
            if obj.type != 'MESH':
                continue
            start = len(points)
            points.extend(obj.matrix_world @ v.co for v in obj.data.vertices)
            faces.extend([start + i for i in polygon.vertices] for polygon in obj.data.polygons)
    return BVHTree.FromPolygons(points, faces)


def body_skin():
    """The skirts, front fenders and fixed shell of whichever car is open; the NB's fenders are part of its shell."""
    names = ('Stock • skirts', 'Stock • fenders-front', 'NA • Fixed shell', 'NB • Fixed shell')
    return reference([name for name in names if name in bpy.data.collections])


def bumper_plan(slot, z, forward, arch_y):
    """The stock bumper's plan curve, as a function of distance from the centreline."""
    stock = reference(['Stock • ' + slot])
    half = []
    for x in np.arange(0, 27.1, .5):
        hit, *_ = stock.ray_cast(Vector((x, 75 + forward * 100, z)), Vector((0, -forward, 0)), 90)
        half.append((x, hit.y))
    for y in np.arange(half[-1][1] - forward * .5, arch_y + forward * .4, -forward * .5):
        hit, *_ = stock.ray_cast(Vector((50, y, z)), Vector((-1, 0, 0)), 50)
        half.append((hit.x, y))
    half = np.array(half)
    whole = resample(np.vstack([half[:0:-1] * (-1, 1), half]), .1)
    whole = gaussian_smooth(whole, 8, False)
    stations = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(whole, axis=0), axis=1))])
    stations -= stations[-1] / 2

    def plan(s):
        s = np.asarray(s, dtype=float)
        limit = stations[-1] - .5
        held = np.clip(s, -limit, limit)
        point = np.stack([np.interp(held, stations, whole[:, i]) for i in range(2)], axis=-1)
        ahead = np.stack([np.interp(held + .4, stations, whole[:, i]) for i in range(2)], axis=-1)
        behind = np.stack([np.interp(held - .4, stations, whole[:, i]) for i in range(2)], axis=-1)
        tangent = ahead - behind
        tangent /= np.linalg.norm(tangent, axis=-1, keepdims=True)
        normal = np.stack([-tangent[..., 1], tangent[..., 0]], axis=-1) * forward
        return point + tangent * (s - held)[..., None], normal

    return plan


def station_at(plan, axis, value):
    stations = np.linspace(0, 62, 6201)
    return float(stations[np.argmin(np.abs(plan(stations)[0][:, axis] - value))])


def valance_outline(plan, top_z, bottom_z, arch, bottom_edge):
    heights = np.linspace(bottom_z, top_z, 30)
    arch_z, arch_y = zip(*arch)
    ends = [(station_at(plan, 1, np.interp(z, arch_z, arch_y)), z) for z in heights]
    return rounded_loop(bottom_edge + ends + [(-s, z) for s, z in reversed(ends)], .16)


def trapezoid(center, half_top, half_bottom, half_height, softness):
    s, z = center
    return rounded_loop([
        (s - half_bottom, z - half_height), (s + half_bottom, z - half_height),
        (s + half_top, z + half_height), (s - half_top, z + half_height),
    ], softness)


def rocker_surface():
    """The stock body side as a smooth x(y, z), without its door seams and gaps."""
    body = body_skin()
    ys, zs = np.arange(41.5, 103.01, .5), np.arange(ROCKER_TUCK_Z, -5.4, .4)
    depths = np.zeros((len(ys), len(zs)))
    for i, y in enumerate(ys):
        for j, z in enumerate(zs):
            hit, *_ = body.ray_cast(Vector((50, y, z)), Vector((-1, 0, 0)), 50)
            if hit is None or hit.x < 29:
                raise RuntimeError(f'Missing rocker mounting surface at {y}, {z}')
            depths[i, j] = hit.x
    widest = np.max([np.roll(np.pad(depths, ((3, 3), (0, 0)), 'edge'), k, axis=0)[3:-3] for k in range(-3, 4)], axis=0)
    smooth = gaussian_smooth(gaussian_smooth(widest, 5, False).T, 1.5, False).T

    def rocker(y, z):
        row = np.clip((y - ys[0]) / .5, 0, len(ys) - 1.001)
        column = np.clip((z - zs[0]) / .4, 0, len(zs) - 1.001)
        i, j = row.astype(int), column.astype(int)
        a, b = row - i, column - j
        return ((1 - a) * (1 - b) * smooth[i, j] + a * (1 - b) * smooth[i + 1, j]
                + (1 - a) * b * smooth[i, j + 1] + a * b * smooth[i + 1, j + 1])

    return rocker


def arch_edges():
    """Where the body side meets each wheel arch, as (rear_y(z), front_y(z)).

    The arches lean and curve, so a skirt has to end along these lines: a straight
    vertical end leaves a wedge of body showing beside the tire.
    """
    body = body_skin()
    zs = np.arange(ARCH_BOTTOM_Z, ARCH_TOP_Z + .01, .5)

    def last_skin(z, step):
        y = ARCH_SCAN_START_Y
        while 20 < y < 125:
            hit, *_ = body.ray_cast(Vector((50, y + step, z)), Vector((-1, 0, 0)), 50)
            if hit is None or hit.x < ARCH_SKIN_MIN_X:
                return y
            y += step
        raise RuntimeError(f'No wheel arch found at height {z}')

    rear = np.array([last_skin(z, -.1) for z in zs])
    front = np.array([last_skin(z, .1) for z in zs])
    return (lambda z: np.interp(z, zs, rear)), (lambda z: np.interp(z, zs, front))


def kit_materials():
    mesh = bpy.data.materials.get('Miata_Trim_Mesh') or bpy.data.materials.new('Miata_Trim_Mesh')
    mesh.use_nodes = True
    shader = mesh.node_tree.nodes['Principled BSDF']
    shader.inputs['Base Color'].default_value = (.09, .09, .095, 1)
    shader.inputs['Metallic'].default_value = .6
    shader.inputs['Roughness'].default_value = .4
    return {
        'paint': bpy.data.materials['Miata_Paint_ClassicRed'],
        'backing': bpy.data.materials['Miata_Seal_Rubber'],
        'amber': bpy.data.materials['Miata_Lens_Amber'],
        'tail': bpy.data.materials['Miata_Lens_TailRed'],
        'chrome': bpy.data.materials['Miata_Reflector_Chrome'],
        'mesh': mesh,
    }


def manifest_entry(name, slot, value, label, generator):
    meshes = [obj for obj in bpy.data.collections[name].objects if obj.type == 'MESH']
    points = np.array([obj.matrix_world @ v.co for obj in meshes for v in obj.data.vertices])
    return {
        'source': name, 'authored': True, 'generator': generator,
        'slot': slot, 'value': value, 'label': label,
        'path': f'/body/na/{slot}/{value}.glb',
        'bounds_inches': [[float(points[:, i].min()), float(points[:, i].max())] for i in range(3)],
        'vertices': sum(len(obj.data.vertices) for obj in meshes),
        'faces': sum(len(obj.data.polygons) for obj in meshes),
        'materials': sorted({m.name for obj in meshes for m in obj.data.materials if m}),
    }


def show_kit(parts):
    replaced = ['Stock • ' + slot for _, slot in parts]
    kit = [name for name, _ in parts]
    for collection in bpy.context.scene.collection.children:
        name = collection.name
        visible = name.startswith('NA •') or name in kit or (name.startswith('Stock •') and name not in replaced)
        for obj in collection.objects:
            obj.hide_render = not visible
            obj.hide_set(not visible)


def load_exporter():
    """`export_collection` from the exporter script, without running its main()."""
    tree = ast.parse((ROOT / 'scripts/export-na-body-parts.py').read_text(encoding='utf-8'))
    definitions = [node for node in tree.body if isinstance(node, (ast.Import, ast.ImportFrom, ast.FunctionDef))]
    namespace = {}
    exec(compile(ast.Module(body=definitions, type_ignores=[]), 'export', 'exec'), namespace)
    return namespace['export_collection']


def build_kit(builders, value, label, generator):
    """Rebuild one authored kit from {(collection, slot): build} into the output folder."""
    output = Path(sys.argv[sys.argv.index('--') + 1]).resolve()
    (output / 'models/na').mkdir(parents=True, exist_ok=True)
    # Build on whatever this output folder already holds, so several products can share one.
    source = output if (output / 'models/na/na-body-customization.blend').exists() else ROOT
    bpy.ops.wm.open_mainfile(filepath=str(source / 'models/na/na-body-customization.blend'))
    materials = kit_materials()
    for (name, _), build in builders.items():
        build(fresh_collection(name), materials)

    manifest = json.loads((source / 'models/na-parts-manifest.json').read_text())
    manifest = [part for part in manifest if part.get('value') != value]
    manifest += [manifest_entry(name, slot, value, label, generator) for name, slot in builders]
    show_kit(builders)
    bpy.ops.wm.save_as_mainfile(filepath=str(output / 'models/na/na-body-customization.blend'), compress=True)
    (output / 'models/na-parts-manifest.json').write_text(json.dumps(manifest, indent=2) + '\n')

    export_collection = load_exporter()
    for name, slot in builders:
        export_collection(bpy.data.collections[name], output / f'public/body/na/{slot}/{value}.glb')
    return output
