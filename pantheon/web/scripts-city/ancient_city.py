"""The Campus Martius around the Pantheon about AD 126, simplified: insulae, domus, baths, Saepta, lake, tombs, hills."""

import math
import random

import ancient_order as A
import palette as P
import skyline as S
from ancient_order import BRONZE, LIME, POMPEIAN, STONE, STUCCO, TERRACOTTA, TILE, WHITE, WOOD_BROWN
from city_kit import CityBuilder, scaled, shift, srgb, stretch, tube, turn
from city_plan import GROUND, PITCH
from fountain import blob_on
from mathutils import Matrix, Vector, noise

WATER, LEAF, PAVING = "water", "foliage", "cobble_sampietrini"
WALLS = [srgb(236, 226, 206), srgb(230, 212, 180), srgb(224, 196, 152), srgb(240, 234, 222), srgb(214, 178, 138), srgb(232, 220, 198)]
ROOFS = [(1.0, 0.90, 0.76), (1.0, 0.86, 0.70), (0.94, 0.84, 0.72), (0.86, 0.78, 0.68), (1.0, 0.94, 0.84)]
DARK = (0.10, 0.085, 0.075)
CLEAR, CLEAR_NEAR = 0.09, 0.035

GARDEN = (112.0, 270.0, 36.0, 262.0)
LAKE = (142.0, 240.0, 84.0, 214.0)
KEEP_RECTS = [
    (-35, 35, -154, 36), (-49, 49, 43, 134), (-78, -43, -196, 116), GARDEN,
    (78, 262, -152, -34), (274, 398, -180, 96), (-222, -98, -172, -84),
]
KEEP_DISKS = [(236, 352, 86)]
FIRST = [
    (112, 184, -27, 30), (190, 262, -27, 30), (43, 72, -196, -158), (43, 72, -150, -100), (43, 72, -94, -42), (43, 106, -30, 34), (56, 106, 42, 134),
    (-34, 34, -200, -162), (-142, -84, -78, -10), (-142, -84, -2, 62), (-142, -84, 70, 134), (-40, 40, 142, 190), (-108, -50, 142, 200),
]
OUTER = [(-420, 420, -420, -204), (-420, 420, 200, 420), (-420, -150, -196, 192), (268, 420, 102, 192), (56, 106, 142, 192)]


def ground_cells():
    """Ring of paving, earth, garden and lake around the 220 m square that the building model already covers."""
    mb = CityBuilder("AncientGround")
    xs = sorted({-440, -240, -110, 110, 240, 440, *GARDEN[:2], *LAKE[:2]})
    ys = sorted({-440, -240, -110, 110, 240, 440, *GARDEN[2:], *LAKE[2:]})
    inside = lambda r, x, y: r[0] < x < r[1] and r[2] < y < r[3]
    for x0, x1 in zip(xs, xs[1:]):
        for y0, y1 in zip(ys, ys[1:]):
            cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
            if inside((-110, 110, -110, 110), cx, cy) or inside(LAKE, cx, cy):
                continue
            green = inside(GARDEN, cx, cy)
            paved = not green and max(abs(cx), abs(cy)) < 240
            mb.shade = None if paved else green_shade if green else earth_shade
            mb.tint = (0.92, 0.90, 0.88) if paved else WHITE
            step = 220 if paved else 14 if green else 50
            nx, ny = max(1, math.ceil((x1 - x0) / step)), max(1, math.ceil((y1 - y0) / step))
            us, vs = [x0 + (x1 - x0) * k / nx for k in range(nx + 1)], [y0 + (y1 - y0) * k / ny for k in range(ny + 1)]
            mb.grid([[(x, y, GROUND) for x in us] for y in vs], us, vs, PAVING if paved else STUCCO)
    mb.to_object("Ancient", weld=0)


def green_shade(p):
    n = 0.5 + 0.5 * noise.fractal(Vector((p.x / 22, p.y / 22, 4)), 0.9, 2.1, 3)
    grass, dry = srgb(104, 116, 66), srgb(150, 140, 92)
    return tuple(g + (d - g) * min(max(n * 1.3 - 0.25, 0), 1) for g, d in zip(grass, dry))


def earth_shade(p):
    n = 0.5 + 0.5 * noise.fractal(Vector((p.x / 60, p.y / 60, 7)), 0.9, 2.1, 3)
    return tuple(c * (0.78 + 0.35 * n) for c in srgb(158, 144, 122))


def campagna(p):
    height = p.z - GROUND
    grain = 0.5 + 0.5 * noise.fractal(Vector((p.x / 260, p.y / 260, 5)), 0.9, 2.1, 4)
    patch = 0.5 + 0.5 * noise.noise(Vector((p.x / 120, p.y / 120, 8)))
    r = math.hypot(p.x, p.y)
    town = max(0.0, 1 - (r - 420) / 900) * 0.8
    field, wood, earth = srgb(150, 146, 98), srgb(82, 92, 60), srgb(158, 142, 118)
    t = min(max(height / 46 + 0.9 * (grain - 0.5) + 0.35 * patch, 0), 1)
    green = [f * (1 - t) + w * t for f, w in zip(field, wood)]
    return tuple((g * (1 - town) + e * town) * (0.74 + 0.42 * grain) for g, e in zip(green, earth))


