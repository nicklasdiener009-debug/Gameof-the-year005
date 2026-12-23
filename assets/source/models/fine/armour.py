"""Weapons, armour and work clothes as single things, for the pictures in the menus. Seen from the front (-y).

GOODS: name: (what builds it, turn in the picture in degrees, seen from the front).
"""
import math
from functools import partial

from mathutils import Matrix, Vector

import kit
from arms import tiers, tiers2, tiers3
from arms.body import FRONT, haft
from kit import *

pi = math.pi
LINEN, WOOL, DYE = "tint_8a7450", "tint_3f3020", "tint_5a1a16"


def flat(deep):
    """A body is not as deep as it is wide."""
    return Matrix.Scale(deep, 4, (0, 1, 0))


def between(profile, z):
    for (r0, z0), (r1, z1) in zip(profile, profile[1:]):
        if z0 <= z <= z1:
            return r0 + (r1 - r0) * (z - z0) / max(z1 - z0, 1e-6)
    return profile[-1][0]


def smooth(profile, steps=40):
    """The same line through its points, without corners."""
    low, high = profile[0][1], profile[-1][1]
    out = []
    for i in range(steps + 1):
        z = low + (high - low) * i / steps
        near = [between(profile, min(max(z + (high - low) * d, low), high)) for d in (-.07, -.035, 0, .035, .07)]
        out.append((sum(near) / 5, z))
    if profile[-1][0] == 0:
        out.append((0, high + .001))
    return out


def cloth(profile, colour, quilt=0, mail=False, deep=.62, seams=0):
    """A sewn or linked thing round an axis; quilt is how far apart its rows of stitches lie."""
    line = smooth(profile, 90 if quilt or mail else 40)
    if quilt:
        line = [(r + .006 * abs(math.sin(pi * z / quilt)), z) for r, z in line]
    if mail:
        line = [(r + .0035 * abs(math.sin(pi * z / .013)), z) for r, z in line]
    with placed((0, 0, 0), flat(deep)):
        lathe("steel" if mail else colour, line, sides=56)
        for i in range(seams):
            a = 2 * pi * i / seams
            sweep(colour, [((r + .003) * math.cos(a), (r + .003) * math.sin(a), z) for r, z in line[::4]], .0035)
    return line


def ring(surface, radius, z, wire, deep=.62):
    with placed((0, 0, 0), flat(deep)):
        sweep(surface, [(radius * math.cos(a), radius * math.sin(a), z) for a in (i * pi / 24 for i in range(48))], wire, closed=True)


TORSO = [(.200, 0), (.186, .10), (.165, .22), (.196, .38), (.205, .44), (.175, .52), (.085, .57), (.080, .60)]
DOME = [(.112, 0), (.116, .05), (.110, .10), (.088, .15), (.050, .182), (.0, .192)]
LEG = [(.050, 0), (.058, .10), (.068, .18), (.060, .26), (.078, .36), (.094, .50)]


def arms_of(colour, quilt=0, mail=False, long=.30, wide=.058):
    for side in (-1, 1):
        way = Vector((side * .40, -.06, -1)).normalized()
        line = [(wide * .72, 0), (wide * .84, long * .4), (wide, long * .9), (wide * .8, long), (0, long + .012)]
        line = smooth(line[:-1], 60) + [line[-1]]
        if quilt:
            line = [(r + .005 * abs(math.sin(pi * z / quilt)), z) for r, z in line]
        if mail:
            line = [(r + .003 * abs(math.sin(pi * z / .013)), z) for r, z in line]
        foot = Vector((side * .165, 0, .49)) + way * long
        lathe("steel" if mail else colour, line, foot, towards(-way), sides=36)


