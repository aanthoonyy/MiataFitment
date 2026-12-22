"""Cut the NB's stock bumpers, side skirts, mirrors and hardtop out of its one-piece body.

python3 scripts/split-nb-body.py <output folder>

Reads models/nb/nb-body-original.glb, the untouched body, and writes nb_render.glb (the fixed
shell) and body/nb/<slot>/stock.glb into the output folder. Rerunning gives the same files.

The body is one connected surface whose edges already follow the car's panel lines, so each
panel is flooded out from a seed up to its seam. Only the front bumper's last inch before the
wheel arch has no edge to follow; two edges are split there. Vertices are never moved or
reshaded, so the shell plus every stock part is the original surface.

The openings are then closed behind the panels: dark sheets where the bumpers and skirts were,
door skin where the mirrors stood. The hardtop's opening stays open, as there is no interior.
"""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from glb_mesh import GlbWriter, read_glb, read_surfaces  # noqa: E402

ORIGINAL = Path(__file__).resolve().parents[1] / 'models/nb/nb-body-original.glb'
ORIGINAL_NODE = 'NB_Body'
ORIGINAL_FACES = 4264
SHELL = 'shell'
PAINT = 'Miata_Paint_ClassicRed'
BACKING = 'Miata_Underbody_Black'
BACKING_MATERIAL = {'name': BACKING, 'doubleSided': True, 'pbrMetallicRoughness': {
    'baseColorFactor': [.012, .012, .013, 1], 'metallicFactor': 0, 'roughnessFactor': .9}}

# Inches: x across the car (+x side given, the other side mirrored), y forward, z up.
# How far a listed point may sit from its vertex; the two sides differ by up to this.
SNAP_IN = .06
# Vertices closer than this are one point, split only for shading.
WELD_DECIMALS = 3

# Edges split where the front bumper's seam runs on to the wheel arch: (end, end, seam height).
ARCH_LIP_CORNER = (32.56, 130.15, -7.27)
ARCH_SPLITS = (
    (ARCH_LIP_CORNER, (32.60, 130.25, -5.63), -6.23),
    (ARCH_LIP_CORNER, (32.81, 128.86, -5.83), -6.20),
)
SEAM_ON_FLARE = (32.576, 130.218, -6.23)
SEAM_ON_ARCH = (32.75, 129.193, -6.20)

