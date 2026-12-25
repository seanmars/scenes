"""Interior pavement at z = 0: rotunda, exedrae, apse and entrance passage.

Slabs are separate faces with open joints above a dark bedding plane. Plan points are (x, y); templates face azimuth 0 (-Y).
Panel (i, j) is centred on (i, j) * FLOOR_GRID_PITCH.
"""

import math
import random

from mathutils import Vector
from mathutils.geometry import tessellate_polygon

import dims as D
import kit

COLLECTION = "Floor"
JOINT = 0.003
QUARTER_JOINT = 0.0016
CRACK_WIDTH = 0.006
HAIRLINE = 0.0035
Z_MORTAR = -0.005
Z_BEDDING = -0.012
CLIP_R = D.ROTUNDA_R + 0.02
RING_OUTER_R = D.ROTUNDA_R + 0.40
ARC_STEP_DEG = 0.5

PITCH = D.FLOOR_GRID_PITCH
PANEL_HALF = D.FLOOR_PANEL / 2
BAND_HALF = (PITCH - D.FLOOR_PANEL) / 2
FRAME_WIDTH = 0.43
DISC_SEGMENTS = 96

PAVONAZZETTO, WHITE = "marble_pavonazzetto", "marble_white"
CREAM, MORTAR = "statue_marble", "marble_weathered"
GIALLO, GIALLO_SENESE, GIALLO_ROSA = "marble_giallo", "marble_giallo_senese", "marble_giallo_rosa"
PORPHYRY, ROSSO, STRIP_GRANITE = "porphyry_plain", "marble_rosso", "granite_grey"
GRANITE, GRANITE_CENTRE = "granite_floor", "granite_centre"
BRASS, DARK = "brass", "void_dark"

REPAIRS = {
    PORPHYRY: [(0.03, ROSSO)],
    GIALLO_SENESE: [(0.14, GIALLO)],
    GIALLO_ROSA: [(0.15, GIALLO_SENESE)],
    GIALLO: [(0.14, GIALLO_SENESE)],
    WHITE: [(0.30, CREAM)],
}
CRACKED_SHARE = 0.10
PATCHED_SHARE = 0.05

GIALLO_PANELS = {(0, 0): GIALLO, (-1, -3): GIALLO_ROSA, (-1, 1): GIALLO_ROSA, (0, -4): GIALLO_SENESE, (1, -3): GIALLO_SENESE, (0, -2): GIALLO_SENESE, (1, 1): GIALLO_SENESE}
GIALLO_CHOICE = [GIALLO_SENESE, GIALLO_SENESE, GIALLO_ROSA, GIALLO]

PALM = 0.215
DISC_PALMS_DEFAULT = 10.60
DISC_PALMS = {
    (-3, 3): 10.75, (3, 3): 9.25,
    (-4, 2): 10.62, (-2, 2): 10.33, (0, 2): 10.54, (2, 2): 10.88, (4, 2): 8.75,
    (-5, 1): 10.89, (-3, 1): 9.54, (-1, 1): 10.58, (1, 1): 9.50, (3, 1): 8.88, (5, 1): 10.75,
    (-4, 0): 10.71, (-2, 0): 10.50, (0, 0): 9.75, (2, 0): 10.67, (4, 0): 8.54,
    (-5, -1): 9.88, (-3, -1): 10.33, (-1, -1): 9.92, (1, -1): 10.75, (3, -1): 9.54, (5, -1): 8.92,
    (-4, -2): 10.67, (-2, -2): 10.00, (0, -2): 10.38, (2, -2): 10.46, (4, -2): 8.71,
    (-3, -3): 9.54, (-1, -3): 10.58, (1, -3): 10.75, (3, -3): 10.71,
    (-2, -4): 10.67, (0, -4): 10.54, (2, -4): 10.71, (-1, -5): 10.50, (1, -5): 10.79,
}
PLAIN_PANEL_R = 21.0
LAST_PANEL = 5

DRAIN_PANELS = {(0, -1), (0, 1), (1, 0), (-1, 0)}
DRAIN_OFFSET = 0.082
DRAIN_HOLE = (0.032, 0.021)
PLATE_HOLE = (0.025, 0.0155)
PLATE_HOLE_Y = 0.046
PLATE_PROFILE = [(0.024, 0.0), (0.028, 0.018), (0.0275, 0.060), (0.0295, 0.077), (0.017, 0.080), (0.021, 0.098), (0.018, 0.112), (0.011, 0.115), (0.013, 0.126), (0.009, 0.138), (0.0, 0.152)]
VEIN_WIDTH = 0.040

