"""The cylinder with its steam pipes, the valve gear and the condenser.

Steam comes over from the boiler, past the throttle, into two valve boxes: one above, one below the piston. The plug rod
swings two arbors between the piers of the bridge, and their arms lift and drop the valve in each box. Spent steam falls
down the second pipe, runs along the floor to the condenser, a copper-bound tub of cold water under the arch, and the
pump on the beam's northern arm draws it off.
"""
from . import sizes as s
from .moves import place
from .shapes import *

BASE, LOW, HIGH = 2.45, 2.62, 5.45      # top of the plinth, the cylinder's flanges
R = .60
BOX_Y = -3.045
BOXES = (5.05, 2.98)                    # the two valve boxes
STEAM_X = -1.25
TUB = (0.0, s.PUMP_Y)
GUARD = "iron_forged"


def make():
    plinth()
    cylinder()
    steam()
    gear_()
    condenser()
    lean()
    mark("smoke_2", (.40, s.CYL_Y - .30, 6.2))


def plinth():
    """Four pointed openings in dressed stone carry the cylinder."""
    with placed((0, s.CYL_Y, 0)):
        stack("stone_cut", [(0, 0), (0, .16), (.05, .24)], 1.84, 1.60, edge=.012)
        for k in range(4):
            wide, off = (1.64, .70 - .15) if k % 2 == 0 else (1.40, .82 - .15)
            with placed(turn=turned(0, 0, pi / 2 * k)):
                for q in (-1, 1):
                    clear = .80 if k % 2 == 0 else .72
                    half = pointed(clear, 1.10, 8)[8:]
                    edge_ = wide / 2 if k % 2 == 0 else wide / 2 - .305
                    shape = [(edge_, .245), (edge_, 2.14), (.003, 2.14)] + [(max(.003, x), z) for x, z in half] + [(clear / 2, .245)]
                    plate("stone_cut", [(q * x, z) for x, z in shape][::q], .30, (0, -off, 0), FRONT, edge=.010, rounds=1, grain=2)
                line = [(x, -off - .15, z) for x, z in outward(pointed(.80 if k % 2 == 0 else .72, 1.10, 8), .06)]
                sweep("stone_cut", line, circle(.030, 8))
        stack("stone_cut", [(.10, 2.145), (.0, 2.23), (0, 2.36), (.03, BASE)], 1.86, 1.62, edge=.010)


def cylinder():
    with placed((0, s.CYL_Y, 0)):
        lathe("iron_cast", [(.40, BASE), (.76, BASE), (.76, BASE + .06), (.70, BASE + .09), (.64, BASE + .13), (.64, LOW), (.70, LOW), (.70, LOW + .055), (.40, LOW + .055)], sides=48)
        n = 26                                      # oak staves keep the heat in
        for i in range(n):
            a, b = 2 * pi * (i + .02) / n, 2 * pi * (i + .98) / n
            mid = (a + b) / 2
            points = [(r * math.cos(t), r * math.sin(t), z) for z in (LOW + .055, HIGH - .055) for r, t in ((R - .04, a), (R, a), (R + .012, mid), (R, b), (R - .04, b))]
            finish(raw(points, [(4, 3, 2, 1, 0), (5, 6, 7, 8, 9)] + [(q, (q + 1) % 5, (q + 1) % 5 + 5, q + 5) for q in range(5)]), "oak", None, .004, rounds=1, grain=2, sharp=25)
        for z in (LOW + .22, LOW + .92, LOW + 1.88, HIGH - .24):
            lathe("bronze", [(R, z - .040), (R + .022, z - .038), (R + .022, z + .038), (R, z + .040)], sides=52)
            box("iron_forged", (.060, .045, .10), (R * math.cos(.6) + .035, R * math.sin(.6) + .025, z), turned(0, 0, .6), edge=.004, rounds=1)
        lathe("iron_cast", [(.40, HIGH - .055), (.72, HIGH - .055), (.72, HIGH), (.40, HIGH)], sides=48)
        lathe("bronze", [(.40, HIGH), (.72, HIGH), (.72, HIGH + .045), (.66, HIGH + .055), (.60, HIGH + .10), (.42, HIGH + .17), (.24, HIGH + .20), (.20, HIGH + .23), (.20, HIGH + .30), (.225, HIGH + .32), (.225, HIGH + .36), (.0, HIGH + .36)], sides=48)
        for z in (LOW + .055, HIGH + .045):
            for i in range(16):
                a = 2 * pi * (i + .5) / 16
                drive.nut((.675 * math.cos(a), .675 * math.sin(a), z - (.0 if z > 4 else 0)), None, .036)
        # the gland through which the piston rod slides
        lathe("bronze", [(.052, HIGH + .30), (.190, HIGH + .36), (.190, HIGH + .39), (.110, HIGH + .40), (.098, HIGH + .50), (.115, HIGH + .53), (.100, HIGH + .56), (.052, HIGH + .53)], sides=28)
        for q in (-1, 1):
            rod("iron_forged", (q * .15, 0, HIGH + .34), (q * .15, 0, HIGH + .47), .014, 10, edge=0)
            drive.nut((q * .15, 0, HIGH + .39), None, .034)
        drive.oil_cup((.30, .10, HIGH + .19), 2.2)
        drive.oil_cup((-.30, -.10, HIGH + .19), 2.2)
        # drain cock
        rod("bronze", (.60, -.25, LOW + .13), (.80, -.33, LOW + .13), .025, 12, edge=0)
        lathe("bronze", [(0, -.05), (.035, -.05), (.040, .03), (.02, .05), (.015, .09), (0, .09)], (.80, -.33, LOW + .13), sides=12)


