"""Choir of the canons: a half ring of hooded walnut stalls behind the high altar, benches, platform and stairs.

Stall parts are drawn round the centre of the apse at the origin: x to the viewer's right, y away from the centre.
"""

import math

import numpy as np
from mathutils import Matrix

import dims
import kit
import orders
from parts.cladding import Cladding, PlanPath
from parts.fit_apse_altar import WALL_FRONT
from parts.fit_apse_kit import put, stand
from parts.fit_kit import at, block, curve, finish, mirrored, moved, pillow, plate, rail, rectangle, run_length, spiral
from parts.fit_ornament import frond, lobed, palmette, petal, rosette, swelling, tube, turned

WOOD, FLOOR = "wood_choir", "wood_walnut"
CENTRE_Y = dims.APSE_CENTRE_R
R_COLUMN, R_BACK, R_OUT = 3.80, 4.17, 4.32
STALL_ANGLE, CENTRAL_ANGLE = 15.2, 10.4
STALLS = 5
SPREAD = math.tan(math.radians(STALL_ANGLE / 2))

Z_PLATFORM, Z_SEAT, Z_PEDESTAL = 1.75, 2.20, 2.28
Z_CORNICE, Z_SPRING = 3.605, 3.765
ARCH_R, HOOD_R, SHELL_R = 0.420, 0.492, 0.352
HOOD_FRONT, RING_Y = 3.715, 4.040
FLUTES = 13
COLUMN_GIRTH = 1.28

CENTRAL_BACK = 3.95
BENCH_R, BENCH_ANGLE = 2.92, 16.0
BENCH_START = 21.0
STAIR_HALF, STAIR_FRONT, STAIR_BACK, Z_STAIR = 1.97, 20.62, 22.25, 0.61

PANEL_RIM = [(0.0, 0.0), (0.010, 0.001), (0.017, 0.006), (0.018, 0.013), (0.013, 0.020), (0.010, 0.030), (0.004, 0.036), (0.0, 0.038)]
UPPER_PANEL, LOWER_PANEL = (3.130, 3.545), (2.330, 3.050)


def cornice_profile():
    h = Z_SPRING - Z_CORNICE
    return [
        (0.0, 0.0), (0.008, 0.002), (0.008, 0.028), (0.014, 0.032), *orders.cyma_reversa((0.014, 0.036), (0.040, 0.085), 8),
        (0.046, 0.088), (0.046, 0.122), (0.052, 0.128), (0.056, 0.140), (0.056, h), (0.0, h),
    ]


def board(mb, x0, x1, z0, z1, y, mat=WOOD, shift=0.0):
    corners = rectangle(x0, x1, z0, z1)
    mb.face([(x, y, z) for x, z in corners], [(z + shift, x + 1.7 * shift) for x, z in corners], mat)


def panelled_back(mb, half, y, panel_half, peaks, relief=(0.036, 0.036)):
    """Back of a seat: upright boards, two moulded frames and a raised field in each."""
    edges = np.linspace(-half, half, 5)
    for k, (a, b) in enumerate(zip(edges, edges[1:])):
        board(mb, a, b, Z_SEAT - 0.02, Z_SPRING, y, shift=0.37 * k)
    for (z0, z1), peak, rise in zip((UPPER_PANEL, LOWER_PANEL), peaks, relief):
        rail(mb, rectangle(-panel_half, panel_half, z0, z1), PANEL_RIM, WOOD, y)
        inset = 0.092
        x = panel_half - inset
        if peak:
            pillow(mb, -x, x, z0 + inset, z1 - inset, 0.004, rise, 0.05, WOOD, y, grain="x", peak=True)
        else:
            pillow(mb, -x, 0.0, z0 + inset, z1 - inset, 0.004, 0.013, 0.030, WOOD, y)
            pillow(mb, 0.0, x, z0 + inset, z1 - inset, 0.004, 0.013, 0.030, WOOD, y)


