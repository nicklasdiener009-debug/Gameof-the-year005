"""The simple shapes of the belt's pieces for greater distances, see far.py. Metres; x east, y north, z up."""
import math

from parts import belt_straight as belt

IN, OUT, TOP, AXLE, TALL, RAIL, PITCH = belt.IN, belt.OUT, belt.TOP, belt.AXLE, belt.TALL, belt.RAIL, belt.PITCH
THICK, HALF = belt.THICK, belt.HALF
LOW = AXLE - belt.R - THICK             # the lowest face of the returning slats


def sides(d, a, b, faces):
    """The cheeks from y a to y b. faces: of o(uter), i(nner), t(op), u(nder)."""
    for s in (-1, 1):
        o, i, t, u = s * OUT, s * IN, AXLE + TALL, AXLE - TALL
        lines = dict(o=((o, a, u), (o, b, u), (o, b, t), (o, a, t)), i=((i, b, u), (i, a, u), (i, a, t), (i, b, t)),
                     t=((o, a, t), (o, b, t), (i, b, t), (i, a, t)), u=((i, a, u), (i, b, u), (o, b, u), (o, a, u)))
        for f in faces:
            line = lines[f]
            d.face(*(line if s > 0 else line[::-1]), reach=.03)


def run(d, a, b, wide=HALF):
    """The slats as two flat faces, above and below."""
    d.face((-wide, a, TOP), (wide, a, TOP), (wide, b, TOP), (-wide, b, TOP), reach=.02, deep=.06)
    d.face((-wide, b, LOW), (wide, b, LOW), (wide, a, LOW), (-wide, a, LOW), reach=.02, deep=.06)


def rail(d, a, b, count):
    for s in (-1, 1):
        x = s * (OUT - .0045)
        d.bar([(x, a, RAIL), (x, b, RAIL)], .024, .012, (0, 0, 1), count, reach=.015)


def fine(area, node, low, high, size):
    """How far the surface of a part may move near by."""
    if size < (3e-3 if max(high - low) > .5 else 2e-6) and node.endswith("_back"):      # their shoes and rivets lie under the belt
        return None
    return None if size < 2e-6 else .0042 if node.endswith(("_back", "_drum")) else .0030


class BELT_1:
    SIZE, GRID, MARKS, POINTS, INSIDE = 512, .3, {}, {}, {}
    OWN = {"belt_top": 0, "belt_back": 0}
    near = staticmethod(fine)

    def one(d):
        d.node = "belt_top"
        for k in range(10):
            y = -.5 + PITCH * (k + .5)
            w, h = .0432, TOP - .006
            d.skin([[(x, y - w, TOP - THICK), (x, y - w, h), (x, y - w + .010, TOP), (x, y + w - .010, TOP), (x, y + w, h), (x, y + w, TOP - THICK)][::-1] for x in (-HALF, HALF)], closed=False, reach=.01)
        d.node = "belt_back"
        for k in range(10):
            y = -.5 + PITCH * (k + .5)
            d.face((-HALF, y + .0432, LOW), (HALF, y + .0432, LOW), (HALF, y - .0432, LOW), (-HALF, y - .0432, LOW), reach=.01)
        d.node = ""
        sides(d, -.5, .5, "oitu")
        rail(d, -.5, .5, 4)
        for s in (-1, 1):
            x = s * (OUT + .004)
            d.bar([(x, 0, AXLE - .062), (x, 0, RAIL - .012)], .028, .010, (0, 1, 0), 4, reach=.02)
            d.bar([(s * belt.STRAP, -.5, TOP - THICK - .0035), (s * belt.STRAP, .5, TOP - THICK - .0035)], belt.STRAP_WIDE, .007, (1, 0, 0), 2, reach=.006)

    def two(d):
        sides(d, -.5, .5, "oit")
        run(d, -.5, .5)
        rail(d, -.5, .5, 2)

    def three(d):
        sides(d, -.5, .5, "o")
        run(d, -.5, .5, OUT)

    LEVELS = {1: (one, 0, 1, 0), 2: (two, 0, 1, 0), 3: (three, 0, 1, 0)}


NOSE = .45 + .155                       # how far the drum's end reaches


class BELT_END:
    SIZE, GRID, MARKS, POINTS, INSIDE = 512, .3, {}, {}, {}
    OWN = {"belt_end_top": 60, "belt_end_back": 20, "belt_end_turn": 60, "belt_end_drum": 60}
    near = staticmethod(fine)

    def one(d):
        rail(d, 0, .45, 4)

    def two(d):
        for s in (-1, 1):
            line = [(s * OUT, 0, AXLE - TALL), (s * OUT, .50, AXLE - TALL), (s * OUT, NOSE - .02, AXLE), (s * OUT, .50, AXLE + TALL), (s * OUT, 0, AXLE + TALL)]
            back = [(s * IN, *p[1:]) for p in line]
            d.face(*(line if s > 0 else line[::-1]), reach=.03)
            d.face(*(back if s < 0 else back[::-1]), reach=.03)
            for p, q, m, n in zip(line[1:], line[2:], back[1:], back[2:]):
                d.face(*((p, m, n, q) if s < 0 else (m, p, q, n)), reach=.02)
        BELT_END.round(d, HALF)
        rail(d, 0, .50, 2)

    def round(d, wide):
        line = [(0, TOP), (.45, TOP), (.45 + .152, AXLE + .02), (.45 + .11, AXLE - .105), (.45, LOW), (0, LOW)]
        d.skin([[(-wide, *p), (wide, *p)] for p in line], closed=False, reach=.02, deep=.08)

    def three(d):
        for s in (-1, 1):
            line = [(s * OUT, 0, AXLE - TALL), (s * OUT, .50, AXLE - TALL), (s * OUT, NOSE, AXLE + .05), (s * OUT, 0, AXLE + TALL)]
            d.face(*(line if s > 0 else line[::-1]), reach=.03)
        d.face((-OUT, 0, TOP), (OUT, 0, TOP), (OUT, NOSE, AXLE + .05), (-OUT, NOSE, AXLE + .05), reach=.03, deep=.1)
        d.face((-OUT, NOSE, AXLE + .05), (OUT, NOSE, AXLE + .05), (OUT, 0, LOW), (-OUT, 0, LOW), reach=.03, deep=.1)

    LEVELS = {1: (one, 500, 1, .006), 2: (two, 0, 1, 0), 3: (three, 0, 1, 0)}


