# /// script
# requires-python = ">=3.11"
# dependencies = ["numpy", "opencv-python-headless", "pillow", "scipy"]
# ///
"""Mosaic of the semidome: one photograph, projected once from the camera onto the texture of the model.

The map is an equidistant projection about MIDDLE, seen from the axis of the apse at the height of the cornice.
parts/interior_lower.py reads the constants of the map, make_interior_pbr.py calls make_mosaic().

The coffers repeat every 60 degrees about the axis of the apse. CAMERA and BEND were fitted to that rule and to the
red lines along the arch and the cornice; what remains is about 3 cm on the wall.

uv run scripts/semidome_mosaic.py writes the reference picture ref/interior/apse_art_semidome_mosaic.jpg.
"""

import math

import numpy as np

WIDTH, HEIGHT = 13.2, 6.6
RADIUS = 4.6
MIDDLE_ELEVATION = math.radians(41.0)
MIDDLE = (0.0, math.cos(MIDDLE_ELEVATION), math.sin(MIDDLE_ELEVATION))
UP = (0.0, -math.sin(MIDDLE_ELEVATION), math.cos(MIDDLE_ELEVATION))

PHOTO = "https://upload.wikimedia.org/wikipedia/commons/2/2a/Pantheon_gold_mosaic_ceiling.jpg"
PHOTO_SIZE = (8256, 5504)
PHOTO_FILE = "semidome/Pantheon_gold_mosaic_ceiling.jpg"
PIXELS = (8192, 4096)
# x, y, z from the centre of the sphere; yaw, pitch, roll; focal length / width of the photograph; radial distortion.
CAMERA = (-0.52406, -15.94577, -10.18047, 0.0268, 0.61641, 0.03056, 2.78005, -1.04036)
BEND_AZIMUTH = (0.00369, 0.09375, 0.04576, -0.05189, 0.02413, -0.00367, -0.02934, -0.03239, 0.17525, 0.0187)
BEND_ELEVATION = (0.00827, -0.06152, 0.0132, 0.07967, 0.01003, 0.00429, 0.03282, 0.00574, -0.0036, 0.08445)
# Outline of the mosaic that no cornice hides, in pixels of the photograph.
VISIBLE = (
    (430, 3740), (500, 3960), (700, 4160), (1004, 4350), (1396, 4600), (1860, 4760), (2240, 4870), (2800, 5010), (3400, 5090), (4000, 5100),
    (5000, 5070), (6000, 4870), (6800, 4590), (6944, 4540), (7400, 4280), (7700, 4000), (7960, 3700), (8140, 3400), (8140, 2300), (7900, 2060), (7364, 1570),
    (6980, 1310), (6192, 950), (5468, 745), (4636, 630), (4028, 620), (3252, 700), (2504, 855), (1992, 1040), (1368, 1355), (860, 1740),
    (815, 1890), (815, 2090), (740, 2480), (560, 2880), (440, 3440),
)  # fmt: skip
PERIOD = math.radians(60)
# Left and right half: (offset, slope) in azimuth and in elevation from a coffer to its twin one period nearer to the middle.
TWINS = {-1: ((0.0029, 0.0448), (-0.0009, -0.0149)), 1: ((-0.0041, 0.0254), (0.0014, -0.0075))}
# The meridian of the model is longer than the one of the building: widen the coffers a little too, so that they stay regular.
WIDEN = 1.06
# Cornice and crown: elevation on the model, elevation in the building just inside the red lines.
FOOT, CROWN = np.radians((1.5, 16.5)), np.radians((80.6, 80.0))
AXIS_TO_ARCH, DEPTH = 0.765, 3.785

GOLD, BLUE = np.array((0.238, 0.161, 0.056), np.float32), np.array((0.045, 0.083, 0.144), np.float32)
JOINT_DEPTH, TILT = 0.0009, 0.035
# Positions are computed for every GRID-th sample of the doubled map; TILE is the block of the map that is filled at once.
GRID, TILE = 16, 1040


