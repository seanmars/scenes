# /// script
# requires-python = "==3.11.*"
# dependencies = ["numpy", "scipy"]
# ///
"""Compress baked light transport: SVD over all sun directions, separate blocks for sky lobes and lamps.

uv run tools/pack-light.py <gi folder> <out prefix> [rank]
"""

import json
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
from scipy import ndimage

folder, out = Path(sys.argv[1]), sys.argv[2]
rank = int(sys.argv[3]) if len(sys.argv) > 3 else 16

archive = np.load(folder / "probes.npz")
mask, volumes = archive["mask"], json.loads(str(archive["volumes"]))
valid_count = int(mask.sum())
files = sorted(p for p in (folder / "bake").glob("*.npy") if p.stem != "sun_cal")
names = [p.stem for p in files]

offsets_grid, offsets_valid = [0], [0]
for volume in volumes:
    size = int(np.prod(volume["dims"]))
    offsets_grid.append(offsets_grid[-1] + size)
    offsets_valid.append(offsets_valid[-1] + int(mask[offsets_grid[-2]:offsets_grid[-1]].sum()))


REACH = {"shell": 4}


def virtual_ring(valid, reach):
    """Cells without a probe that have a valid one within reach steps."""
    near = ndimage.binary_dilation(valid, np.ones((3, 3, 3)), iterations=reach) & ~valid
    return np.argwhere(near)


def neighbour_plan(valid, cells, reach):
    shape = np.array(valid.shape)
    index_of = np.full(valid.shape, -1, np.int64)
    index_of[valid] = np.arange(valid.sum())
    steps = np.stack(np.meshgrid(*[np.arange(-reach, reach + 1)] * 3, indexing="ij"), -1).reshape(-1, 3)
    steps = steps[np.any(steps != 0, axis=1)]
    weight = 1.0 / (steps**2).sum(1) ** 2
    target = cells[:, None] + steps[None]
    ok = np.all((target >= 0) & (target < shape), axis=2)
    clipped = np.clip(target, 0, shape - 1)
    source = index_of[clipped[..., 0], clipped[..., 1], clipped[..., 2]]
    ok &= source >= 0
    weights = np.where(ok, weight, 0).astype(np.float32)
    return np.where(ok, source, 0), weights / weights.sum(1, keepdims=True)


def smooth(values, valid, sigma):
    grid = np.zeros((*valid.shape, values.shape[1]), np.float32)
    grid[valid] = values
    amount = ndimage.gaussian_filter(valid.astype(np.float32), sigma, mode="constant")
    for channel in range(values.shape[1]):
        grid[..., channel] = ndimage.gaussian_filter(grid[..., channel], sigma, mode="constant")
    return (grid / np.maximum(amount, 1e-4)[..., None])[valid]


plans, cell_index, total = [], np.full(len(mask), 0xFFFFFFFF, np.uint32), 0
for k, volume in enumerate(volumes):
    x, y, z = volume["dims"]
    valid = mask[offsets_grid[k]:offsets_grid[k + 1]].reshape(z, y, x)
    reach = REACH.get(volume["name"], 2)
    cells = virtual_ring(valid, reach)
    plans.append((valid, *neighbour_plan(valid, cells, reach)))
    flat = np.full(valid.shape, 0xFFFFFFFF, np.uint32)
    flat[valid] = total + np.arange(valid.sum())
    flat[tuple(cells.T)] = total + valid.sum() + np.arange(len(cells))
    cell_index[offsets_grid[k]:offsets_grid[k + 1]] = flat.ravel()
    volume["cells"] = int(valid.sum() + len(cells))
    total += volume["cells"]

print(f"{len(names)} conditions, {valid_count} probes, {total} with virtual cells", flush=True)


# Share of values below which a lamp set keeps its brightness. The icon lamps reach only a few probes.
SOFT_LIMIT = {"lamp_icon": 0.9999}


