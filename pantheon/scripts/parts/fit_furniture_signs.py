"""Signs and technical equipment: silence signs, information panels, card stands, extinguishers, loudspeakers, floodlights, truss.

Templates look to -Y, x runs to the viewer's right, foot on z = 0.
"""

import math
import random

import numpy as np

import dims as D
import kit
from parts import fit_kit
from parts import fit_furniture_kit as fk

BLACK, STEEL, IRON, WHITE = "plastic_black", "steel_brushed", "iron_dark", "plastic_white"
PAPER, CREAM, INK = "linen_white", "paper_print", "plastic_black"
RED, SPEAKER_GREY = "paint_red", "paint_grey"
SERIF_BOLD = "timesbd.ttf"

SILENCE_LINES = [
    ("BASILICA", SERIF_BOLD, 0.0600, 0.590, 0.345),
    ("SANTA MARIA AD MARTYRES", SERIF_BOLD, 0.0255, 0.520, 0.405),
    ("LUOGO SACRO", SERIF_BOLD, 0.0225, 0.425, 0.215),
    ("MANTENERE IL SILENZIO", SERIF_BOLD, 0.0225, 0.362, 0.360),
    ("SACRED PLACE", SERIF_BOLD, 0.0225, 0.244, 0.238),
    ("SILENCE PLEASE", SERIF_BOLD, 0.0225, 0.184, 0.262),
    ("PANTHEON", SERIF_BOLD, 0.0600, 0.068, 0.412),
]
SILENCE_RULES = [(0.500, 0.135), (0.325, 0.090), (0.166, 0.135)]
SILENCE_SPOTS = [(20.55, 211.0, -4), (20.55, 131.6, 5), (20.80, 53.4, 3)]

SPEAKER_SPOTS = [("Double", 19.88, 253.3, 0), ("Double", 19.88, 106.8, 0), ("Single", 21.33, 213.9, 6), ("Single", 21.33, 146.1, -6)]
CARD_SPOTS = [(9.05, 5.35, 12), (-9.25, 5.60, -8), (-2.05, 6.12, 5), (15.20, -14.35, 46)]
EXTINGUISHER_SPOTS = [(21.02, 28.6), (22.45, 234.8)]
PANELS = [("Photos", 20.85, 15.0, 4), ("Drawing", 20.55, 29.7, 3), ("Section", 20.85, 345.0, -5)]

FLOODLIGHT_AZIMUTHS = (228.0, 132.0)
FLOODLIGHT_R = 21.36
CORNICE_BOX_AZIMUTH, CORNICE_BOX_R = 332.8, 21.05


def text_rows(mb, x0, x1, top, count, y, rng, pitch=0.0115):
    """Lines of small print too small to read in the photographs, shown as thin grey rules."""
    for k in range(count):
        short = 0.35 if rng.random() < 0.15 else 0.02 * rng.random()
        z = top - pitch * k
        fit_kit.printed_sheet(mb, x0, x1 - (x1 - x0) * short, z - 0.0018, z + 0.0018, INK, y=y)


def silence_sign():
    """White board in a rounded aluminium frame on two thin legs."""
    mb = kit.MeshBuilder("Fit_SilenceSign")
    low, half, height, edge = 0.880, 0.268, 0.752, 0.028
    for x in (-0.205, 0.205):
        fk.rod(mb, [(x, 0.012, low + 0.35), (x, 0.012, 0.014)], 0.0085, WHITE, sides=10)
        fk.rod(mb, [(x, -0.190, 0.0125), (x, 0.190, 0.0125)], 0.0095, WHITE, sides=10)
        for y in (-0.195, 0.195):
            fk.ellipsoid(mb, (x, y, 0.0125), (0.0125, 0.016, 0.0120), BLACK, 10, 6)
    with fit_kit.moved(mb, fit_kit.at(0, 0, low)):
        outer, inner = fk.rounded_rect(-half, half, 0.0, height, 0.026), fk.rounded_rect(edge - half, half - edge, edge, height - edge, 0.005, 2)
        fk.slab(mb, outer, 0.022, STEEL, bevel=0.007, steps=3, holes=[inner])
        fk.chamfered_box(mb, 0.01 - half, half - 0.01, -0.013, -0.004, 0.01, height - 0.01, WHITE, bevel=0)
        for text, font, size, z, width in SILENCE_LINES:
            fit_kit.printed_letters(mb, text, font, size, 0, z + edge, BLACK, y=-0.013, width=width)
        for z, reach in SILENCE_RULES:
            fit_kit.printed_sheet(mb, -reach, reach, z + edge - 0.0014, z + edge + 0.0014, BLACK, y=-0.013)
    return fit_kit.finish(mb)


