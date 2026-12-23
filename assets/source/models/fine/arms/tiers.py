"""The first fighting styles' weapons in three tiers, one row each (lowest at the bottom).

Tier 1 is plain forged iron and bare oak. Tier 2 adds steel, leather and iron fittings.
Tier 3 adds bronze, the toothed wheel and pointed-arch piercings. The tiers differ in shape, not only colour.
"""
import math

from kit import *
import kit
from arms.body import FRONT, blade, grip, pommel, haft

pi = math.pi
ROW_HIGH = 1.5


def cross(x, z, half, t):
    if t == 1:
        box("iron_forged", (half * 1.6, .022, .022), (x, 0, z), edge=.004)
        return
    droop = .03 if t == 2 else .06
    sweep("iron_forged", [(x + half * u, 0, z + droop * u * u) for u in (i / 6 - 1 for i in range(13))], .011)
    for s in (-1, 1):
        lathe("iron_forged" if t == 2 else "bronze", [(0, -.016), (.016, 0), (0, .016)], (x + s * half, 0, z + droop), sides=12)
    if t == 3:
        for s in (-1, 1):
            sweep("bronze", [(x + s * (.015 + .045 * math.sin(a)), 0, z + .012 + .075 * (1 - math.cos(a))) for a in (i * pi / 16 for i in range(8))], .006)
        gear("bronze", 14, .0045, .03, (x, 0, z), FRONT, spokes=0, bore=.005)


def knob(x, z, t, r):
    if t == 1:
        lathe("iron_forged", [(0, -r), (r * .9, -r * .5), (r * .9, r * .5), (0, r)], (x, 0, z), sides=8)
    elif t == 2:
        lathe("steel", [(0, -r), (r, -r * .3), (r * .8, r * .6), (0, r)], (x, 0, z), sides=20)
    else:
        pommel(x, z, r * 1.25)


def sword(x, t, long=.82, wide=.046, grip_long=.21, half=.12, scale=1.0):
    knob(x, .05, t, .032 * scale)
    z = .075
    grip(x, z, grip_long, .016 * scale, wraps=t > 1)
    z += grip_long + .015
    cross(x, z, half, t)
    blade(x, z + .01, long * (1 + .06 * (t - 1)), wide * (1 + .1 * (t - 1)), .009 * scale)
    if t == 3:
        for i in range(3):
            gear("bronze", 10, .0028 * scale, .012, (x, 0, z + .08 + i * .075 * scale), FRONT, spokes=0, bore=.003)


def longsword(x, t):
    sword(x, t)


def dagger(x, t):
    sword(x, t, .28, .034, .11, .055, .75)


def axe(x, t):
    haft(x, .05, .84)
    z = .77
    heads = {1: [(.02, -.035), (.13, -.07), (.14, .05), (.02, .035), (-.035, .03), (-.035, -.03)],
             2: [(.02, -.045), (.09, -.07), (.15, -.15), (.19, -.03), (.17, .10), (.02, .045), (-.055, .025), (-.11, 0), (-.055, -.025)],
             3: [(.02, -.045), (.08, -.06), (.13, -.19), (.20, -.10), (.215, .03), (.17, .13), (.08, .065), (.02, .045), (-.03, .045), (-.14, .075), (-.09, 0), (-.14, -.075), (-.03, -.045)]}
    head = heads[t]
    plate("iron_forged", head, .018 + .003 * t, (x, 0, z), FRONT, edge=.005)
    if t > 1:
        edge = head[2:6]
        sweep("steel", [(x + p, 0, z + q) for p, q in edge], .007)
    if t == 3:
        gear("bronze", 18, .0062, .034, (x, 0, z), FRONT, spokes=5, bore=.007)
        for p, q in ((.11, -.07), (.13, .03)):
            tube("bronze", (x + p, -.016, z + q), (x + p, .016, z + q), .022, .014, 18, .002)
        lathe("steel", [(.018, 0), (.01, .05), (0, .13)], (x, 0, .84), sides=8)


