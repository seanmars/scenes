"""Hanging crown lamp of the chapel of Umberto I, Chi-Rho on the porphyry disc, votive lamp and flower pot of Queen Margherita."""

import math

import numpy as np

import kit
from parts.fit_east_tombs_kit import BRONZE, GILT, IRON, UMBERTO, WALL_CENTRE_Y, WALL_R, put
from parts.fit_kit import at, curve, finish, moved, on_exedra_wall, plate
from parts.fit_ornament import ball, petal, rosette, tube, turned

GLASS = "lamp_lens"
LAMP_Y, RIM_Z, WHEEL_Z = 23.75, 6.42, 8.80
ATTIC_BACK_R = 22.85
VAULT_FOOT, VAULT_RISE = 13.90, 4.85
POINTS, REACH, WAIST = 8, 0.440, 0.330
DISC_Z = 8.22


def flared_bar(mb, start, end, waist, flare, thick, mat):
    """Flat bar whose ends widen."""
    a, b = np.array(start, float), np.array(end, float)
    d = (b - a) / np.hypot(*(b - a))
    n, middle = np.array([-d[1], d[0]]), (a + b) / 2
    outline = [a + n * flare, a - n * flare, middle - n * waist, b - n * flare, b + n * flare, middle + n * waist]
    plate(mb, [tuple(p) for p in outline], -thick, 0.0, mat, min(0.002, thick / 3), back=True)


def chi_rho(mb, height, mat, thick):
    """Monogram of Christ centred on the crossing."""
    w, f = 0.030 * height, 0.075 * height
    for side in (-1, 1):
        flared_bar(mb, (-side * 0.33 * height, -0.36 * height), (side * 0.33 * height, 0.36 * height), w, f, thick, mat)
    flared_bar(mb, (0, -0.50 * height), (0, 0.50 * height), w, 0.8 * f, thick * 1.15, mat)
    loop = [(0.13 * height * math.sin(a), 0.355 * height + 0.13 * height * math.cos(a)) for a in np.linspace(0, math.pi, 13)]
    points = [(x + w * 0.5, -thick * 0.55, z) for x, z in loop]
    tube(mb, points, thick * 0.62, mat, 6)


def disc_monogram():
    mb = kit.MeshBuilder("Fit_Umberto_ChiRho")
    chi_rho(mb, 0.56, GILT, 0.014)
    ring = 0.505
    for k in range(10):
        a = 2 * math.pi * k / 10
        with moved(mb, at(ring * math.sin(a), 0, ring * math.cos(a))):
            rosette(mb, 0.026, 0.020, BRONZE, petals=4, segments=16)
        for share in np.linspace(0.18, 0.82, 5):
            b = a + 2 * math.pi / 10 * share
            ball(mb, (ring * math.sin(b), -0.005, ring * math.cos(b)), 0.0065, BRONZE, 4, 6)
    plan, front = on_exedra_wall(0.0, 0.0105)
    put(finish(mb), UMBERTO, plan, DISC_Z, front)


def chain(mb, start, end, link, wire, mat, segments=8, sides=4):
    """Straight chain of oval links that are turned by a right angle one after the other."""
    a, b = np.array(start, float), np.array(end, float)
    count = max(1, round(np.linalg.norm(b - a) / (link * 0.78)))
    d = (b - a) / np.linalg.norm(b - a)
    first = np.cross(d, (0, 1.0, 0.13))
    first /= np.linalg.norm(first)
    second = np.cross(d, first)
    angles = np.linspace(0, 2 * math.pi, segments + 1)[:-1]
    for k in range(count):
        centre, side = a + (b - a) * (k + 0.5) / count, first if k % 2 else second
        tube(mb, [centre + d * (link / 2 * math.cos(t)) + side * (link * 0.28 * math.sin(t)) for t in angles], wire, mat, sides, closed=True)


def star_radius(angle):
    """Plan of the rim: eight points joined by hollow curves."""
    t = (angle / (2 * math.pi / POINTS)) % 1.0
    return WAIST + (REACH - WAIST) * abs(2 * t - 1) ** 2.4


