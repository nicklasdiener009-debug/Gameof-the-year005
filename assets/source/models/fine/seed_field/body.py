"""Raised beds of dark earth on both sides of the drive shaft. Cams on the shaft rock two beams that lift and drop a slat
across the freshly sown south beds; a crank shakes two sieves over the north beds, which hang on iron links. Seed and straw
come by belt into the hoppers in the south, water by the pipe that runs across the field, and the harvest leaves in the north.
"""
import random

from parts.cam import *
from parts.house import coarse, sheet
from power.common import pipe, pipe_end
from seed_field.plan import *


def make():
    d = random.Random(7)
    for x, wide in COLUMNS:
        bed(x, wide, *SOUTH, d)
        bed(x, wide, *NORTH, d)
    for x, wide in COLUMNS:
        sprouts(x, wide, d)
        plants(x, wide, d)
    drive_()
    slat()
    sieves()
    water()
    goods()


def bed(x, wide, y0, y1, d):
    """Oak boards round a bed of earth that is a little uneven."""
    half = wide / 2
    for s in (-1, 1):
        box("oak", (.07, y1 - y0, .36), (x + s * half, (y0 + y1) / 2, .18), edge=.012, rounds=1, grain=1)
    for y in (y0, y1):
        box("oak", (wide + .07, .07, .36), (x, y, .18), edge=.012, rounds=1, grain=0)
        for s in (-1, 1):
            box("oak", (.13, .13, .46), (x + s * half, y, .23), edge=.015, rounds=1)
            box("iron_forged", (.15, .15, .03), (x + s * half, y, .40), edge=.003, rounds=1)
    nx, ny = 10, 22
    points = [(x - half + .03 + (wide - .06) * i / nx, y0 + .03 + (y1 - y0 - .06) * j / ny,
               SOIL + d.uniform(-.018, .018) + (.035 if i % 2 else -.02)) for i in range(nx + 1) for j in range(ny + 1)]
    n = ny + 1
    faces = [(i * n + j, (i + 1) * n + j, (i + 1) * n + j + 1, i * n + j + 1) for i in range(nx) for j in range(ny)]
    coarse(sheet("earth", points, faces, uv=[[(points[c][0], points[c][1]) for c in f] for f in faces]))


def leaf(points, faces, at, turn, long, wide, lift):
    """A pointed leaf that bends over, two sided."""
    out, side, up = V((math.cos(turn), math.sin(turn), 0)), V((-math.sin(turn), math.cos(turn), 0)), V((0, 0, 1))
    k = len(points)
    middle, tip_ = at + out * long * .5 + up * lift, at + out * long + up * lift * .55
    points += [at, middle + side * wide / 2, middle + up * wide * .12, middle - side * wide / 2, tip_]
    points += [p - up * .002 for p in points[k:]]                 # the underside has corners of its own
    for f in ((0, 1, 2), (0, 2, 3), (1, 4, 2), (2, 4, 3)):
        faces.append(tuple(k + i for i in f))
        faces.append(tuple(k + 5 + i for i in f[::-1]))


def sprouts(x, wide, d):
    """The south beds: straw pressed over the rows, and the first green coming through."""
    straws, sf, green, gf = [], [], [], []
    for r in range(int(wide / .42)):
        row = x - wide / 2 + .28 + r * (wide - .5) / max(1, int(wide / .42) - 1)
        y = SOUTH[0] + .2
        while y < SOUTH[1] - .15:
            at = V((row + d.uniform(-.04, .04), y, SOIL + .03))
            for k in range(3):
                leaf(green, gf, at, d.uniform(0, 6.28), d.uniform(.06, .11), .045, d.uniform(.04, .08))
            for k in range(5):
                a, p = d.uniform(0, 6.28), at + V((d.uniform(-.13, .13), d.uniform(-.13, .13), d.uniform(0, .025)))
                along = V((math.cos(a), math.sin(a), 0))
                side = V((-along.y, along.x, 0)) * .008
                i = len(straws)
                straws += [p - along * .11 - side, p + along * .11 - side, p + along * .11 + side + V((0, 0, .012)), p - along * .11 + side]
                sf.append((i, i + 1, i + 2, i + 3))
            y += d.uniform(.19, .25)
    coarse(sheet("leaf", green, gf, grain=2))
    coarse(sheet("straw", straws, sf, grain=2))


