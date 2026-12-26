"""The assembling tower: four piers over the hinder half of the bench carry a steep tiled gable, and in front of the gable
hangs the great wheel, the closing ring again, with the key part beating in its middle. It is driven from the upper shaft
by two pairs of bevel wheels and a pinion. Two small tiled roofs on posts shelter the tool racks west and east.

Slopes are described by x (from the middle of the roof), y and n (metres out of the underside of the rafters)."""
import kit
from hearth.drive import bevel, box, hull, lathe, nail, nut, plate, rivet, tube
from hearth.frame import hewn
from joiner_bench import motion as m
from joiner_bench.slim import slim
from parts.shared import flat
from workshops.shared import *

PX = 3.12                                   # posts of the racks
ROWS = (-4.15, -1.45, 1.45, 4.15)

TX = 1.55                                   # piers of the tower
TY = (-.35, 1.45)
PLATE = (4.26, 4.42)                        # wall plate on the piers
RIDGE_UNDER = 5.61
RAFTER, BOARD = .085, .018
SKIN = RAFTER + BOARD                       # tiles lie on this
ROOF_Y = (-.47, 1.68)
EAVE = 1.84                                 # x of the eaves

# ---- the drive of the great wheel
VX = 1.36                                   # upright shaft, over the upper shaft at y 0
WZ = m.WHEEL_AXIS                           # middle of the great wheel, and the lay shaft's height
WY = -.63                                   # its plane
MOD = .0378
TEETH, PINION = 54, 18


class Roof:
    """A gable roof whose ridge runs along y: x0 its middle, z_in the underside of the rafters at |x - x0| = half."""
    def __init__(self, x0, half, z_in, top, eave):
        self.x0, self.half, self.z_in, self.eave = x0, half, z_in, eave
        self.rise = (top - z_in) / half
        t = math.atan(self.rise)
        self.c, self.n = math.cos(t), math.sin(t)

    def under(self, x):
        return self.z_in + (self.half - abs(x)) * self.rise

    def on(self, s, x, y, n):
        return V((self.x0 + s * (x + n * self.n), y, self.under(x) + n * self.c))

    def slope(self, s, x, y, n=0.0):
        """Directions on a slope: x north, y up the slope, z out of it."""
        up, out = V((-s * self.c, 0, self.n)), V((s * self.n, 0, self.c))
        return at(self.on(s, x, y, n), Matrix((up.cross(out), up, out)).transposed().to_4x4())


TOWER = Roof(0.0, TX, PLATE[1], RIDGE_UNDER, EAVE)


def under(x):
    return TOWER.under(x)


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




def barge(r, s, y, long, cusps):
    """One barge board, built of short upright slices, so that no face of it is a sliver."""
    here = r.slope(s, r.eave, y)
    rings = []
    for i in range(cusps):
        for j in range(5):
            a = long * (i + j / 5) / cusps
            low = -.045 + .055 * math.sin(pi * j / 5) ** .8
            rings.append([(-.017, a, low), (.017, a, low), (.017, a, SKIN + .020), (-.017, a, SKIN + .020)])
    rings.append([(-.017, long, -.045), (.017, long, -.045), (.017, long, SKIN + .020), (-.017, long, SKIN + .020)])
    # slope() has x north, y up the roof, z out of it
    loft("oak", rings, place=here, edge=.004, grain=1)


