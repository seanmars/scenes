"""Roman order in low segment counts: columns, entablature profile, statue bases, simple temples."""

import math

from city_kit import CityBuilder, scaled, shift, srgb, tube, turn

STONE, GRANITE, STUCCO, TILE, BRONZE = "marble_weathered", "granite_grey", "stucco", "roof_tile", "bronze_patina"
WHITE = (1.0, 1.0, 1.0)
POMPEIAN = srgb(150, 58, 44)
LIME = srgb(240, 234, 220)
WOOD_BROWN = srgb(112, 78, 54)
TERRACOTTA = (1.0, 0.88, 0.74)

ENTABLATURE = [
    (-0.36, 0.0), (0.36, 0.0), (0.36, 0.17), (0.38, 0.17), (0.38, 0.36), (0.43, 0.41), (0.43, 0.45), (0.36, 0.45), (0.36, 0.78),
    (0.41, 0.84), (0.44, 0.84), (0.44, 0.97), (0.56, 0.97), (0.78, 0.99), (0.78, 1.10), (0.84, 1.13), (0.90, 1.22), (0.90, 1.25), (-0.36, 1.25), (-0.36, 0.0),
]
ENTABLATURE_H = 1.25
DENTIL = dict(out=0.44, depth=0.09, low=0.86, high=0.965)


def acanthus(mb, radius, foot, height, half, lean, angle):
    """One leaf that hugs the bell and curls outward at the tip."""
    home = mb.frame
    mb.frame = home @ turn(angle)
    rows = []
    for i in range(6):
        t = i / 5
        curl = lean * max(0.0, t - 0.45) ** 1.6 * 3.2
        drop = 0.16 * height * max(0.0, t - 0.78) / 0.22
        width = half * (0.62 + 0.55 * math.sin(math.pi * min(t * 0.95 + 0.12, 1.0))) * (1.0 if t < 0.95 else 0.45)
        out, z = radius + 0.02 + 0.05 * t + curl, foot + height * t - drop
        rows.append([(-width, -out + 0.035, z), (0, -out - 0.015, z + 0.01), (width, -out + 0.035, z)])
    mb.grid(rows, [0, half, 2 * half], [height * i / 5 for i in range(6)], STONE)
    back = [[(x, y + 0.012, z) for x, y, z in row] for row in rows[2:]]
    mb.grid(back, [0, half, 2 * half], [height * i / 5 for i in range(4)], STONE, flip=True)
    mb.frame = home


def corinthian_capital(mb, z0, height, radius):
    mb.tint = WHITE
    bell = [(radius * 1.02, z0), (radius * 0.98, z0 + 0.05), (radius * 1.02, z0 + height * 0.55), (radius * 1.22, z0 + height * 0.86)]
    mb.shade = lambda p: (0.55 + 0.45 * min(1.0, (p.z - z0) / height),) * 3
    mb.lathe(bell, STONE, segments=16)
    mb.shade = lambda p: (0.74 + 0.26 * min(1.0, max(0.0, math.hypot(p.x, p.y) - radius) / 0.16),) * 3
    for k in range(8):
        acanthus(mb, radius, z0 + 0.01, height * 0.40, radius * 0.40, 0.18, 45 * k)
    for k in range(8):
        acanthus(mb, radius, z0 + height * 0.14, height * 0.56, radius * 0.38, 0.20, 45 * k + 22.5)
    top = z0 + height * 0.88
    for k in range(4):
        a = math.radians(45 + 90 * k)
        c, s = math.cos(a), math.sin(a)
        path = [(radius * 1.02, height * 0.42), (radius * 1.22, height * 0.66), (radius * 1.52, height * 0.83), (radius * 1.70, height * 0.80), (radius * 1.68, height * 0.69), (radius * 1.55, height * 0.70)]
        tube(mb, [(r * c, r * s, z0 + h) for r, h in path], [0.035, 0.04, 0.045, 0.045, 0.04, 0.03], STONE, 5)
    mb.shade = None
    reach, waist = radius * 1.86, radius * 1.32
    outline = []
    for k in range(4):
        a = math.radians(45 + 90 * k)
        for da in (-0.09, 0.09):
            outline.append((reach * math.cos(a + da), reach * math.sin(a + da)))
        m = math.radians(90 + 90 * k)
        outline.append((waist * math.cos(m), waist * math.sin(m)))
    low, high = [(x, y, top) for x, y in outline], [(x, y, z0 + height) for x, y in outline]
    for i in range(len(outline)):
        j = (i + 1) % len(outline)
        mb.face([low[i], low[j], high[j], high[i]], [(0, 0), (0.3, 0), (0.3, 0.1), (0, 0.1)], STONE)
    mb.polygon(list(reversed(low)), STONE)
    mb.polygon(high, STONE)


