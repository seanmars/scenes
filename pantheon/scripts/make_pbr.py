# /// script
# requires-python = ">=3.11"
# dependencies = ["numpy", "pillow", "scipy"]
# ///
"""Turn textures/raw (codex image_gen output) into seamless albedo, normal and roughness maps in textures/pbr.

uv run scripts/make_pbr.py [name ...]
"""

import json
import os
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage

TEXTURES = Path(__file__).resolve().parents[1] / "textures"
RAW, PBR = TEXTURES / "raw", TEXTURES / "pbr"
LUMA = np.array([0.299, 0.587, 0.114], np.float32)

# relief: metres between black and white of the height map. grade: saturation, brightness, RGB tint. calm: 0..1, fades bright and dark patches.
SETTINGS = {
    "brick_roman": dict(relief=0.012, rough=(0.82, 0.97), grade=(0.66, 0.74, (1.04, 0.985, 0.87))),
    "roof_tile": dict(relief=0.070, rough=(0.80, 0.95), grade=(0.62, 0.78, (1.00, 0.97, 0.93))),
    "cobble_sampietrini": dict(relief=0.018, rough=(0.55, 0.92), grade=(0.9, 1.02, (1.10, 1.00, 0.88))),
    "paving_portico": dict(relief=0.006, rough=(0.38, 0.75), grade=(0.95, 0.95, (1, 1, 1))),
    "dome_concrete": dict(relief=0.005, rough=(0.80, 0.95), grade=(0.70, 0.975, (0.985, 1.0, 1.015)), calm=0.72),
    "granite_grey": dict(relief=0.0004, rough=(0.42, 0.62), grade=(0.8, 0.70, (1.07, 1.00, 0.92))),
    "granite_pink": dict(relief=0.0004, rough=(0.42, 0.62), grade=(0.66, 0.68, (1.04, 0.98, 0.92))),
    "porphyry_red": dict(relief=0.0001, rough=(0.16, 0.30), grade=(0.90, 1.08, (1.04, 1.00, 0.94))),
    "marble_green": dict(relief=0.0001, rough=(0.14, 0.28), grade=(0.70, 1.05, (1, 1, 1))),
    "bronze_patina": dict(relief=0.0012, rough=(0.36, 0.68), grade=(0.65, 1.15, (1.08, 1.00, 0.90)), metallic=True),
    "wood_beam": dict(relief=0.010, rough=(0.76, 0.95), grade=(0.95, 1.0, (1, 1, 1))),
    "marble_weathered": dict(relief=0.004, rough=(0.62, 0.88), grade=(0.90, 0.80, (1.02, 0.985, 0.93))),
    "marble_white": dict(relief=0.0001, rough=(0.26, 0.42), grade=(1.0, 0.95, (1.00, 0.985, 0.955))),
    "marble_giallo": dict(relief=0.0001, rough=(0.16, 0.30), grade=(0.44, 0.96, (1.02, 0.985, 0.95))),
    "lead_sheet": dict(relief=0.014, rough=(0.50, 0.80), grade=(0.95, 1.08, (1.05, 1.00, 0.92))),
    "mosaic_apse": dict(relief=0.003, rough=(0.22, 0.48), grade=(0.85, 0.85, (1, 1, 1))),
    "relief_garland": dict(relief=0.045, rough=(0.70, 0.90), grade=(0.90, 0.80, (1.03, 0.985, 0.92))),
    "ornament_cornice": dict(relief=0.030, rough=(0.50, 0.78), grade=(0.95, 0.94, (1, 1, 1))),
    "panel_attic": dict(relief=0.0, rough=(0.18, 0.34), grade=(0.48, 0.98, (1.02, 0.985, 0.95))),
}


def load(path, mode):
    return np.asarray(Image.open(path).convert(mode), dtype=np.float32) / 255.0


def save(array, name, kind, quality=92):
    image = Image.fromarray((np.clip(array, 0, 1) * 255 + 0.5).astype(np.uint8))
    target = PBR / f"{name}_{kind}.jpg"
    temporary = target.with_suffix(".tmp")
    image.save(temporary, "JPEG", quality=quality, subsampling=0)
    os.replace(temporary, target)


def seam_error(guide):
    inner = np.abs(np.diff(guide, axis=1)).mean()
    return float(np.abs(guide[:, 0] - guide[:, -1]).mean() / (inner + 1e-6))


