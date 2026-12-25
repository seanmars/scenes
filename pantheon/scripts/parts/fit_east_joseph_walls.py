"""Present-day dress of the St Joseph chapel: painted breccia dado, marble courses, framed paintings, stucco reliefs, plaques."""

import kit
import orders
from parts import fit_kit
from parts import cladding as cl
from parts import fit_east_joseph_kit as jk

Z_DADO, Z_CAP = 0.41, 1.99
Z_PICTURES, Z_ENTABLATURE = 2.16, 6.08
Z_UPPER, Z_STRING, Z_STRIPS, Z_TOP = 6.92, 9.17, 9.33, 10.545

FACE_D = 0.034
ASPECT = {entry["name"]: entry["aspect"] for entry in kit.REGISTERED if "aspect" in entry}
ALTAR_HALF = 1.46
AEDICULE_HALF = 1.46

GREEN_RIM = 0.10
PICTURE_CENTRE, PICTURE_HALF, Z_PICTURE_FRAME = 2.855, 1.31, (2.50, 5.84)
UPPER_CENTRE, UPPER_HALF, Z_UPPER_FRAME = 2.8625, 1.4775, (7.05, 9.13)
MIDDLE_HALF, Z_MIDDLE_FRAME = 1.06, (7.05, 9.17)
RELIEF_HALF, SIBYL_HALF = 0.92, 1.05
STRIP_EDGES = [0.345, 1.035, 1.725, 2.415, 3.105, 3.795]
VEIN = "granite_centre"
PALE_STONES = ["stucco_white"] * 2 + ["marble_white"]

SKIRTING = [(0.030, 0.002), (0.064, 0.002), (0.064, 0.325), (0.056, 0.333), (0.056, 0.345), *orders.cyma_reversa((0.056, 0.345), (0.036, 0.395), 6), (0.036, 0.41), (0.030, 0.41)]
DADO_CAP = [(0.030, 1.99), (0.040, 1.99), *orders.cyma_reversa((0.040, 1.995), (0.092, 2.058), 8), (0.104, 2.058), (0.104, 2.078), (0.112, 2.082), (0.136, 2.086), (0.140, 2.092), (0.140, 2.128), (0.148, 2.132), (0.152, 2.138), (0.152, 2.156), (0.148, 2.16), (0.030, 2.16)]
FASCIAE = [
    (0.030, 6.08), (0.078, 6.08), (0.082, 6.084), (0.083, 6.238), (0.094, 6.242), (0.102, 6.256), (0.102, 6.274),
    (0.108, 6.278), (0.109, 6.444), (0.121, 6.448), (0.128, 6.462), (0.128, 6.478), (0.134, 6.482), (0.135, 6.654),
    (0.150, 6.660), (0.159, 6.678), (0.159, 6.698), (0.166, 6.702), (0.167, 6.768), *orders.cyma_recta((0.170, 6.774), (0.216, 6.862), 8),
    (0.226, 6.868), (0.228, 6.902), (0.220, 6.920), (0.030, 6.920),
]
STRING = [(0.030, 9.17), (0.050, 9.17), *orders.cyma_reversa((0.050, 9.185), (0.088, 9.245), 6), (0.098, 9.250), (0.098, 9.268), (0.112, 9.276), (0.116, 9.316), (0.110, 9.330), (0.030, 9.330)]

