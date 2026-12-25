"""Cross of the high altar: acanthus cup, flat beams with engraved lines, ornate ends, sheaves of rays, nimbus and INRI cartouche.

The origin is the foot of the candlestick stem that carries the cross. The figure of Christ is the sculpture altar_crucifix.
"""

import math

import numpy as np

import kit
from parts.fit_apse_kit import AGED, BRASS, BRONZE, put
from parts.fit_kit import at, block, contour, curve, finish, left_of, mirrored, moved, plate, spiral
from parts.fit_ornament import ball, disc, frond, shell, strap, tube, turned

Z_CUP, Z_ARM, Z_HEAD = 1.51, 2.28, 2.543
CUP_FOOT = 1.368
ARM_REACH, BEAM_HALF = 0.267, 0.0455
FACE_D, EDGE_D, BACK_Y = 0.0085, 0.0060, 0.0055
LINE_INSET, LINE_HALF, LINE_D = 0.0190, 0.0010, 0.0066
HIDDEN = 0.020
RAYS = (
    (13.0, 0.165), (17.5, 0.189), (22.5, 0.152), (27.0, 0.138), (31.5, 0.168), (35.5, 0.150), (39.0, 0.196), (43.0, 0.258), (46.0, 0.236), (49.0, 0.290),
    (52.0, 0.228), (55.0, 0.262), (58.5, 0.176), (62.0, 0.190), (66.0, 0.180), (70.0, 0.142), (74.5, 0.158), (78.5, 0.136),
)
ROMAN_FONT = "C:/Windows/Fonts/times.ttf"


def outline(inset):
    """Latin cross moved inward; the ends run on into the cup and the ornate ends."""
    b, x, low, high = BEAM_HALF - inset, ARM_REACH + HIDDEN, Z_CUP - HIDDEN, Z_HEAD + HIDDEN
    under, over = Z_ARM - b, Z_ARM + b
    return [(-b, low), (b, low), (b, under), (x, under), (x, over), (b, over), (b, high), (-b, high), (-b, over), (-x, over), (-x, under), (-b, under)]


def beams(mb):
    """Flat faces with a line engraved parallel to the edges; the margin slopes a little toward the edge."""
    line = LINE_INSET
    margin = [(-BACK_Y, 0.0), (EDGE_D - 0.001, 0.0), (EDGE_D, 0.001), (FACE_D, line - LINE_HALF)]
    contour(mb, outline, margin, AGED)
    contour(mb, outline, [(FACE_D, line - LINE_HALF), (LINE_D, line), (FACE_D, line + LINE_HALF)], BRONZE)
    mb.polygon([(x, -FACE_D, z) for x, z in outline(line + LINE_HALF)], AGED)
    mb.polygon([(x, BACK_Y, z) for x, z in outline(0.0)], AGED, flip=True)


def cup(mb):
    profile = [(0.040, CUP_FOOT), (0.046, 1.372), (0.046, 1.378), (0.034, 1.388), (0.032, 1.398), (0.044, 1.408), (0.058, 1.424), (0.060, 1.446), (0.050, 1.470), (0.048, Z_CUP), (0.0, Z_CUP)]
    turned(mb, profile, AGED, 40)
    for turn in range(0, 360, 45):
        spine = curve([(0.040, 1.402), (0.064, 1.424), (0.064, 1.462), (0.066, 1.496), (0.084, 1.516), (0.092, 1.504)], 4)
        with moved(mb, at(turn=turn)):
            strap(mb, spine, 0.021 * np.sin(np.linspace(0.6, 2.75, len(spine))), 0.006, AGED, side=-1.0)


def relief(mb, path, radius, y=-0.008):
    path = np.asarray(path)
    tube(mb, [(x, y, z) for x, z in path], np.interp(np.linspace(0, 1, len(path)), np.linspace(0, 1, len(radius)), radius), AGED, 7)


