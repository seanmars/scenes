"""Lower storey of the rotunda interior, z 0 to 13.05: piers, aedicules, apse and main entablature.

The exedrae are built by interior_exedrae.
"""

import math

import numpy as np
from mathutils import Vector

import dims as D
import kit
import orders
import semidome_mosaic
from parts import interior_exedrae
from parts.cladding import (
    COLLECTION,
    EGG_ROW,
    FLUSH_D,
    GIALLO,
    GREEN,
    LEAF_ROW,
    PAVONAZZETTO,
    PORPHYRY,
    WEATHERED,
    WHITE,
    Cladding,
    Ellipse,
    PlanPath,
    base_profile,
    cap_profile,
    carved_cornice,
    concave,
    cumulative,
    divisions,
    flat,
    inset,
    moulded_block,
    on_circle,
    place_bays,
    put,
    right_of,
    shifted,
    world,
)
from parts.rotunda_walls import (
    AFRICANO,
    APSE_FACE_X,
    BIGIO,
    DADO_BASE,
    DADO_CAP,
    FACE_D,
    FACE_R,
    FRAME_LIP,
    FRIEZE_Z,
    GIALLO_SHAFT,
    GRANITE,
    LARGE,
    OPENINGS,
    PASSAGE_FACE_X,
    PAVONAZZETTO_SHAFT,
    PILASTER_D,
    PILASTER_FLUTES,
    PILASTER_OVERLAP,
    PILASTER_W,
    SMALL,
    SMALL_ATTIC,
    SMALL_COURSES,
    SMALL_REUSED,
    Z_CAPITAL_TOP,
    Z_DADO,
    Z_GROUND,
    Z_REGISTER,
    Z_SMALL_ORDER,
    Z_STRING,
    Z_TOP,
    R,
    architrave,
    bead,
    chamber_box,
    dado,
    flat_entablature,
    large_column,
    niche_frame,
    opening_corner,
    oval_bowl,
    patched_field,
    string_moulding,
)

__all__ = ["FACE_D", "Cladding", "PlanPath", "bead", "concave", "cumulative", "divisions", "flat", "inset", "moulded_block", "on_circle", "put", "world"]

BRONZE = "bronze_patina"
MOSAIC = "mosaic_semidome"
PILASTER_EMBED = 0.22

PIER_PANELS = ((2.18, 3.04, GIALLO), (3.18, 5.11, AFRICANO), (5.25, 6.11, GIALLO))
PIER_PANEL_ARC, PIER_PANEL_WIDTH = D.BUST_NICHE_ARC, 1.07
PIER_SLAB_ARCS = (0.34, 1.20, 2.10)
PIER_DISC_ARC = 2.01
OVAL_FRAME = 0.14

AEDICULE_AZIMUTHS = D.AEDICULE_TRIANGULAR_AZIMUTHS + D.AEDICULE_SEGMENTAL_AZIMUTHS
AEDICULE_COLUMN_Y = -0.90
AEDICULE_BLOCK = 0.186
AEDICULE_COLUMN_H = Z_SMALL_ORDER - Z_DADO - AEDICULE_BLOCK - 0.001
AEDICULE_HALF, AEDICULE_DEPTH = 1.682, 1.095
AEDICULE_CORNICE_OUT = D.AEDICULE_PROJECTION - AEDICULE_DEPTH
AEDICULE_PLATE_Y, AEDICULE_PLATE_HALF = -0.10, 1.74
AEDICULE_FRAME = 0.27
AEDICULE_BEAM = 0.40
PODIUM_HALF, PODIUM_DEPTH = 1.95, 1.36
PEDIMENT_RISE = {False: 0.92, True: 0.99}
PEDIMENT_TIP = 0.03
RAKING_H = 0.34
TYMPANUM_BACK = 0.09
NICHE_BACKS = {67.5: "brick_roman", 157.5: WEATHERED, 202.5: WEATHERED}
GRANITE_AEDICULES = {67.5: SMALL_ATTIC, 292.5: SMALL_REUSED}
RAPHAEL_AZIMUTH = 247.5
RAPHAEL_WINDOW = (-1.10, 1.10, 0.59, 1.50)
RAPHAEL_VAULT = (-1.12, 1.12, 0.06, 1.52)
RAPHAEL_VAULT_BACK_Y = 0.55

CORNICE_Z = 1.561
MODILLION_SIZE = (0.185, 0.207, 0.390)
MODILLION_SPACING = 0.59
MODILLION_BACK_OUT, MODILLION_SOFFIT_Z = 0.360, CORNICE_Z + 0.704
SOFFIT_OUT = (MODILLION_BACK_OUT, 0.777)
SOFFIT_COFFER = (0.440, 0.700)
COFFER_STEPS = [(0, 0), (0.012, 0.022), (0.030, 0.026), (0.034, 0.065)]
CORNICE_OUT = 0.937
LEDGE_BACK = -0.17
APSE_BLOCK_HALF = D.APSE_FLANK_COLUMN_X - APSE_FACE_X
ARCHITRAVE_JOINTS = (40.4, 49.7, 85.3, 94.6, 140.3, 148.2, 211.6, 219.9, 229.1, 265.5, 274.7, 310.3, 319.5)

APSE_PILASTER_W, APSE_PILASTER_S = 1.05, 2.18
SEMIDOME_Y, SEMIDOME_R = 22.55, 4.60
SEMIDOME_DEPTH = D.APSE_CENTRE_R + D.APSE_R - SEMIDOME_Y
APSE_STONES = 5 * (GIALLO,) + 2 * (PAVONAZZETTO_SHAFT,) + (GIALLO_SHAFT,)
RED_LINE = 0.12


