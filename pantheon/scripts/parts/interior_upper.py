"""Attic storey, coffered dome and oculus ring of the rotunda interior.

Wall parts are authored on a flat wall (x to the right, z up, -y toward the room) and bent onto their cylinder on export.
Heights and widths come from ref/interior/shell.json and from the photographs unwrapped onto the wall.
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

GROUND, DARK, GREEN, GREEN_GREY, WHITE = "attic_scagliola", "marble_breccia_violet", "marble_green", "marble_green_grey", "marble_white"
GREY_VEINED, DARK_GREY, PALE, YELLOW, BRECCIA, PORPHYRY = "marble_grey_veined", "marble_bigio", "marble_pavonazzetto_shaft", "marble_giallo", "marble_breccia_violet", "porphyry_plain"
CAPITAL, CORNICE, CONCRETE, BRONZE, IRON, WOOD, GLASS, VOID = "marble_giallo_dark", "marble_cornice", "dome_concrete", "bronze_patina", "iron_dark", "wood_beam", "glass_leaded", "void_dark"

Z_BOTTOM = dims.Z_INNER_CORNICE_TOP
Z_DARK_BAND = 13.85
Z_ARCHITRAVE = 20.58
Z_FRIEZE = 20.78
Z_CORNICE = 21.13

GLAZED_WINDOWS = [45.0, 315.0]
OPEN_WINDOWS = [225.0, 270.0]
WINDOW = kit.Rect(-1.015, 1.015, 14.70, 18.60)
WINDOW_FRAME = 0.46
WINDOW_SLAB_DEPTH = 0.65
ATTIC_WALL_DEPTH = 1.065
PEDIMENT_Z = 19.40
PEDIMENT_SLOPE = 0.46

PANEL_HALF_WIDTH = 2.07
PANEL_Z = (14.30, 19.35)
PANEL_FRAME_WIDTH = 0.51
STRING_Z = 19.35
FRIEZE_PANEL_Z = (19.66, 20.38)

ARCHIVOLT_WIDTH = 0.68
SPANDREL_GAP = 0.41
SPANDREL_X = 5.01
SPANDREL_TOP = 18.83
ARCH_BAY = 5.37
SIDE_STRIP = (5.38, 6.38)

RESTORED_CENTRE = 123.75
RESTORED_WINDOW = kit.Rect(-1.02, 1.02, 15.26, 18.45)
RESTORED_WINDOW_FRAME = 0.40
RESTORED_PILASTER = 0.46
RESTORED_SLAB_DEPTH = 0.45
Z_PARAPET = 15.45
Z_RESTORED_BASE = 15.75
Z_RESTORED_TOP = 20.50

GORE = 360.0 / dims.COFFER_COLUMNS
COFFER_HALVES = [GORE * ratio / 2 for ratio in dims.COFFER_ROWS_WIDTH_RATIO]
COFFER_STEPS = [4, 4, 4, 4, 3]
COFFER_COLUMNS_SPLIT = 6
COFFER_ROWS_SPLIT = 5
COFFER_SIDE = [0.250, 0.262, 0.275, 0.290, 0.232]
COFFER_BOTTOM = [0.345, 0.335, 0.280, 0.293, 0.257]
COFFER_TOP = [0.250, 0.267, 0.276, 0.282, 0.220]
COFFER_LEDGES = [(0, 0.34, 0.67, 1), (0, 0.34, 0.67, 1), (0, 0.40, 0.75, 1), (0, 0.43, 0.80, 1), (0, 0.57, 1)]
COFFER_RISER_SHARE = (0.12, 0.02, 0.88)
COFFER_VARIANTS = 4
EYE_BELOW_SPRINGING = dims.Z_SPRINGING - 1.70
OCULUS_ELEVATION = math.degrees(math.acos(dims.OCULUS_R / R))
HATCH_COLUMN = 26
HATCH_HALF_WIDTH = 0.34
HATCH_TOP = 2.95
HATCH_DEPTH = 0.80

POUCE = 0.02707 * 0.8


class BentBuilder(kit.MeshBuilder):
    """parallel keeps the width of every depth equal, as for the jambs of a window; otherwise depth runs along the radius."""

    def __init__(self, name, radius=R, parallel=False):
        super().__init__(name)
        self.radius, self.parallel = radius, parallel

    def to_mesh(self, smooth_angle=30.0, weld=1e-4):
        self.verts = [tuple(kit.polar(self.radius + y, -math.degrees(x / (self.radius + y * self.parallel)), z)) for x, y, z in self.verts]
        return super().to_mesh(smooth_angle, weld)


class ArchOnCylinder:
    def __init__(self, centre, radius, springing, segments=48):
        self.centre, self.radius, self.springing, self.segments = centre, radius, springing, segments
        half = R * math.asin(radius / R)
        self.x0, self.x1 = centre - half, centre + half

    def breaks(self):
        chords = [self.radius * math.cos(math.pi * i / self.segments) for i in range(self.segments + 1)]
        band_chord = math.sqrt(self.radius**2 - (Z_DARK_BAND - self.springing) ** 2)
        return [self.centre + R * math.asin(x / R) for x in [*chords, band_chord, -band_chord]]

    def span(self, s):
        x = R * math.sin((s - self.centre) / R)
        return Z_BOTTOM, self.springing + math.sqrt(max(self.radius**2 - x**2, 0.0))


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


def spandrel_outline(side, arc_r, springing, segments=24):
    """Field between an arch, a vertical outer edge and a level top edge; side is +1 for the right half."""

    def outline(inset):
        r, outer, high = arc_r + inset, SPANDREL_X - inset, SPANDREL_TOP - inset
        crown = math.degrees(math.asin((high - springing) / r))
        arc = kit.arc_points(0, springing, r, crown, math.degrees(math.acos(outer / r)), segments)
        top = [(x, high) for x in np.linspace(outer, arc[0][0], 9)[:-1]]
        points = top + arc[:-1] + [(outer, z) for z in np.linspace(arc[-1][1], high, 7)[:-1]]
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


def turned_field(mb, x0, x1, z0, z1, out, mat, degrees, shift):
    """Field whose stone is turned, so that veins along U climb to the right at the given angle."""
    c, s = math.cos(math.radians(degrees)), math.sin(math.radians(degrees))
    xs, zs = split(x0, x1, 0.5), np.array([z0, z1])
    us = [[c * x + s * z + shift for x in xs] for z in zs]
    vs = [[c * z - s * x + shift for x in xs] for z in zs]
    mb.grid([[(x, -out, z) for x in xs] for z in zs], us, vs, mat)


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


class Strip:
    """Straight carved moulding: s runs along it, u across it from the low to the high edge, o away from its sloping bed."""

    def __init__(self, start, end, height, outs):
        self.start, self.height, self.outs = Vector(start), height, outs
        run = Vector(end) - self.start
        self.length = run.length
        self.along = run.normalized()
        self.up = Vector((-self.along.y, self.along.x))

    def point(self, s, u, o):
        x, z = self.start + self.along * s + self.up * u
        low, high = self.outs
        return x, -(low + (high - low) * u / self.height + o), z

    def grid(self, mb, nodes, mat):
        points = [[self.point(*node) for node in row] for row in nodes]
        us, vs = ([[node[i] for node in row] for row in nodes] for i in (0, 1))
        mb.grid(points, us, vs, mat)


def egg(mb, strip, s, pitch, depth, mat, width=0.32, reach=0.47, columns=4, rows=4):
    lats, lons = np.linspace(-math.pi / 2, math.pi / 2, rows + 1), np.linspace(-math.pi / 2, math.pi / 2, columns + 1)
    middle = strip.height / 2
    nodes = [
        [(s + width * pitch * math.cos(a) * math.sin(b), middle * (1 + 2 * reach * math.sin(a)), depth * math.cos(a) * math.cos(b)) for b in lons]
        for a in lats
    ]
    strip.grid(mb, nodes, mat)


def bead(mb, strip, s, pitch, depth, mat):
    egg(mb, strip, s, pitch, depth, mat, width=0.42, columns=2, rows=2)


def husk(mb, strip, s, pitch, depth, mat, segments=6):
    angles = np.linspace(math.pi, 2 * math.pi, segments + 1)
    middle, reach = 0.62 * strip.height, 0.60 * strip.height
    nodes = [
        [(s + k * 0.49 * pitch * math.cos(a), middle + k * reach * math.sin(a), o * depth) for a in angles]
        for k, o in ((1.0, 0.0), (0.87, 0.85), (0.76, 0.0))
    ]
    strip.grid(mb, nodes, mat)


def dart(mb, strip, s, half, depth, mat):
    tip, top = 0.06 * strip.height, 0.94 * strip.height
    strip.grid(mb, [[(s, tip, 0.2 * depth)] * 3, [(s - half, top, 0), (s, top, depth), (s + half, top, 0)]], mat)


def egg_and_dart(mb, strip, s, pitch, depth, mat):
    egg(mb, strip, s, pitch, depth, mat)
    husk(mb, strip, s, pitch, 0.8 * depth, mat)
    dart(mb, strip, s + pitch / 2, 0.07 * pitch, 0.7 * depth, mat)


def leaf_and_dart(mb, strip, s, pitch, depth, mat):
    husk(mb, strip, s, pitch, depth, mat, segments=4)
    dart(mb, strip, s, 0.20 * pitch, 0.8 * depth, mat)


def carve(mb, strip, unit, pitch, depth, mat):
    count = max(1, round(strip.length / pitch))
    step = strip.length / count
    for k in range(count):
        unit(mb, strip, (k + 0.5) * step, step, depth, mat)


def rect_strips(x0, x1, z0, z1, inset, height, outs):
    """Four strips just inside a rectangle, low edge outward, stopped before the mitres."""
    a, b, c, d = x0 + inset, x1 - inset, z0 + inset, z1 - inset
    corners = [((a + height, c), (b - height, c)), ((b, c + height), (b, d - height)), ((b - height, d), (a + height, d)), ((a, d - height), (a, c + height))]
    return [Strip(start, end, height, outs) for start, end in corners]


def polyline_strips(points, height, outs):
    return [Strip(p, q, height, outs) for p, q in zip(points, points[1:]) if math.dist(p, q) > 1e-3]


def leaflet(mb, x, z, out, angle, length, width, lift, mat):
    """Rounded leaf of six facets, fixed at its foot and lifted off the ground toward the tip."""
    along, across = Vector((math.cos(angle), math.sin(angle))), Vector((-math.sin(angle), math.cos(angle)))
    foot = Vector((x, z))
    outline = [(0.0, 0.0, 0.0), (0.30, -0.50, 0.25), (0.72, -0.40, 0.65), (1.0, 0.0, 0.9), (0.72, 0.40, 0.65), (0.30, 0.50, 0.25)]
    nodes = [(foot + along * a * length + across * b * width, o * lift) for a, b, o in outline]
    ridge = (foot + along * 0.55 * length, lift)
    for a, b in zip(nodes, nodes[1:] + nodes[:1]):
        mb.face([wall_point(p, out + o) for p, o in (a, b, ridge)], [tuple(p) for p, _ in (a, b, ridge)], mat)


def foliage(mb, x0, x1, z0, z1, out, rng, mat):
    """Dense garland of overlapping leaves with fruit."""
    height, length = z1 - z0, min(0.12, 0.40 * (z1 - z0))
    count = round((x1 - x0) * 82)
    for k in range(count):
        x = x0 + 0.01 + (k + 0.5) / count * (x1 - x0 - 0.85 * length)
        z = (z0 + z1) / 2 + rng.uniform(-0.36, 0.36) * height
        heading = rng.uniform(-1.3, 1.3)
        room = max(0.02, z1 - z if heading > 0 else z - z0)
        heading = math.copysign(min(abs(heading), math.asin(min(room / length, 1.0))), heading)
        reach = length * rng.uniform(0.75, 1.0) * min(1.0, (x1 - x) / length)
        leaflet(mb, x, z, out, heading, reach, 0.075, rng.uniform(0.03, 0.075), mat)
    for x in np.arange(x0 + 0.12, x1 - 0.12, 0.23):
        z = (z0 + z1) / 2 + rng.uniform(-0.28, 0.08) * height
        egg(mb, Strip((x, z), (x + 0.075, z), 0.075, (out + 0.02, out + 0.02)), 0.0375, 0.075, 0.07, mat, width=0.48, rows=3)


def in_restored(azimuth):
    low, high = dims.ATTIC_RESTORED_AZIMUTH_RANGE
    return low < azimuth < high


def wrapped(azimuth):
    return azimuth if azimuth <= dims.ATTIC_RESTORED_AZIMUTH_RANGE[0] else azimuth - 360.0


def plain_window_azimuths():
    return [a for a in dims.ATTIC_WINDOW_AZIMUTHS if not in_restored(a)]


def restored_window_azimuths():
    return [a for a in dims.ATTIC_WINDOW_AZIMUTHS if in_restored(a)]


def panel_azimuths():
    beside_arches = {11.25, 168.75, 191.25, 348.75}
    candidates = [11.25 + 22.5 * k for k in range(16)]
    return [a for a in candidates if a not in beside_arches and not in_restored(a)]


def plain_range():
    low, high = dims.ATTIC_RESTORED_AZIMUTH_RANGE
    return arc_position(low), arc_position(high - 360.0)


def restored_range():
    low, high = dims.ATTIC_RESTORED_AZIMUTH_RANGE
    return arc_position(high), arc_position(low)


def attic_openings():
    windows = [shifted(WINDOW, arc_position(wrapped(a))) for a in plain_window_azimuths()]
    arches = [
        ArchOnCylinder(arc_position(dims.ENTRANCE_AZIMUTH), dims.ENTRANCE_HALF_WIDTH, dims.Z_ENTRANCE_ARCH_SPRINGING),
        ArchOnCylinder(arc_position(wrapped(dims.APSE_AZIMUTH)), dims.APSE_HALF_WIDTH, dims.Z_ARCH_SPRINGING),
    ]
    return windows + arches


def slab_edges(x0, x1):
    pitch = math.radians(11.25) * R
    inner = [k * pitch for k in range(-40, 41) if x0 + 0.2 < k * pitch < x1 - 0.2]
    return [x0, *inner, x1]


def attic_ground():
    rng = random.Random(11)
    mb = BentBuilder("AtticGround")
    openings = attic_openings()
    flat = kit.plane_map((0, 0, 0))
    edges = slab_edges(*plain_range())
    for a, b in zip(edges, edges[1:]):
        for z0, z1, mat in [(Z_BOTTOM, Z_DARK_BAND, DARK), (Z_DARK_BAND, Z_FRIEZE, GROUND)]:
            mb.wall(flat, a, b, z0, z1, mat, openings, dx=0.5, uv_offset=(rng.uniform(0, 3), rng.uniform(0, 3)))
    edges = slab_edges(*restored_range())
    windows = [shifted(RESTORED_WINDOW, arc_position(a)) for a in restored_window_azimuths()]
    for a, b in zip(edges, edges[1:]):
        mb.wall(flat, a, b, Z_BOTTOM, Z_FRIEZE, GREEN_GREY, windows, dx=0.5, uv_offset=(rng.uniform(0, 3), rng.uniform(0, 3)))
    mb.to_object(COLLECTION)


def attic_architrave():
    """The small white moulding under the porphyry frieze, all along Posi's attic."""
    profile = [(0, 0), (0.025, 0), (0.025, 0.05), (0.04, 0.055), (0.04, 0.11), *ogee((0.045, 0.115), (0.085, 0.165), 4), (0.095, 0.168), (0.095, 0.195), (0, 0.205)]
    mb = BentBuilder("AtticArchitrave")
    level_moulding(mb, profile, *plain_range(), Z_ARCHITRAVE, WHITE)
    mb.to_object(COLLECTION)