def flange(place_, way, r, count=6):
    lathe("bronze", [(r - .01, -.030), (r + .045, -.030), (r + .050, -.024), (r + .050, .024), (r + .045, .030), (r - .01, .030)], place_, towards(way), sides=28)
    with placed(place_, towards(way)):
        for i in range(count):
            a = 2 * pi * (i + .5) / count
            for q in (-1, 1):
                stud(((r + .028) * math.cos(a), (r + .028) * math.sin(a), q * .030), None if q > 0 else turned(pi), .013)


def copper(path, r, bend, rings=(), surface="copper_old"):
    sweep(surface, bent(path, bend, 8), circle(r, 18))
    for p, way in rings:
        flange(p, way, r)


def steam():
    z, r = 5.72, .115
    y = BOX_Y - .01
    copper([(0, -7.95, 5.25), (0, -7.95, z), (STEAM_X, -6.95, z), (STEAM_X, y, z), (-.16, y, z), (-.16, y, BOXES[0] + .2)], r, .24,
           [((0, -7.95, 5.42), UP), ((STEAM_X, -6.2, z), (0, 1, 0)), ((STEAM_X, -3.55, z), (0, 1, 0)), ((-.16, y, 5.36), UP)])
    # the throttle: a round body with its arm, moved by the governor's long rod
    ty = -4.50
    lathe("bronze", [(r, -.17), (r + .05, -.16), (r + .05, -.13), (r + .02, -.11), (r + .055, 0), (r + .02, .11), (r + .05, .13), (r + .05, .16), (r, .17)], (STEAM_X, ty, z), towards((0, 1, 0)), sides=28)
    x = STEAM_X - r - .02
    lathe("bronze", [(0, 0), (.055, 0), (.055, .05), (.03, .07), (.022, .12), (0, .12)], (x, ty, z), towards((-1, 0, 0)), sides=16)
    a, b = V((x - .10, ty, z)), V((x - .10, ty + .06, z - .36))
    plate("iron_forged", hull([(0, 0, .032), (.06, -.36, .022)], 6), .016, a, SIDE, edge=.002, rounds=1)
    pin_x(.011, .03, b.y, b.z, x=b.x)
    from .wheels import GOV, THROTTLE
    end = V((GOV, *THROTTLE))
    way = (end - b).normalized()
    b = b + V((-.025, 0, 0))
    rod("iron_forged", b, end, .013, 10, edge=0)
    for p, d in ((b, way), (end, -way)):
        lathe("iron_forged", [(.013, .04), (.022, .05), (.022, .12), (.013, .13)], p, towards(d), 10)
        lathe("iron_forged", [(0, -.014), (.030, -.014), (.030, .014), (0, .014)], p, Y90, 12)
    for q in (.30,):                    # a ring on a hanger keeps the long rod from sagging
        p = b.lerp(end, q)
        lathe("iron_forged", [(.014, -.012), (.026, -.012), (.026, .012), (.014, .012), (.014, -.012)], p, towards(way), 12)
        rod("iron_forged", p + V((0, 0, .02)), (p.x if p.x > -2.0 else -1.98, p.y, 7.36), .007, 6, edge=0)
    # valve boxes, joined by a steam pipe on the west and the way out on the east
    for k, h in enumerate(BOXES):
        stack("bronze", [(.02, -.21), (0, -.19), (0, .19), (.02, .21)], .56, .30, (0, BOX_Y, h), edge=.012)
        for q in (-1, 1):
            box("bronze", (.62, .34, .035), (0, BOX_Y, h + q * .19), edge=.006, rounds=1)
        box("bronze", (.34, .28, .24), (0, BOX_Y - .20, h), edge=.01, rounds=1)          # the port into the cylinder
        line = arch_outline(.30, -.13, .02, 1.0, 6)
        plate("iron_forged", line, .016, (0, BOX_Y + .155, h), FRONT, edge=.003, rounds=1)
        for x, w in ((-.115, -.10), (.115, -.10), (-.115, .03), (.115, .03), (0, .20)):
            stud((x, BOX_Y + .163, h + w), towards((0, 1, 0)), .014, "bronze")
        # bonnet beside the box: the valve's spindle comes out of it, below for the upper box, above for the lower
        x, way = s.VALVE_X * (1 if k == 0 else -1), -1 if k == 0 else 1
        box("bronze", (.10, .14, .16), (x - math.copysign(.02, x), BOX_Y, h), edge=.008, rounds=1)
        lathe("bronze", [(0, -.13), (.050, -.13), (.060, -.10), (.060, .08), (.045, .11), (.045, .16), (.055, .17), (.055, .20), (.030, .22), (.015, .22)], (x, BOX_Y, h), UP and (turned(pi) if way < 0 else Matrix()), sides=20)
    for x in (-.16, .16):
        rod("copper_old", (x, BOX_Y, BOXES[1] + .20), (x, BOX_Y, BOXES[0] - .20), .075, 24, edge=0)
        for h, q in ((BOXES[1] + .21, 1), (BOXES[0] - .21, -1), (4.0, 1)):
            lathe("bronze", [(.07, -.018), (.105, -.018), (.105, .018), (.07, .018)], (x, BOX_Y, h + q * .018), sides=20)
    y1 = TUB[1] - .40
    copper([(.16, BOX_Y, BOXES[1] - .19), (.16, BOX_Y, .46), (.16, y1 - .36, .46), (.16, y1 - .36, 1.72), (.16, y1, 1.72), (.16, y1, 1.25)], .095, .17,
           [((.16, BOX_Y, 2.72), UP), ((.16, -1.6, .46), (0, 1, 0)), ((.16, y1 - .36, 1.10), UP)])
    for y_ in (-2.3, -.8):
        arched_block("stone_cut", .34, .37, .16, .12, .12, (.16, y_, 0), edge=.006)


