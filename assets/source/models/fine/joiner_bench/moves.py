"""How the bench moves: see motion.py for the numbers. T counts turns of the drive shaft, everything repeats after one."""
import math

from mathutils import Matrix, Vector

import kit
from joiner_bench import motion as m
from moves import Row, moved
from workshops.moves import shared

PERIOD = 1


def between(rest, a0, b0, a, b):
    """A stiff bar that stood from a0 to b0 at rest and now goes from a to b, turned as little as can be."""
    a0, b0, a, b = map(Vector, (a0, b0, a, b))
    turn = (b0 - a0).rotation_difference(b - a).to_matrix().to_4x4()
    return Matrix.Translation(a) @ turn @ Matrix.Translation(-a0) @ rest


def link_ends(u):
    y, z = m.crank_ends(u)[1]
    return (-m.ECC_X, y, z), (*m.lug(m.plate_angle(u)), m.PLATE)


def press_ends(u):
    t = m.press_angle(u)
    return m.press_strap(u, t)[1], m.press_pin(t)


def special(name, does, rest, film=True):
    def row(place, turns=1, key=name):
        return Row(key, turns, lambda u: (place(u), 1.0))
    if "jaw" in does:
        first = m.jaw(0)
        return row(lambda u: moved(rest, x=m.SLIDE * (m.jaw(u) - first), z=-m.SINK * (m.jaw(u) - first)))
    if name == "scroll_plate":
        first = m.plate_angle(0)
        return row(lambda u: moved(rest, axis="z", angle=m.plate_angle(u) - first))
    if name.startswith("mallet_"):
        plan = next(k["plan"] for k in m.MALLETS if k["name"] == name[7:])
        first = m.raised(plan, 0)
        return row(lambda u: moved(rest, axis="x", angle=-m.LIFT * (m.raised(plan, u) - first)))
    if name == "bell_crank":
        first = m.crank_angle(0)
        return row(lambda u: moved(rest, axis="x", angle=m.crank_angle(u) - first))
    if name == "long_rod":
        def place(u):
            y, z = m.eccentric(u)
            out = kit.turned(m.rod_lean(u)) @ kit.turned(-m.rod_lean(0)) @ rest.to_3x3().to_4x4()
            out.translation = (rest.translation.x, y, z)
            return out
        return row(place)
    if name == "link":
        return row(lambda u: between(rest, *link_ends(0), *link_ends(u)))
    if name == "press_rod":
        return row(lambda u: between(rest, *press_ends(0), *press_ends(u)))
    if name == "press_strap":
        def place(u):
            return Matrix.Translation((m.ECC_X, *m.press_eccentric(u))) @ kit.turned(m.press_strap(u, m.press_angle(u))[0])
        return row(place)
    if name == "press_screw":
        first = m.press_angle(0)
        return row(lambda u: moved(rest, z=m.platen(u) - m.platen(0), axis="z", angle=m.press_angle(u) - first))
    if name == "platen":
        return row(lambda u: moved(rest, z=m.platen(u) - m.platen(0)))
    if "eighth" in does:                # the cones of a corner look the same after an eighth of a turn
        return Row(name, 2 * math.pi * does["radius"] / 8 / .8, lambda u: (moved(rest, axis="z", angle=does["way"] * math.pi / 4 * u), 1.0))
    return shared(name, does, rest, film)


def split(thing, film=True):
    return None
