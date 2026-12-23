"""How the water moves with the wheel, see ../moves.py. T counts turns of the drive shaft; the wheel makes a tenth of one.

The wheel looks the same again after one of its 36 buckets, so the water does too: each load of water goes with its
bucket for one pitch, staying level, and jumps back to where the next bucket brings the same. So every load has just the
shape that the bucket has at that place.
"""
import math

from kit import at
from moves import Row
from water_wheel import shape as s

TURNS = s.PITCH / 360 / s.RATIO         # turns of the drive shaft for one bucket


def middle(k, u):
    """The point of the bucket that a load goes with."""
    return s.polar(3.60, s.start(k, u) + 4)


def drawn(k):
    """The share of the way at which the shape of a load is taken. The first one is still filling, so late."""
    return .5 if k else .98


def load(k, high):
    outline_, _ = s.wet(k, drawn(k))
    y0, z0 = middle(k, drawn(k))[0], min((z for _, z in outline_), default=0)
    mesh = [(p - y0, q - z0) for p, q in outline_]

    def place(u):
        outline, level = s.wet(k, u)
        y, _ = middle(k, u)
        if len(outline) < 3:
            low, tall = min(z for _, z in s.board(s.start(k, u), .5)), 0
        else:
            low = min(z for _, z in outline)
            tall = level - low
        for _ in range(4):                      # the boards under the buckets turn a little, the water does not: keep it off them
            y += max(0, max((math.sqrt(max(0, (s.SOLE - .004) ** 2 - (low + q * tall / high) ** 2)) - (y + p) for p, q in mesh), default=0)) if tall else 0
        return at((s.MIDDLE, s.Y + y, s.AXLE + low)), tall / high
    return place


def spill(k, long):
    """A curtain from the edge of a bucket down to the race. The first one falls down, the last one falls off."""
    def place(u):
        y, z = s.board(s.start(k, u))[-1]
        z += s.AXLE - .006
        low = s.RACE - .01
        top, foot = z, low
        if k == s.SPILLS[0]:
            foot = max(low, z - (z - low) * min(1, max(0, u - .10) / .45) ** 1.6)
        if k == s.SPILLS[-1]:
            top = max(low, z - (z - low) * min(1, max(0, u - .35) / .45) ** 1.6)
        return at((s.MIDDLE, s.Y + y, top)), max(0, top - foot) / long
    return place


def special(name, does, rest, film=True):
    if "load" in does:
        return Row(name, TURNS, load(does["load"], does["high"]))
    if "spills" in does:
        return Row(name, TURNS, spill(does["spills"], does["long"]))
    if "falls" in does:
        top = rest.translation.z
        return Row(name, TURNS, lambda u: (rest, (top - s.fall_end(u)) / does["long"]))
    return None


def split(thing, film=True):
    return None
