"""Lights of the sanctuary: the six candlesticks and the cross of the high altar, holders of the bronze altar, gilt torches."""

import math

import numpy as np
from mathutils import Matrix

import kit
from parts import fit_apse_cross as cross
from parts.fit_apse_kit import AGED, BRONZE, GILT, IRON, SILVER, put
from parts.fit_kit import at, block, curve, finish, mirrored, moved, run_length, sculpture, spiral
from parts.fit_ornament import ball, beaded, candle, disc, frond, lobed, petal, rosette, shell, strap, swelling, tube, turned

STEM_TOP = 1.368
CANDLE_TOP = 2.05
EDGES = (60.0, 180.0, 300.0)
FACES = (0.0, 120.0, 240.0)


def triangular(rows, mb, mat, segments=60):
    """Three-sided body. rows: (z, radius at the edges, radius in the middle of a face, sharpness of the edge)."""
    angles = np.linspace(0, 2 * math.pi, segments + 1)
    from_edge = np.abs((np.degrees(angles) + 60.0) % 120.0 - 60.0)
    from_edge = 60.0 - from_edge
    ridge = np.cos(np.radians(from_edge * 1.5))
    points, girth = [], []
    for z, edge, face, power in rows:
        r = face + (edge - face) * np.clip(ridge, 0, 1) ** power
        points.append(np.stack([r * np.sin(angles), -r * np.cos(angles), np.full(len(angles), z)], axis=1))
        girth.append(run_length(points[-1]))
    mb.grid(points, np.array(girth), run_length([(e, z) for z, e, _, _ in rows]), mat)


def edge_scroll(lower, upper, middle, steps=11):
    """S-curve in the radial plane that rolls up at both ends: lower and upper are (out, up, radius, turns, start angle)."""
    lo, hi = lower, upper
    start = spiral(lo[:2], lo[2] * 0.22, lo[2], lo[4] - lo[3] * 360, lo[3], steps)
    end = spiral(hi[:2], hi[2], hi[2] * 0.22, hi[4], hi[3], steps)
    joint = curve([start[-1], *middle, end[0]], 4 if steps < 16 else 6)
    return np.vstack([start[:-1], joint, end[1:]])


def base_ornament(mb):
    big = edge_scroll((0.224, 0.194, 0.052, 1.4, 90), (0.176, 0.418, 0.047, -1.4, -90), [(0.190, 0.272), (0.148, 0.318), (0.146, 0.352)], 22)
    for edge in EDGES:
        with moved(mb, at(turn=edge)):
            strap(mb, big, 0.034, 0.014, AGED, side=-1.0)
            for out, z, tilt in ((0.212, 0.262, -40), (0.187, 0.292, -30), (0.171, 0.322, -16), (0.160, 0.352, -4)):
                with moved(mb, at(0, -out - 0.004, z, tilt=tilt)):
                    petal(mb, (0, 0.020), (0, -0.032), 0.017, 0.010, AGED, steps=6, across=3)
            for x in (-0.036, 0.036):
                for out, up, r in ((0.224, 0.194, 0.016), (0.176, 0.418, 0.014)):
                    ball(mb, (x, -out, up), r, AGED, 6, 12)
            leaf = curve([(0.244, 0.236), (0.262, 0.262), (0.266, 0.290), (0.256, 0.308), (0.244, 0.302)], 4)
            strap(mb, leaf, np.linspace(0.026, 0.006, len(leaf)), 0.006, AGED)
    for face in FACES:
        with moved(mb, at(turn=face)):
            face_ornament(mb)