EXEDRA_INLAY_D = (22.06, 22.84)
EXEDRA_INLAY_STATIONS = [-4.90, -4.05, -2.66, -0.90, 0.90, 2.66, 4.05, 4.90]
EXEDRA_THRESHOLD_D = 23.15
EXEDRA_FLOOR_HALF_WIDTH = 5.40
EXEDRA_FLOOR_BACK_D = 26.50
APSE_THRESHOLD_D = 22.20
APSE_THRESHOLD_HALF_WIDTH = 4.80
PASSAGE_ROW_D = (23.27, 23.27 + D.FLOOR_PANEL)
PASSAGE_DISC_R = 0.99
PASSAGE_SIDE_X = 3.60
PASSAGE_SIDE_FRAME = (0.365, 0.42)
PASSAGE_FLOOR_HALF_WIDTH = 4.25
DOOR_SILL_HALF_WIDTH = 3.30


def rect(x0, x1, y0, y1, gap=JOINT):
    g = gap / 2
    return [(x0 + g, y0 + g), (x1 - g, y0 + g), (x1 - g, y1 - g), (x0 + g, y1 - g)]


def arc(centre, r, start_deg, end_deg, segments):
    return kit.arc_points(centre[0], centre[1], r, start_deg, end_deg, segments)


def oval(centre, radii, turn_deg, grow=0.0):
    c, s = math.cos(math.radians(turn_deg)), math.sin(math.radians(turn_deg))
    points = []
    for k in range(16):
        a = math.pi * k / 8
        x, y = (radii[0] + grow) * math.cos(a), (radii[1] + grow) * math.sin(a)
        points.append((centre[0] + c * x - s * y, centre[1] + s * x + c * y))
    return points


def edges(polygon):
    return list(zip(polygon, polygon[1:] + polygon[:1]))


def area(polygon):
    return sum(p[0] * q[1] - q[0] * p[1] for p, q in edges(polygon)) / 2


def between(p, q, t):
    return p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t


def clip_half_plane(polygon, normal, limit):
    """Part of a convex polygon where point . normal <= limit."""
    out = []
    for p, q in edges(polygon):
        dp = p[0] * normal[0] + p[1] * normal[1] - limit
        dq = q[0] * normal[0] + q[1] * normal[1] - limit
        if dp <= 0:
            out.append(p)
        if (dp < 0 < dq) or (dq < 0 < dp):
            out.append(between(p, q, dp / (dp - dq)))
    return out


def clip_corners(polygon, corners):
    (x0, y0), (x1, y1) = corners[0], corners[2]
    for normal, limit in (((-1, 0), -x0), ((1, 0), x1), ((0, -1), -y0), ((0, 1), y1)):
        polygon = clip_half_plane(polygon, normal, limit)
    return polygon


def _chord_inside(p, q, r):
    dx, dy = q[0] - p[0], q[1] - p[1]
    a = dx * dx + dy * dy
    b = p[0] * dx + p[1] * dy
    root = b * b - a * (p[0] ** 2 + p[1] ** 2 - r * r)
    if a < 1e-14 or root <= 0:
        return None
    t0, t1 = max((-b - math.sqrt(root)) / a, 0.0), min((-b + math.sqrt(root)) / a, 1.0)
    if t1 - t0 < 1e-9:
        return None
    return between(p, q, t0), between(p, q, t1)


def _arc_between(p, q, r):
    a0 = math.degrees(math.atan2(p[1], p[0]))
    a1 = a0 + (math.degrees(math.atan2(q[1], q[0])) - a0) % 360.0
    k = math.floor(a0 / ARC_STEP_DEG) + 1
    points = []
    while k * ARC_STEP_DEG < a1 - 1e-6:
        t = math.radians(k * ARC_STEP_DEG)
        points.append((r * math.cos(t), r * math.sin(t)))
        k += 1
    return points


def clip_rotunda(polygon):
    """Part of a counter-clockwise convex polygon inside the rotunda clipping circle."""
    if all(math.hypot(*p) <= CLIP_R for p in polygon):
        return polygon
    chords = [_chord_inside(p, q, CLIP_R) for p, q in edges(polygon)]
    chords = [c for c in chords if c]
    out = []
    for (start, end), (following, _) in edges(chords):
        out += [start, end]
        if math.dist(end, following) > 1e-7:
            out += _arc_between(end, following, CLIP_R)
    return out


def without_repeats(polygon):
    kept = [p for p, q in zip(polygon, polygon[-1:] + polygon[:-1]) if math.dist(p, q) > 2e-4]
    return kept if len(kept) >= 3 else []