# Every step of a seam is one edge of the body.
FRONT_TOP = (
    # Bottom of the hood's shut line.
    (0, 146.77, -5.31), (7.80, 146.33, -5.35), (13.07, 145.58, -5.56), (15.17, 145.30, -5.55),
    # Under the headlight lens.
    (15.21, 145.36, -3.48), (15.37, 145.59, -4.25), (15.62, 145.85, -4.89), (16.33, 145.87, -5.38),
    (18.29, 145.38, -5.80), (22.66, 143.67, -6.04), (26.59, 140.93, -5.89), (28.16, 138.62, -5.43),
    # Fender joint.
    (28.50, 138.57, -5.74), (28.67, 138.66, -5.91), (29.89, 136.49, -5.90),
)
FRONT_ARCH = (
    (31.69, 132.92, -6.42), (32.40, 131.09, -6.25), SEAM_ON_FLARE, SEAM_ON_ARCH, ARCH_LIP_CORNER,
    (32.15, 131.41, -9.44), (31.45, 132.73, -12.57), (31.36, 132.94, -13.29), (31.40, 133.28, -14.79),
    (31.39, 133.34, -15.28), (30.47, 133.46, -17.92),
)
FRONT_FLOOR = ((28.85, 133.34, -20.14), (21.55, 133.25, -21.09), (0, 133.25, -20.14))
REAR_TOP = (
    # Under the trunk lid's edge, then the bottom of its shut line.
    (0, -3.10, 2.11), (10.86, -3.17, 1.76), (11.95, -4.88, 1.43), (12.30, -3.57, 1.39), (16.51, -2.76, 1.21),
    # Bottom of the gap around the tail light.
    (16.66, -2.74, 1.18), (16.62, -2.79, 1.04), (16.26, -3.07, .38), (15.91, -3.37, -.93), (15.99, -3.28, -2.45),
    (16.62, -3.07, -3.35), (17.46, -2.85, -3.88), (18.88, -2.50, -4.20), (21.90, -1.60, -4.28),
    (24.87, -.26, -4.31), (26.93, 1.38, -4.25), (28.21, 3.05, -3.98), (28.96, 2.94, -3.65),
    # Quarter panel joint.
    (30.48, 6.23, -4.69), (32.24, 11.96, -4.79),
)
REAR_ARCH = (
    (33.21, 14.77, -5.31), (33.23, 15.72, -5.76), (32.85, 14.03, -8.10), (32.30, 12.95, -10.81),
    (32.11, 12.62, -12.12), (32.29, 12.29, -13.81), (32.26, 12.21, -14.82), (31.44, 12.14, -17.34),
)
REAR_FLOOR = ((29.83, 12.36, -18.99), (22.17, 12.50, -20.22), (0, 12.48, -18.99))
SILL_TOP = (
    (31.95, 40.57, -18.73), (31.99, 44.45, -18.68), (31.23, 53.45, -18.72), (31.12, 54.72, -18.74),
    (31.33, 87.56, -19.08), (31.09, 102.42, -19.11), (31.05, 102.95, -19.11), (30.71, 104.12, -18.97),
)
SILL_FRONT_END = ((27.73, 103.65, -21.10), (27.56, 103.62, -21.93))
SILL_FLOOR = ((21.73, 103.74, -22.78), (22.01, 40.22, -22.90))
SILL_REAR_END = ((27.29, 40.53, -21.92), (27.65, 40.52, -20.80))
MIRROR_OUTER = (
    (30.03, 78.42, 4.19), (31.07, 78.43, 3.95), (31.08, 78.42, 3.94), (31.35, 76.80, 3.90), (31.51, 76.30, 3.87),
    (31.52, 74.95, 3.88), (31.40, 74.36, 3.91), (30.47, 74.51, 4.13),
)
MIRROR_INNER = ((30.03, 78.42, 4.19), (29.67, 77.15, 4.28), (30.47, 74.51, 4.13))
ROOF_SEAM = (
    # Windshield header.
    (0, 75.30, 20.15), (11.32, 74.76, 19.91), (19.94, 73.82, 18.78), (21.52, 73.97, 18.03), (23.65, 71.39, 17.23),
    # Around the door glass.
    (23.50, 69.69, 17.64), (23.41, 69.63, 17.42), (23.09, 56.18, 18.14), (23.37, 47.50, 17.54),
    (23.74, 47.08, 16.52), (25.43, 47.66, 12.16), (27.60, 48.68, 5.65), (28.58, 48.62, 5.31),
    # Foot of the hardtop on the rear deck.
    (28.57, 37.11, 6.10), (27.01, 31.25, 6.56), (25.08, 28.51, 6.83), (18.95, 24.82, 7.38), (11.72, 22.73, 7.72),
    (0, 21.63, 7.81),
)

SEAMS = {
    'bumper-front': FRONT_TOP + FRONT_ARCH + FRONT_FLOOR,
    'bumper-rear': REAR_TOP + REAR_ARCH + REAR_FLOOR,
    'skirts': SILL_TOP + SILL_FRONT_END + SILL_FLOOR + SILL_REAR_END + SILL_TOP[:1],
    'mirrors': MIRROR_OUTER + MIRROR_INNER[1::-1],
    'roof': ROOF_SEAM,
}
# A vertex well inside each panel, where its flood starts.
SEEDS = {
    'bumper-front': (23.50, 146.31, -9.42),
    'bumper-rear': (30.47, 5.84, -10.78),
    'skirts': (27.66, 103.07, -21.09),
    'mirrors': (31.92, 74.22, 4.41),
    'roof': (12.10, 56.21, 22.24),
}
# Sheets closing the openings, each between two chains of points. The bumpers' stop short of
# the arches, whose own walls close the rest. Each chain is moved a little into the car, or the
# dark sheet would show as specks along the seam when the stock panel is on.
FLUSH = (0, 0, 0)
CLOSURES = (
    (BACKING, (FRONT_TOP, (0, -.2, 0)), (FRONT_FLOOR[::-1], (0, .2, .2))),
    (BACKING, (REAR_TOP, (0, .2, 0)), (REAR_FLOOR[::-1], (0, -.2, .2))),
    # The sill's ends also move in from the wheel arches.
    (BACKING, (SILL_TOP, 4 * ((-.2, .3, 0),) + 4 * ((-.2, -.3, 0),)),
     (SILL_FLOOR[::-1], ((-.2, .3, .2), (-.2, -.3, .2)))),
    (PAINT, (MIRROR_OUTER, FLUSH), (MIRROR_INNER, FLUSH)),
)


