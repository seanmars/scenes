# /// script
# requires-python = ">=3.11"
# dependencies = ["numpy", "opencv-python-headless", "pillow", "scipy"]
# ///
"""Interior materials: CC0 photo sets are fetched and graded, decorative Roman stones are synthesised.

Writes textures/pbr/<name>_{albedo,normal,roughness}.jpg and textures/interior.json.
Every map tiles on all sides; UV 1 = size_m metres. Stone colours, clast sizes and vein widths
follow the Corsi collection of decorative stones in Oxford (slabs of 145 x 73 mm).

uv run scripts/make_interior_pbr.py [name ...]
"""

import io
import json
import sys
import urllib.request
import zipfile
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import numpy as np
from PIL import Image
from scipy import ndimage
from scipy.spatial import cKDTree

import semidome_mosaic
from make_pbr import TEXTURES, normal_map, save

ROOT = Path(__file__).resolve().parents[2]
DOWNLOADS = ROOT / ".tools" / "work" / "materials" / "src"
REGISTRY = TEXTURES / "interior.json"


def colour(code):
    return np.array([int(code[i : i + 2], 16) / 255 for i in (0, 2, 4)], np.float32)


def to_linear(srgb):
    return np.where(srgb <= 0.04045, srgb / 12.92, ((srgb + 0.055) / 1.055) ** 2.4)


def to_srgb(linear):
    linear = np.clip(linear, 0, 1)
    return np.where(linear <= 0.0031308, linear * 12.92, 1.055 * linear ** (1 / 2.4) - 0.055)


def step(low, high, x):
    t = np.clip((x - low) / (high - low), 0, 1)
    return t * t * (3 - 2 * t)


def mix(a, b, t):
    return a + (b - a) * np.asarray(t)[..., None]


def ramp(t, *stops):
    positions = [p for p, _ in stops]
    colours = np.stack([colour(c) for _, c in stops])
    return np.stack([np.interp(t, positions, colours[:, k]) for k in range(3)], axis=-1).astype(np.float32)


def shade(rgb, amount):
    """Brighten or darken by a scalar field; amount 0.1 = 10 percent."""
    return rgb * (1 + np.asarray(amount))[..., None]


def tone(albedo, mean, contrast=1.0, saturation=1.0):
    """Move the average colour to a linear target while the relative variation stays."""
    linear = to_linear(np.clip(albedo, 0, 1))
    ratio = linear / linear.reshape(-1, 3).mean(axis=0)
    grey = ratio.mean(axis=2, keepdims=True)
    ratio = np.clip(grey + (ratio - grey) * saturation, 0.02, None) ** contrast
    return to_srgb(ratio / ratio.reshape(-1, 3).mean(axis=0) * np.array(mean)).astype(np.float32)


def flatten(albedo, scale, strength=0.7, by_channel=False):
    """Remove drift longer than scale (fraction of the tile) that would show the repeat."""
    guide = albedo if by_channel else albedo.mean(axis=2, keepdims=True)
    sigma = len(albedo) * scale
    slow = ndimage.gaussian_filter(guide, (sigma, sigma, 0), mode="wrap")
    return albedo * (guide.mean(axis=(0, 1)) / slow) ** strength


class Fragments:
    """Stone pieces: ids, depth below the outline, distance to the nearest joint and position inside, all in metres."""

    def __init__(self, ids, depth, joint, x, y, neighbour=None, taper=None):
        self.ids, self.depth, self.joint, self.x, self.y = ids, depth, joint, x, y
        self.neighbour, self.taper = neighbour, taper

    def shattered_into(self, child, keep, random):
        """Pieces that are not kept break along the joints of the child level, which also fills the gaps around rounded pieces."""
        kept = (random.random(self.ids.max() + 1) < keep)[self.ids]
        whole = kept & (self.depth > 0)
        room = np.where(kept, -self.depth, self.joint)
        pick = lambda a, b: np.where(whole, a, b)
        return Fragments(
            pick(self.ids, child.ids + self.ids.max() + 1),
            pick(self.depth, np.minimum(room, child.depth)),
            pick(self.joint, np.minimum(room, child.joint)),
            pick(self.x, child.x),
            pick(self.y, child.y),
        )


class Slab:
    """Square patch of stone that repeats on all sides. Lengths are metres."""

    def __init__(self, size, pixels, seed):
        self.size, self.pixels, self.pixel = size, pixels, size / pixels
        self.random = np.random.default_rng(seed)
        axis = (np.arange(pixels, dtype=np.float32) + 0.5) * self.pixel
        self.u, self.v = np.meshgrid(axis, axis)

    def field(self, longest, shortest=0.0, slope=1.6, stretch=1.0, angle=0.0):
        """Noise with features between two lengths, elongated along angle (degrees), mean 0 and deviation 1."""
        spectrum = np.fft.rfft2(self.random.standard_normal((self.pixels, self.pixels)))
        fu = np.fft.rfftfreq(self.pixels, self.pixel)[None, :]
        fv = np.fft.fftfreq(self.pixels, self.pixel)[:, None]
        a = np.radians(angle)
        along, across = fu * np.cos(a) - fv * np.sin(a), fu * np.sin(a) + fv * np.cos(a)
        f = np.hypot(along * stretch, across)
        f[0, 0] = 1.0
        gain = f**-slope * (1 - np.exp(-((f * longest) ** 4))) * np.exp(-((f * max(shortest, 2 * self.pixel)) ** 2))
        gain[0, 0] = 0.0
        noise = np.fft.irfft2(spectrum * gain, s=(self.pixels, self.pixels))
        return (noise / noise.std()).astype(np.float32)

    def bend(self, length, amount, stretch=1.0, angle=0.0):
        """Displacement for warping: wide smooth folds plus a ragged part below one millimetre."""
        return [amount * self.field(length, length / 8, 2.4, stretch, angle) + 0.0009 * self.field(length / 6, 0.002, 1.8) for _ in range(2)]

    def sample(self, layer, u, v):
        return ndimage.map_coordinates(layer, [v / self.pixel - 0.5, u / self.pixel - 0.5], order=1, mode="grid-wrap")

    def warp(self, layer, du, dv):
        return self.sample(layer, self.u + du, self.v + dv)

    def fragments(self, cell, stretch=1.0, angle=0.0, bend=(0.0, 0.0), roundness=None):
        """Voronoi pieces of about cell metres. roundness cuts the corners at that share of the cell size."""
        a = np.radians(angle)
        turn = np.array([[np.cos(a) / stretch, -np.sin(a) / stretch], [np.sin(a), np.cos(a)]])
        count = max(int(self.size**2 / cell**2 / stretch), 4)
        seeds = self.random.random((count, 2)) * self.size
        shifts = np.array([(i, j) for i in (-1, 0, 1) for j in (-1, 0, 1)]) * self.size
        points = (seeds[None] + shifts[:, None]).reshape(-1, 2) @ turn.T
        query = np.stack([self.u + bend[0], self.v + bend[1]], axis=-1).reshape(-1, 2) @ turn.T
        distance, index = cKDTree(points).query(query, k=3, workers=2)
        first, second = points[index[:, 0]], points[index[:, 1]]
        apart = np.linalg.norm(first - second, axis=1)
        direction = (first - second) / apart[:, None] @ turn
        joint = (distance[:, 1] ** 2 - distance[:, 0] ** 2) / (2 * apart * np.linalg.norm(direction, axis=1))
        depth = joint if roundness is None else np.minimum(joint, cell * roundness - distance[:, 0])
        local = query - first
        square = lambda x: x.reshape(self.pixels, self.pixels).astype(np.float32)
        ids = (index % count).reshape(self.pixels, self.pixels, 3)
        return Fragments(ids[..., 0], square(depth), square(joint), square(local[:, 0]), square(local[:, 1]), ids[..., 1], square(distance[:, 2] - distance[:, 1]))

    def cracks(self, cell, width, share, stretch=1.0, angle=0.0, bend=(0.0, 0.0), taper=False, gate=1.0, widest=np.inf):
        """Veins along a share of the joints between Voronoi cells. taper closes them towards their ends, gate (0..1) thins them by place, widest limits the half width in metres."""
        net = self.fragments(cell, stretch, angle, bend)
        key = (np.minimum(net.ids, net.neighbour) * 7919 + np.maximum(net.ids, net.neighbour)) % 4096
        widths = np.where(self.random.random(4096) < share, self.random.lognormal(0, 0.45, 4096), 0)
        breadth = width * widths[key] * (0.25 + 0.95 * step(-1.2, 1.6, self.field(cell, 0.002, 1.5))) * gate
        if taper:
            breadth = breadth * step(0, cell * 0.35, net.taper)
        breadth = np.minimum(breadth, widest)
        finest = 1.4 * self.pixel
        reach = np.maximum(breadth, finest)
        return (1 - step(0.35 * reach, reach, net.joint)) * np.clip(breadth / finest, 0, 1)

    def inside(self, layer, pieces):
        """Sample a field with its own shift and direction in every piece."""
        count = pieces.ids.max() + 1
        shift = self.random.random((2, count)).astype(np.float32) * self.size
        a = self.random.random(count).astype(np.float32) * np.pi
        cos, sin = np.cos(a)[pieces.ids], np.sin(a)[pieces.ids]
        u = pieces.x * cos - pieces.y * sin + shift[0][pieces.ids]
        v = pieces.x * sin + pieces.y * cos + shift[1][pieces.ids]
        return self.sample(layer, u, v)

    def paint(self, pieces, palette, spread=0.08):
        """One colour per piece from {hex: weight}, with a random brightness spread."""
        count = pieces.ids.max() + 1
        weights = np.array(list(palette.values()), float)
        table = np.stack([colour(c) for c in palette])[self.random.choice(len(palette), count, p=weights / weights.sum())]
        table = table * self.random.normal(1, spread, (count, 1)).clip(0.6, 1.4)
        return table[pieces.ids].astype(np.float32)

    def crystals(self, amount):
        """Fine grain of a polished crystalline stone."""
        return (0.6 * self.field(0.004, slope=0.4) + 0.4 * self.field(0.012, slope=0.8)) * amount


def statue_marble(slab):
    fold = slab.bend(0.5, 0.05)
    clouds = slab.warp(slab.field(0.6, 0.01, 1.9, 2.2, 30), *fold)
    rgb = ramp(clouds, (-2.6, "d0ccc4"), (-0.9, "dcd8cf"), (0.4, "e5e0d6"), (2.5, "eae5db"))
    rgb = mix(rgb, colour("dccfb4"), step(0.2, 2.6, slab.field(0.5, 0.02, 1.7)) * 0.35)
    wisps = step(1.2, 2.8, slab.warp(slab.field(0.25, 0.003, 1.7, 5, 30), *fold))
    rgb = mix(rgb, colour("b9b6b0"), wisps * 0.35)
    dust = step(0.2, 2.8, 0.5 * slab.field(0.03, 0.001, 1.1) + 0.8 * slab.field(0.3, 0.02, 1.6))
    rgb = mix(rgb, colour("bcb19e"), dust * 0.28)
    return shade(rgb, slab.crystals(0.012))


def marble_black(slab):
    fold = slab.bend(0.5, 0.035)
    clouds = slab.warp(slab.field(0.4, 0.003, 1.5, 2.0, 35), *fold)
    rgb = ramp(clouds, (-2.5, "232424"), (0.0, "2a2a2a"), (2.5, "343332"))
    late = slab.bend(0.25, 0.007)
    ghosts = slab.cracks(0.11, 0.0012, 0.35, 1.6, -20, late)
    rgb = mix(rgb, colour("4c4b49"), ghosts * 0.7)
    for cell, width, share, stretch, angle, code, strength in (
        (0.42, 0.0024, 0.42, 3.0, 40, "d3cec4", 0.92),
        (0.26, 0.0013, 0.30, 2.6, -48, "bdb9b0", 0.80),
        (0.12, 0.0008, 0.16, 2.2, 15, "a5a29b", 0.65),
    ):
        rgb = mix(rgb, colour(code), slab.cracks(cell, width, share, stretch, angle, late, taper=True) * strength)
    flecks = step(3.0, 3.8, slab.field(0.006, slope=0.6, stretch=2.0, angle=35))
    rgb = mix(rgb, colour("a29f97"), flecks * 0.4)
    return shade(rgb, slab.crystals(0.02))


def marble_rosso(slab):
    fold = slab.bend(0.4, 0.022, 1.6, 12)
    beds = slab.warp(slab.field(0.30, 0.002, 1.5, 5.0, 12), *fold)
    rgb = ramp(beds, (-2.6, "532a23"), (-0.8, "66342b"), (0.6, "713b30"), (2.6, "7f4638"))
    rgb = shade(rgb, 0.03 * slab.warp(slab.field(0.05, 0.002, 1.2, 2.0, 12), *fold))
    streaks = step(1.1, 3.0, slab.warp(slab.field(0.10, 0.0012, 1.35, 9.0, 12), *fold))
    patches = step(0.0, 1.8, slab.field(0.30, 0.02, 1.7, 2.0, 12))
    rgb = mix(rgb, colour("35191a"), streaks * (0.25 + 0.75 * patches) * 0.75)
    seams = slab.cracks(0.075, 0.0011, 0.45, 3.2, 12, fold)
    rgb = mix(rgb, colour("321718"), seams * (0.10 + 0.90 * patches) * 0.65)
    white = slab.cracks(0.22, 0.0016, 0.30, 2.5, -58, slab.bend(0.25, 0.006), taper=True)
    rgb = mix(rgb, colour("bba898"), white * 0.75)
    haze = step(0.9, 2.8, slab.warp(slab.field(0.010, slope=0.9, stretch=3.0, angle=12), *fold))
    rgb = mix(rgb, colour("84675d"), haze * 0.25)
    return shade(rgb, slab.crystals(0.018))


def marble_portasanta(slab):
    fold = slab.bend(0.30, 0.016)
    pieces = slab.fragments(0.21, 1.4, 15, fold, 0.72)
    for cell, keep in ((0.085, 0.62), (0.034, 0.66), (0.013, 0.60)):
        pieces = pieces.shattered_into(slab.fragments(cell, 1.35, 15, fold, 0.72), keep, slab.random)
    ground = ramp(slab.warp(slab.field(0.14, 0.0015, 1.4, 2.0, 15), *fold), (-2.4, "7a534b"), (-0.4, "8f685f"), (1.0, "9f7a70"), (2.5, "ae8f86"))
    clasts = slab.paint(pieces, {"a0978f": 3, "b7a197": 3, "aba49d": 2, "c4aba0": 3, "908a85": 1.6, "b58d81": 1.8, "cebeb0": 1.3}, 0.05)
    clasts = shade(clasts, 0.045 * slab.inside(slab.field(0.09, 0.002, 1.5, 2.2), pieces))
    blush = step(0.3, 2.6, slab.inside(slab.field(0.07, 0.002, 1.7), pieces))
    clasts = mix(clasts, colour("a67d72"), blush * 0.50)
    outline = 0.0016 + 0.0012 * slab.field(0.03, 0.002, 1.5)
    body = step(-0.0003, 0.0016, pieces.depth - outline)
    rgb = mix(ground, clasts, body * 0.95)
    rim = body * (1 - step(0.0, 0.006, pieces.depth - outline))
    rgb = mix(rgb, colour("c5aa9c"), rim * 0.35)
    rgb = mix(rgb, colour("80463a"), slab.cracks(0.055, 0.0010, 0.40, 1.5, 15, fold) * 0.70)
    rgb = mix(rgb, colour("b48c55"), slab.cracks(0.038, 0.0009, 0.28, 1.4, 60, fold) * 0.60)
    rgb = mix(rgb, colour("ded3c8"), slab.cracks(0.30, 0.0034, 0.30, 2.6, -40, slab.bend(0.25, 0.007), taper=True) * 0.85)
    return shade(rgb, slab.crystals(0.018))


