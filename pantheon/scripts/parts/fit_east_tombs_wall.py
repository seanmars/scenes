"""Marble lining of 1910 in the exedra of Umberto I: dado, africano band, ledge, side bays with small pilasters, slab of Queen Margherita."""

import numpy as np

import kit
import orders
from parts import cladding as cl
from parts.fit_east_tombs_kit import (
    AFRICANO, ALABASTER, BRONZE, GIALLO, GILT, PAVONAZZETTO, ROMAN_BOLD, UMBERTO, VIOLET, WALL, WALL_R, WHITE, arc_at, bent,
    book_matched, moulding, put, put_round, ring_veneer, veneer,
)
from parts.fit_kit import at, finish, moved, on_exedra_wall, plate, raised_letters, run_length, spiral
from parts.fit_ornament import ball, disc, petal, ribbon, rosette, swelling

LIMIT = arc_at(84.2)
LEDGE_END = arc_at(80.0)
Z_BASE, Z_DADO = (0.41, 0.54), (0.54, 2.11)
Z_BAND = (2.445, 2.80)
Z_LEDGE, Z_ARCHITRAVE = 3.03, 6.22
DADO_D, BAND_D, GROUND_D = 0.12, 0.14, 0.03

SLAB_HALF, SLAB_Z = 1.275, (0.80, 1.96)
DADO_JOINTS = [1.32, 2.38, 3.44, 4.50, 5.54, LIMIT]

PILASTER_W, PILASTER_D = 0.27, 0.055
PILASTER_ANGLES = (60.0, 82.1)
BAY = (arc_at(61.75), arc_at(80.35))
LOWER_PANEL, STRIP, UPPER_PANEL = (3.22, 4.98), (5.08, 5.26), (5.36, 6.06)
PANEL_HALF = 0.43
FIGURE_ZONE = (arc_at(38.9), arc_at(58.25))


def both_ways(edges):
    return [-e for e in reversed(edges)], list(edges)


def base_profile():
    return [(0.12, 0), (0.172, 0), (0.172, 0.040), *orders.cyma_reversa((0.166, 0.045), (0.140, 0.095), 8), (0.136, 0.100), (0.136, 0.113), *orders.cavetto((0.136, 0.113), (0.121, 0.13), 4)]


def dado(c):
    mb = c.mb
    joints = [*both_ways(DADO_JOINTS)[0], 0.0, *DADO_JOINTS]
    book_matched(mb, WALL, joints, 0.0, Z_BASE[0], 0.15, PAVONAZZETTO, seed=0.7)
    moulding(c, [(0.15, 0), *base_profile()], Z_BASE[0], WHITE, LIMIT)
    for side in both_ways(DADO_JOINTS):
        book_matched(mb, WALL, side, *Z_DADO, DADO_D, PAVONAZZETTO, upright=True, seed=0.3)
    inner = [-DADO_JOINTS[0], 0.0, DADO_JOINTS[0]]
    book_matched(mb, WALL, inner, Z_DADO[0], SLAB_Z[0] - 0.05, DADO_D, PAVONAZZETTO, seed=1.9)
    book_matched(mb, WALL, inner, SLAB_Z[1], Z_DADO[1], DADO_D, PAVONAZZETTO, seed=2.3)
    for a, b in ((inner[0], -SLAB_HALF), (SLAB_HALF, inner[2])):
        book_matched(mb, WALL, [a, b], SLAB_Z[0] - 0.05, SLAB_Z[1], DADO_D, PAVONAZZETTO, upright=True, seed=1.2)


def dado_cornice(c):
    z = Z_DADO[1]
    bed = [(0.115, 0), (0.135, 0), (0.135, 0.018), *orders.cyma_reversa((0.137, 0.022), (0.172, 0.070), 8), (0.180, 0.072), (0.180, 0.118), (0.166, 0.128)]
    crown = [(0.166, 0.248), *orders.ovolo((0.172, 0.250), (0.196, 0.284), 5), (0.202, 0.286), (0.202, 0.306), *orders.cavetto((0.196, 0.310), (0.138, 0.336), 4)]
    moulding(c, bed, z, WHITE, LIMIT)
    moulding(c, [(0.166, 0.128), (0.166, 0.248)], z, PAVONAZZETTO, LIMIT)
    moulding(c, crown, z, WHITE, LIMIT)


def africano_band(c):
    count = 12
    book_matched(c.mb, WALL, list(np.linspace(-LIMIT, LIMIT, count + 1)), *Z_BAND, BAND_D, AFRICANO, seed=0.45)
    hollow = [(BAND_D - 0.004, 0), (0.150, 0), (0.150, 0.012), *orders.cavetto((0.152, 0.012), (0.268, 0.088), 8), (0.276, 0.088), (0.276, 0.100)]
    moulding(c, hollow, Z_BAND[1], AFRICANO, LEDGE_END, returned=True)
    ledge = [(0.276, 0.100), (0.298, 0.100), (0.302, 0.106), (0.302, 0.212), (0.298, 0.224), (0.288, 0.230), (GROUND_D - 0.01, 0.230)]
    moulding(c, ledge, Z_BAND[1], PAVONAZZETTO, LEDGE_END, returned=True)


