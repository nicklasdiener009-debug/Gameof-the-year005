"""What the pasture's shaft moves: the washing and carding wheel, the doffer above it, the line of hooks, the belt out.

The way of the force: the drive shaft crosses the yard and the hall from west to east. A pinion on it turns the wheel's bronze
teeth, an eighth of a round for each of its own; the same teeth turn the doffer. A flat leather belt runs from a pulley beside
them up to a short shaft under the roof, and that turns the chain wheel of the hooks by a pair of bevels.
The way of the goods: they soak in the trough, the boards of the wheel lift them up its northern side and comb them, the
doffer takes them off over its top, a hook picks them up, carries them north under the roof and lets them fall through a
hopper onto the belt.
"""
from parts.machine import *
from pasture.shape import *

STANDS = (-7.765, -5.05, -2.72, -1.28, 1.28, 2.72, 5.05, 7.765)
POSTS = (-.805, .690)           # the two frames that carry wheel and doffer


def make():
    with moving("main_shaft", (0, 0, SHAFT), spin="x", ratio=-1.0):
        shaft(8, STANDS, close=())
        with placed((GEAR_X, 0, 0), Y90):
            toothed("iron_forged", PINION, .062, bore=.040, phase=DOWN_TO_WHEEL + pi / 2 + pi + pi / PINION)
            lathe("iron_forged", [(.040, -.075), (.075, -.075), (.078, -.070), (.078, .070), (.075, .075), (.040, .075)], sides=24)
            wedge((0, .052, .06), (0, 0, 1), (0, 1, 0), .060, .020, .012)
        pulley(STRAP_X, PULLEYS[0])
    for x in STANDS:
        if abs(x) < 2:
            with placed((0, 0, 0)):
                stand(x, 0, braced=False, sign=False)
        else:
            stand(x, 0, braced=True, sign=x == STANDS[0])
    trough()
    frames()
    wheel()
    doffer()
    leather_belt()
    line()
    hopper()
    belt_out("belt_out_1", 0, 8, 1.25)
    eight()


DOWN_TO_WHEEL = math.atan2(SHAFT - WHEEL_Z, -WHEEL_Y)       # from the wheel to the shaft; 0 is north, a quarter is up


def toothed(surface, teeth, thick, hole=None, bore=.03, phase=0, z=0):
    """A ring of teeth round z, solid down to a bore or open inside `hole`."""
    r, m = teeth * MODULE / 2, MODULE
    flank = ((-.62, r - 1.2 * m), (-.50, r - .3 * m), (-.36, r + .45 * m), (-.22, r + .9 * m), (.22, r + .9 * m), (.36, r + .45 * m), (.50, r - .3 * m), (.62, r - 1.2 * m))
    line_ = [(q * math.cos(a), q * math.sin(a)) for i in range(teeth) for f, q in flank for a in (2 * pi * i / teeth + phase + pi / teeth * f,)]
    return coarse(plate(surface, line_, thick, (0, 0, z), holes=[circle(hole or bore, 96 if hole else 24)], edge=.002, rounds=1))


def pulley(x, r, spokes=5):
    """A light oak pulley with a crowned face and curved iron spokes."""
    with placed((x, 0, 0), Y90):
        lathe("oak", [(r - .026, -.042), (r - .003, -.042), (r, 0), (r - .003, .042), (r - .026, .042), (r - .026, -.042)], sides=40)
        lathe("iron_forged", [(.030, -.045), (.058, -.045), (.062, -.040), (.062, .040), (.058, .045), (.030, .045)], sides=20)
        if r > .15:
            curved_spokes(spokes, .055, r - .020, .014, bend=.5, slim=.020, wide=(.036, .050))
        else:
            plate("iron_forged", circle(r - .022, 28), .014, holes=[circle(.05, 20)], edge=0)
        for a in (.5, .5 + pi):
            wedge((.046 * math.cos(a), .046 * math.sin(a), 0), (0, 0, 1), (math.cos(a), math.sin(a), 0), .110, .016, .010)


# ------------------------------------------------------------------------------------------------ trough and frames

