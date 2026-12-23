"""The stone of the raid gate: stairs, sill, piers, the pointed arch in two orders, pinnacles.

The inner order is built twice, front and back, with a channel between; in it stands the hoop of the iris. The outer
order goes through and carries. Both begin on the capitals at the height of the ring's middle, so the clear width of the
arch closes round the ring. Up to a third of its height the ring rests in cradle stones between the piers. Seven steps
lead up on each side: the ring needs its room below the sill, where the lowest blades sink into a narrow slot.

A moulding is written as (q, d): q from the intrados outwards, d from the middle plane to the face. Up the pier it runs as
x = INNER + q, y = +-d; round the arch as a wedge stone of radius RHO + q."""
import kit
from kit import *
from hearth.arcade import leaf, one, skin, stone, upright, whole
from hearth.drive import stack
from raid_gate.iris import FREE, HOOP, MIDDLE, SILL

INNER, SPRING = 2.95, MIDDLE
RHO, OFF = 4.20, 1.25                   # radius of the intrados, and how far its middle lies beyond the axis
ORDER, BACK, HOOD = .312, .66, .80      # where the outer order, its back and the hood mould begin
FACE1, FACE2 = .40, .60                 # depth of both orders
CHANNEL = .19
GAP = .0032
PIPE_AT = (.262, .446)                  # the pipes climb in the corner between the two orders
SHAFTS = ((.150, .470), (.490, .672))   # slim shafts before the piers, rolls round the arch
SLIM = .050
STEPS, TREAD, TOP = 7, .275, .35
WAY = 1.86                              # half the width of the stairs
PEDESTAL = (3.12, 1.475)                # where the hearts stand
PEDESTAL_TOP = .93
from raid_gate.common import lighten


SOOT = [((s * 3.1, y, z), .8, .30) for s in (-1, 1) for y in (-.5, .5) for z in (1.5, 2.6)] + \
       [((x, y, 6.9), .8, .5) for x in (-.5, .5) for y in (-.4, .4)] + [((s * 2.9, y, .1), 1.0, .35) for s in (-1, 1) for y in (-1.9, 1.9)]


def quarters():
    """The four corners of the gate: signs of x and y."""
    return [(s, f) for s in (-1, 1) for f in (-1, 1)]


def bump(q, d, r, a, b, n=5):
    return [(q + r * math.cos(math.radians(a + (b - a) * i / n)), d + r * math.sin(math.radians(a + (b - a) * i / n))) for i in range(n + 1)]


def sunk(a, b, deep, steps=4):
    """A hollow from a to b, sunk to the right of the way."""
    d = V(b) - V(a)
    n = V((d.y, -d.x)).normalized()
    return [tuple(V(a) + d * (i / steps) + n * deep * math.sin(pi * i / steps)) for i in range(steps + 1)]


# From the intrados along the face to the back, every line turning the same way.
FIRST = [(0, CHANNEL), (0, .300)] + sunk((.004, .305), (.030, .345), .008, 3) + bump(.062, .366, .034, 215, 55, 5) + [(.100, .392), (.106, FACE1), (ORDER - GAP, FACE1), (ORDER - GAP, CHANNEL)]
_half = [(ORDER, .478)] + sunk((ORDER + .006, .486), (ORDER + .062, .545), .016, 3) + [(ORDER + .066, .552)] + bump(ORDER + .096, .572, .028, 200, 70, 4) + [(ORDER + .130, FACE2), (BACK, FACE2)]
SECOND = _half + [(q, -d) for q, d in _half[::-1]]
_over = [(BACK + GAP, .55), (BACK + GAP, .640)] + sunk((BACK + .006, .648), (BACK + .060, .690), .010, 3) + [(BACK + .070, .700), (BACK + .090, .700), (HOOD, .640)]
OVER = _over + [(q, -d) for q, d in _over[::-1]]


def spot(s, q, t, d):
    return V((s * ((RHO + q) * math.cos(t) - OFF), d, SPRING + (RHO + q) * math.sin(t)))


def crown(q):
    """The angle at which a line of the moulding reaches the axis."""
    return math.acos(OFF / (RHO + q))


# ------------------------------------------------------------------------------------------------ the arch