def roof(r, y0, y1, rafters, finials=True, cusps=9):
    """Rafters, boards, tiles, ridge and cusped barge boards of one gable roof."""
    long = (r.eave) / r.c
    y_mid, deep = (y0 + y1) / 2, y1 - y0
    for s in (-1, 1):
        for i in range(rafters):
            y = y0 + .06 + (deep - .12) * i / (rafters - 1)
            line = [(0, .030), (.05, .004), (.09, 0), (long - .02, 0), (long - .02, RAFTER), (0, RAFTER)]
            plate("oak", line, .058, turn=r.slope(s, r.eave, y) @ Matrix(((0, 0, 1, 0), (1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 0, 1))), edge=0, grain=0)
        count = max(1, round(long / .27))
        each = long / count
        for i in range(count):
            x = r.eave - (i + .5) * each * r.c
            p, q = deep / 2 - .001, each / 2 + .004
            finish(raw([(-p, -q, .0025), (p, -q, .0025), (p, q, 0), (-p, q, 0)], [(3, 2, 1, 0)]), "oak", r.slope(s, x, y_mid, RAFTER), edge=0, grain=0)
        rows = math.ceil((long + .02 - LONG) / LAP) + 1
        cover(r.slope(s, r.eave + .02 * r.c, y_mid, SKIN), deep + .02, rows, (long + .02 - LONG) / (rows - 1))
    z = r.under(0) + (SKIN + .02) / r.c - .045
    with placed((r.x0, 0, 0)):
        ridge(y0 - .03, y1 + .03, z)
    for t, y in ((-1, y0 - .020), (1, y1 + .020)):
        for s in (-1, 1):                                        # barge boards with a cusped lower edge
            barge(r, s, y, long, cusps)
        if finials:
            apex = r.under(0) + SKIN / r.c
            lathe("oak_dark", [(0, apex - .30), (.010, apex - .295), (.022, apex - .275), (.014, apex - .25), (.034, apex - .23), (.034, apex + .05), (.044, apex + .065), (.044, apex + .085), (.022, apex + .105)], (r.x0, y + t * .012, 0), sides=12)
            lathe("iron_forged", [(.022, apex + .10), (.030, apex + .13), (.012, apex + .16), (.030, apex + .19), (.008, apex + .24), (0, apex + .29)], (r.x0, y + t * .012, 0), sides=12)


def timber_along_(r, p, q, wide, high, s):
    d = V((0, 1, 0)) if q.y > p.y else V((0, -1, 0))
    out = V((s * r.n, 0, r.c))
    long = (q - p).length
    loft("oak", [[(a, b, z) for a, b in eight(wide, high, c)] for z, c in ((0, .003), (.05, .003), (.08, .012), (long - .08, .012), (long - .05, .003), (long, .003))],
         place=at(p, Matrix((out.cross(d), out, d)).transposed().to_4x4()), edge=0, grain=2)



# ------------------------------------------------------------------------------------------------ the tower

def pier(x, y):
    stack("stone_cut", [(0, 0), (0, .20), (.012, .222), (.012, .24), (.030, .262), (.036, .30)], .32, .32, (x, y, 0), edge=.006)
    stopped("oak", .175, .175, .30, PLATE[0], .024, .55, (x, y, 0))
    for z in (.345, .70, 2.55, PLATE[0] - .10):
        drive.band(.175, .175, .036, (x, y, z))
    for t in (-1, 1):                                            # straps out of the stone
        plate("iron_forged", [(-.018, .27), (.018, .27), (.018, .60), (.026, .72), (0, .80), (-.026, .72), (-.018, .60)], .007, (x, y + t * .0915, 0), X90, edge=.0015)
        nail((x, y + t * .095, .735), towards((0, t, 0)), .018)


def arch(s, y):
    """Half of a great pointed arch from a pier's face up under the tie beam."""
    h, z0, rise, k = TX - .0875, 3.02, PLATE[0] - 3.02 - .065, .45
    top = math.sqrt(1 - (k / (h + k)) ** 2)
    line = [(s * x, y, z0 + rise * math.sqrt(max(0, 1 - ((x + k) / (h + k)) ** 2)) / top) for x in (h * math.cos(pi / 2 * i / 16) for i in range(17))]
    line[0] = (s * (h + .02), y, z0)
    forged(line, (0, 1, 0), .095, .115, surface="oak", edge=.004)
    for i in (3, 9):
        p = V(line[i])
        for t in (-1, 1):
            peg(p + V((0, t * .048, 0)), (0, t, 0), .012)
    # the spandrel is bound by an iron rod
    a, b = V(line[7]), V((line[7][0], y, PLATE[0]))
    rod("iron_forged", a, b, .012, 10, edge=0)


