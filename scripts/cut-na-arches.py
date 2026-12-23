"""Open up the NA's wheel arches for wide flares, without a second body.

python3 scripts/cut-na-arches.py public

The arch triangles of the stock front fenders and of the shell's rear quarters move into a mesh of
their own, so the app can hide them. No vertex is touched, so the stock car looks the same. Two small
panels stand in for them: the same triangles cut along the curves in arch_curves.py, and a dark
wheelhouse behind the opening. Safe to repeat; run it again after exporting the .blend.
"""
import json
import struct
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from arch_curves import FRONT_CUT, REAR_CUT, cut_triangles, ear_clip, inside, smooth_curve  # noqa: E402
from glb_mesh import CHUNK, HEADER, GlbWriter, read_accessor, read_glb  # noqa: E402

PAINT = 'Miata_Paint_ClassicRed'
LINER = {'name': 'Miata_Wheelhouse', 'doubleSided': True, 'pbrMetallicRoughness': {
    'baseColorFactor': [.005, .005, .005, 1], 'metallicFactor': 0, 'roughnessFactor': 1}}

# The flat inner side of the wheel well is part of the car's floor and stays.
INNER_WALL_X = {'front': 20.963, 'rear': 22.51}
WALL_TOLERANCE = .01
# The dark wall stands just in front of the painted one, far enough for the depth buffer to tell.
WALL_STANDOFF = .15
# The wheelhouse roof falls towards the engine, to pass under the hood and the headlight bucket.
ROOF_FALL = 1.5
ARCH_CENTRE = {'front': (-118.4, -10), 'rear': (-26.6, -10)}
# The edge of the stock opening below the cut, as (z, y), from the cut down: the leg towards the nose
# and the one towards the tail. Dark sheets hang just inside them, over the painted sides of the well.
LEGS = {
    'front': ([(-129.6, -7.1), (-130.3, -7.7), (-131.8, -11.2), (-132.7, -14.5), (-132.9, -15.6)],
              [(-109.8, -5.7), (-107.6, -8.4), (-107, -9.5), (-106.2, -11.4), (-105.3, -14.8), (-104.9, -16.8),
               (-104.6, -18.8)]),
    'rear': ([(-37, -5.7), (-37.7, -6.7), (-39.2, -10.4), (-39.9, -14), (-40.4, -18.8)],
             [(-17.4, -4.6), (-16.3, -5.1), (-15.1, -6.6), (-13.7, -8.9), (-12.5, -11.6), (-11.8, -14.5),
              (-11.7, -15.4)]),
}
# The painted sides close in towards the wall, so the sheets do too.
LEG_STANDOFF = {'edge': .2, 'wall': .8}
# The sheets stop short of the arch's edge, which stays painted.
LEG_OUTER_X = 30.6
# The wall's bottom corners are cut back, or they would show below the bumpers.
FLOOR_Y, FLOOR_INSET = -19.8, 4
PARTS = (('front', 'body/na/fenders-front/stock.glb', FRONT_CUT), ('rear', 'na_render.glb', REAR_CUT))
SAMPLES_PER_SIDE = 12
MIN_AREA = 1e-7


def write_glb(path, document, binary):
    text = json.dumps(document, separators=(',', ':')).encode()
    text += b' ' * (-len(text) % 4)
    length = HEADER.size + 2 * CHUNK.size + len(text) + len(binary)
    path.write_bytes(HEADER.pack(b'glTF', 2, length) + CHUNK.pack(len(text), b'JSON') + text
                     + struct.pack('<I4s', len(binary), b'BIN\0') + binary)


def stock_triangles(document, binary, mesh_name):
    """The painted mesh with its arch panel put back, if an earlier run took it out."""
    nodes = [node for node in document['nodes'] if node['name'] == mesh_name]
    panels = {document['nodes'][0]['mesh'], *(node['mesh'] for node in nodes)}
    indices = [read_accessor(document, binary, document['meshes'][mesh]['primitives'][0]['indices'])
               for mesh in sorted(panels)]
    return np.concatenate(indices).reshape(-1, 3)


def touches(corners, curve):
    """Which triangles reach into the closed curve, tested on a grid of points over each."""
    steps = np.arange(SAMPLES_PER_SIDE + 1)
    weights = np.array([(a, b, SAMPLES_PER_SIDE - a - b) for a in steps for b in steps if a + b <= SAMPLES_PER_SIDE])
    points = np.einsum('sc,tcv->tsv', weights / SAMPLES_PER_SIDE, corners[:, :, [2, 1]])
    return inside(points.reshape(-1, 2), curve).reshape(len(corners), -1).any(axis=1)


def in_arch(vertices, triangles, axle, curve):
    corners = vertices[triangles]
    across = np.abs(corners[:, :, 0])
    near = across.min(axis=1) > INNER_WALL_X[axle] - WALL_TOLERANCE
    wall = across.max(axis=1) < INNER_WALL_X[axle] + WALL_TOLERANCE
    chosen = near & ~wall
    chosen[chosen] = touches(corners[chosen], curve)
    return chosen


