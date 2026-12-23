"""Rough concept, Tunnel Oven, 6 x 11, 5 high: a long low brick tunnel, goods ride through on rollers, a heat gauge."""
from kit import *

SOOT = [((0, -4.6, 2.6), 1.3, .7), ((0, 4.6, 2.6), 1.3, .7), ((.0, 3.6, 4.6), 1.2, .8)]
W = 1.0        # outer half width of the vault
SPRING = 1.55


def arch(by):
    return [(-W - by, 0)] + pointed(2 * (W + by), SPRING, 10, .72) + [(W + by, 0)]


def make():
    for s in (-1, 1):      # stone plinth and brick side walls
        with placed((s * 1.0, 0, 0), turned(0, 0, pi / 2)):
            flat_wall("stone_cut", 8.0, .8, .5, .27, .7, edge=.012)
        with placed((s * .98, 0, .8), turned(0, 0, pi / 2)):
            flat_wall("brick_laid", 8.0, .75, .36, .11, .34)
    top = pointed(2 * W, SPRING, 10, .72)
    inner = pointed(1.5, SPRING - .05, 10, .72)
    outline = top + inner[::-1]
    for i in range(16):    # the vault in rings
        plate("brick_laid", outline, .49, (0, -3.75 + i * .5, 0), X90, edge=.012)
    for i in range(9):     # iron buckstays with a tie rod over the crown
        y = -4.0 + i * 1.0
        line = [(x, y, z) for x, z in arch(.07)]
        sweep("iron_forged", line, rect(.09, .07), edge=.006)
        rod("iron_forged", (-W - .25, y, SPRING), (-W - .07, y, SPRING), .03)
        for x, z in (line[0][0::2], line[-1][0::2]):
            box("iron_forged", (.22, .22, .08), (x, y, .04))
    # carved portals at both ends
    for s in (-1, 1):
        with placed((0, s * 4.15, 0), turned(0, 0, 0 if s < 0 else pi)):
            for x in (-1.0, 1.0):
                for k in range(8):
                    box("stone_cut", (.5, .45, .238), (x, 0, .12 + .242 * k), edge=.018)
                lathe("slate", [(0, 2.65), (.3, 1.95 + .7 - .7), (0, 3.55)], (x, 0, -0.0), sides=4)
                lathe("stone_cut", [(.3, 1.93), (.22, 2.6), (0, 2.65)], (x, 0, 0), sides=8)
            pointed_stones("stone_cut", 1.5, SPRING - .05, .34, .4, stones=8, sharp=.72, edge=.015)
            plate("hot_red", [(-.72, 1.62)] + pointed(1.44, 1.63, 10, .72) + [(.72, 1.62)], .04, (0, .75, 0), X90)
    for k in range(33):    # rollers through, goods at z 1.0
        y = -5.35 + k * .334
        with moving("roller_%d" % k, (0, y, .93), spin="x", ratio=-2):
            rod("iron_forged", (-.55, 0, 0), (.55, 0, 0), .058, sides=16)
            for a in range(4):      # flats that show the turning
                c, d = .058 * math.cos(a * pi / 2), .058 * math.sin(a * pi / 2)
                rod("steel", (-.5, c, d), (.5, c, d), .008, sides=8)
    for x in (-.6, .6):
        beam("oak_dark", (x, -5.45, .84), (x, 5.45, .84), .09, .16)
        for y in (-5.3, -4.55, 4.55, 5.3):
            beam("oak_dark", (x, y, 0), (x, y, .8), .13)
    # fire boxes on the west: the row glows hotter towards the middle
    for y, glow in ((-2.5, "hot_red"), (-.5, "fire"), (1.5, "hot")):
        with placed((-1.22, y, 0), turned(0, 0, -pi / 2)):
            for x in (-.38, .38):
                box("brick_fire", (.16, .36, .66), (x, 0, .33), edge=.012)
            pointed_stones("brick_fire", .6, .66, .16, .36, stones=4)
            plate(glow, [(-.3, .1)] + pointed(.6, .66) + [(.3, .1)], .04, (0, .05, 0), X90)
            for x in (-.2, 0, .2):
                rod("iron_forged", (x, -.14, .1), (x, -.14, 1.05), .018)
            rod("iron_forged", (-.3, -.14, .55), (.3, -.14, .55), .022)
        tube("iron_forged", (-1.0, y, 1.9), (-1.22, y, 1.9), .13, .08)
        rod(glow, (-1.0, y, 1.9), (-1.14, y, 1.9), .08)
        mark("fire_%d" % (len([m for m in marks]) + 1), (-1.4, y, .5))
    # the chimney, a slim octagon at the north end, with a damper
    lathe("brick_laid", [(.52, 2.7), (.4, 3.1), (.3, 4.6), (.38, 4.68), (.38, 4.82), (.24, 4.85), (.24, 4.7)], (0, 3.4, 0), sides=8, edge=.012)
    for z in (3.2, 3.9, 4.5):
        lathe("iron_forged", [(.3 + (4.6 - z) * .067, z), (.34 + (4.6 - z) * .067, z + .06), (.3 + (4.55 - z) * .067, z + .08)], (0, 3.4, 0), sides=8)
    mark("smoke_1", (0, 3.4, 4.9))
    # the heat gauge: a tall brass dial on a post at the south-west corner, fed by a copper tube from the vault
    gx, gy = -2.05, -3.4
    box("stone_cut", (.6, .6, .35), (gx, gy, .17), edge=.04)
    beam("iron_forged", (gx, gy, .35), (gx, gy, 2.2), .11)
    with placed((gx, gy, 2.95), X90):
        lathe("brass", [(0, -.06), (.8, -.06), (.86, 0), (.8, .1), (.72, .1), (.72, .02), (0, .02)], sides=64)
        lathe("linen", [(.71, .03), (0, .035)], sides=64)
        for i in range(21):
            a = math.radians(220 - 13 * i)
            r0 = .52 if i % 5 == 0 else .6
            beam("iron_forged", (r0 * math.cos(a), r0 * math.sin(a), .045), (.69 * math.cos(a), .69 * math.sin(a), .045), .03 if i % 5 == 0 else .014, .01)
        sweep("hot_red", [(.46 * math.cos(a), .46 * math.sin(a), .045) for a in (math.radians(40 - 8 * i) for i in range(12))], rect(.09, .012))
        lathe("brass", [(.08, .1), (.06, .14), (0, .15)], sides=24)
    with moving("needle", (gx, gy, 2.95), swing="y", amount=40, ratio=1 / 3):
        a = math.radians(70)
        beam("iron_forged", (-.15 * math.cos(a), -.085, -.15 * math.sin(a)), (.6 * math.cos(a), -.085, .6 * math.sin(a)), .045, .02)
    sweep("copper", [(gx, gy, 2.18), (gx, gy + .5, 1.95), (-1.5, gy + .7, 2.2), (-.85, gy + .7, 2.45)], .035)
    # the drive: shaft from the west, two meshing wheels, the lower shaft runs in under the rollers
    with moving("shaft", (-2.1, .5, 1.5), spin="x", ratio=1):
        rod("iron_forged", (-.9, 0, 0), (.05, 0, 0), .05)
        gear("bronze", 24, .03, .08, turn=Y90, spokes=6)
    with moving("lower", (-2.1, .5, .6), spin="x", ratio=-2 / 3):
        gear("bronze", 36, .03, .08, turn=Y90, spokes=6, phase=pi / 36)
        rod("iron_forged", (-.1, 0, 0), (1.4, 0, 0), .04)
    for y in (.05, .95):
        beam("oak", (-2.25, y, 0), (-2.25, .5, 1.5), .11)
