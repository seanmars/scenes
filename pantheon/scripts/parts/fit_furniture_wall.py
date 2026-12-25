"""Items on the pilasters and passage walls and small stone and wood pieces: stations, crosses, arms, tablet, stoup, boxes.

Wall templates have their back on the plane y = 0 and look to -Y; x runs to the viewer's right.
"""

import math
import random

import numpy as np
from mathutils import Matrix, Vector, noise

import dims as D
import kit
from parts import fit_kit
from parts import fit_furniture_kit as fk
from parts import rotunda_walls as walls

BRONZE, HIGHLIGHT, GILT = "bronze_dark", "gilt_bronze", "gilt_wood"
PAINT, BARE_WOOD = "marble_weathered", "wood_oak"
BLUE, RED = "paint_blue", "paint_red"
ROMAN_FONT = "timesbd.ttf"

STATION_SIZE, STATION_RIM, STATION_DEPTH = 0.80, 0.068, 0.095
STATION_SHAPE = Matrix.Diagonal((1.035, 1.15, 0.975, 1.0))
STATION_Z = 3.39
WALL_GAP = 0.004
CROSS_Z = 2.54

SHIELD_Y, SHIELD_Z = -21.90, 3.36
TABLET = dict(y=-23.45, z=2.65, w=1.90, h=2.10)
STOUPS = [(-4.55, -20.60, 12), (4.55, -20.60, -8)]

# numeral, opening azimuth, side of the opening, tilt of the cross in degrees, crossing (x, z), crown radius, masses (x, z, rx, rz, height)
STATIONS = [
    ("I", 135.0, 1, None, (0.0, 0.0), 0.0, [(0.0, 0.02, 0.10, 0.26, 0.050), (-0.23, 0.22, 0.07, 0.05, 0.03), (0.23, 0.22, 0.07, 0.05, 0.03), (-0.21, -0.22, 0.08, 0.10, 0.03), (0.21, -0.22, 0.08, 0.10, 0.03)]),
    ("II", 135.0, -1, -13, (0.02, 0.10), 0.115, [(-0.22, -0.02, 0.06, 0.15, 0.035), (0.20, -0.24, 0.12, 0.08, 0.050)]),
    ("III", 90.0, 1, 24, (-0.03, 0.06), 0.105, [(0.20, -0.20, 0.10, 0.11, 0.035), (-0.24, -0.25, 0.06, 0.06, 0.03)]),
    ("IV", 90.0, -1, 42, (-0.02, 0.05), 0.100, [(-0.20, -0.20, 0.07, 0.13, 0.035), (0.20, -0.20, 0.07, 0.13, 0.035)]),
    ("V", 45.0, 1, 38, (0.05, 0.03), 0.100, [(-0.18, -0.16, 0.09, 0.15, 0.035), (0.23, -0.23, 0.07, 0.08, 0.03)]),
    ("VI", 45.0, -1, 0, (0.0, 0.12), 0.130, [(-0.13, -0.08, 0.07, 0.16, 0.040), (0.22, -0.23, 0.09, 0.06, 0.045)]),
    ("VII", 0.0, 1, 50, (0.09, -0.09), 0.105, [(0.18, -0.24, 0.11, 0.05, 0.04), (-0.24, 0.10, 0.05, 0.10, 0.03)]),
    ("VIII", 0.0, -1, -28, (-0.05, 0.08), 0.120, [(0.12, -0.12, 0.13, 0.09, 0.040), (-0.25, -0.14, 0.05, 0.10, 0.025)]),
    ("IX", 315.0, 1, 46, (0.12, -0.08), 0.100, [(0.21, -0.20, 0.08, 0.11, 0.035)]),
    ("X", 315.0, -1, -40, (0.12, 0.13), 0.110, [(0.18, -0.24, 0.06, 0.08, 0.035), (-0.24, 0.25, 0.05, 0.03, 0.03)]),
    ("XI", 270.0, 1, 0, (0.0, 0.14), 0.105, [(-0.24, -0.20, 0.05, 0.11, 0.03), (0.23, -0.16, 0.06, 0.15, 0.03)]),
    ("XII", 270.0, -1, 0, (0.0, 0.12), 0.095, [(-0.25, -0.24, 0.05, 0.08, 0.035), (0.10, -0.29, 0.12, 0.04, 0.045)]),
    ("XIII", 225.0, 1, 0, (0.0, 0.16), 0.0, [(-0.17, -0.26, 0.09, 0.05, 0.035), (0.22, -0.23, 0.09, 0.07, 0.045), (0.0, 0.0, 0.03, 0.26, 0.045)]),
    ("XIV", 225.0, -1, None, (0.0, 0.0), 0.0, [(-0.20, 0.10, 0.10, 0.12, 0.040), (0.17, 0.10, 0.11, 0.12, 0.040), (-0.20, -0.12, 0.022, 0.15, 0.03), (0.18, -0.12, 0.022, 0.15, 0.03), (0.0, -0.10, 0.075, 0.095, 0.050)]),
]
STATIONS_WITHOUT_CROSS = ("VII", "VIII")
GILT_CROSSES = ("I", "II")


