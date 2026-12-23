"""Alchemy, traps, sorcery and mounted gear in three tiers (lowest row is tier 1)."""
import math

from kit import *
import kit
from arms.body import FRONT
from arms.tiers2 import stand

pi = math.pi


def ring(metal, x, y, z, r, wire, flat=False):
    pts = [(x + r * math.cos(a), y + (r * math.sin(a) if flat else 0), z + (0 if flat else r * math.sin(a))) for a in (i * pi / 12 for i in range(24))]
    sweep(metal, pts, wire, closed=True)


def flasks(x, t):
    """A clay pot with a rag, then stoppered flasks on a belt, then a caged triple vessel with a striker."""
    if t == 1:
        for dx, r in ((-.09, .07), (.08, .055)):
            lathe("brick_fire", [(0, 0), (r * .8, .01), (r, r), (r * .5, r * 1.8), (r * .35, r * 2.2), (0, r * 2.2)], (x + dx, 0, 0), sides=16)
            sweep("rope", [(x + dx, 0, r * 2.2), (x + dx + .02, -.02, r * 2.7), (x + dx + .05, -.03, r * 2.5)], .008)
        return
    n = 3
    box("leather" if t == 2 else "oak_dark", (.34, .12, .04), (x, 0, .02), edge=.01)
    for i, liquid in enumerate(("melt", "liquid", "bronze")[:n]):
        u = x + (i - 1) * .11
        lathe(liquid, [(0, 0), (.035, .008), (.048, .06), (.03, .11), (.014, .135), (0, .135)], (u, 0, .045), sides=20)
        lathe("bronze" if t == 3 else "oak", [(.017, 0), (.02, .035), (0, .04)], (u, 0, .175), sides=12)
        if t == 3:
            for k in range(4):
                a = k * pi / 2 + pi / 4
                sweep("bronze", [(u + q * math.cos(a), q * math.sin(a), z) for q, z in ((.04, .04), (.056, .105), (.035, .16), (.015, .2))], .005)
            gear("bronze", 12, .004, .012, (u, 0, .235), turned(0, 0, 0), spokes=4, bore=.004)
        else:
            ring("iron_forged", u, 0, .09, .05, .004, True)
    if t == 3:
        for s in (-1, 1):
            sweep("iron_forged", [(x + s * .17, 0, .03), (x + s * .17, 0, .28), (x + s * .1, 0, .33), (x, 0, .34)], .008)
        gear("bronze", 20, .0055, .02, (x, 0, .34), FRONT, spokes=5, bore=.006)


def trap(x, t):
    """Sharp stakes, then a jawed spring trap, then a spring wheel with a crown of blades."""
    lathe("oak" if t == 1 else "iron_forged", [(0, 0), (.21, 0), (.2, .035), (0, .035)], (x, 0, 0), sides=10 if t < 3 else 16)
    if t == 1:
        for i in range(7):
            a = i * 2 * pi / 7
            p = (x + .12 * math.cos(a), .12 * math.sin(a), .03)
            lathe("oak_dark", [(.022, 0), (.016, .08), (0, .17 + .02 * (i % 2))], p, sides=6)
        return
    teeth = 9 if t == 2 else 13
    high = .2 if t == 2 else .28
    for s in (-1, 1):
        jaw = [(x + s * high * .8 * math.sin(a), -.19 * math.cos(a), .045 + high * .9 * math.sin(a)) for a in (i * pi / 14 for i in range(15))]
        sweep("steel" if t == 3 else "iron_forged", jaw, .012)
        for i in range(1, teeth):
            p = jaw[int(i * 14 / teeth)]
            lathe("steel", [(.012, 0), (0, .055)], p, towards((-s, 0, .6)), sides=4)
    if t == 2:
        lathe("iron_forged", [(.07, 0), (.06, .02), (0, .02)], (x, 0, .035), sides=16)
    else:
        for s in (-1, 1):
            gear("bronze", 18, .0065, .025, (x, s * .2, .06), FRONT, spokes=5, bore=.008)
        gear("bronze", 24, .007, .02, (x, 0, .055), turned(0, 0, 0), spokes=6, bore=.01)


