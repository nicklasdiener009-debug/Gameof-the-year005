"""The bellows pump: two leather bellows that take turns, hung from the ends of a swinging beam, between two oak arches.

The way of the force: the drive shaft runs through from west to east at height 1.5, so that a row of pumps shares one. Its
pinion turns the large wheel, that a crank, whose pin swings the arm under the beam. The arm opens into an eye, through which
the shaft passes. The way of the water: from the south down the west pipe, through a valve into one bellows as it opens, out
through a second valve as it falls shut under its iron weight, up the east pipe with its round air vessel and out to the north.

The beam lies along y. Arches, bellows, wheel and crank are drawn as one sees them from the east, x along the beam to the
north, y to the west: inside `placed(turn=ACROSS)`.
"""
from hearth import drive
from hearth.drive import bent, hull
from parts.machine import shaft
from parts.pipe_1 import ROUND
from parts.shared import *

SHAFT, CRANK, BEAM = 1.5, 1.0, 1.80     # heights: drive shaft, crank, pivot of the beam
RATIO, THROW = 1 / 3, .135              # rounds of the crank for one of the shaft, length of the crank
HEAD, X = .58, .58                      # radius of the round heads of the beam, middle of a bellows
STILL, TOP = .470, 1.080                # faces of the boards that hold the leather, the upper one at mid stroke
SLAB = .140
ARCH, THICK, BAND, CLEAR, SPRING, SHARP = .470, .100, .110, 1.66, .600, .60
EYE = .114                              # half the width of the eye in the arm, through which the shaft runs
WHEEL = -.374                           # where wheel and pinion stand: so far east
MODULE = (SHAFT - CRANK) * 2 / 64
RISER, WIDE = .720, .105                # the upright pipes: how far west and east, their radius
SIDEWAYS = .30                          # and how far beside the middle, where the shaft runs
SPIN = ROUND                            # a lathe or wheel round y
ACROSS = turned(0, 0, pi / 2)


def make():
    ground()
    for s in (-1, 1):
        with placed(turn=ACROSS):
            arch(s)
        bellows(s)
        pipes(s)
    with placed(turn=ACROSS):
        ties()
    force()
    beam_()


def ground():
    """Nine slabs, the outer edge sloped."""
    lines = (-.97, -.36, .36, .97)
    d = random.Random(4)
    for i in range(3):
        for j in range(3):
            x0, x1, y0, y1 = lines[i] + .003, lines[i + 1] - .003, lines[j] + .003, lines[j + 1] - .003
            up = SLAB - d.uniform(0, .004)
            a, b, c, e = x0 + .03 * (i == 0), x1 - .03 * (i == 2), y0 + .03 * (j == 0), y1 - .03 * (j == 2)
            points = [(x0, y0, 0), (x1, y0, 0), (x1, y1, 0), (x0, y1, 0), (x0, y0, .095), (x1, y0, .095), (x1, y1, .095), (x0, y1, .095), (a, c, up), (b, c, up), (b, e, up), (a, e, up)]
            faces = [(0, 3, 2, 1), (8, 9, 10, 11)] + [(k * 4 + q, k * 4 + (q + 1) % 4, k * 4 + 4 + (q + 1) % 4, k * 4 + 4 + q) for k in range(2) for q in range(4)]
            finish(raw(points, faces), "stone_cut", None, .006, sharp=20)


