"""The loom: its oak frame, the rollers over which the warp goes, the four frames with their heddles, the hanging sley with
reed and shuttle, the cloth and the roller that takes it up."""
from parts.shared import SIDE, FRONT, many, arch_outline
from weaving_shed.plan import *
from weaving_shed.shapes import *
from workshops.shared import *

YZ = drive.YZ
UPZ = 4.22                              # middle of the long beams on top
LOW, SIDEZ = .235, 1.86


def post(x, y, high, wide=.10, deep=.12, foot=True):
    foot_stone(x, y, .13, .19, .21)
    stopped("oak", wide, deep, .13, high, .014, .07, (x, y, 0))
    drive.band(wide, deep, .030, (x, y, .172))


def rail(a, b, wide, high, pegs=True):
    hewn_beam(a, b, wide, high, ((.10, (V(b) - V(a)).length - .10),), .011)


def side_frame(s):
    x = s * LX
    for y, high in ((FORE, 2.02), (MAIN, 4.155), (NEAR, 3.155), (BACK, 4.155)):
        post(x, y, high)
    # sole, middle rail, the beam under the shaft, the long beam on top
    cells = [FORE, MAIN, NEAR, BACK]
    for a, b in zip(cells, cells[1:]):
        rail((x, a + .06, LOW), (x, b - .06, LOW), .070, .11)
    rail((x, FORE + .06, SIDEZ - .02), (x, MAIN - .06, SIDEZ - .02), .060, .09)
    rail((x, MAIN + .06, SIDEZ), (x, NEAR - .06, SIDEZ), .060, .10)
    rail((x, NEAR + .06, SIDEZ), (x, BACK - .06, SIDEZ), .060, .10)
    rail((x, MAIN + .06, HIGH - .165), (x, NEAR - .06, HIGH - .165), .085, .13)
    rail((x, NEAR + .06, HIGH - .165), (x, BACK - .06, HIGH - .165), .085, .13)
    carved((x, -2.86, UPZ), (x, 2.86, UPZ), .085, .13)
    # half arches under the beams
    for y, way, z, below, reach in ((MAIN - .06, -1, 3.52, UPZ - .065, .80), (MAIN + .06, 1, 3.52, UPZ - .065, .62), (BACK - .06, -1, 3.52, UPZ - .065, .62),
                                    (MAIN + .06, 1, 2.32, HIGH - .23, .42), (NEAR - .06, -1, 2.32, HIGH - .23, .42), (NEAR + .06, 1, 2.32, HIGH - .23, .42), (BACK - .06, -1, 2.32, HIGH - .23, .42)):
        brace((x, y, z), (0, way, 0), below, reach, .062, .046, 1.0 if below > 4 else .80)
    for y, zs in ((FORE, (LOW, SIDEZ)), (MAIN, (LOW, SIDEZ, HIGH - .165)), (NEAR, (LOW, SIDEZ, HIGH - .165)), (BACK, (LOW, SIDEZ, HIGH - .165))):
        for z in zs:
            for d in (-.022, .022):
                peg((x + s * .05, y + d, z + d), (s, 0, 0), .009)
                peg((x - s * .05, y + d, z + d), (-s, 0, 0), .009)
    # iron plate where the shaft's bearing sits
    plate("iron_forged", rect(.10, .30), .006, (x, 0, HIGH - .101), edge=.0015, rounds=1)
    # the pin of the sley in the main post
    for t in (-1, 1):
        lathe("bronze", [(.017, 0), (.040, 0), (.040, .008), (.034, .012), (.017, .012)], (x + t * .050, *PIVOT), towards((t, 0, 0)), sides=20)


def crossings():
    for y, z in ((FORE, LOW + .10), (BACK, LOW + .10), (BACK, 3.30)):
        hewn_beam((-LX + .05, y, z), (LX - .05, y, z), .075, .12, ((.12, 2 * LX - .22),), .012)
        for s in (-1, 1):
            brace((s * (LX - .05), y, z - .45), (-s, 0, 0), z - .06, .40, .055, .045, .8) if z > 1 else None
            tusk_(s, y, z)
    hewn_beam((-LX + .042, COMB[0] + .03, UPZ - .005), (LX - .042, COMB[0] + .03, UPZ - .005), .085, .115, ((.12, 2 * LX - .20),), .012)
    for s in (-1, 1):
        tusk_(s, COMB[0] + .03, UPZ, LX + .0425)


