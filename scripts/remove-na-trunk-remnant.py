"""Take a leftover spoiler underside out of the NA's trunk lid.

blender -b --python-exit-code 1 --python scripts/remove-na-trunk-remnant.py -- <output folder>

The shell carries a hidden, downward-facing sheet under the rear of the lid. Its front edge
comes up through the lid as a ragged step, and its corners stick out as small spikes. The lid is
whole above it, so the sheet comes out and nothing has to be closed. Run once: it stops if the
sheet is already gone. Writes the authoring scene, its manifest and na_render.glb.
"""
import shutil
import sys
from pathlib import Path

import bmesh
import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from kit_panels import ROOT, load_exporter  # noqa: E402

SHELL_COLLECTION = 'NA • Fixed shell'
BODY = 'Miata_Body_Shell'
# (|x|, y, z) limits in inches around the rear of the lid. Only a piece lying wholly inside counts.
REMNANT_BOUNDS_IN = ((0, 24.5), (-4.3, 3.3), (4.6, 7.0))
# The lid's own pieces in there face up; the sheet and its crumbs face down.
REMNANT_MAX_UP = -.15


def connected_pieces(bm):
    """Face sets joined by shared vertices. The lid and the sheet touch but share none."""
    waiting = set(bm.faces)
    while waiting:
        piece, edge = [], [waiting.pop()]
        while edge:
            face = edge.pop()
            piece.append(face)
            near = {other for vert in face.verts for other in vert.link_faces} & waiting
            waiting -= near
            edge += near
        yield piece


def is_remnant(piece):
    inside = all(
        low <= value <= high
        for face in piece for vert in face.verts
        for value, (low, high) in zip((abs(vert.co.x), vert.co.y, vert.co.z), REMNANT_BOUNDS_IN)
    )
    if not inside:
        return False
    facing = sum((face.normal * face.calc_area() for face in piece), Vector())
    return facing.length > 0 and facing.normalized().z < REMNANT_MAX_UP


def remove_remnant():
    mesh = bpy.data.objects[BODY].data
    bm = bmesh.new()
    bm.from_mesh(mesh)
    remnant = [face for piece in connected_pieces(bm) if is_remnant(piece) for face in piece]
    if not remnant:
        raise RuntimeError('The trunk remnant is already gone from this scene')
    print(f'removed {len(remnant)} of {len(bm.faces)} shell faces')
    bmesh.ops.delete(bm, geom=remnant, context='FACES')
    bm.to_mesh(mesh)
    bm.free()


def main():
    output = Path(sys.argv[sys.argv.index('--') + 1]).resolve()
    source = output if (output / 'models/na/na-body-customization.blend').exists() else ROOT
    bpy.ops.wm.open_mainfile(filepath=str(source / 'models/na/na-body-customization.blend'))
    remove_remnant()
    (output / 'models/na').mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(output / 'models/na/na-body-customization.blend'), compress=True)
    if source != output:
        shutil.copyfile(source / 'models/na-parts-manifest.json', output / 'models/na-parts-manifest.json')
    load_exporter()(bpy.data.collections[SHELL_COLLECTION], output / 'public/na_render.glb')


main()
