"""Create the Mazda "large tupperware" inspired kit for the NB: front air dam, side sills and rear spats.

blender -b --python-exit-code 1 --python scripts/build-mazdaspeed-nb2.py -- public

This is Mazda's own 2001-2005 appearance kit, also sold in replica as a Mazdaspeed kit. The front
goes over the lower half of the NB2's stock bumper; the sills and spats suit both NBs. Heights and
outlines were read from photos with each camera fitted to the car's lamps and seams. Lengths are
the model's inches: X spans the car, +Y is forward, Z is up.
"""
import math
import sys
from pathlib import Path

import bmesh
import bpy
import numpy as np
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from crease_panels import smooth_table  # noqa: E402
from kit_panels import (  # noqa: E402
    ROOT, Edge, add_mesh, bumper_plan, clone_stock, fresh_collection, gaussian_smooth, kit_materials, load_exporter, panel,
    reference, rolled_edge, rounded_loop, smoothstep, station_at, surface_frame,
)
from nb_addons import (  # noqa: E402
    ARCH_LAP, FRONT_DOOR_LINE, REAR_DOOR_LINE, SEAT, SKIRT_EDGE, SKIRT_RETURN, SKIRT_SPACING, body_side, close_skirt_ends,
    drop_faces, lift, relaxed, skirt_underside,
)
from nb_half_spoiler import EDGE, EDGE_RETURN, MOUTH_RETURN, HalfSpoiler, floor_sheet, shell  # noqa: E402
from nb_panels import NB_SHELL, SHARED_MATERIALS, STOCK_SLOTS, bumper_arch, import_part, side_arches  # noqa: E402
from nose_panels import dark_hole, eased, rolled_rim  # noqa: E402

VALUE = 'mazdaspeed-nb2'

# Front air dam ------------------------------------------------------------------------------

# The fog light holes as seen from the front, (x, z), and the ring they narrow to around the stock lamp.
FOG_HOLE = [(26.75, -15.3), (26.4, -14.2), (25.3, -13.5), (23.7, -13.3), (22.0, -13.75), (20.75, -14.9), (20.0, -16.4), (19.75, -17.5),
            (20.4, -18.05), (22.3, -18.1), (24.4, -17.8), (26.0, -16.85)]
LAMP_CENTRE, LAMP_RADIUS = np.array([23.35, 143.2, -14.95]), 2.02
WELL_RINGS = 9
# The slot below each fold.
SLOT = [(16.3, -20.85), (19.5, -20.6), (22.7, -20.36), (23.3, -20.7), (23.0, -21.18), (19.5, -21.38), (16.6, -21.5), (15.9, -21.2)]
SLOT_DEPTH, SLOT_PAINTED = 1.6, .3
# Sheet points either side of the fold.
FOLD_ROWS = (-.6, -.42, -.28, -.17, -.08, 0, .08, .17, .28, .42, .6)
# Stock paint below these heights, beside and under the mouth, lies wholly under the air dam.
HIDDEN_X, HIDDEN_BESIDE_Z, HIDDEN_UNDER_Z = 18.4, -12.95, -19.1

# Side sills ---------------------------------------------------------------------------------

# (y, z) of the rear end's upper edge, from the arch down to the door's shut line.
SILL_REAR_TOP = [(43.4, -10.85), (45.6, -11.2), (47.3, -11.95), (48.6, -13.1), (49.8, -14.1)]
SILL_REAR_TOP_Z, SILL_FRONT_TOP_Z = -10.7, -12.6
# The same edge as the shape sees it, all the way along.
SILL_TOP = [(34, -10.7), (43.4, -10.85), (45.6, -11.2), (47.3, -11.95), (49.8, -14.1), (53.3, -15.85), (57.5, -17.0), (62, -17.24),
            (90, -17.24), (92.6, -16.6), (93.6, -15), (94.6, -12.7), (110, -12.6)]
