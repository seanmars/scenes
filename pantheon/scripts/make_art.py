# /// script
# requires-python = ">=3.11"
# dependencies = ["numpy", "pillow", "scipy"]
# ///
"""Turn picture crops (ref/interior/<area>_art_<object>.jpg) into textures/pbr/art_<object>_*.jpg and textures/art.json.

Title, licence and photographer come from ref/interior/<area>_sources.txt;
painter, kind and size come from the object in ref/interior/<area>.json that lists the file.
Crops named <area>_art_<object>_reconstruction.jpg are generated pictures: they already have their final tone and are marked in art.json.

uv run scripts/make_art.py [object ...]
"""

import json
import re
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import numpy as np
from PIL import Image, ImageOps
from scipy import ndimage

from make_interior_pbr import spread_to, to_linear, to_srgb
from make_pbr import PBR, TEXTURES, save

CROPS = TEXTURES.parent / "ref" / "interior"
REGISTRY = TEXTURES / "art.json"
LONGEST = 1400
LARGE = {"ceiling_45": 2800}
RECONSTRUCTION = "_reconstruction"
# Share of a photographed picture that no photograph shows and that was painted in.
COMPLETED = {"ceiling_45": 0.16}
# Reconstructions that a script painted, not agy.
PAINTED = {"slab_1588": "painted by a script after ref/interior/west_a_inscription_lorenzo_1.jpg"}
# What is proven and what is invented in the pictures that are not plain photographs.
NOTES = {
    "ceiling_45": "Composite of three photographs. Invented (painted by a script, drapery generated with agy): pieces of sky and curtain behind the columns and capitals.",
    "eternal_father": "Proven by a photograph: head, triangular halo, red cloak, white sleeve. Interpreted: globe and angels. Invented: lower third, details.",
    "labruzzi_pentecost": "Proven by a distant photograph: subject, light and colours only. Invented: all figures, kept dark and soft on purpose. The lowest quarter is hidden in the photographs.",
    "moses_rosa": "Proven by a photograph: the lights on head, forearm, hand, tablet edge and leg, and the dark right end. Invented: everything else.",
    "phocas_boniface": "Proven by a photograph and by the description of a sketch: the composition and the colours. Invented: faces and small details.",
    "slab_1588": "Proven by a photograph: colours, place and outline of the damp stain. Invented: veins and fine structure. No letters.",
    "sibyl_cumaean": "Proven by a photograph: only the places of the lights and of the red robe. Invented: everything else.",
    "sibyl_erythraean": "Proven: subject, painter and size. No photograph shows the canvas, the picture is invented.",
}

# balance: pull towards neutral. level: removal of the lighting gradient. veil: removal of glare. rough: darkest to brightest paint.
GROUNDS = {
    "canvas": dict(balance=0.35, level=0.45, veil=0.35, rough=(0.36, 0.50)),
    "panel": dict(balance=0.35, level=0.40, veil=0.35, rough=(0.30, 0.44)),
    "fresco": dict(balance=0.35, level=0.55, veil=0.15, rough=(0.80, 0.92)),
    "engraved": dict(balance=0.45, level=0.90, veil=0.0, rough=(0.66, 0.38)),
    "relief": dict(balance=0.60, level=0.60, veil=0.0, rough=(0.68, 0.48)),
    "print": dict(balance=0.60, level=0.80, veil=0.30, rough=(0.62, 0.72)),
    "stone": dict(balance=0.30, level=0.50, veil=0.30, rough=(0.32, 0.20)),
    "mosaic": dict(balance=0.25, level=0.30, veil=0.0, rough=(0.48, 0.24), metallic=0.4),
    "silver": dict(balance=0.60, level=0.50, veil=0.0, rough=(0.58, 0.26), metallic=0.8),
}
OBJECT_GROUNDS = (
    ("engraved", r"inscri|iscriz|epitaph|epigra|epigraph|engraved|incis|plaque|tablet|lapide|dedication"),
    ("relief", r"relief|riliev|stucco"),
    ("mosaic", r"mosai[ck]"),
)
PAINT_GROUNDS = (
    ("fresco", r"fresc|affresc|mural"),
    ("canvas", r"canvas|\btela\b"),
    ("panel", r"(?:on|wood\w*) panel|tavola|\bwood|legno|\bicon|tempera"),
    ("print", r"\bprint(?:ed)?\b|poster|stampa"),
)
# Corrections after a look at the result: {"object": "fresco"}
FIXED_GROUND = {
    "clemenza_niche_stack": "fresco",
    "clemenza_panel_lower": "fresco",
    "clemenza_panel_upper": "fresco",
    "madonna_clemenza": "fresco",
    "icon_madonna": "silver",
    "altar_135_gradine_tavola": "stone",
    "altar_135_tavola": "stone",
    "altar_225_tavola": "stone",
    "raphael_sarcophagus_front": "relief",
    "slab_1588": "print",
}


