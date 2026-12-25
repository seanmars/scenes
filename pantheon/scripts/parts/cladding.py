"""Marble incrustation tools for the lower storey of the rotunda and for everything that is fixed to its walls.

Bay templates stand on the +Y side of the plan, x to the viewer's right, and are turned to their azimuth.
Wall coordinates: s to the viewer's right, z up, d toward the viewer. Rectangles are (s0, s1, z0, z1).
"""

import math
import random

import numpy as np
from mathutils import Vector

import kit
import orders

COLLECTION = "InteriorLower"
GIALLO, PAVONAZZETTO = "marble_giallo", "marble_pavonazzetto"
PORPHYRY, GREEN = "porphyry_plain", "marble_green"
WHITE, WEATHERED = "marble_white", "marble_cornice"
EGG_ROW, LEAF_ROW = "ornament_egg_dart", "ornament_leaf"
STRIP_ASPECT = 4.0

GAP = 0.004
SLAB_D = 0.024
FIELD_D = 0.014
FLUSH_D = 0.006
EDGE_RISE = 0.004
MOULDING_WIDTH = 0.036
LONGEST_SLAB = 2.2


class Surface:
    """Wall, vault or soffit. step and rise limit the length of a flat facet along s and along z."""

    def __init__(self, point, step, rise=1e9):
        self.point, self.step, self.rise = point, step, rise

    def at(self, d):
        return lambda s, z: self.point(s, z, d)

    def columns(self, length):
        return max(1, math.ceil(abs(length) / self.step - 1e-6))

    def rows(self, length):
        return max(1, math.ceil(abs(length) / self.rise - 1e-6))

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


def curved_ceiling(r, height, step=0.4):
    """Soffit of a ring: s along the circle of radius r, z toward the centre, d downward."""
    return Surface(lambda s, z, d: Vector(((r - z) * math.sin(s / r), (r - z) * math.cos(s / r), height - d)), step)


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

    def mitre(self, station):
        before, after = (right_of(e) for e in self.around(station))
        return (before + after) / (1 + before.dot(after))

    def ring(self, station, profile):
        base, mitre = self.points[station % len(self.points)], self.mitre(station)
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

    def segment(self, first, last, distance):
        return next((k for k in range(first, last) if distance <= self.lengths[k + 1] + 1e-9), last - 1)

    def along(self, first, last, distance):
        k = self.segment(first, last, distance)
        return self.points[k] + self.edges[k] * (distance - self.lengths[k]), right_of(self.edges[k])

    def run_point(self, first, last, distance, out):
        """Point out in front of a run; the ends of the run are cut square instead of mitred."""
        k = self.segment(first, last, distance)
        ends = [right_of(self.edges[k]) if j in (first, last) else self.mitre(j) for j in (k, k + 1)]
        p, q = (self.points[j % len(self.points)] + end * out for j, end in zip((k, k + 1), ends))
        return p.lerp(q, (distance - self.lengths[k]) / (self.lengths[k + 1] - self.lengths[k]))


class SegmentArch:
    """Opening with vertical jambs and a flat segmental head."""

    def __init__(self, xc, half_width, z0, z_spring, z_crown, segments=16):
        rise = z_crown - z_spring
        self.xc, self.half, self.z0, self.z_spring, self.segments = xc, half_width, z0, z_spring, segments
        self.x0, self.x1 = xc - half_width, xc + half_width
        self.r = (half_width**2 + rise**2) / (2 * rise)
        self.zc = z_crown - self.r

    def head(self, x):
        return self.zc + math.sqrt(self.r**2 - min(abs(x - self.xc), self.half) ** 2)

    def breaks(self):
        return list(np.linspace(self.x0, self.x1, self.segments + 1))

    def head_line(self):
        return [(x, self.head(x)) for x in self.breaks()]

    def span(self, x):
        return self.z0, float(np.interp(x, *zip(*self.head_line())))

    def outline(self):
        return [(x, self.z0) for x in self.breaks()] + self.head_line()[::-1]


