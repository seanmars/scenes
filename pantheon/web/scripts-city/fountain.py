"""Fontana del Pantheon: oval steps, quatrefoil basin, masks with dolphins, rock with arms, Obelisco Macuteo."""

import math
import random

import palette as P
from city_kit import CityBuilder, place, scaled, shift, stretch, tube, turn
from city_plan import GROUND
from glyphs import SIGNS, cartouche
from mathutils import Matrix, Vector, noise

CENTRE = (0.0, -80.0)
STONE, PINK, IRON, WATER = "marble_weathered", "granite_pink", "iron_black", "water"
STEP_RISE, STEPS = 0.17, 5
PLATFORM = GROUND + STEP_RISE * STEPS
SIDE_HALF, LOBE_R = 2.45, 1.72
WATER_Z = PLATFORM + 0.80
RIM_Z = PLATFORM + 1.04
PEDESTAL_Z = PLATFORM + 3.72
SHAFT_Z = PLATFORM + 5.33
SHAFT_H = 6.34
BASIN_GREY = (0.98, 1.03, 1.10)


def quatrefoil(d, arc=14):
    """Outline of the basin at offset d, counter-clockwise, same point count for every d."""
    r, side = LOBE_R + d, SIDE_HALF + d
    limit = math.acos(max(-1.0, min(1.0, d / r)))
    points = []
    for quarter in range(4):
        c, s = [(1, 0), (0, 1), (-1, 0), (0, -1)][quarter]
        lobe = [(SIDE_HALF + r * math.cos(a), r * math.sin(a)) for a in (-limit + 2 * limit * k / arc for k in range(arc + 1))]
        points += [(c * x - s * y, s * x + c * y) for x, y in [*lobe, (side, side)]]
    return points


def run_lengths(points):
    total, out = 0.0, [0.0]
    for p, q in zip(points, points[1:]):
        total += math.dist(p[:2], q[:2])
        out.append(total)
    return out


def loft_outline(mb, profile, mat, closed_top=False):
    rings = [[(x, y, z) for x, y in quatrefoil(d)] for d, z in profile]
    rings = [ring + ring[:1] for ring in rings]
    heights = [0.0]
    for (d0, z0), (d1, z1) in zip(profile, profile[1:]):
        heights.append(heights[-1] + math.hypot(d1 - d0, z1 - z0))
    mb.grid(rings, run_lengths(rings[0]), heights, mat)


class WetStone:
    """Darker and greener near the water line, dirt in the lower mouldings."""

    def __init__(self, level, reach, seed=3.0):
        self.level, self.reach, self.seed = level, reach, seed

    def __call__(self, p):
        n = noise.fractal(Vector((p.x, p.y, p.z)) * 1.4 + Vector((self.seed, 0, 0)), 0.9, 2.1, 4)
        wet = max(0.0, 1 - abs(p.z - self.level) / self.reach)
        dirt = min(max(0.20 + 0.28 * n + 0.42 * wet, 0), 0.75)
        return 1 - 0.78 * dirt, 1 - 0.70 * dirt, 1 - 0.84 * dirt


def step_angles(level, slabs=26, inner=3):
    """Angles of the outline with a narrow groove at every slab joint. Returns (angle, groove weight)."""
    rng = random.Random(level + 70)
    joints = [2 * math.pi * (k + 0.5 * (level % 2) + rng.uniform(-0.16, 0.16)) / slabs for k in range(slabs)]
    angles, half = [], 0.0011
    for a, b in zip(joints, joints[1:] + [joints[0] + 2 * math.pi]):
        angles += [(a - half, 0.0), (a, 1.0), (a + half, 0.0)]
        angles += [(a + (b - a) * j / (inner + 1), 0.0) for j in range(1, inner + 1)]
    return angles


def ellipse_step(level, angles):
    """Oval of one step. Treads are wide toward the Pantheon (+y) and narrow on the far side."""
    grow = (STEPS - 1 - level) * 0.38
    rx, front, back = 5.15 + grow * 0.95, 5.35 + grow * 1.15, 4.85 + grow * 0.42
    return [(rx * math.cos(a), (front if math.sin(a) > 0 else back) * math.sin(a)) for a, _ in angles]