def corner_pilasters():
    for opening in OPENINGS:
        turn = math.radians(opening.lean + opening.splay)
        for side in (-1, 1):
            mesh = orders.corner_pilaster_mesh(
                D.INNER_COLUMN_H,
                PILASTER_W,
                PILASTER_D,
                PILASTER_EMBED,
                opening.shaft,
                WEATHERED,
                PILASTER_FLUTES,
                LARGE,
                lean=opening.lean,
                mirror=side > 0,
            )
            for azimuth in opening.azimuths:
                put(mesh, azimuth, (-side * opening.corner.x, opening.corner.y), front=(-side * math.sin(turn), -math.cos(turn)))


def pier_panels(c, wall, side, oval):
    centre = side * PIER_PANEL_ARC
    s0, s1 = centre - PIER_PANEL_WIDTH / 2, centre + PIER_PANEL_WIDTH / 2
    for z0, z1, mat in PIER_PANELS:
        if oval and mat == AFRICANO:
            oval_niche(c, wall, centre, (s0, s1, z0, z1))
        else:
            c.edged(wall, (s0, s1, z0, z1), mat, matched=True)


def oval_hole(centre):
    a, b = (size / 2 + 0.05 for size in D.BUST_NICHE_SIZE)
    return Ellipse(centre, D.Z_BUST_NICHE, a, b)


def oval_niche(c, wall, centre, rect):
    """Bust niche: an oval bowl behind a moulded frame, set into the africano panel."""
    c.fillet(wall, rect)
    c.wall(wall, *inset(rect, 0.055), AFRICANO, holes=[oval_hole(centre)], d=FLUSH_D)
    w = OVAL_FRAME
    frame = [(w, 0), (w, 0.030), (0.85 * w, 0.050), (0.62 * w, 0.060), (0.50 * w, 0.056), (0.45 * w, 0.044)]
    frame += [(0.18 * w, 0.040), (0.15 * w, 0.050), (0.04 * w, 0.050), (0, 0.036)]
    oval_bowl(c, wall, (centre, D.Z_BUST_NICHE), D.BUST_NICHE_SIZE, frame, D.BUST_NICHE_DEPTH, WHITE)
    bust_console(c, wall, centre)


def bust_console(c, wall, centre):
    """Small volute bracket on the lower edge of an oval frame with a two-step foot for the bust."""
    z = D.Z_BUST_NICHE - D.BUST_NICHE_SIZE[1] / 2
    origin = wall.point(centre, 0, 0).to_2d()
    face = flat((*origin, 0), (*-right_of(-origin.normalized()), 0))
    console_step(c, face, 0.13, z - 0.005, z + 0.035, -0.22, 0.10)
    console_step(c, face, 0.10, z + 0.035, z + 0.085, -0.20, 0.06)
    upper, lower = kit.arc_points(0.062, z - 0.050, 0.045, 90, -60, 9), kit.arc_points(0.052, z - 0.168, 0.030, 50, -120, 8)
    outline = [(0, z - 0.005), *upper, *lower, (0, z - 0.196)]
    half, groove = 0.085, 0.008
    section = [(1.0, 0), (0.80, 0), (0.72, groove), (0.30, groove), (0.22, 0), (-0.22, 0), (-0.30, groove), (-0.72, groove), (-0.80, 0), (-1.0, 0)]
    rows = [[face.point(x * half, up, max(d - sink, 0)) for x, sink in section] for d, up in outline]
    c.mb.grid(rows, [(1 - x) * half for x, _ in section], cumulative(outline), WHITE)
    for s, flip in ((-half, True), (half, False)):
        c.mb.polygon([face.point(s, up, d) for d, up in outline], WHITE, flip=flip)
        for (d, up), r in (((0.062, z - 0.050), 0.045), ((0.052, z - 0.168), 0.030)):
            volute_eye(c, face, math.copysign(half, s), up, d, r)


def volute_eye(c, face, s, z, d, radius):
    """Raised boss on the cheek of a scroll."""
    angles, out = np.linspace(0, 2 * math.pi, 13), math.copysign(1, s)
    rings = [(0.78, 0.0), (0.70, 0.006), (0.42, 0.006), (0.34, 0.002), (0.26, 0.009), (0.0, 0.012)]
    rows = [[face.point(s + out * lift, z + radius * r * math.sin(a), d + radius * r * math.cos(a)) for a in angles] for r, lift in rings]
    c.mb.grid(rows, angles * radius, [(1 - r) * radius for r, _ in rings], WHITE, flip=out > 0)


def console_step(c, face, half, z0, z1, d0, d1):
    c.field(face, (-half, half, z0, z1), d1, WHITE)
    c.mb.polygon([face.point(s, z1, d) for s, d in ((-half, d1), (half, d1), (half, d0), (-half, d0))], WHITE)
    c.mb.polygon([face.point(s, z0, d) for s, d in ((-half, d0), (half, d0), (half, d1), (-half, d1))], WHITE)
    for s, flip in ((-half, False), (half, True)):
        c.mb.polygon([face.point(s, z, d) for z, d in ((z0, d0), (z0, d1), (z1, d1), (z1, d0))], WHITE, flip=flip)


