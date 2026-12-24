"""Closed boxes with gable or flat tops for the light bake. Run: blender -b --factory-startup -P build_masses.py"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import city_kit
import kit
from city_plan import GROUND, HOUSES, ridge_height
from mathutils import Vector


def add_mass(builder, house):
    matrix = city_kit.house_matrix(house, GROUND)
    w, d, h, top = house.width, house.depth, house.height, ridge_height(house) - GROUND
    if house.roof == "flat":
        builder.box(0, w, 0, d, 0, h, "stucco", matrix=matrix)
        return
    builder.box(0, w, 0, d, 0, h, "stucco", skip="ZxX", matrix=matrix)
    half = d / 2

    def face(points, uvs):
        builder.face([matrix @ Vector(p) for p in points], uvs, "stucco")

    face([(0, 0, h), (w, 0, h), (w, half, top), (0, half, top)], [(0, 0), (w, 0), (w, half), (0, half)])
    face([(w, d, h), (0, d, h), (0, half, top), (w, half, top)], [(0, 0), (w, 0), (w, half), (0, half)])
    left = [(0, d, 0), (0, 0, 0), (0, 0, h), (0, half, top), (0, d, h)]
    right = [(w, 0, 0), (w, d, 0), (w, d, h), (w, half, top), (w, 0, h)]
    for side in (left, right):
        face(side, [(p[1], p[2]) for p in side])


city_kit.reset_scene()
builder = kit.MeshBuilder("masses")
for house in HOUSES:
    add_mass(builder, house)
builder.to_object("Masses", weld=0)
city_kit.OUT.mkdir(parents=True, exist_ok=True)
city_kit.export_glb(city_kit.OUT / "masses.glb")
print("MASSES", len(HOUSES), "houses", len(builder.faces), "faces")
