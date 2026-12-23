"""Create a Rocket Bunny / Pandem V1 inspired ducktail for the NA: a tall concave spoiler riveted over the lid's rear edge.

blender -b --python-exit-code 1 --python scripts/build-pandem-ducktail.py -- build/pandem-ducktail

It is measured from the sellers' photos of one car, with cameras fitted to the lamps, the plate's
recess and the door gaps. The skin rises from the lid to a nearly straight edge, its flat ends stand
on the quarter panels just above the lamps, and the rear face is a panel sunk inside a border. It
covers the third brake light, as the real one does.
"""
import sys
from pathlib import Path

import numpy as np
from mathutils import Vector
from mathutils.geometry import tessellate_polygon

sys.path.insert(0, str(Path(__file__).resolve().parent))
from kit_panels import add_mesh, build_kit, reference, smoothstep  # noqa: E402
from nose_panels import eased  # noqa: E402
from riveted_panels import bolts, rounded_corners, steel, swept_skin  # noqa: E402
from wing_parts import SHELL, deck_height  # noqa: E402

# Distance from the centreline, then the front edge's y, and the upper edge's y and z.
STATIONS = [(0, 3.1, -6.1, 8.68), (7, 3.05, -5.95, 8.68), (14, 2.9, -5.45, 8.64), (18.5, 2.65, -4.8, 8.6), (22.3, 2.35, -4.2, 8.56)]
# The ends lean out towards the bottom: distance from the centreline at the upper edge, and its gain per inch of drop.
END_X, END_LEAN = 21.45, .14
# The rise is a hollow curve: the power of its climb.
CLIMB = 1.5
EDGE_THICKNESS, TOP_POINTS = .2, 20
# Where the sunk panel ends above the riveted flange, and the flange's lower edge, clear of the lamps.
FOLD_Z, FLANGE = 4.55, [(0, 2.78), (13.0, 2.78), (15.6, 3.3), (17, 3.45), (21, 3.45), (23, 3.3)]
SHEET = .12
# The rear skin bends less than the body does, so its ends stand clear: distance from the centreline, then its y at the
# fold and at the flange's edge.
REAR = [(0, -4.3, -4.3), (7, -4.2, -4.2), (14, -3.55, -3.4), (18.5, -2.75, -2.3), (22.3, -2.05, -1.35)]
# The border round the sunk panel: its width at the upper edge and at the ends, its step and how deep the panel lies.
BORDER, END_BORDER, STEP, SUNK = .32, 1.15, .2, .2
PANEL_POINTS, FLANGE_POINTS = 20, 7
FRONT_STEP, UNDERSIDE_SINK = .06, .35
END_RADIUS = .06
BOLT_X, BOLT_LIFT = (0, 6.95, 13.9, 19.2), .36
REAR_PROBE_Y, ROWS = -30, 76


class Ducktail:
    def __init__(self):
        self.deck, self.body = deck_height(), reference([SHELL])
        table = np.array(STATIONS)
        at = np.concatenate([-table[:0:-1, 0], table[:, 0]])
        self.front, self.edge_y, self.edge_z = (eased(at, np.concatenate([column[:0:-1], column]), .9) for column in table[:, 1:].T)
        rows = np.array(FLANGE)
        self.floor = eased(rows[:, 0], rows[:, 1], .35)
        self.body_rear = self.smoothed_rear()
        table = np.array(REAR)
        self.fold_y, self.floor_y = (eased(at, np.concatenate([column[:0:-1], column]), .9) for column in table[:, 1:].T)
        # The gaps beside the lid are smoothed over, or the front edge would dip at them.
        across = np.linspace(-23, 23, 185)
        fronts = np.array([[self.deck(x, float(self.front(x)) - back) for x in across] for back in (0, 1)])
        self.start, self.falling = eased(across, fronts[0] + FRONT_STEP, .8), eased(across, fronts[0] - fronts[1], .8)

    def smoothed_rear(self):
        """The y of the lid's rear face at (x, z), bridged over the brake light and the gaps beside the lid."""
        across, heights = np.arange(0, 23.01, .5), np.arange(2.6, 5.01, .3)
        depth = np.array([[self.rear_hit(x, z) for z in heights] for x in across])
        # The brake light's lens stands in a hollow, so the face is read below and beside it.
        fits = [np.polyfit(np.concatenate([-across, across]), np.concatenate([row, row]), 8) for row in depth.T]
        return lambda x, z: np.interp(z, heights, [np.polyval(fit, x) for fit in fits])

    def rear(self, x, z):
        """The outside of the fold and flange: on the body in the middle, clear of it at the ends."""
        floor = float(self.floor(abs(x)))
        clear = np.interp(z, (floor, FOLD_Z), (self.floor_y(x), self.fold_y(x)))
        resting = self.body_rear(x, z) - SHEET
        return -.15 * np.logaddexp(-clear / .15, -resting / .15)

    def rear_hit(self, x, z):
        hits = [self.body.ray_cast(Vector((x + step, REAR_PROBE_Y, z)), Vector((0, 1, 0)), 60)[0] for step in (-.35, 0, .35)]
        return min(hit.y for hit in hits if hit)

    def section(self, x):
        """(y, z) round the skin: up the deck side, over the edge, down the rear face and flange, then back inside the body."""
        front, edge_y, edge_z = float(self.front(x)), float(self.edge_y(x)), float(self.edge_z(x))
        share = np.linspace(0, 1, TOP_POINTS)
        start = float(self.start(x))
        # The climb starts along the lid's own slope, so the front edge shows no hollow.
        slope = float(self.falling(x)) * (front - edge_y)
        climb = np.column_stack([front + (edge_y - front) * share, start - slope * share + (edge_z - start + slope) * share ** CLIMB])
        floor = float(self.floor(abs(x)))
        flange_z = np.linspace(FOLD_Z, floor, FLANGE_POINTS)
        flange = np.column_stack([[self.rear(x, z) for z in flange_z], flange_z])
        lip = np.array((edge_y + .07, edge_z - EDGE_THICKNESS))
        rim = rounded_corners([climb[-2], climb[-1], lip, lip + (flange[0] - lip) * .5], [.06, .05], [4, 4])[1:-1]
        return climb[:-1], rim, self.panel(x, lip, flange[0]), flange[1:], self.underside(x, front, start, flange[-1])

    def panel(self, x, lip, fold):
        """The rear face from the edge to the fold, sunk inside its border."""
        length = np.linalg.norm(fold - lip)
        marks = [0, BORDER - STEP / 2, BORDER, BORDER + STEP / 2, length - STEP * 1.4, length - STEP * .7, length]
        along = np.sort(np.concatenate([marks[1:], np.linspace(BORDER + STEP, length - STEP * 1.8, PANEL_POINTS)]))
        inwards = np.array([lip[1] - fold[1], fold[0] - lip[0]]) / length
        depth = smoothstep((along - BORDER + STEP / 2) / STEP) * smoothstep((length - along) / (STEP * 1.4))
        depth *= smoothstep((self.half_width(FOLD_Z) - END_BORDER - abs(x)) / STEP)
        return lip + (fold - lip) * (along / length)[:, None] + inwards * (SUNK * depth)[:, None]

    def underside(self, x, front, start, foot):
        root = max(self.body_rear(x, foot[1]) + .5, foot[0] + .7)
        behind = np.linspace(root, front, 6)
        inside = np.column_stack([behind, [min(self.deck(x, y), start) - UNDERSIDE_SINK for y in behind]])
        return np.vstack([(foot[0] + .1, foot[1]), (root, foot[1] + .1), inside])

    @staticmethod
    def half_width(z):
        return END_X + (STATIONS[0][3] - z) * END_LEAN

    def ring(self, share):
        """A closed ring at a share of the way from the middle to the end, leaning with the end."""
        section = np.vstack(self.section(share * self.half_width(5.5)))
        return np.column_stack([share * self.half_width(section[:, 1]), section])


