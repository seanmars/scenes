"""Lower storey of the rotunda interior, z 0 to 12.90: piers, exedrae, apse, aedicules and main entablature.

Bay templates stand on the +Y side of the plan, x to the viewer's right, and are turned to their azimuth.
Wall coordinates: s to the viewer's right, z up, d toward the viewer. Rectangles are (s0, s1, z0, z1).
"""

import math
import random

import numpy as np
from mathutils import Vector

import dims as D
import kit
import orders

COLLECTION = "InteriorLower"
GIALLO, PAVONAZZETTO = "marble_giallo", "marble_pavonazzetto"
PORPHYRY, GREEN = "porphyry_red", "marble_green"
WHITE, GRANITE = "marble_white", "granite_grey"
MOSAIC, ORNAMENT = "mosaic_apse", "ornament_cornice"
ORNAMENT_ASPECT = 2.863

R = D.ROTUNDA_R
Z_CAPITAL_TOP = D.Z_INNER_CORNICE_BOTTOM
Z_TOP = D.Z_INNER_CORNICE_TOP

GAP = 0.004
SLAB_D = 0.024
FIELD_D = 0.014
MOULDING_WIDTH = 0.036
LONGEST_SLAB = 2.2

PILASTER_W, PILASTER_D, PILASTER_ZONE = 0.98, 0.15, 1.24
APSE_PILASTER_W, APSE_PILASTER_D, APSE_PILASTER_ZONE = 0.72, 0.12, 0.92

Z_DADO = 1.20
Z_STRING_LOW = (5.90, 6.50)
Z_STRING_HIGH = (9.05, 9.28)
Z_CAPITAL_REGISTER = (9.32, 10.56)

FACE_D = 0.15
FRIEZE_Z = 0.74
CORNICE_Z = 1.34
MODILLION_BACK_OUT, MODILLION_SOFFIT_Z = 0.17, 1.90
MODILLION_SIZE = (0.22, 0.22, 0.42)
MODILLION_SPACING = 0.52
CORNICE_OUT = 0.90
LEDGE_BACK = -0.17

EXEDRA_BEAM_BACK_R = 22.90
NICHE_DISCS = {1: GREEN, 3: PORPHYRY, 5: GREEN}
APSE_BLOCK_HALF = 0.50

AEDICULE_COLUMN_H, AEDICULE_COLUMN_D = 5.00, 0.52
AEDICULE_COLUMN_X, AEDICULE_COLUMN_Y = 1.32, -0.85
AEDICULE_HALF, AEDICULE_DEPTH = 1.54, 1.07
AEDICULE_CORNICE_OUT = D.AEDICULE_PROJECTION - AEDICULE_DEPTH
AEDICULE_PLATE_Y = -0.10
Z_PODIUM = 1.25
Z_AEDICULE_ARCHITRAVE = Z_PODIUM + AEDICULE_COLUMN_H
AEDICULE_COURSES = (0.27, 0.23, 0.29)
Z_PEDIMENT = Z_AEDICULE_ARCHITRAVE + sum(AEDICULE_COURSES)
PEDIMENT_RISE = 0.88
RAKING_H = 0.27
AEDICULE_SHAFTS = {
    22.5: GIALLO, 337.5: GIALLO, 157.5: PORPHYRY, 202.5: PORPHYRY,
    67.5: PORPHYRY, 292.5: PORPHYRY, 112.5: GRANITE, 247.5: GRANITE,
}


class Surface:
    def __init__(self, point, step):
        self.point, self.step = point, step

    def at(self, d):
        return lambda s, z: self.point(s, z, d)

    def columns(self, length):
        return max(1, math.ceil(abs(length) / self.step - 1e-6))

    def path(self, s0, s1):
        return [self.point(s, 0, 0).to_2d() for s in np.linspace(s0, s1, self.columns(s1 - s0) + 1)]


def concave(r, centre_y=0.0, step=0.6):
    def point(s, z, d):
        t = s / r
        return Vector(((r - d) * math.sin(t), centre_y + (r - d) * math.cos(t), z))

    return Surface(point, step)


def flat(origin, right, up=(0, 0, 1)):
    o, x, u = Vector(origin), Vector(right).normalized(), Vector(up).normalized()
    toward_viewer = x.cross(u)
    return Surface(lambda s, z, d: o + x * s + u * z + toward_viewer * d, 1e9)


def ceiling(origin, right=(1, 0, 0)):
    x = Vector(right).normalized()
    return flat(origin, x, (x.y, -x.x, 0))


def on_circle(r, angle_deg, centre_y=0.0):
    t = math.radians(angle_deg)
    return Vector((r * math.sin(t), centre_y + r * math.cos(t)))


def inset(rect, amount):
    s0, s1, z0, z1 = rect
    return s0 + amount, s1 - amount, z0 + amount, z1 - amount


def shifted(profile, out=0.0, up=0.0):
    return [(o + out, u + up) for o, u in profile]


def cumulative(points):
    total, out = 0.0, [0.0]
    for p, q in zip(points, points[1:]):
        total += math.dist(p, q)
        out.append(total)
    return out


def divisions(s0, s1, count):
    edges = np.linspace(s0, s1, count + 1)
    return list(zip(edges, edges[1:]))


def right_of(direction):
    return Vector((direction.y, -direction.x))


