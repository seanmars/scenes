"""House fronts: window grid with real reveals, ground floor with shops, string courses, quoins and eaves cornice."""

import math
import random
from dataclasses import dataclass, field

import palette as P
from city_kit import place, scaled, shift, stretch, tube, turn
from kit import Arch, Rect, arc_points, plane_map
from mathutils import Vector, noise
from modules import FLAT_PROFILE, FRONT, LEAF, OPENING, frame_path

REVEAL = 0.27
GLASS_Y = 0.25
SHOP_REVEAL = 0.42
STONE, STUCCO, WOOD, IRON = "marble_weathered", "stucco", "shutter_wood", "iron_black"
CORNICE_H = 0.85
CORNICE = [(0.0, 0.0), (0.05, 0.0), (0.05, 0.10), (0.09, 0.13), (0.09, 0.40), (0.14, 0.44), (0.14, 0.47), (0.40, 0.47), (0.40, 0.62), (0.44, 0.65), (0.52, 0.76), (0.52, 0.80), (0.46, 0.82), (0.46, 0.85), (0.0, 0.85)]
STRING = [(0.0, 0.0), (0.05, 0.02), (0.05, 0.14), (0.10, 0.19), (0.10, 0.25), (0.0, 0.29)]
BAND = [(0.0, 0.0), (0.04, 0.0), (0.04, 0.20), (0.0, 0.22)]


@dataclass
class Style:
    colour: str
    ground: str = "shops"
    ground_h: float = 4.9
    kinds: str = "ACDE"
    bays: int = 0
    shutters: str = "green"
    cornice: str = "classic"
    quoins: bool = False
    balconies: tuple = ()
    trim: tuple = P.TRAVERTINE
    awning: bool = False
    shops: str = ""
    bands: bool = True


@dataclass
class Facade:
    """One wall plane. frame maps local (x right, y into the house, z up from the ground) to the world."""
    frame: object
    width: float
    height: float
    x0: float
    x1: float
    seed: int
    detail: int = 2
    holes: list = field(default_factory=list)


class Shader:
    """Rain marks below the cornice and the sills, rising damp and slow blotches, as an RGB multiplier."""

    def __init__(self, facade, strength=1.0):
        self.offset = Vector((facade.seed * 7.31, facade.seed * 3.17, 0))
        self.height, self.strength = facade.height, strength
        self.sills = [(h.x0, h.x1, h.z0) for h in facade.holes if isinstance(h, Rect) and h.z0 > 1.0]
        rng = random.Random(facade.seed + 5)
        self.patches = []
        for _ in range(3):
            x, z = rng.uniform(facade.x0, facade.x1), rng.uniform(3, facade.height - 3)
            tone = rng.uniform(0.90, 1.03)
            self.patches.append((x, z, rng.uniform(1.0, 2.6), rng.uniform(0.8, 1.8), (tone, tone * rng.uniform(0.97, 1.03), tone * rng.uniform(0.94, 1.05))))

    def patch(self, x, z):
        tone = (1.0, 1.0, 1.0)
        for cx, cz, w, h, own in self.patches:
            if abs(x - cx) < w and abs(z - cz) < h:
                tone = own
        return tone

    def __call__(self, p):
        q = Vector((p.x + 0.31 * p.y, p.y, p.z)) + self.offset
        blotch = noise.fractal(q / 3.4, 0.9, 2.1, 3)
        streak = min(max(0.5 + 0.75 * noise.noise(Vector((q.x * 1.7, q.y, q.z * 0.07))), 0), 1)
        below = max(self.height - CORNICE_H - p.z, 0)
        dirt = 0.13 + 0.24 * blotch
        dirt += 0.62 * streak**1.6 * math.exp(-below / 2.4) + 0.12 * math.exp(-below / 0.5)
        dirt += 0.38 * math.exp(-p.z / 1.1) * (0.5 + 0.7 * streak)
        for a, b, z in self.sills:
            if a - 0.4 < p.x < b + 0.4 and 0 <= z - p.z < 2.0:
                edge = 1.0 if (abs(p.x - a) < 0.35 or abs(p.x - b) < 0.35) else 0.55
                dirt += 0.42 * edge * streak * math.exp(-(z - p.z) / 0.7)
        dirt = min(max(dirt * self.strength, 0.0), 0.68)
        fade = 1.0 + 0.09 * blotch
        r, g, b = self.patch(p.x, p.z)
        return fade * r * (1 - 0.80 * dirt), fade * g * (1 - 0.83 * dirt), fade * b * (1 - 0.82 * dirt)


