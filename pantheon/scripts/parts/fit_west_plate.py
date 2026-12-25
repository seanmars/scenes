"""Bronze plate of the tomb of Vittorio Emanuele II with crown, inscription and sword, and the plinth of the eagle."""

import math

import numpy as np

import kit
from parts import cladding as cl
from parts.fit_kit import at, curve, moved, plate, raised_letters, run_length, sculpture
from parts.fit_ornament import ball, disc, palmette, petal, ribbon, rope, rosette, skin, tube
from parts.fit_west_kit import BRONZE, CAPITALS, CURVE_R, CURVE_Y, GILT, TOMB, put, solid, stand

HALF, Z_PLATE = 2.60, (3.30, 6.14)
FRONT_Y, BACK_Y = 25.10, 25.40
MIDDLE_Z = sum(Z_PLATE) / 2
FRAME_W, FRAME_D = 0.268, 0.175
FIELD_Y = FRONT_Y + FRAME_D
WALL_Y = CURVE_Y + CURVE_R
ROPE_HALF, ROPE_Z = 2.10, (3.845, 5.595)
BOSS = (2.215, 1.02)
EGG_PITCH, EGG_INSET = 0.12, 0.045
LEAF_W, LEAF_INSET = 0.080, 0.170
PIXEL = 4.2 / 2400
CROWN_R, CROWN_H, CROWN_FLAT, CROWN_TIP = 0.284, 0.175, 0.34, math.radians(15)


def art(x, y):
    """Point on the inner field from pixel coordinates of the rectified photograph."""
    return (x - 1200) * PIXEL, ROPE_Z[0] + (1000 - y) * PIXEL


def frame_profile():
    """(inset, depth) of the frame from its outer edge to the smooth field."""
    d = FRAME_D
    points = [(0, FIELD_Y - BACK_Y), (0, d - 0.006), (0.006, d), (0.034, d), (0.040, d - 0.006), (0.044, d - 0.020)]
    points += [(0.060, d - 0.034), (0.100, d - 0.046), (0.140, d - 0.080), (0.148, d - 0.092), (0.150, d - 0.082), (0.158, d - 0.078), (0.166, d - 0.084), (0.168, d - 0.096)]
    return points + [(0.176, d - 0.100), (0.244, d - 0.142), (0.250, d - 0.146), (0.252, d - 0.138), (0.260, d - 0.136), (0.266, 0.010), (0.268, 0.0)]


def box():
    c = cl.Cladding("Fit_VE2_Plate")
    face = cl.flat((0, 0, 0), (1, 0, 0))
    outer = (-HALF, HALF, *Z_PLATE)
    c.frame(face, outer, frame_profile(), BRONZE)
    c.field(face, cl.inset(outer, FRAME_W), 0.0, BRONZE)
    back, (z0, z1) = BACK_Y - FIELD_Y, Z_PLATE
    c.mb.polygon([(HALF, back, z0), (-HALF, back, z0), (-HALF, back, z1), (HALF, back, z1)], BRONZE)
    c.mb.box(-0.90, 0.90, back, WALL_Y - FIELD_Y - 0.095, z0 + 0.06, z1 - 0.012, BRONZE, skip="yY")
    put(solid(c.mb, 38.0), TOMB, (0, FIELD_Y))


def egg_unit(mb, x, mat):
    """Egg in its shell with half a dart on each side, standing on z = 0."""
    with moved(mb, at(x, 0, 0.050)):
        angles = np.linspace(0, 2 * math.pi, 15)
        rows = [np.stack([0.034 * s * np.cos(angles), np.full(15, -lift), 0.041 * s * np.sin(angles) + 0.004], axis=1) for s, lift in ((1.0, 0.0), (0.93, 0.013), (0.74, 0.023), (0.42, 0.030), (0.0, 0.032))]
        rows = np.array(rows)
        mb.grid(rows, rows[:, :, 0], rows[:, :, 2], mat)
        for r, back in ((0.045, 0.012), (0.054, 0.005)):
            rim = [(r * math.cos(a), -back, 1.11 * r * math.sin(a) + 0.008) for a in np.radians(np.linspace(160, 380, 13))]
            tube(mb, rim, 0.0042, mat, 5)
    petal(mb, (x + EGG_PITCH / 2, 0.092), (x + EGG_PITCH / 2, 0.004), 0.008, 0.016, mat, steps=4, across=3)