def inset(polygon, amount):
    out = []
    for before, p, after in zip(polygon[-1:] + polygon[:-1], polygon, polygon[1:] + polygon[:1]):
        ax, ay, bx, by = p[0] - before[0], p[1] - before[1], after[0] - p[0], after[1] - p[1]
        la, lb = math.hypot(ax, ay), math.hypot(bx, by)
        nx, ny = -ay / la - by / lb, ax / la + bx / lb
        scale = amount * 2 / max(nx * nx + ny * ny, 0.8)
        out.append((p[0] + nx * scale, p[1] + ny * scale))
    return out


def contains(polygon, point, margin):
    """Whether the point lies inside the polygon and at least margin away from its edges."""
    x, y = point
    inside = False
    for p, q in edges(polygon):
        if (p[1] > y) != (q[1] > y) and x < p[0] + (y - p[1]) / (q[1] - p[1]) * (q[0] - p[0]):
            inside = not inside
        dx, dy = q[0] - p[0], q[1] - p[1]
        t = ((x - p[0]) * dx + (y - p[1]) * dy) / (dx * dx + dy * dy)
        if math.dist(point, between(p, q, min(max(t, 0.0), 1.0))) < margin:
            return False
    return inside


def smoothed(points):
    """One round of corner cutting; the ends stay."""
    cuts = [between(p, q, t) for p, q in zip(points, points[1:]) for t in (0.25, 0.75)]
    return [points[0], *cuts[1:-1], points[-1]]


def crack_path(p, q, rng, step=0.10, amplitude=0.035):
    """Inner points of a wandering crack from p to q."""
    length = math.dist(p, q)
    count = max(3, round(length / step))
    nx, ny = -(q[1] - p[1]) / length, (q[0] - p[0]) / length
    drift, path = 0.0, []
    for k in range(1, count):
        t = k / count
        drift = 0.72 * drift + rng.uniform(-amplitude, amplitude)
        sway = drift * min(1.0, 4 * t, 4 * (1 - t))
        x, y = between(p, q, t)
        path.append((x + nx * sway, y + ny * sway))
    return smoothed([p, *path, q])[1:-1]


def split(polygon, i, j, path):
    """Both sides of a path that runs from vertex i to vertex j."""
    if i > j:
        i, j, path = j, i, path[::-1]
    return [polygon[i:j + 1] + path[::-1], polygon[j:] + polygon[:i + 1] + path]


def fracture(polygon, rng):
    """Two parts of a polygon on both sides of a random crack, or None when no crack fits."""
    whole = area(polygon)
    for _ in range(40):
        i, j = rng.sample(range(len(polygon)), 2)
        path = crack_path(polygon[i], polygon[j], rng)
        if len(path) < 4 or not all(contains(polygon, p, 0.02) for p in path[1:-1]):
            continue
        parts = split(polygon, i, j, path)
        if min(area(part) for part in parts) > 0.12 * whole:
            return parts
    return None


def shattered(outline, cracks, width, rng):
    pieces = [outline]
    for _ in range(cracks):
        largest = max(pieces, key=area)
        if parts := fracture(largest, rng):
            pieces.remove(largest)
            pieces += parts
    return [inset(piece, width / 2) for piece in pieces]


def broken_slab(outline, rng, start_t, opposite):
    """Four-cornered slab with one crack from a long side to the opposite or the next side."""
    first = 0 if math.dist(outline[0], outline[1]) >= math.dist(outline[1], outline[2]) else 1
    last = first + (2 if opposite else 1)
    end_t = min(max(1 - start_t + rng.uniform(-0.12, 0.12), 0.1), 0.9)
    start, end = (between(outline[k % 4], outline[(k + 1) % 4], t) for k, t in ((first, start_t), (last, end_t)))
    polygon = []
    for k, corner in enumerate(outline):
        polygon += [corner] + [start] * (k == first) + [end] * (k == last % 4)
    parts = split(polygon, polygon.index(start), polygon.index(end), crack_path(start, end, rng))
    return [inset(part, CRACK_WIDTH / 2) for part in parts]


def corner_repair(outline, rng):
    """Slab without one corner, and the rectangular patch that fills it."""
    k = rng.randrange(4)
    corner = outline[k]
    a, b = (between(corner, side, min(rng.uniform(0.15, 0.45) / math.dist(corner, side), 0.6)) for side in (outline[k - 1], outline[(k + 1) % 4]))
    middle = a[0] + b[0] - corner[0], a[1] + b[1] - corner[1]
    return outline[:k] + [a, middle, b] + outline[k + 1:], inset([corner, b, middle, a], 0.8 * JOINT)


def mirrored(grain, x=None, y=None):
    """Book-matched placement: the same stone turned over about a joint at x or y."""
    return lambda p: grain((p[0] if x is None else 2 * x - p[0], p[1] if y is None else 2 * y - p[1]))


def quartered(grain, cx, cy):
    """Four slabs opened like a book around (cx, cy)."""
    return lambda p: grain((abs(p[0] - cx), abs(p[1] - cy)))


