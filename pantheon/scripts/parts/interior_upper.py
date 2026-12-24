"""Attic storey, coffered dome and oculus ring of the rotunda interior.

Wall parts are authored on a flat wall (x to the right, z up, -y toward the room) and bent onto their cylinder on export.
"""

import math
import random

import numpy as np
from mathutils import Vector

import dims
import kit
import orders

COLLECTION = "InteriorUpper"
R = dims.ROTUNDA_R

Z_BOTTOM = dims.Z_INNER_CORNICE_TOP
Z_PLINTH_TOP = 14.30
Z_BAND = 20.45
Z_CORNICE = 20.72
Z_TOP = dims.Z_SPRINGING

WINDOW = kit.Rect(-0.95, 0.95, 15.20, 18.60)
WINDOW_FRAME = 0.47
WINDOW_DEPTH = 1.00
Z_PEDIMENT = 19.25

PANEL_HALF_WIDTH = 1.97
PANEL_Z = (14.62, 19.28)
FRIEZE_PANEL_Z = (19.60, 20.28)
STRING_Z = 19.36

RESTORED_WINDOW = kit.Rect(-0.875, 0.875, 15.20, 17.60)
RESTORED_WINDOW_FRAME = 0.30
RESTORED_WINDOW_BAY = 2.55
RESTORED_PILASTER = 0.42
Z_RESTORED_BASE = 14.90
Z_RESTORED_TOP = 20.00

GORE = 360.0 / dims.COFFER_COLUMNS
COFFER_HALF = GORE * dims.COFFER_WIDTH_RATIO / 2
COFFER_STEPS = [4, 4, 4, 4, 3]
COFFER_COLUMNS_SPLIT = 6
COFFER_ROWS_SPLIT = 5
COFFER_SIDE = (0.25, 0.15)
COFFER_BOTTOM = (0.26, 0.35)
COFFER_TOP = (0.24, 0.88)
COFFER_VARIANTS = 4
EYE_BELOW_SPRINGING = dims.Z_SPRINGING - 1.70
OCULUS_ELEVATION = math.degrees(math.acos(dims.OCULUS_R / R))

POUCE = 0.02707 * 0.8


class BentBuilder(kit.MeshBuilder):
    def __init__(self, name, radius=R):
        super().__init__(name)
        self.radius = radius

    def to_mesh(self, smooth_angle=30.0, weld=1e-4):
        self.verts = [tuple(kit.polar(self.radius + y, -math.degrees(x / self.radius), z)) for x, y, z in self.verts]
        return super().to_mesh(smooth_angle, weld)


class ArchOnCylinder:
    def __init__(self, centre, radius, segments=48):
        self.centre, self.radius, self.segments = centre, radius, segments
        half = R * math.asin(radius / R)
        self.x0, self.x1 = centre - half, centre + half

    def breaks(self):
        chords = [self.radius * math.cos(math.pi * i / self.segments) for i in range(self.segments + 1)]
        plinth_chord = math.sqrt(self.radius**2 - (Z_PLINTH_TOP - dims.Z_ARCH_SPRINGING) ** 2)
        return [self.centre + R * math.asin(x / R) for x in [*chords, plinth_chord, -plinth_chord]]

    def span(self, s):
        x = R * math.sin((s - self.centre) / R)
        return Z_BOTTOM, dims.Z_ARCH_SPRINGING + math.sqrt(max(self.radius**2 - x**2, 0.0))


def shifted(rect, centre):
    return kit.Rect(rect.x0 + centre, rect.x1 + centre, rect.z0, rect.z1)


def arc_position(azimuth):
    return -math.radians(azimuth) * R


def running_length(points):
    steps = [math.dist(p, q) for p, q in zip(points, points[1:])]
    return [0.0, *np.cumsum(steps)]


def ogee(start, end, steps=6):
    ts = np.linspace(0, 1, steps + 1)
    return [(start[0] + (end[0] - start[0]) * (1 - math.cos(math.pi * t)) / 2, start[1] + (end[1] - start[1]) * t) for t in ts]


def ovolo(start, end, steps=4):
    angles = np.linspace(0, math.pi / 2, steps + 1)
    return [(start[0] + (end[0] - start[0]) * math.sin(a), start[1] + (end[1] - start[1]) * (1 - math.cos(a))) for a in angles]


def split(a, b, step):
    return np.linspace(a, b, max(1, math.ceil(abs(b - a) / step)) + 1)


def rect_outline(x0, x1, z0, z1, step=0.5):
    count = len(split(x0, x1, step))

    def outline(inset):
        xs = np.linspace(x0 + inset, x1 - inset, count)
        return [(x, z0 + inset) for x in xs] + [(x, z1 - inset) for x in xs[::-1]]

    return outline


def circle_outline(xc, zc, radius, segments=32):
    return lambda inset: kit.arc_points(xc, zc, radius - inset, 0, 360, segments)[:-1]


def spandrel_outline(side, arc_r, x_inner, x_outer, z_low, z_high, segments=20):
    """Field between an arch, a vertical outer edge and a level top edge; side is +1 for the right half."""

    def outline(inset):
        r, inner, outer = arc_r + inset, x_inner + inset, x_outer - inset
        low, high = z_low + inset, z_high - inset
        start = max(math.asin((low - dims.Z_ARCH_SPRINGING) / r), math.acos(min(outer / r, 1.0)))
        arc = kit.arc_points(0, dims.Z_ARCH_SPRINGING, r, math.degrees(math.acos(inner / r)), math.degrees(start), segments)
        top = [(x, high) for x in np.linspace(outer, inner, 9)]
        points = [(outer, max(low, min(arc[-1][1], high)))] + top + arc
        return points if side > 0 else [(-x, z) for x, z in reversed(points)]

    return outline


