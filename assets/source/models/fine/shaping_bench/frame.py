"""What stands still: the twin arch of oak over the tool, the long bed for the goods, the iron plates that hold the
wheels like those of a clock, the roof.
"""
from shaping_bench import laws as l
from shaping_bench import train
from hearth import drive
from hearth.drive import YZ, bent, hull
from parts.machine import belt_in, belt_out
from parts.shared import *

ARCH, THICK = .360, .120                # the two oak arches: how far north and south, their thickness
CLEAR, BAND, SPRING = 1.014, .130, 3.150        # clear width, width of the timber, where they begin to bend
POST = CLEAR / 2 + BAND / 2             # middle of a post, east and west
FLOOR = .110                            # top of the stone below them
BED, WIDE, LOW, TOP = .4675, .075, .775, .955   # the long timbers of the bed: how far out, width, lower and upper side
GUIDE = .460                            # the steel guides of the ram
PLATES, WHEELS = (1.38, 1.62), 1.50     # the iron arches either side of the wheels
BEARER = 3.640                          # middle of the oak that carries the crank
WAYS = ((.085, .028), (.213, .066))       # steel ways beside the tool, the blades of the saw run between them: how far out, how wide
BANDS, BROAD = .135, .190               # leather bands: how far out, how wide
RIDGE, EAVE, OUT = 4.700, 3.930, .800   # roof: top, lower edge, how far out that is


def bearing(place, radius, wide=.060, out=.030, turn=Y90, cup=True, surface="iron_forged"):
    """An iron eye with a bronze bush round an axle that runs west to east."""
    with placed(place, turn):
        lathe(surface, [(radius + .010, -wide / 2), (radius + out - .004, -wide / 2), (radius + out, -wide / 2 + .004), (radius + out, wide / 2 - .004), (radius + out - .004, wide / 2), (radius + .010, wide / 2), (radius + .010, -wide / 2)], sides=32)
        lathe("bronze", [(radius + .0006, -wide / 2 - .008), (radius + .014, -wide / 2 - .008), (radius + .016, -wide / 2), (radius + .010, -wide / 2), (radius + .010, wide / 2), (radius + .016, wide / 2), (radius + .014, wide / 2 + .008), (radius + .0006, wide / 2 + .008), (radius + .0006, -wide / 2 - .008)], sides=32)
    if cup:
        drive.oil_cup(V(place) + V((0, 0, radius + out - .001)), .8)


def stones():
    """Sole of the tower and small stones below everything else that stands."""
    d = random.Random(3)
    for x0, x1 in ((-.90, -.302), (-.298, .298), (.302, .90)):
        for y0, y1 in ((-.66, -.002), (.002, .66)):
            up = FLOOR - d.uniform(0, .003)
            drive.stack("stone_cut", [(0, 0), (0, up - .03), (.022 if abs(x0 + x1) > .1 else .003, up)], x1 - x0, y1 - y0, ((x0 + x1) / 2, (y0 + y1) / 2, 0), edge=.005)