def ornate_end(mb):
    """End of a beam, base at z = 0 and pointing up: collar, shield between leaf scrolls, pagoda shoulders and a flower."""
    block(mb, -0.0585, 0.0585, -0.0150, 0.0085, 0.000, 0.012, AGED, 0.003)
    block(mb, -0.0540, 0.0540, -0.0125, 0.0075, 0.012, 0.023, AGED, 0.003)
    with moved(mb, at(z=0.022)):
        right = curve([(0.047, 0.000), (0.062, 0.010), (0.056, 0.026), (0.042, 0.040), (0.031, 0.060), (0.035, 0.070), (0.048, 0.077), (0.032, 0.088), (0.018, 0.104), (0.012, 0.114), (0.0, 0.117)], 3)
        plate(mb, [*right, *[(-x, z) for x, z in right[::-1][1:]]], -0.009, 0.005, AGED, 0.0015, back=True)
        with moved(mb, at(0, -0.0085, 0.043)), moved(mb, scaled(0.88, 1.18)):
            disc(mb, [0.025, 0.0235, 0.017, 0.009, 0.0], [0.0, 0.005, 0.011, 0.0135, 0.0142], AGED, 24)
        with moved(mb, at(0, -0.0085, 0.084)):
            shell(mb, 0.016, 0.009, AGED, 5, 230)
        with mirrored(mb):
            relief(mb, [(0.048, 0.077), *curve([(0.034, 0.087), (0.020, 0.102), (0.013, 0.114)], 4)], (0.0025, 0.0050, 0.0045, 0.0035))
            relief(mb, curve([(0.006, 0.074), (0.020, 0.074), (0.029, 0.064), (0.025, 0.050), (0.031, 0.036), (0.022, 0.018), (0.006, 0.012)], 4), (0.0025, 0.0040, 0.0040, 0.0040, 0.0025))
            scroll = np.vstack([curve([(0.036, 0.006), (0.060, 0.012), (0.080, 0.026), (0.088, 0.046)], 4), spiral((0.071, 0.052), 0.018, 0.007, -18, 0.85, 14)[1:]])
            relief(mb, scroll, (0.0070, 0.0110, 0.0115, 0.0100, 0.0070, 0.0045), -0.004)
            with moved(mb, at(0, -0.006, 0)):
                frond(mb, curve([(0.056, 0.012), (0.078, 0.018), (0.094, 0.030), (0.103, 0.044)], 4), 0.0085, 0.009, AGED, back=0.004)
                frond(mb, curve([(0.040, 0.020), (0.050, 0.034), (0.052, 0.052), (0.044, 0.064)], 4), 0.0060, 0.007, AGED)
        with moved(mb, at(0, -0.004, 0.113)):
            shell(mb, 0.024, 0.012, AGED, 5, 260)
            ball(mb, (0, -0.007, 0.004), 0.0075, AGED, 6, 10)


def scaled(x, z):
    matrix = at()
    matrix[0][0], matrix[2][2] = x, z
    return matrix


def sheaf(mb, sx, sz, rng):
    """Rays in one corner of the crossing: ridged bars of unequal length that widen to a slanting cut end."""
    for index, (angle, length) in enumerate(RAYS):
        a = math.radians(angle + rng.uniform(-0.8, 0.8))
        length = length * rng.uniform(0.96, 1.04)
        direction = np.array([sx * math.sin(a), sz * math.cos(a)])
        side = np.array([direction[1], -direction[0]])
        foot, w0, w1 = 0.046, 0.0020, 0.0066
        slant = rng.uniform(-0.006, 0.006)
        base = 0.0006 * (index % 3)
        lift = base + 0.0036
        left = [direction * foot - side * w0, direction * (length + slant) - side * w1]
        right = [direction * foot + side * w0, direction * (length - slant) + side * w1]
        ridge = [direction * foot, direction * length]
        for near, far, turn in ((left, ridge, 1), (ridge, right, 1)):
            quad = [(*near[0], base if near is left else lift), (*near[1], base if near is left else lift), (*far[1], base if far is right else lift), (*far[0], base if far is right else lift)]
            points = [(x, -d, z) for x, z, d in quad]
            mb.face(points, [(length * (k in (1, 2)), 0.004 * k) for k in range(4)], AGED, flip=outward_y(points) > 0)
        for q, r in ((left, True), (right, False)):
            strip = [(*q[0], base), (*q[1], base), (*q[1], -0.0010), (*q[0], -0.0010)]
            points = [(x, -d, z) for x, z, d in strip]
            facing = float(np.dot(np.cross(np.subtract(points[1], points[0]), np.subtract(points[2], points[0])), (side[0] * (-1 if r else 1), 0, side[1] * (-1 if r else 1))))
            mb.face(points, [(0, 0), (length, 0), (length, 0.003), (0, 0.003)], AGED, flip=facing < 0)
        back = [(x, 0.0010, z) for x, z in (left[0], left[1], right[1], right[0])]
        mb.face(back, [(0, 0), (length, 0), (length, 0.01), (0, 0.01)], AGED, flip=outward_y(back) < 0)
        end = [(left[1][0], -base, left[1][1]), (ridge[1][0], -lift, ridge[1][1]), (right[1][0], -base, right[1][1]), (right[1][0], 0.0010, right[1][1]), (left[1][0], 0.0010, left[1][1])]
        normal = np.cross(np.subtract(end[1], end[0]), np.subtract(end[3], end[0]))
        mb.face(end, [(p[0] + p[1], p[2] - p[1]) for p in end], AGED, flip=normal[0] * direction[0] + normal[2] * direction[1] < 0)