def marble_cipollino(slab):
    fold = slab.field(0.9, 0.12, 2.4, 2.2) * 0.034 + slab.field(0.20, 0.02, 2.2, 2.5) * 0.005 + slab.field(0.05, 0.003, 1.8, 3) * 0.0006
    across = lambda layer: slab.warp(layer, 0, fold)
    bands = 0.8 * across(slab.field(0.24, 0.003, 1.35, 18)) + 0.45 * across(slab.field(0.05, 0.0012, 1.0, 26))
    rgb = ramp(bands, (-2.2, "5f665b"), (-1.3, "818878"), (-0.5, "a5a994"), (0.3, "c0bfac"), (1.2, "d1ccba"), (2.2, "dbd4c3"))
    rgb = mix(rgb, colour("c9bf9c"), step(0.6, 2.2, across(slab.field(0.3, 0.01, 1.4, 10))) * 0.40)
    gate = step(-0.3, 1.6, across(slab.field(0.3, 0.01, 1.4, 6)))
    mica = step(1.0, 2.6, across(slab.field(0.018, 0.0008, 1.0, 30)))
    rgb = mix(rgb, colour("465149"), mica * (0.12 + 0.88 * gate) * 0.70)
    scales = step(0.9, 2.8, across(slab.field(0.012, slope=0.9, stretch=6)))
    rgb = mix(rgb, colour("68756a"), scales * 0.30 * (0.3 + gate))
    rgb = mix(rgb, colour("dedccf"), slab.cracks(0.40, 0.0022, 0.22, 2.5, 70, (0, fold), taper=True) * 0.65)
    return shade(rgb, slab.crystals(0.022))


def marble_africano(slab):
    angle = 28
    fold = slab.bend(0.35, 0.022)
    pieces = slab.fragments(0.18, 1.9, angle, fold, 0.70)
    for cell, keep in ((0.095, 0.48), (0.050, 0.68), (0.022, 0.60), (0.009, 0.42)):
        pieces = pieces.shattered_into(slab.fragments(cell, 1.8, angle, fold, 0.70), keep, slab.random)
    flow = slab.warp(slab.field(0.16, 0.0015, 1.45, 4.0, angle), *fold)
    matrix = ramp(flow, (-2.5, "20231f"), (-0.4, "2c302a"), (1.0, "3a3d34"), (2.6, "57544a"))
    clasts = slab.paint(pieces, {"c79a8b": 2.2, "d8cabb": 1.7, "94493b": 1.5, "77816e": 1.8, "454f44": 2.6, "2b2e2a": 3.2, "655450": 1.6, "b5afa1": 0.9}, 0.08)
    luma = clasts.mean(axis=2)
    clasts = shade(clasts, 0.08 * slab.inside(slab.field(0.06, 0.0015, 1.5, 3.0), pieces))
    blush = step(0.2, 2.0, slab.inside(slab.field(0.06, 0.002, 1.8, 1.6), pieces)) * step(0.50, 0.65, luma)
    clasts = mix(clasts, colour("a95f4f"), blush * 0.70)
    pale = step(0.7, 2.4, slab.inside(slab.field(0.05, 0.002, 1.7), pieces)) * step(0.32, 0.45, luma)
    clasts = mix(clasts, colour("ddd1c4"), pale * 0.65)
    outline = 0.0010 + 0.0012 * slab.field(0.03, 0.0015, 1.5)
    present = (slab.random.random(pieces.ids.max() + 1) < 0.84)[pieces.ids]
    body = step(-0.0003, 0.0013, pieces.depth - outline) * present
    rgb = mix(matrix, clasts, body)
    rim = body * (1 - step(0.0, 0.005, pieces.depth - outline)) * step(0.45, 0.6, luma)
    rgb = mix(rgb, colour("85846a"), rim * 0.50)
    rgb = mix(rgb, colour("67694a"), slab.cracks(0.06, 0.0014, 0.25, 2.0, angle, fold) * 0.6)
    rgb = mix(rgb, colour("a99a88"), step(2.3, 3.0, slab.warp(slab.field(0.007, slope=1.0, stretch=1.8, angle=angle), *fold)) * (1 - body) * 0.7)
    late = slab.bend(0.25, 0.007)
    for cell, width, share, turn, code in ((0.34, 0.0085, 0.26, 60, "ddd2c4"), (0.20, 0.0036, 0.24, -15, "d5bfae"), (0.09, 0.0012, 0.18, 75, "b9b1a3")):
        rgb = mix(rgb, colour(code), slab.cracks(cell, width, share, 2.6, turn, late, taper=True) * 0.92)
    return shade(rgb, slab.crystals(0.022))


def marble_africano_panel(slab):
    """Africano of the pier panels: pale rounded clasts packed like cobbles in a thin blue-black net."""
    angle = 70
    fold = slab.bend(0.40, 0.010)
    pieces = slab.fragments(0.19, 1.3, angle, fold)
    for cell, keep in ((0.120, 0.50), (0.075, 0.76), (0.042, 0.84)):
        pieces = pieces.shattered_into(slab.fragments(cell, 1.3, angle, fold), keep, slab.random)
    rounded = ndimage.gaussian_filter(pieces.depth, 0.0072 / slab.pixel, mode="wrap")
    crowd = slab.warp(slab.field(0.45, 0.04, 1.9, 1.3, angle), *fold)
    gap = 0.0068 + 0.0068 * step(0.1, 2.4, crowd) + 0.0007 * slab.field(0.05, 0.004, 1.8)
    clasts = slab.paint(pieces, {"8f7d7f": 5, "887a82": 4, "988786": 3, "7f757f": 3, "a39491": 1.4, "b5aaa5": 0.7, "7a6a70": 2.4}, 0.055)
    clasts = shade(clasts, 0.060 * slab.inside(slab.field(0.10, 0.002, 1.5, 2.0), pieces))
    clasts = mix(clasts, colour("7d6d72"), step(0.6, 2.6, slab.inside(slab.field(0.08, 0.002, 1.5, 2.5), pieces)) * 0.45)
    matrix = ramp(slab.warp(slab.field(0.06, 0.0015, 1.3, 2.5, angle), *fold), (-2.4, "1f1e26"), (0.0, "2f2c36"), (2.4, "4b444e"))
    crumbs = step(1.3, 2.0, slab.warp(slab.field(0.012, 0.0015, 1.2, 1.5, angle), *fold))
    matrix = mix(matrix, colour("776a70"), crumbs * 0.55)
    body = step(-0.0008, 0.0016, rounded - gap)
    rgb = mix(matrix, clasts, body)
    rgb = mix(rgb, colour("5d5158"), body * (1 - step(0.0, 0.0045, rounded - gap)) * 0.35)
    rgb = mix(rgb, colour("3a343d"), slab.cracks(0.11, 0.0018, 0.42, 1.6, angle + 25, fold) * 0.70)
    rgb = mix(rgb, colour("4c434b"), slab.cracks(0.050, 0.0010, 0.30, 1.5, angle - 30, fold) * 0.55)
    rgb = mix(rgb, colour("cbc2bd"), slab.cracks(0.30, 0.0020, 0.20, 2.6, -20, slab.bend(0.25, 0.007), taper=True) * 0.55)
    return shade(rgb, slab.crystals(0.018))


def marble_breccia_dark(slab):
    """Frame of the icon: blue-black breccia with small angular grey clasts and pale hairlines."""
    fold = slab.bend(0.25, 0.005)
    pieces = slab.fragments(0.070, 1.3, 25, fold)
    for cell, keep in ((0.036, 0.40), (0.018, 0.62), (0.009, 0.62)):
        pieces = pieces.shattered_into(slab.fragments(cell, 1.3, 25, fold), keep, slab.random)
    ground = ramp(slab.warp(slab.field(0.10, 0.002, 1.4, 1.8, 25), *fold), (-2.5, "1f222c"), (0.0, "2b2f3a"), (2.5, "3b404c"))
    clasts = slab.paint(pieces, {"4a4f5b": 4, "5b606c": 3, "3a3e4a": 4, "70757f": 1.6, "8b8f96": 0.7, "54525c": 1.5}, 0.06)
    clasts = shade(clasts, 0.08 * slab.inside(slab.field(0.05, 0.0015, 1.4, 2.0), pieces))
    present = (slab.random.random(pieces.ids.max() + 1) < 0.74)[pieces.ids]
    outline = 0.0010 + 0.0008 * slab.field(0.03, 0.002, 1.5)
    rgb = mix(ground, clasts, step(-0.0003, 0.0010, pieces.depth - outline) * present * 0.92)
    rgb = mix(rgb, colour("a9adb5"), slab.cracks(0.055, 0.0008, 0.30, 1.6, 30, fold) * 0.55)
    rgb = mix(rgb, colour("c3c6cc"), slab.cracks(0.20, 0.0016, 0.22, 2.4, -40, fold, taper=True) * 0.65)
    return shade(rgb, slab.crystals(0.018))


def marble_bardiglio(slab):
    """Blue-grey Bardiglio: fine even grain, low cloudy bands along U and a few thin straight veins."""
    angle = 2
    sway = slab.bend(1.2, 0.006, 2.0, angle)
    bands = 0.85 * slab.warp(slab.field(0.70, 0.012, 1.7, 5, angle), *sway) + 0.30 * slab.warp(slab.field(0.12, 0.006, 1.4, 7, angle), *sway)
    rgb = ramp(bands, (-2.8, "7f8d9c"), (-0.8, "8996a6"), (0.6, "909eae"), (2.8, "9ca9b7"))
    rgb = shade(rgb, 0.020 * slab.field(0.020, 0.0015, 0.9, 1.5, angle) + 0.012 * slab.field(0.004, slope=0.5))
    for cell, width, share, code, strength in ((0.13, 0.0026, 0.34, "5f6b79", 0.65), (0.17, 0.0026, 0.30, "d2d8dd", 0.80), (0.07, 0.0013, 0.20, "6c7987", 0.50)):
        rgb = mix(rgb, colour(code), slab.cracks(cell, width, share, 24.0, angle, sway, taper=True) * strength)
    return shade(rgb, slab.crystals(0.016))


def grain_lines(slab, count, wave, thickness, bend):
    """Level lines like wood grain: count per tile, each with its own weight, swelling and fading along U, 0..1."""
    drift = bend + wave * slab.field(0.35, 0.03, 2.1, 4.0, 0) + 0.22 * wave * slab.field(0.05, 0.004, 1.7, 3.0, 0)
    phase = (slab.v + drift) / slab.size * count
    line = np.mod(np.floor(phase).astype(int), count)
    weight = slab.random.uniform(0.15, 1.0, count)[line] ** 1.5
    offset = slab.random.uniform(-0.28, 0.28, count)[line]
    distance = np.abs(np.mod(phase, 1) - 0.5 - offset) * slab.size / count
    along = step(-1.3, 1.5, slab.field(0.30, 0.008, 1.7, 9.0, 0))
    half = 0.5 * thickness * weight * (0.15 + 0.95 * along)
    reach = np.maximum(half, 0.8 * slab.pixel)
    return (1 - step(0.25 * reach, 1.35 * reach, distance)) * np.clip(half / (0.8 * slab.pixel), 0, 1) * (0.35 + 0.65 * along)


def alabaster_honey(slab):
    """Honey alabaster of the Umberto slab: soft bands with fine wavy brown lines along U and white healed cracks."""
    bend = 0.012 * slab.field(0.40, 0.06, 2.2, 1.6, 0) + 0.0030 * slab.field(0.09, 0.012, 2.0, 1.6, 0)
    level = lambda layer: slab.warp(layer, 0, bend)
    rgb = ramp(level(slab.field(0.30, 0.002, 1.35, 14, 0)), (-2.6, "c8975c"), (-0.8, "d5a86d"), (0.6, "dfb67e"), (2.6, "ebcb9b"))
    rgb = mix(rgb, colour("dcaf8e"), step(0.3, 2.2, level(slab.field(0.60, 0.02, 1.8, 3.0, 0))) * 0.50)
    for count, wave, thickness, code, strength in ((150, 0.0030, 0.0026, "bd8450", 0.45), (52, 0.0050, 0.0050, "a4693d", 0.72)):
        rgb = mix(rgb, colour(code), grain_lines(slab, count, wave, thickness, bend) * strength)
    rgb = mix(rgb, colour("f4e2c2"), grain_lines(slab, 34, 0.0050, 0.0075, bend) * 0.55)
    healed = slab.cracks(0.26, 0.0016, 0.30, 2.6, 62, slab.bend(0.20, 0.008), taper=True)
    rgb = mix(rgb, colour("f6e8cf"), healed * 0.60)
    return shade(rgb, slab.crystals(0.012))


def alabaster_rose(slab):
    """Rose alabaster of the band in the bronze frame: tight wavy bands along U, cream knots where they break up."""
    bend = 0.0060 * slab.field(0.14, 0.015, 2.0, 1.8, 0) + 0.0016 * slab.field(0.03, 0.004, 1.8, 1.6, 0)
    level = lambda layer: slab.warp(layer, 0, bend)
    rgb = ramp(level(slab.field(0.060, 0.0012, 1.15, 16, 0)), (-2.4, "a66a50"), (-0.8, "bb8267"), (0.5, "cd9c81"), (2.4, "e2c0a6"))
    for count, wave, thickness, code, strength in ((170, 0.0014, 0.0022, "a05f47", 0.60), (64, 0.0024, 0.0040, "8a4f39", 0.62)):
        rgb = mix(rgb, colour(code), grain_lines(slab, count, wave, thickness, bend) * strength)
    ragged = [0.004 * slab.field(0.02, 0.0015, 1.5) for _ in range(2)]
    knots = step(1.25, 1.75, slab.warp(slab.field(0.13, 0.004, 1.7, 1.5, 0), *ragged))
    cream = ramp(slab.field(0.03, 0.001, 1.4), (-2.4, "c9a586"), (0.0, "dcc2a4"), (2.4, "ead8bf"))
    rgb = mix(rgb, cream, knots * 0.85)
    return shade(rgb, slab.crystals(0.012))


def marble_veined_blue(slab):
    """Ivory marble of the tomb of Raphael: short fine blue-grey veins, almost level along U, crowded in loose bands."""
    fold = slab.bend(0.50, 0.020, 2.6, 4)
    rgb = ramp(slab.warp(slab.field(0.6, 0.006, 1.7, 2.6, 4), *fold), (-2.6, "cfc6b5"), (-0.8, "d8d0c0"), (0.6, "dfd8c9"), (2.6, "e7e1d5"))
    bands = slab.warp(slab.field(0.42, 0.02, 1.8, 4.5, 4), *fold)
    gate = step(-0.9, 1.1, bands)
    haze = step(0.3, 2.4, slab.warp(slab.field(0.07, 0.0015, 1.35, 7.0, 6), *fold))
    rgb = mix(rgb, colour("a0a5ae"), haze * (0.10 + 0.90 * gate) * 0.80)
    late = slab.bend(0.25, 0.008, 1.6, 4)
    for cell, width, share, stretch, floor, strength in ((0.110, 0.0052, 0.62, 5.0, 0.12, 0.85), (0.048, 0.0034, 0.58, 4.5, 0.05, 0.80), (0.022, 0.0020, 0.46, 4.0, 0.0, 0.70)):
        rgb = mix(rgb, colour("5a6170"), slab.cracks(cell, width, share, stretch, 7, late, taper=True, gate=floor + (1 - floor) * gate, widest=0.0045) * strength)
    return shade(rgb, slab.crystals(0.012))


