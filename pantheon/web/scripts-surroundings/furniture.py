"""Free-standing furniture of the piazza: cafe tables, umbrellas, planters, lamp posts, bollards and scooters."""

import math
import random

import palette as P
from fountain import blob_on
from mathutils import Matrix, Vector
from site_plan import GROUND, HALF_WIDTH
from tint_kit import TintBuilder, scaled, shift, srgb, stretch, tube, turn

STONE, IRON, WOOD, CANVAS, GLOW, LEAF, CLAY = "marble_weathered", "iron_black", "painted_wood", "canvas_cream", "lamp_glow", "foliage", "marble_white"
CAFE_CREAM = srgb(250, 244, 230)


def two_sided(mb, points, us, vs, mat, gap=0.004):
    mb.grid(points, us, vs, mat)
    low = [[(x, y, z - gap) for x, y, z in map(tuple, row)] for row in points]
    mb.grid(low, us, vs, mat, flip=True)


def umbrella_open():
    mb = TintBuilder("umbrella_open")
    mb.tint = CAFE_CREAM
    half, n, rings = 1.5, 8, 4
    mb.shade = lambda p: (0.90 + 0.10 * min(1, max(0, (p.z - 2.2) / 0.5)),) * 3

    def canopy(ring, j):
        edge, side = ring / rings, 2 * j / n - 1
        return (half * edge * side, -half * edge, 2.95 - 0.62 * edge - 0.05 * math.sin(math.pi * edge) * (1 - abs(side)))

    line = [2 * half * k / n for k in range(n + 1)]
    for quarter in range(4):
        mb.frame = turn(90 * quarter)
        sector = [[canopy(ring, j) for j in range(0, n + 1, 2)] for ring in range(rings, -1, -1)]
        two_sided(mb, sector, line[::2], [half * k / rings for k in range(rings + 1)], CANVAS)
        top = [canopy(rings, j) for j in range(n + 1)]
        low = [(x, y - 0.015, z - 0.20) for x, y, z in top]
        mb.grid([low, top], line, [0, 0.2], CANVAS)
        mb.grid([[(x, y + 0.006, z) for x, y, z in low], [(x, y + 0.006, z) for x, y, z in top]], line, [0, 0.2], CANVAS, flip=True)
    mb.shade, mb.tint = None, P.PAINT["walnut"]
    for quarter in range(4):
        mb.frame = turn(90 * quarter)
        tube(mb, [(0, 0, 2.05), (0.75, 0.75, 2.58)], 0.012, WOOD, 4, cap=False)
        rib = [canopy(k, n) for k in range(rings + 1)]
        tube(mb, [(x * 0.985, y * 0.985, z - 0.032) for x, y, z in rib], 0.012, WOOD, 4, cap=False)
    mb.frame = Matrix.Identity(4)
    tube(mb, [(0, 0, 0.1), (0, 0, 3.05)], 0.03, WOOD, 8)
    umbrella_foot(mb)
    return mb.to_mesh(40)


def umbrella_foot(mb):
    mb.tint = scaled(P.TRAVERTINE, 0.7)
    mb.box(-0.30, 0.30, -0.30, 0.30, 0.0, 0.10, STONE, skip="z")
    mb.tint = P.IRON
    tube(mb, [(0, 0, 0.10), (0, 0, 0.42)], 0.042, IRON, 8)


def umbrella_closed():
    mb = TintBuilder("umbrella_closed")
    mb.tint = CAFE_CREAM
    folds, columns = 8, 32
    rows = []
    for z, r, depth in ((1.05, 0.13, 0.35), (1.25, 0.17, 0.35), (1.7, 0.15, 0.32), (1.86, 0.105, 0.2), (1.95, 0.12, 0.25), (2.4, 0.10, 0.28), (2.95, 0.04, 0.1), (3.02, 0.012, 0.0)):
        rows.append([(r * (1 + depth * math.cos(folds * a)) * math.cos(a), r * (1 + depth * math.cos(folds * a)) * math.sin(a), z) for a in (2 * math.pi * k / columns for k in range(columns + 1))])
    mb.shade = lambda p: (0.72 + 0.28 * min(1.0, math.hypot(p.x, p.y) / 0.16),) * 3
    mb.grid(rows, [1.0 * k / columns for k in range(columns + 1)], [0, 0.2, 0.65, 0.8, 0.9, 1.35, 1.9, 2.0], CANVAS)
    mb.polygon(list(reversed(rows[0][:-1])), CANVAS)
    mb.shade, mb.tint = None, P.PAINT["walnut"]
    tube(mb, [(0, 0, 0.1), (0, 0, 1.2)], 0.03, WOOD, 8)
    umbrella_foot(mb)
    return mb.to_mesh(50)


