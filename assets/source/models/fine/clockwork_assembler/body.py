"""The Clockwork Assembler, 14 x 12 m, 11 high, stage 4. A concept: outline, the movement, the waiting and the meeting.

Three belts bring three kinds of part: wheels from the south west, springs from the south, plates from the south east.
At the end of each stands an arm with a counterweight, pivoted halfway between its belt and the round setting table.
The arms only move together: while one belt is still empty the others hold their part, the queue stands behind it and
the empty place shows a raised flag. Then all three swing up and over at once, set their parts on the table, and the
ram comes down from under the great crook that reaches over from the north and carries the master wheel.

Drive: the shaft runs north of the table, between the legs of the crook. Each arm carries a 48 tooth wheel on its axle,
turned to and fro by a 24 tooth pinion that the cam wheel under the table rocks. The finished movement leaves north.
"""
from blast_works.thrift import diet
from parts.machine import *

# near twins drawn as one surface
SAME = {"oak_dark": "oak", "steel": "iron_forged"}

BACK = 3.4                              # y of the main shaft
TABLE = V((0, 1.0, 1.02))
PIN = 1.6                               # height of the arms' axles and of the pins at their ends
LIE = (1.14, 1.2, 1.05)                 # middle of a wheel, a spring, a plate lying on belt or table; the claws grip it there
ARMS = (("w", V((-4.5, 1.0, 0)), V((-.45, 1.0, 0))), ("s", V((0, -3.2, 0)), V((0, .55, 0))), ("e", V((4.5, 1.0, 0)), V((.45, 1.0, 0))))
MOD = .02
SIDE = .55                              # an arm stands so far beside the line of its parts, which hang clear of it
RAM = 3.3                               # foot of the ram at rest
PITCH = 1.4                             # between two waiting parts


def arm_frame(i):
    """Its axle, its turn (local x from the table to the belt) and its length."""
    _, c, t = ARMS[i]
    mid, out = (c + t) / 2, c - t
    turn = turned(0, 0, math.atan2(out.y, out.x))
    return V((mid.x, mid.y, PIN)) + turn @ V((0, SIDE, 0)), turn, out.length / 2


def spline(points, steps=8):
    p = [V(points[0])] + [V(q) for q in points] + [V(points[-1])]
    out = []
    for a, b, c, d in zip(p, p[1:], p[2:], p[3:]):
        for i in range(steps):
            t = i / steps
            out.append(b + (c - a) * t / 2 + (a - b * 2.5 + c * 2 - d / 2) * t * t + (-a / 2 + b * 1.5 - c * 1.5 + d / 2) * t ** 3)
    return out + [V(points[-1])]


def piece(kind, place=(0, 0, 0)):
    """A part with its middle here: a wheel, a spring or a plate."""
    with placed(place):
        if kind == 0:
            gear("bronze", 24, .022, .08, spokes=4, bore=.05)
            rod("steel", (0, 0, -.12), (0, 0, .14), .045, 10)
        elif kind == 1:
            sweep("steel", [(.19 * math.cos(a), .19 * math.sin(a), -.14 + .28 * q / 120) for q in range(121) for a in (2 * pi * q / 24,)], .024, round_=0)
            for z in (-.16, .16):
                tube("bronze", (0, 0, z - .02), (0, 0, z + .02), .23, .12, 20)
        else:
            plate("iron_forged", circle(.3, 8, start=pi / 8), .06, holes=[circle(.09, 12)], edge=.01)
            for a in range(4):
                c, s = math.cos(pi * a / 2), math.sin(pi * a / 2)
                lathe("gold", [(0, .03), (.035, .03), (.02, .1), (0, .11)], (c * .18, s * .18, 0), sides=8)


