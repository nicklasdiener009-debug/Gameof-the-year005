"""The clocks, spheres, dials and bars of stages 4 and 5, each with its own outline."""
import math

from kit import *
import kit
from goods.shapes import tint, bars, bell

pi = math.pi


def ring(material, x, y, z, r, wire, lie=False, n=32):
    sweep(material, [(x + r * math.cos(i * 2 * pi / n), y + (r * math.sin(i * 2 * pi / n) if lie else 0),
                      z + (0 if lie else r * math.sin(i * 2 * pi / n))) for i in range(n)], wire, closed=True)


def hands(x, y, z, long):
    rod("iron_forged", (x, y, z), (x + long * .7, y, z + long * .45), .006, 6)
    rod("iron_forged", (x, y, z), (x - long * .12, y, z + long), .005, 6)


def face(x, y, z, r, colour="d8d0b4", rim="bronze"):
    rod(tint(colour), (x, y, z), (x, y + .02, z), r, 32)
    ring(rim, x, y - .004, z, r, .009)
    hands(x, y - .012, z, r * .7)


# clocks
def mechanical_clock(x, y):
    plate("oak_dark", [(-.11, 0), (.11, 0), (.11, .2), (.06, .28), (0, .3), (-.06, .28), (-.11, .2)], .11, (x, y, 0), X90, edge=.008)
    face(x, y - .065, .15, .07)


def carillon(x, y):
    for s in (-1, 1):
        box("oak_dark", (.03, .05, .36), (x + s * .2, y, .18), edge=.005)
    box("oak", (.46, .07, .035), (x, y, .37), edge=.006)
    for i in range(5):
        k = 1 - i * .12
        lathe("bronze", [(.04 * k, 0), (.032 * k, .03), (.02 * k, .07 * k), (0, .075 * k)], (x - .15 + i * .075, y, .35 - .09 * k), sides=14)
    face(x, y - .02, .11, .075)
    rod("oak_dark", (x - .2, y, .11), (x + .2, y, .11), .012, 8)


def tower_clock(x, y):
    box("stone_cut", (.16, .16, .26), (x, y, .13), edge=.008)
    face(x, y - .09, .17, .06, rim="brass")
    for s in (-1, 1):
        for t in (-1, 1):
            box("stone_cut", (.028, .028, .13), (x + s * .065, y + t * .065, .325), edge=.003)
    bell(x, y, "bronze", False, .0001)
    lathe("bronze", [(.052, .28), (.035, .32), (.022, .37), (0, .375)], (x, y, 0), sides=14)
    lathe("copper_old", [(.13, .39), (0, .54)], (x, y, 0), sides=4)


def alarm_works(x, y):
    face(x, y, .17, .11, "ffffff", "iron_forged")
    for s in (-1, 1):
        lathe("brass", [(.065, 0), (.05, .035), (0, .06)], (x + s * .09, y, .27), turned(0, s * .5, 0), sides=18)
        rod("iron_forged", (x + s * .06, y, .07), (x + s * .1, y, 0), .014, 8)
    lathe("iron_forged", [(0, -.022), (.022, 0), (0, .022)], (x, y, .35), sides=10)


def regulator(x, y):
    box("oak_dark", (.09, .07, .3), (x, y, .17), edge=.006)
    box("oak_dark", (.17, .09, .16), (x, y, .4), edge=.01)
    box("oak", (.16, .1, .03), (x, y, .015), edge=.006)
    face(x, y - .055, .4, .065, "ffffff", "brass")
    rod("steel", (x, y - .045, .31), (x + .02, y - .045, .1), .005, 6)
    rod("brass", (x + .02, y - .045, .1), (x + .02, y - .035, .1), .035, 20)
    lathe("brass", [(0, -.02), (.02, 0), (.006, .05), (0, .09)], (x, y, .5), sides=8)


