"""The way of the force from the crown wheel to the west: lantern pinion and lying shaft over the horse's head, a pair of
bevel wheels under the gablet, the upright shaft, a second pair and the drive shaft at height 1.5.

The lying shaft runs in two bored boards between the ties. The upright shaft runs in two rails of a narrow oak portal that
also carries the ends of the ties. The drive shaft lies on two oak stands.
"""
from hearth import drive
from hearth import frame as smith
from horse_mill.sizes import *
from parts.shared import *
from power.common import claws

STANDS = (-4.70, -4.02)
BOARDS = (-1.600, -3.955)                       # where the lying shaft runs
RAILS = (1.93, 2.63)                            # middle heights of the portal's rails
IRON = .034                                     # radius of the iron shafts
INNER_TIE = TIE_Y - .075
COUNT, TEETH = 2.170, 24                       # height of the counter's worm, teeth of its wheel
WORM, LEAD = .050, .0314                        # pitch radius of the worm and what its thread climbs in a round


def pinion():
    """Two oak discs bound with iron and twelve staves of hornbeam between them."""
    r = PINION + .054
    with placed((-CROWN, 0, 0), Y90):
        for s in (-1, 1):
            z = s * .094
            lathe("oak", [(.060, z - .017), (r - .006, z - .017), (r - .006, z + .017), (.060, z + .017), (.060, z - .017)], sides=48, edge=.002, rounds=1)
            tube("iron_forged", (0, 0, z - .013), (0, 0, z + .013), r, r - .007, 48, .0015, rounds=1)
            out = z + s * .017
            tube("iron_forged", (0, 0, min(out, out + s * .008)), (0, 0, max(out, out + s * .008)), .118, .056, 32, .002, rounds=1)
            for i in range(6):
                a = pi / 3 * i
                drive.nail((.098 * math.cos(a), .098 * math.sin(a), out + s * .008), towards((0, 0, s)), .017)
        for i in range(STAVES):                 # one of them stands exactly below
            a = 2 * pi * i / STAVES
            rod("oak_dark", (PINION * math.cos(a), PINION * math.sin(a), -.121), (PINION * math.cos(a), PINION * math.sin(a), .121), STAVE, 14, edge=.004, rounds=1)


def lying():
    with moving("lay_shaft", (0, 0, LAY), spin="x", ratio=1.0):
        a, b, half = -3.80, -1.73, .058
        plate("oak", circle(half / math.cos(pi / 8), 8, start=pi / 8), b - a, ((a + b) / 2, 0, 0), Y90, edge=.002, rounds=1, grain=2)
        for x in (a + .035, a + .12, -2.20, -2.95, b - .02):      # rings keep the oak from splitting
            lathe("iron_forged", [(half + .003, -.017), (half + .009, -.016), (half + .011, -.012), (half + .011, .012), (half + .009, .016), (half + .003, .017)], (x, 0, 0), Y90, sides=20)
        rod("steel", (-1.53, 0, 0), (b + .01, 0, 0), IRON, 24)
        rod("steel", (-4.350, 0, 0), (a + .01, 0, 0), IRON, 24)
        lathe("iron_forged", [(IRON - .002, 0), (half + .004, 0), (half + .004, .010), (IRON + .010, .016), (IRON - .002, .017)], (a, 0, 0), towards((-1, 0, 0)), sides=20)
        lathe("iron_forged", [(IRON - .002, 0), (half + .004, 0), (half + .004, .010), (IRON + .010, .016), (IRON - .002, .017)], (b, 0, 0), towards((1, 0, 0)), sides=20)
        drive.collar(-1.535, 0, 0, (1, 0, 0), IRON)
        drive.collar(-4.030, 0, 0, (1, 0, 0), IRON)
        pinion()
        drive.bevel("bronze", BEVEL, BEVEL, BEVEL_M, (UPRIGHT, 0, 0), (1, 0, 0), (0, 0, -1), bore=IRON, hub=.066)


