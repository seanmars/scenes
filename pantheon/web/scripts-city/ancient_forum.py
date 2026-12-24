"""Forecourt of the Pantheon about AD 126: porticoes on three sides, altar, statues. A reconstruction hypothesis."""

import math
import random

import ancient_order as A
import roofs as R
from ancient_order import BRONZE, LIME, POMPEIAN, STONE, STUCCO, TERRACOTTA, WHITE, WOOD_BROWN
from city_kit import CityBuilder, scaled, shift, srgb, stretch, tube, turn
from city_plan import GROUND, PITCH
from fountain import blob_on
from mathutils import Matrix, Vector, noise

LINE_X, NORTH_Y, SOUTH_Y = 26.0, -140.0, -48.9
DEPTH, WALL_T = 6.0, 0.6
FLOOR = GROUND + 0.36
COLUMN_H = 7.0
ENTAB_Z = FLOOR + COLUMN_H
EAVE_Z = ENTAB_Z + A.ENTABLATURE_H + 0.04
EAVE_OUT = 1.0
CEILING_Z = ENTAB_Z + 0.95
WALL_TOP = EAVE_Z + PITCH * (EAVE_OUT + DEPTH) + 0.45
FLANK_BAYS, NORTH_BAYS = 26, 15
FIRST_Y = -51.0
GATE_HALF, GATE_H = 1.95, 5.2
PORCH_CLEAR_X = 20.35


def flank_stations():
    return [FIRST_Y + (NORTH_Y - FIRST_Y) * k / FLANK_BAYS for k in range(FLANK_BAYS + 1)]


def north_stations():
    return [LINE_X - 2 * LINE_X * k / NORTH_BAYS for k in range(NORTH_BAYS + 1)]


def path_at(z, step=5.0):
    """The colonnade line, west flank first, so that out points into the court."""
    corners = [(LINE_X, SOUTH_Y), (LINE_X, NORTH_Y), (-LINE_X, NORTH_Y), (-LINE_X, SOUTH_Y)]
    points = [corners[0]]
    for a, b in zip(corners, corners[1:]):
        count = round(math.dist(a, b) / step)
        points += [(a[0] + (b[0] - a[0]) * k / count, a[1] + (b[1] - a[1]) * k / count) for k in range(1, count + 1)]
    return [(x, y, z) for x, y in points]


class Marble:
    """Slight tone from block to block and rain marks."""

    def __init__(self, seed=0.0, strength=1.0):
        self.seed, self.strength = seed, strength

    def __call__(self, p):
        n = noise.fractal(Vector((p.x * 0.45 + self.seed, p.y * 0.45, p.z * 0.9)), 0.9, 2.1, 3)
        dirt = min(max(0.09 + 0.16 * n, 0.0), 0.4) * self.strength
        return 1 - 0.85 * dirt, 1 - 0.92 * dirt, 1 - dirt


def stylobate(mb):
    mb.shade, mb.tint = Marble(1), WHITE
    steps = [(1.30, GROUND), (1.30, GROUND + 0.165), (1.28, GROUND + 0.18), (0.96, GROUND + 0.18), (0.96, FLOOR - 0.015), (0.94, FLOOR), (-0.62, FLOOR)]
    mb.sweep([(o, z - GROUND) for o, z in steps], path_at(GROUND), STONE)
    mb.shade, mb.tint = Marble(5, 1.3), (0.86, 0.84, 0.80)
    mb.sweep([(-0.62, 0.0), (-1.9, 0.0), (-3.2, 0.0), (-4.5, 0.0), (-DEPTH, 0.0)], path_at(FLOOR, 2.5), "paving_portico")


def entablature(mb):
    mb.shade, mb.tint = Marble(9), WHITE
    mb.sweep(A.ENTABLATURE, path_at(ENTAB_Z), STONE)
    mb.shade, mb.tint = None, (0.96, 0.95, 0.93)
    d = A.DENTIL
    spans = [(Matrix.Translation((LINE_X, SOUTH_Y, ENTAB_Z)) @ turn(-90), SOUTH_Y - NORTH_Y - d["out"]), (Matrix.Translation((LINE_X, NORTH_Y, ENTAB_Z)) @ turn(180), 2 * LINE_X), (Matrix.Translation((-LINE_X, NORTH_Y, ENTAB_Z)) @ turn(90), SOUTH_Y - NORTH_Y)]
    home = mb.frame
    for frame, length in spans:
        mb.frame = frame
        count = round((length - 0.6) / 0.30)
        for k in range(count):
            x = 0.45 + (length - 0.9) * k / (count - 1)
            mb.box(x - 0.08, x + 0.08, -d["out"] - d["depth"], -d["out"], d["low"], d["high"], STONE, skip="YZ")
    mb.frame = home


