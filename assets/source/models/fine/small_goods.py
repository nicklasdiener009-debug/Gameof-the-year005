"""Goods of the first stages and the kitchen that have no model elsewhere, for the pictures in the menus.

GOODS: name: (what builds it, turn in the picture in degrees, seen from the front).
"""
import math
from functools import partial

from goods.shapes import heap, tint
from kit import *

pi = math.pi


def ore(colour, seed):
    heap(0, 0, colour, .085, seed, 6, 10)


def mud():
    lathe(tint("3a281c"), [(0, 0), (.22, 0), (.20, .035), (.15, .06), (.13, .10), (.07, .13), (0, .15)], sides=22)
    for i in range(7):
        a = i * 2.4
        lathe(tint("5a3020"), [(0, -.02), (.024, 0), (0, .022)], (.12 * math.cos(a), .12 * math.sin(a), .10 - .01 * i), sides=6)


def salt():
    lathe("linen", [(0, 0), (.10, 0), (.13, .05), (.12, .12), (.085, .16), (.11, .19)], sides=30)
    heap(0, 0, "e8ecf4", .045, 5, 4, 1)
    for i in range(16):
        a, r = i * 2.4, .078 * math.sqrt(i / 16)
        lathe(tint("dfe8f6"), [(0, -.022), (.02, 0), (0, .026)], (r * math.cos(a), r * math.sin(a), .175 + .02 * (1 - r / .08)), turned(i, i * .7, 0), sides=4)
    sweep("rope", [(.092 * math.cos(a), .092 * math.sin(a), .157) for a in (i * pi / 16 for i in range(32))], .006, closed=True)


def bread():
    crust, cut = tint("6e3c16"), tint("d9b478")
    for x, y, z, turn in ((-.10, .05, 0, .3), (.09, -.03, 0, -.2), (0, .02, .11, .9)):
        with placed((x, y, z), turned(0, 0, turn)):
            lathe(crust, [(0, 0), (.09, .01), (.115, .045), (.09, .095), (0, .125)], sides=32)
            for u in (-.04, 0, .04):
                box(cut, (.012, .11 - abs(u), .008), (u, 0, .118 - abs(u) * .35), edge=.003)


def bowl():
    lathe("oak", [(0, 0), (.08, 0), (.085, .015), (.17, .10), (.18, .13), (.165, .13), (.15, .10), (0, .09)], sides=44)
    lathe(tint("c08a3c"), [(0, .112), (.156, .110), (.150, .100)], sides=40)
    for i in range(12):
        a = i * 2.4
        r = .13 * math.sqrt(i / 12)
        lathe(tint(("d8b060", "8a9a48", "b5562c")[i % 3]), [(0, -.012), (.018, 0), (0, .012)], (r * math.cos(a), r * math.sin(a), .116), sides=8)
    rod("oak_dark", (.05, .02, .11), (.22, .13, .25), .010, 12)


def tankard(liquid, tall):
    for i in range(12):
        a = i * pi / 6
        box("oak", (.056, .018, tall), (.10 * math.cos(a), .10 * math.sin(a), tall / 2), turned(0, 0, a + pi / 2), edge=.004)
    for z in (.03, tall - .035):
        tube("iron_forged", (0, 0, z - .012), (0, 0, z + .012), .116, .10, 40, .002)
    lathe(tint(liquid), [(0, tall - .02), (.094, tall - .02), (.09, tall - .04)], sides=32)
    lathe(tint("f0e4c4"), [(0, tall + .014), (.06, tall + .02), (.10, tall), (.08, tall - .02)], sides=24)
    sweep("oak_dark", [(.11, 0, tall * .85), (.19, 0, tall * .82), (.205, 0, tall * .5), (.18, 0, tall * .22), (.11, 0, tall * .2)], .014)


def ham(meat, fat, smoked):
    lathe(tint(meat), [(0, -.02), (.09, 0), (.125, .07), (.11, .16), (.06, .24), (.034, .29), (0, .30)], turn=turned(pi / 2, 0, .6), place=(0, 0, .12), sides=36)
    lathe(tint(fat), [(0, -.024), (.075, -.012), (.094, .004)], turn=turned(pi / 2, 0, .6), place=(0, 0, .12), sides=36)
    lathe(tint("e6dcc4"), [(0, .28), (.018, .29), (.018, .36), (.03, .37), (.024, .395), (0, .40)], turn=turned(pi / 2, 0, .6), place=(0, 0, .12), sides=18)
    if smoked:
        for u in (.07, .15):
            sweep("rope", [(math.cos(.6) * r * math.cos(a) + math.sin(.6) * u, math.sin(.6) * r * math.cos(a) - math.cos(.6) * u, .12 + r * math.sin(a))
                           for r in [.13 - (u - .07) * .15] for a in (i * pi / 16 for i in range(32))], .006, closed=True)


def spring():
    sweep("bronze", [(.10 * math.cos(a), .10 * math.sin(a), .02 + a * .0105) for a in (i * pi / 12 for i in range(24 * 5))], .015)
    for z in (0, .33):
        tube("steel", (0, 0, z), (0, 0, z + .022), .125, .05, 36, .003)


def plain(build, *more):
    return partial(build, *more), 0, False


GOODS = {"washed_iron_ore": plain(ore, "6e3020", 3), "washed_copper_ore": plain(ore, "2c6a58", 4), "ore_mud": plain(mud), "casting_salt": plain(salt),
         "barley_bread": plain(bread), "barley_pottage": plain(bowl), "small_beer": plain(tankard, "c98a2c", .22), "strong_ale": plain(tankard, "5a2c12", .28),
         "raw_meat": plain(ham, "701a20", "e8c9b4", False), "smoked_meat": plain(ham, "42180e", "a8643a", True), "speed_spring": plain(spring)}
