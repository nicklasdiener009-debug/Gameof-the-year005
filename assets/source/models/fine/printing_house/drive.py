"""What drives the printing house: main shaft, lay shaft with the cams, the upright shaft with the two great cams, the
wheels of the drying line; and what stands along the walls: ink pot, type cases, paper, the cage of the key part.

The way of the force. The main shaft runs through from west to east at z 1.5 and turns once in a T.
    Spur wheels 24 : 48 in the middle turn the lay shaft under it, once in two T, which is one round of a press.
        On it sit, for each press, four cams with grooves: for the bed (over a toothed sector), for the ink carriage, for the
        frame that lays the paper, for the frame that takes the sheet off.
    Bevel wheels 24 : 48 turn the upright shaft between the presses. The great cams on its head swing the star wheels.
    Bevel wheels 14 : 42 in the west turn the first wheel of the drying line, a third of a turn, 24 links of the chain in three.
    A leather belt goes from the lay shaft to the north, pulleys 2 : 1, for the frame that lays the finished sheets.
"""
from hearth import drive as at_hearth
from hearth import frame as hearth_frame
from parts import pipe_1
from printing_house import moves
from printing_house import press as PR
from printing_house.tools import *
from printing_house.light import slim

SOOT = []
F = P.FLOOR
SPUR = 1.15                             # x of the spur wheels
PULLEY = -1.35
BEARINGS = (-5.45, -3.78, -.56, .56, 1.75, 3.78, 5.45)
LAY_ENDS = 3.95


def cam_place(x, face):
    """A cam round x whose groove looks to +x (face 1) or -x: its own x lies north."""
    if face > 0:
        return at((x, 0, 0), Matrix(((0, 0, 1, 0), (1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 0, 1))))
    return at((x, 0, 0), Matrix(((0, 0, -1, 0), (1, 0, 0, 0), (0, -1, 0, 0), (0, 0, 0, 1))))


def cam(x, way, where, turn, reach=None, **more):
    """The cam for a roller that stands on a rod at x and looks to `way`."""
    line = P.groove(where, turn)
    m = cam_place(x + way * .060, -way)
    if way > 0:
        line = [(p, -q) for p, q in line]
    with placed(m.translation[:], m.to_3x3().to_4x4()):
        groove_cam(line, .040, reach, **more)


def round_turn(side):
    """How far the lay shaft and the upright shaft have turned at u of this press's round, from T 0 on."""
    return lambda u: 2 * pi * (u - (0 if side < 0 else .5))


def eight(a, b, r):
    """A forged bar with eight sides along x."""
    lathe("iron_forged", [(0, a), (r - .003, a), (r, a + .004), (r, b - .004), (r - .003, b), (0, b)], turn=Y90 @ turned(0, 0, pi / 8), sides=8, edge=.0025)


def main_shaft():
    with moving("main_shaft", (0, 0, P.SHAFT), spin="x", ratio=-1.0):
        ends = [-5.95] + [e for x in BEARINGS for e in (x - .07, x + .07)] + [5.95]
        for a, b in zip(ends[::2], ends[1::2]):
            if a > .4 and b < 2 or b - a < 1.2:
                eight(a, b, .0465)
            else:                                                 # long stretches are drawn a little slimmer between two swellings
                eight(a, a + .16, .0465)
                eight(b - .16, b, .0465)
                eight(a + .16, b - .16, .041)
        for x in BEARINGS:
            rod("steel", (x - .07, 0, 0), (x + .07, 0, 0), .040, 28)
            for s in (-1, 1):
                collar(x + s * .078, 0, 0, (1, 0, 0), .0465)
        for side in (-1, 1):
            with placed((side * 3, 0, 0)):
                at_hearth.coupling(side)
        gear("steel", 24, P.M, .075, (SPUR, 0, 0), Y90, spokes=0, bore=.044, hub=.105)
        bevel("bronze", 24, 48, .0085, (0, 0, 0), (1, 0, 0), (0, 0, 1), bore=.044, hub=.060)
        bevel("bronze", 14, 42, .0085, (-P.CX, 0, 0), (1, 0, 0), (0, 0, 1), bore=.040, hub=.050)
        for x in (-2.2, 2.6, -4.75, 4.75):                        # the guild's gear, it shows that the shaft turns
            lathe("bronze", [(.040, -.020), (.056, -.018), (.060, -.008), (.060, .008), (.056, .018), (.040, .020)], (x, 0, 0), Y90, sides=24)
            for i in range(12):
                a = 2 * pi * i / 12
                rivet((x, .060 * math.cos(a), .060 * math.sin(a)), towards((0, math.cos(a), math.sin(a))), .007, "bronze")


