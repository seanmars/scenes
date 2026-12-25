"""The two bronze candelabra of the royal tomb and the three hanging lamps."""

import math

import numpy as np

import dims as D
import kit
from parts import interior_exedrae as exedrae
from parts import rotunda_walls as walls
from parts.fit_kit import at, block, curve, mirrored, moved, run_length, spiral
from parts.fit_ornament import acanthus, ball, beaded, blade, frond, leafy_tube, lobed, petal, sagging, tube, turned
from parts.fit_west_crest import arms_shield
from parts.fit_west_kit import BRONZE, IRON, TOMB, polished, put, stand

GRANITE, SILVER, GILT, GLASS = "granite_grey", "steel_brushed", "gilt_bronze_aged", "lamp_lens"
PLACE, PLINTH, PLINTH_Z = (3.38, 21.80), 0.525, 0.27
CUT = 0.16
Z_HOOK = walls.Z_CAPITAL_TOP - 0.017
HOOK_R = (exedrae.BEAM_BACK_R + walls.FACE_R) / 2
SIDE_HOOK_ANGLE = (exedrae.HALF_ANGLE + D.EXEDRA_COLUMN_OFFSET_ANGLE) / 2


def cut_square(half):
    """Square with cut corners, counter-clockwise seen from above, starting at the front."""
    h, c = half, half * (1 - CUT * 2)
    return np.array([(-c, -h), (c, -h), (h, -c), (h, c), (c, h), (-c, h), (-h, c), (-h, -c)])


def cut_stack(mb, profile, mat):
    """Moulded block on a square plan with cut corners. Profile: (half width, z) from bottom to top."""
    vs = run_length(profile)
    for k in range(8):
        points, us = [], []
        for half, z in profile:
            loop = cut_square(half)
            a, b = loop[k], loop[(k + 1) % 8]
            points.append([(*a, z), (*b, z)])
            reach = np.linalg.norm(b - a) / 2
            us.append([0.37 * k - reach, 0.37 * k + reach])
        mb.grid(points, np.array(us), vs, mat)
    half, z = profile[-1]
    mb.polygon([(*p, z) for p in cut_square(half)], mat)


def paw(mb):
    """Lion paw under a corner: four toes with claws, the foot and curls of mane behind it."""
    with moved(mb, at(0, -0.425, 0)):
        for x, reach in ((-0.062, 0.0), (-0.021, -0.022), (0.021, -0.022), (0.062, 0.0)):
            tube(mb, curve([(x * 0.7, 0.075, 0.075), (x * 0.95, 0.020, 0.072), (x, -0.030 + reach, 0.040), (x, -0.052 + reach, 0.022)], 3), [0.026] * 4 + [0.029] * 4 + [0.022] * 2, BRONZE, 8)
            petal_tip = np.array([(x, -0.062 + reach, 0.034), (x, -0.082 + reach, 0.016), (x, -0.086 + reach, 0.004)])
            tube(mb, petal_tip, [0.009, 0.006, 0.002], BRONZE, 6)
        ball(mb, (0, 0.050, 0.085), 0.082, BRONZE, 7, 12)
        for side in (-1, 1):
            curl = [(side * (0.070 + p[0]), 0.030, 0.120 + p[1]) for p in spiral((0, 0), 0.038, 0.008, -90, 1.4, 12)]
            tube(mb, curl, 0.013, BRONZE, 7)


def lion_head(mb):
    """Lion head with ram horns on a cut corner of the pedestal."""
    with moved(mb, at(0, -0.405, 0.735, tilt=6)):
        ball(mb, (0, 0.012, 0), 0.066, BRONZE, 8, 14, flat=1.12)
        ball(mb, (0, -0.040, -0.026), 0.036, BRONZE, 8, 14)
        ball(mb, (0, -0.066, -0.012), 0.014, BRONZE, 5, 9)
        ball(mb, (0, -0.044, -0.056), 0.022, BRONZE, 6, 10)
        with mirrored(mb):
            ball(mb, (0.025, -0.046, 0.016), 0.0095, BRONZE, 5, 9)
            tube(mb, curve([(0.006, -0.058, 0.022), (0.026, -0.052, 0.034), (0.046, -0.034, 0.024)], 4), 0.0075, BRONZE, 6)
            horn = [(0.058 + 0.8 * p[0], -0.010 - 0.028 * k / 18, 0.006 + p[1]) for k, p in enumerate(spiral((0.012, 0.0), 0.062, 0.014, 100, -1.45, 18))]
            tube(mb, horn, np.linspace(0.021, 0.006, 19) * (1 + 0.14 * np.cos(np.arange(19) * math.pi)), BRONZE, 7)
            for k, a in enumerate((20, 55, 95, 140)):
                a = math.radians(a)
                blade(mb, [(0.050 * math.sin(a), 0.0, 0.066 * math.cos(a)), (0.082 * math.sin(a), -0.012, 0.100 * math.cos(a)), (0.098 * math.sin(a), 0.020, 0.128 * math.cos(a) - 0.012)], 0.022, BRONZE, across=(math.cos(a), 0, -math.sin(a)))


