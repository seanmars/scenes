"""Ring of brass posts with a blue belt round the centre, and the dark posts with velvet ropes at the pews and walls."""

import math
import random

import bpy
import numpy as np
from mathutils import Vector

import kit
from parts import fit_kit
from parts import fit_furniture_kit as fk

BRASS, STEEL, BRONZE, CASSETTE = "brass", "steel_brushed", "bronze_dark", "plastic_black"
BELT, ROPE = "belt_blue", "velvet_blue"

BELT_Z = 0.905
BELT_HEIGHT = 0.048
BELT_THICKNESS = 0.0014
POST_R = 0.0315
SILVER_POSTS = (6, 19)

ROPE_R = 0.0185
ROPE_HOOK_R = 0.050
ROPE_HOOK_Z = 0.900
ROPE_SAG = 0.36
BESIDE_THE_PEWS = [(12.35, 6.70), (14.90, 8.20)]
EAST = [(237.6, 19.6), (244.2, 19.4), (250.8, 19.4), (257.0, 19.2), (260.5, 18.5), (267.0, 18.5), (273.5, 18.5), (280.0, 18.5), (283.2, 20.1)]
WEST = [(118.0, 19.7), (111.0, 19.7), (104.4, 19.6), (98.2, 20.25), (93.6, 20.30), (86.4, 20.30), (80.6, 20.15), (73.6, 19.75), (67.0, 19.7), (62.2, 20.05), (55.4, 20.60), (49.2, 20.85), (40.8, 20.85), (34.8, 20.60)]


def belt_post(metal):
    mb = kit.MeshBuilder(f"Fit_BeltPost_{metal}")
    foot = [(0.0, 0.0005), (0.168, 0.0005), (0.1705, 0.003), (0.1705, 0.009), (0.168, 0.0115), (0.150, 0.014)]
    foot += [(0.110, 0.021), (0.070, 0.026), (0.046, 0.028), (0.0455, 0.034), (0.043, 0.036), (POST_R, 0.037)]
    mb.lathe(foot, metal, segments=48)
    mb.lathe([(POST_R, 0.036), (POST_R, 0.872)], metal, segments=32)
    mb.lathe([(POST_R, 0.872), (0.0325, 0.873), (0.0325, 0.938), (POST_R, 0.939)], CASSETTE, segments=32)
    head = [(POST_R, 0.939), (0.0335, 0.940), (0.0345, 0.943), (0.0345, 0.958), (0.0325, 0.963), (0.026, 0.967), (0.012, 0.9695), (0.0, 0.970)]
    mb.lathe(head, metal, segments=32)
    for quarter in range(4):
        with fit_kit.moved(mb, fit_kit.at(turn=90 * quarter + 45)):
            fk.chamfered_box(mb, -0.0085, 0.0085, -0.0405, -0.030, 0.876, 0.934, CASSETTE, bevel=0.0025)
            fk.chamfered_box(mb, -0.003, 0.003, -0.0425, -0.040, 0.880, 0.930, metal, bevel=0.0008)
    return fit_kit.finish(mb)


def belt(mb, start, end, rng):
    """Woven belt between two posts: it sags a little and turns about its own axis on the way."""
    a, b = Vector((*start, BELT_Z)), Vector((*end, BELT_Z))
    along = (b - a).normalized()
    a, b = a + along * 0.041, b - along * 0.041
    length, side = (b - a).length, Vector((along.y, -along.x, 0))
    sag, twist, lean = rng.uniform(0.018, 0.055), math.radians(rng.uniform(-34, 34)), rng.uniform(-0.6, 0.6)
    front, back = [], []
    steps = np.linspace(0, 1, 25)
    for t in steps:
        middle = a.lerp(b, t) - Vector((0, 0, sag * 4 * t * (1 - t)))
        angle = twist * math.sin(math.pi * t) ** 2 * (1 + lean * (t - 0.5))
        up = Vector((0, 0, math.cos(angle))) + side * math.sin(angle)
        normal = side * math.cos(angle) - Vector((0, 0, math.sin(angle)))
        half = BELT_HEIGHT / 2
        front.append([middle - up * half + normal * BELT_THICKNESS / 2, middle + up * half + normal * BELT_THICKNESS / 2])
        back.append([middle + up * half - normal * BELT_THICKNESS / 2, middle - up * half - normal * BELT_THICKNESS / 2])
    ring = [list(row) for row in zip(*[f + b_ + f[:1] for f, b_ in zip(front, back)])]
    mb.grid(ring, steps * length + rng.random(), [0, BELT_HEIGHT, BELT_HEIGHT + 0.0014, 2 * BELT_HEIGHT, 2 * BELT_HEIGHT + 0.0014], BELT)


