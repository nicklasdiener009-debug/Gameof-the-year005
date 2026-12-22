"""Lift for goods, 2 x 2 m: a foot of two metres, a tower of single metres, a head. Goods come in from the south, 1 m above
the foot's floor, and leave to the north, 1 m above the head's own zero. z is up; a metre of tower reaches from z 0 to 1.

Two chains carry level trays round a wheel at the bottom and one at the top: up in the south, over the top, down in the
north. A tray is a row of iron fingers that hangs from both chains, so it stays level all the way. At the entrance goods
run onto a comb of narrow leather bands; the fingers rise between the bands and lift them off. In the north the tray
sinks through a second comb, which keeps the goods and carries them out. Fingers are held on their north side, the first
comb from the south, the second from the middle: that is why they pass through each other.

Each comb is driven from the wheels beside it by a flat band on both sides, which also keeps both chains in step.
The chain looks the same after every link of .1 m, so metres of tower can be piled up. One tray hangs on every metre of it; the
wheels are placed so that the whole round is a whole number of metres at any height.
"""
from parts.belt_straight import *

LINK, TEETH = .10, 32
WHEEL = LINK * TEETH / (2 * pi)              # radius of the chain wheels: .5093, also how far both runs lie from the middle
CHAIN = .462                                 # the chains' middle, from the middle of the lift
HANG = .36                                   # from the surface of a tray up to its pins
FOOT, HEAD = .950, 1.350                     # height of the axles
P, W = .880, .100                            # the posts: middle, width
BANDS = (-.21, -.07, .07, .21)               # of the combs
FINGERS = (-.28, -.14, 0, .14, .28)          # of a tray
BIG, SMALL, DRUM = WHEEL * .020 / .045, .020, .045      # flat pulleys beside the wheels and on the comb's axle; its drums
SIDE_BAND = .645


def link(big=1.0):
    """One link along z from its pin at 0 to the next, cranked, so that all are alike."""
    line = [(.017 * math.cos(t), .017 * math.sin(t)) for t in (pi + pi * i / 6 for i in range(7))] + [(.0105, .030), (.0105, .070)] + \
           [(.017 * math.cos(t), LINK + .017 * math.sin(t)) for t in (pi * i / 6 for i in range(7))] + [(-.0105, .070), (-.0105, .030)]
    both = []
    for s in (-1, 1):
        x0, x1 = s * .0135, s * .0195
        n = len(line)
        points = [((x0 if z < .05 else x1) + o * .0026, y, z) for o in (-1, 1) for y, z in line]
        both.append((points, [tuple(range(n - 1, -1, -1)), tuple(range(n, 2 * n))] + [(q, (q + 1) % n, n + (q + 1) % n, n + q) for q in range(n)]))
    points = both[0][0] + both[1][0]
    n = len(both[0][0])
    mesh = raw(points, both[0][1] + [tuple(i + n for i in f) for f in both[1][1]])
    shape = bmesh.new()
    shape.from_mesh(mesh)
    bmesh.ops.recalc_face_normals(shape, faces=shape.faces)
    shape.to_mesh(mesh)
    shape.free()
    return finish(mesh, "iron_forged", None, 0, grain=2)


def links(places):
    places = list(places)
    many(link, places)
    many(lambda: lathe("iron_forged", [(0, -.0245), (.0065, -.0245), (.0065, -.011), (.0120, -.0105), (.0120, .0105), (.0065, .011), (.0065, .0245), (0, .0245)], sides=8), [p @ Y90 for p in places])


def run(name, way, a, b):
    """The chains' straight way between two heights. way 1 climbs in the south, -1 comes down in the north."""
    count = round((b - a) / LINK)
    turn = Matrix() if way > 0 else turned(pi)
    with moving(name, slide="z", way=way, pitch=LINK):
        links(at((s * CHAIN, -way * WHEEL, (a if way > 0 else b) + way * LINK * i), turn) for s in (-1, 1) for i in range(count))