def tusk_(s, y, z, face=None):
    frame.tusk((s * (face or LX + .05), y, z), (s, 0, 0), .040, .075, .062)


def turning_roll(name, y, z, r, half, end, ratio, surface="oak"):
    with moving(name, (0, y, z), spin="x", ratio=ratio):
        lathe(surface, [(0, -half), (r * .8, -half), (r, -half + .012), (r, half - .012), (r * .8, half), (0, half)], turn=Y90, sides=24)
        for s in (-1, 1):
            rod("steel", (s * (half - .005), 0, 0), (s * end, 0, 0), .013, 14, 0)
            tube("iron_forged", (s * (half - .045), 0, 0), (s * (half - .015), 0, 0), r + .004, r - .002, 24, .001, rounds=1)


def stirrup(x, y, z, foot, way=(1, 0, 0)):
    """A forged stem with an eye that holds the end of a roller."""
    outline = [(.022 * math.cos(a), .022 * math.sin(a)) for a in (-1.1 + (2 * pi - (pi - 2.2)) * i / 14 for i in range(15))]
    stem = z - foot
    outline += [(-.010, -.05), (-.010, -stem + .05), (-.030, -stem + .012), (-.034, -stem), (.034, -stem), (.030, -stem + .012), (.010, -stem + .05), (.010, -.05)]
    plate("iron_forged", outline, .014, (x, y, z), YZ, holes=[circle(.0135, 14)], edge=.002, rounds=1)
    box("iron_forged", (.050, .10, .008), (x, y, foot + .004), edge=.0015)
    for t in (-1, 1):
        drive.nail((x, y + t * .038, foot + .008), Matrix(), .014)


def rollers():
    small = WALK / (2 * pi * TOP_ROLL[2])
    turning_roll("roll_top", *TOP_ROLL, 1.23, 1.285, small)
    turning_roll("roll_back_top", *BACK_ROLL, 1.23, 1.285, small)
    turning_roll("roll_back", *BACK_BEAM, 1.23, LX + .055, small)
    for s in (-1, 1):
        stirrup(s * 1.262, *TOP_ROLL[:2], UPZ - .01)
        with placed((0, 0, 0)):
            stirrup(s * 1.262, *BACK_ROLL[:2], 3.36)
        lathe("bronze", [(.0135, 0), (.034, 0), (.034, .008), (.026, .012), (.0135, .012)], (s * (LX - .05), *BACK_BEAM[:2]), towards((-s, 0, 0)), sides=18)
    # the front one stands on a second, slimmer bar beside the beam of the comb
    hewn_beam((-LX + .042, TOP_ROLL[0], UPZ - .045), (LX - .042, TOP_ROLL[0], UPZ - .045), .060, .070, ((.12, 2 * LX - .20),), .009)


def comb():
    """Brass teeth on a bar, one gap for every thread; it stands on five turned stems."""
    y, z = COMB
    step = WARP[1] - WARP[0]
    plate("brass", rect(2 * 1.235, .030), .014, (0, y, z - .030), edge=.002, rounds=1)
    teeth = []
    for i in range(COUNT + 1):
        x = WARP[0] + (i - .5) * step
        teeth.append(([V((x + a * w, y + b * d, h)) for a in (-1, 1) for b in (-1, 1) for h, w, d in ((z - .026, .0030, .009), (z + .060, .0012, .004))], BOX))
    pieces("brass", teeth)
    for s in (-1, 1):
        plate("brass", [(-.022, -.05), (.022, -.05), (.022, .03), (.012, .055), (0, .085), (-.012, .055), (-.022, .03)], .008, (s * 1.232, y, z), SIDE, edge=.0015, rounds=1)
        line = [(s * 1.232, .0)]
    foot = UPZ + .052
    for x in (-1.10, -.55, 0, .55, 1.10):
        lathe("brass", [(0, 0), (.026, 0), (.026, .006), (.012, .014), (.009, .03), (.009, .07), (.017, .085), (.017, .095), (.009, .11), (.008, z - .037 - foot - .02), (.016, z - .037 - foot), (0, z - .037 - foot)], (x, y, foot), sides=14)


