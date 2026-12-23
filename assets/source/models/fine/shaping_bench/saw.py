"""Tool for planks: a frame saw. Four blades stand upright in an oak frame that hangs on the ram; they cut as the frame comes
down, while the log lies still, and the chain pushes the log on as it goes up. Blades pass beside the ways and the chain.
"""
from shaping_bench import goods
from shaping_bench import laws as l
from hearth import drive
from parts.shared import *
from hearth.drive import YZ, bent, box, plate, rivet, wedge

SIDE_X, STILE, DEEP = .334, (.054, .074), .066      # side pieces of the frame: how far out, their size; the rails
LOW, HIGH, SPRING = .235, 1.500, 1.900              # middle of both rails, where the arch begins
BLADES = (.045, .1105)
FRONT_Y, BACK_Y = -.034, .046                       # teeth and back of a blade
RADIUS, UP = .148, .108                             # the log and the height of its heart; it is hewn flat below


def make():
    with moving("saw", (0, 0, 0), runs="ram"):
        frame()
        for t in (-1, 1):
            for x in BLADES:
                blade(t * x)
    slides()
    goods.line(log, planks, edge=0.0)


def frame():
    clear = 2 * (SIDE_X - STILE[0] / 2)
    for t in (-1, 1):
        timber("oak", (t * SIDE_X, 0, LOW - .075), (t * SIDE_X, 0, SPRING), STILE[0], STILE[1], .009, .10, times=1.4)
        for z in (LOW, HIGH):
            peg((t * (SIDE_X + STILE[0] / 2), 0, z + .018), (t, 0, 0), .010, .004)
            peg((t * (SIDE_X + STILE[0] / 2), 0, z - .018), (t, 0, 0), .010, .004)
            drive.band(STILE[0], STILE[1], .024, (t * SIDE_X, 0, z + (.070 if z < 1 else -.070)), .005, nails=False)
        drive.band(STILE[0], STILE[1], .040, (t * SIDE_X, 0, SPRING), .006)
    for z, w in ((LOW, .078), (HIGH, .092)):
        timber("oak_dark", (-clear / 2, 0, z), (clear / 2, 0, z), DEEP, w, .008, .05, times=1.4)
    # the arch that brings the pull of the ram to both sides
    line = pointed(clear, SPRING, 14)
    out = outward(line, STILE[0])
    half = line[:15]
    outer = [p for p in out[:15] if p[0] < -.002]
    for t in (-1, 1):
        shape = [(-t * x, z) for x, z in [p for p in half if p[0] < -.0015] + outer[::-1]]
        plate("oak", shape if t > 0 else shape[::-1], STILE[1], turn=FRONT, edge=.006, grain=1)
    top = tip(clear, SPRING)
    for s in (-1, 1):                               # forged cheeks over the crown, they end in the shank
        side = [(.024, top - .120), (.060, top - .035), (.034, top + .030), (.034, l.PIN - .350)]
        plate("iron_forged", [(-x, z) for x, z in side[::-1]] + side, .010, (0, s * (STILE[1] / 2 + .005), 0), FRONT, edge=.002)
        for x, z in ((0, top - .070), (-.030, top - .012), (.030, top - .012)):
            rivet((x, s * (STILE[1] / 2 + .010), z), towards((0, s, 0)), .009)
    plate("iron_forged", rect(.094, .110), .030, (0, 0, l.PIN - .345), edge=.004)
    box("iron_forged", (.068, .068, .130), (0, 0, l.PIN - .280), edge=.003)
    # a twisted bar takes the pull straight down to the rail of the blades
    drive.twist("iron_forged", (0, 0, top - .080), (0, 0, HIGH + .040), .026, 2.0)
    plate("iron_forged", rect(.090, .060), .010, (0, 0, HIGH + .051), edge=.002)
    for t in (-1, 1):
        nail((t * .031, 0, HIGH + .056), (0, 0, 1), .014)
        # braces of flat iron in the corners
        sweep("iron_forged", [(t * (clear / 2 - .005 - .150 * (1 - math.cos(a))), 0, HIGH + .051 + .170 * (1 - math.sin(a))) for a in (pi / 2 * i / 8 for i in range(9))], rect(.030, .009), edge=.0015)