def column(name, height, diameter, segments=20):
    """Attic base, plain granite shaft with entasis, Corinthian capital. Origin on the floor."""
    mb = CityBuilder(name)
    r, cap = diameter / 2, diameter * 1.16
    mb.tint = WHITE
    mb.box(-r * 1.38, r * 1.38, -r * 1.38, r * 1.38, 0, 0.16 * diameter, STONE, skip="z")
    z = 0.16 * diameter
    base = [(1.38, 0.00), (1.40, 0.07), (1.36, 0.14), (1.24, 0.16), (1.16, 0.21), (1.19, 0.27), (1.26, 0.29), (1.27, 0.33), (1.20, 0.37), (1.06, 0.38)]
    mb.lathe([(r * a, z + diameter * b) for a, b in base], STONE, segments=segments)
    foot, neck = z + 0.38 * diameter, height - cap
    mb.tint = (1.0, 1.0, 1.0)
    shaft = [(r * 1.04, foot), (r, foot + 0.10), (r * 0.995, foot + (neck - foot) * 0.35), (r * 0.945, foot + (neck - foot) * 0.70), (r * 0.86, neck - 0.10), (r * 0.90, neck - 0.07), (r * 0.90, neck)]
    mb.lathe(shaft, GRANITE, segments=segments)
    corinthian_capital(mb, neck, cap, r * 0.86)
    return mb.to_mesh(48)


def column_low(name, height, diameter):
    """Silhouette column for distant colonnades."""
    mb = CityBuilder(name)
    r, cap = diameter / 2, diameter * 1.1
    mb.tint = WHITE
    mb.box(-r * 1.3, r * 1.3, -r * 1.3, r * 1.3, 0, 0.35 * diameter, STONE, skip="z")
    mb.lathe([(r, 0.35 * diameter), (r * 0.86, height - cap)], STONE, segments=8)
    mb.lathe([(r * 0.86, height - cap), (r * 1.05, height - cap * 0.6), (r * 1.35, height - cap * 0.2)], STONE, segments=8)
    mb.box(-r * 1.4, r * 1.4, -r * 1.4, r * 1.4, height - cap * 0.2, height, STONE, skip="Z")
    return mb.to_mesh(40)


def statue_base(mb, x, y, z, half, height, turned=0.0):
    """Moulded pedestal. Returns the height of its top."""
    home = mb.frame
    mb.frame = home @ shift(x, y, z) @ turn(turned)
    path = [(half, -half, 0), (half, half, 0), (-half, half, 0), (-half, -half, 0)]
    profile = [(0.14, 0), (0.14, 0.12), (0.08, 0.17), (0.02, 0.21), (0, 0.24), (0, height - 0.20), (0.04, height - 0.17), (0.10, height - 0.10), (0.10, height - 0.02), (0.0, height)]
    mb.sweep(profile, path, STONE, closed=True)
    mb.polygon([(-half, -half, height), (half, -half, height), (half, half, height), (-half, half, height)], STONE)
    mb.frame = home
    return z + height


def temple(mb, put, x, y, heading, columns, spacing, depth_columns, podium, order_h, tint=WHITE):
    """Prostyle or peripteral temple on a podium, front = -Y before the turn. put(matrix) places one column."""
    home = mb.frame
    mb.frame = home @ shift(x, y) @ turn(heading)
    half = spacing * (columns - 1) / 2
    length = spacing * (depth_columns - 1)
    z = podium
    mb.shade, mb.tint = None, tint
    mb.box(-half - 1.4, half + 1.4, -1.4, length + 1.4, 0, podium, STONE, skip="z")
    steps = max(3, round(podium / 0.4))
    for k in range(steps):
        mb.box(-half - 0.6, half + 0.6, -1.4 - 0.45 * (steps - k), -1.4, 0, podium * (k + 1) / (steps + 1), STONE, skip="zY")
    for i in range(columns):
        for j in range(depth_columns):
            if i in (0, columns - 1) or j in (0, depth_columns - 1):
                put(mb.frame @ shift(-half + spacing * i, spacing * j, z))
    mb.tint = scaled(LIME, 0.96)
    mb.box(-half + spacing * 0.9, half - spacing * 0.9, spacing * 1.7, length - spacing * 0.9, z, z + order_h, STUCCO, skip="zZ")
    mb.tint = tint
    top, tall = z + order_h, order_h * 0.20
    path = [(-half, 0, top), (half, 0, top), (half, length, top), (-half, length, top)]
    k = tall / ENTABLATURE_H
    mb.sweep([(o * k, u * k) for o, u in ENTABLATURE[1:-1]], path, STONE, closed=True)
    gable(mb, half + 0.95 * k, -0.95 * k, length + 0.95 * k, top + tall, 0.30)
    mb.frame = home


def gable(mb, half, y0, y1, z, pitch, tint=WHITE, roof=TERRACOTTA):
    rise = half * pitch
    mb.tint = roof
    slant, length = math.hypot(half, rise), y1 - y0
    for s in (-1, 1):
        quad = [(0, y0, z + rise), (s * half, y0, z), (s * half, y1, z), (0, y1, z + rise)]
        mb.face(quad, [(0, slant), (0, 0), (length, 0), (length, slant)], TILE, flip=s < 0)
    mb.tint = scaled(tint, 0.88)
    for y, back in ((y0 + 0.5, False), (y1 - 0.5, True)):
        mb.polygon([(-half + 0.2, y, z), (half - 0.2, y, z), (0, y, z + rise - 0.06)], STONE, flip=back)
    mb.tint = tint
    for y, sign in ((y0, 1), (y1, -1)):
        path = [(-half * sign, y + 0.3 * sign, z), (0, y + 0.3 * sign, z + rise), (half * sign, y + 0.3 * sign, z)]
        mb.sweep([(-0.25, -0.05), (0.12, -0.05), (0.30, 0.10), (0.30, 0.28), (-0.25, 0.32)], path, STONE, outward=(0, -sign, 0), cap=True)