def small_crown(mb, w):
    """Low relief of a closed crown, foot at the origin."""
    block(mb, -0.40 * w, 0.40 * w, -0.26 * w, 0.0, 0.0, 0.16 * w, BRONZE, 0.03 * w)
    for k in range(-2, 3):
        ball(mb, (0.17 * w * k, -0.26 * w, 0.08 * w), 0.055 * w, BRONZE, 4, 8)
        petal(mb, (0.17 * w * k, 0.12 * w), (0.23 * w * k, 0.40 * w), 0.07 * w, 0.30 * w, BRONZE, steps=5)
        arch = curve([(0.23 * w * k, -0.12 * w, 0.36 * w), (0.27 * w * k, -0.16 * w, 0.58 * w), (0.0, -0.12 * w, 0.76 * w)], 5)
        tube(mb, arch, 0.030 * w, BRONZE, 5)
    ball(mb, (0, -0.10 * w, 0.40 * w), 0.30 * w, BRONZE, 7, 14)
    ball(mb, (0, -0.10 * w, 0.82 * w), 0.075 * w, BRONZE, 5, 9)
    for a, b in (((0, 0.86), (0, 1.06)), ((-0.07, 0.98), (0.07, 0.98))):
        tube(mb, [(a[0] * w, -0.10 * w, a[1] * w), (b[0] * w, -0.10 * w, b[1] * w)], 0.022 * w, BRONZE, 5)


def pedestal_face(mb):
    """Crowned arms of Savoy in a hanging oak garland, rinceau between the paws."""
    with moved(mb, at(0, -0.322, 0.430, tilt=-6.0)):
        arms_shield(mb, 0.210, 0.235, 0.018, pitch=0.013)
        with moved(mb, at(0, -0.004, 0.246)):
            small_crown(mb, 0.150)
    garland = sagging((-0.235, -0.372, 0.690), (0.235, -0.372, 0.690), 0.265, 20)
    garland[:, 1] -= 0.012 * np.sin(np.linspace(0, math.pi, 21)) + 0.10 * (0.690 - garland[:, 2]) * 0.6
    leafy_tube(mb, garland, lambda t: 0.024 + 0.018 * math.sin(math.pi * t), BRONZE, leaf=0.056, around=6, relief=0.28, steps=(4, 3), turn_at=0.5)
    for k in range(7):
        x, y, z = garland[3 + 2 * k]
        ball(mb, (x, y - 0.036, z + 0.010 * (-1) ** k), 0.012, BRONZE, 5, 8)
    with mirrored(mb):
        with moved(mb, at(0, -0.372, 0.105)):
            coil = [(0.095 + p[0], -0.012, p[1]) for p in spiral((0, 0), 0.050, 0.010, 200, -1.5, 22)]
            tube(mb, [(0.006, -0.010, 0.020), (0.030, -0.012, -0.012), *coil], 0.0085, BRONZE, 7)
            for a in (40, 100, 165):
                a = math.radians(a)
                frond(mb, curve([(0.095 + 0.046 * math.cos(a), 0.046 * math.sin(a)), (0.095 + 0.068 * math.cos(a), 0.062 * math.sin(a)), (0.095 + 0.080 * math.cos(a - 0.5), 0.066 * math.sin(a - 0.5))], 4), 0.015, 0.016, BRONZE)
            frond(mb, np.linspace((0.150, -0.030), (0.235, 0.010), 8), 0.020, 0.018, BRONZE, lobes=2)


