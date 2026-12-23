"""The gallery: from here the miller reaches the sails. Boards on joists that grow out of the tower's posts, each on an
oak bracket like half a pointed arch, and a forged railing with pointed bays under an oak hand rail."""
from hearth import drive
from hearth.frame import band, carved, forged, twisted
from parts.shared import *
from windmill.sizes import *

GROUND = False
DECK = GALLERY - .042                       # top of the joists
K = 1 / math.cos(pi / 8)


def ring(r, k):
    a = pi / 4 * (k + .5)
    return V((r * K * math.cos(a), r * K * math.sin(a), 0))


def joists():
    for k in range(8):
        with placed((0, 0, 0), turned(0, 0, pi / 4 * (k + .5))):            # x now looks out through a corner
            r0 = (inner(DECK - .1) + .050) * K - .02
            r1 = REACH * K + .13
            carved((r0, 0, DECK - .10), (r1, 0, DECK - .10), .125, .20, (False, True))
            z = DECK - .20
            drop, reach = 1.62, r1 - r0 - .42
            foot = (inner(z - drop) + .050) * K                             # the post leans, so the bracket's foot stands further out
            line, _, _ = quarter(reach - (foot - r0), drop, 14)
            low = [(foot + x, y) for x, y in line]
            out = outward(low, .115)                                        # towards the corner
            shape = low + [(r1 - .42 - .09, 0)] + [p for p in out[::-1] if p[1] < -.003 and p[0] > r0 + .02 + (foot - r0) * -p[1] / drop] + [(foot - .006, -drop + .03)]
            shape = [(r0 + (foot - r0) + .0, -drop)] + low[1:] + [(low[-1][0] - .19, 0)] + [p for p in out[::-1] if p[1] < -.004 and p[0] > r0 + (foot - r0) * -p[1] / drop + .012]
            last = shape[-1]
            shape.append((r0 + (foot - r0) * -last[1] / drop + .004, last[1] - .06))
            plate("oak", flat(shape), .100, (0, 0, z), FRONT, edge=.007, rounds=1, grain=1)
            for s in (-1, 1):
                for x, y in ((low[4][0] - .035, low[4][1]), (low[-2][0] - .06, -.045)):
                    peg((x, s * .050, z + y), (0, s, 0), .014, .006)
            # a turned drop where bracket and post meet
            lathe("oak_dark", [(0, -.17), (.018, -.155), (.030, -.12), (.022, -.09), (.045, -.05), (.050, -.02), (.050, 0), (0, 0)], (foot + .034, 0, z - drop), sides=10)
    for k in range(8):                                                      # rim beams, and one joist in the middle of a side
        a, b = ring(REACH - .10, k - 1), ring(REACH - .10, k)
        way = (b - a).normalized()
        timber("oak", a + way * .066 + V((0, 0, DECK - .08)), b - way * .066 + V((0, 0, DECK - .08)), .09, .16, .012, .10)
        with placed((0, 0, 0), turned(0, 0, pi / 4 * k)):
            for y in (-.52, .52):
                timber("oak", (inner(DECK) + .055, y, DECK - .07), (REACH - .148, y, DECK - .07), .085, .14, .010, .08)


def boards():
    """Five rings of boards, mitred over the joists, the outer edge rounded by feet."""
    d = random.Random(5)
    r0, r1, n = inner(GALLERY) + .062, REACH + .04, 5
    for k in range(8):
        with placed((0, 0, 0), turned(0, 0, pi / 4 * k)):
            for i in range(n):
                a, b = r0 + (r1 - r0) * i / n + .003, r0 + (r1 - r0) * (i + 1) / n - .003
                cut_ = 0 if i or k % 2 else 0
                p, q = a * HALF - .002, b * HALF - .002
                plate("oak", [(a, -p), (b, -q), (b, q), (a, p)], .040, (0, 0, GALLERY - .021 - d.uniform(0, .002)), edge=0, grain=1)
                for s in (-1, 1):
                    for t in (.25, .75):
                        drive.nail((a + (b - a) * t, s * ((a + (b - a) * t) * HALF - .045), GALLERY - .001), None, .018)


def stanchion(p, high, big=False):
    """A square bar on a nailed foot, twisted in the middle; at the corners stouter, with a pointed knob."""
    w = .030 if big else .021
    with placed(p):
        lathe("iron_forged", [(0, 0), (w * 1.9, 0), (w * 1.8, .007), (w * .9, .018), (w * .7, .04), (0, .04)], turn=turned(0, 0, pi / 4), sides=4)
        section("iron_forged", (0, 0, .02), (0, 0, high * .42), sq(w), sq(w))
        twisted("iron_forged", (0, 0, high * .42), (0, 0, high * .66), w, .5)
        top = high + (.0 if big else -.045)
        section("iron_forged", (0, 0, high * .66), (0, 0, top), sq(w), sq(w))
        for z in (high * .42, high * .66):
            band((0, 0, z), (0, 0, 1), (1, 0, 0), w, w, .018, .004)
        if big:
            lathe("iron_forged", [(w * .55, high), (w * .55, high + .015), (w * 1.0, high + .028), (w * 1.05, high + .045), (w * .7, high + .062), (0, high + .125)], turn=turned(0, 0, pi / 4), sides=4)


def sq(w):
    return [V((x, y, 0)) for x, y in rect(w, w)]


def railing():
    high, top, r = 1.05, .875, REACH - .07
    for k in range(8):
        a, b = ring(r, k - 1) + V((0, 0, GALLERY)), ring(r, k) + V((0, 0, GALLERY))
        d, long = (b - a).normalized(), (b - a).length
        out = d.cross(V((0, 0, 1)))
        UP = V((0, 0, 1))
        with placed((0, 0, 0)):
            stanchion_turned(b, high, True, math.atan2(d.y, d.x) + pi / 8)
            for i in (1, 2):
                stanchion_turned(a + d * long * i / 3, high, False, math.atan2(d.y, d.x))
        for z in (.09, top + .045):
            forged([a + d * .012 + UP * z, b - d * .012 + UP * z], out, .024, .009, edge=0)
        n = 18
        w = long / n
        tall = tip(w, 0, 1.0)
        spring = top + .040 - tall
        for i in range(n):
            if i % 6:
                p = a + d * w * i
                section("iron_forged", p + UP * .094, p + UP * (spring + .01), [d * x + out * y for x, y in rect(.010, .010)], [d * x + out * y for x, y in rect(.010, .010)])
                band(p + UP * (spring - .012), UP, d, .014, .010, .016, .003)
                if i % 2:                           # every second bar carries a small knot
                    band(p + UP * .46, UP, d, .010, .010, .030, .0055)
            p = a + d * w * (i + .5)
            line = [(-w / 2 + .004, spring - .02)] + pointed(w - .008, spring, 4, 1.0) + [(w / 2 - .004, spring - .02)]
            forged([p + d * x + UP * z for x, z in line], out, .009, .007, edge=0)
        shape = [(-.030, -.020), (.030, -.020), (.033, -.008), (.028, .012), (.014, .021), (-.014, .021), (-.028, .012), (-.033, -.008)]
        ends = []
        for spot, s in ((a, 1), (b, -1)):               # mitred over the corner posts
            ends.append([out * x + UP * (high - .022 + z) - d * s * x * math.tan(pi / 8) + d * s * .017 for x, z in shape])
        section("oak", a, b, ends[0], ends[1], edge=0, grain=None)


def stanchion_turned(p, high, big, angle):
    with placed(p, turned(0, 0, angle)):
        stanchion((0, 0, 0), high, big)


def make():
    joists()
    boards()
    railing()