class Paver:
    def __init__(self, name, seed, clip=None):
        self.mb = kit.MeshBuilder(name)
        self.rng = random.Random(seed)
        self.clip = clip or (lambda polygon: polygon)

    def grain(self, turn=None):
        """Random placement of a slab in its stone: plan point to texture metres."""
        turn = (self.rng.randrange(4) * 90 if turn is None else turn) + self.rng.uniform(-6, 6)
        c, s = math.cos(math.radians(turn)), math.sin(math.radians(turn))
        du, dv, scale = self.rng.uniform(0, 3), self.rng.uniform(0, 3), self.rng.uniform(0.75, 1.35)
        return lambda p: (scale * (c * p[0] + s * p[1]) + du, scale * (c * p[1] - s * p[0]) + dv)

    def stone(self, mat):
        roll = self.rng.random()
        for share, other in REPAIRS.get(mat, []):
            if roll < share:
                return other
        return mat

    def slab(self, pieces, mat, grain=None, z=0.0):
        grain, size = grain or self.grain(), kit.SIZE_M[mat]
        for piece in pieces:
            clipped = without_repeats(self.clip(piece))
            if clipped and area(clipped) > 1e-7:
                uvs = [grain(point) for point in clipped]
                du, dv = (math.floor(value / size) * size for value in uvs[0])
                self.mb.face([(x, y, z) for x, y in clipped], [(u - du, v - dv) for u, v in uvs], mat)

    def tile(self, x0, x1, y0, y1, mat, grain=None):
        """One worn slab: sound, cracked or with a patched corner."""
        outline, stone, grain = rect(x0, x1, y0, y1), self.stone(mat), grain or self.grain()
        roll = self.rng.random()
        if roll > CRACKED_SHARE + PATCHED_SHARE or min(x1 - x0, y1 - y0) < 0.35 or self.clip(outline) != outline:
            self.slab([outline], stone, grain)
        elif roll < CRACKED_SHARE:
            self.slab(broken_slab(outline, self.rng, self.rng.uniform(0.2, 0.8), self.rng.random() < 0.65), stone, grain)
        else:
            rest, patch = corner_repair(outline, self.rng)
            self.slab([rest], stone, grain)
            self.slab([patch], mat)

    def strip(self, x0, x1, y0, y1, mat, longest=2.0):
        """Rectangle cut across its long side into slabs of irregular length."""
        along_x = x1 - x0 >= y1 - y0
        start, end = (x0, x1) if along_x else (y0, y1)
        for a, b in self.cuts(start, end, longest):
            self.tile(a, b, y0, y1, mat) if along_x else self.tile(x0, x1, a, b, mat)

    def cuts(self, start, end, longest):
        count = max(1, math.ceil((end - start) / longest - 1e-6))
        pitch = (end - start) / count
        inner = [start + pitch * (k + self.rng.uniform(-0.17, 0.17)) for k in range(1, count)]
        stations = [start, *inner, end]
        return list(zip(stations, stations[1:]))

    def wedge(self, centre, r0, r1, a0, a1, mat, step=4.0):
        g = JOINT / 2
        inner_r, outer_r = r0 + g if r0 > 0 else 0.0, r1 - g
        outer_trim = math.degrees(g / outer_r)
        inner_trim = math.degrees(g / inner_r) if inner_r > 0 else 0.0
        count = max(1, math.ceil((a1 - a0) / step))
        outer = arc(centre, outer_r, a0 + outer_trim, a1 - outer_trim, count)
        if r0 <= 0:
            self.slab([[centre, p, q] for p, q in zip(outer, outer[1:])], mat)
            return
        inner = arc(centre, inner_r, a0 + inner_trim, a1 - inner_trim, count)
        self.slab([[inner[k], outer[k], outer[k + 1], inner[k + 1]] for k in range(count)], mat)

    def pierced(self, outline, holes, radii, mat, grain, worn):
        """Slab with oval drain holes (centre, turn): a worn rim, a short shaft and a dark bottom."""
        rims = [oval(centre, radii, turn, worn) for centre, turn in holes]
        loops = [outline, *rims]
        flat = [p for loop in loops for p in loop]
        triangles = [[flat[i] for i in ids] for ids in tessellate_polygon([[Vector((*p, 0)) for p in loop] for loop in loops])]
        self.slab([t if area(t) > 0 else t[::-1] for t in triangles], mat, grain)
        for (centre, turn), rim in zip(holes, rims):
            hole = oval(centre, radii, turn)
            low, floor = -0.5 * worn, Z_BEDDING + 0.001
            for (p, q), (rp, rq) in zip(edges(hole), edges(rim)):
                self.mb.face([(*rp, 0), (*rq, 0), (*q, low), (*p, low)], [grain(v) for v in (rp, rq, q, p)], mat)
                run = math.dist(p, q)
                self.mb.face([(*p, low), (*q, low), (*q, floor), (*p, floor)], [(0, 0), (run, 0), (run, floor), (0, floor)], DARK)
            self.mb.polygon(level(hole, floor), DARK)


