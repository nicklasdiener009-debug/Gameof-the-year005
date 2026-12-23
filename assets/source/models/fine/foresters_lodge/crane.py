"""The slewing crane, the program wheel that moves it, and the rack of trunks.

The worm on the drive shaft (body.py) turns the wheel once in 24 turns. A track of two iron ribs lies on the wheel: in it
runs the roller of the slewing lever, whose toothed sector turns the foot of the mast. A second track on a disc
below moves the hoisting lever. Its end pulls the ropes away from the foot of the mast; two falls run through it, so
the trunk rises four times as far. The rope goes up inside the hollow foot, through the mast, along the jib to the tongs.
The rack: trunks roll by themselves to a catch. When the crane has lifted the front one, the saddle it lay in rises and
rocks the catch, which lets one trunk pass and holds the others.
"""
from contextlib import contextmanager

from foresters_lodge.common import *

X, Y = m.MAST
JIB, TIP, TAIL = 2.950, m.REACH + .10, .62             # height of the jib, how far it reaches from the mast
TOPS = 5.28                                             # head of the mast
FOOT, NECK, STEP = .960, 2.200, 2.260                   # lower and upper bearing, where the oak begins
GAP = .070                                              # between the two halves of the mast and of the jib
LEGS = (22, 141, 262)                                   # directions of the three legs
DISC = .860                                             # height of the lower disc
SHEAVE = .085
LONG = .960                                             # half a trunk with room on both sides
RX, RY = (.62, 4.14), Y - m.REACH                       # the rack


def make():
    trestle()
    mast()
    jib()
    tongs()
    wheel()
    levers()
    ropes()
    rack()
    store()
    calm()


# ------------------------------------------------------------------------------------------------ mast and jib

def trestle():
    """Three curved legs of oak carry two iron rings, in which the foot of the mast turns."""
    lathe("stone_cut", [(0, 0), (.70, 0), (.70, .10), (.685, .118), (.60, .125), (0, .125)], (X, Y, 0), sides=40, edge=.006, sharp=20)
    for a in LEGS:
        with placed((X, Y, 0), turned(0, 0, math.radians(a))):
            line = [(.500 - .385 * (1 - math.cos(t)), 0, 1.05 + (NECK - 1.05) * math.sin(t)) for t in (pi / 2 * .93 * i / 9 for i in range(10))]
            stack("stone_cut", [(0, .12), (0, .20), (.016, .225)], .22, .22, (.50, 0, 0), rounds=1)
            sweep("oak", [(.50, 0, .225), (.50, 0, .60)] + line, rect(.095, .120), edge=.007, rounds=1)
            shoe(.50, 0, .120, .095, .226, .11, .006)
            # iron arms from the leg to both rings
            sweep("iron_forged", bent([(.46, 0, FOOT - .28), (.40, 0, FOOT - .02), (.105, 0, FOOT - .02)], .12, 6), rect(.045, .022), edge=.003)
            timber("iron_forged", (.455, 0, FOOT + .012), (.105, 0, FOOT + .012), .050, .020, 0, edge=.003)
            bolt((.40, 0, FOOT + .022), None, .018)
            plate("iron_forged", [(-.05, -.11), (.05, -.11), (.05, .05), (0, .09), (-.05, .05)], .008, (.175, 0, NECK - .055), SIDE, edge=.002)
            for z in (-.10, -.03):
                rivet((.180, 0, NECK - .03 + z), towards((1, 0, 0)), .012)
    for z, r in ((FOOT, .108), (NECK, .175)):
        lathe("iron_forged", [(.088, -.045), (r, -.045), (r + .004, -.040), (r + .004, .040), (r, .045), (.088, .045), (.088, -.045)], (X, Y, z), sides=40, edge=.002)
        lathe("bronze", [(.0765, -.050), (.096, -.050), (.096, .050), (.0765, .050), (.0765, -.050)], (X, Y, z), sides=36)


