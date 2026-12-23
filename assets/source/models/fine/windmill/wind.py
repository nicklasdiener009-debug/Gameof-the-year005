"""What the wind turns in the cap: the iron windshaft with the brake wheel, its bearings and its brake, and the tail wheel.

The brake wheel's sixty oak cogs take the wallower on the upright shaft along. A band with oak shoes lies round its rim:
in the west it is made fast to the cap, in the east it hangs on the brake lever, whose end comes out of the cap with a rope
that reaches down to the gallery. Whoever pulls it brakes the mill.
The tail wheel stands square to the sails. When the wind goes round it begins to turn, and by two pairs of bevel wheels and a
worm on the toothed ring of the tower it brings the cap after the wind. The wind stands still here, so it only rocks a little.
"""
from hearth import drive
from hearth.frame import carved
from parts.shared import *
from power.common import bearing
from windmill.force import rose
from windmill.sizes import *

GROUND = False
RIM, RIM_AT = 1.125, FAR * math.cos(CONE_1) + .135          # the rim on which the brake lies: radius, middle along the shaft
NECK, REAR = 1.80, -1.48                    # bearings, along the shaft from CROSS
LEAN = turned(-TILT)                        # drawings with y along the shaft and to the back
SMALL_TEETH, SMALL_MODULE = 16, .0098


def on_shaft(q):
    return CROSS + WIND * q


def windshaft():
    with moving("windshaft", tuple(CROSS), AXLE, spin="z", ratio=SAILS):
        lathe("steel", [(0, REAR - .16), (.050, REAR - .16), (.060, REAR - .15), (.060, REAR + .13), (0, REAR + .13)], sides=32)
        k = 1 / math.cos(pi / 8)
        body = [(0, REAR + .12), (.085, REAR + .12), (.092, REAR + .14), (.098, RIM_AT - .24), (.125, RIM_AT - .20), (.125, RIM_AT + .20), (.110, RIM_AT + .24), (.112, NECK - .21), (0, NECK - .21)]
        lathe("iron_cast", [(r * k, z) for r, z in body], turn=turned(0, 0, pi / 8), sides=8, edge=.006, rounds=1, sharp=30)
        lathe("iron_cast", [(.10, NECK - .22), (.150, NECK - .22), (.158, NECK - .205), (.158, NECK - .165), (.150, NECK - .15), (.10, NECK - .15)], sides=40)
        lathe("steel", [(.110, NECK - .16), (.120, NECK - .15), (.120, NECK + .15), (.110, NECK + .16)], sides=40)
        lathe("iron_cast", [(.10, NECK + .15), (.150, NECK + .15), (.158, NECK + .165), (.158, NECK + .205), (.150, NECK + .22), (.118, NECK + .24), (.112, HUB - .30), (.135, HUB - .26), (.135, HUB - .20), (0, HUB - .20)], sides=40)
        brake_wheel()


