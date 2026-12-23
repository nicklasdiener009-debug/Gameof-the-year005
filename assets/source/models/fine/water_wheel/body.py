"""The Water Wheel: a slender oak wheel 7.6 m high between two free pointed arches of brick and stone, fed from the north.

The way of the force: water falls into the buckets on the north side and presses them down; the rims carry it through the
arms into a toothed ring of bronze, 240 teeth in twelve pieces. Low inside the ring runs a pinion of 24 teeth on the drive
shaft, which goes out to the west through the opening of the arch: ten turns for one of the wheel.
The way of the water: up from the river's upper reach through a riser of staves, trough on a trestle, sluice, over a bronze lip into the buckets, out of them into a stone race under
the wheel, and off to the south. The underside of the wheel goes the same way as the water that runs off.
"""
from hearth import drive
from hearth.drive import bent, hull
from hearth.furnace import loft
from parts.shared import *
from water_wheel import moves, shape
from water_wheel.shape import ARM, ARMS, AXLE, BUCKETS, EAST, GEAR, IN, LAST, LIP, MIDDLE, MODULE, OFF, OUT, PINION, PITCH, RACE, RATIO, RIM, RING, SHAFT, SOLE, WEST, Y, polar

rad = math.radians
ALONG = turned(0, 0, pi / 2)            # what is built along x then runs north, and its thickness lies east and west
CLEAR, BAND, SPRING, THICK = 1.40, .32, 2.20, .36       # the two arches that carry the axle
ARCHES = (-1.10, 1.12)                  # their x
TOP = 3.93                              # where the bearings stand on them
BENTS, CAP = (3.56, 4.36), 7.07         # the trestle: y of its two pairs of legs, top of the beams on them
HEAD, FOOT, STOOL = .50, 1.02, .16      # half its width above and below, height of its foot stones
FLOOR = 7.280                           # upper side of the trough's floor
WIDE, SIDE_HIGH = .78, .37              # inside of the trough
RISE = 4.04                             # y of the pipe that brings the water up


def make():
    for x in ARCHES:
        pier(x)
    bridge()
    shaft()
    wheel()
    race()
    trestle()
    trough()
    riser()
    sluice()
    waters()
    mark("splash_1", (MIDDLE, shape.FALL, 6.75))
    mark("splash_2", (MIDDLE, 2.1, RACE))


# ------------------------------------------------------------------------------------------------ stone and brick

def crest(x):
    """Height of the back of the arch, x from its middle."""
    r, c = CLEAR + BAND, CLEAR / 2
    return SPRING + math.sqrt(r * r - (c + abs(x)) ** 2)


def pier(x):
    """A pointed arch that stands free: legs of brick with bands of stone, the arch and its head of cut stone. The weight
    of the wheel stands on its tip; a forged tie holds the feet of the arch together."""
    with placed((x, Y, 0), ALONG):
        for s in (-1, 1):
            m = s * (CLEAR + BAND) / 2
            block = lambda z0, z1, more: box("stone_cut", (BAND + more * 2, THICK + more * 2, z1 - z0 - .004), (m, 0, (z0 + z1) / 2), edge=.007)
            block(0, .150, .055)
            drive.stack("stone_cut", [(-.055, .150), (-.055, .235), (-.040, .252), (-.012, .285), (-.010, .330)], BAND, THICK, (m, 0, 0), edge=.005)
            block(.940, 1.232, .010)                              # the shaft's beams lie in this one
            for low, count in ((.332, 8), (1.234, 11)):
                high = (.938 - .332) / 8 if low < 1 else (2.080 - 1.234) / 11
                for i in range(count):
                    for t in (-1, 1):
                        size = (BAND / 2 - .004, THICK - .004) if i % 2 else (BAND - .004, THICK / 2 - .004)
                        spot = (m + t * BAND / 4, 0) if i % 2 else (m, t * THICK / 4)
                        off = dice().uniform(-.0015, .0015)
                        box("brick_fire", (*size, high - .006), (spot[0] + off, spot[1] - off, low + high * (i + .5)), edge=.004, rounds=1)
                box("stone_cut", (BAND - .014, THICK - .014, high * count - .004), (m, 0, low + high * count / 2), edge=0)
            drive.stack("stone_cut", [(0, 2.082), (-.012, 2.095), (-.030, 2.125), (-.034, 2.140), (-.034, 2.185), (-.026, 2.198)], BAND, THICK, (m, 0, 0), edge=.004)
        pointed_stones("stone_cut", CLEAR, SPRING, BAND, THICK, (0, 0, 0), stones=6)
        # the head that rides on the tip
        line = [(q, crest(q) + .003) for q in (.36, .27, .18, .09, .0, -.09, -.18, -.27, -.36)]
        side = [(-.360, 3.70), (-.330, 3.725), (-.300, 3.790), (-.300, 3.835)]
        plate("stone_cut", line + side + [(-p, z) for p, z in side[::-1]], THICK + .010, turn=FRONT, edge=.006)
        drive.stack("stone_cut", [(.030, 3.838), (.010, 3.856), (.0, 3.872), (0, 3.918), (.012, TOP)], .74, THICK + .06, edge=.004)
        # tie across the feet of the arch, a wedge at each end
        z = 2.262
        rod("iron_forged", (-CLEAR / 2 - BAND - .075, 0, z), (CLEAR / 2 + BAND + .075, 0, z), .014, 16)
        for s in (-1, 1):
            q = s * (CLEAR / 2 + BAND - .012)
            plate("iron_forged", hull([(0, -.085, .020), (0, 0, .040), (0, .085, .020)], 6), .014, (q + s * .012, 0, z), SIDE, edge=.002)
            drive.wedge((q + s * .040, 0, z), (0, 0, -1), (1, 0, 0), .110, .022, .010)
    bearing((x, Y, AXLE), .058, .20, AXLE - TOP, .250)