def trough():
    """A trough of dressed stone on two sills, held by iron cramps, with water, an overflow and a plug."""
    w, e, s, n, top = TROUGH
    thick, low = .11, .20
    for y in (s + .40, n - .40):
        box("stone_cut", (e - w + .10, .30, low - FLOOR), ((w + e) / 2, y, (low + FLOOR) / 2), edge=.010, rounds=1, grain=0)
    # the floor, with a sunk channel in which the ring of teeth runs
    a, b = GEAR_X - .07, GEAR_X + .07
    for x0, x1 in ((w, a), (b, e)):
        box("stone_cut", (x1 - x0, n - s, .10), ((x0 + x1) / 2, (s + n) / 2, low + .05), edge=.008, rounds=1)
    box("stone_cut", (b - a, n - s, .03), (GEAR_X, (s + n) / 2, FLOOR + .015), edge=0)
    third = (n - s) / 3
    for x in (w + thick / 2, e - thick / 2):
        for i in range(3):
            box("stone_cut", (thick, third - .004, top - low - .10), (x, s + third * (i + .5), (top + low + .10) / 2), edge=.010, rounds=1)
        for i in (1, 2):
            cramp(x, s + third * i, top - .001, turned(0, 0, pi / 2), .8)
    for y in (s + .07, n - .07):
        box("stone_cut", (e - w - 2 * thick - .004, .14, top - low - .10), ((w + e) / 2, y, (top + low + .10) / 2), edge=.010, rounds=1, grain=0)
        # the stone inside slopes, so that nothing is left lying in the corner
        t = 1 if y < 1 else -1
        plate("stone_cut", [(0, 0), (.34, 0), (0, .30)][::1], e - w - 2 * thick - .01, ((w + e) / 2, y + t * .07, low + .10), SIDE if t > 0 else turned(0, 0, pi) @ SIDE, edge=0)
    box("liquid", (e - w - 2 * thick + .004, n - s - .27, .30), ((w + e) / 2, (s + n) / 2, WATER - .15), edge=0)
    # overflow into a drain of stone, which ends in the yard
    y = n - .55
    lathe("iron_forged", [(.026, 0), (.044, 0), (.044, .012), (.030, .018), (.030, .16), (.022, .16), (.022, 0)], (w, y, WATER), towards((-1, 0, -.15)), sides=16)
    for i in range(3):
        a = w - .06 - .46 * (i + 1)
        for q in (-1, 1):
            box("stone_cut", (.455, .07, .05), (a + .23, y + q * .085, FLOOR + .022), edge=.006, rounds=1, grain=0)
    box("liquid", (1.36, .10, .008), (w - .75, y, FLOOR + .008), edge=0)


def frames():
    """On each side of the trough two posts and a pointed arch between them; the high one carries the doffer, a stay ties it
    to the frame of the hall."""
    wide, deep = .085, .125
    for x in POSTS:
        for y, z in ((WHEEL_Y, WHEEL_Z), (DOFF_Y, DOFF_Z)):
            box("stone_cut", (.17, .22, .13), (x, y, FLOOR + .065), edge=.008, rounds=1)
            timber("oak", (x, y, FLOOR + .13), (x, y, z - .052), wide, deep, .012, .12)
            shoe(x, y, wide, deep, FLOOR + .131, .10)
            block(x, y, z, wide, deep)
        y0, y1 = WHEEL_Y + deep / 2, DOFF_Y - deep / 2
        timber("oak", (x, y0, 1.20), (x, y1, 1.20), .070, .095, .010, .08)
        span = y1 - y0
        with placed((x, (y0 + y1) / 2, 0), SIDE):
            pointed_frame_flat("oak", span, .66, .74, .060, .055, 0, .60)
        for y in (y0 + .01, y1 - .01):
            for s in (-1, 1):
                peg((x + s * wide / 2, y - .045 if y < 2 else y + .045, 1.20), (s, 0, 0), .010)
        # a strut in the south against the pull of the teeth
        brace((x, WHEEL_Y + deep / 2, 2.0), (0, 1), .1, .1, .05, .05) if False else None
        # stay to the hall's frame
        side = -1 if x < 0 else 1
        end = V((side * 1.30, FRAMES[1] - .055, 2.36))
        a = V((x + side * wide / 2, DOFF_Y, 2.30))
        sweep("iron_forged", bent([a, a + V((side * .10, 0, 0)), end + V((0, -.12, 0)), end], .06, 5), rect(.030, .009), edge=0)
        bolt(a + V((side * .006, 0, 0)), towards((side, 0, 0)), .020)
        sweep("iron_forged", [end + V((0, .0, 0)), end + V((0, .0, -.07))], rect(.034, .009), edge=0)


