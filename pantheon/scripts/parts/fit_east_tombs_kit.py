"""Tools of the tomb fittings: placement in a bay, ornament bent onto the exedra wall, book-matched veneers, stacked blocks.

Bay plan coordinates are those of cladding: x to the viewer's right, y away from the rotunda centre.
Flat ornament lies in the plane y = 0 with its front toward -Y. Wall coordinates: s to the right, z up, d toward the viewer.
"""

import math
from contextlib import contextmanager
from functools import partial

import numpy as np

import dims as D
import kit
from parts import cladding as cl
from parts.fit_kit import put_in_bay, rectangle, run_length

COLLECTION = "FitEastTombs"
RAPHAEL, UMBERTO, AGNES = 247.5, 270.0, 292.5
TITLING, ROMAN, ROMAN_BOLD = "FELIXTI.TTF", "pala.ttf", "GOUDOSB.TTF"

PAVONAZZETTO, AFRICANO, WHITE = "marble_pavonazzetto", "marble_africano", "marble_white"
GIALLO, ALABASTER = "marble_giallo", "alabaster"
VIOLET, PORPHYRY, BLACK = "marble_breccia_violet", "porphyry_red", "marble_black"
GILT, BRONZE, BRASS, IRON = "gilt_bronze", "bronze_dark", "brass", "iron_dark"

WALL_R, WALL_CENTRE_Y = D.EXEDRA_SEMICIRCLE_R, D.EXEDRA_SEMICIRCLE_CENTRE_R
WALL = cl.concave(WALL_R, 0.0, 0.24)
JOINT = 0.0012

put = partial(put_in_bay, COLLECTION)


def arc_at(degrees):
    return math.radians(degrees) * WALL_R


def put_round(mesh, degrees=0.0, z=0.0):
    """Places a template modelled round the exedra centre, turned to the viewer's right by degrees."""
    x, y = cl.world(UMBERTO, (0.0, WALL_CENTRE_Y))
    return kit.place(mesh, COLLECTION, (x, y, z), math.radians(UMBERTO - 180 - degrees))


@contextmanager
def bent(mb, d=0.0):
    """Everything built flat inside is laid onto the exedra wall."""
    first = len(mb.verts)
    yield mb
    mb.verts[first:] = [tuple(WALL.point(p[0], p[2], d - p[1])) for p in mb.verts[first:]]


def veneer(mb, surface, rect, d, mat, uv, step=0.24, rim=0.003):
    """Slab with a chamfered rim whose texture coordinates come from uv(s, z)."""
    s0, s1, z0, z1 = rect
    columns, rows = (2 * max(1, math.ceil((b - a) / step / 2 - 1e-6)) for a, b in ((s0, s1), (z0, z1)))
    ss = np.concatenate([[s0 + JOINT * 0.3], np.linspace(s0 + JOINT, s1 - JOINT, columns + 1), [s1 - JOINT * 0.3]])
    zz = np.concatenate([[z0 + JOINT * 0.3], np.linspace(z0 + JOINT, z1 - JOINT, rows + 1), [z1 - JOINT * 0.3]])
    depth = np.full((len(zz), len(ss)), d)
    depth[[0, -1]] = depth[:, [0, -1]] = d - rim
    points = [[surface.point(s, z, depth[i, j]) for j, s in enumerate(ss)] for i, z in enumerate(zz)]
    coordinates = np.array([[uv(s, z) for s in ss] for z in zz])
    mb.grid(points, coordinates[:, :, 0], coordinates[:, :, 1], mat)


def book_matched(mb, surface, edges, z0, z1, d, mat, upright=False, seed=0.0, step=0.24, tilt=0.0):
    """Row of slabs whose veins are mirrored at every joint. upright turns the texture by 90 degrees."""
    cosine, sine = math.cos(math.radians(tilt)), math.sin(math.radians(tilt))
    for k, (a, b) in enumerate(zip(edges, edges[1:])):

        def uv(s, z, start=a, end=b, odd=k % 2):
            along = end - s if odd else s - start
            u, v = along * cosine + z * sine, z * cosine - along * sine
            return (v + seed, u + 0.61 * seed) if upright else (u + seed, v + 0.61 * seed)

        veneer(mb, surface, (a, b, z0, z1), d, mat, uv, step)


def ring_veneer(mb, surface, rect, centre, d, mat, squash=1.0, seed=0.0, step=0.11):
    """Slab whose bands run in rings round centre = (s, z)."""

    def uv(s, z):
        ds, dz = abs(s - centre[0]), abs(z - centre[1]) * squash
        return 0.55 * math.atan2(ds, dz + 1e-6) + seed, math.hypot(ds, dz) + 0.7 * seed

    veneer(mb, surface, rect, d, mat, uv, step)


def moulding(c, profile, z, mat, reach, returned=False):
    """Horizontal moulding along the exedra wall from -reach to reach. Profile: (d, up). returned: the ends turn back into the wall."""
    path = WALL.path(-reach, reach)
    if returned:
        path = [path[0] * 1.08, *path, path[-1] * 1.08]
    c.course(profile, cl.PlanPath(path), z, mat, cap=True)


def square_stack(mb, profile, mat, aspect=1.0):
    """Moulded block on a square plan. Profile: (half width, z) from bottom to top; it is closed at the top. aspect: depth / width."""
    halves, levels = np.array(profile, float).T
    vs = run_length(profile)
    for quarter in range(4):
        turn = np.array([[0, 1], [-1, 0]]) if quarter % 2 else np.eye(2)
        turn = turn * (1 if quarter < 2 else -1)
        points, us = [], []
        for half, z in zip(halves, levels):
            wide, deep = (half, half * aspect) if quarter % 2 == 0 else (half * aspect, half)
            ends = [np.array([-wide, -deep]) @ turn, np.array([wide, -deep]) @ turn]
            points.append([(e[0], e[1], z) for e in ends])
            us.append([-wide + 0.7 * quarter, wide + 0.7 * quarter])
        mb.grid(points, np.array(us), vs, mat)
    half, z = profile[-1]
    if half > 1e-6:
        mb.polygon([(x, y, z) for x, y in rectangle(-half, half, -half * aspect, half * aspect)], mat, x_dir=(1, 0, 0))
