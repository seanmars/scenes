"""Altar of the St Joseph chapel: old altar wall with its shelves, tabernacle, block altar with cloth, candlesticks, steps and tiles."""

import math
import random

import numpy as np

import kit
import orders
from parts import fit_kit
from parts import cladding as cl
from parts import fit_east_joseph_kit as jk
from parts import fit_ornament as ornament

Z_FLOOR, Z_PLATFORM = 0.15, 0.30
WALL_BACK_Y = 25.79

WALL_HALF, WALL_Y = 1.80, 24.50
PANEL = (1.15, 1.70, 0.715, 1.245)
WALL_BASE = [(0.130, 0.10), (0.130, 0.385), (0.122, 0.395), *orders.cyma_reversa((0.118, 0.400), (0.072, 0.455), 7), (0.066, 0.460), (0.066, 0.474), *orders.cavetto((0.060, 0.478), (0.012, 0.545), 6), (0.006, 0.550), (0.0, 0.556)]
WALL_CAP = [(0.0, 1.335), (0.006, 1.338), *orders.cyma_reversa((0.010, 1.342), (0.052, 1.386), 7), (0.060, 1.388), (0.060, 1.400), (0.086, 1.404), (0.088, 1.440), (0.094, 1.446), (0.096, 1.462), (0.090, 1.468)]
BOLECTION = [(0, 0.0), (0, 0.010), (0.006, 0.018), (0.018, 0.020), (0.030, 0.016), (0.036, 0.008), (0.050, 0.006), (0.060, -0.012)]

SHELVES = [(1.80, 24.600, 1.468, 1.672), (1.72, 24.965, 1.672, 1.878)]
TABERNACLE_Y = 24.47

BODY_HALF, BODY_Y, BODY_BACK_Y = 1.14, 23.90, 24.50
Z_BODY = (0.55, 1.36)
MIDDLE_FIELD, SIDE_FIELD = (-0.630, 0.630, 0.690, 1.245), (0.765, 1.028, 0.690, 1.245)
PIER_X = (0.675, 1.185)
FIELD_FRAME = [(0, 0.0), (0, 0.006), (0.005, 0.010), (0.014, 0.010), (0.020, 0.004), (0.026, 0.002), (0.034, -0.014)]
ALTAR_BASE = [(0.052, 0.455), (0.052, 0.468), (0.046, 0.474), *orders.cyma_reversa((0.042, 0.476), (0.014, 0.520), 7), (0.010, 0.522), (0.010, 0.534), (0.004, 0.540), (-0.004, 0.546), (-0.034, 0.550)]
MENSA = [(0.0, 1.355), *orders.cavetto((0.004, 1.358), (0.040, 1.394), 6), (0.046, 1.396), (0.046, 1.406), (0.074, 1.410), (0.080, 1.416), (0.080, 1.452), (0.074, 1.460)]
Z_MENSA, Z_CLOTH = 1.460, 1.466
CLOTH, LACE = "damask_gold", "linen_white"

CANDLESTICKS = [(-1.04, 24.03, 1.06), (-0.52, 24.05, 1.0), (0.48, 24.05, 1.0), (1.05, 24.02, 1.07)]
STANDS = [(-1.42, 24.22, 0.30), (-1.90, 24.12, 0.15), (1.42, 24.24, 0.30), (1.91, 24.08, 0.15)]

COLUMN, FOOT_R = (1.774, 22.05), 0.610
PLATFORM_HALF, SLAB_JOINT, TILE_HALF = 1.73, 1.45, 1.10
Y_LOWER_NOSE, Y_UPPER_NOSE, Y_TILES = 22.08, 22.47, (23.165, 23.86)
JOINT = 0.001
NOSING = [(-0.036, 0.0), (-0.036, 0.092), (-0.028, 0.100), (-0.012, 0.104), (-0.002, 0.114), (0.0, 0.127), (-0.003, 0.140), (-0.010, 0.148), (-0.018, 0.150)]


