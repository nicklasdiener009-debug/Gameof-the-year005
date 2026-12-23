"""The gateway of the portcullis: 4 m wide, .6 m deep, 5 m high, the way through 2 m wide and 3 m high.

Two piers of dressed stone, each with a tall pointed slot in which a counterweight runs, and over the way a pointed arch
whose field stays open: behind slim tracery of steel one sees the clockwork and the raised grates. The arch begins at the
lintel (z 3.00), so gate and screen read as one great pointed window. The piers end flat at x -2 and 2, their stones as
high as those of the walls beside them. South and north are alike but for the slots.

From south to north: facing (-.300 to -.205), front grate (-.15), back grate (-.045), clockwork (.05 to .20), facing.
Below the lintel the grates run in a groove .12 deep in the piers.
"""
from parts.shared import *

WAY, LINTEL = 2.0, 3.0
FACE, PROUD = .275, .300                    # plain face of the stones, plinth and mouldings
SHARP = .90
RING = .150
COPE = 4.80
SLOT_X, SLOT_W, SLOT_LOW, SLOT_SPRING = 1.51, .30, 1.00, 4.42
GROOVE = 1.12
EDGE = 1.108                                # up to here the edge of the way is cut back for a slim shaft
ROOM = .205                                 # half the depth of the room for the clockwork
COURSES = [.55, .86, 1.17, 1.48, 1.79, 2.10, 2.41, 2.72, 3.03, 3.34, 3.65, 3.96, 4.27]


def arch_x(z, more=0.0):
    """Half the width of the great arch at height z, `more` further out."""
    if z <= LINTEL:
        return WAY / 2 + more
    r = WAY * SHARP + more
    left = r * r - (z - LINTEL) ** 2
    return max(0, math.sqrt(left) - (WAY * SHARP - WAY / 2)) if left > 0 else 0


def course(x0, x1, z0, z1, y0, y1, surface="stone_cut"):
    box(surface, (x1 - x0 - .004, y1 - y0, z1 - z0 - .004), ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2), edge=.007, rounds=1, grain=0)