SILL_BOTTOM = [(34, -21.45), (50, -21.6), (72, -21.7), (95, -21.7), (110, -21.5)]
# Where the sill is fullest, and how far it stands out there.
SILL_CREST_Z = [(34, -19.8), (46, -19.5), (58, -18.95), (86, -18.95), (98, -19.5), (110, -19.8)]
SILL_REACH = [(34, 1.65), (46, 1.45), (58, 1.3), (86, 1.3), (98, 1.4), (110, 1.6)]
# The ends are hollow above their foot; the sill between them is rounded, over these distances.
SILL_ROUND_FROM, SILL_ROUND_TO = (46, 58), (87, 97)
SILL_TUCK = .075
# The body side is only traced up to here, and leans out this much per inch above it.
BODY_TOP_Z, BODY_LEAN = -11.9, .17

# Rear spats ---------------------------------------------------------------------------------

SPAT_PLAN_Z = -9.5
SPAT_SPACING, SPAT_EDGE, SPAT_RETURN = (.36, .22), Edge(radius=.09, clearance=.12), 2.4
# (y, z) of the upper edge, from the tip beside the tailpipe forward to the arch, and of the lower edge.
SPAT_TOP = [(-3.0, -15.35), (-2.2, -14.8), (-.6, -14.3), (2.0, -13.8), (5.0, -13.25), (7.4, -12.65), (9.2, -11.6), (10.6, -10.4),
            (11.8, -9.65), (13.0, -9.3), (16, -9.15)]
SPAT_BOTTOM = [(-3.0, -15.7), (-2.2, -16.35), (-.4, -17.0), (2.0, -17.8), (5.0, -18.9), (8.0, -20.2), (10, -20.9), (13, -21.2), (16, -21.25)]
SPAT_ARCH_Z = (-20.5, -9.3)
# The ridge at half height, by y, and how far the spat stands out there.
SPAT_RIDGE_Z = [(-4, -16.3), (0, -15.3), (4, -14.75), (8, -14.45), (16, -14.35)]
SPAT_REACH = [(-4, .3), (0, .65), (4, 1.0), (8, 1.25), (16, 1.35)]
SPAT_TUCK = .05
RIDGE_SOFTNESS = .1


