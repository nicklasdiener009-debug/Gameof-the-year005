"""Four beams of oak on six stone piers. South of the piers each draws the piston of a bronze cylinder, north of them each
pushes a crank of one shaft, a quarter round after its neighbour. A great wheel at its west end turns the pinion of the
drive shaft. In the south a round stone choir holds the fire under black cakes that arrive by belt; the clinker leaves
north. Pointed ribs of iron roof the ends of the hall, two towers with stacks stand beside the choir, a wheel window of
bronze turns in the north gable.
"""
from parts.machine import *
from power.common import pipe, pipe_end
from great_engine import sizes as s

CYL = s.PIVOT_Y - s.ARM
WHEEL_X = -12.6
PIERS = (-12.0, -7.6, -2.9, 2.9, 7.6, 12.0)


def make():
    bridge()
    cylinders()
    crank()
    for side, (x, lead) in s.SIDES.items():
        beam_(side, x, lead)
    choir()
    ribs()
    towers()
    drive_()
    belts()


def bridge():
    for x in PIERS:
        box("stone_cut", (1.6, 3.6, 1.0), (x, s.PIVOT_Y, .5), edge=.09)
        for y in (-1.15, 1.15):
            for k in range(17):
                box("stone_cut", (.95, .95, .992), (x, s.PIVOT_Y + y, 1.0 + k + .496), edge=.04)
        pointed_stones("stone_cut", 1.35, 14.3, .48, .9, (x, s.PIVOT_Y, 0), turned(0, 0, pi / 2), sharp=.85, stones=7)
        box("stone_cut", (1.2, 3.9, .55), (x, s.PIVOT_Y, 18.25), edge=.08)
        small_bearing((x, s.PIVOT_Y, s.PIVOT_Z), (1, 0, 0), bore=.22, size=6.4, h=.4)
    rod("steel", (-12.6, s.PIVOT_Y, s.PIVOT_Z), (12.6, s.PIVOT_Y, s.PIVOT_Z), .20, 24)
    for y in (-1.6, 1.6):
        beam("oak", (-12.4, s.PIVOT_Y + y, 18.65), (12.4, s.PIVOT_Y + y, 18.65), .42, edge=.03)
        for i in range(31):
            x = -12.4 + 24.8 * i / 30
            rod("iron_forged", (x, s.PIVOT_Y + y, 18.85), (x, s.PIVOT_Y + y, 20.0), .035, 8)
        beam("oak", (-12.4, s.PIVOT_Y + y, 20.05), (12.4, s.PIVOT_Y + y, 20.05), .14, .1, edge=.02)


def cylinders():
    for x, _ in s.SIDES.values():
        box("stone_cut", (3.0, 3.0, 3.4), (x, CYL, 1.7), edge=.14)
        box("stone_cut", (3.4, 3.4, .5), (x, CYL, 3.65), edge=.1)
        lathe("bronze", [(1.1, 3.9), (1.35, 3.9), (1.35, 4.3), (1.1, 4.45), (1.1, 10.4), (1.35, 10.5), (1.35, 10.9), (.4, 11.2), (.2, 11.45), (.2, 11.55)], (x, CYL, 0), sides=40)
        for z in (5.6, 7.4, 9.2):
            lathe("iron_forged", [(1.1, z - .14), (1.18, z - .1), (1.18, z + .1), (1.1, z + .14)], (x, CYL, 0), sides=40)
        for k in range(12):
            a = 2 * pi * k / 12
            nut((x + 1.22 * math.cos(a), CYL + 1.22 * math.sin(a), 10.92), None, .12)


