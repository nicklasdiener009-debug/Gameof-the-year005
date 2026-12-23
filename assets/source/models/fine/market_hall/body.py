"""Market hall, 16 x 12 x 13 m. x east, y north, z up. An open ground floor of stone piers and pointed arches, above it
one storey of timber frame that juts out, a tiled roof with four dormers, a slim bell tower, a clock with one hand in a
gable to the south. Under the arches the great scale: a bronze balance that the shaft rocks; the belt from the south
brings goods to its western pan, coins run down a bronze chute by the eastern one."""
import math
import random

from mathutils import Vector as V

from farmfar.yard import bucket
from parts.house import *
from parts.machine import SHAFT, belt_in, shaft

XS, YS = (-7.3, -4.38, -1.46, 1.46, 4.38, 7.3), (-5.5, -1.85, 1.85, 5.5)
FLOOR, SPRING, SHARP = .15, 2.20, .66
UP, EAVES, PITCH = 3.65, 6.20, 38          # floor of the storey, its top, the roof
W, D = 7.60, 5.90                           # half of the storey
SY, PIVOT, ARM = 1.45, 3.20, 2.05           # the scale: its place north of the shaft, its beam


def pier(x, y):
    box("stone_cut", (.74, .74, .30), (x, y, FLOOR + .15), edge=.025, rounds=1)
    n = 7
    for k in range(n):
        a, b = FLOOR + .30 + (SPRING - FLOOR - .30) * k / n, FLOOR + .30 + (SPRING - FLOOR - .30) * (k + 1) / n
        box("stone_cut", (.56, .56, b - a - .006), (x, y, (a + b) / 2), turned(0, 0, 0), edge=.014, rounds=1)
    box("stone_cut", (.70, .70, .14), (x, y, SPRING + .05), edge=.020, rounds=1)
    box("stone_cut", (.58, .58, UP - SPRING - .12 - .20), (x, y, (SPRING + .12 + UP - .20) / 2), edge=.010, rounds=1)


def arcade():
    paving(-7.9, 7.9, -6.2, 6.2, top=FLOOR, size=.95, seed=3)
    outer = [(x, y) for x in XS for y in YS if x in (XS[0], XS[-1]) or y in (YS[0], YS[-1])]
    for x, y in outer:
        pier(x, y)
    for y in (YS[0], YS[-1]):
        for a, b in zip(XS, XS[1:]):
            pointed_stones("stone_cut", b - a - .56, SPRING + .08, .28, .50, ((a + b) / 2, y, 0), sharp=SHARP, stones=7, joint=.008, edge=.012)
    for x in (XS[0], XS[-1]):
        for a, b in zip(YS, YS[1:]):
            pointed_stones("stone_cut", b - a - .56, SPRING + .08, .28, .50, (x, (a + b) / 2, 0), turned(0, 0, pi / 2), sharp=SHARP, stones=7, joint=.008, edge=.012)
    for y in (-5.5, -1.85, 1.85, 5.5):                      # the floor of the storey rests on these
        beam("oak", (-7.6, y, UP - .10), (7.6, y, UP - .10), .24, .28, edge=.012)
    for i in range(25):
        x = -7.5 + i * .625
        beam("oak", (x, -D, UP + .10), (x, D, UP + .10), .11, .14, edge=.006)
    planks(-W, W, -D, D, UP + .22, .05, .30, "x", nails=False)
    for y in (-5.5, 5.5):                                   # braces carry the jetty
        for x in XS:
            beam("oak", (x, y + math.copysign(.29, y), UP - .75), (x, math.copysign(D - .06, y), UP + .02), .14, .12, edge=.008)


def window(plane, x, low, wide, high):
    """A pointed leaded window: a dark pane, a lattice of lead, a sill."""
    with placed(turn=plane):
        spring = low + high - tip(wide, 0, .8)
        line = [(-wide / 2, low), (wide / 2, low)] + pointed(wide, spring, 8, .8)[::-1]
        plate("iron_forged", [(px + x, z) for px, z in line], .03, (0, 0, .075), edge=0)
        for k in range(-3, 4):
            px = x + k * wide / 7
            box("bronze", (.008, spring - low + .18, .008), (px, (spring + low + .18) / 2, .095), edge=0)
        for k in range(1, int(high / .16)):
            box("bronze", (wide * (.96 if low + .16 * k < spring else .55), .008, .008), (x, low + .16 * k, .097), edge=0)
        pointed_frame_flat("oak", wide + .16, low, spring, .085, .09, x, .8) if False else None
        sweep("oak", [(px + x, z, .09) for px, z in [(-wide / 2, low)] + pointed(wide, spring, 8, .8) + [(wide / 2, low)]], rect(.06, .06))
        box("oak", (wide + .24, .08, .14), (x, low - .03, .08), edge=.008, rounds=1)


