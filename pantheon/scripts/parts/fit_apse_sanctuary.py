"""Sanctuary before the high altar: low platform, bronze altar, ambo, paschal column, easel icon, brazier, candle stands, stools, plants.

The bronze altar and the ambo are works of a living artist: only their overall shape, size and material are modelled.
"""

import math
from contextlib import contextmanager

import numpy as np

import kit
from parts import fit_apse_candles as candles
from parts.cladding import Cladding, PlanPath
from parts.fit_apse_altar import NOSE, PLATFORM_BACK, STEP_FRONTS, STEP_HALF, STEP_TOPS, Z_LEDGE, Z_PLATFORM, step_profile
from parts.fit_apse_kit import BRASS, BRONZE, GOLD_DAMASK, IRON, LEAF, LINEN, POT, RED_DAMASK, VELVET, WALNUT, put, stand
from parts.fit_kit import at, block, curve, finish, mirrored, moved, plate, rail, rectangle, run_length, spiral
from parts.fit_ornament import ball, blade, skin, swelling, tube, turned

WHITE, BIGIO, PAVING = "marble_white", "marble_bigio", ("marble_white", "marble_white", "statue_marble", "marble_pavonazzetto_shaft")
FRONT_Y, FRONT_HALF, SIDE_X, CORNER_Y = 13.90, 3.45, 3.98, 14.40
NOTCH = (-3.295, -2.645, 14.565)
BORDER, BAND = 0.42, 0.25

ALTAR_Y, ALTAR_TOP = 15.10, 1.14
BODY_TOP, BODY_FOOT = (0.950, 0.470), (0.860, 0.395)
SLAB = (1.030, 0.560)
AMBO_X, AMBO_FRONT, AMBO_BACK = -2.97, 13.70, 14.55
AMBO_HALF, AMBO_H, AMBO_BACK_H = 0.310, 1.400, 1.020


def ring_outline(inset):
    """Right half of the platform outline moved inward, from the front axis to the back."""
    d = inset * math.tan(math.radians(22.5))
    return [(0.0, FRONT_Y + inset), (FRONT_HALF - d, FRONT_Y + inset), (SIDE_X - inset, CORNER_Y + d), (SIDE_X - inset, PLATFORM_BACK)]


def platform():
    c = Cladding("Fit_Sanctuary_Platform")
    profile = step_profile(Z_PLATFORM)
    left, right, back = NOTCH
    inner = STEP_HALF[0]
    c.course(profile, PlanPath([(-inner, PLATFORM_BACK), (-SIDE_X, PLATFORM_BACK), (-SIDE_X, CORNER_Y), (-FRONT_HALF, FRONT_Y), (left, FRONT_Y)]), 0, WHITE)
    c.course(profile, PlanPath([(right, FRONT_Y), (FRONT_HALF, FRONT_Y), (SIDE_X, CORNER_Y), (SIDE_X, PLATFORM_BACK), (inner, PLATFORM_BACK)]), 0, WHITE)
    nose = [p for p in profile if p[1] > Z_PLATFORM - 0.089] + [(0.0, Z_PLATFORM)]
    for x, flip in ((left, False), (right, True)):
        c.mb.polygon([(x, FRONT_Y - out, up) for out, up in nose], WHITE, flip=flip)
        wall = [(x, FRONT_Y, 0), (x, back, 0), (x, back, Z_PLATFORM), (x, FRONT_Y, Z_PLATFORM)]
        c.mb.polygon(wall, WHITE, flip=flip)
    border(c)
    interior(c)
    stand(c.mb, 34)


def flag(c, outline, mat):
    c.mb.polygon([(x, y, Z_PLATFORM) for x, y in outline], mat, x_dir=(1, 0, 0) if mat != BIGIO else None, uv_offset=c.uv_shift())


def border(c):
    """Marble margin behind the nosing and the grey band that runs parallel to it."""
    outer, middle, inner = ring_outline(-NOSE), ring_outline(BORDER), ring_outline(BORDER + BAND)
    left, right, back = NOTCH
    y0, y1 = outer[0][1], middle[0][1]
    front_x = middle[1][0]
    cuts = [right, -0.9, 0.55, 2.0, front_x]
    for a, b in zip(cuts, cuts[1:]):
        flag(c, [(a, y0), (b, y0), (b, y1), (a, y1)], c.rng.choice(PAVING))
    flag(c, [(-front_x, y0), (left, y0), (left, y1), (-front_x, y1)], WHITE)
    for side in (-1, 1):
        for a, b in ((outer, middle), (middle, inner)):
            mat = WHITE if a is outer else BIGIO
            corner = [a[1], a[2], b[2], b[1]] if a is not outer else [(b[1][0], a[1][1]), a[1], a[2], b[2], b[1]]
            splits = [a[2][1], 16.1, 17.4, PLATFORM_BACK + (NOSE if a is outer else 0)]
            pieces = [corner]
            for k, (s, t) in enumerate(zip(splits, splits[1:])):
                near = b[2][1] if k == 0 else s
                pieces.append([(a[2][0], s), (a[2][0], t), (b[2][0], min(t, PLATFORM_BACK + NOSE)), (b[2][0], near)])
            for piece in pieces:
                flag(c, [(side * x, y) for x, y in (piece if side > 0 else piece[::-1])], mat)
    y0, y1 = middle[0][1], inner[0][1]
    x = middle[1][0]
    xi = inner[1][0]
    cuts = [right, -1.2, 0.3, 1.9]
    for a, b in zip(cuts, cuts[1:]):
        flag(c, [(a, y0), (b, y0), (b, y1), (a, y1)], BIGIO)
    flag(c, [(1.9, y0), (x, y0), (xi, y1), (1.9, y1)], BIGIO)
    flag(c, [(-x, y0), (left, y0), (left, y1), (-xi, y1)], BIGIO)
    c.mb.polygon([(px, py, Z_PLATFORM) for px, py in ((left, back), (right, back), (right, inner[0][1]), (left, inner[0][1]))], BIGIO)


