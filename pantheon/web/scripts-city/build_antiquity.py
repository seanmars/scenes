"""Builds assets/city/antiquity.glb and antiquity.json, the surroundings about AD 126 as a reconstruction hypothesis.

blender -b --factory-startup -P scripts-city/build_antiquity.py
"""

import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import city_kit
import ancient_city
import ancient_forum
import ancient_order as A
import ancient_relief
import ancient_statue
import facades
import roofs
import skyline
from build_report import report
from city_plan import GROUND

LABELS = [
    dict(name="Porticus", x=26, y=-100, z=9), dict(name="Ara", x=0, y=-98, z=3), dict(name="Saepta Julia", x=-60, y=-40, z=11),
    dict(name="Thermae Agrippae", x=0, y=78, z=17), dict(name="Stagnum Agrippae", x=191, y=149, z=1), dict(name="Thermae Neronianae", x=170, y=-92, z=22),
    dict(name="Stadium Domitiani", x=336, y=-30, z=15), dict(name="Theatrum Pompei", x=236, y=352, z=28), dict(name="Mausoleum Augusti", x=90, y=-800, z=43),
    dict(name="Capitolium", x=-330, y=640, z=60), dict(name="Templum Matidiae", x=-160, y=-128, z=22),
]


def make_meshes(ctx):
    meshes = [
        A.column("ancient_column", ancient_forum.COLUMN_H, 0.80),
        A.column_low("ancient_column_low", ancient_forum.COLUMN_H, 0.80),
        ancient_statue.figure("statue_toga", A.STONE),
        ancient_statue.figure("statue_matron", A.STONE, female=True),
        ancient_statue.figure("statue_bronze", A.BRONZE, raised=True, bearded=True, tint=(1.0, 0.92, 0.74)),
        skyline.umbrella_pine(),
        skyline.cypress(),
    ]
    ctx.meshes.update({mesh.name: mesh for mesh in meshes})


def main():
    started = time.time()
    city_kit.reset_scene()
    roofs.SOFFIT = "stucco"
    skyline.WOOD = "stucco"
    ctx = facades.CityContext({}, {})
    make_meshes(ctx)
    ancient_forum.build(ctx)
    ancient_city.build(ctx)
    ancient_relief.build().to_object("Relief", smooth_angle=50)
    report()
    city_kit.export_glb(city_kit.OUT / "antiquity.glb")
    city_kit.write_json(city_kit.OUT / "antiquity.json", dict(waters=ctx.waters, landmarks=LABELS, ground=GROUND, note="Reconstruction hypothesis, about AD 126"))
    print(f"BUILT in {time.time() - started:.0f}s, {(city_kit.OUT / 'antiquity.glb').stat().st_size / 1e6:.1f} MB")


main()
