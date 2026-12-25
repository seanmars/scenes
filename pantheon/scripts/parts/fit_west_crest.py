"""Bronze group below the plate of the royal tomb: bracket with dentils, antique shield with the arms of Savoy, crown and two palms."""

import math

import numpy as np

import kit
from parts import cladding as cl
from parts.fit_kit import at, block, curve, mirrored, moved, plate, run_length
from parts.fit_ornament import ball, blade, disc, lobed, petal, rosette, swelling, tube, turned
from parts.fit_west_kit import BRONZE, TOMB, put, solid, stand
from parts.fit_west_plate import FRONT_Y, WALL_Y, Z_PLATE

BRACKET_HALF = 1.10
SHIELD_FOOT, SHIELD_Y = 2.26, FRONT_Y + 0.02
LOWER_EDGE = [(0.0, 0.0), (0.268, 0.050), (0.526, 0.160), (0.755, 0.345), (0.872, 0.585), (0.880, 0.800), (0.842, 0.905), (0.775, 0.960)]
UPPER_EDGE = [(0.0, 0.705), (0.125, 0.690), (0.250, 0.625), (0.420, 0.580), (0.565, 0.640), (0.655, 0.775), (0.690, 0.905)]
RIM_D = 0.052


def bracket():
    """Moulded block that carries the plate from the wall."""
    c, y = cl.Cladding("Fit_VE2_Bracket"), FRONT_Y + 0.12
    half, back, low, high = BRACKET_HALF, WALL_Y - 0.15, 2.60, Z_PLATE[0]
    ogee = [(-0.075 + 0.045 * math.sin(t), high - 0.140 + 0.045 * (1 - math.cos(t))) for t in np.linspace(0.2, 1.57, 6)]
    steps = [(-0.20, low), (-0.20, 3.044), (-0.106, 3.046), (-0.106, 3.060), (-0.09, 3.062), (-0.09, 3.150), (-0.075, 3.160), *ogee, (-0.022, 3.210), (0.0, 3.214), (0.0, high)]
    c.course(steps, cl.PlanPath([(-half, back), (-half, y), (half, y), (half, back)]), 0.0, BRONZE)
    inner = half - 0.20
    c.mb.polygon([(-inner, back, low), (inner, back, low), (inner, y + 0.20, low), (-inner, y + 0.20, low)], BRONZE)
    for x in np.arange(-half + 0.125, half - 0.14, 0.074):
        block(c.mb, x, x + 0.044, y + 0.114, y + 0.21, 2.955, 3.043, BRONZE, 0.004, skip="Y")
    for x in np.arange(-half + 0.075, half - 0.07, 0.030):
        ball(c.mb, (x, y + 0.050, 3.180), 0.0095, BRONZE, 4, 7)
    put(solid(c.mb, 40.0), TOMB)


def even(points, count):
    path = curve(points, 8)
    run = run_length(path)
    return np.stack([np.interp(np.linspace(0, run[-1], count), run, path[:, k]) for k in (0, 1)], axis=1)


def bulge(x, z):
    """The antique shield is domed: highest in the middle, falling to the rim."""
    return RIM_D + 0.155 * max(0.0, 1 - (x / 0.98) ** 2) * (0.72 + 0.28 * math.sin(math.pi * min(max(z / 0.95, 0.0), 1.0)))


def on_shield(x, z, lift=0.0):
    return x, -bulge(x, z) - lift, z


def pelta():
    """Crescent shield with rolled rim, lion heads on the horns, sprays of oak and laurel on the field."""
    mb = kit.MeshBuilder("Fit_VE2_Pelta")
    low, high = even(LOWER_EDGE, 22), even(UPPER_EDGE, 22)
    low, high = (np.vstack([side[:0:-1] * (-1, 1), side]) for side in (low, high))
    shares = np.linspace(0, 1, 11)
    mb.grid([[on_shield(*p) for p in low + (high - low) * t] for t in shares], low[:, 0], shares * 0.7, BRONZE)
    outline = np.vstack([low, high[::-1]])
    closed = np.vstack([outline, outline[:1]])
    mb.grid([[(x, 0.06, z) for x, z in closed], [on_shield(x, z) for x, z in closed]], run_length(closed), [0, 0.2], BRONZE)
    tube(mb, [on_shield(x, z) for x, z in outline], 0.024, BRONZE, 10, closed=True)
    inner = np.vstack([low + (high - low) * 0.085, (high + (low - high) * 0.085)[::-1]])
    tube(mb, [on_shield(x, z, 0.002) for x, z in inner], 0.009, BRONZE, 6, closed=True)
    lion_horns(mb)
    field_sprays(mb)
    laurel_ring(mb)
    stand(mb, TOMB, (0, SHIELD_Y), SHIELD_FOOT, smooth_angle=50)


