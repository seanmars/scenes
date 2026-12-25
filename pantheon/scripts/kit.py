"""Mesh, UV and material toolkit shared by every part. UVs are authored in metres and scaled by the texture size."""

import json
import math
from pathlib import Path

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector
from mathutils.geometry import tessellate_polygon

ROOT = Path(__file__).resolve().parents[1]
PBR_DIR = ROOT / "textures" / "pbr"

FALLBACK = {
    "brick_roman": ((0.40, 0.27, 0.19), 0.92, 0.0),
    "roof_tile": ((0.45, 0.24, 0.15), 0.90, 0.0),
    "cobble_sampietrini": ((0.12, 0.12, 0.12), 0.75, 0.0),
    "paving_portico": ((0.45, 0.44, 0.42), 0.55, 0.0),
    "dome_concrete": ((0.55, 0.51, 0.45), 0.88, 0.0),
    "granite_grey": ((0.32, 0.33, 0.34), 0.55, 0.0),
    "granite_pink": ((0.45, 0.32, 0.29), 0.55, 0.0),
    "porphyry_red": ((0.20, 0.05, 0.06), 0.25, 0.0),
    "marble_green": ((0.05, 0.12, 0.08), 0.22, 0.0),
    "bronze_patina": ((0.14, 0.11, 0.07), 0.45, 0.9),
    "wood_beam": ((0.14, 0.09, 0.06), 0.85, 0.0),
    "marble_weathered": ((0.62, 0.57, 0.49), 0.75, 0.0),
    "marble_white": ((0.74, 0.71, 0.66), 0.35, 0.0),
    "marble_pavonazzetto": ((0.66, 0.62, 0.62), 0.22, 0.0),
    "marble_giallo": ((0.62, 0.40, 0.20), 0.25, 0.0),
    "lead_sheet": ((0.42, 0.37, 0.31), 0.70, 0.0),
    "mosaic_apse": ((0.55, 0.38, 0.10), 0.35, 0.5),
    "relief_garland": ((0.62, 0.57, 0.49), 0.75, 0.0),
    "ornament_cornice": ((0.68, 0.64, 0.56), 0.65, 0.0),
    "panel_attic": ((0.55, 0.36, 0.22), 0.28, 0.0),
    "void_dark": ((0.010, 0.010, 0.012), 1.0, 0.0),
}
SIZE_M = {entry["name"]: entry["size_m"] for entry in json.loads((ROOT / "textures" / "prompts.json").read_text("utf-8"))}
REGISTERED = [entry for name in ("interior.json", "art.json") if (ROOT / "textures" / name).exists() for entry in json.loads((ROOT / "textures" / name).read_text("utf-8"))]
FALLBACK.update({entry["name"]: (tuple(entry["colour"]), entry["roughness"], entry["metallic"]) for entry in REGISTERED})
SIZE_M.update({entry["name"]: entry["size_m"] for entry in REGISTERED})


def material(name):
    if name not in FALLBACK:
        raise KeyError(f"unknown material {name!r}; allowed: {sorted(FALLBACK)}")
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    colour, roughness, metallic = FALLBACK[name]
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    mat.diffuse_color = (*colour, 1.0)
    nodes, links = mat.node_tree.nodes, mat.node_tree.links
    shader = next(n for n in nodes if n.type == "BSDF_PRINCIPLED")
    shader.inputs["Base Color"].default_value = (*colour, 1.0)
    shader.inputs["Roughness"].default_value = roughness
    shader.inputs["Metallic"].default_value = metallic

    def image_node(kind, y, colour_data):
        path = PBR_DIR / f"{name}_{kind}.jpg"
        if not path.exists():
            return None
        node = nodes.new("ShaderNodeTexImage")
        node.image = bpy.data.images.load(str(path), check_existing=True)
        if not colour_data:
            node.image.colorspace_settings.name = "Non-Color"
        node.location = (-620, y)
        return node

    if albedo := image_node("albedo", 300, True):
        links.new(albedo.outputs["Color"], shader.inputs["Base Color"])
    if rough := image_node("roughness", 0, False):
        links.new(rough.outputs["Color"], shader.inputs["Roughness"])
    if normal := image_node("normal", -300, False):
        bump = nodes.new("ShaderNodeNormalMap")
        bump.location = (-300, -300)
        links.new(normal.outputs["Color"], bump.inputs["Color"])
        links.new(bump.outputs["Normal"], shader.inputs["Normal"])
    return mat


def collection(name):
    found = bpy.data.collections.get(name)
    if found is None:
        found = bpy.data.collections.new(name)
        bpy.context.scene.collection.children.link(found)
    return found