class PlanPath:
    """Horizontal polyline whose visible side is to the right of the walking direction."""

    def __init__(self, points, closed=False):
        self.points = [Vector(p) for p in points]
        self.closed = closed
        loop = self.points + self.points[:1] if closed else self.points
        self.edges = [(q - p).normalized() for p, q in zip(loop, loop[1:])]
        self.lengths = cumulative(loop)
        self.stations = len(loop)

    def around(self, station):
        last = len(self.edges) - 1
        if self.closed:
            return self.edges[(station - 1) % (last + 1)], self.edges[station % (last + 1)]
        return self.edges[max(station - 1, 0)], self.edges[min(station, last)]

    def ring(self, station, profile):
        before, after = (right_of(e) for e in self.around(station))
        mitre = (before + after) / (1 + before.dot(after))
        base = self.points[station % len(self.points)]
        return [base + mitre * out for out, _ in profile]

    def turn(self, station):
        before, after = self.around(station)
        return math.degrees(math.atan2(before.x * after.y - before.y * after.x, before.dot(after)))

    def is_corner(self, station):
        return abs(self.turn(station)) > 20.0

    def runs(self):
        corners = [k for k in range(1, self.stations - 1) if self.is_corner(k)]
        stops = [0, *corners, self.stations - 1]
        return list(zip(stops, stops[1:]))

    def run_coordinates(self, first, last, rings):
        """Distance along the run for every ring point, corrected at mitred corners so that textures do not shear."""
        columns = []
        for k in range(first, last + 1):
            base = self.points[k % len(self.points)]
            edge = self.edges[first] if k == first else self.edges[last - 1]
            corner = k in (first, last) and self.is_corner(k)
            columns.append([self.lengths[k] + ((p - base).dot(edge) if corner else 0.0) for p in rings[k]])
        return np.array(columns).T

    def along(self, first, last, distance):
        for k in range(first, last):
            if distance <= self.lengths[k + 1] + 1e-9:
                return self.points[k] + self.edges[k] * (distance - self.lengths[k]), right_of(self.edges[k])
        raise ValueError("distance beyond the run")


class Cladding:
    """MeshBuilder with marble incrustation tools. Every slab receives its own UV offset."""

    def __init__(self, name):
        self.mb = kit.MeshBuilder(name)
        self.rng = random.Random(name)

    def uv_shift(self):
        return self.rng.uniform(0, 3), self.rng.uniform(0, 3)

    def field(self, surface, rect, d, mat):
        s0, s1, z0, z1 = rect
        du, dv = self.uv_shift()
        ss = np.linspace(s0, s1, surface.columns(s1 - s0) + 1)
        self.mb.grid([[surface.point(s, z, d) for s in ss] for z in (z0, z1)], ss + du, [z0 + dv, z1 + dv], mat)

    def frame(self, surface, rect, profile, mat):
        """Mitred frame. Profile: (inset from the rectangle, depth d), from the outer edge inward."""
        for side in range(4):
            du, dv = self.uv_shift()
            rows, us = [], []
            for amount, d in profile:
                s0, s1, z0, z1 = inset(rect, amount)
                corners = [(s0, z0), (s1, z0), (s1, z1), (s0, z1)]
                (sa, za), (sb, zb) = corners[side], corners[(side + 1) % 4]
                count = surface.columns(rect[1] - rect[0]) if side % 2 == 0 else 1
                steps = np.linspace(0, 1, count + 1)
                rows.append([surface.point(sa + (sb - sa) * t, za + (zb - za) * t, d) for t in steps])
                us.append(du + amount + steps * math.dist((sa, za), (sb, zb)))
            self.mb.grid(rows, np.array(us), np.array(cumulative(profile)) + dv, mat)

    def slab(self, surface, rect, mat, base=0.0, d=SLAB_D):
        self.frame(surface, rect, [(GAP, base), (GAP + 0.006, base + d)], mat)
        self.field(surface, inset(rect, GAP + 0.006), base + d, mat)

    def panel(self, surface, rect, field, border, width=0.09, base=0.0, moulding=WHITE):
        self.frame(surface, rect, [(GAP, base), (GAP + 0.006, base + SLAB_D), (width, base + SLAB_D)], border)
        bead = [(0, SLAB_D), (0, 0.040), (0.012, 0.047), (0.026, 0.040), (MOULDING_WIDTH, FIELD_D)]
        self.frame(surface, rect, shifted(bead, width, base), moulding)
        self.jointed_field(surface, inset(rect, width + MOULDING_WIDTH), base, field)

    def jointed_field(self, surface, rect, base, mat):
        """Field cut into slabs no longer than LONGEST_SLAB, with bevelled open joints between them."""
        s0, s1, z0, z1 = rect
        columns, rows = (max(1, math.ceil((b - a) / LONGEST_SLAB)) for a, b in ((s0, s1), (z0, z1)))
        if columns * rows == 1:
            self.field(surface, rect, base + FIELD_D, mat)
            return
        for a, b in divisions(s0, s1, columns):
            for low, high in divisions(z0, z1, rows):
                self.frame(surface, (a, b, low, high), [(0.0015, base), (0.0045, base + FIELD_D)], mat)
                self.field(surface, inset((a, b, low, high), 0.0045), base + FIELD_D, mat)

    def roundel(self, surface, centre, radii, mat, base=FIELD_D, segments=40):
        sc, zc = centre
        angles = np.linspace(-math.pi / 2, 1.5 * math.pi, segments + 1)
        du, dv = self.uv_shift()

        def ellipse(shrink, d):
            rs, rz = (max(r - shrink, 0.0) for r in radii)
            return [(sc + rs * math.cos(a), zc + rz * math.sin(a), d) for a in angles]

        ring = [(0, 0), (0, 0.030), (0.015, 0.042), (0.045, 0.042), (0.060, 0.022)]
        rows = [[surface.point(*p) for p in ellipse(shrink, base + d)] for shrink, d in ring]
        self.mb.grid(rows, (angles - angles[0]) * sum(radii) / 2, cumulative(ring), WHITE)
        inner = [r - 0.060 for r in radii]
        discs = []
        for share in (0.0, 0.5, 1.0):
            discs.append([(sc + inner[0] * (1 - share) * math.cos(a), zc + inner[1] * (1 - share) * math.sin(a)) for a in angles])
        points = [[surface.point(s, z, base + 0.022) for s, z in row] for row in discs]
        plan = np.array(discs)
        self.mb.grid(points, plan[:, :, 0] + du, plan[:, :, 1] + dv, mat)

    def course(self, profile, path, z, mat, cap=False, trim=None):
        """Horizontal moulding: an (out, up) profile, listed bottom to top, along a PlanPath with mitred corners."""
        rings = [path.ring(k, profile) for k in range(path.stations)]
        if trim:
            rings[0], rings[-1] = [trim(p) for p in rings[0]], [trim(p) for p in rings[-1]]
        du, dv = self.uv_shift()
        ups = [u + z for _, u in profile]
        for first, last in path.runs():
            points = [[(*rings[k][j], ups[j]) for k in range(first, last + 1)] for j in range(len(profile))]
            us, vs = path.run_coordinates(first, last, rings) + du, np.array(cumulative(profile)) + dv
            if mat == ORNAMENT:
                us, vs = self.ornament_uv(us - du, profile)
            self.mb.grid(points, us, vs, mat)
        if cap:
            self.mb.polygon([(*p, u) for p, u in zip(rings[0], ups)], mat)
            self.mb.polygon([(*p, u) for p, u in zip(rings[-1], ups)], mat, flip=True)

    @staticmethod
    def ornament_uv(us, profile):
        height, size = cumulative(profile)[-1], kit.SIZE_M[ORNAMENT]
        return us * size / (height * ORNAMENT_ASPECT), np.array(cumulative(profile)) * size / height

    def niche(self, surface, sc, half_width, z0, z1, depth, field=PAVONAZZETTO, border=GREEN):
        width = 0.18
        rect = (sc - half_width - width, sc + half_width + width, z0 - width, z1 + width)
        architrave = [(0, 0), (0, 0.070), (0.030, 0.076), (0.044, 0.056), (0.100, 0.052), (0.104, 0.040), (width, 0.036)]
        self.frame(surface, rect, architrave, WHITE)
        self.frame(surface, rect, [(width, 0.036), (width, -depth)], WHITE)
        opening = inset(rect, width)
        self.field(surface, opening, -depth, GREEN)
        self.panel(surface, opening, field, border, 0.12, base=-depth)


