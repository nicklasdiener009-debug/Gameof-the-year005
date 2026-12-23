"""First drafts of the weapons: longsword, axe, mace, dagger, spear, great hammer, shields, longbow, crossbow and arrows,
a gauntlet and alchemy flasks. Metres, true sizes. Each stands upright, x along the row, facing -y.
Our look: wheels and teeth of a clockmaker on honest medieval shapes.
"""
import math

from kit import *
import kit

pi = math.pi
FRONT = X90          # an outline drawn in x, z stands upright and faces -y


def blade(x, z0, long, wide, thick=.009):
    half = wide / 2
    outline = [(-half, 0), (half, 0), (half * .72, long * .82), (0, long), (-half * .72, long * .82)]
    plate("steel", outline, thick * .5, (x, 0, z0), FRONT, edge=thick * .25)
    plate("iron_forged", [(-.004, .03), (.004, .03), (.001, long * .78), (-.001, long * .78)], thick + .002, (x, 0, z0), FRONT, edge=.001)


def grip(x, z0, long, r=.017, wraps=True):
    lathe("leather", [(0, 0), (r, 0), (r * 1.12, long * .5), (r, long), (0, long)], (x, 0, z0), sides=16)
    for i in range(int(long / .022) if wraps else 0):
        tube("leather", (x, 0, z0 + .008 + i * .022), (x, 0, z0 + .018 + i * .022), r * 1.18, r * .9, 16, .001)
    for z in (z0, z0 + long):
        tube("bronze", (x, 0, z - .008), (x, 0, z + .008), r * 1.35, r * .9, 20, .002)


def pommel(x, z, r=.034):
    """A small toothed wheel: the maker's mark of every weapon."""
    gear("bronze", 16, r / 8, .02, (x, 0, z), FRONT, spokes=4, bore=.006)
    rod("steel", (x, -.016, z), (x, .016, z), .007, 10)


def haft(x, z0, z1, r=.019):
    rod("oak_dark", (x, 0, z0), (x, 0, z1), r, 14)
    for z in (z0 + .03, z0 + .28, z1 - .2):
        tube("iron_forged", (x, 0, z - .012), (x, 0, z + .012), r + .004, r - .002, 18, .002)
    lathe("iron_forged", [(0, -.05), (r * .5, -.04), (r + .006, 0), (r + .004, .04), (0, .04)], (x, 0, z0), sides=14)


def longsword(x):
    pommel(x, .06)
    grip(x, .10, .23)
    sweep("iron_forged", [(x + .13 * t, 0, .35 + .03 * t * t) for t in (i / 6 - 1 for i in range(13))], .011)
    for s in (-1, 1):
        lathe("bronze", [(0, -.016), (.014, -.008), (.016, 0), (.014, .008), (0, .016)], (x + s * .13, 0, .38), sides=12)
    gear("bronze", 12, .004, .022, (x, 0, .35), FRONT, spokes=0, bore=.004)
    blade(x, .36, .92, .052)


def dagger(x):
    pommel(x, .03, .022)
    grip(x, .055, .11, .013)
    sweep("iron_forged", [(x - .055, 0, .185), (x, 0, .172), (x + .055, 0, .185)], .008)
    blade(x, .175, .30, .036, .007)


def axe(x):
    haft(x, .05, .82)
    head = [(.02, -.045), (.08, -.06), (.15, -.14), (.19, -.05), (.195, .04), (.16, .115), (.08, .055), (.02, .045), (-.02, .045), (-.055, .022), (-.11, 0), (-.055, -.022), (-.02, -.045)]
    plate("iron_forged", head, .022, (x, 0, .76), FRONT, edge=.006)
    sweep("steel", [(x + p, -0.0, .76 + q) for p, q in head[2:7]], .006)
    gear("bronze", 14, .0042, .03, (x, 0, .76), FRONT, spokes=0, bore=.006)


