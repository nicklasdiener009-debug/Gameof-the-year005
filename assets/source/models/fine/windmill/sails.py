"""The four sails on their iron cross. Each is a slender lattice on one long whip, twisted from 20 degrees at the root to
5 at the tip, so that every part meets the wind it feels. Before the whip lie thin boards, behind it linen on the inner two
thirds; the rest of the cloth is rolled up, as for a fresh wind. They turn against the clock, seen from the front."""
from hearth import drive
from parts.shared import *
from windmill.sizes import *

GROUND = False
FIRST, LAST, BARS = 1.36, 5.72, 12          # the lattice along the whip
TRAIL, LEAD = -1.30, .30                    # its two edges
REEF = 7                                    # the cloth lies over so many fields
START = math.radians(24)                    # how the sails stand at rest


def twist(r):
    t = min(1, max(0, (r - FIRST) / (LAST - FIRST)))
    return math.radians(20 - 15 * (1 - (1 - t) ** 1.5))


def spot(r, s, lift=0.0):
    """A point of the sail: r along the whip, s across it (forward is +), lift towards the wind."""
    a = twist(r)
    return V((r, s * math.cos(a) - lift * math.sin(a), s * math.sin(a) + lift * math.cos(a)))


def bar_at(i):
    return FIRST + (LAST - FIRST) * i / (BARS - 1)


def ribbon(surface, places, wide, thick, edge=0, **more):
    """A thin batten along the sail that follows its twist. places: [(r, s, lift)] of its middle line."""
    rings = [[spot(r, s + x, lift + z) for x, z in rect(wide, thick)] for r, s, lift in places]
    n = len(rings)
    faces = [(i * 4 + q, i * 4 + (q + 1) % 4, i * 4 + 4 + (q + 1) % 4, i * 4 + 4 + q) for i in range(n - 1) for q in range(4)]
    return solid([p for ring in rings for p in ring], faces + [(0, 1, 2, 3), tuple(range(4 * n - 4, 4 * n))], surface, None, edge, grain=0, **more)


def sail(seed):
    d = random.Random(seed)
    # the whip: square at the cross, slim at the tip; it lies behind the lattice
    rings, steps = [], [(.16, .150, .150), (1.0, .150, .150), (1.25, .140, .140), (2.6, .118, .122), (4.2, .090, .098), (LAST + .06, .060, .070)]
    for r, w, h in steps:
        turn = twist(r) if r > 1 else twist(FIRST)
        c, s = math.cos(turn), math.sin(turn)
        rings.append([V((r, y * c - z * s, y * s + z * c)) for y, z in frame8(w, h)])
    n = len(rings)
    faces = [(i * 8 + q, i * 8 + (q + 1) % 8, i * 8 + 8 + (q + 1) % 8, i * 8 + 8 + q) for i in range(n - 1) for q in range(8)]
    coarse(solid([p for ring in rings for p in ring], faces + [tuple(range(8)), tuple(range(8 * n - 8, 8 * n))], "oak", None, 0, grain=0), 1.5)
    half = lambda r: (.140 + (.060 - .140) * (r - 1.25) / (LAST - 1.25)) / 2
    # bars through the whip, near its front
    deep = lambda r: half(r) * .35
    for i in range(BARS):
        r = bar_at(i)
        a, b = spot(r, TRAIL - .035, deep(r)), spot(r, LEAD + .02, deep(r))
        up_ = spot(r, 0, 1) - spot(r, 0, 0)
        turn = Matrix((V((1, 0, 0)), (b - a).normalized().cross(V((1, 0, 0))), (b - a).normalized())).transposed().to_4x4()
        timber("oak", a, b, .036, .030, .006, .05, turn=turn)
        for s in (-1, 1):                                   # wedges that hold the bar in the whip
            drive.wedge(spot(r, s * half(r) * 1.02, deep(r) + .021), (0, 0, -1), (1, 0, 0), .050, .020, .010, "oak_dark")
    fine = lambda a, b: [a + (b - a) * q / 14 for q in range(15)]
    for s, w in ((-.46, .030), (-.88, .030), (TRAIL, .038)):        # battens behind the bars
        ribbon("oak", [(r, s, deep(r) - .0265) for r in fine(FIRST - .05, LAST + .04)], w, .022)
        for i in range(BARS):
            drive.nail(tuple(spot(bar_at(i), s, deep(bar_at(i)) + .015)), None, .014)
    ribbon("oak", [(r, LEAD - .01, deep(r) - .0265) for r in fine(FIRST - .05, LAST + .04)], .034, .022)
    # the boards in front of the whip, three lengths, lying on the bars
    for a, b in ((0, 4), (4, 8), (8, BARS - 1)):
        for lo, hi in ((.10, .195), (.200, .295)):
            r0, r1 = bar_at(a) + (.004 if a else -.05), bar_at(b) - (.004 if b < BARS - 1 else -.04)
            ribbon("oak", [(r, (lo + hi) / 2, deep(r) + .021) for r in [r0 + (r1 - r0) * q / 5 for q in range(6)]], hi - lo, .010)
    cloth(d, deep, half)
    # tip: a small iron shoe on the whip
    kit.box("iron_forged", (.045, .068, .076), (LAST + .035, 0, 0), turned(twist(LAST)), edge=.002, rounds=1)
    # forged straps that hold the whip in the cross
    for r in (.44, .72, .95):
        drive_band(r)