def frame(mb, outline, profile, mat):
    """Mitred moulding inside a closed outline. profile lists (inset, projection) from the outer edge inward."""
    rings = [outline(inset) for inset, _ in profile]
    base = rings[0]
    along = running_length(base + base[:1])
    across = running_length(profile)
    for j in range(len(base)):
        k = (j + 1) % len(base)
        tangent = Vector(base[k]) - Vector(base[j])
        if tangent.length < 1e-6:
            continue
        tangent.normalize()
        points = [[wall_point(ring[i], out) for i in (j, k)] for ring, (_, out) in zip(rings, profile)]
        us = [
            [along[j] + (Vector(ring[j]) - Vector(base[j])).dot(tangent), along[j + 1] + (Vector(ring[k]) - Vector(base[k])).dot(tangent)]
            for ring in rings
        ]
        mb.grid(points, us, across, mat)


def wall_point(position, out):
    return position[0], -out, position[1]


def field(mb, x0, x1, z0, z1, out, mat, uv_offset=(0.0, 0.0)):
    mb.wall(kit.plane_map((0, -out, 0)), x0, x1, z0, z1, mat, dx=0.5, uv_offset=uv_offset)


def plate(mb, x0, x1, z0, z1, out, mat, uv_offset=(0.0, 0.0)):
    frame(mb, rect_outline(x0, x1, z0, z1), [(0, 0), (0, out)], mat)
    field(mb, x0, x1, z0, z1, out, mat, uv_offset)


def disc(mb, xc, zc, radius, out, mat):
    mb.polygon([wall_point(p, out) for p in circle_outline(xc, zc, radius)(0)], mat, x_dir=(1, 0, 0))


def level_moulding(mb, profile, x0, x1, z, mat):
    """Horizontal moulding with returns to the wall at both ends."""
    front = [(x, 0, z) for x in split(x0, x1, 0.5)]
    mb.sweep(profile, [(x0, 0.03, z), *front, (x1, 0.03, z)], mat)


def bars(mb, xs, zs, half, y0, y1, mat, x_range, z_range):
    for x in xs:
        mb.box(x - half, x + half, y0, y1, *z_range, mat, skip="YzZ")
    for z in zs:
        mb.box(*x_range, y0 + 0.004, y1, z - half, z + half, mat, skip="YxX")


def raking_moulding(mb, half_width, z, slope, profile, mat):
    lift = math.hypot(1.0, slope)
    xs = np.concatenate([split(-half_width, 0, 0.45), split(0, half_width, 0.45)[1:]])

    def section(x):
        return [(x, -out, z + slope * (half_width - abs(x)) + up * lift) for out, up in profile]

    sections = [section(x) for x in xs]
    mb.grid([[s[i] for s in sections] for i in range(len(profile))], xs * lift, running_length(profile), mat)
    mb.polygon(sections[0], mat)
    mb.polygon(sections[-1], mat, flip=True)


def gable_field(mb, half_width, z, slope, out, mat):
    xs = np.concatenate([split(-half_width, 0, 0.45), split(0, half_width, 0.45)[1:]])
    tops = [z + slope * (half_width - abs(x)) for x in xs]
    points = [[(x, -out, z) for x in xs], [(x, -out, top) for x, top in zip(xs, tops)]]
    mb.grid(points, xs, [[z] * len(xs), tops], mat)


def attic_openings():
    windows = [shifted(WINDOW, arc_position(wrapped(a))) for a in plain_window_azimuths()]
    arches = [
        ArchOnCylinder(arc_position(dims.ENTRANCE_AZIMUTH), dims.ENTRANCE_HALF_WIDTH),
        ArchOnCylinder(arc_position(wrapped(dims.APSE_AZIMUTH)), dims.APSE_HALF_WIDTH),
    ]
    return windows + arches


def in_restored(azimuth):
    low, high = dims.ATTIC_RESTORED_AZIMUTH_RANGE
    return low < azimuth < high


def wrapped(azimuth):
    return azimuth if azimuth <= dims.ATTIC_RESTORED_AZIMUTH_RANGE[0] else azimuth - 360.0


def plain_window_azimuths():
    return [a for a in dims.ATTIC_WINDOW_AZIMUTHS if not in_restored(a)]


def panel_azimuths():
    beside_arches = {11.25, 168.75, 191.25, 348.75}
    candidates = [11.25 + 22.5 * k for k in range(16)]
    return [a for a in candidates if a not in beside_arches and not in_restored(a)]


def slab_edges(x0, x1):
    pitch = math.radians(11.25) * R
    inner = [k * pitch for k in range(-40, 41) if x0 + 0.2 < k * pitch < x1 - 0.2]
    return [x0, *inner, x1]


def attic_ground():
    rng = random.Random(11)
    mb = BentBuilder("AtticGround")
    low, high = dims.ATTIC_RESTORED_AZIMUTH_RANGE
    openings = attic_openings()
    flat = kit.plane_map((0, 0, 0))
    edges = slab_edges(arc_position(low), arc_position(high - 360.0))
    for a, b in zip(edges, edges[1:]):
        for z0, z1, mat in [(Z_BOTTOM, Z_PLINTH_TOP, "marble_pavonazzetto"), (Z_PLINTH_TOP, Z_BAND, "marble_giallo")]:
            mb.wall(flat, a, b, z0, z1, mat, openings, dx=0.5, uv_offset=(rng.uniform(0, 3), rng.uniform(0, 3)))
    edges = slab_edges(arc_position(high), arc_position(low))
    windows = [shifted(RESTORED_WINDOW, arc_position(a)) for a in dims.ATTIC_WINDOW_AZIMUTHS if in_restored(a)]
    for a, b in zip(edges, edges[1:]):
        offset = (rng.uniform(0, 3), rng.uniform(0, 3))
        mb.wall(flat, a, b, Z_BOTTOM, Z_BAND, "marble_pavonazzetto", windows, dx=0.5, uv_offset=offset)
    mb.to_object(COLLECTION)


