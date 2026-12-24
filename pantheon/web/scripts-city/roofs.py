"""Tiled roofs with real cover tiles, ridges, gutters, chimneys, altane and terraces."""

import math
import random

import palette as P
from city_kit import scaled, shift, srgb, stretch, tube
from city_plan import PITCH
from mathutils import Matrix, Vector, noise

TILE, STUCCO, STONE, IRON = "roof_tile", "stucco", "marble_weathered", "iron_black"
COVER_PITCH = 2.4 / 7
COVER_PHASE = 0.195
OVERHANG = 0.55
SOFFIT = "shutter_wood"
UP = Vector((0, 0, 1))


class TileShade:
    def __init__(self, seed):
        self.offset = Vector((seed * 5.7, seed * 2.9, 0))

    def __call__(self, p):
        blotch = noise.fractal((Vector(p) + self.offset) / 2.6, 0.9, 2.1, 3)
        light = 0.90 + 0.30 * blotch
        return light, light * (0.93 + 0.07 * blotch), light * (0.83 + 0.16 * blotch)


def slope(mb, a, b, run, hip_a, hip_b, rng, arc=4):
    """Roof plane that climbs from the eave a-b (a on the left seen from outside) by a horizontal run."""
    a, b = Vector(a), Vector(b)
    length = (b - a).length
    along = (b - a) / length
    inward = UP.cross(along)
    slant = math.sqrt(1 + PITCH * PITCH)
    normal = (UP - inward * PITCH) / slant

    def at(u, r, lift=0.0):
        return a + along * u + inward * r + UP * (r * PITCH) + normal * lift

    rows, cols = max(1, round(run / 2.8)), max(1, round(length / 2.6))
    points, us, vs = [], [], []
    for i in range(rows + 1):
        r = run * i / rows
        u0, u1 = hip_a * r, length - hip_b * r
        line = [u0 + (u1 - u0) * j / cols for j in range(cols + 1)]
        points.append([at(u, r) for u in line])
        us.append(line)
        vs.append([r * slant] * (cols + 1))
    mb.grid(points, us, vs, TILE)
    underside(mb, at, length, min(run, 0.85), hip_a, hip_b)
    if arc:
        cover_tiles(mb, at, length, run, hip_a, hip_b, slant, rng, arc)


def underside(mb, at, length, reach, hip_a, hip_b):
    """Boarded soffit just below the tiles of the overhang."""
    shade, tint = mb.shade, mb.tint
    mb.shade, mb.tint = None, scaled(P.PAINT["walnut"], 0.9)
    quad = [at(0, 0, -0.03), at(length, 0, -0.03), at(length - hip_b * reach, reach, -0.03), at(hip_a * reach, reach, -0.03)]
    mb.face(quad, [(0, 0), (0, length), (reach, length), (reach, 0)], SOFFIT, flip=True)
    mb.face([at(0, 0, -0.03), at(length, 0, -0.03), at(length, 0, 0), at(0, 0, 0)], [(0, 0), (0, length), (0.03, length), (0.03, 0)], SOFFIT)
    mb.shade, mb.tint = shade, tint


def overhang_cap(mb, x, d, h, facing):
    """Closes the end of both eaves where a roof stops at a gable."""
    o = OVERHANG
    for y, out in ((0.0, -o), (d, d + o)):
        triangle = [(x, out, h - 0.05), (x, y, h - 0.05), (x, y, h + PITCH * o), (x, out, h)]
        mb.polygon(triangle, STUCCO, x_dir=(0, 1, 0), flip=(out > y) == (facing > 0))


