"""How the shaping bench moves, see ../moves.py. T counts turns of the drive shaft; the crank above makes two rounds in one,
each of them is a stroke. After six strokes, three turns, the next good lies where the last one lay.

Every node says in `runs` which of these ways it takes; `number` counts goods, dogs and links.
"""
import math

import kit
from kit import at, turned
from moves import Row, moved
from parts.machine import belt_moves
from shaping_bench import laws as l
from shaping_bench import train

PERIOD = int(l.TURNS)
STROKE = 1 / l.RATIO
NORTH, SOUTH = turned(-math.pi / 2), turned(math.pi / 2)        # own z looks north, south


def good(name, does, film):
    """raw: from the south end on, shaped: from the north end on; both are `long` in full. edge: y of a tool that cuts all
    the time, hit: angle of the crank at which a tool strikes a part of the good, one stroke for each. part: a single part."""
    k, kind = does["number"], does["kind"]

    def place(u):
        phi = 2 * math.pi * l.STROKES * u
        y = l.south(k, phi)
        belt = l.on_belt(k, phi)
        seen = 1.0 if not belt or (film and abs(y + l.LONG / 2) < 3.5 - l.LONG / 2) else 0.0
        if "part" in does:                                       # counted from the north
            p = does["part"]
            done = l.blows(k, phi, does["hit"]) > p
            return at((0, y + l.LONG - (p + .5) * l.STEP, 1.0), NORTH), seen * (done == (kind == "shaped"))
        long = l.cut(k, phi, does["edge"]) if "edge" in does else l.blows(k, phi, does["hit"]) * l.STEP
        if kind == "shaped":
            return at((0, y + l.LONG, 1.0), SOUTH), seen * long / l.LONG
        return at((0, y, 1.0), NORTH), seen * (1 - long / l.LONG)
    return Row(name, l.TURNS, place)


def special(name, does, rest, film=True):
    if "runs" not in does:
        return belt_moves(name, does, rest, film)
    runs, side = does["runs"], does.get("side", 1)
    if runs == "good":
        return good(name, does, film)
    x, y, z = rest.translation

    def stroke(place):
        return Row(name, STROKE, lambda u: (place(2 * math.pi * u), 1.0))

    def round_(place):
        return Row(name, l.TURNS, lambda u: (place(2 * math.pi * l.STROKES * u), 1.0))
    if runs == "ram":
        return stroke(lambda p: moved(rest, z=l.ram(p)))
    if runs == "rod":
        return stroke(lambda p: at((x, *l.rod(p)[:2]), turned(l.rod(p)[2])))
    if runs == "feed_rod":
        return stroke(lambda p: at((x, *l.feed_rod(p)[:2]), turned(l.feed_rod(p)[2])))
    if runs == "rocker":
        return stroke(lambda p: at((x, y, z), turned(l.rocker(p))))
    if runs == "pawl":
        py, pz = train.PAWL * math.cos(train.LEAD), -train.PAWL * math.sin(train.LEAD)
        return stroke(lambda p: at((x, y, z), turned(l.rocker(p))) @ at((0, py, pz), turned(lift(l.pawl(p)))))
    if runs == "catch":
        return stroke(lambda p: moved(rest, axis="x", angle=lift(l.catch(p))))
    if runs == "axle":
        return round_(lambda p: moved(rest, axis="x", angle=-math.pi / 3 * l.fed(p)))
    if runs == "chain":
        return stroke(lambda p: moved(rest, y=does["way"] * l.STEP * (l.fed(p) - l.fed(0))))
    if runs == "link":
        return stroke(lambda p: train.put(does["number"] * l.LINK + l.STEP * l.fed(p)))
    if runs == "dog":
        return round_(lambda p: train.put(l.dog(does["number"], p)))
    # the drop hammer
    if runs == "head":
        return stroke(lambda p: moved(rest, z=l.head(p)))
    if runs == "tongs":
        return stroke(lambda p: at((x, y, z + l.ram(p)), turned(0, -side * does["wide"] * l.tongs(p))))
    # the toggle press: links between A, the knee K, B on the platen and C on the ram's stem
    if runs == "platen":
        return stroke(lambda p: moved(rest, z=l.platen(p)))
    if runs in ("upper", "lower", "push"):
        def toggle(p):
            d = l.knee(p)
            k = (l.AX + d, l.AZ - math.sqrt(l.KNEE ** 2 - d * d))
            if runs == "push":
                return at((side * k[0], y, k[1]), turned(0, side * math.asin((k[0] - l.CX) / l.PUSH)))
            a = math.asin(d / l.KNEE)
            return at((side * l.AX, y, l.AZ), turned(0, -side * a)) if runs == "upper" else at((side * k[0], y, k[1]), turned(0, side * a))
        return stroke(toggle)
    raise ValueError(runs)


def lift(share):
    """Angle by which a pawl is lifted by a tooth."""
    return share * .15


def split(thing, film=True):
    return None