def ceiling(mb):
    mb.shade, mb.tint = None, scaled(LIME, 0.80)
    mb.sweep([(-DEPTH, 0.0), (-0.36, 0.0)], path_at(CEILING_Z), STUCCO)
    mb.tint = WOOD_BROWN
    for side in (-1, 1):
        for y in flank_stations():
            a, b = sorted((side * (LINE_X + 0.36), side * (LINE_X + DEPTH)))
            mb.box(a, b, y - 0.16, y + 0.16, CEILING_Z - 0.32, CEILING_Z, STUCCO, skip="ZxX")
    for x in north_stations()[1:-1]:
        mb.box(x - 0.16, x + 0.16, NORTH_Y - DEPTH, NORTH_Y - 0.36, CEILING_Z - 0.32, CEILING_Z, STUCCO, skip="ZyY")


def tiled_roof(mb):
    rng = random.Random(61)
    mb.shade, mb.tint = R.TileShade(61), (1.0, 0.95, 0.86)
    x, y, run = LINE_X - EAVE_OUT, NORTH_Y + EAVE_OUT, EAVE_OUT + DEPTH
    south = SOUTH_Y + 0.40
    R.slope(mb, (x, south, EAVE_Z), (x, y, EAVE_Z), run, 0.0, -1.0, rng, 4)
    R.slope(mb, (x, y, EAVE_Z), (-x, y, EAVE_Z), run, -1.0, -1.0, rng, 4)
    R.slope(mb, (-x, y, EAVE_Z), (-x, south, EAVE_Z), run, -1.0, 0.0, rng, 4)
    antefixes(mb, x, y, south)


def antefixes(mb, x, y, south):
    """Palmette plates that hide the ends of the cover tiles."""
    mb.shade, mb.tint = None, srgb(226, 176, 140)
    lines = [(Matrix.Translation((x, south, EAVE_Z)) @ turn(-90), south - y), (Matrix.Translation((x, y, EAVE_Z)) @ turn(180), 2 * x), (Matrix.Translation((-x, y, EAVE_Z)) @ turn(90), south - y)]
    outline = [(-0.10, 0.0), (0.10, 0.0), (0.125, 0.10), (0.085, 0.18), (0.0, 0.25), (-0.085, 0.18), (-0.125, 0.10)]
    home = mb.frame
    for frame, length in lines:
        mb.frame = frame
        for k in range(int((length - R.COVER_PHASE) / R.COVER_PITCH) + 1):
            s = R.COVER_PHASE + k * R.COVER_PITCH
            mb.polygon([(s + px, -0.09, pz) for px, pz in outline], STUCCO)
            mb.polygon([(s + px, -0.075, pz) for px, pz in reversed(outline)], STUCCO)
    mb.frame = home


def wall_profile(low):
    top = WALL_TOP - low
    outer = -DEPTH - WALL_T
    return [(-DEPTH, max(top - 0.75, 0.0)), (-DEPTH, top - 0.20), (-DEPTH + 0.09, top - 0.17), (-DEPTH + 0.09, top - 0.02), (-DEPTH + 0.02, top), (outer - 0.02, top), (outer - 0.09, top - 0.02), (outer - 0.09, top - 0.17), (outer, top - 0.20)]


