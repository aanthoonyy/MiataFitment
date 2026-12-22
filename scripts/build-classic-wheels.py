"""Create the Racing Beat RB-02, Mazdaspeed MS-01, Hayashi Street and phone dial wheels.

blender -b --python scripts/build-classic-wheels.py [-- RB02 MS01 Hayashi PhoneDial]

Writes models/wheels/<name>.glb and public/<name>.glb. Proportions are read from photos.
Lengths are inches on a 14 inch wheel: the axle runs along Y with the face towards -Y,
and heights are measured outboard from the wheel's centreline.
"""
import math
import sys
from pathlib import Path

import bpy
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from kit_panels import ROOT, Edge, panel, rounded_loop, smoothstep, triangulate  # noqa: E402

SEGMENTS = 96
BORE_RADIUS = 1.07
STUD_RADIUS = 100 / 25.4 / 2
STUDS = 4

# (radius, distance in from the wheel's outboard end) of the front flange, outermost last.
FLANGE = [(6.72, .56), (6.84, .4), (7.0, .36), (7.14, .33), (7.24, .24), (7.33, .1), (7.44, .01), (7.55, 0), (7.64, .07), (7.68, .19), (7.68, .39)]
# The same at the inboard end, continuing a barrel from its narrowest part.
BARREL_END = [(6.5, 1.6), (6.6, 1.04), (6.72, .59), (6.9, .39), (7.14, .33), (7.33, .1), (7.44, .01), (7.55, 0), (7.64, .07), (7.68, .19), (7.68, .39)]


def turned_to(angle, along, across):
    """Sheet coordinates of a point given in the frame of a spoke at `angle`."""
    return along * math.sin(angle) + across * math.cos(angle), along * math.cos(angle) - across * math.sin(angle)


def circle(radius, count, centre=(0, 0)):
    return np.array([(centre[0] + radius * math.cos(a), centre[1] + radius * math.sin(a)) for a in np.linspace(0, 2 * math.pi, count, endpoint=False)])


def arc(radius, start, end, count):
    return [(radius * math.sin(a), radius * math.cos(a)) for a in np.linspace(start, end, count)]


def disc_surface(profile):
    """A surface whose height depends only on the distance from the axle."""
    radii, heights = zip(*profile)

    def surface(x, z):
        return np.stack([x, -np.interp(np.hypot(x, z), radii, heights), z], axis=1)
    return surface


def rounded_profile(corners, radius=.035):
    """A turned profile with its corners eased, so smooth shading keeps flats flat."""
    corners = [np.array(c, dtype=float) for c in corners]
    points = [corners[0]]
    for before, corner, after in zip(corners, corners[1:], corners[2:]):
        ease = min(radius, np.linalg.norm(before - corner) / 3, np.linalg.norm(after - corner) / 3)
        start = corner + (before - corner) / np.linalg.norm(before - corner) * ease
        end = corner + (after - corner) / np.linalg.norm(after - corner) * ease
        points += [start, (start + 2 * corner + end) / 4, end]
    return [*points, corners[-1]]


def add_grid(name, collection, points, rows, columns, material, smooth=True):
    """Rings of `columns` points each, joined into a tube."""
    faces = [
        (i * columns + j, i * columns + (j + 1) % columns, (i + 1) * columns + (j + 1) % columns, (i + 1) * columns + j)
        for i in range(rows - 1) for j in range(columns)
    ]
    data = bpy.data.meshes.new(name)
    data.from_pydata(points, [], faces)
    data.materials.append(material)
    data.polygons.foreach_set('use_smooth', [smooth] * len(faces))
    data.update()
    obj = bpy.data.objects.new(name, data)
    collection.objects.link(obj)
    return obj


def turned(name, collection, profile, material, segments=SEGMENTS, centre=(0, 0), smooth=True):
    """A profile spun round the axle, or round a parallel axis at `centre`. Six flat segments make a hexagon."""
    angles = np.linspace(0, 2 * math.pi, segments, endpoint=False)
    points = [(centre[0] + r * math.cos(a), -h, centre[1] + r * math.sin(a)) for r, h in profile for a in angles]
    return add_grid(name, collection, points, len(profile), segments, material, smooth)


