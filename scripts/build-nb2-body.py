"""Build the stock front bumper of the 2001-2005 NB2 on the NB1's seam.

blender -b --python-exit-code 1 --python scripts/build-nb2-body.py -- <output folder>

Reads the NB1's stock front bumper in public/ and writes body/nb2/bumper-front/stock.glb. The NB2
shares the NB1's shell, lamps and other panels. Rerunning gives the same file.

Inches throughout: x across the car, y forward, z up. The mouth and fog lights are measured
from a head-on photo whose camera was fitted to the lamps, hood line and windshield.
"""
import sys
from heapq import heappop, heappush
from pathlib import Path

import numpy as np
from mathutils import Vector
from mathutils.geometry import delaunay_2d_cdt

sys.path.insert(0, str(Path(__file__).resolve().parent))
from glb_mesh import GlbWriter, read_glb, read_surfaces  # noqa: E402

PUBLIC = Path(__file__).resolve().parents[1] / 'public'
NB1_BUMPER = PUBLIC / 'body/nb/bumper-front/stock.glb'

PAINT = 'Miata_Paint_ClassicRed'
CHROME = 'Miata_Reflector_Chrome'
DARK, FOG = 'Miata_Duct_Dark', 'Miata_Lens_Fog'


def finish(name, colour, metallic=0., roughness=.4, coat=None, matt=False):
    material = {'name': name, 'doubleSided': True, 'pbrMetallicRoughness': {
        'baseColorFactor': [*colour, 1.], 'metallicFactor': metallic, 'roughnessFactor': roughness}}
    if coat is not None:
        material['extensions'] = {'KHR_materials_clearcoat': {'clearcoatFactor': 1, 'clearcoatRoughnessFactor': coat}}
    if matt:
        material['extensions'] = {'KHR_materials_specular': {'specularFactor': 0}}
    return material


MATERIALS = (
    finish(DARK, (.008, .008, .009), roughness=.95, matt=True),
    finish(CHROME, (.62, .62, .62), metallic=1, roughness=.3),
    finish(FOG, (.50, .54, .60), metallic=.6, roughness=.12, coat=.02),
)

# The bumper is laid out flat: u is the angle around a point behind the nose, v is the height.
AXIS_Y = 118.
U_PER_RAD = 33.
# Eases the skin off the NB1's facets.
SKIN_STIFFNESS = 12.

# Points of the NB1 bumper the smooth skin runs through, away from its mouth and lamp ledges.
SKIN_POINTS = (
    (0, 146.94, -3.17), (0, 149.35, -5.13), (0, 150.62, -6.64), (0, 151.71, -9.52), (0, 151.42, -12.1),
    (7.81, 146.49, -3.22), (7.29, 148.99, -5.13), (7.03, 150.22, -6.59), (6.98, 151.29, -9.43), (7.05, 151.0, -12.05),
    (13.1, 145.72, -3.42), (13.52, 148.02, -5.33), (15.12, 148.71, -6.68), (14.14, 149.85, -9.42),
    (13.25, 149.63, -12.17), (18.27, 148.0, -7.25), (17.88, 148.76, -9.42), (16.67, 148.49, -12.74),
    (23.43, 146.0, -7.6), (23.5, 146.31, -9.42), (23.2, 145.6, -12.8), (23.07, 145.09, -15.17), (23.06, 144.3, -17.62),
    (22.7, 142.76, -19.95), (27.64, 142.73, -7.45), (27.61, 143.0, -9.43), (27.15, 142.51, -12.58),
    (27.16, 142.31, -15.11), (26.46, 141.67, -17.75), (25.14, 140.63, -20.03), (29.55, 139.49, -7.22),
    (29.61, 139.51, -9.43), (29.07, 139.18, -12.54), (29.14, 139.15, -15.03), (28.3, 138.75, -17.85),
    (26.87, 137.88, -20.09), (30.45, 136.48, -6.56), (31.96, 132.66, -6.92), (32.56, 130.15, -7.27),
    (32.15, 131.41, -9.44), (31.45, 132.73, -12.57), (31.40, 133.28, -14.79), (30.47, 133.46, -17.92),
    (28.85, 133.34, -20.14), (17.29, 147.7, -13.71), (17.17, 147.18, -15.19), (15.21, 146.93, -17.31),
    (16.31, 145.1, -20.17), (12.14, 146.11, -20.45), (12.19, 147.26, -18.06), (7.18, 147.95, -18.66),
    (0, 148.40, -18.95), (0, 147.41, -20.75),
)
# The seam with the shell, read back from the NB1 bumper so it matches to the last digit.
HOOD_LIP = ((0, 146.94, -3.17), (7.81, 146.49, -3.22), (13.1, 145.72, -3.42), (15.10, 145.46, -3.43),
            (15.21, 145.36, -3.48))
