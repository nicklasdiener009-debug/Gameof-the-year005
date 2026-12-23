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
BOX = (.475, -4.46, -3.44)              # half width, south and north side of the open frame over the belt's end
COPS = 1.76                             # top of its lid, where the cops stand
LEADER = (-3.74, 3.44, .045, 2.10, .40)  # the roller behind a rosette: y, z, radius, x of its middle, half its length


def petal(i):
    return pi / 2 + 2 * pi * (i + .5) / 12


def bobbin():
    """Turned from oak, wound with thread; z runs along it."""
    lathe("oak_dark", [(0, 0), (.030, 0), (.079, .004), (.084, .010), (.080, .017), (.030, .021)], sides=10)
    long = R1 - R0
    lathe("oak_dark", [(.030, long - .021), (.080, long - .017), (.084, long - .010), (.079, long - .004), (.030, long), (0, long)], sides=10)
    line = [(.028, .019)] + [(.068 * (1 - .22 * abs(2 * t - 1) ** 3), .021 + (long - .042) * t) for t in (q / 6 for q in range(7))] + [(.028, long - .019)]
    lathe("linen", line, sides=12)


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
    """From the bobbins to a roller behind the rosette, over it in one even sheet to the comb under the gable; and the yarn
    from the cops on the box up to the bobbins."""
    lines = []
    y1, z1 = GAP
    ry, rz, rr, mid, half = LEADER
    for s in (-1, 1):
        mine = sorted(w for w in WARP if w * s > 0)
        x, y, z = s * CREEL[0], CREEL[1], CREEL[2]
        spots = []
        for i in range(12):
            u = V((math.cos(petal(i)), 0, math.sin(petal(i))))
            spots.append(V((x, y, z)) + u * (R0 + R1) / 2 + V((0, .085, 0)))
        spots.sort(key=lambda p: (round(p.x, 2), p.z))
        even = [s * mid + half * (2 * (j + .5) / len(mine) - 1) for j in range(len(mine))]
        for j, at_roll in enumerate(even):
            spot = spots[j // 4]
            lines.append([spot, (at_roll, ry - rr - .004, rz), (at_roll, ry - (rr + .004) * .7, rz + (rr + .004) * .7), (at_roll, ry, rz + rr + .002), (mine[j], y1, z1)])
        rod("oak", (s * mid - half - .03, ry, rz), (s * mid + half + .03, ry, rz), rr - .004, 14, 0)
        for t in (-1, 1):
            end = s * mid + t * (half + .045)
            rod("steel", (end - t * .02, ry, rz), (end + t * .02, ry, rz), .014, 8, 0)
            tube("iron_forged", (end - t * .014, ry, rz), (end - t * .004, ry, rz), rr + .022, rr - .004, 14, 0)
            forged([(end, ry, rz), (end, ARCH_Y + .12, rz - .02), (s * CREEL[0] + (end - s * CREEL[0]) * .9, ARCH_Y, rz - .08)], (1, 0, 0), .016, .010)
    threads("linen", lines, .0034)
    feed = []
    for s in (-1, 1):
        x, y, z = s * CREEL[0], CREEL[1], CREEL[2]
        cops = [(x + d, -4.09) for d in (-.32, -.20, -.08, .08, .20, .32)]
        for cx, cy in cops:
            lathe("oak_dark", [(0, 0), (.062, 0), (.062, .012), (.014, .018), (.012, .235), (0, .245)], (cx, cy, COPS), sides=10)
            lathe("linen", [(.014, .020), (.056, .030), (.064, .060), (.022, .205), (.014, .212)], (cx, cy, COPS), sides=14)
        for i in range(12):
            u = V((math.cos(petal(i)), 0, math.sin(petal(i))))
            cx, cy = cops[i // 2 if i < 6 else (11 - i) // 2]
            feed.append([(cx, cy, COPS + .21), V((x, y - .098, z)) + u * (R0 + .02 if u.z > 0 else R1)])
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
    box("iron_forged", (.040, .016, CREEL[2] - COPS), (x, y, (CREEL[2] + COPS) / 2), edge=.002, rounds=1)
    rod("steel", (x, y - .030, CREEL[2]), (x, CREEL[1] + .09, CREEL[2]), .018, 16, .002)
    nut((x, y - .012, CREEL[2]), towards((0, -1, 0)), .032)


def carrier_box(s):
    """Open oak frame over the belt's end: one sees the yarn go in; on its lid stand the cops."""
    x0 = s * BELT
    half, y0, y1 = BOX
    low, high = .60, 1.735
    with placed((x0, 0, 0)):
        for a in (-1, 1):
            for y in (y0 + .04, y1 - .04):
                foot_stone(a * (half - .04), y, .12, .15, .15)
                stopped("oak", .070, .070, .12, high, .010, .06, (a * (half - .04), y, 0))
            for z in (low, high - .045):
                box("oak", (.055, y1 - y0 - .14, .080), (a * (half - .042), (y0 + y1) / 2, z), edge=.004, grain=1, rounds=1)
            for y in (y0 + .04, y1 - .04):
                for t, z in ((1, high - .085), ):
                    way = 1 if y < (y0 + y1) / 2 else -1
                    forged([(a * (half - .042), y + way * .03, z - .24), (a * (half - .042), y + way * .08, z - .09), (a * (half - .042), y + way * .24, z)], (1, 0, 0), .024, .010)
                peg((a * half, y, high - .045), (a, 0, 0), .009)
        for y in (y0 + .04, y1 - .04):
            box("oak", (2 * half - .14, .055, .080), (0, y, high - .045), edge=.004, rounds=1, grain=0)
        box("oak", (2 * half - .14, .055, .080), (0, y1 - .04, low), edge=.004, rounds=1, grain=0)
        n = 5
        w = (y1 - y0 + .04) / n
        for i in range(n):
            box("oak_dark", (2 * half + .03, w - .006, .024), (0, y0 - .02 + w * (i + .5), COPS - .012), edge=.003, rounds=1, grain=0)


def hood():
    """Where the finished cloth comes out: a lid on two iron stands, open to the sides, the rolled bolts laid on it."""
    y0, y1, half, high = -1.500, -.985, .455, 1.621
    for a in (-1, 1):
        for y in (y0 + .08, y1 - .08):
            box("iron_forged", (.010, .034, high - .13), (a * (half + .016), y, .13 + (high - .13) / 2 - .02), edge=.002, rounds=1)
            foot_stone(a * (half + .016), y, .13, .12, .12)
        box("oak", (.035, y1 - y0, .050), (a * half, (y0 + y1) / 2, high - .025), edge=.003, rounds=1, grain=1)
    for i in range(3):
        w = (y1 - y0 + .03) / 3
        box("oak", (2 * half + .05, w - .003, .022), (0, y0 + w * (i + .5), high + .009), edge=.003, rounds=1, grain=0)


def bolts():
    """Rolled cloth that leaves: three bolts on a low stand beside the belt at the north end."""
    r, x, y = .095, .72, 5.30
    for t in (-1, 1):
        box("oak", (.44, .050, .045), (x, y + t * .24, .80), edge=.004, grain=0)
        for q in (-1, 1):
            stopped("oak", .050, .050, .0, .78, .008, .05, (x + q * .19, y + t * .24, 0))
    for d, z in ((-.10, 0), (.10, 0), (0, .165)):
        place = (x + d, y, .823 + r + z)
        lathe("linen", [(.030, -.34), (r - .012, -.35), (r, -.335), (r, .335), (r - .012, .35), (.030, .34)], place, X90, sides=20)
        rod("oak_dark", (x + d, y - .37, place[2]), (x + d, y + .37, place[2]), .028, 8, 0)
        for q in (-.20, .20):
            tube("leather", (x + d, y + q - .014, place[2]), (x + d, y + q + .014, place[2]), r + .004, r - .004, 20, 0)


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
    bolts()
    spare()
    spare(("oak", "leather", "stone_cut"), .9)
    lean()
