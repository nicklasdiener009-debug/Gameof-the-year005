"""The families the goods are made from. Each is about 0.4 m and stands on z = 0 at x, y."""
import math
import random

from kit import *
import kit

pi = math.pi


def tint(colour):
    return f"tint_{colour}"


def barrel(x, y, colour, mark="drip"):
    lathe("oak", [(0, 0), (.13, 0), (.17, .14), (.17, .24), (.13, .38), (.115, .38), (.11, .36), (0, .36)], (x, y, 0), sides=20)
    for z, r in ((.05, .143), (.33, .143)):
        tube("iron_forged", (x, y, z - .015), (x, y, z + .015), r + .006, r - .012, 24, .002)
    tube(tint(colour), (x, y, .17), (x, y, .23), .176, .16, 28, .001)
    lathe(tint(colour), [(0, .362), (.105, .362), (0, .375)], (x, y, 0), sides=20)


def bolt_of_cloth(x, y, colour, band=None):
    for k, z in enumerate((.07, .2)):
        rod(tint(colour), (x - .2, y + .02 * k, z), (x + .2, y + .02 * k, z), .068, 20)
        for u in (-.2, .2):
            tube("oak", (x + u - .012, y + .02 * k, z), (x + u + .012, y + .02 * k, z), .03, .015, 12, .001)
    plate(tint(colour), [(-.2, 0), (.2, 0), (.19, .2), (-.19, .2)], .008, (x, y - .08, .012), turned(1.2, 0, 0), edge=.001)
    if band:
        for u in (-.09, .09):
            tube(tint(band), (x + u - .012, y, .07), (x + u + .012, y, .07), .073, .06, 24, .001)


def coil(x, y, material, wire=.016, turns=6, r=.15):
    pts = [(x + (r - .012 * (i % 48 > 24)) * math.cos(i * pi / 12), y + r * math.sin(i * pi / 12), .02 + i * turns * wire * 2 / (24 * turns)) for i in range(24 * turns + 1)]
    sweep(material, pts, wire)


def spools(x, y, colour):
    for dx, dy in ((-.11, .05), (.11, .05), (0, -.11)):
        for z in (0, .2):
            lathe("oak", [(0, 0), (.085, 0), (.085, .022), (0, .022)], (x + dx, y + dy, z), sides=20)
        lathe(tint(colour), [(0, .022), (.066, .03), (.075, .11), (.066, .19), (0, .2)], (x + dx, y + dy, 0), sides=20)


def heap(x, y, colour, size=.07, seed=1, sides=6, n=14):
    r = random.Random(seed)
    for i in range(n):
        a, d, up = i * 2.4, .17 * math.sqrt(i / n), 1 - i / n
        h = size * (.75 + .5 * r.random())
        lathe(tint(colour), [(0, -h * .7), (h * .8, -h * .25), (h * .65, h * .35), (0, h * .75)],
              (x + d * math.cos(a), y + d * math.sin(a), h * .6 + .1 * (1 - up) * 0 + .09 * (i < 4)), turned(r.random(), r.random(), r.random() * 3), sides=sides)


def bars(x, y, material):
    for row, z in ((3, 0), (2, .065), (1, .13)):
        for i in range(row):
            u = y + (i - (row - 1) / 2) * .11
            plate(material, [(-.052, 0), (.052, 0), (.036, .06), (-.036, .06)], .34, (x, u, z), turned(pi / 2, 0, pi / 2), edge=.006)


def jug(x, y, colour, body="brick_fire"):
    lathe(body, [(0, 0), (.1, 0), (.15, .11), (.13, .22), (.055, .29), (.05, .34), (.065, .36), (0, .36)], (x, y, 0), sides=24)
    tube(tint(colour), (x, y, .12), (x, y, .18), .152, .13, 28, .001)
    sweep(body, [(x + .06, y, .34), (x + .15, y, .31), (x + .17, y, .22), (x + .13, y, .18)], .016)
    lathe("oak", [(0, 0), (.04, 0), (.035, .04), (0, .045)], (x, y, .355), sides=12)


