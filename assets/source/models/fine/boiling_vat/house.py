"""The brewhouse: an open nave of great pointed arches that carry the line shaft, slate hoods over the three vats,
the brick stack that draws the three fires, the pipes."""
import kit
from workshops.shared import *
from parts.shared import many, timber
from boiling_vat.const import *
from boiling_vat.slim import slim

SOOT = [((CHIM[0], CHIM[1], 9.9), 1.0, 1.0), *[((0, y, 4.1), 1.3, .35) for y in VATS]]
PX, PZ = -2.5, 2.5                      # the pipe ports
RISE = TOP - EAVE
RR = (POST_X ** 2 + RISE ** 2) / (2 * POST_X)      # radius of the two arcs of an arch
CX = RR - POST_X                                   # their middles lie beyond the other side
SLOPE_END = math.pi - math.acos(-CX / RR)          # angle of the tip, counted down from level


def rib(s, t, out=0.0):
    """A point of the arch on side s (-1 west), t from the springing (0) to the tip (1), `out` outside its middle line."""
    q = math.pi - SLOPE_END * t
    return -s * (CX + (RR + out) * math.cos(q)), EAVE + (RR + out) * math.sin(q)


def rib_x(z):
    return CX - math.sqrt(RR * RR - (z - EAVE) ** 2)


def pier(x, y, top=EAVE):
    """Moulded stone pedestal, oak post with cut corners, iron-shod capital from which the arch springs."""
    stack("stone_cut", [(0, 0), (0, .14), (.04, .20), (.05, .72), (.02, .80), (.02, .88), (.07, .96)], .46, .46, (x, y, 0), edge=.008)
    stopped("oak_dark", .22, .22, .94, top - .14, off=.035, stop=.18, place=(x, y, 0))
    for z, w in ((1.05, .25), (top - .40, .25)):
        box("iron_forged", (w, w, .05), (x, y, z), edge=.006)
        for d in (-1, 1):
            bolt((x + d * w / 2, y, z), towards((d, 0, 0)), .022)
            bolt((x, y + d * w / 2, z), towards((0, d, 0)), .022)
    stack("oak", [(.07, 0), (.05, .05), (.01, .11), (0, .13), (0, .19)], .36, .36, (x, y, top - .15), edge=.008)


def arch(y):
    for s in (-1, 1):
        path = [(x, y, z) for x, z in (rib(s, i / 22) for i in range(23))]
        sweep("oak_dark", path, eight(.34, .24, .045))
        for out, w in ((-.145, .03), (.145, .03)):      # forged straps lie along both edges of the curve
            sweep("iron_forged", [(x, y, z) for x, z in (rib(s, i / 22, out * 1.28) for i in range(23))], rect(w, .10), edge=.002)
        for t in (.08, .26, .44, .62, .80, .93):
            x, z = rib(s, t)
            x0, z0 = rib(s, t - .02)
            turn = towards((x - x0, 0, z - z0))
            box("iron_forged", (.40, .29, .06), (x, y, z), turn, edge=.006)
            for d in (-1, 1):
                rivet((x, y + d * .147, z), towards((0, d, 0)), .024, "bronze")
    box("iron_forged", (.10, .26, .42), (0, y, TOP - .02), edge=.01)
    for d in (-1, 1):
        bolt((0, y + d * .13, TOP + .08), towards((0, d, 0)), .035, "bronze")
        bolt((0, y + d * .13, TOP - .14), towards((0, d, 0)), .035, "bronze")


def tracery(y):
    """What stiffens the crown of an arch: collar, king post and two small pointed lights of oak and iron."""
    half = -rib_x(7.30)
    timber("oak_dark", (-half, y, 7.30), (half, y, 7.30), .14, .17, chamfer=.022)
    timber("oak_dark", (0, y, 7.38), (0, y, TOP - .12), .12, .12, chamfer=.018)
    for s in (-1, 1):
        with placed((s * .60, y, 7.38)):
            line = pointed(.98, .18, 8)
            forged([(-.49, 0, 0)] + [(x, 0, z) for x, z in line[:9]], (0, 1, 0), .07, .035, "oak")
            forged([(x, 0, z) for x, z in line[8:]] + [(.49, 0, 0)], (0, 1, 0), .07, .035, "oak")