def panel_photos(mb, y, rng):
    text_rows(mb, -0.10, 0.10, 0.915, 2, y, rng, 0.018)
    pictures = [(-0.235, -0.120, 0.600, 0.790), (-0.055, 0.225, 0.340, 0.530), (-0.235, -0.105, 0.130, 0.270)]
    for x0, x1, z0, z1 in pictures:
        fit_kit.printed_sheet(mb, x0, x1, z0, z1, "bronze_patina", y=y)
        fit_kit.printed_sheet(mb, x0 + 0.012, x1 - 0.02, z0 + 0.35 * (z1 - z0), z1 - 0.012, "granite_grey", y=y - 0.0006)
    text_rows(mb, -0.090, 0.225, 0.790, 15, y, rng)
    text_rows(mb, -0.235, -0.085, 0.530, 16, y, rng)
    text_rows(mb, -0.080, 0.225, 0.270, 12, y, rng)


def panel_drawing(mb, y, rng):
    text_rows(mb, -0.12, 0.12, 0.900, 2, y, rng, 0.020)
    text_rows(mb, -0.225, -0.015, 0.810, 24, y, rng)
    text_rows(mb, 0.015, 0.225, 0.810, 24, y, rng)
    front_view(mb, 0.0, 0.150, 0.40, y)


def panel_section(mb, y, rng):
    text_rows(mb, -0.14, 0.14, 0.910, 1, y, rng)
    text_rows(mb, -0.225, 0.225, 0.840, 5, y, rng)
    section_view(mb, 0.0, 0.090, 0.42, y)


def front_view(mb, x, z, s, y):
    def line(points, width=0.0022):
        fk.painted_line(mb, [(x + a * s, z + b * s) for a, b in points], width, INK, y - fit_kit.PRINT_LIFT)

    line([(-0.5, 0), (0.5, 0)], 0.003)
    for k in range(8):
        c = -0.40 + 0.80 * k / 7
        line([(c - 0.022, 0), (c - 0.019, 0.30)])
        line([(c + 0.022, 0), (c + 0.019, 0.30)])
    line([(-0.45, 0.31), (0.45, 0.31)])
    line([(-0.45, 0.36), (0.45, 0.36)])
    line([(-0.47, 0.36), (0, 0.56), (0.47, 0.36)])
    line([(0.40 * math.cos(a), 0.50 + 0.22 * math.sin(a)) for a in np.linspace(0.45, math.pi - 0.45, 16)])


def section_view(mb, x, z, s, y):
    def line(points, width=0.0022):
        fk.painted_line(mb, [(x + a * s, z + b * s) for a, b in points], width, INK, y - fit_kit.PRINT_LIFT)

    dome = [(0.46 * math.cos(a), 0.48 + 0.46 * math.sin(a)) for a in np.linspace(0, math.pi, 25)]
    line([(-0.60, 0), (0.60, 0)], 0.003)
    line([(0.46, 0), (0.46, 0.48)] + dome[:11])
    line(dome[14:] + [(-0.46, 0)])
    line([(0.58, 0), (0.58, 0.62), (0.44, 0.76), (0.24, 0.93), (0.10, 0.98)], 0.003)
    line([(-0.10, 0.98), (-0.24, 0.93), (-0.44, 0.76), (-0.58, 0.62), (-0.58, 0)], 0.003)
    for level in (0.27, 0.48):
        line([(-0.46, level), (0.46, level)])
    for k in range(-3, 4):
        line([(k * 0.115, 0), (k * 0.115, 0.27)])