def mast():
    with own("crane"):
        lathe("iron_forged", [(.052, FOOT - .055), (.098, FOOT - .055), (.098, FOOT - .051), (.076, FOOT - .051), (.076, NECK + .051), (.140, NECK + .052), (.150, NECK + .058), (.150, STEP), (.052, STEP), (.052, FOOT - .055)], sides=40)
        teeth = 24
        gear("iron_forged", teeth, 2 * m.PINION / teeth, .034, (0, 0, 1.600), spokes=0, bore=.074, hub=.100, phase=m.angle(m.MAST, m.SLEW) - m.slew(0) + pi / teeth)
        for s in (-1, 1):                                   # two halves, the rope runs between them
            y = s * (GAP / 2 + .045)
            timber("oak", (0, y, STEP), (0, y, TOPS), .170, .090, .014, .14)
            plate("iron_forged", [(-.087, 0), (.087, 0), (.087, .20), (.045, .235), (0, .31), (-.045, .235), (-.087, .20)], .008, (0, s * (GAP / 2 + .094), STEP), X90, edge=.002)
            for x, z in ((-.05, .06), (.05, .06), (-.05, .16), (.05, .16), (0, .25)):
                bolt((x, s * (GAP / 2 + .098), STEP + z), towards((0, s, 0)), .020)
        for z in (STEP + .45, 3.60, 4.55, TOPS - .10):      # blocks between the halves
            low = z < 3.2                                   # there the rope runs in the middle
            box("oak", (.050 if low else .120, GAP - .001, .10), (.058 if low else 0, 0, z), edge=.004, rounds=1)
            for s in (-1, 1):
                bolt((.055 if z < 3.2 else 0, s * (GAP / 2 + .090), z), towards((0, s, 0)), .022)
        # head: an iron cap with rings for the rods and a turned point
        plate("iron_forged", rect(.200, .276), .014, (0, 0, TOPS + .007), edge=.003)
        band(.170, GAP + .180, .060, (0, 0, TOPS - .040), .008)
        lathe("bronze", [(.055, 0), (.058, .012), (.036, .030), (.024, .060), (.030, .080), (.048, .105), (.050, .130), (.034, .165), (.014, .215), (.0, .300)], (0, 0, TOPS + .014), sides=24)


def jib():
    with moving_on("crane"):
        for s in (-1, 1):                                   # two beams on both sides of the mast, slimmer to the front
            y = s * (GAP / 2 + .118)
            plate("oak", [(TAIL, -.055), (TAIL, .055), (TAIL - .02, .062), (-.35, .070), (-TIP, .048), (-TIP - .03, .030), (-TIP - .03, -.020), (-TIP, -.045), (-.35, -.070), (TAIL - .02, -.062)][::-1], .056, (0, y, JIB), X90, edge=.006, rounds=1, grain=0)
            # curved braces
            line = [(-.060 - 1.02 * (1 - math.cos(t)), y, STEP + .06 + (JIB - .10 - STEP - .06) * math.sin(t)) for t in (pi / 2 * i / 12 for i in range(13))]
            sweep("oak", line, rect(.050, .075), edge=.005, rounds=1)
            bolt((0, s * (GAP / 2 + .146), JIB), towards((0, s, 0)), .034)
            for x, z in ((-1.02, JIB - .085), (-.070, STEP + .13)):
                peg((x, s * (GAP / 2 + .143), z), (0, s, 0), .012)
        for x in (-1.55, -2.18):                            # blocks and bolts that keep the beams apart
            box("oak", (.090, GAP + .180, .070), (x, 0, JIB), edge=.004, rounds=1)
            for s in (-1, 1):
                bolt((x, s * (GAP / 2 + .146), JIB), towards((0, s, 0)), .018)
        # wheels for the rope: over the foot of the mast and at the end
        for x in (-SHEAVE - .006, -m.REACH + SHEAVE + .006):
            z = JIB + .025
            lathe("bronze", [(.012, -.020), (SHEAVE + .012, -.020), (SHEAVE + .012, -.014), (SHEAVE - .003, -.005), (SHEAVE - .003, .005), (SHEAVE + .012, .014), (SHEAVE + .012, .020), (.012, .020)], (x, 0, z), X90, sides=36)
            rod("steel", (x, -GAP / 2 - .160, z), (x, GAP / 2 + .160, z), .012, 14)
        # the rope that stands still to the eye: up the mast and along the jib
        z = JIB + .025
        w = SHEAVE + .006
        a, b = -w, -m.REACH + w
        up = [(0, 0, FOOT - .08), (0, 0, z)] + [(a + w * math.cos(t), 0, z + w * math.sin(t)) for t in (pi / 2 * i / 6 for i in range(1, 7))]
        up += [(b - w * math.sin(t), 0, z + w * math.cos(t)) for t in (pi / 2 * i / 6 for i in range(7))]
        up += [(-m.REACH, 0, m.HEAD - .10)]
        sweep("leather", up, .0105, round_=0)
        # rods from the head of the mast
        for s in (-1, 1):
            y = s * .118
            for x, far in ((-m.REACH + .28, 1), (TAIL - .08, 0)):
                a, b = V((0, y, TOPS - .030)), V((x, s * (GAP / 2 + .118), JIB + .060))
                d = (b - a).normalized()
                rod("iron_forged", a, b, .0095, 10)
                mid = a.lerp(b, .5)
                lathe("iron_forged", [(.009, -.07), (.017, -.065), (.017, .065), (.009, .07)], mid, towards(d), sides=6, edge=.002)
                plate("iron_forged", hull([(0, 0, .020), (0, .055, .012)], 6), .012, b - V((0, 0, .020)), X90, edge=.002)
        rod("iron_forged", (0, -.160, TOPS - .030), (0, .160, TOPS - .030), .013, 12)
        # iron at the tip, a stone in chains of iron at the tail
        for s in (-1, 1):
            plate("iron_forged", rect(.16, .100), .006, (-TIP + .10, s * (GAP / 2 + .149), JIB + .002), X90, edge=.002)
            for x in (-.05, .05):
                nail((-TIP + .10 + x, s * (GAP / 2 + .152), JIB), (0, s, 0), .016)
        x = TAIL - .135
        box("stone_cut", (.21, .20, .34), (x, 0, JIB - .285), edge=.012)
        for t in (-1, 1):
            for s in (-1, 1):
                sweep("iron_forged", [(x + t * .055, s * .107, JIB - .46), (x + t * .055, s * .107, JIB - .10), (x + t * .055, s * .126, JIB + .066)], rect(.028, .009), edge=.0015)
            box("iron_forged", (.028, .222, .009), (x + t * .055, 0, JIB - .4595), edge=.0015)


