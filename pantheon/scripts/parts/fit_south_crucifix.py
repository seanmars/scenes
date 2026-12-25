"""Exedra 225, chapel of the Crucifix: fabric-lined niche, cross, reliquary, block altar, iron candlesticks, arms."""

import math

import numpy as np
from mathutils import Matrix

import kit
import orders
from parts import cladding, fit_kit
from parts import fit_ornament as ornament
from parts import fit_south_kit as tools

AZIMUTH = 225.0
WHITE, GIALLO, BIGIO = "marble_white", "marble_giallo", "marble_bigio"
WALNUT, IRON, GILT, BRONZE = "wood_walnut", "iron_dark", "gilt_bronze_aged", "bronze_patina"
MOIRE, GOLD_CLOTH, LINEN = "moire_ochre", "damask_gold", "linen_white"
PAINTED_WOOD, SILVERED = "wood_polychrome", "steel_brushed"

LOWER_STEP, PREDELLA = 0.15, 0.30
DIE_HALF, DIE_DEPTH = 1.03, 0.76
Z_SOCLE, Z_BASE, Z_DIE, Z_MENSA = 0.48, 0.58, 1.45, 1.50
STILE, RAIL_LOW, RAIL_HIGH = 0.11, 0.12, 0.105

LINING_Y = 0.42
CROSS_Y, CROSS_X = 0.36, 0.02
Z_CROSSBAR, Z_CROSS_TOP = 4.75, 5.30
BAR_HALF, BOARD, BOARD_D = 0.875, 0.165, 0.055
Z_LID = 0.404
PUTTO_X, PUTTO_Y, PUTTO_TURN = 0.190, -0.045, 38.0
LAMP_CUP = (0.006, -0.026, 0.210)


def niche_lining():
    mb = kit.MeshBuilder("Fit_Crucifix_Lining")
    half, sill, seam = tools.NICHE_HALF - 0.006, tools.Z_NICHE_SILL, 3.62
    rise = tools.Z_NICHE_CROWN - tools.Z_NICHE_SPRING
    radius = (half**2 + rise**2) / (2 * rise)

    def head(x):
        return tools.Z_NICHE_CROWN - 0.004 - radius + math.sqrt(radius**2 - x * x)

    webs = np.linspace(-half, half, 17)
    for k, (a, b) in enumerate(zip(webs, webs[1:])):
        y = LINING_Y - 0.0012 * (k % 2)
        for low, high, shift in (((sill, sill), (seam, seam), 0.0), ((seam + 0.002,) * 2, (head(a), head(b)), 0.31)):
            corners = [(a + 0.0008, y, low[0]), (b - 0.0008, y, low[1]), (b - 0.0008, y, high[1]), (a + 0.0008, y, high[0])]
            mb.face(corners, [(x + half + shift, z + shift) for x, _, z in corners], MOIRE)
    backing = [(-half, sill), (half, sill), *((x, head(x)) for x in reversed(webs))]
    mb.polygon([(x, LINING_Y + 0.004, z) for x, z in backing], "wood_beam")
    tools.put_on_back_wall(mb, AZIMUTH)


def cross():
    mb = kit.MeshBuilder("Fit_Crucifix_Cross")
    x, w = CROSS_X, BOARD / 2
    front, back = CROSS_Y - BOARD_D, CROSS_Y
    fit_kit.block(mb, x - w, x + w, front, back, tools.Z_NICHE_SILL + 0.002, Z_CROSS_TOP, WALNUT, 0.004, grain="z")
    for side in (-1, 1):
        x0, x1 = sorted((x + side * w, x + side * BAR_HALF))
        fit_kit.block(mb, x0, x1, front + 0.001, back - 0.001, Z_CROSSBAR - w, Z_CROSSBAR + w, WALNUT, 0.004)
    for z in (tools.Z_NICHE_SILL + 0.30, Z_CROSSBAR + 0.12):
        fit_kit.block(mb, x - 0.05, x + 0.05, back, LINING_Y - 0.002, z - 0.03, z + 0.03, IRON, 0.002)
    tablet(mb, x + 0.004, front)
    tools.put_on_back_wall(mb, AZIMUTH)