def rotated(points, degrees, centre=(0.0, 0.0)):
    c, s = math.cos(math.radians(degrees)), math.sin(math.radians(degrees))
    return [(centre[0] + x * c - z * s, centre[1] + x * s + z * c) for x, z in points]


class ModelledField:
    """Rough modelled ground: finger strokes, a hill line and clay-like masses instead of the artist's figures."""

    def __init__(self, masses, seed):
        self.masses = masses
        self.shift = Vector((seed * 7.3, seed * 3.1, 0))

    def depth(self, x, z):
        p = Vector((x, 0, z))
        d = 0.030 + 0.0035 * noise.noise(Vector((x * 26, z * 11, 0)) + self.shift) + 0.003 * noise.fractal(p * 34 + self.shift, 0.8, 2.0, 3)
        hill = -0.17 + 0.07 * noise.noise(Vector((x * 4.2, 0, 0)) + self.shift) - z
        d += 0.012 * min(max(hill / 0.05, 0.0), 1.0)
        for cx, cz, rx, rz, height in self.masses:
            q = ((x - cx) / rx) ** 2 + ((z - cz) / rz) ** 2 + 0.9 * noise.noise(p * 15 + self.shift)
            if q < 1.6:
                d += height * (0.35 + 0.5 * abs(noise.fractal(p * 24 + self.shift, 0.7, 2.1, 3))) * (1 - max(q, 0.0) / 1.6) ** 0.5
        return min(d, STATION_DEPTH + 0.004)

    def ground(self, mb, half, steps=28):
        axis = np.linspace(-half, half, steps + 1)
        mb.grid([[(x, -self.depth(x, z), z) for x in axis] for z in axis], axis, axis, BRONZE)

    def strokes(self, mb, limit, rng):
        """Rolls of clay laid over the masses; they give the relief its lively edge."""
        for cx, cz, rx, rz, height in self.masses:
            upright = rz > rx
            for _ in range(9):
                angle, spread = rng.uniform(0, 2 * math.pi), math.sqrt(rng.random()) * 0.85
                x, z = cx + rx * spread * math.cos(angle), cz + rz * spread * math.sin(angle)
                heading = (math.pi / 2 if upright else 0.0) + rng.uniform(-0.7, 0.7)
                step, bend, points = rng.uniform(0.016, 0.034), rng.uniform(-0.35, 0.35), []
                for _ in range(4):
                    x, z = min(max(x, -limit), limit), min(max(z, -limit), limit)
                    points.append((x, -self.depth(x, z) - 0.001, z))
                    x, z, heading = x + step * math.cos(heading), z + step * math.sin(heading), heading + bend
                r = rng.uniform(0.009, 0.016)
                if len({(round(p[0], 4), round(p[2], 4)) for p in points}) == 4:
                    fk.rod(mb, points, [0.45 * r, r, 0.9 * r, 0.3 * r], BRONZE, sides=5, cap=False)


