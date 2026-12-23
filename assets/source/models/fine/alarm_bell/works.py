"""The hammer works on the floor below the bell: a frame of two forged pointed arches with the axles between them, all
open to see. x east, y north, z up; the drum turns -1 round +x.

A spring in the barrel (great wheel of 96 teeth, 1 turn in 144 s) drives the drum with its pins (pinion of 24, 1 turn in
36 s). From the drum (wheel of 96 on 12, then 60 on 12) the haste goes up to a fly with two vanes, a turn and a ninth a second, that
keeps the drum from running away. In front of the drum lie two levers. The rising pins lift their short ends, the long
ends pull the rods down and draw back the hammers beside the bell's mouth; a pin slips off, a spring throws the hammer.
Twelve pins in each row, half a step apart: the hammers fall in turn, every one and a half seconds, just as the bell
swings through the middle.

A wheel of 48 beside the barrel takes the shaft up to the ring of the shutters. A claw lets go of it when they stand open.
"""
from parts.shared import *
from alarm_bell.light import gear, rivet
from alarm_bell.frame import FLOOR, out
from alarm_bell import shutters
from alarm_bell.light import slim

BASE = FLOOR + .24                          # top of the stone the frame stands on
M = .01
DRUM = V((0, -.25, 1.65))
BARREL = V((0, .25, 1.65 - math.sqrt(.36 - .25)))
SECOND = V((0, -.05, 1.65 + math.sqrt(.54 ** 2 - .04)))
FLY = V((0, .25, SECOND.z + math.sqrt(.36 ** 2 - .09)))
SIDE_X = .80                                # the two frames
CLEAR, SPRING = 1.52, .98                   # their arch, over BASE
TURN = 36.0                                 # seconds for a turn of the drum
DRUM_R, PIN_R = .235, .300
ROWS = (-.28, .28)                          # x of the two rows of pins, levers, rods and hammers
LEVER = V((0, -1.00, 1.50))
SHORT, LONG = .475, .26                     # the lever's arms
HAMMER = V((0, -1.63, 4.70))
STRIKE_Y, STRIKE_Z = -1.100, 5.425          # where the hammer meets the sound bow
TAIL = .24
CAMS = 12
SHUT = V((shutters.PINS * math.cos(shutters.SHAFT), shutters.PINS * math.sin(shutters.SHAFT), 0))
STAND = V((-.66, SHUT.y, BARREL.z + math.sqrt(.72 ** 2 - (SHUT.y - BARREL.y) ** 2)))


def arch_reach(z):
    """Half the clear width of the frame's arch at height z."""
    h = z - BASE - SPRING
    if h <= 0:
        return CLEAR / 2
    return math.sqrt(max(0, CLEAR ** 2 - h * h)) - CLEAR / 2


def stage():
    """Two courses of stone under the frame, the upper one hollowed."""
    for x0, x1, y0, y1, z0, z1 in ((-1.10, 1.10, -1.14, 1.06, FLOOR - .01, FLOOR + .10),):
        for i in range(4):
            a, b = x0 + (x1 - x0) * i / 4, x0 + (x1 - x0) * (i + 1) / 4
            for c, d in ((y0, -.04), (-.04, y1)):
                box("stone_cut", (b - a - .004, d - c - .004, z1 - z0), ((a + b) / 2, (c + d) / 2, (z0 + z1) / 2), edge=.010, rounds=1, grain=0)
    profile = [(0, 0), (0, .02), (-.020, .035), (-.040, .065), (-.045, .100), (-.030, .112), (-.030, .140), (-.20, .140), (-.20, 0)]
    for turn, half, deep in ((Matrix(), 1.06, 1.05), (turned(0, 0, pi), 1.06, 1.05), (turned(0, 0, pi / 2), 1.05, 1.06), (turned(0, 0, -pi / 2), 1.05, 1.06)):
        with placed((0, -.04, FLOOR + .10), turn):
            mitred("stone_cut", profile, -half, half, place=(0, -deep, 0), edge=.003)
    for i in range(3):
        for j in range(3):
            box("stone_cut", (.612, .600, .10), ((i - 1) * .616, -.04 + (j - 1) * .604, BASE - .052), edge=.007, rounds=1, grain=0)


