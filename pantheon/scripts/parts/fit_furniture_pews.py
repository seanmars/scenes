"""Pews with kneelers and the backless benches of the singers.

Pew template: x along the bench, the sitter looks to +Y, back and kneeler on the -Y side, foot on z = 0.
"""

import math
import random

import numpy as np
from mathutils import Matrix, Vector

import kit
from parts import fit_kit
from parts import fit_furniture_kit as fk

UPRIGHT = Matrix(((0, -1, 0, 0), (1, 0, 0, 0), (0, 0, 1, 0), (0, 0, 0, 1)))
LYING = Matrix(((1, 0, 0, 0), (0, 0, 1, 0), (0, -1, 0, 0), (0, 0, 0, 1)))

WOOD = "wood_cherry"
CARVED, BARE = "leather_dark", "wood_oak"
SCREW = "bronze_dark"

PEW_LENGTH, CURVED_LENGTH = 2.0, 2.25
CURVE_R = 6.0
END_THICKNESS = 0.052
SEAT_Z = 0.405
SEAT_THICKNESS = 0.030
KNEELER_Z = 0.142

FOOT_FRONT = [(-0.385, 0.0), (0.335, 0.0), (0.335, 0.058), (0.328, 0.064)]
FRONT_CURVE = [(0.328, 0.064), (0.312, 0.120), (0.293, 0.195), (0.302, 0.262), (0.336, 0.318), (0.347, 0.360), (0.336, SEAT_Z)]
UPRIGHT_FRONT = [(0.065, SEAT_Z), (0.058, 0.455), (0.022, 0.640), (-0.020, 0.810), (-0.032, 0.850)]
CAP = [(-0.034, 0.868), (-0.046, 0.880), (-0.110, 0.886), (-0.170, 0.881), (-0.184, 0.870), (-0.186, 0.852), (-0.178, 0.838)]
BACK_CURVE = [(-0.166, 0.815), (-0.150, 0.740), (-0.132, 0.640), (-0.112, 0.520), (-0.099, 0.420), (-0.100, 0.330), (-0.125, 0.240), (-0.175, 0.172), (-0.245, KNEELER_Z)]
TOE = [(-0.376, KNEELER_Z), (-0.385, 0.133)]

RAIL = [(0.040, 0.832), (0.164, 0.832), (0.176, 0.838), (0.180, 0.850), (0.177, 0.862), (0.166, 0.872), (0.110, 0.879), (0.052, 0.873), (0.041, 0.864)]
APRON = [(0.128, 0.752), (0.150, 0.752), (0.158, 0.832), (0.136, 0.832)]
BOARD = [(0.084, 0.500), (0.106, 0.500), (0.158, 0.832), (0.136, 0.832)]
BOARD_LIP = [(0.076, 0.486), (0.116, 0.486), (0.119, 0.492), (0.119, 0.506), (0.115, 0.511), (0.078, 0.511)]
SEAT_RAIL = [(0.030, 0.338), (0.054, 0.338), (0.056, 0.341), (0.056, SEAT_Z), (0.030, SEAT_Z)]
KNEELER = [(0.238, KNEELER_Z), (0.388, KNEELER_Z), (0.394, 0.147), (0.394, 0.161), (0.387, 0.167), (0.315, 0.165), (0.243, 0.167), (0.236, 0.161), (0.236, 0.147)]


class Bench:
    """Straight or curved bench line. A station s runs from -length / 2 to length / 2 along the middle of the bench."""

    def __init__(self, length, radius=None):
        self.half, self.radius = length / 2, radius

    def frame(self, s, y=0.0):
        if not self.radius:
            return fit_kit.at(s, y)
        t = s / self.radius
        return fit_kit.at(0, self.radius) @ Matrix.Rotation(t, 4, "Z") @ fit_kit.at(0, y - self.radius)

    def line(self, s0, s1, steps):
        count = steps if self.radius else 1
        return [self.frame(s).translation for s in np.linspace(s0, s1, count + 1)]


