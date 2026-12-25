"""Transitional block between portico and rotunda: flanks, porch wall, recess, door, passage, upper zone and roof."""

import math
import random

import bpy
import numpy as np
from mathutils import Matrix, Vector

import dims as D
import kit
import orders

COLLECTION = "Block"

BRICK = "brick_roman"
WEATHERED = "marble_weathered"
WHITE = "marble_white"
GIALLO, GIALLO_ROSA = "marble_giallo", "marble_giallo_rosa"
AFRICANO, GIALLO_PALE = "marble_africano", "marble_giallo_pale"
PAVONAZZETTO = "marble_pavonazzetto"
GREEN = "marble_green"
BRONZE = "bronze_door"
LEAD = "lead_sheet"
TILE = "roof_tile"
WOOD = "wood_beam"
STUCCO = "dome_concrete"
GARLAND = "relief_garland"
DARK = "void_dark"

JOINT = 0.006
CLADDING = 0.16

PILASTER_W = 1.38
PILASTER_D = 0.20
ANTA_FRONT_D = 0.13
FLANK_X = D.BLOCK_HALF_WIDTH - PILASTER_D
RECESS_WALL_X = D.RECESS_HALF_WIDTH + PILASTER_D
ANTA_HALF = 0.70
ANTA_X = [6.90, 15.95]
ANTA_Y = -34.30

Z_LOW, Z_ARCHITRAVE = D.Z_PORTICO_ENTABLATURE[0], D.Z_PORTICO_FRIEZE
Z_PLINTH = 0.74
Z_FOOT = D.Z_PIAZZA - 0.15
Z_STRING = (3.55, 3.80)
Z_RELIEF_LOW = (4.55, 5.85)
Z_RELIEF_HIGH = (9.45, 10.75)

FLANK_DOOR_Y = -26.20
FLANK_SLITS = [(-25.93, 7.0, 8.0), (-25.72, 12.6, 13.5)]

SWAG = 4.0 / 3.0
RELIEF_DEPTH = 0.075

ROOF_SLOPE = (D.Z_PEDIMENT_APEX - D.Z_PORTICO_ENTABLATURE[1]) / (D.BLOCK_HALF_WIDTH + D.PORTICO_CORNICE_PROJECTION)
EAVE_X = D.BLOCK_HALF_WIDTH + D.PORTICO_CORNICE_PROJECTION + 0.265
TILE_PITCH, TILE_COURSE = 0.30, 0.40
CORNICE_BACK_Y = -21.0
MODILLION = (0.42, 0.40, 0.72)
CORNICE_BED = [(-0.05, 0), (0.05, 0), (0.05, 0.06), (0.08, 0.08), (0.13, 0.10), (0.16, 0.14), (0.20, 0.15), (0.20, 0.205), (-0.05, 0.21)]
CORNICE_2_CORE = [(0.14, 0.20), (0.14, 0.616), (0.34, 0.616), (0.34, 0.72), (0.26, 0.72), (0.26, 0.84), (0.16, 0.84), (0.12, 0.98), (-0.05, 1.04)]
CORNICE_2_CORONA = [(0.10, 0.624), (0.94, 0.624), (0.96, 0.80), (1.00, 0.83), (1.07, 0.90), (1.10, 0.97), (1.10, 1.00), (-0.04, 1.06)]
CORNICE_3_CORE = [(0.14, 0.20), (0.14, 0.62), (0.66, 0.62), (0.66, 0.685), (0.75, 0.685), (0.75, 0.75), (0.84, 0.75), (0.84, 0.815), (0.93, 0.815), (0.93, 0.872), (-0.05, 0.874)]
CORNICE_3_CROWN = [(0.70, 0.882), (1.10, 0.882), (1.11, 0.92), (1.17, 0.955), (1.20, 0.99), (1.20, 1.055), (-0.04, 1.09)]
ROOF_REACH = 1.25

BRONZE_FRONT_Y = -27.72
LEAF_W, LEAF_H, LEAF_T = 2.18, 7.52, 0.16
LEAF_OPEN_DEG = 85.0
Z_TRANSOM = (7.60, 9.00)
SCREEN_Y = (-27.60, -27.50)
SCREEN_BAY_PITCH, SCREEN_BAY_HALF = 0.87, 0.295
Z_SCREEN_BAY = (9.38, 11.58)
SCALE_R = SCREEN_BAY_HALF / 4

PASSAGE_PILASTER_BACK_Y = -22.41
Z_PASSAGE_DADO = (0.46, 1.80, 1.95)
Z_PASSAGE_STRING = (9.05, 9.26)
VERDE_FILLET = [(0, 0), (0.022, 0.0), (0.034, 0.012), (0.034, 0.024), (0.016, 0.040), (0, 0.040)]
Z_FRESCO = (4.42, 5.42)
FRESCO_Y = -24.85
VAULT_FACING_Y, VAULT_BRICK_DEPTH = -22.80, -0.02
VAULT_RIB_Y, VAULT_RIB_DEPTH = (-24.90, -26.55), 0.20
VAULT_FILLET_Y, VAULT_FILLET_DEPTH = (-26.55, -26.68), 0.12
Z_DOOR_ARCHITRAVE = 12.33
DOOR_BORDER = 0.50
DOOR_ARCHITRAVE = [(-0.05, 0), (0.01, 0), (0.01, 0.219), (0.022, 0.235), (0.036, 0.294), (0.047, 0.294), (0.047, 0.580), (0.068, 0.590), (0.080, 0.601), (0.068, 0.622), (0.080, 0.630), (0.190, 0.748), (0.196, 0.748), (0.196, 0.809)]
DOOR_FRIEZE = [(0.196, 0.809), (0.012, 0.809), (0.012, 1.472)]
DOOR_CORNICE = [(0.012, 1.472), (0.030, 1.505), (0.045, 1.510), (0.080, 1.590), (0.095, 1.610), (0.121, 1.645), (0.121, 1.745), (0.220, 1.745), (0.220, 1.878), (0.245, 1.892), (0.245, 1.905), (0.350, 2.005), (0.360, 2.010), (0.627, 2.010), (0.627, 2.140), (0.640, 2.150), (0.670, 2.190), (0.690, 2.205), *orders.cyma_recta((0.690, 2.205), (0.765, 2.293), 6), (0.772, 2.293), (0.772, 2.335), (-0.05, 2.335)]
LUNETTE_VENTS = [-1.40, 1.32]


class Frame:
    """Vertical wall plane addressed by world coordinate c (x or y), height z and distance out from the plane."""

    def __init__(self, axis, plane, facing):
        self.axis, self.plane, self.facing = axis, plane, facing
        self.normal = Vector((facing, 0, 0)) if axis == "y" else Vector((0, facing, 0))
        self.right = Vector((0, 0, 1)).cross(self.normal)
        self.k = 1 if self.right[0 if axis == "x" else 1] > 0 else -1
        self.azimuth = {(0, -1): 0, (1, 0): 90, (0, 1): 180, (-1, 0): 270}[(round(self.normal.x), round(self.normal.y))]

    def at(self, c, z, out=0.0):
        across = self.plane + self.facing * out
        return Vector((c, across, z)) if self.axis == "x" else Vector((across, c, z))

    def surface(self, out=0.0):
        return lambda s, z: self.at(self.k * s, z, out)

    def sunk(self, s, z, depth):
        return self.at(self.k * s, z, -depth)

    def span(self, c0, c1):
        return sorted((self.k * c0, self.k * c1))

    def ends(self, c0, c1):
        s0, s1 = self.span(c0, c1)
        return self.k * s0, self.k * s1

    def rect(self, c0, c1, z0, z1):
        return kit.Rect(*self.span(c0, c1), z0, z1)

    def arch(self, c, r, z0, z_spring, segments=32):
        return kit.Arch(self.k * c, r, z0, z_spring, segments)

    def wall(self, mb, c0, c1, z0, z1, mat, holes=(), out=0.0, dx=1.5, uv_offset=(0.0, 0.0)):
        mb.wall(self.surface(out), *self.span(c0, c1), z0, z1, mat, holes, dx, uv_offset=uv_offset)

    def reveal(self, mb, hole, depth, mat, out=0.0, skip_sill=False):
        mb.reveal(hole, self.surface(out), self.surface(out - depth), depth, mat, skip_sill)

    def box(self, mb, c0, c1, z0, z1, out0, out1, mat, skip=""):
        matrix = Matrix.Translation(self.at(0, 0)) @ Matrix.Rotation(math.radians(self.azimuth), 4, "Z")
        s0, s1 = self.span(c0, c1)
        mb.box(s0, s1, -out1, -out0, z0, z1, mat, skip, matrix)

    def run(self, mb, profile, c0, c1, z, mat, out=0.0, cap=True):
        left, right = self.ends(c0, c1)
        mb.sweep(profile, [self.at(left, z, out), self.at(right, z, out)], mat, cap=cap)

    def border(self, mb, profile, c0, c1, z0, z1, mat, out=0.0):
        left, right = self.ends(c0, c1)
        corners = [(left, z0), (right, z0), (right, z1), (left, z1)]
        mb.sweep(profile, [self.at(c, z, out) for c, z in corners], mat, closed=True, outward=self.normal)

    def place(self, mesh, c, z, out=0.0, scale=(1, 1, 1)):
        return kit.place(mesh, COLLECTION, self.at(c, z, out), math.radians(self.azimuth), scale)


def shift(rng, reach=3.0):
    return rng.uniform(0, reach), rng.uniform(0, reach)


def slab(mb, frame, c0, c1, z0, z1, out0, out1, mat, rng, bevel=0.010, pits=0):
    s0, s1 = frame.span(c0, c1)
    s0, s1, z0, z1 = s0 + JOINT, s1 - JOINT, z0 + JOINT, z1 - JOINT
    steps = [(0, -out0), (0, bevel - out1), (bevel, -out1)]
    offset = shift(rng)
    holes = cramp_holes((s0, s1, z0, z1), pits, rng)
    nested(mb, frame.sunk, (s0, s1, z0, z1), steps, mat, uv_offset=offset, closed=not holes)
    if holes:
        front, back = frame.surface(out1), frame.surface(out1 - 0.11)
        field = kit.Rect(s0 + bevel, s1 - bevel, z0 + bevel, z1 - bevel).outline()
        loops = [[front(s, z) for s, z in hole.outline()] for hole in holes]
        mb.polygon([front(s, z) for s, z in field], mat, loops, x_dir=frame.right, uv_offset=offset)
        for hole in holes:
            mb.reveal(hole, front, back, 0.11, mat)
            mb.polygon([back(s, z) for s, z in hole.outline()], mat, x_dir=frame.right, uv_offset=offset)


def cramp_holes(rect, count, rng):
    s0, s1, z0, z1 = rect
    holes = []
    for _ in range(count):
        half = rng.uniform(0.04, 0.075)
        s, z = rng.uniform(s0 + 0.2, s1 - 0.2), rng.uniform(z0 + 0.2, z1 - 0.2)
        hole = kit.Rect(s - half, s + half, z - half * rng.uniform(0.8, 1.3), z + half)
        holes += clear_of([hole], holes, 0.05)
    return holes


def rough_patch(mb, frame, c0, c1, z0, z1, out, rng, mat=WEATHERED, relief=0.06):
    """Hacked or eroded stone: a noisy surface that meets the plane 'out' along its rim."""
    left, right = frame.ends(c0, c1)
    columns, rows = max(3, round(abs(c1 - c0) / 0.11)), max(3, round((z1 - z0) / 0.11))
    cs, zs = np.linspace(left, right, columns + 1), np.linspace(z0, z1, rows + 1)

    def depth(i, j):
        return 0.005 if i in (0, rows) or j in (0, columns) else rng.uniform(0.15, 1.0) * relief

    points = [[frame.at(c, z, out + depth(i, j)) for j, c in enumerate(cs)] for i, z in enumerate(zs)]
    du, dv = shift(rng)
    mb.grid(points, np.abs(cs - left) + du, zs + dv, mat)


