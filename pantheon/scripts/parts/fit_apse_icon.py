"""Icon of the Virgin on the apse wall: breccia frame, pale splayed reveal, gilt frame and the embossed silver cover."""

import math

import bpy
import numpy as np

import kit
from parts.fit_apse_kit import put
from parts.fit_kit import block, finish, rail, rectangle

PICTURE = "art_icon_madonna"
BRECCIA, REVEAL, GILDING = "marble_breccia_dark", "marble_giallo_pale", "gilt_wood"
CENTRE_Z = 7.15
REVEAL_PATCH = (1.129, 0.267)
FRONT_Y, BACK_Y, WALL_Y = 26.025, 26.215, 26.330
OUTER, OPENING, BACK = (0.825, 1.010), (0.550, 0.735), (0.362, 0.547)
GILT_HALF, COVER_HALF = (0.345, 0.523), (0.224, 0.4225)
COVER_Y = BACK_Y - 0.030
HOLE_DEPTH, EMBOSS, CROWN_LIFT = 0.012, 0.0045, 0.006
COLUMNS, ROWS = 60, 114


def around(half):
    return rectangle(-half[0], half[0], CENTRE_Z - half[1], CENTRE_Z + half[1])


def stone_frame(mb, half, profile, mat, scale=1.0, origin=(0.0, 0.0)):
    """Mitred stone border with flat texture coordinates, so that the pieces of the breccia keep their shape.

    scale and origin (metres on the texture) choose the patch of stone."""
    rows, us, vs = [], [], []
    for out, inset in profile:
        loop = around((half[0] - inset, half[1] - inset))
        loop.append(loop[0])
        rows.append([(x, FRONT_Y - out, z) for x, z in loop])
        us.append([origin[0] + scale * (x + out) for x, _ in loop])
        vs.append([origin[1] + scale * (z - CENTRE_Z + out) for _, z in loop])
    mb.grid(rows, np.array(us), np.array(vs), mat)


def frames():
    mb = kit.MeshBuilder("Fit_Icon_Frame")
    breccia = [(FRONT_Y - WALL_Y, 0.0), (0.0, 0.0), (0.005, 0.004), (0.005, 0.034), (-0.001, 0.038), (-0.005, 0.044), (-0.066, 0.226), (-0.058, 0.230), (-0.056, 0.234), (-0.056, 0.268), (-0.062, 0.275)]
    stone_frame(mb, OUTER, breccia, BRECCIA)
    reveal = [(-0.062, 0.0), (FRONT_Y - BACK_Y + 0.004, OPENING[0] - BACK[0]), (FRONT_Y - BACK_Y - 0.040, OPENING[0] - BACK[0])]
    stone_frame(mb, OPENING, reveal, REVEAL, 0.28, REVEAL_PATCH)
    x, z = BACK[0] + 0.01, BACK[1] + 0.01
    mb.polygon([(px, BACK_Y + 0.030, pz) for px, pz in rectangle(-x, x, CENTRE_Z - z, CENTRE_Z + z)], "void_dark")
    gilt_frame(mb)
    return finish(mb, 34)


def gilt_frame(mb):
    """Four parallel mouldings that step down toward the cover, with the edge of the wooden case behind."""
    profile = [(-0.026, 0.0), (0.046, 0.0), (0.052, 0.003), (0.054, 0.008)]
    for start, depth in ((0.012, 0.052), (0.040, 0.044), (0.066, 0.036), (0.090, 0.028)):
        profile += [(depth, start)]
        profile += [(depth + 0.0065 * math.sin(a), start + 0.011 - 0.010 * math.cos(a)) for a in np.linspace(0.3, math.pi - 0.3, 6)]
        profile += [(depth - 0.002, start + 0.022)]
    profile += [(0.022, 0.114), (0.020, 0.121), (0.002, 0.123)]
    rail(mb, around(GILT_HALF), profile, GILDING, BACK_Y)
    for z in (-0.32, 0.30):
        for x in (-GILT_HALF[0] + 0.074, GILT_HALF[0] - 0.074):
            block(mb, x - 0.003, x + 0.003, BACK_Y - 0.049, BACK_Y - 0.040, CENTRE_Z + z - 0.003, CENTRE_Z + z + 0.003, "bronze_dark", 0.001)


