"""Aedicules at 22.5 and 67.5: canvas of the Madonna with St Nicholas, fresco of the Coronation, the two inscribed slabs, the spotlight."""

import math

import numpy as np

import dims as D
import kit
from parts.fit_kit import at, block, moved, rail, rectangle
from parts.fit_ornament import ball, disc, tube, turned
from parts.fit_west_kit import (
    BRASS, CORONATION, NICHOLAS, THIN_CAPITALS, WEATHERED, WHITE, engraving, projected, put, slab_front, solid, stand,
)

R, PLATE_Y = D.ROTUNDA_R, -0.10
NICHE_HALF, Z_NICHE_TOP = D.AEDICULE_NICHE_HALF_WIDTH, D.Z_AEDICULE_NICHE[1]
Z_SILL = D.Z_AEDICULE_PODIUM + 0.186 - 0.020
PODIUM_HALF, PODIUM_FRONT = 1.95, R - 1.36
Z_SHELF = 1.668
INK, SLAB_1588 = "marble_bigio", "art_slab_1588"
LIGHT_FONT = "Candaral.ttf"


def flat_picture(mb, corners, mat, crop=(0.0, 1.0, 0.0, 1.0)):
    u0, u1, v0, v1 = crop
    mb.face(corners, [(u0, v0), (u1, v0), (u1, v1), (u0, v1)], mat)


def st_nicholas():
    """Tall canvas that closes the niche, with black gaps at both sides and small brass clips."""
    mb, half = kit.MeshBuilder("Fit_Canvas_StNicholas"), 0.820
    z0, z1, y = Z_SILL + 0.004, Z_NICHE_TOP - 0.006, 0.012
    mb.wall(kit.plane_map((0, 0.040, 0)), -NICHE_HALF, NICHE_HALF, Z_SILL, Z_NICHE_TOP, "void_dark", dx=5)
    corners = [(-half, -y, z0), (half, -y, z0), (half, -y, z1), (-half, -y, z1)]
    flat_picture(mb, corners, "art_madonna_cintola", (0.0, 1.0, 0.030, 0.970))
    mb.box(-half, half, -y, 0.020, z0, z1, "wood_beam", skip="yYz")
    for side in (-1, 1):
        for z in (2.35, 3.30, 4.25, 5.10):
            a, b = sorted((side * (half - 0.012), side * (half + 0.026)))
            block(mb, a, b, -y - 0.004, -y + 0.006, z, z + 0.022, BRASS, 0.0015)
            ball(mb, (side * (half + 0.017), -y - 0.004, z + 0.011), 0.0045, BRASS, 4, 8)
    put(solid(mb), NICHOLAS, (0, R + PLATE_Y - 0.002))


def ragged(points, seed, amount=0.012, steps=5):
    """Broken edge between the corner points."""
    rng, out = np.random.default_rng(seed), []
    for a, b in zip(points, points[1:] + points[:1]):
        for t in np.arange(steps) / steps:
            out.append(tuple(np.array(a) + (np.array(b) - a) * t + rng.uniform(-amount, amount, 2)))
    return out


def scrap(mb, place, outline, crop):
    """Piece of old plaster whose picture is a crop of the fresco. place(a, b) -> point; outline in metres."""
    a, b = np.array(outline).T
    u0, u1, v0, v1 = crop
    uvs = [(u0 + (u1 - u0) * (p - a.min()) / np.ptp(a), v0 + (v1 - v0) * (q - b.min()) / np.ptp(b)) for p, q in outline]
    points = [place(p, q) for p, q in outline]
    for k in range(1, len(points) - 1):
        mb.face([points[0], points[k], points[k + 1]], [uvs[0], uvs[k], uvs[k + 1]], "art_coronation")


