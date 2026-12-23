"""The fire ring: two round steps, twelve pointed arches, a cornice, and in it the fire under the copper pan of the still.

The masons' work is that of the hearth's arcade, cut a third larger and for twelve sides instead of eight: the same
functions, run with the sizes of this ring. Openings at 15 + 30 n degrees, piers between them. Through the opening at 75
degrees the fire iron pulls what is left over out of the ring, see drive.py.

The pan hangs by its rim on the cornice and reaches down into the flames. Between pan and cornice the smoke goes out by a
ring of small pointed vents.
"""
import importlib.util
import sys

from still.common import *
from hearth import furnace

BIG = 1.3                               # how much larger than the hearth's stones
N = 12
HOLE = rad(75)                          # the opening through which the fire is raked

_like = importlib.util.find_spec("hearth.arcade")
work = importlib.util.module_from_spec(_like)
_like.loader.exec_module(work)
R = work.R = 1.885
work.HALF, work.FACE = R * math.sin(pi / N), R * math.cos(pi / N)
work.WIDE = 2 * work.HALF - .17
work.BEND = work.WIDE * .92
work.OFF = work.BEND - work.WIDE / 2
work.FOOT, work.SPRING, work.WALL_TOP, work.BED, work.TOP = .300, 1.191, 2.121, 2.196, 2.346
work.SET = rad(20.5)
work.mitre = lambda s: V((-math.sin(pi / N), s * math.cos(pi / N), 0))


def _flat(s):
    n = V((math.cos(pi / N), s * math.sin(pi / N), 0))
    return n * (R + .073), n


_stone = work.stone


def _plain(*a, **more):
    more["chips"] = more.get("chips", .5) * .16
    more["rounds"], more["grid"] = 1, 1.0
    return _stone(*a, **more)


def _voussoir(line, *a, **more):
    """The profile of an arch without its smallest steps, sharp-edged: there are three hundred of them."""
    more["chips"] = 0
    before = len(parts)
    out = _wedge(line, *a, **more)
    for thing, _ in parts[before:]:
        thing.modifiers.clear()
    return out


_wedge = work.wedge_stone


def _slim(line):
    """Leaves out points of a moulding that hardly bend it."""
    out = [line[0]]
    for a, b, c in zip(line, line[1:], line[2:]):
        if abs((V(b) - V(out[-1])).angle(V(c) - V(b), 0)) > .45 or math.dist(b, out[-1]) > .03:
            out.append(b)
    return out + [line[-1]]


def heads():
    """As in the hearth's arcade, with three leaves on the outer sides of each shaft."""
    for a in work.SHAFTS:
        lathe("stone_cut", [(.046, 0), (.056, .008), (.045, .019), (.048, .062), (.058, .092), (.076, .112), (.087, .130), (.086, .153)], work.polar(work.STEP, a), sides=12)
        for i in (-1, 0, 1):
            work.leaf().matrix_world = at(work.polar(work.STEP, a), turned(0, 0, a + i * rad(58)))


def feet():
    for a in work.SHAFTS:
        lathe("stone_cut", [(.088, -.003), (.089, .044), (.075, .064), (.0785, .085), (.063, .101), (.0605, .114), (.0665, .126), (.050, .138)], work.polar(work.STEP, a), sides=12)


work.flat, work.stone, work.wedge_stone, work.heads, work.feet = _flat, _plain, _voussoir, heads, feet
work.FIRST, work.SECOND, work.SPREAD = (_slim(q) for q in (work.FIRST, work.SECOND, work.SPREAD))
TOP = work.TOP * BIG
FLOOR = work.FOOT * BIG

SOOT = [((BELL.x, BELL.y, 2.6), 2.3, .85), ((BELL.x, BELL.y, 1.0), 1.7, 1.2)] + \
       [(tuple(BELL + polar(2.3, rad(15 + 30 * i), 2.35)), .55, .7) for i in range(N)] + \
       [(tuple(BELL + polar(2.45, rad(15 + 30 * i), 2.95)), .5, .5) for i in range(N)]


