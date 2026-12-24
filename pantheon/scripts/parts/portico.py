"""Portico: stylobate, columns, entablature, pediment, inner brick walls, timber roof and tiles."""

import math
import random

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector
from mathutils.geometry import tessellate_polygon

import dims
import kit
import orders

COLLECTION = "Portico"
FONT = "C:/Windows/Fonts/pala.ttf"
MARBLE, BRICK, WOOD, TILE, LEAD = "marble_weathered", "brick_roman", "wood_beam", "roof_tile", "lead_sheet"

FACE_X = dims.BLOCK_HALF_WIDTH
BEAM = 2 * dims.PORTICO_ARCHITRAVE_HALF_DEPTH
FACE_Y = dims.COLUMN_Y_FRONT - dims.PORTICO_ARCHITRAVE_HALF_DEPTH
INNER_FACE_Y = FACE_Y + BEAM
SEAM_Y = dims.BLOCK_ANTAE_FRONT_Y
WALL_Y = dims.BLOCK_FRONT_Y
Z0 = dims.Z_PORTICO_ENTABLATURE[0]
Z_TOP = dims.Z_PORTICO_ENTABLATURE[1]
HEIGHT = Z_TOP - Z0
LIP = dims.PORTICO_CORNICE_PROJECTION
SLOPE = (dims.Z_PEDIMENT_APEX - Z_TOP) / (FACE_X + LIP)
PITCH_COS = 1 / math.hypot(1, SLOPE)
PITCH_SIN = SLOPE * PITCH_COS

INNER_ROW_X = dims.COLUMN_X_INNER[2]

SIMA_BASE_OUT, SIMA_BASE_UP = 0.975, 2.930
RAKE_SHIFT = SLOPE * (LIP - SIMA_BASE_OUT)
RAKE_CORONA_EXTRA = 0.14
RAKE_FRAME = 0.34
TYMPANUM_OUT = -0.50
RIGHT_CUT = 0.31
FRONT_INTERVALS = 40

BRICK_SETBACK = 0.0
STEP_TREAD = 0.35
STEP_NOSE = 0.018
RUIN_BLOCKS_Y = [(-47.05, -45.05), (-44.75, -41.55), (-38.75, -37.05), (-35.95, SEAM_Y)]

EAVE_X = FACE_X + LIP + 0.265
VERGE_Y = FACE_Y - LIP - 0.05
TILE_MODULE = 2.40
TILE_PITCH = 0.30
TILE_COURSE = 0.40
RAFTER_D, PURLIN_D, PRINCIPAL_D = 0.155, 0.22, 0.30

ENTABLATURE = orders.portico_entablature_profile()


def roof_line(x):
    return dims.Z_PEDIMENT_APEX - SLOPE * abs(x)


def front_run(s, o, u):
    return Vector((s, FACE_Y - o, Z0 + u))


def back_run(y_face):
    return lambda s, o, u: Vector((-s, y_face + o, Z0 + u))


def right_run(x_face):
    return lambda s, o, u: Vector((x_face + o, s, Z0 + u))


def left_run(x_face):
    return lambda s, o, u: Vector((x_face - o, -s, Z0 + u))


def rake_run(s, o, w):
    return Vector((s, FACE_Y - o, roof_line(s) + w))


def flat_uv(s, v):
    return s, v


def along_grain(s, v):
    return v, s


def rake_uv(side):
    return lambda s, v: (s / PITCH_COS - side * v * PITCH_SIN, v * PITCH_COS)


def _edge(edge, o, u):
    return edge(o, u) if callable(edge) else edge


def _profile_normals(profile):
    points = np.asarray(profile, float)
    steps = np.diff(points, axis=0)
    lengths = np.maximum(np.linalg.norm(steps, axis=1, keepdims=True), 1e-9)
    normals = np.stack([steps[:, 1], -steps[:, 0]], axis=1) / lengths
    summed = np.vstack([normals[:1], normals[:-1] + normals[1:], normals[-1:]])
    return summed / np.maximum(np.linalg.norm(summed, axis=1, keepdims=True), 1e-9)


def course(mb, run, profile, edges, rng, mat=MARBLE, skip=(), uv_map=flat_uv, bevel=0.007):
    """Moulded course cut into blocks at the inner edges; every joint is a small V groove."""
    normals = _profile_normals(profile)
    lengths = kit._cumulative(profile)
    keep = [i for i in range(len(profile) - 1) if i not in skip]
    for index, (a, b) in enumerate(zip(edges, edges[1:])):
        first, last = index == 0, index == len(edges) - 2
        stations = [(a, 0.0, 0.0 if first else bevel)]
        if not first:
            stations.append((a, bevel, 0.0))
        if not last:
            stations.append((b, -bevel, 0.0))
        stations.append((b, 0.0, 0.0 if last else bevel))
        shift_u, shift_v = rng.uniform(0, 3), rng.uniform(0, 3)
        for i in keep:
            rows, us, vs = [], [], []
            for j in (i, i + 1):
                (o, u), n = profile[j], normals[j]
                places = [(_edge(edge, o, u) + ds, inset) for edge, ds, inset in stations]
                rows.append([run(s, o - inset * n[0], u - inset * n[1]) for s, inset in places])
                mapped = [uv_map(s, lengths[j]) for s, _ in places]
                us.append([m[0] + shift_u for m in mapped])
                vs.append([m[1] + shift_v for m in mapped])
            mb.grid(rows, us, vs, mat)


def end_cap(mb, run, outline, edge, mat=MARBLE, flip=False):
    """Close the end of a course. The outline is a counter-clockwise (out, up) loop."""
    flat = [Vector((o, u, 0)) for o, u in outline]
    points = [run(_edge(edge, o, u), o, u) for o, u in outline]
    for tri in tessellate_polygon([flat]):
        a, b, c = (flat[i] for i in tri)
        ids = tri if (b - a).cross(c - a).z > 0 else tuple(reversed(tri))
        mb.face([points[i] for i in ids], [outline[i] for i in ids], mat, flip)


def stepped_panel(mb, place, rects, mat, uv_shift=(0.0, 0.0), fill=True):
    """Nested rectangles (s0, s1, t0, t1, depth) joined by frames, with the innermost one filled."""

    def corners(rect):
        s0, s1, t0, t1, depth = rect
        return [(s0, t0, depth), (s1, t0, depth), (s1, t1, depth), (s0, t1, depth)]

    def uv(corner, extra):
        return corner[0] + extra[0] + uv_shift[0], corner[1] + extra[1] + uv_shift[1]

    outward = [(0, -1), (1, 0), (0, 1), (-1, 0)]
    for outer, inner in zip(rects, rects[1:]):
        a, b, drop = corners(outer), corners(inner), abs(inner[4] - outer[4])
        for i in range(4):
            j = (i + 1) % 4
            quad = [a[i], a[j], b[j], b[i]]
            lift = (outward[i][0] * drop, outward[i][1] * drop)
            uvs = [uv(a[i], lift), uv(a[j], lift), uv(b[j], (0, 0)), uv(b[i], (0, 0))]
            mb.face([place(*c) for c in quad], uvs, mat)
    if fill:
        last = corners(rects[-1])
        mb.face([place(*c) for c in last], [uv(c, (0, 0)) for c in last], mat)


def slab(mb, place, s0, s1, t0, t1, mat, rng, bevel=0.010):
    rects = [(s0, s1, t0, t1, bevel), (s0 + bevel, s1 - bevel, t0 + bevel, t1 - bevel, 0.0)]
    stepped_panel(mb, place, rects, mat, (rng.uniform(0, 3), rng.uniform(0, 3)))


def spread(start, stop, target, rng, jitter=0.12):
    count = max(1, round(abs(stop - start) / target))
    step = (stop - start) / count
    inner = [start + step * (i + rng.uniform(-jitter, jitter)) for i in range(1, count)]
    return [start, *inner, stop]


def floor_place(s, t, depth):
    return Vector((s, t, -depth))


