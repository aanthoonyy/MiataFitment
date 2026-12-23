"""Open up a body's wheel arches for wide flares, without a second body.

The arch triangles of a stock body file move into a mesh of their own, so the app can hide them. No
vertex is touched, so the stock car looks the same. A small panel stands in for each: the same triangles
cut along a curve from arch_curves.py, and a dark wheelhouse behind the opening. Side-view points are (z, y).
"""
import json
import struct
from dataclasses import dataclass

import numpy as np

from arch_curves import cut_triangles, ear_clip, inside, smooth_curve
from glb_mesh import CHUNK, HEADER, GlbWriter, read_accessor, read_glb

PAINT = 'Miata_Paint_ClassicRed'
LINER = {'name': 'Miata_Wheelhouse', 'doubleSided': True, 'pbrMetallicRoughness': {
    'baseColorFactor': [.005, .005, .005, 1], 'metallicFactor': 0, 'roughnessFactor': 1}}

# The wheelhouse roof falls towards the engine, to pass under the hood and the headlight bucket.
ROOF_FALL = 1.5
# The painted sides close in towards the wall, so the dark sheets over them do too.
LEG_STANDOFF = {'edge': .2, 'wall': .8}
# The wall's bottom corners are cut back, or they would show below the bumpers.
FLOOR_INSET = 4
SAMPLES_PER_SIDE = 12
MIN_AREA = 1e-7


@dataclass(frozen=True)
class Arch:
    axle: str
    cut: list
    centre: tuple
    # The edge of the stock opening below the cut, from the cut down: the leg towards the nose and the one
    # towards the tail. Dark sheets hang just inside them, over the painted sides of the well.
    legs: tuple
    # The flat inner side of the wheel well is part of the car's floor and stays.
    inner_wall_x: float
    wall_tolerance: float = .01
    # The dark wall stands just in front of the painted one, far enough for the depth buffer to tell.
    wall_standoff: float = .15
    # The sheets stop short of the arch's edge, which stays painted.
    leg_outer_x: float = 30.6
    floor_y: float = -19.8

    @property
    def mesh_name(self):
        return f'Miata_Arch_{self.axle.capitalize()}'

    @property
    def dark_wall_x(self):
        return self.inner_wall_x + self.wall_standoff


def write_glb(path, document, binary):
    text = json.dumps(document, separators=(',', ':')).encode()
    text += b' ' * (-len(text) % 4)
    length = HEADER.size + 2 * CHUNK.size + len(text) + len(binary)
    path.write_bytes(HEADER.pack(b'glTF', 2, length) + CHUNK.pack(len(text), b'JSON') + text
                     + struct.pack('<I4s', len(binary), b'BIN\0') + binary)


def stock_triangles(document, binary, arches):
    """The painted mesh with its arch panels put back, if an earlier run took them out."""
    names = {arch.mesh_name for arch in arches}
    panels = {document['nodes'][0]['mesh'], *(node['mesh'] for node in document['nodes'] if node['name'] in names)}
    indices = [read_accessor(document, binary, document['meshes'][mesh]['primitives'][0]['indices'])
               for mesh in sorted(panels)]
    return np.concatenate(indices).reshape(-1, 3)


def touches(corners, curve):
    """Which triangles reach into the closed curve, tested on a grid of points over each."""
    steps = np.arange(SAMPLES_PER_SIDE + 1)
    weights = np.array([(a, b, SAMPLES_PER_SIDE - a - b) for a in steps for b in steps if a + b <= SAMPLES_PER_SIDE])
    points = np.einsum('sc,tcv->tsv', weights / SAMPLES_PER_SIDE, corners[:, :, [2, 1]])
    return inside(points.reshape(-1, 2), curve).reshape(len(corners), -1).any(axis=1)


def in_arch(vertices, triangles, arch, curve):
    corners = vertices[triangles]
    across = np.abs(corners[:, :, 0])
    near = across.min(axis=1) > arch.inner_wall_x - arch.wall_tolerance
    wall = across.max(axis=1) < arch.inner_wall_x + arch.wall_tolerance
    chosen = near & ~wall
    chosen[chosen] = touches(corners[chosen], curve)
    return chosen


