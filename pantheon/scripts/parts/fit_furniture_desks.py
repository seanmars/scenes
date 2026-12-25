"""Service furniture: audio-guide desk with its shelf unit, touch-screen kiosks, guards' booth and notice board.

Templates look to -Y, x runs to the viewer's right, foot on z = 0.
"""

import math
import random

import numpy as np

import kit
from parts import fit_kit
from parts import fit_furniture_kit as fk

DARK_WOOD, OAK, BLACK, STEEL = "wood_walnut", "wood_oak", "plastic_black", "steel_brushed"
WINE, FELT, BLUE = "panel_wine", "felt_green", "paint_blue"
WHITE, PAPER = "plastic_white", "linen_white"
CAPITALS = "georgiab.ttf"

DESK_AZIMUTH, DESK_R, SHELF_R = 292.5, 18.50, 20.06
BOARD_AZIMUTH, BOARD_R = 24.1, 19.80
KIOSK_LEAN = {0: 2.0, 1: -3.0, 2: 3.5, 3: -2.0}
BOOTH = dict(x=2.94, y=-22.50, w=1.25, d=1.60, h=2.26)


def castor(mb, x, y, r=0.028):
    with fit_kit.moved(mb, fit_kit.at(x, y, r, roll=-90)):
        mb.lathe([(0.0, -0.012), (r, -0.012), (r, 0.012), (0.0, 0.012)], BLACK, segments=16)
    fk.chamfered_box(mb, x - 0.018, x + 0.018, y - 0.016, y + 0.016, r * 1.6, r * 2 + 0.012, STEEL, bevel=0.002)


def temple_mark(mb, x, z, size, y):
    """Small line drawing of the temple front with its dome, as printed on the desk."""
    s = size

    def bar(x0, x1, z0, z1):
        fit_kit.printed_sheet(mb, x + x0 * s, x + x1 * s, z + z0 * s, z + z1 * s, WHITE, y=y)

    bar(-0.50, 0.50, 0.0, 0.035)
    bar(-0.46, 0.46, 0.055, 0.085)
    for k in range(6):
        bar(-0.42 + 0.158 * k, -0.37 + 0.158 * k, 0.105, 0.42)
    bar(-0.46, 0.46, 0.44, 0.50)
    fk.painted_line(mb, [(x - 0.46 * s, z + 0.53 * s), (x, z + 0.72 * s), (x + 0.46 * s, z + 0.53 * s)], 0.035 * s, WHITE, y - fit_kit.PRINT_LIFT)
    fk.painted_line(mb, [(x + 0.40 * s * math.cos(a), z + (0.62 + 0.27 * math.sin(a)) * s) for a in np.linspace(0.35, math.pi - 0.35, 14)], 0.035 * s, WHITE, y - fit_kit.PRINT_LIFT)


def counter_module(mb, x0, x1, y0, rng):
    y1, top = y0 + 0.86, 1.10
    fk.chamfered_box(mb, x0, x1, y0 + 0.020, y1, 0.062, top - 0.032, DARK_WOOD, bevel=0.002, grain="z", uv=(rng.random(), rng.random()))
    fk.chamfered_box(mb, x0 - 0.012, x1 + 0.012, y0 - 0.012, y1 + 0.02, top - 0.032, top, DARK_WOOD, bevel=0.005, uv=(rng.random(), rng.random()))
    frame = [(x0, x0 + 0.034, 0.062, top - 0.033), (x1 - 0.034, x1, 0.062, top - 0.033), (x0 + 0.034, x1 - 0.034, 0.062, 0.100), (x0 + 0.034, x1 - 0.034, top - 0.062, top - 0.033)]
    for k, (a, b, low, high) in enumerate(frame):
        fk.chamfered_box(mb, a, b, y0, y0 + 0.022, low, high, OAK, bevel=0.002, grain="z" if k < 2 else "x", uv=(rng.random(), rng.random()))
    fit_kit.printed_sheet(mb, x0 + 0.033, x1 - 0.033, 0.099, top - 0.061, WINE, y=y0 + 0.012)
    for x in (x0 + 0.10, x1 - 0.10):
        for y in (y0 + 0.10, y1 - 0.10):
            castor(mb, x, y)
    return y0 + 0.012 - fit_kit.PRINT_LIFT


