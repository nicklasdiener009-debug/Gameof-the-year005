"""Twenty pieces of outdoor decoration in our look: pointed arches, oak, stone and the clockmaker's wheels.
Metres, true sizes, six to a row (first row at the back)."""
import math

from kit import *
import kit

pi = math.pi


def tint(c):
    return f"tint_{c}"


def ring(material, x, y, z, r, wire, lie=False, n=32):
    sweep(material, [(x + r * math.cos(i * 2 * pi / n), y + (r * math.sin(i * 2 * pi / n) if lie else 0),
                      z + (0 if lie else r * math.sin(i * 2 * pi / n))) for i in range(n)], wire, closed=True)


def leaves(x, y, z, r, n, colour="3f6a34", size=.1):
    for i in range(n):
        a, d = i * 2.4, r * math.sqrt(i / n)
        k = 1 + .3 * math.sin(i * 7)
        lathe(tint(colour), [(0, -size * k), (size * .8 * k, -size * .3), (size * .6 * k, size * .5), (0, size * .9 * k)],
              (x + d * math.cos(a), y + d * math.sin(a), z + .5 * r * (1 - i / n)), turned(math.sin(i), math.cos(i), i), sides=6)


def lamp_post(x, y):
    lathe("stone_cut", [(0, 0), (.22, 0), (.16, .25), (0, .25)], (x, y, 0), sides=8)
    rod("iron_forged", (x, y, .2), (x, y, 2.3), .045, 10)
    sweep("iron_forged", [(x, y, 2.25), (x + .1, y, 2.45), (x + .3, y, 2.45), (x + .38, y, 2.32)], .022)
    lathe("melt4", [(0, -.12), (.08, -.04), (.07, .05), (0, .08)], (x + .38, y, 2.14), sides=6)
    lathe("copper_old", [(.13, 0), (.04, .09), (0, .1)], (x + .38, y, 2.22), sides=6)
    ring("bronze", x + .14, y, 2.3, .09, .012)


def brazier(x, y):
    for i in range(3):
        a = i * 2 * pi / 3
        rod("iron_forged", (x + .3 * math.cos(a), y + .3 * math.sin(a), 0), (x + .1 * math.cos(a), y + .1 * math.sin(a), .75), .028, 8)
    lathe("iron_cast", [(.08, .7), (.32, .92), (.3, .92), (.08, .74)], (x, y, 0), sides=12)
    lathe(tint("ff8a1e"), [(0, .82), (.24, .93), (.12, 1.05), (0, 1.3)], (x, y, 0), sides=7)


def banner(x, y):
    rod("oak_dark", (x, y, 0), (x, y, 2.7), .05, 10)
    rod("iron_forged", (x - .45, y - .06, 2.55), (x + .45, y - .06, 2.55), .022, 8)
    plate(tint("7a1f24"), [(-.38, .9), (-.19, .65), (0, .9), (.19, .65), (.38, .9), (.38, 2.52), (-.38, 2.52)], .012, (x, y - .08, 0), X90, edge=.002)
    gear("bronze", 24, .018, .02, (x, y - .1, 1.8), X90, spokes=6, bore=.03)
    lathe("bronze", [(.06, 0), (.02, .14), (0, .2)], (x, y, 2.7), sides=8)


def signpost(x, y):
    rod("oak", (x, y, 0), (x, y, 2.0), .06, 8)
    for z, s in ((1.8, 1), (1.55, -1), (1.3, 1)):
        plate("oak_dark", [(0, -.09), (s * .5, -.09), (s * .66, 0), (s * .5, .09), (0, .09)], .035, (x, y - .07, z), X90, edge=.008)
        for u in (.08, .4):
            rivet((x + s * u, y - .095, z), towards((0, -1, 0)), .016)
    lathe("iron_forged", [(.08, 0), (0, .12)], (x, y, 2.0), sides=8)


