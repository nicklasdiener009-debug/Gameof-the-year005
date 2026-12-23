"""The way of the goods through the house: the track that carries the slabs from bay to bay, the grates and the scrapers
under it, the case in the west where a finished slab is rinsed and taken over, and the ends of the three belts.

The track is an endless chain of oak plates round two six sided drums, 45 plates in all. It stands still while saw and
engine work and moves on by nine plates, one bay, while their tools are up. The drum in the case drives it.

Dust, sand and chips fall before the track on iron grates. Under them a scraper drags them east in a stone channel; a second
one takes them over and climbs north, under the drive shaft, to the head of the dust belt."""
from carving_shop import linkage as k
from carving_shop.common import *
from carving_shop.common import ROUND
from parts import belt_end, belt_trestle

PLATE = STEP / 9
COUNT = 45
R = PLATE * 6 / (2 * pi) * 1.0
THICK = .034
AXLE = BED - THICK - R
EAST = 3.74
WEST = EAST - (COUNT * PLATE - 2 * pi * R) / 2
Y = FACE + DEEP / 2                                 # middle of the track
WIDE = .40
GRATE = .56                                         # height of the grates
DUST_X, OUT_X = 2.5, -2.5
SCRAPES = 1 / 3                                     # metres a scraper goes in one turn of the shaft


class Way:
    """A closed way round two wheels in a plane: (a0, b0) to (a1, b1), radius r. at(s) gives place and heading; it runs out
    along the lower side and back above."""

    def __init__(self, a, b, r):
        self.a, self.b, self.r = V(a), V(b), r
        self.d = (self.b - self.a).normalized()
        self.n = V((self.d.y, -self.d.x))           # to the lower side
        self.run = (self.b - self.a).length
        self.long = 2 * self.run + 2 * pi * r

    def at(self, s):
        s %= self.long
        arc = pi * self.r
        if s < self.run:
            return self.a + self.d * s + self.n * self.r, self.d
        s -= self.run
        for c, sign in ((self.b, 1), (self.a, -1)):
            if s < arc:
                t = s / self.r
                return c + (self.n * math.cos(t) + self.d * math.sin(t)) * self.r * sign, (self.d * math.cos(t) - self.n * math.sin(t)) * sign
            s -= arc
            if s < self.run:
                return self.b - self.d * s - self.n * self.r, -self.d
            s -= self.run
        return self.at(s)


TRACK = Way((WEST, AXLE), (EAST, AXLE), R)
FLOOR_RUN = Way((-.70, FLOOR + .135), (2.30, FLOOR + .135), .070)
CLIMB = Way((-2.25, FLOOR + .125), (1.42, 1.32), .085)
FLIGHTS, STEPS_ = round(FLOOR_RUN.long / .30), round(CLIMB.long / .30)
# the climbing wheels go a whole number of times round in a round of the work, so that nothing jumps at its end
CLIMB_TURNS = round(round(ROUND * STEPS_ * SCRAPES / CLIMB.long) * CLIMB.long / STEPS_ / (2 * pi * CLIMB.r))


def plate_place(s):
    """A plate of the track after s metres; above it runs west."""
    p, d = TRACK.at(s)
    x = V((d.x, 0, d.y))
    z = V((0, 1, 0)).cross(x) * -1                  # outwards: below on the lower run, above on the upper
    return at((p.x, Y, p.y), Matrix((x, z.cross(x), z)).transposed().to_4x4())


def flight_place(s):
    p, d = FLOOR_RUN.at(s)
    x = V((d.x, 0, d.y))
    z = V((0, 1, 0)).cross(x) * -1
    return at((p.x, GY, p.y), Matrix((x, z.cross(x), z)).transposed().to_4x4())


def step_place(s):
    p, d = CLIMB.at(s)
    y = V((0, d.x, d.y))
    x = V((1, 0, 0))
    z = x.cross(y) * -1
    return at((DUST_X, p.x, p.y), Matrix((-x, y, z)).transposed().to_4x4())