def boss(p, x, big=.052):
    """A bush of bronze let into a bar, for an axle."""
    lathe("bronze", [(.024, -.034), (big * .8, -.034), (big, -.026), (big, .026), (big * .8, .034), (.024, .034), (.024, -.034)], (x, p.y, p.z), Y90, sides=28, edge=.002)


def frames():
    for s in (-1, 1):
        x = s * SIDE_X
        with placed((x, 0, BASE)):
            pointed_frame("iron_forged", CLEAR, SPRING, .062, .046, turn=SIDE, steps=18, edge=.005)
            for t in (-1, 1):                           # a gilded line on both faces, feet with nuts
                line = [(-CLEAR / 2 - .031, .10)] + outward(pointed(CLEAR, SPRING, 18), .031) + [(CLEAR / 2 + .031, .10)]
                sweep("gold", [(t * .024, y, z) for y, z in line], .005, round_=0)
                box("iron_forged", (.17, .16, .022), (0, t * (CLEAR / 2 + .035), .011), edge=.004, rounds=1)
                for q in (-.058, .058):
                    nut((q, t * (CLEAR / 2 + .045), .022), size=.030)
        for p in (DRUM, BARREL):                        # bars across that carry the axles
            r = arch_reach(p.z) + .02
            bar = [(-r, -.022), (p.y - .10, -.022), (p.y - .055, -.050), (p.y + .055, -.050), (p.y + .10, -.022), (r, -.022), (r, .022), (p.y + .10, .022), (p.y + .055, .050), (p.y - .055, .050), (p.y - .10, .022), (-r, .022)]
            plate("iron_forged", bar, .026, (x, 0, p.z), SIDE, holes=[circle(.030, 20, (p.y, 0))], edge=.003, rounds=1)
            boss(p, x)
        # a plate in the tip for the two quick axles, pierced
        z0, z1 = SECOND.z - .10, FLY.z + .06
        shape = [(-arch_reach(z0) - .02, z0), (arch_reach(z0) + .02, z0)] + [(arch_reach(z) + .02, z) for z in (z0 + .1, z0 + .2, z1)] + [(.10, z1), (-.02, SECOND.z + .07), (-.16, SECOND.z + .05), (-arch_reach(z0 + .1) - .02, z0 + .05)]
        plate("iron_forged", flat(shape), .018, (x, 0, 0), SIDE, holes=[circle(.030, 20, (SECOND.y, SECOND.z)), circle(.030, 20, (FLY.y, FLY.z)), circle(.045, 20, (.20, SECOND.z + .02)), circle(.03, 20, (-.30, SECOND.z - .035))], edge=.003, rounds=1)
        boss(SECOND, x, .046)
        boss(FLY, x, .044)
        # finial on the tip
        lathe("gold", [(0, 0), (.030, 0), (.034, .012), (.020, .030), (.028, .055), (.030, .075), (.018, .105), (.006, .150), (0, .165)], (x, 0, BASE + tip(CLEAR, SPRING) + .058), sides=20)
        # arm that holds the levers' axle
        plate("iron_forged", [(-CLEAR / 2 - .03, LEVER.z - .20), (-CLEAR / 2 - .03, LEVER.z + .060), (LEVER.y - .02, LEVER.z + .040), (LEVER.y - .045, LEVER.z), (LEVER.y - .02, LEVER.z - .040), (-CLEAR / 2 - .10, LEVER.z - .055), (-CLEAR / 2 - .062, LEVER.z - .11)][::-1],
              .030, (x, 0, 0), SIDE, edge=.004, rounds=1)
        lathe("bronze", [(0, -.030), (.030, -.030), (.030, .030), (0, .030)], (x, LEVER.y, LEVER.z), Y90, sides=24, edge=.002)
    rod("steel", (-SIDE_X, LEVER.y, LEVER.z), (SIDE_X, LEVER.y, LEVER.z), .018, 20)
    for y, z in ((CLEAR / 2 + .031, .34), (-CLEAR / 2 - .031, .34), (0, tip(CLEAR, SPRING) + .030)):       # stretchers between the frames
        rod("iron_forged", (-SIDE_X, y, BASE + z), (SIDE_X, y, BASE + z), .017, 16)
        for s in (-1, 1):
            for t in (-1, 1):
                lathe("iron_forged", [(.017, 0), (.034, 0), (.034, .012), (.017, .020)], (s * SIDE_X + t * .024, y, BASE + z), towards((t, 0, 0)), sides=20)
    # the click that keeps the spring wound, and the square for the key in the west
    plate("steel", [(-.015, -.02), (.02, -.02), (.03, .10), (.10, .205), (.085, .215), (.0, .13)], .012, (.50, BARREL.y + .30, BARREL.z - .02), SIDE @ turned(0, 0, 0), edge=.002, rounds=1)


