"""Measures that the areas of the Cooper's Filling House share, and how its cams move what rests on them.
Metres; x east, y north, z up. The cam shaft turns once for a turn of the drive."""
import math

import kit

HIGH, CAM = 3.55, 4.17                       # the lifted shaft, the cam shaft over it
BASE = .18                                   # base circle of the cams
# y of the station, lift of its cam, share of a turn when it is down
STROKES = {"crown": (-3.9, .18, .25), "measure": (-2.65, .18, .50), "mallet": (-1.65, .22, .75)}
ARM = .75                                    # the mallet's lever
BEAM_X, BEAM_Z = .86, 3.75                   # the two beams of the nave: middle, seen from south
BEAM_HIGH = .16
PIVOT_Z = 3.45                               # where the counterweight levers turn
TUN = (-2.2, 2.75)                           # the great tun: middle
TUN_LOW, TUN_HIGH, TUN_R = 2.30, 4.45, 1.12


def lobe(name, a):
    _, lift, when = STROKES[name]
    return BASE + lift * max(0.0, math.cos(a + math.pi / 2 + 2 * math.pi * when)) ** 6


def reach(name, u):
    """How far under the cam shaft the flat tappet stands after u of a turn."""
    return max(lobe(name, a) * math.cos(a + 2 * math.pi * u + math.pi / 2) for a in (2 * math.pi * i / 360 for i in range(360)))


def drop(name, u):
    return reach(name, u) - reach(name, 0)


# The house has more kinds of surface than the game draws of one machine. They are folded here, so that the green of
# the shingles is never the one that goes.
FOLD = {"oak_dark": "oak", "bronze": "brass", "copper": "copper_old", "steel": "iron_forged", "iron_cast": "iron_forged",
        "lime": "stone_cut", "slate": "stone_cut", "fire": "heart"}


def fold():
    for thing, _ in kit.parts:
        name = thing.name.split(".")[0]
        if name in FOLD:
            to = FOLD[name]
            thing.data.materials[0] = kit.bpy.data.materials.get(to) or kit.bpy.data.materials.new(to)
            thing.name = to