def cap(kind):
    if kind == "work":
        cloth([(.108, 0), (.128, .03), (.134, .07), (.11, .115), (.05, .135), (0, .138)], WOOL, deep=.9)
        ring(WOOL, .110, .006, .013, .9)
        plate(DYE, [(-.012, 0), (.012, 0), (.03, .10), (0, .16), (-.03, .10)], .004, (.085, -.09, .03), turned(1.35, 0, -.5), edge=.001)
        return
    if kind == "padded":
        cloth(DOME, LINEN, quilt=.034, deep=.95, seams=14)
        ring(LINEN, .118, .004, .010, .95)
        for side in (-1, 1):
            plate(LINEN, [(-.035, 0), (.035, 0), (.028, -.09), (0, -.12), (-.028, -.09)], .016, (side * .108, -.01, .012), turned(pi / 2, 0, side * pi / 2), edge=.006)
            sweep("rope", [(side * .108, -.012, -.10), (side * .09, -.03, -.15), (side * .095, -.02, -.20)], .003)
        return
    if kind == "riveted":
        cloth([(.165, -.17), (.150, -.13), (.112, -.05), (.112, 0)] + DOME[1:], LINEN, mail=True, deep=.92)
        # The face shows in a hood of rings.
        face = [(.062 * math.cos(a), .078 * math.sin(a)) for a in (i * pi / 16 for i in range(32))]
        plate("tint_17130f", face, .02, (0, -.098, .035), FRONT, edge=.002)
        sweep("bronze", [(x, -.110, .035 + z) for x, z in face], .005, closed=True)
        return
    cloth(DOME, "steel", deep=1.05)
    lathe("steel", [(.100, -.13), (.112, -.10), (.114, 0), (.112, .02)], sides=56)
    # The face plate comes forward to an edge.
    for side in (-1, 1):
        plate("steel", [(0, -.13), (side * .098, -.10), (side * .110, .02), (0, .035)] if side > 0 else [(0, .035), (-.110, .02), (-.098, -.10), (0, -.13)],
              .008, (0, -.128, 0), turned(0, 0, side * .55) @ FRONT, edge=.002)
        box("tint_0d0b09", (.062, .012, .011), (side * .046, -.121, .002), turned(0, 0, side * .55), edge=.001)
        for i in range(3):
            for k in range(2):
                rod("tint_0d0b09", (side * (.034 + .02 * k), -.140 + .02 * k, -.045 - .02 * i), (side * (.034 + .02 * k), -.112 + .02 * k, -.045 - .02 * i), .0045, 10)
        gear("bronze", 14, .0034, .012, (side * .118, -.02, .012), turned(0, pi / 2, 0), spokes=0, bore=.004)
    sweep("bronze", [(0, -.120 * math.cos(a), .035 + .160 * math.sin(a)) for a in (i * pi / 20 for i in range(1, 20))], .006)
    ring("bronze", .118, .030, .005, 1.05)


