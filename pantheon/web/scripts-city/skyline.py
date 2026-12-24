"""The city beyond the piazza: ground, roof blocks, landmark silhouettes, trees and hills."""

import math
import random

import palette as P
import roofs as R
from city_kit import CityBuilder, place, scaled, shift, srgb, stretch, tube, turn
from city_plan import GROUND, PITCH
from fountain import blob_on
from mathutils import Matrix, Vector, noise

COBBLE, STONE, STUCCO, TILE, FAR, LEAF, WOOD, PINK = "cobble_sampietrini", "marble_weathered", "stucco", "roof_tile", "city_far", "foliage", "shutter_wood", "granite_pink"
BAY = 3.2
NEAR_R, FAR_R = 430.0, 1500.0
PAINTS = [P.STUCCO[k] for k in ("ochre", "apricot", "terracotta", "cream", "straw", "sand", "sand", "rose", "orange", "white", "cream", "dusty_red")]

# Rectangles x0, x1, y0, y1 of the first ring of blocks. Their edges continue the streets of the footprint plan.
FIRST_RING = [
    (-62, -20, -168, -122.6), (-14, 22, -168, -122.6), (28, 62, -168, -122.6),
    (-112, -48.6, -120, -61), (-112, -66, -168, -126), (-112, -52.6, -53, 20),
    (48.6, 112, -120, -61), (68, 112, -168, -126), (52.6, 112, -54, 34),
    (-52, 14, 63, 112), (19, 52, 63, 112), (58, 112, 43, 112), (-112, -86, 60, 112), (-80, -58, 66, 112),
]
OUTER_RING = [(-440, 440, -440, -174), (-440, 440, 118, 440), (-440, -118, -168, 112), (118, 440, -168, 112)]
LANDMARK_SPOTS = [(186, 26, 44), (330, -24, 40), (236, 286, 36), (-104, 330, 34), (-196, -40, 34), (-102, 41, 25), (-20, -262, 34), (-165, -262, 24)]
SQUARES = [(-86.0, -52.6, 20.0, 62.0)]


LANDMARK_BOXES = [(-62.0, 22.0, -286.0, -240.0), (140.0, 232.0, 6.0, 46.0)]


def outline_overlaps(x0, x1, y0, y1):
    for cx, cy, r in LANDMARK_SPOTS:
        dx, dy = max(x0 - cx, 0, cx - x1), max(y0 - cy, 0, cy - y1)
        if math.hypot(dx, dy) < r * 0.72:
            return True
    return any(x0 < b and x1 > a and y0 < d and y1 > c for a, b, c, d in SQUARES + LANDMARK_BOXES)


def split(rect, rng, limit, street):
    x0, x1, y0, y1 = rect
    w, d = x1 - x0, y1 - y0
    if max(w, d) <= limit:
        return [rect]
    at = rng.uniform(0.38, 0.62)
    gap = street / 2
    if w >= d:
        m = x0 + w * at
        return split((x0, m - gap, y0, y1), rng, limit, street) + split((m + gap, x1, y0, y1), rng, limit, street)
    m = y0 + d * at
    return split((x0, x1, y0, m - gap), rng, limit, street) + split((x0, x1, m + gap, y1), rng, limit, street)


def houses_of_block(rect, rng, gaps):
    """Two or more bands of houses with a ridge along the street and, in deep blocks, a courtyard."""
    x0, x1, y0, y1 = rect
    along_x = (x1 - x0) >= (y1 - y0)
    length, depth = (x1 - x0, y1 - y0) if along_x else (y1 - y0, x1 - x0)
    bands = max(1, round(depth / 13.5))
    band = depth / bands
    houses = []
    for b in range(bands):
        cursor = 0.0
        while cursor < length - 0.5:
            width = min(rng.uniform(9.5, 19.0), length - cursor)
            if length - cursor - width < 7.0:
                width = length - cursor
            if bands >= 3 and 0 < b < bands - 1 and rng.random() < 0.55:
                middle = (cursor + width / 2, (b + 0.5) * band)
                gaps.append(bend(x0 + middle[0], y0 + middle[1]) if along_x else bend(x0 + middle[1], y0 + middle[0]))
                cursor += width
                continue
            a0, a1, c0, c1 = cursor, cursor + width, b * band, (b + 1) * band
            box = (x0 + a0, x0 + a1, y0 + c0, y0 + c1) if along_x else (x0 + c0, x0 + c1, y0 + a0, y0 + a1)
            streets = {side for side, open_side in ((3, a0 == 0.0), (1, a1 > length - 0.5), (0 if along_x else 2, b == 0), (2 if along_x else 0, b == bands - 1)) if open_side}
            houses.append((box, along_x, streets))
            cursor += width
    return houses


def bend(x, y):
    """Organic distortion of the street grid that fades out near the piazza."""
    keep = max(abs(x) - 114, abs(y + 28) - 142, 0) / 70
    amount = min(keep, 1.0) * 17
    p = Vector((x / 150, y / 150, 0))
    return x + amount * noise.noise(p + Vector((3, 7, 1))), y + amount * noise.noise(p + Vector((11, 2, 5)))


def base_corners(box, along_x):
    x0, x1, y0, y1 = box
    corners = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
    if not along_x:
        corners = [corners[1], corners[2], corners[3], corners[0]]
    return [Vector((*bend(*c), GROUND)) for c in corners]