def weathervane(x, y):
    box("stone_cut", (.4, .4, .5), (x, y, .25), edge=.02)
    rod("iron_forged", (x, y, .5), (x, y, 2.2), .03, 8)
    for a in (0, pi / 2):
        rod("bronze", (x - .25 * math.cos(a), y - .25 * math.sin(a), 1.5), (x + .25 * math.cos(a), y + .25 * math.sin(a), 1.5), .012, 6)
    rod("iron_forged", (x - .45, y, 1.95), (x + .45, y, 1.95), .018, 6)
    plate("copper_old", [(-.55, -.14), (-.3, 0), (-.55, .14), (-.42, 0)], .012, (x, y, 1.95), X90, edge=.002)
    plate("copper_old", [(.35, -.1), (.6, 0), (.35, .1)], .012, (x, y, 1.95), X90, edge=.002)
    gear("bronze", 16, .018, .02, (x, y, 2.2), X90, spokes=8, bore=.025)


def sundial(x, y):
    lathe("stone_cut", [(0, 0), (.34, 0), (.34, .1), (.16, .18), (.13, .8), (.24, .9), (0, .9)], (x, y, 0), sides=8)
    lathe("brass", [(0, .9), (.34, .9), (.34, .94), (0, .94)], (x, y, 0), sides=32)
    for i in range(12):
        a = i * pi / 6
        box("iron_forged", (.07, .016, .012), (x + .26 * math.cos(a), y + .26 * math.sin(a), .945), turned(0, 0, a), edge=.001)
    plate("bronze", [(0, 0), (.3, 0), (0, .24)], .02, (x, y, .94), turned(pi / 2, 0, pi / 2), edge=.003)


def bench(x, y):
    for s in (-1, 1):
        plate("stone_cut", [(-.22, 0), (.22, 0), (.14, .18), (.18, .44), (-.18, .44), (-.14, .18)], .14, (x + s * .62, y, 0), turned(pi / 2, 0, pi / 2), edge=.012)
    box("oak", (1.7, .42, .08), (x, y, .48), edge=.015)
    for s in (-1, 1):
        rod("iron_forged", (x + s * .7, y + .19, .5), (x + s * .7, y + .24, 1.0), .022, 8)
    box("oak", (1.6, .05, .18), (x, y + .235, .9), edge=.012)


def well(x, y):
    tube("stone_cut", (x, y, 0), (x, y, .75), .62, .46, 10, .02)
    lathe("liquid", [(0, .3), (.46, .3), (0, .32)], (x, y, 0), sides=10)
    for s in (-1, 1):
        box("oak_dark", (.1, .12, 1.5), (x + s * .55, y, 1.35), edge=.01)
    rod("oak", (x - .6, y, 1.6), (x + .6, y, 1.6), .08, 10)
    gear("bronze", 16, .022, .04, (x + .66, y, 1.6), Y90, spokes=6, bore=.03)
    rod("rope", (x, y - .08, 1.55), (x, y - .08, 1.0), .014, 6)
    lathe("oak", [(0, 0), (.12, 0), (.15, .22), (0, .2)], (x, y - .08, .8), sides=12)
    for s in (-1, 1):
        plate("slate", [(-.72, 0), (.72, 0), (.72, .62), (-.72, .62)], .04, (x, y + s * .52, 2.05), turned(pi / 2 - s * (-.9), 0, 0), edge=.006)


def fountain(x, y):
    tube("stone_cut", (x, y, 0), (x, y, .35), .75, .62, 8, .02)
    lathe("liquid", [(0, .2), (.62, .2), (0, .22)], (x, y, 0), sides=8)
    lathe("stone_cut", [(0, 0), (.14, 0), (.09, .7), (.36, .82), (.36, .88), (.07, .86), (.06, 1.25), (.18, 1.32), (.18, 1.36), (0, 1.36)], (x, y, 0), sides=8)
    lathe("bronze", [(.05, 1.36), (.08, 1.46), (0, 1.62)], (x, y, 0), sides=8)
    for i in range(4):
        a = i * pi / 2 + .4
        sweep("liquid", [(x + r * math.cos(a), y + r * math.sin(a), z) for r, z in ((.34, .86), (.44, .84), (.5, .6), (.52, .25))], .018)


def statue(x, y):
    box("stone_cut", (.7, .7, .7), (x, y, .35), edge=.03)
    box("stone_cut", (.8, .8, .1), (x, y, .75), edge=.02)
    lathe("copper_old", [(.24, .8), (.13, 1.35), (.19, 1.6), (.07, 1.68), (0, 1.68)], (x, y, 0), sides=12)
    lathe("copper_old", [(0, -.13), (.12, -.04), (.11, .07), (0, .12)], (x, y, 1.82), sides=12)
    rod("copper_old", (x + .14, y, 1.56), (x + .34, y - .1, 1.9), .045, 8)
    gear("bronze", 18, .016, .025, (x + .36, y - .12, 2.02), X90, spokes=5, bore=.025)
    rod("copper_old", (x - .14, y, 1.56), (x - .28, y - .08, 1.2), .045, 8)


