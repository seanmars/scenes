"""Porphyry altar of Umberto I with the bronze group of the Iron Crown on its cushion and the flower shield of the guard of honour."""

import math
from contextlib import contextmanager

import numpy as np

import kit
import orders
from parts.fit_east_tombs_kit import AFRICANO, BLACK, BRASS, BRONZE, UMBERTO, put, square_stack
from parts.fit_kit import at, curve, finish, moved, plate, run_length, sculpture, spiral
from parts.fit_ornament import ball, disc, leafy_tube, palmette, petal, ribbon, rosette, tube, turned

CENTRE_Y = 21.56
DIE_FOOT, DIE_NECK = (0.500, 0.735), (0.462, 1.460)
HEAD_Z, HEAD_H = 1.075, 0.345
Z_TOP = 1.76

PORPHYRY, GARNET = "porphyry_plain", "porphyry_red"
SAPPHIRE, SLATE = "belt_blue", "marble_bigio"
SILVER = "steel_brushed"
OLD_GILT = "gilt_bronze_aged"
RED_FLOWER, WHITE_FLOWER, BLUE_FLOWER = "paint_red", "linen_white", "rose_blue"
LEAF = "leaf_green"

CUSHION_Z, CUSHION_HALF, CUSHION_H = 2.135, 0.455, 0.215
CROWN_R, CROWN_H, CROWN_Z = 0.192, 0.165, 2.262


def die_half(z):
    return float(np.interp(z, [DIE_FOOT[1], DIE_NECK[1]], [DIE_FOOT[0], DIE_NECK[0]]))


def steps(mb):
    square_stack(mb, [(0.955, 0.0), (0.955, 0.118), (0.951, 0.124), (0.945, 0.128), (0.918, 0.146), (0.905, 0.150)], AFRICANO)
    foot = [(0.825, 0.150), (0.825, 0.182), (0.818, 0.190), *orders.cyma_reversa((0.815, 0.192), (0.790, 0.212), 6), (0.786, 0.216), (0.786, 0.292)]
    nose = [(0.792, 0.294), (0.792, 0.304), (0.806, 0.306), (0.820, 0.314), (0.825, 0.328), (0.820, 0.342), (0.806, 0.350)]
    square_stack(mb, foot + nose, PORPHYRY)


def pedestal(mb):
    base = [(0.630, 0.350), (0.630, 0.500), (0.626, 0.508), (0.616, 0.510), (0.616, 0.522)]
    base += [*orders.cyma_recta((0.612, 0.524), (0.542, 0.640), 14)]
    base += [(0.536, 0.646), (0.542, 0.654), (0.546, 0.666), (0.540, 0.678), (0.532, 0.682), (0.532, 0.690), (0.526, 0.700), (0.516, 0.706), (0.514, 0.716), *orders.cavetto((0.512, 0.716), DIE_FOOT, 4)]
    square_stack(mb, base + [DIE_NECK], PORPHYRY)
    z = DIE_NECK[1]
    neck = [(0.470, z), (0.478, z + 0.008), (0.478, z + 0.020), (0.470, z + 0.026), (0.470, z + 0.034), (0.484, z + 0.040), (0.492, z + 0.052), (0.486, z + 0.064)]
    crown = [(0.488, z + 0.068), *orders.cavetto((0.488, z + 0.068), (0.548, z + 0.126), 7), (0.554, z + 0.128), (0.554, z + 0.146), (0.562, z + 0.148), (0.576, z + 0.156)]
    crown += [(0.576, z + 0.190), (0.572, z + 0.200), (0.560, z + 0.206), (0.527, z + 0.210), (0.527, Z_TOP - 0.004), (0.523, Z_TOP)]
    square_stack(mb, neck + crown, PORPHYRY)


def egg_rod(z):
    """Balls with thin darts along the edge of the cornice; one side, placed four times."""
    mb = kit.MeshBuilder("Fit_UmbertoAltar_Eggs")
    count, half = 27, 0.577
    for k in range(count):
        x = (k - (count - 1) / 2) * 2 * half / count
        ball(mb, (x, -half, z), 0.0165, PORPHYRY, 6, 9)
        petal_x = x + half / count
        with moved(mb, at(0, -half, 0)):
            petal(mb, (petal_x, z + 0.018), (petal_x, z - 0.018), 0.0035, 0.010, PORPHYRY, steps=3, across=3)
    return finish(mb)


