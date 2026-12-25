"""Exedra 225: the two marble coats of arms beside the altar and the confessional in the right rear corner."""

import math

import numpy as np

import kit
import orders
from parts import fit_kit
from parts import fit_ornament as ornament
from parts import fit_south_kit as tools

AZIMUTH = 225.0
WALNUT, WORN_MARBLE = "wood_walnut", "marble_weathered"
ARMS_W, ARMS_H, ARMS_D = 0.43, 0.54, 0.064
ARMS_X, ARMS_Z = 1.585, 0.735
CARVING_GAIN = 1.3
Z_PLATFORM = 0.15


class Carving:
    """Height field in millimetres on a grid of (x, z) in metres, built from rounded strokes and domes."""

    def __init__(self, width, height, spacing):
        self.x, self.z = np.meshgrid(np.arange(-width / 2, width / 2 + 1e-6, spacing), np.arange(0, height + 1e-6, spacing))
        self.mm = np.zeros_like(self.x)

    def distance(self, path):
        path = np.asarray(path, float)
        best = np.full_like(self.x, 9.0)
        for a, b in zip(path, path[1:]):
            d = b - a
            t = np.clip(((self.x - a[0]) * d[0] + (self.z - a[1]) * d[1]) / max(d @ d, 1e-12), 0, 1)
            best = np.minimum(best, np.hypot(self.x - a[0] - t * d[0], self.z - a[1] - t * d[1]))
        return best

    def round_section(self, path, width):
        return np.sqrt(np.clip(1 - (self.distance(path) / (width / 2)) ** 2, 0, 1))

    def stroke(self, path, width, height, base=0.0):
        section = self.round_section(path, width)
        self.mm = np.maximum(self.mm, np.where(section > 0, base + height * section, 0))

    def groove(self, path, width, depth):
        self.mm -= depth * self.round_section(path, width)

    def leaf(self, path, width, height):
        """Curled leaf with a mid rib and four notches along each side."""
        count = len(path) - 1
        for k in range(count):
            t = (k + 0.6) / count
            swell = math.sin(math.pi * min(0.18 + 0.86 * t, 1.0)) ** 0.7
            notch = 1 - 0.34 * abs(math.cos(4 * math.pi * t)) ** 3
            self.stroke(path[k : k + 2], width * max(swell, 0.12) * notch, height * (0.45 + 0.55 * swell), 0.6)
        self.groove(path[:-2], 0.006, 2.2)

    def inside(self, outline):
        result = np.zeros_like(self.x, bool)
        for a, b in zip(outline, np.roll(outline, -1, axis=0)):
            if a[1] != b[1]:
                crossing = a[0] + (self.z - a[1]) * (b[0] - a[0]) / (b[1] - a[1])
                result ^= ((a[1] > self.z) != (b[1] > self.z)) & (self.x < crossing)
        return result

    def dome(self, outline, height, edge):
        outline = np.asarray(outline, float)
        depth = self.distance(np.vstack([outline, outline[:1]])) * self.inside(outline)
        self.mm = np.maximum(self.mm, height * (1 - (1 - np.clip(depth / edge, 0, 1)) ** 2))


def carve_shield(f):
    half = fit_kit.curve([(0, 0.070), (0.048, 0.098), (0.082, 0.160), (0.092, 0.230), (0.080, 0.300), (0.050, 0.338), (0, 0.348)], 8)
    shield = np.vstack([half, (half * [-1, 1])[-2:0:-1]])
    f.dome(shield, 9.0, 0.045)
    f.stroke(np.vstack([shield, shield[:1]]), 0.013, 5.0, 6.0)
    f.stroke([(-0.066, 0.300), (0.066, 0.300)], 0.007, 3.0, 9.0)
    for x in (-0.048, -0.016, 0.016, 0.048):
        f.stroke([(x, 0.300), (x, 0.284)], 0.009, 3.0, 9.0)
    for x in (-0.034, 0.0, 0.034):
        f.stroke([(x, 0.272), (x, 0.252)], 0.006, 3.0, 9.0)
        f.stroke([(x - 0.010, 0.260), (x, 0.264), (x + 0.010, 0.260)], 0.005, 3.0, 9.0)
    for shift in (-0.013, 0.013):
        f.stroke([(-0.074, 0.225 + shift), (0.066, 0.150 + shift)], 0.006, 3.0, 9.0)