def block(x, y, z, wide, deep):
    """An open bearing: a cast lower half on the post, bronze shells, a forged strap with two nuts, a cup for tallow."""
    with placed((x, y, z), YZ):
        arc = lambda r, a0, a1, n=12: [(r * math.cos(a0 + (a1 - a0) * i / n), r * math.sin(a0 + (a1 - a0) * i / n)) for i in range(n + 1)]
        plate("iron_forged", [(-.092, -.052), (.092, -.052), (.092, -.030), (.058, -.004)] + arc(.046, 0, -pi) + [(-.058, -.004), (-.092, -.030)], wide - .010, edge=.003, rounds=1)
        plate("iron_forged", [(.092, -.028), (.092, -.018), (.062, .004)] + arc(.056, .1, pi - .1) + [(-.062, .004), (-.092, -.018), (-.092, -.028), (-.054, -.002)] + arc(.047, pi - .02, .02) + [(.054, -.002)], .048, edge=.002, rounds=1)
    lathe("bronze", [(.0325, -.052), (.054, -.052), (.054, -.044), (.045, -.044), (.045, .044), (.054, .044), (.054, .052), (.0325, .052), (.0325, -.052)], (x, y, z), Y90, sides=28)
    for s in (-1, 1):
        nut((x, y + s * .078, z - .020), None, .020)
    oil_cup((x, y, z + .055), .8)


# ------------------------------------------------------------------------------------------------ the wheel

def ring(surface, r0, r1, x, thick, segments=8, start=0.0):
    """A rim of curved timbers, their joints covered by iron plates."""
    for i in range(segments):
        a, b = start + 2 * pi * i / segments + .0015, start + 2 * pi * (i + 1) / segments - .0015
        line_ = [(r1 * math.cos(a + (b - a) * q / 6), r1 * math.sin(a + (b - a) * q / 6)) for q in range(7)] + [(r0 * math.cos(b + (a - b) * q / 6), r0 * math.sin(b + (a - b) * q / 6)) for q in range(7)]
        plate(surface, line_, thick, (0, 0, x), edge=.004, rounds=1)


def pins(surface, places, long, wide=.0022):
    """Rows of bent wire teeth."""
    tip_ = [(-wide, -wide, 0), (wide, -wide, 0), (0, wide, 0), (0, long * .30, long)]
    return coarse(many(lambda: finish(raw(tip_, [(0, 1, 3), (1, 2, 3), (2, 0, 3)]), surface, None, 0), places))


