"""Altar of the Annunciation (exedra at 45): inlaid frontal, wider body, two gradines, tabernacle, cloth, candlesticks and steps."""

import math

import numpy as np

import kit
import orders
from parts import cladding as cl
from parts.fit_kit import at, block, contour, curve, mirrored, moved, plate, rail, three_sides
from parts.fit_ornament import ball, cloth, disc, frond, hanging, lace, shell, tube, turned
from parts.fit_west_kit import ANNUNCIATION, BRASS, GREEN, LINEN, PAVONAZZETTO, WAX, WHITE, polished, projected, put, solid, stand

YELLOW = "marble_giallo_senese"
ROSE = "marble_giallo_rosa"
BRECCIA, RED, BLACK, FOOT = "marble_africano_panel", "marble_rosso", "marble_black", "marble_breccia_violet"
JASPER, JASPER_ART = "marble_giallo_dark", "art_altar_gradine"
DAMASK = "damask_gold"

Z_PLATFORM, Z_STEP = 0.320, 0.160
Z_MENSA, Z_BLACK, Z_GRADINE = 1.320, 1.570, 1.970
BLOCK_HALF, BLOCK_Y = 0.950, 24.110
BODY_HALF, BODY_Y = 1.560, 24.860
BLACK_HALF, BLACK_Y = 1.560, 25.200
GRADINE_HALF, GRADINE_Y = 1.475, 25.480
WALL_Y = 25.790
TABERNACLE_HALF, TABERNACLE_Y = 0.210, 24.990

FRONTAL = "art_altar_frontal"
FRONTAL_W, FRONTAL_H = 1.800, 0.6885
Z_FRONTAL = 0.560
FRONTAL_PX = FRONTAL_W / 2000

TOP_BAND = [(605, 97), (500, 99), (400, 98), (300, 89), (200, 72), (152, 64)]
CORNER_BAND = [(152, 64), (137, 108), (98, 147), (62, 158)]
SIDE_BAND = [(62, 158), (76, 220), (87, 300), (89, 380), (86, 460), (75, 540), (58, 604)]
FOOT_CORNER = [(58, 604), (88, 616), (120, 645), (143, 682), (150, 702)]
FOOT_BAND = [(150, 702), (220, 685), (300, 672), (400, 662), (500, 661), (605, 667)]
FOOT_SCROLL = [(574, 712), (612, 688), (650, 677), (700, 682), (800, 698), (860, 702), (905, 688), (924, 655), (912, 627), (890, 622), (878, 640)]
TOP_SCROLL = [(578, 44), (612, 74), (660, 84), (720, 77), (790, 58), (850, 48), (900, 60), (926, 95), (916, 124), (895, 129), (881, 112)]
RING_CENTRE, RING_R = (1006, 383), 253


def pixel(x, y):
    """Point (x, z) of the frontal from pixel coordinates of its photograph."""
    return (x - 1000) * FRONTAL_PX, Z_FRONTAL + (765 - y) * FRONTAL_PX


def band_profile(width, height):
    """(out, step) of the yellow moulding: two rolls with a hollow between them."""
    w, h = width / 2, height
    return [(0, -w), (0.75 * h, -w), (h, -0.72 * w), (0.55 * h, -0.30 * w), (0.45 * h, 0.05 * w), (0.70 * h, 0.40 * w), (0.95 * h, 0.72 * w), (0.75 * h, w), (0, w)]


