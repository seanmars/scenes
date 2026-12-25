"""Umbrella pines, cypresses, holm oaks and shrubs of the meadow around the piazza."""

import math
import random

import numpy as np
from mathutils import Vector, noise
from site_plan import HILLS, RIVER_HALF, ground_height, paving_distance, river_distance, smoothstep
from tint_kit import TintBuilder, scaled, shift, stretch, tube, turn

WOOD, LEAF = "wood_beam", "foliage"
PINE_GREEN, CYPRESS_GREEN, OAK_GREEN, SHRUB_GREEN = (0.54, 0.53, 0.64), (0.33, 0.36, 0.52), (0.46, 0.44, 0.56), (0.54, 0.55, 0.62)
CLUMP = 0.38
PINE_BARK, OAK_BARK = (1.0, 0.86, 0.72), (0.78, 0.76, 0.72)


class Crown:
    """Leaf masses with twigs on top. Normals follow the mass, so the light rolls over it softly."""

    def __init__(self, name, seed, tint):
        self.mb, self.rng, self.seed, self.tint = TintBuilder(name), random.Random(seed), seed, tint
        self.normals = []

    def wood(self, path, radii, sides, bark):
        self.mb.shade, self.mb.tint = None, bark
        first = len(self.mb.faces)
        tube(self.mb, path, radii, WOOD, sides, cap=False)
        self.normals += [None] * sum(len(face) for face in self.mb.faces[first:])

    def surface(self, centre, radii, direction, rough):
        at = Vector((centre.x + self.seed, centre.y, centre.z))
        bump = 1 + rough * noise.noise(direction * 2.3 + at) + 0.24 * noise.noise(direction * 6.5 + at)
        return centre + Vector((direction.x * radii.x, direction.y * radii.y, direction.z * radii.z)) * bump

    def mass(self, centre, radii, light, segments=13, rows=7, rough=0.42, low=-1.0):
        centre, radii = Vector(centre), Vector(radii)
        grid, directions = [], []
        for i in range(rows + 1):
            v = math.asin(low) + (math.pi / 2 - math.asin(low)) * i / rows
            line = [Vector((math.cos(v) * math.cos(a), math.cos(v) * math.sin(a), math.sin(v))) for a in (2 * math.pi * k / segments for k in range(segments))]
            directions.append(line + line[:1])
            grid.append([self.surface(centre, radii, d, rough) for d in directions[-1]])
        self.mb.tint = scaled(self.tint, light)
        self.mb.shade = lambda p: (0.42 + 0.50 * smoothstep(-0.9, 0.9, (p.z - centre.z) / radii.z),) * 3
        first, span = len(self.mb.faces), 2 * math.pi * max(radii.x, radii.y)
        self.mb.grid(grid, [CLUMP * span * k / segments for k in range(segments + 1)], [CLUMP * span / 2 * i / rows for i in range(rows + 1)], LEAF)
        for face in self.mb.faces[first:]:
            for index in face:
                self.normals.append(self.bent(Vector(self.mb.verts[index]), centre, radii))

    def bent(self, point, centre, radii):
        d = point - centre
        return Vector((d.x / radii.x**2, d.y / radii.y**2, d.z / radii.z**2 + 0.12 / radii.z)).normalized()

    def twigs(self, centre, radii, count, size, light, lift=0.35, low=-0.35, rough=0.42):
        centre, radii, rng = Vector(centre), Vector(radii), self.rng
        self.mb.shade = None
        for _ in range(count):
            d = Vector((rng.gauss(0, 1), rng.gauss(0, 1), rng.gauss(0, 1))).normalized()
            d.z = d.z if d.z > low else abs(d.z)
            foot = self.surface(centre, radii, d, rough) - d * size * 0.35
            out = (d + Vector((rng.uniform(-0.6, 0.6), rng.uniform(-0.6, 0.6), lift + rng.uniform(-0.3, 0.3)))).normalized()
            side = out.cross(Vector((rng.uniform(-1, 1), rng.uniform(-1, 1), rng.uniform(-0.5, 0.5)))).normalized()
            length, width = size * rng.uniform(0.7, 1.35), size * rng.uniform(0.16, 0.30)
            tip, middle = foot + out * length, foot + out * length * 0.45
            self.mb.tint = scaled(self.tint, light * (0.62 + 0.38 * smoothstep(-0.6, 0.9, d.z)) * rng.uniform(0.78, 1.12))
            u, v = rng.random(), rng.random()
            self.mb.face([foot, middle + side * width, tip, middle - side * width], [(u, v), (u + width, v + length / 2), (u, v + length), (u - width, v + length / 2)], LEAF)
            self.normals += [self.bent(foot + out * length * 0.4, centre, radii)] * 4

    def mesh(self):
        mesh = self.mb.to_mesh(60, weld=0)
        plain = np.empty(len(mesh.loops) * 3, np.float32)
        mesh.corner_normals.foreach_get("vector", plain)
        given = plain.reshape(-1, 3).tolist()
        mesh.normals_split_custom_set([given[k] if n is None else tuple(n) for k, n in enumerate(self.normals)])
        return mesh


