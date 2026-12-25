"""Drum wall, cornices, terrace, attic ring, step rings, dome shell, oculus rim and rear buttress."""

import math
import random
from dataclasses import dataclass
from itertools import pairwise

import bpy
import numpy as np
from mathutils import Vector

import dims
import kit
import orders

COLLECTION = "DrumDome"
BRICK, MARBLE, LEAD, BRONZE = "brick_roman", "marble_weathered", "lead_sheet", "bronze_patina"

A_START, A_END = dims.DRUM_OPEN_HALF_ANGLE, 360.0 - dims.DRUM_OPEN_HALF_ANGLE
WALL_SEGMENTS = 200
S_START, S_END = math.radians(A_START) * dims.DRUM_R, math.radians(A_END) * dims.DRUM_R
S_STEP = (S_END - S_START) / WALL_SEGMENTS
STATIONS = [S_START + k * S_STEP for k in range(WALL_SEGMENTS + 1)]
LOW_CORNICE_A = (35.0, 325.0)

COURSE = 2.4 / 31
JOINT_PHASE = 0.22
PALE_BRICKS = [(5, 2.00), (25, 1.55), (27, 0.85), (25, 0.55), (12, 1.55), (25, 0.30), (25, 0.80), (20, 1.40)]
SLOT = 0.045
SLOT_DEPTH = 0.10
BAND_PROUD = (0.034, 0.046)
FIELD_DEPTH = -0.08
BAND_BACK = -0.14
TUCK = 0.12

LEAD_CLEAR = ((1.60, 4.46), (1.54, 4.42))

BIG_ARCH = (dims.RELIEVING_ARCH_INNER_D / 2, dims.RELIEVING_ARCH_INNER_D / 2 + 0.9)
SMALL_ARCH = (2.75, 3.50)
BIG_AZIMUTHS = [45.0 * k for k in range(1, 8)]
SMALL_AZIMUTHS = [67.5 + 45.0 * k for k in range(6)]
DOOR_AZIMUTHS = [67.5, 112.5, 247.5, 292.5]
DOOR_SIZE = (0.95, 2.35)

STAIR_HALF_WIDTH = 0.60
STAIR_AZIMUTHS = (0.0, 180.0)


def arc(azimuth):
    return math.radians(azimuth) * dims.DRUM_R


def running_length(points):
    steps = [math.dist(p, q) for p, q in pairwise(points)]
    return np.concatenate([[0.0], np.cumsum(steps)])


def brick_offset(rng):
    return rng.uniform(0, 2.4), rng.randrange(31) * COURSE


def pale_brick(rng):
    row, u = rng.choice(PALE_BRICKS)
    return u, (row + JOINT_PHASE) * COURSE


def slab_offset(rng, width=0.0, height=0.0):
    return rng.uniform(0, 3.0), rng.uniform(0, 3.0)


def sheet_offset(rng, width=2.4, height=1.5):
    (u0, u1), (v0, v1) = LEAD_CLEAR
    return rng.uniform(u0, max(u0, u1 - width)), rng.uniform(v0, max(v0, v1 - height))


def wrap_uvs(mb, tiles=4):
    uvs, sizes = np.asarray(mb.uvs), np.array([len(face) for face in mb.faces])
    starts = np.concatenate([[0], np.cumsum(sizes)[:-1]])
    centres = np.add.reduceat(uvs, starts) / sizes[:, None]
    mb.uvs = (uvs - np.repeat(np.round(centres / tiles) * tiles, sizes, axis=0)).tolist()


def finish(mb, smooth_angle=30.0):
    wrap_uvs(mb)
    return mb.to_object(COLLECTION, smooth_angle)


def faceted_point(r, s, z):
    position = (s - S_START) / S_STEP
    k = math.floor(position)
    a, b = (kit.polar(r, math.degrees((S_START + i * S_STEP) / dims.DRUM_R), z) for i in (k, k + 1))
    return a.lerp(b, position - k)


def skin(depth=0.0):
    return lambda s, z: faceted_point(dims.DRUM_R + depth, s, z)


def sloped_skin(z0, depth0, z1, depth1):
    return lambda s, z: faceted_point(dims.DRUM_R + depth0 + (depth1 - depth0) * (z - z0) / (z1 - z0), s, z)


class Breaks:
    """Extra column positions for kit.wall that cut no opening."""

    x0, x1 = math.inf, -math.inf

    def __init__(self, xs):
        self.xs = xs

    def breaks(self):
        return self.xs


class FacetedArch(kit.Arch):
    """Arch whose head follows the chords of its own outline, so neighbouring faces share edges."""

    def heads(self):
        return [self.z_spring + self.r * math.sin(math.pi * i / self.segments) for i in range(self.segments + 1)]

    def span(self, x):
        return self.z0, float(np.interp(x, self.breaks(), self.heads()))

    def crossings(self, z):
        middle = self.segments // 2 + 1
        left = float(np.interp(z, self.heads()[:middle], self.breaks()[:middle]))
        return [left, 2 * self.xc - left]


class AboveArch:
    """Removes everything over the head of an arch, so that kit.wall fills the inside."""

    def __init__(self, arch, top):
        self.arch, self.top = arch, top
        self.x0, self.x1 = arch.x0, arch.x1

    def breaks(self):
        return self.arch.breaks()

    def span(self, x):
        return self.arch.span(x)[1], self.top

    def outline(self):
        return [(self.x0, self.arch.z_spring), (self.x1, self.top)]


class Ragged:
    """Patch with a toothed outline that follows the brick courses."""

    def __init__(self, rng, xc, zc, width, height):
        count = max(4, round(width / 0.3))
        inner = [xc + width * (k / count - 0.5 + rng.uniform(-0.3, 0.3) / count) for k in range(1, count)]
        edges = [xc - width / 2, *inner, xc + width / 2]
        self.xs, self.lows, self.highs = [], [], []
        for a, b in pairwise(edges):
            reach = height / 2 * (1 - abs((a + b) / 2 - xc) / width * 2) ** 0.5
            low = zc - max(1, round(reach * rng.uniform(0.55, 1.0) / COURSE)) * COURSE
            high = zc + max(1, round(reach * rng.uniform(0.55, 1.0) / COURSE)) * COURSE
            self.xs += [a + 0.006, b - 0.006]
            self.lows += [low, low]
            self.highs += [high, high]
        self.x0, self.x1 = self.xs[0], self.xs[-1]

    def breaks(self):
        return self.xs

    def span(self, x):
        return float(np.interp(x, self.xs, self.lows)), float(np.interp(x, self.xs, self.highs))

    def outline(self):
        return list(zip(self.xs, self.lows)) + list(zip(self.xs, self.highs))[::-1]


@dataclass(frozen=True)
class ReliefArch:
    azimuth: float
    z_spring: float
    r_in: float
    r_out: float

    @property
    def s(self):
        return arc(self.azimuth)

    def hole(self, radius):
        return FacetedArch(self.s, radius, self.z_spring, self.z_spring, segments=40 if radius > 4 else 24)

    def contains(self, s, z, margin):
        return z > self.z_spring + 0.8 and math.hypot(s - self.s, z - self.z_spring) < self.r_in - margin

    def touches(self, box, margin):
        s = min(max(self.s, box[0]), box[1])
        z = min(max(self.z_spring, box[2]), box[3])
        return box[3] > self.z_spring - margin and math.hypot(s - self.s, z - self.z_spring) < self.r_out + margin


@dataclass(frozen=True)
class Opening:
    azimuth: float
    z: float
    width: float
    height: float
    kind: str

    @property
    def s(self):
        return arc(self.azimuth)

    def hole(self):
        half, grow = self.width / 2, FRAME_WIDTH[self.kind] - 0.05
        if self.kind == "round":
            return FacetedArch(self.s, half + grow, self.z - grow, self.z + self.height - half, segments=12)
        return kit.Rect(self.s - half - grow, self.s + half + grow, self.z - grow, self.z + self.height + grow)

    def box(self, margin):
        return self.s - self.width / 2 - margin, self.s + self.width / 2 + margin, self.z - margin, self.z + self.height + margin