def tablet(mb, x, front):
    z0, z1, half, y = Z_CROSSBAR + 0.205, Z_CROSSBAR + 0.447, 0.168, front - 0.018
    outline = [(-half + 0.002, z0), (half, z0 - 0.003), (half - 0.002, z1), (-half, z1 + 0.002)]
    fit_kit.plate(mb, [(x + a, b) for a, b in outline], y, front - 0.001, PAINTED_WOOD, 0.003, grain=(0, 0, 1))
    tools.lettering(mb, [("I·N·R·I", x - 0.006, z0 + 0.070, 0.112)], IRON, y, width=0.285)
    tail = fit_kit.curve([(0.062, 0.074), (0.088, 0.050), (0.122, 0.044), (0.146, 0.049)], 6)
    tools.painted_line(mb, tail + [x, z0], np.linspace(0.012, 0.003, len(tail)), IRON, y - tools.INK_LIFT)
    ornament.ball(mb, (x, y, z1 - 0.012), 0.008, IRON, 5, 10)


def crucified():
    plan, z = (CROSS_X, tools.BACK_R + CROSS_Y - BOARD_D - 0.004), Z_CROSSBAR - 1.53
    for identity, mat in (("wooden_crucifix", PAINTED_WOOD), ("wooden_crucifix_cloth", "gilt_wood")):
        if mesh := fit_kit.sculpture(identity, mat):
            tools.put(mesh, AZIMUTH, plan, z)


def rectangle_plan(x, y):
    return [(-x, y), (-x, -y), (x, -y), (x, y)]


def ring_sweep(mb, x, y, z, profile, mat):
    mb.sweep(profile, [(a, b, z) for a, b in rectangle_plan(x, y)], mat, closed=True)


def casket(mb):
    low, high, z0, z1 = (0.262, 0.105), (0.325, 0.138), 0.062, 0.360
    for x in (-0.225, 0.225):
        for y in (-0.075, 0.075):
            ornament.ball(mb, (x, y, 0.022), 0.034, "marble_black", 8, 14, 0.64)
    base = [(0.0, 0.0), (0.030, 0.0), (0.030, 0.010), *orders.cyma_reversa((0.028, 0.010), (0.006, 0.022), 6), (0.0, 0.024)]
    ring_sweep(mb, *low, 0.038, base, WALNUT)
    mb.polygon([(x, y, 0.038) for x, y in rectangle_plan(low[0] + 0.03, low[1] + 0.03)], WALNUT, flip=True)
    casket_walls(mb, low, high, z0, z1)
    casket_front(mb, low, high, z0, z1)
    crown = [(0.0, 0.0), (0.004, 0.0), *orders.cyma_recta((0.004, 0.004), (0.030, 0.026), 8), (0.034, 0.026), (0.034, 0.040), (0.026, 0.044), (0.0, 0.044)]
    ring_sweep(mb, *high, z1, crown, WALNUT)
    mb.polygon([(x, y, z1 + 0.044) for x, y in rectangle_plan(*high)], WALNUT, x_dir=(1, 0, 0))


def casket_walls(mb, low, high, z0, z1):
    lower_ring, upper_ring = rectangle_plan(*low), rectangle_plan(*high)
    for k in (0, 2, 3):
        after = (k + 1) % 4
        points = [(*lower_ring[k], z0), (*lower_ring[after], z0), (*upper_ring[after], z1), (*upper_ring[k], z1)]
        along = 0 if k == 3 else 1
        mb.face(points, [(p[along], p[2]) for p in points], WALNUT)


def casket_front(mb, low, high, z0, z1):
    """Sloping front: dark rails, gold bead and the glass before the dark inside."""

    def corner(side, share, margin_x, margin_z, d):
        t = margin_z if share == 0 else 1 - margin_z
        half = low[0] + (high[0] - low[0]) * t - margin_x
        return side * half, -(low[1] + (high[1] - low[1]) * t) - d, z0 + (z1 - z0) * t

    def ring(margin_x, margin_z, d):
        return [corner(side, share, margin_x, margin_z, d) for side, share in ((-1, 0), (1, 0), (1, 1), (-1, 1))]

    rings = [ring(*r) for r in [(0.0, 0.0, 0.0), (0.020, 0.070, 0.0), (0.021, 0.075, 0.005), (0.028, 0.100, 0.006), (0.031, 0.110, 0.0), (0.031, 0.110, -0.005)]]
    for outer, inner, mat in zip(rings, rings[1:], (WALNUT, GILT, GILT, GILT, WALNUT)):
        for k in range(4):
            points = [outer[k], outer[(k + 1) % 4], inner[(k + 1) % 4], inner[k]]
            mb.face(points, [(p[0] + p[1], p[2] + p[1]) for p in points], mat)
    mb.face(rings[-1], [(0.04 * p[0], 0.04 * p[2]) for p in rings[-1]], "marble_black")


