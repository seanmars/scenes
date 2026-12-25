"""What stands on the floor of the royal tomb: bronze wreath for Umberto I, flower shield, gilded wreath, vase, guard platforms, register."""

import math

import numpy as np

import kit
from parts.fit_kit import at, block, curve, moved, plate, raised_letters, spiral
from parts.fit_ornament import ball, blade, lobed, petal, tube, turned
from parts.fit_west_crest import arms_shield
from parts.fit_west_kit import (
    BLUE_PETAL, BRASS, BRONZE, CHERRY, IRON, LEAF, LINEN, OAK, RED_PETAL, ROMAN, TOMB, TRAVERTINE, WALNUT, WEATHERED, band,
    leaf, polished, put, rose, stand,
)

RING_Z, RING_R, TUBE_R = 0.815, 0.375, 0.094
WREATH_PLACE, WREATH_TURN = (1.17, 24.62), 14.0
SHIELD_PLACE, SHIELD_LEAN = (-1.24, 24.55), 9.0
DRY_PLACE, DRY_LEAN = (0.0, 25.62), 8.0
VASE_PLACE = (0.0, 22.05)
PLATFORMS = [(-3.52, 20.45, 2.0), (-2.06, 20.86, -1.5), (1.98, 20.86, 1.0), (3.42, 20.46, -2.5)]
LECTERN_PLACE, LECTERN_TURN = (4.45, 20.50), 12.0

DARK_LETTER, STALK = "marble_bigio", "leaf_green"
FLAG_GREEN = "felt_green"
GOLD_LEAF, GOLD_BERRY = "leaf_dry_gold", "gilt_bronze"
YELLOW_PETAL = "petal_yellow"
CARPET = "carpet_grey"


def ring_point(angle, r=RING_R, out=0.0):
    """Point of the standing ring. angle: degrees clockwise from the top."""
    a = math.radians(angle)
    return np.array([r * math.sin(a), -out, RING_Z + r * math.cos(a)])


def dressed_ring(mb, rng):
    """Bay leaves on the left, oak leaves with acorns on the right half of the ring."""
    loop = [ring_point(a) for a in np.linspace(0, 360, 49)[:-1]]
    tube(mb, loop, TUBE_R * 0.86, BRONZE, 12, closed=True)
    for half, stations in ((-1, 21), (1, 26)):
        for k in range(stations):
            angle = half * (176 - 170 * (k + 0.5) / stations)
            count = 7 if half < 0 else 6
            for j in range(count):
                t = 2 * math.pi * (j + 0.5 * (k % 2)) / count
                a = math.radians(angle)
                radial = np.array([math.sin(a), 0, math.cos(a)]) * math.cos(t) + np.array([0, -1, 0]) * math.sin(t)
                along = np.array([math.cos(a), 0, -math.sin(a)]) * -half
                root = ring_point(angle) + radial * TUBE_R * 0.84
                if half < 0:
                    spine = [root, root + along * 0.035 + radial * 0.014, root + along * 0.080 + radial * 0.018, root + along * 0.125 + radial * 0.010]
                    band(mb, spine, np.cross(along, radial), 0.030 * np.array([0.35, 1.0, 0.72, 0.0]), BRONZE, 0.001, section=0.007, front_only=True)
                elif (j + k) % 2:
                    ball(mb, root + radial * 0.008, 0.021 * rng.uniform(0.9, 1.15), BRONZE, 4, 7)
                    ball(mb, root + radial * 0.018 + along * 0.010, 0.013, BRONZE, 3, 6)
                else:
                    t7 = np.linspace(0, 1, len(OAK))[:, None]
                    spine = root + along * 0.105 * t7 + radial * 0.030 * np.sin(math.pi * t7)
                    band(mb, spine, np.cross(along, radial), 0.036 * np.array(OAK), BRONZE, 0.001, section=0.008, front_only=True)


