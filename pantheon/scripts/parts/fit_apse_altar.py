"""High altar of the apse: steps with carpet, inlaid front, mensa with cloths, gradine, altar cards, and the low wall beside it."""

import math

import numpy as np

import kit
import orders
from parts import fit_apse_candles as candles
from parts.cladding import Cladding, PlanPath, flat
from parts.fit_apse_kit import AGED, CARPET, GIALLO_WALL, GILT, GOLD_DAMASK, LINEN, put, stand
from parts.fit_kit import at, block, contour, curve, finish, left_of, mirrored, moved, plate, rail, rectangle, run_length, spiral
from parts.fit_ornament import disc, frond, petal, rosette, shell, tube

WHITE, GIALLO, PAVONAZZETTO = "marble_white", "marble_giallo", "marble_pavonazzetto"
PORPHYRY, GREEN, ROSY, VIOLET = "porphyry_plain", "marble_green", "marble_portasanta", "marble_fior_pesco"
PAPER, GREEN_GREY = "paper_print", "marble_green_grey"

Z_PLATFORM = 0.14
PLATFORM_BACK = 18.42
STEP_FRONTS = (17.40, 17.76, 18.12)
STEP_HALF = (2.79, 2.38, 1.97)
STEP_TOPS = (0.30, 0.455, 0.61)
NOSE = 0.030
CARPET_H = 0.007
RUNNER_HALF = 0.55
SIDE_RUNNER = (18.15, 18.76)

ALTAR_HALF, ALTAR_FRONT = 1.84, 18.80
PEDESTAL_HALF, PEDESTAL_FRONT, ALTAR_BACK = 1.90, 19.26, 19.92
Z_FOOT, Z_MENSA = 0.61, 1.73
PANEL_Z = (0.850, 1.480)
PANEL_MIDDLE = (PANEL_Z[0] + PANEL_Z[1]) / 2
OVAL_X, OVAL_R = 0.345, 0.250
RING_R = 0.365
Z_LEDGE, Z_GRADINE = 1.81, 2.19
RISER_FRONT = 19.45
CANDLE_Y = 19.632

WALL_FRONT, WALL_BACK = 20.30, 20.62
WALL_X = (1.97, 4.50)
WALL_RETURN_Y = 21.16
Z_WALL_DADO, Z_WALL = 0.94, 1.77
WALL_PANELS = (2.34, 3.20, 4.06)
WALL_PANEL_SIZE = (0.50, 0.39)
WALL_PANEL_Z = 1.355


def step_outline(half, front, back):
    return [(-half, back), (-half, front), (half, front), (half, back)]


def step_profile(height):
    lower = height - 0.088
    profile = [(0.0, 0.0), (0.0, lower)] + orders.cavetto((0.0, lower), (0.018, lower + 0.020), 4) + [(0.024, lower + 0.020), (0.024, height - 0.060)]
    return profile + [(NOSE + 0.030 * math.cos(a), height - 0.030 + 0.030 * math.sin(a)) for a in np.linspace(-math.pi / 2, math.pi / 2, 9)]


def steps():
    c = Cladding("Fit_HighAltar_Steps")
    bottom = Z_PLATFORM
    for index, (half, front, top) in enumerate(zip(STEP_HALF, STEP_FRONTS, STEP_TOPS)):
        c.course(step_profile(top - bottom), PlanPath(step_outline(half, front, WALL_FRONT)), bottom, WHITE)
        inner_half = STEP_HALF[index + 1] if index < 2 else 0.0
        inner_front = STEP_FRONTS[index + 1] if index < 2 else WALL_FRONT
        tread(c, half + NOSE, front - NOSE, inner_half, inner_front, top)
        bottom = top
    for x in (-STEP_HALF[0], STEP_HALF[0]):
        c.mb.box(x - 0.02, x + 0.02, PLATFORM_BACK, WALL_FRONT, 0, Z_PLATFORM + 0.002, WHITE, skip="zY")
    stand(c.mb, 34)
    carpet()


