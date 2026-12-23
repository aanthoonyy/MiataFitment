"""The ND's retractable fastback roof, drawn to photographs of the real car.

One smooth skin runs from the windshield's header to the rear deck. Three outlines are then cut
out of it: the side windows, the notch the rear window stands in, and the panel seams.
Inches: x across the car (+x side given, the other side mirrored), y forward, z up.
"""
import numpy as np

PAINT, GLASS, BLACK = 'Miata_Paint_ClassicRed', 'Miata_Glass_Tinted', 'Miata_Underbody_Black'

# Lines along the car, as (y, x, z). FOOT lies on the body, RIDGE is the shoulder over the side
# windows that becomes the top of the buttress, CENTRE is the middle of the car.
FOOT_X = ((8, 24.2), (11, 25.2), (15, 26.3), (20, 27.2), (25, 27.9), (30, 28.6), (35, 29.1), (40, 29.4), (43.5, 29.2))
# The foot runs this far below the fender's paint, so no gap shows between its flat triangles.
FOOT_SUNK = .1
BELT = ((43.5, 29.0, 5.2), (45.5, 28.35, 4.9), (56, 28.5, 4.9), (68, 28.5, 4.9))
RIDGE = ((8, 23.4, 5.4), (11, 24.1, 6.35), (15, 24.7, 7.6), (20, 24.9, 9.1), (25, 24.5, 11.05), (30, 23.8, 13.35),
         (35, 23.0, 15.55), (40, 22.4, 17.2), (45, 22.1, 18.25), (50, 22.05, 18.75), (57, 22.2, 18.8), (66.5, 22.7, 17.65))
CENTRE = ((8, 7.4), (15, 9.4), (20, 11.2), (25, 13.4), (30, 15.8), (35, 18.0), (40, 19.7), (45, 20.7), (50, 21.2),
          (57, 21.35), (66.5, 20.05))
# How steeply the skin crosses the ridge, in degrees from level.
RIDGE_LEAN = ((8, 25), (15, 30), (25, 34), (35, 38), (45, 42), (66.5, 42))

# The rear window's notch: its half width along the car, and where the roof ends above it.
NOTCH_X = ((4, 21.9), (11, 22.7), (16, 23.5), (19.5, 23.7), (23, 22.8), (27, 21.6), (31, 20.6), (36, 19.8), (45, 19.6))
NOTCH_FRONT_Y, NOTCH_CORNER = 38.6, 2.6

# The side window's outline, seen from the side, from the belt line round the back and forward.
WINDOW = ((70, 4.0), (45.6, 4.0), (44.2, 6.0), (41.4, 8.2), (38.4, 10.4), (36.4, 11.9), (35.9, 12.7), (36.5, 13.3),
          (39.0, 14.5), (42.5, 15.9), (46.5, 17.0), (51.0, 17.55), (56.5, 17.65), (62.5, 17.4), (65.0, 16.6), (70, 12.2))
# The black pillar between the door glass and the fixed pane, at the belt and at the top.
PILLAR_Y, PILLAR_HALF = (45.2, 45.2), .55
GLASS_DEPTH, SEAM_HALF, SEAM_DEPTH = .28, .07, .16
# Where the skin's own side glass stops, inside the door's glass.
SIDE_GLASS_FRONT_Y = 50.
ROOF_SEAM_Y = 43.4

REAR_GLASS = ((25.2, 8.3), (31.5, 13.1), (37.6, 17.4), (41.5, 19.6))
REAR_GLASS_BOW, REAR_GLASS_CROWN = 1.3, 1.1
# The black band round the glass ends this far up it, seen from above.
REAR_BAND_Y = (26.8, 37.4)
SHELF_REACH, SHELF_RISE = 7.5, .05

ROWS, SIDE_COLUMNS, TOP_COLUMNS = 96, 16, 18


def curve(table, at):
    """A smooth line through a table's points that never overshoots them."""
    table = np.array(sorted(table), float)
    x, values = table[:, 0], table[:, 1:]
    step = np.diff(x)[:, None]
    slope = np.diff(values, axis=0) / step
    tangent = np.zeros_like(values)
    same = slope[1:] * slope[:-1] > 0
    before, after = step[:-1], step[1:]
    weight = (2 * after + before, after + 2 * before)
    with np.errstate(divide='ignore', invalid='ignore'):
        mean = (weight[0] + weight[1]) / (weight[0] / slope[:-1] + weight[1] / slope[1:])
    tangent[1:-1] = np.where(same, mean, 0)
    tangent[0], tangent[-1] = slope[0], slope[-1]
    at = np.clip(np.asarray(at, float), x[0], x[-1])
    i = np.clip(np.searchsorted(x, at, side='right') - 1, 0, len(step) - 1)
    t = ((at - x[i]) / step[i, 0])[:, None]
    result = ((1 + 2 * t) * (1 - t) ** 2 * values[i] + t * (1 - t) ** 2 * step[i] * tangent[i]
              + t * t * (3 - 2 * t) * values[i + 1] + t * t * (t - 1) * step[i] * tangent[i + 1])
    return result if result.shape[1] > 1 else result[:, 0]