def end_cap(name, collection, ring, material):
    """The flat end inside a ring."""
    flat = np.cross(ring[TOP_POINTS] - ring[0], ring[-8] - ring[0])
    flat *= np.sign(flat[0] * ring[0, 0]) / np.linalg.norm(flat)
    triangles = tessellate_polygon([[Vector(point) for point in ring]])
    corners = ring[list(triangles[0])]
    if np.cross(corners[1] - corners[0], corners[2] - corners[0]) @ flat < 0:
        triangles = [triangle[::-1] for triangle in triangles]
    add_mesh(name, collection, ring, np.tile(flat, (len(ring), 1)), triangles, material)


def border_rows():
    """Shares of the half width: even, with extra rows where the sunk panel steps up to the end border."""
    width = Ducktail.half_width(5.5)
    step = Ducktail.half_width(FOLD_Z) - END_BORDER
    even = np.linspace(0, width, ROWS)
    even = even[np.abs(even - (step - STEP / 2)) > STEP * .9]
    return np.sort(np.concatenate([even, step - STEP * np.linspace(0, 1, 7)])) / width


def ducktail(collection, materials):
    shape = Ducktail()
    half = [shape.ring(share) for share in border_rows()]
    last = half[-1]
    # A small round runs the skin into the flat ends.
    middle = last.mean(axis=0)
    for turn in np.radians([30, 60, 90]):
        shrink = END_RADIUS * (1 - np.cos(turn)) / np.maximum(np.linalg.norm(last - middle, axis=1, keepdims=True), 1)
        half.append(last + (middle - last) * shrink * (0, 1, 1) + (END_RADIUS * np.sin(turn), 0, 0))
    half = np.array(half)
    grid = np.concatenate([half[:0:-1] * (-1, 1, 1), half])
    closed = np.concatenate([grid, grid[:, :1]], axis=1)
    swept_skin(collection.name + '_Skin', collection, closed, (0, -1, 0), materials['paint'])
    for side, letter in ((1, 'R'), (-1, 'L')):
        end_cap(f'{collection.name}_End{letter}', collection, half[-1] * (side, 1, 1), materials['paint'])
    seats = []
    for x in sorted({side * place for place in BOLT_X for side in (-1, 1)}):
        z = float(shape.floor(abs(x))) + BOLT_LIFT
        slope = (shape.rear(x + .2, z) - shape.rear(x - .2, z)) / .4, (shape.rear(x, z + .2) - shape.rear(x, z - .2)) / .4
        normal = np.array([slope[0], -1, slope[1]])
        seats.append((np.array([x, shape.rear(x, z), z]), normal / np.linalg.norm(normal)))
    bolts(collection.name + '_Bolts', collection, seats, steel())


build_kit({('PandemV1Ducktail', 'wing'): ducktail}, 'pandem-v1-ducktail', 'Pandem V1 Inspired', 'scripts/build-pandem-ducktail.py')