def move_to_own_mesh(document, binary, triangles, chosen, name):
    """The same file, with the chosen triangles last in the index buffer and in a mesh of their own."""
    primitive = document['meshes'][document['nodes'][0]['mesh']]['primitives'][0]
    accessor = document['accessors'][primitive['indices']]
    view = document['bufferViews'][accessor['bufferView']]
    ordered = np.concatenate([triangles[~chosen], triangles[chosen]]).astype('<u2').tobytes()
    start = view['byteOffset']
    accessor['count'] = int(3 * (~chosen).sum())
    moved = {**accessor, 'byteOffset': accessor['count'] * 2, 'count': int(3 * chosen.sum())}
    node = next((node for node in document['nodes'] if node['name'] == name), None)
    if node:
        document['accessors'][document['meshes'][node['mesh']]['primitives'][0]['indices']] = moved
    else:
        document['accessors'].append(moved)
        document['meshes'].append({'name': name, 'primitives': [
            {**primitive, 'indices': len(document['accessors']) - 1}]})
        document['scenes'][0]['nodes'].append(len(document['nodes']))
        document['nodes'].append({'mesh': len(document['meshes']) - 1, 'name': name})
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


def wheelhouse_roof(edges, axle):
    """Dark strips from the cut edge in to the wall, falling towards the arch's centre."""
    wall_x = INNER_WALL_X[axle] + WALL_STANDOFF
    centre = np.array(ARCH_CENTRE[axle])
    rows = []
    for edge in edges:
        side = np.sign(edge[0, 0])
        outer = edge[:, :3]
        inner = np.column_stack([np.full(2, side * wall_x), fall_inwards(outer[:, [2, 1]], centre)[:, ::-1]])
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


def leg_lines(axle, end):
    """The two legs, moved into the opening by the standoff at one end of the sheets."""
    return [np.array(leg) + (inwards * LEG_STANDOFF[end], 0) for leg, inwards in zip(LEGS[axle], (1, -1))]


def wheelhouse_sides(axle):
    """Dark sheets over the painted front and rear sides of the well."""
    rows = []
    for by_wall, by_edge, inwards in zip(leg_lines(axle, 'wall'), leg_lines(axle, 'edge'), (1, -1)):
        for i in range(len(by_wall) - 1):
            (az, ay), (bz, by) = by_edge[i], by_edge[i + 1]
            normal = np.array((0, (az - bz) * inwards, (by - ay) * -inwards))
            normal = normal / np.linalg.norm(normal)
            for side in (-1, 1):
                wall_x, outer_x = side * (INNER_WALL_X[axle] + WALL_STANDOFF), side * LEG_OUTER_X
                corners = np.array([(wall_x, ay, by_wall[i, 0]), (outer_x, ay, az),
                                    (outer_x, by, bz), (wall_x, by, by_wall[i + 1, 0])])
                vertices = np.column_stack([corners, np.tile(normal, (4, 1)), np.zeros((4, 2))])
                rows += [vertices[[0, 1, 2]], vertices[[0, 2, 3]]]
    return np.array([facing(row[None], row[0, 3:6])[0] for row in rows])


def wheelhouse_wall(curve, axle):
    """The dark inner side of the well, from the raised roof down to the floor, on both sides."""
    nose_leg, tail_leg = leg_lines(axle, 'wall')
    above = curve[curve[:, 1] > max(nose_leg[0, 1], tail_leg[0, 1])]
    floor = [(leg[-1, 0] + inwards * FLOOR_INSET, FLOOR_Y) for leg, inwards in ((tail_leg, -1), (nose_leg, 1))]
    outline = np.vstack([fall_inwards(above, np.array(ARCH_CENTRE[axle])), tail_leg, floor, nose_leg[::-1]])
    triangles = ear_clip(outline)
    sides = []
    for side in (-1, 1):
        x = side * (INNER_WALL_X[axle] + WALL_STANDOFF)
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


def cut_arch(public, axle, stock_file, curve_points):
    path = public / stock_file
    document, binary = read_glb(path)
    name = f'Miata_Arch_{axle.capitalize()}'
    primitive = document['meshes'][document['nodes'][0]['mesh']]['primitives'][0]
    vertices = np.hstack([read_accessor(document, binary, primitive['attributes'][column])
                          for column in ('POSITION', 'NORMAL', 'TEXCOORD_0')])
    triangles = stock_triangles(document, binary, name)
    curve = smooth_curve(curve_points)
    chosen = in_arch(vertices, triangles, axle, curve)
    write_glb(path, document, move_to_own_mesh(document, binary, triangles, chosen, name))

    skin = cut_triangles(vertices[triangles[chosen]].astype(float), curve)
    dark = np.concatenate([wheelhouse_roof(cut_edges(skin, curve), axle), wheelhouse_sides(axle),
                           wheelhouse_wall(curve, axle)])
    writer = GlbWriter(document, binary, [LINER])
    writer.write(public / f'body/na/arches/{axle}-cut.glb', f'Miata_Cut_Arch_{axle.capitalize()}',
                 [surface(PAINT, skin), surface(LINER['name'], dark)])
    print(f'{axle}: {chosen.sum()} stock triangles, {len(skin)} cut, {len(dark)} dark')


for part in PARTS:
    cut_arch(Path(sys.argv[1]), *part)
