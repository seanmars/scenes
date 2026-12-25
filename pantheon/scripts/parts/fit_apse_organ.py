"""Console of the Tamburini organ before the aedicule 202.5, with its podium, benches, music stand and microphone stand.

Drawn with the plain back of the console toward -Y, then turned to the azimuth of the aedicule.
"""

import math

import numpy as np

import kit
from parts.fit_apse_kit import BRASS, OAK, WALNUT, put_before
from parts.fit_kit import at, block, curve, finish, mirrored, moved, plate, rail, rectangle
from parts.fit_ornament import tube, turned

AZIMUTH, FRONT_R = 202.5, 17.62
CHERRY = "wood_cherry"
PODIUM_H = 0.120
CONSOLE_HALF, CONSOLE_DEPTH, CONSOLE_TOP = 0.815, 0.780, 1.300
BLACK = "plastic_black"


def place(mesh, x, y, z=0.0, turn=0.0):
    return put_before(mesh, FRONT_R, AZIMUTH, x, y, z, turn)


def console():
    mb = kit.MeshBuilder("Fit_Organ_Console")
    w, d, z0, z1 = CONSOLE_HALF, CONSOLE_DEPTH, PODIUM_H, CONSOLE_TOP
    block(mb, -w - 0.055, w + 0.055, 0.090, 1.90, 0.001, z0, WALNUT, 0.004, skip="z")
    rail(mb, [(-w - 0.055, z0 - 0.016), (w + 0.055, z0 - 0.016)], [(0.0, 0.0), (0.003, 0.0), (0.004, 0.016), (0.0, 0.0165)], BRASS, 0.090, closed=False)
    block(mb, -w, w, 0.0, d, z0 + 0.0005, z1 - 0.028, CHERRY, 0.004, grain="z", skip="z")
    block(mb, -w - 0.018, w + 0.018, -0.018, d * 0.72, z1 - 0.028, z1, CHERRY, 0.006)
    block(mb, -w - 0.012, w + 0.012, -0.012, d * 0.9, z0, z0 + 0.085, CHERRY, 0.005)
    back_panels(mb, w, z0 + 0.085, z1 - 0.030)
    sides(mb, w, d, z0 + 0.085, z1 - 0.03)
    player_side(mb, d)
    music_desk(mb, z1)
    lamps(mb, z1)
    place(finish(mb, 40), 0, 0)


def back_panels(mb, w, z0, z1):
    """Plain back of upright boards between two corner posts, set in a frame."""
    boards = [-w + 0.10, -0.50, -0.42, -0.06, 0.0, 0.33, 0.41, w - 0.10]
    for index, (a, b) in enumerate(zip(boards, boards[1:])):
        shift = 0.43 * index
        corners = rectangle(a + 0.0008, b - 0.0008, z0 + 0.06, z1 - 0.06)
        mb.face([(x, -0.0045, z) for x, z in corners], [(z + shift, x + 2.3 * shift) for x, z in corners], CHERRY)
    for x0, x1 in ((-w, -w + 0.092), (w - 0.092, w)):
        block(mb, x0, x1, -0.010, 0.01, z0, z1, CHERRY, 0.003, grain="z", uv=(0.3 + x0, 0.2))
    for x in (-w + 0.094, w - 0.110):
        block(mb, x, x + 0.016, -0.007, 0.01, z0, z1, CHERRY, 0.002, grain="z", uv=(0.7, x))
    for a, b in ((z0, z0 + 0.062), (z1 - 0.062, z1)):
        block(mb, -w + 0.108, w - 0.108, -0.007, 0.01, a, b, CHERRY, 0.002, uv=(0.2, a))


def sides(mb, w, d, z0, z1):
    with mirrored(mb), moved(mb, at(w, 0, 0, turn=90)):
        rail(mb, rectangle(0.07, d - 0.06, z0 + 0.06, z1 - 0.06), [(0.0, 0.0), (0.006, 0.002), (0.008, 0.012), (0.003, 0.020), (0.0, 0.022)], CHERRY)