CORNICE_LEAF = ((0.034, 0.139), (0.016, 0.062))
CORNICE_EGG = ((0.320, 0.415), (0.222, 0.265))
CORNICE_SMALL_LEAF = ((0.553, 0.598), (0.628, 0.664))


def cornice_profiles():
    """Desgodetz 1682, pl. XVIII: 41 parts high, 43 parts of projection, one part = 1.12 m / 60."""
    lower = [
        (-0.03, 0), (0.012, 0), (0.030, 0.008), (0.030, 0.024), (0.022, 0.032),
        *ogee((0.016, 0.034), (0.062, 0.139), 5), (0.098, 0.141), (0.098, 0.154),
        (0.211, 0.157), (0.211, 0.290), (0.228, 0.293), (0.228, 0.318),
        *ogee((0.220, 0.322), (0.262, 0.415), 4), (0.345, 0.417), (0.590, 0.421), (0.595, 0.405), (0.623, 0.405),
    ]
    corona = [(0.623, 0.405), (0.623, 0.551)]
    upper = [
        (0.623, 0.551), *ogee((0.628, 0.553), (0.664, 0.598), 3), (0.680, 0.600), (0.680, 0.622),
        *ogee((0.688, 0.625), (0.770, 0.718)), (0.790, 0.720),
    ]
    edge = [(0.790, 0.720), (0.790, 0.748), (-0.03, 0.764)]
    return [(lower, CORNICE), (corona, WHITE), (upper, CORNICE), (edge, WHITE)]