def map_directions(width, height):
    """Azimuth and elevation on the model for every pixel of the map."""
    x = ((np.arange(width, dtype=np.float32) + 0.5) / width - 0.5) * WIDTH
    y = (0.5 - (np.arange(height, dtype=np.float32) + 0.5) / height) * HEIGHT
    x, y = np.meshgrid(x, y)
    length = np.hypot(x, y) + 1e-6
    angle = length / RADIUS
    across, along = np.sin(angle) * x / length, np.sin(angle) * y / length
    inward = np.cos(angle) * MIDDLE[1] + along * UP[1]
    upward = np.cos(angle) * MIDDLE[2] + along * UP[2]
    return np.arctan2(across, inward), np.arcsin(np.clip(upward, -1, 1))


def on_the_model(azimuth, elevation):
    """1 where the model shows the map, 0 more than a few centimetres behind the cornice or in front of the arch."""
    above = (elevation - FOOT[0]) * RADIUS
    behind = np.cos(elevation) * np.cos(azimuth) * math.hypot(RADIUS, AXIS_TO_ARCH) - AXIS_TO_ARCH
    return np.clip(np.minimum(above, behind) / 0.03 + 2, 0, 1).astype(np.float32)


def stretched_latitude(elevation):
    return np.arcsinh(np.tan(elevation))


def design_elevation(elevation):
    """Same ratio of height to width for all coffers along the meridian of the model."""
    steps = np.linspace(FOOT[0], CROWN[0], 2000)
    c, s = np.cos(steps), np.sin(steps)
    a, b = (c / DEPTH) ** 2 + (s / RADIUS) ** 2, -AXIS_TO_ARCH * c / DEPTH**2
    reach = (-b + np.sqrt(b * b - a * ((AXIS_TO_ARCH / DEPTH) ** 2 - 1))) / a
    path = np.hypot(np.gradient(reach * c), np.gradient(reach * s)) / (reach * c)
    share = np.concatenate([[0], np.cumsum((path[1:] + path[:-1]) / 2)])
    low, high = stretched_latitude(np.array((FOOT[1], CROWN[1])))
    design = np.arctan(np.sinh(low + (high - low) * share / share[-1]))
    return np.interp(elevation, steps, design).astype(np.float32)


def bend(azimuth, elevation):
    a, e = azimuth / 1.4, (elevation - 0.75) / 0.75
    terms = (1, a, e, a * a, a * e, e * e, a**3, a * a * e, a * e * e, e**3)
    return sum(k * t for k, t in zip(BEND_AZIMUTH, terms)), sum(k * t for k, t in zip(BEND_ELEVATION, terms))


def photo_position(azimuth, elevation):
    """Pixel of the photograph that shows a point of the design."""
    a, e = azimuth, elevation
    for _ in range(10):
        da, de = bend(a, e)
        a, e = azimuth - da, elevation - de
    yaw, pitch, roll, focal, radial = CAMERA[3:]
    forward = np.array((math.sin(yaw) * math.cos(pitch), math.cos(yaw) * math.cos(pitch), math.sin(pitch)))
    right = np.cross(forward, (0, 0, 1))
    right /= np.linalg.norm(right)
    above = np.cross(right, forward)
    right, above = math.cos(roll) * right + math.sin(roll) * above, math.cos(roll) * above - math.sin(roll) * right
    point = [RADIUS * p - c for p, c in zip((np.cos(e) * np.sin(a), np.cos(e) * np.cos(a), np.sin(e)), CAMERA[:3])]
    u, v, depth = (sum(float(axis[k]) * point[k] for k in range(3)) for axis in (right, above, forward))
    u, v = u / depth, v / depth
    scale = focal * PHOTO_SIZE[0] * (1 + radial * (u * u + v * v))
    return (PHOTO_SIZE[0] / 2 + u * scale).astype(np.float32), (PHOTO_SIZE[1] / 2 - v * scale).astype(np.float32)


def twin_position(azimuth, elevation, side):
    """Pixel that shows the same spot of the design one period nearer to the middle; side is -1 (left) or 1 (right)."""
    beyond = azimuth - side * PERIOD
    aside, above = (offset + slope * beyond for offset, slope in TWINS[side])
    return photo_position(beyond + aside, elevation + above)


