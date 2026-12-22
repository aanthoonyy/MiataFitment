"""Build the 2001-2005 NB2 from the NB1: its own shell, with its lamps, and its stock front bumper.

blender -b --python-exit-code 1 --python scripts/build-nb2-body.py -- <output folder>

Reads the NB1's split body in public/ and writes nb2_render.glb and body/nb2/bumper-front/stock.glb.
Only the lamps differ in the shell. Every other vertex, and with them every seam, is the NB1's,
so the NB1's skirts, roof, mirrors and rear bumper fit both cars. Rerunning gives the same files.

Inches throughout: x across the car, y forward, z up. The mouth, fog lights and lamp insides are
measured from a head-on photo whose camera was fitted to the lamps, hood line and windshield.
"""
import sys
from pathlib import Path

import numpy as np
from mathutils import Vector
from mathutils.geometry import delaunay_2d_cdt

sys.path.insert(0, str(Path(__file__).resolve().parent))
from glb_mesh import GlbWriter, read_glb, read_surfaces  # noqa: E402

PUBLIC = Path(__file__).resolve().parents[1] / 'public'
NB1_SHELL = PUBLIC / 'nb_render.glb'
NB1_BUMPER = PUBLIC / 'body/nb/bumper-front/stock.glb'

PAINT = 'Miata_Paint_ClassicRed'
HEADLIGHT, TAIL_LIGHT = 'Miata_Lens_Running', 'Miata_Lens_TailRed'
RUBBER, CHROME = 'Miata_Seal_Rubber', 'Miata_Reflector_Chrome'
DARK, GRILLE = 'Miata_Duct_Dark', 'Miata_Grille_Black'
REFLECTOR, PROJECTOR, COVER = 'Miata_Headlight_Reflector', 'Miata_Headlight_Projector', 'Miata_Headlight_Cover'
SIGNAL, FOG = 'Miata_Lens_Signal', 'Miata_Lens_Fog'
TAIL_BRAKE, TAIL_SIGNAL, TAIL_REVERSE = 'Miata_Tail_Brake', 'Miata_Tail_Signal', 'Miata_Tail_Reverse'


def finish(name, colour, metallic=0., roughness=.4, coat=None, glow=None, alpha=1., matt=False):
    material = {'name': name, 'doubleSided': True, 'pbrMetallicRoughness': {
        'baseColorFactor': [*colour, alpha], 'metallicFactor': metallic, 'roughnessFactor': roughness}}
    if coat is not None:
        material['extensions'] = {'KHR_materials_clearcoat': {'clearcoatFactor': 1, 'clearcoatRoughnessFactor': coat}}
    if matt:
        material['extensions'] = {'KHR_materials_specular': {'specularFactor': 0}}
    if glow:
        material['emissiveFactor'] = list(glow)
    if alpha < 1:
        material['alphaMode'] = 'BLEND'
    return material


MATERIALS = (
    finish(RUBBER, (.006, .007, .008), roughness=.65),
    finish(DARK, (.008, .008, .009), roughness=.95, matt=True),
    finish(GRILLE, (.035, .035, .037), roughness=.8, matt=True),
    finish(CHROME, (.62, .62, .62), metallic=1, roughness=.3),
    finish(REFLECTOR, (.66, .68, .71), metallic=1, roughness=.2, glow=(.02, .021, .022)),
    finish(PROJECTOR, (.05, .055, .065), roughness=.05, coat=.02),
    finish(COVER, (.9, .93, .96), roughness=.03, coat=.02, alpha=.10),
    finish(SIGNAL, (.52, .29, .15), metallic=.35, roughness=.2, glow=(.05, .02, .006)),
    finish(FOG, (.50, .54, .60), metallic=.6, roughness=.12, coat=.02),
    finish(TAIL_BRAKE, (.42, .008, .01), roughness=.12, coat=.03, glow=(.16, .004, .004)),
    finish(TAIL_SIGNAL, (.62, .26, .12), roughness=.14, coat=.03, glow=(.07, .02, .006)),
    finish(TAIL_REVERSE, (.50, .29, .24), roughness=.14, coat=.03, glow=(.04, .014, .012)),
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

LAMP_NOTCH = 7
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


def catmull(points, steps, closed=False):
    """A smooth curve through the points, with `steps` pieces between each pair."""
    points = np.array(points, float)
    padded = np.vstack([points[-1:], points, points[:2]]) if closed else np.vstack(
        [2 * points[:1] - points[1:2], points, 2 * points[-1:] - points[-2:-1]])
    rows = []
    for a, b, c, d in zip(padded, padded[1:], padded[2:], padded[3:]):
        for t in np.arange(steps) / steps:
            rows.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t ** 2
                              + (3 * b - a - 3 * c + d) * t ** 3))
    return np.array(rows if closed else [*rows, points[-1]])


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

    def __init__(self, seam):
        self.seam = {name: resample(line, .25) for name, line in seam.items()}
        ring = np.array(SKIN_POINTS, float)
        places = flatten(ring)
        sideways = places[:, 0] > .01
        self.radius = ThinPlate(np.vstack([places, places[sideways] * (-1, 1)]),
                                np.concatenate([radius_of(ring), radius_of(ring[sideways])]), stiffness=SKIN_STIFFNESS)
        # The lamp's edge ends in a small notch, which the skin around it ignores.
        eased = seam | {'lamp': seam['lamp'][[*range(LAMP_NOTCH), -1]]}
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


