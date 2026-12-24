"""Gilded bronze relief of the pediment: eagle on a thunderbolt inside an oak wreath with ribbons.

The clamp holes of the tympanum prove metal fittings; eagle and wreath are the usual hypothesis.
"""

import math
import random

import palette as P
from city_kit import CityBuilder, stretch
from fountain import catmull
from mathutils import Matrix, Vector

BRONZE = "bronze_patina"
PLANE_Y, CENTRE_Z = -48.50, 20.30
NEAREST, DEEPEST = 0.030, 0.118
SPAN = DEEPEST - NEAREST


class Relief:
    """Maps (x, z, depth 0..1) onto the tympanum. Depth 1 stands DEEPEST in front of the stone."""

    def __init__(self, mb):
        self.mb = mb

    def at(self, x, z, depth):
        return (x, PLANE_Y - NEAREST - SPAN * min(max(depth, 0.0), 1.0), CENTRE_Z + z)

    def leaf(self, root, heading, length, width, base, ridge, outline, bend=0.0):
        """Blade with a raised midrib. heading in degrees from +x, outline: half width factor along the blade."""
        rows, us = [], []
        count = len(outline) - 1
        angle = math.radians(heading)
        x, z = root
        for k, factor in enumerate(outline):
            t = k / count
            side = (-math.sin(angle), math.cos(angle))
            w = width / 2 * factor
            lift = base + ridge * math.sin(math.pi * (0.12 + 0.80 * t))
            rows.append([self.at(x - side[0] * w, z - side[1] * w, base - 0.10), self.at(x, z, lift), self.at(x + side[0] * w, z + side[1] * w, base - 0.10)])
            us.append(length * t)
            x += math.cos(angle) * length / count
            z += math.sin(angle) * length / count
            angle += math.radians(bend) / count
        self.mb.grid(rows, [0, width / 2, width], us, BRONZE, flip=True)

    def dome(self, cx, cz, rx, rz, base, height, spokes=18, rings=5, tilt=0.0):
        c, s = math.cos(math.radians(tilt)), math.sin(math.radians(tilt))
        rows = []
        for i in range(rings + 1):
            t = i / rings
            rows.append([self.at(cx + rx * t * math.cos(a) * c - rz * t * math.sin(a) * s, cz + rx * t * math.cos(a) * s + rz * t * math.sin(a) * c, base + height * math.sqrt(max(0.0, 1 - t * t))) for a in (2 * math.pi * k / spokes for k in range(spokes + 1))])
        self.mb.grid(rows, [0.1 * k for k in range(spokes + 1)], [0.1 * i for i in range(rings + 1)], BRONZE, flip=True)

    def roll(self, path, widths, base, height, across=6):
        """Half-round band along a planar path of (x, z)."""
        points = [Vector(p) for p in path]
        rows, run = [], [0.0]
        for i, p in enumerate(points):
            t = (points[min(i + 1, len(points) - 1)] - points[max(i - 1, 0)]).normalized()
            n = Vector((-t.y, t.x))
            rows.append([self.at(p.x + n.x * widths[i] * c, p.y + n.y * widths[i] * c, base + height * math.sqrt(max(0.0, 1 - c * c))) for c in (-1 + 2 * j / across for j in range(across + 1))])
            if i:
                run.append(run[-1] + (p - points[i - 1]).length)
        self.mb.grid(rows, [0.05 * j for j in range(across + 1)], run, BRONZE, flip=True)


OAK = [0.15, 0.55, 0.42, 0.95, 0.62, 1.0, 0.60, 0.80, 0.05]
QUILL = [0.70, 0.95, 1.0, 1.0, 0.92, 0.62, 0.05]
SCALE = [0.8, 1.0, 0.85, 0.1]
WREATH_R = 1.86