@dataclass(frozen=True)
class Zone:
    z0: float
    z1: float
    grooves: tuple
    arches: tuple
    openings: tuple
    patches: int
    putlog_rows: tuple


FRAME_WIDTH = {"rect": 0.13, "square": 0.12, "round": 0.16, "door": 0.18}


def arches_for(big_spring, small_spring):
    big = [ReliefArch(a, big_spring, *BIG_ARCH) for a in BIG_AZIMUTHS]
    small = [ReliefArch(a, small_spring, *SMALL_ARCH) for a in SMALL_AZIMUTHS]
    return tuple(big + small)


def drum_zones():
    doors = tuple(Opening(a, dims.Z_PIAZZA + 0.12, *DOOR_SIZE, "door") for a in DOOR_AZIMUTHS)
    middle = [Opening(a, 14.55, 0.62, 0.62, "square") for a in (67.5, 112.5, 247.5, 292.5)]
    middle += [Opening(a, 15.60, 0.80, 1.55, "round") for a in (157.5, 202.5)]
    upper = [Opening(22.5 * k, 22.72, 0.98, 1.52, "rect") for k in range(2, 15)]
    return [
        Zone(dims.Z_PIAZZA - 0.1, dims.Z_CORNICE_1[0] + 0.06, (2.62, 4.96, 7.30, 9.70), (), doors, 24, (3.8, 6.1, 8.5, 10.9)),
        Zone(dims.Z_CORNICE_1[1] - 0.06, dims.Z_CORNICE_2[0] + 0.06, (14.12, 16.30, 18.60), arches_for(14.30, 17.30), tuple(middle), 26, (13.6, 15.4, 17.6, 19.4)),
        Zone(dims.Z_CORNICE_2[1] - 0.06, dims.Z_CORNICE_3[0] + 0.06, (24.86, 27.20), arches_for(22.95, 26.10), tuple(upper), 22, (25.6, 26.6, 28.1)),
    ]


def grooved_knots(z0, z1, depth, grooves, fade_from=None):
    knots = [(z0, depth if fade_from is None else fade_from)]
    if fade_from is not None:
        knots.append((z0 + 0.8, depth))
    for z in grooves:
        if knots[-1][0] + 0.3 < z < z1 - 0.3:
            knots += [(z - 0.03, depth), (z, depth - 0.022), (z + 0.03, depth)]
    return knots + [(z1, depth)]


def overlaps(hole, z0, z1):
    heights = [z for _, z in hole.outline()]
    return min(heights) < z1 and max(heights) > z0


def arch_crossings(holes, heights):
    xs = []
    for hole in holes:
        arch = getattr(hole, "arch", hole)
        if isinstance(arch, FacetedArch):
            xs += [x for z in heights if 0 < z - arch.z_spring < arch.r for x in arch.crossings(z)]
    return xs


def masonry(mb, s0, s1, knots, holes, rng):
    offset = brick_offset(rng)
    for (za, depth_a), (zb, depth_b) in pairwise(knots):
        if zb - za > 0.2:
            offset = brick_offset(rng)
        active = [h for h in holes if overlaps(h, za, zb)]
        cuts = Breaks(STATIONS + arch_crossings(active, (za, zb)))
        mb.wall(sloped_skin(za, depth_a, zb, depth_b), s0, s1, za, zb, BRICK, holes=[*active, cuts], dx=1e3, uv_offset=offset)


def fill_hole(mb, mapping, hole, mat, uv_offset=(0.0, 0.0)):
    xs = sorted({*hole.breaks(), *(s for s in STATIONS if hole.x0 < s < hole.x1)})
    for a, b in pairwise(xs):
        if b - a < 1e-6:
            continue
        (low_a, high_a), (low_b, high_b) = hole.span(a), hole.span(b)
        corners = [(a, low_a), (b, low_b), (b, high_b), (a, high_a)]
        if high_b - low_b < 1e-5:
            corners.pop(2)
        elif high_a - low_a < 1e-5:
            corners.pop(3)
        mb.face([mapping(s, z) for s, z in corners], [(s + uv_offset[0], z + uv_offset[1]) for s, z in corners], mat)


def side_quads(mb, surface, corners, depth, back, sides, offset, mat):
    front = [surface(depth)(s, z) for s, z in corners]
    rear = [surface(back)(s, z) for s, z in corners]
    u, v = offset
    for i in sides:
        j = (i + 1) % 4
        run = math.dist(corners[i], corners[j])
        mb.face([rear[i], rear[j], front[j], front[i]], [(u, v), (u + run, v), (u + run, v + depth - back), (u, v + depth - back)], mat)


def between(p, q, t):
    return p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t


def radial_bricks(mb, on_face, corners, count, rng):
    width = math.dist(corners[0], corners[1])
    for k in range(count):
        a, b = k / count, (k + 1) / count
        quad = [between(corners[0], corners[3], a), between(corners[1], corners[2], a), between(corners[1], corners[2], b), between(corners[0], corners[3], b)]
        u, v = pale_brick(rng)
        mb.face([on_face(s, z) for s, z in quad], [(u, v), (u + width, v), (u + width, v + COURSE), (u, v + COURSE)], BRICK)


def grouped(total, group, rng):
    edges = [0]
    while total - edges[-1] > group[1]:
        edges.append(edges[-1] + rng.randint(*group))
    return edges + [total]


def voussoir_ring(mb, surface, centre, r_in, r_out, rng, group=(4, 6), base=0.0, ragged=0.0, visible=lambda s: True):
    total = round(math.pi * (r_in + r_out) / 2 / COURSE)
    groups = list(pairwise(grouped(total, group, rng)))
    depths = [base + rng.uniform(*BAND_PROUD) for _ in groups]
    last = len(groups) - 1
    for k, (first, stop) in enumerate(groups):
        outer = r_out + rng.uniform(-ragged, ragged)
        t0, t1 = math.pi * first / total, math.pi * stop / total
        corners = [(centre[0] + r * math.cos(t), centre[1] + r * math.sin(t)) for t, r in ((t0, r_in), (t0, outer), (t1, outer), (t1, r_in))]
        if not any(visible(s) for s, _ in corners):
            continue
        sides = [1, 3]
        if k == 0 or depths[k - 1] < depths[k]:
            sides.append(0)
        if k == last or depths[k + 1] < depths[k]:
            sides.append(2)
        radial_bricks(mb, surface(depths[k]), corners, stop - first, rng)
        side_quads(mb, surface, corners, depths[k], base + BAND_BACK, sides, brick_offset(rng), BRICK)


def brick_arch(mb, surface, centre, r_in, r_out, rings, rng, **options):
    radii = np.linspace(r_in, r_out, rings + 1)
    for k, (inner, outer) in enumerate(pairwise(radii)):
        voussoir_ring(mb, surface, centre, inner, outer, rng, ragged=0.03 if k == rings - 1 else 0.0, **options)


def flat_arch(mb, surface, xc, z, width, height, rng, base=0.0):
    count = max(2, round(width / (3 * COURSE)))
    for k in range(count):
        a, b = (width * (i / count - 0.5) for i in (k, k + 1))
        depth = base + rng.uniform(*BAND_PROUD)
        corners = [(xc + b, z), (xc + b * 1.12, z + height), (xc + a * 1.12, z + height), (xc + a, z)]
        radial_bricks(mb, surface(depth), corners, 3, rng)
        side_quads(mb, surface, corners, depth, base + BAND_BACK, (0, 1, 2, 3), brick_offset(rng), BRICK)


def in_drum_range(s):
    return S_START < s < S_END


def boxes_clash(a, b):
    return a[0] < b[1] and b[0] < a[1] and a[2] < b[3] and b[2] < a[3]


def owner_arch(zone, box):
    corners = [(s, z) for s in box[:2] for z in box[2:]]
    for arch in zone.arches:
        if all(arch.contains(s, z, 0.15) for s, z in corners):
            return True, arch
    free = not any(arch.touches(box, 0.12) for arch in zone.arches)
    return free, None