def ring_bindings(mb):
    """Crossed bands that tie the ring at four places."""
    for angle in (58, 124, 236, 302, 180):
        for skew in (-7.0, 7.0):
            turns = np.linspace(-0.25, 1.25, 13) * math.pi
            path = []
            for t in turns:
                a = angle + skew * math.cos(t)
                base, r = ring_point(a), TUBE_R + 0.022
                radial = np.array([math.sin(math.radians(a)), 0, math.cos(math.radians(a))])
                path.append(base + radial * r * math.cos(t) + np.array([0, -1, 0]) * r * math.sin(t))
            a = math.radians(angle)
            band(mb, path, (math.cos(a), 0, -math.sin(a)), 0.018, BRONZE, 0.003)


def ribbon_with_text(mb, side, text):
    """Ribbon that hangs from the arms to the foot of the ring with raised letters along it."""
    top, foot = np.array([side * 0.030, -0.060, RING_Z + 0.300]), np.array([side * 0.120, -0.066, RING_Z - 0.300])
    t = np.linspace(0, 1, 13)
    path = top + (foot - top) * t[:, None]
    path[:, 0] += side * 0.012 * np.sin(t * math.pi)
    direction = (foot - top) / np.linalg.norm(foot - top)
    band(mb, path, (-direction[2], 0, direction[0]), np.interp(t, [0, 0.1, 1], [0.022, 0.034, 0.044]), BRONZE, 0.004)
    slope = math.degrees(math.atan2(-direction[2], abs(direction[0])))
    middle = (top + foot) / 2
    with moved(mb, at(middle[0] + side * 0.012, middle[1] - 0.006, middle[2], roll=slope if side < 0 else -slope)):
        raised_letters(mb, text, ROMAN, 0.034, 0.0, -0.017, BRONZE, depth=0.004, spacing=1.18, resolution=1)
    flap = curve([(side * 0.050, -0.064, RING_Z + 0.165), (side * 0.110, -0.074, RING_Z + 0.175), (side * 0.140, -0.060, RING_Z + 0.140)], 4)
    band(mb, flap, (0, -0.2, 1), 0.026, BRONZE, 0.003)


def umberto_crest(mb):
    with moved(mb, at(0, -0.092, RING_Z + 0.300)):
        arms_shield(mb, 0.130, 0.150, 0.014, pitch=0.012)
    crown = [(0.048, 0.0), (0.056, 0.006), (0.056, 0.016), (0.046, 0.022), (0.050, 0.040), (0.066, 0.056), (0.068, 0.066), (0.050, 0.072), (0.028, 0.074), (0.0, 0.074)]
    turned(mb, [(r, RING_Z + 0.462 + z) for r, z in crown], BRONZE, 24, lobed(8, 0.06), centre=(0, -0.050))
    z = RING_Z + 0.536
    for a, b in (((0, 0), (0, 0.038)), ((-0.014, 0.024), (0.014, 0.024))):
        tube(mb, [(a[0], -0.050, z + a[1]), (b[0], -0.050, z + b[1])], 0.0040, BRONZE, 6)


def curled_ends(mb):
    """Large ribbon ends that roll over the feet of the wreath."""
    for side in (-1, 1):
        for points, width in (
            ([(0.04, 0.340), (0.13, 0.260), (0.24, 0.170), (0.34, 0.180), (0.40, 0.270), (0.46, 0.245), (0.47, 0.180)], 0.062),
            ([(0.03, 0.330), (0.07, 0.250), (0.10, 0.160), (0.18, 0.110), (0.25, 0.150)], 0.056),
        ):
            path = curve([(side * x, -0.050, z) for x, z in points], 6)
            t = np.linspace(0, 1, len(path))
            path[:, 1] -= 0.045 * np.sin(t * 9.5) + 0.03 * t
            across = np.stack([0.35 * np.sin(t * 7), -0.75 - 0.2 * np.cos(t * 8), 0.75 * np.cos(t * 6.5)], axis=1)
            band(mb, path, across, width * np.interp(t, [0, 0.25, 1], [0.45, 1.0, 0.92]), BRONZE, 0.004, section=0.014)