def trestle(y):
    """A middle frame stays low: tie on tall posts, and two bent struts that lift the collar under the line shaft."""
    half = -rib_x(7.30)
    timber("oak_dark", (-half - .16, y, 7.30), (half + .16, y, 7.30), .17, .22, chamfer=.022)
    for s in (-1, 1):
        path = [(s * (3.78 - (3.78 - half) * math.sin(t)), y, 7.24 - 1.66 * math.cos(t)) for t in (math.pi / 2 * i / 10 for i in range(11))]
        sweep("oak_dark", path, eight(.24, .18, .035))
        for t in (2, 8):
            box("iron_forged", (.06, .21, .27), path[t], towards((path[t + 1][0] - path[t - 1][0], 0, path[t + 1][2] - path[t - 1][2])) @ turned(0, math.pi / 2, 0), edge=.006)
        rod("iron_forged", (s * half, y, 5.55), (s * half, y, 7.25), .028, sides=8)


def east_wall():
    """A breast-high brick wall closes the back, between the pedestals."""
    for a, b in zip(POSTS_Y, POSTS_Y[1:]):
        long, mid = b - a - .50, (a + b) / 2
        with placed((POST_X, mid, 0), turned(0, 0, pi / 2)):
            flat_wall("brick_fire", long, .80, .22, .10, .27, edge=.005)
            n = max(1, round(long / .7))
            for i in range(n):
                stack("stone_cut", [(.02, 0), (0, .03), (0, .08), (.06, .14)], long / n - .008, .34, (-long / 2 + (i + .5) * long / n, 0, .80), edge=.008)


def flags():
    """The brewing floor: flag stones under the three fires."""
    r = random.Random(5)
    y = -6.5
    while y < 3.6:
        d = r.uniform(.55, .8)
        x = -1.85 + r.uniform(0, .1)
        while x < 1.8:
            w = min(r.uniform(.5, .95), 1.85 - x)
            box("stone_cut", (w - .015, d - .015, .05), (x + w / 2, y + d / 2, .02 + r.uniform(0, .006)), edge=.008)
            x += w
        y += d


def frame_():
    ends = (POSTS_Y[0], POSTS_Y[-1])
    for x in (-POST_X, POST_X):
        s = 1 if x > 0 else -1
        for y in POSTS_Y:
            pier(x, y, EAVE if y in ends else 5.55)
        timber("oak_dark", (x, POSTS_Y[0], EAVE - .26), (x, POSTS_Y[-1], EAVE - .26), .17, .18, chamfer=.028)
        for a, b in zip(POSTS_Y, POSTS_Y[1:]):      # an arcade of pointed braces under the plate
            brace((x, a + .11, 2.25), (0, 1, 0), EAVE - .35, min(1.5, (b - a) / 2 - .11), .11, .08, R=1.75)
            brace((x, b - .11, 2.25), (0, -1, 0), EAVE - .35, min(1.5, (b - a) / 2 - .11), .11, .08, R=1.75)
    for y in ends:
        arch(y)
        tracery(y)
    for y in POSTS_Y[1:-1]:
        trestle(y)
    for y in POSTS_Y[:-1]:                  # ties that carry the hood beams
        half = POST_X + .1 if y not in ends else -rib_x(5.50)
        timber("oak_dark", (-half, y, 5.50), (half, y, 5.50), .16, .18, chamfer=.026)
    for s in (-1, 1):                       # the beams from which the hoods hang
        timber("oak_dark", (s * .92, POSTS_Y[0], 5.67), (s * .92, POSTS_Y[3], 5.67), .14, .16, chamfer=.022)
    for y in (POSTS_Y[0], POSTS_Y[-1]):
        finial((0, y, TOP + .30))
    for y in (*VATS, 0.0):                  # bearings of the upright shafts
        box("oak", (1.98, .16, .10), (0, y - .13, 5.62), edge=.01)
        box("iron_cast", (.20, .24, .07), (0, y, 5.69), edge=.006)
        tube("bronze", (0, y, 5.64), (0, y, 5.76), .085, .052, sides=16)
        for s in (-1, 1):
            bolt((s * .075, y - .09, 5.725), None, .022)
    for y in (POSTS_Y[1], POSTS_Y[2]):          # bearings under the ridge
        for s in (-1, 1):
            forged([(s * .09, y, 7.27), (s * .075, y, ZR - .02)], (0, 1, 0), .06, .018)
        box("iron_cast", (.20, .10, .06), (0, y, ZR - .085), edge=.006)
        tube("bronze", (0, y - .06, ZR), (0, y + .06, ZR), .075, .046, sides=16)
        tube("iron_forged", (0, y - .025, ZR), (0, y + .025, ZR), .092, .074, sides=16)


