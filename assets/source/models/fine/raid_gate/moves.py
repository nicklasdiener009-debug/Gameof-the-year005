"""How the raid gate moves beyond plain wheels, see ../moves.py. Everything that has motion="open" waits for the game, which
moves it from 0 (shut) to 1 (open); all of it hangs on one train of wheels, so one number moves all of it. For a film the
gate opens and shuts once in PERIOD turns; FF_STATE says which state it shows, else it is the first."""
import math
import os

from mathutils import Matrix

from moves import Row, moved

PERIOD = 12
STATES = ("ready", "ringing")
rad = math.radians


def soft(t):
    t = min(1, max(0, t))
    return t * t * (3 - 2 * t)


def open_(u):
    """The film: shut, open slowly, stay, shut again."""
    return soft((u - .08) / .36) * (1 - soft((u - .58) / .36))


def nod(rest, tilt, u):
    """The plate of the pumps leans by `tilt` towards a direction that goes round; it does not turn itself."""
    way = Matrix.Rotation(2 * math.pi * u, 3, "Z") @ Matrix.Identity(3).col[0]
    return rest @ Matrix.Rotation(tilt, 4, way) @ Matrix.Rotation(-tilt, 4, "X")


def special(name, does, rest, film=True):
    if film and does.get("state") and os.environ.get("FF_STATE", STATES[0]) not in does["state"].split():
        return Row(name, PERIOD, lambda u: (rest, 0.0))
    if "wobble" in does:
        return Row(name, does["turns"], lambda u: (nod(rest, rad(does["wobble"]), u), 1.0))
    if does.get("motion") in ("open", "level") and film:
        way = open_ if does["motion"] == "open" else lambda u: u
        if "rise" in does:
            return Row(name, PERIOD, lambda u: (moved(rest, **{does["axis"]: does["rise"] * way(u)}), 1.0))
        return Row(name, PERIOD, lambda u: (moved(rest, axis=does["axis"], angle=rad(does["amplitude"]) * way(u)), 1.0))
    if "swing" in does:
        turns = does.get("turns", 1)
        return Row(name, turns, lambda u: (moved(rest, axis=does["swing"], angle=rad(does["amount"]) * math.sin(2 * math.pi * (u + does.get("phase", 0)))), 1.0))
    return None


def split(thing, film=True):
    return None