def carve_strapwork(f, side):
    flip = np.array([side, 1])
    frame = fit_kit.curve([(0.0, 0.362), (0.040, 0.372), (0.080, 0.352), (0.108, 0.300), (0.116, 0.235), (0.108, 0.180)], 8)
    f.stroke(frame * flip, 0.020, 8.0, 3.0)
    foot = fit_kit.curve([(0.108, 0.180), (0.124, 0.168), (0.106, 0.140), (0.088, 0.100), (0.072, 0.052), (0.040, 0.040), (0.026, 0.062), (0.044, 0.074)], 7)
    f.stroke(foot * flip, 0.015, 8.0, 2.0)
    f.stroke(fit_kit.spiral((0.066, 0.384), 0.004, 0.020, 200, -1.2, 20) * flip, 0.010, 9.0, 3.0)
    leaves = [((0.040, 0.455), (0.090, 0.505), (0.165, 0.500), 0.044), ((0.048, 0.430), (0.110, 0.450), (0.186, 0.455), 0.046)]
    leaves += [((0.052, 0.408), (0.110, 0.408), (0.178, 0.396), 0.038), ((0.112, 0.385), (0.150, 0.365), (0.168, 0.322), 0.032)]
    for start, bend, end, width in leaves:
        f.leaf(fit_kit.curve([start, bend, end], 8) * flip, width, 9.0)


def carve_helmet(f):
    f.dome(fit_kit.curve([(-0.030, 0.392), (0.034, 0.392), (0.046, 0.430), (0.036, 0.474), (0.0, 0.492), (-0.040, 0.474), (-0.052, 0.430), (-0.030, 0.392)], 6)[:-1], 19.0, 0.035)
    f.stroke([(-0.004, 0.462), (0.004, 0.425), (0.004, 0.404)], 0.008, 4.0, 15.0)
    for z in (0.422, 0.436, 0.450):
        f.groove([(0.010, z), (0.042, z - 0.004)], 0.0075, 7.0)
    f.stroke([(-0.034, 0.394), (0.040, 0.394)], 0.014, 6.0, 10.0)
    f.stroke(fit_kit.curve([(-0.046, 0.452), (-0.024, 0.486), (0.004, 0.500), (0.030, 0.490)], 6), 0.009, 4.0, 11.0)


def relief(mb, heights, width, height, mat):
    """Height field heights[row from the bottom][column] in metres, centred on x = 0, standing on z = 0."""
    rows, columns = heights.shape
    xs, zs = np.linspace(-width / 2, width / 2, columns), np.linspace(0, height, rows)
    mb.grid([[(x, -heights[i, j], z) for j, x in enumerate(xs)] for i, z in enumerate(zs)], xs, zs, mat)


def coats_of_arms():
    f = Carving(ARMS_W, ARMS_H, 0.0041)
    carve_shield(f)
    for side in (-1, 1):
        carve_strapwork(f, side)
    carve_helmet(f)
    worn = np.random.default_rng(5).standard_normal(f.mm.shape) * 0.12
    mb = kit.MeshBuilder("Fit_Crucifix_Arms")
    relief(mb, (f.mm * CARVING_GAIN + worn) / 1000 + ARMS_D, ARMS_W, ARMS_H, WORN_MARBLE)
    mb.box(-ARMS_W / 2, ARMS_W / 2, -ARMS_D, 0.0, 0.0, ARMS_H, WORN_MARBLE, skip="yY")
    mesh = mb.to_mesh(60)
    for side, name in ((-1, "left"), (1, "right")):
        x = side * ARMS_X
        y = math.sqrt(tools.BACK_R**2 - x * x) + 0.004
        tools.put(mesh, AZIMUTH, (x, y), ARMS_Z, (-x, -y), name=f"Fit_Crucifix_Arms_{name}")


HALF, DEPTH = 0.45, 0.74
Z_BOTTOM, Z_SHELF, Z_TOP = 0.115, 0.86, 1.50


def open_seat(mb):
    """Dark lower half: back board, seat, kneeling step and two armrests between the side walls."""
    w, inner = HALF, HALF - 0.045
    mb.wall(kit.plane_map((0, -0.03, 0)), -inner, inner, Z_BOTTOM, Z_SHELF, WALNUT, dx=5)
    fit_kit.block(mb, -inner, inner, -0.46, -0.03, 0.40, 0.44, WALNUT, 0.005)
    fit_kit.block(mb, -inner, inner, -0.44, -0.41, Z_BOTTOM, 0.40, WALNUT, 0.004)
    arm = fit_kit.curve([(0.03, 0.62), (0.16, 0.63), (0.30, 0.60), (0.42, 0.62), (0.52, 0.60)], 6)
    section = [(-0.03, -0.016), (0.03, -0.016), (0.03, 0.014), (-0.03, 0.014)]
    for side in (-1, 1):
        ornament.skin(mb, [[(side * (w - 0.075) + a, -out, up + b) for a, b in section] for out, up in arm], WALNUT, caps=True)


