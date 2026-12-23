"""The rocking beam and all that hangs from it: the parallel motion with the piston rod in the south, the connecting rod in
the north, between them the links of plug rod and pump rod.

The beam is two forged cheeks with lancet openings, side by side on one trunnion shaft; every link's pin goes through both.
Beside the middle (x) lie, from inside out: the rods at 0, the parallel bars, the cheeks, main and back links, radius rods.
"""
from . import sizes as s
from .moves import place
from .shapes import *

CHEEK, THIN = .235, .045                # middle and thickness of a cheek
BARS, LINKS, RADII = .285, .355, .480   # the planes of bars, links and radius rods
TIP = .20                               # radius of the round ends


@contextmanager
def jointed(name):
    """A moving node, built where moves.py has it at turn 0; y and z inside are its own."""
    here = place(name)
    with moving(name, here.translation, here.to_3x3().to_4x4(), joint=name):
        yield


def deep(y):
    """Half the beam's height."""
    return TIP + .02 + (.60 - TIP) * (1 - (abs(y) / s.ARM) ** 1.55)


def make():
    beam()
    parallel()
    connecting_rod()
    hung_rods()


def lancet(a, b, margin):
    """An opening between two posts. Where the beam is high it stands like a window, pointed above and below; near the
    ends it lies, pointed outwards."""
    up, wide, way = [], abs(b - a), 1 if b > a else -1
    if deep(a) + deep(b) - 2 * margin > wide * 1.02:
        for i in range(13):
            t = 2 * i / 12 - 1                              # over the tip from post to post
            y = (a + b) / 2 + way * wide / 2 * t
            top = deep(y) - margin
            up.append((y, max(0, top - wide * .62 * (1 - math.sqrt(1 - .985 * abs(t) ** 1.55)) - .12 * wide * abs(t))))
    else:
        for i in range(13):
            t = i / 12
            y = a + (b - a) * t
            corner = 1 if t > .12 else .62 + .38 * math.sin(pi / 2 * t / .12)
            up.append((y, (deep(y) - margin) * corner * (1 if t < .30 else 1 - ((t - .30) / .70) ** 2.1)))
    line = flat(up + [(y, -z) for y, z in up[::-1]])
    return line[::-1] if way > 0 else line