def far_ground():
    mb = CityBuilder("AncientHills")
    spokes, radii, edge = 180, [0, 700, 950, 1200, 1450, 1700, 1950, 2200, 2450, 2700, 3000, 3400, 3800, 4300, 5000, 5800, 6800], 440
    rows, us, vs = [], [], []
    for r in radii:
        row = []
        for k in range(spokes + 1):
            a = 2 * math.pi * k / spokes
            c, s = math.sin(a), -math.cos(a)
            reach = edge / max(abs(c), abs(s)) if r == 0 else r
            x, y = c * reach, s * reach
            row.append((x, y, GROUND - 0.03 if r == 0 else S.ground_height(x, y) - (12 if r > 6000 else 0)))
        rows.append(row)
        us.append([p[0] / 12 for p in row])
        vs.append([p[1] / 12 for p in row])
    mb.shade = campagna
    mb.grid(rows, us, vs, STUCCO, flip=True)
    mb.to_object("Ancient", weld=0)


def blocked(x0, x1, y0, y1):
    if any(x0 < b and x1 > a and y0 < d and y1 > c for a, b, c, d in KEEP_RECTS):
        return True
    return any(math.hypot(max(x0 - cx, 0, cx - x1), max(y0 - cy, 0, cy - y1)) < r for cx, cy, r in KEEP_DISKS)


def wall_quad(mb, a, b, z0, z1, mat=STUCCO):
    length = math.dist(a, b)
    mb.face([(*a, z0), (*b, z0), (*b, z1), (*a, z1)], [(0, z0), (length, z0), (length, z1), (0, z1)], mat)


def openings(mb, a, b, rows, rng, chance=0.86, clear=CLEAR):
    """Dark window and shop panels just in front of the wall a-b. rows: (sill, width, height, pitch)."""
    length = math.dist(a, b)
    ux, uy = (b[0] - a[0]) / length, (b[1] - a[1]) / length
    ox, oy = uy * clear, -ux * clear
    for sill, width, height, pitch in rows:
        count = max(1, int((length - 0.8) / pitch))
        for k in range(count):
            if rng.random() > chance:
                continue
            s = length * (k + 0.5) / count
            p, q = s - width / 2, s + width / 2
            wall_quad(mb, (a[0] + ux * p + ox, a[1] + uy * p + oy), (a[0] + ux * q + ox, a[1] + uy * q + oy), sill, sill + height)


def ring_of(x0, x1, y0, y1):
    corners = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
    return list(zip(corners, corners[1:] + corners[:1]))


def insula(mb, x0, x1, y0, y1, rng, near):
    """Apartment block: shops, rows of small windows, a timber balcony, low tiled roof."""
    floors = rng.choice([3, 3, 4, 4, 5])
    z1 = 4.0 + 3.05 * (floors - 1) + 0.5
    colour = scaled(rng.choice(WALLS), rng.uniform(0.84, 1.0))
    mb.frame = shift(0, 0, GROUND)
    mb.shade = None
    for a, b in ring_of(x0, x1, y0, y1):
        mb.tint = scaled(POMPEIAN, 0.95) if rng.random() < 0.8 else scaled(colour, 0.8)
        wall_quad(mb, a, b, 0, 1.4)
        mb.tint = colour
        wall_quad(mb, a, b, 1.4, z1)
        mb.tint = DARK
        upper = [(4.0 + 3.05 * k + 1.15, 0.85, 1.25, 2.9) for k in range(floors - 1)]
        if near:
            openings(mb, a, b, [(0.0, 2.1, 2.9, 3.6)] + upper, rng, clear=CLEAR_NEAR)
        elif rng.random() < 0.85:
            openings(mb, a, b, [(s, 1.0, 1.4, 4.4) for s, *_ in upper], rng)
    if near:
        mb.tint = WOOD_BROWN
        a, b = ring_of(x0, x1, y0, y1)[rng.choice([0, 1, 2, 3])]
        balcony(mb, a, b, 3.75)
    tile_roof(mb, x0, x1, y0, y1, z1, rng, near)


def balcony(mb, a, b, z):
    length = math.dist(a, b)
    ux, uy = (b[0] - a[0]) / length, (b[1] - a[1]) / length
    home = mb.frame
    mb.frame = home @ Matrix.Translation((*a, 0)) @ Matrix.Rotation(math.atan2(uy, ux), 4, "Z")
    mb.box(1.0, length - 1.0, -0.95, 0, z, z + 0.14, STUCCO, skip="Y")
    mb.box(1.0, length - 1.0, -0.95, -0.88, z + 0.14, z + 1.0, STUCCO)
    mb.frame = home


def tile_roof(mb, x0, x1, y0, y1, z, rng, near):
    mb.tint = scaled(rng.choice(ROOFS), rng.uniform(0.78, 1.0))
    out = 0.55 if near else 0.3
    if near and rng.random() < 0.6:
        soffit = [(x0 - out, y0 - out, z), (x1 + out, y0 - out, z), (x1 + out, y1 + out, z), (x0 - out, y1 + out, z)]
        tint, mb.tint = mb.tint, WOOD_BROWN
        mb.polygon(list(reversed(soffit)), STUCCO)
        mb.tint = tint
    S.hip_roof(mb, x0, x1, y0, y1, z, mb.tint)


