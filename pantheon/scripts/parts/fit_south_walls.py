"""Side walls of the two brick exedrae: canvases, the Braschi plaque, the bronze tablet of Clement XI and the doorway below it."""

import math

import numpy as np

import kit
import orders
from parts import fit_kit
from parts import fit_ornament as ornament
from parts import fit_south_kit as tools

CLEMENZA, CRUCIFIX = 135.0, 225.0
LEFT, RIGHT = -1, 1
WHITE, WALNUT, IRON, BLACK = "marble_white", "wood_walnut", "iron_dark", "marble_black"
BRONZE, GILT = "bronze_dark", "gilt_bronze_aged"

BRASCHI = [
    ("D · O · M", 1.75), "HEIC IN TEMPLO SVÆ DIACONIÆ SITA SVNT PRÆCORDIA", "ROMVALDI S·R·E·CARD·BRASCHI DE HONESTIS", "PII·VI·P·M·EX SORORE NEPOTIS·",
    "BREVIVM A SECRETIS·", "ORDINIS HIEROSOL·IN VRBE MAGNI PRIORIS·", "SS·BASIL·VATIC·ARCHIPRESBITERI·", "VIRI ANIMI FORTITVDINE·RELIGIONE·",
    "MORVM CANDORE ET COMITATE·NVLLI SECVNDI·", "QVI VIXIT ANNOS LXIII·MENS IX·DIES XI·", "OBIIT ROMÆ PRID·KAL·MAIAS AN·MDCCCXVII·", "ORATE PRO EO",
]
CLEMENS = [
    ("CLEMENS XI · PONT MAX", 1.5), "CELEBERRIMA HAC AEDE A TEMPORIS INIVRIIS VINDICATA", "NOVISQVE E MARMORE IMAGINIBVS INSIGNITER EXCVLTA",
    "ARAM MAXIMAM IN HONOREM S. MARIAE AD MARTYRES LONGE MAGNIFICENTIOREM", "EXCITANDAM DESIGNAVERAT", "IPSIVS TAMEN OBITV INTERCEDENTE",
    "EAM NICOLAVS IVDICE S. P. A. PRAEFECTVS CVI ASSIGNATA IN SVMPTVS PECVNIA", "AB EODEM PONTIFICE TOTIVS OPERIS PERFICIENDI MVNVS",
    "FVERAT DEMANDATVM EXPLERI CVRAVIT", "ET EX IVSSV", ("INNOCENTII XIII · P · M.", 1.25), "FELICITER SEDENTIS MONVMENTVM POSVIT", "ANNO SALVTIS MDCCXXIII.",
]


def covering_uv(art, aspect):
    """Middle part of a registered picture that fills a field of this aspect ratio (width / height) without distortion."""
    share = aspect / next(entry["aspect"] for entry in kit.REGISTERED if entry["name"] == art)
    u, v = (1 - min(share, 1.0)) / 2, (1 - min(1 / share, 1.0)) / 2
    return [(u, v), (1 - u, v), (1 - u, 1 - v), (u, 1 - v)]


def canvas(name, azimuth, side, half, z0, z1, art):
    mb = kit.MeshBuilder(name)
    bar, front = 0.042, -0.055
    corner = [(0.0, 0.0), (0.0, 0.004), (0.012, 0.010), (0.020, 0.010), (0.024, 0.004), (0.026, 0.0)]
    for x0, x1, a, b, grain in ((-half, half, z0, z0 + bar, "x"), (-half, half, z1 - bar, z1, "x"), (-half, -half + bar, z0 + bar, z1 - bar, "z"), (half - bar, half, z0 + bar, z1 - bar, "z")):
        fit_kit.block(mb, x0, x1, front, -0.002, a, b, WALNUT, 0.004, grain=grain)
    fit_kit.rail(mb, fit_kit.rectangle(-half + 0.010, half - 0.010, z0 + 0.010, z1 - 0.010), corner, WALNUT, y=front)
    x, low, high = half - bar + 0.002, z0 + bar - 0.002, z1 - bar + 0.002
    corners = [(a, front + 0.016, b) for a, b in fit_kit.rectangle(-x, x, low, high)]
    mb.face(corners, covering_uv(art, 2 * x / (high - low)), art)
    tools.put_on_side_wall(fit_kit.finish(mb), azimuth, side)


