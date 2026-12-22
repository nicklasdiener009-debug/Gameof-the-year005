"""Concept only: how each power and liquid machine grows from level to level (geared, pumped, striking, star, as
content/OVERVIEW.md names them). A level keeps what the levels under it added. Places are shares of the plain machine's
box: x and y from -1 to 1 across it, z from 0 (ground) to 1 (its top); sizes are shares of its greater width.
MACHINE, TIER and BOX ("x0 y0 x1 y1 top") come from the environment, see power/tiers.py."""
import json
import math
import os
from pathlib import Path

from kit import *

TIER = int(os.environ.get("TIER", 2))
MACHINE = os.environ.get("MACHINE", "coal_engine")
X0, Y0, X1, Y1, TOP = (float(v) for v in os.environ.get("BOX", "-3 -3 3 3 6").split())
W, D = X1 - X0, Y1 - Y0
SIZE = max(W, D)
METAL = {2: "iron_forged", 3: "bronze", 4: "brass", 5: "brass"}[TIER]
WALL = {2: "brick_laid", 3: "stone_cut", 4: "stone_cut", 5: "enamel"}[TIER]
TIMBER = "enamel" if TIER == 5 else "oak"
BIG = SIZE * .012 + .05                        # thickness of small members
_count = [0]


def at_(x, y, z):
    return ((X0 + X1) / 2 + x * W / 2, (Y0 + Y1) / 2 + y * D / 2, z * TOP)


def name(kind):
    _count[0] += 1
    return f"{kind}_{_count[0]}"


def ring_(centre, r, axis, width, surface, n=40):
    c = V(centre)
    u, v = {"x": (V((0, 1, 0)), V((0, 0, 1))), "y": (V((1, 0, 0)), V((0, 0, 1))), "z": (V((1, 0, 0)), V((0, 1, 0)))}[axis]
    sweep(surface, [c + u * r * math.cos(2 * pi * i / n) + v * r * math.sin(2 * pi * i / n) for i in range(n)], rect(width, width), closed=True, edge=width * .1)
    return u, v


def stand(p, r=0):
    """Two legs from the ground up to p."""
    x, y, z = p
    for s in (-1, 1):
        beam(TIMBER, (x + s * max(r * .7, BIG * 4), y, 0), (x, y, z), BIG * 2.2, edge=BIG * .2)


def wheel(x, y, z, r, axis="x", speed=.5, legs=True):
    """A toothed wheel that turns."""
    p, r = at_(x, y, z), r * SIZE
    teeth = max(12, int(r * 14))
    with moving(name("wheel"), p, spin=axis, ratio=speed):
        gear(METAL if TIER > 2 else "iron_cast", teeth, 2 * r / teeth, r * .14, (0, 0, 0), {"x": Y90, "y": X90, "z": None}[axis] or Matrix(), spokes=6, bore=r * .07, hub=r * .2)
    if legs and axis != "z":
        stand(p, r)
    elif legs:
        rod("iron_forged", (p[0], p[1], 0), p, r * .08, 10)


def tank(x, y, z, r, h):
    """A vessel on legs, with its pipe down to the ground."""
    (px, py, pz), r, h = at_(x, y, z), r * SIZE, h * SIZE
    skin = {2: "iron_cast", 3: "copper_old", 4: "brass", 5: "enamel"}[TIER]
    lathe(skin, [(0, 0), (r * .7, h * .03), (r, h * .15), (r, h * .8), (r * .75, h * .95), (r * .2, h), (0, h)], (px, py, pz), sides=28)
    for k in (.2, .5, .78):
        tube(METAL, (px, py, pz + h * k - BIG), (px, py, pz + h * k + BIG), r + BIG, r - BIG, 28, .01)
    for a in range(4):
        c, s = math.cos(pi / 4 + a * pi / 2), math.sin(pi / 4 + a * pi / 2)
        beam(TIMBER, (px + c * r, py + s * r, 0), (px + c * r * .75, py + s * r * .75, pz + h * .1), BIG * 2, edge=BIG * .2)
    rod("copper", (px, py, .1), (px, py, pz), r * .14, 12)