def scatter_patches(zone, rng, taken):
    found = []
    for _ in range(zone.patches * 40):
        if len(found) == zone.patches:
            break
        width, height = rng.uniform(0.7, 4.2), rng.uniform(0.35, 1.9)
        s = rng.uniform(S_START + width, S_END - width)
        z = rng.uniform(zone.z0 + 1.1 + height / 2, zone.z1 - 0.3 - height / 2)
        box = (s - width / 2 - 0.1, s + width / 2 + 0.1, z - height / 2 - 0.1, z + height / 2 + 0.1)
        allowed, arch = owner_arch(zone, box)
        if allowed and not any(boxes_clash(box, other) for other in taken):
            taken.append(box)
            found.append((arch, Ragged(rng, s, z, width, height)))
    return found


def scatter_putlogs(zone, rng, taken):
    found, size = [], 0.13
    for row in zone.putlog_rows:
        s = S_START + rng.uniform(1.0, 3.0)
        while s < S_END - 1.0:
            z = row + rng.uniform(-0.05, 0.05)
            box = (s - 0.12, s + size + 0.12, z - 0.12, z + size + 0.12)
            allowed, arch = owner_arch(zone, box)
            if allowed and rng.random() < 0.6 and not any(boxes_clash(box, other) for other in taken):
                taken.append(box)
                found.append((arch, kit.Rect(s, s + size, z, z + size)))
            s += rng.uniform(2.7, 3.4)
    return found


def cut_recess(mb, arch, hole, depth, back_mat, rng):
    base = FIELD_DEPTH if arch else 0.0
    mb.reveal(hole, skin(base), skin(base - depth), depth, BRICK)
    fill_hole(mb, skin(base - depth), hole, back_mat, brick_offset(rng))


def arch_slot(mb, arch, rng):
    edge = arch.r_out + SLOT
    turns = np.linspace(math.pi, 0, arch.hole(edge).segments + 1)
    turns = np.array([t for t in turns if S_START - 0.6 < arch.s + edge * math.cos(t) < S_END + 0.6])
    u, v = brick_offset(rng)
    for rows in (((edge, -SLOT_DEPTH), (edge, 0.0)), ((arch.r_out - 0.06, -SLOT_DEPTH), (edge + 0.03, -SLOT_DEPTH))):
        points = [[skin(depth)(arch.s + r * math.cos(t), arch.z_spring + r * math.sin(t)) for t in turns] for r, depth in rows]
        mb.grid(points, u - turns * edge, [v, v + math.dist(*rows)], BRICK)


def build_zone(walls, arches, zone, rng):
    taken = [o.box(1.0) for o in zone.openings]
    patches = scatter_patches(zone, rng, taken)
    putlogs = scatter_putlogs(zone, rng, taken)
    recesses = patches + putlogs
    openings = [(next((a for a in zone.arches if a.contains(o.s, o.z, 0)), None), o.hole()) for o in zone.openings]
    wall_holes = [a.hole(a.r_out + SLOT) for a in zone.arches]
    wall_holes += [hole for arch, hole in recesses + openings if arch is None]
    masonry(walls, S_START, S_END, grooved_knots(zone.z0, zone.z1, 0.0, zone.grooves), wall_holes, rng)
    for arch in zone.arches:
        head = arch.hole(arch.r_in + TUCK)
        inside = [AboveArch(head, zone.z1 + 1)] + [h for a, h in recesses if a is arch]
        inside += [o.hole() for o in zone.openings if abs(o.s - arch.s) < arch.r_in]
        grooves = [z + rng.uniform(0.3, 0.9) for z in zone.grooves]
        knots = grooved_knots(arch.z_spring, arch.z_spring + arch.r_in + TUCK, FIELD_DEPTH, grooves, fade_from=0.0)
        masonry(walls, max(head.x0, S_START), min(head.x1, S_END), knots, inside, rng)
        brick_arch(arches, skin, (arch.s, arch.z_spring), arch.r_in, arch.r_out, 2, rng, visible=in_drum_range)
        arch_slot(walls, arch, rng)
    for arch, hole in patches:
        cut_recess(walls, arch, hole, rng.uniform(0.025, 0.05), BRICK, rng)
    for arch, hole in putlogs:
        cut_recess(walls, arch, hole, 0.22, "void_dark", rng)
    for opening in zone.openings:
        crown_opening(arches, zone, opening, rng)


def crown_opening(mb, zone, opening, rng):
    if opening.kind == "door":
        flat_arch(mb, skin, opening.s, opening.z + opening.height + FRAME_WIDTH["door"], 1.5, 0.5, rng)
        return
    if opening.kind == "square":
        flat_arch(mb, skin, opening.s, opening.z + opening.height + FRAME_WIDTH["square"], 0.9, 0.36, rng)
        return
    top = opening.z + opening.height
    if opening.kind == "round":
        spring = top - opening.width / 2
        brick_arch(mb, skin, (opening.s, spring), opening.width / 2 + 0.14, opening.width / 2 + 0.56, 1, rng, group=(2, 3))
        return
    inside = any(abs(a.s - opening.s) < 0.1 and a.r_in > 4 for a in zone.arches)
    base = FIELD_DEPTH if inside else 0.0
    flat_arch(mb, skin, opening.s, top + 0.14, 1.2, 0.36, rng, base)
    brick_arch(mb, skin, (opening.s, top + 0.52), 0.52, 0.98, 1, rng, group=(2, 3), base=base)


def front_plane(y):
    return kit.plane_map((0, y, 0))


def inner_and_outer_holes(kind, width, height):
    half, frame = width / 2, FRAME_WIDTH[kind]
    if kind == "round":
        spring = height - half
        return kit.Arch(0, half, 0, spring, 12), kit.Arch(0, half + frame, -frame, spring, 12)
    bottom = 0.0 if kind == "door" else -frame
    return kit.Rect(-half, half, 0, height), kit.Rect(-half - frame, half + frame, bottom, height + frame)


def opening_mesh(kind, width, height):
    mb = kit.MeshBuilder(f"drum_{kind}")
    inner, outer = inner_and_outer_holes(kind, width, height)
    proud, step, back = 0.06, 0.035, 0.75
    mid = kit.Rect(-width / 2 - 0.05, width / 2 + 0.05, inner.z0 if kind == "door" else -0.05, height + 0.05)
    if kind == "round":
        mid = kit.Arch(0, width / 2 + 0.05, -0.05, inner.z_spring, 12)
    ring(mb, outer, mid, -proud)
    ring(mb, mid, inner, -proud + step)
    mb.reveal(mid, front_plane(-proud), front_plane(-proud + step), step, MARBLE)
    mb.reveal(outer, front_plane(-proud), front_plane(0.12), proud + 0.12, MARBLE, flip=True)
    mb.reveal(inner, front_plane(-proud + step), front_plane(0.22), 0.22 + proud - step, MARBLE)
    if kind == "door":
        door_leaf(mb, width, height)
    else:
        mb.reveal(inner, front_plane(0.22), front_plane(back), back - 0.22, BRICK)
        fill_hole(mb, front_plane(back), inner, "void_dark")
        mb.box(-width / 2 - 0.2, width / 2 + 0.2, -0.13, 0.1, outer.z0 - 0.09, outer.z0, MARBLE, skip="Y")
    return mb.to_mesh()


def ring(mb, outer, inner, y):
    place_on = front_plane(y)
    outline = [place_on(s, z) for s, z in outer.outline()]
    if outer.z0 < inner.z0 - 1e-6:
        mb.polygon(outline, MARBLE, holes=[[place_on(s, z) for s, z in inner.outline()]])
        return
    notch = [(inner.x1, inner.z0), (inner.x1, inner.z1), (inner.x0, inner.z1), (inner.x0, inner.z0)]
    corners = [(outer.x0, outer.z0), *notch[::-1], (outer.x1, outer.z0), (outer.x1, outer.z1), (outer.x0, outer.z1)]
    mb.polygon([place_on(s, z) for s, z in corners], MARBLE, x_dir=(1, 0, 0))