def polar(r, azimuth, z=0.0):
    a = math.radians(azimuth)
    return Vector((r * math.sin(a), -r * math.cos(a), z))


def facing(azimuth):
    """Rotation about Z that turns a template whose front is -Y outward at this azimuth."""
    return math.radians(azimuth)


def arc_points(cx, cz, r, start_deg, end_deg, segments):
    angles = np.radians(np.linspace(start_deg, end_deg, segments + 1))
    return [(cx + r * math.cos(t), cz + r * math.sin(t)) for t in angles]


class Rect:
    def __init__(self, x0, x1, z0, z1):
        self.x0, self.x1, self.z0, self.z1 = x0, x1, z0, z1

    def breaks(self):
        return [self.x0, self.x1]

    def span(self, x):
        return self.z0, self.z1

    def outline(self):
        return [(self.x0, self.z0), (self.x1, self.z0), (self.x1, self.z1), (self.x0, self.z1)]


class Arch:
    """Opening with vertical jambs and a semicircular head."""

    def __init__(self, xc, half_width, z0, z_spring, segments=24):
        self.xc, self.r, self.z0, self.z_spring, self.segments = xc, half_width, z0, z_spring, segments
        self.x0, self.x1 = xc - half_width, xc + half_width

    def breaks(self):
        return [self.xc - self.r * math.cos(math.pi * i / self.segments) for i in range(self.segments + 1)]

    def span(self, x):
        d = min(abs(x - self.xc), self.r)
        return self.z0, self.z_spring + math.sqrt(max(self.r**2 - d**2, 0.0))

    def outline(self):
        head = arc_points(self.xc, self.z_spring, self.r, 0, 180, self.segments)
        jambs = [(self.x0, self.z0), (self.x1, self.z0)] if self.z0 < self.z_spring - 1e-6 else []
        return jambs + head