def wedges(s, line, count, half=False, f=1, upto=1.0, **more):
    """Wedge stones of one order on side s; the last one is cut at the axis. f -1 draws it for the back."""
    q0 = min(q for q, _ in line)
    full = crown(q0) * upto
    cuts = [full * i / count for i in range(count + 1)]
    if half:
        cuts = [0] + [full * (i + .5) / count for i in range(count)] + [full]
    for i, (a, b) in enumerate(zip(cuts, cuts[1:])):
        last = i == len(cuts) - 2 and upto == 1
        push = dice().uniform(-.002, .002)
        rings = []
        for k in range(5):
            ring = []
            for q, d in line:
                g = GAP / 2 / (RHO + q)
                e = crown(q) + .02 if last else b - g
                t = a + (g if i else 0) + (e - a - (g if i else 0)) * k / 4
                ring.append(spot(s, q, t, f * (d + (push if d > 0 else -push))))
            rings.append(ring)
        clips = [((s * GAP / 2, 0, 0), (-s, 0, 0))] if last else []
        stone(*skin(rings), clips=clips, **{"edge": .004, "rounds": 1, "sharp": 48, "grid": .16, "chips": .8, "big": .018, "seen": lambda p: abs(p.y) > .35, **more})


def rolls(s, f):
    """The slim shafts of the piers go on round the arch, in lengths, with a carved ring where two meet."""
    for (q, d), count in zip(SHAFTS, (4, 5)):
        full = crown(q) - .13
        for i in range(count):
            a, b = full * i / count, full * (i + 1) / count
            g = GAP / 2 / RHO
            path = [spot(s, q, a + g + (b - a - 2 * g) * k / 8, f * (d - .012)) for k in range(9)]
            sweep("stone_cut", path, SLIM * .92, round_=1)
            if i:
                p, way = spot(s, q, a, f * (d - .012)), spot(s, q, a + .01, f * d) - spot(s, q, a - .01, f * d)
                lathe("stone_cut", [(SLIM * .9, -.030), (.060, -.028), (.064, -.020), (.056, -.012), (.066, -.004), (.066, .004), (.056, .012), (.064, .020), (.060, .028), (SLIM * .9, .030)], p, towards(way), 16)


def crocket(size=1.0):
    """A leaf of stone that climbs out of the moulding and rolls over: stem along x, up along z."""
    line = [(-.10, 0, -.02), (-.055, 0, .010), (-.010, 0, .050), (.030, 0, .098), (.066, 0, .130), (.104, 0, .132), (.124, 0, .108), (.114, 0, .082), (.092, 0, .080)]
    wide = (.030, .044, .046, .050, .062, .066, .056, .040, .020)
    thick = (.022, .026, .024, .022, .022, .024, .026, .026, .020)
    rings = []
    for i, (p, w, h) in enumerate(zip(line, wide, thick)):
        d = (V(line[min(i + 1, 8)]) - V(line[max(i - 1, 0)])).normalized()
        n = V((-d.z, 0, d.x))
        rings.append([V(p) * size + V((0, y * w * size, 0)) + n * z * h * size for y, z in ((-1, -.2), (-.62, .5), (-.24, .25), (0, .85), (.24, .25), (.62, .5), (1, -.2), (0, -.8))])
    mesh = raw(*skin(rings))
    shape = bmesh.new()
    shape.from_mesh(mesh)
    bmesh.ops.recalc_face_normals(shape, faces=shape.faces)
    shape.to_mesh(mesh)
    shape.free()
    return finish(mesh, "stone_cut", edge=0)


def crockets(s):
    for i in range(7):
        t = .10 + i * .137
        p = spot(s, HOOD - .012, t, 0)
        way = (spot(s, HOOD, t + .01, 0) - spot(s, HOOD, t - .01, 0)).normalized()
        out = V((way.z, 0, -way.x)) * s
        side_ = out.cross(way)
        kit._repeat(("crocket",), lambda: crocket(1.75), Matrix.Translation(p) @ Matrix((way, side_, out)).transposed().to_4x4())


def arch():
    for s in (-1, 1):
        for f in (-1, 1):
            wedges(s, FIRST, 11, f=f)
            rolls(s, f)
        wedges(s, SECOND, 11, half=True, chips=1.4, big=.022)
        wedges(s, OVER, 9, chips=.5, edge=.003)
        crockets(s)