def attic_cornice():
    mb = kit.MeshBuilder("AtticCornice")
    segments = dims.COFFER_COLUMNS * 8
    mb.lathe([(R - 0.012, Z_FRIEZE - 0.03), (R - 0.012, Z_CORNICE + 0.01)], PORPHYRY, segments=segments, flip=True)
    for points, mat in cornice_profiles():
        mb.lathe([(R - out, Z_CORNICE + up) for out, up in points], mat, segments=segments, flip=True)
    mb.to_object(COLLECTION)
    place_around(cornice_carving_mesh(), [k * 360.0 / 32 for k in range(32)])
    for azimuth in (111.8, 234.0):
        cornice_crack(azimuth)


def cornice_strip(half, spec):
    (low, high), outs = spec
    return Strip((-half, Z_CORNICE + low), (half, Z_CORNICE + low), high - low, outs)


def cornice_carving_mesh():
    mb = BentBuilder("AtticCorniceCarving")
    half = math.pi * R / 32
    carve(mb, cornice_strip(half, CORNICE_LEAF), leaf_and_dart, 0.105, 0.040, CORNICE)
    carve(mb, cornice_strip(half, CORNICE_EGG), egg_and_dart, 0.112, 0.075, CORNICE)
    carve(mb, cornice_strip(half, ((0.294, 0.317), (0.228, 0.228))), bead, 0.056, 0.012, CORNICE)
    carve(mb, cornice_strip(half, CORNICE_SMALL_LEAF), leaf_and_dart, 0.075, 0.012, CORNICE)
    return mb.to_mesh()


def cornice_crack(azimuth):
    rng = random.Random(round(azimuth))
    points = [p for profile, _ in cornice_profiles() for p in profile][2:-1]
    path = [points[0]]
    for a, b in zip(points, points[1:]):
        steps = max(1, round(math.dist(a, b) / 0.05))
        path += [(a[0] + (b[0] - a[0]) * k / steps, a[1] + (b[1] - a[1]) * k / steps) for k in range(1, steps + 1)]
    mb = BentBuilder("AtticCorniceCrack")
    x, rows = 0.0, []
    for out, up in path:
        x += rng.uniform(-0.022, 0.026)
        half = rng.uniform(0.004, 0.009)
        carved = any(low <= up <= high for low, high in (CORNICE_LEAF[0], CORNICE_EGG[0]))
        lift = 0.045 if carved else 0.006
        rows.append([(x - half, -out - lift, Z_CORNICE + up - lift / 2), (x + half, -out - lift, Z_CORNICE + up - lift / 2)])
    mb.grid(rows, [0, 0.02], running_length(path), VOID)
    place_around(mb.to_mesh(), [azimuth])


def place_around(mesh, azimuths):
    for azimuth in azimuths:
        kit.place(mesh, COLLECTION, (0, 0, 0), kit.facing(azimuth), name=f"{mesh.name}_{azimuth:05.1f}")


def reveals(mb, hole, depth, mat):
    frame(mb, rect_outline(hole.x0, hole.x1, hole.z0, hole.z1), [(0, 0), (0, -depth)], mat)


def blind_recess(mb, hole, depth):
    """Dark reveals, the thin raised frame of the closing slab and its iron ring."""
    reveals(mb, hole, depth, DARK_GREY)
    strip = [(0, -depth), (0, -depth + 0.035), (0.07, -depth + 0.035), (0.08, -depth + 0.02), (0.08, -depth)]
    frame(mb, rect_outline(hole.x0, hole.x1, hole.z0, hole.z1), strip, WHITE)
    iron_ring(mb, (hole.x0 + hole.x1) / 2, hole.z0 + 1.55, -depth)


def blind_slab_mesh(index, hole, depth):
    """Grey slab with level veins; every window shows another part of the stone."""
    mb = BentBuilder(f"AtticBlindSlab_{index}", parallel=True)
    field(mb, hole.x0 + 0.08, hole.x1 - 0.08, hole.z0 + 0.08, hole.z1 - 0.08, -depth, GREY_VEINED, (0.77 * index, 0.43 * index))
    return mb.to_mesh()


def iron_ring(mb, xc, zc, out):
    mb.box(xc - 0.012, xc + 0.012, -out - 0.04, -out, zc + 0.045, zc + 0.069, IRON, skip="Y")
    frame(mb, circle_outline(xc, zc, 0.06, 10), [(0, out + 0.012), (0, out + 0.034), (0.02, out + 0.034), (0.02, out + 0.012)], IRON)


def casement(mb, x0, x1, z0, z1, rows, y):
    edge = 0.045
    bars(mb, [x0 + edge / 2, x1 - edge / 2], [z0 + edge / 2, z1 - edge / 2], edge / 2, y - 0.03, y + 0.03, WOOD, (x0, x1), (z0, z1))
    glazing = [z0 + (z1 - z0) * k / rows for k in range(1, rows)]
    bars(mb, [(x0 + x1) / 2], glazing, 0.010, y - 0.012, y + 0.02, WOOD, (x0, x1), (z0, z1))