def domus(mb, x0, x1, y0, y1, rng, near):
    """House around an open court: roofs fall inward to a small colonnade and a garden."""
    z1, court = rng.uniform(5.2, 7.4), 0.26
    colour = scaled(rng.choice(WALLS), rng.uniform(0.86, 1.0))
    mb.frame, mb.shade = shift(0, 0, GROUND), None
    w, d = x1 - x0, y1 - y0
    inner = (x0 + w * court, x1 - w * court, y0 + d * court, y1 - d * court)
    for a, b in ring_of(x0, x1, y0, y1):
        mb.tint = POMPEIAN
        wall_quad(mb, a, b, 0, 1.3)
        mb.tint = colour
        wall_quad(mb, a, b, 1.3, z1)
        if near:
            mb.tint = DARK
            openings(mb, a, b, [(0.0, 1.9, 2.8, 4.6)], rng, 0.6, CLEAR_NEAR)
    ridge = 0.5
    outer_ring = [(x0 - 0.4, y0 - 0.4, z1), (x1 + 0.4, y0 - 0.4, z1), (x1 + 0.4, y1 + 0.4, z1), (x0 - 0.4, y1 + 0.4, z1)]
    inner_ring = [(inner[0], inner[2], z1 - 1.0), (inner[1], inner[2], z1 - 1.0), (inner[1], inner[3], z1 - 1.0), (inner[0], inner[3], z1 - 1.0)]
    rise = PITCH * min(w, d) * court * ridge
    top_ring = [tuple(o + (i - o) * ridge for o, i in zip(p, q))[:2] + (z1 + rise,) for p, q in zip(outer_ring, inner_ring)]
    mb.tint = scaled(rng.choice(ROOFS), rng.uniform(0.8, 1.0))
    for lower, upper, flip in ((outer_ring, top_ring, False), (top_ring, inner_ring, False)):
        for k in range(4):
            j = (k + 1) % 4
            mb.polygon([lower[k], lower[j], upper[j], upper[k]], TILE)
    mb.tint = scaled(colour, 0.7)
    for a, b in ring_of(*inner):
        wall_quad(mb, b, a, 0, z1 - 1.05)
    mb.tint = srgb(96, 112, 62)
    mb.face([(inner[0], inner[2], 0.05), (inner[1], inner[2], 0.05), (inner[1], inner[3], 0.05), (inner[0], inner[3], 0.05)], [(0, 0), (4, 0), (4, 4), (0, 4)], STUCCO)
    return ((inner[0] + inner[1]) / 2, (inner[2] + inner[3]) / 2)


def blocks(ctx):
    rng = random.Random(126)
    builders = {side: CityBuilder(f"Insulae_{side}") for side in ("West", "East")}
    rects = list(FIRST)
    for rect in OUTER:
        rects += S.split(rect, rng, 58, 5.5)
    count = 0
    for x0, x1, y0, y1 in rects:
        nx, ny = max(1, round((x1 - x0) / 21)), max(1, round((y1 - y0) / 21))
        for i in range(nx):
            for j in range(ny):
                gap = 1.3
                box = (x0 + (x1 - x0) * i / nx + gap / 2, x0 + (x1 - x0) * (i + 1) / nx - gap / 2, y0 + (y1 - y0) * j / ny + gap / 2, y0 + (y1 - y0) * (j + 1) / ny - gap / 2)
                cx, cy = (box[0] + box[1]) / 2, (box[2] + box[3]) / 2
                r = math.hypot(cx, cy + 20)
                if blocked(*box) or r > 400 or rng.random() < 0.05 + 0.22 * max(0.0, (r - 250) / 150):
                    continue
                mb = builders["West" if cx > 0 else "East"]
                near = r < 215
                if rng.random() < 0.30 and min(box[1] - box[0], box[3] - box[2]) > 14:
                    x, y = domus(mb, *box, rng, near)
                    if near or rng.random() < 0.4:
                        size = rng.uniform(0.35, 0.55)
                        ctx.put(rng.choice(["cypress", "pine"]), shift(x, y, GROUND) @ turn(rng.uniform(0, 360)) @ stretch(size, size, size), "Trees")
                else:
                    insula(mb, *box, rng, near)
                count += 1
    suburb(builders, rng)
    for mb in builders.values():
        mb.to_object("Ancient", weld=0)
    print("  ancient houses", count)


def suburb(builders, rng):
    """Loose houses and warehouses between 400 and 1100 m."""
    for _ in range(620):
        r, a = 415 + 720 * rng.random() ** 1.4, rng.uniform(0, 2 * math.pi)
        x, y = r * math.sin(a), -r * math.cos(a)
        if S.on_river(x, y, 60) or math.hypot(x - 90, y + 800) < 90 or math.hypot(x + 330, y - 640) < 130:
            continue
        w, d, h = rng.uniform(8, 17), rng.uniform(6, 11), rng.uniform(5, 13)
        mb = builders["West" if x > 0 else "East"]
        mb.frame, mb.shade = shift(x, y, GROUND) @ turn(rng.choice([0, 90]) + rng.uniform(-14, 14)), None
        mb.tint = scaled(rng.choice(WALLS), rng.uniform(0.78, 0.98))
        for p, q in ring_of(-w, w, -d, d):
            wall_quad(mb, p, q, -1, h)
        S.hip_roof(mb, -w, w, -d, d, h, scaled(rng.choice(ROOFS), rng.uniform(0.75, 1.0)))


