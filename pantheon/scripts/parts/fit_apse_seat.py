"""Celebrant's seat before the aedicule 157.5: stepped dais with carpet, armchair in crimson damask, sgabelli and the lectern.

Drawn with the back at y = 0 against the podium, front toward -Y, then turned to the azimuth of the aedicule.
"""

import math

import numpy as np

import kit
from parts.fit_apse_kit import BRASS, CARPET, GREY_DAMASK, RED_DAMASK, WALNUT, put_before
from parts.fit_kit import at, block, curve, finish, mirrored, moved, plate, rail, rectangle, run_length, spiral
from parts.fit_ornament import frond, petal, rosette, swelling, tube, turned

AZIMUTH, BACK_R = 157.5, 20.265
DAIS_HALF = 1.30
UPPER, LOWER = (-1.28, 0.36), (-2.38, 0.18)
CARPET_H = 0.006


def place(mesh, x, y, z, turn=0.0, name=None):
    return put_before(mesh, BACK_R, AZIMUTH, x, y, z, turn, name)


def dais():
    mb = kit.MeshBuilder("Fit_Seat_Dais")
    w = DAIS_HALF
    front, top = UPPER
    block(mb, -w, w, front, -0.004, 0.001, top, WALNUT, 0.004, skip="z")
    block(mb, -w, w, LOWER[0], front + 0.001, 0.001, LOWER[1], WALNUT, 0.004, skip="zY")
    for y, z in ((front, top), (LOWER[0], LOWER[1])):
        rail(mb, [(-w, z - 0.040), (w, z - 0.040)], [(0.0, 0.0), (0.008, 0.003), (0.012, 0.012), (0.012, 0.028), (0.006, 0.036), (0.0, 0.038)], WALNUT, y, closed=False, cap=True)
    for x in (-0.55, 0.55):
        slot = [(x + 0.045 * math.cos(a) + (0.02 if math.cos(a) > 0 else -0.02), 0.085 + 0.013 * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 17)[:-1]]
        mb.polygon([(px, LOWER[0] - 0.0015, pz) for px, pz in slot], "void_dark")
    edge = 0.035
    block(mb, -w + edge, w - edge, front + edge, -0.03, top - 0.002, top + CARPET_H, CARPET, 0.002)
    block(mb, -w + edge, w - edge, LOWER[0] + edge, front - 0.014, LOWER[1] - 0.002, LOWER[1] + CARPET_H, CARPET, 0.002)
    block(mb, -0.44, 0.36, -0.98, -0.16, top + CARPET_H - 0.001, top + 0.120, WALNUT, 0.004, skip="z")
    place(finish(mb), 0, 0, 0)


def armchair():
    """High-backed seventeenth-century armchair: turned legs and arm posts, fringe, damask seat and back, gilt finials."""
    mb = kit.MeshBuilder("Fit_Seat_Armchair")
    x, y_front, y_back = 0.310, -0.300, 0.250
    for side in (-1, 1):
        turned_leg(mb, side * x, y_front, 0.700)
        post = curve([(side * x, y_back, 0.0), (side * x, y_back, 0.45), (side * x, y_back + 0.02, 0.80), (side * x, y_back + 0.075, 1.330)], 4)
        for a, b in zip(post, post[1:]):
            bar(mb, a, b, 0.021)
        arm = curve([(y_back + 0.02, 0.705), (0.10, 0.735), (-0.12, 0.715), (y_front, 0.728), (y_front - 0.055, 0.712), (y_front - 0.075, 0.680)], 5)
        tube(mb, [(side * x, y, z) for y, z in arm], np.interp(np.arange(len(arm)), [0, 16, 25], [0.019, 0.021, 0.026]), WALNUT, 10)
        turned(mb, [(0.0, 1.326), (0.017, 1.328), (0.019, 1.336), (0.012, 1.346), (0.020, 1.362), (0.025, 1.380), (0.018, 1.400), (0.008, 1.412), (0.0, 1.422)], BRASS, 16, centre=(side * x, y_back + 0.076))
        for z in (0.110, 0.215):
            block(mb, side * x - 0.013, side * x + 0.013, y_front + 0.02, y_back, z, z + 0.030, WALNUT, 0.004, grain="y")
    block(mb, -x, x, y_front - 0.014, y_front + 0.014, 0.245, 0.335, WALNUT, 0.005)
    block(mb, -x, x, y_back - 0.012, y_back + 0.012, 0.150, 0.185, WALNUT, 0.004)
    padded(mb, x + 0.004, y_front - 0.035, y_back + 0.02, 0.405, 0.525)
    back_cushion(mb, x - 0.015, y_back, 0.690, 1.290)
    return finish(mb, 44)


