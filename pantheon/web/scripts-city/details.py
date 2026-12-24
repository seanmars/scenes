"""Signs of daily life on the houses: flower boxes, antennas, cooling units, climbing plants, plaques, flags, a street shrine."""

import math
import random

import palette as P
from city_kit import CityBuilder, scaled, shift, srgb, tube, turn
from facades import hole_top
from fountain import blob_on
from mathutils import Matrix, Vector, noise
from street import leaf_cluster, text_plate

STONE, IRON, WOOD, CANVAS, GLOW, LEAF, STUCCO = "marble_weathered", "iron_black", "shutter_wood", "canvas_cream", "lamp_glow", "foliage", "stucco"


def flower_box():
    """Terracotta trough with geraniums, 0.95 m wide, sits on a sill: origin = middle of the wall line."""
    mb = CityBuilder("flower_box")
    rng = random.Random(8)
    mb.tint = P.TERRACOTTA_POT
    mb.box(-0.46, 0.46, -0.20, -0.02, 0.0, 0.17, STUCCO)
    for k in range(5):
        x = -0.36 + 0.18 * k
        leaf_cluster(mb, rng, (x, -0.12, 0.23), (0.12, 0.12, 0.10), 20, 0.075, srgb(176, 206, 124))
    for k in range(30):
        mb.tint = rng.choice([srgb(200, 30, 34), srgb(186, 24, 44), srgb(226, 84, 108)])
        c = Vector((rng.uniform(-0.45, 0.45), -0.12 + rng.uniform(-0.15, 0.10), rng.uniform(0.24, 0.42)))
        s = rng.uniform(0.022, 0.036)
        for a, b in (((s, 0, 0), (0, 0, s)), ((0, s, 0), (0, 0, s)), ((s, 0, 0), (0, s, 0))):
            a, b = Vector(a), Vector(b)
            mb.face([c - a - b, c + a - b, c + a + b, c - a + b], [(0, 0), (0.05, 0), (0.05, 0.05), (0, 0.05)], CANVAS)
            mb.face([c + a - b, c - a - b, c - a + b, c + a + b], [(0, 0), (0.05, 0), (0.05, 0.05), (0, 0.05)], CANVAS)
    return mb.to_mesh(40)


def antenna():
    mb = CityBuilder("antenna")
    mb.tint = scaled((1, 1, 1), 0.42)
    tube(mb, [(0, 0, -0.4), (0, 0, 3.1)], 0.022, IRON, 5, cap=False)
    for z, count, reach, heading in ((2.95, 7, 0.55, 0), (2.35, 4, 0.75, 70)):
        mb.frame = turn(heading)
        tube(mb, [(-0.1, 0, z), (1.35, 0, z)], 0.012, IRON, 4, cap=False)
        for k in range(count):
            x, half = 1.3 * k / (count - 1), reach * (1 - 0.06 * k)
            tube(mb, [(x, -half, z), (x, half, z)], 0.008, IRON, 3, cap=False)
    mb.frame = shift(0.02, -0.05, 1.5) @ turn(35) @ turn(62, "X")
    dish = [(0.42 * k / 4, 0.10 * (k / 4) ** 2) for k in range(5)]
    mb.tint = scaled((1, 1, 1), 0.9)
    mb.lathe([(max(r, 0.001), z) for r, z in dish], IRON, segments=12, flip=True)
    mb.lathe([(max(r, 0.001), z - 0.006) for r, z in dish], IRON, segments=12)
    mb.frame = Matrix.Identity(4)
    return mb.to_mesh(40)


def ac_unit():
    """Outdoor cooling unit on two brackets, origin = wall line."""
    mb = CityBuilder("ac_unit")
    mb.tint = (1.0, 0.98, 0.93)
    mb.box(-0.40, 0.40, -0.38, -0.08, 0.0, 0.56, IRON)
    mb.tint = scaled((1, 1, 1), 0.10)
    ring = [(-0.10 + 0.22 * math.cos(a), -0.384, 0.28 + 0.22 * math.sin(a)) for a in (2 * math.pi * k / 14 for k in range(14))]
    mb.polygon(ring, IRON)
    mb.tint = scaled((1, 1, 1), 0.5)
    for k in range(4):
        z = 0.10 + 0.12 * k
        mb.box(-0.32, 0.12, -0.392, -0.386, z, z + 0.012, IRON, skip="xXY")
    for x in (-0.28, 0.28):
        mb.box(x - 0.02, x + 0.02, -0.36, 0, -0.04, 0.0, IRON)
    return mb.to_mesh(30)