def lunette(mb, x, y, z, half, facing, tint=DARK):
    """Semicircular thermal window with two mullions on a wall that faces -Y after the turn."""
    home = mb.frame
    mb.frame = home @ shift(x, y, z) @ turn(facing)
    ring = [(half * math.cos(a), -CLEAR, half * math.sin(a)) for a in (math.pi * k / 14 for k in range(15))]
    mb.tint = tint
    mb.polygon(ring, STUCCO, x_dir=(1, 0, 0))
    mb.tint = WHITE
    path = [(-half, 0, 0), *((-half * math.cos(a), 0, half * math.sin(a)) for a in (math.pi * k / 12 for k in range(1, 12))), (half, 0, 0)]
    mb.sweep([(0, 0), (0.20, 0), (0.20, 0.32), (0, 0.32)], path, STONE, outward=(0, -1, 0))
    for s in (-0.33, 0.33):
        tall = half * math.sqrt(1 - s * s)
        mb.box(s * half - 0.16, s * half + 0.16, -0.16, 0, 0, tall, STONE, skip="YzZ")
    mb.frame = home


def hall(mb, x0, x1, y0, y1, height, colour, windows=True, along_x=None):
    """Tall gabled hall with thermal windows high in the long sides."""
    mb.shade = None
    along = (x1 - x0) >= (y1 - y0) if along_x is None else along_x
    for side, (a, b) in enumerate(ring_of(x0, x1, y0, y1)):
        mb.tint = POMPEIAN
        wall_quad(mb, a, b, 0, 1.8)
        mb.tint = colour
        wall_quad(mb, a, b, 1.8, height)
        lit_side = windows and (side % 2 == 0) == along
        wall_strips(mb, a, b, height - 0.9, max(1, round(math.dist(a, b) / 9.5)) if lit_side else max(2, round(math.dist(a, b) / 5.6)))
    mb.tint = WHITE
    path = [(x1, y0, height - 0.9), (x1, y1, height - 0.9), (x0, y1, height - 0.9), (x0, y0, height - 0.9)]
    mb.sweep([(0, 0), (0.12, 0.05), (0.12, 0.45), (0.45, 0.62), (0.45, 0.86), (0, 0.92)], path, STONE, closed=True)
    home = mb.frame
    if along:
        mb.frame = home @ shift((x0 + x1) / 2, (y0 + y1) / 2) @ turn(90)
        A.gable(mb, (y1 - y0) / 2 + 0.6, -(x1 - x0) / 2 - 0.6, (x1 - x0) / 2 + 0.6, height, PITCH)
    else:
        mb.frame = home @ shift((x0 + x1) / 2, (y0 + y1) / 2)
        A.gable(mb, (x1 - x0) / 2 + 0.6, -(y1 - y0) / 2 - 0.6, (y1 - y0) / 2 + 0.6, height, PITCH)
    mb.frame = home
    if not windows:
        return
    length = (x1 - x0) if along else (y1 - y0)
    count = max(1, round(length / 9.5))
    half = min(3.0, length / count * 0.36)
    for k in range(count):
        s = (k + 0.5) / count
        if along:
            x = x0 + (x1 - x0) * s
            lunette(mb, x, y0, height - half - 1.7, half, 0)
            lunette(mb, x, y1, height - half - 1.7, half, 180)
        else:
            y = y0 + (y1 - y0) * s
            lunette(mb, x0, y, height - half - 1.7, half, -90)
            lunette(mb, x1, y, height - half - 1.7, half, 90)


def wall_strips(mb, a, b, height, count):
    """Flat marble pilasters that divide a tall wall."""
    length = math.dist(a, b)
    home = mb.frame
    mb.frame = home @ Matrix.Translation((*a, 0)) @ Matrix.Rotation(math.atan2(b[1] - a[1], b[0] - a[0]), 4, "Z")
    mb.tint = (0.96, 0.95, 0.92)
    for k in range(count + 1):
        x = 0.4 + (length - 0.8) * k / count
        mb.box(x - 0.36, x + 0.36, -0.14, 0, 0, height, STONE, skip="YzZ")
    mb.box(0, length, -0.12, 0, 1.8, 2.0, STONE, skip="YxX")
    mb.frame = home


def low_wing(mb, x0, x1, y0, y1, height, rng, pitch=5.0):
    mb.shade = None
    for a, b in ring_of(x0, x1, y0, y1):
        mb.tint = POMPEIAN
        wall_quad(mb, a, b, 0, 1.5)
        mb.tint = LIME
        wall_quad(mb, a, b, 1.5, height)
        mb.tint = DARK
        openings(mb, a, b, [(height * 0.52, 1.7, height * 0.26, pitch)], rng, 1.0, CLEAR_NEAR)
    S.hip_roof(mb, x0, x1, y0, y1, height, rng.choice(ROOFS))