def roundel_register(c, wall, s0, s1):
    c.wall(wall, s0, s1, Z_REGISTER - 0.02, Z_STRING[0] + 0.02, GREEN)
    for centre in (-PIER_DISC_ARC, PIER_DISC_ARC):
        c.edged(wall, (centre - 0.78, centre + 0.78, 7.45, 8.90), GIALLO, width=0.05)
        c.disc(wall, (centre, 8.175), 0.60, AFRICANO)
    c.edged(wall, (-1.09, 1.09, 7.45, 8.90), GIALLO, width=0.05, matched=True)


def opening_at(azimuth):
    return next(o for o in OPENINGS for a in o.azimuths if abs((a - azimuth + 180) % 360 - 180) < 1e-6)


def pier_limits(azimuth):
    """Arcs of the wall between the two corner pilasters; the left end lies toward the larger azimuth."""
    covered = PILASTER_W - PILASTER_OVERLAP
    left, right = (math.radians(22.5 - opening_at(azimuth + turn).half_angle) * R - covered for turn in (22.5, -22.5))
    return -left, right


def pier(azimuth):
    c, wall = Cladding(f"Pier_{azimuth:05.1f}"), concave(R)
    s0, s1 = pier_limits(azimuth)
    oval, inner = azimuth in D.BUST_NICHE_AZIMUTHS, AEDICULE_HALF - 0.05
    for side, a, b in ((-1, s0, -inner), (1, inner, s1)):
        dado(c, wall, a, b)
        holes = [oval_hole(side * PIER_PANEL_ARC)] if oval else []
        c.wall(wall, a, b, Z_GROUND - 0.01, Z_SMALL_ORDER + 0.01, GREEN, holes=holes)
        pier_panels(c, wall, side, oval)
        c.courses(flat_entablature(), PlanPath(wall.path(a, b)), Z_SMALL_ORDER)
    roundel_register(c, wall, s0, s1)
    string_moulding(c, PlanPath(wall.path(s0, s1)))
    edges = [s0, *(-s for s in reversed(PIER_SLAB_ARCS)), *PIER_SLAB_ARCS, s1]
    c.tiles(wall, edges, Z_STRING[1], Z_CAPITAL_TOP + 0.02, [AFRICANO, GIALLO])
    place_bays(c, [azimuth])


class Pediment:
    """Upper outline of an aedicule: height at distance x of a line that lies u above the lower edge of the raking cornice."""

    def __init__(self, segmental):
        self.segmental = segmental
        self.reach = AEDICULE_HALF + AEDICULE_CORNICE_OUT
        rise = PEDIMENT_RISE[segmental] - PEDIMENT_TIP
        self.crown = Z_REGISTER + PEDIMENT_RISE[segmental]
        self.slope = rise / self.reach
        self.radius = (self.reach**2 + rise**2) / (2 * rise)

    def height(self, x, u):
        drop = RAKING_H - u
        if self.segmental:
            return self.crown - self.radius + math.sqrt((self.radius - drop) ** 2 - x * x)
        return self.crown - abs(x) * self.slope - drop * math.hypot(1, self.slope)

    def stations(self, reach, u):
        if not self.segmental:
            return [-reach, 0.0, reach]
        r = self.radius - RAKING_H + u
        end = math.asin(reach / r)
        return [r * math.sin(t) for t in np.linspace(-end, end, 33)]

    def reach_at(self, z, u):
        """Half width of the pediment at height z, measured on the line u."""
        if self.segmental:
            return math.sqrt((self.radius - RAKING_H + u) ** 2 - (z - self.crown + self.radius) ** 2)
        return (self.height(0, u) - z) / self.slope


def raking_cornice(c, pediment):
    leaf, *middle, (crown, _) = carved_cornice(RAKING_H, AEDICULE_CORNICE_OUT)
    soffit = [(-TYMPANUM_BACK, 0), leaf[0][0]]
    for profile, mat in [(soffit, WEATHERED), leaf, *middle, (crown[:-1], WEATHERED)]:
        points, us = [], []
        for out, up in profile:
            reach, y = AEDICULE_HALF + out, -AEDICULE_DEPTH - out
            front = [(x, y, pediment.height(x, up)) for x in pediment.stations(reach, up)]
            row = [(-reach, 0, front[0][2]), *front, (reach, 0, front[-1][2])]
            along = np.array(cumulative(row))
            points.append(row)
            us.append(along - along[-1] / 2)
        us, vs = np.array(us), np.array(cumulative(profile))
        if mat in (EGG_ROW, LEAF_ROW):
            us, vs = c.ornament_uv(us, profile, mat)
        c.mb.grid(points, us, vs, mat)
    edge = points[-1][1:-1]
    c.mb.grid([edge, [(x, 0, z) for x, _, z in edge]], us[-1][1:-1], [0, -edge[0][1]], WEATHERED)


def tympanum(c, pediment):
    y, foot, lap = TYMPANUM_BACK - AEDICULE_DEPTH - 0.02, Z_REGISTER - 0.02, 0.03
    half = pediment.reach_at(foot, lap)
    top = [(x, y, pediment.height(x, lap)) for x in reversed(pediment.stations(half, lap)[1:-1])]
    c.mb.polygon([(-half, y, foot), (half, y, foot), *top], GREEN, x_dir=(1, 0, 0), uv_offset=c.uv_shift())


def aedicule_entablature(c):
    w, p = AEDICULE_HALF, AEDICULE_DEPTH
    path = PlanPath([(-w, 0), (-w, -p), (w, -p), (w, 0)])
    architrave_h, frieze_h, cornice_h = SMALL_COURSES
    frieze_top = architrave_h + frieze_h
    c.course([*orders.architrave_profile(architrave_h), (0, architrave_h)], path, Z_SMALL_ORDER, WHITE)
    c.course([(0, architrave_h), (0, frieze_top)], path, Z_SMALL_ORDER, GREEN)
    c.courses(carved_cornice(cornice_h, AEDICULE_CORNICE_OUT, frieze_top, back=-TYMPANUM_BACK), path, Z_SMALL_ORDER)
    aedicule_soffit(c)