def side():
    """One bay, as in the hearth's arcade, with the heights of the wider arch."""
    up = math.acos(work.OFF / work.BEND)
    work.core_lime(up)
    for s in (-1, 1):
        for i in range(6):
            work.wedge_stone(work.FIRST, s, up * i / 6, up * (i + 1) / 6, i == 0, i == 5, chips=.35, big=.012)
        for i in range(5):
            work.wedge_stone(work.SECOND, s, work.SET + (up - work.SET) * i / 5, work.SET + (up - work.SET) * (i + 1) / 5, False, i == 4, chips=.6, big=.015)
    for i in range(2):
        work.wedge_stone(work.SPREAD, 1, work.SET * i / 2, work.SET * (i + 1) / 2, i == 0, corner=True, chips=0)
    h, high = work.GAP / 2, work.WALL_TOP - work.SPRING
    q = work.BEND + work.OUTER + work.GAP
    courses = (.330, .500, .660, .790, high)
    for a, b in zip(courses[:3], courses[1:4]):
        work.wall_stone(a + (h if a > .33 else 0), b - h, work.reach)
    end = .20
    work.wall_stone(courses[3] + h, courses[4] - h, lambda _: end + h)
    rings = []
    for i in range(13):
        y = -(end - h) + 2 * (end - h) * i / 12
        z = max(courses[3] + h, math.sqrt(q * q - (abs(y) + work.OFF) ** 2))
        rings.append([(work.FACE + .095, y, work.SPRING + z), (work.FACE - .095, y, work.SPRING + z), (work.FACE - .095, y, work.SPRING + high - h), (work.FACE + .095, y, work.SPRING + high - h)])
    work.stone(*work.skin(rings), chips=1)


def cornice():
    d, W, B, T = R - .95, work.WALL_TOP, work.BED, work.TOP
    lathe("lime", [(.795 + d, T - .012), (.80 + d, T - .0002), (1.034 + d, T - .0002), (1.040 + d, T - .006)], sides=72)
    work.ring_of([(.785 + d, W), (1.012 + d, W), (1.020 + d, W + .003), (1.044 + d, W + .016), (1.0575 + d, W + .020), (1.0575 + d, B - work.GAP), (.785 + d, B - work.GAP)], 24, 0, edge=.003)
    line = [(1.074, 0), (1.077, .004), (1.077, .013), (1.060, .021), (1.054, .030), (1.053, .042), (1.058, .054), (1.070, .064), (1.088, .070),
            (1.106, .073), (1.118, .078), (1.125, .087), (1.126, .097), (1.120, .107), (1.110, .112), (1.050, .150)]
    work.ring_of([(.765 + d, B)] + [(r + d, B + z) for r, z in line] + [(.765 + d, T)], 24, pi / 24, edge=.0025, chips=2)
    for i in range(48):
        a = 2 * pi * (i + .5) / 48
        work.one("stone_cut", work.flower, at(polar(1.053 + d, a, B + .041), towards(polar(1, a))) @ turned(0, 0, pi / 4), ("flower",))
    # the iron ring that holds the thrust, in four lengths drawn together by wedges
    z = (W + .020 + B - work.GAP) / 2
    for i in range(4):
        a, b = pi / 2 * i + .02, pi / 2 * (i + 1) - .02
        lathe("iron_forged", [(1.058 + d, z - .021), (1.070 + d, z - .021), (1.071 + d, z - .018), (1.071 + d, z + .018), (1.070 + d, z + .021), (1.058 + d, z + .021)], start=a, end=b, sides=24)
        with placed(polar(1.071 + d, pi / 2 * i, z), towards(polar(1, pi / 2 * i))):
            for s in (-1, 1):
                box("iron_forged", (.050, .024, .052), (0, s * .038, .014), edge=.004)
            wedge((0, 0, .022), (1, 0, 0), (0, 0, 1), .105, .036, .012)