def drum():
    """Oak staves between two bronze ends, pins of steel in two rows; its wheel in the east, its pinion in the west."""
    n = 16
    for i in range(n):
        a, b = 2 * pi * i / n + .008, 2 * pi * (i + 1) / n - .008
        lathe("oak", [(DRUM_R - .03, -.46), (DRUM_R, -.46), (DRUM_R, .46), (DRUM_R - .03, .46), (DRUM_R - .03, -.46)], turn=Y90, sides=3, start=a, end=b, edge=.002, rounds=1)
    for x in (-.46, -.10, .10, .46):
        lathe("bronze" if abs(x) > .2 else "steel", [(DRUM_R - .02, -.016), (DRUM_R + .006, -.016), (DRUM_R + .009, -.010), (DRUM_R + .009, .010), (DRUM_R + .006, .016), (DRUM_R - .02, .016)], (x, 0, 0), Y90, sides=48)
    for s in (-1, 1):
        gear("bronze", 24, .0175, .014, (s * .468, 0, 0), Y90, spokes=6, bore=.03, hub=.06, rim=.03)
    for k, x in enumerate(ROWS):
        lathe("steel", [(DRUM_R - .004, -.030), (DRUM_R + .003, -.030), (DRUM_R + .003, .030), (DRUM_R - .004, .030)], (x, 0, 0), Y90, sides=48)
        for i in range(CAMS):
            a = pin_angle(i, k)
            d = V((0, math.cos(a), math.sin(a)))
            lathe("steel", [(.014, 0), (.014, .010), (.0095, .016), (.0095, .060), (.007, .066), (0, .067)], V((x, 0, 0)) + d * DRUM_R, towards(d), sides=12)
    rod("steel", (-SIDE_X - .05, 0, 0), (SIDE_X + .05, 0, 0), .024, 24)
    gear("gold", 96, M, .028, (.64, 0, 0), Y90, spokes=6, bore=.024, hub=.07, hub_surface="steel")
    gear("steel", 24, M, .040, (-.66, 0, 0), Y90, spokes=0, bore=.024, hub=.07, phase=0)
    for s in (-1, 1):
        lathe("gold", [(0, 0), (.020, 0), (.014, .012), (0, .016)], (s * (SIDE_X + .05), 0, 0), towards((s, 0, 0)), sides=20)


def pin_angle(i, k):
    """At T 0 hammer 1 has just been let go; hammer 2 follows half a step later. Angles from north over the top."""
    return LET_GO + 2 * pi * (i + .5 * k) / CAMS


# The end of the lever swings on its own circle, the pins on that of the drum: they meet where the circles cross and part where
# they cross again. ENTRY: how far the short arm is bent up, so that its end waits just there.
_far = DRUM - LEVER
_middle = math.atan2(_far.z, _far.y)
_open = math.acos((_far.length ** 2 + SHORT ** 2 - PIN_R ** 2) / (2 * _far.length * SHORT))
ENTRY, LIFT = _middle - _open, 2 * _open
LET_GO = math.atan2(LEVER.z + SHORT * math.sin(ENTRY + LIFT) - DRUM.z, LEVER.y + SHORT * math.cos(ENTRY + LIFT) - DRUM.y)