def stylobate_profiles():
    rise, tread, nose = -dims.Z_PIAZZA / 3, STEP_TREAD, STEP_NOSE
    profiles = []
    for k in range(3):
        low, high, out = -rise * (k + 1), -rise * k, tread * k
        riser = [(out, low), (out, high - nose), (out - nose * 0.3, high - nose * 0.3), (out - nose, high)]
        profiles.append(riser + [(out - tread - 0.02, high)] if k else riser)
    return profiles


def build_steps(rng):
    mb = kit.MeshBuilder("portico_steps")
    half, front, back = dims.STYLOBATE_HALF_WIDTH, dims.STYLOBATE_FRONT_Y, SEAM_Y
    runs = [
        (lambda s, o, u: Vector((s, front - o, u)), -half, half, (True, True)),
        (lambda s, o, u: Vector((half + o, s, u)), front, back, (True, False)),
        (lambda s, o, u: Vector((-half - o, -s, u)), -back, -front, (False, True)),
    ]
    for run, a, b, mitre in runs:
        for profile in stylobate_profiles():
            inner = spread(a, b, 2.1, rng)[1:-1]
            start = (lambda o, u, a=a: a - o) if mitre[0] else a
            stop = (lambda o, u, b=b: b + o) if mitre[1] else b
            course(mb, run, profile, [start, *inner, stop], rng, uv_map=along_grain, bevel=0.012)
    low, tread = dims.Z_PIAZZA, STEP_TREAD
    silhouette = [(-0.6, low), (2 * tread, low), (2 * tread, low * 2 / 3), (tread, low * 2 / 3), (tread, low / 3), (0, low / 3), (0, 0), (-0.6, 0)]
    end_cap(mb, runs[1][0], silhouette, back, flip=True)
    end_cap(mb, runs[2][0], silhouette, -back)
    mb.to_object(COLLECTION)


def band(mb, x0, x1, y0, y1, along_x, rng):
    if along_x:
        cuts = spread(x0, x1, 1.9, rng)
        for a, b in zip(cuts, cuts[1:]):
            slab(mb, floor_place, a, b, y0, y1, MARBLE, rng)
    else:
        cuts = spread(y0, y1, 1.9, rng)
        for a, b in zip(cuts, cuts[1:]):
            slab(mb, floor_place, x0, x1, a, b, MARBLE, rng)


def build_paving(rng):
    mb = kit.MeshBuilder("portico_paving")
    edge = dims.STYLOBATE_HALF_WIDTH - STEP_NOSE
    front = dims.STYLOBATE_FRONT_Y + STEP_NOSE
    curb_front = dims.COLUMN_Y_FRONT + 1.10
    curb_side = dims.COLUMN_X_FRONT[-1] - 1.10
    row = 1.05
    back = dims.RECESS_BACK_Y
    middle = dims.COLUMN_Y_FRONT
    band(mb, -edge, edge, front, middle, True, rng)
    band(mb, -edge, edge, middle, curb_front, True, rng)
    for x0, x1 in ((-edge, -curb_side), (curb_side, edge), (-INNER_ROW_X - row, -INNER_ROW_X + row), (INNER_ROW_X - row, INNER_ROW_X + row)):
        band(mb, x0, x1, curb_front, SEAM_Y, False, rng)
        covered = FACE_X - 0.05
        band(mb, max(x0, -covered), min(x1, covered), SEAM_Y, back, False, rng)
    fields = [(-curb_side, -INNER_ROW_X - row), (-INNER_ROW_X + row, INNER_ROW_X - row), (INNER_ROW_X + row, curb_side)]
    for index, (x0, x1) in enumerate(fields):
        rect = [(x0, x1, curb_front, back, 0.0)]
        stepped_panel(mb, floor_place, rect, "paving_portico", (index * 1.7, index * 2.0))
    mb.to_object(COLLECTION)


def build_columns():
    front = orders.column_mesh(dims.PORTICO_COLUMN_H, dims.PORTICO_COLUMN_D, "granite_grey", MARBLE)
    inner = orders.column_mesh(dims.PORTICO_COLUMN_H, dims.PORTICO_COLUMN_D, "granite_pink", MARBLE)
    for i, x in enumerate(dims.COLUMN_X_FRONT):
        kit.place(front, COLLECTION, (x, dims.COLUMN_Y_FRONT, 0), math.radians(90 * (i * 3 % 4)), name=f"column_front_{i}")
    spots = [(x, y) for y in dims.COLUMN_Y_INNER for x in dims.COLUMN_X_INNER]
    for i, (x, y) in enumerate(spots):
        kit.place(inner, COLLECTION, (x, y, 0), math.radians(90 * (i * 3 % 4)), name=f"column_inner_{i}")


def split_cornice():
    cornice = ENTABLATURE["cornice"]
    base = next(i for i, (o, u) in enumerate(cornice) if abs(o - SIMA_BASE_OUT) < 1e-6 and abs(u - SIMA_BASE_UP) < 1e-6)
    ledge = next(i for i, (o, u) in enumerate(cornice) if o > 0.19)
    soffit = next(i for i, (p, q) in enumerate(zip(cornice, cornice[1:])) if abs(p[1] - q[1]) < 1e-6 and q[0] - p[0] > 0.5)
    return cornice, ledge + 1, soffit, base


def modillion():
    e = ENTABLATURE
    return orders.modillion_mesh(e["modillion_width"], e["modillion_height"], e["modillion_projection"], MARBLE)


def corner_offset():
    return ENTABLATURE["modillion_out"] - ENTABLATURE["modillion_width"] / 2


def front_modillions():
    reach = FACE_X + corner_offset()
    return [-reach + 2 * reach * i / FRONT_INTERVALS for i in range(FRONT_INTERVALS + 1)]


def flank_modillions():
    """Distances from the front corner, as y positions."""
    step = front_modillions()[1] - front_modillions()[0]
    start = FACE_Y - corner_offset()
    count = int((SEAM_Y - 0.2 - start) / step)
    return [start + step * i for i in range(count + 1)]


def soffit_row(mb, run, centres, up, rng, uv_map=None):
    """Coffered soffit panels between neighbouring modillions."""
    inner_o, outer_o = ENTABLATURE["modillion_out"], ENTABLATURE["modillion_soffit_front"]
    clear = ENTABLATURE["modillion_width"] / 2 + 0.025
    place = lambda s, t, depth: run(s, t, up + depth)
    for a, b in zip(centres, centres[1:]):
        s0, s1, t0, t1 = a + clear, b - clear, inner_o + 0.06, outer_o - 0.09
        rects = [(a, b, inner_o, outer_o, 0.0), (s0, s1, t0, t1, 0.0), (s0 + 0.012, s1 - 0.012, t0 + 0.012, t1 - 0.012, 0.035)]
        rects += [(s0 + 0.05, s1 - 0.05, t0 + 0.05, t1 - 0.05, 0.035), (s0 + 0.06, s1 - 0.06, t0 + 0.06, t1 - 0.06, 0.075)]
        stepped_panel(mb, place, rects, MARBLE, (rng.uniform(0, 3), rng.uniform(0, 3)))
        rosette(mb, place, (s0 + s1) / 2, (t0 + t1) / 2, 0.12, 0.074)


def rosette(mb, place, s, t, radius, depth):
    rim = []
    for k in range(12):
        r = radius * (1.0 if k % 2 == 0 else 0.62)
        angle = math.tau * k / 12
        rim.append((s + r * math.cos(angle), t + r * math.sin(angle), depth - (0.018 if k % 2 == 0 else 0.0)))
    hub = (s, t, depth - 0.045)
    for p, q in zip(rim, rim[1:] + rim[:1]):
        mb.face([place(*c) for c in (p, q, hub)], [(c[0], c[1]) for c in (p, q, hub)], MARBLE)