def wire(name, collection, path, radius, material):
    """A round wire lying level at each point's height; path points are (x, z, height)."""
    path = np.array(path, dtype=float)
    points = []
    for tangent, (x, z, h) in zip(np.gradient(path[:, :2], axis=0), path):
        side = np.array([-tangent[1], tangent[0]]) / np.linalg.norm(tangent)
        for a in np.linspace(0, 2 * math.pi, 6, endpoint=False):
            points.append((x + side[0] * radius * math.cos(a), -(h + radius * math.sin(a)), z + side[1] * radius * math.cos(a)))
    return add_grid(name, collection, points, len(path), 6, material)


def join_as(name, objects):
    bpy.ops.object.select_all(action='DESELECT')
    for obj in objects:
        obj.select_set(True)
    bpy.context.view_layer.objects.active = objects[0]
    bpy.ops.object.join()
    objects[0].name = objects[0].data.name = name


def shell(collection, materials, half_width, lip, barrel):
    """The lip out to the front flange and the barrel back to the rear one."""
    turned('Lip', collection, [*lip, *((r, half_width - d) for r, d in FLANGE)], materials['Lip'])
    turned('Barrel', collection, [*barrel, *((r, d - half_width) for r, d in BARREL_END)], materials['Barrel'])


def hub(collection, material, pad, front, radius):
    """The hub behind the face, ending in the mounting pad the app positions by offset."""
    profile = rounded_profile([(radius, front), (radius, pad), (BORE_RADIUS, pad), (BORE_RADIUS, front)])
    return turned('Hub', collection, profile, material, 48)


def window_outline(first, second, half_width, inner, outer, softness):
    """The opening between spokes at two angles, whose half widths are (radius, width) stations."""
    radii, widths = zip(*half_width)
    sides = np.linspace(inner, outer, 18)
    margin = np.interp(sides, radii, widths)
    one = [turned_to(first, a, w) for a, w in zip(sides, margin)]
    other = [turned_to(second, a, -w) for a, w in zip(sides, margin)]
    reach = math.asin(np.interp(outer, radii, widths) / outer)
    inset = math.asin(np.interp(inner, radii, widths) / inner)
    rim = arc(outer, first + reach, second - reach, 14)[1:-1]
    root = arc(inner, second - inset, first + inset, 8)[1:-1]
    return rounded_loop([*one, *rim, *other[::-1], *root], softness, .17)


# --- Racing Beat RB-02: six spokes, three piece, dummy centre-lock nut --------------

RB02_HALF_WIDTH = 4.0
# Pads sit deep enough that a wide, low-offset fitment keeps a moderate dish.
RB02_PAD = .6
RB02_RING = 2.2
RB02_BOLTS, RB02_BOLT_RADIUS = 32, 5.86
RB02_SPOKE = [(2.6, 1.2), (3.2, 1.0), (3.9, .82), (4.8, .7), (5.4, .7)]


def rb02_bolt(index, collection, material):
    angle = 2 * math.pi * (index + .5) / RB02_BOLTS
    centre = (RB02_BOLT_RADIUS * math.cos(angle), RB02_BOLT_RADIUS * math.sin(angle))
    washer = [(.17, RB02_RING - .02), (.17, RB02_RING + .03), (.12, RB02_RING + .04)]
    head = [(.125, RB02_RING + .03), (.125, RB02_RING + .15), (.1, RB02_RING + .18), (.06, RB02_RING + .18), (.05, RB02_RING + .11), (.005, RB02_RING + .11)]
    return [
        turned(f'Washer{index}', collection, washer, material, 10, centre),
        turned(f'Bolt{index}', collection, head, material, 6, centre, smooth=False),
    ]