def umberto_wreath():
    mb, rng = kit.MeshBuilder("Fit_VE2_UmbertoWreath"), np.random.default_rng(86)
    dressed_ring(mb, rng)
    ring_bindings(mb)
    ribbon_with_text(mb, -1, "A S. M. UMBERTO I")
    ribbon_with_text(mb, 1, "RE D'ITALIA")
    umberto_crest(mb)
    curled_ends(mb)
    with moved(mb, at(0, -0.150, 0.045, tilt=-28)):
        plate(mb, [(-0.215, 0.0), (0.215, 0.0), (0.205, 0.115), (-0.205, 0.115)], -0.012, 0.0, BRONZE, 0.003, back=True)
        raised_letters(mb, "LE GUARDIE D'ONORE", ROMAN, 0.023, 0.0, 0.070, BRONZE, y=-0.012, depth=0.003, resolution=1)
        raised_letters(mb, "PER LA SUA TOMBA AL PANTHEON", ROMAN, 0.017, 0.0, 0.028, BRONZE, y=-0.012, depth=0.003, resolution=1)
    for x in (-0.150, 0.150):
        for y in (-0.170, 0.110):
            tube(mb, curve([(x * 0.8, -0.02, 0.330), (x, y * 0.55, 0.170), (x, y, 0.012)], 4), 0.013, BRONZE, 7)
            ball(mb, (x, y, 0.013), 0.018, BRONZE, 5, 9)
    stand(mb, TOMB, WREATH_PLACE, 0.0062, (-math.sin(math.radians(WREATH_TURN)), -math.cos(math.radians(WREATH_TURN))), 52.0)


HEAD_W, HEAD_H = 0.275, 0.750


def shield_half(z):
    """Half width of the flower shield at height z above its foot."""
    return HEAD_W * (0.52 + 0.48 * min(1.0, (z / 0.24)) ** 0.6)