def tower():
    for s in (-1, 1):
        y = s * ARCH
        for t in (-1, 1):
            timber("oak", (t * POST, y, FLOOR + .012), (t * POST, y, SPRING - .002), BAND, THICK, .014, .16)
            shoe(t * POST, y, BAND, THICK, FLOOR + .002, .14)
            drive.band(BAND, THICK, .036, (t * POST, y, 1.18))
            drive.band(BAND, THICK, .060, (t * POST, y, SPRING), .008)
            # the bed hangs in the posts: a forged strap over timber and post, two bolts through
            for z in (LOW + .045, TOP - .045):
                bolt((t * (POST + BAND / 2), y, z), towards((t, 0, 0)), .026)
        line = pointed(CLEAR, SPRING, 16)
        out = outward(line, BAND)
        half = line[:17]
        outer = [p for p in out[:17] if p[0] < -.060]
        for t in (-1, 1):
            inner = [p for p in half if p[0] < -.058]
            shape = [(-t * x, z) for x, z in inner + outer[::-1]]
            plate("oak", shape if t > 0 else shape[::-1], THICK, (0, y, 0), FRONT, edge=.008, grain=1)
        # keystone of dark oak where they meet; it goes up and carries the ridge
        low, high = tip(CLEAR, SPRING) - .060, RIDGE - .105
        side = [(.030, low), (.060, low + .040), (.062, low + .115), (.105, low + .150), (.105, low + .225), (.074, low + .265), (.050, low + .33), (.050, high)]
        plate("oak_dark", [(-x, z) for x, z in side[::-1]] + side, THICK + .026, (0, y, 0), FRONT, edge=.005, grain=1)
        for t in (-1, 1):
            for z in (low + .172, low + .206):
                peg((t * .070, y + s * (THICK / 2 + .013), z), (0, s, 0), .011, .005)
        with placed((0, y + s * (THICK / 2 + .012), high - .085), towards((0, s, 0))):          # the guild's sign
            plate("bronze", [(q * math.cos(a), q * math.sin(a)) for i in range(12) for f, q in ((-.3, .030), (-.17, .039), (.17, .039), (.3, .030)) for a in (2 * pi * (i + f) / 12,)], .008, (0, 0, .004), holes=[circle(.012, 14)], edge=.001, rounds=1)
        # brackets under the long beams
        for t in (-1, 1):
            bracket("oak", .60, .45, .064, .050, (t * (POST - .045), s * (ARCH + THICK / 2 + .026), 2.888), FRONT if t > 0 else turned(0, 0, pi) @ X90, bar=.055, edge=.004)
    for s in (-1, 1):                   # long beams that hold the plates of the wheels upright
        y = s * (ARCH + THICK / 2 + .045)
        timber("oak", (-PLATES[0] + .026, y, 2.950), (PLATES[0] - .026, y, 2.950), .086, .122, .014, .14)
        for t in (-1, 1):
            for z in (2.925, 2.975):
                peg((t * POST, y + s * .043, z), (0, s, 0), .013, .006)
            # forked iron on their ends, riveted to the plate
            for q in (-1, 1):
                plate("iron_forged", [(0, -.030), (.120, -.022), (.150, 0), (.120, .022), (0, .030)], .008, (t * (PLATES[0] - .022), y + q * .047, 2.950), FRONT if t < 0 else turned(0, 0, pi) @ X90, edge=.002)
                nail((t * (PLATES[0] - .100), y + q * .051, 2.950), (0, q, 0), .016)
    for t in (-1, 1):                   # what carries the crank, the guides of the ram below it
        timber("oak_dark", (t * .452, -ARCH - THICK / 2 - .030, BEARER), (t * .452, ARCH + THICK / 2 + .030, BEARER), .100, .104, .012, .10)
        for s in (-1, 1):
            peg((t * .452, s * (ARCH + THICK / 2 + .030), BEARER), (0, s, 0), .016, .008)
        base = BEARER + .052
        plate("iron_forged", [(-.120, base), (.120, base), (.120, base + .012), (.080, base + .020), (.074, l.CRANK), (-.074, l.CRANK), (-.080, base + .020), (-.120, base + .012)], .070, (t * .452, 0, 0), YZ, holes=[circle(.058, 28, (0, l.CRANK))], edge=.003)
        bearing((t * .452, 0, l.CRANK), .045, .076, .028)
        for s in (-1, 1):
            bolt((t * .452, s * .102, base + .012), None, .022)
        x = t * GUIDE
        box("steel", (.034, .040, BEARER - .052 - TOP - .014), (x, 0, (BEARER - .052 + TOP + .014) / 2), edge=.003)
        plate("iron_forged", rect(.070, .150), .014, (x, 0, TOP + .007), edge=.003)
        plate("iron_forged", rect(.080, .150), .012, (x, 0, BEARER - .058), edge=.003)
        for s in (-1, 1):
            bolt((x, s * .052, TOP + .014), None, .020)
            bolt((x, s * .052, BEARER - .064), towards((0, 0, -1)), .020)
        # one tie in the middle keeps a guide from bending: a forged bow to both posts
        z = 2.330
        for s in (-1, 1):
            sweep("iron_forged", bent([(x + t * .024, s * .012, z), (x + t * .060, s * .10, z), (t * (CLEAR / 2 + .030), s * (ARCH - THICK / 2 - .006), z)], .05, 5), rect(.034, .010), edge=.002)
            plate("iron_forged", rect(.070, .060), .008, (t * (CLEAR / 2 + .040), s * (ARCH - THICK / 2 - .004), z), FRONT, edge=.002)
            rivet((x + t * .024, s * .008, z + .009), towards((t, 0, 0)), .005)
    for t in (-1, 1):                   # sills on the stone and low rails tie the arches together, clear of the saw
        timber("oak", (t * POST, -ARCH + THICK / 2, .300), (t * POST, ARCH - THICK / 2, .300), .080, .110, .010, .06)
        for s in (-1, 1):
            peg((t * (POST + BAND / 2), s * ARCH, .300), (t, 0, 0), .013, .006)