def clock_cabinet(x, y):
    box("oak", (.38, .14, .24), (x, y, .12), edge=.01)
    for s in (-1, 1):
        box("oak_dark", (.11, .012, .18), (x + s * .115, y - .075, .12), edge=.003)
        rivet((x + s * .075, y - .09, .12), towards((0, -1, 0)), .012)
        lathe("brass", [(.025, 0), (.015, .05), (.022, .07), (0, .085)], (x + s * .15, y, .24), sides=10)
    face(x, y - .085, .13, .055)
    plate("oak_dark", [(-.1, 0), (.1, 0), (.05, .07), (0, .11), (-.05, .07)], .1, (x, y, .24), X90, edge=.005)


# spheres
def ball(material, x, y, z, r):
    lathe(material, [(0, -r)] + [(r * math.sin(a), -r * math.cos(a)) for a in (i * pi / 10 for i in range(1, 10))] + [(0, r)], (x, y, z), sides=24)


def foot(x, y, high, material="oak_dark"):
    lathe(material, [(0, 0), (.09, 0), (.018, .045), (.018, high), (0, high)], (x, y, 0), sides=14)


def rays(material, x, y, z, r0, r1, n, wide=.016):
    for i in range(n):
        a = i * 2 * pi / n
        lathe(material, [(wide, 0), (0, r1 - r0)], (x + r0 * math.cos(a), y, z + r0 * math.sin(a)), towards((math.cos(a), 0, math.sin(a))), sides=4)


def sun_sphere(x, y):
    foot(x, y, .08, "brass")
    ball(tint("f0b020"), x, y, .2, .085)
    rays(tint("f0b020"), x, y, .2, .09, .18, 12, .022)


def moon_sphere(x, y):
    foot(x, y, .08)
    out = [(.14 * math.cos(a), .14 * math.sin(a)) for a in (pi * .35 + i * pi * 1.3 / 16 for i in range(17))]
    back = [(.06 + .1 * math.cos(a), .1 * math.sin(a)) for a in (pi * 1.55 - i * pi * 1.1 / 16 for i in range(17))]
    plate(tint("dfe4ee"), out + back, .05, (x, y, .22), X90, edge=.008)


def swift_star(x, y):
    foot(x, y, .16, "brass")
    ball(tint("e8e8ff"), x, y, .2, .045)
    for s in (-1, 1):
        for k in range(3):
            plate(tint("c8d8ff"), [(0, 0), (s * (.15 - .03 * k), .02), (s * (.11 - .03 * k), .045)], .008, (x + s * .035, y, .2 - .035 * k), X90, edge=.001)


def evening_star(x, y):
    foot(x, y, .08)
    pts = [((.16 if i % 2 == 0 else .055) * math.sin(i * pi / 5), (.16 if i % 2 == 0 else .055) * math.cos(i * pi / 5)) for i in range(10)]
    plate(tint("f0e0a0"), pts, .045, (x, y, .23), X90, edge=.008)


def red_star(x, y):
    foot(x, y, .07)
    ball(tint("b02818"), x, y, .17, .085)
    for s in (-1, 1):
        sweep("iron_forged", [(x + s * .05, y, .24), (x + s * .11, y, .29), (x + s * .1, y, .36)], .016)
    ring("iron_forged", x, y, .17, .09, .012, True)


def great_star(x, y):
    foot(x, y, .05, "brass")
    ball(tint("d8a860"), x, y, .2, .14)
    for k in (-.05, .03):
        ring(tint("8a5a30"), x, y, .2 + k, math.sqrt(.14 ** 2 - k * k), .011, True)
    for i in range(4):
        a = i * pi / 2 + .4
        ball("brass", x + .2 * math.cos(a), y + .2 * math.sin(a) * .6, .2 + .08 * math.sin(a), .022)


def slow_star(x, y):
    foot(x, y, .09)
    ball(tint("6a6a50"), x, y, .18, .08)
    for r, w in ((.13, .016), (.165, .01)):
        sweep("brass", [(x + r * math.cos(i * pi / 16), y + r * math.sin(i * pi / 16) * .85, .18 + r * math.sin(i * pi / 16) * .42) for i in range(32)], w, closed=True)


def engraved_ring(x, y):
    tube("brass", (x, y - .025, .17), (x, y + .025, .17), .17, .13, 48, .006)
    for i in range(16):
        a = i * pi / 8
        rivet((x + .15 * math.cos(a), y - .03, .17 + .15 * math.sin(a)), towards((0, -1, 0)), .012)


