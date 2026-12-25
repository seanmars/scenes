"""The six exedrae of the rotunda with their columns, the inner architrave and the chambers above it.

135 and 225 are bare Roman brick, 45 and 315 keep a marble cladding, 90 and 270 have a curved wall behind the royal tombs.
Bay frame: x to the viewer's right, y outward, the centre of the rotunda at the origin.
"""

import math
import random

import numpy as np
from mathutils import Vector

import dims as D
import kit
import orders
from parts.cladding import (
    FLUSH_D,
    GIALLO,
    GREEN,
    PAVONAZZETTO,
    PORPHYRY,
    WEATHERED,
    WHITE,
    Cladding,
    Ellipse,
    PlanPath,
    SegmentArch,
    Skyline,
    Surface,
    base_profile,
    cap_profile,
    carved_cornice,
    concave,
    cumulative,
    curved_ceiling,
    divisions,
    flat,
    inset,
    on_circle,
    place_bays,
    put,
    shifted,
)
from parts.rotunda_walls import (
    AFRICANO,
    BIGIO,
    DADO_BASE,
    EXEDRA_CORNER,
    FACE_D,
    FACE_R,
    FRAME_LIP,
    FRIEZE_Z,
    GIALLO_SHAFT,
    LARGE,
    PAVONAZZETTO_SHAFT,
    PILASTER_D,
    PILASTER_FLUTES,
    PILASTER_OVERLAP,
    PILASTER_W,
    SMALL_COURSES,
    Z_CAPITAL_TOP,
    Z_GROUND,
    Z_REGISTER,
    Z_SMALL_ORDER,
    Z_STRING,
    architrave,
    dado,
    dado_slabs,
    large_column,
    niche_frame,
    oval_bowl,
    patched_field,
    string_moulding,
)

BRICK, BRICK_YELLOW, PLASTER = "brick_roman", "brick_yellow", "terracotta_aged"
STUCCO, CREAM, OCHRE, BOARDS = "stucco_white", "marble_giallo_pale", "marble_giallo_senese", "wood_walnut"
ROSSO, IRON, DARK = "marble_rosso", "iron_dark", "void_dark"

HALF_ANGLE = D.EXEDRA_HALF_ANGLE
BACK_R = D.EXEDRA_TRAPEZOID_BACK_R
SIDE_START_R = 22.70
SIDE_LENGTH = BACK_R - SIDE_START_R
CORNER_ANGLE = HALF_ANGLE + math.degrees(math.asin(FACE_D / BACK_R))
BACK_EDGE = math.radians(CORNER_ANGLE) * BACK_R
FOLD = PILASTER_D + PILASTER_W / 2 - PILASTER_OVERLAP
BACK_LIMIT = BACK_EDGE - FOLD
SIDE_LIMITS = (FACE_R + PILASTER_W - PILASTER_OVERLAP - SIDE_START_R, SIDE_LENGTH - FOLD)

CURVE_R, CURVE_Y = D.EXEDRA_SEMICIRCLE_R, D.EXEDRA_SEMICIRCLE_CENTRE_R
CURVE_LIMIT = math.acos((EXEDRA_CORNER.y + PILASTER_W - PILASTER_OVERLAP - CURVE_Y) / CURVE_R) * CURVE_R
CURVE_DISC_S = CURVE_LIMIT - 0.95

BEAM_BACK_R = D.EXEDRA_COLUMN_R + orders.UPPER_RATIO * D.INNER_COLUMN_D / 2
BEAM_OVERLAP = 0.17
Z_ARCHITRAVE_TOP = Z_CAPITAL_TOP + FRIEZE_Z
ATTIC_BACK_R = 22.85
ATTIC_WINDOW = (1.015, 14.70, 18.60)
Z_CHAMBER_WALL, Z_CHAMBER_TOP = 13.90, 18.75
Z_CEILING = 11.90
CEILING_COVE = 0.25

SHAFTS = {
    45.0: GIALLO_SHAFT,
    225.0: GIALLO_SHAFT,
    315.0: GIALLO_SHAFT,
    90.0: PAVONAZZETTO_SHAFT,
    135.0: PAVONAZZETTO_SHAFT,
    270.0: PAVONAZZETTO_SHAFT,
}

MIDDLE_NICHE = SegmentArch(0.0, 0.95, 2.00, 5.57, 5.77)
SIDE_NICHES = [SegmentArch(sign * 3.06, 0.91, 1.92, 4.70, 4.92) for sign in (-1, 1)]
BRICK_NICHE_DEPTH = 0.62
SCAR = [(0.0, 5.40), (0.95, 5.50), (1.02, 5.47), (1.30, 5.98), (1.85, 6.12), (2.60, 6.22), (3.40, 6.26), (4.10, 6.12), (4.55, 6.05), (5.40, 6.05)]
UPPER_FACE = 0.045
ARCHES = [
    ((0.0, 4.43), 5.03, 5.60, 55),
    ((0.0, 7.00), 0.83, 1.32, 92),
    ((0.0, MIDDLE_NICHE.zc), MIDDLE_NICHE.r + 0.004, MIDDLE_NICHE.r + 0.72, 25),
    ((-3.06, 5.50), 0.95, 1.45, 45),
    ((3.06, 5.50), 0.95, 1.45, 45),
]
LAP = 0.04
CURVE_STRIP = (2.95, 0.35)
ANNUNCIATION, ANNUNCIATION_FRAME, ANNUNCIATION_DEPTH = (-0.92, 0.92, 1.90, 5.66), 0.34, 0.35
Z_CLAD_LEDGE = (2.06, 2.20)
SIDE_BUSTS = {"reach": 0.525, "z": 4.05, "size": (0.62, 1.05), "depth": 0.30}
PLATFORM_R, PLATFORM_Z = 23.06, 0.15
PLATFORM_EDGE = 0.36