def framed_plate(mb, z0, z1, half=0.315, edge=0.034):
    """Black frame with a cream sheet in its rebate; returns the plane of the sheet."""
    outer = [(-half, z0), (half, z0), (half, z1), (-half, z1)]
    inner = [(-half + edge, z0 + edge), (half - edge, z0 + edge), (half - edge, z1 - edge), (-half + edge, z1 - edge)]
    with fit_kit.moved(mb, fit_kit.at(0, -0.024)):
        fk.slab(mb, outer, 0.026, BLACK, bevel=0.003, holes=[inner])
        fk.chamfered_box(mb, -half + 0.008, half - 0.008, -0.012, -0.002, z0 + 0.008, z1 - 0.008, CREAM, bevel=0)
    return -0.036


def info_panel(kind):
    mb, rng = kit.MeshBuilder(f"Fit_InfoPanel_{kind}"), random.Random(kind)
    fk.chamfered_box(mb, -0.240, 0.240, -0.170, 0.170, 0.001, 0.062, BLACK, bevel=0.005)
    mb.lathe([(0.105, 0.061), (0.100, 0.078), (0.060, 0.110), (0.036, 0.150), (0.030, 0.168), (0.024, 0.172), (0.024, 1.780), (0.0, 1.781)], IRON, segments=24)
    y = framed_plate(mb, 0.520, 0.790)
    fit_kit.printed_sheet(mb, -0.235, -0.165, 0.600, 0.710, "bronze_patina", y=y)
    text_rows(mb, -0.130, 0.235, 0.715, 9, y, rng)
    framed_plate(mb, 0.800, 1.860)
    with fit_kit.moved(mb, fit_kit.at(0, 0, 0.830)):
        {"Photos": panel_photos, "Drawing": panel_drawing, "Section": panel_section}[kind](mb, y, rng)
    return fit_kit.finish(mb)


def card_stand():
    mb = kit.MeshBuilder("Fit_CardStand")
    mb.lathe([(0.0, 0.0005), (0.112, 0.0005), (0.115, 0.003), (0.114, 0.008), (0.090, 0.012), (0.012, 0.016), (0.006, 0.020), (0.0045, 0.030), (0.0045, 1.020)], IRON, segments=28)
    with fit_kit.moved(mb, fit_kit.at(0, 0.010, 1.015, tilt=-38)):
        fk.slab(mb, fk.rounded_rect(-0.105, 0.105, -0.070, 0.080, 0.005, 2), 0.004, WHITE, bevel=0.001, steps=1)
        text_rows(mb, -0.080, 0.080, 0.045, 5, -0.004, random.Random(4), 0.020)
    return fit_kit.finish(mb)


def extinguisher():
    """Red post with a pictogram plate and the extinguisher at its foot."""
    mb = kit.MeshBuilder("Fit_Extinguisher")
    mb.lathe([(0.0, 0.0005), (0.118, 0.0005), (0.120, 0.004), (0.118, 0.009), (0.020, 0.013), (0.0125, 0.020), (0.0125, 1.640), (0.0, 1.645)], RED, segments=24)
    fk.chamfered_box(mb, -0.095, 0.095, -0.020, -0.014, 1.420, 1.610, RED, bevel=0.002)
    fit_kit.printed_sheet(mb, -0.028, 0.012, 1.455, 1.545, WHITE, y=-0.020)
    fit_kit.printed_sheet(mb, -0.016, 0.000, 1.545, 1.562, WHITE, y=-0.020)
    fk.painted_line(mb, [(0.004, 1.556), (0.030, 1.548), (0.036, 1.500)], 0.007, WHITE, -0.0215)
    with fit_kit.moved(mb, fit_kit.at(0, -0.098, 0.012)):
        body = [(0.0, 0.0), (0.066, 0.0), (0.075, 0.010), (0.075, 0.400), *fit_kit.curve([(0.075, 0.400), (0.068, 0.440), (0.040, 0.468), (0.022, 0.478)], 4), (0.020, 0.505), (0.0, 0.506)]
        mb.lathe(body, RED, segments=32)
        mb.lathe([(0.0755, 0.170), (0.0755, 0.330)], PAPER, a0=-75, a1=75, segments=16)
        mb.lathe([(0.018, 0.500), (0.021, 0.506), (0.021, 0.528), (0.012, 0.536), (0.0, 0.537)], "brass", segments=16)
        for z0, z1 in ((0.545, 0.590), (0.532, 0.540)):
            fk.rod(mb, [(0, 0.010, 0.530), (0, -0.030, z0), (0, -0.105, z1)], 0.0065, BLACK, sides=8, squash=1.5)
        hose = [(0.018, 0.0, 0.515), (0.070, -0.010, 0.520), (0.105, -0.015, 0.440), (0.098, -0.020, 0.300), (0.090, -0.022, 0.160)]
        fk.rod(mb, fit_kit.curve(hose, 5), 0.0085, BLACK, sides=8)
        fk.rod(mb, [(0.090, -0.022, 0.165), (0.089, -0.022, 0.120), (0.088, -0.022, 0.075)], [0.011, 0.012, 0.019], BLACK, sides=10)
        for z in (0.110, 0.360):
            mb.lathe([(0.0755, z), (0.0775, z + 0.002), (0.0775, z + 0.018), (0.0755, z + 0.020)], STEEL, segments=32)
    return fit_kit.finish(mb)


