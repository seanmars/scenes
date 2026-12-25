"""Bays, lettering, cloth, steps and low reliefs of the fittings between azimuth 112.5 and 225.

Templates have their front toward -Y and their back plane at y = 0, x to the viewer's right, z = height above the floor.
"""

import math
from functools import partial

import numpy as np
from mathutils import Vector

import dims as D
from parts import cladding, interior_exedrae
from parts.fit_kit import extent, finish, left_of, plate, put_in_bay, run_length, typeset
from parts.fit_ornament import cloth

COLLECTION = "FitSouth"
FONT = "times.ttf"
INK_LIFT = 0.0012

BACK_R = D.EXEDRA_TRAPEZOID_BACK_R

NICHE_HALF = 0.95
Z_NICHE_SILL, Z_NICHE_SPRING, Z_NICHE_CROWN = 2.00, 5.57, 5.77
STEP_BORDER, SLAB_JOINT = 0.20, 0.0015

put = partial(put_in_bay, COLLECTION)


def put_on_back_wall(mb, azimuth):
    return put(finish(mb), azimuth, (0.0, BACK_R))


def put_on_side_wall(mesh, azimuth, side, along=0.0, z=0.0, out=0.0):
    """side: -1 left, 1 right. along: from the middle of the plaster field to the right of a viewer who faces this wall."""
    wall = interior_exedrae.side_wall(side)
    s = sum(interior_exedrae.side_span(side, *interior_exedrae.SIDE_LIMITS)) / 2 + along
    inward = wall.point(0, 0, 1) - wall.point(0, 0, 0)
    return put(mesh, azimuth, wall.point(s, 0, out).to_2d(), z, front=inward)


def lettering(mb, lines, mat, y, width=None, depth=0.0, lift=INK_LIFT, resolution=2):
    """Centred lines [(text, x, z of the baseline, capital height)] on the plane y. depth > 0 raises the letters."""
    with typeset([line[0] for line in lines], FONT, resolution, extrude=0.5 if depth else 0.0) as (meshes, capital):
        for mesh, (_, x, z, height) in zip(meshes, lines):
            scale = height / capital
            left, right = extent(mesh, 0)
            stretch = min(width / ((right - left) * scale), 1.0) if width else 1.0
            for polygon in mesh.polygons:
                if depth and polygon.normal.z < -0.5:
                    continue
                plan = [mesh.vertices[i].co for i in polygon.vertices]
                corners = [(x + p.x * scale * stretch, y - lift - depth * (p.z + 0.5) * bool(depth), z + p.y * scale) for p in plan]
                mb.face(corners, [(c[0] + 0.3 * c[1], c[2] + 0.3 * c[1]) for c in corners], mat, flip=not depth and polygon.normal.z < 0)


def text_block(rows, top, pitch, height):
    """Rows of text -> lettering lines. A row is a string or (string, scale of the letter height)."""
    lines = []
    for index, row in enumerate(rows):
        text, scale = row if isinstance(row, tuple) else (row, 1.0)
        lines.append((text, 0.0, top - pitch * (index + 1), height * scale))
    return lines


def painted_line(mb, path, width, mat, y):
    """Flat painted or engraved line along a plane curve (x, z) at depth y. width: number or one value per point."""
    path = np.asarray(path, float)
    half = left_of(path) * (np.broadcast_to(np.asarray(width, float), (len(path),)) / 2)[:, None]
    rows = [[(x, y, z) for x, z in path + sign * half] for sign in (-1, 1)]
    mb.grid(rows, run_length(path), [0, float(np.max(width))], mat)


def oval(rx, rz, centre=(0.0, 0.0), count=48, start=0.0, end=360.0):
    angles = np.radians(np.linspace(start, end, count + 1))
    return np.stack([centre[0] + rx * np.cos(angles), centre[1] + rz * np.sin(angles)], axis=1)


