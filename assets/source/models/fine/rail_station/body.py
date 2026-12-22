"""Rail station, 16 x 15 x 34 m. x east, y north, z up. One track runs south to north under a tiled shed on trusses of
oak and steel; platforms a metre high on both sides carry the belts. A gantry runs over the track and moves crates
between wagon and platform, by a line shaft under the eaves that the drive shafts reach through bevel wheels and an
upright shaft. A pipe runs in at the west to a filling arm. Signal mast, buffer, and two towers in the north."""
import math
import random

from mathutils import Vector as V

from farmfar.yard import bucket
from parts.house import *
from parts.machine import SHAFT, belt_in, belt_out, shaft

COL = 6.9
FRAMES = (-15.6, -10.8, -6.0, -1.2, 3.6, 8.4, 13.2)
EAVES, PITCH = 6.45, 38
HIGH = 6.0                              # the line shafts


def arc(a, b, bulge, n=8):
    a, b = V(a), V(b)
    up = V((0, 0, 1))
    return [a.lerp(b, i / n) + up * bulge * math.sin(math.pi * i / n) for i in range(n + 1)]


def track():
    d = random.Random(2)
    box("cobble", (4.2, 33.6, .08), (0, 0, .02), edge=0)
    y = -16.5
    while y < 15.0:
        box("oak_dark", (2.3, .24, .12), (0, y, .09), turned(0, 0, d.uniform(-.015, .015)), edge=.010, rounds=1)
        y += .62
    for x in (-.74, .74):
        box("steel", (.075, 31.8, .03), (x, -1.1, .235), edge=.006, rounds=1)
        box("iron_forged", (.028, 31.8, .08), (x, -1.1, .185), edge=0)
    for x in (-.74, .74):                                    # the buffer
        beam("oak", (x, 15.35, .12), (x, 15.35, 1.15), .24, .24, edge=.016)
        beam("oak", (x, 16.25, .12), (x, 15.45, .90), .20, .16, edge=.012)
        lathe("leather", [(0, 0), (.20, 0), (.24, .08), (.20, .17), (0, .20)], (x, 15.22, .95), towards((0, -1, 0)), sides=24, edge=.008)
    beam("oak", (-1.15, 15.35, .95), (1.15, 15.35, .95), .26, .30, edge=.020)


def platforms():
    for s in (-1, 1):
        x0, x1 = sorted((s * 2.15, s * 7.55))
        for x, turn in ((s * 2.15, pi / 2), (s * 7.55, pi / 2)):
            flat_wall("stone_cut", 32.0, .86, .24, .29, .85, (x + s * (.12 if abs(x) < 4 else -.12), 0, 0), turned(0, 0, turn))
        for y in (-15.9, 15.9):
            flat_wall("stone_cut", x1 - x0 - .5, .86, .24, .29, .8, ((x0 + x1) / 2, y, 0))
        box("earth", (x1 - x0 - .4, 31.6, .80), ((x0 + x1) / 2, 0, .42), edge=0)
        # planks on top, a gap left for the way of the belts at x +-4
        for a, b in ((x0, min(s * 3.6, s * 4.4)), (max(s * 3.6, s * 4.4), x1)):
            planks(a, b, -16.0, 16.0, 1.0, .08, .34, "x", nails=False, seed=5 + s)
        box("stone_cut", (.34, 32.0, .12), (s * 2.28, 0, .95), edge=.016, rounds=1)      # the edge stones
        x = s * 4.0
        for q in (-.34, .34):
            box("oak", (.09, 30.4, .16), (x + q, 0, .99), edge=.008, rounds=1)
        box("leather", (.56, 30.4, .02), (x, 0, .985), edge=0)
        y = -14.8
        while y < 15.0:
            rod("oak", (x - .30, y, .93), (x + .30, y, .93), .055, 10)
            y += .50
        belt_in(f"belt_in_{1 if s < 0 else 2}", x, -17.0, 1.75)
        belt_out(f"belt_out_{1 if s < 0 else 2}", x, 17.0, 1.75)


