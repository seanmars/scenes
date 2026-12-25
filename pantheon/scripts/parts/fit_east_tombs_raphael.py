"""Tomb of Raphael: window in the podium with the antique sarcophagus, wreath and doves; inscriptions beside the aedicule; statue and bust."""

import math

import numpy as np

import dims as D
import kit
from parts import cladding as cl
from parts.fit_east_tombs_furniture import label_mesh
from parts.fit_east_tombs_kit import BRONZE, IRON, PAVONAZZETTO, RAPHAEL, TITLING, WHITE, put
from parts.fit_kit import at, curve, finish, left_of, moved, plate, raised_letters, run_length, sculpture, spiral
from parts.fit_ornament import ball, frond, leafy_tube, petal, ribbon, skin, tube, turned

R = D.ROTUNDA_R
OLD_MARBLE, TUFA, PATINA = "marble_weathered", "brick_roman", "bronze_patina"
VEINED = "marble_veined_blue"
INK = "plastic_black"
LEAF, FLOWER = "leaf_green", "paint_red"

FRONT_Y, GLASS_Y, ARCH_Y = -1.360, -1.260, -1.040
MOUTH = (1.0985, 0.5915, 1.4985)
PANE = (1.020, 0.660, 1.4970)
Z_LEDGE, Z_FLOOR = 0.360, 0.100
ARCH_HALF, ARCH_SPRING, ARCH_CROWN, ARCH_THICK = 0.820, 0.840, 1.300, 0.160
CHAMBER_BACK = 0.480

CHEST_W, CHEST_H, CHEST_D, CHEST_Y = 1.900, 0.545, 0.690, -0.420

PLAQUE_ARC, PLAQUE_Z, PLAQUE_SIZE = 2.37, 2.61, (1.075, 0.865)
CARRACCI = (2.53, 1.06, 0.82, 0.64)


class SegmentalArch:
    """Opening with short upright jambs and a segmental head, for MeshBuilder.wall."""

    def __init__(self, half, z0, centre, radius, segments=28):
        self.half, self.z0, self.centre, self.radius, self.segments = half, z0, centre, radius, segments
        self.x0, self.x1 = -half, half

    def grown(self, amount, z0=None):
        return SegmentalArch(self.half + amount, self.z0 if z0 is None else z0, self.centre, self.radius + amount, self.segments)

    def head(self, x):
        return self.centre + math.sqrt(max(self.radius**2 - min(abs(x), self.half) ** 2, 0.0))

    def breaks(self):
        end = math.asin(self.half / self.radius)
        return [self.radius * math.sin(t) for t in np.linspace(-end, end, self.segments + 1)]

    def span(self, x):
        return self.z0, self.head(x)

    def outline(self):
        """From the foot of the left jamb over the head to the foot of the right jamb."""
        head = [(x, self.head(x)) for x in self.breaks()]
        middle = (self.z0 + head[0][1]) / 2
        return [(-self.half, self.z0), (-self.half, middle), *head, (self.half, middle), (self.half, self.z0)]


ARCH_RADIUS = (ARCH_HALF**2 + (ARCH_CROWN - ARCH_SPRING) ** 2) / (2 * (ARCH_CROWN - ARCH_SPRING))
ARCH = SegmentalArch(ARCH_HALF, Z_FLOOR, ARCH_CROWN - ARCH_RADIUS, ARCH_RADIUS)


def splayed_frame(mb):
    (x, z0, z1), (u, w0, w1) = MOUTH, PANE
    front, back = FRONT_Y + 0.001, GLASS_Y
    slope = math.hypot(x - u, back - front)
    for side in (-1, 1):
        corners = [(side * x, front, z0), (side * u, back, w0), (side * u, back, w1), (side * x, front, z1)]
        mb.face(corners, [(z0, 0), (w0, slope), (w1, slope), (z1, 0)], PAVONAZZETTO, flip=side > 0)
    rise = math.hypot(w0 - z0, back - front)
    mb.face([(-x, front, z0), (x, front, z0), (u, back, w0), (-u, back, w0)], [(-x, 1.3), (x, 1.3), (u, 1.3 + rise), (-u, 1.3 + rise)], PAVONAZZETTO)
    mb.face([(-u, ARCH_Y, w1), (u, ARCH_Y, w1), (x, front, z1), (-x, front, z1)], [(-u, 0.32), (u, 0.32), (x, 0), (-x, 0)], VEINED)
    mb.face([(-u, back, w0), (u, back, w0), (u, back, Z_LEDGE), (-u, back, Z_LEDGE)], [(-u, w0), (u, w0), (u, Z_LEDGE), (-u, Z_LEDGE)], PAVONAZZETTO)