def end_outline(cap=True):
    upright = fit_kit.curve(UPRIGHT_FRONT, 3)
    top = [*upright, *fit_kit.curve(CAP, 3)] if cap else [*upright[:-1], (-0.040, 0.838), (-0.160, 0.838)]
    return [*FOOT_FRONT[:-1], *fit_kit.curve(FRONT_CURVE, 5), *top, *fit_kit.curve(BACK_CURVE, 4), *TOE]


def rail_sweep(mb, bench, profile, s0, s1, shift_u=0.0, steps=12):
    path = bench.line(s0, s1, steps)
    first = len(mb.uvs)
    mb.sweep(profile + profile[:1], path, WOOD, cap=True)
    size = kit.SIZE_M.get(WOOD, 1.0)
    mb.uvs[first:] = [(u + shift_u, v + shift_u * 0.37 / size) for u, v in mb.uvs[first:]]


def seat(mb, bench, rng):
    """Plank between the uprights with ears that run over the bench ends."""
    inner, ear = bench.half - END_THICKNESS, bench.half + 0.016
    front, behind, notch = 0.394, -0.040, 0.066
    steps = 12 if bench.radius else 1

    def edge(s0, s1, y):
        return [tuple(bench.frame(s, y).translation.to_2d()) for s in np.linspace(s0, s1, steps + 1)]

    outline = edge(-inner, inner, behind) + edge(inner, inner, notch)[:1] + edge(ear, ear, notch)[:1]
    outline += edge(ear, -ear, front) + edge(-ear, -ear, notch)[:1] + edge(-inner, -inner, notch)[:1]
    with fit_kit.moved(mb, fit_kit.at(z=SEAT_Z) @ LYING):
        fk.slab(mb, outline, SEAT_THICKNESS, WOOD, bevel=0.008, steps=3, uv=(rng.uniform(0, 2), rng.uniform(0, 2)))


def emblem(mb):
    """Carved mark of the bench ends: cross over a triangle, below it a cross in a ring."""
    y, line = -0.0004, 0.0022
    ring = [(0.046 * math.cos(a), y, 0.200 + 0.046 * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 24, endpoint=False)]
    fk.rod(mb, ring, line, CARVED, sides=5, closed=True, squash=0.7)
    inner = [(0.024 * math.cos(a), y, 0.200 + 0.024 * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 16, endpoint=False)]
    fk.rod(mb, inner, line * 0.8, CARVED, sides=5, closed=True)
    strokes = [[(-0.040, 0.200), (0.040, 0.200)], [(0, 0.158), (0, 0.262)], [(-0.026, 0.262), (0.026, 0.262), (0, 0.306), (-0.026, 0.262)]]
    strokes += [[(0, 0.306), (0, 0.334)], [(-0.010, 0.324), (0.010, 0.324)], [(-0.030, 0.150), (0, 0.128), (0.030, 0.150)]]
    for stroke in strokes:
        fk.rod(mb, [(x, y, z) for x, z in stroke], line, CARVED, sides=5)


def screw(mb, y, z):
    fk.ellipsoid(mb, (y, 0.0, z), (0.0065, 0.0016, 0.0065), SCREW, segments=10, rings=4)


def bench_end(mb, rng, side):
    """Bench end cut from one plank; side = +1 or -1 tells where the outer face looks."""
    turn = UPRIGHT if side > 0 else UPRIGHT @ Matrix.Scale(-1, 4, (0, 1, 0))
    first, outline = len(mb.faces), end_outline()
    with fit_kit.moved(mb, turn):
        fk.slab(mb, outline, END_THICKNESS, WOOD, bevel=0.006, steps=3, grain=(0.10, 0, 0.995), uv=(rng.uniform(0, 3), rng.uniform(0, 3)))
        with fit_kit.moved(mb, fit_kit.at(0.135, -END_THICKNESS)):
            emblem(mb)
        for y, z in ((-0.045, 0.372), (0.20, 0.372), (-0.110, 0.845), (-0.300, 0.075)):
            with fit_kit.moved(mb, fit_kit.at(0, -END_THICKNESS)):
                screw(mb, y, z)
    if side < 0:
        for index in range(first, len(mb.faces)):
            mb.faces[index].reverse()
        reverse_corner_uvs(mb, first)