def tower():
    for x in (-TX, TX):
        for y in TY:
            pier(x, y)
        hewn_beam((x, ROOF_Y[0] + .06, sum(PLATE) / 2), (x, ROOF_Y[1] - .04, sum(PLATE) / 2), .14, PLATE[1] - PLATE[0], ((.30, ROOF_Y[1] - ROOF_Y[0] - .40),), .016)
    for y in TY:
        hewn_beam((-TX + .07, y, sum(PLATE) / 2), (TX - .07, y, sum(PLATE) / 2), .115, PLATE[1] - PLATE[0], ((.35, 2 * TX - .49),), .016)
        for s in (-1, 1):                                        # the great pointed arch under the tie beam
            arch(s, y)
            for q in (-.03, .03):
                peg((s * (TX + q), y - .0875, sum(PLATE) / 2 + q * .5), (0, -1, 0))
                peg((s * (TX + q), y + .0875, sum(PLATE) / 2 + q * .5), (0, 1, 0))
        # principals and king post of the gable
        for s in (-1, 1):
            a, b = TOWER.on(s, TX - .02, y, -.07), TOWER.on(s, .04, y, -.07)
            d = (b - a).normalized()
            long = (b - a).length
            loft("oak", [[(p, q, z) for p, q in eight(.10, .13, c)] for z, c in ((0, .004), (.20, .004), (.24, .014), (long - .12, .014), (long - .08, .004), (long, .004))],
                 place=at(a, Matrix((V((0, 1, 0)), d.cross(V((0, 1, 0))), d)).transposed().to_4x4()), edge=0, grain=2)
        stopped("oak", .13, .105, PLATE[0] - .10, TOWER.under(0) - .05, .016, .08, (0, y, 0))
        lathe("oak_dark", [(0, PLATE[0] - .30), (.012, PLATE[0] - .297), (.026, PLATE[0] - .27), (.016, PLATE[0] - .245), (.046, PLATE[0] - .22), (.046, PLATE[0] - .19), (.060, PLATE[0] - .17), (.060, PLATE[0] - .095), (0, PLATE[0] - .095)], (0, y, 0), sides=16)
    for s in (-1, 1):                                            # arches along the sides
        for y, t in ((TY[0], 1), (TY[1], -1)):
            brace((s * TX, y + t * .0875, 3.42), (0, t, 0), PLATE[0], .75, .10, .08, 1.25)
    # ridge piece
    box("oak", (.075, ROOF_Y[1] - ROOF_Y[0] - .08, .14), (0, sum(ROOF_Y) / 2, TOWER.under(0) - .03), edge=.004)
    for s in (-1, 1):                                            # purlins
        p, q = TOWER.on(s, TX * .5, ROOF_Y[0] + .05, -.050), TOWER.on(s, TX * .5, ROOF_Y[1] - .05, -.050)
        timber_along_(TOWER, p, q, .085, .100, s)
    roof(TOWER, ROOF_Y[0], ROOF_Y[1], 8)
    north_gable()


def north_gable():
    """Boards over the back tie beam with three pointed lights."""
    y = TY[1] + .065
    n = 14
    x1 = TX - .10
    for i in range(n):
        a, b = -x1 + 2 * x1 * i / n + .002, -x1 + 2 * x1 * (i + 1) / n - .002
        tops = [(b, under(b) - .06), (a, under(a) - .06)]
        if a < 0 < b:
            tops.insert(1, (0, under(0) - .06))
        low = PLATE[1] - .02
        holes = []
        mid = (a + b) / 2
        if i in (3, 6, 7, 10):
            w = b - a - .05
            high = .48 if i in (6, 7) else .20
            holes = [[(p + mid, low + .14 + q) for p, q in [(-w / 2, 0)] + pointed(w, high, 6) + [(w / 2, 0)]]]
        plate("oak", [(a, low), (b, low)] + tops, .022, (0, y, 0), X90, holes=holes, edge=.002, grain=1)


# ------------------------------------------------------------------------------------------------ the great wheel

def tracery(rim):
    """Six oak spokes, between each two a pointed arch that touches the rim: a rose window of the guild's wheelwrights.
    Drawn in the wheel's own plane (x, y)."""
    def spot(r, a, z=0.0):
        return V((r * math.cos(a), r * math.sin(a), z))
    for i in range(6):
        a = pi / 2 + pi / 6 + i * pi / 3
        forged([spot(.13 + (rim + .004 - .13) * q / 6, a) for q in range(7)], (0, 0, 1), .052, lambda t: .075 - .028 * math.sin(pi * t), surface="oak", edge=.004)
        mid = a + pi / 6
        for side in (-1, 1):
            line = []
            for q in range(11):
                t = q / 10
                r = rim * .50 + (rim + .006 - rim * .50) * math.sin(pi / 2 * t)
                line.append(spot(r, mid + side * (pi / 6) * (1 - t ** 1.7)))
            forged(line, (0, 0, 1), .040, .044, surface="oak", edge=.003)
    lathe("oak_dark", [(.048, -.040), (.160, -.040), (.172, -.028), (.172, .028), (.160, .040), (.048, .040), (.048, -.040)], sides=36, edge=.002)