def garland(mb):
    """Bay garland of one side, from lion head to lion head, with crossed ribbons."""
    t = np.linspace(-1, 1, 45)
    x, z = 0.375 * t, 1.292 - 0.205 * (1 - np.abs(t) ** 2.2)
    path = np.stack([x, -np.array([die_half(v) for v in z]) - 0.030 - 0.026 * (1 - t**2), z], axis=1)
    leafy_tube(mb, path, lambda s: 0.040 + 0.026 * math.sin(math.pi * s) ** 0.8, PORPHYRY, leaf=0.072, around=5, relief=0.20, steps=(6, 5), turn_at=0.5)
    for place, spread in ((0.5, 0.042), (0.24, 0.026), (0.76, 0.026)):
        index = int(place * (len(path) - 1))
        centre, along = path[index], path[index + 1] - path[index - 1]
        r = (0.040 + 0.026 * math.sin(math.pi * place) ** 0.8) * 1.12
        slope = math.degrees(math.atan2(along[2], along[0]))
        for side in (-1, 1):
            band = [(side * spread * math.cos(a) * 0.9, -(r + 0.002) * math.sin(a), -r * math.cos(a)) for a in np.linspace(0.05, math.pi - 0.05, 13)]
            with moved(mb, at(*centre, roll=-slope)):
                wrap(mb, band, 0.0135)
    for side in (-1, 1):
        sleeve(mb, side)
        flutter(mb, side)
        harness(mb, side)


def wrap(mb, band, half_width):
    """Ribbon wound over the garland."""
    band = np.asarray(band, float)
    rows = [band + (dx, -lift, 0) for dx, lift in ((-half_width, -0.004), (-half_width, 0.003), (half_width, 0.003), (half_width, -0.004))]
    mb.grid(rows, run_length(band), [0, 0.007, 0.007 + 2 * half_width, 0.014 + 2 * half_width], PORPHYRY, flip=True)


def sleeve(mb, side):
    """Three rings that bind the garland under the lion head."""
    for k, x in enumerate((0.345, 0.360, 0.375)):
        z = 1.262 + 0.022 * k
        ring = [(side * x - side * 0.022 * math.cos(a), -die_half(z) - 0.026 - 0.050 * math.sin(a), z + 0.047 * math.cos(a)) for a in np.linspace(0, math.pi, 11)]
        tube(mb, ring, 0.0085, PORPHYRY, 6)


def flutter(mb, side):
    """Ribbon that curls in the upper corner beside the head."""
    lean = at(0, -die_half(1.36) + 0.002, 0)
    with moved(mb, lean):
        for shift, width in ((0.0, 0.017), (0.024, 0.010)):
            path = curve([(side * 0.355, 1.305 - shift), (side * 0.290, 1.352 - shift), (side * 0.215, 1.392 - 1.3 * shift), (side * 0.150, 1.378 - shift), (side * 0.128, 1.330), (side * 0.158, 1.302), (side * 0.190, 1.316)], 6)
            lift = 0.012 + 0.010 * np.sin(np.linspace(0, 3 * math.pi, len(path)))
            ribbon(mb, path, np.linspace(width * 0.7, width, len(path)), 0.006, PORPHYRY, lift=lift, back=0.004)


def harness(mb, side):
    """Studded strap hanging under the head, and the cross strap round the corner."""
    x = side * 0.318
    rows = []
    for z in np.linspace(1.215, 0.800, 9):
        y = -die_half(z)
        rows.append([(x - 0.030, y + 0.002, z), (x - 0.030, y - 0.017, z), (x - 0.024, y - 0.021, z), (x + 0.024, y - 0.021, z), (x + 0.030, y - 0.017, z), (x + 0.030, y + 0.002, z)])
    rows = rows[::-1]
    mb.grid(rows, [0, 0.015, 0.022, 0.070, 0.077, 0.092], [r[0][2] for r in rows], PORPHYRY)
    for z in np.linspace(0.850, 1.170, 5):
        with moved(mb, at(0, -die_half(z) - 0.018, 0)):
            ball(mb, (x, 0, z), 0.0115, PORPHYRY, 5, 10)
    y = -die_half(0.80)
    for k in range(6):
        fringe = x - 0.025 + 0.010 * k
        tube(mb, [(fringe, y - 0.014, 0.806), (fringe, y - 0.015, 0.772)], 0.0045, PORPHYRY, 5)
    mb.box(x - 0.033, x + 0.033, y - 0.026, y + 0.002, 0.796, 0.810, PORPHYRY, skip="Y")
    for low, high in ((0.345, 0.470), (0.290, 0.130)):
        band = curve([(side * low, 1.000), (side * (low + high) / 2, 0.985), (side * high, 1.010 if high > low else 1.075)], 5)
        with moved(mb, at(0, -die_half(1.0) + 0.001, 0)):
            for shift in (0.0, 0.034):
                ribbon(mb, [(p[0], p[1] - shift) for p in band], 0.013, 0.008, PORPHYRY, back=0.004)