def storey():
    high = EAVES - UP - .22
    sides = ((turned(), (0, -D), 2 * W, 8), (turned(0, 0, pi), (0, D), 2 * W, 8), (turned(0, 0, pi / 2), (W, 0), 2 * D, 6), (turned(0, 0, -pi / 2), (-W, 0), 2 * D, 6))
    for turn, (x, y), wide, n in sides:
        plane = Matrix.Translation((x, y, UP + .22)) @ turn @ X90
        filled(wide, high, plane, "lime", posts=n, arch=False, timber_=.18, deep=.20)
        with placed(turn=plane):
            for h in (.05, .72, high - .07):
                box("oak", (wide + .2, .14, .24), (0, h, 0), edge=.010, rounds=1)
        for i in range(n):
            m = -wide / 2 + wide / n * (i + .5)
            if i % 2 == 0 or n == 6 and i == 3:
                window(plane, m, .86, .72, 1.28)
            else:                                           # crossed braces
                with placed(turn=plane):
                    for s in (-1, 1):
                        beam("oak", (m - s * (wide / n / 2 - .1), .80, .02), (m + s * (wide / n / 2 - .1), high - .14, .02), .10, .17, edge=.006)
            with placed(turn=plane):                        # small blind arches in the breast of the wall
                pointed_frame_flat("oak", wide / n - .22, .11, .18, .07, .17, m, .6)


def roofs():
    ridge = gable_roof("tile", 2 * W, 2 * D, EAVES, PITCH, over=.40, ends=.30, rafters=False, most=15000)
    t = math.tan(math.radians(PITCH))
    for x, face in ((-W, -1), (W, 1)):
        gable(x, 2 * D, EAVES, PITCH, face, surface="oak", each=.24)
        for z in (7.0, 8.2):
            beam("oak", (x + face * .08, -(ridge - z) / t + .1, z), (x + face * .08, (ridge - z) / t - .1, z), .10, .16, edge=.008)
        window(Matrix.Translation((x + face * .09, 0, 7.05)) @ turned(0, 0, face * pi / 2) @ X90, 0, 0, .8, 1.10)
    for x in (-4.6, 4.6):                                   # four dormers
        for s in (-1, 1):
            y = s * 3.95
            z = ridge - abs(y) * t
            plane = Matrix.Translation((x, y + s * .30, z - .05)) @ turned(0, 0, 0 if s < 0 else pi) @ X90
            with placed(turn=plane):
                plate("lime", [(-.55, 0), (.55, 0), (.55, .70), (0, 1.18), (-.55, .70)], .10, (0, 0, -.06), edge=0)
                for px in (-.56, .56):
                    box("oak", (.12, .80, .14), (px, .36, 0), edge=.008, rounds=1)
                for side in (-1, 1):
                    beam("oak_dark", (side * .72, .56, .12), (0, 1.29, .12), .06, .15, edge=.008)
            window(plane, 0, .12, .52, .78)
            for side in (-1, 1):                            # its two little slopes
                a, b = V((x + side * .72, y + s * .48, z + .50)), V((x, y + s * .48, z + 1.24))
                back = V((0, -s * 1.55, 0))
                sheet("tile_clay", [a, b, b + back, a + back], [(0, 1, 2, 3)] if side * s > 0 else [(3, 2, 1, 0)])
            half_round("tile_clay", (x, y - s * 1.05, z + 1.26), (x, y + s * .50, z + 1.26))


