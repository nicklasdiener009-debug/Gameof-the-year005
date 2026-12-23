"""Weaving shed at Star: a pattern-card drum on a gantry before the loom, spare warp beams along the east wall,
dye vats along the west, a pick-counting bell, a star rose in the south gable. Walls x +-2.43, gable y -3.6."""
from upgrades.kit import *


def make():
    y = -4.35
    # Geared: the card drum's gantry in the yard before the loom
    for x in (-1.38, 1.38):
        plinth(x, y, .34, .34, .35)
        beam("steel", (x, y, .35), (x, y, 4.75), .11)
        beam("iron_forged", (x, y, 3.2), (x, -3.6, 3.2), .07)
        beam("iron_forged", (x, y, 4.7), (x, -3.6, 4.7), .07)
    beam("steel", (-1.45, y, 4.75), (1.45, y, 4.75), .12)
    rod("steel", (-1.38, y, 4.05), (1.38, y, 4.05), .045)
    wheel((1.56, y, 4.05), .3, .06, turn=Y90)
    rod("steel", (1.36, y, 4.05), (1.58, y, 4.05), .04)
    lathe("oak_dark", [(0, 0), (.36, 0), (.36, 1.5), (0, 1.5)], (-.75, y, 4.05), Y90, sides=8)
    for x in (-.77, .77):
        ring("brass", (x, y, 4.05), .39, .035, Y90)
    for i in range(8):           # punched cards on the drum
        a = pi / 4 * i + pi / 8
        with placed((0, y, 4.05), turned(a)):
            box("linen", (1.3, .25, .02), (0, 0, .345), edge=.003)
            for k in range(7):
                box("iron_cast", (.05, .05, .012), (-.48 + k * .16, .06 * ((k * 3 + i) % 3 - 1), .357), edge=0)
    for side, dy in ((-1, -.38), (1, .38)):        # the loop of cards hanging from it
        for k in range(5):
            box("linen", (1.3, .025, .2), (0, y + dy, 3.87 - k * .22), edge=.004)
            for x in (-.5, 0, .3):
                box("iron_cast", (.05, .03, .05), (x + .1 * (k % 2), y + dy, 3.87 - k * .22), edge=0)
        for x in (-.6, .6):
            rod("rope", (x, y + dy, 4.05), (x, y + dy, 2.98), .01)
    rod("oak", (-.7, y - .38, 2.98), (.7, y - .38, 2.98), .03)
    rod("oak", (-.7, y + .38, 2.98), (.7, y + .38, 2.98), .03)
    for k in range(5):
        rod("rope", (-.4 + k * .2, y + .05, 4.75), (-.4 + k * .2, -3.6, 5.05), .008)
    # spare warp beams, wound, in iron racks along the east wall
    for by in (1.55, 4.45):
        plinth(3.3, by, .9, .3, .3)
        for dx in (-.34, .34):
            beam("steel", (3.3 + dx, by, .3), (3.3 + dx * .5, by, 2.55), .07)
        for z in (.85, 1.65, 2.45):
            beam("iron_forged", (2.4, by, z), (3.66, by, z), .06)
    for (x, z), yarn in zip(((3.3, 1.08), (3.3, 1.88), (3.3, 2.68)), ("wool", BLUE, "linen")):
        rod("oak", (x, 1.45, z), (x, 4.55, z), .06)
        lathe(yarn, [(0, 0), (.24, 0), (.24, 2.6), (0, 2.6)], (x, 1.7, z), turned(-pi / 2), sides=24)
        for yy in (1.68, 4.32):
            lathe("oak_dark", [(0, 0), (.3, 0), (.3, .06), (0, .06)], (x, yy, z), turned(-pi / 2), sides=20)
    # Pumped: two copper dye vats along the west wall, fed by bronze pipes
    for vy in (1.9, 3.85):
        plinth(-3.3, vy, 1.25, 1.25, .45)
        lathe("copper", [(0, .45), (.62, .45), (.7, 1.35), (.73, 1.4), (.64, 1.4), (.58, .6), (0, .6)], (-3.3, vy, 0), sides=32)
        lathe(BLUE, [(0, 1.22), (.63, 1.22), (0, 1.23)], (-3.3, vy, 0), sides=32)
        pipe([(-3.95, vy, 1.0), (-4.3, vy, 1.0)], .07)
        pipe([(-2.43, vy, 2.3), (-3.3, vy, 2.3), (-3.3, vy, 1.85)], .06)
        valve((-2.85, vy - .15, 2.3), .12)
    pipe([(-4.3, 1.9, 1.0), (-4.3, 3.85, 1.0), (-4.3, 4.7, 1.0), (-4.3, 4.7, .05)], .09)
    # Striking: the pick bell on the gantry, and its hammer
    rod("iron_forged", (0, y, 4.81), (0, y, 5.25), .03)
    beam("brass", (0, y, 5.22), (0, y - .34, 5.22), .06)
    bell(0, y - .34, 5.2, .2)
    striker((-.42, y - .34, 4.81), (-.27, y - .34, 4.92), .07)
    rod("iron_forged", (-.42, y - .34, 4.81), (-.42, y, 4.77), .03)
    # Star: the rose in the gable, gilt bargeboards, lamps of glass on the gantry
    dial(0, -3.68, 5.75, .46)
    for s in (-1, 1):
        rod("brass", (0, -3.66, 6.83), (s * 2.86, -3.66, 3.4), .045)
        glow(s * 1.38, y, 4.98, .14)
    motif(-1.38, y - .09, 3.3, .2)
    # enamel roof bands, lit lucarnes, gilt verges, a great gilt shuttle on the ridge and a rose in the gable
    z = lambda x: 6.70 - 1.19 * abs(x)
    for s in (-1, 1):
        for a, b in ((-3.4, -.7), (-.35, 2.35), (2.7, 5.4)):
            panel([(s * 2.75, a, z(2.75)), (s * 2.75, b, z(2.75)), (s * 2.05, b, z(2.05)), (s * 2.05, a, z(2.05))], -.07, .17, .08, 2)
        gilt((0, -3.68, 6.8), (s * 2.86, -3.68, 3.36), .12)
        for yy in (-2.0, 0.0, 2.0, 4.0):
            window((s * 1.97, yy, 4.95), .48, .8, turned(rad(90), 0, rad(s * 90)))
    half = [(0, -1.75), (.2, -1.2), (.33, -.5), (.33, .5), (.2, 1.2), (0, 1.75)]
    hull = half + [(-x, y) for x, y in half[-2:0:-1]]
    plate("brass", hull, .2, (0, -1.6, 6.84), None, edge=.04)
    plate(BLUE, [(x * .55, y * .55) for x, y in hull], .06, (0, -1.6, 6.95), None, edge=.01)
    sunburst((0, -3.64, 5.75), .95, lens=.05, rays=16)