def round_(name, axle, top):
    """The chains' half way round a wheel. The first pin is where the straight way ends."""
    first = -pi / 2 if top else pi / 2                      # angle from straight up, clockwise as seen from the west
    with moving(name, (0, 0, axle), spin="x", way=-1, radius=round(WHEEL, 5), pitch=LINK):
        step = 2 * pi / TEETH
        links(at((s * CHAIN, WHEEL * math.sin(a), WHEEL * math.cos(a)), turned(-a - pi / 2 - step / 2)) for s in (-1, 1) for i in range(TEETH // 2) for a in (first + step * i,))


def wheels(name, axle):
    """Both chain wheels, each on its own short axle, because trays pass between them. Outside a flat pulley of oak."""
    with moving(name, (0, 0, axle), spin="x", way=-1, radius=round(WHEEL, 5)):
        r, step = WHEEL, 2 * pi / TEETH
        tooth = [(-.5, -.0135), (-.30, -.0110), (-.20, -.002), (-.10, .0125), (.10, .0125), (.20, -.002), (.30, -.0110)]
        line = [((r + h) * math.cos((i + .5 + f) * step), (r + h) * math.sin((i + .5 + f) * step)) for i in range(TEETH) for f, h in tooth]
        holes = []
        for i in range(8):                                  # eight windows with a pointed end outside
            m = 2 * pi * (i + .5) / 8
            window = [(.115, -.17), (.30, -.29), (.395, -.24), (.440, -.10), (.452, 0), (.440, .10), (.395, .24), (.30, .29), (.115, .17), (.105, 0)]
            holes.append([(q * math.cos(m + a), q * math.sin(m + a)) for q, a in window])
        for s in (-1, 1):
            plate("iron_forged", line, .015, (s * CHAIN, 0, 0), Y90, holes=holes, edge=.0015, rounds=1)
            tube("iron_forged", (s * CHAIN - .013, 0, 0), (s * CHAIN + .013, 0, 0), .480, .462, 64, edge=.001)
            rod("iron_forged", (s * (CHAIN - .028), 0, 0), (s * .845, 0, 0), .024, 20)
            lathe("bronze", [(.024, -.030), (.052, -.030), (.066, -.012), (.066, .024), (.056, .034), (.040, .050), (.024, .052)], (s * CHAIN, 0, 0), towards((s, 0, 0)), sides=28)
            lathe("iron_forged", [(0, -.036), (.014, -.034), (.026, -.026), (.030, -.014)], (s * CHAIN, 0, 0), towards((s, 0, 0)), sides=20)
            # the oak pulley: two rims, four arms
            tube("oak", (s * SIDE_BAND - .032, 0, 0), (s * SIDE_BAND + .032, 0, 0), BIG, BIG - .034, 48, edge=.002)
            for t in (-1, 1):
                tube("iron_forged", (s * SIDE_BAND + t * .032 - .003, 0, 0), (s * SIDE_BAND + t * .032 + .003, 0, 0), BIG + .009, BIG - .016, 48, edge=.001)
            for i in range(2):
                a = pi / 2 * i + pi / 4
                w = V((0, math.cos(a), math.sin(a)))
                timber("oak_dark", V((s * SIDE_BAND, 0, 0)) - w * (BIG - .030), V((s * SIDE_BAND, 0, 0)) + w * (BIG - .030), .042, .034, .006, .03, edge=.002)
            lathe("iron_forged", [(.024, -.030), (.046, -.030), (.050, -.026), (.050, .026), (.046, .030), (.024, .030)], (s * SIDE_BAND, 0, 0), Y90, sides=24)


def tight(a, b, thick=.005):
    """An open band round two pulleys ((y, z), radius), as a closed line."""
    (ay, az), ra = a
    (by, bz), rb = b
    far_, way = math.hypot(by - ay, bz - az), math.atan2(bz - az, by - ay)
    lean = math.acos((ra - rb) / far_)
    out = []
    for (y, z), r, a0, a1, n in (((ay, az), ra, lean, 2 * pi - lean, 26), ((by, bz), rb, 2 * pi - lean, 2 * pi + lean, 8)):
        out += [(y + (r + thick / 2) * math.cos(way + a0 + (a1 - a0) * i / n), z + (r + thick / 2) * math.sin(way + a0 + (a1 - a0) * i / n)) for i in range(n + 1)]
    return out


def comb(name, drive, tip, axle):
    """Four arms with leather bands. drive: y of the axle that drives them, tip: y of their free end."""
    z, s = TOP - DRUM - .004, 1 if tip > drive else -1
    with moving(name, (0, drive, z), spin="x", way=-1, radius=DRUM):
        rod("iron_forged", (-.70, 0, 0), (.70, 0, 0), .0105, 14, edge=.001)
        for x in BANDS:
            lathe("oak_dark", [(.0105, -.024), (DRUM - .003, -.024), (DRUM, -.016), (DRUM, .016), (DRUM - .003, .024), (.0105, .024)], (x, 0, 0), Y90, sides=20)
        for t in (-1, 1):
            lathe("iron_forged", [(.0105, -.036), (SMALL + .008, -.036), (SMALL + .008, -.031), (SMALL, -.029), (SMALL, .029), (SMALL + .008, .031), (SMALL + .008, .036), (.0105, .036)], (t * SIDE_BAND, 0, 0), Y90, sides=18)
    end, r = tip - s * .022, .018
    for x in BANDS:
        zt = TOP - .004 - r
        line = tight(((drive, z), DRUM), ((end, zt), r), .004)
        sweep("leather", [(x, *p) for p in line], rect(.036, .004), closed=True)
        rod("oak_dark", (x - .019, end, zt), (x + .019, end, zt), r - .0004, 12, edge=.001)
        for t in (-1, 1):                                   # the arm: two slim irons, deepest where they are held
            shape = [(drive + s * .030, TOP - .068), (drive + s * .16, TOP - .064), (end + s * .012, zt - .010), (end + s * .012, zt + .008), (drive + s * .030, TOP - .014)]
            plate("iron_forged", shape[::s], .005, (x + t * .0225, 0, 0), SIDE, edge=.001, rounds=1)
        rod("iron_forged", (x - .029, end, zt), (x + .029, end, zt), .005, 8, edge=0)
    for t in (-1, 1):
        line = tight(((0, axle), BIG), ((drive, z), SMALL))
        sweep("leather", [(t * SIDE_BAND, *p) for p in line], rect(.050, .005), closed=True)
        with placed((t * .345, drive, z)):                  # bearings of the axle
            plate("iron_forged", [(-.030, -.075), (.030, -.075), (.024, -.010), (.017, .017), (0, .024), (-.017, .017), (-.024, -.010)], .020, (0, 0, 0), SIDE, holes=[circle(.0165, 16)], edge=.0015, rounds=1)
            tube("bronze", (-.013, 0, 0), (.013, 0, 0), .0168, .0108, 16, edge=.001)


def posts(a, b, foot=False):
    for x in (-P, P):
        for y in (-P, P):
            if foot:
                timber("oak", (x, y, a + .035), (x, y, b), W, W, .014, .10, times=1.4)
                box("stone_cut", (.180, .180, .048), (x, y, .024), edge=.008)
                shoe(x, y, W, W, .049, .13)
            else:
                timber("oak", (x, y, a), (x, y, b), W, W, .014, .10, times=1.4)


def strap(z):
    """Iron band round every post where two metres meet, half of it on each."""
    h = W / 2 + .003
    for x in (-P, P):
        for y in (-P, P):
            for w, l, p in ((.006, W + .012, (1, 0)), (.006, W + .012, (-1, 0)), (W + .012, .006, (0, 1)), (W + .012, .006, (0, -1))):
                box("iron_forged", (w, l, .090), (x + p[0] * h, y + p[1] * h, z), edge=.0015, rounds=1)
            for p in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                for t in (-.026, .026):
                    nail((x + p[0] * (h + .003), y + p[1] * (h + .003), z + t), (*p, 0), .014)


def beams(z, sides="nesw", high=.10):
    """Beams from post to post."""
    q = P - W / 2 + .010
    for f in sides:                                         # those in the south and north lie further out, trays pass there
        s = 1 if f in "ne" else -1
        if f in "ns":
            timber("oak", (-q, s * (P + .017), z), (q, s * (P + .017), z), .050, high, .008, .10, times=1.4)
        else:
            timber("oak", (s * P, -q, z), (s * P, q, z), .066, high, .010, .10, times=1.4)
        for t in (-1, 1):
            for u in (-.018, .018):
                at_, way = ((t * (q - .05), s * (P + .042), z + u), (0, s, 0)) if f in "ns" else ((s * (P + .033), t * (q - .05), z + u), (s, 0, 0))
                peg(at_, way, .010)


def brackets(z, sides, reach=.30, drop=.36):
    """Pierced oak brackets below a beam whose underside lies at z."""
    q = P - W / 2
    for f in sides:
        turn = {"s": 0, "e": pi / 2, "n": pi, "w": -pi / 2}[f]
        with placed((0, 0, 0), turned(0, 0, turn)):
            for m in (Matrix(), Matrix.Scale(-1, 4, (1, 0, 0))):
                y = -P - (.018 if f in "sn" else 0)
                with placed((0, 0, 0), m):
                    bracket("oak", reach, drop, .036, .042, (-q, y, z), FRONT, bar=.032, edge=.003)
                    peg((-q + reach * .72, y - .021, z - .016), (0, -1, 0), .009)


def ties(a, b, sides="ew"):
    """Crossed iron rods with a ring in the middle, which is turned to tighten them."""
    q, m = P - W / 2 - .012, (a + b) / 2
    for f in sides:
        with placed((0, 0, 0), turned(0, 0, {"s": 0, "e": pi / 2, "n": pi, "w": -pi / 2}[f])):
            tube("iron_forged", (0, -P - .008, m), (0, -P + .008, m), .074, .058, 28, edge=.002)
            lathe("bronze", [(0, .004), (.030, .004), (.034, 0), (.034, -.004), (.030, -.007), (.018, -.009), (.012, -.016), (0, -.018)][::-1], (0, -P, m), X90, sides=20)
            for s in (-1, 1):
                for t in (-1, 1):
                    end = V((s * q, -P, m + t * (b - a) / 2 * .86))
                    way = (end - V((0, -P, m))).normalized()
                    rod("iron_forged", V((0, -P, m)) + way * .070, end, .0085, 10, edge=0)
                    nut(tuple(V((0, -P, m)) + way * .084), towards(way), .012)
                    plate("iron_forged", [(-.020, -.045), (.020, -.045), (.020, .045), (-.020, .045)], .006, (s * (q + .010), -P, end.z), SIDE, edge=.001)


def bearings(axle):
    """What carries the short axles: a beam on each side with an iron block."""
    for s in (-1, 1):
        x, z = s * .795, axle - .105
        timber("oak", (x, -P + W / 2 - .02, z), (x, P - W / 2 + .02, z), .080, .110, .010, .12, times=1.4)
        line = [(-.095, .055), (.095, .055), (.095, .074), (.060, .082)] + [(.050 * math.cos(t), .108 + .050 * math.sin(t)) for t in (pi * i / 10 for i in range(11))] + [(-.060, .082), (-.095, .074)]
        plate("iron_forged", line, .060, (x, 0, z), SIDE, holes=[circle(.036, 24, (0, .105))], edge=.003, rounds=1)
        tube("bronze", (x - .036, 0, axle), (x + .036, 0, axle), .0363, .0245, 24, edge=.0015)
        for t in (-1, 1):
            nut((x, t * .076, z + .078), size=.020)
            for y in (-1, 1):
                box("iron_forged", (.092, .006, .122), (x, t * .60 + y * .0, z), edge=.0015, rounds=1) if y > 0 else None


def lip(y0, y1, beam_y):
    """Smooth iron between a comb and the belt outside."""
    plate("iron_forged", [(-.33, y0), (.33, y0), (.33, y1), (-.33, y1)], .006, (0, 0, TOP - .005), edge=.001, rounds=1)
    for x in (-.26, .26):
        plate("iron_forged", [(-.016, TOP - .008), (.016, TOP - .008), (.024, TOP - .13), (-.024, TOP - .13)], .006, (x, beam_y, 0), FRONT, edge=.001)


def cheeks(a, b, hold, flare):
    """Low iron guides beside a comb, inside the sides of the trays, that keep goods in the middle. They open at a if
    flare; `hold` is where they stand, out of the trays' way."""
    for s in (-1, 1):
        x, z = s * .322, RAIL - .012
        path = [(x + s * .05 * flare, a, z), (x + s * .012 * flare, a + (b - a) * .16, z), (x, a + (b - a) * .30, z), (x, b, z)]
        sweep("iron_forged", path, rect(.007, .030), edge=.0015)
        near_ = min(path, key=lambda p: abs(p[1] - hold))[0]
        timber("iron_forged", (near_ + s * .0065, hold, TOP - .17), (near_ + s * .0065, hold, RAIL), .022, .007, 0, edge=.0015)


def trays(piece, count, path):
    """The trays of a piece, one for each metre of chain. path(s) gives the pins after s metres in this piece."""
    for k in range(count):
        with moving(f"lift_{piece}_tray_{k + 1}", path(k), tray=piece, number=k):
            make_tray()


def way(piece, s):
    """Where the middle of a tray is. Every piece starts with a tray that just comes in at the bottom of the run going up.
    The round is a whole number of metres long at any height; coming down, trays are .3 m on."""
    bend, y, z = pi * WHEEL, -WHEEL, 0.0
    if piece == "up":
        z = s
    elif piece == "down":
        y, z = WHEEL, 1 - s
    elif piece == "head":
        if s < HEAD:
            z = s
        elif s < HEAD + bend:
            a = (s - HEAD) / WHEEL
            y, z = -WHEEL * math.cos(a), HEAD + WHEEL * math.sin(a)
        else:
            y, z = WHEEL, 2 * HEAD + bend - s
    else:
        s, long = s - .3, 2 - FOOT                          # the first one is still in the piece above, where it hides in another
        if s < long:
            y, z = WHEEL, 2 - s
        elif s < long + bend:
            a = (s - long) / WHEEL
            y, z = WHEEL * math.cos(a), FOOT - WHEEL * math.sin(a)
        else:
            z = FOOT + s - long - bend
    return V((0, y, z - HANG))


def points(piece):
    """The way of the goods for the game: in the foot from the opening to the run going up, in the head from the bottom of
    that run over the top and out. In between they go straight up."""
    if piece == "foot":
        out = {"port_belt_in_1": ((0, -1, TOP), {})}
        line = [(0, -.90, TOP), (0, -WHEEL, TOP), (0, -WHEEL, 2)]
        return out | {f"way_in_1_{i + 1}": (q, {}) for i, q in enumerate(line)}
    bend = [(0, -WHEEL * math.cos(a), HEAD - HANG + WHEEL * math.sin(a)) for a in (pi * i / 12 for i in range(13))]
    line = [(0, -WHEEL, 0), *bend, (0, WHEEL, TOP), (0, .90, TOP)]
    return {"port_belt_out_1": ((0, 1, TOP), {})} | {f"way_out_1_{i + 1}": (q, {}) for i, q in enumerate(line)}


def make_foot():
    posts(0, 2, foot=True)
    strap(2 - .045)
    for s in (-1, 1):                                       # sills along both sides
        timber("oak_dark", (s * P, -P + .05, .080), (s * P, P - .05, .080), .080, .080, .012, .12, times=1.3)
    bearings(FOOT)
    beams(TOP - .175, "s", .100)
    beams(TOP - .175, "n", .100)
    beams(1.80, "ew", .090)
    beams(1.66, "sn", .090)
    brackets(TOP - .225, "sn", .28, .34)
    brackets(1.615, "sn", .34, .30)
    brackets(1.755, "ew", .34, .40)
    comb("lift_foot_comb", -.930, -.216, FOOT)
    for t in (-1, 1):                                       # the comb's axle rests on the cross beam
        box("iron_forged", (.050, .080, .016), (t * .345, -.915, TOP - .124), edge=.002)
        cheeks(-.985, -.216, -P, 1)
    wheels("lift_foot_wheels", FOOT)
    # the straight ways start at the axle; a rest of half a link lies in the bend
    run("lift_foot_up", 1, FOOT, FOOT + 1.1)
    run("lift_foot_down", -1, FOOT, FOOT + 1.1)
    round_("lift_foot_turn", FOOT, False)
    trays("foot", 4, lambda k: way("foot", k))


def make_mid(laid=True):
    """In the file it lies like a metre of belt: its way up runs north, its south side looks up."""
    if laid:
        with placed((0, -.5, 0), turned(-pi / 2)):
            return make_mid(False)
    trays("up", 1, lambda k: way("up", 0))
    trays("down", 1, lambda k: way("down", 0))
    posts(0, 1)
    strap(1 - .045)
    ties(.02, .89, "ew")
    run("lift_mid_up", 1, 0, 1)
    run("lift_mid_down", -1, 0, 1)


def make_head():
    posts(0, 1.98)
    bearings(HEAD)
    beams(TOP - .175, "s", .100)
    beams(TOP - .175, "n", .100)
    beams(1.930, "nesw", .100)
    brackets(1.880, "sn", .36, .34)
    brackets(1.880, "ew", .34, .30)
    brackets(TOP - .225, "sn", .28, .34)
    brackets(TOP + .28, "ew", .28, .34)
    comb("lift_head_comb", .105, .800, HEAD)
    # a beam in the middle, between both runs, holds the second comb
    timber("oak", (-P + .02, .085, TOP - .175), (P - .02, .085, TOP - .175), .070, .100, .010, .12, times=1.4)
    for s in (-1, 1):
        timber("oak", (s * P, -P + .04, TOP - .175), (s * P, P - .04, TOP - .175), .066, .100, .010, .10, times=1.4)
        box("iron_forged", (.050, .080, .016), (s * .345, .095, TOP - .124), edge=.002)
    lip(.862, .995, .897)
    cheeks(.105, .800, .120, 0)
    wheels("lift_head_wheels", HEAD)
    run("lift_head_up", 1, HEAD - 1.4, HEAD)
    run("lift_head_down", -1, HEAD - 1.4, HEAD)
    round_("lift_head_turn", HEAD, True)
    trays("head", 5, lambda k: way("head", k))
    roof()


def roof():
    """Iron arches like the crown of the splitter, so that both are seen to belong together, over them a bronze point."""
    from parts import junction as j
    low, high, wide = 1.985, 2.420, P - .040
    def height(t):
        return low + (high - low) * (j.low_arch(t) - j.SPRING) / (j.CROWN - j.SPRING)
    steps = [math.sin(pi / 2 * i / 14) for i in range(-14, 15)]
    for x in (-P, P):
        for y in (-P, P):
            lathe("iron_forged", [(0, 0), (.074, 0), (.076, .007), (.070, .016), (.055, .023), (.050, .038), (.058, .045), (.058, .054), (.037, .068), (.022, .076), (.016, .096), (.024, .110), (.024, .119), (.014, .132), (0, .137)], (x, y, 1.978), sides=28)
    for i in range(4):
        with placed((0, 0, 0), turned(0, 0, pi / 2 * i)):
            sweep("iron_forged", [(wide * t, P, height(t) - .10 * (1 - abs(t) ** 6)) for t in steps], rect(.015, .038), edge=.0025)
            lathe("iron_forged", [(0, -.034), (.019, -.029), (.025, 0), (.019, .029), (0, .034)], (0, P, height(0) - .092), sides=16)
            timber("iron_forged", (0, .06, high + .055), (0, P, height(0) - .080), .024, .014, .003, .04, edge=.0015)
        with placed((0, 0, 0), turned(0, 0, pi / 2 * i + pi / 4)):
            far_ = P * math.sqrt(2) - .06
            sweep("iron_forged", [(0, far_ * t, height(t) + .055 * (1 - t ** 1.5)) for t in [k / 40 for k in range(2, 20, 4)] + [math.sin(pi / 2 * k / 14) for k in range(5, 15)]], rect(.014, .032), edge=.0025)
    top = high + .035
    lathe("iron_forged", [(0, top - .045), (.024, top - .040), (.036, top - .028), (.080, top - .014), (.086, top), (.086, top + .045), (.076, top + .054), (.044, top + .062), (.032, top + .074), (0, top + .074)], sides=40)
    lathe("bronze", [(.026, top + .072), (.020, top + .084), (.016, top + .100), (.036, top + .126), (.038, top + .138), (.030, top + .154), (.012, top + .170), (.007, top + .215), (0, top + .230)], sides=24)


def make_tray():
    """Zero is the middle of the surface the goods stand on. Its pins hang HANG above it, at x +-CHAIN."""
    back, front, x = .325, -.325, .352
    timber("iron_forged", (-x - .010, back, -.017), (x + .010, back, -.017), .026, .034, .004, .03, edge=.002)
    for f in FINGERS:
        shape = [(front, -.012), (front + .010, -.016), (back, -.034), (back, 0), (front + .030, 0), (front, -.004)]
        plate("iron_forged", shape, .024, (f, 0, 0), SIDE, edge=.002, rounds=1)
    for s in (-1, 1):
        # a pierced side: foot, two drawn arms that rise to the eye
        outer = [(front, -.028), (back + .013, -.034), (back + .013, 0), (back - .02, .024), (.150, .090), (.060, .200), (.024, .320)]
        eye_ = [(.030 * math.cos(t), HANG + .030 * math.sin(t)) for t in (-pi / 4 + 3 * pi / 2 * i / 10 for i in range(11))]
        left = [(-.024, .320), (-.060, .200), (-.150, .090), (front + .03, .024), (front, .004)]
        hole = [(-.235, .012), (.232, .012), (.120, .070), (.036, .180), (0, .290), (-.036, .180), (-.120, .070)]
        plate("iron_forged", outer + eye_ + left, .010, (s * x, 0, 0), SIDE, holes=[hole, circle(.0125, 16, (0, HANG))], edge=.002, rounds=1)
        rod("iron_forged", (s * (x - .012), 0, HANG), (s * (CHAIN + .010), 0, HANG), .0120, 14, edge=.0015)
        lathe("bronze", [(.012, .006), (.026, .006), (.028, .010), (.028, .030), (.022, .036), (.012, .036)], (s * x, 0, HANG), towards((s, 0, 0)), sides=20)
        for q in (-.22, 0, .22):
            rivet((s * (x + .005), q, -.012), towards((s, 0, 0)), .007)