def wheel_bearing():
    """The long end of the line shaft rests in the south gable and carries the great vapour wheel before it."""
    y = POSTS_Y[0]
    for s in (-1, 1):
        forged([(s * .09, y, 7.24), (s * .075, y, ZR - .02)], (0, 1, 0), .06, .018)
    box("iron_cast", (.20, .14, .06), (0, y, ZR - .085), edge=.006)
    tube("bronze", (0, y - .08, ZR), (0, y + .08, ZR), .085, .046, sides=16)


def finial(p):
    lathe("iron_forged", [(0, 0), (.05, 0), (.03, .10), (.018, .16), (.018, .34), (.07, .40), (.018, .46), (.012, .62), (0, .70)], p, sides=12)


def verge(y):
    """A narrow coping of slates on the two end arches: the roof that the weather needs, and no more."""
    r = random.Random(int(y * 10) + 100)
    for s in (-1, 1):
        sweep("oak", [(x, y, z) for x, z in (rib(s, i / 24, .23) for i in range(25))], rect(.06, .58), edge=.004)
        rows = 30
        places = {0: [], 1: []}
        for i in range(rows):
            x, z = rib(s, (i + .55) / rows, .285)
            x1, z1 = rib(s, (i + 1.4) / rows, .272)
            up = V((x1 - x, 0, z1 - z)).normalized()
            across = V((0, 1, 0))
            out = up.cross(across).normalized()
            if out.z < 0 and s < 0 or out.x * s < 0:
                out = -out
            across = up.cross(out)
            turn = Matrix((across, up, out)).transposed().to_4x4()
            for k in range(3):
                dy = -.20 + .20 * k + (.05 if i % 2 else -.05)
                places[i % 2].append(Matrix.Translation((x, y + dy, z)) @ turn @ turned(.09, 0, r.uniform(-.03, .03)))
        for spots in places.values():
            many(lambda: plate("slate", [(-.095, -.11), (-.05, -.16), (.05, -.16), (.095, -.11), (.095, .16), (-.095, .16)], .016, edge=0), spots)
        for d in (-.31, .31):                   # lead rolls along both edges
            sweep("iron_cast", [(x, y + d, z) for x, z in (rib(s, i / 24, .29) for i in range(25))], .028, round_=0)
    sweep("iron_cast", [(0, y - .32, TOP + .30), (0, y + .32, TOP + .30)], .06, round_=0)


# ---------------------------------------------------------------------------------------------- hoods

HOOD = [(1.25, 3.98), (1.19, 4.14), (1.04, 4.40), (.82, 4.68), (.58, 4.92), (.40, 5.12), (.30, 5.34), (.26, 5.48)]