def frontal():
    """Verde antico with alabaster fields in a scrolled yellow frame, in the middle a cross in a round medallion."""
    mb = kit.MeshBuilder("Fit_AnnunciationFrontal")
    z0, z1, half = Z_FRONTAL, Z_FRONTAL + FRONTAL_H, FRONTAL_W / 2
    mb.picture([(-half, 0, z0), (half, 0, z0), (half, 0, z1), (-half, 0, z1)], FRONTAL)
    with projected(mb, FRONTAL, -half, z0, FRONTAL_W, FRONTAL_H):
        with mirrored(mb):
            for band in (TOP_BAND, CORNER_BAND, SIDE_BAND, FOOT_CORNER, FOOT_BAND, FOOT_SCROLL, TOP_SCROLL):
                path = curve([pixel(*p) for p in band], 4)
                rail(mb, [tuple(p) for p in path], band_profile(0.036, 0.013), GREEN, closed=False, cap=True)
            for (x, y), roll in (((58, 82), 38), ((60, 676), 142)):
                with moved(mb, at(*np.insert(pixel(x, y), 1, 0.0), roll=roll)):
                    shell(mb, 0.056, 0.014, GREEN, ribs=5, opening=130)
                    ball(mb, (0, -0.004, -0.004), 0.011, GREEN, 5, 8)
            frond(mb, curve([pixel(*p) for p in ((1002, 92), (985, 62), (950, 42), (905, 32), (872, 16))], 4), 0.012, 0.009, GREEN)
            frond(mb, curve([pixel(*p) for p in ((1002, 80), (990, 48), (978, 26))], 4), 0.009, 0.009, GREEN)
        x, z = pixel(*RING_CENTRE)
        r = RING_R * FRONTAL_PX
        ring = [(r, 0.0), (r, 0.010), (0.985 * r, 0.015), (0.94 * r, 0.016), (0.90 * r, 0.012), (0.865 * r, 0.013), (0.842 * r, 0.004), (0.838 * r, 0.0005)]
        with moved(mb, at(x, 0, z)):
            disc(mb, *zip(*ring), GREEN, 64)
            plate(mb, trefoil_cross(FRONTAL_PX), -0.007, 0.0, GREEN, 0.002)
    stand(mb, ANNUNCIATION, (0, BLOCK_Y))


def trefoil_cross(scale):
    points = []
    for a, b in ((0, -1), (1, 0), (0, 1), (-1, 0)):
        arm = [(104, -22)]
        for (r, s), radius, start, end in (((122, -23), 21, -150, -15), ((151, 0), 22, -62, 62), ((122, 23), 21, 15, 150)):
            arm += [(r + radius * math.cos(t), s + radius * math.sin(t)) for t in np.radians(np.linspace(start, end, 7))]
        arm += [(104, 22), (22, 22)]
        points += [((a * r - b * s) * scale, (b * r + a * s) * scale) for r, s in arm]
    return points


def lid(c, half, y0, y1, z, mat):
    c.mb.polygon([(-half, y0, z), (half, y0, z), (half, y1, z), (-half, y1, z)], mat, x_dir=(1, 0, 0), uv_offset=c.uv_shift())


PLINTH = [(0.050, 0.0), (0.050, 0.062), (0.044, 0.066)]
BASE = [(0.044, 0.066), (0.046, 0.074), *[(0.026 + 0.022 * math.cos(t), 0.092 + 0.018 * math.sin(t)) for t in np.linspace(-1.2, 1.5, 7)], (0.022, 0.112), (0.020, 0.118), *orders.cavetto((0.018, 0.120), (0.0, 0.138), 4)]
CAP = [(0.0, 0.0), (0.006, 0.002), *orders.cyma_reversa((0.008, 0.004), (0.036, 0.034), 6), (0.042, 0.036), (0.042, 0.044), (0.066, 0.048), (0.072, 0.054), (0.072, 0.082), (0.064, 0.090), (0.0, 0.090)]


def moulded_body(c, half, y, back, z0, foot):
    """Block with violet foot, yellow base, green die and yellow cornice; its top lies at the height of the mensa."""
    path, z_base, z_cap = three_sides(half, y, back), z0 + foot, Z_MENSA - CAP[-1][1]
    c.course([(0.054, 0.0), (0.054, foot - 0.004), (0.050, foot)], path, z0, FOOT)
    c.course(PLINTH, path, z_base, YELLOW)
    c.course(BASE, path, z_base, ROSE)
    c.course([(0.0, 0.0), (0.0, z_cap - z_base - 0.138)], path, z_base + 0.138, GREEN)
    c.course(CAP, path, z_cap, ROSE)
    lid(c, half, y, back, Z_MENSA, YELLOW)


def notched(x0, x1, z0, z1, notch):
    """Rectangle whose corners are cut by quarter circles, as a function of the inset."""

    def loop(inset):
        a0, a1, b0, b1, r = x0 + inset, x1 - inset, z0 + inset, z1 - inset, notch
        points = []
        for cx, cz, start in ((a0, b0, 90), (a1, b0, 180), (a1, b1, 270), (a0, b1, 0)):
            points += [(cx + r * math.cos(t), cz + r * math.sin(t)) for t in np.radians(np.linspace(start, start - 90, 7))]
        return points

    return loop


