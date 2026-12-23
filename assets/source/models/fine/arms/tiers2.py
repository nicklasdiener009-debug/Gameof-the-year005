"""The second wave of fighting styles in three tiers: shield, spear and great weapons.

Tier 1 is the lowest row. As in tiers.py, the tiers differ in shape and not only in colour.
"""
import math

from kit import *
import kit
from arms.body import FRONT, blade, grip, haft
from arms.tiers import knob, cross, sword

pi = math.pi
ROW_HIGH = 2.7


def stand(columns, wide, high):
    for t in (1, 2, 3):
        for build, x in columns:
            before = set(bpy.context.scene.objects)
            build(x, t)
            for o in set(bpy.context.scene.objects) - before:
                if o.parent is None:
                    o.location.z += (t - 1) * high
        box("stone_cut", (wide, .3, .045), (0, 0, (t - 1) * high - .04), edge=.01)


def shield(x, t):
    if t == 1:
        for i in range(5):
            u = -.22 + i * .11
            h = math.sqrt(.30 ** 2 - u ** 2)
            box("oak", (.104, .03, 2 * h), (x + u, 0, .55), edge=.008)
        for z in (.45, .65):
            box("iron_forged", (.52, .014, .05), (x, -.022, z), edge=.004)
        lathe("iron_forged", [(.08, 0), (.05, .035), (0, .045)], (x, -.025, .55), towards((0, -1, 0)), sides=12)
        return
    if t == 2:
        line = [(-.27, .75), (-.22, .92), (0, .98), (.22, .92), (.27, .75), (.18, .42), (0, .12), (-.18, .42)]
    else:
        line = [(-.33, .98), (-.33, 1.1), (-.17, 1.12), (0, 1.26), (.17, 1.12), (.33, 1.1), (.33, .98), (.30, .30), (0, .04), (-.30, .30)]
    plate("oak" if t == 2 else "iron_forged", line, .03, (x, 0, 0), FRONT, edge=.006)
    sweep("iron_forged" if t == 2 else "bronze", [(x + p, -.016, q) for p, q in line], .014, closed=True)
    for p, q in line:
        rivet((x + p * .9, -.022, .65 + (q - .65) * .92), towards((0, -1, 0)), .012)
    boss = .72 if t == 2 else .74
    if t == 3:
        for s in (-1, 1):
            sweep("steel", [(x + s * .2, -.022, .34), (x + s * .2, -.022, .84), (x + s * .12, -.022, 1.0), (x, -.022, 1.14)], .009)
        for i in range(12):
            a = i * pi / 6
            rod("bronze", (x, -.022, boss), (x + .17 * math.sin(a), -.022, boss + .17 * math.cos(a)), .006, 8)
        gear("bronze", 36, .011, .014, (x, -.028, boss), FRONT, spokes=0, bore=.14)
    else:
        box("iron_forged", (.04, .012, .72), (x, -.02, .56), edge=.004)
    lathe("steel" if t == 3 else "iron_forged", [(.08, 0), (.065, .04), (.02, .065), (0, .07)], (x, -.03, boss), towards((0, -1, 0)), sides=24)


def spear(x, t):
    haft(x, .06, 1.9, .015 + .001 * t)
    if t == 1:
        lathe("iron_forged", [(.019, 0), (.017, .06), (0, .2)], (x, 0, 1.9), sides=6)
        for z in (1.87, 1.89):
            tube("rope", (x, 0, z), (x, 0, z + .016), .022, .016, 14, .001)
        return
    head = [(-.014, 0), (.014, 0), (.05, .10), (0, .30), (-.05, .10)] if t == 2 else [(-.016, 0), (.016, 0), (.04, .06), (.028, .12), (.055, .17), (0, .42), (-.055, .17), (-.028, .12), (-.04, .06)]
    plate("steel", head, .009, (x, 0, 1.97), FRONT, edge=.002)
    lathe("iron_forged", [(.022, -.1), (.018, .02), (.008, .12), (0, .12)], (x, 0, 1.97), sides=16)
    if t == 3:
        for s in (-1, 1):
            plate("iron_forged", [(0, -.02), (s * .07, -.01), (s * .14, .05), (s * .15, .13), (s * .11, .07), (s * .06, .03), (0, .03)], .012, (x, 0, 1.89), FRONT, edge=.002)
        gear("bronze", 14, .0046, .03, (x, 0, 1.9), FRONT, spokes=0, bore=.006)
        for i in range(7):
            a = i * 2 * pi / 7
            rod("brick_fire", (x + .016 * math.cos(a), .016 * math.sin(a), 1.83), (x + .05 * math.cos(a), .05 * math.sin(a), 1.66), .007, 6)


def greatsword(x, t):
    sword(x, t, 1.08, .06, .34, .17, 1.15)
    if t > 1:
        for s in (-1, 1):
            plate("steel", [(0, 0), (s * .06, .03 + .01 * t), (0, .045)], .007, (x + s * .028, 0, .62), FRONT, edge=.001)


def maul(x, t):
    haft(x, .05, 1.3, .023)
    if t == 1:
        lathe("oak", [(0, -.12), (.07, -.11), (.078, 0), (.07, .11), (0, .12)], (x, 0, 1.34), towards((1, 0, 0)), sides=14)
        for s in (-1, 1):
            tube("iron_forged", (x + s * .085, 0, 1.34), (x + s * .105, 0, 1.34), .086, .06, 20, .002)
        return
    box("iron_forged", (.20, .09, .11), (x, 0, 1.35), edge=.014)
    lathe("steel", [(.055, 0), (.068, .06), (0, .08)], (x + .10, 0, 1.35), towards((1, 0, 0)), sides=4 if t == 2 else 8)
    sweep("iron_forged", [(x - .10, 0, 1.36), (x - .18, 0, 1.35), (x - .24, 0, 1.28)], .02)
    lathe("iron_forged", [(.022, 0), (.012, .06), (0, .2)], (x, 0, 1.4), sides=8)
    if t == 3:
        gear("bronze", 22, .0085, .1, (x, 0, 1.35), FRONT, spokes=6, bore=.012)
        for i in range(5):
            lathe("steel", [(.014, 0), (0, .06)], (x + .17, 0, 1.305 + .022 * i), towards((1, 0, 0)), sides=4)
        for z in (.9, 1.1):
            tube("bronze", (x, 0, z), (x, 0, z + .03), .032, .022, 18, .002)


def make():
    stand(((shield, -.95), (spear, -.3), (greatsword, .25), (maul, .9)), 2.7, ROW_HIGH)