GY = -2.52                                          # middle of the channel


def track():
    # plate 9 n stands with its joint in the middle under a slab
    with moving("track_plate", plate_place(0).translation, plate_place(0).to_3x3().to_4x4(), loops="track", count=COUNT):
        timber("oak", (0, -WIDE / 2, THICK / 2), (0, WIDE / 2, THICK / 2), PLATE - .012, THICK - .003, .005, .02, edge=.002)
        for s in (-1, 1):
            box("iron_forged", (PLATE - .008, .030, THICK + .002), (0, s * (WIDE / 2 - .012), THICK / 2 - .001), edge=.003)
            box("iron_forged", (PLATE * .62, .020, .026), (0, s * .12, -.012), edge=.003)
            for t in (-1, 1):
                rivet((t * .09, s * .12, THICK - .001), UP, .010)
                rivet((t * .07, s * (WIDE / 2 - .012), THICK), UP, .007)
        rod("iron_forged", (PLATE / 2, -.15, -.010), (PLATE / 2, .15, -.010), .008, 8, edge=0)
    for name, x in (("east", EAST), ("west", WEST)):
        with moving(f"track_drum_{name}", (x, Y, AXLE), loops="drum"):
            with placed(turn=X90):
                for y in (-.12, .12):
                    r = R * math.cos(pi / 6) - .012
                    line = []
                    for i in range(6):
                        a = pi / 3 * i
                        for f, q in ((-.45, r - .004), (-.12, r + .020), (0, r + .006), (.12, r + .020), (.45, r - .004)):
                            line.append((q * math.cos(a + f), q * math.sin(a + f)))
                    plate("iron_cast", line, .030, (0, 0, y), holes=[circle(.040, 8, (.145 * math.cos(pi / 3 * i + .52), .145 * math.sin(pi / 3 * i + .52))) for i in range(6)], edge=.003)
                    lathe("iron_cast", [(.024, y - .035), (.052, y - .035), (.052, y + .035), (.024, y + .035)], sides=20)
                rod("steel", (0, 0, -.31), (0, 0, .31), .024, 18, edge=.002)
                for s in (-1, 1):
                    lathe("gold", [(0, s * .31), (.018, s * .31), (.010, s * .322), (0, s * .324)][::s], sides=12)