def lid_scroll(mb, side):
    """Silvered S-scroll of the lid: rolled up at the end, rising to the middle."""
    centre = (0.262, 0.044)
    coil = fit_kit.spiral(centre, 0.008, 0.036, -40, 1.45, 46)
    rise = fit_kit.curve([coil[-1], (0.232, 0.012), (0.175, 0.022), (0.125, 0.075), (0.070, 0.118), (0.0, 0.128)], 7)
    path = np.vstack([coil, rise[1:]]) * [side, 1]
    normal = fit_kit.left_of(path)
    rings = []
    for p, n in zip(path, normal):
        a, b = p - n * 0.007, p + n * 0.007
        rings.append([(a[0], -0.075, a[1]), (b[0], -0.075, b[1]), (b[0], 0.075, b[1]), (a[0], 0.075, a[1])])
    ornament.skin(mb, rings, SILVERED)
    ornament.tube(mb, [(side * centre[0], -0.082, centre[1]), (side * centre[0], 0.070, centre[1])], 0.012, SILVERED, 12)
    for offset in (-0.0075, 0.0075):
        ornament.tube(mb, [(x, -0.076, z) for x, z in (path + normal * offset)[::2]], 0.0028, GILT, 5)


def lid_board(mb):
    """Silvered board that closes the space under the two scrolls."""
    half = fit_kit.curve([(0.232, 0.004), (0.175, 0.016), (0.125, 0.068), (0.070, 0.111), (0.0, 0.121)], 6)
    outline = [(-0.232, 0.0), (0.232, 0.0), *half, *((-x, z) for x, z in half[-2::-1])]
    fit_kit.plate(mb, outline, -0.060, 0.060, SILVERED, 0.003, back=True)


def symmetric(points, per_span=5):
    """Closed outline from its right half, listed bottom to top."""
    half = fit_kit.curve(points, per_span)
    return np.vstack([half, (half * [-1, 1])[-2:0:-1]])


def cartouche(mb):
    with fit_kit.moved(mb, fit_kit.at(y=-0.074, z=0.052)):
        fit_kit.plate(mb, symmetric([(0, -0.052), (0.030, -0.034), (0.040, 0.0), (0.034, 0.034), (0.0, 0.044)]), -0.014, 0.0, GILT, 0.005)
        fit_kit.rail(mb, symmetric([(0, -0.049), (0.027, -0.032), (0.036, 0.0), (0.031, 0.031), (0.0, 0.040)]), [(0.013, 0.0), (0.018, 0.002), (0.018, 0.005), (0.012, 0.007)], GILT)
        with fit_kit.moved(mb, fit_kit.at(y=-0.017, z=-0.030)):
            ornament.turned(mb, [(0.010, 0.0), (0.010, 0.004), (0.005, 0.008), (0.0045, 0.022), (0.007, 0.025), (0.004, 0.029), (0.004, 0.044), (0.009, 0.048), (0.009, 0.051), (0.003, 0.054), (0.0, 0.066)], GILT, 14)
        for side in (-1, 1):
            for path in ([(0, -0.052), (0.030, -0.050), (0.050, -0.020), (0.040, 0.006)], [(0.012, 0.048), (0.040, 0.052), (0.058, 0.030), (0.044, 0.018)]):
                ornament.frond(mb, fit_kit.curve(np.array(path) * [side, 1], 5), 0.010, 0.020, GILT, lobes=2)
        for tilt in (-62, -38, 38, 62):
            with fit_kit.moved(mb, fit_kit.at(roll=tilt)):
                ornament.tube(mb, [(0, -0.004, 0.030), (0, -0.004, 0.118)], 0.0042, GILT, 6)
                ornament.petal(mb, (0, 0.090), (0, 0.138), 0.012, 0.010, GILT, lobes=2)