def side_field(mb, x0, x1, z0, z1):
    """Eight-sided field of red marble in a border of violet breccia and a yellow moulding."""
    loop = notched(x0, x1, z0, z1, 0.055)
    contour(mb, loop, [(0.0, 0.0), (0.012, 0.001), (0.014, 0.008), (0.008, 0.016), (0.010, 0.023), (0.002, 0.030)], YELLOW)
    contour(mb, loop, [(0.002, 0.030), (0.0022, 0.062)], BRECCIA)
    mb.polygon([(x, -0.0022, z) for x, z in loop(0.062)], RED, x_dir=(0, 0, 1), uv_offset=(0.4 * x0, 0.7))


def bodies():
    c = cl.Cladding("Fit_AnnunciationAltar")
    moulded_body(c, BLOCK_HALF, BLOCK_Y, BODY_Y + 0.05, Z_PLATFORM, 0.105)
    moulded_body(c, BODY_HALF, BODY_Y, WALL_Y - 0.10, 0.0, 0.425)
    for side in (-1, 1):
        x0, x1 = sorted((side * 1.025, side * 1.510))
        with moved(c.mb, at(0, BODY_Y, 0)):
            side_field(c.mb, x0, x1, 0.665, 1.185)
    black_gradine(c)
    upper_gradine(c)
    put(solid(c.mb, 32.0), ANNUNCIATION)


def black_gradine(c):
    front = [(0.0, 0.0), (0.0, 0.140), (0.010, 0.146), *[(0.014 + 0.036 * math.sin(t), 0.186 - 0.036 * math.cos(t)) for t in np.linspace(0.3, math.pi - 0.2, 9)], (0.014, 0.226), (0.020, 0.232), (0.020, 0.246), (0.014, 0.250), (0.0, 0.250)]
    for side in (-1, 1):
        inner, outer = side * (TABERNACLE_HALF - 0.01), side * BLACK_HALF
        plan = [(outer, WALL_Y), (outer, BLACK_Y), (inner, BLACK_Y)] if side < 0 else [(inner, BLACK_Y), (outer, BLACK_Y), (outer, WALL_Y)]
        c.course(front, cl.PlanPath(plan), Z_MENSA, BLACK)
    lid(c, BLACK_HALF, BLACK_Y, GRADINE_Y + 0.02, Z_BLACK, BLACK)


GRADINE_FOOT, GRADINE_TOP = 0.036, 0.045


def upper_gradine(c):
    """Book-matched breccia between a white strip and a white-violet slab."""
    z0, z1 = Z_BLACK + GRADINE_FOOT, Z_GRADINE - GRADINE_TOP
    path = three_sides(GRADINE_HALF, GRADINE_Y, WALL_Y)
    c.course([(0.010, 0.0), (0.010, GRADINE_FOOT - 0.004), (0.004, GRADINE_FOOT)], path, Z_BLACK, WHITE)
    c.course([(0.0, 0.0), (0.012, 0.002), (0.028, 0.012), (0.034, 0.016), (0.034, 0.040), (0.028, 0.045), (0.0, 0.045)], path, z1, PAVONAZZETTO)
    lid(c, GRADINE_HALF, GRADINE_Y, WALL_Y, Z_GRADINE, PAVONAZZETTO)
    for side in (-1, 1):
        x, y = side * GRADINE_HALF, GRADINE_Y
        points = [(x, WALL_Y, z0), (x, y, z0), (x, y, z1), (x, WALL_Y, z1)]
        c.mb.polygon(points, YELLOW, flip=side > 0)
        inner, outer = side * (TABERNACLE_HALF - 0.01), side * GRADINE_HALF
        xs = np.linspace(min(inner, outer), max(inner, outer), 25)
        middle = side * 0.66
        reach = 0.02 + np.abs(xs - middle) / 1.30
        us = 0.33 + np.where(reach > 0.415, 0.83 - reach, reach)
        c.mb.grid([[(a, y, z) for a in xs] for z in (z0, z1)], us, [0.02, 0.96], "art_altar_gradine")


