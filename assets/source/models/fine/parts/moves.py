"""How the pieces of a belt move, see ../moves.py. T counts lengths of 4 m that the belt has run, as in crates/drawing."""
import math

from moves import Row, moved

LONG = 4.0


def special(name, does, rest, film=True):
    if "tray" in does:                  # of a lift, one for each metre of chain
        from mathutils import Matrix

        from parts import lift
        piece, k = does["tray"], does["number"]
        base = rest @ Matrix.Translation(lift.way(piece, k)).inverted()
        return Row(name, 1 / LONG, lambda u: (base @ Matrix.Translation(lift.way(piece, k + u)), 1.0), phase=.7 if piece == "down" else 0)
    if "way" not in does:
        return None
    if "pitch" not in does and "eighth" not in does:             # a drum or a turntable turns on and on
        around = 2 * math.pi * does["radius"]
        return Row(name, around / LONG, lambda u: (moved(rest, axis=does["spin"], angle=does["way"] * 2 * math.pi * u), 1.0))
    if "eighth" in does:                # a cone that looks the same after an eighth of a turn
        return Row(name, 2 * math.pi * does["radius"] / 8 / LONG, lambda u: (moved(rest, axis="z", angle=does["way"] * math.pi / 4 * u), 1.0))
    step = does["way"] * does["pitch"]  # slats and links look the same after each of them
    if "radius" in does:
        return Row(name, does["pitch"] / LONG, lambda u: (moved(rest, axis="x", angle=step / does["radius"] * u), 1.0))
    return Row(name, does["pitch"] / LONG, lambda u: (moved(rest, **{does["slide"]: step * u}), 1.0))


def split(thing, film=True):
    return None