def side_wall(mb, side):
    x0, x1 = sorted((side * HALF, side * (HALF - 0.045)))
    fit_kit.block(mb, x0, x1, -DEPTH, 0.0, Z_BOTTOM, Z_TOP, WALNUT, 0.004, grain="z")
    with fit_kit.moved(mb, fit_kit.at(x=side * HALF, turn=90 * side)):
        a, b = (0.09, DEPTH - 0.09) if side < 0 else (0.09 - DEPTH, -0.09)
        bead = [(0.0, 0.0), (0.010, 0.0), (0.013, 0.012), (0.004, 0.020), (0.0, 0.026)]
        fit_kit.rail(mb, fit_kit.rectangle(a, b, Z_SHELF + 0.10, Z_TOP - 0.08), bead, WALNUT)
        fit_kit.pillow(mb, a + 0.030, b - 0.030, Z_SHELF + 0.130, Z_TOP - 0.110, 0.001, 0.010, 0.030, WALNUT)


def upper_front(mb):
    w, z0, z1 = HALF, Z_SHELF + 0.014, Z_TOP
    x, low, high = w - 0.10, z0 + 0.075, z1 - 0.075
    for a, b, c, d, grain in ((-w, -x, z0, z1, "z"), (x, w, z0, z1, "z"), (-x, x, z0, low, "x"), (-x, x, high, z1, "x")):
        fit_kit.block(mb, a, b, -DEPTH - 0.012, -DEPTH + 0.02, c, d, WALNUT, 0.003, grain=grain)
    with fit_kit.moved(mb, fit_kit.at(y=-DEPTH + 0.012)):
        bead = [(0.024, 0.0), (0.030, 0.004), (0.026, 0.016), (0.012, 0.024), (0.0, 0.032)]
        fit_kit.rail(mb, fit_kit.rectangle(-x, x, low, high), bead, WALNUT)
        mb.wall(kit.plane_map((0, 0, 0)), -x, x, low, high, WALNUT, dx=5)
        fit_kit.pillow(mb, -x + 0.045, x - 0.045, low + 0.045, high - 0.045, 0.002, 0.020, 0.060, WALNUT)


def carved_pediment(mb):
    w, d = HALF, DEPTH
    cornice = [(0.0, 0.0), (0.012, 0.0), (0.012, 0.012), *orders.cyma_recta((0.014, 0.012), (0.050, 0.052), 8), (0.056, 0.052), (0.056, 0.068), (0.0, 0.070)]
    corners = [(-w, 0.0, Z_TOP), (-w, -d, Z_TOP), (w, -d, Z_TOP), (w, 0.0, Z_TOP)]
    mb.sweep(cornice, corners, WALNUT)
    mb.polygon([(x, y, z + 0.070) for x, y, z in corners], WALNUT, x_dir=(1, 0, 0))
    half = fit_kit.curve([(w - 0.02, 0.0), (0.36, 0.020), (0.30, 0.055), (0.20, 0.070), (0.10, 0.082), (0.045, 0.100), (0.0, 0.106)], 5)
    with fit_kit.moved(mb, fit_kit.at(y=-d, z=Z_TOP + 0.070)):
        fit_kit.plate(mb, np.vstack([half, (half * [-1, 1])[-2::-1]]), -0.020, 0.020, WALNUT, 0.004, back=True)
        ornament.ball(mb, (0, 0, 0.122), 0.026, WALNUT, 8, 16)
        with fit_kit.moved(mb, fit_kit.at(y=-0.020, z=0.054)):
            ornament.shell(mb, 0.046, 0.016, WALNUT, 7)
        with fit_kit.moved(mb, fit_kit.at(y=-0.019)):
            for side in (-1, 1):
                leaf = fit_kit.curve([(side * 0.05, 0.040), (side * 0.13, 0.052), (side * 0.22, 0.036), (side * 0.30, 0.022)], 6)
                ornament.frond(mb, leaf, 0.018, 0.012, WALNUT, lobes=4)


def confessional():
    mb = kit.MeshBuilder("Fit_Confessional")
    w, d = HALF, DEPTH
    fit_kit.block(mb, -w - 0.02, w + 0.02, -d - 0.02, 0.0, 0.0, Z_BOTTOM, WALNUT, 0.006, skip="z")
    for side in (-1, 1):
        side_wall(mb, side)
    open_seat(mb)
    fit_kit.block(mb, -w - 0.018, w + 0.018, -d - 0.018, 0.0, Z_SHELF - 0.03, Z_SHELF + 0.014, WALNUT, 0.006)
    upper_front(mb)
    carved_pediment(mb)
    tools.put(fit_kit.finish(mb), AZIMUTH, (2.74, 25.56), Z_PLATFORM + 0.001, (-0.10, -1))


def build():
    coats_of_arms()
    confessional()
