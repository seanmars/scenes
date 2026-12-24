"""Bake light transport to probes with Cycles. Every condition is one lamp set-up with unit strength.

blender -b ../pantheon.blend -P tools/bake_light.py -- --probes <npz> --city <glb> --out <folder> --part 0/1 [--only name]
Azimuth 0 is the facade side (-Y), 90 is -X (east). Directions that the sun and moon never reach over Rome are skipped.
Ambient cubes: six small quads per probe, one texel each, in the order +X -X +Y -Y +Z -Z of three.js axes.
"""

import argparse
import json
import math
import sys
import time
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector

WIDTH = 1024
AXES = np.array([(1, 0, 0), (-1, 0, 0), (0, 0, 1), (0, 0, -1), (0, -1, 0), (0, 1, 0)], np.float32)
SUN_AZIMUTHS = [15 * k for k in range(24)]
SUN_ELEVATIONS = [3, 10, 20, 32, 45, 58, 72]
REACHABLE_FROM_AZIMUTH = {3: 0, 10: 0, 20: 45, 32: 45, 45: 60, 58: 75, 72: 90}


def arguments():
    parser = argparse.ArgumentParser()
    parser.add_argument("--probes")
    parser.add_argument("--city")
    parser.add_argument("--out")
    parser.add_argument("--part", default="0/1")
    parser.add_argument("--only", default="")
    return parser.parse_args(sys.argv[sys.argv.index("--") + 1:])


def conditions():
    suns = [dict(kind="sun", name=f"sun_{a:03d}_{e:02d}", azimuth=a, elevation=e) for e in reversed(SUN_ELEVATIONS) for a in SUN_AZIMUTHS if REACHABLE_FROM_AZIMUTH[e] <= a <= 360 - REACHABLE_FROM_AZIMUTH[e]]
    suns.append(dict(kind="sun", name="sun_000_90", azimuth=0, elevation=90))
    suns.append(dict(kind="sun", name="sun_cal", azimuth=0, elevation=90))
    skies = [dict(kind="sky", name=f"sky_{k}", lobe=k) for k in ("px", "nx", "up", "pz", "nz")]
    lamps = [dict(kind="lamp", name=f"lamp_{k}", lamp=k) for k in ("dome", "altar", "facade", "portico", "street")]
    return skies + lamps + suns


def prepare_scene():
    scene = bpy.data.scenes["Exterior"]
    bpy.context.window.scene = scene
    for obj in list(scene.objects):
        if obj.type in {"LIGHT", "CAMERA"}:
            bpy.data.objects.remove(obj)
    preferences = bpy.context.preferences.addons["cycles"].preferences
    preferences.compute_device_type = "OPTIX"
    preferences.get_devices()
    for device in preferences.devices:
        device.use = device.type == "OPTIX"
    scene.render.engine = "CYCLES"
    cycles = scene.cycles
    cycles.device = "GPU"
    cycles.use_adaptive_sampling = False
    cycles.use_denoising = False
    cycles.max_bounces, cycles.diffuse_bounces, cycles.glossy_bounces = 10, 10, 2
    cycles.sample_clamp_indirect = 0
    cycles.sample_clamp_direct = 0
    cycles.blur_glossy = 2.0
    cycles.caustics_reflective = False
    cycles.caustics_refractive = False
    scene.render.use_persistent_data = True
    scene.world = bpy.data.worlds.new("Bake")
    scene.world.use_nodes = True
    return scene


