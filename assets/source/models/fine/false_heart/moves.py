"""The False Key Part beats like the true one: the balance swings once a turn as in the hearth, the core and the small
wheels turn by their ratios. For pictures FF_STATE chooses the state that is shown, the first one if it is not set."""
import math
import os

from moves import Row, moved

PERIOD = 1.0


def special(name, does, rest, film=True):
    if film and does.get("state") and os.environ.get("FF_STATE", "ready") not in does["state"].split():
        return Row(name, PERIOD, lambda u: (rest, 0.0))
    if name == "heart_balance":
        return Row(name, 1.0, lambda u: (moved(rest, axis=does["swing"], angle=math.radians(does["amount"]) * math.sin(2 * math.pi * u)), 1.0))
    return None


def split(thing, film=True):
    return None
