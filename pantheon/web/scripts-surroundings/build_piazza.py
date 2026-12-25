"""Builds assets/surroundings/piazza.glb and piazza.json: fountain with obelisk and street furniture of today.

blender -b --factory-startup -P scripts-surroundings/build_piazza.py
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import fountain
import furniture
import tint_kit

tint_kit.reset_scene()
ctx = tint_kit.Context()
fountain.build(ctx)
furniture.build(ctx)
tint_kit.export("piazza", dict(lamps=ctx.lamps, jets=ctx.jets))
