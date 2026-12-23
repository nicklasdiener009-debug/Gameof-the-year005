"""The Fractionating Tower, 8 x 8 m, 18 high, stage 3. A concept: outline, the movement and the choosing.

A column of three swelling copper drums, each slimmer than the one below, stands on a round fire of cut stone. Each drum
gives one product along a bough of its own, out and up to a ball of glass in a bronze cup: the heavy one low to the east,
the middle one to the west, the light one high to the south east. From outside it is a candlestick with three unequal lamps.
Down from each ball a pipe leads to its way out; the raw liquid comes in from the north.

Choosing: the dial before the south side has three hands' places. A rod goes up from it to the valve of each bough. In the
states `first`, `second`, `third` the hand points to one, that valve's wheel stands high on its spindle and an amber
lantern burns over that ball.

Drive: the shaft runs north of the column. A crank disc on it drives a pump through a slotted crosshead, and a pair of
wheels turns an upright spindle to the crown: a 24 tooth pinion on a 48 tooth wheel with three flying balls, which keeps
the boil even.
"""
from blast_works.thrift import diet
from parts.machine import *

SAME = {"oak_dark": "oak", "steel": "iron_forged", "heart": "fire"}      # near twins drawn as one surface

STATES = ("first", "second", "third")
BACK = 2.2          # y of the main shaft and of the upright spindle
THROW = .22
DRUMS = ((2.55, 6.75, 1.62), (6.95, 10.55, 1.30), (10.75, 14.0, 1.0))       # foot, head, widest radius
BALLS = ((2.95, 0.0, 6.8, 1.02), (-3.0, 0.0, 10.6, .88), (2.35, -1.75, 13.8, .76))
MOD = 2 * BACK / 72


def ring(surface, z, r, thick=.06, place=(0, 0, 0), sides=40):
    lathe(surface, [(r - thick, z - thick), (r, z - thick * .5), (r, z + thick * .5), (r - thick, z + thick)], place, sides=sides)


def furnace():
    lathe("stone_cut", [(0, 0), (2.02, 0), (2.02, .16), (1.86, .24), (0, .24)], sides=16)
    mouths = [-2.45, -.69]
    round_wall("stone_cut", lambda t: (1.72 - .1 * t, .24 + 1.86 * t), 6, 22, deep=.3,
               leave=lambda a, z: z < 1.75 and any(abs(math.remainder(a - m, 2 * pi)) < .27 for m in mouths))
    for m in mouths:
        with placed((1.66 * math.cos(m), 1.66 * math.sin(m), .24), turned(0, 0, m + pi / 2)):
            pointed_frame("iron_forged", .78, 1.0, .09, .09, turn=X90)
            for x in (-.24, -.08, .08, .24):
                rod("iron_forged", (x, .03, 0), (x, .03, 1.2), .018, 8)
    lathe("fire", [(0, .24), (1.05, .24), (.8, .55), (0, .9)], sides=24)
    mark("fire_1", (0, -1.2, .8))
    lathe("stone_cut", [(1.3, 2.1), (1.86, 2.1), (1.86, 2.22), (1.74, 2.34), (1.74, 2.46), (1.3, 2.55)], sides=16)
    mark("smoke_1", (-.9, .9, 2.9))