def steps(mb):
    nose = [(-0.030, 0.0), (-0.030, 0.105), (0.0, 0.118), (0.008, 0.140), (0.0, 0.162), (-0.018, STEP_RISE)]
    mb.shade = WetStone(PLATFORM, 0.25)
    mb.tint = P.TRAVERTINE
    for level in range(STEPS):
        base = GROUND + STEP_RISE * level
        angles = step_angles(level)
        outer = ellipse_step(level, angles)
        inner = ellipse_step(level + 1, angles) if level < STEPS - 1 else [(x * 0.66, y * 0.66) for x, y in outer]
        rows = []
        for out, up in nose:
            rows.append([offset_point(outer, k, out - 0.014 * angles[k][1], base + up - (0.012 * angles[k][1] if up > 0.15 else 0)) for k in range(len(outer))])
        rows.append([(x * 0.985, y * 0.985, base + STEP_RISE - 0.012 * g) for (x, y), (_, g) in zip(inner, angles)])
        tones = random.Random(level)
        slab_tone = [tones.uniform(0.84, 1.0) for _ in range(40)]
        slab_of = [0]
        for _, groove in angles[1:]:
            slab_of.append(slab_of[-1] + (1 if groove else 0))
        rows = [row + row[:1] for row in rows]
        us = run_lengths(rows[0])
        vs = [0.0, 0.105, 0.122, 0.145, 0.167, 0.186]
        widths = [vs[-1] + math.dist(rows[-2][k], rows[-1][k]) for k in range(len(rows[0]))]
        vv = [[v] * len(us) for v in vs] + [widths]
        weathered = mb.shade
        first = len(mb.colours)
        mb.grid(rows, [[u + 0.7 * level for u in us]] * len(rows), vv, STONE)
        tint_slabs(mb, first, len(rows) - 1, slab_of, slab_tone)
        mb.shade = weathered
    top = ellipse_step(STEPS - 1, [(2 * math.pi * k / 48, 0) for k in range(48)])
    mb.polygon([(x * 0.67, y * 0.67, PLATFORM - 0.002) for x, y in top], STONE)


def tint_slabs(mb, first, bands, slab_of, tones):
    """One tone per slab on the quads that the last grid call appended."""
    columns = len(slab_of)
    corner = first
    for quad in range(bands * columns):
        tone = tones[slab_of[quad % columns] % len(tones)]
        for k in range(4):
            mb.colours[corner + k] = tuple(c * tone for c in mb.colours[corner + k])
        corner += 4


def offset_point(points, k, out, z):
    before, here, after = points[k - 1], points[k], points[(k + 1) % len(points)]
    dx, dy = after[0] - before[0], after[1] - before[1]
    length = math.hypot(dx, dy)
    return here[0] + dy / length * out, here[1] - dx / length * out, z


BASIN_PROFILE = [
    (0.22, 0.0), (0.22, 0.11), (0.19, 0.14), (0.13, 0.155), (0.10, 0.19), (0.05, 0.24), (0.02, 0.31), (0.02, 0.39), (0.06, 0.48),
    (0.13, 0.57), (0.21, 0.65), (0.26, 0.70), (0.27, 0.74), (0.33, 0.755), (0.37, 0.80), (0.385, 0.86), (0.375, 0.93), (0.34, 0.98), (0.28, 1.005),
    (0.27, 1.03), (0.24, 1.04), (0.02, 1.04), (-0.02, 1.02), (-0.03, 0.97), (-0.08, 0.90), (-0.12, 0.45), (-0.30, 0.25),
]


def basin(mb):
    mb.shade, mb.tint = WetStone(PLATFORM + 0.92, 0.35, 9.0), BASIN_GREY
    loft_outline(mb, [(d, PLATFORM + z) for d, z in BASIN_PROFILE], STONE)
    mb.polygon([(x, y, PLATFORM + 0.25) for x, y in quatrefoil(-0.30)], STONE)


def water_surface():
    mb = CityBuilder("WaterBasin")
    mb.frame = shift(*CENTRE)
    outline = quatrefoil(-0.085)
    rings = [[(x * s, y * s, WATER_Z) for x, y in outline] for s in (1.0, 0.72, 0.44)]
    for outer, inner in zip(rings, rings[1:]):
        for k in range(len(outer)):
            j = (k + 1) % len(outer)
            quad = [outer[k], outer[j], inner[j], inner[k]]
            mb.face(quad, [(p[0], p[1]) for p in quad], WATER)
    mb.polygon(rings[-1], WATER, x_dir=(1, 0, 0))
    return mb


def rock_radius(direction, z):
    """Square mound that narrows upward, broken into ledges and boulders."""
    t = z / 3.45
    half = 1.62 - 0.62 * t**1.25
    dx, dy = direction
    square = half / max(abs(dx), abs(dy), 1e-6)
    rounded = half * 1.16
    base = min(square, rounded)
    p = Vector((dx * base * 1.25, dy * base * 1.25, z * 1.5))
    cell = noise.voronoi(p, distance_metric="DISTANCE_SQUARED", exponent=2.5)[0]
    crack = min(cell[1] - cell[0], 0.45) / 0.45
    grain = noise.ridged_multi_fractal(p * 1.7, 0.9, 2.1, 4, 1.0, 2.0) - 1.0
    ledge = 0.10 * (0.5 + 0.5 * math.sin(z * 7.0 + 2.2 * noise.noise(p * 0.7)))
    return base * (0.90 + 0.15 * crack + 0.055 * grain) + ledge * (1 - 0.4 * t)


def rock(mb):
    columns, rows = 88, 40
    mb.shade, mb.tint = WetStone(0.8, 1.0, 5.0), P.TRAVERTINE
    mb.frame = shift(*CENTRE, PLATFORM + 0.22)
    points, us, vs = [], [], []
    for i in range(rows + 1):
        z = 3.50 * i / rows
        row, line = [], []
        for k in range(columns + 1):
            a = 2 * math.pi * k / columns
            r = rock_radius((math.cos(a), math.sin(a)), z)
            row.append((r * math.cos(a), r * math.sin(a), z))
            line.append(a * 1.3)
        points.append(row)
        us.append(line)
        vs.append([z] * (columns + 1))
    mb.grid(points, us, vs, STONE)
    mb.polygon(points[-1][:-1], STONE)