def plume(mb):
    """Two pairs of large curled leaves with a bud between them."""
    for side in (-1, 1):
        for bend, height, width in ((0.055, 0.128, 0.026), (0.030, 0.105, 0.020)):
            points = [(0.006, -0.030, 0.0), (bend, -0.045, height * 0.45), (bend * 1.1, -0.060, height * 0.88), (bend + 0.012, -0.095, height), (bend + 0.020, -0.112, height * 0.80)]
            spine = fit_kit.curve([(side * x, y, z) for x, y, z in points], 5)
            ornament.blade(mb, spine, width, GILT, across=(side * 0.55, 0.83, 0), fold=0.4)
    for lean in (-0.022, 0.0, 0.022):
        spine = fit_kit.curve([(lean * 0.4, -0.040, 0), (lean, -0.060, 0.045), (lean * 0.5, -0.062, 0.092)], 5)
        ornament.blade(mb, spine, 0.013, GILT, fold=0.5)


def palm_twigs(mb, z):
    for side in (-1, 1):
        stem = fit_kit.curve([(side * -0.010, 0.0, -0.030), (side * 0.045, 0.0, 0.004), (side * 0.090, 0.0, 0.022), (side * 0.128, 0.0, 0.012)], 5) + [0, 0, z]
        ornament.tube(mb, stem, 0.0026, GILT, 5)
        for k, t in enumerate(np.linspace(0.18, 0.96, 9)):
            base = stem[int(t * (len(stem) - 1))]
            for up in (-1, 1):
                tip = base + [side * 0.030, 0.006 * (-1) ** k, up * (0.026 - 0.012 * t)]
                bend = (base + tip) / 2 + [0, 0, up * 0.006]
                ornament.blade(mb, fit_kit.curve([base, bend, tip], 3), 0.0062, GILT, across=(0, 0, 1), fold=0.3)


def lamp_lid(mb, side):
    """Bell-shaped lid with a small wreath over the lamp cup that a putto holds."""
    a, (cup_x, cup_y, top) = math.radians(PUTTO_TURN), LAMP_CUP
    x = side * (PUTTO_X + cup_x * math.cos(a) - cup_y * math.sin(a))
    y = PUTTO_Y + cup_x * math.sin(a) + cup_y * math.cos(a)
    bell = [(0.005, -0.003), (0.005, 0.016), (0.030, 0.019), (0.033, 0.024), (0.031, 0.028), (0.018, 0.038), (0.007, 0.047), (0.0045, 0.054), (0.0, 0.058)]
    ornament.turned(mb, [(r, top + z) for r, z in bell], GILT, 20, centre=(x, y))
    centre = top + 0.073
    wreath = tools.oval(0.016, 0.016, (x, centre), 18)
    ornament.tube(mb, [(b, y, z) for b, z in wreath[:-1]], 0.0028, GILT, 5, closed=True)
    ornament.tube(mb, [(x, y, top + 0.054), (x, y, centre + 0.012)], 0.0018, GILT, 5)
    with fit_kit.moved(mb, fit_kit.at(x, y - 0.0015, centre)):
        for k in range(12):
            t = 2 * math.pi * k / 12
            root, tip = np.array([math.cos(t), math.sin(t)]), np.array([math.cos(t + 0.45), math.sin(t + 0.45)])
            ornament.petal(mb, root * 0.016, tip * 0.0235, 0.0035, 0.0025, GILT, steps=3, across=3)


def mirrored_mesh(mesh):
    """Copy that is mirrored in the plane x = 0."""
    copy = mesh.copy()
    copy.name = f"{mesh.name}_mirrored"
    copy.transform(Matrix.Scale(-1, 4, (1, 0, 0)))
    copy.flip_normals()
    return copy