def wheel():
    """Two rims on eight spokes each, eight combs and eight scoops between them, the ring of teeth on the west side."""
    with moving("wheel", (0, WHEEL_Y, WHEEL_Z), spin="x", ratio=PINION / TEETH):
        with placed(turn=Y90):
            lathe("iron_forged", [(0, POSTS[0] - .062), (.029, POSTS[0] - .062), (.032, POSTS[0] - .058), (.032, POSTS[0] + .062), (.046, POSTS[0] + .064), (.046, POSTS[1] - .064), (.032, POSTS[1] - .062), (.032, POSTS[1] + .050), (0, POSTS[1] + .054)], sides=28)
            for x in (-.40, .40):
                ring("oak", RIM - .105, RIM - .006, x, .062, start=pi / 8)
                for s in (-1, 1):
                    tube("iron_forged", (0, 0, x + s * .0345 - .0035), (0, 0, x + s * .0345 + .0035), RIM - .010, RIM - .034, 64, edge=0)
                coarse(tube("iron_forged", (0, 0, x - .033), (0, 0, x + .033), RIM, RIM - .007, 64, edge=0))
                # the hub: an oak block between two iron plates
                lathe("oak", [(.044, x - .050), (.150, x - .050), (.158, x - .042), (.158, x + .042), (.150, x + .050), (.044, x + .050)], sides=24)
                for s in (-1, 1):
                    tube("iron_forged", (0, 0, x + s * .050), (0, 0, x + s * .058), .125, .046, 24, edge=0)
                for i in range(8):
                    a = pi / 4 * i
                    d = V((math.cos(a), math.sin(a), 0))
                    timber("oak", d * .150 + V((0, 0, x)), d * (RIM - .100) + V((0, 0, x)), .048, .060, .010, .08)
                    bolt(d * .100 + V((0, 0, x + math.copysign(.058, x))), towards((0, 0, x)), .018)
                    for s in (-1, 1):                               # straps from the spoke to the rim
                        plate("iron_forged", [(-.150, -.016), (.0, -.020), (.02, -.050), (.075, -.050), (.075, .050), (.02, .050), (0, .020), (-.150, .016)], .005, d * (RIM - .092) + V((0, 0, x + s * .0336)), turned(0, 0, a), edge=0)
                        for r, q in ((-.12, 0), (.045, -.030), (.045, .030)):
                            p = turned(0, 0, a) @ V((RIM - .092 + r, q, x + s * .036))
                            rivet(p, towards((0, 0, s)), .008)
            for i in range(16):
                with placed(turn=turned(0, 0, 2 * pi * (i + .5) / 16)):
                    comb() if i % 2 else scoop()
            # the teeth, bolted to the rim over eight distance pieces
            toothed("bronze", TEETH, .046, hole=1.085, phase=DOWN_TO_WHEEL + pi / 2, z=GEAR_X)
            for i in range(8):
                a = pi / 4 * i
                with placed(turn=turned(0, 0, a)):
                    plate("iron_forged", [(RIM - .080, -.050), (1.110, -.075), (1.135, -.075), (1.135, .075), (1.110, .075), (RIM - .080, .050)], .012, (0, 0, GEAR_X + .029), edge=.002, rounds=1)
                    for q in (-.032, .032):
                        rod("iron_forged", (RIM - .055, q, -.440), (RIM - .055, q, GEAR_X + .030), .011, 10, 0)
                        nut((RIM - .055, q, GEAR_X + .023), DOWN_, .020)
                    for q in (-.055, .055):
                        bolt((1.121, q, GEAR_X - .023), DOWN_, .016)


DOWN_ = towards((0, 0, -1))


def comb():
    """A board that lies on both rims, leather on it, in the leather five rows of bronze wire."""
    box("oak", (.030, .150, .900), (RIM + .015, 0, 0), edge=.004, rounds=1, grain=2)
    box("leather", (.006, .118, .860), (RIM + .033, 0, 0), edge=.001, rounds=1, grain=2)
    turn = towards((1, 0, 0))
    pins("bronze", [at((RIM + .036, y, z), turn) for r, y in enumerate((-.044, -.022, 0, .022, .044)) for z in ((-.41 + .0304 * (i + .5 * (r % 2))) for i in range(28))], .024)
    for z in (-.40, .40):
        for y in (-.066, .066):
            bolt((RIM + .030, y, z), towards((1, 0, 0)), .014)


def scoop():
    """A slanting board with holes, which lifts what it washes out of the water and lets the water run off."""
    with placed((RIM - .030, 0, 0), turned(0, 0, .95)):
        plate("oak", [(-.45, -.085), (.45, -.085), (.45, .085), (-.45, .085)], .022, turn=turned(0, pi / 2, 0) @ turned(0, 0, pi / 2),
              holes=[circle(.016, 10, (-.35 + .10 * i, .036 * (-1) ** i)) for i in range(8)], edge=.003, rounds=1)
    for z in (-.366, .366):
        box("iron_forged", (.060, .070, .006), (RIM - .035, .0, z * .995), turned(0, 0, .5), edge=0)