# ------------------------------------------------------------------------------------------------ the piers

LOW, HEAD = SILL + .235, SPRING - .27       # where the shafts begin and end


def shaft_foot():
    lathe("stone_cut", [(0, 0), (.090, 0), (.090, .070), (.094, .078), (.098, .092), (.092, .106), (.080, .112), (.072, .122), (.071, .132), (.078, .140), (.080, .150), (.074, .160), (.062, .165), (.054, .172), (0, .172)], sides=20)


def shaft_head():
    """Bell, two rows of stiff leaves, the round slab over it."""
    lathe("stone_cut", [(0, 0), (.054, 0), (.062, .005), (.063, .013), (.055, .020), (.050, .024), (.050, .040), (.054, .080), (.064, .120), (.080, .145), (.084, .152), (.084, .158), (.094, .164), (.096, .174), (.094, .182), (0, .182)], sides=20)
    for i in range(8):
        leaf().matrix_world = at((.006, 0, .030), turned(0, 0, i * pi / 4)) @ Matrix.Diagonal((1.0, 1.15, 1.2, 1))


def pier(s):
    def plan(line, close=()):
        return [(s * (INNER + q), d) for q, d in line][::s] + list(close)
    cuts = [SILL + .20, SILL + .62, SILL + .98, SPRING - .09]
    for f in (-1, 1):
        for z0, z1 in zip(cuts, cuts[1:]):
            stone(*upright([(s * (INNER + q), f * d) for q, d in FIRST], z0 + GAP / 2, z1 - GAP / 2), edge=.004, rounds=1, sharp=48, grid=.16, chips=.8, big=.017, seen=lambda p: abs(p.y) > .28)
    cuts = [SILL + .20, SILL + .44, SILL + .82, SILL + 1.16, SPRING - .09]
    for z0, z1 in zip(cuts, cuts[1:]):
        stone(*upright([(s * (INNER + q), d) for q, d in SECOND], z0 + GAP / 2, z1 - GAP / 2), edge=.004, rounds=1, sharp=48, grid=.16, chips=1.2, big=.02)
    # foot: plinth and mouldings follow both orders
    foot = [(0, SILL), (0, SILL + .115), (.012, SILL + .128), (.016, SILL + .145), (.030, SILL + .150), (.036, SILL + .172), (.052, SILL + .186), (.058, SILL + .20)]
    cap = [(.055, SPRING - .09), (.050, SPRING - .078), (.032, SPRING - .066), (.022, SPRING - .058), (.004, SPRING - .050), (0, SPRING - .040), (0, SPRING - .008), (.006, SPRING - .001)]
    for f in (-1, 1):
        for line in (foot, cap):
            wide, deep = .345, .400                                     # before the inner order
            stack("stone_cut", line, wide, deep, (s * (INNER + .130), f * (CHANNEL + deep / 2 - .012), 0), sharp=25)
    for line in (foot, cap):
        stack("stone_cut", line, .420, 1.560, (s * (INNER + ORDER + .185), 0, 0), sharp=25)
    for f in (-1, 1):
        for q, d in SHAFTS:
            x, y = s * (INNER + q), f * d
            kit._repeat(("foot",), lambda: one("stone_cut", shaft_foot), at((x, y, SILL + .115)))
            kit._repeat(("head",), lambda: one("stone_cut", shaft_head), at((x, y, SPRING - .09 - .182)))
            z0, z1 = SILL + .285, SPRING - .27
            mid = (z0 + z1) / 2
            for a, b in ((z0, mid - .001), (mid + .001, z1)):
                stone(*upright([(x + p, y + r) for p, r in circle(SLIM, 18)], a, b), edge=0, chips=0, rough=.0016, grid=.14)
            with placed((x, y, mid), turned(0, 0, 1.2 * f)):            # a forged collar over the joint
                lathe("iron_forged", [(SLIM - .001, -.016), (SLIM + .005, -.016), (SLIM + .008, -.011), (SLIM + .008, .011), (SLIM + .005, .016), (SLIM - .001, .016)], sides=20)


