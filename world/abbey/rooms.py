"""Concept interiors of places on the three extraction maps. Each is cut open towards -y to be looked into; its floor's
middle is at 0, 0, 0. Loot stands on shelves and tables, where a searching player has to stop and can be caught."""
import math
import random

from clutter import crate
from kit import box, beam, lathe, mark, pi, placed, turned
from shared import block, face, lantern
from stage import piece
from village import barrel, blob, sack, spar

DARK, PALE = "oak_dark", "oak"


def shell(w, d, wall, floor, high=3.2, beams=True):
    if floor == PALE:
        for k in range(int(w / .4)):
            a = -w / 2 + w * k / int(w / .4)
            block(PALE, (a, -d / 2, -.08), (a + w / int(w / .4) - .008, d / 2, 0))
    else:
        block(floor, (-w / 2, -d / 2, -.08), (w / 2, d / 2, 0))
    block(wall, (-w / 2 - .4, d / 2, 0), (w / 2 + .4, d / 2 + .4, high))
    for s in (-1, 1):
        block(wall, (s * w / 2 + min(0, s) * .4, -d / 2, 0), (s * w / 2 + max(0, s) * .4, d / 2, high))
    if beams:
        for x in (-w / 3, 0, w / 3):
            spar(DARK, (x, -d / 2, high), (x, d / 2, high), .22, .2, 0, .02)


def table(x, y, long, wide=.9, high=.8):
    for k in (-1, 0, 1):
        spar(PALE, (x - long / 2, y + k * wide / 3, high), (x + long / 2, y + k * wide / 3, high), wide / 3 - .008, .07, 0, .008)
    for s in (-1, 1):
        for t in (-1, 1):
            spar(DARK, (x + s * (long / 2 - .12), y + t * (wide / 2 - .1), 0), (x + s * (long / 2 - .12), y + t * (wide / 2 - .1), high - .03), .09, .09, 0, .008, out=(0, 1, 0))


def bench(x, y, long):
    spar(PALE, (x - long / 2, y, .45), (x + long / 2, y, .45), .3, .06, 0, .008)
    for s in (-1, 1):
        box(DARK, (.07, .28, .43), (x + s * (long / 2 - .15), y, .215), edge=.006)


def candle(x, y, z, watts=12):
    lathe("copper", [(0, 0), (.06, 0), (.07, .015), (.02, .02), (0, .02)], (x, y, z), sides=10)
    lathe("lime", [(.018, .02), (.017, .17), (0, .17)], (x, y, z), sides=8)
    box("amber", (.012, .012, .028), (x, y, z + .19), edge=0)
    mark("light", (x, y - .05, z + .28), glow="amber", watts=watts)


def mugs(x, y, z, n, seed):
    d = random.Random(seed)
    for _ in range(n):
        at = (x + d.uniform(-.8, .8), y + d.uniform(-.25, .25), z)
        if d.random() < .6:
            lathe("brick_fire", [(0, 0), (.05, 0), (.055, .12), (.045, .12), (.04, .02)], at, sides=10)
        else:
            lathe(PALE, [(0, 0), (.14, 0), (.15, .02), (.11, .02), (0, .012)], at, sides=14)
            blob("leather", (.14, .1, .07), (at[0], at[1], at[2] + .04), turned(0, 0, d.random() * 6), 1, square=1, sides=(8, 5))


def shelves(x, y, wide, rows, seed):
    """Shelves against a back wall whose face is at y."""
    d = random.Random(seed)
    for s in (-1, 1):
        spar(DARK, (x + s * wide / 2, y - .2, 0), (x + s * wide / 2, y - .2, .25 + .55 * rows), .08, .36, 0, .008, out=(0, 1, 0))
    for r in range(rows):
        z = .35 + .55 * r
        spar(PALE, (x - wide / 2, y - .2, z), (x + wide / 2, y - .2, z), .4, .05, 0, .006)
        u = x - wide / 2 + .2
        while u < x + wide / 2 - .2:
            what = d.randrange(4)
            if what == 0:
                lathe("brick_fire", [(0, 0), (.09, 0), (.13, .1), (.09, .23), (.05, .26), (.06, .29), (0, .29)], (u, y - .2, z + .025), sides=12)
            elif what == 1:
                box(PALE, (.3, .28, .2), (u, y - .2, z + .125), turned(0, 0, d.uniform(-.2, .2)), edge=.01)
            elif what == 2:
                blob("rope", (.3, .26, .24), (u, y - .2, z + .13), None, 1, square=.7, sides=(9, 6))
            else:
                for k in range(3):
                    box("leather", (.07, .2, .28 - .03 * k), (u - .08 + .08 * k, y - .2, z + .165 - .015 * k), edge=.006)
            u += d.uniform(.34, .5)


