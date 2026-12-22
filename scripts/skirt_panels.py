"""Shared tools for authoring NA side skirts that change shape along the car.

A skirt is a sheet in (y, z) lifted onto shape(y, z), its distance from the centreline.
Most are end panels falling straight from the body to a set width at the ground, with a
scoop let into them below the door. Its ends follow the traced wheel arches and its inner edges follow the door's shut lines.
Lengths are inches: X spans the car, +Y is forward, Z is up.
"""
import math

import numpy as np
from mathutils import Vector

from kit_panels import ARCH_BOTTOM_Z, ARCH_TOP_Z, Edge, add_mesh, arch_edges, gaussian_smooth, panel, reference, rounded_loop

# (y, z) just below the groove that runs along the body at bumper height, front and rear.
BODY_LINE = ((40.0, -7.55), (106.0, -8.1))
# (y, z) just below the door's lower shut line.
DOOR_SILL = ((52.7, -16.15), (93.0, -16.3))
# (y, z) down the panel side of the door's rear and front shut lines.
REAR_SEAM = [(48.8, -7.5), (48.95, -8), (49.3, -9), (49.6, -10), (49.95, -11), (50.35, -12), (50.75, -13), (51.15, -14), (51.6, -15), (52.3, -15.9), (52.75, -16.2)]
FRONT_SEAM = [(94.6, -7.9), (94.4, -9), (94.3, -10), (94.15, -11), (93.95, -12), (93.75, -13), (93.55, -14), (93.35, -15), (93.1, -15.9), (93.0, -16.3)]

# Heights the body side is sampled at: clear of the door's lower shut line, and stopping
# where the sill starts to tuck under. Below that the body's slope is carried on.
BODY_SAMPLE_Z = np.array([-17.0, -16.5, *np.arange(-15.4, -7.9, .4)])
BODY_STEP_Y = .5
# How far a panel's face stands off the body where it is flush: the thickness of the moulding.
SEAT = .13
# How far a panel laps past the arch line, so its wall hides the stock edge behind it.
ARCH_LAP = .06
# Returns run straight into the car, whichever way the face is turned.
SKIRT_EDGE = Edge(radius=.13, level=(1, 0, 0), clearance=.16)
SKIRT_SPACING = (.44, .17)
RETURN_DEPTH = 4.0
# The stock sill's lowest edge hangs just inboard of this line, and the floor behind it.
SILL_LIP_X, SILL_LIP_Z = 28.9, -21.0
FLOOR_X, FLOOR_Z, FLOOR_SETBACK = 25.4, -21.1, 6


def line(points, y):
    """Height of a straight (y, z) line, carried on past both ends."""
    (y0, z0), (y1, z1) = points
    return z0 + (np.asarray(y, dtype=float) - y0) * (z1 - z0) / (y1 - y0)


def seam_y(seam, z):
    ys, zs = np.array(seam[::-1]).T
    return np.interp(z, zs, ys)


def facet_edge(seam, z):
    """A shut line as one smooth bow, carried on straight below the door.

    The panels take their shape from it, so its tight lower corner must not show in them.
    """
    ys, zs = np.array([point for point in seam if point[1] > -15.5]).T
    bow = np.polynomial.Polynomial.fit(zs, ys, 2)
    low = zs.min()
    return bow(np.maximum(z, low)) + bow.deriv()(low) * np.minimum(z - low, 0)


def ramp(distance, radius):
    """max(distance, 0) with its corner filleted over +-radius."""
    eased = (np.clip(distance, -radius, radius) + radius) ** 2 / (4 * radius)
    return np.where(distance > radius, distance, eased)


def lower_of(a, b, radius):
    return a - ramp(a - b, radius)


def upper_of(a, b, radius):
    return a + ramp(b - a, radius)


def section(z, points, radii):
    """A cross-section through (z, x) points from the top down, inner corners filleted.

    Points may vary along the car. The first and last straight carry on past their ends.
    """
    slopes = [(low[1] - high[1]) / (high[0] - low[0]) for high, low in zip(points, points[1:])]
    x = points[0][1] + slopes[0] * (points[0][0] - z)
    for (corner_z, _), before, after, radius in zip(points[1:], slopes, slopes[1:], radii):
        x = x + (after - before) * ramp(corner_z - z, radius)
    return x


