"""Move the NA's stock door mirrors out of the fixed shell into their own swappable part.

blender -b --python-exit-code 1 --python scripts/split-na-stock-mirrors.py -- <output folder>

Each stock mirror is two loose pieces resting on a door skin that is whole underneath, so
lifting them out leaves no hole to close. Run once: it stops if the mirrors are already out.
Writes the authoring scene, its manifest, na_render.glb and mirrors/stock.glb into the output folder.
"""
import shutil
import sys
from pathlib import Path

import bmesh
import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent))
from kit_panels import ROOT, fresh_collection, load_exporter  # noqa: E402

SHELL_COLLECTION = 'NA • Fixed shell'
BODY = 'Miata_Body_Shell'
STOCK_MIRRORS = 'Stock • mirrors'
# (|x|, y, z) limits in inches. Only a piece lying wholly inside is mirror; the door is not.
MIRROR_BOUNDS_IN = ((29.9, 37.2), (71.5, 77.0), (3.2, 10.6))
PIECES_PER_MIRROR = 2


def loose_pieces(mesh):
    """Face sets joined by position, because the shell splits vertices along UV seams."""
    parent = {}

    def root(key):
        while parent[key] != key:
            parent[key] = parent[parent[key]]
            key = parent[key]
        return key

    keys = [tuple(round(value, 4) for value in vert.co) for vert in mesh.vertices]
    for key in keys:
        parent[key] = key
    for edge in mesh.edges:
        first, second = (root(keys[index]) for index in edge.vertices)
        parent[first] = second
    pieces = {}
    for face in mesh.polygons:
        pieces.setdefault(root(keys[face.vertices[0]]), []).append(face)
    return pieces.values()


def is_mirror(mesh, faces):
    points = [mesh.vertices[index].co for face in faces for index in face.vertices]
    return all(
        low <= value <= high
        for point in points
        for value, (low, high) in zip((abs(point.x), point.y, point.z), MIRROR_BOUNDS_IN)
    )


def keep_faces(mesh, wanted):
    bm = bmesh.new()
    bm.from_mesh(mesh)
    bmesh.ops.delete(bm, geom=[face for face in bm.faces if face.index not in wanted], context='FACES')
    bm.to_mesh(mesh)
    bm.free()


def split_mirrors():
    if STOCK_MIRRORS in bpy.data.collections:
        raise RuntimeError('The stock mirrors are already split out of this scene')
    body = bpy.data.objects[BODY]
    pieces = [faces for faces in loose_pieces(body.data) if is_mirror(body.data, faces)]
    if len(pieces) != 2 * PIECES_PER_MIRROR:
        raise RuntimeError(f'Expected {2 * PIECES_PER_MIRROR} stock mirror pieces, found {len(pieces)}')
    mirror_faces = {face.index for faces in pieces for face in faces}
    every_face = set(range(len(body.data.polygons)))

    mirrors = body.copy()
    mirrors.data = body.data.copy()
    mirrors.name = mirrors.data.name = 'Miata_Stock_mirrors'
    fresh_collection(STOCK_MIRRORS).objects.link(mirrors)
    keep_faces(mirrors.data, mirror_faces)
    keep_faces(body.data, every_face - mirror_faces)
    print(f'moved {len(mirror_faces)} faces, {len(body.data.polygons)} stay in the shell')


def main():
    output = Path(sys.argv[sys.argv.index('--') + 1]).resolve()
    source = output if (output / 'models/na/na-body-customization.blend').exists() else ROOT
    bpy.ops.wm.open_mainfile(filepath=str(source / 'models/na/na-body-customization.blend'))
    split_mirrors()
    (output / 'models/na').mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(output / 'models/na/na-body-customization.blend'), compress=True)
    if source != output:
        shutil.copyfile(source / 'models/na-parts-manifest.json', output / 'models/na-parts-manifest.json')
    export_collection = load_exporter()
    export_collection(bpy.data.collections[SHELL_COLLECTION], output / 'public/na_render.glb')
    export_collection(bpy.data.collections[STOCK_MIRRORS], output / 'public/body/na/mirrors/stock.glb')


main()
