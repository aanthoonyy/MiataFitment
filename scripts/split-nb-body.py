"""Cut the NB's stock bumpers, side skirts, mirrors and hardtop out of its one-piece body.

python3 scripts/split-nb-body.py <output folder>

Reads models/nb/nb-body-original.glb, the untouched body, and writes nb_render.glb (the fixed
shell) and body/nb/<slot>/stock.glb into the output folder. Rerunning gives the same files.

The body is one connected surface whose edges already follow the car's panel lines, so each
panel is flooded out from a seed up to its seam. Only the front bumper's last inch before the
wheel arch has no edge to follow; two edges are split there.

The original has few, large triangles. nb_smooth.py rebuilds its +x side as a dense, evenly curved
surface and the other side is its mirror image. Panels keep the same vertices along their seams,
so the shell and the stock parts close without gaps. Takes about a minute.

The openings are then closed behind the panels: dark sheets where the bumpers and skirts were,
door skin where the mirrors stood. The hardtop's opening stays open, as there is no interior.
"""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from glb_mesh import GlbWriter, read_glb, read_surfaces  # noqa: E402
from nb_smooth import CENTRE_IN, LONGEST_IN, Edges, SmoothHalf  # noqa: E402

ORIGINAL = Path(__file__).resolve().parents[1] / 'models/nb/nb-body-original.glb'
ORIGINAL_NODE = 'NB_Body'
ORIGINAL_FACES = 4264
SHELL = 'shell'
PAINT = 'Miata_Paint_ClassicRed'
BACKING = 'Miata_Underbody_Black'
BACKING_MATERIAL = {'name': BACKING, 'doubleSided': True, 'pbrMetallicRoughness': {
    'baseColorFactor': [.012, .012, .013, 1], 'metallicFactor': 0, 'roughnessFactor': .9}}

# Lenses with a pattern keep their texture coordinates.
TEXTURED = ('Miata_Lens_Running', 'Miata_Lens_TailRed')
# Below this nobody looks, so triangles stay large.
UNSEEN_Z = -19.5
# The floor is what faces down below this height; its rim stays sharp.
FLOOR_RIM_Z = -17.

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

# A stray flap in the middle of the trunk lid's front edge, left out.
TRUNK_NICK = (.21, 17.69, 7.68)

# Creases too soft to be told from a rounded shoulder, which stay sharp all the same. Every step is
# one edge of the body.
CREASES = (
    # The ledge along the trunk lid's edge, above the plate: its top, then its bottom.
    ((0, -5.31, 5.29), (5.28, -4.92, 5.14), (12.01, -3.89, 4.32), (18.58, -3.10, 2.56)),
    ((0, -5.24, 4.02), (12.04, -4.16, 3.53), (18.58, -3.10, 2.56)),
    # The line at handle height: door, handle, behind the handle, quarter panel.
    ((33.43, 93.71, .46), (33.19, 58.02, 1.00)),
    ((33.19, 57.90, .95), (33.15, 51.49, 1.04)),
    ((33.15, 51.31, 1.09), (33.15, 47.06, 1.13)),
    ((33.14, 46.65, 1.17), (33.34, 40.54, 1.27), (33.48, 35.60, 1.23)),
    # The rim around the hardtop's foot.
    ((0, 21.64, 8.40), (11.68, 22.72, 8.32), (18.92, 24.78, 8.00), (25.13, 28.45, 7.39), (27.07, 31.23, 7.12),
     (28.71, 37.25, 6.63), (28.75, 48.51, 5.92)),
    # The hardtop's lip over and beside the rear window.
    ((0, 40.13, 21.39), (12.73, 40.58, 21.10), (20.52, 41.53, 19.64), (22.84, 41.47, 17.75), (25.90, 40.85, 12.80),
     (27.22, 40.50, 10.10), (27.73, 39.80, 8.87)),
    # The windshield pillar's edge, from the roof down to the cowl.
    ((22.69, 74.78, 17.06), (25.07, 81.56, 11.95), (27.64, 90.40, 4.92)),
)
# The licence plate's panel is flat: its corners on the +x side, from the middle of its top edge.
PLATE = ((0, -3.10, 2.11), (10.86, -3.17, 1.76), (10.80, -4.61, -4.57), (10.54, -4.76, -5.20), (9.88, -4.93, -5.70),
         (0, -5.07, -6.02))

