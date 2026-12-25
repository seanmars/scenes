"""Bake light transport to probes with Cycles. Every condition is one lamp set-up with unit strength.

blender -b ../pantheon.blend -P tools/bake_light.py -- --probes <npz> --surroundings <folder> --out <folder> --part 0/1 [--only name]
Azimuth 0 is the facade side (-Y), 90 is -X (east). Directions that the sun and moon never reach over Rome are skipped.
The eras share this light, so only the landscape stands around the building. piazza.json gives the street lamps.
The lamps inside follow today's lighting: ref/interior/apse.json (floodlights) and the hidden lamps named in the other files there.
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

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts"))
import dims as D

WIDTH = 1024
WARM, NEUTRAL, GOLDEN = (1.0, 0.70, 0.42), (1.0, 0.86, 0.68), (1.0, 0.80, 0.56)
AXES = np.array([(1, 0, 0), (-1, 0, 0), (0, 0, 1), (0, 0, -1), (0, -1, 0), (0, 1, 0)], np.float32)
SUN_AZIMUTHS = [15 * k for k in range(24)]
SUN_ELEVATIONS = [3, 10, 20, 32, 45, 58, 72]
REACHABLE_FROM_AZIMUTH = {3: 0, 10: 0, 20: 45, 32: 45, 45: 60, 58: 75, 72: 90}


def arguments():
    parser = argparse.ArgumentParser()
    parser.add_argument("--probes")
    parser.add_argument("--surroundings", type=Path)
    parser.add_argument("--out")
    parser.add_argument("--part", default="0/1")
    parser.add_argument("--only", default="")
    return parser.parse_args(sys.argv[sys.argv.index("--") + 1:])


def conditions():
    suns = [dict(kind="sun", name=f"sun_{a:03d}_{e:02d}", azimuth=a, elevation=e) for e in reversed(SUN_ELEVATIONS) for a in SUN_AZIMUTHS if REACHABLE_FROM_AZIMUTH[e] <= a <= 360 - REACHABLE_FROM_AZIMUTH[e]]
    suns.append(dict(kind="sun", name="sun_000_90", azimuth=0, elevation=90))
    suns.append(dict(kind="sun", name="sun_cal", azimuth=0, elevation=90))
    skies = [dict(kind="sky", name=f"sky_{k}", lobe=k) for k in ("px", "nx", "up", "pz", "nz")]
    lamps = [dict(kind="lamp", name=f"lamp_{k}", lamp=k) for k in ("dome", "altar", "icon", "facade", "portico", "street")]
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


def spot(location, aim, energy, colour, cone, size=0.1, blend=0.9):
    return add_light("L", "SPOT", location, energy, colour, aim=aim, spot_size=math.radians(cone), spot_blend=blend, shadow_soft_size=size)


def point(location, energy, colour=WARM, size=0.1):
    return add_light("L", "POINT", location, energy, colour, shadow_soft_size=size)


def dome_floodlights():
    """Pairs of floodlights on the cornice under the dome, seen at azimuth 132 and 228, aimed up at the coffers."""
    cornice = D.Z_SPRINGING + 0.2
    for k in range(8):
        azimuth = 45 * k + (3 if k > 4 else -3 if 0 < k < 4 else 6)
        for side in (-22, 22):
            yield spot(polar(20.9, azimuth + side / 30, cornice), polar(9, azimuth + 180 + side, 38), 2600, GOLDEN, 105, 0.12)


WASHED_AZIMUTHS = (45.0, 225.0, 270.0, 315.0)


def chapel_lamps():
    """Hidden behind the architrave over the two free columns of every chapel. In four of them they wash the upper wall in golden light."""
    for azimuth in D.EXEDRA_SEMICIRCULAR_AZIMUTHS + D.EXEDRA_TRAPEZOID_AZIMUTHS:
        colour, energy, height = (GOLDEN, 380, 9.6) if azimuth in WASHED_AZIMUTHS else (WARM, 420, 5.5)
        for side in (-1, 1):
            place = polar(D.EXEDRA_COLUMN_R + 0.95, azimuth + side * D.EXEDRA_COLUMN_OFFSET_ANGLE, D.Z_INNER_CORNICE_BOTTOM + 0.35)
            yield spot(place, polar(25.8, azimuth + side * 3, height), energy, colour, 150, 0.12, 1.0)


def aedicule_lamps():
    """Hidden behind the architrave of every aedicule, aimed down at the niche."""
    for azimuth in D.AEDICULE_TRIANGULAR_AZIMUTHS + D.AEDICULE_SEGMENTAL_AZIMUTHS:
        for side in (-1, 1):
            yield spot(polar(D.ROTUNDA_R - 0.62, azimuth + side * 1.9, 6.05), polar(D.ROTUNDA_R + 0.3, azimuth, 3.2), 70, WARM, 120, 0.05, 1.0)


def apse_lamps():
    """On the cornice of the apse for the mosaic, on the main cornice for the high altar."""
    for side in (-1, 1):
        yield spot((side * 3.75, D.APSE_CENTRE_R + 0.7, D.Z_ARCH_SPRINGING + 0.25), (-side * 1.0, D.APSE_CENTRE_R + 3.6, D.Z_ARCH_SPRINGING + 3.2), 360, WARM, 140, 0.1, 1.0)
        yield spot(polar(20.2, D.APSE_AZIMUTH + side * 33, D.Z_INNER_CORNICE_TOP + 0.45), (0, 19.2, 2.4), 1100, WARM, 32, 0.1)


def constant_lamps():
    """Burn all day: two upright strips hidden in the marble frame of the icon over the high altar, one lamp behind the sill of Raphael's tomb."""
    yield point(polar(21.05, 247.5, 0.45), 6, WARM, 0.04)
    for side in (-1, 1):
        yield add_light("L", "AREA", (side * 0.47, 26.02, 7.10), 4, (1.0, 0.72, 0.38), aim=(0, 26.25, 7.12), shape="RECTANGLE", size=0.04, size_y=0.7)


