"""Plan of the piazza and height of the land around it. Blender axes, metres, +x = west, -y = north."""

import math

from mathutils import Vector, noise
from tint_kit import catmull

GROUND = -0.45
HALF_WIDTH, NORTH, SOUTH, CORNER = 38.0, -109.0, 43.0, 8.0
CENTRE = (0.0, (NORTH + SOUTH) / 2)
COBBLE_HALF = 112.0  # the cobbles of pantheon.glb end at 110 m, so the land may only dip behind them
KERB_WIDTH, KERB_RISE = 0.34, 0.13
TIBER = [(620, -1700), (560, -1150), (760, -760), (980, -560), (860, -260), (900, 120), (720, 480), (420, 820), (330, 1250), (520, 1800)]
RIVER = [p.to_2d() for p in catmull([(x, y, 0) for x, y in TIBER], 6)]
RIVER_LEVEL, RIVER_HALF = GROUND - 4.2, 40.0
HILLS = [
    # azimuth in degrees from north through west, distance, height, angular width, radial width
    (62, 3600, 125, 17, 900), (102, 2100, 78, 16, 420), (128, 2600, 70, 14, 520), (318, 1500, 44, 13, 330), (286, 1900, 46, 16, 420),
    (252, 2100, 48, 16, 460), (214, 2100, 44, 13, 420), (186, 2300, 46, 12, 420), (20, 4300, 95, 20, 800), (345, 4600, 80, 18, 800), (232, 5200, 150, 26, 900), (165, 4700, 70, 26, 900),
]


def smoothstep(low, high, value):
    t = min(max((value - low) / (high - low), 0.0), 1.0)
    return t * t * (3 - 2 * t)


def paving_distance(x, y):
    """Metres to the edge of the paving, negative on the piazza."""
    half_y = (SOUTH - NORTH) / 2
    qx, qy = abs(x - CENTRE[0]) - HALF_WIDTH + CORNER, abs(y - CENTRE[1]) - half_y + CORNER
    return math.hypot(max(qx, 0.0), max(qy, 0.0)) + min(max(qx, qy), 0.0) - CORNER


def paving_edge(step=1.6, arc=14):
    """Outline of the paving, counter-clockwise from above, first point not repeated."""
    corners = [(HALF_WIDTH, NORTH, -90), (HALF_WIDTH, SOUTH, 0), (-HALF_WIDTH, SOUTH, 90), (-HALF_WIDTH, NORTH, 180)]
    arcs = []
    for x, y, start in corners:
        cx, cy = x - math.copysign(CORNER, x), y - math.copysign(CORNER, y - CENTRE[1])
        arcs.append([(cx + CORNER * math.cos(a), cy + CORNER * math.sin(a)) for a in (math.radians(start + 90 * k / arc) for k in range(arc + 1))])
    points = []
    for line, after in zip(arcs, arcs[1:] + arcs[:1]):
        points += line
        (ax, ay), (bx, by) = line[-1], after[0]
        count = round(math.hypot(bx - ax, by - ay) / step)
        points += [(ax + (bx - ax) * k / count, ay + (by - ay) * k / count) for k in range(1, count)]
    return points


def river_distance(x, y):
    p = Vector((x, y))
    nearest = math.inf
    for a, b in zip(RIVER, RIVER[1:]):
        t = max(0.0, min(1.0, (p - a).dot(b - a) / (b - a).length_squared))
        nearest = min(nearest, (p - a.lerp(b, t)).length)
    return nearest


def hills(x, y, r):
    azimuth = math.degrees(math.atan2(x, -y)) % 360
    total = 0.0
    for centre, distance, top, spread, depth in HILLS:
        delta = (azimuth - centre + 180) % 360 - 180
        total += top * math.exp(-((delta / spread) ** 2)) * math.exp(-(((r - distance) / depth) ** 2))
    return total


def ground_height(x, y):
    """Lawn around the piazza, rolling meadow behind it, true hills of Rome on the horizon."""
    d, r = paving_distance(x, y), math.hypot(x, y)
    if d <= 0:
        return GROUND
    swell = 0.5 + 0.5 * noise.fractal(Vector((x / 75, y / 75, 1)), 0.9, 2.1, 3)
    lawn = KERB_RISE - 0.02 + 0.05 * smoothstep(0.3, 5, d) + 0.75 * smoothstep(12, 130, d) * max(swell, 0.0)
    roll = noise.fractal(Vector((x / 230, y / 230, 4)), 0.8, 2.1, 3)
    grain = noise.fractal(Vector((x / 420, y / 420, 2)), 0.9, 2.1, 4)
    far = smoothstep(500, 1800, r)
    height = lawn + smoothstep(130, 480, d) * (5.0 * roll + 2.0) + far * (hills(x, y, r) * (1 + 0.28 * grain) + 9 * grain + 5)
    if max(abs(x), abs(y)) > COBBLE_HALF:
        bank = river_distance(x, y)
        valley = 1 - smoothstep(RIVER_HALF - 6, RIVER_HALF + 130, bank)
        height += (RIVER_LEVEL - GROUND - 1.5 - height) * valley
    return GROUND + height