@contextmanager
def moving_on(name):
    """More for a node that has begun already."""
    with placed(kit.nodes[name][0].translation, kit.nodes[name][0].to_3x3().to_4x4()):
        kit._state["node"] = name
        try:
            yield
        finally:
            kit._state["node"] = ""


def tongs():
    """A ring, a swivel and two crossed arms, whose points bite the trunk below its middle."""
    with own("tongs"):
        top = m.HOOK
        sweep("iron_forged", [(0, .030 * math.cos(t), top - .030 + .036 * math.sin(t)) for t in (2 * pi * i / 18 for i in range(18))], .0075, closed=True, round_=1)
        lathe("iron_forged", [(0, top - .150), (.020, top - .150), (.024, top - .135), (.016, top - .105), (.016, top - .085), (.028, top - .078), (.028, top - .062), (0, top - .058)], sides=16)
        # bow with a slot in which the upper ends of the arms slide
        z = m.TONGS + .150
        for s in (-1, 1):
            plate("iron_forged", hull([(-.105, z - .020, .024), (0, z + .005, .034), (.105, z - .020, .024)], 8), .007, (s * .026, 0, 0), SIDE,
                  edge=.002)
            plate("iron_forged", hull([(0, z, .020), (0, m.TONGS, .018)], 8), .007, (s * .026, 0, 0), SIDE, edge=.002)
        rod("steel", (-.040, 0, m.TONGS), (.040, 0, m.TONGS), .012, 14)
        for s in (-1, 1):
            lathe("iron_forged", [(0, 0), (.020, 0), (.018, .010), (0, .012)], (s * .030, 0, m.TONGS), towards((s, 0, 0)), sides=12)
    for name, s in (("tong_north", 1), ("tong_south", -1)):
        with own(name):                                     # hangs from the pivot; shut when its point lies on the bark
            x = s * .0095
            line = bent([(x, -s * .085, .150), (x, s * .010, 0), (x, s * .245, -.140), (x, s * .225, -.300), (x, s * .152, -.352)], .10, 7)
            drawn("iron_forged", line, rect(.034, .016), lambda t: 1.15 if t < .5 else 1.15 - .8 * (t - .5))
            plate("iron_forged", circle(.030, 20), .016, (x, 0, 0), SIDE, edge=.002)
            rod("steel", (-.024, -s * .080, .143), (.024, -s * .080, .143), .009, 10)


# ------------------------------------------------------------------------------------------------ the program wheel

