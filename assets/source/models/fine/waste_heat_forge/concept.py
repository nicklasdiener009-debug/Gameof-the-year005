"""Rough concept, Waste-Heat Forge, 7 x 7, 6 high: one masonry forge built against a burning furnace in the east.
A short flue with a bolted collar plugs into the neighbour and runs into the brick hood over the hearth. West of the
hearth the anvil stands on the goods line; the shaft from the west turns a cam wheel that trips the hammer."""
from kit import *

SOOT = [((1.7, .35, 2.0), 1.4, .8), ((1.7, .35, 5.4), 1.0, .9), ((.6, .35, 2.4), 1.0, .5)]

PIVOT = V((-1.7, 0, 1.75))
TAPPET = .8             # from the pivot to the tappet
CAM = .35               # length of a cam
CAM_AT = (-.9, .8, 1.67)
HC = (1.7, .35)         # middle of the hood


def ring(surface, half, z0, high, course=.13, long=.3, thick=.16):
    """A square course of single stones round HC."""
    x, y = HC
    n = max(1, round(high / course))
    for k in range(n):
        z = z0 + high / n * (k + .5)
        h = half(z) if callable(half) else half
        for s in (-1, 1):
            flat_wall(surface, 2 * h, high / n, thick, high / n, long if k % 2 else long * 1.3, (x, y + s * (h - thick / 2), z - high / n / 2), edge=.01)
            flat_wall(surface, 2 * (h - thick), high / n, thick, high / n, long, (x + s * (h - thick / 2), y, z - high / n / 2), turned(0, 0, pi / 2), edge=.01)