def clock():
    y, z = -D - .25, 7.35
    with placed((0, y, 0), X90):
        plate("lime", [(-1.45, UP + 2.45), (1.45, UP + 2.45), (1.45, 7.55), (0, 8.75), (-1.45, 7.55)], .10, (0, 0, -.06), edge=0)
    for px in (-1.45, 1.45):
        beam("oak", (px, y - .02, EAVES - .2), (px, y - .02, 7.60), .16, .16, edge=.010)
        beam("oak", (px, y, EAVES - .9), (px, -D + .05, EAVES - .1), .14, .12, edge=.008)
    for s in (-1, 1):
        beam("oak_dark", (s * 1.75, y - .12, 7.34), (0, y - .12, 8.90), .07, .22, edge=.010)
        sheet("tile_clay", [(s * 1.75, y - .18, 7.44), (0, y - .18, 9.00), (0, -3.3, 9.00), (s * 1.75, -3.3, 7.44)], [(0, 1, 2, 3)] if s < 0 else [(3, 2, 1, 0)])
    half_round("tile_clay", (0, -3.3, 9.02), (0, y - .2, 9.02))
    face = towards((0, -1, 0))
    lathe("stone_cut", [(0, -.02), (.92, -.02), (.92, .05), (.80, .07), (.78, .02), (0, .02)], (0, y - .03, z), face, sides=48)
    lathe("bronze", [(.64, .02), (.74, .02), (.74, .05), (.64, .05)], (0, y - .03, z), face, sides=48)
    for k in range(12):
        a = 2 * pi * k / 12
        box("bronze", (.05, .02, .16 if k % 3 == 0 else .10), (.55 * math.sin(a), y - .07, z + .55 * math.cos(a)), turned(0, a, 0), edge=.004)
    with moving("clock_hand", (0, y - .10, z), motion="level", axis="y", amplitude=360):
        plate("iron_forged", [(-.022, -.16), (.022, -.16), (.014, .42), (.050, .47), (0, .60), (-.050, .47), (-.014, .42)], .016, turn=X90, edge=.003)
        lathe("bronze", [(0, -.01), (.07, 0), (.04, .04), (0, .045)], (0, 0, 0), face, sides=20)


def tower():
    ridge = EAVES + D * math.tan(math.radians(PITCH))
    for x in (-.42, .42):
        for y in (-.42, .42):
            beam("oak", (x, y, ridge - .55), (x, y, 11.45), .11, .11, edge=.008)
    for z in (ridge + .05, 11.40):
        for a, b in (((-.5, -.42), (.5, -.42)), ((-.5, .42), (.5, .42)), ((-.42, -.5), (-.42, .5)), ((.42, -.5), (.42, .5))):
            beam("oak", (*a, z), (*b, z), .10, .12, edge=.008)
    for turn in (0, pi / 2, pi, -pi / 2):
        with placed((0, 0, 0), turned(0, 0, turn)):
            with placed((0, -.44, 0), X90):
                pointed_frame_flat("oak", .74, ridge + .1, 11.0, .07, .06, 0, .8)
    lathe("oak_dark", [(.80, 11.45), (.82, 11.49), (.07, 11.92), (0, 11.94)], sides=4, start=pi / 4, end=pi / 4 + 2 * pi, edge=.006)
    lathe("bronze", [(0, 11.91), (.06, 11.95), (.02, 11.98), (0, 12.0)], sides=12)
    beam("iron_forged", (-.44, 0, 11.30), (.44, 0, 11.30), .05, .05, edge=.004)
    with placed((0, 0, 11.30)):
        lathe("bronze", [(.04, 0), (.12, -.04), (.16, -.14), (.20, -.33), (.27, -.42), (.25, -.44), (.18, -.33), (.13, -.15), (.09, -.07), (.02, -.05)], sides=28)