def bed():
    """Two long oak timbers on slender legs joined by pointed arches; between them the boards and the irons for the goods."""
    end = l.END + .075
    for t in (-1, 1):
        x = t * BED
        timber("oak", (x, -end, (LOW + TOP) / 2), (x, end, (LOW + TOP) / 2), WIDE, TOP - LOW, .010, .20, times=1.4)
        for s in (-1, 1):               # iron noses
            plate("iron_forged", rect(WIDE + .012, TOP - LOW + .012), .010, (x, s * (end + .003), (LOW + TOP) / 2), FRONT, edge=.003)
            nail((x, s * (end + .008), (LOW + TOP) / 2 + .055), (0, s, 0), .016)
            nail((x, s * (end + .008), (LOW + TOP) / 2 - .055), (0, s, 0), .016)
        # legs and arches
        for s in (-1, 1):
            legs = (.462, 1.200, 1.938, 2.676)
            for i, y in enumerate(legs):
                foot = FLOOR if i == 0 else .080
                if i:
                    drive.foot_stone(x, s * y, foot, .150, .165)
                timber("oak", (x, s * y, foot), (x, s * y, LOW), .070, .080, .009, .10, times=1.4)
                if i:
                    shoe(x, s * y, .070, .080, foot + .001, .085, .005)
                for q in ((1,) if i == 0 else (-1,) if i == 3 else (-1, 1)):
                    bracket("oak", .329, .340, .040, .046, (x, s * (y + q * .040), LOW), SIDE if s * q > 0 else SIDE @ turned(0, pi), bar=.034, edge=.003)
                if i:
                    plate("iron_forged", [(-.013, -.075), (0, -.098), (.013, -.075), (.013, .075), (0, .098), (-.013, .075)], .006, (x + t * (WIDE / 2 + .003), s * y, LOW + .010), SIDE, edge=.0015, rounds=1)
                    for z in (-.060, .060):
                        nail((x + t * (WIDE / 2 + .006), s * y, LOW + .010 + z), (t, 0, 0), .014)
                    if t > 0:
                        timber("oak", (-BED + .035, s * y, .500), (BED - .035, s * y, .500), .050, .080, .009, .07, times=1.4)
                        for q in (-1, 1):
                            peg((q * (BED + .035), s * y, .500), (q, 0, 0), .010, .005)
        # steel ways through the tower, on two forged cross bars each side of the tool
        for x, w in WAYS:
            box("steel", (w, 1.760, .014), (t * x, 0, .993), edge=.003)
            for s in (-1, 1):
                for y in (.30, .84):
                    bolt((t * x, s * y, .9865), towards((0, 0, -1)), .014)
    for s in (-1, 1):
        for y in (.250, .800):          # these carry the ways; chain and dogs pass above and below them
            box("iron_forged", (2 * (BED - WIDE / 2) + .010, .040, .022), (0, s * y, .955), edge=.003)
            for t in (-1, 1):
                for x, w in WAYS:
                    box("iron_forged", (w, .040, .021), (t * x, s * y, .9760), edge=.002)
        # boards below the bands
        a, b = l.MID + .10, l.END - .10
        for t in (-1, 1):
            box("oak", (BROAD - .010, b - a, .024), (t * BANDS, s * (a + b) / 2, .977), edge=.003)
            for y in (l.MID, l.END):
                bearing((t * BED, s * y, l.AXLE), .018, WIDE + .012, .022, cup=False)
        n = 4
        for i in range(n):
            y = s * (a + .06 + (b - a - .12) * i / (n - 1))
            box("oak_dark", (2 * (BED - WIDE / 2), .060, .054), (0, y, .932), edge=.004)
    guard()