def window_box(mb):
    """Side walls and ledge between the pane and the arch wall."""
    u, top = PANE[0], PANE[2]
    for side in (-1, 1):
        points = [(side * u, GLASS_Y, Z_LEDGE), (side * u, ARCH_Y, Z_LEDGE), (side * u, ARCH_Y, top), (side * u, GLASS_Y, top)]
        mb.face(points, [(GLASS_Y + 4, 0.2), (ARCH_Y + 4, 0.2), (ARCH_Y + 4, top), (GLASS_Y + 4, top)], VEINED, flip=side > 0)
    mb.face([(-u, GLASS_Y, Z_LEDGE), (u, GLASS_Y, Z_LEDGE), (u, ARCH_Y, Z_LEDGE), (-u, ARCH_Y, Z_LEDGE)], [(-u, 0), (u, 0), (u, 0.25), (-u, 0.25)], VEINED)


def arch_wall(mb):
    """Two book-matched slabs with the archivolt round the opening."""
    u, top = PANE[0], PANE[2]
    wider = ARCH.grown(0.075, Z_LEDGE)
    for side in (-1, 1):
        def mapping(s, z, side=side):
            return (side * s, ARCH_Y, z)
        mb.wall(mapping, 0.0008, u, Z_LEDGE, top, VEINED, holes=[wider], dx=0.4, flip=side < 0)
    profile = [(0.075, 0.0), (0.073, -0.004), (0.068, -0.004), (0.066, 0.001), (0.056, 0.002), (0.054, -0.002), (0.050, -0.002), (0.048, 0.004), (0.030, 0.012), (0.014, 0.012), (0.003, 0.004), (0.0, -0.012), (0.0, -0.060), (0.002, -ARCH_THICK)]
    rows = [[(x, ARCH_Y - lift, max(z, Z_LEDGE) if lift > -0.03 else z) for x, z in ARCH.grown(grow).outline()] for grow, lift in profile]
    lengths = run_length(ARCH.outline())
    mb.grid(rows, lengths, run_length(profile), VEINED, flip=True)


def chamber(mb):
    """Rough barrel of brick and tufa behind the arch, with floor and back wall."""
    rng = np.random.default_rng(4)
    ys = np.linspace(ARCH_Y + ARCH_THICK, CHAMBER_BACK, 9)
    lengths = run_length(ARCH.outline())
    rows = []
    for k, y in enumerate(ys):
        ring = np.array(ARCH.grown(0.030 if y < -0.52 else 0.110).outline() if k else ARCH.outline())
        row = np.stack([ring[:, 0], np.full(len(ring), y), ring[:, 1]], axis=1)
        if k:
            row += rng.uniform(-0.012, 0.012, row.shape) * (1, 0.3, 1)
        row[[0, -1], 2] = Z_FLOOR
        rows.append(row)
    along, up = np.meshgrid(lengths, ys)
    mb.grid(rows, up, along, TUFA, flip=True)
    back = [(x, CHAMBER_BACK - 0.012, z) for x, z in ARCH.grown(0.135).outline()]
    mb.polygon(back[::-1], TUFA, x_dir=(1, 0, 0))
    x = ARCH_HALF + 0.14
    mb.face([(-x, ARCH_Y, Z_FLOOR), (x, ARCH_Y, Z_FLOOR), (x, CHAMBER_BACK, Z_FLOOR), (-x, CHAMBER_BACK, Z_FLOOR)], [(-x, 0), (x, 0), (x, 1.5), (-x, 1.5)], VEINED)


def window():
    mb = kit.MeshBuilder("Fit_Raphael_Window")
    splayed_frame(mb)
    window_box(mb)
    arch_wall(mb)
    chamber(mb)
    put(mb.to_mesh(35.0), RAPHAEL, (0, R))


def chest(mb):
    """Plain chest with a fillet above and below the sunk front field."""
    x, h, y1 = CHEST_W / 2, CHEST_H, CHEST_D
    front = [(0.0, 0.0), (0.0, 0.040), (0.004, 0.043), (0.012, 0.047), (0.012, h - 0.056), (0.004, h - 0.052), (0.0, h - 0.049), (0.0, h - 0.004), (0.004, h)]
    rows = [[(s, d, z) for s in np.linspace(-x, x, 15)] for d, z in front]
    mb.grid(rows, np.linspace(-x, x, 15), run_length(front), OLD_MARBLE)
    mb.box(-x, x, 0.004, y1, 0, h, OLD_MARBLE, skip="yzY")