def make():
    # one paved footing under everything
    for i in range(12):
        for j in range(6):
            box("stone_cut", (.51, .515, .12), (-2.8 + .52 * i + .26, -1.3 + .52 * j + .25, .06), edge=.015)
    # ---- the hearth block
    x, y = HC
    ring("stone_cut", 1.15, .12, .2, course=.2, long=.45, thick=.3)
    ring("brick_laid", 1.1, .32, .7, thick=.24)
    ring("stone_cut", 1.17, 1.02, .14, course=.14, long=.5, thick=.6)
    box("brick_fire", (1.2, 1.2, .12), (x, y, 1.02), edge=.01)
    lathe("fire", [(0, 1.16), (.4, 1.12), (.56, 1.09)], (x, y, 0), sides=20)
    mark("fire_1", (x, y, 1.3))
    with placed((.58, y, .35), turned(0, 0, -pi / 2)):      # ash door in the front
        pointed_stones("stone_cut", .5, .2, .14, .14, stones=4)
        plate("iron_forged", [(-.25, 0)] + pointed(.5, .2) + [(.25, 0)], .03, (0, .02, 0), X90)
    # back wall up to the flue, two piers in front, a stone lintel round all
    for k in range(9):
        box("brick_laid", (.34, 2.1, .12), (x + .9, y, 1.22 + .125 * k), edge=.012)
        for s in (-1, 1):
            box("stone_cut", (.3, .3, .12), (x - .93, y + s * .9, 1.22 + .125 * k), edge=.016)
    ring("stone_cut", 1.17, 2.3, .2, course=.2, long=.55, thick=.3)
    # ---- the hood, corbelled in brick, and its stack
    ring("brick_laid", lambda z: 1.08 - (z - 2.5) / 1.3 * .68, 2.5, 1.3, thick=.2)
    ring("stone_cut", .47, 3.8, .14, course=.14, thick=.18)
    ring("brick_laid", .37, 3.94, 1.6, long=.24, thick=.14)
    ring("stone_cut", .47, 5.54, .16, course=.16, thick=.18)
    mark("smoke_1", (x, y, 5.85))
    for z in (4.45, 5.1):
        ring("iron_forged", .39, z, .07, course=.07, long=1, thick=.03)
    # ---- the flue collar into the neighbour
    fz = 3.0
    tube("iron_cast", (2.2, y, fz), (3.4, y, fz), .42, .32, sides=48)
    for fx in (2.62, 3.05):
        tube("iron_forged", (fx, y, fz), (fx + .09, y, fz), .48, .41, sides=48)
    tube("iron_cast", (3.34, y, fz), (3.5, y, fz), .68, .34, sides=48)
    for i in range(12):
        a = 2 * pi * i / 12
        nut((3.34, y + .57 * math.cos(a), fz + .57 * math.sin(a)), towards((-1, 0, 0)), .08)
    rod("hot", (3.45, y, fz), (3.47, y, fz), .33)
    for s in (-1, 1):       # corbel braces that carry the flue on the back wall
        beam("iron_forged", (2.78, y + s * .3, 2.2), (3.2, y + s * .3, 2.66), .07)
        beam("iron_forged", (2.75, y + s * .3, 1.9), (2.75, y + s * .3, 2.3), .07)
    # ---- anvil on its stump, a glowing billet on it
    lathe("oak_dark", [(0, .12), (.4, .12), (.34, .66), (0, .66)], sides=14, edge=.02)
    plate("iron_cast", [(-.3, .66), (.3, .66), (.2, .76), (.16, .84), (.32, .9), (.6, .95), (.3, .98), (-.34, .98), (-.34, .9), (-.16, .83), (-.2, .76)],
          .32, (0, 0, 0), X90, edge=.015)
    box("hot_red", (.12, .6, .1), (0, 0, 1.04), edge=.02)
    # roller tables of the goods line
    for s in (-1, 1):
        for k in range(8):
            rod("iron_forged", (-.45, s * (.62 + .36 * k), .93), (.45, s * (.62 + .36 * k), .93), .062, sides=16)
        for bx in (-.5, .5):
            beam("oak_dark", (bx, s * .46, .84), (bx, s * 3.45, .84), .09, .15)
            for by in (.55, 1.9, 3.3):
                beam("oak_dark", (bx, s * by, 0), (bx, s * by, .8), .11)
        for by in (.55, 3.3):
            beam("oak_dark", (-.5, s * by, .4), (.5, s * by, .4), .08)
    # ---- the hammer frame
    for s in (-1, 1):
        py = s * .29
        for px in (-2.05, -1.35):
            beam("oak", (px, py, .12), (-1.7, py, 1.95), .14, edge=.015)
        box("oak", (.3, .14, .42), (-1.7, py, 1.82), edge=.02)
        beam("oak", (-1.95, py, .8), (-1.45, py, .8), .11)
        beam("oak_dark", (-2.3, py, .2), (-1.1, py, .2), .14, .16)
        nut((-1.7, s * .36, 1.75), towards((0, s, 0)), .09)
    rod("iron_forged", (-1.7, -.38, 1.75), (-1.7, .38, 1.75), .05)
    with moving("helve", PIVOT, lifts="helve"):
        beam("oak_dark", (-.5, 0, 0), (1.55, 0, 0), .17, .18, edge=.02)
        for px in (-.45, .0, .55, 1.3):
            box("iron_forged", (.09, .2, .21), (px, 0, 0))
        box("iron_forged", (.34, .3, .46), (1.7, 0, -.31), edge=.03)
        box("iron_forged", (.38, .25, .22), (1.7, 0, .02), edge=.02)
        box("steel", (.24, .26, .13), (1.7, 0, -.585), edge=.02)
        rod("iron_forged", (TAPPET, 0, 0), (TAPPET, .55, 0), .045)
    # ---- shaft from the west: flywheel and four cams
    cx, cy, cz = CAM_AT
    with moving("camshaft", CAM_AT, spin="x", ratio=-1):
        rod("iron_forged", (-3.5 - cx, 0, 0), (-.45 - cx, 0, 0), .055)
        gear("bronze", 40, .024, .1, (-2.35 - cx, 0, 0), Y90, spokes=6)
        rod("iron_forged", (-.09, 0, 0), (.09, 0, 0), .13)
        for i in range(4):
            a = pi / 2 * i
            rod("iron_forged", (0, 0, 0), (0, -CAM * math.cos(a), CAM * math.sin(a)), .035)
    for px in (-2.75, -.55):
        tube("iron_forged", (px - .06, cy, cz), (px + .06, cy, cz), .11, .058)
        for s in (-1, 1):
            beam("oak", (px, cy + s * .34, .12), (px, cy + s * .05, cz - .08), .12, edge=.012)
        beam("oak", (px, cy - .24, .75), (px, cy + .24, .75), .09)
        box("oak", (.18, .24, .1), (px, cy, cz - .14), edge=.015)
    for s in (-.34, .34):
        beam("oak_dark", (-2.75, cy + s, .18), (-.55, cy + s, .18), .12)
    # ---- tongs on a rail on the south face, a quench trough below
    beam("iron_forged", (.7, -.87, 1.0), (2.7, -.87, 1.0), .05)
    for tx in (.95, 1.3, 1.65, 2.0, 2.35):
        rod("iron_forged", (tx, -.9, 1.02), (tx, -.9, .35), .018)
        box("iron_forged", (.14, .05, .09), (tx, -.9, .33))
    for tx, sx, sy in ((1.7, 1.5, .06), (1.7, 1.5, .06)):
        for ty in (-1.28, -1.0):
            box("oak_dark", (sx, sy, .3), (tx, ty, .27), edge=.015)
    for tx in (.98, 2.42):
        box("oak_dark", (.06, .28, .3), (tx, -1.14, .27), edge=.015)
    box("slate", (1.4, .24, .03), (1.7, -1.14, .34), edge=.005)
