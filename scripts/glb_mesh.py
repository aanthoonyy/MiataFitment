"""Read and write GLB meshes without Blender, so untouched vertices keep their exact normals."""
import json
import struct

import numpy as np

HEADER = struct.Struct('<4sII')
CHUNK = struct.Struct('<I4s')
COMPONENTS = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3}
DTYPES = {5123: '<u2', 5125: '<u4', 5126: '<f4'}
ATTRIBUTES = ('POSITION', 'NORMAL', 'TEXCOORD_0')
ARRAY_BUFFER, ELEMENT_BUFFER = 34962, 34963


def read_glb(path):
    data = path.read_bytes()
    json_length, _ = CHUNK.unpack_from(data, HEADER.size)
    json_start = HEADER.size + CHUNK.size
    binary_start = json_start + json_length + CHUNK.size
    return json.loads(data[json_start:json_start + json_length]), data[binary_start:]


def view_bytes(document, binary, index):
    view = document['bufferViews'][index]
    start = view.get('byteOffset', 0)
    return binary[start:start + view['byteLength']]


def read_accessor(document, binary, index):
    accessor = document['accessors'][index]
    size = COMPONENTS[accessor['type']]
    values = np.frombuffer(view_bytes(document, binary, accessor['bufferView']), DTYPES[accessor['componentType']],
                           accessor['count'] * size, accessor.get('byteOffset', 0))
    return values.reshape(-1, size) if size > 1 else values


def read_surfaces(document, binary):
    """One surface per material: its name, vertex table (position, normal, uv) and triangles."""
    [mesh] = document['meshes']
    surfaces = []
    for primitive in mesh['primitives']:
        columns = [read_accessor(document, binary, primitive['attributes'][name]) for name in ATTRIBUTES]
        triangles = read_accessor(document, binary, primitive['indices']).reshape(-1, 3).astype(np.int64)
        surfaces.append((document['materials'][primitive['material']]['name'], np.hstack(columns), triangles))
    return surfaces


class GlbWriter:
    """Builds a one-mesh GLB, carrying over only the materials and images its surfaces use."""

    def __init__(self, source, binary, extra_materials=()):
        self.source, self.source_binary = source, binary
        self.materials = {material['name']: material for material in [*source['materials'], *extra_materials]}
        self.binary = b''
        self.document = {'asset': {'version': '2.0', 'generator': 'MiataFitment glb_mesh.py'}, 'scene': 0,
                         'bufferViews': [], 'accessors': [], 'materials': []}

    def _view(self, data, **fields):
        self.document['bufferViews'].append(
            {'buffer': 0, 'byteOffset': len(self.binary), 'byteLength': len(data), **fields})
        self.binary += data + b'\0' * (-len(data) % 4)
        return len(self.document['bufferViews']) - 1

    def _accessor(self, values, component, kind, target, **fields):
        view = self._view(values.astype(DTYPES[component]).tobytes(), target=target)
        self.document['accessors'].append(
            {'bufferView': view, 'componentType': component, 'count': len(values), 'type': kind, **fields})
        return len(self.document['accessors']) - 1

    def _copy(self, kind, index, convert):
        """A texture, image or sampler of the source, copied the first time it is used."""
        entries = self.document.setdefault(kind, [])
        copied = convert(dict(self.source[kind][index]))
        if copied not in entries:
            entries.append(copied)
        return entries.index(copied)

    def _image(self, image):
        name = image['name']
        existing = next((entry for entry in self.document['images'] if entry['name'] == name), None)
        return existing or {**image, 'bufferView': self._view(
            view_bytes(self.source, self.source_binary, image['bufferView']))}

    def _texture(self, texture):
        texture['source'] = self._copy('images', texture['source'], self._image)
        if 'sampler' in texture:
            texture['sampler'] = self._copy('samplers', texture['sampler'], dict)
        return texture

    def _material(self, name):
        material = json.loads(json.dumps(self.materials[name]))
        slots = [material, material.get('pbrMetallicRoughness', {})]
        for slot in slots:
            for key, value in slot.items():
                if key.endswith('Texture'):
                    value['index'] = self._copy('textures', value['index'], self._texture)
        used = self.document.setdefault('extensionsUsed', [])
        used += [extension for extension in material.get('extensions', {}) if extension not in used]
        self.document['materials'].append(material)
        return len(self.document['materials']) - 1

    def _primitive(self, name, vertices, triangles):
        used, indices = np.unique(triangles, return_inverse=True)
        position, normal, uv = np.split(vertices[used].astype('<f4'), (3, 6), axis=1)
        bounds = {'min': position.min(axis=0).tolist(), 'max': position.max(axis=0).tolist()}
        attributes = {
            'POSITION': self._accessor(position, 5126, 'VEC3', ARRAY_BUFFER, **bounds),
            'NORMAL': self._accessor(normal, 5126, 'VEC3', ARRAY_BUFFER),
            'TEXCOORD_0': self._accessor(uv, 5126, 'VEC2', ARRAY_BUFFER),
        }
        component = 5123 if len(used) < 65535 else 5125
        return {'attributes': attributes, 'indices': self._accessor(indices.ravel(), component, 'SCALAR', ELEMENT_BUFFER),
                'material': self._material(name)}

    def write(self, path, node, surfaces):
        primitives = [self._primitive(*surface) for surface in surfaces if len(surface[2])]
        self.document |= {'scenes': [{'name': 'Scene', 'nodes': [0]}], 'nodes': [{'mesh': 0, 'name': node}],
                          'meshes': [{'name': node, 'primitives': primitives}],
                          'buffers': [{'byteLength': len(self.binary)}]}
        document = {key: value for key, value in self.document.items() if value != []}
        text = json.dumps(document, separators=(',', ':')).encode()
        text += b' ' * (-len(text) % 4)
        length = HEADER.size + 2 * CHUNK.size + len(text) + len(self.binary)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(HEADER.pack(b'glTF', 2, length) + CHUNK.pack(len(text), b'JSON') + text
                         + CHUNK.pack(len(self.binary), b'BIN\0') + self.binary)
