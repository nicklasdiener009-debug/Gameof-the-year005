"""Goods chest, 3 x 3 x 3 m: an iron-bound coffer on turned feet. Goods come in from the south and leave to the north,
1 m above the floor, each through a pointed opening behind a curtain of leather strips. x east, y north, z up.

The walls lean outwards a little, so every wall is built in its own plane: x along it, y up it, z out of it. The lid is
a barrel whose axis runs north; its iron bands go on down the walls in the east and west. Hinges in the east, lock in
the west. Beside the southern opening a scale with twenty marks, one for each place inside, shows how full it is.
"""
from parts.belt_straight import *

LOW, HIGH = .500, 2.080                      # the walls
WIDE, DEEP = 1.215, 1.045                    # half the size of the chest at the bottom, to the outside of the boards
LEAN = .100                                  # how much further out the walls stand at the top
UP = math.hypot(HIGH - LOW, LEAN)            # length of a wall along its slope
TILT = math.atan2(LEAN, HIGH - LOW)
GATE, SPRING = .860, .760                    # the openings: width, where their arch begins (up the wall)
SILL = .420                                  # lower edge of the opening, up the wall; the rollers pass over it
BANDS = (-.86, -.30, .30, .86)               # y of the iron bands
RISE = .600                                  # of the lid
RIM = HIGH + .105                            # where the lid begins
EDGE = WIDE + LEAN + .030                    # half the width of the lid
ROUND = (EDGE ** 2 + RISE ** 2) / (2 * RISE)


def wall(side):
    """Place of a wall: its x along the wall, y up, z outwards. side: s, e, n, w."""
    turn = {"s": 0, "e": pi / 2, "n": pi, "w": -pi / 2}[side]
    return turned(0, 0, turn) @ at((0, -(DEEP if side in "sn" else WIDE), LOW), turned(pi / 2 + TILT))


def half(side, y):
    """Half the width of a wall at this height."""
    return (WIDE if side in "sn" else DEEP) + LEAN * y / UP


def gate(y, more=0.0):
    """Half the width of the opening at this height up the wall, 0 above its tip."""
    if y <= SPRING:
        return GATE / 2 + more
    line = [(abs(x), z) for x, z in outward(pointed(GATE, SPRING, 24, .80), more) if x <= 1e-6]
    if y >= line[-1][1]:
        return 0
    for (x0, z0), (x1, z1) in zip(line, line[1:]):
        if z0 <= y <= z1:
            return x0 + (x1 - x0) * (y - z0) / max(1e-6, z1 - z0)
    return GATE / 2 + more


def boards(side):
    """Six planks one above the other, with a chamfer where they meet; around the opening they are cut to its shape."""
    rows, gap = 6, .0022
    for i in range(rows):
        a, b = UP * i / rows + gap, UP * (i + 1) / rows - gap
        steps = [a + (b - a) * q / 6 for q in range(7)]
        opens = side in "sn" and b > SILL and gate(a if a > SILL else SILL, .02) > 0
        if not opens:
            plate("oak", [(-half(side, a) + .05, a), (half(side, a) - .05, a), (half(side, b) - .05, b), (-half(side, b) + .05, b)], .050, (0, 0, -.025), edge=.006, grain=0)
            continue
        for s in (-1, 1):
            inner = [(s * gate(y, .02), y) for y in steps if y >= SILL]
            if a < SILL:
                inner = [(0, a), (0, SILL - .003), (s * gate(SILL, .02), SILL - .003)] + inner
            line = [(s * (half(side, a) - .05), a), (s * (half(side, b) - .05), b)] + [(x + s * .0008, y) for x, y in inner[::-1]]
            plate("oak", flat(line[::s]) if s > 0 else flat(line), .050, (0, 0, -.025), edge=.006, grain=0)


