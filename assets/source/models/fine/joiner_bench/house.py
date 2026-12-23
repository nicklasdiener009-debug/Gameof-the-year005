"""The hall: seven slim posts (none in the middle of the western front, where a deep beam spans instead, so that
the bench is seen), high eaves, four hammer-beam trusses, a tiled roof with a raised strip of windows along the ridge, a
hoist beam in the south gable.

Slopes are described by x (from the middle), y and n (metres out of the underside of the common rafters)."""
import kit
from hearth.drive import box, lathe, nail, nut, plate, rivet, tube
from hearth.frame import end_grain, hewn, slab
from joiner_bench import motion as m
from joiner_bench.slim import slim
from parts.shared import flat, quarter
from workshops.shared import *

PX = 3.12                                   # posts
ROWS = (-4.15, -1.45, 1.45, 4.15)
S = .48                                     # rise of the roof
TILT = math.atan(S)
C, N = math.cos(TILT), math.sin(TILT)
Z0 = 3.766                                  # underside of the rafters over the posts
END = 4.72                                  # the roof ends here, south and north
EAVE = 3.44
RAFTER, BOARD = .085, .018
SKIN = RAFTER + BOARD                       # tiles lie on this
LX, LY = .50, 3.32                          # half the lantern
BEAM = (3.536, 3.676)                       # hammer beam
PLATE = (3.676, 3.791)
HX = 2.17                                   # hammer posts
COLLAR = (4.36, 4.48)


def under(x):
    return Z0 + (PX - abs(x)) * S


def on(s, x, y, n):
    """x: distance from the middle, s: side."""
    return V((s * (x + n * N), y, under(x) + n * C))


def slope(s, x, y, n=0.0):
    """Directions on a slope: x north, y up the slope, z out of it."""
    up, out = V((-s * C, 0, N)), V((s * N, 0, C))
    return at(on(s, x, y, n), Matrix((up.cross(out), up, out)).transposed().to_4x4())


# ------------------------------------------------------------------------------------------------ posts and trusses

def gone(x, y):
    return x < 0 and y == ROWS[1]


def posts():
    for x in (-PX, PX):
        for y in ROWS:
            if gone(x, y):
                continue
            stack("stone_cut", [(0, 0), (0, .20), (.012, .222), (.012, .24), (.030, .262), (.036, .30)], .30, .30, (x, y, 0), edge=.006)
            stopped("oak", .165, .165, .30, BEAM[0], .022, .55, (x, y, 0))
            for z in (.345, .66):
                drive.band(.165, .165, .036, (x, y, z))
            # straps out of the stone
            for t in (-1, 1):
                plate("iron_forged", [(-.018, .27), (.018, .27), (.018, .60), (.026, .72), (0, .80), (-.026, .72), (-.018, .60)], .007, (x, y + t * .0865, 0), X90, edge=.0015)
                nail((x, y + t * .090, .735), towards((0, t, 0)), .018)