def tabernacle():
    """Small marble cupboard in the middle of the gradines with a gilt door."""
    c, w, y = cl.Cladding("Fit_AnnunciationTabernacle"), TABERNACLE_HALF, TABERNACLE_Y
    back = GRADINE_Y + 0.10
    path = three_sides(w, y, back)
    z = Z_MENSA + 0.008
    c.course([(0.020, 0.0), (0.020, 0.110), (0.012, 0.114)], path, z, JASPER)
    c.course([(0.012, 0.114), (0.016, 0.118), (0.016, 0.142), (0.0, 0.150)], path, z, PAVONAZZETTO)
    c.course([(0.0, 0.150), (0.0, 0.590)], path, z, GREEN)
    top = [(0.0, 0.590), (0.004, 0.592), *orders.cyma_reversa((0.006, 0.594), (0.030, 0.622), 5), (0.036, 0.624), (0.036, 0.640), (0.044, 0.644), (0.044, 0.664), (0.036, 0.672), (-0.02, 0.686)]
    c.course(top, path, z, PAVONAZZETTO)
    lid(c, w - 0.02, y + 0.02, back, z + 0.686, PAVONAZZETTO)
    for side in (-1, 1):
        a, b = sorted((side * 0.150, side * (w + 0.002)))
        with projected(c.mb, JASPER_ART, a - side * 0.25 - 0.55, z + 0.10, 1.20, 0.52):
            block(c.mb, a, b, y - 0.008, y + 0.05, z + 0.150, z + 0.592, GREEN, 0.002, skip="Y")
    with projected(c.mb, JASPER_ART, -0.95, z - 0.02, 1.50, 0.17):
        block(c.mb, -w - 0.018, w + 0.018, y - 0.0215, y, z + 0.002, z + 0.108, GREEN, 0.001, skip="YzZ")
    put(solid(c.mb, 32.0), ANNUNCIATION)
    door(y, z + 0.158)


def door(y, z0):
    """Gilt door: chalice with the host before a fan of rays under an arch."""
    mb, w, h = kit.MeshBuilder("Fit_AnnunciationDoor"), 0.268, 0.413
    x0 = -w / 2
    outline = [(-0.128, 0.004), (0.128, 0.004), (0.128, 0.290), (0.112, 0.300), *[(0.108 * math.cos(t), 0.300 + 0.108 * math.sin(t)) for t in np.linspace(0.05, math.pi - 0.05, 17)], (-0.112, 0.300), (-0.128, 0.290)]
    with projected(mb, "art_tabernacle_door", x0, 0.0, w, h):
        plate(mb, outline, -0.010, 0.012, BRASS, 0.004)
        inner = [(-0.086, 0.030), (0.086, 0.030), *[(0.086 * math.cos(t), 0.300 + 0.086 * math.sin(t)) for t in np.linspace(0, math.pi, 17)]]
        rail(mb, inner, [(0.0, -0.010), (0.007, -0.006), (0.008, 0.0), (0.004, 0.006), (0.0, 0.010)], BRASS, y=-0.010)
        with moved(mb, at(0.004, -0.010, 0.0)):
            for a in np.radians(np.linspace(-38, 218, 33)):
                reach = 0.076
                start, end = (0.024 * math.cos(a), 0.262 + 0.024 * math.sin(a)), (reach * math.cos(a), 0.262 + 1.12 * reach * math.sin(a))
                tube(mb, [(start[0], -0.001, start[1]), (end[0], -0.0015, end[1])], [0.0012, 0.0032], BRASS, 5)
            with moved(mb, at(0, 0, 0.276)):
                disc(mb, [0.030, 0.029, 0.024, 0.0], [0.0, 0.006, 0.008, 0.009], BRASS, 28)
            chalice = [(0.048, 0.044), (0.046, 0.054), (0.026, 0.066), (0.010, 0.078), (0.008, 0.096), (0.017, 0.108), (0.017, 0.118), (0.008, 0.128), (0.012, 0.142), (0.027, 0.156), (0.031, 0.180), (0.032, 0.214), (0.035, 0.244)]
            with moved(mb, kit.Matrix.Diagonal((1, 0.40, 1, 1))):
                turned(mb, chalice, BRASS, 24)
    stand(mb, ANNUNCIATION, (0, y - 0.002), z0)