def read_sources():
    """File name -> title, url, licence and photographer, from blocks of one name line and indented lines."""
    sources = {}
    for path in sorted(CROPS.glob("*_sources.txt")):
        names, lines = [], []
        for line in path.read_text("utf-8-sig").splitlines() + ["end"]:
            if line[:1].isspace() and line.strip():
                lines.append(line.strip())
            elif line.strip():
                sources.update({name: lines for name in names})
                names, lines = re.findall(r"[\w\-.()]+\.(?:jpg|jpeg|png)", line, re.I), []
    return {name: describe_source(lines) for name, lines in sources.items()}


def describe_source(lines):
    url = next((line for line in lines if "http" in line), "")
    rights = next((line for line in reversed(lines) if "|" in line and "http" not in line), "")
    title = next((line for line in lines if line not in (url, rights)), "")
    licence, _, author = rights.partition("|")
    return dict(title=re.sub(r"^File:|\.\w{3,4}(\s+\(.*\))?$", "", title), source=url, licence=licence.strip(), photographer=author.strip())


def read_objects():
    objects = []
    for path in sorted(CROPS.glob("*.json")):
        data = json.loads(path.read_text("utf-8-sig"))
        objects += [item for item in data if isinstance(item, dict)] if isinstance(data, list) else []
    return objects


def find_object(crop, name, objects):
    listed = [o for o in objects if crop.name in o.get("images", [])]
    area = crop.stem.split("_art_")[0]
    named = [o for o in objects if o.get("id") in (name, f"{area}_{name}")]
    return (listed + named + [{}])[0]


def match_ground(patterns, *texts):
    return next((ground for text in texts for ground, pattern in patterns if re.search(pattern, str(text), re.I)), None)


def find_ground(name, item):
    """The file name decides first, then the kind of object, then its materials and description."""
    title = name.replace("_", " ")
    paint = match_ground(PAINT_GROUNDS, title, item.get("materials", ""), item.get("name", ""), item.get("shape", ""))
    if name in FIXED_GROUND:
        return FIXED_GROUND[name]
    if item.get("kind") == "painting":
        return paint or "canvas"
    return match_ground(OBJECT_GROUNDS, title, item.get("kind", "")) or paint or "canvas"


def load_crop(path, longest=LONGEST):
    image = ImageOps.exif_transpose(Image.open(path)).convert("RGB")
    image.thumbnail((longest, longest), Image.LANCZOS)
    return to_linear(np.asarray(image, np.float32) / 255)


def light_surface(brightness):
    """Quadratic surface through the logarithm of the brightness; strong details have little weight."""
    y, x = np.meshgrid(*(np.linspace(-1, 1, n) for n in brightness.shape), indexing="ij")
    basis = np.stack([np.ones_like(x), x, y, x * y, x * x, y * y], axis=-1)
    values, weight = np.log(brightness + 0.01), np.ones_like(brightness)
    for _ in range(4):
        rows = (basis * weight[..., None]).reshape(-1, 6)
        fit = np.linalg.lstsq(rows, (values * weight).ravel(), rcond=None)[0]
        weight = 1 / (1 + np.abs(values - basis @ fit) / 0.5)
    return basis @ fit


