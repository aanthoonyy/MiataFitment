"""Clean the Face and Hardware meshes of the wheel designs.

blender -b --python-exit-code 1 --python scripts/clean-wheel-faces.py -- SOURCE_DIR RIM_DIR OUTPUT_DIR 03S [more designs...]

Reads SOURCE_DIR/<design>.glb and writes OUTPUT_DIR/<design>.glb holding only
Face and Hardware, in the source's world coordinates. Lip and Barrel come from
RIM_DIR, for context (what hides what, what the bolts sit on), and are never
written.

The app stretches each wheel and then recomputes normals from shared vertices,
so stored normals are worth nothing: shading is controlled purely by which
vertices are shared. Every step here is about sharing the right ones.

Lengths ending in Radii are fractions of the wheel's radius, because the
models' own unit means nothing in particular.
"""
import math
import sys
from collections import defaultdict
from copy import copy
from pathlib import Path

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree

CLEANED_PARTS = ('Face', 'Hardware')

# Exact duplicates left by the exporter, well under the shortest real edge.
WELD_DISTANCE_RADII = 1e-4

# Triangles smaller than this have no usable normal once stored as floats.
SLIVER_AREA_RADII2 = 1e-8

# Most designs are one spoke copied round the axle, and the copies often stop
# just short of each other. Only open edges are sewn at this looser distance:
# the finest real detail is about 0.002 radii across.
SEAM_DISTANCE_RADII = 0.0025
SEAM_OPPOSITION = -0.8

# --- centre caps ----------------------------------------------------------

# The copies' tips also miss each other at the axle, leaving a pinhole in the
# cap and steps in the ring round it, so the cap is turned afresh.
CAP_SIDES = 48
CAP_REACH_RADII = 0.2
# Rings beyond this belong to the dish the nuts sit in.
BEZEL_REACH_RADII = 0.17
STEP_SLOPE = 0.7
CAP_LIFT_RADII = 0.0002
# Steep enough to be split off as a crease, or it would tint the cap's edge.
CAP_TUCK_RADII = (0.0005, 0.004)

CAP_CLEARANCE_RADII = 0.004

# Caps with no ring round them only get the pinhole covered.
PINHOLE_REACH_RADII = 0.06
PINHOLE_OVERLAP_RADII = 0.004

PROFILE_STEP_RADII = 0.001
PROFILE_PROBE_COUNT = 60
PROFILE_TOLERANCE_RADII = 0.0006
# Copies rarely agree exactly, so a looser fit is accepted if there's no better.
# Each is the spread in depth allowed, and over how many circles in a row.
LEVEL_FITS = ((0.0012, 5), (0.0025, 5), (0.0025, 2))

# How far a circle's edges may stray in depth and still count as level.
CIRCLE_TOLERANCE_RADII = 0.0015
HUB_SEARCH_RADII = 0.2
CENTRE_SEARCH_RADII = 0.03

# --- fasteners, sized as they'd be on a 15 inch wheel ---------------------

WHEEL_RADIUS_IN = 8.18
LUG_NUT_HEIGHT_IN = 0.6
RIM_BOLT_HEIGHT_IN = 0.2
HEIGHT_LIMIT_LEEWAY = 1.05
MATCHING_SET_RADII = 0.01

LUG_NUT_MAX_SIZE_RADII = 0.3
LUG_NUT_MIN_DEPTH_RADII = 0.04
LUG_CIRCLE_RADII = (0.13, 0.36)
# Some nuts were modelled as two halves, so pieces this close are one fastener.
SAME_FASTENER_RADII = 0.06
REJOIN_DISTANCE_RADII = 0.004
TOP_LEAN_RADII = 0.01
# Where to look for the surface a fastener stands on, as multiples of its radius.
SURFACE_PROBE_REACH = (1.1, 1.3)
SURFACE_PROBE_COUNT = 16

# --- per design -----------------------------------------------------------

# Nuts with flat tops, smoothed into lumps by the original's shared vertices.
# Every other design's nuts keep the original's creases, being domed.
FLAT_TOPPED_NUTS = {'350Z', 'FMesh', 'Minilite', 'Monoblock', 'RSWata', 'RSWata4', 'Shak', 'stockies2', 'TE37V'}

# The spokes were copied round with their nuts, which left some nuts drawn twice
# a degree or so apart, and some as two halves turned out of line.
DOUBLED_NUTS = {'Cerberus', 'Orden', 'stockies2'}
SPLIT_NUTS = {'E01', 'Shak', 'Yayoi'}