def bearing(place, bore, wide, low, reach, cup=1.3):
    """An open block with bronze shells, held down by a forged strap, for an axle along x. low: from the middle to its foot."""
    r = bore
    shell, outside = r * 1.36, r * 1.36 + .004
    seat = -r * .22
    with placed(place, SIDE):
        hollow = [(outside * math.cos(a), outside * math.sin(a)) for a in (-.16 - (pi - .32) * i / 16 for i in range(17))]
        foot = min(.030, low * .25)
        side = [(reach, -low), (reach, -low + foot), (reach * .93, -low + foot * 1.25), (r * 2.55, -low + foot * 1.25 + r * .55), (r * 2.35, seat)]
        plate("iron_forged", [(-p, q) for p, q in side] + hollow[::-1] + side[::-1], wide, edge=.004)
        lathe("bronze", [(r, -wide / 2 - .016), (shell * 1.12, -wide / 2 - .016), (shell * 1.12, -wide / 2 - .002), (shell, -wide / 2 - .002), (shell, wide / 2 + .002), (shell * 1.12, wide / 2 + .002), (shell * 1.12, wide / 2 + .016), (r, wide / 2 + .016), (r, -wide / 2 - .016)], sides=36)
        def omega(q, k):
            arc = [(-q * math.cos(a), q * math.sin(a)) for a in (.10 + (pi - .20) * i / 16 for i in range(17))]
            return [(-r * 2.75, seat + k), (-q - r * .22, seat + k), *arc, (q + r * .22, seat + k), (r * 2.75, seat + k)]
        thick = max(.009, r * .19)
        plate("iron_forged", omega(shell + thick, thick) + omega(shell + .001, 0)[::-1], wide * .72, edge=.002)
        for s in (-1, 1):
            for x in (-wide * .20, wide * .20):
                nut((s * r * 2.25, seat + thick, x), towards((0, 1, 0)), r * .36)
            for x in (-wide * .28, wide * .28):
                bolt((s * reach * .84, -low + foot * 1.15, x), towards((0, 1, 0)), r * .34)
    drive.oil_cup(V(place) + V((0, 0, shell + thick - .002)), cup)


def bridge():
    """Two short beams across the opening of the west arch, for the bearings of the drive shaft. They lie low, so that
    one sees the pinion run in the ring behind them."""
    for x in BLOCKS:
        timber("oak", (x, Y - CLEAR / 2 - .09, 1.110), (x, Y + CLEAR / 2 + .09, 1.110), .125, .150, .012, .16)
        bearing((x, 0, SHAFT), .045, .085, SHAFT - 1.184, .165, .8)


def race():
    """The stone race that takes the water off to the south: floor, two low walls, a lip at its end."""
    for i in range(5):
        a, b = -4.44 + (LAST + 4.44) * i / 5, -4.44 + (LAST + 4.44) * (i + 1) / 5
        box("stone_cut", (1.42, b - a - .004, .060), (MIDDLE, (a + b) / 2, .030), edge=.004)
    for s in (-1, 1):
        x = MIDDLE + s * .790
        for i in range(9):
            a, b = -4.46 + (LAST + 4.46) * i / 9, -4.46 + (LAST + 4.46) * (i + 1) / 9
            box("stone_cut", (.150, b - a - .004, .205), (x, (a + b) / 2, .1025), edge=.005)
        for i in range(8):
            a, b = -4.48 + (LAST + 4.50) * i / 8, -4.48 + (LAST + 4.50) * (i + 1) / 8
            drive.stack("stone_cut", [(0, .208), (0, .262), (.018, .292)], .176, b - a - .004, (x, (a + b) / 2, 0), edge=.005)
            if i:
                cramp(x, a - .002, .292 + .0015, ALONG, .8)
    box("stone_cut", (1.42, .150, .285), (MIDDLE, LAST - .070, .1425), edge=.006)
    plate("stone_cut", [(-4.47, 0), (-4.30, 0), (-4.30, .150), (-4.36, .158), (-4.44, .150), (-4.47, .125)], 1.42, (MIDDLE, 0, 0), SIDE, edge=.005)


# ------------------------------------------------------------------------------------------------ the drive shaft

BLOCKS = (-1.215, -.985)


def shaft():
    with moving("drive_shaft", (0, 0, SHAFT), spin="x", ratio=-1.0):
        edges = [-1.46] + [e for x in BLOCKS for e in (x - .060, x + .060)] + [-.462]
        for a, b in zip(edges[::2], edges[1::2]):
            lathe("iron_forged", [(0, a), (.0435, a), (.0465, a + .004), (.0465, b - .004), (.0435, b), (0, b)], turn=Y90 @ turned(0, 0, pi / 8), sides=8, edge=.0025, rounds=1)
        for x in BLOCKS:
            lathe("steel", [(.045, x - .062), (.045, x + .062)], turn=Y90, sides=32)
        with placed((1.5, 0, 0)):
            drive.coupling(-1)
        drive.collar(sum(BLOCKS) / 2, 0, 0, (1, 0, 0), .046, .034, .014)
        drive.collar(-.885, 0, 0, (1, 0, 0), .046, .028, .014)
        gear("iron_forged", PINION, MODULE, .075, (GEAR, 0, 0), SIDE, spokes=6, bore=.043, hub=.088, phase=rad(shape.MEET))
        lathe("iron_forged", [(.040, -.040), (.066, -.040), (.070, -.036), (.070, -.024), (.064, -.018), (.040, -.018)], (GEAR - .062, 0, 0), SIDE, sides=28)
        for s in (-1, 1):
            drive.wedge((GEAR - .070, s * .050, 0), (1, 0, 0), (0, s, 0), .085, .022, .012)


# ------------------------------------------------------------------------------------------------ the wheel

