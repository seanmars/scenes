"""Tools of the St Joseph chapel: wall frames of the bay, placement, inlaid breccia, horizontal faces.

Bay plan: x to the viewer's right, y outward from the centre of the rotunda. Wall coordinates: s to the right, z up, d toward the viewer.
"""

import math
import random
from functools import partial

import numpy as np
from mathutils import Matrix, Vector
from mathutils.geometry import tessellate_polygon

import dims as D
from parts import cladding as cl
from parts.fit_kit import put_in_bay, signed_area

COLLECTION = "FitEastJoseph"
CHAPEL, ASSUMPTION = 315.0, 337.5
ROMAN = "pala.ttf"

WHITE, WEATHERED, GREY, BIGIO = "marble_white", "marble_weathered", "marble_grey_veined", "marble_bigio"
IVORY, FIOR = "marble_pavonazzetto_shaft", "marble_fior_pesco"
GIALLO, GIALLO_SHAFT, SENESE = "marble_giallo", "marble_giallo_shaft", "marble_giallo_senese"
GREEN, VIOLET, DARK_BRECCIA = "marble_green", "marble_portasanta", "marble_africano_panel"
ROSSO, PORPHYRY, STUCCO = "marble_rosso", "porphyry_plain", "stucco_white"
GILT, OLD_GILT, BRONZE, IRON = "gilt_bronze", "gilt_bronze_aged", "bronze_dark", "iron_dark"

EDGE_JOINT = 0.0012
BACK_R = D.EXEDRA_TRAPEZOID_BACK_R
BACK = cl.concave(BACK_R, step=0.35)
BACK_HALF = 4.56
SIDE_NEAR, SIDE_FAR = 22.72, 25.16
SIDE_HALF = (SIDE_FAR - SIDE_NEAR) / 2
WALL_D = 0.030
FINER = {VIOLET: 2.2, DARK_BRECCIA: 2.2, FIOR: 1.7, GREEN: 1.8, "marble_breccia_violet": 2.4}

put = partial(put_in_bay, COLLECTION)


def _side_surface(side):
    angle = math.radians(D.EXEDRA_HALF_ANGLE)
    outward = Vector((side * math.sin(angle), math.cos(angle)))
    away = Vector((side * math.cos(angle), -math.sin(angle)))
    middle = outward * ((SIDE_NEAR + SIDE_FAR) / 2) + away * 0.15
    return cl.flat((*middle, 0), (*(outward * -side), 0))


LEFT, RIGHT = _side_surface(-1), _side_surface(1)


def fine_grained(mb):
    """Brings the clasts of the breccias to the small size that they have in this chapel."""
    corner = 0
    for face, slot in zip(mb.faces, mb.face_slots):
        factor = FINER.get(mb.slots[slot], 1.0)
        if factor != 1.0:
            mb.uvs[corner:corner + len(face)] = [(u * factor, v * factor) for u, v in mb.uvs[corner:corner + len(face)]]
        corner += len(face)
    return mb


def clipped(polygon, normal, limit):
    """Part of a convex polygon with p . normal <= limit."""
    values = [p[0] * normal[0] + p[1] * normal[1] - limit for p in polygon]
    out = []
    for i, (p, a) in enumerate(zip(polygon, values)):
        q, b = polygon[(i + 1) % len(polygon)], values[(i + 1) % len(polygon)]
        if a <= 0:
            out.append(p)
        if (a < 0 < b) or (b < 0 < a):
            t = a / (a - b)
            out.append((p[0] + t * (q[0] - p[0]), p[1] + t * (q[1] - p[1])))
    return out


def rounded(polygon):
    share = 0.13
    cut = []
    for p, q in zip(polygon, polygon[1:] + polygon[:1]):
        cut.append((p[0] + share * (q[0] - p[0]), p[1] + share * (q[1] - p[1])))
        cut.append((q[0] - share * (q[0] - p[0]), q[1] - share * (q[1] - p[1])))
    return cut


def _pebbles(outline, sizes, rng):
    """Stones of falling size thrown into the gaps between the larger ones: (x, y, radius)."""
    (x0, y0), (x1, y1) = (tuple(f(p[k] for p in outline) for k in (0, 1)) for f in (min, max))
    stones = []
    for radius, share in sizes:
        for _ in range(max(1, round((x1 - x0) * (y1 - y0) * share / (math.pi * radius**2)))):
            for _ in range(12):
                x, y, r = rng.uniform(x0, x1), rng.uniform(y0, y1), radius * rng.uniform(0.75, 1.25)
                if all((x - a) ** 2 + (y - b) ** 2 > (0.72 * (r + c)) ** 2 for a, b, c in stones):
                    stones.append((x, y, r))
                    break
    return stones


