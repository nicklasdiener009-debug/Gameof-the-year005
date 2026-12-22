"""Splitter and merger: a turntable between four short beds of rollers, 2 x 2 x 2 m; the goods lie at z 1.0.

The table always turns the same way, clockwise seen from above, and is as fast as the belts where the middle of the
goods runs (radius RIDE). A splitter takes goods in from the south; they ride to the west, the north or the east. A
merger takes them from the west, the south and the east to the north. Nothing stays on it.

One train of wheels moves all of it and hangs in sight below the table: a crown wheel of 96 teeth under its rim, on each
side a pinion of 12, a pair of equal bevel wheels, and a leather band that presses on three rollers from below. So a
pinion turns 8 times as fast as the table, and rollers of RIDE / 8 run exactly as fast as the goods. On which side of the
pinion the second bevel wheel sits decides whether the bed runs in or out.

Four posts carry an iron crown whose arrows show from afar where goods go in and out.
Every side is built as the north side, y outwards, and then turned.
"""
from hearth.drive import bevel
from parts.belt_straight import *

RIDE, RING, TEETH, MATE = .34, .56, 96, 12
ROLLER = RIDE * MATE / TEETH
DISC, WALL = .720, .745                      # the table; the inner face of the guard round it
BEDS = (.779, .867, .955)                    # the rollers
BOARD = .908                                 # middle of the ring round the table; below it the wheels are in sight
SHAFT = .830                                 # height of the pinions
POST, SPRING, CROWN = .715, 1.40, 1.750      # the posts' middle, where the arches begin and end
SIDES = {"north": 0, "west": pi / 2, "south": pi, "east": -pi / 2}


def table():
    """Oak wedges in an iron tyre, the guild's wheel in the middle, six flat arms and the crown wheel below."""
    count = 12
    for i in range(count):
        a, b = 2 * pi * i / count + .004, 2 * pi * (i + 1) / count - .004
        gap = lambda r: .0012 / r
        shape = [(r * math.cos(t), r * math.sin(t)) for r, t in
                 [(.110, a + gap(.11))] + [(DISC - .031, a + gap(.69) + (b - a - 2 * gap(.69)) * q / 5) for q in range(6)] + [(.110, b - gap(.11))]]
        # each plank lies along its own radius
        t = (a + b) / 2
        own = [(x * math.cos(t) + y * math.sin(t), y * math.cos(t) - x * math.sin(t)) for x, y in shape]
        plate("oak", own, .036, (0, 0, TOP - .018), turned(0, 0, t), edge=.0022, rounds=1, grain=0)
        for r in (.165, .640):
            for s in ((0,) if r < .3 else (-.18, .18)):
                nail((r * math.cos(t + s), r * math.sin(t + s), TOP - .0022), (0, 0, 1), .012)
    lathe("iron_forged", [(DISC - .030, TOP - .044), (DISC, TOP - .044), (DISC, TOP - .003), (DISC - .003, TOP), (DISC - .027, TOP), (DISC - .030, TOP - .003), (DISC - .030, TOP - .044)], sides=96)
    lathe("iron_forged", [(0, TOP - .04), (.108, TOP - .04), (.108, TOP - .003), (.105, TOP - .001), (.090, TOP - .001), (.088, TOP - .005), (0, TOP - .005)], sides=48)
    plate("bronze", [(r * math.cos(b), r * math.sin(b)) for i in range(8) for f, r in ((-.30, .058), (-.17, .080), (.17, .080), (.30, .058)) for b in (2 * pi * (i + f) / 8,)],
          .006, (0, 0, TOP - .004), holes=[circle(.026, 20)], edge=.001, rounds=1)
    for i in range(6):
        a = 2 * pi * (i + .5) / 6
        w = V((math.cos(a), math.sin(a), 0))
        timber("iron_forged", w * .05 + V((0, 0, TOP - .043)), w * (DISC - .034) + V((0, 0, TOP - .043)), .052, .013, .004, .05, edge=.0015)
    bevel("bronze", TEETH, MATE, 2 * RING / TEETH, (0, 0, SHAFT), (0, 0, 1), (0, 1, 0), gap=True, bore=RING - .075, share=.085, hub=RING - .06)
    tube("iron_forged", (0, 0, SHAFT + .092), (0, 0, TOP - .049), RING + .012, RING - .055, 96, edge=.0015)
    lathe("iron_forged", [(0, .770), (.034, .770), (.034, .830), (.050, .850), (.050, .905), (.095, .935), (.095, TOP - .044), (0, TOP - .044)], sides=32, edge=.0015)


