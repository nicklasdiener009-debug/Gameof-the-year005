"""One turn of the shaft: four cams, four blows. Each cam lifts the tappet until its tip slides off, the hammer falls."""
import math

from moves import Row, moved
from waste_heat_forge.concept import CAM, TAPPET
from workshops import moves as common

pi = math.pi
PERIOD = 1
LEAVE = math.acos((CAM - .15) / CAM)        # the tip is past the end of the tappet


def lift(u):
    """Angle of the helve over one cam, u 0..1."""
    top = math.asin(CAM * math.sin(LEAVE) / TAPPET)
    up = LEAVE / (pi / 2)
    if u < up:
        return math.asin(CAM * math.sin(u * pi / 2) / TAPPET)
    t = (u - up) / .16
    return top * (1 - t * t) if t < 1 else 0.0


def special(name, does, rest, film=True):
    if does.get("lifts") == "helve":
        return Row(name, 1 / 4, lambda u: (moved(rest, axis="y", angle=-lift(u)), 1.0))
    return common.shared(name, does, rest, film)


def split(thing, film=True):
    return None
