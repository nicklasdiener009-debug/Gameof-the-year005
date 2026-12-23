"""The heart: the round bench, its twelve jaws, and the scroll plate below that moves them.

Each jaw slides on two steel studs in the slanting slots of two iron cheeks, .22 out and .26 down. A round steel pin
goes from its underside through a curved slot of the scroll plate; when the plate swings, the slot carries the pin in or
out, and the pin slides up and down through it. The plate turns on a collar of the stone block that takes the blows, and
runs on six small rollers at the legs."""
from hearth.drive import box, hull, lathe, nail, nut, plate, rivet, tube
from joiner_bench import motion as m
from joiner_bench.slim import slim
from parts.shared import flat, quarter
from workshops.shared import *

FLOOR = .045
OUTLINE = turned(pi / 2)                 # a drawn (r, z) stands up; its thickness lies across the jaw's way
WIDE = .184                              # jaw
SLOT = .1005                             # half the slot in the table
CHEEK = .007
LEGS = [pi / 6 + pi / 3 * k for k in range(6)]


def round_(a, r=0.0, z=0.0):
    return at((r * math.cos(a), r * math.sin(a), z), turned(0, 0, a))


def block():
    """Stone block that stands on the ground and takes the blows; a cast plate on it."""
    lathe("stone_cut", [(0, 0), (.335, 0), (.335, .115), (.322, .135), (.300, .150), (.292, .175), (.292, .770), (.300, .790), (.318, .805), (.330, .830), (.330, .905), (0, .905)], sides=12, turn=turned(0, 0, pi / 12), edge=.006)
    lathe("iron_cast", [(0, .905), (.352, .905), (.352, .918), (.372, .930), (.372, .994), (.366, 1.0), (.300, 1.0), (.297, .9965), (.285, .9965), (.282, 1.0), (.140, 1.0), (.137, .9965), (.125, .9965), (.122, 1.0), (0, 1.0)], sides=60)
    for z in (.215, .735):                          # hoops that keep the stone from splitting
        lathe("iron_forged", [(.280, z - .018), (.306, z - .018), (.306, z + .018), (.280, z + .018)], sides=12, turn=turned(0, 0, pi / 12), edge=.002)
        wedge((0, -.303, z), (1, 0, 0), (0, -1, 0), .075, .020, .014)
    lathe("iron_cast", [(.285, m.PLATE - .052), (.345, m.PLATE - .052), (.345, m.PLATE - .0335), (.318, m.PLATE - .0305), (.318, m.PLATE + .040), (.285, m.PLATE + .046)], sides=48, edge=.002)


def frame():
    """Six legs with knees, a ring of six bent timbers on them."""
    for k, a in enumerate(LEGS):
        with placed(turn=round_(a, 1.105)):
            foot_stone(0, 0, .155, .165, .165, FLOOR)
            stopped("oak", .088, .088, .150, .802, .016, .06)
            drive.band(.088, .088, .026, (0, 0, .182), .005)
            # roller under the scroll plate
            z = m.PLATE - .012 - .021
            plate("iron_forged", [(-.044, z - .085), (-.044, z + .020), (-.052, z + .020), (-.075, z + .013), (-.148, z + .013), (-.155, z), (-.148, z - .013), (-.090, z - .016), (-.064, z - .040), (-.052, z - .085)], .010, (0, -.021, 0), OUTLINE, edge=.0015)
            plate("iron_forged", [(-.044, z - .085), (-.044, z + .020), (-.052, z + .020), (-.075, z + .013), (-.148, z + .013), (-.155, z), (-.148, z - .013), (-.090, z - .016), (-.064, z - .040), (-.052, z - .085)], .010, (0, .021, 0), OUTLINE, edge=.0015)
            rod("steel", (-.120, -.032, z), (-.120, .032, z), .006, 10, edge=0)
            rod("bronze", (-.120, -.015, z), (-.120, .015, z), .021, 20, edge=.0015, rounds=1)
        for s in (-1, 1):                           # knees along the ring
            reach, drop = .26, .25
            inner = quarter(reach - .050, drop - .045, 9)[0]
            shape = flat([(0, 0), (0, -drop)] + [(x + .050, y - .045) for x, y in inner] + [(reach, 0)])
            with placed(turn=round_(a, 1.105, .800)), placed((0, s * .044, 0), turned(0, 0, s * .118)):
                plate("oak", [(s * x, y) for x, y in shape][::s], .044, turn=turned(0, 0, pi / 2) @ OUTLINE, edge=.004, grain=1)
                for p, q in ((.026, -.19), (.19, -.026)):
                    peg((.022, s * p, q), (1, 0, 0), .008)
        a0, a1 = a + .003, a + pi / 3 - .003
        lathe("oak", [(1.050, .802), (1.160, .802), (1.168, .812), (1.168, .915), (1.160, .925), (1.050, .925), (1.050, .802)], start=a0, end=a1, sides=10, edge=.004)
        with placed(turn=round_(a, 1.169, .864)):     # cramp over the joint of two ring timbers
            frame_ = [(-.095, -.022), (-.060, -.013), (.060, -.013), (.095, -.022), (.095, .022), (.060, .013), (-.060, .013), (-.095, .022)]
            with placed((-.004, 0, 0)):
                plate("iron_forged", frame_, .008, turn=turned(0, 0, pi / 2) @ OUTLINE, edge=.0015)
                for s in (-1, 1):
                    nail((.004, s * .074, 0), towards((1, 0, 0)), .016)


