"""The grinding wheels of the west bay.

The great wheel, close to 3 m of pale stone, turns with half of it outside the west wall in a trough of dressed stone. Its
axle runs south to north; at its north end sits a bronze crown wheel of 48 teeth, into which a pinion of 12 on the drive
shaft grips. A long lever with an iron weight presses a slab for grinding on its rim.

Three smaller wheels sit in a row on one axle before the rinsing case. They get their force by two belts: from the line
shaft to a short shaft under the roof in front, and from there straight down. Over each hangs a tool rest that rocks."""
from carving_shop.common import *
from hearth.drive import bevel, stand

X, Y, Z = LINES[0], -3.02, SHAFT            # the great wheel
RADIUS, WIDE = 1.44, .30
MODULE = .014
SLOW = 12 / 48
ROW_X, ROW_Y, ROW_Z = -1.42, -3.30, .98     # the small ones
ROW = ((-1.76, .36), (-1.42, .32), (-1.08, .36))
ROW_BELT, BELT_X = 2.0, -1.27
OVER = 3.50                                 # height of the short shaft


def stone_wheel(r, wide, bore, sides=96, groove=.0):
    """A grindstone round z: a little hollow from work, its corners broken; a cross of iron and two dished plates hold it."""
    h = wide / 2
    veined(lathe("lime", [(bore, -h), (r - .022, -h), (r - .006, -h + .012), (r, -h + .030), (r - .005, 0), (r, h - .030), (r - .006, h - .012), (r - .022, h), (bore, h)], sides=sides))


def great():
    with moving("great_wheel", (X, Y, Z), spin="y", ratio=SLOW):
        with placed(turn=X90):
            h = WIDE / 2
            # twelve wedge stones, their joints run in lead, held by an iron tyre on each side
            for i in range(12):
                a, b = pi / 6 * i + .0022, pi / 6 * (i + 1) - .0022
                rows, points = [(.300, -h), (RADIUS - .020, -h), (RADIUS - .006, -h + .010), (RADIUS, -h + .030), (RADIUS - .006, 0), (RADIUS, h - .030), (RADIUS - .006, h - .010), (RADIUS - .020, h), (.300, h)], []
                n = 9
                for q in range(n):
                    t = a + (b - a) * q / (n - 1)
                    points += [(r * math.cos(t), r * math.sin(t), z + dice().uniform(-.0012, .0012)) for r, z in rows]
                m = len(rows)
                faces = [(q * m + j, (q + 1) * m + j, (q + 1) * m + (j + 1) % m, q * m + (j + 1) % m) for q in range(n - 1) for j in range(m)] + [tuple(range(m)), tuple(range(n * m - 1, (n - 1) * m - 1, -1))]
                veined(finish(raw(points, faces), "lime", edge=.0025, rounds=1, sharp=30, grain=0))
            lathe("lead", [(.29, -h + .003), (RADIUS - .012, -h + .003), (RADIUS - .012, h - .003), (.29, h - .003)], sides=96)
            for s in (-1, 1):
                z = s * (h + .006)
                tube("iron_forged", (0, 0, z - .007), (0, 0, z + .007), .96, .915, 72, .002)
                tube("gold", (0, 0, z + s * .007 - .004), (0, 0, z + s * .007 + .004), .943, .932, 72, 0)
                # eight blades like petals from hub to ring
                for i in range(12):
                    t = pi / 6 * i
                    line = [(.21, -.034), (.30, -.040), (.46, -.020), (.72, -.013), (.90, -.030), (.93, -.040)]
                    shape = line + [(x, -y) for x, y in line[::-1]]
                    plate("iron_forged", shape, .012, (0, 0, z), turned(0, 0, t), edge=.002)
                    rivet((.937 * math.cos(t), .937 * math.sin(t), z + s * .011), UP if s > 0 else DOWN, .013, "gold")
                    rivet((.937 * math.cos(t + pi / 12), .937 * math.sin(t + pi / 12), z + s * .011), UP if s > 0 else DOWN, .010)
                lathe("iron_cast", [(.055, s * (h - .01)), (.330, s * (h - .01)), (.330, s * (h + .012)), (.300, s * (h + .024)), (.200, s * (h + .030)), (.150, s * (h + .060)), (.110, s * (h + .070)), (.100, s * (h + .110)), (.055, s * (h + .110))][::s], sides=48)
                tube("gold", (0, 0, s * (h + .020) - .008), (0, 0, s * (h + .020) + .008), .318, .306, 48, 0)
                for i in range(6):
                    t = pi / 3 * i + pi / 12
                    nut((.235 * math.cos(t), .235 * math.sin(t), s * (h + .026)), UP if s > 0 else DOWN, .034)
        # the axle: from the southern bearing to the crown wheel
        rod("iron_forged", (0, -.56, 0), (0, -Y - .10, 0), .054, 24, edge=.003)
        for y in (-.42, .42, 1.55, 2.70):
            collar(0, y - (.10 if y > 0 else -.10), 0, (0, 1, 0), .054, .030, .016)
    # the crown wheel at the end of the axle and the pinion on the shaft, a pair about the point where both lines cross
    with moving("crown_wheel", (X, 0, Z), spin="y", ratio=SLOW):
        bevel("bronze", 48, 12, MODULE, (0, 0, 0), (0, -1, 0), (-1, 0, 0), bore=.053, hub=.095)
    with moving("great_pinion", (X, 0, Z), spin="x", ratio=-1.0):
        bevel("bronze", 12, 48, MODULE, (0, 0, 0), (-1, 0, 0), (0, -1, 0), gap=True, bore=.046, hub=.064)