class Hanging:
    """Cloth that hangs over a straight edge, folds growing toward the hem. start -> end: viewer's left to right."""

    def __init__(self, start, end, z_top, drop, seed=0, fold=0.010, away=0.004):
        self.start, self.length = Vector(start), (Vector(end) - Vector(start)).length
        self.direction = (Vector(end) - Vector(start)) / self.length
        self.out = Vector((self.direction.y, -self.direction.x))
        self.z_top, self.drop, self.fold, self.away = z_top, drop, fold, away
        self.phases = np.random.default_rng(seed).uniform(0, 6.3, 3)

    def point(self, s, down):
        t = min(down / self.drop, 1.0)
        wave = sum(a * math.sin(2 * math.pi * s / w + p) for a, w, p in zip((0.55, 0.30, 0.15), (0.31, 0.17, 0.09), self.phases))
        bulge = self.away + 0.006 * min(t * 6, 1.0) + self.fold * t**1.3 * (1 + wave)
        return (*(self.start + self.direction * s + self.out * bulge), self.z_top - down)

    def cloth(self, mb, mat, rows=6, step=0.022):
        s = np.linspace(0, self.length, max(int(self.length / step), 10) + 1)
        downs = np.linspace(self.drop, 0, rows + 1)
        cloth(mb, [[self.point(a, d) for a in s] for d in downs], s, -downs, mat, 0.0025)

    def lace(self, mb, mat, pitch=0.044, depth=0.036):
        """Openwork edging below the hem: scallops of two arcs, a ring and three bars."""
        count = max(round(self.length / pitch), 1)
        pitch = self.length / count
        turns = np.linspace(0, 1, 9)
        for k in range(count):
            middle = (k + 0.5) * pitch
            for reach, width in ((1.0, 0.0055), (0.58, 0.0030)):
                self.band(mb, [(middle + pitch * (u - 0.5) * reach, depth * reach * math.sin(math.pi * u) ** 0.8) for u in turns], width, mat)
            ring = [(middle + 0.0055 * math.cos(a), 0.76 * depth + 0.0050 * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 9)]
            self.band(mb, ring, 0.0026, mat)
            for lean in (-0.30, 0.0, 0.30):
                self.band(mb, [(middle + lean * pitch * 0.55, 0.0), (middle + lean * pitch * 1.05, depth * (0.90 - abs(lean)))], 0.0026, mat)

    def band(self, mb, path, width, mat):
        path = np.array(path, float)
        half = left_of(path) * width / 2
        rows = [[self.point(s, self.drop + d) for s, d in path + sign * half] for sign in (-1, 1)]
        run = run_length(path)
        mb.grid(rows, run, [0, width], mat, flip=True)
        mb.grid(rows, run, [0, width], mat)


def slab_floor(c, rect, z, mat, columns, rows):
    """Tread of separate slabs with fine open joints. rect: (x0, x1, y0, y1)."""
    surface = cladding.flat((0, 0, z), (1, 0, 0), (0, 1, 0))
    x0, x1, y0, y1 = rect
    c.field(surface, rect, -0.004, mat)
    for a, b in cladding.divisions(x0, x1, columns):
        for low, high in cladding.divisions(y0, y1, rows):
            slab = (a, b, low, high)
            c.frame(surface, slab, [(SLAB_JOINT, -0.004), (SLAB_JOINT + 0.002, 0.0)], mat)
            c.field(surface, cladding.inset(slab, SLAB_JOINT + 0.002), 0.0, mat)


def step_profile(height):
    """Riser, deep hollow and half-round nosing, seen from the nosing line inward."""
    nose = 0.021
    centre = height - nose
    round_nose = [(-nose + nose * math.cos(a), centre + nose * math.sin(a)) for a in np.linspace(-math.pi / 2, math.pi / 2, 9)]
    hollow = [(-0.062 + 0.030 * (1 - math.cos(a)), height - 0.082 + 0.028 * math.sin(a)) for a in np.linspace(0, math.pi / 2, 6)]
    return [(-0.062, 0.0), *hollow, (-0.032, height - 0.049), (-0.021, height - 0.049), *round_nose, (-STEP_BORDER, height)]


def marble_step(c, half, y_front, y_back, z0, height, mat, columns=3):
    """Step round three sides of an altar with rounded front corners."""
    radius = 0.24
    corner = [(half - radius + radius * math.sin(a), y_front + radius - radius * math.cos(a)) for a in np.linspace(0, math.pi / 2, 10)]
    right = [*corner, (half, y_back)]
    path = [(-x, y, z0) for x, y in reversed(right)] + [(x, y, z0) for x, y in right]
    c.mb.sweep(step_profile(height), path, mat)
    inner = half - STEP_BORDER
    slab_floor(c, (-inner, inner, y_front + STEP_BORDER, y_back), z0 + height, mat, columns, 2)


def monogram(mb, z, r, mat, depth=0.006):
    """Chi-Rho cut from flat metal with flared strokes; z is the height of the crossing, r half its height."""

    def stroke(a, b, half_a, half_b):
        path = np.array([a, b], float)
        n = left_of(path)[0]
        outline = [path[0] - n * half_a, path[1] - n * half_b, path[1] + n * half_b, path[0] + n * half_a]
        plate(mb, [(x, z + h) for x, h in outline], -depth, 0.0, mat, 0.001, back=True)

    for side in (-1, 1):
        stroke((0, 0), (side * 0.72 * r, 0.72 * r), 0.075 * r, 0.12 * r)
        stroke((0, 0), (side * 0.66 * r, -0.72 * r), 0.075 * r, 0.12 * r)
    stroke((0, -1.25 * r), (0, 1.10 * r), 0.10 * r, 0.10 * r)
    centre = (0.04 * r, z + 0.74 * r)
    bow = np.vstack([oval(0.50 * r, 0.38 * r, centre, 14, -90, 90), oval(0.31 * r, 0.24 * r, centre, 14, 90, -90)])
    plate(mb, bow, -depth, 0.0, mat, 0.001, back=True)
