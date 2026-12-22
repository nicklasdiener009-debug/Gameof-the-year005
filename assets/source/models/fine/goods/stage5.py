"""The goods of stage 5, laid out ten to a row in the order of the data file."""
import math

from kit import *
import kit
from goods.shapes import *
from goods.stage3 import L, STEP, ROW, barrel, heart, wire, hopper, stone_bed
from goods.stage4 import mirror, pipes

pi = math.pi


def T(c):
    return tint(c)


def lens(x, y, material="tint_bfe0e8"):
    rod(material, (x, y, .17), (x, y + .02, .17), .11, 40)
    sweep("brass", [(x + .115 * math.cos(i * pi / 16), y + .01, .17 + .115 * math.sin(i * pi / 16)) for i in range(32)], .014, closed=True)
    box("oak_dark", (.16, .1, .06), (x, y, .03), edge=.008)


def jewel(x, y, colour, n=3):
    for i in range(n):
        u, v = x + .1 * math.cos(i * 2.4) * (i > 0), y + .08 * math.sin(i * 2.4) * (i > 0)
        lathe(tint(colour), [(0, -.05), (.06, 0), (.04, .035), (0, .04)], (u, v, .06), sides=8)


def astrolabe(x, y):
    dial(x, y, "brass", "a8863a", 24)
    for r in (.07, .1):
        sweep("brass", [(x + .03 + r * math.cos(i * pi / 16), y - .016, .2 + r * math.sin(i * pi / 16)) for i in range(32)], .007, closed=True)


def tube_(x, y, material="brass"):
    rod(material, (x - .19, y - .02, .09), (x + .16, y + .02, .21), .045, 20)
    for k in (-1, 1):
        rod("oak", (x, y, .15), (x + k * .09, y + .03, 0), .014, 8)
    lathe("oak_dark", [(.05, 0), (.052, .04), (0, .045)], (x + .16, y + .02, .21), towards((1, .1, .34)), sides=20)


def cam(x, y, n=4):
    rod("steel", (x, y, 0), (x, y, .34), .02, 10)
    for i in range(n):
        gear("brass" if i % 2 else "bronze", 8 + 3 * i, (.3 - .04 * i) / (8 + 3 * i), .035, (x, y, .05 + .065 * i), turned(0, 0, 0), spokes=0, bore=.02)


def face(x, y):
    lathe(tint("e0b088"), [(0, 0), (.08, .02), (.11, .12), (.09, .2), (0, .23)], (x, y, .03), sides=24)
    for s in (-1, 1):
        lathe(tint("202830"), [(0, -.014), (.016, 0), (0, .014)], (x + s * .04, y - .1, .17), sides=10)
    box("oak_dark", (.14, .12, .03), (x, y, .015), edge=.005)


def cock(x, y):
    figure_body = "brass"
    lathe(figure_body, [(0, -.1), (.07, -.06), (.09, 0), (.06, .06), (0, .09)], (x, y, .2), turned(0, 1.2, 0), sides=14)
    lathe(figure_body, [(0, 0), (.035, .06), (.02, .12), (0, .13)], (x + .07, y, .22), sides=12)
    plate(tint("a02028"), [(-.02, 0), (.04, 0), (.02, .06)], .012, (x + .06, y, .34), X90, edge=.001)
    for k in range(4):
        sweep("copper_old", [(x - .08, y, .2), (x - .16 - .01 * k, y, .3 - .02 * k), (x - .2, y, .22 - .05 * k)], .012)
    rod("iron_forged", (x, y, 0), (x, y, .12), .012, 8)
    box("oak_dark", (.14, .12, .03), (x, y, .015), edge=.005)


def table(x, y):
    box("lime", (.36, .24, .02), (x, y, .2), edge=.004)
    for s in (-1, 1):
        for t in (-1, 1):
            rod("oak_dark", (x + s * .14, y + t * .08, 0), (x + s * .14, y + t * .08, .2), .018, 8)
    for i in range(3):
        lathe("brass", [(0, 0), (.04, 0), (.05, .02), (0, .02)], (x - .11 + .11 * i, y, .21), sides=16)