def rim_mesh():
    mb = kit.MeshBuilder("Fit_UmbertoLamp_Bowl")
    angles = np.linspace(0, 2 * math.pi, 97)
    star = np.array([star_radius(a) for a in angles])
    rows = []
    for share, z in ((0.86, 0.004), (0.90, 0.022), (0.99, 0.024), (1.0, 0.016), (1.0, 0.000), (0.985, -0.010), (0.94, -0.012), (0.90, -0.030)):
        r = star * share
        rows.append(np.stack([r * np.sin(angles), -r * np.cos(angles), np.full(97, z)], axis=1))
    neck = [(0.300, -0.034), (0.292, -0.060), (0.300, -0.066), (0.300, -0.076), (0.286, -0.082), (0.262, -0.120), (0.215, -0.158), (0.150, -0.184), (0.080, -0.196), (0.055, -0.200), (0.050, -0.212)]
    neck += [(0.030, -0.220), (0.028, -0.236), (0.040, -0.250), (0.034, -0.268), (0.012, -0.282), (0.0, -0.284)]
    rows += [np.stack([r * np.sin(angles), -r * np.cos(angles), np.full(97, z)], axis=1) for r, z in neck]
    mb.grid(rows[::-1], angles * 0.35, np.arange(len(rows)) * 0.03, BRONZE)
    inner = [(0.86, 0.004), (0.70, -0.02), (0.0, -0.06)]
    mb.grid([np.stack([star * s * np.sin(angles), -star * s * np.cos(angles), np.full(97, z)], axis=1) for s, z in inner], angles * 0.35, [0, 0.1, 0.4], BRONZE)
    for k in range(32):
        a = 2 * math.pi * k / 32
        with moved(mb, at(0.294 * math.sin(a), -0.294 * math.cos(a), -0.074, turn=math.degrees(a), tilt=-12)):
            petal(mb, (0, 0.038), (0, -0.004), 0.024, 0.012, BRONZE, steps=5, across=3)
    for k in range(16):
        a = 2 * math.pi * k / 16
        with moved(mb, at(0, 0, 0, turn=math.degrees(a))):
            bowl_leaf(mb, 0.245 if k % 2 == 0 else 0.215)
    return finish(mb)


def bowl_leaf(mb, reach):
    """Acanthus leaf that climbs from the knob to the edge of the bowl."""
    profile_r, profile_z = [0.055, 0.080, 0.150, 0.215, 0.262], [-0.200, -0.196, -0.184, -0.158, -0.120]
    rs = np.linspace(0.055, reach, 9)
    rows = []
    for k in (-1.0, -0.5, 0.0, 0.5, 1.0):
        row = []
        for i, r in enumerate(rs):
            t = i / 8
            half = 0.034 * math.sin(math.pi * min(0.12 + 0.88 * t, 1.0)) ** 0.7 * (1 - 0.25 * abs(math.cos(2.5 * math.pi * t)))
            x = k * half
            y = -math.sqrt(max(r * r - x * x, 0))
            row.append((x, y, float(np.interp(r, profile_r, profile_z)) - 0.003 - 0.012 * (1 - k * k) * (1 - 0.4 * (k == 0)) * math.sin(math.pi * min(t + 0.1, 1.0))))
        rows.append(row)
    points = np.array(rows)
    mb.grid(points, points[2, :, 1] * -1, [0, 0.01, 0.02, 0.03, 0.04], BRONZE, flip=True)


def light_mesh():
    """Cup with a glass flame on one point of the rim, with its volute and the stem of the charm chain."""
    mb = kit.MeshBuilder("Fit_UmbertoLamp_Light")
    y = -REACH - 0.012
    cup = [(0.006, -0.052), (0.014, -0.046), (0.009, -0.036), (0.020, -0.020), (0.032, 0.006), (0.036, 0.030), (0.030, 0.046), (0.035, 0.052), (0.035, 0.060), (0.024, 0.064)]
    turned(mb, cup, BRONZE, 14, centre=(0, y))
    flame = [(0.022, 0.062), (0.026, 0.084), (0.025, 0.106), (0.016, 0.132), (0.006, 0.150), (0.0, 0.154)]
    turned(mb, flame, GLASS, 14, centre=(0, y))
    for side in (-1, 1):
        ball(mb, (side * 0.036, y + 0.040, 0.030), 0.017, BRONZE, 5, 9)
    return finish(mb)