# Caps whose few flat steps only read as a dome when shaded smoothly.
DOMED_CAPS = {'Mk3', 'Phantom', 'Shadow'}
DOMED_CAP_SIZE_RADII = 0.45

# Copies that miss each other by more than usual, leaving notches in the face.
WIDE_SEAMS_RADII = {'EuroDH': 0.006, 'Yayoi': 0.012}

# One cap rivet was drawn as two rings either side of its hole.
MISPLACED_RIVET = {'EuroDH'}

# Emitz's cap is a hexagon, and the dish round stockies2's runs into it.
CAPS_NOT_TURNED = {'Emitz', 'stockies2'}

# A real bore, not a fault.
OPEN_BORES = {'Mk1'}

# Infill panels between the spokes that were filed with the bolts, so they took
# the bolts' colour. The bolts on these designs all sit further out than this.
PANELS_FILED_AS_HARDWARE = {'501', 'Jilba'}
PANEL_REACH_RADII = 0.5

# Above the 45 degrees of an eight sided boss or a two step bevel, which are
# meant to read as round, and below the 60 of a hexagonal nut, which is not.
CREASE_ANGLE_RAD = math.radians(50)

# Round spokes drawn with so few sides that each side turns further than that.
ROUND_SPOKES = {'RSWata', 'RSWata4'}
ROUND_SPOKE_CREASE_ANGLE_RAD = math.radians(75)

# Where the original split its vertices on purpose, a shallower crease counts.
AUTHORED_CREASE_ANGLE_RAD = math.radians(28)

RAY_OFFSET_RADII = 1e-4
VIEW_TILT = 0.5
VIEW_COUNT = 8


def centre_of_hub_circles(face, middle, radius, axis):
    # The hub is made of circles, so its true centre is the point that most edges
    # there run round. Several faces sit up to 0.02 radii off the rim's centre,
    # and copies overlap unevenly, so averages of any kind miss it.
    across, up = (axis + 1) % 3, (axis + 2) % 3
    ends = np.array([
        [[(v.co[i] - middle[i]) / radius for i in (across, up)] for v in edge.verts]
        for edge in face.edges
        if abs(edge.verts[0].co[axis] - edge.verts[1].co[axis]) < CIRCLE_TOLERANCE_RADII * radius
        and all((v.co - middle).cross(axis_vector(axis)).length < HUB_SEARCH_RADII * radius for v in edge.verts)
    ])
    lengths = np.linalg.norm(ends[:, 0] - ends[:, 1], axis=1)
    best = np.zeros(2)
    for reach, step in ((CENTRE_SEARCH_RADII, 0.001), (0.001, 0.0001)):
        offsets = np.arange(-reach, reach + step / 2, step)
        candidates = best + np.array([(x, y) for x in offsets for y in offsets])
        from_candidate = np.linalg.norm(ends[None] - candidates[:, None, None], axis=3)
        uneven = np.abs(from_candidate[:, :, 0] - from_candidate[:, :, 1])
        score = (lengths * np.exp(-(uneven / step) ** 2)).sum(axis=1)
        best = candidates[score.argmax()]
    if np.abs(best).max() >= CENTRE_SEARCH_RADII:
        best = np.zeros(2)
    centre = middle.copy()
    centre[across] += best[0] * radius
    centre[up] += best[1] * radius
    return centre


def axis_vector(axis):
    return Vector(1 if i == axis else 0 for i in range(3))