def pedestal(mb):
    cut_stack(mb, [(0.370, 0.045), (0.370, 0.165), (0.385, 0.172), (0.420, 0.178), (0.424, 0.205), (0.412, 0.215), (0.405, 0.232), (0.385, 0.256), (0.372, 0.262), (0.372, 0.276), (0.350, 0.290), (0.345, 0.300)], BRONZE)
    cut_stack(mb, [(0.345, 0.300), (0.336, 0.340), (0.318, 0.440), (0.304, 0.620), (0.300, 0.840), (0.310, 0.856), (0.310, 0.866)], BRONZE)
    cut_stack(mb, [(0.310, 0.866), (0.318, 0.868), (0.340, 0.884), (0.372, 0.918), (0.380, 0.922), (0.392, 0.926), (0.398, 0.934), (0.398, 0.966), (0.392, 0.974), (0.352, 0.982), (0.330, 0.996)], BRONZE)


def pedestal_ornament(mb):
    """Ornament of one side of the pedestal with one corner."""
    with moved(mb, at(0, -0.312, 0.868, tilt=42)):
        for x in np.arange(-0.25, 0.26, 0.050):
            petal(mb, (x, 0.066), (x, 0.0), 0.022, 0.010, BRONZE, steps=5)
    for x in np.arange(-0.28, 0.29, 0.040):
        ball(mb, (x, -0.424, 0.190), 0.012, BRONZE, 4, 8)
    pedestal_face(mb)
    with moved(mb, at(turn=45)):
        lion_head(mb)
        paw(mb)


def curling_leaf(mb, r0, z0, reach, height, width, lobes=5, curl=0.35):
    """Acanthus leaf that rises from a ring of radius r0, leans out and rolls over at the tip."""
    spine = curve([(0, -r0, z0), (0, -r0 - 0.22 * reach, z0 + 0.45 * height), (0, -r0 - 0.62 * reach, z0 + 0.90 * height), (0, -r0 - 0.95 * reach, z0 + height), (0, -r0 - 1.05 * reach, z0 + (1 - curl) * height)], 5 if lobes else 3)
    t = np.linspace(0, 1, len(spine))
    acanthus(mb, spine, width * np.interp(t, [0, 0.35, 0.7, 1.0], [0.72, 1.0, 0.72, 0.10]), BRONZE, side=(1, 0, 0), lobes=lobes, cup=0.32, columns=6 if lobes else 4, thickness=0.005, rib=0.20)


def spreading_foot(mb):
    """Square foot that turns round, wrapped in acanthus, with a curl on each corner."""
    foot = [(0.330, 0.994), (0.318, 1.012), (0.262, 1.046), (0.196, 1.092), (0.150, 1.150), (0.138, 1.180)]
    square = lambda angles, share: 1 + 0.17 * (1 - share) ** 1.5 * np.cos(4 * angles) * -1
    turned(mb, foot, BRONZE, 48, square)
    ring = [(0.146, 1.176), (0.160, 1.184), (0.160, 1.206), (0.146, 1.214), (0.126, 1.222), (0.120, 1.236)]
    turned(mb, ring, BRONZE, 48, lobed(24, 0.05))


def foot_ornament(mb):
    """Two acanthus leaves and one corner curl of the foot."""
    for k in range(2):
        with moved(mb, at(turn=45 * k)):
            spine = curve([(0, -0.140, 1.176), (0, -0.178, 1.112), (0, -0.238, 1.066), (0, -0.300 - 0.045 * k, 1.028)], 7)
            acanthus(mb, spine, np.interp(np.linspace(0, 1, len(spine)), [0, 0.5, 0.85, 1], [0.050, 0.092, 0.060, 0.008]), BRONZE, side=(1, 0, 0), lobes=5, cup=0.10, columns=6, thickness=0.006)
    with moved(mb, at(turn=45)):
        coil = [(0, -0.352 - p[0], 1.044 + p[1]) for p in spiral((0, 0), 0.052, 0.012, 215, -1.35, 20)]
        tube(mb, coil, np.linspace(0.024, 0.016, 21), BRONZE, 9)
        ball(mb, (0, -0.352, 1.044), 0.020, BRONZE, 6, 10)