def dentil_row(mb, run, centres, z, out, rng):
    e = ENTABLATURE
    half, high, reach = e["dentil_width"] / 2, e["dentil_height"], e["dentil_projection"]
    for c in centres:
        front = [(c - half, 0), (c + half, 0), (c + half, high), (c - half, high)]
        shift = rng.uniform(0, 3)
        mb.face([run(s, out + reach, z + v) for s, v in front], [(s + shift, v) for s, v in front], MARBLE)
        for side, order in ((c - half, (0, 1)), (c + half, (1, 0))):
            loop = [(out + reach * order[0], 0), (out + reach * order[1], 0), (out + reach * order[1], high), (out + reach * order[0], high)]
            mb.face([run(side, o, z + v) for o, v in loop], [(o + shift, v) for o, v in loop], MARBLE)
        under = [(c - half, out), (c + half, out), (c + half, out + reach), (c - half, out + reach)]
        mb.face([run(s, o, z) for s, o in under], [(s + shift, o) for s, o in under], MARBLE)


def front_dentils():
    e = ENTABLATURE
    reach = FACE_X + e["dentil_out"] + e["dentil_projection"] - e["dentil_width"] / 2
    count = round(2 * reach / e["dentil_spacing"])
    return [-reach + 2 * reach * i / count for i in range(count + 1)]


def flank_dentils():
    e = ENTABLATURE
    start = FACE_Y - e["dentil_out"] - e["dentil_projection"] + e["dentil_width"] / 2
    count = int((SEAM_Y - 0.08 - start) / e["dentil_spacing"])
    return [start + e["dentil_spacing"] * i for i in range(1, count + 1)]


def mitre_out(value, sign, limit=None):
    return lambda o, u: value + sign * (o if limit is None else min(o, limit))


def fascia_segments(profile):
    tall = [i for i, (p, q) in enumerate(zip(profile, profile[1:])) if abs(p[0] - q[0]) < 1e-6 and q[1] - p[1] > 0.2]
    return tall[1], tall[2]


def build_architrave_and_frieze(rng):
    mb = kit.MeshBuilder("portico_entablature")
    architrave, frieze = ENTABLATURE["architrave"], ENTABLATURE["frieze"]
    lower, upper = fascia_segments(architrave)
    half = 12.90
    axes = dims.COLUMN_X_FRONT[1:-1]
    start, stop = mitre_out(-FACE_X, -1), mitre_out(FACE_X, 1)
    course(mb, front_run, architrave, [start, -half], rng)
    course(mb, front_run, architrave, [-half, *axes, half], rng, skip=(lower, upper))
    course(mb, front_run, architrave, [half, stop], rng)
    for segment, line in ((upper, SEVERAN_LINES[0]), (lower, SEVERAN_LINES[1])):
        engraved_line(mb, architrave[segment], architrave[segment + 1], line, half)
    course(mb, front_run, frieze, [start, *(x + rng.uniform(-0.25, 0.25) for x in axes), stop], rng)
    joints = dims.COLUMN_Y_INNER
    for run, sign in ((right_run(FACE_X), 1), (left_run(-FACE_X), -1)):
        corner = mitre_out(sign * FACE_Y, -sign)
        for profile, shift in ((architrave, 0.0), (frieze, 0.35)):
            inner = [sign * (y + shift) for y in joints]
            edges = [corner, *inner, SEAM_Y] if sign > 0 else [-SEAM_Y, *reversed(inner), corner]
            course(mb, run, profile, edges, rng)
    mb.to_object(COLLECTION)


def build_front_cornice(rng):
    mb = kit.MeshBuilder("portico_cornice_front")
    cornice, _, soffit, base = split_cornice()
    lower = cornice[: base + 1]
    centres = front_modillions()
    start, stop = mitre_out(-FACE_X, -1), mitre_out(FACE_X, 1, RIGHT_CUT)
    cut = FACE_X + RIGHT_CUT
    joints = [(centres[i] + centres[i + 1]) / 2 for i in range(3, FRONT_INTERVALS - 2, 4)]
    course(mb, front_run, lower, [start, *joints, stop], rng, skip=(soffit,))
    course(mb, front_run, [(SIMA_BASE_OUT, SIMA_BASE_UP), (TYMPANUM_OUT - 0.05, SIMA_BASE_UP + 0.02)], [start, *joints, cut], rng)
    soffit_up = cornice[soffit][1]
    soffit_row(mb, front_run, centres, soffit_up, rng)
    ends = cornice[soffit : soffit + 2]
    course(mb, front_run, ends, [start, centres[0]], rng)
    course(mb, front_run, ends, [centres[-1], cut], rng)
    outline = cornice[soffit : base + 1] + [(cornice[soffit][0], SIMA_BASE_UP)]
    end_cap(mb, front_run, outline, cut, flip=True)
    dentil_row(mb, front_run, front_dentils(), ENTABLATURE["dentil_z"], ENTABLATURE["dentil_out"], rng)
    mb.to_object(COLLECTION)
    for i, x in enumerate(centres):
        kit.place(modillion(), COLLECTION, front_run(x, ENTABLATURE["modillion_out"], ENTABLATURE["modillion_z"]), name=f"modillion_front_{i}")


def build_left_cornice(rng):
    mb = kit.MeshBuilder("portico_cornice_left")
    run = left_run(-FACE_X)
    cornice, _, soffit, _ = split_cornice()
    centres = [-y for y in reversed(flank_modillions())]
    corner = mitre_out(-FACE_Y, 1)
    joints = [(centres[i] + centres[i + 1]) / 2 for i in range(2, len(centres) - 1, 4)]
    course(mb, run, cornice, [-SEAM_Y, *joints, corner], rng, skip=(soffit,))
    soffit_up = cornice[soffit][1]
    soffit_row(mb, run, centres, soffit_up, rng)
    ends = cornice[soffit : soffit + 2]
    course(mb, run, ends, [-SEAM_Y, centres[0]], rng)
    course(mb, run, ends, [centres[-1], corner], rng)
    dentil_row(mb, run, [-y for y in flank_dentils()], ENTABLATURE["dentil_z"], ENTABLATURE["dentil_out"], rng)
    mb.to_object(COLLECTION)
    for i, s in enumerate(centres):
        spot = run(s, ENTABLATURE["modillion_out"], ENTABLATURE["modillion_z"])
        kit.place(modillion(), COLLECTION, spot, math.radians(-90), name=f"modillion_left_{i}")


def broken_edge(value, sign, rng):
    phase, lean = rng.uniform(0, math.tau), rng.uniform(0.05, 0.16)
    return lambda o, u: value - sign * (lean * o + 0.035 * math.sin(9 * o + 6 * u + phase) + 0.025 * math.sin(23 * u + phase))


def build_right_cornice(rng):
    """Today's west flank: bed moulding, a rough core and a few surviving cornice blocks."""
    mb = kit.MeshBuilder("portico_cornice_right")
    run = right_run(FACE_X)
    cornice, ledge, soffit, _ = split_cornice()
    corner = mitre_out(FACE_Y, -1)
    course(mb, run, cornice[: ledge + 1], [corner, *dims.COLUMN_Y_INNER, SEAM_Y], rng)
    rough_core(mb, run, cornice[ledge], rng)
    upper = cornice[ledge:-1] + [(0.12, cornice[-1][1])]
    centres = flank_modillions()
    for a, b in RUIN_BLOCKS_Y:
        surviving = [y for y in centres if a + 0.22 < y < b - 0.22]
        start = broken_edge(a, -1, rng)
        stop = b if b == SEAM_Y else broken_edge(b, 1, rng)
        course(mb, run, upper, [start, stop], rng, skip=(soffit - ledge,))
        ends = cornice[soffit : soffit + 2]
        course(mb, run, ends, [start, surviving[0]], rng)
        course(mb, run, ends, [surviving[-1], stop], rng)
        soffit_row(mb, run, surviving, cornice[soffit][1], rng)
        end_cap(mb, run, upper, start)
        if b != SEAM_Y:
            end_cap(mb, run, upper, stop, flip=True)
        for y in surviving:
            spot = run(y, ENTABLATURE["modillion_out"], ENTABLATURE["modillion_z"])
            kit.place(modillion(), COLLECTION, spot, math.radians(90), name=f"modillion_right_{y:.1f}")
    kept = [y for y in flank_dentils() if y > RUIN_BLOCKS_Y[0][0] - 0.3 and rng.random() > 0.04]
    dentil_row(mb, run, kept, ENTABLATURE["dentil_z"], ENTABLATURE["dentil_out"], rng)
    mb.to_object(COLLECTION)


