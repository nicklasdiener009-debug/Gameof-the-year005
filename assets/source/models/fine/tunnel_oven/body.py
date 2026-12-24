"""The Tunnel Oven, 7 x 18 m, 7 high, stage 2. x east, y north, z up.

Both belts end in the charging hall in the south, on a table of rollers that brings the goods to the middle and on into the
mouth. The tunnel is a pointed vault of brick on a stone foot, held by iron buckstays, with three fire boxes and a row of spy
holes on each flank. In the north the goods cool on open rollers before the belt takes them. Tar runs off through a copper pipe.
Drive: a stub shaft on each side, geared 24 to 36 down to one shaft that passes under the rollers and turns them.
States: `cold`, `warm`, `hot`: the glow in the mouths, spy holes and fire boxes, and the needle of the heat gauge.
"""
from blast_works.thrift import diet
from parts.house import barrel, brace, gable_roof, paving, post, tie, truss
from parts.machine import *
from power.common import pipe, pipe_end

STATES = {"cold": "iron_forged", "warm": "hot_red", "hot": "hot"}
SAME = {"steel": "iron_forged", "iron_cast": "iron_forged", "leather": "oak", "oak_dark": "oak", "brass": "bronze", "copper_old": "bronze",
        "copper": "bronze", "brick_fire": "brick_laid", "fire": "hot", "rope": "oak"}
W, SPRING, SHARP = 1.5, 1.55, .62           # of the vault outside: half its width, where it begins, how steep
IN = 2.1                                    # clear width inside
LONG = 5.6                                  # half the tunnel
TOP = tip(2 * W, SPRING, SHARP)
STAYS = [s * (.55 + 1.1 * i) for i in range(5) for s in (-1, 1)]
FIRES, SPY = (-4.4, -2.2, 2.2), (-4.4, -3.3, -2.2, 2.2, 3.3)
HALL, SPAN, EAVES, PITCH = -7.45, 2.3, 3.05, 38
CHIMNEY = 4.4
DIAL = V((-3.12, -3.3, 3.05))
MOD, MAIN, LOWER, GEARS = .03, 24, 36, 2.28
LOW = SHAFT - MOD * (MAIN + LOWER) / 2


def flank(z):
    """Half the outer width of the tunnel at height z."""
    r = 2 * W * SHARP
    return W if z < SPRING else W - r + math.sqrt(r * r - (z - SPRING) ** 2)


def vault():
    for s in (-1, 1):
        with placed((s * (W - .22), 0, 0), turned(0, 0, pi / 2)):
            flat_wall("stone_cut", 2 * LONG, .72, .54, .24, .66, edge=.014)
            box("stone_cut", (2 * LONG, .60, .08), (0, 0, .76), edge=.014)
            flat_wall("brick_laid", 2 * LONG, SPRING - .80, .44, .10, .32, (0, 0, .80))
    n = 24
    for i in range(n):          # rings of the vault, every other one stands out a little
        wide = 2 * LONG / n
        y = -LONG + (i + .5) * wide
        line = [(x, y, z) for x, z in outward(pointed(2 * W, SPRING, 10, SHARP), .018 * (i % 2) - .15)]
        sweep("brick_laid", line, rect(.30, wide - .008), edge=.010)
    for y in STAYS:             # buckstays, their feet in stone, a tie rod over the back
        for s in (-1, 1):
            beam("iron_forged", (s * (W + .115), y, 0), (s * (W + .115), y, 2.25), .10, .11, edge=.008)
            box("stone_cut", (.26, .36, .20), (s * (W + .16), y, .10), edge=.02)
            box("iron_forged", (.13, .20, .06), (s * (W + .115), y, 1.40), edge=.006)
            nut((s * (W + .17), y, 2.10), towards((s, 0, 0)), .045)
            rod("iron_forged", (s * (W + .115), y, 2.10), (s * (flank(2.10) - .02), y, 2.10), .024, sides=10)
        line = [(x, y, z) for x, z in outward(pointed(2 * W, SPRING, 12, SHARP), .045)]
        sweep("iron_forged", [(-W - .115, y, SPRING - .1)] + line + [(W + .115, y, SPRING - .1)], rect(.05, .09), edge=.006)
        nut((0, y, TOP + .055), None, .045)