def barrel():
    """Bronze box with the spring, both lids pierced so that its coils show; great wheel in the west, ratchet in the east."""
    r = .245
    for x0, x1 in ((-.52, .36),):
        lathe("bronze", [(r - .012, x0), (r, x0), (r, x1), (r - .012, x1), (r - .012, x0)], turn=Y90, sides=64, edge=.002)
        for x in (x0, x0 + .06, -.08, x1 - .06, x1):
            lathe("gold", [(r - .002, -.010), (r + .008, -.006), (r + .010, 0), (r + .008, .006), (r - .002, .010)], (x, 0, 0), Y90, sides=64)
        for x in (x0, x1):
            petals = [[(q * math.cos(m + d), q * math.sin(m + d)) for q, d in ((.075, -.25), (.15, -.34), (.205, -.20), (.225, 0), (.205, .20), (.15, .34), (.075, .25))] for m in (pi / 3 * i for i in range(6))]
            plate("bronze", circle(r - .004, 64), .010, (x, 0, 0), Y90, holes=petals, edge=.002, rounds=1)
        spiral = []
        for i in range(97):
            t = i / 96
            a, q = 2 * pi * 6 * t, .045 + .17 * t ** 1.3
            spiral.append((x1 - .05, q * math.cos(a), q * math.sin(a)))
        sweep("steel", spiral, rect(.0035, .07), edge=0)
    rod("steel", (-SIDE_X - .16, 0, 0), (SIDE_X + .05, 0, 0), .026, 24)
    box("steel", (.09, .036, .036), (-SIDE_X - .19, 0, 0), edge=.003)
    gear("gold", 96, M, .030, (-.66, 0, 0), Y90, spokes=6, bore=.026, hub=.075, hub_surface="steel", phase=pi / 96)
    teeth = 24
    saw = [(q * math.cos(a), q * math.sin(a)) for i in range(teeth) for f, q in ((0, .165), (.08, .140)) for a in (2 * pi * (i + f) / teeth,)]
    plate("steel", saw, .020, (.50, 0, 0), Y90, holes=[circle(.030, 20)], edge=.002, rounds=1)


def second():
    rod("steel", (-SIDE_X - .04, 0, 0), (SIDE_X + .04, 0, 0), .017, 20)
    gear("steel", 12, M, .044, (.64, 0, 0), Y90, spokes=0, bore=.017, hub=.032, phase=pi / 12)
    gear("gold", 60, M, .020, (.54, 0, 0), Y90, spokes=6, bore=.017, hub=.045, hub_surface="steel")
    lathe("steel", [(.017, 0), (.030, .004), (.030, .020), (.017, .026)], (-.70, 0, 0), Y90, sides=20)


def fly():
    """Two vanes of thin bronze that beat the air, held by a spring so that they can run out softly. Outside in the west."""
    rod("steel", (-SIDE_X - .27, 0, 0), (SIDE_X + .04, 0, 0), .014, 18)
    gear("steel", 12, M, .036, (.54, 0, 0), Y90, spokes=0, bore=.014, hub=.032, phase=pi / 12)
    x = -SIDE_X - .19
    lathe("gold", [(.014, -.05), (.032, -.045), (.040, -.02), (.040, .02), (.032, .045), (.014, .05)], (x, 0, 0), Y90, sides=28)
    for s in (-1, 1):
        rod("steel", (x, 0, 0), (x, 0, s * .36), .0085, 12)
        with placed((x, 0, 0), turned(0 if s > 0 else pi)):
            vane = [(-.085, .125), (.085, .125), (.105, .30), (.0, .425), (-.105, .30)]
            plate("bronze", vane, .004, (.010, 0, 0), X90 @ turned(0, 0, 0), edge=.001, rounds=1)
            sweep("gold", [(px + .010, 0, pz) for px, pz in vane], .005, closed=True, round_=0)
            for pz in (.16, .28):
                box("steel", (.034, .018, .022), (.002, 0, pz), edge=.003, rounds=1)