def level(points, z):
    return [(x, y, z) for x, y in points]


def square_point(angle_deg, half):
    c, s = math.cos(math.radians(angle_deg)), math.sin(math.radians(angle_deg))
    scale = half / max(abs(c), abs(s))
    return c * scale, s * scale


def surround_slabs(rng, r):
    """Cuts of the giallo square around a disc: two full strips with the sides between them."""
    h, low, high = PANEL_HALF, -r * rng.uniform(0.55, 0.85), r * rng.uniform(0.55, 0.85)
    slabs = [(-h, 0, low, high), (0, h, low, high)]
    for v0, v1 in ((-h, low), (high, h)):
        stations = [-h, *sorted(rng.uniform(-0.75, 0.75) * h for _ in range(rng.choice([0, 1, 1, 2]))), h]
        slabs += [(u0, u1, v0, v1) for u0, u1 in zip(stations, stations[1:])]
    return [(v0, v1, u0, u1) for u0, u1, v0, v1 in slabs] if rng.random() < 0.5 else slabs


def surround(paver, cx, cy, r, giallo):
    h, step = PANEL_HALF, 360 / DISC_SEGMENTS
    angles = [k * step for k in range(DISC_SEGMENTS + 1)]
    inner = arc((cx, cy), r + JOINT / 2, 0, 360, DISC_SEGMENTS)
    outer = [(cx + x, cy + y) for x, y in (square_point(a, h) for a in angles)]
    wedges = [[inner[k], outer[k], outer[k + 1], inner[k + 1]] for k in range(DISC_SEGMENTS)]
    if giallo == GIALLO_ROSA or paver.rng.random() < 0.25:
        grain = quartered(paver.grain(45 if giallo == GIALLO_ROSA else None), cx, cy)
        slabs = [(x, x + h, y, y + h, giallo, grain) for x in (-h, 0) for y in (-h, 0)]
    else:
        turn = paver.rng.choice([0, 90])
        slabs = [(*cut, paver.stone(giallo), paver.grain(turn)) for cut in surround_slabs(paver.rng, r)]
    for x0, x1, y0, y1, mat, grain in slabs:
        corners = rect(cx + x0, cx + x1, cy + y0, cy + y1)
        paver.slab([clip_corners(wedge, corners) for wedge in wedges], mat, grain)


def disc(paver, cx, cy, r, mat):
    outline = arc((cx, cy), r - JOINT / 2, 0, 360, DISC_SEGMENTS)[:-1]
    cracks, width = (paver.rng.randint(5, 11), HAIRLINE) if mat == PORPHYRY else (paver.rng.choice([0, 2, 3, 4]), CRACK_WIDTH)
    paver.slab(shattered(outline, cracks, width, paver.rng), mat)
    if mat == PORPHYRY:
        paver.slab([outline], MORTAR, z=Z_MORTAR)


def vein_line(offset, r):
    """Edge of the reddish vein in one quarter of the centre disc, from the joint to the rim."""
    points, y = [], QUARTER_JOINT / 2
    while True:
        x = 0.29 + 0.30 * y + 0.20 * y * y + offset
        if math.hypot(x, y) >= r:
            scale = r / math.hypot(x, y)
            return [*points, (x * scale, y * scale)]
        points.append((x, y))
        y += 0.05


def rim_between(p, q, r):
    a, b = (math.degrees(math.atan2(v[1], v[0])) for v in (p, q))
    return arc((0, 0), r, a, b, max(1, round((b - a) * DISC_SEGMENTS / 360)))[1:-1]