def great_wheel():
    R = TEETH * MOD / 2
    rim = R - .13
    with moving("great_wheel", (0, WY, WZ), spin="y", ratio=PINION / TEETH):
        with placed(turn=X90):
            gear("bronze", TEETH, MOD, .062, spokes=0, bore=rim, hub=rim + .012)
            tracery(rim)
            for s in (-1, 1):
                tube("brass", (0, 0, s * .030 - .008), (0, 0, s * .030 + .008), rim + .004, rim - .042, 84, .002)
                tube("brass", (0, 0, s * .033 - .005), (0, 0, s * .033 + .005), R - .062, R - .082, 96, .0015)
                tube("brass", (0, 0, s * .026 - .006), (0, 0, s * .026 + .006), .215, .160, 48, .0015)
                lathe("iron_forged", [(.050, s * .020), (.130, s * .020), (.130, s * .040), (.090, s * .058), (.050, s * .058), (.050, s * .020)][::s], sides=32, edge=.001)
                for i in range(12):
                    a = pi / 12 + pi * i / 6
                    nail(((rim - .022) * math.cos(a), (rim - .022) * math.sin(a), s * .039), towards((0, 0, s)), .022)
            tube("bronze", (0, 0, -.064), (0, 0, .064), .052, .040, 28, .001)
    # the arbor stands still in the gable's king post; the heart hangs on a board at its end
    rod("steel", (0, -.77, WZ), (0, TY[0] + .09, WZ), .038, 20, edge=.002)
    box("iron_forged", (.19, .030, .30), (0, TY[0] - .068, WZ), edge=.004)
    for s in (-1, 1):
        for t in (-1, 1):
            nut((s * .062, TY[0] - .086, WZ + t * .11), towards((0, -1, 0)), .022)
    lathe("iron_forged", [(.037, 0), (.075, 0), (.075, .022), (.050, .052), (.037, .052), (.037, 0)], (0, TY[0] - .083, WZ), towards((0, -1, 0)), 24, edge=.001)
    y = m.HEART_Y
    outline = [(-.175, -.27), (.085, -.27)] + [(-.045 + p, q) for p, q in pointed(.26, .15, 7)[::-1]]
    plate("oak_dark", outline, .062, (0, y + .031, WZ), X90, edge=.005, grain=1)
    for p, q in ((-.13, -.21), (.04, -.21), (-.045, .24)):
        nail((p, y, WZ + q), towards((0, -1, 0)), .020)