def rough_core(mb, run, foot, rng):
    start, pier = FACE_Y - ENTABLATURE["modillion_out"], FACE_Y - TYMPANUM_OUT + 0.05
    columns, rows = 90, 9
    stations = [start, *np.linspace(pier, pier + 0.04, 2), *np.linspace(pier + 0.2, SEAM_Y, columns - 2)]
    points, vs = [[run(s, foot[0], foot[1]) for s in stations]], [0.0]
    for r in range(1, rows + 1):
        line = []
        for j, s in enumerate(stations):
            out = RIGHT_CUT - 0.006 if j < 2 else 0.165 + rng.uniform(-0.065, 0.065)
            top = roof_line(FACE_X + out) - 0.004 - Z0
            u = foot[1] + (top - foot[1]) * (r / rows) ** 1.1
            wobble = 0.0 if r == rows or j < 2 or j == columns else rng.uniform(-0.05, 0.05)
            line.append(run(s, out, u + wobble))
        points.append(line)
        vs.append((roof_line(FACE_X) - Z0 - foot[1]) * r / rows)
    mb.grid(points, stations, vs, MARBLE)


def rake_profile():
    """(out, w) from the tympanum to the sima lip, w measured plumb from the roof line."""
    cornice, _, _, base = split_cornice()
    corona_foot = next(u for (o, u), (o1, u1) in zip(cornice, cornice[1:]) if o > 0.9 and u1 - u > 0.1)
    z_cornice = dims.Z_PORTICO_CORNICE - Z0
    offset = -HEIGHT - RAKE_SHIFT

    def w(u):
        return u + offset - (RAKE_CORONA_EXTRA if u <= corona_foot + 1e-6 else 0.0)

    foot = w(z_cornice)
    frame = [(TYMPANUM_OUT - 0.05, foot - RAKE_FRAME), (-0.16, foot - RAKE_FRAME)]
    frame += [(-0.16, foot - RAKE_FRAME + 0.05)]
    frame += orders.cyma_reversa((-0.16, foot - RAKE_FRAME + 0.05), (-0.06, foot - RAKE_FRAME + 0.16), 8)
    frame += [(0.0, foot - RAKE_FRAME + 0.16)]
    lower = [(o, w(u)) for o, u in cornice[1 : base + 1]]
    sima = [(o, u - HEIGHT - SLOPE * (LIP - o)) for o, u in cornice[base + 1 : -1]]
    return frame + lower + sima + [(LIP - 0.30, 0.0)], w


def lean(value, side):
    return lambda o, w: value + side * PITCH_SIN * PITCH_COS * (w + 0.8)


def build_raking_cornice(rng):
    mb = kit.MeshBuilder("portico_cornice_raking")
    profile, w = rake_profile()
    cornice, _, soffit, _ = split_cornice()
    soffit_w = w(cornice[soffit][1])
    index = next(i for i, (p, q) in enumerate(zip(profile, profile[1:])) if abs(p[1] - soffit_w) < 1e-6 and abs(q[1] - soffit_w) < 1e-6)
    joints = [1.35 + 2.05 * k for k in range(8)]
    cut = FACE_X + RIGHT_CUT
    course(mb, rake_run, profile, [mitre_out(-FACE_X, -1), *(lean(-x, -1) for x in reversed(joints)), 0.0], rng, skip=(index,), uv_map=rake_uv(-1))
    course(mb, rake_run, profile, [0.0, *(lean(x, 1) for x in joints), cut], rng, skip=(index,), uv_map=rake_uv(1))
    centres = front_modillions()
    middle = len(centres) // 2
    soffit_row(mb, rake_run, centres[: middle + 1], soffit_w, rng)
    soffit_row(mb, rake_run, centres[middle:], soffit_w, rng)
    dentil_row(mb, rake_run, [c for c in front_dentils() if abs(c) > 0.07], w(ENTABLATURE["dentil_z"]), ENTABLATURE["dentil_out"], rng)
    end_cap(mb, rake_run, profile + [(TYMPANUM_OUT - 0.05, 0.0)], cut, flip=True)
    mb.face(*cap_return(cut), MARBLE)
    obj = mb.to_object(COLLECTION)
    clip_below(obj.data, Z0 + SIMA_BASE_UP - 0.004)
    place_raking_modillions(centres, w(ENTABLATURE["modillion_z"]))


def cap_return(cut):
    y = FACE_Y - TYMPANUM_OUT + 0.05
    points = [(cut, y, 16.9), (cut - 0.16, y, 16.9), (cut - 0.16, y, roof_line(cut - 0.16)), (cut, y, roof_line(cut))]
    return [Vector(p) for p in points], [(-p[0], p[2]) for p in points]


def clip_below(mesh, z):
    bm = bmesh.new()
    bm.from_mesh(mesh)
    geometry = bm.verts[:] + bm.edges[:] + bm.faces[:]
    bmesh.ops.bisect_plane(bm, geom=geometry, plane_co=(0, 0, z), plane_no=(0, 0, 1), clear_inner=True)
    bm.to_mesh(mesh)
    bm.free()


def sheared_modillion(side):
    name = f"modillion_rake_{side}"
    if name in bpy.data.meshes:
        return bpy.data.meshes[name]
    mesh = modillion().copy()
    mesh.name = name
    coords = np.empty(len(mesh.vertices) * 3, dtype=np.float32)
    mesh.vertices.foreach_get("co", coords)
    coords = coords.reshape(-1, 3)
    coords[:, 2] -= SLOPE * coords[:, 0] * (1 if side == "right" else -1)
    mesh.vertices.foreach_set("co", coords.ravel())
    mesh.update()
    return mesh


def place_raking_modillions(centres, w):
    floor = Z0 + SIMA_BASE_UP
    for i, x in enumerate(centres):
        if roof_line(x) + w < floor - 0.10:
            continue
        mesh = modillion() if abs(x) < 1e-3 else sheared_modillion("right" if x > 0 else "left")
        kit.place(mesh, COLLECTION, rake_run(x, ENTABLATURE["modillion_out"], w), name=f"modillion_rake_{i}")


def clip_half_plane(polygon, a, b, c):
    """Keep the part of a convex polygon where a x + b z <= c."""
    result = []
    for p, q in zip(polygon, polygon[1:] + polygon[:1]):
        dp, dq = a * p[0] + b * p[1] - c, a * q[0] + b * q[1] - c
        if dp <= 0:
            result.append(p)
        if (dp < 0 < dq) or (dq < 0 < dp):
            t = dp / (dp - dq)
            result.append((p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t))
    return [p for p, q in zip(result, result[1:] + result[:1]) if math.dist(p, q) > 1e-4]


def inset_convex(polygon, distance):
    count, lines = len(polygon), []
    for p, q in zip(polygon, polygon[1:] + polygon[:1]):
        length = math.dist(p, q)
        nx, nz = -(q[1] - p[1]) / length, (q[0] - p[0]) / length
        lines.append((nx, nz, nx * p[0] + nz * p[1] + distance))
    result = []
    for i in range(count):
        (a, b, c), (d, e, f) = lines[i - 1], lines[i]
        det = a * e - b * d
        result.append(((c * e - b * f) / det, (a * f - c * d) / det))
    return result


def inside_convex(polygon, x, z, margin):
    for p, q in zip(polygon, polygon[1:] + polygon[:1]):
        length = math.dist(p, q)
        if ((q[0] - p[0]) * (z - p[1]) - (q[1] - p[1]) * (x - p[0])) / length < margin:
            return False
    return True


def cramp_holes(polygon, count, rng):
    xs, zs = [p[0] for p in polygon], [p[1] for p in polygon]
    holes = []
    for _ in range(count * 6):
        if len(holes) == count:
            break
        half = rng.choice([0.022, 0.028, 0.032, 0.036, 0.055])
        x, z = rng.uniform(min(xs), max(xs)), rng.uniform(min(zs), max(zs))
        clear = all(math.hypot(x - a, z - b) > 0.16 for a, b, _ in holes)
        if clear and inside_convex(polygon, x, z, half * 1.5 + 0.05):
            holes.append((x, z, half))
    return holes


