"""What moves goods inside the storehouse. x east, y north, z up.

The goods: two belts come in from the south behind leather curtains. A roller bench carries on from each of them to the
belt that leaves in the north, so what is needed goes straight on; what is stored is pushed off the bench onto a tray.
The force: no shaft comes here, so the western belt drives. Its drum has a small pulley outside the cheek, a flat leather
belt runs from there to a large pulley (1 : 4), whose pinion turns a gear on the lower axle of the paternoster (1 : 6).
The paternoster: eight oak trays between two chains that go up in the north, over the top and down in the south. The
trays hang from their pins and always stay level.
"""
from parts import belt_end, belt_trestle
from parts.belt_straight import AXLE, OUT, R, TOP
from storehouse.sizes import *

BELT_LONG = 1.25
DRUM_Y = -LONG / 2 - .5 + BELT_LONG
P, TEETH = .165, 16                 # chain: from pin to pin; teeth of its wheels
WR = P * TEETH / (2 * pi)           # their radius
LOW_Z, TOP_Z = 1.00, 1.00 + 16 * P  # axles: the straight runs are 16 links long
LINKS = 2 * TEETH + 16              # links of a chain, once round
TRAYS = 8
CX = .650                           # x of the chains
GEAR = (72, 12, .012)               # teeth, teeth, module
SECOND_Y = -(GEAR[0] + GEAR[1]) * GEAR[2] / 2
GEAR_X, STRAP_X = -.915, -1.020
SMALL, BIG = .080, .320             # pulleys


def spot(s):
    """Place (y, z) of the chain after s metres from the foot of the northern run, and the way it goes there."""
    run, half = 16 * P, pi * WR
    s %= 2 * (run + half)
    if s < run:
        return (WR, LOW_Z + s), (0, 1)
    if s < run + half:
        a = (s - run) / WR
        return (WR * math.cos(a), TOP_Z + WR * math.sin(a)), (-math.sin(a), math.cos(a))
    if s < 2 * run + half:
        return (-WR, TOP_Z - (s - run - half)), (0, -1)
    a = pi + (s - 2 * run - half) / WR
    return (WR * math.cos(a), LOW_Z + WR * math.sin(a)), (-math.sin(a), math.cos(a))


def chain_wheel(x):
    """Sixteen teeth, the pins lie between them; eight pointed windows."""
    line = []
    for i in range(TEETH):
        a = 2 * pi * i / TEETH
        for f, r in ((0, -.0145), (.13, -.012), (.24, .002), (.40, .026), (.60, .026), (.76, .002), (.87, -.012)):
            t = a + f * 2 * pi / TEETH
            line.append(((WR + r) * math.cos(t), (WR + r) * math.sin(t)))
    holes = []
    for i in range(8):
        m = 2 * pi * (i + .5) / 8
        holes.append([(q * math.cos(m + d), q * math.sin(m + d)) for q, d in ((.095, 0), (.150, .20), (.250, .285), (.345, .305), (.352, .15), (.355, 0), (.352, -.15), (.345, -.305), (.250, -.285), (.150, -.20))])
    plate("iron_forged", line, .014, (x, 0, 0), Y90, holes=holes, edge=.0025, rounds=1)
    lathe("bronze", [(.025, -.034), (.052, -.034), (.060, -.026), (.060, .026), (.052, .034), (.025, .034)], (x, 0, 0), Y90, sides=28, edge=.002)


def axle(a, b, r=.026):
    rod("steel" if False else "iron_forged", (a, 0, 0), (b, 0, 0), r, 20, edge=.004)


def bush(x, y, z, half, r=.027):
    """Bronze bush through a post, its flanges on both faces."""
    for s in (-1, 1):
        lathe("bronze", [(r, 0), (r + .026, 0), (r + .026, .006), (r + .016, .014), (r, .014)], (x + s * half, y, z), towards((s, 0, 0)), sides=24)