def baths_of_agrippa(ctx, mb):
    """Irregular early baths: round central hall, gabled halls around it, two exercise courts."""
    rng = random.Random(25)
    mb.frame = shift(0, 0, GROUND)
    hall(mb, -11, 11, 98, 128, 15.4, LIME)
    hall(mb, -38, -16, 100, 128, 12.0, WALLS[1])
    hall(mb, 16, 38, 100, 128, 12.0, WALLS[1])
    hall(mb, -13, 13, 46.5, 58.5, 13.0, LIME, along_x=True)
    low_wing(mb, -44, -15, 47, 57, 7.6, rng)
    low_wing(mb, 15, 44, 47, 57, 7.6, rng)
    low_wing(mb, -44, -36, 57.5, 99, 7.6, rng)
    low_wing(mb, 36, 44, 57.5, 99, 7.6, rng)
    low_wing(mb, -15.5, -10.8, 99, 128, 8.4, rng)
    low_wing(mb, 10.8, 15.5, 99, 128, 8.4, rng)
    round_hall(mb, 0, 78)
    for x in (-30.5, -20.5, 20.5, 30.5):
        for k in range(7):
            ctx.put("ancient_column_low", shift(x, 61 + 5.8 * k, GROUND) @ stretch(0.72, 0.72, 0.72), "Ancient")
    for x0, x1 in ((-36, -30), (-21, -16), (16, 21), (30, 36)):
        mb.tint = rng.choice(ROOFS)
        high, low = (5.9, 4.9) if x0 in (-36, 16) else (4.9, 5.9)
        a, b = (x0, high), (x1, low)
        quad = [(a[0], 59.5, a[1]), (b[0], 59.5, b[1]), (b[0], 98, b[1]), (a[0], 98, a[1])]
        mb.face(quad, [(0, 0), (0, 6), (38, 6), (38, 0)], TILE)
        mb.tint = WOOD_BROWN
        mb.face([(x, y, z - 0.35) for x, y, z in reversed(quad)], [(38, 0), (38, 6), (0, 6), (0, 0)], STUCCO)


def round_hall(mb, x, y):
    home = mb.frame
    mb.frame = home @ shift(x, y)
    mb.shade, mb.tint = None, POMPEIAN
    mb.lathe([(14.2, 0), (14.2, 1.5)], STUCCO, segments=40)
    mb.tint = LIME
    mb.lathe([(14.2, 1.5), (14.2, 11.6)], STUCCO, segments=40)
    mb.tint = WHITE
    mb.lathe([(14.2, 11.6), (14.35, 11.7), (14.35, 12.1), (14.9, 12.3), (14.9, 12.7), (13.6, 12.8)], STONE, segments=40)
    mb.tint = scaled(LIME, 0.82)
    dome = [(13.6, 12.8), (13.6, 13.3), (12.6, 13.35), (12.6, 13.9), (11.4, 13.95)] + [(11.4 * math.cos(a), 13.95 + 3.4 * math.sin(a)) for a in (math.radians(d) for d in range(15, 76, 12))] + [(2.4, 17.25), (2.4, 17.5), (2.0, 17.5), (2.0, 16.9)]
    mb.lathe(dome, STUCCO, segments=40)
    mb.tint = DARK
    mb.polygon([(2.0 * math.cos(a), 2.0 * math.sin(a), 16.9) for a in (2 * math.pi * k / 20 for k in range(20))], STUCCO)
    for k in range(8):
        a = math.radians(22.5 + 45 * k)
        lunette(mb, 14.2 * math.cos(math.pi / 40) * math.sin(a), -14.2 * math.cos(math.pi / 40) * math.cos(a), 6.6, 2.0, math.degrees(a))
    mb.frame = home


