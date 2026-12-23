"""A slender derrick of oak with a bell-shaped line stands over the seep. Below it the walking beam: its curved head draws
the pump rod by a chain, its rear end is pushed by the connecting rod from the crank. The drive shaft runs through at
height 1.5; its pinion of 13 teeth turns the wheel of 39 on the crank axle, one stroke in three turns. The oil rises
into a lead settling box and leaves north through the pipe.
"""
from parts.machine import *
from power.common import pipe, pipe_end
from oil_well import sizes as s

WELL = (0.0, -3.0)
X = -2.0                      # where pinion and wheel stand
TOP = 19.2


def leg(z):
    """Half the width of the derrick at height z."""
    return .42 + 1.85 * max(0, 1 - z / TOP) ** 1.7


def make():
    ground()
    derrick()
    trestle()
    drive_()
    beam_()
    head()


def ground():
    for sx in (-1, 1):
        for sy in (-1, 1):
            x, y = sx * leg(0), WELL[1] + sy * leg(0)
            box("stone_cut", (.66, .66, .25), (x, y, .125), edge=.04)
            box("stone_cut", (.50, .50, .25), (x, y, .375), edge=.03)
    for x in (-.85, .85):
        box("stone_cut", (.55, .55, .40), (x, -.6, .20), edge=.04)
    round_wall("stone_cut", lambda t: (.95 - .03 * (t > .8), .62 * t), 2, 14, (*WELL, 0), deep=.3, edge=.012)


def derrick():
    for sx in (-1, 1):
        for sy in (-1, 1):
            pts = [(sx * leg(z), WELL[1] + sy * leg(z), z) for z in (.5, 2, 3.8, 5.8, 8, 10.5, 13.2, 16, TOP)]
            sweep("oak", pts, rect(.22, .22), edge=.014)
    stages = (.6, 3.6, 6.4, 9.4, 12.6, 15.8, TOP)
    for i, z in enumerate(stages[1:]):
        h = leg(z)
        low = stages[i]
        for k in range(4):
            with placed((0, WELL[1], 0), turned(0, 0, pi / 2 * k)):
                open_here = k == 2 and 5 < z < 9.5          # the beam goes through the north side
                if not open_here:
                    beam("oak", (-h, -h, z), (h, -h, z), .12, .12, edge=.01)
                for sx in (-1, 1):
                    nut((sx * h, -h - .12, z), towards((0, -1, 0)), .045)
                g = leg(low)
                if k != 2 or not 3.7 < z < 12:
                    if i == 0:
                        line = [(-g + .05, 0)] + pointed(2 * g - .1, 1.1, 12, .8) + [(g - .05, 0)]
                        sweep("iron_forged", [(x, -(g + h) / 2, low + y * min(1, (z - low) / tip(2 * g - .1, 1.1, .8))) for x, y in line], rect(.05, .06), edge=.005)
                    else:
                        rod("iron_forged", (-g, -g, low), (h, -h, z), .022, 8, edge=0)
                        rod("iron_forged", (g, -g, low), (-h, -h, z), .022, 8, edge=0)
    beam("oak", (-.55, WELL[1] - .42, TOP + .08), (.55, WELL[1] - .42, TOP + .08), .2, edge=.015)
    beam("oak", (-.55, WELL[1] + .42, TOP + .08), (.55, WELL[1] + .42, TOP + .08), .2, edge=.015)
    for x in (-.35, .35):
        small_bearing((x, WELL[1], TOP + .45), (1, 0, 0), bore=.05, size=1.6, h=.2)
    with moving("crown_wheel", (0, WELL[1], TOP + .45), spin="x", ratio=1 / 3):
        rod("iron_forged", (-.45, 0, 0), (.45, 0, 0), .045, 12)
        gear("bronze", 36, .024, .06, (0, 0, 0), Y90, spokes=6, bore=.035)
    lathe("bronze", [(0, 19.75), (.10, 19.8), (.05, 19.92), (0, 20.0)], (0, WELL[1], 0), sides=10)


def trestle():
    """Two A frames that carry the beam's axle."""
    for x in (-.62, .62):
        for y in (-1.85, .65):
            beam("oak", (x + (.23 if x > 0 else -.23), y, .38), (x, -.6 + (y + .6) * .12, s.PIVOT[2] - .16), .24, edge=.015)
        beam("oak", (x + (.1 if x > 0 else -.1), -1.35, 3.6), (x + (.1 if x > 0 else -.1), .15, 3.6), .16, edge=.012)
        small_bearing((x, -.6, s.PIVOT[2]), (1, 0, 0), bore=.075, size=2.3, h=.14)
    beam("oak", (-.62, -1.85, .5), (.62, -1.85, .5), .18, edge=.012)