def cuts(low, high, stops, step):
    ordered = sorted({low, high, *(s for s in stops if low + 1e-4 < s < high - 1e-4)})
    fine = [ordered[0]]
    for a, b in zip(ordered, ordered[1:]):
        if b - a < 1e-4:
            continue
        count = max(1, math.ceil((b - a) / step - 0.15))
        fine.extend(a + (b - a) * k / count for k in range(1, count + 1))
    return fine


def lattice_wall(mb, x0, x1, z0, z1, holes, mat, step):
    """Upper wall on the plane y = 0, cut on a lattice so that vertex colours can carry the stains."""
    xs = cuts(x0, x1, [x for h in holes for x in (h.x0, h.x1)], step)
    zs = cuts(z0, z1, [z for h in holes for z in (h.z0, h.z1, h.z0 - 0.7)], step)
    for za, zb in zip(zs, zs[1:]):
        zc = (za + zb) / 2
        open_at = [h for h in holes if h.z0 < zc < h.z1]
        for xa, xb in zip(xs, xs[1:]):
            xc = (xa + xb) / 2
            if any(h.x0 < xc < h.x1 for h in open_at):
                continue
            mb.face([(xa, 0, za), (xb, 0, za), (xb, 0, zb), (xa, 0, zb)], [(xa, za), (xb, za), (xb, zb), (xa, zb)], mat)


def floor_plan(style, height):
    """List of (z of the floor, storey height, window kind) above the ground floor."""
    top = height - (CORNICE_H if style.cornice == "classic" else 0.45)
    weights = [{"A": 1.18, "B": 1.18, "P": 1.18, "C": 1.05, "D": 0.92, "F": 0.92, "E": 0.66}[k] for k in style.kinds]
    unit = (top - style.ground_h) / sum(weights)
    floors, z = [], style.ground_h
    for kind, weight in zip(style.kinds, weights):
        floors.append((z, unit * weight, kind))
        z += unit * weight
    return floors


def bay_centres(facade, bays, margin=0.75):
    span = facade.x1 - facade.x0 - 2 * margin
    count = bays or max(1, round(span / 3.05))
    pitch = span / count
    return [facade.x0 + margin + pitch * (k + 0.5) for k in range(count)]


def sill_height(kind, floor_h):
    if kind == "P":
        return 0.16
    head = {"A": 1.24, "B": 1.24, "C": 0.64, "D": 0.42, "E": 0.28, "F": 0.30}[kind]
    slack = floor_h - OPENING[kind][1] - head
    return max(0.42, min(slack * 0.72, 1.05))


class CityContext:
    """Everything a facade writes into: shared builders, instanced meshes and the lists of city.json."""

    def __init__(self, builders, meshes):
        self.builders, self.meshes = builders, meshes
        self.lamps, self.jets, self.waters = [], [], []

    def put(self, mesh, matrix, group="CityInstances"):
        return place(self.meshes[mesh], matrix, group)


def add_pane(ctx, frame, x0, x1, z0, z1, y, rng, open_chance=1.0):
    glass = ctx.builders["glass"]
    glass.frame = frame
    value = rng.random()
    middle = (x0 + x1) / 2
    for a, b in ((x0, middle), (middle, x1)):
        glass.tint = (value, rng.random(), 1.0)
        du, dv = rng.random(), rng.random()
        glass.face([(a, y, z0), (b, y, z0), (b, y, z1), (a, y, z1)], [(a + du, z0 + dv), (b + du, z0 + dv), (b + du, z1 + dv), (a + du, z1 + dv)], "window_glass")