def chain_mesh():
    """One of the eight beaded chains from the wheel to the rim."""
    mb = kit.MeshBuilder("Fit_UmbertoLamp_Chain")
    low, high = np.array([0, -REACH + 0.045, 0.030]), np.array([0, -0.030, WHEEL_Z - RIM_Z - 0.420])
    beads = (0.30, 0.42, 0.66)
    stops = [0.0, *beads, 1.0]
    for a, b in zip(stops, stops[1:]):
        chain(mb, low + (high - low) * a, low + (high - low) * b, 0.034, 0.0036, BRONZE, segments=6, sides=3)
    for t in beads:
        with moved(mb, at(*(low + (high - low) * t))):
            turned(mb, [(0.0, -0.034), (0.012, -0.028), (0.026, -0.008), (0.028, 0.000), (0.026, 0.008), (0.012, 0.028), (0.0, 0.034)], BRONZE, 12)
    return finish(mb)


def charm_mesh(kind):
    """Short chain below a point of the rim with a Christian sign."""
    mb = kit.MeshBuilder(f"Fit_UmbertoLamp_Charm{kind}")
    y, end = -REACH - 0.012, -0.390 - 0.030 * (kind % 2)
    chain(mb, (0, y, -0.052), (0, y, end + 0.055), 0.030, 0.0030, BRONZE, segments=6, sides=3)
    ball(mb, (0, y, end * 0.60), 0.0110, BRONZE, 5, 9, 1.8)
    with moved(mb, at(0, y + 0.003, end)):
        if kind == 0:
            flared_bar(mb, (0, -0.060), (0, 0.055), 0.005, 0.013, 0.006, BRONZE)
            flared_bar(mb, (-0.036, 0.016), (0.036, 0.016), 0.005, 0.012, 0.006, BRONZE)
        elif kind == 1:
            tube(mb, [(0.034 * math.sin(a), 0, 0.018 + 0.040 * math.cos(a)) for a in np.linspace(0, 2 * math.pi, 21)[:-1]], 0.0062, BRONZE, 6, closed=True)
        elif kind == 2:
            tube(mb, [(0, 0, 0.055), (0, 0, -0.050)], 0.0055, BRONZE, 6)
            tube(mb, [(0.040 * math.sin(a), 0, -0.012 - 0.040 * math.cos(a)) for a in np.linspace(-1.35, 1.35, 11)], 0.0055, BRONZE, 6)
            tube(mb, [(-0.024, 0, 0.034), (0.024, 0, 0.034)], 0.0045, BRONZE, 6)
        else:
            for face in (0, 180):
                with moved(mb, at(turn=face)):
                    for side in (-1, 1):
                        petal(mb, (side * 0.010, 0.050), (side * 0.004, -0.045), 0.020, 0.010, BRONZE, steps=6)
            tube(mb, [(0, 0, 0.055), (0, 0, -0.050)], 0.0045, BRONZE, 5)
    return finish(mb)


def vault_height(y):
    """Height of the brick quarter vault of the open chamber above the exedra, on its axis."""
    back = WALL_CENTRE_Y + WALL_R
    lean = (back - y) / (back - ATTIC_BACK_R)
    return VAULT_FOOT + VAULT_RISE * math.sqrt(1 - (1 - lean) ** 2)


def wheel_mesh():
    """Openwork wheel with a Chi-Rho, the rod to the ceiling and the collar of the eight chains."""
    mb = kit.MeshBuilder("Fit_UmbertoLamp_Wheel")
    for r, wire in ((0.150, 0.010), (0.120, 0.006)):
        tube(mb, [(r * math.sin(a), 0, r * math.cos(a)) for a in np.linspace(0, 2 * math.pi, 41)[:-1]], wire, GILT, 6, closed=True)
    for k in range(16):
        a = 2 * math.pi * k / 16
        ball(mb, (0.168 * math.sin(a), 0, 0.168 * math.cos(a)), 0.0125, GILT, 5, 8)
    with moved(mb, at(0, 0.004, 0)):
        chi_rho(mb, 0.215, GILT, 0.008)
    collar = [(0.0, -0.460), (0.016, -0.452), (0.040, -0.425), (0.044, -0.405), (0.024, -0.392), (0.012, -0.375), (0.012, -0.340), (0.032, -0.320), (0.036, -0.300), (0.030, -0.282), (0.010, -0.262), (0.010, -0.225), (0.022, -0.210), (0.022, -0.196), (0.008, -0.180), (0.008, -0.165)]
    turned(mb, collar, GILT, 14)
    top = vault_height(LAMP_Y) - WHEEL_Z - 0.01
    rod = [(0.008, 0.165), (0.020, 0.182), (0.020, 0.196), (0.008, 0.212), (0.007, 0.70), (0.018, 0.72), (0.020, 0.75), (0.009, 0.78), (0.009, 2.75), (0.030, 2.78), (0.038, 2.82), (0.030, 2.86), (0.016, 2.89), (0.016, top - 0.05), (0.045, top - 0.03), (0.050, top)]
    turned(mb, rod, GILT, 12)
    return finish(mb)