def frame_():
    """Corner posts, the ring at the bottom, the ring below the lid."""
    for x in (-1, 1):
        for y in (-1, 1):
            a = V((x * (WIDE - .045), y * (DEEP - .045), LOW - .03))
            b = V((x * (WIDE + LEAN - .045), y * (DEEP + LEAN - .045), HIGH + .01))
            timber("oak_dark", a, b, .130, .130, .016, .10, times=1.3)
            for t in (.10, .90):                            # forged angles round the corner
                m = a.lerp(b, t)
                for w, l, p in ((.007, .240, (1, 0)), (.240, .007, (0, 1))):
                    c = (m.x + x * (.0685 * p[0]) - x * (.052 if p[1] else 0), m.y + y * (.0685 * p[1]) - y * (.052 if p[0] else 0), m.z)
                    box("iron_forged", (w, l, .060), c, turned(-y * TILT * p[1], x * TILT * p[0]), edge=.0015, rounds=1)
                    for q in (-.02, -.095):
                        nail((c[0] + (x * .0035 if p[0] else x * (q + .05)), c[1] + (y * .0035 if p[1] else y * (q + .05)), c[2]), (x * p[0], y * p[1], 0), .016)
    for z, out, high in ((LOW - .045, .012, .110), (HIGH + .040, LEAN + .016, .110)):
        w, d = WIDE + out, DEEP + out
        for s in (-1, 1):
            timber("oak_dark", (-w - .02, s * (d - .04), z), (w + .02, s * (d - .04), z), .100, high, .014, .06, times=1.3)
            timber("oak_dark", (s * (w - .04), -d + .09, z), (s * (w - .04), d - .09, z), .100, high, .014, .06, times=1.3)
            for t in (-1, 1):
                for q in (-.024, .024):
                    peg((t * (w - .06), s * (d + .010), z + q), (0, s, 0), .013)
    # an iron line on the ring that the lid closes on
    for s in (-1, 1):
        box("iron_forged", (2 * (WIDE + LEAN) + .05, .040, .008), (0, s * (DEEP + LEAN - .02), HIGH + .098), edge=.0015, rounds=1)
        box("iron_forged", (.040, 2 * (DEEP + LEAN) + .03, .008), (s * (WIDE + LEAN - .02), 0, HIGH + .098), edge=.0015, rounds=1)
    # floor and back, so that nobody sees through
    box("oak_dark", (2 * WIDE - .1, 2 * DEEP - .1, .05), (0, 0, LOW + .02), edge=0)
    for s in (-1, 1):
        box("oak_dark", (GATE + .5, .04, HIGH - LOW), (0, s * .30, (LOW + HIGH) / 2), edge=0)
        for t in (-1, 1):
            box("oak_dark", (.03, .66, HIGH - LOW), (t * (GATE / 2 + .06), s * .635, (LOW + HIGH) / 2), edge=0)


def feet():
    for x in (-1, 1):
        for y in (-1, 1):
            c = (x * (WIDE - .11), y * (DEEP - .11), 0)
            box("stone_cut", (.420, .420, .070), (c[0], c[1], .035), edge=.012)
            lathe("oak_dark", [(0, .070), (.100, .070), (.112, .082), (.104, .098), (.142, .130), (.166, .180), (.166, .225), (.146, .275), (.106, .305), (.100, .320), (.128, .335), (.128, .362), (.0, .362)], c, sides=40, edge=.002)
            lathe("iron_forged", [(.165, .186), (.1695, .189), (.1695, .216), (.165, .219)], c, sides=40)
            box("oak_dark", (.300, .300, .040), (c[0], c[1], .380), edge=.006)


def strap_line(side, x, top=True, thick=.008, wide=.075):
    """A band up a wall that ends below in a drawn leaf."""
    with placed((0, 0, 0), wall(side)):
        w = wide / 2
        line = [(x - w, .16), (x - w * .55, .125), (x - w * 1.25, .085), (x, .020), (x + w * 1.25, .085), (x + w * .55, .125), (x + w, .16), (x + w, UP - .012), (x - w, UP - .012)]
        plate("iron_forged", line, thick, (0, 0, thick / 2), edge=.0018, rounds=1)
        for y in (.085, .27, .53, .79, 1.05, 1.31, 1.49):
            nail((x, y, thick), (0, 0, 1), .020)