def move_to_own_meshes(document, binary, triangles, panels):
    """The same file, with each named panel's triangles last in the index buffer and in a mesh of their own."""
    primitive = document['meshes'][document['nodes'][0]['mesh']]['primitives'][0]
    accessor = document['accessors'][primitive['indices']]
    start = document['bufferViews'][accessor['bufferView']]['byteOffset']
    rest = ~np.any(list(panels.values()), axis=0)
    ordered = np.concatenate([triangles[rest], *(triangles[chosen] for chosen in panels.values())])
    accessor['count'] = placed = int(3 * rest.sum())
    for name, chosen in panels.items():
        moved = {**accessor, 'byteOffset': placed * 2, 'count': int(3 * chosen.sum())}
        placed += moved['count']
        node = next((node for node in document['nodes'] if node['name'] == name), None)
        if node:
            document['accessors'][document['meshes'][node['mesh']]['primitives'][0]['indices']] = moved
            continue
        document['accessors'].append(moved)
        document['meshes'].append({'name': name, 'primitives': [
            {**primitive, 'indices': len(document['accessors']) - 1}]})
        document['scenes'][0]['nodes'].append(len(document['nodes']))
        document['nodes'].append({'mesh': len(document['meshes']) - 1, 'name': name})
    ordered = ordered.astype('<u2').tobytes()
    return binary[:start] + ordered + binary[start + len(ordered):]


def cut_edges(corners, curve):
    """The skin's new edges, as pairs of vertex rows whose ends both lie on the curve."""
    starts, along = curve, np.roll(curve, -1, axis=0) - curve
    lengths = (along ** 2).sum(axis=1)

    def on_curve(points):
        reach = points[:, None] - starts
        travel = np.clip((reach * along).sum(axis=2) / lengths, 0, 1)
        return np.linalg.norm(reach - travel[..., None] * along, axis=2).min(axis=1) < 1e-4

    edges = np.concatenate([corners[:, [i, (i + 1) % 3]] for i in range(3)])
    side_view = edges[:, :, [2, 1]]
    on_both = on_curve(side_view[:, 0]) & on_curve(side_view[:, 1]) & on_curve(side_view.mean(axis=1))
    travels = np.linalg.norm(side_view[:, 1] - side_view[:, 0], axis=1) > 1e-4
    return edges[on_both & travels]


def wheelhouse_roof(edges, arch):
    """Dark strips from the cut edge in to the wall, falling towards the arch's centre."""
    centre = np.array(arch.centre)
    rows = []
    for edge in edges:
        side = np.sign(edge[0, 0])
        outer = edge[:, :3]
        inner = np.column_stack([np.full(2, side * arch.dark_wall_x), fall_inwards(outer[:, [2, 1]], centre)[:, ::-1]])
        corners = np.vstack([outer, inner[::-1]])
        normal = np.cross(corners[1] - corners[0], corners[3] - corners[0])
        normal /= np.linalg.norm(normal)
        towards_wheel = (0, *(centre - outer[0, [2, 1]])[::-1])
        if normal @ towards_wheel < 0:
            corners, normal = corners[::-1], -normal
        vertices = np.column_stack([corners, np.tile(normal, (4, 1)), np.zeros((4, 2))])
        rows += [vertices[[0, 1, 2]], vertices[[0, 2, 3]]]
    return np.array(rows)


def fall_inwards(points, centre):
    reach = centre - points
    return points + reach / np.linalg.norm(reach, axis=1, keepdims=True) * ROOF_FALL


def leg_lines(arch, end):
    """The two legs, moved into the opening by the standoff at one end of the sheets."""
    return [np.array(leg) + (inwards * LEG_STANDOFF[end], 0) for leg, inwards in zip(arch.legs, (1, -1))]


