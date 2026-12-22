"""Ready: the needle swings a little to and fro, the rings rest askew. Used, T counting seconds: the rings turn into one
level plane in DOWN seconds and stay there. For pictures FF_STATE chooses the state that is shown."""
import math
import os

from mathutils import Matrix

from homing_stone.plan import lean
from moves import Row, moved

PERIOD = 4.0
SWING, DOWN = math.radians(9), 2.0


def special(name, does, rest, film=True):
    if film and does.get("state") and os.environ.get("FF_STATE", "ready") not in does["state"].split():
        return Row(name, PERIOD, lambda u: (rest, 0.0))
    if name == "needle_ready":
        return Row(name, PERIOD, lambda u: (moved(rest, axis="z", angle=SWING * (.8 * math.sin(2 * math.pi * u) + .2 * math.sin(6 * math.pi * u))), 1.0))
    if "level" in does:
        place = Matrix.Translation(rest.translation)

        def turning(u):
            # the last step of the table falls back to the start: it is only reached if the row is not stopped
            v = min(1.0, u / .9)
            return place @ lean(does["level"], 1 - v * v * (3 - 2 * v)), 1.0
        return Row(name, DOWN, turning)
    return None


def split(thing, film=True):
    return None