class Wheel:
    """The complete wheel's axle, centre and size, as normalizeWheelModel finds them."""

    def __init__(self, meshes):
        points = [v.co for mesh in meshes.values() for v in mesh.verts]
        low = Vector(min(p[i] for p in points) for i in range(3))
        high = Vector(max(p[i] for p in points) for i in range(3))
        size = high - low
        self.axis = min(range(3), key=lambda i: size[i])
        self.centre = (low + high) / 2
        self.radius = max(size[i] for i in range(3) if i != self.axis) / 2
        hub = sorted(p[self.axis] for p in points if self.radius_radii(p) < 0.15)
        self.outboard_sign = 1 if hub[len(hub) // 2] >= self.centre[self.axis] else -1

        # Several faces sit slightly off the rim's centre, and it is the face's
        # own circles that matter here.
        self.face_centre = centre_of_hub_circles(meshes['Face'], self.centre, self.radius, self.axis)

    def axle_point(self, point):
        on_axle = self.face_centre.copy()
        on_axle[self.axis] = point[self.axis]
        return on_axle

    def inboard(self):
        return axis_vector(self.axis) * -self.outboard_sign

    def point_at(self, radius_radii, turn, depth_radii):
        point = self.face_centre.copy()
        point[self.axis] = self.centre[self.axis] - self.outboard_sign * depth_radii * self.radius
        point[(self.axis + 1) % 3] += radius_radii * self.radius * math.cos(turn)
        point[(self.axis + 2) % 3] += radius_radii * self.radius * math.sin(turn)
        return point

    def depth(self, point):
        # Distance inboard of the wheel's middle, so smaller is nearer the viewer.
        return (self.centre[self.axis] - point[self.axis]) * self.outboard_sign

    def radius_radii(self, point):
        offset = point - self.centre
        offset[self.axis] = 0
        return offset.length / self.radius

    def view_directions(self):
        outboard = Vector((0, 0, 0))
        outboard[self.axis] = self.outboard_sign
        across, up = (Vector((0, 0, 0)) for _ in range(2))
        across[(self.axis + 1) % 3] = up[(self.axis + 2) % 3] = 1
        tilted = [
            (outboard + VIEW_TILT * (across * math.cos(turn) + up * math.sin(turn))).normalized()
            for turn in (2 * math.pi * i / VIEW_COUNT for i in range(VIEW_COUNT))
        ]
        return [outboard, *tilted]


def world_meshes(source):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(source))
    meshes = {}
    for obj in bpy.context.scene.objects:
        if obj.type != 'MESH':
            continue
        bm = bmesh.new()
        bm.from_mesh(obj.data)
        bm.transform(obj.matrix_world)
        meshes[obj.data.name] = bm
    return meshes


# --- joining what should be joined ----------------------------------------


def edge_key(edge):
    return tuple(sorted(tuple(round(c, 3) for c in v.co) for v in edge.verts))


def authored_creases(bm):
    # An open edge that coincides with another is a crease the original split.
    seen = defaultdict(int)
    for edge in bm.edges:
        if edge.is_boundary:
            seen[edge_key(edge)] += 1
    return {key for key, count in seen.items() if count > 1}


def weld(bm, wheel):
    bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=WELD_DISTANCE_RADII * wheel.radius)


def open_edge_directions(vert):
    # The way each open edge at this vertex runs, following its face's winding.
    return [
        (loop.link_loop_next.vert.co - loop.vert.co).normalized()
        for edge in vert.link_edges if edge.is_boundary
        for loop in edge.link_loops
    ]


def lie_side_by_side(vert, other):
    # Neighbours run in opposite directions along the gap between them. Layers
    # stacked one behind the other run the same way, and must stay apart.
    return any(
        mine.dot(theirs) < SEAM_OPPOSITION
        for mine in open_edge_directions(vert)
        for theirs in open_edge_directions(other)
    )


def nearest_open_neighbours(bm, distance):
    open_verts = [v for v in bm.verts if v.is_boundary]
    tree = KDTree(len(open_verts))
    for i, vert in enumerate(open_verts):
        tree.insert(vert.co, i)
    tree.balance()
    nearest = {}
    for vert in open_verts:
        # Never across a shared face: that would collapse real detail.
        own = {v for face in vert.link_faces for v in face.verts}
        for _, i, _ in tree.find_range(vert.co, distance):
            if open_verts[i] not in own and lie_side_by_side(vert, open_verts[i]):
                nearest[vert] = open_verts[i]
                break
    return nearest


def sew_seams(bm, seam_radii, wheel):
    nearest = nearest_open_neighbours(bm, seam_radii * wheel.radius)
    targets = {}
    for vert, other in nearest.items():
        if nearest.get(other) is vert and other not in targets:
            targets[vert] = other
    for vert, other in targets.items():
        other.co = (vert.co + other.co) / 2
    bmesh.ops.weld_verts(bm, targetmap=targets)
    return len(targets)


def drop_bad_faces(bm, wheel):
    bmesh.ops.dissolve_degenerate(bm, edges=bm.edges[:], dist=WELD_DISTANCE_RADII * wheel.radius)
    bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 3])
    seen = set()
    doomed = []
    for face in bm.faces:
        corners = frozenset(face.verts)
        if corners in seen or face.calc_area() < SLIVER_AREA_RADII2 * wheel.radius ** 2:
            doomed.append(face)
        seen.add(corners)
    bmesh.ops.delete(bm, geom=doomed, context='FACES')
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS')


# --- winding --------------------------------------------------------------


def winds_alike(edge):
    # Two faces agree when they run along their shared edge in opposite directions.
    first, second = edge.link_loops
    return first.vert is not second.vert