def frame8(w, h, c=.012):
    x, y = w / 2, h / 2
    return [(x - c, -y), (x, -y + c), (x, y - c), (x - c, y), (-x + c, y), (-x, y - c), (-x, -y + c), (-x + c, -y)]


def drive_band(r):
    turn = turned(twist(FIRST))
    with placed((r, 0, 0), turn @ Y90):
        plate("iron_forged", rect(.172, .172), .046, holes=[rect(.149, .149)], edge=.002, rounds=1)


def cloth(d, deep, half):
    """Linen over the bars, drawn into the fields by the wind, its end rolled round itself, laced to the outer batten."""
    a, b = TRAIL - .012, -.085
    r0, r1 = FIRST - .03, bar_at(REEF) - .05
    m, n = 48, 12
    front, back, wave = [], [], d.random() * 6
    each = (LAST - FIRST) / (BARS - 1)
    for i in range(m + 1):
        r = r0 + (r1 - r0) * i / m
        in_field = abs(math.sin(pi * (r - FIRST) / each))
        for j in range(n + 1):
            t = j / n
            s = a + (b - a) * t
            sag = -.024 * in_field ** .8 * math.sin(pi * min(1, max(0, t))) ** .5
            ripple = .006 * (1 + math.sin(7 * t + r * 5 + wave) * math.cos(3 * t - r * 9))
            lift = deep(r) + .026 + sag + ripple
            front.append(spot(r, s, lift + .003))
            back.append(spot(r, s, lift))
    k = (m + 1) * (n + 1)
    quad = lambda i, j: i * (n + 1) + j
    faces = [(quad(i, j), quad(i + 1, j), quad(i + 1, j + 1), quad(i, j + 1)) for i in range(m) for j in range(n)]
    faces += [tuple(q + k for q in f) for f in faces]
    rim = [quad(i, 0) for i in range(m)] + [quad(m, j) for j in range(n)] + [quad(i, n) for i in range(m, 0, -1)] + [quad(0, j) for j in range(n, 0, -1)]
    faces += [(p, q, q + k, p + k) for p, q in zip(rim, rim[1:] + rim[:1])]
    coarse(solid(front + back, faces, "linen", None, 0, grain=0), 8)
    # what is not needed, rolled up and tied
    r = r1 + .035
    line = [spot(r + .010 * math.sin(4 * q), a + (b - a) * q, deep(r) + .058 + .004 * math.sin(11 * q)) for q in (i / 14 for i in range(15))]
    roll = sweep("linen", line, [(x * (1 + .10 * math.sin(3 * i)), y) for i, (x, y) in enumerate(circle(.042, 12))])
    coarse(roll, 2)
    for q in (.10, .34, .58, .82):
        p = line[0].lerp(line[-1], q)
        way = (line[-1] - line[0]).normalized()
        sweep("rope", [p + turn_(way, t) * .049 for t in (2 * pi * i / 10 for i in range(10))], .006, closed=True, round_=-1)
    # lacing along the outer batten and to the whip
    for i in range(REEF):
        for f in (.25, .75):
            r = bar_at(i) + each * f
            p = spot(r, TRAIL, deep(r) - .012)
            sweep("rope", [p + spot(r, .030 * math.cos(t), .040 * math.sin(t)) - spot(r, 0, 0) for t in (2 * pi * q / 8 for q in range(8))], .0045, closed=True, round_=-1)