def seat(mb, y_back):
    half = R_BACK * SPREAD - 0.130
    block(mb, -half, half, 3.545, y_back, Z_SEAT - 0.040, Z_SEAT, WOOD, 0.010)
    block(mb, -half, half, 3.60, 3.64, Z_PLATFORM + 0.002, Z_SEAT - 0.040, WOOD, 0.002, skip="YzZ")
    clear = 3.60 * SPREAD - 0.135
    rail(mb, rectangle(-clear + 0.05, clear - 0.05, Z_PLATFORM + 0.07, Z_SEAT - 0.09), PANEL_RIM, WOOD, 3.60)


def stall_mesh():
    mb = kit.MeshBuilder("Fit_Choir_Stall")
    inner_back = R_BACK * SPREAD - 0.024
    panelled_back(mb, inner_back, R_BACK, 0.405, (True, False))
    seat(mb, R_BACK)
    c = Cladding(mb.name)
    c.mb = mb
    front = 3.88
    inner_front = front * SPREAD - 0.024
    inside = [(-inner_front, front), (-inner_back, R_BACK), (inner_back, R_BACK), (inner_front, front)]
    c.course(cornice_profile(), PlanPath(inside), Z_CORNICE, WOOD)
    hood(mb)
    shell_niche(mb)
    with moved(mb, at(0, HOOD_FRONT + 0.012, Z_SPRING + HOOD_R - 0.006)):
        acroterion(mb, 1.14)
    return finish(mb, 40)


def hood(mb):
    """Round arch with a moulded front, plain soffit and barrel roof."""
    for side in (-1, 1):
        x0, x1 = sorted((side * (ARCH_R - 0.012), side * 0.545))
        mb.box(x0, x1, HOOD_FRONT + 0.03, R_BACK, Z_SPRING - 0.004, Z_SPRING - 0.0015, WOOD, skip="xXyY")
    angles = np.radians(np.linspace(0, 180, 33))
    path = [(HOOD_R * math.cos(a), Z_SPRING + HOOD_R * math.sin(a)) for a in angles]
    band = HOOD_R - ARCH_R
    profile = [(-0.014, 0.0), (0.010, 0.0), (0.016, 0.004), (0.018, 0.012), (0.014, 0.020), (0.006, 0.023), (0.006, 0.050), (0.010, 0.053), (0.010, 0.060), (0.0, band), (-0.012, band)]
    rail(mb, path, profile, WOOD, HOOD_FRONT, closed=False)
    for r, y0, y1, flip in ((HOOD_R, HOOD_FRONT + 0.012, R_OUT, False), (ARCH_R, HOOD_FRONT + 0.012, RING_Y, True)):
        rows = [[(r * math.cos(a), y, Z_SPRING + r * math.sin(a)) for a in angles] for y in np.linspace(y0, y1, 3)]
        mb.grid(rows, angles * r, np.linspace(y0, y1, 3), WOOD, flip=not flip)


def shell_niche(mb):
    """Inner ring and the carved scallop: sunk flutes with round ends that run to a half disc on the cornice."""
    angles = np.radians(np.linspace(0, 180, 33))
    path = [(ARCH_R * math.cos(a), Z_SPRING + ARCH_R * math.sin(a)) for a in angles]
    band = ARCH_R - SHELL_R
    profile = [(0.0, 0.0), (0.0, 0.034), (-0.004, 0.038), (-0.008, 0.044), (-0.006, band - 0.004), (-0.012, band), (-0.040, band)]
    rail(mb, path, profile, WOOD, RING_Y, closed=False)
    rim, columns = RING_Y + 0.036, FLUTES * 8
    fan = np.radians(np.linspace(0, 180, columns + 1))
    lateral = np.linspace(0, 2 * FLUTES, columns + 1) % 2.0 - 1.0
    radii = SHELL_R * np.array([1.0, 0.975, 0.95, 0.925, 0.89, 0.85, 0.78, 0.66, 0.52, 0.38, 0.25, 0.17])
    rows = []
    for r in radii:
        share = r / SHELL_R
        bowl = 0.085 * math.sqrt(max(1 - share**2, 0.0))
        cap = np.clip((share - 0.88) / 0.085, 0, None)
        depth = np.sqrt(np.clip(1 - (lateral / 0.80) ** 2 - cap**2, 0, 1)) * (0.007 + 0.013 * share)
        rows.append([(r * math.cos(a), rim + bowl + d, Z_SPRING + r * math.sin(a)) for a, d in zip(fan, depth)])
    mb.grid(rows, np.array([fan * r for r in radii]), SHELL_R - radii, WOOD)
    hinge = [(0.17 * SHELL_R + 0.012, 0.0), (0.17 * SHELL_R + 0.012, 0.012), (0.17 * SHELL_R + 0.004, 0.020), (0.17 * SHELL_R - 0.006, 0.014), (0.030, 0.010), (0.022, 0.022), (0.0, 0.026)]
    points = [[(r * math.cos(a), rim + 0.084 - d, Z_SPRING + r * math.sin(a)) for a in angles[::2]] for r, d in hinge]
    mb.grid(points, angles[::2] * 0.07, run_length(hinge), WOOD)