def face_ornament(mb):
    with moved(mb, at(0, -0.118, 0.408, tilt=6)):
        shell(mb, 0.064, 0.036, AGED, 9, 210)
    with moved(mb, at(0, -0.128, 0.392, tilt=6)), mirrored(mb):
        tube(mb, [(x, -0.006, z) for x, z in curve([(0.004, 0.006), (0.040, 0.016), (0.070, 0.040), (0.082, 0.062)], 4)], 0.0065, AGED, 6)
    with moved(mb, at(0, -0.146, 0.262, tilt=-10)):
        with moved(mb, Matrix.Diagonal((0.80, 1.0, 1.06, 1.0))):
            disc(mb, [0.072, 0.067, 0.060], [0.0, 0.011, 0.010], AGED, 32)
            disc(mb, [0.060, 0.056, 0.034, 0.0], [0.010, 0.006, 0.010, 0.012], SILVER, 32)
        with mirrored(mb):
            for points, width, height in (
                ([(0.030, -0.080), (0.086, -0.050), (0.098, 0.010), (0.070, 0.074)], 0.020, 0.018),
                ([(0.050, -0.090), (0.124, -0.078), (0.150, -0.030), (0.122, 0.010)], 0.019, 0.016),
                ([(0.018, 0.076), (0.050, 0.096), (0.070, 0.128), (0.050, 0.150)], 0.015, 0.014),
                ([(0.010, -0.082), (0.060, -0.112), (0.120, -0.118), (0.172, -0.098)], 0.017, 0.016),
            ):
                frond(mb, curve(points, 5), width, height, AGED, lobes=4)
        petal(mb, (0, -0.074), (0, -0.140), 0.030, 0.024, AGED, lobes=2)
    with moved(mb, at(0, -0.168, 0.104)), mirrored(mb):
        frond(mb, curve([(0.0, -0.030), (0.040, -0.012), (0.090, -0.030), (0.140, -0.010)], 5), 0.020, 0.018, AGED, lobes=3)


def stem_mesh():
    """Everything the candlesticks and the cross have in common, from the ball feet to the bead below the bowl."""
    mb = kit.MeshBuilder("Fit_HighAltar_CandlestickStem")
    for edge in EDGES:
        x, y = 0.238 * math.sin(math.radians(edge)), -0.238 * math.cos(math.radians(edge))
        arc = [(0.055 * math.cos(a), 0.0525 + 0.051 * math.sin(a)) for a in np.linspace(-math.pi / 2, math.pi / 2, 13)]
        arc[6:7] = [(0.055, 0.049), (0.0572, 0.0495), (0.0572, 0.0555), (0.055, 0.056)]
        turned(mb, [(max(r, 0.0), z) for r, z in arc], AGED, 24, centre=(x, y))
    triangular([(0.084, 0.0, 0.0, 1), (0.080, 0.262, 0.120, 3), (0.080, 0.292, 0.148, 3), (0.092, 0.302, 0.160, 3), (0.104, 0.302, 0.160, 3), (0.112, 0.286, 0.150, 3),
                (0.130, 0.284, 0.148, 3), (0.140, 0.272, 0.144, 2.6), (0.150, 0.262, 0.142, 2.4)], mb, AGED)
    triangular([(0.150, 0.262, 0.142, 2.4), (0.190, 0.236, 0.146, 2.2), (0.240, 0.206, 0.142, 2.0), (0.290, 0.170, 0.126, 1.9), (0.340, 0.146, 0.112, 1.8),
                (0.390, 0.142, 0.110, 1.8), (0.426, 0.156, 0.118, 1.8), (0.440, 0.182, 0.130, 2.2), (0.452, 0.182, 0.130, 2.2), (0.466, 0.140, 0.112, 1.6),
                (0.480, 0.094, 0.082, 1.2), (0.490, 0.066, 0.062, 1.0)], mb, AGED)
    base_ornament(mb)
    neck = [(0.066, 0.488), (0.066, 0.498), (0.058, 0.504), (0.050, 0.520), (0.048, 0.536), (0.054, 0.546), (0.062, 0.550), (0.062, 0.560), (0.054, 0.566)]
    turned(mb, neck, AGED, 40)
    leaf_collar(mb, 0.070, 0.095, 0.562, 0.602, 12)
    lower_urn(mb)
    leaf_collar(mb, 0.084, 0.112, 0.786, 0.832, 12)
    turned(mb, [(0.082, 0.830), (0.078, 0.838), (0.070, 0.846), (0.056, 0.852), (0.051, 0.866), (0.052, 0.880), (0.060, 0.886), (0.068, 0.890)], AGED, 40)
    upper_urn(mb)
    shaft(mb)
    crown = [(0.048, 1.256), (0.060, 1.262), (0.066, 1.270), (0.066, 1.278), (0.056, 1.286), (0.046, 1.294), (0.044, 1.304)]
    turned(mb, crown, AGED, 40)
    turned(mb, swelling(0.061, 1.304, 1.340, 6), AGED, 72, lobed(12, 0.10, 0.6))
    turned(mb, [(0.046, 1.340), (0.040, 1.350), (0.038, 1.360), (0.040, STEM_TOP + 0.004)], AGED, 32)
    return finish(mb, 48)