def outward_y(points):
    """Y component of the normal of a face; the front looks toward -Y."""
    return float(np.cross(np.subtract(points[1], points[0]), np.subtract(points[2], points[0]))[1])


def nimbus(mb):
    """Small disc of thin rays behind the head, brighter than the cross."""
    count, rng = 44, np.random.default_rng(6)
    disc(mb, [0.026, 0.0], [0.0004, 0.0012], BRASS, 24)
    for k in range(count):
        a, half = 2 * math.pi * k / count, math.pi / count * 0.82
        reach = 0.038 * rng.uniform(0.86, 1.06)
        points = [(r * math.cos(t), -d, r * math.sin(t)) for r, t, d in ((0.008, a - half, 0.0012), (reach, a - half, 0.0004), (reach * 1.03, a, 0.0022), (reach, a + half, 0.0004), (0.008, a + half, 0.0012))]
        crest = (0.008 * math.cos(a), -0.0030, 0.008 * math.sin(a))
        for tri in ((points[0], points[1], points[2], crest), (crest, points[2], points[3], points[4])):
            mb.face(tri, [(p[0], p[2]) for p in tri], BRASS)
    ball(mb, (0, -0.002, 0), 0.0055, BRONZE, 5, 10)


def title(mb):
    """Rocaille cartouche that carries INRI, sloping down to the right."""
    path = curve([(-0.060, 0.004), (-0.030, -0.003), (0.030, 0.003), (0.060, -0.004)], 5)
    n = left_of(path)
    plate(mb, [*(path - n * 0.017), *(path + n * 0.017)[::-1]], -0.005, 0.004, AGED, 0.002, back=True)
    rolls = (
        ([(-0.028, 0.016), (-0.052, 0.022)], (-0.064, 0.037), 0.019, 250, -1.15, 0.0074),
        ([(-0.050, -0.016), (-0.062, -0.014)], (-0.070, -0.003), 0.013, 300, -1.0, 0.0058),
        ([(0.028, -0.016), (0.052, -0.022)], (0.064, -0.037), 0.019, 70, -1.15, 0.0074),
        ([(0.050, 0.016), (0.062, 0.014)], (0.070, 0.003), 0.013, 120, -1.0, 0.0058),
        ([(-0.016, 0.015), (0.000, 0.022)], (0.012, 0.031), 0.012, 225, 1.0, 0.0056),
        ([(0.018, -0.016), (0.002, -0.022)], (-0.010, -0.030), 0.012, 45, 1.0, 0.0056),
    )
    for lead, centre, r, start, turns, size in rolls:
        coil = spiral(centre, r, r * 0.36, start, turns, 14)
        path = np.vstack([curve([*lead, coil[0]], 4)[:-1], coil])
        tube(mb, [(x, -0.004, z) for x, z in path], np.linspace(size, size * 0.62, len(path)), AGED, 6)
    for x, z, turn in ((-0.030, -0.021, 200), (0.034, 0.021, 20)):
        with moved(mb, at(x, -0.004, z, roll=turn)):
            shell(mb, 0.013, 0.007, AGED, 5, 200)


def cross_mesh():
    mb, rng = kit.MeshBuilder("Fit_HighAltar_Cross"), np.random.default_rng(14)
    cup(mb)
    beams(mb)
    for place in (at(0, 0, Z_HEAD), at(ARM_REACH, 0, Z_ARM, roll=-90), at(-ARM_REACH, 0, Z_ARM, roll=90)):
        with moved(mb, place):
            ornate_end(mb)
    with moved(mb, at(0, 0.0015, Z_ARM)):
        for sx in (-1, 1):
            for sz in (-1, 1):
                sheaf(mb, sx, sz, rng)
    with moved(mb, at(-0.001, -FACE_D - 0.0005, Z_ARM + 0.003)):
        nimbus(mb)
    with moved(mb, at(0.009, -FACE_D - 0.0035, Z_ARM + 0.205, roll=-13)):
        title(mb)
    return finish(mb, 40)


def place(x, y, z):
    put(cross_mesh(), x, y, z)
    letters = put(kit.text_mesh("Fit_HighAltar_Inri", "INRI", ROMAN_FONT, 0.018, 0.003, AGED), x + 0.0075, y - FACE_D - 0.0096, z + Z_ARM + 0.1965)
    letters.rotation_euler.y = math.radians(13)