def shell(x, z, way=1):
    """Open bearing: a bronze shell in an iron block, a strap over it, an oil cup."""
    line = [(-.10, -.105), (.10, -.105), (.10, -.085), (.072, -.075), (.064, -.02), (.064, 0)] + [(.064 * math.cos(t), .064 * math.sin(t)) for t in (pi * i / 12 for i in range(1, 12))] + [(-.064, 0), (-.064, -.02), (-.072, -.075), (-.10, -.085)]
    plate("iron_forged", flat(line), .060, (x, 0, z), SIDE, holes=[circle(.052, 28)], edge=.003)
    lathe("bronze", [(.0405, -.066), (.052, -.066), (.058, -.060), (.058, -.034), (.052, -.032), (.052, .032), (.058, .034), (.058, .060), (.052, .066), (.0405, .066), (.0405, -.066)], (x, 0, z), Y90, sides=28)
    for y in (-1, 1):
        nut((x, y * .082, z - .085), None, .020)
    oil_cup((x, 0, z + .062))


def shaft_stand(x):
    """A forged stand for main shaft and lay shaft: two bars that open to a pointed arch below."""
    top = P.SHAFT - .105
    for s in (-1, 1):
        path = bent([(x, s * .25, F + .012), (x, s * .19, F + .012), (x, s * .13, .50), (x, s * .115, .95), (x, s * .070, top - .02)], .10, 8)
        sweep("iron_forged", path, rect(.034, .046), edge=.004)
        bolt((x, s * .225, F + .024), None, .020)
        drawn("iron_forged", scroll((x, s * .10, 1.05), (0, 0, 1), (0, -s, 0), .036, 1.0, 14, .35), rect(.020, .010), lambda t: 1 - .4 * t)
    box("iron_forged", (.075, .21, .020), (x, 0, top - .010), edge=.004)
    box("iron_forged", (.030, .27, .030), (x, 0, P.LAY - .070), edge=.004)
    plate("bronze", hull([(0, 0, .050), (-.075, -.045, .012), (.075, -.045, .012)]), .050, (x, 0, P.LAY), SIDE, holes=[circle(.031, 22)], edge=.003)
    for s in (-1, 1):
        bolt((x, s * .072, P.LAY - .033), None, .015)


def lay_shaft():
    with moving("lay_shaft", (0, 0, P.LAY), spin="x", ratio=.5):
        rod("steel", (-LAY_ENDS, 0, 0), (LAY_ENDS, 0, 0), .030, 20)
        for s in (-1, 1):
            lathe("bronze", [(0, 0), (.040, 0), (.044, .008), (.036, .020), (0, .024)], (s * LAY_ENDS, 0, 0), towards((s, 0, 0)), sides=20)
        gear("bronze", 48, P.M, .060, (SPUR, 0, 0), Y90, spokes=6, bore=.030, hub=.085, phase=pi / 48)
        for a in range(6):                                        # ribs on the arms
            q = 2 * pi * a / 6
            box("bronze", (.080, .020, .36), (SPUR, .28 * math.sin(q), .28 * math.cos(q)), turned(-q), edge=.004)
        for side in (-1, 1):
            o, turn = side, round_turn(side)
            x = side * P.PRESS
            cam(x + o * PR.OUTER + o * .012, o, lambda u: P.sector_pin(u) - V((0, P.LAY)), turn, hub=.075, bore=.030)
            cam(x + o * PR.INKX, -o, lambda u: V((P.ink_pin(u)[0] + PR.INK_LONG, 0)), turn, hub=.065, bore=.030)
            cam(x - o * PR.INNER, o, lambda u: V((P.FEED_WHEEL[0] + P.feed_way(u) + PR.FEED_LONG, 0)), turn, hub=.060, bore=.030, spokes=0)
            cam(x - o * PR.LIFTX, -o, lambda u: P.on_rod(P.lift_pin(u), (0, P.LAY), PR.LIFT_LONG), turn, hub=.060, bore=.030, wide=.037, spokes=0)
        with placed((PULLEY, 0, 0), Y90):
            pulley(.30)


def pulley(r):
    """An oak rim, crowned a little, on forged arms."""
    lathe("oak", [(r - .032, -.058), (r - .004, -.058), (r, 0), (r - .004, .058), (r - .032, .058), (r - .032, -.058)], sides=56)
    for q in (-.050, .050):
        tube("iron_forged", (0, 0, q - .006), (0, 0, q + .006), r - .001, r - .010, 48)
    lathe("iron_forged", [(.029, -.050), (.048, -.050), (.056, -.040), (.056, .040), (.048, .050), (.029, .050), (.029, -.050)], sides=24)
    curved_spokes(5 if r > .2 else 4, .046, r - .028, .014, bend=.5, slim=.018, wide=(.034, .050))