HOOD_GAP_FLOOR = ((0, 146.77, -5.31), (7.80, 146.33, -5.35), (13.07, 145.58, -5.56), (15.17, 145.30, -5.55))
LAMP_EDGE = ((15.21, 145.36, -3.48), (15.37, 145.59, -4.25), (15.62, 145.85, -4.89), (16.33, 145.87, -5.38),
             (18.29, 145.38, -5.80), (22.66, 143.67, -6.04), (26.59, 140.93, -5.89), (28.16, 138.62, -5.43),
             (28.50, 138.57, -5.74), (28.67, 138.66, -5.91))
FENDER_EDGE = ((28.67, 138.66, -5.91), (29.89, 136.49, -5.90), (31.69, 132.92, -6.42), (32.40, 131.09, -6.25),
               (32.59, 130.22, -6.23), (32.75, 129.19, -6.20), (32.56, 130.15, -7.27), (32.15, 131.41, -9.44),
               (31.45, 132.73, -12.57), (31.36, 132.94, -13.29), (31.40, 133.28, -14.79), (31.39, 133.34, -15.28),
               (30.47, 133.46, -17.92), (28.85, 133.34, -20.14))
FLOOR_SEAM = ((0, 133.25, -20.14), (21.55, 133.25, -21.09), (28.85, 133.34, -20.14))
# Lowest edge of the face as (x, z), from the wheel arch to the centre.
CHIN = ((26.87, -20.09), (25.14, -20.12), (22.70, -20.20), (16.31, -20.45), (12.14, -20.62), (7.0, -20.72), (0, -20.75))

# Which point of the lamp's edge the notch at its end starts from.
LAMP_NOTCH = 6
# How far a listed point may sit from the seam's vertex.
SEAM_SNAP_IN = .4
# How the skin rounds over to the edge under the lamp, and settles onto the other seams.
LAMP_SHOULDER_IN = 1.25
SEAM_BLEND_IN = 1.6
# The lower lip juts further forward than the NB1's.
CHIN_FORWARD_IN = .75
# The fold from the lamp's inner end down across the nose, as (x, z), and how proud its outer side is.
BROW = ((15.0, -3.9), (14.2, -5.2), (12.9, -6.6), (11.0, -7.8), (8.0, -8.7), (4.5, -9.1))
BROW_PROUD_IN = .36
BROW_EDGE_IN, BROW_FADE_IN = .9, 5.5

# The mouth as (x, z): where the skin starts to roll in, and the opening itself.
MOUTH_ROLL = ((0, -12.35), (6, -12.38), (11, -12.45), (15, -12.55), (17.3, -12.72), (18.15, -13.25), (17.75, -14.45),
              (16.4, -16.25), (14.1, -17.75), (10.8, -18.85), (6, -19.42), (0, -19.6))
MOUTH = ((0, -12.62), (6, -12.65), (11, -12.72), (14.6, -12.85), (16.2, -13.02), (16.72, -13.35), (16.35, -14.2),
         (15.1, -15.6), (12.9, -16.85), (9.9, -17.7), (5.6, -18.15), (0, -18.3))
MOUTH_TOP_ROLL_IN, MOUTH_LIP_ROLL_IN = .35, 1.35
MOUTH_ROLL_STEPS = 9
MOUTH_DEPTH_IN = 3.2
# Fog lights: a round hole with a scoop running in towards the mouth.
FOG_CENTRE, FOG_RADIUS_IN = (23.35, -14.95), 2.2
FOG_SCOOP_TIP = (18.6, -16.75)
FOG_SCOOP_TIP_RADIUS_IN = .35
FOG_FLOOR_Y = 143.1
FOG_WALL_IN = .42

FACE_STEP_IN = .7


# --- points, curves and flat meshes ---------------------------------------------------------

def smoothstep(low, high, value):
    t = np.clip((value - low) / (high - low), 0, 1)
    return t * t * (3 - 2 * t)


def catmull(points, steps):
    """A smooth curve through the points, with `steps` pieces between each pair."""
    points = np.array(points, float)
    padded = np.vstack([2 * points[:1] - points[1:2], points, 2 * points[-1:] - points[-2:-1]])
    rows = []
    for a, b, c, d in zip(padded, padded[1:], padded[2:], padded[3:]):
        for t in np.arange(steps) / steps:
            rows.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t ** 2
                              + (3 * b - a - 3 * c + d) * t ** 3))
    return np.array([*rows, points[-1]])


