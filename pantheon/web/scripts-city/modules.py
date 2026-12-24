"""Small meshes that are placed many times: window surrounds, casements, shutters, railings. Front = -Y, origin = opening centre at the sill."""

import math

import palette as P
from city_kit import CityBuilder

FRONT = (0, -1, 0)
STONE = "marble_weathered"
OPENING = {
    "A": (1.20, 2.30),
    "B": (1.20, 2.30),
    "C": (1.15, 2.05),
    "D": (1.10, 1.75),
    "E": (1.00, 1.10),
    "F": (1.05, 1.65),
    "P": (1.20, 2.75),
}
FRAME_PROFILE = [(0.0, 0.0), (0.05, 0.0), (0.05, 0.06), (0.075, 0.08), (0.075, 0.15), (0.10, 0.165), (0.10, 0.20), (0.0, 0.20)]
FLAT_PROFILE = [(0.0, 0.0), (0.045, 0.0), (0.045, 0.17), (0.0, 0.17)]


def frame_path(half, height, foot=0.0):
    return [(-half, 0, foot), (-half, 0, height), (half, 0, height), (half, 0, foot)]


def wrapped(half, body):
    return [(-half, 0, 0), (-half, -body, 0), (half, -body, 0), (half, 0, 0)]


def ledge(mb, half, z, profile, mat, body=0.0):
    path = [(x, y, z) for x, y, _ in wrapped(half, body)] if body else [(-half, 0, z), (half, 0, z)]
    mb.sweep(profile, path, mat, cap=not body)


def sill(mb, half, mat, drop=0.16, out=0.16):
    mb.box(-half, half, -out, 0, -drop * 0.55, 0.0, mat, skip="Y")
    mb.box(-half + 0.05, half - 0.05, -out * 0.55, 0, -drop, -drop * 0.55, mat, skip="YZ")


def sill_brackets(mb, half, mat):
    for x in (-half + 0.14, half - 0.14):
        mb.box(x - 0.06, x + 0.06, -0.10, 0, -0.42, -0.16, mat, skip="YZ")


def scroll_console(mb, x, z_top, height, mat):
    half = 0.065
    side = [(0.0, 0.0), (-0.05, 0.0), (-0.09, 0.05), (-0.09, height * 0.45), (-0.17, height * 0.72), (-0.20, height), (0.0, height)]
    for sign in (-1, 1):
        ring = [(x + sign * half, y, z_top - height + z) for y, z in side]
        mb.polygon(ring if sign < 0 else list(reversed(ring)), mat)
    rows = [[(x - half, y, z_top - height + z), (x + half, y, z_top - height + z)] for y, z in side[:-1]]
    run = [0.12 * k for k in range(len(rows))]
    mb.grid(rows, [0, 2 * half], run, mat)


CROWN = [(0.03, 0.0), (0.07, 0.03), (0.07, 0.06), (0.17, 0.10), (0.17, 0.15), (0.21, 0.19), (0.21, 0.205), (-0.03, 0.24)]
RAKE = [(0.04, -0.04), (0.10, 0.0), (0.17, 0.02), (0.17, 0.07), (0.21, 0.10), (0.21, 0.12), (0.0, 0.14)]


def head_cornice(mb, half, height, mat, frieze=0.22):
    z = height + 0.20
    mb.box(-half - 0.16, half + 0.16, -0.05, 0, z, z + frieze, mat, skip="YzZ")
    ledge(mb, half + 0.20, z + frieze, CROWN, mat, body=0.03)
    return z + frieze + 0.24


def pediment(mb, half, z, mat, segmental):
    reach, rise = half + 0.36, 0.42
    if segmental:
        radius = (reach**2 + rise**2) / (2 * rise)
        limit = math.asin(reach / radius)
        angles = [-limit + 2 * limit * k / 8 for k in range(9)]
        path = [(radius * math.sin(a), 0, z + radius * (math.cos(a) - math.cos(limit))) for a in angles]
    else:
        path = [(-reach, 0, z), (0, 0, z + rise), (reach, 0, z)]
    mb.sweep(RAKE, path, mat, outward=FRONT, cap=True)
    outline = [(x, -0.05, h) for x, _, h in path]
    mb.polygon(list(reversed(outline)), mat, x_dir=(1, 0, 0))


def surround(kind):
    width, height = OPENING[kind]
    half = width / 2
    mb = CityBuilder(f"window_{kind}")
    mb.tint = P.TRAVERTINE_CLEAN
    mb.shade = lambda p: (1 - 0.16 * max(0.0, -p.z) - 0.05 * (p.y > -0.02),) * 3
    if kind == "F":
        mb.tint = P.PLASTER_TRIM
        mb.sweep(FLAT_PROFILE, frame_path(half, height), "stucco", outward=FRONT)
        sill(mb, half + 0.24, STONE, 0.12, 0.13)
        return mb.to_mesh()
    mb.sweep(FRAME_PROFILE if kind != "E" else FLAT_PROFILE, frame_path(half, height), STONE, outward=FRONT)
    if kind != "P":
        sill(mb, half + 0.28, STONE)
    if kind in "ABC":
        sill_brackets(mb, half + 0.22, STONE)
    if kind in "ABCP":
        top = head_cornice(mb, half, height, STONE, 0.30 if kind in "AB" else 0.16)
        if kind in "AB":
            for side in (-1, 1):
                scroll_console(mb, side * (half + 0.265), height + 0.50, 0.62, STONE)
            pediment(mb, half, top, STONE, kind == "B")
    if kind == "D":
        ledge(mb, half + 0.22, height + 0.20, [(0.02, 0), (0.10, 0.03), (0.13, 0.08), (0.13, 0.10), (0.0, 0.12)], STONE, body=0.03)
    return mb.to_mesh()


