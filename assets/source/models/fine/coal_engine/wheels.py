"""The great wheel and the drive shaft.

The crank turns the axle of the great wheel, which is flywheel and spur wheel in one: its 112 teeth drive 56 on the drive
shaft, so two turns of the shaft are one stroke of the engine. A pair of bevel wheels turns the governor over the shaft.
"""
from power.common import claws

from . import sizes as s
from .shapes import *

IN = .118                               # the crank's inner face
GOV = -3.35                             # the governor's place over the shaft
CROWN = tip(.86, 1.62)                  # the arch it stands on
THROTTLE = (-.50, CROWN + .16)          # where the long rod to the throttle takes hold (y, z)


def make():
    great()
    small()
    governor()


def face(teeth, start):
    """Round z of the wheel; its first tooth's middle at `start`, seen in y, z from +x."""
    m, r = s.MODULE, teeth * s.MODULE / 2
    flank = ((-.60, -1.2), (-.47, -.2), (-.33, .5), (-.20, .95), (.20, .95), (.33, .5), (.47, -.2), (.60, -1.2))
    return [((r + h * m) * math.cos(a), (r + h * m) * math.sin(a)) for i in range(teeth) for f, h in flank for a in (start + 2 * pi * i / teeth + pi / teeth * f,)]


def spoked(teeth, start, rim, hub, bore, wide, count, bend):
    """A cast wheel in the plane x = 0: toothed ring, a deep moulded rim inside it, bowed spokes, hub with wedges."""
    r = teeth * s.MODULE / 2 - 1.25 * s.MODULE
    plate("iron_cast", face(teeth, start), wide * .72, (0, 0, 0), SIDE, holes=[circle(r - .06, 56)], edge=0)
    w = wide / 2
    inner = r - rim
    turn = Y90
    lathe("iron_cast", [(r - .015, -w * .72), (r - .015, w * .72), (r - .04, w), (r - .09, w), (r - .11, w * .82), (inner + .06, w * .82), (inner + .04, w), (inner + .012, w), (inner, w * .8), (inner, -w * .8),
                        (inner + .012, -w), (inner + .04, -w), (inner + .06, -w * .82), (r - .11, -w * .82), (r - .09, -w), (r - .04, -w), (r - .015, -w * .72)], turn=turn, sides=80)
    for i in range(count):
        a0 = 2 * pi * i / count + .2
        spot = lambda u: V((0, *(q * (hub * .9 + (inner + .01 - hub * .9) * u) for q in (math.cos(a0 + bend * u * u), math.sin(a0 + bend * u * u)))))
        path = [spot(q / 14) for q in range(15)]
        size = lambda t: 1.05 + .70 * (1 - t) ** 2 + .80 * max(0, (t - .82) / .18) ** 2
        section = [(-.5, -.18), (-.30, -.5), (.30, -.5), (.5, -.18), (.5, .18), (.30, .5), (-.30, .5), (-.5, .18)]
        k = rim * .36
        drawn("iron_cast", path, [(x * wide * .42, y * k) if abs((path[1] - path[0]).cross(V((0, 0, 1))).normalized().x) > .5 else (y * k, x * wide * .42) for x, y in section], size)
    lathe("iron_cast", [(bore, -w * 1.35), (hub * .78, -w * 1.35), (hub * .84, -w * 1.2), (hub * .84, -w * .8), (hub, -w * .6), (hub, w * .6), (hub * .84, w * .8), (hub * .84, w * 1.2), (hub * .78, w * 1.35), (bore, w * 1.35)], turn=turn, sides=40)
    for t in (-1, 1):
        ring_of("iron_forged", hub * .88, hub * .80, -.022, .022, (t * w * 1.02, 0, 0), turn, 40)


def great():
    to_shaft = math.atan2(s.SHAFT[1] - s.AXLE[1], s.SHAFT[0] - s.AXLE[0])
    with moving("great_wheel", (0, *s.AXLE), spin="x", ratio=s.RATIO), placed(turn=turned(s.START)):
        with placed((s.WHEEL_X, 0, 0)):
            spoked(s.GREAT, to_shaft - s.START + pi / s.GREAT, .34, .40, .13, .30, 8, .17)
        rod("iron_forged", (-2.72, 0, 0), (-IN - .02, 0, 0), .129, 32, rounds=1)
        for x in (-2.68, -2.20, -.93):
            lathe("iron_forged", [(.125, -.028), (.165, -.028), (.170, -.020), (.170, .020), (.165, .028), (.125, .028)], (x, 0, 0), Y90, 24)
        # the crank: a forged web, heavy behind the axle
        x = -IN - .070
        plate("iron_forged", hull([(0, 0, .30), (s.THROW, 0, .185), (-.42, .20, .16), (-.42, -.20, .16)], 7), .135, (x - .065, 0, 0), SIDE, edge=.012, rounds=1)
        for t, y, r in ((1, 0, .235), (-1, 0, .235), (-1, s.THROW, .15)):
            lathe("iron_forged", [(.05, 0), (r, 0), (r, .012), (r * .85, .024), (.05, .024)], (x - .065 + t * .0675, y, 0), towards((t, 0, 0)), 28)
        rod("steel", (-IN - .10, s.THROW, 0), (IN + .055, s.THROW, 0), .097, 28, rounds=1)
        lathe("iron_forged", [(.05, 0), (.150, 0), (.150, .022), (.115, .036), (0, .036)], (IN + .036, s.THROW, 0), Y90, 28)
        drive.wedge((-IN - .010, .115, 0), (1, 0, 0), (0, 1, 0), .15, .06, .035)