def cradle(s):
    """Stones that fill the corner between the round of the hoop and the pier."""
    cuts = [SILL - .30, SILL + .10, SILL + .55, SILL + 1.02, SPRING + .02]
    r = HOOP + .004
    for z0, z1 in zip(cuts, cuts[1:]):
        rings = []
        for i in range(6):
            z = z0 + GAP / 2 + (z1 - z0 - GAP) * i / 5
            x = math.sqrt(max(0, r * r - (z - MIDDLE) ** 2))
            rings.append([(s * x, -CHANNEL + .004, z), (s * (INNER + ORDER - .004), -CHANNEL + .004, z), (s * (INNER + ORDER - .004), CHANNEL - .004, z), (s * x, CHANNEL - .004, z)][::s])
        stone(*skin(rings), edge=.004, rounds=1, sharp=50, grid=.18, chips=.4)


# ------------------------------------------------------------------------------------------------ pinnacles

def pinnacle(s):
    """A slim buttress on the outer side of the pier; it stands free above the springing and ends in a spire."""
    x = s * 3.79
    c = INNER + BACK
    face = 3.955
    for i, (z0, z1) in enumerate(((SILL + .20, SILL + .70), (SILL + .70, SILL + 1.18), (SILL + 1.18, SPRING - .09))):
        stack("stone_cut", [(0, z0 + GAP), (0, z1)], face - c - GAP, .50, (s * (c + face) / 2, 0, 0), edge=.006)
    stack("stone_cut", [(-.010, SILL), (-.010, SILL + .13), (.004, SILL + .15), (.004, SILL + .17), (.014, SILL + .20)], face - c + .02, .54, (s * ((c + face) / 2 + .002), 0, 0), sharp=25)
    # a weathered set-off, then the free shaft with a slender blind arch on each side
    w = .285
    stack("stone_cut", [(-.018, SPRING - .09), (-.030, SPRING - .070), (-.030, SPRING - .040), (.055, SPRING + .13)], face - c, .50, (s * (c + face) / 2, 0, 0), sharp=20)
    z0, z1 = SPRING + .12, SPRING + 1.12
    stack("stone_cut", [(0, z0 - .03), (0, z0 + .06), (.018, z0 + .085), (.018, z1)], w, w, (x, 0, 0), sharp=20)
    for a in range(4):
        with placed((x, 0, z0), turned(0, 0, a * pi / 2)):
            pointed_frame("stone_cut", .125, .70, .034, .024, (0, -w / 2 + .010, .085), X90, steps=7, edge=.003)
            # gable over each side
            plate("stone_cut", [(-w / 2 - .022, 0), (w / 2 + .022, 0), (w / 2 + .022, .035), (0, .285), (-w / 2 - .022, .035)], .05, (0, -w / 2 + .012, z1 - z0 - .02), X90, holes=[circle(.034, 12, (0, .095))], edge=.004, rounds=1)
    stack("stone_cut", [(-.022, z1 - .02), (-.022, z1 + .012), (0, z1 + .022), (.03, z1 + .10)], w, w, (x, 0, 0), sharp=20)
    tall = 1.30
    lathe("stone_cut", [(.118, z1 + .06), (.112, z1 + .16), (.030, z1 + .10 + tall * .86), (0, z1 + .10 + tall * .86)], (x, 0, 0), turned(0, 0, pi / 8), sides=8, edge=.004)
    for k in range(3):
        f = (k + .55) / 3.3
        r = .108 - .082 * f
        for a in range(4):
            here = at((x, 0, z1 + .16 + tall * .80 * f), turned(0, 0, a * pi / 2)) @ at((r - .004, 0, 0), Matrix(((0, 0, 1, 0), (0, -1, 0, 0), (1, 0, 0, 0), (0, 0, 0, 1))))
            kit._repeat(("crocket", "small"), lambda: crocket(.42), here)
    z = z1 + .10 + tall * .86
    lathe("stone_cut", [(.028, z - .02), (.044, z - .004), (.044, z + .008), (.026, z + .022), (.022, z + .040), (.046, z + .066), (.056, z + .088), (.044, z + .112), (.020, z + .130), (.012, z + .165), (0, z + .185)], (x, 0, 0), sides=12)


# ------------------------------------------------------------------------------------------------ stairs and sill

SLOT = .138                             # half the width of the slot in the sill, in which the toothed rings run