def beam():
    ys = [s.ARM * (2 * i / 30 - 1) for i in range(31)]
    top = [(y, deep(y)) for y in ys]
    cap = lambda q: [(q * (s.ARM + TIP * 1.1 * math.cos(t)), TIP * 1.1 * math.sin(t)) for t in (pi / 2 - pi * i / 8 for i in range(1, 8))]
    outline = flat([(y, -z) for y, z in top] + [(y, z) for y, z in cap(1)[::-1]] + top[::-1] + cap(-1))
    bays = ((.51, 1.13), (1.37, 1.86), (2.10, 2.74), (2.96, 3.72))
    holes = [lancet(q * a, q * b, .095) for q in (-1, 1) for a, b in bays]
    with jointed("beam"):
        for t in (-1, 1):
            x = t * CHEEK
            plate("iron_forged", outline, THIN, (x, 0, 0), SIDE, holes=holes, edge=0, grain=1)
            sweep("iron_forged", [(x, y, z) for y, z in outline], rect(.030, .115), closed=True, edge=.004, rounds=1)
            for hole in holes:
                sweep("iron_forged", [(x + t * (THIN / 2), y, z) for y, z in hole], [(-.012, -.004), (.012, -.004), (.006, .010), (-.006, .010)] if t > 0 else [(-.012, -.010), (.012, -.010), (.012, .004), (-.012, .004)], closed=True)
            # hub, pins' bosses
            lathe("iron_forged", [(.10, 0), (.39, 0), (.39, .020), (.36, .032), (.27, .036), (.25, .075), (.235, .090), (.10, .090)], (x + t * THIN / 2, 0, 0), towards((t, 0, 0)), 36)
            lathe("bronze", [(.10, .085), (.170, .085), (.170, .105), (.150, .125), (.10, .125)], (x + t * THIN / 2, 0, 0), towards((t, 0, 0)), 32)
            for i in range(12):
                a = pi / 6 * i
                stud((x + t * (THIN / 2 + .032), .315 * math.cos(a), .315 * math.sin(a)), towards((t, 0, 0)), .020, "bronze")
            for y, r in ((-s.ARM, .125), (s.ARM, .135), (-s.HALF, .105), (-s.PLUG, .080), (s.PUMP, .080), (-s.PUMP, .070), (s.HALF, .070), (s.PLUG, .070)):
                lathe("bronze" if r > .1 else "iron_forged", [(.02, 0), (r, 0), (r, .012), (r * .8, .022), (.02, .022)], (x + t * THIN / 2, y, 0), towards((t, 0, 0)), 24)
        rod("steel", (-1.16, 0, 0), (1.16, 0, 0), .104, 32, rounds=1)
        rod("iron_forged", (-.62, 0, 0), (.62, 0, 0), .125, 32, rounds=1)
        for t in (-1, 1):
            lathe("iron_forged", [(.10, -.02), (.145, -.02), (.145, .015), (.10, .03)], (t * 1.14, 0, 0), towards((t, 0, 0)), 24)
        pin_x(.058, LINKS + .045, -s.ARM)
        pin_x(.050, LINKS + .045, -s.HALF)
        pin_x(.075, CHEEK + .060, s.ARM)
        for y in (-s.PLUG, s.PUMP):
            pin_x(.034, CHEEK + .055, y)
        for y in (-s.PUMP, s.HALF, s.PLUG):         # distance pieces between the cheeks
            rod("iron_forged", (-CHEEK, y, 0), (CHEEK, y, 0), .040, 16, rounds=1)
            pin_x(.024, CHEEK + .050, y)
        for y in (-3.36, -2.42, -.62, .62, 3.0):
            for q in (-1, 1):
                rod("iron_forged", (-CHEEK, y, q * (deep(y) - .055)), (CHEEK, y, q * (deep(y) - .055)), .020, 10, edge=0)


def parallel():
    """Watch the four links: they lead the head of the piston rod up and down in a straight line."""
    with jointed("main_links"):
        for t in (-1, 1):
            eyebar(s.LINK, .112, .036, .052, t * LINKS, pin=.058)
            for z in (-.20, -s.LINK + .20):
                box("bronze", (.066, .10, .034), (t * LINKS, 0, z), edge=.005, rounds=1)
    with jointed("back_links"):
        for t in (-1, 1):
            eyebar(s.LINK, .095, .030, .046, t * LINKS, pin=.050)
    here = place("parallel_bars")
    with jointed("parallel_bars"):
        turn = turned(pi / 2)                       # the bar lies along +y
        for t in (-1, 1):
            with placed(turn=turn):
                eyebar(s.ARM - s.HALF, .095, .028, .040, t * BARS, pin=.050)
        pin_x(.050, RADII + .035, s.ARM - s.HALF)   # pin C
        for y in (.62, 1.30):
            rod("iron_forged", (-BARS, y, 0), (BARS, y, 0), .017, 12, edge=0)
    with jointed("radius_rods"):
        for t in (-1, 1):
            with placed(turn=turned(pi / 2)):
                eyebar(s.RADIUS, .092, .027, .038, t * RADII, pin=.046)
    with jointed("piston_rod"):
        pin_x(.058, LINKS + .030, cap=.020)         # it passes between the fixed pins of the radius rods
        for t in (-1, 1):
            tube("iron_forged", (t * .125, 0, 0), (t * (BARS - .024), 0, 0), .078, .057, 20, .003, rounds=1)
        lathe("iron_forged", [(.045, -.42), (.075, -.42), (.082, -.40), (.082, -.30), (.105, -.24), (.115, -.12), (.115, .10), (.095, .16), (.045, .185), (0, .19)], sides=24)
        tube("bronze", (-.125, 0, 0), (.125, 0, 0), .098, .057, 24, .003, rounds=1)
        drive.wedge((0, 0, -.35), (1, 0, 0), (0, 1, 0), .26, .045, .020)
        drive.oil_cup((0, 0, .185), 1.6)
        rod("steel", (0, 0, -3.80), (0, 0, -.30), .050, 28, rounds=1)


