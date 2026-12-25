"""Tools shared by the fittings: placing, finishing, sculptures, pictures, lettering, plane curves, boards and mouldings.

Flat work lies in the plane y = 0 with its front toward -Y. Bay plan coordinates are those of cladding: x to the viewer's right,
y away from the rotunda centre. Wall coordinates: s to the right, z up, d toward the viewer.
"""

import math
from contextlib import contextmanager

import bpy
import numpy as np
from mathutils import Matrix, Vector

import dims as D
import kit
from parts import cladding

FONTS = "C:/Windows/Fonts/"
SMOOTH_ANGLE = 42.0
PRINT_LIFT = 0.0015


def at(x=0.0, y=0.0, z=0.0, turn=0.0, tilt=0.0, roll=0.0, scale=1.0):
    """Placement matrix: roll in the ornament plane, then tilt backward about X, then turn about Z, in degrees."""
    spin = Matrix.Rotation(math.radians(turn), 4, "Z") @ Matrix.Rotation(math.radians(tilt), 4, "X")
    return Matrix.Translation((x, y, z)) @ spin @ Matrix.Rotation(math.radians(-roll), 4, "Y") @ Matrix.Scale(scale, 4)


@contextmanager
def moved(mb, matrix):
    first = len(mb.verts)
    yield mb
    mb.verts[first:] = [tuple(matrix @ Vector(v)) for v in mb.verts[first:]]


@contextmanager
def mirrored(mb):
    """Everything built inside appears a second time, mirrored in the plane x = 0."""
    first_vert, first_face, first_uv = len(mb.verts), len(mb.faces), len(mb.uvs)
    yield mb
    shift = len(mb.verts) - first_vert
    mb.verts.extend((-x, y, z) for x, y, z in mb.verts[first_vert:])
    uv = first_uv
    for index in range(first_face, len(mb.faces)):
        face = mb.faces[index]
        corner_uvs = mb.uvs[uv:uv + len(face)]
        uv += len(face)
        mb.faces.append([v + shift for v in reversed(face)])
        mb.uvs.extend(reversed(corner_uvs))
        mb.face_slots.append(mb.face_slots[index])