BRASCHI_HALF, Z_BRASCHI, BORDER = 0.80, (0.95, 1.92), 0.09
BRASCHI_FRONT, FIELD_SUNK = -0.125, 0.008
LUNETTE_X, LUNETTE_R = -0.02, 0.215


def braschi_plaque():
    mb = kit.MeshBuilder("Fit_Braschi_Plaque")
    w, (z0, z1), y = BRASCHI_HALF, Z_BRASCHI, BRASCHI_FRONT
    arch = tools.oval(LUNETTE_R, 0.245, (LUNETTE_X, z1), 28, 0, 180)
    outline = [(-w, z0), (w, z0), (w, z1), *arch, (-w, z1)]
    loop = np.array(outline)
    rings = [(0.0, -0.022), (0.0, y + 0.006), (0.002, y + 0.002), (0.006, y)]
    points = [[(x, d, z) for x, z in np.vstack([ring, ring[:1]])] for ring, d in ((fit_kit.offset_loop(loop, amount), d) for amount, d in rings)]
    mb.grid(points, fit_kit.run_length(np.vstack([loop, loop[:1]])), [-d for _, d in rings], WHITE)
    field = fit_kit.rectangle(-w + BORDER, w - BORDER, z0 + BORDER, z1 - BORDER)
    mb.polygon(points[-1][:-1], WHITE, holes=[[(x, y, z) for x, z in field]], x_dir=(1, 0, 0))
    step = [(0.0, 0.0), (-0.003, 0.003), (-0.003, 0.007), (-FIELD_SUNK, 0.014)]
    fit_kit.rail(mb, field, step, WHITE, y=y)
    sunk = fit_kit.offset_loop(np.array(field), 0.014)
    mb.polygon([(x, y + FIELD_SUNK, z) for x, z in sunk], WHITE, x_dir=(1, 0, 0), uv_offset=(0.7, 0.3))
    for inset in (0.012, 0.022):
        tools.painted_line(mb, tools.oval(LUNETTE_R - inset, 0.245 - inset, (LUNETTE_X, z1), 28, 0, 180), 0.0035, "marble_bigio", y - tools.INK_LIFT)
    cardinal_arms(mb, LUNETTE_X, z1 - 0.055, y)
    lines = tools.text_block(BRASCHI, z1 - BORDER - 0.018, 0.0600, 0.0305)
    tools.lettering(mb, [(text, x - 0.03, z, h) for text, x, z, h in lines], BLACK, y + FIELD_SUNK, width=1.16)
    for x in (-0.46, 0.47):
        fit_kit.block(mb, x - 0.03, x + 0.03, y + 0.004, 0.0, z0 - 0.022, z0, IRON, 0.003)
        fit_kit.block(mb, x - 0.02, x + 0.02, -0.024, 0.0, z0 - 0.10, z0, IRON, 0.002)
    loose_cable(mb, BRASCHI_HALF + 0.035, z0 + 0.36)
    tools.put_on_side_wall(fit_kit.finish(mb), CLEMENZA, RIGHT)


def loose_cable(mb, x, z):
    """White lamp cable that hangs from a small black holder beside the plaque."""
    fit_kit.block(mb, x - 0.030, x + 0.030, -0.150, 0.0, z + 0.052, z + 0.060, IRON, 0.002)
    with fit_kit.moved(mb, fit_kit.at(x, -0.120, z + 0.020, tilt=90)):
        ornament.turned(mb, [(0.0, -0.045), (0.022, -0.045), (0.026, -0.035), (0.026, 0.035), (0.020, 0.045), (0.0, 0.045)], "plastic_black", 20)
    hang = [(x, -0.160, z + 0.016), (x - 0.030, -0.190, z + 0.010), (x - 0.070, -0.185, z - 0.070), (x - 0.085, -0.165, z - 0.230), (x - 0.060, -0.150, z - 0.480), (x + 0.010, -0.080, z - 0.800), (x + 0.050, -0.020, z - 1.150), (x + 0.060, -0.012, 0.010)]
    ornament.tube(mb, fit_kit.curve(hang, 8), 0.0045, "stucco_white", 8)