def turned_leg(mb, x, y, height):
    block(mb, x - 0.023, x + 0.023, y - 0.023, y + 0.023, 0.0005, 0.060, WALNUT, 0.004)
    profile = [(0.016, 0.058), *swelling(0.022, 0.060, 0.076, 4), (0.014, 0.082), (0.020, 0.110), (0.023, 0.140), (0.014, 0.176), *swelling(0.022, 0.178, 0.192, 4), (0.016, 0.200)]
    turned(mb, profile, WALNUT, 16, centre=(x, y), upright=True)
    block(mb, x - 0.023, x + 0.023, y - 0.023, y + 0.023, 0.198, 0.460, WALNUT, 0.004)
    upper = [(0.016, 0.458), *swelling(0.022, 0.460, 0.476, 4), (0.014, 0.484), (0.021, 0.530), (0.024, 0.570), (0.014, 0.630), *swelling(0.023, 0.636, 0.654, 4), (0.018, 0.660), (0.018, height)]
    turned(mb, upper, WALNUT, 16, centre=(x, y), upright=True)


def bar(mb, a, b, half):
    """Square post between two points."""
    rings = [[(p[0] + sx * half, p[1] + sy * half, p[2]) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1), (-1, -1))] for p in (a, b)]
    mb.grid(np.array(rings).transpose(1, 0, 2)[::-1], [a[2], b[2]], np.arange(5) * 2 * half, WALNUT)


def padded(mb, x, y0, y1, z0, z1):
    """Seat: damask over a crowned cushion with a hanging skirt and a fringe line."""
    xs, ys = np.linspace(-1, 1, 11), np.linspace(-1, 1, 11)
    middle, half = (y0 + y1) / 2, (y1 - y0) / 2
    top = [[(x * s, middle + half * t, z1 - 0.028 * (abs(s) ** 4 + abs(t) ** 4)) for s in xs] for t in ys]
    mb.grid(top, xs * x, ys * half, RED_DAMASK)
    rim = [(-1, -1), (1, -1), (1, 1), (-1, 1), (-1, -1)]
    run = np.cumsum([0, 2 * x, 2 * half, 2 * x, 2 * half])
    for k, ((sa, ta), (sb, tb)) in enumerate(zip(rim, rim[1:])):
        steps = np.linspace(0, 1, 11)
        line = [(sa + (sb - sa) * u, ta + (tb - ta) * u) for u in steps]
        upper = [(x * s, middle + half * t, z1 - 0.028 * (abs(s) ** 4 + abs(t) ** 4)) for s, t in line]
        lower = [(x * s, middle + half * t, z0) for s, t in line]
        mb.grid([lower, upper], run[k] + steps * (run[k + 1] - run[k]), [0, z1 - z0], RED_DAMASK)
        tube(mb, [(1.004 * px, middle + 1.004 * (py - middle), z0 + 0.012) for px, py, _ in lower], 0.0045, RED_DAMASK, 6)


def back_cushion(mb, x, y, z0, z1):
    xs, zs = np.linspace(-1, 1, 11), np.linspace(0, 1, 11)

    def point(s, t, side):
        lean = 0.012 + 0.066 * t
        bulge = 0.034 - 0.020 * (abs(s) ** 4 + abs(2 * t - 1) ** 4)
        return x * s, y + lean + side * bulge, z0 + (z1 - z0) * t

    for side in (-1, 1):
        mb.grid([[point(s, t, side) for s in xs] for t in zs], xs * x, zs * (z1 - z0), RED_DAMASK, flip=side > 0)
    edge = [*[(s, 0) for s in xs], *[(1, t) for t in zs[1:]], *[(s, 1) for s in xs[::-1][1:]], *[(-1, t) for t in zs[::-1][1:]]]
    rows = [[point(s, t, side) for s, t in edge] for side in (1, -1)]
    mb.grid(rows, run_length(rows[0]), [0, 0.03], RED_DAMASK)


def sgabello():
    """Carved chair of solid boards: splayed cut-out legs front and back, chamfered seat, shield back with a pierced handle."""
    mb = kit.MeshBuilder("Fit_Seat_Sgabello")
    right = curve([(0.205, 0.0), (0.200, 0.045), (0.160, 0.095), (0.150, 0.170), (0.170, 0.240), (0.140, 0.330), (0.150, 0.400), (0.150, 0.432)], 4)
    arch = [(0.085 * math.cos(a), 0.095 * math.sin(a)) for a in np.linspace(math.pi, 0, 13)]
    outline = [*arch, *right, *[(-px, pz) for px, pz in right[::-1]]]
    for y, tilt in ((-0.155, 9), (0.135, -9)):
        with moved(mb, at(0, y - 0.02 * np.sign(tilt), 0.0035, tilt=-tilt)):
            plate(mb, outline, -0.016, 0.016, WALNUT, 0.004, back=True)
            if y < 0:
                leg_carving(mb)
    block(mb, -0.022, 0.022, -0.16, 0.14, 0.285, 0.335, WALNUT, 0.004, grain="y")
    seat = [(-0.205, -0.215), (0.205, -0.215), (0.215, -0.150), (0.190, 0.190), (-0.190, 0.190), (-0.215, -0.150)]
    with moved(mb, at(0, 0, 0.432, tilt=-90)):
        plate(mb, [(px, -py) for px, py in seat[::-1]], -0.030, 0.0, WALNUT, 0.007, back=True)
    shield = curve([(0.075, 0.0), (0.110, 0.090), (0.165, 0.200), (0.185, 0.300), (0.160, 0.365), (0.178, 0.410), (0.120, 0.425), (0.095, 0.480), (0.050, 0.512), (0.0, 0.522)], 4)
    loop = [*shield, *[(-px, pz) for px, pz in shield[::-1][1:]]]
    with moved(mb, at(0, 0.150, 0.445, tilt=-12)):
        plate(mb, loop, -0.024, 0.0, WALNUT, 0.005, back=True)
        shield_carving(mb)
    return finish(mb, 40)