class BELT_START(BELT_END):
    OWN = {node.replace("end", "start"): most for node, most in BELT_END.OWN.items()}


class BELT_LEG:
    SIZE, GRID, MARKS, POINTS, INSIDE, OWN = 512, .3, {}, {}, {}, {}
    near = staticmethod(lambda area, node, low, high, size: None if size < 2e-6 else .004)
    X, SEAT = OUT - .031, AXLE - TALL

    def one(d):
        pass

    def two(d):
        X, SEAT = BELT_LEG.X, BELT_LEG.SEAT
        for s in (-1, 1):
            d.bar([(s * X, 0, .03), (s * X, 0, SEAT)], .062, .084, (1, 0, 0), 4, reach=.03)
        d.bar([(-X, 0, .605), (X, 0, .605)], .09, .06, (0, 0, 1), 4, reach=.03)

    def three(d):
        X, SEAT = BELT_LEG.X, BELT_LEG.SEAT
        for s in (-1, 1):
            d.bar([(s * X, 0, 0), (s * X, 0, SEAT)], .062, .084, (1, 0, 0), 3, reach=.03)

    LEVELS = {1: (one, 150, 1, .006), 2: (two, 0, 1, 0), 3: (three, 0, 1, 0)}


def _plain(area, node, low, high, size):
    return None if size < 2e-6 else .002


class SHAFT_1:
    SIZE, GRID, MARKS, POINTS, INSIDE = 512, .3, {}, {}, {}
    OWN = {"shaft": 0}
    near = staticmethod(_plain)

    def tube(d, a, b, r, sides, ends=True):
        d.bar([(0, a, 0), (0, b, 0)], 2 * r, 2 * r, (1, 0, 0), sides, reach=.03, deep=.05)

    def one(d):
        d.node = "shaft"
        SHAFT_1.tube(d, -.5, .5, .060, 8)
        for s in (-1, 1):
            a, b = sorted((s * .445, s * .5))
            d.bar([(0, a, 0), (0, b, 0)], .15, .15, (1, 0, 0), 8, ends=True, reach=.02, deep=.05)
            d.bar([(0, s * .372, 0), (0, s * .445, 0)][::s], .136, .136, (1, 0, 0), 8, reach=.02, deep=.05)
            d.bar([(0, s * .17 - .016, 0), (0, s * .17 + .016, 0)], .133, .133, (1, 0, 0), 8, reach=.02, deep=.05)
            d.bar([(-.094, s * .474, 0), (.094, s * .474, 0)], .024, .013, (0, 0, 1), 4, ends=True, reach=.01)
        d.node = ""

    def two(d):
        SHAFT_1.tube(d, -.5, .5, .064, 5)

    def three(d):
        SHAFT_1.tube(d, -.5, .5, .064, 3)

    LEVELS = {1: (one, 0, 1, 0), 2: (two, 0, 1, 0), 3: (three, 0, 1, 0)}


class SHAFT_LEG:
    SIZE, GRID, MARKS, POINTS, INSIDE, OWN = 512, .4, {}, {}, {}, {}
    near = staticmethod(lambda area, node, low, high, size: None if size < 2e-6 else .004)

    def one(d):
        pass

    def two(d):
        d.bar([(0, 0, .15), (0, 0, 1.36)], .11, .10, (1, 0, 0), 4, reach=.03)
        d.box((-.30, -.11, 0), (.30, .11, .19), "d", reach=.03)
        d.box((-.145, -.055, 1.34), (.145, .055, 1.5), "d", reach=.03)
        for s in (-1, 1):
            d.bar([(s * .26, 0, .19), (s * .07, 0, .66)], .058, .05, (0, 1, 0), 3, reach=.03)

    def three(d):
        d.bar([(0, 0, 0), (0, 0, 1.36)], .13, .11, (1, 0, 0), 3, reach=.04)
        d.bar([(-.15, 0, 1.43), (.15, 0, 1.43)], .15, .11, (0, 0, 1), 3, reach=.04)

    LEVELS = {1: (one, 200, 1, .006), 2: (two, 0, 1, 0), 3: (three, 0, 1, 0)}


