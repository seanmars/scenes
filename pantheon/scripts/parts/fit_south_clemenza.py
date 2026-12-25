"""Exedra 135, chapel of the Madonna della Clemenza: painted niche, block altar, candlesticks, steps and kneeling board."""

import math

import numpy as np

import kit
import orders
from parts import cladding, fit_kit
from parts import fit_ornament as ornament
from parts import fit_south_kit as tools
from parts.rotunda_walls import PILASTER_D

AZIMUTH = 135.0
WHITE, GIALLO, GREEN = "marble_white", "marble_giallo", "marble_green"
PLASTER, RED_PAINT = "stucco_white", "marble_rosso"
IRON, BRASS, BRONZE, GILT = "iron_dark", "brass", "bronze_dark", "gilt_bronze_aged"

LOWER_STEP, PREDELLA = 0.15, 0.30
ALTAR_HALF, ALTAR_DEPTH = 0.97, 0.76
CENTRE_HALF, CENTRE_PROUD = 0.80, 0.014
INLAY_FRAME, INLAY = 0.050, 0.069
Z_MENSA = 1.365
Z_GRADINE = (1.53, 1.66, 1.70)

PLASTER_Y, UPPER_Y = 0.085, 0.15
Z_LOWER_PANEL = (2.40, 3.02)
Z_FRAME = (3.05, 4.65)
FRAME_HALF, FRAME_BAR = 0.89, 0.055
PICTURE_HALF = 0.815
Z_UPPER_PANEL = (4.70, 5.31)
PANEL_HALF = 0.835
LAMP_ANGLE = 10.75


def picture(mb, half, z0, z1, y, mat, x=0.0):
    mb.picture([(x - half, y, z0), (x + half, y, z0), (x + half, y, z1), (x - half, y, z1)], mat)


def arched_board(mb, half, z0, z_spring, z_crown, y, mat):
    """Board under the niche arch, painted all over in the dark border colour of the picture mat."""
    rise = z_crown - z_spring
    radius = (half**2 + rise**2) / (2 * rise)
    end = math.degrees(math.asin(half / radius))
    head = kit.arc_points(0, z_crown - radius, radius, 90 - end, 90 + end, 16)
    outline = [(-half, z0), (half, z0), *head]
    mb.face([(x, y, z) for x, z in outline], [(0.300 + 0.008 * x, 0.49 + 0.02 * (z - z0)) for x, z in outline], mat)


def niche_boards():
    mb = kit.MeshBuilder("Fit_Clemenza_Boards")
    half, sill = tools.NICHE_HALF, tools.Z_NICHE_SILL
    fit_kit.block(mb, -half + 0.004, half - 0.004, PLASTER_Y, 0.30, sill + 0.001, Z_FRAME[0] + 0.02, PLASTER, 0.006, skip="Y")
    picture(mb, PANEL_HALF, *Z_LOWER_PANEL, PLASTER_Y - 0.002, "art_clemenza_panel_lower")
    arched_board(mb, half - 0.004, Z_FRAME[1] - 0.05, tools.Z_NICHE_SPRING, tools.Z_NICHE_CROWN - 0.003, UPPER_Y, "art_clemenza_panel_upper")
    mb.face([(-half, UPPER_Y, Z_FRAME[1] - 0.05), (half, UPPER_Y, Z_FRAME[1] - 0.05), (half, 0.45, Z_FRAME[1] - 0.05), (-half, 0.45, Z_FRAME[1] - 0.05)], [(0, 0), (1, 0), (1, 0.3), (0, 0.3)], "void_dark", flip=True)
    picture(mb, PANEL_HALF, *Z_UPPER_PANEL, UPPER_Y - 0.003, "art_clemenza_panel_upper")
    mb.wall(kit.plane_map((0, 0.42, 0)), -half, half, Z_FRAME[0], Z_FRAME[1], "void_dark", dx=5)
    tools.put_on_back_wall(mb, AZIMUTH)