def tilted_square(x, z, half, angle):
    c, s = half * math.cos(angle), half * math.sin(angle)
    return [(x - c + s, z - s - c), (x + c + s, z + s - c), (x + c - s, z + s + c), (x - c - s, z - s + c)]


def ashlar_block(mb, place, polygon, rng, bevel=0.012, hole_count=0):
    inner = inset_convex(polygon, bevel)
    shift = (rng.uniform(0, 3), rng.uniform(0, 3))
    face_depth = rng.uniform(0.0, 0.008)
    for i in range(len(polygon)):
        j = (i + 1) % len(polygon)
        flat = [polygon[i], polygon[j], inner[j], inner[i]]
        depths = [0.03, 0.03, face_depth, face_depth]
        mb.face([place(x, z, d) for (x, z), d in zip(flat, depths)], [(x + shift[0], z + shift[1]) for x, z in flat], MARBLE)
    squares = [tilted_square(x, z, h, rng.uniform(-0.25, 0.25)) for x, z, h in cramp_holes(inner, hole_count, rng)]
    front = [place(x, z, face_depth) for x, z in inner]
    mb.polygon(front, MARBLE, holes=[[place(x, z, face_depth) for x, z in sq] for sq in squares], x_dir=(1, 0, 0), uv_offset=shift)
    for square in squares:
        pocket(mb, place, square, face_depth, 0.09)


def pocket(mb, place, loop, top, depth):
    for p, q in zip(loop, loop[1:] + loop[:1]):
        points = [place(*p, top), place(*q, top), place(*q, top + depth), place(*p, top + depth)]
        width = math.dist(p, q)
        mb.face(points, [(0, 0), (width, 0), (width, depth), (0, depth)], MARBLE)
    mb.face([place(*p, top + depth) for p in loop], loop, "void_dark")


def build_tympanum(rng):
    mb = kit.MeshBuilder("portico_tympanum")
    y = FACE_Y - TYMPANUM_OUT
    place = lambda x, z, depth: Vector((x, y + depth, z))
    profile, _ = rake_profile()
    base = Z0 + SIMA_BASE_UP + 0.005
    apex = dims.Z_PEDIMENT_APEX + profile[0][1] + 0.03
    courses = [0.0, 0.92, 1.98, 2.86, 3.98, 5.02, apex - base]
    offsets = [0.0, 1.45, 0.55, 1.75, 0.35, 0.0]
    lengths = [3.35, 2.95, 3.70, 2.75, 2.45, 3.0]
    for low, high, offset, length in zip(courses, courses[1:], offsets, lengths):
        reach = (apex - base - low) / SLOPE
        joints = [offset + length * k + rng.uniform(-0.25, 0.25) for k in range(-9, 10)]
        joints = [-reach - 1] + [j for j in joints if abs(j) < reach - 1.6] + [reach + 1]
        for a, b in zip(joints, joints[1:]):
            block = [(a, base + low), (b, base + low), (b, base + high), (a, base + high)]
            block = clip_half_plane(block, SLOPE, 1, apex)
            block = clip_half_plane(block, -SLOPE, 1, apex)
            if len(block) > 2:
                area = abs(sum(p[0] * q[1] - q[0] * p[1] for p, q in zip(block, block[1:] + block[:1]))) / 2
                ashlar_block(mb, place, block, rng, hole_count=round(area * rng.uniform(2.2, 3.6)))
    mb.to_object(COLLECTION)


SEVERAN_LINES = (
    "IMP·CAES·SEPTIMIVS·SEVERVS·PIVS·PERTINAX·ARABICVS·PARTHICVS·MAXIMVS·PONT·MAX·TRIB·POT·XI·COS·III·P·P·PROCOS",
    "ET·IMP·CAES·M·AVRELIVS·ANTONINVS·PIVS·FELIX·AVG·TRIB·POTEST·V·COS·PROCOS·PANTHEVM·VETVSTATE·CORRVPTVM·CVM·OMNI·CVLTV·RESTITVERVNT",
)