def _corner(s):
    """Both hands of the sharp corner, see belt_corner.py. Far away the rollers stand still."""
    from parts import belt_corner as c
    fan = c.Fan(s)
    line = lambda r, z, steps, a=0, b=1: fan.arc(r, z, a, b, steps)

    def strip(d, near_, far_, **more):
        """A bent face between two lines that run the way of the goods; seen from above when the first lies inside."""
        d.skin([[p, q][::s] for p, q in zip(near_, far_)], closed=False, reach=.03, deep=.08, **more)

    def cheek(d, steps, faces):
        lo, hi = AXLE - TALL, AXLE + TALL
        if "o" in faces:
            strip(d, line(c.OUTER, hi, steps), line(c.OUTER, lo, steps))
        if "t" in faces:
            strip(d, line(c.OUTER - (OUT - IN), hi, steps), line(c.OUTER, hi, steps))
        if "i" in faces:
            strip(d, line(c.OUTER - (OUT - IN), lo, steps), line(c.OUTER - (OUT - IN), hi, steps))

    def hub(d, sides, r=.10):
        x, y = c.MIDDLE * s, -c.MIDDLE
        d.bar([(x, y, AXLE - TALL - .02), (x, y, AXLE + TALL + .022)], 2 * r, 2 * r, (1, 0, 0), sides, ends=True, reach=.03)

    class Corner:
        SIZE, GRID, MARKS, POINTS, INSIDE, OWN = 512, .3, {}, {}, {}, {}
        near = staticmethod(lambda area, node, low, high, size: None if size < 2e-6 else .0025 if node else .0033)

        def one(d):
            cheek(d, 8, "oti")
            inner, outer = [], []
            for i in range(c.COUNT):                # each roller as a roof: two slopes, the valley between them baked
                for q, low in ((i, 1), (i + .5, 0)):
                    inner.append(fan.spot(c.FROM, q / c.COUNT, TOP - .008 * low))
                    outer.append(fan.spot(c.TO, q / c.COUNT, TOP - .030 * low))
            inner.append(fan.spot(c.FROM, 1, TOP - .008))
            outer.append(fan.spot(c.TO, 1, TOP - .030))
            strip(d, inner, outer)
            strip(d, line(c.TO, TOP - .075, 4), line(c.FROM, TOP - .02, 4))
            hub(d, 8)
            d.bar(line(c.OUTER - .0045, RAIL, 6), .024, .012, (0, 0, 1), 4, reach=.015)
            for q in (1 / 6, .5, 5 / 6):
                a, b = fan.spot(c.OUTER + .004, q, AXLE - .062), fan.spot(c.OUTER + .004, q, RAIL - .012)
                d.bar([a, b], .010, .028, tuple(fan.out(q)), 4, reach=.02)

        def two(d):
            cheek(d, 3, "oi")
            strip(d, line(c.FROM, TOP, 3), line(c.OUTER, TOP, 3))
            strip(d, line(c.OUTER, TOP - .075, 1), line(c.FROM, TOP - .02, 1))
            hub(d, 4)
            d.bar(line(c.OUTER - .0045, RAIL, 3), .024, .012, (0, 0, 1), 2, reach=.015)

        def three(d):
            cheek(d, 2, "o")
            strip(d, line(c.INNER, TOP, 2), line(c.OUTER, TOP, 2))
            strip(d, line(c.OUTER, AXLE, 1), line(c.INNER, AXLE, 1))

        LEVELS = {1: (one, 0, 1, 0), 2: (two, 0, 1, 0), 3: (three, 0, 1, 0)}
    return Corner


BELT_CORNER_RIGHT, BELT_CORNER_LEFT = _corner(1), _corner(-1)