def loop(turn_, idle, thick=.006):
    """The leather band round the pulley and its two idlers: the tight line round three circles, as (y, z)."""
    points = []
    for (y, z), r in ((turn_, ROLLER), *((i, .018) for i in idle)):
        points += [(y + (r + thick / 2) * math.cos(2 * pi * i / 40), z + (r + thick / 2) * math.sin(2 * pi * i / 40)) for i in range(40)]
    points = sorted(points)

    def half(row):
        out = []
        for p in row:
            while len(out) > 1 and (out[-1][0] - out[-2][0]) * (p[1] - out[-2][1]) - (out[-1][1] - out[-2][1]) * (p[0] - out[-2][0]) <= 1e-9:
                out.pop()
            out.append(p)
        return out[:-1]
    return half(points) + half(points[::-1])


def eye(x, y, z, s, r=.0075, big=1.0):
    """A bronze bush in the cheek with a square forged seat."""
    lathe("bronze", [(r, .010), (r * 1.9, .010), (r * 2.1, .007), (r * 2.1, 0)], (x, y, z), towards((s, 0, 0)), sides=14)


def bed(name, side, d):
    """The rollers of one side. d 1 carries out, -1 in."""
    for i, y in enumerate(BEDS):
        with moving(f"{name}_{side}_{i + 1}", (0, y, TOP - ROLLER), spin="x", way=-d, radius=ROLLER):
            r = ROLLER
            lathe("oak", [(0, -.318), (r - .004, -.318), (r, -.314), (r, .314), (r - .004, .318), (0, .318)], turn=Y90, sides=24)
            for s in (-1, 1):
                tube("iron_forged", (s * .296 - .009, 0, 0), (s * .296 + .009, 0, 0), r + .0007, r - .004, 24, edge=0)
            rod("iron_forged", (-.387, 0, 0), (.387, 0, 0), .0072, 10, edge=0)
            many(lambda: lathe("iron_forged", [(.0050, 0), (.0030, .0020), (0, .0026)], sides=5),
                 [at((s * .296, r * math.cos(t), r * math.sin(t)), towards((0, math.cos(t), math.sin(t)))) for s in (-1, 1) for t in (pi / 3 * q for q in range(6))])
    # the way of the force: pinion, bevel pair, pulley
    y0 = BEDS[1]
    small = .0066
    with moving(f"{name}_{side}_pinion", (0, 0, SHAFT), spin="y", way=1, radius=ROLLER):
        bevel("iron_forged", MATE, TEETH, 2 * RING / TEETH, (0, 0, 0), (0, 1, 0), (0, 0, 1), bore=.012, share=.085, hub=.036)
        rod("iron_forged", (0, RING - .075, 0), (0, y0 - .022, 0), .013, 14, edge=.001)
        lathe("iron_forged", [(.013, RING + .018), (.030, RING + .018), (.030, RING + .040), (.013, RING + .044)], turn=towards((0, 1, 0)), sides=20)
        bevel("iron_forged", 14, 14, small, (0, y0, 0), (0, -1, 0), (d, 0, 0), bore=.012, share=.38, hub=.026)
    with moving(f"{name}_{side}_cross", (0, y0, SHAFT), spin="x", way=d, radius=ROLLER):
        bevel("bronze", 14, 14, small, (0, 0, 0), (d, 0, 0), (0, -1, 0), gap=True, bore=.012, share=.38, hub=.026)
        rod("iron_forged", (-.390, 0, 0), (.390, 0, 0), .0115, 14, edge=.001)
        r = ROLLER
        lathe("oak_dark", [(.011, -.034), (r + .010, -.034), (r + .010, -.028), (r, -.026), (r, .026), (r + .010, .028), (r + .010, .034), (.011, .034)], (d * .235, 0, 0), Y90, sides=28)
        for t in (-1, 1):
            lathe("iron_forged", [(.011, .034), (.026, .034), (.024, .046), (.011, .048)], (d * .235, 0, 0), towards((t, 0, 0)), sides=16)
    idle = [(y0 - .078, TOP - 2 * ROLLER - .0065 - .018), (y0 + .078, TOP - 2 * ROLLER - .0065 - .018)]
    line = loop((y0, SHAFT), idle)
    sweep("leather", [(d * .235, *p) for p in line], rect(.050, .006), closed=True)
    for y, z in idle:
        rod("oak_dark", (d * .235 - .032, y, z), (d * .235 + .032, y, z), .0178, 14, edge=.001)
        rod("iron_forged", (d * .235 - .04, y, z), (d * (IN + .004), y, z), .006, 8, edge=0)
    # cheeks of steamed oak, bound where they meet the ring
    for s in (-1, 1):
        x = s * (IN + OUT) / 2
        a = math.sqrt(WALL ** 2 - IN ** 2) + .004
        plate("oak", flat([(a, -TALL), (.952, -TALL)] + [(.952 + .043 * math.sin(t), -TALL + .043 - .043 * math.cos(t)) for t in (pi / 2 * i / 5 for i in range(1, 6))] +
                          [(.952 + .043 * math.cos(t), TALL - .043 + .043 * math.sin(t)) for t in (pi / 2 * i / 5 for i in range(6))] + [(a, TALL)]),
              OUT - IN, (x, 0, AXLE), SIDE, edge=.0035, rounds=1, grain=0)
        for y in BEDS:
            eye(s * OUT, y, TOP - ROLLER, s)
        eye(s * OUT, y0, SHAFT, s, .0118)
        plate("iron_forged", [(-.052, -.022), (.052, -.022), (.036, .026), (0, .036), (-.036, .026)], .005, (s * (OUT + .0025), y0, SHAFT), SIDE, holes=[circle(.0225, 16)], edge=.0012, rounds=1)
        for t in (-1, 1):
            nail((s * (OUT + .005), y0 + t * .040, SHAFT - .012), (s, 0, 0), .011)
    guard_post(.915)
    # the sill between table and rollers
    side_ = [(DISC + .006) * math.sin(t) for t in (math.asin((IN - .003) / (DISC + .006)) * (i / 10 - 1) for i in range(21))]
    shape = [(x, math.sqrt((DISC + .006) ** 2 - x * x)) for x in side_] + [(IN - .003, BEDS[0] - .019), (.003 - IN, BEDS[0] - .019)]
    plate("iron_forged", flat(shape), .006, (0, 0, TOP - .0045), edge=.0008, rounds=1)
    # beam below, with the block that holds the pinion's axle
    y = POST
    timber("oak", (-POST + .04, y, .690), (POST - .04, y, .690), .070, .112, .010, .10, times=1.4)
    for s in (-1, 1):
        plate("iron_forged", [(-.020, 0), (.020, 0), (.014, .10), (-.014, .10)], .005, (s * (IN + OUT) / 2, y - .0375, .690), FRONT, edge=.001)
        peg((s * (POST - .10), y + .035, .705), (0, 1, 0))
        peg((s * (POST - .10), y + .035, .672), (0, 1, 0))
    line = [(-.062, 0), (.062, 0), (.062, .014), (.034, .022)] + [(.034 * math.cos(t), .086 + .034 * math.sin(t)) for t in (pi * i / 8 for i in range(9))] + [(-.034, .022), (-.062, .014)]
    plate("iron_forged", line, .034, (0, y, .746), FRONT, holes=[circle(.0215, 20, (0, .084))], edge=.002, rounds=1)
    tube("bronze", (0, y - .022, SHAFT), (0, y + .022, SHAFT), .0218, .0134, 20, edge=.001)
    for s in (-1, 1):
        nut((s * .049, y, .760), size=.015)


