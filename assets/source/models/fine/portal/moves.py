"""How the World Portal moves. T counts turns of the drive shafts. Hoops, pinions and shafts are plain wheels; the planets
of one face all loop in 216 turns. The leaves and slats have motion="open" and wait for the game, which moves them from
shut (0) to open (1); the parts of a leaf turn and shift together, so they need a table (see special). For a film the portal opens and shuts once in PERIOD turns; FF_OPEN holds it at one value instead."""
import math
import os

from mathutils import Matrix, Vector

from moves import Row, moved
from portal.common import FOLD, HINGE, SEG, SPREAD
PERIOD = 216


def soft(t):
    t = min(1, max(0, t))
    return t * t * (3 - 2 * t)


def fold(rest, wedge, seg, p):
    """Where part `seg` (0 on the frame, 2 the point) of the leaf at `wedge` degrees stands when open by p."""
    out = Vector((math.cos(math.radians(wedge)), 0, math.sin(math.radians(wedge))))
    side = Vector((-out.z, 0, out.x))
    t = math.radians(FOLD) * p
    # the hinge of this part: drawn outwards as the parts before it stand up, and north if it is the second
    shift = out * (seg * SEG * (1 - math.cos(t)) - seg * SPREAD * (1 - math.cos(t)))
    if seg == 1:
        shift += Vector((0, SEG * math.sin(t), 0))
    hinge = rest.translation
    turn = Matrix.Rotation(t if seg != 1 else -t, 4, -side)
    return Matrix.Translation(hinge + shift) @ turn @ Matrix.Translation(-hinge) @ rest


def special(name, does, rest, film=True):
    if does.get("motion") == "open" and film:
        hold = os.environ.get("FF_OPEN")

        def place(u):
            p = float(hold) if hold else soft((u - .08) / .36) * (1 - soft((u - .58) / .36))
            if "rise" in does:
                return moved(rest, z=does["rise"] * p), 1.0
            return fold(rest, does["wedge"], does["seg"], p), 1.0
        return Row(name, PERIOD, place)
    return None


def split(thing, film=True):
    return None