def skull(mb, x, z):
    """Ox skull with horns, a bead string on the forehead and hanging fillets."""
    levels = [(0.115, 0.050), (0.100, 0.066), (0.075, 0.070), (0.050, 0.062), (0.030, 0.064), (0.010, 0.046), (-0.030, 0.034), (-0.065, 0.031), (-0.085, 0.024), (-0.095, 0.010)]
    across = np.linspace(-1, 1, 9)
    rows = []
    for dz, half in levels[::-1]:
        crown = 0.020 * (1 - np.abs(across) ** 2.4) + 0.006 * (np.abs(np.abs(across) - 0.62) < 0.14) * (0.0 < dz < 0.06)
        rows.append(np.stack([x + across * half, -crown, np.full(9, z + dz)], axis=1))
    rows = np.array(rows)
    mb.grid(rows, rows[:, :, 0], rows[:, :, 2], OLD_MARBLE)
    for side in (-1, 1):
        horn = curve([(x + side * 0.055, -0.010, z + 0.098), (x + side * 0.095, -0.012, z + 0.100), (x + side * 0.125, -0.010, z + 0.128), (x + side * 0.122, -0.006, z + 0.158)], 4)
        tube(mb, horn, np.linspace(0.014, 0.004, len(horn)), OLD_MARBLE, 7)
        with moved(mb, at(0, -0.012, 0)):
            ball(mb, (x + side * 0.040, 0, z + 0.040), 0.010, OLD_MARBLE, 4, 8)
        fillet = [(x + side * 0.082, z + 0.080), (x + side * 0.090, z + 0.010), (x + side * 0.078, z - 0.070), (x + side * 0.092, z - 0.150)]
        ribbon(mb, curve(fillet, 5), 0.010, 0.007, OLD_MARBLE)
    for t in np.linspace(-1, 1, 11):
        ball(mb, (x + 0.052 * t, -0.018, z + 0.070 + 0.022 * t * t), 0.0065, OLD_MARBLE, 4, 6)


def swag(mb, centre, half, top, depth):
    """Leaf garland bound at both ends with crossed ribbons."""
    t = np.linspace(-1, 1, 41)
    path = np.stack([centre + half * t, np.full(41, 0.004), top - depth * (1 - np.abs(t) ** 2.3)], axis=1)
    leafy_tube(mb, path, lambda s: 0.020 + 0.021 * math.sin(math.pi * s) ** 0.8, OLD_MARBLE, leaf=0.044, around=7, relief=0.24, turn_at=0.5)
    for index in (5, 8, 32, 35):
        a, b = path[index - 1], path[index + 1]
        heading = math.atan2(b[2] - a[2], b[0] - a[0])
        normal = np.array([-math.sin(heading), math.cos(heading)]) * 0.036
        middle = path[index][[0, 2]]
        lift = 0.030 * np.sin(np.linspace(0.1, math.pi - 0.1, 7))
        ribbon(mb, np.linspace(middle - normal, middle + normal, 7), 0.0075, 0.003, OLD_MARBLE, lift=lift)


def flutter(mb, x, z, side):
    path = curve([(x, z), (x + side * 0.060, z + 0.016), (x + side * 0.105, z - 0.022), (x + side * 0.155, z + 0.004), (x + side * 0.190, z - 0.028), (x + side * 0.172, z - 0.052)], 6)
    ribbon(mb, path, np.linspace(0.010, 0.015, len(path)), 0.007, OLD_MARBLE)


def bird(mb, x, z, side):
    """Small bird that pecks at the garland."""
    body = curve([(x - side * 0.055, z - 0.006), (x - side * 0.018, z), (x + side * 0.020, z + 0.012), (x + side * 0.038, z + 0.026)], 4)
    frond(mb, body, 0.019, 0.014, OLD_MARBLE)
    petal(mb, (x + side * 0.006, z + 0.008), (x - side * 0.048, z + 0.018), 0.011, 0.019, OLD_MARBLE)
    ball(mb, (x + side * 0.041, -0.003, z + 0.030), 0.0095, OLD_MARBLE, 4, 7)
    petal(mb, (x + side * 0.046, z + 0.030), (x + side * 0.064, z + 0.026), 0.0035, 0.006, OLD_MARBLE, steps=3, across=3)
    for leg in (-0.004, 0.010):
        tube(mb, [(x + leg, -0.003, z - 0.012), (x + leg + 0.003, -0.003, z - 0.038)], 0.0016, OLD_MARBLE, 4)