def table():
    mb = TintBuilder("cafe_table")
    mb.tint = CAFE_CREAM
    half, z = 0.40, 0.75
    mb.box(-half, half, -half, half, z - 0.006, z, CANVAS, skip="z")
    for quarter in range(4):
        mb.frame = turn(90 * quarter)
        drop = [(-half, 0.22), (-half * 0.5, 0.17), (0, 0.20), (half * 0.5, 0.17), (half, 0.22)]
        low = [(x, -half - 0.03, z - d) for x, d in drop]
        top = [(x, -half, z - 0.003) for x, _ in drop]
        mb.grid([low, top], [x for x, _ in drop], [0, 0.2], CANVAS)
        mb.grid([[(x, y + 0.004, h) for x, y, h in low], [(x, y + 0.004, h) for x, y, h in top]], [x for x, _ in drop], [0, 0.2], CANVAS, flip=True)
    mb.frame = Matrix.Identity(4)
    mb.tint = P.IRON
    tube(mb, [(0, 0, 0.02), (0, 0, 0.74)], 0.03, IRON, 8, cap=False)
    mb.lathe([(0.24, 0.0), (0.24, 0.02), (0.05, 0.05), (0.03, 0.10)], IRON, segments=12)
    mb.tint = P.PAINT["oxblood"]
    mb.box(-0.11, 0.05, 0.10, 0.12, z, z + 0.20, WOOD, skip="z", matrix=turn(20))
    mb.tint = P.TERRACOTTA_POT
    mb.lathe([(0.035, z), (0.048, z + 0.08), (0.0, z + 0.075)], CLAY, segments=8, centre=(0.12, -0.08))
    leaf_cluster(mb, random.Random(3), (0.12, -0.08, z + 0.13), (0.07, 0.07, 0.07), 14, 0.07, srgb(150, 190, 110))
    return mb.to_mesh(40)


def chair():
    """Bent-wire bistro chair with woven seat. Sitter looks toward +y."""
    mb = TintBuilder("cafe_chair")
    mb.tint = P.PAINT["walnut"]
    legs = [(-0.19, -0.20), (0.19, -0.20), (-0.20, 0.19), (0.20, 0.19)]
    for x, y in legs[:2]:
        tube(mb, [(x * 1.08, y - 0.05, 0), (x, y, 0.45), (x * 0.96, y - 0.05, 0.86)], 0.013, WOOD, 5, cap=False)
    for x, y in legs[2:]:
        tube(mb, [(x * 1.05, y + 0.02, 0), (x, y, 0.45)], 0.013, WOOD, 5, cap=False)
    arc = [(0.182 * math.cos(a), -0.25 - 0.012 * math.sin(a), 0.86 + 0.08 * math.sin(a)) for a in (math.pi * k / 6 for k in range(7))]
    tube(mb, arc, 0.014, WOOD, 5, cap=False)
    mb.tint = srgb(196, 158, 104)
    mb.box(-0.21, 0.21, -0.21, 0.21, 0.435, 0.465, WOOD)
    mb.box(-0.165, 0.165, -0.246, -0.232, 0.56, 0.86, WOOD)
    return mb.to_mesh(40)


def leaf_cluster(mb, rng, centre, radii, count, size, tint, mat=LEAF):
    keep, shade = mb.tint, mb.shade
    mb.shade = None
    for _ in range(count):
        direction = Vector((rng.gauss(0, 1), rng.gauss(0, 1), rng.gauss(0, 1))).normalized()
        spread = rng.uniform(0.62, 1.0)
        p = Vector(centre) + Vector((direction.x * radii[0], direction.y * radii[1], direction.z * radii[2])) * spread
        out = (direction + Vector((0, 0, 0.5)) + Vector((rng.uniform(-0.5, 0.5), rng.uniform(-0.5, 0.5), rng.uniform(-0.4, 0.4)))).normalized()
        side = out.cross(Vector((rng.uniform(-1, 1), rng.uniform(-1, 1), 0.2))).normalized()
        length, width = size * rng.uniform(0.8, 1.4), size * rng.uniform(0.35, 0.5)
        light = (0.45 + 0.55 * spread) * rng.uniform(0.75, 1.2) * (0.80 + 0.25 * direction.z)
        mb.tint = scaled(tint, light)
        u, v = rng.uniform(0, 1), rng.uniform(0, 1)
        tip = p + out * length - Vector((0, 0, 0.25 * length))
        mid = p + out * length * 0.5
        mb.face([p, mid + side * width, tip, mid - side * width], [(u, v), (u + 0.04, v + 0.03), (u, v + 0.07), (u - 0.04, v + 0.03)], mat)
        if mat != LEAF:
            mb.face([p, mid - side * width, tip, mid + side * width], [(u, v), (u - 0.04, v + 0.03), (u, v + 0.07), (u + 0.04, v + 0.03)], mat)
    mb.tint, mb.shade = keep, shade


