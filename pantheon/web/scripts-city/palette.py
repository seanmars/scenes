"""House paints as linear RGB multipliers of the neutral textures."""

from city_kit import scaled, srgb

STUCCO = {
    "ochre": srgb(222, 180, 116),
    "apricot": srgb(228, 184, 144),
    "terracotta": srgb(206, 150, 120),
    "cream": srgb(236, 218, 180),
    "dusty_red": srgb(180, 118, 98),
    "straw": srgb(232, 206, 152),
    "orange": srgb(218, 158, 108),
    "rose": srgb(220, 182, 158),
    "sand": srgb(220, 200, 166),
    "white": srgb(238, 228, 208),
}
TRAVERTINE = (1.28, 1.24, 1.16)
TRAVERTINE_CLEAN = (1.42, 1.40, 1.34)
PLASTER_TRIM = srgb(244, 236, 220)
PLASTER_GREY = srgb(214, 208, 196)
PAINT = {
    "green": srgb(54, 76, 58),
    "brown": srgb(104, 70, 46),
    "sage": srgb(122, 132, 112),
    "white": srgb(240, 236, 224),
    "walnut": srgb(98, 64, 40),
    "oxblood": srgb(96, 38, 32),
}
IRON = scaled((1, 1, 1), 0.075)
IRON_GREEN = (0.05, 0.085, 0.065)
COPPER_PIPE = (0.34, 0.25, 0.19)
BRONZE = (0.50, 0.34, 0.16)
TERRACOTTA_POT = srgb(206, 122, 84)