def brake_wheel():
    long = .19
    points, faces = cone_wheel(BRAKE, CONE_1, FAR, long, COG, slim=.42)
    solid([p for t in points for p in t], [tuple(i * 12 + q for q in f) for i in range(BRAKE) for f in faces], "oak", None, 0, grain=2)
    s, c, m = math.sin(CONE_1), math.cos(CONE_1), COG
    spot = lambda d, h: (d * s + h * m * d / FAR * c, d * c - h * m * d / FAR * s)
    a, b = spot(FAR + .012, -1.1), spot(FAR - long - .012, -1.1)
    z0, z1 = RIM_AT - .075, RIM_AT + .075
    lathe("iron_cast", [a, (RIM - .02, z0), (RIM, z0 + .008), (RIM, z1 - .008), (RIM - .012, z1), (RIM - .10, z1), (RIM - .11, RIM_AT + .03), (b[0] - .03, RIM_AT - .02), (b[0] - .012, b[1] + .03), b, a], sides=96)
    plate("iron_cast", circle(RIM - .108, 72), .042, (0, 0, RIM_AT), holes=rose(.245, RIM - .20, 10, .062) + [circle(.030, 10, (q * math.cos(t), q * math.sin(t))) for i in range(10) for q, t in ((RIM - .205, 2 * pi * (i + .5) / 10),)], edge=.004, rounds=1)
    lathe("iron_cast", [(.12, RIM_AT - .14), (.185, RIM_AT - .14), (.195, RIM_AT - .13), (.205, RIM_AT - .04), (.24, RIM_AT - .024), (.24, RIM_AT + .024), (.205, RIM_AT + .04), (.195, RIM_AT + .13), (.185, RIM_AT + .14), (.12, RIM_AT + .14)], sides=40)
    for i in range(4):
        t = pi / 4 + pi / 2 * i
        drive.wedge((.148 * math.cos(t), .148 * math.sin(t), RIM_AT + .02), (0, 0, -1), (math.cos(t), math.sin(t), 0), .36, .045, .030)
    for i in range(30):                                     # pins that hold the cogs, seen on the back of the rim
        t = 2 * pi * (i + .5) / 30
        drive.rivet(((RIM - .055) * math.cos(t), (RIM - .055) * math.sin(t), z1), None, .014)


def bearings():
    # in front: a beam between the two front posts, on it the great bearing
    with placed(on_shaft(NECK), LEAN):
        bearing((0, 0, 0), "y", .120, .24, .215)
        coarse(timber("oak", (-SHEER + .084, 0, -.355), (SHEER - .084, 0, -.355), .27, .27, .020, .12), 1.3)
    low = on_shaft(NECK).z - .50
    for s in (-1, 1):
        x = s * .40
        with placed((x, -CAP, 0)):
            drive.stopped("oak", .13, .13, SHEERS - .01, low + .02, off=.018, stop=.12)
    line = pointed(.40 * 2 - .13, low - tip(.67, 0) - .012, 8, 1.0)
    w = .335
    for s in (-1, 1):                                       # a small pointed arch between them
        m = len(line) // 2
        shape = line[:m] + [(-.001, line[m][1]), (-.001, low + .005), (-w, low + .005)]
        shape = flat([(-s * x, z) for x, z in shape])
        plate("oak", shape if s > 0 else shape[::-1], .075, (0, -CAP, 0), FRONT, edge=.005, rounds=1, grain=0)
    # behind: a beam on two props that stand on the long beams
    with placed(on_shaft(REAR), LEAN):
        bearing((0, 0, 0), "y", .060, .16, .135)
        drive.box("iron_cast", (.012, .15, .15), (0, .172, 0), edge=.002) if False else None
    p = on_shaft(REAR)
    with placed((0, p.y, p.z), LEAN):
        carved((-SHEER - .16, 0, -.235), (SHEER + .16, 0, -.235), .19, .20)
    for s in (-1, 1):
        with placed((s * SHEER, p.y, 0)):
            drive.stopped("oak", .13, .14, SHEERS, p.z - .328, off=.018, stop=.12)
            drive.band(.13, .14, .04, (0, 0, SHEERS + .06))
    # over the wallower: a beam that holds the head of the upright shaft
    z0, z1 = 18.44, 18.64
    carved((-1.12, 0, (z0 + z1) / 2), (1.12, 0, (z0 + z1) / 2), .20, z1 - z0)
    for s in (-1, 1):
        with placed((s * .985, 0, 0)):
            drive.stopped("oak", .12, .13, SHEERS, z0, off=.016, stop=.10)
    lathe("bronze", [(.061, z0 - .030), (.090, z0 - .030), (.096, z0 - .022), (.096, z0 - .010), (.140, z0 - .006), (.140, z0 + .001), (.061, z0 + .001)], sides=32)
    for q in (-1, 1):
        drive.wedge((q * .30, 0, z1 + .02), (0, 1, 0), (0, 0, 1), .26, .045, .03, "oak_dark")