def pedestal(mb):
    mb.frame = shift(*CENTRE)
    mb.shade, mb.tint = WetStone(PEDESTAL_Z, 0.5, 2.0), P.TRAVERTINE_CLEAN
    profile = [(0.17, 0.0), (0.17, 0.14), (0.13, 0.19), (0.09, 0.21), (0.05, 0.27), (0.0, 0.30), (0.0, 1.22), (0.03, 1.24), (0.05, 1.29), (0.11, 1.33), (0.15, 1.36), (0.15, 1.44), (0.10, 1.47), (-0.10, 1.50), (-0.12, 1.61)]
    half = 0.66
    path = [(half, -half, PEDESTAL_Z), (half, half, PEDESTAL_Z), (-half, half, PEDESTAL_Z), (-half, -half, PEDESTAL_Z)]
    mb.sweep(profile, path, STONE, closed=True)
    top = half - 0.12
    mb.polygon([(-top, -top, PEDESTAL_Z + 1.61), (top, -top, PEDESTAL_Z + 1.61), (top, top, PEDESTAL_Z + 1.61), (-top, top, PEDESTAL_Z + 1.61)], STONE)
    mb.shade = None
    for quarter in range(4):
        mb.frame = shift(*CENTRE, PEDESTAL_Z) @ turn(90 * quarter) @ shift(0, -half, 0)
        path = [(-0.48, 0, 0.42), (-0.48, 0, 1.12), (0.48, 0, 1.12), (0.48, 0, 0.42), (-0.48, 0, 0.42)]
        mb.sweep([(0, 0), (0.025, 0.012), (0.025, 0.035), (0, 0.05)], path, STONE, outward=(0, -1, 0))


FOOT_HALF, TOP_HALF, TIP_Z = 0.435, 0.315, 5.72
SIGN_ORDER = ["falcon", "sun", "water", "ankh", ("sun", "scarab", "basket"), "reeds", "mouth", "owl", "loaves", "sceptre", "seated", ("sun", "falcon", "water"), "foot", "viper", "sun", "basket", "falcon"]


def obelisk_face(mb, rng, order):
    """Front face in local (s, h) coordinates with signs sunk by 9 mm."""
    tilt = (FOOT_HALF - TOP_HALF) / TIP_Z

    def at(s, h, sink=0.0):
        return (s, -(FOOT_HALF - tilt * h) + sink, h)

    def half_at(h):
        return FOOT_HALF - tilt * h

    holes, h = [], 0.42
    for item in order:
        size = 0.27 + rng.uniform(-0.01, 0.02)
        if isinstance(item, tuple):
            height, outer, inner, placed = cartouche(item, 0.34, 0.205)
            if h + height > TIP_Z - 0.2:
                break
            holes.append((h, [outer, inner, placed]))
            h += height + 0.09
            continue
        aspect, polygons = SIGNS[item]
        if h + size * aspect > TIP_Z - 0.16:
            break
        placed = [[((x - 0.5) * size * 1.06, h + y * size * aspect) for x, y in poly] for poly in polygons]
        holes.append((None, placed))
        h += size * aspect + 0.075
    cut = []
    for base, data in holes:
        if base is None:
            cut += [("sunk", poly) for poly in data]
            continue
        outer, inner, placed = data
        cut.append(("ring", [(x, y + base) for x, y in outer], [(x, y + base) for x, y in inner], [(name, y + base) for name, y in placed]))
    for s in (-1, 1):
        line = [(s * 0.245 - 0.007, 0.30), (s * 0.245 + 0.007, 0.30), (s * 0.215 + 0.006, TIP_Z - 0.10), (s * 0.215 - 0.006, TIP_Z - 0.10)]
        cut.append(("sunk", line))
    face = [(-half_at(0), 0.0), (half_at(0), 0.0), (half_at(TIP_Z), TIP_Z), (-half_at(TIP_Z), TIP_Z)]
    clean = mb.tint
    outlines = [entry[1] for entry in cut]
    mb.polygon([at(*p) for p in face], PINK, holes=[[at(*p) for p in o] for o in outlines], x_dir=(1, 0, 0))
    for entry in cut:
        if entry[0] == "sunk":
            sunk_sign(mb, at, entry[1], clean)
        else:
            sunk_ring(mb, at, entry, clean)


SINK = 0.011


def sunk_walls(mb, at, outline, clean, inward=True):
    mb.tint = scaled(clean, 0.45)
    for p, q in zip(outline, outline[1:] + outline[:1]):
        quad = [at(*p), at(*q), at(*q, SINK), at(*p, SINK)]
        mb.face(quad, [(p[0], p[1]), (q[0], q[1]), (q[0], q[1] + SINK), (p[0], p[1] + SINK)], PINK, flip=not inward)
    mb.tint = clean