def boiler(x, y, z, r, long, along="y"):
    (px, py, pz), r, long = at_(x, y, z), r * SIZE, long * SIZE
    d = V((0, 1, 0)) if along == "y" else V((1, 0, 0))
    a, b = V((px, py, pz)) - d * long / 2, V((px, py, pz)) + d * long / 2
    rod({2: "iron_cast", 3: "bronze", 4: "brass", 5: "enamel"}[TIER], a, b, r, 24)
    for k in (.08, .36, .64, .92):
        q = a.lerp(b, k)
        tube(METAL, q - d * BIG, q + d * BIG, r + BIG, r - BIG, 24, .01)
    for k in (.2, .8):
        q = a.lerp(b, k)
        box(WALL, (r * 1.6, BIG * 6, max(.2, q.z - r * .6)), (q.x, q.y, max(.1, (q.z - r * .6) / 2)), None if along == "y" else turned(0, 0, pi / 2), edge=BIG)


def stack(x, y, h, r):
    (px, py, _), h, r = at_(x, y, 0), h * TOP, r * SIZE
    box(WALL, (r * 3, r * 3, r * 3), (px, py, r * 1.5), edge=r * .15)
    lathe("brick_laid" if TIER < 5 else "enamel", [(r, r * 3), (r * .65, h)], (px, py, 0), sides=12)
    for k in (.45, .7, .93):
        tube(METAL, (px, py, h * k - BIG), (px, py, h * k + BIG), r * (1.05 - .35 * k) + BIG, r * (1.05 - .35 * k) - BIG, 16, .01)
    lathe(METAL, [(r * .75, h), (r, h + r * .5), (r * .4, h + r * 1.2), (0, h + r * 2.4)], (px, py, 0), sides=8)


def gallery(z, r, x=0, y=0):
    """A walk with a railing round the machine at height z, on posts."""
    (px, py, pz), r = at_(x, y, z), r * SIZE
    tube(TIMBER, (px, py, pz), (px, py, pz + BIG * 2), r, r - BIG * 9, 32, .01)
    ring_((px, py, pz + 1.0), r - BIG, "z", BIG * 1.4, METAL)
    for k in range(16):
        a = 2 * pi * (k + .5) / 16
        rod(METAL, (px + (r - BIG) * math.cos(a), py + (r - BIG) * math.sin(a), pz), (px + (r - BIG) * math.cos(a), py + (r - BIG) * math.sin(a), pz + 1.0), BIG * .6, 6)
        if k % 2 == 0:
            beam(TIMBER, (px + r * .97 * math.cos(a), py + r * .97 * math.sin(a), 0), (px + r * .97 * math.cos(a), py + r * .97 * math.sin(a), pz), BIG * 2, edge=BIG * .2)


def lantern(x, y, z, r, h):
    """A house of stained glass under a steep roof."""
    (px, py, pz), r, h = at_(x, y, z), r * SIZE, h * SIZE
    tube(WALL, (px, py, pz), (px, py, pz + h * .1), r * 1.12, r * .7, 8, .02)
    for k in range(8):
        a, b = 2 * pi * k / 8, 2 * pi * (k + 1) / 8
        p = V((px + r * math.cos(a), py + r * math.sin(a), pz))
        q = V((px + r * math.cos(b), py + r * math.sin(b), pz))
        rod(METAL, p, p + V((0, 0, h * .75)), BIG, 8)
        m = (p + q) / 2
        with placed(m, turned(0, 0, (a + b) / 2 + pi / 2)):
            pointed_frame(METAL, (q - p).length - BIG * 3, h * .45, BIG * 1.2, BIG, (0, 0, h * .12), X90)
            plate(("glass_red", "glass_blue", "glass_gold")[k % 3], [(-(q - p).length / 2 + BIG * 2, 0)] + pointed((q - p).length - BIG * 4, h * .45, 8) + [((q - p).length / 2 - BIG * 2, 0)], .03, (0, 0, h * .12), X90, edge=0)
    tube(METAL, (px, py, pz + h * .75), (px, py, pz + h * .8), r * 1.1, r * .8, 8, .02)
    lathe("slate", [(r * 1.15, pz + h * .8), (r * .4, pz + h * 1.25), (0, pz + h * 1.7)], (px, py, 0), sides=8)
    lathe(METAL, [(0, pz + h * 1.68), (BIG * 2, pz + h * 1.75), (0, pz + h * 1.95)], (px, py, 0), sides=8)
    if pz > .1:
        for k in range(4):
            a = pi / 4 + k * pi / 2
            rod("iron_forged", (px + r * math.cos(a), py + r * math.sin(a), max(0, pz - h * .6)), (px + r * math.cos(a), py + r * math.sin(a), pz), BIG, 8)


