"""Arms, hands and the glaive. Pauldrons of three pointed lames over ball joints, a wheel at each elbow, segmented
fingers. The right hand is closed round the ash-dark shaft; the crescent blade stands 2.2 m high."""
from kit import *
from clockwork_guard.armour import *


def upper_arm(side):
    """About the shoulder, straight down; `side` +1 is the east one."""
    ball((0, 0, 0), .044)
    rod("steel", (0, 0, -.02), (0, 0, -ELBOW_DOWN + .02), .014, sides=12)
    out = 90 * side
    piston((-side * .026, .024, -.050), (-side * .022, .018, -ELBOW_DOWN + .040), .0085)
    spring((0, -.022, -.170), (0, -.020, -.262), .014, .0032, 8)
    with placed((side * .012, 0, 0)):
        for k, (top, bottom, r, rows) in enumerate(((.070, -.006, .074, 7), (.010, -.062, .082, 3), (-.040, -.106, .074, 3))):
            stops = [(0, r, r * .96, 0), (.45, r * .94, r * .90, 0), (.8, r * .68, r * .66, 0), (1, r * .16, r * .16, 0)] if k == 0 else [(0, r, r * .96, 0), (1, r - .012, r * .94 - .012, 0)]
            shell(stops, lambda a, b=bottom, o=out: b - .026 * max(0, 1 - abs(a - o) / 45) + .024 * min(1, abs(a - o) / 115) ** 2, top,
                  out - 118, out + 118, flutes=8 if k == 0 else 6, rows=rows, ridge=.0038)
        diamond((side * .090, 0, -.036), (side, 0, 0), .020)
    shell([(0, .040, .042, 0), (.5, .050, .050, 0), (1, .046, .046, 0)], -ELBOW_DOWN + .050, -.120, flutes=10, rows=5, ridge=.0025, trim=.003)


def fore_arm(side):
    rod("iron_forged", (-.034, 0, 0), (.034, 0, 0), .010, sides=10)
    ball((0, 0, 0), .024)
    wheel((side * .044, 0, 0), (side, 0, 0), 24, .033, .007, "gold")
    shell([(0, .024, .044, 0), (.5, .032, .054, 0), (1, .024, .044, 0)], lambda a: -.040 - .030 * max(0, 1 - abs(a - 180) / 60),
          lambda a: .032 + .040 * max(0, 1 - abs(a - 180) / 60), 100, 260, flutes=4, rows=5, trim=.003)
    rod("steel", (0, 0, -.02), (0, 0, -FORE_DOWN + .01), .012, sides=10)
    shell([(0, .030, .030, 0), (.3, .036, .036, 0), (.78, .056, .056, 0), (1, .044, .044, 0)], -FORE_DOWN + .030,
          lambda a: -.045 - .012 * math.cos(math.radians(a - 180)), flutes=12, rows=12, ridge=.0026)
    for s in (-1, 1):
        rod("gold", (s * .050, 0, -.095), (s * .040, 0, -.190), .004, sides=8, edge=0)


def finger(points, r=.0095):
    """Three joints as short stiff tubes with a gilded knuckle between."""
    points = [V(p) for p in points]
    for i, (a, b) in enumerate(zip(points, points[1:])):
        rod("steel", a.lerp(b, .08), b.lerp(a, .04), r * (1 - .14 * i), sides=10, edge=.0022)
        ball(a, r * .82 * (1 - .12 * i), "gold")
    ball(points[-1], r * .55, "steel")


def cuff(side):
    lathe("iron_forged", [(0, -.026), (.020, -.020), (.020, .012), (0, .018)], sides=14)
    shell([(0, .032, .032, 0), (1, .048, .048, 0)], -.022, lambda a: .030 + .022 * max(0, 1 - abs(a - 90 * side) / 60), flutes=8, rows=4, ridge=.0022, trim=.0028)


def hand(side, holds):
    if holds:
        x, y, z = (V(GRIP) - V(wrist(side)))
        # the palm on the inner side of the shaft, a short neck to the cuff
        box("steel", (.018, .062, .094), (x - side * .031, y + .006, z), edge=.007)
        rod("iron_forged", (0, 0, 0), (x - side * .030, y + .030, z), .017, sides=12)
        diamond((x - side * .042, y + .006, z), (-side, 0, 0), .018)
        for k in range(4):      # round the shaft: from the palm over the front
            h = z + .032 - k * .0215
            finger([(x + side * -.031 * math.cos(t), y + .031 * math.sin(t), h) for t in (math.radians(a) for a in (0, -68, -136, -204))])
        finger([(x - side * .032, y + .030, z + .030), (x - side * .014, y + .034, z + .044), (x + side * .010, y + .028, z + .046)], .011)
    else:
        plate("steel", [(-.034, -.040), (.034, -.040), (.030, .030), (-.030, .030)], .022, (0, 0, -.052), turned(0, 0, math.pi / 2) @ X90, edge=.007)
        diamond((side * .012, 0, -.052), (side, 0, 0), .018)
        for k in range(4):
            y = -.030 + k * .020
            drop = .0 if k in (1, 2) else .006
            finger([(side * .004, y, -.092), (-side * .002, y * 1.06, -.124 + drop), (-side * .016, y * 1.10, -.148 + drop * 1.5), (-side * .032, y * 1.10, -.158 + drop * 2)])
        finger([(-side * .010, -.028, -.046), (-side * .030, -.042, -.078), (-side * .040, -.040, -.106)], .011)


