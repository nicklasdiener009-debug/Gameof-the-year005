"""The harp before the house: at the end of each belt a boarded box takes the goods in; over it, in a pointed iron
arch, a rosette of twelve bobbins; from every bobbin four threads run up to their gaps in the brass comb. Twelve finer
threads come out of the box and feed the bobbins. Also the ends of the three belts.

Way in: (+-2.5, -6, 1) to (+-2.5, -4.12, 1), changed inside the box. Way out: from inside the hood under the cloth at
(0, -1.2, 1) straight to (0, 6, 1).
"""
from parts import belt_end, belt_trestle
from parts.shared import SIDE, FRONT, many, arch_outline
from weaving_shed.plan import *
from weaving_shed.shapes import *
from workshops.shared import *

R0, R1 = .435, .665                     # the bobbins lie between these radii
ARCH_Y, CLEAR = -4.075, 1.64
SPRING, SHARP = 2.60, .82
BOX = (.475, -4.46, -3.44)              # half width, south and north side of the box


def petal(i):
    return pi / 2 + 2 * pi * (i + .5) / 12


def bobbin():
    """Turned from oak, wound with thread; z runs along it."""
    lathe("oak_dark", [(0, 0), (.030, 0), (.079, .004), (.084, .010), (.080, .017), (.030, .021)], sides=14)
    long = R1 - R0
    lathe("oak_dark", [(.030, long - .021), (.080, long - .017), (.084, long - .010), (.079, long - .004), (.030, long), (0, long)], sides=14)
    line = [(.028, .019)] + [(.068 * (1 - .22 * abs(2 * t - 1) ** 3), .021 + (long - .042) * t) for t in (q / 6 for q in range(7))] + [(.028, long - .019)]
    lathe("linen", line, sides=16)


def rosette(s):
    x, y, z = s * CREEL[0], CREEL[1], CREEL[2]
    side = "west" if s < 0 else "east"
    with placed((x, y, z)):
        lathe("iron_forged", [(0, -.075), (.040, -.075), (.052, -.060), (.052, -.020), (.075, -.014), (.075, .014), (.052, .020), (.052, .050), (.034, .064), (0, .064)], turn=X90, sides=24)
        lathe("brass", [(.030, 0), (.044, .004), (.034, .016), (.012, .026), (0, .028)], (0, -.078, 0), towards((0, -1, 0)), sides=20)
        for q in (.375, ):
            uncut(tube("iron_forged", (0, -.012, 0), (0, .012, 0), q + .014, q - .014, 48, .002, rounds=1))
        for i in range(12):
            a = petal(i)
            u = V((math.cos(a), 0, math.sin(a)))
            uncut(forged([u * .070, u * .20, u * .30, u * .370], (0, 1, 0), lambda t: .016, lambda t: .013 + .022 * abs(2 * t - 1) ** 3))
            rod("steel", u * .380, u * (R1 + .055), .0085, 10, 0)
            lathe("iron_forged", [(.0085, .0), (.022, .0), (.022, .012), (.0085, .016)], u * (R0 - .022), towards(u), sides=12)
            lathe("brass", [(.0085, 0), (.019, .002), (.019, .010), (.010, .020), (.010, .030), (.015, .037), (.010, .046), (0, .049)], u * (R1 + .006), towards(u), sides=14)
        # small pointed arches between the arms
        for i in range(12):
            a = petal(i) + pi / 12
            arc = [((.300 + .052 * math.sin(pi * t) ** .7) , (t - .5) * pi / 6 * .86) for t in (q / 8 for q in range(9))]
            uncut(forged([(r * math.cos(a + d), .0, r * math.sin(a + d)) for r, d in arc], (0, 1, 0), .010, .008, edge=0))
    for i in range(12):
        a = petal(i)
        u = V((math.cos(a), 0, math.sin(a)))
        with moving(f"bobbin_{side}_{i}", V((x, y, z)) + u * R0, towards(u), spin="z", ratio=WALK / (2 * pi * .066) * (1 if i % 2 else -1)):
            bobbin()


