"""Footprint plan of the city around the Pantheon. Blender axes, metres, +x = west, -y = north."""

import math
from dataclasses import dataclass

GROUND = -0.45


@dataclass(frozen=True)
class House:
    key: str
    x0: float
    x1: float
    y0: float
    y1: float
    height: float
    roof: str
    facing: str

    @property
    def eave(self):
        return GROUND + self.height

    @property
    def rotation(self):
        return {"-y": 0.0, "+x": 90.0, "+y": 180.0, "-x": -90.0}[self.facing]

    @property
    def origin(self):
        return {
            "-y": (self.x0, self.y0),
            "+x": (self.x1, self.y0),
            "+y": (self.x1, self.y1),
            "-x": (self.x0, self.y1),
        }[self.facing]

    @property
    def width(self):
        return self.x1 - self.x0 if self.facing in ("-y", "+y") else self.y1 - self.y0

    @property
    def depth(self):
        return self.y1 - self.y0 if self.facing in ("-y", "+y") else self.x1 - self.x0


PITCH = math.tan(math.radians(18.0))


def _row(prefix, facing, across, spans):
    houses = []
    for index, (a, b, height, roof) in enumerate(spans, 1):
        box = (a, b, *across) if facing in ("-y", "+y") else (*across, a, b)
        houses.append(House(f"{prefix}{index}", *box, height, roof, facing))
    return houses


HOUSES = [
    *_row("N", "+y", (-122.0, -108.0), [
        (-62.0, -34.0, 18.0, "gable"), (-34.0, -20.0, 20.5, "gable"),
        (-14.0, -2.0, 18.0, "gable"), (-2.0, 9.0, 21.5, "flat"), (9.0, 22.0, 19.2, "gable"),
        (28.0, 44.0, 20.0, "gable"), (44.0, 62.0, 18.5, "gable")]),
    *_row("W", "-x", (34.0, 48.0), [
        (-108.0, -93.0, 19.5, "gable"), (-93.0, -78.0, 17.0, "gable"), (-78.0, -61.0, 20.5, "flat")]),
    *_row("E", "+x", (-48.0, -34.0), [
        (-108.0, -95.0, 18.6, "gable"), (-95.0, -77.0, 21.5, "gable"), (-77.0, -61.0, 19.0, "gable")]),
    *_row("R", "-x", (38.5, 52.0), [
        (-54.0, -38.0, 18.5, "gable"), (-38.0, -20.0, 20.0, "flat"), (-20.0, -4.0, 16.5, "gable"),
        (-4.0, 16.0, 19.0, "gable"), (16.0, 34.0, 17.5, "gable")]),
    *_row("M", "+x", (-52.0, -38.5), [
        (-53.0, -36.0, 20.5, "gable"), (-36.0, -20.0, 17.0, "gable"), (-20.0, 0.0, 19.6, "gable"),
        (0.0, 17.0, 16.5, "flat"), (17.0, 34.0, 18.5, "gable")]),
    *_row("S", "-y", (43.0, 57.0), [
        (-52.0, -35.0, 18.0, "gable"), (-35.0, -18.0, 16.5, "gable"), (-18.0, -2.0, 19.0, "gable"),
        (-2.0, 14.0, 17.4, "flat"), (19.0, 36.0, 18.5, "gable"), (36.0, 52.0, 16.0, "gable")]),
]
BY_KEY = {house.key: house for house in HOUSES}


def ridge_height(house):
    return house.eave + PITCH * house.depth / 2 if house.roof == "gable" else house.eave