def cardinal_arms(mb, x, z, y):
    """Blackened line engraving: oval shield under a cardinal's hat with hanging tassels."""

    def line(points, width=0.0032, per_span=6):
        tools.painted_line(mb, fit_kit.curve(points, per_span) + [x, z], width, BLACK, y - tools.INK_LIFT)

    def ring(rx, rz, centre, width=0.003):
        tools.painted_line(mb, tools.oval(rx, rz, centre, 32) + [x, z], width, BLACK, y - tools.INK_LIFT)

    for rx, width in ((0.040, 0.004), (0.050, 0.0022)):
        ring(rx, rx * 1.65, (0.0, 0.080), width)
    ring(0.044, 0.011, (0.004, 0.198), 0.0045)
    line([(-0.024, 0.200), (-0.020, 0.216), (0.004, 0.220), (0.028, 0.216), (0.032, 0.200)], 0.004)
    line([(-0.030, 0.108), (0.030, 0.092)], 0.003)
    line([(-0.034, 0.090), (0.034, 0.074)], 0.003)
    for k in (-1, 0, 1):
        ring(0.0030, 0.0030, (k * 0.014, 0.0915 - k * 0.004), 0.0030)
    for side in (-1, 1):
        line([(side * 0.036, 0.194), (side * 0.062, 0.182), (side * 0.054, 0.168), (side * 0.066, 0.150), (side * 0.070, 0.110), (side * 0.076, 0.060)], 0.0035)
        line([(side * 0.018, 0.150), (side * 0.036, 0.158), (side * 0.046, 0.146)], 0.003)
        for row, count in ((0.056, 1), (0.026, 2), (-0.004, 3)):
            for k in range(count):
                cx = side * (0.076 + 0.006 * count) + (k - (count - 1) / 2) * 0.021
                line([(cx, row + 0.020), (cx, row + 0.008)], 0.0022, 2)
                tools.painted_line(mb, np.array([(cx, row + 0.010), (cx, row + 0.003), (cx, row - 0.008)]) + [x, z], [0.004, 0.009, 0.011], BLACK, y - tools.INK_LIFT)


TABLET = [(0.0, -0.500), (0.26, -0.515), (0.48, -0.465), (0.62, -0.360), (0.665, -0.220), (0.630, -0.070), (0.690, 0.080), (0.790, 0.230), (0.850, 0.390), (0.815, 0.480), (0.715, 0.485), (0.590, 0.415), (0.440, 0.360), (0.280, 0.390), (0.130, 0.450), (0.0, 0.465)]
Z_TABLET = 2.92


def tablet_frame(mb, path):
    """Rolled strapwork border with a gilt ridge."""
    channel = [(0.018, 0.034), (0.030, 0.022), (0.048, 0.018), (0.056, 0.006), (0.050, -0.008), (0.030, -0.014), (0.026, -0.026), (0.034, -0.038), (0.026, -0.050), (0.0, -0.052)]
    fit_kit.rail(mb, path, channel, BRONZE)
    ridge = path + fit_kit.left_of(path) * 0.004
    ornament.tube(mb, [(x, -0.054, z) for x, z in ridge[::2]], 0.0085, GILT, 6, closed=True)


def gadroons(mb, half, side, start, end, count):
    """Band of slanting swollen ribs outside the frame, wider toward the horn of the cartouche."""
    lengths = fit_kit.run_length(half) / fit_kit.run_length(half)[-1]
    tangent, outward = fit_kit.tangents(half), -fit_kit.left_of(half)
    for k, share in enumerate(np.linspace(start, end, count)):
        p, t, n = (np.array([np.interp(share, lengths, field[:, axis]) for axis in (0, 1)]) for field in (half, tangent, outward))
        size = 0.050 + 0.040 * k / count
        rib = np.array([p + n * 0.004 - t * size * 0.35, p + n * size * 0.55 - t * size * 0.05, p + n * size * 1.05 + t * size * 0.55])
        with fit_kit.moved(mb, fit_kit.at(y=-0.012)):
            ornament.frond(mb, fit_kit.curve(rib * [side, 1], 5), 0.021, 0.036, GILT if k % 3 == 1 else BRONZE)