def leaf_collar(mb, inner, outer, z0, z1, leaves):
    h = z1 - z0
    rows = [(inner, z0), (outer * 0.92, z0 + 0.15 * h), (outer, z0 + 0.45 * h), (outer * 0.96, z0 + 0.72 * h), (inner * 1.08, z0 + 0.90 * h), (inner, z1)]
    turned(mb, rows, AGED, leaves * 4, lobed(leaves, 0.15, 0.5))


def lower_urn(mb):
    profile = [(0.060, 0.600), (0.076, 0.604), (0.086, 0.630), (0.100, 0.665), (0.116, 0.695), (0.128, 0.716), (0.122, 0.724)]
    turned(mb, profile, AGED, 72, lobed(3, 0.10, 1.6))
    turned(mb, swelling(0.148, 0.722, 0.776, 8), AGED, 96, lobed(24, 0.085, 0.45))
    turned(mb, [(0.122, 0.774), (0.110, 0.782), (0.090, 0.790)], AGED, 48)
    for face in FACES:
        with moved(mb, at(turn=face)):
            with moved(mb, at(0, -0.080, 0.622, tilt=22)):
                shell(mb, 0.046, 0.024, AGED, 7, 220)
            with moved(mb, at(0, -0.113, 0.694, tilt=20)), mirrored(mb):
                frond(mb, curve([(0.0, 0.004), (0.022, -0.010), (0.050, -0.002), (0.068, 0.012)], 4), 0.011, 0.012, AGED, lobes=3)
    console = edge_scroll((0.092, 0.612, 0.014, -1.1, 180), (0.146, 0.712, 0.021, -1.2, 200), [(0.090, 0.640), (0.106, 0.674)])
    for edge in EDGES:
        with moved(mb, at(turn=edge)):
            strap(mb, console, 0.016, 0.009, AGED, side=-1.0)


def upper_urn(mb):
    profile = [(0.062, 0.888), (0.070, 0.892), (0.076, 0.912), (0.088, 0.936), (0.100, 0.952)]
    turned(mb, profile, AGED, 72, lobed(3, 0.10, 1.6))
    turned(mb, swelling(0.112, 0.950, 0.986, 6), AGED, 72, lobed(18, 0.08, 0.45))
    turned(mb, [(0.094, 0.984), (0.088, 0.992), (0.082, 1.000), (0.084, 1.006)], AGED, 48)
    console = edge_scroll((0.080, 0.900, 0.010, -1.0, 180), (0.112, 0.962, 0.018, -1.2, 190), [(0.082, 0.916), (0.092, 0.934)])
    for edge, face in zip(EDGES, FACES):
        with moved(mb, at(turn=edge)):
            strap(mb, console, 0.015, 0.008, AGED, side=-1.0)
        with moved(mb, at(turn=face)), moved(mb, at(0, -0.094, 0.946, tilt=26)):
            petal(mb, (0, 0.014), (0, -0.056), 0.030, 0.018, AGED, lobes=3)