def opening(side):
    """Iron arch round the opening, a bronze keystone, leather strips, rollers on two cheeks."""
    with placed((0, 0, 0), wall(side)):
        inner = [(-GATE / 2, SILL - .06)] + pointed(GATE, SPRING, 16, .80) + [(GATE / 2, SILL - .06)]
        outer = [(-GATE / 2 - .070, SILL - .06)] + outward(pointed(GATE, SPRING, 16, .80), .070) + [(GATE / 2 + .070, SILL - .06)]
        plate("iron_forged", flat(outer + inner[::-1]), .030, (0, 0, .008), edge=.004, rounds=2)
        for s in (-1, 1):
            for y in (SILL + .02, SILL + .20, SPRING - .06):
                rivet((s * (GATE / 2 + .036), y, .023), radius=.013)
        arch = outward(pointed(GATE, SPRING, 16, .80), .036)
        for i in (4, 9, 13, 19, 23, 28):
            if i < len(arch):
                rivet((arch[i][0], arch[i][1], .023), radius=.013)
        top = tip(GATE, SPRING, .80)
        plate("bronze", [(-.050, top - .030), (0, top - .058), (.050, top - .030), (.070, top + .105), (0, top + .150), (-.070, top + .105)], .046, (0, 0, .014), edge=.004, rounds=2)
        with placed((0, top + .045, .037)):
            plate("bronze", [(r * math.cos(b), r * math.sin(b)) for i in range(8) for f, r in ((-.30, .026), (-.17, .036), (.17, .036), (.30, .026)) for b in (2 * pi * (i + f) / 8,)], .008, holes=[circle(.012, 14)], edge=.001, rounds=1)
        # leather strips that hang behind the arch, each a little differently
        count = 7
        for i in range(count):
            x = GATE * ((i + .5) / count - .5)
            high = next(y for y in (top - q * .01 for q in range(200)) if gate(y) >= max(0, abs(x) - GATE / count * .5)) + .045
            long = high - .548 - dice().uniform(0, .035)
            swing, w = dice().uniform(-.02, .02), GATE / count * .47
            path = [(x + swing * t * t, high - long * t, -.072 + (i % 2) * .010 + .010 * math.sin(t * 3 + i)) for t in (q / 6 for q in range(7))]
            sweep("leather", path, rect(2 * w, .007), edge=0)
    turn = 0 if side == "n" else pi
    with placed((0, 0, 0), turned(0, 0, turn)):             # y outwards from here
        r, ys = .0425, [1.451 - .093 * i for i in range(8)]
        for y in ys:
            lathe("oak", [(0, -.318), (r - .004, -.318), (r, -.314), (r, .314), (r - .004, .318), (0, .318)], (0, y, TOP - r), Y90, sides=20)
            for s in (-1, 1):
                tube("iron_forged", (s * .296 - .009, y, TOP - r), (s * .296 + .009, y, TOP - r), r + .0007, r - .004, 20, edge=0)
            rod("iron_forged", (-.386, y, TOP - r), (.386, y, TOP - r), .0072, 10, edge=0)
        for s in (-1, 1):
            x = s * (IN + OUT) / 2
            nose = [(1.452 + .043 * math.sin(t), -TALL + .043 - .043 * math.cos(t)) for t in (pi / 2 * i / 5 for i in range(6))] + \
                   [(1.452 + .043 * math.cos(t), TALL - .043 + .043 * math.sin(t)) for t in (pi / 2 * i / 5 for i in range(6))]
            plate("oak", flat([(.72, -TALL)] + nose + [(.72, TALL)]), OUT - IN, (x, 0, AXLE), SIDE, edge=.0035, rounds=1, grain=0)
            for y in ys[:4]:
                lathe("bronze", [(.0075, .010), (.0143, .010), (.0158, .007), (.0158, 0)], (s * OUT, y, TOP - r), towards((s, 0, 0)), sides=14)
            bracket("oak", .32, .30, .036, .040, (x, 1.075, AXLE - TALL - .001), SIDE, bar=.034, edge=.003)
            bar = s * (OUT - .0045)
            roll = [V((bar, 1.12 + (1.452 - 1.12) * i / 6, RAIL)) for i in range(6)] + scroll((bar, 1.458, RAIL), (0, 1, 0), (0, 0, -1), .024, 1.25, 14, .36)
            flat_ = 5 / (len(roll) - 1)
            drawn("iron_forged", roll, rect(.024, .009), lambda t: 1.0 - .42 * max(0, t - flat_), lambda t: pi / 2 * max(0, 1 - t / flat_))
        guard_post(1.405)


