"""Pair of carved and gilt candelabra in front of the Crucifix chapel: three-sided base on lion paws, three vases, 24 arms."""

import math
import random

import numpy as np
from mathutils import Vector

import dims as D
import kit
from parts import fit_kit
from parts import fit_furniture_kit as fk
from parts import fit_ornament as ornament

GILT, GROUND, IRON = "gilt_wood", "bronze_dark", "iron_dark"

CORNERS = (90.0, 210.0, 330.0)
CORNER_HALF = 0.050
CORNER_DISTANCE = [(0.20, 0.555), (0.27, 0.625), (0.37, 0.655), (0.48, 0.630), (0.62, 0.560), (0.76, 0.495), (0.90, 0.468)]
Z_BODY = (0.20, 0.90)
Z_PLATE = 1.030
TIERS = [
    dict(z=1.850, arms=9, scale=1.00, turn=0.0),
    dict(z=2.470, arms=9, scale=0.79, turn=20.0),
    dict(z=3.045, arms=6, scale=0.56, turn=10.0),
]
ARM_LINE = [(0.120, 0.030), (0.230, -0.040), (0.370, -0.075), (0.520, -0.045), (0.660, 0.060), (0.745, 0.190), (0.770, 0.310)]
PAN = [(0.017, -0.006), (0.024, 0.000), (0.024, 0.008), (0.019, 0.014), (0.022, 0.030), (0.034, 0.052), (0.038, 0.062), (0.060, 0.068), (0.064, 0.074), (0.062, 0.080), (0.044, 0.077), (0.010, 0.076)]
FACE_STEPS = [-1, -0.86, -0.7, -0.52, -0.34, -0.2, -0.13, -0.07, 0, 0.07, 0.13, 0.2, 0.34, 0.52, 0.7, 0.86, 1]
COURSE_STEPS = [-1, -0.5, -0.2, -0.12, 0.12, 0.2, 0.5, 1]


def direction(degrees):
    return Vector((math.cos(math.radians(degrees)), math.sin(math.radians(degrees)), 0))


def resampled(values, count):
    return np.interp(np.linspace(0, 1, count), np.linspace(0, 1, len(values)), values)


class Body:
    """Three-sided bombe base. a = distance along the outline from a corner, d = distance in front of the surface."""

    def __init__(self):
        self.z, self.c = zip(*fit_kit.curve(CORNER_DISTANCE, 8))

    def corner_distance(self, z):
        return float(np.interp(z, self.z, self.c))

    def reach(self, z):
        """Distance along the outline from a corner to the middle of a face."""
        return CORNER_HALF + (self.corner_distance(z) - CORNER_HALF / math.sqrt(3)) * math.sqrt(3) / 2

    def point(self, corner, a, z, d=0.0, height=None):
        side = 1 if a >= 0 else -1
        out, along = direction(corner), direction(corner + 90 * side)
        run, face = max(abs(a) - CORNER_HALF, 0.0), self.reach(z) - CORNER_HALF
        hollow = 0.05 * face * math.sin(math.pi / 2 * min(run / face, 1.0)) ** 2
        base = out * self.corner_distance(z) + along * min(abs(a), CORNER_HALF)
        base += direction(corner + 150 * side) * run - direction(corner + 60 * side) * hollow
        blend = min(max(abs(a) / CORNER_HALF - 0.5, 0.0), 1.0)
        point = base + (out * (1 - blend) + direction(corner + 60 * side) * blend).normalized() * d
        point.z = z if height is None else height
        return point


def body(mb, shape):
    zs = np.linspace(*Z_BODY, 15)
    for corner in CORNERS:
        rows = [[shape.point(corner, f * shape.reach(z), z) for f in FACE_STEPS] for z in zs]
        us = np.array([[f * shape.reach(z) for f in FACE_STEPS] for z in zs])
        mb.grid(rows, us, zs, GROUND)


def course(mb, shape, z_ref, profile):
    """Moulding round the base: profile (d, z) from bottom to top."""
    reach = shape.reach(z_ref)
    for corner in CORNERS:
        rows = [[shape.point(corner, f * reach, z_ref, d, z) for f in COURSE_STEPS] for d, z in profile]
        mb.grid(rows, np.array(COURSE_STEPS) * reach, fit_kit.run_length(profile), GILT)


