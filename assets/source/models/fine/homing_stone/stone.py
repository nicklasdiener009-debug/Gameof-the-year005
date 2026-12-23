"""The stone and its foot. The foot is a round step of marble with a compass let into it: a field of blue enamel, gold
circles, a rose of sixteen rays, 24 stars, and to the south a tongue of marble worn smooth, where people arrive. On it the
two halves of one pointed stone stand a hand apart, shod in gold, with gold drawn along their edges and a tip of gold each.

States: ready; used, the stars in the foot and on the stone shine amber."""
from kit import *
from hearth.frame import loft
from homing_stone.plan import CENTRE, FLOOR, GAP, STATES, depth, width

NOTCH = .030                            # the cut corners of the halves
HIGH = 1.918                            # where the marble ends
LEVELS = [FLOOR + i * (.95 - FLOOR) / 5 for i in range(5)] + [.95 + i * (HIGH - .95) / 14 for i in range(15)]


def section(side, z):
    a, b = width(z), depth(z)
    c = min(NOTCH, b * .5, (a - GAP) * .5)
    ring = [(GAP, -b), (a - c, -b), (a, -b + c), (a, b - c), (a - c, b), (GAP, b)]
    return [V((side * x, y, z)) for x, y in ring]


def star(surface, place, turn, big, small=.28, points=4, thick=.004):
    line = [(r * math.cos(pi * i / points + pi / 2), r * math.sin(pi * i / points + pi / 2))
            for i in range(2 * points) for r in (big if i % 2 == 0 else big * small,)]
    return plate(surface, line, thick, place, turn, edge=0)


def halves():
    for side in (-1, 1):
        loft("marble", [section(side, z) for z in LEVELS], edge=.004)
        for corner in (1, 2, 3, 4):     # gold drawn along the cut corners, up to the tip
            sweep("gold", [section(side, z)[corner] for z in LEVELS], .0048, round_=-1)
        for z in (FLOOR, HIGH):         # a shoe and a cap
            a = [p for p in section(side, z)]
            b = [p for p in section(side, z + (.052 if z == FLOOR else .018))]
            grow = [[V((p.x + math.copysign(.008, p.x) * (i not in (0, 5)), p.y + math.copysign(.008, p.y), p.z)) for i, p in enumerate(r)] for r in (a, b)]
            loft("gold", grow, edge=.002)
        top = V((side * (width(HIGH + .012) - .016), 0, HIGH + .016))
        lathe("gold", [(.022, -.004), (.024, .006), (.012, .016), (.009, .030), (.015, .040), (.006, .050), (.002, .064), (0, .066)], (top.x, 0, top.z - .002), sides=12, edge=0)
        for face in (-1, 1):            # on south and north: a fine line with an arch at its head
            line = [V((side * (GAP + .040), face * (depth(z) + .0008), z)) for z in LEVELS[1:] if z < 1.62]
            sweep("gold", line, .0030, round_=-1)
            x0, z0 = GAP + .040, line[-1].z
            arch = [V((side * (x0 + u * .045), face * (depth(z) + .0008), z)) for u, z in ((0, z0), (.10, z0 + .060), (.30, z0 + .105), (.55, z0 + .135))]
            sweep("gold", arch, .0030, round_=-1)
        for z in (CENTRE,):             # the bushes for the pins of the inner ring
            x = side * width(z)
            lathe("gold", [(0, -.004), (.046, -.004), (.048, .004), (.040, .010), (.026, .012), (.022, .024), (0, .024)], (x, 0, z), towards((side, 0, 0)), sides=24, edge=.001)


def face_stars():
    """(place, turn, size) of the stars on the halves."""
    for side in (-1, 1):
        for face in (-1, 1):
            for z, big in ((.42, .036), (.68, .027), (1.45, .030), (1.62, .016)):
                slope = math.atan2(depth(z - .02) - depth(z + .02), .04)
                x = side * (GAP + .105 if z < 1.2 else GAP + .075)
                yield (x, face * (depth(z) + .001), z), turned(pi / 2 - face * -slope if False else pi / 2 + face * slope), big


def floor_stars():
    for k in range(24):
        a = 2 * pi * (k + .5) / 24
        r = .545 if k % 2 == 0 else .435
        if abs(math.atan2(math.sin(a + pi / 2), math.cos(a + pi / 2))) < .36:
            continue
        yield (r * math.cos(a), r * math.sin(a), FLOOR + .0050), turned(0, 0, a), .040 if k % 2 == 0 else .030


def stars(surface):
    for place, turn, big in face_stars():
        star(surface, place, turn, big)
    for place, turn, big in floor_stars():
        star(surface, place, turn, big, .30, 4)


def ring_line(r, z, sides=96):
    return [(r * math.cos(2 * pi * i / sides), r * math.sin(2 * pi * i / sides), z) for i in range(sides)]


def foot():
    lathe("marble", [(0, 0), (.738, 0), (.745, .008), (.745, .040), (.736, .052), (.712, .060), (.700, .072), (.698, .104), (.706, .114),
                     (.704, .122), (.694, FLOOR), (0, FLOOR)], sides=96, edge=.002)
    lathe("enamel_blue", [(.640, FLOOR - .002), (.640, FLOOR + .0025), (.190, FLOOR + .0025)], sides=96, edge=0)
    for r, thick in ((.648, .0075), (.625, .0028), (.490, .0040), (.335, .0028), (.318, .0065)):
        sweep("gold", ring_line(r, FLOOR + .002), thick, closed=True, round_=0)
    for k in range(16):                 # the rose: long rays to the four winds, shorter between
        a = 2 * pi * k / 16
        far, wide = (.622, .055) if k % 4 == 0 else (.486, .040) if k % 2 == 0 else (.415, .026)
        with placed(turn=turned(0, 0, a)):
            plate("gold", [(.200, 0), (.318, -wide), (far, 0), (.318, 0)], .006, (0, 0, FLOOR + .0032), edge=0)
            plate("marble", [(.200, 0), (.318, 0), (far, 0), (.318, wide)], .006, (0, 0, FLOOR + .0032), edge=0)
    for k in range(48):                 # the marks on the rim
        a = 2 * pi * (k + .5) / 48
        with placed(turn=turned(0, 0, a)):
            box("gold", (.030 if k % 2 == 0 else .016, .005, .003), (.672, 0, FLOOR + .0008), edge=0)
    # the worn tongue to the south
    span = [-pi / 2 + .30 * (i / 8 - 1) for i in range(17)]
    outline = [(.722 * math.cos(a), .722 * math.sin(a)) for a in span] + [(.085, -.285), (0, -.300), (-.085, -.285)]
    plate("marble", outline, .012, (0, 0, FLOOR + .004), edge=.005)


def make():
    foot()
    halves()
    with moving("stars_ready", state="ready", states=STATES):
        stars("gold")
    with moving("stars_used", state="used"):
        stars("heart")