def bloom(mb, centre, r, mat, rng, turn):
    """Carnation: folded rings of fringed petals."""
    count = 2 * int(rng.integers(7, 9))
    angles = np.linspace(0, 2 * math.pi, count + 1)
    with moved(mb, at(*centre, turn=turn + rng.uniform(-22, 22), tilt=rng.uniform(-22, 22), roll=rng.uniform(0, 360))):
        previous = None
        for index, (share, lift) in enumerate(((1.0, 0.24), (0.64, 0.30), (0.74, 0.66), (0.34, 0.62), (0.40, 0.94), (0.0, 0.70))):
            jag = np.where(np.arange(count + 1) % 2, 1.0, 0.0) * (share > 0)
            wave = rng.uniform(-0.10, 0.10, count + 1)
            wave[-1] = wave[0]
            radius = r * share * (1 - 0.24 * jag + wave * (share > 0))
            height = r * (lift + 0.24 * jag * share)
            around = angles + 0.21 * (index // 2)
            row = np.stack([radius * np.cos(around), -height, radius * np.sin(around)], axis=1)
            if previous is not None:
                mb.grid([previous, row], angles * r, [index * 0.4 * r, (index + 1) * 0.4 * r], mat)
            previous = row


def flower_shield():
    """Savoy shield of carnations with a border of blue roses on an iron easel; a sheet-metal crown floats above it."""
    mb, rng = kit.MeshBuilder("Fit_VE2_FlowerShield"), np.random.default_rng(93)
    border, step = 0.066, 0.052
    rows = np.arange(0.075, HEAD_H - 0.055, step * 0.86)
    for index, z in enumerate(rows):
        half = shield_half(z) - border
        for x in np.arange(-half, half + 0.001, step) + (index % 2) * step * 0.45:
            if abs(x) > half + 0.004:
                continue
            white = abs(x) < 0.040 or abs(z - 0.435) < 0.040
            spot = (x + rng.uniform(-0.005, 0.005), -0.050 - 0.028 * (1 - (x / HEAD_W) ** 2), z + rng.uniform(-0.005, 0.005))
            bloom(mb, spot, 0.041, LINEN if white else RED_PETAL, rng, 55 * x)
    outline = [(shield_half(z) - 0.022, z) for z in np.linspace(0.085, HEAD_H - 0.030, 12)]
    spots = [(side * x, z) for x, z in outline for side in (-1, 1)] + [(x, 0.030) for x in np.linspace(-0.13, 0.13, 6)] + [(x, HEAD_H - 0.012) for x in np.linspace(-0.215, 0.215, 8)]
    for x, z in spots:
        rose(mb, (x, -0.040, z), 0.035, BLUE_PETAL, rng, turn=55 * x)
        away = math.atan2(z - 0.40, x)
        for _ in range(3):
            a = away + rng.uniform(-0.8, 0.8)
            leaf(mb, (x, -0.018, z), (x + 0.092 * math.cos(a), -0.026 - rng.uniform(0, 0.02), z + 0.092 * math.sin(a)), 0.024, LEAF, 0.014, steps=3)
    back = [(shield_half(z) - 0.030, z) for z in np.linspace(0.02, HEAD_H - 0.01, 9)]
    plate(mb, back + [(-x, z) for x, z in back[::-1]], -0.022, 0.0, LEAF, 0.004, back=True)
    wire_crown(mb, HEAD_H + 0.085)
    lean = at(0, 0, 0.700, tilt=-SHIELD_LEAN)
    mb.verts = [tuple(lean @ kit.Vector(v)) for v in mb.verts]
    front = (0.18, -1)
    stand(mb, TOMB, SHIELD_PLACE, 0.0, front, 62.0)
    easel(front)


def wire_crown(mb, z):
    """Openwork crown of thin gilt sheet on a wire."""
    tube(mb, [(0, -0.006, HEAD_H - 0.05), (0, -0.006, z + 0.03)], 0.002, IRON, 5)
    angles = np.linspace(0, 2 * math.pi, 41)
    loop = lambda r, h: [(r * math.sin(a), -0.006 - 0.75 * r * math.cos(a), z + h) for a in angles]
    for low, high, r0, r1 in ((0.0, 0.007, 0.082, 0.083), (0.026, 0.033, 0.088, 0.090)):
        rows = [loop(r0, low), loop(r1, high)]
        mb.grid(rows, angles * 0.085, [0, 0.007], BRASS)
        mb.grid([[(p[0] * 0.98, p[1], p[2]) for p in row] for row in rows], angles * 0.085, [0, 0.007], BRASS, flip=True)
    for k in range(20):
        a = 2 * math.pi * k / 20
        for shift in (-0.10, 0.10):
            tube(mb, [(0.083 * math.sin(a), -0.006 - 0.062 * math.cos(a), z + 0.006), (0.088 * math.sin(a + shift), -0.006 - 0.066 * math.cos(a + shift), z + 0.028)], 0.0016, BRASS, 4)
        tall = 0.034 if k % 4 == 0 else 0.016
        ball(mb, (0.094 * math.sin(a), -0.006 - 0.071 * math.cos(a), z + 0.036 + tall), 0.0048, BRASS, 3, 6)
        tube(mb, [(0.090 * math.sin(a), -0.006 - 0.068 * math.cos(a), z + 0.030), (0.094 * math.sin(a), -0.006 - 0.071 * math.cos(a), z + 0.034 + tall)], 0.0018, BRASS, 4)


def easel(front):
    """Black iron tripod with curled feet and curled rests."""
    mb = kit.MeshBuilder("Fit_VE2_Easel")
    for side in (-1, 1):
        coil = [(side * (0.270 + p[0]), -0.115, 0.042 + p[1]) for p in spiral((0, 0), 0.030, 0.008, -90, 1.2, 14)]
        tube(mb, [(side * 0.120, 0.060, 1.150), (side * 0.205, -0.030, 0.640), (side * 0.255, -0.105, 0.060), *coil], 0.0055, IRON, 7)
        rest = [(side * (0.215 + p[0]), -0.135, 0.745 + p[1]) for p in spiral((0, 0), 0.022, 0.006, 200, -1.2, 12)]
        tube(mb, [(side * 0.198, -0.035, 0.690), (side * 0.198, -0.110, 0.688), *rest], 0.0050, IRON, 6)
    tube(mb, [(0, 0.075, 1.150), (0, 0.260, 0.600), (0, 0.415, 0.050), (0, 0.428, 0.018), (0, 0.445, 0.0072), (0, 0.465, 0.0085), (0, 0.480, 0.020)], 0.0055, IRON, 7)
    for a, b in (((-0.206, -0.032, 0.630), (0.206, -0.032, 0.630)), ((-0.244, -0.086, 0.200), (0.244, -0.086, 0.200)), ((-0.122, 0.060, 1.140), (0.122, 0.060, 1.140)), ((0, -0.086, 0.200), (0, 0.376, 0.200))):
        tube(mb, [a, b], 0.0045, IRON, 6)
    stand(mb, TOMB, SHIELD_PLACE, 0.0, front)


def dry_wreath():
    """Oval cushion of gilded laurel with gold berries, a fringe of palm tips and a tricolour ribbon, on three green poles."""
    mb, rng = kit.MeshBuilder("Fit_VE2_DryWreath"), np.random.default_rng(90)
    a, b, middle = 0.400, 0.500, 1.545
    for _ in range(740):
        t, share = rng.uniform(0, 2 * math.pi), math.sqrt(rng.uniform(0.0, 1.0))
        x, z = a * share * math.sin(t), b * share * math.cos(t)
        out = 0.060 + 0.120 * (1 - share**2) ** 0.5
        spread = rng.normal(0, 0.55, 2)
        direction = np.array([0.9 * x / a + spread[0], -0.75, 0.9 * z / b + spread[1]])
        direction *= rng.uniform(0.055, 0.085) / np.linalg.norm(direction)
        root = np.array([x, -out, middle + z])
        leaf(mb, root, root + direction, 0.0145, GOLD_LEAF, 0.004, steps=2)
        if rng.random() < 0.30:
            ball(mb, root + direction * 0.95, 0.0085, GOLD_BERRY, 3, 6)
    turned_cushion(mb, a, b, middle)
    for k in range(40):
        t = 2 * math.pi * (k + rng.uniform(-0.3, 0.3)) / 40
        if abs(math.cos(t)) > 0.985 and math.cos(t) < 0:
            continue
        reach = rng.uniform(0.13, 0.21) * (1.25 if math.cos(t) < -0.55 else 1.0)
        palm_tip(mb, (a * 0.92 * math.sin(t), -0.045, middle + b * 0.92 * math.cos(t)), t, reach, rng)
    tricolour(mb, middle + b - 0.10)
    lean = at(0, 0, 0, tilt=-DRY_LEAN)
    mb.verts = [tuple(lean @ kit.Vector(v)) for v in mb.verts]
    for start, end in (((-0.22, -0.02, 1.15), (-0.47, -0.30, 0.001)), ((0.16, -0.02, 1.15), (0.27, -0.34, 0.001)), ((0.0, 0.12, 1.70), (0.10, 0.36, 0.001))):
        tube(mb, [start, end], 0.0105, STALK, 8)
    stand(mb, TOMB, DRY_PLACE, 0.0035, smooth_angle=62.0)


def turned_cushion(mb, a, b, middle):
    """Straw body under the leaves."""
    angles = np.linspace(0, 2 * math.pi, 33)
    rows = [[(a * s * math.cos(t), -d, middle + b * s * math.sin(t)) for t in angles] for s, d in ((0.96, 0.0), (1.0, 0.045), (0.80, 0.115), (0.45, 0.160), (0.0, 0.175))]
    mb.grid(rows, angles * a, [0, 0.05, 0.16, 0.32, 0.5], GOLD_LEAF)
    mb.polygon([(a * 0.96 * math.cos(t), 0.0, middle + b * 0.96 * math.sin(t)) for t in angles[:-1]], GOLD_LEAF, flip=True)


def palm_tip(mb, root, angle, reach, rng):
    """Dry palm tip that points outward: a rib with narrow leaflets."""
    x, y, z = root
    out = np.array([math.sin(angle), -0.10, math.cos(angle)])
    side = np.array([math.cos(angle), 0, -math.sin(angle)])
    base = np.array(root)
    for k in range(7):
        start = base + out * reach * k / 9
        for sign in (-1, 1):
            tip = start + out * reach * 0.55 + side * sign * reach * (0.34 - 0.035 * k) + (0, -rng.uniform(0, 0.02), 0)
            leaf(mb, start, tip, 0.0062, GOLD_LEAF, 0.003, steps=2)


def tricolour(mb, top):
    """Green, white and red ribbon: two short loops and two long ends."""
    for side in (-1, 1):
        t = np.linspace(0, 1, 21)
        path = np.stack([side * (0.020 + 0.265 * t**1.25), np.interp(t, [0, 0.45, 1], [-0.232, -0.292, -0.205]) - 0.008 * np.sin(9 * t), top - 0.02 - 0.80 * t], axis=1)
        loop = curve([(side * 0.005, -0.225, top - 0.03), (side * 0.030, -0.262, top + 0.050), (side * 0.060, -0.205, top + 0.075), (side * 0.045, -0.185, top + 0.010)], 5)
        for strand in (path, loop):
            for shift, mat in ((-0.036, FLAG_GREEN), (0.0, LINEN), (0.036, RED_PETAL)):
                band(mb, strand + (shift * side * -1 if side > 0 else shift, 0, 0), (1, 0, 0.10 * side), 0.018, mat, 0.0008)
    ball(mb, (0, -0.240, top - 0.015), 0.030, RED_PETAL, 6, 10)


VASE = [(0.0, 0.0), (0.082, 0.0), (0.086, 0.006), (0.086, 0.018), (0.070, 0.028), (0.040, 0.040), (0.028, 0.054), (0.026, 0.064), (0.038, 0.072), (0.040, 0.080), (0.032, 0.090)]
VASE_BODY = [(0.032, 0.090), (0.052, 0.110), (0.082, 0.180), (0.112, 0.290), (0.130, 0.390), (0.132, 0.420), (0.126, 0.438)]
VASE_NECK = [(0.126, 0.438), (0.136, 0.446), (0.136, 0.456), (0.118, 0.474), (0.076, 0.496), (0.062, 0.516), (0.062, 0.540), (0.080, 0.566), (0.112, 0.584), (0.118, 0.592), (0.114, 0.602), (0.100, 0.604), (0.074, 0.590), (0.056, 0.540), (0.0, 0.520)]


def soldier_king_vase():
    """Fluted bronze amphora with scroll handles on a stepped stone; the lilies change with the season."""
    mb = kit.MeshBuilder("Fit_VE2_Vase")
    turned(mb, VASE, BRONZE, 40)
    turned(mb, VASE_BODY, BRONZE, 96, lambda angles, share: 1 - 0.085 * math.sin(math.pi * min(share * 1.06, 1)) ** 0.5 * (1 - np.abs(np.cos(12 * angles)) ** 0.7))
    turned(mb, VASE_NECK, BRONZE, 40)
    for side in (-1, 1):
        path = curve([(side * 0.112, 0, 0.452), (side * 0.168, 0, 0.500), (side * 0.176, 0, 0.580), (side * 0.140, 0, 0.632), (side * 0.104, 0, 0.624), (side * 0.108, 0, 0.592)], 6)
        tube(mb, path, 0.0125, BRONZE, 9)
        ball(mb, (side * 0.118, 0, 0.604), 0.017, BRONZE, 5, 9)
    stand(mb, TOMB, VASE_PLACE, 0.262)
    stone = kit.MeshBuilder("Fit_VE2_VasePlinth")
    block(stone, -0.260, 0.260, -0.225, 0.225, 0.001, 0.135, TRAVERTINE, 0.004)
    block(stone, -0.190, 0.190, -0.165, 0.165, 0.1345, 0.261, TRAVERTINE, 0.004)
    raised_letters(stone, "AL RE SOLDATO", ROMAN, 0.034, 0.0, 0.185, DARK_LETTER, y=-0.165, depth=0.0008, resolution=1, width=0.330)
    raised_letters(stone, "LE GUARDIE D'ONORE", ROMAN, 0.034, 0.0, 0.080, DARK_LETTER, y=-0.225, depth=0.0008, resolution=1, width=0.480)
    raised_letters(stone, "1869 - 1969", ROMAN, 0.032, 0.0, 0.026, DARK_LETTER, y=-0.225, depth=0.0008, resolution=1, width=0.230)
    stand(stone, TOMB, VASE_PLACE)
    bouquet()


def bouquet():
    mb, rng = kit.MeshBuilder("Fit_VE2_Lilies"), np.random.default_rng(1869)
    foot = np.array([0.0, 0.0, 0.10])
    for k in range(9):
        a = 2.399 * k
        spread = 0.055 + 0.155 * math.sqrt((k + 0.4) / 9)
        tip = foot + (spread * math.cos(a), spread * math.sin(a), rng.uniform(0.26, 0.42) - 0.3 * spread)
        stem = curve([(0.30 * tip[0], 0.30 * tip[1], -0.03), (0.55 * tip[0], 0.55 * tip[1], 0.12), tuple(tip)], 4)
        tube(mb, stem, 0.0042, STALK, 5)
        out = np.array([math.cos(a) * 0.9, math.sin(a) * 0.9 - 0.25, 0.75])
        lily(mb, tip, out / np.linalg.norm(out), 0.105 * rng.uniform(0.88, 1.08), LINEN, rng)
        for share in (0.25, 0.45, 0.6, 0.75, 0.9):
            p = np.array(stem[int(share * (len(stem) - 1))])
            b = a + rng.uniform(-1.6, 1.6)
            reach = rng.uniform(0.13, 0.20)
            blade(mb, [p, p + (0.45 * reach * math.cos(b), 0.45 * reach * math.sin(b), 0.060), p + (reach * math.cos(b), reach * math.sin(b), 0.022)], 0.019, STALK, across=(-math.sin(b), math.cos(b), 0))
    for k, (x, y) in enumerate(((-0.075, -0.060), (0.010, -0.100), (0.082, -0.066))):
        with moved(mb, at(x, y, 0.045 - 0.012 * (k == 1), tilt=-38, turn=600 * x)):
            for petal_index in range(14):
                t = 2 * math.pi * petal_index / 14
                petal(mb, (0.010 * math.cos(t), 0.010 * math.sin(t)), (0.042 * math.cos(t), 0.042 * math.sin(t)), 0.0085, 0.006, YELLOW_PETAL, steps=3, across=3)
            ball(mb, (0, -0.004, 0), 0.012, YELLOW_PETAL, 4, 8)
    stand(mb, TOMB, VASE_PLACE, 0.262 + 0.550, smooth_angle=62.0)


def lily(mb, centre, axis, r, mat, rng):
    """Open lily: six recurved petals round the stamens."""
    side = np.cross(axis, (0, 0, 1.0))
    side /= np.linalg.norm(side)
    up = np.cross(side, axis)
    phase = rng.uniform(0, 1)
    for k in range(6):
        a = phase + k * math.pi / 3
        out = side * math.cos(a) + up * math.sin(a)
        width = 0.30 if k % 2 else 0.22
        spine = [centre - axis * 0.45 * r, centre + out * 0.28 * r + axis * 0.10 * r, centre + out * 0.72 * r + axis * 0.38 * r, centre + out * 1.05 * r + axis * 0.18 * r]
        blade(mb, curve(spine, 2), width * r, mat, across=np.cross(axis, out), fold=0.35)
        tube(mb, [centre, centre + axis * 0.60 * r + out * 0.12 * r], 0.0016, mat, 4)
        ball(mb, centre + axis * 0.62 * r + out * 0.125 * r, 0.0042, "leather_dark", 3, 5)


def guard_platforms():
    """Low wooden boxes with a grey carpet on which the guards of honour stand."""
    mb = kit.MeshBuilder("Fit_VE2_GuardPlatform")
    half, deep = 0.465, 0.340
    block(mb, -half, half, -deep, deep, 0.001, 0.152, CHERRY, 0.004, uv=(0.3, 0.1))
    for x in (-half - 0.0004, half - 0.0216):
        block(mb, x, x + 0.022, -deep - 0.002, -deep + 0.010, 0.003, 0.150, CHERRY, 0.001, grain="z")
    block(mb, -half + 0.006, half - 0.006, -deep + 0.006, deep - 0.006, 0.1515, 0.160, CARPET, 0.003)
    mesh = polished(mb)
    for x, y, turn in PLATFORMS:
        t = math.radians(turn)
        put(mesh, TOMB, (x, y), 0.0, (math.sin(t), -math.cos(t)))


def register():
    """Signature book of the guard: fluted column piece, stone slab, sloping glazed desk with two open sheets."""
    mb = kit.MeshBuilder("Fit_VE2_Register")
    block(mb, -0.270, 0.270, -0.270, 0.270, 0.001, 0.100, WEATHERED, 0.005)
    block(mb, -0.225, 0.225, -0.225, 0.225, 0.0995, 0.180, WEATHERED, 0.005)
    turned(mb, [(0.152, 0.1795), (0.152, 0.800)], "marble_giallo_pale", 120, lambda angles, share: 1 - 0.085 * np.abs(np.sin(10 * angles)) ** 0.55, upright=True)
    block(mb, -0.425, 0.425, -0.300, 0.300, 0.7995, 0.930, TRAVERTINE, 0.006)
    desk(mb)
    t = math.radians(LECTERN_TURN)
    stand(mb, TOMB, LECTERN_PLACE, 0.0, (-math.sin(t), -math.cos(t)))


def desk(mb):
    low, high, half, front, back = 0.985, 1.180, 0.375, -0.255, 0.255
    for x0, x1 in ((-half, -half + 0.022), (half - 0.022, half)):
        side = [(x0, front, 0.9305), (x0, back, 0.9305), (x0, back, high), (x0, front, low)]
        mb.polygon(side, WALNUT, x_dir=(0, 1, 0), flip=True)
        mb.polygon([(x1, y, z) for _, y, z in side], WALNUT, x_dir=(0, 1, 0))
        mb.polygon([(x0, front, low), (x1, front, low), (x1, back, high), (x0, back, high)], WALNUT, x_dir=(0, 1, 0))
    block(mb, -half, half, front, front + 0.022, 0.9305, low, WALNUT, 0.002)
    block(mb, -half, half, back - 0.022, back, 0.9305, high, WALNUT, 0.002)
    slope = math.degrees(math.atan2(high - low, back - front))
    with moved(mb, at(0, front, low, tilt=slope)):
        length = math.hypot(high - low, back - front)
        for y0, y1 in ((0.0, 0.045), (length - 0.045, length)):
            block(mb, -half - 0.006, half + 0.006, y0 - 0.004, y1, -0.002, 0.016, WALNUT, 0.003)
        for x0, x1 in ((-half - 0.006, -half + 0.045), (half - 0.045, half + 0.006)):
            block(mb, x0, x1, 0.045, length - 0.045, -0.002, 0.016, WALNUT, 0.003, grain="y")
        block(mb, -half + 0.02, half - 0.02, 0.020, length - 0.020, -0.040, -0.030, "leather_dark", 0.001)
        for x0, x1, mat in ((-0.245, -0.010, "paper_print"), (0.010, 0.250, LINEN)):
            block(mb, x0, x1, 0.090, 0.090 + 0.330, -0.030, -0.027, mat, 0.0005)
        for x in (-half + 0.010, half - 0.010):
            for y in (0.016, length - 0.016):
                ball(mb, (x, y, 0.016), 0.006, BRASS, 4, 8)


def build():
    for part in (umberto_wreath, flower_shield, dry_wreath, soldier_king_vase, guard_platforms, register):
        part()