def pier():
    """The eastern one; the other is its mirror."""
    # plinth: a block, a hollow and a roll, on both faces and into the way flush
    deep, near = -.182, -.098                           # the slot through the plinth in which the front grate runs
    course(1.0, 1.10, 0, .30, -PROUD, deep)
    course(1.0, 1.10, 0, .30, near, .30)
    course(1.10, 1.5, 0, .30, -PROUD, .30)
    course(1.5, 2.0, 0, .30, -PROUD, .30)
    profile = [(-.29, .30), (0, .30), (0, .400), (-.004, .412)] + [(-.025 + .021 * math.cos(t), .432 + .021 * math.sin(t)) for t in (pi / 2 * (i / 4 - .5) for i in range(5))] + [(-.022, .470), (-.020, .490), (-.025, .55), (-.29, .55)]
    lip = [(max(o, -PROUD - deep), z) for o, z in profile]
    for x0, x1, shape, turn in ((1.0, 1.10, lip, Matrix()), (1.10, 2.0, profile, Matrix()), (-2.0, -1.0, profile, turned(0, 0, pi))):
        with placed((0, 0, 0), turn):
            plate("stone_cut", [(-PROUD - o, z) for o, z in shape], x1 - x0 - .003, ((x0 + x1) / 2, 0, 0), SIDE, edge=.003, rounds=1, grain=2)
    course(1.0, 1.10, .30, .55, near, -.012)
    s0, s1 = SLOT_X - SLOT_W / 2, SLOT_X + SLOT_W / 2
    for i, (z0, z1) in enumerate(zip(COURSES, COURSES[1:])):
        open_ = z1 > SLOT_LOW + .05
        quoin = 1.80 if i % 2 else 1.72
        push = dice().uniform(-.003, .001)
        for s in (-1, 1):
            ys = (-FACE - push, -ROOM) if s < 0 else (ROOM, FACE + push)
            if open_ and s < 0:
                course(1.0 if z0 > 3.0 else EDGE, s0, z0, z1, *ys)
                course(s1, 2.0, z0, z1, -FACE - push, -.02)
            else:
                cut_ = 1.44 if i % 2 else 1.30
                course(1.0 if z0 > 3.0 else EDGE, cut_, z0, z1, *ys)
                course(cut_, quoin, z0, z1, *ys)
                course(quoin, 2.0, z0, z1, *((ys[0], -.02) if s < 0 else (-.016, ys[1])))
    for s in (-1, 1):                                   # the lip beside the way, set back behind the shafts
        for z0, z1 in ((.55, 1.17), (1.17, 1.79), (1.79, 2.41), (2.41, 3.03)):
            course(1.0, EDGE + .02, z0, z1, *((-.232, -ROOM) if s < 0 else (ROOM - .01, .232)))
    box("stone_cut", (1.76 - s1, ROOM + .02, COPE - .60), ((1.76 + s1) / 2, (ROOM - .02) / 2, (COPE + .55) / 2), edge=0)
    box("stone_cut", (SLOT_W + .02, .012, COPE - .60), (SLOT_X, ROOM - .006, (COPE + .55) / 2), edge=0)
    course(s0, s1, .86, SLOT_LOW - .02, -FACE, -.10)
    # core: closes the groove, the slot and the room above
    box("stone_cut", (s0 - GROOVE, 2 * ROOM, COPE - .55), ((s0 + GROOVE) / 2, 0, (COPE + .55) / 2), edge=0)
    box("stone_cut", (GROOVE - 1.0 + .01, ROOM + .003, LINTEL - .55), ((1.0 + GROOVE + .01) / 2 + .002, (ROOM + .003) / 2 + .001, (LINTEL + .55) / 2), edge=.004, rounds=1)
    box("stone_cut", (SLOT_W + .02, 2 * ROOM, SLOT_LOW - .56), (SLOT_X, 0, (SLOT_LOW + .54) / 2), edge=0)
    # heads: one stone over the slot, cut to its point, and its twin at the back
    top = arch_outline(SLOT_W, COURSES[-1] - .1, SLOT_SPRING)
    notch = [(SLOT_X + x, z) for x, z in pointed(SLOT_W, SLOT_SPRING, 10)]
    plate("stone_cut", flat([(1.002, COURSES[-1]), (s0, COURSES[-1])] + notch + [(s1, COURSES[-1]), (1.998, COURSES[-1]), (1.998, COPE - .002), (1.002, COPE - .002)]), FACE - ROOM, (0, -(FACE + ROOM) / 2, 0), X90, edge=.007, rounds=1)
    plate("stone_cut", rect(.996, COPE - COURSES[-1] - .004), FACE - ROOM, (1.5, (FACE + ROOM) / 2, (COPE + COURSES[-1]) / 2), X90, edge=.007, rounds=1)
    course(1.70, 2.0, COURSES[-1], COPE, -ROOM, ROOM)
    # moulded edge round the slot, and its sill
    line = [(SLOT_X - SLOT_W / 2, SLOT_LOW + .01)] + [(SLOT_X + x, z) for x, z in pointed(SLOT_W, SLOT_SPRING, 10)] + [(SLOT_X + SLOT_W / 2, SLOT_LOW + .01)]
    sweep("stone_cut", [(x, -FACE - .001, z) for x, z in line], [(q * .023, w * .023) for q, w in circle(1, 8, start=pi / 8)], round_=0)
    box("stone_cut", (SLOT_W + .13, .13, .075), (SLOT_X, -PROUD + .065, SLOT_LOW - .034), edge=.012)
    for t in (-1, 1):                                   # guides of steel for the weight
        rod("steel", (SLOT_X + t * .115, .118, SLOT_LOW), (SLOT_X + t * .115, .118, SLOT_SPRING), .009, 10, edge=0)
    # blind arch at the back, where the slot is in the front
    line = [(-SLOT_X - SLOT_W / 2, SLOT_LOW)] + [(-SLOT_X + x, z) for x, z in pointed(SLOT_W, SLOT_SPRING, 10)] + [(-SLOT_X + SLOT_W / 2, SLOT_LOW), ]
    with placed((0, 0, 0), turned(0, 0, pi)):
        sweep("stone_cut", [(x, -FACE - .001, z) for x, z in line + line[:1]], [(q * .021, w * .021) for q, w in circle(1, 8, start=pi / 8)], round_=0)
    # slim shaft at the edge of the way, on both faces, with foot and capital; the arch stands on it
    for s in (-1, 1):
        h = LINTEL - .55
        shape = [(0, 0), (.052, 0), (.052, .030), (.044, .040), (.050, .052), (.050, .064), (.038, .078), (.032, .092), (.030, .10), (.030, h * .5 - .03), (.037, h * .5 - .022), (.037, h * .5 + .022), (.030, h * .5 + .03),
                 (.030, h - .175), (.038, h - .170), (.038, h - .157), (.030, h - .150), (.033, h - .115), (.042, h - .080), (.052, h - .058), (.056, h - .050), (.056, h - .002), (0, h - .002)]
        lathe("stone_cut", shape, (1.058, s * .240, .55), sides=16)
        for a in range(-2, 3):                          # stiff leaves on the bell of the capital
            with placed((1.058, s * .240, LINTEL - .155), turned(0, 0, s * pi / 2 + a * .62)):
                drawn("stone_cut", [(.028, 0, 0), (.034, 0, .035), (.042, 0, .062), (.049, 0, .070), (.052, 0, .063)], [(-.010, -.005), (.010, -.005), (.007, .005), (-.007, .005)], lambda t: 1 - .55 * t)