def wheel():
    x, y = m.WHEEL
    teeth = 48
    module = 2 * m.PITCH / teeth
    # At the start a thread of the worm stands in the middle of the wheel's southern side, so a gap has to be there.
    with moving("program_wheel", (x, y, 0), spin="z", ratio=round(1 / m.ROUND, 10)):
        gear("bronze", teeth, module, .050, (0, 0, SHAFT), spokes=6, bore=.030, hub=.085, rim=.050, phase=-pi / 2 + pi / teeth)
        lathe("iron_forged", [(0, .150), (.018, .150), (.030, .170), (.030, 1.600), (0, 1.600)], sides=24, edge=.003)
        plate("iron_forged", circle(.478, 72), .012, (0, 0, SHAFT + .040), holes=[circle(.120, 32)], edge=.002)
        plate("iron_forged", circle(.478, 72), .014, (0, 0, DISC), holes=[circle(.030, 24)], edge=.002)
        lathe("iron_forged", [(.029, DISC - .035), (.070, DISC - .035), (.070, DISC + .030), (.029, DISC + .030), (.029, DISC - .035)], sides=28, edge=.002)
        for where, z, high in ((m.roller, SHAFT + .046, .030), (m.roller2, DISC + .007, .030)):
            line = [V(p) for p in m.track(where, 240)]
            for s in (-1, 1):                               # two ribs, the roller runs between them
                out = []
                for i, p in enumerate(line):
                    d = (line[(i + 1) % len(line)] - line[i - 1]).normalized()
                    q = p + V((-d.y, d.x)) * s * .0225
                    out.append((q.x, q.y, z + high / 2))
                coarse(sweep("iron_forged", out, rect(.009, high), closed=True))
        for k in range(12):
            a = pi / 6 * k + .13
            rivet((.462 * math.cos(a), .462 * math.sin(a), SHAFT + .046), None, .010)
    # footstep and a bridge with the upper bearing
    stack("stone_cut", [(0, 0), (0, .09), (.016, .115)], .34, .34, (x, y, 0), rounds=1)
    lathe("iron_forged", [(0, .114), (.070, .114), (.070, .128), (.046, .140), (.046, .178), (.032, .182), (.032, .168), (0, .168)], (x, y, 0), sides=28)
    for s in (-1, 1):
        px = x + s * .60
        stack("stone_cut", [(0, 0), (0, .06), (.012, .085)], .20, .20, (px, y, 0), rounds=1)
        timber("oak", (px, y, .085), (px, y, 1.200), .085, .085, .010, .10)
        shoe(px, y, .085, .085, .086, .08, .005)
        brace((px - s * .0425, y, 1.145), (-s, 0), .30, .26, .050, .055)
    tie("oak", (x - .68, y, 1.200), (x + .68, y, 1.200), .085, .110)
    lathe("bronze", [(.0305, 1.140), (.052, 1.140), (.052, 1.262), (.070, 1.264), (.070, 1.274), (.0305, 1.274), (.0305, 1.140)], (x, y, 0), sides=28)