def framed_opening(c, centre, half, z0, z1):
    """Moulded white marble frame round a sunk field; returns the field rectangle."""
    rect = (centre - half, centre + half, z0, z1)
    profile = [(0, GROUND_D), (0, 0.044), (0.010, 0.050), (0.030, 0.050), (0.034, 0.044), (0.042, 0.042), (0.052, 0.034), (0.056, 0.018)]
    c.frame(WALL, rect, profile, WHITE)
    return cl.inset(rect, 0.056)


def side_bay(c, side):
    mb = c.mb
    s0, s1 = sorted(side * s for s in BAY)
    centre = (s0 + s1) / 2
    inner, outer = (centre - PANEL_HALF, centre + PANEL_HALF)
    seed = 0.4 if side < 0 else 1.7
    for a, b in ((s0, inner), (outer, s1)):
        veneer(mb, WALL, (a, b, Z_LEDGE, STRIP[0]), GROUND_D, PAVONAZZETTO, lambda s, z: (z + seed, s + seed))
        veneer(mb, WALL, (a, b, STRIP[1], Z_ARCHITRAVE), GROUND_D, PAVONAZZETTO, lambda s, z: (z + seed, s + seed))
    fills = [(Z_LEDGE, LOWER_PANEL[0]), (LOWER_PANEL[1], STRIP[0]), (STRIP[1], UPPER_PANEL[0]), (UPPER_PANEL[1], Z_ARCHITRAVE)]
    for z0, z1 in fills:
        veneer(mb, WALL, (inner, outer, z0, z1), GROUND_D, PAVONAZZETTO, lambda s, z: (s + seed, z + seed))
    veneer(mb, WALL, (s0, s1, *STRIP), GROUND_D, "marble_green", lambda s, z: (s + seed, z))

    f0, f1, g0, g1 = framed_opening(c, centre, PANEL_HALF, *LOWER_PANEL)
    book_matched(mb, WALL, [f0, centre, f1], g0, g1, 0.020, AFRICANO, seed=seed)
    panel = (f0 + 0.085, f1 - 0.085, g0 + 0.085, g1 - 0.085)
    c.frame(WALL, panel, [(0, 0.018), (0, 0.056), (0.003, 0.060)], ALABASTER)
    p0, p1, q0, q1 = cl.inset(panel, 0.003)
    middle, quarter = (q0 + q1) / 2, (q1 - q0) / 4
    for z0, z1, heart in ((q0, middle, q0 + quarter), (middle, q1, q1 - quarter)):
        ring_veneer(mb, WALL, (p0, p1, z0, z1), (centre, heart), 0.060, ALABASTER, squash=0.62, seed=seed, step=0.07)

    f0, f1, g0, g1 = framed_opening(c, centre, PANEL_HALF, *UPPER_PANEL)
    book_matched(mb, WALL, [f0, centre, f1], g0, g1, 0.020, "marble_africano_panel", tilt=35, seed=seed)


def grounds(c):
    for side in (-1, 1):
        a, b = sorted(side * s for s in FIGURE_ZONE)
        book_matched(c.mb, WALL, [a, (a + b) / 2, b], Z_LEDGE, 5.385, GROUND_D, VIOLET, seed=0.9)
        for near, far in ((FIGURE_ZONE[1], BAY[0]), (BAY[1], LIMIT)):
            a, b = sorted((side * near, side * far))
            veneer(c.mb, WALL, (a, b, Z_LEDGE, Z_ARCHITRAVE), GROUND_D, PAVONAZZETTO, lambda s, z: (z, s))


def flute_row(z, half, d, depth):
    """One level of the pilaster surface from the left return over seven flutes to the right return."""
    pitch = (2 * half - 0.024) / 7
    xs, ys = [-half, -half], [0.0, -d]
    for k in range(7):
        start = -half + 0.012 + k * pitch
        for t in np.linspace(0, 1, 7):
            xs.append(start + pitch * (0.10 + 0.80 * t))
            ys.append(-d + depth * np.sin(np.pi * t) ** 0.6)
    return np.stack([[*xs, half, half], [*ys, -d, 0.0], [z] * (len(xs) + 2)], axis=1)


