"""One turn of the shaft: four cams, four blows. Each cam presses the tail down until its tip slides off, then the head
falls. The angle follows from the tip of the cam resting on the top of the tail."""
import math

from moves import Row, moved
from parts.machine import SHAFT, belt_moves
from waste_heat_forge.body import ABOVE, CAM, PIVOT, TAIL, THICK

PERIOD = 1
FALL = .13          # of the way from one cam to the next


def pressed(a):
    """Angle of the helve when the cam is `a` below level, and how far along the tail it rests."""
    south = PIVOT.y - (CAM - THICK) * math.cos(a)
    down = PIVOT.z - (SHAFT - (CAM - THICK) * math.sin(a) - THICK)
    far = math.hypot(south, down)
    return math.atan2(down, south) + math.asin(ABOVE / far), math.sqrt(far * far - ABOVE * ABOVE)


LEAVE = next(a for a in (i * math.pi / 3600 for i in range(1800)) if pressed(a)[1] > TAIL)


def lift(u):
    """u 0..1 from one cam to the next."""
    a = u * math.pi / 2
    if a < LEAVE:
        return max(0.0, pressed(a)[0])
    t = (a - LEAVE) / (FALL * math.pi / 2)
    if t < 1:
        return pressed(LEAVE)[0] * (1 - t * t)
    t = (t - 1) / .5
    return .02 * 4 * t * (1 - t) if t < 1 else 0.0         # a small rebound


def special(name, does, rest, film=True):
    if does.get("lifts") == "helve":
        return Row(name, 1 / 4, lambda u: (moved(rest, axis="x", angle=lift(u)), 1.0))
    return belt_moves(name, does, rest, film)


def split(thing, film=True):
    return None
