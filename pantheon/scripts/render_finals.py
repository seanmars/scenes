"""Render the named cameras of pantheon.blend.

blender -b pantheon.blend -P scripts/render_finals.py -- front corner interior
"""

import sys
from pathlib import Path

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent))
import kit
import stage

for name in sys.argv[sys.argv.index("--") + 1:]:
    scene = bpy.data.scenes["Interior" if stage.VIEWS[name].get("light") == "int" else "Exterior"]
    stage.configure_render((1920, 1200), 192, scene)
    scene.camera = bpy.data.objects[f"Cam_{name}_{scene.name}"]
    stage.render(kit.ROOT / "renders" / f"{name}.png", scene, stage.VIEWS[name].get("exposure", 0.0))