def tread(c, half, front, inner_half, inner_front, z):
    """Slabs of one tread round three sides, or the whole landing when inner_half is zero."""
    if not inner_half:
        cuts = [-half, -0.92, 0.35, 1.28, half]
        for a, b in zip(cuts, cuts[1:]):
            floor_slab(c, [(a, front), (b, front), (b, inner_front), (a, inner_front)], z)
        return
    cuts = [-half, *c.rng.sample([-1.6, -0.9, -0.3, 0.5, 1.1, 1.7], 3), half]
    cuts.sort()
    for a, b in zip(cuts, cuts[1:]):
        inner = [(min(b, inner_half), inner_front), (max(a, -inner_half), inner_front)]
        floor_slab(c, [(a, front), (b, front), *inner], z)
    for side in (-1, 1):
        split = c.rng.uniform(18.7, 19.2)
        for y0, y1 in ((front, split), (split, WALL_FRONT)):
            quad = [(side * half, y0), (side * half, y1), (side * inner_half, y1), (side * inner_half, max(y0, inner_front))]
            floor_slab(c, quad if side > 0 else quad[::-1], z)


def floor_slab(c, outline, z, mat=WHITE, x_dir=(1, 0, 0)):
    c.mb.polygon([(x, y, z) for x, y in outline], mat, x_dir=x_dir, uv_offset=c.uv_shift())


def carpet():
    mb = kit.MeshBuilder("Fit_HighAltar_Carpet")
    y0, y1 = STEP_FRONTS[2] - NOSE + 0.012, ALTAR_FRONT
    block(mb, -STEP_HALF[2], STEP_HALF[2], y0, y1, Z_FOOT - 0.002, Z_FOOT + CARPET_H, CARPET, 0.002)
    front = [(-y, z) for y, z in runner_line([(-f, t) for f, t in zip(STEP_FRONTS, STEP_TOPS)], -y0, 0.42)]
    runner(mb, front, lambda out, w: (w, out), RUNNER_HALF)
    middle, half = sum(SIDE_RUNNER) / 2, (SIDE_RUNNER[1] - SIDE_RUNNER[0]) / 2
    side = runner_line(list(zip(STEP_HALF, STEP_TOPS)), STEP_HALF[2] - 0.004, 0.30, Z_PLATFORM)
    with mirrored(mb):
        runner(mb, side, lambda out, w: (out, middle + w), half)
    stand(mb, 50)


def runner_line(risers, start, reach, foot=Z_PLATFORM):
    """Carpet line (out, z) from the landing down the steps; risers: (riser position, top of the step), lowest first."""
    line = [(start, Z_FOOT + CARPET_H)]
    lower_tops = [foot, STEP_TOPS[0], STEP_TOPS[1]]
    for (riser, top), below in reversed(list(zip(risers, lower_tops))):
        t = CARPET_H
        line += [(riser + 0.030, top + t), (riser + 0.050, top + t * 0.4), (riser + 0.062 + t * 0.6, top - 0.014), (riser + 0.063 + t * 0.6, top - 0.034),
                 (riser + 0.050, top - 0.064), (riser + 0.030, top - 0.090), (riser + 0.020, below + 0.030), (riser + 0.030, below + t)]
    return line + [(risers[0][0] + reach, foot + t)]


def runner(mb, line, plan, half):
    line = np.array(line)
    under = line + (left_of(line) if line[-1][0] < line[0][0] else -left_of(line)) * CARPET_H
    rows, us = [], run_length(line)
    for points, w in ((under, -half), (line, -half), (line, half), (under, half)):
        rows.append([(*plan(out, w), z) for out, z in points])
    a, b, c = (np.array(p) for p in (rows[1][0], rows[1][1], rows[2][0]))
    mb.grid(rows, us, [0, CARPET_H, 2 * half + CARPET_H, 2 * half + 2 * CARPET_H], CARPET, flip=np.cross(b - a, c - a)[2] < 0)


