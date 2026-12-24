"""Hand-tuned looks of the 29 houses. Keys match city_plan. Balconies: (storey above the ground floor, bay from the left)."""

import palette as P
from facades import Style

PLASTER = P.PLASTER_TRIM

STYLES = {
    "N1": Style("sand", kinds="DDF", cornice="rafters"),
    "N2": Style("terracotta", "rustic", 5.2, "ACDE", 4, "green", quoins=True, shops="SDSS"),
    "N3": Style("cream", "arches", 4.9, "CDE", 4, "green", awning=True, shops="SSDS", bands=False),
    "N4": Style("ochre", "rustic", 5.3, "ACDE", 3, "brown", quoins=True, balconies=((0, 1),), shops="SDS"),
    "N5": Style("rose", "arches", 5.0, "CDD", 4, "sage", awning=True, shops="SSDS"),
    "N6": Style("straw", "arches", 5.0, "ACDE", 2, "green", shops="SD"),
    "N7": Style("sand", kinds="DDF", cornice="rafters"),
    "W1": Style("straw", "shops", 4.8, "CCDE", 5, "green", awning=True, shops="SDSSS"),
    "W2": Style("dusty_red", "arches", 4.7, "CDE", 4, "green", cornice="rafters", awning=True, shops="SSDS", trim=PLASTER, bands=False),
    "W3": Style("cream", "rustic", 5.3, "ACDE", 5, "sage", quoins=True, balconies=((0, 2),), shops="SSDSS"),
    "E1": Style("sand", "arches", 4.8, "CDDE", 4, "brown", awning=True, shops="SDSS"),
    "E2": Style("orange", "rustic", 5.4, "ACCDE"[0:4], 6, "green", quoins=True, balconies=((0, 2), (0, 3)), shops="SSDDSS"),
    "E3": Style("cream", "shops", 4.8, "CDDE", 5, "green", cornice="rafters", awning=True, shops="SSDSS", trim=PLASTER, bands=False),
    "R1": Style("apricot", "arches", 4.8, "CCDE", 5, "green", shops="SSDSS"),
    "R2": Style("sand", "rustic", 5.2, "ACDE", 5, "brown", quoins=True, shops="SWDWS"),
    "R3": Style("terracotta", "shops", 4.6, "CDE", 5, "green", cornice="rafters", shops="SDSWS", trim=PLASTER, bands=False),
    "R4": Style("straw", "arches", 4.9, "ACDE", 6, "green", balconies=((0, 2), (0, 3)), shops="SWDSWS"),
    "R5": Style("rose", "shops", 4.7, "CDE", 5, "sage", cornice="rafters", shops="SSDWS"),
    "M1": Style("ochre", "rustic", 5.2, "ACDE", 5, "green", quoins=True, shops="SWDWS"),
    "M2": Style("cream", "shops", 4.6, "CDE", 5, "brown", cornice="rafters", shops="SDSSW", trim=PLASTER, bands=False),
    "M3": Style("apricot", "arches", 4.9, "ACDE", 6, "green", quoins=True, balconies=((0, 2), (0, 3)), shops="SWDWSS"),
    "M4": Style("dusty_red", "shops", 4.6, "CDE", 5, "green", shops="SSDWS", trim=PLASTER),
    "M5": Style("sand", "arches", 4.8, "CCDE", 5, "sage", cornice="rafters", shops="SWDSW"),
    "S1": Style("straw", "shops", 4.7, "CDE", 5, "green", cornice="rafters", shops="WSDSW", bands=False),
    "S2": Style("terracotta", "plain", 4.5, "CDE", 5, "brown", cornice="rafters", shops="WWDWW", trim=PLASTER, bands=False),
    "S3": Style("cream", "arches", 4.9, "ACDE", 5, "green", quoins=True, shops="SWDWS"),
    "S4": Style("ochre", "shops", 4.7, "CDE", 5, "sage", shops="WSDSW"),
    "S5": Style("rose", "arches", 4.8, "CCDE", 5, "green", shops="SWDWS"),
    "S6": Style("sand", "plain", 4.5, "CDE", 5, "brown", cornice="rafters", shops="WWDSW", trim=PLASTER),
}