def doffer():
    """A drum of ten staves set with wire, twice as fast at its skin as it needs to be to strip the wheel."""
    phase = DOWN_TO_WHEEL + pi / 2
    step = 2 * pi / TEETH
    off = (phase - (LEAN + pi / 2)) % step                          # how far the next tooth of the wheel stands from the line
    with moving("doffer", (0, DOFF_Y, DOFF_Z), spin="x", ratio=-PINION / SMALL):
        with placed(turn=Y90):
            lathe("iron_forged", [(0, POSTS[0] - .062), (.029, POSTS[0] - .062), (.032, POSTS[0] - .058), (.032, POSTS[1] + .050), (0, POSTS[1] + .054)], sides=24)
            toothed("iron_forged", SMALL, .056, hole=.215, phase=LEAN + pi + pi / 2 - off * TEETH / SMALL + pi / SMALL, z=GEAR_X)
            curved_spokes(5, .050, .222, .016, z=GEAR_X, bend=.6, slim=.022, wide=(.040, .060))
            lathe("iron_forged", [(.030, GEAR_X - .045), (.060, GEAR_X - .045), (.064, GEAR_X - .040), (.064, GEAR_X + .040), (.060, GEAR_X + .045), (.030, GEAR_X + .045)], sides=20)
            for x in (-.40, .40):
                curved_spokes(5, .050, .270, .018, z=x, bend=.6, slim=.026, wide=(.044, .070))
                lathe("iron_forged", [(.030, x - .034), (.056, x - .034), (.060, x - .028), (.060, x + .028), (.056, x + .034), (.030, x + .034)], sides=20)
                tube("iron_forged", (0, 0, x - .016), (0, 0, x + .016), .284, .262, 40, edge=0)
            for i in range(10):
                with placed(turn=turned(0, 0, 2 * pi * i / 10)):
                    b = math.tan(pi / 10) * .284
                    plate("oak", [(.284, -b + .004), (.312, -b * 1.08 + .003), (.316, 0), (.312, b * 1.08 - .003), (.284, b - .004)], .88, edge=.003, rounds=1)
                    turn = towards((1, 0, 0))
                    pins("bronze", [at((.312, y, z), turn) for r, y in enumerate((-.055, -.018, .018, .055)) for z in ((-.40 + .042 * (k + .5 * (r % 2))) for k in range(20))], .020)
                    for z in (-.40, .40):
                        bolt((.314, 0, z), turn, .012)


# ------------------------------------------------------------------------------------------------ belt, short shaft, hooks

def leather_belt():
    """Flat, sewn, a little slack in its upper run. It looks the same everywhere, so it need not move."""
    a, b = V((0, SHAFT)), V((SOUTH, LAY))
    r, q = PULLEYS
    d = b - a
    lean, open_ = math.atan2(d.y, d.x), math.acos((r - q) / d.length)
    path = []
    for c, big, start, end in ((b, q, lean + open_, lean - open_), (a, r, lean - open_, lean + open_ - 2 * pi)):
        n = 16 if c is b else 14
        path += [c + V((math.cos(start + (end - start) * i / n), math.sin(start + (end - start) * i / n))) * (big + .0035) for i in range(n + 1)]
    out = path[:17]
    line_ = lambda p, w, sag: [p.lerp(w, i / 8) - V((0, sag * 4 * (i / 8) * (1 - i / 8))) for i in range(1, 8)]
    whole = out + line_(out[-1], path[17], .012) + path[17:] + line_(path[-1], out[0], .045)
    coarse(sweep("leather", [(STRAP_X, p.x, p.y) for p in whole], rect(.066, .006), closed=True))