def umbrella_pine(name, seed, height, spread):
    crown = Crown(name, seed, PINE_GREEN)
    rng = crown.rng
    fork = Vector((rng.uniform(-0.5, 0.5), rng.uniform(-0.5, 0.5), height * 0.60))
    trunk = [(0, 0, -0.6), (0.02, 0, 0.3), (fork.x * 0.1 + rng.uniform(-0.2, 0.2), fork.y * 0.2, height * 0.22), (fork.x * 0.55, fork.y * 0.6, height * 0.42), fork]
    crown.wood(trunk, [0.52, 0.40, 0.33, 0.30, 0.27], 8, PINE_BARK)
    spots = [(0.0, 0.0)] + [(0.36, 72 * k + rng.uniform(-14, 14)) for k in range(5)] + [(0.63, 40 * k + rng.uniform(-10, 10)) for k in range(9)] + [(0.88, 27.7 * k + rng.uniform(-8, 8)) for k in range(13)]
    for reach, angle in spots:
        a, r = math.radians(angle), reach * spread * rng.uniform(0.90, 1.06)
        size = spread * (0.29 if reach < 0.5 else rng.uniform(0.17, 0.27))
        centre = Vector((fork.x + r * math.cos(a), fork.y + r * math.sin(a), height - size * 0.45 - spread * 0.27 * reach**2 + rng.uniform(-0.25, 0.25)))
        radii = (size * 1.15, size * 1.15, size * 0.62)
        light = rng.uniform(0.80, 1.0)
        crown.mass(centre, radii, light * 0.80, 12, 6, 0.42, low=-0.72)
        crown.twigs(centre, radii, 170, 0.42, light)
        if reach > 0.8 or not reach:
            start = Vector(trunk[3]).lerp(fork, rng.uniform(0.2, 1.0))
            knee = start.lerp(centre, 0.55) - Vector((0, 0, 0.10 * height * reach))
            crown.wood([start, knee, centre - Vector((0, 0, size * 0.25))], [0.16, 0.10, 0.04], 5, PINE_BARK)
    return crown.mesh()


def cypress(name, seed, height, width):
    crown = Crown(name, seed, CYPRESS_GREEN)
    crown.wood([(0, 0, -0.5), (0, 0, height * 0.16)], [0.24, 0.16], 6, OAK_BARK)
    middle, radii = Vector((0, 0, height * 0.50)), Vector((width, width, height * 0.47))
    crown.mass(middle, radii, 0.80, 14, 22, 0.26)
    for k in range(9):
        z = height * (0.14 + 0.088 * k)
        share = math.sqrt(max(1 - ((z - middle.z) / radii.z) ** 2, 0.05))
        a = crown.rng.uniform(0, 2 * math.pi)
        centre = (0.30 * width * math.cos(a), 0.30 * width * math.sin(a), z)
        crown.twigs(centre, (width * share, width * share, height * 0.10), 230, 0.42, 1.0, lift=2.6, low=-0.9, rough=0.26)
    return crown.mesh()


def broadleaf(name, seed, height, spread, trunk, tint, masses, twig_count):
    """Round crown of overlapping masses: holm oak, or a shrub when the trunk is short."""
    crown = Crown(name, seed, tint)
    rng = crown.rng
    base = Vector((0, 0, trunk))
    if trunk > 0.6:
        crown.wood([(0, 0, -0.5), (0.05, 0.02, trunk * 0.5), base + Vector((0, 0, 0.5))], [0.42, 0.31, 0.26], 7, OAK_BARK)
    tall = height - trunk
    for k in range(masses):
        up = (k + 0.5) / masses
        a, r = 2.39996 * k, spread * 0.62 * math.sqrt(1 - (2 * up - 0.85) ** 2 / 1.4)
        size = spread * rng.uniform(0.32, 0.46)
        centre = Vector((r * math.cos(a), r * math.sin(a), trunk + size * 0.55 + (tall - size * 1.35) * up))
        radii = (size, size, size * 0.78)
        light = rng.uniform(0.80, 1.0)
        crown.mass(centre, radii, light * 0.80)
        crown.twigs(centre, radii, twig_count, 0.095 * height**0.6, light)
        if trunk > 0.6 and k % 2:
            crown.wood([base, centre - Vector((0, 0, size * 0.3))], [0.16, 0.06], 5, OAK_BARK)
    return crown.mesh()


PINES, CYPRESSES, OAKS, SHRUBS = ("pine_a", "pine_b", "pine_c"), ("cypress_a", "cypress_b"), ("oak_a", "oak_b"), ("shrub_a", "shrub_b")


def make_meshes(ctx):
    ctx.add(
        umbrella_pine("pine_a", 3, 15.5, 6.4), umbrella_pine("pine_b", 11, 17.5, 7.2), umbrella_pine("pine_c", 23, 13.2, 5.6),
        cypress("cypress_a", 5, 14.5, 1.15), cypress("cypress_b", 9, 11.5, 1.35),
        broadleaf("oak_a", 14, 9.5, 5.0, 2.4, OAK_GREEN, 19, 230), broadleaf("oak_b", 19, 7.6, 4.2, 1.8, OAK_GREEN, 16, 230),
        broadleaf("shrub_a", 31, 1.9, 1.5, 0.0, SHRUB_GREEN, 7, 220), broadleaf("shrub_b", 37, 1.3, 1.1, 0.0, SHRUB_GREEN, 6, 220),
    )