def ribbon_row(mb, half):
    """Wavy ribbons and gadroons along the lower edge, gilded on the ridges, turned outward on both sides of a shell."""
    random = np.random.default_rng(1723)
    with fit_kit.moved(mb, fit_kit.at(0, -0.040, -0.560, roll=180)):
        ornament.shell(mb, 0.085, 0.045, GILT, 7, 190)
    for side in (-1, 1):
        for k, x in enumerate((0.115, 0.235, 0.350, 0.455, 0.545)):
            size = (1.12 - 0.08 * k) * random.uniform(0.9, 1.1)
            edge = float(np.interp(x, half[:30, 0], half[:30, 1]))
            for across, mat, width, lift in ((0.0, BRONZE, 0.050, 0.050), (0.058, GILT, 0.030, 0.042), (0.030, GILT, 0.016, 0.066)):
                wave = np.array([(-0.050, 0.070), (-0.012, 0.045), (0.000, 0.000), (0.026, -0.050), (0.070, -0.066), (0.088, -0.040)])
                path = fit_kit.curve((wave * size + [x + across, edge]) * [side, 1], 5)
                with fit_kit.moved(mb, fit_kit.at(y=-0.028)):
                    ornament.frond(mb, path, width * size, lift, mat, lobes=2 if width > 0.02 else 0)


def tablet_ornament(mb, side):
    flip = np.array([side, 1.0])

    def scroll(centre, r, start, turns, tail, thick, mat):
        coil = fit_kit.spiral(centre, 0.010, r, start, turns, 26)
        path = np.vstack([coil, fit_kit.curve([coil[-1], *tail], 6)[1:]]) * flip
        ornament.tube(mb, [(x, -0.045 - 0.018 * (1 - i / len(path)), z) for i, (x, z) in enumerate(path)], np.linspace(thick, thick * 0.45, len(path)), mat, 9)

    scroll((0.790, 0.420), 0.062, 200, -1.35, [(0.690, 0.425), (0.560, 0.385), (0.430, 0.365)], 0.024, BRONZE)
    scroll((0.600, -0.300), 0.052, -30, 1.3, [(0.660, -0.180), (0.625, -0.060), (0.665, 0.030)], 0.020, GILT)
    scroll((0.330, 0.450), 0.045, 250, 1.2, [(0.370, 0.420), (0.470, 0.375)], 0.016, GILT)
    with fit_kit.moved(mb, fit_kit.at(side * 0.225, -0.035, 0.425, roll=side * 28)):
        ornament.shell(mb, 0.115, 0.040, BRONZE, 7, 190)
    for path, width, mat in (
        ([(0.640, -0.050), (0.710, -0.020), (0.760, 0.010), (0.800, 0.000)], 0.032, GILT),
        ([(0.640, -0.080), (0.700, -0.090), (0.735, -0.130), (0.720, -0.180)], 0.026, BRONZE),
        ([(0.560, -0.420), (0.630, -0.440), (0.690, -0.410), (0.720, -0.350)], 0.030, GILT),
        ([(0.480, 0.390), (0.560, 0.450), (0.650, 0.470), (0.720, 0.520)], 0.030, BRONZE),
    ):
        with fit_kit.moved(mb, fit_kit.at(y=-0.030)):
            ornament.frond(mb, fit_kit.curve(path, 6) * flip, width, 0.034, mat, lobes=4)


