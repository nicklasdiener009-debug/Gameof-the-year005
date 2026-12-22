"""The furnace: stone sole, cast arcade, riveted crucible, air ring, brick shaft, stack and lantern crown.

Everything is written round the furnace axis, which stands at (0, -.15). Angles run from the east over the north,
so the tap looks to 90 degrees, the charging door to -90. Columns and straps stand at 22.5 + 45 n, what goes
through the wall lies between them."""
import kit
from kit import *

MIDDLE = (0, -.15, 0)
SOOT = [((0, -1.15, 4.75), .75, .95), ((0, -.95, 4.35), .5, .7), ((0, -.15, 6.75), .62, .95), ((0, .85, 2.42), .42, .85),
        ((1.0, -.15, 2.32), .4, .8), ((0, -.15, 2.0), .62, .75)] + \
       [((.84 * math.cos(a), .84 * math.sin(a) - .15, 3.62), .30, .9) for a in (pi / 4, 3 * pi / 4, 5 * pi / 4, 7 * pi / 4)]

EIGHTH = pi / 4
COLUMNS = [EIGHTH * (i + .5) for i in range(8)]
BETWEEN = [EIGHTH * i for i in range(8)]
SOUTH, EAST, NORTH, WEST = -pi / 2, 0, pi / 2, pi

SHAFT = (2.975, 4.775, .86, .66)      # from, to, radius below, radius above
STACK = (4.945, 6.445, .50, .38)
COURSE = .075


# ---------------------------------------------------------------------------------------------- small helpers

def wide_at(part, z):
    low, high, r0, r1 = part
    return r0 + (r1 - r0) * (z - low) / (high - low)


def lean(part):
    low, high, r0, r1 = part
    return math.atan2(r0 - r1, high - low)


def facing(angle, out=0, z=0, tilt=0):
    """A place on the wall: x to the right as seen from outside, y up, z out of the wall."""
    n = V((math.cos(angle) * math.cos(tilt), math.sin(angle) * math.cos(tilt), math.sin(tilt)))
    right = V((-math.sin(angle), math.cos(angle), 0))
    up = n.cross(right)
    turn = Matrix((right, up, n)).transposed().to_4x4()
    return Matrix.Translation((math.cos(angle) * out, math.sin(angle) * out, z)) @ turn


def on_wall(angle, out=0, z=0, tilt=0):
    m = facing(angle, out, z, tilt)
    return placed(m.translation, m.to_3x3().to_4x4())


def polar(r, angle, z=0):
    return V((r * math.cos(angle), r * math.sin(angle), z))


def around(wide, spring, steps, by):
    """The pointed arch that runs round another one at the same distance everywhere, the tip too."""
    return pointed(wide + 2 * by, spring, steps, (wide + by) / (wide + 2 * by))


def loft(surface, sections, place=None, edge=.003, closed=False, **more):
    """Outlines with the same number of points, joined one after the other."""
    n, k = len(sections), len(sections[0])
    points = [p for s in sections for p in s]
    faces = [(i * k + q, i * k + (q + 1) % k, (i + 1) % n * k + (q + 1) % k, (i + 1) % n * k + q)
             for i in range(n if closed else n - 1) for q in range(k)]
    if not closed:
        faces += [tuple(range(k - 1, -1, -1)), tuple(range((n - 1) * k, n * k))]
    mesh = raw(points, faces)
    shape = bmesh.new()
    shape.from_mesh(mesh)
    bmesh.ops.recalc_face_normals(shape, faces=shape.faces)
    shape.to_mesh(mesh)
    shape.free()
    return finish(mesh, surface, place, edge, **more)


def sector(surface, profile, a, b, steps=6, edge=.003, **more):
    """A closed outline (radius, z) carried from angle a to b: one stone of a ring, one length of hoop."""
    half = (b - a) / 2
    turns = [-half + 2 * half * i / steps for i in range(steps + 1)]
    return loft(surface, [[(r * math.cos(t), r * math.sin(t), z) for r, z in profile] for t in turns],
                turned(0, 0, (a + b) / 2), edge, **more)


def bent(thing, radius, step=.05):
    """Rolls a flat plate (x along the wall, y up, z out) onto a cylinder that faces +x of its own place."""
    shape = bmesh.new()
    shape.from_mesh(thing.data)
    low, high = min(v.co.x for v in shape.verts), max(v.co.x for v in shape.verts)
    for i in range(1, math.ceil((high - low) / step)):
        bmesh.ops.bisect_plane(shape, geom=shape.verts[:] + shape.edges[:] + shape.faces[:], dist=1e-5, plane_no=(1, 0, 0),
                               plane_co=(low + step * i, 0, 0))
    for v in shape.verts:
        t, r = v.co.x / radius, radius + v.co.z
        v.co = (r * math.cos(t), r * math.sin(t), v.co.y)
    shape.normal_update()
    shape.to_mesh(thing.data)
    shape.free()
    return thing


def stud(place, turn, radius=.011):
    """A rivet light enough to come by the hundred."""
    kit._repeat(("stud", radius), lambda: lathe("iron_forged", [(radius, 0), (radius * .78, radius * .5), (0, radius * .82)], sides=8),
                at(place, turn))


def wall_stud(angle, r, z, radius=.011):
    stud(polar(r, angle, z), towards(polar(1, angle)), radius)


def simple(count_before):
    """One face for each round edge is enough on small things."""
    for thing, _ in parts[count_before:]:
        for m in thing.modifiers:
            if m.type == "BEVEL":
                m.segments = 1


def _washer(size):
    r = size * .95
    lathe("iron_forged", [(r, 0), (r * .96, size * .16), (0, size * .16)], sides=12)


def _capped(outline, low, high, edge):
    """A bolt head or nut: straight sides and a chamfered top."""
    inner = [(x * (1 - edge), y * (1 - edge)) for x, y in outline]
    n, reach = len(outline), max(abs(x) for x, _ in outline) * edge
    points = [(x, y, low) for x, y in outline] + [(x, y, high - reach) for x, y in outline] + [(x, y, high) for x, y in inner]
    return raw(points, [(k * n + i, k * n + (i + 1) % n, (k + 1) * n + (i + 1) % n, (k + 1) * n + i) for k in (0, 1) for i in range(n)] + [tuple(range(2 * n, 3 * n))])


def bolt(place, turn=None, size=.03, surface="iron_forged"):
    """As in the kit, but light: there are many hundreds here."""
    here = at(place, turn) @ turned(0, 0, dice().random() * 6)
    kit._repeat(("light washer", size), lambda: (_washer(size), parts[-1][0])[1], here)
    kit._repeat(("light head", size, surface), lambda: finish(_capped(rect(size, size), size * .16, size * .78, .16), surface, edge=0), here)


def nut(place, turn=None, size=.03, surface="iron_forged"):
    here = at(place, turn) @ turned(0, 0, dice().random() * 6)
    kit._repeat(("light washer", size), lambda: (_washer(size), parts[-1][0])[1], here)
    kit._repeat(("light nut", size, surface), lambda: finish(_capped(circle(size * .62, 6), size * .16, size * .74, .13), surface, edge=0), here)
    kit._repeat(("light end", size, surface), lambda: finish(_capped(circle(size * .3, 6), size * .7, size * 1.02, .22), surface, edge=0), here)