def lily_unit(mb, x, mat):
    """Lozenge with a flower between two leaf tips, one repeat of the inner band."""
    h = LEAF_W * 0.86
    for side in (-0.028, 0.028):
        for z in (0.0, h):
            petal(mb, (x + side, z), (x, h / 2), 0.010, 0.010, mat, steps=4, across=3)
    with moved(mb, at(x, 0, h / 2)):
        rosette(mb, 0.013, 0.012, mat, petals=4, segments=12)
    ball(mb, (x + EGG_PITCH / 4, 0, h / 2), 0.0060, mat, 4, 7)


def strip(name, units, mat):
    """Eggs, beads and leaf band of a stretch of the frame. Its outer edge is z = 0, its middle x = 0."""
    mb = kit.MeshBuilder(name)
    with moved(mb, at(0, -(FRAME_D - 0.040), EGG_INSET, tilt=-20.0)):
        for k in range(units):
            egg_unit(mb, (k - (units - 1) / 2) * EGG_PITCH, mat)
    with moved(mb, at(0, -(FRAME_D - 0.100), LEAF_INSET + 0.004, tilt=-31.0)):
        for k in range(2 * units):
            lily_unit(mb, (k - units + 0.5) * EGG_PITCH / 2, mat)
    for k in range(6 * units):
        ball(mb, ((k - 3 * units + 0.5) * EGG_PITCH / 6, -(FRAME_D - 0.078), 0.158), 0.0070, mat, 4, 7)
    return solid(mb, 50.0)


def frame_ornament():
    """Forty-two eggs above and below, twenty-two on each side, from one piece of two eggs."""
    piece, step = strip("Fit_VE2_Eggs", 2, BRONZE), 2 * EGG_PITCH
    for k in range(21):
        put(piece, TOMB, ((k - 10) * step, FIELD_Y), Z_PLATE[0])
        put(piece, TOMB, ((k - 10) * step, FIELD_Y), Z_PLATE[1], roll=180)
    for k in range(11):
        for side in (-1, 1):
            put(piece, TOMB, (side * HALF, FIELD_Y), MIDDLE_Z + (k - 5) * step, roll=-side * 90)


def corner_palmettes():
    mb = kit.MeshBuilder("Fit_VE2_Frame_Corner")
    with moved(mb, at(0.040, -(FRAME_D - 0.046), 0.040, roll=-45)), moved(mb, at(tilt=-17)):
        palmette(mb, 0.11, 0.150, 0.020, BRONZE, lobes=5)
    mesh = solid(mb, 50.0)
    for x, z, roll in ((-HALF, Z_PLATE[0], 0), (HALF, Z_PLATE[0], -90), (HALF, Z_PLATE[1], 180), (-HALF, Z_PLATE[1], 90)):
        put(mesh, TOMB, (x, FIELD_Y), z, roll=roll)


def rope_border():
    """Rope moulding round the inner field from one piece of 0.35 m."""
    mb, length = kit.MeshBuilder("Fit_VE2_Rope"), 0.35
    rope(mb, [(-length / 2, -0.006, 0), (length / 2, -0.006, 0)], 0.012, BRONZE, pitch=length / 20, strands=2, guide=(0, -1, 0), per_strand=3, per_pitch=2)
    piece, middle = solid(mb, 60.0), sum(ROPE_Z) / 2
    for k in range(12):
        for z in ROPE_Z:
            put(piece, TOMB, ((k - 5.5) * length, FIELD_Y), z)
    for k in range(5):
        for x in (-ROPE_HALF, ROPE_HALF):
            put(piece, TOMB, (x, FIELD_Y), middle + (k - 2) * length, roll=90)


def corner_bosses():
    mb = kit.MeshBuilder("Fit_VE2_Boss")
    profile = [(0.098, 0.0), (0.098, 0.010), (0.090, 0.018), (0.080, 0.014), (0.072, 0.012), (0.066, 0.024), (0.056, 0.032), (0.046, 0.026), (0.040, 0.026), (0.034, 0.044), (0.022, 0.056), (0.0, 0.060)]
    disc(mb, *zip(*profile), BRONZE, 40)
    for a in np.linspace(0, 2 * math.pi, 25)[:-1]:
        ball(mb, (0.082 * math.cos(a), -0.014, 0.082 * math.sin(a)), 0.0070, BRONZE, 4, 7)
    mesh = solid(mb, 35.0)
    for x in (-BOSS[0], BOSS[0]):
        for z in (-BOSS[1], BOSS[1]):
            put(mesh, TOMB, (x, FIELD_Y), MIDDLE_Z + z, roll=37 * x * z)


