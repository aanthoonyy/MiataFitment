"""Bring the ND's realistic model down to the plain style of the NA and NB, with an RF roof.

blender -b --python-exit-code 1 --python scripts/restyle-nd-body.py -- <output folder>

Reads models/nd/nd-body-original.glb and writes nd_render.glb (the fixed shell) and
body/nd/<slot>/stock.glb into the output folder. Blender is only used to test what can be seen.

The original's panels are separate pieces, so each is picked by name. Engine, cabin, brakes, lamp
insides and every other triangle that can't be seen from outside are left out, and so are the front
splitter, the blades under the skirts, the exhaust and the antenna. The soft top is replaced by the
retractable fastback of rf_roof.py. Takes about a minute.
"""
import math
import sys
from pathlib import Path

import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
from glb_mesh import GlbWriter, read_accessor, read_glb  # noqa: E402
from rf_roof import BLACK, GLASS, PAINT, build_roof, unit  # noqa: E402

ORIGINAL = ROOT / 'models/nd/nd-body-original.glb'
RUNNING, TAIL, AMBER, MIRROR = 'Miata_Lens_Running', 'Miata_Lens_TailRed', 'Miata_Lens_Amber', 'Miata_Mirror_Glass'
SHELL, FRONT, REAR, SKIRTS, MIRRORS, ROOF = 'shell', 'bumper-front', 'bumper-rear', 'skirts', 'mirrors', 'roof'


def clearcoat(name, color, roughness, **fields):
    return {'name': name, 'doubleSided': True, 'extensions': {'KHR_materials_clearcoat': {'clearcoatFactor': 1}},
            'pbrMetallicRoughness': {'baseColorFactor': [*color, 1], 'metallicFactor': 0, 'roughnessFactor': roughness},
            **fields}


MATERIALS = [
    {'name': BLACK, 'doubleSided': True, 'pbrMetallicRoughness': {
        'baseColorFactor': [.012, .012, .013, 1], 'metallicFactor': 0, 'roughnessFactor': .9}},
    clearcoat(AMBER, (.5, .09, .005), .13),
    # The NA's and NB's lenses get their pattern from a texture; this is the same lens at its average glow.
    clearcoat(RUNNING, (.26, .275, .3), .07, emissiveFactor=[.42, .44, .47]),
    clearcoat(MIRROR, (.014, .0165, .02), .06),
]

# Part of a piece's name, where it goes, its material, and which of its loose bits to keep.
PIECES = (
    ('Hood_101_MI_Exhaust_003', SHELL, PAINT, None),
    ('Trunk_101_MI_Exhaust_006', SHELL, PAINT, None),
    ('Fender_B_101_MI_Rough_plastic_009', SHELL, PAINT, None),
    ('Fender_F_101_MI_1024030001_011', SHELL, PAINT, None),
    ('Fender_F_101_MI_1024030001_013', SHELL, PAINT, None),
    ('Door_FL_101_MI_1024030003', SHELL, PAINT, None),
    ('Door_FR_101_MI_Cabin_006', SHELL, PAINT, None),
    # The windshield's frame, without the roll hoops and washer jets.
    ('Body_101_MI_Glass_In_007', SHELL, PAINT, lambda low, high: high[0] - low[0] > 50),
    ('Body_101_MI_Glass_In_004', SHELL, GLASS, None),
    ('Carwindow_FL', SHELL, GLASS, None),
    ('Door_FL_101_MI_1024030002', SHELL, GLASS, None),
    ('Door_FL_101_MI_1024030012', SHELL, GLASS, None),
    ('Door_FL_101_MI_1024030004', SHELL, BLACK, None),
    # Wheel wells and cowl, without the soft top's rubber seals.
    ('Body_101_MI_Glass_In_006', SHELL, BLACK, lambda low, high: high[0] - low[0] > 50 and high[2] < 20),
    ('Fender_B_101_MI_Rough_plastic_007', SHELL, BLACK, lambda low, high: high[2] < -2),
    ('Fender_F_101_MI_1024030001_012', SHELL, BLACK, None),
    ('Fender_B_101_MI_Rough_plastic_008', SHELL, TAIL, None),
    ('Light_F_101_MI_Light_006', SHELL, RUNNING, None),
    ('Light_B_101_MI_Light_005', SHELL, TAIL, None),
    ('Bumper_F_101_MI_Rough_plastic_007', FRONT, PAINT, None),
    # The tray and arch liners, without the grille's bars and brackets.
    ('Bumper_F_101_MI_Rough_plastic_005', FRONT, BLACK, lambda low, high: high[0] - low[0] > 60),
    # The markers beside the wheel arches are filled in; the bumper keeps its amber lamps.
    ('Bumper_F_101_MI_Rough_plastic_009', FRONT, PAINT, lambda low, high: high[1] < 136),
    ('Bumper_F_101_MI_Rough_plastic_009', FRONT, BLACK, lambda low, high: high[1] > 136),
    ('Ambers', FRONT, AMBER, None),
    ('Bumper_B_101_MI_Rough_plastic_005', REAR, PAINT, None),
    ('Bumper_B_101_MI_Rough_plastic_008', REAR, PAINT, lambda low, high: low[1] > 8),
    ('Bumper_B_101_MI_Rough_plastic_008', REAR, TAIL, lambda low, high: low[1] < 8),
    ('Bumper_B_101_MI_Rough_plastic_004', REAR, BLACK, None),
    ('Diffuser_B_101', REAR, BLACK, None),
    ('SideSkirts_101_MI_Rough_plastic_01.003', SKIRTS, PAINT, None),
    ('SideSkirts_101_MI_Rough_plastic_00.001', SKIRTS, BLACK, None),
    ('SideMirror_L_101_MI_Hight_Gloss_.006', MIRRORS, PAINT, None),
    ('SideMirror_L_101_MI_Hight_Gloss_.008', MIRRORS, PAINT, None),
    ('SideMirror_L_101_MI_Hight_Gloss_.010', MIRRORS, MIRROR, None),
    ('SideMirror_R_101_MI_Mirror_004', MIRRORS, PAINT, None),
    ('SideMirror_R_101_MI_Mirror_005', MIRRORS, PAINT, None),
    ('SideMirror_R_101_MI_Mirror_003', MIRRORS, MIRROR, None),
)
# Pieces that only exist for the left side, or differ between sides: copied across.
MIRRORED = ('Carwindow_FL', 'Door_FL_101_MI_1024030002', 'Door_FL_101_MI_1024030004', 'Door_FL_101_MI_1024030012')

