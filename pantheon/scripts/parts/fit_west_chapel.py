"""Chapel of the Annunciation (exedra at 45) without its altar: fresco, canvases, busts, slab, arms, painted ceiling, floor, two angels."""

import math

import numpy as np

import kit
from parts import cladding as cl
from parts import interior_exedrae as exedrae
from parts import rotunda_walls as walls
from parts.fit_kit import at, block, curve, moved, picture, rail, rectangle, sculpture, spiral
from parts.fit_ornament import ball, disc, tube
from parts.fit_west_kit import (
    ANNUNCIATION, CAPITALS, CHERRY, PAVONAZZETTO, TRAVERTINE, WEATHERED, WHITE, engraving, polished, put, slab_front, solid,
    stand,
)

BACK_R = exedrae.BACK_R
BACK = cl.concave(BACK_R, step=0.35)
NICHE_HALF, NICHE_Z = exedrae.ANNUNCIATION[1], exedrae.ANNUNCIATION[2:]
FRESCO, FRESCO_D = "art_annunciation", 0.008 - exedrae.ANNUNCIATION_DEPTH
FRESCO_HALF, Z_FRESCO = 0.885, (2.330, 5.330)
INK, PLASTER = "marble_bigio", "stucco_white"
OLD_CORNICE, CORNICE_LINE = "marble_giallo_pale", "marble_giallo_dark"
WALL_D = 0.012

CANVASES = [(-2.920, 1.800, 3.740, "art_maioli_lorenzo_agnese"), (2.920, 1.880, 3.700, "art_bonzi_tommaso")]
Z_CANVAS, CANVAS_LEAN = 2.350, 0.75

BUSTS = {(-1, -1): "bust_left_wall_outer", (-1, 1): "bust_left_wall_inner", (1, -1): "bust_right_wall_inner", (1, 1): "bust_right_wall_outer"}
BUST_H, Z_BUST = 0.720, 3.612
RING = (0.435, 0.650)
RING_PROFILE = [(0, 0.002), (0, 0.042), (0.005, 0.052), (0.020, 0.059), (0.040, 0.058), (0.053, 0.048), (0.060, 0.044), (0.072, 0.050), (0.090, 0.057), (0.103, 0.052), (0.110, 0.036), (0.120, 0.030), (0.124, -0.010)]

ANGELS = [("angel_left_cornucopia", (-3.420, 23.380), 24.0, WHITE), ("angel_right_crossed_arm", (3.420, 23.400), -20.0, TRAVERTINE)]
ANGEL_BLOCK = (0.365, 0.260, 0.600)

CEILING_Z, CEILING_ART = 11.862, "art_ceiling_45"


def fresco():
    """Annunciation in the niche with its painted cornice, rosettes and steps; black slits remain at both sides."""
    c = cl.Cladding("Fit_AnnunciationFresco")
    half, (z0, z1) = FRESCO_HALF, Z_FRESCO
    mb = c.mb
    c.wall(BACK, -NICHE_HALF, NICHE_HALF, NICHE_Z[0], NICHE_Z[1], "void_dark", d=FRESCO_D - 0.0035)
    picture(mb, BACK, (-half, half, z0, z1), FRESCO_D, FRESCO)
    c.field(BACK, (-half, half, z1, z1 + 0.140), FRESCO_D, OLD_CORNICE)
    for z, high in ((0.010, 0.004), (0.034, 0.003), (0.048, 0.007), (0.082, 0.003), (0.096, 0.005), (0.124, 0.010)):
        c.field(BACK, (-half, half, z1 + z, z1 + z + high), FRESCO_D + 0.001, CORNICE_LINE)
    picture(mb, BACK, (-half, half, z1 + 0.140, NICHE_Z[1]), FRESCO_D, FRESCO, (0.60, 0.88, 0.705, 0.790))
    for s in (-0.40, -0.075, 0.250, 0.575):
        rosette_spot(mb, s, z1 + 0.225)
    picture(mb, BACK, (-half, half, z0 - 0.115, z0), FRESCO_D, FRESCO, (0.12, 0.52, 0.500, 0.555))
    c.field(BACK, (-half, half, NICHE_Z[0] + 0.05, z0 - 0.115), FRESCO_D, PLASTER)
    for z, high in ((2.140, 0.012), (2.115, 0.005), (2.030, 0.010)):
        c.field(BACK, (-half, half, z, z + high), FRESCO_D + 0.001, INK)
    put(solid(mb), ANNUNCIATION)


