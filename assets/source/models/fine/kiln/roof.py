"""What stands on the walls: the bell of slate over the vault, the twisted chimney, the smoke jack, the copper gutter for the tar."""
from kiln.const import *

BELL = [(2.52, 3.500), (2.24, 3.640), (1.90, 3.880), (1.56, 4.210), (1.23, 4.660), (.93, 5.200), (.70, 5.780)]
STACK = (5.93, 8.12, .272, .222)            # from, to, radius below, above, in the hollows of the shaft
LOBES, NOSE = 6, .100
SOOT = [((0, YC, 8.3), 1.1, 1.0), ((0, YC, 5.7), .9, .5), ((0, YC, 7.6), .6, .5)]


def smooth_line(points, steps=8):
    out = []
    for i in range(len(points) - 1):
        p = [V(points[max(0, min(len(points) - 1, i + d))]) for d in (-1, 0, 1, 2)]
        for s in range(steps):
            t = s / steps
            q = .5 * (2 * p[1] + (p[2] - p[0]) * t + (2 * p[0] - 5 * p[1] + 4 * p[2] - p[3]) * t * t + (3 * p[1] - p[0] - 3 * p[2] + p[3]) * t ** 3)
            out.append((q.x, q.y))
    return out + [points[-1]]


LINE = smooth_line(BELL)
RUN = [0]
for _p, _q in zip(LINE, LINE[1:]):
    RUN.append(RUN[-1] + math.dist(_p, _q))


def bell(s, out=0.0):
    """Distance from the axis and height, s metres up from the eave, `out` above the boards."""
    s = max(-.05, min(RUN[-1], s))
    i = max(0, min(len(RUN) - 2, next((i for i in range(len(RUN) - 1) if RUN[i + 1] >= s), len(RUN) - 2)))
    t = (s - RUN[i]) / (RUN[i + 1] - RUN[i])
    p, q = V(LINE[i]), V(LINE[i + 1])
    d = (q - p).normalized()
    r = p + (q - p) * t + V((-d.y, d.x)) * -out
    return r.x, r.y


def slates():
    gauge, long, thick, wide = .112, .172, .0085, .172
    rows = int((RUN[-1] - .02) / gauge)
    for k in range(12):
        a = SIDES[k]
        x_ = V((-math.sin(a), math.cos(a), 0))
        for row in range(rows):
            s0 = -.035 + row * gauge
            s1 = min(s0 + long, RUN[-1])
            low, high = bell(s0, .030), bell(s1, .013)
            hw0, hw1 = low[0] * T15, high[0] * T15
            n = max(1, round(2 * hw0 / wide))
            each = 2 * hw0 / n
            shaped = row % 9 in (4, 5, 6)               # bands of pointed slates
            for i in range(-1, n + 1):
                x0 = -hw0 + (i + (.5 if row % 2 else 0)) * each + .0015 + dice().uniform(-.001, .001)
                x1 = x0 + each - .003
                x0, x1 = max(x0, -hw0), min(x1, hw0)
                if x1 - x0 < .025:
                    continue
                lift = dice().uniform(-.002, .003)
                y0 = dice().uniform(-.004, .004)
                f = hw1 / hw0
                mid = (x0 + x1) / 2
                c = (x1 - x0) * .5 if shaped else .0
                outline = [(x0, .030 if shaped else 0), (mid - c * .55, .010 if shaped else 0), (mid + c * .55, .010 if shaped else 0), (x1, .030 if shaped else 0), (x1 * f, 1), (x0 * f, 1)] if shaped else \
                          [(x0, 0), (x1, 0), (x1 * f, 1), (x0 * f, 1)]
                if shaped:
                    outline[1], outline[2] = (mid - c * .42, -.004), (mid + c * .42, -.004)
                def spot(x, y, up):
                    sy = y if y < 1 else long
                    q0, q1 = V(low), V(high)
                    p = q0 + (q1 - q0) * ((sy + y0 * (y < 1)) / long)
                    d = (q1 - q0).normalized()
                    n_ = V((d.y, -d.x))
                    p = p + n_ * (up + lift)
                    return polar(p.x, a, p.y) + x_ * x
                m = len(outline)
                bite = .003
                upper = [spot(x + (bite if x < mid else -bite), y + (bite if y < .5 else 0), thick) for x, y in outline]
                lower = [spot(x, y, 0) for x, y in outline]
                uv = [(x, y if y < 1 else long) for x, y in outline]
                sides_ = [(q, (q + 1) % m, (q + 1) % m + m, q + m) for q in range(m - 3)]
                piece("slate", lower + upper, [tuple(range(m, 2 * m))] + sides_, uv + uv)
    # boards below, seen from under the eave
    under = [bell(RUN[-1] * .20 * i / 5, .008) for i in range(6)]
    twelve("oak_dark", [(r, z) for r, z in under] + [(r - .02, z - .03) for r, z in under[::-1]] + [under[0]], edge=0)


