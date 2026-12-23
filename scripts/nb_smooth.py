"""Turn the NB's coarse body into a dense, evenly curved one that keeps its shape.

`SmoothHalf` takes one side of the car as triangles and gives it back with small triangles, rounded
edges and calm shading:

- Edges that are really there, such as panel gaps, lamp surrounds and window frames, stay sharp.
  Each run of them becomes one flowing curve through the original corners. The body's soft
  shoulders and the panel seams follow such curves too, but are shaded smoothly.
- The panels between are cut into small, even triangles, finer where the body curves tightly.
- Every panel then settles like a sheet of spring steel. Its curvature is evened out along the
  body's own lines, while the original vertices pull it back to where it was.
- The shading comes from a curved patch fitted around each vertex, so reflections don't show how
  the triangles happen to lie.

The car is symmetrical, so half of it is enough; the centre line behaves as if the other half were
there. Inches throughout: x across the car, y forward, z up.
"""
import numpy as np

# An edge sharper than this is a real one, if the run it belongs to is as sharp on average.
SHARP_DEG, SHARP_RUN_DEG = 28., 50.
# A run that turns this far on average is a rounded shoulder, which the surface follows all along.
SHOULDER_DEG, SHOULDER_RUN_DEG, SHOULDER_IN = 24., 28., 4.
# A run of edges is one curve until it turns more than this at a vertex.
CORNER_DEG = 58.
# How far a chord may cut inside the curve it stands for, and the edge lengths allowed.
CHORD_ERROR_IN = .035
SHORTEST_IN, LONGEST_IN = .5, 4.
FIRST_LONGEST_IN = 3.
# No edge turns further than this, in radians, or reflections would show the triangles.
TURN_PER_EDGE = .25
# How quickly triangles may grow from one to the next.
GRADING = .8
# How tightly the first surface is held to the original vertices.
HOLD = 4.
# Curves are drawn in steps of this size, and averaged over this share of the way to the next corner.
CURVE_STEP_IN, CURVE_EASE = .2, .45
# How far the surface may leave an original vertex freely, and how widely the pull back is shared.
SLACK_IN, PULL_REACH_IN = .08, 4.
# Lumps shorter than this go, and at sharp edges only the shortest.
CALM_IN, EDGE_CALM_IN = 14., 1.5
# On shoulders lumps only go up to the length over which the body turns this far, in radians.
CALM_TURN, LEAST_CALM_IN = 1.25, 3.5
# Averages spread by steps of this size.
STEP_IN = .6
# Turns per inch below which the body counts as flat, and how well tighter shoulders are guarded.
FLAT_BEND, SHOULDER_GUARD = .04, 12.
# How far curvature is averaged, pass by pass; the triangles are cut anew before each group.
ROUNDS_IN = (6, 6, 6), (6, 6, 6), (6, 6, 6)
# Shading patches are cubic, reach this many triangles out and count the middle most.
FIT_RINGS, FIT_FOCUS = 3, 3.
# Keeps a patch flat where its points say too little.
FIT_RIDGE = 1e-3
CENTRE_IN = 1e-3
EPSILON = 1e-12


# --- meshes ---------------------------------------------------------------------------------

def lengths(vectors):
    return np.sqrt((vectors * vectors).sum(-1))


def unit(vectors):
    return vectors / np.maximum(lengths(vectors), EPSILON)[..., None]


def face_normals(points, faces):
    a, b, c = (points[faces[:, i]] for i in range(3))
    return np.cross(b - a, c - a)


