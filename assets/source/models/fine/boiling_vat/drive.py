"""The shaft through the nave, the king shaft, the shaft under the ridge with its three bevel drives, the heart."""
from workshops.shared import *
from boiling_vat.const import *
from boiling_vat.slim import slim


def pulley_and_bevel():
    bevel("iron_forged", 24, 24, .025, (0, 0, 0), (-1, 0, 0), (0, 0, 1), bore=.046)
    tube("oak", (1.77, 0, 0), (1.87, 0, 0), .11, .046, sides=28)
    for x in (1.76, 1.88):
        tube("iron_forged", (x - .008, 0, 0), (x + .008, 0, 0), .14, .047, sides=28)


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
        rod("iron_forged", (0, VATS[0] + .06, 0), (0, VATS[2] + 1.15, 0), .045, sides=10)
        bevel("iron_forged", 24, 24, .025, (0, 0, 0), (0, 1, 0), (0, 0, -1), gap=True, bore=.045)
        for i, y in enumerate(VATS):
            bevel("bronze", 12, CROWN[i], MOD, (0, y, 0), (0, SIDE[i], 0), (0, 0, -1), bore=.045)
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
