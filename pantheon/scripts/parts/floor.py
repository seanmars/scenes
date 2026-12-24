"""Interior pavement at z = 0: rotunda, exedrae, apse and entrance passage.

Slabs are separate faces with open joints above a dark bedding plane. Plan points are (x, y); templates face azimuth 0 (-Y).
"""

import math
import random

import dims as D
import kit

COLLECTION = "Floor"
JOINT = 0.004
Z_BEDDING = -0.012
Z_SLOT_BOTTOM = -0.007
CLIP_R = 21.72
RING_OUTER_R = 22.10
ARC_STEP_DEG = 0.5

PANEL_HALF = D.FLOOR_PANEL / 2
BAND_HALF = (D.FLOOR_GRID_PITCH - D.FLOOR_PANEL) / 2
DISC_R = 1.32
DISC_SEGMENTS = 96
FRAME_WIDTH = 0.42
CRACK_WIDTH = 0.005
REPAIR_SHARE = 0.04

PAVONAZZETTO, GIALLO = "marble_pavonazzetto", "marble_giallo"
PORPHYRY, GRANITE = "porphyry_red", "granite_grey"
WHITE, DARK = "marble_white", "void_dark"

SLOT_LENGTH, SLOT_WIDTH = 0.060, 0.022
QUINCUNX = [(0.0, 0.0), (0.2, 0.2), (-0.2, 0.2), (-0.2, -0.2), (0.2, -0.2)]
DISC_SLOTS = [(-0.16, 0.0), (0.16, 0.0)]

EXEDRA_THRESHOLD_D = 23.15
EXEDRA_FLOOR_HALF_WIDTH = 5.40
EXEDRA_FLOOR_BACK_D = 26.50
EXEDRA_THRESHOLD_HALF_WIDTH = 4.90
APSE_THRESHOLD_D = 22.20
APSE_THRESHOLD_HALF_WIDTH = 4.80
PASSAGE_THRESHOLD_D = 22.90
PASSAGE_FLOOR_HALF_WIDTH = 4.25
DOOR_SILL_HALF_WIDTH = 3.30


def aged(rng):
    return WHITE if rng.random() < REPAIR_SHARE else PAVONAZZETTO


def rect(x0, x1, y0, y1, gap=JOINT):
    g = gap / 2
    return [(x0 + g, y0 + g), (x1 - g, y0 + g), (x1 - g, y1 - g), (x0 + g, y1 - g)]


def arc(centre, r, start_deg, end_deg, segments):
    return kit.arc_points(centre[0], centre[1], r, start_deg, end_deg, segments)


def clip_half_plane(polygon, normal, limit):
    """Part of a convex polygon where point . normal <= limit."""
    out = []
    for p, q in zip(polygon, polygon[1:] + polygon[:1]):
        dp = p[0] * normal[0] + p[1] * normal[1] - limit
        dq = q[0] * normal[0] + q[1] * normal[1] - limit
        if dp <= 0:
            out.append(p)
        if (dp < 0 < dq) or (dq < 0 < dp):
            t = dp / (dp - dq)
            out.append((p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t))
    return out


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
    return (p[0] + dx * t0, p[1] + dy * t0), (p[0] + dx * t1, p[1] + dy * t1)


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
    chords = [_chord_inside(p, q, CLIP_R) for p, q in zip(polygon, polygon[1:] + polygon[:1])]
    chords = [c for c in chords if c]
    out = []
    for (start, end), (following, _) in zip(chords, chords[1:] + chords[:1]):
        out += [start, end]
        if math.dist(end, following) > 1e-7:
            out += _arc_between(end, following, CLIP_R)
    return out


def without_repeats(polygon):
    kept = [p for p, q in zip(polygon, polygon[-1:] + polygon[:-1]) if math.dist(p, q) > 2e-4]
    return kept if len(kept) >= 3 else []


def area(polygon):
    return sum(p[0] * q[1] - q[0] * p[1] for p, q in zip(polygon, polygon[1:] + polygon[:1])) / 2


