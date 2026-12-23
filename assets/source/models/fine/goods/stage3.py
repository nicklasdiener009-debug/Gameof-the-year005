"""The goods of stage 3, laid out ten to a row in the order of the data file (first row at the back)."""
import math

from kit import *
import kit
from goods.shapes import *

pi = math.pi
STEP, ROW = .6, .75
X = lambda x, y: None


def oil_lump(x, y):
    heap(x, y, "14100c", .085, 3, 9, 9)
    lathe(tint("14100c"), [(0, .004), (.19, .006), (0, .016)], (x, y, 0), sides=14)


def wool(x, y):
    for i in range(16):
        a, d = i * 2.4, .14 * math.sqrt(i / 16)
        lathe("lime", [(0, -.06), (.055, -.04), (.07, 0), (.055, .04), (0, .06)], (x + d * math.cos(a), y + d * math.sin(a), .06 + .1 * (i < 6)), sides=10)


def madder(x, y):
    for i in range(9):
        a = i * 2.4
        sweep(tint("8c3b26"), [(x - .15, y + .025 * (i - 4), .03 + .012 * (i % 3)), (x, y + .02 * (i - 4) + .03 * math.sin(a), .06), (x + .17, y + .035 * (i - 4), .025)], .014)
    tube("rope", (x - .02, y, .055), (x + .02, y, .055), .105, .08, 18, .002)


def woad(x, y):
    for i in range(11):
        a = i * 2 * pi / 11
        plate(tint("3f6a48"), [(0, 0), (.045, .07), (.025, .17), (0, .21), (-.025, .17), (-.045, .07)], .006, (x, y, .015 + .008 * (i % 3)), turned(.3 + .25 * (i % 3), 0, a), edge=.001)
    for i in range(6):
        lathe(tint("e3c23a"), [(0, -.015), (.018, 0), (0, .015)], (x + .04 * math.cos(i), y + .04 * math.sin(i), .13), sides=8)


def cocoons(x, y):
    for i in range(10):
        a, d = i * 2.4, .14 * math.sqrt(i / 10)
        lathe(tint("e6dcc0"), [(0, -.065), (.033, -.04), (.028, 0), (.035, .04), (0, .065)], (x + d * math.cos(a), y + d * math.sin(a), .04 + .06 * (i < 3)), turned(pi / 2, 0, a), sides=12)


def candles_of_wax(x, y):
    for dx, dy, z in ((-.1, 0, 0), (.1, .02, 0), (0, -.01, .09)):
        lathe(tint("d9c78a"), [(0, 0), (.095, 0), (.085, .08), (0, .09)], (x + dx, y + dy, z), sides=8)


def canvas_roll(x, y):
    bolt_of_cloth(x, y, "7d7a4e")
    for u in (-.1, .1):
        tube("leather", (x + u - .015, y, .2), (x + u + .015, y, .2), .082, .06, 20, .002)


def tapestry(x, y):
    rod("oak_dark", (x - .2, y, .4), (x + .2, y, .4), .016, 10)
    for s in (-1, 1):
        rod("oak", (x + s * .19, y, 0), (x + s * .19, y, .42), .014, 8)
    plate(tint("7a1f24"), [(-.16, .06), (0, .02), (.16, .06), (.16, .39), (-.16, .39)], .01, (x, y, 0), X90, edge=.002)
    gear("bronze", 16, .009, .008, (x, y - .012, .24), X90, spokes=8, bore=.01)
    for z in (.12, .34):
        box(tint("c99a3a"), (.28, .006, .016), (x, y - .01, z), edge=0)


def stained(x, y, rose=False):
    colours = ("8e2430", "2c4c8c", "c99a3a", "2f7050")
    z = .2
    for i in range(12 if rose else 8):
        n = 12 if rose else 8
        a, b = 2 * pi * i / n, 2 * pi * (i + 1) / n
        r = .19 if rose else .16
        plate(tint(colours[i % 4]), [(0, 0), (r * math.cos(a), r * math.sin(a)), (r * math.cos(b), r * math.sin(b))], .012, (x, y, z), X90, edge=.001)
        rod("iron_cast", (x, y - .008, z), (x + r * math.cos(a), y - .008, z + r * math.sin(a)), .006, 6)
    for r in ((.19, .1) if rose else (.16,)):
        sweep("stone_cut" if rose else "oak", [(x + r * math.cos(i * pi / 16), y - .005, z + r * math.sin(i * pi / 16)) for i in range(32)], .022 if rose else .012, closed=True)
    box("oak_dark", (.2, .1, .025), (x, y, .012), edge=.004)


def soot(x, y):
    lathe("oak_dark", [(0, 0), (.15, 0), (.17, .12), (.155, .12), (.14, .02), (0, .02)], (x, y, 0), sides=8)
    lathe(tint("0c0b0b"), [(0, .02), (.145, .09), (.08, .16), (0, .19)], (x, y, 0), sides=16)