def column():
    for i, (low, high, r) in enumerate(DRUMS):
        h = high - low
        profile = [(r * k, low + h * t) for t, k in ((0, .62), (.06, .80), (.18, .95), (.34, 1.0), (.55, .95), (.75, .80), (.90, .66), (1.0, .55))]
        lathe("copper", [(0, low)] + profile + [(0, high)], sides=36)
        for t, k in ((.06, .80), (.34, 1.0), (.75, .80)):
            ring("bronze", low + h * t, r * k + .045, .07)
        for a in range(12):                                    # ribs
            c, s = math.cos(pi * a / 6 + .13), math.sin(pi * a / 6 + .13)
            sweep("bronze", [(c * (x + .012), s * (x + .012), z) for x, z in profile], .022, round_=1)
        lathe("bronze", [(r * .52, high - .05), (r * .72, high), (r * .72, high + .12), (r * .5, high + .2)], sides=32)
        for a in (-pi / 2 - .75, -pi / 2 + .75):               # sight glasses
            where = (r * .99 * math.cos(a), r * .99 * math.sin(a), low + h * .34 + .42)
            turn = towards((math.cos(a), math.sin(a), .12))
            lathe("bronze", [(.15, -.08), (.21, -.02), (.21, .05), (.17, .08), (.15, .05)], where, turn, 24)
            lathe("glass", [(0, .03), (.15, .03)], where, turn, 24)
    # the cooling head and its spire
    lathe("copper", [(0, 14.1), (.52, 14.1), (.62, 14.5), (.42, 14.95), (0, 15.0)], sides=32)
    rod("iron_forged", (0, 0, 14.9), (0, 0, 17.3), .07, 12)
    lathe("copper", [(0, 16.2), (.34, 16.35), (.42, 16.6), (.20, 17.0), (.05, 17.35), (0, 17.9)], sides=24)


def bough(i):
    x, y, z, r = BALLS[i]
    low, high, wide = DRUMS[i]
    way = V((x, y, 0)).normalized()
    reach = V((x, y, 0)).length
    start = low + (high - low) * .66
    under = z - r - .30
    at_ = lambda d, h: way * d + V((0, 0, h))
    pipe = .14 - .02 * i
    line = [at_(wide * .6, start), at_(wide + .45, start + .03), at_(reach - .75, start + .12)]
    line += [at_(reach - .75 * (1 - math.sin(t)), start + .12 + (under - start - .12) * (1 - math.cos(t))) for t in (pi * q / 12 for q in range(1, 7))]
    sweep("copper", line, pipe, round_=2)
    for d in (wide * .86, wide + .16):
        tube("bronze", at_(d, start + .005), at_(d + .09, start + .007), pipe + .06, pipe - .01, 24)
    # a bronze strut under the bough, a pointed bracket
    sweep("iron_forged", [at_(wide * .7, start - 1.25), at_(wide + .35, start - .95), at_(reach - 1.0, start - .25), at_(reach - .75, start)], .05, round_=1)
    # cup and ball of leaded glass
    place = (x, y, z)
    lathe("bronze", [(0, -r - .32), (.2, -r - .3), (.14, -r - .12), (r * .55, -r * .86), (r * .80, -r * .62), (r * .74, -r * .58), (r * .45, -r * .84), (0, -r * .97)], place, sides=32)
    lathe("glass", [(r * math.sin(a), -r * math.cos(a)) for a in (pi * q / 16 for q in range(17))], place, sides=32)
    for a in range(8):
        c, s = math.cos(pi * a / 4), math.sin(pi * a / 4)
        sweep("bronze", [V(place) + V((c * math.sin(t), s * math.sin(t), -math.cos(t))) * (r + .012) for t in (pi * q / 16 for q in range(3, 16))], .02, round_=1)
    ring("bronze", 0, r + .04, .05, place, 32)
    lathe("bronze", [(.19, r - .03), (.15, r + .06), (.05, r + .12), (0, r + .2)], place, sides=16)
    # pips: one, two, three, as on the dial
    for k in range(i + 1):
        lathe("iron_forged", [(0, 0), (.07, 0), (.04, .05), (0, .06)], (x + .16 * (k - i / 2), y - r - .02, z), X90, 12)
    # down to the way out
    end = V((4 if x > 0 else -4, y, 2.5))
    rod("copper", (x, y, under + .05), (x, y, 2.5), .10, 16)
    rod("copper", (x, y, 2.5), end, .10, 16)
    lathe("bronze", [(0, -.16), (.16, -.1), (.18, 0), (.16, .1), (0, .16)], (x, y, 2.5), sides=24)
    out = V((1 if x > 0 else -1, 0, 0))
    tube("bronze", end - out * .08, end, .19, .09, 24)
    stack("stone_cut", [(0, 0), (0, .2), (.05, .3), (.1, .36)], .55, .55, (x, y, 0))
    rod("iron_forged", (x, y, .3), (x, y, 2.45), .075, 8)
    for h in [k for k in (5.0, 8.6, 11.8) if k < under - .5]:
        rod("iron_forged", (x, y, h), way * .7 + V((0, 0, h + .2)), .025, 8)
        ring("iron_forged", h, .15, .04, (x, y, 0), 16)
    mark(f"way_out_{i + 1}_1", end)
    valve(i, at_(wide + .22, start + .02), pipe)


