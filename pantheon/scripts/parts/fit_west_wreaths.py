"""Dado of the royal tomb: ten wreaths on their knobs, the memorial frame on its cushion, the grenade relief and the two wall crosses."""

import math

import numpy as np

import kit
from parts.fit_kit import at, block, curve, mirrored, moved, on_exedra_wall, plate, rail, raised_letters, rectangle, run_length
from parts.fit_ornament import ball, disc, frond, leafy_tube, petal, ribbon, tube, turned
from parts.fit_west_kit import (
    BRONZE, CHERRY, CURVE_R, CURVE_Y, IRON, OAK, ROMAN, TOMB, VELVET, WALNUT, WHITE, band, leaf, leaf_sheet, leaf_spine,
    put, rose, solid, stand,
)

DADO_D = 0.014
OCHRE, ENAMEL, RED_STONE = "moire_ochre", "linen_white", "porphyry_plain"
Z_KNOB = 1.895


def wall_angle(azimuth):
    """Angle on the curved wall, to the viewer's right, of the point that lies at an azimuth of the rotunda."""
    t = math.radians(TOMB - azimuth)
    reach = CURVE_Y * math.cos(t) + math.sqrt(CURVE_R**2 - (CURVE_Y * math.sin(t)) ** 2)
    return math.degrees(math.asin(reach * math.sin(t) / CURVE_R))


def flat_gap(width):
    """Distance from the wall in the middle of a flat board whose upright edges touch the curve."""
    return DADO_D + CURVE_R - math.sqrt(CURVE_R**2 - width * width / 4) + 0.001


def hang(mb, azimuth, z, width, smooth_angle=58.0):
    plan, front = on_exedra_wall(wall_angle(azimuth), flat_gap(width))
    return stand(mb, TOMB, plan, z, front, smooth_angle)


def knob_mesh():
    """Round bronze knob with rings on which a wreath hangs."""
    mb = kit.MeshBuilder("Fit_VE2_Knob")
    profile = [(0.038, 0.0), (0.040, 0.006), (0.036, 0.012), (0.022, 0.016), (0.018, 0.030), (0.030, 0.036), (0.041, 0.046), (0.044, 0.058), (0.040, 0.068), (0.030, 0.076), (0.022, 0.078), (0.018, 0.084), (0.0, 0.088)]
    disc(mb, *zip(*profile), BRONZE, 26)
    return solid(mb, 35.0)


def cut_board(w, h, cut):
    x, z = w / 2, h / 2
    if not cut:
        return rectangle(-x, x, -z, z)
    return [(-x + cut, -z), (x - cut, -z), (x, -z + cut), (x, z - cut), (x - cut, z), (-x + cut, z), (-x, z - cut), (-x, -z + cut)]


def board(mb, w, h, mat, cut=0.0, thick=0.022):
    first = len(mb.uvs)
    plate(mb, cut_board(w, h, cut), -thick, 0.0, mat, 0.004, back=True)
    if mat == OCHRE:
        mb.uvs[first:] = [(0.25 * u + 0.1 / kit.SIZE_M[mat], 0.25 * v) for u, v in mb.uvs[first:]]
    return at(0, -thick, 0)


def ellipse(a, b, count=64, start=0.0, end=360.0):
    """Points (x, z) of an ellipse, clockwise from the top."""
    return [(a * math.sin(t), b * math.cos(t)) for t in np.radians(np.linspace(start, end, count + 1))]


def arcs(a, b, gap=6.0, count=26):
    """Left and right branch of an oval wreath, both from the foot to the top."""
    left = [(-x, z) for x, z in ellipse(a, b, count, 180 - gap, gap)]
    return left, [(-x, z) for x, z in left]


def tablet(mb, w, h, mat=BRONZE, z=0.0, thick=0.008):
    plate(mb, [(x, zz + z) for x, zz in cut_board(w, h, 0.0)], -thick, 0.0, mat, 0.002)
    rail(mb, rectangle(-w / 2 + 0.006, w / 2 - 0.006, z - h / 2 + 0.006, z + h / 2 - 0.006), [(0.0, 0.0), (0.003, 0.002), (0.0, 0.004)], mat, y=-thick)


