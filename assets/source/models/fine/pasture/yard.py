"""The yard of the pasture: the fence of pointed pales with withies woven between them, the gate, the pump with its trough and
the launder that fills the washing trough, a hay rack under its own small roof, a bench for the shears, stepping stones.
"""
from hearth.drive import bent, hull
from pasture.shape import *

SIDE_X, SIDE_Y = 7.86, 7.86                     # the line of the fence
GATE, LEAF = (-4.72, -2.08), 1.24               # the gate in the west: its posts' places along y, width of a leaf
SHAFT_GAP = .56
PUMP = (-3.05, 1.00)
RACK = (4.70, -4.10)


def make():
    fence()
    gate()
    pump()
    hay_rack()
    bench()
    stones()
    eight()


# ------------------------------------------------------------------------------------------------ fence

def fence():
    x, y = SIDE_X, SIDE_Y
    run((-x, SHAFT_GAP), (-x, y), 1)
    run((-x, GATE[1] + .10), (-x, -SHAFT_GAP), 2, first=False)
    run((-x, -y), (-x, GATE[0] - .10), 3, last=False)
    run((-x, -y), (x, -y), 4, first=False)
    run((x, -y), (x, -SHAFT_GAP), 5, first=False)
    run((x, SHAFT_GAP), (x, BYRE_Y - BYRE - .12), 6)
    run((-x, y), (-HALL - .16, y), 7, first=False)