def connecting_rod():
    long = s.ROD
    with jointed("connecting_rod"):
        profile = [(.060, -long + .52), (.060, -long + .66)]
        n = 14
        a, b = -long + .70, -.62
        profile = [(0, -long + .30), (.070, -long + .30), (.070, -long + .66), (.092, -long + .68), (.092, -long + .73), (.064, -long + .76)]
        profile += [(.064 + .042 * math.sin(pi * i / n) ** .8, -long + .76 + (long - 1.40) * i / n) for i in range(1, n)]
        profile += [(.062, -.64), (.088, -.61), (.088, -.56), (.066, -.54), (.066, -.18), (0, -.18)]
        lathe("iron_forged", profile, sides=20)
        mid = -long / 2 + .06
        lathe("bronze", [(.100, mid - .07), (.122, mid - .05), (.128, mid), (.122, mid + .05), (.100, mid + .07)], sides=24)
        for z, eye, bore, wide, way in ((0, .150, .075, .25, -1), (-long, .185, .098, .26, 1)):
            # a strap goes round the brasses, two wedges draw it tight on the rod's end
            y1, end = eye - .012, way * .46
            line = bent([(0, -y1, z + end), (0, -y1, z - way * y1 * .98), (0, y1, z - way * y1 * .98), (0, y1, z + end)], y1 * .96, 6)
            sweep("iron_forged", line, rect(.034, wide * .72), edge=.004, rounds=1)
            tube("bronze", (-wide / 2, 0, z), (wide / 2, 0, z), eye - .024, bore, 28, .004, rounds=1)
            box("iron_forged", (wide * .62, 2 * (y1 - .018), .30), (0, 0, z + way * .325), edge=.006, rounds=1)
            for q in (-1, 1):
                drive.wedge((0, 0, z + way * (.33 + q * .035)), (0, q, 0), (1, 0, 0), .52, .050, .034)


def hung_rods():
    """Plug rod and pump rod. The plug rod's two tappets push the levers of the valve gear."""
    with jointed("plug_link"):
        for t in (-1, 1):
            eyebar(s.PLUG_LINK, .070, .020, .024, t * .062, pin=.034)
        for t in (-1, 1):
            tube("iron_forged", (t * .080, 0, 0), (t * (CHEEK - .03), 0, 0), .050, .034, 16, .002, rounds=1)
    with jointed("pump_link"):
        for t in (-1, 1):
            eyebar(s.PUMP_LINK, .070, .020, .024, t * .062, pin=.034)
            tube("iron_forged", (t * .080, 0, 0), (t * (CHEEK - .03), 0, 0), .050, .034, 16, .002, rounds=1)
    for name in ("plug_rod", "pump_rod"):
        with jointed(name):
            pin_x(.034, .085)
            lathe("iron_forged", [(.030, -.30), (.046, -.28), (.048, .02), (.040, .055), (0, .065)], sides=16)
            if name == "pump_rod":
                rod("steel", (0, 0, -6.80), (0, 0, -.25), .026, 16, rounds=1)
                continue
            timber("iron_forged", (0, 0, -5.25), (0, 0, -.25), .060, .060, .010, .12)
            reach = s.LEVER * math.sin(s.SWING)
            for k, x in enumerate((1, -1)):
                for low, z in ((True, s.ARBORS[k] - reach - s.PLUG_LOW + .016), (False, s.ARBORS[k] + reach - s.PLUG_HIGH - .016)):
                    way = 1 if low else -1          # the face that touches lies at z
                    with placed((x * .030, 0, z)):
                        shape = [(0, 0), (.115, 0), (.115, way * .045), (.03, way * .16), (0, way * .16)]
                        plate("bronze", [(x * p, q) for p, q in shape][::x * way], .070, turn=FRONT, edge=.004, rounds=1)
                        drive.wedge((0, 0, way * .09), (0, 1, 0), (x, 0, 0), .11, .022, .012)