def beam_outline(half_length, half_width, rng, cells=9):
    lower = [(x, -half_width + rng.uniform(-0.0035, 0.0035)) for x in np.linspace(-half_length, half_length, cells)]
    upper = [(x, half_width + rng.uniform(-0.0035, 0.0035)) for x in np.linspace(half_length, -half_length, cells)]
    return lower + upper


def beam_reach(centre, heading, half_width, limit):
    """Longest beam from the crossing in a direction (degrees) whose end stays inside the outline of the plaque."""
    c, s = math.cos(math.radians(heading)), math.sin(math.radians(heading))
    reach = 1.0
    for sign in (-1, 1):
        start = (centre[0] - sign * half_width * s, centre[1] + sign * half_width * c)
        for origin, step in zip(start, (c, s)):
            if abs(step) > 1e-6:
                reach = min(reach, (math.copysign(limit, step) - origin) / step)
    return reach


def relief_cross(mb, tilt, centre, crown, rng):
    limit = STATION_SIZE / 2 - 0.018
    up, down = beam_reach(centre, 90 + tilt, 0.056, limit), beam_reach(centre, 270 + tilt, 0.056, limit)
    post = [(z, np.interp(x, [-0.5, 0.5], [-down, up])) for x, z in beam_outline(0.5, 0.052, rng)][::-1]
    arm = 0.285 if abs(tilt) < 5 else 0.265
    with fit_kit.moved(mb, fit_kit.at(0, -0.028)):
        fk.slab(mb, rotated(post, tilt, centre), 0.046, BRONZE, bevel=0.005, grain=(0, 0, 1), back=False)
        fk.slab(mb, rotated(beam_outline(arm, 0.047, rng), tilt, centre), 0.053, BRONZE, bevel=0.005, back=False)
    if crown:
        wreath(mb, centre, crown, rng)


def wreath(mb, centre, radius, rng):
    for strand in range(3):
        phase, turns = rng.uniform(0, 6.28), 5 + strand
        points = []
        for a in np.linspace(0, 2 * math.pi, 32, endpoint=False):
            r = radius + 0.011 * math.sin(turns * a + phase)
            points.append((centre[0] + r * math.cos(a), -0.088 - 0.011 * math.cos(turns * a + phase), centre[1] + r * math.sin(a)))
        fk.rod(mb, points, 0.0075, BRONZE, sides=5, closed=True)
    for a in np.linspace(0, 2 * math.pi, 14, endpoint=False):
        a += rng.uniform(-0.15, 0.15)
        root = Vector((centre[0] + radius * math.cos(a), -0.092, centre[1] + radius * math.sin(a)))
        tip = root + Vector((math.cos(a + 0.8) * 0.030, rng.uniform(-0.014, 0.0), math.sin(a + 0.8) * 0.030))
        fk.rod(mb, [root, tip], [0.004, 0.0008], BRONZE, sides=4, cap=False)


def rim_frame(mb, rng):
    half, inner = STATION_SIZE / 2, STATION_SIZE / 2 - STATION_RIM

    def edge(size, count, amount):
        side = np.linspace(-size, size, count, endpoint=False)
        loop = [(x, -size) for x in side] + [(size, z) for z in side] + [(-x, size) for x in side] + [(-size, -z) for z in side]
        return [(x + rng.uniform(-amount, amount), z + rng.uniform(-amount, amount)) for x, z in loop]

    fk.slab(mb, edge(half, 6, 0.002), STATION_DEPTH, BRONZE, bevel=0.006, holes=[edge(inner, 6, 0.003)])


def number_plate(mb, numeral):
    top = -STATION_SIZE / 2
    fk.rod(mb, [(0, -0.018, top + 0.01), (0, -0.018, top - 0.03)], 0.007, BRONZE, sides=8)
    with fit_kit.moved(mb, fit_kit.at(0, -0.010, top - 0.058)):
        fk.slab(mb, fk.rounded_rect(-0.046, 0.046, -0.034, 0.034, 0.005, 2), 0.014, BRONZE, bevel=0.002)
        fit_kit.printed_letters(mb, numeral, ROMAN_FONT, 0.034, 0, -0.017, HIGHLIGHT, y=-0.014, width=0.076)