def door_leaf(mb, width, height):
    planks = 5
    for k in range(planks):
        a, b = (-width / 2 + width * i / planks for i in (k, k + 1))
        y = 0.20 + 0.012 * (k % 2)
        corners = [(a, y, 0), (b, y, 0), (b, y, height), (a, y, height)]
        mb.face(corners, [(z + 0.7 * k, x) for x, _, z in corners], "wood_beam")
    for z in (0.35, 1.15, height - 0.4):
        mb.box(-width / 2 + 0.03, width / 2 - 0.03, 0.17, 0.205, z, z + 0.09, BRONZE, skip="Y")


def place_openings(zones):
    meshes = {}
    for zone in zones:
        for o in zone.openings:
            mesh = meshes.setdefault(o.kind, None) or opening_mesh(o.kind, o.width, o.height)
            meshes[o.kind] = mesh
            sunk = 0.03 if any(abs(a.s - o.s) < 0.1 and a.r_in > 4 for a in zone.arches) else 0.0
            kit.place(mesh, COLLECTION, kit.polar(dims.DRUM_R - sunk, o.azimuth, o.z), kit.facing(o.azimuth))


def ring_block(mb, profile, mat, a0, a1, rng, wear=None):
    r_max = max(r for r, _ in profile)
    r_min = min(r for r, _ in profile)
    length = math.radians(a1 - a0) * r_max
    count = max(1, math.ceil(length / 0.7)) if wear is None else max(3, math.ceil(length / 0.35))
    factors = [1.0] * (count + 1) if wear is None else [rng.uniform(*wear) for _ in range(count + 1)]
    azimuths = np.linspace(a0, a1, count + 1)
    points = [[kit.polar(r_min + (r - r_min) * f, a, z) for a, f in zip(azimuths, factors)] for r, z in profile]
    u0, v0 = slab_offset(rng)
    mb.grid(points, u0 + np.linspace(0, length, count + 1), v0 + running_length(profile), mat)
    for column, azimuth, flip in ((0, a0, False), (-1, a1, True)):
        mb.polygon([row[column] for row in points], mat, x_dir=kit.polar(1, azimuth), flip=flip, uv_offset=(u0, v0))


def block_course(mb, profile, mat, a0, a1, rng, length=1.7, gap=0.012, jitter=0.012, state=lambda a: "whole"):
    r_max = max(r for r, _ in profile)
    r_min = min(r for r, _ in profile)
    count = round(math.radians(a1 - a0) * r_max / length)
    pitch = (a1 - a0) / count
    edges = [a0 + pitch * (k + (rng.uniform(-0.2, 0.2) if 0 < k < count else 0)) for k in range(count + 1)]
    pad = math.degrees(gap / 2 / r_max)
    for left, right in pairwise(edges):
        condition = state((left + right) / 2)
        if condition == "missing":
            continue
        push, lift = rng.uniform(-jitter, jitter), rng.uniform(-jitter, jitter) * 0.4
        moved = [(r + (push if r > r_min + 0.02 else 0), z + (lift if r > r_min + 0.02 else 0)) for r, z in profile]
        ring_block(mb, moved, mat, left + pad, right - pad, rng, (0.55, 0.95) if condition == "broken" else None)


def on_drum(profile):
    return [(dims.DRUM_R + out, z) for out, z in profile]


def decay(rng):
    waves = [(rng.uniform(2.0, 4.0), rng.uniform(0, 6.3), 0.24), (rng.uniform(6.0, 10.0), rng.uniform(0, 6.3), 0.20)]
    return lambda azimuth: 0.5 + sum(k * math.sin(f * math.radians(azimuth) + p) for f, p, k in waves)


def condition_from(health, rng, missing, broken, spread=0.12):
    def state(azimuth):
        value = health(azimuth) + rng.uniform(-spread, spread)
        return "missing" if value < missing else "broken" if value < broken else "whole"

    return state


def broken_modillion_mesh(index, width=0.42, height=0.40):
    name = f"drum_modillion_broken_{index}"
    if name in bpy.data.meshes:
        return bpy.data.meshes[name]
    rng = random.Random(900 + index)
    mb = kit.MeshBuilder(name)
    n = 4
    tip = [[rng.uniform(0.22, 0.60) * (0.8 + 0.2 * i / n) for _ in range(n + 1)] for i in range(n + 1)]
    shift = [[(rng.uniform(-0.03, 0.03), rng.uniform(-0.03, 0.03)) for _ in range(n + 1)] for _ in range(n + 1)]

    def point(i, j, depth):
        dx, dz = shift[i][j]
        return -width / 2 + width * j / n + dx, -tip[i][j] * depth, height * i / n + (dz if i < n else 0)

    span = range(n + 1)
    layers = (0.0, 0.5, 1.0)
    across, along = np.linspace(0, width, n + 1), [0.0, 0.25, 0.5]
    mb.grid([[point(i, j, 1.0) for j in span] for i in span], across, np.linspace(0, height, n + 1), MARBLE)
    mb.grid([[point(0, j, t) for j in span] for t in layers], across, along, MARBLE)
    mb.grid([[point(n, j, t) for j in span] for t in reversed(layers)], across, along, MARBLE)
    mb.grid([[point(i, 0, t) for t in layers] for i in span], along, np.linspace(0, height, n + 1), MARBLE)
    mb.grid([[point(i, n, t) for t in reversed(layers)] for i in span], along, np.linspace(0, height, n + 1), MARBLE)
    return mb.to_mesh(smooth_angle=45)


def modillion_row(z, out, state, rng):
    whole = orders.modillion_mesh(0.42, 0.40, 0.72, MARBLE)
    stumps = [broken_modillion_mesh(i) for i in range(4)]
    count = round((S_END - S_START) / 1.1)
    for k in range(count):
        azimuth = A_START + (A_END - A_START) * (k + 0.5) / count
        condition = state(azimuth)
        if condition == "missing":
            continue
        mesh = whole if condition == "whole" else rng.choice(stumps)
        turn = 0.0 if condition == "whole" else math.radians(rng.uniform(-4, 4))
        kit.place(mesh, COLLECTION, kit.polar(dims.DRUM_R + out, azimuth, z), kit.facing(azimuth) + turn)


def brick_ring(mb, profile, a0, a1):
    mb.lathe(on_drum(profile), BRICK, a0, a1, segments=WALL_SEGMENTS)


def build_low_cornice():
    rng = random.Random(31)
    mb = kit.MeshBuilder("DrumCornice1")
    z, top = dims.Z_CORNICE_1
    reach = dims.CORNICE_PROJECTIONS[0]
    steps = [(-0.05, z)]
    for k in range(5):
        steps += [(0.09 * (k + 1), z + 0.075 * k), (0.09 * (k + 1), z + 0.075 * (k + 1))]
    brick_ring(mb, steps + [(0.40, z + 0.46), (0.20, top - 0.06), (-0.05, top - 0.01)], *LOW_CORNICE_A)
    slab = [(0.30, z + 0.379), (reach - 0.12, z + 0.379), (reach - 0.10, z + 0.43), (reach - 0.03, z + 0.47), (reach, z + 0.50), (reach, z + 0.57), (-0.04, top + 0.01)]
    state = condition_from(decay(rng), rng, 0.13, 0.32)
    block_course(mb, on_drum(slab), MARBLE, *LOW_CORNICE_A, rng, length=1.5, state=state)
    finish(mb)


def marble_bed(mb, z, rng):
    bed = [(-0.05, z), (0.05, z), (0.05, z + 0.06), (0.08, z + 0.08), (0.13, z + 0.10), (0.16, z + 0.14), (0.20, z + 0.15), (0.20, z + 0.205), (-0.05, z + 0.21)]
    block_course(mb, on_drum(bed), MARBLE, A_START, A_END, rng, length=1.9, jitter=0.006)