def import_city(path):
    bpy.ops.import_scene.gltf(filepath=str(Path(path).resolve()))
    for material in bpy.data.materials:
        if material.name.split(".")[0] in {"stucco", "city_far"} and material.node_tree:
            shader = next((n for n in material.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
            if shader and not shader.inputs["Base Color"].links:
                shader.inputs["Base Color"].default_value = (0.52, 0.38, 0.26, 1)


def probe_object(positions, name):
    count = len(positions)
    normals = np.tile(AXES, (count, 1))
    centres = np.repeat(np.stack([positions[:, 0], -positions[:, 2], positions[:, 1]], 1), 6, axis=0)
    helper = np.where(np.abs(normals[:, 2:]) > 0.5, [[1.0, 0, 0]], [[0, 0, 1.0]])
    tangent = np.cross(helper, normals)
    bitangent = np.cross(normals, tangent)
    signs = [(-1, -1), (1, -1), (1, 1), (-1, 1)]
    vertices = np.stack([centres + 0.004 * (a * tangent + b * bitangent) for a, b in signs], 1).reshape(-1, 3)
    faces = np.arange(count * 24).reshape(-1, 4)
    height = math.ceil(count * 6 / WIDTH)
    texel = np.arange(count * 6)
    corner = np.array([(0, 0), (1, 0), (1, 1), (0, 1)], np.float32)
    uv = (np.stack([texel % WIDTH, texel // WIDTH], 1)[:, None] + corner[None]) / np.array([WIDTH, height])

    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(vertices.tolist(), [], faces.tolist())
    mesh.uv_layers.new(name="Bake").data.foreach_set("uv", uv.astype(np.float32).ravel())
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    for flag in ("visible_camera", "visible_diffuse", "visible_glossy", "visible_transmission", "visible_shadow"):
        setattr(obj, flag, False)
    image = bpy.data.images.new(name, WIDTH, height, alpha=False, float_buffer=True)
    image.colorspace_settings.name = "Non-Color"
    material = bpy.data.materials.new(name)
    material.use_nodes = True
    node = material.node_tree.nodes.new("ShaderNodeTexImage")
    node.image = image
    material.node_tree.nodes.active = node
    mesh.materials.append(material)
    return obj, image


def add_light(name, kind, location, energy, colour=(1, 1, 1), **settings):
    light = bpy.data.lights.new(name, kind)
    light.energy, light.color = energy, colour
    obj = bpy.data.objects.new(name, light)
    obj.location = location
    aim = settings.pop("aim", None)
    if aim is not None:
        obj.rotation_euler = (Vector(aim) - Vector(location)).to_track_quat("-Z", "Y").to_euler()
    for key, value in settings.items():
        setattr(light, key, value)
    bpy.context.scene.collection.objects.link(obj)
    return obj


def sun(condition):
    a, e = math.radians(condition["azimuth"]), math.radians(condition["elevation"])
    direction = Vector((-math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e)))
    obj = add_light("BakeSun", "SUN", direction * 100, 1.0, aim=(0, 0, 0))
    obj.data.angle = math.radians(1.5)
    return [obj]


def sky(lobe):
    tree = bpy.context.scene.world.node_tree
    nodes, links = tree.nodes, tree.links
    nodes.clear()
    coordinate = nodes.new("ShaderNodeTexCoord")
    split = nodes.new("ShaderNodeSeparateXYZ")
    links.new(coordinate.outputs["Generated"], split.inputs[0])
    axis, sign = {"px": ("X", 1), "nx": ("X", -1), "up": ("Z", 1), "pz": ("Y", -1), "nz": ("Y", 1)}[lobe]

    def math_node(operation, a, b=None):
        node = nodes.new("ShaderNodeMath")
        node.operation = operation
        for socket, value in zip(node.inputs, (a, b)):
            if value is None:
                continue
            if isinstance(value, (int, float)):
                socket.default_value = value
            else:
                links.new(value, socket)
        return node.outputs[0]

    along = math_node("MAXIMUM", math_node("MULTIPLY", split.outputs[axis], sign), 0.0)
    above = math_node("GREATER_THAN", split.outputs["Z"], 0.0)
    strength = math_node("MULTIPLY", math_node("MULTIPLY", along, along), above)
    background = nodes.new("ShaderNodeBackground")
    background.inputs["Color"].default_value = (1, 1, 1, 1)
    links.new(strength, background.inputs["Strength"])
    output = nodes.new("ShaderNodeOutputWorld")
    links.new(background.outputs[0], output.inputs[0])


def black_world():
    tree = bpy.context.scene.world.node_tree
    tree.nodes.clear()


def polar(r, azimuth, z):
    a = math.radians(azimuth)
    return r * math.sin(a), -r * math.cos(a), z


def lamp(name, city_json):
    warm, neutral = (1.0, 0.70, 0.42), (1.0, 0.86, 0.68)
    made = []
    if name == "dome":
        for k in range(32):
            azimuth = 11.25 * k + 5.6
            made.append(add_light("L", "SPOT", polar(20.6, azimuth, 13.35), 600, neutral, aim=polar(8, azimuth, 40), spot_size=math.radians(110), spot_blend=0.9, shadow_soft_size=0.25))
    elif name == "altar":
        for azimuth in (45, 90, 135, 225, 270, 315):
            made.append(add_light("L", "POINT", polar(23.6, azimuth, 9.6), 500, warm, shadow_soft_size=0.4))
        for x in (-2.6, 2.6):
            made.append(add_light("L", "POINT", (x, 23.2, 3.4), 160, warm, shadow_soft_size=0.3))
        made.append(add_light("L", "SPOT", (0, 21.2, 12.2), 900, warm, aim=(0, 25.5, 12.0), spot_size=math.radians(150), spot_blend=1.0, shadow_soft_size=0.3))
        for azimuth in (22.5, 67.5, 112.5, 157.5, 202.5, 247.5, 292.5, 337.5):
            made.append(add_light("L", "SPOT", polar(17.4, azimuth, 0.6), 260, warm, aim=polar(21.5, azimuth, 5.0), spot_size=math.radians(75), spot_blend=0.8, shadow_soft_size=0.2))
    elif name == "facade":
        for x in (-26, -13, 0, 13, 26):
            made.append(add_light("L", "SPOT", (x, -76, 9.0), 14000, neutral, aim=(x * 0.5, -48, 17.5), spot_size=math.radians(62), spot_blend=0.8, shadow_soft_size=0.4))
        for azimuth in range(60, 301, 24):
            made.append(add_light("L", "SPOT", polar(36.5, azimuth, 0.6), 3200, neutral, aim=polar(28, azimuth, 20), spot_size=math.radians(95), spot_blend=0.9, shadow_soft_size=0.3))
        for azimuth in range(0, 360, 30):
            made.append(add_light("L", "SPOT", polar(27.0, azimuth, 31.8), 1500, neutral, aim=polar(12, azimuth, 41), spot_size=math.radians(110), spot_blend=0.9, shadow_soft_size=0.3))
    elif name == "portico":
        for x in (-11.45, 11.45):
            made.append(add_light("L", "SPOT", (x, -40.6, 0.4), 1500, warm, aim=(x, -33, 9), spot_size=math.radians(120), spot_blend=0.9, shadow_soft_size=0.3))
        for x in (-4.6, 4.6):
            for y in (-46, -41, -36.5):
                made.append(add_light("L", "SPOT", (x, y, 0.4), 900, warm, aim=(x * 0.6, y + 1, 18), spot_size=math.radians(100), spot_blend=0.9, shadow_soft_size=0.3))
        made.append(add_light("L", "POINT", (0, -31.4, 10.2), 700, warm, shadow_soft_size=0.4))
    elif name == "street":
        for spot in city_json.get("lamps", []):
            made.append(add_light("L", "POINT", (spot["x"], spot["y"], spot["z"]), 260, warm, shadow_soft_size=0.25))
    return made


def bake(obj, image, samples, passes):
    scene = bpy.context.scene
    scene.cycles.samples = samples
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.bake(type="DIFFUSE", pass_filter=passes, margin=0, use_clear=True, save_mode="INTERNAL")
    pixels = np.empty(image.size[0] * image.size[1] * 4, np.float32)
    image.pixels.foreach_get(pixels)
    return pixels.reshape(-1, 4)[:, :3]


def main():
    args = arguments()
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    archive = np.load(args.probes)
    positions = archive["positions"]
    first = json.loads(str(archive["volumes"]))[0]["dims"]
    inner_count = int(archive["mask"][:first[0] * first[1] * first[2]].sum())
    prepare_scene()
    import_city(args.city)
    city_json_path = Path(args.city).with_name("city.json")
    city_json = json.loads(city_json_path.read_text("utf-8")) if city_json_path.exists() else {}
    targets = [(*probe_object(positions[:inner_count], "ProbesInner"), inner_count, 512), (*probe_object(positions[inner_count:], "ProbesOuter"), len(positions) - inner_count, 128)]
    part, parts = map(int, args.part.split("/"))
    jobs = [c for c in conditions() if not args.only or c["name"] in args.only.split(",")][part::parts]
    for condition in jobs:
        target = out / f"{condition['name']}.npy"
        if target.exists():
            continue
        started = time.time()
        lights = []
        black_world()
        if condition["kind"] == "sun":
            lights, passes = sun(condition), {"INDIRECT"} if condition["name"] != "sun_cal" else {"DIRECT"}
        elif condition["kind"] == "sky":
            sky(condition["lobe"])
            passes = {"DIRECT", "INDIRECT"}
        else:
            lights, passes = lamp(condition["lamp"], city_json), {"DIRECT", "INDIRECT"}
        boost = 1 if condition["kind"] == "sun" else 3
        values = np.concatenate([bake(obj, image, samples * boost, passes)[:count * 6] for obj, image, count, samples in targets])
        np.save(target, (values * math.pi).astype(np.float32))
        for light in lights:
            data = light.data
            bpy.data.objects.remove(light)
            bpy.data.lights.remove(data)
        print(f"BAKED {condition['name']} {time.time() - started:.1f}s mean {values.mean():.5f} max {values.max():.3f} black {(values.sum(1) == 0).mean():.3f}", flush=True)


main()