def open_nb2_scene(public=ROOT / 'public'):
    """Like open_nb_scene in nb_panels, with the NB2's own front bumper."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    import_part(public / 'nb_render.glb', NB_SHELL)
    for slot in STOCK_SLOTS:
        car = 'nb2' if slot == 'bumper-front' else 'nb'
        import_part(public / f'body/{car}/{slot}/stock.glb', 'Stock • ' + slot)
    with bpy.data.libraries.load(str(ROOT / 'models/na/na-body-customization.blend')) as (_, target):
        target.materials = [name for name in SHARED_MATERIALS if name not in bpy.data.materials]
    return kit_materials()


def softly_least(a, b, softness):
    return -softness * np.logaddexp(-a / softness, -b / softness)


def softly_most(a, b, softness):
    return softness * np.logaddexp(a / softness, b / softness)


class AirDam(HalfSpoiler):
    """See HalfSpoiler. The face below the seam comes from a few curves by distance from the middle."""
    SEAM = [(0, -12.45), (17.6, -12.5), (20, -12.4), (24, -12.35), (28, -12.4), (32, -12.6)]
    BOTTOM = [(0, -21.45), (9.5, -21.5), (11.5, -21.65), (13.6, -22.05), (15.5, -22.2), (24, -22.25), (29, -22.15), (32, -22.0)]
    MOUTH = [(17.75, -12.5), (17.6, -13.3), (17.05, -14.5), (16.1, -15.8), (14.7, -17.0), (12.8, -17.8), (10, -18.2), (6, -18.4), (0, -18.45)]
    RIDGE = [(18.75, -12.0), (18.65, -13.5), (18.15, -15.0), (17.3, -16.7), (16.1, -18.3), (14.2, -19.4), (11, -19.95), (6, -20.15), (0, -20.2)]
    SHELF_DEPTH = [(0, 3.0), (8, 2.9), (11, 2.6), (13.5, 2.1), (15.5, 1.5), (17, .95), (18, .6)]
    SHELF_ROUND = .07
    SEAT, SEAT_BLEND = .13, 2.6
    # How far the plain face stands outside the stock bumper's widest line, and the fold below it.
    FACE = [(0, -.35), (13, -.45), (17, -.7), (21, -.72), (26, -.6), (30, -.5), (32, -.45)]
    FOLD_OUT = [(0, -.35), (12, -.25), (18, .0), (22, .12), (26, .05), (29, -.2), (31, -.45), (32, -.5)]
    FOLD_Z = [(0, -20.2), (12, -20.15), (17, -19.95), (21, -19.65), (25, -19.2), (28.5, -18.75), (32, -18.4)]
    FOLD_REACH, FOLD_TUCK, FOLD_SOFTNESS = 2.7, .2, .06

    # The base class's own table goes unused.
    STATIONS, HEIGHTS, OFFSETS = (0, 40), (-12, -22), ((0, 0), (0, 0))

    def __init__(self):
        super().__init__()
        self.plain, self.fold_out, self.fold_z = (self.by_station(rows, 1.6) for rows in (self.FACE, self.FOLD_OUT, self.FOLD_Z))

    def face(self, s, z):
        above = z - self.fold_z(s)
        flare = np.clip(1 - above / self.FOLD_REACH, 0, 1.4) ** 2.2
        over = self.plain(s) + (self.fold_out(s) - self.plain(s)) * flare
        # Where the fold dies out it leaves no corner behind.
        under = self.fold_out(s) + self.FOLD_TUCK * above
        return softly_least(over, under, self.FOLD_SOFTNESS)

    def offset(self, s, z):
        x = np.abs(self.plan(s)[0][:, 0])
        own = np.clip((self.seam(s) - z) / self.SEAT_BLEND, 0, 1)
        own = own ** 3 * (own * (own * 6 - 15) + 10)
        offset = (self.seat(np.abs(s)) + self.SEAT) * (1 - own) + self.face(s, z) * own
        near = x < 21
        at = self.plan(s)[0][near, 0], z[near]
        to_mouth, to_ridge = self.mouth.distance(*at), self.ridge.distance(*at)
        share = np.where(self.ridge.under(*at), 1 + to_ridge / 1.3, to_mouth / np.maximum(to_mouth + to_ridge, 1e-9))
        share = np.where(self.mouth.under(*at), share, -to_mouth / 1.3)
        # A hollow dish from the ridge in to the mouth, steepest at its inner edge.
        fall = 1 - share + self.SHELF_ROUND * np.logaddexp(0, (share - 1) / self.SHELF_ROUND)
        offset[near] -= self.shelf(x[near]) * np.maximum(fall, 0) ** 1.7
        return offset

    def rows(self):
        stations = np.arange(0, self.reach, .22)
        fold = [np.stack([stations, self.fold_z(stations) + step], axis=1) for step in FOLD_ROWS]
        half = np.vstack(fold)
        return np.vstack([super().rows(), half, half[half[:, 0] > 0] * (-1, 1)])

    def build(self, collection, holes, materials):
        """The skin over the stock bumper, whose paint makes way for it, closed underneath."""
        clone_stock('bumper-front', collection)
        drop_covered_paint(collection)
        outline = self.outline()
        _, normals, _, _ = surface_frame(self.surface, outline)
        inward = -normals * (1, 1, 0)
        at_mouth = (np.abs(self.surface(*outline.T)[:, 0]) < self.MOUTH[0][0] + .1) & (outline[:, 1] > -19)
        inward[at_mouth] = (0, -1, 0)
        inward /= np.linalg.norm(inward, axis=1, keepdims=True)
        shell(collection.name + '_AirDam', collection, self.surface, outline, holes, self.rows(), inward,
              np.where(at_mouth, MOUTH_RETURN, EDGE_RETURN), materials['paint'])
        floor_sheet(collection, self.surface, outline, materials['backing'])


def drop_covered_paint(collection):
    """Remove the stock paint under the air dam, leaving the lamps and the mouth's duct."""
    covered = lambda corner: (abs(corner.x) > HIDDEN_X and corner.z < HIDDEN_BESIDE_Z) or corner.z < HIDDEN_UNDER_Z  # noqa: E731
    for obj in collection.objects:
        mesh = bmesh.new()
        mesh.from_mesh(obj.data)
        doomed = [face for face in mesh.faces
                  if obj.data.materials[face.material_index].name.startswith('Miata_Paint_') and all(covered(vertex.co) for vertex in face.verts)]
        bmesh.ops.delete(mesh, geom=doomed, context='FACES')
        mesh.to_mesh(obj.data)
        mesh.free()