# The strip above that line is shaded evenly along its length, as the body has no points on it to go
# by: the line, then the shoulder under the window, from the front of the door to the rear wheel.
STRIP_LINE = ((33.43, 93.71, .46), (33.14, 46.65, 1.17), (33.48, 35.60, 1.23))
STRIP_SHOULDER = ((31.67, 91.59, 3.68), (31.73, 48.03, 4.09), (31.79, 36.70, 4.80))
# How far the shading is averaged along the strip, in inches, and up it, as a share of its height.
STRIP_REACH_IN, STRIP_REACH_UP = 10., .08
# Where that fades out: behind the door, and above the shoulder.
STRIP_FADE_Y, STRIP_FADE_UP = (36., 46.), (1.9, 1.5)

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
# Where the hardtop meets the windshield frame: a groove, seen from above from the centre to the
# corner of the door glass. The body has no edge there.
ROOF_GROOVE = ((0, 74.60), (11.32, 74.00), (19.94, 72.20), (23.55, 70.40))
# Its half width and depth, how far from the glass it starts to run out, and where the roof ends.
GROOVE_HALF_IN, GROOVE_DEEP_IN, GROOVE_END_IN, GROOVE_LOWEST_Z = .14, .28, .4, 17.9
SLIVER_IN = .02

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


def smooth_body(body, labels):
    """The +x side of the body, smoothed, with each face tagged by material and panel."""
    materials = np.repeat(np.arange(len(body.names)), [len(triangles) for triangles in body.triangles])
    panels = [SHELL, *SEAMS]
    tags = materials * len(panels) + np.array([panels.index(label) for label in labels])
    points = body.points.copy()
    points[np.abs(points[:, 0]) < CENTRE_IN, 0] = 0
    nicks = [body.vertex(TRUNK_NICK, side) for side in (1, -1)]
    chosen = (points[body.faces][:, :, 0].mean(1) > 0) & ~np.isin(body.faces, nicks).any(1)
    used, faces = np.unique(body.faces[chosen], return_inverse=True)
    points, faces, tags = points[used], faces.reshape(-1, 3), tags[chosen]
    edges = Edges(faces, len(points))
    parting = tags[edges.sides] // len(panels)
    facing = np.cross(points[faces[:, 1]] - points[faces[:, 0]], points[faces[:, 2]] - points[faces[:, 0]])
    floor = (facing[:, 2] < -.94 * np.linalg.norm(facing, axis=1)) & (points[faces][:, :, 2].mean(1) < FLOOR_RIM_Z)
    under = floor[edges.sides]
    place = {vertex: index for index, vertex in enumerate(used.tolist())}
    creases = [[place[body.vertex(point, 1)] for point in chain] for chain in (*CREASES, PLATE)]
    kept = np.vstack([edges.ends[(parting[:, 0] != parting[:, 1]) | (under[:, 0] != under[:, 1])],
                      *[np.stack([chain[:-1], chain[1:]], 1) for chain in creases]])
    seams = edges.ends[tags[edges.sides[:, 0]] != tags[edges.sides[:, 1]]]
    half = SmoothHalf(points, faces, tags, kept, seams, unseen_coarser)
    half.place = place
    flatten(half, [place[body.vertex(point, 1)] for point in PLATE])
    comb_strip(body, half)
    cut_groove(half)
    return half


