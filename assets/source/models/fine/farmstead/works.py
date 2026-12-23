"""What works in the barn: the lift that carries the ears up from the gutter, the threshing drum with its leather beaters, the
chute and the belt that leaves. The main shaft drives lift and drum by flat belts."""
from farmstead.field import DRUM_BELT, LIFT_BELT
from farmstead.plan import *

TURN = turned(SLOPE)                    # y up the lift, z out of its belt
SIDE_X = .335                           # its side boards
BAND = .500                             # width of its belt


def make():
    lift()
    drum()
    housing()
    chute()
    belt_out("belt_out_1", 0, 6.0, BELT)
    fewer()


# ------------------------------------------------------------------------------------------------ lift

CLEAT = LIFT_R + .004 + .026


def cleat():
    return box("oak", (BAND - .02, .018, .052), (0, 0, CLEAT), edge=.003, rounds=1)


def lift():
    """An endless leather belt with oak cleats between two boards. All its cleats go on by one in a turn of the shaft."""
    with placed((0, *LOW), TURN):
        line = [(0, y, LIFT_R) for y in (0, LIFT)] + [(0, LIFT + LIFT_R * math.sin(pi * i / 10), LIFT_R * math.cos(pi * i / 10)) for i in range(1, 10)]
        line += [(0, y, -LIFT_R) for y in (LIFT, 0)] + [(0, -LIFT_R * math.sin(pi * i / 10), -LIFT_R * math.cos(pi * i / 10)) for i in range(1, 10)]
        coarse(sweep("leather", line, rect(BAND, .008), closed=True))
        for s in (-1, 1):
            low, high = -.075, LIFT_R + .125
            side = [(-.10, low), (LIFT + .10, low), (LIFT + .19, .0), (LIFT + .10, .10), (LIFT - .15, high), (.16, high), (-.03, .165), (-.17, .02)]
            plate("oak", side, .030, (s * SIDE_X, 0, 0), SIDE, edge=.005, rounds=1, grain=0)
            for y in (.55, 1.42, 2.30):                         # iron ribs hold the boards together under the belt
                box("iron_forged", (.008, .040, high - low + .008), (s * (SIDE_X + .019), y, (low + high) / 2), edge=.0015, rounds=1)
                for z in (low + .03, high - .03):
                    nail((s * (SIDE_X + .023), y, z), (s, 0, 0), .016)
        for y in (.55, 1.42, 2.30):
            rod("iron_forged", (-SIDE_X, y, 0), (SIDE_X, y, 0), .010, 10)
        for q, y in enumerate((0, LIFT)):
            for s in (-1, 1):
                plate("iron_forged", [(-.060, -.050), (.060, -.050), (.060, .020), (.0, .062), (-.060, .020)], .010, (s * (SIDE_X + .020), y, 0), SIDE, holes=[circle(.024, 18)], edge=.002, rounds=1)
                bush((s * (SIDE_X + .018), y, 0), .0205, .034, more=.006)
        with moving("lift_top", run="lift", way=1):
            many(cleat, [(0, STEP * k, CLEAT) for k in range(7)])          # many() drops the place cleat() gives itself
            for v in range(3):
                many(lambda: handful(.38, .052, 20, 40 + v), [at((.012 * (-1) ** k * (v + 1), STEP * k + .062 + .012 * v, LIFT_R + .045 + .034 * v), turned(0, .06 * (v - 1), .10 * (-1) ** (k + v) + pi * ((k + v) % 2))) for k in range(7)])
        with moving("lift_low_side", run="lift", way=-1):
            many(cleat, [at((0, STEP * (k + 1), 0), turned(pi)) @ at((0, 0, CLEAT)) for k in range(7)])
        with moving("lift_foot", run="lift_bend"):
            with placed(turn=turned(pi)):
                cleat()
        with moving("lift_head", (0, LIFT, 0), run="lift_bend"):
            cleat()
    for name, (y, z), low in (("lift_roller", LOW, True), ("lift_far_roller", HIGH, False)):
        with moving(name, (0, y, z), spin="x", ratio=-.5):
            rod("steel", (LIFT_BELT[0] - .045 if low else -SIDE_X - .055, 0, 0), (SIDE_X + .055, 0, 0), .0205, 18)
            for x in (-.17, .17):
                lathe("oak", [(.018, -.045), (LIFT_R - .006, -.045), (LIFT_R - .003, 0), (LIFT_R - .006, .045), (.018, .045)], (x, 0, 0), Y90, sides=28)
            collar(SIDE_X + .048, 0, 0, (1, 0, 0), .0205, .018, .011)
            if low:
                pulley(LIFT_BELT[0], LIFT_BELT[1] * 2, bore=.0205)
    strap(LIFT_BELT[0], (0, SHAFT, LIFT_BELT[1]), (*LOW, LIFT_BELT[1] * 2))
    # its feet: a low stone, and a pointed trestle in the barn
    stack("stone_cut", [(0, 0), (0, .06), (.010, .075)], .86, .30, (0, LOW[0] + .16, 0), edge=.006)
    for s in (-1, 1):
        y = LOW[0] + .19
        timber("oak", (s * (SIDE_X + .045), y, .075), (s * (SIDE_X + .045), y, .46), .050, .062, .006, .04)
    y = LOW[0] + 1.62 * math.cos(SLOPE)
    top = LOW[1] + 1.62 * math.sin(SLOPE) - .075 / math.cos(SLOPE)
    for s in (-1, 1):
        x = s * (SIDE_X + .010)
        foot_stone(x, y, .12, .16, .16)
        timber("oak", (x, y, .12), (x, y, top + .012), .070, .070, .009, .06)
        band(.070, .070, .028, (x, y, .17), .005)
    pointed_low = top - .52
    pointed_frame("oak", 2 * SIDE_X - .052, .001, .055, .046, (0, y, pointed_low), FRONT, sharp=.62, steps=9, edge=.004, rounds=1)
    with moving("falling_ears", (0, 0, 0), run="falls"):
        for v in range(2):
            with placed((.02 * v, .035 * v, .025 * v), turned(0, 0, .2 * v)):
                handful(.38, .052, 20, 50 + v)