class Body:
    """The original surfaces with their shading splits welded, so panels can be traced."""

    def __init__(self, surfaces):
        self.names = [name for name, _, _ in surfaces]
        self.vertices = [vertices.astype(np.float64) for _, vertices, _ in surfaces]
        self.triangles = [triangles for _, _, triangles in surfaces]
        self.weld()

    def weld(self):
        points, lookup = [], {}
        self.welded = []
        for vertices, triangles in zip(self.vertices, self.triangles):
            ids = np.empty(len(vertices), int)
            for index, (x, y, z) in enumerate(vertices[:, :3]):
                key = tuple(np.round((x, y, z), WELD_DECIMALS) + 0.)
                if key not in lookup:
                    lookup[key] = len(points)
                    points.append((x, -z, y))
                ids[index] = lookup[key]
            self.welded.append(ids[triangles])
        self.points = np.array(points)
        self.faces = np.vstack(self.welded)
        self.edges = {}
        for face, corners in enumerate(self.faces.tolist()):
            for edge in zip(corners, corners[1:] + corners[:1]):
                self.edges.setdefault(frozenset(edge), []).append(face)

    def vertex(self, point, side):
        distances = np.linalg.norm(self.points - np.array(point) * (side, 1, 1), axis=1)
        if distances.min() > SNAP_IN:
            raise RuntimeError(f'No body vertex at {point} on side {side}')
        return int(distances.argmin())

    def split_edge(self, start, end, height, side):
        """Put a vertex on an edge at the given height, in every triangle that shares it."""
        ends = [self.vertex(point, side) for point in (start, end)]
        low, high = self.points[ends][:, 2]
        fraction = (height - low) / (high - low)
        for surface, faces in enumerate(self.welded):
            cut = [index for index, face in enumerate(faces) if set(ends) <= set(face.tolist())]
            for index in cut:
                self._split_face(surface, index, ends, fraction)
        self.weld()

    def _split_face(self, surface, index, ends, fraction):
        corners = self.triangles[surface][index].copy()
        welded = self.welded[surface][index].tolist()
        start, end = (welded.index(vertex) for vertex in ends)
        table = self.vertices[surface]
        added = table[corners[start]] * (1 - fraction) + table[corners[end]] * fraction
        added[3:6] /= np.linalg.norm(added[3:6])
        middle = len(table)
        self.vertices[surface] = np.vstack([table, added])
        first, second = corners.copy(), corners.copy()
        first[end], second[start] = middle, middle
        self.triangles[surface][index] = first
        self.triangles[surface] = np.vstack([self.triangles[surface], second])

    def seam_edges(self, seam):
        edges = set()
        for side in (1, -1):
            path = [self.vertex(point, side) for point in seam]
            for edge in map(frozenset, zip(path, path[1:])):
                if edge not in self.edges:
                    raise RuntimeError(f'The seam leaves the body\'s edges at {self.points[list(edge)].round(2)}')
                edges.add(edge)
        return edges

    def flood(self, seed_faces, seam):
        reached, waiting = set(seed_faces), list(seed_faces)
        while waiting:
            corners = self.faces[waiting.pop()].tolist()
            for edge in map(frozenset, zip(corners, corners[1:] + corners[:1])):
                if edge in seam:
                    continue
                fresh = set(self.edges[edge]) - reached
                reached |= fresh
                waiting += fresh
        return reached


def panel_faces(body, slot):
    """The faces of one panel; its seam must have the panel on exactly one side all the way."""
    seam = body.seam_edges(SEAMS[slot])
    seeds = [body.vertex(SEEDS[slot], side) for side in (1, -1)]
    inside = body.flood(np.flatnonzero(np.isin(body.faces, seeds).any(axis=1)).tolist(), seam)
    for edge in seam:
        if not 0 < len(inside & set(body.edges[edge])) < len(body.edges[edge]):
            raise RuntimeError(f'The {slot} seam leaks at {body.points[list(edge)].round(2)}')
    return inside


def label_faces(body):
    labels = np.full(len(body.faces), SHELL, dtype=object)
    for slot in SEAMS:
        inside = list(panel_faces(body, slot))
        if (labels[inside] != SHELL).any():
            raise RuntimeError(f'The {slot} panel overlaps another')
        labels[inside] = slot
    return labels


def panel_surfaces(body, labels, slot):
    surface_starts = np.cumsum([len(triangles) for triangles in body.triangles])[:-1]
    return [(name, vertices, triangles[mask == slot]) for name, vertices, triangles, mask in
            zip(body.names, body.vertices, body.triangles, np.split(labels, surface_starts))]