def planter(name, tint, leaves, seed):
    mb = TintBuilder(name)
    mb.tint = P.TERRACOTTA_POT
    mb.shade = lambda p: (0.80 + 0.20 * min(1, p.z / 0.3),) * 3
    mb.lathe([(0.20, 0.0), (0.22, 0.04), (0.27, 0.36), (0.31, 0.38), (0.31, 0.45), (0.27, 0.45), (0.26, 0.40), (0.0, 0.40)], CLAY, segments=16)
    mb.shade = None
    mb.tint = P.PAINT["walnut"]
    tube(mb, [(0, 0, 0.38), (0.01, 0, 0.8)], 0.022, WOOD, 5, cap=False)
    mb.tint = scaled(tint, 0.30)
    blob_on(mb, (0, 0, 1.0), 0.30, (1, 1, 1.4), LEAF, 9, 6)
    leaf_cluster(mb, random.Random(seed), (0, 0, 1.0), (0.38, 0.38, 0.52), leaves, 0.15, tint)
    return mb.to_mesh(40)


def lantern(mb, z0):
    """Roman street lantern: tapered glass box with a cap. Foot at z0, 0.62 m high."""
    mb.tint = P.IRON
    low, high, z1 = 0.105, 0.185, z0 + 0.40
    mb.box(-low - 0.02, low + 0.02, -low - 0.02, low + 0.02, z0 - 0.03, z0, IRON)
    mb.tint = (1, 1, 1)
    corners = [(-1, -1), (1, -1), (1, 1), (-1, 1)]
    for (ax, ay), (bx, by) in zip(corners, corners[1:] + corners[:1]):
        quad = [(ax * low, ay * low, z0), (bx * low, by * low, z0), (bx * high, by * high, z1), (ax * high, ay * high, z1)]
        mb.face(quad, [(0, 0), (0.2, 0), (0.3, 0.4), (-0.1, 0.4)], GLOW)
    mb.tint = P.IRON
    for x, y in corners:
        tube(mb, [(x * low, y * low, z0), (x * high, y * high, z1)], 0.012, IRON, 4, cap=False)
    mb.box(-high - 0.03, high + 0.03, -high - 0.03, high + 0.03, z1, z1 + 0.03, IRON)
    for (ax, ay), (bx, by) in zip(corners, corners[1:] + corners[:1]):
        lo, hi = high + 0.01, 0.06
        mb.face([(ax * lo, ay * lo, z1 + 0.03), (bx * lo, by * lo, z1 + 0.03), (bx * hi, by * hi, z1 + 0.16), (ax * hi, ay * hi, z1 + 0.16)], [(0, 0), (0.4, 0), (0.3, 0.2), (0.1, 0.2)], IRON)
    mb.lathe([(0.075, z1 + 0.16), (0.08, z1 + 0.19), (0.03, z1 + 0.21), (0.025, z1 + 0.25), (0.0, z1 + 0.28)], IRON, segments=8)


def lamp_post():
    mb = TintBuilder("lamp_post")
    mb.tint = P.IRON_GREEN
    profile = [(0.24, 0.0), (0.24, 0.10), (0.19, 0.14), (0.17, 0.30), (0.12, 0.55), (0.14, 0.60), (0.14, 0.66), (0.085, 0.72), (0.075, 1.1), (0.095, 1.14), (0.095, 1.19), (0.065, 1.24), (0.048, 3.25), (0.075, 3.29), (0.075, 3.34), (0.045, 3.38), (0.045, 3.58), (0.09, 3.66), (0.03, 3.70)]
    mb.lathe(profile, IRON, segments=14)
    for s in (-1, 1):
        tube(mb, [(s * 0.05, 0, 3.32), (s * 0.30, 0, 3.32), (s * 0.34, 0, 3.36)], 0.014, IRON, 5)
    mb.frame = shift(0, 0, 3.72)
    lantern(mb, 0.03)
    mb.frame = Matrix.Identity(4)
    return mb.to_mesh(35)


