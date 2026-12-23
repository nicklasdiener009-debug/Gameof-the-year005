"""How the pasture moves beyond plain wheels, see ../moves.py. T counts turns of the drive shaft.

A hook goes round once in 24 turns, so one passes over the belt with every turn, as one good leaves on the belt. Wheel and
chain wheels turn once in 8, the doffer and the short shaft once in 2. A cloth bundle can be seen from the doffer to the hopper.
"""
from moves import Row
from parts.machine import belt_moves
from pasture import shape

PERIOD = shape.HOOKS


def special(name, does, rest, film=True):
    if "way" in does and name.startswith(("link", "hook")):
        return Row("chain", PERIOD, lambda u: (shape.on_way(u), 1.0), phase=does["way"])
    if "bundle" in does:
        from pasture.works import bundle_place
        return Row("bundle", PERIOD, bundle_place, phase=does["bundle"])
    return belt_moves(name, does, rest, film)


def split(thing, film=True):
    return None
