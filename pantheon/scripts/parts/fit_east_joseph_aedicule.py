"""Statue aedicule of the St Joseph chapel: pedestal, box niche, slanted pilasters, entablature, broken pediment, sunburst."""

import math
import random

import numpy as np
from mathutils import Vector

import kit
import orders
from parts import fit_kit
from parts import cladding as cl
from parts import fit_east_joseph_kit as jk
from parts import fit_ornament as ornament

BREAK_IN, FACE_OUT, WALL_END = Vector((1.08, 25.275)), Vector((1.43, 25.43)), Vector((1.56, 25.815))
ALONG = (FACE_OUT - BREAK_IN).normalized()
NORMAL = Vector((ALONG.y, -ALONG.x))
FACE_W = (FACE_OUT - BREAK_IN).length
STEP_BACK = BREAK_IN - NORMAL * 0.10
MIDDLE_Y = 25.27
WALL_BACK_Y = 25.84

FRAME_Y, NICHE_BACK_Y = 25.46, 26.42
Z_PEDESTAL, Z_UPRIGHT = (1.87, 2.32), (2.036, 2.178)
NICHE_HALF, NICHE_FRAME = 0.91, 0.16
Z_NICHE = (2.32, 5.54)
Z_FOOT, Z_CAPITAL, Z_ENTABLATURE = 2.32, 5.24, 5.70
Z_TOP = 6.17
PLASTER = jk.WEATHERED

PEDESTAL = [
    ([(0.0, 1.870), (0.190, 1.870), (0.190, 1.952), (0.184, 1.956)], jk.FIOR),
    ([(0.184, 1.956), (0.172, 1.956), (0.180, 1.966), (0.180, 1.978), (0.168, 1.990), (0.150, 1.992), *orders.cavetto((0.146, 1.992), (0.112, 2.014), 5)], jk.IVORY),
    ([(0.112, 2.014), (0.106, 2.016), (0.106, 2.036)], jk.GIALLO),
    ([(0.106, 2.036), (0.103, 2.038), (0.103, 2.176), (0.106, 2.178)], jk.GREEN),
    ([(0.106, 2.178), (0.106, 2.198), (0.114, 2.202)], jk.GIALLO),
    ([(0.114, 2.202), *orders.cyma_reversa((0.116, 2.204), (0.156, 2.250), 8), (0.160, 2.252)], jk.FIOR),
    ([(0.160, 2.252), (0.170, 2.254), (0.170, 2.262), (0.180, 2.266)], jk.IVORY),
    ([(0.180, 2.266), (0.188, 2.274), (0.190, 2.288), (0.188, 2.308), (0.178, 2.320)], jk.FIOR),
]
FOOT_CAP = [(0.030, 2.545), *orders.cyma_reversa((0.032, 2.547), (0.052, 2.572), 5), (0.058, 2.574), (0.060, 2.592), (0.054, 2.600), (0.0, 2.600)]
SHAFT_BASE = [(0.0, 2.600), (0.022, 2.600), (0.022, 2.628), (0.016, 2.636), *orders.cavetto((0.012, 2.638), (0.0, 2.654), 4)]
SHAFT_NECK = [(0.0, 5.165), *orders.cyma_reversa((0.002, 5.170), (0.030, 5.205), 6), (0.038, 5.208), (0.040, 5.232), (0.034, 5.240), (0.0, 5.240)]
ENTABLATURE = [
    ([(0.0, 5.700), (0.004, 5.700), (0.006, 5.752), (0.016, 5.756), (0.020, 5.764), (0.018, 5.772), (0.022, 5.776), (0.024, 5.822), (0.036, 5.828), (0.042, 5.838), (0.042, 5.848)], jk.DARK_BRECCIA),
    ([(0.042, 5.848), (0.050, 5.852), (0.054, 5.868), (0.058, 5.915), (0.068, 5.945), (0.084, 5.962), (0.100, 5.968)], jk.DARK_BRECCIA),
    ([(0.100, 5.968), (0.106, 5.970), (0.108, 5.980), *orders.ovolo((0.112, 5.982), (0.156, 6.016), 6), (0.166, 6.018), (0.168, 6.026), (0.262, 6.028), (0.262, 6.022), (0.268, 6.022), (0.272, 6.076)], jk.DARK_BRECCIA),
    ([(0.272, 6.076), (0.280, 6.078), (0.282, 6.092), (0.290, 6.094)], jk.IVORY),
    ([(0.290, 6.094), *orders.cyma_recta((0.292, 6.096), (0.350, 6.146), 10), (0.358, 6.148), (0.360, 6.166), (0.354, 6.170)], jk.DARK_BRECCIA),
]
RAKING = [
    (0.0, 0.0), (0.060, 0.000), *orders.ovolo((0.064, 0.004), (0.120, 0.034), 6), (0.132, 0.036), (0.134, 0.044), (0.262, 0.046), (0.262, 0.040), (0.268, 0.040), (0.272, 0.094),
    (0.282, 0.098), (0.284, 0.110), (0.290, 0.112), *orders.cyma_recta((0.292, 0.114), (0.350, 0.168), 10), (0.358, 0.170), (0.360, 0.190), (0.354, 0.196),
]
NICHE_MOULDING = [(0, 0.0), (0, 0.040), (0.004, 0.048), (0.016, 0.052), (0.034, 0.052), (0.042, 0.044), (0.048, 0.034), (0.064, 0.040), (0.082, 0.040), (0.092, 0.030), (0.098, 0.026), (0.126, 0.024), (0.132, 0.030), (0.142, 0.030), (0.150, 0.020), (0.160, 0.016), (0.160, -0.09)]