def centre_disc(paver, r):
    """Four book-matched quarters with a reddish vein in each, around the brass drain plate."""
    g, r = QUARTER_JOINT / 2, r - JOINT / 2
    left, right = vein_line(-VEIN_WIDTH / 2, r), vein_line(VEIN_WIDTH / 2, r)
    side, top = (math.sqrt(r * r - g * g), g), (g, math.sqrt(r * r - g * g))
    plate = [(x + 0.0015, max(y, g)) for x, y in PLATE_PROFILE[:-1]] + [(g, PLATE_PROFILE[-1][1] + 0.0015)]
    inner = [plate[0], *left, *rim_between(left[-1], top, r), top, *plate[:0:-1]]
    vein = [*right, *rim_between(right[-1], left[-1], r), *left[::-1]]
    outer = [right[0], side, *rim_between(side, right[-1], r), *right[:0:-1]]
    for mat, piece in ((GRANITE_CENTRE, inner), (PORPHYRY, vein), (GRANITE_CENTRE, outer)):
        grain = quartered(paver.grain(0), 0, 0)
        for sx, sy in ((1, 1), (-1, 1), (-1, -1), (1, -1)):
            points = [(sx * x, sy * y) for x, y in piece]
            paver.slab([points if sx * sy > 0 else points[::-1]], mat, grain)
    half = PLATE_PROFILE[:-1]
    outline = half + [PLATE_PROFILE[-1]] + [(-x, y) for x, y in half[::-1]]
    outline += [(-x, -y) for x, y in half[1:]] + [(0.0, -PLATE_PROFILE[-1][1])] + [(x, -y) for x, y in half[:0:-1]]
    paver.pierced(outline, [((0, PLATE_HOLE_Y), 90), ((0, -PLATE_HOLE_Y), 90)], PLATE_HOLE, BRASS, paver.grain(), 0.002)


def frame(paver, x0, x1, y0, y1, width_x, width_y):
    """Porphyry border; either the rails or the stiles run through the corners."""
    longest = paver.rng.choice([1.05, 1.6, 3.0])
    trim_x, trim_y = (0, width_y) if paver.rng.random() < 0.5 else (width_x, 0)
    for a, b in ((y0, y0 + width_y), (y1 - width_y, y1)):
        paver.strip(x0 + trim_x, x1 - trim_x, a, b, PORPHYRY, longest)
    for a, b in ((x0, x0 + width_x), (x1 - width_x, x1)):
        paver.strip(a, b, y0 + trim_y, y1 - trim_y, PORPHYRY, longest)


def field(paver, x0, x1, y0, y1):
    """Pavonazzetto inside a frame: whole, in book-matched halves or in three slabs."""
    layout = paver.rng.choice(["whole", "halves", "halves", "halves", "thirds"])
    if layout == "whole":
        paver.tile(x0, x1, y0, y1, PAVONAZZETTO)
    elif layout == "halves":
        joint, grain = (y0 + y1) / 2 + paver.rng.uniform(-0.03, 0.03), paver.grain()
        paver.tile(x0, x1, y0, joint, PAVONAZZETTO, grain)
        paver.tile(x0, x1, joint, y1, PAVONAZZETTO, mirrored(grain, y=joint))
    else:
        joint = y0 + (y1 - y0) * paver.rng.uniform(0.35, 0.65)
        paver.tile(x0, x1, y0, joint, PAVONAZZETTO)
        paver.strip(x0, x1, joint, y1, PAVONAZZETTO, 1.3)


def drained_field(paver, cx, cy, half):
    """Two cracked book-matched slabs with four oval holes that point to the middle of the group."""
    grain = paver.grain()
    for sy in (-1, 1):
        y0, y1 = sorted((cy, cy + sy * half))
        t = paver.rng.uniform(0.12, 0.26)
        parts = broken_slab(rect(cx - half, cx + half, y0, y1), paver.rng, t if sy > 0 else 1 - t, True)
        holes = [((cx + sx * DRAIN_OFFSET, cy + sy * DRAIN_OFFSET), 45 * sx * sy) for sx in (-1, 1)]
        for part in parts:
            inside = [h for h in holes if contains(part, h[0], 0.05)]
            placement = grain if sy < 0 else mirrored(grain, y=cy)
            paver.pierced(part, inside, DRAIN_HOLE, PAVONAZZETTO, placement, 0.007) if inside else paver.slab([part], PAVONAZZETTO, placement)