def rb02_nut(collection, material, base):
    flange = rounded_profile([(1.72, base - .05), (1.72, base + .05), (1.45, base + .2), (1.2, base + .22)])
    hexagon = [(1.55, base + .12), (1.55, base + .42), (1.3, base + .52), (1.0, base + .52)]
    ring = rounded_profile([(1.12, base + .45), (1.12, base + .72), (.98, base + .72), (.95, base + .64), (.4, base + .64), (.005, base + .64)])
    # Low enough to pass under the disc, so only its ends and loop show.
    clip_height = base + .57
    loop = [(1.6 + .2 * math.cos(a), .2 * math.sin(a), clip_height) for a in np.linspace(math.pi * 1.1, math.pi * 2.9, 14)]
    turn = math.radians(50)
    clip = [(x * math.cos(turn) - z * math.sin(turn), x * math.sin(turn) + z * math.cos(turn), h)
            for x, z, h in [(-1.55, -.1, clip_height), (-1.1, -.05, clip_height), *loop, (1.1, .12, clip_height), (-1.1, .12, clip_height), (-1.5, .3, clip_height)]]
    return [
        turned('NutFlange', collection, flange, material, 64),
        turned('Nut', collection, hexagon, material, 6, smooth=False),
        turned('NutRing', collection, ring, material, 48),
        wire('Clip', collection, clip, .03, material),
    ]


def build_rb02(collection, materials):
    cover = RB02_RING + .3
    face_surface = disc_surface([(0, cover), (2.6, cover), (4.2, RB02_RING + .2), (5.42, RB02_RING + .04), (9, RB02_RING)])
    spokes = np.arange(7) * math.pi / 3
    windows = [window_outline(a, b, RB02_SPOKE, 2.95, 5.24, .17) for a, b in zip(spokes, spokes[1:])]
    face = [
        panel('Disc', collection, face_surface, circle(5.36, 120), [*windows, circle(2.5, 72)], materials['Face'],
              .2, .95, (.26, .26), Edge(radius=.06, level=(0, 1, 0), clearance=.1)),
        # The disc's rim, clamped behind the lip's bolted ring.
        turned('DiscRim', collection, [(5.34, RB02_RING + .02), (5.4, RB02_RING - .06), (6.12, RB02_RING - .06), (6.12, RB02_RING - .5), (5.2, RB02_RING - .95)], materials['Face']),
        turned('Cover', collection, rounded_profile([(2.52, cover - .3), (2.45, cover - .3), (2.45, cover + .01), (1.6, cover + .03), (1.0, cover + .03)]), materials['Face'], 72),
        hub(collection, materials['Face'], RB02_PAD, cover - .2, 2.75),
    ]
    join_as('Face', face)
    hardware = rb02_nut(collection, materials['Hardware'], cover + .03)
    for index in range(RB02_BOLTS):
        hardware += rb02_bolt(index, collection, materials['Hardware'])
    join_as('Hardware', hardware)
    ring = RB02_RING
    lip = rounded_profile([(5.43, ring - .05), (5.43, ring), (6.28, ring), (6.44, ring + .14), (6.52, ring + .6), (6.6, ring + 1.0), (6.66, ring + 1.15)], .05)
    shell(collection, materials, RB02_HALF_WIDTH, lip, [(6.3, ring - .05), (6.4, ring - .4), (6.44, 1.0), (6.46, -.6)])


# --- Mazdaspeed MS-01: five flat spokes that turn down into the rim -----------------

MS01_HALF_WIDTH = 3.5
MS01_PAD = .5
MS01_FRONT = 2.5
MS01_LEDGE = 1.62
MS01_SPOKES = 5
# A spoke's back edge climbs to the top of the ledge, so it runs onto it without a step.
MS01_SPOKE_BACK = [(4.4, 1.45), (5.2, 1.49), (5.8, 1.57), (6.1, MS01_LEDGE - .015), (6.42, MS01_LEDGE - .02), (6.6, MS01_LEDGE - .2)]
MS01_SPOKE = [(2.65, 1.45), (2.85, 1.24), (3.3, 1.17), (4.2, 1.12), (5.2, 1.06), (6.6, 1.0)]


def star_outline(spokes, half_width, root, tip, softness):
    """A hub with spokes standing out of it, as one loop."""
    radii, widths = zip(*half_width)
    stations = np.linspace(root, tip, 24)
    margin = np.interp(stations, radii, widths)
    corners = []
    for angle in spokes:
        corners += [turned_to(angle, a, -w) for a, w in zip(stations, margin)]
        corners += [turned_to(angle, a, w) for a, w in zip(stations[::-1], margin[::-1])]
    return rounded_loop(corners, softness, .17)


