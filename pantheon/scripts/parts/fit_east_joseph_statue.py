"""St Joseph with the Child in the middle niche: engraved base, pedestal of the Child, metal halo and lily staff, spotlight."""

import math

import numpy as np
from mathutils import Matrix, Vector

import kit
import orders
from parts import fit_kit
from parts import cladding as cl
from parts import fit_east_joseph_kit as jk
from parts import fit_ornament as ornament

Z_SILL, Z_BASE, Z_PEDESTAL = 2.32, 2.485, 3.000
BASE_X, BASE_Y = (-0.622, 0.602), (25.58, 26.34)
PEDESTAL = (-0.622, -0.234, 25.60, 26.04)
STATUE, STATUE_H = (0.179, 25.980, 2.4255), 2.50
STATUE_SHAPE = Matrix(((0.978, 0, 0, 0), (0, 0.95, -0.05, 0), (0, 0.18, 1.128, 0), (0, 0, 0, 1)))
STAFF_TOP, STAFF_LEAN, STAFF_TURN = (0.702, 25.608, 4.648), (0.060, -0.600, 1.0), -40.0
HALO = (0.088, 26.192, 5.215)

FLOWERS = [((-0.015, -0.035, 0.150), (0.0, -1.0, 0.25)), ((0.055, -0.020, 0.300), (0.25, -0.9, 0.45)), ((-0.155, -0.010, 0.120), (-0.9, -0.35, -0.25)), ((0.145, -0.010, 0.125), (0.9, -0.40, -0.25))]
BUDS = [((-0.040, 0.0, 0.330), (-0.55, -0.10, 0.80)), ((-0.100, 0.0, 0.245), (-0.65, -0.15, 0.72)), ((0.120, 0.0, 0.265), (0.60, -0.30, 0.70))]


def statue_base():
    """Engraved slab, the pedestal of the Child with a thin plinth under his feet, and the signature on the foot block."""
    c = cl.Cladding("Fit_JosephStatueBase")
    c.mb.box(*BASE_X, *BASE_Y, Z_SILL, Z_BASE, jk.WHITE, skip="z")
    x0, x1, y0, y1 = PEDESTAL
    path = cl.PlanPath([(x0, y1), (x0, y0), (x1, y0), (x1, y1)], closed=True)
    cap = [(0.0, 2.845), *orders.cavetto((0.004, 2.850), (0.020, 2.874), 4), (0.024, 2.877), (0.024, 2.890), *orders.cyma_recta((0.028, 2.893), (0.046, 2.962), 8)]
    lip = [(0.050, 2.965), (0.050, 2.996), (0.046, Z_PEDESTAL)]
    c.course([(0.008, Z_BASE), (0.008, 2.576), (0.0, 2.582), *cap, *lip], path, 0, jk.WHITE)
    jk.lid(c.mb, [path.ring(k, [(0.046, 0)])[0] for k in range(4)], Z_PEDESTAL, jk.WHITE)
    c.mb.box(-0.605, -0.215, 25.690, 26.04, Z_PEDESTAL, 3.024, jk.WHITE, skip="z")
    fit_kit.printed_letters(c.mb, "IESVS", jk.ROMAN, 0.058, (x0 + x1) / 2, 2.700, jk.BIGIO, y=y0)
    fit_kit.printed_letters(c.mb, "S·IOSEPH·I", jk.ROMAN, 0.072, -0.285, 2.372, jk.WEATHERED, y=BASE_Y[0])
    fit_kit.printed_letters(c.mb, "TERRAS", jk.ROMAN, 0.072, 0.355, 2.372, jk.WEATHERED, y=BASE_Y[0])
    fit_kit.printed_letters(c.mb, "VINCENTII FLORENTIN", jk.ROMAN, 0.0150, 0.460, 2.573, jk.BIGIO, y=25.605, width=0.165)
    fit_kit.printed_letters(c.mb, "OPVS", jk.ROMAN, 0.0150, 0.458, 2.550, jk.BIGIO, y=25.601)
    return c.mb.to_mesh()


def spotlight():
    """Small grey floodlight in front of the statue with its cable hanging over the pedestal."""
    mb = kit.MeshBuilder("Fit_JosephSpotlight")
    body = [(0.0, 0.0), (0.030, 0.0), (0.034, 0.004), (0.034, 0.020), (0.046, 0.026), (0.048, 0.030), (0.048, 0.108), (0.044, 0.114), (0.0, 0.114)]
    ornament.turned(mb, body, "steel_brushed", 32)
    for k in range(28):
        with fit_kit.moved(mb, fit_kit.at(turn=360 * k / 28)):
            mb.box(-0.0015, 0.0015, -0.056, -0.046, 0.034, 0.080, "steel_brushed", skip="Y")
    cable = fit_kit.curve([(0.03, 0.02, 0.01), (0.10, -0.03, 0.004), (0.16, -0.40, 0.003), (0.15, -0.440, -0.03), (0.02, -0.420, -0.13), (-0.16, -0.425, -0.10), (-0.24, -0.440, -0.02), (-0.27, -0.39, 0.004), (-0.30, 0.0, 0.003)], 8)
    ornament.tube(mb, cable, 0.0035, "plastic_black", 6)
    return fit_kit.finish(mb)