def counter_things(mb, rng):
    top = 1.10
    for x, y, w, h, degrees in ((0.10, -0.24, 0.30, 0.215, 4), (0.42, -0.21, 0.31, 0.30, -5)):
        with fit_kit.moved(mb, fit_kit.at(x, y, top, degrees, tilt=-14)):
            fk.chamfered_box(mb, -w / 2, w / 2, 0.0, 0.004, 0.001, h, PAPER, bevel=0)
            fk.chamfered_box(mb, -w / 2, w / 2, 0.0, 0.10, 0.0, 0.006, BLACK, bevel=0.001)
    with fit_kit.moved(mb, fit_kit.at(0.98, -0.12, top, 6)):
        fk.chamfered_box(mb, -0.13, 0.13, -0.08, 0.08, 0.0, 0.14, OAK, bevel=0.003)
        fit_kit.printed_sheet(mb, -0.035, 0.035, 0.045, 0.095, PAPER, y=-0.080)
        fk.chamfered_box(mb, -0.05, 0.05, -0.010, 0.010, 0.1395, 0.1412, BLACK, bevel=0)
    for k in range(3):
        with fit_kit.moved(mb, fit_kit.at(-0.95 + 0.27 * k, -0.05, top, rng.uniform(-8, 8))):
            fk.chamfered_box(mb, -0.10, 0.10, -0.07, 0.07, 0.0, 0.030 + 0.012 * k, PAPER, bevel=0.001)
    with fit_kit.moved(mb, fit_kit.at(-0.42, -0.20, top)):
        mb.lathe([(0.0, 0.0), (0.030, 0.0), (0.031, 0.004), (0.031, 0.120), (0.026, 0.135), (0.012, 0.142), (0.012, 0.158), (0.0, 0.160)], WHITE, segments=18)
        fk.chamfered_box(mb, -0.030, 0.012, -0.007, 0.007, 0.158, 0.170, BLACK, bevel=0.002)


def audioguide_desk():
    mb, rng = kit.MeshBuilder("Fit_AudioGuideDesk"), random.Random(292)
    y = counter_module(mb, -1.70, 0.02, -0.50, rng)
    fit_kit.printed_letters(mb, "BASILICA DI SANTA MARIA AD MARTYRES", CAPITALS, 0.026, -0.84, 0.905, WHITE, y=y, width=1.12)
    temple_mark(mb, -0.84, 0.520, 0.215, y)
    y = counter_module(mb, 0.045, 1.70, -0.47, rng)
    fit_kit.printed_sheet(mb, 0.62, 1.62, 0.830, 0.895, WHITE, y=y)
    fit_kit.printed_sheet(mb, 1.49, 1.62, 0.150, 0.235, WHITE, y=y)
    fit_kit.printed_sheet(mb, 1.50, 1.61, 0.160, 0.192, WINE, y=y - 0.001)
    counter_things(mb, rng)
    return fit_kit.finish(mb)


def shelf_unit():
    """Cabinet with sliding frames behind the desk with rows of audio guides in their charging racks."""
    mb, rng = kit.MeshBuilder("Fit_AudioGuideShelves"), random.Random(293)
    half, height, front, back = 1.50, 2.00, -0.20, 0.20
    fk.chamfered_box(mb, -half, half, back - 0.018, back, 0.0, height, DARK_WOOD, bevel=0.002)
    for x in (-half, -0.018, half - 0.036):
        fk.chamfered_box(mb, x, x + 0.036, front, back - 0.017, 0.0, height, DARK_WOOD, bevel=0.003, grain="z", uv=(rng.random(), rng.random()))
    for z, depth in ((0.0, front + 0.03), (0.60, front + 0.02), (1.145, front - 0.05), (height - 0.036, front - 0.012)):
        fk.chamfered_box(mb, -half - 0.012, half + 0.012, depth, back + 0.002, z, z + 0.036, DARK_WOOD, bevel=0.003, uv=(rng.random(), rng.random()))
    for x0, x1 in ((-half + 0.036, -0.018), (0.018, half - 0.036)):
        rack_field(mb, x0, x1, 1.190, height - 0.045, front, back, rng)
    for k in range(5):
        x = -1.22 + 0.60 * k + rng.uniform(-0.05, 0.05)
        fk.chamfered_box(mb, x, x + rng.uniform(0.22, 0.36), front + 0.06, back - 0.03, 0.637, 0.637 + rng.uniform(0.14, 0.34), rng.choice((OAK, PAPER, BLACK)), bevel=0.003)
    return fit_kit.finish(mb)