def side(y, s):
    """One side of the bed: a cast wall of pointed arches with gilded edges, on low stone. s: the way it looks."""
    x0, x1 = -1.22, 4.10
    low, top = FLOOR + .30, 1.135
    count = 14
    each = (x1 - x0) / count
    spring = low + .24
    holes = []
    for i in range(count):
        m = x0 + each * (i + .5)
        w = each - .070
        if abs(m - 0) < .30 and s < 0:
            continue
        holes.append([(m + a, b) for a, b in flat([(-w / 2, low + .06), (w / 2, low + .06)] + pointed(w, spring, 8, 1.0)[::-1])])
    mouth = [(a, b) for a, b in flat([(-.40, low + .02), (.40, low + .02), (.40, 1.06), (-.40, 1.06)])]
    plate("iron_cast", [(x0, low), (x1, low), (x1, top), (x0, top)], .026, (0, y, 0), FRONT, holes=holes + ([mouth] if s < 0 else []), edge=.003)
    for h in holes:
        beaded((0, y + s * .013, 0), None, h + h[:1], .0055)
    for z, r, sf in ((top, .020, "iron_cast"), (low + .008, .018, "iron_cast"), (top - .045, .007, "gold")):
        sweep(sf, [(x0, y + s * .010, z), (x1, y + s * .010, z)], r, round_=0)
    for i in range(count // 2 + 1):
        x = x0 + 2 * each * i
        if s < 0 and abs(x) < .45:
            continue
        stack("stone_cut", [(0, FLOOR), (0, low - .06), (.02, low - .03), (.02, low)], .20, .16, (x, y + s * .01, 0), edge=.005)
        box("iron_cast", (.050, .050, top - low), (x, y + s * .006, (top + low) / 2), edge=.005)
        lathe("gold", [(0, 0), (.024, 0), (.028, .008), (.018, .018), (.010, .030), (0, .036)], (x, y + s * .006, top + .015), sides=14)
    for i in range(count):                          # rollers on which the plates run
        x = x0 + each * (i + .5)
        rod("iron_forged", (x, y - s * .012, BED - THICK - .040), (x, y - s * .060, BED - THICK - .040), .020, 12, edge=.002)


def bed():
    side(Y - .245, -1)
    side(Y + .245, 1)
    x0, x1 = -1.22, 4.10
    for i in range(7):
        x = x0 + .35 + i * .77
        rod("iron_forged", (x, Y - .245, .62), (x, Y + .245, .62), .013, 10, edge=0)
        rod("iron_forged", (x, Y - .245, .98), (x, Y + .245, .98), .013, 10, edge=0)
    for s in (-1, 1):                               # bearings of the open drum
        lathe("bronze", [(.0245, -.030), (.042, -.030), (.046, -.024), (.046, .024), (.042, .030), (.0245, .030)], (EAST, Y + s * .258, AXLE), X90, sides=24)
        for t in range(4):
            a = pi / 4 + pi / 2 * t
            nut((EAST + .068 * math.cos(a), Y + s * .260, AXLE + .068 * math.sin(a)), towards((0, s, 0)), .016)


def grates():
    """Iron grates before the track on a stone channel."""
    y0, y1 = -2.84, Y - .27
    for a, b in ((-1.18, -.44), (.44, 1.86), (1.90, 4.06)):
        coarse(many(lambda: box("iron_forged", (.010, y1 - y0 - .04, .030), edge=0), [V((a + .05 + (b - a - .10) * i / round((b - a) / .045), (y0 + y1) / 2, GRATE)) for i in range(round((b - a) / .045) + 1)]))
        for y in (y0 + .015, y1 - .015):
            box("iron_forged", (b - a, .026, .040), ((a + b) / 2, y, GRATE), edge=.003)
        for x in (a + .012, b - .012):
            box("iron_forged", (.024, y1 - y0, .040), (x, (y0 + y1) / 2, GRATE), edge=.003)
        # chips and dust lie on them, a few courses deep below the tools
        d = dice()
        n = int((b - a) * 95)
        spots = []
        for _ in range(n):
            x, y = d.uniform(a + .05, b - .05), y1 - .03 - abs(d.gauss(0, .16))
            if y > y0 + .04:
                spots.append(at((x, y, GRATE + .018), turned(d.uniform(-.5, .5), d.uniform(-.5, .5), d.random() * 6)) @ Matrix.Diagonal((d.uniform(.5, 1.7), d.uniform(.5, 1.2), d.uniform(.4, 1), 1)))
        coarse(many(lambda: finish(raw([(-.016, -.008, -.003), (.017, -.006, -.004), (.010, .011, -.003), (-.012, .008, -.004), (.002, .001, .008)], [(3, 2, 1, 0), (0, 1, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4)]), "marble", edge=0), spots))
    # posts of the grates, a low wall of dressed stone in front with pointed vents
    for a, b in ((-1.24, -.42), (.42, 4.12)):
        n = round((b - a) / .62)
        for i in range(n):
            x0 = a + (b - a) * i / n
            w = (b - a) / n
            hole = [(p, q) for p, q in flat([(-.09, .06), (.09, .06)] + pointed(.18, .17, 7)[::-1])]
            plate("stone_cut", rect_at(-w / 2 + .002, 0, w / 2 - .002, GRATE - .035 - FLOOR), .12, (x0 + w / 2, y0 - .045, FLOOR), FRONT, holes=[hole], edge=.007)
            beaded((x0 + w / 2, y0 - .106, FLOOR), None, hole + hole[:1], .006)
        box("stone_cut", (b - a + .04, .17, .045), ((a + b) / 2, y0 - .045, GRATE - .012), edge=.010)


def rect_at(x0, y0, x1, y1):
    return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]