def steps():
    """Two round steps of wedge stones, flags between the piers."""
    for outer, inner, z0, z1, n, off in ((3.02, 2.2, -.02, .195, 30, 0), (2.78, 1.9, .1965, FLOOR, 24, .5)):
        for i in range(n):
            half = pi / n
            rings = []
            for k in range(3):
                t = half * (k - 1)
                g = .0035 / inner / half
                rings.append([polar(r, t * (1 - g * inner / r), z) for r, z in ((inner, z0), (outer - .012, z0), (outer - .012, z1 - .055), (outer, z1 - .042), (outer, z1), (inner, z1))])
            _stone(*work.skin(rings), place=turned(0, 0, 2 * half * (i + off)), chips=1 if i % 7 == 3 else 0, big=.03, grid=1.0, rounds=1, sharp=60, edge=.006)
    lathe("brick_laid", [(0, FLOOR - .012), (2.0, FLOOR - .012)], sides=48)


def hearth_bed():
    """The fire: a drum of brick with an iron grate, the bed heaped on it."""
    r = 1.50
    lathe("brick_laid", [(r, FLOOR - .02), (r, .86)], sides=60)
    lathe("iron_cast", [(r - .02, .86), (r + .030, .86), (r + .036, .866), (r + .036, .915), (r + .030, .922), (r - .05, .922), (r - .06, .90)], sides=60)
    for i in range(12):                 # cast fire bars that keep the coals in
        a = rad(30 * i)
        if i % 2 == 0:
            with placed(polar(r + .005, a, .92), turned(0, 0, a)):
                plate("iron_cast", [(0, 0), (.030, 0), (.024, .16), (.010, .23), (-.004, .16)], .040, turn=X90, edge=.004)
    for z in (.99, 1.06):
        gap = rad(11)
        lathe("iron_forged", [(r + .004, z - .011), (r + .018, z - .011), (r + .018, z + .011), (r + .004, z + .011), (r + .004, z - .011)], start=HOLE + gap, end=HOLE + 2 * pi - gap, sides=60)
    high = lambda q: .30 * (1 - (q / 1.5) ** 2) ** .8
    lathe("fire", [(1.48, .90)] + [(q, .93 + high(q) * .9) for q in (1.42, 1.25, 1.0, .72, .40)] + [(0, .93 + high(0) * .9)], sides=48)
    count = 240
    for i in range(count):
        q, t = 1.44 * math.sqrt((i + .5) / count), i * 2.39996 + dice().uniform(-.05, .05)
        kind = dice().choice(("fire", "hot_red", "hot_red", "heart", "slate") if q < .75 else ("hot_red", "hot_red", "slate", "slate", "fire") if q < 1.15 else ("slate",) * 4 + ("hot_red",))
        z, size = .955 + high(q) + dice().uniform(-.014, .014), dice().uniform(.070, .110)
        p = polar(q, t, z)
        along = p.x * math.cos(HOLE) + p.y * math.sin(HOLE)
        if along > .6 and abs(p.y * math.cos(HOLE) - p.x * math.sin(HOLE)) < .30:        # raked low where the fire iron runs
            p.z = min(z, 1.14 - size)
        furnace.coal(p, size, kind, dice().randrange(5))
    # tongues of flame that lick up to the pan
    for i in range(15):
        q, t = dice().uniform(.15, 1.15), i * 2.39996
        h, w = dice().uniform(.28, .62) * (1.15 - .4 * q), dice().uniform(.06, .12)
        c, lean = polar(q, t, .98 + high(q)), polar(dice().uniform(-.12, .12), dice().random() * 6)
        rings = [[c + polar(w * k, 2 * pi * j / 6 + s * 1.3, h * s) + lean * s * s * 1.6 + polar(.05 * math.sin(7 * s + i), t + 1) for j in range(6)]
                 for s, k in ((0, .7), (.15, 1), (.35, .85), (.6, .5), (.82, .22), (1, .02))]
        loft("fire", rings, caps=False)


