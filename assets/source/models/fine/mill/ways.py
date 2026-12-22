"""The way of the goods: the belt from the south, the slide with rollers onto the anvil table, driven rollers to both sides,
sharp corners, and a belt on each side of the tower to the north. Everything runs .8 m for a turn of the shaft."""
from mill.const import *
from mill.light import lighten
from parts import belt_corner, belt_end, belt_straight, belt_trestle
from parts.shared import *
from parts.belt_straight import AXLE, IN, OUT, RAIL, TALL, TOP, fish, guard_post

import kit

ROLL = .8 / (6 * pi)                     # radius of the table rollers: three turns for .8 m
WEST = Matrix.Rotation(pi / 2, 4, "Z")   # the belts' own +y becomes -x


def roller(name, x, y, along, sign, half=IN - .010):
    """One driven oak roller with iron tyres. along: a turn whose x is its axis."""
    with moving(name, (x, y, TOP - ROLL), along, spin="x", ratio=sign * 3.0):
        r = ROLL
        lathe("oak", [(0, -half + .012), (r - .004, -half + .012), (r, -half + .016), (r, half - .016), (r - .004, half - .012), (0, half - .012)], turn=Y90, sides=14, rounds=1)
        for s in (-1, 1):
            p = s * (half - .045)
            lathe("iron_forged", [(r - .002, p - .014), (r + .0012, p - .012), (r + .0012, p + .012), (r - .002, p + .014)], turn=Y90, sides=14)
        rod("iron_forged", (-half - .030, 0, 0), (half + .030, 0, 0), .010, 10, edge=0)


def bed(name, s):
    """Ten rollers from the anvil's table to the corner; a leather band below presses on them and turns them."""
    turn = WEST if s < 0 else WEST.inverted()
    a, b = .505, 1.495
    for i in range(10):
        x = s * (.55 + .1 * i)
        roller(f"{name}_roller_{i + 1}", x, Y, turn, -1)
    with placed((0, Y, 0), turn):                # its own y leads away from the anvil
        for q in (-1, 1):
            x = q * (IN + OUT) / 2
            timber("oak", (x, a, AXLE), (x, b, AXLE), OUT - IN, 2 * TALL, .010, .13, times=1.5)
            timber("iron_forged", (q * (OUT - .0045), a + .02, RAIL), (q * (OUT - .0045), b, RAIL), .009, .024, 0, edge=.002)
            for i in range(10):
                y = .55 + .1 * i
                plate("bronze", circle(.019, 12), .006, (q * (OUT + .002), y, TOP - ROLL), SIDE, edge=0)
                nail((q * (OUT + .004), y, TOP - ROLL), (q, 0, 0), .010)
        fish(b, -1)
        # the band with its two drums
        z = TOP - 2 * ROLL - .0045
        low = z - .100
        sweep("leather", [(0, .62, z), (0, 1.40, z)], rect(.09, .007), edge=0)
        sweep("leather", [(0, .62, low), (0, 1.40, low)], rect(.09, .007), edge=0)
        for y, f in ((.62, -1), (1.40, 1)):
            m = (z + low) / 2
            sweep("leather", [(0, y + f * .050 * math.sin(t), m + .050 * math.cos(t)) for t in (pi * i / 8 for i in range(9))], rect(.09, .007), edge=0)
            lathe("oak_dark", [(0, -.05), (.046, -.05), (.046, .05), (0, .05)], (0, y, m), Y90, sides=20)
            rod("iron_forged", (-IN - .004, y, m), (IN + .004, y, m), .011, 10, edge=0)
        with placed((0, 1.20, 0)):
            belt_trestle.make()


def slide():
    """Between the belt's nose and the table: two idle rollers between short cheeks that open like a funnel."""
    from hearth.frame import smooth as hearth_smooth
    y0, y1 = -2.885, Y - .500
    for i, y in enumerate((-2.835, -2.735, -2.635, -2.555)):
        if i < 3:
            roller(f"slide_roller_{i + 1}", 0, y, None, -1, .300)
    for s in (-1, 1):
        x = s * .322
        timber("oak", (x, y0, AXLE + .018), (x, y1 - .004, AXLE + .018), .036, .150, .008, .05, times=1.5)
        for y in (-2.835, -2.735, -2.635):
            nail((x + s * .018, y, TOP - ROLL), (s, 0, 0), .014)
        plate("iron_forged", [(-.028, -.052), (0, -.066), (.028, -.052), (.028, .052), (0, .066), (-.028, .052)], .006, (x + s * .021, -2.60 + .035, AXLE - .005), SIDE, edge=.0015, rounds=1)
    # the chute: two flared cheeks of brass that lead into the striking place
    for s in (-1, 1):
        shape = [(s * .355, .930), (s * .390, .930), (s * .385, 1.120), (s * .575, 1.415), (s * .553, 1.430), (s * .357, 1.130)]
        plate("brass", shape if s > 0 else shape[::-1], .620, (0, -2.800, 0), X90, edge=.003)
        for y in (-3.09, -2.80, -2.51):
            timber("iron_forged", (s * .400, y, .905), (s * .400, y, 1.090), .028, .010, 0, edge=.0015)
    timber("iron_forged", (-.31, -2.58, .915), (.31, -2.58, .915), .030, .012, 0, edge=.002)


def tray(s):
    """Where the struck piece leaves the anvil: a shallow brass tray round the first rollers, its lips rolled."""
    for q in (-1, 1):
        y = Y + q * .372
        shape = [(s * .50, .930), (s * 1.46, .930), (s * 1.46, 1.085), (s * .50, 1.085)]
        plate("brass", shape if s > 0 else shape[::-1], .014, (0, y, 0), X90, edge=.003)
        sweep("brass", [(s * .50, y, 1.090), (s * 1.47, y, 1.090)], .018, round_=0)


def corner(name, s):
    """s 1: to the east and then north, a left turn; -1: to the west, a right turn."""
    with placed((s * 2.0, Y, 0), Matrix.Rotation(-s * pi / 2, 4, "Z")):
        belt_corner.make(name, -s)
        fan = belt_corner.Fan(-s)
        with placed((0, 0, 0), fan.frame(.5)):
            belt_trestle.make()


def make():
    with placed((0, -3.5, 0)):
        belt_end.make("in_end", "oak", .45)
        with placed((0, .25, 0)):
            belt_trestle.make()
    slide()
    for s, side in ((-1, "west"), (1, "east")):
        bed(f"to_{side}", s)
        tray(s)
        corner(f"corner_{side}", s)
        with placed((s * 2.0, 0, 0)):
            with placed((0, -.5, 0), turned(0, 0, pi)):
                belt_end.make(f"{side}_start", "oak", .85, start=True)
            for i in range(4):
                with placed((0, -.5 + i, 0)):
                    belt_straight.make(f"{side}_{i + 1}", "oak")
            for y in (-1.15, .25, 1.75, 3.25):
                with placed((0, y, 0)):
                    belt_trestle.make()
    lighten()
