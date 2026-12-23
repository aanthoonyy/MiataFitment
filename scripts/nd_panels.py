"""Shared tools for bolt-on ND parts, drawn over the stock panels without opening Blender's scene.

A part is a cross-section swept along the car: a list of corners per station, in inches, joined by
straight faces and rounded a little at each corner. x runs across the car (its right is +x), y
forward and z up. Everything is drawn on the +x side and mirrored.
"""
import sys
from pathlib import Path

import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
from glb_mesh import GlbWriter, read_glb, read_surfaces  # noqa: E402

PAINT, GLOSS_BLACK = 'Miata_Paint_ClassicRed', 'Miata_Trim_GlossBlack'
MATERIALS = [{'name': GLOSS_BLACK, 'doubleSided': True,
              'extensions': {'KHR_materials_clearcoat': {'clearcoatFactor': .3, 'clearcoatRoughnessFactor': .12}},
              'pbrMetallicRoughness': {'baseColorFactor': [.011, .011, .012, 1], 'metallicFactor': 0,
                                       'roughnessFactor': .5}}]

# Shares of the way round a rounded corner, and along the flat face after it. Points close to the
# corners keep the flats flat when the shading is averaged.
ROUND = np.linspace(0, 1, 4)
FLAT = (.04, .5, .96)
FLIP = np.array([-1, 1, 1])


def unit(vectors):
    return vectors / np.maximum(np.linalg.norm(vectors, axis=-1, keepdims=True), 1e-9)


def curve(rows):
    """A smooth curve through (position, value) rows that never overshoots them."""
    x, y = np.array(rows, dtype=float).T
    slope = np.diff(y) / np.diff(x)
    tangent = np.r_[0, np.where(slope[1:] * slope[:-1] > 0, 2 * slope[1:] * slope[:-1] / np.where(
        slope[1:] + slope[:-1] == 0, 1, slope[1:] + slope[:-1]), 0), slope[-1]]

    def at(value):
        value = np.clip(value, x[0], x[-1])
        i = np.clip(np.searchsorted(x, value, 'right') - 1, 0, len(x) - 2)
        step = x[i + 1] - x[i]
        t = (value - x[i]) / step
        return (y[i] * (1 + 2 * t) * (1 - t) ** 2 + tangent[i] * step * t * (1 - t) ** 2
                + y[i + 1] * t * t * (3 - 2 * t) + tangent[i + 1] * step * t * t * (t - 1))
    return at


def surfaces_tree(paths, materials=None):
    points, faces, start = [], [], 0
    for path in paths:
        for name, table, triangles in read_surfaces(*read_glb(ROOT / 'public' / path)):
            if materials and name not in materials:
                continue
            points += (table[:, (0, 2, 1)] * (1, -1, 1)).tolist()
            faces += (triangles + start).tolist()
            start += len(table)
    return BVHTree.FromPolygons(points, faces)


def rounded_section(corners, radius):
    """Corners as (stations, corners, 3) turned into rows of points running round the section."""
    count = corners.shape[1]
    before, after = corners.copy(), corners.copy()
    for i in range(1, count - 1):
        for towards, store in ((i - 1, before), (i + 1, after)):
            edge = corners[:, towards] - corners[:, i]
            length = np.linalg.norm(edge, axis=1, keepdims=True)
            store[:, i] = corners[:, i] + unit(edge) * np.minimum(radius, length * .4)
    rows = []
    for i in range(count):
        if 0 < i < count - 1:
            rows += [(1 - t) ** 2 * before[:, i] + 2 * t * (1 - t) * corners[:, i] + t * t * after[:, i] for t in ROUND]
        else:
            rows.append(corners[:, i])
        if i < count - 1:
            rows += [after[:, i] * (1 - t) + before[:, i + 1] * t for t in FLAT]
    return np.stack(rows, axis=1)


def sweep(corners, radius=.12):
    """A part's skin and its two end caps as (points, normals, triangles), facing outwards.

    Corners must run from the upper edge outward, down and back under the car.
    """
    points = rounded_section(corners, radius)
    stations, rows, _ = points.shape
    index = np.arange(stations * rows).reshape(stations, rows)
    a, b, c, d = (part.ravel() for part in (index[:-1, :-1], index[1:, :-1], index[1:, 1:], index[:-1, 1:]))
    triangles = np.vstack([np.c_[a, b, c], np.c_[a, c, d]])
    flat = points.reshape(-1, 3)
    normals = smooth_normals(flat, triangles)
    skin = [(flat, normals, triangles)]
    for station, inward in ((0, 1), (stations - 1, stations - 2)):
        ring = points[station]
        outward = unit((ring - points[inward]).mean(0))
        fan = np.array([(0, i, i + 1) for i in range(1, rows - 1)])
        normals = np.tile(outward, (rows, 1))
        skin.append((ring, normals, facing(ring, normals, fan)))
    return skin


def smooth_normals(points, triangles):
    corners = points[triangles]
    face = np.cross(corners[:, 1] - corners[:, 0], corners[:, 2] - corners[:, 0])
    normals = np.zeros_like(points)
    for i in range(3):
        np.add.at(normals, triangles[:, i], face)
    return unit(normals)