def pan():
    """The copper pan: beaten from two rows of sheets, riveted over each other, black below, hung on a bronze ring."""
    line = [(0, 1.78), (.6, 1.80), (1.05, 1.87), (1.45, 2.02), (1.74, 2.28), (1.88, 2.62), (1.92, 3.02)]
    f = spline([(z, r) for r, z in line[1:]])
    lathe("copper_old", line, sides=72)
    for i in range(16):                 # upright seams with their rivets
        a = 2 * pi * (i + .5) / 16
        for k in range(5):
            z = 2.10 + .18 * k
            r = f(z)
            rivet(polar(r + .001, a, z), towards(polar(1, a, -.4)), .012, "copper_old")
        loft("copper_old", [[polar(f(z) + o, a + s / f(z), z) for s, o in ((-.028, -.002), (-.026, .005), (.026, .005), (.028, -.002))] for z in (1.98, 2.1, 2.3, 2.5, 2.7, 2.9, 3.0)])


def rim():
    """What the glass stands in: a bronze kerb on the cornice with pointed vents for the smoke, held down by twelve clamps."""
    z = TOP
    lathe("iron_forged", [(1.88, z - .03), (2.20, z - .03), (2.215, z - .015), (2.215, z + .02), (2.205, z + .03), (2.12, z + .03)], sides=96)
    n = 48                              # the vents: little arches side by side
    for i in range(n):
        a = 2 * pi * (i + .5) / n
        with placed(polar(2.150, a, z + .028), turned(0, 0, a + pi / 2)):
            pointed_frame("bronze", .190, .055, .030, .022, turn=X90, steps=5, edge=.003, rounds=1)
    lathe("bronze", [(2.02, z + .245), (2.16, z + .245), (2.185, z + .252), (2.192, z + .265), (2.185, z + .278), (2.165, z + .285), (2.150, z + .297), (2.146, z + .315), (2.155, z + .330), (2.158, z + .342), (2.148, z + .352), (2.075, z + .356), (2.075, z + .30), (2.02, z + .30), (2.02, z + .245)], sides=120)
    lathe("iron_forged", [(1.90, z), (2.10, z + .02), (2.10, z + .25)], sides=72)          # dark behind the vents
    for i in range(12):
        a = rad(30 * i)
        with placed(polar(0, 0, z), turned(0, 0, a)):
            line = [(2.30, .000), (2.30, .040), (2.262, .060), (2.236, .120), (2.232, .262), (2.215, .306), (2.170, .322), (2.150, .322), (2.150, .300), (2.196, .286), (2.206, .262), (2.206, .110), (2.215, .06), (2.216, 0)]
            plate("iron_forged", line, .055, turn=X90, edge=.004)
            bolt((2.262, 0, .052), towards((.8, 0, 1)), .030)


def make():
    with placed(BELL):
        steps()
        before = len(parts)
        with placed(turn=Matrix.Diagonal((BIG, BIG, BIG, 1))):
            for i in range(N):
                with placed(polar(R, 2 * pi * i / N), turned(0, 0, 2 * pi * i / N)):
                    work.pier()
                with placed(turn=turned(0, 0, 2 * pi * i / N)):
                    work.roll(0)
                with placed(turn=turned(0, 0, 2 * pi * (i + .5) / N)):
                    side()
            cornice()
        seen = set()
        for thing, _ in parts[before:]:     # the scan keeps its true size
            layer = thing.data.uv_layers.active
            if layer and thing.data.name not in seen:
                seen.add(thing.data.name)
                for loop in layer.data:
                    loop.uv = (loop.uv[0] * BIG, loop.uv[1] * BIG)
        hearth_bed()
        pan()
        rim()
        work.whole()
        mark("fire_1", (0, 0, 1.55))
        mark("fire_2", (.0, -1.0, 1.5))
        mark("smoke_1", (0, 2.2, TOP + .2))


from still.slim import lighten  # noqa: E402
make = lighten(make)
