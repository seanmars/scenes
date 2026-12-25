"""Builds assets/surroundings/landscape.glb and landscape.json: lawn, kerb, hills, Tiber and trees of both eras.

blender -b --factory-startup -P scripts-surroundings/build_landscape.py
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import terrain
import tint_kit
import trees

tint_kit.reset_scene()
ctx = tint_kit.Context()
terrain.build(ctx)
trees.build(ctx)
tint_kit.export("landscape", terrain.height_grid())
