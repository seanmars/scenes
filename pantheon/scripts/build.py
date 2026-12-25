"""Build parts, check them, render previews, and optionally save .blend / .glb.

blender -b --factory-startup -P scripts/build.py -- --parts portico,block --views front,corner --prefix portico
"""

import argparse
import importlib
import json
import sys
import time
from pathlib import Path

import bpy
import numpy as np

SCRIPTS = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPTS))
sys.dont_write_bytecode = True

import kit
import stage
import weathering

ALL_PARTS = ["floor", "interior_lower", "interior_upper", "drum_dome", "block", "portico", "site", "fit_apse", "fit_furniture", "fit_west", "fit_south", "fit_east_tombs", "fit_east_joseph"]


def triple(text):
    return tuple(float(v) for v in text.split(","))


def parse():
    parser = argparse.ArgumentParser()
    parser.add_argument("--parts", default="all")
    parser.add_argument("--views", default="")
    parser.add_argument("--cam", type=triple)
    parser.add_argument("--look", type=triple)
    parser.add_argument("--lens", type=float, default=35)
    parser.add_argument("--clip", type=float, default=0.1)
    parser.add_argument("--light", choices=["ext", "int"], default=None)
    parser.add_argument("--res", default="960x600")
    parser.add_argument("--samples", type=int, default=40)
    parser.add_argument("--prefix", default="wip")
    parser.add_argument("--out", default=str(kit.ROOT / "renders" / "wip"))
    parser.add_argument("--weather", action="store_true")
    parser.add_argument("--save")
    parser.add_argument("--glb")
    return parser.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])


def check(objects):
    meshes = {o.data for o in objects if o.type == "MESH"}
    problems, unique, drawn = [], 0, 0
    for mesh in meshes:
        triangles = sum(len(p.vertices) - 2 for p in mesh.polygons)
        unique += triangles
        drawn += triangles * sum(1 for o in objects if o.data == mesh)
        coords = np.empty(len(mesh.vertices) * 3, dtype=np.float32)
        mesh.vertices.foreach_get("co", coords)
        if not np.isfinite(coords).all():
            problems.append(f"{mesh.name}: non-finite vertices")
        if not mesh.materials:
            problems.append(f"{mesh.name}: no material")
        layer = mesh.uv_layers.active
        if layer is None:
            problems.append(f"{mesh.name}: no UV layer")
            continue
        uv = np.empty(len(mesh.loops) * 2, dtype=np.float32)
        layer.data.foreach_get("uv", uv)
        uv = uv.reshape(-1, 2)
        starts = np.array([p.loop_start for p in mesh.polygons])
        flat = 0
        for polygon, start in zip(mesh.polygons, starts):
            corner = uv[start:start + polygon.loop_total]
            x, y = corner[:, 0], corner[:, 1]
            area = abs(np.dot(x, np.roll(y, -1)) - np.dot(y, np.roll(x, -1))) / 2
            if area < 1e-12 and polygon.area > 1e-5:
                flat += 1
        if flat:
            problems.append(f"{mesh.name}: {flat} faces with zero UV area")
    missing = sorted({s.name for m in meshes for s in m.materials if s and not (kit.PBR_DIR / f"{s.name}_albedo.jpg").exists()})
    return dict(objects=len(objects), meshes=len(meshes), unique_triangles=unique, drawn_triangles=drawn, problems=problems, untextured=missing)


def main():
    args = parse()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    names = ALL_PARTS if args.parts == "all" else [p for p in args.parts.split(",") if p]
    for name in names:
        started = time.time()
        before = set(bpy.data.objects)
        importlib.import_module(f"parts.{name}").build()
        report = check([o for o in bpy.data.objects if o not in before])
        print(f"PART {name} {time.time() - started:.1f}s {json.dumps(report)}", flush=True)
    bpy.context.view_layer.update()
    if args.weather:
        started = time.time()
        print(f"WEATHERED {weathering.apply()} meshes in {time.time() - started:.1f}s", flush=True)

    stage.configure_render(tuple(int(v) for v in args.res.split("x")), args.samples)
    shots = {v: dict(stage.VIEWS[v]) for v in args.views.split(",") if v}
    if args.cam:
        shots["custom"] = dict(cam=args.cam, look=args.look, lens=args.lens, light=args.light or "ext")
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    for name, shot in shots.items():
        stage.light(args.light or shot.pop("light", "ext"))
        shot.pop("light", None)
        stops = shot.pop("exposure", 0.0)
        stage.camera(clip=args.clip, **shot)
        stage.render(out / f"{args.prefix}_{name}.png", stops=stops)
    if args.glb:
        path = Path(args.glb).resolve()
        bpy.ops.export_scene.gltf(filepath=str(path), export_format="GLB", export_image_format="JPEG", export_vertex_color="MATERIAL", export_cameras=False, export_lights=False)
        print(f"GLB {path} {path.stat().st_size / 1e6:.0f} MB", flush=True)
    if args.save:
        stage.present()
        path = Path(args.save).resolve()
        bpy.ops.wm.save_as_mainfile(filepath=str(path), compress=True, relative_remap=True)
        bpy.ops.file.make_paths_relative()
        bpy.ops.wm.save_mainfile(compress=True)
        print(f"BLEND {path} {path.stat().st_size / 1e6:.0f} MB", flush=True)


main()
