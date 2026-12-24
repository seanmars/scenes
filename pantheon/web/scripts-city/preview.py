"""Cycles previews of the exported city.glb together with the building.

blender -b --factory-startup -P scripts-city/preview.py -- view[,view...] [--size 1600x900] [--samples 48] [--alone] [--tag name]
"""

import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import city_kit
import bpy
import kit
from mathutils import Vector

VIEWS = {
    "fountain_north": dict(cam=(12, -104, 1.6), look=(0, -40, 14), lens=24, sun=(48, 235)),
    "east_row": dict(cam=(-13, -46, 1.8), look=(-30, -90, 8), lens=24, sun=(45, 140)),
    "north_row": dict(cam=(0, -60, 1.6), look=(0, -110, 9), lens=26, sun=(42, 212)),
    "west_row": dict(cam=(10, -62, 1.7), look=(36, -88, 7), lens=24, sun=(40, 228)),
    "aerial": dict(cam=(-72, -150, 85), look=(0, -40, 5), lens=30, sun=(43, 235)),
    "aerial_south": dict(cam=(95, 120, 80), look=(0, -10, 8), lens=26, sun=(43, 235)),
    "dome_view": dict(cam=(0, -14, 52), look=(60, -140, 10), lens=24, sun=(30, 235)),
    "high_west": dict(cam=(0, 60, 95), look=(200, -40, 0), lens=24, sun=(30, 235)),
    "minerva": dict(cam=(-30, 38.5, 1.7), look=(-70, 38.5, 9), lens=26, sun=(40, 130)),
    "rotonda_street": dict(cam=(32, -52, 1.7), look=(36, 20, 7), lens=22, sun=(50, 200)),
    "south_street": dict(cam=(30, 36, 1.7), look=(-30, 45, 7), lens=22, sun=(50, 120)),
    "facade_close": dict(cam=(-26, -96, 1.7), look=(-30, -108.5, 6.5), lens=30, sun=(42, 212)),
    "facade_mid": dict(cam=(4, -96, 5), look=(2, -108, 9), lens=40, sun=(42, 212)),
    "basin": dict(cam=(6.5, -72.5, 1.7), look=(0, -80, 2.2), lens=32, sun=(44, 215)),
    "basin_low": dict(cam=(-5.2, -74.8, 1.5), look=(0.3, -80, 1.7), lens=32, sun=(44, 215)),
    "obelisk": dict(cam=(9, -70, 1.7), look=(0, -80, 7.0), lens=32, sun=(44, 215)),
    "mask": dict(cam=(2.4, -75.0, 1.7), look=(0, -78.6, 1.5), lens=50, sun=(44, 170)),
    "cafe": dict(cam=(-18, -74, 1.7), look=(-33, -84, 2.5), lens=26, sun=(46, 130)),
    "cafe_west": dict(cam=(20, -84, 1.7), look=(33, -94, 2.6), lens=26, sun=(46, 235)),
    "portico_out": dict(cam=(4.6, -45, 1.7), look=(0, -80, 6.5), lens=22, sun=(46, 215)),
    "hills": dict(cam=(0, 0, 60), look=(420, -330, 40), lens=30, sun=(24, 235)),
    "threshold": dict(cam=(-29, -72, 1.4), look=(2, -32, 13), lens=20, sun=(44, 215)),
    "entrance": dict(cam=(0, -62, 1.7), look=(0, -40, 7), lens=22, sun=(44, 215)),
    "ad_gate": dict(cam=(0, -143, 1.7), look=(0, -50, 9), lens=26, sun=(46, 232)),
    "ad_court": dict(cam=(-19, -126, 1.7), look=(4, -50, 9.5), lens=24, sun=(46, 232)),
    "ad_walk": dict(cam=(29.4, -132, 1.6), look=(27.5, -60, 3.6), lens=22, sun=(40, 95)),
    "ad_out": dict(cam=(4.6, -45, 1.7), look=(0, -98, 4.0), lens=24, sun=(46, 215)),
    "ad_altar": dict(cam=(6.5, -106.5, 1.7), look=(0, -98, 1.4), lens=32, sun=(46, 300)),
    "ad_statue": dict(cam=(22.6, -62.6, 1.9), look=(26, -60.0, 2.4), lens=34, sun=(44, 250)),
    "ad_matron": dict(cam=(22.6, -75.6, 1.9), look=(26, -73.3, 2.5), lens=40, sun=(44, 250)),
    "ad_bronze": dict(cam=(17.6, -58.6, 1.7), look=(22.6, -53, 3.2), lens=32, sun=(44, 290)),
    "ad_corner": dict(cam=(9, -124, 1.7), look=(28, -141, 6.5), lens=26, sun=(44, 215)),
    "ad_eagle": dict(cam=(0, -78, 14), look=(0, -48.5, 20.2), lens=85, sun=(44, 305)),
    "ad_aerial": dict(cam=(-95, -205, 105), look=(0, -50, 0), lens=28, sun=(43, 235)),
    "ad_south": dict(cam=(140, 230, 95), look=(10, 20, 5), lens=28, sun=(43, 235)),
    "ad_lake": dict(cam=(196, 236, 3), look=(150, 60, 14), lens=26, sun=(36, 250)),
    "ad_saepta": dict(cam=(-37, -40, 1.7), look=(-44, 40, 7), lens=24, sun=(50, 120)),
    "ad_dome": dict(cam=(0, 0, 50), look=(120, -400, 20), lens=26, sun=(32, 235)),
    "ad_rear": dict(cam=(-22, 39, 1.7), look=(20, 60, 8), lens=22, sun=(50, 60)),
    "kiosk": dict(cam=(15, -64, 1.7), look=(26, -58, 2.0), lens=30, sun=(46, 215)),
}