def interior(c):
    """White and cream slabs inside the band, round the steps of the high altar."""
    inner = ring_outline(BORDER + BAND)
    x1, y0 = inner[2][0], inner[0][1]
    corner = inner[1][0]
    rows = [y0, inner[2][1], 15.55, 16.45, STEP_FRONTS[0], PLATFORM_BACK + NOSE]
    for k, (a, b) in enumerate(zip(rows, rows[1:])):
        if k == 0:
            cuts = [(-corner, -x1), (-1.75, -1.75), (0.2, 0.2), (1.6, 1.6), (corner, x1)]
        else:
            shift = 0.55 * (k % 2)
            inside = [x for x in (-2.35 + shift, -0.95 + shift, 0.45 + shift, 1.85 + shift) if abs(x) < x1 - 0.3]
            cuts = [(x, x) for x in (-x1, *inside, x1)]
        if k == len(rows) - 2:
            for side in (-1, 1):
                quad = [(side * STEP_HALF[0], a), (side * x1, a), (side * x1, b), (side * STEP_HALF[0], b)]
                flag(c, quad if side > 0 else quad[::-1], WHITE)
            continue
        for (la, lb), (ra, rb) in zip(cuts, cuts[1:]):
            flag(c, [(la, a), (ra, a), (rb, b), (lb, b)], c.rng.choice(PAVING))


def oval(half, angle, power=2.5):
    """Point of a superellipse, angle 0 at the front."""
    s, k = math.sin(angle), -math.cos(angle)
    return half[0] * math.copysign(abs(s) ** (2 / power), s), half[1] * math.copysign(abs(k) ** (2 / power), k)


def waves(rng, count, low, high):
    return [(rng.uniform(low, high), rng.uniform(0, 6.28), rng.uniform(0.5, 1.0), rng.uniform(-2.5, 2.5), rng.uniform(0, 6.28)) for _ in range(count)]


def drapery(s, t, masses, folds):
    """Abstract relief of hanging folds: broad masses with narrow ridges, 0 to 1."""
    broad = sum(a * math.sin(f * s + p + 0.5 * math.sin(w * t + q)) for f, p, a, w, q in masses) / len(masses)
    ridge = sum(a * (1 - abs(math.sin(f * s + p + 0.9 * math.sin(w * t + q)))) ** 1.6 for f, p, a, w, q in folds) / len(folds)
    return float(np.clip(0.42 + 0.45 * broad + 0.75 * ridge, 0, 1.2))


def bronze_altar():
    mb, rng = kit.MeshBuilder("Fit_BronzeAltar_Body"), np.random.default_rng(12)
    columns, rows = 176, 36
    angles = np.linspace(-math.pi, math.pi, columns + 1)
    plan = np.array([oval(BODY_TOP, a) for a in angles])
    arc = run_length(plan)
    masses, folds = waves(rng, 3, 13, 24), waves(rng, 4, 42, 90)
    rough = waves(rng, 5, 60, 160)
    z0, height = Z_PLATFORM + 0.001, ALTAR_TOP - 0.10 - Z_PLATFORM
    points = []
    for t in np.linspace(0, 1, rows + 1):
        row = []
        for a, s in zip(angles, arc):
            blend = min(t * 1.25, 1.0) ** 0.8
            half = [f + (h - f) * blend for f, h in zip(BODY_FOOT, BODY_TOP)]
            x, y = oval(half, a)
            seam = min((math.pi - abs(a)) / 0.12, 1.0)
            crest = 0.62 + 0.05 * math.sin(7.3 * s) + 0.035 * math.sin(17 * s + 1)
            band = np.clip((t - 0.055) / 0.12, 0, 1) * np.clip((crest - t) / 0.10, 0, 1)
            axis = np.clip(abs(x) / 0.10 - 0.55, 0, 1) if y < 0 else 1.0
            noise = sum(p * math.sin(f * s + q + 31 * t + w) for f, q, p, w, _ in rough) / 5
            lift = 0.105 * band * axis * drapery(s, t, masses, folds) * seam + 0.0025 * noise * seam * min((1 - t) / 0.05, 1.0)
            n = math.hypot(x / half[0] ** 2, y / half[1] ** 2)
            row.append((x + lift * x / half[0] ** 2 / n, y + lift * y / half[1] ** 2 / n, z0 + t * height))
        points.append(row)
    mb.grid(points, arc, np.linspace(0, height, rows + 1), BRONZE)
    scroll_column(mb)
    top = Z_PLATFORM + height
    slab = np.array([oval(SLAB, a) for a in angles[::4]])
    outline = [(*p, z) for z in (top, top + 0.092) for p in slab]
    count = len(slab)
    mb.grid([outline[:count], outline[count:]], run_length(slab), [0, 0.092], BRONZE)
    mb.polygon([(*p, top + 0.092) for p in slab[:-1]], BRONZE)
    mb.polygon([(*p, top) for p in slab[:-1]], BRONZE, flip=True)
    put(finish(mb, 50), 0, ALTAR_Y)
    altar_cloth()
    spots = [(x, ALTAR_Y + y) for x, y in ((-0.43, -0.375), (0.42, -0.385), (-0.845, -0.165), (0.855, -0.170), (-0.800, 0.140), (0.790, 0.150))]
    candles.bronze_altar_candles(ALTAR_TOP + 0.0075, spots)