def attic_plinth_mouldings():
    mb = BentBuilder("AtticPlinth")
    base = [(0, 0), (0.09, 0), (0.09, 0.16), *ogee((0.08, 0.16), (0.03, 0.25)), (0, 0.27)]
    fillet = [(0, 0), (0.02, 0), (0.02, 0.05), (0, 0.06)]
    entrance = R * math.asin((dims.ENTRANCE_HALF_WIDTH + 0.45) / R)
    apse = R * math.asin((dims.APSE_HALF_WIDTH + 0.45) / R)
    low, high = (arc_position(a) for a in dims.ATTIC_RESTORED_AZIMUTH_RANGE)
    turn = 2 * math.pi * R
    for x0, x1 in [(low, -entrance), (entrance, turn / 2 - apse), (turn / 2 + apse, high + turn)]:
        level_moulding(mb, base, x0, x1, Z_BOTTOM, "marble_white")
        level_moulding(mb, fillet, x0, x1, Z_PLINTH_TOP - 0.03, "marble_white")
    mb.to_object(COLLECTION)


def attic_cornice():
    profile = [
        (-0.03, Z_CORNICE), (0.05, Z_CORNICE), (0.05, 20.90), (0.08, 20.90), (0.08, 21.10),
        *ogee((0.085, 21.10), (0.13, 21.17), 4), (0.13, 21.31),
        *ovolo((0.25, 21.31), (0.33, 21.38)), (0.52, 21.385), (0.52, 21.365), (0.545, 21.365), (0.545, 21.52), (0.56, 21.525),
        *ogee((0.565, 21.54), (0.68, 21.65)), (0.69, 21.652), (0.69, 21.685), (-0.03, Z_TOP),
    ]
    band = [(0.0, Z_BAND - 0.07), (0.035, Z_BAND - 0.07), (0.035, Z_BAND - 0.02), (0.012, Z_BAND)]
    mb = kit.MeshBuilder("AtticCornice")
    segments = dims.COFFER_COLUMNS * 8
    for points, mat in [(profile, "marble_white"), (band, "marble_white"), ([(0.012, Z_BAND), (0.012, Z_CORNICE)], "porphyry_red")]:
        mb.lathe([(R - out, z) for out, z in points], mat, segments=segments, flip=True)
    mb.to_object(COLLECTION)
    attic_dentils()


def attic_dentils(sectors=16, per_sector=40):
    mb = BentBuilder("AtticDentils")
    pitch = 2 * math.pi * R / (sectors * per_sector)
    for k in range(per_sector):
        x = (k + 0.5 - per_sector / 2) * pitch
        mb.box(x - 0.066, x + 0.066, -0.235, -0.12, 21.18, 21.315, "marble_white", skip="YZ")
    place_around(mb.to_mesh(), [k * 360.0 / sectors for k in range(sectors)])


def place_around(mesh, azimuths):
    for azimuth in azimuths:
        kit.place(mesh, COLLECTION, (0, 0, 0), kit.facing(azimuth), name=f"{mesh.name}_{azimuth:05.1f}")


def window_opening(mb, hole, depth, reveal_mat):
    frame(mb, rect_outline(hole.x0, hole.x1, hole.z0, hole.z1), [(0, 0), (0, -depth)], reveal_mat)
    field(mb, hole.x0, hole.x1, hole.z0, hole.z1, -depth, "void_dark")


def bronze_grille(mb, hole, y):
    x_range, z_range = (hole.x0, hole.x1), (hole.z0, hole.z1)
    width, height = hole.x1 - hole.x0, hole.z1 - hole.z0
    edge_x = [hole.x0 + 0.045, hole.x1 - 0.045]
    edge_z = [hole.z0 + 0.045, hole.z1 - 0.045]
    bars(mb, edge_x, edge_z, 0.045, y - 0.05, y + 0.02, "bronze_patina", x_range, z_range)
    transoms = [hole.z0 + height * k / 4 for k in (1, 2, 3)]
    bars(mb, [(hole.x0 + hole.x1) / 2], transoms, 0.032, y - 0.035, y + 0.02, "bronze_patina", x_range, z_range)
    thin_x = [hole.x0 + width * k / 8 for k in (1, 2, 3, 5, 6, 7)]
    thin_z = [hole.z0 + height * k / 12 for k in range(1, 12) if k % 3]
    bars(mb, thin_x, thin_z, 0.011, y - 0.012, y + 0.02, "bronze_patina", x_range, z_range)


def pediment(mb, half_width, z, slope):
    level = [(0, 0), (0.05, 0), (0.05, 0.04), *ogee((0.06, 0.05), (0.13, 0.10), 4), (0.26, 0.105), (0.26, 0.17), *ogee((0.27, 0.18), (0.33, 0.235), 4), (0.33, 0.25), (0, 0.25)]
    raking = [(-0.03, 0), (0.09, 0), *ogee((0.10, 0.01), (0.15, 0.05), 4), (0.26, 0.055), (0.26, 0.115), *ogee((0.27, 0.12), (0.33, 0.175), 4), (0.33, 0.19), (-0.03, 0.19)]
    level_moulding(mb, level, -half_width, half_width, z, "marble_white")
    reach = half_width + 0.33
    raking_moulding(mb, reach, z + 0.25, slope, raking, "marble_white")
    gable_field(mb, reach, z + 0.25, slope, 0.03, "marble_white")
    gable_field(mb, reach * 0.62, z + 0.29, slope, 0.04, "marble_green")