def trimmed_to(loop, radius, spacing=.17):
    """The loop cut off at `radius`, each cut closed with an arc, so spokes end square against the rim."""
    distance = np.hypot(*loop.T)
    start = int(np.argmin(distance))
    loop, distance = np.roll(loop, -start, axis=0), np.roll(distance, -start)
    points, leaving = [], None
    for i, j in enumerate(np.roll(np.arange(len(loop)), -1)):
        if distance[i] <= radius:
            points.append(loop[i])
        if (distance[i] <= radius) == (distance[j] <= radius):
            continue
        crossing = loop[i] + (loop[j] - loop[i]) * (radius - distance[i]) / (distance[j] - distance[i])
        angle = math.atan2(crossing[1], crossing[0])
        if leaving is None:
            leaving = angle
            continue
        sweep = (angle - leaving) % (2 * math.pi)
        angles = leaving + np.linspace(0, sweep, int(round(sweep * radius / spacing)) + 1)
        points += [radius * np.array([math.cos(a), math.sin(a)]) for a in angles]
        leaving = None
    # A point left almost on top of a cut would turn the edge's direction there.
    points = np.array(points)
    gaps = np.linalg.norm(points - np.roll(points, -1, axis=0), axis=1)
    on_cut = np.isclose(np.hypot(*points.T), radius)
    crowded = (gaps < .05) | (np.roll(gaps, 1) < .05)
    return points[on_cut | ~crowded]


def shape_back(obj, count, profile):
    """Move the panel's last `count` vertices, its back edge, to heights given by distance from the axle."""
    radii, heights = zip(*profile)
    for vertex in list(obj.data.vertices)[-count:]:
        vertex.co.y = -np.interp(math.hypot(vertex.co.x, vertex.co.z), radii, heights)
    obj.data.update()
    return obj


def ms01_crest(steps=48):
    """(radius, height) of the spokes: nearly flat, then rounding steeply down to the rim."""
    fall = np.linspace(0, 1, steps)
    end = [(5.55 + .95 * t, 2.36 - .78 * t ** 2.4) for t in fall]
    return [(0, MS01_FRONT), (2.4, MS01_FRONT), *end, (9, end[-1][1])]


def build_ms01(collection, materials):
    spokes = np.arange(MS01_SPOKES) * 2 * math.pi / MS01_SPOKES
    # Run past the rim, then cut inside its wall, so no rounded corner shows at the tips.
    outline = trimmed_to(star_outline(spokes, MS01_SPOKE, 2.65, 7.4, .16), 6.5)
    face = [
        shape_back(panel('Star', collection, disc_surface(ms01_crest()), outline, [], materials['Face'],
                         .85, 0, (.12, .12), Edge(radius=.11, level=(0, 1, 0), clearance=.07)), len(outline), MS01_SPOKE_BACK),
        turned('Ledge', collection, rounded_profile([(6.56, MS01_LEDGE), (6.2, MS01_LEDGE), (6.12, MS01_LEDGE - .1), (6.12, MS01_LEDGE - 1.0), (6.42, MS01_LEDGE - 1.3)]), materials['Face']),
        turned('Collar', collection, rounded_profile([(2.34, MS01_FRONT - .1), (2.3, MS01_FRONT + .06), (1.9, MS01_FRONT + .06), (1.86, MS01_FRONT - .02), (1.2, MS01_FRONT - .02)]), materials['Face'], 72),
        hub(collection, materials['Face'], MS01_PAD, MS01_FRONT - .3, 2.45),
        turned('Nut', collection, [(1.8, MS01_FRONT - .1), (1.8, MS01_FRONT + .3), (1.6, MS01_FRONT + .42), (1.2, MS01_FRONT + .42)], materials['Face'], 6, smooth=False),
        turned('Cap', collection, rounded_profile([(1.42, MS01_FRONT + .36), (1.42, MS01_FRONT + .54), (1.28, MS01_FRONT + .54), (1.24, MS01_FRONT + .46), (.6, MS01_FRONT + .5), (.005, MS01_FRONT + .51)]), materials['Face'], 48),
    ]
    for index, angle in enumerate(np.arange(5) * 2 * math.pi / 5 + math.pi / 5):
        pin = [(.07, MS01_FRONT), (.07, MS01_FRONT + .09), (.045, MS01_FRONT + .11), (.005, MS01_FRONT + .11)]
        face.append(turned(f'Pin{index}', collection, pin, materials['Face'], 8, turned_to(angle, 2.1, 0)))
    join_as('Face', face)
    lip = rounded_profile([(6.42, MS01_LEDGE - .02), (6.48, MS01_LEDGE + .06), (6.54, 2.2), (6.62, 2.72)], .05)
    shell(collection, materials, MS01_HALF_WIDTH, lip, [(6.42, MS01_LEDGE), (6.44, 1.0), (6.46, -.4)])