def standing(place, direction):
    """Matrix that turns the local Z axis into direction at a place."""
    return Matrix.Translation(place) @ Vector(direction).to_track_quat("Z", "Y").to_matrix().to_4x4()


def lily_flower(mb):
    """Open lily of six recurved petals with stamens; the axis is +Z and the stem ends at the origin."""
    ornament.turned(mb, [(0.007, -0.040), (0.010, -0.020), (0.016, 0.0), (0.024, 0.022), (0.020, 0.022), (0.0, 0.004)], jk.BRONZE, 12)
    for k in range(6):
        inner = k % 2
        with fit_kit.moved(mb, fit_kit.at(turn=60 * k)):
            spine = fit_kit.curve([(0, -0.010, 0.0), (0, -0.026, 0.032), (0, -0.058, 0.056), (0, -0.090 + 0.008 * inner, 0.050 + 0.010 * inner), (0, -0.104 + 0.010 * inner, 0.032 + 0.014 * inner)], 4)
            ornament.blade(mb, spine, 0.031 - 0.004 * inner, jk.BRONZE, fold=0.30)
        with fit_kit.moved(mb, fit_kit.at(turn=60 * k + 30)):
            ornament.tube(mb, [(0, -0.003, 0.004), (0, -0.010, 0.034), (0, -0.020, 0.052)], [0.0016, 0.0014, 0.0030], jk.BRONZE, 5)


def lily_bud(mb):
    profile = [(0.006, -0.030), (0.008, 0.0), (0.017, 0.022), (0.024, 0.052), (0.024, 0.078), (0.014, 0.104), (0.0, 0.116)]
    ornament.turned(mb, profile, jk.BRONZE, 18, ornament.lobed(6, 0.16))


def lily_staff():
    """Dark metal top of the staff: ring, collar leaves, four open lilies and three buds."""
    mb = kit.MeshBuilder("Fit_JosephLilyStaff")
    pipe = [(0.0, -0.020), (0.033, -0.020), (0.033, 0.120), (0.0365, 0.124), (0.0365, 0.140), (0.031, 0.146), (0.027, 0.200), (0.022, 0.260), (0.0, 0.262)]
    ornament.turned(mb, pipe, jk.BRONZE, 24)
    for z, size, count in ((0.150, 0.090, 4), (0.225, 0.075, 5)):
        for k in range(count):
            with fit_kit.moved(mb, fit_kit.at(turn=360 * k / count + 60 * z, z=z)):
                spine = fit_kit.curve([(0, -0.024, 0.0), (0, -0.034, 0.45 * size), (0, -0.050, 0.80 * size), (0, -0.078, size)], 4)
                ornament.blade(mb, spine, 0.020, jk.BRONZE, fold=0.35)
    crown = Vector((0, 0, 0.225))
    for places, shape, stem in ((FLOWERS, lily_flower, 0.035), (BUDS, lily_bud, 0.028)):
        for place, direction in places:
            end, axis = crown + Vector(place), Vector(direction).normalized()
            path = fit_kit.curve([crown, crown.lerp(end, 0.55) + Vector((0, 0, 0.012)), end - axis * stem], 6)
            ornament.tube(mb, path, np.linspace(0.0105, 0.0065, len(path)), jk.BRONZE, 7)
            with fit_kit.moved(mb, standing(end, axis)):
                shape(mb)
    return fit_kit.finish(mb)


def halo():
    """Thin metal ring behind the head; an upright bar carries it and a peg fixes the bar to the head."""
    mb, r = kit.MeshBuilder("Fit_JosephHalo"), 0.200
    ring = [(r * math.sin(a), 0, r * math.cos(a)) for a in np.linspace(0, 2 * math.pi, 49)[:-1]]
    ornament.tube(mb, ring, 0.0085, jk.BRONZE, 8, closed=True)
    ornament.tube(mb, [(0, 0, -r), (0, 0, r)], 0.004, jk.BRONZE, 6)
    ornament.tube(mb, [(0, 0, -0.09), (0, -0.05, -0.09)], 0.005, jk.BRONZE, 6)
    return fit_kit.finish(mb)


def build():
    jk.put(statue_base(), jk.CHAPEL)
    jk.put(spotlight(), jk.CHAPEL, (0.10, 25.50), Z_SILL + 0.002)
    if figure := fit_kit.sculpture("joseph_statue", jk.WEATHERED, STATUE_H):
        figure.transform(STATUE_SHAPE)
        jk.put(figure, jk.CHAPEL, STATUE[:2], STATUE[2])
        staff = lily_staff()
        staff.transform(standing((0, 0, 0), STAFF_LEAN) @ Matrix.Rotation(math.radians(STAFF_TURN), 4, "Z"))
        jk.put(staff, jk.CHAPEL, STAFF_TOP[:2], STAFF_TOP[2])
        jk.put(halo(), jk.CHAPEL, HALO[:2], HALO[2])