def smoothstep(t):
    t = np.clip(t, 0, 1)
    return t * t * (3 - 2 * t)


def bezier(p0, p1, p2, p3, t):
    t = t[None, :, None]
    p0, p1, p2, p3 = (p[:, None] for p in (p0, p1, p2, p3))
    return (1 - t) ** 3 * p0 + 3 * t * (1 - t) ** 2 * p1 + 3 * t * t * (1 - t) * p2 + t ** 3 * p3


def unit(v):
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-12)


def signed_distance(points, polygon):
    """Distance to a closed outline, negative inside."""
    a, b = polygon, np.roll(polygon, -1, axis=0)
    along = b - a
    rel = points[:, None] - a[None]
    t = np.clip((rel * along).sum(-1) / (along ** 2).sum(-1), 0, 1)
    distance = np.linalg.norm(rel - t[..., None] * along, axis=-1).min(1)
    crosses = (a[:, 1] > points[:, None, 1]) != (b[:, 1] > points[:, None, 1])
    with np.errstate(divide='ignore', invalid='ignore'):
        at = along[:, 0] * (points[:, None, 1] - a[:, 1]) / along[:, 1] + a[:, 0]
    inside = (crosses & (points[:, None, 0] < at)).sum(1) % 2 == 1
    return np.where(inside, -distance, distance)


def rounded(polygon, passes=3):
    """The outline with its corners cut, over and over."""
    for _ in range(passes):
        after = np.roll(polygon, -1, axis=0)
        polygon = np.stack((.75 * polygon + .25 * after, .25 * polygon + .75 * after), axis=1).reshape(-1, 2)
    return polygon


class Skin:
    """Triangles that can be cut along the zero line of any function of position."""

    def __init__(self, vertices, triangles):
        self.vertices, self.triangles = vertices, triangles

    def cut(self, function):
        """The parts where the function is negative and positive, and the edges along the line."""
        value = function(self.vertices)
        value = np.where(np.abs(value) < 1e-6, 1e-6, value)
        vertices, middle = list(self.vertices), {}

        def between(a, b):
            key = (a, b) if a < b else (b, a)
            if key not in middle:
                i, j = key
                t = value[i] / (value[i] - value[j])
                point = vertices[i] * (1 - t) + vertices[j] * t
                point[3:] = unit(point[3:])
                middle[key] = len(vertices)
                vertices.append(point)
            return middle[key]

        parts, edges = ([], []), []
        for triangle in self.triangles:
            inside = value[triangle] < 0
            if inside.all() or not inside.any():
                parts[0 if inside[0] else 1].append(triangle)
                continue
            lone_inside = inside.sum() == 1
            k = int(np.argmax(inside if lone_inside else ~inside))
            a, b, c = (int(triangle[(k + n) % 3]) for n in range(3))
            ab, ac = between(a, b), between(a, c)
            parts[0 if lone_inside else 1].append((a, ab, ac))
            parts[1 if lone_inside else 0].extend([(ab, b, c), (ab, c, ac)])
            edges.append((ab, ac) if lone_inside else (ac, ab))
        table = np.array(vertices)
        return *(Skin(table, np.array(p, int).reshape(-1, 3)) for p in parts), np.array(edges, int).reshape(-1, 2)

    def sunk(self, depth):
        moved = self.vertices.copy()
        moved[:, :3] -= moved[:, 3:] * depth
        return Skin(moved, self.triangles)


def wall(vertices, edges, lower):
    """A strip from the edges of a cut to the same edges moved by `lower`, shaded flat along it."""
    if not len(edges):
        return Skin(np.empty((0, 6)), np.empty((0, 3), int))
    a, b = vertices[edges[:, 0], :3], vertices[edges[:, 1], :3]
    c, d = lower(vertices[edges[:, 0]]), lower(vertices[edges[:, 1]])
    normal = unit(np.cross(b - a, c - a))
    used, inverse = np.unique(edges.ravel(), return_inverse=True)
    smooth = np.zeros((len(used), 3))
    np.add.at(smooth, inverse, np.repeat(normal, 2, axis=0))
    smooth = unit(smooth)[inverse].reshape(-1, 2, 3)
    corners = np.stack((a, b, d, c), axis=1)
    normals = smooth[:, (0, 1, 1, 0)]
    table = np.concatenate((corners, normals), axis=2).reshape(-1, 6)
    start = np.arange(len(edges))[:, None] * 4
    return Skin(table, np.vstack((start + (0, 1, 2), start + (0, 2, 3))))