def acroterion(mb, size=1.0):
    """Pierced palmette on two rosettes, about 0.27 m high; the base follows the crown of the arch."""
    s = size
    with moved(mb, at(scale=s)):
        with moved(mb, at(0, 0, 0.112)):
            palmette(mb, 0.205, 0.160, 0.024, WOOD, 9)
            back = [(0.092 * math.cos(a), 0.064 + 0.086 * math.sin(a)) for a in np.linspace(-0.4, math.pi + 0.4, 14)]
            plate(mb, back, 0.0, 0.026, WOOD, 0.002, back=True)
        plate(mb, [(-0.060, 0.030), (0.060, 0.030), (0.044, 0.120), (-0.044, 0.120)], 0.0, 0.026, WOOD, 0.002, back=True)
        block(mb, -0.020, 0.020, -0.014, 0.0, 0.098, 0.118, WOOD, 0.003)
        with mirrored(mb):
            with moved(mb, at(0.062, -0.004, 0.078)):
                rosette(mb, 0.034, 0.022, WOOD, 6)
            roll = np.vstack([curve([(0.010, 0.010), (0.024, 0.062), (0.022, 0.092)], 4), spiral((0.062, 0.078), 0.045, 0.040, 160, -0.98, 16)])
            tube(mb, [(x, -0.006, z) for x, z in roll], 0.0075, WOOD, 7)
            foot = curve([(0.006, 0.020), (0.060, 0.026), (0.120, 0.004), (0.178, -0.034)], 5)
            frond(mb, foot, 0.026, 0.022, WOOD, lobes=3, back=0.020)
            tail = np.vstack([curve([(0.080, 0.034), (0.118, 0.030)], 4), spiral((0.128, 0.012), 0.019, 0.007, 100, -1.1, 10)])
            tube(mb, [(x, -0.004, z) for x, z in tail], 0.0060, WOOD, 6)
            petal(mb, (0.030, 0.016), (0.030, 0.050), 0.012, 0.014, WOOD)


def column_mesh():
    """Fluted three-quarter column on an arm block with the partition behind it, its cornice block and the leaf on top."""
    mb = kit.MeshBuilder("Fit_Choir_Column")
    c = Cladding(mb.name)
    c.mb = mb
    arm_block(mb, c)
    block(mb, -0.024, 0.024, 3.83, R_OUT, Z_SEAT - 0.02, Z_SPRING, WOOD, 0.002, grain="z", skip="Yz")
    with moved(mb, Matrix.Translation((0, R_COLUMN, Z_PEDESTAL)) @ Matrix.Diagonal((COLUMN_GIRTH, COLUMN_GIRTH, 1, 1))):
        shaft(mb, Z_CORNICE - Z_PEDESTAL)
    w, front = 0.082, R_COLUMN - 0.082
    c.course(cornice_profile(), PlanPath([(-w, 3.93), (-w, front), (w, front), (w, 3.93)]), Z_CORNICE, WOOD)
    mb.box(-w - 0.002, w + 0.002, front, R_BACK, Z_CORNICE, Z_SPRING, WOOD, skip="xXyY")
    with moved(mb, at(0, front - 0.036, Z_SPRING - 0.002)):
        leaf_finial(mb)
    return finish(mb, 40)


