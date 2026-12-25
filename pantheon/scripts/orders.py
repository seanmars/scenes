"""Classical orders library: columns, pilasters, modillions and moulding profiles.

Every *_mesh function caches by its arguments and returns a bpy Mesh for kit.place(), so instances share data.
Columns: origin at the centre of the base underside, standing along +Z.
Pilasters and modillions: back plane at y = 0, projecting toward -Y, centred on x = 0, base or underside at z = 0.
Profiles: lists of (out, up) in metres, bottom to top, for MeshBuilder.sweep or, after adding a radius, MeshBuilder.lathe.

A column of lower_d and a pilaster of the same width have equal bases (0.50 d) and capitals (1.12 d).
Capital and base numbers below are fractions of that diameter or width, called unit.
"""

import math
from typing import NamedTuple

import bmesh
import bpy
import numpy as np
from mathutils import Matrix

import dims
import kit

BASE_H = 0.50
CAPITAL_H = 1.12
UPPER_RATIO = 0.87
ABACUS_Z = 0.969
SMOOTH_ANGLE = 48.0
BELL = [(0.0, 0.0), (0.004, 0.25), (0.022, 0.50), (0.050, 0.68), (0.090, 0.82), (0.135, 0.915), (0.160, 0.950), (0.160, ABACUS_Z)]

FLUTE_ANGLES = np.radians(np.linspace(-90, 90, 9))
FLUTE_X = np.sin(FLUTE_ANGLES)
FLAT = np.zeros(9)
GROOVE = 0.92 * np.cos(FLUTE_ANGLES)
CABLE = np.array([0.0, 0.62, 0.32, 0.15, 0.10, 0.15, 0.32, 0.62, 0.0])
CABLE_END = np.array([0.0, 0.66, 0.52, 0.42, 0.38, 0.42, 0.52, 0.66, 0.0])
BEAD_ANGLES = np.array([0.43, 0.475, 0.525, 0.57])
BEAD_RISE = 0.07 * np.array([0.0, 0.92, 0.92, 0.0])
UNCABLED_SHAFTS = {"granite_grey", "granite_pink", "marble_weathered"}


class Style(NamedTuple):
    """How an order departs from the default one. plinth_h and base_h are shares of unit, cable_top is in metres above the foot.

    light: coarser leaves and bases for a small order that is only seen from a few metres away.
    """

    name: str = ""
    plinth_h: float = 0.160
    base_h: float = BASE_H
    double_scotia: bool = False
    cable_top: float | None = None
    beaded: bool = False
    straight: bool = False
    single_tier: bool = False
    light: bool = False


DEFAULT_STYLE = Style()


def _cached(name, build):
    return bpy.data.meshes.get(name) or build(name)


def _bell_out(z):
    outs, heights = zip(*BELL)
    return np.interp(z, heights, outs)


def _azimuth_dir(azimuth):
    a = math.radians(azimuth)
    return np.array([math.sin(a), -math.cos(a)])


def _seeded_offset(index):
    return (index * 0.377) % 1.0, (index * 0.619) % 1.0


def _run_length(points):
    return np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(np.asarray(points, float), axis=0), axis=1))])


class _Leaf:
    """Acanthus leaf in flat coordinates: rows follow the side veins, so leaflets, ribs and outline share vertices.

    outline: (y, x) of the leaflet tips from the lowest leaflet to the point. roots: (q, x, y) where the veins start.
    x is a fraction of the half width, y of the length, q runs from the lowest vein to the point.
    """

    LOBE = 3
    LEAFLET_REACH = (0.84, 1.0, 0.92)

    def __init__(self, outline, roots, leaflets, columns=(0.0, 0.30, 0.56, 0.80, 1.0), back_columns=(0, 1, 3, 5, 7, 9, 10), detail=2):
        self.outline, self.roots, self.leaflets = outline, roots, leaflets
        self.columns, self.back_columns, self.detail = columns, list(back_columns), detail

    def light(self):
        return _Leaf(self.outline, self.roots, self.leaflets, (0.0, 0.5, 1.0), (0, 1, 3, 5, 6), detail=1)

    def _rows(self):
        phases = 2 * self.detail
        count = self.leaflets * phases
        for i in range(count + 1):
            leaflet, phase = divmod(i, phases)
            lift = math.sin(math.pi * phase / phases)
            lobe_gap = phase == 0 and leaflet % self.LOBE == 0 and 0 < i < count
            full = self.LEAFLET_REACH[leaflet % self.LOBE] if phase else 0.95
            tilt = -1.3 if lobe_gap else 0.9 * ((leaflet % self.LOBE + phase / phases) / self.LOBE - 0.5)
            yield i / count, lift, full, tilt, lobe_gap

    def flat(self, half_width, length, relief):
        edge = np.array([(x * half_width, y * length) for y, x in self.outline])
        run = _run_length(edge)
        run /= run[-1]
        root_q, root_x, root_y = zip(*self.roots)
        t = np.array(self.columns)
        xs, ys, hs = [], [], []
        for q, lift, full, tilt, lobe_gap in self._rows():
            tip = np.array([np.interp(q, run, edge[:, 0]), np.interp(q, run, edge[:, 1])])
            root = np.array([np.interp(q, root_q, root_x) * half_width, np.interp(q, root_q, root_y) * length]) if q < 1 else tip
            fade = 1 - q**10
            rising = float(np.clip((q - root_q[1]) / 0.15, 0, 1))
            notch = (0.50 if lobe_gap else 0.15) * (1 - lift) ** 1.3 + 1 - full
            s = t * (1 - notch * fade)
            bend = root + (tip - root) * np.array([0.36, 0.60])
            curve = ((1 - s) ** 2)[:, None] * root + (2 * s * (1 - s))[:, None] * bend + (s**2)[:, None] * tip
            height = relief * (lift - 0.6) * np.interp(t, [0, 0.4, 0.8, 1], [0.55 * rising, 0.9, 1.0, 0.5])
            height = (height + relief * tilt * fade * t) * (q < 1)
            xs.append(np.concatenate([-curve[::-1, 0], [0], curve[:, 0]]))
            ys.append(np.concatenate([curve[::-1, 1], [root[1]], curve[:, 1]]))
            hs.append(np.concatenate([height[::-1], [relief * 0.8 * (1 - q**8) * rising], height]))
        return np.array(xs), np.array(ys), np.array(hs)


LEAF_LOWER = _Leaf(
    [(0.07, 0.82), (0.20, 0.96), (0.36, 1.0), (0.52, 0.93), (0.66, 0.80), (0.80, 0.76), (0.91, 0.64), (0.98, 0.36), (1.0, 0.0)],
    [(0, 0.70, 0), (0.42, 0.16, 0.05), (0.60, 0.12, 0.28), (0.78, 0.09, 0.56), (1, 0, 0.94)],
    10,
)
LEAF_UPPER = _Leaf(
    [(0.42, 0.54), (0.50, 0.80), (0.62, 1.0), (0.73, 0.94), (0.83, 0.84), (0.93, 0.64), (0.985, 0.34), (1.0, 0.0)],
    [(0, 0.52, 0), (0.38, 0.16, 0.05), (0.56, 0.12, 0.34), (0.76, 0.09, 0.62), (1, 0, 0.95)],
    9,
)
LEAF_CALYX = _Leaf(
    [(0.22, 0.62), (0.40, 0.92), (0.58, 1.0), (0.76, 0.86), (0.90, 0.60), (0.98, 0.30), (1.0, 0.0)],
    [(0, 0.40, 0), (0.45, 0.14, 0.12), (0.70, 0.10, 0.46), (1, 0, 0.92)],
    5,
    columns=(0.0, 0.5, 1.0),
    back_columns=(0, 1, 3, 5, 6),
)
LEAVES = (LEAF_LOWER, LEAF_UPPER, LEAF_CALYX)
LIGHT_LEAVES = tuple(leaf.light() for leaf in LEAVES)
CURL_TIER = [(0, 0), (0.56, 3), (0.68, 28), (0.80, 92), (0.90, 142), (1.0, 178)]
CURL_VOLUTE = [(0, 8), (0.25, 24), (0.55, 50), (0.75, 78), (0.88, 125), (1.0, 170)]
CURL_HELIX = [(0, 4), (0.40, 10), (0.62, 24), (0.80, 80), (0.90, 125), (1.0, 165)]


