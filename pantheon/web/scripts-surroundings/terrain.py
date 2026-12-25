"""Ground from the edge of the paving to the horizon, the kerb between them, and the Tiber."""

import math
import random

import palette as P
from mathutils import Vector, noise
from site_plan import CENTRE, GROUND, KERB_RISE, KERB_WIDTH, RIVER, RIVER_HALF, RIVER_LEVEL, ground_height, paving_distance, paving_edge, river_distance, smoothstep
from tint_kit import TintBuilder, shift, stretch, turn

GRASS, STONE, WATER = "grass", "marble_weathered", "water"
SPOKES = 240
REACH = 6800.0
OFFSETS = [0.12, 0.6, 1.4, 2.6, 4.2, 6.4, 9, 12.5, 17, 22, 28, 35, 43, 52, 62, 73, 85, 98, 112, 128, 146, 166, 188, 212, 238, 266, 296, 328, 362, 400, 440, 485, 535, 590, 645, 700, 750, 800, 850, 900, 950, 1010, 1080, 1160, 1250, 1350, 1460, 1580, 1720, 1880, 2050, 2230, 2420, 2620, 2850, 3100, 3400, 3750, 4150, 4600, 5100, 5800, REACH]

LAWN, MEADOW, STRAW, WOOD, FIELD = (0.47, 0.51, 0.50), (0.62, 0.575, 0.58), (0.98, 0.84, 0.95), (0.25, 0.29, 0.31), (0.70, 0.62, 0.66)


def blend(a, b, t):
    return tuple(p + (q - p) * t for p, q in zip(a, b))


def meadow_colour(p):
    d, r = paving_distance(p.x, p.y), math.hypot(p.x, p.y)
    patch = 0.5 + 0.5 * noise.fractal(Vector((p.x / 34, p.y / 34, 3)), 0.9, 2.1, 4)
    broad = 0.5 + 0.5 * noise.fractal(Vector((p.x / 170, p.y / 170, 8)), 0.9, 2.1, 3)
    grain = 0.5 + 0.5 * noise.fractal(Vector((p.x / 300, p.y / 300, 5)), 0.9, 2.1, 4)
    colour = blend(LAWN, MEADOW, smoothstep(4, 60, d) * patch)
    colour = blend(colour, STRAW, 0.75 * smoothstep(20, 160, d) * smoothstep(0.42, 0.85, 0.55 * patch + 0.45 * broad))
    height = p.z - GROUND
    wooded = smoothstep(0.30, 0.75, height / 60 + grain * 0.75 - 0.18) * smoothstep(420, 1100, r)
    colour = blend(blend(colour, FIELD, smoothstep(350, 1300, r)), WOOD, wooded)
    bank = 1 - smoothstep(RIVER_HALF, RIVER_HALF + 45, river_distance(p.x, p.y)) if r > 500 else 0.0
    colour = blend(colour, WOOD, 0.55 * bank)
    tone = 0.80 + 0.20 * patch
    return tuple(min(c * tone, 1.0) for c in colour)


def edge_radius(angle):
    """Distance from the centre of the piazza to the edge of the paving."""
    c, s = math.sin(angle), -math.cos(angle)
    low, high = 0.0, 200.0
    for _ in range(40):
        middle = (low + high) / 2
        if paving_distance(CENTRE[0] + c * middle, CENTRE[1] + s * middle) < 0:
            low = middle
        else:
            high = middle
    return low


def spoke_angles():
    corners = [math.atan2(x - CENTRE[0], -(y - CENTRE[1])) % (2 * math.pi) for x, y in paving_edge(step=1000)]
    even = [2 * math.pi * k / SPOKES for k in range(SPOKES)]
    angles = sorted(corners + [a for a in even if min(abs(a - c) for c in corners) > 0.006])
    return angles + [angles[0] + 2 * math.pi]


def ground():
    mb = TintBuilder("Ground")
    angles = spoke_angles()
    radii = [edge_radius(a) for a in angles]
    rows, us, vs = [], [], []
    for offset in OFFSETS:
        row = []
        for a, edge in zip(angles, radii):
            x, y = CENTRE[0] + math.sin(a) * (edge + offset), CENTRE[1] - math.cos(a) * (edge + offset)
            row.append((x, y, ground_height(x, y) - (25 if offset == REACH else 0)))
        rows.append(row)
        us.append([p[0] for p in row])
        vs.append([p[1] for p in row])
    mb.shade = meadow_colour
    mb.grid(rows, us, vs, GRASS, flip=True)
    mb.to_object("Ground", smooth_angle=180, weld=1e-4)