def guard():
    """Forged rails that keep the goods in line, on bent posts; both ends roll into a scroll."""
    x, z, a, b = .345, 1.105, .520, l.END - .08
    for s in (-1, 1):
        for t in (-1, 1):
            ends = scroll((t * x, s * b, z), (0, s, 0), (t, 0, 0), .040, 1.2, 14, .36)
            inner = scroll((t * x, s * a, z), (0, -s, 0), (t, 0, 0), .040, 1.2, 14, .36)
            run = inner[::-1] + [V((t * x, s * (a + (b - a) * i / 8), z)) for i in range(1, 8)] + ends
            sweep("iron_forged", run, rect(.010, .024), edge=.002)
            for i in range(4):
                y = s * (a + .06 + (b - a - .12) * i / 3)
                sweep("iron_forged", bent([(t * BED, y, TOP), (t * BED, y, 1.035), (t * (x + .006), y, z)], .045, 5), rect(.020, .009), edge=.0015)
                plate("iron_forged", rect(.052, .036), .007, (t * BED, y, TOP + .0035), edge=.0015, rounds=1)
                for q in (-1, 1):
                    nail((t * BED + q * .018, y, TOP + .007), (0, 0, 1), .010)
                box("iron_forged", (.022, .018, .034), (t * (x + .001), y, z), edge=.002, rounds=1)


def plates():
    """The iron arches that hold the wheels, as the two plates of a clock hold its train."""
    clear = 2 * l.WHEEL_Y - .050
    spring = l.CRANK - .110 - clear * .8660
    for t in (-1, 1):
        for x in PLATES:
            with placed((t * x, 0, 0)):
                drive.forged_arch(clear, .150, spring, .042, .050, (0, 0, 0), stout=1.35, slim=.84)
                for s in (-1, 1):
                    box("iron_forged", (.080, .100, .014), (0, s * l.WHEEL_Y, .157), edge=.003)
                    nail((0, s * (l.WHEEL_Y + .038), .164), (0, 0, 1), .018)
                # the shaft's bearing in the middle of a forged bar, stayed by two bows from below
                for s in (-1, 1):
                    plate("iron_forged", [(s * .050, -.030), (s * .20, -.018), (s * .45, -.018), (s * .45, .018), (s * .20, .018), (s * .050, .030)][::s], .026, (0, 0, l.SHAFT), YZ, edge=.003)
                    sweep("iron_forged", [(0, s * (l.WHEEL_Y - .015 - (l.WHEEL_Y - .070) * math.sin(pi / 2 * i / 10)), 1.045 + .395 * (1 - math.cos(pi / 2 * i / 10)) ** .8) for i in range(11)], rect(.020, .022), edge=.002)
                    drive.collar(0, s * l.WHEEL_Y, l.SHAFT, (0, 0, 1), .034, .060, .006)
                bearing((0, 0, l.SHAFT), .045, .064, .032)
                bearing((0, l.WHEEL_Y, l.WHEEL_Z), .034, .060, .032)
                # crown with the bearing of the crank
                plate("iron_forged", hull([(-.060, l.CRANK - .118, .012), (.060, l.CRANK - .118, .012), (0, l.CRANK, .066)], 10), .040, (0, 0, 0), YZ, holes=[circle(.054, 28, (0, l.CRANK))], edge=.003)
                bearing((0, 0, l.CRANK), .045, .064, .028)
        # stone under both, pillars between them
        for s in (-1, 1):
            drive.stack("stone_cut", [(0, 0), (0, .095), (.014, .115), (.014, .128), (.024, .150)], .440, .200, (t * WHEELS, s * l.WHEEL_Y, 0), edge=.006)
            for z in ((.62, 1.02, 2.33) if s < 0 else (.62, 1.02)):
                y, (a, b) = s * l.WHEEL_Y, (t * PLATES[0], t * PLATES[1])
                rod("iron_forged", (a, y, z), (b, y, z), .014, 12)
                lathe("iron_forged", [(.013, -.03), (.021, -.018), (.024, 0), (.021, .018), (.013, .03)], ((a + b) / 2, y, z), Y90, 14)
                for x, q in ((PLATES[0] - .021, -1), (PLATES[1] + .021, 1)):
                    nut((t * x, y, z), towards((t * q, 0, 0)), .024)
        drive.stand(t * 2.20, 0)