def lid(mb, shape, z_ref, z, d, flip=False):
    reach = shape.reach(z_ref)
    ring = [shape.point(corner, f * reach, z_ref, d, z) for corner in CORNERS for f in COURSE_STEPS[1:]]
    mb.polygon(ring, GILT, flip=flip)


def applied_leaf(mb, shape, corner, spine, widths, relief, lobes):
    """Carved leaf that clings to the base. spine: (a, z) points from the root to the tip."""
    line = fit_kit.curve(spine, 5)
    half, across = resampled(widths, len(line)), np.linspace(-1, 1, 11)
    rows = []
    for i, (a, z) in enumerate(line):
        t = i / (len(line) - 1)
        (a0, z0), (a1, z1) = line[max(i - 1, 0)], line[min(i + 1, len(line) - 1)]
        length = math.hypot(a1 - a0, z1 - z0)
        ta, tz = (a1 - a0) / length, (z1 - z0) / length
        notch = 1 - 0.45 * abs(math.sin(math.pi * lobes * t)) ** 2.5
        row = []
        for w in across:
            reach = half[i] * notch * w
            back = 0.45 * abs(reach)
            ridge = 0.8 * (1 - abs(w) ** 2.2) + 0.35 * math.cos(3 * math.pi * abs(w)) * (1 - abs(w))
            d = relief * ridge * min(1, 4 * (1 - t) + 0.35) - 0.004 * abs(w)
            height = min(max(z - ta * reach - tz * back, Z_BODY[0]), Z_BODY[1])
            row.append(shape.point(corner, a + tz * reach - ta * back, height, d))
        rows.append(row)
    mb.grid(rows, across * max(widths), fit_kit.run_length(line), GILT)


def scroll(centre, r0, r1, start, turns, count=18):
    out = []
    for t in np.linspace(0, 1, count):
        r, angle = r0 + (r1 - r0) * t, math.radians(start + 360 * turns * t)
        out.append((centre[0] + r * math.cos(angle), centre[1] + r * math.sin(angle)))
    return out


def on_face(shape, corner, points, d):
    """Face coordinates (x from the middle of the face, z) of the face that follows a corner counter-clockwise."""
    out = []
    for x, z in points:
        reach = shape.reach(z)
        out.append(shape.point(corner, reach + x, z, d) if x <= 0 else shape.point(corner + 120, x - reach, z, d))
    return out


def flower(mb, centre, normal, radius, rng, petals=5, detail=4):
    """Open rose: an outer wreath of petals, a second one turned by half a petal and a round heart."""
    side = Vector((0, 0, 1)).cross(normal).normalized()
    up, spin = normal.cross(side), rng.uniform(0, 1.2)
    angles = np.linspace(0, 2 * math.pi, detail * petals + 1)
    profile = [(0.86, -0.25, 0.0), (1.0, 0.10, 1.0), (0.84, 0.36, 0.8), (0.62, 0.34, 0.2), (0.52, 0.54, -0.8), (0.30, 0.60, -0.4), (0.0, 0.70, 0.0)]
    rows = []
    for r, d, wave in profile:
        row = []
        for a in angles:
            lobe = math.cos(petals * a)
            turned = side * math.cos(a + spin) + up * math.sin(a + spin)
            row.append(centre + turned * radius * r * (1 + 0.13 * wave * lobe) + normal * radius * (d + 0.07 * wave * lobe))
        rows.append(row)
    mb.grid(rows, angles * radius, fit_kit.run_length([p[:2] for p in profile]) * radius, GILT)


def festoon(t):
    return 0.300 * t, 0.735 - 0.265 * (1 - abs(t) ** 2.2)