HORN_TIP, HORN_APEX = (0.588, 0.0), (-0.369, 0.668)
HORN_SLOPES = (78.0, -8.4)
HORN_BACK = -0.24

SUN, SUN_GOLD = (0.0, 25.06, 6.80), jk.OLD_GILT
SUN_BUNDLES = [
    (2, 0.88, 5), (15, 0.60, 3), (-13, 0.77, 5), (27, 0.78, 5), (-25, 0.47, 3), (39, 0.50, 3), (-39, 0.76, 6), (50, 0.77, 5), (-53, 0.66, 4), (62, 0.60, 3),
    (-65, 0.57, 4), (74, 0.80, 5), (-79, 0.78, 6), (87, 0.78, 4), (-94, 0.66, 5), (99, 0.68, 4), (-107, 0.72, 4), (112, 0.80, 5), (-120, 0.60, 4), (125, 0.80, 4),
    (-133, 0.76, 5), (138, 0.76, 4), (-146, 0.80, 4), (150, 0.78, 4), (-159, 0.76, 4), (163, 0.76, 4), (-172, 0.74, 4), (175, 0.74, 3),
]


def mirror(point):
    return Vector((-point.x, point.y))


def broken_path():
    """Plan of the pedestal and of the entablature: slanted ends and a middle that bulges toward the viewer."""
    rise = STEP_BACK.y - MIDDLE_Y
    radius = (STEP_BACK.x**2 + rise**2) / (2 * rise)
    reach = math.asin(STEP_BACK.x / radius)
    bulge = [Vector((radius * math.sin(a), MIDDLE_Y + radius - radius * math.cos(a))) for a in np.linspace(-reach, reach, 25)]
    ends = [WALL_END, FACE_OUT, BREAK_IN]
    return cl.PlanPath([*map(mirror, ends), *bulge, *reversed(ends)])


def pilaster_path(side):
    points = [WALL_END, FACE_OUT, BREAK_IN, Vector((0.995, FRAME_Y + 0.02))]
    return cl.PlanPath(list(map(mirror, points)) if side < 0 else list(reversed(points)))


def face_surface(side, z=0.0):
    """Front of a pilaster: s from its left edge, d toward the viewer."""
    if side < 0:
        origin, right = mirror(FACE_OUT), Vector((ALONG.x, -ALONG.y))
    else:
        origin, right = BREAK_IN, ALONG
    return cl.flat((*origin, z), (*right, 0))