def portals():
    for s in (-1, 1):
        with placed((0, s * (LONG + .20), 0), turned(0, 0, 0 if s < 0 else pi)):
            for x in (-1.36, 1.36):
                for k in range(6):
                    box("stone_cut", (.60 - .03 * (k % 2), .52, SPRING / 6 - .006), (x, 0, SPRING / 6 * (k + .5)), edge=.02)
                box("stone_cut", (.66, .58, .14), (x, 0, SPRING + .07), edge=.025)
                lathe("stone_cut", [(.30, SPRING + .14), (.27, 2.35), (.34, 2.42), (.34, 2.50), (.27, 2.55), (.03, 3.25), (.08, 3.32), (.06, 3.40), (0, 3.46)], (x, 0, 0), turned(0, 0, pi / 4), sides=4, edge=.012)
            pointed_stones("stone_cut", IN, SPRING, .42, .46, stones=9, sharp=SHARP, edge=.018)
            box("stone_cut", (.26, .54, .52), (0, 0, tip(IN, SPRING, SHARP) + .24), edge=.025)
            plate("iron_forged", [(-IN / 2 + .02, 1.56)] + pointed(IN - .04, 1.57, 10, SHARP) + [(IN / 2 - .02, 1.56)], .035, (0, .12, 0), X90, edge=.004)
            for z, half in ((1.63, 1.0), (2.05, .86)):
                box("iron_forged", (2 * half, .035, .07), (0, .087, z), edge=.005)
                for q in (-.8, -.4, 0, .4, .8):
                    rivet((q * half, .070, z), towards((0, -1, 0)), .020)
            for q in (-.62, .62):           # chains that hold the door
                tube("iron_forged", (q - .03, .06, 2.16), (q + .03, .06, 2.16), .045, .026, sides=16)
            box("stone_cut", (2.1, .50, .74), (0, .02, .37), edge=.02)


def rollers():
    """All turn the same way as seen from the goods: to the middle on the cross table, north on the rest."""
    def one(name, place, along, half, ratio):
        with moving(name, place, spin=along, ratio=ratio):
            a, b = ((-half, 0, 0), (half, 0, 0)) if along == "x" else ((0, -half, 0), (0, half, 0))
            rod("iron_forged", a, b, .058, sides=14)
            for q in (-.7, .7):
                c = V(a) * q
                d = V((.035, 0, 0)) if along == "x" else V((0, .035, 0))
                rod("bronze", c - d, c + d, .062, sides=8, edge=.004)       # an eight-sided ring shows the turning
    ways = [-7.44 + .20 * k for k in range(9)] + [LONG - .55 + .20 * k for k in range(15)]
    ways = [y for y in ways if y < 7.66]
    for k, y in enumerate(ways):
        one(f"roller_{k + 1}", (0, y, .935), "x", .52, -2)
    for s in (-1, 1):
        for k in range(8):
            one(f"cross_{'w' if s < 0 else 'e'}_{k + 1}", (s * (.80 + .235 * k), -7.10, .935), "y", .425, -2 * s)
    # frames that carry them
    for x in (-.60, .60):
        for y0, y1 in ((-6.62, -LONG - .48), (LONG + .48, 7.68)):
            beam("oak", (x, y0, .88), (x, y1, .88), .09, .20, edge=.008)
        for y in (6.35, 7.60):
            beam("oak", (x, y, .04), (x, y, .78), .12, edge=.010)
    for y in (6.35, 7.60):
        beam("oak", (-.60, y, .36), (.60, y, .36), .07, .12, edge=.006)
    for s in (-1, 1):
        for y in (-7.56, -6.64):
            beam("oak", (s * .60, y, .88), (s * 2.56, y, .88), .09, .20, edge=.008)
        beam("oak", (s * 2.56, -7.60, .88), (s * 2.56, -6.60, .88), .09, .20, edge=.008)
        for x in (.66, 2.50):
            for y in (-7.52, -6.68):
                beam("oak", (s * x, y, .04), (s * x, y, .78), .12, edge=.010)
            beam("oak", (s * x, -7.52, .36), (s * x, -6.68, .36), .07, .12, edge=.006)
    beam("oak", (-.60, -7.56, .88), (.60, -7.56, .88), .09, .20, edge=.008)
    for y in (6.05, 6.95):      # hoops over the cooling goods, a lamp hook on the first
        sweep("iron_forged", [(x, y, z) for x, z in [(-.70, .86), (-.70, 1.7)] + pointed(1.40, 1.75, 8, .7) + [(.70, 1.7), (.70, .86)]], rect(.05, .03), edge=.004)
    beam("iron_forged", (0, 6.05, tip(1.40, 1.75, .7)), (0, 6.95, tip(1.40, 1.75, .7)), .035, .05)