def bollard():
    mb = TintBuilder("bollard")
    mb.tint = scaled(P.TRAVERTINE, 0.92)
    mb.shade = lambda p: (0.72 + 0.28 * min(1, p.z / 0.35),) * 3
    mb.lathe([(0.17, 0.0), (0.17, 0.08), (0.145, 0.11), (0.125, 0.70), (0.15, 0.73), (0.15, 0.78), (0.12, 0.86), (0.06, 0.92), (0.0, 0.935)], STONE, segments=14)
    mb.shade, mb.tint = None, P.IRON
    for s in (-1, 1):
        mb.box(s * 0.13 - 0.02, s * 0.13 + 0.02, -0.02, 0.02, 0.60, 0.66, IRON)
    return mb.to_mesh(35)


BOLLARD_STEP = 2.3


def chain():
    """Hanging chain between two bollards, from x = 0 to BOLLARD_STEP, eyes at z = 0.62."""
    mb = TintBuilder("chain")
    mb.tint = P.IRON
    span, sag, links = BOLLARD_STEP - 0.30, 0.20, 26
    for k in range(links):
        t = (k + 0.5) / links
        slope = 4 * sag * (2 * t - 1) / span
        x, z = 0.15 + span * t, 0.62 - 4 * sag * t * (1 - t)
        mb.frame = shift(x, 0, z) @ turn(-math.degrees(math.atan(slope)), "Y") @ turn(90 if k % 2 else 0, "X")
        ring = [(0.052 * math.cos(a), 0, 0.028 * math.sin(a)) for a in (2 * math.pi * j / 8 for j in range(9))]
        tube(mb, ring, 0.008, IRON, 4, cap=False)
    mb.frame = Matrix.Identity(4)
    return mb.to_mesh(50)


def scooter(name, paint):
    """Classic step-through scooter on its stand. Front = +x, 1.75 m long."""
    mb = TintBuilder(name)
    dark, chrome, leather = scaled((1, 1, 1), 0.05), (0.95, 0.95, 0.95), srgb(112, 74, 52)

    def loft(sections, tint, sides=12):
        mb.tint = tint
        rows = []
        for x, zc, half_w, half_h, power in sections:
            ring = [(math.cos(2 * math.pi * k / sides), math.sin(2 * math.pi * k / sides)) for k in range(sides + 1)]
            rows.append([(x, half_w * math.copysign(abs(c) ** power, c), zc + half_h * math.copysign(abs(s) ** power, s)) for c, s in ring])
        mb.grid(rows, [0.8 * k / sides for k in range(sides + 1)], [s[0] for s in sections], IRON)
        mb.polygon(list(reversed(rows[0][:-1])), IRON)
        mb.polygon(rows[-1][:-1], IRON)

    for x in (-0.60, 0.63):
        scooter_wheel(mb, x, dark, chrome)
    loft([(-0.90, 0.47, 0.05, 0.05, 1.0), (-0.86, 0.49, 0.13, 0.13, 0.9), (-0.74, 0.52, 0.20, 0.18, 0.85), (-0.56, 0.53, 0.225, 0.205, 0.85), (-0.36, 0.52, 0.205, 0.20, 0.85), (-0.20, 0.49, 0.15, 0.17, 0.9), (-0.12, 0.46, 0.09, 0.13, 1.0)], paint, 14)
    loft([(-0.22, 0.275, 0.15, 0.035, 0.6), (0.05, 0.265, 0.175, 0.035, 0.6), (0.30, 0.275, 0.175, 0.040, 0.6), (0.36, 0.33, 0.17, 0.05, 0.6)], paint)
    leg_shield(mb, paint)
    mb.tint = paint
    fender = [(0.63 + 0.245 * math.cos(a), 0, 0.225 + 0.245 * math.sin(a)) for a in (math.radians(d) for d in range(5, 176, 17))]
    mb.frame = stretch(1, 1.25, 1)
    tube(mb, fender, [0.035, 0.06, 0.072, 0.080, 0.086, 0.088, 0.086, 0.080, 0.072, 0.060, 0.04], IRON, 10)
    mb.frame = Matrix.Identity(4)
    tube(mb, [(0.60, 0, 0.42), (0.52, 0, 0.62), (0.42, 0, 0.97)], [0.045, 0.040, 0.034], IRON, 10)
    loft([(0.30, 1.00, 0.05, 0.05, 1.0), (0.37, 1.01, 0.09, 0.075, 0.9), (0.46, 1.01, 0.095, 0.08, 0.9), (0.52, 1.00, 0.075, 0.07, 1.0)], paint)
    mb.tint = chrome
    disc = [(0.529, 0.058 * math.cos(a), 1.0 + 0.058 * math.sin(a)) for a in (2 * math.pi * k / 12 for k in range(12))]
    mb.polygon(disc, IRON)
    tube(mb, [(0.525, p[1] * 1.12, 1.0 + (p[2] - 1.0) * 1.12) for p in disc + disc[:1]], 0.009, IRON, 5, cap=False)
    tube(mb, [(0.34, -0.29, 1.03), (0.40, -0.10, 1.02), (0.40, 0.10, 1.02), (0.34, 0.29, 1.03)], 0.013, IRON, 6)
    mb.tint = dark
    for s in (-1, 1):
        tube(mb, [(0.352, s * 0.25, 1.029), (0.325, s * 0.37, 1.032)], 0.019, IRON, 6)
    loft([(-0.84, 0.745, 0.07, 0.025, 0.8), (-0.76, 0.755, 0.12, 0.045, 0.7), (-0.50, 0.760, 0.145, 0.055, 0.7), (-0.22, 0.740, 0.12, 0.05, 0.7), (-0.15, 0.725, 0.08, 0.035, 0.8)], leather)
    mb.tint = chrome
    for s in (-1, 1):
        tube(mb, [(0.39, s * 0.20, 1.03), (0.36, s * 0.27, 1.22)], 0.006, IRON, 4, cap=False)
        for face in (-1, 1):
            mb.frame = shift(0.358, s * 0.28, 1.26) @ turn(90 * face, "Y")
            mb.lathe([(0.052, 0.0), (0.045, 0.010), (0.001, 0.014)], IRON, segments=10)
        mb.frame = Matrix.Identity(4)
        tube(mb, [(-0.12, s * 0.09, 0.25), (-0.17, s * 0.19, 0.0)], 0.011, IRON, 5)
    mb.tint = srgb(200, 30, 26)
    blob_on(mb, (-0.905, 0, 0.50), 0.035, (0.6, 1.2, 1), IRON, 8, 5)
    mb.tint = (0.92, 0.92, 0.90)
    mb.box(-0.915, -0.905, -0.085, 0.085, 0.30, 0.42, IRON)
    return mb.to_mesh(45)