def inset(polygon, amount):
    out = []
    for before, p, after in zip(polygon[-1:] + polygon[:-1], polygon, polygon[1:] + polygon[:1]):
        ax, ay, bx, by = p[0] - before[0], p[1] - before[1], after[0] - p[0], after[1] - p[1]
        la, lb = math.hypot(ax, ay), math.hypot(bx, by)
        nx, ny = -ay / la - by / lb, ax / la + bx / lb
        scale = amount * 2 / max(nx * nx + ny * ny, 0.8)
        out.append((p[0] + nx * scale, p[1] + ny * scale))
    return out


def jagged_path(p, q, rng, step=0.09, amplitude=0.035):
    length = math.dist(p, q)
    count = max(3, round(length / step))
    nx, ny = -(q[1] - p[1]) / length, (q[0] - p[0]) / length
    drift, path = 0.0, []
    for k in range(1, count):
        t = k / count
        drift = 0.72 * drift + rng.uniform(-amplitude, amplitude)
        sway = drift * min(1.0, 4 * t, 4 * (1 - t))
        path.append((p[0] + (q[0] - p[0]) * t + nx * sway, p[1] + (q[1] - p[1]) * t + ny * sway))
    return path


def crack(polygon, i, j, rng):
    i, j = sorted((i, j))
    path = jagged_path(polygon[i], polygon[j], rng)
    return [polygon[i:j + 1] + path[::-1], polygon[j:] + polygon[:i + 1] + path]


class Paver:
    def __init__(self, name, seed, clip=None):
        self.mb = kit.MeshBuilder(name)
        self.rng = random.Random(seed)
        self.clip = clip or (lambda polygon: polygon)

    def slab(self, pieces, mat):
        turn = self.rng.randrange(4)
        du, dv = self.rng.uniform(0, 3), self.rng.uniform(0, 3)
        c, s = [(1, 0), (0, 1), (-1, 0), (0, -1)][turn]
        for piece in pieces:
            clipped = without_repeats(self.clip(piece))
            if not clipped or area(clipped) < 1e-5:
                continue
            uvs = [(c * x + s * y + du, c * y - s * x + dv) for x, y in clipped]
            self.mb.face([(x, y, 0.0) for x, y in clipped], uvs, mat)

    def tile(self, x0, x1, y0, y1, mat):
        self.slab([rect(x0, x1, y0, y1)], mat)

    def strip(self, x0, x1, y0, y1, mat, longest=2.0):
        """Rectangle cut across its long side into slabs of irregular length. Without mat: pavonazzetto with a few white repairs."""
        along_x = x1 - x0 >= y1 - y0
        start, end = (x0, x1) if along_x else (y0, y1)
        for a, b in self.cuts(start, end, longest):
            stone = mat or aged(self.rng)
            self.tile(a, b, y0, y1, stone) if along_x else self.tile(x0, x1, a, b, stone)

    def cuts(self, start, end, longest):
        count = max(1, math.ceil((end - start) / longest - 1e-6))
        pitch = (end - start) / count
        inner = [start + pitch * (k + self.rng.uniform(-0.17, 0.17)) for k in range(1, count)]
        edges = [start, *inner, end]
        return list(zip(edges, edges[1:]))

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

    def pierced(self, outline, slots, mat):
        turn = self.rng.choice([(1, 0, 0), (0, 1, 0)])
        offset = (self.rng.uniform(0, 3), self.rng.uniform(0, 3))
        self.mb.polygon(_level(outline, 0), mat, holes=[_level(s, 0) for s in slots], x_dir=turn, uv_offset=offset)
        for slot in slots:
            self.mb.polygon(_level(slot, Z_SLOT_BOTTOM), DARK)
            for p, q in zip(slot, slot[1:] + slot[:1]):
                length = math.dist(p, q)
                rim = [(*p, 0.0), (*q, 0.0), (*q, Z_SLOT_BOTTOM), (*p, Z_SLOT_BOTTOM)]
                self.mb.face(rim, [(0, 0), (length, 0), (length, Z_SLOT_BOTTOM), (0, Z_SLOT_BOTTOM)], mat)


def _level(points, z):
    return [(x, y, z) for x, y in points]