def strip(first, second):
    """Triangles between two chains of points, always taking the shorter diagonal."""
    i = j = 0
    triangles = []
    while i < len(first) - 1 or j < len(second) - 1:
        onward = [np.inf, np.inf]
        if i < len(first) - 1:
            onward[0] = np.linalg.norm(first[i + 1] - second[j])
        if j < len(second) - 1:
            onward[1] = np.linalg.norm(second[j + 1] - first[i])
        if onward[0] <= onward[1]:
            triangles.append((first[i], first[i + 1], second[j]))
            i += 1
        else:
            triangles.append((first[i], second[j + 1], second[j]))
            j += 1
    # Chains that share an end leave slivers without area there.
    return [np.array(triangle) for triangle in triangles if len({tuple(point) for point in triangle}) == 3]


def shell_normals(body, labels, triangle):
    """The shading the shell already has at these points, so a patch blends into it."""
    normals = []
    for point in triangle:
        vertex = int(np.linalg.norm(body.points - point, axis=1).argmin())
        found = [body.vertices[surface][corner, 3:6]
                 for surface, (triangles, welded, mask) in enumerate(zip(
                     body.triangles, body.welded, np.split(labels, np.cumsum(list(map(len, body.triangles)))[:-1])))
                 for corner in triangles[(welded == vertex) & (mask == SHELL)[:, None]]]
        total = np.sum(found, axis=0)
        normals.append(total / np.linalg.norm(total))
    return np.array(normals)


def closure_surface(body, labels, material, first, second):
    rows = []
    for side in (1, -1):
        chains = [np.array([body.points[body.vertex(point, side)] for point in chain]) + np.array(inset) * (side, 1, 1)
                  for chain, inset in (first, second)]
        for triangle in strip(*chains):
            if material == PAINT:
                normals = shell_normals(body, labels, triangle)
            else:
                across = np.cross(triangle[1] - triangle[0], triangle[2] - triangle[0])
                normals = np.tile((across / np.linalg.norm(across))[[0, 2, 1]] * (1, 1, -1), (3, 1))
            facing = np.cross(triangle[1] - triangle[0], triangle[2] - triangle[0])[[0, 2, 1]] * (1, 1, -1)
            order = [0, 1, 2] if facing @ normals.sum(axis=0) > 0 else [0, 2, 1]
            positions = triangle[:, [0, 2, 1]] * (1, 1, -1)
            rows.append(np.hstack([positions, normals, np.zeros((3, 2))])[order])
    table = np.vstack(rows)
    return material, table, np.arange(len(table)).reshape(-1, 3)


def merged(surfaces):
    """Surfaces of the same material joined, so the app draws each material once."""
    joined = {}
    for name, vertices, triangles in surfaces:
        if name in joined:
            table, faces = joined[name]
            vertices, triangles = np.vstack([table, vertices]), np.vstack([faces, triangles + len(table)])
        joined[name] = vertices, triangles
    return [(name, *surface) for name, surface in joined.items()]


def read_original():
    document, binary = read_glb(ORIGINAL)
    surfaces = read_surfaces(document, binary)
    faces = sum(len(triangles) for _, _, triangles in surfaces)
    if document['nodes'][0]['name'] != ORIGINAL_NODE or faces != ORIGINAL_FACES:
        raise SystemExit(f'{ORIGINAL} is already split or is not the original body ({faces} faces). '
                         'Restore it from git before running this again.')
    return document, binary, surfaces


def main():
    output = Path(sys.argv[1]).resolve()
    document, binary, surfaces = read_original()
    body = Body(surfaces)
    for side in (1, -1):
        for start, end, height in ARCH_SPLITS:
            body.split_edge(start, end, height, side)
    labels = label_faces(body)
    closures = [closure_surface(body, labels, *closure) for closure in CLOSURES]

    shell = merged(panel_surfaces(body, labels, SHELL) + closures)
    GlbWriter(document, binary, [BACKING_MATERIAL]).write(output / 'nb_render.glb', 'NB_Body_Shell', shell)
    for slot in SEAMS:
        path = output / f'body/nb/{slot}/stock.glb'
        GlbWriter(document, binary).write(path, f'NB_Stock_{slot}', panel_surfaces(body, labels, slot))
    counts = {slot: int((labels == slot).sum()) for slot in (SHELL, *SEAMS)}
    added = sum(len(triangles) for _, _, triangles in closures)
    print(f'{ORIGINAL_FACES} faces, {len(labels)} after the seam splits: {counts}; {added} closing faces added')


main()