def scooter_wheel(mb, x, dark, chrome):
    mb.tint = dark
    ring = [(x + 0.178 * math.cos(a), 0, 0.225 + 0.178 * math.sin(a)) for a in (2 * math.pi * k / 18 for k in range(19))]
    tube(mb, ring, 0.047, IRON, 8, cap=False)
    mb.tint = scaled(chrome, 0.75)
    for face in (-1, 1):
        mb.frame = shift(x, 0, 0.225) @ turn(-90 * face, "X")
        mb.lathe([(0.140, 0.020), (0.125, 0.034), (0.05, 0.026), (0.045, 0.045), (0.001, 0.050)], IRON, segments=12)
    mb.frame = Matrix.Identity(4)


def leg_shield(mb, paint):
    mb.tint = paint
    shape = [(0.335, 0.29, 0.175), (0.36, 0.42, 0.215), (0.39, 0.58, 0.225), (0.42, 0.74, 0.205), (0.445, 0.86, 0.150), (0.455, 0.92, 0.075)]
    steps = [-1, -0.8, -0.4, 0, 0.4, 0.8, 1]
    front = [[(x + 0.055 * (1 - t * t), t * w, z) for t in steps] for x, z, w in shape]
    line, height = [0.1 * k for k in range(7)], [0.15 * k for k in range(6)]
    mb.grid(front, line, height, IRON)
    mb.grid([[(x - 0.022, y, z) for x, y, z in row] for row in front], line, height, IRON, flip=True)
    rim = [(row[0][0] - 0.011, row[0][1], row[0][2]) for row in front] + [(row[-1][0] - 0.011, row[-1][1], row[-1][2]) for row in reversed(front)]
    tube(mb, rim, 0.012, IRON, 5)


