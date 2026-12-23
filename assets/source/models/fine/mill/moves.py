"""How the Trip Mill moves; see ../moves.py. One turn of the shaft gives four blows, three turns one round of the count
wheel. The helve follows the pin that lifts it, falls freely and springs back once; the count lever rides on the
notched edge of its wheel."""
from mill import const
from mill.const import *
from moves import Row, moved
from workshops import moves as common

PERIOD = 3


def special(name, does, rest, film=True):
    if does.get("lifts") == "helve":
        return Row(name, 1 / PINS, lambda u: (moved(rest, axis="x", angle=LIFT_0 - lift(u / PINS)), 1.0))
    if does.get("lifts") == "box":
        y0, z0 = rest.translation.y, rest.translation.z
        y, z = spread(y0, z0, -LIFT_0)

        def place(u):
            a = spread(y, z, lift(u / PINS))
            return moved(rest, y=a[0] - y0, z=a[1] - z0), 1.0
        return Row(name, 1 / PINS, place)
    if does.get("lifts") == "lever":
        turn = lambda T: 2 * pi * (T / 3 + does["begin"])
        first = lever(0, turn)
        return Row(name, 1 / 4, lambda u: (moved(rest, axis="y", angle=first - lever(u / 4, turn)), 1.0))
    if "eighth" in does:            # the cones of the corners, at the pace of the belts: .8 m in a turn of the shaft
        return Row(name, 2 * pi * does["radius"] / 8 / .8, lambda u: (moved(rest, axis="z", angle=does["way"] * pi / 4 * u), 1.0))
    if "radius" in does and "pitch" not in does and film:       # drums, true to the belt on them
        return Row(name, 2 * pi * does["radius"] / .8, lambda u: (moved(rest, axis="x", angle=does["way"] * 2 * pi * u), 1.0))
    return common.shared(name, does, rest, film)


def split(thing, film=True):
    return common.split(thing, film)
