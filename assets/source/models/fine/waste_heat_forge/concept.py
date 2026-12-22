"""Rough concept, Waste-Heat Forge, 7 x 7, 6 high: built against a burning furnace in the east. A great flue collar
takes its heat over a swan neck into the forge hood; the shaft from the west lifts a tilt hammer."""
from kit import *

SOOT = [((.9, 1.2, 1.8), 1.8, .8), ((3.3, .6, 2.6), 1.3, .6), ((1.1, 1.3, 5.2), 1.0, .9)]


def make():
    # the collar: a wide iron flange on a stone pier, flat against the neighbour at x 3.5
    cy, cz = .6, 2.6
    for k in range(6):
        for y in (-.75, 0, .75):
            box("stone_cut", (.7, .74, .265), (3.1, cy + y, .14 + .27 * k), edge=.02)
    tube("iron_cast", (3.3, cy, cz), (3.5, cy, cz), 1.25, .78, sides=64)
    tube("iron_forged", (3.18, cy, cz), (3.32, cy, cz), 1.0, .72, sides=64)
    for i in range(16):
        a = 2 * pi * i / 16
        nut((3.3, cy + 1.1 * math.cos(a), cz + 1.1 * math.sin(a)), towards((-1, 0, 0)), .09)
    rod("hot", (3.42, cy, cz), (3.46, cy, cz), .77)
    # the swan neck: copper flue from the collar up and over, down into the hood
    path = [(3.25, cy, cz), (2.8, cy, 2.75), (2.4, .75, 3.5), (1.9, .95, 4.05), (1.35, 1.15, 3.95), (1.05, 1.25, 3.4), (1.0, 1.3, 2.8)]
    sweep("copper_old", path, .5, round_=14)
    for i in range(1, len(path) - 1):
        p, d = V(path[i]), (V(path[i + 1]) - V(path[i - 1])).normalized()
        tube("iron_forged", p - d * .06, p + d * .06, .58, .49, sides=48)
    # the hood over the hearth, and a thin chimney out of it
    lathe("iron_forged", [(1.15, 2.1), (1.17, 2.18), (.62, 2.9), (.45, 3.05), (0, 3.08)], (1.0, 1.3, 0), sides=8, edge=.01)
    lathe("brick_laid", [(.3, 2.8), (.2, 5.3), (.28, 5.4), (.28, 5.52), (.15, 5.55), (.15, 5.4)], (-.4, 2.75, 0), sides=8, edge=.012)
    mark("smoke_1", (-.4, 2.75, 5.6))
    # the forge hearth: round brick drum with a fire bed, under the hood
    round_wall("brick_laid", lambda t: (1.0, 1.05 * t), 9, 20, (1.0, 1.3, 0), deep=.25)
    lathe("stone_cut", [(.72, 1.05), (1.06, 1.05), (1.06, 1.17), (.75, 1.17), (.72, 1.05)], (1.0, 1.3, 0), sides=20, edge=.015)
    lathe("fire", [(0, 1.14), (.6, 1.08), (.74, 1.06)], (1.0, 1.3, 0), sides=20)
    for i in range(3):
        a = math.radians(200 + 70 * i)
        x, y = 1.0 + 1.08 * math.cos(a), 1.3 + 1.08 * math.sin(a)
        rod("iron_forged", (x, y, 1.15), (x, y, 2.15), .035)
    mark("fire_1", (1.0, 1.3, 1.4))
    # anvil on its stump in the way of the goods
    lathe("oak_dark", [(0, 0), (.46, 0), (.4, .7), (0, .7)], (0, -.9, 0), sides=14, edge=.02)
    plate("iron_cast", [(-.34, .7), (.34, .7), (.22, .8), (.18, .9), (.36, .98), (.62, 1.03), (.34, 1.06), (-.38, 1.06), (-.38, .96), (-.18, .9), (-.22, .8)],
          .34, (0, -.9, 0), X90, edge=.015)
    for s in (-1, 1):
        for k in range(7):
            y = s * (1.55 + .3 * k) if s < 0 else 2.0 + .2 * k
            rod("iron_forged", (-.45, y, .93), (.45, y, .93), .065, sides=16)
        for x in (-.5, .5):
            a, b = (-3.45, -1.45) if s < 0 else (1.9, 3.45)
            beam("oak_dark", (x if s < 0 else x - .25, a, .84), (x if s < 0 else x - .25, b, .84), .09, .15)
            for y in (a + .15, b - .15):
                beam("oak_dark", (x if s < 0 else x - .25, y, 0), (x if s < 0 else x - .25, y, .8), .12)
    # tilt hammer from the west: A-frame pivot, long helve, pin wheel on the shaft
    for y in (-1.3, -.5):
        for x in (-1.75, -.95):
            beam("oak", (x, y, 0), (-1.35, y, 1.85), .16, edge=.015)
        beam("oak", (-1.6, y, .7), (-1.1, y, .7), .1)
    rod("iron_forged", (-1.35, -1.4, 1.75), (-1.35, -.4, 1.75), .06)
    beam("oak_dark", (-2.45, -.9, 1.62), (0, -.9, 2.0), .17, .2, edge=.02)
    for x in (-2.1, -1.35, -.35):
        z = 1.62 + (x + 2.45) * .155
        box("iron_forged", (.09, .24, .28), (x, -.9, z), turned(0, -.154, 0))
    plate("iron_forged", [(-.2, -.24), (.2, -.24), (.14, .18), (-.14, .18)], .3, (0, -.9, 1.76), X90, edge=.02)
    rod("iron_forged", (-3.5, -.9, 1.0), (-2.6, -.9, 1.0), .055)
    gear("bronze", 24, .022, .14, (-2.75, -.9, 1.0), Y90, spokes=6)
    for i in range(4):
        a = pi / 4 + i * pi / 2
        rod("steel", (-2.75, -.9, 1.0), (-2.45, -.9 + 0, 1.0 + .001), .001)
        beam("iron_forged", (-2.45, -.9, 1.0), (-2.45, -.9 + .52 * math.cos(a), 1.0 + .52 * math.sin(a)), .09)
    rod("iron_forged", (-2.8, -.9, 1.0), (-2.4, -.9, 1.0), .09)
    for y in (-1.25, -.55):
        beam("oak", (-3.1, y, 0), (-3.1, -.9, 1.0), .13)
        beam("oak", (-2.95, y, 0), (-3.1, -.9, 1.0), .1)
    # tool rail at the back
    for x in (-2.6, -.9):
        beam("oak", (x, 2.2, 0), (x, 2.2, 2.3), .15)
    beam("iron_forged", (-2.75, 2.2, 2.2), (-.75, 2.2, 2.2), .07)
    for x in (-2.35, -1.95, -1.55, -1.15):
        rod("iron_forged", (x, 2.12, 2.2), (x, 2.12, 1.35), .022)
        box("iron_forged", (.2, .07, .1), (x, 2.12, 1.32))
    # the back wall: the smithy's stone gable with a pointed window, buttresses, and the chimney standing on it
    flat_wall("stone_cut", 5.4, 2.8, .4, .28, .62, (-.4, 2.75, 0), keep=lambda x, z: abs(x + 1.3) > .5 or not .9 < z < 2.3, edge=.015)
    pointed_stones("stone_cut", 1.0, 1.75, .2, .46, (-1.7, 2.75, 0), stones=5)
    for x in (-3.1, -.4, 2.3):
        for k, d in enumerate((.6, .5, .4, .3)):
            box("stone_cut", (.34, d, .68), (x, 2.55 - d / 2, .34 + .7 * k), edge=.02)
    beam("slate", (-3.15, 2.75, 2.86), (2.35, 2.75, 2.86), .52, .1)
