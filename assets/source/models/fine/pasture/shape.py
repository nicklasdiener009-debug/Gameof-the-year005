"""Places and sizes that the areas of the pasture, its movements and its far shapes share, and small helpers.

The hall stands along x 0 from the south to the belt out in the north, the byre goes off from it to the east. x east, y north.
"""
from parts.house import *
from parts.machine import SHAFT

PITCH = 46
TAN = math.tan(math.radians(PITCH))
COS = math.cos(math.radians(PITCH))
# hall: half its width at the eaves, height of the thatch's underside there, its two ends, its frames
HALL, HALL_EAVES, HALL_Y, FRAMES = 1.95, 2.45, (-1.70, 7.60), (-1.60, 2.75, 4.10, 7.42)
# byre: the same, along x
BYRE, BYRE_EAVES, BYRE_X, BYRE_Y, STALLS = 1.80, 2.20, (1.95, 7.58), 5.80, (4.75, 7.42)
OVER, STRAW = .45, .26                  # how far the thatch goes on beyond the wall, how thick it is
FLOOR = .10

# the washing wheel: teeth on its rim, a pinion on the drive shaft, a doffer above that takes the goods off it
MODULE = .0245
TEETH, PINION, SMALL = 96, 12, 24
GEAR_X = -.56                           # where these three run
WHEEL_Z, APART = 1.36, (TEETH + PINION) * MODULE / 2
WHEEL_Y = math.sqrt(APART ** 2 - (SHAFT - WHEEL_Z) ** 2)
RIM = 1.06                              # radius of the wheel's rims, the boards stand out from there to 1.12
LEAN = math.radians(50)                 # how high the doffer stands over the wheel, seen from its axle
TAKE = (TEETH + SMALL) * MODULE / 2
DOFF_Y, DOFF_Z = WHEEL_Y + TAKE * math.cos(LEAN), WHEEL_Z + TAKE * math.sin(LEAN)
TROUGH, WATER = (-.74, .63, .10, 2.53, .72), .60      # west, east, south, north, top

# the line of hooks: a chain round two wheels of 24 teeth. One hook passes with every turn of the shaft.
ROUND, HOOKS, LINKS, CHAIN = .50, 24, 72, 2.90
LOOP = 6 * pi * ROUND                   # so long that 24 turns of the shaft at an eighth bring it round once
SOUTH, NORTH = 3.42, 3.42 + 2 * pi * ROUND
LAY = 3.12                              # height of the short shaft that drives it, over y SOUTH
STRAP_X, PULLEYS = .80, (.115, .230)    # the leather belt up to it


def way(u):
    """The line of hooks after the share u of its round: from its southern point west, north, over the belt, back in the
    east. Gives x, y and the direction as an angle."""
    s, quarter_, straight = u % 1 * LOOP, pi * ROUND / 2, 2 * pi * ROUND
    if s < quarter_:
        a = s / ROUND
        return -ROUND * math.sin(a), SOUTH - ROUND * math.cos(a), pi - a
    s -= quarter_
    if s < straight:
        return -ROUND, SOUTH + s, pi / 2
    s -= straight
    if s < 2 * quarter_:
        a = s / ROUND
        return -ROUND * math.cos(a), NORTH + ROUND * math.sin(a), pi / 2 - a
    s -= 2 * quarter_
    if s < straight:
        return ROUND, NORTH - s, -pi / 2
    a = (s - straight) / ROUND
    return ROUND * math.cos(a), SOUTH - ROUND * math.sin(a), -pi / 2 - a


def on_way(u, count=LINKS):
    """Where a link stands whose first pin has come so far: it reaches back to the next pin."""
    (x, y, _), (p, q, _) = way(u), way(u - 1 / count)
    return at(((x + p) / 2, (y + q) / 2, CHAIN), turned(0, 0, math.atan2(y - q, x - p)))


# Near by a model may have eight surfaces. What is of steel, dark oak, rope or straw takes the nearest of ours.
SAME = {"steel": "iron_forged", "iron_cast": "iron_forged", "oak_dark": "oak", "bark": "oak", "brass": "bronze", "fire": "bronze",
        "lime": "linen", "rope": "linen", "straw": "thatch"}


def eight():
    for thing, _ in parts:
        name = SAME.get(thing.name.split(".")[0])
        if name:
            if not bpy.data.materials.get(name):
                bpy.data.materials.new(name)
            thing.name = name


def rows_of(first, last, each):
    """Places from first to last, about `each` apart, both ends among them."""
    n = max(1, round(abs(last - first) / each))
    return [first + (last - first) * i / n for i in range(n + 1)]
