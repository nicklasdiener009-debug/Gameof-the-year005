"""How the kiln moves. The oven works once in three turns of the drive shaft, see const.oven."""
import math

from mathutils import Matrix, Vector

from kiln import const
from moves import Row, moved
from workshops import moves as common

PERIOD = 3


def about(y, z, angle):
    """A turn round the line along x through (0, y, z)."""
    p = Vector((0, y, z))
    return Matrix.Translation(p) @ Matrix.Rotation(angle, 4, "X") @ Matrix.Translation(-p)


def special(name, does, rest, film=True):
    if "oven" in does:
        part, first = does["oven"], const.oven(0)

        def at(u):
            _, lean, low, high, tilt = const.oven(u)
            if part == "lever":         # its top goes north when the lean grows
                m = about(const.CRANK_Y, const.PIVOT_Z, first[1] - lean)
            elif part == "ram":
                m = Matrix.Translation((0, (const.RAM_Z - const.PIVOT_Z) * (math.tan(lean) - math.tan(first[1])), 0))
            elif part == "beam":        # the inner end lies to the north
                m = about(const.BEAM_Y, const.BEAM_Z, tilt - first[4])
            elif part == "door":
                m = Matrix.Translation((0, 0, const.BEAM_IN * (math.sin(tilt) - math.sin(first[4]))))
            else:                       # the pull rod
                turn = math.atan2(high[1] - low[1], high[0] - low[0]) - math.atan2(first[3][1] - first[2][1], first[3][0] - first[2][0])
                m = Matrix.Translation((0, low[0] - first[2][0], low[1] - first[2][1])) @ about(*first[2], turn)
            return m @ rest, 1.0
        return Row(name, 3, at)
    return common.shared(name, does, rest, film)


def split(thing, film=True):
    return None