def north_drive():
    """The belt to the north, the short shaft with its cam, the wheel of the pusher."""
    y1, r0, r1 = P.DOWN_SHAFT[0], .30, .15
    long = y1
    a = math.asin((r0 - r1) / long)
    line = [(r0 * math.cos(t), r0 * math.sin(t)) for t in (pi / 2 - a + (pi + 2 * a) * i / 24 for i in range(25))]
    line += [(long + r1 * math.cos(t), r1 * math.sin(t)) for t in (-pi / 2 + a + (pi - 2 * a) * i / 16 for i in range(17))]
    path = []
    for p, q in zip(line, line[1:] + line[:1]):                   # the long runs hang through a little
        n = max(1, round(math.dist(p, q) / .5))
        for i in range(n):
            t = i / n
            path.append((PULLEY, p[0] + (q[0] - p[0]) * t, P.LAY + p[1] + (q[1] - p[1]) * t - (.045 * math.sin(pi * t) if n > 2 else 0)))
    sweep("leather", path, [(-.0028, -.050), (.0028, -.050), (.0028, .050), (-.0028, .050)], closed=True)
    with moving("down_shaft", (0, *P.DOWN_SHAFT), spin="x", ratio=1.0):
        rod("steel", (PULLEY - .16, 0, 0), (.76, 0, 0), .024, 18)
        with placed((PULLEY, 0, 0), Y90):
            pulley(r1)
        cam(.578, 1, lambda v: P.on_rod(P.down_pin(v), P.DOWN_SHAFT, DOWN_LONG), lambda v: 2 * pi * (v + P.FIRST_DOWN), hub=.055, bore=.024, wide=.037, spokes=0)
        lathe("bronze", [(.024, -.015), (.050, -.012), (.050, .012), (.024, .015)], (.10, 0, 0), Y90, sides=6)
    with by_law("down_rod", lambda T: moves.down_rod(0, T)):
        PR.fork_rod(.578, DOWN_LONG, PR.LIFTCAM, wide=.024, thick=.010)
        rod("steel", (.548, 0, 0), (.598, 0, 0), .0095, 12)
        PR.roller(.578, DOWN_LONG, 1, .017)
    y, z = P.DOWN_SHAFT
    for x in (PULLEY + .16, -.45, .45):
        for q in (-1, 1):
            sweep("iron_forged", bent([(x, y + q * .20, F + .010), (x, y + q * .15, F + .010), (x, y + q * .040, z - .05)], .05, 6), rect(.022, .032), edge=.003)
            bolt((x, y + q * .175, F + .020), None, .016)
        plate("bronze", hull([(0, 0, .044), (-.060, -.042, .012), (.060, -.042, .012)]), .044, (x, y, z), SIDE, holes=[circle(.025, 20)], edge=.003)
    with by_law("pushwheel", lambda T: moves.pushwheel(0, T)):
        gear("bronze", 20, .010, .026, (0, 0, 0), Y90, spokes=0, bore=.012, hub=.040)
        rod("steel", (-.30, 0, 0), (.30, 0, 0), .012, 12)
        saw = []
        for i in range(24):                                       # the ratchet by which it goes on
            a, b = 2 * pi * i / 24, 2 * pi * (i + 1) / 24
            saw += [(.105 * math.cos(a), .105 * math.sin(a)), (.088 * math.cos(b), .088 * math.sin(b))]
        plate("steel", saw, .012, (-.16, 0, 0), Y90, holes=[circle(.012, 16)], edge=.001)
    y, z = moves.PUSHER
    for x in (-.27, .27):
        plate("iron_forged", [(-.030, -.17), (.030, -.17), (.030, -.02), (.018, .026), (-.018, .026), (-.030, -.02)], .016, (x, y, z), SIDE, holes=[circle(.0125, 14)], edge=.002)
        box("iron_forged", (.060, .10, .018), (x, y, P.LAY + .050), edge=.003)
    box("iron_forged", (1.0, .060, .022), (0, y, P.LAY + .046), edge=.004)


DOWN_LONG = min((P.down_pin(i / 200) - V(P.DOWN_SHAFT)).length for i in range(200)) - .140