def scroll_column(mb):
    """Column on the front axis with a band that winds round the shaft and a plain rough block under the slab."""
    y = -BODY_TOP[1] - 0.030
    block(mb, -0.085, 0.085, y - 0.105, y + 0.12, Z_PLATFORM + 0.001, 0.205, BRONZE, 0.005)
    profile = [(0.074, 0.205), *swelling(0.080, 0.206, 0.236, 6), (0.064, 0.240), (0.060, 0.250), (0.060, 0.500), (0.056, 0.800), (0.060, 0.806), (0.066, 0.820), (0.066, 0.835)]
    turned(mb, profile, BRONZE, 28, centre=(0, y - 0.015))
    turns = np.linspace(0, 3.4, 110)
    for flip in (False, True):
        rows = []
        for k, lift in ((-1, 0.0), (0, 0.006), (1, 0.0)):
            r = 0.068 + (0.004 if not flip else 0.0) + lift
            rows.append([((r + 0.010 * abs(k)) * math.sin(2 * math.pi * a), y - 0.015 - (r + 0.010 * abs(k)) * math.cos(2 * math.pi * a), 0.300 + 0.128 * a + 0.024 * k) for a in turns])
        mb.grid(rows, turns * 0.42, [0, 0.024, 0.048], BRONZE, flip=flip)
    rng = np.random.default_rng(4)
    angles = np.linspace(0, 2 * math.pi, 31)
    phase = rng.uniform(0, 6.28, 6)
    profile = [(0.060, 0.826), (0.092, 0.838), (0.118, 0.866), (0.126, 0.900), (0.120, 0.935), (0.126, 0.970), (0.112, 1.005), (0.092, 1.030), (0.060, 1.042)]
    rows = []
    for r, z in profile:
        wobble = 1 + 0.13 * np.sin(3 * angles + phase[0] + 17 * z) + 0.09 * np.sin(5 * angles + phase[1] - 41 * z) + 0.05 * np.sin(9 * angles + 60 * z)
        rows.append(np.stack([1.25 * r * wobble * np.sin(angles), y + 0.010 - r * wobble * np.cos(angles), z + 0.008 * np.sin(4 * angles + phase[2])], axis=1))
    mb.grid(rows, angles * 0.09, run_length(profile), BRONZE)


def altar_cloth():
    """Gold damask over a white lace cloth; the front edge is folded back on the axis."""
    mb = kit.MeshBuilder("Fit_BronzeAltar_Cloth")
    angles = np.linspace(-math.pi, math.pi, 241)
    z = ALTAR_TOP

    def layer(lift, grow, drop, mat, lace=False):
        rows, us, vs = [], [], []
        for share, fall in ((0.0, 0), (0.5, 0), (0.93, 0), (0.985, 0.04), (1.0, 0.18), (1.0, 0.5), (1.0, 0.8), (1.0, 1.0)):
            row, u, v = [], [], []
            for a in angles:
                x, y = oval((SLAB[0] + grow, SLAB[1] + grow), a, 2.3)
                gap = math.exp(-((x + 0.01) / 0.17) ** 2) if y < 0 and not lace else 0.0
                reach = share
                hang = fall * drop * (1 - 0.55 * gap) * (1 + 0.20 * math.sin(5 * a + 1) + 0.10 * math.sin(13 * a))
                if lace and fall == 1.0:
                    hang += 0.007 * abs(math.sin(60 * a))
                flare = fall * 0.020 * (0.8 + math.sin(23 * a + 0.6) + 0.5 * math.sin(41 * a))
                crest = 0.020 * gap * np.clip((share - 0.7) / 0.3, 0, 1) * (1 - fall)
                n = math.hypot(x, y)
                row.append((x * (reach + flare / n), y * (reach + flare / n), z + lift + crest - hang))
                u.append(x * (reach + hang / n))
                v.append(y * (reach + hang / n))
            rows.append(row)
            us.append(u)
            vs.append(v)
        mb.grid(rows, np.array(us), np.array(vs), mat, flip=True)

    layer(0.0020, 0.016, 0.128, LINEN, lace=True)
    layer(0.0070, 0.026, 0.112, GOLD_DAMASK)
    put(finish(mb, 60), 0, ALTAR_Y)