def sarcophagus():
    mb = kit.MeshBuilder("Fit_Raphael_Sarcophagus")
    chest(mb)
    with moved(mb, at(0, 0.012, 0)):
        for x in (-0.795, 0.0, 0.795):
            skull(mb, x, 0.335)
        for side in (-1, 1):
            swag(mb, side * 0.3975, 0.292, 0.425, 0.290)
            flutter(mb, side * 0.110, 0.462, side)
            flutter(mb, side * 0.690, 0.462, -side)
            bird(mb, side * 0.215, 0.100, side)
            bird(mb, side * 0.590, 0.098, -side)
    for x in (-0.447, 0.006, 0.405, 0.872):
        plate(mb, [(x - 0.006, CHEST_H - 0.044), (x + 0.007, CHEST_H - 0.040), (x + 0.010, CHEST_H - 0.002), (x - 0.009, CHEST_H - 0.002)], -0.0015, 0.001, IRON, 0.0005)
    put(finish(mb), RAPHAEL, (0, R + CHEST_Y), Z_FLOOR)
    inscription()


def inscription():
    """Thin engraved capitals, filled dark, in three lines."""
    mb = kit.MeshBuilder("Fit_Raphael_SarcophagusLetters")

    def line(text, height, x, z, width, y=0.0):
        raised_letters(mb, text, TITLING, height, x, z, INK, y=y, depth=0.0008, width=width, resolution=1)

    top = CHEST_H - 0.040
    line("ILLE · HIC · EST · RAPHAEL", 0.023, -0.632, top, 0.360)
    line("TIMVIT · QVO · SOSPITE · VINCI", 0.023, -0.218, top, 0.425)
    line("RERVM · MAGNA · PARENS", 0.023, 0.205, top, 0.356)
    line("ET · MORIENTE · MORI", 0.023, 0.636, top, 0.305)
    line("OSSA · ET · CINERES", 0.025, -0.400, 0.296, 0.268, 0.012)
    line("RAPH · SANCTII · VRBIN", 0.025, 0.410, 0.296, 0.345, 0.012)
    line("GREGORIVS · XVI · P · M · ANNO · III · INDICT · VI · ARCAM · ANTIQVI · OPERIS · CONCESSIT", 0.021, 0.0, 0.010, 1.240)
    put(mb.to_mesh(), RAPHAEL, (0, R + CHEST_Y), Z_FLOOR)


def sepulcrum_slab():
    mb = kit.MeshBuilder("Fit_Raphael_SepulcrumSlab")
    with moved(mb, at(0, -0.660, Z_FLOOR + 0.001, tilt=-90)):
        plate(mb, [(-0.250, -0.150), (0.250, -0.150), (0.250, 0.150), (-0.250, 0.150)], -0.020, 0.0, WHITE, 0.004)
        for x0, x1, z0, z1 in ((-0.24, 0.24, 0.128, 0.140), (-0.24, 0.24, -0.140, -0.128), (-0.240, -0.228, -0.128, 0.128), (0.228, 0.240, -0.128, 0.128)):
            plate(mb, [(x0, z0), (x1, z0), (x1, z1), (x0, z1)], -0.025, -0.019, WHITE, 0.002)
        for text, z, width in (("SEPVLCRVM", 0.055, 0.300), ("RAPHAELIS · SANCTII", -0.015, 0.400), ("VRBINATIS", -0.085, 0.260)):
            raised_letters(mb, text, TITLING, 0.036, 0.0, z, INK, y=-0.0202, depth=0.0008, width=width, resolution=1)
    put(finish(mb), RAPHAEL, (0, R))