def gaps():
    """Half the width (radians) of a gap between two teeth of the ring, at some radii: just what the teeth of the pinion
    sweep as it rolls round inside, and a hair more."""
    r, m, far = PINION * MODULE / 2, MODULE, shape.FAR
    flank = [(-.62, r - 1.25 * m), (-.50, r - .3 * m), (-.36, r + .45 * m), (-.22, r + m), (.22, r + m), (.36, r + .45 * m), (.50, r - .3 * m), (.62, r - 1.25 * m)]
    points = []
    for (f0, q0), (f1, q1) in zip(flank, flank[1:]):
        for i in range(24):
            f, q = f0 + (f1 - f0) * i / 24, q0 + (q1 - q0) * i / 24
            points.append((q * math.cos(pi / PINION * f), q * math.sin(pi / PINION * f)))
    radius = RING * MODULE / 2
    levels = [radius - m, radius - .5 * m, radius, radius + .55 * m, radius + 1.02 * m]
    half = [0.0] * len(levels)
    for i in range(-400, 401):
        own = rad(70) * i / 400
        round_, spin = -own * RATIO, own * (1 - RATIO)
        cx, cy, c, s = far * math.cos(round_), far * math.sin(round_), math.cos(spin), math.sin(spin)
        for x, y in points:
            p, q = cx + x * c - y * s, cy + x * s + y * c
            far_, a = math.hypot(p, q), abs(math.atan2(q, p))
            for k, level in enumerate(levels):
                if abs(far_ - level) < .25 * m and a < rad(1.2):
                    half[k] = max(half[k], a)
    return [(level, h + .0009 / radius) for level, h in zip(levels, half)]


def ring_at(a):
    """Place of a part on the wheel at this angle: its x outwards, its y along the rim, its z east."""
    return SIDE @ turned(0, 0, rad(a))


def wheel():
    with moving("wheel", (0, Y, AXLE), spin="x", ratio=-RATIO):
        axle()
        for x, s in ((WEST, -1), (EAST, 1)):
            hub(x, s)
            rim(x, s)
        for i in range(ARMS):
            for x in (WEST, EAST):
                arm(x, 30 * i)
        stays()
        buckets()
        teeth()


def axle():
    """Stout oak with eight sides, round and bound with iron at its ends, where the winged gudgeons are let in."""
    lathe("oak_dark", [(0, -.585), (.176, -.585), (.186, -.575), (.186, .795), (.176, .805), (0, .805)], turn=Y90 @ turned(0, 0, pi / 8), sides=8, edge=.010)
    for s, a, b in ((-1, -.815, -.580), (1, .800, .850)):
        lathe("oak_dark", [(0, a), (.160, a), (.164, a + .004), (.164, b - .002), (0, b - .002)], turn=Y90, sides=40)
        end = a if s < 0 else b
        for x in ((-.785, -.690, -.612) if s < 0 else (.830,)):
            lathe("iron_forged", [(.163, x - .019), (.172, x - .019), (.1745, x - .016), (.1745, x + .016), (.172, x + .019), (.163, x + .019)], turn=Y90, sides=40)
        for q in (0, pi / 2):                                      # wings of the gudgeon in the end of the wood
            plate("iron_forged", [(-.140, -.013), (-.055, -.024), (.055, -.024), (.140, -.013), (.140, .013), (.055, .024), (-.055, .024), (-.140, .013)], .020, (end + s * .001, 0, 0), SIDE @ turned(0, 0, q + pi / 4), edge=.002)
        centre = ARCHES[0] if s < 0 else ARCHES[1]
        near, far = sorted((end, centre + s * .165))
        lathe("steel", [(0, near), (.0565, near), (.0565, far), (0, far)], turn=Y90, sides=36, edge=.003)
        inner, outer = centre - s * .134, centre + s * .134
        for x in (inner, outer):
            lathe("iron_forged", [(.055, x - .013), (.078, x - .013), (.082, x - .010), (.082, x + .010), (.078, x + .013), (.055, x + .013)], turn=Y90, sides=32)


def hub(x, s):
    """The arms lie between two star-shaped plates on a cast box, and that is wedged on the axle, a wedge on each side of it."""
    lathe("iron_forged", [(.222, -.120), (.246, -.120), (.250, -.116), (.250, .116), (.246, .120), (.222, .120), (.222, -.120)], (x, 0, 0), SIDE, sides=48)
    for t in (-1, 1):
        star = []
        for i in range(ARMS):
            for f, r in ((-.5, .385), (-.30, .392), (-.16, .430), (0, .545), (.16, .430), (.30, .392)):
                star.append(polar(r, 30 * (i + f)))
        plate("iron_forged", star, .014, (x + t * (ARM / 2 + .008), 0, 0), SIDE, holes=[circle(.249, 48)], edge=.0025)
        for i in range(ARMS):
            for r in (.330, .470):
                p = polar(r, 30 * i)
                nut((x + t * (ARM / 2 + .015), *p), towards((t, 0, 0)), .024)
    for i in range(8):
        a = 45 * i
        with placed((x, 0, 0), ring_at(a)):
            plate("oak", [(-.170, .172), (.170, .172), (.170, .2215), (-.150, .2215), (-.170, .214)], .085, turn=turned(0, 0, 0) @ Matrix(((0, 1, 0, 0), (0, 0, 1, 0), (1, 0, 0, 0), (0, 0, 0, 1))), edge=.003, grain=0)


def arm(x, a):
    """An oak arm that gets slimmer on its way out, its edges chamfered between hub and rim. It ends in a mortise of the rim."""
    rows = []
    for r, high, thick, c in ((.252, .100, ARM, .003), (.330, .134, ARM, .003), (.580, .132, ARM, .003), (.625, .130, ARM, .017), (1.90, .108, .080, .015), (2.86, .092, .076, .013), (2.905, .092, .076, .003), (3.415, .088, .072, .003)):
        w, h = high / 2, thick / 2
        rows.append([(r, y, z) for y, z in ((c - w, -h), (w - c, -h), (w, c - h), (w, h - c), (w - c, h), (c - w, h), (-w, h - c), (-w, c - h))])
    with placed((x, 0, 0), ring_at(a)):
        loft("oak", rows, edge=0, along=True)