def orbit_ring(x, y):
    foot(x, y, .04, "brass")
    ring("brass", x, y, .2, .16, .014)
    ball(tint("26365c"), x + .11, y, .31, .04)


# dials
def clock_dial(x, y):
    face(x, y, .19, .16, "f4f0e0", "iron_forged")
    for i in range(12):
        a = i * pi / 6
        rod("iron_forged", (x + .11 * math.cos(a), y - .006, .19 + .11 * math.sin(a)), (x + .14 * math.cos(a), y - .006, .19 + .14 * math.sin(a)), .01 if i % 3 == 0 else .005, 6)


def moon_dial(x, y):
    plate(tint("1c2648"), [(.17 * math.cos(i * pi / 16), .17 * math.sin(i * pi / 16)) for i in range(17)], .03, (x, y, .04), X90, edge=.005)
    for s in (-1, 1):
        rod(tint("e8e4d0"), (x + s * .07, y - .02, .11), (x + s * .07, y - .03, .11), .045, 24)
    rod(tint("1c2648"), (x - .045, y - .031, .12), (x - .045, y - .036, .12), .04, 24)
    box("brass", (.38, .08, .04), (x, y, .02), edge=.008)


def month_ring(x, y):
    ring("brass", x, y, .2, .14, .02)
    for i in range(12):
        a = i * pi / 6
        box("brass", (.035, .03, .045), (x + .175 * math.cos(a), y, .2 + .175 * math.sin(a)), turned(0, -a + pi / 2, 0), edge=.004)
    for a in (0, pi / 2):
        rod("brass", (x - .14 * math.cos(a), y, .2 - .14 * math.sin(a)), (x + .14 * math.cos(a), y, .2 + .14 * math.sin(a)), .008, 8)


def zodiac_tile(x, y):
    box("stone_cut", (.32, .05, .32), (x, y, .17), edge=.012)
    colours = ("8e2430", "c99a3a", "2f7050", "2c4c8c")
    for i in range(12):
        a, b = i * pi / 6, (i + .85) * pi / 6
        plate(tint(colours[i % 4]), [(.05 * math.cos(a), .05 * math.sin(a)), (.13 * math.cos(a), .13 * math.sin(a)), (.13 * math.cos(b), .13 * math.sin(b)), (.05 * math.cos(b), .05 * math.sin(b))], .01, (x, y - .03, .17), X90, edge=.001)


def zodiac_dial(x, y):
    face(x, y, .23, .15, "26365c", "brass")
    for i in range(12):
        a = i * pi / 6
        ball("brass", x + .19 * math.cos(a), y, .23 + .19 * math.sin(a), .022)
    ring("brass", x, y, .23, .19, .006)
    rays("brass", x, y - .02, .23, .02, .075, 8, .01)


def compass(x, y, star):
    lathe("oak" if not star else "brass", [(0, 0), (.16, 0), (.17, .05), (.145, .05), (.14, .025), (0, .025)], (x, y, 0), sides=8 if star else 28)
    rod(tint("1c2648" if star else "d8d0b4"), (x, y, .026), (x, y, .03), .135, 28)
    if star:
        for i in range(8):
            a, r = i * pi / 4, .13 if i % 2 == 0 else .08
            plate("brass", [(.025 * math.cos(a + 1.3), .025 * math.sin(a + 1.3)), (r * math.cos(a), r * math.sin(a)), (.025 * math.cos(a - 1.3), .025 * math.sin(a - 1.3))], .008, (x, y, .04), edge=.001)
    else:
        plate(tint("a02028"), [(-.022, 0), (0, .12), (.022, 0)], .012, (x, y, .06), turned(0, 0, .5), edge=.001)
        plate("steel", [(-.022, 0), (.022, 0), (0, -.12)], .012, (x, y, .06), turned(0, 0, .5), edge=.001)


