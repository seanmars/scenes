"""Right side wall of exedra 225: Consalvi monument by Thorvaldsen, plaque and oval bust of Cardinal Rivarola."""

import math

import numpy as np

import kit
import orders
from parts import cladding, fit_kit
from parts import fit_ornament as ornament
from parts import fit_south_kit as tools

AZIMUTH, SIDE = 225.0, 1
WHITE, STATUE, BIGIO, FADED = "marble_white", "statue_marble", "marble_bigio", "lead_sheet"

PLINTH_HALF, PLINTH_D, Z_PLINTH, Z_BASE = 0.86, 0.50, 0.65, 0.90
DIE_LOW, DIE_HIGH, DIE_D, Z_DIE = 0.80, 0.735, 0.41, 1.72
RELIEF_W, RELIEF_H, Z_RELIEF, RELIEF_SUNK = 1.213, 0.584, 1.085, 0.046
Z_EAVES, ROOF_HALF, ROOF_D = 1.80, 0.875, 0.49
ACROTERION_W, ACROTERION_H = 0.19, 0.235
GABLE_EDGE, GABLE_RIDGE = 0.085, 0.315
CONSALVI = [
    "D · O · M.", "HERCULI · CONSALUI · S · R · E · DIAC · CARD · S · MARIAE · AD · MARTYRES.",
    "CUIUS · COR · HIC · CONDITUM · EST · HOCCE · PIETATIS · MONUMENTUM.", "AMICI · TANTI · VIRI · POSUERUNT · MDCCCXXIIII.",
]

RIVAROLA = [
    ("AVGVSTINO · CARDINALI · RIVAROLA", 1.35), "DIACONO", "SANCTAE MARIAE AD MARTYRES", "PRAESTANTISSIMO · MVNIFICO · OPTIMEQVE · MERITO", "QVOD",
    "AMPLISSIMVM · SVBSELLIARIVM", "EXQVISITO · OPERE · PROPRIO · AERE", "CONFICIENDVM · CVRAVERIT", "ET", "OMNIGENA SACRAE SVPELLECTILIS COPIA",
    "ECCLESIAE · DIGNITATI · TVENDAE · AVGENDAEQVE", "STVDVERIT · IMPENSISSIME", "COLLEGIVM · CANONICORVM",
    "NE TANTAE · LIBERALITATIS · FIDELIS · INTERCIDERET · MEMORIA", "EFFIGIE · E · MARMORE · CONSTITVTA", "PERENNE · GRATI · ANIMI · MONVMENTVM",
    "POSVIT", "ANNO · MDCCCXLIII",
]
PLAQUE_HALF, Z_PLAQUE = 0.40, (2.50, 3.07)
OVAL_X, OVAL_Z, Z_OVAL = 0.39, 0.44, 3.84


def place(mb, z=0.0, along=0.0):
    return tools.put_on_side_wall(fit_kit.finish(mb), AZIMUTH, SIDE, along, z)


def monument_base(c):
    w, d = PLINTH_HALF, PLINTH_D
    fit_kit.block(c.mb, -w, w, -d, 0.0, 0.0, Z_PLINTH, BIGIO, 0.005, skip="Yz")
    path = fit_kit.three_sides(w, -d, 0.0)
    inset = d - DIE_D
    base = [(-0.004, 0.0), (0.008, 0.0), (0.012, 0.004), (0.012, 0.166), (0.008, 0.170), (0.000, 0.170), (0.000, 0.178)]
    base += [*orders.cyma_reversa((0.000, 0.178), (0.020 - inset, 0.236), 10), (0.012 - inset, 0.236), (0.012 - inset, 0.250), (-inset - 0.03, 0.250)]
    c.course(base, path, Z_PLINTH, WHITE)


def monument_die(mb):
    d, w0, w1 = DIE_D, DIE_LOW, DIE_HIGH
    front = [(-w0, -d, Z_BASE), (w0, -d, Z_BASE), (w1, -d, Z_DIE), (-w1, -d, Z_DIE)]
    hole = [(x, -d, z) for x, z in fit_kit.rectangle(-RELIEF_W / 2, RELIEF_W / 2, Z_RELIEF, Z_RELIEF + RELIEF_H)]
    mb.polygon(front, WHITE, holes=[hole], x_dir=(1, 0, 0))
    for side in (-1, 1):
        points = [(side * w0, 0, Z_BASE), (side * w0, -d, Z_BASE), (side * w1, -d, Z_DIE), (side * w1, 0, Z_DIE)]
        mb.face(points, [(p[1], p[2]) for p in points], WHITE, flip=side > 0)
    fit_kit.rail(mb, fit_kit.rectangle(-RELIEF_W / 2, RELIEF_W / 2, Z_RELIEF, Z_RELIEF + RELIEF_H), [(0.0, 0.0), (-RELIEF_SUNK, 0.001)], WHITE, y=-d)
    tools.lettering(mb, tools.text_block(CONSALVI, Z_RELIEF, 0.0365, 0.0195), FADED, -d, width=1.42)