def fans():
    lines = []
    y1, z1 = GAP
    for s in (-1, 1):
        mine = [w for w in WARP if w * s > 0]
        x, y, z = s * CREEL[0], CREEL[1], CREEL[2]
        spots = []
        for i in range(12):
            u = V((math.cos(petal(i)), 0, math.sin(petal(i))))
            spots.append(V((x, y, z)) + u * (R0 + R1) / 2 + V((0, .062, 0)))
        # sorted as they meet the comb, so that few of them cross
        top = V((s * .585, y1, z1))
        spots.sort(key=lambda p: math.atan2(p.x - top.x, top.z - p.z))
        for i, p in enumerate(spots):
            u = (p - V((x, y + .062, z))).normalized()
            for q in range(4):
                lines.append([p + u * (q - 1.5) * .030 + V((0, -.008, 0)), (mine[4 * i + q], y1, z1)])
    threads("linen", lines, .0030)
    # what the box gives up to the bobbins
    feed = []
    for s in (-1, 1):
        x, y, z = s * CREEL[0], CREEL[1], CREEL[2]
        for i in range(12):
            u = V((math.cos(petal(i)), 0, math.sin(petal(i))))
            feed.append([(x + (i - 5.5) * .004, -4.050, 1.940), V((x, y - .098, z)) + u * (R0 + .02 if u.z < .9 else R0 + .02)])
    threads("linen", feed, .0022)


def arch(s):
    x = s * CREEL[0]
    peak = tip(CLEAR, SPRING, SHARP)
    with placed((x, ARCH_Y, 0), turned(0, 0, pi / 2)):
        forged_arch(CLEAR, .16, SPRING, .034, .046, (0, 0, 0), SHARP, twisted=(1.62, 2.10), collar_=2.48)
        for t in (-1, 1):
            foot_stone(0, t * (CLEAR / 2 + .023), .165, .20, .20)
        lathe("iron_forged", [(0, -.05), (.024, -.05), (.028, -.040), (.018, -.02), (.014, .02), (.022, .035), (.024, .046), (.016, .070), (.006, .12), (0, .17)], (0, 0, peak + .055), sides=14)
    y = ARCH_Y
    # level bar for the axle, its ends wedged through the legs, and the upright under it
    half = CLEAR / 2
    box("iron_forged", (2 * half + .15, .016, .046), (x, y, CREEL[2]), edge=.002, rounds=1)
    for t in (-1, 1):
        wedge((x + t * (half + .058), y, CREEL[2]), (0, 0, -1), (0, 1, 0), .085, .018, .009)
    box("iron_forged", (.040, .016, CREEL[2] - 1.888), (x, y, (CREEL[2] + 1.888) / 2), edge=.002, rounds=1)
    rod("steel", (x, y - .030, CREEL[2]), (x, CREEL[1] + .09, CREEL[2]), .018, 16, .002)
    nut((x, y - .012, CREEL[2]), towards((0, -1, 0)), .032)
    # brass comb where the feeding threads leave the box
    plate("brass", [(-.060, 0), (.060, 0), (.060, .020), (.040, .042), (0, .056), (-.040, .042), (-.060, .020)], .010, (x, -4.050, 1.888), FRONT, edge=.002, rounds=1)