def arm_block(mb, c):
    x, front = 0.135, 3.52
    block(mb, -x, x, front, R_BACK, Z_PLATFORM + 0.002, Z_PEDESTAL - 0.045, WOOD, 0.004, skip="YzZ")
    path = PlanPath([(-x, R_BACK), (-x, front), (x, front), (x, R_BACK)])
    c.course([(0.0, 0.0), (0.006, 0.004), *orders.cyma_reversa((0.006, 0.006), (0.020, 0.022), 6), (0.026, 0.024), (0.028, 0.034), (0.024, 0.043), (0.0, 0.045)], path, Z_PEDESTAL - 0.045, WOOD)
    mb.box(-x, x, front, R_BACK, Z_PLATFORM, Z_PEDESTAL, WOOD, skip="xXyYz")
    rail(mb, rectangle(-x + 0.035, x - 0.035, Z_PLATFORM + 0.06, Z_PEDESTAL - 0.09), PANEL_RIM, WOOD, front)


def shaft(mb, height):
    """Slender column: Attic base, plain swelling lower third with a crown of tongues, fluted upper part, leaf capital."""
    block(mb, -0.074, 0.074, -0.074, 0.074, 0.0, 0.026, WOOD, 0.003, skip="z")
    turned(mb, [(0.060, 0.026), *swelling(0.072, 0.026, 0.050, 6), (0.060, 0.052), (0.058, 0.060), *swelling(0.066, 0.062, 0.078, 5), (0.058, 0.082), (0.054, 0.090)], WOOD, 32, upright=True)
    third = 0.52
    turned(mb, [(0.054, 0.090), (0.0565, 0.20), (0.0575, 0.32), (0.0570, 0.44), (0.0560, third)], WOOD, 32, upright=True)
    turned(mb, [(0.0560, third - 0.004), (0.0585, third), (0.0590, third + 0.010), (0.0570, third + 0.022), (0.0530, third + 0.026)], WOOD, 96, lobed(16, 0.08, 0.5), upright=True)
    top = height - 0.085
    flutes = 16
    turned(mb, [(0.0540, third + 0.020), (0.0530, (third + top) / 2), (0.0505, top - 0.012), (0.0505, top)], WOOD, flutes * 6, lambda a, share: 1 - 0.105 * np.clip(np.abs(np.sin(flutes * a / 2)) - 0.22, 0, 1) ** 0.6, upright=True)
    turned(mb, [(0.0520, top - 0.002), (0.0580, top + 0.002), (0.0590, top + 0.008), (0.0560, top + 0.013), (0.0510, top + 0.016), (0.0505, top + 0.036)], WOOD, 32, upright=True)
    turned(mb, [(0.0510, top + 0.034), (0.0600, top + 0.040), (0.0680, top + 0.052), (0.0680, top + 0.060)], WOOD, 96, lobed(16, 0.10, 0.5), upright=True)
    block(mb, -0.072, 0.072, -0.072, 0.072, top + 0.060, top + 0.085, WOOD, 0.003)


def leaf_finial(mb):
    """Upright leaf between two hoods, about 0.21 m high."""
    block(mb, -0.034, 0.034, -0.008, 0.030, 0.0, 0.020, WOOD, 0.003)
    turned(mb, [(0.012, 0.018), (0.016, 0.040), (0.026, 0.052), (0.018, 0.062)], WOOD, 12, centre=(0.0, 0.008))
    with moved(mb, at(0, 0.0, 0.056)):
        petal(mb, (0, 0), (0, 0.150), 0.020, 0.022, WOOD, lobes=3)
        with mirrored(mb):
            frond(mb, curve([(0.004, 0.0), (0.022, 0.036), (0.034, 0.082), (0.052, 0.102)], 4), 0.014, 0.018, WOOD, lobes=3)
            frond(mb, curve([(0.004, 0.0), (0.032, 0.010), (0.050, 0.040), (0.066, 0.044)], 4), 0.012, 0.016, WOOD, lobes=2)
        plate(mb, [(-0.012, 0.0), (0.012, 0.0), (0.030, 0.060), (0.010, 0.120), (-0.010, 0.120), (-0.030, 0.060)], 0.0, 0.016, WOOD, 0.002, back=True)