def truss(y):
    gable = abs(y) > 4
    for s in (-1, 1):
        # hammer beam with its carved nose, brace from the post
        z = sum(BEAM) / 2
        carved((s * 3.33, y, z), (s * (HX - .16), y, z), .125, BEAM[1] - BEAM[0], (True, True))
        if not gone(s * PX, y):
            brace((s * (PX - .0825), y, 2.88), (-s, 0, 0), BEAM[0], .8, .115, .085, 1.02)
        for q in (-.03, .03):
            peg((s * (PX + q), y - .0625, z + q * .5), (0, -1, 0))
            peg((s * (PX + q), y + .0625, z + q * .5), (0, 1, 0))
        # hammer post with a turned drop under it
        top = under(HX) - .155
        stopped("oak", .105, .105, BEAM[1], top + .06, .014, .07, (s * HX, y, 0))
        lathe("oak_dark", [(0, 2.975), (.012, 2.978), (.022, 2.995), (.014, 3.016), (.030, 3.028), (.044, 3.050), (.040, 3.072), (.052, 3.084), (.052, 3.1005), (0, 3.1005)], (s * HX, y, BEAM[0] - 3.10), sides=16)
        for t in (-1, 1):
            peg((s * HX, y + t * .0625, z), (0, t, 0))
        # principal rafter
        a, b = on(s, 3.28, y, -.070), on(s, .035, y, -.070)
        d = (b - a).normalized()
        long = (b - a).length
        loft("oak", [[(p, q, z_) for p, q in eight(.110, .140, c)] for z_, c in ((0, .004), (.32, .004), (.36, .016), (long - .12, .016), (long - .08, .004), (long, .004))],
             place=at(a, Matrix((V((0, 1, 0)), d.cross(V((0, 1, 0))), d)).transposed().to_4x4()), edge=0, grain=2)
        # arch from the hammer post up to the collar
        reach, drop = HX - .0525 - .02, COLLAR[0] - BEAM[1] - .08
        inner = quarter(reach, drop, 12)[0]
        outer = outward(inner, .088)
        shape = [(p, q) for p, q in inner] + [(reach, .02)] + [(p, min(q, .02)) for p, q in reversed(outer) if p < reach]
        plate("oak", [(s * (HX - .0525 - p), COLLAR[0] + q) for p, q in flat(shape)][::-s], .075, (0, y, 0), X90, edge=.005, grain=0)
    xc = PX - (COLLAR[1] - Z0) / S - .10
    hewn_beam((-xc, y, sum(COLLAR) / 2), (xc, y, sum(COLLAR) / 2), .095, COLLAR[1] - COLLAR[0], ((.12, 2 * xc - .12),), .013)
    for s in (-1, 1):
        for q in (.10, .16):
            for t in (-1, 1):
                peg((s * (xc - q), y + t * .0475, sum(COLLAR) / 2 + (q - .13) * .4), (0, t, 0), .009)
    # crown post, on it (between the lantern's ends) the feet of the upper ties
    z1 = under(0) - .16
    stopped("oak", .095, .095, COLLAR[1], z1 + .10, .013, .05, (0, y, 0))
    for s in (-1, 1):
        a = [(s * .0475, y, COLLAR[1] + .16), (s * .09, y, COLLAR[1] + .30), (s * .19, y, COLLAR[1] + .40), (s * .33, y, under(.33) - .150)]
        forged(a, (0, 1, 0), .060, .050, surface="oak")


def long_timbers():
    for s in (-1, 1):
        carved((s * PX, -END - .03, sum(PLATE) / 2), (s * PX, END + .03, sum(PLATE) / 2), .125, PLATE[1] - PLATE[0])
        rows = [y for y in ROWS if not gone(s * PX, y)]
        for a, b in zip(rows, rows[1:]):
            wide = b - a > 4
            for y, t in ((a, 1), (b, -1)):
                brace((s * PX, y + t * .0825, 2.55 if wide else 3.06), (0, t, 0), BEAM[0] - .24 if wide else PLATE[0], 1.5 if wide else .7, .095, .075, 2.0 if wide else .95)
            if wide:                                                # the deep beam that carries the truss without a post
                carved((s * PX, a, BEAM[0] - .12), (s * PX, b, BEAM[0] - .12), .14, .24)
            for x in (2.62, 1.42):                                  # purlins let into the principals
                p, q = on(s, x, a + .055, -.050), on(s, x, b - .055, -.050)
                timber_along(p, q, .085, .100, s)
        for x in (2.62, 1.42):
            for y in (-1, 1):
                p, q = on(s, x, y * (4.15 + .055), -.050), on(s, x, y * (END + .02), -.050)
                timber_along(p, q, .085, .100, s)
        # curb of the lantern
        timber_along(on(s, LX + .035, -LY, -.040), on(s, LX + .035, LY, -.040), .080, .080, s)
    # ridge pieces at both ends; the southern one is the hoist beam's stay
    for y in (-1, 1):
        box("oak", (.055, END - LY, .15), (0, y * (END + LY) / 2, under(0) - .035), edge=.004)


def timber_along(p, q, wide, high, s):
    d = V((0, 1, 0)) if q.y > p.y else V((0, -1, 0))
    out = V((s * N, 0, C))
    long = (q - p).length
    loft("oak", [[(a, b, z) for a, b in eight(wide, high, c)] for z, c in ((0, .003), (.05, .003), (.08, .012), (long - .08, .012), (long - .05, .003), (long, .003))],
         place=at(p, Matrix((out.cross(d), out, d)).transposed().to_4x4()), edge=0, grain=2)