def painting():
    mb = kit.MeshBuilder("Fit_Clemenza_Painting")
    z0, z1 = Z_FRAME
    x, bar, front, back = FRAME_HALF, FRAME_BAR, 0.045, 0.110
    fit_kit.block(mb, -x, x, front, back, z1 - bar, z1, RED_PAINT, 0.003)
    fit_kit.block(mb, -x, x, front, back, z0, z0 + 0.075, RED_PAINT, 0.003)
    for side in (-1, 1):
        a, b = sorted((side * x, side * (x - 0.045)))
        fit_kit.block(mb, a, b, front + 0.002, back, z0 + 0.075, z1 - bar, RED_PAINT, 0.003, grain="z")
    low, high = z0 + 0.082, z1 - bar - 0.008
    shift = -0.012
    fit_kit.block(mb, shift - PICTURE_HALF, shift + PICTURE_HALF, front + 0.016, back, low, high, PLASTER, 0.002)
    picture(mb, PICTURE_HALF, low, high, front + 0.0145, "art_madonna_clemenza", shift)
    for side in (-1, 1):
        for z in (z0 + 0.36, z1 - 0.42 - 0.12 * side):
            hinge_plate(mb, side, z)
        hanging_clamp(mb, side * (x - 0.10), z1)
    tools.put_on_back_wall(mb, AZIMUTH)


def hinge_plate(mb, side, z):
    x0, x1 = sorted((side * (FRAME_HALF - 0.055), side * (tools.NICHE_HALF + 0.004)))
    fit_kit.block(mb, x0, x1, 0.036, 0.0425, z - 0.017, z + 0.017, IRON, 0.0015)
    for x in (x0 + 0.018, x1 - 0.022):
        ornament.ball(mb, (x, 0.036, z), 0.006, IRON, 4, 8)


def hanging_clamp(mb, x, z):
    ornament.tube(mb, fit_kit.curve([(x, 0.13, z + 0.075), (x, 0.040, z + 0.070), (x, 0.030, z + 0.045), (x, 0.036, z + 0.020)]), 0.005, IRON, 6)
    ornament.tube(mb, [(x, 0.034, z + 0.022), (x + 0.001, 0.033, z - 0.030)], 0.013, GILT, 10)
    ornament.tube(mb, [(x - 0.020, 0.034, z - 0.012), (x + 0.020, 0.034, z - 0.012)], 0.009, GILT, 8)


def inlaid_front(c, surface, rect, u0=0.0, u1=1.0):
    """Giallo frame, thin green border and a field of violet breccia, all flush in one plane. u0, u1: part of the slab picture."""
    c.frame(surface, rect, [(0.0, 0.0), (INLAY_FRAME, 0.0)], GIALLO)
    c.frame(surface, rect, [(INLAY_FRAME, -0.001), (INLAY, -0.001)], GREEN)
    s0, s1, z0, z1 = cladding.inset(rect, INLAY)
    corners = [surface.point(s, z, -0.001) for s, z in ((s0, z0), (s1, z0), (s1, z1), (s0, z1))]
    c.mb.face(corners, [(u0, 0), (u1, 0), (u1, 1), (u0, 1)], "art_altar_135_tavola")


def broken_front(half, front, inner=CENTRE_HALF, proud=CENTRE_PROUD):
    """Plan of the altar: a centre part that stands a little in front of two narrow corner parts."""
    right = [(inner, -front - proud), (inner, -front), (half, -front), (half, 0.0)]
    return cladding.PlanPath([(-x, y) for x, y in reversed(right)] + right)