def vault(x, y, colour="2a3470"):
    for k in (-1, 1):
        sweep("stone_cut", [(x + k * .17 * math.cos(i * pi / 20), y, .04 + .3 * math.sin(i * pi / 20)) for i in range(11)], .022)
    plate(tint(colour), [(.16 * math.cos(i * pi / 12), .28 * math.sin(i * pi / 12)) for i in range(13)], .01, (x, y + .04, .04), X90, edge=.001)
    for i in range(9):
        lathe("brass", [(0, -.012), (.013, 0), (0, .012)], (x + .1 * math.cos(i * 2.4) * (i % 3) / 2, y + .02, .12 + .1 * math.sin(i * 2.4) * (i % 4) / 3), sides=6)


def robe(x, y):
    lathe(tint("5a2470"), [(.14, 0), (.07, .26), (.085, .32), (.03, .36), (0, .36)], (x, y, 0), sides=16)
    for z in (.02, .22):
        tube(tint("c99a3a"), (x, y, z), (x, y, z + .02), .15 - z * .3, .1 - z * .2, 24, .001)


def body(x, y):
    lathe("iron_cast", [(0, 0), (.1, 0), (.09, .1), (.13, .26), (.08, .32), (0, .32)], (x, y, 0), sides=10)
    lathe("iron_forged", [(0, -.05), (.05, 0), (0, .05)], (x, y, .37), sides=10)
    lathe("melt4", [(0, -.03), (.03, 0), (0, .03)], (x, y - .12, .23), sides=10)


def keystone(x, y):
    plate("stone_cut", [(-.1, 0), (.1, 0), (.17, .34), (-.17, .34)], .14, (x, y, 0), X90, edge=.012)
    gear("bronze", 20, .01, .02, (x, y - .08, .2), X90, spokes=6, bore=.014)


def winding(x, y):
    rod("brass", (x - .14, y, .03), (x + .1, y, .03), .022, 10)
    sweep("brass", [(x + .16 + .065 * math.cos(i * pi / 10), y + .065 * math.sin(i * pi / 10), .03) for i in range(20)], .018, closed=True)
    box("brass", (.05, .09, .03), (x - .12, y - .04, .03), edge=.005)


def touchstone(x, y):
    box(tint("121214"), (.24, .16, .08), (x, y, .04), turned(0, 0, .3), edge=.025)
    box(tint("e8b83a"), (.14, .012, .004), (x, y, .082), turned(0, 0, .5), edge=0)


