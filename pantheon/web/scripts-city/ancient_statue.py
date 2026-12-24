"""Draped Roman figures: parts are modelled as closed shells, fused by a voxel remesh, smoothed and decimated."""

import math
import random

import bmesh
import bpy
import kit
import numpy as np
from city_kit import COLOUR, CityBuilder, tube
from fountain import blob_on, catmull
from mathutils import Vector, noise

HEIGHT = 2.0
BODY = [
    (0.045, 0.235, 0.190), (0.12, 0.240, 0.195), (0.30, 0.228, 0.185), (0.55, 0.214, 0.176), (0.80, 0.222, 0.182), (0.98, 0.226, 0.180), (1.12, 0.200, 0.160),
    (1.30, 0.214, 0.170), (1.46, 0.236, 0.166), (1.56, 0.238, 0.142), (1.62, 0.206, 0.118), (1.665, 0.140, 0.096), (1.70, 0.086, 0.078), (1.72, 0.070, 0.070),
]


def body_at(z):
    if z <= BODY[0][0]:
        return BODY[0][1:]
    for (z0, a0, b0), (z1, a1, b1) in zip(BODY, BODY[1:]):
        if z <= z1:
            t = (z - z0) / (z1 - z0)
            t = t * t * (3 - 2 * t)
            return a0 + (a1 - a0) * t, b0 + (b1 - b0) * t
    return BODY[-1][1:]


def axis_at(z):
    return 0.040 * math.sin(1.75 * z - 0.5), -0.014 * math.sin(2.2 * z)


def crease(x):
    """Soft ridges with narrow valleys, -1..1."""
    return 2.0 * abs(math.cos(math.pi * x)) ** 0.75 - 1.0


def drapery(theta, z, female):
    """Cloth relief in metres. Folds hang from the hips and pull toward the left shoulder above them."""
    drift = noise.noise(Vector((math.cos(theta) * 1.3, math.sin(theta) * 1.3, z * 0.8 + (5 if female else 0))))
    lower = min(1.0, max(0.0, (1.12 - z) / 0.75))
    knee = math.exp(-(((theta - math.radians(-62)) / 0.42) ** 2) - ((z - 0.62) / 0.34) ** 2)
    hang = crease(theta * (13 if female else 11) / (2 * math.pi) + 0.55 * drift + 0.10 * z)
    fine = crease(theta * 27 / (2 * math.pi) + 1.1 * drift)
    pull = crease(5.5 * (z * 0.95 + 0.16 * math.cos(theta) * 2.0) + 0.7 * drift)
    chest = min(1.0, max(0.0, (z - 0.95) / 0.25)) * min(1.0, max(0.0, (1.64 - z) / 0.12))
    return (0.026 * lower * hang + 0.007 * fine * (0.4 + 0.6 * lower)) * (1 - 0.75 * knee) + 0.011 * chest * pull


def on_surface(theta, z, lift):
    a, b = body_at(z)
    cx, cy = axis_at(z)
    return (cx + (a + lift) * math.cos(theta), cy + (b + lift) * math.sin(theta), z)


def torso(mb, female):
    segments, rows = 132, 96
    points = []
    for i in range(rows + 1):
        z = 0.045 + (1.72 - 0.045) * i / rows
        points.append([on_surface(2 * math.pi * k / segments, z, drapery(2 * math.pi * k / segments, z, female)) for k in range(segments + 1)])
    mb.grid(points, [k / segments for k in range(segments + 1)], [i / rows for i in range(rows + 1)], "stucco")
    mb.polygon(list(reversed(points[0][:-1])), "stucco")
    mb.polygon(points[-1][:-1], "stucco")
    blob_on(mb, on_surface(math.radians(-62), 0.60, -0.030), 0.10, (0.80, 0.62, 2.0), "stucco", 14, 10)