def corner():
    """Guard, post and rib between the north side and the west side."""
    a = math.asin(OUT / (WALL + .015)) + .006
    ring = lambda r, z, n=8: [(-r * math.sin(a + (pi / 2 - 2 * a) * i / n), r * math.cos(a + (pi / 2 - 2 * a) * i / n), z) for i in range(n + 1)]
    sweep("oak", ring(WALL + .015, BOARD), rect(.030, .092), edge=.003)
    # one rail from scroll to scroll: along both beds and round the table
    bar, r = OUT - .0045, WALL + .009
    a0 = math.asin(bar / r)
    bend = [(-r * math.sin(t), r * math.cos(t), RAIL) for t in (a0 + (pi / 2 - 2 * a0) * i / 10 for i in range(11))]
    line = [V((-bar, .952 - (.952 - bend[0][1]) * i / 6, RAIL)) for i in range(6)]
    roll = scroll((-bar, .958, RAIL), (0, 1, 0), (0, 0, -1), .024, 1.25, 14, .36)
    half = roll[::-1] + line
    path = half + [V(p) for p in bend] + [V((-p.y, -p.x, p.z)) for p in half[::-1]]
    for _ in range(2):                                      # the smith bends it round where it leaves the bed
        for i in (len(half) - 1, len(path) - len(half)):
            path[i] = path[i] * .5 + (path[i - 1] + path[i + 1]) * .25
    n, k = len(path) - 1, len(roll)
    end = lambda t: min(t, 1 - t) * n                       # points from the nearer tip
    drawn("iron_forged", path, rect(.024, .009), lambda t: 1.0 - .42 * max(0, 1 - end(t) / k), lambda t: pi / 2 * min(1, max(0, (end(t) - k + 1) / 5)))
    h = math.sqrt(.5)
    out = V((-h, h, 0))
    face = Matrix.Rotation(pi / 4, 4, "Z")
    sweep("iron_forged", ring(WALL + .032, BOARD), rect(.005, .034), edge=.001)
    for q in (1, 4, 7):
        p = V(ring(WALL + .0345, BOARD)[q])
        nail(tuple(p), (p.x, p.y, 0), .013)
    with placed((0, 0, 0), face):               # y looks along the diagonal
        far_ = POST / h
        beam("iron_forged", (0, WALL + .030, BOARD), (0, far_ - .05, BOARD), .030, .012, edge=.002)
        timber("iron_forged", (0, WALL + .0385, BOARD - .040), (0, WALL + .020, RAIL + .010), .024, .007, 0, edge=.0015)
    # post on an iron shoe, stone below it
    x, y = -POST, POST
    timber("oak", (x, y, .030), (x, y, SPRING + .030), .086, .086, .013, .11, times=1.5)
    box("stone_cut", (.150, .150, .040), (x, y, .020), edge=.007)
    shoe(x, y, .086, .086, .041, .11, .006)
    for z in (.27, 1.18):
        for w, l, p in ((.0045, .094, (1, 0)), (.0045, .094, (-1, 0)), (.094, .0045, (0, 1)), (.094, .0045, (0, -1))):
            box("iron_forged", (w, l, .026), (x + p[0] * .0450, y + p[1] * .0450, z), edge=.0012, rounds=1)
    lathe("iron_forged", [(0, 0), (.064, 0), (.066, .006), (.060, .014), (.048, .020), (.044, .034), (.050, .040), (.050, .048), (.032, .060), (.020, .066), (.014, .084), (.021, .096), (.021, .104), (.012, .116), (0, .120)], (x, y, SPRING + .028), sides=28, edge=0)
    # foot beam towards the pillar
    timber("oak_dark", out * .115 + V((0, 0, .075)), out * (POST / h - .055) + V((0, 0, .075)), .090, .085, .012, .09, times=1.3)
    # pierced oak brackets carry both beams
    for turn in (Matrix(), Matrix(((0, -1, 0, 0), (-1, 0, 0, 0), (0, 0, 1, 0), (0, 0, 0, 1)))):
        with placed((0, 0, 0), turn):
            bracket("oak", .27, .30, .034, .038, (x + .043, y, .634), FRONT, bar=.030, edge=.003)
            for q in ((.20, -.015), (.017, -.25)):
                peg((x + .043 + q[0], y + .019, .634 + q[1]), (0, 1, 0), .009)