def through(surface, a, b, radius, size):
    """A bolt right through: head at a, nut at b, both on washers."""
    d = V(b) - V(a)
    rod(surface, a, b, radius, sides=12, edge=0)
    bolt(a, towards(-d), size)
    nut(b, towards(d), size)


# ---------------------------------------------------------------------------------------------- sole

def octagon_course(surface, outer, inner, z0, z1, each, shift, chamfer=0, joint=.004, edge=.005):
    """One course of dressed stones along the eight sides, mitred at the corners."""
    for side in range(8):
        with placed(turn=turned(0, 0, side * EIGHTH)):
            t, half = math.tan(pi / 8), joint / 2
            run = 2 * outer * t
            count = max(1, round(run / each))
            cuts = [-1 + 2 * i / count for i in range(count + 1)]
            if shift and count > 1:
                cuts = [-1] + [-1 + 2 * (i + .5) / count for i in range(count)] + [1]
            for a, b in zip(cuts, cuts[1:]):
                def end(c, s):
                    # outer ends follow the mitre, inner joints stand square to the side
                    def across(r):
                        y = c * r * t if abs(c) == 1 else c * inner * t
                        return y + s * half * (1.08 if abs(c) == 1 else 1)
                    line = [(outer, z0 + half), (outer, z1 - chamfer), (outer - chamfer, z1), (inner + half, z1), (inner + half, z0 + half)]
                    if not chamfer:
                        line.pop(1)
                    return [(r, across(r), z) for r, z in line]
                loft(surface, [end(a, 1), end(b, -1)], edge=edge)


def sole():
    octagon_course("stone_cut", 1.25, 1.09, 0, .148, .52, False, edge=.006)
    octagon_course("stone_cut", 1.235, .89, .148, .30, .52, True, chamfer=.028, edge=.006)
    octagon_course("stone_cut", .89, .60, .22, .30, .37, False)
    before = len(parts)
    for i, r in enumerate((.60, .465, .33, .195)):
        octagon_course("brick_fire", r, r - .135 if r > .2 else .02, .23, .296, .165, i % 2, edge=.004)
    simple(before)
    lathe("lime", [(1.22, .27), (0, .27)], sides=8, turn=turned(0, 0, pi / 8))


# ---------------------------------------------------------------------------------------------- arcade

R = .92
BAY = R * EIGHTH
OPEN, SPRING = .58, 1.400
CAP = 1.386         # top of the capitals
TIP = tip(OPEN, SPRING)


def column():
    plate("iron_cast", circle(.138, 8, start=pi / 8), .018, (0, 0, .309), edge=.003, rounds=1)
    for i in range(4):
        a = pi / 4 + i * pi / 2
        bolt((.108 * math.cos(a), .108 * math.sin(a), .318), size=.018)
    lathe("iron_cast", [
        (0, .318), (.086, .318), (.090, .324), (.091, .336), (.087, .347), (.078, .352), (.070, .354), (.063, .362), (.060, .374), (.062, .386), (.068, .393),
        (.076, .396), (.080, .404), (.080, .412), (.076, .420), (.066, .423), (.062, .425), (.060, .440), (.054, .452), (.051, .475),
        (.050, .60), (.0495, .80), (.049, .872), (.056, .874), (.0585, .880), (.0585, .888), (.056, .894), (.062, .900), (.0645, .910), (.062, .920), (.056, .926), (.0585, .932), (.0585, .940), (.056, .946),
        (.049, .948), (.047, 1.10), (.0445, 1.236), (.050, 1.238), (.0535, 1.246), (.050, 1.254), (.0445, 1.256), (.0445, 1.272), (.046, 1.292), (.050, 1.312),
        (.058, 1.331), (.069, 1.345), (.077, 1.351), (.079, 1.357), (.077, 1.364), (0, 1.364)], sides=20)
    plate("iron_cast", circle(.098, 8, start=pi / 8), .022, (0, 0, 1.375), edge=.004, rounds=1)


def rosette(surface, teeth, module, thick, bore):
    """A small gear for show: toothed plate with a raised hub."""
    r = teeth * module / 2
    outline = [(q * math.cos(a), q * math.sin(a)) for i in range(teeth) for f, q in ((-.56, r - 1.2 * module), (-.26, r + module), (.26, r + module), (.56, r - 1.2 * module))
               for a in (2 * pi * i / teeth + pi / teeth * f,)]
    plate(surface, outline, thick, edge=module * .12, rounds=1, holes=[circle(bore, 16)])
    h = thick / 2
    lathe(surface, [(bore, -h * 1.5), (bore * 1.6, -h * 1.5), (bore * 1.8, -h), (bore * 1.8, h), (bore * 1.6, h * 1.5), (bore, h * 1.5), (bore, -h * 1.5)], sides=20)


def spandrel():
    """The cast web over one column, from arch tip to arch tip, with a pierced round and a little gear in it."""
    lining = .012
    arch = around(OPEN, SPRING, 14, lining)
    left = arch[:15]
    half = [(BAY / 2 + x, z) for x, z in left]
    foot = half[0][0]
    outline = [(foot, CAP)] + half + [(BAY / 2, 1.95)] + [(-BAY / 2, 1.95)] + [(-x, z) for x, z in reversed(half)] + [(-foot, CAP)]
    eye = 1.832
    bent(plate("iron_cast", outline, .018, holes=[circle(.062, 24, (0, eye))], edge=.0025, rounds=1), R, .09)
    for s in (-1, 1):
        with on_wall(0, R + s * .009, eye):
            lathe("iron_cast", [(.058, -.006), (.075, -.006), (.075, .004), (.071, .010), (.064, .010), (.058, .004), (.058, -.006)], sides=24)
    with on_wall(0, R, eye):
        rosette("iron_cast", 12, .0082, .014, .013)
    # a slim colonnette carries the line of the column up to the round
    lathe("iron_cast", [(0, CAP), (.030, CAP), (.030, CAP + .010), (.024, CAP + .018), (.019, CAP + .024), (.018, 1.60), (.0165, 1.690), (.021, 1.692), (.0235, 1.698), (.021, 1.704),
                        (.0165, 1.706), (.018, 1.718), (.0165, 1.730), (.010, 1.746), (0, 1.757)], (R, 0, 0), sides=14)


def arch():
    """The round-edged rib that lines one opening, with its keystone."""
    line = [(-OPEN / 2, CAP)] + pointed(OPEN, SPRING, 14) + [(OPEN / 2, CAP)]
    path = [polar(R, x / R, z) for x, z in line]
    # first runs up: section x points away from the opening
    sweep("iron_cast", path, [(0, -.020), (.008, -.032), (.022, -.032), (.022, .032), (.008, .032), (0, .020)])
    with on_wall(0, R, 0):
        k = TIP - .004
        plate("iron_cast", [(-.024, k), (0, k - .022), (.024, k), (.032, 1.95), (-.032, 1.95)], .078, edge=.004)
        for s in (-1, 1):
            bolt((0, k + .026, s * .039), turned(pi if s < 0 else 0), size=.017)