def street_front(ctx, mb, box, along_x, streets, lit):
    """Stone shop frames and house doors that cover ground floor bays of the painted facade, plus a lantern."""
    rng = random.Random(round(box[0] * 13 + box[2] * 7))
    corners = base_corners(box, along_x)
    for side in streets:
        a, b = corners[side], corners[(side + 1) % 4]
        length = (b - a).length
        bays = max(1, round(length / BAY))
        pitch = length / bays
        mb.shade = None
        mb.frame = Matrix.Translation(a) @ Matrix.Rotation(math.atan2(b.y - a.y, b.x - a.x), 4, "Z")
        for k in range(bays):
            if rng.random() > 0.44:
                continue
            shop_bay(ctx, mb, pitch * (k + 0.5), min(1.27, pitch / 2 - 0.05), rng)
        if lit and bays >= 3 and rng.random() < 0.5 and len(ctx.lamps) < 84:
            x = pitch * (bays // 2)
            ctx.put("lamp_wall", mb.frame @ shift(x, 0, 4.0), "Street")
            point = mb.frame @ Vector((x, -0.78, 4.25))
            ctx.lamps.append(dict(x=round(point.x, 3), y=round(point.y, 3), z=round(point.z, 3), kind="wall"))
        mb.frame = Matrix.Identity(4)


def shop_bay(ctx, mb, x, half, rng):
    top, door = 3.22, rng.random() < 0.34
    inner, head = (0.72, 2.65) if door else (half - 0.22, 2.80)
    mb.tint = rng.choice([P.PLASTER_GREY, scaled(P.PLASTER_TRIM, 0.85), srgb(196, 178, 150)])
    out = -0.10
    ring = [(x - half, 0), (x - inner, 0), (x - inner, head), (x + inner, head), (x + inner, 0), (x + half, 0), (x + half, top), (x - half, top)]
    strips = [(x - half, x - inner, 0, top), (x + inner, x + half, 0, top), (x - inner, x + inner, head, top)]
    for x0, x1, z0, z1 in strips:
        mb.face([(x0, out, z0), (x1, out, z0), (x1, out, z1), (x0, out, z1)], [(x0, z0), (x1, z0), (x1, z1), (x0, z1)], STUCCO)
    for x0, flip in ((x - half, True), (x + half, False), (x - inner, False), (x + inner, True)):
        mb.face([(x0, out, 0), (x0, 0, 0), (x0, 0, top), (x0, out, top)], [(0, 0), (0.1, 0), (0.1, top), (0, top)], STUCCO, flip=flip)
    mb.face([(x - half, out, top), (x + half, out, top), (x + half, 0, top), (x - half, 0, top)], [(0, 0), (2, 0), (2, 0.1), (0, 0.1)], STUCCO)
    if door:
        mb.tint = P.PAINT[rng.choice(["walnut", "green", "brown"])]
        for x0, x1 in ((x - inner, x - 0.015), (x + 0.015, x + inner)):
            mb.face([(x0, -0.03, 0), (x1, -0.03, 0), (x1, -0.03, head), (x0, -0.03, head)], [(x0, 0), (x1, 0), (x1, head), (x0, head)], WOOD)
        return
    mb.tint = P.PAINT[rng.choice(["walnut", "green", "oxblood"])]
    mb.face([(x - inner, -0.05, 0), (x + inner, -0.05, 0), (x + inner, -0.05, 0.5), (x - inner, -0.05, 0.5)], [(0, 0), (2, 0), (2, 0.5), (0, 0.5)], WOOD)
    glass = ctx.builders["shop"]
    glass.frame, glass.tint = mb.frame, (rng.random(), rng.random(), 1.0)
    glass.face([(x - inner, -0.04, 0.5), (x + inner, -0.04, 0.5), (x + inner, -0.04, head), (x - inner, -0.04, head)], [(x - inner, 0.5), (x + inner, 0.5), (x + inner, head), (x - inner, head)], "shop_glass")


def cheap_house(mb, box, along_x, rng, detail):
    height = rng.choice([13.6, 16.6, 16.6, 19.8, 19.8, 22.6]) * rng.uniform(0.94, 1.06)
    colour = scaled(rng.choice(PAINTS), rng.uniform(0.80, 1.05))
    base = base_corners(box, along_x)
    top = [p + Vector((0, 0, height)) for p in base]
    floors = max(3, round(height / 3.5))
    mb.shade = None
    shift_u = rng.randrange(4) * BAY
    for k in range(4):
        a, b = base[k], base[(k + 1) % 4]
        bays = max(1, round((b - a).length / BAY))
        lit = colour if detail else scaled(colour, 0.97)
        rows = [(0.0, 0.62), (0.16, 0.92), (1.0, 1.0)] if detail else [(0.0, 0.85), (1.0, 1.0)]
        for (t0, s0), (t1, s1) in zip(rows, rows[1:]):
            quad = [a.lerp(top[k], t0), b.lerp(top[(k + 1) % 4], t0), b.lerp(top[(k + 1) % 4], t1), a.lerp(top[k], t1)]
            v0, v1 = t0 * floors * BAY, t1 * floors * BAY
            shades = (s0, s0, s1, s1)
            mb.tint = lit
            mb.shade = lambda p, q=quad, s=shades: (s[0] if (p - q[0]).length < 1e-3 or (p - q[1]).length < 1e-3 else s[2],) * 3
            mb.face(quad, [(shift_u, v0), (shift_u + bays * BAY, v0), (shift_u + bays * BAY, v1), (shift_u, v1)], FAR)
    mb.shade = None
    flat = rng.random() < 0.20
    if flat:
        flat_top(mb, top, colour, rng, detail)
    else:
        gable_top(mb, top, colour, rng, detail)
    return GROUND + height if flat else None


TERRACE_TONES = [srgb(176, 128, 102), srgb(166, 120, 96), srgb(170, 156, 138), srgb(150, 142, 132)]


def flat_top(mb, top, colour, rng, detail):
    mb.tint = scaled(rng.choice(TERRACE_TONES), rng.uniform(0.75, 1.0))
    mb.face(top, [(p.x, p.y) for p in top], STUCCO)
    if not detail:
        return
    centre = sum(top, Vector()) / 4
    mb.tint = colour
    for a, b in zip(top, top[1:] + top[:1]):
        up = Vector((0, 0, 0.9))
        inner_a, inner_b = a.lerp(centre, 0.03), b.lerp(centre, 0.03)
        mb.face([a, b, b + up, a + up], [(0, 0), (6, 0), (6, 0.9), (0, 0.9)], STUCCO)
        mb.face([b, a, a + up, b + up], [(0, 0), (6, 0), (6, 0.9), (0, 0.9)], STUCCO)
    hut = [p.lerp(centre, 0.55) for p in top]
    up = Vector((0, 0, 2.7))
    for a, b in zip(hut, hut[1:] + hut[:1]):
        mb.face([a, b, b + up, a + up], [(0, 0), (4, 0), (4, 2.7), (0, 2.7)], STUCCO)
    mb.tint = roof_tone(rng)
    mb.face([p + up for p in hut], [(p.x, p.y) for p in hut], TILE)


ROOF_TONES = [(1.0, 0.88, 0.72), (1.0, 0.94, 0.82), (0.90, 0.82, 0.70), (0.80, 0.78, 0.72), (1.0, 0.82, 0.64), (0.68, 0.64, 0.58)]


def roof_tone(rng):
    return scaled(rng.choice(ROOF_TONES), rng.uniform(0.74, 1.0))


def gable_top(mb, top, colour, rng, detail):
    a, b, c, d = top
    along, depth = (b - a).normalized(), (d - a).length
    rise = PITCH * depth / 2
    out = 0.45 if detail else 0.0
    ridge_a, ridge_b = (a + d) / 2 + Vector((0, 0, rise)), (b + c) / 2 + Vector((0, 0, rise))
    mb.tint = scaled(colour, 0.96)
    mb.face([a, ridge_a, d], [(0, 0), (depth / 2, rise), (depth, 0)], STUCCO, flip=True)
    mb.face([b, c, ridge_b], [(0, 0), (depth, 0), (depth / 2, rise)], STUCCO)
    mb.tint = roof_tone(rng)
    slant = depth / 2 * math.sqrt(1 + PITCH**2)
    length = (b - a).length
    drop = Vector((0, 0, -PITCH * out))
    for p, q, r, s in ((a, b, ridge_b, ridge_a), (c, d, ridge_a, ridge_b)):
        way = (p - (s if p is a else s)).normalized()
        flat_out = Vector((way.x, way.y, 0)).normalized() * out if out else Vector()
        side = (q - p).normalized() * (0.12 if detail else 0)
        quad = [p + flat_out + drop - side, q + flat_out + drop + side, r + side, s - side]
        mb.face(quad, [(0, 0), (length, 0), (length, slant), (0, slant)], TILE)
        if detail:
            under = [quad[1], quad[0], p - side, q + side]
            keep, mb.tint = mb.tint, scaled(P.PAINT["walnut"], 1.0)
            mb.face(under, [(0, 0), (length, 0), (length, 0.5), (0, 0.5)], WOOD)
            mb.tint = keep
    if detail:
        for _ in range(rng.choice([1, 1, 2])):
            t, s = rng.uniform(0.15, 0.85), rng.uniform(0.18, 0.40)
            foot = a.lerp(b, t).lerp(d.lerp(c, t), s)
            small_chimney(mb, foot + Vector((0, 0, PITCH * depth * s)), rng, colour)
        if rng.random() < 0.16:
            loggia(mb, (ridge_a + ridge_b) / 2, along, rng)


def small_chimney(mb, foot, rng, colour):
    w, l, h = rng.uniform(0.25, 0.4), rng.uniform(0.3, 0.7), rng.uniform(1.0, 1.8)
    mb.tint = scaled(colour, 0.85)
    x, y, z = foot
    mb.box(x - w, x + w, y - l, y + l, z - 0.5, z + h, STUCCO, skip="zZ")
    mb.tint = (0.85, 0.85, 0.85)
    mb.box(x - w - 0.1, x + w + 0.1, y - l - 0.1, y + l + 0.1, z + h, z + h + 0.12, TILE, skip="z")


def loggia(mb, centre, along, rng):
    home = mb.frame
    mb.frame = home @ Matrix.Translation(centre) @ Matrix.Rotation(math.atan2(along.y, along.x), 4, "Z")
    w, d, h = rng.uniform(1.9, 3.0), 1.8, 2.7
    mb.tint = rng.choice(PAINTS)
    mb.box(-w, w, -d, d, -1.2, h, FAR, skip="zZ")
    mb.tint = (0.9, 0.9, 0.9)
    o = 0.35
    ring = [(-w - o, -d - o, h), (w + o, -d - o, h), (w + o, d + o, h), (-w - o, d + o, h)]
    peak = [(-w * 0.4, 0, h + 0.8), (w * 0.4, 0, h + 0.8)]
    for face in ([ring[0], ring[1], peak[1], peak[0]], [ring[1], ring[2], peak[1]], [ring[2], ring[3], peak[0], peak[1]], [ring[3], ring[0], peak[0]]):
        mb.polygon(face, TILE)
    mb.frame = home


def near_blocks(ctx):
    ctx.gaps, spots = [], []
    rng = random.Random(41)
    builders = {}
    rects = list(FIRST_RING)
    for ring in OUTER_RING:
        rects += split(ring, rng, 62, 6.5)
    count = 0
    for rect in rects:
        for box, along_x, streets in houses_of_block(rect, rng, ctx.gaps):
            cx, cy = (box[0] + box[1]) / 2, (box[2] + box[3]) / 2
            r = math.hypot(cx, cy)
            if r > NEAR_R or outline_overlaps(*box):
                continue
            quarter = "West" if cx > 0 else "East"
            mb = builders.setdefault(quarter, CityBuilder(f"Blocks_{quarter}"))
            near = math.hypot(cx, cy + 28)
            terrace = cheap_house(mb, box, along_x, rng, detail=near < 235)
            if near < 168:
                street_front(ctx, mb, box, along_x, streets, near < 150)
            if terrace and near < 200:
                spots.append((*bend(cx, cy + 0.36 * (box[3] - box[2])), terrace))
            if near < 190 and rng.random() < 0.5 and not terrace:
                ctx.put("antenna", shift(*bend(cx, cy), GROUND + 21.5 + rng.uniform(-1.5, 1.5)) @ turn(rng.uniform(0, 360)), "Trees")
            count += 1
    for mb in builders.values():
        mb.to_object("Skyline", weld=0)
    terrace_plants(ctx, spots)
    print("  near houses", count)


def far_blocks():
    """Coarse carpet of roofs out to 1.5 km, 34 m cells."""
    rng = random.Random(43)
    mb = CityBuilder("BlocksFar")
    cell = 52.0
    reach = int(FAR_R / cell) + 1
    for i in range(-reach, reach + 1):
        for j in range(-reach, reach + 1):
            x = (i + 0.5) * cell + 14 * noise.noise(Vector((i * 0.37, j * 0.37, 1)))
            y = (j + 0.5) * cell + 14 * noise.noise(Vector((i * 0.37, j * 0.37, 9)))
            r = math.hypot(x, y)
            if not NEAR_R + 14 < r < FAR_R or on_river(x, y) or near_far_landmark(x, y) or rng.random() < 0.05 + 0.10 * (r / FAR_R) ** 2:
                continue
            far_house(mb, x, y, rng, cell)
    roof_carpet(mb)
    mb.to_object("Skyline", weld=0)


def roof_carpet(mb):
    """Suburbs at 1.5 to 2.9 km: one roof plane and one lit wall per house."""
    rng = random.Random(47)
    for _ in range(1440):
        r, a = 1490 + 1450 * rng.random() ** 1.35, rng.uniform(0, 2 * math.pi)
        x, y = r * math.sin(a), -r * math.cos(a)
        if on_river(x, y, 60) or near_far_landmark(x, y) or ground_height(x, y) > GROUND + 34:
            continue
        w, d, h = rng.uniform(13, 26), rng.uniform(5, 8), rng.uniform(12, 22)
        mb.frame = shift(x, y, ground_height(x, y)) @ turn(math.degrees(a) + 180 + rng.choice([-14, -6, 5, 13]))
        mb.tint = scaled(rng.choice(PAINTS), rng.uniform(0.72, 0.95))
        mb.face([(-w, -d, -6), (w, -d, -6), (w, -d, h), (-w, -d, h)], [(0, 0), (round(2 * w / BAY) * BAY, 0), (round(2 * w / BAY) * BAY, 5 * BAY), (0, 5 * BAY)], FAR)
        mb.tint = roof_tone(rng)
        mb.face([(-w, -d, h), (w, -d, h), (w - 3, d, h + 4), (-w + 3, d, h + 4)], [(0, 0), (2 * w, 0), (2 * w, 2 * d), (0, 2 * d)], TILE)


def far_house(mb, x, y, rng, cell):
    w, d, h = rng.uniform(0.62, 0.86) * cell, rng.uniform(0.40, 0.80) * cell, rng.uniform(13, 22)
    mb.frame = shift(x, y, ground_height(x, y)) @ turn(rng.uniform(-20, 20) + rng.choice([0, 90]))
    colour = scaled(rng.choice(PAINTS), rng.uniform(0.75, 0.98))
    a, b = w / 2, d / 2
    mb.tint = colour
    for (px, py), (qx, qy) in zip(((-a, -b), (a, -b), (a, b), (-a, b)), ((a, -b), (a, b), (-a, b), (-a, -b))):
        outward = mb.frame.to_3x3() @ Vector((qy - py, px - qx, 0)).normalized()
        if math.hypot(x, y) > 800 and outward.x * x + outward.y * y > 0.55 * math.hypot(x, y):
            continue
        length = round(math.dist((px, py), (qx, qy)) / BAY) * BAY
        tall = round(h / 3.4) * BAY
        mb.face([(px, py, -4), (qx, qy, -4), (qx, qy, h), (px, py, h)], [(0, 0), (length, 0), (length, tall), (0, tall)], FAR)
    tone = rng.uniform(0.70, 1.08)
    if rng.random() < 0.25:
        mb.tint = scaled(rng.choice(TERRACE_TONES), 0.85 * min(tone, 1.0))
        mb.face([(-a, -b, h), (a, -b, h), (a, b, h), (-a, b, h)], [(-a, -b), (a, -b), (a, b), (-a, b)], STUCCO)
        return
    mb.tint = roof_tone(rng)
    rise, inset = b * PITCH * 1.1, b * 0.8
    ring = [(-a - 0.4, -b - 0.4, h), (a + 0.4, -b - 0.4, h), (a + 0.4, b + 0.4, h), (-a - 0.4, b + 0.4, h)]
    peak = [(-a + inset, 0, h + rise), (a - inset, 0, h + rise)]
    for face in ([ring[0], ring[1], peak[1], peak[0]], [ring[1], ring[2], peak[1]], [ring[2], ring[3], peak[0], peak[1]], [ring[3], ring[0], peak[0]]):
        mb.polygon(face, TILE)


RIVER = [(620, -1700), (560, -1150), (760, -760), (980, -560), (860, -260), (900, 120), (720, 480), (420, 820), (330, 1250), (520, 1800)]


def on_river(x, y, width=52):
    p = Vector((x, y))
    for a, b in zip(RIVER, RIVER[1:]):
        a, b = Vector(a), Vector(b)
        t = max(0, min(1, (p - a).dot(b - a) / (b - a).length_squared))
        if (p - a.lerp(b, t)).length < width:
            return True
    return False


FAR_LANDMARKS = [(1700, -470, 170), (-470, 560, 85), (-640, -520, 40), (560, 330, 40)]


def near_far_landmark(x, y):
    return any(math.hypot(x - a, y - b) < r for a, b, r in FAR_LANDMARKS)


HILLS = [
    # azimuth in degrees from north through west, distance, height, angular width, radial width
    (62, 3600, 125, 17, 900), (102, 2100, 78, 16, 420), (128, 2600, 70, 14, 520), (318, 1500, 44, 13, 330), (286, 1900, 46, 16, 420),
    (252, 2100, 48, 16, 460), (214, 2100, 44, 13, 420), (186, 2300, 46, 12, 420), (20, 4300, 95, 20, 800), (345, 4600, 80, 18, 800), (232, 5200, 150, 26, 900), (165, 4700, 70, 26, 900),
]


def ground_height(x, y):
    r = math.hypot(x, y)
    if r < 900:
        return GROUND
    azimuth = math.degrees(math.atan2(x, -y)) % 360
    height = 0.0
    for centre, distance, top, spread, depth in HILLS:
        delta = (azimuth - centre + 180) % 360 - 180
        height += top * math.exp(-((delta / spread) ** 2)) * math.exp(-(((r - distance) / depth) ** 2))
    grain = noise.fractal(Vector((x / 420, y / 420, 2)), 0.9, 2.1, 4)
    base = min((r - 900) / 900, 1.0)
    return GROUND + (height * (1 + 0.28 * grain) + 7 * grain * base) * base


def ground():
    mb = CityBuilder("CityGround")
    mb.tint = (0.92, 0.90, 0.88)
    edges = [-NEAR_R - 10, -330, -220, -110, 110, 220, 330, NEAR_R + 10]
    for x0, x1 in zip(edges, edges[1:]):
        for y0, y1 in zip(edges, edges[1:]):
            if abs(x0 + x1) < 200 and abs(y0 + y1) < 200:
                continue
            quad = [(x0, y0, GROUND), (x1, y0, GROUND), (x1, y1, GROUND), (x0, y1, GROUND)]
            mb.face(quad, [(p[0], p[1]) for p in quad], COBBLE)
    edge = NEAR_R + 10
    spokes, radii = 180, [0, 760, 1050, 1300, 1550, 1800, 2000, 2200, 2400, 2600, 2850, 3100, 3400, 3700, 4100, 4500, 5000, 5800, 6800]
    rows, us, vs = [], [], []
    for r in radii:
        row = []
        for k in range(spokes + 1):
            a = 2 * math.pi * k / spokes
            c, s = math.sin(a), -math.cos(a)
            reach = edge / max(abs(c), abs(s)) if r == 0 else r
            x, y = c * reach, s * reach
            row.append((x, y, GROUND - 0.03 if r == 0 else ground_height(x, y) - (12 if r > 6000 else 0)))
        rows.append(row)
        us.append([p[0] / 12 for p in row])
        vs.append([p[1] / 12 for p in row])
    mb.shade = hill_colour
    mb.tint = (1, 1, 1)
    mb.grid(rows, us, vs, STUCCO, flip=True)
    mb.shade = None
    mb.to_object("Skyline", weld=0)


def hill_colour(p):
    height = p.z - GROUND
    grain = 0.5 + 0.5 * noise.fractal(Vector((p.x / 260, p.y / 260, 5)), 0.9, 2.1, 4)
    patch = 0.5 + 0.5 * noise.noise(Vector((p.x / 95, p.y / 95, 8)))
    r = math.hypot(p.x, p.y)
    dense = min(max((r - 1200) / 900, 0), 1)
    asphalt, suburb = srgb(116, 110, 104), srgb(158, 132, 112)
    urban = tuple(a + (s - a) * dense for a, s in zip(asphalt, suburb))
    wood, field = srgb(84, 94, 66), srgb(150, 146, 108)
    t = min(max(height / 34 - 0.10 + 0.9 * (grain - 0.5), 0), 1)
    green = [w + (f - w) * max(0.0, patch - 0.45) * 1.4 for w, f in zip(wood, field)]
    return tuple((u * (1 - t) + g * t) * (0.72 + 0.45 * grain) for u, g in zip(urban, green))


def river(ctx):
    mb = CityBuilder("Tiber")
    left, right = [], []
    points = [Vector(p) for p in RIVER]
    for i, p in enumerate(points):
        t = (points[min(i + 1, len(points) - 1)] - points[max(i - 1, 0)]).normalized()
        n = Vector((-t.y, t.x)) * 40
        left.append((*(p + n), 0.6))
        right.append((*(p - n), 0.6))
    mb.grid([right, left], [80 * i for i in range(len(points))], [0, 80], "water", flip=False)
    if mb.triangles():
        first = mb.faces[0]
        a, b, c = (Vector(mb.verts[i]) for i in first[:3])
        if (b - a).cross(c - a).z < 0:
            mb = flipped_river(left, right, len(points))
    mb.to_object("Skyline", weld=0)
    ctx.waters.append("Tiber")


def flipped_river(left, right, count):
    mb = CityBuilder("Tiber")
    mb.grid([left, right], [80 * i for i in range(count)], [0, 80], "water")
    return mb


def dome(mb, r, z0, drum, tint, lead, ribs=8, segments=32, stilt=1.0):
    """Drum with windows, ribbed cupola and lantern in the current frame."""
    mb.tint = tint
    mb.lathe([(r * 1.05, z0), (r * 1.05, z0 + drum * 0.12), (r, z0 + drum * 0.15), (r, z0 + drum * 0.86), (r * 1.10, z0 + drum * 0.92), (r * 1.10, z0 + drum)], STONE, segments=segments)
    glass = scaled((1, 1, 1), 0.10)
    mb.tint = glass
    for k in range(ribs):
        mb.frame = mb.frame @ turn(360 / ribs)
        w = r * 0.13
        y = -r * 1.012
        mb.face([(-w, y, z0 + drum * 0.28), (w, y, z0 + drum * 0.28), (w, y, z0 + drum * 0.76), (-w, y, z0 + drum * 0.76)], [(0, 0), (1, 0), (1, 2), (0, 2)], STONE)
    mb.tint = tint
    top = z0 + drum
    for k in range(ribs):
        mb.frame = mb.frame @ turn(360 / ribs)
        a = 180 / ribs
        x, y = r * 1.05 * math.sin(math.radians(a)), -r * 1.05 * math.cos(math.radians(a))
        mb.box(x - r * 0.07, x + r * 0.07, y - r * 0.06, y + r * 0.10, z0 + drum * 0.12, z0 + drum * 0.92, STONE, skip="zZ")
    height = r * 1.12 * stilt
    curve = [(r * 1.02 * math.cos(t), top + height * math.sin(t)) for t in (math.radians(a) for a in range(0, 81, 10))]
    mb.tint = lead
    mb.lathe(curve, STONE, segments=segments)
    for k in range(ribs):
        mb.frame = mb.frame @ turn(360 / ribs)
        spine = [(0, -x * 1.012, z) for x, z in curve[::2]]
        tube(mb, spine, r * 0.030, STONE, 4, cap=False)
    neck_r, neck_z = curve[-1]
    mb.tint = tint
    lr = max(neck_r, r * 0.17)
    mb.lathe([(lr * 1.3, neck_z - 0.05 * r), (lr * 1.3, neck_z + 0.04 * r), (lr * 0.85, neck_z + 0.06 * r), (lr * 0.85, neck_z + 0.40 * r), (lr * 1.15, neck_z + 0.43 * r), (lr * 1.1, neck_z + 0.47 * r), (lr * 0.5, neck_z + 0.62 * r), (lr * 0.12, neck_z + 0.82 * r), (0.0, neck_z + 0.86 * r)], STONE, segments=12)
    return neck_z + 0.86 * r


LEAD = (0.86, 0.90, 0.96)
CHURCH = srgb(222, 208, 184)


def temple_front(mb, w, h, y, tint):
    """Two-storey baroque front in the plane y, facing -y."""
    mb.tint = tint
    lower = h * 0.52
    for k in range(6):
        x = -w / 2 + w * (k + 0.5) / 6
        mb.box(x - 0.45, x + 0.45, y - 0.35, y, 0, lower, STONE, skip="YzZ")
    mb.box(-w / 2 - 0.5, w / 2 + 0.5, y - 0.8, y, lower, lower + h * 0.06, STONE, skip="Y")
    for k in range(4):
        x = -w * 0.27 + w * 0.54 * k / 3
        mb.box(x - 0.4, x + 0.4, y - 0.3, y, lower + h * 0.06, h * 0.86, STONE, skip="YzZ")
    mb.sweep([(0.0, 0), (0.7, 0.25), (0.7, 0.6), (0, 0.9)], [(-w * 0.33, y, h * 0.86), (0, y, h * 1.0), (w * 0.33, y, h * 0.86)], STONE, outward=(0, -1, 0), cap=True)
    mb.sweep([(0.0, 0), (0.7, 0.2), (0.7, 0.5), (0, 0.7)], [(-w * 0.33, y, h * 0.84), (w * 0.33, y, h * 0.84)], STONE, cap=True)


def church(mb, w, length, h, tint, front=True):
    mb.tint = body = CHURCH if tint is P.TRAVERTINE_CLEAN else tint
    mb.box(-w / 2, w / 2, 0, length, 0, h * 0.52, STUCCO, skip="zZ")
    side = w * 0.54 / 2
    mb.box(-side, side, 0, length, h * 0.52, h * 0.84, STUCCO, skip="zZ")
    mb.tint = (0.95, 0.95, 0.95)
    rise = side * 0.36
    slant = math.hypot(side, rise)
    zc = h * 0.84
    for x0, z0, x1, z1 in ((-side - 0.3, zc, 0, zc + rise), (0, zc + rise, side + 0.3, zc)):
        mb.face([(x0, 0, z0), (x1, 0, z1), (x1, length, z1), (x0, length, z0)], [(0, 0), (0, slant), (length, slant), (length, 0)], TILE)
    for x0, z0, x1, z1 in ((-w / 2 - 0.3, h * 0.50, -side, h * 0.60), (side, h * 0.60, w / 2 + 0.3, h * 0.50)):
        mb.face([(x0, 0, z0), (x1, 0, z1), (x1, length, z1), (x0, length, z0)], [(0, 0), (0, 4), (length, 4), (length, 0)], TILE)
    mb.tint = body
    for y, flip in ((0.0, False), (length, True)):
        mb.polygon([(-side, y, zc), (side, y, zc), (0, y, zc + rise)], STUCCO, flip=flip)
        for s in (-1, 1):
            tri = [(s * w / 2, y, h * 0.5), (s * side, y, h * 0.5), (s * side, y, h * 0.6)]
            mb.polygon(tri, STUCCO, flip=(s > 0) != flip)
    if front:
        mb.polygon([(-w / 2, -0.3, 0), (w / 2, -0.3, 0), (w / 2, -0.3, h * 0.54), (w * 0.33, -0.3, h * 0.60), (w * 0.33, -0.3, h * 0.86), (0, -0.3, h), (-w * 0.33, -0.3, h * 0.86), (-w * 0.33, -0.3, h * 0.60), (-w / 2, -0.3, h * 0.54)], STONE)
        temple_front(mb, w, h, -0.3, tint)


def hip_roof(mb, x0, x1, y0, y1, z, tone=(0.95, 0.84, 0.70)):
    mb.tint = tone
    out, half = 0.5, min(x1 - x0, y1 - y0) / 2
    rise = half * PITCH
    ring = [(x0 - out, y0 - out, z), (x1 + out, y0 - out, z), (x1 + out, y1 + out, z), (x0 - out, y1 + out, z)]
    if x1 - x0 >= y1 - y0:
        a, b = (x0 + half, (y0 + y1) / 2, z + rise), (x1 - half, (y0 + y1) / 2, z + rise)
        faces = ([ring[0], ring[1], b, a], [ring[1], ring[2], b], [ring[2], ring[3], a, b], [ring[3], ring[0], a])
    else:
        a, b = ((x0 + x1) / 2, y0 + half, z + rise), ((x0 + x1) / 2, y1 - half, z + rise)
        faces = ([ring[0], ring[1], a], [ring[1], ring[2], b, a], [ring[2], ring[3], b], [ring[3], ring[0], a, b])
    for face in faces:
        mb.polygon(face, TILE)


def palace(mb, x0, x1, y0, y1, height, colour, core):
    """Four wings around a court that the core rectangle leaves free."""
    cx0, cx1, cy0, cy1 = core
    wings = [(x0, x1, y0, cy0 - 12), (x0, x0 + 9, cy0 - 12, cy1 + 6), (x1 - 9, x1, cy0 - 12, cy1 + 6), (x0, x1, cy1 + 6, y1)]
    for a, b, c, d in wings:
        mb.tint = colour
        for (px, py), (qx, qy) in zip(((a, c), (b, c), (b, d), (a, d)), ((b, c), (b, d), (a, d), (a, c))):
            length = round(math.dist((px, py), (qx, qy)) / BAY) * BAY
            mb.face([(px, py, 0), (qx, qy, 0), (qx, qy, height), (px, py, height)], [(0, 0), (length, 0), (length, 5 * BAY), (0, 5 * BAY)], FAR)
        hip_roof(mb, a, b, c, d, height)


def at(mb, x, y, heading):
    """heading: compass side the front faces, as Blender rotation of a -Y front."""
    mb.frame = shift(x, y, ground_height(x, y)) @ turn(heading)


def sant_ivo(mb):
    at(mb, 186, 26, 90)
    tint = P.TRAVERTINE_CLEAN
    palace(mb, -17, 17, -44, 40, 17.5, P.STUCCO["sand"], (-10.2, 10.2, -10.2, 10.2))
    mb.tint = P.STUCCO["sand"]
    mb.box(-10.2, 10.2, -10.2, 10.2, 0, 20.5, STUCCO, skip="z")
    mb.tint = tint
    rows = []
    for z, r, lobes in ((20, 9.2, 0.10), (31, 9.2, 0.10), (31.4, 9.9, 0.10), (32.2, 9.9, 0.10)):
        rows.append([(r * (1 + lobes * math.cos(6 * a)) * math.sin(a), -r * (1 + lobes * math.cos(6 * a)) * math.cos(a), z) for a in (2 * math.pi * k / 48 for k in range(49))])
    mb.grid(rows, [1.2 * k for k in range(49)], [0, 11, 11.8, 12.6], STONE)
    mb.tint = LEAD
    mb.lathe([(9.8 - 1.0 * k + o, 32.2 + 0.75 * (k + s)) for k in range(6) for o, s in ((0, 0), (0, 1))] + [(3.0, 37.0)], STONE, segments=36)
    mb.tint = tint
    mb.lathe([(3.0, 36.7), (3.0, 37.6), (2.1, 37.8), (2.1, 42.6), (2.9, 43.0), (2.9, 43.6)], STONE, segments=18)
    spiral = [((2.75 - 2.1 * t) * math.cos(a), (2.75 - 2.1 * t) * math.sin(a), 43.6 + 7.6 * t) for t, a in ((k / 60, 2 * math.pi * 3.25 * k / 60) for k in range(61))]
    tube(mb, spiral, [0.62 - 0.36 * k / 60 for k in range(61)], STONE, 6)
    mb.lathe([(2.4, 43.6), (0.6, 51.0), (0.22, 53.0), (0.5, 54.2), (0.12, 55.4), (0.0, 58.0)], STONE, segments=12)


def bell_tower(mb, x, y, half, height, tint, cap):
    mb.tint = CHURCH
    mb.box(x - half, x + half, y - half, y + half, 0, height * 0.66, STUCCO, skip="zZ")
    mb.tint = tint
    mb.box(x - half * 1.15, x + half * 1.15, y - half * 1.15, y + half * 1.15, height * 0.66, height * 0.69, STONE)
    for sx in (-1, 1):
        for sy in (-1, 1):
            mb.box(x + sx * half * 0.72 - half * 0.2, x + sx * half * 0.72 + half * 0.2, y + sy * half * 0.72 - half * 0.2, y + sy * half * 0.72 + half * 0.2, height * 0.69, height * 0.86, STONE, skip="zZ")
    mb.box(x - half * 1.1, x + half * 1.1, y - half * 1.1, y + half * 1.1, height * 0.86, height * 0.88, STONE)
    mb.tint = cap
    mb.lathe([(half * 0.95, height * 0.88), (half * 0.9, height * 0.92), (half * 0.5, height * 0.96), (half * 0.14, height * 1.0), (0, height * 1.06)], STONE, segments=12, centre=(x, y))


def sant_agnese(mb):
    at(mb, 330, -24, -90)
    tint = P.TRAVERTINE_CLEAN
    mb.tint = CHURCH
    mb.box(-19, 19, -4, 24, 0, 19, STUCCO, skip="zZ")
    hip_roof(mb, -19, 19, -4, 24, 19)
    mb.tint = tint
    temple_front(mb, 34, 21, -4, tint)
    for x in (-15.5, 15.5):
        bell_tower(mb, x, 0, 3.2, 44, tint, LEAD)
    mb.frame = mb.frame @ shift(0, 11, 0)
    dome(mb, 8.6, 20, 11.5, tint, LEAD)


def dome_church(mb, x, y, heading, w, length, h, r, drum, tint):
    at(mb, x, y, heading)
    mb.frame = mb.frame @ shift(0, -length * 0.62, 0)
    church(mb, w, length, h, tint)
    mb.tint = CHURCH if tint is P.TRAVERTINE_CLEAN else tint
    mb.box(-w * 0.62, w * 0.62, length * 0.52, length * 0.76, 0, h * 0.82, STUCCO, skip="z")
    mb.frame = mb.frame @ shift(0, length * 0.64, 0)
    dome(mb, r, h * 0.80, drum, tint, LEAD)


def saint_peter(mb):
    at(mb, 1700, -470, -90)
    tint = scaled(P.TRAVERTINE_CLEAN, 0.95)
    mb.tint = tint
    mb.box(-57, 57, -60, -44, 0, 48, STONE, skip="z")
    mb.box(-34, 34, -44, 70, 0, 46, STONE, skip="z")
    mb.box(-68, 68, -4, 40, 0, 46, STONE, skip="z")
    for k in range(9):
        x = -52 + 13 * k
        mb.box(x - 1.6, x + 1.6, -62, -60, 0, 38, STONE, skip="Yz")
    mb.box(-59, 59, -63, -44, 38, 41, STONE)
    for x in (-24, 24):
        home = mb.frame
        mb.frame = home @ shift(x, -10, 0)
        dome(mb, 6.5, 44, 7, tint, LEAD, segments=16)
        mb.frame = home
    mb.frame = mb.frame @ shift(0, 18, 0)
    dome(mb, 25, 48, 24, tint, scaled(LEAD, 0.92), ribs=16, segments=48, stilt=1.18)


def quadriga(mb, x, y, z):
    """Bronze chariot with four rearing horses and a winged Victory, front = -Y."""
    mb.tint = scaled(P.BRONZE, 0.8)
    iron = "iron_black"
    for k in range(4):
        hx = x - 3.3 + 2.2 * k
        tube(mb, [(hx, y + 1.0, z + 2.4), (hx, y - 1.8, z + 3.0), (hx, y - 3.0, z + 4.3), (hx, y - 3.9, z + 5.4), (hx, y - 5.0, z + 5.0)], [0.75, 0.85, 0.62, 0.42, 0.25], iron, 7)
        for lx, ly, foot in ((-0.4, 0.8, 0.0), (0.4, 0.8, 0.0), (-0.4, -2.4, 1.6), (0.4, -3.0, 2.0)):
            tube(mb, [(hx + lx, y + ly, z + 2.4), (hx + lx, y + ly - 0.5 * (foot > 0), z + foot)], 0.2, iron, 4, cap=False)
    mb.box(x - 1.9, x + 1.9, y + 1.6, y + 4.2, z + 1.0, z + 3.4, iron)
    tube(mb, [(x, y + 2.8, z + 3.0), (x, y + 2.8, z + 5.2), (x, y + 2.7, z + 6.6), (x, y + 2.6, z + 7.6)], [0.9, 0.6, 0.7, 0.3], iron, 8)
    blob_on(mb, (x, y + 2.6, z + 8.1), 0.45, (1, 1, 1.1), iron, 8, 5)
    for s in (-1, 1):
        wing = [(x + s * 0.3, y + 3.0, z + 5.6), (x + s * 2.6, y + 3.4, z + 7.6), (x + s * 3.3, y + 3.5, z + 10.2), (x + s * 1.5, y + 3.3, z + 8.6), (x + s * 0.3, y + 3.0, z + 7.0)]
        for flip in (False, True):
            mb.polygon([(px, py + (0.1 if flip else 0.0), pz) for px, py, pz in wing], iron, flip=flip == (s > 0))


def vittoriano(mb):
    at(mb, -470, 560, 38)
    white, STONE = (0.98, 0.98, 0.96), STUCCO
    mb.tint = white
    mb.box(-60, 60, -8, 40, 0, 18, STONE, skip="z")
    mb.box(-40, 40, -24, -8, 0, 10, STONE, skip="z")
    mb.box(-60, 60, 10, 32, 18, 24, STONE, skip="z")
    for k in range(16):
        x = -46 + 92 * k / 15
        mb.lathe([(1.2, 24), (1.05, 38), (1.5, 39.5)], STONE, segments=8, centre=(x, 14))
    mb.tint = (0.42, 0.42, 0.44)
    mb.box(-50, 50, 20, 32, 24, 39.5, STONE, skip="zZ")
    mb.tint = white
    mb.box(-62, 62, 11, 33, 39.5, 47, STONE)
    for x in (-54, 54):
        mb.box(x - 8, x + 8, 8, 34, 24, 39.5, STONE, skip="zZ")
        mb.box(x - 5, x + 5, 14, 26, 47, 50, STONE)
        quadriga(mb, x, 18, 50)
        mb.tint = white


def sopra_minerva(mb):
    """Plain gabled front with three round windows, facing west onto its little square."""
    at(mb, -87, 41, 90)
    pale = P.STUCCO["white"]
    mb.tint = pale
    mb.box(-12.5, 12.5, -0.4, 52, 0, 15.5, STUCCO, skip="yzZ")
    mb.box(-6.5, 6.5, -0.4, 52, 15.5, 21.5, STUCCO, skip="yzZ")
    front = [(-12.5, 0), (12.5, 0), (12.5, 16.2), (6.6, 17.2), (6.6, 21.8), (0, 24.6), (-6.6, 21.8), (-6.6, 17.2), (-12.5, 16.2)]
    circles = [[(cx + r * math.cos(a), z + r * math.sin(a)) for a in (2 * math.pi * k / 20 for k in range(20))] for cx, z, r in ((0, 16.2, 1.9), (-8.6, 12.0, 1.35), (8.6, 12.0, 1.35))]
    doors = [[(cx - w, 0.3), (cx + w, 0.3), (cx + w, h), (cx - w, h)] for cx, w, h in ((0, 1.5, 5.4), (-8.6, 1.05, 3.9), (8.6, 1.05, 3.9))]
    mb.polygon([(x, -0.4, z) for x, z in front], STUCCO, holes=[[(x, -0.4, z) for x, z in ring] for ring in circles + doors])
    mb.tint = scaled(pale, 0.8)
    for ring in circles + doors:
        for (xa, za), (xb, zb) in zip(ring, ring[1:] + ring[:1]):
            mb.face([(xa, -0.4, za), (xb, -0.4, zb), (xb, -0.1, zb), (xa, -0.1, za)], [(0, 0), (0.4, 0), (0.4, 0.3), (0, 0.3)], STUCCO)
    mb.tint = scaled((1, 1, 1), 0.07)
    for ring in circles:
        mb.polygon([(x, -0.14, z) for x, z in ring], STUCCO)
    mb.tint = P.PAINT["walnut"]
    for ring in doors:
        mb.polygon([(x, -0.18, z) for x, z in ring], WOOD)
    mb.tint = P.TRAVERTINE
    for ring in circles:
        loop = [(x, -0.40, z) for x, z in ring + ring[:1]]
        tube(mb, loop, 0.17, STONE, 5, cap=False)
    for (x0, z0), (x1, _), (_, z1), _ in doors:
        mb.sweep([(0, 0), (0.14, 0), (0.14, 0.34), (0, 0.34)], [(x0, -0.4, 0), (x0, -0.4, z1), (x1, -0.4, z1), (x1, -0.4, 0)], STONE, outward=(0, -1, 0))
        mb.sweep([(0, 0), (0.35, 0.12), (0.35, 0.30), (0, 0.42)], [(x0 - 0.55, -0.4, z1 + 0.5), (x1 + 0.55, -0.4, z1 + 0.5)], STONE, cap=True)
    for x in (-12.2, -6.3, 6.3, 12.2):
        mb.box(x - 0.42, x + 0.42, -0.62, -0.4, 0, 21.4 if abs(x) < 7 else 15.9, STONE, skip="YzZ")
    mb.sweep([(0, 0), (0.5, 0.2), (0.5, 0.5), (0, 0.7)], [(-6.9, -0.4, 21.6), (0, -0.4, 24.6), (6.9, -0.4, 21.6)], STONE, outward=(0, -1, 0), cap=True)
    for s in (-1, 1):
        a, b = sorted((s * 12.9, s * 6.6))
        mb.sweep([(0, 0), (0.4, 0.15), (0.4, 0.4), (0, 0.55)], [(a, -0.4, 16.2 if s < 0 else 17.2), (b, -0.4, 17.2 if s < 0 else 16.2)], STONE, outward=(0, -1, 0), cap=True)
    mb.tint = (0.92, 0.92, 0.92)
    for x0, z0, x1, z1 in ((-7.0, 21.4, 0, 24.3), (0, 24.3, 7.0, 21.4), (-13.0, 15.4, -6.5, 17.2), (6.5, 17.2, 13.0, 15.4)):
        mb.face([(x0, -0.3, z0), (x1, -0.3, z1), (x1, 52, z1), (x0, 52, z0)], [(0, 0), (0, 7.4), (52, 7.4), (52, 0)], TILE)


def ear_flap(mb, s):
    outline = [(0.34, 0.30), (0.50, 0.46), (0.72, 0.44), (0.90, 0.28), (0.96, 0.02), (0.90, -0.26), (0.76, -0.46), (0.58, -0.58), (0.44, -0.46), (0.36, -0.20)]
    hub = (0.44, 0.0)
    rows = []
    for t in (0.02, 0.35, 0.70, 1.0):
        ring = [(hub[0] + (x - hub[0]) * t, hub[1] + (z - hub[1]) * t) for x, z in outline + outline[:1]]
        rows.append([(s * x, -0.10 + 0.34 * (x - 0.3) + 0.045 * math.cos(9 * z) * t, z) for x, z in ring])
    line = [0.2 * k for k in range(len(outline) + 1)]
    for back in (False, True):
        shell = [[(x, y + (0.05 if back else 0.0), z) for x, y, z in row] for row in rows]
        mb.grid(shell, line, [0, 0.2, 0.4, 0.6], STONE, flip=(s > 0) == back)


def elephant(mb):
    """Bernini's Pulcino della Minerva: the elephant carries a small Egyptian obelisk."""
    mb.frame = shift(-69, 39.5, GROUND) @ turn(90)
    mb.shade, mb.tint = None, P.TRAVERTINE_CLEAN
    half = 1.15
    path = [(half, -half * 1.35, 0), (half, half * 1.35, 0), (-half, half * 1.35, 0), (-half, -half * 1.35, 0)]
    mb.sweep([(0.75, 0.0), (0.75, 0.22), (0.42, 0.24), (0.42, 0.46), (0.16, 0.50), (0.12, 0.72), (0, 0.80), (0, 2.45), (0.05, 2.50), (0.20, 2.66), (0.20, 2.84), (0.0, 2.9)], path, STONE, closed=True)
    mb.box(-half, half, -half * 1.35, half * 1.35, 2.8, 2.9, STONE, skip="xXyYz")
    grey = scaled(P.TRAVERTINE_CLEAN, 1.05)
    mb.tint = grey
    z = 2.9
    body = [(0, 1.18, z + 1.45), (0, 0.95, z + 1.5), (0, 0.4, z + 1.52), (0, -0.25, z + 1.55), (0, -0.75, z + 1.62)]
    tube(mb, body, [0.34, 0.66, 0.78, 0.74, 0.52], STONE, 16)
    head = home = mb.frame
    mb.frame = home @ shift(0, -1.02, z + 1.72) @ turn(-22, "Z")
    blob_on(mb, (0, 0, 0), 0.50, (0.86, 0.95, 1.05), STONE, 14, 10)
    trunk = [(0, -0.32, -0.08), (0.02, -0.62, -0.42), (0.10, -0.66, -0.86), (0.34, -0.52, -1.06), (0.62, -0.42, -0.92), (0.74, -0.46, -0.70)]
    from fountain import catmull
    curve = catmull(trunk, 4)
    tube(mb, curve, [0.23 - 0.15 * k / (len(curve) - 1) for k in range(len(curve))], STONE, 10)
    for s in (-1, 1):
        ear_flap(mb, s)
        tube(mb, [(s * 0.20, -0.36, -0.28), (s * 0.24, -0.66, -0.42), (s * 0.23, -0.92, -0.34)], [0.055, 0.045, 0.015], STONE, 6)
    mb.frame = home
    for x, y in ((-0.40, -0.62), (0.40, -0.62), (-0.40, 0.74), (0.40, 0.74)):
        tube(mb, [(x, y, z), (x, y, z + 0.14), (x, y, z + 0.7), (x * 0.9, y, z + 1.35)], [0.26, 0.21, 0.20, 0.27], STONE, 10)
    mb.tint = scaled(P.TRAVERTINE, 0.95)
    mb.box(-0.80, 0.80, -0.42, 0.95, z + 1.75, z + 2.34, STONE, skip="z")
    mb.box(-0.86, 0.86, -0.26, 0.80, z + 1.30, z + 2.36, STONE, skip="zZ")
    mb.box(-0.52, 0.52, -0.25, 0.79, z + 2.34, z + 2.62, STONE, skip="z")
    mb.tint = (1.30, 1.10, 1.00)
    base, tip = z + 2.62, z + 2.62 + 5.47
    cy = 0.27
    a, b = 0.34, 0.24
    for k in range(4):
        mb.frame = home @ shift(0, cy, 0) @ turn(90 * k)
        mb.face([(-a, -a, base), (a, -a, base), (b, -b, tip - 0.5), (-b, -b, tip - 0.5)], [(0, 0), (2 * a, 0), (2 * a, 5), (0, 5)], PINK)
        mb.face([(-b, -b, tip - 0.5), (b, -b, tip - 0.5), (0, 0, tip)], [(0, 0), (2 * b, 0), (b, 0.5)], PINK)
    mb.frame = home @ shift(0, cy, 0)
    mb.tint = P.BRONZE
    blob_on(mb, (0, 0, tip + 0.12), 0.17, (1, 1, 1), "iron_black")
    tube(mb, [(0, 0, tip + 0.2), (0, 0, tip + 1.0)], 0.025, "iron_black", 5)
    tube(mb, [(-0.2, 0, tip + 0.72), (0.2, 0, tip + 0.72)], 0.025, "iron_black", 5)


def column_of_marcus(mb):
    at(mb, -165, -262, 0)
    mb.tint = P.TRAVERTINE_CLEAN
    mb.box(-2.6, 2.6, -2.6, 2.6, 0, 10, STONE, skip="z")
    mb.lathe([(2.3, 10), (2.3, 10.6), (1.9, 11), (1.75, 37), (2.4, 38.2), (2.4, 39)], STONE, segments=20)
    mb.box(-0.9, 0.9, -0.9, 0.9, 39, 41, STONE)
    mb.tint = scaled(P.BRONZE, 0.8)
    mb.lathe([(0.5, 41), (0.62, 42.2), (0.5, 43.4), (0.2, 43.7), (0.25, 44.1), (0, 44.5)], "iron_black", segments=8)


def montecitorio(mb):
    at(mb, -20, -262, 180)
    mb.tint = P.STUCCO["cream"]
    mb.box(-34, 34, -18, 18, 0, 25, FAR, skip="z")
    mb.tint = P.TRAVERTINE
    mb.box(-35, 35, -19, 19, 25, 26.2, STONE)
    hip_roof(mb, -34.6, 34.6, -18.6, 18.6, 26.2)
    mb.tint = P.TRAVERTINE
    mb.box(-6, 6, -17, -7, 26.2, 34, STONE)
    mb.lathe([(1.6, 34), (1.6, 37.4), (2.0, 37.6), (0.3, 39.8), (0, 40.6)], STONE, segments=10, centre=(0, -12))


def landmarks():
    mb = CityBuilder("Landmarks")
    sant_ivo(mb)
    sant_agnese(mb)
    dome_church(mb, 236, 286, 0, 34, 74, 34, 9.4, 13, P.TRAVERTINE_CLEAN)
    dome_church(mb, -104, 330, 90, 32, 64, 31, 8.6, 9, P.TRAVERTINE_CLEAN)
    dome_church(mb, -196, -40, 0, 30, 58, 28, 6.4, 6, P.STUCCO["cream"])
    saint_peter(mb)
    vittoriano(mb)
    column_of_marcus(mb)
    montecitorio(mb)
    at(mb, -640, -520, 60)
    church(mb, 24, 40, 26, P.STUCCO["white"])
    for x in (-8, 8):
        bell_tower(mb, x, 2, 3, 46, P.TRAVERTINE_CLEAN, LEAD)
    dome_church(mb, 560, 330, 200, 26, 50, 25, 7.5, 9, P.TRAVERTINE_CLEAN)
    mb.frame = Matrix.Identity(4)
    mb.to_object("Skyline", weld=1e-4)
    near = CityBuilder("Minerva")
    sopra_minerva(near)
    elephant(near)
    near.to_object("Skyline", smooth_angle=45)


def tree_mesh(name, blobs, trunk, radius, tint, seed, segments=10, rows=7, roughness=0.22):
    mb = CityBuilder(name)
    mb.tint = srgb(150, 122, 96)
    tube(mb, trunk, radius, WOOD, 6, cap=False)
    low = min(z - r * s[2] for _, _, z, r, s in blobs)
    high = max(z + r * s[2] for _, _, z, r, s in blobs)
    mb.tint = tint
    mb.shade = lambda p: ((0.40 + 0.62 * (p.z - low) / (high - low)) * (0.80 + 0.55 * noise.noise(p * 1.9)),) * 3
    for x, y, z, r, squash in blobs:
        grid = []
        for i in range(rows + 1):
            v = -math.pi / 2 + math.pi * i / rows
            line = []
            for k in range(segments + 1):
                a = 2 * math.pi * k / segments
                d = Vector((math.cos(v) * math.cos(a), math.cos(v) * math.sin(a), math.sin(v)))
                bump = 1 + roughness * noise.noise(d * 3.1 + Vector((x * 3 + seed, y * 3, z)))
                line.append((x + d.x * r * squash[0] * bump, y + d.y * r * squash[1] * bump, z + d.z * r * squash[2] * bump))
            grid.append(line)
        mb.grid(grid, [r * 6 * k / segments for k in range(segments + 1)], [r * 3 * i / rows for i in range(rows + 1)], LEAF)
    return mb.to_mesh(38)


def umbrella_pine():
    rng = random.Random(4)
    blobs = [(0, 0, 11.4, 3.2, (1.1, 1.1, 0.42))]
    for k in range(7):
        a = 2 * math.pi * k / 7 + rng.uniform(-0.2, 0.2)
        r = rng.uniform(2.6, 3.4)
        blobs.append((r * math.cos(a), r * math.sin(a), 10.8 + rng.uniform(-0.3, 0.4), rng.uniform(1.8, 2.3), (1.1, 1.1, 0.50)))
    return tree_mesh("pine", blobs, [(0, 0, -1), (0.1, 0, 4), (-0.15, 0.1, 8), (0, 0, 10.8)], [0.38, 0.30, 0.24, 0.16], srgb(158, 178, 112), 1, 8, 5, 0.55)


def cypress():
    return tree_mesh("cypress", [(0, 0, 5.6, 1.0, (1.0, 1.0, 5.2))], [(0, 0, -1), (0, 0, 2)], 0.16, srgb(112, 138, 94), 2, 9, 11, 0.34)


def trees(ctx):
    rng = random.Random(12)
    ctx.meshes["pine"], ctx.meshes["cypress"] = umbrella_pine(), cypress()
    count = 0
    for azimuth, distance, top, spread, depth in HILLS:
        for _ in range(max(3, int(top * 0.10))):
            a = math.radians(azimuth + rng.gauss(0, spread * 0.55))
            r = distance + rng.gauss(0, depth * 0.30)
            if r < 1250 or r > 4600:
                continue
            for _ in range(rng.choice([4, 7, 11])):
                x, y = r * math.sin(a) + rng.gauss(0, 45), -r * math.cos(a) + rng.gauss(0, 45)
                size = rng.uniform(0.95, 1.55)
                kind = "pine" if rng.random() < 0.75 else "cypress"
                ctx.put(kind, shift(x, y, ground_height(x, y) - 1) @ turn(rng.uniform(0, 360)) @ stretch(size * 1.25, size * 1.25, size), "Trees")
                count += 1
    green_courts(ctx, rng)
    for x, y, n in ((-420, 470, 12), (-520, 480, 8), (400, -290, 8), (330, 180, 4), (-300, -330, 6), (820, -250, 10), (770, -700, 10), (640, 560, 10)):
        for _ in range(n):
            px, py = x + rng.uniform(-34, 34), y + rng.uniform(-34, 34)
            size = rng.uniform(1.1, 1.6)
            ctx.put("pine", shift(px, py, GROUND) @ turn(rng.uniform(0, 360)) @ stretch(size, size, size), "Trees")
            count += 1
    print("  trees", count)


def green_courts(ctx, rng):
    for x, y in ctx.gaps:
        r = math.hypot(x, y)
        if r < 105 or rng.random() < 0.45:
            continue
        kind = "pine" if rng.random() < 0.55 else "cypress"
        size = rng.uniform(1.15, 1.6)
        ctx.put(kind, shift(x, y, GROUND) @ turn(rng.uniform(0, 360)) @ stretch(size, size, size), "Trees")


def terrace_plants(ctx, spots):
    rng = random.Random(77)
    for x, y, z in spots:
        for _ in range(rng.choice([2, 3, 4])):
            size = rng.uniform(1.0, 1.7)
            kind = rng.choice(["planter_laurel", "planter_oleander"])
            ctx.put(kind, shift(x + rng.uniform(-3.4, 3.4), y + rng.uniform(-3.4, 3.4), z) @ turn(rng.uniform(0, 360)) @ stretch(size, size, size), "Trees")


LANDMARK_LABELS = [
    dict(name="Sant'Ivo alla Sapienza", x=186, y=26, z=58), dict(name="Sant'Agnese in Agone", x=330, y=-24, z=44),
    dict(name="San Pietro in Vaticano", x=1700, y=-470, z=128), dict(name="Santa Maria sopra Minerva", x=-87, y=41, z=25),
    dict(name="Pulcino della Minerva", x=-69, y=39.5, z=12), dict(name="Vittoriano", x=-470, y=560, z=60),
    dict(name="Sant'Andrea della Valle", x=236, y=286, z=66), dict(name="Il Gesu", x=-104, y=330, z=55),
    dict(name="Sant'Ignazio", x=-196, y=-40, z=40), dict(name="Colonna di Marco Aurelio", x=-165, y=-262, z=44),
    dict(name="Palazzo Montecitorio", x=-20, y=-262, z=40),
]


def build(ctx, facts):
    ground()
    near_blocks(ctx)
    far_blocks()
    river(ctx)
    landmarks()
    trees(ctx)