def _junction(ways):
    """Splitter and merger, see junction.py. The table keeps turning in level 1, from there on everything stands still."""
    from mathutils import Matrix, Vector

    from parts import junction as j
    h = math.sqrt(.5)
    LINE, REACH = .952 + .043, j.POST / h

    def around(d, draw, extra=0.0):
        """The same on all four sides; draw gets a function that turns a point there."""
        for side, turn in j.SIDES.items():
            m = Matrix.Rotation(turn + extra, 3, "Z")
            draw(lambda x, y, z: tuple(m @ Vector((x, y, z))), side)

    def table(d, n, under=True):
        d.disc(j.DISC, (0, 0, TOP), n, reach=.012, deep=.02)
        d.lathe([(j.DISC, TOP - .044), (j.DISC, TOP)], sides=n, reach=.02)
        if under:
            d.disc(j.DISC, (0, 0, TOP - .044), n, down=True, reach=.02, deep=.1)

    def beds(d, level):
        inner = math.sqrt(j.WALL ** 2 - IN ** 2)

        def one(p, side):
            for s in (-1, 1):
                lines = {"o": ((OUT, inner), (OUT, LINE)), "i": ((IN, LINE), (IN, inner)), "e": ((OUT, LINE), (IN, LINE))}
                for f in ("oie" if level == 1 else "oi" if level == 2 else "o"):
                    (x0, y0), (x1, y1) = lines[f]
                    line = [p(s * x0, y0, AXLE - TALL), p(s * x1, y1, AXLE - TALL), p(s * x1, y1, AXLE + TALL), p(s * x0, y0, AXLE + TALL)]
                    d.face(*(line if s > 0 else line[::-1]), reach=.03)
            top, low = TOP - .001, TOP - 2 * j.ROLLER
            if level == 1:
                r = j.ROLLER
                rows = [(.690, top), (j.BEDS[0] - .019, top)]
                for y in j.BEDS:
                    rows += [(y - r * .95, top - r * .75), (y - r * .4, top - .003), (y + r * .4, top - .003), (y + r * .95, top - r * .75)]
                rows += [(j.BEDS[-1] + r, top - r), (j.BEDS[-1] + r * .5, low), (j.BEDS[0], low)]
            else:
                rows = [(.67, top), (LINE, top), (LINE, low)] + ([(.69, low)] if level == 2 else [])
            d.skin([[p(-IN, *q), p(IN, *q)] for q in rows], closed=False, reach=.02, deep=.05)
        around(d, one)

    def frame(d, level):
        sides = 4 if level < 3 else 3
        foot, top = (.04 if level == 1 else 0), j.SPRING + .03

        def one(p, side):
            d.bar([p(-j.POST, j.POST, foot), p(-j.POST, j.POST, top)], .088, .088, p(1, 0, 0), sides, reach=.03)
            if level < 3:
                d.bar([p(-j.POST + .04, j.POST, .690), p(j.POST - .04, j.POST, .690)], .070, .112, p(0, 1, 0), sides, reach=.03)
        around(d, one)

        def diagonal(p, side):
            d.bar([p(0, .10, .075), p(0, REACH - .05, .075)], .090, .085, p(1, 0, 0), 4 if level == 1 else 3, reach=.02)
        if level < 3:
            around(d, diagonal, math.pi / 4)

    def crown(d, level):
        steps = {1: 12, 2: 6, 3: 4}[level]
        t = [math.sin(math.pi / 2 * (2 * i / steps - 1)) for i in range(steps + 1)]
        sides = 4 if level == 1 else 2
        wide = j.POST - (.04 if level == 1 else 0)

        def one(p, side):
            d.bar([p(wide * q, j.POST, j.low_arch(q) - (.012 if level > 1 else 0)) for q in t], .036 if level == 1 else .052, .014, (0, 0, 1), sides, reach=.02 if level == 1 else .06, deep=.14)
            a, b = (.055, 1.868), (j.POST + .012, j.CROWN + .026)
            if level == 1:
                d.bar([p(0, *a), p(0, *b)], .024, .014, p(1, 0, 0), 3, reach=.01)
            # the arrow, which tells a splitter from a merger from afar
            s, slope = ways[side], (b[1] - a[1]) / (b[0] - a[0])
            spot = lambda x, y: p(x * s, .395 + y * s, a[1] + (.395 + y * s - a[0]) * slope + .0195)
            big = 1 if level == 1 else 1.12
            for line in ([(-.024, -.2), (.024, -.2), (.024, .02), (-.024, .02)], [(-.092 * big, .015), (.092 * big, .015), (0, .215 * big)]):
                if level < 3 or len(line) == 3:
                    d.face(*(spot(*q) for q in line), both=level < 3, reach=.012, deep=.02)
        around(d, one)

        def rib(p, side):
            d.bar([p(0, (REACH - .055) * q, j.low_arch(q) + .085 * (1 - q ** 1.5)) for q in ([.07, .4, .7, .9, 1] if level == 1 else [.07, .75, 1])],
                  .030, .013, (0, 0, 1), 3 if level == 1 else 2, reach=.03 if level == 1 else .06, deep=.14)
        if level < 3:
            around(d, rib, math.pi / 4)
            d.lathe([(.02, 1.80), (.078, 1.83), (.078, 1.88), (.02, 1.91), (.031, 1.95), (0, 1.998)], sides=8 if level == 1 else 4, reach=.02)

    def guard(d, level):
        a = math.asin(OUT / (j.WALL + .015))
        n = 5 if level == 1 else 2

        def one(p, side):
            line = [(-math.sin(a + (math.pi / 2 - 2 * a) * i / n), math.cos(a + (math.pi / 2 - 2 * a) * i / n)) for i in range(n + 1)]
            ring = lambda r, z: [p(x * r, y * r, z) for x, y in line]
            d.bar(ring(j.WALL + .015, j.BOARD), .092, .034, (0, 0, 1), 4 if level == 1 else 2, reach=.02)
            bar, r = OUT - .0045, j.WALL + .009
            d.bar([p(-bar, .975, RAIL)] + ring(r, RAIL) + [p(-.975, bar, RAIL)], .024, .011, (0, 0, 1), 4 if level == 1 else 2, reach=.015)
        around(d, one)

    def pillar(d, sides):
        d.lathe([(.120, .03), (.120, .125), (.066, .19), (.088, .30), (.054, .60), (.075, .70), (.058, .77), (.095, .95)], sides=sides, reach=.03)

    def points():
        """The way of the goods. It leaves the middle of a bed in a bend, runs round with the table at RIDE and leaves it
        in the same bend; marks lie every 15 degrees or less. The table turns clockwise."""
        bend = math.radians(35)
        turn_ = _bend(j.RIDE, bend)
        found = {}
        come, go = [k for k in ("west", "south", "north", "east") if ways[k] < 0], [k for k in ("west", "north", "south", "east") if ways[k] > 0]
        compass = {"north": 0.0, "east": math.pi / 2, "south": math.pi, "west": 1.5 * math.pi}      # clockwise
        spot = lambda r, a: (r * math.sin(a), r * math.cos(a), TOP)
        edge = lambda side: spot(1.0, compass[side])
        into = lambda side: [spot(r, compass[side] + b) for r, b in turn_]
        away = lambda side: [spot(r, compass[side] - b) for r, b in turn_[::-1]]

        def ride(a, b):
            a, b = compass[a] + bend, compass[b] - bend
            while b < a - 1e-6:
                b += 2 * math.pi
            n = max(1, round((b - a) / math.radians(15)))
            return [spot(j.RIDE, a + (b - a) * i / n) for i in range(1, n)]
        # the side with only one opening keeps its bend for itself, the others do the riding
        for n, side in enumerate(come, 1):
            found[f"port_belt_in_{n}"] = (edge(side), {})
            for i, p in enumerate(into(side) + (ride(side, go[0]) if len(come) > 1 else []), 1):
                found[f"way_in_{n}_{i}"] = (p, {})
        for n, side in enumerate(go, 1):
            found[f"port_belt_out_{n}"] = (edge(side), {})
            for i, p in enumerate((ride(come[0], side) if len(go) > 1 else []) + away(side), 1):
                found[f"way_out_{n}_{i}"] = (p, {})
        return found

    class Junction:
        SIZE, GRID, MARKS, POINTS, INSIDE = 1024, .4, {}, points(), {}
        OWN = {}

        @staticmethod
        def near(area, node, low, high, size):
            if size < 8e-6:
                return None
            return .0022 if max(high - low) < .12 else .0035

        def one(d):
            d.node = Junction.TABLE
            table(d, 24)
            d.node = ""
            beds(d, 1)
            frame(d, 1)
            guard(d, 1)
            crown(d, 1)
            pillar(d, 10)

        def two(d):
            table(d, 10)
            beds(d, 2)
            frame(d, 2)
            guard(d, 2)
            crown(d, 2)
            pillar(d, 5)

        def three(d):
            table(d, 6, under=False)
            beds(d, 3)
            frame(d, 3)
            crown(d, 3)

        LEVELS = {1: (one, 5000, 1, .006), 2: (two, 0, 1, 0), 3: (three, 0, 1, 0)}
    return Junction