def planter(x, y):
    for s in (-1, 1):
        box("oak", (1.1, .08, .4), (x, y + s * .2, .25), edge=.012)
        box("oak", (.08, .4, .4), (x + s * .51, y, .25), edge=.012)
        for t in (-1, 1):
            box("oak_dark", (.09, .09, .55), (x + s * .53, y + t * .21, .275), edge=.012)
    box(tint("3a2a1e"), (1.0, .34, .08), (x, y, .4), edge=.01)
    leaves(x - .28, y, .52, .18, 14)
    leaves(x + .24, y, .5, .2, 16, "4f7a3a")
    for i in range(7):
        lathe(tint(("b02838", "e0b030", "7a4aa0")[i % 3]), [(0, -.035), (.045, 0), (0, .035)], (x - .42 + i * .14, y - .12 + .04 * (i % 2), .62), sides=6)


def tree_tub(x, y):
    lathe("oak", [(0, 0), (.32, 0), (.4, .55), (.36, .55), (0, .5)], (x, y, 0), sides=12)
    for z in (.08, .46):
        ring("iron_forged", x, y, z, .325 + z * .15, .016, True)
    rod("oak_dark", (x, y, .45), (x + .05, y, 1.4), .06, 8)
    leaves(x + .05, y, 1.45, .46, 46, "35602f", .15)


def fence(x, y):
    for s in (-1, 0, 1):
        box("oak_dark", (.12, .12, 1.0), (x + s * .75, y, .5), edge=.015)
        lathe("oak_dark", [(.085, 1.0), (0, 1.12)], (x + s * .75, y, 0), sides=4)
    for k in (-1, 1):
        cx = x + k * .375
        for z in (.32, .82):
            box("oak", (.68, .045, .07), (cx, y, z), edge=.008)
        for i in range(5):
            u = cx - .26 + i * .13
            plate("oak", [(-.035, .1), (.035, .1), (.035, .9), (0, .98), (-.035, .9)], .025, (u, y - .03, 0), X90, edge=.004)


def arch_gate(x, y):
    for s in (-1, 1):
        box("stone_cut", (.34, .4, 1.9), (x + s * .8, y, .95), edge=.02)
        box("stone_cut", (.44, .5, .12), (x + s * .8, y, 1.96), edge=.02)
    pointed_frame("stone_cut", 1.26, 0, .24, .34, (x, y, 2.02))
    gear("bronze", 24, .016, .03, (x, y - .2, 2.45), X90, spokes=8, bore=.03)
    rod("iron_forged", (x - .5, y - .17, 2.45), (x + .5, y - .17, 2.45), .024, 8)
    for i in range(9):
        u = x - .56 + i * .14
        rod("iron_forged", (u, y, .08), (u, y, 1.6 + .12 * math.sin(i * pi / 8)), .018, 8)
    for z in (.3, 1.4):
        rod("iron_forged", (x - .62, y, z), (x + .62, y, z), .024, 8)


def awning(x, y):
    for s in (-1, 1):
        for t, high in ((-1, 1.9), (1, 2.3)):
            rod("oak", (x + s * .75, y + t * .45, 0), (x + s * .75, y + t * .45, high), .045, 8)
    for i in range(8):
        plate(tint(("8e2430", "d8d0b4")[i % 2]), [(-.1, -.55), (.1, -.55), (.1, .55), (-.1, .55)], .02, (x - .7 + i * .2, y, 2.1), turned(.42, 0, 0), edge=.002)
        plate(tint(("8e2430", "d8d0b4")[i % 2]), [(-.1, 0), (.1, 0), (.1, -.1), (0, -.18), (-.1, -.1)], .01, (x - .7 + i * .2, y - .51, 1.88), X90, edge=.001)
    box("oak_dark", (1.6, .6, .06), (x, y - .1, .85), edge=.012)
    for i in range(4):
        lathe("oak", [(0, 0), (.12, 0), (.16, .14), (0, .12)], (x - .5 + i * .33, y - .1, .88), sides=10)
        leaves(x - .5 + i * .33, y - .1, 1.02, .08, 6, ("b02838", "e0b030", "7a9a3a", "c86a20")[i], .05)


