"""Bronze-framed alabaster slab of Umberto I with its laurel wreaths and the festoon frieze above it."""

import math

import numpy as np

import kit
import orders
from parts import cladding as cl
from parts.fit_east_tombs_kit import (
    BRONZE, IRON, ROMAN, UMBERTO, VIOLET, WALL, WALL_R, arc_at, bent, book_matched, moulding, put, put_round, ring_veneer,
)
from parts.fit_kit import at, curve, finish, moved, on_exedra_wall, plate, raised_letters, spiral
from parts.fit_ornament import ball, disc, leafy_tube, petal, ribbon, rosette, shell, tube, turned

HONEY = "alabaster_honey"
ROSE_ALABASTER = "alabaster_rose"
OLD_GILT = "gilt_bronze_aged"
EDGE = arc_at(39.0)
FRAME_Z = (3.27, 5.13)
LEAVES, BAND, EGGS = 0.125, 0.140, 0.105
Z_CORNICE, Z_FRIEZE, Z_TOP = 5.13, 5.385, 6.22
FRIEZE_HALF = arc_at(58.25)
FIELD_D, FRIEZE_D = 0.036, 0.036

SEGMENT = 3.0
UNIT = 16.2
WREATH_ANGLE, WREATH_Z = 25.4, 4.20


def body(c):
    """Moulded frame without its ornament, the rose band and the alabaster field."""
    rect = (-EDGE, EDGE, *FRAME_Z)
    c.frame(WALL, rect, [(0, 0.02), (0, 0.082), (0.006, 0.090), (0.014, 0.086), (0.016, 0.070), (LEAVES - 0.012, 0.056), (LEAVES - 0.010, 0.064), (LEAVES - 0.002, 0.064), (LEAVES, 0.046)], BRONZE)
    band = cl.inset(rect, LEAVES)
    rose_band(c, band)
    inner = cl.inset(band, BAND)
    c.frame(WALL, inner, [(0, 0.044), (0.002, 0.062), (0.010, 0.066), (0.016, 0.060), (0.018, 0.054), (EGGS - 0.022, 0.044), (EGGS - 0.020, 0.050), (EGGS - 0.006, 0.050), (EGGS, FIELD_D - 0.004)], BRONZE)
    alabaster(c, cl.inset(inner, EGGS))


def rose_band(c, rect):
    s0, s1, z0, z1 = rect
    slabs = 14
    joints = list(np.linspace(s0, s1, slabs + 1))
    for low, high, seed in ((z0, z0 + BAND, 0.2), (z1 - BAND, z1, 1.1)):
        book_matched(c.mb, WALL, joints, low, high, 0.045, ROSE_ALABASTER, upright=True, seed=seed)
    for low, high in ((s0, s0 + BAND), (s1 - BAND, s1)):
        book_matched(c.mb, WALL, [low, high], z0 + BAND, z1 - BAND, 0.045, ROSE_ALABASTER, seed=0.6)