def fog_well(collection, skin, loop, side, materials):
    """The painted hollow from a fog light's hole in to the ring around the stock lamp."""
    rim = rolled_rim(skin.surface, loop, EDGE)
    centre = LAMP_CENTRE * (side, 1, 1)
    turn = np.arctan2(rim[:, 2] - rim[:, 2].mean(), rim[:, 0] - rim[:, 0].mean())
    ring = centre + LAMP_RADIUS * np.stack([np.cos(turn), 0 * turn, np.sin(turn)], axis=1)
    rings = []
    for share in np.linspace(0, 1, WELL_RINGS):
        # Straight in from the rim at first, then in towards the lamp.
        across, depth = share ** 1.5, math.sin(share * math.pi / 2)
        rings.append(np.stack([rim[:, 0] + (ring[:, 0] - rim[:, 0]) * across, rim[:, 1] + (ring[:, 1] - rim[:, 1]) * depth,
                               rim[:, 2] + (ring[:, 2] - rim[:, 2]) * across], axis=1))
    grid = np.array(rings)
    around = np.roll(grid, -1, axis=1) - np.roll(grid, 1, axis=1)
    normals = np.cross(around, np.gradient(grid, axis=0))
    normals /= np.maximum(np.linalg.norm(normals, axis=2, keepdims=True), 1e-9)
    count = len(rim)
    faces = [(i * count + j, i * count + (j + 1) % count, (i + 1) * count + (j + 1) % count, (i + 1) * count + j)
             for i in range(WELL_RINGS - 1) for j in range(count)]
    # Seen from inside the hollow.
    if np.sum(normals * (centre + (0, 2, 0) - grid)) < 0:
        normals = -normals
    a, b, c = grid.reshape(-1, 3)[list(faces[0][:3])]
    if np.dot(np.cross(b - a, c - a), normals.reshape(-1, 3)[faces[0][0]]) < 0:
        faces = [face[::-1] for face in faces]
    add_mesh(f"{collection.name}_FogWell{'R' if side > 0 else 'L'}", collection, grid.reshape(-1, 3), normals.reshape(-1, 3), faces, materials['paint'])


def air_dam(collection, materials):
    skin = AirDam()
    fogs = {side: skin.in_sheet(FOG_HOLE, side, .6) for side in (1, -1)}
    slots = {side: skin.in_sheet(SLOT, side, .18) for side in (1, -1)}
    skin.build(collection, [*fogs.values(), *slots.values()], materials)
    for side, loop in fogs.items():
        fog_well(collection, skin, loop, side, materials)
    for side, loop in slots.items():
        dark_hole('SlotR' if side > 0 else 'SlotL', collection, rolled_rim(skin.surface, loop, EDGE), skin.behind(SLOT_DEPTH), loop, SLOT_PAINTED, materials)