def over_the_way():
    """Lintel of steel, arch of wedge stones, stones between arch and coping, tracery: once for each face."""
    for turn in (Matrix(), turned(0, 0, pi)):
        with placed((0, 0, 0), turn):
            y = -(PROUD + ROOM) / 2
            pointed_stones("stone_cut", WAY, LINTEL, RING, PROUD - ROOM - .001, (0, y, 0), sharp=SHARP, stones=7, joint=.0035, edge=.008)
            roll = pointed(WAY, LINTEL, 18, SHARP)
            sweep("stone_cut", [(x, -PROUD + .014, z) for x, z in outward(roll, .055)], .013, round_=0)
            for s in (-1, 1):
                steps = [LINTEL + .001 + (COPE - LINTEL - .003) * i / 14 for i in range(15)]
                for a, b in ((0, 5), (5, 10), (10, 14)):
                    zs = steps[a:b + 1]
                    inner = [(min(s * .003, -s * arch_x(z, RING - .02) * 0 + s * max(.003, arch_x(z, RING - .02))) if s < 0 else max(.003, arch_x(z, RING - .02)), z) for z in zs]
                    if arch_x(zs[0], RING - .02) > .996:
                        inner = [(s * min(abs(x), .996), z) for x, z in inner]
                    line = inner + [(s * .998, zs[-1] - .003), (s * .998, zs[0])]
                    line = [p for i, p in enumerate(line) if i == 0 or math.dist(p, line[i - 1]) > .002]
                    if len(line) > 2 and abs(area(line)) > .002:
                        plate("stone_cut", line if area(line) > 0 else line[::-1], FACE - ROOM, (0, -(FACE + ROOM) / 2, 0), X90, edge=.006, rounds=1)
            t = arch_top()                              # keystone with a gilded gear
            plate("stone_cut", [(-.058, t - .030), (0, t - .085), (.058, t - .030), (.088, COPE - .002), (-.088, COPE - .002)], PROUD - ROOM - .001, (0, y, 0), X90, edge=.007, rounds=1)
            gear("gold", 12, .0068, .010, (0, -PROUD + .004, t + .075), X90, spokes=0, bore=.014, hub=.024, rounds=1)
            # lintel
            box("steel", (WAY + .02, PROUD - ROOM - .004, .100), (0, y, LINTEL + .051), edge=.004)
            for z in (LINTEL + .014, LINTEL + .088):
                box("gold", (WAY, .006, .010), (0, -PROUD + .0030, z), edge=.002, rounds=1)
            for i in range(8):
                x = -.875 + .25 * i
                with placed((x, -PROUD + .0025, LINTEL + .051), X90):
                    plate("gold", [(-.028, 0), (0, -.020), (.028, 0), (0, .020)], .005, edge=.001, rounds=1)
            tracery()