def plants(x, wide, d):
    """The north beds: full plants, their vines on low stakes, pods and squash among the leaves."""
    green, gf = [], []
    for r in range(int(wide / .6)):
        row = x - wide / 2 + .38 + r * (wide - .72) / max(1, int(wide / .6) - 1)
        y = NORTH[0] + .3
        while y < NORTH[1] - .25:
            at = V((row + d.uniform(-.05, .05), y, SOIL))
            high = d.uniform(.38, .62)
            rod("oak", at, at + V((0, 0, high + .1)), .013, 6)
            for k in range(22):
                q = k / 22
                leaf(green, gf, at + V((0, 0, .04 + high * q)), k * 2.4 + d.uniform(-.3, .3), d.uniform(.16, .27) * (1 - .45 * q), d.uniform(.10, .15), d.uniform(.01, .08))
            if d.random() < .5:
                lathe("copper_old", [(0, 0), (.075, .012), (.10, .06), (.085, .115), (.02, .13), (0, .125)], at + V((d.uniform(-.18, .18), d.uniform(-.15, .15), .02)), sides=14)
            else:
                for s in (-1, 1):
                    rod("straw", at + V((s * .06, 0, high * .6)), at + V((s * .13, .02, high * .6 - .13)), .018, 6)
            y += d.uniform(.42, .5)
    coarse(sheet("leaf", green, gf, grain=2))


def drive_():
    with moving("main_shaft", (0, 0, SHAFT), spin="x", ratio=-1.0):
        shaft(6.0, (-5.765, -.9, .9, 5.765), close=())
        for x in ROCKERS:
            cam(x, CAM, OUT)
        cam(0, CRANK_R, CRANK_OUT)
    for x in (-5.765, -.9, .9, 5.765):
        stand(x, 0, braced=True)
    mark("port_drive", (-6.0, 0, SHAFT))
    mark("port_drive_2", (6.0, 0, SHAFT))


def slat():
    low = .50
    for x in ROCKERS:
        rocker("slat_" + ("w" if x < 0 else "e"), x, CAM, OUT, -1.25, 2.45, 1.25, low + .08)
    with moving("slat", (0, -2.5, low), pull=OUT):
        beam("oak", (-5.3, 0, 0), (5.3, 0, 0), .30, .12, edge=.02)
        for x in (-4.6, -3.5, -1.5, -.5, .5, 1.5, 3.5, 4.6):
            box("iron_forged", (.07, .34, .14), (x, 0, 0), edge=.006)
        for i in range(52):
            x = -5.2 + 10.4 * i / 51
            box("iron_forged", (.035, .24, .05), (x, 0, -.08), edge=.006, rounds=1)
        for x in ROCKERS:
            box("iron_forged", (.10, .10, .12), (x, 0, .09), edge=.008)