def brake():
    at_ = AXLE
    middle = on_shaft(RIM_AT)
    r0, r1 = RIM + .010, RIM + .070
    n = 9
    with placed(middle, at_):
        for i in range(n):
            a, b = pi * (i + .06) / n, pi * (i + .94) / n
            turns = [a + (b - a) * q / 4 for q in range(5)]
            plate("oak", [(r1 * math.cos(t), r1 * math.sin(t)) for t in turns] + [(r0 * math.cos(t), r0 * math.sin(t)) for t in turns[::-1]], .125, edge=.004, rounds=1, grain=0)
            for t in (a + .10, b - .10):
                drive.rivet((((r1 + .008)) * math.cos(t), (r1 + .008) * math.sin(t), 0), towards((math.cos(t), math.sin(t), 0)), .013)
        down = .42
        path = [(r1 + .004, -down * (1 - q / 3), 0) for q in range(3)] + [((r1 + .004) * math.cos(pi * i / 36), (r1 + .004) * math.sin(pi * i / 36), 0) for i in range(37)] + [(-r1 - .004, -down * q / 3, 0) for q in range(1, 4)]
        sweep("iron_forged", path, rect(.007, .085), edge=.001, rounds=1)
        x = r1 + .004
        ends = [(at_ @ V((s * x, -down, 0))) + middle for s in (1, -1)]
    east, west = ends
    # west: an eye on the end of the band, a hook bolt in the cross beam
    b = V((west.x, -SHEER, SHEERS))
    for p in (east, west):
        kit.box("iron_forged", (.030, .095, .060), p, turned(-TILT), edge=.003, rounds=1)
    rod("iron_forged", west, V((west.x, west.y - .012, SHEERS + .02)), .014, 12, 0)
    kit.box("iron_forged", (.13, .11, .016), (west.x, -SHEER, SHEERS + .008), edge=.002, rounds=1)
    drive.nut((west.x, west.y - .012, SHEERS + .055), None, .040)
    # east: the lever. It turns on a prop that stands before the wheel; the band pulls between prop and rope.
    z = east.z - .26
    rod("iron_forged", east, V((east.x, east.y, z + .03)), .014, 12, 0)
    x, front, back = east.x, -CAP + .56, 2.62
    with placed((x, front, 0)):
        drive.stopped("oak", .055, .12, SHEERS, z + .10, off=.010, stop=.06, place=(-.075, 0, 0))
        drive.stopped("oak", .055, .12, SHEERS, z + .10, off=.010, stop=.06, place=(.075, 0, 0))
        rod("steel", (-.120, 0, z), (.120, 0, z), .014, 14, 0)
    line = [(front - .16, z - .055), (east.y + .3, z - .060), (back, z - .035), (back + .03, z), (back, z + .035), (east.y + .3, z + .060), (front - .16, z + .055)]
    plate("oak", line, .080, (x, 0, 0), SIDE, edge=.008, rounds=1, grain=0)
    plate("iron_forged", drive.hull([(-.10, -.045, .02), (.10, -.045, .02), (.10, .045, .02), (-.10, .045, .02)], 3), .094, (x, east.y, z), SIDE, edge=.003, rounds=1)
    # it hangs on a chain from the ring of the hood
    y = 1.12
    chain("iron_forged", (x, y, z + .075), (x, y, 20.60), .085, .0075)
    sweep("iron_forged", [(x + .052 * math.cos(a), y, z + .078 * math.sin(a)) for a in (2 * pi * i / 20 for i in range(20))], .008, closed=True, round_=0)
    # the rope: an eye round the lever, a wooden handle over the gallery
    y = back - .12
    low = GALLERY + 1.35
    for q in (0, .022):
        sweep("rope", [(x + .056 * math.cos(a), y + q, z + .062 * math.sin(a) - .006) for a in (2 * pi * i / 20 for i in range(20))], .011, closed=True, round_=0)
    coarse(sweep("rope", [(x, y + .011 + .012 * math.sin(i * .9), z - .06 + (low - z + .06) * i / 14) for i in range(15)], .013, round_=0), 3)
    lathe("oak_dark", [(0, -.10), (.018, -.095), (.026, -.06), (.021, 0), (.026, .06), (.018, .095), (0, .10)], (x, y + .011, low - .03), sides=14)