def altar_body(c, z0, z1):
    front = ALTAR_DEPTH
    centre = cladding.flat((0, -front - CENTRE_PROUD, 0), (1, 0, 0))
    inlaid_front(c, centre, (-CENTRE_HALF, CENTRE_HALF, z0, z1))
    corner = cladding.flat((0, -front, 0), (1, 0, 0))
    for side in (-1, 1):
        s0, s1 = sorted((side * (CENTRE_HALF - INLAY), side * ALTAR_HALF))
        inlaid_front(c, corner, (s0, s1, z0, z1), *((0.02, 0.10) if side < 0 else (0.86, 0.94)))
        c.mb.box(*sorted((side * CENTRE_HALF, side * (CENTRE_HALF - 0.02))), -front - CENTRE_PROUD, -front, z0, z1, GIALLO, skip="yYzZ" + ("X" if side < 0 else "x"))
        edge = cladding.flat((side * ALTAR_HALF, 0 if side < 0 else -front, 0), (0, side, 0))
        inlaid_front(c, edge, (0.0, front, z0, z1), *((0.10, 0.50) if side < 0 else (0.52, 0.92)))


def altar():
    c = cladding.Cladding("Fit_Clemenza_Altar")
    fit_kit.block(c.mb, -0.93, 0.93, -ALTAR_DEPTH + 0.05, 0.0, PREDELLA, 0.36, "marble_bigio", 0.004, skip="Yz")
    plan = broken_front(ALTAR_HALF, ALTAR_DEPTH)
    plinth = [(-0.05, 0.0), (0.024, 0.0), (0.028, 0.004), (0.028, 0.108), *orders.ovolo((0.028, 0.108), (0.016, 0.126), 4), (0.006, 0.126), (0.006, 0.139), (0.0, 0.140)]
    c.course(plinth, plan, 0.355, WHITE)
    c.mb.polygon([(*p, 0.355) for p in plan.points], WHITE, flip=True)
    altar_body(c, 0.495, 1.170)
    fillet = [(0.0, 0.0), (0.016, 0.004), *orders.ovolo((0.016, 0.004), (0.024, 0.014), 4), *orders.ovolo((0.024, 0.014), (0.012, 0.028), 4), (0.0, 0.030)]
    c.course(fillet, plan, 1.170, WHITE)
    frieze(c, 1.200, 1.266)
    c.course(cornice(), plan, 1.266, WHITE)
    c.mb.polygon([(*p, Z_MENSA) for p in (plan.ring(k, [(0.046, 0)])[0] for k in range(plan.stations))], WHITE, x_dir=(1, 0, 0))
    gradine(c)
    mesh = fit_kit.finish(c.mb)
    tools.put(mesh, AZIMUTH, (0, tools.BACK_R))


def frieze(c, z0, z1):
    """Dark mottled band under the mensa, broken round the centre part like the front below it."""
    half, front, proud = ALTAR_HALF - 0.004, ALTAR_DEPTH - 0.004, CENTRE_PROUD
    strips = [((-half, 0.0), (-half, -front)), ((-half, -front), (-CENTRE_HALF, -front)), ((-CENTRE_HALF, -front - proud), (CENTRE_HALF, -front - proud))]
    strips += [((CENTRE_HALF, -front), (half, -front)), ((half, -front), (half, 0.0))]
    for k, (a, b) in enumerate(strips):
        u0, u1 = 0.11 * k, 0.11 * k + 0.55 * math.dist(a, b) / 1.94
        corners = [(*a, z0), (*b, z0), (*b, z1), (*a, z1)]
        c.mb.face(corners, [(u0, 0.05), (u1, 0.05), (u1, 0.55), (u0, 0.55)], "art_altar_135_gradine_tavola")


def cornice():
    points = [(-0.004, 0.0), (0.004, 0.0), (0.004, 0.010), *orders.cyma_reversa((0.004, 0.010), (0.030, 0.042), 8), (0.036, 0.042), (0.036, 0.054)]
    return points + [*orders.cavetto((0.036, 0.054), (0.052, 0.068), 5), (0.058, 0.068), (0.058, 0.094), (0.054, 0.099), (0.046, 0.099)]