def rear_wall(mb):
    socle = 1.5

    def paint(p):
        streak = 0.5 + 0.5 * noise.noise(Vector((p.x * 0.7, p.y * 0.7, p.z * 0.08)))
        tone = 1 - 0.16 * streak - 0.10 * max(0.0, 1 - (p.z - GROUND) / 3.0)
        base = POMPEIAN if p.z < GROUND + socle + 0.001 else LIME
        return tuple(c * tone for c in base)

    mb.shade, mb.tint = paint, WHITE
    west = [p for p in path_at(GROUND) if p[0] > 0.1 and not (p[1] == NORTH_Y and p[0] < GATE_HALF + 0.4)] + [(GATE_HALF, NORTH_Y, GROUND)]
    east = [(-x, y, z) for x, y, z in reversed(west)]
    outer = -DEPTH - WALL_T
    full = wall_profile(GROUND) + [(outer, socle + 0.002), (outer, socle), (outer, 0.0)]
    for path in (west, east):
        mb.sweep(full, path, STUCCO)
    gate_z = FLOOR + GATE_H
    lintel = [(GATE_HALF, NORTH_Y, gate_z), (-GATE_HALF, NORTH_Y, gate_z)]
    mb.sweep(wall_profile(gate_z) + [(outer, 0.0), (-DEPTH, 0.0)], lintel, STUCCO)
    mb.shade, mb.tint = Marble(13), WHITE
    y0, y1 = NORTH_Y - DEPTH - WALL_T, NORTH_Y - DEPTH
    for side in (-1, 1):
        a, b = sorted((side * GATE_HALF, side * (GATE_HALF - 0.12)))
        mb.box(a, b, y0 - 0.02, y1 + 0.02, GROUND, gate_z, STONE)
        for y, facing in ((y1, 1), (y0, -1)):
            c, e = sorted((side * GATE_HALF, side * (GATE_HALF + 0.42)))
            f, g = sorted((y, y + 0.10 * facing))
            mb.box(c, e, f, g, FLOOR if facing > 0 else GROUND, gate_z + 0.42, STONE)
    for y, facing in ((y1, 1), (y0, -1)):
        f, g = sorted((y, y + 0.10 * facing))
        mb.box(-GATE_HALF, GATE_HALF, f, g, gate_z, gate_z + 0.42, STONE)
        f, g = sorted((y, y + 0.34 * facing))
        mb.box(-GATE_HALF - 0.6, GATE_HALF + 0.6, f, g, gate_z + 0.42, gate_z + 0.70, STONE)
    mb.box(-GATE_HALF, GATE_HALF, y0, y1, GROUND, FLOOR, STONE, skip="Yz")
    for k in range(2):
        mb.box(-GATE_HALF - 0.4, GATE_HALF + 0.4, y0 - 0.36 * (2 - k), y0, GROUND, GROUND + 0.18 * (k + 1), STONE, skip="zY")


def painted_wall(mb):
    """Inner face: red socle, white field, thin painted frames, marble pilasters behind every column."""
    flank = [SOUTH_Y] + flank_stations()
    west = [SOUTH_Y - y for y in flank] + [SOUTH_Y - NORTH_Y + DEPTH]
    north = [LINE_X + DEPTH - x for x in north_stations()]
    north = [0.0] + north + [2 * (LINE_X + DEPTH)]
    lines = [
        (Matrix.Translation((LINE_X + DEPTH, SOUTH_Y, FLOOR)) @ turn(-90), west, None),
        (Matrix.Translation((LINE_X + DEPTH, NORTH_Y - DEPTH, FLOOR)) @ turn(180), north, LINE_X + DEPTH),
        (Matrix.Translation((-LINE_X - DEPTH, NORTH_Y - DEPTH, FLOOR)) @ turn(90), [west[-1] - s for s in reversed(west)], None),
    ]
    home = mb.frame
    for frame, stations, gate in lines:
        mb.frame = frame
        for a, b in zip(stations, stations[1:]):
            if b - a < 0.3:
                continue
            is_gate = gate is not None and a < gate < b
            bay_panel(mb, a, b, is_gate)
        mb.shade, mb.tint = Marble(17), WHITE
        inner = [s for s in stations[1:-1]]
        for s in inner:
            pilaster(mb, s)
    mb.frame = home


FRAME_RED, FRAME_OCHRE = srgb(168, 62, 48), srgb(206, 150, 70)


