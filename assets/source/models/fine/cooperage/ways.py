"""The way of the barrels, one belt straight through, and the way of the liquid: copper pipes from the southern opening
up to the tun, from the tun into the measure, and on out of the north."""
from cooperage.const import *
from parts import belt_straight, belt_trestle
from parts.belt_straight import AXLE, IN, OUT, PITCH, R, TALL, THICK, TOP
from parts.machine import bent
from workshops.shared import *
from parts.shared import timber

PORT_R = .20


def belt():
    ys = [-5.5 + i for i in range(11)]
    here = [y + PITCH * (i + .5) for y in ys for i in range(10)]
    with moving("belt_top", slide="y", way=1, pitch=PITCH):
        belt_straight.slats([belt_straight.over(y) for y in here], "oak")
        belt_straight.straps(-5.5, 5.5, TOP - THICK - .007)
    with moving("belt_back", slide="y", way=-1, pitch=PITCH):
        belt_straight.slats([belt_straight.under(y) for y in here], "oak", seen=False)
        belt_straight.straps(-5.5, 5.5, AXLE - R)
    for y in ys:
        with placed((0, y, 0)):
            for s in (-1, 1):
                timber("oak", (s * (IN + OUT) / 2, 0, AXLE), (s * (IN + OUT) / 2, 1, AXLE), OUT - IN, 2 * TALL, .010, .13, times=1.5)
            belt_straight.guard(0, 1)
            belt_straight.guard_post(.5)
            belt_straight.fish(0, 1)
            belt_straight.fish(1, -1)
            for q in (.25, .75):
                belt_straight.upper_roller(q)
            belt_straight.lower_roller(.5)
    for y in (-5.25, -3.75, -2.25, -.75, .75, 2.25, 3.75, 5.25):
        with placed((0, y, 0)):
            belt_trestle.make()


def pipe(points, radius=.11, round_at=.28):
    line = bent([V(p) for p in points], round_at, 8)
    sweep("copper_old", line, radius, round_=4)


def ring(at_, way, radius, wide=.05):
    """A bolted flange round a pipe."""
    way = V(way).normalized()
    with placed(at_, towards(way)):
        lathe("bronze", [(radius - .005, -wide / 2), (radius + .045, -wide / 2), (radius + .05, -wide / 2 + .008), (radius + .05, wide / 2 - .008), (radius + .045, wide / 2), (radius - .005, wide / 2)], sides=28)
        for i in range(8):
            a = 2 * pi * i / 8
            nut(((radius + .026) * math.cos(a), (radius + .026) * math.sin(a), wide / 2), None, .018)


def mouth(y, way):
    """The end at an opening: the wide pipe of the game, drawn in to ours."""
    with placed((-2, y, 2.5), towards((0, way, 0))):
        lathe("copper_old", [(PORT_R, 0), (PORT_R, .18), (.115, .36), (.105, .36)], sides=32)
        lathe("iron_forged", [(PORT_R - .004, 0), (PORT_R + .028, 0), (PORT_R + .028, .045), (PORT_R - .004, .045), (PORT_R - .004, 0)], sides=40)
        for i in range(8):
            a = 2 * pi * i / 8
            nut(((PORT_R + .012) * math.cos(a), (PORT_R + .012) * math.sin(a), .045), None, .018)


def stool(x, y, z):
    """A stone block and a forged saddle under a pipe."""
    box("stone_cut", (.34, .26, .14), (x, y, .07), edge=.015)
    if z - .11 > .16:
        box("oak_dark", (.14, .12, z - .11 - .14), (x, y, .14 + (z - .25) / 2), edge=.01)
    sweep("iron_forged", [(x + .122 * math.cos(a), y, z + .122 * math.sin(a)) for a in (pi * i / 8 for i in range(9))], rect(.05, .014), edge=.001)


def pipes():
    mouth(-5.5, 1)
    pipe([(-2, -5.15, 2.5), (-2, -4.85, 2.5), (-2.45, -4.55, .45), (-2.45, 1.30, .45), (-2.45, 1.45, 2.66), (-2.2, 2.20, 2.66)])
    for y in (-3.6, -1.6, .65):
        stool(-2.45, y, .45)
        ring((-2.45, y + .5, .45), (0, 1, 0), .11)
    ring((-2.45, 1.46, 1.9), (0, .07, 1), .11)
    mouth(5.5, -1)
    pipe([(-2, 3.55, 2.68), (-2, 4.4, 2.5), (-2, 5.15, 2.5)])
    stool(-2, 4.55, 2.5)
    ring((-2, 4.1, 2.56), (0, 1, -.2), .11)
    # the feed: out of the tun's side, high over the nave's west beam, and down into the measure
    y = STROKES["measure"][0] + .23
    pipe([(-1.55, 2.15, 3.98), (-1.14, 1.55, 3.98), (-1.14, y - .10, 3.98), (-1.02, y, 3.98), (-.12, y, 3.98), (-.12, y, 3.36)], .052, .14)
    for p, way in (((-1.14, .2, 3.98), (0, 1, 0)), ((-1.14, -1.9, 3.98), (0, 1, 0)), ((-.55, y, 3.98), (1, 0, 0))):
        ring(p, way, .052, .035)
    lathe("brass", [(.04, 3.36), (.066, 3.30), (.05, 3.30), (.035, 3.36)], (-.12, y, 0), sides=16)
    for q in (-.80, 1.22):                  # brackets from the posts
        forged([(-BEAM_X - .06, q, 3.66), (-1.01, q, 3.80), (-1.14, q, 3.915)], (0, 1, 0), .035, .018)
        sweep("iron_forged", [(-1.14 + .064 * math.cos(a), q, 3.98 + .064 * math.sin(a)) for a in (2 * pi * i / 12 for i in range(12))], rect(.035, .012), closed=True, edge=.001)
    with placed((-.80, y, 3.98)):          # its cock
        rod("brass", (0, 0, -.07), (0, 0, .13), .03, 10)
        lathe("iron_forged", [(.06, .12), (.078, .12), (.078, .14), (.06, .14), (.06, .12)], sides=20)
        for k in range(2):
            box("iron_forged", (.13, .012, .012), (0, 0, .13), turned(0, 0, pi / 2 * k), edge=.002)


def make():
    belt()
    pipes()
    for name, p in (("port_belt_in_1", (0, -5.5, 1)), ("port_belt_out_1", (0, 5.5, 1)), ("port_pipe_in_1", (-2, -5.5, 2.5)), ("port_pipe_out_1", (-2, 5.5, 2.5))):
        mark(name, p)
    for k, (y, extra) in enumerate(((-5.5, {"wait": True}), (-4.75, {"wait": True}), (-3.9, {"at": .2}))):
        mark(f"way_in_1_{k + 1}", (0, y, 1.0), **extra)
    for k, y in enumerate((-3.9, -2.65, -1.65, 5.5)):
        mark(f"way_out_1_{k + 1}", (0, y, 1.0))
    fold()