# ------------------------------------------------------------------------------------------------ drum

INNER, CHEEK = .455, .520               # half the width of the drum, middle of its cheeks


def drum():
    """Eight oak staves on three iron rings; on every second one a row of leather beaters, on the others an iron ripple."""
    r = .262
    with moving("drum", (0, *DRUM), spin="x", ratio=-DRUM_TURNS):
        rod("steel", (-.665, 0, 0), (DRUM_BELT[0] + .050, 0, 0), .0265, 22, edge=.002)
        for x in (-.40, 0, .40):
            tube("iron_forged", (x - .016, 0, 0), (x + .016, 0, 0), r - .024, r - .046, 40, .002)
            with placed((x, 0, 0), Y90):
                curved_spokes(6, .045, r - .036, .012, bend=.35, slim=.017, wide=(.030, .034))
                lathe("iron_forged", [(.026, -.030), (.048, -.030), (.052, -.024), (.052, .024), (.048, .030), (.026, .030)], sides=24)
        for k in range(8):
            with placed(turn=turned(pi / 4 * k)):
                box("oak", (2 * INNER, .105, .030), (0, 0, r - .010), edge=.004, rounds=1, grain=0)
                for x in (-.40, 0, .40):
                    bolt((x, -.030, r + .005), None, .016)
                if k % 2:
                    box("iron_forged", (2 * INNER - .02, .022, .026), (0, .020, r + .015), edge=.004, rounds=1)
                else:                                           # flaps, bent back a little as they run
                    for i in range(7):
                        x = (i - 3) * .126
                        sweep("leather", [(x, .012 - .012 * q * q, r + .002 + (DRUM_R - r - .004) * q / 4 - .001 * q * q) for q in range(5)], rect(.108, .009), edge=.0015)
                    box("iron_forged", (2 * INNER - .02, .010, .026), (0, .022, r + .016), edge=.002, rounds=1)
        pulley(DRUM_BELT[0], DRUM_BELT[1] / DRUM_TURNS, bore=.0265)
    strap(DRUM_BELT[0], (0, SHAFT, DRUM_BELT[1]), (*DRUM, DRUM_BELT[1] / DRUM_TURNS))


def ring(r0, r1, a, b, steps=16):
    """Outline of a piece of a ring in y, z round the drum's axle, from angle a to b."""
    spot = lambda r, t: (r * math.cos(t), r * math.sin(t))
    return [spot(r1, a + (b - a) * i / steps) for i in range(steps + 1)] + [spot(r0, b + (a - b) * i / steps) for i in range(steps + 1)]