# --- Hayashi Street: eight thin spokes round a dished hub plate ---------------------

HAYASHI_HALF_WIDTH = 4.0
HAYASHI_PAD = -.2
HAYASHI_FRONT = 1.6
HAYASHI_LUG_PLANE = 1.28
HAYASHI_SEAT = .8
HAYASHI_SPOKES = 8
HAYASHI_SPOKE = [(2.8, .34), (3.6, .29), (4.6, .31), (5.5, .38)]


def hayashi_lug(index, collection, material):
    centre = turned_to(index * 2 * math.pi / STUDS, STUD_RADIUS, 0)
    hole = [(.42, HAYASHI_LUG_PLANE - .03), (.42, HAYASHI_SEAT + .14), (.3, HAYASHI_SEAT), (.1, HAYASHI_SEAT)]
    seat = [(.3, HAYASHI_SEAT), (.37, HAYASHI_SEAT + .1), (.25, HAYASHI_SEAT + .12)]
    nut = [(.34, HAYASHI_SEAT + .08), (.34, HAYASHI_SEAT + .6), (.24, HAYASHI_SEAT + .7), (.005, HAYASHI_SEAT + .7)]
    return [
        turned(f'LugHole{index}', collection, rounded_profile(hole, .02), material, 24, centre),
        turned(f'LugSeat{index}', collection, seat, material, 16, centre),
        turned(f'LugNut{index}', collection, nut, material, 6, centre, smooth=False),
    ]


def build_hayashi(collection, materials):
    # Lug holes sit midway between spokes.
    spokes = (np.arange(HAYASHI_SPOKES + 1) + .5) * 2 * math.pi / HAYASHI_SPOKES
    windows = [window_outline(a, b, HAYASHI_SPOKE, 3.02, 5.42, .09) for a, b in zip(spokes, spokes[1:])]
    plane = HAYASHI_LUG_PLANE
    lug_holes = [circle(.44, 24, turned_to(i * 2 * math.pi / STUDS, STUD_RADIUS, 0)) for i in range(STUDS)]
    front = HAYASHI_FRONT
    face = [
        panel('Spokes', collection, disc_surface([(0, front), (9, front)]), circle(5.84, 128), [*windows, circle(2.72, 72)], materials['Face'],
              .3, 1.0, (.3, .3), Edge(radius=.035, level=(0, 1, 0), clearance=.1)),
        turned('HubSlope', collection, rounded_profile([(2.7, front - .03), (2.66, front - .05), (2.54, plane + .02), (2.48, plane)]), materials['Face'], 72),
        panel('LugPlate', collection, disc_surface([(0, plane), (9, plane)]), circle(2.5, 72), lug_holes, materials['Face'],
              .05, .05, (.3, .3), Edge(radius=.03, level=(0, 1, 0), clearance=.08)),
        hub(collection, materials['Face'], HAYASHI_PAD, plane - .1, 2.6),
        turned('Cap', collection, rounded_profile([(1.36, plane - .05), (1.36, plane + .3), (1.2, plane + .34), (1.16, plane + .28), (.6, plane + .29), (.005, plane + .29)]), materials['Face'], 48),
    ]
    for index in range(STUDS):
        face += hayashi_lug(index, collection, materials['Face'])
    join_as('Face', face)
    lip = rounded_profile([(5.83, front - .05), (5.86, front), (5.98, front), (6.08, front + .1), (6.5, front + 1.3), (6.62, front + 1.72)], .05)
    shell(collection, materials, HAYASHI_HALF_WIDTH, lip, [(5.9, front - .05), (6.1, front - .5), (6.3, .2), (6.44, -.8)])


# --- Phone dial: five collared round holes, three piece -----------------------------