def gradine(c):
    half, depth = 0.955, 0.24
    path = fit_kit.three_sides(half, -depth, 0.0)
    step = [(0.060, 0.0), (0.060, 0.014), *orders.cyma_recta((0.054, 0.014), (0.004, 0.084), 10), (0.004, 0.100), (0.012, 0.104), *orders.ovolo((0.012, 0.104), (0.018, 0.116), 3), (0.018, 0.160), (0.0, 0.163), (-0.02, 0.163)]
    c.course(step, path, Z_MENSA, WHITE)
    z0, z1, z2 = Z_GRADINE
    c.mb.picture([(-half, -depth, z0), (half, -depth, z0), (half, -depth, z1), (-half, -depth, z1)], "art_altar_135_gradine_tavola")
    c.mb.box(-half, half, -depth, 0, z0, z1, "marble_rosso", skip="yYzZ")
    fit_kit.block(c.mb, -half - 0.012, half + 0.012, -depth - 0.014, 0, z1, z2, WHITE, 0.004, skip="Y")


def ray_bundle(mb, angle, inner, outer, count, spread, mat, width=0.007, height=0.010):
    for k in range(count):
        a = math.radians(angle + spread * (k - (count - 1) / 2))
        reach = outer * (1 - 0.10 * abs(k - (count - 1) / 2) * 2 / count) * (0.94 if k % 2 else 1.0)
        start, end = (inner * math.cos(a), inner * math.sin(a)), (reach * math.cos(a), reach * math.sin(a))
        ornament.petal(mb, start, end, width, height, mat, steps=5, across=5)


def leafy_arm(mb, angle, length, mat):
    """Arm of the radiant cross: a stem of leaves that opens in a flower with a bud."""
    with fit_kit.moved(mb, fit_kit.at(roll=angle, y=-0.012)):
        ornament.petal(mb, (0, 0.030), (0, length * 0.62), 0.016, 0.016, mat, lobes=3)
        for side in (-1, 1):
            curl = fit_kit.curve([(0, 0.035), (side * 0.024, 0.050), (side * 0.030, 0.070), (side * 0.016, 0.076)], 5)
            ornament.frond(mb, curl, 0.008, 0.012, mat)
            leaf = fit_kit.curve([(0, length * 0.52), (side * 0.018, length * 0.66), (side * 0.042, length * 0.72)], 5)
            ornament.frond(mb, leaf, 0.012, 0.013, mat, lobes=2)
            bud = fit_kit.curve([(0, length * 0.68), (side * 0.013, length * 0.80), (side * 0.024, length * 0.93)], 4)
            ornament.frond(mb, bud, 0.009, 0.011, mat)
        ornament.petal(mb, (0, length * 0.66), (0, length), 0.014, 0.017, mat, steps=6)
        ornament.ball(mb, (0, -0.008, length * 0.80), 0.011, mat, 6, 10)


def radiant_cross():
    mb = kit.MeshBuilder("Fit_Clemenza_Cross")
    for angle, length in ((0, 0.185), (90, 0.172), (180, 0.205), (270, 0.172)):
        leafy_arm(mb, angle, length, GILT)
    for angle in (45, 135, 225, 315):
        ray_bundle(mb, angle, 0.035, 0.150, 5, 9, GILT)
    with fit_kit.moved(mb, fit_kit.at(y=-0.020)):
        ornament.rosette(mb, 0.034, 0.022, GILT, 8)
    with fit_kit.moved(mb, fit_kit.at(y=-0.016)):
        ornament.rosette(mb, 0.046, 0.010, GILT, 4)
    tail = fit_kit.curve([(0.0, -0.19), (0.004, -0.225), (-0.012, -0.262), (-0.040, -0.285)], 6)
    ornament.frond(mb, tail, 0.020, 0.014, BRONZE, lobes=3)
    mesh = fit_kit.finish(mb)
    tools.put(mesh, AZIMUTH, (0, tools.BACK_R - ALTAR_DEPTH - CENTRE_PROUD), 0.85)