def mantle(mb, female):
    """Overlapping rolls of the mantle from the right hip to the left shoulder, then down the back."""
    lanes = [(0.60, 1.24, 0.030), (0.68, 1.34, 0.034), (0.76, 1.43, 0.030), (0.84, 1.51, 0.036), (0.92, 1.57, 0.030), (0.99, 1.62, 0.034)]
    if female:
        lanes = [(0.52, 0.86, 0.026), (0.62, 0.98, 0.030), (0.72, 1.10, 0.028), (0.82, 1.22, 0.032), (0.93, 1.38, 0.030), (1.02, 1.53, 0.034)]
    for index, (low, high, radius) in enumerate(lanes):
        path = []
        for k in range(21):
            t = k / 20
            theta = math.radians(-205 + 178 * t)
            z = low + (high - low) * t**1.35 - (0.13 - 0.012 * index) * math.sin(math.pi * min(t * 1.05, 1)) * (1 - 0.4 * t)
            path.append(on_surface(theta, z, 0.004 + 0.006 * math.sin(9 * t + index)))
        tube(mb, path, [radius * (0.45 + 0.65 * math.sin(math.pi * (0.10 + 0.80 * k / 20))) for k in range(21)], "stucco", 9)
    for k in range(5):
        x = -0.10 - 0.045 * k
        path = [(x + 0.03, 0.115 - 0.020 * k, 1.645 - 0.03 * k), (x, 0.155 - 0.022 * k, 1.35), (x + 0.01, 0.180 - 0.022 * k, 0.95), (x + 0.015, 0.185 - 0.022 * k, 0.50)]
        tube(mb, catmull(path, 4), 0.030, "stucco", 7)


def head(mb, female, bearded, turned):
    from city_kit import shift, turn

    cx, cy = axis_at(1.75)
    home = mb.frame
    mb.frame = home @ shift(cx, cy - 0.006, 0) @ turn(turned)
    skin = "stucco"
    tube(mb, [(0, 0.014, 1.63), (0, 0.006, 1.73), (0, -0.004, 1.81)], [0.074, 0.060, 0.063], skin, 18)
    blob_on(mb, (0, 0.004, 1.885), 0.100, (0.78, 0.98, 1.12), skin, 20, 14)
    blob_on(mb, (0, -0.038, 1.815), 0.062, (0.90, 0.90, 0.95), skin, 16, 10)
    blob_on(mb, (0, -0.082, 1.782), 0.024, (1.1, 0.9, 0.8), skin, 10, 7)
    tube(mb, [(0, -0.082, 1.905), (0, -0.106, 1.872), (0, -0.116, 1.852), (0, -0.092, 1.842)], [0.010, 0.011, 0.015, 0.012], skin, 8)
    tube(mb, [(-0.060, -0.066, 1.898), (-0.030, -0.090, 1.908), (0.0, -0.090, 1.900), (0.030, -0.090, 1.908), (0.060, -0.066, 1.898)], [0.008, 0.012, 0.009, 0.012, 0.008], skin, 7)
    for s in (-1, 1):
        blob_on(mb, (s * 0.031, -0.076, 1.882), 0.014, (1.15, 0.7, 0.8), skin, 9, 6)
        blob_on(mb, (s * 0.040, -0.062, 1.845), 0.026, (0.9, 0.9, 0.9), skin, 10, 7)
        blob_on(mb, (s * 0.080, 0.008, 1.868), 0.020, (0.45, 0.85, 1.3), skin, 8, 6)
    tube(mb, [(-0.022, -0.086, 1.814), (0, -0.095, 1.818), (0.022, -0.086, 1.814)], [0.004, 0.008, 0.004], skin, 6)
    tube(mb, [(-0.018, -0.086, 1.803), (0, -0.092, 1.801), (0.018, -0.086, 1.803)], [0.004, 0.008, 0.004], skin, 6)
    hair(mb, female, bearded)
    mb.frame = home


def hair(mb, female, bearded):
    rng = random.Random(9 + female)
    centre = Vector((0, 0.012, 1.900))
    for _ in range(95):
        d = Vector((rng.gauss(0, 1), rng.gauss(0.25, 1), rng.gauss(0.45, 1))).normalized()
        if d.y < -0.55 and d.z < 0.42 or d.z < -0.55 and d.y < 0.3:
            continue
        p = centre + Vector((d.x * 0.082, d.y * 0.104, d.z * 0.110))
        blob_on(mb, p, rng.uniform(0.018, 0.027), (1, 1, 0.9), "stucco", 7, 5)
    if female:
        for k in range(3):
            blob_on(mb, (0, 0.110 + 0.016 * k, 1.895 + 0.018 * k), 0.046 - 0.008 * k, (1.1, 0.8, 1), "stucco", 12, 8)
        for s in (-1, 1):
            tube(mb, [(s * 0.012, -0.090, 1.972), (s * 0.058, -0.066, 1.944), (s * 0.084, -0.016, 1.905), (s * 0.070, 0.055, 1.882)], [0.018, 0.022, 0.024, 0.020], "stucco", 8)
    if bearded:
        for _ in range(42):
            a, h = rng.uniform(-2.7, -0.45), rng.uniform(1.752, 1.826)
            blob_on(mb, (0.062 * math.cos(a), -0.020 + 0.066 * math.sin(a), h), rng.uniform(0.011, 0.016), (1, 1, 1.1), "stucco", 6, 5)