def station(index, entry):
    numeral, _, _, tilt, centre, crown, masses = entry
    mb, rng = kit.MeshBuilder(f"Fit_Station_{numeral}"), random.Random(index + 100)
    rim_frame(mb, rng)
    field, half = ModelledField(masses, index + 1), STATION_SIZE / 2 - STATION_RIM
    field.ground(mb, half + 0.006)
    field.strokes(mb, half - 0.008, rng)
    if tilt is not None:
        relief_cross(mb, tilt, centre, crown, rng)
        disc = (0.225 if centre[0] < 0.05 else -0.225, 0.245)
        fk.ellipsoid(mb, (disc[0], -0.036, disc[1]), (0.030, 0.012, 0.030), BRONZE, 14, 6)
    number_plate(mb, numeral)
    mb.verts = [tuple(STATION_SHAPE @ Vector(v)) for v in mb.verts]
    return fit_kit.finish(mb)


def cross_arm():
    right = [(0.050, 0.050), (0.050, 0.196), (0.060, 0.202), (0.092, 0.214), (0.108, 0.240), (0.105, 0.268), (0.084, 0.288), (0.057, 0.292)]
    return right + kit.arc_points(0, 0.298, 0.056, 0, 90, 8)[1:]


def four_arms(right_half):
    outline = []
    for quarter in range(4):
        outline += rotated(right_half + [(-x, z) for x, z in right_half[:0:-1] if x > 1e-6], 90 * quarter)
    return outline


def rays(mb, mat, rng):
    """Four fans of carved rays; every ray carries two ridges with a groove between them."""
    section = [(-1.0, 0.0), (-1.0, 0.012), (-0.45, 0.034), (0.0, 0.021), (0.50, 0.037), (1.0, 0.014), (1.0, 0.0)]
    for quarter in range(4):
        for k, spread in enumerate((-22, -11.5, 0, 11, 22)):
            length = 0.322 - 0.0013 * abs(spread) + rng.uniform(-0.016, 0.012)
            a = math.radians(45 + 90 * quarter + spread + rng.uniform(-1.0, 1.0))
            along, side = Vector((math.cos(a), 0, math.sin(a))), Vector((-math.sin(a), 0, math.cos(a)))
            half, rise = rng.uniform(0.0215, 0.0245), 1.12 if k % 2 == 0 else 0.90
            ridges, rings = [(x * half, d * rise) for x, d in section], []
            for r, share, thick in ((0.055, 0.25, 0.9), (length * 0.8, 0.90, 1.0), (length, 1.0, 0.92)):
                rings.append([along * r + side * (x * share) - Vector((0, d * thick, 0)) for x, d in ridges])
            across = np.cumsum([0.0] + [math.dist(p, q) for p, q in zip(ridges, ridges[1:])])
            mb.grid(rings, across, [0, length * 0.8, length], mat, flip=True)
            mb.polygon(rings[-1], mat, flip=True)