def window_mesh():
    mb = BentBuilder("AtticWindow")
    w, z0, z1 = WINDOW.x1 + WINDOW_FRAME, WINDOW.z0 - WINDOW_FRAME, WINDOW.z1 + WINDOW_FRAME
    moulding = [(0, 0), (0, 0.11), (0.03, 0.125), (0.07, 0.125), *[(x, o) for o, x in ogee((0.12, 0.08), (0.085, 0.15), 4)], (0.16, 0.07), (0.30, 0.07), (0.30, 0.05), (0.42, 0.05), (0.42, 0.075), (0.45, 0.075), (WINDOW_FRAME, 0.055), (WINDOW_FRAME, 0)]
    frame(mb, rect_outline(-w, w, z0, z1), moulding, "marble_white")
    plate(mb, -w + 0.06, w - 0.06, z1 + 0.006, Z_PEDIMENT + 0.01, 0.03, "marble_green")
    pediment(mb, w + 0.03, Z_PEDIMENT, 0.35)
    window_opening(mb, WINDOW, WINDOW_DEPTH, "marble_white")
    bronze_grille(mb, WINDOW, 0.50)
    return mb.to_mesh()


def beading(mb, x0, x1, z0, z1, pitch, size, y0, y1, mat):
    for a, b, horizontal in [(x0, x1, True), (z0, z1, False)]:
        count = max(1, round((b - a) / pitch))
        for k in range(count):
            c = a + (k + 0.5) * (b - a) / count
            for edge in (z0, z1) if horizontal else (x0, x1):
                box = (c - size, c + size, y0, y1, edge - size, edge + size) if horizontal else (edge - size, edge + size, y0, y1, c - size, c + size)
                mb.box(*box, mat, skip="Y")


def framed_field(mb, x0, x1, z0, z1, width, out, mat, recess=0.012):
    moulding = [(0, 0), (0, out * 0.75), (width * 0.15, out), (width * 0.45, out), (width * 0.6, out * 0.65), (width * 0.85, out * 0.55), (width, recess)]
    frame(mb, rect_outline(x0, x1, z0, z1), moulding, "marble_white")
    field(mb, x0 + width, x1 - width, z0 + width, z1 - width, recess, mat)


def ornament(mb, x0, x1, z0, z1, out, mat, repeat):
    """Texture height fills the strip; one repeat spans the given metres along x."""
    size = kit.SIZE_M.get(mat, 1.0)
    xs = split(x0, x1, 0.5)
    points = [[(x, -out, z) for x in xs] for z in (z0, z1)]
    mb.grid(points, (xs - x0) * size / repeat, [0, size], mat)


def frieze_panel(mb, x0, x1):
    z0, z1 = FRIEZE_PANEL_Z
    plate(mb, x0, x1, z0, z1, 0.015, "marble_green")
    a, b, c, d = x0 + 0.10, x1 - 0.10, z0 + 0.10, z1 - 0.10
    frame(mb, rect_outline(a, b, c, d), [(0, 0.015), (0, 0.045), (0.035, 0.05), (0.06, 0.03)], "marble_white")
    if x1 - x0 > 1.5:
        ornament(mb, a + 0.06, b - 0.06, c + 0.06, d - 0.06, 0.03, "relief_garland", d - c - 0.12)
    else:
        field(mb, a + 0.06, b - 0.06, c + 0.06, d - 0.06, 0.03, "marble_giallo")


def string_course(mb, x0, x1):
    profile = [(0, 0), (0.03, 0), (0.03, 0.05), *ogee((0.035, 0.05), (0.08, 0.11), 4), (0.08, 0.14), (0, 0.145)]
    level_moulding(mb, profile, x0, x1, STRING_Z, "marble_white")


def panel_mesh():
    mb = BentBuilder("AtticPanel")
    w, (z0, z1) = PANEL_HALF_WIDTH, PANEL_Z
    plate(mb, -w, w, z0, z1, 0.015, "marble_pavonazzetto", (0.7, 0.3))
    a, c, d = w - 0.14, z0 + 0.14, z1 - 0.14
    moulding = [(0, 0.015), (0, 0.08), (0.02, 0.10), (0.06, 0.105), *[(x, o) for o, x in ogee((0.10, 0.07), (0.06, 0.13), 4)], (0.135, 0.045), (0.215, 0.045), (0.215, 0.075), (0.245, 0.08), (0.27, 0.06), (0.30, 0.03)]
    frame(mb, rect_outline(-a, a, c, d), moulding, "marble_white")
    beading(mb, -a + 0.175, a - 0.175, c + 0.175, d - 0.175, 0.10, 0.024, -0.072, -0.04, "marble_white")
    ornament(mb, -a + 0.30, a - 0.30, c + 0.30, d - 0.30, 0.03, "panel_attic", 2 * a - 0.60)
    string_course(mb, -w, w)
    frieze_panel(mb, -w, w)
    return mb.to_mesh()


def archivolt(mb, radius, width, segments=64):
    k = width / 0.85
    profile = [(0, 0), (0, 0.16), (0.20 * k, 0.16), (0.20 * k, 0.19), (0.42 * k, 0.19), (0.42 * k, 0.22), (0.60 * k, 0.22), (0.61 * k, 0.24)]
    profile += [(t * k, o) for o, t in ogee((0.245, 0.62), (0.33, 0.75))] + [(0.76 * k, 0.345), (0.82 * k, 0.345), (0.85 * k, 0.32), (0.85 * k, 0)]
    angles = np.linspace(math.pi, 0, segments + 1)

    def point(t, out, angle):
        rho = radius + t
        return R * math.asin(rho * math.cos(angle) / (R - out)), -out, dims.Z_ARCH_SPRINGING + rho * math.sin(angle)

    points = [[point(t, out, a) for a in angles] for t, out in profile]
    mb.grid(points, (math.pi - angles) * (radius + width / 2), running_length(profile), "marble_white")


