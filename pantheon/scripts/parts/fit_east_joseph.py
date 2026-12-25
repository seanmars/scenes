"""Fittings of the chapel of St Joseph (exedra at 315) and of the aedicule with the Assumption (337.5)."""

from parts import fit_east_joseph_aedicule as aedicule
from parts import fit_east_joseph_altar as altar
from parts import fit_east_joseph_ceiling as ceiling
from parts import fit_east_joseph_front as front
from parts import fit_east_joseph_statue as statue
from parts import fit_east_joseph_walls as walls


def build():
    walls.build()
    ceiling.build()
    aedicule.build()
    statue.build()
    altar.build()
    front.build()