DIAL_HALF_WIDTH = 4.0
DIAL_PAD = .6
DIAL_RING = 2.2
DIAL_BOLTS, DIAL_BOLT_RADIUS = 40, 5.9
DIAL_HOLES, DIAL_HOLE_RADIUS = 5, 3.67
# How far each hole's collar reaches: its crest, then where it runs out into the face.
DIAL_CREST, DIAL_TOE = 1.48, 1.72
DIAL_EDGE = 5.5
DIAL_CROWN = .42
DIAL_LUG_HOLE = .5
DIAL_LUG_SEAT = 1.62
DIAL_CAP = 1.12
# (distance in from the crest, depth below it) down a hole's bore.
DIAL_BORE = [(.05, .008), (.1, .035), (.145, .085), (.18, .15), (.215, .26), (.25, .42), (.28, .65), (.29, .95)]


def dial_height(radius):
    """The face falls gently from its middle to the bolted ring."""
    return DIAL_RING + DIAL_CROWN * (1 - smoothstep((np.asarray(radius) - 2) / (DIAL_EDGE - 2)))


def dial_crest(radius):
    """The collars stay nearly level, so they stand proudest where the face falls away."""
    return DIAL_RING + .53 - .055 * (np.asarray(radius) - (DIAL_HOLE_RADIUS - DIAL_CREST))


def dial_collar(centre, count):
    """Rings of (x, z, height) from the collar's toe over its crest and down the bore."""
    # Starts on the plain face, so the sheet's uneven triangles stay clear of the curve.
    across = [DIAL_TOE + .07, *np.linspace(DIAL_TOE, DIAL_CREST, 8)]
    rings = []
    for reach in across:
        ring = circle(reach, count, centre)
        distance = np.hypot(*ring.T)
        rise = 1 - smoothstep((reach - DIAL_CREST) / (DIAL_TOE - DIAL_CREST))
        rings.append(np.column_stack([ring, dial_height(distance) * (1 - rise) + dial_crest(distance) * rise]))
    crest = dial_crest(np.hypot(*circle(DIAL_CREST, count, centre).T))
    rings += [np.column_stack([circle(DIAL_CREST - inwards, count, centre), crest - depth]) for inwards, depth in DIAL_BORE]
    return rings


def eased_rings(radius, count, centre, inwards, depth):
    """Rings of (x, z, height) turning a round edge down through a quarter circle, then straight in."""
    rings = []
    for angle in np.linspace(0, math.pi / 2, 5):
        ring = circle(radius + inwards * .045 * math.sin(angle), count, centre)
        rings.append(np.column_stack([ring, dial_height(np.hypot(*circle(radius, count, centre).T)) - .045 * (1 - math.cos(angle))]))
    bottom = rings[-1].copy()
    bottom[:, 2] = DIAL_RING + DIAL_CROWN - depth
    return [*rings, bottom]


def dial_face(collection, material):
    """The face as one skin: a sheet whose loops carry straight on into the collars and edges."""
    holes = [turned_to(i * 2 * math.pi / DIAL_HOLES, DIAL_HOLE_RADIUS, 0) for i in range(DIAL_HOLES)]
    lugs = [turned_to((i + .5) * 2 * math.pi / DIAL_HOLES, STUD_RADIUS, 0) for i in range(DIAL_HOLES)]
    edges = [
        eased_rings(DIAL_EDGE, 120, (0, 0), 1, DIAL_CROWN + .12),
        *(dial_collar(centre, 48) for centre in holes),
        *(eased_rings(DIAL_LUG_HOLE, 24, centre, -1, .1) for centre in lugs),
        eased_rings(DIAL_CAP + .03, 48, (0, 0), -1, .1),
    ]
    outline, *openings = [rings[0][:, :2] for rings in edges]
    sheet, triangles = triangulate(outline, openings, (.21, .21), .15)
    points = [np.column_stack([sheet, dial_height(np.hypot(*sheet.T))])]
    faces, total, start = triangles.tolist(), len(sheet), 0
    for index, rings in enumerate(edges):
        count = len(rings[0])
        previous = start + np.arange(count)
        for ring in rings[1:]:
            points.append(ring)
            following = total + np.arange(count)
            total += count
            for i, j in enumerate(np.roll(np.arange(count), -1)):
                quad = (previous[i], previous[j], following[j], following[i])
                faces.append(quad if index else quad[::-1])
            previous = following
        start += count
    x, z, height = np.vstack(points).T
    data = bpy.data.meshes.new('Dial')
    data.from_pydata(np.column_stack([x, -height, z]).tolist(), [], [list(map(int, face)) for face in faces])
    data.materials.append(material)
    data.polygons.foreach_set('use_smooth', [True] * len(data.polygons))
    data.update()
    obj = bpy.data.objects.new('Dial', data)
    collection.objects.link(obj)
    return obj