def saepta(ctx, mb):
    """Voting enclosure along the east side, two parallel porticoes with a court between them."""
    y0, y1 = -190.0, 110.0
    mb.frame = shift(0, 0, GROUND)
    mb.shade, mb.tint = None, WHITE
    for x, out in ((-46.0, 1), (-74.0, -1)):
        path = [(x, y0 + 1, 0), (x, y1 - 1, 0)] if out > 0 else [(x, y1 - 1, 0), (x, y0 + 1, 0)]
        long_path = [tuple(Vector(path[0]).lerp(Vector(path[1]), k / 12)) for k in range(13)]
        mb.sweep([(1.2, 0), (1.2, 0.18), (0.85, 0.18), (0.85, 0.36), (-0.5, 0.36)], long_path, STONE)
        mb.sweep([(-0.5, 0.0), (-6.5, 0.0)], [(px, py, 0.36) for px, py, _ in long_path], STONE)
        mb.sweep(A.ENTABLATURE, [(px, py, 7.36) for px, py, _ in long_path], STONE)
    count = 80
    for k in range(count + 1):
        y = y0 + 1.4 + (y1 - y0 - 2.8) * k / count
        near = -70 < y < 60
        ctx.put("ancient_column" if near else "ancient_column_low", shift(-46.0, y, GROUND + 0.36), "Ancient")
        if k % 2 == 0:
            ctx.put("ancient_column_low", shift(-74.0, y, GROUND + 0.36), "Ancient")
    for x, facing in ((-52.0, 1), (-68.0, -1)):
        a, b = ((x, y0), (x, y1)) if facing > 0 else ((x, y1), (x, y0))
        for start, end in ((a, b), (b, a)):
            mb.tint = POMPEIAN
            wall_quad(mb, start, end, 0.0, 1.8)
            mb.tint = LIME
            wall_quad(mb, start, end, 1.8, 11.2)
        mb.tint = scaled(P.BRONZE, 0.55)
        openings(mb, a, b, [(0.36, 2.0, 3.8, 11.2)], random.Random(4), 1.0)
    for x_low, x_high in ((-44.9, -52.0), (-75.1, -68.0)):
        quad = [(x_low, y0, 8.65), (x_low, y1, 8.65), (x_high, y1, 10.9), (x_high, y0, 10.9)]
        slant = math.dist((x_low, 8.65), (x_high, 10.9))
        mb.tint = ROOFS[1]
        mb.face(quad, [(0, 0), (y1 - y0, 0), (y1 - y0, slant), (0, slant)], TILE, flip=x_low < x_high)
        mb.tint = WOOD_BROWN
        mb.face([(x, y, z - 0.30) for x, y, z in quad], [(0, 0), (y1 - y0, 0), (y1 - y0, slant), (0, slant)], STUCCO, flip=x_low > x_high)
    mb.tint = LIME
    for y, end in ((y0, 0), (y1, 1)):
        for xa, xb in ((-75.0, -68.0), (-52.0, -45.0)):
            high_a, high_b = (8.65, 10.9) if xa < -70 else (10.9, 8.65)
            mb.polygon([(xa, y, 0), (xb, y, 0), (xb, y, high_b), (xa, y, high_a)], STUCCO, flip=end == 1)
            mb.polygon([(xa, y + (0.5 if end == 0 else -0.5), 0), (xb, y + (0.5 if end == 0 else -0.5), 0), (xb, y + (0.5 if end == 0 else -0.5), high_b), (xa, y + (0.5 if end == 0 else -0.5), high_a)], STUCCO, flip=end == 0)


def baths_of_nero(mb):
    rng = random.Random(64)
    mb.frame = shift(170, -92, GROUND)
    hall(mb, -30, 30, -12, 12, 21.0, LIME)
    for s in (-1, 1):
        x0, x1 = sorted((s * 32, s * 54))
        hall(mb, x0, x1, -16, 16, 15.0, WALLS[1], along_x=False)
        x0, x1 = sorted((s * 58, s * 86))
        low_wing(mb, x0, x1, -54, -44, 8.5, rng)
        low_wing(mb, x0, x1, 42, 52, 8.5, rng)
        x0, x1 = sorted((s * 78, s * 87))
        low_wing(mb, x0, x1, -43, 41, 8.5, rng)
    hall(mb, -14, 14, 16, 40, 17.0, LIME, along_x=False)
    low_wing(mb, -54, 54, -54, -42, 9.0, rng)
    low_wing(mb, -54, -18, 42, 52, 9.0, rng)
    low_wing(mb, 18, 54, 42, 52, 9.0, rng)


def stadium(mb):
    """Stadium of Domitian, today Piazza Navona: arena between banks of seats."""
    mb.frame = shift(336, -30, GROUND)
    half, straight = 27.0, 92.0
    outline = [(half, -straight - 20), (half, straight)] + [(half * math.cos(a), straight + half * math.sin(a)) for a in (math.pi * k / 16 for k in range(1, 16))] + [(-half, straight), (-half, -straight - 20)]
    path = [(x, -y, 0) for x, y in reversed(outline)]
    path = path[::-1] if (Vector(path[1]) - Vector(path[0])).cross(Vector((0, 0, 1))).x * path[0][0] < 0 else path
    mb.shade, mb.tint = None, (0.93, 0.92, 0.89)
    seats = [(0.0, 2.2)] + [p for k in range(9) for p in ((-0.0 + 2.3 * k, 2.2 + 1.35 * k), (2.3 * k, 2.2 + 1.35 * (k + 1)))][1:] + [(23.0, 14.35)]
    mb.sweep([(23.6, 0.0), (23.6, 6.4), (23.9, 6.6), (23.6, 7.0), (23.6, 13.4), (24.2, 13.9), (24.2, 14.6), (22.8, 14.6), (22.8, 14.35)] + list(reversed(seats)) + [(0.0, 0.0)], path, STONE)
    mb.tint = DARK
    for a, b in zip(path, path[1:]):
        d = (Vector(b) - Vector(a)).normalized()
        n = d.cross(Vector((0, 0, 1)))
        p, q = Vector(a) + n * 23.6, Vector(b) + n * 23.6
        if (q - p).length > 1:
            openings(mb, (p.x, p.y), (q.x, q.y), [(0.0, 2.6, 4.6, 5.0), (7.6, 2.4, 4.0, 5.0)], random.Random(1), 1.0)
    mb.tint = srgb(206, 184, 140)
    mb.polygon([(x, -y, 0.06) for x, y in reversed(outline)], STUCCO)