def cut_groove(half):
    """Press a V-shaped groove into the roof along ROOF_GROOVE."""
    x, y, z = half.points.T
    ahead = y - np.interp(x, *groove_course())
    ahead[z < GROOVE_LOWEST_Z] = np.inf
    ahead = cut_along(half, ahead, 0)
    line = np.flatnonzero(ahead == 0)
    line = line[np.argsort(half.points[line, 0])]
    course = half.points[line]
    away = distances_to(half.points, np.vstack([course[1] * (-1, 1, 1), course]))
    away[line] = 0
    away = cut_along(half, away, GROOVE_HALF_IN)

    down = np.zeros_like(half.points)
    np.add.at(down, half.faces.ravel(), -half.normals[half.corners.ravel()])
    down = down[line] / np.linalg.norm(down[line], axis=1)[:, None]
    down[course[:, 0] < CENTRE_IN, 0] = 0
    left = np.linalg.norm(course - course[-1], axis=1)
    half.points[line] += down * (GROOVE_DEEP_IN * np.minimum(left / GROOVE_END_IN, 1))[:, None]

    # Each wall gets shading of its own, so the groove's edges stay crisp.
    walls = np.flatnonzero((away[half.faces] <= GROOVE_HALF_IN).all(1))
    middles = half.points[half.faces[walls]].mean(1)
    front = middles[:, 1] > np.interp(middles[:, 0], course[:, 0], course[:, 1])
    keys, own = np.unique(np.stack([np.repeat(front, 3), half.faces[walls].ravel()], 1), axis=0, return_inverse=True)
    a, b, c = (half.points[half.faces[walls, i]] for i in range(3))
    facing = np.zeros((len(keys), 3))
    np.add.at(facing, own.ravel(), np.repeat(np.cross(b - a, c - a), 3, axis=0))
    facing[half.points[keys[:, 1], 0] < CENTRE_IN, 0] = 0
    half.corners[walls] = len(half.normals) + own.reshape(-1, 3)
    half.normals = np.vstack([half.normals, facing / np.linalg.norm(facing, axis=1)[:, None]])


def groove_course():
    """The groove seen from above, as a curve without corners: x, and y there."""
    x, y = np.array(ROOF_GROOVE).T
    # Even in x, so both halves of the car meet without a kink.
    curve = np.polynomial.Polynomial.fit(x ** 2, y, 2)
    along = np.linspace(0, x[-1] + 1, 200)
    return along, curve(along ** 2)


def cut_along(half, values, level):
    """Cut the triangles where a value given at every vertex passes a level; gives the values with the cuts' added."""
    ends = Edges(half.faces, len(half.points))
    low, high = values[ends.ends].T
    size = np.linalg.norm(half.points[ends.ends[:, 0]] - half.points[ends.ends[:, 1]], axis=1)
    finite = np.isfinite(low) & np.isfinite(high)
    share = np.full(len(low), .5)
    sloped = finite & (low != high)
    share[sloped] = (level - low[sloped]) / (high[sloped] - low[sloped])
    # A cut next to a vertex would leave slivers: the vertex itself counts as being on the level.
    crossing = finite & ((low - level) * (high - level) < 0)
    near = size * np.minimum(share, 1 - share) < SLIVER_IN
    values = values.copy()
    values[ends.ends[crossing & near, (share[crossing & near] > .5).astype(int)]] = level
    low, high = values[ends.ends].T
    crossing = finite & ((low - level) * (high - level) < 0)

    added = np.full(len(low), -1)
    added[crossing] = len(half.points) + np.arange(crossing.sum())
    t = share[crossing][:, None]
    start, finish = ends.ends[crossing].T
    points = np.vstack([half.points, half.points[start] * (1 - t) + half.points[finish] * t])
    normals, shades = list(half.normals), {}
    faces, corners, tags = [], [], []
    for face in range(len(half.faces)):
        vertices, shading = half.faces[face].tolist(), half.corners[face].tolist()
        # Edge i lies across from corner i.
        cuts = added[ends.of_face[face]]
        pieces = [list(zip(vertices, shading))]
        if (cuts >= 0).any():
            outline = []
            for i in range(3):
                j, edge = (i + 1) % 3, ends.of_face[face][(i + 2) % 3]
                outline.append((vertices[i], shading[i]))
                if added[edge] >= 0:
                    part = share[edge] if vertices[i] < vertices[j] else 1 - share[edge]
                    key = edge, *sorted((shading[i], shading[j]))
                    if key not in shades:
                        blend = half.normals[shading[i]] * (1 - part) + half.normals[shading[j]] * part
                        shades[key] = len(normals)
                        normals.append(blend / np.linalg.norm(blend))
                    outline.append((int(added[edge]), shades[key]))
            pieces = halves(outline, lambda vertex: vertex >= len(half.points) or values[vertex] == level)
        for polygon in pieces:
            for second, third in zip(polygon[1:], polygon[2:]):
                faces.append([polygon[0][0], second[0], third[0]])
                corners.append([polygon[0][1], second[1], third[1]])
                tags.append(half.tags[face])
    half.points, half.normals = points, np.array(normals)
    half.faces, half.corners, half.tags = np.array(faces), np.array(corners), np.array(tags)
    return np.append(values, np.full(crossing.sum(), float(level)))