def rosette_spot(mb, s, z, r=0.062):
    """Round piece of the picture that shows one of its painted rosettes."""
    angles = np.linspace(0, 2 * math.pi, 21)[:-1]
    points = [BACK.point(s + r * math.cos(a), z + r * math.sin(a), FRESCO_D + 0.0015) for a in angles]
    mb.face(points, [(0.952 + 0.040 * math.cos(a), 0.922 + 0.0236 * math.sin(a)) for a in angles], FRESCO)


def niche_feet():
    """Plain blocks at the foot of the niche frame."""
    c = cl.Cladding("Fit_AnnunciationFrameFeet")
    for side in (-1, 1):
        s0, s1 = sorted((side * (NICHE_HALF - 0.004), side * (NICHE_HALF + exedrae.ANNUNCIATION_FRAME + 0.012)))
        rect = (s0, s1, 1.965, 2.330)
        c.frame(BACK, rect, [(0, 0.0), (0, 0.072), (0.004, 0.078)], PAVONAZZETTO)
        c.field(BACK, cl.inset(rect, 0.004), 0.078, PAVONAZZETTO)
    put(solid(c.mb), ANNUNCIATION)


def canvases():
    """Two canvases in thin varnished strips; they lean forward and stand a little off the curved wall."""
    for s, w, h, art in CANVASES:
        mb = kit.MeshBuilder(f"Fit_Canvas_{art[4:]}")
        x, strip = w / 2, 0.048
        profile = [(0.0, -strip), (0.040, -strip), (0.044, -0.043), (0.044, -0.008), (0.040, -0.004), (0.028, 0.0), (0.020, 0.004)]
        rail(mb, rectangle(-x, x, 0.0, h), profile, CHERRY)
        mb.picture([(-x, -0.022, 0), (x, -0.022, 0), (x, -0.022, h), (-x, -0.022, h)], art)
        mb.box(-x, x, -0.004, -0.001, 0.0, h, "wood_beam", skip="yzZ")
        point = BACK.point(s, 0, 0.030 + BACK_R - math.sqrt(BACK_R**2 - x * x))
        stand(mb, ANNUNCIATION, point.to_2d(), Z_CANVAS, tuple(-point.to_2d()), lean=CANVAS_LEAN)


def oval_row(out, d):
    a, b = RING[0] - out, RING[1] - out
    return [(a * math.cos(t), -d, b * math.sin(t)) for t in np.linspace(-math.pi / 2, 1.5 * math.pi, 65)]


def bust_ring():
    """Moulded oval frame of a bust niche."""
    mb = kit.MeshBuilder("Fit_BustRing")
    around = np.linspace(0, 2 * math.pi, 65) * 0.54
    mb.grid([oval_row(*p) for p in RING_PROFILE], around, cl.cumulative(RING_PROFILE), WEATHERED)
    return polished(mb, 40.0)