def verge(mb, x, d, h, facing):
    """Mortar strip that seals the tiles along a gable, facing +x or -x."""
    o, outer, inner = OVERHANG, x + 0.03 * facing, x - 0.16 * facing
    ridge_y, ridge_z = d / 2, h + PITCH * (d / 2 + o)
    for y in (-o, d + o):
        low, high = (y, h), (ridge_y, ridge_z)
        side = [(outer, low[0], low[1] - 0.16), (outer, high[0], high[1] - 0.16), (outer, high[0], high[1] + 0.07), (outer, low[0], low[1] + 0.07)]
        top = [(outer, low[0], low[1] + 0.07), (outer, high[0], high[1] + 0.07), (inner, high[0], high[1] + 0.05), (inner, low[0], low[1] + 0.05)]
        length = math.dist(low, high)
        uvs = [(0, 0), (length, 0), (length, 0.2), (0, 0.2)]
        flip = (y < 0) == (facing < 0)
        mb.face(side, uvs, STUCCO, flip=flip)
        mb.face(top, uvs, STUCCO, flip=flip)


def cover_tiles(mb, at, length, run, hip_a, hip_b, slant, rng, arc):
    base_tint = mb.tint
    radius, rise = 0.112, 0.085
    first = -int(run / COVER_PITCH) if hip_a < 0 else 0
    count = int((length + (run if hip_b < 0 else 0) - COVER_PHASE - 0.05) / COVER_PITCH) + 1
    for k in range(first, count):
        u = COVER_PHASE + k * COVER_PITCH
        reach = min(run, u / hip_a if hip_a > 0 else run, (length - u) / hip_b if hip_b > 0 else run)
        valley = max(0.0, u / hip_a if hip_a < 0 else 0.0, (length - u) / hip_b if hip_b < 0 else 0.0)
        if reach - valley < 0.25:
            continue
        tone = rng.uniform(0.78, 1.14)
        mb.tint = (base_tint[0] * tone, base_tint[1] * tone * rng.uniform(0.95, 1.04), base_tint[2] * tone * rng.uniform(0.90, 1.06))
        angles = [math.pi - math.pi * j / arc for j in range(arc + 1)]
        offsets = [(radius * math.cos(t), rise * math.sin(t)) for t in angles]
        start = valley + rng.uniform(-0.06, -0.01)
        rows = [[at(u + o, start, h) for o, h in offsets], [at(u + o, reach, h) for o, h in offsets]]
        line = [u + o for o, _ in offsets]
        mb.grid(rows, line, [start * slant, reach * slant], TILE)
        mb.polygon(list(reversed(rows[0])), TILE)
    mb.tint = base_tint


def ridge(mb, start, end, radius=0.15):
    start, end = Vector(start), Vector(end)
    along = (end - start).normalized()
    side = along.cross(UP).normalized()
    top = side.cross(along)
    rows = []
    for p in (start, end):
        rows.append([p + side * (radius * math.cos(t)) + top * (radius * 0.8 * math.sin(t) - 0.02) for t in (math.pi * j / 5 for j in range(6))])
    mb.grid(rows, [0.19 + radius * math.cos(math.pi * j / 5) for j in range(6)], [0, (end - start).length], TILE)
    for ring, flip in ((rows[0], True), (rows[1], False)):
        mb.polygon(ring, TILE, flip=flip)


def gutter(mb, path, sides=5):
    """Half-round gutter that hangs in front of the tile ends."""
    profile = [(0.07 * math.cos(t) + 0.08, 0.07 * math.sin(t)) for t in (math.pi + math.pi * j / sides for j in range(sides + 1))]
    mb.tint = P.COPPER_PIPE
    mb.sweep(profile, path, IRON)
    mb.sweep([(o, z - 0.004) for o, z in reversed(profile)], path, IRON)


def downpipe(mb, x, height, detail=2):
    mb.tint = P.COPPER_PIPE
    path = [(x, -OVERHANG - 0.02, height - 0.06), (x, -OVERHANG + 0.08, height - 0.42), (x, -0.12, height - 1.05), (x, -0.12, 0.05)]
    tube(mb, path, 0.045, IRON, 6, cap=False)
    if detail > 1:
        for k in range(1, 5):
            z = height * k / 5
            tube(mb, [(x, -0.12, z), (x, -0.12, z + 0.07)], 0.06, IRON, 6)


