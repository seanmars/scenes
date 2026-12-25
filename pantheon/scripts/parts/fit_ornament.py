"""Ornament shared by the fittings: bars, straps, turned work, leaves, flowers, garlands, ropes and hanging cloth.

Flat ornament lies in the plane y = 0 with its front toward -Y.
"""

import math
import random

import numpy as np
from mathutils import Vector

import kit
from parts.fit_kit import curve, left_of, run_length, tangents

STRAP_SECTION = [(-1.0, 0.0), (-1.0, 0.72), (-0.78, 1.0), (-0.48, 0.74), (0.48, 0.74), (0.78, 1.0), (1.0, 0.72), (1.0, 0.0)]
WAX, WICK = "wax", "iron_dark"


def skin(mb, rings, mat, caps=False):
    """Closed sections rings[station][corner], joined along their path. The winding is found from the section centre."""
    rings = np.asarray(rings, float)
    closed = np.concatenate([rings, rings[:, :1]], axis=1)
    middle = len(rings) // 2
    a, b, c = closed[middle, 0], closed[middle, 1], closed[min(middle + 1, len(rings) - 1), 0]
    if middle + 1 >= len(rings):
        a, b, c = closed[0, 0], closed[0, 1], closed[1, 0]
    facing = float(np.cross(c - a, b - a) @ (a - rings[middle if middle + 1 < len(rings) else 0].mean(axis=0)))
    around = run_length(closed[middle])
    mb.grid(closed.transpose(1, 0, 2), run_length(rings.mean(axis=1)), around, mat, flip=facing < 0)
    if caps:
        for ring, flip in ((rings[0], facing > 0), (rings[-1], facing < 0)):
            mb.polygon([Vector(p) for p in ring], mat, flip=not flip)


def tube(mb, path, radius, mat, sides=8, up=None, closed=False):
    """Round bar along a 3D path. radius: number or one value per point. Open ends are closed with a blunt tip."""
    path = np.asarray(path, float)
    radii = np.broadcast_to(np.asarray(radius, float), (len(path),)).copy()
    if closed:
        path, radii = np.vstack([path, path[:1]]), np.append(radii, radii[0])
    t = tangents(path)
    if closed:
        t[0] = t[-1] = (t[0] + t[-1]) / np.linalg.norm(t[0] + t[-1])
    guide = np.asarray(up, float) if up is not None else np.eye(3)[int(np.argmin(np.abs(t[0])))]
    angles = np.linspace(0, 2 * math.pi, sides + 1)[:-1]
    rings = []
    for p, d, r in zip(path, t, radii):
        guide = guide - d * (guide @ d)
        guide /= np.linalg.norm(guide)
        side = np.cross(guide, d)
        rings.append([p + r * (math.cos(a) * guide + math.sin(a) * side) for a in angles])
    if not closed:
        first, last = np.array(rings[0]), np.array(rings[-1])
        tip_a = path[0] - t[0] * radii[0] * 0.35 + (first - path[0]) * 0.02
        tip_b = path[-1] + t[-1] * radii[-1] * 0.35 + (last - path[-1]) * 0.02
        rings = [tip_a, *rings, tip_b]
    skin(mb, rings, mat)


def strap(mb, path, half_width, thickness, mat, side=1.0):
    """Channelled band in the vertical plane x = 0. path: (out, up) with out toward -Y; relief grows to the left of the path."""
    path = np.asarray(path, float)
    widths = np.broadcast_to(np.asarray(half_width, float), (len(path),))
    depths = np.broadcast_to(np.asarray(thickness, float), (len(path),))
    rings = []
    for p, n, w, d in zip(path, left_of(path) * side, widths, depths):
        rings.append([(k * w, -(p[0] + n[0] * h * d), p[1] + n[1] * h * d) for k, h in STRAP_SECTION])
    skin(mb, rings, mat, caps=True)


def frond(mb, path, half_width, height, mat, lobes=0, across=5, back=0.0):
    """Leaf in relief along a plane curve (x, z): pointed tip, mid rib, scalloped edge with veins when lobes > 0."""
    path = np.asarray(path, float)
    count = len(path)
    t = np.linspace(0, 1, count)
    swell = np.clip(np.sin(math.pi * np.clip(t * 0.86 + 0.14, 0, 1)) ** 0.75, 0, None)
    swell[-1] = 0.0
    scallop = 1 - 0.32 * np.abs(np.cos(math.pi * lobes * t)) ** 3 if lobes else np.ones(count)
    s = np.linspace(-1, 1, across)
    normal = left_of(path)
    points, veins = [], []
    for k in s:
        reach = k * half_width * swell * scallop
        rise = height * (0.25 + 0.75 * swell) * (1 - abs(k) ** 1.8)
        if lobes:
            rise = rise * (0.82 + 0.18 * np.cos(2 * math.pi * lobes * (t - 0.25 * abs(k) / max(lobes, 1))))
        if abs(k) < 1e-6:
            rise = rise * 0.80 + height * 0.10
        rise = np.where(np.abs(k) > 0.999, -back, rise)
        points.append(np.stack([path[:, 0] + normal[:, 0] * reach, -rise, path[:, 1] + normal[:, 1] * reach], axis=1))
        veins.append(np.full(count, k * half_width))
    mb.grid(points, run_length(path), np.array(veins), mat)