def ribbon_bow(mb, x, z, size, mat, y=-0.012):
    """Bow of a stiff ribbon: two open loops, a knot and two fluttering ends."""
    up, out = math.cos(math.radians(52)), math.sin(math.radians(52))
    with moved(mb, at(x, y, z)):
        for side in (-1, 1):
            loop = curve([(0, 0, 0), (side * 0.10, -0.06, 0.055), (side * 0.225, -0.09, 0.075), (side * 0.275, -0.09, 0.015), (side * 0.17, -0.06, -0.030), (0, -0.01, -0.010)], 5) * size
            band(mb, loop, (0.25 * side, -out, up), 0.046 * size, mat, 0.004 * size)
            end = curve([(0, -0.02, 0), (side * 0.10, -0.05, -0.075), (side * 0.20, -0.03, -0.100), (side * 0.38, -0.05, -0.200)], 6) * size
            t = np.linspace(0, 1, len(end))
            end[:, 1] -= 0.018 * size * np.sin(t * 11)
            band(mb, end, (0.45, -0.25, 0.80 * side), np.interp(t, [0, 0.3, 1], [0.024, 0.040, 0.046]) * size, mat, 0.004 * size)
        turned(mb, [(0.0, -0.046 * size), (0.030 * size, -0.040 * size), (0.040 * size, 0.0), (0.030 * size, 0.040 * size), (0.0, 0.046 * size)], mat, 12, centre=(0, -0.030 * size))


def oak_leaf(mb, base, tip, half_width, mat, rise):
    """Lobed leaf."""
    spine, side, _ = leaf_spine(base, tip, len(OAK), rise)
    leaf_sheet(mb, spine, side, half_width * np.array(OAK), 0.22, mat)


def twining(mb, path, mat, rng, length, half_width, spacing, depth=0.02, spread=32.0, lobed=False, berries=0.0, stem=0.006):
    """Branch along a plane path (x, z) with leaves to both sides and to the front, pointing along the path."""
    path = np.asarray(path, float)
    run = run_length(path)
    tube(mb, [(x, -depth, z) for x, z in path], stem, mat, 5)
    direction = np.gradient(path, axis=0)
    count = max(2, round(run[-1] / spacing))
    for k in range(count):
        distance = (k + 0.5) / count * run[-1] * 0.985
        x, z = (np.interp(distance, run, path[:, i]) for i in (0, 1))
        dx, dz = (np.interp(distance, run, direction[:, i]) for i in (0, 1))
        heading = math.atan2(dz, dx)
        for sign in (-1, 1, 0)[: 3 if k % 2 else 2]:
            turn = heading + sign * math.radians(spread + rng.uniform(-9, 9))
            size = length * rng.uniform(0.82, 1.12)
            out = depth + (0.45 * half_width if sign else 1.2 * half_width) + rng.uniform(-0.2, 0.3) * half_width
            tip = (x + size * math.cos(turn), -out, z + size * math.sin(turn))
            leaf_width, rise = half_width * rng.uniform(0.9, 1.1), 0.35 * half_width
            if lobed:
                oak_leaf(mb, (x, -depth, z), tip, leaf_width, mat, rise)
            else:
                leaf(mb, (x, -depth, z), tip, leaf_width, mat, rise, steps=3)
        if berries and rng.random() < berries:
            a = heading + rng.uniform(-1.4, 1.4)
            ball(mb, (x + 0.35 * length * math.cos(a), -depth - 0.9 * half_width, z + 0.35 * length * math.sin(a)), 0.20 * length, mat, 4, 7)


def laurel_boards():
    """Boards 2, 4 and 5: velvet or ochre cloth with an oval laurel wreath."""
    rng = np.random.default_rng(4)
    for number, azimuth, z, (w, h, cut), cloth, (a, b), lobed, plaque in (
        ("02", 98.5, 1.40, (0.62, 0.85, 0.0), VELVET, (0.195, 0.255), True, False),
        ("04", 95.0, 1.425, (0.65, 0.75, 0.165), VELVET, (0.185, 0.215), False, False),
        ("05", 92.7, 1.365, (0.65, 0.83, 0.050), OCHRE, (0.200, 0.225), False, True),
    ):
        mb = kit.MeshBuilder(f"Fit_VE2_Wreath_{number}")
        with moved(mb, board(mb, w, h, cloth, cut)):
            shift = at(0, 0, 0.035)
            with moved(mb, shift):
                left, right = arcs(a, b)
                twining(mb, left, BRONZE, rng, 0.082, 0.021, 0.048, lobed=lobed, berries=0.35)
                twining(mb, right, BRONZE, rng, 0.082, 0.021, 0.048, berries=0.35)
                if plaque:
                    tablet(mb, 0.20, 0.115)
            ribbon_bow(mb, 0.0, -b + 0.030, 0.62, BRONZE)
        hang(mb, azimuth, z, w)