def beam_(side, x, lead):
    t = s.beam(lead)
    with moving(f"beam_{side}", (x, s.PIVOT_Y, s.PIVOT_Z), turned(t, 0, 0), swings=True):
        line = [(-s.ARM - .5, -.35), (-2.0, -.85), (2.0, -.85), (s.ARM + .5, -.35), (s.ARM + .5, .35), (2.0, .9), (-2.0, .9), (-s.ARM - .5, .35)]
        plate("oak", line, .7, (0, 0, 0), SIDE, edge=.06)
        for y in (-5.6, -2.8, 0, 2.8, 5.6):
            box("iron_forged", (.82, .28, 1.95 - abs(y) * .15), (0, y, 0), edge=.03)
        for y in (-s.ARM, s.ARM):
            rod("steel", (-.72, y, 0), (.72, y, 0), .16, 20)
    y0, z0 = s.pin(lead)
    top = (s.PIVOT_Y + s.ARM * math.cos(t), s.PIVOT_Z + s.ARM * math.sin(t))
    with moving(f"pitman_{side}", (x, y0, z0), swings=True):
        for q in (-.55, .55):
            beam("iron_forged", (q, 0, 0), (q, top[0] - y0, top[1] - z0), .2, .38, edge=.03)
            for y, z in ((0, 0), (top[0] - y0, top[1] - z0)):
                tube("bronze", (q - .15, y, z), (q + .15, y, z), .42, .18, 24, .012)
        for f in (.3, .55, .8):
            beam("iron_forged", (-.55, (top[0] - y0) * f, (top[1] - z0) * f), (.55, (top[0] - y0) * f, (top[1] - z0) * f), .17, edge=.02)
    front = (s.PIVOT_Y - s.ARM * math.cos(t), s.PIVOT_Z - s.ARM * math.sin(t))
    with moving(f"piston_{side}", (x, CYL, front[1]), swings=True):
        rod("steel", (0, 0, 11.45 - front[1] - 2.3), (0, 0, -.4), .18, 20)
        box("iron_forged", (1.3, .6, .5), (0, 0, -.4), edge=.04)
        for q in (-.55, .55):
            beam("iron_forged", (q, 0, -.4), (q, 0, .24), .18, edge=.02)


def crank():
    with moving("crank", (0, s.CRANK_Y, s.CRANK_Z), spin="x", ratio=1 / 3):
        stops = [WHEEL_X - .7]
        for x, _ in s.SIDES.values():
            stops += [x - .9, x + .9]
        stops.append(11.6)
        for a, b in zip(stops[::2], stops[1::2]):
            rod("iron_forged", (a, 0, 0), (b, 0, 0), .34, 16)
        for x, lead in s.SIDES.values():
            y, z = s.pin(lead)
            y, z = y - s.CRANK_Y, z - s.CRANK_Z
            rod("steel", (x - .9, y, z), (x + .9, y, z), .175, 20)
            for q in (-.92, .92):
                plate("iron_forged", hull([(0, 0, .65), (y, z, .36)], 14), .24, (x + q, 0, 0), SIDE, edge=.025)
                plate("iron_cast", hull([(0, 0, .5), (-y * .8, -z * .8, .95)], 14), .24, (x + q, 0, 0), SIDE, edge=.025)
        gear("iron_cast", s.WHEEL, s.M, .5, (WHEEL_X, 0, 0), Y90, spokes=10, bore=.3, hub=.95, phase=pi / s.WHEEL)
        tube("iron_forged", (WHEEL_X - .42, 0, 0), (WHEEL_X + .42, 0, 0), 5.25, 4.75, 96, .04)
    for x in (-11.2, -7.6, -2.9, 2.9, 7.6, 11.9):
        small_bearing((x, s.CRANK_Y, s.CRANK_Z), (1, 0, 0), bore=.36, size=9.4, h=.6)
        box("stone_cut", (1.2, 3.0, s.CRANK_Z - 1.0), (x, s.CRANK_Y, (s.CRANK_Z - 1.0) / 2), edge=.15)
        box("stone_cut", (1.5, 3.4, .45), (x, s.CRANK_Y, s.CRANK_Z - .95), edge=.1)


def drive_():
    with moving("main_shaft", (0, 0, SHAFT), spin="x", ratio=-1.0):
        lathe("iron_forged", [(0, -14.96), (.047, -14.96), (.047, -13.2), (.2, -13.1), (.2, -12.1), (0, -12.1)], turn=Y90, sides=8, edge=.002)
        coupling(-1, 15.0)
        gear("iron_forged", s.PINION, s.M, .56, (WHEEL_X, 0, 0), Y90, spokes=0, bore=.047, hub=.45)
    for x in (-14.4, -12.0):
        stand(x, 0)