def petal(mb, start, end, half_width, height, mat, lobes=0, steps=8, across=5):
    frond(mb, np.linspace(start, end, steps + 1), half_width, height, mat, lobes, across)


def disc(mb, radii, heights, mat, segments=24, start=0.0, end=360.0, lift=None):
    """Polar relief, rows from the rim to the middle. lift(rho, angle) adds relief; angles in radians."""
    angles = np.radians(np.linspace(start, end, segments + 1))
    points, us, vs = [], [], []
    for r, h in zip(radii, heights):
        extra = np.array([lift(r, a) for a in angles]) if lift else np.zeros(len(angles))
        points.append(np.stack([r * np.cos(angles), -(h + extra), r * np.sin(angles)], axis=1))
        us.append(r * np.cos(angles))
        vs.append(r * np.sin(angles))
    mb.grid(points, np.array(us), np.array(vs), mat)


def rosette(mb, r, height, mat, petals=6, segments=None):
    def lift(rho, a):
        ring = math.sin(math.pi * min(rho / r, 1.0)) ** 0.8
        return height * ring * (0.45 + 0.55 * abs(math.cos(petals * a / 2)))

    radii = [r, 0.90 * r, 0.72 * r, 0.52 * r, 0.36 * r, 0.30 * r, 0.20 * r, 0.0]
    heights = [0.0, 0.10 * height, 0.15 * height, 0.1 * height, 0.0, 0.55 * height, 0.95 * height, 1.1 * height]
    disc(mb, radii, heights, mat, segments or petals * 6, lift=lambda rho, a: lift(rho, a) if rho > 0.33 * r else 0.0)


def shell(mb, r, height, mat, ribs=9, opening=200.0):
    """Scallop shell with convex ribs; the hinge is at the origin and the fan opens upward."""
    start, end = 90 - opening / 2, 90 + opening / 2
    phase = math.pi * ribs / math.radians(opening)

    def rib(a):
        return abs(math.sin(phase * (a - math.radians(start))))

    segments = ribs * 6
    angles = np.radians(np.linspace(start, end, segments + 1))
    shares = [(1.0, 0.0), (0.97, 0.42), (0.80, 0.80), (0.55, 1.0), (0.28, 0.85), (0.10, 0.55), (0.0, 0.5)]
    points, us, vs = [], [], []
    for share, h in shares:
        rho = np.array([r * share * (0.90 + 0.10 * rib(a)) for a in angles])
        lift = np.array([height * h * (0.72 + 0.28 * rib(a) * min(share * 2, 1.0)) for a in angles]) * (share < 1)
        points.append(np.stack([rho * np.cos(angles), -lift, rho * np.sin(angles)], axis=1))
        us.append(rho * np.cos(angles))
        vs.append(rho * np.sin(angles))
    mb.grid(points, np.array(us), np.array(vs), mat)


def palmette(mb, width, height, relief, mat, lobes=9):
    """Upright fan of lobes with a rib in each, standing on z = 0."""
    for angle in np.linspace(-78, 78, lobes):
        a = math.radians(angle)
        reach = height * (1 - 0.42 * abs(angle) / 78)
        side = width / 2 * math.sin(a)
        path = curve([(0.10 * side, 0.02 * height), (0.55 * side, 0.45 * reach * math.cos(a * 0.6)), (side, reach * max(math.cos(a), 0.12))], 4)
        frond(mb, path, 0.105 * height, relief * (1.0 - 0.0045 * abs(angle)), mat, across=5)