def _cells(outline, stones, vein, rng):
    """Power diagram of the stones. Yields the whole cell and the stone inside it, shrunk by half a vein."""
    points, field = np.array(stones), outline
    for p, q in zip(outline, outline[1:] + outline[:1]):
        length = math.dist(p, q)
        normal = ((q[1] - p[1]) / length, (p[0] - q[0]) / length)
        field = clipped(field, normal, p[0] * normal[0] + p[1] * normal[1] - EDGE_JOINT)
    for x, y, r in stones:
        gap = vein * rng.uniform(0.35, 1.0)
        distance = np.hypot(points[:, 0] - x, points[:, 1] - y)
        cell, stone = outline, field
        for j in np.argsort(distance)[1:26]:
            length = distance[j]
            normal = ((points[j, 0] - x) / length, (points[j, 1] - y) / length)
            limit = x * normal[0] + y * normal[1] + (length**2 + r**2 - points[j, 2] ** 2) / (2 * length)
            cell = clipped(cell, normal, limit)
            stone = clipped(stone, normal, limit - gap)
            if len(cell) < 3:
                break
        if len(cell) >= 3 and signed_area(cell) > 1e-5:
            yield cell, stone if len(stone) >= 3 and signed_area(stone) > 1.2 * gap**2 else None


def inlay(mb, surface, rect, d, sizes, vein, stones, ground, seed, mirrored=False, grain=(1.0, 0.0)):
    """Painted or inlaid breccia as one flat skin: cut stones in a net of veins.

    mirrored: book-matched about the middle. grain: how much longer the stones are than wide, and the direction in degrees.
    """
    rng = random.Random(seed)
    s0, s1, z0, z1 = rect
    middle = (s0 + s1) / 2
    outline = [(s0, z0), (middle if mirrored else s1, z0), (middle if mirrored else s1, z1), (s0, z1)]
    turn = Matrix.Rotation(math.radians(grain[1]), 2)
    lay = Matrix.Diagonal((1 / math.sqrt(grain[0]), math.sqrt(grain[0]))) @ turn.transposed()
    back = lay.inverted()
    outline = [tuple(lay @ Vector(p)) for p in outline]
    for cell, stone in _cells(outline, _pebbles(outline, sizes, rng), vein, rng):
        loops = [[tuple(back @ Vector(p)) for p in loop] for loop in (cell, stone and rounded(stone)) if loop]
        mat, offset = rng.choice(stones), (rng.uniform(0, 3), rng.uniform(0, 3))
        for flip in (False, True) if mirrored else (False,):
            placed = [[(2 * middle - s, z) for s, z in loop] for loop in loops] if flip else loops
            _net(mb, surface, d, placed, ground, flip, (s0, z0))
            if len(placed) > 1:
                mb.face([surface.point(*p, d) for p in placed[1]], [(s + offset[0], z + offset[1]) for s, z in placed[1]], mat, flip)


def _net(mb, surface, d, loops, mat, flip, origin):
    """Part of the vein net that belongs to one cell: the cell with the stone cut out."""
    plan = [Vector((*p, 0)) for loop in loops for p in loop]
    points = [surface.point(p.x, p.y, d) for p in plan]
    uvs = [(p.x - origin[0], p.y - origin[1]) for p in plan]
    if len(loops) == 1:
        mb.face(points, uvs, mat, flip)
        return
    for tri in tessellate_polygon([[Vector((*p, 0)) for p in loop] for loop in loops]):
        a, b, c = (plan[i] for i in tri)
        turn = (b - a).cross(c - a).z
        if abs(turn) < 1e-6:
            continue
        ids = tri if turn > 0 else tuple(reversed(tri))
        mb.face([points[i] for i in ids], [uvs[i] for i in ids], mat)


def lid(mb, points, z, mat, up=True):
    """Horizontal face over a plan outline listed counter-clockwise from above."""
    mb.polygon([(x, y, z) for x, y in points], mat, x_dir=(1, 0, 0), flip=not up)