def crown_point(angle, z, out=0.0):
    """Point on the flattened crown, whose top leans back so that the lower opening shows."""
    a, r, up = math.radians(angle), CROWN_R + out, z - CROWN_H / 2
    y = -CROWN_FLAT * r * math.cos(a)
    return r * math.sin(a), y * math.cos(CROWN_TIP) + up * math.sin(CROWN_TIP), up * math.cos(CROWN_TIP) - y * math.sin(CROWN_TIP)


def crown_gem(mb, angle, z, r, petals=0):
    with moved(mb, at(*crown_point(angle, z, 0.002), turn=angle * 0.48, tilt=-15)):
        disc(mb, [r, 0.96 * r, 0.74 * r, 0.66 * r, 0.46 * r, 0.0], [0.0, 0.30 * r, 0.42 * r, 0.30 * r, 0.75 * r, 0.95 * r], BRONZE, 11)
        for k in range(petals):
            a = 2 * math.pi * k / petals
            ball(mb, (1.02 * r * math.cos(a), -0.12 * r, 1.02 * r * math.sin(a)), 0.22 * r, BRONZE, 3, 6)


def crown_scroll(mb, angle, z, side):
    points = [crown_point(angle * side, z - 0.012, 0.002), crown_point((angle + 3) * side, z + 0.004, 0.010), crown_point((angle + 0.8) * side, z + 0.014, 0.004)]
    tube(mb, curve(points, 4), 0.0042, BRONZE, 5)


def iron_crown():
    """Half round relief of the Iron Crown of Lombardy: hinged plates with gems, beads between them, scrolls round the middle cross."""
    mb = kit.MeshBuilder("Fit_VE2_IronCrown")
    angles, h = np.linspace(-90, 90, 37), CROWN_H
    band = [(-0.012, 0.0), (0.004, 0.0), (0.006, 0.004), (0.006, 0.010), (0.0, 0.013), (0.0, h - 0.013), (0.006, h - 0.010), (0.006, h - 0.004), (0.004, h), (-0.012, h)]
    mb.grid([[crown_point(a, z, out) for a in angles] for out, z in band], np.radians(angles) * CROWN_R, run_length(band), BRONZE)
    mb.grid([[crown_point(a, z, -0.012) for a in angles] for z in (0.0, h)], np.radians(angles) * CROWN_R, [0, h], BRONZE, flip=True)
    mb.grid([[crown_point(a, z, -0.012) for a in angles + 180] for z in (0.0, h)], np.radians(angles) * CROWN_R, [0, h], BRONZE, flip=True)
    middle = h / 2
    for a, z, r, petals in ((0, 0, 0.023, 0), (0, 0.046, 0.019, 8), (0, -0.044, 0.018, 8), (-10.5, 0, 0.017, 6), (10.5, 0, 0.017, 6)):
        crown_gem(mb, a, middle + z, r, petals)
    for side in (-1, 1):
        for a in (22.5, 34.5, 60, 73):
            for z in (-0.044, 0, 0.044):
                crown_gem(mb, side * a, middle + z, 0.018, 7 if a < 35 else 0)
        for a in (16.0, 28.5, 41.0, 53.5):
            for z in np.linspace(0.018, h - 0.018, 12):
                ball(mb, crown_point(side * a, z, 0.003), 0.0055, BRONZE, 3, 5)
        crown_gem(mb, side * 47.5, middle, 0.021, 9)
        for z in (-0.046, 0.046):
            crown_gem(mb, side * 47.5, middle + z, 0.013, 6)
            crown_scroll(mb, 5.0, middle + z, side)
            crown_scroll(mb, 10.5, middle + z, side)
    x, z = art(1204, 196)
    stand(mb, TOMB, (x, FIELD_Y - 0.006), z, smooth_angle=48)


LINES = [
    ((447, 101), [("VITTORIO", 225, 985), ("EMANVELE", 1118, 1970), ("II", 2095, 2181)], (1055, 2028)),
    ((651, 101), [("PADRE", 300, 793), ("DELLA", 915, 1416), ("PATRIA", 1548, 2109)], (850, 1482)),
]