def sunk_sign(mb, at, outline, clean):
    sunk_walls(mb, at, outline, clean)
    mb.tint = scaled(clean, 0.62)
    mb.polygon([at(*p, SINK) for p in outline], PINK, x_dir=(1, 0, 0), uv_offset=(0.31, 0.17))
    mb.tint = clean


def sunk_ring(mb, at, entry, clean):
    _, outer, inner, placed = entry
    sunk_walls(mb, at, outer, clean)
    sunk_walls(mb, at, inner, clean, inward=False)
    mb.tint = scaled(clean, 0.62)
    mb.polygon([at(*p, SINK) for p in outer], PINK, holes=[[at(*p, SINK) for p in inner]], x_dir=(1, 0, 0))
    mb.tint = clean
    signs = []
    for name, y in placed:
        aspect, polygons = SIGNS[name]
        signs += [[((px - 0.5) * 0.19, y + py * 0.19 * aspect) for px, py in poly] for poly in polygons]
    mb.polygon([at(*p) for p in inner], PINK, holes=[[at(*p) for p in poly] for poly in signs], x_dir=(1, 0, 0))
    for poly in signs:
        sunk_sign(mb, at, poly, clean)


def obelisk(mb):
    rng = random.Random(11)
    mb.shade = lambda p: tuple(1 - k * (0.16 + 0.30 * max(0, noise.fractal(Vector((p.x, p.y, p.z)) * 1.1, 0.9, 2.1, 3))) for k in (1.0, 1.02, 1.04))
    mb.tint = (1.30, 1.10, 1.00)
    for quarter in range(4):
        mb.frame = shift(*CENTRE, SHAFT_Z) @ turn(90 * quarter)
        order = SIGN_ORDER[quarter * 4 :] + SIGN_ORDER[: quarter * 4]
        obelisk_face(mb, rng, order)
        tip = SHAFT_H
        a = [(-TOP_HALF, -TOP_HALF, TIP_Z), (TOP_HALF, -TOP_HALF, TIP_Z), (0.05, -0.05, tip), (-0.05, -0.05, tip)]
        mb.face(a, [(p[0], p[2]) for p in a], PINK)
    mb.frame = shift(*CENTRE, SHAFT_Z)
    mb.polygon([(-0.05, -0.05, SHAFT_H), (0.05, -0.05, SHAFT_H), (0.05, 0.05, SHAFT_H), (-0.05, 0.05, SHAFT_H)], PINK)


def finial(mb):
    """Bronze hills, eight-pointed star of the Albani and a cross."""
    mb.shade, mb.tint = None, P.BRONZE
    mb.frame = shift(*CENTRE, SHAFT_Z + SHAFT_H - 0.02)
    mb.lathe([(0.001, 0.0), (0.13, 0.0), (0.14, 0.05), (0.09, 0.09), (0.06, 0.16), (0.10, 0.20), (0.11, 0.27), (0.07, 0.34), (0.03, 0.38), (0.03, 0.52)], IRON, segments=14)
    for x, z in ((-0.10, 0.20), (0.10, 0.20), (0.0, 0.34)):
        mb.lathe([(0.10 * math.cos(t), z + 0.10 * math.sin(t)) for t in (math.radians(a) for a in range(-60, 91, 30))], IRON, segments=10, centre=(x, 0))
    star = []
    for k in range(16):
        r, a = (0.33 if k % 4 == 0 else 0.26) if k % 2 == 0 else 0.10, math.pi * k / 8
        star.append((r * math.sin(a), 0.0, 0.80 + r * math.cos(a)))
    for side in (-1, 1):
        hub = (0, 0.055 * side, 0.80)
        for p, q in zip(star, star[1:] + star[:1]):
            tri = [hub, p, q] if side > 0 else [hub, q, p]
            mb.face(tri, [(v[0], v[2]) for v in tri], IRON)
    mb.box(-0.022, 0.022, -0.018, 0.018, 1.08, 1.92, IRON)
    mb.box(-0.21, 0.21, -0.018, 0.018, 1.58, 1.625, IRON)


def catmull(points, samples):
    points = [Vector(p) for p in points]
    padded = [points[0] * 2 - points[1], *points, points[-1] * 2 - points[-2]]
    out = []
    for i in range(len(points) - 1):
        a, b, c, d = padded[i : i + 4]
        for k in range(samples):
            t = k / samples
            out.append(0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t**3))
    return out + [points[-1]]


HEAD_SHARE = 0.27
BEAK_TIP = (0.45, 0.88, 1.06, 1.0)


def scale_relief(i, k):
    """Overlapping scales: rows of three rings, columns of three sides, every second row shifted."""
    row, within = divmod(i, 3)
    across = ((k + 1.5 * (row % 2)) % 3) / 3
    return 0.17 * (0.55 + 0.45 * (1 - within / 2)) * math.sin(math.pi * (0.02 + 0.96 * across)) - 0.08