def _bend(ride, bend, steps=4):
    """Bend from the middle of a bed onto the circle of a table, as (radius, angle from the bed's middle line)."""
    x1, y1 = ride * math.sin(bend), ride * math.cos(bend)
    corner = y1 + x1 * math.tan(bend)               # where the circle's own direction there meets the bed's middle line
    first = corner + (corner - y1) + .12
    out = []
    for i in range(steps + 1):
        t = i / steps
        x, y = t * t * x1, (1 - t) ** 2 * first + 2 * t * (1 - t) * corner + t * t * y1
        out.append((math.hypot(x, y), math.atan2(x, y)))
    return out


SPLITTER = _junction({"south": -1, "west": 1, "north": 1, "east": 1})
MERGER = _junction({"south": -1, "west": -1, "north": 1, "east": -1})
SPLITTER.TABLE, MERGER.TABLE = "splitter_table", "merger_table"


def _lift(piece):
    """The parts of the lift, see lift.py. In level 1 trays, wheels and chains still move."""
    from parts import lift as l
    from mathutils import Matrix, Vector
    laid = Matrix.Translation((0, -.5, 0)) @ Matrix.Rotation(-math.pi / 2, 4, "X") if piece == "mid" else Matrix()
    p = lambda x, y, z: tuple(laid @ Vector((x, y, z)))
    way = lambda x, y, z: tuple(laid.to_3x3() @ Vector((x, y, z)))
    LOW, HIGH = {"foot": (0, 2), "mid": (0, 1), "head": (0, 1.98)}[piece]

    def posts(d, sides):
        for x in (-l.P, l.P):
            for y in (-l.P, l.P):
                d.bar([p(x, y, LOW), p(x, y, HIGH)], l.W, l.W, way(1, 0, 0), sides, reach=.03)

    def beams(d, sides):
        low = TOP - .175
        rows = {"foot": [("ns", low), ("ns", 1.66), ("ew", 1.80)], "mid": [], "head": [("nsew", low), ("nsew", 1.93)]}[piece]
        for faces, z in rows:
            for f in faces:
                s = 1 if f in "ne" else -1
                ends = [(s * l.P, -l.P, z), (s * l.P, l.P, z)] if f in "ew" else [(-l.P, s * (l.P + .017), z), (l.P, s * (l.P + .017), z)]
                d.bar([p(*q) for q in ends], .10, .06, way(0, 0, 1), sides, reach=.03)
        axle = {"foot": l.FOOT, "head": l.HEAD}.get(piece)
        for s in (-1, 1) if axle else ():
            d.bar([p(s * .795, -l.P, axle - .105), p(s * .795, l.P, axle - .105)], .11, .08, way(0, 0, 1), sides, reach=.03)
        for s in (-1, 1) if piece == "mid" else ():
            for t in (-1, 1):
                d.bar([p(s * l.P, -.80, .455 + t * .37), p(s * l.P, .80, .455 - t * .37)], .024, .017, way(0, 0, 1), 2, reach=.05, deep=.12)

    def wheels(d, steps):
        axle = {"foot": l.FOOT, "head": l.HEAD}.get(piece)
        if not axle:
            return
        for s in (-1, 1):
            ring = [p(s * l.CHAIN, .480 * math.sin(2 * math.pi * i / steps), axle + .480 * math.cos(2 * math.pi * i / steps)) for i in range(steps)]
            d.bar(ring + ring[:1], .03, .062, (1, 0, 0), 3, reach=.04, deep=.10)
            for t in (0, 1):
                a = math.pi / 2 * t + math.pi / 8
                y, z = .46 * math.sin(a), .46 * math.cos(a)
                d.bar([p(s * l.CHAIN, -y, axle - z), p(s * l.CHAIN, y, axle + z)], .09, .02, way(0, math.cos(a), -math.sin(a)), 2, reach=.03, deep=.08)

    def chains(d, wide):
        a, b = {"foot": (l.FOOT, 2), "mid": (0, 1), "head": (0, l.HEAD)}[piece]
        for s in (-1, 1):
            for t in (-1, 1):
                d.bar([p(s * l.CHAIN, t * l.WHEEL, a), p(s * l.CHAIN, t * l.WHEEL, b)], wide, wide, way(1, 0, 0), 3, reach=.03)

    def comb(d):
        a, b = {"foot": (-.97, -.22), "head": (.07, .80)}.get(piece, (0, 0))
        if a != b:
            d.face(p(-.23, a, TOP), p(.23, a, TOP), p(.23, b, TOP), p(-.23, b, TOP), reach=.02, deep=.09)
            d.face(p(-.23, b, TOP - .05), p(.23, b, TOP - .05), p(.23, a, TOP - .05), p(-.23, a, TOP - .05), reach=.05, deep=.09)

    def trays(d, sides):
        for name, count, first in {"foot": (("foot", 4, 0),), "mid": (("up", 1, 0), ("down", 1, .7)), "head": (("head", 5, 0),)}[piece]:
            for k in range(count):
                x, y, z = l.way(name, k + first)
                d.face(p(-.36, y - .325, z), p(.36, y - .325, z), p(.36, y + .338, z), p(-.36, y + .338, z), both=True, reach=.03, deep=.07)
                for s in (-1, 1) if sides else ():
                    d.bar([p(s * .352, y - .31, z), p(s * .352, y, z + l.HANG), p(s * .352, y + .31, z)], .034, .012, way(0, 0, 1), 2, reach=.05, deep=.12)

    def roof(d, steps):
        if piece != "head":
            return
        from parts import junction as j
        t = [math.sin(math.pi / 2 * (2 * i / steps - 1)) for i in range(steps + 1)]
        for i in range(2):
            m = Matrix.Rotation(math.pi / 2 * i + math.pi / 4, 3, "Z")
            d.bar([tuple(m @ Vector((0, (l.P * math.sqrt(2) - .06) * q, 1.985 + .435 * (j.low_arch(q) - j.SPRING) / (j.CROWN - j.SPRING) + .055 * (1 - abs(q) ** 1.5)))) for q in t], .034, .02, (0, 0, 1), 3, reach=.06, deep=.14)

    names = {"foot": [f"lift_foot_tray_{k + 1}" for k in range(4)], "mid": ["lift_up_tray_1", "lift_down_tray_1"], "head": [f"lift_head_tray_{k + 1}" for k in range(5)]}[piece]
    own = {n: 110 for n in names}
    if piece != "mid":
        own |= {f"lift_{piece}_wheels": 420}
    own |= {f"lift_{piece}_{end}": 0 for end in ("up", "down")}
    share = {"foot": 3600, "mid": 900, "head": 4600}[piece]

    class Lift:
        SIZE, GRID, MARKS, INSIDE, OWN = 1024, .4, {}, {}, own
        POINTS = {} if piece == "mid" else l.points(piece)

        @staticmethod
        def near(area, node, low, high, size):
            if size < 8e-6:
                return None
            if node.endswith(("_up", "_down", "_turn")):
                return .0045
            return (.0030 if "_tray" in node else .0020) if max(high - low) < .12 else .0040

        def one(d):
            posts(d, 4)
            for end, s in (("up", -1), ("down", 1)):
                d.node = f"lift_{piece}_{end}"
                a, b = {"foot": (l.FOOT, 2), "mid": (0, 1), "head": (0, l.HEAD)}[piece]
                for t in (-1, 1):
                    d.bar([p(t * l.CHAIN, s * l.WHEEL, a), p(t * l.CHAIN, s * l.WHEEL, b)], .040, .034, way(1, 0, 0), 4, reach=.02)
            d.node = f"lift_{piece}_wheels"
            wheels(d, 16)
            d.node = ""

        def two(d):
            posts(d, 4)
            beams(d, 3)
            wheels(d, 10)
            chains(d, .036)
            comb(d)
            trays(d, True)
            roof(d, 6)

        def three(d):
            posts(d, 3)
            trays(d, False)
            roof(d, 2)

        LEVELS = {1: (one, share, 1, .006), 2: (two, 0, 1, 0), 3: (three, 0, 1, 0)}
    return Lift