def ring_wreath():
    """Number 1: large ring of bay leaves with crossed bands and a small scroll."""
    mb, rng = kit.MeshBuilder("Fit_VE2_Wreath_01"), np.random.default_rng(1)
    for r, size, depth in ((0.400, 0.115, 0.036), (0.350, 0.105, 0.018)):
        for side in arcs(r, r, 2.0, 34):
            twining(mb, side, BRONZE, rng, size, 0.026, 0.050, depth=depth, berries=0.2)
    for a in np.radians([48, 132, 228, 312]):
        for shift in (-0.11, 0.11):
            path = np.array([((0.375 + 0.112 * k) * math.sin(a + shift * k), -0.012 - 0.078 * math.cos(1.3 * k), (0.375 + 0.112 * k) * math.cos(a + shift * k)) for k in np.linspace(-1, 1, 11)])
            band(mb, path, (math.cos(a), 0, -math.sin(a)), 0.017, BRONZE, 0.003)
    with moved(mb, at(0.02, -0.105, -0.300, roll=6)):
        plate(mb, [(-0.105, -0.055), (0.105, -0.050), (0.100, 0.060), (-0.110, 0.055)], -0.006, 0.0, BRONZE, 0.002, back=True)
        for z in (-0.056, 0.060):
            tube(mb, [(-0.112, -0.008, z), (0.106, -0.008, z + 0.003)], 0.011, BRONZE, 12)
    hang(mb, 100.0, 1.40, 0.95)


def olive_wreath():
    """Number 3: small oval of olive leaves, straight on the marble."""
    mb, rng = kit.MeshBuilder("Fit_VE2_Wreath_03"), np.random.default_rng(33)
    left, right = arcs(0.165, 0.285)
    for side in (left, right):
        twining(mb, side, BRONZE, rng, 0.095, 0.015, 0.036, spread=36, berries=0.25)
    ribbon_bow(mb, 0.0, -0.275, 0.62, BRONZE)
    hang(mb, 97.0, 1.42, 0.45)


def open_wreath():
    """Number 6: laurel on the left, oak on the right, a curved plate with the month and long ribbon ends."""
    mb, rng = kit.MeshBuilder("Fit_VE2_Wreath_06"), np.random.default_rng(6)
    left, right = arcs(0.300, 0.415)
    twining(mb, left, BRONZE, rng, 0.125, 0.030, 0.050, berries=0.3, stem=0.009, depth=0.026)
    twining(mb, right, BRONZE, rng, 0.125, 0.038, 0.050, lobed=True, berries=0.3, stem=0.009, depth=0.026)
    with moved(mb, at(0.0, -0.055, -0.375)):
        band = curve([(-0.155, -0.020), (-0.08, 0.004), (0.08, 0.004), (0.155, -0.020)], 6)
        ribbon(mb, band, 0.052, 0.012, BRONZE, lift=0.030 * np.sin(np.linspace(0, math.pi, len(band))))
        raised_letters(mb, "LUGLIO", ROMAN, 0.028, 0.0, -0.008, BRONZE, y=-0.036, depth=0.004)
    for side in (-1, 1):
        path = curve([(side * 0.05, -0.420), (side * 0.20, -0.455), (side * 0.34, -0.425), (side * 0.49, -0.460)], 6)
        steps = np.arange(len(path))
        ribbon(mb, path, 0.045 - 0.0004 * steps, 0.010, BRONZE, lift=0.020 * (1 + np.sin(steps * 0.6)))
        for k in (0.4, 1.0):
            leaf(mb, (side * 0.03, -0.02, -0.42), (side * (0.10 + 0.16 * k), -0.03, -0.575), 0.028, BRONZE, 0.012)
    hang(mb, 88.0, 1.46, 0.78)


