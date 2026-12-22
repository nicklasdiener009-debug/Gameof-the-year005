"""The heart and its cage, made by the same code as the true one (hearth/frame.py): same dishes, bows and hoops, same
clockwork, same glow, same beat. Only close by two things differ: a hair-thin seam round the lower dish and round the
core, and a tiny keyhole at the back.

States: ready, the cage stands in its clamp; used, it has been carried off and only the foot is left."""
import kit
from kit import *
from hearth import frame

HEIGHT = .545                           # of the middle of the heart; the cage ends at 1.00
STATES = "ready used"
CAGE = 32                               # parts of the cage in frame.key_cage; what follows there are arms to the hearth's post


def cage():
    before, points = len(parts), len(marks)
    frame.key_cage()
    for thing, _ in parts[before + CAGE:]:
        bpy.data.objects.remove(thing)
    del parts[before + CAGE:]
    del marks[points:]


def seams():
    """What gives it away: the lower dish is two shells, and there is a lock to close them."""
    with placed((0, 0, HEIGHT)):
        tube("iron_forged", (0, 0, -.2105), (0, 0, -.2095), .1595, .1560, sides=48, edge=0)
        back = (0, .1592, -.210)
        lathe("brass", [(0, 0), (.0095, 0), (.0095, .0016), (.0075, .0028), (0, .0028)], back, towards((0, 1, 0)), sides=16)
        lathe("iron_forged", [(0, .0029), (.0026, .0029), (0, .0032)], (0, .1592, -.2080), towards((0, 1, 0)), sides=12)
        box("iron_forged", (.0018, .0005, .0058), (0, .1622, -.2120), edge=0)


def make():
    frame.KEY = (0, 0, HEIGHT)
    with moving("cage_ready", state="ready", states=STATES):
        cage()
        seams()
    plain = frame.moving
    frame.moving = lambda name, *a, **more: plain(name, *a, state="ready", **more)
    start = len(parts)
    try:
        frame.key_clock()
    finally:
        frame.moving = plain
    parts[start:] = [(thing, node or "cage_ready") for thing, node in parts[start:]]
    with placed((0, 0, HEIGHT)):
        kit._state["node"] = "heart_core"       # the seam on the core turns with it
        tube("iron_forged", (0, .0148, 0), (0, .0156, 0), .0296, .0270, sides=28, edge=0)
        kit._state["node"] = ""
    mark("light_1", (0, 0, HEIGHT))
    mark("slot_key_part", (0, 0, HEIGHT))