def central_stall():
    """Wider flat seat of the dean with a carved curved pediment."""
    mb = kit.MeshBuilder("Fit_Choir_CentralStall")
    y, half = CENTRAL_BACK, 0.690
    panelled_back(mb, half, y, 0.480, (True, True), (0.036, 0.062))
    seat_half = R_COLUMN * math.sin(math.radians(CENTRAL_ANGLE)) - 0.13
    block(mb, -seat_half, seat_half, 3.42, y, Z_SEAT - 0.040, Z_SEAT, WOOD, 0.010)
    block(mb, -seat_half, seat_half, 3.50, 3.54, Z_PLATFORM + 0.002, Z_SEAT - 0.04, WOOD, 0.002, skip="YzZ")
    rail(mb, rectangle(-seat_half + 0.07, seat_half - 0.07, Z_PLATFORM + 0.07, Z_SEAT - 0.09), PANEL_RIM, WOOD, 3.50)
    c = Cladding(mb.name)
    c.mb = mb
    c.course(cornice_profile(), PlanPath([(-half, y), (half, y)]), Z_CORNICE, WOOD)
    block(mb, -0.585, 0.585, y - 0.045, y + 0.02, Z_SPRING - 0.002, 3.900, WOOD, 0.003)
    c.course([(0.045, 0.0), (0.050, 0.002), (0.058, 0.010), (0.062, 0.012), (0.062, 0.026), (0.040, 0.026)], PlanPath([(-0.60, y), (0.60, y)]), 3.892, WOOD, cap=True)
    pediment(mb, y - 0.040)
    with mirrored(mb):
        side_bracket(mb, y - 0.045)
    return finish(mb, 40)


def pediment(mb, y):
    foot = 3.916
    wing = curve([(0.585, foot + 0.012), (0.480, foot + 0.018), (0.370, foot + 0.056), (0.230, foot + 0.138), (0.100, foot + 0.178), (0.0, foot + 0.186)], 5)
    top = [*wing, *[(-x, z) for x, z in wing[::-1][1:]]]
    plate(mb, [(-0.585, foot), (0.585, foot), *top], y, y + 0.055, WOOD, 0.002, back=True)
    profile = [(0.0, 0.0), (0.030, 0.0), (0.034, 0.005), (0.034, 0.012), (0.026, 0.018), (0.018, 0.028), (0.006, 0.034), (0.0, 0.036)]
    rail(mb, top, profile, WOOD, y, closed=False, cap=True)
    with mirrored(mb):
        with moved(mb, at(0.098, y - 0.004, foot + 0.072)):
            rosette(mb, 0.050, 0.026, WOOD, 7)
            tube(mb, [(0.057 * math.cos(a), -0.004, 0.057 * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 25)[:-1]], 0.0055, WOOD, 6, up=(0, 1, 0), closed=True)
        with moved(mb, at(0.262, y - 0.004, foot + 0.045)):
            rosette(mb, 0.030, 0.018, WOOD, 6)
        with moved(mb, at(0, y - 0.002, foot)):
            for path, width, lobes in (
                ([(0.160, 0.110), (0.205, 0.098), (0.222, 0.060), (0.262, 0.012), (0.308, 0.040)], 0.013, 4),
                ([(0.150, 0.030), (0.186, 0.034), (0.206, 0.052)], 0.012, 2),
                ([(0.300, 0.050), (0.336, 0.046), (0.380, 0.026), (0.430, 0.024)], 0.013, 3),
                ([(0.302, 0.030), (0.350, 0.014), (0.420, 0.012), (0.500, 0.010)], 0.009, 0),
            ):
                frond(mb, curve(path, 5), width, 0.016, WOOD, lobes=lobes)
            roll = spiral((0.350, 0.024), 0.018, 0.005, 180, 1.2, 12)
            tube(mb, [(x, -0.003, z) for x, z in roll], 0.0045, WOOD, 6)
    with moved(mb, at(0, y + 0.010, foot + 0.180)):
        acroterion(mb, 0.86)