def trough():
    """Dressed stone, open above, its long sides carry the bearings of the wheel."""
    x0, x1, h = X - 1.50, X + 1.50, WIDE / 2 + .075
    top = .58
    n = 6
    for s in (-1, 1):
        y = Y + s * (h + .075)
        for i in range(n):
            for c, (a, b) in enumerate(((0, .28), (.284, top - .07))):
                shift = 0 if c else .5
                u = max(x0, x0 + (x1 - x0) * (i - shift) / n)
                v = min(x1, x0 + (x1 - x0) * (i + 1 - shift) / n)
                box("stone_cut", (v - u - .004, .15, b - a), ((u + v) / 2, y, (a + b) / 2), edge=.007, grain=0)
                if c == 0 and i == n - 1:
                    u, v = v, x1
                    box("stone_cut", (v - u - .004, .15, b - a), ((u + v) / 2, y, (a + b) / 2), edge=.007, grain=0)
        box("stone_cut", (x1 - x0 + .0, .19, .066), ((x0 + x1) / 2, y, top - .034), edge=.012, grain=0)
        # pier for the bearing
        stack("stone_cut", [(-.012, top), (-.012, top + .04), (.0, top + .06), (0, top + .30), (.0, SHAFT - .33), (-.025, SHAFT - .29), (-.025, SHAFT - .235), (-.012, SHAFT - .215)], .30, .17, (X, y, 0), edge=.006)
        box("iron_forged", (.25, .11, .020), (X, y, SHAFT - .205), edge=.003)
        box("iron_cast", (.20, .10, .12), (X, y, SHAFT - .135), edge=.008)
        bearing(X, y, SHAFT, .054, .10, turned(0, 0, pi / 2))
        for t in (-1, 1):
            box("iron_forged", (.024, .012, .62), (X + t * .13, y + s * .094, SHAFT - .52), edge=.003)
            lathe("gold", [(0, 0), (.022, 0), (.022, .005), (0, .012)], (X + t * .13, y + s * .10, SHAFT - .30), towards((0, s, 0)), sides=12)
    for x in (x0 + .07, x1 - .07):
        box("stone_cut", (.14, 2 * h, top - .07), (x, Y, (top - .07) / 2), edge=.007)
        box("stone_cut", (.18, 2 * h, .066), (x, Y, top - .034), edge=.012)
    box("liquid", (x1 - x0 - .28, 2 * h - .004, .02), (X, Y, .36), edge=0)
    # splash hoop over the west: a thin leaf of copper on two stays
    line = [(X + (RADIUS + .035) * math.cos(t), Y, Z + (RADIUS + .035) * math.sin(t)) for t in (math.radians(100 + 5 * i) for i in range(13))]
    # it has to stay inside the footprint, so it ends where the wheel is widest