def surfaces_wound_alike(bm):
    surfaces = []
    unvisited = set(bm.faces)
    while unvisited:
        start = unvisited.pop()
        surface, queue = [start], [start]
        while queue:
            for edge in list(queue.pop().edges):
                if len(edge.link_faces) != 2:
                    continue
                # Copied first: flipping a face relinks the edge being walked.
                for face in list(edge.link_faces):
                    if face in unvisited:
                        if not winds_alike(edge):
                            face.normal_flip()
                        unvisited.discard(face)
                        surface.append(face)
                        queue.append(face)
        surfaces.append(surface)
    return surfaces


def outward_vote(surface, everything, directions, offset):
    # Area seen from its front, less the area seen from its back.
    vote = 0
    for face in surface:
        centre = face.calc_center_median()
        for direction in directions:
            facing = face.normal.dot(direction)
            if abs(facing) > 0.05 and everything.ray_cast(centre + direction * offset, direction)[0] is None:
                vote += facing * face.calc_area()
    return vote


def face_outwards(bm, everything, wheel):
    bm.normal_update()
    original_normals = {face: face.normal.copy() for face in bm.faces}
    directions = wheel.view_directions()
    for surface in surfaces_wound_alike(bm):
        for face in surface:
            face.normal_update()
        vote = outward_vote(surface, everything, directions, RAY_OFFSET_RADII * wheel.radius)
        if vote == 0:
            # Hidden from the front, so trust whichever way most of it was built.
            vote = sum(f.normal.dot(original_normals[f]) * f.calc_area() for f in surface)
        if vote < 0:
            for face in surface:
                face.normal_flip()
    bm.normal_update()


# --- the centre cap -------------------------------------------------------


