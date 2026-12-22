"""The measures that the stone, the rings and the moves share."""
import math

from kit import turned

FLOOR = .128                            # top of the compass foot
GAP = .055                              # half of the hand's breadth between the halves
CENTRE = 1.05                           # of rings and needle
STATES = "ready used"
RADII = (.385, .450, .515)              # of the three rings
AXES = ("x", "y", "x")                  # each swings on pins in the one inside it, the first in the stone
TILT = tuple(math.radians(a) for a in (17, -22, 21))
HANG = 1.235                            # pivot of the needle's gimbal


def lean(i, s):
    """The turn of ring i, s 1 as it rests tilted, 0 level: its own on top of all inside it."""
    out = turned(0)
    for k in range(i + 1):
        a = TILT[k] * s
        out = out @ (turned(a, 0, 0) if AXES[k] == "x" else turned(0, a, 0))
    return out


def width(z):
    """Half the width of the stone at height z, east to west: nearly upright below, a lancet above .95."""
    if z <= .95:
        return .290 + .018 * math.sin(math.pi / 2 * max(0, (z - FLOOR) / (.95 - FLOOR)))
    r = 2.30
    return math.sqrt(r * r - (z - .95) ** 2) - (r - .308)


def depth(z):
    """Half its depth, south to north."""
    return .022 + .162 * max(0, width(z) - GAP - .008) / (.308 - GAP - .008)