def consecration_cross(mat):
    """Cross with trefoil ends, raised borders and bundles of rays, drawn after the photographs of the pilasters XII and XIII."""
    mb, rng = kit.MeshBuilder(f"Fit_ConsecrationCross_{mat}"), random.Random(12)
    rays(mb, mat, rng)
    fk.slab(mb, four_arms(cross_arm()), 0.044, mat, bevel=0.003, back=False)
    panel = four_arms([(0.034, 0.034), (0.034, 0.298)] + kit.arc_points(0, 0.298, 0.034, 0, 90, 5)[1:])
    fk.slab(mb, panel, 0.050, mat, bevel=0.003, back=False)
    for quarter in range(4):
        def put(points, d):
            return [(x, -d, z) for x, z in rotated(points, 90 * quarter)]

        for sign in (-1, 1):
            fk.rod(mb, put([(sign * 0.043, 0.047), (sign * 0.043, 0.192)], 0.044), 0.0065, mat, sides=6)
            c_scroll = kit.arc_points(0.072, 0.248, 0.030, 205, 515, 13)
            curls = [(0.048, 0.224), (0.054, 0.230)] + c_scroll + [(0.054, 0.266), (0.048, 0.272)]
            fk.rod(mb, put([(sign * x, z) for x, z in curls], 0.047), 0.0095, mat, sides=6)
            for z in (0.227, 0.269):
                x0, z0 = rotated([(sign * 0.050, z)], 90 * quarter)[0]
                fk.ellipsoid(mb, (x0, -0.047, z0), (0.012, 0.012, 0.012), mat, 8, 5)
        fk.rod(mb, put(kit.arc_points(0, 0.298, 0.047, -8, 188, 11), 0.046), 0.0095, mat, sides=6)
    return fit_kit.finish(mb)


def pilaster_face(opening_azimuth, side):
    """Middle of the front of a large pilaster (outward offset 0) and the azimuth of its normal."""
    opening = next(o for o in walls.OPENINGS if opening_azimuth in o.azimuths)
    normal = opening_azimuth + side * (opening.lean + opening.splay)
    edge = kit.polar(walls.FACE_R, opening_azimuth + side * opening.half_angle)
    return edge + kit.polar(side * walls.PILASTER_W / 2, normal + 90), normal


def hang(mesh, spot, normal, z, name=None):
    x, y, _ = spot - kit.polar(WALL_GAP, normal)
    return kit.place(mesh, fk.COLLECTION, (x, y, z), fk.toward_centre(normal), name=name)


def place_stations():
    crosses = {}
    for index, entry in enumerate(STATIONS):
        numeral, opening, side = entry[:3]
        spot, normal = pilaster_face(opening, side)
        hang(station(index, entry), spot, normal, STATION_Z)
        if numeral in STATIONS_WITHOUT_CROSS:
            continue
        mat = GILT if numeral in GILT_CROSSES else PAINT
        if mat not in crosses:
            crosses[mat] = consecration_cross(mat)
        tilt = random.Random(index).uniform(-1.2, 1.2)
        cross = hang(crosses[mat], spot, normal, CROSS_Z, name=f"Fit_ConsecrationCross_{numeral}")
        cross.rotation_mode, cross.rotation_euler = "YXZ", (0, math.radians(tilt), cross.rotation_euler.z)


def oval(mb, half_w, half_h):
    angles = np.linspace(0, 2 * math.pi, 49)
    profile = [(1.0, 0.0), (1.0, 0.020), (0.985, 0.027), (0.955, 0.028), (0.945, 0.025), (0.80, 0.034), (0.50, 0.043), (0.0, 0.047)]
    rows = [[(half_w * r * math.cos(a), -d, half_h * r * math.sin(a)) for a in angles] for r, d in profile]
    mb.grid(rows, angles * half_h, np.cumsum([0] + [abs(p[0] - q[0]) * half_h + 0.004 for p, q in zip(profile, profile[1:])]), "plastic_white")


def symmetric(points):
    """Outline from its right half, listed bottom to top."""
    return list(points) + [(-x, z) for x, z in reversed(points) if abs(x) > 1e-6]


def shield_outline(w, h):
    side = fit_kit.curve([(0.0, -0.5 * h), (0.28 * w, -0.40 * h), (0.47 * w, -0.16 * h), (0.5 * w, 0.10 * h), (0.5 * w, 0.42 * h)], 5)
    top = fit_kit.curve([(0.5 * w, 0.42 * h), (0.40 * w, 0.50 * h), (0.20 * w, 0.47 * h), (0.0, 0.50 * h)], 4)
    return symmetric([*side, *top[1:]])


