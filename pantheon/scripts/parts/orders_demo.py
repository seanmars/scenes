"""Preview row for the orders library: --parts orders_demo. Fronts face -Y; every capital and pilaster top is at its real height."""

import dims
import kit
import orders

GROUP = "OrdersDemo"
WALL_X = (9.0, 21.0)


def _wall():
    mb = kit.MeshBuilder("demo_wall")
    mb.wall(kit.plane_map((0, 0, 0)), *WALL_X, 0, 14.15, "marble_weathered")
    mb.to_object(GROUP)


def _entablature():
    profile = orders.portico_entablature_profile()
    z0 = dims.Z_PORTICO_ENTABLATURE[0]
    path = [(WALL_X[0], 4, z0), (WALL_X[0], 0, z0), (WALL_X[1], 0, z0)]
    mb = kit.MeshBuilder("demo_entablature")
    for key in ("architrave", "frieze", "cornice"):
        mb.sweep(profile[key], path, "marble_weathered")
    out, z = profile["dentil_out"], z0 + profile["dentil_z"]
    count = int((WALL_X[1] - WALL_X[0]) / profile["dentil_spacing"])
    for k in range(count):
        x = WALL_X[0] + 0.05 + k * profile["dentil_spacing"]
        mb.box(x, x + profile["dentil_width"], -out - profile["dentil_projection"], -out, z, z + profile["dentil_height"], "marble_weathered", skip="YZ")
    mb.to_object(GROUP)
    size = (profile["modillion_width"], profile["modillion_height"], profile["modillion_projection"])
    modillion = orders.modillion_mesh(*size, "marble_weathered")
    for k in range(13):
        kit.place(modillion, GROUP, (WALL_X[0] + 0.3 + 0.9 * k, -profile["modillion_out"], z0 + profile["modillion_z"]))


def build():
    kit.place(orders.column_mesh(14.15, 1.48, "granite_grey", "marble_weathered"), GROUP, (0, 0, 0))
    kit.place(orders.column_mesh(10.60, 1.12, "marble_giallo", "marble_white", flutes=24), GROUP, (4, 0, 0))
    kit.place(orders.column_mesh(5.00, 0.55, "porphyry_red", "marble_white"), GROUP, (6.5, 0, 0))
    kit.place(orders.pilaster_mesh(14.15, 1.48, 0.45, "marble_weathered", "marble_weathered"), GROUP, (11, 0, 0))
    kit.place(orders.pilaster_mesh(10.60, 1.12, 0.22, "marble_giallo", "marble_white"), GROUP, (15, 0, 0))
    kit.place(orders.pilaster_mesh(5.00, 0.55, 0.10, "marble_pavonazzetto", "marble_white"), GROUP, (18, 0, 0))
    _wall()
    _entablature()