def cafe_block(ctx, rng, xs, ys, closed_chance):
    for x in xs:
        for y in ys:
            base = shift(x + rng.uniform(-0.08, 0.08), y + rng.uniform(-0.08, 0.08), GROUND)
            shut = rng.random() < closed_chance
            ctx.put("umbrella_closed" if shut else "umbrella_open", base @ turn(rng.uniform(-3, 3)), "Street")
            for dx, dy in ((-0.78, -0.72), (0.78, 0.72)):
                spot = base @ shift(dx, dy) @ turn(rng.uniform(-6, 6))
                ctx.put("cafe_table", spot, "Street")
                for k in range(4):
                    if rng.random() < 0.12:
                        continue
                    angle = 90 * k + rng.uniform(-12, 12)
                    ctx.put("cafe_chair", spot @ turn(angle) @ shift(rng.uniform(-0.05, 0.05), -0.62 - rng.uniform(0, 0.10)), "Street")


def row(start, step, count):
    return [start + step * k for k in range(count)]


def cafes(ctx):
    rng = random.Random(5)
    for x in (26.9, 30.1):
        for side in (-1, 1):
            cafe_block(ctx, rng, (side * x,), row(-102.6, 3.3, 4), 0.1)
            cafe_block(ctx, rng, (side * x,), row(-87.0, 3.3, 4), 0.25)
    for side in (-1, 1):
        for y0, y1 in ((-104.8, -90.6), (-89.2, -75.0)):
            for y in row(y0, (y1 - y0) / 5, 6):
                planter_at(ctx, rng, side * 24.6, y)
            for x in (27.8, 30.8):
                for y in (y0, y1):
                    planter_at(ctx, rng, side * x, y)


def planter_at(ctx, rng, x, y):
    kind = "planter_laurel" if rng.random() < 0.6 else "planter_oleander"
    size = rng.uniform(0.9, 1.15)
    ctx.put(kind, shift(x, y, GROUND) @ turn(rng.uniform(0, 360)) @ stretch(size, size, size), "Street")


LAMP_HEIGHT = 3.97


def posts(ctx):
    """Four posts around the fountain and one row along each long edge of the paving."""
    middle = [(x, y) for x in (-14.5, 14.5) for y in (-68.0, -93.0)]
    edges = [(side * (HALF_WIDTH - 1.6), y) for side in (-1, 1) for y in row(-102.0, 23.0, 7)]
    for x, y in (*middle, *edges):
        ctx.put("lamp_post", shift(x, y, GROUND), "Street")
        ctx.lamps.append(dict(x=x, y=y, z=round(GROUND + LAMP_HEIGHT, 3)))


ENTRANCE_HALF = 5.3


def barrier(ctx):
    half = 20.9
    front_y = -53.5
    count = round((half - ENTRANCE_HALF) / BOLLARD_STEP)
    step = (half - ENTRANCE_HALF) / count
    fit = stretch(step / BOLLARD_STEP, 1, 1)
    for start in (-half, ENTRANCE_HALF):
        for k in range(count + 1):
            ctx.put("bollard", shift(start + step * k, front_y, GROUND), "Street")
            if k < count:
                ctx.put("chain", shift(start + step * k, front_y, GROUND) @ fit, "Street")
    for side in (-1, 1):
        for k in range(6):
            y = front_y + BOLLARD_STEP * k
            if k:
                ctx.put("bollard", shift(side * half, y, GROUND), "Street")
            if k < 5:
                ctx.put("chain", shift(side * half, y, GROUND) @ turn(90), "Street")


def scooters(ctx):
    rng = random.Random(9)
    for x0, y0, angle, count in ((37.0, -34.0, 200, 5), (37.0, 6.0, 200, 4), (-36.9, -30.0, -20, 5), (-36.9, 4.0, -20, 4), (-8.0, 41.6, 75, 4)):
        for k in range(count):
            x, y = (x0 + 0.95 * k, y0) if angle == 75 else (x0, y0 + 0.95 * k)
            kind = rng.choice(["scooter_red", "scooter_cream", "scooter_cream"])
            ctx.put(kind, shift(x, y, GROUND) @ turn(angle + rng.uniform(-6, 6)) @ turn(5, "X"), "Street")


def make_meshes(ctx):
    ctx.add(
        umbrella_open(), umbrella_closed(), table(), chair(), lamp_post(), bollard(), chain(),
        planter("planter_laurel", srgb(150, 176, 116), 230, 1), planter("planter_oleander", srgb(214, 196, 150), 190, 2),
        scooter("scooter_red", srgb(196, 46, 38)), scooter("scooter_cream", srgb(240, 232, 206)),
    )


def build(ctx):
    make_meshes(ctx)
    cafes(ctx)
    posts(ctx)
    barrier(ctx)
    scooters(ctx)