def small():
    to_axle = math.atan2(s.AXLE[1] - s.SHAFT[1], s.AXLE[0] - s.SHAFT[0])
    with moving("drive_shaft", (0, *s.SHAFT), spin="x", ratio=-1.0):
        with placed((s.WHEEL_X, 0, 0)):
            spoked(s.SMALL, to_axle, .17, .24, .07, .24, 6, .22)
        rod("iron_forged", (-4.10, 0, 0), (-.70, 0, 0), .070, 24, rounds=1)
        rod("steel", (-4.965, 0, 0), (-4.08, 0, 0), .0465, 24, rounds=1)
        claws((-5, 0, 0), (-1, 0, 0))
        lathe("iron_forged", [(.045, -4.135), (.090, -4.135), (.095, -4.125), (.095, -4.075), (.068, -4.060)], turn=Y90, sides=24)
        for x in (-2.575, -2.265, -1.085, -.775):
            lathe("iron_forged", [(.066, -.018), (.094, -.018), (.098, -.012), (.098, .012), (.094, .018), (.066, .018)], (x, 0, 0), Y90, 24)
        drive.bevel("bronze", 26, 26, .014, (GOV, 0, 0), (1, 0, 0), (0, 0, 1), bore=.069, hub=.115)


def governor():
    """Two bronze balls swing out as the shaft runs faster, lift the sleeve, and a long rod closes the steam valve."""
    base = s.SHAFT[1]
    clear, spring = .86, 1.62
    for t in (-1, 1):
        stack("stone_cut", [(0, 0), (0, .12), (.03, .17)], .34, .34, (GOV, t * (clear / 2 + .03), 0), edge=.008)
    drive.arch_bar(clear, .17, spring, .055, .085, (GOV, 0, 0), SIDE, 1.0, flare=.03, edge=.006)
    crown = CROWN
    bar = base + .36
    for x in (-1, 1):                    # the lower bearing hangs on a cross bar
        sweep("iron_forged", bent([(GOV + x * .045, -clear / 2 - .01, bar + .10), (GOV + x * .045, -.16, bar), (GOV + x * .045, .16, bar), (GOV + x * .045, clear / 2 + .01, bar + .10)], .1, 5), rect(.016, .055), edge=.002, rounds=1)
    ring_of("iron_forged", .062, .030, bar - .05, bar + .05, (GOV, 0, 0), sides=20)
    ring_of("bronze", .044, .0285, bar - .07, bar + .07, (GOV, 0, 0), sides=20)
    lathe("iron_forged", [(.030, crown - .05), (.060, crown - .05), (.060, crown + .10), (.050, crown + .13), (.030, crown + .13)], (GOV, 0, 0), sides=20)
    top, ball, out = crown + 1.02, crown + .47, .36
    with moving("governor", (GOV, 0, base), spin="z", ratio=1.0):
        with placed((0, 0, -base)):
            rod("steel", (0, 0, base + .12), (0, 0, top), .028, 20, rounds=1)
            lathe("bronze", [(.02, top), (.045, top), (.050, top + .02), (.035, top + .05), (.045, top + .09), (.020, top + .15), (0, top + .20)], sides=20)
            sleeve = crown + .24
            lathe("bronze", [(.029, sleeve - .06), (.075, sleeve - .06), (.075, sleeve - .035), (.052, sleeve - .030), (.052, sleeve + .0), (.075, sleeve + .005), (.075, sleeve + .03), (.045, sleeve + .05), (.045, sleeve + .10), (.029, sleeve + .11)], sides=20)
            box("iron_forged", (.17, .05, .05), (0, 0, top - .04), edge=.006, rounds=1)
            for t in (-1, 1):
                a, b = V((t * .07, 0, top - .04)), V((t * out, 0, ball))
                sweep("iron_forged", [a, b], rect(.030, .016), edge=.002, rounds=1)
                lathe("bronze", [(.118 * math.sin(q), -.118 * math.cos(q)) for q in (pi * i / 12 for i in range(13))], b, sides=24)
                lathe("iron_forged", [(.024, -.150), (.030, -.135), (.030, -.105), (.0, -.10)], b, sides=12)
                c = a.lerp(b, .52)
                sweep("iron_forged", [c + V((0, .014, 0)), (t * .045, .014, sleeve + .07)], rect(.020, .008), edge=.001, rounds=1)
                pin_x(.009, .022, 0, 0, x=0) if False else rod("steel", c + V((0, -.03, 0)), c + V((0, .03, 0)), .010, 10, edge=0)
        drive.bevel("bronze", 26, 26, .014, (0, 0, 0), (0, 0, 1), (1, 0, 0), gap=True, bore=.028, hub=.07)
    # A fork in the sleeve's groove; it rocks on a small post on the arch and carries the long rod to the throttle.
    z = crown + .228
    y0, y1 = -.30, THROTTLE[0]
    for t in (-1, 1):
        sweep("iron_forged", [(GOV + t * .063, .02, z), (GOV + t * .063, -.10, z), (GOV + t * .012, -.19, z), (GOV + t * .012, y0, z)], rect(.020, .026), edge=.002, rounds=1)
    plate("iron_forged", hull([(y0 + .02, z, .026), (y0 - .03, z, .026), (y1, THROTTLE[1], .020)], 6), .022, (GOV, 0, 0), SIDE, edge=.003, rounds=1)
    a = math.asin((clear - .26) / clear)            # where the post stands on the arch
    foot = spring + math.sqrt((clear + .055) ** 2 - (.26 + clear / 2) ** 2)
    for t in (-1, 1):
        sweep("iron_forged", [(GOV + t * .024, -.26, foot - .03), (GOV + t * .024, y0, z + .02)], rect(.012, .030), edge=.002, rounds=1)
    pin_x(.010, .034, y0, z, x=GOV)
    pin_x(.010, .020, *THROTTLE, x=GOV)