def add_shutters(ctx, frame, xc, sill_z, kind, paint, rng):
    """Returns True when the leaves are closed and hide the window."""
    width, height = OPENING[kind]
    size = "low" if height < 1.4 else "mid" if height < 1.9 else "tall"
    leaf_w, leaf_h = LEAF[size]
    fit = stretch(width / 2 / leaf_w, 1, (height - 0.02) / leaf_h)
    mood = rng.random()
    left, right = xc - width / 2, xc + width / 2
    if mood < 0.24:
        base = frame @ shift(0, 0.03, sill_z + 0.01)
        ctx.put(f"shutter_{size}_{paint}", base @ shift(left) @ fit)
        ctx.put(f"shutter_{size}_{paint}", base @ shift(right) @ turn(180) @ fit)
        return True
    for x, sign in ((left - 0.02, -1), (right + 0.02, 1)):
        ajar = rng.uniform(25, 75) if rng.random() < 0.16 else rng.uniform(1, 7)
        angle = 180 + ajar if sign < 0 else -ajar
        ctx.put(f"shutter_{size}_{paint}", frame @ shift(x, -0.145, sill_z + 0.01) @ turn(angle) @ fit)
    return False


def add_window(ctx, facade, xc, sill_z, kind, style, rng):
    width, height = OPENING[kind]
    frame, half = facade.frame, width / 2
    ctx.put(f"window_{kind}", frame @ shift(xc, 0, sill_z))
    closed = add_shutters(ctx, frame, xc, sill_z, kind, style.shutters, rng) if style.shutters else False
    if closed:
        return
    add_casement(ctx, frame, xc, sill_z, width, height, GLASS_Y, "white" if style.shutters != "brown" else "walnut")
    add_pane(ctx, frame, xc - half, xc + half, sill_z, sill_z + height, GLASS_Y, rng)


def add_reveals(mb, holes, depth, mat):
    front, back = plane_map((0, 0, 0)), plane_map((0, depth, 0))
    for hole in holes:
        mb.reveal(hole, front, back, depth, mat)


def quoins(mb, x, side, z0, z1, mat):
    """Alternating corner blocks. side: +1 when the blocks grow toward +x."""
    z, long_block = z0, True
    while z + 0.42 < z1:
        reach = 0.62 if long_block else 0.40
        a, b = sorted((x, x + side * reach))
        mb.box(a, b, -0.05, 0, z + 0.015, z + 0.435, mat, skip="Y")
        z, long_block = z + 0.45, not long_block


def modillions(mb, x0, x1, z, mat):
    count = max(1, round((x1 - x0) / 0.62))
    for k in range(count):
        x = x0 + (x1 - x0) * (k + 0.5) / count
        a, b = x - 0.085, x + 0.085
        profile = [(-0.09, z + 0.12), (-0.16, z + 0.13), (-0.20, z + 0.24), (-0.37, z + 0.30), (-0.385, z + 0.47)]
        for (y0, z0), (y1, z1) in zip(profile, profile[1:]):
            mb.face([(a, y0, z0), (b, y0, z0), (b, y1, z1), (a, y1, z1)], [(0, z0), (0.17, z0), (0.17, z1), (0, z1)], mat)
        for x_side, flip in ((a, False), (b, True)):
            ring = [(x_side, -0.09, z + 0.47)] + [(x_side, y, h) for y, h in profile]
            mb.polygon(ring, mat, flip=flip)


def rafters(mb, x0, x1, z, mat):
    count = max(1, round((x1 - x0) / 0.55))
    for k in range(count):
        x = x0 + (x1 - x0) * (k + 0.5) / count
        mb.box(x - 0.045, x + 0.045, -0.50, 0, z - 0.15, z - 0.03, mat, skip="YZ")