def rim(x, s):
    """A ring of twelve felloes, halved into each other and pegged, with an iron tyre. On its outside straps to the arms."""
    mid, lap, gap = (IN + OUT) / 2, 1.7, .022
    steps = 10
    for i in range(ARMS):
        arc = lambda r, a, b: [polar(r, a + (b - a) * k / steps) for k in range(steps + 1)]
        line = arc(OUT, -15 + lap + gap, 15 + lap - gap) + [polar(mid + .001, 15 + lap - gap), polar(mid + .001, 15 - lap - gap)] + \
            arc(IN, 15 - lap - gap, -15 - lap + gap) + [polar(mid - .001, -15 - lap + gap), polar(mid - .001, -15 + lap + gap)]
        with placed((x, 0, 0), ring_at(30 * i)):
            plate("oak", line, RIM, edge=.005, grain=1)
            face = s * (RIM / 2)
            plate("iron_forged", [(3.20, -.026), (3.43, -.026), (3.52, -.018), (3.615, -.030), (3.655, 0), (3.615, .030), (3.52, .018), (3.43, .026), (3.20, .026)], .008, (0, 0, face + s * .0036), edge=.0015)
            for r in (3.24, 3.33, 3.43, 3.61):
                nail((r, 0, face + s * .0076), (0, 0, s), .017)
        with placed((x, 0, 0), ring_at(30 * i + 15)):
            for r, f in ((mid - .085, -.7), (mid - .085, .7), (mid + .085, -.7), (mid + .085, .7)):
                p = polar(r, lap * f)
                for t in (-1, 1):
                    peg((*p, t * RIM / 2), (0, 0, t), .012, .005)
            bar = [polar(3.612, -3.0), polar(3.612, 3.0), polar(3.648, 3.0), polar(3.648, -3.0)]
            for t in (-1, 1):
                p = polar(3.630, 2.4 * t)
                nail((*p, s * (RIM / 2 + .006)), (0, 0, s), .015)
            plate("iron_forged", bar, .007, (0, 0, s * (RIM / 2 + .003)), edge=.0015)
    lathe("iron_forged", [(OUT - .001, -RIM * .42), (OUT + .007, -RIM * .42), (OUT + .009, -RIM * .38), (OUT + .009, RIM * .38), (OUT + .007, RIM * .42), (OUT - .001, RIM * .42), (OUT - .001, -RIM * .42)], (x, 0, 0), SIDE, sides=144)


def stays():
    """Slim rods from each hub over to the other rim. They keep the wheel from swaying sideways."""
    for i in range(ARMS):
        a, west = 15 + 30 * i, i % 2 == 0
        x0, x1 = (WEST + ARM / 2 + .015, EAST - RIM / 2 - .020) if west else (EAST - ARM / 2 - .015, WEST + RIM / 2 + .020)
        t = 1 if west else -1
        near_, far_ = V((x0 + t * .012, *polar(.372, a))), V((x1, *polar(IN - .030, a)))
        rod("iron_forged", near_, far_, .0095, 12, 0)
        way = (far_ - near_).normalized()
        rod("iron_forged", near_ + way * 1.38, near_ + way * 1.52, .019, 8)
        with placed((x1, 0, 0), ring_at(a)):
            box("iron_forged", (.016, .10, .050), (IN - .009, 0, t * .003), edge=.003)
            box("iron_forged", (.044, .030, .034), (IN - .034, 0, 0), edge=.004)
            for q in (-.038, .038):
                nail((IN - .017, q, 0), (-1, 0, 0), .014)
        rivet(near_ - V((t * .012, 0, 0)), towards((t, 0, 0)), .020)