def altar_wall(c):
    """Older altar front behind the free-standing altar, with a dark red panel at each side."""
    path = fit_kit.three_sides(WALL_HALF, WALL_Y, WALL_BACK_Y)
    c.course(WALL_BASE, path, 0, jk.WHITE)
    c.course(WALL_CAP, path, 0, jk.WHITE)
    reach = WALL_HALF + 0.090
    jk.lid(c.mb, [(-reach, WALL_Y - 0.090), (reach, WALL_Y - 0.090), (reach, WALL_BACK_Y), (-reach, WALL_BACK_Y)], WALL_CAP[-1][1], jk.WHITE)
    front, (s0, s1, z0, z1) = cl.flat((0, WALL_Y, 0), (1, 0, 0)), PANEL
    left = cl.flat((-WALL_HALF, WALL_BACK_Y, 0), (0, -1, 0))
    right = cl.flat((WALL_HALF, WALL_Y, 0), (0, 1, 0))
    depth = WALL_BACK_Y - WALL_Y
    fields = [(front, -WALL_HALF, WALL_HALF, [(-s1, -s0, z0, z1), (s0, s1, z0, z1)]), (left, 0, depth, [(0.22, depth - 0.10, z0, z1)]), (right, 0, depth, [(0.10, depth - 0.22, z0, z1)])]
    for surface, a, b, rects in fields:
        c.wall(surface, a, b, 0.55, 1.34, jk.WHITE, holes=[kit.Rect(*r) for r in rects])
        for rect in rects:
            c.frame(surface, rect, BOLECTION, jk.WHITE)
            c.field(surface, cl.inset(rect, 0.060), -0.012, jk.PORPHYRY)


def shelf(c, half, y, z0, z1):
    """Altar shelf: ochre foot mouldings, hollow band of green breccia, pale top moulding, all returned round the ends."""
    path, h = fit_kit.three_sides(half, y, WALL_BACK_Y), z1 - z0
    foot = [(0.052, 0.0), (0.052, 0.022), (0.046, 0.028), *orders.cavetto((0.042, 0.029), (0.026, 0.044), 4), (0.022, 0.045), (0.022, 0.058)]
    swell = [(0.022, 0.058), *orders.ovolo((0.020, 0.060), (0.034, 0.078), 4), (0.032, 0.094), (0.018, 0.112), (0.006, 0.128), (0.004, 0.142), (0.014, 0.154), (0.022, 0.158)]
    top = [(0.022, 0.158), (0.030, 0.160), (0.032, 0.166), (0.052, 0.170), (0.058, 0.176), (0.058, 0.196), (0.052, h)]
    for profile, mat in ((foot, jk.GIALLO), (swell, jk.GREEN), (top, jk.IVORY)):
        c.course(cl.shifted(profile, up=z0), path, 0, mat)
    jk.lid(c.mb, [(-half - 0.052, y - 0.052), (half + 0.052, y - 0.052), (half + 0.052, WALL_BACK_Y), (-half - 0.052, WALL_BACK_Y)], z1, jk.IVORY)


def tabernacle(c):
    """Two fluted piers of green breccia under a pale cornice, between them the gilded door."""
    y, back = TABERNACLE_Y, 24.92
    plan = [(-0.300, back), (-0.300, y + 0.085), (-0.262, y + 0.085), (-0.262, y + 0.055), (-0.222, y + 0.055), (-0.222, y + 0.030)]
    for x in (-0.196, -0.156):
        plan += [(x, y + 0.022), (x + 0.004, y + 0.036), (x + 0.010, y + 0.036), (x + 0.014, y + 0.022)]
    plan += [(-0.112, y + 0.022), (-0.112, y + 0.050)]
    plan += [(-a, b) for a, b in reversed(plan)]
    path = cl.PlanPath(plan)
    c.course([(0.0, 1.505), (0.0, 1.832)], path, 0, jk.GREEN)
    c.course([(0.040, 1.468), (0.040, 1.484), (0.032, 1.490), (0.016, 1.496), (0.012, 1.505), (0.0, 1.506)], path, 0, jk.IVORY)
    outline = cl.PlanPath([(-0.300, back), (-0.300, y + 0.06), (-0.205, y + 0.01), (0.205, y + 0.01), (0.300, y + 0.06), (0.300, back)])
    cap = [(0.0, 1.830), *orders.cyma_reversa((0.004, 1.832), (0.026, 1.852), 5), (0.034, 1.854), (0.038, 1.860), (0.038, 1.872), (0.030, 1.880)]
    c.course(cap, outline, 0, jk.GIALLO)
    ring = [outline.ring(k, [(0.030, 0)])[0] for k in range(outline.stations)]
    jk.lid(c.mb, ring, 1.880, jk.GIALLO)
    jk.lid(c.mb, [outline.ring(k, [(0.0, 0)])[0] for k in range(outline.stations)], 1.830, jk.GIALLO, up=False)