def table():
    """Twelve oak fields between the slots, an iron hoop round them, a brass ring let in with a dart at each jaw."""
    out, end = 1.162, .880
    half = pi / 12
    for k in range(12):
        a = pi / 6 * k
        side = []
        c, s = math.cos(half), math.sin(half)
        w = SLOT + CHEEK + .0008
        # along the slot, whose middle line runs at `half`: a point r out on it and w to this field's side
        spot = lambda r, w_: (r * c + w_ * s, r * s - w_ * c)
        low = max(.384, w / math.tan(half) + .012)
        side = [spot(low, w), spot(end, w), spot(end + .008, w - .008), spot(end + .008, .0012), spot(out, .0012)]
        rim = [(out * math.cos(t), out * math.sin(t)) for t in (half - .004 - (2 * half - .008) * i / 8 for i in range(1, 8))]
        plate("oak", flat([(x, y) for x, y in side] + rim + [(x, -y) for x, y in side[::-1]])[::-1], .070, (0, 0, .965), turned(0, 0, a), edge=.003, grain=0)
        for r, y in ((1.115, .10), (1.115, -.10), (.80, .050), (.80, -.050)):
            peg((r * math.cos(a) - y * math.sin(a), r * math.sin(a) + y * math.cos(a), 1.0), (0, 0, 1), .009)
        with placed(turn=round_(a + half)):
            plate("brass", [(.897, 0), (.925, -.013), (.985, -.005), (1.045, -.009), (1.045, .009), (.985, .005), (.925, .013)], .003, (0, 0, 1.0005), edge=.0005)
        nut((1.181 * math.cos(a), 1.181 * math.sin(a), .962), towards((math.cos(a), math.sin(a), 0)), .024)
    lathe("brass", [(1.045, .999), (1.045, 1.002), (1.066, 1.002), (1.066, .999)], sides=96)
    lathe("iron_forged", [(1.164, .920), (1.176, .920), (1.180, .926), (1.180, .998), (1.176, 1.003), (1.166, 1.003), (1.164, 1.0)], sides=84)


STUDS = ((.575, .905), (.735, .870))        # in the closed jaw


def cheeks():
    """Two iron walls to each slot, with the slanting slots for the studs."""
    line = [(.475, .9995), (.475, .800), (.640, .555), (.700, .530), (.985, .530), (1.043, .600), (1.043, .926), (.8795, .926), (.8795, .9995)]
    ways = [hull([(r, z, .0128), (r + m.SLIDE, z - m.SINK, .0128)], 4) for r, z in STUDS]
    for a in m.JAWS:
        with placed(turn=round_(a)):
            for s in (-1, 1):
                plate("iron_forged", line, CHEEK, (0, s * (SLOT + CHEEK / 2), 0), OUTLINE, holes=[w[::-1] for w in ways], edge=0)
            box("iron_forged", (.030, 2 * SLOT, .010), (1.022, 0, .546), edge=.001)      # tie at the foot