def bay_panel(mb, a, b, is_gate):
    mb.shade = lambda p: (0.93 + 0.07 * noise.noise(Vector((p.x * 0.6, 3.0, p.z * 0.6))),) * 3
    height = CEILING_Z - FLOOR
    zs = [0.0, 1.30, 1.34, 1.90, 1.955, 5.40, 5.455, 6.30, height]
    wide = b - a > 2.2
    xs = [a, a + 0.62, a + 0.675, b - 0.675, b - 0.62, b] if wide else [a, b]
    if is_gate:
        middle = (a + b) / 2
        xs = [a, middle - GATE_HALF, middle + GATE_HALF, b]
        zs = sorted({*zs, GATE_H})
    for i, (za, zb) in enumerate(zip(zs, zs[1:])):
        for j, (xa, xb) in enumerate(zip(xs, xs[1:])):
            if xb - xa < 1e-3 or (is_gate and j == 1 and za < GATE_H - 1e-6):
                continue
            red = za < 1.29
            band = 1.29 < za < 1.33
            edge = wide and not is_gate and 1.89 < za < 5.45 and (j in (1, 3) or (za in (1.90, 5.40) and j == 2)) and 0 < j < 4
            mb.tint = POMPEIAN if red else FRAME_OCHRE if band else FRAME_RED if edge else LIME
            mb.face([(xa, 0, za), (xb, 0, za), (xb, 0, zb), (xa, 0, zb)], [(xa, za), (xb, za), (xb, zb), (xa, zb)], STUCCO)


def pilaster(mb, s):
    top = CEILING_Z - FLOOR - 0.32
    mb.box(s - 0.36, s + 0.36, -0.16, 0, 0, 0.42, STONE, skip="Yz")
    mb.box(s - 0.27, s + 0.27, -0.09, 0, 0.42, top - 0.72, STONE, skip="YzZ")
    rows = [[(s - 0.27, -0.09, top - 0.72), (s + 0.27, -0.09, top - 0.72)], [(s - 0.30, -0.13, top - 0.40), (s + 0.30, -0.13, top - 0.40)], [(s - 0.40, -0.22, top - 0.10), (s + 0.40, -0.22, top - 0.10)]]
    mb.grid(rows, [0, 0.6], [0, 0.3, 0.6], STONE)
    for side in (-1, 1):
        ring = [(s + side * 0.27, 0, top - 0.72), (s + side * 0.27, -0.09, top - 0.72), (s + side * 0.30, -0.13, top - 0.40), (s + side * 0.40, -0.22, top - 0.10), (s + side * 0.40, 0, top - 0.10)]
        mb.polygon(ring, STONE, flip=side > 0)
    mb.box(s - 0.42, s + 0.42, -0.25, 0, top - 0.10, top, STONE, skip="Y")


def cross_walls(mb):
    """Closing walls between the porticoes and the flanks of the temple porch, clear of the building."""
    y0, y1 = SOUTH_Y, SOUTH_Y + 0.6
    low = EAVE_Z + 0.18
    for side in (-1, 1):
        xs = (PORCH_CLEAR_X, LINE_X - EAVE_OUT + 0.35, LINE_X + DEPTH - 0.05, LINE_X + DEPTH + WALL_T)
        ridge = EAVE_Z + PITCH * (xs[2] - LINE_X + EAVE_OUT)
        outline = [(xs[0], GROUND), (xs[3], GROUND), (xs[3], WALL_TOP), (xs[2], WALL_TOP), (xs[2], ridge + 0.12), (xs[1], low), (xs[0], low)]
        mb.shade, mb.tint = None, scaled(LIME, 0.93)
        door = [(21.6, GROUND), (23.3, GROUND), (23.3, 2.95), (21.6, 2.95)]
        upper = [(xs[0], GROUND + 1.6), (xs[3], GROUND + 1.6), *outline[2:]]
        for y, back in ((y0, side < 0), (y1, side > 0)):
            mb.tint = scaled(LIME, 0.93)
            notch = [(side * x, y, z) for x, z in [(xs[0], GROUND + 1.6), (21.6, GROUND + 1.6), (21.6, 2.95), (23.3, 2.95), (23.3, GROUND + 1.6), *upper[1:]]]
            mb.polygon(notch, STUCCO, x_dir=(1, 0, 0), flip=back)
            mb.tint = POMPEIAN
            for a, b in ((xs[0], 21.6), (23.3, xs[3])):
                mb.polygon([(side * x, y, z) for x, z in ((a, GROUND), (b, GROUND), (b, GROUND + 1.6), (a, GROUND + 1.6))], STUCCO, x_dir=(1, 0, 0), flip=back)
        socle = GROUND + 1.6
        rim = [outline[0], outline[1], (xs[3], socle), *outline[2:], (xs[0], socle)]
        for p, q in zip(rim, rim[1:] + rim[:1]):
            mb.tint = POMPEIAN if max(p[1], q[1]) <= socle + 1e-6 else scaled(LIME, 0.93)
            quad = [(side * p[0], y0, p[1]), (side * q[0], y0, q[1]), (side * q[0], y1, q[1]), (side * p[0], y1, p[1])]
            mb.face(quad, [(0, 0), (1, 0), (1, 0.6), (0, 0.6)], STUCCO, flip=side > 0)
        mb.shade, mb.tint = Marble(23), WHITE
        a, b = sorted((side * (xs[0] - 0.0), side * xs[1]))
        mb.box(a, b, y0 - 0.10, y1 + 0.08, low - 0.02, low + 0.16, STONE)
        mb.sweep([(0, 0), (0.05, 0.02), (0.05, 0.42), (0.10, 0.48), (0.10, 0.84), (0.22, 0.92), (0.22, 1.02), (0, 1.08)], [(a, y0, ENTAB_Z), (b, y0, ENTAB_Z)], STONE, cap=True)
        frame = [(side * 21.6, y0, GROUND), (side * 21.6, y0, 2.95), (side * 23.3, y0, 2.95), (side * 23.3, y0, GROUND)]
        frame = frame if side > 0 else frame[::-1]
        mb.sweep([(0, 0), (0.06, 0), (0.06, 0.26), (0, 0.26)], frame, STONE, outward=(0, -1, 0))
        mb.tint = (0.75, 0.72, 0.68)
        a, b = sorted((side * 21.6, side * 23.3))
        mb.box(a, b, y0 + 0.18, y0 + 0.30, GROUND, 2.95, BRONZE, skip="xXzZ")
        mb.tint = LIME
        for x, z0, x1, z1 in ((a, GROUND, a, 2.95), (b, 2.95, b, GROUND), (a, 2.95, b, 2.95)):
            mb.face([(x, y0, z0), (x, y1, z0), (x1, y1, z1), (x1, y0, z1)], [(0, 0), (0.6, 0), (0.6, 3), (0, 3)], STUCCO)