LIFT_1_FOOT, LIFT_1, LIFT_1_HEAD = _lift("foot"), _lift("mid"), _lift("head")


class PIPE_1:
    SIZE, GRID, MARKS, POINTS, INSIDE, OWN = 512, .3, {}, {}, {}, {}
    near = staticmethod(lambda area, node, low, high, size: None if size < 2e-6 else .0022)

    def LIQUID(level):
        """The liquid in the two windows, a little before the copper of the simple shapes."""
        if level > 2:
            return []
        x, long, high = (.2045, .325, .040) if level == 1 else (.2075, .32, .040)
        return [[(s * x, -s * long, -high), (s * x, s * long, -high), (s * x, s * long, high), (s * x, -s * long, high)] for s in (-1, 1)]

    def one(d):
        d.bar([(0, -.5, 0), (0, .5, 0)], .404, .404, (1, 0, 0), 16, reach=.03, deep=.05)
        for s in (-1, 1):
            a, b = sorted((s * .455, s * .5))
            ring = lambda y, r: [(r * math.cos(2 * math.pi * k / 16), y, -r * math.sin(2 * math.pi * k / 16)) for k in range(16)]
            d.skin([ring(a, .201), ring(a, .228), ring(b, .228), ring(b, .201)], reach=.02, deep=.03)

    def two(d):
        d.bar([(0, -.5, 0), (0, .5, 0)], .41, .41, (1, 0, 0), 8, reach=.04, deep=.06)

    def three(d):
        d.bar([(0, -.5, 0), (0, .5, 0)], .42, .42, (1, 0, 0), 4, reach=.07, deep=.12)

    LEVELS = {1: (one, 0, 1, 0), 2: (two, 0, 1, 0), 3: (three, 0, 1, 0)}