def tabernacle_door():
    """Gilded door with a chalice, the host in rays above it."""
    mb = kit.MeshBuilder("Fit_JosephTabernacleDoor")
    fit_kit.plate(mb, [(-0.100, 0.0), (0.100, 0.0), (0.100, 0.322), (-0.100, 0.322)], -0.016, 0.0, jk.GILT, bevel=0.003)
    for k in range(20):
        a = math.radians(18 * k + 9)
        if math.cos(a) < -0.75:
            continue
        reach = 0.080 if k % 2 else 0.066
        with fit_kit.moved(mb, fit_kit.at(0.0, -0.0155, 0.248, roll=math.degrees(a))):
            ornament.petal(mb, (0, 0.034), (0, reach), 0.0068, 0.005, jk.GILT, steps=4)
    with fit_kit.moved(mb, fit_kit.at(0, -0.016, 0.248)):
        ornament.disc(mb, [0.036, 0.034, 0.030, 0.0], [0.0, 0.007, 0.006, 0.007], jk.GILT, 28)
    chalice = [(0.0, 0.048), (0.052, 0.048), (0.054, 0.053), (0.044, 0.060), (0.020, 0.068), (0.010, 0.076), (0.009, 0.090), (0.014, 0.096), (0.020, 0.112), (0.018, 0.124), (0.009, 0.134), (0.012, 0.140), (0.030, 0.152), (0.036, 0.168), (0.034, 0.172), (0.037, 0.176), (0.040, 0.206), (0.037, 0.206), (0.0, 0.200)]
    with fit_kit.moved(mb, fit_kit.at(0, -0.014, 0)):
        first = len(mb.verts)
        ornament.turned(mb, chalice, jk.GILT, 28)
        mb.verts[first:] = [(x, 0.55 * min(y, 0.0), z) for x, y, z in mb.verts[first:]]
    for sign in (-1, 1):
        curl = fit_kit.spiral((sign * 0.060, 0.036), 0.020, 0.005, 90, sign * 1.3, 18)
        ornament.tube(mb, [(x, -0.019, z) for x, z in curl], np.linspace(0.006, 0.0035, len(curl)), jk.GILT, 6)
    fit_kit.block(mb, -0.046, 0.046, -0.024, -0.014, 0.020, 0.044, jk.GILT, bevel=0.002)
    fit_kit.block(mb, -0.092, -0.086, -0.019, -0.0155, 0.158, 0.172, jk.IRON, bevel=0.0005)
    return fit_kit.finish(mb)


def altar_block(c):
    front = cl.flat((0, BODY_Y, 0), (1, 0, 0))
    a, b, low, high = SIDE_FIELD
    rects = [MIDDLE_FIELD, (-b, -a, low, high), (a, b, low, high)]
    outer = [cl.inset(r, -0.034) for r in rects]
    c.wall(front, -BODY_HALF, BODY_HALF, *Z_BODY, jk.WHITE, holes=[kit.Rect(*r) for r in outer])
    for rect in outer:
        c.frame(front, rect, FIELD_FRAME, jk.WHITE)
    c.field(front, MIDDLE_FIELD, -0.014, "marble_breccia_violet")
    pebbles = [(0.026, 0.26), (0.016, 0.26), (0.009, 0.22), (0.005, 0.10)]
    stones = ["marble_white", "stucco_white", "marble_giallo_shaft"]
    for k, rect in enumerate(rects[1:]):
        jk.inlay(c.mb, front, rect, -0.014, pebbles, 0.006, stones, jk.GIALLO, 90 + k, grain=(1.6, 35 + 60 * k))
    for x, direction in ((-1, -1), (1, 1)):
        origin = (x * BODY_HALF, BODY_BACK_Y if x < 0 else BODY_Y, 0)
        c.wall(cl.flat(origin, (0, direction, 0)), 0, BODY_BACK_Y - BODY_Y, *Z_BODY, jk.WHITE)
    path = cl.PlanPath([(-BODY_HALF, BODY_BACK_Y - 0.05), (-BODY_HALF, BODY_Y), (BODY_HALF, BODY_Y), (BODY_HALF, BODY_BACK_Y - 0.05)])
    c.course(MENSA, path, 0, jk.WHITE)
    reach = BODY_HALF + 0.074
    jk.lid(c.mb, [(-reach, BODY_Y - 0.074), (reach, BODY_Y - 0.074), (reach, BODY_BACK_Y - 0.05), (-reach, BODY_BACK_Y - 0.05)], Z_MENSA, jk.WHITE)


