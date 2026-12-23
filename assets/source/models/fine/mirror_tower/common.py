"""Measures and the parts that the three states share: the toothed wheel, the six mirrors in their forks, the shutters
of the lanterns and the pointer of the dial.

In ready the wheel turns once in 24 seconds with all on it. In alarm it stands and every mirror turns on its own post to
one bearing while the shutters flash. Smoked, it stands and the mirrors are black."""
import bpy
import kit

import make as builder
from parts.machine import *

builder.GRID = .3                           # slim and tall: shade needs no points every 9 cm

TOP = 14.0                                  # floor of the platform
WHEEL_R, WHEEL_Z = 1.65, 14.27
MIRROR_Z = 15.62
GROW = 1.12                                 # size of a mirror and its fork against the drawing below
ANGLES = [90 + 60 * k for k in range(6)]    # where the mirrors stand at rest, degrees
BEARING = -90                               # where they all look in alarm: south, until the game knows better
LANTERN_R = .42
DIAL = V((0, -1.72, 1.30))
TILT = turned(math.radians(38), 0, 0)       # the dial leans towards whoever stands before it


def rad(d):
    return d * pi / 180


def polar(r, a, z=0.0):
    return V((r * math.cos(a), r * math.sin(a), z))


def hoop(surface, r, z, wire, sides=48, place=(0, 0, 0), turn=None, **more):
    return sweep(surface, [(r * math.cos(2 * pi * i / sides), r * math.sin(2 * pi * i / sides), z) for i in range(sides)], wire, place, turn, closed=True, **more)


def wheel():
    """The toothed ring with its six spokes and seats; inside a moving node at the wheel's middle."""
    m = 2 * WHEEL_R / 96
    outline = [(q * math.cos(a), q * math.sin(a)) for i in range(96) for f, q in ((-.55, WHEEL_R - 1.1 * m), (-.24, WHEEL_R + .9 * m), (.24, WHEEL_R + .9 * m), (.55, WHEEL_R - 1.1 * m))
               for a in (2 * pi * i / 96 + pi / 96 * f,)]
    plate("bronze", outline, .07, holes=[circle(WHEEL_R - .13, 96)], edge=0)
    hoop("gold", WHEEL_R - .08, .045, .018, 72, round_=1)
    tube("bronze", (0, 0, -.04), (0, 0, .05), .30, .17, 24, .006)
    for i in range(6):
        a = rad(ANGLES[i])
        line = [polar(.28, a, 0), polar(.8, a, .13), polar(1.25, a, .08), polar(WHEEL_R - .08, a, .03)]
        sweep("iron_forged", bent(line, .2, 6), rect(.05, .07), edge=.005)
        hoop("gold", .17, 0, .014, 20, place=polar(.95, a + pi / 6, 0), round_=1)
        for d in (-1, 1):
            beam("iron_forged", polar(.95, a + pi / 6 + d * .16, 0), polar(.9, a + pi / 6 - pi / 6 + d * pi / 6, .09), .022, .03, edge=0)
        lathe("bronze", [(0, .0), (.13, .02), (.13, .09), (.08, .14), (.055, .26), (0, .26)], polar(WHEEL_R, a, 0), sides=16)


PINION_AT = polar(WHEEL_R * (1 + 12 / 96), rad(-135), WHEEL_Z)
SMALL_AT = DIAL + TILT @ V((0, .33, -.135))


def pinion():
    """The pinion that drives the wheel, inside a moving node at its middle."""
    a = rad(-135)
    gear("steel", 12, 2 * WHEEL_R / 96, .09, spokes=0, bore=.03, phase=a + pi + pi / 12)


def dial_pinion():
    gear("steel", 12, .011, .035, spokes=0, bore=.012, phase=-pi / 2 + pi / 12)


def mirror(surface, rim="gold"):
    """One mirror in its fork on its post, inside a moving node whose middle is the mirror's and whose x looks away from
    the lanterns. The dish looks inwards, its ribbed back outwards."""
    with placed((0, 0, 0), Matrix.Scale(GROW, 4)):
        dish(surface, rim)


