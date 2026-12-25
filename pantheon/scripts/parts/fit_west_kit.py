"""Tools of the fittings between azimuth 22.5 and 90: placement in a bay, leaves, ribbons, roses, old slabs.

Bay plan coordinates are those of cladding: x to the viewer's right, y away from the rotunda centre.
Flat ornament lies in the plane y = 0 with its front toward -Y.
"""

import math
from contextlib import contextmanager
from functools import partial

import numpy as np

import dims as D
import kit
from parts.fit_kit import at, extent, finish, moved, plate, put_in_bay, run_length, typeset

COLLECTION = "FitWest"
NICHOLAS, ANNUNCIATION, CORONATION, TOMB = 22.5, 45.0, 67.5, 90.0
CAPITALS, THIN_CAPITALS, ROMAN = "GOUDOSB.TTF", "FELIXTI.TTF", "pala.ttf"

BRONZE, GILT, BRASS, IRON = "bronze_door", "gilt_bronze", "brass", "iron_dark"
PAVONAZZETTO, WHITE, WEATHERED, GREEN = "marble_pavonazzetto", "marble_white", "marble_weathered", "marble_green"
VELVET, LINEN, WALNUT, CHERRY, WAX = "velvet_red", "linen_white", "wood_walnut", "wood_cherry", "wax"
TRAVERTINE, LEAF, RED_PETAL, BLUE_PETAL = "travertine", "leaf_green", "petal_red", "rose_blue"

CURVE_R, CURVE_Y = D.EXEDRA_SEMICIRCLE_R, D.EXEDRA_SEMICIRCLE_CENTRE_R
OAK = [0.10, 0.80, 0.42, 1.0, 0.50, 0.62, 0.0]

put = partial(put_in_bay, COLLECTION)


def mend_uvs(mb):
    """Gives faces whose texture area collapsed (the sides of projected or polar reliefs) coordinates of their own.

    Tiling textures are moved by whole repeats toward zero, which keeps small faces exact in single precision."""
    start = 0
    for face, slot in zip(mb.faces, mb.face_slots):
        count, picture_face = len(face), mb.slots[slot].startswith("art_")
        uv = np.array(mb.uvs[start:start + count])
        x, y = uv.T
        corners = np.array([mb.verts[i] for i in face])
        edges = corners - corners[0]
        normal = sum(np.cross(edges[k], edges[k + 1]) for k in range(1, count - 1))
        length = np.linalg.norm(normal)
        if length > 1e-9 and abs(np.dot(x, np.roll(y, -1)) - np.dot(y, np.roll(x, -1))) < 1e-4 * length:
            along = max(edges, key=np.linalg.norm)
            along = along / np.linalg.norm(along)
            size = 8.0 if picture_face else kit.SIZE_M.get(mb.slots[slot], 1.0)
            uv = uv[0] + np.stack([edges @ along, edges @ np.cross(normal / length, along)], axis=1) / size
        if not picture_face:
            uv = uv - np.floor(uv.mean(axis=0))
        mb.uvs[start:start + count] = [tuple(p) for p in uv]
        start += count


def solid(mb, smooth_angle=30.0):
    mend_uvs(mb)
    return mb.to_mesh(smooth_angle)


def polished(mb, smooth_angle=42.0):
    """Mesh with weighted normals: bevels catch the light and flat faces stay flat."""
    mend_uvs(mb)
    return finish(mb, smooth_angle)


def stand(mb, azimuth, plan=(0.0, 0.0), z=0.0, front=(0, -1), smooth_angle=42.0, **options):
    return put(polished(mb, smooth_angle), azimuth, plan, z, front, **options)


@contextmanager
def projected(mb, mat, x0, z0, width, height):
    """Everything built inside shows the registered picture as if it were projected from the front."""
    first_face, first_uv = len(mb.faces), len(mb.uvs)
    yield mb
    uvs = []
    slot = mb._slot(mat)
    for index in range(first_face, len(mb.faces)):
        mb.face_slots[index] = slot
        for vertex in mb.faces[index]:
            x, _, z = mb.verts[vertex]
            uvs.append((min(max((x - x0) / width, 0.0), 1.0), min(max((z - z0) / height, 0.0), 1.0)))
    mb.uvs[first_uv:] = uvs


def leaf_sheet(mb, spine, side, widths, fold, mat):
    """Leaf of two folded halves with a front and a back. widths: half width at every point of the spine."""
    back = np.cross(spine[-1] - spine[0], side)
    back /= np.linalg.norm(back)
    rows = [spine + side * (k * widths)[:, None] + back * (abs(k) * fold * widths)[:, None] for k in (-1.0, 0.0, 1.0)]
    us, vs = run_length(spine), np.array([-1.0, 0.0, 1.0]) * float(widths.max())
    mb.grid(rows, us, vs, mat, flip=True)
    mb.grid([row + back * 0.0008 for row in rows], us, vs, mat)