def slot_outline(cx, cy, along_x):
    r, reach = SLOT_WIDTH / 2, (SLOT_LENGTH - SLOT_WIDTH) / 2
    right = arc((reach, 0), r, -90, 90, 6)
    left = arc((-reach, 0), r, 90, 270, 6)
    points = right + left
    return [(cx + x, cy + y) if along_x else (cx - y, cy + x) for x, y in points]


def disc_pieces(cx, cy, rng):
    outline = arc((cx, cy), DISC_R, 0, 360, DISC_SEGMENTS)[:-1]
    if rng.random() < 0.2:
        return [inset(outline, JOINT / 2)]
    start = rng.randrange(DISC_SEGMENTS)
    first, second = crack(outline, start, (start + rng.randint(36, 60)) % DISC_SEGMENTS, rng)
    pieces = [first, second]
    if rng.random() < 0.65:
        larger = max(pieces, key=area)
        pieces.remove(larger)
        on_arc = [k for k, p in enumerate(larger) if abs(math.dist(p, (cx, cy)) - DISC_R) < 1e-6]
        on_crack = [k for k in range(len(larger)) if k not in on_arc]
        i = on_crack[len(on_crack) // 2 + rng.randint(-1, 1)]
        ordered = sorted(on_arc, key=lambda k: abs(math.dist(larger[k], larger[i])))
        j = min(ordered[: len(on_arc) * 3 // 4], key=lambda k: abs(_angle_to_chord(larger, i, k, on_crack) - 90))
        pieces += crack(larger, i, j, rng)
    return [inset(piece, CRACK_WIDTH / 2) for piece in pieces]


def _angle_to_chord(polygon, i, k, on_crack):
    a, b = polygon[on_crack[0]], polygon[on_crack[-1]]
    chord = math.atan2(b[1] - a[1], b[0] - a[0])
    ray = math.atan2(polygon[k][1] - polygon[i][1], polygon[k][0] - polygon[i][0])
    return math.degrees(abs((ray - chord + math.pi) % (2 * math.pi) - math.pi))


def square_point(angle_deg, half):
    c, s = math.cos(math.radians(angle_deg)), math.sin(math.radians(angle_deg))
    scale = half / max(abs(c), abs(s))
    return c * scale, s * scale


def spandrel(paver, cx, cy, quadrant):
    """One corner of the giallo square around a disc, as quads between the arc and the square edge."""
    g, count = JOINT / 2, DISC_SEGMENTS // 4
    base = quadrant * 90.0
    trim = math.degrees(g / DISC_R)
    angles = [base + trim + (90 - 2 * trim) * k / count for k in range(count + 1)]
    inner = arc((cx, cy), DISC_R + g, angles[0], angles[-1], count)
    outer = [square_point(a, PANEL_HALF - g) for a in angles]
    outer = [(cx + x, cy + y) for x, y in outer]
    paver.slab([[inner[k], outer[k], outer[k + 1], inner[k + 1]] for k in range(count)], GIALLO)


def disc_panel(paver, cx, cy, mat, central):
    for quadrant in range(4):
        spandrel(paver, cx, cy, quadrant)
    outline = arc((cx, cy), DISC_R - JOINT / 2, 0, 360, DISC_SEGMENTS)[:-1]
    if central:
        paver.pierced(outline, [slot_outline(x, y, False) for x, y in DISC_SLOTS], mat)
    elif math.hypot(cx, cy) + DISC_R < CLIP_R:
        paver.slab(disc_pieces(cx, cy, paver.rng), mat)
    else:
        paver.slab([outline], mat)


def framed_panel(paver, cx, cy):
    h, inner = PANEL_HALF, PANEL_HALF - FRAME_WIDTH
    longest = paver.rng.choice([1.4, 2.7, 2.7])
    paver.strip(cx - h, cx + inner, cy - h, cy - inner, PORPHYRY, longest)
    paver.strip(cx + inner, cx + h, cy - h, cy + inner, PORPHYRY, longest)
    paver.strip(cx - inner, cx + h, cy + inner, cy + h, PORPHYRY, longest)
    paver.strip(cx - h, cx - inner, cy - inner, cy + h, PORPHYRY, longest)
    layout = paver.rng.choice(["quarters", "halves", "halves", "whole"])
    if layout == "whole":
        paver.tile(cx - inner, cx + inner, cy - inner, cy + inner, PAVONAZZETTO)
        return
    split = paver.rng.uniform(-0.12, 0.12)
    for y0, y1 in [(cy - inner, cy + split), (cy + split, cy + inner)]:
        paver.strip(cx - inner, cx + inner, y0, y1, PAVONAZZETTO, 1.2 if layout == "quarters" else 3.0)


def panel(paver, i, j):
    cx, cy = i * D.FLOOR_GRID_PITCH, j * D.FLOOR_GRID_PITCH
    if (i + j) % 2:
        framed_panel(paver, cx, cy)
        return
    disc_panel(paver, cx, cy, GRANITE if ((i + j) // 2) % 2 else PORPHYRY, i == j == 0)


def crossing(paver, i, j):
    cx, cy = (i + 0.5) * D.FLOOR_GRID_PITCH, (j + 0.5) * D.FLOOR_GRID_PITCH
    b = BAND_HALF
    if i in (-1, 0) and j in (-1, 0):
        slots = [slot_outline(cx + x, cy + y, (i + j) % 2 == 0) for x, y in QUINCUNX]
        paver.pierced(rect(cx - b, cx + b, cy - b, cy + b), slots, PAVONAZZETTO)
    else:
        paver.strip(cx - b, cx + b, cy - b, cy + b, None, paver.rng.choice([0.8, 1.6, 1.6, 1.6]))


def bands(paver, i, j):
    p, b, h = D.FLOOR_GRID_PITCH, BAND_HALF, PANEL_HALF
    lengths = [1.1, 1.7, 1.7, 3.1]
    cx, cy = i * p, (j + 0.5) * p
    paver.strip(cx - h, cx + h, cy - b, cy + b, None, paver.rng.choice(lengths))
    cx, cy = (i + 0.5) * p, j * p
    paver.strip(cx - b, cx + b, cy - h, cy + h, None, paver.rng.choice(lengths))


def openings():
    half = math.degrees(math.asin(EXEDRA_THRESHOLD_HALF_WIDTH / CLIP_R))
    exedrae = [(a, half) for a in D.EXEDRA_TRAPEZOID_AZIMUTHS + D.EXEDRA_SEMICIRCULAR_AZIMUTHS]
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
    reach = math.ceil(CLIP_R / D.FLOOR_GRID_PITCH)
    for i in range(-reach, reach + 1):
        for j in range(-reach, reach + 1):
            panel(paver, i, j)
            bands(paver, i, j)
            crossing(paver, i, j)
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


def giallo_field(paver, half_width, d0, d1, border, field, gap, columns, rows):
    """Giallo rectangles in a pavonazzetto lattice between y = -d0 and y = -d1."""
    y_front, y_back = -d0, -d1
    paver.strip(-half_width, half_width, y_front - border, y_front, PAVONAZZETTO, 1.9)
    used = rows * field[1] + (rows - 1) * gap
    top = y_front - border
    paver.strip(-half_width, half_width, y_back, top - used, PAVONAZZETTO, 1.9)
    span = columns * field[0] + (columns - 1) * gap
    left = -span / 2
    paver.strip(-half_width, left, top - used, top, PAVONAZZETTO, 1.9)
    paver.strip(-left, half_width, top - used, top, PAVONAZZETTO, 1.9)
    for c in range(columns):
        x0 = left + c * (field[0] + gap)
        for r in range(rows):
            y1 = top - r * (field[1] + gap)
            paver.tile(x0, x0 + field[0], y1 - field[1], y1, GIALLO)
            if r < rows - 1:
                paver.tile(x0, x0 + field[0], y1 - field[1] - gap, y1 - field[1], PAVONAZZETTO)
        if c < columns - 1:
            paver.strip(x0 + field[0], x0 + field[0] + gap, top - used, top, PAVONAZZETTO, 1.9)


def concentric_field(paver, centre_d, radius, front_d):
    """Half-disc floor: pavonazzetto core, giallo ring, pavonazzetto border, cut by the threshold."""
    centre = (0.0, -centre_d)
    limit = -front_d - JOINT / 2
    paver.clip = lambda polygon: clip_half_plane(polygon, (0, 1), limit)
    core, middle = radius * 0.46, radius * 0.84
    for count, r0, r1, mat in [(3, 0.0, core, PAVONAZZETTO), (7, core, middle, GIALLO), (11, middle, radius + 0.35, PAVONAZZETTO)]:
        for k in range(count):
            paver.wedge(centre, r0, r1, 180 + 180 * k / count, 180 + 180 * (k + 1) / count, mat)
    paver.clip = lambda polygon: polygon


def exedrae():
    paver = Paver("FloorExedraTrapezoid", 45)
    threshold(paver, EXEDRA_THRESHOLD_HALF_WIDTH, EXEDRA_THRESHOLD_D, WHITE, 1.9)
    giallo_field(paver, EXEDRA_FLOOR_HALF_WIDTH, EXEDRA_THRESHOLD_D, EXEDRA_FLOOR_BACK_D, 0.42, (1.50, 1.62), 0.30, 5, 1)
    _place_around(paver, D.EXEDRA_TRAPEZOID_AZIMUTHS)
    paver = Paver("FloorExedraSemicircle", 90)
    threshold(paver, EXEDRA_THRESHOLD_HALF_WIDTH, EXEDRA_THRESHOLD_D, WHITE, 1.9)
    concentric_field(paver, D.EXEDRA_SEMICIRCLE_CENTRE_R, D.EXEDRA_SEMICIRCLE_R, EXEDRA_THRESHOLD_D)
    _place_around(paver, D.EXEDRA_SEMICIRCULAR_AZIMUTHS)


def _place_around(paver, azimuths):
    mesh = paver.mb.to_mesh()
    for azimuth in azimuths:
        kit.place(mesh, COLLECTION, (0, 0, 0), kit.facing(azimuth), name=f"{paver.mb.name}_{azimuth:03.0f}")


def apse():
    paver = Paver("FloorApse", 180)
    threshold(paver, APSE_THRESHOLD_HALF_WIDTH, APSE_THRESHOLD_D, WHITE, 1.7)
    concentric_field(paver, D.APSE_CENTRE_R, D.APSE_R, APSE_THRESHOLD_D)
    _place_around(paver, [D.APSE_AZIMUTH])


def passage():
    paver = Paver("FloorPassage", 7)
    door_back, door_front = -D.DOOR_WALL_Y[1], -D.DOOR_WALL_Y[0]
    threshold(paver, PASSAGE_FLOOR_HALF_WIDTH, PASSAGE_THRESHOLD_D, PAVONAZZETTO, 1.75)
    giallo_field(paver, PASSAGE_FLOOR_HALF_WIDTH, PASSAGE_THRESHOLD_D, door_back, 0.50, (2.05, 1.40), 0.30, 3, 2)
    paver.strip(-DOOR_SILL_HALF_WIDTH, DOOR_SILL_HALF_WIDTH, -door_front, -door_back, WHITE, 2.3)
    paver.mb.to_object(COLLECTION)


def bedding():
    mb = kit.MeshBuilder("FloorBedding")
    outer_r, cut = 27.05, 26.0
    disc = clip_half_plane(arc((0, 0), outer_r, 0, 360, 180)[:-1], (0, -1), cut)
    mb.polygon(_level(disc, Z_BEDDING), DARK, x_dir=(1, 0, 0))
    corridor = rect(-PASSAGE_FLOOR_HALF_WIDTH, PASSAGE_FLOOR_HALF_WIDTH, D.DOOR_WALL_Y[0], -cut, 0)
    mb.polygon(_level(corridor, Z_BEDDING), DARK, x_dir=(1, 0, 0))
    mb.to_object(COLLECTION)


def build():
    rotunda()
    exedrae()
    apse()
    passage()
    bedding()