def level_light(linear, strength, by_channel):
    """Divide out the lighting gradient, at most 40 percent up or down. by_channel also evens its colour."""
    layers = np.moveaxis(linear, 2, 0) if by_channel else [linear.mean(axis=2)]
    surfaces = np.stack([light_surface(layer) for layer in layers], axis=-1)
    gain = np.exp((surfaces.mean(axis=(0, 1)) - surfaces) * strength)
    return linear * np.clip(gain, 0.6, 1.4)


def lift_veil(linear, strength):
    """Subtract the smooth colourless light that a reflection adds to a varnished surface."""
    size = max(linear.shape) // 40
    veil = ndimage.grey_opening(linear.min(axis=2), size=(size, size), mode="nearest")
    veil = ndimage.gaussian_filter(veil, size, mode="nearest")
    excess = np.clip(veil - np.percentile(veil, 70), 0, None) * strength
    return np.clip(linear - excess[..., None], 0, None)


def balance(linear, strength):
    bright = linear.reshape(-1, 3)
    light = (bright**5).mean(axis=0) ** (1 / 5)
    gain = (light.mean() / light) ** strength
    return linear * np.clip(gain, 0.82, 1.22)


def expose(linear):
    top = np.percentile(linear.max(axis=2), 98.5)
    return linear * np.clip(0.72 / top, 0.75, 1.9)


def smooth_noise(shape, sigma, random):
    noise = ndimage.gaussian_filter(random.standard_normal(shape), sigma, mode="reflect")
    return noise / noise.std()


def weave(shape, period, random):
    """Plain weave: warp and weft threads alternate over and under."""
    y, x = np.mgrid[: shape[0], : shape[1]].astype(float)
    x += 0.35 * smooth_noise(shape, 12, random)
    y += 0.35 * smooth_noise(shape, 12, random)
    a, b = np.pi * x / period, np.pi * y / period
    checker = np.sign(np.sin(a) * np.sin(b))
    threads = np.where(checker > 0, np.abs(np.sin(a)), np.abs(np.sin(b)))
    return threads * (1 + 0.2 * smooth_noise(shape, (0.8, 6), random))


def surface_height(luma, ground, pixel, random):
    """Relief in pixels: the slope of this field is the slope of the surface."""
    paint = luma - ndimage.gaussian_filter(luma, 2.5, mode="nearest")
    if ground == "canvas":
        return 0.22 * weave(luma.shape, max(2.4, 0.0014 / pixel), random) + 0.5 * paint
    if ground == "panel":
        return 0.05 * smooth_noise(luma.shape, (14, 0.9), random) + 0.8 * paint
    if ground == "fresco":
        return 0.8 * smooth_noise(luma.shape, 22, random) + 0.05 * smooth_noise(luma.shape, 0.9, random) + 0.5 * paint
    if ground in ("print", "stone", "mosaic"):
        return (0.12 if ground == "mosaic" else 0.01) * smooth_noise(luma.shape, 0.9, random)
    stone = ndimage.gaussian_filter(luma, 14, mode="nearest")
    cut = ndimage.gaussian_filter(np.clip(luma - stone, -0.4, 0.12 if ground == "engraved" else 0.4), 0.9)
    return (4.5 if ground == "engraved" else 4.0) * cut + 0.02 * smooth_noise(luma.shape, 0.9, random)


def slope_normal(height):
    height = ndimage.gaussian_filter(height, 0.5, mode="nearest")
    dy, dx = np.gradient(height)
    normal = np.stack([-dx, dy, np.ones_like(dx)], axis=2)
    return normal / np.linalg.norm(normal, axis=2, keepdims=True) * 0.5 + 0.5


def pixel_size(item, shape):
    size = item.get("size_m") or {}
    longest = max((float(v) for k, v in size.items() if k in ("w", "h") and isinstance(v, (int, float))), default=1.5)
    return longest / max(shape)


def picture_name(item, source, name):
    names = item.get("name") or {}
    return (names.get("en") if isinstance(names, dict) else names) or source.get("title") or name.replace("_", " ")


