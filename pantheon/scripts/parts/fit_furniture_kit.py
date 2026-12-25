"""Placement and joinery tools of the furniture: slabs with rounded edges, chamfered boxes, rods, ellipsoids, painted lines."""

import math

import numpy as np
from mathutils import Vector

import kit
from parts.fit_kit import offset_loop, run_length, signed_area
from parts.fit_ornament import frames_along

COLLECTION = "FitFurniture"
FLOOR_GAP = 0.0010


def toward_centre(azimuth):
    return math.radians(azimuth + 180)


def put(mesh, x, y, z=0.0, degrees=0.0, name=None):
    return kit.place(mesh, COLLECTION, (x, y, z + FLOOR_GAP), math.radians(degrees), name=name)


def put_polar(mesh, r, azimuth, z=0.0, turned=0.0, name=None):
    return kit.place(mesh, COLLECTION, kit.polar(r, azimuth, z + FLOOR_GAP), toward_centre(azimuth + turned), name=name)


def rounded_rect(x0, x1, z0, z1, r, segments=4):
    points = []
    for cx, cz, start in ((x1 - r, z0 + r, -90), (x1 - r, z1 - r, 0), (x0 + r, z1 - r, 90), (x0 + r, z0 + r, 180)):
        points += kit.arc_points(cx, cz, r, start, start + 90, segments)
    return points


def _rim(mb, loop, rings, mat):
    """Side strips of a slab. rings: (inset, d) from the back edge to the front edge."""
    closed = [np.vstack([offset_loop(loop, inset), offset_loop(loop, inset)[:1]]) for inset, _ in rings]
    points = [[(p[0], -d, p[1]) for p in ring] for ring, (_, d) in zip(closed, rings)]
    outer = np.vstack([np.array(loop, float), np.array(loop[:1], float)])
    mb.grid(points, run_length(outer), [d for _, d in rings], mat)


def slab(mb, outline, thickness, mat, bevel=0.003, steps=2, grain=(1, 0, 0), holes=(), back=True, uv=(0.0, 0.0)):
    """Plate with rounded edges. Outline (x, z) counter-clockwise seen from the front at y = -thickness; the back is at y = 0."""
    loops = [outline if signed_area(outline) > 0 else outline[::-1]]
    loops += [hole if signed_area(hole) < 0 else hole[::-1] for hole in holes]
    quarter = np.linspace(0, math.pi / 2, steps + 1)
    front = [(bevel * (1 - math.cos(a)), thickness - bevel * (1 - math.sin(a))) for a in quarter] if bevel else [(0.0, thickness)]
    rear = [(inset, thickness - d) for inset, d in reversed(front)] if back else [(0.0, 0.0)]
    for loop in loops:
        _rim(mb, loop, rear + front, mat)
    lids = [offset_loop(loop, front[-1][0]) for loop in loops]
    face = [[(x, -thickness, z) for x, z in lid] for lid in lids]
    mb.polygon(face[0], mat, holes=face[1:], x_dir=grain, uv_offset=uv)
    if back:
        rear_face = [[(x, 0.0, z) for x, z in lid] for lid in lids]
        mb.polygon(rear_face[0], mat, holes=rear_face[1:], x_dir=grain, flip=True, uv_offset=uv)