def facing(points, normals, triangles):
    corners = points[triangles]
    turned = (np.cross(corners[:, 1] - corners[:, 0], corners[:, 2] - corners[:, 0]) * normals[triangles].sum(1)).sum(1) < 0
    return np.where(turned[:, None], triangles[:, ::-1], triangles)


def outwards(skin, middle):
    """The skin with its normals pointing away from `middle`, a point inside the car per vertex."""
    points, normals, triangles = skin
    if ((points - middle(points)) * normals).sum() < 0:
        normals = -normals
    return points, normals, facing(points, normals, triangles)


def mirrored(skins):
    return [*skins, *((points * FLIP, normals * FLIP, triangles[:, ::-1]) for points, normals, triangles in skins)]


def write_part(slot, value, pieces, output, stock=True):
    """Write body/nd/<slot>/<value>.glb: the stock panel, if it stays on, and {material: skins} over it."""
    source, binary = read_glb(ROOT / f"public/body/nd/{slot if stock else 'skirts'}/stock.glb")
    surfaces = {name: [(table, triangles)] for name, table, triangles in read_surfaces(source, binary)} if stock else {}
    for material, skins in pieces.items():
        for points, normals, triangles in skins:
            table = np.hstack([points[:, (0, 2, 1)] * (1, 1, -1), normals[:, (0, 2, 1)] * (1, 1, -1), np.zeros((len(points), 2))])
            surfaces.setdefault(material, []).append((table, triangles))
    merged = []
    for name, parts in surfaces.items():
        starts = np.cumsum([0] + [len(table) for table, _ in parts])
        merged.append((name, np.vstack([table for table, _ in parts]),
                       np.vstack([triangles + start for (_, triangles), start in zip(parts, starts)])))
    path = output / f'body/nd/{slot}/{value}.glb'
    GlbWriter(source, binary, MATERIALS).write(path, f'ND_{value}_{slot}', merged)
    print(path, path.stat().st_size // 1024, 'KB', sum(len(surface[2]) for surface in merged), 'triangles')


class BumperEdge:
    """The stock bumper's plan, walked by share of the way from the middle (0) to the wheel arch (1)."""

    # Heights the skin is looked for at, first choice first: openings and curled edges leave gaps.
    def __init__(self, slot, arch_y, heights):
        self.tree = surfaces_tree([f'body/nd/{slot}/stock.glb'], (PAINT,))
        self.forward = 1 if slot == 'bumper-front' else -1
        rows = [(x, self._ahead(x, heights)) for x in np.arange(0, 27.1, 1)]
        rows = [(x, y) for x, y in rows if y is not None]
        step = -self.forward
        for y in np.arange(rows[-1][1] + step, arch_y + step * .01, step):
            x = self._beside(y, heights)
            if x is not None and x > rows[-1][0]:
                rows.append((x, y))
        plan = np.array(rows)
        along = np.r_[0, np.cumsum(np.linalg.norm(np.diff(plan, axis=0), axis=1))]
        self.share = np.linspace(0, 1, 95)
        self.plan = self._smooth(np.stack([np.interp(self.share * along[-1], along, plan[:, i]) for i in (0, 1)], 1))
        tangent = unit(np.gradient(self.plan, axis=0))
        tangent[0] = (1, 0)
        self.normal = np.c_[-tangent[:, 1], tangent[:, 0]] * self.forward

    @staticmethod
    def _smooth(plan):
        whole = np.vstack([plan[:0:-1] * (-1, 1), plan])
        for _ in range(12):
            whole[1:-1] = (whole[:-2] + 2 * whole[1:-1] + whole[2:]) / 4
        return whole[len(plan) - 1:]

    def _ahead(self, x, heights):
        for z in heights:
            hit = self.tree.ray_cast(Vector((x, 65 + self.forward * 110, z)), Vector((0, -self.forward, 0)), 80)[0]
            if hit:
                return hit.y
        return None

    def _beside(self, y, heights):
        for z in heights:
            hit = self.tree.ray_cast(Vector((60, y, z)), Vector((-1, 0, 0)), 40)[0]
            if hit:
                return hit.x
        return None

    def at_x(self, x):
        """The share of the way round where the bumper is this far from the middle."""
        return float(np.interp(x, self.plan[:, 0], self.share))

    def skin(self, z, reach=3.0):
        """How far the skin lies outside the plan curve at height z(share), evened out over gaps."""
        offsets = np.full(len(self.share), np.nan)
        for i, height in enumerate(z):
            outward = Vector((*self.normal[i], 0))
            hit = self.tree.ray_cast(Vector((*self.plan[i], height)) + outward * reach, -outward, 2 * reach)[0]
            if hit:
                offsets[i] = (hit - Vector((*self.plan[i], height))).dot(outward)
        found = ~np.isnan(offsets)
        offsets = np.interp(self.share, self.share[found], offsets[found])
        for _ in range(4):
            offsets[1:-1] = (offsets[:-2] + 2 * offsets[1:-1] + offsets[2:]) / 4
        return offsets

    def corners(self, section, first=0, last=1):
        """(offset, z) curves per corner turned into points, between two shares of the way round."""
        keep = (self.share >= first) & (self.share <= last)
        flat = [np.c_[self.plan + self.normal * np.broadcast_to(offset, self.share.shape)[:, None],
                      np.broadcast_to(z, self.share.shape)][keep] for offset, z in section]
        return np.stack(flat, axis=1)