def glazed_window(mb, hole, depth):
    """Brown timber window: thick cross, four casements, small panes."""
    reveals(mb, hole, depth + 0.10, DARK_GREY)
    field(mb, hole.x0, hole.x1, hole.z0, hole.z1, -depth - 0.10, VOID)
    transom = hole.z0 + 0.50 * (hole.z1 - hole.z0)
    x_range, z_range = (hole.x0, hole.x1), (hole.z0, hole.z1)
    bars(mb, [hole.x0 + 0.035, 0, hole.x1 - 0.035], [hole.z0 + 0.035, transom, hole.z1 - 0.035], 0.045, depth - 0.055, depth + 0.05, WOOD, x_range, z_range)
    for x0, x1 in [(hole.x0 + 0.08, -0.045), (0.045, hole.x1 - 0.08)]:
        for z0, z1, rows in [(hole.z0 + 0.08, transom - 0.045, 3), (transom + 0.045, hole.z1 - 0.08, 3)]:
            casement(mb, x0, x1, z0, z1, rows, depth)
            pane = 0.02 * (x0 + z0)
            field(mb, x0 + 0.04, x1 - 0.04, z0 + 0.04, z1 - 0.04, -depth - 0.015, GLASS, (pane, pane))


def pediment(mb, half_width, z):
    """Straight-sided gable with a deep cornice; eggs under the level corona and again round the small tympanum."""
    level = [
        (0, 0), (0.035, 0), (0.035, 0.035), (0.05, 0.04), *ovolo((0.05, 0.045), (0.135, 0.145)), (0.15, 0.148), (0.15, 0.205),
        (0.37, 0.215), (0.375, 0.200), (0.395, 0.200), (0.395, 0.295), *ogee((0.40, 0.30), (0.425, 0.335), 3), (0.43, 0.355), (0, 0.38),
    ]
    level_moulding(mb, level, -half_width, half_width, z, WHITE)
    carve(mb, Strip((-half_width - 0.05, z + 0.045), (half_width + 0.05, z + 0.045), 0.10, (0.05, 0.135)), egg_and_dart, 0.125, 0.045, WHITE)
    reach, base = half_width + 0.43, z + 0.155
    raking = [
        (0.03, -0.235), (0.07, -0.235), (0.07, -0.205), *ovolo((0.08, -0.200), (0.165, -0.100)), (0.18, -0.097), (0.18, -0.030), (0.325, -0.020), (0.33, 0.0), (0.35, 0.0), (0.35, 0.115),
        *ogee((0.355, 0.12), (0.385, 0.160), 3), (0.400, 0.163), (0.400, 0.185), *ogee((0.385, 0.19), (0.450, 0.325), 4), (0.475, 0.328), (0.475, 0.375), (-0.03, 0.385),
    ]
    raking_moulding(mb, reach, base, PEDIMENT_SLOPE, raking, WHITE)
    gable_field(mb, reach, base, PEDIMENT_SLOPE, 0.045, GREEN)
    lift = math.hypot(1.0, PEDIMENT_SLOPE)
    foot, crown = 0.50 * reach, base + PEDIMENT_SLOPE * reach - 0.200 * lift
    for side in (-1, 1):
        ends = [(0.0, crown), (side * foot, crown - PEDIMENT_SLOPE * foot)]
        carve(mb, Strip(*sorted(ends), 0.10, (0.08, 0.165)), egg_and_dart, 0.125, 0.040, WHITE)


def window_surround(mb):
    f = WINDOW_FRAME
    w, z0, z1 = WINDOW.x1 + f, WINDOW.z0 - f, WINDOW.z1 + f
    moulding = [
        (0, 0), (0, 0.105), (0.02, 0.115), (0.045, 0.115), *[(x, o) for o, x in ogee((0.110, 0.05), (0.075, 0.105), 4)], (0.115, 0.080), (0.135, 0.080),
        (0.140, 0.062), (0.255, 0.062), (0.260, 0.070), (0.275, 0.070), (0.280, 0.048), (0.435, 0.048), (0.440, 0.040), (f, 0.040), (f, 0),
    ]
    frame(mb, rect_outline(-w, w, z0, z1), moulding, WHITE)
    sill = [(0, 0), (0.125, 0), (0.14, 0.012), (0.14, 0.055), (0.10, 0.065)]
    level_moulding(mb, sill, -w + 0.13, w - 0.13, z0 - 0.02, WHITE)
    cap = [(0, 0), (0.105, 0), *ogee((0.115, 0.008), (0.155, 0.05), 3), (0.17, 0.052), (0.17, 0.085), (0, 0.10)]
    level_moulding(mb, cap, -w + 0.07, w - 0.07, z1 - 0.01, WHITE)
    plate(mb, -w + 0.035, w - 0.035, z1 + 0.085, PEDIMENT_Z + 0.01, 0.035, GREEN)
    pediment(mb, w - 0.06, PEDIMENT_Z)


def window_mesh(name, fill):
    mb = BentBuilder(name, parallel=True)
    window_surround(mb)
    fill(mb, WINDOW)
    return mb.to_mesh()


def windows():
    blind = [a for a in plain_window_azimuths() if a not in GLAZED_WINDOWS + OPEN_WINDOWS]
    place_around(window_mesh("AtticWindowBlind", lambda mb, hole: blind_recess(mb, hole, WINDOW_SLAB_DEPTH)), blind)
    for index, azimuth in enumerate(blind):
        place_around(blind_slab_mesh(index, WINDOW, WINDOW_SLAB_DEPTH), [azimuth])
    place_around(window_mesh("AtticWindowGlazed", lambda mb, hole: glazed_window(mb, hole, 0.60)), GLAZED_WINDOWS)
    place_around(window_mesh("AtticWindowOpen", lambda mb, hole: reveals(mb, hole, ATTIC_WALL_DEPTH, DARK_GREY)), OPEN_WINDOWS)


def string_course(mb, x0, x1, forward=0.0):
    profile = [
        (0, 0), (0.025, 0), (0.025, 0.03), *ogee((0.03, 0.03), (0.055, 0.075), 3), (0.055, 0.09), (0.045, 0.095), (0.045, 0.235),
        *ogee((0.05, 0.24), (0.085, 0.285), 3), (0.09, 0.29), (0.09, 0.315), (0, 0.33),
    ]
    reach = 0.09 + forward
    level_moulding(mb, [(out + forward * (0 < k < len(profile) - 1), up) for k, (out, up) in enumerate(profile)], x0 + reach, x1 - reach, STRING_Z, WHITE)


def relief_panel(mb, x0, x1, rng):
    z0, z1 = FRIEZE_PANEL_Z
    plate(mb, x0, x1, z0, z1, 0.012, GREEN)
    a, b, c, d = x0 + 0.11, x1 - 0.11, z0 + 0.06, z1 - 0.10
    frame(mb, rect_outline(a, b, c, d), [(0, 0.012), (0, 0.055), (0.02, 0.062), (0.035, 0.055), (0.06, 0.03), (0.065, 0.016)], WHITE)
    field(mb, a + 0.065, b - 0.065, c + 0.065, d - 0.065, 0.016, GREEN)
    foliage(mb, a + 0.065, b - 0.065, c + 0.065, d - 0.065, 0.016, rng, WHITE)


def tablet(mb, x0, x1):
    z0, z1 = FRIEZE_PANEL_Z
    plate(mb, x0, x1, z0, z1, 0.012, GREEN)
    a, b, c, d = x0 + 0.10, x1 - 0.10, z0 + 0.06, z1 - 0.10
    frame(mb, rect_outline(a, b, c, d), [(0, 0.012), (0, 0.055), (0.02, 0.06), (0.04, 0.05), (0.075, 0.028)], WHITE)
    field(mb, a + 0.075, b - 0.075, c + 0.075, d - 0.075, 0.028, WHITE)


