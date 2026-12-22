"""The ways of the goods outside the fire, the outlet for the tar, the heart of the machine and what lies about.

In: a short belt end (its drum at y -2.75), then ten forged rollers in a soft bend of 30 degrees to a plate over the sill of the
door at 240 or 300 degrees. The rollers are free: the belt pushes the row. Out: a fixed blade in the kiln leads the goods from
the turning floor over the north sill onto the start of the belt.
"""
from kiln.const import *
from parts import belt_end, belt_trestle
from hearth import props, dial

SOOT = [(tuple(polar(2.0, math.radians(a), 1.0)), .5, .6) for a in (240, 300, 90)]
BEND, TURN = .19, pi / 6                        # from the start of the bend to its corner; the angle
RADIUS = BEND / math.tan(TURN / 2)
CORNER = V((-1.5, YC - 3.0 * math.sin(pi / 3), 0))
IN = V((math.cos(pi / 3), math.sin(pi / 3), 0))       # into the west door
START = CORNER.y - BEND
ARC = RADIUS * TURN
WAY = ARC + (3.0 - BEND - 2.085)                      # length of the roller way
ROLL, WIDE = .0275, .704


def along(s, off=0.0):
    """A point of the western way, s metres from the start of the bend, `off` to its right, and its direction."""
    if s < 0:
        p, a = V((-1.5, START + s, 0)), pi / 2
    elif s < ARC:
        t = s / RADIUS
        p, a = V((-1.5 + RADIUS * (1 - math.cos(t)), START + RADIUS * math.sin(t), 0)), pi / 2 - t
    else:
        p, a = CORNER + IN * (BEND + s - ARC), pi / 3
    return p + V((math.sin(a), -math.cos(a), 0)) * off, a


ROLLS = [ARC * (i / 3) for i in range(4)] + [ARC + (WAY - ARC - .035) * (i + 1) / 6 for i in range(6)]


def roller_way(m):
    """m 1: the western one; -1: its mirror image in the east."""
    def P(s, off, z):
        p, _ = along(s, off)
        return V((m * p.x, p.y, z))
    for i, s in enumerate(ROLLS):
        p, a = along(s)
        with moving(f"roller_{'w' if m > 0 else 'e'}_{i}", (m * p.x, p.y, 1.0 - ROLL), turned(0, 0, m * (a - pi / 2)), spin="x", way=-1, radius=ROLL):
            lathe("iron_forged", [(0, -WIDE / 2), (ROLL, -WIDE / 2), (ROLL, WIDE / 2), (0, WIDE / 2)], turn=Y90, sides=12)
    n = 14
    for off in (-1, 1):
        x = off * (WIDE / 2 + .024)
        # oak cheek with an iron band on top, bronze eyes for the rollers
        run = [P(-.045 + (WAY + .045 - .012) * i / n, x, .960) for i in range(n + 1)]
        sweep("oak", run, rect(.034, .125), edge=.004, rounds=1)
        sweep("iron_forged", [p + UP * .0645 for p in run], rect(.036, .005), edge=0)
        for s in ROLLS:
            p, a = along(s, x)
            d = V((m * math.sin(a), -math.cos(a), 0)) * off
            lathe("bronze", [(.0092, 0), (.019, 0), (.017, .008), (.0092, .009)], V((m * p.x, p.y, 1.0 - ROLL)) + d * .017, towards(d), sides=12)
        # a guard rail on forged posts leads the goods round the bend
        guard = [P(-.04 + (WAY + .03) * i / n, off * (WIDE / 2 + .044), 1.105) for i in range(n + 1)]
        forged(guard, (0, 0, 1), .026, .008)
        for s in (.0, .30, .60, .90):
            p, a = along(s, off * (WIDE / 2 + .055))
            q = V((m * p.x, p.y, 0))
            d = V((m * math.sin(a), -math.cos(a), 0)) * off
            forged([q + UP * .915 - d * .006, q + UP * 1.02 - d * .006, q + UP * 1.055 + d * .010, q + UP * 1.105 + d * .000], V((-d.y, d.x, 0)), .020, .008)
            ps.nail(q + UP * .955 - d * .001, d, .013)
    # two trestles of oak with a pointed brace
    for s in (.10, .74):
        p, a = along(s)
        with placed((m * p.x, p.y, 0), turned(0, 0, m * (a - pi / 2))):
            half = WIDE / 2 + .024
            for t in (-1, 1):
                foot_stone(t * half, 0, .075, .135, .135)
                ps.timber("oak", (t * half, 0, .075), (t * half, 0, .898), .056, .070, .009, .10)
                ps.shoe(t * half, 0, .056, .070, .078, .075, .005)
            ps.timber("oak", (-half + .028, 0, .640), (half - .028, 0, .640), .046, .075, .008, .06)
            reach = half - .028
            curve = ps.quarter(reach, .30, 8)[0]
            for t in (-1, 1):
                shape = [(t * (q - reach), .602 + z) for q, z in curve]
                sweep("oak", [(x, 0, z) for x, z in shape], rect(.036, .040), edge=.004, rounds=1)
    # the plate over the sill, on the stone, its tongue close over the floor
    d = V((m * IN.x, IN.y, 0))
    with placed(polar(0, 0), turned(0, 0, m * -TURN)):
        sill_plate(-1)