def tomb_lamps():
    """The hanging lamps of the royal tombs. Each light hangs just below its glass."""
    yield point((-23.75, 0.0, 6.75), 60, WARM, 0.3)
    yield point((-25.45, 0.0, 1.75), 8, WARM, 0.04)
    yield point((22.12, -0.05, 8.05), 30, WARM, 0.05)
    for y in (-3.10, 3.01):
        yield point((21.91, y, 5.2), 30, WARM, 0.05)


def small_spots():
    """The spot on the sill of the Coronation of the Virgin and the one on a bracket in the Clemenza chapel."""
    yield spot((19.98, -8.36, 2.18), (20.6, -8.53, 5.0), 45, NEUTRAL, 80, 0.03)
    yield spot((14.56, 21.02, 3.22), (18.3, 18.3, 3.7), 160, WARM, 45, 0.03)


def facade_lamps():
    for x in (-26, -13, 0, 13, 26):
        yield spot((x, -76, 9.0), (x * 0.5, -48, 17.5), 14000, NEUTRAL, 62, 0.4, 0.8)
    for azimuth in range(60, 301, 24):
        yield spot(polar(36.5, azimuth, 0.6), polar(28, azimuth, 20), 3200, NEUTRAL, 95, 0.3)
    for azimuth in range(0, 360, 30):
        yield spot(polar(27.0, azimuth, 31.8), polar(12, azimuth, 41), 1500, NEUTRAL, 110, 0.3)


def portico_lamps():
    for x in (-D.NICHE_X, D.NICHE_X):
        yield spot((x, -40.6, 0.4), (x, -33, 9), 1500, WARM, 120, 0.3)
    for x in (-4.6, 4.6):
        for y in (-46, -41, -36.5):
            yield spot((x, y, 0.4), (x * 0.6, y + 1, 18), 900, WARM, 100, 0.3)
    yield point((0, -31.4, 10.2), 700, WARM, 0.4)


def lamp(name, posts):
    if name == "street":
        return [point((post["x"], post["y"], post["z"]), 260, WARM, 0.25) for post in posts]
    sets = dict(dome=[dome_floodlights], altar=[chapel_lamps, aedicule_lamps, apse_lamps, tomb_lamps, small_spots], icon=[constant_lamps], facade=[facade_lamps], portico=[portico_lamps])
    return [light for lamps in sets[name] for light in lamps()]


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
    bpy.ops.import_scene.gltf(filepath=str((args.surroundings / "landscape.glb").resolve()))
    posts = json.loads((args.surroundings / "piazza.json").read_text("utf-8"))["lamps"]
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
            lights, passes = lamp(condition["lamp"], posts), {"DIRECT", "INDIRECT"}
        boost = 1 if condition["kind"] == "sun" else 3
        values = np.concatenate([bake(obj, image, samples * boost, passes)[:count * 6] for obj, image, count, samples in targets])
        partial = target.with_suffix(".part")
        with partial.open("wb") as handle:
            np.save(handle, (values * math.pi).astype(np.float32))
        partial.replace(target)
        for light in lights:
            data = light.data
            bpy.data.objects.remove(light)
            bpy.data.lights.remove(data)
        print(f"BAKED {condition['name']} {time.time() - started:.1f}s mean {values.mean():.5f} max {values.max():.3f} black {(values.sum(1) == 0).mean():.3f}", flush=True)


main()
