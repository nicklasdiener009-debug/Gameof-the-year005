"""The casting floor in the north: the tap runs into a ladle that hangs from a ring rail on seven slim pillars; the
ladle rides round a little, tips into a mould on the slow turning table and goes back. The table steps a twelfth every
four turns. Cold ingots leave over two roller ways to the two belts. Beside it a bell in its broken mould."""
from blast_works.common import *
from kit import *

spare(globals())

OUT_Y = 8.95                    # the roller ways
BELT_START = 9.55
PILLARS = [30, 90, 150, 210, 330, 250, 290]
TAP = 270
LADLE_LOW = 1.95


def mould(k):
    a = k * pi / 6
    with placed(polar(MOULD_R, a, 1.0), turned(0, 0, a)):
        stack("iron_cast", [(.05, 0), (0, .12), (0, .3), (-.03, .34), (-.03, .4)], 1.0, .66)
        hot = k % 12 in (11, 0, 1, 2)
        box("hot" if k % 12 in (11, 0) else "hot_red" if hot else "steel", (.8, .46, .08), (0, 0, .4), edge=.03)
        for s in (-1, 1):
            rod("iron_forged", (-.56, s * .2, .3), (.56, s * .2, .3), .03, sides=8)


def table():
    stack("stone_cut", [(0, 0), (0, .3), (.1, .45)], 2.0, 2.0, TABLE)
    for k in range(8):
        a = k * pi / 4
        p = TABLE + polar(2.4, a, .3)
        box("iron_forged", (.3, .24, .34), p - V((0, 0, .13)), turned(0, 0, a))
        rod("bronze", p + polar(-.17, a, .18), p + polar(.17, a, .18), .17, sides=20)
    with moving("table", TABLE, table=True):
        lathe("iron_forged", [(2.15, .66), (3.42, .66), (3.48, .76), (3.48, .9), (3.4, 1.0), (2.2, 1.0), (2.15, .9), (2.15, .66)], sides=72)
        ring("gold", 3.49, .8, .04, .07, 72)
        gear("bronze", 96, .068, .14, (0, 0, .56), spokes=0, bore=3.0, hub=3.07)
        for k in range(12):
            a = k * pi / 6 + pi / 12
            sweep("iron_forged", [polar(.3, a, .84), polar(1.2, a, .74), polar(2.2, a, .83)], .07, round_=1)
            mould(k)
        lathe("iron_forged", [(0, .47), (.34, .47), (.3, .9), (.42, 1.0), (.2, 1.15), (.1, 1.5), (0, 1.55)], sides=16)
        lathe("gold", [(0, 1.5), (.18, 1.66), (.07, 1.8), (0, 2.1)], sides=12)


def crane():
    ring("iron_forged", MOULD_R, RAIL_Z, .26, .3, 72, place=(TABLE.x, TABLE.y, 0))
    ring("gold", MOULD_R + .14, RAIL_Z + .2, .04, .05, 72, place=(TABLE.x, TABLE.y, 0))
    for deg in PILLARS:
        a = math.radians(deg)
        r = 3.8
        p = TABLE + polar(r, a)
        stack("stone_cut", [(0, 0), (0, .3), (.06, .42)], .6, .6, p)
        lathe("iron_cast", [(.17, .4), (.17, .55), (.11, .7), (.085, 5.0), (.14, 5.1), (.09, 5.2), (.09, 6.4), (.15, 6.5), (.05, 6.7), (0, 7.3)], p, sides=12)
        for z in (1.5, 3.6):
            ring("gold", .12, z, .05, .09, 16, place=(p.x, p.y, 0))
        q = TABLE + polar(MOULD_R + .5, a, RAIL_Z + .75)
        out = TABLE + polar(MOULD_R + .5, a, RAIL_Z + .75)
        over = TABLE + polar(MOULD_R, a, RAIL_Z + .75)
        beam("iron_forged", p + V((0, 0, RAIL_Z + .75)), over, .12, .16)
        rod("iron_forged", over, over - V((0, 0, .46)), .045, sides=8)
        for low, rise in ((4.2, .95), (3.3, .35)):      # a pointed brace under the arm
            a0 = p + V((0, 0, low))
            end = p.lerp(q, .85)
            end.z = RAIL_Z + .7
            mid = a0.lerp(end, .35) + V((0, 0, rise * .6))
            sweep("iron_forged", [a0.lerp(mid, t).lerp(mid.lerp(end, t), t) for t in (i / 10 for i in range(11))], .045, round_=1)
    for k, deg in enumerate(PILLARS[:4]):               # the crown of pointed arches over the rail
        a = math.radians(deg)
        p, top = TABLE + polar(3.8, a, 6.5), TABLE + V((0, 0, 8.9))
        mid = TABLE + polar(3.3, a, 8.6)
        sweep("iron_forged", [p.lerp(mid, t).lerp(mid.lerp(top, t), t) for t in (i / 14 for i in range(15))], .065, round_=1)
    lathe("gold", [(0, -.3), (.22, 0), (.08, .2), (.16, .4), (.03, .7), (0, 1.3)], TABLE + V((0, 0, 8.9)), sides=12)