def hood(y):
    """Octagonal hood of slate on oak boards, its sides bent like a pointed arch, ribbed with copper."""
    o = HOOD
    inner = [(r - .045, z - .012) for r, z in o]
    lathe("oak_dark", [*o, *inner[::-1], o[0]], (0, y, 0), sides=8, sharp=30)
    half = math.pi / 8
    for k in range(8):
        a = (k + .5) * math.pi / 4
        n = V((math.cos(a), math.sin(a), 0))
        across = V((-n.y, n.x, 0))
        for i in range(len(o) - 1):
            (r0, z0), (r1, z1) = o[i], o[i + 1]
            for j in range(2):
                f0, f1 = j / 2, (j + 1.25) / 2
                q0, q1 = r0 + (r1 - r0) * f0, r0 + (r1 - r0) * min(1.2, f1)
                h0, h1 = z0 + (z1 - z0) * f0, z0 + (z1 - z0) * min(1.2, f1)
                p0 = V((0, y, h0)) + n * q0 * math.cos(half)
                p1 = V((0, y, h1)) + n * q1 * math.cos(half)
                w0, w1 = q0 * math.sin(half), q1 * math.sin(half)
                cols = max(1, round(2 * w0 / .17))
                for c in range(-1, cols + 1):
                    off = .5 if j else 0
                    u0, u1 = max(0, (c + off) / cols) , min(1, (c + 1 + off) / cols)
                    if u1 - u0 < .2 / cols:
                        continue
                    lift0, lift1 = n * .022, n * .008
                    pts = [p0 + across * w0 * (2 * u0 - 1 + .02) + lift0, p0 + across * w0 * (2 * u1 - 1 - .02) + lift0,
                           p1 + across * w1 * (2 * u1 - 1 - .02) + lift1, p1 + across * w1 * (2 * u0 - 1 + .02) + lift1]
                    slate = pts + [p - n * .016 for p in pts]
                    finish(raw(slate, [(0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)]), "slate", None, 0)
    for k in range(8):
        a = k * math.pi / 4
        c, s = math.cos(a), math.sin(a)
        sweep("copper", [(c * (r + .024), y + s * (r + .024), z) for r, z in o], .032, round_=0)
        rivet((c * 1.29, y + s * 1.29, 3.98), towards((c, s, 0)), .03, "brass")
    lathe("copper", [(1.19, 3.90), (1.29, 3.90), (1.31, 3.93), (1.31, 4.02), (1.27, 4.05), (1.19, 4.05), (1.19, 3.90)], (0, y, 0), sides=8, sharp=30)
    lathe("copper", [(.24, 5.46), (.34, 5.46), (.36, 5.50), (.30, 5.54), (.20, 5.55), (.17, 5.62), (.10, 5.62)], (0, y, 0), sides=16)
    for sx in (-1, 1):
        for sy in (-1, 1):
            p = (sx * .92, y + sy * .92, 4.02)
            box("iron_forged", (.09, .09, .09), (p[0], p[1], 3.99), turned(0, 0, math.pi / 4), edge=.012)
            tube("iron_forged", (p[0], p[1] - .02, p[2] + .045), (p[0], p[1] + .02, p[2] + .045), .045, .028, sides=10)
            links(p[0], p[1], 4.08, 5.59)


# ---------------------------------------------------------------------------------------------- stack and flues

def flues():
    """A brick duct from each fire ring east, one along the floor to the foot of the stack."""
    def duct(a, b):
        a, b = V(a), V(b)
        d = b - a
        long, mid = d.length, (a + b) / 2
        turn = turned(0, 0, math.atan2(d.y, d.x))
        with placed(mid, turn):
            for s in (-1, 1):
                flat_wall("brick_fire", long, .30, .09, .10, .24, (0, s * .15, 0))
            n = max(1, round(long / .55))
            for i in range(n):
                box("stone_cut", (long / n - .012, .46, .09), (-long / 2 + (i + .5) * long / n, 0, .345), edge=.014)
    x = 2.72
    for y in VATS:
        duct((1.52, y, 0), (x - .22, y, 0))
        box("iron_forged", (.34, .34, .03), (x, y, .405), edge=.006)
    duct((x, VATS[0] - .24, 0), (x, CHIM[1] - .86, 0))