def papal_arms():
    """Painted oval with the published arms of Pope Francis, reduced to flat heraldic shapes."""
    mb = kit.MeshBuilder("Fit_Arms_Pope")
    oval(mb, 0.275, 0.390)
    for sign, mat in ((-1, HIGHLIGHT), (1, "steel_brushed")):
        fk.rod(mb, [(sign * 0.145, -0.050, 0.130), (-sign * 0.130, -0.050, -0.115)], 0.0065, mat, sides=6)
        bow = [(sign * 0.150 + 0.026 * math.cos(a), -0.050, 0.142 + 0.026 * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 14, endpoint=False)]
        fk.rod(mb, bow, 0.006, mat, sides=6, closed=True)
        fk.painted_line(mb, [(sign * x, z) for x, z in [(0.055, 0.135), (0.105, 0.105), (0.118, 0.065), (0.150, 0.045), (0.160, 0.075)][::sign]], 0.026, RED, -0.049)
    with fit_kit.moved(mb, fit_kit.at(0, -0.046, -0.065)):
        fk.slab(mb, shield_outline(0.176, 0.225), 0.008, BLUE, bevel=0.002, back=False)
        sun = [(r * math.cos(a), 0.035 + r * math.sin(a)) for k, a in enumerate(np.linspace(0, 2 * math.pi, 32, endpoint=False)) for r in [0.046 if k % 2 else 0.030]]
        star = [(-0.038 + r * math.cos(a), -0.048 + r * math.sin(a)) for k, a in enumerate(np.linspace(math.pi / 2, 2.5 * math.pi, 16, endpoint=False)) for r in [0.008 if k % 2 else 0.018]]
        for outline in (sun, star):
            fk.slab(mb, outline, 0.0105, HIGHLIGHT, bevel=0, back=False)
        for x, z in ((0.036, -0.036), (0.046, -0.046), (0.030, -0.050), (0.041, -0.060), (0.034, -0.070)):
            fk.ellipsoid(mb, (x, -0.009, z), (0.007, 0.004, 0.007), HIGHLIGHT, 8, 5)
    mitre = symmetric([(0.045, 0.062), (0.062, 0.120), (0.060, 0.165), (0.036, 0.205), (0.0, 0.238)])
    with fit_kit.moved(mb, fit_kit.at(0, -0.044)):
        fk.slab(mb, mitre, 0.010, "steel_brushed", bevel=0.002, back=False)
        for low, high in ((0.066, 0.080), (0.108, 0.120), (0.148, 0.160)):
            fk.slab(mb, [(-0.047, low), (0.047, low), (0.050, high), (-0.050, high)], 0.0122, HIGHLIGHT, bevel=0, back=False)
        fk.slab(mb, [(-0.007, 0.066), (0.007, 0.066), (0.007, 0.215), (-0.007, 0.215)], 0.0128, HIGHLIGHT, bevel=0, back=False)
    fk.painted_line(mb, fit_kit.curve([(-0.165, -0.205), (-0.120, -0.190), (-0.060, -0.225), (0.0, -0.238), (0.060, -0.225), (0.120, -0.190), (0.165, -0.205)], 4), 0.034, "linen_white", -0.040)
    return fit_kit.finish(mb)


