"""Cameras, lighting and render settings."""

import math
import msvcrt
import time
from contextlib import contextmanager

import bpy
from mathutils import Vector

import kit

# exposure: stops more than the other views with the same light.
VIEWS = {
    "front": dict(cam=(0, -122, 5), look=(0, -30, 18.2), lens=42),
    "corner": dict(cam=(-40, -84, 3.0), look=(1, -34, 14.5), lens=30),
    "side": dict(cam=(-92, -52, 14), look=(0, -13, 17), lens=36),
    "aerial": dict(cam=(-72, -112, 78), look=(0, -13, 13), lens=36),
    "aerial_rear": dict(cam=(62, 84, 62), look=(0, 0, 16), lens=36),
    "rear": dict(cam=(34, 78, 5), look=(0, 0, 18), lens=30),
    "top": dict(cam=(0, -12, 170), look=(0, -11.9, 0), lens=48),
    "portico": dict(cam=(-13.6, -47.2, 1.8), look=(4.0, -31, 7.6), lens=18),
    "portico_roof": dict(cam=(0, -46.5, 2.0), look=(0, -39, 20), lens=18),
    "door": dict(cam=(0, -43.0, 2.0), look=(0, -28, 7.0), lens=24),
    "inscription": dict(cam=(-10, -66, 5), look=(-1, -49, 16.5), lens=50),
    "capital": dict(cam=(-20.5, -53.8, 12.2), look=(-15.9, -48.3, 13.4), lens=70),
    "interior": dict(cam=(0, -20.5, 1.75), look=(0, 10, 13.2), lens=15, light="int"),
    "interior_entrance": dict(cam=(0, 12.4, 1.75), look=(0, -12, 12.5), lens=15, light="int"),
    "interior_level": dict(cam=(-12, -13, 1.75), look=(9, 12, 7.4), lens=22, light="int"),
    "interior_up": dict(cam=(0, 0, 1.6), look=(0, 0.02, 40), lens=14, light="int"),
    "dome_inner": dict(cam=(0, -17, 3), look=(0, 9, 31), lens=17, light="int"),
    "attic": dict(cam=(-15, 0, 9), look=(20, 4, 17.0), lens=30, light="int"),
    "exedra": dict(cam=(4, 2, 1.8), look=(20, 0.5, 6.6), lens=24, light="int"),
    "apse": dict(cam=(0, 2, 1.8), look=(0, 22, 9.0), lens=24, light="int"),
    "semidome": dict(cam=(2.0, 21.0, 13.8), look=(-0.85, 25.6, 15.1), lens=40, light="int", exposure=2.3),
    "aedicule": dict(cam=(9.0, 5.5, 2.0), look=(20.0, 8.3, 5.0), lens=32, light="int"),
    "floor_top": dict(cam=(0, 0, 40), look=(0, 0.02, 0), lens=26, light="int"),
}


def _stage_collection(scene):
    name = f"Stage_{scene.name}"
    found = bpy.data.collections.get(name)
    if found is None:
        found = bpy.data.collections.new(name)
        scene.collection.children.link(found)
    return found


def _stage_object(scene, name, make_data):
    full_name = f"{name}_{scene.name}"
    obj = bpy.data.objects.get(full_name)
    if obj is None:
        obj = bpy.data.objects.new(full_name, make_data(full_name))
        _stage_collection(scene).objects.link(obj)
    return obj


def camera(cam, look, lens=35, clip=0.1, name="Preview", scene=None):
    scene = scene or bpy.context.scene
    obj = _stage_object(scene, name, bpy.data.cameras.new)
    obj.location = cam
    obj.rotation_euler = (Vector(look) - obj.location).to_track_quat("-Z", "Y").to_euler()
    obj.data.lens = lens
    obj.data.clip_start = clip
    obj.data.clip_end = 2000
    scene.camera = obj
    return obj


def _sun(scene, elevation, azimuth, strength):
    obj = _stage_object(scene, "Sun", lambda name: bpy.data.lights.new(name, "SUN"))
    source = kit.polar(math.cos(math.radians(elevation)), azimuth, math.sin(math.radians(elevation)))
    obj.rotation_euler = source.to_track_quat("Z", "Y").to_euler()
    obj.data.energy = strength
    obj.data.angle = math.radians(0.6)
    obj.data.color = (1.0, 0.95, 0.87)