def resample(line, step):
    """Points along a polyline, keeping its corners."""
    rows = [line[0]]
    for start, end in zip(line, line[1:]):
        count = max(1, int(np.ceil(np.linalg.norm(end - start) / step)))
        rows += [start + (end - start) * i / count for i in range(1, count + 1)]
    return np.array(rows)


def nearest_on(line, points):
    """For each point, its distance to a polyline and the place along it (segment + fraction)."""
    starts, spans = line[:-1], np.diff(line, axis=0)
    lengths = np.maximum((spans ** 2).sum(1), 1e-12)
    fractions = np.clip(((points[:, None] - starts) * spans).sum(2) / lengths, 0, 1)
    distances = np.linalg.norm(points[:, None] - starts - fractions[..., None] * spans, axis=2)
    best = distances.argmin(1)
    rows = np.arange(len(points))
    return distances[rows, best], best + fractions[rows, best]


def along(line, places):
    index = np.minimum(places.astype(int), len(line) - 2)
    fraction = (places - index)[:, None]
    return line[index] * (1 - fraction) + line[index + 1] * fraction


def inside(polygon, points):
    x, y = points.T
    result = np.zeros(len(points), bool)
    for (x0, y0), (x1, y1) in zip(polygon, np.roll(polygon, -1, axis=0)):
        crosses = (y0 > y) != (y1 > y)
        if crosses.any():
            result ^= crosses & (x < (x1 - x0) * (y - y0) / (y1 - y0 if y1 != y0 else 1) + x0)
    return result


def triangulate(outline, holes, scattered):
    """A flat mesh whose edges follow the outline and holes, using all the scattered points."""
    loops = [outline, *holes]
    points = np.vstack([*loops, scattered])
    edges, start = [], 0
    for loop in loops:
        edges += [(start + i, start + (i + 1) % len(loop)) for i in range(len(loop))]
        start += len(loop)
    flat, _, faces, *_ = delaunay_2d_cdt([Vector(point) for point in points], edges, [], 0, 1e-7)
    flat, faces = np.array([tuple(point) for point in flat]), np.array([tuple(face) for face in faces])
    centres = flat[faces].mean(1)
    keep = inside(outline, centres)
    for hole in holes:
        keep &= ~inside(hole, centres)
    used, faces = np.unique(faces[keep], return_inverse=True)
    return flat[used], faces.reshape(-1, 3)


def hex_grid(low, high, step):
    rows = []
    for row, v in enumerate(np.arange(low[1], high[1], step * .866)):
        us = np.arange(low[0] + (row % 2) * step / 2, high[0], step)
        rows.append(np.stack([us, np.full(len(us), v)], 1))
    return np.vstack(rows)


def spread(candidates, fixed, clearance):
    """Drop candidates that crowd the fixed points."""
    distances = np.linalg.norm(candidates[:, None] - fixed[None], axis=2).min(1)
    return candidates[distances > clearance]


class ThinPlate:
    """A smooth surface through scattered values."""

    def __init__(self, places, values, stiffness=0.):
        self.places = np.array(places, float)
        count = len(self.places)
        flat = np.hstack([np.ones((count, 1)), self.places])
        system = np.block([[self._kernel(self.places) + stiffness * np.eye(count), flat],
                           [flat.T, np.zeros((3, 3))]])
        self.weights = np.linalg.solve(system, np.concatenate([values, np.zeros(3)]))

    def _kernel(self, points):
        squared = ((points[:, None] - self.places[None]) ** 2).sum(2)
        return .5 * squared * np.log(np.maximum(squared, 1e-18))

    def __call__(self, points):
        points = np.asarray(points, float)
        return self._kernel(points) @ self.weights[:-3] + np.hstack([np.ones((len(points), 1)), points]) @ self.weights[-3:]


# --- surfaces for the file ------------------------------------------------------------------

def table(points, normals):
    """Vertex rows as the GLB stores them: y up, nose towards negative z."""
    swap = lambda rows: np.stack([rows[:, 0], rows[:, 2], -rows[:, 1]], 1)  # noqa: E731
    normals = normals / np.maximum(np.linalg.norm(normals, axis=1), 1e-9)[:, None]
    return np.hstack([swap(points), swap(normals), np.zeros((len(points), 2))])


def surface(material, points, normals, faces):
    """One surface whose triangles wind the way its normals point."""
    corners = points[faces]
    facing = np.cross(corners[:, 1] - corners[:, 0], corners[:, 2] - corners[:, 0])
    solid = np.linalg.norm(facing, axis=1) > 1e-9
    flip = (facing * normals[faces].sum(1)).sum(1) < 0
    faces = np.where(flip[:, None], faces[:, [0, 2, 1]], faces)[solid]
    return material, table(points, normals), faces