def prelate_arms():
    """Second oval: broad hat with cords and tassels over a shield. Its bearer is not identified, so the shield stays plain."""
    mb = kit.MeshBuilder("Fit_Arms_Prelate")
    oval(mb, 0.275, 0.390)
    brim = [(0.150 * math.cos(a), 0.205 + 0.030 * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 28, endpoint=False)]
    dome = symmetric([(0.055, 0.215), (0.058, 0.250), (0.036, 0.272), (0.0, 0.280)])
    with fit_kit.moved(mb, fit_kit.at(0, -0.040)):
        for outline in (brim, dome):
            fk.slab(mb, outline, 0.012, RED, bevel=0.003, back=False)
        fk.slab(mb, [(x, z - 0.045) for x, z in shield_outline(0.150, 0.220)], 0.016, "linen_white", bevel=0.002, back=False)
        fk.slab(mb, [(-0.066, -0.075), (0.066, -0.075), (0.072, -0.020), (-0.072, -0.020)], 0.0178, RED, bevel=0, back=False)
    for sign in (-1, 1):
        cord = [(0.120, 0.195), (0.128, 0.150), (0.108, 0.120), (0.128, 0.090)]
        fk.rod(mb, [(sign * x, -0.050, z) for x, z in fit_kit.curve(cord, 5)], 0.0045, RED, sides=6)
        for row in range(4):
            for k in range(row + 1):
                x, z = sign * (0.128 + (k - row / 2) * 0.026), 0.072 - 0.044 * row
                fk.rod(mb, [(x, -0.046, z), (x, -0.046, z - 0.012), (x, -0.046, z - 0.030)], [0.003, 0.0075, 0.0085], RED, sides=6)
    return fit_kit.finish(mb)


def tablet():
    """Large black tablet without letters: its text is not readable in any photograph."""
    mb, w, h = kit.MeshBuilder("Fit_Tablet_PiusIX"), TABLET["w"], TABLET["h"]
    frame = [(0.0, 0.0), (0.0, 0.055), (0.006, 0.062), (0.022, 0.064), (0.030, 0.072), (0.050, 0.098), (0.062, 0.100), (0.080, 0.092), (0.092, 0.070), (0.100, 0.066), (0.104, 0.056)]
    for side in range(4):
        rows, us = [], []
        for amount, d in frame:
            x, low, high = w / 2 - amount, amount, h - amount
            corners = [(-x, low), (x, low), (x, high), (-x, high)]
            (xa, za), (xb, zb) = corners[side], corners[(side + 1) % 4]
            rows.append([(xa, -d, za), (xb, -d, zb)])
            us.append([amount + side, amount + side + math.dist((xa, za), (xb, zb))])
        mb.grid(rows, np.array(us), np.cumsum([0] + [math.dist(p, q) for p, q in zip(frame, frame[1:])]), "marble_black")
    x = w / 2 - 0.104
    mb.polygon([(-x, -0.056, 0.104), (x, -0.056, 0.104), (x, -0.056, h - 0.104), (-x, -0.056, h - 0.104)], "marble_black")
    for sx in (-1, 1):
        for z in (0.24, h - 0.24):
            fk.ellipsoid(mb, (sx * (x - 0.10), -0.056, z), (0.017, 0.010, 0.017), BRONZE, 14, 6)
    return fit_kit.finish(mb)


def stoup():
    mb, stone = kit.MeshBuilder("Fit_HolyWaterStoup"), "marble_weathered"
    fk.chamfered_box(mb, -0.205, 0.205, -0.205, 0.205, 0.001, 0.085, stone, bevel=0.006)
    fk.chamfered_box(mb, -0.165, 0.165, -0.165, 0.165, 0.084, 0.140, stone, bevel=0.006, uv=(0.3, 0.7))
    stem = [(0.150, 0.139), (0.154, 0.150), (0.154, 0.166), (0.146, 0.178), (0.118, 0.188), (0.100, 0.206), (0.096, 0.222), (0.108, 0.232), (0.108, 0.244)]
    stem += [*fit_kit.curve([(0.096, 0.252), (0.116, 0.300), (0.132, 0.360), (0.126, 0.430), (0.098, 0.520), (0.074, 0.650), (0.066, 0.738)], 3)]
    stem += [(0.066, 0.748), (0.086, 0.756), (0.090, 0.768), (0.086, 0.780), (0.070, 0.786), (0.072, 0.800)]
    mb.lathe(stem, stone, segments=36)
    bowl = [*fit_kit.curve([(0.072, 0.800), (0.135, 0.812), (0.215, 0.842), (0.268, 0.884), (0.286, 0.924)], 3)]
    bowl += [(0.292, 0.930), (0.296, 0.946), (0.288, 0.958), (0.300, 0.968), (0.310, 0.986), (0.309, 1.008), (0.300, 1.022), (0.286, 1.026), (0.272, 1.018)]
    mb.lathe(bowl, stone, segments=48)
    hollow = fit_kit.curve([(0.272, 1.018), (0.258, 0.985), (0.215, 0.930), (0.140, 0.902), (0.060, 0.892), (0.0, 0.890)], 3)
    mb.lathe(hollow, stone, segments=48)
    return fit_kit.finish(mb)