def dish(surface, rim):
    low = (WHEEL_Z + .26 - MIRROR_Z) / GROW
    lathe("steel", [(0, low), (.045, low), (.045, low + .2), (0, low + .2)], sides=10)
    lathe("iron_forged", [(0, low + .12), (.09, low + .14), (.06, low + .2), (.04, low + .3)], sides=12)
    fork = [(0, .55 * math.cos(a), .55 * math.sin(a)) for a in (pi + pi * i / 20 for i in range(21))]
    fork = [(0, -.55, .06)] + fork + [(0, .55, .06)]
    fork = [(x, y, z if z > -.5 else max(z, low + .3)) for x, y, z in fork]
    sweep("iron_forged", fork, rect(.05, .06), edge=.006)
    for s in (-1, 1):
        rod("steel", (0, s * .46, 0), (0, s * .6, 0), .028, 10)
        lathe("gold", [(.05, 0), (.05, .03), (.02, .07), (0, .08)], (0, s * .585, 0), towards((0, s, 0)), sides=10)
        curl_ = [(0, s * .55, .06), (0, s * .60, .15), (0, s * .57, .22), (0, s * .52, .19), (0, s * .53, .15)]
        sweep("gold", curl_, .016, round_=1)
    hoop("bronze", .485, 0, rect(.05, .045), 36, turn=Y90, edge=.004)
    turn = Y90                                      # the dish's axle along x: its hollow looks to -x
    lathe(surface, [(0, .09), (.12, .082), (.23, .056), (.33, .014), (.43, -.05)], turn=turn, sides=36)          # hollow face
    lathe("bronze", [(.445, -.052), (.34, .032), (.23, .083), (.12, .11), (0, .12)], turn=turn, sides=36)        # back
    hoop(rim, .442, -.052, .022, 40, turn=Y90, round_=2)
    for i in range(8):
        a = 2 * pi * i / 8
        sweep("iron_forged" if rim != "gold" else "gold", [(x, r * math.sin(a), r * math.cos(a)) for r, x in ((.05, .122), (.12, .115), (.23, .09), (.34, .04), (.44, -.042))], .011, round_=1)
    lathe(rim if rim == "gold" else "iron_forged", [(.07, .10), (.05, .15), (.015, .17), (.028, .19), (0, .215)], turn=turn, sides=10)


def mirror_place(k, z=MIRROR_Z):
    a = rad(ANGLES[k])
    return polar(WHEEL_R, a, z), turned(0, 0, a)


def shutter():
    """A pierced sleeve round a lantern's glass, inside a moving node at the lantern's middle."""
    for i in range(4):
        with placed((0, 0, 0), turned(0, 0, pi / 4 + pi / 2 * i)):
            plate("brass", [(-.105, -.04), (.105, -.04), (.105, .05), (0, .12), (-.105, .05)], .008, (.178, 0, 0), SIDE, holes=[arch_outline(.05, -.015, .035, 1.0, 5)], edge=0)
    hoop("iron_forged", .2, -.035, .01, 16, round_=1)


def lantern_places():
    return [polar(LANTERN_R, pi / 4 + pi / 2 * i, 15.55) for i in range(4)]


def pointer():
    """The hand of the dial and, under the plate, the wheel of 48 that turns it."""
    gear("brass", 48, .011, .025, (0, 0, -.135), spokes=6, bore=.03)
    plate("iron_forged", [(-.16, -.025), (.16, -.035), (.34, -.012), (.40, -.06), (.52, 0), (.40, .06), (.34, .012), (.16, .035), (-.16, .025)], .014, (0, 0, .05), edge=.002)
    tube("iron_forged", (-.22, 0, .043), (-.22, 0, .057), .07, .045, 20, .002)
    lathe("gold", [(.055, .045), (.055, .065), (.025, .09), (0, .095)], sides=16)
    lathe("enamel_blue", [(.022, .09), (.012, .11), (0, .113)], sides=10)


ALIKE = {"bronze": "brass", "iron_cast": "iron_forged", "lead": "iron_forged", "oak_dark": "iron_forged", "enamel_blue": "steel"}     # few surfaces


def few():
    """Call at the end of make(): near twins become one surface. The name of a part says its surface."""
    for thing, _ in kit.parts:
        name = thing.name.split(".")[0]
        if name in ALIKE:
            thing.name = ALIKE[name]
            thing.data.materials[0] = bpy.data.materials.get(ALIKE[name]) or bpy.data.materials.new(ALIKE[name])