def grid_triangles(rows, columns):
    i, j = np.meshgrid(np.arange(rows - 1), np.arange(columns - 1), indexing='ij')
    a = (i * columns + j).ravel()
    return np.vstack((np.c_[a, a + 1, a + columns + 1], np.c_[a, a + columns + 1, a + columns]))


def grid_normals(points):
    along, across = np.gradient(points, axis=0), np.gradient(points, axis=1)
    return unit(np.cross(along, across))


def roof_skin(body_at, header):
    """The whole skin of the +x side. `body_at(x, y)` gives the body's height and normal there and
    `header` is the windshield frame's rear edge, from the middle of the car outward."""
    y = np.linspace(9., 66.5, ROWS)
    ridge = curve(RIDGE, y)
    centre = np.c_[np.zeros(ROWS), curve(CENTRE, y)]
    lean = np.radians(curve(RIDGE_LEAN, y))
    over = np.c_[-np.cos(lean), np.sin(lean)]
    foot, rise = np.empty((ROWS, 2)), np.empty((ROWS, 2))
    on_body = y < 43.5
    for i in range(ROWS):
        if on_body[i]:
            x = float(curve(FOOT_X, [y[i]])[0])
            z, normal = body_at(x, y[i])
            foot[i] = x, z - FOOT_SUNK
            rise[i] = unit(np.array([-normal[2], normal[0]]))
        else:
            foot[i] = curve(BELT, y[i:i + 1])[0]
    upright = unit(np.array([-.16, 1.]))
    blend = smoothstep((y - 34) / 9.5)[:, None]
    last = np.flatnonzero(on_body)[-1]
    rise[~on_body] = rise[last]
    rise = unit(rise * (1 - blend) + upright * blend)
    reach = np.linalg.norm(ridge - foot, axis=1)[:, None]
    span = (ridge[:, :1] - centre[:, :1])
    side = bezier(foot, foot + rise * reach * .36, ridge - over * reach * .27, ridge, np.linspace(0, 1, SIDE_COLUMNS))
    level = np.array([1., 0.])
    top = bezier(ridge, ridge + over * span * .16, centre + level * span * .62, centre,
                 np.linspace(0, 1, TOP_COLUMNS) ** 1.25)
    section = np.concatenate((side, top[:, 1:]), axis=1)
    points = np.dstack((section[..., 0], np.repeat(y[:, None], section.shape[1], 1), section[..., 1]))
    # Meet the windshield frame exactly, fading out over the front of the roof.
    front = points[-1]
    toward = np.zeros_like(front)
    for k, p in enumerate(front):
        if p[2] > 16.4:
            a, b = header[:-1], header[1:]
            t = np.clip(((p - a)[:, (0, 2)] * (b - a)[:, (0, 2)]).sum(1) / ((b - a)[:, (0, 2)] ** 2).sum(1), 0, 1)
            near = a + t[:, None] * (b - a)
            nearest = near[np.argmin(np.linalg.norm((near - p)[:, (0, 2)], axis=1))]
            toward[k, (0, 2)] = (nearest - p)[(0, 2),]
    points += smoothstep((y - 52) / 13.5)[:, None, None] * toward
    normals = grid_normals(points)
    normals[:, -1] = unit(normals[:, -1] * (0, 1, 1))
    for i in np.flatnonzero(on_body):
        normals[i, 0] = body_at(points[i, 0, 0], y[i])[1]
    table = np.concatenate((points, normals), axis=2).reshape(-1, 6)
    return Skin(table, grid_triangles(ROWS, section.shape[1]))


def notch(points):
    """Negative inside the notch between the buttresses, seen from above."""
    beside = points[:, 0] - curve(NOTCH_X, points[:, 1])
    ahead = points[:, 1] - NOTCH_FRONT_Y - .9 * (1 - (points[:, 0] / 20) ** 2)
    corner = np.maximum(np.c_[beside, ahead] + NOTCH_CORNER, 0)
    return np.linalg.norm(corner, axis=1) + np.minimum(np.maximum(beside, ahead) + NOTCH_CORNER, 0) - NOTCH_CORNER


def tube_strip(line, across, normals):
    """A sheet swept along a line: rows are the line's points moved by each entry of `across`."""
    points = np.stack([line + step for step in across], axis=1)
    table = np.concatenate((points, np.repeat(normals[:, None], len(across), 1)), axis=2)
    return Skin(table.reshape(-1, 6), grid_triangles(len(line), len(across)))