def crock(x, y, colour):
    lathe("lime", [(0, 0), (.14, 0), (.16, .2), (.15, .21), (.135, .2), (.12, .02), (0, .02)], (x, y, 0), sides=28)
    lathe(tint(colour), [(0, .15), (.136, .17), (0, .172)], (x, y, 0), sides=28)
    rod("oak", (x - .02, y - .02, .1), (x + .19, y - .13, .34), .012, 8)


def can(x, y, colour):
    lathe("copper_old", [(0, 0), (.12, 0), (.13, .02), (.13, .24), (.07, .3), (.04, .31), (.04, .35), (0, .35)], (x, y, 0), sides=8)
    tube(tint(colour), (x, y, .09), (x, y, .17), .137, .12, 8, .001)
    sweep("iron_forged", [(x + .1, y, .26), (x + .19, y, .37), (x + .23, y, .39)], .016)
    sweep("iron_forged", [(x - .1, y, .25), (x - .07, y, .39), (x + .02, y, .4)], .01)


def pane(x, y, colour, lead=True, arch=True):
    top = [(-.14, .26), (-.09, .35), (0, .4), (.09, .35), (.14, .26)] if arch else [(-.14, .34), (.14, .34)]
    for k in range(3):
        outline = [(-.14, 0), (.14, 0)] + top[::-1]
        plate(tint(colour), outline, .012, (x + .02 * k, y + .07 * k, .02), X90, edge=.002)
        sweep("iron_cast" if lead else "oak", [(x + .02 * k + p, y + .07 * k, q + .02) for p, q in outline], .009, closed=True)
    box("oak", (.34, .24, .025), (x + .02, y + .06, .012), edge=.005)


def book(x, y, colour, z=0, turn=0, clasp=True):
    box(tint(colour), (.26, .34, .025), (x, y, z + .012), turned(0, 0, turn), edge=.006)
    box("lime", (.24, .32, .05), (x + .006, y, z + .05), turned(0, 0, turn), edge=.004)
    box(tint(colour), (.26, .34, .025), (x, y, z + .088), turned(0, 0, turn), edge=.006)
    box(tint(colour), (.03, .34, .098), (x - .12 * math.cos(turn), y - .12 * math.sin(turn), z + .05), turned(0, 0, turn), edge=.01)
    if clasp:
        box("bronze", (.05, .05, .012), (x, y, z + .105), turned(0, 0, turn + pi / 4), edge=.003)


def sheets(x, y, ink, pictures=None):
    for k in range(6):
        box("lime", (.28, .36, .012), (x + .006 * (k % 3), y - .004 * (k % 2), .008 + .014 * k), turned(0, 0, .03 * (k % 3 - 1)), edge=.001)
    for i in range(7):
        box(tint(ink), (.19 if i % 3 else .15, .012, .003), (x, y - .12 + i * .04 + (.06 if pictures else 0) * (i > 3), .092), edge=0)
    if pictures:
        box(tint(pictures), (.13, .11, .004), (x, y - .09, .094), edge=0)
        gear("bronze", 10, .006, .004, (x, y - .09, .098), turned(0, 0, 0), spokes=0, bore=.006)


def bottle(x, y, colour, n=1):
    for i in range(n):
        u = x + (i - (n - 1) / 2) * .11
        lathe(tint(colour), [(0, 0), (.05, 0), (.058, .14), (.018, .2), (.018, .25), (0, .25)], (u, y, 0), sides=18)
        lathe("oak", [(.024, 0), (.02, .03), (0, .033)], (u, y, .25), sides=10)


def tray(x, y, lean):
    with_turn = turned(0, lean, 0)
    box("oak", (.36, .28, .02), (x, y, .09), with_turn, edge=.004)
    for dy in (-.14, .14):
        box("iron_forged", (.36, .012, .07), (x, y + dy, .11), with_turn, edge=.003)
    for dx in (-.14, .14):
        box("oak_dark", (.03, .26, .09 - dx * math.sin(lean) * 1.6), (x + dx, y, .045), edge=.004)