def bronze_wreath():
    """Laurel wreath of Urbino: scaled leaves, berries, a cartouche with two volutes, ribbon and inner plate."""
    mb = kit.MeshBuilder("Fit_Raphael_Wreath")
    angles = np.linspace(0, 2 * math.pi, 73)
    ring = [(0.190 * math.sin(a), 0.0, 0.235 * math.cos(a)) for a in angles]
    leafy_tube(mb, ring, 0.060, PATINA, leaf=0.062, around=7, relief=0.22, steps=(6, 5), turn_at=0.5, closed=True)
    rng = np.random.default_rng(1)
    for _ in range(60):
        a, b = rng.uniform(0, 2 * math.pi), rng.uniform(-1.5, 1.5)
        reach = 0.063
        ball(mb, ((0.190 + reach * math.sin(b)) * math.sin(a), -reach * math.cos(b), (0.235 + reach * math.sin(b)) * math.cos(a)), 0.0075, PATINA, 4, 6)
    cartouche(mb)
    wound_ribbon(mb, 1.10, 0.030, "NEL IV CENTENARIO")
    wound_ribbon(mb, -1.35, 0.026)
    with moved(mb, at(0, 0.004, 0.085)):
        plate(mb, [(-0.075, -0.035), (0.075, -0.035), (0.085, 0.040), (-0.085, 0.040)], -0.016, 0.0, PATINA, 0.004, back=True)
        for side in (-1, 1):
            tail = curve([(side * 0.030, -0.030), (side * 0.036, -0.090), (side * 0.030, -0.170), (side * 0.044, -0.205)], 5)
            ribbon(mb, tail, 0.019, 0.010, PATINA, lift=0.006 * np.sin(np.linspace(0, 6, len(tail))))
        raised_letters(mb, "VRBIN", TITLING, 0.026, 0.0, -0.008, PATINA, y=-0.016, depth=0.003, width=0.110, resolution=1)
    lean = at(-0.745, -1.150, 0.0, turn=16, tilt=7)
    mb.verts = [tuple(lean @ kit.Vector((x, y, z + 0.297))) for x, y, z in mb.verts]
    put(finish(mb), RAPHAEL, (0, R), Z_LEDGE + 0.002)


def cartouche(mb):
    with moved(mb, at(0, -0.030, 0.285)):
        rows, widths = [], [(0.040, -0.075, 0.030), (0.046, -0.030, 0.042), (0.058, 0.010, 0.040), (0.070, 0.040, 0.022), (0.074, 0.052, 0.004)]
        for half, z, lift in widths:
            rows.append([(half * k, -lift + 0.020 * k * k, z - 0.012 * (1 - k * k)) for k in np.linspace(-1, 1, 9)])
        rows = np.array(rows)
        mb.grid(rows, rows[:, :, 0], rows[:, :, 2], PATINA)
        mb.grid(rows + (0, 0.008, 0), rows[:, :, 0], rows[:, :, 2], PATINA, flip=True)
        for side in (-1, 1):
            scroll = spiral((side * 0.108, 0.004), 0.040, 0.012, 90, -side * 1.4, 24)
            band = np.vstack([[(side * 0.050, 0.046)], scroll])
            edge = left_of(band) * 0.0025
            rings = [[(*(p + e), y) for e, y in ((n, 0.034), (n, -0.050), (-n, -0.050), (-n, 0.034))] for p, n in zip(band, edge)]
            skin(mb, np.array(rings)[:, :, [0, 2, 1]], PATINA, caps=True)
            tube(mb, [(side * 0.108, 0.030, 0.004), (side * 0.108, -0.054, 0.004)], 0.010, PATINA, 8)


def wound_ribbon(mb, angle, half_width, text=None):
    """Band across the wreath, with raised letters when a text is given."""
    centre = np.array([0.190 * math.sin(angle), 0.0, 0.235 * math.cos(angle)])
    turn = math.degrees(math.atan2(-0.235 * math.sin(angle), 0.190 * math.cos(angle)))
    with moved(mb, at(*centre, roll=-turn + 28)):
        arc = np.linspace(-1.9, 1.9, 15)
        rows = [[(dx, -(0.066 + lift) * math.cos(b), (0.066 + lift) * math.sin(b)) for b in arc] for dx, lift in ((half_width, -0.012), (half_width, 0.002), (0, 0.004), (-half_width, 0.002), (-half_width, -0.012))]
        mb.grid(rows, arc * 0.066, run_length([(half_width, 0), (half_width, 0.014), (0, 0.014), (-half_width, 0.014), (-half_width, 0)]), PATINA)
        if text:
            first = len(mb.verts)
            raised_letters(mb, text, TITLING, 0.022, 0.0, -0.011, PATINA, depth=0.003, width=0.190, resolution=1)
            mb.verts[first:] = [(-z, -(0.0695 - y) * math.cos(x / 0.07), (0.0695 - y) * math.sin(x / 0.07)) for x, y, z in mb.verts[first:]]