def halves(outline, on_level):
    """A triangle's outline, with the cuts on it, parted along the line between them."""
    first, *more = [place for place, (vertex, _) in enumerate(outline) if on_level(vertex)]
    # At a line's end only one side is cut: that cut joins the corner across.
    last = more[0] if more else (first + 2) % len(outline)
    first, last = sorted((first, last))
    return [outline[first:last + 1], outline[last:] + outline[:first + 1]]


def distances_to(points, line):
    """How far each point is from a line of points."""
    nearest = np.full(len(points), np.inf)
    for start, end in zip(line, line[1:]):
        along = end - start
        share = np.clip((points - start) @ along / (along @ along), 0, 1)
        nearest = np.minimum(nearest, np.linalg.norm(points - start - share[:, None] * along, axis=1))
    return nearest


def comb_strip(body, half):
    """Average the shading above the door's line lengthwise, so reflections run straight along it."""
    paint = half.tags == body.names.index(PAINT) * (len(SEAMS) + 1)
    corners, first = np.unique(half.corners[paint], return_index=True)
    x, y, z = half.points[half.faces[paint].ravel()[first]].T
    line, shoulder = np.array(STRIP_LINE)[::-1], np.array(STRIP_SHOULDER)[::-1]

    def above(x, y, z):
        """The way up and inwards from the line."""
        return np.interp(y, line[:, 1], line[:, 0]) - x + z - np.interp(y, line[:, 1], line[:, 2])

    up = above(x, y, z) / np.interp(y, shoulder[:, 1], above(*shoulder.T))
    # The gap at the door's front edge leans a little.
    front = np.interp(z, (line[-1, 2], shoulder[-1, 2]), (line[-1, 1], shoulder[-1, 1])) + SNAP_IN
    # Neither the door below the line nor the walls of its gaps.
    _, ahead, upward = half.normals[corners].T
    strip = (upward > .25) & (np.abs(ahead) < .3) & (up > -.05) & (up < STRIP_FADE_UP[0]) & (y > STRIP_FADE_Y[0]) & (y < front)
    corners, up, y = corners[strip], up[strip], y[strip]
    share = np.interp(y, STRIP_FADE_Y, (0, 1)) * np.interp(-up, np.negative(STRIP_FADE_UP), (0, 1))
    normals = half.normals[corners]
    result = np.empty_like(normals)
    for i in range(len(normals)):
        # A straight fit instead of a mean keeps the bend of the shoulder.
        terms = np.stack([np.ones(len(up)), (y - y[i]) / STRIP_REACH_IN, (up - up[i]) / STRIP_REACH_UP], 1)
        weighed = terms * np.exp(-.5 * (terms[:, 1:] ** 2).sum(1))[:, None]
        result[i] = np.linalg.solve(terms.T @ weighed + 1e-6 * np.eye(3), weighed.T @ normals)[0]
    result = normals * (1 - share[:, None]) + result * share[:, None]
    half.normals[corners] = result / np.linalg.norm(result, axis=1)[:, None]


def flatten(half, corners):
    """Make the panel with these corners a true plane, shaded as one."""
    _, y, z = half.points[corners].T
    slope, start = np.polyfit(z, y, 1)
    # Sharp edges surround the panel, so faces that share shading reach all of it and nothing else.
    panel = np.linalg.norm(half.points[half.faces].mean(1) - half.points[corners].mean(0), axis=1).argmin()
    shading, count = np.isin(np.arange(len(half.normals)), half.corners[panel]), 0
    while shading.sum() > count:
        count = shading.sum()
        panel = shading[half.corners].any(1)
        shading[half.corners[panel]] = True
    vertices = np.unique(half.faces[panel])
    half.points[vertices, 1] = start + slope * half.points[vertices, 2]
    half.normals[shading] = np.array((0, -1, slope)) / np.hypot(1, slope)


def unseen_coarser(points, wanted):
    return np.where(points[:, 2] < UNSEEN_Z, LONGEST_IN, wanted)