def sill_outline(arches, bottom_z):
    """Like skirt_outline in nb_addons, with the taller rear end these sills have."""
    zs, rear, front = arches
    inset = SKIRT_EDGE.radius
    low = [float(bottom_z(edge[0])) + inset for edge in (rear, front)]
    forward = [(float(np.interp(z, zs, front)) + ARCH_LAP - inset, z) for z in np.linspace(low[1], SILL_FRONT_TOP_Z - inset, 25)]
    backward = [(float(np.interp(z, zs, rear)) - ARCH_LAP + inset, z) for z in np.linspace(SILL_REAR_TOP_Z - inset, low[0], 28)]
    front_line = [(y + inset * .9, z - inset * .5) for y, z in FRONT_DOOR_LINE]
    rear_line = [(y - inset * .9, z - inset * .5) for y, z in [*(point for point in REAR_DOOR_LINE if point[1] < -14.3), *SILL_REAR_TOP[::-1]]]
    ys = np.linspace(backward[-1][0], forward[0][0], 90)[1:-1]
    return rounded_loop([*((y, float(bottom_z(y)) + inset) for y in ys), *forward, *front_line, *rear_line, *backward], .12)


def sills(collection, materials):
    arches = np.array(side_arches(np.arange(-19, -8.9, .5))).T
    arches[1:] = [gaussian_smooth(edge, 1.5, False) for edge in arches[1:]]
    body = body_side(arches)
    along = lambda rows, softness: (lambda curve: lambda y: curve(y)[..., 0])(relaxed(rows, .1, softness))  # noqa: E731
    top, bottom, crest, reach = along(SILL_TOP, 1.3), along(SILL_BOTTOM, 3), along(SILL_CREST_Z, 3), along(SILL_REACH, 3)

    def drawn(y, z):
        share = np.clip((top(y) - z) / (top(y) - crest(y)), 0, 1)
        rounded = smoothstep((y - SILL_ROUND_FROM[0]) / np.ptp(SILL_ROUND_FROM)) * (1 - smoothstep((y - SILL_ROUND_TO[0]) / np.ptp(SILL_ROUND_TO)))
        # Both reach the crest level, so no line shows along it.
        hollow = share ** 2.2 * (3.2 - 2.2 * share)
        swell = hollow * (1 - rounded) + np.sin(share * math.pi / 2) * rounded
        tuck = SILL_TUCK * np.maximum(crest(y) - z, 0) ** 2
        lean = BODY_LEAN * np.maximum(z - BODY_TOP_Z, 0)
        return body(y, z) + lean + SEAT + reach(y) * swell - tuck

    # Run through a spline, or the body's traced grid would show as bands in the reflections.
    ys, zs = np.arange(30, 115, .4), np.arange(-23, -9, .15)
    shape = smooth_table(ys, zs, [drawn(np.full_like(zs, y), zs) for y in ys], (1.0, .5))
    outline = sill_outline(arches, bottom)
    right = lambda y, z: np.stack([shape(y, z), y, z], axis=1)  # noqa: E731
    left = lambda y, z: np.stack([-shape(-y, z), -y, z], axis=1)  # noqa: E731
    for letter, surface, loop in (('R', right, outline), ('L', left, (outline * (-1, 1))[::-1])):
        panel(f'{collection.name}_Sill{letter}', collection, surface, loop, [], materials['paint'], SKIRT_RETURN, spacing=SKIRT_SPACING, edge=SKIRT_EDGE)
    for side in (1, -1):
        skirt_underside(collection, side, shape, bottom, arches, materials['backing'])
        close_skirt_ends(collection, side, shape, bottom, arches, materials['paint'])


class StockRear:
    """How far the stock rear bumper lies outside the plan curve, as a smooth offset(station, z)."""
    STEP_S, STEP_Z, HEIGHTS, MISS = .25, .25, (-21.5, -8.5), -6.0

    def __init__(self, plan, reach):
        stock = reference(['Stock • bumper-rear'])
        self.heights = np.arange(*self.HEIGHTS, self.STEP_Z)
        table = []
        for s in np.arange(0, reach, self.STEP_S):
            point, normal = plan(s)
            outward = Vector((normal[0], normal[1], 0))
            row = []
            for z in self.heights:
                origin = Vector((point[0], point[1], z)) + outward * 5
                hit, *_ = stock.ray_cast(origin, -outward, 5 - self.MISS)
                row.append(self.MISS if hit is None else 5 - (hit - origin).length)
            table.append(row)
        table = np.array(table)
        # Past the arch the last solid column carries on.
        for i in range(1, len(table)):
            lost = (table[i] <= self.MISS) & (table[i - 1] > self.MISS)
            table[i, lost] = table[i - 1, lost]
        self.table = gaussian_smooth(gaussian_smooth(table, 2.4, False).T, 1.6, False).T

    def __call__(self, s, z):
        row = np.clip(np.abs(s) / self.STEP_S, 0, len(self.table) - 1.001)
        column = np.clip((z - self.heights[0]) / self.STEP_Z, 0, len(self.heights) - 1.001)
        i, j = row.astype(int), column.astype(int)
        a, b, t = row - i, column - j, self.table
        return (1 - a) * (1 - b) * t[i, j] + a * (1 - b) * t[i + 1, j] + (1 - a) * b * t[i, j + 1] + a * b * t[i + 1, j + 1]