def rose(x, y, z, r, axis="y", speed=.2):
    """A round window of glass in a gilded frame, turning."""
    p, r = at_(x, y, z), r * SIZE
    with moving(name("rose"), p, spin=axis, ratio=speed):
        u, v = ring_((0, 0, 0), r, axis, r * .09, METAL)
        ring_((0, 0, 0), r * .35, axis, r * .06, METAL, 24)
        for k in range(12):
            a, b = 2 * pi * k / 12, 2 * pi * (k + 1) / 12
            line = [(.37 * r, a), (.95 * r, a), (.95 * r, (a + b) / 2), (.95 * r, b), (.37 * r, b)]
            turn = {"x": Y90 @ turned(0, 0, pi / 2), "y": X90, "z": Matrix()}[axis]
            plate(("glass_red", "glass_blue", "glass_gold")[k % 3], [(q * math.cos(t), q * math.sin(t)) for q, t in line], .03, (0, 0, 0), turn, edge=0)
            rod(METAL, (0, 0, 0), u * r * math.cos(a) + v * r * math.sin(a), r * .025, 8)
    stand(p, r)


def spire(x, y, z, h):
    (px, py, pz), h = at_(x, y, z), h * TOP
    r = max(BIG * 3, h * .09)
    if pz > .1:
        rod(TIMBER, (px, py, 0), (px, py, pz), r * .5, 8)
    lathe(WALL, [(r, pz), (r * .75, pz + h * .4), (r * 1.1, pz + h * .42), (r * 1.1, pz + h * .48)], (px, py, 0), sides=8)
    lathe(METAL, [(r * .9, pz + h * .48), (r * .3, pz + h * .8), (r * .45, pz + h * .83), (0, pz + h)], (px, py, 0), sides=8)


def crest(z, along, n, h):
    """A row of small pinnacles along a ridge."""
    for k in range(n):
        t = -1 + 2 * (k + .5) / n
        x, y = (0, t * .85) if along == "y" else (t * .85, 0)
        px, py, pz = at_(x, y, z)
        lathe(METAL, [(h * SIZE * .18, pz), (h * SIZE * .06, pz + h * SIZE * .5), (0, pz + h * SIZE)], (px, py, 0), sides=6)
    a, b = (at_(0, -.85, z), at_(0, .85, z)) if along == "y" else (at_(-.85, 0, z), at_(.85, 0, z))
    beam(METAL, a, b, BIG * 1.5, edge=BIG * .2)


def planets(x, y, z, r):
    """Planets going round, the mark of the star level."""
    (px, py, pz), r = at_(x, y, z), r * SIZE
    rod("brass", (px, py, pz - r * .9), (px, py, pz), BIG * 1.5, 10)
    lathe("glass_gold", [(0, -r * .16), (r * .14, -r * .08), (r * .16, 0), (r * .14, r * .08), (0, r * .16)], (px, py, pz), sides=16)
    for n, (q, a, speed) in enumerate(((.45, .3, .25), (.7, 2.6, .17), (1.0, 4.3, .1))):
        with moving(name("planet"), (px, py, pz - r * .06 * (n + 1)), spin="z", ratio=speed):
            ring_((0, 0, 0), q * r, "z", r * .025, "brass", 56)
            rod("brass", (0, 0, 0), (q * r * math.cos(a), q * r * math.sin(a), 0), r * .02, 8)
            s = r * (.06 + .02 * n)
            lathe(("enamel", "bronze", "glass_blue")[n], [(0, -s), (s * .87, -s * .5), (s, 0), (s * .87, s * .5), (0, s)], (q * r * math.cos(a), q * r * math.sin(a), 0), sides=16)


def arm(x0, y0, z0, x1, y1, z1, r=.04):
    """A beam or pipe from place to place."""
    rod(METAL, at_(x0, y0, z0), at_(x1, y1, z1), max(BIG, r * SIZE), 12)