def blueness(rgb):
    """0 on gold and stone, 1 on the blue grounds."""
    t = np.clip(((rgb[..., 2] - rgb[..., 0]) / (rgb.sum(axis=2) + 1e-4) + 0.02) / 0.16, 0, 1)
    return t * t * (3 - 2 * t)


def even_light(photo, visible):
    """Gain for every spot of the photograph (1/16 of its size) that gives gold and blue the same colour everywhere."""
    import cv2

    size = (PHOTO_SIZE[0] // 16, PHOTO_SIZE[1] // 16)
    small, mask = cv2.resize(photo, size, interpolation=cv2.INTER_AREA), cv2.resize(visible, size, interpolation=cv2.INTER_AREA)
    blue = blueness(small)
    gains = []
    for target, weight, reach in ((GOLD, (1 - blue) * mask, 20), (BLUE, blue * mask, 34)):
        around = lambda layer: cv2.GaussianBlur(layer, (0, 0), reach)
        mean = (small * weight[..., None]).sum(axis=(0, 1)) / weight.sum()
        local = around(small * weight[..., None]) + 1e-4 * mean
        local /= (around(weight) + 1e-4)[..., None]
        gains.append((target / mean * mean / local).astype(np.float32))
    return gains


def map_of_the_model(width, height):
    """Azimuth and elevation in the design for every pixel of the texture, and where the model shows it."""
    azimuth, elevation = map_directions(width, height)
    return azimuth / WIDEN, design_elevation(elevation), on_the_model(azimuth, elevation)


def unwrapped(width, height):
    """The same for a picture with azimuth -90 to 90 degrees along x and elevation 0 (bottom) to 90 degrees along y."""
    x, y = (np.arange(width, dtype=np.float32) + 0.5) / width, (np.arange(height, dtype=np.float32) + 0.5) / height
    azimuth, elevation = np.meshgrid((x - 0.5) * np.float32(math.pi), (1 - y) * np.float32(math.pi / 2))
    shown = np.minimum(elevation - FOOT[1], np.cos(elevation) * np.cos(azimuth) - AXIS_TO_ARCH / math.hypot(RADIUS, AXIS_TO_ARCH) - 0.004)
    return azimuth, elevation, np.clip(shown / 0.004 + 1, 0, 1).astype(np.float32)


def project_photo(path, layout=map_of_the_model):
    """Linear colour of a map. Spots behind the cornice show the same coffer one period further on."""
    import cv2

    from make_interior_pbr import to_linear

    table = to_linear(np.arange(256, dtype=np.float32) / 255).astype(np.float32)
    photo = table[cv2.cvtColor(cv2.imread(str(path)), cv2.COLOR_BGR2RGB)]
    outline = np.zeros(PHOTO_SIZE[::-1], np.uint8)
    cv2.fillPoly(outline, [np.array(VISIBLE, np.int32)], 1)
    trust = np.clip(cv2.distanceTransform(np.pad(outline, 1), cv2.DIST_L2, 5)[1:-1, 1:-1] / 30 - 0.3, 0, 1)
    gold, blue = even_light(photo, outline.astype(np.float32))
    width, height = PIXELS
    result = np.empty((height, width, 3), np.float32)
    azimuth, elevation, shown = layout(2 * width // GRID, 2 * height // GRID)
    shown = cv2.resize(shown, PIXELS, interpolation=cv2.INTER_LINEAR)[..., None]
    places = [np.stack(place, axis=2) for place in (photo_position(azimuth, elevation), *(twin_position(azimuth, elevation, side) for side in (-1, 1)))]

    def look(place):
        place = cv2.resize(place, (2 * TILE, 2 * TILE), interpolation=cv2.INTER_LINEAR)[GRID:-GRID, GRID:-GRID]
        near = place / 16 - 0.5
        colour = np.maximum(cv2.remap(photo, place, None, cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE), 0)
        gains = [cv2.remap(gain, near, None, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE) for gain in (gold, blue)]
        share = blueness(cv2.GaussianBlur(colour, (0, 0), 3))[..., None]
        return colour * (gains[0] + (gains[1] - gains[0]) * share), cv2.remap(trust, place, None, cv2.INTER_LINEAR, borderValue=0)

    # TILE includes a border of half a GRID on every side, so that the positions between two tiles are interpolated too.
    inner = TILE - GRID
    places = [np.pad(place, ((1, 2 * TILE // GRID), (1, 2 * TILE // GRID), (0, 0)), mode="edge") for place in places]
    for top in range(0, height, inner):
        for left in range(0, width, inner):
            part = (slice(2 * top // GRID, 2 * (top + TILE) // GRID), slice(2 * left // GRID, 2 * (left + TILE) // GRID))
            colour, own = look(places[0][part])
            if own.min() < 1:
                spare, other = look(places[1 if left < width // 2 else 2][part])
                weight = (own + 1e-3) / (own + 1e-3 + (1 - own) * other)
                colour = spare + (colour - spare) * weight[..., None]
            block = cv2.resize(colour, (inner, inner), interpolation=cv2.INTER_AREA)[: height - top, : width - left]
            result[top : top + inner, left : left + inner] = block
    return GOLD + (result - GOLD) * shown


def find_tesserae(rgb):
    """Darkness of the joints (0..1) and a number for every tessera."""
    import cv2

    luma = cv2.cvtColor(np.sqrt(np.clip(rgb, 0, 1)), cv2.COLOR_RGB2GRAY)
    kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))
    crack = cv2.morphologyEx(luma, cv2.MORPH_BLACKHAT, kernel) / (cv2.GaussianBlur(luma, (0, 0), 4) + 0.03)
    crack /= cv2.GaussianBlur(crack, (0, 0), 24) * 3.2 + 0.02
    joint = np.clip(crack - 0.1, 0, 1)
    room = cv2.GaussianBlur(1 - joint, (0, 0), 1.6)
    peak = (room >= cv2.dilate(room, np.ones((5, 5), np.uint8))) & (room > 0.55)
    _, markers = cv2.connectedComponents(peak.astype(np.uint8), connectivity=8)
    relief = (np.clip(1 - cv2.GaussianBlur(1 - joint, (0, 0), 0.8), 0, 1) * 255).astype(np.uint8)
    ids = cv2.watershed(np.repeat(relief[..., None], 3, axis=2), markers.astype(np.int32))
    return joint, np.where(ids > 0, ids, 0)


def make_mosaic(path, seed, rough_range):
    """Albedo, normal and roughness. The joints are recessed and every tessera has its own tilt and gloss."""
    import cv2

    from make_interior_pbr import to_srgb

    rgb = project_photo(path)
    joint, ids = find_tesserae(rgb)
    random = np.random.default_rng(seed)
    count = int(ids.max()) + 1
    tilt = random.normal(0, TILT, (2, count)).astype(np.float32)
    gloss = random.uniform(-1, 1, count).astype(np.float32)
    tilt[:, 0], gloss[0] = 0, 0
    pixel = WIDTH / PIXELS[0]
    height = cv2.GaussianBlur(-joint * JOINT_DEPTH, (0, 0), 0.9)
    dx, dy = (cv2.Sobel(height, cv2.CV_32F, *order, ksize=3) / (8 * pixel) for order in ((1, 0), (0, 1)))
    face = 1 - joint
    normal = np.stack([tilt[0][ids] * face - dx, tilt[1][ids] * face + dy, np.ones_like(dx)], axis=2)
    normal /= np.linalg.norm(normal, axis=2, keepdims=True)
    low, high = rough_range
    rough = np.clip(low + (high - low) * (0.30 + 0.18 * gloss[ids] + 0.75 * joint), 0, 1)
    return to_srgb(rgb).astype(np.float32), normal * 0.5 + 0.5, rough


def main():
    from PIL import Image

    from make_interior_pbr import TEXTURES, download, to_srgb

    rgb = to_srgb(project_photo(download(PHOTO, PHOTO_FILE), unwrapped))
    target = TEXTURES.parent / "ref" / "interior" / "apse_art_semidome_mosaic.jpg"
    Image.fromarray((np.clip(rgb, 0, 1) * 255 + 0.5).astype(np.uint8)).save(target, "JPEG", quality=90, subsampling=0)
    print(target.name, PIXELS)


if __name__ == "__main__":
    main()