def altar_cloth():
    """Gold damask over white linen with a lace hem."""
    mb = kit.MeshBuilder("Fit_AnnunciationCloth")
    half, front, back = BLOCK_HALF + 0.078, BLOCK_Y - 0.078, BODY_Y + 0.07
    for z, front_drop, side_drop, mat, grow in ((Z_MENSA + 0.003, 0.118, 0.420, LINEN, 0.0), (Z_MENSA + 0.007, 0.128, 0.170, DAMASK, 0.008)):
        x, y = half + grow, front - grow
        xs, ys = np.linspace(-x, x, 3), np.linspace(y, back, 3)
        cloth(mb, [[(a, b, z) for a in xs] for b in ys], xs, ys, mat)
        hanging(mb, (-x, y), (x, y), z, front_drop, mat, 45, 0.006)
        hanging(mb, (x, y), (x, BODY_Y - 0.080), z, side_drop, mat, 46, 0.026)
        hanging(mb, (-x, BODY_Y - 0.080), (-x, y), z, side_drop, mat, 47, 0.026)
    lace(mb, (-half, front), (half, front), Z_MENSA - 0.112, LINEN, 5)
    lace(mb, (half + 0.012, front), (half + 0.012, BODY_Y - 0.085), Z_MENSA - 0.414, LINEN, 6)
    lace(mb, (-half - 0.012, BODY_Y - 0.085), (-half - 0.012, front), Z_MENSA - 0.414, LINEN, 7)
    put(solid(mb, 50.0), ANNUNCIATION)


def candlestick():
    mb = kit.MeshBuilder("Fit_AnnunciationCandlestick")
    foot = [(0.0, 0.0), (0.078, 0.0), (0.080, 0.004), (0.080, 0.016), (0.074, 0.021), (0.070, 0.024), (0.070, 0.036), (0.062, 0.043), (0.056, 0.047), (0.054, 0.058), (0.044, 0.067), (0.030, 0.074), (0.018, 0.082), (0.015, 0.092)]
    stem = [(0.015, 0.092), (0.022, 0.097), (0.024, 0.104), (0.030, 0.110), (0.0415, 0.128), (0.0450, 0.150), (0.0415, 0.172), (0.030, 0.190), (0.018, 0.197), (0.020, 0.204), (0.017, 0.212), (0.012, 0.222), (0.013, 0.240), (0.021, 0.262), (0.025, 0.284), (0.021, 0.304), (0.012, 0.322), (0.011, 0.338), (0.018, 0.346), (0.018, 0.354)]
    pan = [(0.018, 0.354), (0.030, 0.360), (0.046, 0.366), (0.050, 0.372), (0.050, 0.378), (0.046, 0.379), (0.036, 0.374), (0.026, 0.374), (0.026, 0.402), (0.022, 0.404), (0.0, 0.404)]
    turned(mb, foot + stem[1:] + pan[1:], BRASS, 40)
    top = 1.020
    turned(mb, [(0.0205, 0.400), (0.0200, top - 0.004), (0.0180, top), (0.0060, top - 0.004), (0.0, top - 0.004)], WAX, 24)
    tube(mb, [(0, 0, top - 0.006), (0.0004, 0, top + 0.010)], 0.0014, "iron_dark", 5)
    return polished(mb)


def candlesticks():
    mesh = candlestick()
    for x, y, turn in ((-0.605, 24.93, 12), (0.595, 24.95, -31)):
        t = math.radians(turn)
        put(mesh, ANNUNCIATION, (x, y), Z_MENSA + 0.0085, (math.sin(t), -math.cos(t)))


PLATFORM = dict(half=1.360, nose=23.130, corner=0.34)
STEP = dict(half=1.640, nose=22.888, corner=0.42)
NOSING = [(-0.030, 0.0), (-0.030, 0.094), (-0.024, 0.102), (-0.010, 0.106), (-0.001, 0.116), (0.002, 0.130), (-0.001, 0.144), (-0.009, 0.153), (-0.020, Z_STEP)]


def step_plan(half, nose, corner, back, inset=0.0):
    """Plan of a step from the back on the left round the front to the back on the right."""
    h, n, r = half - inset, nose + inset, corner - inset
    arc = np.radians(np.linspace(0, 90, 9))
    left = [(-h + r - r * math.cos(a), n + r - r * math.sin(a)) for a in arc]
    return [(-h, back), *left, *[(-x, y) for x, y in left[::-1]], (h, back)]