def bumper_seam(document, binary):
    """The NB1 bumper's own edge vertices, looked up by their rounded positions."""
    [(_, vertices, _)] = read_surfaces(document, binary)
    points = np.stack([vertices[:, 0], -vertices[:, 2], vertices[:, 1]], 1).astype(np.float64)

    def exact(line):
        found = []
        for point in line:
            distances = np.linalg.norm(points - point, axis=1)
            if distances.min() > .06:
                raise RuntimeError(f'No bumper vertex at {point}')
            found.append(points[distances.argmin()])
        return np.array(found)
    return exact


def build_bumper(output):
    document, binary = read_glb(NB1_BUMPER)
    exact = bumper_seam(document, binary)
    lines = HOOD_LIP, LAMP_EDGE, FENDER_EDGE, HOOD_GAP_FLOOR, FLOOR_SEAM
    hood, lamp, fender, gap, floor = map(exact, lines)
    seams = [(line, exact(np.array(points) * (-1, 1, 1)))
             for line, points in zip((hood, lamp, fender, gap, floor), lines)]
    hood[0, 0] = gap[0, 0] = floor[0, 0] = 0
    skin = BumperSkin({'hood': hood, 'lamp': lamp, 'fender': fender})
    fog = skin.lay_out(teardrop())
    face, chin = face_surface(skin, fog)
    parts = [face, *underside(chin, floor), hood_gap(hood, gap), fog_scoop(skin, fog), *fog_lamp(), mouth_roll(skin), *mouth_box(skin)]
    GlbWriter(document, binary, MATERIALS).write(
        output / 'body/nb2/bumper-front/stock.glb', 'NB2_Stock_bumper-front', merged(settle_left(both_sides(parts), seams)))


def settle_left(surfaces, seams):
    """The NB1's sides differ by a few hundredths, so the mirrored edges move onto the left side's own."""
    for material, vertices, _ in surfaces:
        points = np.stack([-vertices[:, 0], -vertices[:, 2], vertices[:, 1]], 1)
        for right, left in seams if material == PAINT else ():
            distance, place = nearest_on(right, points)
            touching = (distance < 1e-4) & (vertices[:, 0] < 0)
            vertices[touching, :3] = along(left, place[touching])[:, [0, 2, 1]] * (1, 1, -1)
    return surfaces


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


def underside(chin, floor):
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
    corner = np.abs(target[:, 0] - floor[1, 0]).argmin()
    target[corner] = floor[1]
    return [grid_surface(PAINT, curl, towards=(0, .4, -1)),
            grid_surface(PAINT, [curl[-1], target], towards=(0, 0, -1))]