def choir():
    y, r = -14.6, 3.6
    openings = [math.radians(a) for a in (-90, -30, 30, 90, 150, 210)]

    for a in openings:
        round_wall("stone_cut", lambda t: (r - .08 * t, 4.0 * t), 8, 3, (0, y, 0), deep=.55, edge=.025, start=a + .3, end=a + pi / 3 - .3)
        for side in (-1, 1):
            c = a + side * .27
            for k in range(8):
                box("stone_cut", (.7, .62, .492), ((r - .3) * math.cos(c), y + (r - .3) * math.sin(c), .5 * k + .246), turned(0, 0, c), edge=.025)
    round_wall("stone_cut", lambda t: (r - .08 - .04 * t, 4.0 + 2.0 * t), 4, 24, (0, y, 0), deep=.55, edge=.025)
    for a in openings:
        pointed_frame("bronze", 1.6, 4.4, .3, .5, (r * math.cos(a) * .99, y + r * math.sin(a) * .99, 0), turned(0, 0, a + pi / 2) @ X90)
    lathe("stone_cut", [(r - .2, 5.95), (r + .35, 6.05), (r + .35, 6.5), (r - .4, 6.65), (r - .7, 6.6)], (0, y, 0), sides=48, edge=.04)
    lathe("slate", [(r + .2, 6.55), (2.2, 9.0), (1.0, 11.4), (.75, 11.6)], (0, y, 0), sides=12)
    for k in range(12):
        a = 2 * pi * (k + .5) / 12
        rod("bronze", (.62 * math.cos(a), y + .62 * math.sin(a), 11.5), (.62 * math.cos(a), y + .62 * math.sin(a), 13.0), .09, 8)
    lathe("slate", [(1.0, 13.0), (.4, 14.1), (0, 15.4)], (0, y, 0), sides=12)
    lathe("iron_cast", [(2.3, .0), (2.5, .5), (2.1, 1.0), (1.9, 1.1)], (0, y, 0), sides=40)
    lathe("fire", [(1.9, 1.0), (1.4, 1.9), (.9, 2.3), (.4, 3.2), (0, 3.8)], (0, y, 0), sides=20)
    mark("fire_1", (0, y, 2.0))
    pipe_end((-7.5, -21.0, 2.5), (0, -1, 0))
    pipe([(-7.5, -20.86, 2.5), (-7.5, y, 2.5), (-r + .3, y, 2.5)], radius=.2, bend=.9, rings=[((-7.5, -18.5, 2.5), (0, 1, 0))])


def arch_line(y, wide, spring, sharp, out=0.0):
    return [(x, y, z) for x, z in [(-wide / 2 - out, 0)] + outward(pointed(wide, spring, 22, sharp), out) + [(wide / 2 + out, 0)]]


