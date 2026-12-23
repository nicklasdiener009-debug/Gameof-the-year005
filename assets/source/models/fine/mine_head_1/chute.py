"""The way of the ore: hopper, chute, the gate that counts the lumps, and the belt."""
from hearth.drive import bolt
from mine_head_1.frame import MID_X, MID_Y, bearing, panel
from mine_head_1.laws import *
from mine_head_1.winding import node
from parts.machine import *

SLOPE = turned(-math.atan2(S, C))           # inside: y runs down the chute, z stands on its floor
INSIDE, SIDE_T, HIGH = .192, .034, .235     # half the clear width, thickness and height of the cheeks
FLOOR_T = .036
RIM, RIM_X = 3.42, .485                     # the hopper's upper edge


def trough():
    with placed((0, YB, MOUTH), SLOPE):
        a, b = -.50, FOOT
        cuts = (a, .60, 1.95, b)
        for u, v in zip(cuts, cuts[1:]):                          # floor of three boards side by side, in three lengths
            for i in range(3):
                w = 2 * INSIDE / 3
                box("oak", (w - .003, v - u - .003, FLOOR_T), ((i - 1) * w, (u + v) / 2, -FLOOR_T / 2), edge=.003, grain=1)
        for s in (-1, 1):
            x = s * (INSIDE + SIDE_T / 2)
            end = [(a, -FLOOR_T), (b - .02, -FLOOR_T), (b, -.01), (b, HIGH - .10), (b - .03, HIGH - .04), (b - .12, HIGH), (-.20, HIGH), (a, .012)]
            plate("oak", end, SIDE_T, (x, 0, 0), SIDE, edge=.005, grain=0)
            box("iron_forged", (SIDE_T + .006, b - .62 - .14, .006), (x, (.62 + b - .14) / 2, HIGH + .003), edge=.0015)
            box("iron_forged", (.007, b - a - .06, .046), (s * (INSIDE - .003), (a + b) / 2, .100), edge=.0015)    # wear strip where the lumps rub
        for x in (-.075, .075):
            box("iron_forged", (.040, b - a, .005), (x, (a + b) / 2, .0025), edge=.001)
        for y in (.76, 1.40, 2.05, 2.62, 3.17):                   # forged bands under the trough and up its sides
            w = INSIDE + SIDE_T + .004
            low, high = -FLOOR_T - .004, HIGH - .015
            path = [(-w, y, high), (-w, y, low), (w, y, low), (w, y, high)]
            sweep("iron_forged", path, [(-.0035, -.018), (.0035, -.018), (.0035, .018), (-.0035, .018)], edge=.001, rounds=1)
            for s in (-1, 1):
                for z in (.03, .16):
                    nail((s * (w + .003), y, z), (s, 0, 0), .014)
        box("iron_forged", (2 * INSIDE, .07, .006), (0, b - .025, .003), edge=.0015)
    # a rail between the northern posts carries it, and a trestle with a pointed arch stands before the belt
    y = MID_Y[1]
    z = MOUTH - (y - YB) * S / C - FLOOR_T / C
    timber("oak", (-MID_X + .054, y, z - .075), (MID_X - .054, y, z - .075), .095, .105, .009, .05)
    for s in (-1, 1):
        peg((s * (MID_X - .01), y + .055, z - .075), (0, 1, 0), .011)
        box("oak_dark", (MID_X - .054 - INSIDE - SIDE_T - .006, .085, .13), (s * (MID_X - .054 + INSIDE + SIDE_T + .006) / 2, y, z + .05), edge=.004)
    y = .86
    z = MOUTH - (y - YB) * S / C - FLOOR_T / C
    for s in (-1, 1):
        stack("stone_cut", [(0, 0), (0, .09), (.014, .115), (.014, .14)], .19, .19, (s * .255, y, 0), edge=.006)
        stopped("oak", .080, .090, .139, z + .20, .011, .07, (s * .255, y, 0))
        band(.080, .090, .028, (s * .255, y, .185), .005)
        bolt((s * .295, y, z + .10), towards((s, 0, 0)), .020)
    wide = .43                                                    # between its posts
    line = pointed(wide, .74, 12, .85)
    plate("oak", flat([(-wide / 2 - .001, z - .014), (-wide / 2 - .001, .66)] + [(x * .82, h - .055) for x, h in line] + [(wide / 2 + .001, .66), (wide / 2 + .001, z - .014)])[::-1], .060, (0, y, 0), FRONT, edge=.004, grain=0)


