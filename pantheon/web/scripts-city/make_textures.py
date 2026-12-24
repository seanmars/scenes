# /// script
# requires-python = ">=3.11"
# dependencies = ["numpy", "pillow", "scipy"]
# ///
"""Tileable albedo, normal and roughness maps for the city materials. uv run scripts-city/make_textures.py [name ...]"""

import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage

OUT = Path(__file__).resolve().parents[1] / "assets" / "city"
N = 1024
AXIS = np.arange(N) / N
X, Y = np.meshgrid(AXIS, AXIS)


def spectral(seed, beta, stretch=(1.0, 1.0), low=1.0, high=1e9):
    rng = np.random.default_rng(seed)
    fy, fx = np.meshgrid(np.fft.fftfreq(N) * N, np.fft.fftfreq(N) * N, indexing="ij")
    radius = np.hypot(fx * stretch[0], fy * stretch[1])
    band = (radius >= low) & (radius <= high)
    spectrum = np.fft.fft2(rng.standard_normal((N, N))) * np.where(band, np.maximum(radius, 1e-3) ** -beta, 0)
    field = np.fft.ifft2(spectrum).real
    return field / field.std()


def blur(field, sigma):
    return ndimage.gaussian_filter(field, sigma, mode="wrap")


def smoothstep(low, high, value):
    t = np.clip((value - low) / (high - low), 0, 1)
    return t * t * (3 - 2 * t)


def mix(a, b, weight):
    return a + (b - a) * weight[..., None]


def rgb(*channels):
    return np.broadcast_to(np.array(channels, float) / 255.0, (N, N, 3)).copy()


def normal_map(height_m, size_m):
    pixel = size_m / N
    dx = ndimage.sobel(height_m, axis=1, mode="wrap") / (8 * pixel)
    dy = ndimage.sobel(height_m, axis=0, mode="wrap") / (8 * pixel)
    normal = np.stack([-dx, dy, np.ones_like(dx)], axis=2)
    return normal / np.linalg.norm(normal, axis=2, keepdims=True) * 0.5 + 0.5


def save(name, kind, array, quality):
    (OUT / "textures").mkdir(parents=True, exist_ok=True)
    data = (np.clip(array, 0, 1) * 255 + 0.5).astype(np.uint8)
    Image.fromarray(data).save(OUT / "textures" / f"{name}_{kind}.jpg", quality=quality, subsampling=0)


def cracks(seed, count, length):
    rng = np.random.default_rng(seed)
    mask = np.zeros((N, N))
    for _ in range(count):
        x, y = rng.uniform(0, N, 2)
        course = heading = rng.uniform(0, 2 * np.pi)
        for _ in range(length):
            heading = 0.86 * (heading - course) + course + rng.normal(0, 0.42)
            course += rng.normal(0, 0.012)
            x, y = x + np.cos(heading), y + np.sin(heading)
            mask[int(y) % N, int(x) % N] = 1
    return blur(mask, 0.8) / 0.25


def stucco():
    slow = spectral(1, 1.7, low=2)
    trowel = spectral(2, 1.3, stretch=(1.0, 2.6), low=8, high=170)
    swirl = ndimage.map_coordinates(trowel, [(Y * N + 22 * spectral(3, 2.2, low=2)) % N, (X * N + 22 * spectral(4, 2.2, low=2)) % N], order=1, mode="wrap")
    grain = spectral(5, 0.35, low=90)
    streak = blur(spectral(6, 1.0, stretch=(1.0, 14.0), low=3, high=260), 1.2)
    crack = np.clip(cracks(7, 5, 260), 0, 1)
    peel = smoothstep(1.55, 1.75, blur(spectral(8, 1.45, low=5), 1.0))
    rim = np.clip(blur(peel, 2.0) - peel, 0, 1)
    tone = 1 + 0.022 * slow + 0.020 * swirl + 0.014 * grain - 0.030 * smoothstep(0.6, 2.2, streak) - 0.11 * crack - 0.08 * rim
    colour = mix(rgb(228, 224, 215), rgb(206, 200, 190), 0.8 * peel) * tone[..., None]
    height = 0.00055 * swirl + 0.00024 * grain - 0.0016 * peel - 0.0007 * crack
    roughness = 0.90 + 0.03 * swirl - 0.05 * smoothstep(0.6, 2.2, streak)
    return colour, height, roughness


def shutter_wood():
    grain = spectral(11, 0.9, stretch=(1.0, 22.0), low=6)
    worn = smoothstep(1.0, 2.0, blur(spectral(12, 1.0, stretch=(1.0, 6.0), low=8), 1.0))
    dust = spectral(13, 1.6, low=2)
    colour = mix(rgb(205, 205, 203), rgb(168, 160, 150), 0.55 * worn) * (1 + 0.035 * grain + 0.03 * dust)[..., None]
    height = 0.00016 * grain - 0.00035 * worn
    return colour, height, 0.55 + 0.05 * grain + 0.22 * worn


