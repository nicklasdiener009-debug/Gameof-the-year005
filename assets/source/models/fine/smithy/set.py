"""All smithy props arranged in an open half ring on a cobbled floor."""
from kit import *
from smithy.props import *

SOOT = [((0, 1.9, 1.0), 1.1, .7), ((0, 1.9, 2.6), 1.2, .5), ((0, -.1, .0), .9, .45)]


def make():
    box("cobble", (7.6, 5.0, .04), (0, .35, -.022), edge=.01, grain=0)
    for thing, place, turn in ((forge_hearth, (.25, 1.75, 0), 0), (rack, (-2.75, 1.20, 0), .40), (bench, (2.45, 1.40, 0), -.38),
                               (anvil, (-.10, -.05, 0), .12), (trough, (1.20, -.05, 0), -.75), (grinder, (-1.95, -.35, 0), .30),
                               (armour, (2.55, -.35, 0), -.40)):
        with placed(place, turned(0, 0, turn)):
            thing()