def frames():
    ridge = EAVES + 7.6 * math.tan(math.radians(PITCH))
    for y in FRAMES:
        for s in (-1, 1):
            post(s * COL, y, 1.0, EAVES - .18, .28, stone=.24)
            sweep("iron_forged", [(s * (COL - .14), y, 4.4), (s * (COL - .5), y, 5.3), (s * (COL - 1.3), y, 5.9), (s * (COL - 2.4), y, EAVES - .2)], rect(.07, .09))
            sweep("steel", arc((s * (COL - .1), y, EAVES - .1), (0, y, ridge - .55), .35), rect(.10, .16))
            for t in (.3, .55, .8):                          # struts from the rib to the rafters
                p = V((s * (COL - .1), y, EAVES - .1)).lerp(V((0, y, ridge - .55)), t)
                low = p + V((0, 0, .35 * math.sin(math.pi * t)))
                rod("iron_forged", low, (low.x, y, EAVES + (7.6 - abs(low.x)) * math.tan(math.radians(PITCH)) - .20), .030, 10)
        tie("oak", (-COL - .2, y, EAVES - .05), (COL + .2, y, EAVES - .05), .20, .26, pegs=False)
        rod("iron_forged", (0, y, EAVES), (0, y, ridge - .55), .025, 10)
        lathe("bronze", [(0, -.10), (.09, -.05), (.07, .02), (0, .04)], (0, y, EAVES - .24), sides=16)
    for s in (-1, 1):
        beam("oak", (s * COL, -16.3, EAVES + .05), (s * COL, 13.8, EAVES + .05), .24, .24, edge=.014)
        beam("oak", (s * 3.4, -16.3, EAVES + 4.2 * math.tan(math.radians(PITCH)) - .25), (s * 3.4, 13.8, EAVES + 4.2 * math.tan(math.radians(PITCH)) - .25), .18, .22, edge=.012)
        beam("steel", (s * 6.55, -16.2, 5.05), (s * 6.55, 13.6, 5.05), .12, .16, edge=.008)         # the gantry's rails
        for y in FRAMES:
            beam("iron_forged", (s * COL, y, 4.5), (s * 6.55, y, 4.96), .10, .08, edge=.006)
    beam("oak", (0, -16.4, ridge - .30), (0, 14.0, ridge - .30), .20, .26, edge=.014)


def roof():
    with placed((0, -1.25, 0), turned(0, 0, pi / 2)):
        gable_roof("tile", 30.0, 15.2, EAVES, PITCH, over=.35, ends=.30, rafters=True, most=26000, step=1.2, boards=True)
    t = math.tan(math.radians(PITCH))
    for y, face in ((-16.25, -1), (13.75, 1)):
        with placed((0, y, 0), turned(0, 0, pi / 2)):
            gable(0, 15.2, EAVES + 1.9, PITCH, face, surface="oak", each=.30) if False else None
        with placed((0, y, 0), X90):                        # the end: boards above a wide pointed arch
            line = arc((-7.3, EAVES + .1, 0), (7.3, EAVES + .1, 0), 0)
            high = EAVES + 7.6 * t
            arch = [(-6.6, EAVES + .05)] + [(x, z) for x, z in ((-6.6 + 13.2 * i / 20, EAVES + .05 + 2.5 * math.sin(math.pi * i / 20) ** .75) for i in range(1, 20))] + [(6.6, EAVES + .05)]
            plate("oak_dark", [(-7.5, EAVES + .05)] + arch + [(7.5, EAVES + .05), (0, high)], .08, edge=.004, grain=1)
            sweep("oak", [(x, z, face * -.07) for x, z in arch], rect(.16, .14))
            for x in (-4.0, -2.0, 0, 2.0, 4.0):
                h = high - abs(x) * t - .25
                low = EAVES + .05 + 2.5 * math.sin(math.pi * (x + 6.6) / 13.2) ** .75
                beam("oak", (x, low, face * -.07), (x, h, face * -.07), .14, .08, edge=.008)


def towers():
    for s in (-1, 1):
        x, y = s * 6.55, 15.25
        for i, (z0, z1, w) in enumerate(((0, 1.6, 2.30), (1.6, 7.2, 2.10), (7.2, 11.6, 1.90))):
            for turn in (0, pi / 2, pi, -pi / 2):
                with placed((x, y, z0), turned(0, 0, turn)):
                    flat_wall("stone_cut" if i == 0 else "brick_laid", w - .12, z1 - z0, .12, .30 if i == 0 else .15, .55 if i == 0 else .42, (0, -w / 2 + .06, 0))
            for sx in (-1, 1):
                for sy in (-1, 1):
                    beam("oak", (x + sx * w / 2, y + sy * w / 2, z0), (x + sx * w / 2, y + sy * w / 2, z1), .16, .16, edge=.012)
            for turn in (0, pi / 2, pi, -pi / 2):
                with placed((x, y, 0), turned(0, 0, turn)):
                    box("stone_cut", (w + .18, .18, .16), (0, -w / 2, z1), edge=.016, rounds=1)
        for turn in (0, pi / 2, pi, -pi / 2):               # pointed windows
            with placed((x, y, 0), turned(0, 0, turn)):
                for low, high, wide, face in ((8.1, 10.6, .75, .96), (3.6, 5.6, .62, 1.06)):
                    with placed((0, -face - .03, 0), X90):
                        spring = low + high - low - tip(wide, 0, .8)
                        line = [(-wide / 2, low), (wide / 2, low)] + pointed(wide, spring, 8, .8)[::-1]
                        plate("iron_forged", line, .03, edge=0)
                        sweep("oak", [(px, z, .04) for px, z in [(-wide / 2, low)] + pointed(wide, spring, 8, .8) + [(wide / 2, low)]], rect(.09, .09))
                        box("stone_cut", (wide + .34, .14, .20), (0, low - .06, .04), edge=.012, rounds=1)
                        box("bronze", (.022, spring - low + .25, .02), (0, (spring + low + .25) / 2, .03), edge=0)
        with placed((x, y, 0)):
            hip_roof("tile", 1.9, 1.9, 11.68, 63, over=.20, rafters=False, most=2200)
        lathe("bronze", [(0, 0), (.09, .08), (.03, .18), (.06, .28), (0, .50)], (x, y, 13.55 + .0), sides=12)