FRAME = [(0.000, 0.000), (0.010, 0.001), (0.013, 0.005), (0.013, 0.010), (0.009, 0.013), (0.009, 0.028), (0.012, 0.031), (0.011, 0.036), (0.004, 0.040)]
GOLD_LINE = [(0.004, 0.039), (0.008, 0.041), (0.009, 0.044), (0.007, 0.047), (0.003, 0.049)]


def inlaid_panel(mb, loop_at, y, field=PORPHYRY):
    """Stone field edged by a verde antico moulding and a gilt line. loop_at(inset): counter-clockwise outline (x, z)."""
    contour(mb, loop_at, FRAME, GREEN, y)
    contour(mb, loop_at, GOLD_LINE, GILT, y)
    loop = loop_at(0.030)
    mb.polygon([(x, y - 0.005, z) for x, z in loop], field, x_dir=(1, 0, 0), uv_offset=(1.7 * loop[0][0], 0.6))


def arc(cx, r, start, end, steps=14):
    return kit.arc_points(cx, PANEL_MIDDLE, r, start, end, steps)


def oval_loop(inset):
    half, r, x = (PANEL_Z[1] - PANEL_Z[0]) / 2 - inset, OVAL_R - inset, OVAL_X - inset
    end = 90 + math.degrees(math.asin(inset / r))
    return [
        (-x, PANEL_MIDDLE - half), (x, PANEL_MIDDLE - half), *arc(OVAL_X, r, -end, end, 28),
        (x, PANEL_MIDDLE + half), (-x, PANEL_MIDDLE + half), *arc(-OVAL_X, r, 180 - end, 180 + end, 28),
    ]


def wing_loop(inset):
    """Long panel at the right whose inner end follows the ring round the oval."""
    half, r, x = (PANEL_Z[1] - PANEL_Z[0]) / 2 - inset, RING_R + inset, 1.300 - inset
    angle = math.degrees(math.asin(half / r))
    inner = arc(OVAL_X, r, angle, -angle, 20)
    return [inner[-1], (x, PANEL_MIDDLE - half), (x, PANEL_MIDDLE + half), *inner[:-1]]


def pilaster_loop(inset):
    return rectangle(1.405 + inset, 1.785 - inset, PANEL_Z[0] + inset, PANEL_Z[1] - inset)


def altar_front(mb):
    y = ALTAR_FRONT
    inlaid_panel(mb, oval_loop, y)
    with mirrored(mb):
        inlaid_panel(mb, wing_loop, y)
        block(mb, 1.345, ALTAR_HALF, y - 0.018, y + 0.02, 0.832, 1.500, GIALLO, 0.003, grain="z")
        inlaid_panel(mb, pilaster_loop, y - 0.018)
    with moved(mb, at(0, y - 0.006, PANEL_MIDDLE)):
        glory_cross(mb)


def pointed_rays(mb, lengths, spread, half_width, mat):
    """Fan of ridged rays round the upward direction, spread degrees to each side."""
    for angle, length in zip(np.linspace(-spread, spread, len(lengths)), lengths):
        a = math.radians(angle)
        direction, side = np.array([math.sin(a), math.cos(a)]), np.array([math.cos(a), -math.sin(a)])
        ridge = [(*p, d) for p, d in ((direction * 0.045, 0.004), (direction * length, 0.0015))]
        for sign in (-1, 1):
            foot, tip = direction * 0.045 + side * sign * half_width * 0.6, direction * length * 0.94 + side * sign * half_width
            quad = [(foot[0], 0.0, foot[1]), (tip[0], 0.0, tip[1]), (ridge[1][0], -ridge[1][2], ridge[1][1]), (ridge[0][0], -ridge[0][2], ridge[0][1])]
            mb.face(quad, [(p[0], p[2]) for p in quad], mat, flip=sign < 0)