def presser():
    """A lever on a post inside: its weight hangs far out, its short arm presses a marble slab on the wheel's shoulder."""
    px, py, pz = -1.93, Y, 2.62
    a = math.radians(38)
    touch = V((X + RADIUS * math.cos(a), Y, Z + RADIUS * math.sin(a)))
    with placed():
        # forked post from the trough up
        for s in (-1, 1):
            sweep("iron_forged", [(X + 1.40, Y + s * .21, .58), (X + 1.42, Y + s * .21, 1.2), (px - .02, Y + s * .16, 2.2), (px, Y + s * .10, pz)], rect(.032, .020), edge=.002)
        rod("steel", (px, Y - .14, pz), (px, Y + .14, pz), .016, 14, edge=.002)
        for z in (1.2, 2.0):
            rod("iron_forged", (X + 1.42 if z < 1.5 else px - .085, Y - .20, z), (X + 1.42 if z < 1.5 else px - .085, Y + .20, z), .011, 10, edge=0)
    with moving("presser", (px, py, pz), rocks="y", amount=.9, ratio=SLOW, phase=0.0):
        r = touch - V((px, py, pz))
        sweep("iron_forged", [(.62, 0, .16), (.30, 0, .10), (0, 0, 0), (r.x * .5, 0, r.z * .35 + .02), (r.x + .06 * math.cos(a), 0, r.z + .06 * math.sin(a) + .02)], rect(.030, .040), edge=.003)
        lathe("bronze", [(.017, -.045), (.034, -.045), (.034, .045), (.017, .045)], turn=X90, sides=20)
        out = V((math.cos(a), 0, math.sin(a)))
        turn_ = towards(out)
        with placed(r, turn_):
            veined(box("marble", (.26, .24, .036), (0, 0, .020), edge=.004))
            box("iron_forged", (.10, .27, .012), (0, 0, .045), edge=.002)
            for s in (-1, 1):
                box("iron_forged", (.10, .012, .040), (0, s * .129, .028), edge=.002)
        lathe("iron_cast", [(0, -.22), (.055, -.21), (.075, -.17), (.075, -.06), (.05, -.03), (.016, -.02), (.012, .01), (0, .012)], (.60, 0, .14), sides=24)
        tube("gold", (.60, 0, .14 - .13), (.60, 0, .14 - .115), .077, .070, 24, 0)