def wreath(relief, rng):
    ring = [(WREATH_R * math.sin(a), -WREATH_R * math.cos(a)) for a in (2 * math.pi * k / 48 for k in range(49))]
    relief.roll(ring, [0.17] * 49, 0.0, 0.30, 4)
    stations = 19
    for side in (-1, 1):
        for k in range(stations):
            t = (k + 0.35) / stations
            a = math.pi * t
            x, z = side * WREATH_R * math.sin(a), -WREATH_R * math.cos(a)
            along = math.degrees(math.atan2(math.sin(a), side * math.cos(a)))
            for spread, reach, depth in ((side * 34, 0.15, 0.24), (-side * 34, -0.15, 0.24), (0, 0.0, 0.36)):
                nx, nz = math.sin(a) * side, -math.cos(a)
                relief.leaf((x + nx * reach * 0.55, z + nz * reach * 0.55), along - spread + rng.uniform(-6, 6), 0.46, 0.22, depth, 0.22, OAK, rng.uniform(-10, 10))
            if k % 3 == 1:
                relief.dome(x + 0.10 * math.sin(a) * side, z - 0.10 * math.cos(a), 0.055, 0.075, 0.45, 0.25, 8, 3, along)
    relief.dome(0, WREATH_R, 0.17, 0.17, 0.35, 0.45, 14, 4)
    relief.dome(0, WREATH_R, 0.09, 0.09, 0.72, 0.24, 10, 3)


def ribbons(relief):
    relief.dome(0, -WREATH_R, 0.24, 0.17, 0.42, 0.42, 12, 4)
    for side in (-1, 1):
        for points, width in (
            ([(0.10, -1.88), (0.75, -1.98), (1.45, -1.72), (2.15, -1.98), (2.80, -1.72), (3.46, -1.92)], 0.135),
            ([(0.08, -1.95), (0.55, -2.28), (1.15, -2.22), (1.70, -2.55), (2.30, -2.42), (2.85, -2.66)], 0.115),
        ):
            path = [Vector((side * x, z, 0)) for x, z in points]
            curve = [(p.x, p.y) for p in catmull(path, 5)]
            count = len(curve)
            widths = [width * (0.55 + 0.45 * abs(math.cos(3.4 * math.pi * i / count))) for i in range(count)]
            widths[-1] = width * 1.25
            if side < 0:
                curve, widths = curve[::-1], widths[::-1]
            relief.roll(curve, widths, 0.06, 0.34, 4)


def wing(relief):
    """Right wing seen from the front; mirrored for the other side."""
    wrist, shoulder = (1.02, 0.74), (0.24, 0.30)
    for k in range(9):
        t = k / 8
        relief.leaf((wrist[0] + 0.06 - 0.10 * t, wrist[1] - 0.03 - 0.06 * t), 34 - 112 * t, 0.98 - 0.10 * t, 0.17, 0.34 + 0.025 * k, 0.13, QUILL, -14 + 8 * t)
    for k in range(8):
        t = (k + 0.4) / 8
        x, z = shoulder[0] + (wrist[0] - shoulder[0]) * (1 - t), shoulder[1] + (wrist[1] - shoulder[1]) * (1 - t)
        relief.leaf((x, z - 0.05), -80 - 14 * t, 0.86 - 0.20 * t, 0.155, 0.50 + 0.012 * k, 0.11, QUILL, -5)
    for row, (length, drop, depth) in enumerate(((0.44, 0.0, 0.64), (0.26, 0.05, 0.76))):
        for k in range(10):
            t = (k + 0.5 * (row % 2)) / 10
            x, z = shoulder[0] + (wrist[0] + 0.10 - shoulder[0]) * (1 - t), shoulder[1] + (wrist[1] - shoulder[1]) * (1 - t) + drop
            relief.leaf((x, z), -72 + 40 * (1 - t) ** 2, length, 0.13, depth, 0.08, QUILL)
    arm = [(p.x, p.y) for p in catmull([Vector((0.10, 0.26, 0)), Vector((0.42, 0.44, 0)), Vector((0.80, 0.72, 0)), Vector((1.08, 0.80, 0)), Vector((1.20, 0.68, 0))], 4)]
    relief.roll(arm, [0.13 - 0.04 * i / len(arm) for i in range(len(arm))], 0.72, 0.26, 6)