def altar_body():
    mb = kit.MeshBuilder("Fit_UmbertoAltar_Body")
    steps(mb)
    pedestal(mb)
    put(finish(mb), UMBERTO, (0, CENTRE_Y))
    side = kit.MeshBuilder("Fit_UmbertoAltar_Garland")
    garland(side)
    side = finish(side)
    eggs = egg_rod(DIE_NECK[1] + 0.173)
    for front in ((0, -1), (1, 0), (0, 1), (-1, 0)):
        put(side, UMBERTO, (0, CENTRE_Y), front=front)
        put(eggs, UMBERTO, (0, CENTRE_Y), front=front)
    corner = die_half(HEAD_Z + HEAD_H / 2) - 0.045
    if head := sculpture("umberto_lion_head", PORPHYRY, HEAD_H):
        for sx, sy in ((-1, -1), (-1, 1), (1, -1), (1, 1)):
            put(head, UMBERTO, (sx * corner, CENTRE_Y + sy * corner), HEAD_Z, (sx, sy))


def scroll_side():
    """Sloping frieze of three open scrolls between palmettes."""
    mb = kit.MeshBuilder("Fit_UmbertoRegalia_Scrolls")
    low, high = (0.505, 1.812), (0.400, 1.922)
    slope = math.degrees(math.atan2(low[0] - high[0], high[1] - low[1]))
    length = math.hypot(low[0] - high[0], high[1] - low[1])
    with moved(mb, at(0, -low[0], low[1], tilt=-slope)):
        for k in (-1, 0, 1):
            scroll(mb, 0.258 * k, length)
        for x in (-0.129, 0.129):
            with moved(mb, at(x, -0.010, length * 0.62)):
                palmette(mb, 0.070, 0.066, 0.012, BRONZE, lobes=7)
            petal(mb, (x, length * 0.66), (x, 0.004), 0.020, 0.016, BRONZE, lobes=2, steps=8)
        for side in (-1, 1):
            with moved(mb, at(side * 0.440, -0.004, 0.002, roll=side * 20)):
                palmette(mb, 0.110, length * 1.02, 0.020, BRONZE, lobes=7)
    return finish(mb)


def scroll(mb, x, length):
    for side in (-1, 1):
        arch = curve([(x - side * 0.004, length * 0.86), (x + side * 0.060, length * 0.84), (x + side * 0.100, length * 0.55), (x + side * 0.085, length * 0.24)], 6)
        volute = spiral((x + side * 0.060, length * 0.27), 0.026, 0.007, 0 if side > 0 else 180, -side * 1.1, 16)
        band = np.vstack([arch, volute[1:]])
        ribbon(mb, band, np.linspace(0.013, 0.008, len(band)), 0.013, BRONZE, lift=0.004 * np.sin(np.linspace(0, math.pi, len(band))))
        for spot in ((0.060, 0.27), (0.020, 0.70)):
            ball(mb, (x + side * spot[0], -0.012, length * spot[1]), 0.0095, BRONZE, 5, 10)
        petal(mb, (x + side * 0.030, length * 0.05), (x + side * 0.112, length * 0.16), 0.012, 0.012, BRONZE, steps=6)
    disc_points = [(x + 0.074 * math.cos(a), length * 0.50 + length * 0.30 * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 25)[:-1]]
    plate(mb, disc_points, -0.0022, 0.0, SLATE, 0.0008)


def regalia_base():
    mb = kit.MeshBuilder("Fit_UmbertoRegalia_Base")
    foot = [(0.523, Z_TOP), (0.523, Z_TOP + 0.036), (0.519, Z_TOP + 0.042), (0.510, Z_TOP + 0.044), (0.510, Z_TOP + 0.050), (0.505, 1.812), (0.400, 1.922), (0.396, 1.930)]
    block = [(0.372, 1.932), (0.372, 1.952), (0.358, 1.962), (0.352, 1.978), (0.352, 1.984), *orders.cavetto((0.352, 1.984), (0.384, 2.030), 5), (0.390, 2.032), (0.390, 2.052), (0.380, 2.060)]
    square_stack(mb, foot + block, OLD_GILT)
    put(finish(mb), UMBERTO, (0, CENTRE_Y))
    leaves = kit.MeshBuilder("Fit_UmbertoRegalia_Leaves")
    for k in range(21):
        x = (k - 10) * 0.0350
        with moved(leaves, at(x, -0.366, 1.990, tilt=28)):
            petal(leaves, (0, 0.0), (0, 0.040), 0.0145, 0.010, OLD_GILT, steps=5, across=3)
    scrolls, leaves = scroll_side(), finish(leaves)
    for front in ((0, -1), (1, 0), (0, 1), (-1, 0)):
        put(scrolls, UMBERTO, (0, CENTRE_Y), front=front)
        put(leaves, UMBERTO, (0, CENTRE_Y), front=front)


