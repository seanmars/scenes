"""Fittings of the tombs on the east side: Raphael (247.5), Umberto I and Margherita (270), St Agnes (292.5)."""

from parts import fit_east_tombs_altar as altar
from parts import fit_east_tombs_bronze as bronze
from parts import fit_east_tombs_furniture as furniture
from parts import fit_east_tombs_lamps as lamps
from parts import fit_east_tombs_raphael as raphael
from parts import fit_east_tombs_statues as statues
from parts import fit_east_tombs_wall as wall


def build():
    for module in (wall, bronze, altar, lamps, furniture, raphael, statues):
        module.build()