def garland(mb, shape, corner, rng):
    normal, count = direction(corner + 60), 11
    for t in np.linspace(-0.97, 0.97, count):
        x, z = festoon(t)
        swell = 0.032 + 0.020 * (1 - t * t)
        for sign in (-1, 1):
            tip = (x + rng.uniform(-0.6, 0.6) * swell, z + sign * swell * rng.uniform(1.5, 2.0))
            root = on_face(shape, corner, [(x, z)], 0.006)[0]
            end = on_face(shape, corner, [tip], 0.010)[0]
            middle = root.lerp(end, 0.55) + normal * 0.012
            ornament.acanthus(mb, [root, middle, end], [swell * 0.30, swell * 0.42, 0.002], GILT, side=normal.cross(end - root), columns=2, thickness=0.003)
        flower(mb, on_face(shape, corner, [(x, z)], 0.014)[0], normal, swell * rng.uniform(0.88, 1.10), rng)
        bud = (x + rng.uniform(-0.8, 0.8) * swell, z + rng.choice((-1.0, 1.0)) * swell * 0.95)
        flower(mb, on_face(shape, corner, [bud], 0.010)[0], normal, swell * rng.uniform(0.42, 0.60), rng, 5, 2)
    for sign in (-1, 1):
        knot = [(0.300, 0.735), (0.318, 0.775), (0.292, 0.812), (0.262, 0.792), (0.276, 0.768)]
        ribbon = [(0.018, 0.752), (0.060, 0.792), (0.098, 0.768), (0.128, 0.742), (0.172, 0.768), (0.166, 0.808), (0.136, 0.800)]
        tail = [(0.018, 0.752), (0.036, 0.705), (0.010, 0.668), (0.022, 0.640)]
        for points, radius, d in ((knot, 0.0115, 0.010), (ribbon, 0.0100, 0.005), (tail, 0.0085, 0.004)):
            line = [(sign * x, z) for x, z in fit_kit.curve(points, 5)]
            radii = resampled([0.35 * radius, radius, radius, 0.35 * radius], len(line))
            fk.rod(mb, on_face(shape, corner, line, d), radii, GILT, sides=7)


def apron_scrolls(mb, shape, corner):
    curl = scroll((0.075, 0.272), 0.012, 0.034, 200, 1.15, 16)
    line = [*curl, *fit_kit.curve([(0.13, 0.300), (0.20, 0.272), (0.27, 0.250), (0.34, 0.262), (0.385, 0.300)], 4)]
    radii = np.interp(np.linspace(0, 1, len(line)), [0, 0.2, 0.55, 1], [0.008, 0.013, 0.016, 0.008])
    drop = [(0.012, 0.262), (0.030, 0.238), (0.050, 0.222)]
    for sign in (-1, 1):
        fk.rod(mb, on_face(shape, corner, [(sign * x, z) for x, z in line], 0.008), radii, GILT, sides=8)
        fk.rod(mb, on_face(shape, corner, [(sign * x, z) for x, z in drop], 0.006), [0.014, 0.012, 0.004], GILT, sides=8)


def paw(mb):
    """Lion paw that looks along +X."""
    leg = fit_kit.curve([(0.585, 0, 0.36), (0.600, 0, 0.29), (0.612, 0, 0.21), (0.630, 0, 0.14), (0.665, 0, 0.085)], 4)
    fk.rod(mb, leg, np.interp(np.linspace(0, 1, len(leg)), [0, 0.35, 0.7, 1], [0.060, 0.082, 0.070, 0.068]), GILT, sides=16, squash=1.12)
    fk.ellipsoid(mb, (0.668, 0, 0.064), (0.092, 0.092, 0.062), GILT, 18, 10)
    for y, length in ((-0.078, 0.052), (-0.028, 0.066), (0.028, 0.066), (0.078, 0.052)):
        x = 0.722 + 0.3 * (length - 0.052)
        tip = x + 0.70 * length
        fk.ellipsoid(mb, (x, y, 0.046), (length, 0.030, 0.044), GILT, 10, 7)
        fk.ellipsoid(mb, (x + length * 0.42, y, 0.050), (0.026, 0.024, 0.030), GILT, 10, 6)
        fk.rod(mb, [(tip, y, 0.046), (tip + 0.022, y, 0.036), (tip + 0.030, y, 0.012)], [0.012, 0.009, 0.0015], GILT, sides=7)
    for y, z in ((-0.05, 0.30), (0.0, 0.33), (0.05, 0.30)):
        spine = fit_kit.curve([(0.640, y * 0.8, z), (0.690, y, z - 0.055), (0.700, y * 1.2, z - 0.120), (0.726, y * 1.35, z - 0.155)], 2)
        ornament.acanthus(mb, spine, resampled([0.018, 0.034, 0.020, 0.003], len(spine)), GILT, side=(0, 1, 0), lobes=2, columns=4)