def pilaster_shaft(mb, z0, z1):
    levels = [(z0, 0.0), (z0 + 0.030, 0.0), (z0 + 0.042, 0.012), (z1 - 0.042, 0.012), (z1 - 0.030, 0.0), (z1, 0.0)]
    rows = [flute_row(z, PILASTER_W / 2, PILASTER_D, depth) for z, depth in levels]
    mb.grid(rows, rows[0][:, 0] - rows[0][:, 1], [z for z, _ in levels], GIALLO)


def pilaster_band(mb, profile):
    """Moulding round the three free sides. Profile: (out, z)."""
    half, d = PILASTER_W / 2, PILASTER_D
    rows = [[(-half - o, 0.0, z), (-half - o, -d - o, z), (half + o, -d - o, z), (half + o, 0.0, z)] for o, z in profile]
    mb.grid(rows, [0, d, d + 2 * half, 2 * d + 2 * half], run_length(profile), WHITE)


def pilaster_capital(mb, z):
    """Two corner volutes on acanthus leaves, a rosette between them and a hollow abacus."""
    d = PILASTER_D
    pilaster_band(mb, [(0.0, z), (0.010, z + 0.004), (0.012, z + 0.012), (0.008, z + 0.020), (0.0, z + 0.022), (0.002, z + 0.150), (0.012, z + 0.215)])
    pilaster_band(mb, [(0.012, z + 0.215), (0.034, z + 0.222), (0.038, z + 0.236), (0.034, z + 0.244), (0.044, z + 0.250), (0.044, z + 0.262), (0.0, z + 0.262)])
    with moved(mb, at(0, -d, z)):
        for side in (-1, 1):
            volute = spiral((side * 0.112, 0.168), 0.046, 0.008, 90, -side * 1.7, 30)
            band = np.vstack([[(side * 0.030, 0.206), (side * 0.070, 0.213)], volute])
            ribbon(mb, band, np.linspace(0.011, 0.005, len(band)), 0.016, WHITE, lift=np.linspace(0.004, 0.022, len(band)), back=0.004)
            ball(mb, (side * 0.112, -0.030, 0.168), 0.010, WHITE, 5, 9)
            petal(mb, (side * 0.108, 0.024), (side * 0.122, 0.138), 0.040, 0.034, WHITE, lobes=4, steps=12)
            petal(mb, (side * 0.056, 0.024), (side * 0.040, 0.150), 0.036, 0.030, WHITE, lobes=4, steps=12)
            petal(mb, (side * 0.096, 0.112), (side * 0.052, 0.176), 0.017, 0.026, WHITE, steps=6)
        petal(mb, (0, 0.024), (0, 0.128), 0.030, 0.026, WHITE, lobes=4, steps=12)
        with moved(mb, at(0, -0.026, 0.232)):
            rosette(mb, 0.028, 0.022, WHITE, petals=5, segments=30)


def small_pilasters():
    mb = kit.MeshBuilder("Fit_Umberto_SmallPilaster")
    height = Z_ARCHITRAVE - Z_LEDGE
    base = [(0.034, 0.0), (0.034, 0.030), (0.030, 0.032), *swelling(0.034, 0.032, 0.058, 5), (0.018, 0.060), (0.014, 0.068), (0.018, 0.076), *swelling(0.022, 0.078, 0.096, 5), (0.006, 0.100), (0.0, 0.108)]
    pilaster_band(mb, base)
    pilaster_shaft(mb, 0.108, height - 0.262)
    pilaster_capital(mb, height - 0.262)
    mesh = mb.to_mesh(45.0)
    for angle in PILASTER_ANGLES:
        for side in (-1, 1):
            plan, front = on_exedra_wall(side * angle, GROUND_D - 0.004)
            put(mesh, UMBERTO, plan, Z_LEDGE, front)


def lining():
    c = cl.Cladding("Fit_Umberto_Lining")
    dado(c)
    dado_cornice(c)
    africano_band(c)
    for side in (-1, 1):
        side_bay(c, side)
    grounds(c)
    put_round(c.mb.to_mesh())


def beads(mb, length, upright):
    """Bead and reel, centred on the origin."""
    count = round(length / 0.040)
    angles = np.linspace(0, 2 * np.pi, 9)
    for k in range(count):
        along = (k + 0.5) * length / count - length / 2
        for shift, (long, thin) in ((0.0, (0.0135, 0.0075)), (0.020, (0.003, 0.0085))):
            rows, us, vs = [], [], []
            for turn in np.linspace(0, np.pi / 2, 4):
                a, b = along + shift + long * np.cos(turn) * np.cos(angles), thin * np.cos(turn) * np.sin(angles)
                x, z = (-b, a) if upright else (a, b)
                rows.append(np.stack([x, np.full(9, -0.007 * np.sin(turn)), z], axis=1))
                us.append(x)
                vs.append(z)
            mb.grid(rows, np.array(us), np.array(vs), WHITE)