def beam_ring():
    lathe("iron_cast", [(.80, 1.95), (.962, 1.95), (.968, 1.954), (.968, 1.962), (.976, 1.965), (.984, 1.973), (.987, 1.984), (.987, 2.018), (.998, 2.020), (1.004, 2.028), (1.014, 2.036),
                        (1.020, 2.046), (1.020, 2.064), (1.013, 2.074), (1.006, 2.080), (.86, 2.080), (.86, 2.050), (.80, 2.050), (.80, 1.95)], sides=96)
    for i in range(96):
        a = 2 * pi * (i + .5) / 96
        kit._repeat(("tooth",), lambda: finish(_capped(rect(.026, .032), 0, .014, .12), "iron_cast", edge=0), at(polar(.987, a, 2.001), towards(polar(1, a))))


def arcade():
    for a in COLUMNS:
        with placed(polar(R, a), turned(0, 0, a)):
            column()
        with placed(turn=turned(0, 0, a)):
            spandrel()
    for a in BETWEEN:
        with placed(turn=turned(0, 0, a)):
            arch()
    beam_ring()


# ---------------------------------------------------------------------------------------------- under the crucible

def floor_plate():
    """The cast floor with its round drop door, seen from below."""
    lathe("iron_cast", [(.38, 2.052), (.856, 2.052), (.856, 2.078), (.38, 2.078), (.38, 2.052)], sides=48, edge=.002)
    lathe("iron_cast", [(.380, 2.052), (.380, 2.004), (.386, 1.998), (.420, 1.998), (.428, 2.006), (.432, 2.040), (.446, 2.052), (.380, 2.052)], sides=48)
    for a in COLUMNS:
        with placed(turn=turned(0, 0, a) @ X90):
            plate("iron_cast", [(.434, 2.052), (.798, 2.052), (.798, 1.985), (.765, 1.985), (.70, 2.012), (.56, 2.020), (.434, 2.012)], .014, edge=.003)
    lathe("hot_red", [(0, 2.062), (.379, 2.062)], sides=48)
    # the door: dished, with a hub and six ribs, a hair of glow round it
    lathe("iron_cast", [(0, 1.988), (.030, 1.988), (.040, 1.994), (.046, 2.012), (.300, 2.018), (.335, 2.008), (.365, 2.004), (.3745, 2.010), (.3745, 2.045), (0, 2.045), (0, 1.988)], sides=48)
    for i in range(6):
        a = pi / 3 * i
        with placed(turn=turned(0, 0, a) @ X90):
            plate("iron_cast", [(.040, 2.018), (.330, 2.018), (.330, 2.004), (.18, 1.998), (.040, 1.990)], .012, edge=.002)
    # hinge at the west
    for y in (-.052, .052):
        with placed((-.425, y, 0), X90):
            plate("iron_forged", [(-.045, 2.050), (.012, 2.050), (.012, 2.0), (-.004, 1.966), (-.022, 1.960), (-.038, 1.968), (-.045, 1.99)], .014, edge=.002)
    rod("steel", (-.446, -.075, 1.980), (-.446, .075, 1.980), .009, sides=16)
    tube("iron_forged", (-.446, -.043, 1.980), (-.446, .043, 1.980), .019, .0095, sides=20)
    sweep("iron_forged", [(-.446, 0, 1.965), (-.400, 0, 1.985), (-.36, 0, 1.990), (-.24, 0, 2.000), (-.07, 0, 1.988)], [(-.022, -.005), (.022, -.005), (.022, .005), (-.022, .005)], edge=.0015)
    for x in (-.32, -.22, -.13):
        bolt((x, 0, 1.994 if x < -.2 else 1.988), turned(pi), size=.016)
    # latch at the east: a turning bar under the rim, pulled by a chain
    rod("steel", (.402, .10, 1.965), (.402, .10, 2.000), .010, sides=16)
    nut((.402, .10, 1.969), turned(pi), size=.022)
    with placed((.402, .10, 1.985), turned(0, 0, math.radians(-128))):
        plate("iron_forged", [(-.13, -.012), (-.02, -.018), (.02, -.018), (.13, -.014), (.142, 0), (.13, .014), (.02, .018), (-.02, .018), (-.13, .012)], .010, edge=.002)
    end = V((.402, .10, 1.985)) + V((math.cos(math.radians(52)), math.sin(math.radians(52)), 0)) * .118
    chain("iron_forged", end - V((0, 0, .004)), end - V((0, 0, .26)), link=.034, wire=.0036)
    ring = [end + V((.028 * math.cos(t), 0, -.29 + .028 * math.sin(t))) for t in (2 * pi * i / 24 for i in range(24))]
    sweep("iron_forged", ring, .005, closed=True, round_=1)


# ---------------------------------------------------------------------------------------------- crucible

WALL0, WALL1 = .930, .936
STRAP = .944


def tight(a, r, z, high, thick=.010, reach=.044, gap=.026):
    """The two bent-up ends of a hoop at angle a and the bolt that pulls them together."""
    with placed(polar(r, a, z), turned(0, 0, a)):
        for s in (-1, 1):
            y = s * (gap / 2 + thick / 2)
            with placed((0, y, 0), X90):
                plate("iron_forged", [(-.006, -high / 2), (reach * .72, -high / 2), (reach, -high * .24), (reach, high * .24), (reach * .72, high / 2), (-.006, high / 2)], thick, edge=.002)
        y = gap / 2 + thick
        through("steel", (reach * .58, -y, 0), (reach * .58, y, 0), .0065, .018)


def strap_section(r, z, h, thick, slope):
    """Flat iron, its outer edges broken; it leans with the wall."""
    c = .0022
    return [(r + (z - y) * slope + x, y) for x, y in ((0, z - h), (thick - c, z - h), (thick, z - h + c), (thick, z + h - c), (thick - c, z + h), (0, z + h))]


def hoop(r, z, high, a=0, thick=.008, slope=0, gap=.026, steps=72):
    """A flat iron hoop open at angle a."""
    h = high / 2
    off = math.asin((gap / 2 + .001) / r)
    sector("iron_forged", strap_section(r, z, h, thick, slope), a + off, a + 2 * pi - off, steps, edge=0)
    tight(a, r, z, high, gap=gap)


def near(a, b, by):
    return abs((a - b + pi) % (2 * pi) - pi) < by


