# /// script
# requires-python = "==3.11.*"
# dependencies = ["numpy", "open3d"]
# ///
"""Distance field that keeps the visitor's camera out of walls, columns, furniture, tree trunks and the fountain.

uv run tools/collision.py <out prefix> <building.glb> <surroundings.glb ...>     three.js axes, metres
The furnishings of the church stay out of the field that goes with antiquity.glb.
Ropes, belts and their posts never stop the visitor, so that every altar can be seen from 1 m.
"""

import json
import re
import sys
from pathlib import Path

import numpy as np
import open3d as o3d

sys.path.insert(0, str(Path(__file__).parent))
from glb import Glb, is_furnishing, transform, world_soup

LOW, SPACING, DIMS, REACH = (-60.0, -0.45, -62.0), 0.5, (240, 96, 372), 2.55
SOLID = {"piazza": re.compile(r"^(Fountain|Obelisk|lamp_post)"), "landscape": re.compile(r"^(pine|cypress|oak)"), "antiquity": re.compile(r"")}
PASSABLE = {"foliage"}
THIN_BARRIER = re.compile(r"^Fit_(Belt|.*(Rope|Barrier))")


def solids(path):
    glb = Glb(path)
    for name, mesh, matrix in glb.instances():
        if SOLID[path.stem].match(name):
            for primitive in glb.primitives(mesh):
                if primitive["material"] in PASSABLE:
                    continue
                yield transform(primitive["position"][primitive["index"]].reshape(-1, 3), matrix).reshape(-1, 3, 3)


out, building, *surroundings = map(Path, sys.argv[1:])
ancient = any(path.stem == "antiquity" for path in surroundings)


def stops_visitor(name):
    return not (THIN_BARRIER.match(name) or (ancient and is_furnishing(name)))


soup = np.concatenate([world_soup(Glb(building), stops_visitor), *(part for path in surroundings for part in solids(path))])
scene = o3d.t.geometry.RaycastingScene()
scene.add_triangles(o3d.core.Tensor(soup.reshape(-1, 3)), o3d.core.Tensor(np.arange(len(soup) * 3, dtype=np.uint32).reshape(-1, 3)))
axes = [LOW[k] + np.arange(DIMS[k]) * SPACING for k in range(3)]
z, y, x = np.meshgrid(axes[2], axes[1], axes[0], indexing="ij")
points = np.stack([x, y, z], -1).reshape(-1, 3).astype(np.float32)
distance = np.concatenate([scene.compute_distance(o3d.core.Tensor(chunk)).numpy() for chunk in np.array_split(points, 40)])
out.with_suffix(".bin").write_bytes((np.clip(distance / REACH, 0, 1) * 255 + 0.5).astype(np.uint8).tobytes())
out.with_suffix(".json").write_text(json.dumps(dict(low=LOW, spacing=SPACING, dims=DIMS, reach=REACH)), "utf-8")
print(f"{len(soup)} triangles, {len(points)} cells")