def heap(x0, x1, y0, y1, z, high, cells=(16, 5), surface="lime"):
    """Dust that lies in a channel."""
    from mathutils import noise
    nx, ny = cells
    points = []
    for i in range(nx + 1):
        for j in range(ny + 1):
            u, v = i / nx, j / ny
            p = V((x0 + (x1 - x0) * u, y0 + (y1 - y0) * v, 0))
            points.append((p.x, p.y, z + high * (.45 + .55 * math.sin(pi * v)) * (.6 + .8 * noise.noise(p * 5)) * (min(1, 5 * min(u, 1 - u)) * .8 + .2)))
    finish(raw(points, [(i * (ny + 1) + j, (i + 1) * (ny + 1) + j, (i + 1) * (ny + 1) + j + 1, i * (ny + 1) + j + 1) for i in range(nx) for j in range(ny)]), surface, edge=0)


def scrapers():
    # the channel under the grates
    box("stone_cut", (3.75, .60, .05), (.94, GY, FLOOR + .025), edge=.006)
    heap(-1.1, 2.2, GY - .24, GY + .24, FLOOR + .052, .05, (30, 6), "marble")
    with moving("flight", flight_place(0).translation, flight_place(0).to_3x3().to_4x4(), loops="flight", count=FLIGHTS):
        box("oak_dark", (.022, .40, .052), (0, 0, .006), edge=.003)
        for s in (-1, 1):
            box("iron_forged", (.29, .016, .010), (.0, s * .15, -.028), edge=.002)
            box("iron_forged", (.034, .030, .046), (0, s * .15, 0), edge=.002)
    # the climbing one: an open trough of oak with iron lips
    a, b = CLIMB.a, CLIMB.b
    d, n = CLIMB.d, CLIMB.n
    turn_ = turned(math.atan2(d.y, d.x), 0, 0)
    long, mid = CLIMB.run + .10, (a + b) / 2
    with placed((DUST_X, mid.x, mid.y), turn_):
        box("oak", (.50, long, .030), (0, 0, -.085 - .058), edge=.004)
        for s in (-1, 1):
            timber("oak", (s * .262, -long / 2, -.010), (s * .262, long / 2, -.010), .036, .30, .008, .10, edge=.003)
            box("iron_forged", (.046, long, .010), (s * .262, 0, .144), edge=.002)
            for i in range(4):
                box("iron_forged", (.050, .040, .310), (s * .262, -long / 2 + .30 + (long - .60) * i / 3, -.010), edge=.003)
        for i in range(4):
            y = -long / 2 + .30 + (long - .60) * i / 3
            box("iron_forged", (.56, .030, .014), (0, y, -.168), edge=.002)
        heap(-.22, .22, -long / 2 + .1, long / 2 - .2, -.127, .035, (5, 24), "marble")
    for y, turn_ in ((a, 0), (b, 1)):
        pass
    with moving("step", step_place(0).translation, step_place(0).to_3x3().to_4x4(), loops="step", count=STEPS_):
        box("oak_dark", (.42, .022, .056), (0, 0, .008), edge=.003)
        for s in (-1, 1):
            box("iron_forged", (.016, .29, .010), (s * .15, 0, -.030), edge=.002)
            box("iron_forged", (.030, .034, .048), (s * .15, 0, 0), edge=.002)
    for name, c in (("low", a), ("high", b)):
        with moving(f"climb_wheel_{name}", (DUST_X, c.x, c.y), spin="x", ratio=-CLIMB_TURNS / ROUND):
            more = .50 if name == "high" else .31
            rod("steel", (-more, 0, 0), (.31, 0, 0), .018, 16, edge=.002)
            for s in (-1, 1):
                with placed((s * .15, 0, 0), Y90):
                    gear("iron_cast", 12, .0115, .016, spokes=0, bore=.017, hub=.032)
            if name == "high":
                pulley("oak", .24, .07, -.44, bore=.018)
    for c in (a, b):
        for s in (-1, 1):
            bearing(DUST_X + s * .295, c.x, c.y, .018, .040, turned(math.atan2(CLIMB.d.y, CLIMB.d.x), 0, 0))
    for i, t in enumerate((.42, .66, .97)):         # legs
        p = a + d * CLIMB.run * t
        for s in (-1, 1):
            if p.y - .26 > FLOOR + .1:
                timber("oak", (DUST_X + s * .262, p.x, FLOOR + .05), (DUST_X + s * .262, p.x, p.y - .17), .060, .070, .008, .05)
                box("stone_cut", (.13, .14, .055), (DUST_X + s * .262, p.x, FLOOR + .027), edge=.006)
    # lip over the belt
    plate("iron_forged", [(-.27, 0), (.27, 0), (.22, .24), (-.22, .24)], .006, (DUST_X, b.x + .115, b.y - .13), turned(-.75, 0, 0), edge=.001)


