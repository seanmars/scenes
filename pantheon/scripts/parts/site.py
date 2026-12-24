"""Piazza at Z_PIAZZA: cobble field, and around the building a slab apron, a shallow gutter and a kerb.

Every band is lofted between offsets d (metres) of one building outline, walked counter-clockwise from above.
"""

import math
import random

from mathutils import Vector
from mathutils.geometry import delaunay_2d_cdt

import dims as D
import kit

COLLECTION = "Site"
SLAB, COBBLE, BEDDING = "marble_weathered", "cobble_sampietrini", "granite_grey"

HALF_SIZE = 110.0
COBBLE_PATCH = 4.8
COBBLE_TILE = 2.4
COBBLE_STONE = COBBLE_TILE / 17

STEP_RUN = 0.70
PORTICO_X = D.STYLOBATE_HALF_WIDTH + STEP_RUN
PORTICO_Y = D.STYLOBATE_FRONT_Y - STEP_RUN
PORTICO_END_Y = D.BLOCK_ANTAE_FRONT_Y
FOOTING_PROJECTION = 0.24
FLANK_X = D.BLOCK_HALF_WIDTH + FOOTING_PROJECTION

JOINT = 0.008
BEDDING_DROP = 0.022
APRON_INNER = [(-0.72, 0.028), (0.42, 0.022)]
APRON_OUTER = [(0.42, 0.022), (1.085, 0.018), (1.10, 0.012)]
GUTTER = [(1.10, 0.012), (1.14, -0.010), (1.20, -0.034), (1.28, -0.050), (1.37, -0.055), (1.46, -0.050), (1.54, -0.034), (1.60, -0.010), (1.64, 0.012)]
KERB = [(1.64, 0.012), (1.655, 0.018), (1.93, 0.018), (1.95, 0.010), (1.955, -0.030)]
COBBLE_EDGE = 1.93


def _circle_y(x, r):
    return math.sqrt(r * r - x * x)


def _azimuth(x, y):
    return math.degrees(math.atan2(x, -y)) % 360.0


def outline_sections(d):
    """Line and arc sections of the outline at offset d. Lines: two points. Arcs: radius and two azimuths."""
    px, front, end = PORTICO_X + d, PORTICO_Y - d, PORTICO_END_Y + d
    bx, r = FLANK_X + d, D.DRUM_R + d
    tx, back = D.BUTTRESS_HALF_WIDTH + d, D.BUTTRESS_BACK_Y + d
    foot, heel = -_circle_y(bx, r), _circle_y(tx, r)
    right = [
        ((px, front), (px, end)),
        ((px, end), (bx, end)),
        ((bx, end), (bx, foot)),
        (r, _azimuth(bx, foot), _azimuth(tx, heel)),
        ((tx, heel), (tx, back)),
    ]
    left = [_mirrored(s) for s in reversed(right)]
    return [((-px, front), (px, front)), *right, ((tx, back), (-tx, back)), *left]


def _mirrored(section):
    if len(section) == 3:
        r, a0, a1 = section
        return r, 360.0 - a1, 360.0 - a0
    (x0, y0), (x1, y1) = section
    return (-x1, y1), (-x0, y0)


def section_point(section, t):
    if len(section) == 3:
        r, a0, a1 = section
        p = kit.polar(r, a0 + (a1 - a0) * t)
        return p.x, p.y
    (x0, y0), (x1, y1) = section
    return x0 + (x1 - x0) * t, y0 + (y1 - y0) * t


def section_length(section):
    if len(section) == 3:
        return section[0] * math.radians(section[2] - section[1])
    return math.dist(*section)


def outline_points(d, spacing=0.6):
    points = []
    for section in outline_sections(d):
        count = max(1, math.ceil(section_length(section) / spacing)) if len(section) == 3 else 1
        points += [section_point(section, k / count) for k in range(count)]
    return points


def slab_breaks(length, pitch, rng):
    count = max(1, round(length / pitch))
    inner = [(k + rng.uniform(-0.2, 0.2)) / count for k in range(1, count)]
    return [0.0, *inner, 1.0]


def loft_slab(mb, rows, t0, t1, columns, mat, rng, flat):
    """rows: (section, height) per profile point. UV u follows the slab chord, v follows the profile."""
    ts = [t0 + (t1 - t0) * k / columns for k in range(columns + 1)]
    grid = [[Vector((*section_point(section, t), D.Z_PIAZZA + z)) for t in ts] for section, z in rows]
    origin, along = grid[0][0], (grid[0][-1] - grid[0][0]).normalized()
    du, dv = rng.uniform(0, 3), rng.uniform(0, 3)
    us = [[(p - origin).dot(along) + du for p in row] for row in grid]
    run, vs = dv, []
    for k, row in enumerate(grid):
        if k:
            run += abs((row[0] - grid[k - 1][0]).cross(along).length)
        across = [(p - row[0]).cross(along).z if flat else 0.0 for p in row]
        vs.append([run + a for a in across])
    mb.grid(grid, us, vs, mat, flip=True)


