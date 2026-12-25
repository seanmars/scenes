"""Materials and placement of the apse fittings."""

import math

import kit
from parts.fit_kit import SMOOTH_ANGLE, finish

COLLECTION = "FitApse"

WALNUT, OAK = "wood_walnut", "wood_oak"
GILT, BRASS, BRONZE, SILVER = "gilt_bronze", "brass", "bronze_dark", "steel_brushed"
AGED = "gilt_bronze_aged"
IRON, LINEN, VELVET = "iron_dark", "linen_white", "velvet_red"
GOLD_DAMASK, GREY_DAMASK, RED_DAMASK, CARPET = "damask_gold", "damask_grey_green", "damask_crimson", "velvet_red"
GIALLO_WALL, LEAF, POT = "marble_giallo_senese", "leaf_green", "plastic_green"


def put(mesh, x=0.0, y=0.0, z=0.0, turn=0.0, scale=1.0, name=None):
    return kit.place(mesh, COLLECTION, (x, y, z), math.radians(turn), (scale,) * 3, name)


def stand(mb, smooth_angle=SMOOTH_ANGLE):
    return put(finish(mb, smooth_angle))


def put_before(mesh, r, azimuth, x, y, z=0.0, turn=0.0, name=None):
    """Places a part on the plan of a piece of furniture whose origin lies at radius r and whose front looks to the centre."""
    origin, a = kit.polar(r, azimuth), math.radians(azimuth + 180)
    px, py = origin.x + x * math.cos(a) - y * math.sin(a), origin.y + x * math.sin(a) + y * math.cos(a)
    return put(mesh, px, py, z, azimuth + 180 + turn, name=name)