def housing():
    """Two pointed frames carry the drum. A hood of staves covers its northern half, a grate of iron bars lies under the south."""
    y, z = DRUM
    for s in (-1, 1):
        x = s * CHEEK
        for r in (-1, 1):                                       # legs that lean together like an arch
            foot_stone(x, y + r * .53, .13, .17, .19)
            line = [(x, y + r * (.53 - .06 * (h - .13) - .15 * max(0, (h - .9) / 1.1) ** 2), h) for h in (.13, .5, .9, 1.2, 1.5, 1.8, z - .035)]
            sweep("oak", line, rect(.070, .092), edge=.006, rounds=1)
        timber("oak", (x, y - .52, z - .075), (x, y + .52, z - .075), .072, .098, .010, .05)
        timber("oak", (x, y - .47, .62), (x, y + .47, .62), .056, .070, .008, .05)
        line = [(-.115, -.026), (.115, -.026), (.115, -.012), (.062, .004)] + [(.060 * math.cos(t), .060 * math.sin(t)) for t in (pi * i / 14 for i in range(1, 14))] + [(-.062, .004), (-.115, -.012)]
        plate("iron_forged", line, .062, (x, y, z), SIDE, holes=[circle(.036, 22)], edge=.003, rounds=1)
        bush((x, y, z), .0265, .066, more=.009)
        for q in (-.092, .092):
            bolt((x, y + q, z - .012), None, .022)
        oil_cup((x, y, z + .059), .9)
        # the cheek of the hood, and its iron edge
        plate("oak", ring(DRUM_R + .028, DRUM_R + .115, -.20, 1.42), .034, (s * (CHEEK - .053), y, z), SIDE, edge=.004, rounds=1, grain=0)
        plate("iron_forged", ring(DRUM_R + .110, DRUM_R + .118, -.20, 1.42), .040, (s * (CHEEK - .053), y, z), SIDE, edge=.001, rounds=1)
    n = 9
    for i in range(n):
        a = -.18 + 1.58 * (i + .5) / n
        with placed((0, y, z), turned(a - pi / 2)):
            box("oak", (2 * CHEEK - .075, (DRUM_R + .125) * 1.58 / n - .003, .022), (0, 0, DRUM_R + .129), edge=.004, rounds=1, grain=0)
    for x in (-.36, .36):                                       # straps over the hood
        sweep("iron_forged", [(x, y + (DRUM_R + .1435) * math.cos(t), z + (DRUM_R + .1435) * math.sin(t)) for t in (-.16 + 1.54 * i / 14 for i in range(15))], rect(.036, .006), edge=.001)
    for i in range(12):                                         # the grate
        a = pi + .30 + 1.10 * i / 11
        c, h = y + (DRUM_R + .030) * math.cos(a), z + (DRUM_R + .030) * math.sin(a)
        rod("iron_forged", (-CHEEK + .03, c, h), (CHEEK - .03, c, h), .009, 8, edge=0)
    for s in (-1, 1):
        sweep("iron_forged", [(s * (CHEEK - .042), y + (DRUM_R + .030) * math.cos(t), z + (DRUM_R + .030) * math.sin(t)) for t in (pi + .06 + 1.42 * i / 12 for i in range(13))], rect(.012, .034), edge=.002)
    # a tie between the frames, over which nobody stumbles
    for r in (-1, 1):
        timber("oak", (-CHEEK, y + r * .505, .40), (CHEEK, y + r * .505, .40), .050, .064, .007, .04)


def chute():
    (ya, za), (yb, zb) = CHUTE
    t, long = math.atan2(zb - za, yb - ya), math.dist(*CHUTE)
    with placed((0, (ya + yb) / 2, (za + zb) / 2), turned(t)):
        for i in range(4):
            w = .54 / 4
            box("oak", (w - .002, long, .018), ((i - 1.5) * w, 0, -.009), edge=.003, rounds=1, grain=1)
        for s in (-1, 1):
            plate("oak", [(-long / 2, -.032), (long / 2, -.032), (long / 2, .050), (long / 2 - .04, .085), (-long / 2, .115)], .024, (s * .283, 0, 0), SIDE, edge=.004, rounds=1, grain=0)
        for y in (-.32, .30):
            box("iron_forged", (.600, .036, .008), (0, y, -.024), edge=.0015, rounds=1)
            for s in (-1, 1):
                box("iron_forged", (.008, .036, .100), (s * .299, y, .018), edge=.0015, rounds=1)
                nail((s * .303, y, .045), (s, 0, 0), .014)
    # it hangs with its upper end on the frame of the drum and rests on two posts below
    y = ya + (yb - ya) * .60
    z = za + (zb - za) * .60 - .045
    for s in (-1, 1):
        foot_stone(s * .32, y, .11, .13, .13)
        timber("oak", (s * .32, y, .11), (s * .32, y, z + .06), .044, .052, .006, .04)
    timber("oak", (-.342, y, z - .020), (.342, y, z - .020), .044, .044, .005, .03)
    timber("oak", (-CHEEK, ya - .02, za - .055), (CHEEK, ya - .02, za - .055), .046, .056, .006, .03)
    with moving("threshed_ears", (0, 0, 0), run="slides"):
        for v in range(3):
            with placed((-.13 + .13 * v, -.05 * (v % 2), .008), turned(0, 0, 1.2 + .5 * v)):
                handful(.24, .030, 9, 60 + v, tied=False)