def iron_black():
    pits = spectral(21, 0.7, low=30)
    rust = smoothstep(1.9, 2.9, spectral(22, 1.3, low=9))
    colour = mix(rgb(150, 150, 150), rgb(140, 124, 112), 0.6 * rust) * (1 + 0.04 * pits)[..., None]
    return colour, 0.00018 * pits + 0.0002 * rust, 0.46 + 0.05 * pits + 0.25 * rust


def canvas_cream():
    threads = 128
    warp, weft = np.sin(2 * np.pi * threads * X), np.sin(2 * np.pi * threads * Y)
    checker = np.sign(np.sin(np.pi * threads * X) * np.sin(np.pi * threads * Y))
    weave = np.where(checker > 0, np.abs(warp), np.abs(weft))
    folds = spectral(31, 2.0, stretch=(1.6, 1.0), low=1, high=16)
    dirt = smoothstep(0.4, 2.4, spectral(32, 1.6, low=2))
    colour = mix(rgb(238, 228, 204), rgb(222, 210, 184), 0.4 * dirt) * (0.95 + 0.05 * weave + 0.012 * folds)[..., None]
    return colour, 0.00010 * weave + 0.0009 * folds, 0.88 + 0.03 * weave


def window_glass():
    wave = spectral(41, 2.3, stretch=(1.4, 1.0), low=2, high=40)
    dust = smoothstep(0.3, 2.6, spectral(42, 1.2, low=3))
    colour = mix(rgb(38, 44, 48), rgb(74, 74, 70), 0.55 * dust)
    return colour, 0.0009 * wave, 0.045 + 0.13 * dust


def shop_glass():
    wave = spectral(43, 2.6, low=1, high=20)
    smear = smoothstep(0.6, 2.8, spectral(44, 1.3, stretch=(1.0, 3.0), low=4))
    colour = mix(rgb(34, 36, 38), rgb(58, 57, 54), 0.4 * smear)
    return colour, 0.0004 * wave, 0.035 + 0.10 * smear


def water():
    ripple = spectral(51, 1.7, low=5, high=130)
    cross = spectral(52, 1.5, stretch=(1.0, 1.7), low=9, high=160)
    colour = rgb(46, 66, 64) * (1 + 0.05 * ripple)[..., None]
    return colour, 0.0011 * ripple + 0.0007 * cross, np.full((N, N), 0.05)


def lamp_glow():
    frost = spectral(61, 0.8, low=10)
    return rgb(250, 238, 214) * (1 + 0.015 * frost)[..., None], 0.00006 * frost, np.full((N, N), 0.35)


def scatter_leaves(seed, count, length_px, width_px):
    rng = np.random.default_rng(seed)
    height, tone = np.zeros((N, N)), np.full((N, N), 0.30)
    reach = int(length_px * 0.62) + 2
    gy, gx = np.mgrid[-reach:reach + 1, -reach:reach + 1]
    for index in range(count):
        cx, cy, angle = rng.integers(0, N), rng.integers(0, N), rng.uniform(0, 2 * np.pi)
        scale = rng.uniform(0.7, 1.15)
        along = (gx * np.cos(angle) + gy * np.sin(angle)) / (length_px * scale / 2)
        across = (-gx * np.sin(angle) + gy * np.cos(angle)) / (width_px * scale / 2)
        half = np.clip(1 - along**2, 0, 1) * (1 - 0.35 * along)
        inside = np.abs(across) < half
        rows, cols = (cy + gy) % N, (cx + gx) % N
        level = index / count
        vein = 1 - 0.30 * np.exp(-(across / 0.10) ** 2)
        lit = (0.45 + 0.55 * level) * rng.uniform(0.75, 1.15)
        tone[rows[inside], cols[inside]] = (lit * vein)[inside]
        height[rows[inside], cols[inside]] = (level + 0.10 * across)[inside]
    return height, tone


def foliage():
    height, tone = scatter_leaves(71, 5200, 62, 26)
    hue = spectral(72, 1.5, low=2)
    colour = mix(rgb(112, 138, 74), rgb(150, 150, 84), np.clip(0.35 + 0.22 * hue, 0, 1)) * tone[..., None]
    return colour, 0.014 * blur(height, 0.9), 0.62 + 0.18 * (1 - tone)


BAYS = 4
WINDOW = dict(u=(0.33, 0.67), v=(0.26, 0.80))


def bay_box(u, v, u0, u1, v0, v1, soft=0.006):
    return smoothstep(u0 - soft, u0 + soft, u) * smoothstep(u1 + soft, u1 - soft, u) * smoothstep(v0 - soft, v0 + soft, v) * smoothstep(v1 + soft, v1 - soft, v)