def link(k):
    """Link k: a plate on each side of both wheels, inner and outer ones in turn, and the pin at its lower end."""
    a, b = V((0, *spot(k * P)[0])), V((0, *spot((k + 1) * P)[0]))
    way = (b - a).normalized()
    turn = Matrix((V((1, 0, 0)), way.cross(V((1, 0, 0))) * -1, way)).transposed().to_4x4()
    if turn.determinant() < 0:
        turn = Matrix((V((1, 0, 0)), way.cross(V((1, 0, 0))), way)).transposed().to_4x4()
    out = .0165 if k % 2 else .0225
    half = P / 2
    shape = [(-.009, -half + .020)] + [(.0165 * math.sin(t), -half - .0165 * math.cos(t)) for t in (-1.9 + 3.8 * i / 6 for i in range(7))] + [(.009, -half + .020)]
    shape = [(.0085, half - .022), *[(.0165 * math.sin(t), half + .0165 * math.cos(t)) for t in (1.9 - 3.8 * i / 6 for i in range(7))], (-.0085, half - .022), *shape[1:-1]]
    shape = shape[::-1] if area(shape) < 0 else shape
    with moving(f"pater_link_{k:02}", tuple((a + b) / 2), turn, link=k):
        for c in (-CX, CX):
            for s in (-1, 1):
                plate("iron_forged", shape, .0055, (c + s * out, 0, 0), SIDE, edge=0)
            rod("iron_forged", (c - .031, 0, -half), (c + .031, 0, -half), .0085, 8, edge=0)
            if k % (LINKS // TRAYS):
                rod("bronze", (c - .012, 0, -half), (c + .012, 0, -half), .0125, 10, edge=0)


def tray(j):
    """A tray on its pin: two hangers forged like a pointed arch, an oak floor with a low rim."""
    k = j * LINKS // TRAYS
    (y, z), _ = spot(k * P)
    wide, deep, drop = 1.06, .40, .350
    with moving(f"pater_tray_{j}", (0, y, z), tray=j):
        rod("iron_forged", (-CX - .040, 0, 0), (CX + .040, 0, 0), .0100, 12)
        for s in (-1, 1):
            x = s * (wide / 2 + .008)
            line = [(-deep / 2 + .01, -drop), *[(p, q - drop) for p, q in ((-deep / 2 + .012, .10), (-deep / 2 + .045, .19), (-.075, .27), (0, .338), (.075, .27), (deep / 2 - .045, .19), (deep / 2 - .012, .10))], (deep / 2 - .01, -drop)]
            sweep("iron_forged", [(x, a, b) for a, b in line], rect(.007, .022), edge=.0015, rounds=1)
            lathe("bronze", [(.0105, -.016), (.020, -.016), (.020, .016), (.0105, .016)], (x, 0, 0), Y90, sides=14)
            box("iron_forged", (.007, deep - .002, .030), (x, 0, -drop + .012), edge=.0015, rounds=1)
            for q in (-.12, .12):
                nail((x + s * .0035, q, -drop + .012), (s, 0, 0), .013)
            finer(box("oak", (wide - .010, .016, .070), (0, s * (deep / 2 - .008), -drop + .035), edge=.003, rounds=1, grain=0), 1.4)
        for i in range(3):
            w = (deep - .036) / 3
            box("oak", (wide - .012, w - .003, .018), (0, (i - 1) * w, -drop + .009), edge=.0025, rounds=1, grain=0)


def paternoster():
    for name, z, drives in (("pater_low", LOW_Z, True), ("pater_top", TOP_Z, False)):
        with moving(name, (0, 0, z), spin="x", turns=1 / 24):
            axle(-.955 if drives else -.875, .875)
            for s in (-1, 1):
                chain_wheel(s * CX)
                lathe("iron_forged", [(.025, 0), (.044, 0), (.044, .016), (.025, .016)], (s * .862, 0, 0), towards((s, 0, 0)), sides=20, edge=.002)
            if drives:
                gear("bronze", GEAR[0], GEAR[2], .036, (GEAR_X, 0, 0), Y90, spokes=8, hub=.070, bore=.025, rim=.030)
        for s in (-1, 1):
            bush(s * .790, 0, z, .050)
    for k in range(LINKS):
        link(k)
    for j in range(TRAYS):
        tray(j)
    for s in (-1, 1):                   # its two posts, held above by a beam on the tie beams
        x = s * .790
        post(x, 0, FLOOR, TOP_Z + .22, .100, .150, stone=.10)
        timber("oak", (x, -1.56, HEAD + .26), (x, 1.56, HEAD + .26), .110, .120, .012, .12)
        for t in (-1, 1):
            brace((x, t * .075, HEAD + .20), (0, t), .48, .55, .075, .060)


def drive():
    """From the drum of the western belt to the gear."""
    with moving("pater_pulley", (0, DRUM_Y, AXLE), spin="x", turns=-1.0):
        rod("iron_forged", (-LANE + OUT + .013, 0, 0), (-.925, 0, 0), .0155, 16)
        lathe("oak_dark", [(.0155, -.034), (SMALL, -.034), (SMALL + .001, -.012), (SMALL + .001, .012), (SMALL, .034), (.0155, .034)], (STRAP_X, 0, 0), Y90, sides=28, edge=.002)
        for s in (-1, 1):
            lathe("iron_forged", [(.0155, 0), (SMALL + .008, 0), (SMALL + .008, .005), (.0155, .005)], (STRAP_X + s * .037 - .0025, 0, 0), Y90, sides=28, edge=.001)
    with moving("pater_second", (0, SECOND_Y, LOW_Z), spin="x", turns=-.25):
        axle(-1.128, -.775, .019)
        gear("iron_forged", GEAR[1], GEAR[2], .044, (GEAR_X, 0, 0), Y90, spokes=0, bore=.019, hub=.030, phase=pi / GEAR[1])
        lathe("oak", [(BIG - .040, -.034), (BIG - .003, -.034), (BIG, -.012), (BIG, .012), (BIG - .003, .034), (BIG - .040, .034), (BIG - .040, -.034)], (STRAP_X, 0, 0), Y90, sides=56, edge=.003)
        for s in (-1, 1):
            tube("iron_forged", (STRAP_X + s * .030 - .005, 0, 0), (STRAP_X + s * .030 + .005, 0, 0), BIG + .0005, BIG - .005, 56, edge=0)
        lathe("bronze", [(.019, -.038), (.050, -.038), (.055, -.030), (.055, .030), (.050, .038), (.019, .038)], (STRAP_X, 0, 0), Y90, sides=24, edge=.002)
        for i in range(4):
            a = pi / 2 * i + pi / 4
            beam("oak", (STRAP_X, .045 * math.cos(a), .045 * math.sin(a)), (STRAP_X, (BIG - .036) * math.cos(a), (BIG - .036) * math.sin(a)), .034, .050, edge=.005, rounds=1)
    # leather looks the same everywhere, so the flat belt itself needs no movement
    a, b = V((DRUM_Y, AXLE)), V((SECOND_Y, LOW_Z))
    long, tilt = (b - a).length, math.atan2(b.y - a.y, b.x - a.x)
    open_ = math.asin((BIG - SMALL) / long)
    path = []
    for c, r, t0, t1, n in ((a, SMALL + .0045, tilt + pi / 2 + open_, tilt + 3 * pi / 2 - open_, 12), (b, BIG + .0035, tilt - pi / 2 - open_, tilt + pi / 2 + open_, 22)):
        path += [(STRAP_X, c.x + r * math.cos(t), c.y + r * math.sin(t)) for t in (t0 + (t1 - t0) * i / n for i in range(n + 1))]
    sweep("leather", path, rect(.052, .006), closed=True)
    # bearings: slim oak posts on the flags
    for x, y, z in ((-.950, DRUM_Y, AXLE), (-.815, SECOND_Y, LOW_Z), (-1.095, SECOND_Y, LOW_Z)):
        w = .046 if x > -1 else .040
        timber("oak", (x, y, FLOOR), (x, y, z + .075), w, .100, .008, .10)
        box("iron_forged", (w + .008, .112, .030), (x, y, z + .062), edge=.002, rounds=1)
        shoe(x, y, w, .100, FLOOR + .001, .09, .005)
        bush(x, y, z, w / 2, .016 if y == DRUM_Y else .020)


def bench(s):
    """Rollers in an oak bed from the belt that comes in to the belt that goes out."""
    x, y0, y1 = s * LANE, -3.575, 3.575
    for t in (-1, 1):
        rail = x + t * .335
        timber("oak", (rail, y0, .930), (rail, y1, .930), .046, .130, .008, .10)
        timber("iron_forged", (rail - t * .018, y0 + .02, .9985), (rail - t * .018, y1 - .02, .9985), .008, .010, 0)
    n = 48
    for i in range(n):
        y = y0 + .075 + (y1 - y0 - .15) * i / (n - 1)
        rod("oak_dark", (x - .296, y, TOP - .042), (x + .296, y, TOP - .042), .034, 12, edge=.003, rounds=1)
        for t in (-1, 1):
            rod("iron_forged", (x + t * .296, y, TOP - .042), (x + t * .364, y, TOP - .042), .0075, 8, edge=0)
    for y in (-3.42, -2.0, -.72, .72, 2.0, 3.42):
        for t in (-1, 1):
            timber("oak", (x + t * .322, y, FLOOR), (x + t * .322, y, .866), .062, .070, .008, .10)
            shoe(x + t * .322, y, .062, .070, FLOOR + .001, .075, .005)
        timber("oak", (x - .291, y, .55), (x + .291, y, .55), .046, .080, .007, .07)


def ladder():
    """From the aisle to the loft."""
    foot, head = V((0, -.42, FLOOR)), V((0, -1.40, 3.42))
    for x in (.945, 1.245):
        timber("oak", foot + V((x, 0, 0)), head + V((x, 0, 0)), .038, .066, .006, .10)
    n = 11
    for i in range(1, n):
        p = foot.lerp(head, i / n)
        rod("oak_dark", (.955, p.y, p.z), (1.235, p.y, p.z), .014, 10, edge=0)


def make():
    for s in (-1, 1):
        n = 1 if s < 0 else 2
        for name, turn in ((f"belt_in_{n}", 0), (f"belt_out_{n}", pi)):
            x = s * LANE if not turn else -s * LANE
            with placed(turn=turned(0, 0, turn)):
                with placed((x, -5, 0)):
                    belt_end.make(name, "oak", BELT_LONG, start=bool(turn))
                for y in (-4.82, -4.05):
                    with placed((x, y, 0)):
                        belt_trestle.make()
        bench(s)
    paternoster()
    drive()
    ladder()
