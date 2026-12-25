"""Minimal GLB reader: meshes as numpy arrays, nodes as world matrices."""

import json
import struct
from pathlib import Path

import numpy as np

COMPONENTS = {5120: np.int8, 5121: np.uint8, 5122: np.int16, 5123: np.uint16, 5125: np.uint32, 5126: np.float32}
WIDTHS = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4, "MAT4": 16}


class Glb:
    def __init__(self, path):
        data = Path(path).read_bytes()
        json_length = struct.unpack_from("<I", data, 12)[0]
        self.json = json.loads(data[20:20 + json_length])
        self.binary = memoryview(data)[20 + json_length + 8:]

    def accessor(self, index):
        accessor = self.json["accessors"][index]
        view = self.json["bufferViews"][accessor["bufferView"]]
        dtype, width = COMPONENTS[accessor["componentType"]], WIDTHS[accessor["type"]]
        start = view.get("byteOffset", 0) + accessor.get("byteOffset", 0)
        stride = view.get("byteStride", 0)
        size = np.dtype(dtype).itemsize * width
        if stride and stride != size:
            raw = np.frombuffer(self.binary, np.uint8, count=stride * (accessor["count"] - 1) + size, offset=start)
            rows = np.lib.stride_tricks.as_strided(raw, (accessor["count"], size), (stride, 1))
            array = np.ascontiguousarray(rows).view(dtype).reshape(-1, width)
        else:
            array = np.frombuffer(self.binary, dtype, count=accessor["count"] * width, offset=start).reshape(-1, width)
        if accessor.get("normalized"):
            array = array.astype(np.float32) / np.iinfo(dtype).max
        return array

    def primitives(self, mesh_index):
        for primitive in self.json["meshes"][mesh_index]["primitives"]:
            attributes = primitive["attributes"]
            position = self.accessor(attributes["POSITION"]).astype(np.float32)
            count = len(position)
            yield dict(
                material=self.json["materials"][primitive["material"]]["name"],
                position=position,
                normal=self.accessor(attributes["NORMAL"]).astype(np.float32),
                uv=self.accessor(attributes["TEXCOORD_0"]).astype(np.float32) if "TEXCOORD_0" in attributes else np.zeros((count, 2), np.float32),
                color=self.accessor(attributes["COLOR_0"])[:, :3].astype(np.float32) if "COLOR_0" in attributes else np.ones((count, 3), np.float32),
                index=self.accessor(primitive["indices"]).astype(np.uint32).reshape(-1, 3),
            )

    def instances(self):
        """Yields (node name, mesh index, 4x4 world matrix)."""
        nodes = self.json["nodes"]

        def walk(index, parent):
            node = nodes[index]
            world = parent @ local_matrix(node)
            if "mesh" in node:
                yield node.get("name", ""), node["mesh"], world
            for child in node.get("children", []):
                yield from walk(child, world)

        for root in self.json["scenes"][self.json.get("scene", 0)]["nodes"]:
            yield from walk(root, np.eye(4))


def local_matrix(node):
    if "matrix" in node:
        return np.array(node["matrix"], float).reshape(4, 4).T
    x, y, z, w = node.get("rotation", (0, 0, 0, 1))
    rotation = np.array([
        [1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
        [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
        [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)],
    ])
    matrix = np.eye(4)
    matrix[:3, :3] = rotation * np.array(node.get("scale", (1, 1, 1)))
    matrix[:3, 3] = node.get("translation", (0, 0, 0))
    return matrix


def transform(points, matrix):
    return (points @ matrix[:3, :3].T + matrix[:3, 3]).astype(np.float32)


def is_furnishing(name):
    """Objects of today's church, hidden when the tour shows AD 126."""
    return name.startswith("Fit_")


def world_soup(glb, drawn=lambda name: True):
    """All drawn triangles in world space: positions (n, 3, 3). `drawn` selects meshes by name."""
    parts = {}
    triangles = []
    for _, mesh, matrix in glb.instances():
        if not drawn(glb.json["meshes"][mesh]["name"]):
            continue
        if mesh not in parts:
            parts[mesh] = np.concatenate([p["position"][p["index"]] for p in glb.primitives(mesh)])
        local = parts[mesh]
        placed = transform(local.reshape(-1, 3), matrix).reshape(-1, 3, 3)
        triangles.append(placed[:, ::-1] if np.linalg.det(matrix[:3, :3]) < 0 else placed)
    return np.concatenate(triangles)