def pitched_roof(mb, w, d, h, hip_left, hip_right, seed, detail=2):
    """Roof over 0..w, 0..d in the current frame, ridge parallel to the front."""
    rng = random.Random(seed)
    mb.shade, mb.tint = TileShade(seed), (1.0, 1.0, 1.0)
    o = OVERHANG
    x0, x1 = (-o if hip_left else -0.04), (w + o if hip_right else w + 0.04)
    run = d / 2 + o
    left, right = float(hip_left), float(hip_right)
    arc = 4 if detail > 1 else 3
    slope(mb, (x0, -o, h), (x1, -o, h), run, left, right, rng, arc)
    slope(mb, (x1, d + o, h), (x0, d + o, h), run, right, left, rng, arc if detail > 1 else 0)
    if hip_left:
        slope(mb, (x0, d + o, h), (x0, -o, h), run, 1.0, 1.0, rng, arc)
    if hip_right:
        slope(mb, (x1, -o, h), (x1, d + o, h), run, 1.0, 1.0, rng, arc)
    mb.shade, mb.tint = None, P.PLASTER_TRIM
    if not hip_left:
        overhang_cap(mb, x0, d, h, -1)
        verge(mb, x0, d, h, -1)
    if not hip_right:
        overhang_cap(mb, x1, d, h, 1)
        verge(mb, x1, d, h, 1)
    mb.shade, mb.tint = TileShade(seed), (1.0, 1.0, 1.0)
    top = h + PITCH * run
    lift = 0.05
    ridge(mb, (x0 + run * left, d / 2, top + lift), (x1 - run * right, d / 2, top + lift))
    corners = []
    if hip_left:
        corners += [((x0, -o), (x0 + run, d / 2)), ((x0, d + o), (x0 + run, d / 2))]
    if hip_right:
        corners += [((x1, -o), (x1 - run, d / 2)), ((x1, d + o), (x1 - run, d / 2))]
    for foot, peak in corners:
        ridge(mb, (*foot, h + lift), (*peak, top + lift), 0.13)
    return top


def roof_height(y, d, h):
    return h + PITCH * (OVERHANG + min(y, d - y))


def chimney(mb, x, y, base, rng, colour):
    w, l, height = rng.uniform(0.45, 0.7), rng.uniform(0.6, 1.3), rng.uniform(1.0, 1.9)
    x0, x1, y0, y1, z1 = x - w / 2, x + w / 2, y - l / 2, y + l / 2, base + height
    mb.shade, mb.tint = lambda p: (1 - 0.35 * max(0.0, 1 - (z1 - p.z) / 0.7),) * 3, scaled(P.STUCCO[colour], 0.92)
    mb.box(x0, x1, y0, y1, base - 0.6, z1, STUCCO, skip="z")
    mb.shade, mb.tint = None, scaled(P.STUCCO[colour], 0.55)
    mb.box(x0 - 0.06, x1 + 0.06, y0 - 0.06, y1 + 0.06, z1, z1 + 0.07, TILE)
    for sx in (x0, x1 - 0.1):
        mb.box(sx, sx + 0.1, y0, y1, z1 + 0.07, z1 + 0.27, STUCCO, skip="zZ")
    mb.tint = (0.95, 0.85, 0.74)
    peak = z1 + 0.27 + w * 0.42
    for a, b in ((x0 - 0.08, x), (x, x1 + 0.08)):
        za, zb = (z1 + 0.25, peak) if a < x else (peak, z1 + 0.25)
        mb.face([(a, y0 - 0.08, za), (b, y0 - 0.08, zb), (b, y1 + 0.08, zb), (a, y1 + 0.08, za)], [(0, a), (0, b), (l, b), (l, a)], TILE)
        mb.face([(a, y1 + 0.08, za - 0.03), (b, y1 + 0.08, zb - 0.03), (b, y0 - 0.08, zb - 0.03), (a, y0 - 0.08, za - 0.03)], [(l, a), (l, b), (0, b), (0, a)], TILE)