def sill_plate(s):
    """From the way (or the belt) to the turning floor. s -1: south side, 1: north."""
    outer = 2.085 if s < 0 else 2.198
    shape = [(1.735, .9965), (1.80, .990), (outer - .02, .990), (outer, .985), (outer, .9765), (1.80, .980), (1.735, .9925)]
    rings("steel", [[(x, s * r, z) for r, z in shape] for x in (-.352, .352)], .001)
    for x in (-.3555, .3555):           # low cheeks of iron lead into the door
        box("iron_forged", (.007, outer - 1.86, .085), (x, s * (outer + 1.86) / 2, 1.030), edge=.002, rounds=1)
        box("iron_forged", (.030, .20, .052), (x * .96, s * 1.96, .953), edge=.003, rounds=1)


def blade():
    """The fixed plough: it stands a finger above the floor behind the north door and turns the goods out."""
    line = [polar(.72, math.radians(118)), polar(1.05, math.radians(113)), polar(1.40, math.radians(107)), polar(1.74, math.radians(102))]
    line = [V((p.x, p.y, 1.115)) for p in line]
    forged(line, (0, 0, 1), .180, .014)
    rod("iron_forged", line[0] + UP * -.09, line[0] + UP * .22, .014, 8, 0)
    forged([line[0] + UP * .20, V((line[0].x * .7, YC + (line[0].y - YC) * .9, 1.33)), polar(.60, math.radians(118), 1.33)], (0, 0, 1), .030, .014)
    forged([line[-1] + UP * .05, polar(1.79, math.radians(101.5), 1.165)], (0, 0, 1), .05, .012)


def out_way():
    with placed(turn=turned()):
        with placed(C):
            sill_plate(1)
    with placed((0, 3, 0), turned(0, 0, pi)):
        belt_end.make("belt_out_1_start", "iron_forged", .45, start=True)
    with placed((0, 2.75, 0)):
        belt_trestle.make()


def tar():
    """What the gutter gathers goes down a thin pipe into the closed end of the big one."""
    x, r, wall_ = -1.5, .200, .010
    y0, y1 = 2.44, 2.9995
    dome = [(0, y0 - .085), (.070, y0 - .078), (.130, y0 - .055), (.175, y0 - .022), (r, y0 + .02)]
    body = dome + [(r, 2.60), (r + .007, 2.606), (r + .009, 2.615), (r + .007, 2.624), (r, 2.630), (r, y1), (r - wall_, y1), (r - wall_, y0 + .05), (0, y0)]
    turn = towards((0, 1, 0))
    lathe("copper_old", body, (x, 0, 2.5), turn, sides=40)
    lathe("iron_forged", [(r, 2.955), (r + .024, 2.955), (r + .028, 2.960), (r + .028, 2.992), (r + .024, 2.9965), (r, 2.9965)], (x, 0, 2.5), turn, sides=40)
    lathe("leather", [(r, 2.9965), (r + .021, 2.9965), (r + .021, y1), (r, y1)], (x, 0, 2.5), turn, sides=40)
    lug = [(-.030, r + .020), (.030, r + .020), (.026, r + .050), (.012, r + .066), (-.012, r + .066), (-.026, r + .050)]
    plate("iron_forged", lug, .014, (x, 2.982, 2.5), X90, edge=.002)
    lathe("iron_forged", [(r, y0 + .035), (r + .006, y0 + .035), (r + .006, y0 + .065), (r, y0 + .065)], (x, 0, 2.5), turn, sides=40)
    # two brackets from the north-western wall carry it: an arm under it, a tie from the brick above and a strap round it
    for y, a in ((2.56, 126), (2.86, 116)):
        low, high = polar(2.0, math.radians(a), 2.50 - r - .045), polar(2.0, math.radians(a), 3.12)
        seat, crown = V((x, y, 2.50 - r - .030)), V((x, y, 2.50 + r + .018))
        forged([low, seat + V((0, 0, -.012)), V((x - r + .03, y, seat.z + .045))], (0, 1, 0), .060, .030)
        forged([high, crown], (1, 0, 0), .034, .022)
        for p in (low, high):
            u_ = (p - polar(0, 0, p.z)).normalized()
            with placed(p, towards(u_)):
                lathe("iron_forged", [(0, -.01), (.065, -.01), (.065, .018), (0, .026)], sides=8)
        lathe("iron_forged", [(r, -.022), (r + .012, -.022), (r + .012, .022), (r, .022)], (x, y, 2.5), turn, sides=32)
    # funnel under the gutter, a swan neck, a cock of bronze
    top = polar(2.545, math.radians(120.0))
    line = drive.bent([(top.x, top.y, 3.36), (top.x, top.y, 3.12), (x, 2.60, 2.98), (x, 2.60, 2.69)], .10, 7)
    sweep("copper_old", line, .032, round_=2)
    lathe("copper_old", [(.030, 3.30), (.034, 3.30), (.056, 3.385), (.060, 3.415), (.054, 3.415), (.030, 3.31)], (top.x, top.y, 0), sides=20)
    lathe("iron_forged", [(.030, 2.688), (.075, 2.688), (.078, 2.694), (.078, 2.708), (.050, 2.716), (.040, 2.735), (.030, 2.740)], (x, 2.60, 0), sides=20)
    lathe("bronze", [(.031, 2.800), (.043, 2.803), (.050, 2.825), (.050, 2.845), (.043, 2.867), (.031, 2.870)], (x, 2.60, 0), sides=20)
    rod("bronze", (x, 2.60, 2.835), (x - .095, 2.60, 2.835), .010, 10, 0)
    box("bronze", (.012, .100, .018), (x - .095, 2.60, 2.835), edge=.003, rounds=1)