def build_middle_cornice():
    rng = random.Random(32)
    mb = kit.MeshBuilder("DrumCornice2")
    z, top = dims.Z_CORNICE_2
    reach = dims.CORNICE_PROJECTIONS[1]
    marble_bed(mb, z, rng)
    core = [(0.14, z + 0.20), (0.14, z + 0.62), (0.34, z + 0.62), (0.34, z + 0.72), (0.26, z + 0.72), (0.26, z + 0.84), (0.16, z + 0.84), (0.12, top - 0.07), (-0.05, top - 0.01)]
    brick_ring(mb, core, A_START, A_END)
    corona = [(0.10, z + 0.622), (reach - 0.16, z + 0.622), (reach - 0.14, z + 0.80), (reach - 0.10, z + 0.83), (reach - 0.03, z + 0.90), (reach, z + 0.97), (reach, z + 1.0), (-0.04, top + 0.01)]
    health = decay(rng)
    block_course(mb, on_drum(corona), MARBLE, A_START, A_END, rng, length=1.1, state=condition_from(health, rng, 0.52, 0.70, 0.08))
    ragged_courses(mb, health, z, rng)
    finish(mb)
    modillion_row(z + 0.215, 0.13, condition_from(health, rng, 0.12, 0.40), rng)


def ragged_courses(mb, health, z, rng):
    state = condition_from(health, rng, 0.0, 2.0, 0.3)
    for low, high, reach in ((0.62, 0.74, 0.62), (0.74, 0.86, 0.50)):
        profile = [(0.10, z + low + 0.004), (reach, z + low + 0.004), (reach, z + high), (0.10, z + high)]
        block_course(mb, on_drum(profile), BRICK, A_START, A_END, rng, length=0.9, gap=0.0, jitter=0.05, state=lambda a: "missing" if health(a) > 0.62 else state(a))


def build_top_cornice():
    rng = random.Random(33)
    mb = kit.MeshBuilder("DrumCornice3")
    z, top = dims.Z_CORNICE_3
    reach = dims.CORNICE_PROJECTIONS[2]
    marble_bed(mb, z, rng)
    courses = [(0.14, z + 0.20), (0.14, z + 0.62)]
    for k in range(4):
        courses += [(0.66 + 0.09 * k, z + 0.62 + 0.065 * k), (0.66 + 0.09 * k, z + 0.62 + 0.065 * (k + 1))]
    brick_ring(mb, courses + [(0.93, z + 0.98), (-0.05, z + 1.0)], A_START, A_END)
    crown = [(0.70, z + 0.882), (reach - 0.10, z + 0.882), (reach - 0.09, z + 0.92), (reach - 0.03, z + 0.955), (reach, z + 0.99), (reach, z + 1.055), (-0.04, top - 0.01)]
    health = decay(rng)
    block_course(mb, on_drum(crown), MARBLE, A_START, A_END, rng, length=1.9, gap=0.03, jitter=0.02, state=condition_from(health, rng, -1.0, 0.14))
    finish(mb)
    modillion_row(z + 0.215, 0.13, condition_from(health, rng, 0.08, 0.24), rng)


def build_plinth():
    rng = random.Random(30)
    mb = kit.MeshBuilder("DrumPlinth")
    z = dims.Z_PIAZZA
    profile = [(-0.05, z - 0.1), (0.24, z - 0.1), (0.24, z + 0.50), (0.21, z + 0.55), (0.13, z + 0.60), (0.09, z + 0.68), (0.08, z + 0.75), (-0.05, z + 0.78)]
    margin = math.degrees((DOOR_SIZE[0] / 2 + FRAME_WIDTH["door"] + 0.004) / dims.DRUM_R)
    edges = [LOW_CORNICE_A[0]]
    for a in DOOR_AZIMUTHS:
        edges += [a - margin, a + margin]
    edges.append(LOW_CORNICE_A[1])
    for a0, a1 in zip(edges[::2], edges[1::2]):
        block_course(mb, on_drum(profile), MARBLE, a0, a1, rng, length=1.8, state=condition_from(decay(rng), rng, -1.0, 0.16))
    for a in DOOR_AZIMUTHS:
        ring_block(mb, on_drum([(-0.8, z - 0.1), (0.30, z - 0.1), (0.30, z + 0.12), (-0.8, z + 0.125)]), MARBLE, a - margin * 1.02, a + margin * 1.02, rng)
    finish(mb)


def build_drum_wall():
    rng = random.Random(7)
    zones = drum_zones()
    walls, arches = kit.MeshBuilder("DrumWall"), kit.MeshBuilder("DrumRelievingArches")
    for zone in zones:
        build_zone(walls, arches, zone, rng)
    finish(walls)
    finish(arches)
    place_openings(zones)


def notch_angle(r):
    return math.degrees(math.asin(STAIR_HALF_WIDTH / r))


def half_ring(start):
    return lambda r, t: start + notch_angle(r) + (180.0 - 2 * notch_angle(r)) * t


def sector(a0, a1):
    return lambda r, t: a0 + (a1 - a0) * t


def panel(mb, profile, azimuth_at, t0, t1, mat, rng, offset=sheet_offset, cols=2):
    ts = np.linspace(t0, t1, cols + 1)
    points = [[kit.polar(r, azimuth_at(r, t), z) for t in ts] for r, z in profile]
    metres = [math.radians(azimuth_at(r, 1) - azimuth_at(r, 0)) * r for r, _ in profile]
    climb = running_length(profile)
    u, v = offset(rng, (t1 - t0) * max(metres), climb[-1])
    centre = u + (t1 - t0) * max(metres) / 2
    us = np.array([[centre + (t - (t0 + t1) / 2) * m for t in ts] for m in metres])
    mb.grid(points, us, v + climb, mat)


def outward_normals(profile):
    normals = []
    for i in range(len(profile)):
        (r0, z0), (r1, z1) = profile[max(i - 1, 0)], profile[min(i + 1, len(profile) - 1)]
        length = math.hypot(r1 - r0, z1 - z0) or 1.0
        normals.append(((z1 - z0) / length, -(r1 - r0) / length))
    return normals


def seam_rib(mb, profile, azimuth_at, t, mat, offset, half=0.035, height=0.04):
    section = [(-half, -0.012), (-half * 0.45, height), (half * 0.45, height), (half, -0.012)]
    if t in (0.0, 1.0):
        section.append(section[0])
    rows = []
    for (r, z), (nr, nz) in zip(profile, outward_normals(profile)):
        azimuth = azimuth_at(r, t)
        tangent = kit.polar(1, azimuth + 90)
        rows.append([kit.polar(r + nr * h, azimuth, z + nz * h) + tangent * x for x, h in section])
    mb.grid(rows, offset[0] + running_length(section), offset[1] + running_length(profile), mat)
    mb.polygon(rows[0][:4], mat, flip=True, uv_offset=offset)


def stud(mb, centre, out, up, mat, radius=0.05, height=0.035, sides=5):
    side = up.cross(out)
    base, crown = [], []
    for k in range(sides):
        t = 2 * math.pi * k / sides
        direction = side * math.cos(t) + up * math.sin(t)
        base.append(centre + direction * radius)
        crown.append(centre + direction * radius * 0.55 + out * height)
    for k in range(sides):
        j = (k + 1) % sides
        run = 2 * math.pi * radius / sides
        mb.face([base[k], base[j], crown[j], crown[k]], [(k * run, 0), (k * run + run, 0), (k * run + run, 0.05), (k * run, 0.05)], mat)
    flat = [(radius * math.cos(2 * math.pi * k / sides), radius * math.sin(2 * math.pi * k / sides)) for k in range(sides)]
    mb.face(crown, flat, mat)


def rounded_step(r, z0, z1, r_next, nose=0.16, cover=0.34, lip=0.018):
    head = kit.arc_points(r + lip - nose, z1 - nose, nose, 0, 90, 3)
    return [(r, z0), (r, z1 - cover), (r + lip, z1 - cover), *head, (r_next, z1)]


def moved_profile(profile, rng, amount):
    push, lift = rng.uniform(-amount, amount), rng.uniform(-amount, amount) * 0.4
    last = len(profile) - 1
    return [(r + (push if 0 < i < last else 0), z + (lift if 0 < i < last else 0)) for i, (r, z) in enumerate(profile)]