def glue(x, y):
    crock(x, y, "b98328")


def type_metal(x, y):
    bars(x, y, tint("6d7078"))


def movable_type(x, y):
    box("oak", (.36, .3, .025), (x, y, .012), edge=.004)
    for i in range(5):
        for j in range(4):
            u, v = x - .13 + i * .065, y - .1 + j * .065
            box(tint("6d7078"), (.05, .05, .07), (u, v, .06), edge=.004)
            box(tint("35373d"), (.012 + .008 * ((i + j) % 3), .032, .012), (u, v, .1), edge=.001)


def spring(x, y):
    sweep("steel", [(x - .18 + i * .36 / 168, y + .1 * math.cos(i * pi / 12), .115 + .1 * math.sin(i * pi / 12)) for i in range(169)], .014)


def press_screw(x, y):
    rod("iron_forged", (x, y, 0), (x, y, .36), .05, 16)
    sweep("steel", [(x + .057 * math.cos(i * pi / 10), y + .057 * math.sin(i * pi / 10), .05 + i * .0022) for i in range(120)], .013)
    rod("oak", (x - .19, y, .37), (x + .19, y, .37), .022, 10)
    lathe("iron_forged", [(0, 0), (.13, 0), (.12, .04), (0, .045)], (x, y, 0), sides=20)


def printing_press(x, y):
    for s in (-1, 1):
        box("oak_dark", (.06, .09, .44), (x + s * .15, y, .22), edge=.008)
    box("oak_dark", (.38, .1, .07), (x, y, .43), edge=.008)
    rod("steel", (x, y, .24), (x, y, .46), .026, 12)
    box("oak", (.22, .16, .05), (x, y, .23), edge=.006)
    box("oak", (.24, .3, .05), (x, y - .04, .11), edge=.006)
    box("lime", (.17, .2, .008), (x, y - .07, .14), edge=.001)
    rod("iron_forged", (x, y - .03, .33), (x + .2, y - .14, .3), .012, 8)


def book_block(x, y):
    box("lime", (.24, .32, .16), (x, y, .08), edge=.006)
    for u in (-.09, 0, .09):
        box("rope", (.018, .335, .172), (x + u, y, .086), edge=.003)


def printed_book(x, y):
    book(x, y, "5a2a1e")
    book(x + .02, y - .01, "23402f", .1, .2)


def library(x, y):
    for z in (.01, .2, .4):
        box("oak", (.42, .17, .025), (x, y, z), edge=.004)
    for s in (-1, 1):
        box("oak_dark", (.025, .18, .44), (x + s * .21, y, .22), edge=.004)
    for row, z in enumerate((.025, .215)):
        for i in range(9):
            h = .13 + .025 * ((i * 7 + row) % 3)
            box(tint(("5a2a1e", "23402f", "26365c", "8a6a2a")[(i + row) % 4]), (.035, .13, h), (x - .17 + i * .043, y, z + h / 2), edge=.006)


def bronze_valve(x, y):
    rod("bronze", (x - .19, y, .11), (x + .19, y, .11), .055, 20)
    lathe("bronze", [(0, -.09), (.08, -.06), (.095, 0), (.08, .06), (0, .09)], (x, y, .11), sides=20)
    for s in (-1, 1):
        tube("bronze", (x + s * .19, y, .11), (x + s * .16, y, .11), .085, .03, 20, .003)
    rod("steel", (x, y, .18), (x, y, .3), .018, 10)
    gear("iron_forged", 14, .012, .025, (x, y, .3), turned(0, 0, 0), spokes=4, bore=.018)


def piston_pump(x, y):
    lathe("copper_old", [(0, 0), (.11, 0), (.1, .03), (.085, .03), (.085, .24), (.1, .25), (.1, .27), (0, .27)], (x - .03, y, 0), sides=20)
    rod("steel", (x - .03, y, .27), (x - .03, y, .39), .018, 10)
    rod("iron_forged", (x - .03, y, .39), (x + .2, y, .33), .016, 10)
    sweep("copper_old", [(x + .03, y, .07), (x + .16, y, .07), (x + .19, y, .14)], .032)


def lantern(x, y):
    lathe("iron_forged", [(0, 0), (.11, 0), (.1, .04), (0, .045)], (x, y, 0), sides=6)
    lathe("melt4", [(0, .06), (.035, .09), (.02, .16), (0, .2)], (x, y, 0), sides=10)
    for i in range(6):
        a = i * pi / 3
        rod("iron_forged", (x + .085 * math.cos(a), y + .085 * math.sin(a), .04), (x + .085 * math.cos(a), y + .085 * math.sin(a), .26), .008, 6)
    lathe("copper_old", [(.11, .25), (.06, .31), (.015, .34), (0, .35)], (x, y, 0), sides=6)
    sweep("iron_forged", [(x + .06 * math.cos(i * pi / 8), y, .37 + .06 * math.sin(i * pi / 8)) for i in range(16)], .009, closed=True)