def cap_profile(body, wheel):
    # The hub turned into a lathe profile: at each radius, the typical depth
    # round the axle. Copies that miss each other are outvoted by the rest.
    inboard = wheel.inboard()
    profile = []
    for step in range(round(CAP_REACH_RADII / PROFILE_STEP_RADII) + 1):
        radius = step * PROFILE_STEP_RADII
        depths = []
        for i in range(PROFILE_PROBE_COUNT):
            turn = 2 * math.pi * (i + 0.37) / PROFILE_PROBE_COUNT
            hit = body.ray_cast(wheel.point_at(radius, turn, -2), inboard)[0]
            if hit:
                depths.append(wheel.depth(hit) / wheel.radius)
        depths.sort()
        count = len(depths)
        if count < PROFILE_PROBE_COUNT * 0.6:
            profile.append((radius, None, math.inf))
        else:
            missed = count < PROFILE_PROBE_COUNT
            spread = math.inf if missed else depths[-1 - count // 20] - depths[count // 20]
            profile.append((radius, depths[count // 2], spread))
    return profile


def cap_edge(profile):
    # Where a turned cap can meet the original face unseen: the first circle past
    # the cap's outermost step that is level all the way round.
    steps = [
        i for i in range(1, round(BEZEL_REACH_RADII / PROFILE_STEP_RADII))
        if None not in (profile[i - 1][1], profile[i][1])
        and abs(profile[i][1] - profile[i - 1][1]) > STEP_SLOPE * PROFILE_STEP_RADII
    ]
    if not steps:
        return None
    for allowed_spread, run in LEVEL_FITS:
        for i in range(steps[-1] + 1 + run, len(profile)):
            if all(spread < allowed_spread for _, _, spread in profile[i - run:i + 1]):
                return i
    return None


def simplified(points):
    # Douglas-Peucker: only the profile's real corners are worth triangles.
    if len(points) < 3:
        return points
    (x0, y0), (x1, y1) = points[0], points[-1]
    length = math.hypot(x1 - x0, y1 - y0)
    strays = [abs((x1 - x0) * (y - y0) - (y1 - y0) * (x - x0)) / length for x, y in points]
    worst = max(range(len(points)), key=strays.__getitem__)
    if strays[worst] < PROFILE_TOLERANCE_RADII:
        return [points[0], points[-1]]
    return simplified(points[:worst + 1])[:-1] + simplified(points[worst:])


def turn_cap(bm, body, nut_verts, wheel):
    profile = cap_profile(body, wheel)
    edge = cap_edge(profile)
    if edge is None:
        return None
    points = [(radius, depth) for radius, depth, _ in profile[:edge + 1] if depth is not None]
    if points[0][0] > 0:
        points.insert(0, (0, points[0][1]))
    points = simplified(points)
    reach, deepest = points[-1][0], max(depth for _, depth in points)

    replaced = [
        f for f in bm.faces if f.verts[0] not in nut_verts and all(
            (v.co - wheel.axle_point(v.co)).length < reach * wheel.radius
            and wheel.depth(v.co) < (deepest + CAP_CLEARANCE_RADII) * wheel.radius
            for v in f.verts
        )
    ]
    bmesh.ops.delete(bm, geom=replaced, context='FACES')
    # Tucked under at the edge, and held a hair proud of the faces it overlaps.
    points = [(radius, depth - CAP_LIFT_RADII) for radius, depth in points]
    points.append((reach + CAP_TUCK_RADII[0], points[-1][1] + CAP_TUCK_RADII[1]))
    lathe(bm, points, wheel)
    return f'to {reach:.3f} radii, {len(points)} steps'


def patch_pinhole(bm, body, wheel):
    # A flat disc over whatever the copies left open at the axle.
    inboard = wheel.inboard()
    steps = round(PINHOLE_REACH_RADII / PROFILE_STEP_RADII)
    open_points = []
    for i in range(-steps, steps + 1):
        for j in range(-steps, steps + 1):
            radius, turn = math.hypot(i, j) * PROFILE_STEP_RADII, math.atan2(j, i)
            if radius < PINHOLE_REACH_RADII and body.ray_cast(wheel.point_at(radius, turn, -2), inboard)[0] is None:
                open_points.append(wheel.point_at(radius, turn, 0))
    if not open_points:
        return None
    middle = sum(open_points, Vector()) / len(open_points)
    reach = max((p - middle).length for p in open_points) / wheel.radius + PINHOLE_OVERLAP_RADII
    patched = copy(wheel)
    patched.face_centre = middle
    rim = [body.ray_cast(patched.point_at(reach, 2 * math.pi * i / CAP_SIDES, -2), inboard)[0] for i in range(CAP_SIDES)]
    depths = sorted(wheel.depth(hit) / wheel.radius for hit in rim if hit)
    if not depths:
        return None
    lathe(bm, [(0, depths[0] - CAP_LIFT_RADII), (reach, depths[0] - CAP_LIFT_RADII)], patched)
    return f'{reach:.3f} radii'


def lathe(bm, points, wheel):
    hub = bm.verts.new(wheel.point_at(0, 0, points[0][1]))
    rings = [
        [bm.verts.new(wheel.point_at(radius, 2 * math.pi * i / CAP_SIDES, depth)) for i in range(CAP_SIDES)]
        for radius, depth in points[1:]
    ]
    faces = [bm.faces.new((hub, rings[0][i - 1], rings[0][i])) for i in range(CAP_SIDES)]
    for inner, outer in zip(rings, rings[1:]):
        for i in range(CAP_SIDES):
            faces.append(bm.faces.new((inner[i - 1], outer[i - 1], outer[i])))
            faces.append(bm.faces.new((inner[i - 1], outer[i], inner[i])))
    faces[0].normal_update()
    if faces[0].normal[wheel.axis] * wheel.outboard_sign < 0:
        bmesh.ops.reverse_faces(bm, faces=faces)
    bm.normal_update()


# --- fasteners ------------------------------------------------------------


def loose_pieces(bm):
    pieces = []
    unvisited = set(bm.verts)
    while unvisited:
        start = unvisited.pop()
        piece, queue = [start], [start]
        while queue:
            for edge in queue.pop().link_edges:
                for vert in edge.verts:
                    if vert in unvisited:
                        unvisited.discard(vert)
                        piece.append(vert)
                        queue.append(vert)
        pieces.append(piece)
    return pieces


def middle_and_size(verts):
    low = Vector(min(v.co[i] for v in verts) for i in range(3))
    high = Vector(max(v.co[i] for v in verts) for i in range(3))
    return (low + high) / 2, high - low


def is_lug_nut(piece, wheel):
    middle, size = middle_and_size(piece)
    from_axle = (middle - wheel.axle_point(middle)).length / wheel.radius
    return (
        max(size) < LUG_NUT_MAX_SIZE_RADII * wheel.radius
        and size[wheel.axis] > LUG_NUT_MIN_DEPTH_RADII * wheel.radius
        and LUG_CIRCLE_RADII[0] < from_axle < LUG_CIRCLE_RADII[1]
    )


def merge_halves(pieces, wheel):
    fasteners = []
    for piece in pieces:
        middle = middle_and_size(piece)[0]
        for fastener in fasteners:
            if (middle_and_size(fastener)[0] - middle).length < SAME_FASTENER_RADII * wheel.radius:
                fastener.extend(piece)
                break
        else:
            fasteners.append(list(piece))
    return fasteners


def nut_pieces(bm, wheel):
    nuts = [p for p in loose_pieces(bm) if is_lug_nut(p, wheel)]
    for fastener in merge_halves(nuts, wheel):
        members = set(fastener)
        yield [p for p in nuts if p[0] in members]


def drop_doubled_nuts(bm, wheel):
    # Always drops the one further round the same way, to keep the spacing even.
    doubled = []
    for pieces in nut_pieces(bm, wheel):
        if len(pieces) == 2:
            first, second = (middle_and_size(p)[0] - wheel.axle_point(middle_and_size(p)[0]) for p in pieces)
            doubled.append(pieces[0] if first.cross(second)[wheel.axis] > 0 else pieces[1])
    bmesh.ops.delete(bm, geom=[v for piece in doubled for v in piece], context='VERTS')
    return len(doubled)


def level_top(half, wheel):
    # The tops lean a little, which would leave a ridge between the two halves.
    top = min(wheel.depth(v.co) for v in half)
    for vert in half:
        lean = wheel.depth(vert.co) - top
        if lean < TOP_LEAN_RADII * wheel.radius:
            vert.co[wheel.axis] += wheel.outboard_sign * lean


def rejoin_split_nuts(bm, flat_topped, wheel):
    # The halves were turned a little apart, so each nut is made again from one
    # half and the same half turned about the middle of its cut side.
    rejoined = 0
    for pieces in nut_pieces(bm, wheel):
        if len(pieces) != 2:
            continue
        half, other = pieces
        if flat_topped:
            level_top(half, wheel)
        ends = max(
            ((a, b) for a in half for b in half),
            key=lambda pair: (pair[0].co - pair[1].co).cross(axis_vector(wheel.axis)).length,
        )
        half_turn = Matrix.Rotation(math.pi, 3, axis_vector(wheel.axis))
        faces = list({f for v in half for f in v.link_faces})
        middle = (ends[0].co + ends[1].co) / 2
        bmesh.ops.delete(bm, geom=other, context='VERTS')
        turned = {v: bm.verts.new(half_turn @ (v.co - middle) + middle) for v in half}
        for face in faces:
            bm.faces.new([turned[v] for v in face.verts])
        bmesh.ops.remove_doubles(bm, verts=[*half, *turned.values()], dist=REJOIN_DISTANCE_RADII * wheel.radius)
        rejoined += 1
    bm.normal_update()
    return rejoined


def replace_misplaced_rivet(bm, wheel):
    # The widest of the cap's rivets is the doubled one. Its two rings sit evenly
    # either side of the hole, so a good ring centred on them lands in it.
    rivets = merge_halves(
        [p for p in loose_pieces(bm) if wheel.radius_radii(middle_and_size(p)[0]) < PANEL_REACH_RADII], wheel,
    )
    rivets.sort(key=lambda rivet: middle_and_size(rivet)[1].length)
    good, doubled = rivets[0], rivets[-1]
    shift = middle_and_size(doubled)[0] - middle_and_size(good)[0]
    moved = {v: bm.verts.new(v.co + shift) for v in good}
    for face in {f for v in good for f in v.link_faces}:
        bm.faces.new([moved[v] for v in face.verts])
    bmesh.ops.delete(bm, geom=doubled, context='VERTS')
    bm.normal_update()


def surface_depth_round(fastener, body, wheel):
    # The typical depth of whatever surrounds the fastener, seen from outboard.
    middle, size = middle_and_size(fastener)
    reach = max(size[i] for i in range(3) if i != wheel.axis) / 2
    inboard = wheel.inboard()
    depths = []
    for multiple in SURFACE_PROBE_REACH:
        for i in range(SURFACE_PROBE_COUNT):
            turn = 2 * math.pi * i / SURFACE_PROBE_COUNT
            probe = middle.copy()
            probe[(wheel.axis + 1) % 3] += multiple * reach * math.cos(turn)
            probe[(wheel.axis + 2) % 3] += multiple * reach * math.sin(turn)
            probe -= inboard * 2 * wheel.radius
            hit = body.ray_cast(probe, inboard)[0]
            if hit and abs(wheel.depth(hit) - wheel.depth(middle)) < size[wheel.axis] + 0.1 * wheel.radius:
                depths.append(wheel.depth(hit))
    return sorted(depths)[len(depths) // 2] if depths else None


def height_above(fastener, surface, wheel):
    return surface - min(wheel.depth(v.co) for v in fastener)


def shorten(fastener, surface, height, height_limit, wheel):
    # Only what shows above the surface is squashed. The buried part is what the
    # app measures the mounting pad from.
    for vert in fastener:
        above = surface - wheel.depth(vert.co)
        if above > 0:
            vert.co[wheel.axis] -= wheel.outboard_sign * above * (1 - height_limit / height)


def matching_sets(fasteners, wheel):
    # Fasteners at one depth and of one length are one set and must stay alike.
    sets = defaultdict(list)
    for fastener in fasteners:
        middle, size = middle_and_size(fastener)
        for key in sets:
            if math.dist(key, (wheel.depth(middle), size[wheel.axis])) < MATCHING_SET_RADII * wheel.radius:
                sets[key].append(fastener)
                break
        else:
            sets[wheel.depth(middle), size[wheel.axis]].append(fastener)
    return list(sets.values())


def seat_fasteners(parts, rim, wheel):
    lug_nuts = [p for p in loose_pieces(parts['Face']) if is_lug_nut(p, wheel)]
    # A nut and its washer or halves move as one, bolts are always whole.
    groups = {'lug nut': merge_halves(lug_nuts, wheel)}
    groups['rim bolt'] = merge_halves(loose_pieces(parts['Hardware']), wheel) if 'Hardware' in parts else []
    inches = wheel.radius / WHEEL_RADIUS_IN
    limits = {'lug nut': LUG_NUT_HEIGHT_IN * inches, 'rim bolt': RIM_BOLT_HEIGHT_IN * inches}

    loose = {v for nut in lug_nuts for v in nut}
    body = tree_of([[f for f in parts['Face'].faces if f.verts[0] not in loose], *(bm.faces for bm in rim.values())])
    report = []
    for kind, fasteners in groups.items():
        for matching in matching_sets(fasteners, wheel):
            # The middle reading, since a probe can land in a pocket or on a spoke.
            surfaces = sorted(s for s in (surface_depth_round(f, body, wheel) for f in matching) if s is not None)
            if not surfaces:
                continue
            surface = surfaces[len(surfaces) // 2]
            height = max(height_above(f, surface, wheel) for f in matching)
            sunk = max(wheel.depth(v.co) for v in matching[0]) - surface
            entry = f'{len(matching)} {kind} {height / inches:.2f} in proud, {sunk / inches:.2f} sunk'
            if height > limits[kind] * HEIGHT_LIMIT_LEEWAY:
                for fastener in matching:
                    shorten(fastener, surface, height, limits[kind], wheel)
                entry += f' -> SHORTENED to {limits[kind] / inches:.2f}'
            report.append(entry)
    return report


# --- sorting pieces into the right part -----------------------------------


def move_panels_to_face(parts, wheel):
    hardware, face = parts['Hardware'], parts['Face']
    panels = [
        piece for piece in loose_pieces(hardware)
        if wheel.radius_radii(middle_and_size(piece)[0]) < PANEL_REACH_RADII
    ]
    copies = {vert: face.verts.new(vert.co) for piece in panels for vert in piece}
    for panel_face in {f for vert in copies for f in vert.link_faces}:
        face.faces.new([copies[v] for v in panel_face.verts])
    bmesh.ops.delete(hardware, geom=list(copies), context='VERTS')
    return len(panels)


# --- shading --------------------------------------------------------------


def faces_shaded_as_drawn(bm, design, wheel):
    kept = set()
    for piece in loose_pieces(bm):
        middle, size = middle_and_size(piece)
        is_cap = wheel.radius_radii(middle) < LUG_CIRCLE_RADII[0] and max(size) < DOMED_CAP_SIZE_RADII * wheel.radius
        if (is_lug_nut(piece, wheel) and design not in FLAT_TOPPED_NUTS) or (is_cap and design in DOMED_CAPS):
            kept.update(f for v in piece for f in v.link_faces)
    return kept


def is_crease(edge, authored, shaded_as_drawn, crease_angle_rad):
    if len(edge.link_faces) != 2 or not winds_alike(edge):
        return True
    bend = edge.calc_face_angle(0)
    was_split = bend > AUTHORED_CREASE_ANGLE_RAD and authored[edge]
    if edge.link_faces[0] in shaded_as_drawn:
        return was_split
    return was_split or bend > crease_angle_rad


def split_creases(bm, authored, shaded_as_drawn, crease_angle_rad):
    for face in bm.faces:
        face.smooth = True
    creases = [e for e in bm.edges if not e.is_boundary and is_crease(e, authored, shaded_as_drawn, crease_angle_rad)]
    bmesh.ops.split_edges(bm, edges=creases)


# --- composition ----------------------------------------------------------


def tree_of(face_lists):
    verts, polygons = [], []
    for face in (f for faces in face_lists for f in faces):
        polygons.append(range(len(verts), len(verts) + len(face.verts)))
        verts.extend(v.co.copy() for v in face.verts)
    return BVHTree.FromPolygons(verts, [list(p) for p in polygons])


def mend_surface(bm, everything, wheel):
    weld(bm, wheel)
    drop_bad_faces(bm, wheel)
    # Winding first: it tells a gap between neighbours from a gap between layers.
    face_outwards(bm, everything, wheel)
    seams = sew_seams(bm, SEAM_DISTANCE_RADII, wheel)
    drop_bad_faces(bm, wheel)
    return seams


def export_parts(parts, destination):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    for name, bm in parts.items():
        mesh = bpy.data.meshes.new(name)
        bm.to_mesh(mesh)
        mesh.materials.append(bpy.data.materials.new(f'Wheel_{name}'))
        # Only positions and normals reach the app, so nothing else is written.
        for layer in list(mesh.uv_layers):
            mesh.uv_layers.remove(layer)
        bpy.context.collection.objects.link(bpy.data.objects.new(name, mesh))
    bpy.ops.export_scene.gltf(filepath=str(destination), export_format='GLB', export_yup=True)


def clean_design(design, source_dir, rim_dir, output_dir):
    meshes = world_meshes(source_dir / f'{design}.glb')
    wheel = Wheel(meshes)
    parts = {name: meshes[name] for name in CLEANED_PARTS if name in meshes}
    rim = world_meshes(rim_dir / f'{design}.glb')
    rim = {name: bm for name, bm in rim.items() if name not in CLEANED_PARTS}

    creases = {name: authored_creases(bm) for name, bm in parts.items()}
    everything = tree_of([bm.faces for bm in (*parts.values(), *rim.values())])
    report = {f'{name} seams': mend_surface(bm, everything, wheel) for name, bm in parts.items()}
    if design in PANELS_FILED_AS_HARDWARE:
        report['panels moved'] = move_panels_to_face(parts, wheel)
    if design in DOUBLED_NUTS:
        report['doubled nuts dropped'] = drop_doubled_nuts(parts['Face'], wheel)
    if design in SPLIT_NUTS:
        report['split nuts rejoined'] = rejoin_split_nuts(parts['Face'], design in FLAT_TOPPED_NUTS, wheel)
    if design in WIDE_SEAMS_RADII:
        # After the nuts, whose halves are close enough to be sewn out of shape.
        report['wide seams'] = sew_seams(parts['Face'], WIDE_SEAMS_RADII[design], wheel)
        drop_bad_faces(parts['Face'], wheel)
    if design in MISPLACED_RIVET:
        replace_misplaced_rivet(parts['Hardware'], wheel)
    nut_verts = {v for p in loose_pieces(parts['Face']) if is_lug_nut(p, wheel) for v in p}
    if design not in OPEN_BORES:
        body = tree_of([[f for f in parts['Face'].faces if f.verts[0] not in nut_verts]])
        report['cap'] = None if design in CAPS_NOT_TURNED else turn_cap(parts['Face'], body, nut_verts, wheel)
        if not report['cap']:
            report['pinhole'] = patch_pinhole(parts['Face'], body, wheel)
    # Looked up by position, so before any fastener moves.
    authored = {name: {e: edge_key(e) in creases[name] for e in bm.edges} for name, bm in parts.items()}
    report['fasteners'] = seat_fasteners(parts, rim, wheel)
    crease_angle_rad = ROUND_SPOKE_CREASE_ANGLE_RAD if design in ROUND_SPOKES else CREASE_ANGLE_RAD
    for name, bm in parts.items():
        split_creases(bm, authored[name], faces_shaded_as_drawn(bm, design, wheel), crease_angle_rad)
    print(f'CLEANED {design}', report, 'hub off centre by', [round(c / wheel.radius, 4) for c in wheel.face_centre - wheel.centre])
    export_parts(parts, output_dir / f'{design}.glb')


def main():
    source_dir, rim_dir, output_dir, *designs = sys.argv[sys.argv.index('--') + 1:]
    if not designs:
        raise SystemExit('Name at least one design, e.g. -- public rims faces BBSRS')
    Path(output_dir).mkdir(parents=True, exist_ok=True)
    for design in designs:
        clean_design(design, Path(source_dir), Path(rim_dir), Path(output_dir))


main()