def key(mb, side):
    """Key of St Peter: ring bow above, stem and bit below, laid behind the papal shield."""
    with fit_kit.moved(mb, fit_kit.at(y=-0.030 - 0.006 * side, z=0.0, roll=38 * side)):
        ornament.tube(mb, [(0, 0, -0.200), (0, 0, 0.175)], 0.0095, GILT, 8)
        bow = tools.oval(0.034, 0.030, (0.0, 0.205), 18)
        ornament.tube(mb, [(x, 0, z) for x, z in bow[:-1]], 0.0075, GILT, 6, closed=True)
        for z in (0.160, -0.120):
            ornament.ball(mb, (0, 0, z), 0.0150, GILT, 6, 10, 0.7)
        for low, high, reach in ((-0.198, -0.178, 0.050), (-0.160, -0.140, 0.050), (-0.180, -0.158, 0.026)):
            fit_kit.block(mb, *sorted((side * 0.006, side * reach)), -0.005, 0.005, low, high, GILT, 0.002)


def tiara(mb):
    """Egg-shaped papal tiara with three crowns and a small cross."""
    egg = [(0.054, 0.0), (0.060, 0.012), (0.068, 0.045), (0.070, 0.080), (0.065, 0.115), (0.052, 0.148), (0.032, 0.172), (0.012, 0.183), (0.0, 0.185)]
    ornament.turned(mb, egg, BRONZE, 24)
    for z, r in ((0.014, 0.062), (0.062, 0.071), (0.108, 0.067)):
        ornament.turned(mb, [(r - 0.003, z - 0.010), *ornament.swelling(r + 0.005, z - 0.010, z + 0.006, 4), (r - 0.003, z + 0.006)], GILT, 24)
        for k in range(10):
            with fit_kit.moved(mb, fit_kit.at(turn=36 * k)), fit_kit.moved(mb, fit_kit.at(0, -r + 0.001, z + 0.004)):
                ornament.petal(mb, (0, 0.0), (0, 0.026), 0.0100, 0.007, GILT, steps=4, across=3)
    ornament.ball(mb, (0, 0, 0.192), 0.010, GILT, 6, 10)
    fit_kit.block(mb, -0.003, 0.003, -0.003, 0.003, 0.198, 0.232, GILT, 0.001)
    fit_kit.block(mb, -0.012, 0.012, -0.003, 0.003, 0.213, 0.219, GILT, 0.001)


def papal_arms(mb):
    """Convex shield with the star and mounts of the Albani, crossed keys and the tiara, leaning forward."""
    with fit_kit.moved(mb, fit_kit.at(y=-0.055, z=0.700, tilt=8, scale=1.35)):
        for side in (-1, 1):
            key(mb, side)
        half = fit_kit.curve([(0, -0.180), (0.055, -0.145), (0.105, -0.060), (0.112, 0.030), (0.090, 0.105), (0.045, 0.110), (0.0, 0.130)], 6)
        outline = np.vstack([half, (half * [-1, 1])[-2:0:-1]])
        rings = [(1.0, 0.030), (1.0, 0.052), (0.95, 0.060), (0.88, 0.052), (0.86, 0.056), (0.55, 0.080), (0.0, 0.090)]
        loop = np.vstack([outline, outline[:1]])
        mb.grid([[(x * s, -d, z * s) for x, z in loop] for s, d in rings], fit_kit.run_length(loop), np.linspace(0, 0.13, len(rings)), BRONZE)
        with fit_kit.moved(mb, fit_kit.at(y=-0.080)):
            for x, z, r in ((0.0, -0.034, 0.024), (-0.026, -0.070, 0.024), (0.026, -0.070, 0.024)):
                ornament.ball(mb, (x, 0.004, z), r, GILT, 6, 12, 1.1)
            for k in range(8):
                a = math.radians(45 * k)
                ornament.petal(mb, (0, 0.045), (0.030 * math.sin(a), 0.045 + 0.030 * math.cos(a)), 0.007, 0.010, GILT, steps=3, across=3)
        for side in (-1, 1):
            curl = fit_kit.curve([(side * 0.100, 0.095), (side * 0.138, 0.110), (side * 0.146, 0.060), (side * 0.118, 0.030)], 6)
            with fit_kit.moved(mb, fit_kit.at(y=-0.040)):
                ornament.frond(mb, curl, 0.018, 0.022, GILT, lobes=2)
        with fit_kit.moved(mb, fit_kit.at(y=-0.045, z=0.150)):
            tiara(mb)