def end_panel(y, z, body, bottom_z, bottom_x):
    """A flat face from the body line down to bottom_x at the skirt's lower edge."""
    top_z = line(BODY_LINE, y)
    top_x = body(y, top_z) + SEAT
    return top_x + (bottom_x - top_x) * (top_z - z) / (top_z - bottom_z)


def scooped(y, z, body, panel_x, floor, rises, radius=.25, crease=.15):
    """Let a scoop with the given floor into the end panels, below and beside the door.

    The panels start flush at the door's shut lines and climb away from them by `rises`
    (rear, front) inches per inch until they reach panel_x. Where these facets cross the
    sloping floor they make the diagonal creases running down from the door's corners.
    """
    facet = (rises[0] * ramp(facet_edge(REAR_SEAM, z) - y, radius)
             + rises[1] * ramp(y - facet_edge(FRONT_SEAM, z), radius))
    return lower_of(panel_x, upper_of(body(y, z) + SEAT + facet, floor, crease), radius)


def rises_to(tips, climb):
    """Facet slopes whose creases reach the floor's foot, `climb` inches out, at y = tips."""
    return climb / (REAR_SEAM[-1][0] - tips[0]), climb / (tips[1] - FRONT_SEAM[-1][0])


def smooth_arches():
    """arch_edges() without the small steps left by tracing it."""
    zs = np.linspace(ARCH_BOTTOM_Z, ARCH_TOP_Z, 57)

    def fitted(edge):
        curve = np.polynomial.Polynomial.fit(zs, edge(zs), 6)
        return lambda z: curve(np.clip(z, ARCH_BOTTOM_Z, ARCH_TOP_Z))

    return tuple(fitted(edge) for edge in arch_edges())


def body_side(arches):
    """The stock body side as a smooth x(y, z) out to both arches, without its shut lines."""
    body = reference(['Stock • skirts', 'Stock • fenders-front', 'NA • Fixed shell'])
    rear, front = arches
    ys = np.arange(36.0, 111.01, BODY_STEP_Y)
    depths = np.empty((len(ys), len(BODY_SAMPLE_Z)))
    for j, z in enumerate(BODY_SAMPLE_Z):
        on_body = (ys > rear(z) + .4) & (ys < front(z) - .4)
        hits = [body.ray_cast(Vector((50, y, z)), Vector((-1, 0, 0)), 50)[0] for y in ys[on_body]]
        if any(hit is None for hit in hits):
            raise RuntimeError(f'Missing body side at height {z}')
        xs = np.array([hit.x for hit in hits])
        # Shut lines are under an inch wide, so the widest neighbour bridges them.
        padded = np.pad(xs, 2, 'edge')
        widest = np.max([padded[k:len(xs) + k] for k in range(5)], axis=0)
        depths[:, j] = np.interp(ys, ys[on_body], gaussian_smooth(widest, 3, False))
    # One cubic per station irons out the door's lower edge, which would crease the panels.
    curves = np.polynomial.polynomial.polyfit(BODY_SAMPLE_Z - BODY_SAMPLE_Z.mean(), depths.T, 3)
    curves = gaussian_smooth(curves.T, 1, False).T

    def side(y, z):
        row = np.clip((y - ys[0]) / BODY_STEP_Y, 0, len(ys) - 1.001)
        i, blend = row.astype(int), row % 1
        height = np.clip(z, BODY_SAMPLE_Z[0], BODY_SAMPLE_Z[-1]) - BODY_SAMPLE_Z.mean()
        terms = [curve[i] * (1 - blend) + curve[i + 1] * blend for curve in curves]
        slope = sum(power * term * height ** (power - 1) for power, term in enumerate(terms) if power)
        below = np.minimum(z - BODY_SAMPLE_Z[0], 0)
        return sum(term * height ** power for power, term in enumerate(terms)) + slope * below

    return side