def reverse_corner_uvs(mb, first):
    start = sum(len(face) for face in mb.faces[:first])
    for face in mb.faces[first:]:
        count = len(face)
        mb.uvs[start:start + count] = mb.uvs[start:start + count][::-1]
        start += count


def middle_support(mb, bench, rng):
    with fit_kit.moved(mb, bench.frame(0) @ fit_kit.at(-0.021) @ UPRIGHT):
        fk.slab(mb, end_outline(cap=False), 0.042, WOOD, bevel=0.005, steps=2, grain=(0.10, 0, 0.995), uv=(rng.uniform(0, 3), rng.uniform(0, 3)))


def chips(mb, bench, rng):
    """Places where the varnish is knocked off: small bare spots along the edges of kneeler and seat."""
    spots = [(rng.choice((-0.255, -0.374)) + rng.uniform(-0.006, 0.006), 0.1672) for _ in range(15)]
    spots += [(0.376 + rng.uniform(-0.006, 0.004), SEAT_Z + SEAT_THICKNESS) for _ in range(6)]
    for y, z in spots:
        long, deep, count = rng.uniform(0.006, 0.028), rng.uniform(0.0025, 0.0065), rng.randint(6, 9)
        loop = [(long * math.cos(a) * rng.uniform(0.6, 1.1), deep * math.sin(a) * rng.uniform(0.6, 1.1), 0) for a in np.linspace(0, 2 * math.pi, count, endpoint=False)]
        s = rng.uniform(-0.92, 0.92) * (bench.half - 0.04)
        with fit_kit.moved(mb, fit_kit.at(z=z + 0.0008) @ bench.frame(s, y) @ fit_kit.at(turn=rng.uniform(-8, 8))):
            mb.face(loop, [(p[0], p[1]) for p in loop], BARE)


def pew(name, radius=None, closed_back=False):
    mb, rng = kit.MeshBuilder(name), random.Random(name)
    bench = Bench(CURVED_LENGTH if radius else PEW_LENGTH, radius)
    inner = bench.half - END_THICKNESS + 0.004
    for side in (-1, 1):
        with fit_kit.moved(mb, bench.frame(side * (bench.half - END_THICKNESS))):
            bench_end(mb, rng, side)
    if radius:
        middle_support(mb, bench, rng)
    seat(mb, bench, rng)
    rail_sweep(mb, bench, RAIL, -inner, inner, rng.random())
    rail_sweep(mb, bench, SEAT_RAIL, -inner, inner, rng.random())
    rail_sweep(mb, bench, KNEELER, -bench.half - 0.004, bench.half + 0.004, rng.random())
    if closed_back:
        rail_sweep(mb, bench, BOARD, -inner, inner, rng.random())
        rail_sweep(mb, bench, BOARD_LIP, -inner, inner, rng.random())
    else:
        rail_sweep(mb, bench, APRON, -inner, inner, rng.random())
    chips(mb, bench, rng)
    return fit_kit.finish(mb)


def leg_outline():
    right = [(0.128, 0.0), (0.138, 0.018), (0.122, 0.060), (0.094, 0.105), (0.088, 0.150), (0.106, 0.205), (0.126, 0.250), (0.118, 0.300), (0.110, 0.345), (0.132, 0.392)]
    arch = [(0.036, 0.0), (0.034, 0.040), (0.022, 0.092), (0.0, 0.110)]
    curve = fit_kit.curve(right, 4)
    slot = fit_kit.curve(arch, 4)
    return [*curve, *(curve * [-1, 1])[::-1], *(slot * [-1, 1]), *slot[::-1][1:]]