def rack_field(mb, x0, x1, z0, z1, front, back, rng):
    groups, rows = 4, 12
    width = (x1 - x0) / groups
    for g in range(groups):
        a = x0 + width * g
        if g:
            fk.chamfered_box(mb, a - 0.009, a + 0.009, front + 0.05, back - 0.018, z0, z1, DARK_WOOD, bevel=0.001, grain="z")
        for column in range(2):
            cx = a + width * (0.28 + 0.44 * column)
            fk.chamfered_box(mb, cx - 0.062, cx + 0.062, back - 0.110, back - 0.018, z0, z1 - 0.03, BLACK, bevel=0.002)
            for row in range(rows):
                z = z0 + 0.022 + (z1 - z0 - 0.06) * row / rows
                if rng.random() < 0.10:
                    continue
                with fit_kit.moved(mb, fit_kit.at(cx, back - 0.112, z, tilt=-22)):
                    fk.chamfered_box(mb, -0.052, 0.052, -0.046, 0.03, 0.0, 0.017, WHITE if rng.random() < 0.8 else STEEL, bevel=0)
                    fk.chamfered_box(mb, -0.022, 0.022, -0.0475, -0.044, 0.004, 0.013, BLACK, bevel=0)
    for z in (z0, z1 - 0.022):
        fk.chamfered_box(mb, x0, x1, front + 0.004, front + 0.030, z, z + 0.022, STEEL, bevel=0.002)
    middle = (x0 + x1) / 2
    for x, y in ((x0, front + 0.006), (middle - 0.012, front + 0.006), (middle - 0.012, front + 0.018), (x1 - 0.014, front + 0.018)):
        fk.chamfered_box(mb, x, x + 0.014, y, y + 0.010, z0 + 0.021, z1 - 0.021, STEEL, bevel=0.0015, grain="z")


def handset(mb, side):
    """Telephone handset on its hook at the side of the screen."""
    x = side * 0.236
    grip = [(x, -0.030, 1.285), (x + side * 0.034, -0.050, 1.262), (x + side * 0.046, -0.060, 1.205), (x + side * 0.046, -0.064, 1.150), (x + side * 0.034, -0.056, 1.095), (x, -0.036, 1.072)]
    fk.rod(mb, fit_kit.curve(grip, 4), 0.0135, BLACK, sides=10, squash=1.25)
    for z, y in ((1.283, -0.030), (1.074, -0.036)):
        fk.ellipsoid(mb, (x - side * 0.004, y, z), (0.021, 0.027, 0.024), BLACK, 12, 8)
    cord = [(x, -0.030, 1.060), (x + side * 0.050, -0.045, 0.900), (x + side * 0.045, -0.030, 0.740), (x - side * 0.010, 0.000, 0.700), (x - side * 0.040, 0.030, 0.800)]
    fk.rod(mb, fit_kit.curve(cord, 6), 0.0036, STEEL, sides=6)


def printed_disc(mb, x, z, r, mat, y):
    points = [(x + r * math.cos(a), y - fit_kit.PRINT_LIFT, z + r * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 20, endpoint=False)]
    mb.face(points, [(p[0], p[2]) for p in points], mat)