def turned(mb, profile, mat, segments=32, shape=None, centre=(0.0, 0.0), upright=False):
    """Lathe whose radius is multiplied by shape(angle array, share of the profile). Angles start at the front, in radians.

    upright: U follows the axis, for wood grain."""
    angles = np.linspace(0, 2 * math.pi, segments + 1)
    run = run_length(profile)
    r_ref = max(r for r, _ in profile)
    points = []
    for (r, z), share in zip(profile, run / run[-1]):
        radius = r * (shape(angles, share) if shape else np.ones(len(angles)))
        points.append(np.stack([centre[0] + radius * np.sin(angles), centre[1] - radius * np.cos(angles), np.full(len(angles), z)], axis=1))
    size = kit.SIZE_M.get(mat, 1.0)
    girth = max(round(2 * math.pi * r_ref / size), 1) * size if r_ref > 0.08 else 2 * math.pi * r_ref
    around, up = np.meshgrid(np.linspace(0, girth, segments + 1), run)
    mb.grid(points, up if upright else around, around if upright else up, mat)


def lobed(count, depth, power=1.0):
    return lambda angles, share: 1 - depth * (1 - np.abs(np.cos(count * angles / 2)) ** power)


def swelling(r, z0, z1, steps=8):
    """Half-round moulding from z0 to z1 whose widest point lies at r."""
    half = (z1 - z0) / 2
    angles = np.linspace(-math.pi / 2, math.pi / 2, steps + 1)
    return [(r - half + half * math.cos(a), z0 + half + half * math.sin(a)) for a in angles]


def ball(mb, centre, r, mat, rings=8, segments=16, flat=1.0):
    angles = np.linspace(-math.pi / 2, math.pi / 2, rings + 1)
    profile = [(max(r * math.cos(a), 0.0), centre[2] + flat * r * math.sin(a)) for a in angles]
    turned(mb, profile, mat, segments, centre=centre[:2])


def beaded(mb, r, z, count, size, mat):
    """Row of beads round a vertical axis, as one modulated moulding."""
    turned(mb, swelling(r + size, z - size, z + size, 4), mat, count * 4, lobed(count, 1.2 * size / r, 0.7))


def candle(mb, x, y, z0, z1, r, segments=20):
    top = z1 - 0.006
    turned(mb, [(r, z0), (r, top - 0.004), (r * 0.93, top), (r * 0.62, top - 0.003), (r * 0.10, top - 0.008), (0.0, top - 0.008)], WAX, segments, centre=(x, y))
    tube(mb, [(x, y, top - 0.010), (x, y, top + 0.004), (x + 0.0015, y, top + 0.011)], 0.0014, WICK, 5)


def blade(mb, spine, half_width, mat, across=(1, 0, 0), fold=0.25, uv=(0.0, 0.0), upright=False):
    """Free leaf with a front and a back along a 3D spine: pointed at both ends, folded along the mid rib.

    upright: V follows the leaf, for textures whose veins run along V."""
    spine = np.asarray(spine, float)
    t = np.linspace(0, 1, len(spine))
    width = half_width * np.sin(math.pi * np.clip(t, 0, 1) ** 0.72) ** 0.85
    d = tangents(spine)
    side = np.asarray(across, float)
    side = side - d * (d @ side)[:, None]
    side /= np.maximum(np.linalg.norm(side, axis=1), 1e-9)[:, None]
    up = np.cross(side, d)
    rows, vs = [], []
    for k in (-1.0, -0.5, 0.0, 0.5, 1.0):
        lift = width * fold * (abs(k) - 0.25 * abs(k) ** 3)
        rows.append(spine + side * (k * width)[:, None] + up * lift[:, None])
        vs.append(np.full(len(spine), k * half_width + uv[1]))
    along, aside = np.broadcast_to(run_length(spine) + uv[0], (5, len(spine))), np.array(vs)
    u, v = (aside, along) if upright else (along, aside)
    mb.grid(rows, u, v, mat, flip=True)
    mb.grid([row - up * 0.0008 for row in rows], u, v, mat)


def frames_along(path, closed=False):
    """Points of a 3D path as vectors, its directions, and at every point two vectors across it that are carried along without twist."""
    pts = [Vector(p) for p in path]
    count = len(pts)
    directions = []
    for i in range(count):
        a = pts[(i - 1) % count] if closed else pts[max(i - 1, 0)]
        b = pts[(i + 1) % count] if closed else pts[min(i + 1, count - 1)]
        directions.append((b - a).normalized())
    normal = directions[0].orthogonal().normalized()
    frames = []
    for direction in directions:
        normal = (normal - direction * normal.dot(direction)).normalized()
        frames.append((normal, direction.cross(normal)))
    return pts, directions, frames


