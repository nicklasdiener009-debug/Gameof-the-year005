"""The cooper's stock: full casks on their stillage in the north-east, empty ones in the south-east beside the rack with
spare hoops; flags under the nave."""
from cooperage.const import *
from hearth.frame import brace as curved_brace
from parts.house import barrel, paving
from parts.shared import peg, timber
from workshops.shared import *


def stillage():
    x = 2.65
    for dx in (-.34, .34):
        for y in (1.75, 3.25, 4.75):
            box("stone_cut", (.26, .30, .14), (x + dx, y, .07), edge=.02)
        timber("oak_dark", (x + dx, 1.45, .20), (x + dx, 5.10, .20), .14, .12, .016)
    for y in (1.97, 2.97, 3.97):
        barrel((x, y, .24), radius=.40, high=1.04, lying=0, staves=16)
    for y in (2.47, 3.47):
        barrel((x, y, .84), radius=.40, high=1.04, lying=0, staves=16)
    for y, s in ((1.55, -1), (4.39, 1)):                      # wedges hold the lower row
        for dx in (-.34, .34):
            plate("oak", [(-.11, 0), (.11, 0), (.11 * s, .17)] if s > 0 else [(-.11, 0), (.11, 0), (-.11, .17)], .12, (x + dx, y, .26), turned(0, 0, pi / 2) @ X90, edge=.006)


def empties():
    for x, y, r in ((2.25, -4.75, .31), (2.95, -4.55, .34), (2.55, -3.95, .30)):
        barrel((x, y, .0), radius=r, high=.86, staves=14)


def hoop(place, radius, turn):
    with placed(place, turn):
        sweep("iron_forged", [(radius * math.cos(a), radius * math.sin(a), 0) for a in (2 * pi * i / 32 for i in range(32))], rect(.012, .045), closed=True, edge=.001)


def rack():
    """Spare hoops on pegs under a pointed head."""
    x = 2.75
    for y in (-3.05, -1.75):
        box("stone_cut", (.30, .30, .12), (x, y, .06), edge=.02)
        timber("oak", (x, y, .12), (x, y, 1.95), .13, .13, .018)
        lathe("iron_forged", [(0, 0), (.05, .02), (.03, .08), (.008, .20), (0, .24)], (x, y, 1.95), sides=10)
    timber("oak", (x, -3.15, 1.72), (x, -1.65, 1.72), .10, .13, .014)
    timber("oak_dark", (x, -3.05, .55), (x, -1.75, .55), .08, .10, .012)
    for y, r, n in ((-2.72, .36, 3), (-2.08, .29, 4)):
        rod("oak_dark", (x, y, 1.70), (x - .34, y, 1.73), .030, 8)
        for i in range(n):
            hoop((x - .12 - .055 * i, y, 1.72 - r + .02), r - .006 * i, Y90)


def crane():
    """A slewing jib with a hand winch that sets the full casks on the stillage."""
    x, y = 1.42, 3.45
    box("stone_cut", (.44, .44, .16), (x, y, .08), edge=.02)
    box("stone_cut", (.32, .32, .08), (x, y, .20), edge=.015)
    timber("oak", (x, y, .24), (x, y, 3.25), .20, .20, .034, .25)
    for z in (.34, 2.52, 3.12):
        box("iron_forged", (.222, .222, .07), (x, y, z), edge=.003)
    lathe("iron_forged", [(0, 3.25), (.09, 3.25), (.07, 3.31), (.025, 3.36), (.045, 3.41), (.015, 3.50), (0, 3.58)], (x, y, 0), sides=14)
    tip_ = V((2.86, y, 3.05))
    carved((x - .34, y, 3.0), (tip_.x + .12, y, 3.0), .13, .15)
    curved_brace((x + .10, y, 2.05), (1, 0, 0), 2.925, .9, .12, .09, 1.3)
    forged([(x, y, 3.42), (tip_.x, y, 3.08)], (0, 1, 0), .045, .016)
    # sheave, rope, iron tongs and the cask that hangs in them
    with placed((tip_.x, y, 2.86), X90):
        lathe("iron_cast", [(.02, -.03), (.085, -.03), (.065, 0), (.085, .03), (.02, .03), (.02, -.03)], sides=24)
    for s in (-1, 1):
        box("iron_forged", (.05, .012, .20), (tip_.x, y + s * .046, 2.90), edge=.002)
    ring_z = 2.36
    chain("iron_forged", (tip_.x, y, 2.80), (tip_.x, y, ring_z), .06, .008)
    for s in (-1, 1):
        chain("iron_forged", (tip_.x, y, ring_z), (tip_.x + s * .46, y, 1.99), .05, .007)
        forged([(tip_.x + s * .46, y, 2.02), (tip_.x + s * .545, y, 1.97), (tip_.x + s * .545, y, 1.84), (tip_.x + s * .50, y, 1.83)], (0, 1, 0), .035, .018)
    barrel((tip_.x - .02, y, 1.49), radius=.34, high=1.0, lying=0, staves=16)
    # winch: drum on the post, a great wheel and the pinion that the crank turns
    for s in (-1, 1):
        plate("iron_forged", [(-.10, -.16), (.30, -.05), (.34, .02), (.28, .09), (-.10, .16)], .018, (x, y + s * .115, 1.25), X90, edge=.003)
    rod("oak_dark", (x + .24, y - .10, 1.27), (x + .24, y + .10, 1.27), .065, 14)
    m = .017
    gear("iron_forged", 36, m, .03, (x + .24, y - .16, 1.27), X90, spokes=6, bore=.02)
    px, pz = x + .24 - 48 / 2 * m * .80, 1.27 - 48 / 2 * m * .60
    gear("brass", 12, m, .036, (px, y - .16, pz), X90, spokes=0, bore=.018, phase=.13)
    for p in ((x + .24, pz * 0 + 1.27), (px, pz)):
        rod("steel", (p[0], y - .24, p[1]), (p[0], y - .09, p[1]), .019, 10)
    forged([(px, y - .235, pz), (px - .12, y - .235, pz + .17)], (0, 1, 0), .02, .034)
    rod("oak_dark", (px - .12, y - .23, pz + .17), (px - .12, y - .36, pz + .17), .022, 8)
    forged([(px + .03, y - .13, pz), (x - .02, y - .11, pz)], (0, 0, 1), .05, .016)
    sweep("leather", [(x + .24, y, 1.335), (x + .13, y, 1.6), (x + .13, y, 2.94), (x + .30, y, 3.10), (tip_.x - .06, y, 3.10), (tip_.x + .085, y, 2.90), (tip_.x, y, 2.80)], .016, round_=0)


def make():
    crane()
    stillage()
    empties()
    rack()
    paving(-1.18, 1.18, -5.45, 1.55, top=.05, size=.8, border=.24)
    fold()