def dial_lug(index, collection, material):
    centre = turned_to((index + .5) * 2 * math.pi / DIAL_HOLES, STUD_RADIUS, 0)
    seat = DIAL_LUG_SEAT
    hole = [(DIAL_LUG_HOLE - .045, DIAL_RING + .33), (DIAL_LUG_HOLE - .06, seat + .12), (.36, seat), (.1, seat)]
    nut = [(.33, seat), (.33, seat + .5), (.24, seat + .6), (.005, seat + .6)]
    return [
        turned(f'LugHole{index}', collection, rounded_profile(hole, .02), material, 24, centre),
        turned(f'LugNut{index}', collection, nut, material, 6, centre, smooth=False),
    ]


def dial_bolt(index, collection, material):
    angle = 2 * math.pi * (index + .5) / DIAL_BOLTS
    centre = (DIAL_BOLT_RADIUS * math.cos(angle), DIAL_BOLT_RADIUS * math.sin(angle))
    ring = DIAL_RING
    washer = [(.17, ring - .02), (.17, ring + .03), (.12, ring + .04)]
    head = [(.13, ring + .03), (.13, ring + .14), (.105, ring + .17), (.005, ring + .17)]
    return [
        turned(f'Washer{index}', collection, washer, material, 10, centre),
        turned(f'Bolt{index}', collection, head, material, 6, centre, smooth=False),
    ]


def build_phone_dial(collection, materials):
    top = DIAL_RING + DIAL_CROWN
    face = [
        dial_face(collection, materials['Face']),
        # The disc's rim, clamped behind the lip's bolted ring.
        turned('DiscRim', collection, [(5.5, DIAL_RING - .06), (6.12, DIAL_RING - .06), (6.12, DIAL_RING - .5), (5.2, DIAL_RING - .95)], materials['Face']),
        turned('Cap', collection, rounded_profile([(DIAL_CAP, top - .12), (DIAL_CAP, top + .03), (.6, top + .06), (.005, top + .07)], .03), materials['Face'], 48),
        # Starts below the widest part of the bores, so it never shows inside one.
        hub(collection, materials['Face'], DIAL_PAD, top - .6, 2.44),
    ]
    for index in range(DIAL_HOLES):
        face += dial_lug(index, collection, materials['Face'])
    join_as('Face', face)
    hardware = []
    for index in range(DIAL_BOLTS):
        hardware += dial_bolt(index, collection, materials['Hardware'])
    join_as('Hardware', hardware)
    ring = DIAL_RING
    lip = rounded_profile([(5.57, ring - .05), (5.57, ring), (6.2, ring), (6.32, ring + .1), (6.42, ring + .55), (6.56, ring + .75), (6.64, ring + 1.15)], .05)
    shell(collection, materials, DIAL_HALF_WIDTH, lip, [(6.2, ring - .05), (6.36, ring - .4), (6.44, 1.0), (6.46, -.6)])


WHEELS = {'RB02': build_rb02, 'MS01': build_ms01, 'Hayashi': build_hayashi, 'PhoneDial': build_phone_dial}


def main():
    named = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else list(WHEELS)
    for name in named:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        materials = {part: bpy.data.materials.new(f'Wheel_{part}') for part in ('Face', 'Lip', 'Barrel', 'Hardware')}
        WHEELS[name](bpy.context.scene.collection, materials)
        bpy.ops.object.select_all(action='SELECT')
        for folder in ('models/wheels', 'public'):
            bpy.ops.export_scene.gltf(filepath=str(ROOT / folder / f'{name}.glb'), export_format='GLB', use_selection=True, export_apply=True, export_yup=True)


main()
