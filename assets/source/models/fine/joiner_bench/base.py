"""The floor of flagstones, the three belts, the two corners and the roller tables that lead into the bench."""
import kit
from joiner_bench import motion as m
from joiner_bench.slim import slim
from parts import belt_corner, belt_end, belt_trestle
from parts.belt_straight import *

FLOOR = .045
IN_X = 2.5
ROUND = 1.50


def flags():
    """A round floor that repeats the bench, and a strip of flags under the frames north of it."""
    def stone(outline):
        if area(outline) < 0:
            outline = outline[::-1]
        plate("stone_cut", flat(outline), .075, (0, 0, FLOOR - .0375 + dice().uniform(-.002, .002)), edge=.006, rounds=1, grain=0)
    with placed((0, m.BY, 0)):
        for r0, r1, count, off in ((.350, .955, 12, 0), (.965, ROUND, 24, .5)):
            for i in range(count):
                a, b = 2 * pi * (i + off) / count, 2 * pi * (i + 1 + off) / count
                g0, g1 = .005 / r0, .005 / r1
                stone([(r1 * math.cos(t), r1 * math.sin(t)) for t in (a + g1 + (b - a - 2 * g1) * q / 5 for q in range(6))] +
                      [(r0 * math.cos(t), r0 * math.sin(t)) for t in (b - g0 - (b - a - 2 * g0) * q / 4 for q in range(5))])
    edge = lambda x: m.BY + math.sqrt((ROUND + .010) ** 2 - x * x)
    for c in range(6):
        x0, x1 = -1.5 + .5 * c + .005, -1.5 + .5 * (c + 1) - .005
        low = [(x, edge(x)) for x in (x0 + (x1 - x0) * q / 5 for q in range(6))]
        lines = [.46, .92, 1.36] if c % 2 else [.62, 1.36]
        rows = [y for y in lines if y - max(y for _, y in low) > .10]
        stone(low + [(x1, rows[0] - .005), (x0, rows[0] - .005)])
        for a, b in zip(rows, rows[1:]):
            stone([(x0, a + .005), (x1, a + .005), (x1, b - .005), (x0, b - .005)])


def straight_roller():
    """An oak roller as thick as the cones of the corner in their middle, with two tyres; its axis along z."""
    r, half = belt_corner.RADIUS, IN - .014
    lathe("oak", [(0, -half), (r - .003, -half), (r, -half + .004), (r, half - .004), (r - .003, half), (0, half)], sides=16)
    for z in (-half + .030, half - .030):
        lathe("iron_forged", [(r - .001, z - .011), (r + .0014, z - .010), (r + .0014, z + .010), (r - .001, z + .011)], sides=16)
        many(lambda: lathe("iron_forged", [(.0052, 0), (.0030, .0020), (0, .0026)], sides=5),
             [at((r * math.cos(t), r * math.sin(t), z), towards((math.cos(t), math.sin(t), 0))) @ at((0, 0, .0012)) for t in (pi / 4 * i for i in range(8))])
    rod("iron_forged", (0, 0, -IN - .02), (0, 0, IN + .02), .0075, 8, edge=0)