def dome(x, y, z, r):
    """A ribbed dome with a finial."""
    (px, py, pz), r = at_(x, y, z), r * SIZE
    skin = {2: "iron_cast", 3: "copper_old", 4: "brass", 5: "enamel"}[TIER]
    curve = [(r * math.cos(a), r * 1.15 * math.sin(a)) for a in (pi / 2 * i / 10 for i in range(11))]
    lathe(skin, [(q, pz + h) for q, h in curve], (px, py, 0), sides=32)
    for k in range(12):
        a = 2 * pi * k / 12
        sweep(METAL, [(px + (q + BIG * .5) * math.cos(a), py + (q + BIG * .5) * math.sin(a), pz + h) for q, h in curve], rect(BIG * 1.4, BIG * 1.4), edge=BIG * .1)
    tube(METAL, (px, py, pz - BIG * 3), (px, py, pz + BIG), r + BIG * 2, r - BIG * 3, 32, .01)
    lathe(METAL, [(BIG * 3, pz + r * 1.15), (BIG, pz + r * 1.35), (BIG * 2.5, pz + r * 1.45), (0, pz + r * 1.8)], (px, py, 0), sides=8)


def ribs(z0, z1, r, n=6):
    """Pointed ribs that rise from the ground round the machine and meet over it."""
    r = r * SIZE
    mx, my = at_(0, 0, 0)[:2]
    a0, a1 = z0 * TOP, z1 * TOP
    for k in range(n):
        a = 2 * pi * (k + .5) / n
        line = [(r, 0), (r * 1.04, a0 * .6), (r, a0), (r * .82, a0 + (a1 - a0) * .5), (r * .48, a0 + (a1 - a0) * .84), (0, a1)]
        sweep(METAL, [(mx + q * math.cos(a), my + q * math.sin(a), h) for q, h in line], rect(BIG * 1.2, BIG * 1.2), edge=BIG * .15)
        box(WALL, (BIG * 4, BIG * 4, BIG * 4), (mx + r * math.cos(a), my + r * math.sin(a), BIG * 2), turned(0, 0, a), edge=BIG)
    lathe(METAL, [(0, a1 - BIG * 3), (BIG * 4, a1), (BIG, a1 + BIG * 4), (0, a1 + BIG * 12)], (mx, my, 0), sides=8)


def belfry(x, y, z, r):
    """An open stone bell house under a needle roof."""
    (px, py, pz), r = at_(x, y, z), r * SIZE
    tube(WALL, (px, py, pz), (px, py, pz + r * .3), r * 1.15, r * .4, 4, .03)
    for k in range(4):
        a = k * pi / 2
        rod(WALL, (px + r * math.cos(a), py + r * math.sin(a), pz), (px + r * math.cos(a), py + r * math.sin(a), pz + r * 1.8), r * .13, 8)
    lathe("bronze" if TIER < 4 else "brass", [(r * .55, 0), (r * .48, r * .12), (r * .32, r * .35), (r * .26, r * .7), (0, r * .8)], (px, py, pz + r * .6), sides=20)
    rod(METAL, (px - r, py, pz + r * 1.6), (px + r, py, pz + r * 1.6), r * .07, 8)
    lathe("slate", [(r * 1.3, pz + r * 1.8), (r * .35, pz + r * 2.8), (0, pz + r * 4.2)], (px, py, 0), sides=4)
    if pz > .1:
        for k in range(4):
            a = k * pi / 2
            rod("iron_forged", (px + r * math.cos(a), py + r * math.sin(a), pz - r * 1.5), (px + r * math.cos(a), py + r * math.sin(a), pz), BIG, 8)


def jib(x, y, h, reach, way=1):
    """A crane: a mast, an arm, a stay, a chain and its load."""
    (px, py, _), h, reach = at_(x, y, 0), h * TOP, reach * SIZE * way
    beam(TIMBER, (px, py, 0), (px, py, h), BIG * 4, edge=BIG * .4)
    beam(TIMBER, (px, py, h * .72), (px + reach, py, h * .93), BIG * 3, edge=BIG * .3)
    rod(METAL, (px, py, h), (px + reach, py, h * .93), BIG * .8, 8)
    rod(METAL, (px, py, h * .4), (px + reach * .5, py, h * .82), BIG, 8)
    rod("iron_forged", (px + reach, py, h * .93), (px + reach, py, h * .5), BIG * .5, 8)
    box(TIMBER, (BIG * 12, BIG * 12, BIG * 9), (px + reach, py, h * .5 - BIG * 4), edge=BIG)
    lathe(METAL, [(BIG * 3, h), (0, h + BIG * 12)], (px, py, 0), sides=8)