def bust_bracket():
    """Fluted volute bracket that overlaps the lower edge of the ring, with the stepped foot of the bust."""
    mb, w = kit.MeshBuilder("Fit_BustBracket"), 0.092
    outline = curve([(0.030, 0.0), (0.096, 0.012), (0.122, 0.052), (0.104, 0.098), (0.074, 0.122), (0.082, 0.160), (0.128, 0.182), (0.150, 0.222), (0.128, 0.258), (0.060, 0.262)], 4)
    xs = np.linspace(-w, w, 25)
    flute = 0.0075 * np.abs(np.sin(np.linspace(0, 4 * math.pi, 25))) ** 0.6
    rows = [[(x, -(d + f), z) for x, f in zip(xs, flute)] for d, z in outline]
    mb.grid(rows, xs, cl.cumulative([tuple(p) for p in outline]), WHITE)
    for side in (-1, 1):
        mb.polygon([(side * w, -d, z) for d, z in outline] + [(side * w, 0.03, 0.262), (side * w, 0.03, 0.0)], WHITE, flip=side < 0)
        for (d, z), r, start, turns in (((0.106, 0.218), 0.040, 90, -1.7), ((0.082, 0.052), 0.034, -90, 1.5)):
            tube(mb, [(side * (w + 0.002), -a, b) for a, b in spiral((d, z), r, 0.006, start, turns, 26)], 0.0065, WHITE, 6)
            ball(mb, (side * (w + 0.004), -d, z), 0.009, WHITE, 5, 9)
    for half, front, z0, z1 in ((0.128, 0.150, 0.262, 0.292), (0.112, 0.134, 0.292, 0.304), (0.092, 0.092, 0.304, 0.330), (0.076, 0.072, 0.330, 0.352)):
        block(mb, -half, half, -front, 0.110, z0, z1, WHITE, 0.004, skip="Y")
    return polished(mb, 40.0)


def busts():
    ring, bracket = bust_ring(), bust_bracket()
    for side, (wall, s0, s1) in zip((-1, 1), exedrae.trapezoid_walls()[1:]):
        for place in (-1, 1):
            s = (s0 + s1) / 2 + place * exedrae.SIDE_BUSTS["reach"]
            foot = wall.point(s, 0, cl.FLUSH_D).to_2d()
            front = tuple(wall.point(s, 0, 1.0).to_2d() - wall.point(s, 0, 0).to_2d())
            put(ring, ANNUNCIATION, foot, exedrae.SIDE_BUSTS["z"], front)
            put(bracket, ANNUNCIATION, foot, 3.260, front)
            if bust := sculpture(BUSTS[side, place], "statue_marble", BUST_H):
                put(bust, ANNUNCIATION, wall.point(s, 0, 0.010).to_2d(), Z_BUST + 0.001, front)


DE_BELLIS = ["SEPVLCRV NOBILIV HOIVM", "DE BELLIS HOIB' VIDEL' QVO", "DAM CECCHI ET ALIOR EX IPO", "DESCEDENTIV QVI OBIIT ANO", "DNI MCCCCLXV DIE XIII", "MARTII"]


def de_bellis_slab():
    """Tomb slab of the De Bellis family, set into the dado under the right canvas."""
    mb, rng = kit.MeshBuilder("Fit_SlabDeBellis"), np.random.default_rng(1465)
    w, h = 0.690, 0.730
    slab_front(mb, -w / 2, w / 2, 0.0, h, 0.024, WHITE, rng, 0.0025)
    with moved(mb, at(0, -0.024, 0)):
        for k, line in enumerate(DE_BELLIS):
            engraving(mb, line, CAPITALS, 0.034, -0.312, h - 0.070 - 0.0495 * k, INK, align="LEFT", width=0.150 if k == 5 else 0.622)
        lion_shield(mb)
        for x in (-0.182, 0.098):
            with moved(mb, at(x, 0, 0.350)):
                disc(mb, [0.010, 0.008, 0.0], [0.0006, 0.0010, 0.0006], "iron_dark", 12)
        for letter, x in (("C", 0.146), ("B", 0.268)):
            engraving(mb, letter, CAPITALS, 0.048, x, 0.332, INK)
        candlestick_lines(mb)
    point = BACK.point(math.radians(ANNUNCIATION - 37.6) * BACK_R, 0, WALL_D + 0.0045)
    stand(mb, ANNUNCIATION, point.to_2d(), 0.885, tuple(-point.to_2d()))