def valve(i, place, pipe):
    name = STATES[i]
    others = " ".join(s for s in STATES if s != name)
    lathe("bronze", [(0, -.24), (pipe + .08, -.18), (pipe + .1, 0), (pipe + .06, .16), (.08, .26), (.07, .42), (0, .42)], place, sides=24)
    for node, state, lift in ((f"valve_open_{i + 1}", name, .72), (f"valve_shut_{i + 1}", others, .48)):
        with moving(node, state=state):
            top = place + V((0, 0, lift))
            rod("iron_forged", place + V((0, 0, .4)), top, .028, 10)
            sweep("bronze", [top + V((.27 * math.cos(a), .27 * math.sin(a), 0)) for a in (pi * q / 12 for q in range(24))], .03, closed=True, round_=1)
            for a in range(3):
                rod("bronze", top, top + V((.27 * math.cos(a * 2.1), .27 * math.sin(a * 2.1), 0)), .018, 8)
    # the lantern of the chosen one
    x, y, z, r = BALLS[i]
    foot = V((x, y, z + r + .18))
    with moving(f"lantern_{i + 1}", state=name):
        lathe("heart", [(0, .06), (.09, .12), (.11, .24), (.06, .36), (0, .4)], foot, sides=16)
        for a in range(6):
            c, s = math.cos(pi * a / 3), math.sin(pi * a / 3)
            sweep("iron_forged", [foot + V((c * q, s * q, h)) for q, h in ((.04, 0), (.16, .14), (.15, .3), (.03, .48))], .012, round_=1)
        lathe("iron_forged", [(0, .45), (.09, .46), (.02, .58), (0, .68)], foot, sides=12)


def chooser():
    y = -3.05
    stack("stone_cut", [(0, 0), (0, .18), (.1, .28), (.14, .95), (.06, 1.05)], 1.5, .55, (0, y, 0))
    pointed_frame("bronze", 2.0, .45, .1, .16, (0, y, 1.05), X90, sharp=.7)
    inner = [(-1.0, 0)] + pointed(2.0, .45, 14, .7) + [(1.0, 0)]
    plate("oak", inner, .07, (0, y + .05, 1.05), X90)
    pivot = V((0, y - .04, 1.35))
    for i, a in enumerate((-.85, 0, .85)):
        end = pivot + V((math.sin(a), 0, math.cos(a))) * .98
        lathe("bronze", [(0, -.01), (.2, -.01), (.2, .03), (.16, .05), (.14, .02)], end, X90, 24)
        lathe("glass", [(0, .03), (.14, .03)], end, X90, 24)
        for k in range(i + 1):
            a_, b_ = .075 * (k - i / 2), 0
            lathe("iron_forged", [(0, 0), (.028, 0), (.018, .03), (0, .04)], end + V((a_, -.04, b_)), X90, 8)
        with moving(f"hand_{i + 1}", pivot, turned(0, a, 0), state=STATES[i]):
            plate("iron_forged", [(-.05, -.22), (.05, -.22), (.028, .46), (.08, .55), (0, .75), (-.08, .55), (-.028, .46)], .03, (0, -.02, 0), X90)
    lathe("bronze", [(0, 0), (.11, 0), (.09, .08), (0, .11)], pivot + V((0, -.02, 0)), X90, 24)
    # one rod from the dial to each valve
    for i in range(3):
        x, yb, _, _ = BALLS[i]
        low, high, wide = DRUMS[i]
        way = V((x, yb, 0)).normalized()
        start = low + (high - low) * .66
        valve_at = way * (wide + .22) + V((0, 0, start + .02))
        a = .35 * (i - 1)
        foot = V((a, y + .12, 2.3 - .25 * abs(i - 1)))
        knee = V((a, -1.95 - .05 * i, 2.9))
        sweep("iron_forged", [foot, knee, V((a * 1.6, -(wide + .45), start - .25)), valve_at + V((0, 0, -.2))], .024, round_=1)