def carrier_box(s):
    """Boarded box in an oak frame: the belt ends inside behind leather strips."""
    x0 = s * BELT
    half, y0, y1 = BOX
    low, high = .60, 1.735
    with placed((x0, 0, 0)):
        for a in (-1, 1):
            for y in (y0 + .04, y1 - .04):
                foot_stone(a * (half - .04), y, .12, .15, .15)
                stopped("oak", .080, .080, .12, high, .011, .06, (a * (half - .04), y, 0))
            for z in (low, high - .045):
                box("oak", (.060, y1 - y0 - .16, .090), (a * (half - .042), (y0 + y1) / 2, z), edge=.004, grain=1, rounds=1)
            # upright boards between the rails
            n = 6
            w = (y1 - y0 - .16) / n
            for i in range(n):
                box("oak", (.018, w - .003, high - low - .13), (a * (half - .046), y0 + .08 + w * (i + .5), (low + high) / 2 - .022), edge=.002, rounds=1, grain=2)
            for z in (low, high - .045):
                for y in (y0 + .04, y1 - .04):
                    peg((a * half, y, z), (a, 0, 0), .009)
        for y in (y0 + .04, y1 - .04):
            box("oak", (2 * half - .16, .060, .090), (0, y, high - .045), edge=.004, rounds=1, grain=0)
        box("oak", (2 * half - .16, .060, .090), (0, y1 - .04, low), edge=.004, rounds=1, grain=0)
        n = 6
        w = (2 * half - .16) / n
        for i in range(n):
            box("oak", (w - .003, .018, high - low - .13), (-half + .08 + w * (i + .5), y1 - .046, (low + high) / 2 - .022), edge=.002, rounds=1, grain=2)
        # the mouth: a pointed arch cut in two boards, leather strips behind it
        clear, spring = .730, 1.36
        line = pointed(clear, spring, 10, .72)
        top = high - .09
        face = [(-half + .08, spring - .12), (-half + .08, top), (half - .08, top), (half - .08, spring - .12)]
        line = [(p, min(q, top - .012)) for p, q in line]
        for t in (-1, 1):
            shape = [(t * clear / 2, 1.10)] + [(t * abs(p), q) for p, q in line[:11]] + [(0, top), (t * (half - .08), top), (t * (half - .08), 1.10)]
            plate("oak_dark", shape[::-t], .030, (0, y0 + .040, 0), FRONT, edge=.003, rounds=1, grain=0)
        for i in range(9):
            q = (i - 4) * .078
            forged([(q, y0 + .068, 1.685), (q, y0 + .072 + .004 * (i % 2), 1.40), (q + .003 * (i % 3 - 1), y0 + .082 + .010 * (i % 2), 1.115)], (1, 0, 0), .074, .005, surface="leather", edge=0)
        # blind arches on the three closed sides, cut from one board each
        for a in (-1, 1):
            span = y1 - y0 - .16
            arcade(span, low + .045, high - .09, (a * (half - .022), (y0 + y1) / 2, 0), Matrix(((0, 0, a), (a, 0, 0), (0, 1, 0))).to_4x4())
        arcade(2 * half - .16, low + .045, high - .09, (0, y1 - .018, 0), Matrix(((-1, 0, 0), (0, 0, 1), (0, 1, 0))).to_4x4())
        # a hipped lid of boards with a lead-grey iron cap, like the roof of a small shrine
        w, d = half + .055, (y1 - y0) / 2 + .055
        m = (y0 + y1) / 2
        box("oak", (2 * w - .03, 2 * d - .03, .024), (0, m, high + .012), edge=.004, rounds=1, grain=0)
        rings = [(w, d, high + .020), (w, d, high + .044), (w * .66, d * .66, high + .078), (w * .30, d * .30, high + .134), (.075, .075, high + .165)]
        points = [V((q * a, m + r * b + (0 if a else 0), z)) for q, r, z in rings for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        # its top stands under the arch, a little south of the middle
        points = [V((p.x + ((CREEL[0] - BELT) * s * (p.z - high - .044) / .121 if p.z > high + .05 else 0), p.y + ((-4.05 - m) * (p.z - high - .044) / .121 if p.z > high + .05 else 0), p.z)) for p in points]
        for i in range(1, 4):
            for q in range(4):                      # each side of its own boards, slightly apart at the hips
                a_, b_, c_, d_ = points[i * 4 + q], points[i * 4 + (q + 1) % 4], points[i * 4 + 4 + (q + 1) % 4], points[i * 4 + 4 + q]
                n = (b_ - a_).cross(d_ - a_).normalized()
                lap = [a_ + (d_ - a_) * -.10 + n * .012, b_ + (c_ - b_) * -.10 + n * .012, c_ + n * .002, d_ + n * .002]
                low_ = [p - n * .014 for p in lap]
                finish(raw(lap + low_, [(0, 1, 2, 3), (7, 6, 5, 4), (1, 0, 4, 5), (2, 1, 5, 6), (3, 2, 6, 7), (0, 3, 7, 4)]), "oak_green", None, 0, grain=0 if q % 2 == 0 else 1)
        for q in range(4):                          # iron straps on the hips
            forged([points[i * 4 + q] + V((0, 0, .016)) for i in (1, 2, 3, 4)], V((points[4 + q].y - m, -points[4 + q].x, 0)), .030, .005, edge=0)


def arcade(span, low, high, place, turn):
    """A board with three narrow pointed openings, laid on the boards behind it."""
    with placed(place, turn):
        n = 3
        w = span / n
        clear = w - .070
        holes = [[(p + w * (i - 1), q) for p, q in arch_outline(clear, low + .060, high - .055 - clear * .87, 1.0, 6)][::-1] for i in range(n)]
        plate("oak", [(-span / 2, low), (span / 2, low), (span / 2, high), (-span / 2, high)], .020, holes=holes, edge=.005, rounds=1, grain=1)


def hood():
    """Low box under the cloth where the finished good comes out: boards on two iron stands, leather strips in the north."""
    y0, y1, half, high = -1.500, -.985, .455, 1.735
    for a in (-1, 1):
        box("oak", (.022, y1 - y0, high - 1.10), (a * half, (y0 + y1) / 2, (high + 1.10) / 2), edge=.003, rounds=1, grain=1)
        for y in (y0 + .08, y1 - .08):
            box("iron_forged", (.010, .034, high - .13), (a * (half + .016), y, .13 + (high - .13) / 2 - .02), edge=.002, rounds=1)
            foot_stone(a * (half + .016), y, .13, .12, .12)
            for z in (1.22, 1.62):
                bolt((a * (half + .021), y, z), towards((a, 0, 0)), .016)
    box("oak", (2 * half - .024, .020, high - 1.12), (0, y0 + .010, (high + 1.12) / 2), edge=.003, rounds=1, grain=0)
    for i in range(3):
        w = (y1 - y0 + .03) / 3
        box("oak", (2 * half + .05, w - .003, .022), (0, y0 + w * (i + .5), high + .009), edge=.003, rounds=1, grain=0)
    box("oak_dark", (2 * half - .024, .030, .060), (0, y1 - .016, high - .032), edge=.004, rounds=1, grain=0)
    for i in range(11):
        q = (i - 5) * .076
        forged([(q, y1 - .006, high - .010), (q, y1 - .002 + .003 * (i % 2), 1.45), (q + .003 * (i % 3 - 1), y1 + .010 + .008 * (i % 2), 1.105)], (1, 0, 0), .073, .005, surface="leather", edge=0)


def belts():
    for s, name in ((-1, "belt_in_1"), (1, "belt_in_2")):
        with placed((s * BELT, -6, 0)):
            belt_end.make(name, "oak", 1.75)
        for y in (-5.75, -4.65):
            with placed((s * BELT, y, 0)):
                belt_trestle.make()
    with placed((0, 6, 0), turned(0, 0, pi)):
        belt_end.make("belt_out", "oak", 7.05, start=True)
    for y in (5.75, 4.25, 2.75, 1.25, -.25):
        with placed((0, y, 0)):
            belt_trestle.make()


def make():
    belts()
    spare(("iron_forged", "oak", "oak_dark", "leather", "bronze", "steel", "stone_cut"), 1.0)
    fans()
    for s in (-1, 1):
        rosette(s)
        arch(s)
        carrier_box(s)
    hood()
    spare()
    spare(("oak", "leather", "stone_cut"), .9)