def hub(x, y, shut):
    gear("iron_cast", 20, .016, .08, (x, y, .18), X90, spokes=0 if shut else 5, bore=.035, hub=.06)
    for k in (-1, 1):
        box("oak_dark", (.07, .12, .04), (x + k * .11, y, .02), edge=.005)
    rod("steel", (x, y - .09, .18), (x, y + .09, .18), .033, 16)
    if shut:
        ring_ = [(x + .1 * math.cos(a), y - .05, .18 + .1 * math.sin(a)) for a in (i * pi / 10 for i in range(20))]
        sweep("bronze", ring_, .014, closed=True)
        box("bronze", (.06, .03, .08), (x, y - .06, .08), edge=.01)


def sails(x, y, reefed):
    rod("oak_dark", (x, y, 0), (x, y, .42), .018, 10)
    for s in (-1, 1):
        rod("oak", (x, y, .39), (x + s * .19, y, .39), .012, 8)
        if reefed:
            rod("rope", (x + s * .01, y - .01, .37), (x + s * .18, y - .01, .37), .038, 12)
            for u in (.05, .11, .16):
                tube("leather", (x + s * u - .006, y - .01, .37), (x + s * u + .006, y - .01, .37), .042, .03, 14, .001)
        else:
            plate("lime", [(0, .38), (s * .19, .38), (s * .17, .1), (s * .02, .06)], .008, (x, y, 0), X90, edge=.001)
    box("oak", (.2, .16, .03), (x, y, .015), edge=.005)


def gears(x, y, material, n=2, teeth=16, size=.16):
    for i in range(n):
        r = size * (1 - .3 * i)
        gear(material, teeth, 2 * r / teeth, .04, (x + (i * .14 - .05 * (n - 1)), y - .05 * i, r * 1.2), X90, spokes=5, bore=.02)
    box("oak_dark", (.34, .12, .03), (x + .02, y, .015), edge=.005)


def cylinder(x, y, material, r=.06, long=.4, n=1, bands=None):
    for i in range(n):
        u, z = y + (i - (n - 1) / 2) * r * 2.1, r
        rod(material, (x - long / 2, u, z), (x + long / 2, u, z), r, 20)
        if bands:
            for s in (-.3, .3):
                tube(bands, (x + s * long - .012, u, z), (x + s * long + .012, u, z), r + .006, r - .01, 20, .001)


def column(x, y, material, high=.42):
    lathe(material, [(0, 0), (.1, 0), (.1, .04), (.06, .06), (.05, high - .08), (.09, high - .04), (.1, high), (0, high)], (x, y, 0), sides=20)


def figure(x, y, material, trim="bronze", high=.42):
    lathe(material, [(0, 0), (.11, 0), (.11, .04), (.07, .06), (.045, .2), (.065, .26), (.03, .3), (0, .3)], (x, y, 0), sides=14)
    lathe(material, [(0, -.045), (.045, 0), (0, .045)], (x, y, high - .07), sides=14)
    for s in (-1, 1):
        rod(trim, (x + s * .055, y, .26), (x + s * .13, y - .03, .18 + .08 * (s > 0)), .014, 8)


def clock(x, y, case="oak_dark", face="d8d0b4", tall=False, bells=0):
    high = .44 if tall else .3
    box(case, (.2, .12, high), (x, y, high / 2), edge=.012)
    rod(tint(face), (x, y - .062, high - .11), (x, y - .075, high - .11), .075, 32)
    sweep("bronze", [(x + .078 * math.cos(i * pi / 16), y - .072, high - .11 + .078 * math.sin(i * pi / 16)) for i in range(32)], .009, closed=True)
    rod("iron_forged", (x, y - .082, high - .11), (x + .045, y - .082, high - .085), .006, 6)
    rod("iron_forged", (x, y - .082, high - .11), (x - .008, y - .082, high - .05), .005, 6)
    lathe("copper_old", [(.13, high), (.02, high + .09), (0, high + .1)], (x, y, 0), sides=4)
    for i in range(bells):
        lathe("bronze", [(.04, 0), (.03, .03), (.02, .06), (0, .065)], (x + (i - (bells - 1) / 2) * .085, y + .1, high), sides=14)