def head_shape(share, angle):
    """Radius factor of the head, share 0 at the beak, 1 at the neck. angle: 90 degrees = crown."""
    crown, chin = max(math.sin(angle), 0.0), max(-math.sin(angle), 0.0)
    brow = 0.34 * crown**1.5 * math.exp(-(((share - 0.62) / 0.20) ** 2))
    stop = -0.20 * crown * math.exp(-(((share - 0.33) / 0.12) ** 2))
    jowl = 0.16 * chin * math.exp(-(((share - 0.60) / 0.25) ** 2))
    cheek = 0.14 * abs(math.cos(angle)) ** 3 * math.exp(-(((share - 0.75) / 0.16) ** 2))
    mouth = -0.36 * math.exp(-(((math.degrees(angle) % 360 - 338) / 13) ** 2)) - 0.36 * math.exp(-(((math.degrees(angle) % 360 - 202) / 13) ** 2))
    return 1 + brow + stop + jowl + cheek + mouth * max(0.0, 1 - share / 0.62)


def dolphin(mb, spine, radii, samples=8, sides=24, crest=True):
    """Renaissance dolphin: swollen brow, beak, scaled body and curled tail. spine runs from the beak to the tail."""
    path = catmull(spine, samples)
    count = len(path)
    knots = [k * samples for k in range(len(radii))]
    size = [_interpolate(knots, radii, i) for i in range(count)]
    tangents = [(path[min(i + 1, count - 1)] - path[max(i - 1, 0)]).normalized() for i in range(count)]
    side = Vector((0, 0, 1)).cross(tangents[0]).normalized()
    rings, backs, us = [], [], []
    run = 0.0
    for i, (p, t) in enumerate(zip(path, tangents)):
        side = (side - t * side.dot(t)).normalized()
        up = t.cross(side)
        r, share = size[i] * BEAK_TIP[min(i, 3)], i / (count - 1) / HEAD_SHARE
        ring = []
        for k in range(sides + 1):
            a = 2 * math.pi * k / sides
            swell = head_shape(share, a) if share < 1 else 1 + scale_relief(i, k % sides) * min(1, (share - 1) * 3)
            ring.append(p + side * (r * swell * 0.86 * math.cos(a)) + up * (r * swell * math.sin(a)))
        rings.append(ring)
        backs.append((p, up, side, r, t))
        run += (p - path[i - 1]).length if i else 0
        us.append(run)
    first = len(mb.colours)
    mb.grid(rings, [0.5 * k / sides for k in range(sides + 1)], us, STONE)
    shade_scales(mb, first, count - 1, sides, count)
    mb.polygon(list(reversed(rings[0][:-1])), STONE)
    if crest:
        dolphin_crest(mb, backs)
    dolphin_tail(mb, *backs[-1])
    at_head = lambda share: backs[round(share * HEAD_SHARE * (count - 1))]
    for s in (-1, 1):
        p, up, across, r, t = at_head(0.62)
        eye = p + across * (s * r * 0.80) + up * (r * 0.36)
        blob(mb, eye, r * 0.17)
        lid = [eye + (t * math.cos(a) + up * math.sin(a)) * r * 0.24 + across * (s * r * 0.02) for a in (math.pi * j / 6 - 0.35 for j in range(9))]
        tube(mb, lid, r * 0.06, STONE, 5)
        pectoral_fin(mb, at_head(1.12), s)
    for lobe, reach in ((0.80, 1.0), (0.95, 0.8), (1.10, 0.6)):
        for s in (-0.5, 0.0, 0.5):
            forelock(mb, at_head(lobe), s, reach)


def shade_scales(mb, first, bands, sides, count):
    """Darkens the grooves between the scales and the corners of the mouth on the quads of the last grid call."""
    order = [(0, 0), (0, 1), (1, 1), (1, 0)]
    if mb.mirrored():
        order.reverse()
    corner = first
    for i in range(bands):
        for k in range(sides):
            for di, dk in order:
                share = (i + di) / (count - 1) / HEAD_SHARE
                angle = (360 * (k + dk) / sides) % 360
                if share >= 1:
                    tone = 0.60 + 3.0 * max(scale_relief(i + di, (k + dk) % sides) + 0.08, 0)
                else:
                    tone = 1 - 0.45 * max(0, 1 - share / 0.62) * max(math.exp(-(((angle - 338) / 12) ** 2)), math.exp(-(((angle - 202) / 12) ** 2)))
                mb.colours[corner] = tuple(c * min(tone, 1.0) for c in mb.colours[corner])
                corner += 1


def pectoral_fin(mb, frame, s):
    p, up, side, r, t = frame
    root = p + side * (s * r * 0.80) - up * (r * 0.25)
    rows = []
    for i in range(5):
        reach = r * 1.15 * i / 4
        spread = r * (0.24 + 0.34 * math.sin(math.pi * (0.25 + 0.6 * i / 4)))
        middle = root + (side * s * 0.72 + t * 0.62 - up * 0.55 * i / 4).normalized() * reach
        rows.append([middle + t * (spread * (j / 4 - 0.5)) + side * (s * 0.05 * r * (1 - (j - 2) ** 2 / 4)) + up * (0.05 * r * (j % 2)) for j in range(5)])
    for flip, lift in ((s > 0, 0.0), (s < 0, 0.05 * r)):
        shifted = [[q - side * (s * lift) for q in row] for row in rows]
        mb.grid(shifted, [0.05 * j for j in range(5)], [0.06 * i for i in range(5)], STONE, flip=flip)


