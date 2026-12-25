"""Cycles previews of the exported surroundings together with the building. Views that start with ad_ show AD 126.

blender -b --factory-startup -P scripts-surroundings/preview.py -- view[,view...] [--size 1600x900] [--samples 48] [--alone] [--tag name]
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import tint_kit
import bpy
import kit

VIEWS = {
    "fountain_north": dict(cam=(12, -104, 1.6), look=(0, -40, 14), lens=24, sun=(48, 235)),
    "basin": dict(cam=(6.5, -72.5, 1.7), look=(0, -80, 2.2), lens=32, sun=(44, 215)),
    "obelisk": dict(cam=(9, -70, 1.7), look=(0, -80, 7.0), lens=32, sun=(44, 215)),
    "mask": dict(cam=(2.4, -75.0, 1.7), look=(0, -78.6, 1.5), lens=50, sun=(44, 170)),
    "cafe": dict(cam=(-18, -74, 1.7), look=(-33, -84, 2.5), lens=26, sun=(46, 130)),
    "portico_out": dict(cam=(4.6, -45, 1.7), look=(0, -80, 6.5), lens=22, sun=(46, 215)),
    "kerb": dict(cam=(30, -60, 1.4), look=(90, -90, 5), lens=24, sun=(40, 215)),
    "aerial": dict(cam=(-72, -150, 85), look=(0, -40, 5), lens=30, sun=(43, 235)),
    "hills": dict(cam=(0, 0, 60), look=(420, -330, 40), lens=30, sun=(24, 235)),
    "ad_altar": dict(cam=(6.5, -106.5, 1.7), look=(0, -98, 1.4), lens=32, sun=(46, 300)),
    "ad_statue": dict(cam=(20.6, -77.1, 1.9), look=(24, -74.5, 2.4), lens=34, sun=(44, 250)),
    "ad_bronze": dict(cam=(17.6, -58.6, 1.7), look=(22.6, -53, 3.2), lens=32, sun=(44, 290)),
    "ad_eagle": dict(cam=(0, -78, 14), look=(0, -48.5, 20.2), lens=85, sun=(44, 305)),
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
    for folder in (tint_kit.OUT / "textures", kit.PBR_DIR):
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
    if albedo := texture_path(name, "albedo"):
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


def load_model(name):
    before, known = set(bpy.data.objects), set(bpy.data.materials)
    bpy.ops.import_scene.gltf(filepath=str(tint_kit.OUT / f"{name}.glb"))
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
    for name in ("landscape", "antiquity" if args[0].startswith("ad_") else "piazza"):
        load_model(name)
    stage.configure_render(size, int(option(args, "--samples", "48")), scene)
    if ground := bpy.data.objects.get(f"DistantGround_{scene.name}"):
        ground.hide_render = True
    for name in args[0].split(","):
        view = VIEWS[name]
        sun_and_sky(stage, scene, *view["sun"])
        stage.camera(view["cam"], view["look"], view["lens"], scene=scene).data.clip_end = 12000
        stage.render(tint_kit.WEB / "shots" / f"surroundings_{name}{tag}.png", scene)


main()