def hearth(x, y, wide=2.2):
    """A fireplace on a back wall whose face is at y."""
    for s in (-1, 1):
        block("ashlar", (x + s * wide / 2 - .18, y - .55, 0), (x + s * wide / 2 + .18, y, 1.35))
    block("stone_cut", (x - wide / 2 - .3, y - .65, 1.35), (x + wide / 2 + .3, y, 1.6))
    block("brick_fire", (x - wide / 2 + .35, y - .5, 1.6), (x + wide / 2 - .35, y, 3.2))
    face("iron_cast", (x - wide / 2 + .18, y - .02, 0), (x + wide / 2 - .18, y - .02, 0), (x + wide / 2 - .18, y - .02, 1.35), (x - wide / 2 + .18, y - .02, 1.35))
    block("stone_cut", (x - wide / 2 - .2, y - .85, 0), (x + wide / 2 + .2, y - .55, .08))
    for a in (-.4, .1, .45):
        beam(DARK, (x + a - .35, y - .3, .1), (x + a + .2, y - .25, .22), .13, edge=0)
    for a, h in ((-.25, .42), (0, .6), (.25, .36)):
        lathe("fire", [(.13, 0), (.09, h * .5), (0, h)], (x + a, y - .28, .15), sides=7)
    mark("light", (x, y - .8, .7), glow="amber", watts=130)
    lathe("iron_cast", [(0, 0), (.16, .03), (.21, .18), (.17, .3), (.19, .33)], (x + .1, y - .32, .55), sides=14)
    beam("iron_forged", (x + .1, y - .32, .9), (x + .1, y - .32, 1.35), .02, edge=0)


def bunk(x, y):
    """A bed of two floors, 2 x .9 m."""
    for s in (-1, 1):
        for t in (-1, 1):
            spar(DARK, (x + s * 1.0, y + t * .45, 0), (x + s * 1.0, y + t * .45, 1.95), .1, .1, 0, .01, out=(0, 1, 0))
    for z in (.4, 1.35):
        for t in (-1, 1):
            spar(PALE, (x - 1, y + t * .45, z), (x + 1, y + t * .45, z), .05, .2, 0, .006)
        box("rope", (1.9, .86, .14), (x, y, z + .05), edge=.04)
        box("leather", (1.2, .9, .07), (x + .3, y - .01, z + .14), edge=.02)
        blob("rope", (.4, .6, .16), (x - .72, y, z + .2), None, 1, square=.6, sides=(9, 5))


def lanterns(*places):
    for x, y, z in places:
        lantern((x, y, z), 0, watts=70)
        beam("iron_forged", (x, y, z + .24), (x, y, 3.15), .012, edge=0)


@piece(tris=(60000, 1, 1, 1), levels=4)
def inn_taproom(level):
    """King's Road: the taproom. 9 x 6 m: the hearth, two long tables, the counter with its barrels."""
    shell(9, 6, "lime", PALE)
    hearth(-2.3, 3.0)
    for y, x in ((.6, -2.0), (-1.3, -.9)):
        table(x, y, 3.0), bench(x, y - .7, 2.8), bench(x, y + .7, 2.8)
        mugs(x, y, .835, 9, int(x * 9)), candle(x + .1, y, .835)
    block(PALE, (1.6, .9, 0), (4.5, 1.5, 1.05)), block(DARK, (1.5, .8, 1.05), (4.5, 1.6, 1.13))
    mugs(3.0, 1.2, 1.13, 7, 4)
    shelves(3.0, 3.0, 2.6, 4, 2)
    for x in (2.2, 3.1):
        barrel((x, 2.1, 0), 0, r=.38, high=.9)
    with placed((4.05, -.6, .5), turned(0, 0, pi / 2)):
        with placed(turn=turned(-pi / 2)):
            barrel((0, 0, -.45), 0, r=.4, high=.9)
    lanterns((0, -.3, 2.5), (2.8, .4, 2.5))


@piece(tris=(60000, 1, 1, 1))
def mine_bunkroom(level):
    """Salt mine: where the night shift slept and left in a hurry."""
    shell(8, 5, "rubble", PALE, 3.0)
    for x in (-2.6, 0, 2.6):
        bunk(x, 1.95)
    table(-.6, -.3, 1.6, .8), bench(-.6, -.95, 1.4), mugs(-.6, -.3, .835, 6, 8), candle(-.9, -.2, .835)
    for x, y, t in ((-3.4, -.6, .2), (3.3, .1, -.3), (3.2, -1.0, .15)):
        crate((x, y, 0), (.8, .6, .5), t, 0)
    crate((3.3, .1, .5), (.6, .5, .4), .1, 0)
    for x, y in ((1.3, -.9), (1.9, -.4)):
        sack((.7, .45, .4), (x, y, .2), turned(0, 0, x), 0)
    for k in range(4):                                          # picks on the wall
        x = -3.7
        beam(PALE, (x, -.2 + .45 * k, .1), (x - .2, -.2 + .45 * k, 1.35), .045, edge=0)
        beam("iron_forged", (x - .2, -.42 + .45 * k, 1.28), (x - .2, .02 + .45 * k, 1.36), .05, edge=0)
    lanterns((-1.3, .5, 2.3), (1.6, -.5, 2.3))