def describe_reconstruction(crop, name, item):
    area = crop.stem.split("_art_")[0]
    return {
        "generated": True,
        "author": f"reconstruction after {'the original' if name in PAINTED else item.get('author') or 'an unknown painter'}",
        "source": PAINTED.get(name, f"generated with agy (Gemini) after the description in ref/interior/{area}.json"),
        "licence": "generated",
        "photographer": "",
    }


def process(job):
    crop, name, item, source = Path(job["crop"]), job["name"], job["item"], job["source"]
    ground = find_ground(name, item)
    settings = GROUNDS[ground]
    linear = load_crop(crop, LARGE.get(name, LONGEST))
    generated = crop.stem.endswith(RECONSTRUCTION)
    if not generated:
        linear = level_light(linear, settings["level"], ground in ("engraved", "print"))
        linear = np.clip(expose(balance(lift_veil(linear, settings["veil"]), settings["balance"])), 0, 1)
    albedo = to_srgb(linear)
    luma = albedo.mean(axis=2)
    random = np.random.default_rng(sum(name.encode()))
    height = surface_height(luma, ground, pixel_size(item, luma.shape), random)
    rough = spread_to(ndimage.gaussian_filter(luma, 1.0, mode="nearest"), *settings["rough"])
    save(albedo, f"art_{name}", "albedo")
    save(slope_normal(height), f"art_{name}", "normal", 94)
    save(rough, f"art_{name}", "roughness", 88)
    return {
        "name": f"art_{name}",
        "size_m": 1.0,
        "colour": [round(float(c), 4) for c in linear.reshape(-1, 3).mean(axis=0)],
        "roughness": round(float(rough.mean()), 3),
        "metallic": settings.get("metallic", 0.0),
        "aspect": round(luma.shape[1] / luma.shape[0], 4),
        "ground": ground,
        "title": picture_name(item, source, name),
        "author": item.get("author") or "unknown",
        "source": source.get("source", ""),
        "licence": source.get("licence", ""),
        "photographer": source.get("photographer", ""),
        "crop": crop.name,
        **({"completed": COMPLETED[name]} if name in COMPLETED else {}),
        **({"note": NOTES[name]} if name in NOTES else {}),
        **(describe_reconstruction(crop, name, item) if generated else {}),
    }


def collect(wanted):
    sources, objects = read_sources(), read_objects()
    crops = sorted(p for p in CROPS.glob("*_art_*") if p.suffix.lower() in (".jpg", ".jpeg", ".png"))
    plain = [p.stem.removesuffix(RECONSTRUCTION).split("_art_", 1)[1] for p in crops]
    names = [short if plain.count(short) == 1 else p.stem.replace("_art_", "_") for p, short in zip(crops, plain)]
    return [
        dict(crop=str(crop), name=name, item=find_object(crop, name, objects), source=sources.get(crop.name, {}))
        for crop, name in zip(crops, names)
        if not wanted or name in wanted
    ]


def register(entries, jobs_all):
    known = {e["name"]: e for e in json.loads(REGISTRY.read_text("utf-8"))} if REGISTRY.exists() else {}
    known.update({e["name"]: e for e in entries})
    present = {f"art_{job['name']}" for job in jobs_all}
    ordered = [known[name] for name in sorted(known) if name in present]
    REGISTRY.write_text(json.dumps(ordered, indent=1, ensure_ascii=False) + "\n", "utf-8")
    return sorted(set(known) - present)


def main():
    PBR.mkdir(exist_ok=True)
    jobs = collect(set(sys.argv[1:]))
    entries = []
    with ProcessPoolExecutor(max_workers=2) as pool:
        for result in pool.map(process, jobs):
            entries.append(result)
            print(f"{result['name']:44} {result['ground']:9} aspect {result['aspect']:<7} {result['licence'] or 'NO LICENCE'}", flush=True)
    dropped = register(entries, collect(set()))
    print(f"{len(entries)} pictures; dropped without crop: {dropped}")


if __name__ == "__main__":
    main()