def levers():
    # slewing: a forged lever with a roller below its end and the toothed sector on the other side
    z = SHAFT + .100
    to_mast = m.angle(m.SLEW, m.MAST)
    with own("slew_lever"):
        a = m.ARM_AT
        end = (m.ARM * math.cos(a), m.ARM * math.sin(a))
        half, n = 34, 64
        module = 2 * m.SECTOR / n
        r = m.SECTOR
        # teeth over 68 degrees; seen from the lever's middle place, a gap faces the mast when the mast shows a tooth
        side = to_mast
        # the pinion has turned by 45 degrees from the crane's start to the middle place
        k0 = (pi / 4) / (2 * pi / 24) + .5
        off = (k0 - math.floor(k0)) * (2 * pi / n) + pi / n
        flank = ((-.62, r - 1.25 * module), (-.50, r - .3 * module), (-.36, r + .45 * module), (-.22, r + module), (.22, r + module), (.36, r + .45 * module), (.50, r - .3 * module), (.62, r - 1.25 * module))
        arc = [(q * math.cos(b), q * math.sin(b)) for i in range(-6, 6) for f, q in flank for b in (side + off + 2 * pi * i / n + pi / n * f,)]
        first, last = side + off - 6.7 * 2 * pi / n, side + off + 5.7 * 2 * pi / n
        inner = [((r - .058) * math.cos(b), (r - .058) * math.sin(b)) for b in (last + (first - last) * i / 14 for i in range(15))]
        plate("iron_forged", arc + inner, .026, (0, 0, z), edge=.0015, rounds=1)
        for b in (first + .06, (first + last) / 2, last - .06):
            timber("iron_forged", (.03 * math.cos(b), .03 * math.sin(b), z), ((r - .05) * math.cos(b), (r - .05) * math.sin(b), z), .016, .030, 0, edge=.003)
        arm_(end, z)
        lathe("iron_forged", [(.021, z - .050), (.044, z - .050), (.048, z - .045), (.048, z + .036), (.044, z + .040), (.021, z + .040), (.021, z - .050)], sides=28)
        follower(end, z, SHAFT + .050)
    pivot(m.SLEW, 1.475, z + .050)
    # hoisting: roller on the lower disc, on the long arm a wheel for each fall of the rope
    with own("hoist_lever"):
        end = (m.ARM2 * math.cos(m.TURN2), m.ARM2 * math.sin(m.TURN2))
        lift_ = .045
        arm_(end, lift_)
        arm_((m.PULL, 0), lift_)
        lathe("iron_forged", [(.021, -.020), (.044, -.020), (.048, -.015), (.048, .080), (.044, .085), (.021, .085), (.021, -.020)], sides=28)
        follower(end, lift_, DISC + .010 - m.LEVER2)
        for h in (-.020, .020):
            lathe("bronze", [(.010, h - .010), (.045, h - .010), (.045, h - .007), (.036, h - .002), (.036, h + .002), (.045, h + .007), (.045, h + .010), (.010, h + .010)], (m.PULL, 0, 0), sides=24)
        rod("steel", (m.PULL, 0, -.040), (m.PULL, 0, .070), .0105, 14)
        plate("iron_forged", hull([(m.PULL, 0, .024), (m.PULL - .10, 0, .018)], 8), .008, (0, 0, -.036), edge=.002)
        sweep("iron_forged", bent([(m.PULL - .085, 0, -.036), (m.PULL - .105, 0, -.036), (m.PULL - .105, 0, .045)], .012, 3), rect(.030, .009), edge=.0015)
    pivot(m.HOIST, m.LEVER2 - .024, m.LEVER2 + .092)


def arm_(end, z):
    """A forged arm from the pivot, drawn slimmer to its end."""
    d = V((*end, 0))
    long, a = d.length, math.atan2(end[1], end[0])
    with placed((0, 0, z), turned(0, 0, a)):
        shape = [(0, -.032), (long * .5, -.021), (long, -.017), (long, .017), (long * .5, .021), (0, .032)]
        plate("iron_forged", shape, .024, edge=.004)
        plate("iron_forged", circle(.030, 24), .026, (long, 0, 0), edge=.003)


def follower(end, z, low):
    rod("steel", (*end, low + .004), (*end, z + .026), .010, 14)
    lathe("bronze", [(.0105, low), (.0165, low), (.0175, low + .003), (.0175, low + .024), (.0165, low + .027), (.0105, low + .027)], (*end, 0), sides=20)
    lathe("iron_forged", [(0, .012), (.017, .012), (.015, .022), (0, .024)], (*end, z), sides=12)


def pivot(place, z, top):
    """A post with the bolt round which a lever turns."""
    x, y = place
    stack("stone_cut", [(0, 0), (0, .07), (.014, .095)], .22, .22, (x, y, 0), rounds=1)
    timber("oak", (x, y, .095), (x, y, z - .012), .095, .095, .012, .09)
    shoe(x, y, .095, .095, .096, .09, .006)
    plate("iron_forged", rect(.125, .125), .012, (x, y, z - .006), edge=.003)
    rod("steel", (x, y, z - .05), (x, y, top), .020, 18)
    lathe("iron_forged", [(0, 0), (.034, 0), (.034, .010), (.020, .018), (0, .019)], (x, y, top), sides=16)