def panel_mesh():
    mb = BentBuilder("AtticPanel")
    rng = random.Random(23)
    w, (z0, z1) = PANEL_HALF_WIDTH, PANEL_Z
    plate(mb, -w, w, z0, z1, 0.012, DARK, (0.7, 0.3))
    a, c, d, f = w - 0.14, z0 + 0.14, z1 - 0.27, PANEL_FRAME_WIDTH
    moulding = [
        (0, 0.012), (0, 0.075), (0.012, 0.085), (0.022, 0.085), (0.028, 0.045), (0.085, 0.062), (0.092, 0.095), (0.235, 0.105), (0.240, 0.130), (0.262, 0.130),
        (0.268, 0.090), *[(x, o) for o, x in ogee((0.080, 0.275), (0.030, 0.405), 4)], (0.412, 0.062), (0.432, 0.062), *[(x, o) for o, x in ogee((0.055, 0.44), (0.020, 0.49), 3)], (f, 0.018),
    ]
    frame(mb, rect_outline(-a, a, c, d), moulding, WHITE)
    for strip in rect_strips(-a, a, c, d, 0.028, 0.057, (0.045, 0.062)):
        carve(mb, strip, leaf_and_dart, 0.075, 0.030, WHITE)
    for strip in rect_strips(-a, a, c, d, 0.278, 0.125, (0.078, 0.030)):
        carve(mb, strip, egg_and_dart, 0.128, 0.070, WHITE)
    frame(mb, rect_outline(-a + f, a - f, c + f, d - f), [(0, 0.018), (0.12, 0.018)], GREEN)
    g = f + 0.12
    plate(mb, -a + g, a - g, c + g, d - g, 0.033, GROUND, (0.2, 0.9))
    string_course(mb, -w, w)
    relief_panel(mb, -w, w, rng)
    return mb.to_mesh()


def archivolt_path(springing, segments=64):
    """Direction from the arch centre and height of that centre for every station from the left foot to the right foot."""
    arc = [(math.cos(a), math.sin(a), springing) for a in np.linspace(math.pi, 0, segments + 1)]
    if springing > Z_BOTTOM:
        return [(-1.0, 0.0, Z_BOTTOM), *arc, (1.0, 0.0, Z_BOTTOM)]
    return arc


def archivolt(mb, radius, springing):
    """Three fasciae and a cyma after Desgodetz 1682, pl. XIX."""
    profile = [
        (-0.006, -0.050), (-0.006, 0.050), (0.115, 0.050), (0.120, 0.062), (0.137, 0.062), (0.140, 0.055), (0.283, 0.055), (0.288, 0.070), (0.308, 0.070), (0.312, 0.062),
        (0.492, 0.062), (0.497, 0.078), (0.522, 0.078), *[(t, o) for o, t in ogee((0.080, 0.525), (0.115, 0.612), 4)], (0.615, 0.125), (0.672, 0.125), (ARCHIVOLT_WIDTH, 0.115), (ARCHIVOLT_WIDTH, 0),
    ]
    path = archivolt_path(springing)

    def point(t, out, station):
        c, s, z = station
        return R * math.asin((radius + t) * c / (R - out)), -out, z + (radius + t) * s

    middle = [((radius + ARCHIVOLT_WIDTH / 2) * c, z + (radius + ARCHIVOLT_WIDTH / 2) * s) for c, s, z in path]
    mb.grid([[point(t, out, station) for station in path] for t, out in profile], running_length(middle), running_length(profile), WHITE)


def spandrel(mb, side, arc_r, springing):
    outline = spandrel_outline(side, arc_r, springing)
    moulding = [(0, 0), (0, 0.060), (0.012, 0.072), (0.028, 0.072), (0.034, 0.035), (0.094, 0.048), (0.100, 0.072), (0.120, 0.066), (0.130, 0.020)]
    frame(mb, outline, moulding, WHITE)
    frame(mb, outline, [(0.13, 0.016), (0.28, 0.016)], GREEN)
    points = outline(0.034)
    for strip in polyline_strips(points + points[:1], 0.058, (0.035, 0.048)):
        carve(mb, strip, leaf_and_dart, 0.085, 0.030, WHITE)


def side_strip(mb, x0, x1):
    z0, z1 = 14.25, STRING_Z
    plate(mb, x0, x1, z0, z1, 0.012, DARK, (1.3, 0.8))
    a, b, c, d = x0 + 0.185, x1 - 0.185, z0 + 0.15, z1 - 0.29
    moulding = [(0, 0.012), (0, 0.070), (0.012, 0.080), (0.028, 0.080), (0.034, 0.042), (0.094, 0.055), (0.100, 0.078), (0.120, 0.072), (0.132, 0.018)]
    frame(mb, rect_outline(a, b, c, d), moulding, WHITE)
    for strip in rect_strips(a, b, c, d, 0.034, 0.058, (0.042, 0.055)):
        carve(mb, strip, leaf_and_dart, 0.085, 0.030, WHITE)
    field(mb, a + 0.132, b - 0.132, c + 0.132, d - 0.132, 0.018, GREEN)
    string_course(mb, x0, x1, forward=0.03)
    tablet(mb, x0, x1)


def acanthus(mb, side, z0, z1, surface):
    """Half of the leaf on the bracket: a stem that swings from the foot into the volute, with lobes on both sides."""
    height = z1 - z0
    stem = [(0.035 + 0.33 * t**1.6, z0 + height * (0.10 + 0.72 * t)) for t in np.linspace(0, 1, 9)]
    for k, ((xa, za), (xb, zb)) in enumerate(zip(stem, stem[1:])):
        lean = math.atan2(zb - za, xb - xa)
        for turn, length in [(-0.95, 0.19), (0.95, 0.21), (0.0, 0.15)]:
            heading = lean + turn
            leaflet(mb, side * xa, za, surface(za) + 0.008, heading if side > 0 else math.pi - heading, length, 0.095, 0.075 + 0.02 * (turn == 0), WHITE)
    eye = Strip((side * 0.44 - 0.07, z1 - 0.16), (side * 0.44 + 0.07, z1 - 0.16), 0.14, (surface(z1 - 0.1),) * 2)
    egg(mb, eye, 0.07, 0.14, 0.06, WHITE, width=0.46, reach=0.46)


def bracket(mb):
    """The console in the form of an Ionic capital that breaks through string course and frieze over each arch."""
    z0, z1 = 19.76, 20.40
    abacus = [(0, 0), (0.035, 0), (0.035, 0.045), *ogee((0.04, 0.05), (0.10, 0.14), 4), (0.11, 0.145), (0.11, 0.185), (0, 0.20)]
    mb.box(-0.49, 0.49, -0.26, 0, z1, Z_ARCHITRAVE + 0.01, WHITE, skip="YZ")
    front = [(x, -0.24, Z_ARCHITRAVE) for x in split(-0.50, 0.50, 0.25)]
    mb.sweep(abacus, [(-0.50, 0.03, Z_ARCHITRAVE), *front, (0.50, 0.03, Z_ARCHITRAVE)], WHITE)
    heights = np.linspace(0, 1, 9)
    outs = np.interp(heights, [0, 0.25, 0.6, 0.85, 1], [0.13, 0.12, 0.15, 0.24, 0.27])
    halves = np.interp(heights, [0, 0.3, 0.7, 0.9, 1], [0.46, 0.45, 0.49, 0.55, 0.52])
    levels = z0 + heights * (z1 - z0)
    rows = [[(-w, 0, z), (-w, -o, z), (0, -o, z), (w, -o, z), (w, 0, z)] for w, o, z in zip(halves, outs, levels)]
    mb.grid(rows, [0, 0.2, 0.7, 1.2, 1.4], levels, WHITE)
    for side in (-1, 1):
        acanthus(mb, side, z0, z1, lambda z: float(np.interp(z, levels, outs)))
    foot = [(0.05, 0), (0.115, 0), (0.115, 0.03), *ogee((0.12, 0.035), (0.155, 0.075), 3), (0.16, 0.08), (0.16, 0.115), (0, 0.13)]
    level_moulding(mb, foot, -0.385, 0.385, z0 - 0.12, WHITE)
    for k in range(5):
        x, low, top = (k - 2) * 0.185, z0 - 0.27, z0 - 0.12
        base = [(x - 0.085, -0.09, low), (x, -0.165, low), (x + 0.085, -0.09, low)]
        mb.grid([base, [(x, -0.10, top)] * 3], [0, 0.1, 0.2], [0, 0.15], WHITE)