def relief_panel(mb):
    """The provinces before Pius VII: carved mesh when it exists, else the photograph of the plaster model."""
    y = -DIE_D + RELIEF_SUNK
    if mesh := fit_kit.sculpture("consalvi_relief", STATUE):
        ground = [(x, y - 0.0012, z) for x, z in fit_kit.rectangle(-RELIEF_W / 2, RELIEF_W / 2, Z_RELIEF, Z_RELIEF + RELIEF_H)]
        mb.polygon(ground, STATUE, x_dir=(1, 0, 0))
        tools.put_on_side_wall(mesh, AZIMUTH, SIDE, 0.0, Z_RELIEF + 0.002, out=-y)
    else:
        corners = [(x, y, z) for x, z in fit_kit.rectangle(-RELIEF_W / 2, RELIEF_W / 2, Z_RELIEF, Z_RELIEF + RELIEF_H)]
        mb.picture(corners, "art_consalvi_relief_marble")


def egg(mb, x, r):
    ornament.ball(mb, (x, 0, 0), r, WHITE, 6, 10, 1.45)


def egg_moulding(mb):
    """Ovolo with eggs and darts under the roof, on the front and both short sides."""
    w, d = DIE_HIGH, DIE_D
    bed = [(0.0, -0.030), (0.006, -0.030), (0.006, -0.018), *orders.ovolo((0.006, -0.018), (0.052, 0.050), 6), (0.056, 0.050), (0.060, 0.080)]
    mb.sweep(bed, [(-w, 0, Z_DIE), (-w, -d, Z_DIE), (w, -d, Z_DIE), (w, 0, Z_DIE)], WHITE)
    runs = [(2 * w + 0.05, fit_kit.at(0, -d)), (d, fit_kit.at(-w, -d / 2, turn=-90)), (d, fit_kit.at(w, -d / 2, turn=90))]
    for length, matrix in runs:
        count = round(length / 0.036)
        pitch = length / count
        with fit_kit.moved(mb, matrix), fit_kit.moved(mb, fit_kit.at(0, -0.036, Z_DIE + 0.012, tilt=34)):
            for k in range(count):
                x = (k - (count - 1) / 2) * pitch
                egg(mb, x, 0.0138)
                if k:
                    with fit_kit.moved(mb, fit_kit.at(y=-0.001)):
                        ornament.petal(mb, (x - pitch / 2, 0.022), (x - pitch / 2, -0.026), 0.0045, 0.010, WHITE, steps=3, across=3)


def roof(mb):
    d = ROOF_D
    inner = ROOF_HALF - ACROTERION_W
    z0 = Z_EAVES
    gable = [(-inner, z0), (inner, z0), (inner, z0 + GABLE_EDGE), (0.0, z0 + GABLE_RIDGE), (-inner, z0 + GABLE_EDGE)]
    fit_kit.plate(mb, gable, -d, 0.0, WHITE, 0.004)
    mb.polygon([(-ROOF_HALF, 0, z0), (ROOF_HALF, 0, z0), (ROOF_HALF, -d, z0), (-ROOF_HALF, -d, z0)], WHITE, x_dir=(1, 0, 0))
    slope = [(0.0, 0.0), (0.0, 0.006), (0.005, 0.010), (0.012, 0.010), (0.014, 0.018), (0.0, 0.018)]
    ridge = [(-inner, z0 + GABLE_EDGE - 0.004), (0.0, z0 + GABLE_RIDGE - 0.004), (inner, z0 + GABLE_EDGE - 0.004)]
    fit_kit.rail(mb, ridge[::-1], [(out, 0.018 - up) for out, up in reversed(slope)], WHITE, y=-d, closed=False)
    for side in (-1, 1):
        acroterion(mb, side, z0, d)


def acroterion(mb, side, z0, d):
    """Quarter-round end of the roof with an acanthus leaf on its face."""
    outer, inner, h = ROOF_HALF, ROOF_HALF - ACROTERION_W, ACROTERION_H
    arc = [(outer - 0.010 - (ACROTERION_W - 0.010) * math.sin(a), z0 + h * 0.46 + h * 0.54 * math.cos(a)) for a in np.linspace(0.02, math.pi / 2, 12)]
    outline = np.array([(inner, z0), (outer, z0), (outer - 0.004, z0 + h), *arc]) * [side, 1]
    fit_kit.plate(mb, outline if side > 0 else outline[::-1], -d - 0.004, 0.0, WHITE, 0.004)
    with fit_kit.moved(mb, fit_kit.at(y=-d - 0.003)):
        acanthus_fan(mb, side * (inner + 0.014), side, z0, h)
    with fit_kit.moved(mb, fit_kit.at(x=side * (outer - 0.002), turn=90 * side)):
        acanthus_fan(mb, -side * (d - ACROTERION_W), -side, z0, h)