def low_arch(t):
    """Height of the arches of the crown at t -1..1: steep at the foot, a slight point on top."""
    return SPRING + .045 + (CROWN - SPRING - .045) * ((1 - abs(t) ** 2.3) ** .55 * .90 + .10 * (1 - abs(t)))


def crown(ways):
    """Four arches over the belts, four ribs over the table, on top the arrows."""
    steps = [math.sin(pi / 2 * i / 14) for i in range(-14, 15)]
    wide = POST - .040
    for side, turn in SIDES.items():
        with placed((0, 0, 0), turned(0, 0, turn)):
            sweep("iron_forged", [(wide * t, POST, low_arch(t)) for t in steps], rect(.014, .036), edge=.0025)
            sweep("iron_forged", [(wide * t * (1 - .05 * (1 - abs(t) ** 6)), POST, low_arch(t) - .062 * (1 - abs(t) ** 6)) for t in steps], rect(.008, .014), edge=.0015)
            for t in (-.80, -.45, .45, .80):
                lathe("bronze", [(0, -.018), (.010, -.012), (.013, 0), (.010, .012), (0, .018)], (wide * t * .965, POST, low_arch(t) - .031), sides=12)
            # arm to the boss with its arrow
            a, b = V((0, .055, 1.868)), V((0, POST + .012, CROWN + .026))
            timber("iron_forged", a, b, .024, .014, .003, .04, edge=.0015)
            lathe("iron_forged", [(0, -.030), (.017, -.026), (.022, 0), (.017, .026), (0, .030)], (0, POST, CROWN + .012), sides=16)
            d = ways[side]
            line = [(-.024, -.215), (0, -.185), (.024, -.215), (.024, .035), (.092, .010), (0, .215), (-.092, .010), (-.024, .035)]
            slope = math.atan2(b.z - a.z, b.y - a.y)
            with placed((0, .395, a.z + (.395 - a.y) * math.tan(slope) + .0135), turned(slope) @ turned(0, 0, 0 if d > 0 else pi)):
                plate("bronze", line, .012, edge=.002, rounds=1)
                for y in (-.12, .055):
                    rivet((0, y, .006), radius=.009)
        with placed((0, 0, 0), turned(0, 0, turn + pi / 4)):
            far_ = POST * math.sqrt(2) - .055
            curve = [(0, far_ * t, low_arch(t) + .085 * (1 - t ** 1.5)) for t in [i / 40 for i in range(3, 20, 4)] + [math.sin(pi / 2 * i / 14) for i in range(5, 15)]]
            sweep("iron_forged", curve, rect(.013, .030), edge=.0025)
    lathe("iron_forged", [(0, 1.800), (.020, 1.804), (.030, 1.816), (.072, 1.826), (.078, 1.834), (.078, 1.880), (.070, 1.888), (.040, 1.896), (.030, 1.906), (0, 1.906)], sides=40)
    lathe("bronze", [(.024, 1.904), (.018, 1.914), (.014, 1.924), (.030, 1.944), (.032, 1.954), (.026, 1.966), (.010, 1.976), (.007, 1.990), (0, 1.998)], sides=24)