def shaft(mb):
    """Tapering three-sided shaft with bell-flower drops on the faces and scrolled bands on the edges."""
    rows = [(1.006, 0.070, 0.066, 2), (1.004, 0.092, 0.078, 2), (1.014, 0.094, 0.078, 2), (1.030, 0.086, 0.068, 2), (1.070, 0.074, 0.058, 2), (1.120, 0.063, 0.050, 2),
            (1.180, 0.054, 0.044, 2), (1.230, 0.050, 0.041, 2), (1.258, 0.052, 0.044, 2)]
    triangular(rows, mb, AGED, 60)
    band = edge_scroll((0.092, 1.032, 0.016, 1.2, 90), (0.054, 1.236, 0.009, -1.0, -90), [(0.078, 1.060), (0.063, 1.120), (0.053, 1.190)])
    for edge, face in zip(EDGES, FACES):
        with moved(mb, at(turn=edge)):
            strap(mb, band, np.linspace(0.013, 0.008, len(band)), 0.006, AGED, side=-1.0)
        with moved(mb, at(turn=face)):
            for z, r, size in ((1.246, 0.041, 0.80), (1.214, 0.0425, 0.90), (1.180, 0.045, 1.0), (1.142, 0.048, 1.05), (1.102, 0.052, 1.1)):
                with moved(mb, at(0, -r - 0.002, z, tilt=-5, scale=size)):
                    petal(mb, (0, 0), (0, -0.034), 0.0095, 0.008, AGED, steps=5, across=3)
            with moved(mb, at(0, -0.069, 1.038, tilt=-10)):
                petal(mb, (0, -0.014), (0, 0.040), 0.011, 0.009, AGED)
                with mirrored(mb):
                    frond(mb, curve([(0.002, -0.008), (0.022, 0.004), (0.036, 0.022)], 4), 0.009, 0.008, AGED)


def top_mesh():
    """Gadrooned bowl, two drip pans, turned socket and candle; origin at the foot of the candlestick."""
    mb = kit.MeshBuilder("Fit_HighAltar_CandlestickTop")
    turned(mb, [(0.040, STEM_TOP), (0.064, 1.374), (0.098, 1.390), (0.120, 1.412), (0.125, 1.430), (0.118, 1.448), (0.102, 1.460)], AGED, 128, lobed(16, 0.075, 0.45))
    turned(mb, [(0.100, 1.458), (0.094, 1.464), (0.096, 1.474), (0.112, 1.482), (0.150, 1.486), (0.176, 1.490), (0.180, 1.494), (0.176, 1.497), (0.060, 1.492)], BRONZE, 56)
    turned(mb, [(0.060, 1.494), (0.110, 1.500), (0.150, 1.508), (0.180, 1.520), (0.183, 1.525), (0.178, 1.526), (0.146, 1.516), (0.100, 1.510), (0.030, 1.508)], BRONZE, 56)
    socket = [(0.034, 1.508), (0.045, 1.512), (0.049, 1.528), (0.044, 1.546), (0.038, 1.556), (0.047, 1.562), (0.047, 1.568), (0.037, 1.576),
              (0.036, 1.594), (0.043, 1.602), (0.049, 1.606), (0.049, 1.613), (0.039, 1.614), (0.039, 1.606)]
    turned(mb, socket, BRONZE, 32)
    candle(mb, 0, 0, 1.600, CANDLE_TOP, 0.038, segments=28)
    return finish(mb, 48)