def lion_horns(mb):
    """Tips of the crescent that grow into lion heads looking inward."""
    with mirrored(mb):
        neck = curve([(0.800, 0.020, 0.600), (0.815, -0.030, 0.740), (0.812, -0.055, 0.850), (0.785, -0.064, 0.915), (0.745, -0.066, 0.945)], 6)
        tube(mb, neck, np.interp(np.linspace(0, 1, len(neck)), [0, 0.4, 0.75, 1], [0.040, 0.070, 0.070, 0.058]), BRONZE, 14)
        with moved(mb, at(0.735, -0.070, 0.935, roll=8)):
            for centre, r in (((0, 0, 0), 0.062), ((-0.052, -0.004, -0.018), 0.036), ((-0.040, -0.002, -0.044), 0.024), ((-0.084, -0.004, -0.008), 0.011)):
                ball(mb, centre, r, BRONZE, 8, 14)
            for y in (-0.036, 0.034):
                ball(mb, (-0.038, y, 0.018), 0.011, BRONZE, 5, 8)
                tube(mb, [(-0.060, y * 0.8, 0.030), (-0.020, y * 1.2, 0.034)], 0.007, BRONZE, 5)
                ball(mb, (0.020, y * 1.35, 0.048), 0.016, BRONZE, 5, 8)
            for ring, (r, count) in enumerate(((0.060, 9), (0.080, 11))):
                for a in np.linspace(-2.3, 2.3, count):
                    base = np.array([0.012 + 0.022 * ring, -r * math.sin(a) * 0.9, r * math.cos(a) * 0.9])
                    out = base * (1.0, 1.25, 1.25)
                    blade(mb, [base, out + (0.030, 0, 0), out + (0.066, 0, -0.012)], 0.016, BRONZE, across=(0, math.cos(a), math.sin(a)))


SPRAYS = ([(0.32, 0.26), (0.44, 0.36), (0.56, 0.50), (0.70, 0.70)], [(0.34, 0.42), (0.42, 0.47), (0.50, 0.54)], [(0.46, 0.28), (0.60, 0.40), (0.74, 0.60)])


def field_sprays(mb):
    """Oak on the left, laurel on the right half of the field, in low relief."""
    rng = np.random.default_rng(9)
    for side in (-1, 1):
        for points in SPRAYS:
            path = curve([(side * x, z) for x, z in points], 5)
            tube(mb, [on_shield(x, z) for x, z in path], 0.0045, BRONZE, 5)
            for k in range(1, len(path) - 1):
                x, z = path[k]
                heading = math.atan2(*(path[k + 1] - path[k - 1])[::-1])
                for sign in (-1, 1):
                    a, size = heading + sign * rng.uniform(0.55, 0.95), rng.uniform(0.050, 0.068)
                    root, tip = np.array(on_shield(x, z, 0.003)), np.array(on_shield(x + size * math.cos(a), z + size * math.sin(a), 0.006))
                    middle = (root + tip) / 2 - (0, 0.010, 0)
                    blade(mb, [root, middle, tip], 0.017 if side > 0 else 0.022, BRONZE, across=(math.sin(a), 0, -math.cos(a)))
                    if side < 0 and rng.random() < 0.3:
                        ball(mb, middle, 0.010, BRONZE, 4, 7)


def laurel_ring(mb):
    """Laurel round the oval of the arms."""
    for k, a in enumerate(np.linspace(0, 2 * math.pi, 53)[:-1]):
        x, z = 0.292 * math.sin(a), 0.330 + 0.352 * math.cos(a)
        if z > 0.665:
            continue
        p = np.array(on_shield(x, z, 0.012 if k % 2 else 0.006))
        q = np.array(on_shield(0.292 * math.sin(a + 0.16), 0.330 + 0.352 * math.cos(a + 0.16), 0.010))
        blade(mb, [p, (p + q) / 2 - (0, 0.016, 0), q], 0.022, BRONZE, across=(math.sin(a), 0, math.cos(a)))