def spread(path):
    """Probe values plus interpolated virtual cells: (cells, 6 faces, rgb)."""
    values = np.load(path).reshape(valid_count, 18)
    if path.stem.startswith("lamp"):
        limit = np.quantile(values, SOFT_LIMIT.get(path.stem, 0.998))
        values = limit * np.tanh(values / limit)
    parts = []
    for k, (valid, source, weights) in enumerate(plans):
        own = values[offsets_valid[k]:offsets_valid[k + 1]]
        if k == 0:
            own = smooth(own, valid, 0.55)
        parts += [own, (own[source] * weights[..., None]).sum(1)]
    return np.concatenate(parts).reshape(total, 6, 3)


LUMA = np.array([0.2126, 0.7152, 0.0722], np.float32)


def direct_block(values):
    """Six face luminances (square-root coded), one colour, one 16-bit logarithmic level per cell."""
    light = values @ LUMA
    level = np.maximum(light.max(1), 1e-7)
    faces = np.round(np.sqrt(light / level[:, None]) * 255)
    colour = values.mean(1) / np.maximum(light.mean(1), 1e-9)[:, None]
    tint = np.clip(np.round(colour * 100), 0, 255)
    code = np.clip(np.round((np.log2(level) + 24) / 32 * 65535), 0, 65535).astype(np.uint16)
    return np.concatenate([faces, tint], 1).astype(np.uint8), code


sun_files = [p for p in files if p.stem.startswith("sun")]
direct_files = [p for p in files if not p.stem.startswith("sun")]
with ThreadPoolExecutor(8) as pool:
    suns = np.stack(list(pool.map(spread, sun_files))).reshape(len(sun_files), total, 6, 3)
    blocks = list(pool.map(lambda p: direct_block(spread(p)), direct_files))

tint = np.clip(np.round(suns.mean((0, 2)) / np.maximum(suns.mean((0, 2)) @ LUMA, 1e-9)[:, None] * 100), 0, 255).astype(np.uint8)
suns = suns @ LUMA
scale = np.sqrt((suns**2).mean((0, 2))) + 2e-5
relative = (suns / scale[None, :, None]).reshape(len(sun_files), -1)
gram = relative.astype(np.float64) @ relative.T.astype(np.float64)
energy, vectors = np.linalg.eigh(gram)
order = np.argsort(energy)[::-1][:rank]
rank = len(order)
vectors = vectors[:, order].astype(np.float32)
bases = vectors.T @ relative
error = np.linalg.norm(relative - vectors @ bases) / np.linalg.norm(relative)
limit = np.quantile(np.abs(bases), 0.9995, axis=1)
step = np.maximum(limit / 127, limit[0] / 127 / 8)
quantised = np.clip(np.round(bases / step[:, None]), -127, 127).astype(np.int8)
rebuilt = vectors @ (quantised * step[:, None])
print(f"rank {rank}: error {error:.4f}, after 8-bit {np.linalg.norm(relative - rebuilt) / np.linalg.norm(relative):.4f}", flush=True)

arrays = dict(
    cells=cell_index, scale=scale.astype(np.float32), coefficients=(vectors * step[None]).astype(np.float32), bases=quantised, tint=tint,
    direct=np.stack([b[0] for b in blocks]), levels=np.stack([b[1] for b in blocks]),
)
with open(f"{out}.bin", "wb") as handle:
    views = {}
    for key, array in arrays.items():
        views[key] = [handle.tell(), int(array.nbytes)]
        handle.write(np.ascontiguousarray(array).tobytes())
        handle.write(b"\0" * (-handle.tell() % 4))
meta = dict(volumes=volumes, suns=[p.stem for p in sun_files], direct=[p.stem for p in direct_files], rank=rank, cells=int(total), views=views)
Path(f"{out}.json").write_text(json.dumps(meta), "utf-8")
print(f"{out}.bin {Path(out + '.bin').stat().st_size / 1e6:.1f} MB", flush=True)