def limb(mb, points, radii, samples=5, sides=12):
    values = []
    for a, b in zip(radii, radii[1:]):
        values += [a + (b - a) * k / samples for k in range(samples)]
    tube(mb, catmull(points, samples), values + [radii[-1]], "stucco", sides)


def hand(mb, wrist, forward, spread=0.0):
    w, f = Vector(wrist), Vector(forward).normalized()
    side = f.cross(Vector((0, 0, 1))).normalized() if abs(f.z) < 0.9 else Vector((1, 0, 0))
    blob_on(mb, w + f * 0.045, 0.036, (0.95, 0.95, 0.8), "stucco", 10, 7)
    for k in range(4):
        root = w + f * 0.070 + side * (0.014 * (k - 1.5))
        tip = root + f * (0.075 - 0.008 * abs(k - 1.4)) + side * (spread * 0.012 * (k - 1.5)) - Vector((0, 0, 0.012 * (1 - spread)))
        tube(mb, [root, (root + tip) / 2 + Vector((0, 0, 0.004)), tip], [0.0095, 0.009, 0.0065], "stucco", 6)
    tube(mb, [w + f * 0.03 - side * 0.03, w + f * 0.075 - side * 0.045], [0.011, 0.008], "stucco", 6)


def arms(mb, raised, female):
    if raised:
        right = [(0.190, 0.0, 1.585), (0.310, -0.015, 1.480), (0.405, -0.130, 1.535), (0.450, -0.285, 1.700)]
        radii, reach = [0.074, 0.060, 0.050, 0.031], (0.10, -0.50, 0.75)
    else:
        right = [(0.190, 0.0, 1.580), (0.276, 0.012, 1.335), (0.260, -0.080, 1.135), (0.180, -0.255, 1.145)]
        radii, reach = [0.074, 0.060, 0.050, 0.030], (-0.25, -0.85, 0.05)
    limb(mb, right, radii)
    for s, r in ((1, 0.082), (-1, 0.088)):
        blob_on(mb, (s * 0.188, 0.0, 1.578), r, (1.0, 0.98, 0.98), "stucco", 16, 12)
    hand(mb, right[-1], reach, 1.0 if raised else 0.2)
    for k in range(3):
        p = Vector(right[0]).lerp(Vector(right[1]), 0.35 + 0.28 * k)
        q = p + Vector((0.02, -0.02, -0.075 - 0.02 * k))
        tube(mb, [p + Vector((0.03, -0.045, 0.02)), q + Vector((0.0, -0.050, 0)), q + Vector((-0.05, -0.01, -0.02))], 0.020, "stucco", 6)
    left = [(-0.190, 0.0, 1.580), (-0.274, 0.010, 1.335), (-0.258, -0.085, 1.140), (-0.188, -0.265, 1.130)]
    limb(mb, left, [0.080, 0.078, 0.070, 0.032])
    hand(mb, left[-1], (0.10, -0.95, 0.0), 0.1)
    if not raised and not female:
        tube(mb, [(-0.176, -0.352, 1.040), (-0.176, -0.352, 1.225)], 0.021, "stucco", 10)
    folds = 7
    for k in range(folds):
        t = k / (folds - 1)
        x, y = -0.272 + 0.075 * t, -0.010 - 0.215 * t
        length = 0.70 - 0.16 * t + 0.05 * math.sin(3 * k)
        sway = 0.016 * math.sin(2.1 * k)
        path = [(x, y, 1.175), (x - 0.012, y + 0.004, 1.02), (x - 0.006 + sway, y + 0.006, 1.10 - 0.55 * length), (x + sway, y + 0.012, 1.13 - length)]
        tube(mb, catmull(path, 4), [0.026] * 6 + [0.024] * 4 + [0.018] * 3, "stucco", 8)