def rafters():
    n = 21
    for s in (-1, 1):
        for i in range(n):
            y = -END + .04 + (2 * END - .08) * i / (n - 1)
            if min(abs(y - r) for r in ROWS) < .02:
                continue
            top = LX if abs(y) < LY else .004
            low = EAVE - .03
            line = [(0, .030), (.05, .004), (.09, 0), ((low - top) / C, 0), ((low - top) / C, RAFTER), (0, RAFTER)]
            here = slope(s, low, y)
            plate("oak", line, .058, turn=here @ Matrix(((0, 0, 1, 0), (1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 0, 1))), edge=0, grain=0)
        # boards, seen from below only
        rows = 13
        for a, b, top in ((-END, -LY, .0), (-LY, LY, LX), (LY, END, .0)):
            count = max(1, round((EAVE - top) / C / .27))
            each = (EAVE - top) / C / count
            for i in range(count):
                x = EAVE - (i + .5) * each * C
                p, q = (b - a) / 2 - .001, each / 2 + .004
                finish(raw([(-p, -q, .0025), (p, -q, .0025), (p, q, 0), (-p, q, 0)], [(3, 2, 1, 0)]), "oak", slope(s, x, (a + b) / 2, RAFTER), edge=0, grain=0)


# ------------------------------------------------------------------------------------------------ tiles

WIDE, LONG, LAP = .200, .205, .153


def one_tile():
    """A flat clay tile with a rounded lower edge, a hair thicker there. Lies on y 0 (its lower tip) to LONG."""
    w, h = WIDE / 2 + .0002, .0125
    line = [(w, LONG), (-w, LONG), (-w, .046), (-w * .52, .005), (w * .52, .005), (w, .046)]
    n, bite = len(line), .003
    points = [(x, y, 0) for x, y in line] + [(x * (1 - bite / w), y + (bite if y < .06 else 0), h) for x, y in line]
    # only the lower edge shows: the sides touch the neighbours, the upper end lies under the next row
    return finish(raw(points, [tuple(range(n, 2 * n))] + [(q, (q + 1) % n, (q + 1) % n + n, q + n) for q in (2, 3, 4)]), "tile_clay", edge=0, grain=1, sharp=30)


def cover(place, long, rows, lap, first=0, seed=0):
    """Tiles on a rectangle: `place` has x along the eaves, y up the slope, z out, its middle at the lowest row. Row
    `first` is the first one to lie. Every tile is a piece of its own: fired unlike its neighbours."""
    cols = round(long / WIDE)
    wide = long / cols
    d = dice()
    lean = math.atan(.0125 / lap)
    for r in range(first, rows):
        half = r % 2
        for c in range(cols + half):
            x = -long / 2 + (c + (.5 if not half else 0)) * wide
            here = place @ at((x, r * lap + d.uniform(-.0025, .0025), .0135 + d.uniform(0, .0015)), turned(-lean + d.uniform(-.008, .004), d.uniform(-.008, .008), d.uniform(-.010, .010)))
            if half and c in (0, cols):                         # half tiles at the ends
                here = here @ at((WIDE / 4 * (1 if c == 0 else -1), 0, 0)) @ Matrix.Diagonal((.5, 1, 1, 1))
            kit._repeat(("tile", 1), one_tile, here)


def ridge(a, b, z, each=.30, r=.075):
    """Hollow tiles over a ridge along y, each one lapping over the next."""
    count = round((b - a) / each)
    each = (b - a) / count
    for i in range(count):
        y = a + i * each
        rings = []
        for t, k in ((0, 1.10), (.030, 1.10), (.034, 1.0), (each + .02, .92)):
            ring = [(q * math.sin(v), t, q * math.cos(v)) for q, back in ((r * k, 1), (r * k - .012, -1)) for v in (back * (-1.75 + 3.5 * j / 8) for j in range(9))]
            rings.append(ring)
        loft("tile_clay", rings, place=at((0, y, z)), edge=0, grain=1)


def tiles():
    for s in (-1, 1):
        whole = (EAVE + .02 - .02) / C                           # all rows run on over the full length of the house
        rows = math.ceil((whole - LONG) / LAP) + 1
        lap = (whole - LONG) / (rows - 1)
        upto = math.ceil(((EAVE + .02 - LX - .06) / C - LONG) / lap) + 1
        cover(slope(s, EAVE + .02, 0, SKIN), 2 * END + .04, upto, lap)
        for t in (-1, 1):
            cover(slope(s, EAVE + .02, t * (END + .02 + LY + .02) / 2, SKIN), END - LY, rows, lap, upto)
        # lead where the lantern stands on the roof
        for y in (0,):
            with placed((0, 0, 0), slope(s, LX + .085, 0, SKIN + .030)):
                box("iron_cast", (2 * LY + .10, .10, .004), edge=.001)
    z = under(0) + (SKIN + .02) / C - .045
    ridge(-END - .03, -LY - .06, z)
    ridge(LY + .06, END + .03, z)


# ------------------------------------------------------------------------------------------------ the strip of windows

SILL = 5.135
HEAD = 5.535
LS = .60                                    # rise of its roof