def arch_surround(name, azimuth, radius, springing):
    mb = BentBuilder(name)
    rng = random.Random(round(azimuth) + 7)
    archivolt(mb, radius, springing)
    string_course(mb, -ARCH_BAY - 0.12, ARCH_BAY + 0.12)
    bracket(mb)
    for side in (-1, 1):
        spandrel(mb, side, radius + ARCHIVOLT_WIDTH + SPANDREL_GAP, springing)
        side_strip(mb, *sorted(side * x for x in SIDE_STRIP))
        relief_panel(mb, *sorted((side * 0.67, side * 4.94)), rng)
    place_around(mb.to_mesh(), [azimuth])


def scale_tracery(mb, x0, x1, z0, z1, y, rows=9, segments=7):
    """Imbricated semicircles that fill one opening of a transenna."""
    r, pitch, bar, back = (x1 - x0) / 4, (z1 - z0) / rows, 0.034, y + 0.05
    angles = np.linspace(math.pi, 0, segments + 1)
    for row in range(rows):
        base = z0 + row * pitch
        for centre in ([x0 + r, x0 + 3 * r] if row % 2 == 0 else [x0, x0 + 2 * r, x0 + 4 * r]):
            keep = [a for a in angles if x0 - 1e-6 <= centre + r * math.cos(a) <= x1 + 1e-6]
            if centre in (x0, x0 + 4 * r):
                keep = sorted([*keep, math.pi / 2], reverse=True)
            outer = [(centre + (r + 0.012) * math.cos(a), base + (pitch + 0.012) * math.sin(a)) for a in keep]
            inner = [(centre + (r + 0.012 - bar) * math.cos(a), base + (pitch + 0.012 - bar) * math.sin(a)) for a in keep]
            outer, inner = ([(min(max(x, x0), x1), z) for x, z in ring] for ring in (outer, inner))
            us = running_length(outer)
            rings = [[(x, back, z) for x, z in inner], [(x, y, z) for x, z in inner], [(x, y, z) for x, z in outer], [(x, back, z) for x, z in outer]]
            mb.grid(rings, us, [0, 0.05, 0.05 + bar, 0.10 + bar], WHITE)


def transenna(mb, hole, depth):
    """White marble slab pierced by three by two openings with fish-scale tracery."""
    columns = [(c - 0.247, c + 0.247) for c in (-0.72, 0.0, 0.72)]
    rows = [(15.62, 16.84), (17.07, 18.29)]
    cells = [kit.Rect(x0, x1, z0, z1) for x0, x1 in columns for z0, z1 in rows]
    mb.wall(kit.plane_map((0, depth, 0)), hole.x0, hole.x1, hole.z0, hole.z1, WHITE, cells, dx=0.5)
    for cell in cells:
        frame(mb, rect_outline(cell.x0, cell.x1, cell.z0, cell.z1), [(0, -depth), (0, -depth - 0.08)], WHITE)
        scale_tracery(mb, cell.x0, cell.x1, cell.z0, cell.z1, depth + 0.012)


def inlay(mb, x0, x1, z0, z1, yellow, stone, uv_offset=(0.0, 0.0)):
    frame(mb, rect_outline(x0, x1, z0, z1), [(0, 0), (0, 0.020), (0.085, 0.020), (0.085, 0.012)], WHITE)
    a, b, c, d = x0 + 0.085, x1 - 0.085, z0 + 0.085, z1 - 0.085
    frame(mb, rect_outline(a, b, c, d), [(0, 0.012), (yellow, 0.012), (yellow, 0.016)], YELLOW)
    field(mb, a + yellow, b - yellow, c + yellow, d - yellow, 0.016, stone, uv_offset)


def roundel(mb, x0, x1, z0, z1, side_strips):
    frame(mb, rect_outline(x0, x1, z0, z1), [(0, 0), (0, 0.020), (0.085, 0.020), (0.085, 0.012)], WHITE)
    a, b, c, d = x0 + 0.085, x1 - 0.085, z0 + 0.085, z1 - 0.085
    if side_strips:
        for left, right in [(a, a + side_strips), (b - side_strips, b)]:
            field(mb, left, right, c, d, 0.012, BRECCIA)
    field(mb, a + side_strips, b - side_strips, c, d, 0.012, YELLOW)
    xc, zc, radius = (x0 + x1) / 2, (z0 + z1) / 2, (z1 - z0) / 2 - 0.125
    frame(mb, circle_outline(xc, zc, radius), [(0, 0.012), (0, 0.030), (0.050, 0.030), (0.050, 0.020)], WHITE)
    disc(mb, xc, zc, radius - 0.050, 0.020, BRECCIA)


def restored_window_mesh():
    mb = BentBuilder("AtticRestoredWindow", parallel=True)
    f = RESTORED_WINDOW_FRAME
    w, z0, z1 = RESTORED_WINDOW.x1 + f, Z_PARAPET - 0.12, RESTORED_WINDOW.z1 + f
    moulding = [
        (0, 0), (0, 0.155), (0.018, 0.162), (0.035, 0.162), *[(x, o) for o, x in ogee((0.150, 0.04), (0.098, 0.095), 3)], (0.100, 0.086), (0.215, 0.086),
        (0.220, 0.096), (0.232, 0.096), (0.236, 0.068), (0.330, 0.068), (0.334, 0.078), (0.345, 0.078), (0.349, 0.050), (f, 0.050), (f, 0),
    ]
    for side in (-1, 1):
        jamb = [(side * (w - inset), out) for inset, out in moulding]
        rows = [[(x, -out, z0), (x, -out, z1 - inset)] for (x, out), (inset, _) in zip(jamb, moulding)]
        mb.grid(rows, [[0, z1 - inset - z0] for inset, _ in moulding], running_length(moulding), WHITE, flip=side < 0)
    lintel = [[(x, -out, z1 - inset) for x in np.linspace(-w + inset, w - inset, 7)] for inset, out in moulding]
    mb.grid(lintel, [[p[0] for p in row] for row in lintel], running_length(moulding), WHITE, flip=True)
    cornice = [(0, 0), (0.05, 0), (0.05, 0.035), *ogee((0.06, 0.04), (0.105, 0.09), 4), (0.115, 0.095), (0.17, 0.10), (0.17, 0.15), *ogee((0.18, 0.155), (0.215, 0.205), 3), (0.22, 0.21), (0.22, 0.225), (0, 0.24)]
    level_moulding(mb, cornice, -w + 0.05, w - 0.05, 19.04, WHITE)
    for x0, x1 in [(-1.185, -0.515), (0.515, 1.185)]:
        inlay(mb, x0, x1, 19.47, 20.29, 0.105, BRECCIA)
    roundel(mb, -0.405, 0.405, 19.47, 20.29, 0.0)
    reveals(mb, RESTORED_WINDOW, 0.80, CORNICE)
    field(mb, RESTORED_WINDOW.x0, RESTORED_WINDOW.x1, RESTORED_WINDOW.z0, RESTORED_WINDOW.z1, -0.80, VOID)
    transenna(mb, RESTORED_WINDOW, RESTORED_SLAB_DEPTH)
    return mb.to_mesh()