def alabaster(c, rect):
    """Two rows of eight slabs; the bands run in rings round the middle of every second joint."""
    s0, s1, z0, z1 = rect
    joints, middle = np.linspace(s0, s1, 9), (z0 + z1) / 2
    for k, (a, b) in enumerate(zip(joints, joints[1:])):
        heart = b if k % 2 else a
        for row, (low, high, level) in enumerate(((z0, middle, z0 - 0.12), (middle, z1, z1 + 0.12))):
            ring_veneer(c.mb, WALL, (a, b, low, high), (heart, level), FIELD_D, HONEY, squash=0.92, seed=0.35 * (k // 2) + 0.12 * row)


def lower_mouldings(c):
    profile = [(0.02, -0.07), (0.128, -0.07), (0.128, -0.012), (0.122, -0.004), (0.115, 0), (0.115, 0.034), *orders.cyma_reversa((0.112, 0.036), (0.094, 0.084), 8), (0.088, 0.088), (0.088, 0.112), *orders.cavetto((0.100, 0.114), (0.086, 0.150), 6), (0.084, 0.168), (0.02, 0.168)]
    moulding(c, profile, FRAME_Z[0] - 0.17, OLD_GILT, EDGE)


def cornice(c):
    profile = [(0.02, 0), (0.092, 0), (0.096, 0.010), (0.090, 0.020), *orders.cavetto((0.090, 0.022), (0.140, 0.084), 8), (0.146, 0.086), (0.146, 0.098), (0.150, 0.100), (0.186, 0.222), (0.200, 0.224), (0.204, 0.232), (0.204, 0.248), (0.198, 0.255), (0.02, 0.255)]
    moulding(c, profile, Z_CORNICE, OLD_GILT, EDGE)


def frieze_ground(c):
    joints = list(np.linspace(-FRIEZE_HALF, FRIEZE_HALF, 13))
    book_matched(c.mb, WALL, joints, Z_FRIEZE, Z_TOP, FRIEZE_D, VIOLET, seed=0.8, tilt=25)


def egg(mb, x, width, height):
    """One egg in its shell with half a dart on each side; the unit stands on z = 0."""
    with moved(mb, at(x, 0, height * 0.52, scale=1.0)):
        rows = []
        angles = np.linspace(0, 2 * math.pi, 11)
        for share, lift in ((1.0, 0.0), (0.86, 0.6), (0.5, 0.95), (0.0, 1.0)):
            rows.append(np.stack([0.27 * width * share * np.cos(angles), np.full(11, -0.24 * width * lift), 0.40 * height * share * np.sin(angles)], axis=1))
        rows = np.array(rows)
        mb.grid(rows, rows[:, :, 0], rows[:, :, 2], OLD_GILT)
    rim = [(x + 0.40 * width * math.cos(a), -0.05 * width, 0.56 * height + 0.52 * height * math.sin(a)) for a in np.radians(np.linspace(170, 370, 11))]
    tube(mb, rim, 0.055 * width, BRONZE, 4)
    petal(mb, (x + width / 2, height * 0.95), (x + width / 2, height * 0.04), 0.07 * width, 0.16 * width, BRONZE, steps=3, across=3)


def heart_leaf(mb, x, width, height):
    """Water leaf with a mid rib between two smaller tips."""
    petal(mb, (x, height * 0.98), (x, 0.0), 0.44 * width, 0.22 * width, BRONZE, steps=6)
    petal(mb, (x, height * 0.80), (x, height * 0.20), 0.15 * width, 0.36 * width, OLD_GILT, steps=4, across=3)
    petal(mb, (x + width / 2, height * 0.92), (x + width / 2, height * 0.25), 0.10 * width, 0.15 * width, OLD_GILT, steps=3, across=3)


def fan(mb, x, width, height):
    """Upright shell in an arch, the unit of the crowning strip."""
    with moved(mb, at(x, 0, 0.10 * height)):
        shell(mb, 0.44 * width, 0.13 * width, OLD_GILT, ribs=7, opening=190)
        arch = [(0.47 * width * math.cos(a), -0.02, 0.05 * height + 0.80 * height * math.sin(a) ** 0.8) for a in np.linspace(0.001, math.pi - 0.001, 13)]
        tube(mb, arch, 0.030 * width, OLD_GILT, 4)
    ball(mb, (x + width / 2, 0, 0.82 * height), 0.055 * width, OLD_GILT, 4, 6)


def tilted(low, high, height):
    """Bed of a strip whose front moves from depth low at its foot to depth high at its head."""
    return at(0, -low, 0, tilt=math.degrees(math.atan2(high - low, height)))


def row(mb, unit, count, pitch, height):
    for k in range(count):
        unit(mb, (k - (count - 1) / 2) * pitch, pitch, height)


def strip_mesh(name, unit, count, height, low, high, inverted=False, span=SEGMENT):
    """Ornament strip of one SEGMENT, bent to the wall."""
    mb = kit.MeshBuilder(name)
    pitch = arc_at(span) / count
    turned_over = at(0, 0, height, roll=180) if inverted else at()
    with bent(mb), moved(mb, turned_over), moved(mb, tilted(low, high, height)):
        row(mb, unit, count, pitch, height)
    return mb.to_mesh(50.0)


def side_mesh(name, unit, length, pitch, height, low, high, side):
    """Upright ornament strip; its foot looks to the outer edge."""
    mb = kit.MeshBuilder(name)
    count = round(length / pitch)
    with bent(mb), moved(mb, at(roll=90 * side)), moved(mb, tilted(low, high, height)):
        row(mb, unit, count, length / count, height)
    return mb.to_mesh(50.0)


def ring_of(mesh, count, z, span=SEGMENT):
    for k in range(count):
        put_round(mesh, (k - (count - 1) / 2) * span, z)


def ornament():
    leaves = LEAVES - 0.030
    eggs = EGGS - 0.042
    z0, z1 = FRAME_Z
    foot = strip_mesh("Fit_Umberto_LeavesUp", heart_leaf, 4, leaves, 0.070, 0.058)
    ring_of(foot, 26, z0 + 0.016)
    head = strip_mesh("Fit_Umberto_LeavesDown", heart_leaf, 4, leaves, 0.070, 0.058, inverted=True)
    ring_of(head, 26, z1 - LEAVES + 0.012)
    first = LEAVES + BAND + 0.018
    span = 2 * math.degrees((EDGE - first) / WALL_R) / 24
    egg_row = strip_mesh("Fit_Umberto_Eggs", egg, 4, eggs, 0.050, 0.046, span=span)
    ring_of(egg_row, 24, z0 + first, span)
    ring_of(egg_row, 24, z1 - first - eggs, span)
    ring_of(strip_mesh("Fit_Umberto_Fans", fan, 2, 0.122, 0.152, 0.188), 26, Z_CORNICE + 0.100)
    height, inner = z1 - z0, z1 - z0 - 2 * first
    for side in (-1, 1):
        leaf_side = side_mesh(f"Fit_Umberto_LeavesSide{side}", heart_leaf, height - 0.05, 0.057, leaves, 0.070, 0.058, side)
        put_round(leaf_side, math.degrees(side * (EDGE - 0.016) / WALL_R), (z0 + z1) / 2)
        egg_side = side_mesh(f"Fit_Umberto_EggsSide{side}", egg, inner - 2 * eggs, 0.057, eggs, 0.050, 0.046, side)
        put_round(egg_side, math.degrees(side * (EDGE - first) / WALL_R), (z0 + z1) / 2)


def rosettes():
    mb = kit.MeshBuilder("Fit_Umberto_Rosette")
    rosette(mb, 0.058, 0.024, BRONZE, petals=8, segments=48)
    disc(mb, [0.016, 0.013, 0.0], [0.026, 0.034, 0.036], OLD_GILT, 12)
    mesh = finish(mb)
    middle = LEAVES + BAND / 2
    reach = EDGE - middle
    spots = [(s, z) for s in np.linspace(-reach, reach, 8) for z in (FRAME_Z[0] + middle, FRAME_Z[1] - middle)]
    spots += [(side * reach, z) for side in (-1, 1) for z in (3.27 + 0.66, 5.13 - 0.66)]
    for s, z in spots:
        plan, front = on_exedra_wall(math.degrees(s / WALL_R), 0.046)
        put(mesh, UMBERTO, plan, z, front)


def inscription():
    mb = kit.MeshBuilder("Fit_Umberto_Letters")
    with bent(mb, d=FIELD_D):
        raised_letters(mb, "VMBERTO · I", ROMAN, 0.180, 0.0, 4.245, IRON, depth=0.004, spacing=1.10, width=1.76)
        raised_letters(mb, "RE · D'ITALIA", ROMAN, 0.180, 0.0, 3.925, IRON, depth=0.004, spacing=1.10, width=2.07)
    put_round(mb.to_mesh(25.0))


def bow(mb, mat, size=1.0):
    """Two loops of a ribbon with a knot."""
    for side in (-1, 1):
        loop = curve([(0, 0), (side * 0.045, 0.060), (side * 0.115, 0.085), (side * 0.135, 0.050), (side * 0.080, 0.022), (0, 0)], 5) * size
        ribbon(mb, loop, 0.014 * size, 0.010 * size, mat, lift=0.028 * size * np.sin(np.linspace(0, math.pi, len(loop))))
    ball(mb, (0, -0.010 * size, 0), 0.017 * size, mat, 5, 8)


def arrow(mb, tip, direction, size, mat):
    d = np.array(direction, float) / np.hypot(*direction)
    petal(mb, tuple(tip), tuple(np.array(tip) + d * size), 0.30 * size, 0.16 * size, mat, steps=5)


def tails(mb, mat):
    """Snaking ribbon ends below the wreath, each with an arrow tip."""
    for side in (-1, 1):
        path = curve([(side * 0.02, -0.33), (side * 0.09, -0.40), (side * 0.19, -0.37), (side * 0.255, -0.41), (side * 0.225, -0.485), (side * 0.29, -0.53), (side * 0.36, -0.495)], 6)
        ribbon(mb, path, 0.019, 0.008, mat, lift=0.018 * np.abs(np.sin(np.linspace(0, 3 * math.pi, len(path)))))
        arrow(mb, path[-1], (side * 1.0, 0.32), 0.060, mat)


def jewelled_cross(mb):
    waist, flare = 0.018, 0.034
    outline = []
    for a, b, long in ((0, -1, 0.180), (1, 0, 0.118), (0, 1, 0.150), (-1, 0, 0.118)):
        outline += [(a * long + b * flare, b * long - a * flare), (a * long - b * flare, b * long + a * flare), ((a - b) * waist, (b + a) * waist)]
    plate(mb, [(x, z + 0.012) for x, z in outline], -0.024, 0.0, BRONZE, 0.003)
    for a, b, long in ((0, -1, 0.165), (1, 0, 0.103), (0, 1, 0.135), (-1, 0, 0.103)):
        for r in np.arange(0.0, long + 0.001, 0.034):
            ball(mb, (a * r, -0.026, b * r + 0.012), 0.0095, OLD_GILT, 4, 8)


def hanging_letters(mb):
    for side, sign in ((-1, "A"), (1, "ω")):
        x = side * 0.082
        tube(mb, [(x, -0.012, 0.008), (x, -0.012, -0.030)], 0.0035, BRONZE, 5)
        raised_letters(mb, sign, ROMAN, 0.062, x, -0.092, BRONZE, y=-0.002, depth=0.012)


def wreath(mb):
    ring = [(0.285 * math.sin(a), -0.040, 0.285 * math.cos(a)) for a in np.linspace(0, 2 * math.pi, 73)]
    leafy_tube(mb, ring, 0.066, BRONZE, leaf=0.056, around=7, relief=0.22, steps=(5, 4), turn_at=0.5, closed=True)
    turned_ring = np.linspace(0, 2 * math.pi, 45)
    for k in range(44):
        a = turned_ring[k]
        ball(mb, (0.208 * math.sin(a), -0.010, 0.208 * math.cos(a)), 0.0085, OLD_GILT, 3, 6)
    tube(mb, [(0.196 * math.sin(a), -0.004, 0.196 * math.cos(a)) for a in turned_ring[:-1]], 0.005, BRONZE, 5, closed=True)
    for a in np.radians([0, 60, 120, 180, 240, 300]):
        for shift in (-0.09, 0.09):
            band = [(r * math.sin(a + shift * k), r * math.cos(a + shift * k)) for r, k in ((0.222, 1), (0.285, 0), (0.348, -1))]
            ribbon(mb, curve(band, 4), 0.012, 0.004, BRONZE, lift=[0.040 + 0.066 * math.sin(math.pi * t) for t in np.linspace(0.08, 0.92, 9)])
    with moved(mb, at(0, -0.05, 0.345)):
        bow(mb, BRONZE)
    with moved(mb, at(0, -0.004, 0)):
        tails(mb, BRONZE)
    jewelled_cross(mb)
    hanging_letters(mb)


def on_curve(name, build_flat, d):
    mb = kit.MeshBuilder(name)
    with bent(mb, d=d):
        build_flat(mb)
    return finish(mb)


def candelabrum(mb):
    """Turned shaft with a capital, a flame, two beaded cords and a winged foot."""
    knops = []
    for k in range(3):
        z = 0.150 + 0.140 * k
        knops += [(0.030, z), (0.052, z + 0.008), (0.058, z + 0.020), (0.048, z + 0.036), (0.030, z + 0.048), (0.026, z + 0.054), (0.040, z + 0.062)]
        knops += [(0.044, z + 0.070), (0.044, z + 0.098), (0.040, z + 0.106), (0.056, z + 0.112), (0.056, z + 0.122), (0.034, z + 0.130), (0.026, z + 0.136)]
    crown = [(0.030, 0.572), (0.046, 0.584), (0.036, 0.600), (0.040, 0.640), (0.056, 0.676), (0.078, 0.690), (0.080, 0.700), (0.050, 0.706), (0.054, 0.728), (0.046, 0.738), (0.0, 0.738)]
    with moved(mb, at(0, -0.045, 0)):
        turned(mb, [(0.0, 0.128), (0.046, 0.128), (0.054, 0.138), *knops, *crown], OLD_GILT, 18)
        for a in np.linspace(0, 2 * math.pi, 9)[:-1]:
            root = np.array([0.032 * math.sin(a), -0.032 * math.cos(a), 0.732])
            tube(mb, [root, root * (1.3, 1.3, 1) + (0, 0, 0.028), root * (0.8, 0.8, 1) + (0.010, 0, 0.056), root * (0.4, 0.4, 1) + (0, 0, 0.082)], [0.012, 0.014, 0.009, 0.002], OLD_GILT, 5)
            leaf = np.array([0.050 * math.sin(a), 0.642])
            if math.cos(a) > -0.1:
                with moved(mb, at(0, -0.040 * math.cos(a), 0)):
                    petal(mb, (leaf[0] * 0.75, 0.604), (leaf[0] * 1.25, 0.682), 0.015, 0.016, OLD_GILT, steps=4)
    for side in (-1, 1):
        with moved(mb, at(side * 0.078, -0.050, 0.690)):
            volute = [(p[0] * side, -0.004, p[1]) for p in spiral((0, 0), 0.030, 0.006, 90, -1.3, 16)]
            tube(mb, volute, 0.009, OLD_GILT, 5)
        cord(mb, side)
        for k in range(4):
            root, tip = (side * (0.030 + 0.012 * k), 0.105 - 0.022 * k), (side * (0.125 - 0.012 * k), 0.118 - 0.030 * k)
            petal(mb, root, tip, 0.017, 0.040 - 0.004 * k, OLD_GILT, steps=5)
    ball(mb, (0, -0.052, 0.098), 0.026, OLD_GILT, 6, 10, 1.25)
    petal(mb, (0, 0.085), (0, 0.004), 0.045, 0.060, OLD_GILT, lobes=3, steps=9)


def cord(mb, side):
    """Beaded cord with a tassel beside the shaft."""
    path = curve([(side * 0.078, -0.030, 0.655), (side * 0.100, -0.022, 0.40), (side * 0.108, -0.020, 0.150)], 6)
    tube(mb, path, 0.0035, BRONZE, 4)
    for t in np.linspace(0.06, 0.94, 10):
        x, y, z = path[min(int(t * (len(path) - 1)), len(path) - 1)]
        ball(mb, (x, y - 0.002, z), 0.0095, BRONZE, 4, 6, 1.4)
    turned(mb, [(0.002, 0.050), (0.018, 0.058), (0.013, 0.095), (0.016, 0.108), (0.004, 0.150)], BRONZE, 8, centre=(side * 0.110, -0.020))


def fruits(mb, swag):
    """Round fruits half sunk into the leaves of the garland."""
    rng = np.random.default_rng(7)
    for k in range(46):
        t = 0.08 + 0.84 * (k + rng.uniform(0, 0.8)) / 46
        x, y, z = swag[int(t * (len(swag) - 1))]
        a, r = rng.uniform(-1.25, 1.25), fruit_radius(t)
        size = rng.uniform(0.013, 0.021)
        ball(mb, (x + rng.uniform(-0.010, 0.010), y - r * 0.98 * math.cos(a), z + r * 0.98 * math.sin(a)), size, OLD_GILT, 4, 7)


def fruit_radius(t):
    return 0.038 + 0.046 * math.sin(math.pi * t) ** 0.7


def festoon(mb):
    """Garland between two candelabra with the olive branch above it and the ribbon below."""
    half = arc_at(UNIT) / 2
    ends, sag = (half - 0.150, 0.520), 0.285
    t = np.linspace(-1, 1, 41)
    swag = np.stack([t * ends[0], -0.052 - 0.012 * (1 - t**2), ends[1] - sag * (1 - np.abs(t) ** 2.1)], axis=1)
    leafy_tube(mb, swag, fruit_radius, OLD_GILT, leaf=0.050, around=6, relief=0.24, steps=(5, 4), turn_at=0.5)
    fruits(mb, swag)
    for shift in (-0.022, 0.022):
        x = np.array([shift, 0.0, -shift]) * 2.2
        ribbon(mb, curve(np.stack([x, np.array([0.150, 0.235, 0.322])], axis=1), 5), 0.013, 0.004, BRONZE, lift=[0.060 + 0.090 * math.sin(math.pi * k) for k in np.linspace(0.06, 0.94, 11)])
    for side in (-1, 1):
        calyx(mb, side, half)
        olive_branch(mb, side)
        curl(mb, side)
        flying_band(mb, side, half)
    with moved(mb, at(0, 0, 0.665)):
        rosette(mb, 0.046, 0.026, OLD_GILT, petals=6, segments=36)
        with moved(mb, at(0, 0, 0.012, scale=0.95)):
            bow(mb, BRONZE)
        for side in (-1, 1):
            tail = curve([(side * 0.125, 0.060), (side * 0.185, 0.095), (side * 0.215, 0.050), (side * 0.262, 0.068)], 5)
            ribbon(mb, tail, 0.011, 0.007, BRONZE)
    sprig(mb, [(0, 0.640), (0.006, 0.540), (-0.004, 0.430)], 5, 0.085, 0.020)


def calyx(mb, side, half):
    """Gathered acanthus sleeve from the end of the garland up to the candelabrum."""
    foot, head = np.array([side * (half - 0.165), 0.500]), np.array([side * (half - 0.075), 0.700])
    axis = [(foot[0], -0.052, foot[1]), ((foot[0] * 0.55 + head[0] * 0.45), -0.054, 0.590), (head[0], -0.050, head[1])]
    tube(mb, curve(axis, 5), np.interp(np.linspace(0, 1, 11), [0, 0.35, 1], [0.050, 0.030, 0.011]), OLD_GILT, 9)
    down = (foot - head) / np.hypot(*(foot - head))
    across = np.array([-down[1], down[0]])
    for shift in (-0.032, 0.0, 0.032):
        with moved(mb, at(0, -0.066 if shift == 0 else -0.050, 0)):
            petal(mb, tuple(foot - down * 0.090 + across * shift * 0.5), tuple(foot + down * 0.052 + across * shift * 1.5), 0.022, 0.034, OLD_GILT, lobes=3, steps=9)


def sprig(mb, points, pairs, length, width):
    """Stem with paired leaves in relief."""
    path = curve(points, 6)
    tube(mb, [(x, -0.008, z) for x, z in path], 0.0045, BRONZE, 5)
    for k in range(pairs):
        index = int((k + 0.6) / pairs * (len(path) - 2))
        root, heading = path[index], path[index + 1] - path[index]
        heading = math.atan2(heading[1], heading[0])
        for side in (-1, 1):
            angle = heading + side * math.radians(38)
            size = length * (1 - 0.35 * k / pairs)
            petal(mb, tuple(root), (root[0] + size * math.cos(angle), root[1] + size * math.sin(angle)), width, 0.013, BRONZE, steps=5)
    tip = path[-1] + (path[-1] - path[-3]) / np.hypot(*(path[-1] - path[-3])) * length * 0.7
    petal(mb, tuple(path[-1]), tuple(tip), width, 0.013, BRONZE, steps=5)


def olive_branch(mb, side):
    sprig(mb, [(side * 0.035, 0.650), (side * 0.150, 0.585), (side * 0.290, 0.555), (side * 0.395, 0.600)], 7, 0.072, 0.0125)


def curl(mb, side):
    path = curve([(0, 0.130), (side * 0.085, 0.075), (side * 0.170, 0.125), (side * 0.245, 0.120), (side * 0.225, 0.050), (side * 0.270, 0.018)], 6)
    ribbon(mb, path, 0.016, 0.008, BRONZE, lift=0.016 * np.abs(np.sin(np.linspace(0, 3 * math.pi, len(path)))))


def flying_band(mb, side, half):
    path = curve([(side * (half - 0.055), 0.300), (side * (half - 0.140), 0.245), (side * (half - 0.215), 0.285)], 6)
    ribbon(mb, path, 0.019, 0.007, BRONZE, lift=0.010 * np.abs(np.sin(np.linspace(0, 4 * math.pi, len(path)))))


def wreaths():
    mesh = on_curve("Fit_Umberto_Wreath", wreath, FIELD_D)
    for side in (-1, 1):
        put_round(mesh, side * WREATH_ANGLE, WREATH_Z)


def frieze():
    garland = on_curve("Fit_Umberto_Festoon", festoon, FRIEZE_D)
    for k in range(-3, 4):
        put_round(garland, k * UNIT, Z_FRIEZE)
    support = on_curve("Fit_Umberto_Candelabrum", candelabrum, FRIEZE_D)
    for k in (-2.5, -1.5, -0.5, 0.5, 1.5, 2.5):
        put_round(support, k * UNIT, Z_FRIEZE)


def build():
    c = cl.Cladding("Fit_Umberto_Plaque")
    body(c)
    lower_mouldings(c)
    cornice(c)
    frieze_ground(c)
    put_round(c.mb.to_mesh())
    ornament()
    rosettes()
    inscription()
    wreaths()
    frieze()