def lion_shield(mb):
    """Low relief of a rising lion in a pointed shield."""
    outline = [(-0.128, 0.455), (0.086, 0.455), (0.086, 0.300), (0.074, 0.240), (0.030, 0.188), (-0.020, 0.160), (-0.072, 0.192), (-0.114, 0.246), (-0.128, 0.310)]
    rail(mb, outline[::-1], [(0.0, -0.004), (0.003, -0.001), (0.003, 0.002), (0.0, 0.005)], WHITE)
    strokes = [
        ([(-0.018, 0.405), (0.006, 0.360), (0.000, 0.310), (0.016, 0.262)], [0.017, 0.023, 0.017, 0.021]),
        ([(-0.040, 0.412), (-0.014, 0.424), (0.004, 0.404)], [0.010, 0.018, 0.014]),
        ([(-0.010, 0.365), (-0.052, 0.356), (-0.078, 0.372)], [0.012, 0.009, 0.006]),
        ([(-0.006, 0.338), (-0.050, 0.322), (-0.082, 0.334)], [0.011, 0.008, 0.006]),
        ([(0.008, 0.274), (-0.028, 0.262), (-0.040, 0.228), (-0.066, 0.222)], [0.018, 0.012, 0.009, 0.006]),
        ([(0.020, 0.262), (0.022, 0.226), (0.000, 0.204)], [0.017, 0.011, 0.006]),
        ([(0.022, 0.270), (0.054, 0.290), (0.052, 0.334), (0.068, 0.366)], [0.007, 0.005, 0.005, 0.007]),
    ]
    with moved(mb, kit.Matrix.Diagonal((1, 0.42, 1, 1))):
        for points, radii in strokes:
            path = curve(points, 4)
            tube(mb, [(x, 0.0, z) for x, z in path], np.interp(np.linspace(0, 1, len(path)), np.linspace(0, 1, len(radii)), radii), WHITE, 8)


def candlestick_lines(mb):
    """Engraved candlestick on a box between the letters C and B."""
    lines = [[(0.207, 0.300), (0.200, 0.385), (0.207, 0.398), (0.214, 0.385), (0.207, 0.300)], [(0.168, 0.428), (0.182, 0.402), (0.207, 0.396), (0.232, 0.402), (0.246, 0.428)], [(0.207, 0.396), (0.207, 0.446)], [(0.178, 0.272), (0.207, 0.300), (0.236, 0.272)]]
    lines += [[(0.160, 0.218), (0.254, 0.218), (0.254, 0.270), (0.160, 0.270), (0.160, 0.218)]]
    for line in lines:
        tube(mb, [(x, 0.0002, z) for x, z in line], 0.0011, INK, 4)


def arms_inlay():
    """Inlaid arms in a slab of veined marble on the dado of the left side wall."""
    wall, s0, _ = exedrae.trapezoid_walls()[1]
    c = cl.Cladding("Fit_ArmsInlay")
    rect = (s0 + 1.020, s0 + 1.570, 0.610, 1.836)
    c.frame(wall, rect, [(0, 0.010), (0.002, 0.0165)], PAVONAZZETTO)
    picture(c.mb, wall, cl.inset(rect, 0.002), 0.0165, "art_arms_inlay")
    put(solid(c.mb), ANNUNCIATION)


def angels():
    half, deep, high = ANGEL_BLOCK
    for (identity, plan, turn, stone) in ANGELS:
        t = math.radians(turn)
        front = (math.sin(t), -math.cos(t))
        mb = kit.MeshBuilder(f"Fit_Block_{identity}")
        block(mb, -half, half, -deep, deep, 0.0, high, stone, 0.006, uv=(0.3 * turn, 0.2))
        stand(mb, ANNUNCIATION, plan, FLOOR_TOP + 0.001, front)
        if angel := sculpture(identity, "statue_marble", 1.850):
            put(angel, ANNUNCIATION, plan, FLOOR_TOP + high + 0.002, front)