def hopper():
    """Two wings and two ends over the upper end of the chute. The buckets lay their lips over its rim."""
    y0, y1 = YB - .425, YB + .425
    low = lambda y: MOUTH - (y - YB) * S / C + .10
    t = .030
    for s in (-1, 1):
        a = [(s * (INSIDE + .002), y0, low(y0)), (s * (INSIDE + .002), y1, low(y1)), (s * RIM_X, y1, RIM), (s * RIM_X, y0, RIM)]
        n = 4                                                     # boards that run up the wing
        for i in range(n):
            f, g = i / n + .002, (i + 1) / n - .002
            c = [V(a[0]).lerp(V(a[1]), f), V(a[0]).lerp(V(a[1]), g), V(a[3]).lerp(V(a[2]), g), V(a[3]).lerp(V(a[2]), f)]
            panel("oak", c if s < 0 else c[::-1], t, .003)
        timber("oak_dark", (s * (RIM_X + .012), y0 - .03, RIM - .02), (s * (RIM_X + .012), y1 + .03, RIM - .02), .050, .070, .006, .05)
        box("iron_forged", (.058, y1 - y0 + .03, .006), (s * (RIM_X + .010), (y0 + y1) / 2, RIM + .018), edge=.0015)
        # struts from the northern posts
        beam("oak", (s * MID_X, MID_Y[1], 2.92), (s * (RIM_X + .005), y1 + .01, RIM - .05), .055, .055, .004)
    for y, q in ((y0, -1), (y1, 1)):
        gap = 0 if q < 0 else .31
        z0 = low(y) + gap
        at_ = lambda z: INSIDE + (RIM_X - INSIDE) * (z - low(y)) / (RIM - low(y))
        rows = 1 if q < 0 else 2
        for i in range(rows):
            h0, h1 = z0 + (RIM - z0) * i / rows + .0015, z0 + (RIM - z0) * (i + 1) / rows - .0015
            plate("oak", [(-at_(h0), h0), (at_(h0), h0), (at_(h1), h1), (-at_(h1), h1)], .030, (0, y + q * .015, 0), FRONT, edge=.003, grain=0)
        timber("oak_dark", (-RIM_X - .035, y + q * .020, RIM - .02), (RIM_X + .035, y + q * .020, RIM - .02), .050, .070, .006, .05)
        for s in (-1, 1):
            nail((s * (RIM_X + .012), y + q * .045, RIM - .02), (0, q, 0), .018)