def travertine(slab):
    """Honed Roman travertine: light beige beds along U with rows of lens-shaped pores."""
    bend = 0.008 * slab.field(0.50, 0.05, 2.2, 2.0, 0)
    level = lambda layer: slab.warp(layer, 0, bend)
    beds = level(slab.field(0.22, 0.0015, 1.35, 9.0, 0))
    rgb = ramp(beds, (-2.6, "b09a7c"), (-0.9, "c2ae90"), (0.5, "cfbea2"), (2.6, "dfd2bb"))
    rgb = shade(rgb, 0.035 * slab.field(0.02, 0.0015, 1.1, 2.0, 0))
    rows = step(-0.2, 1.6, level(slab.field(0.10, 0.004, 1.5, 10, 0)))
    coarse = step(1.9, 2.5, level(slab.field(0.018, 0.0015, 1.2, 3.0, 0)) + 0.9 * rows - 0.3)
    fine = step(2.2, 2.8, level(slab.field(0.006, 0.0008, 0.9, 2.2, 0)) + 0.7 * rows - 0.2)
    pores = np.maximum(coarse, 0.7 * fine)
    slab.height = np.clip(0.85 + 0.03 * slab.field(0.01, 0.001, 1.0) - 0.8 * pores, 0, 1)
    slab.gloss = np.clip(0.75 - 0.75 * pores - 0.10 * step(0, 2, beds), 0, 1)
    return shade(mix(rgb, colour("715b41"), pores * 0.72), slab.crystals(0.016))


def marble_grey_veined(slab):
    """Slabs of the blind attic windows: cool grey with dense, level, wavy dark veins that swell and fade like wood grain."""
    bend = 0.009 * slab.field(0.55, 0.12, 2.4, 1.6, 0)
    clouds = slab.warp(slab.field(0.50, 0.010, 1.6, 4.0, 0), 0, bend)
    rgb = ramp(clouds, (-2.6, "888f97"), (0.0, "939aa2"), (2.6, "9fa5ac"))
    rgb = shade(rgb, 0.016 * slab.field(0.02, 0.0015, 0.9, 2.0, 0))
    rgb = mix(rgb, colour("7d838b"), step(0.5, 2.6, slab.warp(slab.field(0.09, 0.006, 1.6, 7.0, 0), 0, bend)) * 0.45)
    for count, wave, thickness, code, strength in ((230, 0.0030, 0.0030, "757b83", 0.55), (96, 0.0050, 0.0060, "666c74", 0.75), (42, 0.0070, 0.0135, "5a5f67", 0.88)):
        rgb = mix(rgb, colour(code), grain_lines(slab, count, wave, thickness, bend) * strength)
    rgb = mix(rgb, colour("c0c5ca"), grain_lines(slab, 34, 0.0070, 0.0090, bend) * step(0.6, 1.8, slab.field(0.35, 0.02, 1.7, 4.0, 0)) * 0.55)
    return shade(rgb, slab.crystals(0.018))


def marble_cornice(slab):
    """White marble of the interior cornices: evenly aged to light beige-grey, soft clouds, faint veins, few chips, no run-off stains."""
    rgb = ramp(slab.field(0.9, 0.004, 1.25, 1.4, 15), (-2.6, "beb29d"), (-0.9, "c4b8a3"), (0.5, "c9bea9"), (2.5, "d0c6b3"))
    rgb = mix(rgb, colour("bdb8ae"), step(0.0, 2.6, slab.field(0.7, 0.004, 1.35, 1.6, 15)) * 0.40)
    rgb = mix(rgb, colour("c8b08a"), step(0.7, 2.8, slab.field(0.35, 0.004, 1.35)) * 0.30)
    veins = slab.cracks(0.38, 0.0060, 0.40, 2.4, 25, slab.bend(0.40, 0.020), taper=True)
    rgb = mix(rgb, colour("8f8a84"), veins * 0.40)
    dust = step(0.2, 2.6, 0.6 * slab.field(0.025, 0.0015, 1.1) + 0.7 * slab.field(0.25, 0.01, 1.6))
    rgb = mix(rgb, colour("a4957c"), dust * 0.28)
    chips = step(2.7, 3.3, slab.field(0.022, 0.003, 1.3))
    pores = step(2.9, 3.7, slab.field(0.007, slope=0.7))
    rgb = mix(rgb, colour("85745d"), np.maximum(chips * 0.55, pores * 0.45))
    slab.height = 0.5 + 0.10 * slab.field(0.05, 0.002, 1.5) - 0.55 * chips - 0.30 * pores
    slab.gloss = 1 - np.clip(0.45 + 0.25 * dust + 0.6 * np.maximum(chips, pores), 0, 1)
    return shade(rgb, slab.crystals(0.014))


def marble_bigio(slab):
    """Dark bigio of the niche backs: grey ground felted with short pale flecks, mostly upright, and small dark pits."""
    rgb = ramp(slab.field(0.60, 0.02, 1.7, 1.5, 90), (-2.6, "505052"), (0.0, "565658"), (2.6, "5e5e61"))
    felt = np.max([slab.field(0.034, 0.0050, 1.2, 3.0, angle) for angle in (62, 76, 90, 104, 118)], axis=0) + 0.12 * slab.field(0.006, 0.001, 1.0)
    rgb = mix(rgb, colour("7b7d81"), step(0.5, 2.7, felt) * 0.70)
    rgb = mix(rgb, colour("8f9195"), step(1.7, 3.2, felt) * step(-0.8, 1.6, slab.field(0.20, 0.01, 1.6)) * 0.45)
    rgb = mix(rgb, colour("434346"), step(0.7, 2.6, slab.field(0.10, 0.004, 1.4, 2.0, 90)) * 0.35)
    rgb = mix(rgb, colour("2b2b2d"), step(2.6, 3.3, slab.field(0.006, slope=0.8)) * 0.65)
    late = slab.bend(0.5, 0.005)
    rgb = mix(rgb, colour("a6a8ab"), slab.cracks(0.55, 0.0016, 0.28, 5.0, 70, late, taper=True) * 0.55)
    return shade(rgb, slab.crystals(0.020))


def marble_fior_pesco(slab):
    angle = 12
    fold = slab.bend(0.40, 0.024, 1.6, angle)
    pieces = slab.fragments(0.16, 2.3, angle, fold, 0.74)
    for cell, keep in ((0.085, 0.60), (0.045, 0.86), (0.022, 0.85), (0.010, 0.75)):
        pieces = pieces.shattered_into(slab.fragments(cell, 2.1, angle, fold, 0.76), keep, slab.random)
    flow = slab.warp(slab.field(0.08, 0.0012, 1.25, 8.0, angle), *fold)
    matrix = ramp(flow, (-2.4, "64565c"), (-0.8, "87767c"), (0.5, "a59397"), (1.6, "c0b0ae"), (2.6, "d6c9c4"))
    clasts = slab.paint(pieces, {"e5dfd5": 6, "dfd6cc": 3, "d9c9c4": 1.6, "cbb4b2": 0.8, "e5ddcc": 1.5}, 0.025)
    clasts = shade(clasts, 0.022 * slab.inside(slab.field(0.05, 0.002, 1.5), pieces))
    clasts = mix(clasts, colour("a99a9c"), step(0.8, 2.6, slab.inside(slab.field(0.08, 0.0015, 1.5, 5.0), pieces)) * 0.55)
    blush = step(0.7, 2.8, slab.warp(slab.field(0.16, 0.002, 1.6, 2.5, angle), *fold))
    clasts = mix(clasts, colour("b8939a"), blush * 0.60)
    zone = slab.warp(slab.field(0.45, 0.03, 1.9, 2.0, angle), *fold)
    outline = 0.0004 + 0.0050 * step(0.0, 2.4, zone) + 0.0009 * slab.field(0.03, 0.0015, 1.5)
    present = (slab.random.random(pieces.ids.max() + 1) < 0.90)[pieces.ids]
    rgb = mix(matrix, clasts, step(-0.0010, 0.0026, pieces.depth - outline) * present)
    rgb = mix(rgb, colour("4b3840"), slab.cracks(0.09, 0.0016, 0.45, 3.5, angle, fold) * step(-0.8, 1.2, zone) * 0.70)
    rgb = mix(rgb, colour("a38b60"), slab.cracks(0.13, 0.0014, 0.25, 3.0, angle + 8, fold) * 0.60)
    rgb = mix(rgb, colour("e6dbd1"), slab.cracks(0.34, 0.0070, 0.20, 2.4, 85, slab.bend(0.25, 0.007), taper=True) * 0.88)
    return shade(rgb, slab.crystals(0.018))


def jasper_sicilian(slab):
    angle = 8
    fold = slab.bend(0.40, 0.028)
    beds = slab.warp(slab.field(0.20, 0.0015, 1.35, 11, angle), *fold)
    ground = ramp(beds, (-2.4, "4f261c"), (-1.3, "783224"), (-0.5, "8f4529"), (0.1, "a26d33"), (0.9, "ae8546"), (1.8, "c2a26a"), (2.6, "d4c19c"))
    olive = ramp(beds, (-2.0, "3d4333"), (0.0, "616749"), (2.0, "8b8d6b"))
    ground = mix(ground, olive, step(0.35, 0.9, slab.warp(slab.field(0.35, 0.01, 1.9, 2.5, angle), *fold)) * 0.92)
    pieces = slab.fragments(0.13, 1.3, 35, fold)
    for cell, keep in ((0.065, 0.40), (0.028, 0.58), (0.011, 0.60)):
        pieces = pieces.shattered_into(slab.fragments(cell, 1.3, 35, fold), keep, slab.random)
    clasts = slab.paint(pieces, {"c9b698": 3.0, "ae8644": 2.0, "8d4430": 2.0, "6c7053": 2.4, "bf988a": 1.8, "4e5442": 1.4, "d9ceb9": 1.8, "6d2f23": 1.0}, 0.06)
    clasts = shade(clasts, 0.075 * slab.inside(slab.field(0.05, 0.0012, 1.35, 9), pieces))
    matrix = ramp(slab.warp(slab.field(0.07, 0.0015, 1.3, 2.0, angle), *fold), (-2.4, "48211a"), (0.0, "6d3125"), (2.4, "8f5440"))
    outline = 0.0010 + 0.0010 * slab.field(0.03, 0.0015, 1.5)
    breccia = mix(matrix, clasts, step(-0.0002, 0.0011, pieces.depth - outline))
    zone = slab.warp(slab.field(0.55, 0.05, 2.2, 1.6, 30), *fold)
    rgb = mix(ground, breccia, step(-0.02, 0.02, zone))
    rgb = mix(rgb, colour("35241c"), (1 - step(0.01, 0.05, np.abs(zone))) * 0.6)
    late = slab.bend(0.20, 0.006)
    for cell, width, share, turn, code in ((0.26, 0.0046, 0.30, 65, "dbd4c5"), (0.13, 0.0016, 0.30, -30, "cbc2af"), (0.07, 0.0009, 0.30, 25, "33241d")):
        rgb = mix(rgb, colour(code), slab.cracks(cell, width, share, 2.0, turn, late, taper=cell > 0.1) * 0.85)
    return shade(rgb, slab.crystals(0.018))


def marble_breccia_violet(slab):
    """Dark ground of Posi's attic: rounded clasts in warm violet-greys, plum-brown and dull rose, in thin dark veins."""
    fold = slab.bend(0.35, 0.014)
    pieces = slab.fragments(0.17, 1.25, 25, fold, 0.80)
    for cell, keep in ((0.10, 0.72), (0.055, 0.72), (0.026, 0.60)):
        pieces = pieces.shattered_into(slab.fragments(cell, 1.25, 25, fold, 0.80), keep, slab.random)
    clasts = slab.paint(pieces, {"6e666b": 5, "766c70": 4, "625b61": 3, "6d5a5b": 2.6, "7c6561": 1.8, "876f6b": 1.2, "565059": 1.8}, 0.04)
    clasts = shade(clasts, 0.075 * slab.inside(slab.field(0.09, 0.002, 1.5, 2.0), pieces))
    clasts = mix(clasts, colour("8a7d7e"), step(0.8, 2.8, slab.inside(slab.field(0.08, 0.002, 1.5, 3.0), pieces)) * 0.35)
    veins = ramp(slab.warp(slab.field(0.08, 0.0015, 1.4, 2.5, 25), *fold), (-2.4, "3a3439"), (0.0, "544b50"), (2.4, "7a6f72"))
    outline = 0.0007 + 0.0013 * slab.field(0.04, 0.0015, 1.5)
    rgb = mix(veins, clasts, step(-0.0008, 0.0020, pieces.depth - outline) * 0.92)
    rgb = mix(rgb, colour("3b3438"), slab.cracks(0.10, 0.0018, 0.45, 1.8, 30, fold) * 0.60)
    rgb = mix(rgb, colour("9d9294"), slab.cracks(0.11, 0.0013, 0.25, 1.8, -30, fold) * 0.40)
    rgb = mix(rgb, colour("aca2a2"), slab.cracks(0.28, 0.0020, 0.20, 2.6, -50, slab.bend(0.25, 0.007), taper=True) * 0.50)
    return shade(rgb, slab.crystals(0.018))


def marble_green_grey(slab):
    """Weathered verde antico of the restored attic: soft grey-green mottling with few pale specks."""
    fold = slab.bend(0.35, 0.016)
    pieces = slab.fragments(0.12, 1.3, 20, fold, 0.80)
    for cell, keep in ((0.060, 0.60), (0.028, 0.60)):
        pieces = pieces.shattered_into(slab.fragments(cell, 1.3, 20, fold, 0.80), keep, slab.random)
    clasts = slab.paint(pieces, {"6f7e73": 5, "78867b": 4, "66756b": 3.5, "7f8b80": 2, "5e6d64": 1.6, "8b958a": 0.9}, 0.03)
    clasts = shade(clasts, 0.050 * slab.inside(slab.field(0.08, 0.002, 1.5, 2.0), pieces))
    clouds = ramp(slab.warp(slab.field(0.30, 0.003, 1.5, 1.6, 20), *fold), (-2.5, "64736a"), (0.0, "728074"), (2.5, "828d82"))
    body = step(-0.0020, 0.0045, pieces.depth - 0.0012 - 0.0012 * slab.field(0.04, 0.002, 1.5))
    rgb = mix(clouds, clasts, body * 0.62)
    rgb = mix(rgb, colour("4f5d55"), slab.cracks(0.09, 0.0014, 0.35, 1.7, 20, fold) * 0.45)
    specks = step(2.1, 2.8, 0.8 * slab.field(0.025, 0.002, 1.2, 1.4, 20) + 0.6 * slab.field(0.25, 0.01, 1.6))
    rgb = mix(rgb, colour("b4bab0"), specks * 0.65)
    rgb = mix(rgb, colour("a9b1a6"), slab.cracks(0.24, 0.0018, 0.25, 2.4, -45, fold, taper=True) * 0.50)
    return shade(rgb, slab.crystals(0.018))