def wick(x, y):
    coil(x, y, "rope", .02, 3, .11)
    sweep("rope", [(x + .11, y, .12), (x + .17, y - .04, .2), (x + .15, y - .07, .26)], .02)


def banner(x, y):
    rod("oak_dark", (x - .17, y, .42), (x + .17, y, .42), .014, 10)
    rod("oak", (x, y + .02, 0), (x, y + .02, .46), .015, 8)
    plate(tint("4a2a6a"), [(-.13, .1), (-.065, .03), (0, .1), (.065, .03), (.13, .1), (.13, .41), (-.13, .41)], .01, (x, y, 0), X90, edge=.002)
    gear("bronze", 20, .007, .008, (x, y - .012, .27), X90, spokes=6, bore=.008)
    box("oak_dark", (.14, .14, .025), (x, y + .02, .012), edge=.004)


def reading_desk(x, y):
    for s in (-1, 1):
        box("oak_dark", (.03, .2, .26), (x + s * .13, y, .13), edge=.005)
    box("oak", (.34, .27, .025), (x, y, .29), turned(.5, 0, 0), edge=.004)
    for s in (-1, 1):
        box("lime", (.13, .18, .014), (x + s * .068, y - .005, .312), turned(.5, s * .12, 0), edge=.002)


def rose_window(x, y):
    stained(x, y, True)


def pumps_ring(x, y):
    sweep("copper_old", [(x + .15 * math.cos(i * pi / 12), y + .15 * math.sin(i * pi / 12), .06) for i in range(24)], .028, closed=True)
    for i in range(4):
        a = i * pi / 2 + pi / 4
        lathe("bronze", [(0, 0), (.06, 0), (.055, .16), (.02, .18), (.02, .22), (0, .22)], (x + .15 * math.cos(a), y + .15 * math.sin(a), .02), sides=14)


def heart(x, y, colour="copper_old"):
    lathe("iron_forged", [(0, 0), (.14, 0), (.12, .05), (0, .055)], (x, y, 0), sides=8)
    lathe(colour, [(0, .05), (.1, .09), (.12, .18), (.08, .28), (0, .3)], (x, y, 0), sides=8)
    for k in range(4):
        a = k * pi / 2
        sweep("bronze", [(x + r * math.cos(a), y + r * math.sin(a), z) for r, z in ((.12, .05), (.145, .18), (.1, .3), (.02, .35))], .013)
    gear("bronze", 12, .006, .02, (x, y, .36), turned(0, 0, 0), spokes=4, bore=.008)


def wire(x, y):
    coil(x, y, "iron_forged", .01, 7, .15)


def hand_bell(x, y):
    lathe("bronze", [(.13, 0), (.14, .015), (.095, .07), (.075, .17), (.045, .21), (0, .22)], (x, y, 0), sides=28)
    lathe("oak_dark", [(.022, 0), (.034, .08), (.028, .13), (0, .14)], (x, y, .21), sides=14)


def tripwire(x, y):
    for s in (-1, 1):
        lathe("oak", [(0, 0), (.025, 0), (.035, .2), (0, .21)], (x + s * .18, y, 0), sides=6)
    rod("steel", (x - .18, y, .16), (x + .18, y, .16), .004, 6)
    lathe("bronze", [(.045, 0), (.03, .05), (0, .065)], (x + .05, y, .085), sides=14)


def stone_bed(x, y):
    lathe("stone_cut", [(0, 0), (.2, 0), (.2, .12), (.17, .12), (.15, .07), (0, .06)], (x, y, 0), sides=10)


def hopper(x, y):
    lathe("iron_cast", [(.05, .1), (.19, .36), (.175, .36), (.045, .12)], (x, y, 0), sides=4)
    for s in (-1, 1):
        for t in (-1, 1):
            rod("oak", (x + s * .1, y + t * .1, 0), (x + s * .06, y + t * .06, .23), .016, 6)


def mash(x, y):
    crock(x, y, "b59a4e")
    for i in range(8):
        lathe(tint("e0c060"), [(0, -.014), (.012, 0), (0, .014)], (x + .09 * math.cos(i * 2.4), y + .06 * math.sin(i * 2.4), .178), sides=6)


def wine(x, y):
    bottle(x, y, "3c0d18", 3)


def brew(x, y):
    jug(x, y, "b23a30", "lime")
    for i in range(3):
        lathe(tint("b23a30"), [(0, 0), (.045, .02), (.03, .055), (0, .045)], (x - .15 + .03 * i, y - .14 + .05 * i, 0), sides=8)