def offering_box():
    """Square wooden pillar with moulded cap and foot that stands at the rope lines."""
    mb, wood = kit.MeshBuilder("Fit_OfferingBox"), BARE_WOOD

    def course(profile):
        corners = [(-1, -1), (1, -1), (1, 1), (-1, 1)]
        for side in range(4):
            a, b = Vector(corners[side]), Vector(corners[(side + 1) % 4])
            rows = [[(*(a * r), z), (*(b * r), z)] for r, z in profile]
            mb.grid(rows, np.array([[-r, r] for r, _ in profile]), np.cumsum([0] + [math.dist(p, q) for p, q in zip(profile, profile[1:])]), wood)

    course([(0.150, 0.001), (0.150, 0.098), (0.146, 0.104), (0.140, 0.106), (0.132, 0.118), (0.122, 0.126), (0.112, 0.130)])
    cap = [(0.112, 0.918), (0.118, 0.922), (0.121, 0.932), (0.130, 0.940), (0.138, 0.952), (0.140, 0.962), (0.148, 0.964), (0.152, 0.968), (0.152, 0.988), (0.147, 0.994)]
    course(cap)
    mb.polygon([(-0.147, -0.147, 0.994), (0.147, -0.147, 0.994), (0.147, 0.147, 0.994), (-0.147, 0.147, 0.994)], wood)
    for quarter in range(4):
        with fit_kit.moved(mb, fit_kit.at(turn=90 * quarter) @ fit_kit.at(0, -0.097)):
            fk.slab(mb, [(-0.112, 0.128), (0.112, 0.128), (0.112, 0.920), (-0.112, 0.920)], 0.015, wood, bevel=0.002, grain=(0, 0, 1), back=False, uv=(quarter * 0.4, 0.0),
                    holes=[[(-0.070, 0.190), (0.070, 0.190), (0.070, 0.860), (-0.070, 0.860)]])
            fit_kit.printed_sheet(mb, -0.072, 0.072, 0.188, 0.862, wood, y=-0.004)
    fk.chamfered_box(mb, -0.050, 0.050, -0.012, 0.012, 0.992, 0.9965, "brass", bevel=0.001)
    fk.chamfered_box(mb, -0.035, 0.035, -0.002, 0.002, 0.9945, 0.9972, "plastic_black", bevel=0.0003)
    return fit_kit.finish(mb)


def place_passage_items():
    quarter = math.pi / 2
    kit.place(papal_arms(), fk.COLLECTION, (0.003 - walls.PASSAGE_FACE_X, SHIELD_Y, SHIELD_Z), quarter)
    kit.place(prelate_arms(), fk.COLLECTION, (walls.PASSAGE_FACE_X - 0.003, SHIELD_Y, SHIELD_Z), -quarter)
    kit.place(tablet(), fk.COLLECTION, (0.018 - D.PASSAGE_HALF_WIDTH, TABLET["y"], TABLET["z"]), quarter)


def place_floor_items(plan):
    basin = stoup()
    for number, (x, y, degrees) in enumerate(STOUPS, 1):
        fk.put(basin, x, y, 0.0, degrees, name=f"Fit_HolyWaterStoup_{number}")
    box = offering_box()
    spots = [(math.copysign(10.62, x), 4.80) for x, _ in plan["offering_pillars"]] + [tuple(kit.polar(20.45, 46.6).to_2d())]
    for number, ((x, y), degrees) in enumerate(zip(spots, (8, -10, 47)), 1):
        fk.put(box, x, y, 0.0, degrees, name=f"Fit_OfferingBox_{number}")