def aedicule_soffit(c):
    """The architrave spans from column to column; behind it the ceiling lies a full architrave higher."""
    w, z, high = AEDICULE_HALF, Z_SMALL_ORDER, Z_SMALL_ORDER + SMALL_COURSES[0]
    x, y0, y1 = w - AEDICULE_BEAM, AEDICULE_BEAM - AEDICULE_DEPTH, AEDICULE_PLATE_Y
    for a0, a1, b0, b1 in ((-w, w, -AEDICULE_DEPTH, y0), (-w, -x, y0, 0), (x, w, y0, 0)):
        c.mb.polygon([(a0, b1, z), (a1, b1, z), (a1, b0, z), (a0, b0, z)], WHITE, x_dir=(1, 0, 0), uv_offset=c.uv_shift())
    corners = [(-x, y1), (x, y1), (x, y0), (-x, y0)]
    fasciae = [(-0.01, 0.003), (0.004, 0.003), *shifted(orders.architrave_profile(SMALL_COURSES[0])[1:], out=0.004)]
    c.course(fasciae, PlanPath(corners, closed=True), z, WHITE)
    c.mb.polygon([(*corner, high) for corner in corners], WHITE, x_dir=(1, 0, 0))


def aedicule_podium(open_front):
    c = Cladding("AediculePodiumRaphael" if open_front else "AediculePodium")
    w, p, top = PODIUM_HALF, PODIUM_DEPTH, Z_DADO
    path = PlanPath([(-w, 0), (-w, -p), (w, -p), (w, 0)])
    c.course(base_profile(DADO_BASE[0], 0.15), path, 0, WHITE)
    c.course(cap_profile(DADO_CAP[0], 0.13), path, top - DADO_CAP[0], WHITE)
    z0, z1 = DADO_BASE[0] - 0.02, top - DADO_CAP[0] + 0.02
    front = flat((0, -p, 0), (1, 0, 0))
    if open_front:
        raphael_window(c, front, z0, z1)
    else:
        for a, b in divisions(-w, w, 4):
            c.tile(front, (a, b, z0, z1), PAVONAZZETTO, 0.004)
    for side in (-1, 1):
        face = flat((side * w, -p if side > 0 else 0, 0), (0, side, 0))
        c.tile(face, (0, p, z0, z1), PAVONAZZETTO, 0.004)
    c.mb.polygon([(-w, -p, top), (w, -p, top), (w, 0, top), (-w, 0, top)], WHITE, x_dir=(1, 0, 0))
    podium_blocks(c)
    return c.mb.to_mesh()


def raphael_window(c, front, z0, z1):
    """Opening of the tomb of Raphael in the podium; the tomb itself belongs to the fittings."""
    window, thickness = kit.Rect(*RAPHAEL_WINDOW), 0.05
    c.wall(front, -PODIUM_HALF, PODIUM_HALF, z0, z1, PAVONAZZETTO, holes=[window], d=0.004)
    c.mb.reveal(window, front.at(0.004), front.at(-thickness), thickness + 0.004, PAVONAZZETTO)
    x0, x1, low, high = RAPHAEL_VAULT
    chamber_box(c, x0, x1, thickness - PODIUM_DEPTH, RAPHAEL_VAULT_BACK_Y, low, high, BIGIO)


def podium_blocks(c):
    """Green blocks under columns and responds, joined by the sill of the niche."""
    top, half, front = Z_DADO, 0.325, AEDICULE_COLUMN_Y + 0.12
    for side in (-1, 1):
        x = side * D.AEDICULE_COLUMN_X
        c.mb.box(x - half, x + half, AEDICULE_COLUMN_Y - half, 0, top, top + AEDICULE_BLOCK, GREEN, skip="zY")
    x, back, height = D.AEDICULE_COLUMN_X - half, AEDICULE_PLATE_Y - 0.05, AEDICULE_BLOCK - 0.02
    path, sill = PlanPath([(-x, front), (x, front)]), top + height
    c.course([(0.035, 0), (0.045, 0.020), (0.040, 0.040), (0, 0.044)], path, top, PAVONAZZETTO)
    c.course([(0, 0.044), (0, height - 0.050)], path, top, GREEN)
    c.course([(0, height - 0.050), (0.030, height - 0.040), (0.045, height - 0.022), (0.045, height), (0, height)], path, top, GIALLO)
    c.mb.polygon([(-x, front, sill), (x, front, sill), (x, back, sill), (-x, back, sill)], WHITE, x_dir=(1, 0, 0))
    niche_floor = D.Z_AEDICULE_NICHE[0]
    c.mb.polygon([(x, back, niche_floor), (-x, back, niche_floor), (-x, back, sill), (x, back, sill)], WHITE)


def aedicule_niche(c, depth, back):
    half, (z0, z1) = D.AEDICULE_NICHE_HALF_WIDTH, D.Z_AEDICULE_NICHE
    y0, y1 = AEDICULE_PLATE_Y - FRAME_LIP, AEDICULE_PLATE_Y + depth
    chamber_box(c, -half, half, y0, y1, z0, z1, back, skip="back")
    rear, lap = flat((0, y1, 0), (1, 0, 0)), 0.02
    for low, high in divisions(z0 - lap, z1 + lap, 3):
        for a, b in divisions(-half - lap, half + lap, 2):
            c.tile(rear, (a, b, low, high), back)