class Ellipse:
    def __init__(self, xc, zc, half_width, half_height, segments=40):
        self.xc, self.zc, self.a, self.b, self.segments = xc, zc, half_width, half_height, segments
        self.x0, self.x1 = xc - half_width, xc + half_width

    def breaks(self):
        return [self.xc - self.a * math.cos(math.pi * k / (self.segments // 2)) for k in range(self.segments // 2 + 1)]

    def span(self, x):
        h = self.b * math.sqrt(max(1 - ((x - self.xc) / self.a) ** 2, 0.0))
        return self.zc - h, self.zc + h


class Skyline:
    """Everything below (or above) a ragged line, as an opening for MeshBuilder.wall."""

    def __init__(self, points, z_limit):
        self.xs, self.zs = zip(*points)
        self.z_limit, self.x0, self.x1 = z_limit, self.xs[0], self.xs[-1]

    def breaks(self):
        return list(self.xs)

    def span(self, x):
        return tuple(sorted((float(np.interp(x, self.xs, self.zs)), self.z_limit)))


class Cladding:
    """MeshBuilder with marble incrustation tools. Every slab receives its own UV offset."""

    def __init__(self, name):
        self.mb = kit.MeshBuilder(name)
        self.rng = random.Random(name)

    def uv_shift(self):
        return self.rng.uniform(0, 3), self.rng.uniform(0, 3)

    def wall(self, surface, s0, s1, z0, z1, mat, holes=(), d=0.0):
        self.mb.wall(surface.at(d), s0, s1, z0, z1, mat, holes=holes, dx=min(surface.step, 10), uv_offset=self.uv_shift())

    def field(self, surface, rect, d, mat, matched=False):
        """Plain slab. matched: two halves mirrored about the middle, like opened book pages."""
        s0, s1, z0, z1 = rect
        du, dv = self.uv_shift()
        count = surface.columns(s1 - s0)
        ss = np.linspace(s0, s1, count + (count % 2 if matched else 0) + 1)
        zs = np.linspace(z0, z1, surface.rows(z1 - z0) + 1)
        us = np.abs(ss - (s0 + s1) / 2) if matched else ss
        self.mb.grid([[surface.point(s, z, d) for s in ss] for z in zs], us + du, zs + dv, mat)

    def frame(self, surface, rect, profile, mat, open_foot=False):
        """Mitred frame. Profile: (inset from the rectangle, depth d), from the outer edge inward. open_foot: jambs and head only."""
        for side in range(1 if open_foot else 0, 4):
            du, dv = self.uv_shift()
            rows, us = [], []
            count = surface.columns(rect[1] - rect[0]) if side % 2 == 0 else surface.rows(rect[3] - rect[2])
            steps = np.linspace(0, 1, count + 1)
            for amount, d in profile:
                s0, s1, z0, z1 = inset(rect, amount)
                z0 = rect[2] if open_foot else z0
                corners = [(s0, z0), (s1, z0), (s1, z1), (s0, z1)]
                (sa, za), (sb, zb) = corners[side], corners[(side + 1) % 4]
                rows.append([surface.point(sa + (sb - sa) * t, za + (zb - za) * t, d) for t in steps])
                us.append(du + amount + steps * math.dist((sa, za), (sb, zb)))
            self.mb.grid(rows, np.array(us), np.array(cumulative(profile)) + dv, mat)

    def slab(self, surface, rect, mat, base=0.0, d=SLAB_D):
        self.frame(surface, rect, [(GAP, base), (GAP + 0.006, base + d)], mat)
        self.field(surface, inset(rect, GAP + 0.006), base + d, mat)

    def tile(self, surface, rect, mat, d=FLUSH_D, matched=False):
        """Flush slab with a hairline joint."""
        self.frame(surface, rect, [(0, d - 0.003), (0.002, d)], mat)
        self.field(surface, inset(rect, 0.002), d, mat, matched)

    def tiles(self, surface, edges, z0, z1, mats, d=FLUSH_D):
        for k, (s0, s1) in enumerate(zip(edges, edges[1:])):
            self.tile(surface, (s0, s1, z0, z1), mats[k % len(mats)], d, matched=True)

    def edged(self, surface, rect, mat, edge=WHITE, width=0.055, d=FLUSH_D, matched=False):
        """Flush field inside a thin fillet that stands a few millimetres proud."""
        self.fillet(surface, rect, edge, width, d)
        self.field(surface, inset(rect, width), d, mat, matched)

    def fillet(self, surface, rect, edge=WHITE, width=0.055, d=FLUSH_D):
        self.frame(surface, rect, [(0, 0), (0, d + EDGE_RISE), (width, d + EDGE_RISE), (width, d)], edge)

    def disc(self, surface, centre, radius, mat, ring=0.05, d=FLUSH_D + EDGE_RISE, segments=48):
        """Flush disc with a flat white ring round it."""
        sc, zc = centre
        angles = np.linspace(-math.pi / 2, 1.5 * math.pi, segments + 1)
        du, dv = self.uv_shift()

        def circle(r, depth):
            return [surface.point(sc + r * math.cos(a), zc + r * math.sin(a), depth) for a in angles]

        profile = [(radius + ring, d - EDGE_RISE), (radius + ring, d + 0.002), (radius, d + 0.002), (radius, d)]
        self.mb.grid([circle(*p) for p in profile], (angles - angles[0]) * radius, cumulative(profile), WHITE)
        radii = [radius, radius / 2, 0.0]
        us = np.array([np.abs(r * np.cos(angles)) + du for r in radii])
        vs = np.array([r * np.sin(angles) + dv for r in radii])
        self.mb.grid([circle(r, d) for r in radii], us, vs, mat)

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
        """Oval disc inside a raised white moulding."""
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
            if mat in (EGG_ROW, LEAF_ROW):
                us, vs = self.ornament_uv(us - du, profile, mat)
            self.mb.grid(points, us, vs, mat)
        if cap:
            self.mb.polygon([(*p, u) for p, u in zip(rings[0], ups)], mat)
            self.mb.polygon([(*p, u) for p, u in zip(rings[-1], ups)], mat, flip=True)

    def courses(self, stack, path, z, cap=False):
        for profile, mat in stack:
            self.course(profile, path, z, mat, cap=cap and len(profile) > 2)

    @staticmethod
    def ornament_uv(us, profile, mat=EGG_ROW):
        """UVs for a carved strip whose image height fills the profile."""
        height, size = cumulative(profile)[-1], kit.SIZE_M[mat]
        return us * size / (height * STRIP_ASPECT), np.array(cumulative(profile)) * size / height

    def arch_band(self, surface, centre, r0, r1, half_angle, d, mat, segments=24):
        """Voussoirs of upright bricks: the courses of the texture run along the radius."""
        sc, zc = centre
        angles = np.radians(np.linspace(-half_angle, half_angle, segments + 1))
        profile = [(r0, 0.0), (r0, d), (r1, d), (r1, 0.0)]
        points = [[surface.point(sc + r * math.sin(a), zc + r * math.cos(a), depth) for a in angles] for r, depth in profile]
        du, dv = self.uv_shift()
        us = np.repeat(np.array(cumulative(profile))[:, None], segments + 1, axis=1) + du
        vs = np.tile(angles * (r0 + r1) / 2, (len(profile), 1)) + dv
        self.mb.grid(points, us, vs, mat)


def base_profile(height, projection):
    """Wall base: a plain socle under a torus and a cyma."""
    h, p = height, projection
    points = [(0, 0), (p, 0), (p, 0.73 * h), (0.86 * p, 0.735 * h)]
    points += [(0.86 * p + 0.10 * p * math.sin(t), 0.735 * h + 0.09 * h * (1 - math.cos(t)) / 2) for t in np.linspace(0, math.pi, 6)[1:]]
    return points + [*orders.cyma_reversa((0.80 * p, 0.83 * h), (0.25 * p, 0.96 * h), 6), (0.18 * p, 0.96 * h), (0.18 * p, h), (0, h)]


def cap_profile(height, projection):
    h, p = height, projection
    points = [(0, 0)] + orders.cyma_reversa((0.1 * p, 0.05 * h), (0.75 * p, 0.60 * h), 6)
    return points + [(p, 0.60 * h), (p, 0.96 * h), (0.94 * p, h), (0, h)]


def carved_cornice(height, projection, z=0.0, back=0.0, mat=WEATHERED):
    """Cornice of the aedicules in pieces: leaf row, plain band, bead-and-reel with egg-and-dart, corona, cyma (Desgodetz, pl. XXI)."""
    h, p = height, projection
    leaf = [(0, 0), (0.003 * p, 0), *orders.cyma_reversa((0.01 * p, 0.005 * h), (0.120 * p, 0.090 * h), 6)]
    band = [leaf[-1], (0.195 * p, 0.095 * h), (0.202 * p, 0.272 * h), (0.225 * p, 0.272 * h)]
    egg = [band[-1], *orders.ovolo((0.225 * p, 0.275 * h), (0.450 * p, 0.445 * h), 5)]
    crown = [egg[-1], (0.465 * p, 0.445 * h), (0.80 * p, 0.445 * h), (0.80 * p, 0.435 * h), (0.822 * p, 0.435 * h), (0.830 * p, 0.678 * h)]
    crown += [(0.866 * p, 0.690 * h), (0.866 * p, 0.735 * h), *orders.cyma_recta((0.870 * p, 0.735 * h), (0.975 * p, 0.880 * h), 6)]
    crown += [(p, 0.880 * h), (p, h), (back, h)]
    return [(shifted(piece, up=z), stone) for piece, stone in ((leaf, LEAF_ROW), (band, mat), (egg, EGG_ROW), (crown, mat))]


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