def ambo():
    """Upright bronze wedge: rough front with a wide channel, sloping desk, two plain short columns at the front corners."""
    mb, rng = kit.MeshBuilder("Fit_Ambo"), np.random.default_rng(31)
    depth = AMBO_BACK - AMBO_FRONT
    rough = waves(rng, 6, 18, 70)

    def bumps(u, v):
        return sum(p * math.sin(f * u + q + 0.7 * f * v * math.sin(w)) for f, q, p, w, _ in rough) / 6

    def front(x, z):
        share = z / AMBO_H
        edge = min((AMBO_HALF - abs(x)) / 0.02, 1.0) * min((AMBO_H - z) / 0.02, 1.0)
        bow = 0.035 * math.sin(math.pi * share) + 0.030 * share
        channel = 0.045 * np.clip((x + 0.045) / 0.02, 0, 1) * np.clip((0.195 - x) / 0.02, 0, 1) * np.clip((1.02 - z) / 0.10, 0, 1)
        folds = 0.020 * np.clip((0.78 - abs(z - 0.62)) / 0.3, 0, 1) * drapery(1.3 * x, z, [(24, 1, 1, 3, 0)], [(70, 2, 1, 4, 1), (110, 0, 0.7, 6, 2)]) * (x < 0.19) * (x > -0.04)
        return bow + (0.004 * bumps(x, z) + channel - folds) * edge

    xs, zs = np.linspace(-AMBO_HALF, AMBO_HALF, 47), np.linspace(0.001, AMBO_H, 52)
    mb.grid([[(x, front(x, z), z) for x in xs] for z in zs], xs, zs, BRONZE)
    ts = np.linspace(0, 1, 24)

    def side(t, share):
        z = share * (AMBO_H + (AMBO_BACK_H - AMBO_H) * t)
        y0 = front(-AMBO_HALF, z)
        edge = min(t / 0.05, (1 - t) / 0.05, (1 - share) / 0.03, 1.0)
        return -AMBO_HALF - (0.006 + 0.010 * bumps(3 * t, z) + 0.016 * drapery(t, z, [(9, 2, 1, 4, 0)], [(23, 0, 1, 5, 1), (41, 1, 0.8, 8, 2)])) * edge, y0 + (depth - y0) * t, max(z, 0.001)

    shares = np.linspace(0, 1, 32)
    with mirrored(mb):
        mb.grid([[side(t, h) for t in ts[::-1]] for h in shares], ts * depth, shares * AMBO_H, BRONZE)
        column = [(0.052, 0.050), *swelling(0.058, 0.050, 0.072, 5), (0.046, 0.076), (0.045, 0.300), (0.042, 0.560), (0.046, 0.566), (0.056, 0.580), (0.056, 0.594), (0.0, 0.596)]
        block(mb, 0.195, 0.325, -0.070, 0.05, 0.001, 0.050, BRONZE, 0.005)
        turned(mb, column, BRONZE, 24, centre=(0.258, -0.012))
    top = [(-AMBO_HALF, front(-AMBO_HALF, AMBO_H), AMBO_H), (AMBO_HALF, front(AMBO_HALF, AMBO_H), AMBO_H), (AMBO_HALF, depth, AMBO_BACK_H), (-AMBO_HALF, depth, AMBO_BACK_H)]
    mb.polygon(top, BRONZE)
    back = [(AMBO_HALF, depth, 0.001), (-AMBO_HALF, depth, 0.001), (-AMBO_HALF, depth, AMBO_BACK_H), (AMBO_HALF, depth, AMBO_BACK_H)]
    mb.polygon(back, BRONZE)
    block(mb, -0.24, 0.24, depth - 0.030, depth + 0.012, AMBO_BACK_H - 0.005, AMBO_BACK_H + 0.040, BRONZE, 0.005)
    put(finish(mb, 48), AMBO_X, AMBO_FRONT)
    microphone()