def glory_cross(mb):
    rng = np.random.default_rng(3)
    for roll in (0, 90, 180, 270):
        with moved(mb, at(0, 0, 0, roll=roll + 45)):
            lengths = 0.150 + 0.055 * np.abs(np.sin(np.arange(13) * 1.7)) + rng.uniform(0, 0.012, 13)
            pointed_rays(mb, lengths, 40, 0.0055, AGED)
    b, reach = 0.017, 0.125
    outline = [(-b, -reach), (b, -reach), (b, -b), (reach, -b), (reach, b), (b, b), (b, reach), (-b, reach), (-b, b), (-reach, b), (-reach, -b), (-b, -b)]
    plate(mb, outline, -0.022, 0.0, AGED, 0.005)
    for roll in (0, 90, 180, 270):
        with moved(mb, at(0, -0.012, 0, roll=roll)):
            block(mb, -0.026, 0.026, -0.014, 0.004, reach - 0.006, reach + 0.008, AGED, 0.003)
            with moved(mb, at(0, -0.004, reach + 0.040)):
                rosette(mb, 0.024, 0.016, AGED, 5)
            with mirrored(mb):
                frond(mb, curve([(0.004, reach + 0.004), (0.034, reach + 0.010), (0.046, reach + 0.034), (0.030, reach + 0.046)], 4), 0.011, 0.012, AGED)
            petal(mb, (0, reach + 0.052), (0, reach + 0.094), 0.014, 0.012, AGED, lobes=2)


def altar_block():
    c = Cladding("Fit_HighAltar_Block")
    mb = c.mb
    front = PlanPath([(-ALTAR_HALF, PEDESTAL_FRONT), (-ALTAR_HALF, ALTAR_FRONT), (ALTAR_HALF, ALTAR_FRONT), (ALTAR_HALF, PEDESTAL_FRONT)])
    base = [(0.045, 0.0), (0.045, 0.085), (0.040, 0.090), *orders.cyma_reversa((0.040, 0.095), (0.012, 0.145), 8), (0.012, 0.155), (0.0, 0.155)]
    c.course(base, front, Z_FOOT, ROSY)
    c.course([(0.0, 0.155), (0.016, 0.158), (0.020, 0.166), (0.016, 0.174), (0.008, 0.177), (0.008, 0.222), (0.0, 0.224)], front, Z_FOOT, GIALLO)
    for x0, x1 in ((-ALTAR_HALF, -0.6), (-0.6, 0.7), (0.7, ALTAR_HALF)):
        mb.box(x0, x1, ALTAR_FRONT, PEDESTAL_FRONT, Z_FOOT, 1.66, GIALLO, skip="xXYzZ")
    altar_front(mb)
    frieze = [(0.0, 1.490), (0.020, 1.492), (0.026, 1.500), (0.020, 1.508), (0.012, 1.512), (0.012, 1.575)]
    c.course(frieze, front, 0, ROSY)
    c.course([(0.012, 1.575), *orders.cyma_reversa((0.018, 1.580), (0.055, 1.625), 8), (0.062, 1.628), (0.062, 1.660)], front, 0, GIALLO)
    altar_sides(c)
    block(mb, -1.930, 1.930, ALTAR_FRONT - 0.085, PEDESTAL_FRONT + 0.02, 1.660, Z_MENSA - 0.004, WHITE, 0.005)
    stand(mb, 34)