def option(args, name, default):
    return args[args.index(name) + 1] if name in args else default


def image_node(nodes, path, colour):
    node = nodes.new("ShaderNodeTexImage")
    node.image = bpy.data.images.load(str(path), check_existing=True)
    if not colour:
        node.image.colorspace_settings.name = "Non-Color"
    return node


def texture_path(name, kind):
    for folder in (city_kit.OUT / "textures", kit.PBR_DIR):
        path = folder / f"{name}_{kind}.jpg"
        if path.exists():
            return path
    return None


def dress(mat, attribute):
    tree = mat.node_tree
    nodes, links = tree.nodes, tree.links
    shader = next(n for n in nodes if n.type == "BSDF_PRINCIPLED")
    name = mat.name.split(".")[0]
    for link in list(shader.inputs["Base Color"].links):
        links.remove(link)
    colour = nodes.new("ShaderNodeVertexColor")
    colour.layer_name = attribute
    if name in ("window_glass", "shop_glass"):
        shader.inputs["Base Color"].default_value = (0.02, 0.022, 0.025, 1)
    elif albedo := texture_path(name, "albedo"):
        mix = nodes.new("ShaderNodeVectorMath")
        mix.operation = "MULTIPLY"
        links.new(image_node(nodes, albedo, True).outputs["Color"], mix.inputs[0])
        links.new(colour.outputs["Color"], mix.inputs[1])
        links.new(mix.outputs[0], shader.inputs["Base Color"])
    if rough := texture_path(name, "roughness"):
        links.new(image_node(nodes, rough, False).outputs["Color"], shader.inputs["Roughness"])
    if normal := texture_path(name, "normal"):
        bump = nodes.new("ShaderNodeNormalMap")
        links.new(image_node(nodes, normal, False).outputs["Color"], bump.inputs["Color"])
        links.new(bump.outputs["Normal"], shader.inputs["Normal"])


def load_city(name):
    before, known = set(bpy.data.objects), set(bpy.data.materials)
    bpy.ops.import_scene.gltf(filepath=str(city_kit.OUT / f"{name}.glb"))
    fresh = set(bpy.data.objects) - before
    meshes = {o.data for o in fresh if o.type == "MESH"}
    attribute = next(iter(meshes)).color_attributes[0].name
    for mat in set(bpy.data.materials) - known:
        dress(mat, attribute)
    print("IMPORTED", len(fresh), "objects", len(meshes), "meshes")


def sun_and_sky(stage, scene, elevation, azimuth):
    stage._sun(scene, elevation, azimuth, 5.4)
    stage._sky(scene, elevation, azimuth, 0.12)
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - Medium High Contrast"
    scene.view_settings.exposure = 0.35


def main():
    args = sys.argv[sys.argv.index("--") + 1 :]
    size = tuple(int(v) for v in option(args, "--size", "1600x900").split("x"))
    tag = option(args, "--tag", "")
    if "--alone" in args:
        bpy.ops.wm.read_factory_settings(use_empty=True)
    else:
        bpy.ops.wm.open_mainfile(filepath=str(kit.ROOT / "pantheon.blend"))
        bpy.context.window.scene = bpy.data.scenes["Exterior"]
    import stage
    scene = bpy.context.scene
    load_city(option(args, "--file", "antiquity" if args[0].startswith("ad_") else "city"))
    stage.configure_render(size, int(option(args, "--samples", "48")), scene)
    if ground := bpy.data.objects.get(f"DistantGround_{scene.name}"):
        ground.hide_render = True
    for name in args[0].split(","):
        view = VIEWS[name]
        sun_and_sky(stage, scene, *view["sun"])
        stage.camera(view["cam"], view["look"], view["lens"], scene=scene).data.clip_end = 12000
        stage.render(city_kit.WEB / "shots" / f"city_{name}{tag}.png", scene)


main()