def body(kind):
    if kind == "work":
        cloth(TORSO, WOOL)
        arms_of(WOOL)
        ring("leather", .176, .205, .014)
        box("bronze", (.045, .012, .04), (0, -.122, .205), edge=.004)
        plate(LINEN, [(-.055, 0), (.055, 0), (0, -.12)], .006, (0, -.082, .592), turned(.32, 0, 0) @ FRONT, edge=.002)
        return
    if kind == "padded":
        cloth(TORSO, LINEN, quilt=.075, seams=22)
        arms_of(LINEN, quilt=.042)
        ring("leather", .176, .205, .010)
        for i in range(6):
            rod("bronze", (0, -.112 - .012 * (i in (3, 4, 5)), .12 + i * .07), (0, -.142, .12 + i * .07), .010, 14)
        return
    if kind == "riveted":
        cloth(TORSO, LINEN, mail=True)
        arms_of(LINEN, mail=True)
        ring("leather", .180, .205, .013)
        box("bronze", (.045, .012, .04), (0, -.126, .205), edge=.004)
        ring("bronze", .205, .004, .006)
        ring("leather", .086, .598, .009)
        return
    cloth([(.178, .10), (.165, .20), (.198, .36), (.200, .44), (.165, .52), (.088, .56)], "steel", deep=.72)
    cloth([(.100, .555), (.080, .60), (.088, .635)], "steel", deep=.85)
    ring("bronze", .090, .635, .006, .85)
    for i in range(3):          # hoops over the hips
        cloth([(.215 - .012 * i, .02 + .035 * i), (.200 - .012 * i, .075 + .035 * i)], "steel", deep=.72)
        ring("bronze", .216 - .012 * i, .02 + .035 * i, .004, .72)
    sweep("steel", [(0, -r * .72 - .002, z) for r, z in smooth([(.166, .20), (.198, .36), (.200, .44), (.170, .515)], 16)], .007)
    for side in (-1, 1):
        for i in range(3):
            lathe("steel", [(0, .062 - .008 * i), (.048, .048 - .006 * i), (.082 - .006 * i, 0), (.078 - .006 * i, -.004)],
                  (side * (.180 + .030 * i), -.005, .500 - .045 * i), turned(0, side * (.75 + .16 * i), 0), sides=36)
        gear("bronze", 18, .0042, .012, (side * .098, -.135, .455), FRONT, spokes=5, bore=.006)


def limbs(kind):
    for side in (-1, 1):
        with placed((side * .098, 0, 0)):
            if kind == "work":
                cloth(LEG, WOOL, deep=1)
                lathe("leather", [(.050, -.03), (.062, .0), (.060, .13), (.066, .14)], sides=30)
                box("leather", (.078, .16, .035), (0, -.035, -.035), edge=.014)
            elif kind == "padded":
                cloth(LEG, LINEN, quilt=.045, deep=1, seams=12)
                box("leather", (.078, .16, .035), (0, -.035, -.012), edge=.014)
                sweep("leather", [(.069 * math.cos(a), .069 * math.sin(a), .245) for a in (i * pi / 16 for i in range(32))], .006, closed=True)
            elif kind == "riveted":
                cloth(LEG, LINEN, mail=True, deep=1)
                lathe("steel", [(0, .03), (.034, .022), (.052, 0)], (0, -.055, .245), towards((0, -1, .1)), sides=28)
                sweep("leather", [(.072 * math.cos(a), .072 * math.sin(a), .245) for a in (i * pi / 16 for i in range(32))], .006, closed=True)
                box("leather", (.078, .16, .035), (0, -.035, -.012), edge=.014)
            else:
                cloth([(.056, 0), (.066, .10), (.074, .17), (.066, .215)], "steel", deep=1)
                cloth([(.074, .285), (.086, .38), (.100, .50)], "steel", deep=1)
                lathe("leather", [(.058, .20), (.060, .30)], sides=30)
                lathe("steel", [(0, .042), (.040, .032), (.066, .004), (.064, 0)], (0, -.046, .25), towards((0, -1, .08)), sides=32)
                gear("bronze", 16, .0040, .010, (0, -.092, .253), towards((0, -1, .08)), spokes=0, bore=.004)
                for z, r in ((.004, .060), (.496, .101)):
                    ring("bronze", r, z, .005, 1)
                sweep("steel", [(0, -r - .002, z) for r, z in smooth([(.066, .10), (.074, .17)], 8)], .006)
                for i in range(4):
                    box("steel", (.080 - .008 * i, .055, .030 - .004 * i), (0, -.015 - .038 * i, .004 - .008 * i), edge=.008)


