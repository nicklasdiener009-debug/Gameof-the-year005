"""The simple shapes of the belt's pieces for greater distances, see far.py. Metres; x east, y north, z up."""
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