def quarter_ring(mb, count, *leaf_size, start=0.0, **form):
    """The leaves of one quarter of a ring of count curling leaves."""
    for k in range(count // 4):
        with moved(mb, at(turn=360 / count * k + start)):
            curling_leaf(mb, *leaf_size, **form)


def leaf_rings(mb):
    """One quarter of all rings of leaves on the stem and of the petals under the dish."""
    quarter_ring(mb, 8, 0.150, 1.290, 0.068, 0.150, 0.056, start=22.5, curl=0.12)
    quarter_ring(mb, 8, 0.176, 1.890, 0.066, 0.105, 0.082)
    quarter_ring(mb, 8, 0.178, 1.945, 0.128, 0.185, 0.094, start=22.5, curl=0.40)
    quarter_ring(mb, 12, 0.138, 2.228, 0.020, 0.105, 0.032, lobes=0, curl=0.02)
    quarter_ring(mb, 8, 0.096, 2.850, 0.046, 0.110, 0.034)
    for k in range(4):
        with moved(mb, at(turn=22.5 * k)), moved(mb, at(0, -0.272, 3.274, tilt=64)):
            petal(mb, (0, 0.0), (0, 0.125), 0.036, 0.010, BRONZE, steps=6)


def cords(mb):
    """One quarter of the cords that cross on the shaft."""
    for sign in (-1, 1):
        angles, zs = np.linspace(0, 1.15 * math.pi, 26) * sign, np.linspace(2.330, 2.780, 26)
        radii = np.interp(zs, [2.300, 2.795], [0.149, 0.117])
        tube(mb, np.stack([radii * np.sin(angles), -radii * np.cos(angles), zs], axis=1), 0.0065, BRONZE, 5)


def handle(mb):
    """Leaf that bends out of the knop like a handle and rolls in."""
    path = curve([(0, -0.120, 1.330), (0, -0.215, 1.420), (0, -0.262, 1.500), (0, -0.310, 1.492), (0, -0.322, 1.440), (0, -0.290, 1.412), (0, -0.268, 1.436)], 5)
    t = np.linspace(0, 1, len(path))
    acanthus(mb, path, np.interp(t, [0, 0.4, 0.75, 1], [0.060, 0.072, 0.046, 0.016]), BRONZE, side=(1, 0, 0), lobes=5, cup=-0.35, columns=6, thickness=0.008, rib=-0.2)


def knop(mb):
    body = [(0.120, 1.236), (0.104, 1.250), (0.104, 1.262), (0.122, 1.270), (0.150, 1.296), (0.192, 1.350), (0.216, 1.420), (0.214, 1.470), (0.192, 1.505), (0.196, 1.512), (0.196, 1.522), (0.170, 1.534), (0.132, 1.545)]
    turned(mb, body, BRONZE, 48, lambda angles, share: 1 - 0.05 * (0.15 < share < 0.75) * (1 - np.abs(np.cos(12 * angles / 2))))
    neck = [(0.132, 1.545), (0.122, 1.556), (0.122, 1.612), (0.136, 1.622), (0.176, 1.632), (0.184, 1.646), (0.176, 1.660), (0.128, 1.668), (0.120, 1.684), (0.126, 1.700)]
    turned(mb, neck, BRONZE, 48, lambda angles, share: 1 - 0.05 * (0.42 < share < 0.72) * np.abs(np.cos(14 * angles)))
    disc_profile = [(0.126, 1.700), (0.200, 1.716), (0.262, 1.744), (0.276, 1.766), (0.262, 1.788), (0.200, 1.800), (0.150, 1.806), (0.136, 1.826), (0.146, 1.846), (0.132, 1.858)]
    turned(mb, disc_profile, BRONZE, 80, lambda angles, share: 1 - 0.055 * (0.18 < share < 0.62) * (1 - np.abs(np.cos(20 * angles)) ** 0.6))
    beaded(mb, 0.142, 1.832, 26, 0.009, BRONZE)


def leaf_collar(mb):
    """Calyx behind the two rings of acanthus that bend outward."""
    turned(mb, [(0.132, 1.858), (0.170, 1.886), (0.196, 1.930), (0.196, 1.980), (0.160, 2.010), (0.146, 2.060), (0.142, 2.150), (0.152, 2.170)], BRONZE, 48)
    ring = [(0.152, 2.170), (0.166, 2.180), (0.170, 2.198), (0.160, 2.214), (0.150, 2.222), (0.143, 2.236)]
    turned(mb, ring, BRONZE, 60, lobed(30, 0.05))


def shaft(mb):
    """Slim tapering stem: scales of oak leaves, a ring and a fluted neck."""
    turned(mb, [(0.143, 2.236), (0.128, 2.330), (0.098, 2.830), (0.094, 2.980)], BRONZE, 32)
    path = [(0, 0, z) for z in np.linspace(2.300, 2.795, 12)]
    leafy_tube(mb, path, lambda t: 0.134 - 0.030 * t, BRONZE, leaf=0.074, around=9, relief=0.135, steps=(5, 5), guide=(1, 0, 0))
    turned(mb, [(0.100, 2.796), (0.116, 2.802), (0.122, 2.816), (0.116, 2.830), (0.100, 2.836)], BRONZE, 40)
    turned(mb, [(0.098, 2.836), (0.096, 2.975), (0.112, 2.986), (0.160, 3.002), (0.176, 3.016), (0.172, 3.030), (0.110, 3.038), (0.090, 3.050), (0.088, 3.076)], BRONZE, 48, lambda angles, share: 1 - 0.07 * (share < 0.35) * (1 - np.abs(np.cos(8 * angles))))


def dish(mb):
    """Gadrooned bowl and the wide shallow dish with a rolled egg rim, open at the top."""
    bowl = [(0.088, 3.076), (0.120, 3.084), (0.142, 3.098), (0.130, 3.112), (0.100, 3.118), (0.110, 3.130), (0.160, 3.142), (0.222, 3.172), (0.256, 3.212), (0.262, 3.240), (0.246, 3.262), (0.232, 3.270)]
    turned(mb, bowl, BRONZE, 88, lambda angles, share: 1 - 0.060 * (0.38 < share < 0.90) * (1 - np.abs(np.cos(11 * angles)) ** 0.6))
    plate = [(0.232, 3.270), (0.270, 3.276), (0.340, 3.302), (0.388, 3.336), (0.404, 3.356), (0.418, 3.368), (0.424, 3.386), (0.416, 3.402), (0.400, 3.408), (0.386, 3.400), (0.360, 3.372), (0.280, 3.334), (0.140, 3.316), (0.0, 3.312)]
    turned(mb, plate, BRONZE, 96, lambda angles, share: 1 - 0.018 * (0.30 < share < 0.42) * (1 - np.abs(np.cos(24 * angles)) ** 0.5))


def ornament_quarter():
    """One quarter of all ornament that repeats round the candelabrum."""
    mb = kit.MeshBuilder("Fit_VE2_CandelabrumSide")
    for part in (pedestal_ornament, foot_ornament, leaf_rings, cords):
        part(mb)
    with moved(mb, at(turn=45)):
        handle(mb)
    return polished(mb, 48.0)


def candelabra():
    mb = kit.MeshBuilder("Fit_VE2_Candelabrum")
    for part in (pedestal, spreading_foot, knop, leaf_collar, shaft, dish):
        part(mb)
    mesh, ornament = polished(mb, 48.0), ornament_quarter()
    granite = kit.MeshBuilder("Fit_VE2_CandelabrumPlinth")
    block(granite, -PLINTH, PLINTH, -PLINTH, PLINTH, 0.001, PLINTH_Z, GRANITE, 0.005)
    granite = polished(granite)
    for side in (-1, 1):
        plan = (side * PLACE[0], PLACE[1])
        put(granite, TOMB, plan)
        put(mesh, TOMB, plan, PLINTH_Z)
        for front in ((0, -1), (1, 0), (0, 1), (-1, 0)):
            put(ornament, TOMB, plan, PLINTH_Z, front)


def hook_plan(angle):
    """Plan point under the arm of an iron hook in the soffit of the column beam."""
    t = math.radians(angle)
    return HOOK_R * math.sin(t) + 0.045, HOOK_R * math.cos(t)


def side_lamps():
    """Thin cable, small turned socket with a leaf collar and a flame-shaped glass bulb."""
    mb, foot = kit.MeshBuilder("Fit_VE2_SideLamp"), 5.36
    tube(mb, [(0, 0, foot + 0.33), (0, 0, Z_HOOK)], 0.0055, IRON, 6)
    tube(mb, [(0.0, 0.0, Z_HOOK - 0.03), (0.018, 0, Z_HOOK - 0.012), (0.018, 0, Z_HOOK + 0.012), (0, 0, Z_HOOK + 0.016)], 0.0055, IRON, 6)
    socket = [(0.030, 0.150), (0.034, 0.158), (0.034, 0.170), (0.022, 0.182), (0.018, 0.206), (0.024, 0.222), (0.025, 0.262), (0.016, 0.276), (0.009, 0.292), (0.010, 0.318), (0.004, 0.335)]
    turned(mb, [(r, foot + z) for r, z in socket], BRONZE, 24)
    for k in range(8):
        with moved(mb, at(0, 0, foot, turn=45 * k)):
            blade(mb, [(0, -0.022, 0.206), (0, -0.036, 0.172), (0, -0.054, 0.150), (0, -0.056, 0.128)], 0.016, BRONZE)
    bulb = [(0.0, 0.0), (0.010, 0.006), (0.022, 0.026), (0.042, 0.066), (0.050, 0.100), (0.042, 0.136), (0.028, 0.158)]
    turned(mb, [(r, foot + z) for r, z in bulb], GLASS, 24, lobed(6, 0.10))
    for side in (-1, 1):
        x, y = hook_plan(side * SIDE_HOOK_ANGLE)
        stand(mb, TOMB, (x, y), 0.0, name="Fit_VE2_SideLamp") if side < 0 else put(kit.bpy.data.meshes["Fit_VE2_SideLamp"], TOMB, (x, y))


def middle_lamp():
    """Silver basket of curved bars with a crown-like ring and a gilt ball, on a knotted chain."""
    mb, z0 = kit.MeshBuilder("Fit_VE2_MiddleLamp"), 8.32
    angles = np.linspace(0, 2 * math.pi, 31)[:-1]
    for r, z, wire in ((0.195, 0.455, 0.009), (0.205, 0.425, 0.006), (0.110, 0.130, 0.007)):
        tube(mb, [(r * math.cos(a), r * math.sin(a), z0 + z) for a in angles], wire, SILVER, 6, closed=True)
    for k in range(10):
        with moved(mb, at(0, 0, z0, turn=36 * k)):
            bar = curve([(0, -0.106, 0.130), (0, -0.165, 0.240), (0, -0.218, 0.350), (0, -0.196, 0.440), (0, -0.120, 0.545), (0, -0.030, 0.600)], 3)
            tube(mb, bar, 0.0055, SILVER, 5)
            ball(mb, (0, -0.196, 0.478), 0.014, SILVER, 4, 7)
            petal_path = curve([(0, -0.205, 0.430), (0, -0.236, 0.470), (0, -0.226, 0.512), (0, -0.204, 0.500)], 2)
            tube(mb, petal_path, 0.0045, SILVER, 4)
    turned(mb, [(0.012, z0 + 0.595), (0.040, z0 + 0.600), (0.044, z0 + 0.615), (0.020, z0 + 0.635), (0.030, z0 + 0.665), (0.012, z0 + 0.690)], SILVER, 20)
    turned(mb, [(0.0, z0 - 0.035), (0.010, z0 - 0.028), (0.014, z0 - 0.010), (0.050, z0 + 0.002), (0.098, z0 + 0.040), (0.116, z0 + 0.092), (0.112, z0 + 0.132), (0.096, z0 + 0.136), (0.0, z0 + 0.110)], GILT, 32)
    cup = [(0.020, z0 + 0.120), (0.040, z0 + 0.150), (0.046, z0 + 0.260), (0.038, z0 + 0.300), (0.0, z0 + 0.305)]
    turned(mb, cup, GLASS, 20)
    knots = (9.30, 9.72, 10.16)
    twisted_chain(mb, z0 + 0.690, Z_HOOK, knots)
    x, y = hook_plan(0.0)
    stand(mb, TOMB, (x, y))


def twisted_chain(mb, low, high, knots):
    """Two strands wound round each other; tied knots on the way."""
    zs = np.linspace(low, high, 97)
    for phase in (0, math.pi):
        a = zs * 2 * math.pi / 0.085 + phase
        tube(mb, np.stack([0.0085 * np.cos(a), 0.0085 * np.sin(a), zs], axis=1), 0.0068, SILVER, 4)
    for z in knots:
        for tilt in (0.5, -0.6):
            ring = [(0.024 * math.cos(a), 0.024 * math.sin(a), z + 0.020 * math.sin(a + tilt * 3) * tilt * 2) for a in np.linspace(0, 2 * math.pi, 13)[:-1]]
            tube(mb, ring, 0.011, SILVER, 6, closed=True)


def build():
    candelabra()
    side_lamps()
    middle_lamp()