def keystone(mb, z0, z1):
    height = z1 - z0
    side = [(0.0, 0.0), (0.36, 0.0), (0.42, 0.06), (0.42, 0.16), (0.34, 0.24), (0.27, 0.34), (0.26, 0.5), (0.31, 0.64), (0.40, 0.72), (0.46, 0.80), (0.46, 0.9), (0.40, 1.0), (0.0, 1.0)]
    side = [(out, z0 + up * height) for out, up in side]
    for x0, x1, inset in [(-0.20, 0.20, 0.03), (-0.31, -0.20, 0.0), (0.20, 0.31, 0.0)]:
        section = [(max(out - inset, 0), z) for out, z in side]
        mb.grid([[(x, -out, z) for x in (x0, x1)] for out, z in section], [x0, x1], running_length(section), "marble_white")
        mb.polygon([(x0, -out, z) for out, z in section], "marble_white")
        mb.polygon([(x1, -out, z) for out, z in section], "marble_white", flip=True)


def cartouche(mb):
    z0, z1 = FRIEZE_PANEL_Z
    zc = (z0 + z1) / 2
    framed_field(mb, -0.48, 0.48, z0 - 0.04, z1 + 0.04, 0.10, 0.09, "marble_giallo")
    ring = [(0, 0.012), (0, 0.07), (0.03, 0.10), (0.06, 0.07)]
    frame(mb, circle_outline(0, zc, 0.25), ring, "marble_white")
    dome = [(0.06 + 0.19 * t, 0.05 + 0.05 * math.sin(math.pi / 2 * t)) for t in np.linspace(0, 0.98, 5)]
    frame(mb, circle_outline(0, zc, 0.25), dome, "marble_white")


def narrow_panel(mb, x0, x1):
    z0, z1 = PANEL_Z
    plate(mb, x0, x1, z0, z1, 0.015, "marble_pavonazzetto", (1.3, 0.8))
    moulding = [(0, 0.015), (0, 0.06), (0.02, 0.075), (0.06, 0.075), (0.09, 0.045), (0.13, 0.04), (0.14, 0.028)]
    frame(mb, rect_outline(x0 + 0.08, x1 - 0.08, z0 + 0.08, z1 - 0.08), moulding, "marble_white")
    field(mb, x0 + 0.22, x1 - 0.22, z0 + 0.22, z1 - 0.22, 0.028, "marble_green")
    string_course(mb, x0, x1)
    frieze_panel(mb, x0, x1)


def spandrel(mb, side, arc_r):
    outline = spandrel_outline(side, arc_r, 0.50, 5.30, PANEL_Z[0], PANEL_Z[1])
    frame(mb, outline, [(0, 0), (0, 0.03), (0.05, 0.035), (0.06, 0.02)], "marble_white")
    frame(mb, outline, [(0.06, 0.018), (0.20, 0.018)], "marble_green")
    frame(mb, outline, [(0.20, 0.02), (0.21, 0.035), (0.25, 0.03), (0.25, 0)], "marble_white")


def arch_surround(name, azimuth, radius, width):
    mb = BentBuilder(name)
    archivolt(mb, radius, width)
    crown = dims.Z_ARCH_SPRINGING + radius
    keystone(mb, crown + 0.02, STRING_Z + 0.02)
    string_course(mb, -5.30, 5.30)
    cartouche(mb)
    for side in (-1, 1):
        spandrel(mb, side, radius + width + 0.14)
        narrow_panel(mb, *sorted((side * 5.52, side * 6.50)))
        frieze_panel(mb, *sorted((side * 0.62, side * 5.30)))
    place_around(mb.to_mesh(), [azimuth])


def lattice_grille(mb, hole, y, pitch=0.22):
    mat = "marble_white"
    x_range, z_range = (hole.x0, hole.x1), (hole.z0, hole.z1)
    width, height = hole.x1 - hole.x0, hole.z1 - hole.z0
    bars(mb, [hole.x0 + 0.05, hole.x1 - 0.05], [hole.z0 + 0.05, hole.z1 - 0.05], 0.05, y - 0.06, y + 0.02, mat, x_range, z_range)
    bars(mb, [hole.x0 + width * k / 3 for k in (1, 2)], [hole.z0 + height * k / 3 for k in (1, 2)], 0.035, y - 0.045, y + 0.02, mat, x_range, z_range)
    for sign in (-1, 1):
        for c in np.arange(-height, width, pitch):
            diagonal_bar(mb, hole, c, sign, 0.016, y - 0.015 - 0.005 * sign, mat)


def diagonal_bar(mb, hole, c, sign, half, y, mat):
    width, height = hole.x1 - hole.x0, hole.z1 - hole.z0
    t0, t1 = max(0.0, -c), min(height, width - c)
    if t1 - t0 < 0.05:
        return
    ends = [(c + t, hole.z0 + t) for t in (t0, t1)]
    if sign < 0:
        ends = [(width - x, z) for x, z in reversed(ends)]
    (xa, za), (xb, zb) = [(hole.x0 + x, z) for x, z in ends]
    along = Vector((xb - xa, 0, zb - za)).normalized()
    normal = Vector((-along.z, 0, along.x)) * half
    a, b, back = Vector((xa, y, za)), Vector((xb, y, zb)), Vector((0, 0.03, 0))
    length = (b - a).length
    mb.face([a - normal, b - normal, b + normal, a + normal], [(0, 0), (length, 0), (length, 2 * half), (0, 2 * half)], mat)
    mb.face([a - normal + back, b - normal + back, b - normal, a - normal], [(0, 0), (length, 0), (length, 0.03), (0, 0.03)], mat)
    mb.face([a + normal, b + normal, b + normal + back, a + normal + back], [(0, 0), (length, 0), (length, 0.03), (0, 0.03)], mat)


def roundel_panel(mb, x0, x1, z0, z1, ground, stone):
    framed_field(mb, x0, x1, z0, z1, 0.08, 0.04, ground)
    xc, zc, radius = (x0 + x1) / 2, (z0 + z1) / 2, min(x1 - x0, z1 - z0) / 2 - 0.13
    frame(mb, circle_outline(xc, zc, radius), [(0, 0.012), (0, 0.035), (0.03, 0.04), (0.06, 0.022)], "marble_white")
    disc(mb, xc, zc, radius - 0.06, 0.022, stone)