def forelock(mb, frame, s, reach):
    p, up, side, r, t = frame
    root = p + up * (r * 0.86) + side * (s * r)
    curl = [root, root + up * (0.26 * r * reach) + t * (0.10 * r), root + up * (0.36 * r * reach) + t * (0.34 * r), root + up * (0.22 * r * reach) + t * (0.56 * r)]
    tube(mb, curl, [0.13 * r, 0.11 * r, 0.08 * r, 0.02 * r], STONE, 5)


def _interpolate(knots, values, x):
    for (k0, v0), (k1, v1) in zip(zip(knots, values), zip(knots[1:], values[1:])):
        if x <= k1:
            t = (x - k0) / (k1 - k0)
            t = t * t * (3 - 2 * t)
            return v0 + (v1 - v0) * t
    return values[-1]


def dolphin_crest(mb, backs):
    low, high = len(backs) // 4, int(len(backs) * 0.72)
    for i in range(low, high):
        (p, up, side, r, _), (q, uq, sq, rq, _) = backs[i], backs[i + 1]
        lift = 0.36 if i % 2 else 0.12
        lift_next = 0.12 if i % 2 else 0.36
        for s in (-1, 1):
            quad = [p + up * r * 0.94 + side * s * r * 0.10, q + uq * rq * 0.94 + sq * s * rq * 0.10, q + uq * rq * (1 + lift_next), p + up * r * (1 + lift)]
            mb.face(quad, [(0, 0), (0.1, 0), (0.1, 0.1), (0, 0.1)], STONE, flip=s < 0)


def dolphin_tail(mb, p, up, side, r, t):
    for s in (-1, 1):
        shape = [(0.0, -0.3), (1.0, 0.7), (2.6, 1.6), (3.9, 1.3), (3.2, 2.4), (1.9, 3.2), (0.8, 2.6), (0.0, 1.5)]
        front = [p + side * (s * a * r) + t * (b * r) + up * (0.35 * r + 0.22 * r * a) for a, b in shape]
        back = [v - up * (0.55 * r) for v in front]
        mb.polygon(front, STONE, flip=s > 0)
        mb.polygon(back, STONE, flip=s < 0)
        for i in range(len(shape)):
            j = (i + 1) % len(shape)
            mb.face([front[i], front[j], back[j], back[i]], [(0, 0), (0.1, 0), (0.1, 0.05), (0, 0.05)], STONE, flip=s < 0)


def blob(mb, centre, radius, squash=(1, 1, 1), segments=8, rows=5):
    blob_on(mb, centre, radius, squash, STONE, segments, rows)


def blob_on(mb, centre, radius, squash, mat, segments=8, rows=5):
    grid = []
    for i in range(rows + 1):
        v = -math.pi / 2 + math.pi * i / rows
        grid.append([(centre[0] + squash[0] * radius * math.cos(v) * math.cos(a), centre[1] + squash[1] * radius * math.cos(v) * math.sin(a), centre[2] + squash[2] * radius * math.sin(v)) for a in (2 * math.pi * k / segments for k in range(segments + 1))])
    mb.grid(grid, [0.2 * k / segments for k in range(segments + 1)], [0.1 * i / rows for i in range(rows + 1)], mat)


def bump(x, z, cx, cz, rx, rz, power=1.0):
    d = ((x - cx) / rx) ** 2 + ((z - cz) / rz) ** 2
    return math.exp(-(d**power))


def mask_relief(x, z):
    """Height of the grotesque face, x in -1..1, z in -1..1 (metres are applied later)."""
    m = abs(x)
    h = 0.52 * math.sqrt(max(0.0, 1 - 0.80 * x * x - 0.72 * z * z))
    h += 0.17 * bump(m, z, 0.36, 0.30, 0.34, 0.11) + 0.06 * bump(m, z, 0.60, 0.42, 0.20, 0.16)
    h -= 0.20 * bump(m, z, 0.36, 0.10, 0.22, 0.13)
    h += 0.19 * bump(m, z, 0.36, 0.09, 0.14, 0.095, 1.6) - 0.10 * bump(m, z, 0.34, 0.085, 0.035, 0.035)
    h += 0.30 * bump(x, z, 0.0, -0.10, 0.13, 0.20) + 0.16 * bump(x, z, 0.0, 0.14, 0.09, 0.22)
    h += 0.13 * bump(m, z, 0.13, -0.20, 0.09, 0.08)
    h += 0.17 * bump(m, z, 0.50, -0.14, 0.22, 0.20)
    h += 0.17 * bump(m, z, 0.30, -0.36, 0.26, 0.085)
    h -= 0.42 * bump(x, z, 0.0, -0.52, 0.20, 0.115, 2.0)
    h += 0.12 * bump(x, z, 0.0, -0.70, 0.24, 0.07)
    h += 0.05 * bump(x, z, 0.0, 0.55, 0.30, 0.10) - 0.04 * bump(x, z, 0.0, 0.42, 0.5, 0.05)
    return h