def steps():
    c = cl.Cladding("Fit_AnnunciationSteps")
    for spec, z, back in ((STEP, 0.0, 24.60), (PLATFORM, Z_STEP, BODY_Y + 0.02)):
        c.course(NOSING, cl.PlanPath(step_plan(**spec, back=back)), z, WHITE)
    marble_border(c, STEP, 24.60)
    tiles(c)
    put(solid(c.mb, 35.0), ANNUNCIATION)


def marble_border(c, spec, back):
    """Top of the lower step in five slabs, hidden under the platform in the middle."""
    outer = step_plan(**spec, back=back, inset=0.020)
    for x0, x1 in ((-2, -0.62), (-0.62, 0.55), (0.55, 2)):
        ring = [p for p in outer if x0 <= p[0] <= x1]
        a, b = max(x0, outer[0][0]), min(x1, outer[-1][0])
        front = [(a, spec["nose"] + 0.020)] if x0 > -1 else []
        front += ring + ([(b, spec["nose"] + 0.020)] if x1 < 1 else [])
        points = [(x, y, Z_STEP) for x, y in front] + [(b, back, Z_STEP), (a, back, Z_STEP)]
        c.mb.polygon(_unique(points), WHITE, x_dir=(1, 0, 0), uv_offset=c.uv_shift())


def _unique(points):
    kept = [points[0]]
    for p in points[1:]:
        if math.dist(p, kept[-1]) > 1e-4:
            kept.append(p)
    return kept if math.dist(kept[0], kept[-1]) > 1e-4 else kept[:-1]


TILE_FIELD = (-0.985, 0.985, 23.430, 24.075)


def tiles(c):
    """White marble rim of the platform and the field of worn stone tiles in running bond."""
    x0, x1, y0, y1 = TILE_FIELD
    outline = step_plan(**PLATFORM, back=BODY_Y + 0.02, inset=0.020)
    left = [p for p in outline if p[0] < x0]
    right = [p for p in outline if p[0] > x1]
    nose, z = PLATFORM["nose"] + 0.020, Z_PLATFORM
    c.mb.polygon([(x, y, z) for x, y in [*left, (x0, nose), (x0, BODY_Y + 0.02)]], WHITE, x_dir=(0, 1, 0), uv_offset=c.uv_shift())
    c.mb.polygon([(x, y, z) for x, y in [(x1, nose), *right, (x1, BODY_Y + 0.02)]], WHITE, x_dir=(0, 1, 0), uv_offset=c.uv_shift())
    for a, b in ((x0, 0.10), (0.10, x1)):
        c.mb.polygon([(a, nose, z), (b, nose, z), (b, y0, z), (a, y0, z)], WHITE, x_dir=(1, 0, 0), uv_offset=c.uv_shift())
    c.mb.polygon([(x0, y0, z - 0.004), (x1, y0, z - 0.004), (x1, y1 + 0.03, z - 0.004), (x0, y1 + 0.03, z - 0.004)], "dome_concrete", x_dir=(1, 0, 0))
    rng, rows = np.random.default_rng(45), 7
    depth = (y1 - y0) / rows
    for row in range(rows):
        x = x0 - (row % 2) * 0.115 - rng.uniform(0, 0.03)
        while x < x1:
            length = 0.232 * rng.uniform(0.92, 1.08)
            a, b = max(x, x0), min(x + length - 0.004, x1)
            if b - a > 0.02:
                worn = z - rng.uniform(0.0, 0.0025)
                y = y0 + row * depth
                corners = [(a, y + 0.002), (b, y + 0.002), (b, y + depth - 0.002), (a, y + depth - 0.002)]
                mat = str(rng.choice(["granite_centre", "marble_bigio", "dome_concrete"], p=[0.55, 0.17, 0.28]))
                c.mb.polygon([(p, q, worn) for p, q in corners], mat, x_dir=(1, 0, 0), uv_offset=c.uv_shift())
            x += length


def build():
    for part in (frontal, bodies, tabernacle, altar_cloth, candlesticks, steps):
        part()