def inlaid_panel(mb, x0, x1, z0, z1, margin, stone):
    framed_field(mb, x0, x1, z0, z1, 0.08, 0.04, margin)
    plate(mb, x0 + 0.15, x1 - 0.15, z0 + 0.15, z1 - 0.15, 0.02, stone)


def restored_window_mesh():
    mb = BentBuilder("AtticRestoredWindow")
    f = RESTORED_WINDOW_FRAME
    w, z0, z1 = RESTORED_WINDOW.x1 + f, RESTORED_WINDOW.z0 - f, RESTORED_WINDOW.z1 + f
    moulding = [(0, 0), (0, 0.09), (0.03, 0.10), (0.07, 0.10), (0.10, 0.06), (0.19, 0.06), (0.19, 0.045), (f, 0.045), (f, 0)]
    frame(mb, rect_outline(-w, w, z0, z1), moulding, "marble_white")
    cornice = [(0, 0), (0.05, 0), (0.05, 0.07), *ogee((0.06, 0.08), (0.12, 0.15), 4), (0.17, 0.155), (0.17, 0.22), *ogee((0.18, 0.23), (0.22, 0.28), 4), (0.22, 0.30), (0, 0.30)]
    level_moulding(mb, cornice, -w + 0.12, w - 0.12, z1, "marble_white")
    inlaid_panel(mb, -1.19, -0.63, 18.42, 19.70, "marble_giallo", "porphyry_red")
    roundel_panel(mb, -0.58, 0.58, 18.42, 19.70, "marble_giallo", "porphyry_red")
    inlaid_panel(mb, 0.63, 1.19, 18.42, 19.70, "marble_giallo", "porphyry_red")
    window_opening(mb, RESTORED_WINDOW, WINDOW_DEPTH, "marble_white")
    lattice_grille(mb, RESTORED_WINDOW, 0.35)
    return mb.to_mesh()


def restored_bay(mb, xc, half, middle):
    x0, x1 = xc - half, xc + half
    if middle:
        roundel_panel(mb, x0, x1, 15.06, 16.10, "marble_giallo", "porphyry_red")
        inlaid_panel(mb, x0, x1, 16.22, 18.60, "marble_giallo", "marble_green")
        roundel_panel(mb, x0, x1, 18.72, 19.76, "marble_giallo", "porphyry_red")
    else:
        inlaid_panel(mb, x0, x1, 15.06, 15.90, "marble_giallo", "marble_green")
        inlaid_panel(mb, x0, x1, 16.02, 18.76, "marble_giallo", "porphyry_red")
        inlaid_panel(mb, x0, x1, 18.88, 19.76, "marble_giallo", "marble_green")


def restored_attic():
    mb = BentBuilder("AtticRestored")
    right, left = (arc_position(a) for a in dims.ATTIC_RESTORED_AZIMUTH_RANGE)
    parapet = [(0, 0), (0.14, 0), (0.14, 0.22), *ogee((0.13, 0.22), (0.08, 0.32), 4), (0.08, 1.74), *ogee((0.09, 1.76), (0.15, 1.85), 4), (0.16, 1.86), (0.16, 1.98), (0, 2.0)]
    level_moulding(mb, parapet, left + 0.17, right - 0.17, Z_BOTTOM, "marble_white")
    crown = [(0, 0), (0.09, 0), (0.09, 0.12), (0.11, 0.12), (0.11, 0.25), *ogee((0.12, 0.26), (0.18, 0.35), 4), (0.18, 0.40), (0, 0.41)]
    level_moulding(mb, crown, left + 0.19, right - 0.19, Z_RESTORED_TOP, "marble_white")
    for x0, x1 in [(left + 0.005, left + 0.14), (right - 0.14, right - 0.005)]:
        plate(mb, x0, x1, Z_RESTORED_BASE + 0.01, Z_RESTORED_TOP - 0.005, 0.05, "marble_white")
    windows = sorted(arc_position(a) for a in dims.ATTIC_WINDOW_AZIMUTHS if in_restored(a))
    bay = (windows[1] - windows[0] - RESTORED_WINDOW_BAY - 4 * RESTORED_PILASTER) / 3
    pilasters = [windows[0] - (RESTORED_WINDOW_BAY + RESTORED_PILASTER) / 2, windows[1] + (RESTORED_WINDOW_BAY + RESTORED_PILASTER) / 2]
    x = windows[0] + RESTORED_WINDOW_BAY / 2
    for k in range(3):
        pilasters.append(x + RESTORED_PILASTER / 2)
        restored_bay(mb, x + RESTORED_PILASTER + bay / 2, bay / 2 - 0.12, k == 1)
        x += RESTORED_PILASTER + bay
    pilasters.append(x + RESTORED_PILASTER / 2)
    mb.to_object(COLLECTION)
    place_around(restored_window_mesh(), [a for a in dims.ATTIC_WINDOW_AZIMUTHS if in_restored(a)])
    restored_pilasters(pilasters)


def restored_pilasters(positions):
    mesh = orders.pilaster_mesh(Z_RESTORED_TOP - Z_RESTORED_BASE, RESTORED_PILASTER, 0.07, "porphyry_red", "marble_white", flutes=0)
    for index, x in enumerate(positions):
        azimuth = -math.degrees(x / R)
        kit.place(mesh, COLLECTION, kit.polar(R + 0.004, azimuth, Z_RESTORED_BASE), kit.facing(azimuth + 180), name=f"AtticPilaster_{index}")


def dome_point(azimuth, elevation, depth=0.0):
    e = math.radians(elevation)
    return kit.polar((R + depth) * math.cos(e), azimuth, dims.Z_SPRINGING + (R + depth) * math.sin(e))