def niche_hole(sc, half_width, z0, z1):
    return kit.Rect(sc - half_width - 0.09, sc + half_width + 0.09, z0 - 0.09, z1 + 0.09)


def socle_profile():
    return [(0, 0)] + orders.base_moulding_profile(0.30, 0.07)


def cap_profile(height, projection):
    h, p = height, projection
    points = [(0, 0)] + orders.cyma_reversa((0.1 * p, 0.05 * h), (0.75 * p, 0.60 * h), 6)
    return points + [(p, 0.60 * h), (p, 0.96 * h), (0.94 * p, h), (0, h)]


def string_profile():
    height = Z_STRING_HIGH[1] - Z_STRING_HIGH[0]
    return [(0, 0), (0.03, 0), (0.03, 0.06)] + orders.cyma_reversa((0.03, 0.06), (0.08, 0.15), 6) + [(0.10, 0.15), (0.10, height), (0, height)]


def ornamented_cornice(height, projection):
    """Cornice in three pieces, from the wall plane back to it: bed fillet, carved ornament strip, corona with cyma."""
    h, p = height, projection
    ornament = [(0.05 * p, 0.03 * h), (0.30 * p, 0.42 * h)]
    crown = [ornament[-1], (0.36 * p, 0.42 * h), (0.36 * p, 0.46 * h), (0.80 * p, 0.46 * h), (0.80 * p, 0.45 * h), (0.84 * p, 0.45 * h)]
    crown += [(0.84 * p, 0.68 * h), (0.87 * p, 0.70 * h), (0.87 * p, 0.73 * h)]
    crown += [*orders.cyma_recta((0.87 * p, 0.73 * h), (0.985 * p, 0.94 * h), 6), (p, 0.94 * h), (p, h), (0, h)]
    return [([(0, 0), (0.05 * p, 0), ornament[0]], WHITE), (ornament, ORNAMENT), (crown, WHITE)]


def world(azimuth, plan):
    t = math.radians(azimuth - 180)
    return Vector((plan[0] * math.cos(t) - plan[1] * math.sin(t), plan[0] * math.sin(t) + plan[1] * math.cos(t)))


def put(mesh, azimuth, plan, z=0.0, front=(0, -1)):
    """Places a template whose front is -Y so that it looks along the plan direction front of the bay at azimuth."""
    x, y = world(azimuth, plan)
    turn = math.radians(azimuth - 180) + math.atan2(front[1], front[0]) + math.pi / 2
    return kit.place(mesh, COLLECTION, (x, y, z), turn, name=f"{mesh.name}_{azimuth:05.1f}")


def place_bays(cladding, azimuths):
    mesh = cladding.mb.to_mesh()
    for azimuth in azimuths:
        put(mesh, azimuth, (0, 0))


def large_pilaster():
    return orders.pilaster_mesh(D.INNER_COLUMN_H, PILASTER_W, PILASTER_D, GIALLO, WHITE)


def dado(c, surface, s0, s1, path=None):
    path = path or PlanPath(surface.path(s0, s1))
    c.course(socle_profile(), path, 0, WHITE, cap=True)
    c.course(cap_profile(0.16, 0.08), path, Z_DADO - 0.16, WHITE, cap=True)
    dado_slabs(c, surface, s0, s1)


def dado_slabs(c, surface, s0, s1):
    for a, b in divisions(s0, s1, max(1, round((s1 - s0) / 1.5))):
        c.panel(surface, (a, b, 0.31, Z_DADO - 0.16), WHITE, WHITE, 0.10)