def arms_shield(mb, width, height, d, cross=0.27, pitch=0.0115, mat=BRONZE):
    """Savoy shield: plain cross on finely ribbed quarters. Its foot is at z = 0, its back at y = 0."""
    w, h, arm = width / 2, height, cross * width / 2
    right = [(0.12 * w, 0.020 * h), (0.80 * w, 0.055 * h), (0.96 * w, 0.095 * h), (w, 0.17 * h), (w, h)]
    plate(mb, [(0, 0), *right, *[(-x, z) for x, z in right[::-1]]], -d, 0.0, mat, 0.006)
    middle, front, back = 0.55 * h, -d - 0.016, -d + 0.004
    plate(mb, [(-arm, 0.03 * h), (arm, 0.03 * h), (arm, h - 0.004), (-arm, h - 0.004)], front, back, mat, 0.004)
    for x0, x1 in ((-w + 0.004, -arm + 0.002), (arm - 0.002, w - 0.004)):
        plate(mb, [(x0, middle - arm), (x1, middle - arm), (x1, middle + arm), (x0, middle + arm)], front, back, mat, 0.004)
    for x in np.arange(arm + 0.012, w - 0.006, pitch):
        for z0, z1 in ((0.07 * h + 0.08 * h * (x / w) ** 3, middle - arm - 0.004), (middle + arm + 0.004, h - 0.010)):
            for side in (-x, x):
                tube(mb, [(side, -d - 0.001, z0), (side, -d - 0.001, z1)], 0.32 * pitch, mat, 4)


def royal_crown(mb, width, mat=BRONZE):
    """Closed royal crown: jewelled band, leaves and pearls, eight pearled arches, orb and cross. Stands on z = 0."""
    r = width * 0.36
    turned(mb, [(0.90 * r, -0.004), (1.04 * r, 0.0), (1.08 * r, 0.05 * r), (1.02 * r, 0.10 * r), (1.02 * r, 0.42 * r), (1.09 * r, 0.47 * r), (1.09 * r, 0.54 * r), (1.0 * r, 0.56 * r), (0.90 * r, 0.50 * r)], mat, 32)
    cap = [(0.98 * r, 0.52 * r), (1.16 * r, 0.86 * r), (1.18 * r, 1.18 * r), (0.92 * r, 1.46 * r), (0.46 * r, 1.58 * r), (0.0, 1.60 * r)]
    turned(mb, [tuple(p) for p in curve(cap, 3)], mat, 32, lobed(16, 0.06))
    for k in range(16):
        with moved(mb, at(turn=22.5 * k)), moved(mb, at(0, -1.03 * r, 0.26 * r)):
            if k % 2:
                ball(mb, (0, 0, 0), 0.085 * r, mat, 5, 9)
            else:
                disc(mb, [0.13 * r, 0.12 * r, 0.0], [0.0, 0.06 * r, 0.09 * r], mat, 10)
    for k in range(8):
        with moved(mb, at(turn=45 * k)):
            crown_arch(mb, r, mat)
        with moved(mb, at(turn=45 * k + 22.5)):
            tube(mb, [(0, -1.09 * r, 0.56 * r), (0, -1.12 * r, 0.76 * r)], 0.028 * r, mat, 4)
            ball(mb, (0, -1.13 * r, 0.82 * r), 0.080 * r, mat, 5, 8)
    ball(mb, (0, 0, 1.86 * r), 0.17 * r, mat, 8, 14)
    turned(mb, swelling(0.19 * r, 1.83 * r, 1.89 * r, 4), mat, 16)
    top = 2.02 * r
    for start, end in (((0, 0, top - 0.02 * r), (0, 0, top + 0.40 * r)), ((-0.15 * r, 0, top + 0.24 * r), (0.15 * r, 0, top + 0.24 * r))):
        tube(mb, [start, end], 0.040 * r, mat, 6)