def kiosk():
    mb = kit.MeshBuilder("Fit_InfoKiosk")
    fk.chamfered_box(mb, -0.250, 0.250, -0.210, 0.235, 0.022, 0.150, BLACK, bevel=0.005)
    for x in (-0.20, 0.20):
        for y in (-0.16, 0.18):
            castor(mb, x, y, 0.014)
    with fit_kit.moved(mb, fit_kit.at(tilt=-3.0)):
        fk.chamfered_box(mb, -0.170, 0.170, -0.075, 0.085, 0.140, 1.075, BLACK, bevel=0.006, grain="z")
        for z in (0.36, 0.60, 0.84):
            fk.chamfered_box(mb, -0.1705, 0.1705, -0.0765, -0.0740, z, z + 0.003, STEEL, bevel=0)
        for quarter in ((-0.150, 0.170), (0.150, 0.170), (-0.150, 1.045), (0.150, 1.045)):
            fk.ellipsoid(mb, (quarter[0], -0.075, quarter[1]), (0.005, 0.002, 0.005), STEEL, 8, 4)
    with fit_kit.moved(mb, fit_kit.at(0, 0.065, 1.060, tilt=-14)):
        fk.slab(mb, fk.rounded_rect(-0.215, 0.215, 0.0, 0.440, 0.014), 0.100, BLACK, bevel=0.005, steps=3)
        fit_kit.printed_sheet(mb, -0.172, 0.172, 0.070, 0.385, WINE, y=-0.100)
        for x0, x1, z0, z1 in ((-0.120, 0.120, 0.340, 0.356), (-0.085, 0.085, 0.318, 0.329), (-0.045, 0.045, 0.238, 0.272), (-0.045, 0.045, 0.190, 0.224), (-0.150, 0.150, 0.078, 0.094)):
            fit_kit.printed_sheet(mb, x0, x1, z0, z1, WHITE, y=-0.101)
        for k in range(6):
            fit_kit.printed_sheet(mb, -0.135 + 0.047 * k, -0.103 + 0.047 * k, 0.118, 0.140, WHITE, y=-0.101)
        fk.chamfered_box(mb, -0.016, 0.016, -0.045, -0.035, 0.436, 0.475, STEEL, bevel=0.002)
        fk.chamfered_box(mb, -0.085, 0.085, -0.052, -0.046, 0.452, 0.735, PAPER, bevel=0.001)
        for z in (0.560, 0.665):
            printed_disc(mb, 0.020, z, 0.013, BLACK, y=-0.052)
    with fit_kit.moved(mb, fit_kit.at(0, 0.075)):
        for side in (-1, 1):
            handset(mb, side)
    return fit_kit.finish(mb)


def leaf_frame(mb, width, frosted, handle):
    """Door leaf or side of the booth on the plane y = 0: an open light above, a frosted pane below."""
    half, h, stile = width / 2, BOOTH["h"], 0.072
    for x in (-half, half - stile):
        fk.chamfered_box(mb, x, x + stile, -0.045, 0.0, 0.02, h - 0.05, DARK_WOOD, bevel=0.003, grain="z", uv=(x, 0.3))
    for z0, z1 in ((0.02, 0.215), (1.005, 1.110), (h - 0.175, h - 0.05)):
        fk.chamfered_box(mb, -half + stile, half - stile, -0.043, -0.002, z0, z1, DARK_WOOD, bevel=0.003, uv=(z0, 0.1))
    a, b = -half + stile, half - stile
    for low, high in ((0.215, 1.005), (1.110, h - 0.175)):
        for x0, x1, z0, z1 in ((a, a + 0.010, low, high), (b - 0.010, b, low, high), (a + 0.010, b - 0.010, low, low + 0.010), (a + 0.010, b - 0.010, high - 0.010, high)):
            fk.chamfered_box(mb, x0, x1, -0.036, -0.026, z0, z1, DARK_WOOD, bevel=0.002)
    if frosted:
        fk.chamfered_box(mb, a, b, -0.026, -0.018, 0.215, 1.005, WHITE, bevel=0)
    if handle:
        x = handle * (half - stile / 2)
        fk.rod(mb, [(x, -0.045, 1.06), (x, -0.080, 1.06), (x - handle * 0.09, -0.082, 1.06)], 0.0075, "brass", sides=8)
        fk.ellipsoid(mb, (x, -0.046, 1.06), (0.018, 0.005, 0.018), "brass", 12, 5)