def arm(i):
    name = ARMS[i][0]
    pivot, turn, r = arm_frame(i)
    with moving(f"arm_{name}", pivot, turn, cycle=1):
        for y in (-.17, .17):
            plate("iron_forged", [(-.75, -.09), (0, -.22), (r, -.08), (r + .09, 0), (r, .08), (0, .22), (-.75, .09)], .06, (0, y, 0), X90, edge=.012)
        for x in (r * .35, r * .68):
            box("bronze", (.09, .42, .07), (x, 0, 0))
        for y in (-.21, .21):
            sweep("gold", [(0, y, .2), (r, y, .07)], .022, round_=1)
        rod("steel", (0, -.66, 0), (0, .66, 0), .055, 12)
        rod("steel", (r, -SIDE - .1, 0), (r, .24, 0), .035, 10)
        lathe("stone_cut", [(0, -.23), (.2, -.21), (.27, 0), (.2, .21), (0, .23)], (-.72, 0, 0), X90, 20)
        for y in (-.19, .19):
            tube("bronze", (-.72, y - .03, 0), (-.72, y + .03, 0), .285, .25, 20)
        gear("bronze", 48, MOD, .08, (0, .34, 0), X90, spokes=6, bore=.06)
    with moving(f"hand_{name}", pivot, turn, cycle=1):
        tube("bronze", (r, -SIDE - .08, 0), (r, -SIDE + .08, 0), .075, .038, 16)
        rod("iron_forged", (r, -SIDE, -.06), (r, -SIDE, -.3), .045, 10)
        for s in (-1, 1):
            sweep("iron_forged", [(r, -SIDE, -.28), (r + s * .28, -SIDE, -.31), (r + s * .36, -SIDE, -.4), (r + s * .31, -SIDE, -.5)], .022, round_=1)
    with placed(pivot, turn):
        for y in (-.57, .57):
            sweep("oak", [(-.45, y, -PIN), (-.06, y, -.1), (0, y, 0)], .085, round_=1)
            sweep("oak", [(.45, y, -PIN), (.06, y, -.1), (0, y, 0)], .085, round_=1)
            tube("bronze", (0, y - .07, 0), (0, y + .07, 0), .12, .06, 16)
        stack("stone_cut", [(0, 0), (0, .1), (.05, .18)], 1.15, 1.4, (0, 0, -PIN))
    drop = 72 * MOD / 2
    with moving(f"pinion_{name}", placed_at(pivot, turn, (0, .34, -drop)), turn, cycle=1):
        gear("iron_forged", 24, MOD, .1, turn=X90, spokes=0, bore=.035, phase=pi / 24)
        rod("steel", (0, .28, 0), (0, .76, 0), .035, 10)
    low = placed_at(pivot, turn, (0, .72, -drop))
    box("iron_forged", (.16, .16, drop), (low.x, low.y, (PIN - drop) / 2))
    rod("iron_forged", (low.x, low.y, .2), (TABLE.x, TABLE.y, .2), .05, 8)


def placed_at(place, turn, p):
    return place + turn @ V(p)


def parts_on_belts():
    for i in (0, 2):
        _, c, _ = ARMS[i]
        with moving(f"held_{ARMS[i][0]}", (c.x, c.y, LIE[i]), cycle=1):
            piece(i)
        for k in range(1, 6):
            with moving(f"queue_{ARMS[i][0]}_{k}", (c.x, max(-6 + .3, c.y - PITCH * k), LIE[i]), cycle=1):
                piece(i)
    c = ARMS[1][1]
    with moving("held_s", (c.x, c.y, LIE[1]), cycle=1):
        piece(1)