def crown_arch(mb, r, mat):
    with moved(mb, at(0, -1.08 * r, 0.56 * r, tilt=10)):
        for dx, reach in ((-0.16, 0.34), (0.16, 0.34), (0.0, 0.50)):
            petal(mb, (dx * 0.3 * r, 0.0), (dx * 1.5 * r, reach * r), 0.12 * r, 0.10 * r, mat, steps=5)
    path = curve([(0, -1.10 * r, 0.60 * r), (0, -1.34 * r, 0.98 * r), (0, -1.24 * r, 1.42 * r), (0, -0.72 * r, 1.70 * r), (0, 0, 1.72 * r)], 4)
    tube(mb, path, 0.055 * r, mat, 4)
    for p in path[1:-1:2]:
        ball(mb, tuple(p * (1, 1.05, 1.02)), 0.082 * r, mat, 3, 6)


def arms():
    """Savoy arms on the middle of the shield with the crown above and the knob below."""
    mb = kit.MeshBuilder("Fit_VE2_Arms")
    with moved(mb, at(0, -0.215, 0.140, tilt=-3)):
        arms_shield(mb, 0.46, 0.46, 0.022)
    with moved(mb, at(0, -0.165, 0.690, tilt=-6)):
        royal_crown(mb, 0.44)
    with moved(mb, at(0, -0.175, 0.020)):
        rosette(mb, 0.050, 0.040, BRONZE, petals=8, segments=40)
    knob = [(0.0, -0.105), (0.022, -0.102), (0.036, -0.088), (0.050, -0.066), (0.052, -0.044), (0.040, -0.020), (0.026, 0.0)]
    turned(mb, knob, BRONZE, 28, lobed(9, 0.16), centre=(0, -0.13))
    stand(mb, TOMB, (0, SHIELD_Y), SHIELD_FOOT, smooth_angle=45)


RIB = [(-0.86, 0.02, -0.085), (-0.45, 0.0, -0.020), (0.0, 0.0, 0.055), (0.55, 0.0, 0.225), (1.20, 0.0, 0.500), (1.80, 0.0, 0.735), (2.36, 0.0, 0.880)]


def palm(side):
    """Palm branch from the crossed stems below the shield to the end of the plate."""
    mb, rng = kit.MeshBuilder(f"Fit_VE2_Palm_{'left' if side < 0 else 'right'}"), np.random.default_rng(31 + side)
    rib = curve(RIB, 8)
    t = np.linspace(0, 1, len(rib))
    tube(mb, rib * (side, 1, 1) + (0, 0.03 * side, 0), np.interp(t, [0, 0.03, 0.10, 0.4, 1], [0.050, 0.062, 0.040, 0.026, 0.006]), BRONZE, 9)
    for k, share in enumerate(np.linspace(0.34, 0.985, 58)):
        root = np.array([np.interp(share, t, rib[:, i]) for i in range(3)])
        ahead = [np.interp(min(share + 0.02, 1), t, rib[:, i]) - np.interp(share - 0.02, t, rib[:, i]) for i in (0, 2)]
        heading = math.atan2(ahead[1], ahead[0])
        reach = np.interp(share, [0.34, 0.5, 0.75, 1.0], [0.40, 0.56, 0.52, 0.26])
        for sign in (-1, 1):
            a = heading + sign * math.radians(np.interp(share, [0.34, 1.0], [38, 15]) + rng.uniform(-3, 3))
            size = reach * rng.uniform(0.92, 1.08) * (0.86 if sign > 0 else 1.0)
            direction = np.array([math.cos(a), 0, math.sin(a)]) * size
            bend = np.array([math.cos(heading), 0, math.sin(heading)]) * 0.10 * size
            out = 0.016 + 0.018 * (k % 3) + rng.uniform(0, 0.012)
            spine = np.array([root + direction * s + bend * s * s - (0, out * math.sin(math.pi * min(s + 0.15, 1)), 0) for s in (0, 0.25, 0.5, 0.75, 1.0)])
            blade(mb, spine * (side, 1, 1), 0.022, BRONZE, across=(-side * math.sin(a), 0, math.cos(a)), fold=0.55)
    stand(mb, TOMB, (0, FRONT_Y + 0.32), SHIELD_FOOT, smooth_angle=35)


def build():
    bracket()
    pelta()
    arms()
    palm(-1)
    palm(1)