def restored_bay(mb, x0, x1, middle, rng):
    a, b = x0 + 0.11, x1 - 0.11
    offset = (rng.uniform(0, 2), rng.uniform(0, 2))
    inlay(mb, a, b, 16.79, 19.29, 0.125, BRECCIA, offset)
    for z0, z1 in [(15.83, 16.67), (19.43, 20.29)]:
        if middle:
            roundel(mb, a, b, z0, z1, 0.12)
        else:
            inlay(mb, a, b, z0, z1, 0.125, BRECCIA, offset[::-1])


def restored_parapet(mb, x0, x1):
    foot = [(0.155, 0.80), (0.185, 0.805), (0.185, 0.84), (0.14, 0.86)]
    level_moulding(mb, foot, x0 + 0.15, x1 - 0.15, Z_BOTTOM, DARK)
    cap = [(0.14, 0), (0.155, 0.005), (0.155, 0.045), *ogee((0.16, 0.05), (0.215, 0.15), 4), (0.23, 0.155), (0.23, 0.21), (0.255, 0.225), (0.255, 0.275), (0, 0.285)]
    level_moulding(mb, cap, x0 + 0.20, x1 - 0.20, Z_PARAPET - 0.285, CAPITAL)
    rng = random.Random(31)
    left, right, low, high = x0 + 0.01, x1 - 0.01, Z_BOTTOM + 0.85, Z_PARAPET - 0.28
    joints = [left, *(left + 0.95 * k + rng.uniform(-0.18, 0.18) for k in range(1, 13)), right]
    for a, b in zip(joints, joints[1:]):
        field(mb, a, b, low, high, 0.14, PALE, (rng.uniform(0, 2), rng.uniform(0, 2)))
    a, b = x0 - 0.02, x1 + 0.02
    for k, (c, d) in enumerate(zip(np.linspace(a, b, 8), np.linspace(a, b, 8)[1:])):
        turned_field(mb, c, d, Z_BOTTOM, Z_BOTTOM + 0.81, 0.17, DARK, 42, 0.7 * k)
    for sides, out, levels, mat in [((left, right), 0.14, (low, high), PALE), ((a, b), 0.17, (Z_BOTTOM, Z_BOTTOM + 0.81), DARK)]:
        for x, flip in zip(sides, (False, True)):
            mb.grid([[(x, 0.02, z), (x, -out, z)] for z in levels], [0, out], levels, mat, flip=flip)


def restored_attic():
    rng = random.Random(37)
    mb = BentBuilder("AtticRestored")
    x0, x1 = restored_range()
    middle = arc_position(RESTORED_CENTRE)
    restored_parapet(mb, x0, x1)
    window_offset = math.radians(11.25) * R
    outer_frame, inner_frame = window_offset + RESTORED_WINDOW.x1 + RESTORED_WINDOW_FRAME, window_offset - RESTORED_WINDOW.x1 - RESTORED_WINDOW_FRAME
    half = RESTORED_PILASTER / 2
    bay = (2 * inner_frame - 4 * RESTORED_PILASTER) / 3
    offsets = [outer_frame + half, inner_frame - half, bay / 2 + half]
    pilasters = [middle + side * offset for offset in offsets for side in (-1, 1)]
    socle = [(0, 0), (0.12, 0), (0.12, 0.285), (0, 0.29)]
    level_moulding(mb, socle, middle - inner_frame + 0.13, middle + inner_frame - 0.13, Z_PARAPET, YELLOW)
    for side in (-1, 1):
        level_moulding(mb, [(out + 0.04 * (out > 0), up) for out, up in socle], *sorted((middle + side * (outer_frame + 0.18), middle + side * (outer_frame + 0.35))), Z_PARAPET, YELLOW)
    for k in (-1, 0, 1):
        centre = middle + k * (bay + RESTORED_PILASTER)
        restored_bay(mb, centre - bay / 2, centre + bay / 2, k == 0, rng)
    edge = outer_frame + RESTORED_PILASTER - 0.02
    left, right = (arc_position(a) + side * PANEL_HALF_WIDTH for a, side in [(146.25, 1), (101.25, -1)])
    for a, b in [(left, middle - edge), (middle + edge, right)]:
        field(mb, a, b, Z_DARK_BAND, Z_ARCHITRAVE + 0.01, 0.008, BRECCIA, (0.4, 0.2))
    band = [(0, 0), (0.055, 0), (0.055, 0.03), (0.085, 0.032), (0.085, 0.185), (0, 0.19)]
    level_moulding(mb, band, x0 + 0.09, x1 - 0.09, Z_RESTORED_TOP - 0.005, WHITE)
    crown = [(0, 0), (0.095, 0), *ogee((0.10, 0.005), (0.135, 0.065), 3), (0.145, 0.07), (0.145, 0.10), (0, 0.11)]
    level_moulding(mb, crown, x0 + 0.15, x1 - 0.15, Z_FRIEZE - 0.10, CAPITAL)
    mb.to_object(COLLECTION)
    place_around(restored_window_mesh(), restored_window_azimuths())
    restored_pilasters(pilasters)


def restored_pilasters(positions):
    mesh = orders.pilaster_mesh(Z_RESTORED_TOP - Z_RESTORED_BASE, RESTORED_PILASTER, 0.07, PORPHYRY, CAPITAL, flutes=0)
    for index, x in enumerate(positions):
        azimuth = -math.degrees(x / R)
        kit.place(mesh, COLLECTION, kit.polar(R + 0.004, azimuth, Z_RESTORED_BASE), kit.facing(azimuth + 180), name=f"AtticPilaster_{index}")


def dome_point(azimuth, elevation, depth=0.0):
    e = math.radians(elevation)
    return kit.polar((R + depth) * math.cos(e), azimuth, dims.Z_SPRINGING + (R + depth) * math.sin(e))


def band_radius(low, high):
    size = kit.SIZE_M[CONCRETE]
    length = 2 * math.pi * R * math.cos(math.radians((low + high) / 2))
    return max(round(length / size), 1) * size / (2 * math.pi)


def dome_patch(mb, azimuths, elevations, u_radius):
    """azimuths: one list for the whole patch, or one list per elevation."""
    rows = np.broadcast_to(np.asarray(azimuths, float), (len(elevations), np.shape(azimuths)[-1]))
    points = [[dome_point(a, e) for a in row] for row, e in zip(rows, elevations)]
    mb.grid(points, np.radians(rows) * u_radius, np.radians(elevations) * R, CONCRETE, flip=True)


def dome_band(mb, ring_low, ring_high, low, high, step, u_radius):
    elevations = split(low, high, step)
    shares = ((elevations - low) / (high - low))[:, None]
    dome_patch(mb, ring_low * (1 - shares) + ring_high * shares, elevations, u_radius)


def rib_azimuths(k, half):
    return np.linspace(k * GORE + half, (k + 1) * GORE - half, 3)


def ring_azimuths(half):
    ring = []
    for k in range(dims.COFFER_COLUMNS):
        ring += [*np.linspace(k * GORE - half, k * GORE + half, COFFER_COLUMNS_SPLIT + 1), rib_azimuths(k, half)[1]]
    return np.array([*ring, 360.0 - half])


def coffer_elevations(low, high):
    return np.linspace(low, high, COFFER_ROWS_SPLIT + 1)


def dome_lattice():
    mb = kit.MeshBuilder("DomeRibs")
    rings = [ring_azimuths(half) for half in COFFER_HALVES]
    below, previous = rings[0], 0.0
    for ring, half, (low, high) in zip(rings, COFFER_HALVES, dims.COFFER_ROWS_ELEVATION_DEG):
        u_radius = band_radius(previous, high)
        if previous:
            dome_band(mb, below, ring, previous, low, 2.6, u_radius)
        else:
            dome_foot(mb, ring, low, u_radius)
        for k in range(dims.COFFER_COLUMNS):
            dome_patch(mb, rib_azimuths(k, half), coffer_elevations(low, high), u_radius)
        below, previous = ring, high
    for low, high in zip([previous, 62.0, 68.0, 73.5], [62.0, 68.0, 73.5, OCULUS_ELEVATION]):
        dome_patch(mb, below, split(low, high, 2.0), band_radius(low, high))
    oculus_cylinder(mb, below)
    mb.to_object(COLLECTION)
    place_around(iron_stub_mesh(), [(k + 0.5) * GORE for k in range(dims.COFFER_COLUMNS)])