def bell(x, y, material="bronze", hung=False, size=1.0):
    z = .12 if hung else 0
    lathe(material, [(.13 * size, z), (.14 * size, z + .015), (.095 * size, z + .07 * size), (.075 * size, z + .17 * size), (.045 * size, z + .21 * size), (0, z + .22 * size)], (x, y, 0), sides=28)
    if hung:
        for s in (-1, 1):
            box("oak_dark", (.04, .06, .42), (x + s * .18, y, .21), edge=.006)
        box("oak", (.42, .08, .07), (x, y, z + .25 * size), edge=.008)


def sphere(x, y, material, r=.11, rings=0, stand="oak_dark"):
    z = r + .09
    lathe(material, [(0, -r)] + [(r * math.sin(a), -r * math.cos(a)) for a in (i * pi / 10 for i in range(1, 10))] + [(0, r)], (x, y, z), sides=24)
    lathe(stand, [(0, 0), (.1, 0), (.02, .06), (.02, .1), (0, .1)], (x, y, 0), sides=14)
    for k in range(rings):
        tilt = .5 * k - .3
        sweep("bronze", [(x + (r + .04 + .02 * k) * math.cos(i * pi / 16), y + (r + .04 + .02 * k) * math.sin(i * pi / 16) * math.cos(tilt), z + (r + .04 + .02 * k) * math.sin(i * pi / 16) * math.sin(tilt)) for i in range(32)], .007, closed=True)


def dial(x, y, material="bronze", face="d8d0b4", marks=12, r=.17):
    rod(tint(face), (x, y, r + .04), (x, y + .03, r + .04), r, 48)
    sweep(material, [(x + r * math.cos(i * pi / 24), y - .004, r + .04 + r * math.sin(i * pi / 24)) for i in range(48)], .016, closed=True)
    for i in range(marks):
        a = i * 2 * pi / marks
        rod(material, (x + r * .72 * math.cos(a), y - .006, r + .04 + r * .72 * math.sin(a)), (x + r * .88 * math.cos(a), y - .006, r + .04 + r * .88 * math.sin(a)), .007, 6)
    rod("iron_forged", (x, y - .012, r + .04), (x + .08, y - .012, r + .1), .009, 6)
    box("oak_dark", (.22, .1, .03), (x, y + .01, .015), edge=.004)


def works(x, y, n=3, plates="bronze"):
    """A small clockwork: two plates on pillars with wheels between."""
    box("oak_dark", (.36, .18, .03), (x, y, .015), edge=.005)
    for u in (-.14, .14):
        rod(plates, (x + u, y, .03), (x + u, y, .3), .016, 10)
    rod(plates, (x - .15, y, .3), (x + .15, y, .3), .014, 10)
    for i in range(n):
        r = .085 - .012 * i
        u = x - .08 + i * .16 / max(n - 1, 1)
        gear("brass" if i % 2 else "bronze", 14 + 2 * i, 2 * r / (14 + 2 * i), .02, (u, y - .02 + .03 * (i % 2), .12 + .08 * (i % 2)), X90, spokes=4, bore=.008)


def tool(x, y, head="steel"):
    rod("oak", (x - .17, y - .06, .025), (x + .08, y + .03, .025), .022, 10)
    plate(head, [(0, -.02), (.1, -.05), (.13, 0), (.08, .045), (0, .02)], .025, (x + .07, y + .025, .012), turned(0, 0, .35), edge=.003)


def box_of(x, y, lid, inside=None):
    box("oak", (.34, .24, .12), (x, y, .06), edge=.008)
    for u in (-.14, .14):
        box("iron_forged", (.025, .25, .126), (x + u, y, .063), edge=.003)
    box(tint(lid), (.3, .2, .02), (x, y, .125), edge=.004)
    if inside:
        for i in range(5):
            rod(inside, (x - .12 + i * .06, y - .07, .15), (x - .12 + i * .06, y + .07, .15), .012, 8)
