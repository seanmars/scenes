"""Wall scheme of the lower storey: levels, stones, openings and the mouldings that piers, exedrae and apse have in common.

Sizes and stones follow ref/interior/shell.json (Desgodetz, checked against photographs).
"""

import math

import numpy as np
from mathutils import Vector

import dims as D
import orders
from parts.cladding import GIALLO, GREEN, PAVONAZZETTO, WEATHERED, WHITE, PlanPath, base_profile, cap_profile, cumulative, divisions, on_circle

R = D.ROTUNDA_R
Z_CAPITAL_TOP = D.Z_INNER_CORNICE_BOTTOM
Z_TOP = D.Z_INNER_CORNICE_TOP

AFRICANO, BIGIO, GRANITE = "marble_africano_panel", "marble_bigio", "granite_grey"
GIALLO_SHAFT, PAVONAZZETTO_SHAFT = "marble_giallo_shaft", "marble_pavonazzetto_shaft"

LARGE = orders.Style("large", plinth_h=0.0375, base_h=0.421, double_scotia=True, cable_top=3.40, straight=True)
SMALL = orders.Style("small", plinth_h=0.13, double_scotia=True, straight=True, light=True)
SMALL_ATTIC = orders.Style("attic", straight=True, light=True)
SMALL_REUSED = orders.Style("reused", straight=True, single_tier=True, light=True)

PILASTER_W, PILASTER_D, PILASTER_FLUTES = 1.10, 0.15, 9
PILASTER_OVERLAP = 0.03
FACE_D = PILASTER_D
FACE_R = R - FACE_D

DADO_BASE, DADO_CAP = (0.487, 0.10), (0.112, 0.09)
Z_DADO = D.Z_AEDICULE_PODIUM
Z_GROUND = 2.10
Z_SMALL_ORDER = 6.22
SMALL_COURSES = (0.319, 0.305, 0.424)
Z_REGISTER = Z_SMALL_ORDER + sum(SMALL_COURSES)
Z_STRING = (9.15, 9.24)
FRIEZE_Z = 0.784
FRAME_LIP = 0.012


def large_column(shaft, beaded=False):
    """Meshes of a fluted column of the large order: the shaft, and the base with the capital."""
    size = D.INNER_COLUMN_H, D.INNER_COLUMN_D
    style = LARGE._replace(name="beaded", beaded=True) if beaded else LARGE
    return orders.column_shaft_mesh(*size, shaft, 24, style), orders.column_trim_mesh(*size, WEATHERED, LARGE)


def opening_corner(half_x):
    return Vector((-half_x, math.sqrt(FACE_R**2 - half_x**2)))


class Opening:
    """Exedra, apse or entrance. corner: outer edge of the left corner pilaster; splay: angle of the jambs to the axis."""

    def __init__(self, azimuths, corner, splay, shaft):
        self.azimuths, self.corner, self.splay, self.shaft = azimuths, corner, splay, shaft
        self.half_angle = math.degrees(math.atan2(-corner.x, corner.y))
        self.lean = 1.4 if splay else 12.7


EXEDRA_CORNER = on_circle(FACE_R, -D.EXEDRA_HALF_ANGLE)
APSE_FACE_X = D.APSE_R - FACE_D
PASSAGE_FACE_X = D.PASSAGE_HALF_WIDTH - FACE_D
OPENINGS = [
    Opening(D.EXEDRA_TRAPEZOID_AZIMUTHS, EXEDRA_CORNER, D.EXEDRA_HALF_ANGLE, GIALLO_SHAFT),
    Opening(D.EXEDRA_SEMICIRCULAR_AZIMUTHS, EXEDRA_CORNER, 0.0, PAVONAZZETTO_SHAFT),
    Opening([D.APSE_AZIMUTH], opening_corner(APSE_FACE_X), 0.0, PAVONAZZETTO_SHAFT),
    Opening([D.ENTRANCE_AZIMUTH], opening_corner(PASSAGE_FACE_X), 0.0, PAVONAZZETTO_SHAFT),
]


def string_moulding(c, path):
    z0, z1 = Z_STRING
    profile = [(0, 0), (0.018, 0), (0.022, 0.012), *orders.cyma_reversa((0.022, 0.016), (0.050, 0.062), 6)]
    c.course([*profile, (0.050, z1 - z0), (0, z1 - z0)], path, z0, GIALLO)


def dado(c, surface, s0, s1, slab=1.0):
    path = PlanPath(surface.path(s0, s1))
    c.course(base_profile(*DADO_BASE), path, 0, WHITE)
    c.course(cap_profile(*DADO_CAP), path, Z_DADO - DADO_CAP[0], WHITE)
    dado_slabs(c, surface, s0, s1, slab, 0.012)


def dado_slabs(c, surface, s0, s1, slab, d):
    for a, b in divisions(s0, s1, max(1, round((s1 - s0) / slab))):
        c.tile(surface, (a, b, DADO_BASE[0] - 0.02, Z_DADO - DADO_CAP[0] + 0.02), PAVONAZZETTO, d)
    for a, b in divisions(s0, s1, max(1, round((s1 - s0) / 1.4))):
        c.tile(surface, (a, b, Z_DADO, Z_GROUND), PAVONAZZETTO)


def patched_field(c, surface, rect, width, height, stones):
    """Field pieced together from slabs drawn from stones. Upright strips are cut into pieces of irregular height."""
    s0, s1, z0, z1 = rect
    for a, b in irregular(c, s0, s1, width):
        for low, high in irregular(c, z0, z1, height):
            c.tile(surface, (a, b, low, high), c.rng.choice(stones))