def city_far():
    rng = np.random.default_rng(81)
    up = 1 - Y
    column, row = np.minimum((X * BAYS).astype(int), 3), np.minimum((up * BAYS).astype(int), 3)
    u, v = X * BAYS - column, up * BAYS - row
    (u0, u1), (v0, v1) = WINDOW["u"], WINDOW["v"]
    grid = lambda values: np.asarray(values)[row, column]
    closed = grid(rng.random((4, 4)) < 0.22)
    shutters = grid(rng.random((4, 4)) < 0.80)
    louvre = 0.86 + 0.14 * np.sign(np.sin(2 * np.pi * v * 34))
    frame = bay_box(u, v, u0 - 0.055, u1 + 0.055, v0 - 0.05, v1 + 0.06)
    sill = bay_box(u, v, u0 - 0.085, u1 + 0.085, v0 - 0.075, v0 - 0.035)
    head = bay_box(u, v, u0 - 0.085, u1 + 0.085, v1 + 0.05, v1 + 0.085)
    glass = bay_box(u, v, u0, u1, v0, v1)
    bars = np.clip(bay_box(u, v, 0.49, 0.51, v0, v1) + bay_box(u, v, u0, u1, 0.60, 0.617), 0, 1) * glass
    left = bay_box(u, v, u0 - 0.20, u0 - 0.035, v0, v1)
    right = bay_box(u, v, u1 + 0.035, u1 + 0.20, v0, v1)
    leaves = np.clip(left + right, 0, 1) * shutters * ~closed
    course = bay_box(X * 0 + 0.5, v, 0, 1, 0.015, 0.05)
    drip = smoothstep(v0 - 0.07, v0 - 0.30, v) * 0 + bay_box(u, v, u0 - 0.06, u1 + 0.06, 0.03, v0 - 0.08, 0.05)
    stain = 0.5 + 0.5 * np.clip(spectral(82, 1.0, stretch=(1.0, 9.0), low=4) * 0.5, -1, 1)
    wall = rgb(222, 217, 207) * (1 + 0.025 * spectral(83, 1.5, low=3) - 0.13 * drip * stain)[..., None]
    colour = mix(wall, rgb(236, 230, 216), np.clip(0.85 * course + frame + sill + head, 0, 1))
    under = bay_box(u, v, u0 - 0.08, u1 + 0.08, v0 - 0.10, v0 - 0.075) + bay_box(u, v, u0 - 0.08, u1 + 0.08, v1 + 0.025, v1 + 0.05)
    colour = colour * (1 - 0.35 * np.clip(under, 0, 1))[..., None]
    reveal = glass * (1 - bay_box(u, v, u0 + 0.02, u1 - 0.004, v0 + 0.004, v1 - 0.035))
    pane = mix(rgb(40, 46, 52), rgb(16, 18, 20), reveal)
    colour = mix(colour, pane, glass)
    colour = mix(colour, rgb(150, 140, 126), bars)
    wood = rgb(74, 82, 66) * louvre[..., None]
    colour = mix(colour, wood, leaves)
    shut = glass * closed
    colour = mix(colour, wood, shut)
    opening = glass * ~closed * (1 - bars) * (1 - reveal)
    height = 0.05 * (np.clip(frame + sill + head, 0, 1.4) + 0.6 * course + 0.7 * leaves) - 0.10 * glass
    roughness = 0.92 - 0.82 * opening
    save("city_far", "window", opening, 90)
    return colour, blur(height, 1.5), roughness


MATERIALS = {
    "stucco": (stucco, 3.0, "Light neutral plaster. COLOR_0 carries the house colour and the stains. Also hills, distant ground and terrace floors."),
    "shutter_wood": (shutter_wood, 1.0, "Painted wood, neutral. COLOR_0 carries the paint colour. Also used for tree trunks."),
    "window_glass": (window_glass, 1.6, "Opaque pane, nothing is modelled behind it. COLOR_0.r = random value of the window, COLOR_0.g = random value of the pane."),
    "shop_glass": (shop_glass, 3.0, "Opaque shop window, nothing is modelled behind it. COLOR_0.r = random value of the shop."),
    "water": (water, 1.2, "Fountain water. Flat surfaces, normal +Z in Blender."),
    "lamp_glow": (lamp_glow, 0.5, "Lantern glass, emissive at night. Positions in city.json lamps."),
    "foliage": (foliage, 1.0, "Leaves and hedges, neutral mid green. COLOR_0 tints. Leaves are single quads: render double-sided."),
    "canvas_cream": (canvas_cream, 0.5, "Umbrellas, awnings, table cloths, flags, blossoms. Both sides are modelled: render front side only. Thin cloth lets some light through."),
    "iron_black": (iron_black, 0.8, "Painted metal, neutral grey. COLOR_0 makes it black, green or bronze."),
    "city_far": (city_far, 12.8, "Facades of the distant blocks, 4 x 4 window bays per tile. city_far_window.jpg is the mask of the panes: use it as emissive mask at night. COLOR_0 = wall colour."),
}


def main():
    wanted = set(sys.argv[1:]) or set(MATERIALS)
    for name in MATERIALS:
        if name not in wanted:
            continue
        colour, height, roughness = MATERIALS[name][0]()
        save(name, "albedo", colour, 90)
        save(name, "normal", normal_map(height, MATERIALS[name][1]), 92)
        save(name, "roughness", roughness, 85)
        print(name)
    table = {name: dict(size_m=size, metallic=0.0, note=note) for name, (_, size, note) in MATERIALS.items()}
    (OUT / "materials.json").write_text(json.dumps(table, indent=2), encoding="utf-8")


main()