def side_wall(side):
    """Side wall of a trapezoidal exedra, parallel to the radius and one pilaster depth outside it. s runs to the viewer's right."""
    along, outward = on_circle(1.0, side * HALF_ANGLE), Vector((side * math.cos(math.radians(HALF_ANGLE)), -math.sin(math.radians(HALF_ANGLE))))
    front, back = (along * r + outward * PILASTER_D for r in (SIDE_START_R, BACK_R))
    return flat((*front, 0), (*along, 0)) if side < 0 else flat((*back, 0), (*-along, 0))


def side_span(side, low, high):
    """Range of s for distances low to high behind the start of the side wall."""
    return (low, high) if side < 0 else (SIDE_LENGTH - high, SIDE_LENGTH - low)


def trapezoid_walls():
    """(surface, s0, s1) of the back wall and the two side walls between the pilasters."""
    sides = [(side_wall(side), *side_span(side, *SIDE_LIMITS)) for side in (-1, 1)]
    return (concave(BACK_R), -BACK_LIMIT, BACK_LIMIT), *sides


def rear_pilasters():
    mesh = orders.folded_pilaster_mesh(D.INNER_COLUMN_H, PILASTER_W, PILASTER_D, GIALLO_SHAFT, WEATHERED, PILASTER_FLUTES, LARGE)
    for side, turn in ((-1, HALF_ANGLE), (1, -90 - HALF_ANGLE)):
        t = math.radians(turn)
        for azimuth in D.EXEDRA_TRAPEZOID_AZIMUTHS:
            put(mesh, azimuth, on_circle(BACK_R, side * CORNER_ANGLE), front=(math.sin(t), -math.cos(t)))


def columns():
    for azimuth, shaft in SHAFTS.items():
        for side in (-1, 1):
            plan = on_circle(D.EXEDRA_COLUMN_R, side * D.EXEDRA_COLUMN_OFFSET_ANGLE)
            for mesh in large_column(shaft):
                put(mesh, azimuth, plan, front=-plan)


def inner_architrave(c, back):
    """White architrave round the walls and along the back of the column beam. back: face line of the walls, left to right."""
    half = math.degrees(math.atan2(back[-1].x, back[-1].y))
    beam = [on_circle(BEAM_BACK_R, a) for a in np.linspace(half, -half, 11)]
    if back[-1].length < BEAM_BACK_R + 0.01:
        beam = beam[1:-1]
    path = PlanPath([*back, *beam], closed=True)
    c.course([(-BEAM_OVERLAP, 0), *architrave(), (-0.20, FRIEZE_Z)], path, Z_CAPITAL_TOP, WHITE)
    return path


def beam_soffit(c):
    """Underside of the column beam with three sunk panels, each with an iron hook."""
    r0, depth = BEAM_BACK_R - BEAM_OVERLAP + LAP, BEAM_BACK_R - FACE_R - 2 * (BEAM_OVERLAP - LAP)
    surface, reach = curved_ceiling(r0, Z_CAPITAL_TOP + 0.004), math.radians(HALF_ANGLE + 0.4) * r0
    between = math.radians((HALF_ANGLE + D.EXEDRA_COLUMN_OFFSET_ANGLE) / 2) * r0
    panels = [kit.Rect(s - half, s + half, 0.11, depth - 0.11) for s, half in ((-between, 0.62), (0, 0.82), (between, 0.62))]
    c.wall(surface, -reach, reach, 0, depth, WHITE, holes=panels)
    for panel in panels:
        rect = (panel.x0, panel.x1, panel.z0, panel.z1)
        steps = [(-0.01, -0.004), (0, -0.004), (0.004, -0.018), (0.040, -0.036), (0.052, -0.036), (0.056, -0.055)]
        c.frame(surface, rect, steps, WHITE)
        c.field(surface, inset(rect, 0.056), -0.055, WHITE)
        hook(c, surface.point((panel.x0 + panel.x1) / 2, depth / 2, -0.055))


def hook(c, top):
    x, y, z = top
    c.mb.box(x - 0.012, x + 0.012, y - 0.012, y + 0.012, z - 0.075, z, IRON, skip="Z")
    c.mb.box(x - 0.012, x + 0.075, y - 0.012, y + 0.012, z - 0.095, z - 0.075, IRON)


def attic_back(c, half_angle, z_top, window=False):
    """Inner face of the attic wall above the column beam, seen from the exedra."""
    r, z0 = ATTIC_BACK_R, Z_ARCHITRAVE_TOP
    surface = Surface(lambda s, z, d: Vector((*on_circle(r + d, -math.degrees(s / r)), z)), 0.6)
    reach, holes = math.radians(half_angle) * r, []
    if window:
        half, low, high = ATTIC_WINDOW
        half = math.asin(half / r) * r
        holes = [kit.Rect(-half, half, low, high)]
    c.wall(surface, -reach, reach, z0, z_top + LAP, BRICK, holes=holes)
    ledge = curved_ceiling(r, z0)
    c.wall(ledge, -reach, reach, 0, r - BEAM_BACK_R - 0.13, WHITE)


def vault_curve(r_back, r_front, z0, z1, steps=14):
    """Quarter ellipse from the back wall to the crown at the attic wall, as (radius, height)."""
    return [(r_front + (r_back - r_front) * math.cos(t), z0 + (z1 - z0) * math.sin(t)) for t in np.linspace(0, math.pi / 2, steps + 1)]