def small():
    with moving("small_wheels", (ROW_X, ROW_Y, ROW_Z), spin="x", ratio=-ROW_BELT):
        rod("steel", (-.56, 0, 0), (.56, 0, 0), .022, 18, edge=.002)
        for x, r in ROW:
            with placed((x - ROW_X, 0, 0), Y90):
                veined(lathe("stone_cut" if r < .35 else "marble", [(.022, -.045), (r - .010, -.045), (r - .002, -.037), (r - .003, 0), (r - .002, .037), (r - .010, .045), (.022, .045)], sides=56, grain=0))
                for s in (-1, 1):
                    lathe("iron_forged", [(.022, s * .044), (.125, s * .044), (.125, s * .052), (.110, s * .056), (.045, s * .058), (.040, s * .075), (.022, s * .075)][::s], sides=28)
                    tube("gold", (0, 0, s * .053 - .004), (0, 0, s * .053 + .004), .120, .113, 28, 0)
        pulley("oak", .12, .075, BELT_X - ROW_X, bore=.022)
    # troughs of dressed stone on one foot, each wheel in its own basin
    y, x0, x1 = ROW_Y, -1.93, -.91
    stack("stone_cut", [(-.02, FLOOR), (-.02, FLOOR + .07), (.0, FLOOR + .09), (0, FLOOR + .30), (-.02, FLOOR + .32), (-.02, .64)], x1 - x0, .80, ((x0 + x1) / 2, y, 0), edge=.006)
    for s in (-1, 1):
        box("stone_cut", (x1 - x0 + .06, .085, .26), ((x0 + x1) / 2, y + s * .385, .76), edge=.010)
        beaded(((x0 + x1) / 2, y + s * .431, 0), None, [(-(x1 - x0) / 2, .845), ((x1 - x0) / 2, .845)], .007)
        for i in range(3):
            beaded(((x0 + x1) / 2 + (i - 1) * .34, y + s * .402, 0), None, flat([(-.12, .27), (.12, .27)] + pointed(.24, .36, 7)[::-1]) + [(-.12, .27)], .006)
    for x in (x0 + .02, -1.585, -1.255 - .0, x1 - .02):
        box("stone_cut", (.07, .70, .24), (x, y, .75), edge=.006)
    box("liquid", (x1 - x0 - .06, .68, .01), ((x0 + x1) / 2, y, .80), edge=0)
    for x in (x0 + .02, x1 - .02):
        box("iron_cast", (.055, .15, .10), (x, y, .915), edge=.005)
        bearing(x, y, ROW_Z, .022, .05)
    # tool rests over the wheels: a gallows of forged bars, from it three arms with a stone in a clamp
    for s in (-1, 1):
        x = (x0 + x1) / 2 + s * ((x1 - x0) / 2 + .015)
        sweep("iron_forged", [(x, y + .36, .88), (x, y + .37, 1.30), (x, y + .30, 1.62), (x, y + .16, 1.78)], rect(.022, .030), edge=.002)
    rod("steel", (x0 - .04, y + .16, 1.78), (x1 + .04, y + .16, 1.78), .013, 14, edge=.002)
    for s in (-1, 1):
        lathe("gold", [(0, 0), (.020, 0), (.022, .008), (.012, .018), (0, .022)], ((x0 + x1) / 2 + s * ((x1 - x0) / 2 + .04), y + .16, 1.78), towards((s, 0, 0)), sides=14)
    for i, (x, r) in enumerate(ROW):
        t = math.radians(118)                               # where the stone lies on: a little to the south of the top
        foot = V((0, r * math.cos(t) - .16, r * math.sin(t) + ROW_Z - 1.78))
        with moving(f"tool_rest_{i + 1}", (x, y + .16, 1.78), rocks="x", amount=1.6, ratio=ROW_BELT / 8, phase=i / 3):
            out = V((0, math.cos(t), math.sin(t)))
            sweep("iron_forged", [(0, 0, 0), (0, foot.y * .55, foot.z * .22), (0, foot.y + out.y * .05, foot.z + out.z * .05)], rect(.026, .013), edge=.002)
            sweep("iron_forged", [(0, 0, 0), (0, .12, .05), (0, .25, .04)], rect(.022, .013), edge=.002)
            lathe("iron_cast", [(0, -.07), (.030, -.066), (.034, -.050), (.034, 0), (.012, .012), (0, .014)], (0, .25, .035), sides=18)
            lathe("bronze", [(.0135, -.026), (.026, -.026), (.026, .026), (.0135, .026)], turn=Y90, sides=18)
            with placed(foot, towards(out)):
                veined(box("marble", (.088, .13, .030), (0, 0, .017), edge=.004))
                box("brass", (.100, .040, .014), (0, 0, .038), edge=.002)


def upper():
    """The short shaft under the roof in front, between the line shaft's belt and the one that goes down."""
    with moving("front_shaft", (0, ROW_Y, OVER), spin="x", ratio=-ROW_BELT * .5):
        rod("steel", (-1.62, 0, 0), (-.92, 0, 0), .022, 18, edge=.002)
        pulley("oak", .24, .075, BELT_X, bore=.022)
        pulley("oak", .24, .075, -1.10, bore=.022)
    for x in (-1.53, -.96):
        hanger(x, ROW_Y, 3.86, OVER, .022, .05, .15, .018)
    for s in (-1, 1):                                       # two bars from column beam to column beam carry the hangers
        timber("iron_forged", (LINES[0] + .08, ROW_Y + s * .185, 3.885), (LINES[1] - .08, ROW_Y + s * .185, 3.885), .040, .050, .005, .10)
    belt(BELT_X, (ROW_Y, OVER), .24, (ROW_Y, ROW_Z), .12, .06)
    belt(-1.10, (MID, LINE), .16, (ROW_Y, OVER), .24, .06)


def make():
    great()
    trough()
    presser()
    small()
    upper()
    for x in (X - .86, X + .28):
        stand(x, 0 if x < X - .3 else FLOOR)


from carving_shop.slim import lighten  # noqa: E402
make = lighten(make)