def pendant_mesh():
    mb = kit.MeshBuilder("Fit_UmbertoLamp_Pendant")
    chain(mb, (0, 0, -0.284), (0, 0, -0.700), 0.034, 0.0036, BRONZE, segments=6, sides=3)
    ball(mb, (0, 0, -0.480), 0.014, BRONZE, 5, 9, 1.6)
    with moved(mb, at(0, 0.004, -0.810)):
        chi_rho(mb, 0.225, BRONZE, 0.008)
    return finish(mb)


def crown_lamp():
    plan = (0.0, LAMP_Y)
    put(rim_mesh(), UMBERTO, plan, RIM_Z)
    put(pendant_mesh(), UMBERTO, plan, RIM_Z)
    put(wheel_mesh(), UMBERTO, plan, WHEEL_Z)
    light, hanging, charms = light_mesh(), chain_mesh(), [charm_mesh(k) for k in range(4)]
    for k in range(POINTS):
        a = 2 * math.pi * k / POINTS
        front = (math.sin(a), -math.cos(a))
        for mesh in (light, hanging, charms[k % 4]):
            put(mesh, UMBERTO, plan, RIM_Z, front)


def votive_lamp():
    """Lamp of the queen: hook on the africano band, openwork ring on chains, cut glass, bead chains."""
    mb = kit.MeshBuilder("Fit_Margherita_Lamp")
    y, ring_z = -0.300, 1.930
    with moved(mb, at(0, 0, 2.620)):
        rosette(mb, 0.062, 0.022, GILT, petals=16, segments=64)
        hook = curve([(0, -0.015, 0), (0, -0.120, 0.022), (0, -0.240, 0.040), (0, -0.300, 0.018), (0, -0.290, -0.025), (0, -0.262, -0.010)], 5)
        tube(mb, hook, 0.0085, GILT, 7)
    apex = (0, y, 2.565)
    for k in range(4):
        a = 2 * math.pi * (k + 0.5) / 4
        foot = (0.142 * math.sin(a), y - 0.142 * math.cos(a), ring_z + 0.062)
        chain(mb, foot, apex, 0.032, 0.0026, GILT, segments=6, sides=3)
        ball(mb, foot, 0.012, GILT, 5, 9)
    for z, r in ((ring_z + 0.046, 0.150), (ring_z - 0.046, 0.146)):
        turned(mb, [(r - 0.006, z - 0.006), (r + 0.004, z - 0.006), (r + 0.007, z), (r + 0.004, z + 0.006), (r - 0.006, z + 0.006)], GILT, 40, centre=(0, y))
    for k in range(12):
        a, step = 2 * math.pi * k / 12, 2 * math.pi / 12
        for side in (-1, 1):
            wave = [(0.147 * math.sin(a + step * t), y - 0.147 * math.cos(a + step * t), ring_z + side * 0.032 * math.sin(math.pi * 2 * t)) for t in np.linspace(0, 1, 9)]
            tube(mb, wave, 0.0045, BRONZE, 4)
        ball(mb, (0.150 * math.sin(a), y - 0.150 * math.cos(a), ring_z), 0.011, BRONZE, 4, 8)
    turned(mb, [(0.146, ring_z - 0.050), (0.100, ring_z - 0.058), (0.092, ring_z - 0.064), (0.092, ring_z - 0.092), (0.084, ring_z - 0.096)], GILT, 28, centre=(0, y))
    glass = [(0.0, 1.560), (0.020, 1.562), (0.036, 1.574), (0.040, 1.590), (0.052, 1.602), (0.068, 1.618), (0.078, 1.660), (0.082, 1.760), (0.084, ring_z - 0.092)]
    turned(mb, glass, GLASS, 28, centre=(0, y))
    beads = finish_beads(ring_z - 0.050, 0.335)
    plan, front = on_exedra_wall(0.0, 0.140)
    put(finish(mb), UMBERTO, plan, 0.0, front)
    for k in range(8):
        a = 2 * math.pi * (k + 0.25) / 8
        put(beads, UMBERTO, (plan.x + 0.142 * math.sin(a), plan.y + y - 0.142 * math.cos(a)), 0.0, (math.sin(a), -math.cos(a)))