def bored_board(x):
    """An oak board between the ties, split at the height of the shaft; its upper half lifts off when two keys are drawn."""
    low, high, thick = TIE[0] + .001, LAY + .125, .085
    hole = [(IRON + .015) * math.cos(a) for a in (0,)]
    r, w = IRON + .014, INNER_TIE - .001
    arc = lambda a0, a1: [(r * math.cos(a), LAY + r * math.sin(a)) for a in (a0 + (a1 - a0) * i / 12 for i in range(13))]
    plate("oak_dark", [(-w, low), (w, low), (w, LAY)] + arc(0, -pi) + [(-w, LAY)], thick, (x, 0, 0), SIDE, edge=.004, rounds=1, grain=1)
    top = [(.215, LAY + .002), (.215, LAY + .055), (.150, LAY + .072), (.100, high - .010), (.070, high)]
    plate("oak_dark", top + [(-y, z) for y, z in top[::-1]] + arc(pi, 0), thick - .006, (x, 0, 0), SIDE, edge=.004, rounds=1, grain=1)
    lathe("bronze", [(IRON + .0005, -.058), (r + .012, -.058), (r + .012, -.044), (r, -.043), (r, .043), (r + .012, .044), (r + .012, .058), (IRON + .0005, .058), (IRON + .0005, -.058)], (x, 0, LAY), Y90, sides=28)
    for s in (-1, 1):
        rod("iron_forged", (x, s * .180, LAY + .04), (x, s * .180, LAY + .108), .010, 10, edge=0)
        box("iron_forged", (.060, .050, .008), (x, s * .180, LAY + .0665), edge=.0015, rounds=1)
        smith.key((x, s * .180, LAY + .082), (1, 0, 0), (0, 1, 0), .085, .020, .009)
    drive.oil_cup((x, 0, high), 1.2)


def upright():
    x = UPRIGHT
    with moving("upright", (x, 0, SHAFT), spin="z", ratio=1.0):
        top = LAY - SHAFT
        rows = [(.080, IRON), (RAILS[0] - SHAFT - .11, IRON), (RAILS[0] - SHAFT + .13, IRON), (RAILS[1] - SHAFT - .12, IRON), (top - .080, IRON)]
        lathe("iron_forged", [(0, .075)] + [(r, z) for z, r in rows] + [(0, top - .075)], sides=20)
        drive.bevel("iron_forged", BEVEL, BEVEL, BEVEL_M, (0, 0, 0), (0, 0, 1), (1, 0, 0), gap=True, bore=IRON, hub=.066)
        drive.bevel("iron_forged", BEVEL, BEVEL, BEVEL_M, (0, 0, top), (0, 0, -1), (1, 0, 0), gap=True, bore=IRON, hub=.066)
        drive.collar(0, 0, RAILS[0] - SHAFT + .100, (0, 0, 1), IRON)
        # the worm that moves the counter
        turns, steps = 4, 20
        z0 = COUNT - SHAFT
        lathe("bronze", [(IRON - .002, z0 - .080), (.040, z0 - .078), (.040, z0 + .078), (IRON - .002, z0 + .080)], sides=24)
        path = [(WORM * math.cos(a), WORM * math.sin(a), z0 + LEAD * a / (2 * pi)) for a in (2 * pi * turns * (i / (turns * steps) - .5) for i in range(turns * steps + 1))]
        rings = []
        for i, (x_, y_, z_) in enumerate(path):
            out = V((x_, y_, 0)).normalized()
            grow = min(1, i / 8, (len(path) - 1 - i) / 8) + .02
            rings.append([V((0, 0, z_)) + out * (.039 + (r - .039) * grow) + V((0, 0, h * grow)) for r, h in ((.039, -.0110), (WORM + .009, -.0045), (WORM + .009, .0045), (.039, .0110))])
        smith.loft("bronze", rings, edge=0, grain=0)


def counter():
    """A clock of the mill: the worm on the upright shaft moves a wheel of 24 teeth by one tooth a turn, so the hand goes
    round once while the horse goes round three times. The three stars on the dial are these three rounds."""
    r = TEETH * LEAD / (2 * pi)
    y, x = WORM + r, UPRIGHT
    face_x = x - .085
    with moving("counter", (x, y, COUNT), spin="x", ratio=1 / TEETH):
        with placed((0, 0, 0), Y90):
            # a tooth stands on the line to the worm where its thread leaves a gap: half a turn from a crest
            drive.gear("bronze", TEETH, LEAD / pi, .022, spokes=5, bore=.0085, hub=.026, phase=pi / TEETH)
        rod("steel", (-.112, 0, 0), (.052, 0, 0), .0085, 14)
        line = [(-.007, -.034), (.007, -.034), (.0045, .030), (.0085, .066), (0, .104), (-.0085, .066), (-.0045, .030)]
        plate("iron_forged", [(-p, q) for p, q in line], .004, (-.0985, 0, 0), SIDE, edge=.0008, rounds=1)
        lathe("bronze", [(0, .014), (.006, .012), (.012, .006), (.014, 0), (.0, 0)][::-1], (-.0985, 0, 0), towards((-1, 0, 0)), sides=16)
    with placed((face_x, y, COUNT), towards((-1, 0, 0))):
        plate("brass", circle(.130, 48), .005, holes=[circle(.0095, 14)], edge=.001, rounds=1)
        tube("iron_forged", (0, 0, -.006), (0, 0, .008), .137, .124, 48, .002, rounds=1)
        for i in range(TEETH):
            a = 2 * pi * i / TEETH
            with placed((0, 0, .0025), turned(0, 0, a)):
                if i % 8:
                    box("iron_forged", (.010 if i % 2 else .016, .0032, .002), (.112, 0, .0007), edge=0)
                else:
                    plate("bronze", [((.105 + q * math.cos(b)), q * math.sin(b)) for k in range(6) for q, b in ((.012, pi / 3 * k), (.005, pi / 3 * (k + .5)))], .004, (0, 0, .001), edge=0)
    inner = TIE_Y - .0575
    for dx, wide in ((-.070, .020), (.036, .020)):     # two forged arms from the post, before and behind the wheel
        arm = [(y - .024, -.010), (y + .010, -.022), (inner - .02, -.014), (inner - .001, -.050), (inner - .001, .050), (inner - .02, .014), (y + .010, .022), (y - .024, .010)]
        plate("iron_forged", [(p, q + COUNT) for p, q in arm], .010, (x + dx, 0, 0), SIDE, holes=[circle(.0086, 14, (y, COUNT))], edge=.0015, rounds=1)
        box("iron_forged", (.034, .006, .112), (x + dx * .62, inner - .004, COUNT), edge=.0015, rounds=1)
    for s in (-1, 1):                           # and two short ones that hold the dial
        a = .62 * s
        p = V((face_x + .004, y + .126 * math.cos(a), COUNT + .126 * math.sin(a)))
        smith.forged([p, p + V((.006, .024, 0)), V((x - .046, inner - .002, p.z)), V((x + .010, inner - .002, p.z))], (0, 0, 1), .016, .005)