def panel(paver, i, j):
    cx, cy, h, q = i * PITCH, j * PITCH, PANEL_HALF, PANEL_HALF - FRAME_WIDTH
    if max(abs(i), abs(j)) > LAST_PANEL:
        paver.tile(cx - h, cx + h, cy - h, cy + h, PAVONAZZETTO)
        return
    if (i + j) % 2:
        frame(paver, cx - h, cx + h, cy - h, cy + h, FRAME_WIDTH, FRAME_WIDTH)
        drained_field(paver, cx, cy, q) if (i, j) in DRAIN_PANELS else field(paver, cx - q, cx + q, cy - q, cy + q)
        return
    giallo = GIALLO_PANELS.get((i, j)) or paver.rng.choice(GIALLO_CHOICE)
    if math.hypot(cx, cy) > PLAIN_PANEL_R:
        for y0, y1 in ((cy - h, cy), (cy, cy + h)):
            paver.strip(cx - h, cx + h, y0, y1, giallo, 1.6)
        return
    r = DISC_PALMS.get((i, j), DISC_PALMS_DEFAULT) * PALM / 2
    surround(paver, cx, cy, r, giallo)
    if i == j == 0:
        centre_disc(paver, r)
    else:
        disc(paver, cx, cy, r, GRANITE if ((i - j) // 2) % 2 else PORPHYRY)


def long_band(paver, i, reach):
    """Band parallel to the main axis; its slabs run through the crossings."""
    x = (i + 0.5) * PITCH
    stations = [-reach * PITCH]
    for j in range(-reach, reach + 1):
        stations += [j * PITCH + paver.rng.uniform(-0.55, 0.55), j * PITCH + PANEL_HALF]
        if paver.rng.random() < 0.25:
            stations.insert(-2, j * PITCH - PANEL_HALF)
    for y0, y1 in zip(stations, stations[1:]):
        if y1 > y0:
            paver.tile(x - BAND_HALF, x + BAND_HALF, y0, y1, PAVONAZZETTO)


def cross_band(paver, i, j):
    x0, x1, y = i * PITCH - PANEL_HALF, i * PITCH + PANEL_HALF, (j + 0.5) * PITCH
    if paver.rng.random() > 0.65:
        paver.strip(x0, x1, y - BAND_HALF, y + BAND_HALF, PAVONAZZETTO, paver.rng.choice([1.5, 1.05]))
        return
    joint, grain = i * PITCH + paver.rng.uniform(-0.05, 0.05), paver.grain(paver.rng.choice([0, 180]))
    paver.tile(x0, joint, y - BAND_HALF, y + BAND_HALF, PAVONAZZETTO, grain)
    paver.tile(joint, x1, y - BAND_HALF, y + BAND_HALF, PAVONAZZETTO, mirrored(grain, x=joint))


def openings():
    exedra = math.degrees(math.asin(EXEDRA_INLAY_STATIONS[-1] / CLIP_R))
    exedrae = [(a, exedra) for a in D.EXEDRA_TRAPEZOID_AZIMUTHS + D.EXEDRA_SEMICIRCULAR_AZIMUTHS]
    apse = (D.APSE_AZIMUTH, math.degrees(math.asin(APSE_THRESHOLD_HALF_WIDTH / CLIP_R)))
    entrance = (D.ENTRANCE_AZIMUTH, math.degrees(math.asin(PASSAGE_FLOOR_HALF_WIDTH / CLIP_R)))
    return sorted([*exedrae, apse, entrance])


def border_ring(paver):
    """White ring under the wall, between the openings. Azimuth 0 is polar angle -90."""
    spans = openings()
    for (a, half_a), (b, half_b) in zip(spans, spans[1:] + [(spans[0][0] + 360, spans[0][1])]):
        for start, end in paver.cuts(a + half_a, b - half_b, 4.0):
            paver.wedge((0, 0), CLIP_R + JOINT / 2, RING_OUTER_R, start - 90, end - 90, WHITE, step=ARC_STEP_DEG)


def rotunda():
    paver = Paver("FloorRotunda", 118, clip_rotunda)
    reach = math.ceil(CLIP_R / PITCH)
    for i in range(-reach, reach + 1):
        long_band(paver, i, reach)
        for j in range(-reach, reach + 1):
            panel(paver, i, j)
            cross_band(paver, i, j)
    paver.clip = lambda polygon: polygon
    border_ring(paver)
    paver.mb.to_object(COLLECTION)


def threshold(paver, half_width, depth, mat, longest):
    """Slabs between the rotunda circle and the chord y = -depth."""
    r, g = CLIP_R + JOINT, JOINT / 2
    for x0, x1 in paver.cuts(-half_width, half_width, longest):
        x0, x1 = x0 + g, x1 - g
        count = max(2, math.ceil((x1 - x0) / 0.19))
        xs = [x0 + (x1 - x0) * k / count for k in range(count + 1)]
        quads = []
        for a, b in zip(xs, xs[1:]):
            quads.append([(a, g - depth), (b, g - depth), (b, -math.sqrt(r * r - b * b)), (a, -math.sqrt(r * r - a * a))])
        paver.slab(quads, mat)


def colonnade_threshold(paver):
    """White marble with a grey granite inlay between the column plinths."""
    front, back = EXEDRA_INLAY_D
    half = EXEDRA_INLAY_STATIONS[-1]
    threshold(paver, half, front, WHITE, 1.9)
    for k, (x0, x1) in enumerate(zip(EXEDRA_INLAY_STATIONS, EXEDRA_INLAY_STATIONS[1:])):
        paver.tile(x0, x1, -back, -front, GRANITE if k % 2 else WHITE)
    paver.strip(-half, half, -EXEDRA_THRESHOLD_D, -back, WHITE, 1.9)


def concentric_field(paver, centre_d, radius, front_d, middle_mat):
    """Half-disc floor: pavonazzetto core, a ring of another stone, pavonazzetto border, cut by the threshold."""
    centre = (0.0, -centre_d)
    limit = -front_d - JOINT / 2
    paver.clip = lambda polygon: clip_half_plane(polygon, (0, 1), limit)
    core, middle = radius * 0.46, radius * 0.84
    for count, r0, r1, mat in [(3, 0.0, core, PAVONAZZETTO), (7, core, middle, middle_mat), (11, middle, radius + 0.35, PAVONAZZETTO)]:
        for k in range(count):
            paver.wedge(centre, r0, r1, 180 + 180 * k / count, 180 + 180 * (k + 1) / count, mat)
    paver.clip = lambda polygon: polygon


def exedrae():
    paver = Paver("FloorExedraTrapezoid", 45)
    colonnade_threshold(paver)
    for d0, d1 in paver.cuts(EXEDRA_THRESHOLD_D, EXEDRA_FLOOR_BACK_D, 1.15):
        paver.strip(-EXEDRA_FLOOR_HALF_WIDTH, EXEDRA_FLOOR_HALF_WIDTH, -d1, -d0, WHITE, 1.9)
    _place_around(paver, D.EXEDRA_TRAPEZOID_AZIMUTHS)
    paver = Paver("FloorExedraSemicircle", 90)
    colonnade_threshold(paver)
    concentric_field(paver, D.EXEDRA_SEMICIRCLE_CENTRE_R, D.EXEDRA_SEMICIRCLE_R, EXEDRA_THRESHOLD_D, STRIP_GRANITE)
    _place_around(paver, D.EXEDRA_SEMICIRCULAR_AZIMUTHS)


def _place_around(paver, azimuths):
    mesh = paver.mb.to_mesh()
    for azimuth in azimuths:
        kit.place(mesh, COLLECTION, (0, 0, 0), kit.facing(azimuth), name=f"{paver.mb.name}_{azimuth:03.0f}")


def apse():
    paver = Paver("FloorApse", 180)
    threshold(paver, APSE_THRESHOLD_HALF_WIDTH, APSE_THRESHOLD_D, WHITE, 1.7)
    concentric_field(paver, D.APSE_CENTRE_R, D.APSE_R, APSE_THRESHOLD_D, GIALLO)
    _place_around(paver, [D.APSE_AZIMUTH])


def passage():
    """One row of three panels between two plain strips, then the door sill."""
    paver = Paver("FloorPassage", 7)
    half, side, h = PASSAGE_FLOOR_HALF_WIDTH, PASSAGE_SIDE_X, PANEL_HALF
    front, back = PASSAGE_ROW_D
    door_back, door_front = -D.DOOR_WALL_Y[1], -D.DOOR_WALL_Y[0]
    threshold(paver, half, front, PAVONAZZETTO, 1.75)
    wx, wy = PASSAGE_SIDE_FRAME
    for x0, x1 in ((-side, -h), (h, side)):
        frame(paver, x0, x1, -back, -front, wx, wy)
        paver.tile(x0 + wx, x1 - wx, wy - back, -front - wy, PAVONAZZETTO)
    for x0, x1 in ((-half, -side), (side, half)):
        paver.strip(x0, x1, -back, -front, PAVONAZZETTO, 1.6)
    cy = -(front + back) / 2
    surround(paver, 0.0, cy, PASSAGE_DISC_R, GIALLO_SENESE)
    disc(paver, 0.0, cy, PASSAGE_DISC_R, GRANITE)
    paver.strip(-half, half, -door_back, -back, PAVONAZZETTO, 1.75)
    paver.strip(-DOOR_SILL_HALF_WIDTH, DOOR_SILL_HALF_WIDTH, -door_front, -door_back, WHITE, 2.3)
    paver.mb.to_object(COLLECTION)


def bedding():
    mb = kit.MeshBuilder("FloorBedding")
    outer_r, cut = 27.05, 26.0
    disc_outline = clip_half_plane(arc((0, 0), outer_r, 0, 360, 180)[:-1], (0, -1), cut)
    mb.polygon(level(disc_outline, Z_BEDDING), DARK, x_dir=(1, 0, 0))
    corridor = rect(-PASSAGE_FLOOR_HALF_WIDTH, PASSAGE_FLOOR_HALF_WIDTH, D.DOOR_WALL_Y[0], -cut, 0)
    mb.polygon(level(corridor, Z_BEDDING), DARK, x_dir=(1, 0, 0))
    mb.to_object(COLLECTION)


def build():
    rotunda()
    exedrae()
    apse()
    passage()
    bedding()
