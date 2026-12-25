"""Cast rays from inside the rotunda. Only the oculus and the entrance may let a ray escape.

blender -b pantheon.blend -P scripts/check_leaks.py
"""

import math
import sys
from collections import Counter
from pathlib import Path

import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
import dims as D

STEP_DEG = 0.75
ORIGINS = [(0, 0, 2), (0, 0, 14), (9, 4, 6), (-9, 4, 6), (0, 12, 10), (0, -10, 10)]


def through_oculus(origin, direction):
    if direction.z <= 0:
        return False
    hit = origin + direction * ((D.Z_OCULUS_INNER - origin.z) / direction.z)
    return math.hypot(hit.x, hit.y) < D.OCULUS_R + 0.6


def through_entrance(origin, direction):
    if direction.y >= 0:
        return False
    hit = origin + direction * ((-D.ROTUNDA_R - origin.y) / direction.y)
    return abs(hit.x) < D.ENTRANCE_HALF_WIDTH + 0.2 and hit.z < D.Z_ENTRANCE_ARCH_SPRINGING + D.ENTRANCE_HALF_WIDTH


def main():
    scene, graph = bpy.context.scene, bpy.context.evaluated_depsgraph_get()
    leaks, cast = Counter(), 0
    for origin in map(Vector, ORIGINS):
        elevation = -60.0
        while elevation < 90:
            ring = math.cos(math.radians(elevation))
            count = max(1, int(360 * ring / STEP_DEG))
            for i in range(count):
                azimuth = 360.0 * i / count
                a = math.radians(azimuth)
                direction = Vector((ring * math.sin(a), -ring * math.cos(a), math.sin(math.radians(elevation))))
                cast += 1
                hit = scene.ray_cast(graph, origin, direction)[0]
                if not hit and not through_oculus(origin, direction) and not through_entrance(origin, direction):
                    leaks[(tuple(round(v) for v in origin), round(azimuth / 5) * 5, round(elevation / 5) * 5)] += 1
            elevation += STEP_DEG
    print(f"LEAKS {sum(leaks.values())} of {cast} rays")
    for key, count in leaks.most_common(25):
        print("  origin", key[0], "azimuth", key[1], "elevation", key[2], "rays", count)


main()
