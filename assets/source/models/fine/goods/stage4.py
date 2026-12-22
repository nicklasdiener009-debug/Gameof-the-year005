"""The goods of stage 4, laid out ten to a row in the order of the data file."""
import math

from kit import *
import kit
from goods.shapes import *
from goods.stage3 import L, STEP, ROW, barrel, heart, wire, hopper, stone_bed

pi = math.pi


def T(c):
    return tint(c)


def grate(x, y):
    for i in range(7):
        rod("iron_cast", (x - .15 + i * .05, y - .14, .03), (x - .15 + i * .05, y + .14, .03), .014, 8)
    for v in (-.14, .14):
        box("iron_cast", (.36, .03, .05), (x, y + v, .025), edge=.005)


def mirror(x, y, material="brass"):
    rod(material, (x, y, .22), (x, y + .025, .22), .14, 40)
    rod("oak_dark", (x, y + .02, 0), (x, y + .02, .1), .02, 8)
    box("oak_dark", (.18, .1, .025), (x, y + .02, .012), edge=.004)


def needle(x, y):
    box("leather", (.3, .2, .012), (x, y, .008), edge=.004)
    for i in range(5):
        rod("steel", (x - .12 + i * .06, y - .08, .022), (x - .12 + i * .06, y + .08, .022), .006, 8)


def chain_(x, y):
    for k in range(3):
        chain("brass", (x - .18, y - .08 + .08 * k, .03), (x + .18, y - .08 + .08 * k, .03), .05, .009)


def coil_pipe(x, y):
    coil(x, y, "copper_old", .018, 7, .1)


def bait(x, y):
    crock(x, y, "5a4a2a")
    for i in range(3):
        lathe(tint("7a3b2a"), [(0, -.03), (.045, 0), (0, .03)], (x - .05 + .05 * i, y, .19), sides=8)


def pipes(x, y, material="brass", n=5):
    box("oak_dark", (.36, .1, .06), (x, y, .03), edge=.006)
    for i in range(n):
        u = x - .14 + i * .28 / (n - 1)
        lathe(material, [(.006, .06), (.022, .1), (.022, .42 - .04 * i), (0, .42 - .04 * i)], (u, y, 0), sides=12)


def organ(x, y):
    box("oak_dark", (.36, .18, .16), (x, y, .08), edge=.008)
    for i in range(9):
        high = .42 - .018 * (i - 4) ** 2
        rod("brass", (x - .16 + i * .04, y, .16), (x - .16 + i * .04, y, high), .015, 10)
    box("lime", (.26, .06, .02), (x, y - .11, .12), edge=.002)


def keys(x, y):
    box("oak", (.38, .2, .05), (x, y, .025), edge=.006)
    for i in range(10):
        box("lime", (.03, .14, .02), (x - .16 + i * .036, y - .01, .06), edge=.002)
        if i % 3:
            box("oak_dark", (.018, .08, .02), (x - .142 + i * .036, y + .02, .08), edge=.002)


def panel(x, y, material, carve="oak_dark"):
    box(material, (.32, .03, .36), (x, y, .2), edge=.006)
    for r in (.1, .055):
        sweep(carve, [(x + r * math.cos(i * pi / 16), y - .02, .2 + r * math.sin(i * pi / 16)) for i in range(32)], .012, closed=True)
    box("oak_dark", (.2, .1, .025), (x, y, .012), edge=.004)


def amalgam(x, y):
    crock(x, y, "c8b25a")


def mould(x, y):
    lathe("brick_fire", [(0, 0), (.16, 0), (.15, .06), (.1, .12), (.085, .25), (.05, .3), (.05, .27), (0, .27)], (x, y, 0), sides=16)
    for z in (.04, .14):
        tube("iron_forged", (x, y, z), (x, y, z + .02), .165 - z * .5, .08, 24, .002)


def smoke_pot(x, y):
    lathe("iron_cast", [(0, 0), (.1, 0), (.13, .1), (.08, .2), (0, .22)], (x, y, 0), sides=16)
    for i in range(3):
        lathe(tint("b8b8b4"), [(0, -.04), (.035 + .012 * i, 0), (0, .04)], (x + .03 * i, y, .27 + .06 * i), sides=10)