def attic_scagliola(slab):
    """Posi's attic: painted giallo brecciato, pinkish buff clasts of 10 to 30 cm in a crackled net of purple-brown veins."""
    fold = slab.bend(0.35, 0.016)
    pieces = slab.fragments(0.24, 1.4, 35, fold)
    rgb = slab.paint(pieces, {"bfa392": 4, "bba090": 3, "c2a794": 2.4, "b79d8f": 1.6}, 0.012)
    rgb = shade(rgb, 0.022 * slab.warp(slab.field(0.15, 0.003, 1.6, 1.5, 35), *fold))
    rgb = mix(rgb, colour("c8a684"), step(0.2, 2.4, slab.warp(slab.field(0.45, 0.02, 1.8), *fold)) * 0.45)
    crowd = step(-0.6, 1.6, slab.warp(slab.field(0.38, 0.03, 1.8, 1.5, 35), *fold))
    veins = ramp(slab.warp(slab.field(0.10, 0.002, 1.4, 2.0, 35), *fold), (-2.4, "574649"), (0.0, "6f595a"), (2.4, "8c7570"))
    haze = step(0.3, 2.3, slab.warp(slab.field(0.09, 0.003, 1.5, 2.2, 35), *fold)) * crowd
    rgb = mix(rgb, colour("957d78"), haze * 0.55)
    for cell, width, share, floor in ((0.21, 0.0100, 0.92, 0.75), (0.105, 0.0080, 0.80, 0.30), (0.050, 0.0056, 0.72, 0.06), (0.024, 0.0032, 0.55, 0.0)):
        net = slab.cracks(cell, width, share, 1.45, 35, fold)
        rgb = mix(rgb, veins, net * (floor + (1 - floor) * crowd) * 0.90)
    return shade(rgb, slab.crystals(0.012))


def marble_pavonazzetto(slab):
    """Phrygian marble of the floor and the dados: cream with bold broken blue-black veins, breccia knots, blue-grey halos and peach clouds."""
    fold = slab.bend(0.70, 0.050, 1.6, 35)
    rgb = ramp(slab.warp(slab.field(0.7, 0.008, 1.8, 1.8, 35), *fold), (-2.6, "d9d2c3"), (-0.8, "e2dbcb"), (0.6, "e8e0ce"), (2.5, "ece7da"))
    rgb = mix(rgb, colour("e4e5e4"), step(-0.1, 1.5, slab.warp(slab.field(0.55, 0.012, 1.8, 1.6, 35), *fold)) * 0.65)
    rgb = mix(rgb, colour("dfc6ad"), step(0.3, 1.8, slab.warp(slab.field(0.45, 0.012, 1.8, 1.5, 35), *fold)) * 0.42)
    bundles = slab.warp(slab.field(0.75, 0.05, 1.9, 2.6, 35), *fold)
    gate = step(-0.90, 1.10, bundles)
    ragged = [d + 0.0026 * slab.field(0.07, 0.003, 1.8) for d in slab.bend(0.35, 0.022)]
    ink = ramp(slab.field(0.20, 0.004, 1.5), (-2.4, "2b313b"), (0.0, "3f4552"), (2.4, "5d616d"))
    bold = slab.cracks(0.38, 0.0330, 0.92, 2.8, 35, ragged, taper=True, gate=0.46 + 0.54 * gate, widest=0.0125)
    bold = np.maximum(bold, slab.cracks(0.20, 0.0260, 0.76, 2.4, 35, ragged, taper=True, gate=0.20 + 0.80 * gate, widest=0.0100))
    knots = step(0.62, 1.40, slab.warp(slab.field(0.34, 0.015, 1.8, 2.0, 35), *fold) * 0.75 + 0.55 * bundles)
    breccia = slab.cracks(0.050, 0.0100, 0.95, 1.7, 35, ragged, gate=knots, widest=0.0075)
    bold = np.maximum(bold, breccia)
    blurred = lambda metres: ndimage.gaussian_filter(bold, metres / slab.pixel, mode="wrap")
    halo = np.clip(1.5 * blurred(0.008) + 1.6 * blurred(0.024), 0, 1)
    rgb = mix(rgb, colour("959dac"), halo * step(-1.8, 1.2, slab.field(0.10, 0.003, 1.5, 3.0, 35)) * 0.78)
    wisps = step(0.6, 2.6, slab.warp(slab.field(0.16, 0.003, 1.45, 4.5, 35), *fold))
    rgb = mix(rgb, colour("a3a7ae"), wisps * (0.15 + 0.85 * gate) * 0.50)
    for cell, width, share, floor, strength in ((0.100, 0.0060, 0.50, 0.10, 0.80), (0.045, 0.0036, 0.40, 0.0, 0.70)):
        rgb = mix(rgb, colour("555b68"), slab.cracks(cell, width, share, 2.4, 35, ragged, taper=True, gate=floor + (1 - floor) * gate) * strength)
    density = 0.62 + 0.34 * step(-1.0, 0.9, slab.field(0.12, 0.002, 1.4, 2.0, 35))
    rgb = mix(rgb, ink, (0.55 * bold + 0.45 * blurred(0.0022)) * density)
    pores = step(4.0, 4.6, slab.field(0.006, slope=0.5))
    rgb = mix(rgb, colour("6f655a"), pores * 0.6)
    return shade(rgb, slab.crystals(0.010))


def marble_pavonazzetto_shaft(slab):
    """Acid-cleaned Phrygian marble under old wax: warm tan with thin violet-grey veins that run up the shaft."""
    fold = slab.bend(0.45, 0.024, 1.8, 82)
    clouds = slab.warp(slab.field(0.5, 0.006, 1.6, 2.6, 82), *fold)
    rgb = ramp(clouds, (-2.6, "ada08f"), (-1.0, "b5a899"), (0.4, "bcafa2"), (2.5, "c7bbac"))
    rgb = mix(rgb, colour("c3a681"), step(0.5, 2.6, slab.warp(slab.field(0.6, 0.03, 1.8, 2.4, 82), *fold)) * 0.45)
    crowd = step(-0.8, 1.6, slab.warp(slab.field(0.45, 0.03, 1.8, 2.2, 82), *fold))
    for cell, width, share, stretch, strength in ((0.16, 0.0042, 0.56, 2.4, 0.80), (0.075, 0.0026, 0.46, 1.9, 0.72), (0.036, 0.0016, 0.34, 1.6, 0.60)):
        rgb = mix(rgb, colour("736a80"), slab.cracks(cell, width, share, stretch, 80, fold) * (0.15 + 0.85 * crowd) * strength)
    wisps = step(0.8, 2.8, slab.warp(slab.field(0.08, 0.002, 1.35, 6, 82), *fold))
    rgb = mix(rgb, colour("94878a"), wisps * crowd * 0.40)
    return shade(rgb, slab.crystals(0.016))


def marble_giallo_pale(slab):
    """Pale ivory-yellow giallo antico with thin dark grey-brown veins in a wide open net."""
    fold = slab.bend(0.60, 0.030)
    rgb = ramp(slab.warp(slab.field(0.6, 0.006, 1.7, 1.6, 30), *fold), (-2.6, "c9b896"), (-0.9, "d2c09c"), (0.4, "d8c7a4"), (2.5, "e0d2b4"))
    rgb = mix(rgb, colour("d8b27a"), step(0.6, 2.6, slab.warp(slab.field(0.7, 0.03, 1.8), *fold)) * 0.35)
    veins = ramp(slab.field(0.15, 0.004, 1.5), (-2.4, "4f453d"), (0.0, "6a5c50"), (2.4, "8b7a68"))
    late = slab.bend(0.40, 0.014)
    rgb = mix(rgb, colour("b9a27f"), slab.cracks(0.44, 0.0240, 0.80, 1.4, 35, late) * 0.40)
    rgb = mix(rgb, veins, slab.cracks(0.44, 0.0062, 0.80, 1.4, 35, late) * 0.85)
    rgb = mix(rgb, veins, slab.cracks(0.20, 0.0024, 0.26, 1.8, -25, late, taper=True) * 0.70)
    rgb = mix(rgb, colour("a08a6c"), slab.cracks(0.09, 0.0012, 0.22, 1.6, 50, late, taper=True) * 0.50)
    return shade(rgb, slab.crystals(0.014))


def marble_giallo_dark(slab):
    """Giallo antico gone brown: soft mottling under old wax and dust, hardly any veins."""
    fold = slab.bend(0.30, 0.020)
    rgb = ramp(slab.warp(slab.field(0.25, 0.003, 1.5, 1.5, 20), *fold), (-2.6, "6f573f"), (-0.8, "80664d"), (0.5, "8b7157"), (2.6, "9d8468"))
    rgb = mix(rgb, colour("94693f"), step(0.3, 2.5, slab.warp(slab.field(0.35, 0.01, 1.7), *fold)) * 0.40)
    rgb = mix(rgb, colour("5d4a3a"), step(0.7, 2.7, slab.field(0.18, 0.002, 1.4)) * 0.45)
    rgb = mix(rgb, colour("5b4334"), slab.cracks(0.16, 0.0014, 0.30, 1.8, 25, fold) * 0.35)
    return shade(rgb, slab.crystals(0.018))


def glass_leaded(slab):
    """Old window glass seen from the dark side: even slate blue in thin, slightly paler lead lines; diamonds 0.18 by 0.27 m."""
    wide, high = 0.18, 0.27
    a, b = slab.u / wide + slab.v / high, slab.u / wide - slab.v / high
    pane = np.mod(np.floor(a) + np.floor(b), 2 * round(slab.size / wide)) * 97 + np.mod(np.floor(a) - np.floor(b), 2 * round(slab.size / high))
    pane = pane.astype(int)
    line = np.minimum(np.abs(np.mod(a + 0.5, 1) - 0.5), np.abs(np.mod(b + 0.5, 1) - 0.5)) / np.hypot(1 / wide, 1 / high)
    lead = 1 - step(0.0024, 0.0056, line + 0.0007 * slab.field(0.06, 0.004, 1.6))
    count = pane.max() + 1
    level, lean_a, lean_b = slab.random.normal(0, 0.022, count), slab.random.normal(0, 0.35, count), slab.random.normal(0, 0.35, count)
    rgb = shade(np.broadcast_to(colour("4a5765"), (*slab.u.shape, 3)), level[pane] + 0.012 * slab.field(0.15, 0.006, 1.8))
    cloudy = step(0.6, 2.2, slab.field(0.25, 0.006, 1.8, 1.6, 80))
    rgb = mix(rgb, colour("566371"), cloudy * 0.80)
    tilt = (np.mod(a, 1) - 0.5) * lean_a[pane] + (np.mod(b, 1) - 0.5) * lean_b[pane]
    slab.height = 0.4 + 0.40 * np.sqrt(np.clip(1 - (line / 0.0050) ** 2, 0, 1)) + (1 - lead) * (0.5 * tilt + 0.05 * slab.field(0.05, 0.008, 2.0))
    slab.gloss = np.clip(0.88 - 0.12 * cloudy - 0.45 * lead, 0, 1)
    metal = shade(np.broadcast_to(colour("707c88"), rgb.shape), 0.045 * slab.field(0.05, 0.002, 1.3))
    return mix(rgb, metal, lead)


def porphyry_plain(slab):
    """Imperial porphyry of the great frieze: even purple-maroon, densely sown with small dull pink crystals."""
    ground = ramp(0.7 * slab.field(0.006, slope=0.7) + 0.7 * slab.field(0.05, 0.002, 1.2), (-2.6, "4a282d"), (0.0, "57323a"), (2.6, "643d44"))
    ground = mix(ground, colour("5f3335"), step(0.0, 2.6, slab.field(0.40, 0.02, 1.7)) * 0.45)
    pieces = slab.fragments(0.0052)
    count = pieces.ids.max() + 1
    reach = np.where(slab.random.random(count) < 0.62, slab.random.uniform(0.0008, 0.0022, count), 0)[pieces.ids]
    turn = slab.random.uniform(0, np.pi, count)[pieces.ids]
    along, across = pieces.x * np.cos(turn) + pieces.y * np.sin(turn), pieces.y * np.cos(turn) - pieces.x * np.sin(turn)
    crystal = 1 - step(0.80, 1.15, np.maximum(np.abs(along), 1.5 * np.abs(across)) / np.maximum(reach, 1e-6))
    pale = slab.random.uniform(0.25, 0.75, count)[pieces.ids]
    rgb = mix(ground, colour("a57d7b"), crystal * pale * 0.85)
    rgb = mix(rgb, colour("2f1a1e"), step(1.7, 2.6, slab.field(0.004, slope=0.6)) * 0.50)
    return shade(rgb, slab.crystals(0.02))


def bronze_door(slab):
    """Green-black old bronze: faint mottling, casting pits, a few spots rubbed brighter."""
    rgb = ramp(slab.field(0.25, 0.002, 1.4), (-2.6, "282b29"), (0.0, "2d302e"), (2.6, "343735"))
    rgb = mix(rgb, colour("2c3835"), step(0.4, 2.6, slab.field(0.4, 0.006, 1.6)) * 0.45)
    rubbed = step(1.5, 2.8, 0.75 * slab.field(0.30, 0.004, 1.6) + 0.55 * slab.field(0.02, 0.001, 1.1))
    pits = step(2.2, 2.9, slab.field(0.012, 0.001, 1.0))
    lines = scratches(slab, 260, 0.10)
    slab.height = 0.5 + 0.06 * slab.field(0.05, 0.003, 1.6) - 0.35 * pits - 0.05 * lines
    slab.gloss = np.clip(0.50 + 0.40 * rubbed - 0.35 * pits + 0.10 * slab.field(0.15, 0.002, 1.4), 0, 1)
    rgb = mix(rgb, colour("5f5c50"), np.maximum(rubbed * 0.70, lines * 0.18))
    return mix(rgb, colour("1c1e1d"), pits * 0.60)


def marble_giallo_shaft(slab):
    """Giallo antico of the large order: pale cream to rose with a loose net of thin violet-brown veins along V."""
    fold = slab.bend(0.45, 0.026, 1.7, 80)
    clouds = slab.warp(slab.field(0.5, 0.005, 1.6, 2.2, 80), *fold)
    rgb = ramp(clouds, (-2.6, "c2a088"), (-0.9, "cbae95"), (0.4, "d2b89d"), (2.5, "dcc8b0"))
    rgb = mix(rgb, colour("cfa06c"), step(0.4, 2.5, slab.warp(slab.field(0.6, 0.03, 1.8, 2.2, 80), *fold)) * 0.45)
    rgb = mix(rgb, colour("c69a86"), step(0.6, 2.6, slab.warp(slab.field(0.45, 0.02, 1.8, 1.8, 80), *fold)) * 0.45)
    crowd = step(-0.9, 1.6, slab.warp(slab.field(0.45, 0.03, 1.8, 2.0, 80), *fold))
    for cell, width, share, stretch, strength in ((0.18, 0.0056, 0.60, 2.4, 0.74), (0.085, 0.0032, 0.52, 1.9, 0.68), (0.040, 0.0018, 0.40, 1.6, 0.55)):
        rgb = mix(rgb, colour("8a5f58"), slab.cracks(cell, width, share, stretch, 78, fold) * (0.18 + 0.82 * crowd) * strength)
    wisps = step(0.9, 2.8, slab.warp(slab.field(0.08, 0.002, 1.35, 6, 80), *fold))
    rgb = mix(rgb, colour("a97a68"), wisps * crowd * 0.45)
    return shade(rgb, slab.crystals(0.015))


