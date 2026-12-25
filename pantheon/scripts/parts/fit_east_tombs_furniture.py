"""Bronze ropes between the columns, platforms, guest-book stand, pedestal of the Bersaglieri, vase of the Soldier King, floor slab and label."""

import math
from contextlib import contextmanager

import numpy as np

import kit
import orders
from parts import floor
from parts import cladding as cl
from parts.fit_east_tombs_kit import BRONZE, IRON, PORPHYRY, TITLING, UMBERTO, put, square_stack
from parts.fit_kit import at, block, curve, finish, moved, plate, raised_letters, run_length, spiral
from parts.fit_ornament import ball, blade, lobed, palmette, petal, ribbon, rope, sagging, tube, turned

COLUMN_X, COLUMN_Y, COLUMN_R = 1.774, 22.050, 0.552
HOOK_Z, ROPE_R = 1.12, 0.024
JAMB_X, JAMB_Y = 4.237, 21.77
ALTAR_BACK = (0.545, 22.12, 0.62)

STONE = "travertine"
FELT, CHERRY, WALNUT = "granite_centre", "wood_cherry", "wood_walnut"
PAPER = "paper_print"
LEAF = "leaf_green"
LILY, GERBERA = "petal_yellow", "paint_red"
INK = "plastic_black"

PEDESTAL = (21.02, 12.85)
GUESTBOOK = (20.60, -13.2)
VASE_Y = 19.55


def trefoil(size, count=60):
    t = np.linspace(0, 2 * math.pi, count + 1)
    x, z = np.sin(t) + 2 * np.sin(2 * t), np.cos(t) - 2 * np.cos(2 * t)
    return np.stack([x * size / 3, -np.sin(3 * t) * size * 0.42, z * size / 3], axis=1)


def tassel(mb, x, y, top):
    """Turned bronze tassel at a rope end."""
    neck = [(0.018, 0.0), (0.030, -0.012), (0.030, -0.030), (0.022, -0.036), (0.034, -0.048), (0.036, -0.062), (0.028, -0.074), (0.032, -0.090), (0.046, -0.104), (0.048, -0.118), (0.036, -0.128)]
    turned(mb, [(r, top + z) for r, z in neck[::-1]], BRONZE, 18, centre=(x, y))
    fringe = [(0.0, -0.212), (0.018, -0.210), (0.034, -0.200), (0.050, -0.170), (0.053, -0.150), (0.046, -0.132), (0.036, -0.126)]
    turned(mb, [(r, top + z) for r, z in fringe], BRONZE, 36, lobed(12, 0.10), centre=(x, y))
    turned(mb, [(0.0, top - 0.226), (0.012, top - 0.220), (0.012, top - 0.212), (0.0, top - 0.206)], BRONZE, 10, centre=(x, y))


def hook_mesh():
    """Square wall plate with an acanthus hook, the knot that hangs on it and the loose end with its tassel."""
    mb = kit.MeshBuilder("Fit_Umberto_RopeHook")
    plate(mb, [(-0.075, -0.125), (0.075, -0.125), (0.075, 0.125), (-0.075, 0.125)], -0.018, 0.0, BRONZE, 0.004)
    plate(mb, [(-0.058, -0.108), (0.058, -0.108), (0.058, 0.108), (-0.058, 0.108)], -0.024, -0.016, BRONZE, 0.003)
    with moved(mb, at(0, -0.022, 0)):
        for side in (-1, 0, 1):
            petal(mb, (side * 0.018, -0.015), (side * 0.040, 0.098), 0.022, 0.026, BRONZE, lobes=3, steps=9)
    hook = curve([(0, -0.024, 0.050), (0, -0.066, 0.036), (0, -0.078, -0.014), (0, -0.092, -0.050), (0, -0.128, -0.046), (0, -0.138, -0.008), (0, -0.122, 0.012)], 5)
    tube(mb, hook, np.linspace(0.020, 0.012, len(hook)), BRONZE, 8)
    for side in (-1, 1):
        ball(mb, (side * 0.016, -0.122, 0.014), 0.013, BRONZE, 5, 9)
    with moved(mb, at(0, -0.095, -0.074, turn=20)):
        rope(mb, trefoil(0.082), ROPE_R * 0.92, BRONZE, pitch=0.075, guide=(0, -1, 0.2), per_pitch=5)
    loose = curve([(0.010, -0.090, -0.105), (0.026, -0.076, -0.190), (0.018, -0.070, -0.300)], 8)
    rope(mb, loose, ROPE_R * 0.92, BRONZE, pitch=0.075, guide=(0, -1, 0.0), per_pitch=5)
    tassel(mb, 0.018, -0.070, -0.292)
    return finish(mb)