def acanthus(mb, spine, widths, mat, side, lobes=0, cup=0.25, columns=6, thickness=0.006, rib=0.25):
    """Two-sided leaf with a thick body, cupped and lobed. spine: 3D points from root to tip; widths: half widths at the spine points; side: direction across the leaf."""
    pts, directions, _ = frames_along(spine)
    across = np.linspace(-1, 1, columns + 1)
    count = len(pts)
    front, back = [], []
    for i, (p, tangent) in enumerate(zip(pts, directions)):
        t = i / (count - 1)
        s = (Vector(side) - tangent * Vector(side).dot(tangent)).normalized()
        normal = s.cross(tangent).normalized()
        notch = 1 - 0.42 * abs(math.sin(math.pi * lobes * t)) ** 3 if lobes else 1.0
        half = widths[i] * notch
        row_front, row_back = [], []
        for w in across:
            depth = half * (cup * w * w - rib * max(0.0, 1 - 5 * abs(w)))
            slope = -tangent * half * 0.35 * abs(w) if lobes else Vector()
            base = p + s * (half * w) - normal * depth + slope
            body = thickness * (1 - w * w) * min(1.0, 6 * (1 - t) + 0.05)
            row_front.append(base + normal * body)
            row_back.append(base - normal * body)
        front.append(row_front)
        back.append(row_back)
    along = np.concatenate([[0.0], np.cumsum([(b - a).length for a, b in zip(pts, pts[1:])])])
    us = np.array([across * max(widths[i], 1e-3) for i in range(count)])
    mb.grid(front, us, along, mat)
    mb.grid(back, us, along, mat, flip=True)


def frame_rings(path, guide):
    """Guide and side vectors along a 3D path; the guide direction is carried along without twist."""
    path = np.asarray(path, float)
    guide = np.asarray(guide, float)
    ups, sides = [], []
    for direction in tangents(path):
        guide = guide - direction * (guide @ direction)
        guide = guide / np.linalg.norm(guide)
        ups.append(guide)
        sides.append(np.cross(guide, direction))
    return path, np.array(ups), np.array(sides)


def resampled(path, count):
    dense = np.asarray(path, float)
    run = run_length(dense)
    distance = np.linspace(0, run[-1], count + 1)
    return np.stack([np.interp(distance, run, dense[:, k]) for k in range(dense.shape[1])], axis=1), distance


def leaf_scales(rows, around, along_steps, across_steps):
    """Height map 0..1 of pointed leaves laid like roof tiles, two layers shifted by half a leaf."""
    u = np.arange(rows * along_steps + 1) / along_steps
    v = np.arange(around * across_steps) / across_steps
    height = np.zeros((len(u), len(v)))
    for shift in (0.0, 0.5):
        a = (u + shift) % 1.0
        b = np.abs((v + shift) % 1.0 - 0.5)
        width = 0.58 * np.sin(math.pi * (0.26 + 0.74 * a)) ** 0.75 + 0.02
        leaf = (0.25 + 0.75 * a)[:, None] * np.clip(1 - (b[None, :] / width[:, None]) ** 2, 0, None) ** 0.5
        height = np.maximum(height, leaf)
    return height


def leafy_tube(mb, path, radius, mat, leaf=0.05, around=7, relief=0.16, guide=(0, -1, 0), steps=(4, 3), turn_at=None, closed=False):
    """Garland of overlapping leaves. radius: number or function of the share of the path. turn_at: share where the leaves change direction."""
    rows = max(2, round(run_length(np.asarray(path, float))[-1] / leaf))
    height = leaf_scales(rows, around, *steps)
    share = np.linspace(0, 1, len(height))
    if turn_at is not None:
        height = np.where((share > turn_at)[:, None], height[::-1], height)
    points, ups, sides = frame_rings(resampled(path, len(height) - 1)[0], guide)
    if closed:
        ups[-1], sides[-1] = ups[0], sides[0]
    radii = np.array([radius(t) for t in share]) if callable(radius) else np.full(len(share), radius)
    angles = np.linspace(0, 2 * math.pi, height.shape[1] + 1)[:-1]
    swell = radii[:, None] * (1 - relief + 2 * relief * height)
    rings = points[:, None] + swell[:, :, None] * (np.cos(angles)[None, :, None] * ups[:, None] + np.sin(angles)[None, :, None] * sides[:, None])
    skin(mb, rings, mat, caps=not closed)


