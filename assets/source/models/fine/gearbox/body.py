"""Oak Shaft Coupling, x east, y north, z up, metres.

One shaft runs through from west to east. It carries two bevel wheels, a great one west of the middle and a small one east
of it. The great one turns the pinion of the northern shaft, the small one that of the southern shaft, each one to one, so
that all four ends turn the way the game's shafts do. On top stands the brass pin that a player puts back when the drive
was overloaded.
"""
from parts.machine import *
from hearth.drive import collar, coupling

H = 1.0                                 # height of all four shaft ends
BIG, SMALL = .30, .18                   # how far each pair of bevel gears stands from the middle
MODULE = .0333
THROUGH = .0465                         # half a shaft over its flats


def bevel(apex_to_gear, teeth, n, u, odd):
    """A bevel wheel of the pair whose axes meet in the middle: its back face `apex_to_gear` from there towards n, its
    pitch radius the same. A tooth points to u, with `odd` a gap."""
    r = apex_to_gear
    step = 2 * pi / teeth
    outline = []
    for i in range(teeth):
        for f, q in ((-.34, r - 1.15 * MODULE), (-.17, r + .9 * MODULE), (.17, r + .9 * MODULE), (.34, r - 1.15 * MODULE)):
            a = step * (i + f + (.5 if odd else 0))
            outline.append((q * math.cos(a), q * math.sin(a)))
    count = len(outline)
    low = .76                           # the front face, on the same cone
    points = [(x * s, y * s, apex_to_gear * s) for s in (low, 1.0) for x, y in outline]
    faces = [tuple(range(count - 1, -1, -1)), tuple(range(count, 2 * count))]
    faces += [(i, (i + 1) % count, count + (i + 1) % count, count + i) for i in range(count)]
    mesh = raw(points, faces)
    n, u = V(n), V(u)
    turn = Matrix((u, n.cross(u), n)).transposed().to_4x4()
    finish(mesh, "oak", turn, edge=.0025, rounds=1)
    # an iron boss on the back with four wedges, and a ring of pegs that holds the teeth
    back = n * apex_to_gear
    way = turn
    lathe("iron_forged", [(0, -.004), (.105, -.004), (.105, .014), (.09, .02), (.075, .02), (.075, .05), (.062, .056), (0, .056)], back, way, sides=24, edge=.002)
    for k in range(6):
        a = pi / 3 * k + .2
        peg(back + way @ V((math.cos(a) * r * .66, math.sin(a) * r * .66, 0)), n, .012, .006)


def stub(side):
    """A shaft from the north (side 1) or south face to its pinion."""
    inner = SMALL * .76 if side < 0 else BIG * .76
    with moving("north_shaft" if side > 0 else "south_shaft", (0, 0, H), spin="y", ratio=-1.0):
        with placed((0, 0, 0), turned(0, 0, pi / 2)):              # x of what follows runs north
            a, b = sorted((side * inner, side * .96))
            lathe("iron_forged", [(0, a), (THROUGH - .003, a), (THROUGH, a + .004), (THROUGH, b - .004), (THROUGH - .003, b), (0, b)], turn=Y90 @ turned(0, 0, pi / 8), sides=8, edge=.0025, rounds=1)
            lathe("steel", [(.045, side * .72 - .075), (.045, side * .72 + .075)], turn=Y90, sides=32)
            coupling(side, 1.0)
        pitch = 2 * BIG if side > 0 else 2 * SMALL
        bevel(BIG if side > 0 else SMALL, round(pitch / MODULE), (0, side, 0), (-side, 0, 0), True)


def through():
    with moving("through_shaft", (0, 0, H), spin="x", ratio=-1.0):
        lathe("iron_forged", [(0, -.96), (THROUGH - .003, -.96), (THROUGH, -.956), (THROUGH, .956), (THROUGH - .003, .96), (0, .96)], turn=Y90 @ turned(0, 0, pi / 8), sides=8, edge=.0025, rounds=1)
        for s in (-1, 1):
            lathe("steel", [(.045, s * .72 - .075), (.045, s * .72 + .075)], turn=Y90, sides=32)
            coupling(s, 1.0)
        bevel(BIG, round(2 * BIG / MODULE), (-1, 0, 0), (0, 1, 0), False)
        bevel(SMALL, round(2 * SMALL / MODULE), (1, 0, 0), (0, -1, 0), False)


def bearing_post(x, y, along_x):
    """An oak post with a bronze shell round the shaft and an iron strap over it."""
    wide, deep = (.15, .34) if along_x else (.34, .15)
    box("oak", (wide, deep, H - .075 - .12), (x, y, (H - .075 + .12) / 2), edge=.012)
    shoe(x, y, wide, deep, .12, .14)
    turn = Y90 if along_x else turned(-pi / 2, 0, 0)
    lathe("bronze", [(.047, -.065), (.082, -.065), (.090, -.055), (.090, .055), (.082, .065), (.047, .065)], (x, y, H), turn, sides=32, edge=.002)
    for s in (-1, 1):
        side = (0, s * .12, 0) if along_x else (s * .12, 0, 0)
        box("iron_forged", (.05, .03, .14) if along_x else (.03, .05, .14), (x + side[0], y + side[1], H - .02), edge=.003)
        nail((x + side[0], y + side[1], H + .05), (0, 0, 1), .018)


def frame():
    box("stone_cut", (1.96, 1.96, .12), (0, 0, .06), edge=.012)
    for x in (-.86, .86):
        for y in (-.86, .86):
            timber("oak", (x, y, .12), (x, y, 1.72), .14, .14, .018, .2)
            shoe(x, y, .14, .14, .12, .16)
    for s in (-1, 1):                   # top beams and, under them, a brace in every corner
        timber("oak_dark", (-.95, s * .86, 1.66), (.95, s * .86, 1.66), .12, .12, .012, .08)
        timber("oak_dark", (s * .86, -.95, 1.66), (s * .86, .95, 1.66), .12, .12, .012, .08)
    for x in (-.86, .86):
        for y in (-.86, .86):
            for dx, dy in ((-x / .86, 0), (0, -y / .86)):
                timber("oak", (x + dx * .03, y + dy * .03, 1.27), (x + dx * .36, y + dy * .36, 1.61), .07, .07, .008, .03)
    for k in (-1, 1):                   # the cross that carries the pin
        timber("oak", (-.86, -.86 * k, 1.745), (.86, .86 * k, 1.745), .11, .07, .012, .1)
    lathe("iron_forged", [(0, 1.78), (.14, 1.78), (.14, 1.80), (.12, 1.815), (0, 1.815)], sides=8, edge=.003)
    lathe("brass", [(0, 1.81), (.052, 1.81), (.052, 1.84), (.028, 1.86), (.028, 1.93), (.05, 1.945), (.04, 1.975), (0, 1.985)], sides=24, edge=.002)
    rod("iron_forged", (-.11, 0, 1.90), (.11, 0, 1.90), .012, 12)
    for x in (-.72, .72):
        bearing_post(x, 0, True)
        bearing_post(0, x, False)


def make():
    frame()
    through()
    stub(1)
    stub(-1)
    for name, x, y in (("port_shaft_north", 0, 1.0), ("port_shaft_west", -1.0, 0), ("port_shaft_south", 0, -1.0), ("port_shaft_east", 1.0, 0)):
        mark(name, (x, y, H))