def altar_sides(c):
    """Rear pedestal under the gradine with a framed verde antico panel on each side, and the narrow side of the front block."""
    path = PlanPath([(-PEDESTAL_HALF, ALTAR_BACK), (-PEDESTAL_HALF, PEDESTAL_FRONT), (PEDESTAL_HALF, PEDESTAL_FRONT), (PEDESTAL_HALF, ALTAR_BACK)])
    base = [(0.060, 0.0), (0.060, 0.110), (0.054, 0.116), *orders.cyma_reversa((0.054, 0.120), (0.014, 0.190), 8), (0.014, 0.205), (0.0, 0.210)]
    c.course(base, path, Z_FOOT, ROSY)
    cap = [(0.0, 1.560), (0.012, 1.565), *orders.cyma_reversa((0.012, 1.580), (0.052, 1.640), 8), (0.060, 1.644), (0.060, 1.680), (0.0, 1.690)]
    c.course(cap, path, 0, ROSY)
    for side in (-1, 1):
        x = side * PEDESTAL_HALF
        a, b = (ALTAR_BACK, PEDESTAL_FRONT) if side < 0 else (PEDESTAL_FRONT, ALTAR_BACK)
        plan = flat((x, a, 0), (0, b - a, 0))
        length = abs(b - a)
        c.slab(plan, (0, length, 0.80, 1.57), GIALLO, d=0.004)
        c.panel(plan, (0.075, length - 0.075, 0.875, 1.500), GREEN, ROSY, 0.05, moulding=GIALLO, base=0.0)
        x = side * ALTAR_HALF
        a, b = (PEDESTAL_FRONT, ALTAR_FRONT) if side < 0 else (ALTAR_FRONT, PEDESTAL_FRONT)
        c.panel(flat((x, a, 0), (0, b - a, 0)), (0.0, abs(b - a), 0.835, 1.490), PORPHYRY, GIALLO, 0.06, moulding=GREEN)
    c.mb.box(-PEDESTAL_HALF, PEDESTAL_HALF, PEDESTAL_FRONT, ALTAR_BACK, Z_FOOT, 1.73, WHITE, skip="xXyzZ")


def gradine():
    c = Cladding("Fit_HighAltar_Gradine")
    half, back = PEDESTAL_HALF, ALTAR_BACK
    low = PlanPath([(-half, back), (-half, PEDESTAL_FRONT), (half, PEDESTAL_FRONT), (half, back)])
    c.course([(0.0, 1.690), (0.0, 1.796), (0.004, 1.800), (0.004, 1.806), (0.0, Z_LEDGE)], low, 0, ROSY)
    for x0, x1 in ((-half, -0.35), (-0.35, 1.05), (1.05, half)):
        floor_slab(c, [(x0, PEDESTAL_FRONT), (x1, PEDESTAL_FRONT), (x1, back), (x0, back)], Z_LEDGE, ROSY)
    inner = half - 0.050
    high = PlanPath([(-inner, back), (-inner, RISER_FRONT), (inner, RISER_FRONT), (inner, back)])
    foot = [(0.040, 0.0), (0.040, 0.024), (0.036, 0.028), *orders.cyma_reversa((0.036, 0.030), (0.012, 0.058), 6), (0.010, 0.062), (0.0, 0.064)]
    c.course(foot, high, Z_LEDGE, VIOLET)
    riser(c, inner)
    top = Z_GRADINE - Z_LEDGE
    crown = [(0.0, 0.312), (0.008, 0.314), *orders.cyma_reversa((0.008, 0.318), (0.030, 0.342), 6), (0.034, 0.344), (0.038, 0.350)]
    crown += [(0.038 + 0.012 * math.cos(a), 0.363 + 0.013 * math.sin(a)) for a in np.linspace(-math.pi / 2, math.pi / 2, 7)] + [(0.030, top)]
    c.course(crown, high, Z_LEDGE, VIOLET)
    edge = inner + 0.030
    for x0, x1 in ((-edge, -0.7), (-0.7, 0.42), (0.42, edge)):
        floor_slab(c, [(x0, RISER_FRONT - 0.030), (x1, RISER_FRONT - 0.030), (x1, back), (x0, back)], Z_GRADINE, VIOLET)
    c.mb.box(-half, half, PEDESTAL_FRONT, back, 1.73, Z_LEDGE, WHITE, skip="xXyzZ")
    c.mb.box(-inner, inner, PEDESTAL_FRONT, back, Z_LEDGE, Z_GRADINE, WHITE, skip="xXyzZ")
    stand(c.mb, 34)