MARBLE_FRAME = [(0, 0.030), (0, 0.082), (0.004, 0.090), (0.012, 0.095), (0.030, 0.095), (0.038, 0.088), (0.044, 0.079), (0.078, 0.076), (0.092, 0.066), (0.102, 0.060), (0.132, 0.057), (0.136, 0.050)]
INNER_FRAME = [(0.136, 0.050), (0.138, 0.060), (0.144, 0.064), (0.152, 0.062), (0.160, 0.050), (0.164, 0.044), (0.168, 0.036)]
GIALLO_MOULDING = [
    (0, 0.068), (0.004, 0.092), (0.012, 0.104), (0.030, 0.112), (0.052, 0.108), (0.066, 0.094), (0.074, 0.092), (0.080, 0.100),
    (0.092, 0.104), (0.104, 0.099), (0.112, 0.086), (0.124, 0.084), (0.130, 0.076), (0.152, 0.070), (0.176, 0.062), (0.186, 0.052),
]
WOOD_STRIP = [(0, 0.052), (0.002, 0.060), (0.008, 0.063), (0.016, 0.061), (0.020, 0.055), (0.030, 0.053), (0.036, 0.040)]
RELIEF_FRAME = [
    (0, 0.030), (0, 0.078), (0.006, 0.086), (0.036, 0.088), (0.042, 0.080), (0.052, 0.080), (0.060, 0.098), (0.078, 0.122), (0.104, 0.136), (0.132, 0.138),
    (0.158, 0.128), (0.176, 0.108), (0.184, 0.096), (0.200, 0.096), (0.206, 0.088), (0.238, 0.084), (0.246, 0.072), (0.270, 0.068), (0.286, 0.050), (0.310, 0.038),
]
PLAQUE_FRAME = [(0, 0.030), (0, 0.084), (0.006, 0.092), (0.014, 0.095), (0.034, 0.095), (0.042, 0.088), (0.048, 0.078), (0.072, 0.074), (0.082, 0.062), (0.088, 0.060), (0.108, 0.057), (0.120, 0.042)]

PLAQUES = [
    ("art_corelli_plaque", jk.BACK, (-3.34, -2.41, 1.070, 1.725)),
    ("art_perino_plaque", jk.BACK, (2.97, 3.62, 1.235, 1.930)),
    ("art_zuccari_plaque", jk.BACK, (3.72, 4.48, 1.290, 1.738)),
    ("art_vacca_plaque", jk.LEFT, (-0.98, -0.43, 1.492, 1.987)),
]
BARONINO_PLACE, BARONINO_SIZE = (2.51, 1.280), (0.780, 0.495)
BARONINO_LINES = [
    ("D · O · M", 0.0310, 0.405, 0.340), ("BARTHOLOMEO BARONINO CASALEN ·", 0.0205, 0.370, 0.700), ("MONTISFERRATI ARCHITECTO CELEBER", 0.0205, 0.333, 0.735),
    ("RIMO IMPIA MORTE PREVENTO ANNO", 0.0205, 0.298, 0.735), ("ETATIS SVE · XLIII DIE · VI SEPTEMB ·", 0.0205, 0.262, 0.710), ("M · D · LIIII", 0.0205, 0.226, 0.215),
    ("BARTHOLINVS · ET IO FRANCISCVS", 0.0205, 0.172, 0.700), ("FRATRES POSVERVNT", 0.0205, 0.134, 0.400),
]
BELLETTI_FRAME = (-4.455, -3.425, 0.835, 1.865)


def run(surface, s0, s1):
    return cl.PlanPath(surface.path(s0, s1))


def dado(c, surface, s0, s1, seed):
    sizes = [(0.125, 0.30), (0.082, 0.32), (0.046, 0.22), (0.024, 0.08)]
    jk.inlay(c.mb, surface, (s0, s1, Z_DADO, Z_CAP), jk.WALL_D, sizes, 0.0080, PALE_STONES, VEIN, seed, mirrored=True, grain=(2.2, 62))
    c.course(SKIRTING, run(surface, s0, s1), 0, jk.GREY)
    c.course(DADO_CAP, run(surface, s0, s1), 0, jk.WHITE)


def crowning(c, surface, s0, s1):
    c.course(FASCIAE, run(surface, s0, s1), 0, jk.GIALLO_SHAFT)


def rim(c, surface, rect, mat, width=GREEN_RIM):
    """Flush band just outside a rectangle."""
    c.frame(surface, cl.inset(rect, -width), [(0, FACE_D - 0.003), (0.002, FACE_D), (width, FACE_D)], mat)


def grounds(c, surface, rects, mat):
    for rect in rects:
        c.tile(surface, rect, mat, FACE_D)


def around(outer, inner):
    """Four rectangles that fill outer round inner: below, above, left, right."""
    s0, s1, z0, z1 = outer
    a, b, low, high = inner
    return [r for r in ((s0, s1, z0, low), (s0, s1, high, z1), (s0, a, low, high), (b, s1, low, high)) if r[1] - r[0] > 0.01 and r[3] - r[2] > 0.01]