def buckets():
    """Thirty-six buckets, coopered of three staves each, between the rims; their floor is a ring of narrow boards."""
    long = EAST - WEST - RIM + .016
    here = lambda a: at((MIDDLE, 0, 0), ring_at(a))
    starts = [OFF + PITCH * i for i in range(BUCKETS)]
    lower, upper = shape.board(0, -1), shape.board(0, 1)
    for k in range(3):
        def stave():
            line = [lower[k], lower[k + 1], upper[k + 1], upper[k]]
            return plate("oak_dark", line, long, edge=.003, rounds=1, grain=2)
        for third in range(3):                                     # three lots, so that not all look alike
            many(stave, [here(a) for a in starts[third::3]])
    def floor():
        half = SOLE * rad(PITCH / 3) / 2 - .0012
        return box("oak_dark", (.026, half * 2, long), edge=.003, rounds=1, grain=2)
    for third in range(3):
        many(floor, [here(a + PITCH * third / 3) @ at((SOLE - .013, 0, 0)) for a in starts])
    (x0, y0), (x1, y1) = shape.board(0, -1)[2:4]                   # an iron strip along the outer edge
    d = V((x1 - x0, y1 - y0)).normalized()
    m = V((x1, y1)) - d * .030
    strip = at((m.x + d.y * .002, m.y - d.x * .002, 0), turned(0, 0, math.atan2(d.y, d.x)))
    many(lambda: box("iron_forged", (.062, .004, long - .030), edge=.001, rounds=1), [here(a) @ strip for a in starts])
    # ends of the staves, wedged where they come through the rims
    middle = [((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, math.atan2(b[1] - a[1], b[0] - a[0])) for a, b in zip(shape.board(0), shape.board(0)[1:])]
    for x, s in ((WEST, -1), (EAST, 1)):
        for k, (p, q, turn) in enumerate(middle):
            size = ((.040, .016, .010), (.050, .016, .010), (.070, .016, .010))[k]
            many(lambda: box("oak_dark", size, edge=.002, rounds=1), [at((x + s * (RIM / 2 + .002), 0, 0), ring_at(a)) @ at((p, q, 0), turned(0, 0, turn)) for a in starts])


def teeth():
    """The toothed ring: twelve pieces of bronze, each from arm to arm, on iron blocks; between the arms four
    pointed arches of flat iron tie it to the rim."""
    line, step = gaps(), 360 / RING
    back = RING * MODULE / 2 + 1.25 * MODULE + .092
    first = shape.MEET - step * round((shape.MEET + 90) / step)    # a gap close to an arm
    deg = math.degrees
    one = []
    count = RING // ARMS
    for j in range(count):
        one += [polar(r, step * j + deg(h)) for r, h in line[::-1]] + [polar(r, step * (j + 1) - deg(h)) for r, h in line]
    one = [polar(line[-1][0], .012)] + one + [polar(line[-1][0], step * count - .012)]
    one += [polar(back, step * count - .012 - (step * count - .024) * k / 24) for k in range(25)]
    low, high = line[-1][0] + .006, back
    for i in range(ARMS):
        a = first + 30 * i
        with placed((GEAR, 0, 0), ring_at(a)):
            plate("bronze", one, .070, edge=.0015, rounds=1)
            for t in (-1, 1):                                      # a raised edge on both faces
                outer = [polar(back - .003, .3 + 29.4 * k / 24) for k in range(25)]
                inner = [polar(back - .026, .3 + 29.4 * k / 24) for k in range(25)]
                plate("bronze", outer + inner[::-1], .010, (0, 0, t * .039), edge=.002, rounds=1)
            # joint over the arm: a plate with four bolts, behind it the block
            plate("iron_forged", [(low, -.105), (low + .042, -.105), (low + .042, .105), (low, .105)], .009, (0, 0, -.0394), edge=.002)
            for y in (-.080, -.030, .030, .080):
                bolt((low + .021, y, -.0435), towards((0, 0, -1)), .020)
        with placed((0, 0, 0), ring_at(30 * i)):
            behind = GEAR + .035
            thick = WEST - .038 - behind + .002
            box("iron_forged", (high - low - .004, .118, thick), ((high + low) / 2, 0, behind + thick / 2), edge=.003)
        thick = WEST - RIM / 2 - (GEAR + .035)                     # an arcade of flat iron between ring and rim
        z, clear, foot, sharp = -thick + .006, .296, 3.055, 1.5
        curve = pointed(clear, foot, 8, sharp)
        outline = [(-clear / 2, foot - .020)] + curve + [(clear / 2, foot - .020), (clear / 2 + .024, foot - .023)] + outward(curve, .021)[::-1] + [(-clear / 2 - .024, foot - .023)]
        for j in (-1.5, -.5, .5, 1.5):
            with placed((WEST - RIM / 2, 0, 0), ring_at(30 * i + 15 + 6.88 * j) @ turned(0, 0, -pi / 2)):
                plate("iron_forged", outline, .012, (0, 0, z), edge=.002, rounds=1)
                top = tip(clear, foot, sharp) + .012
                box("iron_forged", (.034, .034, thick - .010), (0, top, -(thick - .010) / 2), edge=.003)
                bolt((0, top, z - .006), towards((0, 0, -1)), .018)
                for t in (-1, 1):
                    rivet((t * (clear / 2 + .011), foot - .006, z + .006), towards((0, 0, 1)), .008)


# ------------------------------------------------------------------------------------------------ trestle and trough

def half_at(z):
    """Half the width of the trestle at this height."""
    return FOOT + (HEAD - FOOT) * (z - STOOL) / (CAP - .13 - STOOL)


def trestle():
    leg, rails = .118, (2.15, 4.20, 6.12)
    for y in BENTS:
        for s in (-1, 1):
            foot = (MIDDLE + s * FOOT, y, STOOL + .010)
            drive.stack("stone_cut", [(0, 0), (0, STOOL - .030), (.022, STOOL)], .280, .270, (foot[0], y, 0), edge=.006)
            timber("oak", foot, (MIDDLE + s * half_at(CAP - .125), y, CAP - .125), leg, leg, .015, .22, edge=.003)
            box("iron_forged", (.170, .160, .012), (foot[0], y, STOOL + .005), edge=.003)
            for z in (STOOL + .085,):
                drive.band(leg + .004, leg + .002, .044, (MIDDLE + s * half_at(z), y, z))
        for z in rails:
            w = half_at(z) + leg / 2 + .055
            timber("oak", (MIDDLE - w, y, z), (MIDDLE + w, y, z), .060, .115, .010, .15, edge=.003)
            for s in (-1, 1):                                      # a wedge behind the leg keeps the tenon in
                drive.wedge((MIDDLE + s * (w - .030), y, z), (0, 0, -1), (0, 1, 0), .150, .022, .020, "oak_dark")
        # the beam on top, its ends carved
        w = HEAD + .145
        shape_ = [(-w, CAP), (-w, CAP - .045), (-w + .045, CAP - .060), (-w + .060, CAP - .095), (-w + .105, CAP - .125)]
        plate("oak", shape_ + [(-x, z) for x, z in shape_[::-1]], .130, (MIDDLE, y, 0), FRONT, edge=.005, grain=0)
        for s in (-1, 1):
            peg((MIDDLE + s * (HEAD + .003), y - .065, CAP - .070), (0, -1, 0), .012)
            # curved braces: together with the legs a pointed arch below the uppermost rail
            low, high = 5.10, rails[2] - .057
            curve = [(half_at(low) * (1 - k ** 2.1) - .03 * (1 - k) + .035 * k, low + (high - low) * math.sin(k * pi / 2) ** .92) for k in (i / 12 for i in range(13))]
            line = [(s * p, z) for p, z in curve]
            fat = outward(line, .036), outward(line, -.036)
            plate("oak", fat[0] + fat[1][::-1], .052, (MIDDLE, y, 0), FRONT, edge=.004, grain=1)
        ties(lambda s, z: V((MIDDLE + s * (half_at(z) - .02), y, z)), ((.34, rails[0] - .10), (rails[0] + .10, rails[1] - .10)), (0, -1 if y < 4 else 1, 0))
    a, b = BENTS
    for s in (-1, 1):
        for z in rails:
            x = MIDDLE + s * half_at(z - .11)
            timber("oak", (x, a - .10, z - .115), (x, b + .10, z - .115), .058, .090, .009, .13, edge=.003)
        ties(lambda t, z: V((MIDDLE + s * half_at(z), (a + b) / 2 + t * ((b - a) / 2 - .02), z)), ((.34, rails[0] - .22), (rails[0] + .02, rails[1] - .22), (rails[1] + .02, rails[2] - .22)), (s, 0, 0))


def ties(spot, fields, out):
    """Crossed rods of iron in the fields of a frame, joined by a ring where they meet."""
    for low, high in fields:
        for s in (-1, 1):
            rod("iron_forged", spot(-s, low) + V(out) * .008 * s, spot(s, high) + V(out) * .008 * s, .0085, 10, 0)
        w0, w1 = (spot(1, low) - spot(-1, low)).length, (spot(1, high) - spot(-1, high)).length
        k = w0 / (w0 + w1)
        middle = (spot(-1, low).lerp(spot(1, high), k))
        lathe("iron_forged", [(.026, -.020), (.040, -.020), (.043, -.016), (.043, .016), (.040, .020), (.026, .020), (.026, -.020)], middle, towards(out), sides=24)
    return


def trough():
    """The trough: floor and sides of planks in yokes, at its end a lip of bronze."""
    y0, y1 = 2.50, 4.495
    for s in (-1, 1):
        x = MIDDLE + s * .36
        end = [(2.545, 7.175), (2.545, 7.130), (2.590, 7.105), (2.640, 7.075)]
        plate("oak", end + [(y1, CAP + .003), (y1, 7.175)], .075, (x, 0, 0), SIDE, edge=.004, grain=0)
        # braces that carry the end that hangs out, from the uppermost rail of the trestle
        line = bent([(BENTS[0] - .035, 6.165, 0), (3.12, 6.46, 0), (2.72, CAP + .006, 0)], .80, 10)
        line = [(p.x, p.y) for p in line]
        fat = outward(line, .040), outward(line, -.040)
        plate("oak", fat[0] + fat[1][::-1], .062, (x, 0, 0), SIDE, edge=.004, grain=1)
        for t in (-1, 1):
            peg((x + t * .031, 2.80, 6.985), (t, 0, 0), .011)
            peg((x + t * .031, 3.46, 6.235), (t, 0, 0), .011)
    # floor and sides
    for i in range(3):
        w = (WIDE + .10) / 3
        box("oak_dark", (w - .002, y1 - y0, .036), (MIDDLE + (i - 1) * w, (y0 + y1) / 2, FLOOR - .018), edge=.003, grain=1)
    for s in (-1, 1):
        for i in range(2):
            h = SIDE_HIGH / 2
            box("oak", (.034, y1 - y0, h - .002), (MIDDLE + s * (WIDE / 2 + .017), (y0 + y1) / 2, FLOOR + h * (i + .5)), edge=.003, grain=1)
    for y in (2.60, 3.17, 3.72, 4.40):
        box("oak", (WIDE + .30, .070, .070), (MIDDLE, y, FLOOR - .071), edge=.004)
        for s in (-1, 1):
            x = MIDDLE + s * (WIDE / 2 + .060)
            box("oak", (.050, .064, SIDE_HIGH + .165), (x, y, FLOOR + SIDE_HIGH / 2 - .025), edge=.004)
            peg((x + s * .025, y, FLOOR + .10), (s, 0, 0), .010)
            peg((x + s * .025, y, FLOOR + .28), (s, 0, 0), .010)
        box("oak", (WIDE + .235, .052, .040), (MIDDLE, y, FLOOR + SIDE_HIGH + .075), edge=.004)
    # the lip: beaten bronze, nailed on the floor, its cheeks inside the sides
    w = WIDE / 2 - .004
    path = [(2.62, FLOOR + .003), (2.50, FLOOR + .003), (2.43, FLOOR - .008), (LIP[0], LIP[1])]
    rows = []
    for y, z in path:
        k = (y - LIP[0]) / (2.62 - LIP[0])
        h = .10 + .16 * min(1, k * 1.5)
        rows.append([(MIDDLE + p, y, z + q) for p, q in ((-w, h), (-w, 0), (w, 0), (w, h), (w - .004, h), (w - .004, .004), (.004 - w, .004), (.004 - w, h))])
    loft("bronze", rows, edge=0)
    for k in range(6):
        rivet((MIDDLE + (k - 2.5) * .13, 2.595, FLOOR + .007), None, .008, "bronze")
    # the closed north end: two boards let in between the sides, held by iron corners
    for i in range(2):
        box("oak", (WIDE - .003, .036, SIDE_HIGH / 2 - .002), (MIDDLE, 4.466, FLOOR + SIDE_HIGH / 2 * (i + .5)), edge=.003, grain=0)
    for s in (-1, 1):
        for z in (.095, .280):
            plate("iron_forged", [(0, 0), (-.115, 0), (-.115, -.006), (-.006, -.006), (-.006, -.105), (0, -.105)] if s > 0 else
                  [(0, 0), (0, -.105), (.006, -.105), (.006, -.006), (.115, -.006), (.115, 0)], .034, (MIDDLE + s * (WIDE / 2 + .040), 4.501, FLOOR + z), edge=.0015)
            nail((MIDDLE + s * (WIDE / 2 - .050), 4.501, FLOOR + z), (0, 1, 0), .015)
            nail((MIDDLE + s * (WIDE / 2 + .040), 4.425, FLOOR + z), (s, 0, 0), .015)


def riser():
    """The water comes under the ground from higher up the river and rises here to its own height: a pipe of twelve oak staves
    under iron hoops, on a stone with a bronze foot ring."""
    low, high, r0, r1, n = .400, FLOOR - .038, .118, .160, 12
    drive.stack("stone_cut", [(0, 0), (0, .250), (.020, .275), (.040, .300), (.040, .345), (.052, .360)], .56, .56, (MIDDLE, RISE, 0), edge=.006)
    lathe("bronze", [(r0, .358), (.225, .358), (.228, .362), (.228, .378), (.222, .384), (.182, .392), (.176, .400), (.174, .455), (.170, .460), (r1 - .002, .460)], (MIDDLE, RISE, 0), sides=40)
    for i in range(6):
        a = pi / 3 * (i + .5)
        bolt((MIDDLE + .204 * math.cos(a), RISE + .204 * math.sin(a), .386), None, .020)
    half = pi / n - .004
    for i in range(n):
        arc = [(r * math.cos(half * q), r * math.sin(half * q)) for r, q in ((r1, -1), (r1, 0), (r1, 1), (r0, 1), (r0, -1))]
        plate("oak_dark", arc, high - low, (MIDDLE, RISE, (low + high) / 2), turned(0, 0, 2 * pi * i / n), edge=.0025, grain=2)
    count = 9
    for i in range(count):
        z = .62 + (high - .17 - .62) * i / (count - 1)
        lathe("iron_forged", [(r1 - .001, z - .020), (r1 + .006, z - .020), (r1 + .008, z - .017), (r1 + .008, z + .017), (r1 + .006, z + .020), (r1 - .001, z + .020)], (MIDDLE, RISE, 0), sides=36)
        a = pi * (.5 if i % 2 else 1.5)                            # its ends drawn together by a wedge
        box("iron_forged", (.050, .026, .034), (MIDDLE + (r1 + .016) * math.cos(a), RISE + (r1 + .016) * math.sin(a), z), edge=.003)
        drive.wedge((MIDDLE + (r1 + .018) * math.cos(a), RISE + (r1 + .018) * math.sin(a), z), (0, 0, -1), (1, 0, 0), .080, .014, .009)
    drive.stack("oak", [(.045, high - .062), (.012, high - .040), (0, high - .034), (0, high - .001)], .46, .40, (MIDDLE, RISE, 0), edge=.003)
    # two forged stays hold it between the lengthwise rails
    for z in (2.15, 4.20, 6.12):
        for t in (-1, 1):
            reach = half_at(z - .11) - .02
            plate("iron_forged", [(-reach, -.004), (-.19, -.004), *[(-(r1 + .001) * math.cos(b), (r1 + .001) * math.sin(b)) for b in (.12 + (pi - .24) * k / 14 for k in range(15))], (.19, -.004), (reach, -.004),
                                  (reach, .004), (.186, .004), *[((r1 + .009) * math.cos(b), (r1 + .009) * math.sin(b)) for b in (.12 + (pi - .24) * k / 14 for k in range(15))], (-.186, .004), (-reach, .004)],
                  .036, (MIDDLE, RISE + t * .006, z - .115), None if t > 0 else turned(0, 0, pi), edge=.001)


def sluice():
    """A board in two grooved posts that lets the water through below it. Its lever is worked from the ground with a long rod."""
    y, foot, head = 3.50, FLOOR - .10, 8.115
    for s in (-1, 1):
        x = MIDDLE + s * (WIDE / 2 + .072)
        timber("oak", (x, y, foot), (x, y, head), .074, .100, .010, .10)
        plate("iron_forged", [(-.032, 0), (.032, 0), (.032, .10), (0, .15), (-.032, .10)], .007, (x + s * .0405, y, FLOOR + .03), SIDE, edge=.0015)
    # head beam with a small pointed gable of iron, in whose tip the stem is guided
    w = WIDE / 2 + .175
    end = [(-w, .055), (-w, .010), (-w + .035, -.010), (-w + .050, -.055)]
    plate("oak", end + [(-p, q) for p, q in end[::-1]], .115, (MIDDLE, y, head + .050), FRONT, edge=.004, grain=0)
    for i in range(2):                                             # the board, two planks
        box("oak_dark", (WIDE + .040, .034, .188), (MIDDLE, y, 7.585 + .19 * i), edge=.003, grain=0)
    for q in (-.23, .23):
        box("iron_forged", (.044, .008, .350), (MIDDLE + q, y - .020, 7.682), edge=.0015)
        for z in (7.54, 7.64, 7.73, 7.82):
            nail((MIDDLE + q, y - .024, z), (0, -1, 0), .015)
    for t in (-1, 1):
        sweep("iron_forged", bent([(MIDDLE + t * .23, y - .020, 7.80), (MIDDLE + t * .20, y - .010, 7.92), (MIDDLE, y, 8.02)], .05, 5), rect(.022, .008), edge=.001)
    rod("iron_forged", (MIDDLE, y, 8.005), (MIDDLE, y, 8.405), .012, 16)
    # lever: its pivot in a fork on the beam, its long arm over the edge
    turn, z = .06, 8.370
    pivot = MIDDLE + .300
    for t in (-1, 1):
        plate("iron_forged", [(-.060, 0), (.060, 0), (.055, .012), (.026, .050), (.022, .200), (0, .232), (-.022, .200), (-.026, .050), (-.055, .012)], .010, (pivot, y + t * .026, head + .104), FRONT, edge=.002)
    rod("steel", (pivot, y - .042, z - .040), (pivot, y + .042, z - .040), .011, 16)
    end = 1.420
    k = lambda x: z - .040 - (x - pivot) * turn
    line = [(MIDDLE - .10, .012), (MIDDLE, .024), (pivot, .034), (pivot + .35, .024), (end - .05, .014), (end + .020, .020)]
    plate("iron_forged", [(x, k(x) - h) for x, h in line] + [(x, k(x) + h) for x, h in line[::-1]], .030, (0, y, 0), FRONT, edge=.003)
    for t in (-1, 1):
        plate("iron_forged", hull([(0, k(MIDDLE), .024), (0, 8.300, .016)], 6), .007, (MIDDLE, y + t * .020, 0), FRONT, edge=.0015)
        rivet((MIDDLE, y + t * .024, k(MIDDLE)), towards((0, t, 0)), .012)
        rivet((MIDDLE, y + t * .024, 8.300), towards((0, t, 0)), .010)
    # the pull rod, in two eyes on the trestle, with a ring to take hold of
    rod("iron_forged", (end, y, 1.42), (end, y, k(end)), .0085, 12, 0)
    lathe("iron_forged", [(.014, -.012), (.022, -.012), (.022, .012), (.014, .012)], (end, y, k(end) - .030), sides=16)
    sweep("iron_forged", [(end, y + .058 * math.sin(2 * pi * i / 24), 1.362 + .058 * math.cos(2 * pi * i / 24)) for i in range(24)], .008, closed=True, round_=1)
    for z in (2.15, 4.20, 6.12):                                   # eyes on the ends of the rails
        x = MIDDLE + half_at(z) + .115
        sweep("iron_forged", [(x, y, z + .030), (end - .020, y, z + .030)], rect(.010, .024), edge=.0015)
        box("iron_forged", (.090, .012, .052), (x + .010, y + .022, z + .025), edge=.002)
        lathe("iron_forged", [(.0095, -.013), (.022, -.013), (.022, .013), (.0095, .013), (.0095, -.013)], (end, y, z + .030), sides=20)


# ------------------------------------------------------------------------------------------------ water

def rows_of(path, wide, deep, x=0.0):
    """Outlines across a stream: path [(y, z)] is its upper side, deep(i) its thickness across the way."""
    out = []
    for i, (y, z) in enumerate(path):
        a, b = path[max(0, i - 1)], path[min(len(path) - 1, i + 1)]
        long = math.dist(a, b)
        ny, nz = -(b[1] - a[1]) / long, (b[0] - a[0]) / long          # to one side of the way
        if nz < 0 or (abs(nz) < 1e-6 and ny < 0):
            ny, nz = -ny, -nz
        d, w = deep(i / (len(path) - 1)), wide(i / (len(path) - 1)) / 2
        out.append([(x - w, y, z), (x - w / 3, y, z), (x + w / 3, y, z), (x + w, y, z), (x + w, y - ny * d, z - nz * d), (x - w, y - ny * d, z - nz * d)])
    return out


def sheet(lanes, path, deep, narrow=.8, wave=.006, across=9):
    """Falling water: for each lane (x, width, number) a thin sheet with soft folds that grow on the way down, where it
    also draws together. path [(y, z)], deep(t) its thickness."""
    for x, wide, seed in lanes:
        rows = []
        for i, (y, z) in enumerate(path):
            t = i / (len(path) - 1)
            a, b = path[max(0, i - 1)], path[min(len(path) - 1, i + 1)]
            long = math.dist(a, b)
            ny, nz = -(b[1] - a[1]) / long, (b[0] - a[0]) / long
            w = wide / 2 * (1 - (1 - narrow) * smooth_(t))
            front, back = [], []
            for k in range(across):
                q = 2 * k / (across - 1) - 1
                fold = wave * smooth_(t * 1.4) * math.sin(q * 6.1 + seed * 2.1) + wave * .6 * smooth_(t) * math.sin(q * 11.7 + seed)
                d = deep(t) * (1 - .65 * q ** 4)
                front.append((x + w * q, y + ny * (fold + d / 2), z + nz * (fold + d / 2)))
                back.append((x + w * q, y + ny * (fold - d / 2), z + nz * (fold - d / 2)))
            rows.append(front + back[::-1])
        loft("liquid", rows, edge=0, along=True)


def smooth_(t):
    t = min(1, max(0, t))
    return t * t * (3 - 2 * t)


def waters():
    """All water has the surface "liquid" and its nodes begin with water: the game draws them only while it runs. The scan
    of a stream runs along v, the way the water goes."""
    w = WIDE - .006
    with moving("water_trough", (MIDDLE, 0, 0), flow="trough"):
        top = lambda y: FLOOR + (.195 if y > 3.53 else .150 + .008 * (y - 2.5))
        line = [4.446, 4.1, 3.8, 3.60, 3.52, 3.44, 3.30, 3.0, 2.72, 2.52]
        path = [(y, top(y)) for y in line] + [(2.43, FLOOR + .125), (LIP[0], LIP[1] + .105)]
        rows = rows_of(path, lambda t: w - .012 * (t > .8), lambda t: .02)
        for row, (y, z) in zip(rows, path):                          # down to the floor
            for q in (4, 5):
                row[q] = (row[q][0], y, max(FLOOR + .002, LIP[1] + .006) if y > 2.5 else z - .098)
        loft("liquid", rows, edge=0, along=True)
    y0, z0 = LIP[0] + .004, LIP[1] + .106
    long = z0 - 6.45
    with moving("water_fall", (MIDDLE, y0, z0), falls=1, long=long):
        speed = (y0 - shape.FALL) / math.sqrt(.40)
        path = [(-speed * math.sqrt(q) if q < .40 else -(y0 - shape.FALL) - .015 * (q - .4), -q) for q in (0, .012, .04, .09, .16, .25, .36, .50, .66, long)]
        path = [(y, z - .05 * max(0, 1 - q / 4)) for q, (y, z) in enumerate(path)]           # its upper side goes on from the lip
        sheet([(0, w - .03, 1)], path, lambda t: .10 - .062 * min(1, t * 1.8), .94, .008, 17)
    for k in range(shape.STATIONS):
        u = moves.drawn(k)
        outline, level = shape.wet(k, u)
        if len(outline) < 3:
            continue
        y, low = moves.middle(k, u)[0], min(z for _, z in outline)
        high = level - low
        here, _ = moves.load(k, high)(0)
        with moving(f"water_{k + 1}", here.translation, load=k, high=high):
            wide = (EAST - WEST - RIM - .002) / 2
            line = flat([(p - y, z - low) for p, z in outline])
            n = len(line)
            points = [(-wide, *p) for p in line] + [(wide, *p) for p in line]
            mesh = raw(points, [tuple(range(n)), tuple(range(2 * n - 1, n - 1, -1))] + [(q, (q + 1) % n, (q + 1) % n + n, q + n) for q in range(n)])
            shape_ = bmesh.new()
            shape_.from_mesh(mesh)
            bmesh.ops.recalc_face_normals(shape_, faces=shape_.faces)
            shape_.to_mesh(mesh)
            shape_.free()
            finish(mesh, "liquid", edge=0)
    for n, k in enumerate(shape.SPILLS):
        long = shape.board(shape.start(k))[-1][1] + AXLE
        with moving(f"water_spill_{n + 1}", moves.spill(k, long)(0)[0].translation, spills=k, long=long):
            path = [(-.030, .010), (0, .004), (.016, -.020), (.024, -.05 * long), (.027, -.15 * long), (.027, -.4 * long), (.027, -.7 * long), (.027, -long)]
            sheet([(-.155, .54, n), (.275, .30, n + 1.3)], path, lambda t: .020 - .006 * t, .74, .010)
    with moving("water_race", (MIDDLE, 0, 0), flow="race"):
        path = [(3.20, RACE + .012), (2.0, RACE + .010), (.5, RACE + .006), (-1.5, RACE + .002), (-3.4, RACE - .002), (-4.30, RACE - .004), (-4.42, RACE - .010), (-4.474, RACE - .045), (-4.490, .06), (-4.492, .002)]
        loft("liquid", rows_of(path, lambda t: 1.415, lambda t: .006), edge=0, along=True)
