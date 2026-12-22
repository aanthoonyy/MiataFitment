"""Shared tools for authoring NB parts that go over the stock bumpers and below its doors.

Front and rear pieces are lifted onto offsets from the stock bumper's plan curve; skirts are
sheets in (y, z) standing off the body side, ending at the arches and the door's shut lines.
"""
import bmesh
import numpy as np
from mathutils import Vector

from kit_panels import Edge, add_mesh, body_skin, gaussian_smooth, panel, reference, rounded_loop, station_at
from nb_panels import side_arches

SKIN_MISS, SKIN_STEP = -9.0, .25
# How far a piece stands off the stock skin at its upper edge: the thickness of the moulding.
SEAT = .14
# The stock bumpers bulge a little below that edge, so the pieces clear these heights under it too.
SKIN_DROPS = (0, .7, 1.4, 2.1, 2.8)
# (y, z) limits of the wall behind the stock mouth.
MOUTH_BACK_Y, MOUTH_Z = (138, 145.9), (-21.5, -12)

SKIRT_SPACING = (.34, .15)
SKIRT_EDGE = Edge(radius=.09, level=(1, 0, 0), clearance=.12)
SKIRT_RETURN = 3.2
ARCH_LAP = .06
# (y, z) of the door's shut lines on the panel side, down from the skirt's upper edges.
FRONT_DOOR_LINE = [(94.0, -12.6), (93.85, -13.5), (93.65, -14.5), (93.35, -15.5), (92.95, -16.3), (92.3, -16.95), (91.0, -17.24)]
REAR_DOOR_LINE = [(64.0, -17.24), (60, -17.22), (57.5, -17.0), (55.4, -16.55), (53.3, -15.85), (51.9, -15.1), (50.5, -14.2), (49.35, -13.2), (49.05, -12.8)]
FRONT_TOP_Z, REAR_TOP_Z = -12.6, -12.8
# The body side is taken down to here; a skirt then falls plumb instead of tucking under.
PLUMB_Z = -16.4
FLOOR_X, FLOOR_Z, FLOOR_SETBACK = 24.0, -22.8, 5
END_SETBACK, END_TOP_Z = .3, -17.5


def relaxed(points, step, softness):
    """A curve through (position, value...) rows with its corners relaxed by `softness`."""
    points = np.array(sorted(points), dtype=float)
    positions = np.arange(points[0, 0], points[-1, 0] + step / 2, step)
    values = np.stack([np.interp(positions, points[:, 0], column) for column in points[:, 1:].T], axis=1)
    values = gaussian_smooth(values, softness / step, False)
    return lambda at: np.stack([np.interp(at, positions, column) for column in values.T], axis=-1)


def skin_offsets(slot, plan, height_at, end_y, drops=(0,)):
    """How far the stock face lies outside the plan curve, by station, at height_at(x) and `drops` below it."""
    stock = reference(['Stock • ' + slot])
    stations = np.arange(0, station_at(plan, 1, end_y), SKIN_STEP)
    points, normals = plan(stations)
    offsets = np.full(len(stations), np.nan)
    for i, (point, normal) in enumerate(zip(points, normals)):
        outward = Vector((normal[0], normal[1], 0))
        for drop in drops:
            origin = Vector((point[0], point[1], height_at(point[0]) - drop)) + outward * 5
            hit, *_ = stock.ray_cast(origin, -outward, 5 - SKIN_MISS)
            if hit is not None:
                offsets[i] = np.nanmax([offsets[i], 5 - (hit - origin).length])
    return stations, points, offsets


def seat_curve(stations, offsets, softness):
    """A symmetric, smoothed offset(s) lying just outside the stock skin, bridging any gaps."""
    solid = ~np.isnan(offsets)
    offsets = np.interp(stations, stations[solid], offsets[solid])
    widest = np.max([np.pad(offsets, 2, 'edge')[k:len(offsets) + k] for k in range(5)], axis=0)
    mirrored = np.concatenate([widest[:0:-1], widest])
    smooth = gaussian_smooth(mirrored, softness / SKIN_STEP, False)[len(offsets) - 1:]
    return lambda s: np.interp(np.abs(s), stations, smooth) + SEAT