def lever(k):
    """Seen from its axle: the short end reaches under the pins, the long one pulls the rod."""
    outline = [(-LONG - .022, -.012), (-LONG - .022, .012), (-LONG, .022), (-.06, .026), (-.030, .040), (.030, .040), (.06, .026), (SHORT - .10, .016), (SHORT - .012, .018), (SHORT, .008), (SHORT - .012, -.004), (SHORT - .10, -.026), (.06, -.030), (.030, -.040), (-.030, -.040), (-.06, -.026), (-LONG, -.022)]
    outline = [(y * math.cos(ENTRY) - z * math.sin(ENTRY), y * math.sin(ENTRY) + z * math.cos(ENTRY)) if y > .05 else (y, z) for y, z in outline]
    plate("steel", outline, .022, (0, 0, 0), SIDE, holes=[circle(.0185, 16)], edge=.003, rounds=1)
    lathe("gold", [(.0185, -.036), (.032, -.036), (.036, -.030), (.036, .030), (.032, .036), (.0185, .036), (.0185, -.036)], turn=Y90, sides=24)
    rod("steel", (-.022, -LONG, 0), (.022, -LONG, 0), .009, 12)


def lever_end(angle=0):
    return LEVER + V((0, -LONG * math.cos(angle), -LONG * math.sin(angle)))


def tail_end(angle=0):
    return HAMMER + V((0, -TAIL * math.cos(angle), -TAIL * math.sin(angle)))


def draw_rod():
    """Along z from its lower eye."""
    long = (tail_end() - lever_end()).length
    rod("steel", (0, 0, .05), (0, 0, long - .05), .0075, 10, edge=0)
    for z, s in ((0, 1), (long, -1)):
        for x in (-.0165, .0165):
            box("steel", (.006, .024, .085), (x, 0, z + s * .026), edge=.002, rounds=1)
        lathe("steel", [(.0075, 0), (.020, .004), (.020, .016), (.011, .030), (.0075, .032)], (0, 0, z + s * .068), None if s > 0 else turned(pi), sides=12)
    lathe("gold", [(.0075, -.045), (.016, -.036), (.018, 0), (.016, .036), (.0075, .045)], (0, 0, long * .42), sides=14)      # the turnbuckle


def hammer():
    """Seen from its axle, the head stands .03 m off the bell; the last bit it flies by itself, so that the bell sings on."""
    dy, dz = STRIKE_Y - .16 - HAMMER.y, STRIKE_Z - HAMMER.z
    path = [(0, 0, 0), (0, dy * .10, dz * .35), (0, dy * .45, dz * .75), (0, dy, dz)]
    drawn("steel", path, rect(.036, .050), lambda t: 1.0 - .35 * t, edge=.004, rounds=1)
    turn = towards((0, 1, 0))
    lathe("steel", [(0, -.150), (.060, -.150), (.070, -.138), (.070, -.105), (.056, -.090), (.050, -.05), (.056, -.030), (.056, .030), (.050, .05), (.056, .090), (.072, .105), (.074, .128), (.066, .143), (.040, .150), (0, .152)], (0, dy, dz), turn, sides=32, edge=.002)
    for y in (-.074, .074):
        lathe("gold", [(.050, -.010), (.058, -.006), (.060, 0), (.058, .006), (.050, .010)], (0, dy + y, dz), turn, sides=32)
    lathe("steel", [(.030, -.040), (.042, -.040), (.046, -.034), (.046, .034), (.042, .040), (.030, .040)], turn=Y90, sides=28)
    drawn("steel", [(0, 0, 0), (0, -TAIL * .5, .004), (0, -TAIL - .015, 0)], rect(.022, .044), lambda t: 1.0 - .3 * t, edge=.003, rounds=1)
    rod("steel", (-.022, -TAIL, 0), (.022, -TAIL, 0), .008, 12)