def booth():
    mb = kit.MeshBuilder("Fit_GuardsBooth")
    w, d, h = BOOTH["w"], BOOTH["d"], BOOTH["h"]
    for sx in (-1, 1):
        with fit_kit.moved(mb, fit_kit.at(sx * w / 4, -d / 2)):
            leaf_frame(mb, w / 2, True, -sx)
    for degrees, length, offset in ((90, d / 2, w / 2), (-90, d / 2, w / 2)):
        for s in (-1, 1):
            with fit_kit.moved(mb, fit_kit.at(turn=degrees) @ fit_kit.at(s * d / 4, -offset + 0.045)):
                leaf_frame(mb, length, True, 0)
    with fit_kit.moved(mb, fit_kit.at(turn=180) @ fit_kit.at(0, -d / 2 + 0.045)):
        fk.chamfered_box(mb, -w / 2 + 0.046, w / 2 - 0.046, -0.043, 0.0, 0.02, h - 0.05, DARK_WOOD, bevel=0.003, grain="z")
    fk.chamfered_box(mb, -w / 2 - 0.03, w / 2 + 0.03, -d / 2 - 0.05, d / 2 + 0.02, h - 0.05, h, DARK_WOOD, bevel=0.006)
    fk.chamfered_box(mb, -w / 2 + 0.05, w / 2 - 0.05, -d / 2 + 0.01, d / 2 - 0.05, 0.004, 0.030, DARK_WOOD, bevel=0.002)
    fk.chamfered_box(mb, -w / 2 + 0.05, w / 2 - 0.05, d / 2 - 0.55, d / 2 - 0.05, 0.735, 0.765, OAK, bevel=0.004)
    stool = fit_kit.at(0.05, -0.05)
    with fit_kit.moved(mb, stool):
        mb.lathe([(0.0, 0.448), (0.160, 0.448), (0.168, 0.456), (0.168, 0.476), (0.156, 0.486), (0.0, 0.490)], BLACK, segments=28)
        for k in range(4):
            a = math.pi / 4 + k * math.pi / 2
            fk.rod(mb, [(0.10 * math.cos(a), 0.10 * math.sin(a), 0.45), (0.17 * math.cos(a), 0.17 * math.sin(a), 0.030)], 0.011, STEEL, sides=8)
    lamp = [(0.42, -0.62, h), (0.42, -0.62, h + 0.42), (0.40, -0.70, h + 0.455), (0.36, -0.86, h + 0.450)]
    fk.rod(mb, lamp, 0.008, BLACK, sides=8)
    with fit_kit.moved(mb, fit_kit.at(0.36, -0.88, h + 0.435, tilt=20)):
        fk.chamfered_box(mb, -0.045, 0.045, -0.055, 0.055, -0.012, 0.014, BLACK, bevel=0.004)
        fk.chamfered_box(mb, -0.036, 0.036, -0.046, 0.046, -0.0135, -0.011, WHITE, bevel=0)
    return fit_kit.finish(mb)


def poster(mb, x0, x1, z0, z1, y):
    w, h = x1 - x0, z1 - z0
    fit_kit.printed_sheet(mb, x0, x1, z0, z1, FELT, y=y)
    fit_kit.printed_sheet(mb, x0 + 0.02 * w, x1 - 0.02 * w, z0 + 0.62 * h, z1 - 0.012, BLUE, y=y - 0.001)
    fit_kit.printed_sheet(mb, x0 + 0.05 * w, x1 - 0.05 * w, z0 + 0.02 * h, z0 + 0.60 * h, PAPER, y=y - 0.001)
    fit_kit.printed_sheet(mb, x0 + 0.24 * w, x1 - 0.12 * w, z0 + 0.80 * h, z0 + 0.86 * h, PAPER, y=y - 0.002)
    for low, high, mat in ((0.46, 0.52, WINE), (0.36, 0.40, BLUE)):
        fit_kit.printed_sheet(mb, x0 + 0.05 * w, x1 - 0.05 * w, z0 + low * h, z0 + high * h, mat, y=y - 0.002)