def hood_gap(lip, gap_floor):
    """The near wall of the hood's shut line."""
    top = np.vstack([lip[:3], lip[4:]])
    return grid_surface(PAINT, [top, gap_floor], towards=(0, -1, 0), flat=True)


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
    """The dark duct behind the mouth, with the crossbar and uprights seen through it."""
    edge = skin.mouth_lip()[-1]
    back_y = edge[:, 1].min() - MOUTH_DEPTH_IN + 1.2
    back = np.stack([edge[:, 0] * .97, np.full(len(edge), back_y), edge[:, 2] * .96 - .6], 1)
    middle = np.stack([np.zeros(len(edge)), back[:, 1], np.full(len(edge), -15.4)], 1)
    parts = [grid_surface(DARK, [edge, back], towards=(0, 0, 0)), grid_surface(DARK, [back, middle], towards=(0, 1, 0))]
    across = np.linspace(0, 14.9, 12)
    upper = slice(0, int(edge[:, 0].argmax()) + 1)
    front = np.interp(across, edge[upper, 0], edge[upper, 1]) - 1.5
    bar = [np.stack([across, front + forward, np.full(12, height)], 1)
           for forward, height in ((-.8, -14.75), (0, -14.85), (0, -15.35), (-.8, -15.45))]
    parts.append(grid_surface(GRILLE, bar, towards=(0, 1, 0), flat=True))
    for x in (4.2, 9.6):
        y = np.interp(x, across, front) - .1
        lower = edge[:upper.stop - 1:-1]
        lower_lip = np.interp(x, lower[:, 0], lower[:, 2])
        parts.append(grid_surface(GRILLE, [[(x - .16, y - .8, z), (x - .16, y, z), (x + .16, y, z), (x + .16, y - .8, z)]
                                           for z in (-12.7, lower_lip + .3)], towards=(0, 1, 0), flat=True))
    return parts


# --- lamps ----------------------------------------------------------------------------------

# Inside the headlight, as (x, z) seen from the front.
LAMP_GASKET_IN = .24
PROJECTOR_CENTRE, HIGH_BEAM_CENTRE, SIGNAL_CENTRE = (26.55, -3.42), (22.15, -3.62), (17.55, -4.22)
PROJECTOR_RADIUS_IN = 1.72
HIGH_BEAM_SIZE, SIGNAL_SIZE = (2.2, 1.95), (1.42, 1.18)
LAMP_FLOOR_IN = .55
FLUTE_IN = .2
# How much of the glass's sweep the bowls behind it follow.
BOWL_LEAN = .7


def outline_of(vertices, faces):
    """The edge loop of a lens on the +x side, with its interior points."""
    points = np.stack([vertices[:, 0], -vertices[:, 2], vertices[:, 1]], 1).astype(np.float64)
    lookup, welded = {}, []
    for point in points:
        welded.append(lookup.setdefault(tuple(np.round(point, 3)), len(lookup)))
    unique = np.zeros((len(lookup), 3))
    unique[welded] = points
    corners = np.array(welded)[faces]
    steps = {}
    for face in corners:
        for start, end in zip(face, np.roll(face, -1)):
            steps[(int(start), int(end))] = True
    onward = {a: b for a, b in steps if (b, a) not in steps and unique[a, 0] > 0}
    first = min(onward)
    loop = [first]
    while onward[loop[-1]] != first:
        loop.append(onward[loop[-1]])
    if len(loop) != len(onward):
        raise RuntimeError('The lens has more than one edge')
    return unique[loop], unique[unique[:, 0] > 0]


def lens_height(points, stiffness=.02):
    """How far forward the lens stands at each (x, z)."""
    return ThinPlate(points[:, [0, 2]], points[:, 1], stiffness)


def on_lens(height, flat, sunk):
    return np.stack([flat[:, 0], height(flat) - sunk, flat[:, 1]], 1)


def ellipse(centre, size, count=48):
    angles = np.arange(count) * 2 * np.pi / count
    return np.array(centre) + np.stack([np.cos(angles), np.sin(angles)], 1) * size


def headlight(vertices, faces):
    loop, points = outline_of(vertices, faces)
    height = lens_height(points)
    rim = loop[:, [0, 2]]
    smooth = shrink(catmull(rim, 4, closed=True), LAMP_GASKET_IN)
    inner_edge = shrink(catmull(rim, 4, closed=True), LAMP_GASKET_IN + .06)
    glass = lambda flat: on_lens(height, flat, 0.)  # noqa: E731
    floor = lambda flat: on_lens(height, flat, LAMP_FLOOR_IN)  # noqa: E731
    outer = np.repeat(loop, 4, axis=0) * (1 - np.tile(np.arange(4) / 4, len(loop)))[:, None] + np.repeat(
        np.roll(loop, -1, 0), 4, axis=0) * np.tile(np.arange(4) / 4, len(loop))[:, None]
    # The gasket: from the sheet metal, over a small bead, to the glass and down to the reflector.
    bead = (outer + glass(smooth)) / 2 + (0, .10, 0)
    parts = [grid_surface(RUBBER, [outer, bead, glass(smooth), floor(inner_edge)], closed=True, towards=(0, 1, 0))]
    parts.append(lens_patch(COVER, smooth, [], glass, .8))
    bowls = [ellipse(PROJECTOR_CENTRE, (PROJECTOR_RADIUS_IN,) * 2), ellipse(HIGH_BEAM_CENTRE, HIGH_BEAM_SIZE),
             ellipse(SIGNAL_CENTRE, SIGNAL_SIZE)]
    parts.append(lens_patch(REFLECTOR, inner_edge, bowls, floor, .6))
    parts += projector_bowl(floor(bowls[0]))
    parts += beam_bowl(floor(bowls[1]))
    parts += signal_bowl(floor(bowls[2]))
    return parts


