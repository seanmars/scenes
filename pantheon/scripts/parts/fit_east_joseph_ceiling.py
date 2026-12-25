"""Painted scroll ornament on the dark red fields of the chapel ceiling, kept as very low relief."""

import math

import numpy as np

import kit
from parts import fit_kit
from parts import cladding as cl
from parts import fit_east_joseph_kit as jk
from parts import fit_ornament as ornament

RING_R, Z_FIELD, Z_RIB = 24.154, 12.089, 11.898
SIDE_ANGLE, RIB_ANGLE = 7.305, 4.012


def scrolls(name, width, height):
    """Rosette between acanthus scrolls that unroll to both ends of the field. Front toward -Y, middle at the origin."""
    mb, h = kit.MeshBuilder(name), height / 2
    ornament.rosette(mb, 0.55 * h, 0.008, jk.STUCCO, petals=8)
    pairs = max(1, round(width / (1.5 * height)))
    pitch = (width / 2 - 0.5 * h) / pairs
    for side in (-1, 1):
        for k in range(pairs):
            up = 1 if k % 2 else -1
            start = 0.45 * h + k * pitch
            centre = (side * (start + 0.58 * pitch), up * 0.10 * h)
            stem = fit_kit.curve([(side * start, -up * 0.15 * h), (side * (start + 0.25 * pitch), -up * 0.62 * h), (side * (start + 0.62 * pitch), -up * 0.72 * h)], 6)
            angle = math.degrees(math.atan2(stem[-1][1] - centre[1], stem[-1][0] - centre[0]))
            radius = math.dist(stem[-1], centre)
            curl = fit_kit.spiral(centre, radius, 0.14 * h, angle, side * up * 1.55, 30)
            path = np.vstack([stem[:-1], curl])
            ornament.ribbon(mb, path, np.linspace(0.055, 0.030, len(path)) * h, 0.006, jk.STUCCO)
            for share, reach, lean in ((0.12, 0.46, 0.9), (0.36, 0.42, 0.7), (0.56, 0.34, 0.5)):
                point = path[int(share * len(path))]
                away = np.array(point) - np.array(centre)
                away /= np.linalg.norm(away)
                along = np.array([away[1], -away[0]]) * side * up
                tip = point + (away * 0.75 + along * lean) * reach * h
                bend = point + (away * 0.60 + along * 0.15) * 0.5 * reach * h
                ornament.frond(mb, fit_kit.curve([point, bend, tip], 5), 0.13 * h, 0.006, jk.STUCCO, lobes=2)
    return fit_kit.finish(mb)


def hang(mesh, degrees, z, turned=0.0):
    """Lays a flat ornament face down on the ceiling, at an angle from the chapel axis."""
    placed = jk.put(mesh, jk.CHAPEL, cl.on_circle(RING_R, degrees), z)
    placed.rotation_euler = (math.radians(90), 0, math.radians(jk.CHAPEL - 180 - degrees + turned))


def build():
    hang(scrolls("Fit_JosephCeilingMiddle", 1.18, 0.42), 0.0, Z_FIELD)
    side, rib = scrolls("Fit_JosephCeilingSide", 0.56, 0.42), scrolls("Fit_JosephCeilingRib", 0.64, 0.22)
    for sign in (-1, 1):
        hang(side, sign * SIDE_ANGLE, Z_FIELD)
        hang(rib, sign * RIB_ANGLE, Z_RIB, turned=90)