def plate_over(mb, path, out, z, mat, up=True):
    ring = [path.ring(k, [(out, 0)])[0] for k in range(path.stations)]
    outline = [*ring, Vector((ring[-1].x, WALL_BACK_Y)), Vector((ring[0].x, WALL_BACK_Y))]
    jk.lid(mb, outline, z, mat, up)


def pedestal(c):
    """Base of the aedicule: green breccia between pale mouldings, with yellow uprights at the breaks and at the ends."""
    path = broken_path()
    c.courses(PEDESTAL, path, 0)
    plate_over(c.mb, path, 0.178, Z_PEDESTAL[1], jk.FIOR)
    for side in (-1, 1):
        for s0, s1 in ((-0.045, 0.050), (FACE_W - 0.050, FACE_W + 0.030)):
            c.tile(face_surface(side), (s0, s1, *Z_UPRIGHT), jk.GIALLO, 0.107)
        middle = cl.flat((side * STEP_BACK.x, STEP_BACK.y, 0), (1, 0, 0))
        c.tile(middle, (*sorted((side * -0.10, side * -0.19)), *Z_UPRIGHT), jk.GIALLO, 0.119)


def slanted_pilaster(c, side):
    path = pilaster_path(side)
    c.course([(0.030, Z_FOOT), (0.030, 2.545)], path, 0, jk.WHITE)
    c.course(FOOT_CAP, path, 0, jk.WHITE)
    c.course(SHAFT_BASE, path, 0, jk.FIOR)
    c.course([(0.0, 2.654), (0.0, 5.165)], path, 0, jk.FIOR)
    c.course(SHAFT_NECK, path, 0, jk.FIOR)
    surface, rect = face_surface(side), (0.058, FACE_W - 0.058, 2.735, 5.090)
    c.frame(surface, rect, [(0, 0.0), (0, 0.004), (0.003, 0.007), (0.012, 0.007), (0.014, 0.004)], jk.GIALLO)
    c.field(surface, cl.inset(rect, 0.014), 0.004, jk.GREEN)


def niche(c):
    """Door-like frame and the box behind it: a marble lintel strip, then plain plaster."""
    front = cl.flat((0, FRAME_Y, 0), (1, 0, 0))
    a, (z0, z1), w = NICHE_HALF, Z_NICHE, NICHE_FRAME
    for edges in (((-a - w, z0), (-a - w, z1 + w)), ((-a - w, z1 + w), (a + w, z1 + w)), ((a + w, z1 + w), (a + w, z0))):
        _frame_run(c, front, edges, z1)
    for side in (-1, 1):
        s0, s1 = sorted((side * (a + w), side * 1.12))
        c.tile(front, (s0, s1, z0, z1 + w), jk.GREEN, 0.002)
    marble, depth, ceiling = (0.09, 0.24), NICHE_BACK_Y - FRAME_Y, z1 - 0.055
    left, right = cl.flat((-a, FRAME_Y, 0), (0, 1, 0)), cl.flat((a, NICHE_BACK_Y, 0), (0, -1, 0))
    for wall, near, far in ((left, marble, (marble[1], depth)), (right, (depth - marble[1], depth - marble[0]), (0, depth - marble[1]))):
        c.wall(wall, *near, z0, z1, jk.GIALLO_SHAFT)
        c.wall(wall, *far, z0, ceiling, PLASTER)
    c.wall(cl.flat((0, NICHE_BACK_Y, 0), (1, 0, 0)), -a, a, z0, ceiling, PLASTER)
    c.wall(cl.flat((0, FRAME_Y + marble[1], 0), (1, 0, 0)), -a, a, ceiling, z1, PLASTER)
    strip, field = (FRAME_Y + marble[0], FRAME_Y + marble[1]), (FRAME_Y + marble[1], NICHE_BACK_Y)
    for (y0, y1), z, mat in ((strip, z1, jk.GIALLO_SHAFT), (field, ceiling, PLASTER)):
        jk.lid(c.mb, [(-a, y0), (a, y0), (a, y1), (-a, y1)], z, mat, up=False)
    jk.lid(c.mb, [(-a, FRAME_Y - 0.2), (a, FRAME_Y - 0.2), (a, NICHE_BACK_Y), (-a, NICHE_BACK_Y)], z0 + 0.0015, jk.FIOR)