def text_outlines(text, spacing, resolution):
    curve = bpy.data.curves.new("outline", "FONT")
    curve.body, curve.align_x, curve.fill_mode = text, "CENTER", "NONE"
    curve.font = bpy.data.fonts.load(FONT, check_existing=True)
    curve.space_character, curve.resolution_u = spacing, resolution
    holder = bpy.data.objects.new("outline", curve)
    bpy.context.scene.collection.objects.link(holder)
    bpy.context.view_layer.update()
    mesh = bpy.data.meshes.new_from_object(holder.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    loops = chain_edges([tuple(e.vertices) for e in mesh.edges], [(v.co.x, v.co.y) for v in mesh.vertices])
    bpy.data.objects.remove(holder)
    bpy.data.curves.remove(curve)
    bpy.data.meshes.remove(mesh)
    return loops


def chain_edges(edges, points):
    links = {}
    for a, b in edges:
        links.setdefault(a, []).append(b)
        links.setdefault(b, []).append(a)
    loops, seen = [], set()
    for start in links:
        if start in seen:
            continue
        loop, previous, current = [], None, start
        while current not in seen:
            seen.add(current)
            loop.append(points[current])
            following = [n for n in links[current] if n != previous and n not in seen]
            previous, current = current, following[0] if following else start
        loops.append(clean_loop(loop))
    return [loop for loop in loops if len(loop) > 2]


def clean_loop(loop):
    return [p for p, q in zip(loop, loop[1:] + loop[:1]) if math.dist(p, q) > 1e-4]


def signed_area(loop):
    return sum(p[0] * q[1] - q[0] * p[1] for p, q in zip(loop, loop[1:] + loop[:1])) / 2


def contains(loop, point):
    x, y, inside = *point, False
    for (x0, y0), (x1, y1) in zip(loop, loop[1:] + loop[:1]):
        if (y0 > y) != (y1 > y) and x < x0 + (y - y0) * (x1 - x0) / (y1 - y0):
            inside = not inside
    return inside


def glyphs(text, cap_height, width, stretch=1.0, resolution=3):
    """Letters as (outer loop, counters) in metres, centred on x = 0 with the baseline at 0."""

    def extent(loops):
        xs = [p[0] for loop in loops for p in loop]
        return min(xs), max(xs)

    sample = [p[1] for loop in text_outlines("E", 1.0, resolution) for p in loop]
    scale = cap_height / (max(sample) - min(sample))
    spans = [np.diff(extent(text_outlines(text, spacing, resolution)))[0] * scale * stretch for spacing in (1.0, 1.5)]
    spacing = 1.0 + 0.5 * (width - spans[0]) / (spans[1] - spans[0])
    loops = text_outlines(text, max(spacing, 0.7), resolution)
    low, high = extent(loops)
    centre = (low + high) / 2
    loops = [[((x - centre) * scale * stretch, y * scale) for x, y in loop] for loop in loops]
    parents = [[k for k, other in enumerate(loops) if k != i and contains(other, loop[0])] for i, loop in enumerate(loops)]
    letters = []
    for i, loop in enumerate(loops):
        if len(parents[i]) % 2 == 0:
            counters = [loops[k][::-1] if signed_area(loops[k]) > 0 else loops[k] for k in range(len(loops)) if parents[k] == [i]]
            letters.append((loop if signed_area(loop) > 0 else loop[::-1], counters))
    return sorted((pointed_stop(letter, cap_height) for letter in letters), key=lambda g: min(p[0] for p in g[0]))


def pointed_stop(letter, cap_height):
    outer, _ = letter
    xs, ys = [p[0] for p in outer], [p[1] for p in outer]
    if max(ys) - min(ys) > 0.4 * cap_height:
        return letter
    x, r = (min(xs) + max(xs)) / 2, 0.095 * cap_height
    y = 0.52 * cap_height
    return [(x - r, y - 0.7 * r), (x + r, y - 0.7 * r), (x, y + 1.1 * r)], []


def engraved_line(mb, low, high, text, half, cap_height=0.165, depth=0.018):
    """Fascia band between two profile points with the letters cut into it."""
    out, bottom, top = low[0], low[1], high[1]
    baseline = bottom + (top - bottom - cap_height) / 2
    letters = glyphs(text, cap_height, 25.0, resolution=2)
    letters = [([(x, y + baseline) for x, y in outer], [[(x, y + baseline) for x, y in c] for c in counters]) for outer, counters in letters]
    cells, edge = [[]], -half
    for letter in letters:
        left = min(p[0] for p in letter[0])
        if cells[-1] and left > max(p[0] for g in cells[-1] for p in g[0]) + 0.004:
            cells.append([])
        cells[-1].append(letter)
    for i, cell in enumerate(cells):
        right = max(p[0] for g in cell for p in g[0])
        following = half if i == len(cells) - 1 else (right + min(p[0] for g in cells[i + 1] for p in g[0])) / 2
        frame = [(edge, bottom), (following, bottom), (following, top), (edge, top)]
        flat_polygon(mb, frame, [outer for outer, _ in cell], out)
        edge = following
    for outer, counters in letters:
        flat_polygon(mb, outer, counters, out - depth)
        for loop in [outer, *counters]:
            letter_sides(mb, loop[::-1], out - depth, out, MARBLE)
        for counter in counters:
            flat_polygon(mb, counter[::-1], [], out)


def flat_polygon(mb, outer, holes, out, mat=MARBLE):
    size = kit.SIZE_M[mat]
    near_origin = (-size * round(outer[0][0] / size), -size * round((Z0 + outer[0][1]) / size))
    points, inner = [front_run(x, out, u) for x, u in outer], [[front_run(x, out, u) for x, u in h] for h in holes]
    mb.polygon(points, mat, holes=inner, x_dir=(1, 0, 0), uv_offset=near_origin)


def letter_sides(mb, loop, back, front, mat):
    run = 0.0
    for p, q in zip(loop, loop[1:] + loop[:1]):
        step = math.dist(p, q)
        points = [front_run(p[0], back, p[1]), front_run(q[0], back, q[1]), front_run(q[0], front, q[1]), front_run(p[0], front, p[1])]
        mb.face(points, [(run, 0), (run + step, 0), (run + step, front - back), (run, front - back)], mat)
        run += step


def build_inscription():
    mb = kit.MeshBuilder("portico_inscription")
    cap_height = 0.70
    baseline = ENTABLATURE["frieze"][0][1] + 0.15
    for outer, counters in glyphs(dims.PORTICO_INSCRIPTION, cap_height, 21.4, stretch=1.12):
        outer = [(x, y + baseline) for x, y in outer]
        counters = [[(x, y + baseline) for x, y in c] for c in counters]
        flat_polygon(mb, outer, counters, 0.05, "bronze_patina")
        for loop in [outer, *counters]:
            letter_sides(mb, loop, -0.01, 0.05, "bronze_patina")
    mb.to_object(COLLECTION)


def soffit_beam(mb, run, start, stop, axes, rng):
    """Underside of an architrave with a sunk panel between neighbouring columns."""
    place = lambda s, t, depth: run(s, t, depth)
    cuts = [start, *axes, stop]
    for a, b in zip(cuts, cuts[1:]):
        shift = (rng.uniform(0, 3), rng.uniform(0, 3))
        if b - a < 2.6:
            stepped_panel(mb, place, [(a, b, -BEAM, 0, 0.0)], MARBLE, shift)
            continue
        clear_a = 1.15 if a in axes else 0.45
        clear_b = 1.15 if b in axes else 0.45
        rects = [(a, b, -BEAM, 0, 0.0)]
        for inset, depth in ((0.0, 0.0), (0.0, 0.025), (0.05, 0.025), (0.09, 0.07)):
            edge = inset + (0.002 if depth else 0.0)
            rects.append((a + clear_a + edge, b - clear_b - edge, -BEAM + 0.34 + edge, -0.34 - edge, depth))
        stepped_panel(mb, place, rects, MARBLE, shift)


def build_architrave_soffits(rng):
    mb = kit.MeshBuilder("portico_soffits")
    soffit_beam(mb, front_run, -FACE_X, FACE_X, dims.COLUMN_X_FRONT, rng)
    axes = dims.COLUMN_Y_INNER
    for x_face in (FACE_X, INNER_ROW_X + BEAM / 2):
        soffit_beam(mb, right_run(x_face), INNER_FACE_Y, SEAM_Y, axes, rng)
        soffit_beam(mb, left_run(-x_face), -SEAM_Y, -INNER_FACE_Y, [-y for y in reversed(axes)], rng)
    mb.to_object(COLLECTION)


def build_inner_architraves(rng):
    mb = kit.MeshBuilder("portico_inner_architraves")
    profile = ENTABLATURE["architrave"][:-1] + [(-BRICK_SETBACK - 0.02, ENTABLATURE["architrave"][-1][1])]
    inner, outer, flank = INNER_ROW_X - BEAM / 2, INNER_ROW_X + BEAM / 2, FACE_X - BEAM
    for a, b in ((-flank, -outer), (-inner, inner), (outer, flank)):
        joints = [x for x in dims.COLUMN_X_FRONT if a + 1 < x < b - 1]
        course(mb, back_run(INNER_FACE_Y), profile, [mitre_out(a, 1), *joints, mitre_out(b, -1)], rng)
    for x_face in (-inner, outer, -flank):
        course(mb, right_run(x_face), profile, [mitre_out(INNER_FACE_Y, 1), *dims.COLUMN_Y_INNER, SEAM_Y], rng)
        course(mb, left_run(-x_face), profile, [-SEAM_Y, *(-y for y in reversed(dims.COLUMN_Y_INNER)), mitre_out(-INNER_FACE_Y, -1)], rng)
    mb.to_object(COLLECTION)


def wall_arches():
    return [(-45.93, 1.60, 17.35), (-41.20, 1.60, 17.35), (-36.95, 1.20, 17.35)]


def arch_ring(mb, mapping, xc, z_spring, radius, thickness, proud):
    segments = 28
    angles = np.linspace(0, math.pi, segments + 1)
    radii = [(radius, 0.0), (radius, proud), (radius + thickness, proud), (radius + thickness, 0.0)]
    points = [[mapping(xc + r * math.cos(t), z_spring + r * math.sin(t), d) for t in angles] for r, d in radii]
    along = np.asarray(angles) * (radius + thickness / 2)
    across = [-proud, 0.0, thickness, thickness + proud]
    us = [[a] * (segments + 1) for a in across]
    vs = [list(along) for _ in across]
    mb.grid(points, us, vs, BRICK, flip=True)


def build_brick_walls(rng):
    mb = kit.MeshBuilder("portico_brick_walls")
    base = Z0 + ENTABLATURE["architrave"][-1][1]
    front = INNER_FACE_Y - BRICK_SETBACK
    side = FACE_X - BEAM + BRICK_SETBACK
    near, far = INNER_ROW_X - BEAM / 2 + BRICK_SETBACK, INNER_ROW_X + BEAM / 2 - BRICK_SETBACK
    gable = [(side, base), (-side, base), (-side, roof_line(side)), (0, roof_line(0)), (side, roof_line(side))]
    mb.polygon([(x, front, z) for x, z in gable], BRICK, x_dir=(-1, 0, 0))
    for x, face in ((side, "left"), (-side, "right"), (near, "left"), (-near, "right"), (far, "right"), (-far, "left")):
        sign = -1 if face == "left" else 1
        out = -1 if face == "left" else 1
        solid = abs(x) == side
        mapping = lambda s, z, d=0.0, x=x, sign=sign, out=out: Vector((x + out * d, sign * s, z))
        s0, s1 = sorted((sign * front, sign * SEAM_Y))
        holes = [] if solid else [kit.Arch(sign * y, r, base + 0.30, z, 28) for y, r, z in wall_arches()]
        mb.wall(mapping, s0, s1, base, roof_line(x) - 0.003, BRICK, holes, dx=4.0, uv_offset=(rng.uniform(0, 2), 0))
        for hole in holes:
            arch_ring(mb, mapping, hole.xc, hole.z_spring, hole.r, 0.58, 0.02)
    for sign in (1, -1):
        for y, r, z in wall_arches():
            hole = kit.Arch(y, r, base + 0.30, z, 28)
            outer = lambda s, h, sign=sign: Vector((sign * far, s, h))
            inner = lambda s, h, sign=sign: Vector((sign * near, s, h))
            mb.reveal(hole, outer, inner, far - near, BRICK, flip=sign < 0)
    mb.to_object(COLLECTION)


def beam(mb, start, stop, width, depth, rng, segments=3, up=(0, 0, 1), wear=0.008, mat=WOOD):
    """Hewn timber with chamfered arrises, grain along its length."""
    start, stop = Vector(start), Vector(stop)
    along = (stop - start).normalized()
    side = along.cross(Vector(up)).normalized()
    top = side.cross(along)
    w, h, c = width / 2, depth / 2, min(width, depth) * 0.09
    section = [(-w + c, -h), (w - c, -h), (w, -h + c), (w, h - c), (w - c, h), (-w + c, h), (-w, h - c), (-w, -h + c)]
    girth = kit._cumulative(section + section[:1])
    length = (stop - start).length
    rings = []
    for k in range(segments + 1):
        centre = start + (stop - start) * k / segments
        ring = [centre + side * (a + rng.uniform(-wear, wear)) + top * (b + rng.uniform(-wear, wear)) for a, b in section]
        rings.append(ring + ring[:1])
    points = [[ring[j] for ring in rings] for j in range(9)]
    shift_u, shift_v = rng.uniform(0, 2), rng.uniform(0, 2)
    mb.grid(points, np.linspace(0, length, segments + 1) + shift_u, np.asarray(girth) + shift_v, mat)
    for ring, flip in ((rings[0][:-1], True), (rings[-1][:-1], False)):
        mb.face(ring, [(b * 0.6 + shift_u, a + shift_v) for a, b in section], mat, flip=not flip)


def under_roof(x, distance):
    """Point below the roof line, measured square to the slope."""
    side = 1 if x >= 0 else -1
    return x - side * PITCH_SIN * distance, roof_line(x) - PITCH_COS * distance


def slope_beam(mb, x0, x1, distance, width, depth, rng, segments, y=0.0):
    (xa, za), (xb, zb) = under_roof(x0, distance + depth / 2), under_roof(x1, distance + depth / 2)
    beam(mb, (xa, y, za), (xb, y, zb), width, depth, rng, segments)


def nave_truss_mesh(rng):
    mb = kit.MeshBuilder("portico_truss_nave")
    principal = RAFTER_D + PURLIN_D
    wall = INNER_ROW_X - BEAM / 2 + BRICK_SETBACK
    tie_z = roof_line(wall) - (principal + PRINCIPAL_D) / PITCH_COS - 0.20
    beam(mb, (-wall - 0.35, 0, tie_z), (wall + 0.35, 0, tie_z), 0.30, 0.38, rng, 8)
    for side in (-1, 1):
        slope_beam(mb, side * (wall + 0.25), side * 0.16, principal, 0.26, PRINCIPAL_D, rng, 5)
        foot, head = 0.20, 3.25
        beam(mb, (side * foot, 0, tie_z + 0.42), (side * head, 0, under_roof(side * head, principal + PRINCIPAL_D)[1] + 0.04), 0.20, 0.22, rng, 3)
        beam(mb, (side * (wall + 0.35), 0, tie_z - 0.32), (side * (wall - 0.95), 0, tie_z - 0.32), 0.28, 0.24, rng, 2)
    post_top = roof_line(0) - (principal + 0.02) / PITCH_COS
    beam(mb, (0, 0, tie_z + 0.24), (0, 0, post_top), 0.28, 0.30, rng, 4, up=(0, 1, 0))
    for z0, z1, half in ((tie_z - 0.215, tie_z - 0.195, 0.05), (tie_z - 0.2, tie_z + 0.72, 0.05)):
        for y0, y1 in ((-0.178, -0.158), (0.158, 0.178)) if z1 - z0 > 0.1 else ((-0.178, 0.178),):
            mb.box(-half, half, y0, y1, z0, z1, "bronze_patina")
    return mb.to_mesh()


def aisle_truss_mesh(rng):
    mb = kit.MeshBuilder("portico_truss_aisle")
    principal = RAFTER_D + PURLIN_D
    inner = INNER_ROW_X + BEAM / 2 - BRICK_SETBACK
    outer = FACE_X - BEAM + BRICK_SETBACK
    tie_z = roof_line(outer) - (principal + PRINCIPAL_D) / PITCH_COS - 0.18
    beam(mb, (inner - 0.30, 0, tie_z), (outer + 0.30, 0, tie_z), 0.28, 0.34, rng, 6)
    slope_beam(mb, inner - 0.25, outer + 0.25, principal, 0.26, PRINCIPAL_D, rng, 5)
    post = 11.6
    beam(mb, (post, 0, tie_z + 0.16), (post, 0, under_roof(post, principal + PRINCIPAL_D)[1] + 0.05), 0.22, 0.24, rng, 2, up=(0, 1, 0))
    beam(mb, (post - 0.12, 0, tie_z + 0.30), (9.2, 0, under_roof(9.2, principal + PRINCIPAL_D)[1] + 0.04), 0.18, 0.20, rng, 3)
    return mb.to_mesh()


def build_trusses(rng):
    nave, aisle = nave_truss_mesh(rng), aisle_truss_mesh(rng)
    for i, y in enumerate((-46.35, -43.75, -41.20, -38.65, -36.10)):
        kit.place(nave, COLLECTION, (0, y, 0), math.pi * (i % 2), name=f"truss_nave_{i}")
    for i, y in enumerate((-43.56, -38.95, -34.55)):
        for side in (0, 1):
            kit.place(aisle, COLLECTION, (0, y, 0), math.pi * side, name=f"truss_aisle_{i}_{side}")


def build_purlins(rng):
    mb = kit.MeshBuilder("portico_purlins")
    y0, y1 = INNER_FACE_Y - BRICK_SETBACK - 0.05, WALL_Y - 0.01
    for x in (2.15, 4.25, 9.15, 11.15, 13.15):
        for side in (-1, 1):
            px, pz = under_roof(side * x, RAFTER_D + PURLIN_D / 2)
            beam(mb, (px, y0, pz), (px, y1, pz), 0.20, PURLIN_D, rng, 7, up=(side * PITCH_SIN, 0, PITCH_COS))
    ridge = roof_line(0) - RAFTER_D / PITCH_COS - 0.15
    beam(mb, (0, y0, ridge), (0, y1, ridge), 0.24, 0.30, rng, 7)
    mb.to_object(COLLECTION)


def rafter_mesh(name, x0, x1, segments, rng):
    mb = kit.MeshBuilder(name)
    slope_beam(mb, x0, x1, 0.0, 0.115, RAFTER_D, rng, segments)
    return mb.to_mesh()


def build_rafters(rng):
    full = rafter_mesh("portico_rafter", 0.05, FACE_X + LIP - 0.45, 8, rng)
    tail = rafter_mesh("portico_rafter_tail", FACE_X + 0.15, EAVE_X - 0.10, 2, rng)
    ys = np.linspace(INNER_FACE_Y + 0.20, WALL_Y - 0.25, 24)
    for i, y in enumerate(ys):
        kit.place(full, COLLECTION, (0, y, 0), 0, name=f"rafter_right_{i}")
        kit.place(full, COLLECTION, (0, y, 0), math.pi, name=f"rafter_left_{i}")
    step = ys[1] - ys[0]
    corner = [ys[0] - step * k for k in range(1, 5) if ys[0] - step * k > VERGE_Y + 0.1]
    for y in [*corner, *ys]:
        if not any(a - 0.1 < y < b + 0.1 for a, b in RUIN_BLOCKS_Y):
            kit.place(tail, COLLECTION, (0, y, 0), 0, name=f"rafter_tail_{y:.2f}")


def build_boards(rng):
    """Boards under the tiles, seen from below. The left slope is the same mesh turned by 180 degrees."""
    mb = kit.MeshBuilder("portico_boards")
    middle = (VERGE_Y + WALL_Y) / 2
    y0, y1 = VERGE_Y - middle, WALL_Y - middle
    reach = EAVE_X / PITCH_COS
    lift = 0.006
    place = lambda s, t, depth: Vector((t * PITCH_COS, s, roof_line(t * PITCH_COS) + lift + depth))
    count = round(reach / 0.245)
    for i in range(count):
        t0, t1 = reach * i / count, reach * (i + 1) / count
        cuts = spread(y0, y1, 4.2, rng, 0.3)
        for a, b in zip(cuts, cuts[1:]):
            drop = rng.uniform(0.0, 0.003)
            rects = [(a, b, t0, t1, 0.012), (a + 0.004, b - 0.004, t0 + 0.005, t1 - 0.005, drop)]
            stepped_panel(mb, place, rects, WOOD, (rng.uniform(0, 2), rng.uniform(0, 2)))
    mesh = mb.to_mesh()
    kit.place(mesh, COLLECTION, (0, middle, 0), 0, name="boards_right")
    kit.place(mesh, COLLECTION, (0, middle, 0), math.pi, name="boards_left")


def tile_point(s, t, height):
    """t climbs the right-hand slope from the eave; height is square to the slope above the tile bed."""
    x = EAVE_X + 0.07 - t * PITCH_COS + height * PITCH_SIN
    z = roof_line(EAVE_X + 0.07) + t * PITCH_SIN + 0.048 + height * PITCH_COS
    return Vector((x, s, z))


def tile_section():
    """(s, height) across one pitch: half-round cover tile, then the flat pan."""
    radius, centre = 0.095, 0.105
    arc = [(centre - radius * math.cos(math.pi * k / 7), 0.92 * radius * math.sin(math.pi * k / 7)) for k in range(8)]
    return [*arc, (TILE_PITCH + 0.01, 0.0)]


def tile_module_mesh(rng):
    mb = kit.MeshBuilder("portico_roof_tiles")
    section = tile_section()
    slope_length = (EAVE_X + 0.07) / PITCH_COS
    courses = math.ceil((slope_length - 0.10) / TILE_COURSE)
    u_shift, v_shift = 0.06, 0.36
    for column in range(round(TILE_MODULE / TILE_PITCH)):
        s0 = column * TILE_PITCH
        us, below = [s0 + s + u_shift for s, _ in section], None
        for k in range(courses):
            slip, tilt = rng.uniform(-0.012, 0.012) if k else 0.0, rng.uniform(-0.004, 0.004)
            t0, t1 = k * TILE_COURSE + slip, min((k + 1) * TILE_COURSE + 0.012, slope_length)
            foot, head = ([tile_point(s0 + s, t, h + lift + tilt * (h > 0)) for s, h in section] for t, lift in ((t0, 0.022), (t1, 0.0)))
            mb.grid([foot, head], us, [t0 + v_shift, t1 + v_shift], TILE)
            below = below or [tile_point(s0 + s, 0.0, 0.0) for s, _ in section]
            lip = [0.0] * len(us), [(a - b).length for a, b in zip(foot, below)]
            mb.grid([below, foot], us, np.asarray(lip) + v_shift, TILE)
            below = head
    return mb.to_mesh(smooth_angle=40)


def build_tiles(rng):
    mesh = tile_module_mesh(rng)
    for k in range(round((WALL_Y - VERGE_Y) / TILE_MODULE)):
        y = VERGE_Y + TILE_MODULE * k
        kit.place(mesh, COLLECTION, (0, y, 0), 0, name=f"tiles_right_{k}")
        kit.place(mesh, COLLECTION, (0, y + TILE_MODULE, 0), math.pi, name=f"tiles_left_{k}")


def build_ridge(rng):
    mb = kit.MeshBuilder("portico_ridge")
    length, radius = 0.46, 0.155
    count = round((WALL_Y - VERGE_Y) / 0.40)
    step = (WALL_Y - VERGE_Y) / count
    base = roof_line(0) + 0.045
    for k in range(count):
        y0 = VERGE_Y - 0.015 + k * step
        y1 = min(y0 + length, WALL_Y)
        rows = []
        for y, r in ((y0, radius + 0.022), (y1, radius)):
            rows.append([Vector((r * math.cos(a), y, base + r * 0.95 * math.sin(a))) for a in np.linspace(math.pi, 0, 11)])
        arc = np.linspace(0.07, 0.26, 11) + TILE_PITCH * rng.randrange(8)
        shift = 0.36 + TILE_COURSE * rng.randrange(6)
        mb.grid(rows, arc, [shift, shift + y1 - y0], TILE)
        if k == 0:
            face = rows[0]
            mb.face(face, [(p.x, p.z - base) for p in face], TILE)
        else:
            lip = [Vector((p.x * radius / (radius + 0.022), p.y, base + (p.z - base) * radius / (radius + 0.022))) for p in rows[0]]
            mb.grid([lip, rows[0]], arc, [shift, shift + 0.022], TILE)
    mb.to_object(COLLECTION, smooth_angle=40)


def build_roof_edges(rng):
    """Verge strips over the sima, the light eaves boards and the lead flashing against the block."""
    mb = kit.MeshBuilder("portico_roof_edges")
    low, high = 0.006, 0.075
    for side in (-1, 1):
        eave = side * (EAVE_X + 0.068)
        for y, front in ((VERGE_Y, True), (WALL_Y - 0.004, False)):
            quad = [(0, low), (eave, low), (eave, high), (0, high)]
            points = [Vector((x, y + (0.012 if front and dz == high else 0.0), roof_line(x) + dz)) for x, dz in quad]
            uvs = [(abs(x) / PITCH_COS, dz) for x, dz in quad]
            mb.face(points, uvs, TILE, flip=(side < 0) == front)
        for k, (a, b) in enumerate(zip(*(lambda c: (c, c[1:]))(spread(VERGE_Y, WALL_Y, 2.8, rng)))):
            inner, outer = EAVE_X, EAVE_X + 0.045
            top = roof_line(EAVE_X) + 0.03
            x0, x1 = sorted((side * inner, side * outer))
            mb.box(x0, x1, a + 0.003, b - 0.003, top - 0.15, top, LEAD)
        inner, outer, y0, y1 = side * (EAVE_X + 0.040), side * (EAVE_X + 0.070), VERGE_Y, WALL_Y
        under = [(inner, y0), (inner, y1), (outer, y1), (outer, y0)]
        z = roof_line(EAVE_X + 0.07) + 0.048
        mb.face([Vector((x, y, z)) for x, y in under], [(y, x) for x, y in under], TILE, flip=side < 0)
    for side in (-1, 1):
        profile = [(0.0, 0.21), (0.012, 0.21), (0.03, 0.155), (0.17, 0.148)]
        rows = [[Vector((side * x, WALL_Y - o, roof_line(x) + dz)) for x in np.linspace(0, FACE_X, 9)] for o, dz in profile]
        mb.grid(rows, np.linspace(0, FACE_X / PITCH_COS, 9), kit._cumulative(profile), LEAD, flip=side > 0)
    mb.to_object(COLLECTION)


def build():
    rng = random.Random(125)
    build_steps(rng)
    build_paving(rng)
    build_columns()
    build_architrave_and_frieze(rng)
    build_front_cornice(rng)
    build_left_cornice(rng)
    build_right_cornice(rng)
    build_raking_cornice(rng)
    build_tympanum(rng)
    build_inscription()
    build_architrave_soffits(rng)
    build_inner_architraves(rng)
    build_brick_walls(rng)
    build_trusses(rng)
    build_purlins(rng)
    build_rafters(rng)
    build_boards(rng)
    build_tiles(rng)
    build_ridge(rng)
    build_roof_edges(rng)