def irregular(c, start, end, pitch):
    count = max(1, round((end - start) / pitch))
    step = (end - start) / count
    cuts = [start, *(start + step * (k + c.rng.uniform(-0.28, 0.28)) for k in range(1, count)), end]
    return list(zip(cuts, cuts[1:]))


def flat_entablature():
    """The aedicule entablature shaved down to the wall between aedicule and pilaster (Desgodetz, pl. XXI, right)."""
    architrave_h, frieze_h, cornice_h = SMALL_COURSES
    z1, z2, z3 = architrave_h, architrave_h + frieze_h, architrave_h + frieze_h + cornice_h
    fasciae = [(0, 0), (0.007, 0), (0.007, 0.046), (0.011, 0.048), (0.011, 0.058), (0.008, 0.060), (0.008, 0.122), (0.013, 0.124), (0.013, 0.135), (0.010, 0.137)]
    fasciae += [(0.010, 0.236), *orders.cyma_reversa((0.013, 0.238), (0.022, 0.285), 6), (0.022, z1), (0, z1)]
    crown = [(0.012, z3 - 0.110), (0.022, z3 - 0.106), (0.022, z3 - 0.090), *orders.cyma_recta((0.024, z3 - 0.090), (0.074, z3 - 0.034), 6)]
    crown += [(0.080, z3 - 0.034), (0.080, z3), (0, z3)]
    return [(fasciae, PAVONAZZETTO), ([(0.004, z1), (0.004, z2)], GREEN), ([(0, z2), (0.012, z2), (0.012, z3 - 0.110)], PAVONAZZETTO), (crown, GIALLO)]


def bead(out, z0, z1, rise, segments=4):
    half = (z1 - z0) / 2
    return [(out + rise * math.sin(t), z0 + half - half * math.cos(t)) for t in np.linspace(0, math.pi, segments + 1)]


def architrave():
    """Large architrave: three nearly flush fasciae between beads and a crowning cyma (Desgodetz, pl. XIV)."""
    points = [(0.006, 0), (0.004, 0.120), *bead(0.004, 0.120, 0.148, 0.011), (0.011, 0.148), (0.009, 0.322), *bead(0.009, 0.322, 0.350, 0.011)]
    points += [(0.019, 0.350), (0.017, 0.561), *bead(0.017, 0.561, 0.595, 0.014)]
    return points + [*orders.cyma_reversa((0.030, 0.597), (0.120, 0.715), 8), (0.132, 0.715), (0.138, 0.722), (0.148, 0.724), (0.148, FRIEZE_Z)]


def niche_frame(c, surface, opening, width, mat, open_foot=False):
    """Architrave frame with three fasciae and an outer cyma. Its inner edge ends FRAME_LIP in front of the wall."""
    s0, s1, z0, z1 = opening
    w = width
    profile = [(0, 0), (0, 0.060), (0.10 * w, 0.064), (0.22 * w, 0.050), (0.26 * w, 0.040), (0.50 * w, 0.036), (0.51 * w, 0.028)]
    profile += [(0.76 * w, 0.025), (0.77 * w, 0.018), (0.985 * w, 0.016), (w, FRAME_LIP)]
    c.frame(surface, (s0 - w, s1 + w, z0 if open_foot else z0 - w, z1 + w), profile, mat, open_foot)
    if open_foot:
        section = [*profile, (w, 0)]
        c.mb.polygon([surface.point(s0 - w + inward, z0, d) for inward, d in section], mat)
        c.mb.polygon([surface.point(s1 + w - inward, z0, d) for inward, d in section], mat, flip=True)


def oval_bowl(c, surface, centre, size, rim, depth, mat, segments=56):
    """Oval recess with a moulded rim. rim: (distance outside the opening, height above the wall), from outside inward."""
    (sc, zc), (a, b), lip = centre, (extent / 2 for extent in size), rim[-1][1]
    angles = np.linspace(-math.pi / 2, 1.5 * math.pi, segments + 1)
    rings = [(a + grow, b + grow, d) for grow, d in rim]
    rings += [(a * math.cos(t), b * math.cos(t), lip - math.sin(t) * (depth + lip)) for t in np.linspace(0, math.pi / 2, 9)[1:]]
    rows = [[surface.point(sc + ra * math.cos(t), zc + rb * math.sin(t), d) for t in angles] for ra, rb, d in rings]
    c.mb.grid(rows, (angles - angles[0]) * (a + b) / 2, cumulative([(ra, d) for ra, _, d in rings]), mat)


def chamber_box(c, x0, x1, y0, y1, z0, z1, mat, skip=""):
    """Inside of a box that is open toward the viewer."""
    faces = {
        "back": ([(x0, y1, z0), (x1, y1, z0), (x1, y1, z1), (x0, y1, z1)], (1, 0, 0)),
        "left": ([(x0, y0, z0), (x0, y1, z0), (x0, y1, z1), (x0, y0, z1)], (0, 1, 0)),
        "right": ([(x1, y1, z0), (x1, y0, z0), (x1, y0, z1), (x1, y1, z1)], (0, 1, 0)),
        "floor": ([(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0)], (1, 0, 0)),
        "top": ([(x0, y1, z1), (x1, y1, z1), (x1, y0, z1), (x0, y0, z1)], (1, 0, 0)),
    }
    for name, (points, x_dir) in faces.items():
        if name != skip:
            c.mb.polygon(points, mat, x_dir=x_dir, uv_offset=c.uv_shift())
