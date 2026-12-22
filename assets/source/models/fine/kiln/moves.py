"""How the kiln moves. PERIOD: the wave of the cam ring goes round once in 24 turns of the drive shaft."""
import math

from kiln import const
from moves import Row, moved
from workshops import moves as common

PERIOD = 24


def special(name, does, rest, film=True):
    if "cam" in does:           # a shutter stands as high as the wave under its roller
        a = math.radians(does["cam"]) - const.CREST_AT
        first = const.wave(a)
        return Row(name, 24, lambda u: (moved(rest, z=const.LIFT * (const.wave(a - 2 * math.pi * u) - first)), 1.0))
    return common.shared(name, does, rest, film)


def split(thing, film=True):
    return None