def fires():
    """Fire boxes: an arch of brick with a grate and an iron door that stands open, a flue up into the wall."""
    for i, (s, y) in enumerate((s, y) for s in (-1, 1) for y in FIRES):
        with placed((s * (W + .16), y, 0), turned(0, 0, s * pi / 2)):
            for x in (-.35, .35):
                flat_wall("brick_laid", .16, .62, .42, .103, .16, (x, .0, 0), edge=.008)
            pointed_stones("brick_laid", .54, .62, .17, .42, stones=5, edge=.008)
            box("stone_cut", (.90, .50, .06), (0, 0, .03), edge=.012)
            for q in (-.18, -.06, .06, .18):
                rod("iron_forged", (q, -.18, .24), (q, .18, .24), .018, sides=8)
            rod("iron_forged", (-.28, -.16, .24), (.28, -.16, .24), .020, sides=8)
            with placed((.30, -.22, .0), turned(0, 0, -1.9)):
                plate("iron_forged", [(-.52, .16)] + [(q - .26, z) for q, z in pointed(.52, .62, 6)] + [(0, .16)], .025, (0, 0, 0), X90, edge=.004)
                for z in (.32, .60):
                    box("iron_forged", (.50, .035, .045), (-.26, -.014, z), edge=.004)
            mark(f"fire_{i + 1}", (0, -.05, .32))
    for s in (-1, 1):
        for y in SPY:
            x = flank(1.95)
            tube("iron_forged", (s * (x - .05), y, 1.95), (s * (x + .10), y, 1.95), .135, .085, sides=20)
            tube("bronze", (s * (x + .08), y, 1.95), (s * (x + .115), y, 1.95), .150, .088, sides=20)
            box("iron_forged", (.025, .035, .20), (s * (x + .13), y + .135, 2.03), turned(s * .5), edge=.003)


def chimney():
    y = CHIMNEY
    box("stone_cut", (1.02, 1.02, .30), (0, y, TOP - .02), edge=.03)
    z0 = TOP + .13
    n = 26
    for k in range(n):          # courses of an eight-sided shaft
        a, b = z0 + (6.42 - z0) * k / n, z0 + (6.42 - z0) * (k + 1) / n - .006
        r = lambda z: .47 - .15 * ((z - z0) / (6.42 - z0)) ** .7
        lathe("brick_laid", [(0, a), (r(a), a), (r(b), b), (0, b)], (0, y, 0), turned(0, 0, pi / 8), sides=8, edge=.006)
    lathe("stone_cut", [(.31, 6.42), (.40, 6.50), (.42, 6.60), (.36, 6.66), (.33, 6.86), (.22, 6.88), (.22, 6.60)], (0, y, 0), turned(0, 0, pi / 8), sides=8, edge=.01)
    for z in (4.1, 5.0, 5.9):
        q = .47 - .15 * ((z - z0) / (6.42 - z0)) ** .7
        lathe("iron_forged", [(q - .01, z), (q + .025, z), (q + .02, z + .07), (q - .01, z + .07)], (0, y, 0), turned(0, 0, pi / 8), sides=8, edge=.003)
    rod("iron_forged", (.38, y - .1, 3.98), (.78, y - .1, 3.98), .022, sides=8)            # the damper, with a chain down the flank
    lathe("iron_forged", [(0, -.02), (.10, -.02), (.10, .02), (0, .02)], (.80, y - .1, 3.98), Y90, sides=14)
    chain("iron_forged", (.80, y - .1, 3.89), (.80, y - .1, 3.22), .05, .008)
    mark("smoke_1", (0, y, 6.92))


