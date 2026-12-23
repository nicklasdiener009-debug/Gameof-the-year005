"""The pot tips once in three turns: a crank drives a rack, the rack a quadrant. Bellows breathe once a turn."""
import math

from mathutils import Matrix, Vector

from crucible import const
from moves import Row, moved
from workshops import moves as common

PERIOD = 3
pi = math.pi


def ry(a):
    return Matrix.Rotation(a, 4, "Y")


def rx(a):
    return Matrix.Rotation(a, 4, "X")


def special(name, does, rest, film=True):
    if "tip" not in does:
        return common.shared(name, does, rest, film)
    part, i = does["tip"], does.get("i", 0)
    home = rest.translation.copy()
    if part in ("pot", "rack", "rod", "metal", "slag"):
        def at(u):
            pin, x, tilt = const.tip(u)
            if part == "pot":
                return rest @ ry(tilt), 1.0
            if part == "rack":
                return Matrix.Translation((x - const.MID, 0, 0)) @ rest, 1.0
            if part == "rod":
                return Matrix.Translation((pin[0], home.y, pin[1])) @ ry(math.atan2(pin[1] - const.PIN_Z, pin[0] - x)), 1.0
            side = -1 if part == "metal" else 1
            share = min(1.0, max(0.0, (side * tilt - .24) / .10))
            p = const.lip(tilt, side)
            foot = 1.32 if part == "metal" else 2.06
            long = (p[2] - foot) * min(1.0, share * 1.6)
            thick = Matrix.Diagonal((max(share, .05), max(share, .05), 1, 1))
            return Matrix.Translation(p) @ thick, long if share > 0 else 0.0
        return Row(name, 3, at)

    def at(u):          # u: one turn of the drive
        dy, dz, opening = const.bellow(u, i)
        if part == "board":
            return rest @ rx(opening - const.OPEN), 1.0
        if part == "skin":
            return rest, math.tan(opening) / math.tan(const.OPEN)
        y, z = const.CTR[0] + dy, const.CTR[1] + dz
        ey = const.HINGE[0] + const.ARM * math.cos(opening)
        ez = const.HINGE[1] + const.ARM * math.sin(opening) + .09
        first = const.HINGE[0] + const.ARM * math.cos(const.OPEN) - const.CTR[0]
        low = const.HINGE[1] + const.ARM * math.sin(const.OPEN) + .09 - const.CTR[1]
        turn = math.atan2(ez - z, ey - y) - math.atan2(low, first)
        long = math.hypot(ey - y, ez - z) / math.hypot(first, low)
        return Matrix.Translation((home.x, y, z)) @ rx(turn), long
    return Row(name, 1, at)


def split(thing, film=True):
    return None