def line():
    """The short shaft with its bevel, the chain wheels, the beam they hang from, the rail, the chain with its hooks."""
    # beam along the hall, held to the collars above it
    z = 3.36
    timber("oak", (0, FRAMES[1] - .12, z), (0, FRAMES[3] + .06, z), .11, .14, .012, .20)
    for y in (FRAMES[1], FRAMES[2], FRAMES[3] - .10):
        for s in (-1, 1):
            sweep("iron_forged", [(s * .058, y + .085, z - .07), (s * .058, y + .085, z + .36)], rect(.036, .006), edge=0)
            bolt((s * .061, y + .085, z), towards((s, 0, 0)), .018)
            bolt((s * .061, y + .085, z + .30), towards((s, 0, 0)), .018)
        box("iron_forged", (.122, .036, .007), (0, y + .085, z - .0735), edge=0)
        box("oak", (.108, .08, .30), (0, y + .085, z + .22), edge=.004, rounds=1)
    for name, y in (("south", SOUTH), ("north", NORTH)):
        # hanger with a long bronze bush, two stays
        lathe("iron_forged", [(.030, -.190), (.044, -.190), (.047, -.184), (.047, -.030), (.075, -.012), (.095, -.010), (.095, 0), (.030, 0)], (0, y, z - .07), sides=24)
        lathe("bronze", [(.0205, -.200), (.040, -.200), (.040, -.190), (.030, -.186), (.030, -.02), (.0205, -.02)], (0, y, z - .07), sides=20)
        for a in range(4):
            bolt((.074 * math.cos(pi / 2 * a + pi / 4), .074 * math.sin(pi / 2 * a + pi / 4), z - .080) if False else (.044 * (1 if a % 2 else -1), y + (.074 if a < 2 else -.074), z - .080), DOWN_, .014)
        with moving(f"{name}_chain_wheel", (0, y, CHAIN), spin="z", ratio=-1 / 8):
            lathe("iron_forged", [(0, -.050), (.018, -.050), (.020, -.046), (.020, z - .12 - CHAIN), (0, z - .12 - CHAIN)], sides=20)
            chain_wheel()
            if name == "south":
                bevel("bronze", 48, 12, .016, (0, 0, LAY - CHAIN), (0, 0, -1), (1, 0, 0), bore=.019, share=.16, hub=.05)
    with moving("short_shaft", (0, SOUTH, LAY), spin="x", ratio=-.5):
        with placed(turn=turned(pi / 12)):
            bevel("iron_forged", 12, 48, .016, (0, 0, 0), (1, 0, 0), (0, 0, -1), bore=.0195, share=.16, hub=.045)
        lathe("iron_forged", [(0, .290), (.018, .290), (.020, .294), (.020, 1.085), (.018, 1.089), (0, 1.089)], turn=Y90, sides=20)
        pulley(STRAP_X, PULLEYS[1])
    for x in (.52, 1.02):
        hang = under_purlin(x)
        small_bearing((x, SOUTH, LAY), (1, 0, 0), .0205, 1.15, .020)
        for s in (-1, 1):
            sweep("iron_forged", bent([(x, SOUTH + s * .034, LAY), (x, SOUTH + s * .075, LAY + .05), (x, SOUTH + s * .075, hang)], .03, 4), rect(.030, .009), edge=0)
    for s in (-1, 1):
        # a rail across under the rafters, from the beam to the purlin: the two bearings hang from it
        beam("oak", (.05, SOUTH + s * .115, z), (1.24, SOUTH + s * .115, 2.965), .05, .08, edge=.004, rounds=1)
    rail()
    for k in range(LINKS):
        if k % 3:
            with moving(f"link_{k + 1}", on_way(k / LINKS).translation, on_way(k / LINKS).to_3x3().to_4x4(), way=k / LINKS):
                link()
        else:
            n = k // 3 + 1
            with moving(f"hook_{n}", on_way(k / LINKS).translation, on_way(k / LINKS).to_3x3().to_4x4(), way=k / LINKS):
                link()
                hook()
            if n % 2:
                place = bundle_place(k / LINKS)[0]
                with moving(f"bundle_{n}", place.translation, place.to_3x3().to_4x4(), bundle=k / LINKS):
                    bundle(n)


def under_purlin(x):
    """How high the two rails for the bearings lie at x."""
    return 3.36 + (2.965 - 3.36) * (x - .05) / 1.19 - .01


def chain_wheel():
    """24 teeth that reach between the plates of the links."""
    r, step, out = ROUND, 2 * pi / 24, []
    for i in range(24):
        a = i * step + pi / 2
        for f, q in ((-.30, r - .012), (-.16, r - .010), (-.0, r - .0095), (.16, r - .010), (.30, r - .012), (.40, r + .010), (.60, r + .010)):
            out.append((q * math.cos(a + f * step), q * math.sin(a + f * step)))
    plate("iron_forged", out, .010, holes=[circle(r - .055, 64)], edge=0)
    tube("iron_forged", (0, 0, .004), (0, 0, .012), r - .030, r - .058, 64, edge=0)
    curved_spokes(6, .040, r - .040, .012, bend=.5, slim=.024, wide=(.050, .070), rivets=.008)
    lathe("iron_forged", [(.019, -.030), (.046, -.030), (.050, -.024), (.050, .024), (.046, .030), (.019, .030)], sides=20)


PIN = LOOP / LINKS


def link():
    """Two plates and the pin at the front; x is the way they go."""
    shape = hull([(-PIN / 2, 0, .013), (PIN / 2, 0, .013)], 3)
    for z in (-.0115, .0115):
        coarse(plate("iron_forged", shape, .0045, (0, 0, z), edge=0))
    coarse(rod("iron_forged", (PIN / 2, 0, -.018), (PIN / 2, 0, .018), .0062, 8, 0))