def table(s):
    """Seven rollers between the corner and the bench. s: -1 west, 1 east."""
    r = belt_corner.RADIUS
    first, last = 2.0, 1.215
    way = -s
    for i in range(7):
        x = s * (1.955 - .108 * i)
        with moving(f"table_{'west' if s < 0 else 'east'}_{i + 1}", (x, m.BY, TOP - r - .0014), towards((0, 1, 0)), spin="z", way=way, radius=round(r, 5), eighth=1):
            straight_roller()
        for t in (-1, 1):
            lathe("bronze", [(.0078, 0), (.0150, 0), (.0165, .003), (.0150, .006), (.0078, .006)], (x, m.BY + t * OUT, TOP - r - .0014), towards((0, t, 0)), sides=12)
    for t in (-1, 1):
        y = m.BY + t * (IN + OUT) / 2
        nose = [(first, -TALL), (first, TALL), (last + .02, TALL), (last, TALL - .02), (last, TALL - .075), (last + .03, TALL - .10), (last + .05, TALL - .14), (last + .11, -TALL)]
        plate("oak", [(s * p, q) for p, q in nose], OUT - IN, (0, y, AXLE), FRONT, edge=.0035, rounds=1, grain=0)
        yo = m.BY + t * (OUT - .0045)
        timber("iron_forged", (s * first, yo, RAIL), (s * (last + .16), yo, RAIL), .009, .024, 0, edge=.002)
        roll = scroll((s * (last + .16), yo, RAIL), (-s, 0, 0), (0, 0, -1), .030, 1.2, 12, .36)
        sweep("iron_forged", roll, rect(.020, .008), edge=0)
        with placed((s * 1.62, m.BY, 0), turned(0, 0, pi / 2)):
            guard_post(0, (t,))
    # the band below that presses on the rollers
    z = TOP - 2 * r - .0075
    timber("leather", (s * first, m.BY + .13 * way * -s, z), (s * (last + .07), m.BY + .13 * way * -s, z), .085, .007, 0, edge=0)
    for x in (1.78, 1.40):
        with placed((s * x, m.BY + .13 * way * -s, z - .0205), X90):
            lathe("oak_dark", [(0, -.046), (.017, -.046), (.017, .046), (0, .046)], sides=10)
        rod("iron_forged", (s * x, m.BY - IN, z - .0205), (s * x, m.BY + IN, z - .0205), .007, 8, edge=0)
    with placed((s * 1.62, m.BY, 0), turned(0, 0, pi / 2)):
        belt_trestle.make()


def corner_post(s):
    """One post under the outer cheek of the corner, with an iron arm to the hub."""
    d = V((s, 1, 0)).normalized()
    hub = V((s * (IN_X - .5), m.BY - .5, 0))
    p = hub + d * (belt_corner.OUTER - .031)
    top = AXLE - TALL
    with placed(p, turned(0, 0, pi / 4)):
        pad = [(0, 0), (0, .052), (.021, .072)]
        from hearth.drive import stack
        stack("stone_cut", pad, .150, .150, edge=.005)
        timber("oak", (0, 0, .070), (0, 0, top), .066, .066, .010, .13, times=1.6)
        shoe(0, 0, .066, .066, .072, .055, .005)
    a, b = p - d * .034 + V((0, 0, top - .16)), hub + d * .10 + V((0, 0, top - .060))
    line = [a, a - d * .05 + V((0, 0, .055)), a - d * .16 + V((0, 0, .090)), b]
    from hearth.frame import forged
    forged(line, (-d.y, d.x, 0), .028, .012)
    nail(p - d * .033 + V((0, 0, top - .15)), -d, .014)


def make():
    flags()
    for s, name in ((-1, "belt_in_1"), (1, "belt_in_2")):
        with placed((s * IN_X, -5, 0)):
            belt_end.make(name, "oak", 3.05)
            for y in (.75, 2.25):
                with placed((0, y, 0)):
                    belt_trestle.make()
        with placed((s * IN_X, m.BY, 0)):
            belt_corner.make("corner_west" if s < 0 else "corner_east", -s)
        corner_post(s)
        table(s)
    with placed((0, 5, 0), turned(0, 0, pi)):
        belt_end.make("belt_out", "oak", 4.75, start=True)
        for y in (.75, 3.25, 4.55):
            with placed((0, y, 0)):
                belt_trestle.make()
    # iron sill between bench and belt
    arc = [(1.183 * math.sin(t), m.BY + 1.183 * math.cos(t)) for t in (-.29 + .58 * i / 10 for i in range(11))]
    plate("iron_forged", arc + [(.325, .088), (-.325, .088)], .010, (0, 0, .994), edge=.002, rounds=1)
    for s in (-1, 1):
        box("iron_forged", (.030, .070, .012), (s * .322, .055, .983), edge=.001)
    slim()