def gauge():
    """A dial that looks west, on an iron post, with a tube into the vault."""
    x, y, z = DIAL
    box("stone_cut", (.46, .60, .32), (x + .05, y, .16), edge=.03)
    beam("iron_forged", (x + .05, y, .32), (x + .05, y, z - .72), .12, edge=.012)
    for w in (-1, 1):
        sweep("iron_forged", [(x + .05, y + w * .05, 1.75), (x + .05, y + w * .24, 2.05), (x + .05, y + w * .42, 2.42)], rect(.05, .03), edge=.004)
    sweep("bronze", bent([V((x + .05, y, z)), V((x + .55, y, z)), V((x + .62, y, 2.5)), V((-flank(2.5) + .05, y, 2.5))], .16, 6), circle(.032, 12))
    with placed(DIAL, turned(0, 0, -pi / 2) @ X90):
        lathe("bronze", [(0, -.10), (.60, -.10), (.74, -.04), (.80, .02), (.80, .09), (.74, .12), (.68, .09), (.68, .02), (0, .02)], sides=56, edge=.004)
        lathe("stone_cut", [(.675, .024), (0, .026)], sides=48)
        for i in range(21):
            a, major = math.radians(210 - 12 * i), i % 5 == 0
            r0 = .50 if major else .56
            beam("iron_forged", (r0 * math.cos(a), r0 * math.sin(a), .032), (.65 * math.cos(a), .65 * math.sin(a), .032), .030 if major else .013, .010)
        sweep("bronze", [(.44 * math.cos(a), .44 * math.sin(a), .032) for a in (math.radians(66 - 8 * i) for i in range(13))], rect(.07, .012))
        lathe("iron_forged", [(.07, .09), (.05, .12), (0, .13)], sides=16)
        for state, angle in (("cold", 204), ("warm", 102), ("hot", -18)):
            with moving(f"needle_{state}", state=state):
                a = math.radians(angle)
                c, d = V((math.cos(a), math.sin(a), 0)), V((-math.sin(a), math.cos(a), 0))
                plate("iron_forged", [(c * u + d * v)[:2] for u, v in ((-.18, -.035), (.05, -.030), (.60, 0), (.05, .030), (-.18, .035))], .014, (0, 0, .072), edge=0)