def skirt_outline(arches, bottom_z, has_front_panel, softness=.1):
    """The skirt's edge in (y, z), inset by the edge roll that panel() adds back."""
    rear, front = arches
    inset = SKIRT_EDGE.radius
    rear_end = lambda z: rear(z) - ARCH_LAP + inset
    front_end = lambda z: front(z) + ARCH_LAP - inset
    rear_low, front_low = float(rear_end(-18)), float(front_end(-18))
    bottom = [(y, bottom_z(y) + inset) for y in np.linspace(rear_low, front_low, 90)]
    top_z = lambda y: float(line(BODY_LINE, y)) - inset
    sill_z = lambda y: float(line(DOOR_SILL, y)) - inset

    def end(edge, low, high):
        return [(float(edge(z)), z) for z in np.linspace(low, high, 30)]

    def seam(points, side):
        return [(y + side * inset, z) for y, z in points if top_z(y) > z > sill_z(y)]

    if has_front_panel:
        high = top_z(108)
        forward = [*end(front_end, bottom[-1][1], high), (94.6 + inset, top_z(94.6)), *seam(FRONT_SEAM, 1), (93.0 + inset, sill_z(93))]
    else:
        forward = end(front_end, bottom[-1][1], sill_z(105))
    high = top_z(38)
    rearward = [(52.75 - inset, sill_z(52.75)), *seam(REAR_SEAM, -1)[::-1], (48.8 - inset, top_z(48.8)), *end(rear_end, bottom[0][1], high)[::-1]]
    return rounded_loop([*bottom[1:-1], *forward, *rearward], softness)


def underside(collection, side, bottom_z, face_x, span, material):
    """A dark closing strip from the skirt's lower return to the floor.

    Without it the painted stock sill hangs in view below a raised lower edge.
    """
    ys = np.linspace(*span, 60)
    inner_x = face_x(ys) - RETURN_DEPTH + .5
    low = bottom_z(ys) + .06
    rows = [(inner_x, low), (np.minimum(inner_x - .1, SILL_LIP_X), np.minimum(low, SILL_LIP_Z)), (np.full_like(ys, FLOOR_X), np.minimum(low, FLOOR_Z))]
    # The floor strip ends further back, where nothing in front of it shows its corners.
    floor_ys = np.linspace(span[0] + FLOOR_SETBACK, span[1] - FLOOR_SETBACK, len(ys))
    positions = np.vstack([np.stack([side * x, row_ys, z], axis=1) for (x, z), row_ys in zip(rows, (ys, ys, floor_ys))])
    count = len(ys)
    faces = [(r * count + i, r * count + i + 1, (r + 1) * count + i + 1, (r + 1) * count + i)
             for r in range(len(rows) - 1) for i in range(count - 1)]
    if side > 0:
        faces = [face[::-1] for face in faces]
    normals = np.tile([side * .7, 0, -math.sqrt(1 - .7 ** 2)], (len(positions), 1))
    add_mesh(f"{collection.name}_Under{'R' if side > 0 else 'L'}", collection, positions, normals, faces, material)


def add_skirts(collection, materials, shape, bottom_z, has_front_panel=True, spacing=SKIRT_SPACING):
    """Both sides of a skirt from shape(y, z, body, arches) and the lower edge bottom_z(y)."""
    arches = smooth_arches()
    body = body_side(arches)
    skin = lambda y, z: shape(y, z, body, arches)
    outline = skirt_outline(arches, bottom_z, has_front_panel)
    mirrored = (outline * (-1, 1))[::-1]
    right = lambda y, z: np.stack([skin(y, z), y, z], axis=1)
    left = lambda y, z: np.stack([-skin(-y, z), -y, z], axis=1)
    # Kept back from the wheels, so its ends stay behind the panels' returns.
    span = float(arches[0](-18)) + 1.8, float(arches[1](-18)) - 1.8
    for side, surface, loop in (('R', right, outline), ('L', left, mirrored)):
        panel(f'{collection.name}_Skirt{side}', collection, surface, loop, [], materials['paint'], RETURN_DEPTH, spacing=spacing, edge=SKIRT_EDGE)
    for side in (1, -1):
        underside(collection, side, bottom_z, lambda y: skin(y, bottom_z(y)), span, materials['backing'])