def great_drive():
    """Pinion on the lay shaft, bevel wheels at both ends of the upright shaft (the lowest one rides on the upper shaft,
    see work.py), and what carries them."""
    rp = PINION * MOD / 2
    with moving("vertical_shaft", (VX, 0, m.HIGH), spin="z", ratio=1.0):
        with placed((0, 0, 0)):
            bevel("bronze", 18, 18, .012, (0, 0, 0), (0, 0, 1), (-1, 0, 0), gap=True, bore=.021)
            bevel("bronze", 18, 18, .012, (0, 0, WZ - m.HIGH), (0, 0, -1), (0, -1, 0), bore=.021)
        rod("steel", (0, 0, .07), (0, 0, WZ - m.HIGH - .07), .021, 16, edge=.002)
        for z in (.30, WZ - m.HIGH - .30):
            lathe("iron_forged", [(.021, z - .025), (.040, z - .025), (.040, z + .025), (.021, z + .025), (.021, z - .025)], sides=16, edge=.001)
    with moving("lay_shaft", (VX, 0, WZ), spin="y", ratio=-1.0):
        bevel("bronze", 18, 18, .012, (0, 0, 0), (0, -1, 0), (0, 0, -1), gap=True, bore=.021)
        rod("steel", (0, -.06, 0), (0, WY - .06, 0), .021, 16, edge=.002)
        with placed((0, WY, 0), X90):
            gear("iron_forged", PINION, MOD, .070, spokes=6, bore=.022, hub=.075, phase=pi / PINION)
        lathe("brass", [(0, 0), (.036, 0), (.030, .020), (0, .028)], (0, WY - .06, 0), towards((0, -1, 0)), 16)
    # bearings: two arms from the front pier for the lay shaft, two for the upright one
    def bearing(p, axis):
        d = V(axis)
        tube("bronze", V(p) - d * .035, V(p) + d * .035, .034, .0215, 20, .001)
        tube("iron_forged", V(p) - d * .028, V(p) + d * .028, .048, .033, 20, .0015)

    for y in (TY[0] - .13, TY[0] + .15):
        bearing((VX, y, WZ), (0, 1, 0))
        forged([(VX + .045, y, WZ), (TX - .05, y, WZ)], (0, 0, 1), .040, .018)
    box("iron_forged", (.030, .36, .050), (TX - .045, TY[0] + .01, WZ), edge=.003)
    for z in (m.HIGH + .42, PLATE[0] - .14):
        bearing((VX, 0, z), (0, 0, 1))
        forged([(VX + .040, -.02, z), (TX - .02, TY[0] + .095, z)], (0, 0, 1), .036, .016)
        nail((TX - .03, TY[0] + .092, z), towards((0, 1, 0)), .016)


# ------------------------------------------------------------------------------------------------ the roofs over the racks

def shed(s, y0, y1):
    """Two posts, their plate and a narrow steep roof over one tool rack."""
    x = s * PX
    r = Roof(x, .20, 2.50, 2.80, .46)
    for y in (y0, y1):
        stack("stone_cut", [(0, 0), (0, .18), (.012, .20), (.030, .24)], .28, .28, (x, y, 0), edge=.006)
        stopped("oak", .165, .165, .24, 2.40, .022, .50, (x, y, 0))
        for z in (.30, .66):
            drive.band(.165, .165, .034, (x, y, z))
        # a cross bar with two knees carries the eaves, a little king post the ridge
        hewn_beam((x - .30, y, 2.45), (x + .30, y, 2.45), .10, .11, ((.05, .50),), .012)
        for q in (-1, 1):
            forged([(x + q * .08, y, 2.10), (x + q * .14, y, 2.25), (x + q * .27, y, 2.395)], (0, 1, 0), .060, .045, surface="oak")
        box("oak", (.085, .085, .30), (x, y, 2.63), edge=.006)
    for t in (-1, 1):
        a, b = y0 if t < 0 else y1, y1 if t < 0 else y0
        brace((x, a + -t * .0825, 1.98), (0, -t, 0), 2.39, .8, .085, .07, .95)
    for q in (-1, 1):
        carved((x + q * .245, y0 - .24, 2.545), (x + q * .245, y1 + .24, 2.545), .085, .09)
    box("oak", (.07, y1 - y0 + .40, .10), (x, (y0 + y1) / 2, r.under(0) - .04), edge=.004)
    roof(r, y0 - .27, y1 + .27, 9, cusps=3)


def lamp_arms():
    """Forged arms on the front piers that the two work lanterns hang from."""
    for s in (-1, 1):
        y, z = TY[0], m.LAMP_TOP
        forged([(s * (TX + .08), y, z), (s * (TX + .30), y, z), (s * m.LAMP_X, y, z)], (0, 1, 0), .030, .016)
        arc = [(s * (TX + .085 + .25 * math.sin(a)), y, z - .34 + .32 * math.cos(a) * 1.0) for a in (pi / 2 * i / 7 for i in range(8))]
        forged([(s * (TX + .085), y, z - .36)] + arc[::-1][::-1][1:], (0, 1, 0), .020, .012)
        nail((s * (TX + .095), y, z - .34), towards((s, 0, 0)), .018)
        drive.band(.175, .175, .036, (s * TX, y, z))


def make():
    tower()
    great_wheel()
    great_drive()
    lamp_arms()
    shed(-1, ROWS[2], ROWS[3])
    shed(1, ROWS[0], ROWS[1])
    slim()