def hammer_seat():
    """Two arms reach out from the ring of the shutters and hold the hammers' axle; a leaf spring throws them."""
    z = shutters.Z
    for x in (-.40, .40):
        y0 = -math.sqrt(1.43 ** 2 - x * x)
        plate("steel", [(y0 + .02, z - .055), (y0 + .02, z + .045), (-1.50, z + .055), (HAMMER.y + .03, HAMMER.z + .042), (HAMMER.y - .035, HAMMER.z + .030), (HAMMER.y - .045, HAMMER.z), (HAMMER.y - .02, HAMMER.z - .042), (-1.52, z - .020)][::-1],
              .024, (x, 0, 0), SIDE, edge=.004, rounds=1)
        lathe("bronze", [(0, -.026), (.030, -.026), (.030, .026), (0, .026)], (x, HAMMER.y, HAMMER.z), Y90, sides=24, edge=.002)
        lathe("gold", [(0, 0), (.020, 0), (.012, .012), (0, .014)], (x + math.copysign(.026, x), HAMMER.y, HAMMER.z), towards((x, 0, 0)), sides=16)
    rod("steel", (-.40, HAMMER.y, HAMMER.z), (.40, HAMMER.y, HAMMER.z), .017, 18)
    beam("steel", (-.41, -1.505, z + .035), (.41, -1.505, z + .035), .030, .030)
    for x in ROWS:                                      # the springs press on the shank from the south
        leaf = [(x, -1.505, z + .05), (x, -1.545, z + .16), (x, -1.565, z + .28), (x, -1.535, z + .40)]
        drawn("steel", leaf, rect(.030, .007), lambda t: 1.0 - .3 * t)


def tied():
    """State felted: the hammers are bound to their arms with rope and one is wrapped in leather."""
    dy, dz = STRIKE_Y - .16 - HAMMER.y, STRIKE_Z - HAMMER.z
    for x in ROWS:
        p = V((x, HAMMER.y - .125, HAMMER.z + dz * .70))
        for k in range(4):
            sweep("rope", [V((x + .037 * math.cos(t), HAMMER.y + dy * .40 + .040 * math.sin(t) - .118, HAMMER.z + dz * .62 + k * .021 + .008 * math.sin(t))) for t in (2 * pi * i / 18 for i in range(18))], .0105, closed=True, round_=0)
        end = V((math.copysign(.40, x), HAMMER.y + .03, HAMMER.z + .02))
        start = V((x, HAMMER.y + dy * .40 - .155, HAMMER.z + dz * .65))
        for off in (-.012, .012):
            sweep("rope", [start + V((0, 0, off)), start.lerp(end, .5) + V((0, -.030, -.03 + off)), end + V((0, -.05, off))], .0095, round_=0)
        for k in range(3):
            sweep("rope", [end + V((.026 * math.cos(t), (k - 1) * .021 + -.02, .058 * math.sin(t) - .01)) for t in (2 * pi * i / 18 for i in range(18))], .0095, closed=True, round_=0)