def rose_and_palm():
    """Number 7: rose stem on the left, a large palm leaf on the right, tablet and bow."""
    mb, rng = kit.MeshBuilder("Fit_VE2_Wreath_07"), np.random.default_rng(7)
    with moved(mb, board(mb, 0.68, 0.89, VELVET)):
        stem = curve([(-0.06, -0.300), (-0.215, -0.200), (-0.245, 0.010), (-0.170, 0.200), (-0.055, 0.285)], 6)
        twining(mb, stem, BRONZE, rng, 0.060, 0.019, 0.055, spread=48)
        for x, z in ((-0.215, -0.215), (-0.120, -0.290)):
            rose(mb, (x, -0.022, z), 0.042, BRONZE, rng)
        rib = curve([(0.050, -0.320), (0.165, -0.200), (0.222, 0.020), (0.190, 0.240), (0.090, 0.355)], 8)
        palm_leaf(mb, rib, 0.150, 34, rng)
        with moved(mb, at(0.02, -0.004, 0.030, roll=-3)):
            tablet(mb, 0.215, 0.135)
        ribbon_bow(mb, 0.030, -0.285, 0.72, BRONZE)
    hang(mb, 85.5, 1.376, 0.68)


def palm_leaf(mb, rib, reach, count, rng, mat=BRONZE):
    """Palm leaf in relief along a plane rib (x, z)."""
    t = np.linspace(0, 1, len(rib))
    tube(mb, [(x, -0.012, z) for x, z in rib], np.interp(t, [0, 1], [0.010, 0.003]), mat, 6)
    slope = np.gradient(rib, axis=0)
    for share in np.linspace(0.10, 0.99, count):
        x, z = (np.interp(share, t, rib[:, k]) for k in (0, 1))
        heading = math.atan2(np.interp(share, t, slope[:, 1]), np.interp(share, t, slope[:, 0]))
        size = reach * np.interp(share, [0.1, 0.35, 1.0], [0.55, 1.0, 0.45])
        for sign in (-1, 1):
            a = heading + sign * math.radians(np.interp(share, [0, 1], [48, 16]) + rng.uniform(-3, 3))
            leaf(mb, (x, -0.010, z), (x + size * math.cos(a), -0.006, z + size * math.sin(a)), 0.0095, mat, 0.016, steps=2)


def tablet_board():
    """Number 8: landscape board of mahogany with a text tablet under a laurel branch."""
    mb, rng = kit.MeshBuilder("Fit_VE2_Wreath_08"), np.random.default_rng(8)
    with moved(mb, board(mb, 0.69, 0.45, CHERRY)):
        rail(mb, rectangle(-0.330, 0.330, -0.210, 0.210), [(0.0, 0.0), (0.006, 0.003), (0.006, 0.010), (0.0, 0.014)], CHERRY)
        tablet(mb, 0.47, 0.225, z=-0.045, thick=0.012)
        twining(mb, curve([(-0.26, 0.095), (-0.05, 0.135), (0.22, 0.125)], 8), BRONZE, rng, 0.085, 0.019, 0.045, berries=0.4)
    hang(mb, 83.0, 1.46, 0.69)


DEDICATION = ["A", "VITTORIO EMANUELE II", "RE D'ITALIA", "PADRE DELLA PATRIA"]


def ivy_octagon():
    """Number 9: octagon of velvet with a thin ivy wreath and a white enamel label."""
    mb, rng = kit.MeshBuilder("Fit_VE2_Wreath_09"), np.random.default_rng(19)
    with moved(mb, board(mb, 0.93, 1.04, VELVET, cut=0.27)):
        for side in arcs(0.300, 0.350, 2.0, 34):
            twining(mb, side, IRON, rng, 0.052, 0.022, 0.050, spread=62, lobed=True, stem=0.005)
        ribbon_bow(mb, 0.0, -0.345, 0.50, IRON)
        plate(mb, [(-0.150, -0.075), (0.150, -0.075), (0.150, 0.085), (-0.150, 0.085)], -0.006, 0.0, ENAMEL, 0.002)
        for text, z, high in zip(DEDICATION, (0.058, 0.028, 0.002, -0.026), (0.011, 0.016, 0.012, 0.012)):
            raised_letters(mb, text, ROMAN, high, 0.0, z, "plastic_black", y=-0.0062, depth=0.0006, resolution=1)
    hang(mb, 81.0, 1.44, 0.93)