def capital_register(c, surface, s0, s1, pitch=0.64):
    count = max(1, round((s1 - s0) / pitch))
    count += 1 - count % 2
    for k, (a, b) in enumerate(divisions(s0, s1, count)):
        rank = abs(k - count // 2)
        if rank % 2:
            c.slab(surface, (a, b, *Z_CAPITAL_REGISTER), GIALLO)
        else:
            c.panel(surface, (a, b, *Z_CAPITAL_REGISTER), GREEN if rank % 4 else PORPHYRY, PAVONAZZETTO, 0.05)


def roundel_panel(c, surface, rect, disc, radius, shift=(0.0, 0.0)):
    c.panel(surface, rect, GIALLO, GREEN, 0.10)
    centre = ((rect[0] + rect[1]) / 2 + shift[0], (rect[2] + rect[3]) / 2 + shift[1])
    c.roundel(surface, centre, (radius, radius), disc)


def pier_strip(c, wall, s0, s1):
    dado(c, wall, s0, s1)
    c.panel(wall, (s0, s1, 1.22, 2.46), GIALLO, GREEN, 0.09)
    c.panel(wall, (s0, s1, 2.48, 4.98), PAVONAZZETTO, GIALLO, 0.13)
    visible_centre = (max(abs(s0), abs(s1)) + 1.80) / 2 * math.copysign(1, s0)
    c.roundel(wall, (visible_centre, 3.73), (0.25, 0.38), PORPHYRY)
    c.panel(wall, (s0, s1, 5.00, 6.24), GIALLO, GREEN, 0.09)


def pier(name, left, right, azimuth):
    c, wall = Cladding(name), concave(R)
    c.mb.wall(wall.at(0), left, right, 0, Z_TOP, GREEN, holes=[kit.Rect(-0.86, 0.86, 1.40, 5.48)], dx=wall.step)
    inner_left, inner_right = left + PILASTER_ZONE, right - PILASTER_ZONE
    c.slab(wall, (left, inner_left, 0, Z_CAPITAL_TOP), GIALLO)
    c.slab(wall, (inner_right, right, 0, Z_CAPITAL_TOP), GIALLO)
    pier_strip(c, wall, inner_left, -1.60)
    pier_strip(c, wall, 1.60, inner_right)
    for side, s0, s1 in [(-1, inner_left, -1.12), (1, 1.12, inner_right)]:
        c.panel(wall, (s0, s1, 6.26, 7.20), PAVONAZZETTO, GIALLO, 0.10)
        roundel_panel(c, wall, (s0, s1, 7.22, 9.03), PORPHYRY, 0.46, shift=(side * 0.20, 0.10))
    c.panel(wall, (-1.12, 1.12, 7.22, 9.03), PAVONAZZETTO, GREEN, 0.10)
    c.course(string_profile(), PlanPath(wall.path(inner_left, inner_right)), Z_STRING_HIGH[0], WHITE, cap=True)
    capital_register(c, wall, inner_left, inner_right)
    place_bays(c, [azimuth])
    for s in (left + PILASTER_ZONE / 2, right - PILASTER_ZONE / 2):
        put(large_pilaster(), azimuth, wall.point(s, 0, 0).to_2d(), front=-wall.point(s, 0, 0).to_2d())


def piers():
    def edge(half_width):
        return math.degrees(math.asin(half_width / R))

    exedrae = D.EXEDRA_TRAPEZOID_AZIMUTHS + D.EXEDRA_SEMICIRCULAR_AZIMUTHS
    openings = [(a, D.EXEDRA_HALF_ANGLE) for a in exedrae]
    openings += [(D.APSE_AZIMUTH, edge(D.APSE_HALF_WIDTH)), (D.ENTRANCE_AZIMUTH, edge(D.ENTRANCE_HALF_WIDTH))]
    openings.sort()
    for (a, half_a), (b, half_b) in zip(openings, openings[1:] + [(360.0 + openings[0][0], openings[0][1])]):
        centre = (a + b) / 2
        start, end = a + half_a, b - half_b
        pier(f"Pier_{centre:05.1f}", math.radians(centre - end) * R, math.radians(centre - start) * R, centre)


def exedra_niche(c, surface, sc):
    c.niche(surface, sc, 0.75, 1.44, 4.62, 0.50)
    path = PlanPath(surface.path(sc - 0.90, sc + 0.90))
    c.course([(0, 0)] + orders.cornice_profile(0.20, 0.20)[1:], path, 4.82, WHITE, cap=True)
    c.panel(surface, (sc - 0.96, sc + 0.96, 5.06, 5.88), PAVONAZZETTO, GIALLO, 0.10)


def exedra_bay(c, surface, s0, s1, disc):
    if disc:
        exedra_niche(c, surface, (s0 + s1) / 2)
        roundel_panel(c, surface, (s0, s1, 6.52, 9.03), disc, 0.62)
    else:
        c.panel(surface, (s0, s1, 1.22, 2.10), PAVONAZZETTO, GIALLO, 0.10)
        c.panel(surface, (s0, s1, 2.12, 5.04), GIALLO, GREEN, 0.10)
        c.panel(surface, (s0, s1, 5.06, 5.88), PAVONAZZETTO, GIALLO, 0.10)
        c.panel(surface, (s0, s1, 6.52, 9.03), PAVONAZZETTO, GIALLO, 0.14)


def back_wall_edges(limit, niche_s):
    """Bay limits of a back wall with three niches: narrow bay, niche, wide bay, niche, wide bay, niche, narrow bay."""
    return [-limit, -niche_s - 0.96, -niche_s + 0.96, -0.96, 0.96, niche_s - 0.96, niche_s + 0.96, limit]


def exedra_registers(c, surface, edges, discs):
    for k, (s0, s1) in enumerate(zip(edges, edges[1:])):
        exedra_bay(c, surface, s0, s1, discs.get(k))
    dado_slabs(c, surface, edges[0], edges[-1])
    capital_register(c, surface, edges[0], edges[-1])


def exedra_strings(c, path):
    c.course(socle_profile(), path, 0, WHITE, cap=True)
    c.course(cap_profile(0.16, 0.08), path, Z_DADO - 0.16, WHITE, cap=True)
    small_entablature(c, path)
    c.course(string_profile(), path, Z_STRING_HIGH[0], WHITE, cap=True)


def small_entablature(c, path):
    z0, z1 = Z_STRING_LOW
    architrave_h, cornice_h = 0.30, z1 - z0 - 0.30
    c.course([(0, 0), *shifted(orders.architrave_profile(architrave_h), 0.03), (0, architrave_h)], path, z0, WHITE, cap=True)
    for profile, mat in ornamented_cornice(cornice_h, 0.24):
        c.course(profile, path, z0 + architrave_h, mat, cap=mat == WHITE)


def exedra_crown(c, loop):
    """Upper entablature round the inside of the exedra and along the back of the column beam, then the ceiling."""
    offset, z = 0.04, Z_CAPITAL_TOP
    path = PlanPath(loop, closed=True)
    c.course(shifted([(-0.04, 0), *orders.architrave_profile(0.55), (0, 0.55)], offset), path, z, WHITE)
    c.course([(offset, 0.55), (offset, 1.20)], path, z, PORPHYRY)
    c.course(shifted(orders.cornice_profile(0.60, 0.42), offset, 1.20), path, z, WHITE)
    c.mb.polygon([(*p, D.Z_EXEDRA_CEILING) for p in loop], WHITE, x_dir=(1, 0, 0))


def exedra_beam_soffit(c):
    half, z = D.EXEDRA_HALF_ANGLE, Z_CAPITAL_TOP + 0.005
    angles = np.linspace(-half, half, 17)
    radii = [EXEDRA_BEAM_BACK_R + 0.02, R - 0.06]
    points = [[(*on_circle(r, a), z) for a in angles] for r in radii]
    c.mb.grid(points, np.radians(angles) * R, [0, radii[0] - radii[1]], WHITE)
    for angle, reach in [(-8.0, 0.78), (0.0, 0.92), (8.0, 0.78)]:
        origin = on_circle(22.25, angle)
        surface = ceiling((*origin, z), (origin.y, -origin.x, 0))
        c.panel(surface, (-reach, reach, -0.38, 0.38), PORPHYRY, WHITE, 0.10)


def beam_back():
    count = 14
    return [on_circle(EXEDRA_BEAM_BACK_R, D.EXEDRA_HALF_ANGLE * (1 - 2 * k / count)) for k in range(count + 1)]


def exedra_columns(azimuths, shaft):
    column = orders.column_mesh(D.INNER_COLUMN_H, D.INNER_COLUMN_D, shaft, WHITE, flutes=24)
    for azimuth in azimuths:
        for side in (-1, 1):
            put(column, azimuth, on_circle(D.EXEDRA_COLUMN_R, side * D.EXEDRA_COLUMN_OFFSET_ANGLE))


def trapezoid_exedra():
    c, half = Cladding("ExedraTrapezoid"), D.EXEDRA_HALF_ANGLE
    back_r, clad_r = D.EXEDRA_TRAPEZOID_BACK_R, R + PILASTER_ZONE + 0.03
    back = concave(back_r)
    edge = math.radians(half) * back_r
    niche_s = 3.26
    holes = [niche_hole(s, 0.75, 1.44, 4.62) for s in (-niche_s, 0, niche_s)]
    c.mb.wall(back.at(0), -edge, edge, 0, D.Z_EXEDRA_CEILING, GREEN, holes=holes, dx=back.step)
    exedra_registers(c, back, back_wall_edges(edge - 0.02, niche_s), NICHE_DISCS)
    for side in (-1, 1):
        front, corner = on_circle(R, side * half), on_circle(back_r, side * half)
        outward = (corner - front).normalized()
        surface = flat((*front, 0), (*(outward * -side), 0))
        reach = [0, back_r - R] if side < 0 else [R - back_r, 0]
        c.mb.wall(surface.at(0), *reach, 0, D.Z_EXEDRA_CEILING, GREEN, dx=10)
        near, far = clad_r - R, back_r - R - 0.02
        edges = [near, (near + far) / 2, far]
        edges = edges if side < 0 else [-s for s in reversed(edges)]
        exedra_registers(c, surface, edges, {})
        zone = (0, near) if side < 0 else (-near, 0)
        c.slab(surface, (*zone, 0, Z_CAPITAL_TOP), GIALLO)
    wall = [on_circle(clad_r, -half), *(p for p in back.path(-edge, edge)), on_circle(clad_r, half)]
    exedra_strings(c, PlanPath(wall))
    loop = [*back.path(-edge, edge), *beam_back()]
    exedra_crown(c, loop)
    exedra_beam_soffit(c)
    for x in (-3.4, -1.7, 0, 1.7, 3.4):
        c.panel(ceiling((x, 24.35 - 0.02 * x * x, D.Z_EXEDRA_CEILING)), (-0.72, 0.72, -0.72, 0.72), GIALLO, WHITE, 0.14)
    place_bays(c, D.EXEDRA_TRAPEZOID_AZIMUTHS)
    exedra_columns(D.EXEDRA_TRAPEZOID_AZIMUTHS, GIALLO)
    for side in (-1, 1):
        plan = on_circle(R + PILASTER_ZONE / 2 + 0.01, side * half)
        for azimuth in D.EXEDRA_TRAPEZOID_AZIMUTHS:
            put(large_pilaster(), azimuth, plan, front=(-side * plan.y, side * plan.x))


def semicircle_exedra():
    c = Cladding("ExedraSemicircle")
    r, centre_y = D.EXEDRA_SEMICIRCLE_R, D.EXEDRA_SEMICIRCLE_CENTRE_R
    back = concave(r, centre_y, 0.3)
    front = on_circle(R, D.EXEDRA_HALF_ANGLE)
    limit_angle = math.acos((front.y + PILASTER_ZONE + 0.02 - centre_y) / r)
    limit, quarter = limit_angle * r, math.pi / 2 * r
    niche_s = 3.70
    holes = [niche_hole(s, 0.75, 1.44, 4.62) for s in (-niche_s, 0, niche_s)]
    c.mb.wall(back.at(0), -limit, limit, 0, D.Z_EXEDRA_CEILING, GREEN, holes=holes, dx=back.step)
    exedra_registers(c, back, back_wall_edges(limit - 0.02, niche_s), NICHE_DISCS)
    for side in (-1, 1):
        a, b = sorted((side * limit, side * quarter))
        c.mb.wall(back.at(0), a, b, 0, D.Z_EXEDRA_CEILING, GIALLO, dx=back.step)
        ends = [Vector((side * front.x, front.y)), Vector((side * r, centre_y))]
        p, q = ends if side < 0 else ends[::-1]
        c.mb.wall(flat((*p, 0), (*(q - p), 0)).at(0), 0, (q - p).length, 0, D.Z_EXEDRA_CEILING, GIALLO, dx=10)
    exedra_strings(c, PlanPath(back.path(-limit, limit)))
    crown_angle = math.degrees(math.acos((EXEDRA_BEAM_BACK_R**2 - r**2 - centre_y**2) / (2 * centre_y * r)))
    arc = [on_circle(r, a, centre_y) for a in np.linspace(-crown_angle, crown_angle, 40)]
    beam_half = math.degrees(math.atan2(arc[-1].x, arc[-1].y))
    beam = [on_circle(EXEDRA_BEAM_BACK_R, a) for a in np.linspace(beam_half, -beam_half, 15)[1:-1]]
    exedra_crown(c, [*arc, *beam])
    exedra_beam_soffit(c)
    for x, y in [(-1.8, 24.1), (0, 24.6), (1.8, 24.1)]:
        c.panel(ceiling((x, y, D.Z_EXEDRA_CEILING)), (-0.75, 0.75, -0.75, 0.75), GIALLO, WHITE, 0.14)
    place_bays(c, D.EXEDRA_SEMICIRCULAR_AZIMUTHS)
    exedra_columns(D.EXEDRA_SEMICIRCULAR_AZIMUTHS, PAVONAZZETTO)
    for side in (-1, 1):
        plan = (side * r, front.y + PILASTER_ZONE / 2)
        for azimuth in D.EXEDRA_SEMICIRCULAR_AZIMUTHS:
            put(large_pilaster(), azimuth, plan, front=(-side, 0))


def trimmed_to_drum(p):
    return Vector((p.x, -math.sqrt(R * R - p.x * p.x)))


def main_entablature_courses():
    """(profile, material) pairs of the interior entablature. Out from the face plane, up from z 10.60."""
    architrave = [(LEDGE_BACK, 0), *orders.architrave_profile(FRIEZE_Z), (0, FRIEZE_Z)]
    bed = [(0, CORNICE_Z), (0, 1.36), *orders.cyma_reversa((0, 1.36), (0.05, 1.42), 6), (0.06, 1.42)]
    ornament = [(0.06, 1.42), (0.12, 1.66)]
    crown = [(0.12, 1.66), (MODILLION_BACK_OUT, 1.66), (MODILLION_BACK_OUT, MODILLION_SOFFIT_Z), (0.62, MODILLION_SOFFIT_Z)]
    crown += [(0.62, 1.885), (0.66, 1.885), (0.66, 2.03), *orders.cyma_reversa((0.66, 2.03), (0.71, 2.08), 6), (0.73, 2.08)]
    crown += [*orders.cyma_recta((0.73, 2.08), (0.885, 2.25), 8), (CORNICE_OUT, 2.25), (CORNICE_OUT, 2.30), (LEDGE_BACK, 2.30)]
    return [(architrave, WHITE), ([(0, FRIEZE_Z), (0, CORNICE_Z)], PORPHYRY), (bed, WHITE), (ornament, ORNAMENT), (crown, WHITE)]


def main_entablature_path():
    face_r, half = R - FACE_D, APSE_BLOCK_HALF
    jamb_x, apse_x = D.ENTRANCE_HALF_WIDTH - FACE_D, D.APSE_HALF_WIDTH - FACE_D
    outer_x, inner_x = D.APSE_FLANK_COLUMN_X + half, D.APSE_FLANK_COLUMN_X - half
    front_y = D.APSE_FLANK_COLUMN_Y - half
    step_y = math.sqrt(face_r**2 - ((inner_x + apse_x) / 2) ** 2)
    start = math.degrees(math.asin(jamb_x / face_r))
    clear = math.degrees(math.asin((outer_x + CORNICE_OUT) / (face_r - CORNICE_OUT))) + 0.8
    arc = [kit.polar(face_r, a).to_2d() for a in np.linspace(start, 180 - clear, 91)]
    right = [Vector((jamb_x, trimmed_to_drum(Vector((jamb_x, 0))).y)), *arc]
    right += [Vector(p) for p in [
        (outer_x, math.sqrt(face_r**2 - outer_x**2)), (outer_x, front_y), (inner_x, front_y),
        (inner_x, step_y), (apse_x, step_y), (apse_x, D.APSE_CENTRE_R),
    ]]
    left = [Vector((-p.x, p.y)) for p in right]
    apse = [on_circle(apse_x, a, D.APSE_CENTRE_R) for a in np.linspace(-90, 90, 41)[1:-1]]
    return PlanPath([*left, *apse, *reversed(right)])


def main_entablature():
    c, path = Cladding("MainEntablature"), main_entablature_path()
    for profile, mat in main_entablature_courses():
        c.course(profile, path, Z_CAPITAL_TOP, mat, trim=trimmed_to_drum)
    for side in (-1, 1):
        x0, x1 = sorted(side * (D.APSE_FLANK_COLUMN_X + k * (APSE_BLOCK_HALF - 0.05)) for k in (-1, 1))
        y0, y1 = D.APSE_FLANK_COLUMN_Y - APSE_BLOCK_HALF + 0.05, 21.35
        c.mb.box(x0, x1, y0, y1, Z_CAPITAL_TOP + 0.005, Z_TOP - 0.010, WHITE, skip="xXyY")
    c.mb.to_object(COLLECTION)
    modillions(path)


def modillions(path):
    width, height, projection = MODILLION_SIZE
    mesh = orders.modillion_mesh(width, height, projection, WHITE)
    z = Z_CAPITAL_TOP + MODILLION_SOFFIT_Z - height
    for first, last in path.runs():
        margins = [0.14 if path.turn(k) > 0 else 0.72 for k in (first, last)]
        start, end = path.lengths[first] + margins[0], path.lengths[last] - margins[1]
        if path.lengths[last] - path.lengths[first] < 0.5:
            continue
        for distance in np.linspace(start, end, max(1, round((end - start) / MODILLION_SPACING)) + 1):
            point, out = path.along(first, last, distance)
            x, y = point + out * MODILLION_BACK_OUT
            kit.place(mesh, COLLECTION, (x, y, z), math.atan2(out.y, out.x) + math.pi / 2)


def semidome(c):
    r, columns, rows = D.APSE_R, 72, 32
    centre = Vector((0, D.APSE_CENTRE_R, Z_TOP))
    middle, up = Vector((0, 1, 1)).normalized(), Vector((0, -1, 1)).normalized()
    points, us, vs = [], [], []
    for elevation in np.linspace(0, math.pi / 2, rows + 1):
        row = []
        for a in np.linspace(-math.pi / 2, math.pi / 2, columns + 1):
            level = math.cos(elevation) if elevation < math.pi / 2 - 1e-9 else 0.0
            row.append(Vector((level * math.sin(a), level * math.cos(a), math.sin(elevation))))
        flat_uv = [equidistant(d, middle, up, r) for d in row]
        points.append([centre + d * r for d in row])
        us.append([u for u, _ in flat_uv])
        vs.append([v for _, v in flat_uv])
    c.mb.grid(points, np.array(us), np.array(vs), MOSAIC)


def equidistant(direction, middle, up, r):
    angle = direction.angle(middle)
    aside = Vector((direction.x, direction.dot(up)))
    if aside.length < 1e-9:
        return 0.0, 0.0
    aside = aside.normalized() * angle * r
    return aside.x, aside.y


def apse_barrel(c):
    r, angles = D.APSE_R, np.linspace(math.pi, 0, 73)
    ring = [(r * math.cos(a), Z_TOP + r * math.sin(a)) for a in angles]
    back = [(x, D.APSE_CENTRE_R, z) for x, z in ring]
    front = [(x, math.sqrt(R * R - x * x), z) for x, z in ring]
    vs = np.array([[0.0] * len(ring), [b[1] - f[1] for b, f in zip(back, front)]])
    c.mb.grid([back, front], (math.pi - angles) * r, vs, WHITE)


def apse_walls(c):
    r, centre_y = D.APSE_R, D.APSE_CENTRE_R
    wall, front_y = concave(r, centre_y, 0.3), math.sqrt(R * R - r * r)
    quarter = math.pi / 2 * r
    limit = math.acos((front_y + APSE_PILASTER_ZONE - centre_y) / r) * r
    c.mb.wall(wall.at(0), -limit, limit, 0, Z_TOP, GREEN, dx=wall.step)
    inner_s = 2.55
    for side in (-1, 1):
        a, b = sorted((side * limit, side * quarter))
        c.mb.wall(wall.at(0), a, b, 0, Z_TOP, GIALLO, dx=wall.step)
        origin_y, direction = (front_y, 1) if side < 0 else (centre_y, -1)
        jamb = flat((side * r, origin_y, 0), (0, direction, 0))
        c.mb.wall(jamb.at(0), 0, centre_y - front_y, 0, Z_TOP, GIALLO, dx=10)
        s0, s1 = sorted((side * (inner_s - 0.46), side * (inner_s + 0.46)))
        c.slab(wall, (s0, s1, 0, Z_CAPITAL_TOP), GIALLO)
    for s0, s1 in [(-limit, -inner_s - 0.46), (-inner_s + 0.46, inner_s - 0.46), (inner_s + 0.46, limit)]:
        apse_bay(c, wall, s0, s1)
    pilaster = orders.pilaster_mesh(D.INNER_COLUMN_H, APSE_PILASTER_W, APSE_PILASTER_D, GIALLO, WHITE)
    for side in (-1, 1):
        plan = wall.point(side * inner_s, 0, 0).to_2d()
        put(pilaster, D.APSE_AZIMUTH, plan, front=Vector((0, centre_y)) - plan)
        put(pilaster, D.APSE_AZIMUTH, (side * r, front_y + APSE_PILASTER_ZONE / 2), front=(-side, 0))


def apse_bay(c, wall, s0, s1):
    dado(c, wall, s0, s1)
    c.panel(wall, (s0, s1, 1.22, 3.20), GIALLO, PAVONAZZETTO, 0.20)
    c.panel(wall, (s0, s1, 3.22, 9.03), GIALLO, PAVONAZZETTO, 0.20)
    c.course(string_profile(), PlanPath(wall.path(s0, s1)), Z_STRING_HIGH[0], WHITE, cap=True)
    capital_register(c, wall, s0, s1)


def moulded_block(c, x0, x1, y0, y1, z0, z1, base=(0.16, 0.05), cap=(0.13, 0.07), field=PAVONAZZETTO, back=False):
    """Block with base and cap mouldings and a framed panel on each visible side."""
    corners = [(x0, y1), (x0, y0), (x1, y0), (x1, y1)]
    path = PlanPath(corners, closed=back)
    c.course([(0, 0)] + orders.base_moulding_profile(*base), path, z0, WHITE)
    c.course(cap_profile(*cap), path, z1 - cap[0], WHITE)
    c.mb.box(x0, x1, y0, y1, z0, z1, WHITE, skip="zY" if not back else "z")
    sides = [((x0, y1), (x0, y0)), ((x0, y0), (x1, y0)), ((x1, y0), (x1, y1)), ((x1, y1), (x0, y1))]
    for (ax, ay), (bx, by) in sides if back else sides[:3]:
        length = math.dist((ax, ay), (bx, by))
        face = flat((ax, ay, 0), (bx - ax, by - ay, 0))
        c.panel(face, (0.05, length - 0.05, z0 + base[0] + 0.03, z1 - cap[0] - 0.03), field, WHITE, 0.07)


def apse_altar(c):
    for rise, x, y0, y1 in [(0, 2.20, 22.35, 25.10), (1, 1.85, 22.70, 24.90)]:
        c.mb.box(-x, x, y0, y1, 0.17 * rise, 0.17 * (rise + 1), WHITE, skip="z")
    moulded_block(c, -1.15, 1.15, 23.50, 24.25, 0.34, 1.32, base=(0.14, 0.05), field=PORPHYRY, back=True)
    c.course(cap_profile(0.12, 0.10), PlanPath([(-1.25, 24.32), (-1.25, 23.42), (1.25, 23.42), (1.25, 24.32)], closed=True), 1.32, WHITE)
    c.mb.box(-1.25, 1.25, 23.42, 24.32, 1.32, 1.44, WHITE, skip="xXyY")


def apse():
    c = Cladding("Apse")
    apse_walls(c)
    semidome(c)
    apse_barrel(c)
    apse_altar(c)
    c.mb.to_object(COLLECTION)
    column = orders.column_mesh(D.INNER_COLUMN_H, D.INNER_COLUMN_D, GIALLO, WHITE, flutes=24)
    for side in (-1, 1):
        kit.place(column, COLLECTION, (side * D.APSE_FLANK_COLUMN_X, D.APSE_FLANK_COLUMN_Y, 0))


class Pediment:
    """Upper outline of an aedicule: height of a line raised by u above the tympanum edge, at distance x."""

    def __init__(self, segmental):
        self.segmental = segmental
        self.reach = AEDICULE_HALF + AEDICULE_CORNICE_OUT
        self.base_z = Z_PEDIMENT - 0.42 * RAKING_H
        self.slope = PEDIMENT_RISE / self.reach
        self.radius = (self.reach**2 + PEDIMENT_RISE**2) / (2 * PEDIMENT_RISE)

    def height(self, x, u):
        if self.segmental:
            centre_z = self.base_z + PEDIMENT_RISE - self.radius
            return centre_z + math.sqrt((self.radius + u) ** 2 - x * x)
        return self.base_z + (self.reach - abs(x)) * self.slope + u * math.hypot(1, self.slope)

    def stations(self, reach, u):
        if not self.segmental:
            return [-reach, 0.0, reach]
        end = math.asin(reach / (self.radius + u))
        return [(self.radius + u) * math.sin(t) for t in np.linspace(-end, end, 25)]


def raking_cornice(c, pediment):
    profile = orders.cornice_profile(RAKING_H, AEDICULE_CORNICE_OUT)[:-1]
    points, us = [], []
    for out, up in profile:
        reach, y = AEDICULE_HALF + out, -AEDICULE_DEPTH - out
        front = [(x, y, pediment.height(x, up)) for x in pediment.stations(reach, up)]
        row = [(-reach, 0, front[0][2]), *front, (reach, 0, front[-1][2])]
        points.append(row)
        along = np.array(cumulative(row))
        us.append(along - along[-1] / 2)
    c.mb.grid(points, np.array(us), cumulative(profile), WHITE)
    edge = points[-1][1:-1]
    roof = [edge, [(x, 0, z) for x, _, z in edge]]
    c.mb.grid(roof, us[-1][1:-1], [0, -edge[0][1]], WHITE)


def tympanum(c, pediment):
    top = [(x, pediment.height(x, 0)) for x in reversed(pediment.stations(AEDICULE_HALF, 0))]
    outline = [(-AEDICULE_HALF, Z_PEDIMENT), (AEDICULE_HALF, Z_PEDIMENT), *top]
    c.mb.polygon([(x, -AEDICULE_DEPTH, z) for x, z in outline], WHITE)
    c.mb.box(-AEDICULE_HALF, AEDICULE_HALF, -AEDICULE_DEPTH, 0, Z_PEDIMENT, top[0][1], WHITE, skip="yYzZ")


def aedicule_entablature(c, frieze):
    w, p = AEDICULE_HALF, AEDICULE_DEPTH
    path = PlanPath([(-w, 0), (-w, -p), (w, -p), (w, 0)])
    architrave_h, frieze_h, cornice_h = AEDICULE_COURSES
    z = Z_AEDICULE_ARCHITRAVE
    c.course([*orders.architrave_profile(architrave_h), (0, architrave_h)], path, z, WHITE)
    c.course([(0, 0), (0, frieze_h)], path, z + architrave_h, frieze)
    for profile, mat in ornamented_cornice(cornice_h, AEDICULE_CORNICE_OUT):
        c.course(profile, path, z + architrave_h + frieze_h, mat)
    c.mb.polygon([(-w, 0, z), (w, 0, z), (w, -p, z), (-w, -p, z)], WHITE, x_dir=(1, 0, 0))
    c.panel(ceiling((0, -0.60, z)), (-0.88, 0.88, -0.38, 0.38), GIALLO, WHITE, 0.10)


def aedicule_podium(c):
    for side in (-1, 1):
        x = side * AEDICULE_COLUMN_X
        moulded_block(c, x - 0.42, x + 0.42, -1.27, 0.0, 0, Z_PODIUM, base=(0.22, 0.05), cap=(0.15, 0.05))
    front = flat((0, -0.62, 0), (1, 0, 0))
    c.mb.box(-0.90, 0.90, -0.62, 0, 0, Z_PODIUM, WHITE, skip="xXYz")
    c.panel(front, (-0.85, 0.85, 0.36, 1.18), PAVONAZZETTO, WHITE, 0.07)
    for rise, y in enumerate((-1.62, -1.32)):
        c.mb.box(-0.92, 0.92, y, -0.62, 0.17 * rise, 0.17 * (rise + 1), WHITE, skip="Yz")
    moulded_block(c, -0.62, 0.62, -1.02, -0.62, 0.34, 1.10, base=(0.12, 0.04), cap=(0.10, 0.04), field=PORPHYRY)
    c.course(cap_profile(0.12, 0.06), PlanPath([(-0.72, -0.62), (-0.72, -1.10), (0.72, -1.10), (0.72, -0.62)]), 1.10, WHITE)
    c.mb.box(-0.72, 0.72, -1.10, -0.62, 1.10, 1.22, WHITE, skip="xXyY")


def aedicule_wall(c):
    plate = flat((0, AEDICULE_PLATE_Y, 0), (1, 0, 0))
    w, top = AEDICULE_HALF, Z_AEDICULE_ARCHITRAVE
    c.mb.wall(plate.at(0), -w, w, Z_PODIUM, top, GIALLO, holes=[niche_hole(0, 0.74, 1.50, 5.34)], dx=10)
    c.mb.box(-w, w, AEDICULE_PLATE_Y, 0, Z_PODIUM, top, GIALLO, skip="yYzZ")
    c.niche(plate, 0, 0.74, 1.50, 5.34, 0.60)
    c.panel(plate, (-0.92, 0.92, 5.58, 6.20), PORPHYRY, PAVONAZZETTO, 0.09)


def aedicule_template(segmental):
    c = Cladding("AediculeSegmental" if segmental else "AediculeTriangular")
    pediment = Pediment(segmental)
    aedicule_podium(c)
    aedicule_wall(c)
    aedicule_entablature(c, PORPHYRY if segmental else GREEN)
    raking_cornice(c, pediment)
    tympanum(c, pediment)
    return c.mb.to_mesh()


def aedicules():
    respond = orders.pilaster_mesh(AEDICULE_COLUMN_H, 0.44, 0.07, PAVONAZZETTO, WHITE)
    for segmental, azimuths in [(False, D.AEDICULE_TRIANGULAR_AZIMUTHS), (True, D.AEDICULE_SEGMENTAL_AZIMUTHS)]:
        template = aedicule_template(segmental)
        for azimuth in azimuths:
            shaft = AEDICULE_SHAFTS[azimuth]
            column = orders.column_mesh(AEDICULE_COLUMN_H, AEDICULE_COLUMN_D, shaft, WHITE, flutes=24 if shaft == GIALLO else 0)
            put(template, azimuth, (0, R))
            for side in (-1, 1):
                x = side * AEDICULE_COLUMN_X
                put(column, azimuth, (x, R + AEDICULE_COLUMN_Y), Z_PODIUM)
                put(respond, azimuth, (x, R + AEDICULE_PLATE_Y), Z_PODIUM)


def build():
    piers()
    trapezoid_exedra()
    semicircle_exedra()
    apse()
    aedicules()
    main_entablature()