def upright():
    with moving("upright", (0, 0, 0), spin="z", ratio=.5):
        bevel("bronze", 48, 24, .0085, (0, 0, P.SHAFT), (0, 0, 1), (1, 0, 0), gap=True, bore=.030, hub=.070)
        lathe("iron_forged", [(0, 1.56), (.030, 1.56), (.030, 1.78), (.034, 1.79), (.034, 1.97), (.040, 1.985), (.040, 2.02), (.032, 2.04), (.028, 2.45), (.036, 2.49), (.028, 2.53), (.030, 2.90), (.034, 2.92), (.034, 3.62), (.026, 3.63), (.026, 3.86), (0, 3.86)], sides=24)
        for side in (-1, 1):
            z = P.ROD_Z[side > 0] - .052
            line = P.groove(lambda u: P.on_rod(P.star_pin(side, u), (0, 0), P.STAR_ROD), round_turn(side))
            with placed((0, 0, z)):
                groove_cam(line, .040, None, hub=.080, bore=.034, spokes=12, back="bronze", face="steel")


def middle_stand():
    """The third arch, between the presses: it holds the upright shaft and two bearings of the main shaft."""
    clear, spring = 1.10, 2.30
    for y in (-.27, .27):
        for s in (-1, 1):
            stack("stone_cut", [(0, F), (0, F + .10), (.015, F + .12), (.030, F + .15)], .20, .20, (s * (clear / 2 + .035), y, 0), edge=.005)
        with placed((0, y, F + .15), QUARTER):
            forged_arch(clear, 0, spring - F - .15, .046, .062, (0, 0, 0), sharp=1.0, twisted=(1.55, 1.90), collar_=.90, slim=.72)
    peak = tip(clear, spring)
    for s in (-1, 1):
        x = s * .585
        for z, h in ((P.SHAFT - .125, .040), (P.LAY - .072, .034), (2.30, .022)):
            box("iron_forged", (.044, .52, h), (x, 0, z), edge=.004)
        plate("bronze", hull([(0, 0, .050), (-.075, -.045, .012), (.075, -.045, .012)]), .050, (x, 0, P.LAY), SIDE, holes=[circle(.031, 22)], edge=.003)
    for z, w in ((1.90, .60), (peak - .02, .10)):                 # bridges with the bearings of the upright shaft
        if z < 2:
            line = pointed(1.10, z - .13, 12, 1.4)
            for y in (-.27, .27):
                bar = [(-.56, -.012), (.56, -.012), (.56, .012), (-.56, .012)]
                plate("iron_forged", bar, .030, (0, y, z), X90, edge=.003)
        spider = []
        for i in range(4):
            q = pi / 4 + pi / 2 * i
            for d, r in ((-.16, .085), (-.03, .30 if z < 2 else .29), (.03, .30 if z < 2 else .29), (.16, .085)):
                spider.append((r * math.cos(q + d), r * math.sin(q + d)))
        plate("iron_forged", spider, .020, (0, 0, z + .016), holes=[circle(.036, 24)], edge=.003)
        lathe("bronze", [(.0345, z - .030), (.056, z - .030), (.060, z - .020), (.060, z + .006), (.072, z + .010), (.072, z + .034), (.060, z + .040), (.056, z + .070), (.0345, z + .070), (.0345, z - .030)], sides=28)
    for y in (-.27, .27):                                         # the tips lean to the bearing
        sweep("iron_forged", bent([(0, y, peak + .03), (0, y * .75, peak + .06), (0, y * .25, peak + .01)], .06, 6), rect(.030, .014), edge=.002)


