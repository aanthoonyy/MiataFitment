"""Create the AutoExe inspired NB1 kit: front half spoiler with fog lamps, and side skirts.

blender -b --python-exit-code 1 --python scripts/build-autoexe-nb.py -- build/autoexe-nb/public

Measured from the maker's one brochure photo of its red demo car, a front three-quarter view,
with the camera fitted to the stock lamps, windscreen and wheels. The far front corner stands
out against the sky there, which gives the front's profile at the corners; the rest of its
depth, and how far the skirts stand out, are estimated.
"""
import math
import sys
from pathlib import Path

import bpy
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from kit_panels import add_mesh, smoothstep, surface_frame, triangulate  # noqa: E402
from nb_addons import PLUMB_Z, add_skirts, relaxed  # noqa: E402
from nb_half_spoiler import HalfSpoiler  # noqa: E402
from nb_panels import build_nb_kit  # noqa: E402

VALUE = 'autoexe'

# The round fog lamps: middle as (x, z), radius of the opening, how far they turn outwards, and
# how far the flat front of the pod stands out ahead of the stock bumper's widest line.
FOG_X, FOG_Z, FOG_RADIUS, FOG_TURN_DEG, FOG_STAND = 22.4, -13.9, 2.32, 8, .72
# The pod's flat front eases into the bumper over these distances from the opening's edge.
POD_FLAT, POD_EASE = .25, 2.8
CREASE_ROWS, POD_ROWS = np.linspace(-.78, .78, 11), np.arange(.3, 3.2, .26)
FOG_SEGMENTS = 64
# The lamp in profile, as (distance ahead of the opening, radius).
FOG_TUNNEL = [(-.1, 2.36), (-.5, 2.3), (-1.7, 2.2), (-1.7, .01)]
FOG_BEZEL = [(-.42, 2.2), (-.2, 2.18), (-.13, 2.1), (-.16, 1.98), (-.34, 1.86)]
GLASS_RADIUS, GLASS_SEAT, GLASS_DOME = 1.9, -.32, .22
FLUTE_PITCH, FLUTE_HEIGHT = .34, .014

# Closes the corner between the stock mouth's upper edge and the spoiler, on the car's right.
MOUTH_CORNER = [(16.7, 148.5, -12.7), (15.7, 147.7, -13.0), (15.0, 146.0, -12.95), (17.6, 146.4, -12.8), (17.5, 148.0, -12.6)]

SKIRT_BOTTOM = [(38, -21.05), (50, -21.0), (62, -21.05), (80, -21.25), (96, -21.5), (106, -21.6)]
# The shelf along the skirt, as (y, upper edge, lower edge): it rises ahead of the rear wheel and
# runs out to a point behind the front one.
SHELF = [(38, -12.9, -17.0), (44, -13.0, -17.1), (49, -13.8, -17.2), (53, -15.2, -17.6), (58, -16.7, -18.4), (64, -17.3, -19.0),
         (72, -17.45, -19.3), (82, -17.5, -19.6), (92, -17.9, -19.7), (101, -19.4, -19.9), (106, -20.2, -20.5)]
SHELF_REACH = [(38, .55), (46, .7), (54, .92), (66, 1.08), (84, 1.08), (93, .85), (99, .4), (103, .06), (106, 0)]