def notice_board():
    mb, half = kit.MeshBuilder("Fit_NoticeBoard"), 0.95
    lean = fit_kit.at(0, -0.15, 0.10, tilt=-7.5)
    with fit_kit.moved(mb, lean):
        for side in (-1, 1):
            x = side * (half - 0.022)
            fk.chamfered_box(mb, x - 0.022, x + 0.022, -0.040, 0.030, -0.030, 1.925, OAK, bevel=0.004, grain="z", uv=(side, 0.2))
        inner = half - 0.044
        for z0, z1 in ((1.700, 1.730), (0.800, 0.842), (0.300, 0.322)):
            fk.chamfered_box(mb, -inner, inner, -0.046, 0.020, z0, z1, OAK, bevel=0.004, uv=(z0, z1))
        fk.chamfered_box(mb, -inner, inner, -0.012, 0.012, 0.842, 1.700, FELT, bevel=0)
        fk.chamfered_box(mb, -inner, inner, -0.018, 0.012, 1.730, 1.890, FELT, bevel=0.002)
        fk.chamfered_box(mb, -inner, inner, -0.030, 0.012, 1.890, 1.915, OAK, bevel=0.004)
        fk.chamfered_box(mb, -inner, inner, 0.000, 0.014, 0.680, 0.800, BLACK, bevel=0)
        fk.chamfered_box(mb, -inner, inner, -0.034, -0.012, 0.322, 0.680, OAK, bevel=0.004)
        fk.chamfered_box(mb, -inner, inner, 0.000, 0.016, 0.000, 0.300, DARK_WOOD, bevel=0.002)
        for x in (-0.70, 0.66):
            fk.chamfered_box(mb, x - 0.085, x + 0.085, -0.052, -0.046, 1.702, 1.728, "brass", bevel=0.001)
            fk.ellipsoid(mb, (x + 0.02, -0.022, 1.812), (0.030, 0.016, 0.014), "brass", 12, 6)
        fit_kit.printed_letters(mb, "CHIESA S. MARIA AD MARTYRES", CAPITALS, 0.036, 0, 1.822, "gilt_bronze", y=-0.018, width=1.16)
        fit_kit.printed_letters(mb, "AVVISI SACRI", CAPITALS, 0.028, 0, 1.762, "gilt_bronze", y=-0.018, width=0.42)
        y = -0.0125
        for x0, x1, z0, z1 in ((-0.60, -0.33, 1.235, 1.625), (0.205, 0.405, 1.350, 1.605), (0.475, 0.755, 1.420, 1.595), (0.465, 0.745, 1.180, 1.365)):
            fit_kit.printed_sheet(mb, x0, x1, z0, z1, PAPER, y=y)
            for k in range(int((z1 - z0) / 0.022) - 3):
                z = z1 - 0.045 - 0.022 * k
                fit_kit.printed_sheet(mb, x0 + 0.030, x1 - 0.030 - 0.04 * (k % 3), z, z + 0.0022, BLACK, y=y - 0.0008)
            fk.ellipsoid(mb, ((x0 + x1) / 2, y - 0.003, z1 - 0.014), 0.006, STEEL, 8, 5)
        poster(mb, -0.275, 0.165, 1.010, 1.620, y)
    for side in (-1, 1):
        x = side * (half - 0.022)
        fk.chamfered_box(mb, x - 0.022, x + 0.022, -0.300, 0.260, 0.058, 0.110, OAK, bevel=0.006, grain="y")
        for y in (-0.25, 0.21):
            castor(mb, x, y, 0.024)
        with fit_kit.moved(mb, fit_kit.at(x, 0.225, 0.10, tilt=14)):
            fk.chamfered_box(mb, -0.014, 0.014, -0.012, 0.012, 0.0, 1.02, OAK, bevel=0.003, grain="z")
    return fit_kit.finish(mb)


def place_desks(plan):
    fk.put_polar(audioguide_desk(), DESK_R, DESK_AZIMUTH, turned=0.8)
    fk.put_polar(shelf_unit(), SHELF_R, DESK_AZIMUTH, 0.001)
    mesh = kiosk()
    for index, (x, y) in enumerate(plan["info_kiosks"]):
        azimuth = math.degrees(math.atan2(x, -y)) % 360
        fk.put_polar(mesh, math.hypot(x, y), azimuth, turned=KIOSK_LEAN[index], name=f"Fit_InfoKiosk_{index + 1}")
    fk.put(booth(), BOOTH["x"], BOOTH["y"], 0.0, 180)
    fk.put_polar(notice_board(), BOARD_R, BOARD_AZIMUTH, turned=-3)
