"""Present-day fittings of the southern bays: three saints, the chapels at 135 and 225 with altars, monuments and canvases."""

import numpy as np

import dims as D
import kit
from parts import fit_kit, fit_south_clemenza, fit_south_corners, fit_south_crucifix, fit_south_monuments, fit_south_walls
from parts import fit_south_kit as tools
from parts.cladding import FLUSH_D
from parts.interior_lower import AEDICULE_BLOCK, AEDICULE_PLATE_Y

NICHE_FRONT, Z_SILL = D.ROTUNDA_R + AEDICULE_PLATE_Y, D.Z_AEDICULE_PODIUM + AEDICULE_BLOCK - 0.02
SAINTS = {112.5: ("st_anne_and_virgin", 0.0, 0.358), 157.5: ("st_anastasius", -0.008, 0.205), 202.5: ("st_rasius", 0.02, 0.235)}
SHUTTERS, SLOT = 202.5, 157.5
PAINTED = "paint_grey"


def niche_back(azimuth):
    return NICHE_FRONT + D.AEDICULE_NICHE_DEPTH[azimuth] - FLUSH_D


def saints():
    bed = kit.MeshBuilder("Fit_Saint_Bed")
    half, floor = D.AEDICULE_NICHE_HALF_WIDTH - 0.004, D.Z_AEDICULE_NICHE[0]
    fit_kit.block(bed, -half, half, -0.04, 0.715, floor + 0.001, Z_SILL, "marble_weathered", 0.003, skip="Yz")
    bed = fit_kit.finish(bed)
    for azimuth, (identity, x, depth) in SAINTS.items():
        tools.put(bed, azimuth, (0, NICHE_FRONT), name=f"Fit_Saint_Bed_{azimuth:05.1f}")
        if mesh := fit_kit.sculpture(identity, "statue_marble"):
            tools.put(mesh, azimuth, (x, NICHE_FRONT + depth), Z_SILL + 0.001)


def louvre(mb, x0, x1, z0, z1, angle, lean):
    """One board of the organ shutters. angle: how far it stands open."""
    middle, half = (x0 + x1) / 2, (x1 - x0) / 2 - 0.0025
    with fit_kit.moved(mb, fit_kit.at(middle, -0.024, 0.0, turn=angle, roll=lean)):
        fit_kit.block(mb, -half, half, -0.012, 0.012, z0, z1, PAINTED, 0.0025, grain="z", uv=(0.37 * x0, 0.21 * x1))


def organ_shutters():
    """Painted board wall behind St Rasius: the swell shutters of the organ in three heights with two rails."""
    mb = kit.MeshBuilder("Fit_Organ_Shutters")
    half, z0, z1 = D.AEDICULE_NICHE_HALF_WIDTH - 0.003, Z_SILL, D.Z_AEDICULE_NICHE[1]
    rails = [z0 + 0.82, z0 + 2.28]
    mb.wall(kit.plane_map((0, -0.004, 0)), -half, half, z0 + 0.001, z1 - 0.001, "void_dark", dx=5)
    random = np.random.default_rng(202)
    edges = np.linspace(-half, half, 10)
    for low, high in zip([z0 + 0.002, *(z + 0.036 for z in rails)], [*(z - 0.036 for z in rails), z1 - 0.002]):
        for k, (a, b) in enumerate(zip(edges, edges[1:])):
            opened = 14.0 if k in (2, 7) and low > z0 + 0.5 else random.uniform(-0.8, 0.8)
            louvre(mb, a, b, low, high, opened, random.uniform(-0.05, 0.05))
    for z in rails:
        fit_kit.block(mb, -half, half, -0.050, -0.006, z - 0.036, z + 0.036, PAINTED, 0.004)
    tools.put(fit_kit.finish(mb), SHUTTERS, (0, niche_back(SHUTTERS)))


def back_wall_slot():
    """Dark opening in the back of the niche behind the shoulders of St Anastasius."""
    mb = kit.MeshBuilder("Fit_Anastasius_Slot")
    x, z0, z1 = 0.30, 3.93, 4.06
    mb.wall(kit.plane_map((0, -0.003, 0)), -x, x, z0, z1, "void_dark", dx=5)
    fit_kit.rail(mb, fit_kit.rectangle(-x, x, z0, z1), [(0.0, 0.012), (0.004, 0.006), (0.0, 0.0)], "marble_weathered", y=-0.002)
    tools.put(fit_kit.finish(mb), SLOT, (0.04, niche_back(SLOT)))


def build():
    saints()
    organ_shutters()
    back_wall_slot()
    for part in (fit_south_clemenza, fit_south_crucifix, fit_south_corners, fit_south_monuments, fit_south_walls):
        part.build()