def aedicule_wall(c, depth, back):
    plate = flat((0, AEDICULE_PLATE_Y, 0), (1, 0, 0))
    w, half, (z0, z1) = AEDICULE_PLATE_HALF, D.AEDICULE_NICHE_HALF_WIDTH, D.Z_AEDICULE_NICHE
    hole = kit.Rect(-half - 0.05, half + 0.05, z0 - 0.05, z1 + 0.05)
    c.wall(plate, -w, w, Z_DADO, Z_SMALL_ORDER + 0.01, GREEN, holes=[hole])
    for side in (-1, 1):
        edge = [(side * w, y, z) for y, z in ((0, Z_DADO), (AEDICULE_PLATE_Y, Z_DADO), (AEDICULE_PLATE_Y, Z_SMALL_ORDER), (0, Z_SMALL_ORDER))]
        c.mb.polygon(edge, GREEN, flip=side > 0)
    niche_frame(c, plate, (-half, half, z0, z1), AEDICULE_FRAME, GIALLO)
    aedicule_niche(c, depth, back)


def aedicule_template(segmental, depth, back):
    c = Cladding(f"Aedicule{'Segmental' if segmental else 'Triangular'}_{round(100 * depth)}")
    pediment = Pediment(segmental)
    aedicule_wall(c, depth, back)
    aedicule_entablature(c)
    raking_cornice(c, pediment)
    tympanum(c, pediment)
    return c.mb.to_mesh()


def aedicule_order(azimuth):
    """Column meshes (shaft and trim) and the respond mesh of an aedicule."""
    if azimuth in D.AEDICULE_TRIANGULAR_AZIMUTHS:
        shaft, flutes, style, respond = GIALLO_SHAFT, 24, SMALL, (GIALLO_SHAFT, 7, SMALL)
    elif azimuth in GRANITE_AEDICULES:
        shaft, flutes, style, respond = GRANITE, 0, GRANITE_AEDICULES[azimuth], (PORPHYRY, 0, SMALL_ATTIC)
    else:
        shaft, flutes, style, respond = PORPHYRY, 0, SMALL, (PORPHYRY, 0, SMALL)
    respond_shaft, respond_flutes, respond_style = respond
    size = AEDICULE_COLUMN_H, D.AEDICULE_COLUMN_D
    column = orders.column_shaft_mesh(*size, shaft, flutes, style), orders.column_trim_mesh(*size, WEATHERED, style)
    return column, orders.pilaster_mesh(*size, 0.07, respond_shaft, WEATHERED, respond_flutes, respond_style)


def aedicules():
    podium, open_podium, templates = aedicule_podium(False), aedicule_podium(True), {}
    for azimuth in AEDICULE_AZIMUTHS:
        key = azimuth in D.AEDICULE_SEGMENTAL_AZIMUTHS, D.AEDICULE_NICHE_DEPTH[azimuth], NICHE_BACKS.get(azimuth, BIGIO)
        if key not in templates:
            templates[key] = aedicule_template(*key)
        put(templates[key], azimuth, (0, R))
        put(open_podium if azimuth == RAPHAEL_AZIMUTH else podium, azimuth, (0, R))
        column, respond = aedicule_order(azimuth)
        for side in (-1, 1):
            x, z = side * D.AEDICULE_COLUMN_X, Z_DADO + AEDICULE_BLOCK
            for mesh in column:
                put(mesh, azimuth, (x, R + AEDICULE_COLUMN_Y), z)
            put(respond, azimuth, (x, R + AEDICULE_PLATE_Y), z)


def main_entablature_courses():
    """(profile, material) pairs: out from the face plane, up from the column top. The soffit of the corona is left open."""
    z = CORNICE_Z
    leaf = [(0.010, z), (0.018, z + 0.020), *orders.cyma_reversa((0.018, z + 0.020), (0.085, z + 0.130), 6)]
    band = [leaf[-1], (0.096, z + 0.130), (0.096, z + 0.151), (0.194, z + 0.151), (0.190, z + 0.328), (0.202, z + 0.328)]
    egg = [band[-1], (0.222, z + 0.345), (0.225, z + 0.366), *orders.ovolo((0.228, z + 0.370), (0.335, z + 0.484), 5)]
    back = [egg[-1], (0.348, z + 0.484), (0.348, z + 0.497), (MODILLION_BACK_OUT, z + 0.497), (MODILLION_BACK_OUT, MODILLION_SOFFIT_Z)]
    crown = [(SOFFIT_OUT[1], MODILLION_SOFFIT_Z), (0.780, z + 0.784), (0.796, z + 0.787), (0.796, z + 0.809)]
    crown += [*orders.cyma_recta((0.800, z + 0.809), (0.915, z + 0.901), 8), (CORNICE_OUT, z + 0.901), (CORNICE_OUT, z + 0.949), (LEDGE_BACK, z + 0.949)]
    lower = [(LEDGE_BACK, 0), *architrave(), (0, FRIEZE_Z)]
    frieze = [(0, FRIEZE_Z), (0, z), leaf[0]]
    return [(lower, WHITE), (frieze, PORPHYRY), (leaf, LEAF_ROW), (band, WEATHERED), (egg, EGG_ROW), (back, WEATHERED), (crown, WEATHERED)]