def altana(ctx, mb, x0, x1, y0, y1, base, height, colour, seed):
    """Roof loggia: corner piers, open arches read as dark glass, low pyramid roof."""
    rng = random.Random(seed)
    mb.shade, mb.tint = None, P.STUCCO[colour]
    z1 = base + height
    mb.box(x0, x1, y0, y1, base - 1.2, z1, STUCCO, skip="zZ")
    glass = ctx.builders["glass"]
    glass.frame = mb.frame
    glass.tint = (rng.random(), rng.random(), 1.0)
    trim = P.PLASTER_TRIM
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    for side, (origin, u, half) in enumerate((((cx, y0), (1, 0), (x1 - x0) / 2), ((x1, cy), (0, 1), (y1 - y0) / 2), ((cx, y1), (-1, 0), (x1 - x0) / 2), ((x0, cy), (0, -1), (y1 - y0) / 2))):
        n = (u[1], -u[0])
        def at(s, z, off):
            return (origin[0] + u[0] * s + n[0] * off, origin[1] + u[1] * s + n[1] * off, z)
        count = max(1, round(half * 2 / 1.7))
        bay = 2 * half / count
        for k in range(count):
            c = -half + bay * (k + 0.5)
            hw = bay * 0.30
            low, high = base + 0.75, z1 - 0.45
            glass.face([at(c - hw, low, 0.03), at(c + hw, low, 0.03), at(c + hw, high, 0.03), at(c - hw, high, 0.03)], [(0, 0), (2 * hw, 0), (2 * hw, high - low), (0, high - low)], "window_glass")
            turned = Matrix.Rotation(math.atan2(u[1], u[0]), 4, "Z")
            ctx.put("casement_tall_white", mb.frame @ shift(*at(c, low, 0.075)) @ turned @ stretch(2 * hw, 1, (high - low) / 2.1))
            mb.tint = trim
            for s0, s1, za, zb in ((c - hw - 0.10, c - hw, low, high + 0.1), (c + hw, c + hw + 0.10, low, high + 0.1), (c - hw, c + hw, high, high + 0.1), (c - hw - 0.14, c + hw + 0.14, low - 0.12, low)):
                quad = [at(s0, za, 0.07), at(s1, za, 0.07), at(s1, zb, 0.07), at(s0, zb, 0.07)]
                mb.face(quad, [(s0, za), (s1, za), (s1, zb), (s0, zb)], STUCCO)
    mb.shade, mb.tint = TileShade(seed), (1, 1, 1)
    o = 0.35
    run = min(x1 - x0, y1 - y0) / 2 + o
    ring = [(x0 - o, y0 - o, z1), (x1 + o, y0 - o, z1), (x1 + o, y1 + o, z1), (x0 - o, y1 + o, z1)]
    for a, b in zip(ring, ring[1:] + ring[:1]):
        long_side = (Vector(b) - Vector(a)).length / 2 > run + 0.01
        slope(mb, a, b, run, 1.0, 1.0, rng, 3)
    mb.shade, mb.tint = None, P.PAINT["walnut"]
    mb.polygon(list(reversed(ring)), "shutter_wood")


def parapet(mb, x0, x1, y0, y1, h, height, colour, sides="yYxX"):
    mb.shade, mb.tint = None, P.STUCCO[colour]
    t = 0.24
    walls = {"y": (x0, x1, y0, y0 + t), "Y": (x0, x1, y1 - t, y1), "x": (x0, x0 + t, y0 + t, y1 - t), "X": (x1 - t, x1, y0 + t, y1 - t)}
    for key in sides:
        a, b, c, d = walls[key]
        mb.tint = P.STUCCO[colour]
        mb.box(a, b, c, d, h - 0.02, h + height, STUCCO, skip="zZ")
        mb.tint = P.TRAVERTINE
        mb.box(a - 0.05, b + 0.05, c - 0.05, d + 0.05, h + height, h + height + 0.07, STONE)


def terrace_floor(mb, w, d, h):
    mb.shade, mb.tint = None, srgb(178, 128, 100)
    mb.box(0, w, 0, d, h - 0.1, h, STUCCO, skip="zxXyY")