def stack_():
    x, y = CHIM
    stack("stone_cut", [(0, 0), (0, .18), (.05, .24), (.05, .86), (.0, .94), (.0, 1.02), (.09, 1.12)], 1.74, 1.74, (x, y, 0), edge=.012)
    with placed((x - .83, y, .24)):         # the soot door, to the west
        with placed(turn=turned(0, 0, -math.pi / 2)):
            pointed_stones("brick_fire", .34, .22, .09, .07, (0, 0, 0), stones=5)
            plate("iron_forged", [(-.16, 0), (.16, 0)] + pointed(.32, .22, 8)[::-1], .025, (0, -.01, 0), X90, edge=.005)
            for h in (.08, .22):
                box("iron_cast", (.34, .02, .035), (0, -.028, h), edge=.004)

    def radius(z):
        return .88 - .34 * (z - 1.1) / 8.0
    z = 1.10
    course = 8.10 / 45
    for i in range(45):
        r = radius(z + course / 2)
        round_wall("brick_fire", lambda f, r=r, z=z: (r, z + course * f), 1, 10, (x, y, 0), deep=.14, bow=2, edge=.006,
                   start=(i % 2) * math.pi / 10, end=(i % 2) * math.pi / 10 + 2 * math.pi)
        z += course
    for z in (3.3, 5.6, 7.9):
        r = radius(z)
        lathe("stone_cut", [(r - .05, z - .10), (r + .03, z - .10), (r + .09, z - .02), (r + .09, z + .05), (r - .05, z + .11)], (x, y, 0), sides=16, sharp=30)
        lathe("iron_forged", [(r - .01, z - .20), (r + .022, z - .20), (r + .022, z - .13), (r - .01, z - .13)], (x, y, 0), sides=16)
    lathe("stone_cut", [(.44, 9.18), (.60, 9.18), (.66, 9.26), (.80, 9.38), (.83, 9.40), (.83, 9.52), (.44, 9.56), (.44, 9.18)], (x, y, 0), sides=8, sharp=30)
    for k in range(8):                      # the smoke lantern: eight forged posts with pointed arches between
        a = k * math.pi / 4
        p = V((x + .62 * math.cos(a), y + .62 * math.sin(a), 9.54))
        box("iron_forged", (.055, .055, .56), p + V((0, 0, .26)), turned(0, 0, a), edge=.008)
        with placed((x, y, 9.64), turned(0, 0, a + math.pi / 8 + math.pi / 2)):
            wide = 1.24 * math.sin(math.pi / 8)
            line = [(q, -.62 * math.cos(math.pi / 8), h) for q, h in pointed(wide, 0, 6)]
            forged(line[:7], (0, 1, 0), .035, .024)
            forged(line[6:], (0, 1, 0), .035, .024)
    lathe("copper", [(.58, 10.06), (.78, 10.06), (.78, 10.12), (.68, 10.14), (.58, 10.06)], (x, y, 0), sides=8, sharp=30)
    cap = [(.84, 10.10), (.62, 10.22), (.38, 10.44), (.18, 10.68), (.05, 10.86)]
    lathe("slate", cap + [(0, 10.86)], (x, y, 0), sides=8, sharp=20)
    for k in range(8):
        a = k * math.pi / 4
        sweep("copper", [(x + (r + .008) * math.cos(a), y + (r + .008) * math.sin(a), z + .006) for r, z in cap], .022, round_=0)
    lathe("copper", [(0, 10.82), (.07, 10.86), (.03, 10.90), (.02, 10.96), (.045, 10.99), (.012, 11.02), (0, 11.04)], (x, y, 0), sides=12)
    mark("smoke_1", (x, y, 9.95))