def woodpile(x, y):
    for row, z in enumerate((.11, .3, .49, .68)):
        n = 6 - row
        for i in range(n):
            u = x + (i - (n - 1) / 2) * .21
            rod("oak", (u, y - .3, z), (u, y + .3, z), .1, 9)
    for s in (-1, 1):
        box("oak_dark", (.09, .5, .06), (x + s * .68, y, .03), edge=.008)
        rod("oak_dark", (x + s * .68, y, 0), (x + s * .68, y, .7), .04, 8)


def handcart(x, y):
    box("oak", (1.0, .6, .06), (x, y, .52), edge=.012)
    for s in (-1, 1):
        box("oak", (1.0, .05, .24), (x, y + s * .3, .66), edge=.01)
        gear("oak_dark", 24, .033, .06, (x + .1, y + s * .39, .4), X90, spokes=8, bore=.04)
        ring("iron_forged", x + .1, y + s * .39, .4, .42, .02)
        rod("oak", (x - .45, y + s * .24, .54), (x - 1.05, y + s * .24, .72), .028, 8)
    rod("oak_dark", (x - .35, y, .5), (x - .35, y, 0), .03, 8)
    for dx, dz in ((-.2, 0), (.15, 0), (0, .2)):
        lathe(tint("9a8a66"), [(0, 0), (.15, .02), (.16, .18), (.05, .3), (.08, .34), (0, .32)], (x + dx, y, .55 + dz), sides=10)


def cairn_clock(x, y):
    """A street clock on an iron stalk."""
    lathe("stone_cut", [(0, 0), (.28, 0), (.2, .3), (0, .3)], (x, y, 0), sides=8)
    rod("iron_forged", (x, y, .25), (x, y, 2.0), .06, 10)
    rod("bronze", (x, y - .09, 2.35), (x, y + .09, 2.35), .36, 32)
    for s in (-1, 1):
        rod(tint("d8d0b4"), (x, y + s * .09, 2.35), (x, y + s * .1, 2.35), .3, 32)
    rod("iron_forged", (x, y - .11, 2.35), (x + .15, y - .11, 2.45), .016, 6)
    rod("iron_forged", (x, y - .11, 2.35), (x - .03, y - .11, 2.6), .012, 6)
    lathe("copper_old", [(.2, 2.7), (.05, 2.9), (0, 3.0)], (x, y, 0), sides=8)


def trophy(x, y):
    """A stand that shows off a team's win: a great gear on a stepped plinth."""
    for i, w in enumerate((.9, .7, .5)):
        box("stone_cut", (w, w, .16), (x, y, .08 + i * .16), edge=.02)
    rod("oak_dark", (x, y, .45), (x, y, .95), .06, 8)
    gear("brass", 24, .038, .07, (x, y, 1.4), X90, spokes=8, bore=.06)
    gear("bronze", 12, .022, .09, (x, y, 1.4), X90, spokes=0, bore=.03)
    for s in (-1, 1):
        sweep("copper_old", [(x + s * .2, y, .5), (x + s * .5, y, .8), (x + s * .55, y, 1.3), (x + s * .42, y, 1.7)], .025)


PIECES = [("lamp post", lamp_post), ("brazier", brazier), ("banner", banner), ("signpost", signpost), ("weathervane", weathervane),
          ("street clock", cairn_clock), ("sundial", sundial), ("bench", bench), ("well", well), ("fountain", fountain),
          ("statue", statue), ("trophy gear", trophy), ("planter", planter), ("tree tub", tree_tub), ("fence", fence),
          ("gate arch", arch_gate), ("market stall", awning), ("woodpile", woodpile), ("handcart", handcart)]
ACROSS, STEP, ROW = 5, 2.3, 3.8


def place(i):
    rows = (len(PIECES) + ACROSS - 1) // ACROSS
    return ((i % ACROSS - (ACROSS - 1) / 2) * STEP, ((rows - 1) / 2 - i // ACROSS) * ROW)


def make():
    for i, (_, build) in enumerate(PIECES):
        build(*place(i))