def flags():
    for name, x, y in (("w", -5.6, 1.6), ("s", 1.2, -3.6), ("e", 5.6, 1.6)):
        stack("stone_cut", [(0, 0), (0, .14), (.06, .24)], .42, .42, (x, y, 0))
        rod("iron_forged", (x, y, .2), (x, y, 3.3), .045, 10)
        lathe("gold", [(0, 3.3), (.09, 3.38), (0, 3.55)], (x, y, 0), sides=12)
        with moving(f"flag_{name}", (x, y, 2.15), cycle=1):
            tube("bronze", (0, 0, -.1), (0, 0, .5), .08, .05, 12)
            plate("leather", [(.07, -.05), (.85, .08), (.6, .22), (.85, .38), (.07, .48)], .025, (0, 0, 0), X90)
            rod("gold", (.05, 0, .5), (.8, 0, .4), .018, 8)


def table():
    x, y, z = TABLE
    stack("stone_cut", [(0, 0), (0, .1), (.1, .2)], 1.9, 1.9, (x, y, 0))
    with placed((x, y, 0)):
        for a in range(6):
            c, s = math.cos(pi * a / 3), math.sin(pi * a / 3)
            sweep("iron_forged", [(c * .72, s * .72, .2), (c * .46, s * .46, .7), (c * .68, s * .68, .9)], .045, round_=1)
        lathe("oak", [(0, .88), (.82, .88), (.86, .95), (.82, z), (0, z)], sides=32)
        tube("bronze", (0, 0, .91), (0, 0, .99), .9, .84, 40)
    with moving("cam_wheel", (x, y, .52), spin="z", ratio=1 / 8):
        gear("bronze", 36, .024, .09, spokes=6, bore=.05)
        for a in range(3):
            c, s = math.cos(2 * pi * a / 3), math.sin(2 * pi * a / 3)
            lathe("iron_forged", [(0, .04), (.11, .04), (.08, .17), (0, .18)], (c * .28, s * .28, 0), sides=12)
    with moving("product", (x, y, z + .06), cycle=1):
        for dz, r in ((0, .36), (.22, .3)):
            plate("gold", circle(r, 12), .045, (0, 0, dz), holes=[circle(.07, 12)], edge=.008)
        for a, (dx, dy, t) in enumerate(((-.16, .05, 16), (.14, .08, 12), (.02, -.17, 10))):
            gear("bronze", t, .022, .05, (dx, dy, .11), spokes=0, bore=.02)
        for a in range(4):
            c, s = math.cos(pi * a / 2 + pi / 4), math.sin(pi * a / 2 + pi / 4)
            rod("steel", (c * .25, s * .25, 0), (c * .25, s * .25, .22), .022, 8)


