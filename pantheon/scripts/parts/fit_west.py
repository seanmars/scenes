"""Present-day fittings between azimuth 22.5 and 90: St Nicholas, the chapel of the Annunciation, the Coronation, the tomb of Vittorio Emanuele II."""

from parts import fit_west_aedicules as aedicules
from parts import fit_west_altar as altar
from parts import fit_west_candelabrum as candelabrum
from parts import fit_west_chapel as chapel
from parts import fit_west_crest as crest
from parts import fit_west_plate as plate
from parts import fit_west_tomb_floor as tomb_floor
from parts import fit_west_wreaths as wreaths


def build():
    for module in (aedicules, altar, chapel, plate, crest, wreaths, candelabrum, tomb_floor):
        module.build()
