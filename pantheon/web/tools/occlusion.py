# /// script
# requires-python = "==3.11.*"
# dependencies = ["numpy", "scipy", "open3d"]
# ///
"""Bake local ambient occlusion per vertex by least squares and dump every mesh for tools/pack-model.mjs.
The building is shaded without its furnishings, because the tour hides them in AD 126.

uv run tools/occlusion.py <in.glb> <out folder> [radius]
"""

import json
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import open3d as o3d
import scipy.sparse as sparse
from scipy.sparse.linalg import cg

sys.path.insert(0, str(Path(__file__).parent))
from glb import Glb, is_furnishing, transform, world_soup

RAYS = 48
DARK = {
    "brick_roman": 0.58, "marble_weathered": 0.60, "relief_garland": 0.64, "lead_sheet": 0.70,
    "roof_tile": 0.62, "cobble_sampietrini": 0.72, "paving_portico": 0.74, "dome_concrete": 0.74,
}


def ray_scene(triangles):
    scene = o3d.t.geometry.RaycastingScene()
    vertices = o3d.core.Tensor(triangles.reshape(-1, 3))
    scene.add_triangles(vertices, o3d.core.Tensor(np.arange(len(triangles) * 3, dtype=np.uint32).reshape(-1, 3)))
    return scene


def cosine_directions(normals, rng):
    count = len(normals)
    u, v = rng.random((count, RAYS)), rng.random((count, RAYS))
    v = (v + np.arange(RAYS)) / RAYS
    r, phi = np.sqrt(v), 2 * np.pi * u
    helper = np.where(np.abs(normals[:, :1]) > 0.9, [[0, 1, 0]], [[1, 0, 0]])
    tangent = np.cross(helper, normals)
    tangent /= np.linalg.norm(tangent, axis=1, keepdims=True) + 1e-9
    bitangent = np.cross(normals, tangent)
    x, y, z = r * np.cos(phi), r * np.sin(phi), np.sqrt(1 - v)
    return x[..., None] * tangent[:, None] + y[..., None] * bitangent[:, None] + z[..., None] * normals[:, None]


def occlusion(scene, points, normals, radius, rng):
    result = np.empty(len(points), np.float32)
    step = 200_000
    for start in range(0, len(points), step):
        n = normals[start:start + step]
        origin = points[start:start + step] + n * 0.006
        directions = cosine_directions(n, rng)
        rays = np.concatenate([np.repeat(origin[:, None], RAYS, 1), directions], -1).astype(np.float32)
        distance = scene.cast_rays(o3d.core.Tensor(rays))["t_hit"].numpy()
        visible = np.clip(distance / radius, 0, 1) ** 0.75
        result[start:start + step] = visible.mean(1)
    return result


def surface_samples(primitive, rng):
    corners = primitive["position"][primitive["index"]]
    cross = np.cross(corners[:, 1] - corners[:, 0], corners[:, 2] - corners[:, 0])
    area = np.linalg.norm(cross, axis=1) / 2
    count = int(np.clip(max(area.sum() * 12, len(corners) * 2.5), 200, 260_000))
    chosen = rng.choice(len(corners), count, p=area / area.sum())
    a, b = np.sqrt(rng.random(count)), rng.random(count)
    weights = np.stack([1 - a, a * (1 - b), a * b], 1).astype(np.float32)
    index = primitive["index"][chosen]
    points = (corners[chosen] * weights[..., None]).sum(1)
    normals = (primitive["normal"][index] * weights[..., None]).sum(1)
    flat = cross[chosen] / (np.linalg.norm(cross[chosen], axis=1, keepdims=True) + 1e-12)
    length = np.linalg.norm(normals, axis=1, keepdims=True)
    normals = np.where(length > 0.2, normals / np.maximum(length, 1e-6), flat)
    return points, normals, index, weights


def fit_vertices(vertex_count, triangles, index, weights, values):
    rows = np.repeat(np.arange(len(index)), 3)
    basis = sparse.csr_matrix((weights.ravel(), (rows, index.ravel())), (len(index), vertex_count))
    edges = np.concatenate([triangles[:, [0, 1]], triangles[:, [1, 2]], triangles[:, [2, 0]]])
    ones = np.ones(len(edges), np.float32)
    e = np.arange(len(edges))
    gradient = sparse.csr_matrix((np.concatenate([ones, -ones]), (np.concatenate([e, e]), np.concatenate([edges[:, 0], edges[:, 1]]))), (len(edges), vertex_count))
    mean = values.mean()
    system = basis.T @ basis + 0.02 * (gradient.T @ gradient) + 1e-3 * sparse.identity(vertex_count)
    solution, _ = cg(system, basis.T @ (values - mean), rtol=1e-3, maxiter=120)
    return np.clip(solution + mean, 0, 1).astype(np.float32)


def main():
    source, out = Path(sys.argv[1]), Path(sys.argv[2])
    radius = float(sys.argv[3]) if len(sys.argv) > 3 else 2.5
    out.mkdir(parents=True, exist_ok=True)
    started = time.time()
    glb = Glb(source)
    bare = ray_scene(world_soup(glb, lambda name: not is_furnishing(name)))
    furnished = ray_scene(world_soup(glb)) if any(is_furnishing(mesh["name"]) for mesh in glb.json["meshes"]) else bare
    print(f"scene {time.time() - started:.1f}s", flush=True)
    placements = {}
    for name, mesh, matrix in glb.instances():
        placements.setdefault(mesh, []).append((name, matrix))

    rng = np.random.default_rng(7)
    fits, manifest = [], []
    for mesh, nodes in placements.items():
        title = glb.json["meshes"][mesh]["name"]
        scene = furnished if is_furnishing(title) else bare
        entry = dict(name=title, nodes=[dict(name=n, matrix=np.asarray(m, float).T.ravel().round(6).tolist()) for n, m in nodes], primitives=[])
        manifest.append(entry)
        for k, primitive in enumerate(glb.primitives(mesh)):
            points, normals, index, weights = surface_samples(primitive, rng)
            views = [nodes[i][1] for i in sorted({0, len(nodes) // 2})]
            values = np.mean([occlusion(scene, transform(points, m), normalised(normals @ m[:3, :3].T), radius, rng) for m in views], axis=0)
            fits.append((f"{mesh}_{k}", primitive, index, weights, values))
            entry["primitives"].append(dict(file=f"{mesh}_{k}", material=primitive["material"], vertices=len(primitive["position"]), triangles=len(primitive["index"])))
    print(f"rays {time.time() - started:.1f}s", flush=True)

    def write(job):
        name, primitive, index, weights, values = job
        ao = fit_vertices(len(primitive["position"]), primitive["index"], index, weights, values)
        dark = DARK.get(primitive["material"])
        dirt = np.clip((1 - primitive["color"][:, 0]) / (1 - dark), 0, 1) if dark else primitive["color"][:, 0]
        tint = primitive["color"]
        blob = np.concatenate([primitive["position"], primitive["normal"], primitive["uv"], ao[:, None], dirt[:, None], tint], 1).astype(np.float32)
        (out / f"{name}.v.bin").write_bytes(blob.tobytes())
        (out / f"{name}.i.bin").write_bytes(primitive["index"].tobytes())

    with ThreadPoolExecutor(12) as pool:
        list(pool.map(write, fits))
    (out / "manifest.json").write_text(json.dumps(manifest), "utf-8")
    print(f"done {time.time() - started:.1f}s, {len(fits)} primitives", flush=True)


def normalised(v):
    return v / (np.linalg.norm(v, axis=1, keepdims=True) + 1e-9)


main()
