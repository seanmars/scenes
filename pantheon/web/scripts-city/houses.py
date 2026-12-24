"""Puts plan, styles, facades and roofs together, one mesh per row of houses."""

import random

import facades as F
import palette as P
import roofs as R
from city_kit import CityBuilder, house_matrix, shift, stretch, turn
from city_plan import GROUND, HOUSES, PITCH
from mathutils import Matrix, Vector
from styles import STYLES

HERO_ROWS = "NWE"
VISIBLE_FRONT = {"N6": (28.0, 34.0), "N1": None, "N7": None}


def _side_plane(house, end):
    if house.facing in ("-y", "+y"):
        x = {("-y", 0): house.x0, ("-y", 1): house.x1, ("+y", 0): house.x1, ("+y", 1): house.x0}[(house.facing, end)]
        return "x", x, house.y0, house.y1
    y = {("+x", 0): house.y0, ("+x", 1): house.y1, ("-x", 0): house.y1, ("-x", 1): house.y0}[(house.facing, end)]
    return "y", y, house.x0, house.x1


def neighbour(house, end):
    axis, value, low, high = _side_plane(house, end)
    for other in HOUSES:
        if other is house:
            continue
        near = (other.x0, other.x1) if axis == "x" else (other.y0, other.y1)
        span = (other.y0, other.y1) if axis == "x" else (other.x0, other.x1)
        if min(abs(v - value) for v in near) < 0.01 and min(high, span[1]) - max(low, span[0]) > 1.0:
            return other
    return None


def front_range(house):
    if house.key not in VISIBLE_FRONT:
        return 0.0, house.width
    world = VISIBLE_FRONT[house.key]
    if world is None:
        return None
    return house.x1 - world[1], house.x1 - world[0]


def gable_wall(mb, house, end, low, colour):
    d, h = house.depth, house.height
    x = 0.0 if end == 0 else house.width
    top = R.roof_height(d / 2, d, h) - 0.02 if house.roof == "gable" else h
    shoulder = h + PITCH * R.OVERHANG - 0.02 if house.roof == "gable" else h
    ring = [(d, low), (0, low), (0, shoulder), (d / 2, top), (d, shoulder)]
    mb.shade, mb.tint = None, P.STUCCO[colour]
    mb.polygon([(x, y, z) for y, z in ring], F.STUCCO, x_dir=(0, -1, 0), flip=end == 1)


def side_frame(house, end):
    if end == 0:
        return shift(0, house.depth, 0) @ turn(-90)
    return shift(house.width, 0, 0) @ turn(90)


def build_house(ctx, mb, house, index):
    style = STYLES[house.key]
    detail = 2 if house.key[0] in HERO_ROWS else 1
    home = house_matrix(house, GROUND)
    w, d, h = house.width, house.depth, house.height
    seed = 100 + index
    facts = {"house": house, "style": style, "frame": home, "front": None}
    span = front_range(house)
    if span:
        front = F.Facade(home, w, h, *span, seed, detail)
        facts["front"] = F.front(ctx, mb, front, style)
        facts["span"] = span
    else:
        F.plain_side(ctx, mb, F.Facade(home, w, h, 0, w, seed, 1), style)
    exposed = []
    for end in (0, 1):
        other = neighbour(house, end)
        exposed.append(other is None)
        mb.frame = home
        if other is None:
            side = F.Facade(home @ side_frame(house, end), d, h, 0, d, seed + 50 + end, 1)
            F.plain_side(ctx, mb, side, style, dressed=True, every=3.2)
        else:
            gable_wall(mb, house, end, min(h, other.height) - 1.2, style.colour)
    back = F.Facade(home @ shift(w, d, 0) @ turn(180), w, h, 0, w, seed + 60, 1)
    F.plain_side(ctx, mb, back, style, every=4.0)
    mb.frame = home
    add_eaves(mb, house, style, home, exposed, span)
    if house.roof == "gable":
        R.pitched_roof(mb, w, d, h, *exposed, seed, detail)
        add_gable_extras(ctx, mb, house, style, exposed, seed)
    else:
        add_terrace(ctx, mb, house, style, seed)
    if span:
        pipe_x = span[0] + 0.16 if not exposed[0] or style.quoins else span[0] + 0.3
        mb.shade = None
        R.downpipe(mb, pipe_x, h, detail)
    return facts