def both_sides(surfaces):
    """Each surface with its mirror image."""
    result = []
    for material, vertices, faces in surfaces:
        mirrored = vertices * np.array([-1, 1, 1, -1, 1, 1, 1, 1])
        result += [(material, vertices, faces), (material, mirrored, faces[:, [0, 2, 1]])]
    return result


def merged(surfaces):
    joined = {}
    for name, vertices, faces in surfaces:
        if name in joined:
            rows, triangles = joined[name]
            vertices, faces = np.vstack([rows, vertices]), np.vstack([triangles, faces + len(rows)])
        joined[name] = vertices, faces
    return [(name, *parts) for name, parts in joined.items()]


def grid_surface(material, rows, closed=False, towards=None, flat=False):
    """A surface through rows of points, shaded smooth or by facet, facing `towards`."""
    rows = np.array(rows, float)
    if flat:
        pieces = []
        for lower, upper in zip(rows, rows[1:]):
            pairs = range(len(lower) if closed else len(lower) - 1)
            for i in pairs:
                j = (i + 1) % len(lower)
                pieces.append(grid_surface(material, [[lower[i], lower[j]], [upper[i], upper[j]]], towards=towards))
        return merged(pieces)[0]
    height, width = rows.shape[:2]
    around = np.roll(rows, -1, 1) - np.roll(rows, 1, 1) if closed else np.gradient(rows, axis=1)
    normals = np.cross(around, np.gradient(rows, axis=0)).reshape(-1, 3)
    if towards is not None and (normals @ np.array(towards, float)).sum() < 0:
        normals = -normals
    faces = []
    for i in range(height - 1):
        for j in range(width if closed else width - 1):
            k = (j + 1) % width
            a, b, c, d = i * width + j, i * width + k, (i + 1) * width + k, (i + 1) * width + j
            faces += [(a, b, c), (a, c, d)]
    return surface(material, rows.reshape(-1, 3), normals, np.array(faces))


# --- front bumper ---------------------------------------------------------------------------

def flatten(points):
    points = np.asarray(points, float)
    return np.stack([np.arctan2(points[:, 0], points[:, 1] - AXIS_Y) * U_PER_RAD, points[:, 2]], 1)


def radius_of(points):
    points = np.asarray(points, float)
    return np.hypot(points[:, 0], points[:, 1] - AXIS_Y)