def arch(s):
    """An oak arch of two curved timbers that meet in a crown block, in which the beam's axle lies."""
    y = s * ARCH
    clear, spring = CLEAR, SPRING - SLAB - .012
    line, w = pointed(clear, spring, 14, SHARP), clear / 2
    out = outward(line, BAND)
    half = len(line) // 2
    for t in (-1, 1):
        inner = [(-w, 0)] + line[:half + 1]
        outer = [(-w - BAND, 0)] + [p for p in out[:half + 1] if p[0] < -.002]
        crest = outer[-1][1] + (outer[-1][1] - outer[-2][1]) * (-.001 - outer[-1][0]) / (outer[-1][0] - outer[-2][0])
        inner[-1] = (-.001, inner[-1][1])
        shape = inner + [(-.001, crest)] + outer[::-1]
        shape = [(-t * x, z) for x, z in shape]
        plate("oak", shape if t > 0 else shape[::-1], THICK, (0, y, SLAB + .012), FRONT, edge=.007, grain=1)
        foot = t * (w + BAND / 2)
        box("iron_forged", (BAND + .05, THICK + .05, .014), (foot, y, SLAB + .007), edge=.003)
        band = rect(BAND, THICK)
        for z in (.190, .620):
            plate("iron_forged", outward_ring(band, .006), .034, (foot, y, z), holes=[band], edge=.002)
            for q in (-1, 1):
                nail((foot, y + q * (THICK / 2 + .006), z), (0, q, 0), .016)
                nail((foot + q * (BAND / 2 + .006), y, z), (q, 0, 0), .016)
    # crown block with carved shoulders, on it the bearing
    top, low = BEAM - .012, SLAB + .012 + tip(clear, spring, SHARP) + .035
    shape = [(.060, low), (.135, low + .035), (.150, low + .075), (.128, top - .045), (.105, top - .020), (.105, top), (.046, top)]
    hollow = [(.046 * math.cos(a), BEAM + .046 * math.sin(a)) for a in (-.26 - (pi - .52) * i / 12 for i in range(13))]
    plate("oak_dark", [(-.060, low)] + shape[:-1] + hollow + [(-x, z) for x, z in shape[-2:0:-1]], THICK + .034, (0, y, 0), FRONT, edge=.005)
    lathe("bronze", [(.030, -.078), (.0445, -.078), (.0445, .078), (.030, .078), (.030, -.078)], (0, y, BEAM), SPIN, sides=32)
    arc = lambda r: [(r * math.cos(a), BEAM + r * math.sin(a)) for a in (.12 + (pi - .24) * i / 14 for i in range(15))]
    plate("iron_forged", [(.100, top), (.100, top + .012)] + arc(.057) + [(-.100, top + .012), (-.100, top)] + arc(.0445)[::-1], .062, (0, y, 0), FRONT, edge=.002)
    for t in (-1, 1):
        bolt((t * .080, y, top + .012), None, .024)
        for z in (low + .045, low + .100):
            peg((t * .078, y + s * (THICK / 2 + .017), z), (0, s, 0), .011, .005)
    drive.oil_cup((0, y, BEAM + .057), 1.0)


def outward_ring(line, by):
    return [(x + math.copysign(by, x), y + math.copysign(by, y)) for x, y in line]


def ties():
    """Rails that hold the two arches together, and the cross beams with the bearings of the crank."""
    for t in (-1, 1):
        x = t * (CLEAR / 2 + BAND / 2)
        timber("oak", (x, -ARCH + THICK / 2, .285), (x, ARCH - THICK / 2, .285), .075, .100, .010, .06)
    wide = CLEAR / 2 - .035
    for s in (-1, 1):
        y = s * (ARCH + .002)
        timber("oak", (-wide, y, CRANK - .085), (wide, y, CRANK - .085), .086, .096, .011, .10)
        for t in (-1, 1):
            peg((t * (wide - .035), y + s * .043, CRANK - .085), (0, s, 0), .011, .006)
        # an open bearing on the beam
        arc = lambda r, a0, a1: [(r * math.cos(a), r * math.sin(a)) for a in (a0 + (a1 - a0) * i / 14 for i in range(15))]
        plate("iron_forged", [(-.092, -.037), (.092, -.037), (.092, -.024), (.058, -.018)] + arc(.052, 0, pi) + [(-.058, -.018), (-.092, -.024)], .066, (0, y, CRANK), FRONT, holes=[circle(.034, 32)], edge=.003)
        lathe("bronze", [(.0235, -.041), (.040, -.041), (.040, -.033), (.034, -.033), (.034, .033), (.040, .033), (.040, .041), (.0235, .041), (.0235, -.041)], (0, y, CRANK), SPIN, sides=28)
        for t in (-1, 1):
            bolt((t * .075, y, CRANK - .024), None, .020)
        drive.oil_cup((0, y, CRANK + .050), .8)
    # In each arch hangs a bearing of the shaft: a forged fork from the crown, its lower end tied to the cross beam.
    for y in (-ARCH, ARCH):
        for t in (-1, 1):
            sweep("iron_forged", bent([(t * .052, y, 1.640), (t * .101, y, 1.590), (t * .101, y, 1.415), (t * .165, y, 1.250), (t * .165, y, CRANK - .037)], .05, 6), rect(.040, .014), edge=.002)
            plate("iron_forged", rect(.056, .060), .010, (t * .165, y, CRANK - .032), edge=.002)
            for q in (-.020, .020):
                nail((t * .165, y + q, CRANK - .027), (0, 0, 1), .014)
            for z in (1.455, 1.545):
                rivet((t * .108, y, z), towards((t, 0, 0)), .010)
        plate("iron_forged", [(-.095, -.068), (.095, -.068), (.095, .068), (-.095, .068)], .056, (0, y, SHAFT), FRONT, holes=[circle(.057, 32)], edge=.006)
        lathe("bronze", [(.0455, -.048), (.066, -.048), (.066, -.029), (.057, -.029), (.057, .029), (.066, .029), (.066, .048), (.0455, .048), (.0455, -.048)], (0, y, SHAFT), SPIN, sides=32)
        drive.oil_cup((0, y, SHAFT + .068), .7)