def theatre_of_pompey(mb):
    mb.frame = shift(236, 352, GROUND) @ turn(100)
    mb.shade, mb.tint = None, (0.93, 0.92, 0.89)
    seats = [(24.0, 0.0), (24.0, 1.2)]
    for k in range(11):
        seats += [(24.0 + 4.0 * k, 1.2 + 2.3 * (k + 1)), (24.0 + 4.0 * (k + 1), 1.2 + 2.3 * (k + 1))]
    seats += [(68.0, 27.5), (71.0, 27.5), (71.0, 0.0)]
    mb.lathe(list(reversed(seats)), STONE, a0=90, a1=270, segments=36)
    mb.box(-70, 70, -14, -2, 0, 22, STONE, skip="z")
    mb.tint = DARK
    openings(mb, (-70, -14), (70, -14), [(1.0, 2.4, 4.4, 7.0), (8.0, 2.4, 4.4, 7.0), (15.0, 2.2, 4.0, 7.0)], random.Random(1), 1.0)


def mausoleum_of_augustus(ctx, mb):
    mb.frame = shift(90, -800, GROUND)
    mb.shade, mb.tint = None, WHITE
    mb.lathe([(43.5, 0), (43.5, 11), (44.3, 11.6), (44.3, 12.2), (42.6, 12.3)], STONE, segments=48)
    mb.tint = srgb(96, 108, 66)
    mb.lathe([(42.6, 12.3), (22.0, 20.5)], STUCCO, segments=40)
    mb.tint = WHITE
    mb.lathe([(20.0, 19.0), (20.0, 29.5), (20.8, 30), (20.8, 30.6), (19.5, 30.7)], STONE, segments=36)
    mb.tint = srgb(96, 108, 66)
    mb.lathe([(19.5, 30.7), (3.0, 38.0), (0.0, 38.2)], STUCCO, segments=32)
    mb.tint = (1.0, 0.9, 0.7)
    tube(mb, [(0, 0, 38), (0, 0, 41), (0, 0, 43.4)], [1.5, 1.1, 0.5], BRONZE, 8)
    rng = random.Random(14)
    for k in range(34):
        a, r = rng.uniform(0, 2 * math.pi), rng.uniform(26, 40)
        z = 12.3 + (42.6 - r) / 20.6 * 8.2
        size = rng.uniform(0.6, 0.85)
        ctx.put("cypress", mb.frame @ shift(r * math.cos(a), r * math.sin(a), z) @ stretch(size, size, size), "Trees")


def capitoline(ctx, mb):
    """Hill with the temple of Jupiter Optimus Maximus."""
    mb.frame = shift(-330, 640, GROUND)
    mb.shade, mb.tint = lambda p: campagna(Vector((p.x * 3, p.y * 3, 40))), WHITE
    rows = []
    for r, z in ((128, -1), (112, 9), (88, 23), (66, 30), (0, 31)):
        rows.append([(r * (1 + 0.14 * math.sin(3 * a + 1)) * math.sin(a), -0.72 * r * (1 + 0.14 * math.sin(3 * a + 1)) * math.cos(a), z) for a in (2 * math.pi * k / 36 for k in range(37))])
    mb.grid(rows, [6 * k for k in range(37)], [0, 18, 36, 56, 120], STUCCO)
    mb.shade = None
    A.temple(mb, lambda m: ctx.put("ancient_column_low", m @ stretch(2.3, 2.3, 2.3), "Ancient"), -8, -16, -28, 6, 9.0, 6, 34.5, 16.5)


def temple_of_matidia(ctx, mb):
    """Dedicated in 119 north-east of the Pantheon."""
    mb.frame = shift(-160, -128, GROUND)
    mb.shade = None
    A.temple(mb, lambda m: ctx.put("ancient_column_low", m @ stretch(1.72, 1.72, 1.72), "Ancient"), 0, -22, 0, 8, 5.2, 11, 3.6, 12.2)
    rng = random.Random(8)
    for box in ((-60, 60, 36, 43), (-61, -54, -40, 35), (54, 61, -40, 35)):
        low_wing(mb, *box, 7.2, rng, 6.0)


def lake(ctx):
    x0, x1, y0, y1 = LAKE
    water = CityBuilder("StagnumAgrippae")
    level = GROUND - 0.55
    xs = [x0 + (x1 - x0) * k / 6 for k in range(7)]
    ys = [y0 + (y1 - y0) * k / 8 for k in range(9)]
    water.grid([[(x, y, level) for x in xs] for y in ys], xs, ys, WATER)
    water.to_object("Ancient", weld=0)
    ctx.waters.append("StagnumAgrippae")