class BumperSkin:
    """The bumper's face as a function of the flat layout, before its openings are cut."""

    def __init__(self, seam, notch):
        self.seam = {name: resample(line, .25) for name, line in seam.items()}
        ring = np.array(SKIN_POINTS, float)
        places = flatten(ring)
        sideways = places[:, 0] > .01
        self.radius = ThinPlate(np.vstack([places, places[sideways] * (-1, 1)]),
                                np.concatenate([radius_of(ring), radius_of(ring[sideways])]), stiffness=SKIN_STIFFNESS)
        # The lamp's edge ends in a small notch, which the skin around it ignores.
        eased = seam | {'lamp': np.vstack([seam['lamp'][:notch + 1], seam['lamp'][-1:]])}
        self.edges = {name: (flatten(line), radius_of(line)) for name, line in (
            (name, resample(line, .25)) for name, line in eased.items())}
        self.brow = None
        self.brow = self.lay_out(catmull(BROW, 8))
        self.mouth_roll = self.lay_out(self._mouth(MOUTH_ROLL))
        self.mouth = self.lay_out(self._mouth(MOUTH))

    @staticmethod
    def _mouth(points):
        """Half the mouth's outline, mirrored first so it crosses the centre level."""
        mirrored = [(-x, z) for x, z in points[1:3]][::-1]
        lower = [(-x, z) for x, z in points[-3:-1]][::-1]
        curve = catmull([*mirrored, *points, *lower], 8)
        return curve[16:-16]

    def lay_out(self, curve):
        """An (x, z) curve seen from the front, moved into the flat layout."""
        u = np.arctan2(curve[:, 0], 30.) * U_PER_RAD
        for _ in range(30):
            radius = self.smooth(np.stack([u, curve[:, 1]], 1))
            u = np.arcsin(np.clip(curve[:, 0] / radius, -1, .999)) * U_PER_RAD
        return np.stack([u, curve[:, 1]], 1)

    def smooth(self, flat):
        flat = np.abs(flat) * (1, -1)
        radius = self.radius(flat)
        chin = smoothstep(-15.5, -19.2, flat[:, 1]) * (1 - smoothstep(9, 24, flat[:, 0]))
        radius = radius + CHIN_FORWARD_IN * chin
        if self.brow is not None:
            radius = radius + self._brow(flat)
        return radius

    def _brow(self, flat):
        distance, place = nearest_on(self.brow, flat)
        outer = np.vstack([self.brow, (0, self.brow[-1][1]), (0, -30), (60, -30), (60, self.brow[0][1] + 3), (self.brow[0][0], self.brow[0][1] + 3)])
        signed = np.where(inside(outer, flat), distance, -distance)
        strength = 1 - smoothstep(.45, 1, place / (len(self.brow) - 1))
        return BROW_PROUD_IN * strength * smoothstep(-BROW_EDGE_IN, BROW_EDGE_IN, signed) * (
            1 - smoothstep(BROW_EDGE_IN, BROW_FADE_IN, signed))

    def full_radius(self, flat):
        """The skin brought exactly onto the shell's edges."""
        flat = np.abs(flat) * (1, -1)
        radius = self.smooth(flat)
        rows = []
        for name, (edge, edge_radius) in self.edges.items():
            distance, place = nearest_on(edge, flat)
            miss = along(edge_radius[:, None], place)[:, 0] - self.smooth(along(edge, place))
            reach = LAMP_SHOULDER_IN if name == 'lamp' else SEAM_BLEND_IN
            t = np.clip(1 - distance / reach, 0, 1)
            eased = t * t * (3 - 2 * t)
            if name == 'lamp':
                # Rounded under the lamp, flattening out towards the fender.
                flat_end = smoothstep(.72, 1, place / (len(edge) - 1))
                eased = eased * flat_end + (1 - np.sqrt(1 - t * t)) * (1 - flat_end)
            rows.append((distance, miss * eased))
        distances, shifts = np.array([row[0] for row in rows]), np.array([row[1] for row in rows])
        # Closer edges count for more, and an edge being touched counts alone.
        weights = 1 / np.maximum(distances, 1e-6) ** 2
        return radius + (weights * shifts).sum(0) / weights.sum(0)

    def points(self, flat):
        radius = self.full_radius(flat)
        angle = flat[:, 0] / U_PER_RAD
        return np.stack([radius * np.sin(angle), AXIS_Y + radius * np.cos(angle), flat[:, 1]], 1)

    def mouth_lip(self):
        """The skin's edge rolled into the mouth, as rows from the skin to the opening."""
        half = np.argmax(self.mouth[:, 0])
        places = np.arange(len(self.mouth)) / half
        lower = smoothstep(.75, 1.15, places)
        depth = MOUTH_TOP_ROLL_IN + (MOUTH_LIP_ROLL_IN - MOUTH_TOP_ROLL_IN) * lower
        rows = []
        for angle in np.linspace(0, np.pi / 2, MOUTH_ROLL_STEPS):
            row = self.points(self.mouth_roll + (self.mouth - self.mouth_roll) * np.sin(angle))
            row[:, 1] -= depth * (1 - np.cos(angle))
            row[[0, -1], 0] = 0
            rows.append(row)
        return np.array(rows)


def normals_of(function, flat, step=.08):
    """Normals by differences, pointing out of the car."""
    across = function(flat + (step, 0)) - function(flat - (step, 0))
    up = function(flat + (0, step)) - function(flat - (0, step))
    normals = np.cross(up, across)
    outward = function(flat) - (0, AXIS_Y, -12)
    return np.where((normals * outward).sum(1)[:, None] < 0, -normals, normals)


def teardrop():
    """The fog light's opening, as (x, z)."""
    centre, tip = np.array(FOG_CENTRE), np.array(FOG_SCOOP_TIP)
    axis = tip - centre
    length = np.linalg.norm(axis)
    heading = np.arctan2(axis[1], axis[0])
    spread_angle = np.arccos((FOG_RADIUS_IN - FOG_SCOOP_TIP_RADIUS_IN) / length)
    round_part = np.linspace(heading + spread_angle, heading + 2 * np.pi - spread_angle, 36)
    tip_part = np.linspace(heading - spread_angle, heading + spread_angle, 9)
    ring = lambda middle, radius, angles: middle + radius * np.stack([np.cos(angles), np.sin(angles)], 1)  # noqa: E731
    return resample(np.vstack([ring(centre, FOG_RADIUS_IN, round_part), ring(tip, FOG_SCOOP_TIP_RADIUS_IN, tip_part),
                               ring(centre, FOG_RADIUS_IN, round_part[:1])]), .3)[:-1]