def rose_wreath():
    """Number 10: round laurel wreath with roses and a ribbon."""
    mb, rng = kit.MeshBuilder("Fit_VE2_Wreath_10"), np.random.default_rng(10)
    for r, size in ((0.345, 0.120), (0.300, 0.105)):
        for side in arcs(r, r * 1.04, 3.0, 30):
            twining(mb, side, BRONZE, rng, size, 0.028, 0.056, berries=0.2, depth=0.030 if r > 0.32 else 0.014)
    for a in np.radians([158, 180, 203, 30, 330]):
        rose(mb, (0.330 * math.sin(a), -0.055, 0.340 * math.cos(a)), 0.050, BRONZE, rng)
    ribbon_bow(mb, 0.0, -0.385, 0.75, BRONZE, y=-0.050)
    hang(mb, 79.8, 1.42, 0.88)


def knobs():
    mesh = knob_mesh()
    for azimuth, z in ((100.0, 1.855), (98.5, 1.90), (97.0, 1.80), (95.0, Z_KNOB), (92.7, Z_KNOB), (88.0, 1.850), (85.5, Z_KNOB), (83.0, 1.77), (81.0, 2.005), (79.8, 1.80)):
        plan, front = on_exedra_wall(wall_angle(azimuth), DADO_D)
        put(mesh, TOMB, plan, z, front)


def cross_outline(reaches, waist, neck, flare):
    """Cross with flaring arms, counter-clockwise. reaches: down, right, up, left."""
    points = []
    for (a, b), reach in zip(((0, -1), (1, 0), (0, 1), (-1, 0)), reaches):
        arm = [(0.55 * reach, -neck), (reach - 0.030, -flare), (reach, -flare - 0.008), (reach, flare + 0.008), (reach - 0.030, flare), (0.55 * reach, neck), (waist, waist)]
        points += [(a * r - b * s, b * r + a * s) for r, s in arm]
    return np.array(points)


def wall_crosses():
    """Bronze cross with flaring arms: raised border, sunk middle."""
    mb, across = kit.MeshBuilder("Fit_VE2_WallCross"), 0.525
    loop = cross_outline((0.600, across, 0.600, across), 0.062, 0.072, 0.112)
    plate(mb, loop, -0.052, 0.0, BRONZE, 0.008)
    rail(mb, [tuple(p) for p in loop * (0.965, 0.970)], [(0.0, 0.0), (0.016, 0.004), (0.020, 0.012), (0.014, 0.020), (0.0, 0.024)], BRONZE, y=-0.051)
    mesh = solid(mb, 38.0)
    for azimuth in (99.2, 80.8):
        plan, front = on_exedra_wall(wall_angle(azimuth), 0.012 + CURVE_R - math.sqrt(CURVE_R**2 - across**2))
        put(mesh, TOMB, plan, 4.50, front)


FRAME_X, FRAME_Z, FRAME_BORDER = 0.50, (0.245, 1.985), 0.120


def memorial_frame():
    """Mahogany frame with red velvet that stands on a carved cushion against the dado."""
    y = CURVE_Y + math.sqrt(CURVE_R**2 - FRAME_X**2) - 0.055
    mb, (z0, z1) = kit.MeshBuilder("Fit_VE2_MemorialFrame"), FRAME_Z
    border = [(0.0, 0.0), (0.075, 0.0), (0.088, 0.006), (0.092, 0.018), (0.080, 0.030), (0.070, 0.036), (0.066, 0.070), (0.056, 0.078), (0.060, 0.086), (0.060, 0.098), (0.044, 0.106), (0.030, FRAME_BORDER), (0.0, FRAME_BORDER)]
    rail(mb, rectangle(-FRAME_X, FRAME_X, z0, z1), border, WALNUT)
    x, low, high = FRAME_X - FRAME_BORDER, z0 + FRAME_BORDER, z1 - FRAME_BORDER
    mb.wall(kit.plane_map((0, -0.022, 0)), -x, x, low, high, VELVET, dx=5)
    block(mb, -FRAME_X - 0.022, FRAME_X + 0.022, -0.112, 0.0, z0 - 0.004, z0 + 0.052, WALNUT, 0.008)
    leaf_edge(mb, z0, z1)
    stand(mb, TOMB, (0, y))
    group = kit.MeshBuilder("Fit_VE2_MemorialGroup")
    with moved(group, at(0, -0.022, (low + high) / 2)):
        memorial_group(group)
    stand(group, TOMB, (0, y))
    cushion(y)


