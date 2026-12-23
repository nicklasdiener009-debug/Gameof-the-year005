"""The boiler house: an oak frame, open on all sides, under a steep slate roof, and beside it the brick stack with its
pointed crown.
"""
from hearth import frame
from power.common import ridge, tiles

from .boiler import Y
from .shapes import *

PX, Y0, Y1 = 2.0, -10.45, -5.65         # the posts
PLATE = 5.08                            # middle of the wall plates
SLOPE = math.radians(48)
EAVE, RIDGE = 2.60, 7.72                # half width at the eaves, top of the rafters at the ridge
VERGE = (-10.98, -5.46)
STACK = (3.55, Y)


def make():
    posts()
    roof()
    stack_()
    lamp()
    lean(.036)


def posts():
    for x in (-PX, PX):
        for y in (Y0, Y1):
            stack("stone_cut", [(0, 0), (0, .22), (.05, .30), (.05, .36), (.08, .40)], .46, .46, (x, y, 0), edge=.012)
            frame.timber("oak", (x, y, .40), (x, y, PLATE - .11), .20, .20, ((.95, 2.55), (2.75, 3.75)), .024)
            with placed((0, 0, .40)):
                shoe(x, y, .20, .20, 0, .20, .009)
            drive.band(.20, .20, .05, (x, y, 3.08), .009)
            inward = 1 if y == Y0 else -1
            frame.brace((x, y + inward * .10, PLATE - 1.08), (0, inward, 0), PLATE - .11, 1.0, .11, .085, 1.45)
            frame.brace((x - math.copysign(.10, x), y, PLATE - 1.08), (-math.copysign(1, x), 0, 0), PLATE - .11, 1.0, .11, .085, 1.45)
        frame.carved((x, VERGE[0] + .10, PLATE), (x, VERGE[1] - .06, PLATE), .18, .22, (True, False))
    for y in (Y0, Y1):
        frame.timber("oak", (-PX + .09, y, PLATE + .02), (PX - .09, y, PLATE + .02), .16, .18, ((.95, 2.87),), .020)
        for t in (-1, 1):                   # its tenon comes through the plate, held by a wedge
            drive.wedge((t * (PX + .125), y, PLATE + .01), (0, 0, -1), (1, 0, 0), .20, .045, .022, "oak_dark")
            box("oak", (.10, .06, .11), (t * (PX + .13), y + .055, PLATE + .01), edge=.006, rounds=1)
            box("oak", (.10, .06, .11), (t * (PX + .13), y - .055, PLATE + .01), edge=.006, rounds=1)


