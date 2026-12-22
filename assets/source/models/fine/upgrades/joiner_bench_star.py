"""Joiner's bench at Star: an iron gang saw on the east side, shavings drawn off by bronze ducts to a cyclone, mallet
bells and a measuring dial in the south gable, gilt bargeboards. Roof top z = 5.4 - .47 |x|, ends y +-4.8."""
from upgrades.kit import *


def make():
    # Geared: gang saw with its log carriage in the open yard south-east
    x, y = 3.78, -2.9
    for dx in (-.52, .52):
        plinth(x + dx, y, .26, .5, .3)
        beam("steel", (x + dx, y, .3), (x + dx, y, 3.05), .1, .16)
    for z in (.95, 2.95):
        box("iron_forged", (1.16, .18, .14), (x, y, z), edge=.01)
    for z in (1.3, 2.55):
        box("steel", (.92, .08, .1), (x, y - .1, z), edge=.006)
    for dx in (-.27, -.09, .09, .27):
        box("steel", (.02, .07, 1.2), (x + dx, y - .1, 1.92), edge=.003)
    wheel((x, y + .13, 3.32), .36)
    rod("steel", (x, y, 2.95), (x, y + .13, 3.32), .05)
    beam("steel", (x, y + .2, 3.55), (x + .12, y + .2, 2.95), .05)
    for dx in (-.34, .34):          # carriage rails and the log
        beam("iron_forged", (x + dx, y - 1.35, .7), (x + dx, y + 1.35, .7), .08)
        for dy in (-1.2, 1.2):
            beam("oak_dark", (x + dx, y + dy, .025), (x + dx, y + dy, .7), .09)
    for dy in (-1.0, -.4, .3, 1.15):
        box("oak_dark", (.76, .12, .06), (x, y + dy, .755))
    rod("bark", (x, y - 1.3, 1.0), (x, y - .16, 1.0), .27)
    for i in range(5):
        box("oak", (.1, 1.05, .46), (x - .22 + i * .11, y + .72, 1.0), edge=.008)
    # Pumped: bronze ducts draw the shavings from the hall to a copper cyclone in the north-west
    cx, cy = -3.95, 2.9
    plinth(cx, cy, .7, .7, .45)
    for dx in (-.25, .25):
        for dy in (-.25, .25):
            rod("iron_forged", (cx + dx, cy + dy, .45), (cx + dx, cy + dy, 1.55), .03)
    lathe("copper", [(0, 0), (.1, 0), (.47, .8), (.47, 1.75), (.3, 1.95), (0, 1.95)], (cx, cy, 1.1), sides=32)
    for z in (1.9, 2.82):
        ring("bronze", (cx, cy, z), .47, .03)
    pipe([(cx, cy, 3.0), (cx, cy, 3.62), (-2.85, cy, 3.62)], .15)
    pipe([(-2.85, cy, 3.62), (-2.85, -3.0, 3.62)], .15)
    for py in (-3.0, -.6, 2.0):
        rod("iron_forged", (-2.85, py, 3.62), (-2.85, py, 4.1), .025)
    for py in (-3.0, 2.0):
        pipe([(-2.85, py, 3.62), (-2.85, py - .2, 3.0), (-2.85, py - .3, 2.2)], .11)
        lathe("bronze", [(.3, 0), (.11, .35), (.09, .35), (.27, 0)], (-2.85, py - .3, 1.88), sides=20)
    valve((cx + .12, cy - .62, 2.35), .16)
    # a steam glue pot inside, fed from a little copper boiler
    plinth(-2.2, 3.5, .6, .6, .4)
    vessel(-2.2, 3.5, .4, .25, .8)
    pipe([(-2.2, 3.5, 1.2), (-2.2, 3.5, 1.55), (-1.55, 3.5, 1.55), (-1.55, 3.5, 1.05)], .045)
    lathe("iron_cast", [(0, 0), (.16, 0), (.2, .25), (.17, .25), (0, .05)], (-1.55, 3.5, .82), sides=16)
    rod("iron_forged", (-1.55, 3.5, .03), (-1.55, 3.5, .84), .04)
    # Striking: two bells in the south gable with their mallets
    for s in (-1, 1):
        x = s * 1.35
        rod("iron_forged", (x, -4.72, 4.2), (x, -4.72, 4.68), .025)
        bell(x, -4.72, 4.22, .2)
        beam("oak", (x, -4.72, 4.62), (s * .6, -4.72, 3.9), .06)
        striker((s * .65, -4.78, 3.96), (s * 1.06, -4.76, 3.94), .08)
    # Star: the measuring dial, gilt bargeboards, enamelled tool chest
    dial(0, -4.85, 4.55, .48)
    for s in (-1, 1):
        for y in (-4.83, 4.83):
            rod("brass", (0, y, 5.43), (s * 3.45, y, 3.81), .045)
        glow(s * 3.45, -4.83, 3.68, .09)
    plinth(2.45, 3.5, .75, 1.5, .25)
    box(BLUE, (.6, 1.35, 1.15), (2.45, 3.5, .82), edge=.02)
    for z in (.3, .82, 1.4):
        box("brass", (.64, 1.39, .05), (2.45, 3.5, z), edge=.006)
    for dy in (-.45, 0, .45):
        ball("brass", (2.12, 3.5 + dy, 1.1), .045)
    motif(2.45, 2.79, .9, .2)
    glow(2.45, 3.5, 1.58, .14)
    # enamel roof panels, gilt ridge and verges, and the great gilt saw blade with lit windows in the south gable
    z = lambda x: 5.4 - .47 * abs(x)
    for s in (-1, 1):
        for a, b in ((-4.5, -1.85), (1.85, 4.5)):
            panel([(s * 3.25, a, z(3.25)), (s * 3.25, b, z(3.25)), (s * .5, b, z(.5)), (s * .5, a, z(.5))], -.04, .2, .09, 1)
        panel([(s * 3.25, -1.55, z(3.25)), (s * 3.25, 1.55, z(3.25)), (s * 1.25, 1.55, z(1.25)), (s * 1.25, -1.55, z(1.25))], -.04, .2, .09, 1)
        for y in (-4.8, 4.8):
            gilt((0, y, 5.45), (s * 3.45, y, 3.83), .12)
        window((s * 2.0, -4.86, 3.9), .55, .8)
    gear("brass", 24, 1.74 / 24, .07, (0, -4.78, 4.98), X90, spokes=6, bore=.05)
    ring("brass", (0, -4.82, 4.98), .66, .045, X90)
    ball(GLASS, (0, -4.76, 4.98), .23, 24)