def cushion_plan(angle):
    """Distance of the seam from the centre: a square with drawn-out corners and hollow sides."""
    c, s = abs(math.cos(angle)), abs(math.sin(angle))
    square = 1 / max(c, s)
    corner = (min(c, s) / max(c, s)) ** 6
    return CUSHION_HALF * square * (0.955 + 0.115 * corner)


BUTTON_SHARES = (-0.72, -0.36, 0.0, 0.36, 0.72)


def cushion_buttons():
    spots = []
    for quarter in range(4):
        for share in BUTTON_SHARES:
            angle = math.pi / 2 * quarter + math.atan(share)
            r = cushion_plan(angle) - 0.012
            spots.append((r * math.cos(angle), r * math.sin(angle), CUSHION_Z))
    return spots


def cushion_point(angle, latitude):
    """Point on the cushion. latitude: -90 (below) to 90 degrees (middle of the top)."""
    flat = math.cos(latitude) ** 0.42
    r = cushion_plan(angle) * flat
    corner = (min(abs(math.cos(angle)), abs(math.sin(angle))) / max(abs(math.cos(angle)), abs(math.sin(angle)))) ** 4
    height = CUSHION_H / 2 * (1 - 0.35 * corner * flat)
    lift = math.sin(latitude) * height
    return np.array([r * math.cos(angle), r * math.sin(angle), CUSHION_Z + lift])


def cushion_mesh():
    mb = kit.MeshBuilder("Fit_UmbertoRegalia_Cushion")
    buttons = np.array(cushion_buttons())
    angles, latitudes = np.linspace(0, 2 * math.pi, 129), np.linspace(-math.pi / 2, math.pi / 2, 20)
    points, us, vs = [], [], []
    for latitude in latitudes:
        ring = np.array([cushion_point(a, latitude) for a in angles])
        inward = -ring * (1, 1, 0) / np.maximum(np.linalg.norm(ring[:, :2], axis=1), 0.05)[:, None]
        reach = np.linalg.norm(ring[:, None] - buttons[None], axis=2).min(axis=1)
        crease = 0.030 * np.exp(-((reach / 0.045) ** 2)) + 0.010 * np.exp(-((reach / 0.11) ** 2))
        ring = ring + inward * crease[:, None]
        points.append(ring)
        us.append(ring[:, 0])
        vs.append(ring[:, 1] + ring[:, 2])
    mb.grid(points, np.array(us), np.array(vs), BLACK)
    for x, y, z in buttons:
        out = np.array([x, y]) / math.hypot(x, y)
        ball(mb, (x - out[0] * 0.018, y - out[1] * 0.018, z), 0.0165, BRONZE, 6, 12)
    slits(mb)
    for quarter in range(4):
        a = math.pi / 4 + math.pi / 2 * quarter
        r = cushion_plan(a)
        ball(mb, (r * 1.005 * math.cos(a), r * 1.005 * math.sin(a), CUSHION_Z), 0.020, BRONZE, 7, 14)
    return finish(mb, 60)


def slits(mb):
    """Almond openings in the seam that show violet stone, edged with cord."""
    for quarter in range(4):
        limits = (-0.985, *BUTTON_SHARES, 0.985)
        for a, b in zip(limits, limits[1:]):
            t = np.linspace(0, 1, 9)
            shares = a + (b - a) * (0.10 + 0.80 * t)
            rows = {}
            for sign in (-1, 0, 1):
                row = []
                for share, k in zip(shares, t):
                    angle = math.pi / 2 * quarter + math.atan(share)
                    point = cushion_point(angle, sign * 0.17 * math.sin(math.pi * k))
                    out = np.array([math.cos(angle), math.sin(angle), 0])
                    row.append(point + out * (0.004 if sign else 0.006))
                rows[sign] = np.array(row)
            mb.grid([rows[-1], rows[0], rows[1]], run_length(rows[0]), [0, 0.02, 0.04], PORPHYRY)
            for sign in (-1, 1):
                tube(mb, rows[sign], 0.0045, BRONZE, 4)