def _sky(scene, elevation, azimuth, strength):
    name = f"Sky_{scene.name}"
    world = bpy.data.worlds.get(name) or bpy.data.worlds.new(name)
    world.use_nodes = True
    scene.world = world
    nodes, links = world.node_tree.nodes, world.node_tree.links
    background = next(n for n in nodes if n.type == "BACKGROUND")
    sky = next((n for n in nodes if n.type == "TEX_SKY"), None) or nodes.new("ShaderNodeTexSky")
    sky.sky_type = "MULTIPLE_SCATTERING"
    sky.sun_disc = False
    sky.sun_elevation = math.radians(elevation)
    sky.sun_rotation = math.radians(180 - azimuth)
    links.new(sky.outputs["Color"], background.inputs["Color"])
    background.inputs["Strength"].default_value = strength


def _interior_fill(scene, strength):
    obj = _stage_object(scene, "InteriorFill", lambda name: bpy.data.lights.new(name, "POINT"))
    obj.location = (0, 0, 16)
    obj.visible_camera = False
    obj.data.shadow_soft_size = 6.0
    obj.data.energy = strength
    obj.data.color = (1.0, 0.93, 0.84)


def _ground_mesh(name):
    mesh = bpy.data.meshes.new(name)
    ring = [kit.polar(r, a, -0.5) for r in (100, 6000) for a in range(0, 360, 10)]
    mesh.from_pydata(ring, [], [(i, 36 + i, 36 + (i + 1) % 36, (i + 1) % 36) for i in range(36)])
    material = bpy.data.materials.new(name)
    material.use_nodes = True
    shader = next(n for n in material.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    shader.inputs["Base Color"].default_value = (0.16, 0.155, 0.145, 1)
    shader.inputs["Roughness"].default_value = 1.0
    mesh.materials.append(material)
    return mesh


def light(kind="ext", scene=None):
    scene = scene or bpy.context.scene
    view = scene.view_settings
    view.view_transform = "AgX"
    _stage_object(scene, "DistantGround", _ground_mesh)
    if kind == "int":
        _sun(scene, 63, 330, 9.0)
        _sky(scene, 63, 330, 0.55)
        _interior_fill(scene, 400)
        view.look = "None"
        view.exposure = 3.1
    else:
        _sun(scene, 43, -48, 5.4)
        _sky(scene, 43, -48, 0.12)
        _interior_fill(scene, 0)
        view.look = "AgX - Medium High Contrast"
        view.exposure = 0.35


def present():
    """Two scenes that share the building: Exterior and Interior, each with its own light, exposure and cameras."""
    exterior = bpy.context.scene
    building = list(exterior.collection.children)
    exterior.name = "Exterior"
    interior = bpy.data.scenes.new("Interior")
    for part in building:
        interior.collection.children.link(part)
    for scene, kind, main in ((exterior, "ext", "corner"), (interior, "int", "interior")):
        configure_render((1920, 1200), 192, scene)
        light(kind, scene)
        for name, view in VIEWS.items():
            if view.get("light", "ext") == kind:
                camera(view["cam"], view["look"], view["lens"], name=f"Cam_{name}", scene=scene)
        scene.camera = bpy.data.objects[f"Cam_{main}_{scene.name}"]


def configure_render(resolution, samples, scene=None):
    scene = scene or bpy.context.scene
    scene.render.engine = "CYCLES"
    preferences = bpy.context.preferences.addons["cycles"].preferences
    preferences.compute_device_type = "OPTIX"
    preferences.get_devices()
    for device in preferences.devices:
        device.use = device.type == "OPTIX"
    scene.cycles.device = "GPU"
    scene.cycles.samples = samples
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = 0.03
    scene.cycles.use_denoising = True
    scene.cycles.denoiser = "OPENIMAGEDENOISE"
    scene.cycles.max_bounces = 8
    scene.cycles.diffuse_bounces = 5
    scene.cycles.sample_clamp_indirect = 6.0
    scene.render.resolution_x, scene.render.resolution_y = resolution
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"


@contextmanager
def gpu_turn():
    """Only one preview renders at a time across all agents."""
    path = kit.ROOT / "renders" / "wip" / ".gpu.lock"
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "a+") as handle:
        while True:
            try:
                handle.seek(0)
                msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
                break
            except OSError:
                time.sleep(0.5)
        try:
            yield
        finally:
            handle.seek(0)
            msvcrt.locking(handle.fileno(), msvcrt.LK_UNLCK, 1)


def render(path, scene=None, stops=0.0):
    scene = scene or bpy.context.scene
    scene.render.filepath = str(path)
    usual = scene.view_settings.exposure
    scene.view_settings.exposure = usual + stops
    with gpu_turn():
        started = time.time()
        bpy.ops.render.render(write_still=True, scene=scene.name)
    scene.view_settings.exposure = usual
    print(f"RENDERED {path} in {time.time() - started:.0f}s", flush=True)