def crook():
    for side in (-1, 1):
        leg = spline([(side * 1.25, 4.7, .3), (side * .95, 4.6, 2.2), (side * .25, 4.35, 4.2), (side * .06, 4.2, 5.4)])
        sweep("iron_forged", leg, [(-.17, -.2), (.17, -.2), (.17, .2), (-.17, .2)], edge=.03)
        sweep("gold", [p + V((side * .19, 0, 0)) for p in leg], .03, round_=1)
        stack("stone_cut", [(0, 0), (0, .25), (.12, .4), (.18, .55)], .95, 1.1, (side * 1.25, 4.7, 0))
    spine = spline([(0, 4.2, 5.2), (0, 3.95, 7.4), (0, 3.35, 9.5), (0, 1.9, 10.65), (0, .35, 10.2), (0, -.45, 8.9), (0, -.2, 7.7), (0, .45, 7.55), (0, .65, 8.05)], 10)
    for k, (a, b) in enumerate(zip(spine[::5], spine[5::5])):       # tapering to the curl
        thick = max(.09, .3 * (1 - k / 20))
        seg = spine[k * 5:k * 5 + 6]
        sweep("iron_forged", seg, [(-thick, -thick * .8), (thick, -thick * .8), (thick, thick * .8), (-thick, thick * .8)], edge=.02)
        sweep("gold", [p + V((thick + .015, 0, 0)) for p in seg], .025, round_=1)
        sweep("gold", [p - V((thick + .015, 0, 0)) for p in seg], .025, round_=1)
        if k % 2 == 0:
            tube("bronze", seg[0] - V((0, 0, .09)), seg[0] + V((0, 0, .09)), thick + .12, thick - .02, 16)
    lathe("gold", [(0, -.28), (.2, -.2), (.28, 0), (.2, .2), (0, .28)], spine[-1], sides=24)
    # the master wheel in the curl, on an axle from the spine
    hub = V((0, 1.6, 8.75))
    rod("steel", hub + V((0, -.25, 0)), (0, 3.6, hub.z), .09, 16)
    with moving("master_wheel", hub, spin="y", ratio=1 / 8):
        gear("bronze", 72, .034, .14, turn=X90, spokes=12, bore=.1)
        tube("gold", (0, -.12, 0), (0, -.07, 0), .72, .62, 48)
        for k in range(12):
            a = pi * k / 6
            lathe("gold", [(0, 0), (.07, 0), (0, .09)], (.95 * math.cos(a), -.08, .95 * math.sin(a)), X90, 8)
    # the bracket that holds the ram
    x, y, z = TABLE
    for s in (-.3, .3):
        beam("iron_forged", (s * .5, 4.15, 6.1), (s, y, 5.35), .12, .16)
        sweep("iron_forged", [(s * .5, 4.3, 4.5), (s, 2.9, 4.9), (s, 1.6, 5.3)], .06, round_=1)
        rod("steel", (s, y, 4.27), (s, y, 5.4), .045, 10)
    for h in (4.27, 5.35):
        box("bronze", (.84, .3, .12), (0, y, h))
    mark("light_1", (0, y - .3, 5.6))
    lathe("heart", [(0, -.18), (.13, -.1), (.13, .06), (0, .2)], (0, y - .36, 5.55), sides=16)
    for a in range(6):
        c, s = math.cos(pi * a / 3), math.sin(pi * a / 3)
        sweep("iron_forged", [(c * q, y - .36 + s * q, 5.55 + h) for q, h in ((.04, -.24), (.2, -.08), (.19, .12), (.03, .28))], .014, round_=1)
    with moving("ram", (0, y, RAM), cycle=1):
        lathe("stone_cut", [(0, 0), (.34, 0), (.38, .08), (.3, .3), (0, .3)], sides=24)
        tube("bronze", (0, 0, .24), (0, 0, .32), .34, .1, 24)
        rod("iron_forged", (0, 0, .3), (0, 0, 2.5), .075, 12)
        box("iron_forged", (.66, .1, .09), (0, 0, .62))
        lathe("gold", [(0, 2.45), (.13, 2.55), (0, 2.75)], sides=16)


def drive():
    with placed((0, BACK, 0)):
        with moving("main_shaft", (0, 0, SHAFT), spin="x", ratio=-1.0):
            shaft(7.0, (-6.5, -3.5, -.7, .7, 3.5, 6.5))
            gear("bronze", 12, .03, .1, (-1.1, 0, 0), Y90, spokes=0, bore=.045)
        for x in (-6.5, -3.5, -.7, .7, 3.5, 6.5):
            stand(x, 0, braced=False)
    rod("iron_forged", (-1.1, BACK - .2, .9), (-.25, TABLE.y + .9, .52), .05, 8)


def goods():
    belt_in("belt_in_1", -4.5, -6.0, 6.95)
    belt_in("belt_in_2", 0, -6.0, 2.75)
    belt_in("belt_in_3", 4.5, -6.0, 6.95)
    belt_out("belt_out_1", 0, 6.0, 4.05)
    for k, (x, y) in enumerate(((-4.5, -6), (0, -6), (4.5, -6))):
        mark(f"way_in_{k + 1}_1", (x, y, 1.0))
    mark("way_out_1_1", (0, 6, 1.0))


def make():
    table()
    for i in range(3):
        arm(i)
    parts_on_belts()
    flags()
    crook()
    drive()
    goods()
    diet(SAME, small=.3, thin=.006, grid=.35)