def leaf_spine(base, tip, count, rise):
    a, b, t = np.asarray(base, float), np.asarray(tip, float), np.linspace(0, 1, count)
    spine = a + (b - a) * t[:, None]
    spine[:, 1] -= rise * np.sin(math.pi * t)
    side = np.cross((0, 1, 0), b - a)
    return spine, side / np.linalg.norm(side), t


def leaf(mb, base, tip, half_width, mat, rise=0.0, steps=4):
    """Pointed leaf from base to tip whose middle is lifted by rise toward the viewer."""
    spine, side, t = leaf_spine(base, tip, steps + 1, rise)
    leaf_sheet(mb, spine, side, half_width * np.interp(t, [0, 0.35, 0.7, 1], [0.10, 1.0, 0.66, 0.0]), 0.25, mat)


def band(mb, path, across, half_width, mat, thickness=0.0016, section=0.0, front_only=False):
    """Free ribbon along a 3D path. across: one direction or one per point; section: hollow of the cross section; front_only: without back and edges."""
    path = np.asarray(path, float)
    along = np.gradient(path, axis=0)
    along /= np.maximum(np.linalg.norm(along, axis=1), 1e-9)[:, None]
    side = np.broadcast_to(np.asarray(across, float), path.shape)
    side = side - along * (side * along).sum(axis=1)[:, None]
    side = side / np.maximum(np.linalg.norm(side, axis=1), 1e-9)[:, None]
    normal = np.cross(side, along)
    widths = np.broadcast_to(np.asarray(half_width, float), (len(path),))[:, None]
    stations = (-1.0, -0.4, 0.4, 1.0) if section else (-1.0, 1.0)
    rows = [path + side * widths * k + normal * section * k * k for k in stations]
    run, vs = run_length(path), np.array(stations) * float(widths.mean())
    mb.grid([row + normal * thickness for row in rows], run, vs, mat, flip=True)
    if front_only:
        return
    mb.grid([row - normal * thickness for row in rows], run, vs, mat)
    for row, flip in ((rows[0], False), (rows[-1], True)):
        mb.grid([row + normal * thickness, row - normal * thickness], run, [0, 2 * thickness], mat, flip=flip)


def rose(mb, centre, r, mat, rng, turn=0.0):
    """Paper rose: three whorls of cupped petals round a bud."""
    x, y, z = centre
    with moved(mb, at(x, y, z, turn=turn + rng.uniform(-14, 14), tilt=rng.uniform(-14, 14), roll=rng.uniform(0, 360))):
        for ring, (count, reach, height) in enumerate(((5, 1.0, 0.12), (4, 0.70, 0.40), (3, 0.42, 0.62))):
            for k in range(count):
                a = 2 * math.pi * (k + 0.5 * ring) / count
                half = math.pi / count * 1.18
                edge = [a - half, a - 0.5 * half, a, a + 0.5 * half, a + half]
                rows = []
                for share, lift in ((0.12, -0.35), (0.72, 0.0), (1.0, 0.16)):
                    rows.append([(r * reach * share * math.cos(e), -r * (height + lift), r * reach * share * math.sin(e)) for e in edge])
                mb.grid(rows, np.array(edge) * r, [0, 0.6 * r, r], mat, flip=True)


def engraving(mb, text, font, height, x, z, mat, y=-0.0006, width=None, align="CENTER"):
    """Flat letters with few corners for long inscriptions; x is the middle or the left end of the line. height: capital H."""
    with typeset([text], font, resolution=1, align="LEFT") as ((mesh,), capital):
        scale = height / capital
        low, high = extent(mesh, 0)
        stretch = width / (high - low) if width else scale
        start = x - (high - low) * stretch / 2 if align == "CENTER" else x
        for polygon in mesh.polygons:
            corners = [(start + (mesh.vertices[i].co.x - low) * stretch, y, z + mesh.vertices[i].co.y * scale) for i in polygon.vertices]
            mb.face(corners, [(c[0], c[2]) for c in corners], mat, flip=polygon.normal.z < 0)


def slab_front(mb, x0, x1, z0, z1, thickness, mat, rng, chips=0.004):
    """Old stone slab in the plane y = 0 with a slightly chipped edge."""
    corners = [(x0, z0), (x1, z0), (x1, z1), (x0, z1)]
    outline = []
    for (ax, az), (bx, bz) in zip(corners, corners[1:] + corners[:1]):
        for t in np.arange(0, 1, 0.125):
            pull = rng.uniform(0, chips)
            inward = np.array([-(bz - az), bx - ax]) / math.hypot(bx - ax, bz - az)
            outline.append((ax + (bx - ax) * t + inward[0] * pull, az + (bz - az) * t + inward[1] * pull))
    plate(mb, outline, -thickness, 0.0, mat, 0.003)