def trapezoid_chamber(window):
    """Dark brick chamber behind the attic wall: back wall, quarter vault and side walls."""
    c = Cladding("ExedraChamberOpen" if window else "ExedraChamber")
    back = concave(BACK_R)
    c.wall(back, -BACK_EDGE, BACK_EDGE, Z_ARCHITRAVE_TOP - 0.03, Z_CHAMBER_WALL, BRICK)
    curve = vault_curve(BACK_R, ATTIC_BACK_R - LAP, Z_CHAMBER_WALL, Z_CHAMBER_TOP)
    shares = np.linspace(-1, 1, 19)
    rows = []
    for r, z in curve:
        limit = HALF_ANGLE + math.degrees(math.asin(FACE_D / r))
        rows.append([(*on_circle(r, share * limit), z) for share in shares])
    c.mb.grid(rows, shares * BACK_EDGE, cumulative(curve), BRICK)
    outline = [(ATTIC_BACK_R - 0.1, Z_ARCHITRAVE_TOP - 0.03), (BACK_R, Z_ARCHITRAVE_TOP - 0.03), *curve, (ATTIC_BACK_R - 0.1, Z_CHAMBER_TOP)]
    for side in (-1, 1):
        surface = side_wall(side)
        points = [surface.point(side_span(side, r - SIDE_START_R, 0)[0 if side < 0 else 1], z, 0) for r, z in outline]
        c.mb.polygon(points, BRICK, x_dir=points[1] - points[0], flip=side > 0)
    marble_blocks(c, back)
    attic_back(c, HALF_ANGLE + 0.6, Z_CHAMBER_TOP, window)
    return c


def marble_blocks(c, back, places=(-2.35, 0.0, 2.35)):
    """Projecting marble blocks above the inner architrave."""
    for s in places:
        rect = (s - 0.30, s + 0.30, 11.55, 11.92)
        c.frame(back, rect, [(0, 0), (0, 0.350), (0.015, 0.365)], WEATHERED)
        c.field(back, inset(rect, 0.015), 0.365, WEATHERED)


def curve_end(r):
    """Angle on the curved wall where it meets the circle r about the centre of the rotunda."""
    return math.acos((r * r - CURVE_R**2 - CURVE_Y**2) / (2 * CURVE_Y * CURVE_R))


def curved_vault(z0, z1, step=0.3):
    """Quarter vault over the curved wall, leaning toward the attic wall. s along the wall, z up the curve."""
    height, run = z1 - z0, CURVE_Y + CURVE_R - ATTIC_BACK_R
    length = cumulative([(run * math.cos(t), height * math.sin(t)) for t in np.linspace(0, math.pi / 2, 40)])[-1]

    def point(s, z, _):
        a, t = s / CURVE_R, z / length * math.pi / 2
        foot = Vector((CURVE_R * math.sin(a), CURVE_Y + CURVE_R * math.cos(a)))
        crown = Vector((foot.x, math.sqrt((ATTIC_BACK_R - LAP) ** 2 - foot.x**2)))
        return Vector((*foot.lerp(crown, 1 - math.cos(t)), z0 + height * math.sin(t)))

    return Surface(point, step, step), length


def curved_chamber():
    """Open chamber above 270."""
    c = Cladding("ExedraChamberCurved")
    end = curve_end(ATTIC_BACK_R)
    reach = end * CURVE_R
    wall = concave(CURVE_R, CURVE_Y, 0.3)
    c.wall(wall, -reach, reach, Z_ARCHITRAVE_TOP - 0.03, Z_CHAMBER_WALL, BRICK)
    vault, length = curved_vault(Z_CHAMBER_WALL, Z_CHAMBER_TOP)
    c.field(vault, (-reach, reach, 0, length), 0, BRICK)
    marble_blocks(c, wall, (-3.3, 0.0, 3.3))
    tip = on_circle(CURVE_R, math.degrees(end), CURVE_Y)
    attic_back(c, math.degrees(math.atan2(tip.x, tip.y)) + 0.3, Z_CHAMBER_TOP, window=True)
    return c


def curved_loop(offset, height, count=48):
    """Closed line inside the face of the curved architrave and the back of the beam, seen from below."""
    r, front = CURVE_R - FACE_D - offset, BEAM_BACK_R + offset
    end = math.degrees(math.acos((front * front - r * r - CURVE_Y**2) / (2 * CURVE_Y * r)))
    wall = [on_circle(r, a, CURVE_Y) for a in np.linspace(-end, end, count)]
    limit = math.degrees(math.atan2(wall[-1].x, wall[-1].y))
    beam = [on_circle(front, a) for a in np.linspace(limit, -limit, 11)[1:-1]]
    return [(*p, height) for p in [*wall, *beam]]