def reliquary():
    putto = fit_kit.sculpture("reliquary_putto", GILT)
    mb = kit.MeshBuilder("Fit_Reliquary")
    casket(mb)
    fit_kit.block(mb, -0.318, 0.318, -0.128, 0.128, Z_LID, Z_LID + 0.034, GILT, 0.003)
    with fit_kit.moved(mb, fit_kit.at(y=-0.010, z=Z_LID + 0.036)):
        for side in (-1, 1):
            lid_scroll(mb, side)
            if putto:
                lamp_lid(mb, side)
        lid_board(mb)
        cartouche(mb)
        with fit_kit.moved(mb, fit_kit.at(z=0.122)):
            plume(mb)
        ornament.tube(mb, [(0, -0.030, 0.11), (0, -0.030, 0.300)], 0.006, GILT, 8)
        palm_twigs(mb, 0.335)
        with fit_kit.moved(mb, fit_kit.at(y=-0.028)):
            tools.monogram(mb, 0.345, 0.072, GILT)
    y, z = tools.BACK_R + 0.128, tools.Z_NICHE_SILL + 0.001
    tools.put(fit_kit.finish(mb), AZIMUTH, (0.0, y), z)
    if putto:
        a = math.radians(PUTTO_TURN)
        for side, mesh in ((1, putto), (-1, mirrored_mesh(putto))):
            tools.put(mesh, AZIMUTH, (side * PUTTO_X, y - 0.010 + PUTTO_Y), z + Z_LID + 0.035, (side * math.sin(a), -math.cos(a)))


def altar_path(half, depth):
    return fit_kit.three_sides(half, -depth, 0.0)


def altar_side(side, half, depth):
    """Wall plane of a short end; s runs from 0 to depth in the viewer's direction."""
    return cladding.flat((side * half, 0 if side < 0 else -depth, 0), (0, side, 0))


def altar():
    c = cladding.Cladding("Fit_Crucifix_Altar")
    w, d = DIE_HALF, DIE_DEPTH
    socle(c, w + 0.055, d + 0.055)
    base = [(0.055, 0.0), (0.075, 0.0), (0.078, 0.003), (0.078, 0.046), *orders.cyma_reversa((0.072, 0.046), (0.014, 0.088), 8), (0.008, 0.088), (0.008, 0.098), (0.0, 0.100)]
    c.course(base, altar_path(w, d), Z_SOCLE, WHITE)
    framed_slab(c, cladding.flat((0, -d, 0), (1, 0, 0)), (-w, w, Z_BASE, Z_DIE), "art_altar_225_tavola")
    for side in (-1, 1):
        framed_slab(c, altar_side(side, w, d), (0.0, d, Z_BASE, Z_DIE))
    fit_kit.block(c.mb, -w - 0.075, w + 0.075, -d - 0.075, 0.0, Z_DIE, Z_MENSA, WHITE, 0.005, skip="Y")
    gradine(c)
    tools.put(fit_kit.finish(c.mb), AZIMUTH, (0, tools.BACK_R))


def socle(c, w, d):
    path = altar_path(w, d)
    c.course([(-0.030, 0.0), (-0.030, 0.105)], path, PREDELLA, BIGIO)
    c.course([(-0.030, 0.105), (-0.006, 0.105), (-0.003, 0.108), (-0.003, 0.180)], path, PREDELLA, GIALLO)
    for side in (-1, 1):
        x0, x1 = sorted((side * w, side * (w - 0.075)))
        fit_kit.block(c.mb, x0, x1, -d, -d + 0.14, PREDELLA, Z_SOCLE, GIALLO, 0.003, skip="Yz")


def framed_slab(c, surface, rect, art=None):
    """White stiles and rails with a mitred bead round one large slab."""
    s0, s1, z0, z1 = rect
    a, b, low, high = s0 + STILE, s1 - STILE, z0 + RAIL_LOW, z1 - RAIL_HIGH
    joint = 0.0015
    for piece in ((s0, s1, z0, low), (s0, s1, high, z1), (s0, a, low, high), (b, s1, low, high)):
        c.frame(surface, piece, [(0.0, -0.004), (joint, 0.0)], WHITE)
        c.field(surface, cladding.inset(piece, joint), 0.0, WHITE)
    c.frame(surface, (a, b, low, high), [(0.0, 0.0), (0.004, 0.005), (0.011, 0.005), (0.018, -0.006)], WHITE)
    s0, s1, z0, z1 = cladding.inset((a, b, low, high), 0.018)
    if art:
        c.mb.picture([surface.point(s, z, -0.006) for s, z in ((s0, z0), (s1, z0), (s1, z1), (s0, z1))], art)
    else:
        c.field(surface, (s0, s1, z0, z1), -0.006, "marble_portasanta")