def drive():
    for s in (-1, 1):
        x = s * 7.35
        with moving(f"drive_{'west' if s < 0 else 'east'}", (s * 7.6, 0, SHAFT), spin="x", ratio=-1.0):
            shaft(.40, ())
        with moving(f"bevel_low_{s + 1}", (s * 7.12, 0, SHAFT), spin="x", ratio=-1.0):
            gear("iron_cast", 20, .022, .07, turn=Y90, spokes=4)
        with moving(f"upright_{s + 1}", (s * 6.92, 0, 0), spin="z", ratio=-1.0):
            gear("iron_cast", 20, .022, .07, (0, 0, SHAFT - .22), spokes=4)
            rod("iron_forged", (0, 0, SHAFT - .3), (0, 0, HIGH + .1), .045, 8)
            gear("iron_cast", 20, .022, .07, (0, 0, HIGH - .22), spokes=4)
        with moving(f"line_{s + 1}", (s * 6.70, 0, HIGH), spin="y", ratio=-1.0 * s):
            rod("iron_forged", (0, -14.4, 0), (0, 14.4, 0), .045, 8)
            gear("iron_cast", 20, .022, .07, (0, .22, 0), X90, spokes=4)
            for y in (-12.0, -4.0, 4.0, 12.0):
                lathe("oak", [(.05, -.06), (.34, -.06), (.36, 0), (.34, .06), (.05, .06)], (0, y, 0), X90, sides=32)
        for y in FRAMES:
            box("iron_cast", (.34, .12, .10), (s * 6.78, y, HIGH - .10), edge=.010, rounds=1)
        for z in (2.6, 4.2):
            box("iron_cast", (.30, .14, .10), (s * 7.05, .0, z), edge=.010, rounds=1)
        box("stone_cut", (.60, .50, .50), (s * 6.95, 0, 1.25), edge=.020, rounds=1)


def gantry():
    Y = -3.6
    with moving("gantry", (0, Y, 5.25), gantry=(7.0, 0.0)):
        for q in (-.38, .38):
            beam("oak", (-6.75, q, .05), (6.75, q, .05), .16, .30, edge=.014)
            sweep("iron_forged", [(-6.3, q, -.10), (-3.0, q, -.52), (3.0, q, -.52), (6.3, q, -.10)], rect(.05, .06))
            for x in (-3.0, 0, 3.0):
                rod("iron_forged", (x, q, -.52), (x, q, -.08), .022, 8)
        for x in (-6.55, 6.55):
            box("oak", (.30, 1.10, .14), (x, 0, -.02), edge=.014, rounds=1)
            for q in (-.42, .42):
                lathe("iron_cast", [(0, -.05), (.15, -.05), (.15, .05), (0, .05)], (x, q, -.03), Y90, sides=24, edge=.006)
    with moving("trolley", (-1.0, Y, 5.45), gantry=(7.0, 3.2)):
        box("oak", (.90, 1.00, .14), (0, 0, .06), edge=.016, rounds=1)
        lathe("iron_cast", [(0, -.30), (.14, -.30), (.14, .30), (0, .30)], (0, 0, .28), Y90, sides=20)
        for x in (-.32, .32):
            for q in (-.38, .38):
                lathe("iron_cast", [(0, -.04), (.10, -.04), (.10, .04), (0, .04)], (x, q, -.05), Y90, sides=18)
        for x in (-.12, .12):
            rod("leather", (x, 0, .16), (x, 0, -1.7), .016, 8)
        lathe("iron_forged", [(0, -.10), (.11, -.06), (.11, .06), (0, .10)], (0, 0, -1.76), X90, sides=20)
        for a in (-1, 1):
            for b in (-1, 1):
                rod("iron_forged", (0, 0, -1.82), (a * .45, b * .36, -2.30), .012, 8)
        crate((0, 0, -2.95), (1.0, .80, .65), 0.0, seed=44)