def spats(collection, materials):
    clone_stock('bumper-rear', collection)
    drop_faces(collection, lambda corner: corner.y > 9.5 and corner.z < -15.6)
    plan = bumper_plan('bumper-rear', SPAT_PLAN_Z, -1, 12.5)
    at = lambda y: station_at(plan, 1, y)  # noqa: E731
    stock = StockRear(plan, at(12.0))
    curve = lambda rows, softness: eased([at(y) for y, _ in rows], [value for _, value in rows], softness)  # noqa: E731
    top, ridge, reach = curve(SPAT_TOP, .5), curve(SPAT_RIDGE_Z, 1.2), curve(SPAT_REACH, 1.2)

    def offset(s, z):
        s = np.abs(s)
        seat = stock(s, top(s)) + SEAT
        height = np.maximum(top(s) - ridge(s), .5)
        rise = np.clip((top(s) - z) / height, 0, 1.6) ** 2
        over = seat + reach(s) * rise
        under = seat + reach(s) - SPAT_TUCK * np.maximum(ridge(s) - z, -1)
        # It never sinks into the bumper behind it.
        return softly_most(softly_least(over, under, RIDGE_SOFTNESS), stock(s, z) + SEAT * .8, .05)

    arch_z, arch_y = np.array(bumper_arch('bumper-rear', np.arange(-18, -7.9, .5))).T
    arch_y = gaussian_smooth(arch_y, 1.5, False) + ARCH_LAP - SPAT_EDGE.radius

    def surface(s, z):
        return lift(plan, s, offset(s, z), z, 1)

    def arch_station(z):
        # Where the spat itself, not the plan curve, reaches the arch.
        stations = np.linspace(at(6), at(13) + 3, 900)
        return float(stations[np.argmin(np.abs(surface(stations, np.full_like(stations, z))[:, 1] - np.interp(z, arch_z, arch_y)))])
    ends = [(arch_station(z), z) for z in np.linspace(*SPAT_ARCH_Z, 36)]
    upper = [(at(y), z) for y, z in SPAT_TOP if y < 12.5]
    lower = [(at(y), z) for y, z in SPAT_BOTTOM if y < 11.5]
    outline = rounded_loop([*lower, *ends, *upper[::-1]], .16, .2)
    for letter, loop in (('R', outline), ('L', (outline * (-1, 1))[::-1])):
        panel(f'{collection.name}_Spat{letter}', collection, surface, loop, [], materials['paint'], SPAT_RETURN, 0, SPAT_SPACING, SPAT_EDGE)


KIT = {
    ('MazdaspeedNb2Front', 'nb2/bumper-front'): air_dam,
    ('MazdaspeedNb2Sills', 'nb/skirts'): sills,
    ('MazdaspeedNb2Rear', 'nb/bumper-rear'): spats,
}


def main():
    output = Path(sys.argv[sys.argv.index('--') + 1]).resolve()
    materials = open_nb2_scene()
    export_collection = load_exporter()
    for (name, folder), build in KIT.items():
        collection = fresh_collection(name)
        build(collection, materials)
        export_collection(collection, output / f'body/{folder}/{VALUE}.glb')


main()