# ------------------------------------------------------------------------------------------------ frames

RAIL_LOW, RAIL_HIGH = -.348, .372


def heddle_frame(k):
    with moving(f"frame_{k}", (0, FRAMES[k], LEVEL), slide="z"):
        for z, h in ((RAIL_LOW, .040), (RAIL_HIGH, .046)):
            box("oak", (2.60, .026, h * 1.25), (0, 0, z), edge=.004, grain=0)
        for s in (-1, 1):
            box("oak", (.030, .024, RAIL_HIGH - RAIL_LOW + .10), (s * 1.285, 0, (RAIL_LOW + RAIL_HIGH) / 2), edge=.003)
            for z in (RAIL_LOW, RAIL_HIGH):
                plate("iron_forged", [(-.05, -.018), (.020, -.018), (.020, .018), (-.05, .018), (-.068, 0)][::1] if s > 0 else [(-.020, -.018), (.05, -.018), (.068, 0), (.05, .018), (-.020, .018)], .003, (s * 1.285, -.0145, z), FRONT, edge=0)
        for z in (RAIL_LOW + .034, RAIL_HIGH - .038):       # the thin rods on which the heddles ride
            rod("steel", (-1.27, 0, z), (1.27, 0, z), .0045, 8, 0)
        mine = [x for i, x in enumerate(WARP) if i % 4 == k]
        low, high = RAIL_LOW + .030, RAIL_HIGH - .034
        # each heddle is a doubled thread that opens to a brass eye in the middle
        lines = []
        for x in mine:
            for s in (-1, 1):
                lines.append([(x, s * .0055, low), (x, s * .0022, low + .08), (x, s * .0015, -.05), (x, s * .0050, -.008), (x, s * .0050, .008), (x, s * .0015, .05), (x, s * .0022, high - .08), (x, s * .0055, high)])
        threads("linen", lines, .0022)
        uncut(many(lambda: lathe("brass", [(.0050, -.0022), (.0078, -.0022), (.0078, .0022), (.0050, .0022), (.0050, -.0022)], sides=8), [at((x, 0, 0), FRONT) for x in mine]))
        # rods up to the levers, with a wedge to set the height
        for s in (-1, 1):
            x, top = s * CAM_X[k], LEVER[1] - LEVEL
            box("iron_forged", (.016, .010, top - RAIL_HIGH - .045), (x, 0, (top + RAIL_HIGH - .005) / 2), edge=.002)
            for d in (-1, 1):       # fork round the lever's tip
                plate("iron_forged", [(-.011, -.050), (.011, -.050), (.011, .006), (.007, .014), (-.007, .014), (-.011, .006)], .005, (x + d * .0185, 0, top), YZ, edge=.001, rounds=1)
            box("iron_forged", (.044, .014, .010), (x, 0, top - .046), edge=.002)
            rod("steel", (x - .026, 0, top), (x + .026, 0, top), .0085, 10, 0)
            plate("iron_forged", [(-.045, -.020), (.045, -.020), (.034, .012), (.010, .034), (-.010, .034), (-.034, .012)], .005, (x, -.0155, RAIL_HIGH), FRONT, edge=.001, rounds=1)
            for d in (-.026, .026):
                drive.nail((x + d, -.018, RAIL_HIGH - .004), towards((0, -1, 0)), .011)
            wedge((x, 0, RAIL_HIGH + .10), (1, 0, 0), (0, 0, 1), .060, .012, .008)