def balcony(ctx, mb, frame, x0, x1, z, mat):
    depth = 0.95
    mb.box(x0, x1, -depth, 0, z - 0.09, z + 0.05, mat, skip="Y")
    mb.box(x0 + 0.05, x1 - 0.05, -depth + 0.05, 0, z - 0.15, z - 0.09, mat, skip="YZ")
    count = max(2, round((x1 - x0) / 1.6) + 1)
    for k in range(count):
        x = x0 + 0.22 + (x1 - x0 - 0.44) * k / (count - 1)
        side = [(0, z - 0.75), (-0.12, z - 0.72), (-0.22, z - 0.45), (-0.68, z - 0.32), (-0.74, z - 0.15), (0, z - 0.15)]
        for s, flip in ((-0.08, False), (0.08, True)):
            mb.polygon([(x + s, y, h) for y, h in side], mat, flip=flip)
        rows = [[(x - 0.08, y, h), (x + 0.08, y, h)] for y, h in side[:-1]]
        mb.grid(rows, [0, 0.16], [0.2 * i for i in range(len(rows))], mat)
    rail = frame @ shift(0, 0, z + 0.05)
    units = max(1, round((x1 - x0 - 0.06) / 1.0))
    size = (x1 - x0 - 0.06) / units
    for k in range(units):
        ctx.put("railing", rail @ shift(x0 + 0.03 + k * size, -depth + 0.04) @ stretch(size, 1, 1))
    for x in (x0 + 0.04, x1 - 0.04):
        ctx.put("railing", rail @ shift(x, -depth + 0.04) @ turn(90) @ stretch(depth - 0.05, 1, 1))