def acanthus_fan(mb, x, side, z0, h):
    """Half acanthus that grows from the inner foot of the roof end to its outer top corner."""
    for end, width, rise, lobes in (((0.150, 0.060), 0.030, 0.011, 3), ((0.082, 0.190), 0.030, 0.011, 3), ((0.156, 0.128), 0.034, 0.014, 4), ((0.130, 0.178), 0.036, 0.016, 4), ((0.152, 0.196), 0.030, 0.022, 5)):
        tip = np.array(end) * [side * (ACROTERION_W - 0.014) / 0.152, (h - 0.018) / 0.210]
        bend = tip * [0.62, 0.42]
        ornament.frond(mb, fit_kit.curve([(0, 0), bend, tip], 9) + [x, z0 + 0.008], width, rise, WHITE, lobes=lobes, across=7)
    ornament.ball(mb, (x + side * 0.010, 0.002, z0 + 0.016), 0.016, WHITE, 6, 12)


def oval_frame(mb, rx, rz, profile, mat, z=0.0, start=0.0, end=360.0, segments=72):
    """Frame moulding round an ellipse. profile: (inset from the outer edge, depth toward the viewer)."""
    rings = [tools.oval(rx - inset, rz - inset, (0.0, z), segments, start, end) for inset, _ in profile]
    points = [[(x, -d, w) for x, w in ring] for ring, (_, d) in zip(rings, profile)]
    mb.grid(points, fit_kit.run_length(rings[0]), cladding.cumulative(profile), mat)


def wreath(mb):
    """Round wreath with the monogram of Christ in the middle of the gable."""
    z, r = Z_EAVES + 0.158, 0.098
    with fit_kit.moved(mb, fit_kit.at(y=-ROOF_D)):
        profile = [(0.0, 0.0), (0.002, 0.006), (0.007, 0.010), (0.012, 0.010), (0.017, 0.006), (0.019, 0.0016)]
        oval_frame(mb, r + 0.010, r + 0.010, profile, WHITE, z)
        for a in np.linspace(0, 2 * math.pi, 56, endpoint=False):
            p, q = np.array([math.cos(a), math.sin(a)]), np.array([math.cos(a + 0.11), math.sin(a + 0.11)])
            with fit_kit.moved(mb, fit_kit.at(y=-0.0065, z=z)):
                ornament.petal(mb, p * (r + 0.007), q * (r - 0.005), 0.0038, 0.0055, WHITE, steps=2, across=3)
        tools.monogram(mb, z - 0.006, 0.060, WHITE, depth=0.006)


def ridge_block(mb):
    z = Z_EAVES + GABLE_RIDGE - 0.045
    x, y0, y1 = 0.132, -0.385, -0.115
    path = [(-x, y1, z), (-x, y0, z), (x, y0, z), (x, y1, z)]
    profile = [(0.0, 0.0), (0.0, 0.052), (0.004, 0.056), (0.010, 0.058), (0.010, 0.078), (0.007, 0.081)]
    mb.sweep(profile, path, WHITE, closed=True)
    mb.polygon([(a * (1 + 0.007 / x), -0.25 + (b + 0.25) * 1.052, z + 0.081) for a, b, _ in path], WHITE, x_dir=(1, 0, 0))
    return z + 0.081


def consalvi_monument():
    c = cladding.Cladding("Fit_Consalvi_Monument")
    monument_base(c)
    monument_die(c.mb)
    relief_panel(c.mb)
    egg_moulding(c.mb)
    roof(c.mb)
    wreath(c.mb)
    z_bust = ridge_block(c.mb)
    place(c.mb)
    if bust := fit_kit.sculpture("consalvi_bust", STATUE):
        tools.put_on_side_wall(bust, AZIMUTH, SIDE, 0.0, z_bust, out=0.25)


def rivarola_plaque():
    mb = kit.MeshBuilder("Fit_Rivarola_Plaque")
    z0, z1 = Z_PLAQUE
    fit_kit.plate(mb, fit_kit.rectangle(-PLAQUE_HALF, PLAQUE_HALF, z0, z1), -0.016, 0.0, WHITE, 0.003)
    tools.lettering(mb, tools.text_block(RIVAROLA, z1 - 0.012, 0.0298, 0.0152), FADED, -0.016, width=0.745)
    place(mb)


