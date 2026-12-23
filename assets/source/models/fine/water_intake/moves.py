"""How the water intake moves, see ../moves.py. T counts turns of the drive shaft; the wheel goes round once in 12."""
import math

from mathutils import Matrix

from moves import Row, moved
from power import running
from water_intake import sizes as s


def hung(f, low=0.0):
    """Where a bucket is whose pin stands f degrees past the top."""
    return Matrix.Translation((0, *s.pin(f))) @ Matrix.Rotation(s.tilt(f), 4, "X") @ Matrix.Translation((0, 0, low))


def fall(u):
    """The water that falls from one bucket after the other, two in each turn of the shaft: it leaves the lip as the bucket
    tips, reaches the launder, and its end falls after it. u 0: a pin stands at the top."""
    f = (u if u < .7 else u - 1) * 15
    y, z = s.lip(f)
    end = 5.93
    long = (z - end) * s.smooth(-3, -.5, f)
    z -= (z - end) * s.smooth(3.4, 6, f)
    long -= (6.83 - end) * s.smooth(3.4, 6, f)
    return Matrix.Translation((0, y, z)) @ Matrix.Rotation(math.pi, 4, "X"), max(0.0, long) / .9


def special(name, does, rest, film=True):
    row = running.common(name, does, rest, film)
    if row or "swings" not in does and "bobs" not in does:
        return row
    if does.get("bobs") == "float":         # the buckets stir the well
        return Row("float", 1.0, lambda u: (moved(rest, z=.010 * math.sin(2 * math.pi * u)), 1.0))
    what = does["swings"]
    if what == "bucket":
        return Row(what, 12, lambda u: (hung(360 * u), 1.0), does["phase"])
    if what == "water":
        return Row(what, 12, lambda u: (hung(360 * u, -.432), s.fill(360 * u)), does["phase"])
    if what == "fall":
        return Row(what, .5, fall)
    return None


def split(thing, film=True):
    return None