def rope(mb, path, radius, mat, pitch=0.11, strands=3, guide=(0, 0, 1), per_strand=4, per_pitch=7):
    """Twisted rope with rounded strands."""
    count = max(2, round(run_length(np.asarray(path, float))[-1] / pitch * per_pitch))
    samples, distance = resampled(path, count)
    points, ups, sides = frame_rings(samples, guide)
    angles = np.linspace(0, 2 * math.pi, strands * per_strand + 1)[:-1]
    profile = radius * (0.76 + 0.24 * np.abs(np.sin(strands * angles / 2)) ** 0.7)
    phase = angles[None, :] + (2 * math.pi * distance / (pitch * strands))[:, None]
    rings = points[:, None] + profile[None, :, None] * (np.cos(phase)[:, :, None] * ups[:, None] + np.sin(phase)[:, :, None] * sides[:, None])
    skin(mb, rings, mat, caps=True)


def sagging(start, end, sag, count=24):
    """Hanging curve between two points."""
    a, b, t = np.asarray(start, float), np.asarray(end, float), np.linspace(0, 1, count + 1)
    path = a + (b - a) * t[:, None]
    path[:, 2] -= sag * 4 * t * (1 - t)
    return path


def ribbon(mb, path, half_width, height, mat, lift=None, back=0.0):
    """Flat band with raised edges along a plane curve (x, z). lift: extra height for every point of the path."""
    path = np.asarray(path, float)
    widths = np.broadcast_to(np.asarray(half_width, float), (len(path),))
    rise = np.zeros(len(path)) if lift is None else np.asarray(lift, float)
    normal = left_of(path)
    section = [(1.0, -back), (1.0, height), (0.72, height * 0.82), (-0.72, height * 0.82), (-1.0, height), (-1.0, -back)]
    points = []
    for k, h in section:
        level = h + rise if h > 0 else np.full(len(path), h)
        points.append(np.stack([path[:, 0] + normal[:, 0] * widths * k, -level, path[:, 1] + normal[:, 1] * widths * k], axis=1))
    mean = float(widths.mean())
    mb.grid(points, run_length(path), run_length([(k * mean, h) for k, h in section]), mat, flip=True)


def cloth(mb, points, us, vs, mat, thickness=0.0022):
    """Thin cloth with a front and a back; the front faces the viewer when the rows run upward."""
    points = np.asarray(points, float)
    normal = np.cross(np.gradient(points, axis=1), np.gradient(points, axis=0))
    normal /= np.maximum(np.linalg.norm(normal, axis=2), 1e-9)[..., None]
    mb.grid(points, us, vs, mat)
    mb.grid(points - normal * thickness, us, vs, mat, flip=True)


def hanging(mb, start, end, z_top, drop, mat, seed, fold):
    """Cloth over a straight edge, walked from the viewer's left to the right. The folds grow toward the hem."""
    start, end = np.array(start, float), np.array(end, float)
    length = np.linalg.norm(end - start)
    direction = (end - start) / length
    out = np.array([direction[1], -direction[0]])
    s = np.linspace(0, length, max(int(length / 0.022), 24) + 1)
    phases = np.random.default_rng(seed).uniform(0, 2 * math.pi, 3)
    wave = sum(a * np.sin(2 * math.pi * s / w + p) for a, w, p in zip((0.55, 0.30, 0.15), (0.31, 0.17, 0.09), phases))
    shares = np.linspace(1, 0, 6)
    points = []
    for t in shares:
        bulge = 0.010 * min(t * 6, 1.0) + fold * t**1.3 * (1 + wave)
        points.append(np.column_stack([start + direction * s[:, None] + out * bulge[:, None], np.full(len(s), z_top - drop * t)]))
    cloth(mb, points, s, -drop * shares, mat)


def lace(mb, start, end, z, mat, seed):
    """Row of openwork scallops: two arcs, spokes and small loops of thread along a hem."""
    start, end, rng = np.array(start, float), np.array(end, float), random.Random(seed)
    length = np.linalg.norm(end - start)
    direction, count = (end - start) / length, max(1, round(length / 0.096))
    out, pitch = np.array([direction[1], -direction[0]]), length / count

    def at(along, drop, lift=0.0):
        return (*(start + direction * along + out * (0.0135 + 0.10 * drop + lift)), z - drop)

    for k in range(count):
        middle, half, deep = (k + 0.5) * pitch, pitch / 2, 0.040 * rng.uniform(0.94, 1.06)
        for scale, width in ((1.0, 0.0026), (0.80, 0.0014), (0.46, 0.0014)):
            arc = [at(middle + half * scale * math.cos(a), deep * scale * math.sin(a)) for a in np.linspace(0, math.pi, 9)]
            tube(mb, arc, width, mat, 3)
        for a in np.linspace(0.30, math.pi - 0.30, 8):
            spoke = [at(middle + half * r * math.cos(a), deep * r * math.sin(a)) for r in (0.08, 0.99)]
            tube(mb, spoke, 0.0011, mat, 3)