def _frame_run(c, surface, edges, z_head):
    """One side of the door-like niche frame, mitred at the two upper corners. NICHE_MOULDING runs from the outer edge inward."""
    rows = [[surface.point(s - math.copysign(amount, s), z - amount * (z > z_head), d) for s, z in edges] for amount, d in NICHE_MOULDING]
    du, dv = c.uv_shift()
    c.mb.grid(rows, [du, du + math.dist(*edges)], np.array(cl.cumulative(NICHE_MOULDING)) + dv, jk.GIALLO_SHAFT, flip=True)


def prism(mb, outline, z0, z1, mat):
    """Upright block over a counter-clockwise plan outline."""
    loop = [*outline, outline[0]]
    mb.grid([[(x, y, z) for x, y in loop] for z in (z0, z1)], fit_kit.run_length(loop), [z0, z1], mat)
    jk.lid(mb, outline, z1, mat)


def entablature(c):
    path = broken_path()
    c.courses(ENTABLATURE, path, 0)
    plate_over(c.mb, path, 0.0, Z_ENTABLATURE, jk.DARK_BRECCIA, up=False)
    plate_over(c.mb, path, 0.354, Z_TOP, jk.DARK_BRECCIA)
    block = [(-0.86, 25.36), (0.86, 25.36), (0.86, WALL_BACK_Y), (-0.86, WALL_BACK_Y)]
    prism(c.mb, block, Z_TOP - 0.01, 6.60, jk.GREEN)


def horn_arc():
    (u0, v0), (u1, v1) = HORN_TIP, HORN_APEX
    start, end = (math.radians(a) for a in HORN_SLOPES)
    chord = math.dist(HORN_TIP, HORN_APEX)
    radius = chord / (2 * math.sin((start - end) / 2))
    slope = math.atan2(v1 - v0, u0 - u1)
    first = slope + (start - end) / 2
    centre = (u0 - radius * math.sin(first), v0 - radius * math.cos(first))
    angles = np.linspace(first, first - (start - end), 25)
    return centre, radius, angles


def horn(c, side):
    """Half of the broken segmental pediment. u runs along the pilaster face from its inner edge, v up from the cornice top."""
    (cu, cv), radius, angles = horn_arc()
    band, last = RAKING[-1][1], angles[-1]
    normal, along = Vector((NORMAL.x * side, NORMAL.y)), Vector((ALONG.x * side, ALONG.y))
    origin = Vector((BREAK_IN.x * side, BREAK_IN.y))

    def point(u, v, out):
        x, y = origin + along * u + normal * out
        return (x, y, max(Z_TOP - 0.004, Z_TOP + v))

    def on_arc(angle, up, out):
        r = radius - band + up
        return point(cu + r * math.sin(angle), cv + r * math.cos(angle), out)

    profile = [*RAKING, (HORN_BACK, band)]
    rows = [[on_arc(a, up, out) for a in angles] for out, up in profile]
    du, dv = c.uv_shift()
    c.mb.grid(rows, angles * radius + du, np.array(cl.cumulative(profile)) + dv, jk.DARK_BRECCIA, flip=side > 0)
    inner_u = cu + (radius - band) * math.sin(last)
    for out, away in ((0.030, 1), (HORN_BACK, -1)):
        depth = 0.002 if away > 0 else band
        face = [on_arc(a, depth, out) for a in angles]
        face += [point(inner_u, 0.0, out), point(cu + (radius - band + depth) * math.sin(angles[0]), 0.0, out)]
        c.mb.polygon(face, jk.DARK_BRECCIA, x_dir=(*(along * side), 0), flip=side * away < 0)
    cut = [on_arc(last, up, out) for out, up in RAKING[1:]] + [on_arc(last, band, HORN_BACK), point(inner_u, 0.0, HORN_BACK), point(inner_u, 0.0, 0.030), on_arc(last, 0.0, 0.030)]
    c.mb.polygon(cut, jk.DARK_BRECCIA, x_dir=(normal.x, normal.y, 0), flip=side < 0)