def lift(plan, s, offset, z, side):
    point, normal = plan(s)
    flat = point + normal * offset[:, None]
    return np.stack([side * flat[:, 0], flat[:, 1], z], axis=1)


def drop_faces(collection, hidden):
    """Remove the copied stock faces that lie wholly where hidden(corner) says."""
    for obj in collection.objects:
        bm = bmesh.new()
        bm.from_mesh(obj.data)
        faces = [face for face in bm.faces if all(hidden(vertex.co) for vertex in face.verts)]
        bmesh.ops.delete(bm, geom=faces, context='FACES')
        bm.to_mesh(obj.data)
        bm.free()


def darken_mouth(collection, material):
    """Blacken the wall at the back of the stock mouth, so the opening reads as one."""
    for obj in collection.objects:
        obj.data.materials.append(material)
        for face in obj.data.polygons:
            corners = [obj.data.vertices[i].co for i in face.vertices]
            if all(abs(c.x) < 17 and MOUTH_BACK_Y[0] < c.y < MOUTH_BACK_Y[1] and MOUTH_Z[0] < c.z < MOUTH_Z[1] for c in corners):
                face.material_index = len(obj.data.materials) - 1


def body_side(arches):
    """The body side as a smooth x(y, z) between the arches, without the door's shut lines."""
    body = body_skin()
    ys, zs = np.arange(36, 110.01, .5), np.arange(PLUMB_Z, -11.9, .4)
    depths = np.full((len(ys), len(zs)), np.nan)
    for j, z in enumerate(zs):
        rear, front = (np.interp(z, arches[0], edge) for edge in arches[1:])
        for i, y in enumerate(ys):
            if rear + .3 < y < front - .3:
                depths[i, j] = body.ray_cast(Vector((50, y, z)), Vector((-1, 0, 0)), 50)[0].x
        solid = ~np.isnan(depths[:, j])
        depths[:, j] = np.interp(ys, ys[solid], depths[solid, j])
    # Shut lines are under an inch wide, so the widest neighbour bridges them.
    padded = np.pad(depths, ((2, 2), (1, 1)), 'edge')
    widest = np.max([padded[a:len(ys) + a, b:len(zs) + b] for a in range(5) for b in range(3)], axis=0)
    smooth = gaussian_smooth(gaussian_smooth(widest, 3, False).T, 2.4, False).T

    def side(y, z):
        row = np.clip((y - ys[0]) / .5, 0, len(ys) - 1.001)
        column = np.clip((z - zs[0]) / .4, 0, len(zs) - 1.001)
        i, j = row.astype(int), column.astype(int)
        a, b = row - i, column - j
        return ((1 - a) * (1 - b) * smooth[i, j] + a * (1 - b) * smooth[i + 1, j]
                + (1 - a) * b * smooth[i, j + 1] + a * b * smooth[i + 1, j + 1])
    return side


def skirt_outline(arches, bottom_z):
    """A skirt's edge in (y, z), inset by the edge roll that panel() adds back."""
    zs, rear, front = arches
    inset = SKIRT_EDGE.radius
    low = [float(bottom_z(edge[0])) + inset for edge in (rear, front)]
    rear_end = lambda z: float(np.interp(z, zs, rear)) - ARCH_LAP + inset
    front_end = lambda z: float(np.interp(z, zs, front)) + ARCH_LAP - inset
    forward = [(front_end(z), z) for z in np.linspace(low[1], FRONT_TOP_Z - inset, 25)]
    backward = [(rear_end(z), z) for z in np.linspace(REAR_TOP_Z - inset, low[0], 25)]
    # Kept clear of the door by the edge roll that panel() adds back.
    front_line = [(y + inset * .9, z - inset * .5) for y, z in FRONT_DOOR_LINE]
    rear_line = [(y - inset * .9, z - inset * .5) for y, z in REAR_DOOR_LINE]
    ys = np.linspace(backward[-1][0], forward[0][0], 90)[1:-1]
    lower = [(y, float(bottom_z(y)) + inset) for y in ys]
    return rounded_loop([*lower, *forward, *front_line, *rear_line, *backward], .08)