def casement(name, height, transoms, paint):
    """Unit-width sash window, 1 m wide, glass plane at y = 0.045."""
    mb = CityBuilder(name)
    mb.tint = P.PAINT[paint]
    wood = "shutter_wood"
    mb.box(-0.5, -0.43, 0, 0.05, 0, height, wood, skip="Yxz")
    mb.box(0.43, 0.5, 0, 0.05, 0, height, wood, skip="YXz")
    mb.box(-0.43, 0.43, 0, 0.05, height - 0.08, height, wood, skip="YxXZ")
    mb.box(-0.43, 0.43, 0, 0.05, 0, 0.13, wood, skip="YxXz")
    mb.box(-0.055, 0.055, -0.015, 0.05, 0.13, height - 0.08, wood, skip="Yz")
    for z in transoms:
        for a, b in ((-0.43, -0.055), (0.055, 0.43)):
            mb.box(a, b, 0.01, 0.05, z - 0.018, z + 0.018, wood, skip="YxX")
    return mb.to_mesh()


LEAF = {"tall": (0.60, 2.15), "mid": (0.565, 1.75), "low": (0.515, 1.13)}


def shutter_leaf(size, paint):
    """Louvred leaf, hinge line at x = 0, spreads to +x, 40 mm thick around y = 0."""
    width, height = LEAF[size]
    mb = CityBuilder(f"shutter_{size}_{paint}")
    mb.tint = P.PAINT[paint]
    mb.shade = lambda p: (0.86 + 0.20 * min(1.0, p.z / height), ) * 3
    wood, t, stile = "shutter_wood", 0.02, 0.065
    mb.box(0, stile, -t, t, 0, height, wood)
    mb.box(width - stile, width, -t, t, 0, height, wood)
    middle = height * 0.46 if size != "low" else None
    rails = [(0, 0.10), (height - 0.08, height)] + ([(middle, middle + 0.07)] if middle else [])
    for z0, z1 in rails:
        mb.box(stile, width - stile, -t, t, z0, z1, wood, skip="xX")
    spans = [(0.10, middle), (middle + 0.07, height - 0.08)] if middle else [(0.10, height - 0.08)]
    for low, high in spans:
        count = round((high - low) / 0.075)
        pitch = (high - low) / count
        for k in range(count):
            z = low + pitch * k
            louvre(mb, stile, width - stile, z, pitch, t * 0.75, wood)
    return mb.to_mesh()


def louvre(mb, x0, x1, z, pitch, t, mat):
    low, high = z - pitch * 0.10, z + pitch * 0.98
    front = [(x0, -t, low), (x1, -t, low), (x1, t * 0.5, high), (x0, t * 0.5, high)]
    back = [(x1, t, low), (x0, t, low), (x0, t * 0.5, high), (x1, t * 0.5, high)]
    under = [(x0, t, low), (x1, t, low), (x1, -t, low), (x0, -t, low)]
    for quad in (front, back, under):
        mb.face(quad, [(0.0, quad[0][0]), (0.0, quad[1][0]), (0.08, quad[2][0]), (0.08, quad[3][0])], mat)


def railing():
    """One metre of balcony railing along x, 1 m high, centred on y = 0."""
    mb = CityBuilder("railing")
    mb.tint = P.IRON
    iron = "iron_black"
    mb.box(0, 1, -0.022, 0.022, 0.97, 1.0, iron, skip="xX")
    mb.box(0, 1, -0.012, 0.012, 0.08, 0.105, iron, skip="xX")
    mb.box(0, 1, -0.010, 0.010, 0.80, 0.815, iron, skip="xX")
    for k in range(8):
        x = (k + 0.5) / 8
        mb.box(x - 0.008, x + 0.008, -0.008, 0.008, 0.105, 0.97, iron, skip="zZ")
    return mb.to_mesh()


def build_all():
    meshes = {f"window_{k}": surround(k) for k in OPENING}
    for paint in ("white", "walnut"):
        meshes[f"casement_tall_{paint}"] = casement(f"casement_tall_{paint}", 2.1, (0.76, 1.42), paint)
    meshes["casement_low_white"] = casement("casement_low_white", 1.1, (0.62,), "white")
    for size in LEAF:
        for paint in ("green", "brown", "sage"):
            meshes[f"shutter_{size}_{paint}"] = shutter_leaf(size, paint)
    meshes["railing"] = railing()
    return meshes