def crucible():
    lathe("iron_forged", [(WALL0, 2.081), (WALL0, 2.545)], sides=96)
    lathe("iron_forged", [(.925, 2.515), (WALL1, 2.515), (WALL1, 2.95)], sides=96)
    lathe("iron_forged", [(.925, 2.0805), (1.008, 2.0805), (1.008, 2.092), (.950, 2.092), (.942, 2.099), (.942, 2.150), (.925, 2.150), (.925, 2.0805)], sides=96)
    lathe("iron_cast", [(.78, 2.946), (.937, 2.946), (.937, 2.914), (.950, 2.914), (.958, 2.922), (.960, 2.934), (.955, 2.946), (.963, 2.952), (.963, 2.962), (.955, 2.972), (.940, 2.975), (.78, 2.975), (.78, 2.946)], sides=96)
    for i in range(24):                      # bolts down into the ring beam, one of them over each column
        a = 2 * pi * (i + .5 * 3) / 24
        nut(polar(.980, a, 2.092), size=.021)
    for i in range(88):
        a = 2 * pi * (i + .5) / 88
        wall_stud(a, .942, 2.124)
    for a in COLUMNS:
        w = .036 / STRAP
        sector("iron_forged", [(.929, 2.153), (STRAP, 2.153), (STRAP, 2.912), (.929, 2.912)], a - w, a + w, 3, edge=.002)
        for z in [2.180 + .0715 * i for i in range(11)]:
            if abs(z - 2.535) < .036 or abs(z - 2.862) < .034:
                continue
            for s in (-1, 1):
                wall_stud(a + s * .021 / STRAP, STRAP, z, .010)
        for z in (2.535, 2.862):
            with on_wall(a, STRAP + .008, z):
                bolt((0, 0, 0), size=.021)
    for i in range(88):                      # the two rows along the lap joint and the rim
        a = 2 * pi * (i + .5) / 88
        if any(near(a, c, .050) for c in COLUMNS):
            continue
        wall_stud(a, WALL1, 2.822, .009)
        if not any(near(a, c, .17) for c in (NORTH, EAST)):
            wall_stud(a, WALL0, 2.482, .009)
    hoop(STRAP, 2.535, .048, COLUMNS[4] + .17)
    hoop(STRAP, 2.862, .044, COLUMNS[4] + .17)
    # maker's plate, looking to the south-west
    with on_wall(5 * EIGHTH, WALL0, 2.315):
        w, h = .105, .062
        shape = [(-w, -h), (w, -h), (w, h * .4), (w * .52, h * .72), (0, h * 1.35), (-w * .52, h * .72), (-w, h * .4)]
        plate("bronze", shape, .014, (0, 0, .001), edge=.002)
        inner = [(x * .90, y * .86) for x, y in shape]
        plate("bronze", shape, .005, (0, 0, .009), holes=[inner], edge=.001)
        with placed((0, .006, .011)):
            rosette("brass", 16, .0048, .008, .009)
        for s in (-1, 1):
            for i in range(3):
                box("brass", (.026, .0035, .003), (s * .066, -.022 + i * .013, .0085), edge=.0008)
            for y in (-.046, .012):
                stud((s * .088, y, .008), None, .006)


# ---------------------------------------------------------------------------------------------- tap and slag spout

def spout(angle, z0, far, z1, half, glow, slag=False):
    """A cast mouth on the crucible and a lipped trough lined with clay. Metal runs at z0 at the wall, z1 at `far`."""
    s = half / .085
    with on_wall(angle, 0, 0):
        w, low = .132 * s, z0 - .150 * s
        low = max(low, 2.156)
        top = tip(2 * w, z0 + .02) if not slag else tip(2 * w, z0 + .03)
        face = [(-w, low)] + pointed(2 * w, min(z0 + .02, 2.492 - (top - z0 - .02)), 10) + [(w, low)]
        mouth = .062 * s
        hole = [(-mouth, z0 - .026)] + pointed(2 * mouth, z0 + .028, 8) + [(mouth, z0 - .026)]
        plate("iron_cast", face, .046, (0, 0, .941), holes=[hole], edge=.004)
        rim = [(-mouth - .001, z0 - .02)] + around(2 * mouth, z0 + .028, 8, .001) + [(mouth + .001, z0 - .02)]
        sweep("iron_cast", [(x, y, .964) for x, y in rim], [(0, -.006), (0, .012), (.006, .016), (.012, .012), (.018, -.006)][::1], edge=.001)
        for x, y in [(-w * .80, low + .024), (w * .80, low + .024), (-w * .78, z0 + .035), (w * .78, z0 + .035)]:
            bolt((x, y, .964), size=.019 * (s * .5 + .5))
        # clay in the mouth, the hole in it and what glows behind
        plate("brick_fire", hole, .022, (0, 0, .947), holes=[circle(.026 * s, 16, (0, z0 + .012))], edge=.003)
        plate(glow, circle(.04 * s, 12, (0, z0 + .012)), .003, (0, 0, .934), edge=0)

        steps = [(.955, 0, 1), (far - .16, .74, .84), (far - .035, .955, .74), (far - .008, .99, .72), (far + .004, 1.07, .71)]

        def line(k):
            out, share, narrow = steps[k]
            return out, z0 + (z1 - z0) * share, narrow

        def along(points, first=0, last=len(steps)):
            made = []
            for k in range(first, last):
                out, z, narrow = line(k)
                made.append([(x * narrow * s, z + y * s, out) for x, y in points])
            return made
        shell = [(-.097, .046), (-.097, .036), (-.085, .034), (-.080, -.030), (-.060, -.052), (.060, -.052), (.080, -.030), (.085, .034), (.097, .036), (.097, .046),
                 (.074, .046), (.070, -.024), (.054, -.042), (-.054, -.042), (-.070, -.024), (-.074, .046)]
        loft("iron_forged", along(shell), edge=.0015)
        clay = [(-.0735, .040), (-.0695, -.0235), (-.0535, -.0415), (.0535, -.0415), (.0695, -.0235), (.0735, .040), (.054, .038), (.042, .004), (.024, -.014), (0, -.019), (-.024, -.014), (-.042, .004), (-.054, .038)]
        loft("brick_fire", along(clay), edge=.002)
        level = -.004
        metal = [(-.036, level - .001), (-.022, level + .003), (0, level + .004), (.022, level + .003), (.036, level - .001), (.022, -.0125), (0, -.0175), (-.022, -.0125)]
        run = [[(x * .72 * s, z0 + (y + .003) * s, .936) for x, y in metal]] + along(metal)
        if not slag:                       # over the lip, where the stream takes over
            out, z, narrow = line(len(steps) - 1)
            run.append([(x * narrow * .9, z - .012 + y * .8, out + .010) for x, y in metal])
        loft(glow, run, edge=0)
        # two bands hold trough and lining, the foremost one carries the bracket
        for q in (.30, .80):
            out = .955 + (far - .955) * q
            share, narrow = q * .93, 1 - .22 * q
            z = z0 + (z1 - z0) * share
            band = [(-.103, .053), (-.103, .032), (-.091, .030), (-.086, -.032), (-.063, -.058), (.063, -.058), (.086, -.032), (.091, .030), (.103, .032), (.103, .053),
                    (.097, .0465), (.097, .0355), (.0855, .0335), (.0805, -.0305), (.0605, -.0525), (-.0605, -.0525), (-.0805, -.0305), (-.0855, .0335), (-.097, .0355), (-.097, .0465)]
            loft("iron_forged", [[(x * narrow * s, z + y * s - (o - out) * (z0 - z1) / (far - .955), o) for x, y in band] for o in (out - .014, out + .014)], edge=.001)
    # bracket: a half pointed arch under the trough
    with placed(turn=turned(0, 0, angle) @ X90):
        end = .955 + (far - .955) * .80

        def under(out):
            q = (out - .955) / (far - .955)
            return z0 + (z1 - z0) * q * .93 - .057 * s
        low = max(z0 - .145 * s, 2.160)
        curve = [(.985 + (end - .985) * t, low + (under(end) - .012 - low) * math.sin(t * pi / 2) ** .8) for t in [i / 8 for i in range(9)]]
        plate("iron_cast", [(.962, low)] + curve + [(end, under(end)), (.962, under(.962))], .014, edge=.003)