class AutoExe(HalfSpoiler):
    SEAM = [(0, -12.5), (16.95, -12.45), (18, -11.7), (19.2, -10.7), (20.5, -10.25), (22.5, -10.2), (24.3, -10.35), (26.4, -10.95), (28.2, -11.75), (29.7, -12.0), (32, -11.85)]
    BOTTOM = [(0, -19.85), (8, -19.7), (14, -19.35), (22, -19.3), (28.5, -19.8), (30.8, -20.2), (32, -20.3)]
    MOUTH = [(16.95, -12.45), (17.2, -13.2), (17.25, -14.2), (16.9, -15.3), (15.9, -15.95), (14, -16.1), (0, -16.1)]
    RIDGE = [(18.2, -11.4), (18.25, -14.2), (17.9, -15.9), (16.4, -17.0), (14, -17.25), (0, -17.3)]
    SHELF_DEPTH, SHELF_ROUND = [(0, 1.7), (12, 1.6), (15.5, 1.25), (17.2, .55)], .3
    SEAT, SEAT_BLEND, SOFTNESS = .1, 1.7, (2.2, .6)
    HEIGHTS = (-10.2, -11.2, -12.2, -13.5, -15.3, -16.4, -17.5, -18.3, -19.2, -20.2)
    STATIONS = (0, 13, 17.5, 20.5, 23.5, 26, 29.6, 33, 36.5, 40)
    OFFSETS = (
        (-.5, -.4, -.3, -.1, .15, .35, .55, .6, .45, .15),
        (-.5, -.4, -.3, -.1, .15, .35, .55, .6, .45, .15),
        (-.6, -.5, -.4, -.3, -.1, .1, .4, .55, .45, .2),
        (-.6, -.4, -.2, -.1, -.05, .1, .4, .6, .55, .3),
        (-.6, -.2, .3, .5, .55, .65, .8, .85, .7, .4),
        (-.55, .0, .6, .9, .95, 1.05, 1.15, 1.1, .8, .45),
        (-.5, .1, .85, 1.15, 1.15, 1.2, 1.25, 1.05, .65, .2),
        (-.4, -.3, -.1, .15, .4, .55, .65, .55, .3, .0),
        (-.3, -.25, -.15, .0, .2, .28, .3, .25, .1, -.05),
        (-.2, -.15, -.08, .0, .1, .14, .15, .12, .04, -.05),
    )
    # A crease runs down and forwards from the wheel arch, and the skin stands out further below it:
    # (distance round, height, how much further).
    CREASE, CREASE_WIDTH = [(24, -18.4, 0), (26.9, -17.3, .3), (30.5, -15.3, .5), (33.6, -13.75, .5), (36.5, -13.0, .32), (40, -12.45, .16)], .75
    MOUTH_SIDES = (17.4, -13.1)

    def __init__(self):
        self.crease = relaxed(self.CREASE, .1, .8)
        super().__init__()

    def face(self, s, z):
        """The skin's own line, flattened into a pod around each fog lamp."""
        height, further = self.crease(np.abs(s)).T
        free = super().face(s, z) + further * smoothstep((height - z) / self.CREASE_WIDTH + .5)
        point, normal = self.plan(np.abs(s))
        centre, facing, _ = self.fog_frame()
        past = np.hypot(point[:, 0] - FOG_X, z - FOG_Z) - FOG_RADIUS
        flat = (centre[:2] - point) @ facing[:2] / np.maximum(normal @ facing[:2], .3)
        ease = 1 - np.clip((past - POD_FLAT) / POD_EASE, 0, 1)
        ease = ease ** 3 * (ease * (ease * 6 - 15) + 10)
        return free + (flat - free) * ease

    def rows(self):
        """Extra sheet points along the crease and around the pods, so both stay smooth."""
        stations = np.arange(24.5, 39.6, .2)
        line = np.stack([stations, self.crease(stations)[:, 0]], axis=1)
        slope = np.gradient(line[:, 1], stations)
        level = 1 / (1 + slope ** 2)
        across = np.stack([-slope * level, level], axis=1) * self.CREASE_WIDTH
        points = [line + across * share for share in CREASE_ROWS]
        turn = np.linspace(0, 2 * math.pi, 72, endpoint=False)
        for past in POD_ROWS:
            radius = FOG_RADIUS + past
            points.append(np.stack([np.interp(FOG_X + radius * np.cos(turn), *self.plan_x()), FOG_Z + radius * np.sin(turn)], axis=1))
        half = np.vstack(points)
        return np.vstack([super().rows(), half, half * (-1, 1)])

    def fog_frame(self):
        """Middle of the opening, the way it faces and its sideways axis, with x counted outwards."""
        turn = math.radians(FOG_TURN_DEG)
        station = float(np.interp(FOG_X, *self.plan_x()))
        point, normal = self.plan(np.array([station]))
        ahead = point[0] + normal[0] * FOG_STAND
        return np.array([FOG_X, ahead[1], FOG_Z]), np.array([math.sin(turn), math.cos(turn), 0]), np.array([math.cos(turn), -math.sin(turn), 0])

    def plan_x(self):
        stations = np.linspace(0, 32, 1601)
        return self.plan(stations)[0][:, 0], stations


def fog_glass():
    """The same clear glass as the other kits' driving lamps."""
    glass = bpy.data.materials.get('Miata_Lens_Driving') or bpy.data.materials.new('Miata_Lens_Driving')
    glass.use_nodes = True
    shader = glass.node_tree.nodes['Principled BSDF']
    shader.inputs['Base Color'].default_value = (.93, .95, .97, 1)
    shader.inputs['Metallic'].default_value = .15
    shader.inputs['Roughness'].default_value = .16
    return glass