def ellipse(u, v, cu, cv, a, b, turn):
    """Signed level of a turned ellipse in picture pixels: below 1 inside."""
    t = math.radians(turn)
    x, y = u - cu, v - cv
    return np.hypot((x * math.cos(t) - y * math.sin(t)) / a, (x * math.sin(t) + y * math.cos(t)) / b)


def openings(u, v):
    """1 inside the holes of the cover, 0 on the silver. u, v: pixels of the 1140 x 2250 picture, v downward."""
    taper_a = 1 - 0.30 * np.clip((v - 620) / 380, 0, 1)
    taper_b = 1 - 0.42 * np.clip((v - 800) / 260, 0, 1)
    levels = [
        np.maximum(np.abs(u - 552) / (184 * taper_a), np.where(v < 560, np.hypot((u - 545) / 184, (v - 560) / 196), np.abs(v - 680) / 320)),
        np.maximum(np.abs(u - 898) / (138 * taper_b), np.where(v < 790, np.hypot((u - 898) / 138, (v - 790) / 118), np.abs(v - 850) / 210)),
        ellipse(u, v, 838, 1425, 112, 72, 28),
        ellipse(u, v, 562, 1735, 236, 104, 22),
        ellipse(u, v, 757, 2095, 44, 88, -22),
        np.minimum(np.maximum(np.abs(u - 572) / 68, np.abs(v - 1304) / 35), np.maximum(np.abs(u - 575) / 30, np.abs(v - 1310) / 95)),
    ]
    return np.clip((1.04 - np.min(levels, axis=0)) / 0.08, 0, 1)


def crowns(u, v):
    virgin = np.clip(1.15 - np.maximum(np.abs(u - 545) / 270, np.abs(v - 265 - 0.00045 * (u - 545) ** 2) / 115), 0, 0.15) / 0.15
    child = np.clip(1.15 - np.maximum(np.abs(u - 930) / 185, np.abs(v - 600 - 0.0006 * (u - 930) ** 2) / 82), 0, 0.15) / 0.15
    return np.maximum(virgin, child)


def blurred(values, radius):
    for axis in (0, 1):
        window = np.exp(-0.5 * (np.arange(-2 * radius, 2 * radius + 1) / radius) ** 2)
        padded = np.pad(values, [(2 * radius,) * 2 if k == axis else (0, 0) for k in (0, 1)], mode="edge")
        values = np.apply_along_axis(np.convolve, axis, padded, window / window.sum(), "valid")
    return values


def embossing():
    """Relief of the leaf work estimated from the light and shade of the photograph, one value per grid point, rows upward."""
    image = bpy.data.images.load(str(kit.PBR_DIR / f"{PICTURE}_albedo.jpg"), check_existing=True)
    width, height = image.size
    pixels = np.empty(width * height * 4, dtype=np.float32)
    image.pixels.foreach_get(pixels)
    light = pixels.reshape(height, width, 4)[:, :, :3].mean(axis=2)
    rows = np.linspace(0, height - 1, 2 * ROWS + 1).round().astype(int)
    columns = np.linspace(0, width - 1, 2 * COLUMNS + 1).round().astype(int)
    fine = blurred(light, max(width // 300, 1))[np.ix_(rows, columns)]
    detail = blurred(fine, 1) - blurred(fine, 10)
    return np.clip(detail / (2.2 * detail.std()), -1, 1)[::2, ::2]


def cover():
    mb = kit.MeshBuilder("Fit_Icon_Cover")
    s, t = np.linspace(0, 1, COLUMNS + 1), np.linspace(0, 1, ROWS + 1)
    u, v = np.meshgrid(1140 * s, 2250 * (1 - t))
    hole = openings(u, v)
    lift = (EMBOSS * embossing() + CROWN_LIFT * crowns(u, v)) * (1 - hole) - HOLE_DEPTH * hole
    edge = np.clip(np.minimum(np.minimum(s, 1 - s)[None, :] / 0.03, np.minimum(t, 1 - t)[:, None] / 0.016), 0, 1)
    lift = lift * edge
    x = np.broadcast_to((2 * s - 1) * COVER_HALF[0], lift.shape)
    z = np.broadcast_to(CENTRE_Z + ((2 * t - 1) * COVER_HALF[1])[:, None], lift.shape)
    mb.grid(np.stack([x, COVER_Y - lift, z], axis=-1), s, t, PICTURE)
    return finish(mb, 60)


def build():
    put(frames())
    put(cover())