def gear_():
    """Plug rod guides, the two arbors with their levers, the valve rods."""
    for z, y0, x0 in ((6.45, -2.42, .93), (2.10, None, .69)):
        path = [(-x0, y0, z), (-x0, s.PLUG_Y, z), (x0, s.PLUG_Y, z), (x0, y0, z)] if y0 else [(-x0, s.PLUG_Y, z), (x0, s.PLUG_Y, z)]
        for a, b in ((0, 1), (1, 0)):
            half = bent(path, .16, 5) if y0 else [V(p) for p in path]
        cut_ = [p for p in half if p.x < -.05] + [V((-.05, s.PLUG_Y, z))]
        for q in (1, -1):
            sweep(GUARD, [(q * p.x, p.y, p.z) for p in cut_], rect(.022, .060), edge=.003, rounds=1)
            if y0:
                box(GUARD, (.13, .014, .16), (q * x0, y0 - .007, z), edge=.003, rounds=1)
        plate(GUARD, rect(.150, .150), .060, (0, s.PLUG_Y, z), holes=[rect(.066, .066)], edge=.004, rounds=1)
    # cross bar with an eye for the pump rod
    for q in (-1, 1):
        sweep(GUARD, [(q * .69, s.PUMP_Y, 7.05), (q * .04, s.PUMP_Y, 7.05)], rect(.020, .060), edge=.003, rounds=1)
    ring_of(GUARD, .060, .028, 7.01, 7.09, (0, s.PUMP_Y, 0), sides=20)
    for k in (0, 1):
        q = 1 if k == 0 else -1
        z = s.ARBORS[k]
        for t in (-1, 1):
            lathe("bronze", [(.030, -.012), (.085, -.012), (.085, .012), (.060, .022), (.055, .05), (.030, .05)], (t * .68, s.ARBOR_Y, z), towards((-t, 0, 0)), sides=20)
        here = place(f"lever_{k + 1}")
        with moving(f"lever_{k + 1}", here.translation, here.to_3x3().to_4x4(), joint="lever"):
            rod("steel", (-.70, 0, 0), (.70, 0, 0), .028, 16, edge=0)
            # the lever that the tappets push: a slim bar with a horn
            plate(GUARD, hull([(0, 0, .055), (-.16, 0, .024)], 6), .040, (q * .080, 0, 0), SIDE, edge=.004, rounds=1)
            sweep(GUARD, [(q * .080, -.10, 0), (q * .080, -s.LEVER + .01, 0)], rect(.030, .026), edge=.004, rounds=1)
            rod("steel", (q * .055, -s.LEVER, 0), (q * .135, -s.LEVER, 0), .016, 12, edge=0)
            # the arm that lifts the valve, and a bronze weight behind it that keeps it where it was left
            x = q * s.VALVE_X
            plate(GUARD, hull([(0, 0, .055), (-s.VALVE_ARM * .75, 0, .020)], 6), .052, (x, 0, 0), SIDE, edge=.004, rounds=1)
            for w in (-1, 1):
                plate(GUARD, [(-s.VALVE_ARM - .09, -.016), (-s.VALVE_ARM * .7, -.016), (-s.VALVE_ARM * .7, .016), (-s.VALVE_ARM - .09, .016)], .010, (x + w * .030, 0, 0), SIDE, edge=.002, rounds=1)
            up = turned(.55)
            sweep(GUARD, [up @ V((q * .20, 0, 0)), up @ V((q * .20, 0, .42))], rect(.024, .024), edge=.003, rounds=1)
            ring_of(GUARD, .055, .026, -.03, .03, (q * .20, 0, 0), Y90, 20)
            lathe("bronze", [(0, -.095), (.03, -.095), (.080, -.05), (.090, 0), (.080, .05), (.03, .085), (.02, .12), (0, .13)], tuple(up @ V((q * .20, 0, .46))), up, sides=20)
        x = q * s.VALVE_X
        here = place(f"valve_{k + 1}")
        to = BOXES[k] - (.18 if k == 0 else -.18)
        with moving(f"valve_{k + 1}", here.translation, joint="valve"):
            with placed((0, 0, -z)):
                rod("steel", (x, BOX_Y, z), (x, BOX_Y, to + (.10 if k == 0 else -.10)), .013, 12, edge=0)
                pin_x(.012, .042, BOX_Y, z, x=x)
                lathe(GUARD, [(0, -.022), (.022, -.022), (.022, .022), (0, .022)], (x, BOX_Y, z), Y90, 12)