def staff(kind):
    haft(0, 0, 1.15, .020)
    top = Vector((0, 0, 1.30))
    if kind == "gale":          # a slow whirl of bronze round a pale stone
        lathe("tint_a9d3dd", [(0, -.06), (.042, -.04), (.06, 0), (.042, .04), (0, .06)], top, sides=32)
        for turn in range(3):
            way = [(math.cos(a + turn * 2 * pi / 3) * r, math.sin(a + turn * 2 * pi / 3) * r, 1.14 + .30 * u)
                   for u in (i / 24 for i in range(25)) for a, r in [(u * 3.6, .022 + .088 * math.sin(pi * min(u * 1.05, 1)))]]
            sweep("bronze", way, .008)
    elif kind == "frost":       # a crown of ice in steel
        for i in range(7):
            a, long, lean = i * 2.4, .20 - .016 * i, .10 + .085 * i
            way = Vector((math.cos(a) * lean, math.sin(a) * lean, 1))
            lathe("tint_bfe4f2", [(0, 0), (.026, .03), (.021, long * .7), (0, long)], (math.cos(a) * .018, math.sin(a) * .018, 1.18), towards(way), sides=6)
        lathe("steel", [(.022, 1.10), (.036, 1.14), (.056, 1.20), (.050, 1.205), (.03, 1.17)], sides=8)
    else:                       # a coal in an iron cage
        lathe("hot", [(0, -.052), (.036, -.036), (.05, 0), (.036, .036), (0, .052)], top, sides=20)
        for i in range(6):
            a = i * pi / 3
            sweep("iron_forged", [(math.cos(a) * r, math.sin(a) * r, 1.14 + z) for r, z in ((.02, 0), (.066, .06), (.082, .15), (.060, .24), (.008, .32))], .008)
        ring("bronze", .083, 1.29, .006, 1)
        lathe("iron_forged", [(0, 1.44), (.02, 1.455), (0, 1.52)], sides=8)
    ring("bronze", .026, 1.10, .008, 1)


def arrow():
    for i in range(5):
        with placed((.036 * (i - 2), .012 * (i % 2), .02 * abs(i - 2)), turned(0, .05 * (i - 2), 0)):
            rod("oak", (0, 0, .02), (0, 0, .70), .0065, 10)
            plate("steel", [(-.016, .69), (0, .70), (.016, .69), (0, .775)], .006, (0, 0, 0), FRONT, edge=.001)
            for a in (.4, 2.5, 4.6):
                plate("tint_d9cdb4" if i % 2 else DYE, [(.006, .04), (.034, .05), (.034, .12), (.006, .17)], .003, (0, 0, 0), turned(0, 0, a) @ FRONT, edge=0)
    for z in (.30, .33):
        ring("leather", .092, z, .008, .28)


def two_fists():
    for side in (-1, 1):
        with placed((side * .085, 0, 0), turned(0, side * .12, 0)):
            tiers.gauntlet(0, 1)


GEAR = {"longsword": (partial(tiers.longsword, 0), 42), "axe": (partial(tiers.axe, 0), 38), "mace": (partial(tiers.mace, 0), 38),
        "dagger": (partial(tiers.dagger, 0), 42), "bow": (partial(tiers3.bow, 0), -32), "shield": (partial(tiers2.shield, 0), 0)}
MAKES = ("work", "padded", "riveted", "plate")
NAMES = {"head": (cap, "work_cap", "padded_cap", "riveted_coif", "plate_helm"), "body": (body, "work_coat", "padded_jack", "riveted_shirt", "plate_breast"),
         "limbs": (limbs, "work_hose", "padded_hose", "riveted_hose", "plate_legs")}

GOODS = {"arrow": (arrow, 40, True), "arms.fists": (two_fists, 0, True)}
for name, (build, turn) in GEAR.items():
    GOODS[f"arms.{name}"] = (partial(build, 1), turn, True)
    GOODS[f"fine_{name}"] = (partial(build, 3), turn, True)
for name in ("gale", "frost", "ember"):
    GOODS[f"arms.{name}"] = (partial(staff, name), 38, True)
for build, *names in NAMES.values():
    for make_, name in zip(MAKES, names):
        GOODS[f"arms.{name}" if make_ == "work" else name] = (partial(build, make_), 0, True)