def gradine(c):
    half, depth, top = 0.90, 0.20, Z_MENSA + 0.170
    front = cladding.flat((0, -depth, 0), (1, 0, 0))
    for a, b in cladding.divisions(-half, half, 2):
        c.slab(front, (a, b, Z_MENSA, top), "marble_pavonazzetto", base=-0.006, d=0.006)
    for side in (-1, 1):
        c.field(altar_side(side, half, depth), (0.0, depth, Z_MENSA, top), -0.003, "marble_pavonazzetto")
    fit_kit.block(c.mb, -half - 0.022, half + 0.022, -depth - 0.022, 0.0, top, top + 0.048, WHITE, 0.007, skip="Y")


def capsule_arm(mb, angle, length):
    """Flat arm with raised borders that ends in a trefoil capsule with a rosette and a point."""
    with fit_kit.moved(mb, fit_kit.at(roll=angle)):
        w, end = 0.0235, length - 0.050
        section = [(-w, 0.0), (-w, 0.018), (-w + 0.005, 0.021), (-w + 0.009, 0.015), (0.0, 0.017), (w - 0.009, 0.015), (w - 0.005, 0.021), (w, 0.018), (w, 0.0)]
        mb.grid([[(x, -d, z) for x, d in section] for z in (0.0, end)], fit_kit.run_length(section), [0.0, end], BRONZE)
        tip = [(-0.021, end - 0.010), (0.021, end - 0.010), (0.034, end + 0.006), (0.033, end + 0.024), (0.018, end + 0.036), (0.0, end + 0.052), (-0.018, end + 0.036), (-0.033, end + 0.024), (-0.034, end + 0.006)]
        fit_kit.plate(mb, tip, -0.025, 0.0, BRONZE, 0.005)
        with fit_kit.moved(mb, fit_kit.at(y=-0.024, z=end + 0.013)):
            ornament.rosette(mb, 0.022, 0.008, BRONZE, 6)


def bronze_cross():
    mb = kit.MeshBuilder("Fit_Crucifix_AltarCross")
    for angle, length in ((0, 0.200), (90, 0.190), (180, 0.205), (270, 0.190)):
        capsule_arm(mb, angle, length)
    for angle in (45, 135, 225, 315):
        for k in range(5):
            a = math.radians(angle + 15 * (k - 2))
            ray, reach = np.array([math.cos(a), math.sin(a)]), 0.118 - 0.012 * abs(k - 2)
            ornament.petal(mb, ray * 0.030, ray * reach, 0.011, 0.013, BRONZE, steps=5)
    tools.put(fit_kit.finish(mb), AZIMUTH, (-0.02, tools.BACK_R - DIE_DEPTH + 0.0065), 1.035)


def altar_cloths():
    mb = kit.MeshBuilder("Fit_Crucifix_Cloths")
    w, d, rear = DIE_HALF + 0.078, DIE_DEPTH + 0.078, -0.225
    white, gold = Z_MENSA + 0.004, Z_MENSA + 0.008
    hem = tools.Hanging((-w - 0.008, -d), (w + 0.008, -d), white, 0.055, 11, 0.003, 0.002)
    hem.cloth(mb, LINEN)
    hem.lace(mb, LINEN, 0.030, 0.022)
    for side in (-1, 1):
        long_side = tools.Hanging(*[(side * w, rear), (side * w, -d + 0.16)][::-side], white, 0.42, 12 + side, 0.024, 0.003)
        long_side.cloth(mb, LINEN, rows=12)
        long_side.lace(mb, LINEN)
        tools.Hanging(*[(side * (w + 0.006), rear), (side * (w + 0.006), -d - 0.006)][::-side], gold, 0.085, 15 + side, 0.012, 0.010).cloth(mb, GOLD_CLOTH)
    corners = [(-w - 0.008, -d - 0.006), (w + 0.008, -d - 0.006), (w + 0.008, rear), (-w - 0.008, rear)]
    mb.polygon([(x, y, gold) for x, y in corners], GOLD_CLOTH, x_dir=(1, 0, 0))
    tools.Hanging((-w - 0.014, -d - 0.006), (w + 0.014, -d - 0.006), gold, 0.050, 17, 0.004, 0.003).cloth(mb, GOLD_CLOTH)
    tools.put_on_back_wall(mb, AZIMUTH)