def line_drive():
    """The west wheel of the line over the main shaft, and the others."""
    x = -P.CX
    with moving("line_1", (x, 0, 0), spin="z", ratio=1 / 3):
        bevel("bronze", 42, 14, .0085, (0, 0, P.SHAFT), (0, 0, 1), (1, 0, 0), gap=True, bore=.024, hub=.055)
        lathe("iron_forged", [(0, 1.52), (.024, 1.52), (.024, 2.36), (.030, 2.37), (.030, 2.39), (.010, 2.42), (0, 2.42)], sides=20)
        chain_wheel(7, P.LOW)
    for z, r in ((1.74, 0), (2.33, 0)):                           # arms from the west wall
        for y in (-.13, .13):
            sweep("iron_forged", bent([(-P.WALL_IN, y, z), (x - .30, y, z), (x, y * .35, z)], .2, 8), rect(.030, .018), edge=.003)
        lathe("bronze", [(.024, -.032), (.052, -.028), (.056, -.018), (.056, .018), (.052, .028), (.024, .032)], (x, 0, z), sides=22)
        plate("iron_forged", [(-.17, -.09), (.17, -.09), (.21, 0), (.17, .09), (-.17, .09), (-.21, 0)], .014, (-P.WALL_IN + .007, 0, z), Matrix(((0, 0, 1, 0), (1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 0, 1))), edge=.003)
        for y in (-.15, .15):
            for q in (-.055, .055):
                bolt((-P.WALL_IN + .014, y, z + q), towards((1, 0, 0)), .020)
    with placed((-P.WALL_IN, -.13, 1.74)):                        # a scrolled strut under the lower one, beside the shaft
        m = Matrix(((1, 0, 0, 0), (0, 0, -1, 0), (0, 1, 0, 0), (0, 0, 0, 1)))
        bracket("iron_forged", .84, .62, .026, .020, (0, 0, -.012), m)
    corners = {2: (P.WX, P.Y1 - P.R), 3: (P.WX, P.Y2() + P.R), 4: (P.EX, P.Y2() + P.R), 5: (P.EX, P.YN - P.R), 6: (-P.CX, P.YN - P.R)}
    for i, (x, y) in corners.items():
        z = corner(i)[2]
        with moving(f"line_{i}", (x, y, z), spin="z", ratio=1 / 3):
            with placed((-x, -y, -z)):
                with placed((x, y, 0)):
                    chain_wheel(i, z)
        low = z < 3
        if low:                                                   # a turned column of iron from the floor
            lathe("iron_forged", [(0, F), (.115, F), (.115, F + .014), (.075, F + .026), (.050, F + .060), (.034, F + .15), (.030, F + .16), (.040, F + .185), (.030, F + .21), (.026, F + .80), (.036, F + .83), (.026, F + .86), (.024, z - .20), (.036, z - .17), (.036, z - .13), (.022, z - .115), (.022, z + .06), (0, z + .06)], (x, y, 0), sides=24)
            for q in range(4):
                a = pi / 4 + pi / 2 * q
                bolt((x + .095 * math.cos(a), y + .095 * math.sin(a), F + .018), None, .018)
        else:                                                     # hangs from the roof on a stem with three struts
            top = P.roof_at(x, P.BOARD)
            lathe("iron_forged", [(0, z - .11), (.012, z - .10), (.034, z - .075), (.022, z - .06), (.022, z + .12), (.034, z + .15), (.022, z + .18), (.020, top + .02), (0, top + .02)], (x, y, 0), sides=18)
            for q in range(3):
                a = 2 * pi * q / 3 + .5
                e = V((x + .42 * math.cos(a), y + .42 * math.sin(a), 0))
                e.z = P.roof_at(e.x, P.BOARD) - .004
                path = bent([(x, y, z + .20), (x + (e.x - x) * .35, y + (e.y - y) * .35, z + .20 + (e.z - z) * .35), e[:]], .15, 6)
                sweep("iron_forged", path, .011, round_=0)
        lathe("bronze", [(.022, 0), (.040, 0), (.040, .014), (.030, .024), (.022, .024)], (x, y, z + .028), sides=20)


def corner(i):
    """(x, y, z) of the chain in the middle of a corner."""
    pts = P._corners(P.Y2())
    c = pts[i]
    return min((P.spot(k / 40)[0] for k in range(P.CLIPS * 40)), key=lambda p: math.dist(p[:2], c))


def chain_wheel(i, z):
    """Twenty-four seats for the pins of the chain, which hang under it; round arms like a church window."""
    teeth, r = 24, P.R
    centres = {2: (P.WX, P.Y1 - P.R), 3: (P.WX, P.Y2() + P.R), 4: (P.EX, P.Y2() + P.R), 5: (P.EX, P.YN - P.R), 6: (-P.CX, P.YN - P.R), 7: (-P.CX, 0)}
    c = V(centres[i])
    s = min((k * P.LINK for k in range(P.CLIPS * P.EACH)), key=lambda q: math.dist(P.spot(q)[0][:2], P._corners(P.Y2())[i]))
    p = P.spot(s)[0]
    first = math.atan2(p.y - c.y, p.x - c.x)
    step, line = 2 * pi / teeth, []
    for k in range(teeth):
        a = first + k * step
        for q in (-1, 0, 1):
            b = pi + q * 1.0
            x, y = r + .0095 * math.cos(b), -.0095 * math.sin(b)
            line.append((x * math.cos(a) - y * math.sin(a), x * math.sin(a) + y * math.cos(a)))
        for f in (.40, .60):
            line.append(((r + .016) * math.cos(a + f * step), (r + .016) * math.sin(a + f * step)))
    plate("iron_forged", line, .0065, (0, 0, z - .0145), holes=[circle(r - .050, 72)], edge=.001)
    tube("bronze", (0, 0, z - .024), (0, 0, z - .012), r - .030, r - .052, 72)
    for k in range(6):
        a = 2 * pi * k / 6
        e, n = V((math.cos(a), math.sin(a))), V((-math.sin(a), math.cos(a)))
        plate("iron_forged", [(e * q + n * w)[:] for q, w in ((.03, -.018), (.14, -.010), (r - .12, -.008), (r - .045, -.026), (r - .045, .026), (r - .12, .008), (.14, .010), (.03, .018))], .010, (0, 0, z - .020), edge=.002)
    lathe("bronze", [(.022, z - .055), (.044, z - .050), (.048, z - .040), (.048, z - .002), (.040, z + .006), (.022, z + .008), (.022, z - .055)], sides=24)