def gate():
    """A star of four fingers in the chute. An eccentric on the drive shaft swings an arm, whose pawl pushes the ratchet
    on by a quarter in every turn: one lump goes, the next one waits."""
    with node("gate"):
        rod("steel", (-INSIDE - SIDE_T - .045, 0, 0), (.492, 0, 0), .015, 20)
        lathe("bronze", [(.014, -.120), (.040, -.120), (.046, -.112), (.046, .112), (.040, .120), (.014, .120)], turn=Y90, sides=28)
        for k in range(4):
            a0 = GAP + pi / 2 * k
            for x in (-.080, .080):
                left, right = [], []
                for i in range(9):
                    u = i / 8
                    r, a, w = .040 + .355 * u, a0 - .30 * math.sin(pi * u) * .5, .021 - .011 * u
                    c, d = V((r * math.cos(a), r * math.sin(a))), V((-math.sin(a), math.cos(a)))
                    left.append(tuple(c + d * w))
                    right.append(tuple(c - d * w))
                plate("iron_forged", right + left[::-1], .022, (x, 0, 0), YZ, edge=.003)
            r = .215
            a = a0 - .13
            rod("iron_forged", (-.080, r * math.cos(a), r * math.sin(a)), (.080, r * math.cos(a), r * math.sin(a)), .008, 10, edge=0)
        teeth, line = 8, []
        for i in range(teeth):
            a = 2 * pi * i / teeth
            line += [(.082 * math.cos(a), .082 * math.sin(a)), (.058 * math.cos(a + .06), .058 * math.sin(a + .06))]
        plate("iron_forged", line, .022, (.425, 0, 0), YZ, holes=[circle(.0148, 16)], edge=.0015)
        lathe("iron_forged", [(.015, .486), (.026, .486), (.026, .496), (.015, .500)], turn=Y90, sides=16)
    # pawl: its place on the arm
    pin, tooth = (.425, .112, 1.05), None
    with node("gate_arm"):
        plate("iron_forged", hull([(0, 0, .030), (ARM, 0, .021), (.112 * math.cos(1.05), .112 * math.sin(1.05), .017)], 10), .014, (.462, 0, 0), YZ, holes=[circle(.0152, 16)], edge=.002)
        rod("steel", (.455, ARM, 0), (ECC_X + .020, ARM, 0), .010, 14)
        rod("steel", (.412, pin[1] * math.cos(pin[2]), pin[1] * math.sin(pin[2])), (.470, pin[1] * math.cos(pin[2]), pin[1] * math.sin(pin[2])), .007, 12)
    with node("gate_pawl", pin=pin):
        a = pin[2]
        # it points against the turn: from its pin to the foot of a tooth
        goal = V((.070 * math.cos(a + .95), .070 * math.sin(a + .95))) - V((pin[1] * math.cos(a), pin[1] * math.sin(a)))
        d = goal.normalized()
        n = V((-d.y, d.x))
        shape = [V((0, 0)) - n * .013 - d * .008, goal * .8 - n * .008, goal, goal * .75 + n * .010, V((0, 0)) + n * .013 - d * .008]
        plate("iron_forged", [tuple(p) for p in shape], .016, (0, 0, 0), YZ, holes=[circle(.0075, 12)], edge=.0015)
    with node("gate_rod"):
        plate("iron_forged", circle(.186, 40), .032, turn=YZ, holes=[circle(.1595, 40)], edge=.003)
        plate("iron_forged", flat([(-.040, .172), (.040, .172), (.016, .27), (.013, PULL - .03), (-.013, PULL - .03), (-.016, .27)]), .018, turn=YZ, edge=.002)
        tube("iron_forged", (-.012, 0, PULL), (.012, 0, PULL), .024, .010, 24, .002)
        for s in (-1, 1):                                         # the strap is made of two halves
            for t in (-.010, .010):
                box("iron_forged", (.030, .036, .016), (0, s * .198, t), edge=.002)
            bolt((0, s * .202, .018), None, .015)
            bolt((0, s * .202, -.018), towards((0, 0, -1)), .015)
    # what carries the star
    with placed((0, YB, MOUTH), SLOPE):
        for s in (-1, 1):
            x = s * (INSIDE + SIDE_T + .010)
            ring = [(GATE - .17, .02), (GATE + .17, .02), (GATE + .17, .07), (GATE + .115, .19), (GATE + .045, GATE_UP - .01)] + \
                   [(GATE + .045 * math.cos(b), GATE_UP + .045 * math.sin(b)) for b in (pi * i / 10 for i in range(1, 10))] + [(GATE - .045, GATE_UP - .01), (GATE - .115, .19), (GATE - .17, .07)]
            hole = [(GATE - .075, .235 - .02), (GATE + .075, .235 - .02), (GATE + .030, GATE_UP - .075), (GATE, GATE_UP - .055), (GATE - .030, GATE_UP - .075)]
            plate("iron_forged", ring, .012, (x, 0, 0), SIDE, holes=[circle(.0215, 20, (GATE, GATE_UP)), hole], edge=.002)
            tube("bronze", (x - .016, GATE, GATE_UP), (x + .016, GATE, GATE_UP), .0225, .0152, 24, .0015)
            for y in (GATE - .13, GATE + .13):
                bolt((x + s * .006, y, .055), towards((s, 0, 0)), .018)


def make():
    trough()
    hopper()
    gate()
    long = 2.15                                                   # reaches in to y 1.195
    belt_out("belt_out_1", 0, 3.5, long)
    with placed((0, 3.5 - 1.65, 0)):
        belt_trestle.make()