def glaive():
    """About the grip."""
    foot_, neck_ = -GRIP[2], 1.745 - GRIP[2]
    rod("oak_dark", (0, 0, foot_ + .09), (0, 0, neck_), .019, sides=16)
    lathe("gold", [(0, foot_ + .002), (.003, foot_ + .004), (.012, foot_ + .055), (.026, foot_ + .075), (.022, foot_ + .085), (.021, foot_ + .120), (.0188, foot_ + .122)], sides=16, edge=.001)
    for z in [-.125 + .0125 * i for i in range(21)]:      # the wound grip
        lathe("leather", [(.0192, z - .006), (.0222, z), (.0192, z + .006)], sides=16)
    for z in (-.14, .14, .62, neck_ - .20):
        lathe("gold", [(.019, z - .012), (.024, z - .006), (.024, z + .006), (.019, z + .012)], sides=20, edge=.001)
    for s in (-1, 1):       # langets with pointed ends
        plate("steel", [(-.006, -.20), (0, -.235), (.006, -.20), (.008, .0), (-.008, .0)], .004, (0, s * .0195, neck_), X90, edge=.001)
        for z in (-.05, -.11, -.17):
            rivet((0, s * .0215, neck_ + z), towards((0, s, 0)), .0042, "gold")
    lathe("gold", [(.019, neck_ - .012), (.028, neck_), (.030, neck_ + .020), (.020, neck_ + .034), (.026, neck_ + .060), (.022, neck_ + .100), (.012, neck_ + .112), (0, neck_ + .115)], sides=20, edge=.001)
    # the crescent: its horns look back over the shaft, its edge out
    top, bottom = 2.196 - GRIP[2], 1.720 - GRIP[2]
    mid, half = (top + bottom) / 2, (top - bottom) / 2

    def bow(back, out, n=24, share=1.0):
        """From the lower horn to the upper one: horns at x `back`, the middle `out` to the west."""
        return [(back - (out + back) * (1 - u * u), mid + half * share * u) for u in (math.sin(math.pi / 2 * (2 * i / n - 1)) for i in range(n + 1))]
    outer, inner = bow(.082, .140), bow(.082, .028)
    pierced = []
    for z, r in ((-.105, .016), (-.062, .020), (.062, .020), (.105, .016)):
        x = -.066 + .050 * (abs(z) / .11) ** 2
        pierced.append([(x, mid + z - r * 1.5), (x + r * .7, mid + z), (x, mid + z + r * 1.5), (x - r * .7, mid + z)])
    plate("steel", outer + inner[::-1][1:-1], .009, turn=X90, edge=.0035, holes=pierced)
    for line, r in ((bow(.076, .054), .0046), (bow(.082, .032), .0040)):
        sweep("gold", [(x, 0, z) for x, z in line[2:-2]], r, round_=-1)
    for z, r in ((-.105, .016), (-.062, .020), (.062, .020), (.105, .016)):
        x = -.066 + .050 * (abs(z) / .11) ** 2
        sweep("gold", [(x, 0, mid + z - r * 1.5), (x + r * .7, 0, mid + z), (x, 0, mid + z + r * 1.5), (x - r * .7, 0, mid + z)], .0022, closed=True, round_=-1)
    # the arm that carries it, with a thorn to the other side
    plate("steel", [(-.085, -.022), (-.030, -.014), (0, -.028), (.030, -.010), (.110, 0), (.030, .010), (0, .028), (-.030, .014), (-.085, .022)], .014, (0, 0, mid), X90, edge=.003)
    lathe("gold", [(0, -.012), (.016, -.006), (.016, .006), (0, .012)], (-.002, 0, mid), X90, sides=16)
    plate("steel", [(-.010, neck_ + .10), (.010, neck_ + .10), (.012, mid - .02), (-.012, mid - .02)], .012, turn=X90, edge=.002)
    plate("steel", [(-.012, mid + .02), (.012, mid + .02), (0, top - .045)], .009, turn=X90, edge=.002)


def make():
    for side, end in ((1, "l"), (-1, "r")):
        with moving(f"upper_arm_{end}", (side * SHOULDER[0], 0, SHOULDER[2])):
            with placed(turn=turned(0, -side * OPEN_UPPER, 0)):
                upper_arm(side)
        with moving(f"fore_arm_{end}", elbow(side)):
            with placed(turn=fore_turn(side)):
                fore_arm(side)
        with moving(f"hand_{end}", wrist(side)):
            with placed(turn=fore_turn(side)):
                cuff(side)
            if side < 0:
                hand(side, True)
            else:
                with placed(turn=fore_turn(side)):
                    hand(side, False)
    with moving("weapon", GRIP):
        glaive()