def ceiling():
    """Painted boards from the rotunda to the back wall in a moulded white border: the angel with the Cross."""
    c = cl.Cladding("Fit_AnnunciationCeiling")
    r0 = BACK_R - walls.FACE_D - exedrae.CEILING_COVE + 0.04
    depth, reach = r0 - exedrae.BEAM_BACK_R - exedrae.CEILING_COVE + 0.04, math.radians(exedrae.HALF_ANGLE - 0.45) * r0
    surface = cl.curved_ceiling(r0, CEILING_Z)
    border = [(-0.03, -0.036), (-0.03, 0.012), (0.0, 0.012), (0.060, 0.012), (0.066, 0.004), (0.120, 0.004), (0.128, -0.006), (0.190, -0.006), (0.200, 0.018), (0.222, 0.030), (0.245, 0.022), (0.255, -0.012)]
    c.frame(surface, (-reach, reach, 0.0, depth), border, PLASTER)
    s0, s1, z0, z1 = -reach + 0.25, reach - 0.25, 0.25, depth - 0.25
    ss, rows = np.linspace(s0, s1, 41), np.linspace(z0, z1, 9)
    c.mb.grid([[surface.point(s, z, -0.008) for s in ss] for z in rows], np.linspace(0, 1, len(ss)), np.linspace(0, 1, len(rows)), CEILING_ART)
    put(solid(c.mb), ANNUNCIATION)


FLOOR_TOP, INLAY_TOP = 0.0045, 0.0090
GREY, BROWN = "marble_bigio", "porphyry_plain"


def floor_half(c, side):
    """Marble floor between altar and side wall: a square with a red-brown lozenge, beside it a dark field with a white square."""

    def slab(points, z, mat, turn=0.0):
        loop = [(side * x, y, z) for x, y in points]
        c.mb.polygon(loop if side > 0 else loop[::-1], mat, x_dir=(math.cos(turn), math.sin(turn), 0), uv_offset=c.uv_shift())

    def wall_x(y):
        return 0.1998 * y + 0.050

    y0, y1, y2, y3, y4 = 22.98, 23.62, 24.32, 25.12, 25.73
    for low, high, joint in ((y0, y1, 3.10), (y1, y2, 3.42), (y2, y3, 3.42), (y3, y4, 2.95)):
        slab([(1.646, low), (joint, low), (joint, high), (1.646, high)], FLOOR_TOP, WHITE)
        slab([(joint, low), (wall_x(low), low), (wall_x(high), high), (joint, high)], FLOOR_TOP, WHITE)
    x, y, h, inner, cut = 2.62, 24.36, 0.690, 0.440, 0.150
    ring = [(x - h, y - h), (x + h, y - h), (x + h, y + h), (x - h, y + h)]
    hole = [(x - inner, y - inner), (x + inner, y - inner), (x + inner, y + inner), (x - inner, y + inner)]
    for k in range(4):
        slab([ring[k], ring[(k + 1) % 4], hole[(k + 1) % 4], hole[k]], INLAY_TOP, GREY, k * math.pi / 2)
    lozenge = []
    for a, b in ((0, -1), (1, 0), (0, 1), (-1, 0)):
        lozenge += [(x + a * inner + b * cut, y + b * inner - a * cut), (x + a * inner - b * cut, y + b * inner + a * cut)]
    slab(lozenge, INLAY_TOP, BROWN, 0.7)
    for corner in hole:
        slab(_corner(corner, lozenge), INLAY_TOP, WHITE)
    dark = [(3.68, 23.72), (4.28, 23.72), (4.52, 25.00), (3.68, 25.00)]
    slab(dark, INLAY_TOP, GREY, 1.4)
    slab([(3.98, 23.98), (4.24, 23.98), (4.40, 24.74), (3.98, 24.74)], INLAY_TOP + 0.0045, WHITE)


def _corner(corner, lozenge):
    """White triangle between a corner of the square and the two nearest points of the lozenge."""
    near = sorted(lozenge, key=lambda p: math.dist(p, corner))[:2]
    points = [corner, *near]
    area = (points[1][0] - points[0][0]) * (points[2][1] - points[0][1]) - (points[2][0] - points[0][0]) * (points[1][1] - points[0][1])
    return points if area > 0 else points[::-1]


def floor():
    c = cl.Cladding("Fit_AnnunciationFloor")
    for side in (-1, 1):
        floor_half(c, side)
    put(solid(c.mb), ANNUNCIATION)


def build():
    for part in (fresco, niche_feet, canvases, busts, de_bellis_slab, arms_inlay, angels, ceiling, floor):
        part()