def microphone():
    mb = kit.MeshBuilder("Fit_Ambo_Microphone")
    x, y = AMBO_X - 0.215, AMBO_FRONT + 0.16
    z = AMBO_H - 0.075
    tube(mb, [(x, y, z - 0.02), (x, y, z + 0.13)], 0.0085, "plastic_black", 10)
    tube(mb, curve([(x, y, z + 0.12), (x - 0.004, y + 0.01, z + 0.22), (x - 0.03, y + 0.05, z + 0.262), (x - 0.055, y + 0.10, z + 0.250)], 6), 0.0042, "plastic_black", 8)
    tube(mb, [(x - 0.052, y + 0.092, z + 0.252), (x - 0.074, y + 0.135, z + 0.240)], [0.0125, 0.0135], "plastic_black", 10)
    cable = curve([(x, y + 0.02, z + 0.005), (x - 0.06, y + 0.01, z + 0.012), (AMBO_X - 0.335, y + 0.02, z - 0.06), (AMBO_X - 0.352, y + 0.05, 0.95), (AMBO_X - 0.350, y - 0.01, 0.60),
                   (AMBO_X - 0.352, y + 0.06, 0.30), (AMBO_X - 0.350, y + 0.10, Z_PLATFORM + 0.03), (AMBO_X - 0.42, y + 0.16, Z_PLATFORM + 0.006), (AMBO_X - 0.47, y + 0.08, Z_PLATFORM + 0.006),
                   (AMBO_X - 0.45, y - 0.04, Z_PLATFORM + 0.006), (AMBO_X - 0.38, y + 0.04, Z_PLATFORM + 0.006), (AMBO_X - 0.37, y + 0.32, Z_PLATFORM + 0.006), (AMBO_X - 0.30, y + 0.85, Z_PLATFORM + 0.006)], 7)
    tube(mb, cable, 0.0036, LINEN, 6)
    stand(mb, 50)


def paschal_column():
    """Plain grey marble shaft on a white Attic base, with a flat bronze pan and a black socket."""
    mb = kit.MeshBuilder("Fit_PaschalColumn")
    block(mb, -0.205, 0.205, -0.205, 0.205, 0.001, 0.085, WHITE, 0.006)
    base = [(0.176, 0.085), *swelling(0.186, 0.086, 0.150, 7), (0.160, 0.152), (0.160, 0.160)]
    base += [(0.160 - 0.016 * math.sin(math.pi * k / 7), 0.160 + 0.036 * k / 7) for k in range(1, 7)]
    base += [(0.156, 0.198), (0.156, 0.206), *swelling(0.164, 0.207, 0.250, 6), (0.136, 0.252), (0.136, 0.268), (0.128, 0.276)]
    turned(mb, base, WHITE, 40)
    angles, zs = np.linspace(0, 2 * math.pi, 41), np.linspace(0.274, 2.330, 6)
    rows = []
    for z in zs:
        share = (z - zs[0]) / (zs[-1] - zs[0])
        r = 0.127 - 0.017 * share ** 1.4
        rows.append(np.stack([r * np.sin(angles), -r * np.cos(angles), np.full(41, z)], axis=1))
    mb.grid(rows, angles * 0.12, zs, BIGIO)
    turned(mb, [(0.110, 2.330), (0.118, 2.334), (0.121, 2.342), (0.118, 2.350), (0.112, 2.356), (0.112, 2.392), (0.0, 2.392)], BIGIO, 40)
    turned(mb, [(0.112, 2.390), (0.130, 2.392), (0.160, 2.400), (0.182, 2.410), (0.183, 2.416), (0.178, 2.418), (0.120, 2.410), (0.064, 2.410)], IRON, 48)
    turned(mb, [(0.064, 2.408), (0.066, 2.416), (0.058, 2.424), (0.052, 2.440), (0.051, 2.545), (0.058, 2.552), (0.062, 2.562), (0.062, 2.576), (0.056, 2.582), (0.045, 2.582), (0.045, 2.530), (0.0, 2.530)], IRON, 32)
    put(finish(mb, 40), -3.55, 18.18, Z_PLATFORM, 4)


def easel_icon():
    """Dark red panel with a simplified figure of mother and child on a stand under a striped hanging."""
    mb = kit.MeshBuilder("Fit_EaselIcon")
    w, z0, z1, y = 0.260, 0.895, 1.965, -0.060
    with moved(mb, at(0, 0, 0, tilt=-5)):
        block(mb, -w, w, y - 0.022, y, z0, z1, "plastic_black", 0.003)
        rail(mb, rectangle(-w + 0.010, w - 0.010, z0 + 0.010, z1 - 0.010), [(0.0, 0.0), (0.0025, 0.0005), (0.0025, 0.0045), (0.0, 0.005)], "steel_brushed", y - 0.022)
        figure(mb, w - 0.022, z0 + 0.022, z1 - 0.022, y - 0.0225)
        hanging(mb, w, z0)
    for x in (-0.22, 0.22):
        tube(mb, [(x, 0.030, 0.001), (x * 0.95, 0.075, 1.0), (x * 0.9, 0.130, 1.80)], 0.014, WALNUT, 6)
    tube(mb, [(0, 0.42, 0.001), (0, 0.16, 1.55)], 0.014, WALNUT, 6)
    put(finish(mb, 44), 3.30, 18.06, Z_PLATFORM, -10)


@contextmanager
def finer(mb, factor):
    """Texture of everything built inside is factor times smaller than its real scale."""
    first = len(mb.uvs)
    yield mb
    mb.uvs[first:] = [(u * factor, v * factor) for u, v in mb.uvs[first:]]