def cutters(x, y):
    for s in (-1, 1):
        sweep("iron_forged", [(x - s * .1, y - .18, .03), (x - s * .03, y - .05, .03), (x, y + .03, .03), (x + s * .05, y + .1, .03), (x + s * .012, y + .18, .03)], .018)
        rod("leather", (x - s * .1, y - .18, .03), (x - s * .05, y - .08, .03), .028, 10)
    rod("bronze", (x, y + .03, .01), (x, y + .03, .065), .028, 14)


def boots(x, y):
    for s in (-1, 1):
        u = x + s * .09
        lathe("leather", [(0, 0), (.065, 0), (.06, .2), (.072, .28), (.06, .28), (0, .24)], (u, y + .04, 0), sides=14)
        box("leather", (.11, .14, .08), (u, y - .06, .04), edge=.03)
        tube(tint("8a7a60"), (u, y + .04, .235), (u, y + .04, .285), .08, .06, 16, .002)


def hopper_(x, y):
    hopper(x, y)


def L(f, *more):
    return lambda x, y: f(x, y, *more)


GOODS = [
    ("rock oil", L(barrel, "1a140e")), ("brimstone", L(heap, "d8c12e", .075, 2, 5)), ("wool", wool), ("madder", madder),
    ("woad", woad), ("silk cocoon", cocoons), ("lamp oil", L(can, "d99a2b")), ("rock wax", candles_of_wax),
    ("heavy oil", L(jug, "241a10", "iron_cast")), ("tarred rope", L(coil, tint("1f1a14"), .024, 4)),
    ("sealed canvas", canvas_roll), ("vitriol", L(heap, "1f8a80", .08, 5, 4)), ("alum", L(heap, "d8e2ea", .085, 7, 4, 10)),
    ("madder dye", L(crock, "8e2430")), ("woad dye", L(crock, "2c4c8c")), ("wool yarn", L(spools, "cfc3a0")),
    ("wool cloth", L(bolt_of_cloth, "b8ac8c")), ("red cloth", L(bolt_of_cloth, "8e2430")), ("blue cloth", L(bolt_of_cloth, "2c4c8c")),
    ("tapestry", tapestry), ("silver bar", L(bars, tint("d5d8dc"))), ("red glass", L(pane, "a02028")), ("blue glass", L(pane, "24509c")),
    ("lead came", L(coil, "iron_cast", .018, 3)), ("stained panel", stained), ("soot", soot), ("ink", L(bottle, "0d0e16", 2)),
    ("glue", glue), ("type metal", type_metal), ("movable type", movable_type), ("steel spring", spring), ("press screw", press_screw),
    ("printing press", printing_press), ("printed sheet", L(sheets, "181818")), ("book block", book_block),
    ("printed book", printed_book), ("bronze valve", bronze_valve), ("piston pump", piston_pump), ("reeled silk", L(spools, "efe6c8")),
    ("silk cloth", L(bolt_of_cloth, "e2d6b4", "c99a3a")), ("purple dye", L(crock, "5a2470")), ("purple cloth", L(bolt_of_cloth, "5a2470", "c99a3a")),
    ("lamp wick", wick), ("oil lantern", lantern), ("illustrated sheet", L(sheets, "181818", "8e2430")),
    ("embroidered banner", banner), ("reading desk", reading_desk), ("rose window", rose_window), ("scribe's library", library),
    ("ring of pumps", pumps_ring), ("pumped heart", heart), ("iron wire", wire), ("hand bell", hand_bell), ("tripwire set", tripwire),
    ("catch tray", L(tray, 0)), ("lean tray", L(tray, .35)), ("stone bed", stone_bed), ("locked hub", L(hub, True)),
    ("open hub", L(hub, False)), ("deep hopper", hopper), ("storm sails", L(sails, False)), ("reefed sails", L(sails, True)),
    ("barley mash", mash), ("strong wine", wine), ("poppy brew", brew), ("wire cutters", cutters), ("soft boots", boots),
    ("barrel of rock oil", L(barrel, "3a2a1a")), ("barrel of lamp oil", L(barrel, "d99a2b")), ("barrel of heavy oil", L(barrel, "555048")),
    ("barrel of vitriol", L(barrel, "1f8a80")), ("barrel of madder dye", L(barrel, "8e2430")), ("barrel of woad dye", L(barrel, "2c4c8c")),
    ("barrel of ink", L(barrel, "0d0e16")), ("barrel of purple dye", L(barrel, "5a2470")),
]
ACROSS = 10


def place(i):
    rows = (len(GOODS) + ACROSS - 1) // ACROSS
    return ((i % ACROSS - (ACROSS - 1) / 2) * STEP, ((rows - 1) / 2 - i // ACROSS) * ROW)


def make():
    for i, (_, build) in enumerate(GOODS):
        build(*place(i))