def guides():
    """Grooves in which the frames slide, on two arms from the side rail."""
    ys = [y + .08 for y in FRAMES] + [FRAMES[-1] - .08]
    for s in (-1, 1):
        # an oak board with a pointed opening between every two grooves
        y0, y1, z0, z1 = ys[-1] - .025, ys[0] + .025, 1.80, 2.36
        holes = [[(y + p, q) for p, q in arch_outline(.088, z0 + .075, z1 - .165, 1.0, 5)][::-1] for y in FRAMES]
        plate("oak", [(y0, z0 + .02), (y0 + .02, z0), (y1 - .02, z0), (y1, z0 + .02), (y1, z1 - .03), (y1 - .03, z1), (y0 + .03, z1), (y0, z1 - .03)], .020, (s * 1.334, 0, 0), YZ, holes=holes, edge=.004, rounds=1, grain=1)
        for y in ys:
            box("oak", (.030, .034, z1 - z0 - .02), (s * 1.309, y, (z0 + z1) / 2), edge=.004, grain=2)
        for y in (-.98 - SOUTHWARD, -.30 - SOUTHWARD):
            forged([(s * (LX - .03), y, SIDEZ + .03), (s * 1.50, y, SIDEZ + .035), (s * 1.38, y, SIDEZ + .08), (s * 1.349, y, SIDEZ + .16), (s * 1.349, y, SIDEZ + .30)], (0, 1, 0), .034, .010)
            drive.nail((s * 1.354, y, SIDEZ + .26), towards((s, 0, 0)), .014)
            drive.nail((s * 1.354, y, SIDEZ + .19), towards((s, 0, 0)), .014)


# ------------------------------------------------------------------------------------------------ sley

def sley_():
    """Hangs from the rocking bar: two swords, the race on which the shuttle runs, the reed and its cap."""
    d = -REED                                                   # height of the closed warp seen from the pivot
    race = RACE - PIVOT[1]
    with moving("sley", (0, *PIVOT), swings="x"):
        lathe("oak", [(0, -1.655), (.030, -1.655), (.036, -1.640), (.036, 1.640), (.030, 1.655), (0, 1.655)], turn=Y90, sides=12)
        for s in (-1, 1):
            rod("steel", (s * 1.64, 0, 0), (s * (LX + (.215 if s < 0 else .085)), 0, 0), .0165, 14, 0)
            tube("iron_forged", (s * 1.60, 0, 0), (s * 1.63, 0, 0), .040, .034, 24, .001, rounds=1)
            # sword: broad at the top, slim below, slightly bent back
            line = [(.055, .055), (.055, -.05), (.082, -.55), (.090, -1.30), (.090, race - .105), (.048, race - .105), (.048, -1.30), (.022, -.80), (-.038, -.10), (-.055, 0), (-.040, .045), (0, .062)]
            plate("oak", line, .036, (s * 1.455, 0, 0), YZ, edge=.004, rounds=1, grain=1)
            box("iron_forged", (.048, .13, .030), (s * 1.455, .005, -.075), edge=.002)
            # arm to the roller in the track
            y, z = ARM
            k = y / .95
            arm = [(.075, z + .20), (.20 * k, z + .115), (.45 * k, z + .05), (.80 * k, z + .012), (y, z)]
            forged([(s * 1.488, p, q) for p, q in arm], (1, 0, 0), .014, lambda t: .052 - .022 * t)
            forged([(s * 1.488, p, q) for p, q in ((.085, z - .30), (.20 * k, z - .16), (.42 * k, z - .035), (.60 * k, z + .018))], (1, 0, 0), .012, .020)
            lathe("iron_forged", [(0, 0), (.026, 0), (.026, .020), (0, .020)], (s * 1.488 - .010, y, z), Y90, sides=20)
            rod("steel", (s * 1.480, y, z), (s * (TRACK_X - .009), y, z), .012, 12, 0)
            lathe("steel", [(0, -.016), (TRACK_ROLL - .002, -.016), (TRACK_ROLL, -.013), (TRACK_ROLL, .013), (TRACK_ROLL - .002, .016), (0, .016)], (s * (TRACK_X - .030), y, z), Y90, sides=28)
            for q in (z + .205, z - .29):
                bolt((s * 1.478, .070 if q > z else .078, q), towards((s, 0, 0)), .020)
        # race
        beam_ = [(-.088, race - .002), (-.092, race - .020), (-.080, race - .075), (-.050, race - .105), (.090, race - .105), (.090, race), (.014, race), (.014, race - .010), (-.002, race - .010), (-.002, race)]
        plate("oak", beam_, 3.17, (0, 0, 0), YZ, edge=.004, rounds=1, grain=2)
        for x in (-1.20, -.40, .40, 1.20):
            plate("iron_forged", [(-.095, race - .010), (-.095, race - .021), (-.083, race - .078), (-.052, race - .109), (.094, race - .109), (.094, race - .105), (-.050, race - .105), (-.080, race - .075), (-.092, race - .020), (-.091, race - .010)], .030, (x, 0, 0), YZ, edge=0)
        # cap with a grip worn by hands
        cap = d + .235
        plate("oak", [(-.022, cap - .012), (.030, cap - .012), (.040, cap + .010), (.034, cap + .040), (.010, cap + .054), (-.018, cap + .044), (-.030, cap + .015)], 2.96, (0, 0, 0), YZ, edge=.004, rounds=1, grain=2)
        for s in (-1, 1):
            box("iron_forged", (.044, .080, .012), (s * 1.455, .055, cap + .060), edge=.002)
        # reed: a hundred steel strips between two bound rails
        step = WARP[1] - WARP[0]
        strips = [solid((.0016, .010, cap - race + .004), (WARP[0] + (i - .5) * step, .006, (cap + race) / 2 - .004)) for i in range(COUNT + 1)]
        pieces("steel", strips)
        for z in (race + .008, cap - .020):
            for y in (.000, .012):
                rod("brass", (-1.20, y, z), (1.20, y, z), .0036, 6, 0)
        for s in (-1, 1):
            box("brass", (.012, .016, cap - race), (s * 1.205, .006, (cap + race) / 2), edge=.002)
            shuttle_box(s, race)