def coronation():
    """Damaged fresco on the back wall, scraps of painted plaster on the right cheek and on the soffit."""
    mb, half, depth = kit.MeshBuilder("Fit_Coronation"), NICHE_HALF, D.AEDICULE_NICHE_DEPTH[CORONATION]
    back = depth - 0.011
    mb.picture([(-half, back, Z_SILL), (half, back, Z_SILL), (half, back, Z_NICHE_TOP), (-half, back, Z_NICHE_TOP)], "art_coronation")
    cheek = ragged([(0.10, 4.28), (0.40, 4.36), (0.42, 4.95), (0.34, 5.28), (0.16, 5.18), (0.06, 4.72)], 5)
    scrap(mb, lambda p, q: (half - 0.0015, p, q), [(p, q) for p, q in cheek], (0.84, 0.99, 0.46, 0.86))
    for seed, (x, y) in ((6, (-0.66, 0.34)), (7, (0.52, 0.30))):
        patch = ragged([(-0.13, -0.07), (0.15, -0.09), (0.18, 0.07), (-0.10, 0.09)], seed, 0.016)
        scrap(mb, lambda p, q, x=x, y=y: (x + p, y - q, Z_NICHE_TOP - 0.0015), patch, (0.10 + 0.4 * (seed == 7), 0.42 + 0.4 * (seed == 7), 0.55, 0.66))
    put(solid(mb), CORONATION, (0, R + PLATE_Y))
    spotlight()


def spotlight():
    """Small white lamp on the sill that lights the fresco."""
    mb = kit.MeshBuilder("Fit_Coronation_Spot")
    turned(mb, [(0.0, 0.0), (0.030, 0.0), (0.030, 0.006), (0.010, 0.008), (0.008, 0.030)], "plastic_white", 20)
    with moved(mb, at(0, 0, 0.056, tilt=-55)):
        turned(mb, [(0.0, -0.038), (0.030, -0.036), (0.036, -0.030), (0.036, 0.030), (0.033, 0.034)], "plastic_white", 24)
        turned(mb, [(0.033, 0.034), (0.030, 0.026), (0.0, 0.026)], "lamp_lens", 24)
    tube(mb, [(0.0, -0.028, 0.040), (0.10, -0.060, 0.004), (0.55, -0.075, 0.004), (0.80, -0.060, 0.004)], 0.0030, "plastic_white", 5)
    stand(mb, CORONATION, (0.13, R + PLATE_Y - 0.09), Z_SILL + 0.001)


CONSECRATION = [
    "IN · NOIE · D · N · IESV · XPI · AN · INCAR · EIVSD · MCCIX · AN · VERO · XI · PONT",
    "D · INNOC · III · PP · MENSIS · MAII · DIE · XVIII · CONSEC · EST · ISTVD · ALTARE",
    "AD · HON · DEI · ET · B · LAVRENTII · MARTIRIS · PER · MANVS · D · PETRI · VEN",
    "PORTVEN · EPI · IN · QVO · PRETIOS · RELIQ · RECONDVNTVR · SCILICET",
    "DE · VEST · ET · SEPVLCRO · D · M · DE · PALLIO · S · ANGELI · DE · RELIQVIIS",
    "S · LAVRENTII · M · DE · RELIQ · S · LVCAE · S · SIXTI · PP · SS · COSMAE · ET · DAM",
    "S · SEBASTIANI · SS · MARCI · ET · MARCELLIANI · SS · XL · MARTIRVM",
    "S · CAESARII · M · S · CIRIACI · M · B · BLASII · M · SS · TEODOLI · ET · EXVPERIAE",
    "S · LVCILLAE · S · DAMASI · PP · S · STEPHANI · PP · SS · PRIMI · ET · FELICIANI · M",
    "SS · MARTIRVM · AQVILAE · ET · PRISCILLAE · SS · M · MARII · ET · MARTHAE",
    "S · TIBVRTII · M · S · TRANQVILLINI · M · S · AVREAE · DE · VELO · S · AGATHAE",
    "VIRGINIS · ET · MARTIRIS · ATQ3 · S · MAXIMAE · INDICTIONE · XII",
    "",
    "OCTAVIANVS · CRESCENTIVS · SACELL · HOC · LAVRAE · VVLGAMINEAE",
    "MATRIS · HAEREDITARIVM · INSTAVRATVRVS · SVPRASCRIP · VENERAN",
    "RELIQVIAS · PLVMBEA · CAPSVLA · INCLVSAS · ET · CVM · SVA · INSCRIPTIONE",
    "INTRA · ARAE · BASIM · LOCATAS · CV · REPERISSET · COMODIVS · DECENTIVSQ3",
    "VNA · CVM · ALIIS · RELIQVIIS · LACTIS · ET · SANGVINIS · INCERTORVM",
    "SANCTORVM · IN · SVPERFICIE · ARAE · PRIVS · RECONDITIS · REPOSVIT",
    "ATQ3 · IN · FRONTE · ALTARIS · INSCRIPSIT · AN · M · D · LXXXVIII",
]