def roof():
    sin, cos = math.sin(SLOPE), math.cos(SLOPE)
    line = lambda x, down=0: (x, RIDGE - x * math.tan(SLOPE) - down / cos)
    # rafters, the end pairs with a collar and a pointed arch between them
    ys = [VERGE[0] + .10 + (VERGE[1] - VERGE[0] - .20) * i / 6 for i in range(7)]
    for i, y in enumerate(ys):
        for t in (-1, 1):
            a, b = line(EAVE - .02, .075), line(.045, .075)
            timber("oak", (t * a[0], y, a[1]), (t * b[0], y, b[1]), .10 if 0 < i < 6 else .085, .13, .010, .12)
        z = 6.42
        half = (RIDGE - z) / math.tan(SLOPE) - .10
        if i in (0, 3, 6):
            timber("oak", (-half, y, z), (half, y, z), .075, .13, .010, .10)
    timber("oak", (0, VERGE[0] + .04, RIDGE - .20), (0, VERGE[1] - .04, RIDGE - .20), .075, .20, .010, .10)
    for y in (ys[0], ys[-1]):               # king post and two curved struts
        timber("oak", (0, y, PLATE + .11), (0, y, RIDGE - .22), .13, .10, .014, .12)
        for t in (-1, 1):
            r = 1.55
            pts = []
            for i in range(11):
                a = math.radians(4 + 62 * i / 10)
                pts.append((t * (r + .065 - r * math.cos(a)), PLATE + .16 + r * math.sin(a) * .82))
            inner = [(x + t * .0, z) for x, z in pts]
            rim_ = [(x + t * .075 * math.sin(math.radians(30 + 5 * i)), z - .075 * math.cos(math.radians(80 - 5 * i))) for i, (x, z) in enumerate(pts)]
            shape = flat(inner + rim_[::-1])
            plate("oak", shape if area(shape) > 0 else shape[::-1], .055, (0, y, 0), FRONT, edge=.005, rounds=1)
    # each face: boards, slates; ridge and barge boards
    long = VERGE[1] - VERGE[0]
    up_ = EAVE / cos
    for t in (-1, 1):
        n = V((t * sin, 0, cos))
        up = V((-t * cos, 0, sin))
        along = up.cross(n)
        foot = V((t * EAVE, (VERGE[0] + VERGE[1]) / 2, line(EAVE)[1]))
        turn = fit(along, up, n)
        with placed(foot, turn):
            for k in range(5):
                w = up_ / 5
                box("oak_dark", (long - .02, w - .008, .022), (0, w * (k + .5), .011), edge=0)
            tiles("slate", [(-long / 2, -.05), (long / 2, -.05), (long / 2, up_ - .02), (-long / 2, up_ - .02)], .34, .27, .46, .014, (0, 0, .030), tail="point")
        for y in (VERGE[0] - .012, VERGE[1] + .012):        # barge boards with a carved foot
            a, b = line(EAVE + .05, -.055), line(.0, -.055)
            low, low2 = line(EAVE + .05, .15), line(0, .15)
            shape = [(b[0], b[1]), (low2[0], low2[1]), (EAVE - .30, line(EAVE - .30, .15)[1]), (EAVE - .24, line(EAVE - .24, .22)[1]), (EAVE - .10, line(EAVE - .10, .24)[1]), (EAVE + .02, line(EAVE + .02, .18)[1]), (EAVE + .05, line(EAVE + .05, .08)[1]), a]
            shape = [(t * x, z) for x, z in shape]
            plate("oak_dark", shape if area(shape) > 0 else shape[::-1], .034, (0, y, 0), FRONT, edge=.005, rounds=1)
    ridge((0, VERGE[0] - .02, RIDGE + .075), (0, VERGE[1] + .02, RIDGE + .075), (sin, 0, cos), (-sin, 0, cos), wing=.14, each=.60)
    y = VERGE[0] - .02                      # a forged finial over the southern gable
    lathe("iron_forged", [(.0, RIDGE + .05), (.040, RIDGE + .06), (.040, RIDGE + .14), (.022, RIDGE + .18), (.020, RIDGE + .34), (.050, RIDGE + .38), (.056, RIDGE + .42), (.045, RIDGE + .46), (.018, RIDGE + .50), (.012, RIDGE + .72), (0, RIDGE + .86)], (0, y, 0), sides=16)


