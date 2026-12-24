"""An eccentric on the main shaft under a flat follower, and a rocker that turns its way up and down round: what presses in the
Bedded Field and in the Copper Kitchen. The follower stands highest at turn 0, so the weight across the rocker lies lowest."""
import math

from mathutils import Matrix

from moves import Row
from parts.machine import *

pi = math.pi


def cam(x, radius, out):
    """A round iron cam set off the shaft. Stands inside moving(...) of the main shaft."""
    lathe("iron_cast", [(.045, -.055), (radius - .012, -.055), (radius, -.043), (radius, .043), (radius - .012, .055), (.045, .055)], (x, 0, out), Y90, sides=40)
    lathe("steel", [(.045, -.09), (.085, -.09), (.085, -.055)], (x, 0, 0), Y90, sides=24)


def cam_lift(out, u):
    """How far the follower stands below its highest place, u turns after it."""
    return out * (math.cos(2 * pi * u) - 1)


def rocker(name, x, radius, out, pivot_y, pivot_z, arm, hangs):
    """The follower and its rod under one end of a beam that rocks, the rod of the load at the other end down to `hangs`.
    arm: from the pivot to either rod. The load itself is its own part and moves by `-cam_lift`."""
    top = SHAFT + radius + out
    with moving(name + "_rod", (x, pivot_y + arm, top), push=out):
        box("steel", (.16, .12, .04), (0, 0, .02), edge=.004)
        rod("iron_forged", (0, 0, .03), (0, 0, pivot_z - top), .024, 10)
    with moving(name + "_beam", (x, pivot_y, pivot_z), rock=out, arm=arm):
        beam("oak", (0, -arm - .09, 0), (0, arm + .09, 0), .11, .13, edge=.012)
        for s in (-1, 0, 1):
            box("iron_forged", (.125, .07, .15), (0, s * arm, 0), edge=.004)
        lathe("iron_forged", [(0, -.16), (.03, -.16), (.03, .16), (0, .16)], turn=Y90, sides=12)
    with moving(name + "_hanger", (x, pivot_y - arm, pivot_z), pull=out):
        rod("iron_forged", (0, 0, hangs - pivot_z), (0, 0, .02), .022, 10)
    for s in (-1, 1):
        beam("oak", (x + s * .2, pivot_y, 0), (x + s * .2, pivot_y, pivot_z + .1), .13, .13, edge=.012)
        box("iron_forged", (.06, .12, .1), (x + s * .12, pivot_y, pivot_z), edge=.006)
        box("stone_cut", (.26, .26, .12), (x + s * .2, pivot_y, .06), edge=.012)


def cam_rows(name, does, rest):
    """For special() in a machine's moves.py: the Row of a part of a rocker or of what hangs on it."""
    def row(place):
        return Row(name, 1.0, place)
    if "push" in does:
        return row(lambda u: (Matrix.Translation((0, 0, cam_lift(does["push"], u))) @ rest, 1.0))
    if "pull" in does:
        return row(lambda u: (Matrix.Translation((0, 0, -cam_lift(does["pull"], u))) @ rest, 1.0))
    if "rock" in does:
        return row(lambda u: (rest @ Matrix.Rotation(math.asin(cam_lift(does["rock"], u) / does["arm"]), 4, "X"), 1.0))
    return None