def figure(mb, w, z0, z1, y):
    """Own flat silhouette: halo, veil, faces and hands as thin inlaid layers, without the design of the original."""
    def shape(points, mat, depth, smooth=5):
        loop = curve([*points, points[0]], smooth)[:-1]
        with finer(mb, 0.15 if mat == "terracotta_aged" else 1.0):
            plate(mb, loop, y - depth, y, mat, 0.0008)

    mb.polygon([(x, y - 0.0006, z) for x, z in rectangle(-w, w, z0, z1)], "marble_rosso", uv_offset=(0.3, 0.2))
    middle = z1 - 0.215
    halo = [(0.150 * math.cos(a) - 0.01, middle + 0.150 * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 41)[:-1]]
    plate(mb, halo, y - 0.0016, y, "velvet_red", 0.0006)
    plate(mb, [(-0.01 + 0.132 * math.cos(a), middle + 0.132 * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 41)[:-1]], y - 0.0024, y, "terracotta_aged", 0.0006)
    shape([(-0.205, z0 + 0.02), (0.190, z0 + 0.02), (0.200, z0 + 0.30), (0.120, middle - 0.16), (0.095, middle + 0.02), (0.030, middle + 0.118), (-0.060, middle + 0.112), (-0.112, middle + 0.01), (-0.130, middle - 0.16), (-0.200, z0 + 0.34)], "plastic_black", 0.0036)
    shape([(-0.052, middle + 0.045), (-0.010, middle + 0.070), (0.036, middle + 0.045), (0.034, middle - 0.030), (-0.006, middle - 0.082), (-0.046, middle - 0.030)], "terracotta_aged", 0.0046)
    shape([(0.020, z0 + 0.22), (0.150, z0 + 0.20), (0.168, middle - 0.24), (0.140, middle - 0.155), (0.070, middle - 0.165), (0.040, middle - 0.27)], "velvet_red", 0.0048)
    shape([(0.072, middle - 0.120), (0.105, middle - 0.098), (0.136, middle - 0.120), (0.130, middle - 0.172), (0.102, middle - 0.196), (0.076, middle - 0.172)], "terracotta_aged", 0.0060)
    shape([(-0.080, z0 + 0.300), (0.020, z0 + 0.345), (0.110, z0 + 0.330), (0.104, z0 + 0.296), (0.010, z0 + 0.290), (-0.070, z0 + 0.262)], "terracotta_aged", 0.0062)


def hanging(mb, w, top):
    """Striped woven cloth from the foot of the panel to the platform."""
    stripes = [(0.0, RED_DAMASK), (0.075, "leather_dark"), (0.095, GOLD_DAMASK), (0.125, RED_DAMASK), (0.205, GOLD_DAMASK), (0.222, "leather_dark"), (0.300, "leather_dark"), (0.318, GOLD_DAMASK),
               (0.340, RED_DAMASK), (0.420, GOLD_DAMASK), (0.450, "leather_dark"), (0.470, RED_DAMASK), (0.540, RED_DAMASK)]
    zs = np.linspace(0.02, top + 0.004, 9)

    def point(x, z):
        share = 1 - z / top
        return x * (1 + 0.05 * share), -0.066 - 0.030 * share - 0.006 * share * math.sin(26 * x + 2 * share), z

    for (a, mat), (b, _) in zip(stripes, stripes[1:]):
        xs = np.linspace(a - 0.27, b - 0.27, 4)
        mb.grid([[point(x, z) for x in xs] for z in zs], xs, zs, mat)
        mb.grid([[point(x, z) for x in xs] for z in zs], xs, zs, mat, flip=True)
    block(mb, -w - 0.01, w + 0.01, -0.082, 0.02, top - 0.018, top + 0.002, WALNUT, 0.003)