def shuttle_box(s, race):
    """Where the shuttle comes to rest: a floor at the height of the threads, two cheeks that open towards the cloth,
    a flat steel spring that brakes it."""
    x0, x1 = 1.245, 1.585
    mid = (x0 + x1) / 2
    box("oak", (x1 - x0, .076, .036), (s * mid, -.046, race + .016), edge=.003, grain=0)
    box("oak_dark", (x1 - x0, .012, .080), (s * mid, -.004, race + .058), edge=.003, grain=0)
    front = [(x0, -.034), (x1, -.034), (x1, .040), (x0 + .10, .040), (x0 + .04, .020), (x0, -.006)]
    plate("oak_dark", [(s * a, b) for a, b in front][::s], .012, (0, -.090, race + .058), FRONT, edge=.003, rounds=1, grain=0)
    forged([(s * a, -.081 + b, race + .066) for a, b in ((x0 + .05, -.004), (x0 + .12, .004), (x0 + .22, .006), (x1 - .02, -.003))], (0, 0, 1), .018, .003)
    for a in (x0 + .12, x1 - .06):
        bolt((s * a, -.096, race + .050), towards((0, -1, 0)), .016)
    # iron strap that holds the picking stick's pin and its spring
    box("iron_forged", (.115, .060, .010), (s * 1.595, -.030, race - .112), edge=.002)
    for y in (-.052, -.014):
        plate("iron_forged", [(-.016, 0), (.016, 0), (.012, -.125), (0, -.140), (-.012, -.125)], .006, (s * STICK[0], y, race - .112), FRONT, edge=.001, rounds=1)


def sticks():
    """Ash sticks that throw the shuttle, each on a pin under its box, driven by the steel bow beside it."""
    for s, name in ((-1, "picker_west"), (1, "picker_east")):
        seat = (s * STICK[0], *STICK[1:])
        with moving(name, V((0, *PIVOT)) + V(seat), swings="y"):
            line = [(0, -.018), (s * .012, .0), (s * .016, .15), (s * .024, .24), (s * .030, .330)]
            stick = [V((x, 0, z)) for x, z in line]
            forged(stick, (0, 1, 0), .022, lambda t: .026 - .008 * t, surface="oak")
            lathe("iron_forged", [(0, -.017), (.011, -.017), (.011, .017), (0, .017)], turn=X90, sides=12)
            with placed((s * .006, 0, .302)):
                box("leather", (.030, .044, .046), edge=.006, rounds=2)


