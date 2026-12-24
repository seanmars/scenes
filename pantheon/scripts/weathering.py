"""Large-scale weathering stored as a colour attribute that multiplies the base colour (exported as glTF COLOR_0)."""

import bmesh
import bpy
import numpy as np
from mathutils import Vector, noise

ATTRIBUTE = "Weathering"
MAX_EDGE = 1.4

# dark: colour multiplier in the dirtiest places. patch, streak: strength of blotches and vertical rain marks.
LOOKS = {
    "brick_roman": dict(dark=(0.58, 0.54, 0.53), patch=0.95, streak=0.55, scale=5.5),
    "marble_weathered": dict(dark=(0.60, 0.57, 0.53), patch=0.55, streak=0.65, scale=4.0),
    "relief_garland": dict(dark=(0.64, 0.61, 0.57), patch=0.50, streak=0.55, scale=3.0),
    "lead_sheet": dict(dark=(0.70, 0.68, 0.66), patch=0.70, streak=0.60, scale=6.0),
    "roof_tile": dict(dark=(0.62, 0.60, 0.58), patch=0.85, streak=0.25, scale=3.5),
    "cobble_sampietrini": dict(dark=(0.72, 0.72, 0.72), patch=0.80, streak=0.0, scale=9.0),
    "paving_portico": dict(dark=(0.74, 0.72, 0.70), patch=0.60, streak=0.0, scale=5.0),
    "dome_concrete": dict(dark=(0.74, 0.71, 0.67), patch=0.75, streak=0.45, scale=6.5),
}


def _subdivide_long_edges(mesh):
    bm = bmesh.new()
    bm.from_mesh(mesh)
    weathered = {i for i, m in enumerate(mesh.materials) if m and m.name in LOOKS}
    for _ in range(5):
        edges = [e for e in bm.edges if e.calc_length() > MAX_EDGE and any(f.material_index in weathered and len(f.verts) == 4 for f in e.link_faces)]
        if not edges:
            break
        bmesh.ops.subdivide_edges(bm, edges=edges, cuts=1, use_grid_fill=True)
    bm.to_mesh(mesh)
    bm.free()


def _smoothstep(low, high, x):
    t = min(max((x - low) / (high - low), 0.0), 1.0)
    return t * t * (3 - 2 * t)


def _dirt(point, look, seed):
    p = point + seed
    blotch = noise.fractal(p / look["scale"], 0.9, 2.1, 4) * 0.9
    streak = noise.fractal(Vector((p.x * 0.9, p.y * 0.9, p.z * 0.09)), 0.8, 2.2, 3)
    value = look["patch"] * _smoothstep(-0.35, 0.75, blotch) + look["streak"] * _smoothstep(0.0, 0.7, streak)
    value += 0.30 * (1 - _smoothstep(-0.4, 2.2, point.z)) if look["streak"] else 0.0
    return min(value, 1.0)


def _paint(mesh, matrix, seed):
    names = [m.name if m else "" for m in mesh.materials]
    colours = np.ones((len(mesh.loops), 4), dtype=np.float32)
    world = [matrix @ v.co for v in mesh.vertices]
    for index, name in enumerate(names):
        look = LOOKS.get(name)
        if look is None:
            continue
        dark, cache = np.array(look["dark"], dtype=np.float32), {}
        for polygon in mesh.polygons:
            if polygon.material_index != index:
                continue
            for loop in polygon.loop_indices:
                vertex = mesh.loops[loop].vertex_index
                if vertex not in cache:
                    cache[vertex] = _dirt(world[vertex], look, seed)
                colours[loop, :3] = 1 - (1 - dark) * cache[vertex]
    old = mesh.color_attributes.get(ATTRIBUTE)
    if old:
        mesh.color_attributes.remove(old)
    layer = mesh.color_attributes.new(ATTRIBUTE, "BYTE_COLOR", "CORNER")
    layer.data.foreach_set("color", colours.ravel())
    mesh.color_attributes.active_color = layer


def _multiply_in_material(material):
    tree = material.node_tree
    if tree.nodes.get(ATTRIBUTE):
        return
    shader = next(n for n in tree.nodes if n.type == "BSDF_PRINCIPLED")
    socket = shader.inputs["Base Color"]
    attribute = tree.nodes.new("ShaderNodeVertexColor")
    attribute.name, attribute.layer_name, attribute.location = ATTRIBUTE, ATTRIBUTE, (-620, 560)
    mix = tree.nodes.new("ShaderNodeMix")
    mix.data_type, mix.blend_type, mix.location = "RGBA", "MULTIPLY", (-280, 420)
    mix.inputs["Factor"].default_value = 1.0
    colour_in = [s for s in mix.inputs if s.type == "RGBA"]
    colour_out = next(s for s in mix.outputs if s.type == "RGBA")
    if socket.links:
        tree.links.new(socket.links[0].from_socket, colour_in[0])
    else:
        colour_in[0].default_value = socket.default_value
    tree.links.new(attribute.outputs["Color"], colour_in[1])
    tree.links.new(colour_out, socket)


def apply():
    owners = {}
    for obj in bpy.data.objects:
        if obj.type == "MESH" and any(m and m.name in LOOKS for m in obj.data.materials):
            owners.setdefault(obj.data, obj)
    for mesh, obj in owners.items():
        if mesh.users == 1:
            _subdivide_long_edges(mesh)
        seed = Vector((0, 0, 0)) if mesh.users == 1 else noise.random_unit_vector() * 50
        _paint(mesh, obj.matrix_world, seed)
    for name in LOOKS:
        if material := bpy.data.materials.get(name):
            _multiply_in_material(material)
    return len(owners)