class BumperEdges:
    """The outline and sharp edges of the NB1 bumper, to trace the seams between listed points."""

    def __init__(self, document, binary):
        [(_, vertices, triangles)] = read_surfaces(document, binary)
        points = np.stack([vertices[:, 0], -vertices[:, 2], vertices[:, 1]], 1).astype(np.float64)
        self.points, welded = np.unique(points, axis=0, return_inverse=True)
        welded = welded.ravel()
        uses = {}
        for corners in triangles.tolist():
            for start, end in zip(corners, corners[1:] + corners[:1]):
                uses.setdefault(frozenset((welded[start], welded[end])), set()).add(frozenset((start, end)))
        counts = {}
        for start, end in np.sort(welded[triangles][:, [[0, 1], [1, 2], [2, 0]]].reshape(-1, 2), axis=1).tolist():
            counts[start, end] = counts.get((start, end), 0) + 1
        self.beside = {}
        for (start, end), count in counts.items():
            # An edge of one triangle is on the outline; one with two sets of vertices is sharp.
            if count == 1 or len(uses[frozenset((start, end))]) > 1:
                self.beside.setdefault(start, []).append(end)
                self.beside.setdefault(end, []).append(start)
        self.listed = np.array(sorted(self.beside))

    def nearest(self, point):
        distances = np.linalg.norm(self.points[self.listed] - point, axis=1)
        if distances.min() > SEAM_SNAP_IN:
            raise RuntimeError(f'No bumper edge at {point}')
        return int(self.listed[distances.argmin()])

    def walk(self, start, end):
        """The shortest way along the edges."""
        reached, waiting = {}, [(0., start, start)]
        while waiting:
            length, vertex, before = heappop(waiting)
            if vertex in reached:
                continue
            reached[vertex] = before
            if vertex == end:
                break
            for onward in self.beside[vertex]:
                heappush(waiting, (length + float(np.linalg.norm(self.points[onward] - self.points[vertex])), onward, vertex))
        way = [end]
        while way[-1] != start:
            way.append(reached[way[-1]])
        return way[::-1]

    def trace(self, line):
        """The seam through the listed points, and where along it they are."""
        stops = [self.nearest(point) for point in line]
        way, marks = stops[:1], [0]
        for start, end in zip(stops, stops[1:]):
            way += self.walk(start, end)[1:]
            marks.append(len(way) - 1)
        return self.points[way], marks


def build_bumper(output):
    document, binary = read_glb(NB1_BUMPER)
    edges = BumperEdges(document, binary)
    (hood, hood_marks), (lamp, lamp_marks), (fender, _), (gap, gap_marks), (floor, floor_marks) = map(
        edges.trace, (HOOD_LIP, LAMP_EDGE, FENDER_EDGE, HOOD_GAP_FLOOR, FLOOR_SEAM))
    hood[0, 0] = gap[0, 0] = floor[0, 0] = 0
    skin = BumperSkin({'hood': hood, 'lamp': lamp, 'fender': fender}, lamp_marks[LAMP_NOTCH])
    fog = skin.lay_out(teardrop())
    face, chin = face_surface(skin, fog)
    lip = split_at(hood, hood_marks[:3] + hood_marks[-1:])
    parts = [face, *underside(chin, floor, floor[floor_marks[1]]), *hood_gap(lip, split_at(gap, gap_marks)),
             fog_scoop(skin, fog), *fog_lamp(), mouth_roll(skin), *mouth_box(skin)]
    GlbWriter(document, binary, MATERIALS).write(
        output / 'body/nb2/bumper-front/stock.glb', 'NB2_Stock_bumper-front', merged(both_sides(parts)))


def split_at(line, marks):
    return [line[start:end + 1] for start, end in zip(marks, marks[1:])]