def brick_yellow(slab):
    """Smooth yellowish brick facing with fine joints; 31 courses per repeat, like brick_roman."""
    courses, per_course = 31, 6
    u, v = slab.u + 0.0016 * slab.field(0.25, 0.01, 1.8), slab.v + 0.0014 * slab.field(0.30, 0.01, 1.8)
    course = np.floor(v / slab.size * courses).astype(int) % courses
    ends = np.arange(per_course)[None, :] + slab.random.uniform(-0.28, 0.28, (courses, per_course)) + slab.random.random((courses, 1)) * per_course
    along = np.mod(u / slab.size * per_course, per_course)
    gaps = np.mod(along[..., None] - ends[course], per_course)
    brick = course * per_course + gaps.argmin(axis=-1)
    nearest = np.minimum(gaps.min(axis=-1), (per_course - gaps).min(axis=-1)) * slab.size / per_course
    rise = np.mod(v / slab.size * courses, 1)
    joint = np.minimum(nearest, np.minimum(rise, 1 - rise) * slab.size / courses) + 0.0010 * slab.field(0.02, 0.002, 1.3)
    body = step(0.0014, 0.0036, joint)
    palette = np.stack([colour(c) for c in ("9f805c", "987957", "a68964", "917353", "9b7759", "a88e69", "8c705a")])
    count = courses * per_course
    base = palette[slab.random.choice(len(palette), count, p=[0.24, 0.20, 0.17, 0.13, 0.12, 0.08, 0.06])] * slab.random.normal(1, 0.035, (count, 1))
    rgb = shade(base[brick].astype(np.float32), 0.030 * slab.field(0.04, 0.001, 1.1, 1.4) + 0.030 * slab.field(0.004, slope=0.5))
    rgb = mix(rgb, colour("6f5a46"), step(0.8, 2.8, slab.field(0.5, 0.004, 1.5)) * 0.40)
    pits = step(2.3, 3.0, slab.field(0.010, 0.001, 1.0))
    rgb = mix(rgb, colour("4f3c2d"), pits * 0.7)
    mortar = shade(np.broadcast_to(colour("a59377"), rgb.shape), 0.07 * slab.field(0.02, 0.001, 1.0))
    level = slab.random.normal(0, 0.10, count)[brick]
    slab.height = 0.35 + body * (0.45 + level) - 0.25 * pits + 0.03 * slab.field(0.006, slope=0.8)
    return mix(mortar * 0.86, rgb, body)


def marble_giallo_senese(slab):
    """Siena yellow: warm ochre with thin cream streaks along U and faint grey stains."""
    fold = slab.bend(0.5, 0.030, 2.0, 4)
    beds = slab.warp(slab.field(0.45, 0.003, 1.55, 3.5, 4), *fold)
    rgb = ramp(beds, (-2.6, "a97a3b"), (-0.9, "b98945"), (0.5, "c4964f"), (2.6, "cfa868"))
    rgb = mix(rgb, colour("b9793a"), step(0.6, 2.6, slab.warp(slab.field(0.30, 0.01, 1.7, 2.0, 4), *fold)) * 0.45)
    stains = step(0.7, 2.6, slab.warp(slab.field(0.35, 0.004, 1.6, 3.0, 4), *fold))
    rgb = mix(rgb, colour("a89f8c"), stains * 0.50)
    gate = step(-0.2, 1.6, slab.warp(slab.field(0.30, 0.02, 1.7, 2.5, 4), *fold))
    streaks = step(1.3, 2.7, slab.warp(slab.field(0.05, 0.0012, 1.3, 12, 4), *fold))
    rgb = mix(rgb, colour("e3d2ae"), streaks * (0.10 + 0.90 * gate) * 0.65)
    rgb = mix(rgb, colour("eaddc0"), slab.cracks(0.16, 0.0034, 0.45, 4.0, 4, fold, taper=True) * 0.80)
    rgb = mix(rgb, colour("e3d2ae"), slab.cracks(0.08, 0.0016, 0.30, 3.0, -12, fold, taper=True) * 0.60)
    rgb = mix(rgb, colour("8a6a45"), slab.cracks(0.20, 0.0010, 0.20, 2.4, 20, fold, taper=True) * 0.45)
    return shade(rgb, slab.crystals(0.016))


def marble_giallo_rosa(slab):
    """Pinkish orange giallo antico with straight brown bands along U."""
    fold = slab.bend(0.7, 0.012, 2.5, 0)
    beds = slab.warp(slab.field(0.35, 0.002, 1.5, 4.0, 0), *fold)
    rgb = ramp(beds, (-2.6, "ad7450"), (-0.9, "bb8159"), (0.5, "c68e66"), (2.6, "d2a17c"))
    rgb = mix(rgb, colour("c98f78"), step(0.3, 2.6, slab.warp(slab.field(0.40, 0.02, 1.8, 1.6, 0), *fold)) * 0.50)
    bands = slab.warp(slab.field(0.26, 0.012, 1.7, 14, 0), *fold)
    body = step(0.95, 1.55, bands + 0.12 * slab.field(0.06, 0.002, 1.4, 6, 0))
    inside = ramp(slab.warp(slab.field(0.03, 0.001, 1.1, 18, 0), *fold), (-2.4, "6b4b38"), (0.0, "85604a"), (2.4, "a07860"))
    rgb = mix(rgb, inside, body * 0.72)
    hairs = step(1.4, 2.8, slab.warp(slab.field(0.05, 0.001, 1.25, 16, 0), *fold))
    rgb = mix(rgb, colour("8a6048"), hairs * 0.40)
    rgb = mix(rgb, colour("7b5743"), slab.cracks(0.18, 0.0016, 0.35, 3.0, 12, fold, taper=True) * 0.60)
    rgb = mix(rgb, colour("dcc0a2"), slab.cracks(0.20, 0.0016, 0.25, 2.4, -30, fold, taper=True) * 0.60)
    return shade(rgb, slab.crystals(0.016))


def granite(slab, palette, stain):
    pieces = slab.fragments(0.0055, 1.2, 20, slab.bend(0.03, 0.0005))
    grains = slab.paint(pieces, palette, 0.07)
    grains = shade(grains, 0.08 * slab.field(0.003, slope=0.5) + 0.045 * slab.field(0.05, 0.004, 1.2))
    rgb = mix(grains, colour("333233"), step(1.5, 2.4, slab.field(0.0042, slope=0.8)) * 0.70)
    return mix(rgb, colour(stain), step(0.2, 2.6, slab.field(0.35, 0.02, 1.6)) * 0.25)


def granite_centre(slab):
    """Warm grey-pink granite of the disc in the middle of the floor."""
    return granite(slab, {"85756f": 5, "7b716d": 4, "91796f": 3.5, "9a8d86": 2, "635d5b": 2.4, "454240": 1.6, "a69c95": 0.8}, "7a5d55")


def granite_floor(slab):
    """Neutral to bluish granite of the grey floor discs."""
    return granite(slab, {"757a80": 5, "6b7075": 4, "80868c": 3, "92989d": 2.2, "585c61": 2.4, "404347": 1.6, "a5aaad": 1.0}, "5f656c")


def wax(slab):
    rgb = ramp(slab.field(0.10, 0.004, 1.7, 1.8, 90), (-2.5, "e3d8bb"), (0.0, "e6dbbf"), (2.5, "e9dfc5"))
    return shade(rgb, slab.field(0.004, slope=1.0) * 0.006)


def paper_print(slab):
    pulp = 0.5 * slab.field(0.004, 0.0004, 0.8) + 0.5 * slab.field(0.03, 0.001, 1.3)
    rgb = ramp(pulp, (-2.5, "e0d6bd"), (0.0, "e7ddc5"), (2.5, "ede5d0"))
    rgb = mix(rgb, colour("bfae8a"), scratches(slab, 900, 0.006) * 0.25)
    return mix(rgb, colour("d2c19a"), step(0.4, 3.0, slab.field(0.15, 0.01, 1.8)) * 0.18)


def iron_dark(slab):
    """Forged iron: shallow hammer facets, scale pits and a waxed, almost black surface."""
    facets = slab.fragments(0.026, 1.3, 20, slab.bend(0.08, 0.003))
    dents = step(0.0, 0.012, facets.joint) + 0.35 * slab.random.random(facets.ids.max() + 1)[facets.ids]
    dents = ndimage.gaussian_filter(dents, 0.0022 / slab.pixel, mode="wrap")
    scale = step(1.0, 2.2, slab.field(0.012, 0.0012, 1.3))
    slab.height = 0.55 * dents - 0.10 * scale + 0.03 * slab.field(0.004, slope=0.8)
    slab.gloss = np.clip(0.35 + 0.35 * dents - 0.45 * scale + 0.10 * slab.field(0.10, 0.002, 1.5), 0, 1)
    rgb = ramp(slab.field(0.10, 0.002, 1.5), (-2.5, "343230"), (0.0, "3b3a39"), (2.5, "444342"))
    rgb = mix(rgb, colour("3a2c25"), step(1.2, 2.8, slab.field(0.05, 0.001, 1.4)) * 0.45)
    return shade(rgb, 0.10 * (dents - dents.mean()) - 0.12 * scale)


def moire_ochre(slab):
    """Watered silk in webs of 0.12 m that hang along V; fine ribs run across."""
    web = 0.12
    ids = np.floor(slab.u / web).astype(int)
    inside = np.mod(slab.u / web, 1)
    shift = slab.random.random(ids.max() + 1).astype(np.float32)[ids] * slab.size
    mirrored = np.abs(inside - 0.5) * web + shift
    water = slab.sample(slab.field(0.10, 0.006, 2.1, 3.2, 90), mirrored, slab.v + shift)
    rings = np.sin(water * 7 + 3 * slab.sample(slab.field(0.4, 0.05, 2.4, 2.0, 90), mirrored, slab.v))
    fade = step(-1.0, 1.6, slab.field(0.35, 0.02, 1.8, 2.0, 90))
    ribs = np.sin(2 * np.pi * slab.v / slab.size * round(slab.size / 0.0025))
    seam = 1 - step(0.0006, 0.0022, np.minimum(inside, 1 - inside) * web)
    slab.height = 0.5 + 0.05 * ribs - 0.35 * seam + 0.02 * rings
    slab.gloss = np.clip(0.5 + 0.35 * rings * fade - 0.4 * seam, 0, 1)
    rgb = shade(np.broadcast_to(colour("c49a5e"), (*slab.u.shape, 3)), 0.075 * rings * fade + 0.02 * ribs + 0.02 * slab.field(0.3, 0.01, 1.7))
    return mix(rgb, colour("6e4d28"), seam * 0.55)


def threads(slab, pitch):
    """Fine weave as a field between -1 and 1; pitch is rounded so that it repeats."""
    count = round(slab.size / pitch)
    return np.sin(2 * np.pi * count * slab.u / slab.size) * np.sin(2 * np.pi * count * slab.v / slab.size)


def damask_gold(slab):
    """Altar cloth: dull yellow gold with a diamond net of dark lines and a small flower in every mesh."""
    mesh = slab.size / 6
    a, b = (slab.u + slab.v) / mesh, (slab.u - slab.v) / mesh
    line = np.minimum(np.abs(np.mod(a + 0.5, 1) - 0.5), np.abs(np.mod(b + 0.5, 1) - 0.5)) * mesh / np.sqrt(2)
    net = 1 - step(0.0010, 0.0021, line)
    edge = (1 - step(0.0004, 0.0010, np.abs(line - 0.0042))) * 0.45
    x, y = (np.mod(a, 1) - 0.5) * mesh, (np.mod(b, 1) - 0.5) * mesh
    flower = 1 - step(-0.0006, 0.0006, np.hypot(x, y) - 0.0062 * (0.62 + 0.38 * np.abs(np.cos(2 * np.arctan2(y, x)))))
    weave = threads(slab, 0.0009)
    slab.height = 0.5 + 0.10 * weave - 0.25 * net + 0.12 * flower
    slab.gloss = np.clip(0.55 + 0.2 * flower - 0.4 * net, 0, 1)
    rgb = shade(np.broadcast_to(colour("b8965a"), (*slab.u.shape, 3)), 0.05 * weave + 0.05 * slab.field(0.08, 0.002, 1.4))
    return mix(mix(rgb, colour("5c4322"), np.maximum(net, edge) * 0.75), colour("d2b377"), flower * 0.6)