def inscription():
    """Gilt Roman capitals; every word stands where the photograph shows it, with small triangles between the words."""
    mb = kit.MeshBuilder("Fit_VE2_Inscription")
    for (base, high), words, points in LINES:
        for word, left, right in words:
            x, z = art((left + right) / 2, base)
            raised_letters(mb, word, CAPITALS, high * PIXEL, x, z, GILT, depth=0.005, spacing=1.16, width=(right - left) * PIXEL, resolution=2)
        for px in points:
            x, z = art(px, base - 46)
            plate(mb, [(x - 0.016, z + 0.015), (x, z + 0.010), (x + 0.016, z + 0.015), (x, z - 0.018)], -0.004, 0.0, GILT, 0.001)
    put(solid(mb, 28.0), TOMB, (0, FIELD_Y))


def sword_blade(mb):
    (tip, z), root, half = art(1836, 822), art(905, 822)[0], 0.050
    section = [(1.0, 0.0), (1.0, -0.013), (0.94, -0.022), (0.0, -0.048), (-0.94, -0.022), (-1.0, -0.013), (-1.0, 0.0)]
    points = [[(x, y * (0.6 if x == tip else 1.0), z + half * share * scale) for x, scale in ((root, 1.0), (tip - 0.085, 0.90), (tip, 0.0))] for share, y in section[::-1]]
    mb.grid(points, [0, tip - root - 0.085, tip - root], run_length([(half * share, y) for share, y in section]), BRONZE)