def make_meshes(ctx):
    for maker in (flower_box, antenna, ac_unit):
        mesh = maker()
        ctx.meshes[mesh.name] = mesh


FLOWERS = {
    "N3": [(0, 0), (0, 2), (1, 1)], "N5": [(0, 1), (0, 3), (1, 0), (1, 2)], "N4": [(1, 0), (1, 2)], "W1": [(0, 2), (0, 4), (1, 1), (2, 3)],
    "W2": [(0, 0), (0, 3), (1, 1), (1, 2)], "E1": [(0, 1), (1, 2)], "E3": [(0, 0), (0, 1), (1, 3), (2, 2)], "E2": [(1, 0), (1, 5)],
    "R1": [(0, 2), (1, 0)], "R3": [(0, 1), (0, 2), (1, 4)], "M2": [(0, 2), (1, 1)], "M4": [(0, 0), (1, 3)], "S1": [(0, 1), (1, 2)], "S4": [(0, 3)],
}


def window_flowers(ctx, fact):
    from facades import sill_height

    _, centres, floors = fact["front"]
    for level, bay in FLOWERS.get(fact["house"].key, ()):
        if bay >= len(centres) or level >= len(floors):
            continue
        z, storey, kind = floors[level]
        ctx.put("flower_box", fact["frame"] @ shift(centres[bay], -0.02, z + sill_height("A" if kind == "A" else kind, storey)))


def balcony_flowers(ctx, fact):
    _, centres, floors = fact["front"]
    for level, bay in fact["style"].balconies:
        for dx in (-0.52, 0.45):
            ctx.put("flower_box", fact["frame"] @ shift(centres[bay] + dx, -0.72, floors[level][0] + 0.17))


def side_units(ctx, facts):
    rng = random.Random(31)
    for fact in facts:
        house, frame = fact["house"], fact["frame"]
        back = frame @ shift(house.width, house.depth, 0) @ turn(180)
        for _ in range(3):
            ctx.put("ac_unit", back @ shift(rng.uniform(1.2, house.width - 1.2), 0, rng.choice([4.0, 7.6, 11.2])))


def climber(mb, frame, trunk_x, branches, seed, bloom=None):
    """Creeper with a twisted trunk at the wall. branches: lists of (x, z) that start on the trunk; leaves hang in clusters along them."""
    rng = random.Random(seed)
    mb.frame, mb.shade, mb.tint = frame, None, P.PAINT["walnut"]
    for k in range(3):
        path = [(trunk_x + 0.05 * (k - 1) + 0.07 * math.sin(z * 1.6 + 2 * k), -0.09 - 0.03 * k, z) for z in (0, 0.7, 1.5, 2.3, 3.1, branches[0][0][1])]
        tube(mb, path, [0.055, 0.045, 0.04, 0.036, 0.032, 0.026], WOOD, 6, cap=False)
    green = srgb(150, 182, 100)
    for branch in branches:
        mb.tint = P.PAINT["walnut"]
        tube(mb, [(x, -0.09, z) for x, z in branch], 0.022, WOOD, 5, cap=False)
        for x, z, t in along_branch(branch, 0.36):
            size = rng.uniform(0.8, 1.15) * (1 - 0.35 * t)
            centre = (x + rng.uniform(-0.08, 0.08), -0.16, z + rng.uniform(-0.10, 0.10))
            radii = (0.34 * size, 0.15 * size, 0.30 * size)
            leaf_cluster(mb, rng, centre, radii, 34, 0.12, green)
            if bloom:
                leaf_cluster(mb, rng, (centre[0], centre[1] - 0.06, centre[2] + 0.02), radii, 18, 0.095, bloom, CANVAS)
            if rng.random() < 0.45:
                leaf_cluster(mb, rng, (centre[0], -0.13, centre[2] - 0.42 * size), (0.13, 0.08, 0.26 * size), 14, 0.10, bloom or green, CANVAS if bloom else LEAF)


def along_branch(branch, step):
    points = [Vector(p) for p in branch]
    total = sum((b - a).length for a, b in zip(points, points[1:]))
    run, out = 0.0, []
    for a, b in zip(points, points[1:]):
        length = (b - a).length
        count = max(1, round(length / step))
        out += [(*a.lerp(b, k / count), (run + length * k / count) / total) for k in range(count)]
        run += length
    return out


