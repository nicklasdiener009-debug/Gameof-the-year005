"""Bow, crossbow and thrown weapons in three tiers (lowest row is tier 1)."""
import math

from kit import *
import kit
from arms.body import FRONT, haft
from arms.tiers2 import stand

pi = math.pi


def bow(x, t):
    reach = .72 + .08 * t
    curl = {1: .0, 2: .045, 3: .11}[t]
    line = [(x - .19 * (1 - u * u) - curl * u ** 6, 0, .95 + reach * u) for u in (i / 14 - 1 for i in range(29))]
    sweep("oak" if t < 3 else "oak_dark", line, .014 + .002 * t)
    rod("rope", line[0], line[-1], .003, 6)
    lathe("rope" if t == 1 else "leather", [(.022, -.09), (.025, 0), (.022, .09)], (x - .19, 0, .95), sides=14)
    if t > 1:
        for i in (5, 9, 19, 23):
            lathe("iron_forged" if t == 2 else "bronze", [(.02, -.02), (.023, 0), (.02, .02)], line[i], sides=14)
    if t == 3:
        for end in (line[0], line[-1]):
            gear("bronze", 12, .006, .018, end, FRONT, spokes=4, bore=.005)


def crossbow(x, t):
    box("oak_dark" if t > 1 else "oak", (.05 + .005 * t, .06, .66 + .04 * t), (x, 0, .48), edge=.012)
    half = .26 + .05 * t
    top = .78 + .03 * t
    for k in range(2 if t == 3 else 1):
        prod = [(x + half * u, -.025, top - k * .09 - .10 * u * u) for u in (i / 8 - 1 for i in range(17))]
        sweep("oak" if t == 1 else "steel", prod, .014 if t > 1 else .019)
        for end in (prod[0], prod[-1]):
            rod("rope", end, (x, -.042, .52 - k * .07), .003, 6)
    rod("iron_forged", (x, -.043, .50), (x, -.043, top + .1), .006, 8)
    if t > 1:
        tube("iron_forged", (x, -.05, top + .02), (x, .05, top + .02), .045, .033, 20, .003)
        rod("iron_forged", (x + .03, 0, .34), (x + .1, -.03, .28), .007, 8)
        gear("bronze", 18, .0058, .02, (x + .05, 0, .34), Y90, spokes=4, bore=.006)
    if t == 3:
        gear("bronze", 24, .0068, .022, (x, -.05, .34), FRONT, spokes=6, bore=.008)
        box("iron_forged", (.07, .05, .2), (x, -.035, .66), edge=.008)
        gear("bronze", 12, .0045, .02, (x - .05, 0, .46), Y90, spokes=0, bore=.005)


def thrown(x, t):
    """A knife, then a throwing axe, then a javelin of three winged darts, with what holds them."""
    n = 2 + t
    box("leather", (.075 * n, .04, .16), (x, .02, .22 + .0), edge=.012)
    for i in range(n):
        u = x + (i - (n - 1) / 2) * .072
        if t == 1:
            plate("iron_forged", [(-.014, 0), (.014, 0), (.018, .2), (0, .27), (-.018, .2)], .006, (u, -.012, .22), FRONT, edge=.001)
        elif t == 2:
            plate("steel", [(0, 0), (.028, .14), (.008, .12), (.006, .3), (0, .34), (-.006, .3), (-.008, .12), (-.028, .14)], .006, (u, -.012, .22), FRONT, edge=.001)
        else:
            rod("oak_dark", (u, -.012, .12), (u, -.012, .78), .008, 10)
            plate("steel", [(0, 0), (.026, .05), (0, .15), (-.026, .05)], .006, (u, -.012, .77), FRONT, edge=.001)
            for s in (-1, 1):
                plate("brick_fire", [(0, 0), (s * .03, -.03), (s * .03, .05), (0, .09)], .002, (u, -.012, .5), FRONT, edge=0)
            gear("bronze", 10, .0032, .016, (u, -.012, .75), FRONT, spokes=0, bore=.003)
    if t == 3:
        box("bronze", (.075 * n + .02, .05, .025), (x, .02, .3), edge=.005)


def make():
    stand(((bow, -.75), (crossbow, .05), (thrown, .85)), 2.4, 2.25)