GROVES = [
    # centre x, y, spread, trees by kind: frames the building without hiding it
    (70, -84, 13, dict(pine=4, shrub=5)), (62, -24, 10, dict(pine=3, oak=1, shrub=4)), (66, 34, 13, dict(pine=4, oak=2, shrub=4)),
    (-68, -72, 13, dict(pine=4, cypress=2, shrub=5)), (-60, -14, 9, dict(cypress=5, shrub=3)), (-70, 38, 14, dict(pine=4, oak=2, shrub=4)),
    (16, 72, 12, dict(oak=3, cypress=3, shrub=4)), (-26, 78, 14, dict(pine=4, oak=1, shrub=3)),
    (50, -146, 13, dict(pine=4, cypress=2, shrub=4)), (-54, -150, 14, dict(pine=5, oak=1, shrub=4)), (30, -176, 9, dict(cypress=5, shrub=2)), (-30, -186, 9, dict(cypress=4, oak=1, shrub=2)),
]
KINDS = dict(pine=PINES, cypress=CYPRESSES, oak=OAKS, shrub=SHRUBS)
ROOM = dict(pine=7.5, cypress=2.6, oak=5.5, shrub=1.6)
CLEARANCE = dict(pine=9.0, cypress=4.0, oak=7.0, shrub=2.2)
OPEN_VIEWS = [((0, -49), (0, -900), 0.075), ((0, -49), (-160, -900), 0.05)]


class Planter:
    def __init__(self, ctx):
        self.ctx, self.rng, self.placed = ctx, random.Random(29), []

    def free(self, x, y, room):
        return all((x - a) ** 2 + (y - b) ** 2 > (0.72 * (room + r)) ** 2 for a, b, r in self.placed)

    def plant(self, kind, x, y, size=1.0):
        if paving_distance(x, y) < CLEARANCE[kind] or river_distance(x, y) < RIVER_HALF + 45 or in_open_view(x, y):
            return False
        room = ROOM[kind] * size
        if not self.free(x, y, room):
            return False
        self.placed.append((x, y, room))
        lean = self.rng.uniform(0.93, 1.07)
        self.ctx.put(self.rng.choice(KINDS[kind]), shift(x, y, ground_height(x, y)) @ turn(self.rng.uniform(0, 360)) @ stretch(size * lean, size * lean, size), "Trees")
        return True


def in_open_view(x, y):
    """Keeps the axis from the portico to the horizon free."""
    for (ax, ay), (bx, by), slope in OPEN_VIEWS:
        along = Vector((bx - ax, by - ay))
        p = Vector((x - ax, y - ay))
        t = p.dot(along.normalized())
        if 0 < t < 620 and abs(p.cross(along.normalized())) < 8 + slope * t:
            return True
    return False


def groves(planter):
    rng = planter.rng
    for x, y, spread, trees in GROVES:
        for kind, count in trees.items():
            for _ in range(count):
                for _ in range(30):
                    reach = spread * (1.0 if kind != "shrub" else 1.25)
                    if planter.plant(kind, x + rng.gauss(0, reach * 0.62), y + rng.gauss(0, reach * 0.62), rng.uniform(0.86, 1.14)):
                        break


def meadow(planter):
    """Loose clumps between the groves and the hills, thinner in the clearings of a slow noise."""
    rng = planter.rng
    for _ in range(3400):
        r, a = 125 + 1500 * rng.random() ** 1.6, rng.uniform(0, 2 * math.pi)
        x, y = r * math.sin(a), -r * math.cos(a)
        density = noise.fractal(Vector((x / 210, y / 210, 11)), 0.9, 2.1, 3)
        if density < 0.10 + 0.25 * smoothstep(420, 150, r) + rng.uniform(-0.08, 0.22):
            continue
        kind = rng.choices(("pine", "oak", "cypress", "shrub"), (5, 4, 1.6, 2.4 if r < 400 else 0))[0]
        planter.plant(kind, x, y, rng.uniform(0.85, 1.25))


def woods(planter):
    rng = planter.rng
    for azimuth, distance, top, spread, depth in HILLS:
        for _ in range(max(3, int(top * 0.16))):
            a = math.radians(azimuth + rng.gauss(0, spread * 0.55))
            r = distance + rng.gauss(0, depth * 0.35)
            if not 1250 < r < 4400:
                continue
            for _ in range(rng.choice([5, 9, 13])):
                x, y = r * math.sin(a) + rng.gauss(0, 42), -r * math.cos(a) + rng.gauss(0, 42)
                planter.plant("pine" if rng.random() < 0.65 else "oak", x, y, rng.uniform(1.0, 1.5))


def build(ctx):
    make_meshes(ctx)
    planter = Planter(ctx)
    groves(planter)
    meadow(planter)
    woods(planter)
    print("TREES", len(planter.placed))