def pipe_and_signals():
    for y0, y1, name in ((-17.0, -6.6, "in"), (6.6, 17.0, "out")):
        tube("copper", (-5.2, y0, 2.5), (-5.2, y1, 2.5), .14, .11, 24)
        y = y0 + .02
        while y < y1:
            lathe("iron_forged", [(.14, -.04), (.19, -.04), (.19, .04), (.14, .04)], (-5.2, min(y1 - .04, max(y0 + .04, y)), 2.5), X90, sides=24)
            y += 2.6
        for y in (y0 + 1.6, (y0 + y1) / 2, y1 - 1.0):
            beam("oak", (-5.2, y, 1.0), (-5.2, y, 2.36), .12, .12, edge=.008)
    post(-5.2, -6.3, 1.0, 3.6, .20, stone=.16)              # the filling arm
    sweep("copper", [(-5.2, -6.6, 2.5), (-5.2, -6.35, 2.7), (-5.2, -6.3, 3.3), (-4.0, -6.3, 3.6), (-2.4, -6.3, 3.6), (-2.0, -6.3, 3.4), (-1.9, -6.3, 3.0)], circle(.11, 16))
    rod("iron_forged", (-5.2, -6.3, 3.6), (-2.6, -6.3, 3.6), .018, 8)
    lathe("leather", [(.11, 0), (.14, -.10), (.11, -.45), (.14, -.55)], (-1.9, -6.3, 3.0), sides=20)
    # the signal mast
    x, y = 2.75, -14.2
    post(x, y, 1.0, 6.2, .22, stone=.22)
    beam("oak", (x, y, 5.9), (x - 1.35, y, 6.15), .08, .20, edge=.010)
    lathe("copper", [(0, 0), (.22, 0), (.22, .05), (0, .05)], (x - 1.45, y - .03, 6.16), towards((0, -1, 0)), sides=28)
    lantern((x, y - .2, 5.0), hang=.12, big=1.2)
    # the water clock on the western platform
    x, y = -2.9, 2.6
    box("stone_cut", (.70, .70, .30), (x, y, 1.15), edge=.020, rounds=1)
    lathe("copper", [(0, 0), (.30, 0), (.34, .45), (.30, .90), (.10, 1.0), (0, 1.0)], (x, y, 1.30), sides=28, edge=.008)
    plate("bronze", circle(.42, 40), .05, (x, y, 2.75), turned(0, 0, pi / 2) @ X90, edge=.008)
    beam("iron_forged", (x, y, 2.3), (x, y, 2.75), .05, .05, edge=.004)
    beam("iron_forged", (x + .03, y, 2.75), (x + .03, y + .22, 2.95), .02, .035, edge=.002)


def life():
    d = random.Random(8)
    for s in (-1, 1):
        for y in (-12.8, -8.4, -3.4, 5.6, 10.6):
            x = s * d.uniform(5.3, 6.1)
            for k in range(d.randint(3, 6)):
                px, py = x + d.uniform(-.55, .55), y + (k - 2) * .75
                kind = d.randrange(3)
                if kind == 0:
                    barrel((px, py, 1.0), .30, .82)
                elif kind == 1:
                    crate((px, py, 1.0), (.75, .60, .55), d.random(), seed=k)
                    if d.random() < .5:
                        crate((px, py, 1.56), (.55, .45, .40), d.random(), seed=k + 9)
                else:
                    sack((px, py, 1.0), .6, d.random() * 6, "linen", seed=k)
        for y in (-13.2, -3.6, 6.0):                        # benches and lamps
            planks(s * 2.9 - .20, s * 2.9 + .20, y - .9, y + .9, 1.48, .06, .14, "y")
            for q in (-.75, .75):
                beam("oak", (s * 2.9, y + q, 1.0), (s * 2.9, y + q, 1.43), .36, .08, edge=.008)
        for y in FRAMES[1::2]:
            lantern((s * 6.2, y, 3.6), hang=.35, big=1.3)
            beam("iron_forged", (s * COL, y, 3.95), (s * 6.15, y, 3.98), .05, .03, edge=.003)
    bucket(-3.2, 4.1, 1.0)


def make():
    track()
    platforms()
    frames()
    roof()
    towers()
    drive()
    gantry()
    pipe_and_signals()
    life()