class Circle:
    def __init__(self, xc, zc, r, segments=32):
        self.xc, self.zc, self.r, self.segments = xc, zc, r, segments
        self.x0, self.x1 = xc - r, xc + r

    def breaks(self):
        return [self.xc - self.r * math.cos(math.pi * i / (self.segments // 2)) for i in range(self.segments // 2 + 1)]

    def span(self, x):
        h = math.sqrt(max(self.r**2 - min(abs(x - self.xc), self.r) ** 2, 0.0))
        return self.zc - h, self.zc + h

    def outline(self):
        return arc_points(self.xc, self.zc, self.r, 0, 360, self.segments)[:-1]


def plane_map(origin, x_dir=(1, 0, 0), up=(0, 0, 1)):
    o, x, u = Vector(origin), Vector(x_dir).normalized(), Vector(up).normalized()
    return lambda s, z: o + x * s + u * z


def cylinder_map(r, azimuth0=0.0):
    """Maps s = arc length at radius r measured from azimuth0, z = height."""
    return lambda s, z: polar(r, azimuth0 + math.degrees(s / r), z)


class MeshBuilder:
    """Collects faces with metre UVs. Face winding: counter-clockwise seen from the visible side."""

    def __init__(self, name):
        self.name = name
        self.verts, self.faces, self.uvs, self.face_slots, self.slots = [], [], [], [], []

    def _slot(self, mat):
        material(mat)
        if mat not in self.slots:
            self.slots.append(mat)
        return self.slots.index(mat)

    def face(self, points, uvs, mat, flip=False):
        size = SIZE_M.get(mat, 1.0)
        base = len(self.verts)
        self.verts.extend(tuple(p) for p in points)
        order = list(range(len(points)))
        if flip:
            order.reverse()
        self.faces.append([base + i for i in order])
        self.uvs.extend((uvs[i][0] / size, uvs[i][1] / size) for i in order)
        self.face_slots.append(self._slot(mat))

    def grid(self, points, us, vs, mat, flip=False):
        """points[i][j] with i along v (rows) and j along u (columns). us/vs: 1D metres, or 2D arrays matching points."""
        pts = np.asarray([[tuple(p) for p in row] for row in points], dtype=float)
        rows, cols = pts.shape[:2]
        us, vs = np.asarray(us, float), np.asarray(vs, float)
        uu = np.broadcast_to(us, (rows, cols)) if us.ndim == 1 else us
        vv = np.broadcast_to(vs[:, None], (rows, cols)) if vs.ndim == 1 else vs
        size, slot, base = SIZE_M.get(mat, 1.0), self._slot(mat), len(self.verts)
        self.verts.extend(map(tuple, pts.reshape(-1, 3)))
        for i in range(rows - 1):
            for j in range(cols - 1):
                quad = [(i, j), (i, j + 1), (i + 1, j + 1), (i + 1, j)]
                corners = []
                for ij in quad:
                    if not corners or np.abs(pts[ij] - pts[corners[-1]]).max() > 1e-7:
                        corners.append(ij)
                if len(corners) > 1 and np.abs(pts[corners[0]] - pts[corners[-1]]).max() <= 1e-7:
                    corners.pop()
                if len(corners) < 3:
                    continue
                if flip:
                    corners.reverse()
                self.faces.append([base + r * cols + c for r, c in corners])
                self.uvs.extend((uu[ij] / size, vv[ij] / size) for ij in corners)
                self.face_slots.append(slot)

    def polygon(self, points, mat, holes=(), x_dir=None, flip=False, uv_offset=(0.0, 0.0)):
        """Planar polygon with optional holes and planar metre UVs. x_dir sets the U axis."""
        loops = [[Vector(p) for p in points]] + [[Vector(p) for p in hole] for hole in holes]
        outer = loops[0]
        normal = Vector((0, 0, 0))
        for p, q in zip(outer, outer[1:] + outer[:1]):
            normal += p.cross(q)
        normal.normalize()
        x_axis = Vector(x_dir).normalized() if x_dir is not None else (outer[1] - outer[0]).normalized()
        y_axis = normal.cross(x_axis)
        flat = [p for loop in loops for p in loop]
        uv = [(p.dot(x_axis) + uv_offset[0], p.dot(y_axis) + uv_offset[1]) for p in flat]
        if not holes:
            self.face(outer, uv, mat, flip)
            return
        for tri in tessellate_polygon(loops):
            a, b, c = (flat[i] for i in tri)
            wrong = (b - a).cross(c - a).dot(normal) < 0
            ids = tuple(reversed(tri)) if wrong else tri
            self.face([flat[i] for i in ids], [uv[i] for i in ids], mat, flip)

    def lathe(self, profile, mat, a0=0.0, a1=360.0, segments=128, flip=False, centre=(0.0, 0.0), r_ref=None):
        """Revolve (r, z) points, listed bottom to top, about a vertical axis. Faces point outward unless flipped."""
        r_ref = r_ref or max(r for r, _ in profile)
        length = math.radians(abs(a1 - a0)) * r_ref
        if abs(abs(a1 - a0) - 360.0) < 1e-6:
            size = SIZE_M.get(mat, 1.0)
            length = max(round(length / size), 1) * size
        azimuths = np.linspace(a0, a1, segments + 1)
        shift = Vector((centre[0], centre[1], 0))
        points = [[polar(r, a, z) + shift for a in azimuths] for r, z in profile]
        self.grid(points, np.linspace(0, length, segments + 1), _cumulative(profile), mat, flip)

    def sweep(self, profile, path, mat, closed=False, outward=None, cap=False, flip=False):
        """Sweep an (out, up) profile, listed bottom to top, along a 3D path with mitred corners.

        Without outward: path is horizontal, walked counter-clockwise around the building; out = direction x Z.
        With a fixed outward vector (raking cornices): up = outward x direction.
        """
        path = [Vector(p) for p in path]
        count = len(path)
        directions = [(path[(i + 1) % count] - path[i]).normalized() for i in range(count if closed else count - 1)]

        def frame(d):
            if outward is not None:
                o = Vector(outward).normalized()
                return o, o.cross(d)
            return d.cross(Vector((0, 0, 1))).normalized(), Vector((0, 0, 1))

        frames = [frame(d) for d in directions]
        rings, distance, us = [], 0.0, []
        stations = list(range(count)) + ([0] if closed else [])
        for k, i in enumerate(stations):
            if k:
                distance += (path[i] - path[stations[k - 1]]).length
            before = frames[i - 1] if (closed or i > 0) else frames[0]
            after = frames[i % len(frames)] if (closed or i < count - 1) else frames[-1]
            out = (before[0] + after[0]) / (1 + before[0].dot(after[0]))
            up = (before[1] + after[1]) / (1 + before[1].dot(after[1]))
            rings.append([path[i] + out * o + up * u for o, u in profile])
            us.append(distance)
        points = [[ring[j] for ring in rings] for j in range(len(profile))]
        self.grid(points, us, _cumulative(profile), mat, flip)
        if cap and not closed:
            self.polygon(rings[0], mat, flip=flip)
            self.polygon(rings[-1], mat, flip=not flip)

    def wall(self, mapping, x0, x1, z0, z1, mat, holes=(), dx=0.6, flip=False, uv_offset=(0.0, 0.0)):
        """Wall surface with openings on any mapping(s, z) -> point. Visible side: s to the right, z up."""
        xs = {x0, x1}
        for hole in holes:
            xs.update(x for x in hole.breaks() if x0 < x < x1)
        ordered = sorted(xs)
        fine = [ordered[0]]
        for a, b in zip(ordered, ordered[1:]):
            if b - a < 1e-6:
                continue
            steps = max(1, math.ceil((b - a) / dx))
            fine.extend(a + (b - a) * k / steps for k in range(1, steps + 1))
        for a, b in zip(fine, fine[1:]):
            mid = (a + b) / 2
            active = sorted((h for h in holes if h.x0 < mid < h.x1), key=lambda h: h.span(mid)[0])
            edges = [(z0, z0)]
            for hole in active:
                (lo_a, hi_a), (lo_b, hi_b) = hole.span(a), hole.span(b)
                edges += [(lo_a, lo_b), (hi_a, hi_b)]
            edges.append((z1, z1))
            for (la, lb), (ha, hb) in zip(edges[::2], edges[1::2]):
                la, lb, ha, hb = (min(max(v, z0), z1) for v in (la, lb, ha, hb))
                if ha - la < 1e-5 and hb - lb < 1e-5:
                    continue
                corners = [(a, la), (b, lb), (b, hb), (a, ha)]
                if hb - lb < 1e-5:
                    corners.pop(2)
                elif ha - la < 1e-5:
                    corners.pop(3)
                self.face(
                    [mapping(s, z) for s, z in corners],
                    [(s + uv_offset[0], z + uv_offset[1]) for s, z in corners],
                    mat,
                    flip,
                )

    def reveal(self, hole, front_map, back_map, depth, mat, skip_sill=False, flip=False):
        """Side faces of an opening between two wall mappings that are depth metres apart."""
        outline = hole.outline()
        run = 0.0
        for index, ((s0, za), (s1, zb)) in enumerate(zip(outline, outline[1:] + outline[:1])):
            step = math.hypot(s1 - s0, zb - za)
            if step < 1e-7:
                continue
            if not (skip_sill and index == 0):
                points = [front_map(s0, za), front_map(s1, zb), back_map(s1, zb), back_map(s0, za)]
                self.face(points, [(0, run), (0, run + step), (depth, run + step), (depth, run)], mat, flip)
            run += step

    def box(self, x0, x1, y0, y1, z0, z1, mat, skip="", matrix=None):
        """Axis-aligned box. skip: letters among 'xXyYzZ' for faces to leave out (lowercase = minimum side)."""
        m = matrix or Matrix.Identity(4)
        faces = {
            "y": [(x0, y0, z0), (x1, y0, z0), (x1, y0, z1), (x0, y0, z1)],
            "Y": [(x1, y1, z0), (x0, y1, z0), (x0, y1, z1), (x1, y1, z1)],
            "x": [(x0, y1, z0), (x0, y0, z0), (x0, y0, z1), (x0, y1, z1)],
            "X": [(x1, y0, z0), (x1, y1, z0), (x1, y1, z1), (x1, y0, z1)],
            "Z": [(x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)],
            "z": [(x0, y1, z0), (x1, y1, z0), (x1, y0, z0), (x0, y0, z0)],
        }
        for key, pts in faces.items():
            if key in skip:
                continue
            if key in "yY":
                uv = [(p[0], p[2]) for p in pts]
            elif key in "xX":
                uv = [(p[1], p[2]) for p in pts]
            else:
                uv = [(p[0], p[1]) for p in pts]
            self.face([m @ Vector(p) for p in pts], uv, mat)

    def unit_quad(self, corners, mat, repeat=(1.0, 1.0)):
        """Map a whole strip or panel texture onto a quad: corners = bottom-left, bottom-right, top-right, top-left."""
        size = SIZE_M.get(mat, 1.0)
        u, v = repeat[0] * size, repeat[1] * size
        self.face(corners, [(0, 0), (u, 0), (u, v), (0, v)], mat)

    def picture(self, corners, mat):
        """Map a whole registered picture (textures/art.json, UV 0..1) onto a quad: bottom-left, bottom-right, top-right, top-left."""
        self.face(corners, [(0, 0), (1, 0), (1, 1), (0, 1)], mat)

    def to_mesh(self, smooth_angle=30.0, weld=1e-4):
        mesh = bpy.data.meshes.new(self.name)
        mesh.from_pydata(self.verts, [], self.faces)
        layer = mesh.uv_layers.new(name="UVMap")
        layer.data.foreach_set("uv", np.asarray(self.uvs, dtype=np.float32).ravel())
        for name in self.slots:
            mesh.materials.append(material(name))
        mesh.polygons.foreach_set("material_index", self.face_slots)
        if weld:
            bm = bmesh.new()
            bm.from_mesh(mesh)
            bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=weld)
            bm.to_mesh(mesh)
            bm.free()
        mesh.validate()
        mesh.polygons.foreach_set("use_smooth", [True] * len(mesh.polygons))
        mesh.set_sharp_from_angle(angle=math.radians(smooth_angle))
        mesh.update()
        return mesh

    def to_object(self, collection_name, smooth_angle=30.0, weld=1e-4):
        obj = bpy.data.objects.new(self.name, self.to_mesh(smooth_angle, weld))
        collection(collection_name).objects.link(obj)
        return obj


def _cumulative(profile):
    total, out = 0.0, [0.0]
    for (x0, y0), (x1, y1) in zip(profile, profile[1:]):
        total += math.hypot(x1 - x0, y1 - y0)
        out.append(total)
    return out


def place(mesh, collection_name, location, rotation_z=0.0, scale=(1, 1, 1), name=None):
    """Linked duplicate: every call shares the same mesh datablock."""
    obj = bpy.data.objects.new(name or mesh.name, mesh)
    obj.location = location
    obj.rotation_euler = (0, 0, rotation_z)
    obj.scale = scale
    collection(collection_name).objects.link(obj)
    return obj


def sculpt_mesh(name, mat, height=None, smooth_angle=60.0):
    """Mesh from sculpts/<name>.npz: metres, front at -Y, foot centre at the origin. height rescales it uniformly."""
    key = f"{name}_{mat}" + (f"_{height:.3f}" if height else "")
    if key in bpy.data.meshes:
        return bpy.data.meshes[key]
    data = np.load(ROOT / "sculpts" / f"{name}.npz")
    positions, triangles, uv = data["positions"], data["triangles"], data["uv"]
    factor = height / (positions[:, 2].max() - positions[:, 2].min()) if height else 1.0
    mesh = bpy.data.meshes.new(key)
    mesh.from_pydata((positions * factor).tolist(), [], triangles.tolist())
    corner_uv = uv[triangles.ravel()] if len(uv) == len(positions) else uv
    mesh.uv_layers.new(name="UVMap").data.foreach_set("uv", (corner_uv * factor / SIZE_M.get(mat, 1.0)).astype(np.float32).ravel())
    mesh.materials.append(material(mat))
    mesh.polygons.foreach_set("use_smooth", [True] * len(mesh.polygons))
    mesh.set_sharp_from_angle(angle=math.radians(smooth_angle))
    mesh.update()
    return mesh


def box_uv(mesh, mat_size=None):
    """Metre-scaled box projection for meshes modelled directly with bpy or bmesh. Material slots must be assigned first."""
    layer = mesh.uv_layers.get("UVMap") or mesh.uv_layers.new(name="UVMap")
    for poly in mesh.polygons:
        slot = mesh.materials[poly.material_index] if mesh.materials else None
        size = mat_size or SIZE_M.get(slot.name if slot else "", 1.0)
        axis = max(range(3), key=lambda k: abs(poly.normal[k]))
        u, v = {0: (1, 2), 1: (0, 2), 2: (0, 1)}[axis]
        for loop in poly.loop_indices:
            co = mesh.vertices[mesh.loops[loop].vertex_index].co
            layer.data[loop].uv = (co[u] / size, co[v] / size)


def text_mesh(name, text, font_path, height, depth, mat):
    """Extruded letters centred on X, baseline at Z=0, front at -Y. height = capital height in metres."""
    curve = bpy.data.curves.new(name, "FONT")
    curve.body = text
    curve.font = bpy.data.fonts.load(font_path, check_existing=True)
    curve.align_x = "CENTER"
    curve.extrude = 0.5
    temp = bpy.data.objects.new(name, curve)
    bpy.context.scene.collection.objects.link(temp)
    bpy.context.view_layer.update()
    mesh = bpy.data.meshes.new_from_object(temp.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    bpy.data.objects.remove(temp)
    ys = [v.co.y for v in mesh.vertices]
    factor = height / (max(ys) - min(ys))
    mesh.transform(Matrix.Rotation(math.radians(90), 4, "X") @ Matrix.Diagonal((factor, factor, depth, 1)))
    mesh.materials.clear()
    mesh.materials.append(material(mat))
    mesh.name = name
    mesh.update()
    box_uv(mesh)
    return mesh
