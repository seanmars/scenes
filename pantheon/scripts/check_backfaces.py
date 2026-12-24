"""Shoot a ray grid through every named view and report objects whose back faces are visible.

blender -b pantheon.blend -P scripts/check_backfaces.py
"""

import math
import sys
from collections import Counter
from pathlib import Path

import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
import stage

COLUMNS, ROWS = 200, 125


def main():
    scene, graph = bpy.context.scene, bpy.context.evaluated_depsgraph_get()
    total, back = 0, Counter()
    for name, view in stage.VIEWS.items():
        origin = Vector(view["cam"])
        rotation = (Vector(view["look"]) - origin).to_track_quat("-Z", "Y")
        half = 18.0 / view["lens"]
        for i in range(COLUMNS):
            for j in range(ROWS):
                x, y = (2 * (i + 0.5) / COLUMNS - 1) * half, (2 * (j + 0.5) / ROWS - 1) * half * ROWS / COLUMNS
                direction = rotation @ Vector((x, y, -1)).normalized()
                hit, location, normal, index, obj, _ = scene.ray_cast(graph, origin, direction)
                if not hit or obj.name.startswith("DistantGround"):
                    continue
                total += 1
                if normal.dot(direction) > 1e-3:
                    polygon = obj.data.polygons[index]
                    slot = obj.data.materials[polygon.material_index]
                    back[(name, obj.name, slot.name)] += 1
    print(f"BACKFACES {sum(back.values())} of {total} hits ({100 * sum(back.values()) / total:.2f}%)")
    for (view, obj, slot), count in back.most_common(30):
        print(f"  {view:18} {obj:40} {slot:20} {count}")


main()