def band_radius(low, high, mat="dome_concrete"):
    size = kit.SIZE_M.get(mat, 1.0)
    length = 2 * math.pi * R * math.cos(math.radians((low + high) / 2))
    return max(round(length / size), 1) * size / (2 * math.pi)


def dome_patch(mb, azimuths, elevations, u_radius):
    points = [[dome_point(a, e) for a in azimuths] for e in elevations]
    mb.grid(points, np.radians(azimuths) * u_radius, np.radians(elevations) * R, "dome_concrete", flip=True)


def rib_azimuths(k):
    return np.linspace(k * GORE + COFFER_HALF, (k + 1) * GORE - COFFER_HALF, 3)


def ring_azimuths():
    ring = []
    for k in range(dims.COFFER_COLUMNS):
        ring += [*np.linspace(k * GORE - COFFER_HALF, k * GORE + COFFER_HALF, COFFER_COLUMNS_SPLIT + 1), rib_azimuths(k)[1]]
    return np.array([*ring, 360.0 - COFFER_HALF])


def coffer_elevations(low, high):
    return np.linspace(low, high, COFFER_ROWS_SPLIT + 1)


def dome_lattice():
    mb = kit.MeshBuilder("DomeRibs")
    ring = ring_azimuths()
    previous = 0.0
    for low, high in dims.COFFER_ROWS_ELEVATION_DEG:
        u_radius = band_radius(previous, high)
        dome_patch(mb, ring, split(previous, low, 2.6), u_radius)
        for k in range(dims.COFFER_COLUMNS):
            dome_patch(mb, rib_azimuths(k), coffer_elevations(low, high), u_radius)
        previous = high
    for low, high in zip([previous, 62.0, 68.0, 73.5], [62.0, 68.0, 73.5, OCULUS_ELEVATION]):
        dome_patch(mb, ring, split(low, high, 2.0), band_radius(low, high))
    oculus_cylinder(mb, ring)
    mb.to_object(COLLECTION)


def oculus_cylinder(mb, ring):
    zs = [dome_point(0, OCULUS_ELEVATION).z, dims.Z_OCULUS_RIM]
    points = [[kit.polar(dims.OCULUS_R, a, z) for a in ring] for z in zs]
    mb.grid(points, np.radians(ring) * band_radius(OCULUS_ELEVATION, OCULUS_ELEVATION), [0, zs[1] - zs[0]], "dome_concrete", flip=True)


def seen_from_floor(elevation):
    e = math.radians(elevation)
    return math.atan2(EYE_BELOW_SPRINGING + R * math.sin(e), R * math.cos(e))


def elevation_on_sight_line(angle, depth):
    return math.degrees(angle - math.asin(EYE_BELOW_SPRINGING * math.cos(angle) / (R + depth)))


def coffer_rings(row):
    """Nested (half width, low, high, depth) from the opening to the panel, with insets as seen from the centre of the floor."""
    low, high = dims.COFFER_ROWS_ELEVATION_DEG[row]
    seen_low, seen_high = seen_from_floor(low), seen_from_floor(high)
    span, steps = seen_high - seen_low, COFFER_STEPS[row]
    rings = [(COFFER_HALF, low, high, 0.0)]
    for k in range(1, 2 * steps):
        risers, ledges = (k + 1) // 2, k // 2
        depth = dims.COFFER_ROWS_DEPTH[row] * risers / steps
        side, bottom, top = (
            total * (share * risers / steps + (1 - share) * ledges / (steps - 1)) for total, share in (COFFER_SIDE, COFFER_BOTTOM, COFFER_TOP)
        )
        rings.append((
            COFFER_HALF * (1 - 2 * side),
            elevation_on_sight_line(seen_low + bottom * span, depth),
            elevation_on_sight_line(seen_high - top * span, depth),
            depth,
        ))
    return rings


def coffer_perimeter(ring):
    half, low, high, _ = ring
    azimuths = np.linspace(half, -half, COFFER_COLUMNS_SPLIT + 1)
    elevations = coffer_elevations(low, high)
    bottom = [(a, low) for a in azimuths[:-1]]
    right = [(-half, e) for e in elevations[:-1]]
    top = [(a, high) for a in azimuths[:0:-1]]
    left = [(half, e) for e in elevations[:0:-1]]
    return bottom + right + top + left


def coffer_mesh(row, variant):
    low, high = dims.COFFER_ROWS_ELEVATION_DEG[row]
    rng = random.Random(100 * row + variant)
    shift = Vector((rng.uniform(0, 4), rng.uniform(0, 4)))
    u_radius = R * math.cos(math.radians((low + high) / 2))
    mb = kit.MeshBuilder(f"Coffer_{row + 1}{'abcdefgh'[variant]}")

    def flat(azimuth, elevation):
        return shift + Vector((-math.radians(azimuth) * u_radius, math.radians(elevation) * R))

    rings = coffer_rings(row)
    for near, far in zip(rings, rings[1:]):
        coffer_step(mb, coffer_perimeter(near), coffer_perimeter(far), near[3], far[3], flat)
    half, inner_low, inner_high, depth = rings[-1]
    azimuths, elevations = np.linspace(half, -half, COFFER_COLUMNS_SPLIT + 1), coffer_elevations(inner_low, inner_high)
    points = [[dome_point(a, e, depth) for a in azimuths] for e in elevations]
    mb.grid(points, [flat(a, 0).x for a in azimuths], [flat(0, e).y for e in elevations], "dome_concrete")
    return mb.to_mesh()


def coffer_step(mb, outer, inner, near, far, flat):
    for i, j in zip(range(len(outer)), [*range(1, len(outer)), 0]):
        a, b = flat(*outer[i]), flat(*outer[j])
        inward = (b - a).orthogonal().normalized()
        width = (flat(*inner[i]) - a).dot(inward)
        stretch = inward * (math.hypot(width, far - near) - width)
        points = [dome_point(*outer[i], near), dome_point(*outer[j], near), dome_point(*inner[j], far), dome_point(*inner[i], far)]
        mb.face(points, [a, b, flat(*inner[j]) + stretch, flat(*inner[i]) + stretch], "dome_concrete")