# ---------------------------------------------------------------------------------------------- air ring

RING, RING_Z, PIPE = 1.10, 2.98, .085


def flange(surface, outer, inner, thick, bolts, size, ring, turn_by=0, sides=20):
    """A flange pair round z, their joint at z 0, with a thin leather between."""
    for s in (-1, 1):
        lathe(surface, [(outer - .004, s * .001), (outer, s * .003), (outer, s * (thick - .002)), (outer - .002, s * thick), (inner + .012, s * thick), (inner + .004, s * (thick + .006)), (inner + .002, s * (thick + .014)),
                        (inner - .004, s * (thick + .014))][::s], sides=sides)
    lathe("leather", [(outer - .005, -.0015), (outer - .005, .0015)], sides=sides)
    for i in range(bolts):
        a = 2 * pi * i / bolts + turn_by
        x, y = ring * math.cos(a), ring * math.sin(a)
        bolt((x, y, -thick), turned(pi), size=size)
        nut((x, y, thick), size=size)


def arc(a, b, n):
    return [polar(RING, a + (b - a) * i / n, RING_Z) for i in range(n + 1)]


def air_ring():
    joints = [COLUMNS[i] for i in (1, 3, 5, 7)]
    for i, a in enumerate(joints):
        b = a + pi / 2
        gap = .004 / RING
        sweep("bronze", arc(a + gap, b - gap, 20), PIPE, round_=7)
        with placed(polar(RING, a, RING_Z), towards(polar(1, a + pi / 2))):
            flange("bronze", .124, PIPE, .014, 8, .016, .106, turn_by=pi / 8, sides=36)
    for a in BETWEEN:
        elbow(a)
    for a in (COLUMNS[0], COLUMNS[2], COLUMNS[4], COLUMNS[6]):
        saddle(a)
    # the branch where the bellows blow in
    with on_wall(WEST, 0, RING_Z):
        lathe("bronze", [(.084, RING + .02), (.084, RING + .075), (.081, RING + .085), (.078, RING + .092), (.076, RING + .124)], sides=36)
        lathe("bronze", [(.080, RING + .070), (.088, RING + .072), (.091, RING + .078), (.088, RING + .084), (.078, RING + .086)], sides=36)
        out = RING + .138
        lathe("bronze", [(.072, out), (.118, out), (.120, out - .002), (.120, out - .012), (.118, out - .014), (.090, out - .014), (.082, out - .020), (.078, out - .030), (.070, out - .030)][::-1], sides=36)


def elbow(a):
    """Cast sleeve on the ring, a flange below it, the bend, and the flange on the crucible."""
    w = .066 / RING
    sweep("bronze", arc(a - w, a + w, 3), PIPE + .008, round_=9)
    for s in (-1, 1):
        t = a + s * w
        with placed(polar(RING, t, RING_Z), towards(polar(1, t + pi / 2))):
            lathe("bronze", [(PIPE, -.008), (PIPE + .011, -.007), (PIPE + .014, 0), (PIPE + .011, .007), (PIPE, .008)], sides=24)
    q = .041
    with placed(turn=turned(0, 0, a)):
        with placed((RING, 0, 0)):
            lathe("bronze", [(q, 2.842), (q, 2.862), (q + .004, 2.876), (q + .016, 2.892), (q + .028, 2.915)], sides=24)
            with placed((0, 0, 2.830)):
                flange("bronze", .076, q, .011, 4, .013, .0625, turn_by=pi / 4)
        z, bend = 2.690, .100
        turn = [(RING - bend + bend * math.cos(t), 0, z + bend - bend * math.sin(t)) for t in [pi / 2 * i / 8 for i in range(9)]]
        sweep("bronze", [(RING, 0, 2.822)] + turn + [(.958, 0, z)], q, round_=5)
    with on_wall(a, 0, z):
        # nozzle flange, bedded on a round pad on the plates
        lathe("iron_cast", [(.086, .926), (.086, .944), (.083, .947), (0, .947)], sides=24)
        lathe("bronze", [(.078, .9475), (.080, .950), (.080, .958), (.078, .960), (.056, .960), (.050, .964), (.046, .974), (.040, .974)], sides=24)
        for i in range(4):
            t = pi / 4 + i * pi / 2
            nut((.0655 * math.cos(t), .0655 * math.sin(t), .960), size=.014)


def saddle(a):
    """Bracket from a strap of the crucible, with a cradle and a clip over the pipe."""
    r = PIPE + .001
    with placed(turn=turned(0, 0, a) @ X90):
        low = 2.60
        path = [(.962, low)]
        path += [(.985 + (RING + .035 - .985) * t, low + .02 + (RING_Z - r - .028 - low - .02) * (1 - math.sqrt(1 - t * t))) for t in [i / 10 for i in range(11)]]
        cradle = [(RING + (r + .007) * math.cos(t), RING_Z + (r + .007) * math.sin(t)) for t in [math.radians(-62 - 8 * i) for i in range(9)]]
        shape = path + [(RING + .052, RING_Z - r * .92)] + cradle[:] + [(.962, 2.832)]
        hole = [(1.002, 2.800), (1.006, 2.722), (1.022, 2.742), (1.040, 2.772), (1.052, 2.806), (1.045, 2.832), (1.022, 2.846), (1.006, 2.836)]
        plate("iron_cast", shape, .020, holes=[hole], edge=.004)
        pad = [(RING + q * math.cos(t), RING_Z + q * math.sin(t)) for q, ts in ((PIPE + .0082, range(9)), (PIPE + .018, range(8, -1, -1))) for t in [math.radians(-56 - 9.5 * i) for i in ts]]
        plate("iron_cast", pad, .052, edge=.003)
    with on_wall(a, STRAP + .009, 0):
        plate("iron_cast", [(-.038, 2.578), (.038, 2.578), (.038, 2.780), (0, 2.832), (-.038, 2.780)], .018, edge=.003)
        for y in (2.606, 2.752):
            for s in (-1, 1):
                bolt((s * .024, y, .009), size=.016)
    # band round the pipe, lying in the cradle, drawn tight with one bolt on the outer side
    with placed(turn=turned(0, 0, a)):
        c = r + .0035
        gap = .16
        band = [(RING + c * math.cos(t), 0, RING_Z + c * math.sin(t)) for t in [-.55 + gap + (2 * pi - 2 * gap) * i / 32 for i in range(33)]]
        sweep("iron_forged", band, [(-.0035, -.015), (.0035, -.015), (.0035, .015), (-.0035, .015)], edge=.001)
        with placed((RING, 0, RING_Z), turned(0, .55, 0)):
            for s in (-1, 1):
                box("iron_forged", (.036, .030, .007), (c + .014, 0, s * (c * math.sin(gap) + .002)), edge=.0015)
            z = c * math.sin(gap) + .0055
            through("steel", (c + .019, 0, -z), (c + .019, 0, z), .004, .012)