def draped(x, y):
    """Height of the upper face of the cushion at a plan point."""
    angle, r = math.atan2(y, x), math.hypot(x, y)
    share = min(r / cushion_plan(angle), 0.999)
    latitude = math.acos(share ** (1 / 0.42))
    return cushion_point(angle, latitude)[2]


STOLE_HALF, STOLE_REACH = 0.300, 0.462


def cloth_surface():
    """Grid of points over the cushion and down both sides, rows across the cloth and columns along it, with normals and lengths."""
    hanging = np.linspace(0.135, 0.020, 5)
    top = np.linspace(-STOLE_REACH, STOLE_REACH, 45)
    path = [(-STOLE_REACH - 0.010, -h) for h in hanging] + [(x, None) for x in top] + [(STOLE_REACH + 0.010, -h) for h in hanging[::-1]]
    ys = np.linspace(-STOLE_HALF, STOLE_HALF, 17)
    points = np.array([[(x, y, draped(top[0] * 0.985, y) + z if z is not None else draped(x * 0.985, y) + 0.006) for x, z in path] for y in ys])
    normals = np.cross(np.gradient(points, axis=1), (0.0, 1.0, 0.0))
    normals /= np.linalg.norm(normals, axis=2)[:, :, None]
    return points, normals, run_length(points[8]), ys


@contextmanager
def sewn(mb, cloth):
    """Relief built flat, x across the cloth and z along it, is laid onto the cloth."""
    points, normals, lengths, ys = cloth
    first = len(mb.verts)
    yield mb
    for index, (x, y, z) in enumerate(mb.verts[first:], first):
        column = float(np.interp(z, lengths, np.arange(len(lengths))))
        row = float(np.interp(-x, ys, np.arange(len(ys))))
        a, b = min(int(row), len(ys) - 2), min(int(column), len(lengths) - 2)
        fa, fb = row - a, column - b
        weights = ((1 - fa) * (1 - fb), (1 - fa) * fb, fa * (1 - fb), fa * fb)
        corners = ((a, b), (a, b + 1), (a + 1, b), (a + 1, b + 1))
        base = sum(w * points[c] for w, c in zip(weights, corners))
        normal = sum(w * normals[c] for w, c in zip(weights, corners))
        mb.verts[index] = tuple(base + normal * (0.003 - y))


def feathers(mb, length):
    """Overlapping pointed scales with a mid rib and a bead between them; they point to the two hems."""
    pitch, across = 0.047, 9
    count = int((length / 2 - 0.060) / pitch)
    for side in (-1, 1):
        for k in range(count, -1, -1):
            start = length / 2 + side * (0.012 + pitch * k)
            for m in range(across + k % 2 - 1):
                x = (m - (across + k % 2 - 2) / 2) * 0.064
                if k < 3 and abs(x) < 0.13:
                    continue
                petal(mb, (x, start - side * 0.012), (x, start + side * pitch * 1.45), 0.034, 0.012 - 0.0003 * k, BRONZE, steps=5)
                petal(mb, (x, start), (x, start + side * pitch * 1.25), 0.007, 0.016, BRONZE, steps=3, across=3)
                ball(mb, (x + 0.032, -0.004, start + side * 0.030), 0.0050, BRONZE, 2, 6)
        hem = length / 2 + side * (length / 2 - 0.028)
        for m in range(23):
            ball(mb, ((m - 11) * 0.0252, -0.002, hem), 0.0080, BRONZE, 3, 7)


def stole_mesh():
    """Patterned cloth over the cushion from left to right, its ends hanging with five medallions each."""
    mb = kit.MeshBuilder("Fit_UmbertoRegalia_Stole")
    cloth = cloth_surface()
    points, normals, lengths, ys = cloth
    mb.grid(points, lengths, ys, BRONZE)
    for end in (slice(0, 8), slice(-8, None)):
        mb.grid((points - 0.004 * normals)[:, end], lengths[end], ys, BRONZE, flip=True)
    with sewn(mb, cloth):
        feathers(mb, lengths[-1])
    for side in (-1, 1):
        end = points[:, 0 if side < 0 else -1]
        for y in np.linspace(-STOLE_HALF + 0.04, STOLE_HALF - 0.04, 5):
            z = float(np.interp(y, ys, end[:, 2]))
            medallion(mb, (side * (STOLE_REACH + 0.010), y, z), side)
        tube(mb, [(side * (STOLE_REACH + 0.012), y, z + 0.004) for y, z in zip(ys, end[:, 2])], 0.006, BRONZE, 6)
    for row in (points[0], points[-1]):
        tube(mb, row + (0, 0, 0.004), 0.0070, BRONZE, 5)
    return finish(mb, 40)


