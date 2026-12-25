"""Sculptures of the three tombs and the plaque of Baldassare Peruzzi beside St Agnes."""

import math

import dims as D
import kit
from parts import cladding as cl
from parts.fit_east_tombs_kit import AGNES, BRONZE, RAPHAEL, UMBERTO, WHITE, put
from parts.fit_east_tombs_raphael import PLAQUE_ARC, PLAQUE_SIZE, PLAQUE_Z, plaque
from parts.fit_kit import block, finish, on_exedra_wall, sculpture

R = D.ROTUNDA_R
MARBLE = "statue_marble"
NICHE_FLOOR, NICHE_Y = D.Z_AEDICULE_NICHE[0], R + 0.25
STAND_H = 0.075
FIGURE_ANGLE, LEDGE_Z = 47.7, 3.030
BUST_Z, BUST_WIDEST = 3.796, 0.55


def stand():
    """Low slab that lifts a statue to the level of the sill in front of the niche."""
    mb = kit.MeshBuilder("Fit_Tombs_StatueStand")
    block(mb, -0.56, 0.56, -0.385, 0.33, 0.001, STAND_H, WHITE, 0.004, skip="z")
    mesh = finish(mb)
    for azimuth in (RAPHAEL, AGNES):
        put(mesh, azimuth, (0.0, NICHE_Y), NICHE_FLOOR)


def bust(name, height, azimuth):
    """Bust in the left oval niche, on the console of the frame."""
    plan = cl.on_circle(R + 0.07, -math.degrees(PLAQUE_ARC / R))
    if mesh := sculpture(name, BRONZE, height, BUST_WIDEST):
        put(mesh, azimuth, plan, BUST_Z, -plan)


def statue(name, height, azimuth, x):
    if mesh := sculpture(name, MARBLE, height):
        put(mesh, azimuth, (x, NICHE_Y), NICHE_FLOOR + STAND_H)


def build():
    stand()
    statue("raphael_madonna_del_sasso", 2.75, RAPHAEL, -0.05)
    statue("agnes_statue", 2.70, AGNES, 0.0)
    for name, side in (("umberto_goodness", -1), ("umberto_munificence", 1)):
        plan, front = on_exedra_wall(side * FIGURE_ANGLE, 0.050)
        if mesh := sculpture(name, BRONZE, 2.95):
            put(mesh, UMBERTO, plan, LEDGE_Z, front)
    bust("raphael_bust", 0.62, RAPHAEL)
    bust("agnes_peruzzi_bust", 0.62, AGNES)
    plaque("Fit_Agnes_PeruzziPlaque", AGNES, -PLAQUE_ARC, PLAQUE_Z, *PLAQUE_SIZE, "art_peruzzi_plaque", 0.016)