def force():
    """Drive shaft with its pinion, wheel and crank."""
    with moving("shaft", (0, 0, SHAFT), spin="x", ratio=-1.0):
        shaft(1.0, (-ARCH, ARCH), close=(ARCH,))
        with placed(turn=ACROSS):
            gear("iron_forged", 16, MODULE, .052, (0, WHEEL, 0), SPIN, spokes=0, hub=.070, bore=.043)
            drive.wedge((.047, WHEEL + .040, 0), (0, 1, 0), (0, 0, 1), .060, .012, .009)
    with moving("crank", (0, 0, CRANK), spin="x", ratio=RATIO):
        with placed(turn=ACROSS):
            # The gap of the wheel stands over a tooth of the pinion.
            gear("iron_cast", 48, MODULE, .040, (0, WHEEL, 0), SPIN @ turned(0, 0, pi / 2), spokes=6, bore=.023, hub=.062, phase=pi / 48)
            for s in (-1, 1):
                a, b = sorted((s * .052, s * (ARCH + .062)))
                lathe("steel", [(0, a), (.023, a), (.023, b), (0, b)], (0, 0, 0), SPIN, sides=28, edge=.002)
                lathe("iron_forged", [(.022, s * (ARCH + .053) - .009), (.036, s * (ARCH + .053) - .009), (.036, s * (ARCH + .053) + .009), (.022, s * (ARCH + .053) + .009)], (0, 0, 0), SPIN, sides=24, edge=.002)
                plate("iron_forged", hull([(0, 0, .042), (0, THROW, .032), (0, -.055, .058)], 10), .020, (0, s * .055, 0), FRONT, edge=.003)
                lathe("iron_forged", [(.014, -.002), (.026, -.002), (.026, .008), (.020, .014), (.014, .014)], (0, s * .065, THROW), towards((0, s, 0)), sides=20)
            rod("steel", (0, -.074, THROW), (0, .074, THROW), .0145)
            lathe("bronze", [(.0145, -.024), (.0225, -.024), (.0225, .024), (.0145, .024), (.0145, -.024)], (0, 0, THROW), SPIN, sides=24)