def fluted(mb, profile, count, depth):
    """Turned body with gadroons. profile: (r, z, share of the flute depth)."""
    angles = np.linspace(0, 2 * math.pi, count * 4 + 1)
    rows = []
    for r, z, share in profile:
        cuts = [1 - depth * share * (1 - abs(math.sin(count * a / 2)) ** 0.8) for a in angles]
        rows.append([direction(math.degrees(a)) * r * cut + Vector((0, 0, z)) for a, cut in zip(angles, cuts)])
    mb.grid(rows, angles * max(r for r, _, _ in profile), fit_kit.run_length([p[:2] for p in profile]), GILT)


def leaf_ring(mb, count, spine, widths, turned=0.0, lobes=2):
    line = [(r, 0, z) for r, z in fit_kit.curve(spine, 3)]
    for k in range(count):
        with fit_kit.moved(mb, fit_kit.at(turn=360 * k / count + turned)):
            ornament.acanthus(mb, line, resampled(widths, len(line)), GILT, side=(0, 1, 0), lobes=lobes, columns=4)


def vase(mb, z0, height, r0, r1, flutes):
    shape = [(1.00, 0.0, 0.0), (1.04, 0.05, 0.5), (1.18, 0.25, 1.0), (1.42, 0.50, 1.0), (1.70, 0.75, 1.0), (1.90, 0.92, 1.0), (1.96, 0.97, 0.4), (1.90, 1.00, 0.0)]
    grow = (r1 / r0 - 1) / 0.96
    fluted(mb, [(r0 * (1 + (r - 1) * grow), z0 + height * z, share) for r, z, share in shape], flutes, 0.22)
    r, z = r1 * 1.01, z0 + height
    mb.lathe([(r * 0.95, z - 0.008), (r, z - 0.004), (r * 1.05, z + 0.006), (r * 1.02, z + 0.016), (r * 0.90, z + 0.020), (r * 0.40, z + 0.022)], GILT, segments=40)


def ring(mb, r, z, thickness):
    points = kit.arc_points(r, z, thickness, -90, 90, 8)
    mb.lathe([(r - thickness * 1.2, z - thickness), *points, (r - thickness * 1.2, z + thickness)], GILT, segments=36)


def arm(scale):
    """One leafy arm with its drip pan and spike; it starts at the stem and runs along +X."""
    mb = kit.MeshBuilder(f"Fit_GiltCandelabrum_Arm_{round(scale * 100)}")
    path = fit_kit.curve([(r * scale + 0.02 * (1 - scale), 0.0, z * scale) for r, z in ARM_LINE], 3)
    radii = np.interp(np.linspace(0, 1, len(path)), [0, 0.5, 1], [0.036, 0.030, 0.021]) * (0.55 + 0.45 * scale)
    fk.rod(mb, path, radii, GILT, sides=10, cap=False)
    k = max(scale, 0.72)
    below = [(p[0], 0, p[2] - r * 1.05) for p, r in zip(path, radii)][2:11]
    above = [(p[0], 0, p[2] + r * 1.05) for p, r in zip(path, radii)][8:14]
    x, _, z = below[-1]
    below += [(x + 0.035 * k, 0, z - 0.030 * k), (x + 0.075 * k, 0, z - 0.026 * k)]
    x, _, z = above[-1]
    above += [(x - 0.012 * k, 0, z + 0.034 * k), (x - 0.040 * k, 0, z + 0.046 * k)]
    ornament.acanthus(mb, below, resampled([0.020, 0.052, 0.048, 0.038, 0.003], len(below)) * k, GILT, side=(0, -1, 0), lobes=4, cup=0.7)
    ornament.acanthus(mb, above, resampled([0.014, 0.036, 0.003], len(above)) * k, GILT, side=(0, 1, 0), lobes=3, cup=0.6)
    with fit_kit.moved(mb, fit_kit.at(*path[-1])):
        mb.lathe([(r * k, h * k) for r, h in PAN], GILT, segments=20)
        mb.lathe([(0.0055, 0.070 * k), (0.0050, 0.088 * k), (0.0008, 0.128 * k)], IRON, segments=8)
    return fit_kit.finish(mb, smooth_angle=50)