def ribs():
    wide, spring, sharp = 27.0, 8.0, .75
    rows = (-19.4, -11.6, 10.2, 14.8, 19.4)
    for y in rows:
        for out, thick in ((0, .5), (.9, .28)):
            sweep("iron_forged", arch_line(y, wide, spring, sharp, out), rect(thick, thick * 1.2), edge=thick * .1)
        inner, outer = arch_line(y, wide, spring, sharp), arch_line(y, wide, spring, sharp, .9)
        for i in range(2, len(inner) - 2, 2):
            rod("iron_forged", inner[i], outer[i + 1], .09, 8, edge=0)
            rod("iron_forged", outer[i + 1], inner[i + 2], .09, 8, edge=0)
        for x in (-wide / 2 - .45, wide / 2 + .45):
            box("stone_cut", (1.8, 1.4, 1.6), (x, y, .8), edge=.1)
    peak = tip(wide, spring, sharp) + 1.1
    for a, b in ((-19.4, -11.6), (10.2, 19.4)):
        beam("iron_forged", (0, a, peak), (0, b, peak), .4, edge=.05)
        line = arch_line(0, wide, spring, sharp, .9)
        for i in (8, 15, 30, 37):
            beam("iron_forged", (line[i][0], a, line[i][2]), (line[i][0], b, line[i][2]), .25, edge=.03)
    with moving("rose", (0, 19.4, 19.0), spin="y", ratio=1 / 3):
        for r, t in ((5.2, .35), (4.2, .2), (1.1, .25)):
            sweep("bronze", [(r * math.cos(2 * pi * i / 48), 0, r * math.sin(2 * pi * i / 48)) for i in range(48)], rect(t, t), closed=True, edge=.03)
        for k in range(12):
            a = 2 * pi * k / 12
            beam("bronze", (1.1 * math.cos(a), 0, 1.1 * math.sin(a)), (5.1 * math.cos(a), 0, 5.1 * math.sin(a)), .18, edge=.02)
            sweep("iron_forged", [(3.2 * math.cos(a + pi / 12) + .8 * math.cos(2 * pi * i / 16), 0, 3.2 * math.sin(a + pi / 12) + .8 * math.sin(2 * pi * i / 16)) for i in range(16)], rect(.12, .12), closed=True, edge=.015)
        lathe("brass", [(0, -.4), (.55, -.3), (.55, .3), (0, .4)], (0, 0, 0), towards((0, 1, 0)), sides=20)
    beam("iron_forged", (-9.6, 19.4, 19.0), (-5.3, 19.4, 19.0), .2, edge=.03)
    beam("iron_forged", (9.6, 19.4, 19.0), (5.3, 19.4, 19.0), .2, edge=.03)
    for sx in (-1, 1):
        beam("iron_forged", (sx * .3, 19.4, 24.2), (sx * .3, 19.4, peak - 1.2), .2, edge=.03)


def towers():
    for i, x in enumerate((-9.8, 9.8)):
        y = -16.2
        box("stone_cut", (5.0, 5.0, 1.0), (x, y, .5), edge=.15)
        for side in range(4):
            with placed((x, y, 0), turned(0, 0, pi / 2 * side)):
                flat_wall("stone_cut", 3.8, 9.0, .5, .9, 1.5, (0, -2.0, 1.0))
                pointed_frame("bronze", 1.3, 4.5, .18, .2, (0, -2.3, 2.5), X90)
                box("iron_cast", (1.3, .08, 5.2), (0, -2.26, 5.1), edge=0)
        box("stone_cut", (5.0, 5.0, .7), (x, y, 10.35), edge=.14)
        lathe("brick_laid", [(1.9, 10.7), (1.15, 34.0)], (x, y, 0), sides=16)
        for z in (15, 20, 25, 30):
            r = 1.9 - .75 * (z - 10.7) / 23.3
            tube("iron_forged", (x, y, z - .2), (x, y, z + .2), r + .12, r - .05, 24, .02)
        lathe("stone_cut", [(.8, 34.0), (1.75, 34.2), (1.75, 34.8), (1.3, 35.0), (.8, 35.0)], (x, y, 0), sides=8, edge=.05)
        for k in range(8):
            a = 2 * pi * (k + .5) / 8
            rod("iron_forged", (x + 1.35 * math.cos(a), y + 1.35 * math.sin(a), 35.0), (x + 1.35 * math.cos(a), y + 1.35 * math.sin(a), 36.8), .12, 8)
        lathe("slate", [(1.75, 36.7), (.7, 38.2), (.1, 39.7), (0, 40.0)], (x, y, 0), sides=8)
        mark(f"smoke_{i + 1}", (x, y, 36.0))


def belts():
    belt_in("belt_in_1", 0, -21.0, 2.45)
    belt_out("belt_out_1", 0, 21.0, 2.45)
    box("iron_cast", (.9, 26.0, .12), (0, 5.5, .42), edge=.02)
    for x in (-.5, .5):
        box("iron_cast", (.1, 26.0, .5), (x, 5.5, .62), edge=.02)
    for k in range(9):
        box("stone_cut", (1.4, .7, .36), (0, -6.5 + 3.0 * k, .18), edge=.05)