# A plain dark sheet closes the grille, bowed back towards its sides.
GRILLE_Y, GRILLE_SWEEP = 143.4, .008
GRILLE_HALF, GRILLE_LOW, GRILLE_HIGH = 23.5, -20., -6.5

# The floor hung down to the blades that are left out, so it's drawn up behind the painted skirts.
# The front bumper's tray held the splitter and goes up further.
FLOOR_Z, TRAY_Z = -20.7, -19.2

# Directions a triangle is looked at from: (degrees above level, how many round the car).
LOOKS = ((-3, 16), (12, 16), (32, 10), (58, 6), (89, 1))
# Where on a triangle, as shares of its corners: the middle, near the corners and along the edges.
SPOTS = np.array([(1 / 3, 1 / 3, 1 / 3), (.94, .03, .03), (.03, .94, .03), (.03, .03, .94),
                  (.48, .48, .04), (.04, .48, .48), (.48, .04, .48),
                  (.72, .25, .03), (.25, .72, .03), (.03, .72, .25), (.03, .25, .72), (.72, .03, .25), (.25, .03, .72)])
WELD_DECIMALS = 3


def rotation(q):
    x, y, z, w = q
    return np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
                     [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                     [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])


def world_matrices(document):
    matrices = {}

    def walk(index, parent):
        node = document['nodes'][index]
        local = np.eye(4)
        if 'matrix' in node:
            local = np.array(node['matrix']).reshape(4, 4).T
        else:
            local[:3, :3] = rotation(node.get('rotation', (0, 0, 0, 1))) * np.array(node.get('scale', (1, 1, 1)))
            local[:3, 3] = node.get('translation', (0, 0, 0))
        matrices[index] = parent @ local
        for child in node.get('children', ()):
            walk(child, matrices[index])
    for root in document['scenes'][document.get('scene', 0)]['nodes']:
        walk(root, np.eye(4))
    return matrices


def read_pieces(document, binary):
    """Every node's vertex table (position, normal; x across, y forward, z up) and triangles."""
    pieces = {}
    for index, matrix in world_matrices(document).items():
        node = document['nodes'][index]
        if 'mesh' not in node:
            continue
        [primitive] = document['meshes'][node['mesh']]['primitives']
        position = read_accessor(document, binary, primitive['attributes']['POSITION'])
        normal = read_accessor(document, binary, primitive['attributes']['NORMAL'])
        triangles = read_accessor(document, binary, primitive['indices']).reshape(-1, 3).astype(np.int64)
        position = position @ matrix[:3, :3].T + matrix[:3, 3]
        normal = unit(normal @ np.linalg.inv(matrix[:3, :3]))
        if np.linalg.det(matrix[:3, :3]) < 0:
            triangles = triangles[:, ::-1]
        pieces[node['name']] = (np.hstack([v[:, (0, 2, 1)] * (1, -1, 1) for v in (position, normal)]), triangles)
    return pieces