def ropes():
    for name in ("rope_fast", "rope_mast"):
        with own(name):
            long = m.place(name)[1]
            for x in (-.020, .020):                         # its two falls, one above the other
                turn = m.place(name)[0].to_3x3().inverted() @ V((0, 0, 1))
                cord(turn * x, V((0, 0, long)) + turn * x, .0095, 7)
    with own("hoist_rope"):
        cord((0, 0, 0), (0, 0, m.place("hoist_rope")[1]), .0105, 8)
    # where the ropes are fast: a bolt in the leg; below the mast the wheel that turns them up
    ax, ay = m.ANCHOR
    sweep("iron_forged", [(ax + .018 * math.cos(t), ay + .018 * math.sin(t), m.LEVER2) for t in (2 * pi * i / 14 for i in range(14))], .006, closed=True, round_=0)
    lathe("bronze", [(.010, -.034), (.052, -.034), (.052, -.030), (.040, -.022), (.052, -.014), (.052, -.006), (.040, 0), (.052, .006), (.052, .014), (.040, .022), (.052, .030), (.052, .034), (.010, .034)], (X, Y, m.LEVER2 - .060), X90, sides=28)
    for s in (-1, 1):
        plate("iron_forged", hull([(0, m.LEVER2 - .060, .024), (0, FOOT - .040, .018)], 8), .010, (X, Y + s * .046, 0), X90, edge=.002)
    rod("steel", (X, Y - .056, m.LEVER2 - .060), (X, Y + .056, m.LEVER2 - .060), .0105, 12)


# ------------------------------------------------------------------------------------------------ the rack

def rail_top(x):
    return m.lies(x) - m.THICK * math.sqrt(1 + m.FALL ** 2)


def rack():
    x0, x1 = RX
    for s in (-1, 1):
        y = RY + s * .52
        a, b = (x0, y, rail_top(x0)), (3.70, y, rail_top(3.70))
        timber("oak", (x0, y, a[2] - .068), (3.70, y, b[2] - .068), .085, .120, .011, .10)
        timber("iron_forged", (x0, y, a[2] - .004), (3.70, y, b[2] - .004), .036, .008, 0, edge=.0015)
        for x in (.70, 1.72, 2.72, 3.62):
            z = rail_top(x) - .128
            stack("stone_cut", [(0, 0), (0, .06), (.012, .085)], .21, .21, (x, y, 0), rounds=1)
            timber("oak", (x, y, .085), (x, y, z), .090, .090, .010, .07)
            shoe(x, y, .090, .090, .086, .08, .005)
        for u, w in ((.70, 1.72), (1.72, 2.72), (2.72, 3.62)):
            for p, q in ((u, 1), (w, -1)):
                brace((p + q * .045, y, rail_top(p) - .130), (q, 0), .42, .36, .050, .050)
        # a high stake at the end keeps the trunk from rolling on
        timber("oak", (4.150, y, .02), (4.150, y, 1.30), .070, .070, .010, .08)
        plate("iron_forged", [(-.03, 0), (.03, 0), (.03, .22), (0, .27), (-.03, .22)], .008, (4.112, y, .86), SIDE, edge=.002)
        timber("oak", (3.62, y, .30), (4.150, y, .30), .060, .080, .008, .06)
    for x in (.70, 1.72, 2.72, 3.62):
        timber("oak", (x, RY - .475, .34), (x, RY + .475, .34), .065, .085, .009, .07)
    # the saddle: two forged arms on a shaft, a hollow for the trunk at one end, a weight at the other
    with own("saddle"):
        far, low = X - 3.560, m.PICK - m.THICK - m.SADDLE
        for s in (-1, 1):
            y = s * .30
            hollow = [(far + .175 * math.sin(t), low + .175 - .175 * math.cos(t)) for t in (-.85 + 1.70 * i / 12 for i in range(13))]
            shape = hollow + [(far + .155, low + .030), (far + .10, low - .025), (far - .02, low - .045), (.0, -.032), (-.22, -.024), (-.22, .024), (.0, .034), (far - .16, low + .012)]
            plate("iron_forged", shape[::-1] if area(shape) < 0 else shape, .030, (0, y, 0), X90, edge=.004)
        rod("iron_forged", (0, -.40, 0), (0, .40, 0), .018, 16)
        lathe("iron_forged", [(0, -.32), (.050, -.32), (.056, -.314), (.056, .314), (.050, .32), (0, .32)], (-.215, 0, 0), X90, sides=24)
        for s in (-1, 1):
            tube("iron_forged", (0, s * .30 - .026, 0), (0, s * .30 + .026, 0), .034, .017, 20)
    for s in (-1, 1):
        pillow(3.560, RY + s * .385, m.SADDLE, (0, 1, 0), 0, .019, .060)
    # the catch: an anchor with two horns, as in a clock
    with own("catch"):
        top = rail_top(m.FIRST) - m.CATCH
        for s in (-1, 1):
            y = s * .30
            front = [(.0, -.026), (.120, .004), (.185, top + .020), (.182, top + .100), (.166, top + .112), (.150, top + .030), (.100, .052), (0, .030)]
            back = [(0, .030), (-.110, .030), (-.166, top - .080), (-.168, top + .010), (-.178, top + .012), (-.190, top - .080), (-.130, -.012), (0, -.026)]
            for shape in (front, back):
                plate("iron_forged", shape if area(shape) > 0 else shape[::-1], .022, (0, y, 0), X90, edge=.003)
            tube("iron_forged", (0, y - .020, 0), (0, y + .020, 0), .032, .015, 20)
        rod("iron_forged", (0, -.40, 0), (0, .40, 0), .016, 16)
    for s in (-1, 1):
        pillow(m.FIRST - .005, RY + s * .385, m.CATCH, (0, 1, 0), 0, .017, .060)