def scale():
    for x in (-.42, .42):                                   # the post: two stout oak cheeks on a stone
        post(x, SY + .30, FLOOR, PIVOT + .15, .16, stone=.22)
        post(x, SY - .30, FLOOR, PIVOT + .15, .16, stone=.22)
    for y in (SY - .30, SY + .30):
        tie("oak", (-.62, y, PIVOT + .25), (.62, y, PIVOT + .25), .14, .18)
    rod("steel", (0, -.12, PIVOT), (0, SY + .42, PIVOT), .040, 16)
    post(0, -.28, FLOOR, PIVOT + .12, .14, stone=.20)
    with moving("scale_beam", (0, SY, PIVOT), rock=1):
        for s in (-1, 1):
            sweep("bronze", [(s * ARM * i / 8, 0, .05 * math.sin(pi * i / 8) + .0) for i in range(9)], rect(.07, .09))
            lathe("bronze", [(0, -.06), (.08, -.04), (.08, .04), (0, .06)], (s * ARM, 0, 0), X90, sides=24)
            sweep("bronze", [(s * ARM * t, 0, .34 * (1 - t) + .02) for t in (0, .25, .5, .75, 1)], circle(.016, 8))
        beam("bronze", (0, 0, -.05), (0, 0, .34), .10, .08, edge=.008)      # ends below the floor over it
        lathe("bronze", [(0, .33), (.07, .36), (.03, .42), (0, .46)], sides=16)
        beam("iron_forged", (0, -SY, 0), (.56, -SY, 0), .06, .09, edge=.006)      # the lever over the shaft
        rod("steel", (.50, -SY - .08, 0), (.50, -SY + .08, 0), .022, 10)
    for side, name in ((-1, "pan_west"), (1, "pan_east")):
        x = side * ARM
        with moving(name, (x, SY, PIVOT), pan=x):
            for k in range(3):
                a = 2 * pi * k / 3 + pi / 2
                sweep("iron_forged", [(0, 0, -.05), (.56 * math.cos(a), .56 * math.sin(a), -1.85)], circle(.010, 6))
            lathe("bronze", [(0, -2.02), (.45, -1.99), (.58, -1.88), (.61, -1.85), (.57, -1.84), (.43, -1.95), (0, -1.975)], sides=40)
            if side < 0:
                sack((0, 0, -1.975), .46, .5, "linen", seed=4)
            else:
                for k, (dx, dy, h) in enumerate(((-.18, -.05, 0), (.14, .10, 0), (0, -.02, .16))):
                    lathe("iron_forged", [(0, 0), (.10, 0), (.11, .02), (.11, .14), (.05, .16), (.02, .20), (0, .20)], (dx, dy, -1.975 + h), sides=18)
    with moving("main_shaft", (0, 0, SHAFT), spin="x", ratio=-1.0):
        shaft(8.0, (-7.3, -3.65, -.4, 1.2, 3.65, 7.3))
        for s in (-1, 1):                                   # the crank
            lathe("iron_forged", [(0, -.03), (.17, -.03), (.17, .03), (0, .03)], (.50 + s * .09, 0, 0), Y90, sides=28)
        rod("steel", (.40, .12, 0), (.60, .12, 0), .024, 12)
    for x in (-3.65, -.4, 1.2, 3.65):                       # stands of the shaft
        box("stone_cut", (.40, .50, .16), (x, 0, FLOOR + .08), edge=.012, rounds=1)
        for s in (-1, 1):
            beam("oak", (x, s * .19, FLOOR + .16), (x, s * .08, SHAFT - .02), .11, .09, edge=.008)
        box("oak", (.14, .28, .09), (x, 0, SHAFT - .095), edge=.008, rounds=1)
    with moving("crank_rod", (.50, .12, SHAFT), rod=1):
        beam("iron_forged", (0, 0, 0), (0, -.12, PIVOT - SHAFT), .035, .05, edge=.004)


def goods_way():
    belt_in("belt_in_1", 0, -6.5, .85)
    # a bench from the belt, then a slide to the western pan
    for y in (-4.6, -3.2, -1.8, -.5):
        for x in (-.28, .28):
            beam("oak", (x, y, FLOOR), (x, y, .96), .09, .09, edge=.006)
    planks(-.30, .30, -5.65, -.40, 1.0, .05, .24, "y")
    beam("oak", (-.15, -.45, .97), (-1.60, SY - .30, 1.42), .50, .05, edge=.004)
    for k, y in enumerate((-4.6, -3.1, -1.9)):
        crate((0, y, 1.0), (.42, .40, .32), .1 * k, seed=k) if k != 1 else sack((0, y, 1.0), .42, .3, "linen", seed=9)
    # coins run down a chute into an iron-bound chest beside the eastern pan
    beam("bronze", (2.75, SY - .15, 1.62), (3.35, SY - .85, .80), .22, .03, edge=.004)
    for s in (-1, 1):
        beam("bronze", (2.75 + s * .09, SY - .15 + s * .06, 1.68), (3.35 + s * .09, SY - .85 + s * .06, .86), .02, .09, edge=.002)
    beam("oak", (2.90, SY - .30, FLOOR), (2.90, SY - .30, 1.35), .09, .09, edge=.006)
    crate((3.42, SY - .95, FLOOR), (.70, .52, .55), .0, seed=12, lid=False)
    d = random.Random(2)
    for k in range(70):
        lathe("bronze", [(0, 0), (.028, 0), (.028, .006), (0, .006)], (3.42 + d.uniform(-.24, .24), SY - .95 + d.uniform(-.16, .16), FLOOR + .50 + d.uniform(0, .05)), turned(d.uniform(-.4, .4), d.uniform(-.4, .4)), sides=10)