def leaf_edge(mb, z0, z1):
    """Carved leaves on the outer moulding, larger at the corners."""
    def carve(x, z, roll, size):
        with moved(mb, at(x, -0.086, z, roll=roll)):
            petal(mb, (-0.5 * size, 0.0), (0.5 * size, 0.0), 0.014, 0.010, WALNUT, steps=5)

    reach = FRAME_X - 0.021
    for x in np.linspace(-reach + 0.05, reach - 0.05, 15):
        carve(x, z1 - 0.021, 0, 0.056)
    for z in np.linspace(z0 + 0.10, z1 - 0.07, 26):
        for side in (-1, 1):
            carve(side * reach, z, 90, 0.056)
    with mirrored(mb):
        for z, sign in ((z0 + 0.075, 1), (z1 - 0.020, -1)):
            with moved(mb, at(reach, -0.088, z)):
                for dx, dz in ((-0.105, 0.0), (0.0, sign * 0.105), (-0.060, sign * 0.060)):
                    frond(mb, np.linspace((0, 0), (dx, dz), 9), 0.024, 0.018, WALNUT, lobes=3)


def cushion(y):
    """Carved dark wooden cushion under the frame, with folds and corner tufts."""
    mb = kit.MeshBuilder("Fit_VE2_MemorialCushion")
    us, vs = np.linspace(-1, 1, 41), np.linspace(-math.pi / 2, math.pi / 2, 15)
    points = []
    for v in vs:
        row = []
        for u in us:
            plump = (1 - abs(u) ** 6) ** 0.5
            half_z = 0.036 + 0.082 * plump * (0.93 + 0.07 * math.cos(9 * u))
            fold = 0.010 * math.sin(14 * u + 5 * math.sin(2.2 * v)) * math.cos(v)
            row.append((0.415 * u, -0.045 - (0.058 + 0.052 * plump) * math.cos(v) - fold, 0.121 + half_z * math.sin(v)))
        points.append(row)
    mb.grid(points, us * 0.41, vs * 0.12, WALNUT)
    for side in (-1, 1):
        for z in (0.075, 0.170):
            ball(mb, (side * 0.412, -0.062, z), 0.026, WALNUT, 6, 10)
        with moved(mb, at(side * 0.245, -0.158, 0.122, roll=side * 18)):
            for a in (-60, 0, 60):
                frond(mb, curve([(0, 0), (0.05 * math.sin(math.radians(a)), 0.05), (0.095 * math.sin(math.radians(a)), 0.070 * math.cos(math.radians(a)) + 0.01)], 4), 0.018, 0.016, WALNUT, lobes=2)
    block(mb, -0.440, 0.440, -0.130, 0.0, 0.001, 0.022, WALNUT, 0.005)
    stand(mb, TOMB, (0, y))