def consecration_slab():
    """Slab of 1588 under the shelf, a plain white slab below it."""
    mb, rng = kit.MeshBuilder("Fit_Inscription_1588"), np.random.default_rng(1588)
    w, h, front = 0.690, 0.578, 0.022
    if SLAB_1588 == WEATHERED:
        slab_front(mb, -w / 2, w / 2, -h, 0.0, front, WEATHERED, rng, 0.003)
    else:
        with projected(mb, SLAB_1588, -w / 2, -h, w, h):
            slab_front(mb, -w / 2, w / 2, -h, 0.0, front, SLAB_1588, rng, 0.003)
    pitch, row = 0.0268, 0
    for line in CONSECRATION:
        z = -0.034 - pitch * row
        row += 1 if line else 0.55
        if line:
            width = min(0.650, 0.0092 * len(line))
            engraving(mb, line, LIGHT_FONT, 0.0150, -0.325, z, INK, y=-front - 0.0009, width=width, align="LEFT")
    slab_front(mb, -w / 2, w / 2, -1.075, -h - 0.003, 0.016, WHITE, rng, 0.002)
    put(solid(mb), CORONATION, (0, PODIUM_FRONT - 0.0045), Z_SHELF)


EPITAPH = ["ASCANIO VVLGAMINEO NOB", "ROM MINORI ANNIS SVPRA", "AETATEM ANIMI VIGORE", "PRECLARO MARTIA BOCCACCIA", "MATER TVLLI OCTAVIANI AC IO", "BAPTISTE ETIA DVLCISS", "FILIOR AC IO AVGVSTINI", "VVLGAMINEI CONIVGIS CARISS", "PREDEFVNCTORVM OSSIBVS HVC", "TRANSLATIS AC VNA POSITIS", "RELIQVO SENECTVTIS SVE", "PRESIDIO ORBATA", "H M P VIX AN XXI MEN VIII", "D XIX OBIIT KL APR", "M D XXX"]


def epitaph_slab():
    """Slab of Ascanio Vulcamineo on the side of the podium toward the royal tomb: three medallions with crowned heads above the text."""
    mb, rng = kit.MeshBuilder("Fit_Slab_Vulcamineo"), np.random.default_rng(1530)
    w, h, front = 0.500, 1.070, 0.026
    slab_front(mb, -w / 2, w / 2, -h, 0.0, front, WEATHERED, rng, 0.004)
    with moved(mb, at(0, -front, 0)):
        for x in (-0.155, 0.0, 0.155):
            with moved(mb, at(x, 0, -0.115)):
                medallion(mb)
        for k, line in enumerate(EPITAPH):
            engraving(mb, line, THIN_CAPITALS, 0.0265, 0.0, -0.275 - 0.0505 * k, INK, width=min(0.455, 0.0195 * len(line)))
    put(solid(mb, 38.0), CORONATION, (-PODIUM_HALF - 0.0045, R - 0.42), Z_SHELF, (-1, 0))


def medallion(mb, r=0.062):
    """Sunk disc with a small crowned head in relief."""
    disc(mb, [r, 0.97 * r, 0.88 * r, 0.84 * r, 0.0], [0.0004, 0.006, 0.006, 0.0008, 0.0008], WEATHERED, 32)
    ball(mb, (0, -0.002, -0.004), 0.024, WEATHERED, 8, 14, flat=1.2)
    ball(mb, (0, -0.024, -0.008), 0.0055, WEATHERED, 4, 7)
    ball(mb, (0, 0.0, -0.046), 0.022, WEATHERED, 6, 12, flat=0.7)
    for side in (-1, 1):
        ball(mb, (side * 0.022, -0.004, 0.002), 0.010, WEATHERED, 5, 8, flat=1.6)
    for k in range(-2, 3):
        a = 0.36 * k
        tube(mb, [(0.026 * math.sin(a), -0.018, 0.016 + 0.004 * math.cos(a)), (0.036 * math.sin(a), -0.014, 0.036 + 0.004 * math.cos(a))], [0.0042, 0.0022], WEATHERED, 5)
    rail(mb, rectangle(-0.026, 0.026, 0.012, 0.021), [(0.012, 0.0), (0.023, 0.001), (0.023, 0.004)], WEATHERED)


def build():
    for part in (st_nicholas, coronation, consecration_slab, epitaph_slab):
        part()