def store():
    """The dry store at the upper end of the rack: boards, a low roof of straw, leather before its opening. Trunks come from there."""
    x0, x1, y0, y1 = .430, .985, RY - LONG - .02, RY + LONG - .10
    high = 1.440
    posts = [(x, y) for x in (x0 + .045, x1 - .045) for y in (y0 + .045, y1 - .045)]
    for x, y in posts:
        stack("stone_cut", [(0, 0), (0, .06), (.012, .085)], .19, .19, (x, y, 0), rounds=1)
        timber("oak", (x, y, .085), (x, y, high), .085, .085, .010, .08)
    for x in (x0 + .045, x1 - .045):
        timber("oak", (x, y0 - .10, high + .045), (x, y1 + .10, high + .045), .085, .100, .010, .08)
    for y in (y0 + .045, y1 - .045):
        timber("oak", (x0 - .04, y, high + .030), (x1 + .04, y, high + .030), .070, .070, .009, .05)
    boards([(-(y1 - y0) / 2, .10), ((y1 - y0) / 2, .10), ((y1 - y0) / 2, high), (-(y1 - y0) / 2, high)], at((x0 - .002, (y0 + y1) / 2, 0), turned(0, 0, -pi / 2) @ X90), .026, .19)
    mid, ridge = (x0 + x1) / 2, high + .44
    for y, face in ((y0 - .002, 0), (y1 + .002, pi)):
        half = (x1 - x0) / 2
        boards([(-half, .10), (half, .10), (half, high + .02), (0, high + .36), (-half, high + .02)], at((mid, y, 0), turned(0, 0, face) @ X90), .026, .17, seed=int(y * 10) + 40)
    # below the rails boards, above them leather
    low = rail_top(x1) - .14
    boards([(-(y1 - y0) / 2 + .09, .10), ((y1 - y0) / 2 - .09, .10), ((y1 - y0) / 2 - .09, low), (-(y1 - y0) / 2 + .09, low)], at((x1 - .030, (y0 + y1) / 2, 0), turned(0, 0, pi / 2) @ X90), .024, .19, seed=8)
    n = 12
    wide = (y1 - y0 - .19) / n
    for i in range(n):
        y = y0 + .095 + wide * (i + .5)
        end = rail_top(x1) + .015 + dice().uniform(0, .03)
        path = [(x1 - .016 + .008 * (i % 2) + .010 * math.sin(3 * t + i), y + dice().uniform(-.004, .004), high - (high - end) * t) for t in (q / 5 for q in range(6))]
        sweep("leather", path, rect(.006, wide * .95), edge=0)
    timber("oak", (x1 + .012, y0 + .02, high - .005), (x1 + .012, y1 - .02, high - .005), .024, .060, .006, .05)
    with placed((mid, (y0 + y1) / 2, 0), turned(0, 0, pi / 2)):
        thatch(y1 - y0, x1 - x0, high + .10, 46, .16, .09, .11, 0, grid=.17, seed=6, ridge=False)
        z = high + .10 + (x1 - x0) / 2 * math.tan(math.radians(46)) + .11 / math.cos(math.radians(46))
        for s in (-1, 1):                                   # hazel rods hold the straw
            for q in (.10, .27):
                h = z - q * math.tan(math.radians(46)) + .010
                sweep("bark", [(-(y1 - y0) / 2 - .06 + (y1 - y0 + .12) * i / 8, s * q, h) for i in range(9)], .008, round_=0)