def flared_foot(mb, profile):
    """Square foot that narrows to the stem. profile: (half width, z)."""
    for k in range(4):
        with fit_kit.moved(mb, fit_kit.at(turn=90 * k)):
            mb.grid([[(-r, -r, z), (r, -r, z)] for r, z in profile], np.array([[-r, r] for r, _ in profile]), cladding.cumulative(profile), IRON)


def toothed_pan(mb, p):
    fit_kit.block(mb, -p, p, -p, p, 0.692, 0.700, IRON, 0.0015)
    teeth = [(-p, 0.703)]
    for k in range(6):
        x = -p + 2 * p * (k + 0.5) / 6
        teeth += [(x - 0.0055, 0.717), (x + 0.0055, 0.717), (x + 0.0086, 0.703)]
    outline = [(-p, 0.693), (p, 0.693), *reversed(teeth)]
    for k in range(4):
        with fit_kit.moved(mb, fit_kit.at(turn=90 * k)):
            fit_kit.plate(mb, outline, -p, -p + 0.004, IRON, 0.0006, back=True)


def iron_candlestick_mesh():
    mb = kit.MeshBuilder("Fit_Crucifix_Candlestick")
    s = 0.0125
    flared_foot(mb, [(0.078, 0.0), (0.078, 0.006), (0.050, 0.020), (0.026, 0.044), (s + 0.002, 0.066), (s, 0.072)])
    fit_kit.block(mb, -s, s, -s, s, 0.060, 0.700, IRON, 0.002, grain="z", skip="zZ")
    fit_kit.block(mb, -0.021, 0.021, -0.021, 0.021, 0.350, 0.366, IRON, 0.003)
    toothed_pan(mb, 0.052)
    return fit_kit.finish(mb)


def candlesticks():
    stick = iron_candlestick_mesh()
    places = [(-1.00, 0.33, 4, 0.175), (-0.52, 0.37, -7, 0.160), (0.33, 0.36, 5, 0.168), (0.98, 0.32, -3, 0.182)]
    for index, (x, y, turn, length) in enumerate(places, 1):
        candle = kit.MeshBuilder(f"Fit_Crucifix_Candle{index}")
        ornament.candle(candle, 0, 0, 0.700, 0.700 + length, 0.034, segments=28)
        front = (math.sin(math.radians(turn)), -math.cos(math.radians(turn)))
        for mesh in (stick, fit_kit.finish(candle)):
            tools.put(mesh, AZIMUTH, (x, tools.BACK_R - y), Z_MENSA + 0.009, front, name=f"{mesh.name}_{index}")


def steps():
    c = cladding.Cladding("Fit_Crucifix_Steps")
    back = tools.BACK_R
    with fit_kit.moved(c.mb, fit_kit.at(y=back)):
        tools.marble_step(c, 3.60, 22.98 - back, -0.02, 0.0, LOWER_STEP, WHITE, columns=5)
        tools.marble_step(c, 1.50, 23.62 - back, -0.01, LOWER_STEP, PREDELLA - LOWER_STEP, WHITE)
        old = cladding.flat((0, 0, PREDELLA + 0.0015), (1, 0, 0), (0, 1, 0))
        for k, (a, b) in enumerate(((-1.12, -0.42), (-0.42, 0.40), (0.40, 1.10))):
            c.field(old, (a + 0.002, b - 0.002, -1.62 + 0.02 * k, -DIE_DEPTH - 0.05), 0.0, "marble_weathered")
    tools.put(fit_kit.finish(c.mb), AZIMUTH, (0, 0))


def build():
    niche_lining()
    cross()
    crucified()
    reliquary()
    steps()
    altar()
    bronze_cross()
    altar_cloths()
    candlesticks()