def slab_band(mb, profile, pitch, rng):
    """One course of slabs around the whole building with open joints."""
    d_first, d_last = profile[0][0] + JOINT / 2, profile[-1][0] - (JOINT / 2 if profile is not KERB else 0)
    ds = [d_first, *(d for d, _ in profile[1:-1]), d_last]
    offsets = [outline_sections(d) for d in ds]
    for index, reference in enumerate(offsets[0]):
        length = section_length(reference)
        curved = len(reference) == 3
        breaks = slab_breaks(length, pitch, rng)
        trim = JOINT / 2 / length
        rows = [(sections[index], z) for sections, (_, z) in zip(offsets, profile)]
        for t0, t1 in zip(breaks, breaks[1:]):
            loft_slab(mb, rows, t0 + trim, t1 - trim, 3 if curved else 1, SLAB, rng, curved)


def bedding(mb, rng):
    profile = [*APRON_INNER, *APRON_OUTER[1:], *GUTTER[1:], *KERB[1:3]]
    offsets = [outline_sections(d) for d, _ in profile]
    for index, reference in enumerate(offsets[0]):
        curved = len(reference) == 3
        count = math.ceil(section_length(reference) / 3.0)
        rows = [(sections[index], z - BEDDING_DROP) for sections, (_, z) in zip(offsets, profile)]
        for k in range(count):
            loft_slab(mb, rows, k / count, (k + 1) / count, 6 if curved else 1, BEDDING, rng, curved)


def surround():
    rng = random.Random(27)
    mb = kit.MeshBuilder("SiteApron")
    slab_band(mb, APRON_INNER, 1.45, rng)
    slab_band(mb, APRON_OUTER, 1.15, rng)
    slab_band(mb, GUTTER, 1.30, rng)
    slab_band(mb, KERB, 1.05, rng)
    bedding(mb, rng)
    mb.to_object(COLLECTION)


def inside(polygon, x, y):
    hit = False
    for (x0, y0), (x1, y1) in zip(polygon, polygon[1:] + polygon[:1]):
        if (y0 > y) != (y1 > y) and x < x0 + (y - y0) * (x1 - x0) / (y1 - y0):
            hit = not hit
    return hit


def cobble_triangles(opening):
    """Constrained triangulation of the piazza: patch lines and the building outline are all edges."""
    reach = math.floor(HALF_SIZE / COBBLE_PATCH)
    lines = [-HALF_SIZE, *(k * COBBLE_PATCH for k in range(-reach, reach + 1)), HALF_SIZE]
    verts, edges = [], []
    for v in lines:
        for start, end in [((v, -HALF_SIZE), (v, HALF_SIZE)), ((-HALF_SIZE, v), (HALF_SIZE, v))]:
            edges.append((len(verts), len(verts) + 1))
            verts += [Vector(start), Vector(end)]
    base, count = len(verts), len(opening)
    verts += [Vector(p) for p in opening]
    edges += [(base + k, base + (k + 1) % count) for k in range(count)]
    points, _, triangles, *_ = delaunay_2d_cdt(verts, edges, [], 0, 1e-5)
    for triangle in triangles:
        corners = [points[k] for k in triangle]
        centre = sum(corners, Vector((0, 0))) / 3
        if not inside(opening, centre.x, centre.y):
            yield corners, centre


def cobbles():
    mb = kit.MeshBuilder("SiteCobbles")
    for corners, centre in cobble_triangles(outline_points(COBBLE_EDGE)):
        patch = math.floor(centre.x / COBBLE_PATCH), math.floor(centre.y / COBBLE_PATCH)
        rng = random.Random(patch[0] * 1009 + patch[1])
        c, s = rng.choice([(1, 0), (0, 1), (-1, 0), (0, -1)])
        du, dv = rng.randrange(17) * COBBLE_STONE, rng.randrange(17) * COBBLE_STONE
        uvs = [(c * p.x + s * p.y + du, c * p.y - s * p.x + dv) for p in corners]
        clockwise = (corners[1] - corners[0]).cross(corners[2] - corners[0]) < 0
        mb.face([(p.x, p.y, D.Z_PIAZZA) for p in corners], uvs, COBBLE, flip=clockwise)
    mb.to_object(COLLECTION)


def build():
    surround()
    cobbles()