def sheet_edges(count, rng):
    return [0.0] + [(k + rng.uniform(-0.12, 0.12)) / count for k in range(1, count)] + [1.0]


def lead_ring(mb, profile, rng, sheet=2.3, rivet_z=None):
    r = profile[0][0]
    for start in STAIR_AZIMUTHS:
        azimuth_at = half_ring(start)
        edges = sheet_edges(round(math.pi * r / sheet), rng)
        for t0, t1 in pairwise(edges):
            shifted = moved_profile(profile, rng, 0.012)
            panel(mb, shifted, azimuth_at, t0, t1, LEAD, rng)
            if rivet_z is not None:
                rivet_row(mb, shifted, azimuth_at, t0, t1, rivet_z, rng)
        for t in edges:
            seam_rib(mb, profile, azimuth_at, t, LEAD, sheet_offset(rng), half=0.05, height=0.05)


def rivet_row(mb, profile, azimuth_at, t0, t1, z, rng):
    r = profile[2][0]
    count = max(2, round(math.pi * r * (t1 - t0) / 0.72))
    for k in range(count):
        azimuth = azimuth_at(r, t0 + (t1 - t0) * (k + 0.5 + rng.uniform(-0.12, 0.12)) / count)
        stud(mb, kit.polar(r - 0.004, azimuth, z), kit.polar(1, azimuth), Vector((0, 0, 1)), LEAD)


def step_specs():
    radii = [*dims.STEP_RINGS_R, dims.DOME_SHELL_FOOT[0]]
    tops = [dims.Z_ATTIC_RING[1], *dims.STEP_RINGS_TOP_Z]
    return [(radii[i], radii[i + 1], tops[i], tops[i + 1]) for i in range(len(dims.STEP_RINGS_R))]


def build_step_rings():
    rng = random.Random(41)
    mb = kit.MeshBuilder("DomeStepRings")
    for r, r_next, z0, z1 in step_specs():
        lead_ring(mb, rounded_step(r, z0 - 0.02, z1, r_next - 0.03), rng, rivet_z=z1 - 0.25)
    finish(mb, 40)


def attic_profile():
    r, (z0, z1) = dims.ATTIC_RING_R, dims.Z_ATTIC_RING
    wall = [(r + 0.07, z0 - 0.12), (r + 0.07, z0 + 0.28), (r, z0 + 0.32), (r, z0 + 1.25), (r - 0.02, z0 + 1.28), (r, z0 + 1.31), (r, z1 - 0.42)]
    corbels = [(r + 0.07, z1 - 0.42), (r + 0.07, z1 - 0.34), (r + 0.14, z1 - 0.34), (r + 0.14, z1 - 0.26), (r + 0.21, z1 - 0.26), (r + 0.21, z1 - 0.23)]
    return wall + corbels


def attic_cap_profile():
    r, z = dims.ATTIC_RING_R, dims.Z_ATTIC_RING[1]
    nose = kit.arc_points(r + 0.17, z - 0.10, 0.10, 0, 90, 3)
    return [(r + 0.19, z - 0.235), (r + 0.27, z - 0.235), *nose, (dims.STEP_RINGS_R[0] - 0.03, z)]


def build_attic_ring():
    rng = random.Random(42)
    mb = kit.MeshBuilder("DomeAtticRing")
    for start in STAIR_AZIMUTHS:
        panel(mb, attic_profile(), half_ring(start), 0, 1, BRICK, rng, lambda r, *_: brick_offset(r), cols=64)
        lead_ring_half(mb, attic_cap_profile(), start, rng)
    repair = [(dims.ATTIC_RING_R - 0.05, 31.18), (dims.ATTIC_RING_R + 0.10, 31.18), (dims.ATTIC_RING_R + 0.10, 33.40), (dims.ATTIC_RING_R - 0.05, 33.42)]
    for start in STAIR_AZIMUTHS:
        block_course(mb, repair, BRICK, start + 3, start + 177, rng, length=4.2, gap=0.0, jitter=0.03, state=lambda a: "whole" if rng.random() < 0.3 else "missing")
    finish(mb, 40)


def lead_ring_half(mb, profile, start, rng, sheet=2.3):
    azimuth_at = half_ring(start)
    edges = sheet_edges(round(math.pi * profile[0][0] / sheet), rng)
    for t0, t1 in pairwise(edges):
        panel(mb, moved_profile(profile, rng, 0.01), azimuth_at, t0, t1, LEAD, rng)
    for t in edges:
        seam_rib(mb, profile, azimuth_at, t, LEAD, sheet_offset(rng))


def terrace_z(r):
    low, high = dims.Z_CORNICE_3[1] + 0.02, dims.Z_ATTIC_RING[0]
    return low + (high - low) * (29.1 - r) / (29.1 - dims.ATTIC_RING_R)


def terrace_sector(mb, a0, a1, edge, rng):
    azimuth_at = sector(a0, a1)
    split = 27.0
    outer = [(edge - 0.30, terrace_z(edge) - 0.055), (edge, terrace_z(edge) - 0.06), (edge, terrace_z(edge) - 0.025), (edge - 0.03, terrace_z(edge)), (split, terrace_z(split) + 0.018)]
    inner = [(split + 0.05, terrace_z(split) + 0.005), (split + 0.05, terrace_z(split) + 0.03), (dims.ATTIC_RING_R - 0.05, terrace_z(dims.ATTIC_RING_R))]
    edges = sheet_edges(round(math.radians(a1 - a0) * edge / 1.55), rng)
    for profile in (outer, inner):
        for t0, t1 in pairwise(edges):
            panel(mb, profile, azimuth_at, t0, t1, LEAD, rng)
    ridge = [outer[2], outer[3], inner[1], inner[2]]
    for t in edges:
        seam_rib(mb, ridge, azimuth_at, t, LEAD, sheet_offset(rng))


def build_terrace():
    rng = random.Random(43)
    mb = kit.MeshBuilder("DrumTerrace")
    terrace_sector(mb, A_START, A_END, dims.DRUM_R + dims.CORNICE_PROJECTIONS[2] + 0.05, rng)
    terrace_sector(mb, -A_START, A_START, dims.DRUM_R + 0.05, rng)
    finish(mb, 40)


def shell_point(angle, lift=0.0):
    r = dims.DOME_SHELL_R + lift
    return r * math.sin(angle), dims.DOME_SHELL_CENTRE_Z + r * math.cos(angle)


def shell_radius(z):
    return math.sqrt(dims.DOME_SHELL_R**2 - (z - dims.DOME_SHELL_CENTRE_Z) ** 2)


SHELL_FOOT_ANGLE = math.asin(dims.DOME_SHELL_FOOT[0] / dims.DOME_SHELL_R)
SHELL_TOP_ANGLE = math.asin((dims.OCULUS_OUTER_R - 0.02) / dims.DOME_SHELL_R)


def shell_sheet_breaks(rng, stagger):
    count = 9
    pitch = (SHELL_FOOT_ANGLE - SHELL_TOP_ANGLE) / count
    inner = [SHELL_FOOT_ANGLE - pitch * (k + stagger + rng.uniform(-0.1, 0.1)) for k in range(1, count)]
    return [SHELL_FOOT_ANGLE, *inner, SHELL_TOP_ANGLE]


def build_dome_shell():
    rng = random.Random(44)
    mb = kit.MeshBuilder("DomeShell")
    strips = 44
    whole = sector(0.0, 360.0)
    for j in range(strips):
        t0, t1 = (j - 0.5) / strips, (j + 0.5) / strips
        for low, high in pairwise(shell_sheet_breaks(rng, 0.0 if j % 2 else -0.45)):
            lift = rng.uniform(0.013, 0.020)
            profile = [shell_point(low, 0.0), shell_point(low, lift), shell_point((low + high) / 2, lift * 0.6), shell_point(high, 0.002)]
            panel(mb, profile, whole, t0, t1, LEAD, rng)
        meridian = [shell_point(a, 0.01) for a in np.linspace(SHELL_FOOT_ANGLE, SHELL_TOP_ANGLE, 11)]
        seam_rib(mb, meridian, whole, t0, LEAD, sheet_offset(rng), half=0.045, height=0.055)
    finish(mb, 40)


