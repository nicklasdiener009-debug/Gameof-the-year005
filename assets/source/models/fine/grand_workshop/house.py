"""The guild house of the Grand Workshop. In the middle and behind, the master's tower over the round table: four pointed
arches, a steep tiled gable and the great gear window in its front. In front of it, low and open to the sky, the four
benches, each under a small gablet with its own gear; pinnacles at the two front corners; narrow tiled arcades along the
north wall. No roof lies over a tool.
"""
from functools import partial

import kit
from workshops.shared import *
from parts import house as roofs
from parts import shared
from parts.shared import peg
from grand_workshop.concept import AT, CAM_Y, FRONT_Y, TOOLS, WHEEL_Z, WY

TS, TN, TX = 2.35, 6.0, 3.9          # the tower's posts
EAVES, RIDGE = 6.1, 9.6
PITCH = math.degrees(math.atan((RIDGE - EAVES) / TX))
POSTS = (-10.75, -5.75, 0, 5.75, 10.75)
# A hall this wide has many parts: every edge gets one bevel, so that the tiles and arches stay whole in the game.
box, sweep, timber = (partial(f, rounds=1) for f in (kit.box, kit.sweep, shared.timber))


def arch(surface, a, b, apex, wide=.26, deep=.28, sharp=.68):
    """A pointed arch from a to b (x, y on plan), its tip at the height apex."""
    a, b = V((a[0], a[1], 0)), V((b[0], b[1], 0))
    span = (b - a).length
    spring = apex - tip(span, 0, sharp)
    mid, d = (a + b) / 2, (b - a) / span
    line = [mid + d * u + V((0, 0, z)) for u, z in pointed(span, spring, 11, sharp)]
    side = V((-d.y, d.x, 0))
    sweep(surface, line, rect(wide, deep), edge=.02)
    for s in (-1, 1):
        for p, q in ((a, 1), (b, -1)):
            peg(p + d * q * .02 + side * s * deep / 2 + V((0, 0, spring)), side * s, .05, .04)


def post(x, y, high, wide=.32, foot=.9):
    box("stone_cut", (wide + .24, wide + .24, foot), (x, y, foot / 2), edge=.05)
    box("stone_cut", (wide + .12, wide + .12, .14), (x, y, foot + .05), edge=.04)
    timber("oak", (x, y, foot + .1), (x, y, high), wide, wide, .05)
    for z in (foot + .28, high - .25):
        box("iron_forged", (wide + .02, wide + .02, .07), (x, y, z), edge=.006)


def finial(x, y, z, high):
    lathe("iron_forged", [(0, -.12), (.09, -.08), (.11, 0), (.05, .07), (.035, high * .45), (.08, high * .55), (.03, high * .66), (.012, high), (0, high)], (x, y, z), sides=10)


def tower():
    for x in (-TX, TX):
        for y in (TS, TN):
            post(x, y, 6.15, .48, 1.2)
    for y in (TS, TN):
        arch("oak", (-TX, y), (TX, y), 5.55, .30, .28, .60)
        timber("oak", (-TX - .3, y, EAVES - .15), (TX + .3, y, EAVES - .15), .30, .34, .05)
    for x in (-TX, TX):
        arch("oak", (x, TS), (x, TN), 5.55, .22, .24, .75)
        timber("oak", (x, TS - .25, EAVES - .15), (x, TN + .25, EAVES - .15), .30, .30, .05)
    # the two gables: open framing, pointed like the arches
    for y in (TS + .2, TN - .05):
        for s in (-1, 1):
            timber("oak", (s * TX, y, EAVES), (0, y, RIDGE - .14), .20, .24, .03)
            timber("oak", (s * 1.95, y, EAVES), (s * 1.95, y, RIDGE - 2.05), .16, .16, .02)
    timber("oak", (-2.35, TS + .2, WHEEL_Z), (2.35, TS + .2, WHEEL_Z), .18, .22, .03)
    for s in (-1, 1):
        timber("oak", (0, TN - .05, EAVES), (s * 1.4, TN - .05, RIDGE - 1.6), .14, .14, .02)
    timber("oak", (0, TN - .05, EAVES), (0, TN - .05, RIDGE - .3), .18, .18, .025)
    with placed((0, (TS + TN) / 2, 0), turned(0, 0, pi / 2)):
        roofs.gable_roof("tile", TN - TS, 2 * TX, EAVES, PITCH, over=.28, ends=.22, step=.9)
    for y in (TS - .15, TN + .15):
        finial(0, y, RIDGE + .06, .36)