def mace(x, t):
    haft(x, .05, .66)
    z = .72
    if t == 1:
        lathe("iron_forged", [(0, -.07), (.055, -.05), (.06, .04), (0, .075)], (x, 0, z), sides=8)
        for i in range(8):
            rivet((x + .058 * math.cos(i * pi / 4), .058 * math.sin(i * pi / 4), z), towards((math.cos(i * pi / 4), math.sin(i * pi / 4), 0)), .014)
        return
    lathe("iron_forged", [(0, -.09), (.03, -.08), (.042, 0), (.03, .08), (0, .09)], (x, 0, z), sides=20)
    wing = [(.035, -.08), (.085, -.02), (.095, .02), (.06, .03), (.035, .08)] if t == 2 else [(.035, -.1), (.075, -.05), (.12, .015), (.07, .02), (.09, .075), (.035, .09)]
    for i in range(6 if t == 2 else 8):
        a = 2 * pi * i / (6 if t == 2 else 8)
        plate("steel" if t == 3 else "iron_forged", wing, .012, (x, 0, z), turned(0, 0, a) @ FRONT, edge=.003)
    if t == 3:
        for dz in (-.095, .095):
            gear("bronze", 16, .0065, .016, (x, 0, z + dz), turned(0, 0, 0), spokes=0, bore=.01)
        lathe("bronze", [(.02, 0), (.012, .04), (0, .11)], (x, 0, z + .1), sides=8)
    else:
        lathe("iron_forged", [(0, .085), (.02, .095), (0, .14)], (x, 0, z), sides=14)


def finger(metal, x, base, lengths, r, lean, gap):
    """Three jointed plates with a dark joint between them, curling a little to the front."""
    px, py, pz = base
    for k, long in enumerate(lengths):
        q = (px + lean * long, py - .012 * k, pz + long)
        rod("leather", (px, py, pz), q, r * .7, 10)
        lathe(metal, [(0, 0), (r * 1.1, .006), (r * .95, long - gap), (0, long - gap * .4)], (px, py, pz),
              towards((q[0] - px, q[1] - py, q[2] - pz)), sides=12)
        px, py, pz = q
        r *= .9


def gauntlet(x, t):
    metal = {1: "leather", 2: "iron_forged", 3: "steel"}[t]
    flare = {1: .058, 2: .072, 3: .09}[t]
    lathe(metal, [(flare, .08), (flare * .9, .12), (.046, .27), (.04, .29)], (x, 0, 0), sides=24)
    lathe("leather", [(0, .09), (.04, .27), (.036, .33)], (x, 0, 0), sides=16)
    for z, r in ((.085, flare), (.275, .046)):
        tube("bronze" if t == 3 else "iron_forged", (x, 0, z - .007), (x, 0, z + .007), r + .006, r - .004, 28, .002)
    # the palm: wider at the knuckles, flat front to back
    plate("leather", [(-.038, .29), (.038, .29), (.056, .41), (-.052, .41)], .04, (x, 0, 0), FRONT, edge=.012)
    if t > 1:
        for i in range(3):
            z = .30 + i * .033
            w = .042 + i * .005
            plate(metal, [(-w, z), (w, z), (w + .003, z + .03), (0, z + .042), (-w - .003, z + .03)], .008, (x, -.024 - .002 * i, 0), FRONT, edge=.002)
    for i in range(4):
        bx = x - .037 + i * .026
        short = (.82, 1.0, 1.06, .93)[i]
        finger(metal, x, (bx, 0, .41), [.042 * short, .032 * short, .027 * short], .013, (i - 1.5) * .07, .006)
        if t == 3:
            gear("bronze", 10, .0024, .012, (bx, -.03, .408), FRONT, spokes=0, bore=.002)
        elif t == 2:
            rivet((bx, -.028, .405), towards((0, -1, 0)), .01)
    finger(metal, x, (x - .045, -.012, .32), [.045, .034, .028], .013, -.75, .006)
    if t == 1:
        for i in range(4):
            tube("rope", (x, 0, .30 + i * .028), (x, 0, .312 + i * .028), .046 + i * .003, .03, 16, .001)


COLUMNS = ((longsword, -1.0), (axe, -.45), (mace, .15), (dagger, .58), (gauntlet, .98))


def make():
    for t in (1, 2, 3):
        for build, x in COLUMNS:
            before = set(bpy.context.scene.objects)
            build(x, t)
            for o in set(bpy.context.scene.objects) - before:
                if o.parent is None:
                    o.location.z += (t - 1) * ROW_HIGH
        box("stone_cut", (2.45, .3, .045), (0, 0, (t - 1) * ROW_HIGH - .04), edge=.01)
