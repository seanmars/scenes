"""Builds assets/surroundings/antiquity.glb: pediment relief, altar and statues about AD 126, a reconstruction hypothesis.

blender -b --factory-startup -P scripts-surroundings/build_antiquity.py
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import forecourt
import pediment_relief
import statue
import tint_kit

tint_kit.reset_scene()
ctx = tint_kit.Context()
ctx.add(
    statue.figure("statue_toga", "marble_weathered"),
    statue.figure("statue_matron", "marble_weathered", female=True),
    statue.figure("statue_bronze", "bronze_patina", raised=True, bearded=True, tint=(1.0, 0.92, 0.74)),
)
forecourt.build(ctx)
pediment_relief.build().to_object("Relief", smooth_angle=50)
tint_kit.export("antiquity")