def pump():
    with placed((-2.5, BACK, 0)):
        # a round eccentric on the shaft in a level yoke, which the guides let only rise and fall
        for y in (-.62, .62):
            rod("iron_forged", (0, y, .1), (0, y, 3.0), .035, 10)
        box("oak", (.16, 1.48, .14), (0, 0, 3.05))
        with moving("pump_head", (0, 0, SHAFT + THROW), slide="z", amount=THROW, ratio=1.0, phase=.25):
            for h in (-.33, .33):
                box("iron_forged", (.07, 1.15, .07), (0, 0, h))
            for y in (-.62, .62):
                tube("bronze", (0, y, -.39), (0, y, .39), .065, .039, 16)
            rod("iron_forged", (0, 0, .33), (0, 0, 1.05), .035, 10)
        lathe("bronze", [(.05, 2.25), (.2, 2.25), (.22, 2.35), (.16, 2.45), (.16, 2.9), (.2, 3.0), (.05, 3.0)], (0, 0, 0), sides=24)
    rod("copper", (-2.34, BACK, 2.5), (-1.2, BACK, 2.5), .09, 12)
    rod("copper", (-1.2, 4, 2.5), (-1.2, 1.2, 2.5), .10, 16)
    tube("bronze", (-1.2, 3.92, 2.5), (-1.2, 4, 2.5), .19, .09, 24)
    lathe("bronze", [(0, -.14), (.16, 0), (0, .14)], (-1.2, BACK, 2.5), sides=16)
    mark("way_in_1_1", (-1.2, 4, 2.5))


def drive():
    with placed((0, BACK, 0)):
        with moving("main_shaft", (0, 0, SHAFT), spin="x", ratio=-1.0):
            shaft(4.0, (-3.6, -1.6, 1.6, 3.6), close=(-1.6,))
            gear("bronze", 24, .025, .08, (-.30, 0, 0), Y90, bore=.045)
            lathe("iron_forged", [(0, -.05), (.29, -.05), (.29, .05), (0, .05)], (-2.5, 0, THROW), Y90, 32)
        for x in (-3.6, -1.6, 1.6, 3.6):
            stand(x, 0, braced=False)
    with moving("spindle", (0, BACK, 0), spin="z", ratio=1.0):
        rod("iron_forged", (0, 0, 1.74), (0, 0, 15.5), .06, 8)
        gear("bronze", 24, .025, .08, (0, 0, 1.80), bore=.05, phase=pi / 24)
        gear("bronze", 24, MOD, .14, (0, 0, 15.2), spokes=6, bore=.06)
    for h in (5.5, 9.3, 12.9):
        rod("iron_forged", (0, .5, h), (0, BACK - .09, h), .04, 8)
        tube("bronze", (0, BACK, h - .1), (0, BACK, h + .1), .12, .065, 16)
    with moving("crown", (0, 0, 15.2), spin="z", ratio=-.5):
        gear("bronze", 48, MOD, .12, spokes=8, bore=.09)
        for a in range(3):
            c, s = math.cos(a * 2 * pi / 3), math.sin(a * 2 * pi / 3)
            sweep("iron_forged", [(c * .09, s * .09, .9), (c * .55, s * .55, .72), (c * 1.05, s * 1.05, .38)], .03, round_=1)
            rod("iron_forged", (c * .09, s * .09, .12), (c * .6, s * .6, .65), .018, 8)
            lathe("bronze", [(0, -.19), (.13, -.13), (.19, 0), (.13, .13), (0, .19)], (c * 1.1, s * 1.1, .32), sides=20)
        lathe("bronze", [(.085, .06), (.16, .1), (.14, 1.0), (.085, 1.02)], sides=20)


def make():
    furnace()
    column()
    for i in range(3):
        bough(i)
    chooser()
    pump()
    drive()
    first = dict(states=" ".join(STATES))
    with moving("states_mark", (0, 0, .1), **first):       # nothing to see: it only tells the states, inside the stone
        ring("bronze", 0, .1, .02)
    diet(SAME, small=.2, thin=.004, grid=.35)