def leg_carving(mb):
    with moved(mb, at(0, -0.016, 0)), mirrored(mb):
        roll = np.vstack([curve([(0.020, 0.395), (0.080, 0.360), (0.115, 0.300)], 4), spiral((0.098, 0.262), 0.034, 0.010, 40, -1.3, 14)])
        tube(mb, [(px, -0.001, pz) for px, pz in roll], 0.006, WALNUT, 6)
        frond(mb, curve([(0.010, 0.140), (0.060, 0.170), (0.090, 0.210)], 4), 0.016, 0.010, WALNUT, lobes=3)
    with moved(mb, at(0, -0.016, 0.200)):
        rosette(mb, 0.040, 0.014, WALNUT, 6)


def shield_carving(mb):
    with moved(mb, at(0, -0.024, 0)):
        hole = [(0.036 * math.cos(a), -0.0008, 0.395 + 0.020 * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 21)[:-1]]
        mb.polygon(hole, "void_dark")
        tube(mb, hole, 0.005, WALNUT, 6, up=(0, 1, 0), closed=True)
        with moved(mb, at(0, 0, 0.230)):
            rosette(mb, 0.052, 0.016, WALNUT, 8)
        petal(mb, (0, 0.160), (0, 0.030), 0.024, 0.012, WALNUT, lobes=4)
        with mirrored(mb):
            frond(mb, curve([(0.020, 0.090), (0.080, 0.150), (0.120, 0.230), (0.130, 0.310), (0.090, 0.350)], 4), 0.016, 0.010, WALNUT, lobes=5)


def lectern():
    """Tall box covered on the front with damask, bare wooden sides, sloping top with a ledge."""
    mb = kit.MeshBuilder("Fit_Seat_Lectern")
    w, d, front_z, back_z = 0.225, 0.210, 1.200, 1.120
    for side in (-1, 1):
        x = side * w
        corners = [(x, -d, 0.001), (x, d, 0.001), (x, d, back_z), (x, -d, front_z)]
        mb.face(corners, [(p[2], p[1]) for p in corners], WALNUT, flip=side < 0)
        with moved(mb, at(x, 0, 0, turn=90 * side)):
            rail(mb, rectangle(-d + 0.03, d - 0.03, 0.06, 1.06), [(0.0, 0.0), (0.006, 0.002), (0.008, 0.010), (0.003, 0.018), (0.0, 0.020)], WALNUT)
    mb.face([(w, d, 0.001), (-w, d, 0.001), (-w, d, back_z), (w, d, back_z)], [(0, 0), (0, 2 * w), (back_z, 2 * w), (back_z, 0)], WALNUT)
    slope = math.degrees(math.atan2(front_z - back_z, 2 * d))
    with moved(mb, at(0, -d, front_z, tilt=-slope)):
        block(mb, -w - 0.020, w + 0.020, -0.025, 2 * d + 0.030, 0.0, 0.018, WALNUT, 0.004)
        block(mb, -w, w, 2 * d - 0.01, 2 * d + 0.010, 0.017, 0.045, WALNUT, 0.004)
    xs = np.linspace(-w - 0.001, w + 0.001, 25)

    def cloth(x, z):
        return x, -d - 0.005 - 0.004 * (1 - z / 1.2) * (1 + math.sin(21 * x + 1)), z

    zs = np.linspace(0.012, front_z - 0.004, 8)
    mb.grid([[cloth(x, z) for x in xs] for z in zs], xs, zs, GREY_DAMASK)
    for x in (-w - 0.001, w + 0.001):
        rim = [(x, -d + 0.004, z) for z in zs], [cloth(x, z) for z in zs]
        mb.grid(rim if x > 0 else rim[::-1], zs, [0, 0.01], GREY_DAMASK)
    return finish(mb, 40)


def build():
    dais()
    upper, lower = UPPER[1] + CARPET_H, LOWER[1] + CARPET_H
    place(armchair(), -0.04, -0.52, upper + 0.1145)
    chair = sgabello()
    for index, (x, y, z, turn) in enumerate((
        (-0.86, -0.42, upper, 6), (0.84, -0.44, upper, -8), (1.66, -0.40, 0.0, -14),
        (2.12, -0.95, 0.0, -82), (2.16, -1.50, 0.0, -88), (2.10, -2.07, 0.0, -93), (2.17, -2.62, 0.0, -86),
    )):
        place(chair, x, y, z, turn, name=f"{chair.name}_{index + 1}")
    place(lectern(), -0.82, -1.86, lower, 4)