def hips():
    """Lead rolls over the twelve edges, held by straps."""
    for a in CORNERS:
        line = []
        for i in range(15):
            r, z = bell(-.030 + (RUN[-1] - .02) * i / 14, .040)
            line.append(polar(r / C15, a, z))
        sweep("iron_cast", line, [(-.046, -.012), (-.013, .022), (.013, .022), (.046, -.012)] , edge=0)


def eave():
    """Rafter feet with a carved end, and the board on them."""
    for k in range(12):
        with placed(turn=side(SIDES[k])):
            for x in (-.48, -.16, .16, .48):
                foot = [(2.04, WALL_TOP + .092), (2.10, WALL_TOP + .092), (2.36, WALL_TOP + .010), (2.40, WALL_TOP + .010), (2.43, WALL_TOP + .030), (2.44, WALL_TOP + .056), (2.47, WALL_TOP + .062), (2.475, 3.505), (2.24, 3.625), (2.04, 3.77)]
                plate("oak", foot, .058, (x, 0, 0), turned(0, 0, -pi / 2) @ X90, edge=0, grain=0)
    twelve("oak", [(2.468, 3.462), (2.500, 3.470), (2.500, 3.505), (2.468, 3.518)], edge=0)


def gutter():
    """Half a pipe of copper on forged hooks: tar that sweats out of the vault runs down behind the slates into it."""
    r, w = .050, .0045
    m, z = 2.555, 3.455
    line = [(m + r * math.cos(t), z + r * math.sin(t)) for t in (pi + pi * i / 5 for i in range(6))]
    line += [(m + r + .008, z + .004), (m + r - w, z + .004)] + [(m + (r - w) * math.cos(t), z + (r - w) * math.sin(t)) for t in (2 * pi - pi * i / 5 for i in range(1, 6))]
    twelve("copper_old", line + [line[0]], edge=0)
    for k in range(12):
        with placed(turn=side(SIDES[k])):
            for x in (-.42, .0, .42):
                arc = [(-2.462, z + .030), (-2.485, z + .020)] + [(-m - (r + .004) * math.cos(t), z + (r + .004) * math.sin(t)) for t in (pi + pi * i / 5 for i in range(6))]
                forged([(x, y, h) for y, h in arc], (1, 0, 0), .018, .005, edge=0)
        # a sleeve over the mitre at every corner
        with placed(turn=side(CORNERS[k], m / C15, z)):
            ring = [((r + .006) * math.cos(t), (r + .006) * math.sin(t)) for t in (pi + pi * i / 8 for i in range(9))] + [((r - .002) * math.cos(t), (r - .002) * math.sin(t)) for t in (2 * pi - pi * i / 8 for i in range(9))]
            plate("copper_old", [(-y, h) for y, h in ring], .034, turn=ps.SIDE @ turned(0, 0, 0), edge=0)