def shuttle():
    """A boat of dark wood with brass noses, open in the middle, the bobbin of thread inside."""
    with moving("shuttle", (0, *PIVOT), slide="x"):
        with placed((0, -.046, SHUTTLE_Z - PIVOT[1])):
            half, w, h = .170, .029, .022
            outline = lambda k: [(x, y * k) for x, y in ((-.128, -w * .72), (-.09, -w * .94), (-.04, -w), (.04, -w), (.09, -w * .94), (.128, -w * .72), (.128, w * .72), (.09, w * .94), (.04, w), (-.04, w), (-.09, w * .94), (-.128, w * .72))]
            well = [(-.075, -.013), (.075, -.013), (.082, 0), (.075, .013), (-.075, .013), (-.082, 0)]
            plate("oak", outline(1), 2 * h, holes=[well], edge=.007, rounds=2, grain=0)
            for y in (-w * .66, w * .66):          # brass shoes along its back
                box("brass", (.20, .012, .005), (0, y, h + .002), edge=.001, rounds=1)
            plate("oak_dark", outline(.8), .006, (0, 0, -h + .006), edge=.001, rounds=1, grain=0)
            for s in (-1, 1):
                lathe("brass", [(.0245, 0), (.0230, .012), (.0155, .034), (.0055, .056), (0, .058)], (s * .127, 0, 0), towards((s, 0, 0)), sides=20)
            lathe("linen", [(0, -.066), (.006, -.066), (.0125, -.045), (.0125, .040), (.005, .064), (0, .064)], turn=Y90, sides=14)
            for y in (-w * .98, w * .98):
                rod("brass", (.030, y * .93, .004), (.030, y * 1.04, .004), .006, 10, 0)


SHUTTLE_Z = 2.146


# ------------------------------------------------------------------------------------------------ warp and cloth

def warp():
    """The part of the threads that moves with the frames, in eight sheets."""
    for k in range(4):
        mine = [x for i, x in enumerate(WARP) if i % 4 == k]
        for name, y0 in (("warp_front", FELL), ("warp_back", LEASE)):
            z = frame_z(k, 0)
            long = math.hypot(FRAMES[k] - y0, z)
            turn = turned(-math.atan2(FRAMES[k] - y0, z))
            with moving(f"{name}_{k}", (0, y0, LEVEL), turn, length=long):
                threads("linen", [[(x, 0, 0), (x, 0, long)] for x in mine], .0028)


def still_threads():
    """From the comb over the rollers to the lease rods. The fans below the comb belong to the creels."""
    y0, z0 = GAP
    r = TOP_ROLL[2] + .003
    way = [(y0, z0), (TOP_ROLL[0] - .028, TOP_ROLL[1] + .042), (TOP_ROLL[0] + .002, TOP_ROLL[1] + r)]
    for (y, z, q), a0, a1 in ((BACK_ROLL, pi / 2 - .04, 0), (BACK_BEAM, 0, 0)):
        if a0 > a1:
            way += [(y + (q + .0028) * math.cos(a), z + (q + .0028) * math.sin(a)) for a in (a0 + (a1 - a0) * i / 4 for i in range(5))]
    y, z, q = BACK_BEAM
    way += [(y + (q + .0028) * math.cos(a), z + (q + .0028) * math.sin(a)) for a in (pi / 2 * i / 4 for i in range(5))]
    way.append((LEASE, LEVEL))
    threads("linen", [[(x, a, b) for a, b in way] for x in WARP], .0028)
    for y, z in ((LEASE + .02, LEVEL + .011), (LEASE + .10, LEVEL - .011)):     # two rods that keep the threads in order
        rod("oak_dark", (-1.30, y, z), (1.30, y, z), .009, 10, 0)
    for s in (-1, 1):
        rod("linen", (s * 1.29, LEASE + .02, LEVEL + .02), (s * 1.29, BACK - .02, LEVEL + .02), .003, 5, 0)
        tube("linen", (s * 1.283, LEASE + .02, LEVEL + .011), (s * 1.297, LEASE + .02, LEVEL + .011), .0125, .0085, 10, 0)