def three_sided(angles, share):
    """Section of the foot: a triangle with hollow sides."""
    return 0.52 + 0.48 * (0.5 + 0.5 * np.cos(3 * angles)) ** 1.6


def candlestick_mesh():
    mb = kit.MeshBuilder("Fit_Clemenza_Candlestick")
    foot = [(0.092, 0.014), (0.094, 0.020), (0.088, 0.030), (0.066, 0.048), (0.050, 0.072), (0.046, 0.096), (0.052, 0.112), (0.060, 0.116), (0.060, 0.124), (0.030, 0.126)]
    ornament.turned(mb, foot, BRASS, 60, three_sided)
    ornament.turned(mb, [(0.0, 0.016), (0.080, 0.014), (0.092, 0.014)], BRASS, 60, three_sided)
    for k in range(3):
        with fit_kit.moved(mb, fit_kit.at(turn=120 * k)):
            ornament.ball(mb, (0, -0.084, 0.012), 0.012, BRASS, 6, 12)
            scroll = fit_kit.curve([(0.050, 0.110), (0.044, 0.094), (0.048, 0.072), (0.064, 0.049), (0.084, 0.034), (0.098, 0.028), (0.103, 0.018), (0.096, 0.011), (0.089, 0.015)], 5)
            ornament.strap(mb, scroll, np.linspace(0.007, 0.0125, len(scroll)), 0.006, BRASS)
            with fit_kit.moved(mb, fit_kit.at(turn=60)), fit_kit.moved(mb, fit_kit.at(y=-0.046, z=0.040, tilt=-17)):
                ornament.shell(mb, 0.028, 0.009, BRASS, 7)
    stem = [(0.044, 0.124), *ornament.swelling(0.047, 0.126, 0.138, 6), (0.026, 0.142), (0.018, 0.156), (0.016, 0.170), *ornament.swelling(0.024, 0.172, 0.180, 4), (0.019, 0.186)]
    stem += [*ornament.swelling(0.034, 0.188, 0.238, 10), (0.016, 0.242), *ornament.swelling(0.022, 0.244, 0.252, 4), (0.018, 0.256)]
    stem += [(0.0225, 0.262), (0.0235, 0.330), (0.0215, 0.440), (0.0180, 0.560), *ornament.swelling(0.022, 0.562, 0.572, 4), (0.016, 0.576), (0.018, 0.592)]
    stem += [(0.034, 0.606), (0.058, 0.612), (0.060, 0.616), (0.056, 0.619), (0.020, 0.614), (0.0155, 0.622), (0.0155, 0.668), (0.0175, 0.671), (0.0175, 0.676), (0.0118, 0.676)]
    ornament.turned(mb, stem, BRASS, 28)
    return fit_kit.finish(mb)


def candlesticks():
    stick = candlestick_mesh()
    for index, (x, turn, length) in enumerate([(-0.86, 8, 0.435), (-0.31, -14, 0.455), (0.33, 21, 0.450), (0.85, 3, 0.395)]):
        mb = kit.MeshBuilder(f"Fit_Clemenza_Candle{index + 1}")
        ornament.candle(mb, 0, 0, 0.668, 0.676 + length, 0.0115)
        plan = (x, tools.BACK_R - 0.415 - 0.012 * (index % 2))
        front = (math.sin(math.radians(turn)), -math.cos(math.radians(turn)))
        tools.put(stick, AZIMUTH, plan, Z_MENSA + 0.008, front, name=f"Fit_Clemenza_Candlestick{index + 1}")
        tools.put(fit_kit.finish(mb), AZIMUTH, plan, Z_MENSA + 0.008, front)