def lantern():
    bays = 10
    each = 2 * LY / bays
    for s in (-1, 1):
        x = s * (LX - .012)
        box("oak", (.085, 2 * LY + .10, .050), (x, 0, SILL + .010), edge=0)
        box("oak", (.080, 2 * LY + .16, .055), (x, 0, HEAD + .0275), edge=0)
        for i in range(bays + 1):
            y = -LY + i * each
            stopped("oak", .062, .062, SILL + .03, HEAD, .008, .03, (x, y, 0))
        for i in range(bays):                                    # two pointed lights in each bay, leaded
            y = -LY + (i + .5) * each
            w, h0, h1 = each - .064, SILL + .035, HEAD
            half = w / 2
            lights = []
            for t in (-1, 1):
                clear = half - .040
                lights.append([(t * half / 2 + p, q) for p, q in [(-clear / 2, h0 + .025)] + pointed(clear, h1 - .045 - clear * .92, 6) + [(clear / 2, h0 + .025)]])
            plate("oak", [(-half, h0), (half, h0), (half, h1), (-half, h1)], .026, (x, y, 0), turned(0, 0, pi / 2) @ X90, holes=lights, edge=0, grain=1)
            for t in (-1, 1):
                c = y + t * half / 2
                w2 = half - .040
                for q in range(-2, 3):                           # lead cames, crossing
                    for g in (-1, 1):
                        a, b = clip_line(c, q * .085, g, w2 / 2, h0 + .025, h1 - .045 - w2 * .30)
                        if a:
                            box("iron_cast", (.005, .005, math.dist(a, b)), (x, (a[0] + b[0]) / 2, (a[1] + b[1]) / 2), turned(-math.atan2(b[0] - a[0], b[1] - a[1])), edge=0)
        # rafters and boards of the small roof
        top, low = HEAD + .055, .66
        t0 = math.atan(LS)
        place = lambda y, n=0.0: at((s * (low + n * math.sin(t0)), y, top - (low - LX) * LS + n * math.cos(t0)),
                                    Matrix((V((0, s, 0)), V((-s * math.cos(t0), 0, math.sin(t0))), V((s * math.sin(t0), 0, math.cos(t0))))).transposed().to_4x4())
        long = low / math.cos(t0)
        for i in range(bays * 2 + 1):
            y = -LY - .07 + (2 * LY + .14) * i / (bays * 2)
            with placed((0, 0, 0), place(y, .022)):
                box("oak", (.045, long - .004, .044), (0, long / 2, 0), edge=0, grain=1)
        for i in range(3):
            with placed((0, 0, 0), place(0, .044 + .007)):
                box("oak", (2 * LY + .24, long / 3 - .003, .014), (0, long * (i + .5) / 3, 0), edge=0, grain=0)
        cover(place(0, .058) @ at((0, -.03, 0)), 2 * LY + .28, 6, (long + .012 - LONG) / 5)
    zr = HEAD + .055 + LX * LS + .058 / math.cos(t0) - .035
    ridge(-LY - .15, LY + .15, zr, .30, .060)
    for t in (-1, 1):                                            # its gables: a board with a pointed eye
        y = t * (LY + .02)
        shape = [(-LX - .02, SILL - .06), (LX + .02, SILL - .06), (LX + .02, HEAD + .04), (0, HEAD + .045 + LX * LS), (-LX - .02, HEAD + .04)]
        eye = [[(p + c, SILL + .10 + q) for p, q in [(-.085, 0)] + pointed(.17, .17 + (.06 if c == 0 else 0), 6) + [(.085, 0)]] for c in (-.25, 0, .25)]
        plate("oak", shape, .030, (0, y, 0), X90, holes=eye, edge=.004, grain=1)


def clip_line(c, off, g, half, low, high):
    """A slanting came in the rectangle c +- half, low..high; it goes through (c + off, middle)."""
    mid = (low + high) / 2
    t0, t1 = -9, 9
    for p, d, lo, hi in ((off, g * .55, -half, half), (0, .835, low - mid, high - mid)):
        a, b = (lo - p) / d, (hi - p) / d
        t0, t1 = max(t0, min(a, b)), min(t1, max(a, b))
    if t1 - t0 < .03:
        return None, None
    return (c + off + g * .55 * t0, mid + .835 * t0), (c + off + g * .55 * t1, mid + .835 * t1)


# ------------------------------------------------------------------------------------------------ gables