def cloth():
    """The finished web over the breast beam down to its roller."""
    by, bz, br = BREAST
    r = br + .003
    ry, rz, rr = ROLL
    # the line that touches the beam and the roller, both on their south side
    d = V((by - ry, bz - rz))
    a = math.atan2(d.y, d.x) + math.acos((r - rr - .004) / d.length)
    n = V((math.cos(a), math.sin(a)))
    line = [(FELL, LEVEL)] + [(by + r * math.cos(t), bz + r * math.sin(t)) for t in (pi / 2 + (a - pi / 2) * i / 6 for i in range(7))]
    end = V((ry, rz)) + n * (rr + .004)
    line += [tuple(V(line[-1]).lerp(end, q / 6)) for q in range(1, 7)]
    line += [(ry + (rr + .004 - .0016 * q) * math.cos(a + .11 * q), rz + (rr + .004 - .0016 * q) * math.sin(a + .11 * q)) for q in range(1, 6)]      # and on round it
    flutter = [.0012 * max(0, 1 - q / 8) for q in range(len(line))]
    points, faces = [], []
    for (y, z), f in zip(line, flutter):
        for i in range(25):
            x = -1.185 + 2.37 * i / 24
            points.append((x, y + f * math.sin(i * 1.7), z + f * math.sin(i * 2.3)))
    for q in range(len(line) - 1):
        for i in range(24):
            faces.append((q * 25 + i, q * 25 + i + 1, q * 25 + 26 + i, q * 25 + 25 + i))
    mesh = raw(points, faces)
    thing = finish(mesh, "linen", None, 0, grain=2)
    thick = thing.modifiers.new("thick", "SOLIDIFY")
    thick.thickness = .003
    # selvedges: a darker cord on both sides
    for s in (-1, 1):
        sweep("linen", [(s * 1.186, y, z) for y, z in line], .0032, round_=-1)
    # breast beam, and the oak ends that hold it
    lathe("oak", [(0, -LX + .05), (br - .004, -LX + .05), (br, -LX + .062), (br, LX - .062), (br - .004, LX - .05), (0, LX - .05)], (0, by, bz), Y90, sides=24)
    for s in (-1, 1):
        plate("oak", [(-.12, 0), (.12, 0), (.12, .045), (.075, .125), (.030, .160), (-.05, .160), (-.12, .09)], .098, (s * LX, by - .02, 2.02), YZ, edge=.006, rounds=1, grain=0)
        for t in (-1, 1):
            peg((s * (LX + .049), by - .02 + t * .06, 2.055), (s, 0, 0), .010)


def cloth_roller():
    ry, rz, rr = ROLL
    with moving("cloth_roll", (0, ry, rz), steps="x"):
        lathe("linen", [(rr - .06, -1.186), (rr - .006, -1.188), (rr, -1.180), (rr, 1.180), (rr - .006, 1.188), (rr - .06, 1.186)], turn=Y90, sides=64)
        # the layers of cloth, seen on the ends
        for s in (-1, 1):
            rings = [(.075, 0)]
            for i in range(9):
                q = .075 + (rr - .008 - .075) * (i + 1) / 9
                rings += [(q - .010, .004 + .002 * (i % 2)), (q - .002, .001)]
            lathe("linen", rings, (s * 1.183, 0, 0), towards((s, 0, 0)), sides=48)
            rod("oak", (s * 1.18, 0, 0), (s * 1.60, 0, 0), .074, 16, .004)
            tube("iron_forged", (s * 1.34, 0, 0), (s * 1.38, 0, 0), .080, .070, 24, .002, rounds=1)
            tube("iron_forged", (s * 1.55, 0, 0), (s * 1.59, 0, 0), .080, .070, 24, .002, rounds=1)
            rod("steel", (s * 1.60, 0, 0), (s * (LX + (.19 if s < 0 else .085)), 0, 0), .024, 16, .002, rounds=1)
        # ratchet of 48 teeth on the west end, outside the post
        n, r0, r1 = TEETH, .150, .168
        outline = [(r * math.cos(a), r * math.sin(a)) for i in range(n) for r, a in ((r0, 2 * pi * (i + .02) / n), (r1, 2 * pi * (i + .98) / n))]
        holes = []
        for i in range(6):
            a = 2 * pi * i / 6
            holes.append([(p * math.cos(a) - q * math.sin(a), p * math.sin(a) + q * math.cos(a)) for p, q in ((.058, -.014), (.090, -.034), (.128, -.034), (.136, 0), (.128, .034), (.090, .034), (.058, .014))])
        x = -LX - .095
        plate("bronze", outline, .016, (x, 0, 0), YZ, holes=[circle(.024, 20)] + holes, edge=.0012, rounds=1)
        lathe("bronze", [(.024, -.020), (.040, -.020), (.044, -.016), (.044, .016), (.040, .020), (.024, .020)], (x, 0, 0), Y90, sides=24)
    for s in (-1, 1):
        for t in (-1, 1):
            lathe("bronze", [(.0245, 0), (.046, 0), (.046, .007), (.038, .011), (.0245, .011)], (s * LX + t * .050, ry, rz), towards((t, 0, 0)), sides=20)