def rods():
    """Two short rods that carry the doves from the crown of the arch."""
    mb = kit.MeshBuilder("Fit_Raphael_DoveRods")
    for x0, x1 in ((-0.050, -0.072), (0.060, 0.052)):
        tube(mb, [(x0, -0.780, 1.315), (x1, -0.780, 1.090)], 0.0045, IRON, 6)
    put(mb.to_mesh(), RAPHAEL, (0, R))


def plaque(name, azimuth, arc, z, width, height, picture, d, edge=PAVONAZZETTO):
    """Inscribed slab bent to the pier wall, with the photographed face and a chamfered rim."""
    c, wall = cl.Cladding(name), cl.concave(R, 0.0, 0.14)
    rect = (arc - width / 2, arc + width / 2, z - height / 2, z + height / 2)
    c.frame(wall, rect, [(0, 0.004), (0, d - 0.002), (0.002, d)], edge)
    s0, s1, z0, z1 = cl.inset(rect, 0.002)
    shares = np.linspace(0, 1, 9)
    c.mb.grid([[wall.point(s0 + (s1 - s0) * t, level, d) for t in shares] for level in (z0, z1)], shares, [0, 1], picture)
    put(c.mb.to_mesh(), azimuth)


def anthurium():
    """Red anthurium in a dark pot in front of the podium."""
    mb = kit.MeshBuilder("Fit_Raphael_Anthurium")
    turned(mb, [(0.0, 0.0), (0.100, 0.0), (0.106, 0.008), (0.140, 0.270), (0.146, 0.285), (0.146, 0.315), (0.136, 0.315), (0.130, 0.280), (0.0, 0.275)], INK, 32)
    rng = np.random.default_rng(9)
    for k in range(30):
        a = 2.4 * k + rng.uniform(-0.3, 0.3)
        red = k % 5 < 2
        lean, tall = rng.uniform(0.05, 0.24), rng.uniform(0.28, 0.46) if red else rng.uniform(0.10, 0.34)
        tip = np.array([lean * math.sin(a), -lean * math.cos(a), 0.29 + tall])
        tube(mb, curve([(0.03 * math.sin(a), -0.03 * math.cos(a), 0.28), (0.4 * tip[0], 0.4 * tip[1], 0.28 + 0.65 * tall), tuple(tip)], 3), 0.0028, LEAF, 4)
        with moved(mb, at(*tip, turn=math.degrees(a), tilt=-rng.uniform(35, 65))):
            heart(mb, 0.052 if red else 0.072, FLOWER if red else LEAF)
            if red:
                tube(mb, [(0, -0.004, 0.010), (0, -0.030, 0.046)], [0.0042, 0.0026], "marble_giallo_senese", 5)
    put(finish(mb, 55), RAPHAEL, (0.52, R - 1.80))


def heart(mb, size, mat):
    """Heart-shaped leaf with a front and a back, its stalk at the origin."""
    rows = []
    for t in np.linspace(0, 1, 7):
        half = size * 0.72 * math.sin(math.pi * min(0.20 + 0.80 * t, 1.0)) ** 0.8
        z = size * (0.45 - 1.65 * t)
        rows.append([(k * half, -0.10 * size * (1 - k * k) - 0.20 * size * math.sin(math.pi * t), z + 0.25 * size * k * k * (1 - t)) for k in (-1.0, -0.5, 0.0, 0.5, 1.0)])
    rows = np.array(rows[::-1])
    mb.grid(rows, rows[:, :, 0], rows[:, :, 2], mat)
    mb.grid(rows + (0, 0.0012, 0), rows[:, :, 0], rows[:, :, 2], mat, flip=True)


def build():
    window()
    sarcophagus()
    sepulcrum_slab()
    bronze_wreath()
    rods()
    if doves := sculpture("raphael_bronze_doves", BRONZE, 0.27):
        put(doves, RAPHAEL, (0.0, R - 0.780), 0.880)
    plaque("Fit_Raphael_Epitaph", RAPHAEL, -PLAQUE_ARC, PLAQUE_Z, *PLAQUE_SIZE, "art_raphael_epitaph", 0.016)
    plaque("Fit_Raphael_BibbienaPlaque", RAPHAEL, PLAQUE_ARC, PLAQUE_Z, *PLAQUE_SIZE, "art_bibbiena_plaque", 0.016)
    plaque("Fit_Raphael_CarracciPlaque", RAPHAEL, *CARRACCI, "art_carracci_plaque", 0.020, WHITE)
    anthurium()
    put(label_mesh(), RAPHAEL, (-1.02, R - 1.78))