def marble_picture(c, surface, centre, art, crop):
    rect = (centre - PICTURE_HALF, centre + PICTURE_HALF, *Z_PICTURE_FRAME)
    c.frame(surface, rect, MARBLE_FRAME, jk.FIOR)
    c.frame(surface, rect, INNER_FRAME, jk.GIALLO)
    fit_kit.picture(c.mb, surface, cl.inset(rect, 0.168), 0.036, art, crop)
    return rect


def covering(art, width, height):
    """Crop (u0, u1, v0, v1) that fills a canvas without stretching the picture."""
    share = width / height / ASPECT[art]
    across, up = min(share, 1.0) / 2, min(1.0 / share, 1.0) / 2
    return 0.5 - across, 0.5 + across, 0.5 - up, 0.5 + up


def giallo_picture(c, surface, rect, band, art, crop=None):
    """Flat outer band, raised moulding, thin wooden strip, canvas."""
    c.frame(surface, rect, [(0, 0.030), (0, 0.062), (0.004, 0.068), (band, 0.068)], jk.SENESE)
    c.frame(surface, cl.inset(rect, band), GIALLO_MOULDING, jk.SENESE)
    c.frame(surface, cl.inset(rect, band + 0.186), WOOD_STRIP, "wood_oak")
    canvas = cl.inset(rect, band + 0.222)
    fit_kit.picture(c.mb, surface, canvas, 0.040, art, crop or covering(art, canvas[1] - canvas[0], canvas[3] - canvas[2]))


def strips(c, surface, edges, seed):
    """Upright strips between the capitals: plain red-brown ones between painted pale breccia."""
    for k, (s0, s1) in enumerate(zip(edges, edges[1:])):
        if k % 2:
            c.tile(surface, (s0, s1, Z_STRIPS, Z_TOP), jk.ROSSO, FACE_D)
        else:
            sizes = [(0.085, 0.45), (0.052, 0.38), (0.027, 0.09)]
            jk.inlay(c.mb, surface, (s0, s1, Z_STRIPS, Z_TOP), jk.WALL_D, sizes, 0.0045, PALE_STONES, VEIN, seed + k, grain=(1.5, 25 + 40 * (k % 3)))


def back_pictures(c):
    crops = {-1: ("art_cozza_adoration_shepherds", (0.010, 0.990, 0.008, 0.975)), 1: ("art_cozza_adoration_magi", (0.012, 0.985, 0.012, 0.985))}
    for side, (art, crop) in crops.items():
        rect = marble_picture(c, jk.BACK, side * PICTURE_CENTRE, art, crop)
        rim(c, jk.BACK, rect, jk.GREEN)
        s0, s1 = sorted((side * (PICTURE_CENTRE - PICTURE_HALF - GREEN_RIM), side * jk.BACK_HALF))
        grounds(c, jk.BACK, around((s0, s1, Z_PICTURES, Z_ENTABLATURE), cl.inset(rect, -GREEN_RIM)), jk.VIOLET)


def back_canvases(c):
    giallo_picture(c, jk.BACK, (-MIDDLE_HALF, MIDDLE_HALF, *Z_MIDDLE_FRAME), 0.070, "art_eternal_father")
    for side, art, crop in ((-1, "art_moses_rosa", None), (1, "art_david_garzi", (0.012, 0.985, 0.035, 0.985))):
        centre = side * UPPER_CENTRE
        rect = (centre - UPPER_HALF, centre + UPPER_HALF, *Z_UPPER_FRAME)
        giallo_picture(c, jk.BACK, rect, 0.124, art, crop)
        s0, s1 = sorted((side * MIDDLE_HALF, side * jk.BACK_HALF))
        grounds(c, jk.BACK, around((s0, s1, Z_UPPER, Z_STRING), rect), jk.GREEN)
    grounds(c, jk.BACK, [(-MIDDLE_HALF, MIDDLE_HALF, Z_UPPER - 0.8, Z_MIDDLE_FRAME[0])], jk.GREEN)


def back_wall(c):
    for side in (-1, 1):
        s0, s1 = sorted((side * ALTAR_HALF, side * jk.BACK_HALF))
        dado(c, jk.BACK, s0, s1, 11 + side)
        s0, s1 = sorted((side * AEDICULE_HALF, side * jk.BACK_HALF))
        crowning(c, jk.BACK, s0, s1)
    back_pictures(c)
    back_canvases(c)
    c.course(STRING, run(jk.BACK, -jk.BACK_HALF, jk.BACK_HALF), 0, jk.SENESE)
    half = [*STRIP_EDGES, jk.BACK_HALF]
    strips(c, jk.BACK, [-s for s in reversed(half)] + half, 40)