def mace(x):
    haft(x, .05, .66)
    lathe("iron_forged", [(0, -.09), (.03, -.08), (.042, 0), (.03, .08), (0, .09)], (x, 0, .72), sides=20)
    wing = [(.035, -.08), (.085, -.02), (.095, .02), (.06, .03), (.035, .08)]
    for i in range(7):
        plate("iron_forged", wing, .012, (x, 0, .72), turned(0, 0, 2 * pi * i / 7) @ FRONT, edge=.003)
    lathe("bronze", [(0, .085), (.022, .095), (.012, .12), (0, .16)], (x, 0, .72), sides=14)


def spear(x):
    haft(x, .06, 2.0, .017)
    plate("steel", [(-.014, 0), (.014, 0), (.045, .09), (0, .30), (-.045, .09)], .008, (x, 0, 2.06), FRONT, edge=.002)
    lathe("iron_forged", [(0, -.09), (.026, -.08), (.018, .02), (.008, .10), (0, .10)], (x, 0, 2.06), sides=16)
    for s in (-1, 1):
        plate("iron_forged", [(0, -.012), (s * .085, .01), (s * .10, .05), (s * .07, .02), (0, .016)], .012, (x, 0, 1.99), FRONT, edge=.002)


def hammer(x):
    haft(x, .06, 1.35, .022)
    box("iron_forged", (.16, .075, .085), (x, 0, 1.38), edge=.012)
    lathe("steel", [(0, 0), (.045, 0), (.05, .03), (0, .045)], (x + .08, 0, 1.38), towards((1, 0, 0)), sides=4)
    sweep("iron_forged", [(x - .08, 0, 1.385), (x - .15, 0, 1.375), (x - .20, 0, 1.33)], .016)
    lathe("iron_forged", [(.022, 0), (.014, .05), (.004, .19), (0, .2)], (x, 0, 1.42), sides=8)
    gear("bronze", 18, .006, .085, (x, 0, 1.38), FRONT, spokes=6, bore=.01)


def kite_shield(x):
    line = [(-.28, .78), (-.29, .92), (-.20, 1.0), (0, 1.03), (.20, 1.0), (.29, .92), (.28, .78), (.20, .45), (.08, .18), (0, .08), (-.08, .18), (-.20, .45)]
    plate("oak", line, .028, (x, 0, 0), FRONT, edge=.006)
    sweep("iron_forged", [(x + p, -.014, q) for p, q in line], .012, closed=True)
    for p, q in line:
        rivet((x + p * .93, -.02, .55 + (q - .55) * .95), towards((0, -1, 0)), .011)
    gear("bronze", 24, .009, .014, (x, -.02, .72), FRONT, spokes=6, bore=.02)
    lathe("iron_forged", [(.075, 0), (.06, .035), (.02, .055), (0, .06)], (x, -.02, .72), towards((0, -1, 0)), sides=24)


def round_shield(x):
    lathe("oak_dark", [(0, 0), (.33, 0), (.33, .02), (0, .03)], (x, .01, .55), FRONT, sides=40)
    for r in (.325, .19):
        tube("iron_forged", (x, -.035, .55), (x, -.012, .55), r + .014, r - .012, 48, .003)
    for i in range(8):
        a = 2 * pi * i / 8
        rod("iron_forged", (x + .08 * math.cos(a), -.026, .55 + .08 * math.sin(a)), (x + .31 * math.cos(a), -.026, .55 + .31 * math.sin(a)), .008, 8)
    lathe("bronze", [(.095, 0), (.08, .04), (.03, .07), (0, .075)], (x, -.02, .55), towards((0, -1, 0)), sides=24)


def longbow(x):
    bow = [(x - .20 * (1 - (i / 12 - 1) ** 2) - (.035 * (abs(i / 12 - 1) ** 6)), 0, .95 + .92 * (i / 12 - 1)) for i in range(25)]
    sweep("oak", bow, .016)
    rod("rope", (bow[0][0], 0, bow[0][2]), (bow[-1][0], 0, bow[-1][2]), .003, 6)
    lathe("leather", [(.021, -.09), (.023, 0), (.021, .09)], (x - .20, 0, .95), sides=14)