def ceiling_steps(c, loops, mat):
    """Bands and risers between closed loops with equal point counts."""
    rows = [loop + loop[:1] for loop in loops]
    across = [0.0]
    for low, high in zip(loops, loops[1:]):
        across.append(across[-1] + math.dist(low[len(low) // 3], high[len(high) // 3]))
    c.mb.grid(rows, cumulative(rows[0]), across, mat)


def rectangle_loop(x0, x1, y0, y1, height):
    return [(x0, y1, height), (x1, y1, height), (x1, y0, height), (x0, y0, height)]


def side_panel_loop(side, x0, offset, height, count=48):
    """Sunk panel between the middle coffer and the curved frame."""
    loop = curved_loop(offset, height, count)
    arc, front = ([p for p in part if side * p[0] > x0 + 0.02] for part in (loop[:count], loop[count:]))
    back_y = CURVE_Y + math.sqrt((CURVE_R - FACE_D - offset) ** 2 - x0 * x0)
    front_y = math.sqrt((BEAM_BACK_R + offset) ** 2 - x0 * x0)
    inner = [(side * x0, front_y, height), (side * x0, back_y, height)]
    return [*arc, *front, *inner] if side > 0 else [*arc, *inner[::-1], *front]


def wooden_ceiling():
    """Dark flat ceiling above 90: a stepped frame along the wall, a long nested coffer in the middle, a sunk panel on each side."""
    c, z = Cladding("ExedraCeiling"), Z_ARCHITRAVE_TOP + 0.03
    ceiling_steps(c, [curved_loop(-0.12, z), curved_loop(0.30, z), curved_loop(0.30, z + 0.07), curved_loop(0.36, z + 0.07)], BOARDS)
    plane, half, front, back = z + 0.07, 1.42, 23.10, 25.42
    coffer = rectangle_loop(-half, half, front, back, plane)
    panels = [side_panel_loop(side, half + 0.30, 0.62, plane) for side in (-1, 1)]
    c.mb.polygon(curved_loop(0.36, plane), BOARDS, holes=[coffer, *panels], x_dir=(1, 0, 0))
    loops = [coffer]
    for k in range(1, 5):
        grow, rise = 0.27 * k, plane + 0.085 * k
        loops += [rectangle_loop(-half + grow - 0.27, half - grow + 0.27, front + (grow - 0.27) * 0.8, back - (grow - 0.27) * 0.8, rise)]
        loops += [rectangle_loop(-half + grow, half - grow, front + grow * 0.8, back - grow * 0.8, rise)]
    ceiling_steps(c, loops, BOARDS)
    c.mb.polygon(loops[-1], BOARDS, x_dir=(1, 0, 0))
    for panel in panels:
        top = [(x, y, height + 0.085) for x, y, height in panel]
        ceiling_steps(c, [panel, top], BOARDS)
        c.mb.polygon(top, BOARDS, x_dir=(1, 0, 0))
    return c


def flat_ceiling(c, path, mat):
    """Cove above the inner architrave and the curved ceiling frame inside it; returns the surface and its free rectangle."""
    rise = Z_CEILING - Z_CAPITAL_TOP
    cove = [(0, FRIEZE_Z), (0, rise - 0.26), (0.02, rise - 0.26), *orders.cavetto((0.02, rise - 0.25), (CEILING_COVE - 0.02, rise - 0.02), 7), (CEILING_COVE, rise - 0.02), (CEILING_COVE, rise)]
    c.course(cove, path, Z_CAPITAL_TOP, mat)
    r0 = BACK_R - FACE_D - CEILING_COVE + 0.04
    depth = r0 - BEAM_BACK_R - CEILING_COVE + 0.04
    return curved_ceiling(r0, Z_CEILING), (math.radians(HALF_ANGLE - 0.45) * r0, depth)


def plain_ceiling(c, path):
    """Closed ceiling of 45 behind the painted boards of the fittings."""
    surface, (reach, depth) = flat_ceiling(c, path, STUCCO)
    c.wall(surface, -reach, reach, 0, depth, STUCCO)


def painted_ceiling(c, path):
    """Ceiling of 315: three stepped coffers with an ochre band and a dark red field, dark red panels on the ribs between them."""
    surface, (reach, depth) = flat_ceiling(c, path, CREAM)
    coffers = [kit.Rect(a, b, 0.30, depth - 0.30) for a, b in ((-4.35, -2.15), (-1.42, 1.42), (2.15, 4.35))]
    c.wall(surface, -reach, reach, 0, depth, CREAM, holes=coffers)
    outer = [(-LAP, -0.004), (0, -0.004), (0, 0.035), (0.025, 0.045), (0.060, 0.045), (0.065, 0.028), (0.105, 0.028), (0.110, 0.012), (0.150, 0.012), (0.160, -0.006), (0.19, -0.006)]
    steps = [(0.32, -0.006), (0.345, -0.006), (0.345, -0.06), (0.46, -0.06), (0.47, -0.072), (0.50, -0.072), (0.50, -0.125), (0.61, -0.125), (0.62, -0.137)]
    steps += [(0.65, -0.137), (0.65, -0.17), (0.74, -0.17), (0.75, -0.155), (0.77, -0.155), (0.77, -0.195)]
    for coffer in coffers:
        rect = (coffer.x0, coffer.x1, coffer.z0, coffer.z1)
        for profile, mat in ((outer, CREAM), ([outer[-1], steps[0]], OCHRE), (steps, CREAM)):
            c.frame(surface, rect, profile, mat)
        bead_row(c, surface, inset(rect, 0.165), 0.025, -0.007)
        bead_row(c, surface, inset(rect, 0.32), 0.025, -0.007)
        c.field(surface, inset(rect, 0.77 - LAP), -0.19, ROSSO)
    for s in (-1.785, 1.785):
        c.edged(surface, (s - 0.19, s + 0.19, depth / 2 - 0.42, depth / 2 + 0.42), ROSSO, edge=CREAM, width=0.04)


def bead_row(c, surface, rect, width, d, pitch=0.045):
    """Row of beads laid on a flat frame, just inside a rectangle."""
    outer, inner = ([(s0, z0), (s1, z0), (s1, z1), (s0, z1)] for s0, s1, z0, z1 in (rect, inset(rect, width)))
    for side in range(4):
        ends = [(outer[side], outer[(side + 1) % 4]), (inner[side], inner[(side + 1) % 4])]
        length = math.dist(*ends[0])
        shares = np.linspace(0, 1, 2 * round(length / pitch) + 1)
        lines = [[np.add(a, np.subtract(b, a) * t) for t in shares] for a, b in ends]
        rows = []
        for across, rise in ((0, 0), (0.25, 0.011), (0.75, 0.011), (1, 0)):
            points = [p + (q - p) * across for p, q in zip(*lines)]
            rows.append([surface.point(s, z, d + rise * (0.25 + 0.75 * (k % 2))) for k, (s, z) in enumerate(points)])
        c.mb.grid(rows, shares * length, [0, 0.01, 0.022, 0.032], CREAM)


def veined_entablature():
    """Fasciae and a plain band of veined marble between two green strips, as at 45."""
    base = shifted(orders.architrave_profile(0.60), out=0.012)
    return [([(0, 0), *base, (0.030, 0.60)], PAVONAZZETTO), ([(0.030, 0.60), (0.030, 0.90), (0, 0.90)], PAVONAZZETTO)]


def ledge_dado(c, surface, s0, s1, z0, ledge, out, mat):
    """Tall pavonazzetto slabs below a moulded ledge."""
    low, high = ledge
    c.course(cap_profile(high - low, out), PlanPath(surface.path(s0, s1)), low, mat, cap=True)
    for a, b in divisions(s0, s1, max(1, round((s1 - s0) / 0.95))):
        c.tile(surface, (a, b, z0, low + 0.02), PAVONAZZETTO, 0.012)


def clad_wall(c, surface, s0, s1, upper, slab_count, holes=()):
    """Registers of 45 above the ledge: green ground, veined entablature, africano in giallo borders, upright slabs."""
    c.course(base_profile(*DADO_BASE), PlanPath(surface.path(s0, s1)), 0, WHITE)
    c.wall(surface, s0, s1, Z_CLAD_LEDGE[1] - 0.02, Z_CAPITAL_TOP + 0.02, GREEN, holes=holes)
    c.courses(veined_entablature(), PlanPath(surface.path(s0, s1)), Z_SMALL_ORDER)
    for a, b in upper:
        c.edged(surface, (a, b, 7.36, 8.98), AFRICANO, edge=GIALLO, width=0.22, matched=True)
    string_moulding(c, PlanPath(surface.path(s0, s1)))
    c.tiles(surface, np.linspace(s0, s1, slab_count + 1), Z_STRING[1], Z_CAPITAL_TOP + 0.02, [AFRICANO, GIALLO])


def annunciation_niche(c, wall):
    """Shallow niche of 45 in a door-like frame that stands on the altar."""
    s0, s1, z0, z1 = ANNUNCIATION
    width, depth, lap = ANNUNCIATION_FRAME, ANNUNCIATION_DEPTH, 0.02
    niche_frame(c, wall, ANNUNCIATION, width, PAVONAZZETTO, open_foot=True)
    c.frame(wall, (s0 - width, s1 + width, z0, z1 + width), [(width, FRAME_LIP), (width, -depth)], WEATHERED, open_foot=True)
    underside(c, wall, [(s, z0) for s in np.linspace(s0, s1, 6)], FRAME_LIP, -depth, WEATHERED)
    c.tile(wall, (s0 - lap, s1 + lap, z0 - lap, z1 + lap), WEATHERED, -depth + 0.004)
    for a, b in divisions(s0 - width, s1 + width, 3):
        c.tile(wall, (a, b, DADO_BASE[0] - 0.02, z0), PAVONAZZETTO, FRAME_LIP)


def bust_panel(c, wall, rect):
    """Giallo field of a side wall with two oval bowls for busts."""
    middle, z, size = (rect[0] + rect[1]) / 2, SIDE_BUSTS["z"], SIDE_BUSTS["size"]
    centres = [(middle + side * SIDE_BUSTS["reach"], z) for side in (-1, 1)]
    ovals = [Ellipse(*centre, size[0] / 2 + 0.02, size[1] / 2 + 0.02) for centre in centres]
    c.fillet(wall, rect)
    c.wall(wall, *inset(rect, 0.055), GIALLO, holes=ovals, d=FLUSH_D)
    rim = [(0.04, FLUSH_D), (0.04, FLUSH_D + 0.004), (0, FLUSH_D + 0.004)]
    for centre in centres:
        oval_bowl(c, wall, centre, size, rim, SIDE_BUSTS["depth"], WEATHERED)
    return ovals


def clad_exedra():
    """45: marble cladding of the 18th century with one framed niche in the middle."""
    c = Cladding("ExedraClad")
    (wall, *_), *sides = trapezoid_walls()
    s0, s1, z0, z1 = ANNUNCIATION
    jamb, end = s1 + ANNUNCIATION_FRAME, BACK_LIMIT - 0.24
    clad_wall(c, wall, -BACK_LIMIT, BACK_LIMIT, [(-end + 0.08, -1.21), (-0.99, 0.99), (1.21, end - 0.08)], 13, [kit.Rect(s0 - 0.05, s1 + 0.05, z0, z1 + 0.05)])
    annunciation_niche(c, wall)
    for a, b in ((-BACK_LIMIT, -jamb), (jamb, BACK_LIMIT)):
        ledge_dado(c, wall, a, b, DADO_BASE[0] - 0.02, Z_CLAD_LEDGE, 0.09, PAVONAZZETTO)
    for a, b in ((-end, -jamb - 0.24), (jamb + 0.24, end)):
        c.edged(wall, (a, b, 2.42, 6.02), GIALLO)
    for wall, s0, s1 in sides:
        ovals = bust_panel(c, wall, (s0 + 0.16, s1 - 0.16, 2.42, 6.02))
        clad_wall(c, wall, s0, s1, [(s0 + 0.16, s1 - 0.16)], 3, ovals)
        ledge_dado(c, wall, s0, s1, DADO_BASE[0] - 0.02, Z_CLAD_LEDGE, 0.09, PAVONAZZETTO)
    path = inner_architrave(c, wall_face())
    plain_ceiling(c, path)
    beam_soffit(c)
    return c


def flush_wall(c, surface, s0, s1, holes, fields, slab_count):
    """Finish of 315 below its present-day dress: flush slabs only, nothing stands out."""
    dado_slabs(c, surface, s0, s1, 1.0, FLUSH_D)
    c.wall(surface, s0, s1, 0, Z_CAPITAL_TOP + 0.02, GREEN, holes=holes)
    for a, b in fields:
        c.edged(surface, (a, b, 2.24, 6.02), GIALLO)
        c.edged(surface, (a, b, 7.42, 9.00), GIALLO, matched=True)
    for a, b in divisions(s0, s1, max(1, round((s1 - s0) / 1.6))):
        c.tile(surface, (a, b, 0, 0.47), WHITE)
        c.tile(surface, (a, b, Z_SMALL_ORDER, Z_REGISTER), PAVONAZZETTO)
    c.tiles(surface, np.linspace(s0, s1, slab_count + 1), Z_STRING[1], Z_CAPITAL_TOP + 0.02, [ROSSO, PAVONAZZETTO])


def flush_exedra():
    c = Cladding("ExedraFlush")
    back, *sides = trapezoid_walls()
    niche, depth = kit.Rect(-0.95, 0.95, 2.00, 5.75), 0.85
    flush_wall(c, *back, [niche], [(-BACK_LIMIT + 0.2, -1.25), (1.25, BACK_LIMIT - 0.2)], 11)
    c.edged(back[0], (-1.05, 1.05, 7.42, 9.00), GIALLO, matched=True)
    c.frame(back[0], (niche.x0, niche.x1, niche.z0, niche.z1), [(0, 0), (0, -depth)], BIGIO)
    c.tile(back[0], (niche.x0 - 0.02, niche.x1 + 0.02, niche.z0 - 0.02, niche.z1 + 0.02), BIGIO, -depth + 0.004)
    for surface, s0, s1 in sides:
        flush_wall(c, surface, s0, s1, [], [(s0 + 0.16, s1 - 0.16)], 3)
    path = inner_architrave(c, wall_face())
    painted_ceiling(c, path)
    beam_soffit(c)
    return c


def wall_face():
    return [on_circle(BACK_R - FACE_D, a) for a in np.linspace(-HALF_ANGLE, HALF_ANGLE, 19)]


def scar_line(rng):
    """Ragged border between the rough lower brickwork and the older face above it."""
    xs, zs = zip(*SCAR)
    points = []
    for s in np.linspace(-BACK_EDGE, BACK_EDGE, 97):
        jitter = rng.choice((-0.065, 0.0, 0.0, 0.065)) + rng.uniform(-0.02, 0.02)
        points.append((float(s), float(np.interp(abs(s), xs, zs)) + (jitter if abs(s) > 1.3 else 0.0)))
    return points


def underside(c, surface, points, d0, d1, mat):
    """Narrow soffit along a line of (s, z) points between two depths."""
    along = np.array(cumulative(points))
    c.mb.grid([[surface.point(s, z, d) for s, z in points] for d in (d0, d1)], along, [0, d1 - d0], mat)


def on_arch(s, z, margin):
    for (sc, zc), r0, r1, half in ARCHES:
        r, a = math.hypot(s - sc, z - zc), abs(math.degrees(math.atan2(s - sc, z - zc)))
        if r0 - margin < r < r1 + margin and a < half + 4:
            return True
    return False


def clamp_holes(rng):
    """Holes of the lost marble cladding: two double rows, two upright lines and a few strays."""
    wanted = [(s, z) for z in (6.86, 7.12, 8.86, 9.10) for s in np.arange(-4.2, 4.3, 0.26 if z in (7.12, 9.10) else 0.41)]
    wanted += [(side * s, z) for side in (-1, 1) for s in (1.02, 1.72) for z in np.arange(7.4, 8.8, 0.28)]
    wanted += [(rng.uniform(-4.2, 4.2), rng.uniform(6.9, 9.6)) for _ in range(26)]
    holes = []
    for s, z in wanted:
        s, z, half = s + rng.uniform(-0.09, 0.09), z + rng.uniform(-0.04, 0.04), rng.uniform(0.026, 0.048)
        hole = kit.Rect(s - half, s + half, z - half, z + half * rng.uniform(0.7, 1.1))
        apart = all(abs(s - (h.x0 + h.x1) / 2) > 0.13 or abs(z - (h.z0 + h.z1) / 2) > 0.13 for h in holes)
        if apart and abs(s) < BACK_LIMIT - 0.06 and not on_arch(s, z, 0.07) and not on_patch(s, z):
            holes.append(hole)
    return holes


PATCHES = [kit.Rect(s - 0.10, s + 0.10, 7.20, 7.20 + height) for s, height in ((-0.52, 0.19), (0.02, 0.15), (0.50, 0.20))]
PATCHES += [kit.Rect(s - 0.14, s + 0.14, 7.45, 7.68) for s in (-1.75, 1.70)] + [kit.Rect(-0.16, 0.13, 8.55, 8.68)]


def on_patch(s, z):
    return any(p.x0 - 0.08 < s < p.x1 + 0.08 and p.z0 - 0.08 < z < p.z1 + 0.08 for p in PATCHES)


def recess(c, surface, hole, d, depth, side_mat, back_mat):
    c.mb.reveal(hole, surface.at(d), surface.at(d - depth), depth, side_mat)
    c.field(surface, (hole.x0, hole.x1, hole.z0, hole.z1), d - depth, back_mat)


def brick_back_wall(c, back, rng):
    scar, niches = scar_line(rng), [MIDDLE_NICHE, *SIDE_NICHES]
    clamps = clamp_holes(rng)
    c.wall(back, -BACK_EDGE, BACK_EDGE, 0, 6.8, BRICK, holes=[*niches, Skyline(scar, 6.8)])
    upper = [Skyline(scar, 0.0), MIDDLE_NICHE, *clamps, *PATCHES]
    c.wall(back, -BACK_EDGE, BACK_EDGE, 5.0, Z_CAPITAL_TOP + 0.02, BRICK_YELLOW, holes=upper, d=UPPER_FACE)
    jamb_foot = float(np.interp(MIDDLE_NICHE.x1, *zip(*scar)))
    left, right = [p for p in scar if p[0] < MIDDLE_NICHE.x0], [p for p in scar if p[0] > MIDDLE_NICHE.x1]
    edge = [*left, (MIDDLE_NICHE.x0, jamb_foot), *MIDDLE_NICHE.head_line(), (MIDDLE_NICHE.x1, jamb_foot), *right]
    underside(c, back, edge, 0, UPPER_FACE, BRICK_YELLOW)
    for niche in niches:
        c.mb.reveal(niche, back.at(0), back.at(-BRICK_NICHE_DEPTH), BRICK_NICHE_DEPTH, BRICK)
        c.wall(back, niche.x0 - LAP, niche.x1 + LAP, niche.z0 - LAP, niche.zc + niche.r + LAP, BRICK, d=0.003 - BRICK_NICHE_DEPTH)
    for hole in clamps:
        recess(c, back, hole, UPPER_FACE, 0.09, BRICK, DARK)
    for hole in PATCHES:
        recess(c, back, hole, UPPER_FACE, 0.022, BRICK, BRICK)
    for centre, r0, r1, half in ARCHES:
        c.arch_band(back, centre, r0, r1, half, UPPER_FACE + 0.014, BRICK_YELLOW, segments=max(12, round(half / 2.5) * 2))
    for niche in SIDE_NICHES:
        half = math.degrees(math.asin(niche.half / niche.r)) + 3
        c.arch_band(back, (niche.xc, niche.zc), niche.r + 0.004, niche.r + 0.55, half, 0.014, BRICK)


def broken_skin(rng, columns, rows):
    """Heights of a weathered brick face: clusters of bricks that kept their front stand out, the rest is worn back."""
    noise = np.array([[rng.random() for _ in range(columns + 4)] for _ in range(rows + 4)])
    kernel = np.outer([1, 2, 3, 2, 1], [1, 2, 3, 2, 1]) / 81
    smooth = sum(kernel[i, j] * noise[i : i + rows, j : j + columns] for i in range(5) for j in range(5))
    level = np.quantile(smooth, 0.52)
    fade = np.minimum(np.linspace(0, 6, rows), 1) * np.minimum(np.linspace(6, 0, rows), 1)
    return np.where(smooth * (0.9 + 0.1 * fade[:, None]) > level, 0.014 + (smooth - level) * 0.30, 0.0)


def broken_bricks():
    """Broken outer bricks on both sides of the crucifix niche of 225."""
    c, rng, back = Cladding("ExedraBrokenBrick"), random.Random(225), concave(BACK_R)
    width, height, z0 = 0.125, 0.0645, 0.62
    for start in (-2.10, 1.00):
        heights = broken_skin(rng, 9, 64)
        for i, row in enumerate(heights):
            z, shift = z0 + i * height, (i % 2) * width / 2
            for j, d in enumerate(row):
                if d > 0:
                    s, d = start + j * width + shift + rng.uniform(-0.012, 0.012), d + rng.uniform(0, 0.012)
                    rect = (s, s + width * rng.uniform(0.86, 1.0), z + 0.004, z + height - 0.006)
                    c.frame(back, rect, [(0, 0), (0.002, d)], BRICK)
                    c.field(back, inset(rect, 0.002), d, BRICK)
    return c


def marble_course_remains(c, back, rng):
    """Remains of a course of marble blocks right below the inner architrave."""
    s = -BACK_LIMIT
    while s < BACK_LIMIT:
        end = min(s + rng.uniform(0.7, 1.7), BACK_LIMIT)
        rect = (s, end, 10.54 - rng.uniform(0.38, 0.52), Z_CAPITAL_TOP + 0.02)
        c.frame(back, rect, [(0.002, UPPER_FACE), (0.012, UPPER_FACE + 0.030)], WEATHERED)
        c.field(back, inset(rect, 0.012), UPPER_FACE + 0.030, WEATHERED)
        s = end


def brick_exedra():
    c, rng = Cladding("ExedraBrick"), random.Random(135)
    (back, _, _), *sides = trapezoid_walls()
    brick_back_wall(c, back, rng)
    marble_course_remains(c, back, rng)
    for surface, s0, s1 in sides:
        c.wall(surface, s0, s1, 0, Z_STRING[0] + 0.02, PLASTER)
        string_moulding(c, PlanPath(surface.path(s0, s1)))
        c.tiles(surface, np.linspace(s0, s1, 4), Z_STRING[1], Z_CAPITAL_TOP + 0.02, [GIALLO, AFRICANO])
        middle = (s0 + s1) / 2
        remains = PlanPath(surface.path(middle - 0.55, middle + 0.55))
        c.course([(0, 0), *shifted(orders.architrave_profile(0.62), out=0.015), (0, 0.62)], remains, 6.10, WEATHERED, cap=True)
    inner_architrave(c, wall_face())
    beam_soffit(c)
    return c


def curved_entablature():
    """Complete small entablature with carved cornice round 90 and 270."""
    architrave_h, frieze_h, cornice_h = SMALL_COURSES
    z1, z2, out = architrave_h, architrave_h + frieze_h, 0.07
    fasciae = [(0, 0), *shifted(orders.architrave_profile(architrave_h), out=0.047), (out, z1)]
    cornice = [(shifted(piece, out=out), mat) for piece, mat in carved_cornice(cornice_h, 0.18, z2, back=-out, mat=PAVONAZZETTO)]
    return [(fasciae, PAVONAZZETTO), ([(out, z1), (out, z2)], GREEN), *cornice]


def giallo_bays(c, wall, limit, z0, z1):
    """Three giallo fields between two green strips."""
    centre, width = CURVE_STRIP
    low, high = centre - width / 2, centre + width / 2
    for a, b in ((-limit + 0.15, -high), (-low, low), (high, limit - 0.15)):
        c.fillet(wall, (a, b, z0, z1))
        patched_field(c, wall, inset((a, b, z0, z1), 0.055), 0.95, 0.75, [GIALLO_SHAFT])


def dress_of_270(c, wall, limit):
    dado(c, wall, -limit, limit)
    c.wall(wall, -limit, limit, Z_GROUND - 0.01, Z_CAPITAL_TOP + 0.02, GREEN)
    giallo_bays(c, wall, limit, 2.42, 6.02)


def dress_of_90(c, wall, limit):
    """Flat skirting, a thin ledge, tall slabs and a shelf below the green ground."""
    for a, b in divisions(-limit, limit, 9):
        c.tile(wall, (a, b, 0, 0.47), PAVONAZZETTO)
    c.course(cap_profile(0.06, 0.05), PlanPath(wall.path(-limit, limit)), 0.45, GIALLO)
    ledge_dado(c, wall, -limit, limit, 0.49, (2.06, 2.22), 0.09, GIALLO_SHAFT)
    c.wall(wall, -limit, limit, 2.20, Z_CAPITAL_TOP + 0.02, GREEN)
    giallo_bays(c, wall, limit, 2.50, 6.10)


def curved_exedra(name, middle_disc, dress):
    """90 and 270: plain curved wall; the royal tombs stand in front of its lower half."""
    c = Cladding(name)
    wall, limit = concave(CURVE_R, CURVE_Y, 0.3), CURVE_LIMIT
    dress(c, wall, limit)
    path = PlanPath(wall.path(-limit, limit))
    c.courses(curved_entablature(), path, Z_SMALL_ORDER)
    low, high = 7.42, 9.02
    for centre in (-CURVE_DISC_S, 0.0, CURVE_DISC_S):
        c.edged(wall, (centre - 0.80, centre + 0.80, low, high), GIALLO, width=0.05)
        c.disc(wall, (centre, (low + high) / 2), 0.62, middle_disc if centre == 0 else AFRICANO)
    for a, b in ((0.94, CURVE_DISC_S - 0.94), (0.94 - CURVE_DISC_S, -0.94)):
        c.edged(wall, (a, b, low, high), GIALLO, width=0.05, matched=True)
    string_moulding(c, path)
    c.tiles(wall, np.linspace(-limit, limit, 16), Z_STRING[1], Z_CAPITAL_TOP + 0.02, [GIALLO, AFRICANO])
    end = curve_face_end()
    inner_architrave(c, [on_circle(CURVE_R - FACE_D, a, CURVE_Y) for a in np.linspace(-end, end, 49)])
    beam_soffit(c)
    return c


def curve_face_end():
    """Angle in degrees where the face line of the curved architrave meets the back of the column beam."""
    r = CURVE_R - FACE_D
    return math.degrees(math.acos((BEAM_BACK_R**2 - r * r - CURVE_Y**2) / (2 * CURVE_Y * r)))


def platform():
    """Low marble platform behind the columns of 315."""
    c, reach = Cladding("ExedraPlatform"), math.radians(CORNER_ANGLE + 0.25) * PLATFORM_R
    floor = Surface(lambda s, z, d: Vector((*on_circle(PLATFORM_R + z, math.degrees(s / PLATFORM_R)), PLATFORM_Z + d)), 0.5)
    nosing = [(-0.030, 0), (-0.030, 0.088), (-0.012, 0.098), (0, 0.108), (0.004, 0.122), (0, 0.138), (-0.012, PLATFORM_Z)]
    c.course(nosing, PlanPath(floor.path(-reach, reach)), 0, WHITE)
    for a, b in divisions(-reach, reach, 5):
        c.tile(floor, (a, b, 0.012, PLATFORM_EDGE), WHITE, 0)
    depth = BACK_R - PLATFORM_R + 0.02
    for low, high, count in ((PLATFORM_EDGE, 1.45, 6), (1.45, depth, 5)):
        for a, b in divisions(-reach, reach, count):
            c.tile(floor, (a, b, low, high), WEATHERED, 0)
    return c


def build():
    place_bays(brick_exedra(), [135.0, 225.0])
    place_bays(broken_bricks(), [225.0])
    place_bays(trapezoid_chamber(window=True), [225.0])
    place_bays(trapezoid_chamber(window=False), [135.0])
    place_bays(clad_exedra(), [45.0])
    place_bays(flush_exedra(), [315.0])
    place_bays(curved_exedra("ExedraCurved_90", AFRICANO, dress_of_90), [90.0])
    place_bays(wooden_ceiling(), [90.0])
    place_bays(curved_exedra("ExedraCurved_270", PORPHYRY, dress_of_270), [270.0])
    place_bays(curved_chamber(), [270.0])
    place_bays(platform(), [315.0])
    rear_pilasters()
    columns()