def add_eaves(mb, house, style, home, exposed, span):
    w, d, h = house.width, house.depth, house.height
    path = [(0, 0), (w, 0)]
    spans = [(home, *(span or (0, w)))]
    if exposed[0]:
        path.insert(0, (0, d))
        spans.append((home @ side_frame(house, 0), 0, d))
    if exposed[1]:
        path.append((w, d))
        spans.append((home @ side_frame(house, 1), 0, d))
    F.eaves(mb, style, path, h, spans)
    mb.shade, mb.tint = None, P.PLASTER_TRIM
    if house.roof == "gable":
        o = R.OVERHANG
        mb.sweep([(0, -0.25), (0.12, -0.18), (0.12, -0.04), (o, -0.01), (o, 0.0)], [(w, d, h), (0, d, h)], F.STUCCO, cap=True)
        rim = [(-o if exposed[0] else 0, -o, h - 0.02), (w + o if exposed[1] else w, -o, h - 0.02)]
        if exposed[0]:
            rim.insert(0, (-o, d + o, h - 0.02))
        if exposed[1]:
            rim.append((w + o, d + o, h - 0.02))
        R.gutter(mb, rim)


def add_gable_extras(ctx, mb, house, style, exposed, seed):
    rng = random.Random(seed + 7)
    w, d, h = house.width, house.depth, house.height
    low, high = (4.5 if exposed[0] else 1.2), (w - 4.5 if exposed[1] else w - 1.2)
    for _ in range(rng.choice([2, 3])):
        x, y = rng.uniform(low, high), rng.uniform(4.5, d - 4.5)
        ctx.put("antenna", mb.frame @ shift(x, y, R.roof_height(y, d, h) - 0.1) @ turn(rng.uniform(0, 360)))
    for _ in range(rng.choice([2, 2, 3])):
        x, y = rng.uniform(low, high), rng.choice([rng.uniform(3.2, 5.5), rng.uniform(d - 5.5, d - 3.0)])
        R.chimney(mb, x, y, R.roof_height(y, d, h), rng, style.colour)
    if w >= 14 and rng.random() < 0.45 and high - low > 6:
        x = rng.uniform(low + 1.5, high - 5)
        R.altana(ctx, mb, x, x + 3.6, d / 2 - 1.7, d / 2 + 1.7, h + 1.6, 3.1, rng.choice(["cream", "ochre", "rose", "apricot"]), seed)


def add_terrace(ctx, mb, house, style, seed):
    w, d, h = house.width, house.depth, house.height
    R.terrace_floor(mb, w, d, h)
    R.parapet(mb, 0, w, 0, d, h, 0.95, style.colour)
    home = mb.frame
    rng = random.Random(seed + 3)
    for k in range(int(w / 1.7)):
        kind = rng.choice(["planter_laurel", "planter_laurel", "planter_oleander"])
        size = rng.uniform(0.85, 1.25)
        ctx.put(kind, mb.frame @ shift(0.75 + 1.7 * k, 0.75, h) @ turn(rng.uniform(0, 360)) @ stretch(size, size, size))
    ctx.put("umbrella_open", mb.frame @ shift(w - 2.6, 2.4, h) @ turn(rng.uniform(-20, 20)))
    ctx.put("cafe_table", mb.frame @ shift(w - 2.1, 2.0, h))
    for angle in (0, 90, 180, 270):
        ctx.put("cafe_chair", mb.frame @ shift(w - 2.1, 2.0, h) @ turn(angle + 10) @ shift(0, -0.66))
    ctx.put("antenna", mb.frame @ shift(w * 0.35, d * 0.55, h + 3.4) @ turn(seed * 40))
    colour = {"cream": "ochre", "ochre": "cream", "sand": "apricot"}.get(style.colour, "cream")
    R.altana(ctx, mb, 1.0, w * 0.62, 4.2, d - 1.0, h, 2.9, colour, seed)
    mb.frame = home


def build(ctx):
    rows, facts = {}, []
    for index, house in enumerate(HOUSES):
        key = house.key[0]
        mb = rows.setdefault(key, CityBuilder(f"Houses_{key}"))
        before = mb.triangles()
        facts.append(build_house(ctx, mb, house, index))
        print(f"  house {house.key} {mb.triangles() - before}")
        mb.frame, mb.shade = Matrix.Identity(4), None
    return rows, facts