def medallion(mb, top, side):
    x, y, z = top
    tube(mb, [(x, y, z), (x, y, z - 0.040)], 0.006, BRONZE, 6)
    with moved(mb, at(x, y, z - 0.070, turn=90 * side)):
        disc(mb, [0.0325, 0.032, 0.028, 0.024, 0.0], [-0.010, 0.006, 0.011, 0.008, 0.008], BRONZE, 20)
        disc(mb, [0.032, 0.0], [0.010, 0.010], BRONZE, 20)
        rosette(mb, 0.018, 0.014, BRONZE, petals=6, segments=24)
    with moved(mb, at(x, y, z - 0.070, turn=-90 * side)):
        disc(mb, [0.032, 0.0], [0.010, 0.010], BRONZE, 20)


def crown_sector():
    """One of the six hinged plates of the Iron Crown: gem column, beaded edges, cross of rosettes with enamel spots."""
    mb = kit.MeshBuilder("Fit_UmbertoRegalia_CrownPlate")
    half = math.radians(30)
    angles = np.linspace(-half, half, 13)
    profile = [(-0.006, 0.0), (0.004, 0.0), (0.006, 0.004), (0.006, 0.014), (0.000, 0.017), (0.000, CROWN_H - 0.017), (0.006, CROWN_H - 0.014), (0.006, CROWN_H - 0.004), (0.004, CROWN_H), (-0.006, CROWN_H), (-0.010, CROWN_H * 0.96), (-0.010, 0.0)]
    points = [[((CROWN_R + out) * math.sin(a), -(CROWN_R + out) * math.cos(a), z) for a in angles] for out, z in profile]
    mb.grid(points, angles * CROWN_R, run_length(profile), BRONZE)
    middle = CROWN_H / 2
    for z in (middle - 0.047, middle, middle + 0.047):
        with moved(mb, on_band(0.0, z)):
            disc(mb, [0.0235, 0.023, 0.018, 0.016], [0.0, 0.007, 0.010, 0.006], OLD_GILT, 18)
            ball(mb, (0, -0.004, 0), 0.0135, SAPPHIRE if z == middle else GARNET, 6, 14)
    for side in (-1, 1):
        for z in np.linspace(0.024, CROWN_H - 0.024, 12):
            with moved(mb, on_band(side * 8.6, z)):
                ball(mb, (0, 0, 0), 0.0055, OLD_GILT, 4, 7)
    with moved(mb, on_band(30.0, middle)):
        disc(mb, [0.0215, 0.021, 0.016], [0.0, 0.008, 0.010], BRONZE, 18)
        ball(mb, (0, -0.006, 0), 0.0135, GARNET, 6, 14)
    for da, dz in ((0, 0.045), (0, -0.045), (13.0, 0), (-13.0, 0)):
        with moved(mb, on_band(30.0 + da, middle + dz)):
            rosette(mb, 0.0215, 0.018, BRONZE, petals=5, segments=25)
    for da in (-1, 1):
        for dz in (-1, 1):
            with moved(mb, on_band(30.0 + 13.2 * da, middle + 0.050 * dz)):
                disc(mb, [0.0075, 0.0060, 0.0], [0.0, 0.0050, 0.0055], SILVER, 10)
            with moved(mb, on_band(30.0 + 6.6 * da, middle + 0.022 * dz, roll=-45 * da * dz)):
                petal(mb, (0, 0.012), (0, -0.010), 0.0065, 0.0060, SILVER, steps=4, across=3)
    return finish(mb)


def on_band(degrees, z, roll=0.0):
    a = math.radians(degrees)
    return at(CROWN_R * math.sin(a), -CROWN_R * math.cos(a), z, turn=degrees, roll=roll)


def crown():
    plate_mesh = crown_sector()
    for k in range(6):
        a = math.radians(60 * k)
        put(plate_mesh, UMBERTO, (0, CENTRE_Y), CROWN_Z, front=(math.sin(a), -math.cos(a)))