def finish(mb, smooth_angle=SMOOTH_ANGLE):
    """Mesh whose shading normals follow the large faces: bevels catch the light and flat faces stay flat."""
    raw = mb.to_mesh(smooth_angle)
    raw.name = f"{mb.name}_raw"
    temp = bpy.data.objects.new(raw.name, raw)
    bpy.context.scene.collection.objects.link(temp)
    modifier = temp.modifiers.new("Weighted", "WEIGHTED_NORMAL")
    modifier.mode, modifier.keep_sharp = "FACE_AREA", True
    bpy.context.view_layer.update()
    mesh = bpy.data.meshes.new_from_object(temp.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    bpy.data.objects.remove(temp)
    bpy.data.meshes.remove(raw)
    mesh.name = mb.name
    return mesh


def put_in_bay(collection, mesh, azimuth, plan=(0.0, 0.0), z=0.0, front=(0, -1), lean=0.0, roll=0.0, name=None):
    """Places a template whose front is -Y so that it looks along the plan direction front of the bay at azimuth.

    lean tips the top toward the viewer, roll turns it clockwise in its own plane, in degrees."""
    x, y = cladding.world(azimuth, plan)
    turn = math.radians(azimuth - 180) + math.atan2(front[1], front[0]) + math.pi / 2
    obj = kit.place(mesh, collection, (x, y, z), turn, name=name)
    if lean or roll:
        spin = Matrix.Rotation(turn, 4, "Z") @ Matrix.Rotation(math.radians(lean), 4, "X") @ Matrix.Rotation(math.radians(roll), 4, "Y")
        obj.rotation_euler = spin.to_euler()
    return obj


def on_exedra_wall(degrees, d=0.0):
    """Bay plan point d in front of the semicircular exedra wall, degrees to the viewer's right, and the direction in which the wall looks."""
    point = cladding.on_circle(D.EXEDRA_SEMICIRCLE_R - d, degrees, D.EXEDRA_SEMICIRCLE_CENTRE_R)
    return point, Vector((0.0, D.EXEDRA_SEMICIRCLE_CENTRE_R)) - point


def three_sides(half, front, back):
    """Path round the front and the two sides of a block that stands against a wall."""
    return cladding.PlanPath([(-half, back), (-half, front), (half, front), (half, back)])


def sculpture(name, mat, height=None, widest=None):
    """Mesh Fit_<name> of a sculpture of the shared pipeline, or None while its file is missing. widest limits its breadth."""
    path = kit.ROOT / "sculpts" / f"{name}.npz"
    if not path.exists():
        print(f"MISSING SCULPT {name}", flush=True)
        return None
    if widest:
        size = np.ptp(np.load(path)["positions"], axis=0)
        height = min(height, float(widest * size[2] / size[0]))
    mesh = kit.sculpt_mesh(name, mat, height)
    mesh.name = f"Fit_{name}"
    return mesh


def picture(mb, surface, rect, d, mat, crop=(0.0, 1.0, 0.0, 1.0)):
    """Registered picture on a wall. crop: (u0, u1, v0, v1) of the image; u0 > u1 mirrors it."""
    s0, s1, z0, z1 = rect
    ss = np.linspace(s0, s1, surface.columns(s1 - s0) + 1)
    u0, u1, v0, v1 = crop
    mb.grid([[surface.point(s, z, d) for s in ss] for z in (z0, z1)], np.linspace(u0, u1, len(ss)), [v0, v1], mat)


def run_length(points):
    steps = np.linalg.norm(np.diff(np.asarray(points, float), axis=0), axis=1)
    return np.concatenate([[0.0], np.cumsum(steps)])


def curve(points, per_span=6):
    """Catmull-Rom curve through 2D or 3D points."""
    pts = [np.array(p, float) for p in points]
    out = []
    for i in range(len(pts) - 1):
        p0, p1, p2, p3 = pts[max(i - 1, 0)], pts[i], pts[i + 1], pts[min(i + 2, len(pts) - 1)]
        for t in np.arange(per_span) / per_span:
            out.append(0.5 * (2 * p1 + (p2 - p0) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t**2 + (3 * p1 - p0 - 3 * p2 + p3) * t**3))
    return np.array([*out, pts[-1]])


def spiral(centre, r0, r1, start, turns, count=24):
    """Plane spiral from radius r0 to r1. Angles in degrees, positive turns run counter-clockwise."""
    angles = np.radians(start) + np.linspace(0, turns * 2 * math.pi, count + 1)
    radii = r0 + (r1 - r0) * np.linspace(0, 1, count + 1) ** 0.85
    return np.stack([centre[0] + radii * np.cos(angles), centre[1] + radii * np.sin(angles)], axis=1)


def tangents(path):
    t = np.gradient(np.asarray(path, float), axis=0)
    return t / np.maximum(np.linalg.norm(t, axis=1), 1e-9)[:, None]


def left_of(path):
    t = tangents(path)
    return np.stack([-t[:, 1], t[:, 0]], axis=1)


def offset_loop(loop, amount):
    """Moves a counter-clockwise plane loop inward by amount with mitred corners."""
    pts = np.asarray(loop, float)
    before, after = pts - np.roll(pts, 1, axis=0), np.roll(pts, -1, axis=0) - pts
    before /= np.linalg.norm(before, axis=1)[:, None]
    after /= np.linalg.norm(after, axis=1)[:, None]
    a, b = np.stack([-before[:, 1], before[:, 0]], axis=1), np.stack([-after[:, 1], after[:, 0]], axis=1)
    return pts + amount * (a + b) / np.maximum(1 + (a * b).sum(axis=1), 0.3)[:, None]


def signed_area(loop):
    """Area of a plane loop, positive when it runs counter-clockwise."""
    return 0.5 * sum(p[0] * q[1] - q[0] * p[1] for p, q in zip(loop, [*loop[1:], loop[0]]))


def rectangle(x0, x1, z0, z1):
    return [(x0, z0), (x1, z0), (x1, z1), (x0, z1)]


@contextmanager
def typeset(lines, font, resolution=2, spacing=1.0, align="CENTER", extrude=0.0):
    """Meshes of lines of text in the plane z = 0, and the height of a capital H in the same units."""
    curve_data = bpy.data.curves.new("Letters", "FONT")
    curve_data.font = bpy.data.fonts.load(FONTS + font, check_existing=True)
    curve_data.align_x, curve_data.space_character = align, spacing
    curve_data.resolution_u, curve_data.extrude = resolution, extrude
    temp = bpy.data.objects.new("Letters", curve_data)
    bpy.context.scene.collection.objects.link(temp)
    meshes = []
    for body in ("H", *lines):
        curve_data.body = body
        bpy.context.view_layer.update()
        meshes.append(bpy.data.meshes.new_from_object(temp.evaluated_get(bpy.context.evaluated_depsgraph_get())))
    bpy.data.objects.remove(temp)
    low, high = extent(meshes[0], 1)
    yield meshes[1:], high - low
    for mesh in meshes:
        bpy.data.meshes.remove(mesh)


def extent(mesh, axis):
    values = [v.co[axis] for v in mesh.vertices]
    return min(values), max(values)


def raised_letters(mb, text, font, height, x, z, mat, y=0.0, depth=0.002, spacing=1.0, width=None, resolution=3):
    """Raised letters centred on x, baseline at z. height: capital H. width: the line is stretched to this length."""
    with typeset([text], font, resolution, spacing, extrude=0.5) as ((mesh,), capital):
        scale = height / capital
        low, high = extent(mesh, 0)
        middle, stretch = (high + low) / 2, width / (high - low) if width else scale
        for polygon in mesh.polygons:
            if polygon.normal.z < -0.5:
                continue
            plan = [mesh.vertices[i].co for i in polygon.vertices]
            corners = [(x + (p.x - middle) * stretch, y - depth * (p.z + 0.5), z + p.y * scale) for p in plan]
            if abs(polygon.normal.z) < 0.5:
                along = (-polygon.normal.y, polygon.normal.x)
                uv = [(c[0] * along[0] + c[2] * along[1], c[1]) for c in corners]
            else:
                uv = [(c[0], c[2]) for c in corners]
            mb.face(corners, uv, mat)


def printed_letters(mb, text, font, height, x, z, mat, y=0.0, width=None):
    """Flat printed letters. x, z = middle of the baseline. height: capital H. width: a longer line is squeezed to this length."""
    with typeset([text], font) as ((mesh,), capital):
        scale = height / capital
        low, high = extent(mesh, 0)
        stretch = min(width / ((high - low) * scale), 1.0) if width else 1.0
        for polygon in mesh.polygons:
            plan = [mesh.vertices[i].co for i in polygon.vertices]
            corners = [(x + p.x * scale * stretch, y - PRINT_LIFT, z + p.y * scale) for p in plan]
            mb.face(corners, [(c[0], c[2]) for c in corners], mat, flip=polygon.normal.z < 0)


def printed_sheet(mb, x0, x1, z0, z1, mat, y=0.0):
    corners = [(x, y - PRINT_LIFT, z) for x, z in rectangle(x0, x1, z0, z1)]
    mb.face(corners, [(x, z) for x, _, z in corners], mat)


def block(mb, x0, x1, y0, y1, z0, z1, mat, bevel=0.004, grain="x", skip="", uv=(0.0, 0.0)):
    """Box with chamfered edges. grain: the axis that U follows. skip: open sides as in MeshBuilder.box."""
    low, high = np.array([x0, y0, z0], float), np.array([x1, y1, z1], float)
    b = min(bevel, *((high - low) * 0.45))
    axes = "xyz"
    along = axes.index(grain)

    def corner(signs, pushed):
        p = np.where(np.array(signs) > 0, high, low)
        for k in range(3):
            if k != pushed:
                p[k] -= signs[k] * b
        return p

    def add(points, outward):
        normal = np.cross(points[1] - points[0], points[2] - points[0])
        if normal @ outward < 0:
            points = points[::-1]
        major = int(np.argmax(np.abs(outward)))
        free = [k for k in range(3) if k != major]
        u = along if along in free else free[0]
        v = next(k for k in free if k != u)
        mb.face(points, [(p[u] + uv[0] + 0.31 * major, p[v] + uv[1] + 0.17 * major) for p in points], mat)

    for axis in range(3):
        i, j = [k for k in range(3) if k != axis]
        for sign in (-1, 1):
            if (axes[axis] if sign < 0 else axes[axis].upper()) in skip:
                continue
            points = []
            for si, sj in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
                signs = [0, 0, 0]
                signs[axis], signs[i], signs[j] = sign, si, sj
                points.append(corner(signs, axis))
            outward = np.zeros(3)
            outward[axis] = sign
            add(points, outward)
    for axis in range(3):
        i, j = [k for k in range(3) if k != axis]
        for si in (-1, 1):
            for sj in (-1, 1):
                ends = []
                for end in (-1, 1):
                    signs = [0, 0, 0]
                    signs[axis], signs[i], signs[j] = end, si, sj
                    ends.append((corner(signs, i), corner(signs, j)))
                outward = np.zeros(3)
                outward[i], outward[j] = si, sj * 0.99
                add([ends[0][0], ends[0][1], ends[1][1], ends[1][0]], outward)
    for signs in np.array(np.meshgrid((-1, 1), (-1, 1), (-1, 1))).T.reshape(-1, 3):
        add([corner(signs, k) for k in range(3)], signs * np.array([1.0, 0.99, 0.98]))


def plate(mb, outline, y_front, y_back, mat, bevel=0.003, grain=(1, 0, 0), back=False):
    """Board cut to an outline (x, z), with a rounded front edge."""
    loop = np.asarray(outline, float)
    if signed_area(loop) < 0:
        loop = loop[::-1]
    rings = [(0.0, y_back), (0.0, y_front + bevel), (0.3 * bevel, y_front + 0.3 * bevel), (bevel, y_front)]
    points = []
    for amount, y in rings:
        ring = offset_loop(loop, amount)
        ring = np.vstack([ring, ring[:1]])
        points.append([(x, y, z) for x, z in ring])
    mb.grid(points, run_length(np.vstack([loop, loop[:1]])), [y_back - y for _, y in rings], mat)
    mb.polygon(points[-1][:-1], mat, x_dir=grain)
    if back:
        mb.polygon(points[0][:-1], mat, x_dir=grain, flip=True)


def rail(mb, path, profile, mat, y=0.0, closed=True, cap=False):
    """Moulding along a plane path (x, z) at depth y. profile: (out toward the viewer, step to the left of the path)."""
    mb.sweep(profile, [(x, y, z) for x, z in path], mat, closed=closed, outward=(0, -1, 0), cap=cap)


def contour(mb, loop_at, profile, mat, y=0.0):
    """Closed moulding whose rows are drawn by loop_at(inset), for outlines with arcs and sharp corners. profile: (out, inset)."""
    rows = []
    for out, inset in profile:
        loop = np.asarray(loop_at(inset), float)
        loop = np.vstack([loop, loop[:1]])
        rows.append(np.column_stack([loop[:, 0], np.full(len(loop), y - out), loop[:, 1]]))
    mb.grid(rows, run_length(rows[0]), run_length(profile), mat)


def pillow(mb, x0, x1, z0, z1, d_edge, d_top, slope, mat, y=0.0, grain="z", peak=False):
    """Raised panel field with sloping borders; with peak the four slopes meet in the middle ridge."""
    if peak:
        slope = min(x1 - x0, z1 - z0) / 2 - 0.0015
    outer, inner = rectangle(x0, x1, z0, z1), rectangle(x0 + slope, x1 - slope, z0 + slope, z1 - slope)
    turned_uv = (lambda x, z: (z, x)) if grain == "z" else (lambda x, z: (x, z))
    rows = [(outer, 0.0), (outer, d_edge), (inner, d_top)]
    for (loop_a, da), (loop_b, db) in zip(rows, rows[1:]):
        for k in range(4):
            quad = [(*loop_a[k], da), (*loop_a[(k + 1) % 4], da), (*loop_b[(k + 1) % 4], db), (*loop_b[k], db)]
            uv = [turned_uv(x + d, z + d) for x, z, d in quad]
            mb.face([(x, y - d, z) for x, z, d in quad], uv, mat)
    mb.face([(x, y - d_top, z) for x, z in inner], [turned_uv(x, z) for x, z in inner], mat)