def condenser():
    x, y = TUB
    with placed((x, y, 0)):
        lathe("stone_cut", [(0, 0), (.66, 0), (.66, .10), (.62, .14), (0, .14)], sides=32, edge=.008, rounds=1)
        n = 22
        for i in range(n):
            a, b = 2 * pi * (i + .02) / n, 2 * pi * (i + .98) / n
            mid = (a + b) / 2
            points = [(r * math.cos(t), r * math.sin(t), z) for z, k in ((.14, 1.0), (1.42 + .006 * (i % 3), .93)) for r, t in ((.54 * k, a), (.58 * k, a), (.592 * k, mid), (.58 * k, b), (.54 * k, b))]
            finish(raw(points, [(4, 3, 2, 1, 0), (5, 6, 7, 8, 9)] + [(q, (q + 1) % 5, (q + 1) % 5 + 5, q + 5) for q in range(5)]), "oak_dark", None, .004, rounds=1, grain=2, sharp=25)
        for z in (.26, .72, 1.22):
            k = 1 - .07 * (z - .14) / 1.28
            lathe("copper_old", [(.588 * k, z - .032), (.606 * k, z - .030), (.602 * k, z + .030), (.584 * k, z + .032)], sides=44)
        lathe("liquid", [(.52, 1.30), (0, 1.30)], sides=32)
        # pump barrel
        lathe("bronze", [(.15, .14), (.17, .14), (.17, 1.52), (.215, 1.53), (.215, 1.57), (.17, 1.585), (.12, 1.61), (.075, 1.62), (.075, 1.70), (.090, 1.71), (.090, 1.74), (.027, 1.75)], sides=32)
        for i in range(8):
            a = pi / 4 * i
            stud((.193 * math.cos(a), .193 * math.sin(a), 1.57), None, .013)
        # what it lifts runs off through a small spout to the floor drain
        sweep("copper_old", bent([(-.16, 0, 1.46), (-.42, 0, 1.46), (-.42, .10, 1.62), (-.42, .36, 1.62), (-.42, .78, 1.55), (-.42, .78, .10)], .07, 5), circle(.040, 16))
        lathe("stone_cut", [(0, 0), (.16, 0), (.16, .08), (.12, .10), (.10, .05), (0, .05)], (-.42, .78, 0), sides=20)