def player_side(mb, d):
    """Manuals, stop jambs and pedal board, turned to the wall."""
    for k, (y, z) in enumerate(((d + 0.20, 0.780), (d + 0.11, 0.850), (d + 0.02, 0.920))):
        block(mb, -0.44, 0.44, y - 0.12, y, z - 0.030, z, "marble_black", 0.002)
        for n in range(35):
            x = -0.412 + n * 0.0236
            mb.box(x, x + 0.0224, y - 0.10, y + 0.012, z, z + 0.007, "stucco_white", skip="z")
            if n % 7 not in (2, 6):
                mb.box(x + 0.0165, x + 0.0295, y - 0.10, y - 0.040, z + 0.007, z + 0.017, BLACK, skip="z")
    for side in (-1, 1):
        block(mb, side * 0.638 - 0.188, side * 0.638 + 0.188, d - 0.01, d + 0.262, 0.745, 0.775, CHERRY, 0.004)
        for row in range(4):
            for column in range(4):
                turned_x = side * 0.62 - 0.105 + 0.07 * column
                tube(mb, [(turned_x, d - 0.002, 0.82 + 0.08 * row), (turned_x, d + 0.030, 0.82 + 0.08 * row)], 0.0115, "stucco_white", 8)
    for x in (-0.78, 0.78):
        block(mb, x - 0.022, x + 0.022, d, d + 0.24, PODIUM_H, 0.745, CHERRY, 0.004, grain="z", skip="z")
    for n in range(30):
        x = -0.58 + n * 0.040
        block(mb, x - 0.010, x + 0.010, d - 0.10, d + 0.42, PODIUM_H + 0.045, PODIUM_H + 0.068, WALNUT if n % 7 not in (1, 3, 5) else BLACK, 0.003, grain="y", skip="z")
    block(mb, -0.62, 0.62, d + 0.42, d + 0.46, PODIUM_H, PODIUM_H + 0.078, WALNUT, 0.004)


def music_desk(mb, z):
    """Slatted desk of dark wood that leans on the top of the console."""
    with moved(mb, at(0, 0.34, z, tilt=16)):
        with mirrored(mb):
            cheek = curve([(-0.020, 0.0), (0.020, 0.0), (0.022, 0.050), (0.012, 0.090), (0.024, 0.135), (0.018, 0.170), (0.0, 0.180), (-0.018, 0.165), (-0.014, 0.110), (-0.022, 0.050)], 3)
            with moved(mb, at(0.245, 0, 0)):
                plate(mb, cheek[:-1], -0.014, 0.014, WALNUT, 0.003, back=True)
        for low, high in ((0.024, 0.040), (0.058, 0.078), (0.092, 0.112), (0.126, 0.146)):
            block(mb, -0.240, 0.240, -0.007, 0.007, low, high, WALNUT, 0.002)
        crest = curve([(0.235, 0.158), (0.215, 0.180), (0.10, 0.182), (0.0, 0.176)], 4)
        plate(mb, [(-0.235, 0.158), *crest, *[(-x, h) for x, h in crest[::-1][1:-1]]], -0.008, 0.008, WALNUT, 0.002, back=True)
        block(mb, -0.245, 0.245, -0.012, 0.055, 0.004, 0.018, WALNUT, 0.003)


def lamps(mb, z):
    """Two thin brass goose-necks with small shades that light the desk."""
    for x in (-0.330, 0.330):
        neck = curve([(x, 0.30, z), (x, 0.30, z + 0.24), (x, 0.32, z + 0.385), (x + 0.004, 0.36, z + 0.420), (x + 0.006, 0.40, z + 0.400)], 6)
        tube(mb, neck, 0.0042, BRASS, 7)
        turned(mb, [(0.016, z - 0.0005), (0.016, z + 0.006), (0.006, z + 0.010)], BRASS, 16, centre=(x, 0.30))
        tube(mb, [(x + 0.006, 0.395, z + 0.404), (x + 0.006, 0.415, z + 0.386)], [0.012, 0.015], BLACK, 10)


def player_bench():
    mb = kit.MeshBuilder("Fit_Organ_Bench")
    block(mb, -0.62, 0.62, -0.16, 0.16, 0.620, 0.655, WALNUT, 0.008)
    for x in (-0.54, 0.54):
        block(mb, x - 0.018, x + 0.018, -0.14, 0.14, 0.001, 0.620, WALNUT, 0.005, grain="z")
    block(mb, -0.53, 0.53, -0.015, 0.015, 0.300, 0.370, WALNUT, 0.004)
    place(finish(mb), 0, CONSOLE_DEPTH + 0.62, PODIUM_H)


