"""Signs, offering box and ropes in front of the St Joseph chapel, and the Assumption in the aedicule at 337.5."""

import math

import bpy
import numpy as np

import dims as D
import kit
from parts import fit_kit
from parts import cladding as cl
from parts import fit_east_joseph_kit as jk
from parts import fit_furniture_barriers as barriers
from parts import fit_furniture_signs as signs
from parts import fit_ornament as ornament

SILENCE_SIGNS = [((-2.15, 20.72), (0.10, -1)), ((1.86, 20.66), (-0.08, -1))]
LABEL_STAND = (-0.80, 21.16)
OFFERING_BOX = (0.12, 20.42)
ROPE_POSTS = [(-3.70, 20.05), (-1.95, 19.90), (-0.05, 19.86), (1.70, 19.92), (3.10, 20.35)]

PLATE_Y = -0.10
CANVAS_D = -0.010
STRIP = [(0, 0.004), (0.002, 0.009), (0.010, 0.011), (0.018, 0.009), (0.022, 0.002), (0.024, -0.010)]


def shared(name, build):
    return bpy.data.meshes.get(name) or build()


def offering_box():
    """Square brass pillar with a sloping slotted head, a blue label and a padlock."""
    mb = kit.MeshBuilder("Fit_JosephOfferingBox")
    half, top = 0.074, 0.905
    fit_kit.block(mb, -half, half, -half, half, 0.002, top, "brass", bevel=0.003, grain="z")
    fit_kit.block(mb, -0.080, 0.080, -0.080, 0.080, 0.842, 0.872, "brass", bevel=0.004)
    low, high = 0.930, 1.010
    head = [(-half, -half, top), (half, -half, top), (half, half, top), (-half, half, top)]
    crown = [(-half, -half, low), (half, -half, low), (half, half, high), (-half, half, high)]
    for k in range(4):
        n = (k + 1) % 4
        mb.face([head[k], head[n], crown[n], crown[k]], [(p[0] + p[1], p[2]) for p in (head[k], head[n], crown[n], crown[k])], "brass")
    mb.face(crown, [(p[0], p[1]) for p in crown], "brass")
    slope = math.degrees(math.atan2(high - low, 2 * half))
    with fit_kit.moved(mb, fit_kit.at(0, 0.0, (low + high) / 2 + 0.002, tilt=slope - 90)):
        mb.box(-0.030, 0.030, -0.003, 0.0, -0.034, -0.026, "void_dark", skip="Yz")
    with fit_kit.moved(mb, fit_kit.at(0, 0.066, high, tilt=-16)):
        fit_kit.block(mb, -0.070, 0.070, -0.004, 0.0, 0.004, 0.066, "plastic_white", bevel=0.001)
        fit_kit.printed_sheet(mb, -0.066, 0.066, 0.008, 0.062, "paint_blue", y=-0.004)
        fit_kit.printed_letters(mb, "OFFERTE", "arialbd.ttf", 0.028, 0.0, 0.021, "linen_white", y=-0.0055, width=0.118)
    shackle = [(half + 0.012, -0.017 * math.cos(a), 0.832 + 0.017 * math.sin(a)) for a in np.linspace(0, math.pi, 9)]
    ornament.tube(mb, [(half + 0.012, -0.017, 0.795), *shackle, (half + 0.012, 0.017, 0.795)], 0.0035, "steel_brushed", 7)
    fit_kit.block(mb, half + 0.003, half + 0.021, -0.024, 0.024, 0.752, 0.797, "steel_brushed", bevel=0.003)
    return fit_kit.finish(mb)


def assumption():
    """Dark canvas that closes the niche of the aedicule, in a thin orange-brown wooden strip."""
    c = cl.Cladding("Fit_CamasseiAssumption")
    plate = cl.flat((0, D.ROTUNDA_R + PLATE_Y, 0), (1, 0, 0))
    half, (z0, z1) = D.AEDICULE_NICHE_HALF_WIDTH, D.Z_AEDICULE_NICHE
    rect = (-half, half, z0, z1)
    c.frame(plate, rect, STRIP, "wood_oak")
    fit_kit.picture(c.mb, plate, cl.inset(rect, 0.024), CANVAS_D, "art_assumption")
    return c.mb.to_mesh()


def build():
    jk.put(assumption(), jk.ASSUMPTION)
    sign = shared("Fit_SilenceSign", signs.silence_sign)
    for number, (plan, front) in enumerate(SILENCE_SIGNS, 1):
        jk.put(sign, jk.CHAPEL, plan, 0.001, front, name=f"Fit_JosephSilenceSign_{number}")
    label = jk.put(shared("Fit_CardStand", signs.card_stand), jk.CHAPEL, LABEL_STAND, 0.001, (0.15, -1), name="Fit_JosephLabelStand")
    label.scale = (0.78,) * 3
    jk.put(offering_box(), jk.CHAPEL, OFFERING_BOX, 0.0, (0.06, -1))
    barriers.barrier([tuple(cl.world(jk.CHAPEL, p)) for p in ROPE_POSTS], jk.COLLECTION, "Fit_Rope_Joseph")