def skirt_underside(collection, side, shape, bottom_z, arches, material):
    """A dark closing strip from the skirt's lower return in to the floor."""
    start, stop = float(arches[1][0]) + 3, float(arches[2][0]) - 3
    ys, floor_ys = np.linspace(start, stop, 60), np.linspace(start + FLOOR_SETBACK, stop - FLOOR_SETBACK, 60)
    low = bottom_z(ys)
    inner_x = shape(ys, low) - SKIRT_RETURN + .4
    positions = np.vstack([np.column_stack([side * inner_x, ys, low + .05]),
                           np.column_stack([np.full_like(ys, side * FLOOR_X), floor_ys, np.full_like(ys, FLOOR_Z)])])
    faces = [(i, i + 1, 61 + i, 60 + i) for i in range(59)]
    if side > 0:
        faces = [face[::-1] for face in faces]
    normals = np.tile([side * .3, 0, -np.sqrt(1 - .09)], (len(positions), 1))
    add_mesh(f"{collection.name}_Under{'R' if side > 0 else 'L'}", collection, positions, normals, faces, material)


def close_skirt_ends(collection, side, shape, bottom_z, arches, material):
    """Painted plates across the sill's cut ends, facing the wheels, where the stock skirt had its own."""
    tag = 'R' if side > 0 else 'L'
    for name, edge, towards_wheel in (('Rear', arches[1], -1), ('Front', arches[2], 1)):
        y = float(edge[0]) - towards_wheel * END_SETBACK
        heights = np.linspace(float(bottom_z(np.array([y]))[0]) + .08, END_TOP_Z, 14)
        outer = np.column_stack([shape(np.full_like(heights, y), heights) - .5, heights])
        inner = np.column_stack([np.full_like(heights, FLOOR_X), np.linspace(FLOOR_Z, END_TOP_Z, 14)])
        positions = np.array([(side * x, y, z) for x, z in np.vstack([outer, inner])])
        faces = [(i, i + 1, 15 + i, 14 + i) for i in range(13)]
        if side * towards_wheel > 0:
            faces = [face[::-1] for face in faces]
        normals = np.tile([0.0, towards_wheel, 0], (len(positions), 1))
        add_mesh(f'{collection.name}_End{name}{tag}', collection, positions, normals, faces, material)


def add_skirts(collection, materials, shape_on, bottom_z):
    """Both skirts, from shape_on(side) giving their distance from the centreline as shape(y, z)."""
    arches = np.array(side_arches(np.arange(-19, -10.9, .5))).T
    arches[1:] = [gaussian_smooth(edge, 1.5, False) for edge in arches[1:]]
    shape = shape_on(body_side(arches))
    outline = skirt_outline(arches, bottom_z)
    right = lambda y, z: np.stack([shape(y, z), y, z], axis=1)
    left = lambda y, z: np.stack([-shape(-y, z), -y, z], axis=1)
    for side, surface, loop in (('R', right, outline), ('L', left, (outline * (-1, 1))[::-1])):
        panel(f'{collection.name}_Skirt{side}', collection, surface, loop, [], materials['paint'], SKIRT_RETURN,
              spacing=SKIRT_SPACING, edge=SKIRT_EDGE)
    for side in (1, -1):
        skirt_underside(collection, side, shape, bottom_z, arches, materials['backing'])
        close_skirt_ends(collection, side, shape, bottom_z, arches, materials['paint'])