# ---------------------------------------------------------------------------------------------- brick shaft

def bricks(part, stones, openings=(), deep=.06):
    """Courses of wedge bricks, each its own brick. openings: (angle, half width, z from, z to, tools)."""
    low, high, r0, r1 = part
    count = round((high - low) / COURSE)
    row = (high - low) / count
    for c in range(count):
        z0, z1 = low + row * c + .002, low + row * (c + 1) - .002
        a0, a1 = wide_at(part, z0), wide_at(part, z1)
        n = stones(c) if callable(stones) else stones
        for i in range(n):
            a = 2 * pi * (i + .5 * (c % 2)) / n
            half = pi / n - .002 / a0
            off = dice().uniform(-.0015, .0015)
            c0 = .0035                                    # chamfer of the edges you see
            def ring(r, z, h):
                return [(r * math.cos(t), r * math.sin(t), z) for t in (-h, 0, h)]
            grow = (a1 - a0) / (z1 - z0) * c0
            r0_, r1_ = a0 + off, a1 + off
            rows_ = [ring(r0_ - deep, z0, half), ring(r0_ - c0, z0, half), ring(r0_ + grow, z0 + c0, half - c0 / a0), ring(r1_ - grow, z1 - c0, half - c0 / a1), ring(r1_ - c0, z1, half), ring(r1_ - deep, z1, half)]
            points = [p for row_ in rows_ for p in row_]
            faces = [(k * 3 + q, k * 3 + q + 1, ((k + 1) % 6) * 3 + q + 1, ((k + 1) % 6) * 3 + q) for k in range(6) for q in (0, 1)]
            faces += [(3, 6, 9, 12), (0, 3, 12, 15), (14, 11, 8, 5), (17, 14, 5, 2)]
            if not any(near(a, angle, half + w / a1) and z1 > b and z0 < u for angle, w, b, u, _ in openings):
                del faces[10:12]                          # nobody sees the back
            tools = [t for angle, w, b, u, ts in openings if near(a, angle, half + w / a1) and z1 > b and z0 < u for t in ts]
            brick = finish(raw(points, faces), "brick_fire", turned(0, 0, a), edge=0, grain=1)
            g, m = pi / n, .0085                          # lime behind the joints, one patch for each brick
            back = [[polar(q - m, t, z) for q, z in ((a0, z0 - .002), (a1, z1 + .002))] for t in (-g, 0, g)]
            if tools:
                solid = [(a0 - m, z0 - .002), (a1 - m, z1 + .002), (a1 - .03, z1 + .002), (a0 - .03, z0 - .002)]
                patch = loft("lime", [[tuple(polar(q, t, z)) for q, z in solid] for t in (-g, 0, g)], turned(0, 0, a), edge=0)
                cut(brick, *tools)
                cut(patch, *tools)
            else:
                finish(raw([p for pair in back for p in pair], [(0, 2, 3, 1), (2, 4, 5, 3)]), "lime", turned(0, 0, a), edge=0)


PEEP_Z = 3.300          # sill of the peepholes
DOOR_LOW, DOOR_WIDE = 4.05, .40
DOOR_SPRING = 4.65 - (tip(DOOR_WIDE, 0))
DOOR_OUT = .770         # front of the door frame, from the axis


def shape_tool(outline, m, thick=.5):
    kit._state["place"], before = kit._state["place"] @ m, kit._state["place"]
    tool = plate("iron_cast", outline, thick, edge=0)
    kit._state["place"] = before
    return tool


def peephole(a):
    tilt = lean(SHAFT)
    w = .112
    with on_wall(a, wide_at(SHAFT, PEEP_Z + .10), PEEP_Z + .10, tilt):
        spring = .012
        inner = [(-w / 2, -.10)] + pointed(w, spring, 8) + [(w / 2, -.10)]
        lip = [(-w / 2 - .034, -.138)] + around(w, spring, 8, .034) + [(w / 2 + .034, -.138)]
        sleeve = [(-w / 2 - .010, -.110)] + around(w, spring, 8, .010) + [(w / 2 + .010, -.110)]
        plate("iron_cast", sleeve, .17, (0, 0, -.080), holes=[inner], edge=.002)
        plate("iron_cast", lip, .018, (0, 0, .005), holes=[inner], edge=.003)
        bead = [(-w / 2 - .002, -.10)] + around(w, spring, 8, .002) + [(w / 2 + .002, -.10)]
        sweep("iron_cast", [(x, y, .013) for x, y in bead], [(0, 0), (0, .005), (.005, .008), (.010, 0)], edge=0)
        for x, y in ((-.071, -.120), (.071, -.120), (-.072, .020), (.072, .020)):
            bolt((x, y, .014), size=.014)
        for x in (-.019, .019):
            rod("iron_forged", (x, -.105, -.045), (x, .085, -.045), .0055, sides=10, edge=0)
        # sill
        box("iron_cast", (w + .078, .016, .040), (0, -.137, .016), edge=.004)
        # shutter on a pin at the right, standing open
        x0, out = w / 2 + .026, .026
        rod("steel", (x0, -.112, out), (x0, .036, out), .0045, sides=10, edge=0)
        for y in (-.112, .036):
            lathe("steel", [(0, -.004), (.006, -.003), (.0075, 0), (.006, .003), (0, .004)], (x0, y, out), X90, sides=12)
        for y in (-.098, .022):
            tube("iron_cast", (x0, y - .007, out), (x0, y + .007, out), .009, .0045, sides=14, edge=.001)
            box("iron_cast", (.012, .014, .014), (x0, y, out - .010), edge=.002)
        with placed((x0, 0, out), turned(0, math.radians(118), 0)):
            grow = .012
            leaf = [(x - x0 + .006 * (x > 0), y) for x, y in [(-w / 2 - grow, -.105)] + around(w, spring, 8, grow) + [(w / 2 + grow, -.105)]]
            plate("iron_forged", leaf, .007, (0, 0, 0), edge=.0015)
            for y in (-.081, .005):
                plate("iron_forged", [(-.004, -.007), (-.098, -.006), (-.108, -.010), (-.120, 0), (-.108, .010), (-.098, .006), (-.004, .007)][::-1], .005, (0, y, .006), edge=.001)
                tube("iron_forged", (0, y - .008, 0), (0, y + .008, 0), .009, .0045, sides=14, edge=.001)
                for x in (-.030, -.068, -.106):
                    stud((x, y, .0085), None, .005)
            lathe("iron_forged", [(.009, .003), (.006, .007), (.0045, .014), (.006, .019), (.011, .024), (.012, .029), (.008, .034), (0, .036)], (-.100, -.038, 0), sides=14)


