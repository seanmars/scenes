# /// script
# requires-python = "==3.11.*"
# dependencies = ["numpy", "open3d"]
# ///
"""Distance field that keeps the visitor's camera out of walls, columns and the fountain.

uv run tools/collision.py <building.glb> <city.glb | antiquity.glb> <out prefix>     three.js axes, metres
"""

import json
import re
import sys
from pathlib import Path

import numpy as np
import open3d as o3d

sys.path.insert(0, str(Path(__file__).parent))
from glb import Glb, transform, world_soup

LOW, SPACING, DIMS, REACH = (-60.0, -0.45, -62.0), 0.5, (240, 96, 372), 2.55
SOLID = {"city": re.compile(r"^(Houses|Blocks_|Fountain|Obelisk|Minerva|lamp_post|Landmarks)"), "antiquity": re.compile(r"")}


def solids(path):
    glb = Glb(path)
    for name, mesh, matrix in glb.instances():
        if SOLID[path.stem].match(name):
            for primitive in glb.primitives(mesh):
                yield transform(primitive["position"][primitive["index"]].reshape(-1, 3), matrix).reshape(-1, 3, 3)


building, surroundings, out = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
soup = np.concatenate([world_soup(Glb(building)), *solids(surroundings)])
scene = o3d.t.geometry.RaycastingScene()
scene.add_triangles(o3d.core.Tensor(soup.reshape(-1, 3)), o3d.core.Tensor(np.arange(len(soup) * 3, dtype=np.uint32).reshape(-1, 3)))
axes = [LOW[k] + np.arange(DIMS[k]) * SPACING for k in range(3)]
z, y, x = np.meshgrid(axes[2], axes[1], axes[0], indexing="ij")
points = np.stack([x, y, z], -1).reshape(-1, 3).astype(np.float32)
distance = np.concatenate([scene.compute_distance(o3d.core.Tensor(chunk)).numpy() for chunk in np.array_split(points, 40)])
out.with_suffix(".bin").write_bytes((np.clip(distance / REACH, 0, 1) * 255 + 0.5).astype(np.uint8).tobytes())
out.with_suffix(".json").write_text(json.dumps(dict(low=LOW, spacing=SPACING, dims=DIMS, reach=REACH)), "utf-8")
print(f"{len(soup)} triangles, {len(points)} cells")