def sword_guard(mb):
    """Quillon with two round ends, the half disc of the guard with a beaded rim and the wreathed medallion."""
    x, z = art(822, 812)
    plate(mb, [(x - 0.040, z - 0.150), (x + 0.040, z - 0.150), (x + 0.044, z + 0.150), (x - 0.044, z + 0.150)], -0.052, 0.0, BRONZE, 0.012)
    half_disc = [(x + 0.030 + 0.115 * math.sin(a), z + 0.140 * math.cos(a)) for a in np.linspace(0, math.pi, 25)]
    plate(mb, half_disc, -0.044, 0.0, BRONZE, 0.008)
    for a in np.linspace(0.08, math.pi - 0.08, 17):
        ball(mb, (x + 0.030 + 0.103 * math.sin(a), -0.044, z + 0.127 * math.cos(a)), 0.0105, BRONZE, 4, 8)
    for side in (-1, 1):
        with moved(mb, at(x, -0.040, z + side * 0.170)):
            disc(mb, [0.052, 0.052, 0.046, 0.036, 0.030, 0.026, 0.0], [-0.040, 0.004, 0.012, 0.010, 0.004, 0.020, 0.028], BRONZE, 28)
            for a in np.linspace(0, 2 * math.pi, 9)[:-1]:
                ball(mb, (0.034 * math.cos(a), -0.010, 0.034 * math.sin(a)), 0.0085, BRONZE, 4, 7)
        petal(mb, (x, z + side * 0.216), (x, z + side * 0.245), 0.016, 0.034, BRONZE, steps=4)
        for offset in (-0.024, 0.024):
            petal(mb, (x + offset, z + side * 0.070), (x + offset * 0.6, z + side * 0.135), 0.018, 0.064, BRONZE, lobes=3, steps=8)
    cx, cz = art(861, 812)
    with moved(mb, at(cx, -0.046, cz)):
        disc(mb, [0.056, 0.055, 0.044, 0.038, 0.034, 0.0], [0.0, 0.012, 0.018, 0.008, 0.010, 0.012], BRONZE, 30)
        for a in np.linspace(0, 2 * math.pi, 19)[:-1]:
            petal(mb, (0.049 * math.cos(a), 0.049 * math.sin(a)), (0.049 * math.cos(a + 0.42), 0.049 * math.sin(a + 0.42)), 0.010, 0.024, BRONZE, steps=4, across=3)
        petal(mb, (0, 0.024), (0, -0.022), 0.016, 0.022, BRONZE, steps=5)
    for k in range(12):
        ball(mb, (x - 0.026 + 0.026 * (k % 3), -0.052, z - 0.024 + 0.016 * (k // 3)), 0.0072, BRONZE, 3, 6)


GRIP = [(0.0, 0.020), (0.05, 0.050), (0.16, 0.056), (0.24, 0.040), (0.30, 0.034), (0.36, 0.052), (0.50, 0.062), (0.62, 0.050), (0.74, 0.058), (0.86, 0.040), (0.90, 0.046), (1.0, 0.046)]


def sword_grip(mb):
    """Lion head as pommel, two draped figures as grip, in high relief."""
    (x0, z), x1 = art(566, 820), art(800, 820)[0]
    angles = np.linspace(0, 2 * math.pi, 25)[:-1]
    rings = []
    for t in np.linspace(0, 1, 40):
        folds = 1 + 0.13 * np.sin(6 * angles + 9 * t) * (0.30 < t < 0.88) + 0.10 * np.sin(5 * angles) * (t < 0.24)
        radius = np.interp(t, *zip(*GRIP)) * folds
        rings.append(np.stack([np.full(24, x0 + (x1 - x0) * t), -0.034 - radius * np.cos(angles) * 0.9, z + radius * np.sin(angles)], axis=1))
    skin(mb, rings, BRONZE, caps=True)
    for a in np.linspace(-1.5, 1.5, 7):
        petal(mb, (x0 + 0.052, z + 0.030 * math.sin(a)), (x0 + 0.112, z + 0.066 * math.sin(a)), 0.016, 0.092 - 0.030 * abs(math.sin(a)), BRONZE, steps=5)
    knobs = [(0.034, 0.018, -0.078, 0.010), (0.034, -0.018, -0.078, 0.010), (0.014, 0.0, -0.066, 0.022), (0.170, 0.022, -0.074, 0.024), (0.176, -0.024, -0.074, 0.022)]
    knobs += [(0.215, 0.034, -0.074, 0.018), (0.235, -0.030, -0.074, 0.020), (0.290, 0.024, -0.074, 0.017), (0.300, -0.022, -0.074, 0.018)]
    for x, dz, y, r in knobs:
        ball(mb, (x0 + x, y, z + dz), r, BRONZE, 6, 10)
    for x in (x1 - 0.036, x1 - 0.014):
        tube(mb, [(x, -0.034 - 0.048 * math.cos(a), z + 0.052 * math.sin(a)) for a in angles], 0.0085, BRONZE, 6, closed=True)


WINDING = [
    ([(1062, 880), (1085, 850), (1110, 800), (1128, 752)], 0.050, 0.075),
    ([(1290, 882), (1310, 850), (1335, 800), (1352, 755)], 0.050, 0.075),
    ([(1498, 890), (1530, 850), (1560, 800), (1580, 752)], 0.050, 0.075),
    ([(1130, 748), (1160, 752), (1185, 790)], 0.040, 0.016),
    ([(1352, 752), (1385, 760), (1412, 796)], 0.040, 0.016),
    ([(1582, 750), (1620, 758), (1650, 800)], 0.040, 0.016),
    ([(1196, 850), (1215, 885), (1258, 890), (1288, 878)], 0.036, 0.018),
    ([(1420, 850), (1440, 890), (1475, 896), (1500, 884)], 0.036, 0.018),
    ([(980, 872), (1010, 878), (1040, 880), (1066, 872)], 0.030, 0.026),
    ([(1650, 852), (1680, 885), (1720, 896), (1762, 890)], 0.034, 0.024),
]


def winding(mb):
    """Pleated ribbon that passes three times over the blade; its ends roll up."""
    for points, half, height in WINDING:
        path = curve([art(*p) for p in points], 9)
        t = np.linspace(0, 1, len(path))
        folds = 0.007 * np.sin(run_length(path) * 2 * math.pi / 0.052)
        ribbon(mb, path, half * (0.80 + 0.10 * np.sin(4 * t)), 0.007, BRONZE, lift=height * (0.5 + 0.5 * np.sin(math.pi * t)) + folds)
    for px, py in ((984, 888), (978, 868), (1762, 884), (1758, 900)):
        x, z = art(px, py)
        ball(mb, (x, -0.024, z), 0.012, BRONZE, 5, 9)


def sword():
    mb = kit.MeshBuilder("Fit_VE2_Sword")
    for part in (sword_blade, sword_guard, sword_grip, winding):
        part(mb)
    stand(mb, TOMB, (0, FIELD_Y), smooth_angle=45)


def eagle():
    """Low plinth on the plate; the eagle in its wreath over the fasces comes from the sculpture pipeline."""
    mb = kit.MeshBuilder("Fit_VE2_EagleBase")
    plate(mb, [(-1.62, 0.0), (1.62, 0.0), (0.90, 0.034), (-0.90, 0.034)], -0.30, 0.34, BRONZE, 0.004)
    y, z = FRONT_Y + 0.36, Z_PLATE[1] + 0.001
    stand(mb, TOMB, (0, y), z)
    if bird := sculpture("ve2_eagle", BRONZE, 1.40):
        put(bird, TOMB, (0, y - 0.03), z + 0.035)


def build():
    for part in (box, frame_ornament, corner_palmettes, rope_border, corner_bosses, iron_crown, inscription, sword, eagle):
        part()