def main_entablature_path():
    """From the door wall along the passage, round the rotunda and the blocks over the free columns, and round the apse."""
    outer_x, front_y = APSE_FACE_X + 2 * APSE_BLOCK_HALF, D.APSE_FLANK_COLUMN_Y - APSE_BLOCK_HALF
    start = math.degrees(math.asin(PASSAGE_FACE_X / FACE_R))
    end = 180 - math.degrees(math.asin(outer_x / FACE_R))
    bays = round(math.radians(end - start) * FACE_R / MODILLION_SPACING)
    arc = [kit.polar(FACE_R, a).to_2d() for a in np.linspace(start, end, bays + 1)]
    right = [Vector((PASSAGE_FACE_X, D.PASSAGE_FRONT_Y)), *arc, Vector((outer_x, front_y)), Vector((APSE_FACE_X, front_y))]
    left = [Vector((-p.x, p.y)) for p in right]
    apse = [on_circle(APSE_FACE_X, a, D.APSE_CENTRE_R) for a in np.linspace(-90, 90, 49)]
    return PlanPath([*left, *apse, *reversed(right)])


def main_entablature():
    c, path = Cladding("MainEntablature"), main_entablature_path()
    for profile, mat in main_entablature_courses():
        if mat == PORPHYRY:
            frieze_slabs(c, path, profile)
        else:
            c.course(profile, path, Z_CAPITAL_TOP, mat)
    rosettes = [spot for first, last in path.runs() for spot in cornice_soffit(c, path, first, last)]
    for side in (-1, 1):
        x0, x1 = sorted((side * (APSE_FACE_X + 0.05), side * (APSE_FACE_X + 2 * APSE_BLOCK_HALF - 0.05)))
        y0, y1 = D.APSE_FLANK_COLUMN_Y - APSE_BLOCK_HALF + 0.05, 21.35
        c.mb.box(x0, x1, y0, y1, Z_CAPITAL_TOP + 0.005, Z_TOP - 0.004, WEATHERED, skip="xXyY")
    architrave_joints(c)
    c.mb.to_object(COLLECTION)
    modillions(path)
    rosette, z = orders.rosette_mesh(0.105, WEATHERED), Z_CAPITAL_TOP + MODILLION_SOFFIT_Z + COFFER_STEPS[-1][1]
    for (x, y), out in rosettes:
        kit.place(rosette, COLLECTION, (x, y, z), math.atan2(out.y, out.x))


def frieze_slabs(c, path, profile):
    """Porphyry in long slabs; in the apse it is patched from short pieces."""
    for first, last in path.runs():
        k = first
        while k < last:
            in_apse = path.points[k].y > D.APSE_CENTRE_R - 0.1
            stop = min(k + c.rng.choice((1, 1, 2) if in_apse else (2, 3, 3, 4)), last)
            rings = [path.ring(j, profile) for j in range(k, stop + 1)]
            points = [[(*ring[i], Z_CAPITAL_TOP + up) for ring in rings] for i, (_, up) in enumerate(profile)]
            du, dv = c.uv_shift()
            c.mb.grid(points, np.array(path.lengths[k : stop + 1]) + du, np.array(cumulative(profile)) + dv, PORPHYRY)
            k = stop


def architrave_joints(c):
    """Open joints of the architrave blocks: thin dark lines over columns and pilasters."""
    profile = shifted(architrave(), out=0.003)
    for azimuth in ARCHITRAVE_JOINTS:
        ends = [kit.polar(FACE_R, azimuth + turn).to_2d() for turn in (0.018, -0.018)]
        c.course(profile, PlanPath(ends), Z_CAPITAL_TOP, "void_dark")


def modillion_stations(path, first, last):
    """Places of the modillions along a run. At outer corners they go on past the corner, up to the end of their own band."""

    def margin(station):
        if not path.is_corner(station):
            return 0.25
        return 0.13 - MODILLION_BACK_OUT if is_outer_corner(path, station) else CORNICE_OUT

    start, end = path.lengths[first] + margin(first), path.lengths[last] - margin(last)
    return np.linspace(start, end, max(1, round((end - start) / MODILLION_SPACING)) + 1)


def modillions(path):
    width, height, projection = MODILLION_SIZE
    mesh = orders.modillion_mesh(width, height, projection, WEATHERED)
    z = Z_CAPITAL_TOP + MODILLION_SOFFIT_Z - height
    for first, last in path.runs():
        for distance in modillion_stations(path, first, last):
            point, out = path.along(first, last, distance)
            x, y = point + out * MODILLION_BACK_OUT
            kit.place(mesh, COLLECTION, (x, y, z), math.atan2(out.y, out.x) + math.pi / 2)


def outer_corner_point(path, station, out_before, out_after):
    """Point at given distances in front of the two runs that meet at a corner."""
    p, q = (right_of(edge) for edge in path.around(station))
    det = p.x * q.y - p.y * q.x
    return path.points[station] + Vector((out_before * q.y - out_after * p.y, p.x * out_after - q.x * out_before)) / det


def is_outer_corner(path, station):
    return path.is_corner(station) and path.turn(station) > 0


