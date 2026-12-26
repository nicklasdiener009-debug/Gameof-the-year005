"""The shaft through the nave, the king shaft, the line shaft with its three bevel drives and the vapour wheel, the heart."""
from workshops.shared import *
from boiling_vat.const import *
from boiling_vat.slim import slim



def pulley_and_bevel():
    bevel("iron_forged", 24, 24, .025, (0, 0, 0), (-1, 0, 0), (0, 0, 1), bore=.046)
    tube("oak", (1.77, 0, 0), (1.87, 0, 0), .11, .046, sides=28)
    for x in (1.76, 1.88):
        tube("iron_forged", (x - .008, 0, 0), (x + .008, 0, 0), .14, .047, sides=28)


def vapour_wheel(y):
    """A great toothed wheel with eight pitched copper vanes and pointed tracery: it draws the steam out of the nave."""
    R = 1.30
    with placed((0, y, 0), X90):
        for r0, r1, m, t in ((R - .09, R, "iron_forged", .07), (.52, .60, "oak_dark", .06)):
            tube(m, (0, 0, -t / 2), (0, 0, t / 2), r1, r0, sides=64)
        for k in range(48):
            a = 2 * pi * k / 48
            plate("bronze", [(R - .01, -.045), (R + .085, -.022), (R + .085, .022), (R - .01, .045)], .06, turn=turned(0, 0, a), edge=.004)
        lathe("iron_cast", [(.046, -.12), (.13, -.12), (.17, -.08), (.17, .08), (.13, .12), (.046, .12)], sides=24)
        lathe("brass", [(0, .11), (.09, .12), (.075, .17), (0, .20)], sides=16)
        for k in range(8):
            a = 2 * pi * k / 8
            with placed(turn=turned(0, 0, a)):
                beam("oak_dark", (.14, 0, 0), (R - .06, 0, 0), .085, .06, edge=.01)
                rivet((R - .045, 0, .035), None, .035, "brass")
                with placed((.88, .14, 0), turned(.55, 0, 0)):
                    plate("copper", [(-.25, -.11), (.30, -.17), (.33, .10), (-.23, .07)], .016, edge=.004)
            line = pointed(2 * R * math.sin(pi / 8) * .93, 0, 8, .8)
            high = max(q for _, q in line)
            with placed(turn=turned(0, 0, a + pi / 8 - pi / 2)):        # a pointed light between two spokes
                base = .60 * math.cos(pi / 8)
                forged([(q * (1 - .45 * h / high), base + h * (R - .09 - base) / high, 0) for q, h in line], (0, 0, 1), .045, .03)


def make():
    main_shaft(4.5, (-2.0, 1.2, 2.2), pulley_and_bevel)
    for x in (-2.0, 1.2, 2.2):
        inner_stand(x)
    with moving("king", (0, 0, 0), spin="z", ratio=-1.0):
        rod("iron_forged", (0, 0, SHAFT + .06), (0, 0, ZR - .06), .045, sides=10)
        bevel("iron_forged", 24, 24, .025, (0, 0, SHAFT), (0, 0, 1), (-1, 0, 0), gap=True, bore=.045)
        bevel("iron_forged", 24, 24, .025, (0, 0, ZR), (0, 0, -1), (0, 1, 0), bore=.045)
        for z in (2.7, 4.2):
            collar(0, 0, z, (0, 0, 1), .045, .03, .02)
    with moving("ridge", (0, 0, ZR), spin="y", ratio=-1.0):
        rod("iron_forged", (0, WHEEL_Y - .14, 0), (0, VATS[2] + 1.15, 0), .045, sides=10)
        bevel("iron_forged", 24, 24, .025, (0, 0, 0), (0, 1, 0), (0, 0, -1), gap=True, bore=.045)
        for i, y in enumerate(VATS):
            bevel("bronze", 12, CROWN[i], MOD, (0, y, 0), (0, SIDE[i], 0), (0, 0, -1), bore=.045)
        vapour_wheel(WHEEL_Y)
    for i, y in enumerate(VATS):        # the crown wheels, on the upright shafts
        with moving(f"crown_{i + 1}", (0, y, 0), spin="z", ratio=-SIDE[i] * 12 / CROWN[i]):
            bevel("oak_dark" if i else "iron_forged", CROWN[i], 12, MOD, (0, 0, ZR), (0, 0, -1), (0, SIDE[i], 0), gap=True, bore=.05)
            z, r = ZR - 6 * MOD, CROWN[i] * MOD / 2
            tube("iron_forged", (0, 0, z - .06), (0, 0, z + .04), .11, .05, sides=20)
            for k in range(6):
                a = 2 * pi * k / 6
                forged([(.08 * math.cos(a), .08 * math.sin(a), z - .05), (r * .5 * math.cos(a), r * .5 * math.sin(a), z - .09), ((r - .09) * math.cos(a), (r - .09) * math.sin(a), z - .02)],
                       (-math.sin(a), math.cos(a), 0), .04, .025)
    face = (-POST_X, POSTS_Y[0] - .12, 2.2)
    heart(face, pi / 2)
    mark("light_1", (-POST_X, POSTS_Y[0] - .45, 2.5))
    slim()