def hook_places():
    """Plan point, looking direction and the point from which the rope hangs."""
    places = []
    for side in (-1, 1):
        for out in (-1, 1):
            places.append(((side * COLUMN_X + out * COLUMN_R, COLUMN_Y), (out, 0)))
        places.append(((side * JAMB_X, JAMB_Y), (-side, 0)))
    return places


def rope_end(point, front):
    return (point[0] + front[0] * 0.098, point[1] + front[1] * 0.098, HOOK_Z - 0.085)


def bronze_ropes():
    hook = hook_mesh()
    for point, front in hook_places():
        put(hook, UMBERTO, point, HOOK_Z, front)
    long = kit.MeshBuilder("Fit_Umberto_RopeSide")
    path = sagging((0, 0, 0), (JAMB_X - COLUMN_X - COLUMN_R - 0.196, JAMB_Y - COLUMN_Y, 0), 0.60, 36)
    rope(long, path, ROPE_R, BRONZE)
    middle = path[len(path) // 2]
    with moved(long, at(*middle, turn=8, roll=70)):
        rope(long, trefoil(0.075), ROPE_R * 0.95, BRONZE, pitch=0.075, guide=(0, -1, 0.2), per_pitch=5)
    put(finish(long), UMBERTO, (COLUMN_X + COLUMN_R + 0.098, COLUMN_Y), HOOK_Z - 0.085)
    mirrored_rope = kit.MeshBuilder("Fit_Umberto_RopeSideLeft")
    left = path * (-1, 1, 1)
    rope(mirrored_rope, left, ROPE_R, BRONZE)
    with moved(mirrored_rope, at(*(middle * (-1, 1, 1)), turn=-8, roll=-70)):
        rope(mirrored_rope, trefoil(0.075), ROPE_R * 0.95, BRONZE, pitch=0.075, guide=(0, -1, 0.2), per_pitch=5)
    put(finish(mirrored_rope), UMBERTO, (-COLUMN_X - COLUMN_R - 0.098, COLUMN_Y), HOOK_Z - 0.085)
    inner = kit.MeshBuilder("Fit_Umberto_RopeAltar")
    for side in (-1, 1):
        start = rope_end((side * (COLUMN_X - COLUMN_R), COLUMN_Y), (-side, 0))
        rope(inner, sagging(start, (side * ALTAR_BACK[0], ALTAR_BACK[1], ALTAR_BACK[2]), 0.10, 20), ROPE_R, BRONZE)
    put(finish(inner), UMBERTO)


def platforms():
    mb = kit.MeshBuilder("Fit_Umberto_GuardPlatform")
    half = 0.375
    block(mb, -half, half, -half, half, 0.0, 0.128, CHERRY, 0.002, skip="zZ")
    block(mb, -half + 0.002, half - 0.002, -half + 0.002, half - 0.002, 0.120, 0.140, FELT, 0.004, skip="z")
    mesh = finish(mb)
    for x, y, turn in ((-3.65, 20.52, 2.0), (-1.62, 20.58, -1.0), (1.66, 20.57, 1.5), (3.70, 20.50, -2.5)):
        a = math.radians(turn)
        put(mesh, UMBERTO, (x, y), 0.0, (math.sin(a), -math.cos(a)))


def on_pier(place):
    r, degrees = place
    point = cl.on_circle(r, degrees)
    return point, -point


def guest_book():
    mb = kit.MeshBuilder("Fit_Umberto_GuestBookStand")
    square_stack(mb, [(0.250, 0.0), (0.250, 0.085), (0.246, 0.090), (0.215, 0.092), (0.215, 0.172), (0.210, 0.178), (0.170, 0.180)], STONE, aspect=0.86)
    fluted_pier(mb, 0.165, 0.180, 0.935)
    square_stack(mb, [(0.185, 0.935), (0.185, 0.955), (0.300, 0.968), (0.345, 0.972), (0.345, 1.046), (0.340, 1.052)], STONE, aspect=0.72)
    with moved(mb, at(0, 0.0, 1.052)):
        side = [(-0.225, 0.0), (0.225, 0.0), (0.225, 0.200), (0.195, 0.200), (-0.225, 0.052)]
        wedge(mb, side, -0.315, 0.315, WALNUT)
    slope = math.degrees(math.atan2(0.148, 0.420))
    with moved(mb, at(0, -0.225, 1.052 + 0.055, tilt=slope - 90)):
        plate(mb, [(-0.312, 0.0), (0.312, 0.0), (0.312, 0.016), (-0.312, 0.016)], -0.030, 0.0, WALNUT, 0.002)
        for x0, x1 in ((-0.245, -0.010), (0.010, 0.245)):
            plate(mb, [(x0, 0.060), (x1, 0.060), (x1, 0.290), (x0, 0.290)], -0.0040, -0.0005, PAPER, 0.0008)
            for k in range(11):
                z, inset_x = 0.262 - 0.017 * k, 0.050 if k == 0 else 0.022
                plate(mb, [(x0 + inset_x, z), (x1 - inset_x, z), (x1 - inset_x, z + 0.0035), (x0 + inset_x, z + 0.0035)], -0.0046, -0.0039, INK, 0.0002)
        plate(mb, [(-0.055, 0.300), (0.055, 0.300), (0.055, 0.420), (-0.055, 0.420)], -0.010, 0.0, WALNUT, 0.002)
        plate(mb, [(-0.044, 0.311), (0.044, 0.311), (0.044, 0.409), (-0.044, 0.409)], -0.0112, -0.009, PAPER, 0.0004)
    point, front = on_pier(GUESTBOOK)
    put(finish(mb), UMBERTO, point, 0.0, front)


def wedge(mb, side, x0, x1, mat):
    """Desk body: a side outline (y, z) drawn out along x."""
    for (ya, za), (yb, zb) in zip(side, side[1:] + side[:1]):
        length = math.dist((ya, za), (yb, zb))
        mb.face([(x1, ya, za), (x0, ya, za), (x0, yb, zb), (x1, yb, zb)], [(x1, 0), (x0, 0), (x0, length), (x1, length)], mat)
    mb.polygon([(x1, y, z) for y, z in side], mat, x_dir=(0, 1, 0))
    mb.polygon([(x0, y, z) for y, z in side], mat, x_dir=(0, 1, 0), flip=True)


def fluted_pier(mb, half, z0, z1):
    """Square pier with seven hollow flutes on each side."""
    flutes, steps = 7, 6
    pitch = 2 * (half - 0.012) / flutes
    xs, ys = [-half], [0.0]
    for k in range(flutes):
        start = -half + 0.012 + k * pitch
        for t in np.linspace(0, 1, steps + 1):
            xs.append(start + pitch * (0.08 + 0.84 * t))
            ys.append(0.012 * math.sin(math.pi * t) ** 0.6)
    xs, ys = np.array([*xs, half]), np.array([*ys, 0.0])
    for quarter in range(4):
        with moved(mb, at(turn=90 * quarter)):
            rows = [np.stack([xs, -half * 1.0 + ys * share, np.full(len(xs), z)], axis=1) for share, z in ((0, z0), (0, z0 + 0.02), (1, z0 + 0.034), (1, z1 - 0.034), (0, z1 - 0.02), (0, z1))]
            mb.grid(rows, xs, [z0, z0 + 0.02, z0 + 0.034, z1 - 0.034, z1 - 0.02, z1], STONE)


def shaft_half(z):
    return float(np.interp(z, [0.600, 1.545], [0.222, 0.184]))


def foot_ogee():
    return [(0.340, 0.214), *orders.cyma_recta((0.338, 0.216), (0.262, 0.345), 12)]


def bersaglieri_shaft():
    mb = kit.MeshBuilder("Fit_Bersaglieri_Shaft")
    square_stack(mb, [(0.390, 0.0), (0.390, 0.096), (0.386, 0.100), (0.383, 0.100), (0.383, 0.128), (0.379, 0.132)], "granite_pink")
    foot = [(0.350, 0.132), (0.350, 0.205), (0.344, 0.211)]
    ogee = [*foot_ogee(), (0.258, 0.352), (0.262, 0.362), (0.262, 0.386), (0.256, 0.392)]
    rise = [(0.282, 0.394), (0.282, 0.404), *orders.cyma_recta((0.278, 0.406), (0.228, 0.520), 10), (0.224, 0.560), (0.222, 0.600)]
    square_stack(mb, foot + ogee + rise + [(shaft_half(1.545), 1.545)], STONE)
    for quarter in (-1, 0, 1):
        with moved(mb, at(turn=90 * quarter)):
            leaf_row(mb)
    put_pedestal(finish(mb))


@contextmanager
def draped(mb, profile):
    """Relief built flat, with z as the length along a (half width, z) profile, is laid onto the front of a square moulding."""
    first = len(mb.verts)
    yield mb
    halves, levels = np.array(profile, float).T
    run = run_length(profile)
    slope_out, slope_up = np.gradient(halves, run), np.gradient(levels, run)
    for index, (x, y, z) in enumerate(mb.verts[first:], first):
        half, level, out, up = (float(np.interp(z, run, values)) for values in (halves, levels, slope_out, slope_up))
        mb.verts[index] = (x * half / halves[0], -half + y * up, level - y * -out)


def leaf_row(mb):
    """Pointed water leaves with a mid rib on the ogee, a second row between them, and eggs above."""
    profile = foot_ogee()
    length = run_length(profile)[-1]
    with draped(mb, profile):
        for k in range(8):
            x = (k - 3.5) * 0.0845
            petal(mb, (x + 0.042, 0.012), (x + 0.042, length * 0.97), 0.034, 0.007, STONE, steps=10)
        for k in range(8):
            x = (k - 3.5) * 0.0845
            petal(mb, (x, -0.030), (x, length * 0.86), 0.046, 0.012, STONE, steps=14)
            petal(mb, (x, 0.004), (x, length * 0.80), 0.011, 0.017, STONE, steps=10, across=3)
    for k in range(15):
        x = (k - 7) * 0.0345
        ball(mb, (x, -0.262, 0.374), 0.0125, STONE, 5, 8, 1.15)


def shaft_relief():
    """Cord with the Iron Crown between two tassels, on the front of the shaft."""
    mb = kit.MeshBuilder("Fit_Bersaglieri_Relief")
    lean = math.degrees(math.atan2(0.222 - 0.184, 0.945))
    with moved(mb, at(0, -shaft_half(1.0) - 0.0005, 1.0, tilt=-lean)):
        top = 0.500
        cord = curve([(-0.150, -0.004, top), (-0.080, -0.004, top - 0.052), (-0.012, -0.005, top - 0.045), (0.010, -0.006, top - 0.085), (0, -0.007, top - 0.105), (-0.010, -0.006, top - 0.085), (0.012, -0.005, top - 0.045), (0.080, -0.004, top - 0.052), (0.150, -0.004, top)], 6)
        rope(mb, cord, 0.0060, STONE, pitch=0.034, guide=(0, -1, 0), per_strand=3, per_pitch=4)
        for z in (top - 0.128, top - 0.188):
            plate(mb, [(-0.062, z), (0.062, z), (0.058, z + 0.012), (-0.058, z + 0.012)], -0.012, 0.0, STONE, 0.003)
        plate(mb, [(-0.055, top - 0.180), (0.055, top - 0.180), (0.055, top - 0.120), (-0.055, top - 0.120)], -0.008, 0.0, STONE, 0.002)
        for k in range(7):
            for z in (top - 0.135, top - 0.150, top - 0.165):
                ball(mb, ((k - 3) * 0.0155, -0.008, z), 0.0052, STONE, 4, 6)
        for side in (-1, 1):
            hanging_tassel(mb, side * 0.148, top)
        for text, height, level, width in (("A", 0.028, 0.130, None), ("VMBERTO · I", 0.042, 0.005, 0.300), ("I", 0.028, -0.095, None), ("BERSAGLIERI", 0.030, -0.205, 0.235)):
            raised_letters(mb, text, TITLING, height, 0.0, level, BRONZE, y=0.0004, depth=0.0014, width=width)
    put_pedestal(finish(mb, 35))


def hanging_tassel(mb, x, top):
    tube(mb, [(x, -0.004, top), (x, -0.006, top - 0.035)], 0.006, STONE, 6)
    for z, r in ((top - 0.050, 0.017), (top - 0.110, 0.021)):
        ball(mb, (x, -0.006, z), r, STONE, 6, 10)
        for k in range(5):
            petal(mb, (x + (k - 2) * 0.006, z), (x + (k - 2) * 0.011, z - 0.052), 0.006, 0.013, STONE, steps=4, across=3)


def bersaglieri_capital():
    """Ionic capital with corner volutes, eggs and a palmette on every side."""
    mb = kit.MeshBuilder("Fit_Bersaglieri_Capital")
    bell = [(0.184, 1.545), (0.198, 1.549), (0.198, 1.560), (0.190, 1.566), (0.206, 1.580), (0.224, 1.610), (0.226, 1.640), (0.214, 1.690), (0.214, 1.735)]
    abacus = [(0.246, 1.738), (0.250, 1.744), (0.250, 1.754), (0.268, 1.770), (0.276, 1.776), (0.276, 1.790), (0.271, 1.795)]
    square_stack(mb, bell + abacus, STONE)
    for quarter in (-1, 0, 1):
        with moved(mb, at(turn=90 * quarter)):
            capital_side(mb)
    put_pedestal(finish(mb))


def capital_side(mb):
    for side in (-1, 1):
        centre = (side * 0.200, 1.625)
        volute = spiral(centre, 0.082, 0.012, 90, -side * 2.0, 40)
        band = np.vstack([[(side * 0.02, 1.712), (side * 0.11, 1.712)], volute])
        depth = np.linspace(0, 1, len(band))
        with moved(mb, at(0, -0.212, 0)):
            ribbon(mb, band, np.interp(depth, [0, 0.25, 1], [0.012, 0.015, 0.006]), 0.026, STONE, lift=0.022 * depth, back=0.01)
            disc_points = [(centre[0] + 0.074 * math.cos(a), centre[1] + 0.074 * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 25)[:-1]]
            plate(mb, disc_points, -0.018, 0.02, STONE, 0.006)
            ball(mb, (centre[0], -0.044, centre[1]), 0.0125, STONE, 5, 10)
            for k in range(3):
                petal(mb, (side * (0.118 - 0.010 * k), 1.655 - 0.016 * k), (side * (0.060 - 0.012 * k), 1.642 - 0.018 * k), 0.012, 0.022, STONE, steps=5)
    with moved(mb, at(0, -0.226, 0)):
        for k in range(5):
            ball(mb, ((k - 2) * 0.044, 0, 1.606), 0.0165, STONE, 6, 9, 1.35)
        for k in range(4):
            petal(mb, ((k - 1.5) * 0.044, 1.625), ((k - 1.5) * 0.044, 1.582), 0.006, 0.014, STONE, steps=4, across=3)
    with moved(mb, at(0, -0.244, 1.668)):
        palmette(mb, 0.105, 0.100, 0.020, STONE, lobes=9)
        ribbon(mb, [(0.056 * math.sin(a), 0.048 + 0.058 * math.cos(a)) for a in np.linspace(-2.6, 2.6, 21)], 0.005, 0.014, STONE)
    for k in range(15):
        ball(mb, ((k - 7) * 0.0345, -0.262, 1.762), 0.0110, STONE, 4, 7)


def patera():
    """Porphyry plate, bronze foot with waves, slim stem and the wide wavy bowl with raised ends."""
    mb = kit.MeshBuilder("Fit_Bersaglieri_Bowl")
    block(mb, -0.198, 0.198, -0.198, 0.198, 1.795, 1.823, PORPHYRY, 0.003, skip="z")
    square_stack(mb, [(0.190, 1.823), (0.190, 1.838), (0.184, 1.842), (0.170, 1.846), (0.158, 1.866), (0.160, 1.878), (0.120, 1.880)], BRONZE)
    for quarter in range(4):
        with moved(mb, at(turn=90 * quarter)):
            for k in range(-2, 3):
                with moved(mb, at(k * 0.066, -0.168, 1.868)):
                    wave = spiral((0, 0), 0.026, 0.006, 0, 1.2, 14)
                    ribbon(mb, wave, 0.006, 0.010, BRONZE, back=0.012)
            with moved(mb, at(-0.158, -0.158, 1.862, turn=-45)):
                palmette(mb, 0.050, 0.060, 0.016, BRONZE, lobes=5)
    stem = [(0.082, 1.880), (0.080, 1.888), (0.066, 1.898), (0.040, 1.920), (0.026, 1.950), (0.022, 1.980), (0.030, 1.988), (0.030, 1.996), (0.022, 2.003), (0.024, 2.018), (0.040, 2.034)]
    turned(mb, stem, BRONZE, 24)
    bowl(mb)
    put_pedestal(finish(mb))


BOWL_FOOT = 2.034
BOWL_PROFILE = [(0.16, 0.0), (0.34, 0.10), (0.56, 0.28), (0.76, 0.52), (0.90, 0.80), (1.0, 1.0), (1.03, 1.03)]


def bowl_ring(angles, share, level, lift=0.0):
    """Points of the wavy bowl. share: part of the rim radius, level: part of the rim height, lift: distance from the surface."""
    side = np.abs(np.sin(angles))
    rim = 0.128 + 0.110 * side**1.6 + 0.010 * np.cos(8 * angles)
    height = 0.100 + 0.020 * side**3 + 0.007 * np.cos(4 * angles)
    r = rim * share + lift
    return np.stack([r * np.sin(angles), -r * np.cos(angles), BOWL_FOOT + height * level - 0.4 * lift], axis=-1)


def bowl_leaves(mb):
    """Acanthus leaves that climb the outside of the bowl."""
    shares, levels = zip(*BOWL_PROFILE)
    t = np.linspace(0.0, 0.86, 10)
    along = np.interp(t, np.linspace(0, 1, len(shares)), shares), np.interp(t, np.linspace(0, 1, len(levels)), levels)
    for k in range(14):
        centre, tall = 2 * math.pi * k / 14, 1.0 if k % 2 else 0.86
        half = 0.23 * np.sin(math.pi * np.clip(0.18 + 0.82 * t / t[-1], 0, 1)) ** 0.7 * (1 - 0.22 * np.abs(np.cos(3 * math.pi * t / t[-1])))
        rows = []
        for across in (-1.0, -0.5, 0.0, 0.5, 1.0):
            lift = 0.001 + 0.009 * (1 - across**2) * (0.65 if across == 0 else 1.0)
            points = [bowl_ring(np.array(centre + across * h), s * tall + 0.16 * (1 - tall), v * tall, lift) for h, s, v in zip(half, *along)]
            rows.append(points)
        rows = np.array(rows)
        mb.grid(rows, t * 0.2, [0, 0.01, 0.02, 0.03, 0.04], BRONZE, flip=True)


def bowl(mb):
    angles = np.linspace(0, 2 * math.pi, 73)
    outside = [bowl_ring(angles, *p) for p in BOWL_PROFILE]
    inside = [bowl_ring(angles, *p) for p in ((1.01, 1.06), (0.93, 0.90, -0.004), (0.74, 0.60, -0.006), (0.45, 0.32, -0.006), (0.02, 0.18))]
    rows = outside + inside
    mb.grid(rows, angles * 0.2, np.arange(len(rows)) * 0.03, BRONZE)
    bowl_leaves(mb)
    for side in (-1, 1):
        with moved(mb, at(side * 0.246, 0, BOWL_FOOT + 0.120, turn=90)):
            scroll = spiral((0, -0.022), 0.020, 0.006, 90, 1.2, 12)
            tube(mb, [(0.0, p[0] * side, p[1]) for p in scroll], 0.008, BRONZE, 6)


def put_pedestal(mesh):
    point, front = on_pier(PEDESTAL)
    put(mesh, UMBERTO, point, 0.0, front)


def soldier_king_vase():
    mb = kit.MeshBuilder("Fit_SoldierKing_Vase")
    square_stack(mb, [(0.195, 0.006), (0.195, 0.078), (0.191, 0.083), (0.160, 0.086)], STONE)
    square_stack(mb, [(0.160, 0.084), (0.160, 0.128), (0.156, 0.134), (0.146, 0.136), (0.143, 0.152), (0.139, 0.155)], STONE)
    raised_letters(mb, "AL RE SOLDATO", TITLING, 0.024, 0.0, 0.096, INK, y=-0.1596, depth=0.0014, width=0.225)
    raised_letters(mb, "LE GUARDIE D'ONORE", TITLING, 0.021, 0.0, 0.050, INK, y=-0.1946, depth=0.0014, width=0.315)
    raised_letters(mb, "1869 - 1969", TITLING, 0.021, 0.0, 0.018, INK, y=-0.1946, depth=0.0014, width=0.165)
    foot = [(0.074, 0.155), (0.076, 0.164), (0.066, 0.174), (0.058, 0.176), (0.050, 0.186), (0.032, 0.196), (0.028, 0.206), (0.034, 0.214)]
    turned(mb, foot, BRONZE, 28)
    body = [(0.034, 0.214), (0.050, 0.236), (0.082, 0.306), (0.108, 0.392), (0.121, 0.470), (0.124, 0.520)]
    turned(mb, body, BRONZE, 72, lobed(18, 0.06, 0.6))
    shoulder = [(0.124, 0.520), (0.127, 0.526), (0.127, 0.536), (0.116, 0.566), (0.088, 0.596), (0.066, 0.612), (0.062, 0.628), (0.062, 0.668), (0.072, 0.682), (0.094, 0.692), (0.097, 0.700), (0.090, 0.705), (0.070, 0.698), (0.058, 0.680), (0.056, 0.660), (0.0, 0.655)]
    turned(mb, shoulder, BRONZE, 32)
    for side in (-1, 1):
        handle = curve([(side * 0.066, 0.0, 0.672), (side * 0.112, 0.0, 0.692), (side * 0.146, 0.0, 0.660), (side * 0.150, 0.0, 0.600), (side * 0.128, 0.0, 0.548), (side * 0.118, 0.0, 0.530)], 5)
        tube(mb, handle, 0.0105, BRONZE, 8)
    put(finish(mb), UMBERTO, (0.0, VASE_Y))
    put(bouquet(), UMBERTO, (0.0, VASE_Y), 0.66)


def bouquet():
    """Yellow lilies with buds, gerberas and broad leaves."""
    mb = kit.MeshBuilder("Fit_SoldierKing_Flowers")
    rng = np.random.default_rng(5)
    for k in range(13):
        a, lean = 2 * math.pi * k / 13 + rng.uniform(-0.2, 0.2), rng.uniform(0.14, 0.27)
        tip = np.array([lean * math.sin(a), -lean * math.cos(a), rng.uniform(0.02, 0.24)])
        spine = curve([(0.02 * math.sin(a), -0.02 * math.cos(a), 0.0), (0.55 * tip[0], 0.55 * tip[1], tip[2] * 0.75 + 0.06), tuple(tip)], 4)
        blade(mb, spine, rng.uniform(0.028, 0.044), LEAF, across=(math.cos(a), math.sin(a), 0))
    for k in range(9):
        a, lean, tall = rng.uniform(0, 6.28), rng.uniform(0.03, 0.17), rng.uniform(0.34, 0.66)
        tip = np.array([lean * math.sin(a), -lean * math.cos(a), tall])
        stem = curve([(0, 0, 0), (0.4 * tip[0], 0.4 * tip[1], 0.55 * tall), tuple(tip)], 5)
        tube(mb, stem, 0.0042, LEAF, 5)
        for index in range(4, len(stem) - 2, 2):
            b = rng.uniform(0, 6.28)
            end = stem[index] + (0.07 * math.sin(b), -0.07 * math.cos(b), 0.035)
            blade(mb, curve([stem[index], (stem[index] + end) / 2 + (0, 0, 0.012), end], 3), 0.010, LEAF, across=(math.cos(b), math.sin(b), 0))
        lily(mb, tip, a, rng) if k < 5 else bud(mb, tip, a, rng)
        for _ in range(2):
            low = stem[rng.integers(5, len(stem) - 1)]
            bud(mb, low, rng.uniform(0, 6.28), rng)
    for k in range(6):
        a = -1.1 + 2.2 * k / 5 + rng.uniform(-0.1, 0.1)
        centre = (0.115 * math.sin(a), -0.115 * math.cos(a) - 0.02, 0.085 + 0.050 * (k % 2))
        with moved(mb, at(*centre, turn=math.degrees(a), tilt=-20)):
            mat = LILY if k == 3 else GERBERA
            for ring, r in ((0, 0.052), (1, 0.040)):
                for j in range(15):
                    b = 2 * math.pi * (j + ring / 2) / 15
                    with moved(mb, at(0, -0.006 * ring, 0)):
                        petal(mb, (0.012 * math.cos(b), 0.012 * math.sin(b)), (r * math.cos(b), r * math.sin(b)), 0.0075, 0.006, mat, steps=4, across=3)
            ball(mb, (0, -0.010, 0), 0.0125, WALNUT, 4, 9)
    return finish(mb, 50)


def lily(mb, tip, a, rng):
    """Six recurved petals and the stamens."""
    with moved(mb, at(*tip, turn=math.degrees(a) + rng.uniform(-30, 30), tilt=rng.uniform(-55, -10))):
        for j in range(6):
            b = 2 * math.pi * j / 6
            c, s = math.cos(b), math.sin(b)
            spine = [(r * c, -out, r * s) for r, out in ((0.006, 0.0), (0.022, 0.034), (0.048, 0.054), (0.078, 0.050), (0.098, 0.030))]
            blade(mb, curve(spine, 3), 0.022, LILY, across=(-s, 0, c))
            tube(mb, [(0.004 * c, -0.02, 0.004 * s), (0.020 * c, -0.070, 0.020 * s)], 0.0013, LILY, 3)
            ball(mb, (0.020 * c, -0.071, 0.020 * s), 0.0040, WALNUT, 3, 5)


def bud(mb, base, a, rng):
    lean = rng.uniform(0.02, 0.05)
    end = np.array(base) + (lean * math.sin(a), -lean * math.cos(a), rng.uniform(0.07, 0.10))
    path = np.linspace(base, end, 7)
    tube(mb, path, np.array([0.003, 0.010, 0.0135, 0.0135, 0.0115, 0.007, 0.002]), LILY if rng.uniform() < 0.5 else LEAF, 7)


def floor_field():
    """Grey marble in the porphyry frame before the altar: eight triangles whose veins run along the diagonals to the middle."""
    mb = kit.MeshBuilder("Fit_Umberto_FloorField")
    centre, half, z = (0.0, 5 * floor.PITCH), floor.PANEL_HALF - floor.FRAME_WIDTH - 0.002, 0.005
    for k, (sx, sy) in enumerate(((-1, -1), (1, -1), (1, 1), (-1, 1))):
        corner = (centre[0] + sx * half, centre[1] + sy * half)
        for edge, flip in (((centre[0] + sx * half, centre[1]), sx * sy > 0), ((centre[0], centre[1] + sy * half), sx * sy < 0)):
            points = [corner, edge, centre]
            uv = []
            for x, y in points:
                dx, dy = x - corner[0], y - corner[1]
                along, across = -(dx * sx + dy * sy) / math.sqrt(2), abs(dx * sy - dy * sx) / math.sqrt(2)
                uv.append((along + 0.45 * k, across + 0.7 * k))
            mb.face([(x, y, z) for x, y in points], uv, "marble_bigio", flip=flip)
    put(mb.to_mesh(), UMBERTO)


def label_mesh():
    """Small tilted white label on a thin black stand."""
    mb = kit.MeshBuilder("Fit_Tombs_Label")
    turned(mb, [(0.105, 0.0), (0.105, 0.004), (0.100, 0.007), (0.010, 0.009), (0.0065, 0.014), (0.0065, 0.930), (0.0, 0.930)], IRON, 20)
    with moved(mb, at(0, -0.020, 0.910, tilt=-38)):
        plate(mb, [(-0.105, -0.075), (0.105, -0.075), (0.105, 0.075), (-0.105, 0.075)], -0.004, 0.004, IRON, 0.0015, back=True)
        plate(mb, [(-0.098, -0.068), (0.098, -0.068), (0.098, 0.068), (-0.098, 0.068)], -0.0054, -0.003, PAPER, 0.0005)
        for k in range(7):
            z, half = 0.040 - 0.014 * k, 0.050 if k in (0, 4) else 0.075
            plate(mb, [(-0.085, z), (-0.085 + 2 * half, z), (-0.085 + 2 * half, z + 0.0035), (-0.085, z + 0.0035)], -0.0060, -0.0052, INK, 0.0002)
    return finish(mb)


def build():
    bronze_ropes()
    platforms()
    guest_book()
    bersaglieri_shaft()
    shaft_relief()
    bersaglieri_capital()
    patera()
    floor_field()
    soldier_king_vase()
    put(label_mesh(), UMBERTO, (-0.20, 18.95))