def stairs():
    rise = SILL / STEPS
    for f in (-1, 1):
        for i in range(STEPS):
            z1 = rise * (i + 1)
            front = TOP + TREAD * (STEPS - 1 - i)
            back = front - TREAD - .04 if i < STEPS - 1 else SLOT
            count = 4 if i % 2 else 5
            cuts = [-WAY + 2 * WAY * k / count + (0 if k in (0, count) else dice().uniform(-.10, .10)) for k in range(count + 1)]
            for a, b in zip(cuts, cuts[1:]):
                low = z1 - rise + (GAP if i else 0)
                line = [(back, low), (front - .030, low), (front - .030, z1 - .060), (front - .022, z1 - .050), (front, z1 - .046), (front + .004, z1 - .030), (front, z1 - .010), (front - .012, z1), (back, z1)]
                rings = [[(x, f * y, z) for y, z in line] for x in (a + GAP / 2, b - GAP / 2)]
                stone(*skin(rings), edge=.004, rounds=1, sharp=50, grid=.18, chips=2.2, big=.022, rough=.004, seen=lambda p, y=front: abs(p.y) > y - .05)
    # both lips of the slot are shod with steel, screwed down flush
    for f in (-1, 1):
        for k in range(4):
            a, b = -1.79 + 3.58 * k / 4, -1.79 + 3.58 * (k + 1) / 4
            box("steel", (b - a - .003, .055, .012), ((a + b) / 2, f * (SLOT + .0215), SILL + .001), edge=.003, rounds=1)
            box("steel", (b - a - .003, .010, .20), ((a + b) / 2, f * (SLOT + .003), SILL - .094), edge=0)
            for x in (a + .12, (a + b) / 2, b - .12):
                lathe("iron_forged", [(0, .0025), (.010, .0025), (.013, 0)][::-1], (x, f * (SLOT + .025), SILL + .0068), sides=10)


def cheek(s, f):
    """A low wall beside the stairs, its coping laid with the slope and turned up at the foot."""
    x0, x1 = WAY + .008, WAY + .32
    slope = (SILL / STEPS) / TREAD
    top = lambda y: SILL + .10 - (y - TOP) * slope                     # line of the coping, before its upper end
    end, start = 1.985, .965
    base = [(end - .04, 0), (end - .04, top(end) - .10), (start, top(start) - .10), (start, 0)]
    cut_ = (end + start) / 2
    for a, b in ((end - .04, cut_ + GAP / 2), (cut_ - GAP / 2, start)):
        line = [(a, 0), (a, top(a) - .10), (b, top(b) - .10), (b, 0)]
        stone(*skin([[(s * x, f * y, z) for y, z in line] for x in (x0 + .02, x1 - .02)]), edge=.005, rounds=1, grid=.2, chips=1.2, big=.02)
    run = [end, (end * 2 + start) / 3, (end + 2 * start) / 3, start]
    for a, b in zip(run, run[1:]):
        a, b = a - GAP / 2, b + GAP / 2
        rings = []
        for y in (a, b):
            z = top(y)
            rings.append([(s * x, f * y, z + h) for x, h in ((x0 + .012, -.098), (x0, -.080), (x0, -.030), (x0 + .05, .006), ((x0 + x1) / 2, .020), (x1 - .05, .006), (x1, -.030), (x1, -.080), (x1 - .012, -.098))])
        stone(*skin(rings), edge=.004, rounds=1, sharp=40, grid=.2, chips=1.2, big=.02)
    # a round newel where the stairs begin
    with placed((s * (x0 + x1) / 2, f * (end - .135), 0)):
        lathe("stone_cut", [(.150, 0), (.150, .42), (.144, .44), (.128, .455), (.126, .47), (.140, .485), (.150, .500), (.150, .520), (.120, .545), (.075, .57), (.060, .60), (.080, .625), (.098, .665), (.092, .710), (.060, .750), (.022, .775), (0, .78)], sides=8, turn=turned(0, 0, pi / 8), edge=.004)