def side_wall(c, surface, seed, sibyl):
    half = jk.SIDE_HALF
    dado(c, surface, -half, half, seed)
    crowning(c, surface, -half, half)
    c.course(STRING, run(surface, -half, half), 0, jk.SENESE)
    strips(c, surface, [-half, -0.345, 0.345, half], seed + 60)
    relief = (-RELIEF_HALF, RELIEF_HALF, *Z_PICTURE_FRAME)
    c.frame(surface, relief, RELIEF_FRAME, jk.GIALLO)
    c.field(surface, cl.inset(relief, 0.308), 0.038, jk.STUCCO)
    rim(c, surface, relief, jk.GREEN)
    grounds(c, surface, around((-half, half, Z_PICTURES, Z_ENTABLATURE), cl.inset(relief, -GREEN_RIM)), jk.VIOLET)
    canvas = (-SIBYL_HALF, SIBYL_HALF, *Z_UPPER_FRAME)
    giallo_picture(c, surface, canvas, 0.105, sibyl)
    grounds(c, surface, around((-half, half, Z_UPPER, Z_STRING), canvas), jk.GREEN)


def slab(c, surface, rect, art, crop=(0.0, 1.0, 0.0, 1.0), front=0.043):
    c.frame(surface, rect, [(0, jk.WALL_D - 0.002), (0, front - 0.003), (0.003, front)], jk.WHITE)
    fit_kit.picture(c.mb, surface, cl.inset(rect, 0.003), front, art, crop)


def plaques(c):
    for art, surface, rect in PLAQUES:
        slab(c, surface, rect, art)
    c.frame(jk.BACK, BELLETTI_FRAME, PLAQUE_FRAME, jk.GIALLO_SHAFT)
    fit_kit.picture(c.mb, jk.BACK, cl.inset(BELLETTI_FRAME, 0.120), 0.042, "art_belletti_plaque", (0.140, 0.868, 0.136, 0.866))
    slab(c, jk.BACK, (-0.695, 0.695, 9.43, 10.35), "art_indulgentia_plate", front=0.058)


def baronino_plaque():
    """Slab with the full inscription; every photograph shows its left end hidden by the altar shelves."""
    mb, (width, height) = kit.MeshBuilder("Fit_JosephPlaqueBaronino"), BARONINO_SIZE
    fit_kit.block(mb, -width / 2, width / 2, -0.045, -0.022, 0.0, height, jk.WHITE, bevel=0.003, skip="Y")
    for text, size, z, length in BARONINO_LINES:
        fit_kit.printed_letters(mb, text, "palab.ttf", size, 0.0, z, jk.BIGIO, y=-0.045, width=length)
    s, z = BARONINO_PLACE
    point = jk.BACK.point(s, z, 0.0)
    jk.put(mb.to_mesh(), jk.CHAPEL, point.to_2d(), z, front=-point.to_2d())


def reliefs():
    for name, surface in (("joseph_dream_relief", jk.LEFT), ("joseph_rest_on_flight_relief", jk.RIGHT)):
        point = surface.point(0, 0, 0.037)
        inward = surface.point(0, 0, 1.0) - surface.point(0, 0, 0.0)
        if relief := fit_kit.sculpture(name, jk.STUCCO, 2.60):
            jk.put(relief, jk.CHAPEL, point.to_2d(), 2.86, front=inward.to_2d())


def left_wall(c):
    side_wall(c, jk.LEFT, 7, "art_sibyl_cumaean")


def right_wall(c):
    side_wall(c, jk.RIGHT, 8, "art_sibyl_erythraean")


def build():
    for name, dress in (("Back", back_wall), ("Left", left_wall), ("Right", right_wall), ("Plaques", plaques)):
        c = cl.Cladding(f"Fit_JosephWall{name}")
        dress(c)
        jk.put(jk.fine_grained(c.mb).to_mesh(), jk.CHAPEL)
    baronino_plaque()
    reliefs()