class Edges:
    """The edges of a mesh: their ends, and the faces and far corners on each side."""

    def __init__(self, faces, count):
        self.count = count
        ends = np.sort(np.concatenate([faces[:, [1, 2]], faces[:, [2, 0]], faces[:, [0, 1]]]), axis=1)
        keys, self.of_face, uses = np.unique(ends[:, 0] * count + ends[:, 1], return_inverse=True, return_counts=True)
        self.keys, self.uses = keys, uses
        self.ends = np.stack([keys // count, keys % count], 1)
        self.of_face = self.of_face.reshape(3, -1).T
        order = np.argsort(self.of_face.T.ravel(), kind='stable')
        first = np.concatenate([[0], np.cumsum(uses)[:-1]])
        second = np.where(uses > 1, first + 1, first)
        self.sides = np.stack([order[first], order[second]], 1) % len(faces)
        self.corners = np.stack([faces.T.ravel()[order[first]], faces.T.ravel()[order[second]]], 1)

    def find(self, pairs):
        """Which edges these vertex pairs are; -1 where there is none."""
        pairs = np.sort(pairs, axis=1)
        wanted = pairs[:, 0] * self.count + pairs[:, 1]
        place = np.minimum(np.searchsorted(self.keys, wanted), len(self.keys) - 1)
        return np.where(self.keys[place] == wanted, place, -1)


def turns(points, faces, edges):
    """How far the surface turns at each edge, in degrees."""
    normals = unit(face_normals(points, faces))
    cosines = (normals[edges.sides[:, 0]] * normals[edges.sides[:, 1]]).sum(1)
    return np.degrees(np.arccos(np.clip(cosines, -1, 1)))


# --- sharp edges as curves ------------------------------------------------------------------

def runs_of(ends, points, on_centre):
    """Pairs of edges that carry on into each other, as {(edge, vertex): next edge}."""
    around = {}
    for edge, pair in enumerate(ends.tolist()):
        for vertex in pair:
            around.setdefault(vertex, []).append(edge)
    onward = {}
    straightest = np.cos(np.radians(CORNER_DEG))
    for vertex, touching in around.items():
        away = {edge: unit(points[ends[edge].sum() - vertex] - points[vertex]) for edge in touching}
        pairs = [(-(away[a] @ away[b]), a, b) for i, a in enumerate(touching) for b in touching[i + 1:]]
        for cosine, a, b in sorted(pairs, reverse=True):
            if cosine > straightest and (a, vertex) not in onward and (b, vertex) not in onward:
                onward[a, vertex], onward[b, vertex] = b, a
        if on_centre[vertex]:
            for edge in touching:
                # The run crosses to the other side of the car as its own mirror image.
                if (edge, vertex) not in onward and abs(away[edge][0]) > np.cos(np.radians(CORNER_DEG / 2)):
                    onward[edge, vertex] = edge
    return onward


def run_labels(ends, onward):
    labels = np.full(len(ends), -1)
    for start in range(len(ends)):
        waiting = [start] if labels[start] < 0 else []
        while waiting:
            edge = waiting.pop()
            if labels[edge] < 0:
                labels[edge] = start
                waiting += [onward[edge, vertex] for vertex in ends[edge].tolist() if (edge, vertex) in onward]
    return labels


def steep_runs(points, edges, turn, likely, average_deg, least_in):
    """Which of the likely edges belong to long enough runs that turn far enough on average."""
    likely = np.flatnonzero(likely)
    labels = run_labels(edges.ends[likely], runs_of(edges.ends[likely], points, np.zeros(len(points), bool)))
    size = lengths(points[edges.ends[likely, 0]] - points[edges.ends[likely, 1]])
    steep = np.zeros(len(turn), bool)
    for label in np.unique(labels):
        run = labels == label
        steep[likely[run]] = (np.average(turn[likely[run]], weights=size[run]) > average_deg) & (size[run].sum() > least_in)
    return steep


class Curves:
    """Every fixed edge as part of a smooth curve through its whole run."""

    def __init__(self, ends, points, on_centre):
        self.points = points.copy()
        onward = runs_of(ends, points, on_centre)
        self.owner, self.span = np.zeros(len(ends), int), np.zeros((len(ends), 2))
        self.lines, self.steps = [], []
        chains = trace_runs(ends, onward)
        inner = {vertex for vertices, _, closed in chains for vertex in (vertices if closed else vertices[1:-1])}
        # Runs that end on another run wait for it.
        chains.sort(key=lambda chain: sum(end in inner for end in (chain[0][0], chain[0][-1])))
        for number, (vertices, edges, closed) in enumerate(chains):
            step, line, places = smooth_line(self.points[vertices], closed, (edges[0], vertices[0]) in onward,
                                             (edges[-1], vertices[-1]) in onward)
            self.lines.append(line)
            self.steps.append(step)
            for i, edge in enumerate(edges):
                self.owner[edge] = number
                span = places[i], places[i + 1]
                self.span[edge] = span if ends[edge][0] == vertices[i] else span[::-1]
            for vertex, place in zip(vertices[1:-1], places[1:-1]):
                self.points[vertex] = on_line(line, step, np.array([place]))[0]
            if closed or (edges[0], vertices[0]) in onward:
                self.points[vertices[0]] = line[0]
            if not closed and (edges[-1], vertices[-1]) in onward:
                self.points[vertices[-1]] = line[-1]

    def at(self, edge, t):
        places = self.span[edge, 0] * (1 - t) + self.span[edge, 1] * t
        result = np.zeros((len(edge), 3))
        for number in np.unique(self.owner[edge]):
            chosen = self.owner[edge] == number
            result[chosen] = on_line(self.lines[number], self.steps[number], places[chosen])
        return result

    def bend(self, edge, t):
        """How tightly the curve turns at each place, per inch."""
        ahead = [self.at(edge, np.clip(t + shift, 0, 1)) for shift in (-.25, 0, .25)]
        first, second = ahead[1] - ahead[0], ahead[2] - ahead[1]
        turn = np.arccos(np.clip((unit(first) * unit(second)).sum(1), -1, 1))
        inside = (t > .1) & (t < .9)
        return np.where(inside, 2 * turn / np.maximum(lengths(first) + lengths(second), .05), 0)


def trace_runs(ends, onward):
    """Each run as its vertices, its edges and whether it closes on itself."""
    chains, seen = [], set()
    starts = [(edge, vertex) for edge, pair in enumerate(ends.tolist()) for vertex in pair
              if onward.get((edge, vertex), edge) == edge]
    for edge, vertex in starts + [(edge, pair[0]) for edge, pair in enumerate(ends.tolist())]:
        if edge in seen:
            continue
        vertices, edges, closed = [vertex], [], False
        while True:
            seen.add(edge)
            edges.append(edge)
            vertex = int(ends[edge].sum() - vertex)
            vertices.append(vertex)
            following = onward.get((edge, vertex), edge)
            if following == edge:
                break
            edge = following
            if edge in seen:
                closed = True
                break
        chains.append((vertices, edges, closed))
    return chains


def on_line(line, step, places):
    index = np.minimum((places / step).astype(int), len(line) - 2)
    share = (places / step - index)[:, None]
    return line[index] * (1 - share) + line[index + 1] * share


def smooth_line(corners, closed, crosses_start, crosses_end):
    """An evenly stepped curve along the corners, with its bends evened out.

    A run that crosses the centre line carries on there as its own mirror image.
    """
    size = lengths(np.diff(corners, axis=0))
    places = np.concatenate([[0], np.cumsum(size)])
    if len(corners) == 2 and not (crosses_start or crosses_end):
        return places[-1], corners.copy(), places
    mirror = np.array((-1., 1, 1))
    before = corners[-2] if closed else corners[1] * mirror if crosses_start else None
    after = corners[1] if closed else corners[-2] * mirror if crosses_end else None
    slopes = unit(np.vstack([corners[1:], corners[-1:] if after is None else after[None]])
                  - np.vstack([corners[:1] if before is None else before[None], corners[:-1]]))
    # A free end takes the plain bend its neighbour allows.
    if before is None:
        slopes[0] = 1.5 * (corners[1] - corners[0]) / size[0] - .5 * slopes[1]
    if after is None:
        slopes[-1] = 1.5 * (corners[-1] - corners[-2]) / size[-1] - .5 * slopes[-2]
    steps = int(np.clip(np.ceil(places[-1] / CURVE_STEP_IN), 8, 400))
    step = places[-1] / steps
    along = np.arange(steps + 1) * step
    index = np.clip(np.searchsorted(places, along, side='right') - 1, 0, len(size) - 1)
    t = ((along - places[index]) / size[index])[:, None]
    span, r = size[index][:, None], 1 - t
    line = (r * r * (1 + 2 * t) * corners[index] + t * t * (1 + 2 * r) * corners[index + 1]
            + span * (r * r * t * slopes[index] - r * t * t * slopes[index + 1]))
    return step, even_bends(line, step, along, places, size, closed, crosses_start, crosses_end), places


def even_bends(line, step, along, places, size, closed, crosses_start, crosses_end):
    """The line averaged along itself, over less where its corners are close together."""
    beside = np.minimum(np.append(size, size[0 if closed else -1]), np.insert(size, 0, size[-1 if closed else 0]))
    reach = CURVE_EASE * np.interp(along, places, beside)
    count = len(line) - closed
    flow = np.zeros((count, count))
    for i in range(len(line) - 1):
        j = (i + 1) % count
        share = (.5 * (reach[i] + reach[i + 1]) / step) ** 2 / 2
        flow[i, i] += share
        flow[j, j] += share
        flow[i, j] -= share
        flow[j, i] -= share
    ends = [] if closed else [0, count - 1]
    crossing = (crosses_start, crosses_end)
    averages = []
    for axis in range(3):
        matrix = np.eye(count) + flow
        for end, crosses in zip(ends, crossing):
            if axis == 0 or not crosses:
                matrix[end] = np.eye(count)[end]
            else:
                # The mirror image brings a second, equal neighbour.
                matrix[end] = 2 * matrix[end] - np.eye(count)[end]
        averages.append(np.linalg.inv(matrix))
    result = line[:count].copy()
    for axis, average in enumerate(averages):
        once = average @ (average @ result[:, axis])
        # What averaging took off the bends is put back.
        result[:, axis] = once + average @ (average @ (result[:, axis] - once))
    return np.vstack([result, result[:1]]) if closed else result


# --- even triangles -------------------------------------------------------------------------

class Mesh:
    """Half the car while its triangles are being evened out.

    Vertices know which curve they sit on and how far along; faces know their panel. `fixed` edges
    are never flipped away: curves, panel seams and the centre line.
    """

    def __init__(self, points, faces, face_tags, fixed_ends):
        self.points, self.faces, self.face_tags = points, faces, face_tags
        self.fixed = np.sort(fixed_ends, axis=1)
        self.fixed_curve = np.arange(len(fixed_ends))
        self.fixed_span = np.tile([0., 1.], (len(fixed_ends), 1))
        self.vertex_curve = np.full(len(points), -1)
        self.vertex_place = np.zeros(len(points))
        self.originals = len(points)

    def split(self, wanted):
        """Cut every edge longer than wanted (a length per vertex) in half; gives the ends of those, or None."""
        edges = Edges(self.faces, len(self.points))
        size = lengths(self.points[edges.ends[:, 0]] - self.points[edges.ends[:, 1]])
        cut = size > 1.4 * wanted[edges.ends].mean(1)
        if not cut.any():
            return None
        # A triangle's longest edge goes first, or slivers would build up.
        longest = edges.of_face[np.arange(len(self.faces)), size[edges.of_face].argmax(1)]
        while True:
            needed = longest[cut[edges.of_face].any(1)]
            if cut[needed].all():
                break
            cut[needed] = True
        new = np.full(len(cut), -1)
        new[cut] = len(self.points) + np.arange(cut.sum())
        middles = self.points[edges.ends[cut]].mean(1)
        curve, place = np.full(len(middles), -1), np.zeros(len(middles))
        self._split_fixed(edges, new, cut, curve, place)
        self.points = np.vstack([self.points, middles])
        self.vertex_curve = np.concatenate([self.vertex_curve, curve])
        self.vertex_place = np.concatenate([self.vertex_place, place])
        self._split_faces(new[edges.of_face])
        return edges.ends[cut]

    def _split_fixed(self, edges, new, cut, curve, place):
        found = edges.find(self.fixed)
        halved = cut[found]
        middle = new[found[halved]]
        spans, owners, ends = self.fixed_span[halved], self.fixed_curve[halved], self.fixed[halved]
        centre = spans.mean(1)
        curve[middle - len(self.points)] = owners
        place[middle - len(self.points)] = centre
        rest = ~halved
        self.fixed = np.vstack([self.fixed[rest], np.stack([ends[:, 0], middle], 1), np.stack([ends[:, 1], middle], 1)])
        self.fixed_curve = np.concatenate([self.fixed_curve[rest], owners, owners])
        self.fixed_span = np.vstack([self.fixed_span[rest], np.stack([spans[:, 0], centre], 1),
                                     np.stack([spans[:, 1], centre], 1)])

    def _split_faces(self, middles):
        """`middles` holds the new vertex opposite each corner, or -1."""
        count = (middles >= 0).sum(1)
        pieces, tags = [self.faces[count == 0]], [self.face_tags[count == 0]]
        for cuts in (1, 2, 3):
            chosen = count == cuts
            faces, middle = self.faces[chosen], middles[chosen]
            # Turn each triangle so its cut (or, with two, its uncut) edge faces corner 0.
            turn = np.zeros(len(faces), int) if cuts == 3 else ((middle >= 0) if cuts == 1 else (middle < 0)).argmax(1)
            columns = (turn[:, None] + np.arange(3)) % 3
            (a, b, c), (x, y, z) = (np.take_along_axis(rows, columns, 1).T for rows in (faces, middle))
            if cuts == 1:
                parts = [(a, b, x), (a, x, c)]
            elif cuts == 2:
                shorter = lengths(self.points[b] - self.points[y]) < lengths(self.points[c] - self.points[z])
                parts = [(a, z, y), (np.where(shorter, b, z), np.where(shorter, y, c), np.where(shorter, z, y)),
                         (np.where(shorter, b, z), np.where(shorter, c, b), np.where(shorter, y, c))]
            else:
                parts = [(a, z, y), (z, b, x), (y, x, c), (x, y, z)]
            pieces += [np.stack(part, 1) for part in parts]
            tags += [self.face_tags[chosen]] * len(parts)
        self.faces, self.face_tags = np.vstack(pieces), np.concatenate(tags)

    def flip(self, rounds=40):
        """Swap diagonals until the triangles are as plump as they get."""
        for _ in range(rounds):
            edges = Edges(self.faces, len(self.points))
            free = edges.uses == 2
            free[edges.find(self.fixed)] = False
            gain = self._flip_gain(edges, free)
            best = np.full(len(self.faces), -1.)
            for side in (0, 1):
                np.maximum.at(best, edges.sides[:, side], gain)
            pick = np.flatnonzero((gain > 1e-3) & (gain == best[edges.sides[:, 0]]) & (gain == best[edges.sides[:, 1]]))
            # Ties could pick two edges of one face.
            claimed = np.full(len(self.faces), -1)
            for side in (0, 1):
                claimed[edges.sides[pick, side]] = pick
            pick = pick[(claimed[edges.sides[pick, 0]] == pick) & (claimed[edges.sides[pick, 1]] == pick)]
            # Two flips must not make the same edge.
            made = np.sort(edges.corners[pick], axis=1)
            _, once = np.unique(made, axis=0, return_index=True)
            pick = pick[np.sort(once)]
            if not len(pick):
                return
            self._apply_flips(edges, pick)

    def _flip_gain(self, edges, free):
        a, b = self.points[edges.ends[:, 0]], self.points[edges.ends[:, 1]]
        c, d = self.points[edges.corners[:, 0]], self.points[edges.corners[:, 1]]
        angle = lambda p, q, r: np.arccos(np.clip((unit(q - p) * unit(r - p)).sum(1), -1, 1))  # noqa: E731
        gain = angle(c, a, b) + angle(d, a, b) - np.pi
        free &= self.face_tags[edges.sides[:, 0]] == self.face_tags[edges.sides[:, 1]]
        free &= edges.find(edges.corners) < 0
        # The new pair of triangles must still face the way the old one did.
        old = unit(np.cross(c - a, b - a)), unit(np.cross(b - a, d - a))
        new = unit(np.cross(c - a, d - a)), unit(np.cross(d - b, c - b))
        middle = unit(old[0] + old[1])
        same = np.minimum((new[0] * middle).sum(1), (new[1] * middle).sum(1))
        return np.where(free & (same > .8), gain, -1)

    def _apply_flips(self, edges, pick):
        first, second = edges.sides[pick].T
        a, b = edges.ends[pick].T
        c, d = edges.corners[pick].T
        face = self.faces[first]
        forward = (face == a[:, None]).argmax(1)
        ahead = face[np.arange(len(face)), (forward + 1) % 3] == b
        a, b = np.where(ahead, a, b), np.where(ahead, b, a)
        self.faces[first] = np.stack([a, d, c], 1)
        self.faces[second] = np.stack([d, b, c], 1)

    def relax(self, rounds=3):
        """Slide loose vertices along the surface towards the middle of their neighbours."""
        loose = np.ones(len(self.points), bool)
        loose[self.fixed] = False
        loose[:self.originals] = False
        for _ in range(rounds):
            facing = face_normals(self.points, self.faces)
            area = lengths(facing)
            total, middle, normal = np.zeros(len(self.points)), np.zeros_like(self.points), np.zeros_like(self.points)
            centres = self.points[self.faces].mean(1)
            for corner in self.faces.T:
                np.add.at(total, corner, area)
                np.add.at(middle, corner, area[:, None] * centres)
                np.add.at(normal, corner, facing)
            normal = unit(normal)
            step = middle / np.maximum(total, EPSILON)[:, None] - self.points
            step -= (step * normal).sum(1)[:, None] * normal
            moved = np.where(loose[:, None], self.points + .6 * step, self.points)
            after = face_normals(moved, self.faces)
            bad = (after * facing).sum(1) < .5 * lengths(after) * area
            moved[self.faces[bad]] = self.points[self.faces[bad]]
            self.points = moved


def refine(mesh, wanted_at, carry=()):
    """Cut, flip and relax until no edge is longer than wanted; `carry` arrays follow the vertices."""
    carry = list(carry)
    for _ in range(12):
        ends = mesh.split(wanted_at(mesh, carry))
        if ends is None:
            break
        carry = [np.concatenate([row, row[ends].mean(1)]) for row in carry]
        mesh.flip()
        mesh.relax()
    mesh.flip()
    return carry


# --- the calmest surface --------------------------------------------------------------------

class Sheet:
    """How much the surface bends, as a sum over its loose edges of squared differences."""

    def __init__(self, mesh, sharp):
        points, faces = mesh.points, mesh.faces
        edges = Edges(faces, len(points))
        on_centre = (np.abs(points[edges.ends, 0]) < CENTRE_IN).all(1) & (edges.uses == 1)
        bending = (edges.uses == 2) | on_centre
        found = edges.find(mesh.fixed[sharp[mesh.fixed_curve]])
        bending[found] = on_centre[found]
        ends, corners = edges.ends[bending], edges.corners[bending]
        mirrored = on_centre[bending]
        a, b, c, d = points[ends[:, 0]], points[ends[:, 1]], points[corners[:, 0]], points[corners[:, 1]].copy()
        d[mirrored, 0] *= -1
        cot = lambda p, q, r: ((q - p) * (r - p)).sum(1) / np.maximum(lengths(np.cross(q - p, r - p)), 1e-4)  # noqa: E731
        at_a, at_b = (cot(a, b, c), cot(a, b, d)), (cot(b, a, c), cot(b, a, d))
        self.stencil = np.concatenate([ends, corners], 1)
        self.along, self.mirrored = unit(b - a), mirrored
        self.size = lengths(b - a)
        weights = np.stack([at_b[0] + at_b[1], at_a[0] + at_a[1], -at_a[0] - at_b[0], -at_a[1] - at_b[1]], 1)
        # Across the car, the other half's far corner moves the opposite way.
        sideways = weights.copy()
        sideways[mirrored, 3] *= -1
        self.weights = np.stack([sideways, weights, weights], 2)
        area = lengths(np.cross(b - a, c - a)) + lengths(np.cross(b - a, d - a))
        self.stiffness = 6 / np.maximum(area, 1e-3) * np.where(mirrored, .5, 1)
        self.count = len(points)
        first, second = np.cross(b - a, c - a), np.cross(d - a, b - a)
        outward = (first * face_normals(points, faces)[edges.sides[bending, 0]]).sum(1) < 0
        first[outward] *= -1
        second[outward] *= -1
        self.normal = unit(unit(first) + unit(second))
        self.across = np.cross(self.normal, self.along)
        self.reach = area / 3 / np.maximum(self.size, 1e-6)

    def bends(self, values):
        return (self.weights * values[self.stencil]).sum(1)

    def spread(self, bends):
        pull = (self.weights * (self.stiffness[:, None] * bends)[:, None]).reshape(-1, 3)
        places = self.stencil.ravel()
        return np.stack([np.bincount(places, pull[:, axis], self.count) for axis in range(3)], 1)

    def diagonal(self):
        squares = (self.weights ** 2 * self.stiffness[:, None, None]).reshape(-1, 3)
        places = self.stencil.ravel()
        return np.stack([np.bincount(places, squares[:, axis], self.count) for axis in range(3)], 1)


class Curvature:
    """How the surface curves at each vertex, as a 3x3 matrix, evened out along the body's own lines.

    A shoulder or a crease curves tightly one way and hardly at all along its length. Averaging
    runs along the length, so the shape across it survives while lumps along it disappear.
    """

    def __init__(self, sheet, mesh, reach_in):
        self.sheet = sheet
        bends = sheet.bends(mesh.points)
        # Turn at each edge, positive where the body is round.
        turn = (bends * sheet.normal).sum(1) / np.maximum(sheet.size, 1e-6)
        ends, count = sheet.stencil[:, :2], len(mesh.points)
        area = np.bincount(mesh.faces.ravel(), np.repeat(lengths(face_normals(mesh.points, mesh.faces)) / 6, 3), count)
        per_edge = (turn * sheet.size)[:, None, None] * sheet.across[:, :, None] * sheet.across[:, None, :]
        total = np.zeros((count, 3, 3))
        for side in (0, 1):
            np.add.at(total, ends[:, side], .5 * per_edge)
        on_centre = sheet.mirrored
        flip = np.outer((-1, 1, 1), (-1, 1, 1))
        middle = np.zeros(count, bool)
        middle[ends[on_centre]] = True
        total[middle] = total[middle] + total[middle] * flip
        area[middle] *= 2
        self.values = total / np.maximum(area, .02)[:, None, None]
        normals = np.zeros((count, 3))
        for side in (0, 1):
            np.add.at(normals, ends[:, side], (sheet.size * sheet.reach)[:, None] * sheet.normal)
        normals[middle, 0] = 0
        self.normals = unit(normals)
        self.bends, before = bends, self.values.copy()
        self._even_out(mesh.points, reach_in, middle, flip)
        self.change = self.values - before

    def _even_out(self, points, reach_in, middle, flip):
        near = Neighbours(self.sheet, points)
        turned = carry_over(self.normals[near.source], self.normals[near.target])
        for step in range(steps_for(reach_in)):
            if step % 12 == 0:
                share = near.shares(self.ease(near))
            moved = np.einsum('eij,ejk,elk->eil', turned, self.values[near.source], turned, optimize=True)
            change = near.gather(share[:, None, None] * (moved - self.values[near.target])).reshape(-1, 3, 3)
            change[middle] = .5 * (change[middle] + change[middle] * flip)
            self.values += change

    def tightest(self):
        return np.abs(np.linalg.eigvalsh(self.values)).max(1)

    def ease(self, near):
        """How freely curvature may be averaged between neighbours: fully where the body is flat or
        evenly round, only lengthwise on a shoulder, and hardly at all across its foot."""
        size, axes = np.linalg.eigh(self.values)
        size = np.abs(size)
        order = size.argmax(1)
        rows = np.arange(len(size))
        steep, tightest = axes[rows, :, order], size[rows, order]
        other = np.sort(size, axis=1)[:, 1]
        lopsided = (tightest - other) / (tightest + other + FLAT_BEND)
        across = [lopsided[end] * (near.heading * steep[end]).sum(1) ** 2 for end in (near.source, near.target)]
        return np.exp(-SHOULDER_GUARD * np.maximum(*across))

    def wanted_bends(self):
        """The bends at each edge as they are, plus what evening out changed."""
        across, ends = self.sheet.across, self.sheet.stencil[:, :2]
        curve = .5 * sum(np.einsum('ei,eij,ej->e', across, self.change[ends[:, side]], across) for side in (0, 1))
        return self.bends + (curve * self.sheet.reach * self.sheet.size)[:, None] * self.sheet.normal


def carry_over(start, finish):
    """Rotations that take each start direction to its finish direction the short way."""
    axis = np.cross(start, finish)
    cosine = (start * finish).sum(1)
    skew = np.zeros((len(axis), 3, 3))
    skew[:, 0, 1], skew[:, 0, 2], skew[:, 1, 2] = -axis[:, 2], axis[:, 1], -axis[:, 0]
    skew -= skew.transpose(0, 2, 1)
    return np.eye(3) + skew + skew @ skew / np.maximum(1 + cosine, .05)[:, None, None]


def settle(sheet, start, held, target, hold, wanted_bends=0., rounds=1500):
    """The surface that bends least while staying near `target`, by conjugate gradients."""
    free = ~held[:, None]
    diagonal = sheet.diagonal() + hold[:, None]
    scale = np.where(free, 1 / np.maximum(diagonal, EPSILON), 0)
    values = start.copy()
    miss = free * (hold[:, None] * (target - values) + sheet.spread(wanted_bends - sheet.bends(values)))
    ready = scale * miss
    heading, size = ready.copy(), (miss * ready).sum(0)
    first = np.maximum(size, 1e-20)
    for _ in range(rounds):
        pull = free * (sheet.spread(sheet.bends(heading)) + hold[:, None] * heading)
        step = size / np.maximum((heading * pull).sum(0), 1e-30)
        values += step * heading
        miss -= step * pull
        ready = scale * miss
        size, last = (miss * ready).sum(0), size
        if (size < 1e-9 * first).all():
            break
        heading = ready + size / np.maximum(last, 1e-30) * heading
    return values


class Neighbours:
    """Averaging between vertices joined by a loose edge, at the same pace however far apart they are."""

    def __init__(self, sheet, points):
        a, b = sheet.stencil[:, :2].T
        self.source, self.target, self.count = np.concatenate([a, b]), np.concatenate([b, a]), len(points)
        heading = points[self.target] - points[self.source]
        self.size, self.heading = lengths(heading), unit(heading)
        self.weight = np.tile(sheet.reach, 2) / np.maximum(self.size, .05)

    def shares(self, ease=1.):
        """How much each neighbour counts in one step, which spreads by STEP_IN."""
        share = self.weight * ease
        total = np.maximum(np.bincount(self.target, share, self.count), EPSILON)
        spacing = np.bincount(self.target, share * self.size ** 2, self.count) / total
        pace = np.minimum(.5, STEP_IN ** 2 / np.maximum(spacing, 1e-3))
        return (share * (pace / total)[self.target])

    def gather(self, rows):
        return np.stack([np.bincount(self.target, column, self.count) for column in rows.reshape(len(rows), -1).T], 1)


def steps_for(reach_in):
    return int(np.ceil((reach_in / STEP_IN) ** 2 / 4))


def spread_out(neighbours, ease, values, known, held, reach_in):
    """Values known at some vertices, shared with the vertices around them."""
    share = neighbours.shares(ease)[:, None]
    rows = np.column_stack([np.where(known[:, None], values, 0), known.astype(float)])
    fixed = rows[held]
    for _ in range(steps_for(reach_in)):
        rows = rows + neighbours.gather(share * (rows[neighbours.source] - rows[neighbours.target]))
        rows[held] = fixed
    return rows[:, :3] / (rows[:, 3:] + 1e-3)


# --- shading --------------------------------------------------------------------------------

def shading_corners(mesh, sharp):
    """A shading vertex for every face corner: shared around a vertex as far as the sharp edges allow."""
    edges = Edges(mesh.faces, len(mesh.points))
    loose = edges.uses == 2
    loose[edges.find(mesh.fixed[sharp[mesh.fixed_curve]])] = False
    labels = np.arange(mesh.faces.size).reshape(-1, 3)
    first, second = edges.sides[loose].T
    links = []
    for end in (0, 1):
        vertex = edges.ends[loose, end]
        links.append(np.stack([labels[face, (mesh.faces[face] == vertex[:, None]).argmax(1)]
                               for face in (first, second)], 1))
    links, flat = np.vstack(links), labels.ravel()
    while True:
        low = flat[links].min(1)
        before = flat.copy()
        for side in (0, 1):
            np.minimum.at(flat, links[:, side], low)
        if (flat == before).all():
            break
    _, corners = np.unique(flat, return_inverse=True)
    return corners.reshape(-1, 3)


def shading_normals(points, faces, corners, on_centre, calm=2):
    """Normals weighted by corner angle, then averaged a little with their neighbours."""
    facing = unit(face_normals(points, faces))
    normals = np.zeros((corners.max() + 1, 3))
    for i in range(3):
        a, b, c = (points[faces[:, (i + k) % 3]] for k in range(3))
        angle = np.arccos(np.clip((unit(b - a) * unit(c - a)).sum(1), -1, 1))
        np.add.at(normals, corners[:, i], angle[:, None] * facing)
    middle = np.zeros(len(normals), bool)
    middle[corners.ravel()] = on_centre[faces.ravel()]
    normals = unit(normals * np.where(middle[:, None], (0, 1, 1), 1))
    for _ in range(calm):
        total = 4 * normals
        for i in range(3):
            for k in (1, 2):
                np.add.at(total, corners[:, i], .5 * normals[corners[:, (i + k) % 3]])
        normals = unit(total * np.where(middle[:, None], (0, 1, 1), 1))
    return normals


def fitted_normals(points, faces, corners, normals, on_centre):
    """Normals of the curved patch that fits best around each vertex, on its side of any sharp edge.

    Averaged face normals depend a little on how the triangles happen to lie, which shows in reflections.
    """
    count = len(normals)
    places = np.zeros((count, 3))
    places[corners.ravel()] = points[faces.ravel()]
    middle = np.zeros(count, bool)
    middle[corners.ravel()] = on_centre[faces.ravel()]
    # The other half of the car stands in as a mirror image, sharing the centre line.
    twin = np.where(middle, np.arange(count), np.arange(count) + count)
    places = np.vstack([places, places * (-1, 1, 1)])
    both = np.vstack([corners, twin[corners]])
    steps = np.unique(np.vstack([both[:, [i, k]] for i in range(3) for k in range(3)]), axis=0)
    first = np.searchsorted(steps[:, 0], np.arange(2 * count + 1))
    pairs = steps[steps[:, 0] < count]
    for _ in range(FIT_RINGS - 1):
        size = np.diff(first)[pairs[:, 1]]
        offsets = np.arange(size.sum()) - np.repeat(np.cumsum(size) - size, size)
        onward = steps[np.repeat(first[pairs[:, 1]], size) + offsets, 1]
        keys = np.unique(np.repeat(pairs[:, 0], size) * (2 * count) + onward)
        pairs = np.stack([keys // (2 * count), keys % (2 * count)], 1)
    centre, near = pairs.T
    side = np.where(np.abs(normals[:, 2:]) < .8, (0, 0, 1.), (1., 0, 0))
    across = unit(np.cross(normals, side))
    along = np.cross(normals, across)
    offset = places[near] - places[centre]
    size = lengths(offset)
    reach = np.zeros(count)
    np.maximum.at(reach, centre, size)
    u, v, w = ((offset * axis[centre]).sum(1) / np.maximum(reach[centre], EPSILON) for axis in (across, along, normals))
    weight = np.exp(-FIT_FOCUS * (size / np.maximum(reach[centre], EPSILON)) ** 2)
    terms = np.stack([np.ones(len(u)), u, v, u * u, u * v, v * v, u ** 3, u * u * v, u * v * v, v ** 3], 1)
    width = terms.shape[1]
    system = np.zeros((count, width, width))
    answer = np.zeros((count, width))
    np.add.at(system, centre, weight[:, None, None] * terms[:, :, None] * terms[:, None, :])
    np.add.at(answer, centre, (weight * w)[:, None] * terms)
    system += FIT_RIDGE * np.eye(width) * np.trace(system, axis1=1, axis2=2)[:, None, None]
    slope = np.linalg.solve(system, answer[:, :, None])[:, 1:3, 0]
    fitted = unit(normals - slope[:, :1] * across - slope[:, 1:] * along)
    fitted[middle, 0] = 0
    return unit(fitted)


# --- the whole job --------------------------------------------------------------------------

def tightness(mesh, sharp, curves):
    """How tightly the surface or a curve through each vertex turns, per inch."""
    corners = shading_corners(mesh, sharp)
    on_centre = np.abs(mesh.points[:, 0]) < CENTRE_IN
    normals = shading_normals(mesh.points, mesh.faces, corners, on_centre, calm=1)
    bend = np.zeros(len(mesh.points))
    for i in range(3):
        k = (i + 1) % 3
        angle = np.arccos(np.clip((normals[corners[:, i]] * normals[corners[:, k]]).sum(1), -1, 1))
        size = lengths(mesh.points[mesh.faces[:, i]] - mesh.points[mesh.faces[:, k]])
        for side in (i, k):
            np.maximum.at(bend, mesh.faces[:, side], angle / np.maximum(size, .1))
    curve_bend = curves.bend(mesh.fixed_curve, mesh.fixed_span.mean(1))
    for side in (0, 1):
        np.maximum.at(bend, mesh.fixed[:, side], curve_bend)
    return bend


def graded(mesh, wanted):
    """Lengths that grow gently away from the fine places."""
    edges = Edges(mesh.faces, len(mesh.points))
    a, b = edges.ends.T
    size = lengths(mesh.points[a] - mesh.points[b])
    wanted = wanted.copy()
    for _ in range(60):
        before = wanted.copy()
        np.minimum.at(wanted, a, before[b] + GRADING * size)
        np.minimum.at(wanted, b, before[a] + GRADING * size)
        if (wanted == before).all():
            break
    return wanted


class SmoothHalf:
    """One side of the car, smoothed when made.

    `tags` tells the panels and materials apart. `kept` edges always stay sharp; `seams` are edges
    that panels part at, sharp or not. `coarse` may lengthen the wanted edges where nobody looks.
    The first vertices of `points` are the original ones, in their old order.
    """

    def __init__(self, points, faces, tags, kept, seams, coarse):
        self._prepare(points, faces, tags, kept, seams)
        self._run(coarse)
        mesh = self.mesh
        self.points, self.faces, self.tags = mesh.points, mesh.faces, mesh.face_tags
        self.corners = shading_corners(mesh, self.sharp)
        on_centre = np.abs(mesh.points[:, 0]) < CENTRE_IN
        normals = shading_normals(mesh.points, mesh.faces, self.corners, on_centre)
        self.normals = fitted_normals(mesh.points, mesh.faces, self.corners, normals, on_centre)

    def path(self, start, finish):
        """The vertices along the original edge between two original vertices."""
        ends = self.curve_ends
        [curve] = np.flatnonzero((ends == sorted((start, finish))).all(1))
        between = np.flatnonzero(self.mesh.vertex_curve == curve)
        between = between[np.argsort(self.mesh.vertex_place[between])]
        line = [ends[curve, 0], *between, ends[curve, 1]]
        return line if line[0] == start else line[::-1]

    def _prepare(self, points, faces, tags, kept, seams):
        self.originals, self.on_centre = points, np.abs(points[:, 0]) < CENTRE_IN
        edges = Edges(faces, len(points))
        kept_edges = edges.uses != 2
        kept_edges[edges.find(kept)] = True
        middle = self.on_centre[edges.ends].all(1) & (edges.uses == 1)
        kept_edges[middle] = False
        turn = turns(points, faces, edges)
        open_edges = (edges.uses == 2) & ~kept_edges
        sharp = kept_edges | steep_runs(points, edges, turn, open_edges & (turn > SHARP_DEG), SHARP_RUN_DEG, 0)
        shoulders = steep_runs(points, edges, turn, open_edges & ~sharp & (turn > SHOULDER_DEG),
                               SHOULDER_RUN_DEG, SHOULDER_IN)
        fixed = sharp | middle | shoulders
        fixed[edges.find(seams)] = True
        self.sharp, self.middle = sharp[fixed], middle[fixed]
        self.curve_ends = ends = edges.ends[fixed]
        self.curves = Curves(ends, points, self.on_centre)
        self.mesh = Mesh(points.copy(), faces.copy(), tags, ends)
        size = lengths(points[edges.ends[:, 0]] - points[edges.ends[:, 1]])
        total = np.bincount(edges.ends.ravel(), np.repeat(size, 2), len(points))
        self.spacing = total / np.maximum(np.bincount(edges.ends.ravel(), minlength=len(points)), 1)

    def _curve_targets(self):
        """Where the vertices on curves belong, and which of them the surface may not move."""
        mesh = self.mesh
        target, held, seam = mesh.points.copy(), np.zeros(len(mesh.points), bool), np.zeros(len(mesh.points), bool)
        on_curve = np.flatnonzero(mesh.vertex_curve >= 0)
        on_curve = on_curve[~self.middle[mesh.vertex_curve[on_curve]]]
        target[on_curve] = self.curves.at(mesh.vertex_curve[on_curve], mesh.vertex_place[on_curve])
        target[:mesh.originals] = self.curves.points
        held[mesh.fixed[self.sharp[mesh.fixed_curve]]] = True
        seam[mesh.fixed[~self.sharp[mesh.fixed_curve] & ~self.middle[mesh.fixed_curve]]] = True
        return target, held, seam

    def _stretch(self):
        """A first surface over the original vertices, each pulling on its own."""
        mesh = self.mesh
        target, held, _ = self._curve_targets()
        hold = np.zeros(len(mesh.points))
        hold[:mesh.originals] = HOLD / np.maximum(self.spacing, .5) ** 2
        start = np.where(held[:, None], target, mesh.points)
        for _ in range(2):
            start = settle(Sheet(mesh, self.sharp), start, held, target, hold)
            start[self._centre(), 0] = 0
            mesh.points = start

    def _centre(self):
        return np.abs(self.mesh.points[:, 0]) < CENTRE_IN

    def _calm(self, reaches):
        """Even out the curvature, while the original vertices pull the surface back over a wide area.

        A pull on single points would leave a small bump at each of them.
        """
        mesh = self.mesh
        target, held, seam = self._curve_targets()
        known = held | seam
        known[:mesh.originals] = True
        for reach in reaches:
            sheet = Sheet(mesh, self.sharp)
            curvature = Curvature(sheet, mesh, reach)
            near = Neighbours(sheet, mesh.points)
            start = np.where(held[:, None], target, mesh.points)
            miss = target - start
            size = lengths(miss)
            miss *= np.maximum(0, 1 - SLACK_IN / np.maximum(size, EPSILON))[:, None]
            pull = spread_out(near, curvature.ease(near), miss, known, held, PULL_REACH_IN)
            area = np.bincount(mesh.faces.ravel(), np.repeat(lengths(face_normals(start, mesh.faces)) / 6, 3), len(start))
            calm = np.clip(CALM_TURN / np.maximum(curvature.tightest(), 1e-6), LEAST_CALM_IN, CALM_IN)
            for _ in range(2):
                np.minimum.at(calm, near.target, calm[near.source])
            firm = np.where(held, EDGE_CALM_IN, calm)
            start = settle(sheet, start, np.zeros(len(held), bool), start + pull, (2 * np.pi / firm) ** 4 * area,
                           curvature.wanted_bends())
            start[self._centre(), 0] = 0
            mesh.points = start

    def _run(self, coarse):
        wide = lambda mesh, carry: np.full(len(mesh.points), FIRST_LONGEST_IN)  # noqa: E731
        refine(self.mesh, wide)
        self._stretch()
        self._calm(ROUNDS_IN[0])
        for reaches in ROUNDS_IN[1:]:
            bend = tightness(self.mesh, self.sharp, self.curves)
            bend = np.maximum(bend, 1e-6)
            wanted = np.minimum(np.sqrt(8 * CHORD_ERROR_IN / bend), TURN_PER_EDGE / bend)
            wanted = np.clip(wanted, SHORTEST_IN, LONGEST_IN)
            wanted = graded(self.mesh, coarse(self.mesh.points, wanted))
            refine(self.mesh, lambda mesh, carry: carry[0], [wanted])
            self._calm(reaches)