def foot_and_vases(mb):
    mb.lathe([(0.310, 1.026), (0.306, 1.040), (0.268, 1.052), (0.205, 1.082), (0.158, 1.122), (0.132, 1.168), (0.126, 1.188)], GILT, segments=48)
    leaf_ring(mb, 6, [(0.142, 1.176), (0.176, 1.128), (0.232, 1.086), (0.296, 1.066), (0.350, 1.050), (0.372, 1.066)], [0.040, 0.078, 0.090, 0.070, 0.040, 0.004], turned=30, lobes=3)
    ring(mb, 0.120, 1.206, 0.018)
    mb.lathe([(0.118, 1.222), (0.104, 1.240), (0.100, 1.290), (0.108, 1.330)], GILT, segments=36)
    ring(mb, 0.116, 1.348, 0.019)
    vase(mb, 1.366, 0.420, 0.108, 0.196, 14)
    leaf_ring(mb, 12, [(0.165, 1.790), (0.200, 1.815), (0.235, 1.806), (0.268, 1.770)], [0.040, 0.052, 0.040, 0.004])
    fluted(mb, [(0.110, 1.802, 0), (0.150, 1.825, 0.5), (0.176, 1.865, 1), (0.176, 1.905, 1), (0.150, 1.950, 1), (0.104, 1.985, 0.4), (0.088, 1.995, 0)], 12, 0.16)
    vase(mb, 1.995, 0.375, 0.088, 0.150, 12)
    leaf_ring(mb, 10, [(0.125, 2.380), (0.158, 2.405), (0.190, 2.396), (0.220, 2.362)], [0.034, 0.044, 0.034, 0.004], turned=18)


def crown(mb):
    mb.lathe([(0.105, 2.388), (0.118, 2.430), (0.108, 2.480), (0.086, 2.520), (0.092, 2.545)], GILT, segments=32)
    mb.lathe([(0.092, 2.545), (0.142, 2.556), (0.150, 2.566), (0.146, 2.576), (0.096, 2.582), (0.080, 2.590)], GILT, segments=36)
    fluted(mb, [(0.084, 2.588, 0), (0.090, 2.640, 0.6), (0.094, 2.760, 1), (0.104, 2.880, 1), (0.126, 2.960, 0.8), (0.134, 2.985, 0), (0.110, 2.996, 0)], 10, 0.14)
    leaf_ring(mb, 5, [(0.092, 2.600), (0.112, 2.680), (0.116, 2.780), (0.124, 2.860), (0.156, 2.905)], [0.030, 0.052, 0.046, 0.034, 0.004], lobes=4)
    leaf_ring(mb, 5, [(0.094, 2.720), (0.112, 2.800), (0.122, 2.880), (0.142, 2.945), (0.180, 2.975)], [0.028, 0.046, 0.044, 0.034, 0.004], turned=36, lobes=4)
    mb.lathe([(0.110, 2.994), (0.096, 3.030), (0.074, 3.060), (0.070, 3.200), (0.076, 3.420), (0.092, 3.440)], GILT, segments=32)
    for z, turned in ((3.070, 0), (3.230, 30)):
        leaf_ring(mb, 6, [(0.076, z), (0.092, z + 0.060), (0.093, z + 0.130), (0.105, z + 0.182), (0.133, z + 0.201)], [0.026, 0.038, 0.034, 0.024, 0.003], turned=turned, lobes=3)
    ring(mb, 0.090, 3.452, 0.014)
    scalloped_dish(mb)


def scalloped_dish(mb):
    dish = [(0.078, 3.464), (0.074, 3.490), (0.092, 3.512), (0.140, 3.530), (0.186, 3.546), (0.214, 3.566), (0.218, 3.578), (0.208, 3.584), (0.186, 3.572), (0.130, 3.560), (0.0, 3.556)]
    angles, rows = np.linspace(0, 2 * math.pi, 65), []
    for r, z in dish:
        share = min(max((r - 0.13) / 0.08, 0), 1)
        waves = [share * math.cos(16 * a) for a in angles]
        rows.append([direction(math.degrees(a)) * r * (1 + 0.035 * w) + Vector((0, 0, z + 0.006 * w)) for a, w in zip(angles, waves)])
    mb.grid(rows, angles * 0.2, fit_kit.run_length(dish), GILT)