def stair_frame(azimuth):
    outward, sideways = kit.polar(1, azimuth), kit.polar(1, azimuth + 90)
    return lambda x, r, z: outward * math.sqrt(r * r - x * x) + sideways * x + Vector((0, 0, z))


def step_lip(front, high, lip=0.022):
    return [(front, high - 0.07), (front + lip, high - 0.07), (front + lip, high - 0.015), (front + lip - 0.015, high)]


def treads(mb, frame, steps, mat, rng, offset=sheet_offset):
    half = STAIR_HALF_WIDTH
    for front, back, low, high in steps:
        edge = [(front, low - 0.02), *step_lip(front, high), (back - 0.02, high)]
        u, v = offset(rng)
        rows = [[frame(-half, r, z), frame(half, r, z)] for r, z in edge]
        mb.grid(rows, [u, u + 2 * half], v + running_length(edge), mat)


def side_faces(mb, frame, polygon, mat, inward):
    for x in (-STAIR_HALF_WIDTH, STAIR_HALF_WIDTH):
        points = [frame(x, r, z) for r, z in polygon]
        faces_positive = (x > 0) != inward
        mb.polygon(points, mat, x_dir=frame(0, 2, 0) - frame(0, 1, 0), flip=faces_positive)


def cheek_polygon(ring, steps):
    r0 = ring[0][0]
    ground = max(high for front, _, _, high in steps if front >= r0 - 1e-6)
    face = [(r0, ground)] + [(r, z) for r, z in ring[:-1] if z > ground + 1e-6]
    inner = []
    for front, back, low, high in reversed(steps):
        if front < r0 - 1e-6:
            inner += [(front, high), (front, low)]
    return face + inner


def ring_steps():
    flights = []
    for r, r_next, z0, z1 in step_specs():
        count = round((z1 - z0) / 0.27)
        run, rise = (r - r_next) / count, (z1 - z0) / count
        flights.append([(r - k * run, r - (k + 1) * run, z0 + k * rise, z0 + (k + 1) * rise) for k in range(count)])
    return flights


def terrace_steps():
    z0, z1 = dims.Z_ATTIC_RING
    count, run = 12, 0.235
    rise = (z1 - z0) / count
    start = dims.STEP_RINGS_R[0] + count * run
    return [(start - k * run, start - (k + 1) * run, z0 + k * rise, z0 + (k + 1) * rise) for k in range(count)]


def shell_steps():
    z0, z1 = dims.DOME_SHELL_FOOT[1], dims.Z_DOME_SHELL_TOP
    heights = np.linspace(z0, z1, 26)
    steps = []
    for low, high in pairwise(heights):
        back = shell_radius(high) if high < z1 - 1e-6 else dims.OCULUS_OUTER_R + 0.05
        steps.append((shell_radius(low), back, low - 0.03, high + 0.10))
    return steps


def build_flight(azimuth, rng):
    mb = kit.MeshBuilder(f"DomeStair{azimuth:.0f}")
    frame = stair_frame(azimuth)
    lower = terrace_steps()
    treads(mb, frame, lower, LEAD, rng)
    for front, back, _, high in lower:
        base = terrace_z(front) - 0.1
        side_faces(mb, frame, [(front, base), *step_lip(front, high), (back, high), (back, base)], BRICK, inward=False)
    attic = attic_profile()[2:-1] + [(dims.ATTIC_RING_R + 0.21, dims.Z_ATTIC_RING[1] - 0.235)] + attic_cap_profile()[1:]
    side_faces(mb, frame, cheek_polygon(attic, lower), BRICK, inward=True)
    for (r, r_next, z0, z1), steps in zip(step_specs(), ring_steps()):
        treads(mb, frame, steps, LEAD, rng)
        side_faces(mb, frame, cheek_polygon(rounded_step(r, z0, z1, r_next), steps), LEAD, inward=True)
    upper = shell_steps()
    treads(mb, frame, upper, LEAD, rng)
    for front, back, low, high in upper:
        side_faces(mb, frame, [(front, low - 0.06), *step_lip(front, high), (back, high), (back, high - 0.18)], LEAD, inward=False)
    if azimuth == STAIR_AZIMUTHS[1]:
        handrail(mb, frame, [s for flight in ring_steps() for s in flight] + upper)
    finish(mb, 40)


def tube(mb, start, end, radius, mat, sides=6):
    axis = (end - start).normalized()
    side = axis.cross(Vector((0.31, 0.95, 0.05))).normalized()
    other = axis.cross(side)
    angles = np.linspace(0, 2 * math.pi, sides + 1)
    circle = [side * math.cos(t) + other * math.sin(t) for t in angles]
    rows = [[p + c * radius for c in circle] for p in (start, end)]
    mb.grid(rows, angles * radius, [0, (end - start).length], mat)


def handrail(mb, frame, steps):
    x = STAIR_HALF_WIDTH - 0.06
    feet = [((front + back) / 2, high) for front, back, _, high in steps]
    chosen = feet[::4] + ([feet[-1]] if (len(feet) - 1) % 4 else [])
    for r, z in chosen:
        tube(mb, frame(x, r, z - 0.03), frame(x, r, z + 0.98), 0.018, BRONZE)
    for level in (0.55, 0.98):
        for (r0, z0), (r1, z1) in pairwise(chosen):
            tube(mb, frame(x, r0, z0 + level), frame(x, r1, z1 + level), 0.02, BRONZE)


def build_stairs():
    rng = random.Random(45)
    for azimuth in STAIR_AZIMUTHS:
        build_flight(azimuth, rng)


def build_oculus_rim():
    rng = random.Random(46)
    mb = kit.MeshBuilder("OculusRim")
    outer, inner, top = dims.OCULUS_OUTER_R, dims.OCULUS_R, dims.Z_OCULUS_RIM
    edge = [(outer + 0.10, 44.52), (outer + 0.10, 44.63), (outer + 0.05, 44.65), (outer + 0.02, 44.69), (outer + 0.05, 44.73), (outer + 0.09, 44.75), (outer + 0.09, 44.785), (outer + 0.05, 44.80)]
    cover = [(outer + 0.05, 44.80), (5.35, top - 0.025), (inner + 0.10, top - 0.01), (inner + 0.08, top + 0.015), (inner + 0.03, top + 0.015), (inner, top)]
    plates = 32
    whole = sector(0.0, 360.0)
    for k in range(plates):
        t0, t1 = k / plates, (k + 1) / plates
        panel(mb, edge, whole, t0, t1, BRONZE, rng, slab_offset, cols=4)
        panel(mb, cover, whole, t0, t1, BRONZE, rng, slab_offset, cols=4)
        seam_rib(mb, cover[:3], whole, t0, BRONZE, slab_offset(rng), half=0.05, height=0.022)
        for r in (4.85, 5.90):
            for side in (-0.12, 0.12):
                azimuth = 360 * t0 + math.degrees(side / r)
                z = np.interp(r, [inner + 0.10, 5.35, outer + 0.05], [top - 0.01, top - 0.025, 44.80])
                stud(mb, kit.polar(r, azimuth, float(z) - 0.003), Vector((0, 0, 1)), kit.polar(1, azimuth), BRONZE, radius=0.03, height=0.02)
    finish(mb, 40)


BUTTRESS_FACE_Y = 29.25
BUTTRESS_ROOT_Y = 26.50
BUTTRESS_BODY_TOP = 11.05
BUTTRESS_NICHE = kit.Arch(0, 2.6, 0.75, 6.2, segments=32)


def buttress_surface(depth):
    return kit.plane_map((0, BUTTRESS_FACE_Y + depth, 0), (-1, 0, 0))