def altar_foot(c):
    """Moulded base with two projecting piers. The middle is broken and shows rough masonry."""
    inner, outer = PIER_X
    front, middle = BODY_Y - 0.040, BODY_Y - 0.012
    plan = [(-outer, BODY_BACK_Y), (-outer, front), (-inner, front), (-inner, middle), (inner, middle), (inner, front), (outer, front), (outer, BODY_BACK_Y)]
    c.course(ALTAR_BASE, cl.PlanPath(plan), 0, jk.WHITE)
    low = [(0.052, 0.408), (0.056, 0.412), (0.056, 0.452), (0.052, 0.456)]
    c.course(low, cl.PlanPath([(-inner, middle), (inner, middle)]), 0, jk.GREY)
    jk.lid(c.mb, [(-inner, middle - 0.052), (inner, middle - 0.052), (inner, middle + 0.10), (-inner, middle + 0.10)], 0.408, jk.WEATHERED, up=False)
    for side in (-1, 1):
        x0, x1 = sorted((side * (inner - 0.004), side * (outer + 0.052)))
        fit_kit.block(c.mb, x0, x1, front - 0.052, BODY_BACK_Y, Z_PLATFORM - 0.004, 0.456, jk.WHITE, bevel=0.005, skip="zY")


def rough_masonry():
    mb, rng = kit.MeshBuilder("Fit_JosephAltarMasonry"), np.random.default_rng(3)
    columns, rows = 109, 12
    xs, zs = np.linspace(-0.68, 0.68, columns), np.linspace(0, 1, rows)
    noise = sum(np.kron(rng.random((rows // s + 1, columns // s + 1)), np.ones((s, s)))[:rows, :columns] * w for s, w in ((1, 0.010), (2, 0.012), (6, 0.014)))
    top = 0.112 - 0.030 * np.clip(np.sin(xs * 5.1) * 0.5 + np.interp(xs, [-0.68, 0.40, 0.46, 0.68], [0, 0.1, 1.3, 1.1]), 0, 1.2)
    lean = 0.055 * (1 - zs)[:, None]
    points = [[(x, BODY_Y + 0.045 - noise[j, i] - lean[j, 0] * 0.8, Z_PLATFORM - 0.004 + t * top[i]) for i, x in enumerate(xs)] for j, t in enumerate(zs)]
    mb.grid(points, xs, zs * 0.12, "dome_concrete")
    back = [(x, BODY_Y + 0.12, p[2]) for x, p in zip(xs, points[-1])]
    mb.grid([points[-1], back], xs, [0, 0.10], "dome_concrete")
    mb.box(-0.68, 0.68, BODY_Y + 0.10, BODY_Y + 0.11, Z_PLATFORM - 0.004, 0.42, "void_dark", skip="zZxXY")
    return mb.to_mesh(50.0)


def altar_cloth():
    """Gold-patterned cloth over a white one with a scalloped lace edge."""
    mb = kit.MeshBuilder("Fit_JosephAltarCloth")
    half, front, back = BODY_HALF + 0.092, BODY_Y - 0.092, BODY_BACK_Y - 0.06
    for z, front_drop, side_drop, mat, grow in ((Z_CLOTH, 0.098, 0.285, LACE, 0.0), (Z_CLOTH + 0.004, 0.088, 0.275, CLOTH, 0.007)):
        x, y = half + grow, front - grow
        xs, ys = np.linspace(-x, x, 3), np.linspace(y, back, 3)
        ornament.cloth(mb, [[(a, b, z) for a in xs] for b in ys], xs, ys, mat)
        for number, (start, end, drop, fold) in enumerate((((-x, y), (x, y), front_drop, 0.006), ((x, y), (x, back), side_drop, 0.028), ((-x, back), (-x, y), side_drop, 0.028))):
            ornament.hanging(mb, start, end, z, drop, mat, 2 + number, fold)
    ornament.lace(mb, (-half, front), (half, front), Z_CLOTH - 0.094, LACE, 5)
    return mb.to_mesh(50.0)


def altar_cross():
    """Bronze cross on a sunburst: pierced leaf arms, ends with three curls, flower in the middle."""
    mb, rng = kit.MeshBuilder("Fit_JosephAltarCross"), random.Random(9)
    for quarter in range(4):
        with fit_kit.moved(mb, fit_kit.at(roll=90 * quarter)):
            ornament.frond(mb, fit_kit.curve([(0, 0.040), (0, 0.11), (0, 0.190)], 8), 0.050, 0.020, jk.BRONZE, lobes=4, across=9)
            ornament.petal(mb, (0, 0.060), (0, 0.168), 0.015, 0.025, jk.BRONZE, steps=6)
            fit_kit.block(mb, -0.012, 0.012, -0.018, 0.0, 0.176, 0.202, jk.BRONZE, bevel=0.003)
            for sign in (-1, 1):
                curl = fit_kit.curve([(sign * 0.006, 0.190), (sign * 0.022, 0.205), (sign * 0.042, 0.204), (sign * 0.046, 0.186), (sign * 0.032, 0.180)], 5)
                ornament.tube(mb, [(x, -0.012, z) for x, z in curl], np.linspace(0.0075, 0.0095, len(curl)), jk.BRONZE, 7)
            ornament.petal(mb, (0, 0.196), (0, 0.248), 0.013, 0.020, jk.BRONZE, steps=6)
        for k in range(8):
            degrees = 90 * quarter + 45 + (k - 3.5) * 8.6
            reach = (0.262 - 0.020 * abs(k - 3.5) - (0.040 if k in (1, 6) else 0.0)) * rng.uniform(0.95, 1.03)
            with fit_kit.moved(mb, fit_kit.at(roll=degrees)):
                section = [(-1, 0.0), (-0.6, 1.0), (0.6, 1.0), (1, 0.0)]
                rings = [[(x * w, -0.010 * h, r) for x, h in section] for r, w in ((0.050, 0.0032), (reach, 0.0078))]
                ornament.skin(mb, rings, jk.BRONZE, caps=True)
    with fit_kit.moved(mb, fit_kit.at(0, -0.010, 0)):
        ornament.rosette(mb, 0.050, 0.024, jk.BRONZE, petals=8)
        ornament.disc(mb, [0.052, 0.050, 0.046, 0.042], [-0.010, 0.006, 0.008, 0.004], jk.BRONZE, 36)
    return fit_kit.finish(mb)


def candlestick():
    """Bronze candlestick: three clawed volute feet, pierced vase with a cross, twisted stem with two knots, scalloped pan, tall candle."""
    mb = kit.MeshBuilder("Fit_JosephCandlestick")
    for k in range(3):
        with fit_kit.moved(mb, fit_kit.at(turn=120 * k + 60)):
            spine = fit_kit.curve([(0.108, 0.010), (0.122, 0.026), (0.112, 0.046), (0.090, 0.056), (0.070, 0.074), (0.060, 0.100), (0.064, 0.126), (0.054, 0.146)], 5)
            ornament.strap(mb, spine, np.linspace(0.017, 0.013, len(spine)), 0.012, jk.BRONZE, side=-1)
            for (o0, z0), (o1, z1), (o2, z2) in (((0.066, 0.136), (0.078, 0.108), (0.104, 0.084)), ((0.082, 0.074), (0.112, 0.066), (0.142, 0.036))):
                leaf = fit_kit.curve([(0, -o0, z0), (0, -o1, z1), (0, -o2, z2)], 5)
                ornament.blade(mb, leaf, 0.017, jk.BRONZE, fold=0.4)
            for (out, z), r0, start, turns in (((0.104, 0.018), 0.016, 200, -1.2), ((0.076, 0.064), 0.017, 20, 1.1)):
                curl = fit_kit.spiral((out, z), r0, 0.004, start, turns, 16)
                for side in (-1, 1):
                    ornament.tube(mb, [(side * 0.014, -a, b) for a, b in curl], np.linspace(0.005, 0.003, len(curl)), jk.BRONZE, 5)
            fit_kit.block(mb, -0.016, 0.016, -0.118, -0.092, 0.0, 0.010, jk.BRONZE, bevel=0.003)
        with fit_kit.moved(mb, fit_kit.at(turn=120 * k)):
            with fit_kit.moved(mb, fit_kit.at(0, -0.044, 0.0)):
                fit_kit.block(mb, -0.005, 0.005, -0.006, 0.0, 0.066, 0.150, jk.GILT, bevel=0.0015)
                fit_kit.block(mb, -0.017, 0.017, -0.006, 0.0, 0.116, 0.126, jk.GILT, bevel=0.0015)
                for side in (-1, 1):
                    ornament.frond(mb, fit_kit.curve([(side * 0.036, 0.062), (side * 0.020, 0.084), (side * 0.026, 0.112), (side * 0.012, 0.136)], 5), 0.011, 0.009, jk.BRONZE, lobes=3)
    ornament.turned(mb, [(0.0, 0.050), (0.010, 0.050), (0.012, 0.060), (0.010, 0.120), (0.030, 0.140)], jk.BRONZE, 18)
    bell = [(0.020, 0.140), (0.062, 0.142), (0.068, 0.148), (0.068, 0.156), (0.060, 0.160), (0.052, 0.172), (0.042, 0.188), (0.032, 0.196), (0.030, 0.202)]
    ornament.turned(mb, bell, jk.BRONZE, 30, ornament.lobed(6, 0.10))
    knob = [(0.030, 0.202), *ornament.swelling(0.047, 0.204, 0.246, 8), (0.024, 0.248), (0.019, 0.254)]
    ornament.turned(mb, knob, jk.BRONZE, 36, ornament.lobed(12, 0.07))
    _twisted(mb, 0.254, 0.452, 0.0150, 0.0138)
    middle = [(0.0140, 0.450), (0.019, 0.454), (0.020, 0.460), *ornament.swelling(0.038, 0.464, 0.492, 6), (0.022, 0.496), (0.017, 0.504)]
    ornament.turned(mb, middle, jk.BRONZE, 30, ornament.lobed(10, 0.06))
    _twisted(mb, 0.504, 0.690, 0.0140, 0.0148)
    pan = [(0.0148, 0.688), (0.019, 0.692), (0.021, 0.700), (0.024, 0.716), (0.036, 0.734), (0.058, 0.744), (0.078, 0.752), (0.080, 0.757), (0.077, 0.758), (0.052, 0.752), (0.016, 0.750)]
    ornament.turned(mb, pan, jk.BRONZE, 48, lambda angles, share: 1 - 0.05 * np.abs(np.sin(8 * angles)) * (share > 0.5) * (share < 0.85))
    ornament.turned(mb, [(0.016, 0.750), (0.013, 0.752), (0.013, 0.778), (0.0112, 0.779), (0.0112, 0.768), (0.0, 0.768)], jk.BRONZE, 18)
    ornament.candle(mb, 0, 0, 0.769, 1.420, 0.0108)
    return fit_kit.finish(mb)


def _twisted(mb, z0, z1, r0, r1):
    """Stem with shallow spiral grooves."""
    angles, levels = np.linspace(0, 2 * math.pi, 25), np.linspace(0, 1, 25)
    points = []
    for t in levels:
        r = (r0 + (r1 - r0) * t) * (1 - 0.07 * np.abs(np.sin(2 * angles + 7.0 * t)))
        points.append(np.stack([r * np.cos(angles), r * np.sin(angles), np.full(25, z0 + (z1 - z0) * t)], axis=1))
    mb.grid(points, angles * r0, levels * (z1 - z0), jk.BRONZE)


def iron_stand():
    """Wrought-iron stand: tripod foot, twisted bar, three scrolls, flat disc with a pricket cup."""
    mb = kit.MeshBuilder("Fit_JosephIronStand")
    for k in range(3):
        with fit_kit.moved(mb, fit_kit.at(turn=120 * k + 20)):
            leg = fit_kit.curve([(0, -0.004, 0.120), (0, -0.014, 0.085), (0, -0.060, 0.040), (0, -0.118, 0.012), (0, -0.142, 0.006)], 5)
            ornament.tube(mb, leg, np.linspace(0.0075, 0.006, len(leg)), jk.IRON, 7)
            scroll = fit_kit.curve([(0.012, 0.440), (0.030, 0.485), (0.066, 0.535), (0.098, 0.566)], 5)
            curl = fit_kit.spiral((0.100, 0.548), 0.018, 0.007, 90, -1.0, 14)
            ornament.tube(mb, [(0, -a, b) for a, b in [*scroll[:-1], *curl]], 0.0048, jk.IRON, 6)
    corners = np.linspace(0, 2 * math.pi, 9)
    levels = np.linspace(0.105, 0.590, 60)
    rows = []
    for z in levels:
        turn = 34.0 * (min(max(z, 0.14), 0.42) - 0.14)
        r = 0.0102 * (1 - 0.10 * np.abs(np.sin(2 * corners)))
        rows.append(np.stack([r * np.cos(corners + turn), r * np.sin(corners + turn), np.full(9, z)], axis=1))
    mb.grid(rows, corners * 0.01, levels, jk.IRON)
    disc = [(0.0, 0.590), (0.134, 0.590), (0.140, 0.594), (0.142, 0.602), (0.139, 0.602), (0.134, 0.597), (0.0, 0.596)]
    ornament.turned(mb, disc, jk.IRON, 40)
    cup = [(0.0145, 0.596), (0.0145, 0.655), (0.0125, 0.655), (0.0125, 0.625), (0.0, 0.625)]
    ornament.turned(mb, cup, jk.IRON, 16)
    return fit_kit.finish(mb)


def beside_column(y):
    """Inner x of the right column foot at depth y."""
    cx, cy = COLUMN
    return cx - math.sqrt(FOOT_R**2 - (y - cy) ** 2)


def steps(c):
    """Two marble steps between the columns and the platform of the altar with its field of worn tiles."""
    for y, base, top in ((Y_LOWER_NOSE, 0.0, Z_FLOOR), (Y_UPPER_NOSE, Z_FLOOR, Z_PLATFORM)):
        reach = beside_column(y)
        c.course(NOSING, cl.PlanPath([(-reach, y), (0.13, y)]), base, jk.WHITE)
        c.course(NOSING, cl.PlanPath([(0.132, y), (reach, y)]), base, jk.WHITE)
    side = [(o, u + Z_FLOOR if u else 0.0) for o, u in NOSING]
    y0 = COLUMN[1] + math.sqrt(FOOT_R**2 - (COLUMN[0] - PLATFORM_HALF) ** 2)
    c.course(side, cl.PlanPath([(PLATFORM_HALF, y0), (PLATFORM_HALF, 24.60)]), 0, jk.WHITE)
    c.course(side, cl.PlanPath([(-PLATFORM_HALF, 24.60), (-PLATFORM_HALF, y0)]), 0, jk.WHITE)
    tread = [(-beside_column(Y_LOWER_NOSE + 0.018), Y_LOWER_NOSE + 0.018), (beside_column(Y_LOWER_NOSE + 0.018), Y_LOWER_NOSE + 0.018)]
    tread += [(beside_column(y), y) for y in np.linspace(22.2, Y_UPPER_NOSE + 0.04, 5)]
    tread += [(-x, y) for x, y in reversed(tread[2:])]
    _slab(c, tread, Z_FLOOR)
    _platform_slabs(c, y0)
    _tiles(c)


def _slab(c, outline, z, mat=None):
    du, dv = c.uv_shift()
    c.mb.polygon([(x, y, z) for x, y in outline], mat or jk.WHITE, x_dir=(1, 0, 0), uv_offset=(du, dv))


def _platform_slabs(c, y0):
    """Slabs with hairline joints: two in front, a narrow and a border slab on each side of the tiles."""
    front, border, back = Y_UPPER_NOSE + 0.018, PLATFORM_HALF - 0.018, 24.60
    seam, split, tiles = 0.131, 22.90, Y_TILES[0]
    y_joint = COLUMN[1] + math.sqrt(FOOT_R**2 - (COLUMN[0] - SLAB_JOINT) ** 2)
    curve = [(beside_column(y), y) for y in np.linspace(front, y_joint, 6)]
    near, far = SLAB_JOINT - JOINT, SLAB_JOINT + JOINT
    right = [(seam + JOINT, front), *curve[:-1], (near, y_joint), (near, split - JOINT), (seam + JOINT, split - JOINT)]
    left = [(-x, y) for x, y in reversed([*curve[:-1], (near, y_joint), (near, tiles)])] + [(seam - JOINT, front), (seam - JOINT, tiles)]
    outer = [(beside_column(y), y) for y in np.linspace(y_joint + 0.002, y0 - 0.03, 5)] + [(border, y0), (border, back), (far, back)]
    _slab(c, right, Z_PLATFORM)
    _slab(c, left, Z_PLATFORM)
    _slab(c, [(seam + JOINT, split + JOINT), (near, split + JOINT), (near, tiles), (seam + JOINT, tiles)], Z_PLATFORM)
    for x0, x1 in ((TILE_HALF + JOINT, near), (-near, -TILE_HALF - JOINT)):
        _slab(c, [(x0, tiles + 2 * JOINT), (x1, tiles + 2 * JOINT), (x1, back), (x0, back)], Z_PLATFORM)
    _slab(c, outer, Z_PLATFORM)
    _slab(c, [(-x, y) for x, y in reversed(outer)], Z_PLATFORM)


def _tiles(c):
    """Worn tiles of brick red, brown and grey in uneven rows with pale joints."""
    rng, (y0, y1) = random.Random(21), Y_TILES
    _slab(c, [(-TILE_HALF, y0), (TILE_HALF, y0), (TILE_HALF, y1 + 0.12), (-TILE_HALF, y1 + 0.12)], Z_PLATFORM - 0.004, "marble_weathered")
    y, edges = y0, [0.225, 0.110, 0.115, 0.125, 0.120]
    for depth in edges:
        x = -TILE_HALF + 0.004
        while x < TILE_HALF - 0.05:
            width, rest = rng.choice((0.115, 0.170, 0.235, 0.260)) * rng.uniform(0.94, 1.06), TILE_HALF - 0.004 - x
            width = rest if width > rest - 0.09 else width
            mat = rng.choices(("marble_giallo_dark", "terracotta_aged", "dome_concrete", "marble_weathered"), (5, 3, 3, 1))[0]
            wear = rng.uniform(0.0, 0.0022)
            with fit_kit.moved(c.mb, fit_kit.at(x, y, Z_PLATFORM)):
                fit_kit.block(c.mb, 0, width - 0.007, 0.003, depth - 0.004, -0.012, -wear, mat, bevel=0.0025, skip="z", uv=(rng.uniform(0, 1), rng.uniform(0, 1)))
            x += width
        y += depth


def floor_discs(c):
    """Round granite covers of the two burial vaults in squares of orange marble."""
    for side in (-1, 1):
        x, y, half, r = side * 3.36, 24.20, 0.475, 0.372
        angles = np.linspace(0, 2 * math.pi, 49)[:-1]
        ring = [(x + r * math.cos(a), y + r * math.sin(a), Z_FLOOR + 0.0025) for a in angles]
        corners = [(x - half, y - half, Z_FLOOR + 0.0025), (x + half, y - half, Z_FLOOR + 0.0025), (x + half, y + half, Z_FLOOR + 0.0025), (x - half, y + half, Z_FLOOR + 0.0025)]
        c.mb.polygon(corners, jk.GIALLO, holes=[ring], x_dir=(1, 0, 0))
        c.mb.polygon([(x + (r - 0.003) * math.cos(a), y + (r - 0.003) * math.sin(a), Z_FLOOR + 0.0025) for a in angles], "granite_floor", x_dir=(1, 0, 0))


def build():
    c = cl.Cladding("Fit_JosephAltar")
    altar_wall(c)
    for half, y, z0, z1 in SHELVES:
        shelf(c, half, y, z0, z1)
    tabernacle(c)
    altar_block(c)
    altar_foot(c)
    jk.put(jk.fine_grained(c.mb).to_mesh(), jk.CHAPEL)
    floor = cl.Cladding("Fit_JosephSteps")
    steps(floor)
    floor_discs(floor)
    jk.put(floor.mb.to_mesh(), jk.CHAPEL)
    for mesh, plan, z in ((rough_masonry(), (0, 0), 0), (altar_cloth(), (0, 0), 0), (tabernacle_door(), (0, TABERNACLE_Y + 0.050), 1.508), (altar_cross(), (0, BODY_Y + 0.013), 0.965)):
        jk.put(mesh, jk.CHAPEL, plan, z)
    rng, stick, stand = random.Random(4), candlestick(), iron_stand()
    for x, y, scale in CANDLESTICKS:
        placed = jk.put(stick, jk.CHAPEL, (x, y), Z_CLOTH + 0.006, front=(rng.uniform(-0.12, 0.12), -1))
        placed.scale = (scale,) * 3
        placed.rotation_euler.x, placed.rotation_euler.y = (math.radians(rng.uniform(-0.5, 0.5)) for _ in range(2))
    for x, y, z in STANDS:
        jk.put(stand, jk.CHAPEL, (x, y), z + 0.001, front=(rng.uniform(-1, 1), rng.uniform(-1, 1)))