def case():
    """The rinsing case: oak in an iron frame, leather strips where the slabs come in, a low lead roof with a gilded edge."""
    x0, x1, y0, y1 = -3.32, -1.27, Y - .34, Y + .34
    low, top = .82, 2.24
    mid = (y0 + y1) / 2
    w = (y1 - y0) / 2
    for y, s in ((y0, -1), (y1, 1)):
        n = 7
        for i in range(n):                          # upright boards
            a, b = x0 + (x1 - x0) * i / n, x0 + (x1 - x0) * (i + 1) / n
            box("oak", (b - a - .003, .030, top - low), ((a + b) / 2, y, (top + low) / 2), edge=.004, grain=2)
        for z in (low + .05, top - .05):
            box("iron_forged", (x1 - x0 + .02, .012, .055), ((x0 + x1) / 2, y + s * .021, z), edge=.003)
            sweep("gold", [(x0, y + s * .027, z), (x1, y + s * .027, z)], .006, round_=0)
        for i in range(n + 1):
            for z in (low + .05, top - .05):
                x = min(x1 - .03, max(x0 + .03, x0 + (x1 - x0) * i / n + .04))
                nail((x, y + s * .027, z + .014), towards((0, s, 0)), .014)
        # three blind arches of thin gilded moulding
        for i in range(3):
            m = x0 + (x1 - x0) * (i + .5) / 3
            beaded((m, y + s * .017, 0), None, [(-.26, low + .16)] + pointed(.52, top - .62, 10, .92) + [(.26, low + .16), (-.26, low + .16)], .007)
    # ends: the east one is open above the track
    ys = 2 * w
    end = pointed(ys, top, 9, .86)
    outline = flat([(-w, low), (w, low)] + end[::-1])
    hole = flat([(-w + .045, BED - THICK - .055), (w - .045, BED - THICK - .055), (w - .055, top + .02)] + [(x * .82, z - .045) for x, z in end[::-1][2:-2]] + [(-w + .055, top + .02)])
    plate("oak", outline, .040, (x1 - .02, mid, 0), SIDE, holes=[hole], edge=.004, grain=1)
    plate("oak", outline, .040, (x0 + .02, mid, 0), SIDE, edge=.004, grain=1)
    beaded((x1 + .003, mid, 0), turned(0, 0, pi / 2), [(-w, low)] + end + [(w, low)], .010)
    n = 7
    for i in range(n):
        y = mid - w + .06 + (2 * w - .12) * (i + .5) / n
        z = top + math.sqrt(max(0, 1 - (abs(y - mid) / w) ** 1.5)) * .36
        low_ = BED + HIGH + .008 if -.155 < y - mid < .155 else BED + .02
        box("leather", (.005, (2 * w - .12) / n - .004, z - low_), (x1 - .050 - .006 * (i % 2), y, (z + low_) / 2), edge=.001)
    out = outward(end, .012)
    for (a, b), (c, d) in zip(out, out[1:]):
        t = V((c - a, d - b))
        box("lead", (x1 - x0 + .10, t.length + .003, .012), ((x0 + x1) / 2, mid + (a + c) / 2, (b + d) / 2 + .003), turned(math.atan2(t.y, t.x), 0, 0), edge=.002, grain=0)
    peak = tip(ys, top, .86) + .018
    sweep("gold", [(x0 - .06, mid, peak), (x1 + .06, mid, peak)], .016, round_=0)
    for x in (x0 - .05, x1 + .05):
        lathe("gold", [(0, 0), (.016, 0), (.026, .020), (.012, .042), (.018, .058), (0, .11)], (x, mid, peak + .008), sides=14)
    # legs, and the drive of the track in a closed iron box below
    for x in (x0 + .10, (x0 + x1) / 2, x1 - .10):
        for y in (y0 + .02, y1 - .02):
            timber("oak", (x, y, FLOOR + .06), (x, y, low + .02), .085, .085, .010, .08)
            stack("stone_cut", [(0, FLOOR), (0, FLOOR + .05), (.014, FLOOR + .068)], .17, .17, (x, y, 0), edge=.005)
    stack("iron_cast", [(0, FLOOR + .02), (0, low - .04), (.04, low - .001)], .70, .46, (WEST - .30, mid, 0), edge=.012)
    for s in (-1, 1):
        lathe("gold", [(0, 0), (.11, 0), (.11, .006), (.085, .012), (.030, .014), (.022, .024), (0, .026)], (WEST - .30, mid + s * .23, .50), towards((0, s, 0)), sides=12)