def dome_foot(mb, ring, low, u_radius):
    """Smooth zone under the first coffers with the access hatch left out below one coffer."""
    centre = HATCH_COLUMN * (COFFER_COLUMNS_SPLIT + 2) + COFFER_COLUMNS_SPLIT // 2
    half = math.degrees(HATCH_HALF_WIDTH / R)
    foot = ring.copy()
    foot[[centre - 1, centre + 1]] = ring[centre] - half, ring[centre] + half
    elevations = np.array([0.0, HATCH_TOP / 2, HATCH_TOP])
    dome_patch(mb, foot[:centre], elevations, u_radius)
    dome_patch(mb, foot[centre + 1:], elevations, u_radius)
    dome_band(mb, foot, ring, HATCH_TOP, low, 2.6, u_radius)
    hatch_recess(mb, foot[centre - 1], foot[centre + 1], elevations)


def hatch_recess(mb, left, right, elevations):
    front = {a: [dome_point(a, e) for e in elevations] for a in (left, right)}
    outward = kit.polar(HATCH_DEPTH, (left + right) / 2)
    levels = [p.z for p in front[left]]
    for a, flip in [(left, True), (right, False)]:
        mb.grid([[p, p + outward] for p in front[a]], [0, HATCH_DEPTH], levels, VOID, flip=flip)
    lintel = [front[left][-1], front[right][-1]]
    mb.grid([lintel, [p + outward for p in lintel]], [0, 2 * HATCH_HALF_WIDTH], [0, HATCH_DEPTH], VOID)
    back = [[front[left][i] + outward, front[right][i] + outward] for i in range(len(elevations))]
    mb.grid(back, [0, 2 * HATCH_HALF_WIDTH], levels, VOID, flip=True)


def iron_stub_mesh():
    """Two small iron hooks at the foot of every rib."""
    mb = BentBuilder("DomeStub")
    for x, elevation, drop in [(-0.13, 2.7, 0.07), (0.10, 3.7, 0.12)]:
        z, wall = dome_point(0, elevation).z, R * (1 - math.cos(math.radians(elevation)))
        mb.box(x - 0.012, x + 0.012, -wall - 0.09, 0.02, z - 0.012, z + 0.012, IRON, skip="Y")
        mb.box(x - 0.012, x + 0.012, -wall - 0.09, -wall - 0.066, z - drop, z - 0.012, IRON, skip="Z")
    return mb.to_mesh()


def oculus_cylinder(mb, ring):
    zs = [dome_point(0, OCULUS_ELEVATION).z, dims.Z_OCULUS_RIM]
    points = [[kit.polar(dims.OCULUS_R, a, z) for a in ring] for z in zs]
    mb.grid(points, np.radians(ring) * band_radius(OCULUS_ELEVATION, OCULUS_ELEVATION), [0, zs[1] - zs[0]], CONCRETE, flip=True)


def seen_from_floor(elevation):
    e = math.radians(elevation)
    return math.atan2(EYE_BELOW_SPRINGING + R * math.sin(e), R * math.cos(e))


def elevation_on_sight_line(angle, depth):
    return math.degrees(angle - math.asin(EYE_BELOW_SPRINGING * math.cos(angle) / (R + depth)))


def coffer_rings(row):
    """Nested (half width, low, high, depth) from the opening to the panel.

    COFFER_SIDE, _BOTTOM and _TOP are the insets of the panel as seen from the centre of the floor, in shares of the opening.
    """
    low, high = dims.COFFER_ROWS_ELEVATION_DEG[row]
    seen_low, seen_high = seen_from_floor(low), seen_from_floor(high)
    span, steps, half = seen_high - seen_low, COFFER_STEPS[row], COFFER_HALVES[row]
    totals = COFFER_SIDE[row], COFFER_BOTTOM[row], COFFER_TOP[row]
    rings = [(half, low, high, 0.0)]
    for k in range(1, 2 * steps):
        risers, ledges = (k + 1) // 2, COFFER_LEDGES[row][k // 2]
        depth = dims.COFFER_ROWS_DEPTH[row] * risers / steps
        side, bottom, top = (total * (share * risers / steps + (1 - share) * ledges) for total, share in zip(totals, COFFER_RISER_SHARE))
        rings.append((
            half * (1 - 2 * side),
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
    mb.grid(points, [flat(a, 0).x for a in azimuths], [flat(0, e).y for e in elevations], CONCRETE)
    return mb.to_mesh()


def coffer_step(mb, outer, inner, near, far, flat):
    for i, j in zip(range(len(outer)), [*range(1, len(outer)), 0]):
        a, b = flat(*outer[i]), flat(*outer[j])
        inward = (b - a).orthogonal().normalized()
        width = (flat(*inner[i]) - a).dot(inward)
        stretch = inward * (math.hypot(width, far - near) - width)
        points = [dome_point(*outer[i], near), dome_point(*outer[j], near), dome_point(*inner[j], far), dome_point(*inner[i], far)]
        mb.face(points, [a, b, flat(*inner[j]) + stretch, flat(*inner[i]) + stretch], CONCRETE)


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
    mb.lathe([(dims.OCULUS_R - out, z) for out, z in oculus_profile()], BRONZE, segments=128, flip=True)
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
        ellipsoid(mb, (x, -6.9 * POUCE, base + 15.2 * POUCE), (0.075, 2.4 * POUCE, 2.7 * POUCE), BRONZE)
        ellipsoid(mb, (x + pitch / 2, -7.0 * POUCE, base + 15.0 * POUCE), (0.018, 1.7 * POUCE, 2.8 * POUCE), BRONZE, 4, 4)
        for t in range(3):
            xt = x + (t - 1) * pitch / 3
            ellipsoid(mb, (xt, -3.0 * POUCE, base + 8.8 * POUCE), (0.030, 1.5 * POUCE, 1.9 * POUCE), BRONZE, 4, 4)
    return mb.to_mesh()


def oculus_strap_mesh():
    mb = BentBuilder("OculusStrap", dims.OCULUS_R)
    top = dims.Z_OCULUS_RIM - 30.5 * POUCE
    bottom = dims.Z_OCULUS_INNER + 0.02
    mb.box(-0.045, 0.045, -0.016, 0, bottom, top + 0.02, BRONZE, skip="YZ")
    for t in (0.12, 0.5, 0.88):
        z = bottom + (top - bottom) * t
        ellipsoid(mb, (0, -0.014, z), (0.022, 0.022, 0.022), BRONZE, 6, 4)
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
        mb.grid([ring_a, ring_b], us, [0, math.dist(a, b)], BRONZE)


def build():
    attic_ground()
    attic_architrave()
    attic_cornice()
    windows()
    place_around(panel_mesh(), panel_azimuths())
    arch_surround("EntranceArch", dims.ENTRANCE_AZIMUTH, dims.ENTRANCE_HALF_WIDTH, dims.Z_ENTRANCE_ARCH_SPRINGING)
    arch_surround("ApseArch", dims.APSE_AZIMUTH, dims.APSE_HALF_WIDTH, dims.Z_ARCH_SPRINGING)
    restored_attic()
    dome_lattice()
    coffers()
    oculus_ring()