def roof():
    """A small steep roof of oak shingles over the crank."""
    slope = V((OUT, EAVE - RIDGE))
    long, lean = slope.length, math.atan2(RIDGE - EAVE, OUT)
    ys = .640
    for s in (-1, 1):
        for t in (-1, 1):
            a, b = V((0, s * ARCH, RIDGE - .065)), V((t * (OUT - .02), s * ARCH, EAVE - .055))
            timber("oak", a, b, .062, .086, .009, .12, times=1.4)
            # curved strut from the post's head to the rafter
            line = [(t * (POST + BAND / 2 - .012 + .050 * q * q), s * ARCH, SPRING - .050 + (EAVE - SPRING + .015) * q) for q in (i / 10 for i in range(11))]
            sweep("oak", line, rect(.056, .060), edge=.004)
            drive.band(BAND, THICK, .030, (t * POST, s * ARCH, SPRING - .100), .007, nails=False)
        lathe("iron_forged", [(0, -.030), (.020, -.026), (.034, 0), (.020, .026), (.014, .034), (.020, .052), (.012, .070), (.005, .130), (.001, .190), (0, .192)], (0, s * (ys - .03), RIDGE + .058), sides=16)
    for t in (-1, 1):
        for q in (.10, .50, .965):       # battens along
            p = V((t * OUT * q, 0, RIDGE + (EAVE - RIDGE) * q - .008))
            box("oak_dark", (.050, 2 * ys - .02, .026), p, turned(0, t * lean), edge=.003)
        rows, count = 8, 11
        for i in range(rows):
            low = (i + 1) / rows * (long + .04)
            for k in range(-(i % 2), count):
                w = 2 * ys / count
                y0, y1 = max(-ys, -ys + w * (k + .5 * (i % 2)) + .002), min(ys, -ys + w * (k + 1 + .5 * (i % 2)) - .002)
                if y1 - y0 < .03:
                    continue
                up, m = low - min(low, .205), (y0 + y1) / 2
                h = (y1 - y0) / 2
                d = dice().uniform(-.006, .006)
                # an arrow-shaped shingle, its upper end below the next row
                shape = [(up, -h), (low - .035 + d, -h), (low + d, -h * .35), (low + d, h * .35), (low - .035 + d, h), (up, h)]
                turn = Matrix.Translation((0, m, RIDGE + .012)) @ turned(0, lean if t > 0 else pi - lean)
                plate("oak_dark", shape, .012, turn=turn @ at((0, 0, .018 * t)), edge=.002, rounds=1, grain=0)
        box("oak_dark", (.130, 2 * ys + .02, .022), (t * .042, 0, RIDGE + .032), turned(0, t * lean), edge=.004)
    for y in (-.45, 0, .45):
        sweep("iron_forged", bent([(-.090, y, RIDGE - .010), (0, y, RIDGE + .078), (.090, y, RIDGE - .010)], .020, 4), rect(.034, .006), edge=.0015)


def openings():
    """The game finds these by their names."""
    mark("port_belt_in_1", (0, -3.5, 1.0))
    mark("port_belt_out_1", (0, 3.5, 1.0))
    mark("port_drive", (-2.5, 0, l.SHAFT))
    mark("port_drive_2", (2.5, 0, l.SHAFT))
    for i, y in enumerate((-3.5, -2.6, -1.2, 0)):
        mark(f"way_in_1_{i + 1}", (0, y, 1.0))
    for i, y in enumerate((0, 1.2, 2.6, 3.5)):
        mark(f"way_out_1_{i + 1}", (0, y, 1.0))
    mark("slot_tool", (0, 0, l.PIN - .25))
    mark("slot_drive", (-1.5, 0, l.SHAFT))
    mark("slot_mount", (0, 0, FLOOR))


def make():
    stones()
    tower()
    bed()
    plates()
    roof()
    belt_in("belt_in_1", 0, -3.5, .45)
    belt_out("belt_out_1", 0, 3.5, .45)
    train.make()
    openings()