def sceptre_mesh():
    mb = kit.MeshBuilder("Fit_UmbertoRegalia_Sceptre")
    rod = [(0.0, -0.545), (0.020, -0.540), (0.034, -0.520), (0.030, -0.492), (0.018, -0.482), (0.030, -0.470), (0.030, -0.440), (0.019, -0.430), (0.017, 0.360)]
    head = [(0.026, 0.372), (0.030, 0.390), (0.022, 0.404), (0.034, 0.412), (0.034, 0.450), (0.022, 0.458), (0.030, 0.470), (0.038, 0.500), (0.030, 0.530), (0.0, 0.540)]
    turned(mb, rod + head, BRONZE, 20)
    return finish(mb)


def collar_mesh():
    """Collar of the Annunziata: two bands of openwork knots that meet over the front edge, with an oval pendant."""
    mb = kit.MeshBuilder("Fit_UmbertoRegalia_Collar")
    right = [(0.175, -0.120), (0.150, -0.220), (0.105, -0.330), (0.050, -0.415), (0.0, -0.452)]
    path = curve(right, 5)
    for side in (-1, 1):
        points = []
        for x, y in path:
            z = draped(x, y) + 0.012 if y > -0.425 else CUSHION_Z + 0.062 - (-0.425 - y) * 1.9
            points.append((side * x, y - (0.012 if y < -0.40 else 0.0), z))
        points = np.array(points)
        normal = np.cross(np.gradient(points, axis=0), (0, 0, 1.0))
        normal /= np.maximum(np.linalg.norm(normal, axis=1), 1e-6)[:, None]
        t = np.linspace(0, 1, len(points))
        fine = np.linspace(0, 1, 71)
        base = np.stack([np.interp(fine, t, points[:, k]) for k in range(3)], axis=1)
        across = np.stack([np.interp(fine, t, normal[:, k]) for k in range(3)], axis=1)
        for phase in (0.0, 0.5, 1.0, 1.5):
            weave = base + across * (0.026 * np.sin((fine * 14 + phase) * math.pi))[:, None]
            weave[:, 2] += 0.004 * np.cos((fine * 28 + phase) * math.pi)
            tube(mb, weave, 0.0034, BRONZE, 4)
        for edge in (-0.030, 0.030):
            tube(mb, base + across * edge, 0.0030, BRONZE, 4)
        for index in range(5, 71, 11):
            ball(mb, tuple(base[index] + (0, 0, 0.004)), 0.0095, BRONZE, 5, 9)
    pendant(mb)
    return finish(mb)


def pendant(mb):
    y, top = -0.478, CUSHION_Z + 0.010
    ball(mb, (0, y, top), 0.017, BRONZE, 6, 12)
    tube(mb, [(0, y, top), (0, y, top - 0.045)], 0.004, BRONZE, 6)
    centre = top - 0.105
    for shift in (0.0, math.pi / 5):
        knot = [((0.043 + 0.011 * math.cos(5 * a + shift * 5)) * math.sin(a), y + 0.004 * math.sin(5 * a), centre + (0.058 + 0.011 * math.cos(5 * a + shift * 5)) * math.cos(a)) for a in np.linspace(0, 2 * math.pi, 61)[:-1]]
        tube(mb, knot, 0.0036, BRONZE, 5, closed=True)
    petal_points = [((-0.012, centre + 0.032), (0.004, centre - 0.030)), ((0.016, centre + 0.020), (0.010, centre - 0.026))]
    with moved(mb, at(0, y, 0)):
        for start, end in petal_points:
            petal(mb, start, end, 0.014, 0.012, BRONZE, steps=5)
        for a in np.linspace(0, 2 * math.pi, 7)[:-1]:
            ball(mb, (-0.016 + 0.0075 * math.cos(a), -0.008, centre - 0.022 + 0.0075 * math.sin(a)), 0.0036, SILVER, 4, 6)


def regalia():
    regalia_base()
    put(cushion_mesh(), UMBERTO, (0, CENTRE_Y))
    put(stole_mesh(), UMBERTO, (0, CENTRE_Y))
    crown()
    x_axis = kit.Matrix.Rotation(math.pi / 2, 4, "Y")
    sceptre = sceptre_mesh()
    sceptre.transform(x_axis)
    put(sceptre, UMBERTO, (0, CENTRE_Y + 0.215), draped(0.0, 0.215) + 0.030)
    put(collar_mesh(), UMBERTO, (0, CENTRE_Y))


def bloom(mb, x, z, r, mat, rng, y=0.0):
    """Ruffled flower head."""
    petals = rng.integers(6, 9)
    phase = rng.uniform(0, 6.28)
    lean = at(x, y, z, turn=rng.uniform(-25, 25), tilt=rng.uniform(-25, 25))

    def lift(rho, a):
        return 0.42 * r * abs(math.sin(petals * a / 2 + phase + 9 * rho / r)) ** 0.7 * min(1.0, 3 * rho / r)

    with moved(mb, lean):
        disc(mb, [r, 0.78 * r, 0.50 * r, 0.24 * r, 0.0], [0.02 * r, 0.20 * r, 0.42 * r, 0.62 * r, 0.40 * r], mat, 10, lift=lift)