def wall_bench():
    """Long low bench that stands against the podium of the aedicule."""
    mb = kit.MeshBuilder("Fit_Organ_WallBench")
    half = 1.62
    block(mb, -half, half, -0.170, 0.170, 0.432, 0.462, WALNUT, 0.007)
    block(mb, -half + 0.05, half - 0.05, -0.140, -0.118, 0.345, 0.432, WALNUT, 0.003)
    right = curve([(0.140, 0.0), (0.150, 0.030), (0.105, 0.110), (0.090, 0.220), (0.120, 0.330), (0.130, 0.431)], 4)
    arch = [(0.070 * math.cos(a), 0.070 * math.sin(a)) for a in np.linspace(math.pi, 0, 11)]
    for x in (-half + 0.09, 0.0, half - 0.09):
        with moved(mb, at(x, 0, 0.001, turn=90)):
            plate(mb, [*arch, *right, *[(-u, v) for u, v in right[::-1]]], -0.015, 0.015, WALNUT, 0.003, back=True)
    place(finish(mb), 0.05, 2.30)


def stands():
    """Slim music stand with a twisted wooden stem and a black microphone stand with a cable."""
    mb = kit.MeshBuilder("Fit_Organ_Stands")
    zs = np.linspace(0.12, 1.05, 90)
    for phase in (0.0, math.pi):
        tube(mb, [(0.0065 * math.cos(34 * z + phase), 0.0065 * math.sin(34 * z + phase), z) for z in zs], 0.0085, OAK, 6)
    turned(mb, [(0.010, 0.02), (0.018, 0.03), (0.018, 0.12), (0.011, 0.13)], BLACK, 12)
    for turn in (15, 135, 255):
        with moved(mb, at(turn=turn)):
            tube(mb, curve([(0, -0.010, 0.10), (0, -0.09, 0.075), (0, -0.20, 0.014), (0, -0.225, 0.009)], 4), 0.0085, BLACK, 6)
    with moved(mb, at(0, 0, 1.075, turn=180, tilt=-52)):
        block(mb, -0.225, 0.225, -0.008, 0.008, -0.13, 0.16, WALNUT, 0.003, uv=(0.1, 0.5))
        block(mb, -0.225, 0.225, -0.045, -0.006, -0.145, -0.128, WALNUT, 0.003)
    x, y = 0.125, -0.14
    turned(mb, [(0.0, 0.001), (0.118, 0.001), (0.122, 0.008), (0.118, 0.018), (0.050, 0.030), (0.016, 0.040), (0.014, 0.060)], BLACK, 40, centre=(x, y))
    tube(mb, [(x, y, 0.05), (x, y, 0.62)], 0.0105, BLACK, 12)
    turned(mb, [(0.0105, 0.600), (0.017, 0.606), (0.017, 0.660), (0.008, 0.668)], BLACK, 14, centre=(x, y))
    tube(mb, [(x, y, 0.64), (x, y, 1.02)], 0.0070, BLACK, 10)
    tube(mb, [(x, y, 1.005), (x - 0.01, y + 0.02, 1.06), (x - 0.02, y + 0.07, 1.10)], [0.010, 0.012, 0.015], BLACK, 10)
    cable = curve([(x, y, 0.99), (x + 0.03, y - 0.02, 0.80), (x + 0.012, y, 0.40), (x + 0.05, y + 0.02, 0.05), (x + 0.16, y + 0.06, 0.006), (x + 0.36, y - 0.05, 0.006), (x + 0.42, y + 0.22, 0.006),
                   (x + 0.20, y + 0.34, 0.006), (x + 0.24, y + 0.70, 0.006), (x + 0.55, y + 0.95, 0.006)], 6)
    tube(mb, cable, 0.0036, BLACK, 5)
    place(finish(mb, 44), 1.42, 0.36, 0.0, 6)


def build():
    console()
    player_bench()
    wall_bench()
    stands()