def lens_places(body, material, points):
    """Texture coordinates, read from the nearest place on the original lens."""
    table, triangles = body.vertices[material], body.triangles[material]
    corners = table[triangles][:, :, :3].astype(float)[:, :, [0, 2, 1]] * (1, -1, 1)
    best, result = np.full(len(points), np.inf), np.zeros((len(points), 2))
    for (a, b, c), uv in zip(corners, table[triangles][:, :, 6:]):
        sides = np.stack([b - a, c - a], 1)
        shares = np.linalg.lstsq(sides, (points - a).T, rcond=None)[0].T
        shares = np.clip(np.hstack([1 - shares.sum(1, keepdims=True), shares]), 0, None)
        shares /= shares.sum(1, keepdims=True)
        distance = np.linalg.norm(shares @ np.stack([a, b, c]) - points, axis=1)
        nearer = distance < best
        best[nearer], result[nearer] = distance[nearer], shares[nearer] @ uv
    return result


def panel_surfaces(body, half, slot):
    """One panel's surfaces, both sides of the car, as the GLB stores them."""
    panels = [SHELL, *SEAMS]
    surfaces = []
    for material, name in enumerate(body.names):
        chosen = half.tags == material * len(panels) + panels.index(slot)
        if not chosen.any():
            continue
        corners, first, faces = np.unique(half.corners[chosen], return_index=True, return_inverse=True)
        points, normals = half.points[half.faces[chosen].ravel()[first]], half.normals[corners]
        faces = faces.reshape(-1, 3)
        for side in (1, -1):
            mirror = np.array((side, 1, 1))
            places = lens_places(body, material, points * mirror) if name in TEXTURED else np.zeros((len(points), 2))
            surfaces.append((name, np.hstack([stored(points * mirror), stored(normals * mirror), places]), faces[:, ::side]))
    return merged(surfaces)


def stored(rows):
    """Inches here to the GLB's axes: y up, nose towards negative z."""
    return np.stack([rows[:, 0], rows[:, 2], -rows[:, 1]], 1)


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


def seam_line(body, half, chain):
    """A chain of listed points as the smoothed vertices along it."""
    vertices = [half.place[body.vertex(point, 1)] for point in chain]
    line = [vertices[0]]
    for start, finish in zip(vertices, vertices[1:]):
        line += half.path(start, finish)[1:]
    return line


def shell_normals(half, vertices):
    """The shading the shell already has at these vertices, so a patch blends into it."""
    normals = np.zeros((len(half.points), 3))
    shell = half.tags == 0
    np.add.at(normals, half.faces[shell].ravel(), half.normals[half.corners[shell].ravel()])
    return normals[vertices] / np.linalg.norm(normals[vertices], axis=1)[:, None]


def closure_surface(body, half, material, first, second):
    chains, shading = [], {}
    for chain, inset in (first, second):
        vertices = seam_line(body, half, chain)
        # Insets given point by point count from the ends of the chain.
        inset = np.array(inset, float)
        if inset.ndim > 1:
            listed = [vertices.index(half.place[body.vertex(point, 1)]) for point in chain]
            inset = np.stack([np.interp(np.arange(len(vertices)), listed, column) for column in inset.T], 1)
        points = half.points[vertices] + inset
        chains.append(points)
        if material == PAINT:
            shading |= dict(zip(map(tuple, points), shell_normals(half, vertices)))
    rows = []
    for triangle in strip(*chains):
        facing = np.cross(triangle[1] - triangle[0], triangle[2] - triangle[0])
        flat = np.tile(facing / np.linalg.norm(facing), (3, 1))
        normals = np.array([shading[tuple(point)] for point in triangle]) if material == PAINT else flat
        order = [0, 1, 2] if facing @ normals.sum(axis=0) > 0 else [0, 2, 1]
        for side in (1, -1):
            mirror = np.array((side, 1, 1))
            rows.append(np.hstack([stored(triangle * mirror), stored(normals * mirror), np.zeros((3, 2))])[order[::side]])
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
    half = smooth_body(body, labels)
    closures = [closure_surface(body, half, *closure) for closure in CLOSURES]

    shell = merged(panel_surfaces(body, half, SHELL) + closures)
    GlbWriter(document, binary, [BACKING_MATERIAL]).write(output / 'nb_render.glb', 'NB_Body_Shell', shell)
    counts = {SHELL: sum(len(faces) for _, _, faces in shell)}
    for slot in SEAMS:
        path = output / f'body/nb/{slot}/stock.glb'
        surfaces = panel_surfaces(body, half, slot)
        GlbWriter(document, binary).write(path, f'NB_Stock_{slot}', surfaces)
        counts[slot] = sum(len(faces) for _, _, faces in surfaces)
    print(f'{ORIGINAL_FACES} faces became {sum(counts.values())}: {counts}')


main()