def cornice_soffit(c, path, first, last):
    """Soffit of the corona with a sunk coffer between every two modillions. Returns the places of the rosettes."""
    z, (low, high) = Z_CAPITAL_TOP + MODILLION_SOFFIT_Z, SOFFIT_OUT
    stations = modillion_stations(path, first, last)

    def at(distance, out, rise=0.0):
        return (*path.run_point(first, last, distance, out), z + rise)

    def end_point(station, out):
        if not is_outer_corner(path, station):
            return (*path.ring(station, [(out, 0)])[0], z)
        return (*outer_corner_point(path, station, *((low, out) if station == first else (out, low))), z)

    for end, distance in ((first, stations[0]), (last, stations[-1])):
        quad = [end_point(end, low), at(distance, low), at(distance, high), end_point(end, high)]
        c.mb.polygon(quad, WEATHERED, flip=end == last)
    joints = path.lengths[first : last + 1]
    spots = [soffit_bay(c, at, d0, d1, joints) for d0, d1 in zip(stations, stations[1:])]
    if is_outer_corner(path, last):

        def corner(out_after, out_before, rise=0.0):
            return (*outer_corner_point(path, last, out_before, out_after), z + rise)

        spots.append(soffit_bay(c, corner, low, high, ()))
    return spots


def soffit_bay(c, at, d0, d1, joints):
    """One bay of the soffit, seen from below. at(distance, out, rise) places its points."""
    (low, high), (c_low, c_high), middle = SOFFIT_OUT, SOFFIT_COFFER, (d0 + d1) / 2
    centre_out = (c_low + c_high) / 2
    p, q = Vector(at(middle - 0.1, centre_out)), Vector(at(middle + 0.1, centre_out))
    stretch = (q - p).length / 0.2
    a, b = (middle + sign * (c_high - c_low) / 2 / stretch for sign in (-1, 1))
    breaks = sorted({d0, a, b, d1, *(joint for joint in joints if d0 + 1e-6 < joint < d1 - 1e-6)})
    du, dv = c.uv_shift()
    for o0, o1 in ((low, c_low), (c_low, c_high), (c_high, high)):
        for u0, u1 in zip(breaks, breaks[1:]):
            if o0 == c_low and a - 1e-9 <= u0 and u1 <= b + 1e-9:
                continue
            corners = [(u0, o0), (u1, o0), (u1, o1), (u0, o1)]
            c.mb.face([at(*corner) for corner in corners], [(u + du, o + dv) for u, o in corners], WEATHERED)
    bends, rings = [u for u in breaks if a < u < b], []
    for shrink, rise in COFFER_STEPS:
        s, o0, o1 = shrink / stretch, c_low + shrink, c_high - shrink
        us = [a + s, *bends, b - s]
        ring = [at(u, o0, rise) for u in us] + [at(u, o1, rise) for u in reversed(us)]
        rings.append(ring + ring[:1])
    c.mb.grid(rings, np.array(cumulative(rings[0])) + du, np.array(cumulative(COFFER_STEPS)) + dv, WEATHERED)
    c.mb.polygon(rings[-1][:-1], WEATHERED)
    return Vector(at(middle, centre_out)).to_2d(), right_of((q - p).to_2d().normalized())


def equidistant(direction, middle, up, r):
    angle = direction.angle(middle)
    aside = Vector((direction.x, direction.dot(up)))
    if aside.length < 1e-9:
        return 0.0, 0.0
    aside = aside.normalized() * angle * r
    return aside.x, aside.y


def semidome_elevations():
    """Rows of the semidome from the cornice to the crown; the second one closes the red line."""
    return [0.0, *np.linspace(RED_LINE / SEMIDOME_R, math.pi / 2, 33)]


def semidome_point(azimuth, elevation):
    level = math.cos(elevation) if elevation < math.pi / 2 - 1e-9 else 0.0
    return Vector((SEMIDOME_R * level * math.sin(azimuth), SEMIDOME_Y + SEMIDOME_DEPTH * level * math.cos(azimuth), Z_TOP + SEMIDOME_R * math.sin(elevation)))


def semidome(c):
    """Quarter of an ellipsoid with the mosaic of Clement XI; a red line runs along the cornice."""
    axis, middle, up = Vector((0, D.APSE_CENTRE_R, Z_TOP)), Vector(semidome_mosaic.MIDDLE), Vector(semidome_mosaic.UP)
    half, aspect = semidome_mosaic.WIDTH / 2, semidome_mosaic.WIDTH / semidome_mosaic.HEIGHT
    elevations = semidome_elevations()
    azimuths = np.linspace(-math.pi / 2, math.pi / 2, 73)
    points, us, vs = [], [], []
    for elevation in elevations[1:]:
        row = [semidome_point(a, elevation) for a in azimuths]
        plane = [equidistant((p - axis).normalized(), middle, up, semidome_mosaic.RADIUS) for p in row]
        points.append(row)
        us.append([half + u for u, _ in plane])
        vs.append([half + v * aspect for _, v in plane])
    c.mb.grid(points, np.array(us), np.array(vs), MOSAIC)
    line = [[semidome_point(a, e) for a in azimuths] for e in elevations[:2]]
    c.mb.grid(line, azimuths * SEMIDOME_R, [0, RED_LINE], PORPHYRY)
    ledge = [(*on_circle(APSE_FACE_X + 0.10, math.degrees(a), D.APSE_CENTRE_R), Z_TOP - 0.004) for a in azimuths]
    c.mb.grid([ledge, line[0]], azimuths * SEMIDOME_R, [0, 0.4], WEATHERED)
    for side in (-1, 1):
        x, front_y = ledge[-1][0], opening_corner(APSE_FACE_X).y
        plan = [(x, front_y), (D.APSE_HALF_WIDTH + 0.02, front_y), (SEMIDOME_R + 0.01, SEMIDOME_Y), (x, D.APSE_CENTRE_R)]
        c.mb.polygon([(side * px, py, Z_TOP - 0.002) for px, py in plan], WEATHERED, flip=side < 0)