def belts():
    with placed((0, SOUTH - .55, 0)):               # goods come in here and go down into the bed
        belt_end.make("belt_in_end", "iron_forged", 1.45)
    for y in (-4.35, -3.25):
        with placed((0, y, 0)):
            belt_trestle.make()
    with placed((OUT_X, 4.5, 0), turned(0, 0, pi)):
        belt_end.make("belt_out_1_start", "iron_forged", 5.85, start=True)
    with placed((DUST_X, 4.5, 0), turned(0, 0, pi)):
        belt_end.make("belt_out_2_start", "iron_forged", 2.75, start=True)
    for y in (4.25, 2.75, 1.25, -.65):
        with placed((OUT_X, y, 0)):
            belt_trestle.make()
    for y in (4.25, 2.75):
        with placed((DUST_X, y, 0)):
            belt_trestle.make()
    # the chute and its leather strips in the front of the bed
    plate("iron_forged", [(-.33, 0), (.33, 0), (.36, .60), (-.36, .60)], .008, (0, -2.42, .60), turned(-pi / 2 + .95, 0, 0) @ turned(0, 0, pi), edge=.002)
    for s in (-1, 1):
        plate("iron_forged", [(-2.90, 1.08), (-2.36, 1.08), (-2.36, .62), (-2.50, .62), (-2.90, .93)][::-1], .008, (s * .365, 0, 0), YZ, edge=.002)
    for i in range(9):
        box("leather", (.082, .005, .50), (-.36 + .72 * (i + .5) / 9, Y - .272 - .006 * (i % 2), .83), edge=.001)
    beaded((0, Y - .262, 0), None, [(-.41, FLOOR + .33)] + [(-.41, 1.07), (.41, 1.07), (.41, FLOOR + .33)], .009)
    for i, (y, z) in enumerate(((-4.5, 1), (-3.2, 1), (-2.95, .98), (-2.55, .75), (-2.1, .7))):
        mark(f"way_in_1_{i + 1}", (0, y, z))
    for i, (y, z) in enumerate(((-1.5, 1), (4.5, 1))):
        mark(f"way_out_1_{i + 1}", (OUT_X, y, z))
    for i, (y, z) in enumerate(((1.55, 1.15), (1.80, 1), (4.5, 1))):
        mark(f"way_out_2_{i + 1}", (DUST_X, y, z))


def make():
    track()
    bed()
    grates()
    scrapers()
    case()
    belts()


from carving_shop.slim import lighten  # noqa: E402
make = lighten(make)
