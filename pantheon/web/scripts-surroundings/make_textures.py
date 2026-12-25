# /// script
# requires-python = ">=3.11"
# dependencies = ["numpy", "pillow", "scipy"]
# ///
"""Tileable albedo, normal and roughness maps for the surroundings. uv run scripts-surroundings/make_textures.py [name ...]"""

import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage

OUT = Path(__file__).resolve().parents[1] / "assets" / "surroundings"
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


def painted_wood():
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


def grass():
    """Short meadow seen from above: earth, then blades from the oldest and darkest to the newest."""
    rng = np.random.default_rng(91)
    earth, clump, warm = spectral(92, 1.2, low=6), spectral(93, 1.6, low=3, high=40), spectral(94, 1.5, low=3)
    colour = mix(rgb(96, 84, 58), rgb(120, 108, 74), np.clip(0.5 + 0.25 * earth, 0, 1))
    height, count = np.zeros((N, N)), 130_000
    fresh, dry, dark = np.array([150, 164, 108]) / 255, np.array([204, 192, 146]) / 255, np.array([92, 112, 66]) / 255
    steps = np.linspace(0, 1, 34)
    for index in range(count):
        level = index / count
        x, y, angle = rng.uniform(0, N), rng.uniform(0, N), rng.uniform(0, 2 * np.pi)
        if rng.random() > 0.90 + 0.10 * clump[int(y) % N, int(x) % N]:
            continue
        bend, length = rng.normal(0, 0.9), rng.uniform(16, 32)
        heading = angle + bend * steps
        px, py = x + np.cumsum(np.cos(heading)) * length / 34, y + np.cumsum(np.sin(heading)) * length / 34
        straw = np.clip(0.18 + 0.16 * warm[int(y) % N, int(x) % N] + rng.normal(0, 0.16), 0, 1)
        tone = ((fresh * (1 - straw) + dry * straw) * (1 - rng.uniform(0, 0.38)) + dark * 0.16) * (0.40 + 0.68 * level)
        for side in (0, 1):
            rows, cols = (py + side * np.cos(heading)).astype(int) % N, (px - side * np.sin(heading)).astype(int) % N
            colour[rows, cols] = tone * (0.72 + 0.34 * steps[:, None]) * (1 - 0.16 * side)
            height[rows, cols] = level * 0.7 + 0.3 * steps
    return colour, 0.010 * blur(height, 0.7), 0.90 + 0.05 * earth.clip(-1, 1)


MATERIALS = {
    "painted_wood": (painted_wood, 1.0, "Painted wood, neutral. COLOR_0 carries the paint colour."),
    "water": (water, 1.2, "Fountain and river. Flat surfaces, normal +Z in Blender."),
    "lamp_glow": (lamp_glow, 0.5, "Lantern glass, emissive at night. Positions in piazza.json lamps."),
    "foliage": (foliage, 1.0, "Leaves, neutral mid green. COLOR_0 tints. Leaves are single quads: render double-sided."),
    "canvas_cream": (canvas_cream, 0.5, "Umbrellas and table cloths. Both sides are modelled: render front side only."),
    "iron_black": (iron_black, 0.8, "Painted metal, neutral grey. COLOR_0 makes it black, green or bronze."),
    "grass": (grass, 3.0, "Meadow from above. COLOR_0 tints lawn, straw and woods."),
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