def shutter_shaft():
    """The wheel of 48 on the barrel, a claw, two bevel wheels and the slim shaft up to the ring. It stands behind in the west."""
    x, y = SHUT.x, SHUT.y
    z = STAND.z
    rod("steel", (-.60, y, z), (x + .06, y, z), .016, 18)
    gear("steel", 48, M, .024, (STAND.x, y, z), Y90, spokes=6, bore=.016, hub=.04, phase=0)
    for s in (0, 1):                                    # the claw
        lathe("gold", [(.016, 0), (.036, 0), (.036, .022), (.016, .022), (.016, 0)], (-.715 - s * .024, y, z), turned(0, -pi / 2), sides=20)
    plate("iron_forged", [(-.10, -.16), (-.02, -.05), (.05, -.05), (.05, .05), (-.05, .05), (-.16, -.06), (-.16, -.16)][::-1], .024, (-SIDE_X, y, z), SIDE, edge=.003, rounds=1)
    boss(V((0, y, z)), -SIDE_X, .042)
    for turn in (turned(0, -pi / 2), Matrix()):         # bevel wheels
        with placed((x, y, z), turn):
            gear("gold", 12, .010, .020, (0, 0, .062 if turn != Matrix() else .062), spokes=0, bore=.013, hub=.030)
            lathe("gold", [(.013, .030), (.030, .030), (.052, .056), (.013, .056)], sides=24)
    rod("steel", (x, y, z + .03), (x, y, shutters.Z + .09), .014, 14, edge=0)
    gear("gold", shutters.PIN_T, shutters.M, .024, (x, y, shutters.Z + .036), turned(0, 0, shutters.SHAFT), spokes=0, bore=.013, hub=.055, phase=pi / 12)
    for h in (2.95, 3.80):
        lathe("steel", [(.014, -.03), (.024, -.024), (.026, 0), (.024, .024), (.014, .03)], (x, y, h), sides=16)
    # a slim stay from the frame's stretcher holds the shaft half way
    a, b = V((-SIDE_X, .12, BASE + tip(CLEAR, SPRING) - .03)), V((x + .016, y - .016, 2.95))
    sweep("iron_forged", [a, a.lerp(b, .35) + V((0, 0, .07)), a.lerp(b, .75) + V((0, 0, .03)), b], .011, round_=1)


def lamp():
    """A small lantern on the east frame, for whoever winds the spring."""
    p = V((SIDE_X + .02, -.62, 2.20))
    arm = [p + V((0, .12, -.18)), p + V((.06, .06, .02)), p + V((.13, 0, .12)), p + V((.20, -.02, .10)), p + V((.215, -.02, .04))]
    sweep("iron_forged", arm, .009, round_=1)
    c = p + V((.215, -.02, .0))
    with placed(c):
        lathe("iron_forged", [(0, .035), (.012, .030), (.075, -.025), (.080, -.035), (0, -.035)], sides=6)
        lathe("iron_forged", [(0, -.235), (.066, -.235), (.070, -.225), (.066, -.215), (0, -.215)], sides=6)
        for i in range(6):
            a = i * pi / 3
            rod("iron_forged", (.062 * math.cos(a), .062 * math.sin(a), -.22), (.066 * math.cos(a), .066 * math.sin(a), -.03), .0045, 8, edge=0)
        lathe("glass_gold", [(.050, -.215), (.054, -.035)], sides=6)
        lathe("fire", [(0, -.20), (.016, -.185), (.018, -.15), (.008, -.10), (0, -.08)], sides=10)
        mark("light_2", (.0, 0, -.13))


def moving_parts(name="", turns=False, **extras):
    """All that turns and strikes, at rest or, with `turns`, in motion."""
    for what, place, build, ratio in (("drum", DRUM, drum, -1 / TURN), ("barrel", BARREL, barrel, 1 / TURN / 4), ("second_axle", SECOND, second, 8 / TURN), ("fly", FLY, fly, -40 / TURN)):
        with moving(what + name, place, **extras, **(dict(spin="x", ratio=ratio) if turns else {})):
            build()
    lean = tail_end() - lever_end()
    for k, x in enumerate(ROWS):
        off = V((x, 0, 0))
        more = dict(row=k) if turns else {}
        with moving(f"lever_{k + 1}{name}", LEVER + off, **extras, **more):
            lever(k)
        with moving(f"draw_rod_{k + 1}{name}", lever_end() + off, turned(math.atan2(-lean.y, lean.z)), **extras, **more):
            draw_rod()
        with moving(f"hammer_{k + 1}{name}", HAMMER + off, **extras, **more):
            hammer()


@slim()
def make():
    stage()
    frames()
    hammer_seat()
    shutter_shaft()
    lamp()
    moving_parts(state="ready felted")