def apse_barrel(c):
    """Soffit of the arch between the attic wall and the semidome: slabs of giallo and a red line along the mosaic."""
    rising, wide = np.array(semidome_elevations()), D.APSE_HALF_WIDTH
    angles = np.concatenate([math.pi - rising, rising[-2::-1]])
    front = [Vector((wide * math.cos(a), math.sqrt(R * R - (wide * math.cos(a)) ** 2), Z_TOP + wide * math.sin(a))) for a in angles]
    back = [Vector((SEMIDOME_R * math.cos(a), SEMIDOME_Y, Z_TOP + SEMIDOME_R * math.sin(a))) for a in angles]
    line = [p - Vector((0, RED_LINE, 0)) for p in back]
    along = (math.pi - angles) * SEMIDOME_R
    c.mb.grid([back, line], along, [0, RED_LINE], PORPHYRY)
    for k in range(0, len(angles) - 1, 6):
        part = slice(k, k + 7)
        du, dv = c.uv_shift()
        depths = np.array([[0.0] * len(line[part]), [p.y - q.y for p, q in zip(line[part], front[part])]])
        c.mb.grid([line[part], front[part]], along[part] + du, depths + dv, GIALLO)


def apse_walls(c):
    wall = concave(D.APSE_R, D.APSE_CENTRE_R, 0.3)
    start_y = opening_corner(APSE_FACE_X).y + PILASTER_W - PILASTER_OVERLAP
    limit = math.acos((start_y - D.APSE_CENTRE_R) / D.APSE_R) * D.APSE_R
    c.wall(wall, -limit, limit, DADO_BASE[0], Z_CAPITAL_TOP + 0.02, GREEN)
    s, half = APSE_PILASTER_S, APSE_PILASTER_W / 2 - PILASTER_OVERLAP
    for s0, s1 in ((-limit, -s - half), (-s + half, s - half), (s + half, limit)):
        apse_bay(c, wall, s0, s1)
    pilaster = orders.pilaster_mesh(D.INNER_COLUMN_H, APSE_PILASTER_W, PILASTER_D, PAVONAZZETTO_SHAFT, WEATHERED, PILASTER_FLUTES, LARGE)
    for side in (-1, 1):
        plan = wall.point(side * s, 0, -0.02).to_2d()
        put(pilaster, D.APSE_AZIMUTH, plan, front=Vector((0, D.APSE_CENTRE_R)) - plan)


def apse_bay(c, wall, s0, s1):
    """One tall surface of patched upright slabs, honey, peach and lilac-grey, between green strips."""
    dado(c, wall, s0, s1)
    a, b, top = s0 + 0.17, s1 - 0.17, Z_STRING[0] - 0.06
    patched_field(c, wall, (a, b, Z_GROUND, top), 0.46, 1.4, APSE_STONES)
    string_moulding(c, PlanPath(wall.path(s0, s1)))
    for left, right in divisions(s0, s1, max(1, round((s1 - s0) / 1.2))):
        c.tile(wall, (left, right, 9.40, 10.39), GIALLO)


def free_columns():
    for side in (-1, 1):
        for mesh in large_column(PAVONAZZETTO_SHAFT, beaded=True):
            kit.place(mesh, COLLECTION, (side * D.APSE_FLANK_COLUMN_X, D.APSE_FLANK_COLUMN_Y, 0))


def albani_emblem():
    """Emblem of Clement XI Albani: three mounts on a plinth and a bronze star on a rod."""
    c, r = Cladding("ApseAlbaniEmblem"), 0.165
    c.mb.box(-0.425, 0.425, -0.275, 0.275, 0, 0.35, WEATHERED, skip="z")
    for x, z0, height in ((-0.172, 0.35, 0.42), (0.172, 0.35, 0.42), (0.0, 0.62, 0.72)):
        dome = [(r * math.cos(t), z0 + height + r * math.sin(t)) for t in np.linspace(0, math.pi / 2, 8)]
        c.mb.lathe([(r, z0), *dome], WHITE, segments=28, centre=(x, 0))
    c.mb.lathe([(0.010, 1.45), (0.010, 2.45)], BRONZE, segments=8)
    star(c, Vector((0, 0, 2.50)), 0.29)
    return c.mb.to_mesh()


def star(c, centre, reach):
    axes = [Vector(a) for a in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1))]
    corners = [Vector((x, y, z)).normalized() for x in (-1, 1) for y in (-1, 1) for z in (-1, 1)]
    for axis in axes + corners:
        side = axis.orthogonal().normalized()
        other = axis.cross(side)
        foot = [centre + axis * 0.03 + (side * math.cos(t) + other * math.sin(t)) * 0.045 for t in np.linspace(0, 1.5 * math.pi, 4)]
        for p, q in zip(foot, foot[1:] + foot[:1]):
            c.mb.face([p, q, centre + axis * reach], [(0, 0), (0.06, 0), (0.03, reach)], BRONZE)


def apse():
    c = Cladding("Apse")
    apse_walls(c)
    semidome(c)
    apse_barrel(c)
    c.mb.to_object(COLLECTION)
    free_columns()
    emblem = albani_emblem()
    for side in (-1, 1):
        put(emblem, D.APSE_AZIMUTH, (side * D.APSE_FLANK_COLUMN_X, D.APSE_FLANK_COLUMN_Y - 0.05), Z_TOP)


def build():
    for azimuth in AEDICULE_AZIMUTHS:
        pier(azimuth)
    corner_pilasters()
    aedicules()
    apse()
    interior_exedrae.build()
    main_entablature()