def palmettes(pixels):
    """Large palmettes in half drop as a 0..1 mask, points up."""
    motif = Carving(pixels, 1.0)
    for y, size, spread in ((0.22, 0.17, 62), (0.30, 0.21, 50), (0.38, 0.23, 34)):
        for side in (-1, 1):
            acanthus(motif, np.array([0.5 + side * 0.012, y]), 90 - side * spread, size, side * 48, 1.0, 5)
    acanthus(motif, np.array([0.5, 0.36]), 90, 0.24, 0, 1.0, 6)
    for side in (-1, 1):
        stem = bezier(((0.5, 0.10), (0.5 + side * 0.30, 0.16), (0.5 + side * 0.30, 0.52), (0.5 + side * 0.03, 0.68)), 24)
        motif.stroke(stem, np.full(24, 0.0085), 1.0)
        motif.stroke([(0.5 + side * 0.205, 0.50), (0.5 + side * 0.222, 0.525), (0.5 + side * 0.205, 0.55)], [0.012, 0.026, 0.012], 1.0)
        for y, size, direction, curl in ((0.20, 0.15, 5, -70), (0.38, 0.17, 25, -75), (0.55, 0.18, 60, -80), (0.62, 0.12, 95, 60)):
            foot = np.array([0.5 + side * float(np.interp(y, stem[:, 1], np.abs(stem[:, 0] - 0.5))), y])
            acanthus(motif, foot, direction if side > 0 else 180 - direction, size, side * curl, 1.0, 5)
    motif.stroke([(0.5, 0.67), (0.5, 0.70), (0.5, 0.74)], [0.016, 0.034, 0.008], 1.0)
    drawn = np.maximum(motif.height, np.roll(motif.height, (pixels // 2, pixels // 2), axis=(0, 1)))
    folds = step(0.03, 0.12, ndimage.gaussian_filter(drawn, pixels / 220, mode="wrap") - drawn)
    return ndimage.gaussian_filter(step(0.02, 0.10, drawn) * (1 - 0.8 * folds), 0.8, mode="wrap")


def damask(slab, pattern, ground, figure, pitch):
    """Woven figure, matt against the satin ground."""
    weave = threads(slab, pitch)
    slab.height = 0.5 + 0.08 * weave - 0.10 * pattern
    slab.gloss = np.clip(0.75 - 0.6 * pattern + 0.1 * slab.field(0.05, 0.002, 1.4), 0, 1)
    satin = shade(np.broadcast_to(colour(ground), (*slab.u.shape, 3)), 0.05 * weave + 0.04 * slab.field(0.10, 0.003, 1.5))
    return mix(satin, shade(colour(figure) * np.ones_like(satin), 0.10 * weave), pattern * 0.85)


def damask_crimson(slab):
    return damask(slab, palmettes(slab.pixels), "a03046", "611a2a", 0.0008)


def damask_grey_green(slab):
    """Lectern cloth: pale grey-green damask with a small dense figure, two repeats in the tile."""
    return damask(slab, np.tile(palmettes(slab.pixels // 2), (2, 2)), "b3bbb0", "7f8d84", 0.0032)


def leaf_green(slab):
    """Glossy leaf blade: fine parallel veins along V, slightly paler between them."""
    count = round(slab.size / 0.0050)
    sway = 0.0006 * slab.field(0.08, 0.02, 2.0, 2.0, 90)
    ridge = np.abs(np.mod((slab.u + sway) / slab.size * count, 1) - 0.5) * 2
    vein = step(0.80, 0.98, ridge)
    slab.height = 0.5 + 0.35 * (1 - ridge**2) + 0.03 * slab.field(0.004, 0.0006, 1.0)
    slab.gloss = np.clip(0.80 - 0.25 * vein - 0.15 * step(0.5, 2.5, slab.field(0.04, 0.002, 1.4)), 0, 1)
    rgb = ramp(slab.field(0.05, 0.002, 1.5, 2.0, 90), (-2.5, "224426"), (0.0, "284b28"), (2.5, "33582f"))
    return mix(rgb, colour("4a6d40"), vein * 0.45)


def petal(slab, dark, middle, light, vein, veining=0.35):
    """Soft matt petal: fine veins along V that fan a little, slow change of tone."""
    count = round(slab.size / 0.0032)
    sway = 0.0010 * slab.field(0.06, 0.012, 2.0, 2.2, 90)
    ridge = np.abs(np.mod((slab.u + sway) / slab.size * count, 1) - 0.5) * 2
    slab.height = 0.5 + 0.25 * (1 - ridge**2) + 0.06 * slab.field(0.003, 0.0005, 1.0)
    rgb = ramp(slab.field(0.05, 0.002, 1.6, 1.8, 90), (-2.4, dark), (0.0, middle), (2.4, light))
    return mix(rgb, colour(vein), step(0.70, 0.98, ridge) * veining)


def petal_yellow(slab):
    return petal(slab, "cdb02c", "dfc740", "ecdb68", "b99a22")


def petal_red(slab):
    return petal(slab, "8d1420", "ad2230", "c23a44", "740d18")


def rose_blue(slab):
    return petal(slab, "465869", "566a7c", "6b7f90", "3b4b5a", 0.30)


def leaf_dry_gold(slab):
    """Dried laurel leaf with thin gold paint: wrinkles and veins along V, olive brown where the gold is gone."""
    count = round(slab.size / 0.0060)
    sway = 0.0012 * slab.field(0.05, 0.008, 1.9, 1.8, 90)
    ridge = np.abs(np.mod((slab.u + sway) / slab.size * count, 1) - 0.5) * 2
    wrinkles = slab.field(0.012, 0.0008, 1.3, 3.0, 90)
    slab.height = np.clip(0.5 + 0.20 * (1 - ridge**2) + 0.11 * wrinkles, 0, 1)
    bare = step(0.5, 1.9, 0.8 * slab.field(0.030, 0.0008, 1.3, 1.6, 90) - 0.5 * wrinkles)
    slab.gloss = np.clip(0.85 - 0.7 * bare, 0, 1)
    rgb = ramp(slab.field(0.05, 0.002, 1.5, 1.6, 90), (-2.4, "94773a"), (0.0, "ad8d4a"), (2.4, "c4a562"))
    rgb = mix(rgb, colour("8a6c34"), step(0.72, 0.98, ridge) * 0.45)
    return mix(rgb, colour("5f4c28"), bare * 0.65)


def carpet_grey(slab):
    """Short looped pile in rows of 4 mm, mixed grey yarn, a little trodden."""
    count = round(slab.size / 0.0040)
    u, v = slab.u + 0.0005 * slab.field(0.02, 0.002, 1.4), slab.v + 0.0005 * slab.field(0.02, 0.002, 1.4)
    row = np.floor(v / slab.size * count).astype(int) % count
    along = u / slab.size * count + 0.5 * (row % 2)
    column = np.floor(along).astype(int) % count
    tuft = np.hypot(np.mod(along, 1) - 0.5, np.mod(v / slab.size * count, 1) - 0.5)
    slab.height = np.clip(1 - 1.5 * tuft**2 - 0.10 * np.abs(slab.field(0.0015, slope=0.6)), 0, 1)
    yarn = slab.random.normal(0, 1, (count, count))[row, column]
    rgb = ramp(yarn, (-2.2, "6b6c6c"), (0.0, "808181"), (2.2, "979796"))
    rgb = shade(rgb, 0.05 * slab.field(0.15, 0.01, 1.5) + 0.04 * slab.field(0.002, slope=0.5))
    slab.gloss = np.full_like(tuft, 0.2)
    return shade(rgb, -0.50 * step(0.38, 0.68, tuft))


def wood_polychrome(slab):
    """Old flesh paint on carved wood: yellow-brown, craquelure along the grain, brown stains and a few losses."""
    rgb = ramp(slab.field(0.20, 0.003, 1.6, 1.5, 90), (-2.5, "8f7040"), (0.0, "ab8950"), (2.5, "bf9f66"))
    stains = step(0.3, 2.4, slab.field(0.15, 0.002, 1.5, 1.8, 90))
    rgb = mix(rgb, colour("5f4326"), stains * 0.60)
    bend = slab.bend(0.05, 0.0025)
    fine = slab.cracks(0.011, 0.0004, 0.75, 1.7, 90, bend)
    long = slab.cracks(0.045, 0.0007, 0.50, 3.5, 90, bend)
    rgb = mix(rgb, colour("3c2a18"), np.maximum(fine * 0.45, long * 0.80))
    lost = step(2.15, 2.35, 0.8 * slab.field(0.05, 0.001, 1.4, 1.5, 90) + 0.6 * slab.field(0.012, slope=1.0))
    rgb = mix(rgb, colour("6b4a2c"), lost * 0.85)
    slab.height = 0.5 - 0.25 * fine - 0.45 * long - 0.50 * lost + 0.06 * slab.field(0.02, 0.001, 1.4, 4, 90)
    slab.gloss = np.clip(0.75 - 0.4 * stains - 0.5 * lost - 0.3 * long, 0, 1)
    return rgb


def belt_blue(slab):
    """Navy webbing of the barrier belts: tight ribs along U, crossed by the weft."""
    ribs = np.sin(2 * np.pi * slab.v / slab.size * round(slab.size / 0.0016))
    weft = np.sin(2 * np.pi * slab.u / slab.size * round(slab.size / 0.0010) + np.pi * (ribs > 0))
    slab.height = 0.5 + 0.30 * ribs + 0.12 * weft
    slab.gloss = np.clip(0.55 + 0.25 * ribs, 0, 1)
    return shade(np.broadcast_to(colour("1f2f58"), (*slab.u.shape, 3)), 0.16 * ribs + 0.07 * weft + 0.03 * slab.field(0.05, 0.002, 1.3))


def felt_green(slab):
    """Dark green felt of the notice boards: matted short fibres."""
    fibres = np.max([slab.field(0.0024, 0.0004, 0.5, 4, angle) for angle in (0, 36, 72, 108, 144)], axis=0)
    slab.height = 0.5 + 0.10 * fibres
    rgb = ramp(fibres, (-0.5, "22452f"), (1.2, "264b37"), (3.4, "31573f"))
    return shade(rgb, 0.03 * slab.field(0.10, 0.004, 1.5))


def panel_wine(slab):
    """Wine-red laminated board of the desks: even colour, fine satin grain."""
    slab.gloss = np.clip(0.6 + 0.12 * slab.field(0.08, 0.002, 1.4), 0, 1)
    return shade(np.broadcast_to(colour("641b27"), (*slab.u.shape, 3)), 0.012 * slab.field(0.004, slope=0.5) + 0.015 * slab.field(0.20, 0.01, 1.6))


def painted_metal(slab, code):
    """Sprayed paint: faint orange peel, a little dust."""
    slab.height = 0.5 + 0.10 * slab.field(0.004, 0.0012, 1.2)
    dust = step(0.6, 2.8, slab.field(0.08, 0.002, 1.4))
    slab.gloss = np.clip(0.80 - 0.30 * dust, 0, 1)
    return mix(shade(np.broadcast_to(colour(code), (*slab.u.shape, 3)), 0.015 * slab.field(0.10, 0.01, 1.6)), colour("8f8a80"), dust * 0.05)


def paint_red(slab):
    return painted_metal(slab, "a81c1c")


def paint_blue(slab):
    return painted_metal(slab, "1c4486")


def plastic_green(slab):
    return painted_metal(slab, "1f4a38")


def paint_grey(slab):
    return painted_metal(slab, "8b8e90")


def plastic_white(slab):
    """Matt off-white plastic or painted board."""
    slab.height = 0.5 + 0.10 * slab.field(0.0035, 0.0012, 1.0)
    dust = step(0.6, 2.8, slab.field(0.08, 0.002, 1.4))
    slab.gloss = np.clip(0.60 - 0.25 * dust, 0, 1)
    rgb = shade(np.broadcast_to(colour("e9e7e1"), (*slab.u.shape, 3)), 0.006 * slab.field(0.10, 0.01, 1.6))
    return mix(rgb, colour("b9b2a4"), dust * 0.06)


def lamp_lens(slab):
    return ramp(slab.field(0.05, 0.002, 1.5), (-2.5, "dedcd4"), (0.0, "e6e4dc"), (2.5, "eceae3"))


def gilt_wood(slab):
    """Gold leaf in overlapping squares of about 80 mm on red bole; the metal is rubbed off along ridges and cracks."""
    wobble = [slab.field(0.05, 0.002, 1.7) * 0.0012 for _ in range(2)]
    count = round(slab.size / 0.075)
    leaf = slab.size / count
    row = np.floor((slab.v + wobble[0]) / leaf)
    column = (slab.u + wobble[1]) / leaf + 0.37 * np.mod(row, count)
    ids = (np.mod(row, count) * count + np.mod(np.floor(column), count)).astype(int)
    seam_u = np.mod(column, 1) * leaf
    seam_v = np.mod((slab.v + wobble[0]) / leaf, 1) * leaf
    overlap = 1 - step(0.0015, 0.0040, np.minimum(seam_u, seam_v))
    tint = slab.random.normal(0, 0.035, count * count)[ids]
    gold = ramp(slab.field(0.06, 0.001, 1.3), (-2.5, "c49645"), (0.0, "dcb05c"), (2.5, "ebc67a"))
    gold = shade(gold, tint + overlap * 0.05)
    cracks = slab.cracks(0.022, 0.0007, 0.55, 1.4, 90, slab.bend(0.05, 0.004)) * step(-0.2, 1.4, slab.field(0.10, 0.01, 1.7))
    rub = 0.55 * slab.field(0.10, 0.002, 1.35, 1.6, 0) + 0.45 * slab.field(0.012, slope=1.0)
    worn = np.maximum(step(1.25, 1.75, rub), cracks * 0.8)
    bole = ramp(slab.field(0.03, 0.001, 1.2), (-2.5, "5a2217"), (0.0, "7a3322"), (2.5, "94492f"))
    rgb = mix(gold, bole, worn * 0.92)
    dirt = step(0.6, 2.6, slab.field(0.09, 0.002, 1.4))
    slab.height = 0.5 + 0.18 * overlap - 0.45 * worn + 0.06 * slab.field(0.008, slope=1.2, stretch=3)
    slab.gloss = np.clip(1 - worn * 0.9 - dirt * 0.10, 0, 1)
    return mix(rgb, colour("4e3a22"), dirt * 0.22)


class Carving:
    """Height field of a carved band that repeats along U. Lengths are band heights, v runs upwards from 0 to 1."""

    def __init__(self, width, aspect):
        self.rows, self.columns = round(width / aspect), width
        self.length, self.pixel = aspect, aspect / width
        self.x, self.y = np.meshgrid((np.arange(width) + 0.5) * self.pixel, 1 - (np.arange(self.rows) + 0.5) / self.rows)
        self.height = np.zeros_like(self.x)

    def around(self, x):
        """Horizontal distance to x, measured around the repeat."""
        return np.mod(self.x - x + self.length / 2, self.length) - self.length / 2

    def raise_to(self, height):
        self.height = np.maximum(self.height, height)

    def bar(self, low, high, height):
        """Rounded horizontal moulding."""
        t = np.clip((self.y - low) / (high - low), 0, 1)
        self.raise_to(height * np.sqrt(np.clip(1 - (2 * t - 1) ** 2, 0, 1)) * ((self.y > low) & (self.y < high)))

    def stroke(self, points, radii, height, base=0.0, ridge=0.0):
        """Tapered round ribbon through the points; ridge > 0 sharpens it to a crest."""
        points, radii = np.asarray(points, float), np.asarray(radii, float)
        lengths = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(points, axis=0), axis=1))])
        steps = max(int(lengths[-1] / (self.pixel * 1.5)), 2)
        at = np.linspace(0, lengths[-1], steps)
        xs, ys, rs = np.interp(at, lengths, points[:, 0]), np.interp(at, lengths, points[:, 1]), np.interp(at, lengths, radii)
        for x, y, r in zip(xs, ys, rs):
            if r < self.pixel * 0.5:
                continue
            reach = int(r / self.pixel) + 1
            row, column = int((1 - y) * self.rows), int(x / self.pixel)
            rows = np.arange(max(row - reach, 0), min(row + reach + 1, self.rows))
            columns = np.arange(column - reach, column + reach + 1)
            if len(rows) == 0:
                continue
            dy = (1 - (rows + 0.5) / self.rows - y)[:, None]
            dx = ((columns + 0.5) * self.pixel - x)[None, :]
            t = np.clip(1 - (dx**2 + dy**2) / r**2, 0, 1)
            dome = np.sqrt(t) * (1 - ridge) + (1 - np.sqrt(1 - t)) * ridge
            cell = np.ix_(rows, np.mod(columns, self.columns))
            self.height[cell] = np.maximum(self.height[cell], (base + height * (r / rs.max()) ** 0.5 * dome) * (t > 0))


def bezier(points, count=16):
    a, b, c, d = (np.asarray(p, float) for p in points)
    t = np.linspace(0, 1, count)[:, None]
    return (1 - t) ** 3 * a + 3 * (1 - t) ** 2 * t * b + 3 * (1 - t) * t**2 * c + t**3 * d


def turned(vector, degrees):
    a = np.radians(degrees)
    return np.array([vector[0] * np.cos(a) - vector[1] * np.sin(a), vector[0] * np.sin(a) + vector[1] * np.cos(a)])


def acanthus(carving, foot, direction, length, curl, height, lobes=5, base=0.0):
    """Leaf with a bent midrib and pointed lobes on both sides. direction in degrees, curl = bend of the midrib in degrees."""
    along = turned((1, 0), direction)
    tip = foot + turned(along, curl * 0.6) * length
    rib = bezier((foot, foot + along * length * 0.4, tip - turned(along, curl) * length * 0.35, tip), 24)
    heading = np.gradient(rib, axis=0)
    for k in range(lobes):
        at = int(2 + 19 * k / lobes)
        ahead = heading[at] / np.linalg.norm(heading[at])
        size = length * 0.42 * np.sin(np.pi * (0.30 + 0.62 * k / lobes)) ** 0.8
        for side in (-1, 1):
            end = rib[at] + turned(ahead, side * 42) * size
            lobe = bezier((rib[at], rib[at] + turned(ahead, side * 62) * size * 0.45, end - ahead * size * 0.30, end), 12)
            carving.stroke(lobe, size * np.array([0.12, 0.16, 0.19, 0.20, 0.20, 0.19, 0.17, 0.15, 0.12, 0.08, 0.05, 0.02]), height * 0.8, base, 0.45)
    carving.stroke(rib, length * np.concatenate([np.linspace(0.04, 0.075, 6), np.linspace(0.075, 0.02, len(rib) - 6)]), height, base, 0.2)


def egg_and_dart(aspect, width):
    """Four eggs in their husks with darts between them, over a bead-and-reel."""
    band = Carving(width, aspect)
    pitch = aspect / 4
    band.bar(0.93, 1.0, 0.62)
    band.bar(0.215, 0.255, 0.30)
    for k in range(4):
        x, y = band.around((k + 0.5) * pitch) / pitch, (band.y - 0.60) / 0.33
        narrow = 1 - 0.20 * np.clip(-y, 0, 1.2) ** 1.5
        inner = np.hypot(x / (0.255 * narrow), y)
        band.raise_to(0.95 * np.sqrt(np.clip(1 - inner**2, 0, 1)) ** 0.8)
        husk = np.hypot(x / (0.375 * narrow), (y + 0.03) / 1.10)
        for at, half, crest in ((0.99, 0.085, 0.66), (0.835, 0.055, 0.46)):
            band.raise_to(crest * np.sqrt(np.clip(1 - ((husk - at) / half) ** 2, 0, 1)) * (y < 0.98))
        side = np.abs(band.around(k * pitch)) / pitch
        shaft = np.clip(1 - side / 0.034, 0, 1) * ((band.y > 0.30) & (band.y < 0.93))
        head = np.clip(1 - side / (0.020 + 0.100 * np.clip((band.y - 0.26) / 0.19, 0, 1) * (band.y < 0.45)), 0, 1) * ((band.y > 0.26) & (band.y < 0.45))
        band.raise_to(0.62 * np.maximum(shaft, head))
        for j in range(2):
            bead = (k + 0.25 + 0.5 * j) * pitch
            across, up = band.around(bead) / pitch, (band.y - 0.11) / 0.085
            band.raise_to(0.66 * np.sqrt(np.clip(1 - (across / 0.15) ** 2 - up**2, 0, 1)))
            for reel in (-0.215, -0.285):
                offset = band.around(bead + reel * pitch) / pitch
                band.raise_to(0.50 * np.sqrt(np.clip(1 - (offset / 0.026) ** 2, 0, 1)) * np.sqrt(np.clip(1 - (up / 0.95) ** 2, 0, 1)))
    return band


def leaf_row(aspect, width):
    """Upright acanthus leaves with plain tongues between them, under a fillet."""
    band = Carving(width, aspect)
    count = 6
    pitch = aspect / count
    band.bar(0.94, 1.0, 0.60)
    band.bar(0.0, 0.06, 0.55)
    for k in range(count):
        x = (k + 0.5) * pitch
        tongue = [(x + pitch / 2, y) for y in np.linspace(0.10, 0.84, 12)]
        band.stroke(tongue, pitch * np.array([0.10, 0.12, 0.14, 0.15, 0.16, 0.17, 0.17, 0.16, 0.14, 0.11, 0.07, 0.03]), 0.42, 0.0, 0.2)
        body = [(x, y) for y in np.linspace(0.08, 0.80, 10)]
        band.stroke(body, pitch * np.array([0.14, 0.18, 0.22, 0.25, 0.27, 0.27, 0.24, 0.19, 0.14, 0.08]), 0.38)
        for y, size, turn in ((0.12, 0.23, 62), (0.23, 0.27, 56), (0.34, 0.29, 50), (0.45, 0.28, 44), (0.56, 0.24, 37), (0.66, 0.18, 28)):
            for side in (-1, 1):
                start, ahead = np.array([x + side * 0.03 * pitch, y]), turned((0, 1), -side * turn)
                end = start + ahead * size
                lobe = bezier((start, start + turned(ahead, -side * 25) * size * 0.45, end - turned(ahead, side * 30) * size * 0.35, end), 10)
                band.stroke(lobe, size * np.array([0.12, 0.15, 0.17, 0.18, 0.18, 0.17, 0.15, 0.12, 0.08, 0.03]), 0.38, 0.28, 0.5)
        band.stroke([(x, y) for y in np.linspace(0.08, 0.84, 10)], pitch * np.linspace(0.065, 0.04, 10), 0.30, 0.45, 0.3)
        band.stroke([(x - 0.13 * pitch, 0.84), (x, 0.875), (x + 0.13 * pitch, 0.84)], pitch * np.array([0.05, 0.12, 0.05]), 0.42, 0.45)
    return band


def scroll_band(aspect, width):
    """Dense acanthus scroll: four volutes that turn alternately, overlapping leaves and a flower in each eye."""
    band = Carving(width, aspect)
    rx, ry = aspect / 8, 0.34
    for k in range(4):
        for x, y, direction, curl in ((0.0, 0.04, 78, 50), (0.0, 0.96, -78, -50), (0.5, 0.02, 65, -60), (0.5, 0.98, -65, 60), (0.25, 0.10, 20, 60), (0.75, 0.90, 200, 60)):
            acanthus(band, np.array([(k + x) * aspect / 4, y]), direction, 0.32, curl, 0.36, 5)
    for k in range(4):
        centre, flip = np.array([(k + 0.5) * aspect / 4, 0.5]), 1 if k % 2 == 0 else -1
        angles = np.radians(np.linspace(-180, 520, 150))
        shrink = np.clip(1 - np.maximum(angles, 0) / np.radians(520) * 0.72, 0.2, 1)
        spiral = centre + np.stack([rx * shrink * np.cos(angles), flip * ry * shrink * np.sin(angles)], axis=1)
        for at, size, lean, curl, height, base in SPROUTS_BELOW:
            sprout(band, spiral, at, size, flip * lean, flip * curl, height, base)
        band.stroke(spiral, 0.030 * (0.35 + 0.65 * shrink), 0.66, 0.0, 0.1)
        for at, size, lean, curl, height, base in SPROUTS_ABOVE:
            sprout(band, spiral, at, size, flip * lean, flip * curl, height, base)
        for petal in range(7):
            out = turned((1, 0), 360 / 7 * petal + 15)
            band.stroke([centre + out * 0.03, centre + out * 0.066, centre + out * 0.108], [0.024, 0.036, 0.016], 0.60, 0.25, 0.15)
        band.stroke([centre, centre + 0.002], [0.036, 0.036], 0.75, 0.25)
    return band


# Leaves on the spiral: point index, length, lean from the stem and curl in degrees, height, base.
SPROUTS_BELOW = [(at, size, 46, -30, 0.40, 0.16) for at, size in ((20, 0.25), (47, 0.24), (74, 0.21), (100, 0.16), (122, 0.12))]
SPROUTS_ABOVE = [(at, size, -26, 62, 0.52, 0.32) for at, size in ((4, 0.40), (30, 0.38), (56, 0.36), (80, 0.30), (102, 0.23), (122, 0.17))]


def sprout(band, spiral, at, size, lean, curl, height, base):
    ahead = spiral[at + 1] - spiral[at - 1]
    acanthus(band, spiral[at], np.degrees(np.arctan2(ahead[1], ahead[0])) + lean, size, curl, height, 6, base)


CARVINGS = {"ornament_egg_dart": egg_and_dart, "ornament_leaf": leaf_row, "relief_scroll_green": scroll_band}


def make_carving(name, spec):
    """White marble band; with a ground, only the relief is white and the flat parts show that material."""
    band = CARVINGS[name](spec["aspect"], spec["pixels"])
    slab = Slab(spec["size"], spec["pixels"], spec["seed"])
    crop = lambda layer: layer[: band.rows]
    height = ndimage.gaussian_filter(band.height, 0.9, mode=("nearest", "wrap"))
    wear = crop(slab.field(0.05, 0.002, 1.3))
    height = height + 0.004 * wear
    around = ndimage.gaussian_filter(height, spec["pixels"] / 90, mode=("nearest", "wrap"))
    cavity = np.clip((height - around) * 1.5 + 1.0, 0.45, 1.06)
    rgb = ramp(crop(slab.field(0.4, 0.004, 1.6)), (-2.5, "c3bbad"), (0.0, "d3ccbf"), (2.5, "dfd9cd"))
    rgb = mix(rgb, colour("9c8b74"), step(0.95, 0.55, cavity) * 0.55)
    if "ground" in spec:
        ground = Image.open(TEXTURES / "pbr" / f"{spec['ground']}_albedo.jpg").convert("RGB").resize((spec["pixels"],) * 2, Image.LANCZOS)
        shadow = 1 - 0.45 * step(0.02, 0.25, around)
        rgb = mix(np.asarray(ground, np.float32)[: band.rows] / 255 * shadow[..., None], rgb, step(0.03, 0.09, band.height))
    albedo = np.clip(rgb * cavity[..., None], 0, 1)
    if "mean" in spec:
        albedo = tone(albedo, spec["mean"])
    low, high = spec["rough"]
    rough = np.clip(high - (high - low) * step(0.6, 1.05, cavity) + 0.03 * wear, 0, 1)
    if "ground" in spec:
        rough = np.where(band.height < 0.05, 0.26, rough)
    pixel = spec["size"] / spec["pixels"]
    dy, dx = np.gradient(np.pad(height * spec["relief"], ((0, 0), (1, 1)), mode="wrap"), pixel)
    normal = np.stack([-dx, dy, np.ones_like(dx)], axis=2)[:, 1:-1]
    return albedo, normal / np.linalg.norm(normal, axis=2, keepdims=True) * 0.5 + 0.5, rough


def download(url, name):
    target = DOWNLOADS / name
    if not target.exists():
        target.parent.mkdir(parents=True, exist_ok=True)
        request = urllib.request.Request(url, headers={"User-Agent": "asset-fetch/1.0"})
        with urllib.request.urlopen(request, timeout=300) as reply:
            target.write_bytes(reply.read())
    return target


def source_url(spec):
    if spec["library"] == "ambientCG":
        return f"https://ambientcg.com/get?file={spec['asset']}_2K-JPG.zip"
    return f"https://dl.polyhaven.org/file/ph-assets/Textures/jpg/2k/{spec['asset']}/{spec['asset']}_diff_2k.jpg"


def resize_tile(image, pixels):
    """Scale to a square with the opposite edge as border, so that the result still repeats."""
    border = 32
    source = np.asarray(image)
    padded = np.pad(source, [(border, border)] * 2 + [(0, 0)] * (source.ndim - 2), mode="wrap")
    height, width = source.shape[:2]
    box = (border, border, border + width, border + height)
    return np.asarray(Image.fromarray(padded).resize((pixels, pixels), Image.LANCZOS, box=box), np.float32) / 255


def photo_map(spec, kind):
    asset, url = spec["asset"], source_url(spec)
    if spec["library"] == "ambientCG":
        member = {"diff": "Color", "nor_gl": "NormalGL", "rough": "Roughness"}[kind]
        with zipfile.ZipFile(download(url, f"{asset}/{asset}.zip")) as archive:
            data = io.BytesIO(archive.read(f"{asset}_2K-JPG_{member}.jpg"))
    else:
        data = download(url.replace("_diff_", f"_{kind}_"), f"{asset}/{asset}_{kind}_2k.jpg")
    image = Image.open(data)
    if image.mode.startswith("I"):
        grey = np.asarray(image, np.float32)
        image = Image.fromarray((grey / max(grey.max(), 1) * 255).astype(np.uint8))
    pixels = resize_tile(image.convert("L" if kind == "rough" else "RGB"), spec["pixels"])
    if spec.get("book_match"):
        pixels = book_matched(pixels, kind)
    return np.ascontiguousarray(np.rot90(pixels)) if spec.get("turn") else pixels


def book_matched(pixels, kind):
    """Upper half and its mirror image, like two veneer leaves opened from one block."""
    leaf = pixels[: len(pixels) // 2]
    mirrored = leaf[::-1].copy()
    if kind == "nor_gl":
        mirrored[..., 1] = 1 - mirrored[..., 1]
    return np.concatenate([leaf, mirrored])


def photo_normal(spec):
    normal = photo_map(spec, "nor_gl") * 2 - 1
    x, y = (-normal[..., 1], normal[..., 0]) if spec.get("turn") else (normal[..., 0], normal[..., 1])
    strength = spec.get("bump", 1.0)
    normal = np.stack([(x - x.mean()) * strength, (y - y.mean()) * strength, np.maximum(normal[..., 2], 0.2)], axis=-1)
    return normal / np.linalg.norm(normal, axis=-1, keepdims=True) * 0.5 + 0.5


def spread_to(layer, low, high):
    a, b = np.percentile(layer, [3, 97])
    return low + (high - low) * np.clip((layer - a) / (b - a + 1e-6), 0, 1)


def wear(slab, albedo, rough, spec):
    """Mix the colour of the metal below into rubbed spots and dull the hollows a little."""
    under = to_srgb(np.array(spec["under"])).astype(np.float32)
    worn = step(*spec["worn"], 0.6 * slab.field(slab.size / 3, 0.001, 1.4) + 0.4 * slab.field(slab.size / 25, slope=1.1))
    dull = step(-0.5, 2.8, slab.field(slab.size / 3, 0.004, 1.7))
    patina = spec.get("patina", 0.22)
    return mix(albedo, under, worn * 0.80 + dull * (1 - worn) * patina), np.clip(rough + worn * 0.14 + dull * 0.36 * patina, 0, 1)


def scratches(slab, strokes, reach):
    """Straight hairlines in random directions, drawn on a torus."""
    canvas = np.zeros((slab.pixels, slab.pixels), np.float32)
    for _ in range(strokes):
        length = slab.random.uniform(0.2, 1.0) * reach / slab.pixel
        t = np.arange(0, length, 0.5)
        a, bend = slab.random.uniform(0, 2 * np.pi), slab.random.normal(0, 0.15 / max(length, 1))
        heading = a + bend * t
        x = np.cumsum(np.cos(heading)) * 0.5 + slab.random.uniform(0, slab.pixels)
        y = np.cumsum(np.sin(heading)) * 0.5 + slab.random.uniform(0, slab.pixels)
        rows, columns = np.floor(y).astype(int) % slab.pixels, np.floor(x).astype(int) % slab.pixels
        canvas[rows, columns] = np.maximum(canvas[rows, columns], np.sin(np.pi * t / length) * slab.random.uniform(0.3, 1.0))
    return ndimage.gaussian_filter(canvas, 0.6, mode="wrap") * 1.6


def make_photo(name, spec):
    slab = Slab(spec["size"], spec["pixels"], spec.get("seed", 1))
    albedo = flatten(photo_map(spec, "diff"), *spec.get("drift", (1 / 6, 0.7)), by_channel=True)
    if "recolour" in spec:
        albedo = mix(albedo, ramp(spread_to(albedo.mean(axis=2), 0, 1), *spec["recolour"]), 0.65)
    albedo = tone(albedo, spec["mean"], spec.get("contrast", 1.0), spec.get("saturation", 1.0))
    rough = spread_to(-albedo.mean(axis=2) if spec.get("dull_pores") else photo_map(spec, "rough"), *spec["rough"])
    if "worn" in spec:
        albedo, rough = wear(slab, albedo, rough, spec)
    if "scratches" in spec:
        lines = scratches(slab, *spec["scratches"])
        albedo, rough = shade(albedo, -0.10 * lines), np.clip(rough + 0.22 * lines, 0, 1)
    return albedo, photo_normal(spec), rough


def make_stone(name, spec):
    slab = Slab(spec["size"], spec["pixels"], spec["seed"])
    albedo = np.clip(globals()[name](slab), 0, 1)
    albedo = flatten(albedo, 1 / 5, spec.get("flatten", 0.5))
    if "mean" in spec:
        albedo = tone(albedo, spec["mean"])
    luma = albedo.mean(axis=2)
    height = getattr(slab, "height", luma)
    dull = 1 - getattr(slab, "gloss", spread_to(luma, 0, 1))
    smudge = step(-1.0, 2.5, slab.field(slab.size / 4, 0.004, 1.5))
    rough = spec["rough"][0] + (spec["rough"][1] - spec["rough"][0]) * (0.65 * dull + 0.35 * smudge)
    return albedo, normal_map(height, spec["relief"], spec["size"]), rough


def make_semidome(name, spec):
    return semidome_mosaic.make_mosaic(download(semidome_mosaic.PHOTO, semidome_mosaic.PHOTO_FILE), spec["seed"], spec["rough"])


def stone(size, seed, rough, relief=0.0001, pixels=2048, **extra):
    return dict(size=size, seed=seed, rough=rough, relief=relief, pixels=pixels, **extra)


def acg(asset, size, mean, rough, pixels=1536, **extra):
    return dict(library="ambientCG", asset=asset, author="Lennart Demes (ambientCG)", size=size, mean=mean, rough=rough, pixels=pixels, **extra)


def haven(asset, author, size, mean, rough, pixels=1536, **extra):
    return dict(library="Poly Haven", asset=asset, author=f"{author} (Poly Haven)", size=size, mean=mean, rough=rough, pixels=pixels, **extra)


def carving(size, aspect, seed, relief, note, **extra):
    note = f"Strip, width / height = {aspect}; repeats along U only, the image height (0..1 in V) fills the band. {note}"
    return dict(size=size, aspect=aspect, seed=seed, relief=relief, rough=(0.42, 0.78), pixels=2048, note=note, **extra)


MATERIALS = {
    "ornament_egg_dart": carving(0.8, 4.0, 71, 0.030, "4 eggs per repeat; the lowest 0.22 of the height is a bead-and-reel.", mean=(0.483, 0.419, 0.330)),
    "ornament_leaf": carving(0.8, 4.0, 72, 0.024, "6 upright leaves per repeat, tips up.", mean=(0.483, 0.419, 0.330)),
    "relief_scroll_green": carving(1.8, 3.6, 73, 0.045, "4 volutes per repeat; verde antico shows in the gaps between the leaves.", ground="marble_green"),
    "statue_marble": stone(2.0, 11, (0.34, 0.56), 0.0002),
    "marble_black": stone(1.5, 12, (0.12, 0.26)),
    "marble_rosso": stone(1.2, 13, (0.16, 0.30)),
    "marble_portasanta": stone(1.6, 14, (0.14, 0.28)),
    "marble_cipollino": stone(2.0, 15, (0.16, 0.32), note="Bands run along U; turn the UVs by 90 degrees for columns."),
    "marble_africano": stone(1.6, 54, (0.13, 0.27)),
    "marble_bardiglio": stone(2.4, 17, (0.24, 0.36), 0.00005, mean=(0.277, 0.343, 0.431), note="Bands and veins run along U."),
    "alabaster_honey": stone(2.0, 118, (0.14, 0.26), 0.00005, mean=(0.690, 0.440, 0.205), note="Lines run along U."),
    "alabaster_rose": stone(1.0, 119, (0.14, 0.26), 0.00005, mean=(0.500, 0.265, 0.168), note="Bands run along U."),
    "marble_veined_blue": stone(2.0, 120, (0.16, 0.30), 0.00005, mean=(0.665, 0.625, 0.535), note="Veins run along U."),
    "travertine": stone(1.5, 121, (0.42, 0.80), 0.0022, mean=(0.600, 0.500, 0.355), note="Beds run along U."),
    "marble_grey_veined": stone(2.0, 109, (0.26, 0.40), 0.00005, note="Veins run along U."),
    "marble_cornice": stone(3.0, 112, (0.42, 0.72), 0.0012, mean=(0.555, 0.482, 0.373)),
    "marble_bigio": stone(2.0, 97, (0.30, 0.44), 0.0001, mean=(0.108, 0.108, 0.112), note="Flecks stand upright along V."),
    "marble_fior_pesco": stone(1.6, 18, (0.14, 0.27)),
    "jasper_sicilian": stone(1.2, 54, (0.10, 0.22)),
    "attic_scagliola": stone(2.4, 61, (0.20, 0.36)),
    "marble_giallo_pale": stone(2.4, 91, (0.20, 0.34), mean=(0.660, 0.545, 0.345)),
    "marble_giallo_dark": stone(1.2, 94, (0.26, 0.44), mean=(0.240, 0.152, 0.092)),
    "glass_leaded": stone(1.08, 95, (0.08, 0.42), 0.0020, 1536, flatten=0, note="Diamonds 0.18 m wide along U and 0.27 m high along V."),
    "porphyry_plain": stone(1.2, 96, (0.19, 0.31), mean=(0.104, 0.037, 0.043)),
    "bronze_door": stone(1.5, 92, (0.32, 0.62), 0.0008, 1536, metallic=0.8, mean=(0.0275, 0.0305, 0.0285)),
    "marble_giallo_shaft": stone(2.4, 69, (0.18, 0.32), mean=(0.608, 0.408, 0.228), note="Veins run along V."),
    "brick_yellow": stone(2.0, 70, (0.78, 0.94), 0.004, mean=(0.307, 0.184, 0.090), note="31 courses per repeat, like brick_roman."),
    "marble_giallo_senese": stone(2.0, 65, (0.18, 0.32), mean=(0.515, 0.270, 0.080), note="Streaks run along U."),
    "marble_giallo_rosa": stone(2.0, 66, (0.18, 0.32), mean=(0.515, 0.223, 0.107), note="Brown bands run along U."),
    "granite_floor": stone(0.8, 67, (0.20, 0.34), 0.0001, 1536, mean=(0.141, 0.150, 0.162)),
    "marble_pavonazzetto": stone(3.0, 111, (0.14, 0.26), mean=(0.722, 0.691, 0.620)),
    "marble_pavonazzetto_shaft": stone(2.4, 62, (0.18, 0.32), mean=(0.500, 0.370, 0.252), note="Veins run along V."),
    "granite_centre": stone(0.8, 63, (0.20, 0.36), 0.0001, 1536, mean=(0.158, 0.123, 0.115)),
    "mosaic_semidome": dict(
        size=semidome_mosaic.WIDTH,
        aspect=semidome_mosaic.WIDTH / semidome_mosaic.HEIGHT,
        seed=64,
        rough=(0.24, 0.50),
        metallic=0.5,
        repeats=False,
        source="https://commons.wikimedia.org/wiki/File:Pantheon_gold_mosaic_ceiling.jpg",
        author="Wilfredo Rodriguez (Wilfredor)",
        note="One picture of the whole semidome, not tileable. In 0..1 UVs: 0.5 + x / size_m, 0.5 + y * aspect / size_m, where (x, y) is the "
        "equidistant projection of scripts/semidome_mosaic.py. Use it through semidome() of parts/interior_lower.py.",
    ),
    "marble_africano_panel": stone(2.0, 90, (0.14, 0.30)),
    "marble_breccia_dark": stone(1.2, 105, (0.13, 0.26)),
    "marble_breccia_violet": stone(1.6, 68, (0.16, 0.30), mean=(0.150, 0.127, 0.141)),
    "marble_green_grey": stone(1.8, 93, (0.26, 0.42), mean=(0.166, 0.212, 0.180)),
    "moire_ochre": stone(0.96, 81, (0.52, 0.78), 0.0004, 1536, mean=(0.55, 0.33, 0.12), note="Webs of 0.12 m hang along V."),
    "damask_gold": stone(0.30, 82, (0.70, 0.90), 0.0003, 1536, mean=(0.45, 0.30, 0.10), flatten=0),
    "damask_crimson": stone(0.40, 83, (0.42, 0.78), 0.0002, 1536, mean=(0.30, 0.03, 0.06), flatten=0, note="Palmettes point up along V."),
    "wood_polychrome": stone(0.60, 84, (0.38, 0.62), 0.0005, 1536, mean=(0.42, 0.29, 0.12), note="Grain and cracks run along V."),
    "belt_blue": stone(0.10, 98, (0.52, 0.74), 0.00025, 1024, flatten=0, mean=(0.0150, 0.0275, 0.0960), note="Ribs run along U."),
    "felt_green": stone(0.20, 99, (0.86, 0.97), 0.0003, 1024),
    "panel_wine": stone(0.60, 100, (0.30, 0.46), 0.00002, 1024),
    "paint_red": stone(0.20, 101, (0.26, 0.46), 0.00004, 512),
    "paint_blue": stone(0.20, 102, (0.26, 0.46), 0.00004, 512),
    "petal_yellow": stone(0.12, 113, (0.42, 0.60), 0.00012, 512, note="Veins run along V."),
    "petal_red": stone(0.12, 114, (0.48, 0.68), 0.00012, 512, note="Veins run along V."),
    "rose_blue": stone(0.12, 115, (0.55, 0.75), 0.00012, 512, note="Veins run along V."),
    "leaf_dry_gold": stone(0.10, 116, (0.34, 0.66), 0.00060, 512, metallic=0.4, note="Veins run along V."),
    "carpet_grey": stone(0.256, 117, (0.88, 0.98), 0.0016, 512),
    "leaf_green": stone(0.12, 106, (0.18, 0.40), 0.00035, 512, note="Veins run along V."),
    "damask_grey_green": stone(0.40, 107, (0.50, 0.82), 0.0002, 512, flatten=0, note="Palmettes point up along V, 0.2 m repeat."),
    "plastic_green": stone(0.20, 108, (0.30, 0.50), 0.00004, 512),
    "plastic_white": stone(0.20, 104, (0.36, 0.56), 0.00004, 512),
    "paint_grey": stone(0.20, 103, (0.32, 0.52), 0.00004, 512),
    "wax": stone(0.3, 20, (0.34, 0.50), 0.0003, 1536),
    "paper_print": stone(0.4, 21, (0.78, 0.92), 0.00004, 1536),
    "lamp_lens": stone(0.2, 22, (0.10, 0.20), 0.00002, 1536),
    "iron_dark": stone(0.5, 24, (0.34, 0.66), 0.0006, 1536, metallic=1.0),
    "gilt_wood": stone(0.6, 23, (0.24, 0.62), 0.0004, 2048, metallic=1.0),
    "stucco_white": haven("white_stucco", "Amal Kumar", 2.0, (0.70, 0.665, 0.60), (0.70, 0.88)),
    "terracotta_aged": haven("red_plaster_weathered", "Amal Kumar", 1.2, (0.37, 0.185, 0.115), (0.74, 0.92), saturation=0.8),
    "wood_oak": haven("oak_veneer_01", "Jenelle van Heerden", 1.8, (0.225, 0.118, 0.052), (0.26, 0.42), 2048, turn=True, contrast=1.15, note="Grain runs along U."),
    "velvet_red": haven("velour_velvet", "colormass, Rico Cilliers", 0.28, (0.115, 0.0085, 0.0130), (0.72, 0.95), contrast=1.3),
    "velvet_blue": haven("velour_velvet", "colormass, Rico Cilliers", 0.28, (0.0125, 0.0185, 0.0560), (0.72, 0.95), contrast=1.3, saturation=0.4),
    "linen_white": haven("rough_linen", "colormass, Rico Cilliers", 0.27, (0.72, 0.695, 0.635), (0.80, 0.95), saturation=0.0, bump=1.2),
    "wood_cherry": acg("Wood026", 1.2, (0.170, 0.0375, 0.0118), (0.24, 0.38), 2048, contrast=0.85, saturation=0.45, dull_pores=True, bump=0.6, note="Grain runs along U."),
    "wood_choir": haven("smoked_walnut_veneer", "Jenelle van Heerden", 1.2, (0.212, 0.080, 0.032), (0.27, 0.42), 2048, contrast=0.85, saturation=0.35, book_match=True, note="Grain runs along U; book-matched about V = 0 and V = 0.5."),
    "wood_walnut": acg("Wood027", 1.2, (0.107, 0.0445, 0.0190), (0.28, 0.46), 2048, contrast=1.45, saturation=0.35, dull_pores=True, note="Grain runs along U."),
    "leather_dark": acg("Leather030", 0.45, (0.052, 0.028, 0.018), (0.40, 0.62), drift=(1 / 14, 1.0)),
    "plastic_black": acg("Plastic012A", 0.3, (0.0235, 0.0235, 0.0240), (0.46, 0.62), saturation=0.3),
    "alabaster": acg("Onyx007", 1.2, (0.43, 0.255, 0.112), (0.13, 0.26), 2048, contrast=0.9, bump=0.3, recolour=((0, "5e3517"), (0.25, "94602f"), (0.55, "c39256"), (0.8, "dcb883"), (1, "ead6ae")), note="Bands run along U."),
    "gilt_bronze": acg("Metal007", 0.6, (0.80, 0.53, 0.205), (0.20, 0.38), metallic=1.0, saturation=0.6, contrast=0.5, worn=(1.5, 2.3), under=(0.30, 0.17, 0.08), scratches=(90, 0.05), bump=0.6),
    "gilt_bronze_aged": acg("Metal007", 0.6, (0.408, 0.288, 0.111), (0.37, 0.46), metallic=0.9, saturation=0.35, contrast=0.60, worn=(1.0, 2.6), under=(0.135, 0.108, 0.078), patina=0.60, bump=0.8, seed=5),
    "brass": acg("Metal048B", 0.6, (0.80, 0.585, 0.275), (0.13, 0.27), metallic=1.0, scratches=(420, 0.12), bump=0.7),
    "bronze_dark": acg("Metal008", 0.8, (0.135, 0.083, 0.047), (0.30, 0.50), metallic=1.0, saturation=0.7, contrast=0.9, worn=(1.4, 2.6), under=(0.30, 0.18, 0.09)),
    "steel_brushed": acg("Metal009", 0.5, (0.50, 0.505, 0.51), (0.24, 0.40), metallic=1.0, saturation=0.3, note="Brush lines run along U."),
}


def entry(name, spec, albedo, rough):
    photo = "asset" in spec
    result = {
        "name": name,
        "size_m": spec["size"],
        "colour": [round(float(c), 4) for c in to_linear(np.clip(albedo, 0, 1)).reshape(-1, 3).mean(axis=0)],
        "roughness": round(float(rough.mean()), 3),
        "metallic": spec.get("metallic", 0.0),
        "source": source_url(spec) if photo else spec.get("source", "procedural, scripts/make_interior_pbr.py"),
        "licence": "CC0 1.0",
        "author": spec.get("author", "this project"),
    }
    return result | {key: spec[key] for key in ("aspect", "repeats", "note") if key in spec}


def process(name):
    spec = MATERIALS[name]
    make = make_photo if "asset" in spec else make_carving if name in CARVINGS else make_semidome if name == "mosaic_semidome" else make_stone
    albedo, normal, rough = make(name, spec)
    save(albedo, name, "albedo")
    save(normal, name, "normal", 94)
    save(rough, name, "roughness", 88)
    return entry(name, spec, albedo, rough)


def register(entries):
    known = {e["name"]: e for e in json.loads(REGISTRY.read_text("utf-8"))} if REGISTRY.exists() else {}
    known.update({e["name"]: e for e in entries})
    ordered = [known[name] for name in MATERIALS if name in known]
    REGISTRY.write_text(json.dumps(ordered, indent=1, ensure_ascii=False) + "\n", "utf-8")


def main():
    names = sys.argv[1:] or list(MATERIALS)
    entries = []
    with ProcessPoolExecutor(max_workers=2) as pool:
        for result in pool.map(process, names):
            entries.append(result)
            print(f"{result['name']:20} {result['size_m']} m  colour {result['colour']}  roughness {result['roughness']}", flush=True)
    register(entries)


if __name__ == "__main__":
    main()