def mask(mb):
    """Oval face with a radial mane of leaves, 1.05 m wide and 1.2 m high, back plane at y = 0."""
    rings, spokes = 32, 75
    points, us, vs = [], [], []
    for i in range(rings + 1):
        t = i / rings
        row, line_u, line_v = [], [], []
        for k in range(spokes + 1):
            a = 2 * math.pi * k / spokes
            leaf = abs(math.sin(a * 7.5))
            reach = t * (1.0 + (0.20 * leaf if t > 0.8 else 0.0) * (t - 0.8) / 0.2)
            x, z = reach * math.cos(a), reach * math.sin(a)
            depth = mask_relief(x, z)
            if t > 0.74:
                f = min((t - 0.74) / 0.12, 1.0)
                mane = 0.20 + 0.15 * leaf + 0.05 * math.sin(a * 30) - 1.0 * max(0, t - 0.92)
                depth = depth * (1 - f) + mane * f
            row.append((x * 0.53, -0.52 * max(depth, 0.0) - 0.02, z * 0.60))
            line_u.append(x * 0.53)
            line_v.append(z * 0.60)
        points.append(row)
        us.append(line_u)
        vs.append(line_v)
    mb.grid(points[1:], us[1:], vs[1:], STONE, flip=True)
    mb.polygon(points[1][:-1], STONE)


class CarvedShade:
    """Weathered carving: grey-green streaks and dark undersides."""

    def __init__(self, seed):
        self.seed = Vector((seed, seed * 2, 0))

    def __call__(self, p):
        n = noise.fractal(p * 3.0 + self.seed, 0.9, 2.1, 4)
        low = max(0.0, 1 - p.z / 0.5)
        dirt = min(max(0.16 + 0.34 * n + 0.32 * low, 0), 0.75)
        return 1 - 0.72 * dirt, 1 - 0.66 * dirt, 1 - 0.76 * dirt


def mask_group():
    """Origin: water level, front = -Y."""
    mb = CityBuilder("FountainMask")
    mb.shade, mb.tint = CarvedShade(4), scaled(P.TRAVERTINE_CLEAN, 0.96)
    mb.box(-0.62, 0.62, -0.05, 0.55, -0.5, 0.12, STONE, skip="Yz")
    mb.box(-0.46, 0.46, 0.0, 0.55, 0.12, 1.42, STONE, skip="Yz")
    mb.frame = shift(0, -0.02, 0.74)
    mask(mb)
    mb.frame = shift(0, 0.02, 1.38)
    shell_crest(mb)
    for s in (-1, 1):
        mb.frame = stretch(s, 1, 1)
        spine = [(0.66, -0.56, 0.13), (0.72, -0.40, 0.20), (0.80, -0.16, 0.34), (0.86, 0.06, 0.60), (0.78, 0.10, 0.94), (0.60, 0.02, 1.20), (0.62, -0.10, 1.44), (0.80, -0.16, 1.58)]
        dolphin(mb, spine, [0.075, 0.155, 0.22, 0.20, 0.155, 0.115, 0.08, 0.055], samples=7, sides=21)
    mb.frame = Matrix.Identity(4)
    return mb.to_mesh(66)


def shell_crest(mb):
    flutes, columns = 9, 45
    for side in (False, True):
        rows = []
        for i in range(5):
            r = 0.10 + 0.32 * i / 4
            row = []
            for k in range(columns + 1):
                a = math.pi * k / columns
                wave = abs(math.sin(a * flutes))
                rr = r * (1 + 0.10 * wave * i / 4)
                row.append((rr * math.cos(a), (0.10 if side else -0.05 - 0.05 * wave - 0.10 * (i / 4) ** 2), rr * 0.95 * math.sin(a)))
            rows.append(row)
        mb.grid(rows, [0.6 * k / columns for k in range(columns + 1)], [0.08 * i for i in range(5)], STONE, flip=not side)


def corner_dolphin():
    """Barigioni's dolphins on the rock corners. Origin: rock corner at water level, front = -Y."""
    mb = CityBuilder("FountainDolphin")
    mb.shade, mb.tint = CarvedShade(8), P.TRAVERTINE_CLEAN
    spine = [(0, -0.62, 0.36), (0, -0.44, 0.46), (0.02, -0.16, 0.62), (0.10, 0.04, 0.98), (0.04, 0.02, 1.42), (-0.14, -0.06, 1.74), (-0.12, -0.22, 2.02), (0.06, -0.34, 2.16)]
    dolphin(mb, spine, [0.10, 0.21, 0.30, 0.28, 0.215, 0.155, 0.10, 0.07], samples=8, sides=24)
    return mb.to_mesh(50)