def side_bracket(mb, y):
    """Rosettes and leaves that finish the end of the attic, with a half palmette leaning outward."""
    plate(mb, [(0.590, Z_SPRING), (0.668, Z_SPRING), (0.676, Z_SPRING + 0.090), (0.650, Z_SPRING + 0.200), (0.590, Z_SPRING + 0.200)], y + 0.004, y + 0.050, WOOD, 0.003, back=True)
    for z in (0.048, 0.132):
        with moved(mb, at(0.632, y, Z_SPRING + z)):
            rosette(mb, 0.040, 0.024, WOOD, 7)
    with moved(mb, at(0, y + 0.004, Z_SPRING + 0.176)):
        for path, width in (
            ([(0.640, -0.010), (0.652, 0.040), (0.640, 0.094)], 0.018),
            ([(0.630, -0.008), (0.612, 0.036), (0.580, 0.066)], 0.015),
            ([(0.622, -0.006), (0.584, 0.018), (0.540, 0.034)], 0.013),
            ([(0.616, -0.012), (0.570, 0.000), (0.516, 0.006)], 0.012),
        ):
            frond(mb, curve(path, 4), width, 0.018, WOOD, lobes=2, back=0.018)


def end_pier():
    """Plain panelled boards that close the ring beside the corner pilasters of the apse."""
    mb = kit.MeshBuilder("Fit_Choir_End")
    c = Cladding(mb.name)
    c.mb = mb
    x0, x1, front = 3.865, 4.315, CENTRE_Y + 0.135
    with mirrored(mb):
        block(mb, x0, x1, front, front + 0.14, Z_PLATFORM + 0.002, Z_SPRING, WOOD, 0.002, grain="z", skip="z")
        for z0, z1 in ((Z_PLATFORM + 0.09, Z_SEAT - 0.02), LOWER_PANEL, UPPER_PANEL):
            rail(mb, rectangle(x0 + 0.055, x1 - 0.055, z0, z1), PANEL_RIM, WOOD, front)
        c.course(cornice_profile(), PlanPath([(x0, front + 0.14), (x0, front), (x1, front), (x1, front + 0.14)]), Z_CORNICE, WOOD)
    return finish(mb, 40)


def bench_mesh():
    """Low bench before the seats: panelled front toward the altar, slab on top."""
    mb = kit.MeshBuilder("Fit_Choir_Bench")
    half = math.tan(math.radians(BENCH_ANGLE / 2))
    near = BENCH_R * half - 0.0015
    y, top = BENCH_R, 2.175
    board(mb, -near, near, Z_PLATFORM + 0.001, top - 0.034, y)
    for a, b in ((-near + 0.045, -0.030), (0.030, near - 0.045)):
        rail(mb, rectangle(a, b, Z_PLATFORM + 0.085, top - 0.075), PANEL_RIM, WOOD, y)
        pillow(mb, a + 0.060, b - 0.060, Z_PLATFORM + 0.145, top - 0.135, 0.002, 0.012, 0.022, WOOD, y, grain="x")
    rows = [(-0.024, top - 0.034), (-0.030, top - 0.026), (-0.030, top - 0.008), (-0.022, top), (0.300, top), (0.300, Z_PLATFORM)]
    points = [[(-(near + d * half), y + d, z), (near + d * half, y + d, z)] for d, z in rows]
    mb.grid(points, [-near, near], run_length(rows), WOOD)
    mb.grid([[(-near, y, top - 0.034), (near, y, top - 0.034)], points[0]], [-near, near], [0, 0.024], WOOD)
    c = Cladding(mb.name)
    c.mb = mb
    c.course([(0.0, 0.0), (0.016, 0.0), (0.016, 0.050), (0.006, 0.062), (0.0, 0.064)], PlanPath([(-near, y), (near, y)]), Z_PLATFORM, WOOD)
    return finish(mb, 34)