def memorial_group(mb):
    """Bronze trophy on the velvet: eagle in a wreath, tablet, parchment, palm and oak, helmet over crossed weapons."""
    rng = np.random.default_rng(78)
    with moved(mb, at(0, 0, 0.590)):
        ring = [(0.088 * math.sin(a), -0.030, 0.088 * math.cos(a)) for a in np.linspace(0, 2 * math.pi, 41)]
        leafy_tube(mb, ring, 0.020, BRONZE, leaf=0.026, around=6, relief=0.22, steps=(3, 3), turn_at=0.5, closed=True)
        for side in (-1, 1):
            for k in range(7):
                a = math.radians(4 - 13 * k)
                leaf(mb, (side * 0.045, -0.026, 0.030 - 0.006 * k), (side * (0.045 + (0.165 - 0.014 * k) * math.cos(a)), -0.022, 0.034 + (0.165 - 0.014 * k) * math.sin(a)), 0.013, BRONZE, 0.012, steps=3)
        ball(mb, (0, -0.030, -0.005), 0.040, BRONZE, 7, 12, flat=1.45)
        tube(mb, curve([(0, -0.040, 0.040), (0.004, -0.050, 0.068), (-0.012, -0.056, 0.084), (-0.034, -0.056, 0.074)], 4), [0.022] * 5 + [0.018] * 4 + [0.012] * 3 + [0.004], BRONZE, 8)
    tablet(mb, 0.340, 0.072, z=0.415, thick=0.026)
    for side in (-1, 1):
        ball(mb, (side * 0.178, -0.014, 0.415), 0.030, BRONZE, 6, 10)
    parchment = [(-0.165, -0.290), (0.150, -0.310), (0.158, 0.300), (-0.160, 0.310)]
    plate(mb, parchment, -0.012, 0.0, BRONZE, 0.003)
    for z in (0.318, -0.304):
        tube(mb, [(-0.175, -0.018, z), (0.172, -0.018, z - 0.006)], 0.019, BRONZE, 10)
    for k in range(15):
        z, half = 0.235 - 0.030 * k, 0.118 if k % 4 else 0.070
        tube(mb, [(-half, -0.0125, z), (half, -0.0125, z)], 0.0022, BRONZE, 4)
    palm_leaf(mb, curve([(-0.040, -0.560), (-0.190, -0.390), (-0.245, -0.170), (-0.215, 0.090)], 8), 0.150, 26, rng)
    twining(mb, curve([(0.040, -0.560), (0.200, -0.400), (0.235, -0.150), (0.205, 0.160)], 6), BRONZE, rng, 0.080, 0.030, 0.050, lobed=True, berries=0.4)
    helmet = [(0.074, 0.0), (0.072, 0.010), (0.060, 0.014), (0.058, 0.044), (0.044, 0.074), (0.018, 0.090), (0.0, 0.093)]
    with moved(mb, at(0.0, -0.030, -0.455)):
        turned(mb, helmet, BRONZE, 24)
        for k in range(7):
            a = math.radians(-50 + 17 * k)
            leaf(mb, (0, -0.012, 0.085), (0.105 * math.sin(a), -0.020, 0.080 + 0.085 * math.cos(a)), 0.015, BRONZE, 0.014, steps=3)
    for side in (-1, 1):
        tube(mb, [(side * 0.215, -0.012, -0.640), (-side * 0.165, -0.022, -0.340)], 0.0085, BRONZE, 7)
        plate(mb, [(side * 0.215 - 0.020, -0.690), (side * 0.215 + 0.020, -0.690), (side * 0.215 + 0.012, -0.625), (side * 0.215 - 0.012, -0.625)], -0.018, 0.0, BRONZE, 0.003)
        path = curve([(0, -0.480), (side * 0.09, -0.560), (side * 0.16, -0.530), (side * 0.225, -0.600)], 5)
        ribbon(mb, path, 0.018, 0.007, BRONZE, lift=0.012 * (1 + np.sin(np.arange(len(path)) * 0.9)))
    tube(mb, [(0, -0.014, -0.720), (0, -0.018, -0.500)], 0.012, BRONZE, 8)


def grenade_relief():
    """Small white slab with the flaming grenade of the Grenadiers, leaning on the skirting."""
    mb = kit.MeshBuilder("Fit_VE2_Grenade")
    plate(mb, rectangle(-0.150, 0.150, 0.0, 0.500), -0.040, 0.0, WHITE, 0.004, back=True)
    with moved(mb, at(0, -0.040, 0.165)):
        disc(mb, [0.056, 0.055, 0.048, 0.034, 0.016, 0.0], [0.0, 0.010, 0.022, 0.033, 0.039, 0.040], RED_STONE, 28)
    with moved(mb, at(0, -0.040, 0.220)):
        disc(mb, [0.024, 0.024, 0.018, 0.0], [0.0, 0.016, 0.020, 0.020], RED_STONE, 16)
        for start, middle, tip, width in ((-0.004, -0.050, -0.010, 0.030), (-0.012, -0.075, -0.056, 0.022), (0.012, 0.070, 0.060, 0.024), (0.006, 0.045, 0.030, 0.026), (0.0, 0.010, 0.004, 0.026)):
            height = 0.215 - 1.1 * abs(tip)
            frond(mb, curve([(start, 0.010), (middle, 0.38 * height), (0.55 * middle + 0.45 * tip, 0.70 * height), (tip, height)], 5), width, 0.026, RED_STONE)
        for text, x, z in (("GORIZIA", -0.090, -0.075), ("SELO", 0.105, -0.075), ("CARSO 1917", 0.0, -0.158), ("ROMA", -0.095, -0.188), ("MAGGIO", 0.030, -0.188)):
            raised_letters(mb, text, ROMAN, 0.014, x, z, "marble_bigio", depth=0.0008, resolution=1)
    plan, front = on_exedra_wall(10.4, 0.150)
    stand(mb, TOMB, plan, 0.001, front, lean=-9.0)


def build():
    for part in (ring_wreath, laurel_boards, olive_wreath, open_wreath, rose_and_palm, tablet_board, ivy_octagon, rose_wreath, knobs, wall_crosses, memorial_frame, grenade_relief):
        part()