def lens_patch(material, outline, holes, place, step):
    grid = hex_grid(outline.min(0), outline.max(0), step)
    fixed = np.vstack([outline, *holes])
    keep = inside(outline, grid)
    for hole in holes:
        keep &= ~inside(hole, grid)
    flat, faces = triangulate(outline, holes, spread(grid[keep], fixed, step * .45))
    return surface(material, place(flat), normals_of_lens(place, flat), faces)


def normals_of_lens(place, flat, step=.02):
    normals = np.cross(place(flat + (step, 0)) - place(flat - (step, 0)), place(flat + (0, step)) - place(flat - (0, step)))
    return normals * np.where(normals[:, 1] < 0, -1, 1)[:, None]


def sunk_ring(rim, scale, depth, lean=BOWL_LEAN):
    """The rim drawn in towards its middle and set back, leaning part of the way the glass does."""
    middle = rim.mean(0)
    ring = middle + (rim - middle) * (scale, lean * scale, scale)
    ring[:, 1] -= depth
    return ring


def dome(rim, radius, depth, height, segments=32, steps=8):
    """A round glass standing out of a bowl, facing straight ahead."""
    middle = rim.mean(0) - (0, depth, 0)
    profile = [(radius * np.sin(angle), height * np.cos(angle)) for angle in np.linspace(np.pi / 2, .002, steps)]
    return turned([(radius, -.5), *profile], middle, segments)


def groove(rim, bowl_edge):
    """The dark line that sets a bowl off from the reflector around it."""
    return grid_surface(DARK, [rim, bowl_edge], closed=True, towards=(0, 1, 0))


def projector_bowl(rim):
    bowl = [sunk_ring(rim, .955, .06, 1), sunk_ring(rim, .86, .35), sunk_ring(rim, .72, .62), sunk_ring(rim, .02, .75)]
    return [groove(rim, bowl[0]), grid_surface(REFLECTOR, bowl, closed=True, towards=(0, 1, 0)),
            grid_surface(CHROME, turned([(1.22, -.4), (1.22, .06), (1.10, .10), (1.06, -.1)], rim.mean(0) - (0, .55, 0)),
                         closed=True, towards=(0, 1, 0)),
            grid_surface(PROJECTOR, dome(rim, 1.08, .55, .62), closed=True, towards=(0, 1, 0))]


def beam_bowl(rim):
    bowl = [sunk_ring(rim, .96, .07, 1), sunk_ring(rim, .78, .45), sunk_ring(rim, .55, .70), sunk_ring(rim, .3, .84),
            sunk_ring(rim, .02, .88)]
    return [groove(rim, bowl[0]), grid_surface(REFLECTOR, bowl, closed=True, towards=(0, 1, 0), flat=True),
            grid_surface(CHROME, dome(rim, .44, .6, .42, 20, 6), closed=True, towards=(0, 1, 0))]


def signal_bowl(rim):
    middle = rim.mean(0)
    slopes = np.linalg.lstsq((rim - middle)[:, [0, 2]], rim[:, 1] - middle[1], rcond=None)[0]
    plate = lambda flat: np.stack(  # noqa: E731
        [flat[:, 0], middle[1] - .12 + (flat - middle[[0, 2]]) @ slopes, flat[:, 1]], 1)
    back = sunk_ring(rim, .9, .35, 1)
    return [groove(rim, back), groove(back, sunk_ring(back, .02, 0)),
            fluted(SIGNAL, SIGNAL_CENTRE, np.array(SIGNAL_SIZE) * .95, plate, 1)]