def corner_leaves(mb, shape, corner):
    applied_leaf(mb, shape, corner, [(0, 0.875), (0, 0.76), (0, 0.60), (0, 0.46), (0, 0.34), (0, 0.27)], [0.060, 0.090, 0.165, 0.190, 0.140, 0.030], 0.050, 6)
    hooks = [([(0.03, 0.80), (0.075, 0.755), (0.125, 0.690), (0.155, 0.610)], [0.020, 0.048, 0.046, 0.006])]
    hooks += [([(0.03, 0.62), (0.10, 0.565), (0.18, 0.480), (0.235, 0.375)], [0.030, 0.072, 0.066, 0.008])]
    hooks += [([(0.04, 0.45), (0.12, 0.405), (0.21, 0.365), (0.285, 0.350)], [0.024, 0.050, 0.044, 0.006])]
    curl = [(0.030 + x, z) for x, z in scroll((0, 0.862), 0.030, 0.010, 90, 1.3, 14)]
    for sign in (-1, 1):
        for spine, widths in hooks:
            applied_leaf(mb, shape, corner, [(sign * a, z) for a, z in spine], widths, 0.036, 3)
        fk.rod(mb, [shape.point(corner, sign * 0.030, 0.86, d, z) for d, z in curl], 0.011, GILT, sides=8)


def finial(mb):
    for y in (-0.030, 0.030):
        fk.rod(mb, [(0.455 + x, y, z) for x, z in scroll((0, 1.062), 0.030, 0.010, 90, 1.3, 14)], 0.012, GILT, sides=8)
    spine = fit_kit.curve([(0.400, 0, 1.034), (0.440, 0, 1.075), (0.485, 0, 1.105), (0.520, 0, 1.100)], 3)
    ornament.acanthus(mb, spine, resampled([0.030, 0.042, 0.004], len(spine)), GILT, side=(0, 1, 0), lobes=2, columns=4)


def base(mb, rng):
    shape = Body()
    body(mb, shape)
    course(mb, shape, 0.20, [(-0.030, 0.196), (0.004, 0.196), (0.012, 0.204), (0.010, 0.218), (-0.002, 0.226)])
    lid(mb, shape, 0.20, 0.196, -0.030, flip=True)
    course(mb, shape, 0.90, [(-0.002, 0.884), (0.012, 0.888), (0.016, 0.902), (0.006, 0.912), (0.006, 0.926), (0.030, 0.944), (0.046, 0.960), (0.050, 0.972), (0.050, 1.012), (0.044, 1.020), (0.034, 1.026), (0.020, Z_PLATE)])
    lid(mb, shape, 0.90, Z_PLATE, 0.020)
    for corner in CORNERS:
        corner_leaves(mb, shape, corner)
        garland(mb, shape, corner, rng)
        apron_scrolls(mb, shape, corner)
        with fit_kit.moved(mb, fit_kit.at(turn=corner)):
            paw(mb)
            finial(mb)


def candelabrum():
    mb, rng = kit.MeshBuilder("Fit_GiltCandelabrum"), random.Random(225)
    base(mb, rng)
    foot_and_vases(mb)
    crown(mb)
    return fit_kit.finish(mb, smooth_angle=50)


def place_candelabra():
    mesh, arms, rng = candelabrum(), [arm(tier["scale"]) for tier in TIERS], random.Random(9)
    azimuth = D.EXEDRA_TRAPEZOID_AZIMUTHS[2]
    column = math.radians(D.EXEDRA_COLUMN_OFFSET_ANGLE)
    side, depth = D.EXEDRA_COLUMN_R * math.sin(column) + 1.42, D.EXEDRA_COLUMN_R * math.cos(column) - 0.80
    for name, sign, lean in (("Left", 1, 2.0), ("Right", -1, -5.0)):
        spot, turned = kit.polar(depth, azimuth) + kit.polar(side, azimuth + 90 * sign), azimuth + 180 + lean
        fk.put(mesh, spot.x, spot.y, 0.0, turned, name=f"Fit_GiltCandelabrum_{name}")
        for tier, arm_mesh in zip(TIERS, arms):
            for k in range(tier["arms"]):
                swing = turned + 360 * k / tier["arms"] + tier["turn"] + rng.uniform(-3, 3)
                placed = fk.put(arm_mesh, spot.x, spot.y, tier["z"], swing, name=f"{arm_mesh.name}_{name}_{k + 1}")
                placed.rotation_euler.y = math.radians(rng.uniform(-1.6, 1.6))
