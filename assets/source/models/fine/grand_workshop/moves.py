"""Grand Workshop: shafts, gear window, belts, heart, saw, lathe and drill are plain spins and one crank; here the two trip hammers."""
from moves import Row, moved
from workshops.moves import shared

PERIOD = 4


def special(name, does, rest, film=True):
    if "helve" in does:
        from grand_workshop.concept import lift_table
        table, late = lift_table(), does["helve"]
        at = lambda u: table[int(round((u + late) * 360)) % 360]
        return Row(name, 1, lambda u: (moved(rest, axis="x", angle=-at(u)), 1.0))
    return shared(name, does, rest, film)


def split(thing, film=True):
    return None