def chamfered_box(mb, x0, x1, y0, y1, z0, z1, mat, bevel=0.003, grain="x", uv=(0.0, 0.0)):
    """Box whose texture runs along the grain axis."""
    low, high = np.array([x0, y0, z0]), np.array([x1, y1, z1])
    axis = "xyz".index(grain)
    along = np.eye(3)[axis]

    def corner(signs, flat):
        point = np.where(np.array(signs) > 0, high, low).astype(float)
        for k in range(3):
            if k != flat:
                point[k] -= signs[k] * bevel
        return point

    def add(points, normal):
        pts = [np.array(p) for p in points]
        if np.dot(np.cross(pts[1] - pts[0], pts[2] - pts[0]), normal) < 0:
            pts.reverse()
        u = along if abs(np.dot(along, normal)) < 0.9 * np.linalg.norm(normal) else np.roll(along, 1)
        v = np.cross(normal / np.linalg.norm(normal), u)
        mb.face(pts, [(np.dot(p, u) + uv[0], np.dot(p, v) + uv[1]) for p in pts], mat)

    for k in range(3):
        a, b = (k + 1) % 3, (k + 2) % 3
        for sign in (-1, 1):
            ring = []
            for sa, sb in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
                signs = [0, 0, 0]
                signs[k], signs[a], signs[b] = sign, sa, sb
                ring.append(corner(signs, k))
            add(ring, sign * np.eye(3)[k])
        if not bevel:
            continue
        for sa in (-1, 1):
            for sb in (-1, 1):
                ends = [[0, 0, 0], [0, 0, 0]]
                for end, sk in zip(ends, (-1, 1)):
                    end[k], end[a], end[b] = sk, sa, sb
                first, second = ends
                add([corner(first, a), corner(second, a), corner(second, b), corner(first, b)], sa * np.eye(3)[a] + sb * np.eye(3)[b])
    if bevel:
        for signs in np.ndindex(2, 2, 2):
            s = [2 * v - 1 for v in signs]
            add([corner(s, 0), corner(s, 1), corner(s, 2)], np.array(s, float))


def rod(mb, path, radius, mat, sides=10, cap=True, closed=False, squash=1.0):
    """Round bar with flat ends along a 3D path. radius: one value or one per point. The texture runs along the bar."""
    pts, tangents, frames = frames_along(path, closed)
    radii = [float(r) for r in ([radius] * len(pts) if np.isscalar(radius) else radius)]
    if closed:
        pts, frames, radii = pts + pts[:1], frames + frames[:1], radii + radii[:1]
    lengths = np.concatenate([[0.0], np.cumsum([(b - a).length for a, b in zip(pts, pts[1:])])])
    angles = np.linspace(0, 2 * math.pi, sides + 1)
    rows = [[p + r * (math.cos(a) * n + squash * math.sin(a) * b) for p, r, (n, b) in zip(pts, radii, frames)] for a in angles]
    mb.grid(rows, lengths, angles * max(max(radii), 0.004), mat, flip=True)
    if cap and not closed:
        for index, flip in ((0, True), (-1, False)):
            if radii[index] > 1e-4:
                plan = [(radii[index] * math.cos(a), radii[index] * math.sin(a)) for a in angles[:-1]]
                mb.face([row[index] for row in rows[:-1]], plan, mat, flip)


def ellipsoid(mb, centre, radii, mat, segments=14, rings=8):
    rx, ry, rz = (radii,) * 3 if np.isscalar(radii) else radii
    angles, heights = np.linspace(0, 2 * math.pi, segments + 1), np.linspace(-math.pi / 2, math.pi / 2, rings + 1)
    cx, cy, cz = centre
    points = [[(cx + rx * math.cos(h) * math.cos(a), cy + ry * math.cos(h) * math.sin(a), cz + rz * math.sin(h)) for a in angles] for h in heights]
    mean = (rx + ry) / 2
    mb.grid(points, angles * mean, heights * rz, mat)


def painted_line(mb, path, width, mat, y):
    """Flat painted line of constant width through (x, z) points at depth y."""
    line = [Vector((x, 0, z)) for x, z in path]
    rows = [[], []]
    for i, p in enumerate(line):
        along = (line[min(i + 1, len(line) - 1)] - line[max(i - 1, 0)]).normalized()
        side = Vector((-along.z, 0, along.x)) * (width / 2)
        for row, sign in zip(rows, (-1, 1)):
            q = p + side * sign
            row.append((q.x, y, q.z))
    lengths = np.concatenate([[0.0], np.cumsum([(b - a).length for a, b in zip(line, line[1:])])])
    mb.grid(rows, lengths, [0, width], mat)