def make(name, ways):
    """ways: for every side 1 where goods leave, -1 where they come in."""
    with moving(f"{name}_table", spin="z", way=-1, radius=RIDE):
        table()
    for side, turn in SIDES.items():
        with placed((0, 0, 0), turned(0, 0, turn)):
            bed(name, side, ways[side])
            corner()
    # the pillar the table turns on
    lathe("oak_dark", [(0, .032), (.120, .032), (.120, .125), (.100, .140), (.072, .160), (.066, .190), (.082, .230), (.088, .300), (.078, .400), (.060, .520), (.054, .600), (.066, .618), (.066, .640), (.056, .650), (.056, .690), (0, .690)], sides=40, edge=.002)
    lathe("iron_forged", [(.058, .640), (.069, .640), (.069, .672), (.058, .672)], sides=36)
    lathe("iron_forged", [(.121, .060), (.124, .062), (.124, .098), (.121, .100)], sides=40)
    lathe("bronze", [(0, .688), (.074, .688), (.078, .694), (.078, .712), (.060, .722), (.056, .756), (.060, .764), (.060, .769), (0, .769)], sides=36, edge=.001)
    lathe("stone_cut", [(0, 0), (.175, 0), (.175, .026), (.168, .033), (0, .033)], sides=40)
    crown(ways)