def ground_openings(facade, centres, style, rng):
    """(hole, use) per bay. use: shop, door or window."""
    items = []
    pitch = centres[1] - centres[0] if len(centres) > 1 else facade.x1 - facade.x0
    plan = style.shops or "".join(rng.choice("SSSD") for _ in centres)
    if "D" not in plan:
        plan = plan[: len(plan) // 2] + "D" + plan[len(plan) // 2 + 1 :]
    arched = style.ground in ("arches", "rustic")
    for x, use in zip(centres, plan):
        if use == "S":
            half = min(1.35, pitch / 2 - 0.42)
            hole = Arch(x, half, 0.0, 2.55, 12) if arched else Rect(x - half, x + half, 0.0, 3.30)
            items.append((hole, "shop"))
        elif use == "D":
            half = 0.85
            hole = Arch(x, half, 0.0, 2.75, 12) if style.ground != "plain" else Rect(x - half, x + half, 0.0, 3.0)
            items.append((hole, "door"))
        elif use == "W":
            items.append((Rect(x - 0.5, x + 0.5, 1.5, 3.0), "window"))
    return items


def hole_top(hole):
    return hole.z_spring + hole.r if isinstance(hole, Arch) else hole.z1


def back_panel(mb, hole, y, mat, z0):
    if isinstance(hole, Arch):
        head = arc_points(hole.xc, hole.z_spring, hole.r, 0, 180, hole.segments)
        outline = [(hole.x0, z0), (hole.x1, z0), *head]
    else:
        outline = [(hole.x0, z0), (hole.x1, z0), (hole.x1, hole.z1), (hole.x0, hole.z1)]
    mb.polygon([(x, y, z) for x, z in outline], mat, x_dir=(1, 0, 0))


def bar(mb, x0, x1, z0, z1, y, depth, mat):
    mb.box(x0, x1, y - depth, y, z0, z1, mat, skip="Y")


def shopfront(ctx, mb, facade, hole, rng, paint):
    glass = ctx.builders["shop"]
    glass.frame = facade.frame
    glass.tint = (rng.random(), rng.random(), 1.0)
    y = SHOP_REVEAL - 0.04
    back_panel(glass, hole, y, "shop_glass", 0.0)
    shade, mb.shade, mb.tint = mb.shade, None, paint
    top, transom = hole_top(hole), 2.45
    x0, x1 = hole.x0, hole.x1
    door_left = rng.random() < 0.5
    door = (x0 + 0.08, x0 + 1.02) if door_left else (x1 - 1.02, x1 - 0.08)
    for a, b in ((x0, x0 + 0.08), (x1 - 0.08, x1), (door[0] - 0.035, door[0] + 0.035), (door[1] - 0.035, door[1] + 0.035)):
        bar(mb, a, b, 0, transom, y, 0.08, WOOD)
    bar(mb, x0, x1, transom, transom + 0.13, y, 0.10, WOOD)
    panel = (door[1], x1 - 0.08) if door_left else (x0 + 0.08, door[0])
    if panel[1] - panel[0] > 0.3:
        bar(mb, *panel, 0, 0.52, y, 0.06, WOOD)
    bar(mb, *door, 0, 0.24, y, 0.045, WOOD)
    if isinstance(hole, Arch):
        for angle in (45, 90, 135):
            a = math.radians(angle)
            tip = (hole.xc + math.cos(a) * hole.r * 0.98, y - 0.03, hole.z_spring + math.sin(a) * hole.r * 0.98)
            tube(mb, [(hole.xc, y - 0.03, hole.z_spring), tip], 0.025, WOOD, 4, cap=False)
    else:
        bar(mb, x0, x1, top - 0.08, top, y, 0.08, WOOD)
        bar(mb, hole_mid(hole) - 0.03, hole_mid(hole) + 0.03, transom + 0.13, top - 0.08, y, 0.06, WOOD)
    mb.shade = shade


def hole_mid(hole):
    return (hole.x0 + hole.x1) / 2


def house_door(mb, hole, paint):
    y = SHOP_REVEAL - 0.02
    shade, mb.shade, mb.tint = mb.shade, None, paint
    back_panel(mb, hole, y, WOOD, 0.0)
    x0, x1, xc = hole.x0, hole.x1, hole_mid(hole)
    height = hole.z_spring if isinstance(hole, Arch) else hole.z1
    for a, b in ((x0 + 0.12, xc - 0.07), (xc + 0.07, x1 - 0.12)):
        for low, high in ((0.25, 0.95), (1.15, height - 0.15)):
            bar(mb, a, b, low, high, y, 0.03, WOOD)
            bar(mb, a + 0.08, b - 0.08, low + 0.08, high - 0.08, y - 0.03, 0.02, WOOD)
    bar(mb, xc - 0.03, xc + 0.03, 0, height, y, 0.05, WOOD)
    bar(mb, x0, x1, height, height + 0.09, y, 0.06, WOOD)
    mb.shade = shade


def ground_frame(mb, hole, trim):
    mb.tint = trim
    foot = 0.0
    if isinstance(hole, Arch):
        head = arc_points(hole.xc, hole.z_spring, hole.r, 180, 0, hole.segments)
        path = [(hole.x0, 0, foot), *((x, 0, z) for x, z in head), (hole.x1, 0, foot)]
        mb.sweep([(0, 0), (0.05, 0), (0.05, 0.18), (0.07, 0.19), (0.07, 0.24), (0, 0.24)], path, STONE, outward=FRONT)
        top = hole.z_spring + hole.r
        mb.box(hole.xc - 0.13, hole.xc + 0.13, -0.13, 0, top - 0.02, top + 0.36, STONE, skip="Y")
    elif hole.z0 < 0.1:
        path = [(hole.x0, 0, foot), (hole.x0, 0, hole.z1), (hole.x1, 0, hole.z1), (hole.x1, 0, foot)]
        mb.sweep([(0, 0), (0.06, 0), (0.06, 0.24), (0, 0.24)], path, STONE, outward=FRONT)
    else:
        mb.sweep(FLAT_PROFILE, [(x + hole_mid(hole), y, z + hole.z0) for x, y, z in frame_path(0.5, hole.z1 - hole.z0)], STONE, outward=FRONT)
        mb.box(hole.x0 - 0.25, hole.x1 + 0.25, -0.13, 0, hole.z0 - 0.14, hole.z0, STONE, skip="Y")


class CoursedArch(Arch):
    """Arch whose outline also has points at the heights of the masonry joints."""

    def __init__(self, arch, joints):
        super().__init__(arch.xc, arch.r, arch.z0, arch.z_spring, arch.segments)
        half = [math.sqrt(arch.r**2 - (z - arch.z_spring) ** 2) for z in joints if arch.z_spring < z < arch.z_spring + arch.r - 1e-3]
        self.extra = [arch.xc + s * h for h in half for s in (-1, 1)]

    def breaks(self):
        return sorted({*super().breaks(), *self.extra})

    def outline(self):
        head = [(x, self.span(x)[1]) for x in reversed(self.breaks())]
        return [(self.x0, self.z0), (self.x1, self.z0), *head]


RUSTIC_GAP = 0.035


def rustic_courses(z1):
    count = round(z1 / 0.52)
    return count, z1 / count


def coursed(items, z1):
    count, pitch = rustic_courses(z1)
    joints = [z for k in range(count) for z in (k * pitch, (k + 1) * pitch - RUSTIC_GAP)]
    return [(CoursedArch(h, joints) if isinstance(h, Arch) else h, use) for h, use in items]


def rustic_wall(mb, facade, z1, holes):
    """Travertine courses with sunk joints."""
    (courses, pitch), gap, sink = rustic_courses(z1), RUSTIC_GAP, 0.03
    face_map, joint_map = plane_map((0, -0.03, 0)), plane_map((0, -0.03 + sink, 0))
    every_hole = holes
    for k in range(courses):
        low, high = k * pitch, (k + 1) * pitch - gap
        holes = [Rect(h.x0, h.x1, h.z0, h.z_spring) if isinstance(h, Arch) and high + gap < h.z_spring else h for h in every_hole]
        mb.wall(face_map, facade.x0, facade.x1, low, high, STONE, holes, dx=1.6, uv_offset=(1.3 * k, 0.4 * k))
        clean, mb.tint = mb.tint, scaled(mb.tint, 0.50)
        mb.wall(joint_map, facade.x0, facade.x1, high, high + gap, STONE, holes, dx=4)
        for z, up in ((high, True), (low, False)):
            for a, b in solid_spans(facade.x0, facade.x1, z, holes):
                quad = [(a, -0.03, z), (b, -0.03, z), (b, -0.03 + sink, z), (a, -0.03 + sink, z)]
                mb.face(quad, [(a, 0), (b, 0), (b, sink), (a, sink)], STONE, flip=not up)
        mb.tint = clean


def solid_spans(x0, x1, z, holes):
    spans, cursor = [], x0
    for hole in sorted(holes, key=lambda h: h.x0):
        if not hole.z0 <= z < hole_top(hole):
            continue
        half = (hole.x1 - hole.x0) / 2
        if isinstance(hole, Arch) and z > hole.z_spring:
            half = math.sqrt(max(hole.r**2 - (z - hole.z_spring) ** 2, 0))
        mid = hole_mid(hole)
        if mid - half > cursor:
            spans.append((cursor, mid - half))
        cursor = max(cursor, mid + half)
    if x1 > cursor + 1e-4:
        spans.append((cursor, x1))
    return spans


def ground_floor(ctx, mb, facade, style, centres, rng):
    items = ground_openings(facade, centres, style, rng)
    if style.ground == "rustic":
        items = coursed(items, style.ground_h)
    holes = [hole for hole, _ in items]
    z1 = style.ground_h
    trim = style.trim
    if style.ground == "rustic":
        mb.tint = trim
        rustic_wall(mb, facade, z1, holes)
        depth_from, mat = -0.03, STONE
    else:
        mb.tint = trim if style.ground == "arches" else P.PLASTER_GREY if style.ground == "shops" else P.STUCCO[style.colour]
        mat = STONE if style.ground == "arches" else STUCCO
        mb.wall(plane_map((0, 0, 0)), facade.x0, facade.x1, 0, z1, mat, holes, dx=1.1)
        depth_from = 0.0
    front, back = plane_map((0, depth_from, 0)), plane_map((0, SHOP_REVEAL, 0))
    for hole in holes:
        mb.reveal(hole, front, back, SHOP_REVEAL, mat, skip_sill=hole.z0 < 0.1)
    for hole, use in items:
        if style.ground != "rustic":
            ground_frame(mb, hole, trim)
        if use == "shop":
            shopfront(ctx, mb, facade, hole, rng, P.PAINT[rng.choice(["walnut", "walnut", "green", "oxblood"])])
        elif use == "door":
            house_door(mb, hole, P.PAINT[rng.choice(["walnut", "brown", "green"])])
        else:
            add_pane(ctx, facade.frame, hole.x0, hole.x1, hole.z0, hole.z1, SHOP_REVEAL, rng)
    mb.tint = scaled(trim, 0.88)
    for a, b in solid_spans(facade.x0, facade.x1, 0.2, [h for h in holes if h.z0 < 0.1]):
        inset = 0.26 if style.ground != "rustic" else 0.0
        a, b = (a + (inset if a > facade.x0 else 0)), (b - (inset if b < facade.x1 else 0))
        if b - a > 0.15:
            mb.box(a, b, -0.09, 0, 0, 0.62, STONE, skip="Yz")
    return items


def front(ctx, mb, facade, style, sweep_path=None):
    rng = random.Random(facade.seed)
    mb.frame = facade.frame
    floors = floor_plan(style, facade.height)
    centres = bay_centres(facade, style.bays)
    windows = []
    for level, (z, storey, kind) in enumerate(floors):
        for bay, x in enumerate(centres):
            use = "P" if (level, bay) in style.balconies else "AB"[bay % 2] if kind == "A" else kind
            width, height = OPENING[use]
            sill = z + sill_height(use, storey)
            windows.append((x, sill, use, level))
            facade.holes.append(Rect(x - width / 2, x + width / 2, sill, sill + height))
    colour = P.STUCCO[style.colour]
    mb.shade, mb.tint = Shader(facade), colour
    lattice_wall(mb, facade.x0, facade.x1, style.ground_h, facade.height, facade.holes, STUCCO, 0.66 if facade.detail > 1 else 1.7)
    add_reveals(mb, facade.holes, REVEAL, STUCCO)
    items = ground_floor(ctx, mb, facade, style, centres, rng)
    mb.shade, mb.tint = Shader(facade, 0.7), style.trim
    for x, sill, use, level in windows:
        add_window(ctx, facade, x, sill, use, style, rng)
    mb.sweep(STRING, [(facade.x0, 0, style.ground_h - 0.14), (facade.x1, 0, style.ground_h - 0.14)], STONE, cap=True)
    mb.tint = P.PLASTER_TRIM
    for z, storey, kind in floors[1:] if style.bands else []:
        mb.sweep(BAND, [(facade.x0, 0, z - 0.05), (facade.x1, 0, z - 0.05)], STUCCO, cap=True)
    if style.quoins:
        mb.tint = style.trim
        for x, side in ((facade.x0, 1), (facade.x1, -1)):
            quoins(mb, x, side, style.ground_h + 0.2, facade.height - CORNICE_H - 0.05, STONE)
    for level in {l for l, _ in style.balconies}:
        bays = sorted(b for l, b in style.balconies if l == level)
        for group in runs(bays):
            mb.tint = style.trim
            balcony(ctx, mb, facade.frame, centres[group[0]] - 1.05, centres[group[-1]] + 1.05, floors[level][0] + 0.12, STONE)
    return items, centres, floors


def runs(values):
    groups = []
    for v in values:
        if groups and v == groups[-1][-1] + 1:
            groups[-1].append(v)
        else:
            groups.append([v])
    return groups


def eaves(mb, style, path, height, spans):
    """Cornice along a horizontal path. spans: (frame, x0, x1) of the walls that get brackets."""
    rich = style.cornice == "classic"
    mb.shade = None
    if rich:
        mb.tint = P.PLASTER_TRIM if style.trim is P.PLASTER_TRIM else scaled(style.trim, 0.98)
        mat = STONE if style.trim is not P.PLASTER_TRIM else STUCCO
        base = height - CORNICE_H
        mb.sweep(CORNICE, [(x, y, base) for x, y in path], mat, cap=True)
    else:
        mb.tint = P.PAINT["walnut"]
        mb.sweep([(0, -0.03), (0.545, -0.03), (0.545, 0.0)], [(x, y, height) for x, y in path], WOOD)
    home = mb.frame
    for frame, x0, x1 in spans:
        mb.frame = frame
        if rich:
            modillions(mb, x0, x1, height - CORNICE_H, mat)
        else:
            rafters(mb, x0, x1, height, WOOD)
    mb.frame = home


def add_casement(ctx, frame, xc, sill_z, width, height, y, paint):
    size, own = ("tall", 2.1) if height > 1.4 else ("low", 1.1)
    paint = paint if size == "tall" else "white"
    ctx.put(f"casement_{size}_{paint}", frame @ shift(xc, y - 0.045, sill_z) @ stretch(width, 1, height / own))


def plain_side(ctx, mb, facade, style, dressed=False, every=3.6):
    """Cheap facade for courtyards and rear walls."""
    rng = random.Random(facade.seed)
    mb.frame = facade.frame
    margin = 1.0
    count = max(1, int((facade.x1 - facade.x0 - 2 * margin) / every))
    centres = [facade.x0 + margin + (facade.x1 - facade.x0 - 2 * margin) * (k + 0.5) / count for k in range(count)]
    width, height = OPENING["F"]
    levels = max(1, int((facade.height - 1.2) / 3.7))
    storey = (facade.height - 0.8) / levels
    for level in range(levels):
        for x in centres:
            if rng.random() < 0.86:
                sill = level * storey + 1.05
                facade.holes.append(Rect(x - width / 2, x + width / 2, sill, sill + height))
    mb.shade, mb.tint = Shader(facade), P.STUCCO[style.colour]
    lattice_wall(mb, facade.x0, facade.x1, 0, facade.height, facade.holes, STUCCO, 2.6)
    add_reveals(mb, facade.holes, 0.2, STUCCO)
    for hole in facade.holes:
        x, sill = hole_mid(hole), hole.z0
        ctx.put("window_F", facade.frame @ shift(x, 0, sill))
        closed = add_shutters(ctx, facade.frame, x, sill, "F", style.shutters, rng) if rng.random() < 0.6 else False
        if not closed:
            add_casement(ctx, facade.frame, x, sill, width, height, 0.2, "white" if style.shutters != "brown" else "walnut")
            add_pane(ctx, facade.frame, hole.x0, hole.x1, hole.z0, hole.z1, 0.2, rng)
    if dressed:
        mb.shade, mb.tint = Shader(facade, 0.7), style.trim
        z = style.ground_h - 0.14
        if all(not h.z0 - 0.3 < z < h.z1 + 0.3 for h in facade.holes):
            mb.sweep(STRING, [(facade.x0, 0, z), (facade.x1, 0, z)], STONE, cap=True)
        mb.box(facade.x0, facade.x1, -0.07, 0, 0, 0.62, STONE, skip="Yz")