def wheelhouse_sides(arch):
    """Dark sheets over the painted front and rear sides of the well."""
    rows = []
    for by_wall, by_edge, inwards in zip(leg_lines(arch, 'wall'), leg_lines(arch, 'edge'), (1, -1)):
        for i in range(len(by_wall) - 1):
            (az, ay), (bz, by) = by_edge[i], by_edge[i + 1]
            normal = np.array((0, (az - bz) * inwards, (by - ay) * -inwards))
            normal = normal / np.linalg.norm(normal)
            for side in (-1, 1):
                wall_x, outer_x = side * arch.dark_wall_x, side * arch.leg_outer_x
                corners = np.array([(wall_x, ay, by_wall[i, 0]), (outer_x, ay, az),
                                    (outer_x, by, bz), (wall_x, by, by_wall[i + 1, 0])])
                vertices = np.column_stack([corners, np.tile(normal, (4, 1)), np.zeros((4, 2))])
                rows += [vertices[[0, 1, 2]], vertices[[0, 2, 3]]]
    return np.array([facing(row[None], row[0, 3:6])[0] for row in rows])


def wheelhouse_wall(curve, arch):
    """The dark inner side of the well, from the raised roof down to the floor, on both sides."""
    nose_leg, tail_leg = leg_lines(arch, 'wall')
    above = curve[curve[:, 1] > max(nose_leg[0, 1], tail_leg[0, 1])]
    floor = [(leg[-1, 0] + inwards * FLOOR_INSET, arch.floor_y) for leg, inwards in ((tail_leg, -1), (nose_leg, 1))]
    outline = np.vstack([fall_inwards(above, np.array(arch.centre)), tail_leg, floor, nose_leg[::-1]])
    triangles = ear_clip(outline)
    sides = []
    for side in (-1, 1):
        x = side * arch.dark_wall_x
        vertices = np.column_stack([np.full(len(outline), x), outline[:, ::-1],
                                    np.tile((side, 0, 0, 0, 0), (len(outline), 1))])
        sides.append(facing(vertices[triangles], (side, 0, 0)))
    return np.concatenate(sides)


def facing(corners, direction):
    """The same triangles, wound so they face a direction."""
    normal = np.cross(corners[:, 1, :3] - corners[:, 0, :3], corners[:, 2, :3] - corners[:, 0, :3])
    turned = normal @ np.array(direction) < 0
    corners[turned] = corners[turned][:, ::-1]
    return corners


def surface(name, corners):
    """Welded vertices and triangles, without slivers."""
    first, second, third = (corners[:, i, :3] for i in range(3))
    area = np.linalg.norm(np.cross(second - first, third - first), axis=1)
    rows = corners[area > MIN_AREA].astype('<f4').reshape(-1, 8)
    vertices, indices = np.unique(rows, axis=0, return_inverse=True)
    return name, vertices, indices.reshape(-1, 3)


def cut_arches(public, stock_file, panel_folder, arches):
    """Split a stock body file's arches off and write each one's cut panel."""
    path = public / stock_file
    document, binary = read_glb(path)
    primitive = document['meshes'][document['nodes'][0]['mesh']]['primitives'][0]
    vertices = np.hstack([read_accessor(document, binary, primitive['attributes'][column])
                          for column in ('POSITION', 'NORMAL', 'TEXCOORD_0')])
    triangles = stock_triangles(document, binary, arches)
    curves = [smooth_curve(arch.cut) for arch in arches]
    panels = {arch.mesh_name: in_arch(vertices, triangles, arch, curve) for arch, curve in zip(arches, curves)}
    write_glb(path, document, move_to_own_meshes(document, binary, triangles, panels))

    for arch, curve in zip(arches, curves):
        chosen = panels[arch.mesh_name]
        skin = cut_triangles(vertices[triangles[chosen]].astype(float), curve)
        dark = np.concatenate([wheelhouse_roof(cut_edges(skin, curve), arch), wheelhouse_sides(arch),
                               wheelhouse_wall(curve, arch)])
        writer = GlbWriter(document, binary, [LINER])
        writer.write(public / panel_folder / f'{arch.axle}-cut.glb', f'Miata_Cut_Arch_{arch.axle.capitalize()}',
                     [surface(PAINT, skin), surface(LINER['name'], dark)])
        print(f'{arch.axle}: {chosen.sum()} stock triangles, {len(skin)} cut, {len(dark)} dark')