def scale():
    """How full the chest is: a bronze plate with twenty marks, a chain-driven hand runs up in its slot."""
    x, a, b = .905, .30, 1.36
    with placed((0, 0, 0), wall("s")):
        line = [(x - .055, a), (x - .055, b), (x - .030, b + .030), (x, b + .085), (x + .030, b + .030), (x + .055, b), (x + .055, a), (x + .030, a - .030), (x, a - .085), (x - .030, a - .030)]
        plate("bronze", line[::-1], .012, (0, 0, .006), holes=[[(x - .008, a + .02), (x + .008, a + .02), (x + .008, b - .02), (x - .008, b - .02)]], edge=.002, rounds=1)
        for i in range(21):
            y = a + .03 + (b - a - .06) * i / 20
            long = .034 if i % 5 == 0 else .022
            for s in (-1, 1):
                box("oak_dark", (long, .008, .003), (x + s * (.014 + long / 2), y, .0115), edge=0)
        for y in (a - .045, b + .045):
            rivet((x, y, .012), radius=.010)
        with moving("gauge", (x, a + .03, .014), motion="level", axis="y", amplitude=round(b - a - .06, 4)):
            plate("iron_forged", [(-.078, 0), (-.050, -.014), (.050, -.014), (.078, 0), (.050, .014), (-.050, .014)], .007, (0, 0, .004), edge=.0012, rounds=1)
            lathe("bronze", [(0, .020), (.010, .018), (.014, .010), (.014, .006), (0, .006)][::-1], sides=16)


def arc(y, r, a=-1.0, b=1.0, steps=28):
    top = math.asin(EDGE / ROUND)
    c = RIM + RISE - ROUND
    return [(r * math.sin(top * (a + (b - a) * i / steps)), y, c + r * math.cos(top * (a + (b - a) * i / steps))) for i in range(steps + 1)]


def lid():
    """Everything of the lid is one part that turns round its hinges in the east."""
    deep, top, c = DEEP + LEAN + .030, math.asin(EDGE / ROUND), RIM + RISE - ROUND
    hinge = (EDGE - .010, 0, RIM + .010)
    with moving("lid", hinge, motion="open", axis="y", amplitude=70):
        with placed(tuple(-v for v in hinge)):
            count = 11
            for i in range(count):
                a, b = (top * (2 * q / count - 1) for q in (i, i + 1))
                a, b = a + .0012, b - .0012
                ring = [(ROUND * math.sin(t), c + ROUND * math.cos(t)) for t in (a + (b - a) * q / 3 for q in range(4))] + \
                       [((ROUND - .045) * math.sin(t), c + (ROUND - .045) * math.cos(t)) for t in (b - (b - a) * q / 3 for q in range(4))]
                plate("oak", ring[::-1], 2 * deep - .012, (0, 0, 0), X90, edge=.005, grain=2)
            for s in (-1, 1):                               # the ends: three upright boards in the shape of the arch, a rim of iron
                for k in range(5):
                    x0, x1 = (EDGE * 2 - .06) * (k / 5 - .5) + .002, (EDGE * 2 - .06) * ((k + 1) / 5 - .5) - .002
                    high = lambda x: c + math.sqrt((ROUND - .044) ** 2 - x * x)
                    line = [(x0, RIM + .004), (x1, RIM + .004)] + [(x, max(RIM + .006, high(x))) for x in (x1 + (x0 - x1) * q / 5 for q in range(6))]
                    plate("oak", flat(line), .040, (0, s * (deep - .036), 0), FRONT, edge=.004, grain=1)
                sweep("iron_forged", [(x, s * (deep - .004), z) for x, _, z in arc(0, ROUND - .024)], rect(.012, .070), edge=.002)
                timber("iron_forged", (-EDGE + .02, s * (deep - .004), RIM + .036), (EDGE - .02, s * (deep - .004), RIM + .036), .012, .070, 0, edge=.002)
                for q in range(9):
                    p = arc(0, ROUND - .024, steps=10)[q + 1]
                    nail((p[0], s * (deep + .002), p[2]), (0, s, 0), .018)
                with placed((0, s * (deep - .010), RIM + .300), X90 if s < 0 else turned(-pi / 2)):
                    plate("bronze", [(r * math.cos(b), r * math.sin(b)) for i in range(12) for f, r in ((-.30, .128), (-.17, .155), (.17, .155), (.30, .128)) for b in (2 * pi * (i + f) / 12,)],
                          .014, (0, 0, .006), holes=[[(q * math.cos(m + d), q * math.sin(m + d)) for q, d in ((.050, -.35), (.108, -.42), (.108, .42), (.050, .35))] for m in (pi / 3 * i for i in range(6))], edge=.002, rounds=1)
                    lathe("iron_forged", [(.036, .012), (.036, .018), (.024, .026), (0, .030)], sides=24)
            for y in BANDS:
                sweep("iron_forged", arc(y, ROUND + .004), rect(.075, .010), edge=.002)
                for q in range(1, 12):
                    p = arc(y, ROUND + .009, steps=12)[q]
                    nail(p, (p[0], 0, p[2] - c), .020)
            # hasps in the west, their ends hang over the lock
            for y in (-.30, .30):
                x = -EDGE
                plate("iron_forged", [(-.036, .045), (.036, .045), (.036, -.10), (.020, -.17), (0, -.205), (-.020, -.17), (-.036, -.10)], .012, (x - .012, y, RIM), SIDE, holes=[[(-.012, -.13), (.012, -.13), (.012, -.07), (-.012, -.07)]], edge=.002, rounds=1)
            # ring to lift it
            for y in (-.60, .60):
                p = V((-EDGE - .008, y, RIM + .050))
                plate("iron_forged", circle(.045, 20), .008, tuple(p), SIDE, edge=.002)
                sweep("iron_forged", [(p.x - .020 - .010 * (1 - math.cos(t)), y + .058 * math.sin(t), p.z - .058 + .058 * math.cos(t)) for t in (2 * pi * i / 24 for i in range(24))], .008, closed=True, round_=1)
                lathe("iron_forged", [(.012, 0), (.014, .012), (.010, .030), (0, .034)], tuple(p), towards((-1, 0, 0)), sides=12)