def beam_():
    """The swinging beam of oak with round heads, and the slotted arm below it."""
    with moving("beam", (0, 0, BEAM), swings="beam"):
        with placed(turn=ACROSS):
            line = [(-.45, -.045), (-.20, -.072), (.20, -.072), (.45, -.045), (.45, .045), (.20, .080), (-.20, .080), (-.45, .045)]
            plate("oak", line, .086, turn=FRONT, holes=[circle(.034, 24)], edge=.007, grain=1)
            rod("steel", (0, -ARCH - .092, 0), (0, ARCH + .092, 0), .030, 32)
            for s in (-1, 1):
                lathe("iron_forged", [(.029, s * (ARCH + .089) - .010), (.046, s * (ARCH + .089) - .010), (.046, s * (ARCH + .089) + .010), (.029, s * (ARCH + .089) + .010)], (0, 0, 0), SPIN, sides=24, edge=.002)
                plate("iron_forged", hull([(-.135, 0, .030), (0, 0, .066), (.135, 0, .030)], 10), .010, (0, s * .048, 0), FRONT, holes=[circle(.030, 24)], edge=.002)
                for x in (-.135, .135):
                    bolt((x, s * .053, 0), towards((0, s, 0)), .022)
                lathe("bronze", [(.030, .0), (.043, .0), (.043, .018), (.036, .024), (.030, .024)], (0, s * .053, 0), towards((0, s, 0)), sides=28)
            # round heads: a felloe of oak, let into the beam, with an iron tyre on which the strap lies
            for t in (-1, 1):
                low, high = -.40, .30
                edge_ = [((HEAD - .012) * math.cos(a), (HEAD - .012) * math.sin(a)) for a in (low + (high - low) * i / 16 for i in range(17))]
                back = [((HEAD - .105 + .030 * abs(2 * i / 10 - 1)) * math.cos(a), (HEAD - .105 + .030 * abs(2 * i / 10 - 1)) * math.sin(a)) for i in range(11) for a in (high + (low - high) * i / 10,)]
                shape = [(t * x, z) for x, z in edge_ + back]
                plate("oak_dark", shape if t > 0 else shape[::-1], .100, turn=FRONT, edge=.005, grain=2)
                tyre = [(t * (HEAD - .009) * math.cos(a), 0, (HEAD - .009) * math.sin(a)) for a in (low + .01 + (high - low - .02) * i / 16 for i in range(17))]
                sweep("iron_forged", tyre, rect(.100, .006), edge=.0015)
                strap = [(t * (HEAD - .003) * math.cos(a), 0, (HEAD - .003) * math.sin(a)) for a in (-.17 + (high - .06 + .17) * i / 16 for i in range(17))]
                sweep("leather", strap, rect(.066, .006), edge=.0015)
                for a in (high - .10, high - .16):
                    for y in (-.018, .018):
                        way = V((t * math.cos(a), 0, math.sin(a)))
                        rivet(V((0, y, 0)) + way * HEAD, towards(way), .008, "bronze")
                for s in (-1, 1):
                    sweep("iron_forged", bent([(t * .30, s * .048, .0), (t * .455, s * .048, 0), (t * .53, s * .056, .10)], .06, 5), rect(.007, .026), edge=.0015)
                    sweep("iron_forged", bent([(t * .40, s * .0485, .0), (t * .455, s * .0485, 0), (t * .515, s * .056, -.14)], .06, 5), rect(.007, .026), edge=.0015)
                    rivet((t * .33, s * .052, 0), towards((0, s, 0)), .010)
            # the arm: its two branches make an eye round the drive shaft, below it a slot for the crank pin, its end a drop
            r0, r1, eye = BEAM - CRANK - THROW - .034, BEAM - CRANK + THROW + .034, BEAM - SHAFT
            bow = [(EYE * math.cos(a) ** .8, -eye + .165 * math.sin(a)) for a in (pi / 2 * (2 * i / 16 - 1) for i in range(1, 16))]
            side = [(.028, -r0 + .06)] + outward(bow, -.027) + [(.026, -.105), (.026, -.060)]
            side = [(.010, -r1 - .050), (.030, -r1 - .030), (.043, -r1), (.043, -r0)] + side
            slot = [(-.0235, -r1), (.0235, -r1), (.0235, -r0), (.012, -r0 + .018), (0, -r0 + .024), (-.012, -r0 + .018), (-.0235, -r0)]
            hole = [(0, -eye - .165)] + bow + [(0, -eye + .165)] + [(-x, z) for x, z in bow[::-1]]
            plate("iron_forged", [(0, -r1 - .085)] + side + [(-x, z) for x, z in side[::-1]], .030, turn=FRONT, holes=[slot, hole], edge=.003)
            plate("iron_forged", [(-.075, -.052), (.075, -.052), (.075, .008), (-.075, .008)], .108, (0, 0, -.070), FRONT, holes=[[(-.060, -.030), (.060, -.030), (.060, .001), (-.060, .001)]], edge=.003)


