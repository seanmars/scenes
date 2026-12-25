"""Coloured mesh builder, materials of the surroundings and export on top of the building kit."""

import json
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
WEB = HERE.parent
sys.path.insert(0, str(WEB.parent / "scripts"))
sys.path.insert(0, str(HERE))

import bmesh
import bpy
import kit
import numpy as np
from mathutils import Matrix, Vector

OUT = WEB / "assets" / "surroundings"
COLOUR = "Tint"
FALLBACK = {
    "painted_wood": ((0.60, 0.60, 0.59), 0.60),
    "water": ((0.03, 0.055, 0.05), 0.05),
    "lamp_glow": ((0.95, 0.85, 0.68), 0.35),
    "foliage": ((0.05, 0.075, 0.025), 0.75),
    "canvas_cream": ((0.82, 0.75, 0.58), 0.90),
    "iron_black": ((0.04, 0.04, 0.04), 0.50),
    "grass": ((0.10, 0.125, 0.045), 0.95),
}
SIZES = {"painted_wood": 1.0, "water": 1.2, "lamp_glow": 0.5, "foliage": 1.0, "canvas_cream": 0.5, "iron_black": 0.8, "grass": 3.0}
for _name, (_colour, _roughness) in FALLBACK.items():
    kit.FALLBACK[_name] = (_colour, _roughness, 0.0)
    kit.SIZE_M[_name] = SIZES[_name]


def plain_material(name):
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    colour, roughness, metallic = kit.FALLBACK[name]
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    mat.use_backface_culling = name != "foliage"
    shader = next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    shader.inputs["Base Color"].default_value = (*colour, 1.0)
    shader.inputs["Roughness"].default_value = roughness
    shader.inputs["Metallic"].default_value = metallic
    return mat


kit.material = plain_material


def srgb(r, g, b):
    def linear(c):
        c /= 255.0
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4

    return linear(r), linear(g), linear(b)


def scaled(colour, factor):
    return tuple(c * factor for c in colour)


def reset_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


class Context:
    """Meshes that are placed many times, and the lamps and water jets of piazza.json."""

    def __init__(self):
        self.meshes, self.lamps, self.jets = {}, [], []

    def add(self, *meshes):
        self.meshes.update({mesh.name: mesh for mesh in meshes})

    def put(self, name, matrix, collection_name):
        return place(self.meshes[name], matrix, collection_name)


class TintBuilder(kit.MeshBuilder):
    """MeshBuilder with a local frame, a current tint and an optional shade(point) that returns an RGB multiplier."""

    def __init__(self, name):
        super().__init__(name)
        self.frame = Matrix.Identity(4)
        self.tint = (1.0, 1.0, 1.0)
        self.shade = None
        self.colours = []

    def mirrored(self):
        return self.frame.determinant() < 0

    def colour_at(self, point):
        if self.shade is None:
            return self.tint
        s = self.shade(point)
        return tuple(t * k for t, k in zip(self.tint, s))

    def face(self, points, uvs, mat, flip=False):
        base = len(self.verts)
        local = [Vector(p) for p in points]
        flip ^= self.mirrored()
        super().face([self.frame @ p for p in local], uvs, mat, flip)
        self.colours.extend(self.colour_at(local[i - base]) for i in self.faces[-1])

    def grid(self, points, us, vs, mat, flip=False):
        local = [Vector(p) for row in points for p in row]
        cols, base, first = len(points[0]), len(self.verts), len(self.faces)
        moved = [self.frame @ p for p in local]
        flip ^= self.mirrored()
        super().grid([moved[k : k + cols] for k in range(0, len(moved), cols)], us, vs, mat, flip)
        painted = [self.colour_at(p) for p in local]
        for face in self.faces[first:]:
            self.colours.extend(painted[i - base] for i in face)

    def triangles(self):
        return sum(len(f) - 2 for f in self.faces)

    def to_mesh(self, smooth_angle=30.0, weld=1e-4):
        mesh = bpy.data.meshes.new(self.name)
        mesh.from_pydata(self.verts, [], self.faces)
        mesh.uv_layers.new(name="UVMap").data.foreach_set("uv", np.asarray(self.uvs, np.float32).ravel())
        colours = np.ones((len(self.colours), 4), np.float32)
        colours[:, :3] = self.colours
        layer = mesh.color_attributes.new(COLOUR, "FLOAT_COLOR", "CORNER")
        layer.data.foreach_set("color", colours.ravel())
        for name in self.slots:
            mesh.materials.append(kit.material(name))
        mesh.polygons.foreach_set("material_index", self.face_slots)
        if weld:
            bm = bmesh.new()
            bm.from_mesh(mesh)
            bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=weld)
            bm.to_mesh(mesh)
            bm.free()
        mesh.validate()
        mesh.polygons.foreach_set("use_smooth", [True] * len(mesh.polygons))
        mesh.set_sharp_from_angle(angle=math.radians(smooth_angle))
        mesh.color_attributes.active_color = mesh.color_attributes[COLOUR]
        mesh.update()
        return mesh