def ladle():
    """The trolley with its ladle, built at the tap; moves.py carries it round the table's middle."""
    at_tap = TABLE + polar(MOULD_R, math.radians(TAP))
    with moving("trolley", (at_tap.x, at_tap.y, RAIL_Z), ladle="trolley"):
        box("iron_forged", (.7, .5, .26), (0, 0, -.14), edge=.04)
        for s in (-1, 1):
            for x in (-.24, .24):
                rod("bronze", (x, s * .15, .43), (x, s * .23, .43), .12, sides=16)
                box("iron_forged", (.09, .05, .5), (x, s * .27, .14))
            chain("iron_forged", (s * .5, 0, -.3), (s * .66, 0, LADLE_LOW + .62 - RAIL_Z), .16, .022)
            rod("iron_forged", (s * .5, 0, -.3), (s * .1, 0, -.2), .04, sides=8)
    with moving("ladle", (at_tap.x, at_tap.y, LADLE_LOW + .55), ladle="pot"):
        lathe("iron_cast", [(0, -.55), (.32, -.5), (.5, -.2), (.58, .18), (.6, .22), (.52, .22), (.44, -.18), (0, -.36)], sides=28)
        lathe("hot", [(0, .1), (.5, .12)], sides=24)
        for z in (-.22, .12):
            ring("bronze", .52 if z < 0 else .57, z, .05, .09, 28)
        for s in (-1, 1):
            rod("iron_forged", (s * .55, 0, .06), (s * .74, 0, .06), .065, sides=12)
            sweep("iron_forged", [(s * .66, 0, .06), (s * .66, 0, .62)], .04, round_=1)
    with moving("tap_stream", (0, 6.0, 2.9), stream="tap"):
        lathe("hot", [(.025, -.42), (.05, -.2), (.07, 0)], sides=10)
    pour = TABLE + polar(MOULD_R, math.radians(TAP + 60))
    with moving("pour_stream", (pour.x, pour.y, 2.0), stream="pour"):
        lathe("hot", [(.03, -.6), (.05, -.3), (.08, 0)], sides=10)


def roller_ways():
    for s in SIDES:
        for dy in (-.42, .42):
            beam("iron_forged", (s * 3.55, OUT_Y + dy, .86), (s * 7.0, OUT_Y + dy, .86), .07, .16)
        for i in range(12):
            x = s * (3.7 + .29 * i)
            with moving(f"roller_{'w' if s < 0 else 'e'}_{i + 1}", (x, OUT_Y, .9), spin="y", ratio=s * .875):
                rod("steel", (0, -.37, 0), (0, .37, 0), .085, sides=12)
                box("bronze", (.176, .05, .03), (0, .2, 0))
        for x in (3.8, 5.4, 6.9):
            for dy in (-.42, .42):
                stack("iron_forged", [(0, 0), (0, .08), (.04, .12), (.04, .82)], .14, .14, (s * x, OUT_Y + dy, 0))
            sweep("iron_forged", [(s * x, OUT_Y - .4, .2), (s * x, OUT_Y, .72), (s * x, OUT_Y + .4, .2)], .03, round_=1)
        with moving(f"turn_{'w' if s < 0 else 'e'}", (s * 7.5, OUT_Y, .9), spin="z", ratio=-s * .25):
            lathe("iron_forged", [(0, 0), (.42, 0), (.44, .06), (.38, .09), (0, .09)], sides=32)
            for k in range(6):
                beam("bronze", (0, 0, .095), polar(.36, k * pi / 3, .095), .04, .02)
        stack("stone_cut", [(0, 0), (0, .7), (.08, .88)], .7, .7, (s * 7.5, OUT_Y, 0))


def bell():
    place = V((-5.35, 11.55, 0))
    lathe("brick_fire", [(1.0, 0), (1.3, 0), (1.3, .25), (1.0, .25), (1.0, 0)], place, sides=32)
    lathe("bronze", [(1.02, .05), (1.0, .2), (.84, .38), (.66, .85), (.58, 1.35), (.5, 1.55), (.3, 1.65), (0, 1.68)], place, sides=40)
    for z, r in ((.3, .93), (1.3, .6)):
        ring("gold", r, z, .05, .06, 40, place=place)
    for k in range(3):
        sweep("bronze", [place + polar(.2, k * pi / 3, 1.62), place + polar(.14, k * pi / 3, 1.95), place + polar(.14, k * pi / 3 + pi, 1.95), place + polar(.2, k * pi / 3 + pi, 1.62)], .05, round_=1)
    # half of the clay mould still stands round it, broken off unevenly
    rnd = dice()
    for i in range(9):
        a = pi * .45 + i * .17
        high = rnd.uniform(.5, 1.5)
        lathe("brick_fire", [(1.08, .25), (1.22, .25), (.86, .25 + high), (.74, .25 + high * .92), (1.08, .25)], place, sides=3, start=a, end=a + .165)
    for i in range(14):
        s = rnd.uniform(.1, .28)
        box("brick_fire", (s, s * 1.4, s * .5), place + V((rnd.uniform(-1.5, 1.5), rnd.uniform(-1.45, -.9), s * .25)), turned(rnd.random() * .4, 0, rnd.random() * 3), edge=.02)


def make():
    table()
    crane()
    ladle()
    roller_ways()
    bell()
    for s, k in ((-1, 1), (1, 2)):
        belt_out(f"belt_out_{k}", s * 7.5, 13.0, 13.0 - BELT_START)
        with placed((s * 7.5, 11.0, 0)):
            belt_trestle.make()
    light()