def take_up():
    """The lever beside the ratchet with its pawl, the long rod to the rocking bar, and the click that holds."""
    ry, rz, _ = ROLL
    x = -LX - .135
    with moving("pawl_lever", (x, ry, rz), swings="x"):
        plate("iron_forged", drive.hull([(0, 0, .036), (PAWL * .6, 0, .018), (PAWL, 0, .017)], 5), .010, (0, 0, 0), YZ, holes=[circle(.0245, 16), circle(.008, 10, (PAWL, 0))], edge=.0015, rounds=1)
        # pawl on a pin of the lever, its nose behind a tooth
        lathe("iron_forged", [(0, -.012), (.009, -.012), (.009, .040), (0, .040)], (0, .215, .022), Y90, sides=12)
        plate("iron_forged", [(.226, .012), (.226, .032), (.212, .036), (.180, .062), (.161, .066), (.1535, .060), (.176, .040), (.200, .014), (.212, .008)], .012, (.040, 0, 0), YZ, edge=.001, rounds=1)
        plate("iron_forged", [(.222, -.018), (.222, .024), (.204, .024), (.204, -.018)], .006, (.008, 0, 0), YZ, edge=.001, rounds=1)
    top = PIVOT[1]
    y = MAIN - PULL
    with moving("pull_rod", (x - .012, y, top), slide="z"):
        for a, b in ((-.02, -.60), (-.60, -1.6), (-1.6, rz - top + .02)):
            rod("iron_forged", (0, 0, a), (0, 0, b), .0075, 10, 0)
        for z in (0, rz - top):
            tube("iron_forged", (-.006, 0, z), (.006, 0, z), .019, .008, 16, .001, rounds=1)
            rod("steel", (-.012, 0, z), (.024, 0, z), .0078, 10, 0)
        for z in (-.60, -1.6):
            lathe("iron_forged", [(.007, -.05), (.012, -.045), (.012, .045), (.007, .05)], (0, 0, z), sides=10)
    with moving("sley_west", (0, *PIVOT), swings="x"):
        forged([(x, .02, 0), (x, -.05, 0), (x, -PULL + .03, 0), (x, -PULL, 0)], (1, 0, 0), .010, lambda t: .050 - .024 * t)
        lathe("iron_forged", [(.016, -.016), (.034, -.016), (.034, .016), (.016, .016), (.016, -.016)], (x, 0, 0), Y90, sides=18)
        lathe("iron_forged", [(0, -.007), (.016, -.007), (.016, .007), (0, .007)], (x, -PULL, 0), Y90, sides=14)
    # the click on the post: falls into the teeth by its own weight
    xr = -LX - .095
    rod("iron_forged", (-LX - .045, ry - .045, rz + .245), (xr - .014, ry - .045, rz + .245), .009, 12, 0)
    plate("iron_forged", [(-.056, .258), (-.034, .258), (-.030, .238), (.004, .196), (.030, .1655), (.018, .1620), (-.008, .180), (-.050, .226), (-.060, .240)], .012, (xr, ry, rz), YZ, edge=.001, rounds=1)


def make():
    for s in (-1, 1):
        side_frame(s)
    crossings()
    rollers()
    comb()
    for k in range(4):
        heddle_frame(k)
    guides()
    sley_()
    sticks()
    shuttle()
    warp()
    still_threads()
    cloth()
    cloth_roller()
    take_up()
    spare()
    spare(("oak", "linen"), .2)
    lean()