def capital():
    """White capital: fluted bell, two upright volutes, flower with drops, leaf garland, curved abacus."""
    mb = kit.MeshBuilder("Fit_JosephCapital")
    w, h = FACE_W, Z_ENTABLATURE - Z_CAPITAL
    xs = np.linspace(-1, 1, 61)
    levels = np.linspace(0, 1, 17)
    points = []
    for t in levels:
        half = w / 2 * (0.86 + 0.16 * t**2)
        flute = 0.007 * np.abs(np.sin(xs * math.pi * 4.5)) * (1 - min(1.0, max(0.0, (t - 0.42) / 0.15)))
        points.append([(x * half, -0.022 - 0.050 * t**2.2 - f * (abs(x) < 0.99), t * h * 0.88) for x, f in zip(xs, flute)])
    mb.grid(points, xs * w / 2, levels * h, jk.WHITE)
    for sign in (-1, 1):
        side_rows = [[row[0 if sign < 0 else -1], (row[0 if sign < 0 else -1][0], 0.02, row[0][2])] for row in points]
        mb.grid(side_rows, [0, 0.06], levels * h, jk.WHITE, flip=sign < 0)
        stem = fit_kit.curve([(sign * 0.150, 0.045), (sign * 0.176, 0.105), (sign * 0.150, 0.170), (sign * 0.176, 0.235), (sign * 0.190, 0.290), (sign * 0.160, 0.335)], 6)
        curl = fit_kit.spiral((sign * 0.126, 0.285), 0.058, 0.012, 58 if sign > 0 else 122, sign * 1.35, 26)
        path = np.vstack([stem[:-1], curl])
        width = np.concatenate([np.full(len(stem) - 1, 0.017), np.linspace(0.017, 0.009, len(curl))])
        lift = np.concatenate([np.linspace(0.030, 0.062, len(stem) - 1), np.linspace(0.062, 0.088, len(curl))])
        ornament.ribbon(mb, path, width, 0.018, jk.WHITE, lift=lift, back=-0.01)
        with fit_kit.moved(mb, fit_kit.at(sign * 0.126, -0.085, 0.285)):
            ornament.disc(mb, [0.016, 0.012, 0.0], [0.0, 0.012, 0.016], jk.WHITE, 14)
    with fit_kit.moved(mb, fit_kit.at(0, -0.074, 0.335)):
        ornament.shell(mb, 0.070, 0.026, jk.WHITE, ribs=7, opening=230)
    with fit_kit.moved(mb, fit_kit.at(0, -0.070, 0.292)):
        ornament.rosette(mb, 0.044, 0.022, jk.WHITE, petals=5)
    for k, (x, length) in enumerate([(0.0, 0.085), (-0.020, 0.062), (0.020, 0.062)]):
        ornament.petal(mb, (x * 0.4, 0.262), (x, 0.262 - length), 0.016, 0.055, jk.WHITE)
    swag = [(-0.128, -0.070, 0.225), (-0.080, -0.078, 0.170), (0.0, -0.078, 0.148), (0.080, -0.078, 0.170), (0.128, -0.070, 0.225)]
    ornament.leafy_tube(mb, fit_kit.curve(swag, 6), lambda t: 0.012 + 0.013 * math.sin(math.pi * t), jk.WHITE, leaf=0.024, around=5, relief=0.48, steps=(5, 5))
    _abacus(mb, h)
    return fit_kit.finish(mb)