def turn_(way, t):
    x = way.cross(V((0, 0, 1))).normalized()
    return x * math.cos(t) + way.cross(x) * math.sin(t)


def cross():
    """The cast head on the shaft: four boxes for the whips, webs between them, a bronze nose with four stays."""
    lathe("iron_cast", [(0, -.24), (.165, -.24), (.185, -.22), (.195, -.13), (.225, -.105), (.225, .105), (.195, .13), (.150, .165), (.090, .19), (.085, .50), (0, .50)], sides=40)
    for i in range(4):
        with placed((0, 0, 0), turned(0, 0, START + pi / 2 * i)):
            turn = turned(twist(FIRST))
            with placed((0, 0, 0), turn):
                # an open trough: a back plate and two cheeks, narrower outwards
                for s in (-1, 1):
                    plate("iron_cast", [(.17, -.105), (1.05, -.092), (1.10, -.080), (1.10, -.020), (.62, .035), (.17, .085)], .018, (0, s * .0855, 0), FRONT, edge=.004, rounds=1)
                plate("iron_cast", [(.17, -.095), (1.06, -.095), (1.10, -.07), (1.10, .07), (1.06, .095), (.17, .095)], .020, (0, 0, -.0865), edge=.004, rounds=1)
                for r in (.58, .84, 1.03):
                    for s in (-1, 1):
                        drive.nut((r, s * .0945, -.045), towards((0, s, 0)), .030)
            rod("iron_forged", (.055, 0, .455), (2.52, 0, .085), .0105, 12, 0)         # the stay
            with placed((2.52, 0, 0), turned(twist(2.52)) @ Y90):
                plate("iron_forged", rect(.146, .142), .045, holes=[rect(.123, .119)], edge=.002, rounds=1)
            kit.box("iron_forged", (.055, .020, .055), (2.51, -.012, .078), edge=.003, rounds=1)
            # a web between two boxes, with a pointed light
        with placed((0, 0, 0), turned(0, 0, START + pi / 2 * i + pi / 4)):
            shape = [(.18, -.17), (.36, -.30), (.42, -.22), (.38, 0), (.42, .22), (.36, .30), (.18, .17)]
            plate("iron_cast", shape, .030, (0, 0, -.03), holes=[[(.24, -.085), (.33, -.045), (.355, 0), (.33, .045), (.24, .085)]], edge=.005, rounds=1)
    lathe("bronze", [(.084, .40), (.105, .405), (.112, .42), (.112, .47), (.105, .485), (.095, .50), (.088, .545), (.060, .59), (.030, .615), (.022, .64), (.026, .665), (.014, .69), (0, .70)], sides=32)


def make():
    with moving("sails", tuple(CROSS + WIND * HUB), AXLE, spin="z", ratio=SAILS):
        cross()
        for i in range(4):
            with placed((0, 0, 0), turned(0, 0, START + pi / 2 * i)):
                sail(i)