def crossbow(x):
    box("oak_dark", (.055, .06, .72), (x, 0, .50), edge=.012)
    prod = [(x + .36 * t, -.02, .83 - .10 * t * t) for t in (i / 8 - 1 for i in range(17))]
    sweep("steel", prod, .014)
    for end in (prod[0], prod[-1]):
        rod("rope", end, (x, -.038, .55), .003, 6)
    for z, r in ((.33, .055), (.45, .03)):
        gear("bronze", 20 if r > .04 else 12, r / 10, .02, (x + .045, 0, z), Y90, spokes=4, bore=.006)
    rod("iron_forged", (x + .06, 0, .33), (x + .11, -.03, .29), .007, 8)
    rod("iron_forged", (x, -.04, .52), (x, -.04, .92), .006, 8)
    tube("iron_forged", (x, -.045, .85), (x, .045, .85), .045, .033, 20, .003)


def arrows(x):
    lathe("leather", [(0, .05), (.055, .05), (.07, .55), (.062, .55), (.05, .07), (0, .07)], (x, 0, 0), sides=18)
    for z in (.09, .50):
        tube("iron_forged", (x, 0, z - .01), (x, 0, z + .01), .058 + z * .025, .05, 24, .002)
    for i in range(7):
        a = 2 * pi * i / 7
        p, q = (x + .03 * math.cos(a), .03 * math.sin(a), .10), (x + .08 * math.cos(a), .08 * math.sin(a), .82)
        rod("oak", p, q, .0045, 8)
        for s in (-1, 1):
            plate("leather" if i % 3 else "brick_fire", [(0, 0), (s * .022, .02), (s * .022, .09), (0, .11)], .002, (q[0], q[1], q[2] - .11), FRONT, edge=0)


def gauntlet(x):
    for i, (z, r) in enumerate(((.10, .085), (.16, .075), (.22, .062), (.28, .052))):
        lathe("steel" if i % 2 else "iron_forged", [(r + .012, 0), (r, .075), (r - .006, .075), (r + .006, 0)], (x, 0, z), sides=20)
    box("iron_forged", (.10, .045, .09), (x, 0, .40), edge=.018)
    for i in range(4):
        for k, z in enumerate((.465, .50, .532)):
            box("steel", (.022, .032 - .003 * k, .03), (x - .036 + i * .024, 0, z - .006 * abs(i - 1.5)), edge=.007)
    box("steel", (.028, .03, .07), (x - .065, -.01, .40), turned(0, -.5, 0), edge=.01)
    for i in range(4):
        rivet((x - .036 + i * .024, -.028, .435), towards((0, -1, 0)), .009)


def flasks(x):
    for dx, r, liquid in ((-.09, .065, "melt"), (.07, .05, "liquid"), (.0, .04, "bronze")):
        z = r + .02
        lathe(liquid, [(0, -r * .8), (r * .8, -r * .45), (r * .9, 0), (r * .7, r * .4), (0, r * .45)], (x + dx, -.02 if dx == 0 else 0, z), sides=24)
        for turn in (0, pi / 2):
            sweep("iron_forged", [(x + dx + (r + .004) * math.sin(t) * math.cos(turn), (-.02 if dx == 0 else 0) + (r + .004) * math.sin(t) * math.sin(turn), z + (r + .004) * math.cos(t)) for t in (2 * pi * i / 24 for i in range(24))], .005, closed=True)
        lathe("bronze", [(.02, 0), (.016, .045), (.024, .055), (0, .06)], (x + dx, -.02 if dx == 0 else 0, z + r * .9), sides=16)


ROW = ((longsword, 0), (dagger, .38), (axe, .78), (mace, 1.22), (spear, 1.62), (hammer, 2.05), (kite_shield, 2.62),
       (round_shield, 3.35), (longbow, 4.05), (crossbow, 4.62), (arrows, 5.20), (gauntlet, 5.58), (flasks, 5.95))


def make():
    for build, x in ROW:
        build(x - 3.0)
    box("stone_cut", (7.0, .5, .06), (0, 0, -.03), edge=.01)