def altar(mb):
    """Low marble altar on a stepped platform in the axis."""
    home = mb.frame
    mb.frame = home @ shift(0, -98.0, GROUND)
    mb.shade, mb.tint = Marble(31), WHITE
    for k in range(4):
        half_x, half_y = 4.6 - 0.38 * k, 3.6 - 0.38 * k
        path = [(half_x, -half_y, 0.2 * k), (half_x, half_y, 0.2 * k), (-half_x, half_y, 0.2 * k), (-half_x, -half_y, 0.2 * k)]
        mb.sweep([(0.0, 0.0), (0.0, 0.17), (-0.015, 0.20), (-0.40, 0.20)], path, STONE, closed=True)
    top = 0.8
    mb.polygon([(-3.1, -2.1, top), (3.1, -2.1, top), (3.1, 2.1, top), (-3.1, 2.1, top)], STONE)
    hx, hy = 1.95, 1.05
    path = [(hx, -hy, top), (hx, hy, top), (-hx, hy, top), (-hx, -hy, top)]
    profile = [(0.26, 0), (0.26, 0.16), (0.20, 0.20), (0.12, 0.23), (0.10, 0.30), (0.02, 0.36), (0.0, 0.40), (0.0, 1.22), (0.05, 1.25), (0.06, 1.31), (0.16, 1.37), (0.20, 1.40), (0.20, 1.48), (0.10, 1.52), (0, 1.52)]
    mb.sweep(profile, path, STONE, closed=True)
    mb.polygon([(-hx, -hy, top + 1.52), (hx, -hy, top + 1.52), (hx, hy, top + 1.52), (-hx, hy, top + 1.52)], STONE)
    for side in (-1, 1):
        x = side * (hx - 0.22)
        tube(mb, [(x, -hy - 0.05, top + 1.72), (x, -hy + 0.45, top + 1.72), (x, 0, top + 1.70), (x, hy - 0.45, top + 1.72), (x, hy + 0.05, top + 1.72)], [0.24, 0.21, 0.13, 0.21, 0.24], STONE, 14)
        for y in (-hy - 0.05, hy + 0.05):
            blob_on(mb, (x, y, top + 1.72), 0.10, (1, 0.5, 1), STONE, 8, 5)
    mb.shade, mb.tint = None, scaled(WHITE, 0.35)
    mb.box(-hx + 0.7, hx - 0.7, -0.55, 0.55, top + 1.52, top + 1.56, STONE, skip="z")
    mb.shade, mb.tint = Marble(37), WHITE
    altar_frame = mb.frame
    for quarter, half, reach, count in ((0, hx, hy, 3), (90, hy, hx, 2), (180, hx, hy, 3), (270, hy, hx, 2)):
        mb.frame = altar_frame @ turn(quarter) @ shift(0, -reach, top)
        for k in range(count):
            garland(mb, -half + 0.12 + (2 * half - 0.24) * k / count, -half + 0.12 + (2 * half - 0.24) * (k + 1) / count, 1.10)
    mb.frame = home