def door():
    """The frame of the charging door: a cast mouth through the wall, front ring, sill on two brackets."""
    with on_wall(SOUTH, 0, 0):
        inner = [(-DOOR_WIDE / 2, DOOR_LOW)] + pointed(DOOR_WIDE, DOOR_SPRING, 14) + [(DOOR_WIDE / 2, DOOR_LOW)]

        def grown(by):
            return [(-DOOR_WIDE / 2 - by, DOOR_LOW - by)] + around(DOOR_WIDE, DOOR_SPRING, 14, by) + [(DOOR_WIDE / 2 + by, DOOR_LOW - by)]
        plate("iron_cast", grown(.022), .260, (0, 0, DOOR_OUT - .140), holes=[inner], edge=.003)
        plate("iron_cast", grown(.060), .022, (0, 0, DOOR_OUT - .011), holes=[inner], edge=.004)
        for by, z in ((.056, 0), (.004, 0)):
            line = [(-DOOR_WIDE / 2 - by, DOOR_LOW)] + around(DOOR_WIDE, DOOR_SPRING, 14, by) + [(DOOR_WIDE / 2 + by, DOOR_LOW)]
            sweep("iron_cast", [(x, y, DOOR_OUT) for x, y in line], [(-.006, -.004), (-.006, .004), (-.002, .009), (.002, .009), (.006, .004), (.006, -.004)], edge=0)
        side = [(s * (DOOR_WIDE / 2 + .031), y) for s in (-1, 1) for y in (DOOR_LOW + .05, DOOR_LOW + .16, DOOR_LOW + .27)]
        ring = around(DOOR_WIDE, DOOR_SPRING, 14, .031)
        for x, y in side + [ring[7], ring[-8]]:
            bolt((x, y, DOOR_OUT), size=.021)
        # sill, moulded, the full width of the ring
        half = DOOR_WIDE / 2 + .072
        section = [(DOOR_LOW - .006, .60), (DOOR_LOW - .006, DOOR_OUT + .040), (DOOR_LOW - .012, DOOR_OUT + .048), (DOOR_LOW - .024, DOOR_OUT + .048), (DOOR_LOW - .032, DOOR_OUT + .038), (DOOR_LOW - .042, DOOR_OUT + .022), (DOOR_LOW - .046, DOOR_OUT + .010), (DOOR_LOW - .046, .60)]
        loft("iron_cast", [[(x, y, z) for y, z in section] for x in (-half, half)], edge=.003)
    for s in (-1, 1):
        with placed((s * .19, 0, 0), turned(0, 0, SOUTH) @ X90):
            top = DOOR_LOW - .046
            r = wide_at(SHAFT, top - .10) * math.cos(.19 / .74 * 1.02)
            curve = [(r + .018 + (DOOR_OUT - r) * t, top - .17 + .150 * (1 - math.sqrt(1 - t * t))) for t in [i / 8 for i in range(9)]]
            plate("iron_cast", [(r - .03, top - .17)] + curve + [(DOOR_OUT + .018, top), (r - .03, top)], .018, edge=.003)


def door_hoop(z):
    """A hoop that the door cuts: its ends are drawn against ears cast on the frame."""
    r, high = wide_at(SHAFT, z) + .002, .046
    side = DOOR_WIDE / 2 + .022                   # where the side of the frame stands at this height
    if z > DOOR_SPRING:
        side = math.sqrt((DOOR_WIDE + .022) ** 2 - (z - DOOR_SPRING) ** 2) - DOOR_WIDE / 2
    a = math.asin((side + .105) / r)
    slope, h = math.tan(lean(SHAFT)), high / 2
    sector("iron_forged", strap_section(r, z, h, .008, slope), SOUTH + a, SOUTH + 2 * pi - a, 60, edge=0)
    for s in (-1, 1):
        t = SOUTH + s * a
        n, d = polar(1, t), polar(-s, t + pi / 2)                       # out of the wall, along it to the door
        with placed(polar(r, t, z), turned(0, 0, t)):
            with placed((0, s * .005, 0), X90):
                plate("iron_forged", [(-.004, -h), (.034, -h), (.046, -h * .5), (.046, h * .5), (.034, h), (-.004, h)], .010, edge=.002)
        start, end = polar(r + .026, t, z) - d * .010, polar(r + .026, t, z) + d * .048
        nut(start, towards(-d), .018)
        rod("steel", start, end + d * .004, .0065, sides=12, edge=0)
        nut(end, towards(-d), .015)
        inside = s * (side - .008)
        face = [end + n * .020, end - n * .034]
        outline = [face[0].xy, face[1].xy, V((inside, face[1].y + .004)), V((inside, face[0].y - .004))]
        plate("iron_cast", outline if s < 0 else outline[::-1], high, (0, 0, z), edge=.003)


def string_course():
    """Twelve moulded stones where the shaft ends and the stack begins."""
    z = SHAFT[1]
    line = [(.44, z + .001), (.668, z + .001), (.682, z + .006), (.700, z + .020), (.706, z + .034), (.716, z + .036), (.728, z + .042), (.732, z + .054), (.732, z + .074), (.726, z + .082),
            (.700, z + .092), (.560, z + .140), (.530, z + .150), (.518, z + .158), (.516, z + .169), (.44, z + .169)]
    for i in range(16):
        a = 2 * pi * (i + .5) / 16
        half = pi / 16 - .002 / .7
        sector("stone_cut", line, a - half, a + half, 4, edge=.003, sharp=30, rounds=1)


def string_lime():
    """Lime a finger's breadth behind the faces of the string course, so that no fire shows through its joints."""
    z = SHAFT[1]
    lathe("lime", [(.640, z + .002), (.688, z + .032), (.716, z + .050), (.716, z + .072), (.560, z + .128), (.506, z + .164)], sides=48)


def coal(place, size, surface, kind):
    def build():
        mesh = bpy.data.meshes.new("part")
        shape = bmesh.new()
        bmesh.ops.create_icosphere(shape, subdivisions=2, radius=1)
        rnd = random.Random(kind)
        cuts = [(V((rnd.gauss(0, 1), rnd.gauss(0, 1), rnd.gauss(0, 1))).normalized(), rnd.uniform(.62, .85)) for _ in range(9)]
        for v in shape.verts:
            for n, d in cuts:
                over = v.co.dot(n) - d
                if over > 0:
                    v.co -= n * over
        shape.to_mesh(mesh)
        shape.free()
        return finish(mesh, surface, edge=0)
    m = at(place, turned(dice().random() * 6, dice().random() * 6, dice().random() * 6)) @ Matrix.Diagonal((size, size * dice().uniform(.7, 1), size * dice().uniform(.65, .9), 1))
    kit._repeat(("coal", surface, kind), build, m)