def gablets():
    for x in POSTS:
        post(x, FRONT_Y, 5.9, .32 if x else .34)
    for n, (a, b) in enumerate(zip(POSTS, POSTS[1:])):
        mid = (a + b) / 2
        arch("oak", (a, FRONT_Y), (b, FRONT_Y), 5.66, .22, .30)
        with placed((mid, FRONT_Y, 0), turned(0, 0, pi / 2)):
            top = roofs.gable_roof("tile", .62, 2.3, 6.05, 50, over=.22, ends=.14, step=.3)
        finial(mid, FRONT_Y - .42, top + .08, .5)
        for s in (-1, 1):
            timber("oak", (mid + s * 1.15, FRONT_Y - .28, 6.05), (mid, FRONT_Y - .28, top - .06), .12, .12, .018)
        timber("oak", (mid, FRONT_Y - .27, 6.0), (mid, FRONT_Y - .27, top - .1), .12, .10, .015)
        teeth = (16, 20, 24, 28)[n]                      # the four benches, each with its wheel
        with placed((mid, FRONT_Y - .36, 6.52), X90):
            gear("bronze", teeth, .78 / teeth, .07, spokes=4 + n % 2 * 2, bore=.04)
    timber("oak", (-10.95, FRONT_Y, 5.88), (10.95, FRONT_Y, 5.88), .34, .34, .05)
    for x in (-10.75, 10.75):                            # pinnacles
        timber("oak", (x, FRONT_Y, 6.0), (x, FRONT_Y, 7.2), .24, .24, .04)
        with placed((x + (.06 if x < 0 else -.06), FRONT_Y, 0)):
            top = roofs.hip_roof("tile", .46, .46, 7.2, 68, over=.14, step=.3)
            finial(0, 0, top + .02, .6)
        for y in (-.2, .2):
            sweep("iron_forged", [(x, FRONT_Y + y, 6.1), (x, FRONT_Y + y * 2.4, 6.45), (x, FRONT_Y + y * 1.2, 7.0)], rect(.04, .05))


def arcades():
    for s in (-1, 1):
        xs = (s * 4.45, s * 7.55, s * 10.65)
        for x in xs:
            post(x, 5.95, 3.55, .24, .7)
        for a, b in zip(xs, xs[1:]):
            arch("oak", (min(a, b), 5.95), (max(a, b), 5.95), 3.42, .16, .18, .62)
        for y in (5.95, 7.7):
            timber("oak", (s * 4.3, y, 3.55), (s * 10.85, y, 3.55), .22, .22, .03)
        for x in xs:
            timber("oak", (x, 5.95, 3.5), (x, 7.7, 3.5), .18, .2, .025)
        with placed((s * 7.6, 6.82, 0)):
            roofs.gable_roof("tile", 6.2, 1.75, 3.68, 42, over=.2, ends=.12, step=.8)


def walls():
    for s in (-1, 1):                                    # the ends: a low stone curb and an arcade, open for the shaft
        x = s * 10.76
        box("stone_cut", (.45, 14.2, .42), (x, .5, .21), edge=.04)
        ys = (FRONT_Y, -3.9, -1.25, 1.25, 3.6, 5.95)
        for y in ys[1:-1]:
            post(x, y, 3.6, .24, .7)
        for a, b in zip(ys, ys[1:]):
            arch("oak", (x, a + .1), (x, b - .1), 3.45, .16, .18, .68)
        timber("oak", (x, FRONT_Y, 3.6), (x, 5.95, 3.6), .24, .26, .04)
        for a, b in zip(ys, ys[1:]):
            if a != -1.25:                               # a brick breast below, as high as the sill
                box("brick_laid", (.22, b - a - .3, .55), (x, (a + b) / 2, .69), edge=.02)
                box("stone_cut", (.32, b - a - .24, .10), (x, (a + b) / 2, 1.01), edge=.02)
    for x in range(-10, 11):                             # north wall, the way out open
        if abs(x) > 1:
            box("brick_laid", (1.0, .3, 3.4), (x, 7.75, 1.7), edge=.02)
            box("stone_cut", (1.0, .38, .12), (x, 7.75, 3.45), edge=.02)


def back():
    """The north face: buttresses of stone and blind pointed arches of brick between them."""
    for s in (-1, 1):
        xs = (1.3, 4.3, 7.45, 10.65)
        for x in xs:
            for wide, deep, low, high in ((.46, .10, 0, 1.5), (.36, .07, 1.5, 2.9)):
                box("stone_cut", (wide, deep, high - low), (s * x, 7.9 + deep / 2, (low + high) / 2), edge=.03)
        for a, b in zip(xs, xs[1:]):
            mid, wide = s * (a + b) / 2, b - a - .7
            line = pointed(wide, 3.15 - tip(wide, 0, .75), 9, .75)
            sweep("stone_cut", [(mid - wide / 2, 7.93, .5)] + [(mid + u, 7.93, z) for u, z in line] + [(mid + wide / 2, 7.93, .5)], rect(.14, .08), edge=.012)
            with placed((mid, 7.93, 1.9), X90):
                lathe("stone_cut", [(.30, -.04), (.40, -.04), (.40, .04), (.30, .04), (.30, -.04)], sides=36)
            with placed((mid, 7.91, 1.9), X90):
                gear("bronze", 18, .5 / 18, .05, spokes=6, bore=.035)


