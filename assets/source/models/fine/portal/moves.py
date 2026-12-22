"""How the World Portal moves. T counts turns of the drive shafts. Hoops, pinions and shafts are plain wheels; the planets
of one face all loop in 216 turns. The three rings have motion="open" and wait for the game, which turns each from shut
(0) to open (1). For a film the portal opens and shuts once in PERIOD turns; FF_OPEN holds it at one value instead."""
import math
import os

from moves import Row, moved

PERIOD = 216


def soft(t):
    t = min(1, max(0, t))
    return t * t * (3 - 2 * t)


def special(name, does, rest, film=True):
    if does.get("motion") == "open" and film:
        hold = os.environ.get("FF_OPEN")

        def place(u):
            p = float(hold) if hold else soft((u - .08) / .36) * (1 - soft((u - .58) / .36))
            return moved(rest, axis=does["axis"], angle=math.radians(does["amplitude"]) * p), 1.0
        return Row(name, PERIOD, place)
    return None


def split(thing, film=True):
    return None