def gardens(ctx, mb):
    """Marble kerb and steps of the lake, round temple, hedges, plane walks and pines."""
    x0, x1, y0, y1 = LAKE
    mb.frame = shift(0, 0, GROUND)
    mb.shade, mb.tint = None, WHITE
    path = [(x0, y0, 0), (x0, y1, 0), (x1, y1, 0), (x1, y0, 0)]
    mb.sweep([(0.0, -0.9), (0.0, -0.45), (-0.45, -0.45), (-0.45, 0.0), (-0.9, 0.0), (-0.9, 0.22), (-1.7, 0.22), (-1.7, 0.0)], path, STONE, closed=True)
    monopteros(ctx, mb, (x0 + x1) / 2, y1 + 14)
    rng = random.Random(33)
    hedge_tint = srgb(120, 142, 88)
    gx0, gx1, gy0, gy1 = GARDEN
    mb.tint = hedge_tint
    for x in (x0 - 10, x1 + 10):
        for k in range(7):
            y = y0 + 4 + 18.4 * k
            hedge(mb, x - 1.0, x + 1.0, y, y + 13, 1.3)
    for y in (y0 - 12, y0 - 26):
        for k in range(6):
            x = x0 + 2 + 16.5 * k
            hedge(mb, x, x + 11, y - 1.0, y + 1.0, 1.3)
    for k in range(64):
        x, y = rng.uniform(gx0 + 4, gx1 - 4), rng.uniform(gy0 + 4, gy1 - 4)
        if x0 - 8 < x < x1 + 8 and y0 - 8 < y < y1 + 22:
            continue
        size = rng.uniform(0.7, 1.25)
        ctx.put("pine" if rng.random() < 0.55 else "cypress", shift(x, y, GROUND) @ turn(rng.uniform(0, 360)) @ stretch(size, size, size), "Trees")
    for x in (x0 - 5.5, x1 + 5.5):
        for k in range(12):
            size = rng.uniform(0.62, 0.72)
            ctx.put("pine", shift(x, y0 + 5 + 10.8 * k, GROUND) @ turn(rng.uniform(0, 360)) @ stretch(size, size, size), "Trees")
    for k in range(5):
        x = x0 + 10 + 19.5 * k
        mb.tint = WHITE
        top = A.statue_base(mb, x, y0 - 5, 0, 0.45, 1.2)
        ctx.put(("statue_toga", "statue_matron")[k % 2], shift(x, y0 - 5, GROUND + top) @ stretch(1.2, 1.2, 1.2), "Ancient")


def hedge(mb, x0, x1, y0, y1, h):
    mb.shade = lambda p: (0.55 + 0.45 * p.z / h,) * 3
    mb.box(x0, x1, y0, y1, 0, h, LEAF, skip="z")
    mb.shade = None


def monopteros(ctx, mb, x, y):
    home = mb.frame
    mb.frame = home @ shift(x, y)
    mb.tint = WHITE
    mb.lathe([(6.4, 0), (6.4, 0.25), (6.0, 0.25), (6.0, 0.5), (5.6, 0.5), (5.6, 0.75), (0, 0.75)], STONE, segments=28)
    for k in range(10):
        a = 2 * math.pi * k / 10
        ctx.put("ancient_column", mb.frame @ shift(4.7 * math.cos(a), 4.7 * math.sin(a), 0.75) @ stretch(0.9, 0.9, 0.9), "Ancient")
    z = 0.75 + 6.3
    mb.lathe([(4.2, z), (5.2, z), (5.2, z + 0.75), (5.7, z + 0.95), (5.7, z + 1.1)], STONE, segments=28)
    mb.lathe([(4.2, z), (4.2, z + 1.1)], STONE, segments=28, flip=True)
    mb.tint = ROOFS[0]
    mb.lathe([(5.8, z + 1.08), (3.8, z + 2.2), (1.6, z + 3.0), (0.3, z + 3.3), (0.0, z + 3.9)], TILE, segments=28)
    mb.tint = WOOD_BROWN
    mb.lathe([(0.0, z + 1.0), (4.2, z + 1.0)], STUCCO, segments=20)
    mb.frame = home


def countryside(ctx):
    """Umbrella pines and cypresses on the hills, denser than today."""
    rng = random.Random(77)
    for azimuth, distance, top, spread, depth in S.HILLS:
        for _ in range(max(3, int(top * 0.075))):
            a = math.radians(azimuth + rng.gauss(0, spread * 0.55))
            r = distance + rng.gauss(0, depth * 0.32)
            if not 1250 < r < 4600:
                continue
            for _ in range(rng.choice([4, 7, 11])):
                x, y = r * math.sin(a) + rng.gauss(0, 50), -r * math.cos(a) + rng.gauss(0, 50)
                size = rng.uniform(0.95, 1.6)
                ctx.put("pine" if rng.random() < 0.7 else "cypress", shift(x, y, S.ground_height(x, y) - 1) @ turn(rng.uniform(0, 360)) @ stretch(size * 1.25, size * 1.25, size), "Trees")
    for _ in range(70):
        r, a = rng.uniform(430, 1150), rng.uniform(0, 2 * math.pi)
        x, y = r * math.sin(a), -r * math.cos(a)
        if S.on_river(x, y, 55):
            continue
        size = rng.uniform(0.8, 1.4)
        ctx.put(rng.choice(["pine", "cypress"]), shift(x, y, S.ground_height(x, y)) @ turn(rng.uniform(0, 360)) @ stretch(size, size, size), "Trees")


def build(ctx):
    ground_cells()
    far_ground()
    blocks(ctx)
    lake(ctx)
    S.river(ctx)
    near = CityBuilder("PublicBuildings")
    baths_of_agrippa(ctx, near)
    saepta(ctx, near)
    gardens(ctx, near)
    near.to_object("Ancient", smooth_angle=35)
    far = CityBuilder("Monuments")
    baths_of_nero(far)
    stadium(far)
    theatre_of_pompey(far)
    mausoleum_of_augustus(ctx, far)
    capitoline(ctx, far)
    temple_of_matidia(ctx, far)
    far.to_object("Ancient", smooth_angle=35)
    countryside(ctx)