def hammered_holder(mb, r, height, rng):
    """Fat cylinder covered with small folded bronze plates of irregular height."""
    columns, rows = 13, 3
    turned(mb, [(r * 0.93, 0.0005), (r * 0.95, 0.004), (r * 0.95, height - 0.004), (r * 0.93, height)], BRONZE, 26)
    for i in range(rows):
        for j in range(columns):
            a0 = 2 * math.pi * (j + 0.5 * (i % 2) + rng.uniform(-0.12, 0.12)) / columns
            a1 = a0 + 2 * math.pi / columns * rng.uniform(0.84, 1.02)
            z0 = height * (i + rng.uniform(0.02, 0.10)) / rows
            z1 = min(height * (i + rng.uniform(0.86, 1.06)) / rows, height)
            corners = [(a0, z0 + rng.uniform(0, 0.007)), (a1, z0), (a1 - rng.uniform(0, 0.12), z1), (a0 + rng.uniform(0, 0.12), max(z1 - rng.uniform(0, 0.009), z0 + 0.01))]
            foot = [np.array([0.94 * r * math.sin(a), -0.94 * r * math.cos(a), z]) for a, z in corners]
            lift = rng.uniform(0.004, 0.011) + rng.uniform(-0.0035, 0.0035, 4)
            face = [p * np.array([1 + d / r, 1 + d / r, 1.0]) for p, d in zip(foot, lift)]
            uv = [(a * r + 0.2 * i, z) for a, z in corners]
            for k in range(1, 3):
                mb.face([face[0], face[k], face[k + 1]], [uv[0], uv[k], uv[k + 1]], GILT)
            for k in range(4):
                n = (k + 1) % 4
                mb.face([foot[k], foot[n], face[n], face[k]], [(0, uv[k][1]), (0.01, uv[n][1] + 0.01), (0.02, uv[n][1]), (0.01, uv[k][1] - 0.01)], GILT)


def holder_mesh(name, r, height, candle_r, candle_h, seed, square=False):
    """Low holder with a candle."""
    mb, rng = kit.MeshBuilder(name), np.random.default_rng(seed)
    if square:
        block(mb, -r, r, -r, r, 0.001, height, GILT, 0.004)
        for x, z, size in ((-0.4, 0.45, 0.34), (0.3, 0.6, 0.30), (0.1, 0.3, 0.26)):
            with moved(mb, at(x * r, -r, z * height)):
                rosette(mb, size * r * 1.6, 0.006, GILT, 5)
    else:
        hammered_holder(mb, r, height, rng)
    turned(mb, [(r * 0.99, height - 0.002), (r * 1.02, height + 0.001), (r * 1.0, height + 0.004), (0.036, height + 0.005)], BRONZE, 28)
    turned(mb, [(0.036, height + 0.004), (0.036, height + 0.022), (candle_r, height + 0.022)], BRONZE, 24)
    top = height + candle_h
    candle(mb, 0, 0, height + 0.018, top, candle_r, segments=24)
    return finish(mb, 34)


def ring_of(mb, count, build, r, z, tilt=0.0):
    """Repeats an ornament round a vertical axis at radius r."""
    for k in range(count):
        with moved(mb, at(turn=360 * k / count)), moved(mb, at(0, -r, z, tilt=tilt)):
            build(mb)