def slab_stone():
    c = cl.Cladding("Fit_Margherita_Slab")
    rect = (-SLAB_HALF, SLAB_HALF, *SLAB_Z)
    outer = [(0, 0.118), (0, 0.158), (0.008, 0.166), (0.026, 0.166), (0.034, 0.158), (0.058, 0.152), (0.066, 0.140), (0.070, 0.128)]
    c.frame(WALL, rect, outer, PAVONAZZETTO)
    rim = cl.inset(rect, 0.070)
    profile = [(0, 0.128), (0.004, 0.142), (0.014, 0.146), (0.020, 0.138), (0.090, 0.138), (0.096, 0.146), (0.106, 0.146), (0.116, 0.136), (0.124, 0.134), (0.130, 0.128)]
    c.frame(WALL, rim, profile, WHITE)
    c.field(WALL, cl.inset(rim, 0.130), 0.128, WHITE)
    sill = [(0.11, 0), (0.160, 0), *orders.cyma_reversa((0.160, 0.004), (0.176, 0.036), 6), (0.180, 0.038), (0.180, 0.050), (0.115, 0.050)]
    moulding(c, sill, SLAB_Z[0] - 0.05, PAVONAZZETTO, DADO_JOINTS[0])
    put_round(c.mb.to_mesh())


def slab_beads(reach, levels):
    pieces = 6
    row = kit.MeshBuilder("Fit_Margherita_BeadsLong")
    with bent(row, d=0.138):
        beads(row, 2 * reach / pieces, False)
    mesh = row.to_mesh()
    for k in range(pieces):
        angle = np.degrees(((k + 0.5) / pieces * 2 - 1) * reach / WALL_R)
        for z in levels:
            put_round(mesh, angle, z)
    column = kit.MeshBuilder("Fit_Margherita_BeadsShort")
    with bent(column, d=0.138):
        beads(column, levels[1] - levels[0], True)
    mesh = column.to_mesh()
    for side in (-1, 1):
        put_round(mesh, np.degrees(side * reach / WALL_R), sum(levels) / 2)


def slab_studs(reach, levels):
    """Fourteen studs: large rosettes at the corners and at the thirds, small gilt knobs between."""
    large, small = kit.MeshBuilder("Fit_Margherita_Rosette"), kit.MeshBuilder("Fit_Margherita_Stud")
    disc(large, [0.051, 0.050, 0.046, 0.041, 0.040], [0.0, 0.008, 0.012, 0.010, 0.006], BRONZE, 28)
    rosette(large, 0.040, 0.013, BRONZE, petals=10, segments=40)
    disc(small, [0.0265, 0.026, 0.022, 0.017, 0.012, 0.0], [0.0, 0.010, 0.014, 0.013, 0.020, 0.024], GILT, 20)
    meshes = finish(large), finish(small)
    middle = sum(levels) / 2
    spots = [(s * reach, z, 0) for s in (-1, -1 / 3, 1 / 3, 1) for z in levels]
    spots += [(s * reach, z, 1) for s in (-2 / 3, 0, 2 / 3) for z in levels]
    spots += [(s * reach, middle, 1) for s in (-1, 1)]
    for s, z, kind in spots:
        plan, front = on_exedra_wall(np.degrees(s / WALL_R), 0.1385)
        put(meshes[kind], UMBERTO, plan, z, front)


def cross_outline(x, z, reach, waist, flare):
    """Greek cross with arms that widen outward."""
    corner = [(reach, -flare), (reach, flare), (waist, waist)]
    points = []
    for k in range(4):
        cosine, sine = [(1, 0), (0, 1), (-1, 0), (0, -1)][k]
        points += [(x + a * cosine - b * sine, z + a * sine + b * cosine) for a, b in corner]
    return points


def slab_letters():
    mb = kit.MeshBuilder("Fit_Margherita_Letters")
    with bent(mb, d=0.128):
        plate(mb, cross_outline(0.0, 1.605, 0.056, 0.013, 0.022), -0.008, 0.0, GILT, 0.002)
        raised_letters(mb, "MARGHERITA DI SAVOIA", ROMAN_BOLD, 0.110, 0.0, 1.375, GILT, depth=0.008, width=1.90, resolution=2)
        raised_letters(mb, "REGINA D' ITALIA", ROMAN_BOLD, 0.110, 0.0, 1.135, GILT, depth=0.008, width=1.44, resolution=2)
    put_round(mb.to_mesh(25.0))


def queen_slab():
    line = 0.070 + 0.055
    reach, levels = SLAB_HALF - line, (SLAB_Z[0] + line, SLAB_Z[1] - line)
    slab_stone()
    slab_beads(reach, levels)
    slab_studs(reach, levels)
    slab_letters()


def build():
    lining()
    small_pilasters()
    queen_slab()