def brazier():
    """Wrought-iron tripod with scrolled S legs, flat brass bowl and an inner ring."""
    mb = kit.MeshBuilder("Fit_Brazier")
    main = np.vstack([spiral((0.225, 0.225), 0.012, 0.036, 330, -1.0, 12), curve([(0.186, 0.215), (0.150, 0.250), (0.080, 0.330), (0.040, 0.420), (0.050, 0.500), (0.110, 0.548)], 5)])
    for turn in (20, 140, 260):
        with moved(mb, at(turn=turn)):
            tube(mb, [(0, -o, z) for o, z in main], 0.0085, IRON, 7)
            tube(mb, [(0, -o, z) for o, z in curve([(0.215, 0.205), (0.232, 0.130), (0.212, 0.050), (0.200, 0.012)], 5)], 0.0085, IRON, 7)
            inner = np.vstack([spiral((0.105, 0.085), 0.010, 0.030, 60, 1.0, 12), curve([(0.122, 0.112), (0.160, 0.070), (0.206, 0.060)], 4)])
            tube(mb, [(0, -o, z) for o, z in inner], 0.0070, IRON, 6)
            ball(mb, (0, -0.200, 0.0105), 0.0105, IRON, 6, 10)
            hook = np.vstack([curve([(0.120, 0.548), (0.180, 0.560), (0.205, 0.545)], 4), spiral((0.192, 0.530), 0.018, 0.006, 40, -1.1, 10)])
            tube(mb, [(0, -o, z) for o, z in hook], 0.0065, IRON, 6)
    tube(mb, [(0.112 * math.cos(a), 0.112 * math.sin(a), 0.548) for a in np.linspace(0, 2 * math.pi, 33)[:-1]], 0.0075, IRON, 6, up=(0, 0, 1), closed=True)
    bowl = [(0.0, 0.556), (0.120, 0.556), (0.170, 0.566), (0.210, 0.582), (0.224, 0.592), (0.226, 0.598), (0.220, 0.602), (0.200, 0.606), (0.172, 0.612), (0.166, 0.610), (0.150, 0.592), (0.110, 0.580), (0.0, 0.578)]
    turned(mb, bowl, BRONZE, 48)
    turned(mb, [(0.070, 0.578), (0.070, 0.606), (0.066, 0.610), (0.060, 0.606), (0.058, 0.580)], BRASS, 32)
    turned(mb, [(0.058, 0.590), (0.0, 0.592)], "void_dark", 24)
    for side in (-1, 1):
        ring = [(side * (0.226 + 0.020 * math.sin(a)), 0.026 * math.cos(a), 0.602 + 0.006 * math.sin(a)) for a in np.linspace(0, math.pi, 11)]
        tube(mb, ring, 0.0048, IRON, 6)
        for y in (-0.026, 0.026):
            ball(mb, (side * 0.222, y, 0.606), 0.0085, IRON, 6, 8)
    put(finish(mb, 48), 3.28, 17.52, Z_PLATFORM, 15)


def iron_stand_mesh():
    """Twisted square rod with a knot, small toothed pan and three curled feet."""
    mb = kit.MeshBuilder("Fit_IronStand")
    zs = np.linspace(0.175, 0.965, 200)
    rings = []
    for z in zs:
        a = 2 * math.pi * 15 * (z - zs[0]) / (zs[-1] - zs[0])
        rings.append([(0.0125 * math.cos(a + k * math.pi / 2), 0.0125 * math.sin(a + k * math.pi / 2), z) for k in range(4)])
    skin(mb, rings, IRON)
    for z, r in ((0.182, 0.022), (0.560, 0.019), (0.955, 0.018)):
        ball(mb, (0, 0, z), r, IRON, 6, 14, flat=0.75)
    foot = curve([(0.004, 0.185), (0.030, 0.196), (0.066, 0.188), (0.084, 0.155), (0.078, 0.105), (0.086, 0.050), (0.116, 0.016), (0.140, 0.012), (0.146, 0.022)], 4)
    for turn in (0, 120, 240):
        with moved(mb, at(turn=turn)):
            tube(mb, [(0, -o, z) for o, z in foot], 0.0095, IRON, 7)
    turned(mb, [(0.012, 0.960), (0.040, 0.972), (0.072, 0.976), (0.076, 0.980)], IRON, 32)
    turned(mb, [(0.074, 0.978), (0.077, 1.003), (0.073, 1.003), (0.070, 0.984), (0.0, 0.980)], IRON, 72, lambda a, share: 1 + 0.02 * np.sign(np.sin(18 * a)))
    return finish(mb, 40)


def iron_stands():
    mesh = iron_stand_mesh()
    spots = [(-3.42, 19.36), (-3.13, 19.44), (-2.98, 19.10), (2.98, 19.42), (3.16, 19.08), (3.44, 19.38)]
    for index, (x, y) in enumerate(spots):
        put(mesh, x, y, 0.0, index * 47 + 10, name=f"{mesh.name}_{index + 1}")


def red_stool_mesh():
    """Bench-like stool: two board legs with a curved cut, a stretcher and a cushion."""
    mb = kit.MeshBuilder("Fit_RedStool")
    leg = curve([(-0.130, 0.0), (-0.110, 0.060), (-0.092, 0.20), (-0.098, 0.34), (-0.112, 0.430)], 5)
    arch = [(0.070 * math.cos(a), 0.075 * math.sin(a)) for a in np.linspace(math.pi, 0, 11)]
    outline = [*leg[::-1], *arch, *[(-x, z) for x, z in leg]]
    for x, side in ((-0.158, -1), (0.158, 1)):
        with moved(mb, at(x, 0, 0.001, turn=90)):
            plate(mb, outline[::-1], -0.014, 0.014, WALNUT, 0.003, back=True)
    block(mb, -0.15, 0.15, -0.014, 0.014, 0.120, 0.165, WALNUT, 0.003)
    block(mb, -0.190, 0.190, -0.140, 0.140, 0.428, 0.458, WALNUT, 0.005)
    cushion(mb, 0.196, 0.146, 0.456, 0.528, VELVET)
    return finish(mb, 40)