# ------------------------------------------------------------------------------------------------ ink

def ink_pot():
    """The pipe brings the ink into a copper pot on a pointed arch over the west belt; from there it runs down the post and
    under the floor to both presses, where it rises again by its own height."""
    x, y = -P.PRESS, -5.72
    with placed((x, -6.5, 2.5)):
        pipe_1.make()
    lathe("copper_old", [(.19, -.02), (.200, -.02), (.214, 0), (.200, .02), (.190, .05), (.105, .16), (.060, .19), (.05, .22), (0, .22)], (x, -6.0, 2.5), towards((0, 1, 0)), sides=36)
    with placed((x, y, 0)):
        lathe("copper", [(0, 2.14), (.050, 2.14), (.11, 2.165), (.175, 2.225), (.205, 2.31), (.210, 2.40), (.210, 2.62), (.216, 2.63), (.216, 2.65), (0, 2.65)], sides=40)
        lathe("bronze", [(.216, 2.632), (.226, 2.634), (.230, 2.645), (.222, 2.662), (.200, 2.690), (.150, 2.735), (.080, 2.775), (.030, 2.795), (.022, 2.81), (.034, 2.83), (.040, 2.85), (.026, 2.88), (.010, 2.90), (0, 2.91)], sides=40)
        for z in (2.325, 2.60):
            lathe("iron_forged", [(.205, z - .016), (.217, z - .016), (.217, z + .016), (.205, z + .016)], sides=40)
        w = .505
        for q in (-.13, .13):
            with placed((0, q, F), QUARTER):
                forged_arch(2 * w - .034, 0, 1.33, .030, .034, (0, 0, 0), sharp=.72, collar_=.95, slim=.9)
        for a in range(8):                                        # the pot sits in a basket of straps
            t = 2 * pi * a / 8 + pi / 8
            path = [(.215 * math.cos(t), .215 * math.sin(t), 2.33), (.200 * math.cos(t), .200 * math.sin(t), 2.25), (.135 * math.cos(t), .135 * math.sin(t), 2.168), (.05 * math.cos(t), .05 * math.sin(t), 2.125)]
            sweep("iron_forged", path, rect(.018, .006), edge=0)
        lathe("iron_forged", [(0, 2.085), (.05, 2.085), (.062, 2.095), (.062, 2.118), (.05, 2.132), (0, 2.132)], sides=20)
        for q in (-1, 1):
            sweep("iron_forged", [(0, q * .13, 2.095), (0, 0, 2.10)], rect(.030, .016), edge=.002)
        # the thin pipe
        path = bent([(.02, 0, 2.15), (.02, 0, 2.02), (w + .075, 0, 1.94), (w + .075, 0, F)], .07, 8)
        sweep("copper", path, .021, round_=3)
        for z in (F + .02, .75, 1.40, 1.86):
            lathe("bronze", [(.021, -.018), (.030, -.016), (.033, -.008), (.033, .008), (.030, .016), (.021, .018)], (w + .075, 0, z), sides=16)
        lathe("iron_forged", [(.022, 0), (.060, 0), (.058, .008), (.030, .016), (.022, .016)], (w + .075, 0, F), sides=20)
        # a glass at its side shows how much ink there is
        for z in (2.36, 2.56):
            rod("bronze", (0, -.205, z), (0, -.245, z), .012, 12)
        rod("glass_blue", (0, -.240, 2.36), (0, -.240, 2.56), .009, 12)


# ------------------------------------------------------------------------------------------------ along the walls