def stack_():
    x, y = STACK
    half, low, high = .76, .42, 5.10
    r0, r1, top = .70, .47, 15.55
    with placed((x, y, 0)):
        stack("stone_cut", [(0, 0), (0, .26), (.08, .36), (.08, .42)], 2 * half + .30, 2 * half + .30, edge=.014)
        for k in range(4):                  # four brick faces between dressed corners, each with a blind window
            with placed(turn=turned(0, 0, pi / 2 * k)):
                plate("brick_laid", [(-half + .16, low), (half - .16, low), (half - .16, high), (-half + .16, high)], .10, (0, -half + .07, 0), FRONT, edge=0, grain=1)
                pointed_frame("stone_cut", .62, 1.55, .12, .10, (0, -half + .01, 2.60), FRONT, steps=8, edge=.010, rounds=1)
                box("stone_cut", (1.02, .16, .10), (0, -half + .0, 2.55), edge=.012, rounds=1)
                rows = 8
                for i in range(rows):
                    z = low + (high - low) * (i + .5) / rows
                    a = .30 if i % 2 else .22
                    plate("stone_cut", [(-half, -half), (-half + a, -half), (-half + a, -half + .16), (-half + .16, -half + .16), (-half + .16, -half + (.52 - a)), (-half, -half + (.52 - a))], (high - low) / rows - .006, (0, 0, z), edge=.009, rounds=1)
        eight = turned(0, 0, pi / 8)
        stack("stone_cut", [(.05, high), (-.05, high + .09), (-.05, high + .17), (0, high + .20)], 2 * half, 2 * half, edge=.010)
        # sloping cap from square to eight sides
        q = [(-half, -half), (half, -half), (half, half), (-half, half)]
        z0, z1 = high + .20, high + .78
        c8 = [(r0 * 1.04 * math.cos(pi / 8 + pi / 4 * i), r0 * 1.04 * math.sin(pi / 8 + pi / 4 * i)) for i in range(8)]
        low8 = []
        for i in range(8):
            a = pi / 8 + pi / 4 * i
            cx, cy = math.cos(a), math.sin(a)
            m = max(abs(cx), abs(cy))
            low8.append((half * .985 * (1 if abs(cx) == m else abs(cx) / m * 2.05) * math.copysign(1, cx), half * .985 * (1 if abs(cy) == m else abs(cy) / m * 2.05) * math.copysign(1, cy)))
        points = [(px, py, z0) for px, py in low8] + [(px, py, z1) for px, py in c8]
        finish(raw(points, [tuple(range(7, -1, -1)), tuple(range(8, 16))] + [(i, (i + 1) % 8, (i + 1) % 8 + 8, i + 8) for i in range(8)]), "stone_cut", None, .010, rounds=1, sharp=15)
        radius = lambda z: r0 + (r1 - r0) * (z - z1) / (top - z1)
        lathe("brick_laid", [(r0, z1), (r1, top)], turn=eight, sides=8)
        for z in (z1 + .02, 8.0, 10.1, 12.2, 14.2):         # iron bands, drawn tight with a wedge
            r = radius(z)
            lathe("iron_forged", [(r - .01, z - .05), (r + .016, z - .048), (r + .015, z + .048), (r - .01, z + .05)], turn=eight, sides=8, edge=.003, rounds=1)
            box("iron_forged", (.05, .15, .13), (-r * .924 - .025, 0, z), edge=.005, rounds=1)
        # crown: a moulded ring, eight little arches, a pointed cap
        lathe("stone_cut", [(r1 - .02, top - .16), (r1 + .02, top - .16), (r1 + .05, top - .10), (r1 + .05, top - .06), (r1 + .02, top), (r1 + .17, top + .16), (r1 + .17, top + .26), (r1 + .10, top + .30), (.34, top + .30)], turn=eight, sides=8, edge=.010, rounds=1)
        z = top + .30
        r = r1 + .06
        side = 2 * r * math.sin(pi / 8)
        for i in range(8):
            with placed(turn=turned(0, 0, pi / 4 * i)):
                pointed_frame("stone_cut", side - .13, .40, .060, .10, (0, -r * math.cos(pi / 8) + .05, z), FRONT, steps=6, edge=.007, rounds=1)
                gable = [(-side / 2, .66), (side / 2, .66), (0, 1.06)]
                plate("stone_cut", [(-side / 2 + .002, .60), (side / 2 - .002, .60), (0, 1.02)], .10, (0, -r * math.cos(pi / 8) + .05, z), FRONT, edge=.007, rounds=1)
        for i in range(8):
            a = pi / 8 + pi / 4 * i
            lathe("stone_cut", [(.055, 0), (.055, .05), (.035, .08), (.035, .66), (.055, .70), (.055, .74), (.012, .98), (.0, 1.0)], (r * math.cos(a), r * math.sin(a), z), sides=8)
        lathe("iron_forged", [(r - .02, z + .70), (r - .14, z + .92), (.20, z + 1.40), (.075, z + 1.80), (.05, z + 1.86), (0, z + 1.86)], turn=eight, sides=8, edge=.004, rounds=1)
        end = 18.0 - (z + 1.84)
        lathe("bronze", [(.05, 0), (.07, .02), (.075, .06), (.045, .10), (.022, .13), (.020, end * .55), (.045, end * .62), (.045, end * .68), (.012, end * .78), (0, end - .002)], (0, 0, z + 1.84), sides=14)
        lathe("slate", [(.40, z + .02), (0, z + .02)], turn=eight, sides=8)
    mark("smoke_1", (x, y, z + .55))


def lamp():
    """A lantern under the southern tie beam lights the belt's end."""
    x, y, z = 0, Y0, PLATE - .08
    with placed((x, y, z - .74)):
        rod("iron_forged", (0, 0, .36), (0, 0, .72), .008, 8, edge=0)
        lathe("iron_forged", [(.145, .20), (.150, .215), (.030, .33), (.018, .34), (.018, .37), (0, .38)], turn=turned(0, 0, pi / 6), sides=6)
        lathe("iron_forged", [(0, -.10), (.11, -.10), (.125, -.085), (.125, -.07), (0, -.07)], turn=turned(0, 0, pi / 6), sides=6)
        lathe("hot", [(0, -.06), (.026, -.05), (.026, .06), (0, .12)], sides=10)
        for i in range(6):
            a = pi / 3 * i + pi / 6
            rod("iron_forged", (.112 * math.cos(a), .112 * math.sin(a), -.08), (.128 * math.cos(a), .128 * math.sin(a), .215), .007, 6, edge=0)
        mark("light_1", (0, 0, .03))