def lock():
    """West side: a plate with two staples and the keyhole below a bronze shield. East side: three hinges."""
    with placed((0, 0, 0), wall("w")):
        z = UP - .20
        plate("iron_forged", [(-.40, .11), (-.44, 0), (-.40, -.11), (-.13, -.13), (0, -.24), (.13, -.13), (.40, -.11), (.44, 0), (.40, .11)][::-1], .012, (0, z, .012), edge=.003, rounds=1)
        for x in (-.41, -.12, .12, .41):
            nail((x, z, .018), (0, 0, 1), .022)
        plate("bronze", [(.055 * math.cos(t), .070 * math.sin(t) - (.020 if math.sin(t) < -.8 else 0)) for t in (2 * pi * i / 28 for i in range(28))], .012, (0, z - .030, .022), holes=[circle(.012, 14, (0, .012))], edge=.003, rounds=1)
        box("oak_dark", (.010, .034, .002), (0, z - .046, .0285), edge=0)
        for s in (-1, 1):                                   # the staples the hasps close over; the walls of this side run the other way
            rod("iron_forged", (s * .30 - .020, UP - .012 - .085, .030), (s * .30 + .020, UP - .012 - .085, .030), .008, 10, edge=0)
    for y in BANDS:
        x = EDGE
        for q in range(-2, 3):
            tube("iron_forged", (x + .012, y + q * .034 - .0155, RIM + .008), (x + .012, y + q * .034 + .0155, RIM + .008), .022, .009, 18, edge=.002)
        rod("bronze", (x + .012, y - .095, RIM + .008), (x + .012, y + .095, RIM + .008), .010, 12, edge=.002)


def make():
    feet()
    frame_()
    for side in "senw":
        with placed((0, 0, 0), wall(side)):
            boards(side)
    for side in "ew":
        for y in BANDS:
            strap_line(side, y)
    for side in "sn":
        for x in (-.640, .640):
            strap_line(side, x)
        opening(side)
    scale()
    lock()
    lid()