def glow():
    for state, surface in STATES.items():
        with moving(f"glow_{state}", state=state, **({"states": " ".join(STATES)} if state == "cold" else {})):
            for s in (-1, 1):
                shape = [(-IN / 2 + .01, .78)] + pointed(IN - .02, SPRING, 10, SHARP) + [(IN / 2 - .01, .78)]
                plate(surface, shape, .02, (0, s * (LONG - .75), 0), X90, edge=0)
                for y in SPY:
                    rod(surface, (s * (flank(1.95) - .02), y, 1.95), (s * (flank(1.95) + .05), y, 1.95), .086, sides=16)
                for y in FIRES:
                    with placed((s * (W + .16), y, 0), turned(0, 0, s * pi / 2)):
                        plate(surface, [(-.27, .06)] + pointed(.54, .62, 6) + [(.27, .06)], .02, (0, .092, 0), X90, edge=0)
                        lumps = dice()
                        for k in range(9):
                            r = .055 + .02 * lumps.random()
                            lathe(surface, [(0, -r), (r * .9, -r * .3), (r * .8, r * .5), (0, r * .9)], (-.19 + .19 * (k % 3), -.15 + .085 * (k // 3), .262 + r * .9), turned(0, 0, lumps.random() * 6), sides=7)


def hall():
    paving(-3.45, 3.45, -8.95, -6.0, top=.06, size=.8, seed=3)
    paving(-1.3, 1.3, LONG + .50, 8.95, top=.06, size=.7, seed=4)
    with placed((0, HALL, 0)):
        gable_roof("tile", 6.3, SPAN, EAVES, PITCH, over=.38, ends=.22, most=9000, seed=2)
        for x in (-3.0, -1.12, 1.12, 3.0):
            for s in (-1, 1):
                post(x, s * SPAN / 2, .06, EAVES - .36, .17, stone=.20)
            truss(x, SPAN, EAVES, PITCH, wide=.13, high=.17, arch=abs(x) > 2)
        for s in (-1, 1):
            tie("oak", (-3.12, s * SPAN / 2, EAVES - .27), (3.12, s * SPAN / 2, EAVES - .27), .14, .16)
            for x, w in ((-3.0, 1), (-1.12, -1), (1.12, 1), (3.0, -1)):
                brace((x + w * .085, s * SPAN / 2, EAVES - .35), (w, 0), .62, .62, .09, .07)


def drive():
    for s in (-1, 1):
        name = "west" if s < 0 else "east"
        with moving(f"stub_{name}", (0, 0, SHAFT), spin="x", ratio=-1.0):
            lathe("iron_forged", [(0, 0), (.0455, 0), (.0455, 3.44 - 2.02), (0, 3.44 - 2.02)], (s * 2.02, 0, 0), towards((s, 0, 0)), sides=16)
            coupling(s, 3.5)
            gear("bronze", MAIN, MOD, .09, (s * GEARS, 0, 0), Y90, spokes=6, bore=.045)
        stand(s * 2.92, 0, braced=True, sign=False)
        # inner bearing on a bracket from the wall
        box("iron_forged", (.44, .22, .05), (s * 1.93, 0, SHAFT - .12), edge=.006)
        beam("iron_forged", (s * 1.72, 0, SHAFT - .52), (s * 2.12, 0, SHAFT - .15), .06, edge=.006)
        box("iron_forged", (.06, .30, .62), (s * 1.74, 0, SHAFT - .28), edge=.008)
        box("stone_cut", (.24, .46, .70), (s * 1.60, 0, SHAFT - .28), edge=.02)
        box("iron_forged", (.10, .16, .07), (s * 2.07, 0, SHAFT - .085), edge=.006)
        tube("bronze", (s * 2.02, 0, SHAFT), (s * 2.13, 0, SHAFT), .075, .0456, sides=20)
        tube("bronze", (s * 1.66, 0, LOW), (s * 1.82, 0, LOW), .105, .056, sides=20)
        # a rail round the wheels
        for y in (-.78, .78):
            beam("iron_forged", (s * 2.28, y, 0), (s * 2.28, y, .98), .045, edge=.005)
            lathe("bronze", [(.04, 0), (.05, .04), (0, .09)], (s * 2.28, y, .98), sides=10)
    with moving("lower", (0, 0, LOW), spin="x", ratio=MAIN / LOWER):
        rod("iron_forged", (-GEARS - .10, 0, 0), (GEARS + .10, 0, 0), .055, sides=16)
        for s in (-1, 1):
            gear("bronze", LOWER, MOD, .08, (s * GEARS, 0, 0), Y90, spokes=6, bore=.055, phase=pi / LOWER)


def yard():
    belt_in("belt_in_1", -2.0, -9.0, 1.15)
    belt_in("belt_in_2", 2.0, -9.0, 1.15)
    belt_out("belt_out_1", 0, 9.0, 1.15)
    # tar runs from the flank to the pipe in the north
    pipe([(-flank(2.5) + .06, 5.0, 2.5), (-2.0, 5.0, 2.5), (-2.0, 8.9, 2.5)], rings=[((-2.0, 6.1, 2.5), (0, 1, 0)), ((-2.0, 7.7, 2.5), (0, 1, 0))])
    pipe_end((-2.0, 9.0, 2.5), (0, 1, 0))
    for y in (6.1, 7.7):
        post(-2.0, y, 0, 2.18, .15, stone=.20)
        box("oak", (.44, .17, .12), (-2.0, y, 2.23), edge=.012)
        for w in (-1, 1):
            beam("iron_forged", (-2.0 + w * .17, y, 2.28), (-2.0 + w * .17, y, 2.52), .035, .04)
    # what the stokers need
    for s, y in ((-1, -1.35), (1, 3.35)):
        for k in range(12):
            box("oak", (.11, .62, .10), (s * (2.42 + .125 * (k % 4)), y + dice().uniform(-.03, .03), .06 + .105 * (k // 4)), edge=.006)
    barrel((2.65, -3.3, 0), .29, .80)
    for k in range(18):         # bricks for repairs
        box("brick_laid", (.25, .12, .07), (1.75 + .27 * (k % 3), 7.1 + .135 * (k // 3 % 3), .04 + .075 * (k // 9)), edge=.004)
    rod("oak", (2.95, -1.25, .02), (1.62, -1.10, 2.02), .020, sides=8)            # a rake against the wall
    box("iron_forged", (.04, .34, .08), (2.95, -1.25, .06), edge=.005)


def make():
    vault()
    portals()
    rollers()
    fires()
    chimney()
    gauge()
    glow()
    hall()
    drive()
    yard()
    for i, x in enumerate((-2.0, 2.0)):
        mark(f"port_belt_in_{i + 1}", (x, -9.0, 1.0))
        mark(f"way_in_{i + 1}_1", (x, -7.9, 1.0), wait=1)
        mark(f"way_in_{i + 1}_2", (x, -7.10, 1.0))
        mark(f"way_in_{i + 1}_3", (0, -7.05, 1.0))
        mark(f"way_in_{i + 1}_4", (0, -5.0, 1.0), at=.25)
    mark("way_out_1_1", (0, 5.0, 1.0), at=.1, hot=.6)
    mark("port_belt_out_1", (0, 9.0, 1.0))
    mark("port_pipe_out_1", (-2.0, 9.0, 2.5))
    mark("port_drive", (-3.5, 0, SHAFT))
    mark("port_drive_2", (3.5, 0, SHAFT))
    diet(SAME, small=.2, thin=.004, grid=.35)
