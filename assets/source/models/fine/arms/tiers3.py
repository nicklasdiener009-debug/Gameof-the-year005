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
    """Weighted knives in a roll, then a pair of throwing axes, then a rack of winged darts."""
    if t == 1:
        box("leather", (.3, .04, .18), (x, .02, .24), edge=.02)
        for i in range(3):
            u = x + (i - 1) * .085
            plate("iron_forged", [(-.022, 0), (.022, 0), (.03, .22), (0, .34), (-.03, .22)], .008, (u, -.012, .2), FRONT, edge=.002)
            rod("rope", (u, -.02, .1), (u, -.02, .22), .014, 8)
            rod("leather", (u, -.02, .06), (u, -.02, .11), .018, 8)
        return
    if t == 2:
        box("oak", (.5, .05, .06), (x, .02, .52), edge=.012)
        for s in (-1, 1):
            u = x + s * .13
            haft(u, .08, .55, .015)
            head = [(.0, -.04), (s * .06, -.06), (s * .12, -.11), (s * .14, 0), (s * .1, .07), (0, .035), (-s * .06, .012), (-s * .06, -.012)]
            plate("steel", head, .014, (u, -.02, .48), FRONT, edge=.003)
            gear("bronze", 10, .0035, .03, (u, -.02, .48), FRONT, spokes=0, bore=.004)
        return
    for z in (.14, .42):
        box("oak_dark", (.52, .05, .05), (x, .02, z), edge=.01)
    for s in (-1, 1):
        box("bronze", (.035, .06, .5), (x + s * .26, .02, .26), edge=.008)
    for i in range(5):
        u = x + (i - 2) * .095
        rod("oak_dark", (u, -.012, .06), (u, -.012, .86), .01, 10)
        plate("steel", [(0, 0), (.032, .06), (0, .2), (-.032, .06)], .008, (u, -.012, .84), FRONT, edge=.002)
        for s in (-1, 1):
            plate("brick_fire", [(0, 0), (s * .042, -.04), (s * .042, .07), (0, .12)], .003, (u, -.012, .62), FRONT, edge=0)
        gear("bronze", 10, .0038, .02, (u, -.012, .82), FRONT, spokes=0, bore=.004)


def make():
    stand(((bow, -.75), (crossbow, .05), (thrown, .85)), 2.4, 2.25)