def leg_eye():
    right = [(0.0, 0.158), (0.030, 0.168), (0.040, 0.205), (0.022, 0.250), (0.014, 0.285), (0.0, 0.300)]
    curve = fit_kit.curve(right, 4)
    return [*curve, *((-x, z) for x, z in curve[::-1] if x > 1e-6)]


def backless_bench():
    mb, rng = kit.MeshBuilder("Fit_Bench"), random.Random(5)
    half, top = 0.675, 0.45
    fk.chamfered_box(mb, -half, half, -0.165, 0.165, top - 0.030, top, WOOD, bevel=0.009)
    fk.chamfered_box(mb, -half + 0.012, half - 0.012, -0.152, 0.152, top - 0.040, top - 0.029, WOOD, bevel=0.004, uv=(0.3, 0.1))
    for side in (-1, 1):
        fk.chamfered_box(mb, -half + 0.06, half - 0.06, side * 0.130 - 0.011, side * 0.130 + 0.011, top - 0.105, top - 0.039, WOOD, bevel=0.003, uv=(rng.random(), 0.4))
        with fit_kit.moved(mb, fit_kit.at(side * (half - 0.14) - 0.019) @ UPRIGHT):
            fk.slab(mb, leg_outline(), 0.038, WOOD, bevel=0.005, steps=2, grain=(0, 0, 1), holes=[leg_eye()], uv=(rng.random(), rng.random()))
    fk.chamfered_box(mb, -half + 0.14, half - 0.14, -0.012, 0.012, 0.118, 0.152, WOOD, bevel=0.003)
    return fit_kit.finish(mb)


def row_spots(row, rng):
    """Positions of the pews that stand end to end in one row; curved rows follow one common arc from the inner end outward."""
    middle = sum((Vector(entry["centre"]) for entry in row), Vector((0, 0))) / len(row)
    turned = sum(entry["turn_deg"] for entry in row) / len(row) + rng.uniform(-0.8, 0.8)
    curved = row[0]["block"] != "central"
    line, pitch = Bench(PEW_LENGTH, CURVE_R if curved else None), CURVED_LENGTH + 0.155 if curved else PEW_LENGTH + 0.046
    outward = math.copysign((pitch - PEW_LENGTH) * len(row) / 2, middle.x) if curved else 0.0
    place = fit_kit.at(middle.x, middle.y + rng.uniform(-0.035, 0.035), 0, turned) @ fit_kit.at(outward)
    for k, entry in enumerate(sorted(row, key=lambda e: e["centre"][0])):
        spot = place @ line.frame((k - (len(row) - 1) / 2) * pitch)
        yield spot.translation, math.degrees(spot.to_euler().z) + rng.uniform(-0.25, 0.25)


def place_pews(pews, benches):
    rng = random.Random(34)
    rows, variants, number = {}, {}, 0
    for entry in pews:
        rows.setdefault((entry["block"], entry["row"], entry["centre"][0] > 0), []).append(entry)
    last_row = {block: max(row for b, row, _ in rows if b == block) for block, _, _ in rows}
    for (block, row, _), entries in rows.items():
        curved, closed = block != "central", row == last_row[block]
        for spot, degrees in row_spots(entries, rng):
            number += 1
            key = (curved, closed, 1 if closed else number % 2 + 1)
            if key not in variants:
                shape, back = "Curved" if curved else "Straight", "Closed" if closed else "Open"
                variants[key] = pew(f"Fit_Pew_{shape}_{back}_{key[2]}", CURVE_R if curved else None, closed)
            fk.put(variants[key], spot.x, spot.y, 0.0, degrees, name=f"Fit_Pew_{number:02d}")
    bench = backless_bench()
    for number, entry in enumerate(benches, 1):
        x, y = entry["centre"]
        fk.put(bench, x, y, 0.0, entry["turn_deg"] + rng.uniform(-3, 3), name=f"Fit_Bench_{number}")