def shield_outline(share):
    """Half width of the shield at a height share 0..1."""
    return 0.165 * min(1.0, 0.28 + 1.55 * share ** 0.75) if share < 0.6 else 0.165


def flower_shield():
    """Savoy shield of artificial flowers with a gilt crown of sheet metal."""
    mb = kit.MeshBuilder("Fit_Umberto_FlowerShield")
    rng = np.random.default_rng(3)
    height = 0.54
    outline = [(shield_outline(t) * 0.99, t * height) for t in np.linspace(0, 1, 13)]
    plate(mb, [(x, z) for x, z in outline] + [(-x, z) for x, z in outline[::-1]], -0.020, 0.0, LEAF, 0.004)
    step = 0.030
    for row, z in enumerate(np.arange(0.030, height, step * 0.88)):
        half = shield_outline(z / height)
        for x in np.arange(-half, half + 0.001, step) + (row % 2) * step / 2:
            border = half - abs(x) < 0.040 or z < 0.055 or height - z < 0.045
            if abs(x) > half + 0.004 or border:
                continue
            cross = abs(x) < 0.030 or abs(z - 0.300) < 0.030
            bloom(mb, x + rng.uniform(-0.004, 0.004), z + rng.uniform(-0.004, 0.004), 0.021, WHITE_FLOWER if cross else RED_FLOWER, rng, -0.026)
    edge = [(shield_outline(t) - 0.012, t * height) for t in np.linspace(0.05, 0.97, 13)]
    top = [(x, height - 0.010) for x in np.linspace(0.11, -0.11, 6)]
    for x, z in edge + top + [(-x, z) for x, z in edge]:
        bloom(mb, x, z, 0.027, BLUE_FLOWER, rng, -0.028)
        for _ in range(2):
            a = rng.uniform(0, 6.28)
            with moved(mb, at(0, -0.022, 0)):
                petal(mb, (x, z), (x + 0.052 * math.cos(a), z + 0.052 * math.sin(a)), 0.013, 0.012, LEAF, steps=4, across=3)
    bloom(mb, 0.0, 0.300, 0.026, BLUE_FLOWER, rng, -0.036)
    with moved(mb, at(0, -0.012, height + 0.012)):
        sheet_crown(mb)
    lean = 9.0
    put_leaning(mb, lean)


def sheet_crown(mb):
    """Flat royal crown cut from brass sheet."""
    plate(mb, [(-0.085, 0.0), (0.085, 0.0), (0.085, 0.014), (-0.085, 0.014)], -0.004, 0.0, BRASS, 0.001, back=True)
    plate(mb, [(-0.040, 0.014), (0.040, 0.014), (0.062, 0.110), (-0.062, 0.110)], -0.003, 0.0, BRASS, 0.001, back=True)
    plate(mb, [(-0.066, 0.108), (0.066, 0.108), (0.070, 0.128), (-0.070, 0.128)], -0.007, 0.0, BRASS, 0.002, back=True)
    for x, bend in ((-0.066, -0.032), (-0.034, -0.020), (0.0, 0.0), (0.034, 0.020), (0.066, 0.032)):
        arch = curve([(x, 0.126), (x + bend, 0.160), (x * 0.75 + bend * 0.6, 0.194), (0, 0.204)], 5) if x else [(0, 0.126), (0, 0.165), (0, 0.204)]
        tube(mb, [(p[0], -0.003, p[1]) for p in arch], 0.0045, BRASS, 6)
        ball(mb, (x, -0.004, 0.136), 0.008, BRASS, 5, 9)
    ball(mb, (0, -0.003, 0.212), 0.012, BRASS, 6, 10)
    for start, end in (((0, 0.220), (0, 0.258)), ((-0.014, 0.241), (0.014, 0.241))):
        tube(mb, [(start[0], -0.003, start[1]), (end[0], -0.003, end[1])], 0.0045, BRASS, 6)


def put_leaning(mb, degrees):
    lean = at(0, 0, 0, tilt=-degrees)
    mb.verts = [tuple(lean @ kit.Vector(v)) for v in mb.verts]
    put(finish(mb), UMBERTO, (0.0, CENTRE_Y - 0.735), 0.352)


def build():
    altar_body()
    regalia()
    flower_shield()
