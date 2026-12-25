"""Movable furniture and mounted equipment of the rotunda on a normal visiting day (September 2022)."""

import json

import kit
from parts import fit_furniture_barriers as barriers
from parts import fit_furniture_candelabra as candelabra
from parts import fit_furniture_desks as desks
from parts import fit_furniture_pews as pews
from parts import fit_furniture_signs as signs
from parts import fit_furniture_wall as wall

PLAN_FILE = kit.ROOT / "ref" / "interior" / "apse.json"


def plan():
    return json.loads(PLAN_FILE.read_text("utf-8"))[0]["plan"]


def build():
    layout = plan()
    pews.place_pews(layout["pews"], layout["backless_benches"])
    barriers.place_belts(layout["blue_belt_posts"]["points"])
    barriers.place_ropes(layout["dark_rope_posts"])
    candelabra.place_candelabra()
    wall.place_stations()
    wall.place_passage_items()
    wall.place_floor_items(layout)
    desks.place_desks(layout)
    signs.place_signs()
    signs.place_equipment()