def coat_of_arms(mb):
    """Arms of Clement XI: shield with hills and star, scroll frame, crossed keys and tiara. Origin: shield centre, front = -Y."""
    mb.shade, mb.tint = CarvedShade(12), P.TRAVERTINE_CLEAN
    rows = []
    for i in range(7):
        t = i / 6
        rows.append([(0.40 * t * math.cos(a), -0.16 - 0.10 * (1 - t * t), 0.50 * t * math.sin(a) * (1 - 0.10 * math.cos(2 * a))) for a in (2 * math.pi * k / 28 for k in range(29))])
    mb.grid(rows[1:], [0.08 * k for k in range(29)], [0.08 * i for i in range(6)], STONE, flip=True)
    mb.polygon(rows[1][:-1], STONE)
    mb.box(-0.36, 0.36, -0.235, -0.12, 0.02, 0.10, STONE)
    for x, z in ((-0.13, -0.26), (0.0, -0.26), (0.13, -0.26), (-0.065, -0.13), (0.065, -0.13)):
        blob(mb, (x, -0.22, z), 0.075, (1, 0.8, 1))
    star = [((0.10 if k % 2 == 0 else 0.045) * math.sin(math.pi * k / 8), (0.10 if k % 2 == 0 else 0.045) * math.cos(math.pi * k / 8)) for k in range(16)]
    for p, q in zip(star, star[1:] + star[:1]):
        mb.face([(0, -0.31, 0.24), (q[0], -0.24, 0.24 + q[1]), (p[0], -0.24, 0.24 + p[1])], [(0, 0), p, q], STONE)
    frame = [(0.46 * math.cos(a) * (1 + 0.07 * math.cos(6 * a)), -0.15, 0.56 * math.sin(a) * (1 + 0.05 * math.cos(6 * a))) for a in (2 * math.pi * k / 36 for k in range(37))]
    tube(mb, frame, 0.062, STONE, 8, cap=False)
    for s in (-1, 1):
        for z, turns in ((0.42, 1), (-0.40, -1)):
            curl = [(s * (0.47 + (0.15 - 0.10 * t) * math.cos(turns * 5.2 * t)), -0.16 - 0.05 * t, z + (0.15 - 0.10 * t) * math.sin(turns * 5.2 * t)) for t in (k / 12 for k in range(13))]
            tube(mb, curl, [0.05 - 0.02 * k / 12 for k in range(13)], STONE, 6)
        tube(mb, [(-s * 0.55, -0.10, -0.42), (s * 0.58, -0.10, 0.78)], 0.032, STONE, 6)
        ring = [(s * 0.62 + 0.085 * math.cos(a), -0.10, 0.86 + 0.085 * math.sin(a)) for a in (2 * math.pi * k / 10 for k in range(11))]
        tube(mb, ring, 0.026, STONE, 6, cap=False)
    tiara = [(0.17, 0.56), (0.19, 0.60), (0.18, 0.66), (0.20, 0.70), (0.185, 0.78), (0.20, 0.82), (0.165, 0.92), (0.17, 0.96), (0.10, 1.05), (0.04, 1.10), (0.045, 1.14), (0.0, 1.19)]
    mb.lathe(tiara, STONE, segments=18, centre=(0, -0.14))


def build(ctx, facts):
    base = CityBuilder("FountainBasin")
    base.frame = shift(*CENTRE)
    steps(base)
    basin(base)
    base.to_object("Fountain")
    core = CityBuilder("FountainRock")
    rock(core)
    pedestal(core)
    for quarter in (0, 2):
        core.frame = shift(*CENTRE, PLATFORM + 2.62) @ turn(90 * quarter) @ shift(0, -1.14, 0) @ turn(-8, "X")
        coat_of_arms(core)
    core.to_object("Fountain", smooth_angle=42)
    shaft = CityBuilder("Obelisk")
    obelisk(shaft)
    finial(shaft)
    shaft.to_object("Fountain", smooth_angle=25)
    water = water_surface()
    water.to_object("Fountain")
    ctx.waters.append(water.name)
    groups, dolphins = mask_group(), corner_dolphin()
    for quarter in range(4):
        toward = turn(90 * quarter)
        base = shift(*CENTRE, WATER_Z) @ toward
        place(groups, base @ shift(0, -1.78, 0), "Fountain")
        place(dolphins, base @ turn(45) @ shift(0, -1.72, 0.15), "Fountain")
        add_jet(ctx, base @ shift(0, -1.78, 0), (0, -0.30, 0.43), 1.55, 0.25)
        for s in (-1, 1):
            add_jet(ctx, base @ shift(0, -1.78, 0), (s * 0.66, -0.60, 0.13), 1.2, 0.35)
        add_jet(ctx, base @ turn(45) @ shift(0, -1.72, 0.15), (0, -0.70, 0.34), 1.5, 0.5)


def add_jet(ctx, matrix, point, speed, lift):
    origin, direction = matrix @ Vector(point), (matrix.to_3x3() @ Vector((0, -1, lift))).normalized() * speed
    ctx.jets.append(dict(zip(("x", "y", "z", "vx", "vy", "vz"), (round(v, 3) for v in (*origin, *direction)))))