def portal():
    """Two slim posts under the ends of the ties, with two rails in which the upright shaft runs."""
    x = UPRIGHT
    for s in (-1, 1):
        y = s * TIE_Y
        smith.squared("stone_cut", [(0, 0), (.110, 0), (.110, .115), (.100, .130), (.084, .148), (.080, .170), (0, .170)], (x, y, 0), .005)
        drive.stopped("oak", .115, .115, .170, TIE[0], .016, .10, (x, y, 0))
        drive.band(.115, .115, .030, (x, y, .205), .006)
        drive.band(.115, .115, .030, (x, y, TIE[0] - .035), .006)
    inner = TIE_Y - .0575
    for z in RAILS:
        hole = circle(IRON + .013, 28)
        plate("oak", rect(.110, 2 * inner), .125, (x, 0, z), holes=[hole], edge=.006, rounds=1, grain=1)
        lathe("bronze", [(IRON + .0005, -.076), (IRON + .034, -.076), (IRON + .034, -.066), (IRON + .013, -.062), (IRON + .013, .062), (IRON + .034, .063), (IRON + .034, .076), (IRON + .0005, .076), (IRON + .0005, -.076)], (x, 0, z), sides=28)
        for s in (-1, 1):                       # tenons through the posts, a key behind each
            box("oak", (.044, .085, .092), (x, s * (TIE_Y + .098), z), edge=.004, rounds=1, grain=1)
            smith.key((x, s * (TIE_Y + .080), z), (0, 0, -1), (0, 1, 0), .150, .030, .014)
            for t in (-1, 1):
                peg((x + t * .0575, s * TIE_Y, z), (t, 0, 0), .010, .006)
    for s in (-1, 1):                           # small curved braces make a pointed arch below the upper rail
        smith.brace((x, s * inner, RAILS[1] - .36), (0, -s, 0), RAILS[1] - .0625, None, .050, .050, R=.42)


def shaft():
    with moving("shaft", (0, 0, SHAFT), spin="x", ratio=-1.0):
        r = .0465
        spans = [-4.880] + [e for x in STANDS for e in (x - .0725, x + .0725)] + [-3.900]
        for a, b in zip(spans[::2], spans[1::2]):
            lathe("iron_forged", [(0, a), (r - .003, a), (r, a + .004), (r, b - .004), (r - .003, b), (0, b)], turn=Y90 @ turned(0, 0, pi / 8), sides=8, edge=.0025, rounds=1)
        for x in STANDS:
            lathe("steel", [(.045, x - .075), (.045, x + .075)], turn=Y90, sides=32)
        claws((-5, 0, 0), (-1, 0, 0))
        drive.collar(STANDS[0] + .097, 0, 0, (1, 0, 0), .046, .030, .015)
        drive.collar(STANDS[1] - .097, 0, 0, (1, 0, 0), .046, .026, .009)
        drive.collar(STANDS[1] + .097, 0, 0, (1, 0, 0), .046, .030, .015)
        drive.bevel("bronze", BEVEL, BEVEL, BEVEL_M, (UPRIGHT, 0, 0), (1, 0, 0), (0, 0, 1), bore=.044, hub=.070)


def make():
    lying()
    for x in BOARDS:
        bored_board(x)
    upright()
    counter()
    portal()
    shaft()
    for x in STANDS:
        drive.stand(x, 0)