def clement_tablet():
    mb = kit.MeshBuilder("Fit_ClementXI_Tablet")
    half = fit_kit.curve(TABLET, 6)
    path = np.vstack([half, (half * [-1, 1])[-2:0:-1]])
    fit_kit.plate(mb, fit_kit.offset_loop(path, 0.02), -0.018, 0.0, BRONZE, 0.004)
    tablet_frame(mb, path)
    lines = tools.text_block(CLEMENS, 0.400, 0.0610, 0.0245)
    tools.lettering(mb, lines, BRONZE, -0.018, width=1.10, depth=0.003, lift=0.0, resolution=1)
    for side in (-1, 1):
        tablet_ornament(mb, side)
        gadroons(mb, half, side, 0.455, 0.690, 15)
    ribbon_row(mb, half)
    papal_arms(mb)
    tools.put_on_side_wall(fit_kit.finish(mb), CLEMENZA, LEFT, 0.0, Z_TABLET)


DOOR_HALF, DOOR_H, JAMB = 0.45, 1.80, 0.20


def side_doorway():
    mb = kit.MeshBuilder("Fit_Clemenza_Doorway")
    w, h, outer = DOOR_HALF, DOOR_H, DOOR_HALF + JAMB
    for x0, x1, a, b, grain in ((-outer, -w, 0.0, h, "z"), (w, outer, 0.0, h, "z"), (-outer, outer, h, h + 0.17, "x")):
        fit_kit.block(mb, x0, x1, -0.085, 0.0, a, b, WHITE, 0.006, grain=grain, skip="Yz")
    crown = [(0.0, 0.0), (0.006, 0.004), *orders.cyma_recta((0.010, 0.006), (0.082, 0.050), 8), (0.090, 0.050), (0.090, 0.076), (0.086, 0.080), (0.0, 0.080)]
    top = h + 0.17
    mb.sweep(crown, [(-outer, 0, top), (-outer, -0.085, top), (outer, -0.085, top), (outer, 0, top)], WHITE)
    door_leaf(mb, w, h)
    stoup(mb)
    tools.put_on_side_wall(fit_kit.finish(mb), CLEMENZA, LEFT)


def door_leaf(mb, w, h):
    mb.wall(kit.plane_map((0, -0.012, 0)), -w, w, 0.0, h, WALNUT, dx=5)
    bead = [(0.0, 0.0), (0.012, 0.004), (0.012, 0.014), (0.003, 0.024)]
    for low, high in ((0.16, 0.78), (0.88, h - 0.12)):
        for x0, x1 in ((-w + 0.07, -0.03), (0.03, w - 0.07)):
            fit_kit.rail(mb, fit_kit.rectangle(x0, x1, low, high), bead, WALNUT, y=-0.012)
            fit_kit.pillow(mb, x0 + 0.03, x1 - 0.03, low + 0.03, high - 0.03, 0.001, 0.012, 0.035, WALNUT, y=-0.012)
    ornament.ball(mb, (0.06, -0.046, 0.86), 0.020, "brass", 8, 14, 0.9)
    ornament.tube(mb, [(0.06, -0.012, 0.86), (0.06, -0.040, 0.86)], 0.007, "brass", 8)


def stoup(mb):
    """Half-round marble bowl for holy water at the left jamb."""
    bowl = [(0.0, 0.900), (0.022, 0.900), (0.030, 0.908), (0.022, 0.918), (0.050, 0.935), (0.094, 0.965), (0.118, 1.000), (0.120, 1.012), (0.114, 1.018), (0.104, 1.016), (0.090, 0.992), (0.050, 0.972), (0.0, 0.966)]
    ornament.turned(mb, bowl, "statue_marble", 40, centre=(-DOOR_HALF - 0.11, -0.100))


def build():
    canvas("Fit_Phocas_Canvas", CLEMENZA, RIGHT, 0.875, 2.22, 5.32, "art_phocas_boniface")
    canvas("Fit_Labruzzi_Canvas", CRUCIFIX, LEFT, 0.85, 2.70, 6.08, "art_labruzzi_pentecost")
    braschi_plaque()
    clement_tablet()
    side_doorway()