def street_plate(mb, frame, x, z, lines, width=1.22):
    height = 0.20 + 0.17 * len(lines)
    mb.frame, mb.shade, mb.tint = frame, None, (0.95, 0.94, 0.92)
    mb.box(x - width / 2, x + width / 2, -0.035, 0, z, z + height, STUCCO, skip="Y")
    mb.tint = (0.80, 0.78, 0.74)
    mb.sweep([(0, 0), (0.012, 0), (0.012, 0.03), (0, 0.03)], [(x - width / 2 + 0.03, -0.035, z + 0.03), (x - width / 2 + 0.03, -0.035, z + height - 0.06), (x + width / 2 - 0.06, -0.035, z + height - 0.06), (x + width / 2 - 0.06, -0.035, z + 0.03)], STUCCO, outward=(0, -1, 0))
    for k, line in enumerate(reversed(lines)):
        text_plate(mb, frame, line, 0.088, x, -0.042, z + 0.12 + 0.165 * k, scaled((1, 1, 1), 0.06), 1)


def shrine(mb, frame, x, z):
    """Madonnella: oval frame, small roof with pendants, eternal lamp."""
    mb.frame = frame @ shift(x, 0, z)
    mb.shade, mb.tint = None, (0.94, 0.90, 0.82)
    ring = [(0.36 * math.cos(a), -0.07, 0.50 * math.sin(a)) for a in (2 * math.pi * k / 28 for k in range(29))]
    tube(mb, ring, 0.075, STUCCO, 8, cap=False)
    mb.tint = srgb(92, 116, 150)
    mb.polygon([(px, -0.05, pz) for px, _, pz in ring[:-1]], STUCCO)
    mb.tint = srgb(150, 60, 56)
    mb.lathe([(0.19, -0.40), (0.17, -0.15), (0.10, 0.03), (0.05, 0.10)], STUCCO, a0=-90, a1=90, segments=12, centre=(0, -0.05))
    mb.tint = srgb(228, 190, 156)
    blob_on(mb, (0, -0.11, 0.17), 0.085, (0.85, 0.8, 1.1), STUCCO, 10, 7)
    mb.tint = P.BRONZE
    halo = [(0.15 * math.cos(a), -0.08, 0.18 + 0.15 * math.sin(a)) for a in (2 * math.pi * k / 16 for k in range(17))]
    tube(mb, halo, 0.012, IRON, 5, cap=False)
    mb.tint = (0.94, 0.90, 0.82)
    for s in (-1, 1):
        for k in range(3):
            blob_on(mb, (s * (0.44 + 0.05 * k), -0.06, 0.30 - 0.30 * k), 0.085 - 0.01 * k, (1, 0.7, 1.5), STUCCO, 8, 5)
    mb.box(-0.12, 0.12, -0.20, 0, -0.80, -0.66, STUCCO, skip="Y")
    mb.tint = P.IRON
    canopy = [(-0.55, 0.62), (-0.40, 0.74), (0, 0.84), (0.40, 0.74), (0.55, 0.62)]
    rows = [[(cx, -0.50, cz - 0.10) for cx, cz in canopy], [(cx, 0.0, cz) for cx, cz in canopy]]
    mb.grid(rows, [0, 0.2, 0.6, 1.0, 1.2], [0, 0.5], IRON)
    mb.grid([[(px, py, pz - 0.012) for px, py, pz in row] for row in rows], [0, 0.2, 0.6, 1.0, 1.2], [0, 0.5], IRON, flip=True)
    tube(mb, [(0, -0.38, 0.70), (0, -0.38, 0.52)], 0.008, IRON, 4)
    mb.tint = (1, 1, 1)
    blob_on(mb, (0, -0.38, 0.45), 0.06, (1, 1, 1.3), GLOW, 8, 6)