def loose_bits(table, triangles):
    """A number per triangle, the same for triangles that touch."""
    _, weld = np.unique(table[:, :3].round(WELD_DECIMALS), axis=0, return_inverse=True)
    welded = weld.reshape(-1)[triangles]
    label = np.arange(welded.max() + 1)
    while True:
        lowest = label.copy()
        np.minimum.at(lowest, welded.ravel(), np.repeat(label[welded].min(1), 3))
        lowest = lowest[lowest]
        if (lowest == label).all():
            return label[welded[:, 0]]
        label = lowest


def pick(pieces, key, keep):
    [name] = [name for name in pieces if key in name]
    table, triangles = pieces[name]
    if keep is None:
        return table, triangles
    bits = loose_bits(table, triangles)
    chosen = np.zeros(len(triangles), bool)
    for bit in np.unique(bits):
        points = table[triangles[bits == bit].ravel(), :3]
        if keep(points.min(0), points.max(0)):
            chosen |= bits == bit
    assert chosen.any(), key
    return table, triangles[chosen]


def across(table, triangles):
    return table * (-1, 1, 1, -1, 1, 1), triangles[:, ::-1]


def facing(table, triangles):
    """The triangles turned to face the way they are shaded."""
    corners = table[triangles, :3]
    normal = np.cross(corners[:, 1] - corners[:, 0], corners[:, 2] - corners[:, 0])
    backward = (normal * table[triangles, 3:].sum(1)).sum(1) < 0
    return np.where(backward[:, None], triangles[:, ::-1], triangles)


def grille():
    x = np.linspace(-GRILLE_HALF, GRILLE_HALF, 21)
    y = GRILLE_Y - GRILLE_SWEEP * x ** 2
    normal = unit(np.c_[2 * GRILLE_SWEEP * x, np.ones(21), np.zeros(21)])
    table = np.vstack([np.c_[x, y, np.full(21, z), normal] for z in (GRILLE_LOW, GRILLE_HIGH)])
    a = np.arange(20)
    return table, np.vstack((np.c_[a + 1, a, a + 21], np.c_[a + 1, a + 21, a + 22]))


def body_surface(surfaces):
    """The painted body's height and normal under a point seen from above."""
    points, faces, start = [], [], 0
    for table, triangles in surfaces:
        points += table[:, :3].tolist()
        faces += (triangles + start).tolist()
        start += len(table)
    tree = BVHTree.FromPolygons(points, faces)

    def body_at(x, y):
        # The body's small steps would show in the roof, so its slope is averaged over a few inches.
        height = tree.ray_cast(Vector((x, y, 40)), Vector((0, 0, -1)))[0].z
        around = [tree.ray_cast(Vector((x + i, y + j, 40)), Vector((0, 0, -1)))[1] for i in (-.4, 0, .4) for j in (-1, 0, 1)]
        return height, unit(np.sum([n * math.copysign(1, n.z) for n in around if n and abs(n.z) > .3], axis=0))
    return body_at


def header_edge(table, triangles):
    """The windshield frame's rear edge from the middle outward, as points."""
    points = table[np.unique(triangles)]
    # The frame folds down there; the row of points on the fold leans back a little.
    fold = ((points[:, 0] > -.01) & (points[:, 1] < 66.4) & (points[:, 2] > 17.5)
            & (np.abs(points[:, 4] + .2) < .12) & (points[:, 5] > .8))
    return np.unique(points[fold, :3].round(3), axis=0)


def deck_edge(table, triangles):
    """The front edge of the deck behind the rear window, on the +x side, with normals."""
    points = table[np.unique(triangles)]
    result = []
    for x in np.r_[0, np.arange(2, 25, 1.)]:
        near = points[(np.abs(points[:, 0] - x) < 2.2) & (points[:, 2] > 7.4) & (points[:, 5] > .8)
                      & (points[:, 1] < 25)]
        result.append((x, *near[np.argmax(near[:, 1] - 3 * np.abs(near[:, 0] - x) * .1)][1:3]))
    result = np.array(result)
    y = np.polyval(np.polyfit(result[:, 0], result[:, 1], 5), result[:, 0])
    z = np.polyval(np.polyfit(result[:, 0], result[:, 2], 4), result[:, 0])
    slope = np.gradient(z, result[:, 0])
    return np.hstack((np.c_[result[:, 0], y - 1.2, z], unit(np.c_[-slope, np.full(len(z), .1), np.ones(len(z))])))