def _ring(rect, inset, nu, nv):
    u0, u1, v0, v1 = rect
    u0, u1, v0, v1 = u0 + inset, u1 - inset, v0 + inset, v1 - inset
    along_u = np.linspace(u0, u1, nu + 1)
    along_v = np.linspace(v0, v1, nv + 1)
    return (
        [(u, v0) for u in along_u[:-1]]
        + [(u1, v) for v in along_v[:-1]]
        + [(u, v1) for u in along_u[::-1][:-1]]
        + [(u0, v) for v in along_v[::-1][:-1]]
    )


def nested(mb, mapping, rect, steps, mat, nu=1, nv=1, back=None, uv_offset=(0.0, 0.0), closed=True):
    """Rectangular ring steps on mapping(u, v, depth): each step is (inset, depth); the last ring is closed by a back field."""
    du, dv = uv_offset
    for (inset_a, depth_a), (inset_b, depth_b) in zip(steps, steps[1:]):
        ring_a, ring_b = _ring(rect, inset_a, nu, nv), _ring(rect, inset_b, nu, nv)
        flat = abs(inset_a - inset_b) >= abs(depth_a - depth_b)
        run = 0.0
        for i in range(len(ring_a)):
            j = (i + 1) % len(ring_a)
            corners = [(*ring_a[i], depth_a), (*ring_a[j], depth_a), (*ring_b[j], depth_b), (*ring_b[i], depth_b)]
            step = math.dist(ring_a[i], ring_a[j])
            if flat:
                uv = [(u + du, v + dv) for u, v, _ in corners]
            else:
                uv = [(run + du, depth_a), (run + step + du, depth_a), (run + step + du, depth_b), (run + du, depth_b)]
            mb.face([mapping(*c) for c in corners], uv, mat)
            run += step
    if not closed:
        return
    inset, depth = steps[-1]
    us = np.linspace(rect[0] + inset, rect[1] - inset, nu + 1)
    vs = np.linspace(rect[2] + inset, rect[3] - inset, nv + 1)
    mb.grid([[mapping(u, v, depth) for u in us] for v in vs], us + du, vs + dv, back or mat)


def jagged(p, q, rng, step=0.16, amplitude=0.07):
    length = math.dist(p, q)
    count = max(2, round(length / step))
    normal = ((q[1] - p[1]) / length, (p[0] - q[0]) / length)
    points = []
    for i in range(1, count):
        t, wobble = i / count + rng.uniform(-0.25, 0.25) / count, rng.uniform(-amplitude, amplitude)
        points.append((p[0] + (q[0] - p[0]) * t + normal[0] * wobble, p[1] + (q[1] - p[1]) * t + normal[1] * wobble))
    return points


def _signed_area(points):
    return sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(points, points[1:] + points[:1])) / 2


def plate(mb, frame, outline, out0, out1, mat, rng, holes=()):
    """Slab with a free outline in (c, z), used for broken slabs and slabs with openings."""
    flat = [(frame.k * c, z) for c, z in outline]
    if _signed_area(flat) < 0:
        flat.reverse()
    front, back = frame.surface(out1), frame.surface(out0)
    hole_loops = [[front(s, z) for s, z in hole.outline()] for hole in holes]
    mb.polygon([front(s, z) for s, z in flat], mat, hole_loops, x_dir=frame.right, uv_offset=shift(rng))
    run = 0.0
    for (s0, z0), (s1, z1) in zip(flat, flat[1:] + flat[:1]):
        step, depth = math.hypot(s1 - s0, z1 - z0), out1 - out0
        uv = [(0, run), (depth, run), (depth, run + step), (0, run + step)]
        mb.face([back(s0, z0), back(s1, z1), front(s1, z1), front(s0, z0)], [uv[0], uv[3], uv[2], uv[1]], mat)
        run += step


def broken_slab(mb, frame, corners, broken_edges, out0, out1, mat, rng, amplitude=0.07):
    outline = []
    for i, (p, q) in enumerate(zip(corners, corners[1:] + corners[:1])):
        outline.append(p)
        if i in broken_edges:
            outline.extend(jagged(p, q, rng, amplitude=amplitude))
    plate(mb, frame, outline, out0, out1, mat, rng)


def opening(mb, frame, hole, depth, mat, out=0.0):
    frame.reveal(mb, hole, depth, mat, out)
    outline = [frame.surface(out - depth)(s, z) for s, z in hole.outline()]
    mb.polygon(outline, DARK, x_dir=frame.right)


def courses(mb, frame, c0, c1, rows, out, mat, rng, base=-CLADDING, skip=(), pits=0):
    """rows: (z0, z1, [relative joint positions]). skip: (row, column) pairs that are missing."""
    for i, (z0, z1, joints) in enumerate(rows):
        stops = [0.0, *joints, 1.0]
        for j, (a, b) in enumerate(zip(stops, stops[1:])):
            if (i, j) not in skip:
                wobble = rng.uniform(-0.006, 0.006)
                slab(mb, frame, c0 + (c1 - c0) * a, c0 + (c1 - c0) * b, z0, z1, base, out + wobble, mat, rng, pits=pits)