def fire_inside():
    """The glowing charge: seen through the peepholes and from the door."""
    lathe("hot_red", [(.50, 3.12), (.50, 3.72)], sides=32)
    for a in (EIGHTH * i for i in (1, 3, 5, 7)):
        for row in range(4):
            for i in (0, 1):
                t = a + (i + .5 * (row % 2) - .75) * .15 + dice().uniform(-.02, .02)
                kind = dice().choice(("fire", "slate", "hot_red", "hot_red", "slate"))
                coal(polar(.52, t, 3.27 + row * .085), dice().uniform(.045, .058), kind, dice().randrange(5))
    lathe("slate", [(.545, 3.90), (.50, 3.95), (.35, 3.99), (0, 4.01)], sides=32)
    n = 130
    for i in range(n):
        r, t = .47 * math.sqrt((i + .5) / n), i * 2.39996
        kind = dice().choice(("slate", "slate", "slate", "slate", "hot_red", "hot_red", "fire"))
        coal(polar(r, t, 4.015 - .10 * (r / .52) ** 2), dice().uniform(.040, .066), kind, dice().randrange(5))


def shaft():
    tilt = lean(SHAFT)
    openings = []
    w = .112
    for a in (EIGHTH * i for i in (1, 3, 5, 7)):
        hole = [(-w / 2 - .014, -.114)] + around(w, .012, 6, .014) + [(w / 2 + .014, -.114)]
        tool = shape_tool(hole, facing(a, wide_at(SHAFT, PEEP_Z + .10), PEEP_Z + .10, tilt))
        openings.append((a, w / 2 + .014, PEEP_Z - .03, PEEP_Z + .26, [tool]))
    wide = DOOR_WIDE + .052
    hole = [(-wide / 2, DOOR_LOW - .048)] + around(DOOR_WIDE, DOOR_SPRING, 12, .026) + [(wide / 2, DOOR_LOW - .048)]
    tool = shape_tool(hole, facing(SOUTH, .65, 0), .6)
    openings.append((SOUTH, wide / 2, DOOR_LOW - .06, 4.72, [tool]))
    bricks(SHAFT, 32, openings)
    inside = [(wide_at(SHAFT, z) - .20, z) for z in (3.92, 4.774)]
    lathe("brick_fire", [inside[1], inside[0]], sides=28, start=SOUTH + .42, end=SOUTH + 2 * pi - .42)
    slope = math.tan(tilt)
    for c, a in ((3, COLUMNS[4]), (9, COLUMNS[4])):
        z = SHAFT[0] + c * COURSE
        hoop(wide_at(SHAFT, z) + .002, z, .046, a, slope=slope)
    for c in (15, 21):
        door_hoop(SHAFT[0] + c * COURSE)
    for a in (EIGHTH * i for i in (1, 3, 5, 7)):
        peephole(a)
    door()
    fire_inside()


# ---------------------------------------------------------------------------------------------- stack and crown

def stack():
    string_course()
    string_lime()
    bricks(STACK, 18)
    slope = math.tan(lean(STACK))
    for c in (6, 18):
        z = STACK[0] + c * COURSE
        hoop(wide_at(STACK, z) + .002, z, .040, COLUMNS[4], slope=slope, steps=48)


def crown():
    top = STACK[1]
    # collar over the last courses, then the moulded foot
    lathe("bronze", [(.386, top - .050), (.394, top - .050), (.394, top), (.386, top)], sides=36, edge=.001)
    lathe("bronze", [(.27, top + .001), (.396, top + .001), (.404, top + .004), (.408, top + .011), (.404, top + .018), (.410, top + .022), (.418, top + .028), (.420, top + .038), (.414, top + .047), (.396, top + .052),
                     (.382, top + .058), (.374, top + .066), (.372, top + .074), (.27, top + .074), (.27, top + .001)], sides=36)
    for a in COLUMNS:
        with on_wall(a, .394, top - .026):
            bolt((0, 0, 0), size=.017)
    low, high, flat = top + .074, top + .302, .322
    side = 2 * flat * math.tan(pi / 8)
    open_, spring = .165, low + .072
    for a in BETWEEN:
        with on_wall(a, flat, 0):
            hole = [(-open_ / 2, low + .012)] + pointed(open_, spring, 6) + [(open_ / 2, low + .012)]
            plate("bronze", [(-side / 2, low), (side / 2, low), (side / 2, high), (-side / 2, high)], .012, holes=[hole], edge=.002)
            line = [(-open_ / 2, low + .008)] + pointed(open_, spring, 6) + [(open_ / 2, low + .008)]
            sweep("bronze", [(x, y, .006) for x, y in line], [(-.002, -.004), (-.002, .004), (.003, .009), (.009, .009), (.013, .004), (.013, -.004)], edge=0)
    for a in COLUMNS:
        lathe("bronze", [(0, low), (.026, low), (.026, low + .008), (.022, low + .013), (.017, low + .017), (.015, low + .024), (.014, low + .170), (.018, low + .172), (.020, low + .177), (.018, low + .182), (.015, low + .184), (.016, low + .196),
                         (.021, low + .208), (.026, low + .214), (.026, high), (0, high)], polar(flat / math.cos(pi / 8), a), sides=12)
    lathe("bronze", [(.27, high), (.380, high), (.384, high + .008), (.394, high + .012), (.400, high + .020), (.398, high + .028), (.27, high + .028), (.27, high)], sides=36)
    z = high + .028
    ogee = [(.416, z), (.420, z + .004), (.420, z + .012), (.412, z + .018), (.360, z + .026), (.300, z + .038), (.240, z + .054), (.185, z + .073), (.140, z + .094), (.100, z + .118), (.070, z + .142), (.055, z + .158), (0, z + .158)]
    lathe("iron_cast", [(0, z), (.416, z)] + ogee[1:], sides=36)
    for a in COLUMNS:
        sweep("iron_cast", [polar(r, a, h + .001) for r, h in ogee[3:-1]], .0065, round_=0)
        stud(polar(.395, a, z + .019), None, .010)
    t = z + .156
    lathe("bronze", [(0, t), (.060, t), (.064, t + .005), (.060, t + .011), (.040, t + .014), (.022, t + .020), (.018, t + .027), (0, t + .027)], sides=20)
    with placed((0, 0, t + .066), X90):
        rosette("bronze", 12, .0068, .018, .011)
    # the mouth of the flue: glowing under a grate against sparks
    lathe("fire", [(.262, top + .01), (.20, top + .03), (0, top + .045)], sides=32)
    for i in range(-3, 4):
        x = i * .066
        h = math.sqrt(.272 ** 2 - x * x)
        box("iron_forged", (.010, 2 * h, .016), (x, 0, top + .062), edge=.002)


# ---------------------------------------------------------------------------------------------- all

def make():
    with placed(MIDDLE):
        sole()
        arcade()
        floor_plate()
        crucible()
        spout(NORTH, 2.32, 1.67, 2.24, .085, "hot")
        spout(EAST, 2.25, 1.32, 2.205, .066, "hot_red", slag=True)
        air_ring()
        shaft()
        stack()
        crown()
        for thing, _ in parts:               # one face for each small round edge, the normals do the rest
            for m in thing.modifiers:
                if m.type == "BEVEL" and m.width < .0065:
                    m.segments = 1
        mark("fire_1", (0, .12, 4.50))
        mark("fire_2", (0, 0, 6.52))
        mark("light_1", (0, 0, 3.42))
        mark("light_2", (0, 1.25, 2.42))
        mark("smoke_1", (0, 0, 6.95))
