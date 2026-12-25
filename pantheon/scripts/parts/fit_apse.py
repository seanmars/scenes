"""Present-day fittings of the apse and the sanctuary up to the two free columns."""

from parts import fit_apse_altar, fit_apse_choir, fit_apse_icon, fit_apse_organ, fit_apse_sanctuary, fit_apse_seat


def build():
    fit_apse_altar.build()
    fit_apse_choir.build()
    fit_apse_icon.build()
    fit_apse_sanctuary.build()
    fit_apse_seat.build()
    fit_apse_organ.build()