def flags(mb, frame, x, z):
    """Hotel flags on slanted poles: Italy, Europe, Rome."""
    bands = (
        (srgb(0, 140, 70), srgb(244, 244, 240), srgb(206, 43, 55)),
        (srgb(20, 60, 150),) * 3,
        (srgb(142, 30, 50), srgb(142, 30, 50), srgb(240, 180, 50)),
    )
    for index, colours in enumerate(bands):
        mb.frame = frame @ shift(x + (index - 1) * 0.55, 0, z)
        mb.shade, mb.tint = None, scaled((1, 1, 1), 0.85)
        foot, tip = Vector((0, 0, 0)), Vector(((index - 1) * 0.35, -1.35, 1.15))
        tube(mb, [foot, tip], 0.018, IRON, 6)
        blob_on(mb, tip, 0.04, (1, 1, 1), IRON, 6, 4)
        along = (tip - foot).normalized()
        columns = 9
        for flip, gap in ((False, 0.0), (True, 0.006)):
            rows = []
            for i in range(6):
                drop = i / 5
                rows.append([tip - along * (0.10 + 0.95 * j / columns * (1 - 0.35 * drop)) + Vector((0.05 * math.sin(j * 1.9 + index) * drop + gap, 0.05 * math.cos(j * 2.3) * drop, -1.0 * drop)) for j in range(columns + 1)])
            first = len(mb.colours)
            mb.tint = (1, 1, 1)
            mb.grid(rows, [0.1 * j for j in range(columns + 1)], [0.2 * i for i in range(6)], CANVAS, flip=flip)
            for quad in range(5 * columns):
                colour = colours[min(quad % columns // 3, 2)] if index != 1 else colours[0]
                fold = 0.78 + 0.22 * math.sin((quad % columns) * 1.9 + index)
                for k in range(4):
                    mb.colours[first + quad * 4 + k] = scaled(colour, fold)


def cable(mb, frame, x0, x1, z, seed):
    rng = random.Random(seed)
    mb.frame, mb.shade, mb.tint = frame, None, scaled((1, 1, 1), 0.09)
    count = max(2, round((x1 - x0) / 2.2))
    points = [(x0 + (x1 - x0) * k / (2 * count), -0.115, z - (0.035 if k % 2 else 0.0) + rng.uniform(-0.01, 0.01)) for k in range(2 * count + 1)]
    tube(mb, points, 0.013, IRON, 4, cap=False)


def dress(ctx, mb, facts):
    by_key = {fact["house"].key: fact for fact in facts}
    for fact in facts:
        if fact["front"]:
            window_flowers(ctx, fact)
            balcony_flowers(ctx, fact)
            style, (x0, x1) = fact["style"], fact["span"]
            cable(mb, fact["frame"], x0 + 0.3, x1 - 0.3, style.ground_h + 0.24, len(x_key := fact["house"].key) + ord(x_key[1]))
    side_units(ctx, facts)
    frame = lambda key: by_key[key]["frame"]
    pink = srgb(208, 58, 142)
    climber(mb, frame("W2"), 14.55, [[(14.55, 4.25), (13.9, 5.02), (9.6, 5.10), (6.6, 5.04)], [(14.55, 4.25), (14.62, 6.4), (14.45, 8.6), (14.6, 10.4)]], 3)
    climber(mb, frame("E3"), 0.42, [[(0.42, 4.55), (1.8, 4.98), (4.6, 4.95), (7.2, 5.02)], [(0.42, 4.55), (0.36, 6.8), (0.5, 9.0), (0.4, 10.8)]], 5, bloom=pink)
    climber(mb, frame("R3"), 15.5, [[(15.5, 4.4), (15.6, 6.2), (15.45, 7.6)], [(15.5, 4.4), (13.9, 4.75)]], 7)
    climber(mb, frame("M2"), 0.45, [[(0.45, 4.4), (0.38, 6.4), (0.5, 7.8)], [(0.45, 4.4), (2.0, 4.75)]], 9, bloom=pink)
    street_plate(mb, frame("N5"), 9.2, 4.02, ["PIAZZA DELLA", "ROTONDA"])
    street_plate(mb, frame("W3"), 16.0, 3.55, ["PIAZZA DELLA", "ROTONDA"])
    street_plate(mb, frame("E3"), 15.2, 3.55, ["PIAZZA DELLA", "ROTONDA"])
    street_plate(mb, frame("R1"), 0.75, 3.55, ["VIA DELLA", "ROTONDA"])
    street_plate(mb, frame("M1"), 16.2, 3.55, ["VIA DELLA", "MINERVA"])
    shrine(mb, frame("N3"), 0.72, 6.6)
    flags(mb, frame("W3"), 8.5, 9.55)