def best_overlap(guide, low=24, high=220):
    width = guide.shape[1]
    scores = [np.mean((guide[:, width - b:] - guide[:, :b]) ** 2) for b in range(low, min(high, width // 3))]
    return low + int(np.argmin(scores))


def close_seam(layers, guide):
    """Overlap the two ends by the shift that matches best, then cross-fade the central part of the overlap."""
    overlap = best_overlap(guide)
    fade = min(overlap, 48)
    start = (overlap - fade) // 2
    weight = np.clip((np.arange(overlap) - start + 0.5) / fade, 0, 1).astype(np.float32)
    weight = weight * weight * (3 - 2 * weight)
    result = []
    for layer in layers:
        w = weight.reshape(1, -1, *([1] * (layer.ndim - 2)))
        head = layer[:, -overlap:] * (1 - w) + layer[:, :overlap] * w
        result.append(np.concatenate([head, layer[:, overlap:-overlap]], axis=1))
    return result


def transpose(layers):
    return [np.swapaxes(layer, 0, 1) for layer in layers]


def make_seamless(albedo, height, layout):
    layers = [albedo, height]
    report = []
    for axis in {"tile": (1, 0), "strip": (1,), "panel": ()}[layout]:
        if axis == 0:
            layers = transpose(layers)
        guide = ndimage.gaussian_filter(layers[0].mean(axis=2) + layers[1], 1.0)
        before = seam_error(guide)
        if before > 1.35:
            layers = [np.ascontiguousarray(layer) for layer in close_seam(layers, guide)]
        after = seam_error(ndimage.gaussian_filter(layers[0].mean(axis=2) + layers[1], 1.0, mode="wrap"))
        report.append(f"{before:.1f}->{after:.1f}")
        if axis == 0:
            layers = transpose(layers)
    return layers[0], layers[1], report


def flatten_tone(albedo, layout):
    """Remove the slow brightness drift that makes repeats visible."""
    if layout != "tile":
        return albedo
    luma = albedo.mean(axis=2)
    slow = ndimage.gaussian_filter(luma, min(luma.shape) / 6, mode="wrap")
    return albedo * (luma.mean() / slow)[..., None] ** 0.7


def calm_patches(albedo, strength):
    """Even out patches and stains between a few pixels and a tenth of the tile; the fine grain stays."""
    near = ndimage.gaussian_filter(albedo, (2, 2, 0), mode="wrap")
    around = ndimage.gaussian_filter(albedo, (110, 110, 0), mode="wrap")
    return albedo * (around / near) ** strength


def grade(albedo, saturation, brightness, tint):
    luma = (albedo @ LUMA)[..., None]
    return np.clip((luma + (albedo - luma) * saturation) * brightness * np.array(tint, np.float32), 0, 1)


def normal_map(height, relief, metres_wide):
    pixel = metres_wide / height.shape[1]
    smooth = ndimage.gaussian_filter(height, 0.8, mode="wrap") * relief
    dx = ndimage.sobel(smooth, axis=1, mode="wrap") / (8 * pixel)
    dy = ndimage.sobel(smooth, axis=0, mode="wrap") / (8 * pixel)
    normal = np.stack([-dx, dy, np.ones_like(dx)], axis=2)
    return normal / np.linalg.norm(normal, axis=2, keepdims=True) * 0.5 + 0.5


def process(entry):
    name, settings = entry["name"], SETTINGS[entry["name"]]
    albedo = load(RAW / f"{name}_albedo.png", "RGB")
    height_path = RAW / f"{name}_height.png"
    has_height = height_path.exists()
    if has_height:
        height = np.asarray(Image.open(height_path).convert("L").resize(albedo.shape[1::-1], Image.LANCZOS), np.float32) / 255.0
    else:
        height = albedo.mean(axis=2)
    albedo, height, report = make_seamless(albedo, height, entry["layout"])
    albedo = flatten_tone(albedo, entry["layout"])
    if "calm" in settings:
        albedo = calm_patches(albedo, settings["calm"])
    albedo = grade(albedo, *settings["grade"])
    if has_height and settings["relief"] >= 0.01:
        cavity = np.clip((height - ndimage.gaussian_filter(height, 9, mode="wrap")) * 1.2 + 1.0, 0.6, 1.08)
        albedo = np.clip(albedo * cavity[..., None], 0, 1)
    luma = albedo.mean(axis=2)
    low, high = np.percentile(luma, [3, 97])
    dark = 1 - np.clip((luma - low) / (high - low + 1e-6), 0, 1)
    rough_low, rough_high = settings["rough"]
    save(albedo, name, "albedo")
    save(normal_map(height, settings["relief"], entry["size_m"]), name, "normal", 94)
    save(rough_low + (rough_high - rough_low) * dark, name, "roughness", 88)
    return f"{name:22} {albedo.shape[1]}x{albedo.shape[0]} seam {' '.join(report)}"


def main():
    PBR.mkdir(exist_ok=True)
    wanted = set(sys.argv[1:])
    entries = [e for e in json.loads((TEXTURES / "prompts.json").read_text("utf-8")) if not wanted or e["name"] in wanted]
    ready = [e for e in entries if (RAW / f"{e['name']}_albedo.png").exists() and (not e["height"] or (RAW / f"{e['name']}_height.png").exists())]
    with ProcessPoolExecutor(max_workers=4) as pool:
        for line in pool.map(process, ready):
            print(line, flush=True)
    print("waiting for:", sorted(e["name"] for e in entries if e not in ready))


if __name__ == "__main__":
    main()
