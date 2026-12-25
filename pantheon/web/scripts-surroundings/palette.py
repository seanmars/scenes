"""Paints and stone tones as linear RGB multipliers of the neutral textures."""

from tint_kit import scaled, srgb

TRAVERTINE = (1.28, 1.24, 1.16)
TRAVERTINE_CLEAN = (1.42, 1.40, 1.34)
KERB_STONE = (1.0, 0.97, 0.90)
PAINT = {"walnut": srgb(98, 64, 40), "oxblood": srgb(96, 38, 32)}
IRON = scaled((1, 1, 1), 0.075)
IRON_GREEN = (0.05, 0.085, 0.065)
BRONZE = (0.50, 0.34, 0.16)
TERRACOTTA_POT = srgb(226, 136, 94)