def altar_cloth():
    mb = kit.MeshBuilder("Fit_Clemenza_Cloth")
    half, front = 1.032, ALTAR_DEPTH + 0.062
    z = Z_MENSA + 0.005
    mb.polygon([(-half, -front, z), (half, -front, z), (half, -0.31, z), (-half, -0.31, z)], "linen_white", x_dir=(1, 0, 0))
    edges = [((-half - 0.012, -front), (half + 0.012, -front), 0.082, 0.012), ((-half, -0.31), (-half, -front - 0.014), 0.110, 0.026), ((half, -front - 0.014), (half, -0.31), 0.110, 0.026)]
    for seed, (start, end, drop, fold) in enumerate(edges, 3):
        side = tools.Hanging(start, end, z, drop, seed, fold)
        side.cloth(mb, "linen_white")
        side.lace(mb, "linen_white")
    tools.put_on_back_wall(mb, AZIMUTH)


def steps():
    c = cladding.Cladding("Fit_Clemenza_Steps")
    back = tools.BACK_R
    with fit_kit.moved(c.mb, fit_kit.at(y=back)):
        tools.marble_step(c, 1.78, 23.30 - back, -0.02, 0.0, LOWER_STEP, WHITE)
        tools.marble_step(c, 1.36, 23.82 - back, -0.01, LOWER_STEP, PREDELLA - LOWER_STEP, WHITE, columns=2)
    tools.put(fit_kit.finish(c.mb), AZIMUTH, (0, 0))


def kneeling_board():
    mb = kit.MeshBuilder("Fit_Clemenza_KneelingBoard")
    x, d = 1.02, 0.30
    fit_kit.block(mb, -x + 0.03, x - 0.03, -d + 0.03, d - 0.03, 0.001, 0.022, "wood_cherry", 0.002)
    rings = [(0.0, 0.022), (0.0, 0.038), (0.004, 0.044), (0.012, 0.047), (0.050, 0.052)]
    outline = fit_kit.rectangle(-x, x, -d, d)
    points = []
    for inset, z in rings:
        ring = fit_kit.offset_loop(outline, inset)
        points.append([(px, py, z) for px, py in [*ring, ring[0]]])
    mb.grid(points, fit_kit.run_length([*outline, outline[0]]), [z * 2 for _, z in rings], "wood_cherry")
    mb.polygon(points[-1][:-1], "wood_cherry", x_dir=(1, 0, 0))
    tools.put(fit_kit.finish(mb), AZIMUTH, (0.01, 24.22), PREDELLA)


def spot_lamp():
    """Small black lamp on a bracket on the left rear pilaster, turned to the painting."""
    mb = kit.MeshBuilder("Fit_Clemenza_SpotLamp")
    fit_kit.block(mb, -0.022, 0.022, -0.012, 0.0, -0.05, 0.05, IRON, 0.002)
    ornament.tube(mb, [(0, -0.010, 0.0), (0, -0.075, 0.0), (0.010, -0.092, 0.018)], 0.006, IRON, 8)
    with fit_kit.moved(mb, fit_kit.at(0.030, -0.100, 0.055, turn=70, tilt=62)):
        ornament.turned(mb, [(0.0, -0.060), (0.030, -0.060), (0.036, -0.052), (0.036, 0.040), (0.043, 0.046), (0.043, 0.074), (0.037, 0.074), (0.034, 0.060)], "plastic_black", 24)
        ornament.turned(mb, [(0.035, 0.060), (0.020, 0.064), (0.0, 0.065)], "lamp_lens", 24)
    angle = math.radians(-LAMP_ANGLE)
    plan = np.array([math.sin(angle), math.cos(angle)]) * (tools.BACK_R - PILASTER_D)
    tools.put(fit_kit.finish(mb), AZIMUTH, plan, 3.10, -plan)


def build():
    niche_boards()
    painting()
    steps()
    altar()
    radiant_cross()
    altar_cloth()
    candlesticks()
    kneeling_board()
    spot_lamp()