GOODS = [
    ("gold ore", L(heap, "a98a3a", .08, 11, 5)), ("calamine", L(heap, "b0926a", .08, 12, 6)), ("cinnabar", L(heap, "a8261e", .08, 13, 5)),
    ("marble", L(heap, "e6e4de", .1, 14, 4, 8)), ("gold bar", L(bars, T("e8b83a"))), ("gold leaf", L(sheets, "e8b83a", "e8b83a")),
    ("silver wire", L(coil, T("d5d8dc"), .008, 8)), ("crucible steel", L(bars, "steel")), ("bell metal", L(bars, "bronze")),
    ("bell mould", mould), ("bronze bell", bell), ("varnish", L(bottle, "8a4a14", 1)), ("carved oak", L(panel, "oak")),
    ("gilded panel", L(panel, T("d6a531"), "bronze")), ("organ metal", L(bars, T("8d9098"))), ("organ pipe", L(pipes, T("9ca0a8"), 2)),
    ("pipe rank", L(pipes, T("9ca0a8"), 6)), ("wind chest", L(box_of, "3a2a1a", "brass")), ("organ keyboard", keys),
    ("church organ", organ), ("clock gear", L(gears, "brass", 1)), ("pinion", L(gears, "steel", 1, 8, .09)),
    ("gear train", L(gears, "brass", 3, 16, .13)), ("mainspring", L(coil, "steel", .007, 9, .13)), ("escapement", L(gears, "brass", 2, 24, .14)),
    ("clock movement", L(works, 3)), ("enamel", L(crock, "e8e2d0")), ("clock dial", dial), ("mechanical clock", clock),
    ("carillon", L(clock, "oak_dark", "d8d0b4", False, 4)), ("blackfire cake", L(heap, "101018", .11, 15, 4, 5)),
    ("clinker", L(heap, "56504a", .07, 16, 5)), ("bell tower clock", L(clock, "stone_cut", "d8d0b4", True, 2)),
    ("roasted calamine", L(heap, "d8b06a", .065, 17, 6)), ("brass bar", L(bars, "brass")),
    ("brass sheet", L(sheets, "c9a24a", "c9a24a")), ("brass tube", L(cylinder, "brass", .035, .38, 4)),
    ("brass screw", L(cylinder, "brass", .02, .2, 5, "brass")), ("quicksilver", L(jug, "c8ccd2", "iron_cast")),
    ("gilding amalgam", amalgam), ("gilt brass", L(bars, T("f0c850"))), ("marble slab", L(panel, T("e6e4de"), "stone_cut")),
    ("marble dust", L(heap, "efede8", .04, 18, 8, 30)), ("marble column", L(column, T("e6e4de"))),
    ("marble statue", L(figure, T("e6e4de"), T("d8d6d0"))), ("choir screen", L(pane, "4a3018", False)),
    ("reed tongue", L(cylinder, "brass", .012, .24, 5)), ("trumpet pipe", L(pipes, "brass", 3)),
    ("stop action", L(works, 2, "oak")), ("wind regulator", L(box_of, "8a5a30", "iron_forged")),
    ("clock weight", L(cylinder, "iron_cast", .09, .26, 1, "brass")), ("fusee chain", chain_),
    ("fusee drive", L(gears, "brass", 2, 10, .14)), ("count wheel", L(gears, "brass", 1, 12, .16)),
    ("strike hammer", L(tool, "bronze")), ("strike train", L(works, 4)), ("clock case", L(box_of, "5a3a20")),
    ("bell clapper", L(column, "iron_forged", .3)), ("bell headstock", L(cylinder, "oak", .07, .4, 1, "iron_forged")),
    ("hung bell", L(bell, "bronze", True)), ("striking heart", L(heart, "bronze")), ("iron grate", grate),
    ("brass mirror", mirror), ("alarm works", L(clock, "oak", "d8d0b4", False, 1)), ("master cutter", L(tool, "brass")),
    ("hot mantle", L(cylinder, "brick_fire", .11, .3, 1, "copper_old")), ("cooling coil", coil_pipe),
    ("racing gears", L(gears, "steel", 3, 20, .12)), ("hub bell", L(bell, "bronze", False, .7)), ("surgeon blade", L(tool, "steel")),
    ("steel needle", needle), ("silk suture", L(spools, "efe6c8")), ("surgeon tools", L(box_of, "7a2a28", "steel")),
    ("surgeon kit", L(box_of, "5a2a1e", "brass")), ("clapper felt", L(bolt_of_cloth, "6a5a48")), ("smoke pot", smoke_pot),
    ("drowsy bait", bait), ("iron wedge", L(bars, "iron_forged")), ("barrel of varnish", L(barrel, "8a4a14")),
    ("barrel of quicksilver", L(barrel, "c8ccd2")),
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