GOODS = [
    ("rough garnet", L(heap, "6a1420", .085, 21, 6, 8)), ("amber", L(heap, "d88a18", .08, 22, 5, 10)),
    ("sky iron", L(heap, "3a4254", .11, 23, 5, 5)), ("rock salt", L(heap, "e4ccc4", .08, 24, 4)),
    ("damask steel", L(bars, T("6a707c"))), ("king's water", L(bottle, "d89a20", 1)), ("fine gold", L(bars, T("ffd24a"))),
    ("electrum", L(bars, T("dcd08a"))), ("optical glass", L(pane, "9ed0da", False, False)), ("ground lens", lens),
    ("glass dust", L(heap, "cfe4e8", .04, 25, 8, 28)), ("jewel bearing", L(jewel, "b01830")),
    ("damask pinion", L(gears, "steel", 1, 8, .1)), ("star chart", L(sheets, "26365c", "26365c")), ("astrolabe", astrolabe),
    ("orbit ring", L(sphere, T("26365c"), .05, 1)), ("planet sphere", L(sphere, T("7a6a4a"), .11)),
    ("planet arm", L(tool, "brass")), ("moon dial", L(dial, "steel", "1c2648", 4)), ("calendar wheel", L(gears, "brass", 1, 36, .18)),
    ("chime drum", L(cylinder, "brass", .1, .3, 1, "iron_forged")), ("automaton joint", L(works, 2, "iron_forged")),
    ("automaton figure", L(figure, "copper_old", "brass")), ("master regulator", L(clock, "oak_dark", "ffffff", True)),
    ("garnet stone", L(jewel, "7a1828", 1)), ("garnet grit", L(heap, "7a1828", .035, 26, 6, 30)),
    ("polishing paste", L(crock, "8a5a50")), ("amber oil", L(bottle, "c07c10", 2)), ("star varnish", L(crock, "2a3470")),
    ("sky steel", L(bars, T("8fa0c0"))), ("sky wire", L(coil, T("8fa0c0"), .009, 8)), ("lodestone needle", L(dial, "brass", "d8d0b4", 4, .13)),
    ("mirror glass", L(mirror, T("dfe8f0"))), ("polished lens", L(lens, "tint_e8f6fa")), ("star tube", tube_),
    ("star compass", L(dial, "brass", "1c2648", 8, .14)), ("observatory frame", L(sphere, T("10142a"), .05, 3)),
    ("sun lamp", L(sphere, "melt4", .09, 0, "brass")), ("sun sphere", L(sphere, T("f0b020"), .12, 1)),
    ("moon sphere", L(sphere, T("c8ccd2"), .11, 1)), ("swift star", L(sphere, T("e8e8ff"), .05, 2)),
    ("evening star", L(sphere, T("f0e0a0"), .07, 1)), ("red star", L(sphere, T("b02818"), .08, 1)),
    ("great star", L(sphere, T("d8a860"), .13, 1)), ("slow star", L(sphere, T("5a5a48"), .1, 2)),
    ("engraved ring", L(sphere, T("caa040"), .02, 1)), ("epicycle gear", L(gears, "brass", 3, 20, .14)),
    ("deferent arm", L(cylinder, "brass", .022, .4, 2, "bronze")), ("inner heavens", L(sphere, T("26365c"), .06, 2)),
    ("outer heavens", L(sphere, T("10142a"), .08, 3)), ("eclipse work", L(sphere, T("101010"), .1, 2, "brass")),
    ("leap cam", L(cam, 2)), ("month ring", L(dial, "brass", "c9a24a", 12, .16)), ("feast table", table),
    ("zodiac tile", L(dial, "stone_cut", "26365c", 12, .14)), ("starry vault", vault), ("cam stack", L(cam, 4)),
    ("wax face", face), ("silk robe", robe), ("voice pipe", L(pipes, "copper_old", 2)), ("crowing cock", cock),
    ("balance rod", L(cylinder, "steel", .014, .42, 1, "brass")), ("even force drive", L(works, 3, "steel")),
    ("clock cabinet", L(clock, "oak", "d8d0b4", True)), ("planetary train", L(works, 4, "brass")),
    ("zodiac dial", L(dial, "brass", "26365c", 12, .2)), ("automaton procession", L(pipes, "brass", 4)),
    ("heavens movement", L(sphere, T("26365c"), .1, 3, "brass")), ("star heart", L(heart, T("8fa0c0"))),
    ("portal keystone", keystone), ("guard body", body), ("homing core", L(sphere, "melt4", .06, 2, "iron_forged")),
    ("hollow heart", L(heart, "iron_cast")), ("star grinder", L(stone_bed)), ("jewelled drive", L(works, 3, "bronze")),
    ("winding key", winding), ("touchstone", touchstone), ("barrel of king's water", L(barrel, "d89a20")),
    ("barrel of amber oil", L(barrel, "c07c10")),
]

ACROSS = 10


def place(i):
    rows = (len(GOODS) + ACROSS - 1) // ACROSS
    return ((i % ACROSS - (ACROSS - 1) / 2) * STEP, ((rows - 1) / 2 - i // ACROSS) * ROW)


def make():
    for i, (_, build) in enumerate(GOODS):
        build(*place(i))


from goods.distinct import SWAP
GOODS = [(name, SWAP.get(name, build)) for name, build in GOODS]