def sieves():
    start = pin_y(0)
    for x in (-5.55, -2.38, 2.38, 5.55):
        beam("oak", (x, SIEVE_Y, 0), (x, SIEVE_Y, HUNG + .08), .15, .15, edge=.015)
        box("stone_cut", (.3, .3, .14), (x, SIEVE_Y, .07), edge=.014)
        for s in (-1, 1):
            beam("oak", (x, SIEVE_Y + s * .5, 0), (x, SIEVE_Y, 1.0), .09, .09, edge=.01)
    beam("oak", (-5.65, SIEVE_Y, HUNG), (5.65, SIEVE_Y, HUNG), .14, .14, edge=.015)
    z = SIEVE_Z
    for n, x in (("w", -3.95), ("e", 3.95)):
        for k, at in enumerate((x - 1.05, x + 1.05)):
            with moving(f"link_{n}{k}", (at, start, HUNG - .08), swing=HUNG - .08 - z):
                rod("iron_forged", (0, 0, 0), (0, 0, z - HUNG + .16), .02, 8)
                lathe("iron_forged", [(0, -.05), (.03, -.05), (.03, .05), (0, .05)], turn=Y90, sides=10)
        with moving(f"sieve_{n}", (x, start, z), shake=True):
            for s in (-1, 1):
                box("oak", (2.2, .05, .16), (0, s * .42, 0), edge=.008, rounds=1, grain=0)
                box("oak", (.05, .84, .16), (s * 1.09, 0, 0), edge=.008, rounds=1, grain=1)
                box("iron_forged", (.09, .1, .2), (s * 1.05, 0, .02), edge=.006)
            for i in range(15):
                rod("iron_forged", (-1.07 + 2.14 * i / 14, -.40, -.06), (-1.07 + 2.14 * i / 14, .40, -.06), .007, 6)
            for i in range(7):
                rod("iron_forged", (-1.07, -.40 + .8 * i / 6, -.07), (1.07, -.40 + .8 * i / 6, -.07), .007, 6)
            lathe("straw", [(0, -.05), (.62, -.05), (.3, .04), (0, .07)], sides=14)
    with moving("sieve_bar", (0, start, z), shake=True):
        beam("iron_forged", (-3.0, -.46, 0), (3.0, -.46, 0), .06, .09, edge=.008)
        for a, b in (((0, -.46, 0), (0, -.46, .22)), ((0, -.46, .22), (0, 0, .22)), ((0, 0, .22), (0, 0, 0))):
            beam("iron_forged", a, b, .07, .07, edge=.008)
        lathe("steel", [(0, -.08), (.03, -.08), (.03, .08), (0, .08)], turn=Y90, sides=12)
    y, up = crank(0)
    with moving("long_rod", (0, y, up), link=True):
        # an iron strap round the eccentric, the oak rod from its rim to the pin of the sieves
        end = V((0, start - y, z - up))
        tube("iron_forged", (-.052, 0, 0), (.052, 0, 0), CRANK_R + .05, CRANK_R + .004, 40, .004)
        beam("oak", end.normalized() * (CRANK_R + .03), end, .08, .10, edge=.01)
        tube("iron_forged", end + V((-.05, 0, 0)), end + V((.05, 0, 0)), .075, .03, 20, .004)


def water():
    pipe_end((-3.0, -6.0, 2.5), (0, -1, 0))
    mark("port_pipe_in_1", (-3.0, -6.0, 2.5))
    pipe([(-3.0, -5.86, 2.5), (-3.0, -3.55, 2.5), (-5.6, -3.55, 2.5)], radius=.09, bend=.3)
    pipe([(-3.0, -3.9, 2.5), (-3.0, -3.55, 2.5), (5.6, -3.55, 2.5)], radius=.09, bend=.25)
    for i in range(22):
        x = -5.2 + 10.4 * i / 21
        lathe("copper_old", [(0, -.17), (.035, -.17), (.014, -.12), (.014, -.06), (0, -.06)], (x, -3.55, 2.5), sides=10)
    for x in (-5.6, 0, 5.6):
        beam("oak", (x, -3.55, 0), (x, -3.55, 2.4), .12, .12, edge=.012)
        box("oak", (.2, .24, .06), (x, -3.55, 2.39), edge=.008)
        box("stone_cut", (.26, .26, .12), (x, -3.55, .06), edge=.012)


def hopper(x, y, roof):
    """A boarded hood over the end of a belt, in which what arrives or leaves is changed."""
    for s in (-1, 1):
        box("oak", (.06, .8, .62), (x + s * .50, y, 1.34), edge=.01, rounds=1, grain=1)
        for t in (-1, 1):
            beam("oak", (x + s * .50, y + t * .36, 0), (x + s * .50, y + t * .36, 1.7), .1, .1, edge=.01)
    for s in (-1, 1):
        box("iron_forged", (1.08, .03, .05), (x, y + s * .41, 1.45), edge=.004)
    box("oak", (1.0, .06, .46), (x, y + roof * .39, 1.40), edge=.01, rounds=1)
    for s in (-1, 1):
        box("straw", (.62, .92, .05), (x + s * .27, y, 1.80), turned(0, s * .50, 0), edge=.012)


def goods():
    for k, x in enumerate((-3.0, 3.0)):
        belt_in(f"belt_in_{k + 1}", x, -6.0, 1.25)
        hopper(x, -4.85, 1)
        mark(f"port_belt_in_{k + 1}", (x, -6.0, 1.0))
        mark(f"way_in_{k + 1}_1", (x, -6.0, 1.0))
        mark(f"way_in_{k + 1}_2", (x, -4.8, 1.0))
    belt_out("belt_out_1", 0, 6.0, 1.25)
    hopper(0, 4.85, -1)
    mark("port_belt_out_1", (0, 6.0, 1.0))
    mark("way_out_1_1", (0, 4.8, 1.0))
    mark("way_out_1_2", (0, 6.0, 1.0))