def oval_niche(mb):
    """Moulded oval frame of two stones; a fine crack runs along the joint at half height."""
    profile = [(0.0, 0.0), (0.0, 0.040), (0.006, 0.052), (0.016, 0.060), (0.030, 0.064), (0.044, 0.060), (0.052, 0.050), (0.054, 0.044), (0.060, 0.044)]
    profile += [*[(0.060 + 0.034 * math.sin(a), 0.044 - 0.020 * (1 - math.cos(a))) for a in np.linspace(0.2, math.pi / 2, 6)], (0.098, 0.030), (0.108, 0.030), (0.112, 0.026), (0.122, 0.010), (0.126, 0.0)]
    for start, end in ((0.35, 179.6), (180.4, 359.7)):
        oval_frame(mb, OVAL_X, OVAL_Z, profile, WHITE, Z_OVAL, start, end, 44)


def scroll_console(mb, z, half):
    """Fluted bracket: S-curve that rolls up at the foot, with three round ribs on its face."""
    path = fit_kit.curve([(0.150, 0.0), (0.128, -0.050), (0.092, -0.100), (0.078, -0.145), (0.088, -0.172), (0.080, -0.196), (0.050, -0.206), (0.0, -0.204)], 5)
    across = np.linspace(-1, 1, 25)
    ribs = 0.010 * np.maximum(np.maximum(np.cos(math.pi * across) ** 3, 0), np.where(np.abs(across) > 0.72, np.sin(math.pi * (np.abs(across) - 0.72) / 0.28), 0))
    normal = -fit_kit.left_of(path)
    rows = [[(s * half * (1 - 0.12 * t), -(p[0] + n[0] * r), z + p[1] + n[1] * r) for s, r in zip(across, ribs)] for p, n, t in zip(path, normal, np.linspace(0, 1, len(path)))]
    mb.grid(rows[::-1], across * half, fit_kit.run_length(path), WHITE)
    for side in (-1, 1):
        edge = [row[0 if side < 0 else -1] for row in rows]
        mb.polygon([*edge, (side * half * 0.88, 0.0, z - 0.204), (side * half, 0.0, z)], WHITE, x_dir=(0, 1, 0), flip=side > 0)


def rivarola_bust():
    mb = kit.MeshBuilder("Fit_Rivarola_Oval")
    oval_niche(mb)
    z = 3.530
    scroll_console(mb, z, 0.082)
    layers = [(0.092, 0.172, 0.0, 0.014, 0.003), (0.104, 0.184, 0.014, 0.052, 0.008), (0.086, 0.166, 0.052, 0.070, 0.004), (0.094, 0.174, 0.070, 0.106, 0.006), (0.066, 0.142, 0.106, 0.128, 0.004)]
    for half, depth, low, high, bevel in layers:
        fit_kit.block(mb, -half, half, -depth, 0.0, z + low, z + high, WHITE, bevel, skip="Y")
    place(mb)
    if bust := fit_kit.sculpture("rivarola_bust", STATUE, height=0.50):
        tools.put_on_side_wall(bust, AZIMUTH, SIDE, 0.0, z + 0.129, out=0.085)


def wall_conduit():
    """Electric conduit with a switch box and two small lamps to the right of the monument."""
    mb = kit.MeshBuilder("Fit_Consalvi_Conduit")
    x, black, grey = 0.985, "plastic_black", "lead_sheet"
    ornament.tube(mb, [(x, -0.014, 1.36), (x, -0.014, 6.05)], 0.0095, grey, 10)
    for z in (1.95, 2.75, 3.60, 4.45, 5.30):
        fit_kit.block(mb, x - 0.020, x + 0.020, -0.026, 0.0, z - 0.006, z + 0.006, "iron_dark", 0.002)
    fit_kit.block(mb, x - 0.042, x + 0.042, -0.058, 0.0, 1.250, 1.352, black, 0.006)
    fit_kit.block(mb, x - 0.028, x + 0.028, -0.064, -0.056, 1.268, 1.334, grey, 0.004)
    ornament.tube(mb, [(x, -0.014, 1.340), (x, -0.030, 1.372)], 0.014, black, 10)
    for z in (1.585, 1.660):
        with fit_kit.moved(mb, fit_kit.at(x - 0.052, -0.030, z, tilt=90)):
            ornament.turned(mb, [(0.0, -0.030), (0.017, -0.030), (0.022, -0.018), (0.022, 0.026), (0.019, 0.030), (0.0, 0.030)], black, 20)
    ornament.tube(mb, fit_kit.curve([(x - 0.050, -0.022, 1.585), (x - 0.028, -0.014, 1.520), (x - 0.012, -0.012, 1.480), (x, -0.014, 1.440)]), 0.004, black, 6)
    place(mb)


def build():
    consalvi_monument()
    rivarola_plaque()
    rivarola_bust()
    wall_conduit()