def heart_():
    """On the tall south-eastern buttress; on its south-western twin a lantern."""
    a = CORNERS[9]
    heart(polar(2.3775, a, 1.62), a - pi)
    b = CORNERS[8]
    u = V((math.cos(b), math.sin(b), 0))
    with placed(polar(2.3775, b, 1.86), turned(0, 0, b + pi)):       # x inwards
        line = [(0, 0, -.13), (-.012, 0, -.06), (-.06, 0, .02), (-.13, 0, .055), (-.20, 0, .055)] + [(p - .20, 0, .055 + q) for p, q in frame.curl((0, 0), pi, .030, 1.1, 1, 14)]
        forged(line, (0, 1, 0), .022, .010)
        plate("iron_forged", [(-.020, -.20), (0, -.23), (.020, -.20), (.020, .05), (0, .08), (-.020, .05)], .008, (-.004, 0, 0), drive.YZ, edge=.002, rounds=1)
        for z in (-.18, .03):
            ps.nail((-.008, 0, z), (-1, 0, 0), .016)
    p = polar(2.3775 + .175, b, 1.895)
    dial.lantern(p)


def green_bricks():
    """Bricks on a pallet, stacked with gaps as a burner sets them."""
    with placed((2.38, -2.02, 0), turned(0, 0, .06)):
        for y in (-.24, .24):
            box("oak", (.74, .07, .06), (0, y, .030), edge=.004, rounds=1)
        for i in range(5):
            box("oak", (.130, .66, .022), ((i - 2) * .150, 0, .071), edge=.003, rounds=1)
        z = .082
        for layer in range(6):
            across = layer % 2
            for i in range(3 if across else 6):
                for j in range(5 if across else 2):
                    if layer == 5 and (i + j) % 3 or layer == 4 and i == 5:
                        continue
                    p = ((i - 1) * .232, (j - 2) * .118, z + .034) if across else ((i - 2.5) * .118, (j - .5) * .270, z + .034)
                    size = (.215, .102, .065) if across else (.102, .215, .065)
                    box("brick_fire", size, (p[0] + dice().uniform(-.006, .006), p[1] + dice().uniform(-.006, .006), p[2]), turned(0, 0, dice().uniform(-.04, .04)), edge=.004, rounds=1)
            z += .067


def make():
    for m, name in ((1, "belt_in_1_end"), (-1, "belt_in_2_end")):
        with placed((-1.5 * m, -3, 0)):
            belt_end.make(name, "oak", .25)
        with placed((-1.5 * m, -2.78, 0)):
            belt_trestle.make()
        roller_way(m)
    out_way()
    blade()
    tar()
    heart_()
    green_bricks()
    props.tub((-2.44, -1.30, 0))
    thrift()