def stall(x, y, turn, seed):
    """A market stall with its goods under an awning of linen."""
    d = random.Random(seed)
    with placed((x, y, FLOOR), turned(0, 0, turn)):
        for px in (-1.05, 1.05):
            for py, h in ((-.50, 1.95), (.50, 2.35)):
                beam("oak", (px, py, 0), (px, py, h), .08, .08, edge=.005)
        planks(-1.10, 1.10, -.45, .15, .86, .05, .16, "x")
        for px in (-1.0, 1.0):
            beam("oak", (px, -.45, .80), (px, .50, .80), .06, .08, edge=.004)
        n = 14
        for i in range(n):                                  # the awning, sagging between its rails, with a pointed edge
            a, b = -1.18 + 2.36 * i / n, -1.18 + 2.36 * (i + 1) / n
            pts = [(a, -.72, 1.86), (b, -.72, 1.86), (b, 0, 2.08), (a, 0, 2.08), (b, .55, 2.38), (a, .55, 2.38), ((a + b) / 2, -.73, 1.70)]
            sheet("linen", pts, [(0, 1, 2, 3), (3, 2, 4, 5), (0, 6, 1)])
        for i, px in enumerate((-.75, -.15, .50)):
            kind = (seed + i) % 4
            if kind == 0:
                basket((px, -.16, .86), .22, .18)
                for _ in range(14):
                    lathe("straw", [(0, -.045), (.040, -.02), (.042, .02), (0, .05)], (px + d.uniform(-.12, .12), -.16 + d.uniform(-.12, .12), 1.05 + d.uniform(0, .05)), sides=10)
            elif kind == 1:
                for k in range(4):
                    lathe("linen", [(0, 0), (.075, 0), (.075, .46), (0, .46)], (px - .23 + .0, -.30 + k * .12 - .0, .93 + .0), Y90, sides=14, edge=.008)
            elif kind == 2:
                for k in range(3):
                    lathe("brick_laid", [(0, 0), (.07, 0), (.11, .08), (.10, .16), (.05, .21), (.06, .25), (.045, .25), (0, .22)], (px + (k - 1) * .17, -.14 + .08 * (k % 2), .86), sides=18, edge=.003)
            else:
                crate((px, -.15, .86), (.40, .36, .24), .06, seed=seed + i, lid=False)
                for k in range(8):
                    beam("iron_forged", (px - .15 + k * .042, -.28, 1.06), (px - .10 + k * .030, .0, 1.12), .022, .022, edge=.002)
        sack((-.60, .15, 0), .5, .2, "linen", seed=seed)
        barrel((.75, .12, 0), .22, .58)


def life():
    stall(-5.4, -3.7, 0, 1)
    stall(5.4, -3.7, 0, 2)
    stall(-5.4, 3.8, pi, 3)
    stall(5.4, 3.8, pi, 4)
    stall(1.9, 4.2, pi, 6)
    stall(-1.9, 4.2, pi, 7)
    d = random.Random(31)
    for x, y in ((-6.6, -1.0), (-6.5, .9), (6.5, -.9), (6.4, 1.1), (-2.9, -4.9), (3.0, -4.8), (4.4, .9)):
        for k in range(3):
            px, py = x + d.uniform(-.35, .35), y + d.uniform(-.35, .35) + (k - 1) * .5
            if abs(py) < .35:
                py = math.copysign(.6, py or 1)
            if k == 0:
                barrel((px, py, FLOOR), .28, .78)
            elif k == 1:
                crate((px, py, FLOOR), (.66, .52, .46), d.random(), seed=k)
            else:
                sack((px, py, FLOOR), .55, d.random() * 6, "linen", seed=int(d.random() * 99))
    bucket(2.2, -2.6, FLOOR)
    for x in (-3.65, 0, 3.65):
        for y in (-3.6, 3.6):
            lantern((x, y, 2.55), hang=.9, big=1.2)
    for x in (-4.38, 4.38):                                 # lamps on the front
        lantern((x, -5.95, 2.45), hang=.2)
        beam("iron_forged", (x, -5.75, 2.48), (x, -5.98, 2.50), .03, .02, edge=.002)


def make():
    arcade()
    storey()
    roofs()
    clock()
    tower()
    scale()
    goods_way()
    life()