def face_surface(skin, fog):
    chin_line = np.array(CHIN)
    seams = [skin.seam[name] for name in ('hood', 'lamp', 'fender')]
    seam_points = np.vstack([seams[0], seams[1][1:], seams[2][1:]])
    seam_flat = flatten(seam_points)
    chin = skin.lay_out(catmull(chin_line, 4))
    chin = resample(np.vstack([seam_flat[-1:], chin]), .5)[1:]
    top, bottom = skin.mouth_roll[0], skin.mouth_roll[-1]
    centre = lambda high, low: np.stack([np.zeros(n := max(2, int(abs(high - low) / .5))),  # noqa: E731
                                         np.linspace(high, low, n + 1)[1:]], 1)
    # Round the half face: along the seams, back along the chin, up the middle and round the mouth.
    outline = np.vstack([seam_flat, chin, centre(chin[-1, 1], bottom[1])[:-1], skin.mouth_roll[::-1],
                         centre(top[1], seam_flat[0, 1])[:-1]])
    bands = [offset_line(skin.mouth_roll, .3)]
    lamp_flat = skin.edges['lamp'][0]
    for distance in (.08, .2, .38, .6, .9, 1.25):
        bands.append(offset_line(lamp_flat, distance))
    bands.append(fog_offset(fog, .18))
    fixed = [outline, fog]
    for band in bands:
        band = band[inside(outline, band) & ~inside(fog, band)]
        fixed.append(spread(band, np.vstack(fixed), .07))
    brow = resample(skin.brow, .45)
    brow = spread(np.vstack([offset_line(brow, offset) for offset in (-1.2, -.9, -.6, -.3, 0, .3, .6, .9, 1.2)]),
                  np.vstack(fixed), .22)
    fixed.append(thinned(brow, .2))
    low, high = outline.min(0), outline.max(0)
    grid = hex_grid(low, high, FACE_STEP_IN)
    grid = spread(grid[inside(outline, grid) & ~inside(fog, grid)], np.vstack(fixed), .42)
    scattered = np.vstack([*fixed[2:], grid])
    flat, faces = triangulate(outline, [fog], scattered[inside(outline, scattered)])
    points, normals = skin.points(flat), normals_of(skin.points, flat)
    distance = np.linalg.norm(flat[:, None] - seam_flat[None], axis=2)
    on_seam = distance.min(1) < 1e-4
    points[on_seam] = seam_points[distance.argmin(1)[on_seam]]
    middle = flat[:, 0] < 1e-4
    points[middle, 0] = normals[middle, 0] = 0
    chin_points = np.vstack([seam_points[-1:], skin.points(chin)])
    chin_points[-1, 0] = 0
    return surface(PAINT, points, normals, faces), chin_points


def offset_line(line, distance):
    ahead = np.gradient(line, axis=0)
    ahead /= np.linalg.norm(ahead, axis=1)[:, None]
    return line + distance * np.stack([ahead[:, 1], -ahead[:, 0]], 1)


def thinned(points, clearance):
    kept = []
    for point in points:
        if all(np.linalg.norm(point - other) > clearance for other in kept):
            kept.append(point)
    return np.array(kept)


def fog_offset(ring, distance):
    centre = ring.mean(0)
    away = ring - centre
    return ring + distance * away / np.linalg.norm(away, axis=1)[:, None]


def underside(chin, floor, corner):
    """The chin curling under to the seam in front of the wheels."""
    inward = np.array([0, AXIS_Y, 0]) - chin * (1, 1, 0)
    inward /= np.linalg.norm(inward, axis=1)[:, None]
    fade = smoothstep(0, 5, np.linalg.norm(chin - chin[0], axis=1))[:, None]
    down = np.array([0, 0, -1.])
    curl = [chin, chin + fade * (.12 * inward + .16 * down), chin + fade * (.4 * inward + .3 * down),
            chin + fade * (.9 * inward + .36 * down)]
    back = resample(floor[::-1], .5)
    share = np.linspace(0, 1, len(chin))
    spans = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(back, axis=0), axis=1))])
    target = np.stack([np.interp(share, spans / spans[-1], back[:, axis]) for axis in range(3)], 1)
    target[np.abs(target[:, 0] - corner[0]).argmin()] = corner
    return [grid_surface(PAINT, curl, towards=(0, .4, -1)),
            grid_surface(PAINT, [curl[-1], target], towards=(0, 0, -1))]


def hood_gap(lip, gap_floor):
    """The near wall of the hood's shut line, piece by piece between the corners."""
    walls = []
    for top, bottom in zip(lip, gap_floor):
        places = np.unique(np.concatenate([spread_along(top), spread_along(bottom)]).round(4))
        rows = [np.stack([np.interp(places, spread_along(line), line[:, axis]) for axis in range(3)], 1)
                for line in (top, bottom)]
        walls.append(grid_surface(PAINT, rows, towards=(0, -1, 0), flat=True))
    return walls


def spread_along(line):
    """How far along the line each point is, from 0 to 1."""
    distances = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(line, axis=0), axis=1))])
    return distances / distances[-1]