def bench_ends():
    mb = kit.MeshBuilder("Fit_Choir_BenchEnds")
    for angle in (BENCH_START, BENCH_START + 3 * BENCH_ANGLE):
        for side in (-1, 1):
            with moved(mb, at(0, CENTRE_Y, 0, turn=-side * angle)):
                block(mb, -0.022, 0.022, BENCH_R - 0.045, BENCH_R + 0.315, Z_PLATFORM + 0.001, 2.215, WOOD, 0.006, grain="z", skip="z")
    stand(mb)


def platform():
    """Board floor of the choir with the marble stairs behind the altar."""
    c = Cladding("Fit_Choir_Platform")
    mb, z = c.mb, Z_PLATFORM
    r, x1 = 4.42, 4.47
    width = 0.236
    for k in range(math.floor(-x1 / width), math.ceil(x1 / width)):
        a, b = max(k * width, -x1), min((k + 1) * width - 0.002, x1)
        reach = min(math.sqrt(max(r * r - max(abs(a), abs(b)) ** 2, 0.0)), r)
        y0 = STAIR_BACK if abs((a + b) / 2) < STAIR_HALF else STAIR_FRONT - 0.13
        shift = c.uv_shift()
        quad = [(a, y0), (b, y0), (b, CENTRE_Y + reach), (a, CENTRE_Y + reach)]
        mb.face([(x, y, z) for x, y in quad], [(y + shift[0], x + shift[1]) for x, y in quad], FLOOR)
    count = 7
    rise, tread = (z - Z_STAIR) / count, (STAIR_BACK - STAIR_FRONT) / (count - 1)
    mb.box(-STAIR_HALF, STAIR_HALF, WALL_FRONT, STAIR_FRONT, Z_STAIR - 0.1, Z_STAIR, "marble_white", skip="xXyYz")
    for k in range(count):
        y = STAIR_FRONT + k * tread
        mb.box(-STAIR_HALF, STAIR_HALF, y, y + tread, Z_STAIR + k * rise, Z_STAIR + (k + 1) * rise, "marble_white", skip="xXYz" + ("Z" if k == count - 1 else ""))
    for side in (-1, 1):
        x = side * STAIR_HALF
        points = [(x, STAIR_FRONT, Z_STAIR), (x, STAIR_BACK, Z_STAIR), (x, STAIR_BACK, z), (x, STAIR_FRONT, z)]
        mb.face(points, [(p[1], p[2]) for p in points], "marble_white", flip=side < 0)
    stand(mb, 30)


def around(mesh, angle, name):
    """Turns a part to its angle from the axis, positive toward the viewer's right."""
    put(mesh, 0, CENTRE_Y, 0, -angle, name=name)


def build():
    platform()
    stall, column, bench = stall_mesh(), column_mesh(), bench_mesh()
    around(central_stall(), 0, "Fit_Choir_CentralStall")
    put(end_pier(), name="Fit_Choir_End")
    for side, letter in ((-1, "L"), (1, "R")):
        for k in range(STALLS + 1):
            around(column, side * (CENTRAL_ANGLE + k * STALL_ANGLE), f"{column.name}_{letter}{k + 1}")
        for k in range(STALLS):
            around(stall, side * (CENTRAL_ANGLE + (k + 0.5) * STALL_ANGLE), f"{stall.name}_{letter}{k + 1}")
        for k in range(3):
            around(bench, side * (BENCH_START + (k + 0.5) * BENCH_ANGLE), f"{bench.name}_{letter}{k + 1}")
    bench_ends()