def drive_():
    with moving("main_shaft", (0, 0, SHAFT), spin="x", ratio=-1.0):
        shaft(5.0, (-4.4, -2.45, 2.0, 4.4), close=(-2.45,))
        gear("iron_forged", s.PINION, s.M, .14, (X, 0, 0), Y90, spokes=0, bore=.047, hub=.12)
    for x in (-4.4, -2.45, 2.0, 4.4):
        stand(x, 0, braced=abs(x) > 3)
    lean = math.atan2(s.CRANK[1], s.CRANK[2] - SHAFT)
    with moving("crank", s.CRANK, spin="x", ratio=1 / 3):
        rod("iron_forged", (-2.4, 0, 0), (.75, 0, 0), .085, 16)
        gear("iron_cast", s.WHEEL, s.M, .12, (X, 0, 0), Y90, spokes=6, bore=.07, hub=.2, phase=pi / s.WHEEL)
        plate("iron_forged", hull([(0, 0, .20), (s.THROW, 0, .12)], 14), .12, (.32, 0, 0), SIDE, edge=.008)
        rod("steel", (-.14, s.THROW, 0), (.38, s.THROW, 0), .06, 20)
        lathe("bronze", [(0, -.06), (.36, -.06), (.42, 0), (.36, .06), (0, .06)], (.32, -s.THROW * 1.15, 0), towards((1, 0, 0)), sides=28)
        beam("iron_forged", (.32, 0, 0), (.32, -s.THROW * 1.15, 0), .09, .11, edge=.008)
    for x in (-2.35, -1.2, .62):
        small_bearing((x, s.CRANK[1], s.CRANK[2]), (1, 0, 0), bore=.09, size=2.4, h=.12)
    for x in (-2.35, -1.2, .62):
        for sy in (-1, 1):
            beam("oak", (x, s.CRANK[1] + sy * .75, .12), (x, s.CRANK[1], s.CRANK[2] - .18), .18, edge=.012)
        box("stone_cut", (.34, 1.9, .24), (x, s.CRANK[1], .12), edge=.03)


def beam_():
    with moving("beam", s.PIVOT, swings=True):
        plate("oak", [(-s.HEAD + .35, -.17), (-.5, -.30), (.5, -.30), (s.REAR + .1, -.14), (s.REAR + .1, .14), (.5, .30), (-.5, .30), (-s.HEAD + .35, .17)],
              .26, (0, 0, 0), SIDE, edge=.02)
        arc = [s.HEAD * V((0, -math.cos(a), math.sin(a))) for a in (math.radians(-24 + 48 * i / 14) for i in range(15))]
        inner = [(s.HEAD - .42) * V((0, -math.cos(a), math.sin(a))) for a in (math.radians(24 - 48 * i / 14) for i in range(15))]
        plate("oak_dark", [(p.y, p.z) for p in arc + inner], .22, (0, 0, 0), SIDE, edge=.015)
        sweep("iron_forged", arc, rect(.25, .04), edge=.004)
        for y in (-.35, .35, -1.3, 1.3):
            box("iron_forged", (.30, .09, .66 - abs(y) * .2), (0, y, 0), edge=.008)
        rod("steel", (-.70, 0, 0), (.70, 0, 0), .07, 20)
        rod("steel", (-.24, s.REAR, 0), (.24, s.REAR, 0), .055, 16)
    y0, z0 = s.pin(0)
    t = s.beam(0)
    top = (s.PIVOT[1] + s.REAR * math.cos(t), s.PIVOT[2] + s.REAR * math.sin(t))
    with moving("pitman", (0, y0, z0), swings=True):
        for x in (-.17, .17):
            beam("iron_forged", (x, 0, 0), (x, top[0] - y0, top[1] - z0), .07, .12, edge=.008)
            for y, z in ((0, 0), (top[0] - y0, top[1] - z0)):
                tube("bronze", (x - .05, y, z), (x + .05, y, z), .13, .06, 28, .004)
        beam("iron_forged", (-.17, (top[0] - y0) * .5, (top[1] - z0) * .5), (.17, (top[0] - y0) * .5, (top[1] - z0) * .5), .06, edge=.006)
    y = s.PIVOT[1] - s.HEAD - .03
    with moving("pump_rod", (0, y, 4.6), swings=True):
        chain("iron_forged", (0, 0, 1.0), (0, 0, s.PIVOT[2] - 4.6), link=.16, wire=.022)
        box("iron_forged", (.18, .10, .24), (0, 0, .9), edge=.012)
        rod("steel", (0, 0, -3.3), (0, 0, .85), .035, 16)


def head():
    """Stuffing box over the well, the settling box beside it and the pipe to the north."""
    x, y = WELL
    py = s.PIVOT[1] - s.HEAD - .03
    lathe("iron_cast", [(.55, .60), (.62, .62), (.62, .72), (.20, .80), (.14, 1.30), (.22, 1.34), (.22, 1.55), (.08, 1.62), (.05, 1.62)], (x, py, 0), sides=32)
    for k in range(6):
        a = pi / 3 * k
        nut((x + .53 * math.cos(a), py + .53 * math.sin(a), .72), None, .05)
    pipe([(x, py, 1.02), (-1.35, py, 1.02), (-1.35, -2.4, 1.02)], radius=.10, bend=.25)
    for i, (w, z) in enumerate(((1.3, .55), (1.3, 1.45))):
        box("iron_cast", (w + .06, 1.66, .08), (-1.75, -1.8, z), edge=.02)
    box("copper_old", (1.3, 1.6, .9), (-1.75, -1.8, 1.0), edge=.04)
    for yy in (-2.5, -1.8, -1.1):
        box("iron_forged", (1.34, .08, .96), (-1.75, yy, 1.0), edge=.006)
    for xx in (-2.25, -1.25):
        for yy in (-2.45, -1.15):
            box("stone_cut", (.24, .24, .52), (xx, yy, .26), edge=.03)
    pipe_end((-2.5, 6.0, 2.5), (0, 1, 0))
    pipe([(-2.3, -1.4, 1.45), (-2.3, -1.4, 2.5), (-2.5, -.6, 2.5), (-2.5, 5.86, 2.5)], rings=[((-2.5, 3.0, 2.5), (0, 1, 0))])
    for yy in (1.8, 4.8):
        beam("oak", (-2.5, yy, 0), (-2.5, yy, 2.28), .2, edge=.012)
        box("stone_cut", (.4, .4, .2), (-2.5, yy, .1), edge=.03)