class PIPE_1_JOINT:
    SIZE, GRID, MARKS, POINTS, INSIDE, OWN = 512, .3, {}, {}, {}, {}
    near = staticmethod(lambda area, node, low, high, size: None if size < 2e-6 else .0022)

    def ball(d, sides, rings, r, **more):
        line = [(r * math.cos(t), r * math.sin(t)) for t in (math.pi / 2 * (2 * k / rings - 1) for k in range(rings + 1))]
        d.lathe([(max(.0, q), z) for q, z in line], (0, 0, 0), sides=sides, **more)

    def one(d):
        PIPE_1_JOINT.ball(d, 16, 8, .281, reach=.03, deep=.05)
        d.bar([(0, 0, .28), (0, 0, .355)], .036, .036, (1, 0, 0), 5, reach=.02)

    def two(d):
        PIPE_1_JOINT.ball(d, 8, 4, .290, reach=.05, deep=.08)

    def three(d):
        PIPE_1_JOINT.ball(d, 4, 2, .31, reach=.10, deep=.2)

    LEVELS = {1: (one, 0, 1, 0), 2: (two, 0, 1, 0), 3: (three, 0, 1, 0)}


class PIPE_LEG:
    SIZE, GRID, MARKS, POINTS, INSIDE, OWN = 512, .4, {}, {}, {}, {}
    near = staticmethod(lambda area, node, low, high, size: None if size < 2e-6 else .004)

    def cradle(d, steps, wide, **more):
        r = .205
        d.bar([(r * math.cos(a), 0, 2.5 + r * math.sin(a)) for a in (math.pi * (1 + k / steps) for k in range(steps + 1))], wide, .012, (0, 1, 0), 2, **more)

    def one(d):
        pass

    def two(d):
        d.bar([(0, 0, .09), (0, 0, 2.21)], .115, .115, (1, 0, 0), 4, reach=.03)
        d.box((-.17, -.17, 0), (.17, .17, .10), "d", reach=.03)
        d.box((-.27, -.053, 2.205), (.27, .053, 2.29), reach=.03)
        for s in (-1, 1):
            d.bar([(s * .055, 0, 1.90), (s * .20, 0, 2.21)], .056, .05, (0, 1, 0), 3, reach=.04)

    def three(d):
        d.bar([(0, 0, 0), (0, 0, 2.21)], .14, .14, (1, 0, 0), 3, reach=.05)
        d.bar([(-.25, 0, 2.245), (.25, 0, 2.245)], .10, .10, (0, 0, 1), 3, reach=.04)

    LEVELS = {1: (one, 160, 1, .006), 2: (two, 0, 1, 0), 3: (three, 0, 1, 0)}