def chimney():
    """Moulded bricks: six rolls and six hollows in a course, that climb round the shaft."""
    z0, z1, r0, r1 = STACK
    course = .0745
    rows = round((z1 - z0) / course)
    course = (z1 - z0) / rows
    w = 2 * pi / LOBES

    def spot(x, z, less=0.0):
        """x in rolls round the shaft, at height z, `less` under the face. The rolls climb evenly, 240 degrees in all."""
        t = (z - z0) / (z1 - z0)
        r = r0 + (r1 - r0) * t + NOSE * (1 - .20 * t) * (.5 + .5 * math.cos(2 * pi * x)) ** .8
        return polar(r - less, math.radians(240) * t + w * x, z)
    for row in range(rows):
        a = z0 + row * course
        for i in range(LOBES * 2):          # one brick on each roll, one in each hollow, rubbed to the line of the twist
            off, span = dice().uniform(-.0015, .002), [i / 2 + (q / 5 - .5) / 2 for q in range(6)]
            span[0], span[-1] = span[0] + .007, span[-1] - .007
            layers = [[spot(x, z, bite - off) for x in span] for z, bite in ((a + .0025, .006), (a + .007, 0), (a + course - .007, 0), (a + course - .0025, .006))]
            faces = [(j * 6 + q, j * 6 + q + 1, (j + 1) * 6 + q + 1, (j + 1) * 6 + q) for j in range(3) for q in range(5)]
            piece("brick_fire", [p for ring in layers for p in ring], faces, [(q * .034, z) for z in (0, .005, course - .005, course) for q in range(6)])
    rings("lime", [[spot(x / 8, z0 + (z1 - z0) * j / 36, .012) for x in range(8 * LOBES)] for j in range(37)])
    # foot: three courses of stone from twelve sides to the round
    twelve("stone_cut", [(.52, 5.735), (.745, 5.735), (.755, 5.750), (.755, 5.790), (.730, 5.812), (.640, 5.830), (.52, 5.830)], edge=.004)
    for i in range(6):
        s, e = pi / 3 * i + .006, pi / 3 * (i + 1) - .006
        lathe("stone_cut", [(.28, 5.832), (.560, 5.832), (.570, 5.845), (.560, 5.865), (.505, 5.880), (.470, 5.905), (.440, 5.928), (.28, 5.928), (.28, 5.832)], C, sides=8, start=s, end=e)
    # head: a ring of stone that throws the rain off
    for i in range(6):
        s, e = pi / 3 * i + .008, pi / 3 * (i + 1) - .008
        lathe("stone_cut", [(.20, z1), (.345, z1), (.355, z1 + .010), (.375, z1 + .024), (.402, z1 + .034), (.408, z1 + .044), (.402, z1 + .072), (.375, z1 + .086), (.20, z1 + .092), (.20, z1)], C, sides=8, start=s, end=e)
    # two forged hoops with a wedge
    for z in (6.62, 7.42):
        r = r0 + (r1 - r0) * (z - z0) / (z1 - z0) + NOSE * (1 - .20 * (z - z0) / (z1 - z0)) + .002
        lathe("iron_forged", [(r - .002, z - .020), (r + .006, z - .020), (r + .006, z + .020), (r - .002, z + .020), (r - .002, z - .020)], C, sides=48, edge=0)