def place_belts(points):
    rng = random.Random(25)
    posts = {metal: belt_post(metal) for metal in (BRASS, STEEL)}
    spots = [(x + rng.uniform(-0.04, 0.04), y + rng.uniform(-0.04, 0.04)) for x, y in points]
    mb = kit.MeshBuilder("Fit_Belts")
    for index, spot in enumerate(spots):
        metal = STEEL if index in SILVER_POSTS else BRASS
        post = fk.put(posts[metal], *spot, 0.0, rng.uniform(0, 90), name=f"Fit_BeltPost_{index + 1:02d}")
        post.rotation_euler.x, post.rotation_euler.y = (math.radians(rng.uniform(-0.15, 0.15)) for _ in range(2))
        belt(mb, spot, spots[(index + 1) % len(spots)], rng)
    kit.place(fit_kit.finish(mb), fk.COLLECTION, (0, 0, 0))


def rope_post():
    if "Fit_RopePost" in bpy.data.meshes:
        return bpy.data.meshes["Fit_RopePost"]
    mb = kit.MeshBuilder("Fit_RopePost")
    foot = [(0.0, 0.0005), (0.142, 0.0005), (0.1475, 0.005), (0.1475, 0.024), (0.143, 0.030), (0.120, 0.0325), (0.036, 0.034), (0.034, 0.042), (0.025, 0.045)]
    mb.lathe(foot, BRONZE, segments=48)
    mb.lathe([(0.025, 0.045), (0.025, 0.893)], BRONZE, segments=24)
    collar = [(0.025, 0.893), (0.030, 0.894), (0.030, 0.899), (0.026, 0.902), (0.021, 0.912), (0.0135, 0.922), (0.0135, 0.932), (0.018, 0.936), (0.020, 0.940)]
    mb.lathe(collar, BRONZE, segments=24)
    fk.ellipsoid(mb, (0, 0, 0.976), 0.040, BRONZE, segments=28, rings=16)
    for quarter in range(4):
        with fit_kit.moved(mb, fit_kit.at(turn=90 * quarter)):
            ring = [(0.0, -0.038 - 0.012 * math.cos(a), ROPE_HOOK_Z + 0.012 * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 14, endpoint=False)]
            fk.rod(mb, ring, 0.0032, BRONZE, sides=6, closed=True)
    return fit_kit.finish(mb)


def hanging(a, b, sag, count=18):
    """Points of a rope with its lowest point near the middle; steeper at both ends than a parabola."""
    out = []
    for t in np.linspace(0, 1, count + 1):
        u = 2 * t - 1
        out.append(a.lerp(b, t) - Vector((0, 0, sag * (1 - 0.82 * u * u - 0.18 * u**4))))
    return out


def rope(mb, start, end, rng, sag=None):
    a, b = Vector((*start, ROPE_HOOK_Z)), Vector((*end, ROPE_HOOK_Z))
    along = (b - a).normalized()
    a, b = a + along * ROPE_HOOK_R, b - along * ROPE_HOOK_R
    length = (b - a).length
    depth = sag or ROPE_SAG * min(length / 2.3, 1.15) * rng.uniform(0.85, 1.1)
    line = hanging(a, b, depth)
    fk.rod(mb, line[1:-1], ROPE_R, ROPE, sides=8, cap=False)
    for tip, inner, deeper in ((line[0], line[1], line[2]), (line[-1], line[-2], line[-3])):
        direction = (deeper - inner).normalized()
        base = inner + direction * 0.040
        stations = [base, inner + direction * 0.002, inner - direction * 0.022, inner - direction * 0.036]
        fk.rod(mb, stations, [0.0205, 0.0215, 0.0215, 0.007], BRONZE, sides=10)
        neck = inner - direction * 0.036
        fk.rod(mb, [neck, neck.lerp(tip, 0.45) + Vector((0, 0, 0.006)), tip], 0.0034, BRONZE, sides=5)


def barrier(points, collection, name, closed=False, first_post=True):
    """Posts at the plan points and velvet ropes between them, for every area. name starts with Fit_."""
    rng, post = random.Random(name), rope_post()
    for index, (x, y) in enumerate(points if first_post else points[1:], 1):
        kit.place(post, collection, (x, y, fk.FLOOR_GAP), rng.uniform(0, math.pi), name=f"{name}_Post_{index:02d}")
    mb = kit.MeshBuilder(f"{name}_Ropes")
    for a, b in zip(points, points[1:] + points[:1] if closed else points[1:]):
        rope(mb, a, b, rng)
    kit.place(fit_kit.finish(mb), collection, (0, 0, 0))


def on_circle(stations):
    return [tuple(kit.polar(r, azimuth).to_2d()) for azimuth, r in stations]


def rope_lines(plan):
    """Continuous chains of posts seen in the photographs of 2021 and 2022: across the pews, then along both side walls."""
    pews = [tuple(p) for p in plan["in_front_of_pews"]]
    entrance = [tuple(p) for p in plan["along_the_walls"] if p[1] < -15]
    return [pews[:1] + [(-x, y) for x, y in BESIDE_THE_PEWS] + on_circle(EAST), pews + BESIDE_THE_PEWS + on_circle(WEST), entrance]


def place_ropes(plan):
    for name, line in zip(("Fit_Rope_East", "Fit_Rope_West", "Fit_Rope_Entrance"), rope_lines(plan)):
        barrier(line, fk.COLLECTION, name, first_post=name != "Fit_Rope_East")