def type_case(side, y, seed):
    """A compositor's desk: a sloping case with many small rooms full of type, drawers under it, a galley with set lines."""
    n = random.Random(seed)
    deep, wide = .58, 1.00
    back = P.WALL_IN - .03
    with placed((side * (back - deep / 2), y, F), turned(0, 0, -side * pi / 2)):      # its front looks to -y
        for x in (-wide / 2 + .035, wide / 2 - .035):
            for q in (-deep / 2 + .035, deep / 2 - .035):
                timber("oak_dark", (x, q, 0), (x, q, .92 if q < 0 else 1.18), .055, .055, .009, .08)
            box("oak_dark", (.030, deep - .10, .070), (x, 0, .16), edge=.004)
        box("oak_dark", (wide - .08, .030, .060), (0, deep / 2 - .035, .16), edge=.004)
        for i in range(4):                                        # flat drawers with letter plates
            z = .30 + .145 * i
            box("oak", (wide - .125, deep - .06, .132), (0, .004, z + .072), edge=.004)
            for x in (-.26, .26):
                sweep("bronze", [(x + .035 * math.cos(t), -deep / 2 + .012 - .022 * math.sin(t), z + .075 - .012 * math.sin(t)) for t in (pi * k / 8 for k in range(9))], .0045, round_=0)
            plate("bronze", [(-.05, -.018), (.05, -.018), (.062, 0), (.05, .018), (-.05, .018), (-.062, 0)], .004, (0, -deep / 2 + .032, z + .075), X90, edge=.001)
        with placed((0, 0, 1.045), turned(math.atan2(.26, deep - .07))):
            box("oak_dark", (wide + .02, deep + .06, .022), (0, 0, 0), edge=.004)
            nx, ny = 9, 5
            w, d = (wide - .02) / nx, (deep + .02) / ny
            for i in range(nx + 1):
                box("oak", (.010, deep + .03, .046), (-wide / 2 + .01 + w * i, 0, .034), edge=.0015)
            for j in range(ny + 1):
                box("oak", (wide - .01, .010, .046), (0, -deep / 2 - .01 + d * j, .034), edge=.0015)
            for i in range(nx):                                   # the type: heaps of thin sticks
                for j in range(ny):
                    x0, y0 = -wide / 2 + .01 + w * (i + .5), -deep / 2 - .01 + d * (j + .5)
                    many(lambda: box("lead", (.011, .036, .011), edge=0), [at((x0 + n.uniform(-.034, .034), y0 + n.uniform(-.030, .030), .018 + n.uniform(0, .022)), turned(n.uniform(-.3, .3), 0, n.uniform(0, 3.1))) for _ in range(6)])
        # the galley: a tray leaning on the back of the desk
        with placed((.0, deep / 2 - .02, 1.27), turned(math.radians(66))):
            box("oak", (.40, .30, .014), edge=.003)
            for s in (-1, 1):
                box("bronze", (.008, .30, .022), (s * .200, 0, .012), edge=.001)
            box("bronze", (.40, .008, .022), (0, -.150, .012), edge=.001)
            for r in range(7):
                box("lead", (.34 - (.12 if r == 6 else 0), .024, .016), (-(.06 if r == 6 else 0), .10 - .032 * r, .015), edge=.0015)
        box("oak_dark", (wide + .03, .030, .10), (0, deep / 2 + .005, 1.20), edge=.004)


def paper_shelf(side, y):
    """Reams of paper, tied, on an open shelf."""
    n = random.Random(int(y * 10) + side)
    deep, wide = .46, 1.10
    with placed((side * (P.WALL_IN - .03 - deep / 2), y, F), turned(0, 0, -side * pi / 2)):
        for x in (-wide / 2, wide / 2):
            shape = [(-deep / 2, 0), (-deep / 2 + .07, 0), (-deep / 2 + .10, .06), (deep / 2 - .10, .06), (deep / 2 - .07, 0), (deep / 2, 0), (deep / 2, 1.42), (deep / 2 - .10, 1.56), (0, 1.48), (-deep / 2, 1.30)]
            plate("oak_dark", shape, .034, (x, 0, 0), SIDE, edge=.004, grain=1)
        for z in (.16, .60, 1.04):
            box("oak_dark", (wide, deep - .02, .028), (0, 0, z), edge=.004)
            x = -wide / 2 + .08
            while x < wide / 2 - .30:
                w = n.uniform(.24, .32)
                high = n.uniform(.10, .30)
                q = 0
                while q < high:
                    t = n.uniform(.05, .075)
                    box("paper", (w, deep - .10, t - .003), (x + w / 2 + n.uniform(-.006, .006), n.uniform(-.012, .012), z + .014 + q + t / 2), turned(0, 0, n.uniform(-.03, .03)), edge=.002)
                    q += t
                box("rope", (.010, deep - .085, q + .004), (x + w / 2, 0, z + .014 + q / 2), edge=.002)
                x += w + n.uniform(.03, .10)


