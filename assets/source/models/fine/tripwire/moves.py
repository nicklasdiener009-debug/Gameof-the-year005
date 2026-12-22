"""How the tripwire trembles, see ../moves.py. Nothing moves until a foot meets the wire. In the state `ringing` T counts
seconds; a round of the table lasts RING of them and then starts again, weaker and stronger, for as long as it rings.
For pictures FF_STATE chooses the state that is shown, the first one if it is not set."""
import math
import os

from mathutils import Matrix, Vector

from moves import Row
from tripwire.wire import ARM

STATES = ("ready", "ringing", "cut")
PERIOD = RING = 4.0
BEATS = ((17, .4), (21, 1.7), (26, 3.1))        # swings of each bell in a round, and where it begins
pi = math.pi


def lever(u):
    """Lean of the lever in radians, its foot to the east: the spring throws it to and fro."""
    return math.radians(3.6) * (.55 + .45 * math.cos(2 * pi * u)) * math.sin(2 * pi * 12 * u)


def bell(u, number):
    beats, start = BEATS[number]
    return math.radians(21) * (.68 + .32 * math.cos(2 * pi * u - .5 * number)) * math.sin(2 * pi * beats * u + start)


def special(name, does, rest, film=True):
    if film and does.get("state") and os.environ.get("FF_STATE", STATES[0]) not in does["state"].split():
        return Row(name, RING, lambda u: (rest, 0.0))
    kind = does.get("tremble")
    if kind == "lever":
        return Row(name, RING, lambda u: (rest @ Matrix.Rotation(-lever(u), 4, "Y"), 1.0))
    if kind == "bell":
        out = Vector((does["far_x"], 0, does["far_z"]))
        pivot = Matrix.Translation(rest.translation - out)
        return Row(name, RING, lambda u: (Matrix.Translation(pivot @ (Matrix.Rotation(-lever(u), 3, "Y") @ out)) @ Matrix.Rotation(bell(u, does["number"]), 4, "Y"), 1.0))
    if kind in ("wire", "spring"):              # the foot of the lever goes east: the wire grows longer, the spring shorter
        way = 1 if kind == "wire" else -1
        return Row(name, RING, lambda u: (rest, 1 + way * ARM * math.sin(lever(u)) / does["length"]))
    return None


def split(thing, film=True):
    return None