def focus(x, t):
    """What a caster holds: a knotted staff, then a staff with a dial, then a staff with a turning clockwork sphere."""
    rod("oak_dark", (x, 0, 0), (x, 0, 1.55), .02, 12)
    for z in (.05, .8, 1.45):
        tube("rope" if t == 1 else ("iron_forged" if t == 2 else "bronze"), (x, 0, z), (x, 0, z + .03), .028, .019, 16, .002)
    if t == 1:
        lathe("oak", [(0, 0), (.04, .03), (.055, .09), (.025, .14), (0, .15)], (x, 0, 1.54), sides=7)
        return
    if t == 2:
        ring("iron_forged", x, 0, 1.68, .12, .012)
        gear("bronze", 16, .0075, .016, (x, 0, 1.68), FRONT, spokes=8, bore=.008)
        rod("steel", (x, -.015, 1.68), (x + .05, -.015, 1.75), .006, 8)
        return
    for turn in (0, pi / 3, 2 * pi / 3):
        sweep("bronze", [(x + .17 * math.cos(a) * math.cos(turn), .17 * math.cos(a) * math.sin(turn), 1.74 + .17 * math.sin(a)) for a in (i * pi / 12 for i in range(24))], .009, closed=True)
    ring("steel", x, 0, 1.74, .19, .007, True)
    lathe("melt", [(0, -.06), (.042, -.042), (.06, 0), (.042, .042), (0, .06)], (x, 0, 1.74), sides=20)
    gear("bronze", 20, .0065, .018, (x, 0, 1.55), turned(0, 0, 0), spokes=5, bore=.022)
    lathe("steel", [(.016, 0), (0, .12)], (x, 0, 1.92), sides=6)


def saddle(x, t):
    """A saddle on a trestle and, above it, what protects the horse's head."""
    for s in (-1, 1):
        rod("oak", (x + s * .24, -.14, 0), (x + s * .2, 0, .52), .022, 8)
        rod("oak", (x + s * .24, .14, 0), (x + s * .2, 0, .52), .022, 8)
    rod("oak_dark", (x - .3, 0, .52), (x + .3, 0, .52), .05, 12)
    seat = [(-.26, .55), (.26, .55), (.30, .68 + .03 * t), (.22, .70 + .03 * t), (.14, .63), (-.10, .62), (-.20, .72), (-.27, .70)]
    plate("leather", seat, .2, (x, 0, 0), FRONT, edge=.025)
    plate("brick_fire" if t > 1 else "rope", [(-.2, .55), (.2, .55), (.24 if t > 1 else .2, .3), (0, .24 if t == 3 else .3), (-.24 if t > 1 else -.2, .3)], .012, (x, -.11, 0), FRONT, edge=.003)
    rod("leather", (x, -.125, .55), (x, -.125, .24), .008, 6)
    ring("iron_forged", x, -.125, .2, .045, .008)
    if t > 1:
        for u in (-.2, -.1, 0, .1, .2):
            rivet((x + u, -.12, .52), towards((0, -1, 0)), .012)
    if t == 3:
        sweep("bronze", [(x + p, -.105, q) for p, q in seat], .01, closed=True)
        gear("bronze", 18, .0055, .016, (x, -.125, .43), FRONT, spokes=6, bore=.006)
    # chanfron: the plate for the horse's forehead
    metal = {1: "leather", 2: "iron_forged", 3: "steel"}[t]
    face = [(-.09, 1.28), (.09, 1.28), (.115, 1.16), (.055, .92), (.04, .84), (-.04, .84), (-.055, .92), (-.115, 1.16)]
    plate(metal, face, .03, (x, 0, 0), FRONT, edge=.01)
    for s in (-1, 1):
        rod("iron_forged", (x + s * .055, -.02, 1.19), (x + s * .075, -.02, 1.19), .022, 14)
    if t > 1:
        sweep("iron_forged" if t == 2 else "bronze", [(x + p, -.018, q) for p, q in face], .008, closed=True)
    if t == 3:
        lathe("steel", [(.024, 0), (0, .16)], (x, -.02, 1.22), towards((0, -.6, .8)), sides=8)
        gear("bronze", 16, .005, .014, (x, -.025, 1.04), FRONT, spokes=4, bore=.008)


def make():
    stand(((flasks, -.95), (trap, -.4), (focus, .15), (saddle, .8)), 2.5, 2.25)