def finish_beads(top, length):
    mb = kit.MeshBuilder("Fit_Margherita_LampBeads")
    pieces = 7
    for k in range(pieces):
        z = top - (k + 0.5) * length / pieces
        tube(mb, [(0.0125 * math.sin(a), 0, z + 0.0165 * math.cos(a)) for a in np.linspace(0, 2 * math.pi, 11)[:-1]], 0.0020, GILT, 4, closed=True)
        ball(mb, (0, 0, z - length / pieces / 2), 0.0060, GILT, 4, 7)
    ball(mb, (0, 0, top - length - 0.012), 0.0085, GILT, 5, 8, 1.6)
    return finish(mb)


def flower_pot():
    """Dark metal pot with ring handles, a rose garland and dried flowers."""
    mb = kit.MeshBuilder("Fit_Margherita_Pot")
    body = [(0.0, 0.0), (0.105, 0.0), (0.112, 0.012), (0.106, 0.026), (0.140, 0.060), (0.166, 0.110), (0.172, 0.170), (0.164, 0.225), (0.158, 0.244), (0.168, 0.252), (0.172, 0.264), (0.166, 0.274), (0.152, 0.272), (0.148, 0.240), (0.146, 0.215)]
    turned(mb, body, IRON, 36)
    turned(mb, [(0.147, 0.218), (0.0, 0.222)], "wood_walnut", 24)
    for k in range(12):
        a = 2 * math.pi * k / 12
        with moved(mb, at(0.166 * math.sin(a), -0.166 * math.cos(a), 0.190 - 0.020 * math.cos(3 * a), turn=math.degrees(a))):
            rosette(mb, 0.018, 0.012, IRON, petals=5, segments=15)
            petal(mb, (0.010, 0.0), (0.042, 0.012), 0.010, 0.008, IRON, steps=4, across=3)
    for side in (-1, 1):
        ring = [(side * (0.172 + 0.036 * math.sin(a)), 0.0, 0.215 + 0.032 * math.cos(a)) for a in np.linspace(0, math.pi, 11)]
        tube(mb, ring, 0.0085, IRON, 7)
    rng = np.random.default_rng(11)
    for _ in range(17):
        a, lean, tall = rng.uniform(0, 6.28), rng.uniform(0.04, 0.20), rng.uniform(0.26, 0.46)
        root = (0.04 * math.sin(a), -0.04 * math.cos(a), 0.215)
        tip = (lean * math.sin(a), -lean * math.cos(a), 0.225 + tall)
        middle = (0.45 * tip[0], 0.45 * tip[1], 0.215 + 0.55 * tall)
        tube(mb, curve([root, middle, tip], 3), 0.0024, "wood_walnut", 4)
        with moved(mb, at(*tip, turn=math.degrees(a), tilt=-62)):
            for k in range(9):
                b = 2 * math.pi * k / 9
                petal(mb, (0.006 * math.cos(b), 0.006 * math.sin(b)), (0.034 * math.cos(b), 0.034 * math.sin(b)), 0.0085, 0.005, "wood_walnut", steps=3, across=3)
            ball(mb, (0, -0.003, 0), 0.009, "wood_walnut", 4, 8)
    plan, _ = on_exedra_wall(1.6, 0.48)
    put(finish(mb), UMBERTO, plan)


def build():
    crown_lamp()
    disc_monogram()
    votive_lamp()
    flower_pot()