def _integrate(length, headings, samples):
    """Path (s, out, z) that follows headings in degrees from the vertical, given as (share of length, heading)."""
    s = np.linspace(0, 1, samples)
    angle = np.radians(np.interp(s, *zip(*headings)))
    middle, step = (angle[1:] + angle[:-1]) / 2, np.diff(s)
    out = np.concatenate([[0], np.cumsum(np.sin(middle) * step)])
    z = np.concatenate([[0], np.cumsum(np.cos(middle) * step)])
    return s * length, out * length, z * length


def _curl(headings, rise):
    """Leaf spine that bends forward and climbs to rise before it drops."""
    unit_z = _integrate(1.0, headings, 81)[2]
    return _integrate(rise / unit_z.max(), headings, 81)


def _add_leaf(mb, leaf, surface, half_width, spine, z0, relief, camber, thickness, back_from, mat, index):
    """Drape a leaf over surface(x, out) -> (px, py). The curled part gets its own back."""
    s, out, z = spine
    x, y, h = leaf.flat(half_width, s[-1], relief)
    tangent = np.stack([np.gradient(out, s), np.gradient(z, s)])
    tangent /= np.hypot(*tangent)
    t_out, t_z = np.interp(y, s, tangent[0]), np.interp(y, s, tangent[1])
    curled = np.clip(1 - t_z, 0, 1.6)
    droop = (x / half_width) ** 2 * camber * (curled * 1.5 - 1)
    u_shift, v_shift = _seeded_offset(index)
    climb = np.concatenate([[0], np.cumsum(np.abs(np.diff(h, axis=0)).mean(axis=1))])[:, None]
    u, v = x + u_shift, y + v_shift + climb

    def layer(height):
        px, py = surface(x, np.interp(y, s, out) + height * t_z)
        return np.stack([px, py, z0 + np.interp(y, s, z) - height * t_out], axis=-1)

    front = layer(h + droop)
    mb.grid(front, u, v, mat)
    first = int(np.argmax(y[:, 0] > back_from * s[-1]))
    depth = np.full(x.shape, thickness)
    depth[:, [0, -1]] = depth[-1] = 0
    back = layer(h * 0.8 + droop - depth)
    back[:, [0, -1]], back[-1] = front[:, [0, -1]], front[-1]
    part = np.ix_(range(first, len(x)), leaf.back_columns)
    _back_grid(mb, back[part], np.stack([u[part] + 0.5, v[part]], axis=-1), mat)


def _back_grid(mb, points, uvs, mat):
    """Reverse side of a grid, split along the same diagonals as the front so that the two sheets never cross."""
    for i in range(points.shape[0] - 1):
        for j in range(points.shape[1] - 1):
            a, b, c, d = (i, j), (i, j + 1), (i + 1, j + 1), (i + 1, j)
            for corners in ((a, c, b), (a, d, c)):
                p, q, r = (points[k] for k in corners)
                if np.linalg.norm(np.cross(q - p, r - p)) > 1e-9:
                    mb.face((p, q, r), [uvs[k] for k in corners], mat)


class _Bracket:
    """Vertical plane from a to b: point(s, w, z) runs s along it and w toward the viewer."""

    def __init__(self, a, b, outward):
        self.a, delta = np.asarray(a, float), np.asarray(b, float) - np.asarray(a, float)
        self.length = float(np.hypot(*delta))
        self.d = delta / self.length
        perp = np.array([self.d[1], -self.d[0]])
        self.side = 1.0 if perp @ np.asarray(outward) > 0 else -1.0
        self.w = perp * self.side

    def surface(self, x, out):
        return self.a[0] + self.d[0] * out - self.d[1] * x, self.a[1] + self.d[1] * out + self.d[0] * x

    def point(self, s, w, z):
        p = self.a + self.d * s + self.w * w
        return (p[0], p[1], z)


