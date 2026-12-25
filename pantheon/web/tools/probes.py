# /// script
# requires-python = "==3.11.*"
# dependencies = ["numpy", "scipy", "open3d"]
# ///
"""Place irradiance probes on regular grids, drop those inside walls.

uv run tools/probes.py <out folder> <building.glb> <landscape.glb>     three.js axes, metres
"""

import json
import sys
from pathlib import Path

import numpy as np
import open3d as o3d

sys.path.insert(0, str(Path(__file__).parent))
sys.path.append(str(Path(__file__).resolve().parents[2] / "scripts"))
import dims as D
from glb import Glb, world_soup

VOLUMES = [
    dict(name="interior", low=(-27.3, 0.15, -27.3), spacing=1.3, dims=(43, 35, 45)),
    dict(name="portico", low=(-20.0, -0.3, 21.2), spacing=1.25, dims=(33, 23, 27)),
    dict(name="shell", low=(-39.0, -0.3, -42.0), spacing=2.6, dims=(31, 20, 39)),
    dict(name="piazza", low=(-60.0, -0.3, -64.0), spacing=4.0, dims=(31, 8, 49)),
]
RAYS = 96


def grid_points(volume):
    axes = [volume["low"][k] + np.arange(volume["dims"][k]) * volume["spacing"] for k in range(3)]
    z, y, x = np.meshgrid(axes[2], axes[1], axes[0], indexing="ij")
    return np.stack([x, y, z], -1).reshape(-1, 3).astype(np.float32)


def sphere_directions(count):
    k = np.arange(count) + 0.5
    y, phi = 1 - 2 * k / count, np.pi * (1 + 5**0.5) * k
    r = np.sqrt(1 - y * y)
    return np.stack([r * np.cos(phi), y, r * np.sin(phi)], 1).astype(np.float32)


def outside_solid(scene, points):
    directions = sphere_directions(RAYS)
    rays = np.concatenate([np.repeat(points[:, None], RAYS, 1), np.repeat(directions[None], len(points), 0)], -1)
    hits = scene.cast_rays(o3d.core.Tensor(rays))
    facing = (hits["primitive_normals"].numpy() * directions[None]).sum(-1)
    distance = hits["t_hit"].numpy()
    behind = (facing > 0) & np.isfinite(distance)
    return (behind.mean(1) < 0.18) & (distance.min(1) > 0.06)


def in_rotunda(p):
    radius = np.hypot(p[:, 0], p[:, 2])
    passage = (np.abs(p[:, 0]) < D.ENTRANCE_HALF_WIDTH + 0.2) & (p[:, 2] > 18) & (p[:, 2] < 0.9 - D.DOOR_WALL_Y[0]) & (p[:, 1] < D.Z_ENTRANCE_ARCH_SPRINGING + D.ENTRANCE_HALF_WIDTH)
    return ((radius < D.APSE_CENTRE_R + D.APSE_R + 0.27) & (p[:, 1] < D.Z_OCULUS_RIM - 0.15)) | passage


def owned(name, points):
    inside = in_rotunda(points)
    if name == "interior":
        return inside
    return ~(inside & (points[:, 2] < 26.8))


def main():
    out, *models = map(Path, sys.argv[1:])
    out.mkdir(parents=True, exist_ok=True)
    soup = np.concatenate([world_soup(Glb(path)) for path in models])
    scene = o3d.t.geometry.RaycastingScene()
    scene.add_triangles(o3d.core.Tensor(soup.reshape(-1, 3)), o3d.core.Tensor(np.arange(len(soup) * 3, dtype=np.uint32).reshape(-1, 3)))

    masks, positions = [], []
    for volume in VOLUMES:
        points = grid_points(volume)
        valid = owned(volume["name"], points)
        valid[valid] = outside_solid(scene, points[valid])
        valid &= points[:, 1] > -0.44
        print(volume["name"], volume["dims"], len(points), "valid", int(valid.sum()), flush=True)
        masks.append(valid)
        positions.append(points[valid])
    np.savez_compressed(out / "probes.npz", positions=np.concatenate(positions), mask=np.concatenate(masks), volumes=json.dumps(VOLUMES))


main()