def garland(mb, x0, x1, z):
    """Fruit swag between two ox skulls."""
    points = [(x0 + (x1 - x0) * k / 10, -0.05, z - 0.42 * math.sin(math.pi * k / 10) ** 0.85) for k in range(11)]
    tube(mb, points, [0.035 + 0.05 * math.sin(math.pi * k / 10) for k in range(11)], STONE, 7)
    rng = random.Random(int(x0 * 100))
    for x, y, h in points[2:-2]:
        blob_on(mb, (x + rng.uniform(-0.02, 0.02), y - 0.055, h + rng.uniform(-0.02, 0.03)), rng.uniform(0.035, 0.05), (1, 1, 1), STONE, 6, 4)
    for x in (x0, x1):
        blob_on(mb, (x, -0.05, z + 0.02), 0.075, (0.8, 0.7, 1.15), STONE, 8, 6)
        for s in (-1, 1):
            tube(mb, [(x + s * 0.04, -0.06, z + 0.06), (x + s * 0.11, -0.07, z + 0.09), (x + s * 0.13, -0.07, z + 0.16)], [0.022, 0.018, 0.006], STONE, 5)
    middle = (x0 + x1) / 2
    ring = [(middle + 0.13 * math.cos(a), -0.02, z + 0.02 + 0.13 * math.sin(a)) for a in (2 * math.pi * k / 14 for k in range(15))]
    tube(mb, ring, 0.028, STONE, 5, cap=False)
    blob_on(mb, (middle, -0.03, z + 0.02), 0.075, (1, 0.5, 1), STONE, 10, 5)


def build(ctx):
    mb = CityBuilder("Forecourt")
    stylobate(mb)
    entablature(mb)
    ceiling(mb)
    rear_wall(mb)
    painted_wall(mb)
    cross_walls(mb)
    altar(mb)
    roof = CityBuilder("ForecourtRoof")
    tiled_roof(roof)
    for y in flank_stations():
        for side in (-1, 1):
            if y > NORTH_Y + 0.1:
                ctx.put("ancient_column", shift(side * LINE_X, y, FLOOR), "Forecourt")
    for x in north_stations():
        ctx.put("ancient_column", shift(x, NORTH_Y, FLOOR), "Forecourt")
    statues(ctx, mb)
    mb.to_object("Forecourt", smooth_angle=38)
    roof.to_object("Forecourt", weld=0)


def statues(ctx, mb):
    mb.shade, mb.tint = Marble(41), WHITE
    ys = flank_stations()
    size = stretch(1.14, 1.14, 1.14)
    order = 0
    for side in (-1, 1):
        for k in (2, 6, 10, 14, 18, 22):
            y = (ys[k] + ys[k + 1]) / 2
            top = A.statue_base(mb, side * LINE_X, y, FLOOR, 0.36, 1.15)
            kind = ("statue_toga", "statue_matron")[order % 2]
            ctx.put(kind, shift(side * LINE_X, y, top) @ turn(90 * side * -1) @ size, "Forecourt")
            order += 1
    xs = north_stations()
    for k in (2, 5, 9, 12):
        x = (xs[k] + xs[k + 1]) / 2
        top = A.statue_base(mb, x, NORTH_Y, FLOOR, 0.36, 1.15)
        ctx.put(("statue_matron", "statue_toga")[order % 2], shift(x, NORTH_Y, top) @ turn(180) @ size, "Forecourt")
        order += 1
    for side in (-1, 1):
        top = A.statue_base(mb, side * 22.4, -53.4, GROUND, 0.78, 1.95)
        ctx.put("statue_bronze", shift(side * 22.4, -53.4, top) @ turn(-12 * side) @ stretch(1.62, 1.62, 1.62), "Forecourt")
