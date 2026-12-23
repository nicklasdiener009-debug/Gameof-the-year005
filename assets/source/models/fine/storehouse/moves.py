"""How the storehouse moves, see ../moves.py. It has no drive shaft: a turn is .8 m of its belts, as at every belt end. The
paternoster hangs on the western belt, so it runs and stops with that. All looks the same again after 9 turns, when the
trays have gone on by one place; a tray is once round after 72.

The fill boards and the hand of the dial wait for the game, which moves them by `level`. Only in our films they rise
and sink once in 9 turns."""
import math

from mathutils import Matrix

from moves import Row, moved
from parts.machine import belt_moves

PERIOD = 9


def special(name, does, rest, film=True):
    if "link" in does or "tray" in does:
        from storehouse import works as w
        count = w.LINKS if "link" in does else w.TRAYS
        number = does["link"] if "link" in does else does["tray"]
        if "tray" in does:
            def place(u):
                (y, z), _ = w.spot(u * w.LINKS * w.P)
                return Matrix.Translation((0, y, z)), 1.0
            return Row("tray", 72, place, phase=number / count)

        def place(u):
            (y0, z0), _ = w.spot(u * w.LINKS * w.P)
            (y1, z1), _ = w.spot((u * w.LINKS + 1) * w.P)
            return Matrix.Translation((0, (y0 + y1) / 2, (z0 + z1) / 2)) @ Matrix.Rotation(math.atan2(-(y1 - y0), z1 - z0), 4, "X"), 1.0
        return Row("link", 72, place, phase=number / count)
    if "turns" in does:                 # wheels that hang on the belt; a row each, because no shaft turns them
        return Row(name, 1 / abs(does["turns"]), lambda u: (moved(rest, axis="x", angle=math.copysign(2 * math.pi * u, does["turns"])), 1.0))
    if does.get("motion") == "level" and film:
        full = lambda u: .5 - .5 * math.cos(2 * math.pi * u)
        if "rise" in does:
            return Row(name, PERIOD, lambda u: (Matrix.Translation((0, 0, does["rise"] * full(u))) @ rest, 1.0))
        return Row(name, PERIOD, lambda u: (moved(rest, axis=does["axis"], angle=math.radians(does["amplitude"]) * full(u)), 1.0))
    return belt_moves(name, does, rest, film)


def split(thing, film=True):
    return None
