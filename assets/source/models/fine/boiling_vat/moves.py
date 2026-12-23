"""The rakes turn at a half, a third and a quarter of the shaft; the ladles hang level and tip over the chute."""
import math

from mathutils import Matrix, Vector

from boiling_vat.const import *
from moves import Row, moved
from workshops.moves import shared, soft

PERIOD = 12


def tip(th):
    """How far a ladle is tipped (degrees) with its pin at angle th (degrees from north, up)."""
    th = (th + 180) % 360 - 180
    if th > 75 or th < -35:
        return 0.0
    return 62 * soft((75 - th) / 45) * soft((th + 35) / 35)


def special(name, does, rest, film=True):
    if "ladle" in does:
        a0 = does["ladle"]

        def place(u):
            a = a0 - 2 * math.pi * u
            y, z = WY + WR * math.cos(a), WZ + WR * math.sin(a)
            turn = Matrix.Rotation(-math.radians(tip(math.degrees(a)) - tip(math.degrees(a0))), 4, "X")
            out = turn @ rest
            out.translation = Vector((0, y, z))
            return out, 1.0
        return Row(name, 4, place)
    return shared(name, does, rest, film)


def split(thing, film=True):
    return None