def gables():
    for t in (-1, 1):
        y = t * (END + .022)
        for s in (-1, 1):                                        # barge boards with a cusped lower edge
            long = EAVE / C
            n = 11
            low = []
            for i in range(n):
                a, b = long * i / n, long * (i + 1) / n
                low += [(a + .006, -.045)] + [(a + (b - a) * q, -.045 + .060 * math.sin(pi * q) ** .8) for q in (.2, .4, .6, .8)] + [(b - .006, -.045)]
            line = low + [(long, SKIN + .020), (0, SKIN + .020)]
            here = slope(s, EAVE, y) @ Matrix(((0, 0, 1, 0), (1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 0, 1)))
            plate("oak", flat(line), .030, turn=here, edge=.004, grain=0)
        apex = under(0) + SKIN / C
        lathe("oak_dark", [(0, apex - .34), (.010, apex - .335), (.022, apex - .315), (.014, apex - .29), (.034, apex - .27), (.034, apex + .10), (.044, apex + .115), (.044, apex + .135), (.022, apex + .155), (.030, apex + .19), (.036, apex + .22), (.026, apex + .26), (.008, apex + .33), (0, apex + .35)], (0, y + t * .012, 0), sides=16)
        # boards over the collar, with a pointed light
        y = t * 4.15
        x1 = PX - (COLLAR[1] - Z0) / S - .15
        n = 10
        for i in range(n):
            a, b = -x1 + 2 * x1 * i / n + .0015, -x1 + 2 * x1 * (i + 1) / n - .0015
            tops = [(b, under(b) - .15), (a, under(a) - .15)]
            if a < 0 < b:
                tops.insert(1, (0, under(0) - .15))
            low = COLLAR[1] - .02
            if min(q for _, q in tops) - low < .03:
                continue
            open_ = lambda x: 4.72 + .30 * math.sqrt(max(0, 1 - (abs(x) / .30) ** 1.4)) if abs(x) < .30 else None
            if t < 0 and (a + b) / 2 > -.30 and (a + b) / 2 < .30:
                continue
            plate("oak", [(a, low), (b, low)] + tops, .020, (0, y + t * .060, 0), X90, edge=.002, grain=1)


def hoist():
    """The beam that stands out of the south gable, a pulley in an iron fork, a rope with its hook tied up to a cleat."""
    z = COLLAR[1] + .075
    carved((0, -4.93, z), (0, -1.45, z), .11, .15, (True, False))
    y = -4.80
    low = z - .075
    lathe("iron_forged", [(0, low - .012), (.030, low - .012), (.030, low), (0, low)], (0, y, 0), sides=16)
    hub = V((0, y, low - .155))
    for s in (-1, 1):
        plate("iron_forged", [(-.012, -.030), (.012, -.030), (.016, .060), (.012, .150), (-.012, .150), (-.016, .060)], .007, hub + V((s * .026, 0, 0)), turned(0, 0, pi / 2) @ X90, edge=.0015)
    lathe("oak_dark", [(.010, -.017), (.084, -.017), (.076, -.006), (.076, .006), (.084, .017), (.010, .017), (.010, -.017)], hub, Y90, sides=28)
    rod("iron_forged", hub - V((.036, 0, 0)), hub + V((.036, 0, 0)), .010, 12, edge=.001, rounds=1)
    front, back = y - .083, y + .083
    arc = [(0, y - .083 * math.cos(t), hub.z + .083 * math.sin(t)) for t in (pi * i / 10 for i in range(11))]
    hook = 3.42
    sweep("rope", [(0, front, hook + .10), (0, front, hub.z - .3)] + arc + [(0, back + .10, hub.z - .30), (.0, back + .32, COLLAR[0] + .05), (0, -4.15 - .075, COLLAR[0] + .03)], .0095, round_=0)
    lathe("iron_forged", [(0, hook - .01), (.018, hook), (.020, hook + .06), (.012, hook + .10), (0, hook + .102)], (0, front, 0), sides=14)
    line = [(0, front, hook + .01), (0, front, hook - .03)] + [(0, front - .040 * math.sin(t) * 1.0, hook - .075 + .045 * math.cos(t)) for t in (pi * i / 8 * 1.35 for i in range(1, 9))]
    sweep("iron_forged", line, .0085, round_=0)
    for q in (-1, 1):                                             # cleat on the collar
        box("iron_forged", (.10, .014, .018), (0, -4.15 - .075, COLLAR[0] + .06), edge=.003) if q > 0 else box("iron_forged", (.022, .030, .022), (0, -4.15 - .060, COLLAR[0] + .06), edge=.002)


def make():
    posts()
    for y in ROWS:
        truss(y)
    long_timbers()
    rafters()
    tiles()
    lantern()
    gables()
    hoist()
    slim()