def pipes():
    """In at the south port, down beside the belt, along the floor under the shaft, up again at the north port: the
    vats stay free. A riser with a cock feeds each vat from the side."""
    X, LOW, r = -3.35, .30, .08

    def flange(p, axis):
        d = V(axis)
        rod("iron_forged", V(p) - d * .025, V(p) + d * .025, .11, sides=12)

    def knee(p):
        lathe("copper", [(0, -.10), (.07, -.075), (.095, 0), (.07, .075), (0, .10)], p, sides=12)
    for y0, y1 in ((-8.0, -7.84), (7.84, 8.0)):
        rod("copper", (PX, y0, PZ), (PX, y1, PZ), r, sides=12)
        y = y1 if y0 < 0 else y0
        rod("copper", (PX, y, PZ), (X, y, PZ), r, sides=12)
        rod("copper", (X, y, PZ), (X, y, LOW), r, sides=12)
        for p in ((PX, y, PZ), (X, y, PZ), (X, y, LOW)):
            knee(p)
        flange((PX, y0 + (.02 if y0 < 0 else .14), PZ), (0, 1, 0))
        flange((X, y, 1.4), (0, 0, 1))
    rod("copper", (X, -7.84, LOW), (X, 7.84, LOW), r, sides=12)
    for y in (-6.3, -3.9, -2.6, -.7, .6, 2.6, 4.3, 6.2):
        flange((X, y, LOW), (0, 1, 0))
    for y in (-5.6, -3.3, -.9, 1.0, 3.3, 5.6):
        box("stone_cut", (.30, .20, .19), (X, y, .095), edge=.008)
    for y in VATS:
        x = -2.15
        rod("copper", (X, y, LOW), (x, y, LOW), .065, sides=10)
        rod("copper", (x, y, LOW), (x, y, 1.30), .065, sides=10)
        rod("copper", (x, y, 1.30), (-1.36, y, 1.30), .065, sides=10)
        for p in ((X, y, LOW), (x, y, LOW), (x, y, 1.30)):
            knee(p)
        tube("bronze", (-1.44, y, 1.30), (-1.37, y, 1.30), .11, .064, sides=12)
        lathe("bronze", [(0, -.11), (.08, -.09), (.095, 0), (.08, .09), (0, .11)], (x, y, .85), sides=12)
        rod("steel", (x, y, .85), (x - .28, y, .85), .018, sides=6)
        wheel = [(x - .26, y + .16 * math.cos(a), .85 + .16 * math.sin(a)) for a in (2 * pi * i / 16 for i in range(16))]
        sweep("brass", wheel, .018, closed=True, round_=0)
        for k in range(4):
            rod("brass", (x - .26, y, .85), wheel[4 * k], .011, sides=6)


def links(x, y, z0, z1):
    """A hanging chain of long links, few-sided."""
    n = round((z1 - z0) / .15)
    step = (z1 - z0) / n
    for i in range(n):
        oval = [(a, 0, b) for a, b in ((.03, -.06), (.035, 0), (.03, .06), (0, .095), (-.03, .06), (-.035, 0), (-.03, -.06), (0, -.095))]
        kit._repeat("boil_link", lambda: sweep("iron_forged", oval, .012, closed=True, round_=0), at((x, y, z0 + (i + .5) * step), turned(0, 0, pi / 2 * (i % 2))))


def links(x, y, z0, z1):
    """A hanging chain of long links, few-sided."""
    n = round((z1 - z0) / .15)
    step = (z1 - z0) / n
    for i in range(n):
        oval = [(a, 0, b) for a, b in ((.03, -.06), (.035, 0), (.03, .06), (0, .095), (-.03, .06), (-.035, 0), (-.03, -.06), (0, -.095))]
        kit._repeat("boil_link", lambda: sweep("iron_forged", oval, .012, closed=True, round_=0), at((x, y, z0 + (i + .5) * step), turned(0, 0, pi / 2 * (i % 2))))


def make():
    frame_()
    east_wall()
    wheel_bearing()
    flags()
    for y in (POSTS_Y[0], POSTS_Y[-1]):
        verge(y)
    for i, y in enumerate(VATS):
        hood(y)
        mark(f"steam_{i + 1}", (0, y - .9, 4.0))
    flues()
    stack_()
    pipes()
    slim()