def place(mesh, matrix, collection_name, name=None):
    obj = bpy.data.objects.new(name or mesh.name, mesh)
    obj.matrix_world = matrix
    kit.collection(collection_name).objects.link(obj)
    return obj


def turn(degrees, axis="Z"):
    return Matrix.Rotation(math.radians(degrees), 4, axis)


def shift(x=0.0, y=0.0, z=0.0):
    return Matrix.Translation((x, y, z))


def stretch(x=1.0, y=1.0, z=1.0):
    return Matrix.Diagonal((x, y, z, 1.0))


def catmull(points, samples):
    points = [Vector(p) for p in points]
    padded = [points[0] * 2 - points[1], *points, points[-1] * 2 - points[-2]]
    out = []
    for i in range(len(points) - 1):
        a, b, c, d = padded[i : i + 4]
        for k in range(samples):
            t = k / samples
            out.append(0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t**3))
    return out + [points[-1]]


def tube(mb, path, radius, mat, sides=8, cap=True):
    """Round bar along a 3D path. radius: a number or one value per path point."""
    path = [Vector(p) for p in path]
    radii = radius if isinstance(radius, (list, tuple)) else [radius] * len(path)
    tangents = [(path[min(i + 1, len(path) - 1)] - path[max(i - 1, 0)]).normalized() for i in range(len(path))]
    seed = Vector((0, 0, 1)) if abs(tangents[0].z) < 0.9 else Vector((1, 0, 0))
    side = tangents[0].cross(seed).normalized()
    rings, run, us = [], 0.0, []
    for i, (p, t, r) in enumerate(zip(path, tangents, radii)):
        side = (side - t * side.dot(t)).normalized()
        up = t.cross(side)
        run += (p - path[i - 1]).length if i else 0.0
        us.append(run)
        rings.append([p + (side * math.cos(a) + up * math.sin(a)) * r for a in (2 * math.pi * k / sides for k in range(sides + 1))])
    around = [2 * math.pi * max(radii) * k / sides for k in range(sides + 1)]
    mb.grid(rings, around, us, mat)
    if cap:
        mb.polygon(list(reversed(rings[0][:-1])), mat)
        mb.polygon(rings[-1][:-1], mat)


def report():
    """Triangle, mesh and material statistics of the open scene."""
    unique = drawn = 0
    for mesh in bpy.data.meshes:
        users = sum(1 for o in bpy.data.objects if o.data is mesh)
        if not users:
            continue
        mesh.calc_loop_triangles()
        count = len(mesh.loop_triangles)
        unique, drawn = unique + count, drawn + count * users
        print(f"  {mesh.name:28} {count:7d} x {users:4d}  {[m.name for m in mesh.materials]}")
    print(f"TOTAL unique {unique} drawn {drawn}")


def export(name, facts=None):
    """Writes <name>.glb and, with facts, <name>.json."""
    report()
    OUT.mkdir(parents=True, exist_ok=True)
    path = OUT / f"{name}.glb"
    bpy.ops.export_scene.gltf(
        filepath=str(path),
        export_format="GLB",
        export_yup=True,
        export_apply=False,
        export_cameras=False,
        export_lights=False,
        export_animations=False,
        export_materials="EXPORT",
        export_image_format="NONE",
        export_draco_mesh_compression_enable=False,
        export_vertex_color="ACTIVE",
        export_all_vertex_colors=False,
        export_active_vertex_color_when_no_material=True,
    )
    if facts:
        (OUT / f"{name}.json").write_text(json.dumps(facts, separators=(",", ":")), encoding="utf-8")
    print(f"BUILT {name}.glb {path.stat().st_size / 1e6:.1f} MB")