def key_cage():
    """A slim lectern of bronze between the presses with the heart in a cage of pointed arches, open to the south."""
    y = -3.02
    with placed((0, y, F)):
        for k, (w, h) in enumerate(((.44, .06), (.34, .05))):
            prism("stone_cut", circle(w / 2 * 1.08, 8, start=pi / 8), .06 * k, .06 * k + h, .006)
        z = .11
        lathe("bronze", [(0, z), (.115, z), (.115, z + .014), (.080, z + .030), (.046, z + .075), (.034, z + .16), (.044, z + .185), (.030, z + .21), (.028, z + .45), (.034, z + .60), (.046, z + .625), (.046, z + .645), (.034, z + .67), (.030, z + .72), (.060, z + .80), (.115, z + .845), (.150, z + .860), (.150, z + .882), (0, z + .882)], sides=32)
        for i in range(3):
            q = pi / 2 + 2 * pi * i / 3
            e = V((math.cos(q), math.sin(q), 0))
            curl = scroll(e * .034 + V((0, 0, z + .30)), (0, 0, -1), e, .055, 1.1, 16, .35)
            drawn("bronze", curl, rect(.016, .010), lambda t: 1 - .4 * t)
        base = z + .882
    top = F + base
    with placed(V((0, y, top + .206)) - V(hearth_frame.KEY)):
        hearth_frame.key_clock()
    # the cage: eight bars that close to a tip, a ring half way
    with placed((0, y, top)):
        for i in range(8):
            a = 2 * pi * (i + .5) / 8
            path = [(.138 * math.cos(a), .138 * math.sin(a), 0), (.140 * math.cos(a), .140 * math.sin(a), .30)] + \
                   [((.140 - .140 * (1 - math.cos(t))) * math.cos(a), (.140 - .140 * (1 - math.cos(t))) * math.sin(a), .30 + .19 * math.sin(t)) for t in (pi / 2 * k / 7 for k in range(1, 7))]
            sweep("iron_forged", path, .0045, round_=-1)
        for z in (.02, .30):
            tube("bronze", (0, 0, z - .006), (0, 0, z + .006), .147, .135, 40)
        lathe("bronze", [(0, .478), (.028, .478), (.030, .490), (.014, .505), (.020, .525), (.012, .545), (0, .585)], sides=16)
    mark("slot_key_part", (0, y, top + .206))


def lantern():
    """On the head of the upright shaft's bearing: a small lantern that lights cams and presses. Hangs on a chain from the ridge."""
    z = 4.35
    chain("iron_forged", (0, .02, z + .42), (0, .02, P.roof_at(0) - .55), .07, .007)
    with placed((0, .02, z)):
        lathe("bronze", [(0, -.05), (.03, -.035), (.10, -.010), (.125, 0), (.125, .014), (0, .014)], sides=8)
        lathe("bronze", [(.135, .240), (.140, .246), (.110, .285), (.055, .335), (.030, .375), (.016, .39), (0, .42)], sides=8)
        lathe("bronze", [(.118, .236), (.140, .240), (.118, .246)], sides=8)
        for i in range(8):
            a = 2 * pi * i / 8
            rod("bronze", (.116 * math.cos(a), .116 * math.sin(a), .01), (.122 * math.cos(a), .122 * math.sin(a), .243), .006, 8)
        lathe("hot", [(0, .03), (.016, .035), (.022, .07), (.012, .12), (0, .16)], sides=10)
    mark("light_2", (0, .02, z + .10))


@slim()
def make():
    main_shaft()
    lay_shaft()
    for x in BEARINGS:
        shell(x, P.SHAFT)
        if abs(x) in (3.78, 1.75):
            shaft_stand(x)
    for x in (-2.02,):
        for s in (-1, 1):
            sweep("iron_forged", bent([(x, s * .22, F + .010), (x, s * .16, F + .010), (x, s * .045, P.LAY - .055)], .05, 6), rect(.022, .034), edge=.003)
        plate("bronze", hull([(0, 0, .048), (-.062, -.045, .012), (.062, -.045, .012)]), .046, (x, 0, P.LAY), SIDE, holes=[circle(.031, 22)], edge=.003)
    north_drive()
    upright()
    middle_stand()
    line_drive()
    ink_pot()
    for side in (-1, 1):
        for i, y in enumerate((-5.05, -3.35, -1.62)):
            type_case(side, y, 5 * i + side + 3)
    for side, y in ((1, 2.95), (1, 4.95)):
        paper_shelf(side, y)
    key_cage()
    lantern()
    mark("slot_drive", (-6, 0, P.SHAFT))