# one list for each level: geared, pumped, striking, star
GROW = {
    # the horse gets a great crown wheel over the roof, a second floor of tanks, a glass lantern, then the planets
    "horse_mill": [[(wheel, 0, 0, 1.12, .2, "z", .3, False), (wheel, .42, 0, 1.12, .07, "z", -.8, False)],
                   [(tank, .95, .95, .25, .1, .2), (tank, -.95, .95, .25, .1, .2), (ribs, .8, 1.3, .56, 8)],
                   [(dome, 0, 0, 1.22, .15)],
                   [(planets, 0, 0, 1.95, .5)]],
    # the windmill gets a tail wheel, a governor house, a rose vane and a ring of planets round its cap
    "windmill": [[(wheel, 0, .75, .86, .12, "y", -.6, False), (jib, -.75, -.75, .5, .35, -1)],
                   [(tank, .7, .7, .0, .12, .3), (tank, -.7, .7, .0, .12, .3), (belfry, .75, -.75, .0, .14)],
                 [(rose, 0, .8, 1.0, .22, "y"), (spire, 0, 0, 1.02, .18)],
                 [(planets, 0, 0, 1.28, .55)]],
    # the bucket wheel gets driving wheels at its sides, a water tower, a window inside the great ring, a moon above
    "water_intake": [[(wheel, -.85, -.55, .25, .13, "x", .6), (wheel, -.85, .55, .25, .13, "x", -.6)],
                     [(tank, .8, .75, .55, .11, .22), (arm, .8, .75, .75, .15, .3, .95, .025)],
                     [(rose, 0, 0, .57, .2, "x"), (spire, 0, -.7, .9, .25), (spire, 0, .7, .9, .25)],
                     [(planets, 0, 0, 1.3, .35)]],
    # the coal engine gets a second boiler, a second chimney and great flywheel, a glass engine hall, the planets
    "coal_engine": [[(boiler, .8, .2, .16, .07, .4), (wheel, -.95, -.6, .25, .14, "x", .7)],
                    [(stack, .9, .9, .8, .035), (tank, .85, -.75, .25, .09, .14), (arm, .8, .2, .27, .85, -.75, .25, .012)],
                    [(lantern, -.3, .1, .8, .13, .2), (rose, -1.05, 0, .55, .14, "x")],
                    [(planets, -.3, .1, 1.35, .28)]],
    # the cistern grows collars of walks, side vessels, a glass crown and a moon dial
    "cistern": [[(ribs, .6, 1.25, .56, 4)],
                [(tank, .95, 0, .0, .13, .45), (tank, -.95, 0, .0, .13, .45), (arm, -.95, 0, .42, .95, 0, .42, .02)],
                   [(dome, 0, 0, 1.28, .2), (rose, 0, -1.02, .55, .16, "y")],
                [(planets, 0, 0, 1.85, .7)]],
    # the great cistern gets a ring of small towers, a second ring of vessels, a great glass lantern, planets
    "great_cistern": [[(spire, .9, .9, .0, .85), (spire, -.9, .9, .0, .85), (spire, .9, -.9, .0, .85), (spire, -.9, -.9, .0, .85)],
                   [(arm, .9, .9, .6, -.9, .9, .6, .012), (arm, -.9, -.9, .6, .9, -.9, .6, .012), (jib, -1.0, 0, .9, .3, -1), (jib, 1.0, 0, .9, .3, 1)],
                   [(ribs, .75, 1.42, .6, 8), (rose, 0, -1.02, .45, .13, "y")],
                      [(planets, 0, 0, 1.55, .55)]],
    # the weight tower gets a second weight gear, side buttress towers, a glass clock head, an orrery crown
    "weight_tower": [[(wheel, -.7, 0, .2, .22, "x", .4), (wheel, .7, 0, .2, .22, "x", -.4)],
                   [(spire, .95, .95, .0, .55), (spire, -.95, .95, .0, .55), (spire, .95, -.95, .0, .55), (spire, -.95, -.95, .0, .55)],
                   [(rose, 0, -.85, .8, .42, "y"), (belfry, 0, 0, 1.02, .3)],
                     [(planets, 0, 0, 1.28, 1.0)]],
    # the oil well gets a second pumping wheel, settling vessels, a glass head on the derrick, planets
    "oil_well": [[(wheel, -.85, .35, .14, .13, "x", .6), (wheel, .85, .35, .14, .13, "x", -.6)],
                 [(boiler, .85, -.1, .1, .08, .35), (tank, -.85, -.35, .0, .09, .22)],
                   [(dome, 0, -.55, 1.0, .12), (jib, .9, -.8, .45, .35, 1)],
                 [(planets, 0, -.55, 1.35, .35)]],
    # the oil engine gets outside flywheels, stills, a glass hall over the beams, planets
    "oil_engine": [[(wheel, -1.0, -.5, .2, .14, "x", .5), (wheel, 1.0, -.5, .2, .14, "x", -.5)],
                   [(boiler, .9, .35, .2, .07, .35), (boiler, -.9, .35, .2, .07, .35), (stack, 0, .95, .75, .03)],
                   [(rose, 0, -1.02, .5, .16, "y"), (lantern, 0, 0, .68, .14, .2)],
                   [(planets, 0, 0, 1.2, .35)]],
    # the Blackfire engine gets a third and fourth tower, side boilers, a great window and a spire hall, a whole sky
    "great_engine": [[(stack, .8, .75, .7, .028), (stack, -.8, .75, .7, .028)],
                     [(boiler, -.92, -.15, .09, .045, .3), (boiler, .92, -.15, .09, .045, .3), (tank, .8, .35, .1, .06, .13), (tank, -.8, .35, .1, .06, .13)],
                     [(rose, 0, -1.03, .5, .16, "y"), (crest, .84, "y", 9, .06), (lantern, 0, -.05, .84, .1, .15)],
                     [(planets, 0, -.05, 1.3, .42)]],
    "ore_washer": [[(wheel, -.9, -.45, .4, .11, "x", .7), (wheel, -.9, .45, .4, .11, "x", -.7)],
                   [(tank, .75, .6, .7, .1, .18), (tank, .75, -.6, .7, .1, .18), (arm, .75, -.6, .8, .75, .6, .8, .018)],
                   [(rose, 0, -.95, .95, .14, "y"), (crest, 1.02, "y", 7, .09)],
                   [(planets, 0, 0, 1.65, .3)]],
    "rendering_vat": [[(boiler, .85, .2, .14, .1, .6), (wheel, -.9, .5, .25, .16, "x", .6)],
                      [(tank, -.7, -.7, .35, .13, .3), (tank, .7, -.7, .35, .13, .3), (stack, .8, .8, .95, .05)],
                   [(dome, 0, 0, 1.1, .24), (jib, -.9, .9, 1.0, .4, -1)],
                      [(planets, 0, 0, 1.6, .55)]],
    "millpond_wheel": [[(wheel, .75, -.55, .35, .14, "x", -.6), (wheel, -.55, -.75, .3, .09, "x", .9)],
                       [(tank, -.85, .5, .95, .09, .15), (tank, .85, .5, .95, .09, .15), (arm, -.85, .5, 1.1, .85, .5, 1.1, .015)],
                   [(spire, -.8, .0, .9, .45), (spire, .8, .0, .9, .45), (spire, -.8, .9, .9, .45), (spire, .8, .9, .9, .45), (belfry, 0, .5, 1.1, .08)],
                       [(planets, 0, .5, 1.75, .35)]],
    "deep_shaft": [[(wheel, -.9, -.4, .2, .18, "x", .6), (jib, .9, -.6, .5, .5, 1)],
                   [(boiler, .85, .0, .08, .1, .55), (stack, .9, .9, .55, .05)],
                   [(rose, 0, -.75, .78, .2, "y"), (spire, -.85, -.85, .0, .5), (spire, -.85, .85, .0, .5), (belfry, 0, 0, 1.0, .2)],
                   [(planets, 0, 0, 1.35, .7)]],
}


def make():
    fitted = Path(__file__).with_name("fit.json")        # places found by power/fit.py, where it has run
    fitted = json.loads(fitted.read_text("utf-8")).get(MACHINE) if fitted.exists() else None
    for level in (fitted or [[[p.__name__, *how] for p, *how in level] for level in GROW[MACHINE]])[:TIER - 1]:
        for found in filter(None, level):
            globals()[found[0]](*found[1:])