def hook():
    """Under its link: a small wheel that runs on the rail, an arm round the rail's inner side, a swivel, the forged hook."""
    x = 0
    with placed((x, 0, 0)):
        sweep("iron_forged", bent([(0, 0, -.012), (0, -.034, -.024), (0, -.034, -.160), (0, 0, -.180), (0, 0, -.215)], .014, 3), rect(.026, .008), edge=0)
        rod("iron_forged", (0, -.036, -.045), (0, .014, -.045), .006, 8, 0)
        lathe("bronze", [(.006, -.010), (.027, -.010), (.027, .010), (.006, .010)], (0, 0, -.045), towards((0, 1, 0)), sides=16)
        lathe("bronze", [(0, -.232), (.013, -.230), (.016, -.218), (.013, -.206), (0, -.204)], sides=10)
        r = .036
        curve = [(0, 0, -.226), (0, 0, -.262)] + [(r * math.sin(a) - 0, 0, -.300 + r * math.cos(a)) for a in (.35 + (pi * 1.32 - .35) * i / 12 for i in range(13))]
        tip_ = V(curve[-1])
        curve += [tip_ + V((-.010, 0, .020))]
        coarse(drawn("iron_forged", curve, circle(.0075, 8), lambda t: 1.0 if t < .6 else 1.0 - .55 * (t - .6) / .4))


HANGS, FALL = -.332, .62                # where a bundle hangs, seen from the chain; how far it falls into the hopper


def bundle_place(u):
    """Where the bundle that belongs to a hook is: taken from the doffer in the south, let go over the belt. Gives the
    place and its stretch."""
    u %= 1
    turn = lambda v: on_way(v) @ at((0, 0, HANGS))
    if u >= .5:
        t = (u - .5) * HOOKS                                        # turns of the shaft since the fork took it off
        if t < .24:
            return at((0, 0, -FALL * (t / .24) ** 2)) @ turn(.5), 1.0
        up = (u - .975) / .025
        return (turn(u), up) if up > 0 else (at((0, 0, -FALL)) @ turn(.5) if u < .75 else turn(.975), 0.0)
    return turn(u), 1.0


def bundle(n):
    """Goods in a plain cloth, its four corners knotted over the hook. It hangs below its node."""
    d = random.Random(n)
    rows_, sides = [(0, .022), (-.030, .018), (-.052, .030), (-.090, .062), (-.150, .098), (-.225, .118), (-.300, .115), (-.360, .092), (-.395, .050), (-.402, 0)], 16
    phase, big = d.uniform(0, 6), d.uniform(.92, 1.06)
    points = []
    for z, r in rows_:
        for q in range(sides):
            a = 2 * pi * q / sides
            fold = 1 + (.16 if z > -.10 else .045) * math.cos(4 * a + phase) + .03 * math.sin(7 * a + z * 20)
            points.append((r * big * fold * math.cos(a) * 1.10, r * big * fold * math.sin(a) * .84, z * big))
    faces = [((i + 1) * sides + q, (i + 1) * sides + (q + 1) % sides, i * sides + (q + 1) % sides, i * sides + q) for i in range(len(rows_) - 1) for q in range(sides)]
    coarse(finish(raw(points, faces), "linen", None, 0, grain=2))
    # the knot and two ends of the cloth
    coarse(sweep("linen", [(.026 * math.cos(a), .022 * math.sin(a), -.036 + .006 * math.sin(2 * a)) for a in (2 * pi * i / 10 for i in range(10))], .012, closed=True, round_=0))
    for s in (-1, 1):
        a = phase + s * .9 + (pi if s > 0 else 0)
        e = V((math.cos(a), math.sin(a), 0))
        f = V((-e.y, e.x, 0))
        p = V((0, 0, -.040))
        line_ = [p + e * .015 - f * .008, p + e * .015 + f * .008, p + e * .070 + f * .026 + V((0, 0, .012)), p + e * .092 - V((0, 0, .030)), p + e * .066 - f * .024 + V((0, 0, .004))]
        coarse(finish(raw(line_, [(0, 1, 2, 3, 4), (4, 3, 2, 1, 0)]), "linen", None, 0))