def pedestal(x, y, wide, long, high=.95):
    """A dressed stone block with plinth and cap that a post of a bench stands in."""
    box("stone_cut", (wide + .10, long + .10, .22), (x, y, .11), edge=.04)
    box("stone_cut", (wide, long, high - .22), (x, y, (high + .22) / 2), edge=.035)
    box("stone_cut", (wide + .08, long + .08, .12), (x, y, high + .02), edge=.03)
    box("iron_forged", (wide + .02, long + .02, .05), (x, y, high - .14), edge=.006)


def crown(x, y, half, low, apex):
    """A pointed arch of forged bar over a bench, from post to post, with a knop on its tip."""
    line = [(x + u, y, z) for u, z in pointed(2 * half, apex - tip(2 * half, 0, .8), 9, .8)]
    sweep("iron_forged", [(x - half, y, low)] + line + [(x + half, y, low)], rect(.07, .09), edge=.006)
    finial(x, y, apex + .1, .34)


def benches():
    """The four benches: each in stone, under a crown of iron."""
    saw, hammer, lathe_, drill = TOOLS
    for s in (-1, 1):
        pedestal(saw + s * .95, AT, .48, .70)
        pedestal(hammer + s * .72, AT + (1.35 + CAM_Y) / 2, .38, CAM_Y - 1.35 + .50)
        pedestal(lathe_ + s * 1.05, AT, .46, .86)
        pedestal(drill + s * .75, AT + .42, .46, .56)
    crown(saw, AT, .95, 4.75, 5.55)
    crown(hammer, AT + CAM_Y, .66, 2.55, 3.75)
    crown(lathe_, AT, 1.05, 2.6, 4.25)
    crown(drill, AT + .42, .75, 4.3, 5.2)


def boarded(y):
    """Dark boards that close the back of a gable, cut to its slope."""
    n = 17
    for i in range(n):
        x = -3.4 + 6.8 * (i + .5) / n
        w = 6.8 / n / 2 - .012
        fall = (RIDGE - EAVES) / TX
        low = EAVES + .02
        plate("oak_dark", [(x - w, low), (x + w, low), (x + w, RIDGE - .18 - fall * abs(x + w)), (x - w, RIDGE - .18 - fall * abs(x - w))], .06, (0, y, 0), X90, edge=.006, rounds=1)


def dressing():
    """What makes the tower the master's: boarded gables, pinnacles, a gallery rail and tracery in the arches."""
    boarded(TS + .42)
    boarded(TN - .22)
    for x in (-TX, TX):
        for y in (TS, TN):
            out = .22 if x > 0 else -.22
            timber("oak", (x + out, y, EAVES - .1), (x + out, y, 7.55), .26, .26, .04)
            with placed((x + out, y, 0)):
                top = roofs.hip_roof("tile", .44, .44, 7.55, 68, over=.13, step=.3)
                finial(0, 0, top + .02, .5)
            box("stone_cut", (.56, .56, .16), (x, y, EAVES - .42), edge=.04)
    y = TS - .22                                          # the gallery over the south arch
    box("oak", (2 * TX - .2, .42, .08), (0, y, EAVES - .34), edge=.015)
    timber("iron_forged", (-TX + .2, y - .17, EAVES + .34), (TX - .2, y - .17, EAVES + .34), .045, .05, .008)
    for i in range(21):
        x = -TX + .3 + (2 * TX - .6) * i / 20
        if abs(x) > .55:
            rod("iron_forged", (x, y - .17, EAVES - .32), (x, y - .17, EAVES + .33), .016, 6)
    for x in (-2.9, -1.0, 1.0, 2.9):
        sweep("iron_forged", [(x, TS - .05, EAVES - .9), (x, TS - .24, EAVES - .7), (x, TS - .4, EAVES - .38)], rect(.06, .07), edge=.004)
    for s in (-1, 1):                                     # a wheel in each shoulder of the great arch
        with placed((s * 3.05, TS - .02, 5.2), X90):
            gear("bronze", 24, .62 / 24, .08, spokes=6, bore=.04)
        lathe("iron_forged", [(.40, -.04), (.47, -.04), (.47, .04), (.40, .04), (.40, -.04)], (s * 3.05, TS - .02, 5.2), X90, sides=36)


def make():
    tower()
    gablets()
    arcades()
    walls()
    back()
    benches()
    dressing()