def bellows(s):
    """One bellows with its bowl below and what sits on its moving board; s: north or south."""
    name, seam = "north" if s > 0 else "south", pi - .5 * s
    with placed((0, s * X, 0)):
        drive.board(STILL, 1, seam)
        # copper bowl under the board, on an iron ring with three feet
        lathe("copper_old", [(.060, .222), (.120, .226), (.180, .246), (.232, .290), (.262, .350), (.270, .420), (.284, .426), (.284, .434), (.060, .434)], sides=48)
        tube("iron_forged", (0, 0, .404), (0, 0, .434), .312, .272, 48, .003)
        for k in range(4):
            a = pi / 4 + pi / 2 * k
            way = V((math.cos(a), math.sin(a), 0))
            sweep("iron_forged", bent([way * .292 + V((0, 0, .420)), way * .312 + V((0, 0, .32)), way * .285 + V((0, 0, .230)), way * .318 + V((0, 0, SLAB + .004))], .08, 6), rect(.030, .016), edge=.002)
            box("iron_forged", (.062, .046, .009), way * .322 + V((0, 0, SLAB + .0045)), turned(0, 0, a), edge=.002)
        with moving(f"{name}_pleats", (0, 0, STILL), swings=1, side=s, length=TOP - STILL):
            drive.leather(TOP - STILL, seam, 5 + s, folds=6)
        with moving(f"{name}_plate", (0, 0, TOP), swings="plate", side=s):
            drive.board(0, -1, seam)
            # iron weight in two halves, that presses the water out
            for a in (0, pi):
                lathe("iron_cast", [(.110, .034), (.262, .034), (.270, .042), (.270, .072), (.255, .088), (.125, .088), (.110, .076), (.110, .034)], turn=turned(0, 0, a + pi / 2), sides=28, start=.02, end=pi - .02, edge=.003)
            # cross of straps with an eye in the middle, the strap's shackle
            for q in range(2):
                half = [(0, -.036), (.060, -.028), (.105, -.016), (.250, -.014), (.285, -.024), (.318, -.018), (.328, 0)]
                side = half + [(x, -y) for x, y in half[-2:0:-1]]
                side = side + [(-x, -y) for x, y in side]
                plate("iron_forged", flat(side), .010, (0, 0, .093 + q * .010), turned(0, 0, pi / 2 * q + pi / 4), edge=.002)
                for t in (-1, 1):
                    bolt(tuple(turned(0, 0, pi / 2 * q + pi / 4) @ V((t * .190, 0, .098 + q * .010))), None, .022)
            for x in (-.044, .044):
                plate("iron_forged", hull([(-.018, .112, .010), (.018, .112, .010), (0, .160, .022)], 8), .012, (x, 0, 0), SIDE, edge=.002)
            rod("steel", (-.062, 0, .160), (.062, 0, .160), .0095)
            for x in (-.060, .060):
                rivet((x, 0, .160), towards((x, 0, 0)), .015)
        # The strap: it hangs from the head and gets shorter and longer. Its middle lies where it leaves the head.
        long = BEAM - TOP - .150
        with moving(f"{name}_strap", (0, s * (HEAD - .003 - X), BEAM), turned(pi, 0, 0), swings=-1, side=s, length=long):
            box("leather", (.066, .006, long), (0, 0, long / 2), edge=.0015)


def way(s):
    """The corners of the thick pipe: up beside the arch, across over its back, out through the opening."""
    x, y = s * RISER, s * SIDEWAYS
    return [(x, y, .215), (x, y, 1.900), (0, s * .690, 2.5), (0, s * .905, 2.5)]