def torch_mesh():
    """Carved and gilt torch candlestick at the ambo: lion paws, block, fluted drum, urn, tapering shaft, pan and candle."""
    mb = kit.MeshBuilder("Fit_Ambo_Torch")
    for turn in (45, 135, 225, 315):
        with moved(mb, at(turn=turn)):
            lion_paw(mb, 0.148)
    block(mb, -0.120, 0.120, -0.120, 0.120, 0.082, 0.180, AGED, 0.005)
    turned(mb, [(0.112, 0.180), *swelling(0.112, 0.180, 0.202, 6), (0.098, 0.204), (0.098, 0.212), *swelling(0.100, 0.212, 0.226, 5), (0.088, 0.230), (0.086, 0.236)], AGED, 40)
    turned(mb, [(0.084, 0.234), (0.084, 0.244), (0.084, 0.350), (0.084, 0.356)], AGED, 96, lobed(16, 0.11, 0.55))
    for k in range(16):
        angle = 2 * math.pi * (k + 0.5) / 16
        ball(mb, (0.080 * math.sin(angle), -0.080 * math.cos(angle), 0.262), 0.0075, AGED, 5, 6, flat=2.4)
    turned(mb, [(0.086, 0.354), (0.094, 0.362), (0.100, 0.372), (0.100, 0.380), *swelling(0.106, 0.380, 0.402, 6), (0.090, 0.406), (0.072, 0.414), (0.056, 0.430), (0.040, 0.452), (0.034, 0.470), (0.040, 0.478)], AGED, 40)
    turned(mb, [(0.040, 0.476), (0.048, 0.482), (0.056, 0.500), (0.070, 0.540), (0.080, 0.580), (0.082, 0.606)], AGED, 40)
    ring_of(mb, 9, lambda m: petal(m, (0, 0), (0, 0.082), 0.018, 0.010, AGED, lobes=3), 0.056, 0.498, 19)
    turned(mb, [(0.082, 0.604), (0.088, 0.610), (0.088, 0.622), (0.094, 0.626), (0.094, 0.632), (0.070, 0.642), (0.044, 0.652), (0.032, 0.668), (0.030, 0.690), (0.038, 0.702), (0.040, 0.712)], AGED, 36)
    beaded(mb, 0.0905, 0.616, 40, 0.0055, AGED)
    turned(mb, [(0.040, 0.710), (0.058, 0.724), (0.068, 0.748), (0.070, 0.768), (0.074, 0.772), (0.074, 0.780), (0.062, 0.784)], AGED, 36)
    turned(mb, [(0.062, 0.782), (0.060, 0.800), (0.054, 0.900), (0.046, 1.020), (0.038, 1.130), (0.036, 1.160)], AGED, 40)
    ring_of(mb, 10, lambda m: petal(m, (0, 0), (0, 0.120), 0.014, 0.006, AGED, across=3), 0.0612, 0.788, -3.6)
    turned(mb, [(0.037, 1.158), (0.050, 1.164), (0.052, 1.172), (0.046, 1.180), (0.036, 1.186), (0.036, 1.230), (0.046, 1.236), (0.046, 1.246)], AGED, 40)
    turned(mb, [(0.040, 1.244), (0.060, 1.256), (0.078, 1.276), (0.082, 1.292)], AGED, 64, lobed(16, 0.09, 0.5))
    turned(mb, [(0.080, 1.290), (0.092, 1.296), (0.110, 1.304), (0.126, 1.316), (0.130, 1.326), (0.124, 1.330), (0.080, 1.326)], AGED, 36)
    turned(mb, [(0.050, 1.326), (0.056, 1.345), (0.110, 1.350), (0.122, 1.358), (0.120, 1.360), (0.030, 1.354)], IRON, 40)
    return finish(mb, 44)


def lion_paw(mb, reach):
    """Front of the paw at -Y: three toes under a short leg with a leaf scroll."""
    leg = curve([(0.090, 0.100), (0.112, 0.076), (0.126, 0.052), (reach, 0.040), (reach + 0.026, 0.029)], 4)
    tube(mb, [(0, -o, z) for o, z in leg], np.interp(np.linspace(0, 1, len(leg)), [0, 0.4, 0.8, 1], [0.038, 0.029, 0.036, 0.026]), AGED, 12)
    for x, turn in ((-0.030, -16), (0.0, 0), (0.030, 16)):
        with moved(mb, at(x, -reach - 0.018, 0, turn=turn)):
            tube(mb, [(0, 0.024, 0.030), (0, -0.004, 0.034), (0, -0.024, 0.021), (0, -0.031, 0.012)], [0.016, 0.019, 0.017, 0.010], AGED, 8)
    with moved(mb, at(0, -0.110, 0.066, tilt=-24)):
        petal(mb, (0, 0.004), (0, 0.110), 0.024, 0.012, AGED, lobes=4)