def jack():
    """The smoke jack: a fan of twelve vanes on an upright spindle, turned by the draught, in a small lantern of forged lancets."""
    low, high = STACK[1] + .090, 8.60
    r = .300
    for i in range(12):
        a = 2 * pi * i / 12
        wide = 2 * r * math.sin(pi / 12)
        with placed(turn=side(a, r * C15)):
            line = [(x, 0, z) for x, z in [(-wide / 2, low - .01)] + pointed(wide, high - .12, 5) + [(wide / 2, low - .01)]]
            forged(line[:len(line) // 2 + 1], (0, 1, 0), .016, .011, edge=0)
            forged(line[len(line) // 2:], (0, 1, 0), .016, .011, edge=0)
    tube("iron_forged", (0, YC, high - .022), (0, YC, high + .006), r + .014, r - .012, 36)
    tube("iron_forged", (0, YC, low), (0, YC, low + .022), r + .016, r - .012, 36)
    # its roof: twelve sides of copper, drawn up to a point
    lathe("copper_old", [(.20, high + .004), (.362, high - .012), (.369, high - .004), (.362, high + .004), (.280, high + .036), (.200, high + .092), (.115, high + .165), (.055, high + .235), (.030, high + .275), (.0, high + .280)], C, sides=12, edge=.002, rounds=1)
    lathe("iron_forged", [(0, high + .262), (.026, high + .266), (.034, high + .280), (.020, high + .294), (.011, high + .305), (.010, high + .325), (.019, high + .338), (.010, high + .352), (.005, high + .375), (0, high + .392)], C, sides=16)
    with moving("smoke_jack", (0, YC, low + .15), spin="z", ratio=.5):
        rod("iron_forged", (0, 0, -.13), (0, 0, .33), .009, 10)
        lathe("iron_forged", [(0, -.030), (.034, -.030), (.038, -.022), (.038, .022), (.034, .030), (0, .030)], sides=20)
        tube("iron_forged", (0, 0, -.006), (0, 0, .006), .268, .259, 36, edge=0)
        for i in range(12):
            with placed(turn=turned(0, 0, 2 * pi * i / 12) @ turned(math.radians(38))):
                plate("bronze", [(.032, -.012), (.10, -.030), (.255, -.050), (.262, .0), (.255, .050), (.10, .030), (.032, .012)], .003, edge=0)
    for z in (low + .012, high - .008):
        for a in (0, pi / 2):
            d = V((math.cos(a), math.sin(a), 0))
            forged([V((0, YC, z)) - d * (r - .002), V((0, YC, z)) + d * (r - .002)], (0, 0, 1), .008, .022)
        tube("bronze", (0, YC, z - .014), (0, YC, z + .014), .020, .0092, 16)
    mark("smoke_1", (0, YC, high - .10))


def lucarne(a):
    """A slim gabled opening in the slates, with louvres of iron: here the vault breathes in."""
    s, wide, spring = .98, .27, .30
    r, z = bell(s, 0)
    with placed(turn=side(a, r + .035, z)):
        for m in (-1, 1):           # posts and cheeks
            box("oak", (.042, .050, spring + .02), (m * (wide / 2 + .021), .025, spring / 2 - .01), edge=.003, rounds=1)
            back = [(0, -.03), (0, spring), (.30, spring), (.02, -.03)]
            only(plate("oak_dark", [(y, h) for y, h in back][::1], .018, (m * (wide / 2 + .030), 0, 0), drive.YZ, edge=0), lambda n, _: n.z * m > .5)
        pointed_frame("oak", wide, 0, .042, .046, (0, .024, spring), X90, steps=5, edge=.003, rounds=1)
        box("oak", (wide + .14, .080, .034), (0, .012, -.026), edge=.004, rounds=1)
        for i in range(6):
            h = .040 + .078 * i
            w = wide if h < spring else 2 * (math.sqrt(max(0, wide ** 2 - (h - spring) ** 2)) - wide / 2)
            if w > .05:
                box("iron_forged", (w, .004, .070), (0, .045, h), turned(.75), edge=0)
        # its little steep roof of slates
        tip_ = spring + wide * .866 + .075
        low, half = spring - .075, wide / 2 + .085
        long = math.hypot(half, tip_ - low)
        for m in (-1, 1):
            lean = math.atan2(tip_ - low, half)
            for row in range(5):
                for i in range(4):
                    d0 = row * long / 5
                    y0 = -.050 + (i - (.5 if row % 2 else 0)) * .125
                    y1 = y0 + .122
                    y0 = max(y0, -.050)
                    d1 = min(long, d0 + long / 5 * 1.45)
                    limit = .38 + d1 * math.sin(lean) * .55
                    if y0 > limit:
                        continue
                    up_ = .016 - .010
                    def q(y, d, n):
                        return (m * (half - d * math.cos(lean) + n * math.sin(lean)), y, low + d * math.sin(lean) + n * math.cos(lean))
                    pts = [q(y0, d0, .012), q(y1, d0, .012), q(y1, d1, .002), q(y0, d1, .002)] + [q(y0, d0, .020), q(y1, d0, .020), q(y1, d1, .010), q(y0, d1, .010)]
                    f = [(4, 5, 6, 7), (0, 1, 5, 4), (3, 0, 4, 7)]
                    piece("slate", pts, [t[::-m] for t in f], [(y0, d0), (y1, d0), (y1, d1), (y0, d1)] * 2)
        sweep("iron_cast", [(0, -.062, tip_ + .004), (0, .62, tip_ + .004)], [(-.034, -.022), (0, .020), (.034, -.022)], edge=0)
        lathe("iron_forged", [(.007, -.04), (.007, .030), (.017, .040), (.017, .050), (.008, .062), (.006, .10), (.012, .112), (.004, .15), (0, .19)], (0, -.050, tip_ + .01), sides=8)


def make():
    for k in range(6):
        lucarne(pi / 3 * k + pi / 6)
    slates()
    hips()
    eave()
    gutter()
    chimney()
    jack()
    thrift()