def rail():
    """An endless flat bar on edge under the chain. Arms from the purlins hold it from outside; the hooks go round its inside."""
    path = [V((x, y, CHAIN - .092)) for x, y, _ in (way(i / 96) for i in range(96))]
    coarse(sweep("iron_forged", path, rect(.010, .038), closed=True))
    for s in (-1, 1):
        for y in (SOUTH - .02, (SOUTH + NORTH) / 2, NORTH + .02):
            z = CHAIN - .100
            a, b = V((s * (ROUND + .004), y, z)), V((s * 1.25, y, 2.84))
            sweep("iron_forged", bent([a, a + V((s * .10, 0, -.045)), b + V((-s * .22, 0, -.045)), b], .06, 5), rect(.034, .010), edge=0)
            sweep("iron_forged", [a + V((s * .003, -.05, 0)), a + V((s * .003, .05, 0))], rect(.007, .034), edge=0)
            for q in (-.035, .035):
                rivet(a + V((s * .006, q, 0)), towards((s, 0, 0)), .008)
            bolt(b + V((0, 0, -.012)), DOWN_, .018)
    # the ends of the loop hang from the beam by a bow that passes over the chain
    for y, t in ((SOUTH - ROUND, -1), (NORTH + ROUND, 1)):
        z = CHAIN - .100
        start = FRAMES[1] - .05 if t < 0 else FRAMES[3] - .03
        sweep("iron_forged", bent([(0, y + t * .004, z), (0, y + t * .055, z), (0, y + t * .055, 3.05), (0, start, 3.10), (0, start, 3.30)], .035, 4), rect(.030, .010), edge=0)


def hopper():
    """An oak hopper lined with leather, which guides what falls onto the middle of the belt; above it the fork that takes it off."""
    x, y, low, high = 0, NORTH + ROUND, 1.44, 1.99
    big, small = (.27, .25), (.215, .20)
    d = high - low
    for s in (-1, 1):
        for axis in (0, 1):
            w0, w1 = small[1 - axis], big[1 - axis]
            o0, o1 = small[axis], big[axis]
            p = lambda a, z, off: (s * (off + (o0 + (o1 - o0) * z / d)), y + a, low + z) if axis == 0 else (a, y + s * (off + (o0 + (o1 - o0) * z / d)), low + z)
            for k in range(3):
                z0, z1 = d * k / 3 + .001, d * (k + 1) / 3 - .001
                points = [p(q * (w0 + (w1 - w0) * z / d + .022), z, off) for off in (0, .022) for q, z in ((-1, z0), (1, z0), (1, z1), (-1, z1))]
                mesh = raw(points, [(0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)])
                shape = bmesh.new()
                shape.from_mesh(mesh)
                bmesh.ops.recalc_face_normals(shape, faces=shape.faces)
                shape.to_mesh(mesh)
                shape.free()
                finish(mesh, "oak", None, .003, rounds=1, grain=1 - axis)
            points = [p(q * (w0 + (w1 - w0) * z / d - .004), z, -.004) for q, z in ((-1, .02), (1, .02), (1, d + .004), (-1, d + .004))]
            coarse(finish(raw(points, [(0, 1, 2, 3), (3, 2, 1, 0)]), "leather", None, 0))
    for z in (low + .07, high - .07):
        k = (z - low) / d
        w, e = small[0] + (big[0] - small[0]) * k + .024, small[1] + (big[1] - small[1]) * k + .024
        plate("iron_forged", rect(2 * w + .012, 2 * e + .012), .034, (x, y, z), holes=[rect(2 * w, 2 * e)], edge=.001, rounds=1)
        # two bars from the northern frame carry it
        for s in (-1, 1):
            sweep("iron_forged", bent([(s * (w + .010), y - .16, z), (s * (w + .010), y + .20, z), (s * .56, y + .20, z), (s * .56, FRAMES[3] + .07, z)], .05, 4), rect(.028, .009), edge=0)
    # the fork: two prongs that the hook passes between, their slope lifts the cloth off its bill
    for s in (-1, 1):
        sweep("iron_forged", bent([(-.20, y + s * .022, CHAIN - .345), (.02, y + s * .022, CHAIN - .290), (.12, y + s * .022, CHAIN - .290), (.16, y + s * .10, CHAIN - .24), (.16, FRAMES[3] + .06, CHAIN - .24)], .03, 4), circle(.006, 8), edge=0)