def _abacus(mb, h):
    z0, z1 = h * 0.86, h - 0.001
    half = FACE_W / 2 + 0.045
    front = [(x, -0.060 - 0.048 * (abs(x) / half) ** 2.4) for x in np.linspace(-half, half, 17)]
    outline = [*front, (half - 0.012, 0.02), (-half + 0.012, 0.02)]
    profile = [(-0.020, 0.0), (-0.012, 0.18), (0.0, 0.50), (0.003, 0.60), (0.003, 0.92), (-0.002, 1.0)]
    path = cl.PlanPath([outline[-1], *front, outline[-2]])
    rings = [path.ring(k, profile) for k in range(path.stations)]
    rows = [[(*ring[j], z0 + (z1 - z0) * profile[j][1]) for ring in rings] for j in range(len(profile))]
    mb.grid(rows, path.lengths, np.array(cl.cumulative(profile)) * (z1 - z0), jk.WHITE)
    jk.lid(mb, [ring[0] for ring in rings], z0, jk.WHITE, up=False)


def sunburst():
    """Bundles of ridged gilded rays with stepped ends; the lower ones stop on the entablature."""
    mb, rng = kit.MeshBuilder("Fit_JosephSunburst"), random.Random(5)
    clear = SUN[2] - Z_TOP + 0.010
    for middle, length, count in SUN_BUNDLES:
        for k in range(count):
            place = k - (count - 1) / 2
            reach = length * (1 - 0.05 * abs(place)) * rng.uniform(0.91, 1.05)
            a = math.radians(middle + 2.25 * place)
            if math.cos(a) < 0:
                reach = min(reach, clear / -math.cos(a))
            _ray(mb, a, reach, math.radians(rng.uniform(1.05, 1.30)), rng.uniform(-0.028, 0.0), rng)
    for k in range(60):
        _ray(mb, math.radians(6 * k + rng.uniform(-1.5, 1.5)), rng.uniform(0.20, 0.33), math.radians(2.6), 0.012, rng)
    ornament.ball(mb, (0, -0.01, 0), 0.085, SUN_GOLD, rings=8, segments=20)
    return fit_kit.finish(mb, 20.0)


def _ray(mb, angle, reach, spread, back, rng):
    """Bar with a sharp ridge and a slanted end that widens away from the centre and leans forward."""
    direction, across = np.array([math.sin(angle), 0, math.cos(angle)]), np.array([math.cos(angle), 0, -math.sin(angle)])
    ridge, sections = rng.uniform(-0.3, 0.3), []
    for r, slant, height in ((0.05, 0.0, 0.010), (reach, rng.uniform(-0.035, 0.035), 0.026)):
        half = r * spread
        centre = direction * r + np.array([0, back - 0.05 * r, 0])
        corners = [(-1.0, 0.0), (-0.94, 0.35 * height), (ridge, height), (0.94, 0.35 * height), (1.0, 0.0)]
        sections.append([centre + across * half * u + direction * slant * u - np.array([0, d, 0]) for u, d in corners])
    ornament.skin(mb, sections, SUN_GOLD, caps=True)


def build():
    c = cl.Cladding("Fit_JosephAedicule")
    pedestal(c)
    niche(c)
    entablature(c)
    for side in (-1, 1):
        slanted_pilaster(c, side)
        horn(c, side)
    jk.put(jk.fine_grained(c.mb).to_mesh(), jk.CHAPEL)
    mesh = capital()
    for side in (-1, 1):
        middle = (BREAK_IN + FACE_OUT) / 2
        jk.put(mesh, jk.CHAPEL, (side * middle.x, middle.y), Z_CAPITAL, front=(NORMAL.x * side, NORMAL.y))
    jk.put(sunburst(), jk.CHAPEL, SUN[:2], SUN[2])
    if dove := fit_kit.sculpture("joseph_dove", jk.BRONZE, 0.62):
        jk.put(dove, jk.CHAPEL, (0.0, SUN[1] - 0.075), 6.49)