def speaker_box(mb, z0, z1):
    fk.slab(mb, fk.rounded_rect(-0.055, 0.055, z0, z1, 0.006, 2), 0.088, SPEAKER_GREY, bevel=0.005)
    fk.slab(mb, fk.rounded_rect(-0.044, 0.044, z0 + 0.020, z1 - 0.020, 0.004, 2), 0.0895, "linen_white", bevel=0.001, steps=1, back=False)


def loudspeaker(kind):
    mb = kit.MeshBuilder(f"Fit_Loudspeaker_{kind}")
    double = kind == "Double"
    for r, low in ((0.375, 0.0), (0.285, 0.030), (0.190, 0.060)) if double else ((0.072, 0.0),):
        inner = max(r - 0.10, 0.0) if low else 0.0
        mb.lathe([(inner, low), (r - 0.004, low), (r, low + 0.004), (r, low + 0.026), (r - 0.004, low + 0.030), (max(r - 0.10, 0.02), low + 0.0305)], IRON, segments=56 if double else 28)
    foot = 0.0905 if double else 0.030
    mb.lathe([(0.100 if double else 0.040, foot), (0.034, foot + 0.002), (0.0245, foot + 0.014), (0.0245, 3.080), (0.022, 3.084), (0.0, 3.085)], IRON, segments=20)
    boxes = [(1.530, 2.165), (2.195, 2.830)] if double else [(1.950, 2.900)]
    with fit_kit.moved(mb, fit_kit.at(0, -0.034)):
        for z0, z1 in boxes:
            speaker_box(mb, z0, z1)
            for z in (z0 + 0.08, z1 - 0.08):
                fk.chamfered_box(mb, -0.030, 0.030, 0.000, 0.062, z - 0.012, z + 0.012, IRON, bevel=0.002)
    cable = [(0.026, 0.004, boxes[0][0] + 0.02), (0.052, 0.010, boxes[0][0] - 0.10), (0.030, 0.012, boxes[0][0] - 0.30), (0.028, 0.004, 0.60), (0.030, 0.0, 0.14), (0.110, 0.05, 0.098 if double else 0.006)]
    fk.rod(mb, fit_kit.curve(cable, 5), 0.0038, BLACK, sides=6)
    return fit_kit.finish(mb)