def garland(mb):
    """Leaf swag that hangs at a corner of the torch from the drum to the block."""
    path = curve([(0.090, 0.352), (0.112, 0.310), (0.122, 0.262), (0.134, 0.226), (0.152, 0.196), (0.158, 0.160), (0.146, 0.128)], 3)
    for k, (o, z) in enumerate(path[:-1]):
        for x in (-0.010, 0.010):
            with moved(mb, at(x, -o, z, turn=x * 2600, tilt=-20)):
                petal(mb, (0, 0.012), (0, -0.030), 0.012, 0.010, AGED, steps=5, across=3)


def torch_swags_mesh():
    mb = kit.MeshBuilder("Fit_Ambo_TorchSwags")
    for turn in (45, 135, 225, 315):
        with moved(mb, at(turn=turn)):
            garland(mb)
    return finish(mb, 50)


def high_altar_lights(z, y):
    """Six candlesticks and the cross on the gradine."""
    stem, top = stem_mesh(), top_mesh()
    turns = (3.0, -2.0, 1.5, -2.5, 2.0, -1.0)
    for index, (x, turn) in enumerate(zip((-1.60, -1.065, -0.535, 0.535, 1.065, 1.60), turns)):
        spot = (x + 0.006 * math.sin(7 * index), y + 0.008 * math.cos(5 * index), z)
        put(stem, *spot, turn, name=f"{stem.name}_{index + 1}")
        put(top, *spot, turn * 17, name=f"{top.name}_{index + 1}")
    put(stem, 0, y, z, name=f"{stem.name}_Cross")
    cross.place(0, y, z)
    if crucifix := sculpture("altar_crucifix", AGED, 0.52):
        put(crucifix, 0.002, y - cross.FACE_D - 0.001, z + cross.Z_ARM - 0.470, name="Fit_Sculpt_altar_crucifix")


def bronze_altar_candles(z, spots):
    mesh = holder_mesh("Fit_BronzeAltar_Candle", 0.075, 0.115, 0.032, 0.36, 5)
    for index, (x, y) in enumerate(spots):
        put(mesh, x, y, z, turn=index * 67, name=f"{mesh.name}_{index + 1}")


def gradine_candles(z, y, reach):
    mesh = holder_mesh("Fit_HighAltar_GradineCandle", 0.052, 0.085, 0.029, 0.40, 9, square=True)
    for x in (-reach, reach):
        put(mesh, x, y, z, turn=2 if x > 0 else -3)


def torches(spots):
    mesh, swags = torch_mesh(), torch_swags_mesh()
    for index, (x, y, z, height, turn) in enumerate(spots):
        put(mesh, x, y, z, turn, name=f"{mesh.name}_{index + 1}")
        put(swags, x, y, z, turn, name=f"{swags.name}_{index + 1}")
        mb = kit.MeshBuilder(f"Fit_Ambo_TorchCandle_{index + 1}")
        wide_candle(mb, 1.354, 1.354 + height)
        put(finish(mb), x, y, z, turn * 3)


def wide_candle(mb, z0, z1):
    """Used pillar candle whose rim has sunk on one side."""
    angles = np.linspace(0, 2 * math.pi, 33)
    rows = []
    for r, z, dip in ((0.046, z0, 0), (0.045, z1 - 0.05, 0), (0.045, z1, 1), (0.041, z1 + 0.002, 1), (0.036, z1 - 0.010, 0.8), (0.0, z1 - 0.030, 0)):
        height = z - dip * 0.016 * (1 + np.cos(angles - 1.1)) + dip * 0.004 * np.sin(3 * angles)
        rows.append(np.stack([r * np.sin(angles), -r * np.cos(angles), height], axis=1))
    mb.grid(rows, angles * 0.045, run_length([(0.046, z0), (0.045, z1 - 0.05), (0.045, z1), (0.041, z1), (0.036, z1 - 0.01), (0, z1 - 0.03)]), "wax")
    tube(mb, [(0, 0, z1 - 0.032), (0.001, 0, z1 - 0.012), (0.004, 0, z1 - 0.004)], 0.0016, IRON, 5)