def height_field(mb, xs, ys, heights, base, mat, rng):
    u0, v0 = brick_offset(rng)
    rows, cols = len(ys) - 1, len(xs) - 1

    def level(i, j):
        return heights[i][j] if 0 <= i < rows and 0 <= j < cols else base

    for i in range(rows):
        for j in range(cols):
            h, x0, x1, y0, y1 = level(i, j), xs[j], xs[j + 1], ys[i], ys[i + 1]
            if h <= base:
                continue
            mb.face([(x0, y0, h), (x1, y0, h), (x1, y1, h), (x0, y1, h)], [(x0 + u0, y0), (x1 + u0, y0), (x1 + u0, y1), (x0 + u0, y1)], mat)
            for (px, py), (qx, qy), other in (
                ((x0, y0), (x1, y0), level(i - 1, j)),
                ((x1, y0), (x1, y1), level(i, j + 1)),
                ((x1, y1), (x0, y1), level(i + 1, j)),
                ((x0, y1), (x0, y0), level(i, j - 1)),
            ):
                if h - other < 1e-4:
                    continue
                along = [px + py, qx + qy]
                mb.face([(px, py, other), (qx, qy, other), (qx, qy, h), (px, py, h)], [(along[0] + u0, other + v0), (along[1] + u0, other + v0), (along[1] + u0, h + v0), (along[0] + u0, h + v0)], mat)


def jittered(start, stop, pitch, rng):
    count = max(2, round((stop - start) / pitch))
    step = (stop - start) / count
    return [start + step * (k + (rng.uniform(-0.25, 0.25) if 0 < k < count else 0)) for k in range(count + 1)]


def courses(z):
    return round(z / (2 * COURSE)) * 2 * COURSE


def buttress_niche(mb, rng):
    niche, depth = BUTTRESS_NICHE, 1.1
    turns = np.linspace(0, math.pi, 25)
    u0, v0 = brick_offset(rng)

    def point(turn, shrink, z):
        return niche.r * math.cos(turn) * shrink, BUTTRESS_FACE_Y - depth * math.sin(turn) * shrink, z

    levels = np.linspace(niche.z0, niche.z_spring, 4)
    mb.grid([[point(t, 1.0, z) for t in turns] for z in levels], u0 + turns * 1.95, v0 + levels, BRICK)
    lifts = np.linspace(0, math.pi / 2, 11)
    rows = [[point(t, math.cos(a), niche.z_spring + niche.r * math.sin(a)) for t in turns] for a in lifts]
    us = np.array([[u0 + (t - math.pi / 2) * 1.95 * math.cos(a) for t in turns] for a in lifts])
    mb.grid(rows, us, v0 + lifts * niche.r, BRICK)
    floor = [point(t, 1.0, niche.z0) for t in turns]
    mb.polygon(floor, MARBLE, x_dir=(1, 0, 0), flip=True)


def buttress_body(mb, rng):
    half, top = dims.BUTTRESS_HALF_WIDTH, BUTTRESS_BODY_TOP
    ground = dims.Z_PIAZZA - 0.1
    recesses = [Ragged(rng, s, z, w, h) for s, z, w, h in ((-4.6, 8.4, 1.9, 1.3), (4.4, 3.2, 1.5, 1.7), (-4.5, 2.4, 1.4, 1.0), (1.0, 10.45, 2.6, 0.5))]
    mb.wall(buttress_surface(0), -half, half, ground, top, BRICK, holes=[BUTTRESS_NICHE, *recesses], dx=1.2, uv_offset=brick_offset(rng))
    for hole in recesses:
        mb.reveal(hole, buttress_surface(0), buttress_surface(-0.06), 0.06, BRICK)
        fill_hole(mb, buttress_surface(-0.06), hole, BRICK, brick_offset(rng))
    for x, direction in ((half, 1), (-half, -1)):
        side = kit.plane_map((x, 0, 0), (0, direction, 0))
        limits = sorted((BUTTRESS_ROOT_Y * direction, BUTTRESS_FACE_Y * direction))
        mb.wall(side, *limits, ground, top, BRICK, uv_offset=brick_offset(rng))
    buttress_niche(mb, rng)
    brick_arch(mb, buttress_surface, (0, BUTTRESS_NICHE.z_spring), 2.6, 3.5, 2, rng)


def buttress_top(mb, rng):
    half = dims.BUTTRESS_HALF_WIDTH
    xs = jittered(-half, half, 0.55, rng)
    ys = [BUTTRESS_ROOT_Y, 28.1, 28.5, 28.9, BUTTRESS_FACE_Y]
    limit = dims.Z_BUTTRESS_TOP
    fall = [0.0, 0.05, 0.22, 0.45]
    wave = decay(rng)
    heights = [[min(limit, max(BUTTRESS_BODY_TOP, limit - courses(f * (1.6 - wave(x * 18)) * rng.uniform(0.6, 1.5)))) for x in xs[:-1]] for f in fall]
    height_field(mb, xs, ys, heights, BUTTRESS_BODY_TOP, BRICK, rng)


def front_stump(mb, side, rng):
    inner, outer = 5.95, dims.BUTTRESS_HALF_WIDTH - 0.02
    xs = jittered(inner, outer, 0.36, rng)
    ys = [BUTTRESS_FACE_Y - 0.1, 29.42, 29.60, 29.76, dims.BUTTRESS_BACK_Y]
    crest = [10.2, 8.4, 6.5, 4.4]
    heights = [[courses(c + rng.uniform(-0.8, 0.5)) for _ in xs[:-1]] for c in crest]
    place_stump(mb, side, xs, ys, heights, rng)


def lateral_stump(mb, side, rng):
    xs = jittered(dims.BUTTRESS_HALF_WIDTH - 0.05, 10.1, 0.38, rng)
    ys = jittered(25.8, 28.55, 0.55, rng)
    count = len(xs) - 1
    heights = [[courses(max(0.4, 6.4 * (1 - (j + 0.4) / count) ** 0.8 + 0.5 - 0.35 * i + rng.uniform(-0.5, 0.5))) for j in range(count)] for i in range(len(ys) - 1)]
    place_stump(mb, side, xs, ys, heights, rng)


def place_stump(mb, side, xs, ys, heights, rng):
    if side < 0:
        xs = [-x for x in reversed(xs)]
        heights = [row[::-1] for row in heights]
    height_field(mb, xs, ys, heights, dims.Z_PIAZZA - 0.1, BRICK, rng)


def buttress_marble(mb, rng):
    y = BUTTRESS_FACE_Y
    z = BUTTRESS_NICHE.z_spring
    for side in (-1, 1):
        x0, x1 = sorted((side * 2.6, side * 3.9))
        mb.box(x0, x1, y - 0.1, y + 0.12, z - 0.30, z - 0.10, MARBLE, skip="y")
        mb.box(x0 - 0.03, x1 + 0.03, y - 0.1, y + 0.17, z - 0.10, z - 0.004, MARBLE, skip="y")
    mb.box(-2.75, 2.75, y - 0.1, y + 0.14, BUTTRESS_NICHE.z0 - 0.22, BUTTRESS_NICHE.z0 - 0.002, MARBLE, skip="y")
    fragments = [(5.6, 4.25), (4.22, 2.6), (2.57, 1.5), (-2.2, -3.9)]
    for x0, x1 in fragments:
        out = rng.uniform(-0.015, 0.015)
        mb.sweep(orders.cornice_profile(0.62, 0.48), [(x0, y + out, 9.92), (x1, y + out, 9.92)], MARBLE, cap=True)


def build_buttress():
    rng = random.Random(51)
    mb = kit.MeshBuilder("RearButtress")
    buttress_body(mb, rng)
    buttress_top(mb, rng)
    for side in (-1, 1):
        front_stump(mb, side, rng)
        lateral_stump(mb, side, rng)
    buttress_marble(mb, rng)
    finish(mb)


def build():
    build_drum_wall()
    build_plinth()
    build_low_cornice()
    build_middle_cornice()
    build_top_cornice()
    build_terrace()
    build_attic_ring()
    build_step_rings()
    build_dome_shell()
    build_stairs()
    build_oculus_rim()
    build_buttress()
