"""Altar and statues in front of the Pantheon about AD 126. A reconstruction hypothesis."""

import math
import random

from fountain import blob_on
from mathutils import Vector, noise
from site_plan import GROUND
from tint_kit import TintBuilder, scaled, shift, stretch, tube, turn

STONE = "marble_weathered"
WHITE = (1.0, 1.0, 1.0)
ROW_X, ROW_Y = 24.0, (-74.5, -82.0, -89.5, -97.0, -104.5)


class Marble:
    """Slight tone from block to block and rain marks."""

    def __init__(self, seed=0.0, strength=1.0):
        self.seed, self.strength = seed, strength

    def __call__(self, p):
        n = noise.fractal(Vector((p.x * 0.45 + self.seed, p.y * 0.45, p.z * 0.9)), 0.9, 2.1, 3)
        dirt = min(max(0.09 + 0.16 * n, 0.0), 0.4) * self.strength
        return 1 - 0.85 * dirt, 1 - 0.92 * dirt, 1 - dirt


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


def statue_base(mb, x, y, half, height):
    """Moulded pedestal. Returns the height of its top."""
    home = mb.frame
    mb.frame = home @ shift(x, y, GROUND)
    path = [(half, -half, 0), (half, half, 0), (-half, half, 0), (-half, -half, 0)]
    profile = [(0.14, 0), (0.14, 0.12), (0.08, 0.17), (0.02, 0.21), (0, 0.24), (0, height - 0.20), (0.04, height - 0.17), (0.10, height - 0.10), (0.10, height - 0.02), (0.0, height)]
    mb.sweep(profile, path, STONE, closed=True)
    mb.polygon([(-half, -half, height), (half, -half, height), (half, half, height), (-half, half, height)], STONE)
    mb.frame = home
    return GROUND + height


def statues(ctx, mb):
    """Two rows of togate figures and matrons along the court, two larger bronzes beside the steps."""
    mb.shade, mb.tint = Marble(41), WHITE
    for side in (-1, 1):
        for k, y in enumerate(ROW_Y):
            top = statue_base(mb, side * ROW_X, y, 0.42, 1.45)
            kind = ("statue_toga", "statue_matron")[(k + (side > 0)) % 2]
            ctx.put(kind, shift(side * ROW_X, y, top) @ turn(-90 * side) @ stretch(1.14, 1.14, 1.14), "Forecourt")
        top = statue_base(mb, side * 22.4, -53.4, 0.78, 1.95)
        ctx.put("statue_bronze", shift(side * 22.4, -53.4, top) @ turn(-12 * side) @ stretch(1.62, 1.62, 1.62), "Forecourt")


def build(ctx):
    mb = TintBuilder("Forecourt")
    altar(mb)
    statues(ctx, mb)
    mb.to_object("Forecourt", smooth_angle=38)