def fence_post(x, y, high=1.42):
    """Squared oak, its head cut to a point with a neck below."""
    w = .05
    ring_ = lambda k, z: [(x + sx * w * k, y + sy * w * k, z) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    rows_ = [ring_(1.15, -.04), ring_(1.15, .16), ring_(1, .20), ring_(1, high - .16), ring_(.74, high - .135), ring_(.74, high - .115), ring_(1, high - .09), (ring_(.05, high))]
    faces = [(3, 2, 1, 0), tuple(range(28, 32))] + [(i * 4 + q, i * 4 + (q + 1) % 4, i * 4 + 4 + (q + 1) % 4, i * 4 + 4 + q) for i in range(7) for q in range(4)]
    finish(raw([p for r in rows_ for p in r], faces), "oak", None, .004, rounds=1, grain=2, sharp=20)


def run(a, b, seed, first=True, last=True):
    """A length of fence from a to b: posts about 2 m apart, two split rails, pales, and five withies woven round them below."""
    d = random.Random(seed)
    a, b = V((*a, 0)), V((*b, 0))
    long, way_ = (b - a).length, (b - a).normalized()
    side = V((-way_.y, way_.x, 0))
    n = max(1, round(long / 1.95))
    spots = [long * i / n for i in range(n + 1)]
    for i, s in enumerate(spots):
        if (i or first) and (i < n or last):
            fence_post(*(a + way_ * s).xy)
    angle = turned(0, 0, math.atan2(way_.y, way_.x)) @ X90
    for s, e in zip(spots, spots[1:]):
        for z in (.62, 1.05):                                       # split rails: three sides, never quite straight
            h = [d.uniform(-.006, .006) for _ in range(4)]
            path = [a + way_ * (s + (e - s) * t) + V((0, 0, z + h[i])) + side * .022 for i, t in enumerate((0, .33, .67, 1))]
            coarse(sweep("oak", path, [(-.016, -.032), (.016, -.036), (.012, .034), (-.014, .024)]))
        m = max(2, round((e - s) / .165))
        places = [s + (e - s) * (k + .5) / m for k in range(m)]
        for k, t in enumerate(places):
            w, high = d.uniform(.031, .038), 1.24 + d.uniform(-.012, .012)
            p = a + way_ * t - side * .010
            coarse(plate("oak", [(-w, .06), (w, .06), (w, high - .085), (0, high), (-w, high - .085)], .019, p, angle @ turned(0, 0, d.uniform(-.008, .008)), edge=0, grain=1))
            for z in (.62, 1.05):
                nail(p - side * .0095 + V((0, 0, z)), -side, .012)
        # withies go before one pale and behind the next
        for r in range(6):
            z, line_ = .135 + .062 * r, [a + way_ * (s + .03) + V((0, 0, .135 + .062 * r))]
            for k, t in enumerate(places):
                line_.append(a + way_ * t + side * (.022 * (-1) ** (k + r) - .010) + V((0, 0, z + d.uniform(-.006, .006))))
            line_.append(a + way_ * (e - .03) + V((0, 0, z)))
            coarse(sweep("oak", line_, [(-.007, -.012), (.007, -.012), (.007, .012), (-.007, .012)]))


# ------------------------------------------------------------------------------------------------ gate

def gate():
    """Two carved posts with a pointed arch of two timbers over them, two leaves that open inwards, a sheep's bell."""
    x = -SIDE_X
    for y in GATE:
        box("stone_cut", (.34, .34, .20), (x, y, .07), edge=.012, rounds=1)
        timber("oak", (x, y, .17), (x, y, 2.30), .20, .20, .022, .22)
        shoe(x, y, .20, .20, .171, .15)
        for z in (.98, 1.86):                                       # carved: two mouldings
            stack_ring(x, y, z, .20)
        # head: a cap and a turned bud with four leaves' points
        box("oak", (.26, .26, .045), (x, y, 2.32), edge=.010, rounds=1)
        lathe("oak", [(.075, 0), (.080, .02), (.048, .045), (.060, .065), (.092, .110), (.090, .150), (.050, .205), (.018, .250), (0, .262)], (x, y, 2.342), sides=16, edge=0)
    middle, wide = sum(GATE) / 2, GATE[1] - GATE[0] - .20
    with placed((x, middle, 0), SIDE):
        pointed_frame_flat("oak", wide, 1.62, 1.72, .10, .085, 0, .56)
    top = 1.72 + math.sqrt((.56 * (wide - .2)) ** 2 - (.56 * (wide - .2) - (wide - .2) / 2) ** 2)
    for y in GATE:
        for z in (1.68, 1.80):
            s = 1 if y < middle else -1
            peg((x - .0425, y + s * .15, z), (-1, 0, 0), .012)
            peg((x + .0425, y + s * .15, z), (1, 0, 0), .012)
    # the bell under the arch
    sweep("iron_forged", bent([(x, middle, top + .03), (x, middle, top - .05)], .01, 2), .006, round_=0)
    lathe("bronze", [(.014, 0), (.030, -.010), (.036, -.050), (.048, -.095), (.056, -.105), (.050, -.105), (.040, -.090), (.028, -.040), (.012, -.016)], (x, middle, top - .045), sides=20)
    lathe("iron_forged", [(0, -.118), (.011, -.112), (.012, -.104), (.003, -.094), (.003, -.03)], (x, middle, top - .045), sides=8)
    for name, y, s in (("south", GATE[0] + .13, 1), ("north", GATE[1] - .13, -1)):
        with moving(f"gate_{name}", (x + .02, y, 0), motion="open", axis="z", amplitude=-95 * s):
            leaf(s)


def stack_ring(x, y, z, wide):
    ring_ = lambda k, h: [(x + sx * wide / 2 * k, y + sy * wide / 2 * k, z + h) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    rows_ = [ring_(.98, 0), ring_(1.16, .018), ring_(1.16, .036), ring_(.98, .054)]
    finish(raw([p for r in rows_ for p in r], [(i * 4 + q, i * 4 + (q + 1) % 4, i * 4 + 4 + (q + 1) % 4, i * 4 + 4 + q) for i in range(3) for q in range(4)]), "oak", None, .003, rounds=1, grain=0, sharp=20)


def leaf(s):
    """A leaf 1.2 m wide: stiles, three rails, a brace, pales whose tops rise to the middle."""
    w = LEAF - .055
    for y in (.035, w - .035):
        box("oak", (.055, .070, 1.14 if y < .1 else 1.24), (0, s * y, .70 if y < .1 else .75), edge=.005, rounds=1)
    for z in (.26, .72, 1.10):
        box("oak", (.040, w - .14, .075), (0, s * w / 2, z), edge=.004, rounds=1)
    beam("oak", (.0, s * .08, .30), (.0, s * (w - .08), 1.05), .036, .060, edge=.003, rounds=1)
    n = 6
    for i in range(n):
        y, high = .07 + (w - .14) * (i + .5) / n, 1.30 + .16 * ((i + .5) / n) ** 2
        plate("oak", [(-.036, .16), (.036, .16), (.036, high - .08), (0, high), (-.036, high - .08)], .020, (-.031, s * y, 0), SIDE, edge=.002, rounds=1, grain=1)
        for z in (.26, .72, 1.10):
            nail((-.041, s * y, z), (-1, 0, 0), .012)
    for z in (.26, 1.10):                                           # strap hinges, on pins in the post
        out = [(-.10, -.014), (.22, -.012), (.34, -.024), (.40, 0), (.34, .024), (.22, .012), (-.10, .014)]
        plate("iron_forged", [(s * a, b) for a, b in out][::s], .007, (.0235, 0, z), SIDE, edge=.001, rounds=1)
        tube("iron_forged", (.024, -s * .10, z - .035), (.024, -s * .10, z + .035), .017, .009, 12, edge=0)
        for a in (.05, .16, .30):
            nail((.027, s * a, z), (1, 0, 0), .012)
    if s > 0:                                                       # latch: a ring and a bar
        tube("iron_forged", (.028, s * (w - .05), .84), (.036, s * (w - .05), .84), .040, .030, 16, edge=0)
        box("iron_forged", (.010, .15, .024), (.030, s * (w + .015), .93), edge=.002, rounds=1)


# ------------------------------------------------------------------------------------------------ water

def pump():
    """A pump bored from one trunk: a lever, an iron spout to the west over the drinking trough, one to the east into the
    launder of the washing trough."""
    x, y = PUMP
    paving(x - 1.62, -2.21, y - .55, y + 2.10, .085, size=.60, border=.24, seed=12)
    box("stone_cut", (.52, .52, .12), (x, y, .13), edge=.012, rounds=1)
    lathe("oak", [(.150, 0), (.158, .02), (.150, .06), (.135, .10), (.128, 1.30), (.140, 1.34), (.140, 1.40), (.120, 1.43)], (x, y, .19), start=pi / 8, end=pi / 8 + 2 * pi, sides=8, edge=.006, rounds=1)
    lathe("iron_forged", [(.126, 0), (.090, .05), (.030, .085), (0, .09)], (x, y, 1.615), start=pi / 8, end=pi / 8 + 2 * pi, sides=8)
    for z in (.36, .92, 1.45):
        lathe("iron_forged", [(.130, -.018), (.146, -.018), (.146, .018), (.130, .018)], (x, y, z), start=pi / 8, end=pi / 8 + 2 * pi, sides=8)
    # the lever on the north side
    for s in (-1, 1):
        plate("iron_forged", hull([(0, 0, .030), (.18, .10, .020)], 5), .010, (x + s * .030, y + .115, 1.42), SIDE, edge=.001, rounds=1)
    rod("iron_forged", (x - .05, y + .295, 1.52), (x + .05, y + .295, 1.52), .009, 8, 0)
    coarse(drawn("iron_forged", [V((x, y + a, b)) for a, b in ((.02, 1.68), (.06, 1.66), (.16, 1.58), (.295, 1.52), (.44, 1.42), (.56, 1.22), (.62, .98), (.63, .86), (.655, .81))], rect(.022, .040), lambda t: 1.1 - .3 * t))
    rod("iron_forged", (x, y + .02, 1.66), (x, y + .02, 1.72), .010, 8, 0)
    # spouts
    for s, z, far_ in ((-1, 1.02, .30), (1, 1.12, .22)):
        path = bent([(x + s * .11, y, z), (x + s * far_, y, z + .015), (x + s * (far_ + .06), y, z - .10)], .05, 5)
        sweep("iron_forged", path, circle(.026, 12), edge=0)
        lathe("iron_forged", [(.025, 0), (.050, 0), (.050, .010), (.034, .016), (.026, .03)], (x + s * .125, y, z), towards((s, 0, 0)), sides=12)
        lathe("iron_forged", [(.026, -.012), (.032, -.010), (.032, .010), (.026, .012)], path[-1] + V((0, 0, .012)), sides=12)
    # drinking trough: one block of stone, hollowed, on two sleepers
    w, long, high = .56, 2.30, .56
    with placed((x - .62 - .12, y + .72, .085)):
        for q in (-.80, .80):
            box("stone_cut", (w - .06, .20, .12), (0, q, .06), edge=.008, rounds=1, grain=0)
        ring_ = lambda k, m, z: [(sx * (w / 2 - k), sy * (long / 2 - m), z) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        rows_ = [ring_(.05, .05, .12), ring_(.015, .015, .20), ring_(0, 0, high - .06), ring_(0, 0, high), ring_(.085, .10, high), ring_(.135, .16, .24)]
        faces = [(3, 2, 1, 0), tuple(range(20, 24))] + [(i * 4 + q, i * 4 + (q + 1) % 4, i * 4 + 4 + (q + 1) % 4, i * 4 + 4 + q) for i in range(5) for q in range(4)]
        finish(raw([p for r in rows_ for p in r], faces), "stone_cut", None, .012, rounds=2, grain=1, sharp=20)
        k = .100
        coarse(sheet("liquid", ring_(k, k + .02, high - .09), [(0, 1, 2, 3)]))
        for q in (-.62, .62):                                       # two iron bands
            for s in (-1, 1):
                box("iron_forged", (.006, .036, .34), (s * (w / 2 + .002), q, .38), edge=0)
                box("iron_forged", (.088, .036, .006), (s * (w / 2 - .040), q, high + .002), edge=0)
    # launder: a hollowed half trunk on a forked stake, down to the notch in the washing trough
    a, b = V((x + .20, y, .985)), V((TROUGH[0] + .085, y, TROUGH[4] + .075))
    shape_ = [(-.095, .055), (-.085, -.030), (-.050, -.066), (.050, -.066), (.085, -.030), (.095, .055), (.072, .055), (.062, -.018), (.036, -.040), (-.036, -.040), (-.062, -.018), (-.072, .055)]
    coarse(sweep("oak", [a.lerp(b, t) for t in (0, .33, .66, 1)], shape_))
    way_ = (b - a).normalized()
    m, up = (a + b) / 2, V((0, 0, -.020))
    coarse(sheet("liquid", [a + up + V((.01, -.055, 0)), b + up + V((0, -.055, 0)), b + up + V((0, .055, 0)), a + up + V((.01, .055, 0))], [(0, 1, 2, 3)]))
    for t in (.10, .52):
        p = a.lerp(b, t)
        low = .085 if t < .3 else FLOOR
        beam("oak", (p.x, p.y, low), (p.x, p.y, p.z - .16), .065, .065, edge=.005, rounds=1)
        plate("oak", [(-.05, -.20), (.05, -.20), (.135, -.02), (.135, .05), (.102, .05), (.090, -.030), (.052, -.069), (-.052, -.069), (-.090, -.030), (-.102, .05), (-.135, .05), (-.135, -.02)], .06, p, SIDE, edge=.004, rounds=1, grain=0)


# ------------------------------------------------------------------------------------------------ rack, bench, stones

def hay_rack():
    """A rack that turns on a post: animals pull hay from all sides under a small thatched roof."""
    x, y = RACK
    n = 12
    for i in range(n):                                              # a round floor of wedge stones
        a, b = 2 * pi * i / n + .004, 2 * pi * (i + 1) / n - .004
        plate("stone_cut", [(1.25 * math.cos(a), 1.25 * math.sin(a)), (1.29 * math.cos((a + b) / 2), 1.29 * math.sin((a + b) / 2)), (1.25 * math.cos(b), 1.25 * math.sin(b)), (.62 * math.cos(b), .62 * math.sin(b)), (.62 * math.cos(a), .62 * math.sin(a))],
              .07, (x, y, .030), edge=.008, rounds=1)
    plate("stone_cut", circle(.615, 12, start=pi / 12), .11, (x, y, .045), edge=.010, rounds=1)
    with placed((x, y, 0)):
        timber("oak", (0, 0, .10), (0, 0, 2.52), .15, .15, .025, .20)
        shoe(0, 0, .15, .15, .101, .12)
        # round foot plate, bars from a small hoop below to a large one above
        lathe("oak", [(.080, .50), (.40, .50), (.42, .52), (.42, .56), (.40, .58), (.080, .58)], sides=24, edge=0)
        lathe("iron_forged", [(.076, .44), (.125, .44), (.125, .50), (.076, .50)], sides=16)
        for r, z in ((.40, .60), (.70, 1.34)):
            ring_ = [(r * math.cos(a), r * math.sin(a), z) for a in (2 * pi * i / 32 for i in range(32))]
            coarse(sweep("oak", ring_, rect(.040, .050), closed=True))
        for i in range(20):
            a = 2 * pi * i / 20
            coarse(rod("oak", (.40 * math.cos(a), .40 * math.sin(a), .56), (.715 * math.cos(a), .715 * math.sin(a), 1.40), .013, 6, 0))
        for i in range(4):
            a = pi / 2 * i + pi / 4
            e = V((math.cos(a), math.sin(a), 0))
            beam("oak", e * .06 + V((0, 0, 1.34)), e * .70 + V((0, 0, 1.34)), .045, .055, edge=.004, rounds=1)
        d = random.Random(3)                                        # hay
        rows_, sides = [(.10, .60), (.37, .62), (.52, .95), (.64, 1.28), (.56, 1.46), (.34, 1.60), (.08, 1.66)], 18
        points = [(r * (1 + d.uniform(-.06, .03)) * math.cos(2 * pi * q / sides), r * (1 + d.uniform(-.06, .03)) * math.sin(2 * pi * q / sides), z + d.uniform(-.03, .03)) for r, z in rows_ for q in range(sides)]
        faces = [(i * sides + q, i * sides + (q + 1) % sides, (i + 1) * sides + (q + 1) % sides, (i + 1) * sides + q) for i in range(len(rows_) - 1) for q in range(sides)]
        for _ in range(420):
            p = V(points[d.randrange(sides * 2, len(points))])
            out = V((p.x, p.y, d.uniform(-.25, .35))).normalized() * d.uniform(.04, .13) + V((d.uniform(-.05, .05), d.uniform(-.05, .05), 0))
            side, k = V((-p.y, p.x, d.uniform(-.2, .2))).normalized() * .006, len(points)
            points += [p - side, p + side, p + out]
            faces.append((k, k + 1, k + 2))
        coarse(sheet("thatch", points, faces))
        # the roof: eight rafters on braces, one round coat
        for i in range(8):
            a = pi / 4 * i
            e = V((math.cos(a), math.sin(a), 0))
            beam("oak", e * .05 + V((0, 0, 2.50)), e * .98 + V((0, 0, 1.93)), .045, .06, edge=.004, rounds=1)
            if i % 2 == 0:
                sweep("oak", [e * (.075 + .56 * (1 - math.cos(t))) + V((0, 0, 1.62 + .50 * math.sin(t))) for t in (pi / 2 * q / 6 for q in range(7))], rect(.045, .05), edge=0)
        profile = [(.05, 2.46), (.55, 2.17), (1.04, 1.86), (1.13, 1.885), (1.15, 1.96), (.90, 2.17), (.60, 2.39), (.30, 2.63), (.12, 2.80), (.05, 2.86), (0, 2.875)]
        sides = 28
        points, uvs, faces = [], [], []
        for i, (r, z) in enumerate(profile):
            points += [(r * (1 + d.uniform(-.008, .008)) * math.cos(2 * pi * q / sides), r * (1 + d.uniform(-.008, .008)) * math.sin(2 * pi * q / sides), z) for q in range(sides)]
        for i in range(len(profile) - 1):
            for q in range(sides):
                faces.append((i * sides + q, i * sides + (q + 1) % sides, (i + 1) * sides + (q + 1) % sides, (i + 1) * sides + q))
                v0, v1 = i * .25, (i + 1) * .25
                uvs.append([(q * .24, -v0), (q * .24 + .24, -v0), (q * .24 + .24, -v1), (q * .24, -v1)])
        coarse(sheet("thatch", points, faces, uv=uvs))
        edge_ = [(3 * sides + q, 3 * sides + (q + 1) % sides, 2 * sides + q, 2 * sides + (q + 1) % sides) for q in range(sides)]
        fringe([V(p) for p in points], edge_, "thatch", d, each=30)
        for r, z in ((.34, 2.605), (.62, 2.385)):                   # hazel rods hold it
            coarse(sweep("oak", [(r * math.cos(2 * pi * i / 24), r * math.sin(2 * pi * i / 24), z + .012) for i in range(24)], rect(.014, .014), closed=True))
        lathe("oak", [(.045, 2.84), (.050, 2.90), (.026, 2.93), (.040, 2.97), (.030, 3.03), (0, 3.10)], sides=8)


def bench():
    """Before the hall: a low bench for the shears, a basket, a sack, a comb on a stake."""
    x, y = 1.25, -2.50
    with placed((x, y, FLOOR)):
        for i in range(3):
            box("oak", (1.30, .125, .038), (0, -.13 + .13 * i, .44), edge=.005, rounds=1)
        for s in (-1, 1):
            shape_ = [(-.19, 0), (-.10, 0), (-.06, .10), (0, .15), (.06, .10), (.10, 0), (.19, 0), (.17, .42), (-.17, .42)]
            plate("oak", shape_, .040, (s * .50, 0, 0), SIDE, edge=.004, rounds=1, grain=1)
        beam("oak", (-.50, 0, .30), (.50, 0, .30), .03, .06, edge=.003, rounds=1)
        # the shears: two blades and the spring that opens them
        with placed((-.18, -.02, .466), turned(0, 0, .5)):
            bow = [(math.cos(a) * .045 - .20, math.sin(a) * .045, 0) for a in (pi / 3 + (4 * pi / 3) * i / 8 for i in range(9))]
            coarse(sweep("iron_forged", [(.0, .016, 0)] + bow + [(.0, -.016, 0)], rect(.007, .012)))
            for s in (-1, 1):
                plate("iron_forged", [(-.01, s * .008), (-.01, s * .026), (.16, s * .008), (.17, s * .001)][::s], .004, (0, 0, .002 * s), edge=0)
    basket((x + .92 - .35, y + .10 - .62 + .5, FLOOR), .20, .27)
    sack((x - .92, y + .06, FLOOR), .42, .4, seed=4)


def stones():
    """Flat stones trodden into the ground, from the gate to the hall and on to the byre and the rack."""
    d = random.Random(11)
    paths = [[(-7.35, -3.40), (-5.6, -3.45), (-3.9, -2.9), (-2.55, -2.35)], [(2.55, -2.45), (3.4, -3.0)], [(2.75, 1.0), (3.6, 2.0), (4.3, 3.35)]]
    for line_ in paths:
        spots = []
        for (a, b), (c, e) in zip(line_, line_[1:]):
            n = max(1, round(math.dist((a, b), (c, e)) / .62))
            spots += [((a + (c - a) * i / n), (b + (e - b) * i / n)) for i in range(n)]
        for i, (x, y) in enumerate(spots + [line_[-1]]):
            n, turn_ = d.randint(6, 8), d.uniform(0, 6)
            r = [d.uniform(.20, .29) for _ in range(n)]
            shape_ = [(r[q] * 1.05 * math.cos(turn_ + 2 * pi * q / n), r[q] * 1.05 * math.sin(turn_ + 2 * pi * q / n)) for q in range(n)]
            plate("stone_cut", shape_, .09, (x + d.uniform(-.05, .05), y + d.uniform(-.12, .12) + .10 * (-1) ** i, -.020 + d.uniform(-.004, .004)), edge=.010, rounds=1)