def coffers():
    rng = random.Random(5)
    for row in range(len(dims.COFFER_ROWS_ELEVATION_DEG)):
        variants = [coffer_mesh(row, v) for v in range(COFFER_VARIANTS)]
        last = -1
        for k in range(dims.COFFER_COLUMNS):
            last = rng.choice([v for v in range(COFFER_VARIANTS) if v != last])
            azimuth = dims.COFFER_FIRST_AZIMUTH + k * GORE
            kit.place(variants[last], COLLECTION, (0, 0, 0), kit.facing(azimuth), name=f"Coffer_{row + 1}_{k:02d}")


def oculus_profile():
    pouces = [
        (-0.5, 0), (1.25, 0), (1.25, 6), (1.75, 6.2), (1.75, 6.8), (1.4, 7),
        *ogee((1.5, 7), (4.75, 11)), (5.2, 11.1), (5.2, 12),
        *ovolo((5.4, 12), (8.5, 18)), (9.5, 18.1), (9.5, 18.8), (13.0, 18.8), (13.0, 18.2), (13.4, 18.2),
        *ogee((13.5, 18.9), (17.6, 22.7)), (18.5, 22.8), (18.5, 24.5), (12.0, 25.6), (12.0, 29.4), (18.75, 30.0), (18.75, 30.5), (-0.5, 30.5),
    ]
    base = dims.Z_OCULUS_RIM - 30.5 * POUCE
    return [(out * POUCE, base + up * POUCE) for out, up in pouces]


def oculus_ring():
    mb = kit.MeshBuilder("OculusCornice")
    mb.lathe([(dims.OCULUS_R - out, z) for out, z in oculus_profile()], "bronze_patina", segments=160, flip=True)
    mb.to_object(COLLECTION)
    sectors = 20
    place_around(oculus_ornament_mesh(sectors), [k * 360.0 / sectors for k in range(sectors)])
    place_around(oculus_strap_mesh(), [(k + 0.5) * 360.0 / sectors for k in range(sectors)])


def ellipsoid(mb, centre, radii, mat, columns=8, rows=6):
    lats, lons = np.linspace(-math.pi / 2, math.pi / 2, rows + 1), np.linspace(-math.pi, 0, columns + 1)
    c, r = Vector(centre), radii
    points = [[c + Vector((r[0] * math.cos(a) * math.cos(b), r[1] * math.cos(a) * math.sin(b), r[2] * math.sin(a))) for b in lons] for a in lats]
    mb.grid(points, lons * r[0], lats * r[2], mat)


def oculus_ornament_mesh(sectors, eggs=5):
    mb = BentBuilder("OculusOrnament", dims.OCULUS_R)
    base = dims.Z_OCULUS_RIM - 30.5 * POUCE
    pitch = 2 * math.pi * dims.OCULUS_R / (sectors * eggs)
    for k in range(eggs):
        x = (k + 0.5 - eggs / 2) * pitch
        ellipsoid(mb, (x, -6.9 * POUCE, base + 15.2 * POUCE), (0.075, 2.4 * POUCE, 2.7 * POUCE), "bronze_patina")
        ellipsoid(mb, (x + pitch / 2, -7.0 * POUCE, base + 15.0 * POUCE), (0.018, 1.7 * POUCE, 2.8 * POUCE), "bronze_patina", 4, 4)
        for t in range(3):
            xt = x + (t - 1) * pitch / 3
            ellipsoid(mb, (xt, -3.0 * POUCE, base + 8.8 * POUCE), (0.030, 1.5 * POUCE, 1.9 * POUCE), "bronze_patina", 4, 4)
    return mb.to_mesh()


def oculus_strap_mesh():
    mb = BentBuilder("OculusStrap", dims.OCULUS_R)
    top = dims.Z_OCULUS_RIM - 30.5 * POUCE
    bottom = dims.Z_OCULUS_INNER + 0.02
    mb.box(-0.045, 0.045, -0.016, 0, bottom, top + 0.02, "bronze_patina", skip="YZ")
    for t in (0.12, 0.5, 0.88):
        z = bottom + (top - bottom) * t
        ellipsoid(mb, (0, -0.014, z), (0.022, 0.022, 0.022), "bronze_patina", 6, 4)
        for side in (-1, 1):
            path = [(side * 0.04, -0.012, z), (side * 0.065, -0.03, z + 0.01), (side * 0.085, -0.045, z + 0.06), (side * 0.10, -0.06, z + 0.13)]
            hook(mb, path, 0.011)
    return mb.to_mesh()


def hook(mb, path, half):
    for a, b in zip(path, path[1:]):
        direction = (Vector(b) - Vector(a)).normalized()
        side = direction.cross(Vector((0, -1, 0))).normalized() * half
        front = side.cross(direction).normalized() * half
        corners = [-side - front, -side + front, side + front, side - front]
        ring_a, ring_b = ([Vector(p) + c for c in corners + corners[:1]] for p in (a, b))
        us = [0, 2 * half, 4 * half, 6 * half, 8 * half]
        mb.grid([ring_a, ring_b], us, [0, math.dist(a, b)], "bronze_patina")


def build():
    attic_ground()
    attic_plinth_mouldings()
    attic_cornice()
    place_around(window_mesh(), plain_window_azimuths())
    place_around(panel_mesh(), panel_azimuths())
    arch_surround("EntranceArch", dims.ENTRANCE_AZIMUTH, dims.ENTRANCE_HALF_WIDTH, 0.75)
    arch_surround("ApseArch", dims.APSE_AZIMUTH, dims.APSE_HALF_WIDTH, 0.85)
    restored_attic()
    dome_lattice()
    coffers()
    oculus_ring()