def jaw(k, a):
    s = m.jaw(0)
    with moving(f"jaw_{k + 1}", (0, m.BY, 0), turned(0, 0, a), jaw=1):
        with placed((s * m.SLIDE, 0, -s * m.SINK)):
            top = 1.247
            back = [(.520 + .275 * t, 1.004 + (top - 1.004) * (.5 + .5 * math.cos(pi * t)) ** 1.25) for t in (i / 12 for i in range(13))]
            body = [(.4065, .905), (.4065, top), (.500, top)] + back + [(.800, .990), (.800, .855), (.770, .820), (.640, .820)]
            plate("oak", body, WIDE - .008, turn=OUTLINE, edge=.005, grain=1)
            # iron shoe: the face, bent over the top, with two arms along the sides
            plate("iron_forged", [(.385, .912), (.385, 1.253), (.392, 1.260), (.512, 1.260), (.520, 1.252), (.520, 1.2475), (.4062, 1.2475), (.4062, .912)], WIDE, turn=OUTLINE, edge=.0025)
            for y in (-1, 1):
                arm = [(.400, 1.105), (.400, 1.165), (.560, 1.158), (.600, 1.166), (.628, 1.135), (.600, 1.104), (.560, 1.112)]
                plate("iron_forged", arm, .005, (0, y * (WIDE / 2 - .0015), 0), OUTLINE, edge=.001)
                for r in (.455, .592):
                    nail((r, y * (WIDE / 2 + .001), 1.135), towards((0, y, 0)), .014)
            # a forged rib down the back, drawn out to a point
            line = [(r, 0, z + .0015) for r, z in back[1:-1]]
            forged([(.505, 0, 1.2625)] + [(.522, 0, 1.262)] + line, (0, 1, 0), lambda t: .052 - .036 * t, .007)
            nail((.5775, 0, back[2][1] + .008), towards((.45, 0, 1)), .014), nail((.70, 0, back[8][1] + .006), towards((.8, 0, 1)), .012)
            for y in (-.055, .055):
                nail((.485, y, 1.260), None, .014)
                for z in (1.21, 1.00):
                    nail((.3852, y, z), towards((-1, 0, 0)), .012)
            for r, z in STUDS:
                rod("steel", (r, -SLOT - CHEEK - .020, z), (r, SLOT + CHEEK + .020, z), .0115, 10, edge=0)
                for y in (-1, 1):
                    tube("iron_forged", (r, y * (SLOT + CHEEK + .0012), z), (r, y * (SLOT + CHEEK + .0072), z), .021, .0112, 12, 0)
                    wedge((r, y * (SLOT + CHEEK + .0125), z), (0, 0, -1), (0, 1, 0), .040, .010, .005)
            # the pin that the scroll plate carries
            rod("steel", (m.ROD, 0, .330), (m.ROD, 0, .826), .015, 16, edge=.002, rounds=1)
            lathe("iron_forged", [(.014, .796), (.034, .796), (.038, .802), (.038, .818), (.034, .8205), (.014, .8205)], (m.ROD, 0, 0), sides=20)


def scroll_slot(a):
    """The outline of a slot, in the plate's own directions."""
    middle = []
    for i in range(29):
        t = m.OPEN_AT + (m.SHUT_AT - m.OPEN_AT) * i / 28
        r = m.ROD + m.SLIDE * m.opened(t)
        middle.append(V((r * math.cos(a - t), r * math.sin(a - t))))
    left, right, w = [], [], .0175
    for i, p in enumerate(middle):
        d = (middle[min(28, i + 1)] - middle[max(0, i - 1)]).normalized()
        n = V((-d.y, d.x))
        left.append(p + n * w), right.append(p - n * w)

    def cap(p, d):
        b = math.atan2(d.y, d.x)
        return [p + V((math.cos(b + t), math.sin(b + t))) * w for t in (pi / 2 - pi * i / 8 for i in range(1, 8))]
    first, last = (middle[0] - middle[1]).normalized(), (middle[-1] - middle[-2]).normalized()
    return [tuple(p) for p in left + cap(middle[-1], last) + right[::-1] + cap(middle[0], first)]


def scroll_plate():
    with moving("scroll_plate", (0, m.BY, m.PLATE), turned(0, 0, m.plate_angle(0)), scroll=1):
        ear = .10
        rim = [(1.022 * math.cos(t), 1.022 * math.sin(t)) for t in (pi + ear + (2 * pi - 2 * ear) * i / 90 for i in range(91))]
        rim += [(-m.LUG - .040 * math.cos(t), .040 * math.sin(t)) for t in (1.35 - 2.7 * i / 10 for i in range(11))]
        plate("bronze", rim, .022, holes=[circle(.628, 72), circle_(-m.LUG, 0, .0145)] + [scroll_slot(a) for a in m.JAWS], edge=.0015)
        curved_spokes(6, .375, .655, .016, z=-.019, bend=.42, slim=.034, wide=(.060, .095), rivets=.008, side=1, start=.3)
        lathe("iron_cast", [(.320, -.028), (.372, -.028), (.392, -.022), (.392, .012), (.372, .020), (.320, .020), (.320, -.028)], sides=56, edge=.0015)
        tube("iron_forged", (0, 0, -.026), (0, 0, -.0112), .670, .630, 72, .001)


def circle_(x, y, r):
    return [(x + r * math.cos(2 * pi * i / 16), y + r * math.sin(2 * pi * i / 16)) for i in range(16)]


def make():
    with placed((0, m.BY, 0)):
        block()
        frame()
        table()
        cheeks()
    for k, a in enumerate(m.JAWS):
        jaw(k, a)
    scroll_plate()
    slim()