@piece(tris=(60000, 1, 1, 1))
def mine_store(level):
    """Salt mine: the paymaster's store, the richest room above the water."""
    shell(7, 5, "salt", PALE, 3.0)
    shelves(-1.9, 2.5, 2.4, 4, 11), shelves(.8, 2.5, 2.4, 4, 12)
    table(.3, -.2, 2.0, 1.0)
    for k in range(5):                                          # salt cakes and coin on the table
        lathe("brass", [(0, 0), (.05, 0), (.05, .02 + .02 * k), (0, .02 + .02 * k)], (-.3 + .13 * k, -.35, .835), sides=12)
    for k in range(4):
        box("salt", (.22, .16, .12), (.55 + .24 * (k % 2), -.05 + .2 * (k // 2), .9), turned(0, 0, .1 * k), edge=.02)
    candle(-.5, .1, .835, 20)
    box(DARK, (1.0, .6, .55), (2.7, 1.7, .275), edge=.03)        # the iron-bound chest
    for x in (2.35, 2.7, 3.05):
        box("iron_forged", (.07, .63, .58), (x, 1.7, .29), edge=.006)
    box("brass", (.12, .03, .14), (2.7, 1.38, .36), edge=.006)
    for x, y in ((-2.8, .4), (-2.6, -.6), (-2.0, -.1)):
        barrel((x, y, 0), 0, r=.33, high=.75, turn=x)
    for x, y in ((2.6, -.4), (2.9, -1.1), (2.3, -1.2)):
        sack((.75, .5, .45), (x, y, .22), turned(0, 0, y), 0)
    lanterns((0, .7, 2.3), (-2.0, -.8, 2.3))


@piece(tris=(60000, 1, 1, 1))
def abbey_scriptorium(level):
    """Sunken Abbey: the clockmaker monks' writing room; their drawings are the loot."""
    shell(9, 6, "ashlar", "paving", 3.2)
    shelves(-2.9, 3.0, 2.4, 4, 21), shelves(2.9, 3.0, 2.4, 4, 22)
    lathe("bronze", [(1.0, 0), (1.0, .07), (.86, .07), (.86, 0)], (0, 2.98, 2.0), turned(pi / 2), sides=40)
    for k in range(12):                                         # the dial, stopped at seven minutes to twelve
        a = k * pi / 6
        box("bronze", (.05, .04, .13), (.72 * math.sin(a), 2.93, 2.0 + .72 * math.cos(a)), turned(0, a), edge=0)
    for long, a in ((.7, -.73), (.45, -.06)):
        beam("iron_forged", (0, 2.9, 2.0), (long * math.sin(a), 2.9, 2.0 + long * math.cos(a)), .06, .02, edge=0)
    for x in (-2.6, 0, 2.6):
        for y in (-1.2, .7):
            table(x, y, 1.3, .75, .9), bench(x, y - .65, .8)
            box("lime", (.5, .36, .012), (x - .15, y, .945), turned(0, 0, .15 * x), edge=0)
            box("leather", (.26, .34, .09), (x + .38, y + .12, .98), turned(0, 0, -.3), edge=.008)
            candle(x - .5, y + .2, .935, 9)
    d = random.Random(6)
    for _ in range(40):                                         # pages on the floor
        box("lime", (.21, .28, .004), (d.uniform(-4, 4), d.uniform(-2.5, 2), .004 + d.random() * .01), turned(0, 0, d.random() * 6), edge=0)
    lanterns((-1.4, 1.6, 2.5), (1.4, 1.6, 2.5))


@piece(tris=(60000, 1, 1, 1))
def abbey_refectory(level):
    """Sunken Abbey: the dining hall, laid for a meal nobody finished."""
    shell(11, 6, "ashlar", "paving", 3.2)
    hearth(3.3, 3.0, 2.4)
    for y in (-1.4, .9):
        table(-.8, y, 6.4, 1.0), bench(-.8, y - .75, 6.2), bench(-.8, y + .75, 6.2)
        for k, x in enumerate((-3.0, -1.0, 1.2)):
            mugs(x, y, .835, 8, k * 5 + int(y * 7)), candle(x + .3, y, .835, 14)
    for x in (-4.4, -3.3):
        barrel((x, 2.4, 0), 0, r=.42, high=1.0, turn=x)
    for x in (-1.8, .3):
        box("leather", (.8, .03, 1.5), (x, 2.97, 2.1), edge=0)   # banners
        lathe("bronze", [(.24, 0), (.24, .02), (.18, .02), (.18, 0)], (x, 2.95, 2.3), turned(pi / 2), sides=24)
    lanterns((-2.5, -.2, 2.5), (1.5, -.2, 2.5))
