"""Builds assets/city/city.glb and city.json. Run: blender -b --factory-startup -P scripts-city/build_city.py"""

import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import city_kit
import details
import facades
import fountain
import houses
import modules
import skyline
import street
from build_report import report
from city_kit import CityBuilder
from city_plan import GROUND, HOUSES


def main():
    started = time.time()
    city_kit.reset_scene()
    builders = {"glass": CityBuilder("WindowGlass"), "shop": CityBuilder("ShopGlass")}
    ctx = facades.CityContext(builders, modules.build_all())
    street.make_meshes(ctx)
    details.make_meshes(ctx)
    rows, facts = houses.build(ctx)
    for part in (fountain, street, skyline):
        part.build(ctx, facts)
    for mb in (*rows.values(), *builders.values()):
        mb.to_object("City")
    report()
    city_kit.export_glb(city_kit.OUT / "city.glb")
    masses = [[h.x0, h.x1, h.y0, h.y1, round(h.eave, 2)] for h in HOUSES]
    city_kit.write_json(city_kit.OUT / "city.json", dict(lamps=ctx.lamps, jets=ctx.jets, waters=ctx.waters, masses=masses, ground=GROUND, landmarks=skyline.LANDMARK_LABELS))
    print(f"BUILT in {time.time() - started:.0f}s, {(city_kit.OUT / 'city.glb').stat().st_size / 1e6:.1f} MB")


main()