def fluted(material, centre, size, place, facing, pitch=FLUTE_IN):
    """An oval of upright flutes, each rounded by its shading."""
    count = max(4, int(round(2 * size[0] / pitch)))
    edges = centre[0] + size[0] * np.linspace(-1, 1, count + 1)
    half = size[1] * np.sqrt(np.clip(1 - ((edges - centre[0]) / size[0]) ** 2, 0, 1))
    points, normals, faces = [], [], []
    for left, right, low, high in zip(edges, edges[1:], half, half[1:]):
        levels = np.linspace(-1, 1, 7)
        start = 7 * len(points)
        for x, reach, lean in ((left, low, -.55), (right, high, .55)):
            flat = np.stack([np.full(7, x), centre[1] + reach * levels], 1)
            smooth = normals_of_lens(place, flat) * facing
            smooth /= np.linalg.norm(smooth, axis=1)[:, None]
            points.append(place(flat))
            normals.append(smooth + (lean, 0, 0))
        faces += [face for i in range(6) for face in ((start + i, start + i + 7, start + i + 8), (start + i, start + i + 8, start + i + 1))]
    return surface(material, np.vstack(points), np.vstack(normals), np.array(faces))


# On the tail light, as (x, z) seen from behind: brake light, then reverse light, then the ring over both.
TAIL_LIFT_IN = .06
BRAKE_CENTRE, BRAKE_SIZE = (26.65, -.78), (2.55, 2.55)
REVERSE_CENTRE, REVERSE_SIZE = (19.35, -.86), (2.5, 2.45)
RING_CENTRE, RING_RADIUS_IN, RING_HOLE_IN = (23.55, -.78), 2.95, 1.98


def rearmost(corners, flat):
    """How far back a mesh reaches at each (x, z)."""
    a, b, c = corners[:, 0], corners[:, 1], corners[:, 2]
    area = (b[:, 0] - a[:, 0]) * (c[:, 2] - a[:, 2]) - (c[:, 0] - a[:, 0]) * (b[:, 2] - a[:, 2])
    a, b, c, area = (rows[np.abs(area) > 1e-6] for rows in (a, b, c, area))
    x, z = flat[:, :1], flat[:, 1:]
    second = ((x - a[:, 0]) * (c[:, 2] - a[:, 2]) - (c[:, 0] - a[:, 0]) * (z - a[:, 2])) / area
    third = ((b[:, 0] - a[:, 0]) * (z - a[:, 2]) - (x - a[:, 0]) * (b[:, 2] - a[:, 2])) / area
    y = a[:, 1] + second * (b[:, 1] - a[:, 1]) + third * (c[:, 1] - a[:, 1])
    return np.where((second > -1e-6) & (third > -1e-6) & (second + third < 1 + 1e-6), y, np.inf).min(1)


def tail_light(vertices, faces):
    """What the NB2 shows through the NB1's lens: laid just over it, as the outlines are the same."""
    loop, points = outline_of(vertices, faces)
    # The lens's wall runs back to the body; only its face carries the lights.
    edge = {tuple(point) for point in loop.round(2)}
    sweep = lens_height(np.array([point for point in points if tuple(point.round(2)) not in edge]))
    corners = np.stack([vertices[:, 0], -vertices[:, 2], vertices[:, 1]], 1).astype(np.float64)[faces]
    height = lambda flat: np.minimum(sweep(flat), rearmost(corners, flat))  # noqa: E731
    at = lambda lift: lambda flat: on_lens(height, flat, lift)  # noqa: E731
    ring = [at(lift)(ellipse(RING_CENTRE, (radius, radius), 64)) for radius, lift in (
        (RING_RADIUS_IN, .02), (RING_RADIUS_IN - .1, .16), (RING_HOLE_IN + .12, .18), (RING_HOLE_IN, .09))]
    return [fluted(TAIL_BRAKE, BRAKE_CENTRE, BRAKE_SIZE, at(TAIL_LIFT_IN), -1),
            fluted(TAIL_REVERSE, REVERSE_CENTRE, REVERSE_SIZE, at(TAIL_LIFT_IN), -1),
            grid_surface(TAIL_BRAKE, ring, closed=True, towards=(0, -1, 0)),
            fluted(TAIL_SIGNAL, RING_CENTRE, (RING_HOLE_IN,) * 2, at(.10), -1)]


def build_shell(output):
    document, binary = read_glb(NB1_SHELL)
    surfaces = read_surfaces(document, binary)
    lenses = {name: (vertices, faces) for name, vertices, faces in surfaces}
    kept = [entry for entry in surfaces if entry[0] != HEADLIGHT]
    lamps = merged(both_sides(headlight(*lenses[HEADLIGHT]) + tail_light(*lenses[TAIL_LIGHT])))
    GlbWriter(document, binary, MATERIALS).write(output / 'nb2_render.glb', 'NB2_Body_Shell', kept + lamps)


def main():
    output = Path(sys.argv[sys.argv.index('--') + 1]).resolve()
    build_shell(output)
    build_bumper(output)


main()