def fog_lamp(collection, skin, side, materials):
    """A round lamp in its pod on the car's right (1) or left (-1)."""
    name = f"{collection.name}_Fog{'R' if side > 0 else 'L'}"
    centre, facing, across = (axis * (side, 1, 1) for axis in skin.fog_frame())
    up = np.array([0, 0, 1.0])
    angle = np.linspace(0, 2 * math.pi, FOG_SEGMENTS, endpoint=False)[:, None]
    circle = np.cos(angle) * across + np.sin(angle) * up

    def lathe(part, profile, material):
        rows = np.array(profile)
        slope = np.gradient(rows, axis=0)
        normals = np.vstack([-ahead * circle + radius * facing for ahead, radius in slope])
        normals /= np.linalg.norm(normals, axis=1, keepdims=True)
        positions = np.vstack([centre + facing * ahead + circle * radius for ahead, radius in rows])
        faces = [(r * FOG_SEGMENTS + i, r * FOG_SEGMENTS + (i + 1) % FOG_SEGMENTS, (r + 1) * FOG_SEGMENTS + (i + 1) % FOG_SEGMENTS, (r + 1) * FOG_SEGMENTS + i)
                 for r in range(len(rows) - 1) for i in range(FOG_SEGMENTS)]
        add_mesh(f'{name}_{part}', collection, positions, normals if part == 'Bezel' else -normals, faces, material)

    lathe('Tunnel', FOG_TUNNEL, materials['backing'])
    lathe('Bezel', FOG_BEZEL, materials['chrome'])

    def dome(u, v):
        flutes = FLUTE_HEIGHT * np.cos(u * 2 * math.pi / FLUTE_PITCH) * smoothstep((GLASS_RADIUS - np.hypot(u, v)) / .2)
        ahead = GLASS_SEAT + GLASS_DOME * (1 - (u ** 2 + v ** 2) / GLASS_RADIUS ** 2) + flutes
        return centre + across * u[:, None] + up * v[:, None] + facing * ahead[:, None]
    disc = GLASS_RADIUS * np.hstack([np.cos(angle), np.sin(angle)])
    sheet, triangles = triangulate(disc, [], (.085, .3), .04)
    positions, normals, _, _ = surface_frame(dome, sheet)
    if normals[0] @ facing < 0:
        normals = -normals
    add_mesh(name + '_Glass', collection, positions, normals, triangles, fog_glass())


def front(collection, materials):
    skin = AutoExe()
    turn = np.linspace(0, 2 * math.pi, 48, endpoint=False)
    circle = np.stack([FOG_X + FOG_RADIUS * np.cos(turn), FOG_Z + FOG_RADIUS * np.sin(turn)], axis=1)
    holes = {side: skin.in_sheet(circle, side, .05, .2) for side in (1, -1)}
    skin.build(collection, list(holes.values()), materials)
    for side in holes:
        fog_lamp(collection, skin, side, materials)
        corner = np.array(MOUTH_CORNER) * (side, 1, 1)
        add_mesh(f"{collection.name}_Corner{'R' if side > 0 else 'L'}", collection, corner, np.tile((0, 0, -1.0), (len(corner), 1)), [range(len(corner))], materials['paint'])


def skirts(collection, materials):
    bottom = relaxed(SKIRT_BOTTOM, .1, 2)
    shelf, reach = relaxed(SHELF, .1, 1.6), relaxed(SHELF_REACH, .1, 2)

    def shape_on(side):
        def shape(y, z):
            upper, lower = shelf(y).T
            share = (upper - z) / np.maximum(upper - lower, .3)
            # Rounded where it leaves the panel and turned over more tightly at its edge.
            step = .16 * np.logaddexp(0, share / .16) - .07 * np.logaddexp(0, (share - 1) / .07)
            return side(y, np.maximum(z, PLUMB_Z)) + .15 + reach(y)[:, 0] * step
        return shape
    add_skirts(collection, materials, shape_on, lambda y: bottom(y)[..., 0])


if __name__ == '__main__':
    build_nb_kit({('AutoExeNb', 'bumper-front'): front, ('AutoExeNbSkirts', 'skirts'): skirts}, VALUE)