def podium(s, f):
    """The block under each half of a pier; its top slab runs on level with the sill."""
    x0, x1, y0, y1 = WAY + .008, 3.955, CHANNEL + .012, .955
    levels = [0, .30, .62, .94, SILL - .13]
    for i, (z0, z1) in enumerate(zip(levels, levels[1:])):
        out = .030 if i == 0 else 0
        joints = [x0] + ([x0 + .62, x0 + 1.33] if i % 2 else [x0 + .95, x0 + 1.62]) + [x1 + min(out, .03)]
        for a, b in zip(joints, joints[1:]):
            line = [(y0, z0 + GAP / 2), (y1 + out, z0 + GAP / 2), (y1 + out, z1 - (.034 if i == 0 else GAP / 2)), (y1, z1 - GAP / 2), (y0, z1 - GAP / 2)]
            if i:
                line.pop(3)
            stone(*skin([[(s * x, f * y, z) for y, z in line] for x in (a + GAP / 2, b - GAP / 2)]), edge=.006, rounds=1, sharp=40, grid=.2, chips=1.3, big=.022, seen=lambda p: abs(p.y) > .9 or abs(p.x) > 3.9)
    z0 = SILL - .13
    line = [(y0, z0), (y1 + .004, z0), (y1 + .012, z0 + .020), (y1 + .034, z0 + .040), (y1 + .042, z0 + .062), (y1 + .042, z0 + .112), (y1 + .030, SILL), (y0, SILL)]
    joints = [x0, x0 + .78, x0 + 1.45, 3.992]
    for a, b in zip(joints, joints[1:]):
        stone(*skin([[(s * x, f * y, z) for y, z in line] for x in (a + GAP / 2, b - GAP / 2)]), edge=.004, rounds=1, sharp=40, grid=.2, chips=1.6, big=.022, seen=lambda p: abs(p.y) > .9)


def flank(s):
    """Between the two blocks, under the foot of the pinnacle."""
    levels = [0, .30, .62, .94, SILL - .13, SILL]
    for i, (z0, z1) in enumerate(zip(levels, levels[1:])):
        x1 = 3.955 + (.03 if i == 0 else .037 if i == 4 else 0)
        rings = [[(s * x, y, z) for x, y in ((3.07, -CHANNEL - .010), (x1, -CHANNEL - .010), (x1, CHANNEL + .010), (3.07, CHANNEL + .010))] for z in (z0 + GAP / 2, z1 - GAP / 2)]
        stone(*skin(rings), edge=.005, rounds=1, grid=.2, chips=.7)


def pedestal(s, f):
    """Eight-sided, with a sunk pointed panel in every side; the heart stands on it."""
    x, y = PEDESTAL
    top = PEDESTAL_TOP
    with placed((s * x, f * y, 0)):
        def octo(r):
            return circle(r / math.cos(pi / 8), 8, start=pi / 8)
        stone(*upright(octo(.485), 0, .130), edge=.007, rounds=1, grid=.2, chips=2, big=.022)
        lathe("stone_cut", [(0, .131), (.505, .131), (.505, .150), (.492, .166), (.470, .180), (.466, .198), (.446, .210), (0, .210)], turn=turned(0, 0, pi / 8), sides=8, edge=.003)
        stone(*upright(octo(.385), .211, top - .121), edge=.005, rounds=1, grid=.2, chips=.8)
        for a in range(8):
            with placed(turn=turned(0, 0, a * pi / 4)):
                wide = .205
                line = arch_panel(wide, .055, .345)
                hole = arch_panel(wide - .058, .030 + .055, .345)
                plate("stone_cut", line, .028, (0, -.396, .205), X90, holes=[hole], edge=.0035, rounds=1)
        lathe("stone_cut", [(0, top - .120), (.402, top - .120), (.410, top - .108), (.424, top - .100), (.430, top - .082), (.452, top - .062), (.474, top - .056), (.482, top - .044), (.482, top - .016), (.470, top), (0, top)], turn=turned(0, 0, pi / 8), sides=8, edge=.003)


def arch_panel(wide, low, spring):
    line = pointed(wide, spring, 8, 1.0)
    return [(-wide / 2, low)] + line + [(wide / 2, low)]


def make():
    arch()
    for s in (-1, 1):
        pier(s)
        cradle(s)
        pinnacle(s)
        flank(s)
    stairs()
    for s, f in quarters():
        podium(s, f)
        cheek(s, f)
        pedestal(s, f)
    whole()
    for f, k in ((-1, 1), (1, 2)):
        mark(f"walk_{k}", (0, f * 1.9, 0))
    lighten()