def blade(x):
    low, high, teeth = LOW + .060, HIGH - .066, (.600, 1.400)
    n = round((teeth[1] - teeth[0]) / .020)
    front = [(FRONT_Y + .012, low), (FRONT_Y + .012, teeth[0])]
    for i in range(n):                              # hooked teeth that bite on the way down
        z = teeth[0] + (teeth[1] - teeth[0]) * i / n
        front += [(FRONT_Y, z + .003), (FRONT_Y + .012, z + .016)]
    front += [(FRONT_Y + .012, high)]
    plate("steel", [(BACK_Y, low), (BACK_Y, high)] + front[::-1], .0032, (x, 0, 0), YZ, edge=0)
    for z, far, q in ((LOW, .039, -1), (HIGH, .046, 1)):          # stirrups round the rails; wedges above tighten the blade
        for s in (-1, 1):
            box("iron_forged", (.016, .007, 2 * far + .050), (x, s * (DEEP / 2 + .0045), z), edge=.001)
        for r in (-1, 1):
            box("iron_forged", (.016, DEEP + .016, .014), (x, 0, z + r * (far + .018)), edge=.002)
        box("iron_forged", (.014, .070, .026), (x, .006, z - q * (far + .026)), edge=.002)
        rivet((x + .007, .006, z - q * (far + .030)), towards((1, 0, 0)), .005)
    wedge((x, 0, HIGH + .0525), (0, 1, 0), (1, 0, 0), .130, .010, .012)


def slides():
    """Lined irons on the bed in which the frame runs below."""
    for t in (-1, 1):
        for q in (-1, 1):
            y = q * (STILE[1] / 2 + .008)
            box("bronze", (.052, .010, .110), (t * SIDE_X, y, .865), edge=.002)
            plate("iron_forged", [(-.030, -.060), (.092, -.060), (.092, .060), (-.030, .060)][::t], .012, (t * SIDE_X, y + q * .0115, .865), turned(0, 0, 0 if t > 0 else pi) @ X90, edge=.002)
            box("iron_forged", (.010, .060, .120), (t * .424, y + q * .042, .865), edge=.002)
            drive.bolt((t * .419, y + q * .050, .865), towards((-t, 0, 0)), .018)


def log():
    line = []
    d = random.Random(5)
    low = math.asin(UP / (RADIUS - .003))
    wide = [1 + d.uniform(-.018, .012) for _ in range(28)]
    for i in range(28):
        a = -low + (pi + 2 * low) * i / 27
        r = RADIUS * (wide[i] if 1 < i < 26 else 1)
        line.append((r * math.cos(a), max(.001, UP + r * math.sin(a))))
    plate("oak_dark", line, l.LONG - .006, (0, 0, l.LONG / 2), edge=.005, grain=2)
    heart = [(x * .94, UP + (y - UP) * .94) for x, y in line]
    for z in (.0022, l.LONG - .0022):
        plate("oak", heart, .003, (0, 0, z), edge=0, grain=0)


def planks():
    """The log in five: a beam in the middle, a plank on both sides, two rounded slabs."""
    kerf = .0022
    lines = (-RADIUS, -BLADES[1], -BLADES[0], BLADES[0], BLADES[1], RADIUS)
    for a, b in zip(lines, lines[1:]):
        x0, x1 = a + kerf, b - kerf
        xs = [x0 + (x1 - x0) * i / 6 for i in range(7)]
        high = lambda x: math.sqrt(max(0, (RADIUS - .001) ** 2 - x * x))
        shape = [(x, max(.001, UP - high(x))) for x in xs] + [(x, UP + high(x)) for x in xs[::-1]]
        plate("oak", flat(shape), l.LONG - .006, (0, 0, l.LONG / 2), edge=.0015, grain=2)