def kerb():
    """Travertine blocks around the paving with a worn outer edge."""
    mb = TintBuilder("Kerb")
    rng = random.Random(17)
    edge = paving_edge()
    profile = [(0.0, -0.03), (0.0, KERB_RISE - 0.018), (0.018, KERB_RISE), (KERB_WIDTH - 0.03, KERB_RISE), (KERB_WIDTH, KERB_RISE - 0.04), (KERB_WIDTH, -0.03)]
    joint = 0.006
    for k, a in enumerate(edge):
        b, before, after = edge[(k + 1) % len(edge)], edge[k - 1], edge[(k + 2) % len(edge)]
        a, b, before, after = (Vector(p) for p in (a, b, before, after))
        along = (b - a).normalized()
        starts = [(a - before).normalized() + along, along + (after - b).normalized()]
        ends = []
        for point, tangent, sign in ((a, starts[0], 1), (b, starts[1], -1)):
            tangent = tangent.normalized()
            out = Vector((tangent.y, -tangent.x))
            foot = point + along * joint * sign
            ends.append([(*(foot + out * o), GROUND + u) for o, u in profile])
        tone = rng.uniform(0.80, 1.0)
        mb.tint = tuple(c * tone for c in P.KERB_STONE)
        mb.shade = lambda p: (0.74 + 0.26 * smoothstep(GROUND, GROUND + 0.10, p.z),) * 3
        length, shift = (b - a).length, rng.uniform(0, 3)
        run = [0, 0.11, 0.135, 0.42, 0.47, 0.57]
        mb.grid([[ends[0][j], ends[1][j]] for j in range(len(profile))], [shift, shift + length], run, STONE)
        for points, flip in ((ends[0], False), (ends[1], True)):
            mb.polygon(points, STONE, flip=flip)
    mb.to_object("Landscape", smooth_angle=40, weld=0)


def river():
    mb = TintBuilder("Tiber")
    path = [p.to_3d() for p in RIVER]
    left, right, run = [], [], [0.0]
    for i, p in enumerate(path):
        t = (path[min(i + 1, len(path) - 1)] - path[max(i - 1, 0)]).normalized()
        side = Vector((-t.y, t.x, 0)) * (RIVER_HALF + 34)
        left.append((*(p + side).to_2d(), RIVER_LEVEL))
        right.append((*(p - side).to_2d(), RIVER_LEVEL))
        if i:
            run.append(run[-1] + (p - path[i - 1]).length)
    mb.grid([right, left], run, [0, 2 * RIVER_HALF + 68], WATER, flip=True)
    mb.to_object("Ground", weld=0)


def tuft():
    """One square metre of standing blades. Normals point up, so tufts and ground share their light."""
    mb = TintBuilder("grass_tuft")
    rng = random.Random(41)
    for _ in range(95):
        x, y, a = rng.uniform(-0.62, 0.62), rng.uniform(-0.62, 0.62), rng.uniform(0, 2 * math.pi)
        tall, lean, half = rng.uniform(0.05, 0.13), rng.uniform(0.01, 0.07), rng.uniform(0.003, 0.0055)
        side, out = Vector((math.cos(a), math.sin(a), 0)) * half, Vector((-math.sin(a), math.cos(a), 0)) * lean
        foot = Vector((x, y, -0.02))
        middle, tip = foot + out * 0.4 + Vector((0, 0, tall * 0.62 + 0.02)), foot + out + Vector((0, 0, tall + 0.02))
        mb.tint = tuple(c * rng.uniform(0.75, 1.1) for c in blend(LAWN, STRAW, rng.random() ** 3))
        u, v = rng.uniform(0, 3), rng.uniform(0, 3)
        mb.face([foot - side, foot + side, middle + side * 0.8, tip, middle - side * 0.8], [(u, v), (u + 0.01, v), (u + 0.01, v + 0.05), (u, v + 0.09), (u, v + 0.05)], GRASS)
    mesh = mb.to_mesh(weld=0)
    mesh.normals_split_custom_set([(0.0, 0.0, 1.0)] * len(mesh.loops))
    return mesh


def tufts(ctx):
    """Standing grass along the kerb, shorter and thinner with the distance."""
    rng = random.Random(43)
    ctx.add(tuft())
    edge = [Vector(p) for p in paving_edge(step=1.0, arc=16)]
    for k, a in enumerate(edge):
        along = (edge[(k + 1) % len(edge)] - a).normalized()
        out = Vector((along.y, -along.x))
        for row in range(8):
            d = KERB_WIDTH + 0.80 + row * 1.05
            if rng.random() < 0.10 * row:
                continue
            p = a + out * (d + rng.uniform(-0.3, 0.3)) + along * rng.uniform(-0.4, 0.4)
            size = 1.0 - 0.07 * row
            ctx.put("grass_tuft", shift(p.x, p.y, ground_height(p.x, p.y)) @ turn(rng.uniform(0, 360)) @ stretch(1.0, 1.0, size), "Landscape")


def height_grid(half=430, step=10):
    """Heights in centimetres for the visitor's feet, row by row from north to south in three.js axes (x, z = -y)."""
    count = 2 * half // step + 1
    heights = [round(100 * ground_height(-half + step * i, half - step * j)) for j in range(count) for i in range(count)]
    return dict(low=-half, spacing=step, count=count, heights=heights)


def build(ctx):
    ground()
    kerb()
    river()
    tufts(ctx)