def riser(c, half):
    """Grey-green breccia band set in giallo strips."""
    z0, z1 = Z_LEDGE + 0.064, Z_LEDGE + 0.312
    front = flat((0, RISER_FRONT, 0), (1, 0, 0))
    c.field(front, (-half, half, z0, z1), 0.0, GIALLO)
    cuts = [-half + 0.045, -1.10, -0.15, 0.80, half - 0.045]
    for a, b in zip(cuts, cuts[1:]):
        c.slab(front, (a, b, z0 + 0.030, z1 - 0.060), GREEN_GREY, d=0.005)
    for side in (-1, 1):
        a, b = (ALTAR_BACK, RISER_FRONT) if side < 0 else (RISER_FRONT, ALTAR_BACK)
        plan = flat((side * half, a, 0), (0, b - a, 0))
        c.field(plan, (0, abs(b - a), z0, z1), 0.0, GIALLO)
        c.slab(plan, (0.04, abs(b - a) - 0.04, z0 + 0.030, z1 - 0.060), GREEN_GREY, d=0.005)


def sheet(mb, point, us, vs, mat):
    """Cloth: point(u, v) -> (x, y, z), u in metres and v a free parameter that rises toward the back."""
    rows = [[point(u, v) for u in us] for v in vs]
    run = run_length([row[len(us) // 2] for row in rows])
    mb.grid(rows, us, run, mat)


def cloths():
    mb = kit.MeshBuilder("Fit_HighAltar_Cloth")
    half, front, back, top = 1.985, ALTAR_FRONT - 0.112, PEDESTAL_FRONT - 0.002, Z_MENSA + 0.004

    def swag(x):
        return 0.150 + 0.085 * math.cos(math.pi * x / (2 * half)) ** 2 + 0.006 * math.sin(5.3 * x + 1)

    def folds(x):
        return 0.45 * math.sin(9.1 * x) + 0.35 * math.sin(17.3 * x + 0.8) + 0.2 * math.sin(31 * x)

    def over(x, v):
        if v < 0:
            drop = -v * swag(x)
            return x, front - 0.010 - 0.013 * (drop / 0.2) * (1.2 + folds(x)), top - 0.008 - drop
        ease = min(v / 0.03, 1.0)
        return x, front - 0.010 * (1 - ease) + v * (back - front), top - 0.008 * (1 - ease) ** 2

    xs = np.linspace(-half, half, 121)
    sheet(mb, over, xs, [-1.0, -0.985, -0.75, -0.5, -0.25, -0.08, 0.0, 0.015, 0.03, 0.5, 1.0], GOLD_DAMASK)
    lace_front(mb, half, front + 0.004, top)
    with mirrored(mb):
        side_fall(mb, half, front, back, top)
    stand(mb, 60)


def lace_front(mb, half, front, top):
    xs = np.linspace(-half + 0.002, half - 0.002, 401)

    def fall(x, v):
        scallop = 0.014 * abs(math.sin(math.pi * x / 0.052)) if v > 0.99 else 0.0
        drop = v * (0.232 + 0.012 * math.sin(4 * x)) + scallop
        return x, front - 0.004 - 0.006 * v * (1 + math.sin(12 * x)), top - 0.012 - drop

    rows = [1.0, 0.93, 0.80, 0.0]
    mb.grid([[fall(x, v) for x in xs] for v in rows], xs, [-0.24 * v for v in rows], LINEN)


def side_fall(mb, half, front, back, top):
    """Gold edge and the long white cloth with a lace hem that hang down the right end of the mensa."""
    ys = np.linspace(front - 0.024, back, 25)
    gold = [(half + 0.004 + 0.006 * v * math.sin(23 * y), y, top - 0.006 - 0.135 * v) for v in (1.0, 0.5, 0.0) for y in ys]
    mb.grid([gold[k * 25:(k + 1) * 25] for k in range(3)] + [[(half - 0.0005, y, top + 0.0005) for y in ys]], ys, [0, 0.07, 0.135, 0.144], GOLD_DAMASK)
    ys = np.linspace(front + 0.015, back - 0.03, 121)

    def fall(y, v, inner):
        scallop = 0.016 * abs(math.sin(math.pi * y / 0.05)) if v > 0.999 else 0.0
        fold = 0.012 * v * (math.sin(38 * y) + 0.5 * math.sin(71 * y + 1))
        return half - 0.010 - 0.0015 * inner + fold, y, top - 0.012 - 0.96 * v - scallop

    rows = [1.0, 0.985, 0.90, 0.7, 0.45, 0.2, 0.0]
    for flip in (False, True):
        mb.grid([[fall(y, v, flip) for y in ys] for v in rows], ys, [-0.96 * v for v in rows], LINEN, flip=flip)
    for edge, y in ((1, front + 0.015), (-1, back - 0.03)):
        hem = [(half - 0.010 + 0.012 * v, y - edge * 0.004, top - 0.012 - 0.96 * v) for v in np.linspace(0, 1, 12)]
        tube(mb, hem, 0.005, LINEN, 6)


def altar_card(name, width, height):
    """Printed prayer card in a gilt frame with a crest, on two small feet, leaning back."""
    mb = kit.MeshBuilder(name)
    w, border = width / 2, 0.022
    profile = [(0.0, 0.0), (0.011, 0.0), (0.014, 0.004), (0.011, 0.009), (0.007, 0.012), (0.010, 0.016), (0.008, 0.020), (0.002, border)]
    rail(mb, rectangle(-w, w, 0.022, height), profile, AGED)
    block(mb, -w, w, 0.0005, 0.012, 0.022, height, AGED, 0.002, skip="y")
    mb.polygon([(x, -0.002, z) for x, z in rectangle(-w + border - 0.002, w - border + 0.002, 0.022 + border - 0.002, height - border + 0.002)], PAPER)
    printed_border(mb, w - border, 0.022 + border, height - border)
    with moved(mb, at(0, -0.006, height)):
        shell(mb, 0.028, 0.012, AGED, 7, 180)
        with mirrored(mb):
            path = np.vstack([curve([(0.006, 0.004), (0.040, 0.014), (0.062, 0.006)], 4), spiral((0.070, 0.016), 0.012, 0.004, 230, 1.1, 10)])
            tube(mb, [(x, -0.002, z) for x, z in path], np.linspace(0.0055, 0.0035, len(path)), AGED, 6)
            frond(mb, curve([(0.010, 0.010), (0.034, 0.030), (0.052, 0.022)], 4), 0.009, 0.008, AGED)
    with mirrored(mb):
        with moved(mb, at(w - 0.004, -0.006, height - 0.004)):
            rosette(mb, 0.015, 0.008, AGED, 4)
        foot = np.vstack([curve([(w - 0.010, 0.040), (w + 0.002, 0.024)], 4), spiral((w + 0.010, 0.013), 0.012, 0.005, 150, 1.0, 10)])
        tube(mb, [(x, -0.006, z) for x, z in foot], 0.0055, AGED, 6)
    return finish(mb, 40)


def printed_border(mb, w, z0, z1):
    """Coloured border lines and the picture spot of the printed sheet, without its text."""
    for inset, line, mat in ((0.007, 0.004, "terracotta_aged"), (0.013, 0.0015, "marble_green"), (0.021, 0.0010, AGED)):
        outline = lambda extra, inset=inset: rectangle(-w + inset + extra, w - inset - extra, z0 + inset + extra, z1 - inset - extra)
        contour(mb, outline, [(0.0024, 0.0), (0.0024, line)], mat)
    with moved(mb, at(0, -0.0024, z1 - 0.055)):
        disc(mb, [0.020, 0.017, 0.0], [0.0, 0.0003, 0.0003], "terracotta_aged", 20)
        with moved(mb, at(0, -0.0004, 0)):
            disc(mb, [0.014, 0.0], [0.0, 0.0002], "marble_green", 20)


def cards():
    y, z = RISER_FRONT - 0.080, Z_LEDGE + 0.003
    small = altar_card("Fit_HighAltar_CardSmall", 0.205, 0.300)
    for mesh, x, turn in ((altar_card("Fit_HighAltar_CardLarge", 0.370, 0.300), 0.0, 1.0), (small, -1.11, 3.0), (small, 1.11, -4.0)):
        obj = put(mesh, x, y, z, turn)
        obj.rotation_euler.x = math.radians(-9)


def low_wall():
    c = Cladding("Fit_LowWall")
    front = flat((0, WALL_FRONT, 0), (1, 0, 0))
    inner, outer = WALL_X
    for side in (-1, 1):
        s0, s1 = sorted((side * inner, side * outer))
        wall_face(c, front, s0, s1, [side * x for x in WALL_PANELS])
        path = [(s0, WALL_RETURN_Y if side < 0 else WALL_BACK), (s0, WALL_FRONT), (s1, WALL_FRONT), (s1, WALL_BACK if side < 0 else WALL_RETURN_Y)]
        wall_courses(c, PlanPath(path))
        for x, y0, y1 in ((s0, path[0][1], WALL_FRONT), (s1, WALL_FRONT, path[3][1])):
            plan = flat((x, y0, 0), (0, y1 - y0, 0))
            wall_face(c, plan, 0.0, abs(y1 - y0), [])
        c.mb.box(s0, s1, WALL_FRONT, WALL_BACK, 0, Z_WALL - 0.005, GIALLO_WALL, skip="z")
        ends = sorted((side * outer, side * (outer - 0.20)))
        c.mb.box(*ends, WALL_BACK, WALL_RETURN_Y, 0, Z_WALL - 0.005, GIALLO_WALL, skip="yz")
    stand(c.mb, 34)


def wall_face(c, plan, s0, s1, panels):
    joints = [s0, *(a for a in np.arange(math.ceil((s0 + 0.2) / 0.82) * 0.82, s1 - 0.2, 0.82)), s1]
    for a, b in zip(joints, joints[1:]):
        c.slab(plan, (a, b, 0.0, Z_WALL_DADO), PAVONAZZETTO, d=0.004)
        c.slab(plan, (a, b, Z_WALL_DADO, 1.075), GIALLO_WALL, d=0.006)
    c.slab(plan, (s0, s1, 1.095, 1.690), GIALLO_WALL, d=0.003)
    w, h = WALL_PANEL_SIZE[0] / 2, WALL_PANEL_SIZE[1] / 2
    for centre in panels:
        rect = (centre - w - 0.075, centre + w + 0.075, WALL_PANEL_Z - h - 0.055, WALL_PANEL_Z + h + 0.075)
        c.frame(plan, rect, [(0.0, 0.003), (0.003, 0.014), (0.068, 0.014), (0.070, 0.010)], GIALLO_WALL)
        hole = (centre - w, centre + w, WALL_PANEL_Z - h, WALL_PANEL_Z + h)
        c.field(plan, (hole[0] - 0.012, hole[1] + 0.012, hole[2] - 0.012, hole[3] + 0.030), 0.0105, GIALLO_WALL)
        c.frame(plan, hole, [(0.0, 0.010), (0.001, 0.0145), (0.012, 0.0145), (0.013, 0.0125)], GREEN)
        c.field(plan, (hole[0] + 0.011, hole[1] - 0.011, hole[2] + 0.011, hole[3] - 0.011), 0.0128, PORPHYRY)


def wall_courses(c, path):
    c.course([(0.0, 1.074), (0.010, 1.075), (0.014, 1.080), (0.014, 1.086), (0.008, 1.094), (0.0, 1.097)], path, 0, GIALLO_WALL)
    coping = [(0.0, 1.688), (0.008, 1.690), *orders.cyma_reversa((0.008, 1.696), (0.028, 1.720), 6), (0.034, 1.722), (0.034, 1.764), (0.030, Z_WALL), (-0.10, Z_WALL)]
    c.course(coping, path, 0, GIALLO_WALL)


def build():
    steps()
    altar_block()
    gradine()
    cloths()
    cards()
    low_wall()
    candles.high_altar_lights(Z_GRADINE, CANDLE_Y)
    candles.gradine_candles(Z_LEDGE, 19.330, 0.82)