def pipes(s):
    """South (-1): down in the west, and in to the bellows. North (1): out of them and up in the east. The two are alike but
    for the air vessel."""
    x, y = s * RISER, s * SIDEWAYS
    sweep("copper_old", bent(way(s), .170, 11), circle(WIDE, 40))
    cone = [(WIDE - .004, .860), (WIDE + .001, .866), (.120, .885), (.170, .925), (.197, .950), (.200, .960), (.200, .9965), (.188, .9965), (.186, .955), (.160, .932), (.110, .893), (.100, .880)]
    ring = [(.199, .955), (.224, .955), (.228, .960), (.228, .992), (.224, .9965), (.199, .9965)]
    seal = [(.199, .9965), (.221, .9965), (.221, 1.0), (.190, 1.0)]
    for surface, line in (("copper_old", cone), ("iron_forged", ring), ("leather", seal)):
        lathe(surface, line if s > 0 else [(r, -q) for r, q in line[::-1]], (0, 0, 2.5), SPIN, sides=48)
    # drawn rings where the lengths of the pipe are soldered together
    low, high = V(way(s)[1]), V(way(s)[2])
    over = (high - low).normalized()
    for a, d in (((x, y, .470), (0, 0, 1)), ((x, y, 1.420), (0, 0, 1)), (low + (high - low) * .62, over), ((0, s * .870, 2.5), (0, 1, 0))):
        lathe("bronze", [(WIDE - .002, -.017), (WIDE + .007, -.015), (WIDE + .010, -.006), (WIDE + .010, .006), (WIDE + .007, .015), (WIDE - .002, .017)], a, towards(d), sides=40)
    prop(s, low + (high - low) * (1 - ARCH / RISER), over)
    # foot of the pipe: a cast sump on the stone
    lathe("bronze", [(.150, SLAB), (.150, SLAB + .012), (.140, SLAB + .020), (.128, SLAB + .040), (.124, SLAB + .120), (.130, .300), (.130, .345), (.118, .362), (WIDE - .001, .366)], (x, y, 0), sides=40)
    for k in range(6):
        a = pi / 3 * k + .3
        bolt((x + .139 * math.cos(a), y + .139 * math.sin(a), SLAB + .014), None, .016)
    if s > 0:                                                    # the air vessel evens out the strokes
        lathe("copper_old", [(WIDE - .001, .600), (.118, .606), (.150, .640), (.174, .700), (.184, .775), (.184, .915), (.174, .990), (.150, 1.050), (.118, 1.084), (WIDE - .001, 1.090)], (x, y, 0), sides=48)
        for z in (.775, .915):
            lathe("iron_forged", [(.183, z - .014), (.190, z - .013), (.190, z + .013), (.183, z + .014)], (x, y, 0), sides=48)
    # holdfast to the arch
    lathe("iron_forged", [(WIDE - .001, -.016), (WIDE + .008, -.015), (WIDE + .008, .015), (WIDE - .001, .016)], (x, y, 1.300), sides=40)
    sweep("iron_forged", bent([(x, y + s * (WIDE + .004), 1.300), (x, y + s * .20, 1.300), (s * (ARCH + .055), s * .62, 1.300)], .05, 5), rect(.030, .010), edge=.002)
    # two pipes to the bellows, each with its valve
    for t in (-1, 1):
        post = V((s * .385, t * .610, 0))
        line = bent([(s * .200, t * X, .300), post + V((0, 0, .300)), (x, t * .610, .300), (x, y, .300)], .10, 7) if s != t else \
            bent([(s * .200, t * X, .300), post + V((0, 0, .300)), (s * .600, t * .610, .300), (x, y + t * .05, .300)], .07, 7)
        sweep("copper_old", line, circle(.052, 28))
        lathe("bronze", [(.060, SLAB), (.066, SLAB + .010), (.048, SLAB + .030), (.048, .215), (.086, .232), (.090, .245), (.090, .355), (.098, .358), (.098, .376), (.084, .380), (.070, .392), (.040, .402), (.018, .405), (.014, .420), (0, .422)], post, sides=32)
        for k in range(4):
            a = pi / 4 + pi / 2 * k
            bolt(post + V((.086 * math.cos(a), .086 * math.sin(a), .376)), None, .013)


def back_of_arch(y):
    """Height of the outer edge of an arch at this distance from its middle."""
    r = CLEAR * SHARP
    return SPRING + math.sqrt((r + BAND) ** 2 - (abs(y) + r - CLEAR / 2) ** 2)


def prop(s, middle, over):
    """The pipe's weight goes down into the arch: a collar on the pipe, below it two legs that stand on the arch's back."""
    x = s * ARCH
    lathe("iron_forged", [(WIDE - .001, -.022), (WIDE + .009, -.021), (WIDE + .009, .021), (WIDE - .001, .022)], middle, towards(over), sides=40)
    low = middle.z - (WIDE + .006) / math.sqrt(1 - over.z ** 2)         # underside of the leaning pipe
    for t in (-1, 1):
        y = middle.y + t * .125
        foot = back_of_arch(y)
        lean = math.atan2(back_of_arch(y + .01) - back_of_arch(y - .01), .02)
        sweep("iron_forged", bent([(x, middle.y + t * .012, low + .012), (x, middle.y + t * .020, low - .060), (x, y, foot + .16), (x, y, foot + .004)], .07, 6), rect(.026, .018), edge=.003)
        plate("iron_forged", rect(.062, .084), .010, (x, y, foot + .004), turned(lean, 0, 0), edge=.002)
        for q in (-.028, .028):
            nail(V((x, y, foot + .009)) + turned(lean, 0, 0) @ V((0, q, 0)), turned(lean, 0, 0) @ V((0, 0, 1)), .014)
    lathe("iron_forged", [(.022, -.014), (.030, -.012), (.030, .012), (.022, .014)], (x, middle.y, low - .050), sides=20)