def rear_window():
    y = np.linspace(REAR_GLASS[0][0], REAR_GLASS[-1][0], 14)
    z = curve(REAR_GLASS, y)
    u = np.linspace(0, 1, 16)
    half = curve(NOTCH_X, y) + .25
    points = np.empty((14, 16, 3))
    points[..., 0] = half[:, None] * u
    points[..., 1] = y[:, None] + REAR_GLASS_BOW * u ** 2
    points[..., 2] = z[:, None] - REAR_GLASS_CROWN * u ** 2
    normals = grid_normals(points)
    normals *= np.sign(normals[..., 2:3])
    skin = Skin(np.concatenate((points, normals), axis=2).reshape(-1, 6), grid_triangles(14, 16))
    # A black band runs round the glass.
    low, high = REAR_BAND_Y

    def border(p):
        edge = np.maximum(p[:, 0] - (curve(NOTCH_X, p[:, 1]) - 1.5), np.maximum(low + 1.2 * (p[:, 0] / 20) ** 2 - p[:, 1],
                                                                             p[:, 1] - high - (p[:, 0] / 20) ** 2))
        return edge
    glass, band, _ = skin.cut(border)
    return glass, band


def door_glass_plane(window):
    """The door glass as a smooth sheet: x as a curve in y and z."""
    outer = window[window[:, 3] > .3]
    terms = lambda y, z: np.c_[np.ones(len(y)), y, z, z * z, y * z, y * y]  # noqa: E731
    fit = np.linalg.lstsq(terms(outer[:, 1], outer[:, 2]), outer[:, 0], rcond=None)[0]

    def lay(table):
        y, z = table[:, 1], table[:, 2]
        slope_y, slope_z = fit[1] + fit[4] * z + 2 * fit[5] * y, fit[2] + 2 * fit[3] * z + fit[4] * y
        normal = unit(np.c_[np.ones(len(y)), -slope_y, -slope_z])
        return np.c_[terms(y, z) @ fit - .02, y, z, normal]
    return lay


def build_roof(body_at, header, deck_edge, window):
    """Material name and Skin of every piece of the roof's +x side."""
    skin = roof_skin(body_at, header)
    header_y = lambda p: p[:, 1] - np.interp(p[:, 0], header[:, 0], header[:, 1]) + .1  # noqa: E731
    skin, _, front_edges = skin.cut(header_y)
    front_edges = front_edges[skin.vertices[front_edges[:, 0], 2] > 18.2]
    front = wall(skin.vertices, front_edges, lambda v: v[:, :3] - v[:, 3:] * .4)
    _, skin, notch_edges = skin.cut(notch)

    def floor(v):
        lowered = v[:, :3].copy()
        # Under the roof's rear edge the lip is short; beside the window it reaches the deck.
        deep = v[:, 1] < NOTCH_FRONT_Y - 1.
        lowered[:, 2] = np.where(deep, np.minimum(6.4, lowered[:, 2] - .3), lowered[:, 2] - 1.4)
        return lowered
    beside = wall(skin.vertices, notch_edges, floor)
    painted_wall, dark_wall, _ = beside.cut(lambda p: p[:, 1] - 26.2 - .16 * (p[:, 2] - 8))

    outline = rounded(np.array(WINDOW))
    glass, paint, window_edges = skin.cut(lambda p: signed_distance(p[:, 1:3], outline))
    rim = wall(glass.vertices, window_edges, lambda v: v[:, :3] - v[:, 3:] * (GLASS_DEPTH + .1))
    glass, _, _ = glass.cut(lambda p: p[:, 1] - SIDE_GLASS_FRONT_Y)
    pillar, glass, _ = glass.cut(lambda p: np.abs(p[:, 1] - np.interp(p[:, 2], (5, 17), PILLAR_Y)) - PILLAR_HALF)
    fixed, door, _ = glass.sunk(GLASS_DEPTH).cut(lambda p: p[:, 1] - PILLAR_Y[0])
    door = Skin(door_glass_plane(window)(door.vertices), door.triangles)
    seam, paint, _ = paint.cut(lambda p: np.maximum(np.abs(p[:, 1] - ROOF_SEAM_Y) - SEAM_HALF, 5 - p[:, 2]))

    inward = np.array([[0, reach, reach * SHELF_RISE] for reach in np.linspace(0, SHELF_REACH, 5)])
    shelf = tube_strip(deck_edge[:, :3] - (0, 0, .06), inward, deck_edge[:, 3:])
    glass_rear, band = rear_window()
    return [(PAINT, paint), (PAINT, painted_wall), (PAINT, shelf),
            (GLASS, fixed), (GLASS, door), (GLASS, glass_rear),
            (BLACK, pillar.sunk(GLASS_DEPTH - .06)), (BLACK, rim), (BLACK, front), (BLACK, dark_wall),
            (BLACK, seam.sunk(SEAM_DEPTH)), (BLACK, band)]