def cushion(mb, x, y, z0, z1, mat):
    """Padded seat: rounded box with a crowned top."""
    count = 14
    rows = []
    for a in np.linspace(-0.5, 0.5, 9):
        rows.append((abs(math.cos(math.pi * a)) ** 0.35, a + 0.5))
    side = [(1.0, 0.0), (1.012, 0.25), (1.015, 0.5), (1.0, 0.72), (0.96, 0.86), (0.86, 0.95), (0.6, 0.99), (0.3, 1.0), (0.0, 1.0)]
    angles = np.linspace(0, 2 * math.pi, 4 * count + 1)
    points, us, vs = [], [], []
    for share, height in side:
        plan = np.array([oval((x * share, y * share), a, 9 - 5 * height) if share else (0.0, 0.0) for a in angles])
        points.append(np.column_stack([plan, np.full(len(plan), z0 + (z1 - z0) * height)]))
        us.append(plan[:, 0] * (1 + 0.3 * (1 - height)))
        vs.append(plan[:, 1] * (1 + 0.3 * (1 - height)))
    mb.grid(points, np.array(us), np.array(vs), mat)


def lily_mesh(name, seed, height, leaves, pot, spread=360.0):
    """Peace lily: arching stalks with folded lance-shaped leaves in a plain pot. spread: arc round the front that the leaves fill."""
    mb, rng = kit.MeshBuilder(name), np.random.default_rng(seed)
    r = 0.072 if height < 0.6 else 0.125
    h = r * 1.85
    turned(mb, [(0.0, 0.001), (r * 0.74, 0.001), (r * 0.76, 0.008), (r * 0.97, h * 0.86), (r * 1.06, h * 0.86), (r * 1.08, h), (r * 0.98, h), (r * 0.94, h * 0.88), (0.0, h * 0.90)], pot, 28)
    for k in range(leaves):
        turn = spread * (k * 0.381966 % 1 - 0.5) + rng.uniform(-10, 10)
        ring = (k + 0.5) / leaves
        lean = 0.25 + 0.95 * ring + rng.uniform(-0.1, 0.1)
        stalk = height * rng.uniform(0.42, 0.62) * (1 - 0.25 * ring)
        length, width = height * rng.uniform(0.44, 0.60), height * rng.uniform(0.085, 0.118)
        foot = r * 0.45 * ring
        knee = (foot + stalk * math.sin(lean * 0.55), h * 0.88 + stalk * math.cos(lean * 0.55))
        path = [knee]
        heading = lean * 0.8
        for _ in range(8):
            heading += rng.uniform(0.10, 0.24)
            path.append((path[-1][0] + length / 8 * math.sin(heading), path[-1][1] + length / 8 * math.cos(heading)))
        with moved(mb, at(turn=turn)):
            tube(mb, curve([(0, -foot, h * 0.86), (0, -(foot + knee[0]) / 2 + 0.008, (h * 0.88 + knee[1]) / 2 + 0.01), (0, -knee[0], knee[1])], 3), 0.0028 * height / 0.45, LEAF, 4)
            blade(mb, [(0.012 * math.sin(6 * i / 8 + seed), -o, z) for i, (o, z) in enumerate(path)], width, LEAF, fold=rng.uniform(0.10, 0.30), uv=(rng.uniform(0, 1), rng.uniform(0, 1)), upright=True)
    return finish(mb, 60)


def plants():
    small = [lily_mesh("Fit_Plant_Small_A", 3, 0.50, 26, POT, 235), lily_mesh("Fit_Plant_Small_B", 8, 0.47, 24, POT, 235)]
    large = [lily_mesh("Fit_Plant_Large_A", 21, 0.84, 32, "stucco_white"), lily_mesh("Fit_Plant_Large_B", 34, 0.78, 30, "stucco_white")]
    for index, (x, turn) in enumerate(((-1.62, 6), (-0.50, -9), (0.47, 11), (1.63, -5))):
        put(small[index % 2], x, 19.335, Z_LEDGE + 0.002, turn, name=f"Fit_Plant_Altar_{index + 1}")
    for index, (x, y, z, turn) in enumerate(((-2.12, 17.93, STEP_TOPS[0], 40), (2.14, 17.92, STEP_TOPS[0], 200), (4.33, 17.86, 0.0, 95), (4.62, 17.18, 0.0, 300))):
        put(large[index % 2], x, y, z + 0.002, turn, name=f"Fit_Plant_Floor_{index + 1}")


def build():
    platform()
    bronze_altar()
    ambo()
    candles.torches([(-3.92, 13.52, 0.0005, 0.22, 8), (-3.66, 14.36, Z_PLATFORM + 0.0005, 0.26, -12)])
    paschal_column()
    easel_icon()
    brazier()
    iron_stands()
    stool = red_stool_mesh()
    put(stool, -4.80, 18.38, 0.0, 6, name="Fit_RedStool_L")
    put(stool, 4.80, 18.40, 0.0, -9, name="Fit_RedStool_R")
    plants()