def seen(surfaces):
    """Which triangles can be seen from anywhere round the car, for each surface."""
    points, faces, start = [], [], 0
    for table, triangles in surfaces:
        points.append(table[:, :3])
        faces.append(triangles + start)
        start += len(table)
    points, faces = np.vstack(points), np.vstack(faces)
    tree = BVHTree.FromPolygons(points.tolist(), faces.tolist())
    looks = [Vector((math.cos(turn) * math.cos(up), math.sin(turn) * math.cos(up), math.sin(up)))
             for height, count in LOOKS for up in [math.radians(height)]
             for turn in (np.arange(count) + .5) * 2 * math.pi / count]
    corners = points[faces]
    normals = unit(np.cross(corners[:, 1] - corners[:, 0], corners[:, 2] - corners[:, 0]))
    visible = np.zeros(len(faces), bool)
    for i, normal in enumerate(normals):
        side = Vector(normal)
        spots = [Vector(spot) for spot in SPOTS @ corners[i]]
        visible[i] = any(tree.ray_cast(spot + side * math.copysign(.01, side.dot(look)), look)[0] is None
                         for spot in spots for look in looks if abs(side.dot(look)) > .03)
    return np.split(visible, np.cumsum([len(t) for _, t in surfaces])[:-1])


def main():
    output = Path(sys.argv[sys.argv.index('--') + 1])
    document, binary = read_glb(ORIGINAL)
    pieces = read_pieces(document, binary)
    parts = []
    for key, slot, material, keep in PIECES:
        table, triangles = pick(pieces, key, keep)
        if material == BLACK:
            table = table.copy()
            table[:, 2] = np.maximum(table[:, 2], TRAY_Z if slot == FRONT else FLOOR_Z)
        parts.append((slot, material, table, triangles))
        if key in MIRRORED:
            parts.append((slot, material, *across(table, triangles)))
    parts.append((FRONT, BLACK, *grille()))

    fenders, trunk, window = (pick(pieces, key, None) for key in (PIECES[2][0], PIECES[1][0], 'Carwindow_FL'))
    frame = pick(pieces, 'Body_101_MI_Glass_In_007', PIECES[7][3])
    for material, skin in build_roof(body_surface((fenders, trunk)), header_edge(*frame), deck_edge(*fenders),
                                      window[0]):
        table, triangles = skin.vertices, facing(skin.vertices, skin.triangles)
        for table, triangles in ((table, triangles), across(table, triangles)):
            if len(triangles):
                parts.append((ROOF, material, table, triangles))

    # The roof overlaps the rear fenders' large triangles, which show only slivers beside it.
    kept = [(slot, material, table, triangles if slot == ROOF or table is fenders[0] else triangles[mask]) for (slot, material, table, triangles), mask
            in zip(parts, seen([part[2:] for part in parts]), strict=True)]
    for slot in (SHELL, FRONT, REAR, SKIRTS, MIRRORS, ROOF):
        surfaces = {}
        for where, material, table, triangles in kept:
            if where != slot or not len(triangles):
                continue
            tables, faces = surfaces.setdefault(material, ([], []))
            faces.append(triangles + sum(len(t) for t in tables))
            tables.append(np.hstack((table[:, (0, 2, 1)] * (1, 1, -1), table[:, (3, 5, 4)] * (1, 1, -1),
                                     np.zeros((len(table), 2)))))
        surfaces = [(name, np.vstack(tables), np.vstack(faces)) for name, (tables, faces) in surfaces.items()]
        path = output / ('nd_render.glb' if slot == SHELL else f'body/nd/{slot}/stock.glb')
        path.parent.mkdir(parents=True, exist_ok=True)
        own = {material['name'] for material in MATERIALS}
        source = {**document, 'materials': [m for m in document['materials'] if m['name'] not in own]}
        GlbWriter(source, binary, MATERIALS).write(path, 'ND_Body_Shell' if slot == SHELL else f'ND_Stock_{slot}', surfaces)
        print(path, path.stat().st_size // 1024, 'KB', sum(len(s[2]) for s in surfaces), 'triangles')


main()