def feet(mb):
    for s, y in ((1, -0.225), (-1, -0.200)):
        tube(mb, [(s * 0.085, y + 0.12, 0.055), (s * 0.092, y, 0.042), (s * 0.098, y - 0.050, 0.030)], [0.050, 0.042, 0.026], "stucco", 9)
    mb.lathe([(0.0, 0.0), (0.285, 0.0), (0.285, 0.045), (0.0, 0.046)][1:3], "stucco", segments=36)
    ring = [(0.285 * math.cos(a), 0.285 * math.sin(a)) for a in (2 * math.pi * k / 36 for k in range(36))]
    mb.polygon([(x, y, 0.045) for x, y in ring], "stucco")
    mb.polygon([(x, y, 0.0) for x, y in reversed(ring)], "stucco")


def fused(mesh, voxel, triangles):
    obj = bpy.data.objects.new("sculpt", mesh)
    bpy.context.scene.collection.objects.link(obj)
    remesh = obj.modifiers.new("fuse", "REMESH")
    remesh.mode, remesh.voxel_size, remesh.adaptivity = "VOXEL", voxel, 0.0
    soften = obj.modifiers.new("soften", "SMOOTH")
    soften.factor, soften.iterations = 0.5, 2
    bpy.context.view_layer.update()
    evaluated = obj.evaluated_get(bpy.context.evaluated_depsgraph_get())
    count = sum(len(p.vertices) - 2 for p in evaluated.data.polygons)
    reduce = obj.modifiers.new("reduce", "DECIMATE")
    reduce.ratio = triangles / count
    bpy.context.view_layer.update()
    result = bpy.data.meshes.new_from_object(obj.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    bpy.data.objects.remove(obj)
    bpy.data.meshes.remove(mesh)
    return result


def joined(parts):
    bm = bmesh.new()
    for part in parts:
        bm.from_mesh(part)
    mesh = bpy.data.meshes.new("figure")
    bm.to_mesh(mesh)
    bm.free()
    for part in parts:
        bpy.data.meshes.remove(part)
    mesh.validate()
    return mesh


def cavity_tones(mesh):
    """Darker valleys, from the offset of every vertex to its smoothed position."""
    count = len(mesh.vertices)
    co = np.empty(count * 3)
    mesh.vertices.foreach_get("co", co)
    co = co.reshape(-1, 3)
    normals = np.array([v.normal[:] for v in mesh.vertices])
    edges = np.array([e.vertices[:] for e in mesh.edges])
    smooth = co.copy()
    degree = np.bincount(edges.ravel(), minlength=count)[:, None]
    for _ in range(5):
        total = np.zeros_like(smooth)
        np.add.at(total, edges[:, 0], smooth[edges[:, 1]])
        np.add.at(total, edges[:, 1], smooth[edges[:, 0]])
        smooth = total / np.maximum(degree, 1)
    depth = ((co - smooth) * normals).sum(axis=1)
    return np.clip(0.90 + depth * 24.0, 0.46, 1.0)


def figure(name, mat, female=False, raised=False, bearded=False, tint=(1.0, 1.0, 1.0), triangles=5000):
    body, skull = CityBuilder("body"), CityBuilder("skull")
    torso(body, female)
    mantle(body, female)
    arms(body, raised, female)
    feet(body)
    head(skull, female, bearded, -14 if raised else 10 if female else -10)
    mesh = joined([fused(body.to_mesh(60), 0.0085, round(triangles * 0.68)), fused(skull.to_mesh(60), 0.0048, round(triangles * 0.32))])
    mesh.name = name
    mesh.materials.clear()
    mesh.materials.append(kit.material(mat))
    mesh.polygons.foreach_set("material_index", [0] * len(mesh.polygons))
    for old in list(mesh.color_attributes):
        mesh.color_attributes.remove(old)
    for old in list(mesh.uv_layers):
        mesh.uv_layers.remove(old)
    kit.box_uv(mesh)
    tones = cavity_tones(mesh)
    layer = mesh.color_attributes.new(COLOUR, "FLOAT_COLOR", "CORNER")
    corner = np.empty(len(mesh.loops), dtype=np.int64)
    mesh.loops.foreach_get("vertex_index", corner)
    colours = np.ones((len(corner), 4), np.float32)
    colours[:, :3] = tones[corner][:, None] * np.array(tint)
    layer.data.foreach_set("color", colours.ravel())
    mesh.color_attributes.active_color = layer
    mesh.polygons.foreach_set("use_smooth", [True] * len(mesh.polygons))
    mesh.set_sharp_from_angle(angle=math.radians(75))
    mesh.update()
    return mesh