def _tube(mb, rings, mat):
    """Closed section swept through rings[i][j]; the winding is chosen so that faces point away from the section centre."""
    rings = np.asarray(rings, float)
    rings = np.concatenate([rings, rings[:, :1]], axis=1)
    a, b, c = rings[0, 0], rings[0, 1], rings[1, 0]
    outward = np.cross(b - a, c - a) @ ((a + b) / 2 - rings[0, :-1].mean(axis=0))
    mb.grid(rings, _run_length(rings[len(rings) // 2]), _run_length(rings.mean(axis=1)), mat, flip=outward < 0)


def _bezier(p0, p1, p2, p3, count):
    t = np.linspace(0, 1, count + 1)[:, None]
    p0, p1, p2, p3 = map(np.asarray, (p0, p1, p2, p3))
    return (1 - t) ** 3 * p0 + 3 * t * (1 - t) ** 2 * p1 + 3 * t**2 * (1 - t) * p2 + t**3 * p3


SCROLL_SECTION = [(1.0, 0.0), (0.0, 0.20), (-1.0, 0.0), (-1.0, 1.0), (1.0, 1.0), (0.72, 0.5)]
STEM_STEPS, SPIRAL_STEPS = 7, 25


def _spiral(centre, radius, turns, end_ratio, count):
    angles = np.linspace(0, turns * 2 * math.pi, count + 1)
    radii = radius * (1 - (1 - end_ratio) * (angles / angles[-1]) ** 0.85)
    return np.stack([centre[0] + radii * np.sin(angles), centre[1] + radii * np.cos(angles)], axis=1)


def _scroll(mb, bracket, z0, z_top, radius, half_width, unit, mat):
    """Volute or helix: a channelled ribbon that climbs from the cauliculus and rolls up under the abacus."""
    radius = min(radius, bracket.length * 0.36)
    centre = (bracket.length - radius, z_top - radius)
    lift = (0.02 * unit, z0 + 0.62 * (z_top - z0))
    stem = _bezier((0, z0), lift, (centre[0] - 0.55 * bracket.length, z_top), (centre[0], z_top), STEM_STEPS)
    path = np.concatenate([stem, _spiral(centre, radius, 1.6, 0.26, SPIRAL_STEPS)[1:]])
    tangent = np.gradient(path, axis=0)
    tangent /= np.linalg.norm(tangent, axis=1)[:, None]
    left = np.stack([-tangent[:, 1], tangent[:, 0]], axis=1)
    station = np.arange(len(path))
    progress = np.clip((station - STEM_STEPS) / SPIRAL_STEPS, 0, 1)
    growth = np.interp(station, [0, STEM_STEPS, len(path) - 1], [0.55, 1.0, 0.72])
    rings = []
    for p, n, turn, size in zip(path, left, progress, growth):
        thickness, width = 0.30 * radius * size, half_width * (0.75 + 0.25 * size)
        section = [(p - n * depth * thickness, width * w + 0.30 * half_width * turn) for w, depth in SCROLL_SECTION]
        rings.append([bracket.point(q[0], w, q[1]) for q, w in section])
    _tube(mb, rings, mat)
    _eye(mb, bracket, centre, 0.27 * radius, half_width, mat)
    _web(mb, bracket, centre, 0.49 * radius, half_width, mat)


def _web(mb, bracket, centre, radius, half_width, mat):
    """Two discs that close the scroll between its turns."""
    disc = kit.arc_points(centre[0], centre[1], radius, 0, 360, 12)[:-1]
    for w, front in ((0.35 * half_width, True), (-0.5 * half_width, False)):
        mb.face([bracket.point(s, w, z) for s, z in disc], disc, mat, flip=(bracket.side > 0) != front)


def _eye(mb, bracket, centre, radius, half_width, mat):
    angles = np.linspace(0, 2 * math.pi, 9)
    profile = [(radius, -half_width * 0.4), (radius, half_width * 1.35), (radius * 0.62, half_width * 1.62), (0.0, half_width * 1.72)]
    points = [[bracket.point(centre[0] + r * math.cos(a), w, centre[1] + r * math.sin(a)) for a in angles] for r, w in profile]
    mb.grid(points, angles * radius, _run_length(profile), mat, flip=bracket.side < 0)


class _RoundPlan:
    """Column capital: four equal faces around the axis."""

    RADIUS = 0.40

    def __init__(self, unit):
        self.unit = unit
        self.r0 = self.RADIUS * unit

    def _surface(self, azimuth):
        def surface(x, out):
            r = self.r0 + out
            a = math.radians(azimuth) + x / r
            return r * np.sin(a), -r * np.cos(a)

        return surface

    def lower(self):
        return [self._surface(22.5 + 45 * k) for k in range(8)]

    def upper(self):
        return [self._surface(45 * k) for k in range(8)]

    def cauliculi(self):
        return [_azimuth_dir(22.5 + 45 * k) * (self.r0 + 0.052 * self.unit) for k in range(8)]

    def scrolls(self):
        u, start = self.unit, self.r0 + 0.068 * self.unit
        for k in range(4):
            face = _azimuth_dir(90 * k)
            for sign in (-1, 1):
                corner, inward = _azimuth_dir(90 * k + 45 * sign), _azimuth_dir(90 * k - 45 * sign)
                yield "volute", _Bracket(_azimuth_dir(90 * k + 25 * sign) * start, corner * 0.905 * u + inward * 0.046 * u, face)
                yield "helix", _Bracket(_azimuth_dir(90 * k + 20 * sign) * start, _azimuth_dir(90 * k + 2.2 * sign) * 0.590 * u, face)

    def bell(self, mb, profile, mat):
        mb.lathe([(self.r0 + out, z) for out, z in profile], mat, segments=32)

    def abacus(self, inset):
        u = self.unit
        reach, cut, middle = 0.96 * u / math.sqrt(2), 0.030 * u, 0.605 * u - inset
        xe, ye = reach - cut - inset * 0.55, reach + cut - inset
        sag = ye - middle
        r = (xe**2 + sag**2) / (2 * sag)
        points = []
        for k in range(4):
            face, right = _azimuth_dir(90 * k), _azimuth_dir(90 * k + 90)
            points += [face * (middle + r - math.sqrt(r**2 - x**2)) + right * x for x in np.linspace(-xe, xe, 13)]
        return points, True

    def fleurons(self):
        return [(_azimuth_dir(90 * k) * 0.600 * self.unit, _azimuth_dir(90 * k)) for k in range(4)]


class _FlatPlan:
    """Pilaster capital: one front between two folded corners, and two returns that die into the wall."""

    FOLD = 0.05
    REACH = 0.200
    LEAF_X = 0.245

    def __init__(self, unit, depth):
        self.unit, self.depth, self.half, self.fold = unit, depth, 0.485 * unit, min(self.FOLD * unit, 0.5 * depth)
        self.has_returns = depth > 0.12 * unit

    def _front(self, x0):
        return lambda x, out: (x0 + x, np.zeros_like(x) - self.depth - out)

    def _corner(self, sign):
        def surface(x, out):
            radius, run = self.fold + out, x * sign
            limit = radius * math.pi / 4
            angle = np.clip(run, -limit, limit) / radius + math.pi / 4
            px = self.half - self.fold + radius * np.sin(angle) + np.minimum(run + limit, 0)
            py = -(self.depth - self.fold) - radius * np.cos(angle) + np.maximum(run - limit, 0)
            return px * sign, np.minimum(py, 0)

        return surface

    def _side(self, sign):
        along = self.LEAF_X * self.unit
        return lambda x, out: (sign * (self.half + out), np.minimum(-self.depth + along + x * sign, 0))

    def lower(self):
        fronts = [self._front(sign * self.LEAF_X * self.unit) for sign in (-1, 1)]
        return fronts + ([self._side(sign) for sign in (-1, 1)] if self.has_returns else [])

    def upper(self):
        return [self._corner(-1), self._front(0.0), self._corner(1)]

    def cauliculi(self):
        return [np.array([sign * self.LEAF_X * self.unit, -self.depth - 0.052 * self.unit]) for sign in (-1, 1)]

    def scrolls(self, returns=(-1, 1)):
        u, d, start = self.unit, self.depth, 0.068 * self.unit
        for sign in (-1, 1):
            tip = np.array([sign * (self.half + self.REACH * u), -d - self.REACH * u])
            yield "volute", _Bracket((sign * 0.27 * u, -d - start), tip + np.array([-sign, -1]) * 0.032 * u, (0, -1))
            yield "helix", _Bracket((sign * 0.22 * u, -d - start), (sign * 0.022 * u, -d - 0.190 * u), (0, -1))
            if self.has_returns and sign in returns:
                yield "volute", _Bracket((sign * (self.half + start), 0.10 * u), tip + np.array([sign, 1]) * 0.032 * u, (sign, 0))

    def corner_outline(self, out):
        """Plan of the bell from the wall round the right corner to the front."""
        radius = self.fold + out
        arc = [(math.sin(a), math.cos(a)) for a in np.linspace(math.pi / 2, 0, 5)]
        return [(self.half + out, 0.0)] + [(self.half - self.fold + radius * s, self.fold - self.depth - radius * c) for s, c in arc]

    def bell(self, mb, profile, mat):
        rows = []
        for out, z in profile:
            right = self.corner_outline(out)
            rows.append([(-x, y, z) for x, y in right] + [(x, y, z) for x, y in right[::-1]])
        mb.grid(rows, _run_length(rows[len(rows) // 2]), _run_length(profile), mat)

    def abacus_sides(self, inset):
        u, d = self.unit, self.depth
        cut, tip, middle = 0.030 * u, 0.240 * u - inset, 0.190 * u - inset
        xe, ye = self.half + tip - cut, d + tip + cut
        front = [(x, -(d + middle + (ye - d - middle) * (x / xe) ** 2)) for x in np.linspace(-xe, xe, 17)]
        ys = np.linspace(2 * cut - ye, 0, 7)
        side = [(self.half + middle + (tip + cut - middle) * (y / ys[0]) ** 2, y) for y in ys]
        return [(-x, y) for x, y in side[::-1]], front, side

    def abacus(self, inset):
        left, front, side = self.abacus_sides(inset)
        return left + front + side, False

    def fleurons(self):
        return [(np.array([0.0, -self.depth - 0.200 * self.unit]), np.array([0.0, -1.0]))]


class _CornerPlan:
    """Capital of a corner pilaster: a front face and a second full face on the right return, which share one corner."""

    def __init__(self, unit, depth, embed):
        self.unit, self.front, self.side = unit, _FlatPlan(unit, depth), _FlatPlan(unit, embed)
        self.shift = np.array([self.front.half - embed, self.side.half - depth])

    def _turn(self, x, y):
        return self.shift[0] - y, self.shift[1] + x

    def _turned_surface(self, surface):
        return lambda x, out: self._turn(*surface(x, out))

    def _turned_bracket(self, bracket):
        end = bracket.a + bracket.d * bracket.length
        return _Bracket(self._turn(*bracket.a), self._turn(*end), (-bracket.w[1], bracket.w[0]))

    def lower(self):
        near, far = self.front.lower(), self.side.lower()
        return near[:3] + [self._turned_surface(s) for s in (far[0], far[1], far[3])]

    def upper(self):
        return self.front.upper() + [self._turned_surface(s) for s in self.side.upper()[1:]]

    def cauliculi(self):
        return self.front.cauliculi() + [np.array(self._turn(*c)) for c in self.side.cauliculi()]

    def scrolls(self):
        yield from self.front.scrolls(returns=(-1,))
        for kind, bracket in self.side.scrolls(returns=(1,)):
            yield kind, self._turned_bracket(bracket)

    def bell(self, mb, profile, mat):
        rows = []
        for out, z in profile:
            near, far = self.front.corner_outline(out), self.side.corner_outline(out)
            plan = [(-x, y) for x, y in near] + near[:0:-1] + [self._turn(*p) for p in far[::-1]]
            rows.append([(x, y, z) for x, y in plan])
        mb.grid(rows, _run_length(rows[len(rows) // 2]), _run_length(profile), mat)

    def abacus(self, inset):
        left, front, _ = self.front.abacus_sides(inset)
        _, second, side = self.side.abacus_sides(inset)
        return left + front + [self._turn(*p) for p in second + side], False

    def fleurons(self):
        (centre, _), = self.side.fleurons()
        return self.front.fleurons() + [(np.array(self._turn(*centre)), np.array([1.0, 0.0]))]


ABACUS_PROFILE = (
    [(0.075, 0.0), (0.075, 0.10), (0.069, 0.30), (0.050, 0.48), (0.022, 0.58), (0.022, 0.66), (0.030, 0.66)]
    + [(0.014, 0.69), (0.004, 0.78), (0.0, 0.90), (0.0, 1.0)]
)


def _abacus(mb, plan, z0, mat):
    u = plan.unit
    h = (CAPITAL_H - ABACUS_Z) * u
    rings = []
    for inset, level in ABACUS_PROFILE:
        points, closed = plan.abacus(inset * u)
        ring = [(p[0], p[1], z0 + ABACUS_Z * u + level * h) for p in points]
        rings.append(ring + ring[:1] if closed else ring)
    vs = _run_length([(inset * u, level * h) for inset, level in ABACUS_PROFILE])
    mb.grid(rings, _run_length(rings[-1]), vs, mat)
    for ring, flip in ((rings[0], True), (rings[-1], False)):
        mb.polygon(ring[:-1] if closed else ring, mat, x_dir=(1, 0, 0), flip=flip)


def _fleuron(mb, centre, outward, z, radius, mat):
    """Six-petalled flower on the abacus, facing outward."""
    right = np.array([-outward[1], outward[0]])
    angles = np.linspace(0, 2 * math.pi, 25)
    notch, crease = (1.0, 0.2, 0.0, 0.2), (1.0, 0.0, 0.35, 0.0)
    points, us, vs = [], [], []
    for r, w in [(0.96, -1.0), (1.0, 0.20), (0.70, 0.40), (0.34, 0.12), (0.24, 0.50), (0.0, 0.62)]:
        row = []
        for k, a in enumerate(angles):
            petal = r * (1 - 0.26 * notch[k % 4] * (r > 0.5)) * radius
            p = centre + right * petal * math.cos(a) + outward * (w - 0.28 * crease[k % 4] * (0.5 < r <= 1.0) * (w > 0)) * radius
            row.append((p[0], p[1], z + petal * math.sin(a)))
        spread = 1.6 if w < 0 else 1.0
        points.append(row)
        us.append(centre[0] + spread * r * radius * np.cos(angles))
        vs.append(spread * r * radius * np.sin(angles))
    mb.grid(points, np.array(us), np.array(vs), mat)


def _cauliculus(mb, centre, z0, unit, mat):
    profile = [(0.0, 0.24), (0.026, 0.30), (0.030, 0.44), (0.040, 0.500), (0.050, 0.508), (0.052, 0.524), (0.042, 0.536), (0.048, 0.560), (0.028, 0.575)]
    mb.lathe([(r * unit, z0 + z * unit) for r, z in profile], mat, segments=9, centre=tuple(centre))


def _tier_leaf(mb, leaf, surface, half_width, rise, stand_off, z0, unit, mat, index):
    s, out, z = _curl(CURL_TIER, rise * unit)
    spine = (s, out + (_bell_out(z / unit) + stand_off) * unit, z)
    _add_leaf(mb, leaf, surface, half_width * unit, spine, z0, 0.022 * unit, 0.015 * unit, 0.024 * unit, 0.52, mat, index)


def _calyx_leaf(mb, leaf, bracket, curl, rise, half_width, z0, unit, mat, index):
    s, out, z = _curl(curl, rise * unit)
    spine = (s, out + 0.006 * unit, z)
    _add_leaf(mb, leaf, bracket.surface, half_width * unit, spine, z0, 0.013 * unit, 0.030 * unit, 0.014 * unit, 0.45, mat, index)


def _capital(mb, plan, z0, mat, style=DEFAULT_STYLE):
    if style.single_tier:
        _single_tier_capital(mb, plan, z0, mat, style)
        return
    u, (lower, upper, calyx) = plan.unit, LIGHT_LEAVES if style.light else LEAVES
    z_stem = z0 + 0.545 * u
    plan.bell(mb, [(out * u, z0 + z * u) for out, z in BELL + [(0.100, ABACUS_Z)]], mat)
    for index, surface in enumerate(plan.lower()):
        _tier_leaf(mb, lower, surface, 0.158, 0.345, 0.034, z0, u, mat, index)
    for index, surface in enumerate(plan.upper()):
        _tier_leaf(mb, upper, surface, 0.150, 0.635, 0.014, z0, u, mat, index + 20)
    for centre in plan.cauliculi():
        _cauliculus(mb, centre, z0, u, mat)
    for index, (kind, bracket) in enumerate(plan.scrolls()):
        if kind == "volute":
            _scroll(mb, bracket, z_stem - 0.03 * u, z0 + 0.966 * u, 0.092 * u, 0.036 * u, u, mat)
            _calyx_leaf(mb, calyx, bracket, CURL_VOLUTE, 0.272, 0.108, z_stem, u, mat, index + 40)
        else:
            _scroll(mb, bracket, z_stem - 0.03 * u, z0 + 0.945 * u, 0.066 * u, 0.026 * u, u, mat)
            _calyx_leaf(mb, calyx, bracket, CURL_HELIX, 0.235, 0.060, z_stem, u, mat, index + 40)
    _abacus(mb, plan, z0, mat)
    for centre, outward in plan.fleurons():
        _fleuron(mb, centre, outward, z0 + 1.024 * u, 0.090 * u, mat)


def _single_tier_capital(mb, plan, z0, mat, style):
    """Reused capitals of the aedicule at 292.5: one low row of leaves, a tall leaf below each volute, a bare bell with rosettes."""
    u, (lower, upper, _) = plan.unit, LIGHT_LEAVES if style.light else LEAVES
    plan.bell(mb, [(out * u, z0 + z * u) for out, z in BELL + [(0.100, ABACUS_Z)]], mat)
    for index, surface in enumerate(plan.lower()):
        _tier_leaf(mb, lower, surface, 0.158, 0.370, 0.030, z0, u, mat, index)
    for index, surface in enumerate(plan.upper()[1::2]):
        _tier_leaf(mb, upper, surface, 0.130, 0.790, 0.012, z0, u, mat, index + 20)
    for kind, bracket in plan.scrolls():
        if kind == "volute":
            _scroll(mb, bracket, z0 + 0.36 * u, z0 + 0.966 * u, 0.092 * u, 0.036 * u, u, mat)
    for azimuth in [90 * k + side for k in range(4) for side in (-12, 12)]:
        outward = _azimuth_dir(azimuth)
        _fleuron(mb, outward * (plan.r0 + _bell_out(0.62) * u), outward, z0 + 0.62 * u, 0.055 * u, mat)
    _abacus(mb, plan, z0, mat)
    for centre, outward in plan.fleurons():
        _fleuron(mb, centre, outward, z0 + 1.024 * u, 0.090 * u, mat)


def _torus(r, z0, z1, segments):
    """Half-round moulding whose widest point lies at r."""
    half = (z1 - z0) / 2
    angles = np.linspace(-math.pi / 2, math.pi / 2, segments + 1)
    return [(r - half + half * math.cos(a), z0 + half + half * math.sin(a)) for a in angles]


def _attic_rings(unit, shift):
    """Attic base above the plinth as (distance, height); shift moves the rings from the axis to a wall face."""
    rings = [(0.560, 0.160)] + _torus(0.668, 0.160, 0.282, 8) + [(0.600, 0.282), (0.600, 0.300)]
    rings += [(0.600 - 0.062 * math.sin(math.pi * k / 7) ** 0.8 - 0.030 * k / 7, 0.300 + 0.080 * k / 7) for k in range(1, 7)]
    rings += [(0.570, 0.380), (0.578, 0.380), (0.578, 0.396)] + _torus(0.600, 0.396, 0.474, 6)
    rings += [(0.556, 0.474), (0.556, BASE_H), (0.500, BASE_H)]
    return [((r + shift) * unit, z * unit) for r, z in rings]


def _composite_rings(style, unit, shift):
    """Base with two scotiae and a double astragal between two tori (Desgodetz, pl. XIV)."""
    low, rise = style.plinth_h, style.base_h - style.plinth_h

    def level(share):
        return low + rise * share

    def scotia(z0, z1, r0, throat, r1):
        ts = np.linspace(0, 1, 7)
        return [(r0 + (r1 - r0) * t - (min(r0, r1) - throat) * math.sin(math.pi * t) ** 0.7, level(z0 + (z1 - z0) * t)) for t in ts]

    rings = [(0.580, low), *_torus(0.681, low, level(0.261), 10), (0.635, level(0.261)), (0.635, level(0.303))]
    rings += scotia(0.303, 0.442, 0.615, 0.552, 0.580) + [(0.587, level(0.442)), (0.587, level(0.470))]
    rings += _torus(0.602, level(0.470), level(0.528), 4) + _torus(0.602, level(0.528), level(0.586), 4)
    rings += [(0.587, level(0.586)), (0.587, level(0.612))] + scotia(0.612, 0.722, 0.572, 0.532, 0.548)
    rings += [(0.556, level(0.722)), (0.556, level(0.770)), *_torus(0.592, level(0.770), style.base_h, 7)]
    rings += [(0.553, style.base_h), (0.500, style.base_h)]
    return [((r + shift) * unit, z * unit) for r, z in rings]


def _base_rings(style, unit, shift):
    return _composite_rings(style, unit, shift) if style.double_scotia else _attic_rings(unit, shift)


def _shaft_radius(t):
    """Entasis as a share of the lower radius: nearly straight in the lower third, 0.87 at the neck."""
    return 1 - (1 - UPPER_RATIO) * (0.10 * t + 0.90 * t**1.9)


def _shaft_silhouette(height, unit, stations, base_h=BASE_H):
    """(radius, z) of the bare shaft in three pieces: foot, body with entasis, neck."""
    r, z0, z1 = unit / 2, base_h * unit, height - CAPITAL_H * unit
    low, high = z0 + 0.125 * unit, z1 - 0.200 * unit
    foot = [(1.105 * r, z0), (1.105 * r, z0 + 0.028 * unit)]
    foot += [(r * (1.095 - 0.095 * math.sin(a)), low - 0.092 * unit * math.cos(a)) for a in np.linspace(0, math.pi / 2, 6)]
    body = [(r * _shaft_radius(t), low + (high - low) * t) for t in np.linspace(0, 1, stations + 1)[1:]]
    neck = cavetto(body[-1], (UPPER_RATIO * r * 1.075, high + 0.090 * unit), 5)
    return foot, body, neck


def _astragal(height, unit):
    r, z1 = UPPER_RATIO * unit / 2, height - CAPITAL_H * unit
    start = z1 - 0.110 * unit
    return [(1.075 * r, start), (1.075 * r, start + 0.026 * unit)] + _torus(1.145 * r, start + 0.026 * unit, z1, 6) + [(0.90 * r, z1)]


def _plain_shaft(mb, height, unit, mat, style):
    foot, body, neck = _shaft_silhouette(height, unit, 5, style.base_h)
    mb.lathe(foot + body + neck + _astragal(height, unit)[1:], mat, segments=64)


def _flute_rows(low, high, half, cable_top):
    """(z, width share, depth table) along one flute with round ends, up to cable_top filled by a rod."""
    arch = [(half * (1 - math.cos(a)), math.sin(a)) for a in np.radians([15, 30, 45, 60, 75, 90])]
    first = CABLE if cable_top else GROOVE
    rows = [(low, arch[0][1], FLAT)] + [(low + dz, w, first) for dz, w in arch]
    if cable_top:
        rows += [(cable_top - 0.4 * half, 1.0, CABLE), (cable_top, 1.0, CABLE_END), (cable_top + 0.08 * half, 1.0, GROOVE)]
    rows += [(z, 1.0, GROOVE) for z in np.linspace(cable_top or low, high, 8)[1:-1]]
    return rows + [(high - dz, w, GROOVE) for dz, w in reversed(arch)] + [(high, arch[0][1], FLAT)]


def _cable_top(style, foot, neck, mat):
    if mat in UNCABLED_SHAFTS:
        return None
    return style.cable_top or foot[0][1] + (neck[-1][1] - foot[0][1]) / 3


def _shaft_rows(foot, body, neck, half, unit, cable_top):
    low, high = foot[-1][1], body[-1][1]
    flutes = _flute_rows(low + 0.02 * unit, high - 0.02 * unit, half, cable_top)
    return [(z, 1.0, FLAT) for _, z in foot] + flutes + [(z, 1.0, FLAT) for _, z in body[-1:] + neck]


def _whole_repeats(length, mat):
    size = kit.SIZE_M.get(mat, 1.0)
    return max(round(length / size), 1) * size


def _drums(mb, points, us, vs, levels, mat, style):
    """Shaft surface; with a cable_top the drum below it is a separate block with its own piece of marble."""
    if not style.cable_top:
        mb.grid(points, us, vs, mat)
        return
    joint = int(np.argmin(np.abs(np.asarray(levels) - style.cable_top)))
    us, vs = np.asarray(us, float), np.asarray(vs, float)
    mb.grid(points[: joint + 1], us + 0.37, vs[: joint + 1] + 0.61, mat)
    mb.grid(points[joint:], us, vs[joint:], mat)


def _fluted_shaft(mb, height, unit, mat, flutes, style):
    foot, body, neck = _shaft_silhouette(height, unit, 12, style.base_h)
    radii, levels = zip(*(foot + body + neck))
    pitch, share = 2 * math.pi / flutes, 0.40
    rows = _shaft_rows(foot, body, neck, share * pitch * unit / 2, unit, _cable_top(style, foot, neck, mat))
    centres = (np.arange(flutes) + 0.5) * pitch
    points = []
    for z, width, table in rows:
        r = float(np.interp(z, levels, radii))
        offsets, depths = share * width * FLUTE_X, table * width * share
        if style.beaded:
            offsets = np.concatenate([offsets, BEAD_ANGLES])
            depths = np.concatenate([depths, -BEAD_RISE * (table is not FLAT)])
        angles = (centres[:, None] + pitch * offsets).ravel()
        radius = np.tile(r - depths * pitch * r, flutes)
        ring = np.stack([radius * np.sin(angles), -radius * np.cos(angles), np.full(len(angles), z)], axis=1)
        points.append(np.concatenate([ring, ring[:1]]))
    us = _run_length(points[len(points) // 2])
    zs = [z for z, _, _ in rows]
    _drums(mb, points, us * _whole_repeats(us[-1], mat) / us[-1], zs, zs, mat, style)
    mb.lathe(_astragal(height, unit), mat, segments=3 * flutes)


def _pilaster_strip(low, high, centres, half, width, table):
    """(along, inward) samples from low to high across the flutes at centres."""
    samples = [(low, 0.0)]
    for centre in centres:
        samples += [(centre + half * width * x, half * width * depth) for x, depth in zip(FLUTE_X, table)]
    return samples + [(high, 0.0)]


def _pilaster_rows(height, unit, mat, half, style):
    """(outward offset, z, width share, depth table) for every ring of a pilaster shaft. half is None without flutes."""
    foot, body, neck = _shaft_silhouette(height, unit, 1, style.base_h)
    upper = UPPER_RATIO * unit / 2
    offsets = [(r - unit / 2, z) for r, z in foot] + [(0.0 if style.straight else r - upper, z) for r, z in body] + [(r - upper, z) for r, z in neck]
    outs, levels = zip(*offsets)
    if half is None:
        rows = [(out, z, 1.0, FLAT) for out, z in offsets]
    else:
        shaft = _shaft_rows(foot, body, neck, half, unit, _cable_top(style, foot, neck, mat))
        rows = [(float(np.interp(z, levels, outs)), z, w, table) for z, w, table in shaft]
    return rows + [(r - upper, z, 1.0, FLAT) for r, z in _astragal(height, unit)[1:]]


def _flute_layout(unit, flutes):
    """Half width of a flute and the flute centres on a face of width unit."""
    if not flutes:
        return None, None, np.array([])
    flute = unit / (1.25 * flutes + 0.55)
    return flute / 2, 1.25 * flute, (np.arange(flutes) - (flutes - 1) / 2) * 1.25 * flute


def _pilaster_shaft(mb, height, unit, depth, mat, flutes, style):
    half, pitch, fronts = _flute_layout(unit, flutes)
    side_count = max(int((depth - 1.10 * half) / pitch), 0) if flutes else 0
    sides = -depth / 2 + (np.arange(side_count) - (side_count - 1) / 2) * (pitch or 0)
    rows = _pilaster_rows(height, unit, mat, half, style)
    points = []
    for out, z, width, table in rows:
        x_edge, y_edge = unit / 2 + out, -depth - out
        side = _pilaster_strip(y_edge, 0.0, sides, half, width, table)
        front = _pilaster_strip(-x_edge, x_edge, fronts, half, width, table)
        left = [(inward - x_edge, y, z) for y, inward in reversed(side)]
        right = [(x_edge - inward, y, z) for y, inward in side]
        points.append(left + [(x, y_edge + inward, z) for x, inward in front] + right)
    _drums(mb, points, _run_length(points[len(points) // 2]), *_heights(rows), mat, style)


def _heights(rows):
    return _run_length([(out, z) for out, z, _, _ in rows]), [z for _, z, _, _ in rows]


def _corner_shaft(mb, height, unit, depth, embed, mat, flutes, style):
    half, _, centres = _flute_layout(unit, flutes)
    rows = _pilaster_rows(height, unit, mat, half, style)
    points = []
    for out, z, width, table in rows:
        x_edge, y_edge, far = unit / 2 + out, -depth - out, unit - depth + out
        front = _pilaster_strip(-x_edge, x_edge, centres, half or 0, width, table)
        side = _pilaster_strip(y_edge, far, centres + unit / 2 - depth, half or 0, width, table)
        ring = [(-x_edge, 0.0, z)] + [(x, y_edge + inward, z) for x, inward in front]
        points.append(ring + [(x_edge - inward, y, z) for y, inward in side] + [(unit / 2 - embed, far, z)])
    _drums(mb, points, _run_length(points[len(points) // 2]), *_heights(rows), mat, style)


def _pilaster_base(mb, unit, depth, mat, style):
    half, proud = unit / 2, 0.175 * unit
    mb.box(-half - proud, half + proud, -depth - proud, 0, 0, style.plinth_h * unit, mat, skip="Y")
    mb.sweep(_base_rings(style, unit, -0.5), [(-half, 0, 0), (-half, -depth, 0), (half, -depth, 0), (half, 0, 0)], mat)


def _corner_base(mb, unit, depth, embed, mat, style):
    half, proud, plinth = unit / 2, 0.175 * unit, style.plinth_h * unit
    path = [(-half, 0, 0), (-half, -depth, 0), (half, -depth, 0), (half, unit - depth, 0), (half - embed, unit - depth, 0)]
    mb.sweep([(proud, 0), (proud, plinth), (0, plinth)], path, mat)
    mb.sweep(_base_rings(style, unit, -0.5), path, mat)


def _drop_wall_faces(mb, embedded=lambda x, y: (x, min(y, 0.0), y >= -1e-4)):
    """Flatten everything behind the wall onto it and remove the faces that end up there. embedded(x, y) -> x, y, on the wall."""
    placed = [embedded(x, y) for x, y, _ in mb.verts]
    mb.verts = [(x, y, z) for (x, y, _), (_, _, z) in zip(placed, mb.verts)]
    faces, uvs, slots, cursor = [], [], [], 0
    for face, slot in zip(mb.faces, mb.face_slots):
        if not all(placed[i][2] for i in face):
            faces.append(face)
            slots.append(slot)
            uvs.extend(mb.uvs[cursor : cursor + len(face)])
        cursor += len(face)
    mb.faces, mb.uvs, mb.face_slots = faces, uvs, slots


def _mesh_name(kind, *parts, style):
    sizes = [f"{part:.2f}" if isinstance(part, float) else str(part) for part in parts]
    return "_".join([kind, *sizes] + ([style.name] if style.name else []))


def _column_base(mb, unit, mat, style):
    plinth = max(0.675, 0.684 * style.double_scotia) * unit
    mb.box(-plinth, plinth, -plinth, plinth, 0, style.plinth_h * unit, mat)
    mb.lathe(_base_rings(style, unit, 0.0), mat, segments=40 if style.light else 72 if style.double_scotia else 56)


def _column_shaft(mb, height, unit, mat, flutes, style):
    if flutes:
        _fluted_shaft(mb, height, unit, mat, flutes, style)
    else:
        _plain_shaft(mb, height, unit, mat, style)


def column_mesh(height, lower_d, shaft, trim, flutes=0, style=DEFAULT_STYLE):
    """Corinthian column. With flutes, marble shafts other than marble_weathered carry cables in the lower third."""

    def build(name):
        mb = kit.MeshBuilder(name)
        _column_base(mb, lower_d, trim, style)
        _column_shaft(mb, height, lower_d, shaft, flutes, style)
        _capital(mb, _RoundPlan(lower_d), height - CAPITAL_H * lower_d, trim, style)
        return mb.to_mesh(SMOOTH_ANGLE)

    return _cached(_mesh_name("column", float(height), float(lower_d), shaft, trim, flutes, style=style), build)


def column_shaft_mesh(height, lower_d, shaft, flutes=0, style=DEFAULT_STYLE):
    """Shaft alone, at its place in a column of this height."""

    def build(name):
        mb = kit.MeshBuilder(name)
        _column_shaft(mb, height, lower_d, shaft, flutes, style)
        return mb.to_mesh(SMOOTH_ANGLE)

    return _cached(_mesh_name("column_shaft", float(height), float(lower_d), shaft, flutes, style=style), build)


def column_trim_mesh(height, lower_d, trim, style=DEFAULT_STYLE):
    """Base and capital alone, so that columns of different stones share them."""

    def build(name):
        mb = kit.MeshBuilder(name)
        _column_base(mb, lower_d, trim, style)
        _capital(mb, _RoundPlan(lower_d), height - CAPITAL_H * lower_d, trim, style)
        return mb.to_mesh(SMOOTH_ANGLE)

    return _cached(_mesh_name("column_trim", float(height), float(lower_d), trim, style=style), build)


def pilaster_mesh(height, width, depth, shaft, trim, flutes=7, style=DEFAULT_STYLE):
    """Corinthian pilaster that projects depth from the wall; base and capital project about 0.2 width further."""

    def build(name):
        mb = kit.MeshBuilder(name)
        _pilaster_base(mb, width, depth, trim, style)
        _pilaster_shaft(mb, height, width, depth, shaft, flutes, style)
        _capital(mb, _FlatPlan(width, depth), height - CAPITAL_H * width, trim, style)
        _drop_wall_faces(mb)
        return mb.to_mesh(SMOOTH_ANGLE)

    return _cached(_mesh_name("pilaster", float(height), float(width), float(depth), shaft, trim, flutes, style=style), build)


def corner_pilaster_mesh(height, width, depth, embed, shaft, trim, flutes, style, lean=0.0, mirror=False):
    """Pilaster at the corner of an opening with two full faces.

    Origin: the outer corner of the shaft. The front looks to -Y and runs to -X, depth in front of its wall. The second face
    looks to +X and runs to +Y; its wall lies embed behind it. lean turns the second face outward, in degrees. mirror swaps left and right.
    """

    def embedded(x, y):
        behind_front, behind_side = y, width / 2 - embed - x
        if min(behind_front, behind_side) < -1e-4:
            return x, y, False
        return (x, 0.0, True) if behind_front < behind_side else (width / 2 - embed, y, True)

    def build(name):
        mb = kit.MeshBuilder(name)
        _corner_base(mb, width, depth, embed, trim, style)
        _corner_shaft(mb, height, width, depth, embed, shaft, flutes, style)
        _capital(mb, _CornerPlan(width, depth, embed), height - CAPITAL_H * width, trim, style)
        _drop_wall_faces(mb, embedded)
        slope = math.tan(math.radians(lean))
        mb.verts = [(x - width / 2 + slope * max(y + depth, 0.0), y + depth, z) for x, y, z in mb.verts]
        mesh = mb.to_mesh(SMOOTH_ANGLE)
        if mirror:
            mesh.transform(Matrix.Scale(-1, 4, (1, 0, 0)))
            mesh.flip_normals()
        return mesh

    side = "left" if mirror else "right"
    return _cached(_mesh_name("pilaster_corner", float(height), float(width), shaft, trim, flutes, float(lean), side, style=style), build)


def folded_pilaster_mesh(height, width, depth, shaft, trim, flutes, style):
    """Pilaster folded into an inner corner: one half on each wall.

    Origin: the corner. One wall runs along +X and looks to -Y, the other runs along -Y and looks to +X.
    """

    def build(name):
        source = pilaster_mesh(height, width, depth, shaft, trim, flutes, style)
        half = bmesh.new()
        half.from_mesh(source)
        bmesh.ops.translate(half, vec=(depth, 0, 0), verts=half.verts)
        geometry = [*half.verts, *half.edges, *half.faces]
        bmesh.ops.bisect_plane(half, geom=geometry, plane_co=(0, 0, 0), plane_no=(1, 1, 0), clear_inner=True)
        copy = bmesh.ops.duplicate(half, geom=[*half.verts, *half.edges, *half.faces])["geom"]
        verts, faces = ([g for g in copy if isinstance(g, kind)] for kind in (bmesh.types.BMVert, bmesh.types.BMFace))
        bmesh.ops.transform(half, matrix=Matrix(((0, -1, 0, 0), (-1, 0, 0, 0), (0, 0, 1, 0), (0, 0, 0, 1))), verts=verts)
        bmesh.ops.reverse_faces(half, faces=faces)
        bmesh.ops.remove_doubles(half, verts=half.verts, dist=1e-4)
        mesh = bpy.data.meshes.new(name)
        half.to_mesh(mesh)
        half.free()
        for material in source.materials:
            mesh.materials.append(material)
        mesh.set_sharp_from_angle(angle=math.radians(SMOOTH_ANGLE))
        return mesh

    return _cached(_mesh_name("pilaster_folded", float(height), float(width), shaft, trim, flutes, style=style), build)


class _Console:
    """Side view of a modillion as (distance from the wall, height): a large scroll at the wall, a small one in front."""

    def __init__(self, height, projection):
        h, p = height, projection
        self.top = 0.80 * h
        self.back_r, self.front_r = min(0.36 * h, 0.28 * p), min(0.21 * h, 0.17 * p)
        self.back, self.front = (self.back_r, self.back_r), (p - 0.13 * h - self.front_r, self.top - self.front_r)
        start, end = (self.back[0], 0.0), (self.front[0], self.top - 2 * self.front_r)
        reach = 0.45 * (end[0] - start[0])
        self.belly = _bezier(start, (start[0] + reach, 0.0), (end[0] - reach, end[1]), end, 9)

    def underside(self):
        back = kit.arc_points(*self.back, self.back_r, -180, -90, 5)
        front = kit.arc_points(*self.front, self.front_r, -90, 90, 9)
        return np.array(back + [tuple(p) for p in self.belly[1:]] + front[1:])


def _underside_normals(path):
    tangent = np.gradient(path, axis=0)
    tangent /= np.linalg.norm(tangent, axis=1)[:, None]
    return np.stack([tangent[:, 1], -tangent[:, 0]], axis=1)


def _console_body(mb, console, half, h, mat):
    path = console.underside()
    normals = _underside_normals(path)
    section = [(-1.0, 0.0), (-0.80, 0.0), (-0.72, 0.05), (0.72, 0.05), (0.80, 0.0), (1.0, 0.0)]
    points = [[(x * half, -(p - n * inset * h)[0], (p - n * inset * h)[1]) for x, inset in section] for p, n in zip(path, normals)]
    mb.grid(points, [x * half for x, _ in section], _run_length(path), mat)
    outline = [tuple(p) for p in path] + [(0.0, console.top)]
    for sign in (-1, 1):
        mb.polygon([(sign * half, -q, z) for q, z in outline], mat, x_dir=(0, 1, 0), flip=sign > 0)
        for centre, radius, turn in ((console.back, console.back_r, 1), (console.front, console.front_r, -1)):
            _side_scroll(mb, centre, radius, sign * half, sign, turn, h, mat)


def _side_scroll(mb, centre, radius, x, sign, turn, h, mat):
    """Raised spiral and eye on the cheek of a modillion."""
    angles = np.linspace(0, 2.4 * math.pi, 16) * turn - math.pi / 2
    radii = np.linspace(0.84, 0.36, 16) * radius
    rows = []
    for k, (a, r) in enumerate(zip(angles, radii)):
        ridge = 0.045 * h if 0 < k < len(angles) - 1 else -0.002
        ring = [(r + 0.15 * radius, -0.002), (r, ridge), (r - 0.15 * radius, -0.002)]
        rows.append([(x + sign * rise, -(centre[0] + d * math.cos(a)), centre[1] + d * math.sin(a)) for d, rise in ring])
    mb.grid(rows, [0, 0.16 * radius, 0.32 * radius], _run_length([row[1] for row in rows]), mat, flip=sign * turn < 0)
    circle = np.linspace(0, 2 * math.pi, 9)
    eye = [[(x + sign * rise, -(centre[0] + d * math.cos(a)), centre[1] + d * math.sin(a)) for a in circle] for d, rise in ((0.22 * radius, -0.002), (0.0, 0.07 * h))]
    mb.grid(eye, circle * 0.22 * radius, [0, 0.25 * radius], mat, flip=sign > 0)


def _console_leaf(mb, console, half, h, mat):
    lift = np.interp(np.arange(len(console.belly)), [0, 2], [-0.07, 0.02])[:, None]
    belly = console.belly + _underside_normals(console.belly) * lift * h
    _, curl_out, curl_z = _integrate(0.42 * h, [(0, 88), (0.45, 118), (1.0, 205)], 14)
    path = np.concatenate([belly, belly[-1] + np.stack([curl_out, curl_z], axis=1)[1:]])
    spine = (_run_length(path), path[:, 0], path[:, 1])
    _add_leaf(mb, LEAF_CALYX, lambda x, out: (x, -out), 0.70 * half, spine, 0.0, 0.035 * h, -0.05 * h, 0.05 * h, 0.0, mat, 3)


def rosette_mesh(radius, mat):
    """Flower for a coffer, centred on the origin and looking down."""

    def build(name):
        mb = kit.MeshBuilder(name)
        _fleuron(mb, np.array([0.0, 0.0]), np.array([0.0, -1.0]), 0.0, radius, mat)
        mesh = mb.to_mesh(SMOOTH_ANGLE)
        mesh.transform(Matrix.Rotation(math.radians(90), 4, "X"))
        return mesh

    return _cached(f"rosette_{radius:.2f}_{mat}", build)


def modillion_mesh(width, height, projection, mat):
    """Scroll bracket with an acanthus leaf below; its flat top is open and must touch a soffit."""

    def build(name):
        mb = kit.MeshBuilder(name)
        w, h, p = width, height, projection
        crown = 0.07 * h
        half, front = w / 2 - crown, p - crown
        console = _Console(h, p)
        profile = [(0, console.top), (0, 0.845 * h)] + cyma_reversa((0, 0.845 * h), (0.85 * crown, 0.955 * h), 6) + [(crown, 0.955 * h), (crown, h)]
        corners = [(-half, 0, 0), (-half, -front, 0), (half, -front, 0), (half, 0, 0)]
        mb.sweep(profile, corners, mat)
        mb.polygon([(x, y, console.top) for x, y, _ in corners], mat, x_dir=(1, 0, 0), flip=True)
        _console_body(mb, console, half - 0.03 * h, h, mat)
        _console_leaf(mb, console, half, h, mat)
        return mb.to_mesh(SMOOTH_ANGLE)

    return _cached(f"modillion_{width:.2f}_{height:.2f}_{projection:.2f}_{mat}", build)


def _quarter(start, end, vertical_first, segments):
    (x0, z0), (x1, z1) = start, end
    points = []
    for k in range(1, segments + 1):
        t = math.pi / 2 * k / segments
        late, early = 1 - math.cos(t), math.sin(t)
        a, b = (late, early) if vertical_first else (early, late)
        points.append((x0 + (x1 - x0) * a, z0 + (z1 - z0) * b))
    return points


def ovolo(start, end, segments=5):
    """Convex quarter round that ends vertical. Every curve leaves out its start point."""
    return _quarter(start, end, False, segments)


def cavetto(start, end, segments=5):
    """Concave quarter hollow that starts vertical."""
    return _quarter(start, end, True, segments)


def _midpoint(start, end):
    return ((start[0] + end[0]) / 2, (start[1] + end[1]) / 2)


def cyma_recta(start, end, segments=8):
    """Convex below, concave above: the crowning sima."""
    middle = _midpoint(start, end)
    return ovolo(start, middle, segments // 2) + cavetto(middle, end, segments // 2)


def cyma_reversa(start, end, segments=8):
    """Concave below, convex above: the bed moulding."""
    middle = _midpoint(start, end)
    return cavetto(start, middle, segments // 2) + ovolo(middle, end, segments // 2)


def architrave_profile(height):
    """Three fasciae with small beads and a crowning moulding. Starts at out = 0, ends at the crown's front edge."""
    h = height
    points = [(0, 0), (0, 0.22 * h)]
    points += ovolo((0.012 * h, 0.22 * h), (0.030 * h, 0.245 * h), 4)
    points += [(0.030 * h, 0.50 * h)]
    points += ovolo((0.042 * h, 0.50 * h), (0.060 * h, 0.525 * h), 4)
    points += [(0.060 * h, 0.80 * h)]
    points += ovolo((0.070 * h, 0.80 * h), (0.092 * h, 0.825 * h), 4)
    points += cyma_reversa((0.092 * h, 0.825 * h), (0.150 * h, 0.935 * h), 8)
    return points + [(0.165 * h, 0.935 * h), (0.165 * h, h)]


def cornice_profile(height, projection):
    """Bed mouldings, flat soffit from 0.32 to 0.84 projection at 0.44 height, corona and cyma. Starts and ends at out = 0."""
    h, p = height, projection
    points = [(0, 0), (0, 0.02 * h)] + cyma_reversa((0, 0.02 * h), (0.10 * p, 0.14 * h), 8)
    points += [(0.13 * p, 0.14 * h), (0.13 * p, 0.27 * h), (0.17 * p, 0.27 * h), (0.17 * p, 0.29 * h)]
    points += ovolo((0.17 * p, 0.29 * h), (0.28 * p, 0.41 * h), 6)
    points += [(0.32 * p, 0.41 * h), (0.32 * p, 0.44 * h), (0.84 * p, 0.44 * h), (0.84 * p, 0.68 * h)]
    points += cavetto((0.84 * p, 0.68 * h), (0.87 * p, 0.71 * h), 4) + [(0.87 * p, 0.73 * h)]
    points += cyma_recta((0.87 * p, 0.73 * h), (0.985 * p, 0.94 * h), 8)
    return points + [(p, 0.94 * h), (p, h), (0, h)]


def base_moulding_profile(height, projection):
    """Plinth moulding for walls and podia, starting at out = projection and ending at out = 0."""
    h, p = height, projection
    points = [(p, 0), (p, 0.52 * h), (0.86 * p, 0.52 * h)]
    points += cyma_reversa((0.86 * p, 0.52 * h), (0.30 * p, 0.86 * h), 8)
    return points + [(0.22 * p, 0.86 * h), (0.22 * p, 0.93 * h)] + cavetto((0.22 * p, 0.93 * h), (0, h), 4)


def portico_entablature_profile():
    """Portico entablature: out from the face plane, up from the underside of the architrave.

    architrave, frieze and cornice share their end points, so they can be swept separately or joined.
    Dentils: boxes on the plane dentil_out, underside at dentil_z. Modillions: back at modillion_out, underside at modillion_z, top touching the soffit.
    """
    z_frieze = dims.Z_PORTICO_FRIEZE - dims.Z_PORTICO_ENTABLATURE[0]
    z_cornice = dims.Z_PORTICO_CORNICE - dims.Z_PORTICO_ENTABLATURE[0]
    z_top = dims.Z_PORTICO_ENTABLATURE[1] - dims.Z_PORTICO_ENTABLATURE[0]
    p = dims.PORTICO_CORNICE_PROJECTION
    z = z_cornice
    cornice = [(0, z), (0, z + 0.015)] + cyma_reversa((0, z + 0.015), (0.070, z + 0.105), 8)
    cornice += [(0.085, z + 0.105), (0.085, z + 0.285), (0.195, z + 0.285), (0.195, z + 0.305)]
    cornice += ovolo((0.195, z + 0.305), (0.270, z + 0.385), 6)
    cornice += [(0.290, z + 0.385), (0.290, z + 0.670), (0.945, z + 0.670), (0.945, z + 0.835)]
    cornice += cavetto((0.945, z + 0.835), (0.975, z + 0.865), 4) + [(0.975, z + 0.880)]
    cornice += cyma_recta((0.975, z + 0.880), (p - 0.015, z + 1.015), 8) + [(p, z + 1.015), (p, z_top), (0, z_top)]
    return dict(
        architrave=architrave_profile(z_frieze) + [(0, z_frieze)],
        frieze=[(0, z_frieze), (0, z_cornice)],
        cornice=cornice,
        dentil_z=z + 0.115,
        dentil_out=0.085,
        dentil_height=0.170,
        dentil_projection=0.095,
        dentil_width=0.115,
        dentil_spacing=0.185,
        modillion_z=z + 0.390,
        modillion_out=0.290,
        modillion_height=0.280,
        modillion_projection=0.600,
        modillion_width=0.360,
        modillion_soffit_front=0.945,
    )