def tracery():
    """Two slim pointed lights and a round one over them, drawn out of flat steel with a gilded line."""
    y = -(FACE + ROOM) / 2 + .005
    bar = rect(.024, .042)
    low = LINTEL + .10
    r, up = .345, 4.055
    lights = pointed(.98, low + .02, 10, .80)
    for s in (-1, 1):
        half = [(s * .50 + x, z) for x, z in lights]
        sweep("steel", [(x, y, z) for x, z in half], bar, edge=.002, rounds=1)
        sweep("gold", [(x, y - .022, z) for x, z in half], .0045, round_=0)
    sweep("steel", [(r * math.cos(t), y, up + r * math.sin(t)) for t in (2 * pi * i / 48 for i in range(48))], bar, closed=True, edge=.002, rounds=1)
    sweep("gold", [(r * math.cos(t), y - .022, up + r * math.sin(t)) for t in (2 * pi * i / 48 for i in range(48))], .0045, closed=True, round_=0)
    for i in range(12):                                 # twelve cusps in the round light
        t = 2 * pi * i / 12
        with placed((r * math.cos(t), y, up + r * math.sin(t)), turned(0, -t - pi / 2)):
            plate("steel", [(-.030, .004), (.030, .004), (.012, .022), (0, .058), (-.012, .022)], .010, (0, 0, 0), X90, edge=.002, rounds=1)
    for p, q in (((-.0, up + r), (0, arch_top() + .02)), ((-.02, low), (-.02, low + .02))):
        if q[1] - p[1] > .03:
            box("steel", (.024, .042, q[1] - p[1]), (p[0], y, (p[1] + q[1]) / 2), edge=.002, rounds=1)
    for s in (-1, 1):                                   # collars where the bars touch
        box("gold", (.034, .052, .030), (s * .285, y, up - .235), turned(0, s * .75), edge=.004, rounds=1)


def arch_top():
    return tip(WAY, LINTEL, SHARP)


def top():
    """Coping in two layers, a low crest of gilded leaves."""
    n = 5
    for i in range(n):
        a, b = -2 + 4 * i / n, -2 + 4 * (i + 1) / n
        slope = [(-.300, COPE), (.300, COPE), (.300, COPE + .040), (.285, COPE + .052), (.12, COPE + .070), (-.12, COPE + .070), (-.285, COPE + .052), (-.300, COPE + .040)]
        plate("stone_cut", slope, b - a - .004, ((a + b) / 2, 0, 0), SIDE, edge=.006, rounds=1, grain=2)
    for y in (-.20, .20):
        box("steel", (3.996, .022, .020), (0, y, COPE + .072), edge=.002, rounds=1)
    leaf = [(-.050, 0), (.050, 0), (.050, .010), (.018, .024), (.034, .052), (0, .122), (-.034, .052), (-.018, .024), (-.050, .010)]
    many(lambda: plate("gold", leaf, .012, edge=.002, rounds=1), [at((-1.875 + .25 * i, y, COPE + .078), X90) for i in range(16) for y in (-.20, .20)])


def mirror_x(build):
    """Builds the same on the other side; the stones there are their own."""
    first = len(parts)
    with placed((0, 0, 0), Matrix.Diagonal((-1, 1, 1, 1))):
        build()


def make():
    pier()
    mirror_x(pier)
    over_the_way()
    top()
    box("stone_cut", (1.99, .42, .012), (0, 0, .004), edge=.003, rounds=1)          # worn threshold