def eagle(relief):
    mirrored = relief.mb.frame @ stretch(-1, 1, 1)
    home = relief.mb.frame
    for frame in (home, mirrored):
        relief.mb.frame = frame
        wing(relief)
        relief.dome(0.19, -0.58, 0.17, 0.30, 0.50, 0.36, 12, 4, -10)
        for k in range(3):
            relief.leaf((0.20 + 0.05 * k, -0.62 - 0.06 * k), -84 + 10 * k, 0.26, 0.10, 0.62, 0.12, SCALE)
        leg = [(0.23, -0.82), (0.27, -0.98)]
        relief.roll(leg, [0.05, 0.045], 0.55, 0.30, 4)
        for spread in (-0.11, -0.03, 0.05, 0.12):
            relief.roll([(0.27, -0.97), (0.27 + spread, -1.08), (0.27 + spread * 1.15, -1.17)], [0.036, 0.034, 0.012], 0.62, 0.30, 4)
    relief.mb.frame = home
    for k in range(7):
        relief.leaf((0.028 * (k - 3), -0.62), -90 + 9.5 * (k - 3), 0.82 - 0.03 * abs(k - 3), 0.15, 0.22 + 0.03 * (3 - abs(k - 3)), 0.12, QUILL)
    relief.dome(0, -0.14, 0.33, 0.58, 0.44, 0.44, 20, 6)
    for row in range(7):
        count = 5 if row % 2 else 4
        for k in range(count):
            x = 0.115 * (k - (count - 1) / 2) * (1.0 - 0.05 * row)
            z = 0.34 - 0.13 * row
            bulge = 1 - (x / 0.34) ** 2 - ((z + 0.14) / 0.60) ** 2
            relief.leaf((x, z), -90, 0.19, 0.125, 0.52 + 0.36 * math.sqrt(max(bulge, 0.02)), 0.07, SCALE)
    neck = [(p.x, p.y) for p in catmull([Vector((0, 0.24, 0)), Vector((0.02, 0.46, 0)), Vector((-0.01, 0.66, 0)), Vector((-0.08, 0.80, 0))], 4)]
    relief.roll(neck, [0.21, 0.20, 0.19, 0.18, 0.175, 0.17, 0.165, 0.16, 0.155, 0.15, 0.14, 0.125, 0.10], 0.55, 0.36, 6)
    for k in range(9):
        relief.leaf((0.13 - 0.05 * (k % 3), 0.80 - 0.055 * k), -70 - 5 * (k % 3), 0.17, 0.09, 0.80, 0.08, SCALE)
    relief.dome(-0.08, 0.80, 0.155, 0.125, 0.60, 0.38, 14, 5, 8)
    relief.roll([(-0.18, 0.83), (-0.27, 0.815), (-0.325, 0.755), (-0.315, 0.69)], [0.075, 0.062, 0.036, 0.008], 0.62, 0.30, 5)
    relief.dome(-0.13, 0.845, 0.026, 0.024, 0.93, 0.07, 8, 2)
    bolt = [(-0.80 + 1.60 * k / 14, -1.10) for k in range(15)]
    relief.roll(bolt, [0.02 + 0.085 * math.sin(math.pi * k / 14) ** 0.8 * (1 + 0.25 * math.cos(math.pi * k)) for k in range(15)], 0.42, 0.34, 6)
    for side in (-1, 1):
        for tilt in (-24, 24):
            relief.leaf((side * 0.42, -1.10), (0 if side > 0 else 180) + tilt, 0.52, 0.09, 0.36, 0.20, QUILL)


def build():
    """Returns the builder of the whole relief."""
    mb = CityBuilder("PedimentEagle")
    mb.tint = (1.0, 0.92, 0.72)
    relief = Relief(mb)
    wreath(relief, random.Random(3))
    ribbons(relief)
    eagle(relief)
    return mb