def _relief_field(columns, rows):
    path = kit.ROOT / "textures" / "raw" / "relief_garland_height.png"
    if not path.exists():
        return np.zeros((rows + 1, columns + 1))
    image = bpy.data.images.load(str(path))
    width, height = image.size
    pixels = np.empty(width * height * 4, dtype=np.float32)
    image.pixels.foreach_get(pixels)
    bpy.data.images.remove(image)
    grey = pixels.reshape(height, width, 4)[:, : width // 3, 0]
    reach = max(1, width // 3 // columns // 2)
    field = np.empty((rows + 1, columns + 1))
    for i, y in enumerate(np.linspace(0, height - 1, rows + 1).astype(int)):
        for j, x in enumerate(np.linspace(0, width // 3 - 1, columns + 1).astype(int)):
            field[i, j] = grey[max(0, y - reach): y + reach + 1, max(0, x - reach): x + reach + 1].mean()
    field = (field - field.min()) / max(float(np.ptp(field)), 1e-6)
    return field


def swag_mesh():
    name = "block_garland_swag"
    if name in bpy.data.meshes:
        return bpy.data.meshes[name]
    columns, rows = 88, 84
    field = _relief_field(columns, rows)
    field[0], field[-1], field[:, 0], field[:, -1] = 0, 0, 0, 0
    us, vs = np.linspace(0, SWAG, columns + 1), np.linspace(0, SWAG, rows + 1)
    mb = kit.MeshBuilder(name)
    points = [[(u, -RELIEF_DEPTH * field[i, j], v) for j, u in enumerate(us)] for i, v in enumerate(vs)]
    mb.grid(points, us, vs / SWAG * kit.SIZE_M[GARLAND], GARLAND)
    return mb.to_mesh(smooth_angle=60)


def relief_band(mb, frame, c0, c1, z0, z1, swags, out=0.05, base=-CLADDING, skip=()):
    """Garland frieze between two fillets; skip lists swags that are lost and left as rough stone."""
    left, right = frame.ends(c0, c1)
    width = (right - left) / swags
    fillet = [(0, 0), (0.05, 0), (0.05, 0.05), (0.02, 0.09), (0, 0.09)]
    frame.box(mb, c0, c1, z0, z1, base, out, WEATHERED)
    frame.run(mb, fillet, c0, c1, z0, WEATHERED, out)
    frame.run(mb, [(o, 0.09 - u) for o, u in reversed(fillet)], c0, c1, z1 - 0.09, WEATHERED, out)
    height = z1 - z0 - 0.18
    for i in range(swags):
        if i in skip:
            rough_patch(mb, frame, left + width * i, left + width * (i + 1), z0 + 0.09, z1 - 0.09, out, random.Random(i + c0), relief=0.045)
        else:
            frame.place(swag_mesh(), left + width * i, z0 + 0.09, out + 0.004, (abs(width) / SWAG, 1, height / SWAG))


def egg_row(mb, frame, p, q, pitch, height, out, relief=0.035):
    """Carved row of pointed eggs along p to q in (c, z), each in a raised rim."""
    start, end = np.array([frame.k * p[0], p[1]]), np.array([frame.k * q[0], q[1]])
    count = round(math.dist(start, end) / pitch)
    along = (end - start) / math.dist(start, end)
    across = np.array([-along[1], along[0]])
    angles = np.linspace(0, 2 * math.pi, 11)
    rings = [(1.0, 0.0), (0.92, 0.7), (0.74, 0.35), (0.50, 0.9), (0.0, 1.0)]
    for i in range(count):
        centre = start + (end - start) * (i + 0.5) / count
        points = []
        for scale, lift in rings:
            spots = [centre + along * math.cos(a) * scale * 0.46 * pitch + across * math.sin(a) * scale * 0.46 * height for a in angles]
            points.append([frame.at(frame.k * s, z, out + relief * lift) for s, z in spots])
        mb.grid(points, angles * height * 0.4 + i * 0.3, np.array([0, 0.03, 0.05, 0.08, 0.14]) * height / 0.16, WEATHERED)


def arch_band(mb, frame, c, z, r0, r1, out0, out1, a0=0.0, a1=180.0, segments=48, mat=BRICK):
    """Band of radially laid bricks: u runs along the radius, v along the arc."""
    angles = np.radians(np.linspace(a0, a1, segments + 1))
    mean = (r0 + r1) / 2

    def point(r, a, out):
        return frame.at(c + frame.k * r * math.cos(a), z + r * math.sin(a), out)

    for a, b in zip(angles, angles[1:]):
        va, vb, depth = a * mean, b * mean, out1 - out0
        mb.face([point(r0, a, out1), point(r1, a, out1), point(r1, b, out1), point(r0, b, out1)], [(r0, va), (r1, va), (r1, vb), (r0, vb)], mat)
        mb.face([point(r1, a, out1), point(r1, a, out0), point(r1, b, out0), point(r1, b, out1)], [(0, va), (depth, va), (depth, vb), (0, vb)], mat)
        mb.face([point(r0, a, out0), point(r0, a, out1), point(r0, b, out1), point(r0, b, out0)], [(0, va), (depth, va), (depth, vb), (0, vb)], mat)
    for a, flip in ((angles[0], False), (angles[-1], True)):
        corners = ((r0, out0), (r1, out0), (r1, out1), (r0, out1))
        mb.face([point(r, a, out) for r, out in corners], corners, mat, flip)


def big_pilaster(depth=PILASTER_D):
    return orders.pilaster_mesh(Z_LOW, PILASTER_W, depth, WEATHERED, WEATHERED)


def with_ledge(profile):
    return [*profile, (0, profile[-1][1])]


def raised(profile, lift=0.02, stretch=1.0):
    """Closes a wall moulding against the wall and keeps its first fascia clear of the wall plane."""
    return [(0, profile[0][1]), *((out * stretch + lift, up) for out, up in profile), (0, profile[-1][1])]


def with_soffit(profile, depth):
    return [(-depth, profile[0][1]), *profile]


def roof_line(x):
    return D.Z_PEDIMENT_APEX - ROOF_SLOPE * abs(x)


def flank_frame(side, x=FLANK_X):
    return Frame("y", side * x, side)


def bay_outline(front, back):
    return front + PILASTER_W / 2 - 0.04, back - PILASTER_W / 2 + 0.04


def flank_dado(mb, frame, y0, y1, rng, door):
    base = orders.base_moulding_profile(Z_PLINTH, PILASTER_D)
    door_y = FLANK_DOOR_Y
    if door:
        hole = flank_door_hole(frame)
        frame.run(mb, base, y0, door_y - 0.62, 0, WEATHERED)
        frame.run(mb, base, door_y + 0.62, y1, 0, WEATHERED)
        plate(mb, frame, [(door_y - 1.1, 0.0), (door_y + 1.1, 0.0), (door_y + 1.1, 2.6), (door_y - 1.1, 2.6)], -CLADDING, 0.004, WEATHERED, rng, [hole])
        opening(mb, frame, hole, 0.7, WEATHERED)
        slab(mb, frame, y0, door_y - 1.1, 0.0, 2.6, -CLADDING, 0.0, WEATHERED, rng, pits=2)
        slab(mb, frame, door_y + 1.1, y1, 0.0, 2.6, -CLADDING, 0.0, WEATHERED, rng, pits=1)
        for k in range(5):
            bar_y = door_y - 0.4 + 0.2 * k
            frame.box(mb, bar_y - 0.012, bar_y + 0.012, 0.0, 2.15, -0.22, -0.196, BRONZE)
        for z in (0.5, 1.1, 1.7):
            frame.box(mb, door_y - 0.5, door_y + 0.5, z, z + 0.03, -0.192, -0.17, BRONZE)
        courses(mb, frame, y0, y1, [(2.6, Z_STRING[0], [0.3, 0.62])], 0.0, WEATHERED, rng, pits=1)
    else:
        frame.run(mb, base, y0, y1, 0, WEATHERED)
        courses(mb, frame, y0, y1, [(0.0, 1.9, [0.55]), (1.9, Z_STRING[0], [0.35])], 0.0, WEATHERED, rng, pits=2)


def flank_door_hole(frame):
    return frame.rect(FLANK_DOOR_Y - 0.5, FLANK_DOOR_Y + 0.5, 0.0, 2.15)


def flank_slit_hole(frame, index):
    y, z0, z1 = FLANK_SLITS[index]
    return frame.rect(y - 0.07, y + 0.07, z0, z1)


def string_course(mb, frame, y0, y1, broken_from=None):
    profile = raised(orders.architrave_profile(Z_STRING[1] - Z_STRING[0]), stretch=2.4)
    frame.box(mb, y0, y1, *Z_STRING, -CLADDING, 0.0, WEATHERED)
    frame.run(mb, profile, y0, broken_from or y1, Z_STRING[0], WEATHERED)
    if broken_from:
        rough_patch(mb, frame, broken_from, y1, *Z_STRING, 0.0, random.Random(broken_from), relief=0.05)


def slit(mb, frame, y0, y1, z0, z1, rng, index):
    hole = flank_slit_hole(frame, index)
    s = [(y0 + JOINT, z0 + JOINT), (y1 - JOINT, z0 + JOINT), (y1 - JOINT, z1 - JOINT), (y0 + JOINT, z1 - JOINT)]
    pits = clear_of(cramp_holes((*frame.span(y0, y1), z0, z1), 4, rng), [hole], 0.1)
    plate(mb, frame, s, -CLADDING, 0.0, WEATHERED, rng, [hole, *pits])
    opening(mb, frame, hole, 0.6, WEATHERED)
    for pit in pits:
        frame.reveal(mb, pit, 0.11, WEATHERED)
        mb.polygon([frame.surface(-0.11)(a, b) for a, b in pit.outline()], WEATHERED, x_dir=frame.right)


def front_bay(mb, frame, y0, y1, rng, ruined):
    flank_dado(mb, frame, y0, y1, rng, door=False)
    string_course(mb, frame, y0, y1)
    courses(mb, frame, y0, y1, [(Z_STRING[1], Z_RELIEF_LOW[0], [0.4])], 0.0, WEATHERED, rng)
    relief_band(mb, frame, y0, y1, *Z_RELIEF_LOW, 2)
    split = y0 + (y1 - y0) * 0.42
    slab(mb, frame, y0, split, Z_RELIEF_LOW[1], Z_RELIEF_HIGH[0], -CLADDING, 0.0, WEATHERED, rng, pits=3)
    if not ruined:
        slab(mb, frame, split, y1, Z_RELIEF_LOW[1], Z_RELIEF_HIGH[0], -CLADDING, 0.0, WEATHERED, rng, pits=4)
        relief_band(mb, frame, y0, y1, *Z_RELIEF_HIGH, 2)
        courses(mb, frame, y0, y1, [(Z_RELIEF_HIGH[1], Z_LOW, [0.42])], 0.0, WEATHERED, rng, skip={(0, 1)})
        corners = [(split, Z_RELIEF_HIGH[1]), (y1, Z_RELIEF_HIGH[1]), (y1, 13.1), (split, 11.6)]
        broken_slab(mb, frame, corners, {2}, -CLADDING, 0.0, WEATHERED, rng)
        return
    corners = [(split + JOINT, Z_RELIEF_LOW[1]), (y1, Z_RELIEF_LOW[1]), (y1, 9.35), (split + JOINT, 8.75)]
    broken_slab(mb, frame, corners, {2}, -CLADDING, 0.0, WEATHERED, rng)
    keep = y0 + (y1 - y0) * 0.5
    relief_band(mb, frame, y0, keep, *Z_RELIEF_HIGH, 1)
    corners = [(y0, Z_RELIEF_HIGH[1] + JOINT), (split, Z_RELIEF_HIGH[1] + JOINT), (split, Z_LOW), (y0, Z_LOW)]
    broken_slab(mb, frame, corners, {1}, -CLADDING, 0.0, WEATHERED, rng, 0.05)


def rear_bay(mb, frame, y0, y1, rng, ruined):
    flank_dado(mb, frame, y0, y1, rng, door=True)
    string_course(mb, frame, y0, y1, broken_from=y1 - 0.9 if ruined else None)
    courses(mb, frame, y0, y1, [(Z_STRING[1], Z_RELIEF_LOW[0], [0.3, 0.7])], 0.0, WEATHERED, rng)
    relief_band(mb, frame, y0, y1, *Z_RELIEF_LOW, 3, skip={1} if ruined else {2})
    split = y0 + (y1 - y0) * 0.46
    slab(mb, frame, y0, split, Z_RELIEF_LOW[1], Z_RELIEF_HIGH[0], -CLADDING, 0.0, WEATHERED, rng, pits=4)
    slit(mb, frame, split, y1, Z_RELIEF_LOW[1], Z_RELIEF_HIGH[0], rng, 0)
    relief_band(mb, frame, y0, y1, *Z_RELIEF_HIGH, 3, skip={2} if ruined else ())
    split = y0 + (y1 - y0) * 0.55
    slab(mb, frame, y0, split, Z_RELIEF_HIGH[1], Z_LOW, -CLADDING, 0.0, WEATHERED, rng, pits=3)
    slit(mb, frame, split, y1, Z_RELIEF_HIGH[1], Z_LOW, rng, 1)


def flank_entablature(mb, side, rng):
    frame = flank_frame(side, D.BLOCK_HALF_WIDTH)
    parts = orders.portico_entablature_profile()
    y0, y1 = D.BLOCK_ANTAE_FRONT_Y, -21.35
    joined = with_soffit(parts["architrave"], 0.45) + parts["frieze"][1:]
    joints = [y0, -31.9, -28.3, -25.4, y1]
    for a, b in zip(joints, joints[1:]):
        frame.run(mb, joined, a + 0.003, b - 0.003, Z_LOW, WEATHERED)
    gaps = [(-33.15, -31.70), (-29.45, -28.05), (-25.45, -24.75)] if side > 0 else [(-28.85, -27.75)]
    stops = [y0, *[y for gap in gaps for y in gap], y1]
    for a, b in zip(stops[::2], stops[1::2]):
        start = fracture(a, -1, rng) if a > y0 else a
        stop = fracture(b, 1, rng) if b < y1 else b
        cornice_piece(mb, frame, parts, a, b, start, stop)
    for a, b in gaps:
        broken_cornice(mb, frame, parts, a, b, rng)
    flank_dentils(mb, frame, parts)


def fracture(y, sign, rng):
    """Broken end of a cornice block: leans back with the projection and wobbles; sign points to the open side."""
    phase, lean = rng.uniform(0, math.tau), rng.uniform(0.06, 0.18)
    return lambda out, up: y - sign * (lean * out + 0.035 * math.sin(9 * out + 6 * up + phase) + 0.025 * math.sin(23 * up + phase))


def soffit_index(cornice, soffit_front):
    return next(i for i, (out, _) in enumerate(cornice) if abs(out - soffit_front) < 1e-6)


def edge_at(edge, out, up):
    return edge(out, up) if callable(edge) else edge


def cornice_piece(mb, frame, parts, y0, y1, start, stop):
    cornice, back, front = parts["cornice"], parts["modillion_out"], parts["modillion_soffit_front"]
    split = soffit_index(cornice, front)
    lines = [frame.span(edge_at(start, out, up), edge_at(stop, out, up)) for out, up in cornice]
    rows = [[frame.at(frame.k * s, Z_LOW + up, out) for s in line] for line, (out, up) in zip(lines, cornice)]
    vs = kit._cumulative(cornice)
    for part in (slice(0, split), slice(split, None)):
        mb.grid(rows[part], np.array(lines[part]), vs[part], WEATHERED)
    for column, flip in ((0, False), (-1, True)):
        mb.polygon([row[column] for row in rows], WEATHERED, x_dir=frame.normal, flip=flip)
    cornice_soffit(mb, frame, parts, y0, y1, lines[split - 1], lines[split], Z_LOW + cornice[split][1])


def cornice_soffit(mb, frame, parts, y0, y1, back_line, front_line, z):
    back, front = parts["modillion_out"], parts["modillion_soffit_front"]
    half = parts["modillion_width"] / 2
    centres = [y for y in flank_modillion_centres(parts) if y0 + half + 0.2 * (y0 > D.BLOCK_ANTAE_FRONT_Y) < y < min(y1 - 0.2, -21.9) - half]
    mesh = orders.modillion_mesh(parts["modillion_width"], parts["modillion_height"], parts["modillion_projection"], WEATHERED)
    for y in centres:
        frame.place(mesh, y, Z_LOW + parts["modillion_z"], back)

    def ceiling(s, out, depth=0.0):
        return frame.at(frame.k * s, z + depth, out)

    clear = half + 0.025
    coffers = [frame.rect(a + clear, b - clear, back + 0.06, front - 0.09) for a, b in zip(centres, centres[1:])]
    s0, s1 = frame.span(centres[0], centres[-1])
    mb.wall(ceiling, s0, s1, back, front, WEATHERED, coffers, dx=2.0)
    for corners in ([(back_line[0], back), (s0, back), (s0, front), (front_line[0], front)], [(s1, back), (back_line[1], back), (front_line[1], front), (s1, front)]):
        mb.face([ceiling(s, out) for s, out in corners], corners, WEATHERED)
    for hole in coffers:
        nested(mb, ceiling, (hole.x0, hole.x1, hole.z0, hole.z1), [(0, 0), (0.012, 0.035), (0.05, 0.035), (0.06, 0.075)], WEATHERED)
        soffit_rosette(mb, ceiling, (hole.x0 + hole.x1) / 2, (hole.z0 + hole.z1) / 2)


def soffit_rosette(mb, ceiling, s, out):
    angles = np.linspace(0, 2 * math.pi, 17)
    rings = [[1.0 if i % 2 else 0.62 for i in range(17)], [0.55] * 17, [0.0] * 17]
    points = [[ceiling(s + 0.12 * r * math.cos(a), out + 0.12 * r * math.sin(a), depth) for a, r in zip(angles, ring)] for ring, depth in zip(rings, (0.074, 0.045, 0.030))]
    mb.grid(points, angles * 0.10, [0, 0.06, 0.12], WEATHERED)


def flank_modillion_centres(parts):
    """The portico rhythm carried on behind the seam: 40 intervals across the front."""
    offset = parts["modillion_out"] - parts["modillion_width"] / 2
    front = D.COLUMN_Y_FRONT - D.PORTICO_ARCHITRAVE_HALF_DEPTH - offset
    pitch = 2 * (D.BLOCK_HALF_WIDTH + offset) / 40
    first = int((D.BLOCK_ANTAE_FRONT_Y - 0.2 - front) / pitch) + 1
    return [front + pitch * i for i in range(first, first + 20)]


def flank_dentils(mb, frame, parts):
    width, pitch = parts["dentil_width"], parts["dentil_spacing"]
    out, z = parts["dentil_out"], Z_LOW + parts["dentil_z"]
    front = D.COLUMN_Y_FRONT - D.PORTICO_ARCHITRAVE_HALF_DEPTH - out - parts["dentil_projection"] + width / 2
    first = int((D.BLOCK_ANTAE_FRONT_Y - 0.08 - front) / pitch) + 1
    for i in range(first, first + 80):
        y = front + pitch * i
        if y < -21.8:
            frame.box(mb, y - width / 2, y + width / 2, z, z + parts["dentil_height"], out, out + parts["dentil_projection"], WEATHERED, skip="Y")


def broken_cornice(mb, frame, parts, y0, y1, rng):
    """The bed moulding survives; above it the rough core rises to the roof boards."""
    cornice = parts["cornice"]
    ledge = next(i for i, (out, _) in enumerate(cornice) if out > 0.19) + 1
    bed = [(out - 0.006, up) for out, up in cornice[: ledge + 1]]
    tails = np.arange(y0 + 0.25, y1 - 0.1, 0.55)
    y0, y1 = y0 - 0.22, y1 + 0.22
    frame.run(mb, bed, y0, y1, Z_LOW, WEATHERED, cap=False)
    left, right = frame.ends(y0, y1)
    foot_out, foot_up = bed[ledge]
    columns, rows = max(6, round((y1 - y0) / 0.11)), 7
    points = []
    for i in range(rows + 1):
        line = []
        for c in np.linspace(left, right, columns + 1):
            out = foot_out if i == 0 else 0.155 + rng.uniform(-0.05, 0.03)
            top = roof_line(D.BLOCK_HALF_WIDTH + out) - Z_LOW
            line.append(frame.at(c, Z_LOW + foot_up + (top - foot_up) * i / rows, out))
        points.append(line)
    height = roof_line(D.BLOCK_HALF_WIDTH) - Z_LOW - foot_up
    mb.grid(points, np.abs(np.linspace(0, right - left, columns + 1)), np.linspace(0, height, rows + 1), WEATHERED)
    for y in tails:
        rafter_tail(mb, frame, y)


def rafter_tail(mb, frame, y):
    slope = math.atan(ROOF_SLOPE)
    outward = frame.normal * math.cos(slope) - Vector((0, 0, math.sin(slope)))
    across = frame.normal.cross(Vector((0, 0, 1)))
    matrix = Matrix((outward, across, outward.cross(across))).transposed().to_4x4()
    matrix.translation = frame.at(y, roof_line(D.BLOCK_HALF_WIDTH) - 0.004, 0.0)
    depth_below_boards = 0.13
    mb.box(0.12, 1.42, -0.055, 0.055, 0.0, depth_below_boards, WOOD, "", matrix)


def eaves_ledge(mb, side):
    """The portico roof carried on over the flank cornice: boards, fascia and tiles in the same pitch."""
    frame = flank_frame(side, D.BLOCK_HALF_WIDTH)
    y0, y1 = D.BLOCK_FRONT_Y, D.BLOCK_FRONT_Y + TILE_PITCH * 41
    eave = EAVE_X - D.BLOCK_HALF_WIDTH
    boards = [(0.0, roof_line(D.BLOCK_HALF_WIDTH) + 0.004), (eave, roof_line(EAVE_X) + 0.004)]
    frame.run(mb, boards, y0, y1, 0, WOOD, cap=False)
    top = roof_line(EAVE_X) + 0.03
    frame.box(mb, y0, y1, top - 0.15, top, eave, eave + 0.045, LEAD)
    inner, lip = eave - 0.05, eave + 0.082
    low, high = roof_line(D.BLOCK_HALF_WIDTH + lip) + 0.042, roof_line(D.BLOCK_HALF_WIDTH + lip) + 0.082
    frame.run(mb, [(inner, low + 0.05), (lip, low), (lip, high), (eave + 0.05, high)], y0, y1, 0, TILE)
    eaves_tiles(mb, frame, y0, y1)


def eaves_tiles(mb, frame, y0, y1):
    radius, centre, slope = 0.095, 0.105, math.atan(ROOF_SLOPE)
    section = [(centre - radius * math.cos(math.pi * k / 7), 0.92 * radius * math.sin(math.pi * k / 7)) for k in range(8)]
    section += [(TILE_PITCH, 0.0)]
    length = (EAVE_X + 0.07 - D.BLOCK_HALF_WIDTH) / math.cos(slope)
    s0, s1 = frame.span(y0, y1)

    def point(s, t, h):
        out = EAVE_X + 0.07 - D.BLOCK_HALF_WIDTH - t * math.cos(slope) + h * math.sin(slope)
        return frame.at(frame.k * s, roof_line(EAVE_X + 0.07) + t * math.sin(slope) + 0.048 + h * math.cos(slope), out)

    for k in range(round((s1 - s0) / TILE_PITCH)):
        start = s0 + k * TILE_PITCH
        rows, vs = [], []
        for t in np.arange(0, length, TILE_COURSE):
            for run, lift in ((t, 0.022), (min(t + TILE_COURSE + 0.012, length), 0.0)):
                rows.append([point(start + s, run, h + lift) for s, h in section])
                vs.append(run + 0.36)
        mb.grid(rows, [start + s for s, _ in section], vs, TILE)
        lip = [point(start + s, 0, h + 0.022) for s, h in section[:8]]
        mb.face(lip[::-1], [(start + s, h) for s, h in section[:8]][::-1], TILE)


def flank(side):
    rng = random.Random(11 if side > 0 else 23)
    mb = kit.MeshBuilder(f"BlockFlank{'E' if side > 0 else 'W'}")
    frame = flank_frame(side)
    ruined = side > 0
    back = Frame("y", side * (FLANK_X - CLADDING - 0.02), side)
    holes = [flank_door_hole(back), flank_slit_hole(back, 0), flank_slit_hole(back, 1)]
    back.wall(mb, ANTA_Y, -22.3, Z_FOOT, Z_LOW, BRICK, holes)
    front, middle, rear = D.FLANK_PILASTER_Y
    front_bay(mb, frame, *bay_outline(front, middle), rng, ruined)
    rear_bay(mb, frame, *bay_outline(middle, rear), rng, ruined)
    courses(mb, frame, rear + PILASTER_W / 2 - 0.04, -22.35, [(0, 3.6, []), (3.6, 7.4, []), (7.4, 11.0, []), (11.0, Z_LOW, [])], 0.0, WEATHERED, rng)
    for y in D.FLANK_PILASTER_Y:
        frame.place(big_pilaster(), y, 0)
        frame.box(mb, y - 0.683, y + 0.683, 0, 12.6, -CLADDING - 0.03, -0.005, WEATHERED, skip="YzZ")
        frame.box(mb, y - 0.86, y + 0.86, 12.6, Z_LOW, -CLADDING - 0.03, -0.005, WEATHERED, skip="YZ")
    flank_entablature(mb, side, rng)
    eaves_ledge(mb, side)
    footing(mb, side)
    drum_return(mb, side)
    mb.to_object(COLLECTION)


def footing(mb, side):
    frame = flank_frame(side, D.BLOCK_HALF_WIDTH + 0.24)
    inner = 0.24 + PILASTER_D + CLADDING
    profile = [(0, Z_FOOT), (0, -0.05), (-0.03, 0), (-inner, 0)]
    stops = [D.BLOCK_ANTAE_FRONT_Y + 0.01, -32.4, -30.1, -27.3, -25.0, -21.9]
    for y0, y1 in zip(stops, stops[1:]):
        frame.run(mb, profile, y0 + JOINT, y1 - JOINT, 0, WEATHERED, cap=False)


def drum_return(mb, side):
    a0, a1 = sorted((side * 34.0, side * D.DRUM_OPEN_HALF_ANGLE))
    mb.lathe([(D.DRUM_R, Z_FOOT), (D.DRUM_R, Z_LOW + 0.3)], BRICK, a0, a1, 3)


def antae(mb):
    for side in (-1, 1):
        for x in ANTA_X:
            corner = x > 10
            place_anta(side * x, corner, side)
            x0, x1 = side * x - ANTA_HALF + PILASTER_D, side * x + ANTA_HALF - PILASTER_D
            y0 = D.BLOCK_ANTAE_FRONT_Y + ANTA_FRONT_D
            mb.box(x0, x1, y0, D.BLOCK_FRONT_Y + 0.05, 0, Z_LOW, WEATHERED, skip="zZY")
            inner, outer = side * (x - ANTA_HALF + 0.01), side * (FLANK_X - 0.01 if corner else x + ANTA_HALF - 0.01)
            mb.box(*sorted((inner, outer)), ANTA_Y + PILASTER_W / 2 - 0.02, D.BLOCK_FRONT_Y + 0.05, 0, Z_LOW, WEATHERED, skip="zZY")


def place_anta(x, corner, side):
    Frame("x", D.BLOCK_ANTAE_FRONT_Y + ANTA_FRONT_D, -1).place(big_pilaster(ANTA_FRONT_D), x, 0)
    for facing in (-1, 1):
        if not (corner and facing == side):
            Frame("y", x + facing * (ANTA_HALF - PILASTER_D), facing).place(big_pilaster(), ANTA_Y, 0)


def anta_walls(mb):
    """Brick on the architraves between the portico walls and the block front, in the same planes as the portico walls."""
    near, far, flank_side = ANTA_X[0] - ANTA_HALF, ANTA_X[0] + ANTA_HALF, ANTA_X[1] - ANTA_HALF
    for side in (-1, 1):
        for x, facing in ((near, -1), (far, 1), (flank_side, -1)):
            frame = Frame("y", side * x, side * facing)
            frame.wall(mb, D.BLOCK_ANTAE_FRONT_Y, D.BLOCK_FRONT_Y, Z_ARCHITRAVE, roof_line(x) - 0.003, BRICK)


def porch_architraves(mb):
    height = Z_ARCHITRAVE - Z_LOW
    profile = with_soffit(orders.architrave_profile(height), 0.32) + [(-0.02, height)]
    y0, y1 = D.BLOCK_ANTAE_FRONT_Y, D.BLOCK_FRONT_Y
    inner, outer = ANTA_X[0] + ANTA_HALF, ANTA_X[1] - ANTA_HALF
    for a, b in ((inner, outer), (-outer, -inner)):
        mb.sweep(profile, [(a, y0, Z_LOW), (a, y1, Z_LOW), (b, y1, Z_LOW), (b, y0, Z_LOW)], WEATHERED)
    near, recess, back = ANTA_X[0] - ANTA_HALF, D.RECESS_HALF_WIDTH, D.RECESS_BACK_Y
    left = [(-near, y0), (-near, y1), (-recess, y1), (-recess, back)]
    path = left + [(-x, y) for x, y in reversed(left)]
    mb.sweep(profile, [(x, y, Z_LOW) for x, y in path], WEATHERED)


def porch_wall():
    rng = random.Random(5)
    mb = kit.MeshBuilder("BlockPorchWall")
    frame = Frame("x", D.BLOCK_FRONT_Y, -1)
    for side in (-1, 1):
        niche_hole = frame.arch(side * D.NICHE_X, D.NICHE_R, 0.0, D.Z_NICHE_SPRINGING)
        frame.wall(mb, side * RECESS_WALL_X, side * 16.2, 0, Z_LOW, BRICK, [niche_hole])
        niche(mb, frame, side, rng)
        porch_marble(mb, frame, side, rng)
    antae(mb)
    anta_walls(mb)
    porch_architraves(mb)
    mb.to_object(COLLECTION)


def niche(mb, frame, side, rng):
    x, y, r, z = side * D.NICHE_X, D.BLOCK_FRONT_Y, D.NICHE_R, D.Z_NICHE_SPRINGING
    mb.lathe([(r, 0), (r, 4.5), (r, z)], BRICK, 90, 270, 32, flip=True, centre=(x, y))
    angles = np.radians(np.linspace(0, 90, 13))
    for a, b in zip(angles, angles[1:]):
        band = [(r * math.cos(a), z + r * math.sin(a)), (max(r * math.cos(b), 0.0), z + r * math.sin(b))]
        mb.lathe(band, BRICK, 90, 270, 32, flip=True, centre=(x, y), r_ref=(band[0][0] + band[1][0]) / 2)
    arch_band(mb, frame, x, z, r, r + 0.60, 0.0, 0.03)
    podium = [frame.at(x - r + 0.01, 0.5, 0.02)] + [Vector((x, y, 0.5)) + kit.polar(r - 0.01, a) for a in np.linspace(270, 90, 25)] + [frame.at(x + r - 0.01, 0.5, 0.02)]
    mb.polygon(podium, WEATHERED, x_dir=(1, 0, 0), flip=(podium[1] - podium[0]).cross(podium[8] - podium[1]).z < 0)
    frame.wall(mb, x - r + 0.01, x + r - 0.01, 0, 0.5, WEATHERED, out=0.02)
    curved_cladding(mb, x, y, r, rng)


def curved_cladding(mb, x, y, r, rng):
    stops = [90, 118, 149, 180, 214, 243, 270]
    for i, (a, b) in enumerate(zip(stops, stops[1:])):
        top = 1.9 if i not in (2, 4) else rng.uniform(1.1, 1.5)
        curved_slab(mb, x, y, r, a, b, 0.5, top, rng)
        if rng.random() < 0.45:
            curved_slab(mb, x, y, r, a, b, 1.9 if top > 1.8 else top, rng.uniform(3.0, 4.6), rng)
    impost = [(r, 0), (r - 0.10, 0.02), (r - 0.12, 0.10), (r - 0.17, 0.16), (r - 0.17, 0.26), (r, 0.26)]
    for a, b in ((92, 138), (171, 209), (236, 268)):
        ring = [[Vector((x, y, D.Z_NICHE_SPRINGING - 0.26 + z)) + kit.polar(q, t) for t in np.linspace(a, b, 13)] for q, z in impost]
        mb.grid(ring, np.linspace(0, math.radians(b - a) * r, 13), [0, 0.1, 0.18, 0.26, 0.36, 0.53], WEATHERED, flip=True)
        for column, flip in ((0, True), (-1, False)):
            mb.polygon([row[column] for row in ring], WEATHERED, flip=flip)


def curved_slab(mb, x, y, r, a0, a1, z0, z1, rng):
    centre, gap = Vector((x, y, 0)), 0.12
    azimuths = np.linspace(a0 + gap, a1 - gap, 7)
    front = r - 0.07
    ragged = [z1 + (rng.uniform(-0.07, 0.07) if z1 > 2.0 or z1 < 1.8 else 0.0) for _ in azimuths]
    us, vs = np.radians(azimuths) * r, np.array([[z0] * 7, ragged])
    mb.grid([[centre + kit.polar(front, a, z0) for a in azimuths], [centre + kit.polar(front, a, z) for a, z in zip(azimuths, ragged)]], us, vs, WEATHERED, flip=True)
    mb.grid([[centre + kit.polar(front, a, z) for a, z in zip(azimuths, ragged)], [centre + kit.polar(r, a, z) for a, z in zip(azimuths, ragged)]], us, [0, 0.07], WEATHERED, flip=True)
    for a, z, flip in ((azimuths[0], ragged[0], False), (azimuths[-1], ragged[-1], True)):
        corners = [centre + kit.polar(q, a, h) for q, h in ((front, z0), (r, z0), (r, z), (front, z))]
        mb.face(corners, [(0, z0), (0.07, z0), (0.07, z), (0, z)], WEATHERED, flip=flip)


def porch_marble(mb, frame, side, rng):
    lo, hi = D.NICHE_X - D.NICHE_R, D.NICHE_X + D.NICHE_R
    base = orders.base_moulding_profile(0.5, 0.14)
    for a, b in ((ANTA_X[0] + 0.62, lo), (hi, ANTA_X[1] - 0.62)):
        frame.run(mb, base, side * a, side * b, 0, WEATHERED)
        slab(mb, frame, side * a, side * b, 0.5, 1.9, -0.02, 0.07, WEATHERED, rng)
        top = rng.uniform(2.9, 4.4)
        corners = [(side * a, 1.9), (side * b, 1.9), (side * b, top), (side * a, top + rng.uniform(-0.6, 0.6))]
        broken_slab(mb, frame, corners, {2}, -0.02, 0.07, WEATHERED, rng, 0.05)
    x0, x1 = side * (ANTA_X[0] + 0.62), side * (ANTA_X[1] - 0.62)
    middle = side * (D.NICHE_X + 0.8)
    corners = [(x0, 13.05), (middle, 13.05), (middle, Z_LOW), (x0, Z_LOW)]
    broken_slab(mb, frame, corners, {0, 1}, -0.02, 0.07, WEATHERED, rng, 0.05)
    slab(mb, frame, side * D.RECESS_HALF_WIDTH, side * (ANTA_X[0] - ANTA_HALF + 0.05), 0, Z_LOW, -0.30, 0.02, WEATHERED, rng)


def barrel_map(r, zc):
    """u runs along Y, v is the arc length from the left springing; depth sinks into the vault."""
    return lambda u, v, depth: Vector((-(r + depth) * math.cos(v / r), u, zc + (r + depth) * math.sin(v / r)))


def coffered_barrel(mb, r, zc, y0, y1, across, along, mat, depths=(0.16, 0.28)):
    surface = barrel_map(r, zc)
    arc, length = math.pi * r, y1 - y0
    cell_v, cell_u = arc / across, length / along
    rib = min(cell_u, cell_v) * 0.13
    ledge = min(cell_u, cell_v) * 0.10
    steps = [(0, 0), (rib, 0), (rib + 0.02, depths[0]), (rib + ledge, depths[0]), (rib + ledge + 0.02, depths[1])]
    segments = max(3, round(48 / across))
    for i in range(across):
        for j in range(along):
            rect = (y0 + cell_u * j, y0 + cell_u * (j + 1), cell_v * i, cell_v * (i + 1))
            nested(mb, surface, rect, steps, mat, nu=1, nv=segments)


def recess():
    rng = random.Random(31)
    mb = kit.MeshBuilder("BlockRecess")
    for side in (-1, 1):
        recess_side(mb, side, rng)
    coffered_barrel(mb, D.RECESS_HALF_WIDTH, D.Z_RECESS_SPRINGING, D.BLOCK_FRONT_Y, D.RECESS_BACK_Y, 9, 4, STUCCO)
    recess_back(mb, rng)
    mb.to_object(COLLECTION)


def recess_side(mb, side, rng):
    frame = Frame("y", side * RECESS_WALL_X, -side)
    y0, y1 = D.BLOCK_FRONT_Y, D.RECESS_BACK_Y
    first, last = y0 + 0.95, y1 - 0.90
    Frame("y", side * (RECESS_WALL_X + 0.10), -side).wall(mb, y0, y1 + 0.10, 0, Z_LOW, BRICK)
    for y in (first, last):
        frame.place(big_pilaster(), y, 0)
    slab(mb, frame, y0 + 0.02, first - PILASTER_W / 2 + 0.04, 0, Z_LOW, -0.1, 0.0, WEATHERED, rng)
    slab(mb, frame, last + PILASTER_W / 2 - 0.04, y1, 0, Z_LOW, -0.1, 0.0, WEATHERED, rng)
    panelled_strip(mb, frame, *bay_outline(first, last), rng)


def panelled_strip(mb, frame, c0, c1, rng, swags=1):
    """The antique porch scheme: base, dado, string course, garland, tall slab, garland, upper slab."""
    frame.run(mb, orders.base_moulding_profile(Z_PLINTH, 0.14), c0, c1, 0, WEATHERED)
    rows = [(0.0, Z_STRING[0], []), (Z_STRING[1], Z_RELIEF_LOW[0], [])]
    courses(mb, frame, c0, c1, rows, 0.0, WEATHERED, rng, base=-0.1)
    string_course(mb, frame, c0, c1)
    relief_band(mb, frame, c0, c1, *Z_RELIEF_LOW, swags, base=-0.1)
    relief_band(mb, frame, c0, c1, *Z_RELIEF_HIGH, swags, base=-0.1)
    for z0, z1 in ((Z_RELIEF_LOW[1], Z_RELIEF_HIGH[0]), (Z_RELIEF_HIGH[1], Z_LOW)):
        slab(mb, frame, c0, c1, z0, z1, -0.1, 0.0, WEATHERED, rng)
        a, b = sorted((c0, c1))
        frame.border(mb, [(0, 0), (0.035, 0.0), (0.035, 0.03), (0.012, 0.07), (0, 0.07)], a + 0.12, b - 0.12, z0 + 0.14, z1 - 0.14, WEATHERED)


def recess_back(mb, rng):
    frame = Frame("x", D.RECESS_BACK_Y, -1)
    inner = D.DOOR_HALF_WIDTH + 0.82
    door = frame.rect(-D.DOOR_HALF_WIDTH, D.DOOR_HALF_WIDTH, 0, D.Z_DOOR_TOP)
    frame.wall(mb, -RECESS_WALL_X - 0.12, RECESS_WALL_X + 0.12, 0, Z_LOW, WEATHERED, [door], out=-0.06)
    for side in (-1, 1):
        panelled_strip(mb, frame, side * inner, side * RECESS_WALL_X, rng)
    door_surround(mb, frame, rng)
    door_reveal(mb, rng)
    lunette(mb, frame)


def door_surround(mb, frame, rng):
    w, z = D.DOOR_HALF_WIDTH, D.Z_DOOR_TOP
    profile = [(-0.06, 0), (0.12, 0), (0.12, 0.17), (0.135, 0.19), (0.16, 0.20), (0.16, 0.42), (0.175, 0.44), (0.20, 0.45), (0.20, 0.66)]
    profile += orders.cyma_reversa((0.20, 0.66), (0.30, 0.80), 8) + [(0.32, 0.80), (0.32, 0.88), (-0.06, 0.88)]
    path = [frame.at(-w, 0), frame.at(-w, z), frame.at(w, z), frame.at(w, 0)]
    mb.sweep(profile, path, WEATHERED, outward=frame.normal)
    o = 0.555
    corners = [(-w - o, 0.03), (-w - o, z + o), (w + o, z + o), (w + o, 0.03)]
    for p, q in zip(corners, corners[1:]):
        egg_row(mb, frame, p, q, 0.115, 0.16, 0.20)
    top = z + 0.88
    reach = w + 0.88
    slab(mb, frame, -reach, reach, top, top + 0.42, -0.06, 0.10, WEATHERED, rng)
    egg_row(mb, frame, (-reach + 0.12, top + 0.21), (reach - 0.12, top + 0.21), 0.21, 0.27, 0.10)
    cornice = with_soffit(orders.cornice_profile(0.62, 0.55), 0.05)
    z_cornice = top + 0.42
    path = [frame.at(-reach, z_cornice, 0), frame.at(-reach, z_cornice, 0.10), frame.at(reach, z_cornice, 0.10), frame.at(reach, z_cornice, 0)]
    mb.sweep(cornice, path, WEATHERED)
    count = 14
    for i in range(count):
        x = -reach + 0.2 + (2 * reach - 0.4) * i / (count - 1)
        frame.place(orders.modillion_mesh(0.20, 0.14, 0.26, WEATHERED), x, z_cornice + 0.62 * 0.44 - 0.14, 0.10 + 0.55 * 0.32)


def door_reveal(mb, rng):
    y0, y1 = D.DOOR_WALL_Y
    for side in (-1, 1):
        frame = Frame("y", side * D.DOOR_HALF_WIDTH, -side)
        frame.wall(mb, y0, y1, 0, D.Z_DOOR_TOP, WEATHERED, out=-0.03)
        courses(mb, frame, y0 + 0.06, y1, [(0, 3.1, []), (3.1, 6.4, []), (6.4, 9.3, []), (9.3, D.Z_DOOR_TOP, [])], 0.0, WEATHERED, rng, base=-0.04)
    w, z = D.DOOR_HALF_WIDTH + 0.04, D.Z_DOOR_TOP
    mb.polygon([(-w, y1, z), (w, y1, z), (w, y0 + 0.06, z), (-w, y0 + 0.06, z)], WEATHERED, x_dir=(1, 0, 0))


def lunette(mb, frame):
    r, z = D.RECESS_HALF_WIDTH, D.Z_RECESS_SPRINGING
    outline = [frame.at(x, h, -0.12) for x, h in kit.arc_points(0, z, r + 0.02, 0, 180, 48)]
    mb.polygon(outline, BRICK, x_dir=(1, 0, 0))
    arch_band(mb, frame, 0, z, r - 0.85, r + 0.02, -0.12, 0.0, segments=48)
    frame.box(mb, -r + 0.3, r - 0.3, z - 0.03, z + 0.30, -0.14, 0.05, WEATHERED)


def leaf_mesh():
    name = "block_door_leaf"
    if name in bpy.data.meshes:
        return bpy.data.meshes[name]
    mb = kit.MeshBuilder(name)
    margin = 0.30
    panels = [(0.28, 0.78, True), (1.10, 4.25, False), (4.55, 5.00, True), (5.28, 6.72, False), (6.96, 7.28, True)]
    for frame in (Frame("x", -LEAF_T / 2, -1), Frame("x", LEAF_T / 2, 1)):
        rects = [frame.rect(margin, LEAF_W - margin, z0, z1) for z0, z1, _ in panels]
        frame.wall(mb, 0, LEAF_W, 0, LEAF_H, BRONZE, rects)
        for rect, (z0, z1, small) in zip(rects, panels):
            leaf_panel(mb, frame, rect, small)
        leaf_studs(mb, frame, panels, margin)
        leaf_plates(mb, frame, panels[1])
    mb.box(0, LEAF_W, -LEAF_T / 2, LEAF_T / 2, 0, LEAF_H, BRONZE, skip="yY")
    return mb.to_mesh()


def leaf_panel(mb, frame, rect, small):
    area = (rect.x0, rect.x1, rect.z0, rect.z1)
    if small:
        steps = [(0, 0), (0.02, -0.02), (0.045, -0.02), (0.06, 0.02)]
    else:
        steps = [(0, 0), (0.02, -0.03), (0.06, -0.03), (0.085, 0.015), (0.20, 0.02), (0.22, -0.005), (0.25, -0.005), (0.27, 0.035)]
    nested(mb, frame.sunk, area, steps, BRONZE)


def leaf_studs(mb, frame, panels, margin):
    for c in (margin / 2, LEAF_W - margin / 2):
        for z in np.linspace(0.16, LEAF_H - 0.12, 19):
            stud(mb, frame, c, z)
    rails = [0.13] + [(a[1] + b[0]) / 2 for a, b in zip(panels, panels[1:])] + [LEAF_H - 0.12]
    heights = rails + [(z0 + z1) / 2 for z0, z1, small in panels if small]
    for z in heights:
        depth = -0.02 if any(z0 < z < z1 for z0, z1, _ in panels) else 0.0
        for c in np.linspace(margin + 0.18, LEAF_W - margin - 0.18, 5):
            stud(mb, frame, c, z, depth)


def stud(mb, frame, c, z, out=0.0, backed=False):
    rings = [(0.042, 0.0), (0.042, 0.012), (0.030, 0.035), (0.0, 0.050)]
    angles = np.radians(np.linspace(0, 360, 9))
    points = [[frame.at(c + frame.k * r * math.cos(a), z + r * math.sin(a), out + h) for a in angles] for r, h in rings]
    mb.grid(points, angles * 0.042, [0, 0.012, 0.04, 0.075], BRONZE)
    if backed:
        mb.polygon(points[0][:-1], BRONZE, flip=True)
    for sign in (-1, 1):
        tip = frame.at(c + frame.k * sign * 0.105, z, out)
        ridge = frame.at(c + frame.k * sign * 0.036, z, out + 0.028)
        low, high = (frame.at(c + frame.k * sign * 0.036, z + h, out) for h in (-0.026, 0.026))
        uv = [(0, 0), (0.07, 0.0), (0, 0.03)]
        mb.face([low, tip, ridge], uv, BRONZE, flip=sign < 0)
        mb.face([tip, high, ridge], uv, BRONZE, flip=sign < 0)


def leaf_plates(mb, frame, panel):
    z = panel[0] + 1.35
    for c in (LEAF_W / 2 - 0.33, LEAF_W / 2 + 0.33):
        s0, s1 = frame.span(c - 0.12, c + 0.12)
        steps = [(0, 0.035), (0.0, 0.0), (0.02, 0.0), (0.03, 0.022)]
        nested(mb, frame.sunk, (s0, s1, z - 0.19, z + 0.19), steps, BRONZE)
    for dz in (-0.09, 0.09):
        stud(mb, frame, LEAF_W / 2, z + dz, -0.035)


def bar(mb, frame, p, q, width, out0, out1, mat):
    (c0, z0), (c1, z1) = p, q
    direction = frame.at(c1, z1) - frame.at(c0, z0)
    length = direction.length
    x = direction.normalized()
    y = -frame.normal
    matrix = Matrix((x, y, x.cross(y))).transposed().to_4x4()
    matrix.translation = frame.at(c0, z0)
    mb.box(0, length, -out1, -out0, -width / 2, width / 2, mat, "", matrix)


def scale_screen_mesh():
    """Fish-scale tracery of one bay of the door screen: rows of half rings, each row shifted by half a scale."""
    name = "block_door_scales"
    if name in bpy.data.meshes:
        return bpy.data.meshes[name]
    mb = kit.MeshBuilder(name)
    rows = round((Z_SCREEN_BAY[1] - Z_SCREEN_BAY[0]) / SCALE_R)
    for row in range(rows):
        for k in range(-4, 5):
            if (k + row) % 2 == 0:
                scale_ring(mb, k * SCALE_R, row * SCALE_R, 90 if k == -4 else 180, 90 if k == 4 else 0)
    return mb.to_mesh()


def scale_ring(mb, x, z, start_deg, end_deg, bar=0.017, depth=0.030):
    angles = np.radians(np.linspace(start_deg, end_deg, 1 + abs(start_deg - end_deg) // 30))
    outer, inner = SCALE_R + bar / 2, SCALE_R - bar / 2
    corners = [(inner, 0), (outer, 0), (outer, depth), (inner, depth), (inner, 0)]
    points = [[Vector((x + r * math.cos(a), y, z + r * math.sin(a))) for a in angles] for r, y in corners]
    mb.grid(points, angles * SCALE_R, [0, bar, bar + depth, 2 * bar + depth, 2 * (bar + depth)], BRONZE)


def door_screen(mb):
    """Bronze screen above the transom: six tall bays between flat mullions, moulded on both faces."""
    front, back = Frame("x", SCREEN_Y[0], -1), Frame("x", SCREEN_Y[1], 1)
    w, (z0, z1) = D.DOOR_HALF_WIDTH, Z_SCREEN_BAY
    centres = [SCREEN_BAY_PITCH * (k - 2.5) for k in range(6)]
    bays = [(c - SCREEN_BAY_HALF, c + SCREEN_BAY_HALF) for c in centres]
    rim = [(0, 0), (0.018, 0), (0.018, 0.018), (0.006, 0.035), (0, 0.035)]
    for frame in (front, back):
        frame.wall(mb, -w, w, Z_TRANSOM[1], D.Z_DOOR_TOP, BRONZE, [frame.rect(*bay, z0, z1) for bay in bays])
        for a, b in bays:
            frame.border(mb, rim, a - 0.05, b + 0.05, z0 - 0.05, z1 + 0.05, BRONZE)
    for c, bay in zip(centres, bays):
        front.reveal(mb, front.rect(*bay, z0, z1), SCREEN_Y[1] - SCREEN_Y[0], BRONZE)
        kit.place(scale_screen_mesh(), COLLECTION, (c, (SCREEN_Y[0] + SCREEN_Y[1]) / 2 - 0.015, z0))


def bronze_door():
    mb = kit.MeshBuilder("BlockDoorBronze")
    frame = Frame("x", BRONZE_FRONT_Y, -1)
    w = D.DOOR_HALF_WIDTH
    jamb_y = -27.44
    for side in (-1, 1):
        x0, x1 = sorted((side * (LEAF_W + 0.01), side * w))
        mb.box(x0, x1, jamb_y, D.DOOR_WALL_Y[1] - 0.06, 0, Z_TRANSOM[0], BRONZE, skip="zYX" if side > 0 else "zYx")
        rear = Frame("x", D.DOOR_WALL_Y[1] - 0.06, 1)
        steps = [(0, 0), (0.10, 0), (0.11, -0.02), (0.14, -0.02), (0.16, 0.03)]
        for z0, z1 in ((0.0, 2.6), (2.6, 5.2), (5.2, Z_TRANSOM[0])):
            nested(mb, rear.sunk, (*rear.span(x0, x1), z0, z1), steps, BRONZE)
        mesh = orders.pilaster_mesh(Z_TRANSOM[0], 0.58, 0.24, BRONZE, BRONZE)
        Frame("x", jamb_y, -1).place(mesh, side * 2.555, 0)
    z0, z1 = Z_TRANSOM
    entablature = with_ledge(orders.architrave_profile(0.36))
    frame.run(mb, entablature, -w, w, z0, BRONZE)
    frame.run(mb, orders.cornice_profile(z1 - z0 - 0.36, 0.16), -w, w, z0 + 0.36, BRONZE)
    mb.box(-w, w, BRONZE_FRONT_Y, D.DOOR_WALL_Y[1] - 0.06, z0, z1, BRONZE, skip="yxX")
    rear = Frame("x", D.DOOR_WALL_Y[1] - 0.06, 1)
    rear.run(mb, raised(orders.architrave_profile(0.36), 0.006), -w, w, z0, BRONZE)
    rear.run(mb, raised(orders.cornice_profile(0.62, 0.20), 0.006), -w, w, z1 - 0.62, BRONZE)
    door_screen(mb)
    mb.to_object(COLLECTION)
    hinge_y = D.DOOR_WALL_Y[1] - 0.02
    kit.place(leaf_mesh(), COLLECTION, (-LEAF_W, hinge_y, 0.02), math.radians(LEAF_OPEN_DEG))
    kit.place(leaf_mesh(), COLLECTION, (LEAF_W, hinge_y, 0.02), math.radians(180 - LEAF_OPEN_DEG))


def cylinder_y(x):
    return -math.sqrt(D.ROTUNDA_R**2 - x**2)


def passage():
    rng = random.Random(47)
    mb = kit.MeshBuilder("BlockPassage")
    for side in (-1, 1):
        passage_side(mb, side, rng)
    passage_vault(mb, rng)
    passage_front(mb, rng)
    door_entablature(mb)
    passage_lunette(mb)
    mb.to_object(COLLECTION)


def passage_side(mb, side, rng):
    """Dado, one tall giallo panel in a verde antico border, a moulding and five upright slabs between the capitals."""
    frame = Frame("y", side * D.PASSAGE_HALF_WIDTH, -side)
    y0, y1 = D.PASSAGE_FRONT_Y, PASSAGE_PILASTER_BACK_Y
    frame.wall(mb, y0, cylinder_y(D.PASSAGE_HALF_WIDTH), 0, D.Z_ARCH_SPRINGING, PAVONAZZETTO)
    z_base, z_cap, z_panel = Z_PASSAGE_DADO
    z_string, z_register = Z_PASSAGE_STRING
    for a, b in slab_spans(y0, y1, 1.6, rng):
        slab(mb, frame, a, b, z_base, z_cap, 0.0, 0.030, PAVONAZZETTO, rng, bevel=0.003)
    frame.run(mb, [(0, 0), *orders.base_moulding_profile(z_base, 0.16), (0, z_base)], y0, y1, 0, WHITE)
    frame.run(mb, raised(orders.architrave_profile(z_panel - z_cap), 0.04, 2.5), y0, y1, z_cap, WHITE)
    giallo_panel(mb, frame, y0 + 0.02, y1 - 0.02, z_panel, z_string, rng, fresco=side > 0)
    frame.run(mb, raised(orders.architrave_profile(z_register - z_string), 0.03, 1.8), y0, y1, z_string, GIALLO)
    stations = np.linspace(y0, y1, 6)
    for k, (a, b) in enumerate(zip(stations, stations[1:])):
        slab(mb, frame, a, b, z_register, D.Z_INNER_CORNICE_BOTTOM + 0.02, 0.0, 0.026, GIALLO if k % 2 else AFRICANO, rng, bevel=0.002)


def giallo_panel(mb, frame, c0, c1, z0, z1, rng, fresco):
    """Tall field of patched slabs. The west wall keeps the trace of a small aedicule above a plastered lower field."""
    border = 0.17
    verde_border(mb, frame, c0, c1, z0, z1, border)
    a, b, low, high = c0 + border, c1 - border, z0 + border, z1 - border
    if fresco:
        z_band, z_arch = Z_FRESCO
        slab(mb, frame, a, b, low, z_band, 0.006, 0.018, STUCCO, rng, bevel=0.002)
        low = z_band + border
        frame.box(mb, a, b, z_band, low, 0.006, 0.030, GREEN)
        for z in (z_band - 0.040, low):
            frame.run(mb, VERDE_FILLET, a, b, z, WHITE, out=0.006)
        arch_band(mb, frame, FRESCO_Y, z_arch, 0.36, 0.50, 0.010, 0.024, segments=24, mat=GREEN)
        for c in (FRESCO_Y - 0.50, FRESCO_Y + 0.36):
            frame.box(mb, c, c + 0.14, low, z_arch, 0.010, 0.024, GREEN)
    patchwork(mb, frame, a, b, low, high, rng)


def verde_border(mb, frame, c0, c1, z0, z1, width):
    s0, s1 = frame.span(c0, c1)
    steps = [(0, 0.0), (0, -0.030), (width, -0.030), (width, -0.006)]
    nested(mb, frame.sunk, (s0, s1, z0, z1), steps, GREEN, back=GIALLO)
    frame.border(mb, VERDE_FILLET, c0 + width, c1 - width, z0 + width, z1 - width, WHITE, out=0.006)


def slab_spans(start, end, length, rng):
    edges = block_edges(start, end, length, rng)
    return list(zip(edges, edges[1:]))


def patchwork(mb, frame, c0, c1, z0, z1, rng):
    """Old revetment pieced from slabs of different height and tone."""
    for a, b in slab_spans(c0, c1, 1.35, rng):
        for low, high in slab_spans(z0, z1, 1.7, rng):
            slab(mb, frame, a, b, low, high, 0.006, 0.018, rng.choice([GIALLO, GIALLO_ROSA, GIALLO_ROSA]), rng, bevel=0.002)


def vault_section(depth):
    """(x, z, run) points of the stilted arch, from the left jamb over the crown to the right jamb."""
    r, z_foot, z_spring = D.PASSAGE_HALF_WIDTH - depth, D.Z_ARCH_SPRINGING, D.Z_ENTRANCE_ARCH_SPRINGING
    arch = kit.arc_points(0, z_spring, r, 180, 0, 64)
    points = [(-r, z_foot), *arch, (r, z_foot)]
    runs = np.concatenate([[0], np.cumsum([math.dist(p, q) for p, q in zip(points, points[1:])])])
    return points, runs


def vault_soffit(mb, depth, y0, y1, mat, rng, slabs=1):
    """Vault surface between y0 and y1; either end may be a function of x. Each slab has its own place in the stone."""
    points, runs = vault_section(depth)
    ends = [[y(x) if callable(y) else y for y in (y0, y1)] for x, _ in points]
    edges = np.linspace(0, len(points) - 1, slabs + 1).round().astype(int)
    for first, last in zip(edges, edges[1:]):
        du, dv = shift(rng) if slabs > 1 else (0.0, 0.0)
        part = slice(first, last + 1)
        rows = [[Vector((x, y, z)) for y in pair] for (x, z), pair in zip(points[part], ends[part])]
        us = np.array(ends[part]) + du
        mb.grid(rows, us, np.repeat(runs[part][:, None] + dv, 2, axis=1), mat)


def vault_step(mb, outer_depth, inner_depth, y, mat, flip=False):
    """Upright face between two vault surfaces; it looks into the rotunda unless flipped."""
    (outer, _), (inner, runs) = vault_section(outer_depth), vault_section(inner_depth)
    rows = [[Vector((x, y, z)) for x, z in section] for section in (outer, inner)]
    mb.grid(rows, runs, [0, inner_depth - outer_depth], mat, flip)


def vault_ring(mb, depth, y_front, y_back, mat, rng, slabs):
    """Transverse rib: soffit, front and rear face."""
    vault_soffit(mb, depth, y_back, y_front, mat, rng, slabs)
    vault_step(mb, VAULT_BRICK_DEPTH, depth, y_front, mat)
    vault_step(mb, VAULT_BRICK_DEPTH, depth, y_back, mat, flip=True)


def passage_vault(mb, rng):
    """Veined marble facing behind the archivolt, bare brick, a marble rib in front of the lunette."""
    vault_soffit(mb, 0.0, VAULT_FACING_Y, cylinder_y, GIALLO_PALE, rng, slabs=9)
    vault_step(mb, VAULT_BRICK_DEPTH, 0.0, VAULT_FACING_Y, GIALLO_PALE, flip=True)
    vault_soffit(mb, VAULT_BRICK_DEPTH, D.PASSAGE_FRONT_Y, VAULT_FACING_Y, BRICK, rng)
    vault_ring(mb, VAULT_RIB_DEPTH, *VAULT_RIB_Y, GIALLO_PALE, rng, slabs=9)
    vault_ring(mb, VAULT_FILLET_DEPTH, *VAULT_FILLET_Y, WHITE, rng, slabs=5)


def passage_front(mb, rng):
    """Plain marble wall round the door: a raised border at the opening, flat slabs beside it."""
    frame = Frame("x", D.PASSAGE_FRONT_Y, 1)
    w, r, z_top = D.DOOR_HALF_WIDTH, D.PASSAGE_HALF_WIDTH, Z_DOOR_ARCHITRAVE
    door = frame.rect(-w, w, 0, D.Z_DOOR_TOP)
    frame.wall(mb, -r, r, 0, z_top + 2.2, WEATHERED, [door], out=-0.05)
    border = w + DOOR_BORDER
    for side in (-1, 1):
        for z0, z1 in ((0.0, 5.10), (5.10, 8.72), (8.72, D.Z_DOOR_TOP)):
            slab(mb, frame, side * w, side * border, z0, z1, -0.05, 0.045, WEATHERED, rng, bevel=0.004)
        for z0, z1 in ((0.0, 4.20), (4.20, 7.90), (7.90, z_top)):
            slab(mb, frame, side * border, side * r, z0, z1, -0.05, 0.0, WEATHERED, rng, bevel=0.004)
    stations = [-border, -1.15, 1.40, border]
    for a, b in zip(stations, stations[1:]):
        slab(mb, frame, a, b, D.Z_DOOR_TOP, z_top, -0.05, 0.045, WEATHERED, rng, bevel=0.004)


def door_entablature(mb):
    """Entablature over the inside of the door after Desgodetz, plate XVII."""
    frame, r, z = Frame("x", D.PASSAGE_FRONT_Y, 1), D.PASSAGE_HALF_WIDTH, Z_DOOR_ARCHITRAVE
    for profile in (DOOR_ARCHITRAVE, DOOR_FRIEZE, DOOR_CORNICE):
        frame.run(mb, profile, -r, r, z, WEATHERED, cap=False)
    egg_row(mb, frame, (-r, z + 0.690), (r, z + 0.690), 0.145, 0.135, 0.120, relief=0.070)
    egg_row(mb, frame, (-r, z + 0.263), (r, z + 0.263), 0.10, 0.060, 0.022, relief=0.024)


def passage_lunette(mb):
    """Bare brick lunette with a flat relieving arch and two small vents at its foot."""
    frame = Frame("x", D.PASSAGE_FRONT_Y, 1)
    r, z = D.PASSAGE_HALF_WIDTH - VAULT_BRICK_DEPTH, D.Z_ENTRANCE_ARCH_SPRINGING
    foot = math.degrees(math.asin((Z_DOOR_ARCHITRAVE + 2.20 - z) / r))
    vents = [frame.arch(c, 0.35, 14.70, 15.20, 12) for c in LUNETTE_VENTS]
    surface = frame.surface()
    loops = [[surface(s, h) for s, h in vent.outline()] for vent in vents]
    mb.polygon([surface(s, h) for s, h in kit.arc_points(0, z, r, foot, 180 - foot, 48)], BRICK, loops, x_dir=frame.right)
    for vent in vents:
        opening(mb, frame, vent, 0.55, BRICK)
    arch_band(mb, frame, 0, 11.80, 4.05, 4.65, 0.0, 0.008, a0=48, a1=132, segments=40)


def putlogs(frame, c0, c1, zs, rng):
    holes = []
    for z in zs:
        c = c0 + rng.uniform(0.6, 1.8)
        while c < c1 - 0.4:
            if rng.random() < 0.62:
                holes.append(frame.rect(c - 0.065, c + 0.065, z, z + 0.13))
            c += rng.uniform(2.2, 3.1)
    return holes


def clear_of(holes, blockers, margin=0.35):
    return [h for h in holes if not any(h.x1 > b.x0 - margin and h.x0 < b.x1 + margin and h.z1 > b.z0 - margin and h.z0 < b.z1 + margin for b in blockers)]


def upper_front(mb, rng):
    frame = Frame("x", D.BLOCK_FRONT_Y, -1)
    arch = frame.arch(0, D.RECESS_HALF_WIDTH, Z_ARCHITRAVE, D.Z_RECESS_SPRINGING, 48)
    windows = [frame.rect(side * 3.87 - 0.45, side * 3.87 + 0.45, 25.05, 25.85) for side in (-1, 1)]
    beams = clear_of(putlogs(frame, -16.0, 16.0, (23.4, 26.1, 28.6), rng), windows)
    frame.wall(mb, -D.BLOCK_HALF_WIDTH, D.BLOCK_HALF_WIDTH, Z_ARCHITRAVE, D.Z_BLOCK_TOP, BRICK, [arch, *windows, *beams])
    for hole in windows:
        opening(mb, frame, hole, 0.9, BRICK)
    for hole in beams:
        opening(mb, frame, hole, 0.3, BRICK)
    arch_band(mb, frame, 0, D.Z_RECESS_SPRINGING, D.RECESS_HALF_WIDTH, D.RECESS_HALF_WIDTH + 0.9, 0.0, 0.03, segments=64)


def upper_flank(mb, side, rng):
    frame = flank_frame(side, D.BLOCK_HALF_WIDTH)
    y0, y1 = D.BLOCK_FRONT_Y, -21.9
    windows = [frame.rect(-31.0, -30.2, 23.3, 24.4), frame.rect(-26.6, -25.9, 24.6, 25.6), frame.rect(-27.4, -26.7, 19.0, 19.9)]
    beams = clear_of(putlogs(frame, y0, -22.8, (18.6, 20.6, 23.0, 25.2, 27.4, 29.2), rng), windows)
    frame.wall(mb, y0, y1, 17.0, D.Z_BLOCK_TOP, BRICK, windows + beams)
    for hole in windows:
        opening(mb, frame, hole, 0.8, BRICK)
        lintel(mb, frame, hole, rng)
    for hole in beams:
        opening(mb, frame, hole, 0.3, BRICK)
    arch_band(mb, frame, -27.9, 22.45, 4.1, 4.75, 0.0, 0.025, 6, 174, 48)


def lintel(mb, frame, hole, rng):
    c0, c1 = frame.k * hole.x0, frame.k * hole.x1
    a, b = sorted((c0, c1))
    slab(mb, frame, a - 0.18, b + 0.18, hole.z1, hole.z1 + 0.22, -0.1, 0.04, WEATHERED, rng)
    slab(mb, frame, a - 0.18, b + 0.18, hole.z0 - 0.16, hole.z0, -0.1, 0.06, WEATHERED, rng)


def roofline_x(z):
    """Distance from the axis at which the portico tile bed reaches height z on the block front."""
    return (D.Z_PEDIMENT_APEX + 0.03 - z) / ROOF_SLOPE


def half_cornice(mb, profile, mat, z0, side, inner_end):
    """One moulding from inner_end(z) on the front, round the corner and along the flank into the drum."""
    x, y, back = D.BLOCK_HALF_WIDTH, D.BLOCK_FRONT_Y, CORNICE_BACK_Y
    rows, us = [], []
    for out, up in profile:
        z, end = z0 + up, inner_end(z0 + up)
        row = [Vector((side * end, y - out, z)), Vector((side * (x + out), y - out, z)), Vector((side * (x + out), back, z))]
        u = [end, x + out, x + out + (back - y + out)]
        rows.append(row if side > 0 else row[::-1])
        us.append(u if side > 0 else [-value for value in u[::-1]])
    mb.grid(rows, np.array(us), kit._cumulative(profile), mat)


def ragged_block(mb, frame, profile, mat, c0, c1, z0, rng, wear=None, shear=None):
    """One cornice block. wear shortens the projection station by station; shear(z) replaces the end c0."""
    count = 1 if wear is None else max(3, round(abs(c1 - c0) / 0.3))
    factors = [1.0 if wear is None else rng.uniform(*wear) for _ in range(count + 1)]
    push = rng.uniform(-0.012, 0.012)
    stations = np.linspace(c0, c1, count + 1)
    rows, us = [], []
    for out, up in profile:
        cs = [shear(z0 + up), *stations[1:]] if shear else list(stations)
        reach = [out * f + push if out > 0.02 else out for f in factors]
        pairs = sorted(zip((frame.k * c for c in cs), reach))
        rows.append([frame.at(frame.k * s, z0 + up, r) for s, r in pairs])
        us.append([s for s, _ in pairs])
    du, dv = shift(rng)
    mb.grid(rows, np.array(us) + du, np.array(kit._cumulative(profile)) + dv, mat)
    for column, flip in ((0, False), (-1, True)):
        mb.polygon([row[column] for row in rows], mat, x_dir=frame.normal, flip=flip, uv_offset=(du, dv))


def block_edges(c0, c1, length, rng):
    count = max(1, round(abs(c1 - c0) / length))
    pitch = (c1 - c0) / count
    return [c0 + pitch * (i + (rng.uniform(-0.18, 0.18) if 0 < i < count else 0)) for i in range(count + 1)]


def cornice_blocks(mb, profile, mat, z0, side, inner_end, rng, length, missing=0.0, broken=0.0):
    x, y, reach, gap = D.BLOCK_HALF_WIDTH, D.BLOCK_FRONT_Y, 0.85, 0.007
    corner = [(side * (x - reach), y, z0), (side * x, y, z0), (side * x, y + reach, z0)]
    mb.sweep(profile, corner if side > 0 else corner[::-1], mat, cap=True)
    front, flank_wall = Frame("x", y, -1), flank_frame(side, x)
    inner = inner_end(z0)
    runs = [(front, block_edges(side * inner, side * (x - reach), length, rng), side)]
    runs.append((flank_wall, block_edges(y + reach, CORNICE_BACK_Y, length, rng), 1))
    for frame, edges, direction in runs:
        for i, (a, b) in enumerate(zip(edges, edges[1:])):
            shear = (lambda z: side * inner_end(z)) if frame is front and i == 0 else None
            fate = rng.random()
            a, b = a + gap * direction, b - gap * direction
            if fate < missing:
                brick_stump(mb, frame, a, b, z0, rng)
            else:
                ragged_block(mb, frame, profile, mat, a, b, z0, rng, (0.55, 0.95) if fate < missing + broken else None, shear)


def brick_stump(mb, frame, a, b, z0, rng):
    for low, high, reach in ((0.624, 0.74, 0.62), (0.744, 0.86, 0.50)):
        ragged_block(mb, frame, [(0.10, low), (reach, low), (reach, high), (0.10, high)], BRICK, a, b, z0, rng, (0.55, 1.0))


def upper_cornices(mb, rng):
    centre = lambda z: 0.0
    for side in (-1, 1):
        z = D.Z_CORNICE_2[0]
        cornice_blocks(mb, CORNICE_BED, WEATHERED, z, side, roofline_x, rng, 1.9)
        half_cornice(mb, CORNICE_2_CORE, BRICK, z, side, roofline_x)
        cornice_blocks(mb, CORNICE_2_CORONA, WEATHERED, z, side, roofline_x, rng, 1.2, 0.30, 0.25)
        z = D.Z_CORNICE_3[0]
        cornice_blocks(mb, CORNICE_BED, WEATHERED, z, side, centre, rng, 1.9)
        half_cornice(mb, CORNICE_3_CORE, BRICK, z, side, centre)
        cornice_blocks(mb, CORNICE_3_CROWN, WEATHERED, z, side, centre, rng, 1.9, 0.0, 0.12)


def chipped_modillion(index):
    name = f"block_modillion_broken_{index}"
    if name in bpy.data.meshes:
        return bpy.data.meshes[name]
    rng, n = random.Random(500 + index), 4
    width, height, depth = MODILLION
    xs, zs = np.linspace(-width / 2, width / 2, n + 1), np.linspace(0, height, n + 1)
    tip = [[Vector((x, -depth * rng.uniform(0.2, 0.6), z)) for x in xs] for z in zs]
    mb = kit.MeshBuilder(name)
    mb.grid(tip, xs, zs, WEATHERED)
    loop = tip[0][:-1] + [row[-1] for row in tip[:-1]] + tip[-1][:0:-1] + [row[0] for row in tip[:0:-1]]
    run = 0.0
    for p, q in zip(loop, loop[1:] + loop[:1]):
        step = math.hypot(q.x - p.x, q.z - p.z)
        mb.face([(p.x, 0, p.z), (q.x, 0, q.z), q, p], [(run, 0), (run + step, 0), (run + step, -q.y), (run, -p.y)], WEATHERED)
        run += step
    return mb.to_mesh(smooth_angle=45)


def hang_modillions(frame, positions, z, rng, missing, broken):
    for c in positions:
        fate = rng.random()
        if fate < missing:
            continue
        mesh = chipped_modillion(rng.randrange(3)) if fate < missing + broken else orders.modillion_mesh(*MODILLION, WEATHERED)
        frame.place(mesh, c, z + 0.215, 0.13)


def upper_modillions(rng):
    front = Frame("x", D.BLOCK_FRONT_Y, -1)
    pitch = 1.10
    corner = D.BLOCK_HALF_WIDTH + 0.13 + MODILLION[0] / 2 - 0.42
    third = [corner - pitch * i for i in range(16) if corner - pitch * i > 0]
    second = [x for x in third if x > roofline_x(D.Z_CORNICE_2[0] + 0.2) + 0.45]
    along = [D.BLOCK_FRONT_Y + 0.08 + pitch * i for i in range(10)]
    for side in (-1, 1):
        flank_wall = flank_frame(side, D.BLOCK_HALF_WIDTH)
        for positions, z, missing, broken in ((second, D.Z_CORNICE_2[0], 0.12, 0.25), (third, D.Z_CORNICE_3[0], 0.06, 0.14)):
            hang_modillions(front, [side * x for x in positions], z, rng, missing, broken)
            hang_modillions(flank_wall, along, z, rng, missing, broken)


def upper_pediment(mb, rng):
    """Second pediment: the cornice section reduced to a relief of 0.80 m on the brick front."""
    thickness, flatten, squash = 0.95, 0.80 / 1.10, 0.95 / 1.06
    base, apex, tip = D.Z_UPPER_PEDIMENT_BASE, D.Z_UPPER_PEDIMENT_APEX, D.BLOCK_HALF_WIDTH + 0.95
    slope = math.atan2(apex - base, tip)
    for profile, mat in ((CORNICE_BED, WEATHERED), (CORNICE_2_CORE, BRICK), (CORNICE_2_CORONA, WEATHERED)):
        rows, us = [], []
        for out, up in profile:
            drop = (thickness - up * squash) / math.cos(slope)
            end = tip - drop / math.tan(slope)
            y = D.BLOCK_FRONT_Y - out * flatten
            rows.append([Vector((-end, y, base - 0.02)), Vector((0, y, apex - drop)), Vector((end, y, base - 0.02))])
            half = end / math.cos(slope)
            us.append([-half, 0, half])
        mb.grid(rows, np.array(us), kit._cumulative(profile), mat)
    raking_modillions(thickness, flatten, squash, slope, apex, rng)
    for side in (-1, 1):
        x, y = D.BLOCK_HALF_WIDTH - 0.01, D.BLOCK_FRONT_Y + 0.02
        back = [(side * x, y, base), (side * tip, y, base), (side * x, y, base + (tip - x) * math.tan(slope))]
        mb.polygon(back, WEATHERED, x_dir=(1, 0, 0), flip=side > 0)


def raking_modillions(thickness, flatten, squash, slope, apex, rng):
    mesh = orders.modillion_mesh(MODILLION[0], round(MODILLION[1] * squash, 2), round(MODILLION[2] * flatten, 2), WEATHERED)
    drop = (thickness - 0.215 * squash) / math.cos(slope)
    for side in (-1, 1):
        for i in range(14):
            if rng.random() < 0.22:
                continue
            x = (0.75 + 1.10 * i) * math.cos(slope)
            obj = kit.place(mesh, COLLECTION, (side * x, D.BLOCK_FRONT_Y - 0.13 * flatten, apex - drop - x * math.tan(slope)))
            obj.rotation_euler = (0, side * slope, 0)


def upper_zone():
    rng = random.Random(77)
    mb = kit.MeshBuilder("BlockUpper")
    upper_front(mb, rng)
    for side in (-1, 1):
        upper_flank(mb, side, rng)
    upper_cornices(mb, rng)
    upper_pediment(mb, rng)
    upper_modillions(rng)
    mb.to_object(COLLECTION)


def roof():
    mb = kit.MeshBuilder("BlockRoof")
    edge, front = D.BLOCK_HALF_WIDTH + ROOF_REACH, D.BLOCK_FRONT_Y - ROOF_REACH
    columns = np.linspace(-edge, edge, 41)
    steps = np.linspace(0, 1, 9)
    ys = np.array([[front + (cylinder_drum(x) - front) * t for x in columns] for t in steps])
    rows = [[(x, y, roof_z(x, y)) for x, y in zip(columns, line)] for line in ys]
    mb.grid(rows, columns, ys, LEAD)
    for x in np.arange(-15.75, 16.0, 0.75):
        lead_roll(mb, x, front, cylinder_drum(x) - 0.12)
    drip = [(-0.03, -0.09), (0, -0.09), (0, -0.006), (-0.012, 0)]
    z = roof_z(edge, front)
    path = [(-edge, CORNICE_BACK_Y, z), (-edge, front, z), (edge, front, z), (edge, CORNICE_BACK_Y, z)]
    mb.sweep(drip, path, LEAD)
    mb.to_object(COLLECTION)


def roof_z(x, y):
    inward = min(D.BLOCK_HALF_WIDTH + ROOF_REACH - abs(x), y - D.BLOCK_FRONT_Y + ROOF_REACH)
    return D.Z_BLOCK_TOP + 0.004 + 0.045 * min(max(inward, 0.0) / 3.0, 1.0)


def cylinder_drum(x):
    return -math.sqrt(D.DRUM_R**2 - x**2)


def lead_roll(mb, x, y0, y1):
    profile = [(-0.030, 0), (-0.026, 0.030), (0, 0.045), (0.026, 0.030), (0.030, 0)]
    rows = [[(x + dx, y, roof_z(x, y) - 0.002 + dz) for dx, dz in profile] for y in np.linspace(y0, y1, 6)]
    mb.grid(rows, [0, 0.03, 0.06, 0.09, 0.12], np.linspace(y0, y1, 6), LEAD)
    mb.polygon(rows[0], LEAD, flip=True)


def build():
    flank(-1)
    flank(1)
    porch_wall()
    recess()
    bronze_door()
    passage()
    upper_zone()
    roof()