# bars
def pucks(x, y):
    for dx, dy, z in ((-.09, .03, 0), (.09, .04, 0), (0, -.08, 0), (0, 0, .07)):
        lathe("steel", [(0, 0), (.065, 0), (.085, .045), (.06, .065), (0, .06)], (x + dx, y + dy, z), sides=18)


def bell_metal(x, y):
    for dx, z, turn in ((-.09, 0, .1), (.09, 0, -.1), (0, .085, .05)):
        lathe("bronze", [(0, 0), (.1, 0), (.07, .08), (0, .085)], (x + dx, y, z), turned(0, 0, turn), sides=6)


def rolled_sheets(x, y):
    for dx, z in ((-.09, .06), (.09, .06), (0, .16)):
        tube(tint("8d9098"), (x + dx, y - .17, z), (x + dx, y + .17, z), .06, .035, 24, .002)


def bound_bars(x, y):
    bars(x, y, tint("f0c850"))
    for v in (-.1, .1):
        box("leather", (.37, .025, .2), (x, y + v, .098), edge=.004)


def coins(x, y):
    for dx, dy, n in ((-.11, 0, 7), (0, -.06, 10), (.11, .03, 5)):
        for i in range(n):
            lathe(tint("dcd08a"), [(0, 0), (.06, 0), (.06, .017), (0, .017)], (x + dx + .004 * (i % 3), y + dy, i * .02), sides=20)


def stamped_gold(x, y):
    for i in range(3):
        for j in range(2):
            u, v = x - .12 + i * .12, y - .07 + j * .15
            box(tint("ffd24a"), (.095, .13, .045), (u, v, .023), edge=.014)
            gear(tint("b88a20"), 10, .006, .006, (u, v, .05), turned(0, 0, 0), spokes=0, bore=.008)


def damask(x, y):
    for v, z in ((-.07, 0), (.07, 0), (0, .075)):
        box(tint("6a707c"), (.36, .1, .065), (x, y + v, z + .033), edge=.012)
        for k in range(3):
            sweep(tint("c8ccd4"), [(x - .17 + i * .034, y + v - .028 + k * .028 + .012 * math.sin(i * 1.7 + k), z + .067) for i in range(11)], .004)


def sky_steel(x, y):
    for i, (v, z) in enumerate(((-.09, .045), (0, .045), (.09, .045), (-.045, .125), (.045, .125))):
        rod(tint("8fa0c0"), (x - .19, y + v, z), (x + .19, y + v, z), .048, 6)
        for s in (-1, 1):
            lathe(tint("c0d0f0"), [(.048, 0), (0, .04)], (x + s * .19, y + v, z), towards((s, 0, 0)), sides=6)


def wedges(x, y):
    for dx, dy, turn in ((-.12, .02, .3), (.02, -.04, -.4), (.14, .05, .1)):
        plate("iron_forged", [(-.05, -.1), (.05, -.1), (.004, .12), (-.004, .12)], .07, (x + dx, y + dy, .036), turned(0, 0, turn), edge=.004)
        box("steel", (.11, .025, .08), (x + dx + .1 * math.sin(turn), y + dy - .1 * math.cos(turn), .04), turned(0, 0, turn), edge=.006)


SWAP = {
    "mechanical clock": mechanical_clock, "carillon": carillon, "bell tower clock": tower_clock, "alarm works": alarm_works,
    "master regulator": regulator, "clock cabinet": clock_cabinet, "clock dial": clock_dial, "moon dial": moon_dial,
    "month ring": month_ring, "zodiac tile": zodiac_tile, "zodiac dial": zodiac_dial,
    "lodestone needle": lambda x, y: compass(x, y, False), "star compass": lambda x, y: compass(x, y, True),
    "sun sphere": sun_sphere, "moon sphere": moon_sphere, "swift star": swift_star, "evening star": evening_star,
    "red star": red_star, "great star": great_star, "slow star": slow_star, "engraved ring": engraved_ring, "orbit ring": orbit_ring,
    "crucible steel": pucks, "bell metal": bell_metal, "organ metal": rolled_sheets, "gilt brass": bound_bars,
    "electrum": coins, "fine gold": stamped_gold, "damask steel": damask, "sky steel": sky_steel, "iron wedge": wedges,
}