def tail_wheel():
    """Eight set boards on forged arms."""
    way = (WORM - V((TAIL_X, TAIL.y, TAIL.z))).normalized()
    with moving("tail_wheel", tuple(TAIL), rocks="x", share=1.0):
        lathe("steel", [(0, -SHEER - .16), (.026, -SHEER - .16), (.026, TAIL_X - .09), (0, TAIL_X - .09)], turn=Y90, sides=20)
        for x in (-SHEER - .125, SHEER - .125, -SHEER + .125):
            drive.collar(x, 0, 0, (1, 0, 0), .026, .024, .014)
        lathe("iron_cast", [(.026, -.13), (.055, -.13), (.062, -.12), (.070, -.055), (.112, -.040), (.112, .040), (.070, .055), (.062, .12), (.055, .13), (.026, .13)], turn=Y90, sides=32)
        for i in range(8):
            with placed((0, 0, 0), turned(pi / 4 * i)):
                section("iron_forged", (0, 0, .09), (0, 0, TAIL_R - .02), [V((x, y, 0)) for x, y in rect(.026, .034)], [V((x, y, 0)) for x, y in rect(.012, .020)], edge=0)
                with placed((.016, 0, 0), turned(0, 0, math.radians(38))):
                    # the board: slim at the hub, broad outside, its corners cut
                    for j, (a, b) in enumerate(((-1, -.02), (.02, 1))):
                        inner_, outer_ = .115, .205
                        shape = [(a * inner_, .44), (b * inner_, .44), (b * outer_, TAIL_R - .13), (b * outer_ * (.72 if j else 1), TAIL_R - .035), (a * outer_ * (1 if j else .72), TAIL_R - .035), (a * outer_, TAIL_R - .13)]
                        plate("oak_dark", flat(shape), .012, (0, 0, 0), FRONT, edge=.002, rounds=1, grain=1)
                    for z in (.56, .86, 1.17):
                        w = .115 + .09 * (z - .44) / (TAIL_R - .13 - .44) - .012
                        kit.box("iron_forged", (2 * w, .007, .026), (0, -.0095, z), edge=0)
                        for q in (-.7, .7):
                            drive.nail((q * w, -.013, z), towards((0, -1, 0)), .014)
        for r, x in ((.62, -.014),):                         # a hoop that ties the arms
            sweep("iron_forged", [(x, r * math.cos(a), r * math.sin(a)) for a in (2 * pi * i / 48 for i in range(48))], rect(.022, .007), closed=True, edge=0)
        drive.bevel("bronze", SMALL_TEETH, SMALL_TEETH, SMALL_MODULE, (TAIL_X, 0, 0), (-1, 0, 0), tuple(way), bore=.026, hub=.045)
    top = V((TAIL_X, TAIL.y, TAIL.z))
    long = (WORM - top).length
    with moving("tail_shaft", tuple(top), towards(way), rocks="z", share=1.0):
        turn = towards(way).to_3x3().inverted()
        lathe("steel", [(0, .10), (.020, .10), (.020, long - .10), (0, long - .10)], sides=18)
        drive.bevel("iron_forged", SMALL_TEETH, SMALL_TEETH, SMALL_MODULE, (0, 0, 0), (0, 0, 1), tuple(turn @ V((-1, 0, 0))), gap=True, bore=.020, hub=.040)
        drive.bevel("iron_forged", SMALL_TEETH, SMALL_TEETH, SMALL_MODULE, (0, 0, long), (0, 0, -1), tuple(turn @ V((-1, 0, 0))), bore=.020, hub=.040)
        for z in (.30, long - .36):
            for s in (-1, 1):
                drive.collar(0, 0, z + s * .056, (0, 0, 1), .020, .018, .012)
    with moving("tail_worm", (0, WORM.y, WORM.z), rocks="x", share=-1.0):
        lathe("steel", [(0, -SHEER - .12), (.024, -SHEER - .12), (.024, TAIL_X - .09), (0, TAIL_X - .09)], turn=Y90, sides=20)
        step = pi * RACK_MODULE
        turns = 3
        helix = []
        for i in range(turns * 20 + 1):
            t = i / 20 - turns / 2                          # its thread passes the rack half a step beside x = 0
            a = 2 * pi * t
            helix.append((t * step, .076 * math.cos(a), .076 * math.sin(a)))
        sweep("bronze", helix, [(-.018, -.034), (.018, -.034), (.010, .032), (-.010, .032)] if False else rect(.030, .056), edge=0)
        lathe("bronze", [(.024, -.23), (.046, -.23), (.050, -.22), (.050, .22), (.046, .23), (.024, .23)], turn=Y90, sides=28)
        drive.bevel("bronze", SMALL_TEETH, SMALL_TEETH, SMALL_MODULE, (TAIL_X, 0, 0), (-1, 0, 0), tuple(-way), gap=True, bore=.024, hub=.044)
    # hangers of the worm under the two long beams
    under = SHEERS - SHEER_HIGH
    for s in (-1, 1):
        x = s * SHEER
        plate("iron_forged", drive.hull([(WORM.y - .10, under - .010, .010), (WORM.y + .10, under - .010, .010), (WORM.y, WORM.z, .058)], 6), .030, (x, 0, 0), SIDE, holes=[circle(.034, 20, (WORM.y, WORM.z))], edge=.003, rounds=1)
        plate("iron_forged", rect(.10, .30), .012, (x, WORM.y, under - .006), edge=.002, rounds=1)
        lathe("bronze", [(.0245, -.040), (.046, -.040), (.046, -.022), (.034, -.022), (.034, .022), (.046, .022), (.046, .040), (.0245, .040)], (x, WORM.y, WORM.z), Y90, sides=20)
        for q in (-.12, .12):
            drive.bolt((x, WORM.y + q, under - .012), turned(pi), .024)
    # arms that hold the slanting shaft: one on the post, one on the long beam
    for q in (.30, long - .36):
        p = top + way * q
        with placed(p, towards(way)):
            lathe("bronze", [(.0205, -.042), (.036, -.042), (.040, -.036), (.040, .036), (.036, .042), (.0205, .042)], sides=20)
            lathe("iron_forged", [(.039, -.024), (.052, -.024), (.052, .024), (.039, .024)], sides=20)
        if q < 1:                                           # from the post
            b = V((SHEER + .065, TAIL.y, p.z - .02))
            sweep("iron_forged", drive.bent([b, b + V((.075, 0, 0)), V((p.x, p.y + .052, p.z))], .04, 5) if False else [b, b.lerp(p + V((-.045, .02, 0)), .5) + V((.02, .02, 0)), p + V((-.040, .022, 0))], rect(.034, .016), edge=.002, rounds=1)
            plate("iron_forged", rect(.09, .16), .010, b + V((.004, 0, 0)), SIDE, edge=.002, rounds=1)
        else:                                               # from the side of the beam
            z = SHEERS - .11
            b = V((SHEER + .09, p.y, z))
            sweep("iron_forged", [b, b.lerp(p, .45) + V((.02, 0, 0)), p + V((-.040, 0, .0))], rect(.034, .016), edge=.002, rounds=1)
            plate("iron_forged", rect(.16, .09), .010, b + V((.004, 0, 0)), SIDE, edge=.002, rounds=1)


def make():
    windshaft()
    bearings()
    brake()
    tail_wheel()