def fog_scoop(skin, fog):
    """The painted hollow behind the fog light's opening, deepest at the light."""
    outline = teardrop()
    centre, tip = np.array(FOG_CENTRE), np.array(FOG_SCOOP_TIP)
    axis = (tip - centre) / np.linalg.norm(tip - centre)
    reach = np.linalg.norm(tip - centre) + FOG_SCOOP_TIP_RADIUS_IN
    closed = np.vstack([outline, outline[:1]])

    def hollow(places):
        front = skin.points(skin.lay_out(places))
        distance, _ = nearest_on(closed, places)
        distance = np.where(inside(outline, places), distance, 0)
        towards_tip = smoothstep(FOG_RADIUS_IN * .75, reach, (places - centre) @ axis)
        floor_y = FOG_FLOOR_Y * (1 - towards_tip) + front[:, 1] * towards_tip
        depth = np.minimum(front[:, 1], floor_y) - front[:, 1]
        front[:, 1] += depth * smoothstep(-.12, FOG_WALL_IN, distance)
        front[:, 0] = places[:, 0]
        return front

    rings = [shrink(outline, inset) for inset in (.08, .18, .3, .44)]
    grid = hex_grid(outline.min(0), outline.max(0), .4)
    scattered = np.vstack([*rings, spread(grid[inside(shrink(outline, .5), grid)], rings[-1], .2)])
    flat, faces = triangulate(outline, [], scattered[inside(outline, scattered)])
    points = hollow(flat)
    edge = np.linalg.norm(flat[:, None] - outline[None], axis=2)
    on_edge = edge.min(1) < 1e-4
    points[on_edge] = skin.points(fog)[edge.argmin(1)[on_edge]]
    return surface(PAINT, points, mesh_normals(points, faces, (0, 1, 0)), faces)


def shrink(ring, distance):
    ahead = np.roll(ring, -1, 0) - np.roll(ring, 1, 0)
    ahead /= np.linalg.norm(ahead, axis=1)[:, None]
    sideways = np.stack([-ahead[:, 1], ahead[:, 0]], 1)
    moved = ring + distance * sideways
    if np.linalg.norm(moved - ring.mean(0), axis=1).mean() > np.linalg.norm(ring - ring.mean(0), axis=1).mean():
        moved = ring - distance * sideways
    return moved


def mesh_normals(points, faces, towards):
    corners = points[faces]
    facing = np.cross(corners[:, 1] - corners[:, 0], corners[:, 2] - corners[:, 0])
    facing *= np.where(facing @ np.array(towards, float) < 0, -1, 1)[:, None]
    normals = np.zeros_like(points)
    for column in range(3):
        np.add.at(normals, faces[:, column], facing)
    return normals


def turned(profile, centre, segments=40, squash=1.):
    """A profile of (radius, forward) turned about an axis along the car."""
    angles = np.arange(segments) * 2 * np.pi / segments
    x, y, z = centre
    return [np.stack([x + radius * np.cos(angles), np.full(segments, y + forward),
                      z + squash * radius * np.sin(angles)], 1) for radius, forward in profile]


def fog_lamp():
    centre = (FOG_CENTRE[0], FOG_FLOOR_Y, FOG_CENTRE[1])
    dome = [(1.62 * np.sin(a), .12 + .42 * np.cos(a)) for a in np.linspace(np.pi / 2, .002, 7)]
    return [grid_surface(DARK, turned([(1.98, -.1), (1.98, .22), (1.82, .28)], centre), closed=True, towards=(0, 1, 0)),
            grid_surface(CHROME, turned([(1.82, .28), (1.70, .24), (1.62, .1)], centre), closed=True, towards=(0, 1, 0)),
            grid_surface(FOG, turned(dome, centre), closed=True, towards=(0, 1, 0))]


def mouth_roll(skin):
    material, rows, faces = grid_surface(PAINT, skin.mouth_lip(), towards=(0, 1, 0))
    # Shaded like the skin where they meet.
    count = len(skin.mouth_roll)
    normals = normals_of(skin.points, skin.mouth_roll)
    normals[[0, -1], 0] = 0
    rows[:count] = table(skin.mouth_lip()[0], normals)
    return material, rows, faces


def mouth_box(skin):
    """The dark duct behind the mouth."""
    edge = skin.mouth_lip()[-1]
    back_y = edge[:, 1].min() - MOUTH_DEPTH_IN + 1.2
    back = np.stack([edge[:, 0] * .97, np.full(len(edge), back_y), edge[:, 2] * .96 - .6], 1)
    middle = np.stack([np.zeros(len(edge)), back[:, 1], np.full(len(edge), -15.4)], 1)
    return [grid_surface(DARK, [edge, back], towards=(0, 0, 0)), grid_surface(DARK, [back, middle], towards=(0, 1, 0))]


def main():
    output = Path(sys.argv[sys.argv.index('--') + 1]).resolve()
    build_bumper(output)


main()