class PIPE_CROSS:
    SIZE, GRID, MARKS, INSIDE, OWN = 512, .35, {}, {}, {}
    # any of them may take in or give out; numbered clockwise from the west
    POINTS = {f"port_pipe_{k + 1}": (place, {}) for k, place in enumerate(((-1, 0, 1.0), (0, 1, 1.0), (1, 0, 1.0), (0, -1, 1.0)))}

    @staticmethod
    def near(area, node, low, high, size):
        if size < 6e-6:
            return None
        return .0042 if max(high - low) < .05 else .0026     # rivets; everything else is drawn sparingly already

    def spot(x, z, r):
        """A point of the round window in the south-east, x to the right and z up from its middle, at r from the vessel's middle."""
        h, y = math.sqrt(.5), math.sqrt(r * r - x * x - z * z)
        return (y * h + x * h, -y * h + x * h, 1.0 + z)

    def LIQUID(level):
        """The liquid in the four windows, a little before the copper of the simple shapes: eight corners, then four."""
        if level > 2:
            return []
        q, k = .132, .055
        shapes = [[(-q, -k), (q, -k), (q, k), (-q, k)], [(-k, -q), (k, -q), (q, -k), (-q, -k)], [(-q, k), (q, k), (k, q), (-k, q)]] if level == 1 else [[(-.12, -.12), (.12, -.12), (.12, .12), (-.12, .12)]]
        out = []
        for shape in shapes:
            line = [PIPE_CROSS.spot(x, z, .600) for x, z in shape]
            for _ in range(4):
                out.append(line)
                line = [(-y, x, z) for x, y, z in line]
        return out

    def ball(d, sides, rings, r, **more):
        d.lathe([(max(0, r * math.cos(t)), 1.0 + r * math.sin(t)) for t in (math.pi / 2 * (2 * k / rings - 1) for k in range(rings + 1))], sides=sides, start=math.pi / sides, **more)

    def necks(d, sides, foot, r, **more):
        """The four pipes. A disc closes each opening; it shows the dark inside of the pipe."""
        for x, y in ((1, 0), (0, 1), (-1, 0), (0, -1)):
            ring = lambda far, r: [_round(x, y, r, 2 * math.pi * k / sides, far) for k in range(sides)]
            d.skin([ring(.50, foot), ring(1.0, r)], deep=.06, **more)
            line = [(math.cos(t), math.sin(t)) for t in (2 * math.pi * k / sides for k in range(sides))]
            d.face(*ring(1.0, r), bake=[(x * .80 + .17 * a, y * .80 + .17 * b, 1.0) for a, b in line], reach=.02, deep=.25)

    def one(d):
        PIPE_CROSS.ball(d, 16, 8, .584, reach=.05, deep=.05)
        PIPE_CROSS.necks(d, 9, .240, .204, reach=.05)
        for x, y in ((1, 0), (0, 1), (-1, 0), (0, -1)):
            ring = lambda far, r: [_round(x, y, r, 2 * math.pi * k / 9, far) for k in range(9)]
            d.skin([ring(.955, .233), ring(1.0, .233), ring(1.001, .200)], reach=.02, deep=.04)
        for z in (.612, 1.388):
            d.lathe([(.475, z - .022), (.475, z + .022)], sides=12, reach=.02, deep=.04)
        d.lathe([(.605, 0), (.605, .115)], sides=12, reach=.04)
        d.disc(.605, (0, 0, .115), 12, reach=.03)
        for k in range(4):
            a = math.pi / 4 + math.pi / 2 * k
            d.bar([(r * math.cos(a), r * math.sin(a), z) for r, z in ((.446, .60), (.352, .32), (.462, .115))], .034, .022, (-math.sin(a), math.cos(a), 0), 3, reach=.02)
            b = math.pi / 2 * k
            line = [(.360 * math.cos(b + t * .7), .360 * math.sin(b + t * .7), .33) for t in (-1, 1)]
            d.bar([line[0], (.440 * math.cos(b), .440 * math.sin(b), .575), line[1]], .022, .018, (math.cos(b), math.sin(b), 0), 2, reach=.05, deep=.1)
        d.bar([(0, 0, 1.57), (0, 0, 1.735)], .06, .06, (1, 0, 0), 4, reach=.03)

    def two(d):
        PIPE_CROSS.ball(d, 8, 4, .610, reach=.10, deep=.09)
        PIPE_CROSS.necks(d, 5, .290, .225, reach=.09)
        d.lathe([(.625, 0), (.625, .115)], sides=8, reach=.06)
        d.disc(.625, (0, 0, .115), 8, reach=.03)
        for k in range(4):
            a = math.pi / 4 + math.pi / 2 * k
            d.bar([(.44 * math.cos(a), .44 * math.sin(a), .115), (.40 * math.cos(a), .40 * math.sin(a), .62)], .044, .03, (-math.sin(a), math.cos(a), 0), 2, reach=.10, deep=.2)

    def three(d):
        PIPE_CROSS.ball(d, 4, 2, .66, reach=.26, deep=.25)
        for x, y in ((1, 0), (0, 1)):
            d.bar([(-x, -y, 1.0), (x, y, 1.0)], .40, .40, (0, 0, 1), 3, reach=.10, deep=.2)
        d.bar([(0, 0, 0), (0, 0, .60)], [1.0, .62], [1.0, .62], (1, 0, 0), 4, reach=.20, deep=.4)

    LEVELS = {1: (one, 0, 1, 0), 2: (two, 0, 1, 0), 3: (three, 0, 1, 0)}


def _round(x, y, r, a, far=1.0):
    """A point on the round of a level pipe that runs towards x, y: seen from its end the points run against the clock."""
    return (x * far - y * r * math.cos(a), y * far + x * r * math.cos(a), 1.0 + r * math.sin(a))


class TIMBER_LADDER:
    SIZE, GRID, MARKS, POINTS, INSIDE = 512, .3, {}, {}, {}

    def near(area, node, low, high, size):
        return None if size < 2e-6 else .003

    def one(d):
        for s in (-1, 1):
            d.bar([(s * .43, 0, 0), (s * .43, 0, 3.994)], .095, .12, (1, 0, 0), 4, reach=.02)
        for k in range(1, 14):
            d.bar([(-.39, 0, .3 * k), (.39, 0, .3 * k)], .056, .056, (0, 1, 0), 4, reach=.01)

    def three(d):
        for s in (-1, 1):
            d.bar([(s * .43, 0, 0), (s * .43, 0, 3.994)], .095, .12, (1, 0, 0), 4, reach=.02)
        for k in range(2, 14, 3):
            d.face((-.39, 0, .3 * k - .04), (.39, 0, .3 * k - .04), (.39, 0, .3 * k + .04), (-.39, 0, .3 * k + .04), reach=.05)

    LEVELS = {1: (one, 0, 1, 0), 2: (one, 0, 1, 0), 3: (three, 0, 1, 0)}