def floodlight_pair():
    """Two small LED floodlights on one rail, turned up toward the coffers."""
    mb = kit.MeshBuilder("Fit_Floodlights")
    fk.chamfered_box(mb, -0.270, 0.270, -0.030, 0.030, 0.001, 0.014, IRON, bevel=0.002)
    for x, swing in ((-0.140, 9), (0.140, -7)):
        with fit_kit.moved(mb, fit_kit.at(x, 0, 0.013, swing)):
            yoke = [(-0.118, 0, 0.130), (-0.118, 0, 0.012), (-0.104, 0, 0.004), (0.104, 0, 0.004), (0.118, 0, 0.012), (0.118, 0, 0.130)]
            fk.rod(mb, yoke, 0.0065, IRON, sides=6)
            with fit_kit.moved(mb, fit_kit.at(0, 0.020, 0.130, tilt=-52)):
                fk.slab(mb, fk.rounded_rect(-0.108, 0.108, -0.082, 0.082, 0.008, 2), 0.036, BLACK, bevel=0.004)
                fk.slab(mb, fk.rounded_rect(-0.090, 0.090, -0.064, 0.064, 0.004, 2), 0.0375, WHITE, bevel=0.001, steps=1, back=False)
                for k in range(9):
                    fk.chamfered_box(mb, -0.098 + 0.024 * k, -0.094 + 0.024 * k, 0.0, 0.026, -0.070, 0.070, BLACK, bevel=0)
    return fit_kit.finish(mb)


def cornice_equipment():
    """Black cabinet and lattice truss that lie on the main cornice beside the entrance arch."""
    mb = kit.MeshBuilder("Fit_CorniceTruss")
    fk.chamfered_box(mb, -0.225, 0.225, -0.090, 0.330, 0.002, 0.660, BLACK, bevel=0.006)
    fk.chamfered_box(mb, -0.190, 0.190, -0.094, -0.088, 0.045, 0.620, IRON, bevel=0.002)
    left, right, low, high, y = -0.42, 1.42, 0.030, 0.360, -0.150
    for z in (low, high):
        fk.rod(mb, [(left, y, z), (right, y, z)], 0.012, IRON, sides=8)
    posts = np.linspace(left, right, 4)
    for x in posts:
        for dx in (-0.022, 0.022):
            fk.rod(mb, [(x + dx, y, 0.002), (x + dx, y, high + 0.02)], 0.009, IRON, sides=8)
        fk.rod(mb, [(x, y, 0.014), (x, y + 0.42, 0.014)], 0.010, IRON, sides=8)
    for a, b in zip(posts, posts[1:]):
        fk.rod(mb, [(a + 0.03, y, low), (b - 0.03, y, high)], 0.007, IRON, sides=6)
        fk.rod(mb, [(a + 0.03, y, high), (b - 0.03, y, low)], 0.007, IRON, sides=6)
        fk.ellipsoid(mb, ((a + b) / 2, y, (low + high) / 2), 0.016, IRON, 10, 6)
    return fit_kit.finish(mb)


def place_signs():
    sign, stand, post = silence_sign(), card_stand(), extinguisher()
    for number, (r, azimuth, turned) in enumerate(SILENCE_SPOTS, 1):
        fk.put_polar(sign, r, azimuth, turned=turned, name=f"Fit_SilenceSign_{number}")
    for number, (x, y, degrees) in enumerate(CARD_SPOTS, 1):
        fk.put(stand, x, y, 0.0, degrees, name=f"Fit_CardStand_{number}")
    for number, (r, azimuth) in enumerate(EXTINGUISHER_SPOTS, 1):
        fk.put_polar(post, r, azimuth, name=f"Fit_Extinguisher_{number}")
    for kind, r, azimuth, turned in PANELS:
        fk.put_polar(info_panel(kind), r, azimuth, turned=turned)


def place_equipment():
    meshes = {kind: loudspeaker(kind) for kind in ("Double", "Single")}
    for number, (kind, r, azimuth, turned) in enumerate(SPEAKER_SPOTS, 1):
        fk.put_polar(meshes[kind], r, azimuth, turned=turned, name=f"Fit_Loudspeaker_{number}")
    lights = floodlight_pair()
    for number, azimuth in enumerate(FLOODLIGHT_AZIMUTHS, 1):
        fk.put_polar(lights, FLOODLIGHT_R, azimuth, D.Z_SPRINGING, name=f"Fit_Floodlights_{number}")
    fk.put_polar(cornice_equipment(), CORNICE_BOX_R, CORNICE_BOX_AZIMUTH, D.Z_INNER_CORNICE_TOP)
