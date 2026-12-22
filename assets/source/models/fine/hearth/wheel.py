"""The mould wheel and its clockwork.

How it works: the bevel wheel turns all the time and winds a flat spring in a brass cage. The spring pushes the axle.
The escape wheel on the same axle is held by the anchor and goes on by one tooth for each full swing of the pendulum:
one step, one bar. A ratchet and click keep the wheel from falling back. A cam with twelve hollows at the east end lifts
the follower while the wheel moves, which shuts the stopper; when a mould stands under the spout the roller falls into a
hollow, and the weight opens the stopper.

Where others touch this part:
  axle        along x at (0, 1.62, 1.62); the top of the wheel moves north
  bevel pair  shafts meet at (-0.736, 1.62, 1.62); pinion of 12 teeth on the upright shaft, wheel of 48 on the axle
  upright     axis (x -0.736, y 1.62), radius 0.016, turns by +1/3 round z for one turn of the main shaft; this file ends
              with half a coupling whose lower face is at z 1.27
  spout       metal leaves the lip at (0, 1.526, 2.224)

Extras of the nodes: steps = how many of these moves in one turn of the mould wheel. The rest pose is the wheel standing
still with the stopper open. Follower, push rod, lever and stopper rod go to their amount while the wheel moves (shut) and
back to 0; anchor and pendulum swing by the amount to both sides. swing is in degrees round x, y towards z is positive.
"""
from kit import *

SOOT = [((0, 1.55, 2.2), .42, .75), ((0, 1.9, 2.0), .32, .35), ((0, 1.3, 2.32), .22, .9)]

Y, Z = 1.62, 1.62               # the axle
STAND = .54                     # side frames, left and right of the belt
APEX = -.736                    # where the bevel shafts meet
PLATE, BEAT, PEND = -.870, -.907, -.958     # clock plate, escape wheel and anchor, pendulum
CLICK = -.652
R_ESC = .18
D_ANCHOR = R_ESC / math.cos(math.radians(37.5))
Z_ANCHOR = Z + D_ANCHOR
Z_ROCK = 2.565                  # rocker shaft of the stopper
Y_PUSH, Y_STOP = 1.80, 1.30     # push rod and stopper rod
CAM = .625

EAST = Matrix(((0, 0, 1, 0), (1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 0, 1)))     # x north, y up, z east
WEST = Matrix(((0, 0, -1, 0), (-1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 0, 1)))   # x south, y up, z west
UP, DOWN = towards((0, 0, 1)), towards((0, 0, -1))
E_, W_ = towards((1, 0, 0)), towards((-1, 0, 0))
rad = math.radians


# ------------------------------------------------------------------------------------------------ shapes

def _light(shape):
    """Edges up to 3 mm need only one facet."""
    def made(*a, **more):
        if more.get("edge", 0) and more["edge"] <= .003:
            more.setdefault("rounds", 1)
        return shape(*a, **more)
    return made


lathe, plate, tube, box, finish = map(_light, (lathe, plate, tube, box, finish))


def polar(r, a, middle=(0, 0)):
    return middle[0] + r * math.cos(a), middle[1] + r * math.sin(a)


def soft_rect(x, y, corner, steps=4):
    """Outline of a rectangle with round corners, full sizes."""
    x, y = x / 2 - corner, y / 2 - corner
    return [(sx * x + corner * math.cos(a), sy * y + corner * math.sin(a))
            for sx, sy, a0 in ((1, 1, 0), (-1, 1, pi / 2), (-1, -1, pi), (1, -1, 1.5 * pi))
            for a in (a0 + pi / 2 * i / steps for i in range(steps + 1))]


def loft(surface, rings, place=(0, 0, 0), turn=None, closed=False, edge=.002, **more):
    """Skin over rings of points (all the same number). Ends get a lid, unless the last ring meets the first."""
    n, m = len(rings[0]), len(rings)
    points = [p for ring in rings for p in ring]
    faces = [(i * n + q, i * n + (q + 1) % n, (i + 1) % m * n + (q + 1) % n, (i + 1) % m * n + q)
             for i in range(m if closed else m - 1) for q in range(n)]
    if not closed:
        faces += [tuple(range(n - 1, -1, -1)), tuple(range((m - 1) * n, m * n))]
    mesh = raw(points, faces)
    shape = bmesh.new()
    shape.from_mesh(mesh)
    bmesh.ops.recalc_face_normals(shape, faces=shape.faces)
    shape.to_mesh(mesh)
    shape.free()
    return finish(mesh, surface, at(place, turn), edge=edge, **more)


def curve(points, steps=6):
    """A smooth line through these points."""
    out = []
    for i in range(len(points) - 1):
        a, b, c, d = (V(points[max(0, min(len(points) - 1, i + k))]) for k in (-1, 0, 1, 2))
        for s in range(steps):
            t = s / steps
            out.append(tuple(((b * 2) + (c - a) * t + (a * 2 - b * 5 + c * 4 - d) * t * t + (b * 3 - a - c * 3 + d) * t ** 3) / 2))
    return out + [tuple(points[-1])]


def square_turned(surface, profile, place, edge=.003):
    """Like a turned part, but square: profile [(half width, z), ...]."""
    return lathe(surface, [(h * math.sqrt(2), z) for h, z in profile], place, turned(0, 0, pi / 4), sides=4, edge=edge)


def two_eyes(r0, r1, long, waist=.62, steps=10):
    """Outline of a lever between two eyes: round ends, slim and slightly hollow between them. Runs along x."""
    a = math.asin(max(-1, min(1, (r0 - r1) / long)))
    end = [polar(r1, t, (long, 0)) for t in (-1.9 + 3.8 * i / steps for i in range(steps + 1))]
    begin = [polar(r0, pi + t) for t in (-1.9 + 3.8 * i / steps for i in range(steps + 1))]
    low = [begin[-1], (long * .28, -r0 * waist), (long * .72, -(r0 * .3 + r1 * .7) * waist), end[0]]
    high = [end[-1], (long * .72, (r0 * .3 + r1 * .7) * waist), (long * .28, r0 * waist), begin[0]]
    return begin + curve(low)[1:-1] + end + curve(high)[1:-1]


def bevel_wheel(surface, teeth, other, module, face, bore, back, phase=0, hub=None, hub_long=.0):
    """Bevel wheel, its axis on z, the meeting point of the shafts at the origin, the wheel at positive z.
    `back` is how thick the body stands behind the teeth."""
    r, ro = teeth * module / 2, other * module / 2
    long = math.hypot(r, ro)
    keep = 1 - face / long
    heights = ((-.62, -1.25), (-.50, -.3), (-.36, .45), (-.22, 1), (.22, 1), (.36, .45), (.50, -.3), (.62, -1.25))
    outer = []
    for i in range(teeth):
        for f, h in heights:
            a, h = 2 * pi * i / teeth + phase + pi / teeth * f, h * module
            q = r + h * ro / long
            outer.append((q * math.cos(a), q * math.sin(a), ro - h * r / long))
    inner = [tuple(c * keep for c in p) for p in outer]
    turns = [math.atan2(p[1], p[0]) for p in outer]

    def ring(q, z):
        return [(q * math.cos(a), q * math.sin(a), z) for a in turns]
    root, low = r - 1.3 * module * ro / long, ro + 1.25 * module * r / long
    top = min(p[2] for p in inner) + 1.6 * module * r / long
    hub = hub or bore * 1.7
    loft(surface, [ring(bore, low + back), ring(root - .001, low + back), ring(root, low + .001), outer, inner,
                   ring(hub + .004 if hub + .004 < root * keep * .9 else root * keep * .9, top), ring(bore, top)], closed=True, edge=.0008, rounds=1)
    if hub_long:
        lathe(surface, [(bore, low + back - .002), (hub * 1.12, low + back - .002), (hub, low + back + .006), (hub, low + back + hub_long),
                        (bore, low + back + hub_long), (bore, low + back - .002)], sides=32, edge=.0015)


def around(angle):
    """Turn for a place on the wheel: z outwards, x along the axle. 0 is on top, positive goes north."""
    return turned(-rad(angle))


def grease_cup(place, turn=None, size=1.0):
    """Screwed cup with a cap: press the cap down a turn and the bearing gets its grease."""
    s = size
    with placed(place, turn):
        lathe("brass", [(0, -.002), (.005 * s, -.002), (.005 * s, .008 * s), (.008 * s, .010 * s), (.0125 * s, .014 * s), (.0125 * s, .024 * s), (0, .024 * s)], sides=20, edge=.0007)
        lathe("brass", [(0, .0235 * s), (.0145 * s, .0235 * s), (.0145 * s, .034 * s), (.010 * s, .040 * s), (.004 * s, .042 * s), (.004 * s, .047 * s), (0, .049 * s)], sides=20, edge=.0009)


# ------------------------------------------------------------------------------------------------ stand

HALF, SPRING, SHARP, BAND = .42, 1.55, 1.35, .05


def lancet(by, foot):
    """The line of the side frame's arch, moved outwards by `by`, standing on height `foot`."""
    r, wide = 2 * HALF * SHARP + by, 2 * (HALF + by)
    return [(-wide / 2, foot)] + pointed(wide, SPRING, 16, r / wide) + [(wide / 2, foot)]


def band(line0, line1, thick, surface="iron_cast", edge=.003, **more):
    return plate(surface, line1 + line0[::-1], thick, edge=edge, **more)


def leg_at(z):
    """How far the middle of the leg stands from the axle, sideways, at this height."""
    r = 2 * HALF * SHARP + BAND / 2
    return HALF + BAND / 2 if z < SPRING else math.sqrt(r * r - (z - SPRING) ** 2) - (2 * HALF * SHARP - HALF)


def bearing(x, out):
    """Plummer block on the cross beam: foot, body, cap, bronze shells, two bolts, grease cup."""
    top = 1.547
    with placed((x, Y, Z), EAST):
        low, hole = top - Z, [polar(.046, a) for a in (pi - pi * i / 16 for i in range(17))]
        body = [(-.115, low), (.115, low), (.115, low + .016), (.082, low + .020), (.078, -.0015), (.046, -.0015)]
        body += [polar(.046, -pi * i / 16) for i in range(1, 16)] + [(-.046, -.0015), (-.078, -.0015), (-.082, low + .020), (-.115, low + .016)]
        plate("iron_cast", body, .066)
        cap = [(-.046, .0015), (-.078, .0015), (-.078, .017), (-.060, .021)] + [polar(.064, a) for a in (rad(156) - rad(132) * i / 14 for i in range(15))]
        cap += [(.060, .021), (.078, .017), (.078, .0015), (.046, .0015)] + [polar(.046, pi * i / 16) for i in range(1, 16)]
        plate("iron_cast", cap, .060)
        for s in (-1, 1):
            tube("iron_cast", (0, 0, s * .030), (0, 0, s * .034), .062, .046, edge=.001)
        lathe("bronze", [(.0352, -.044), (.052, -.044), (.054, -.042), (.054, -.036), (.046, -.036), (.046, .036), (.054, .036), (.054, .042), (.052, .044), (.0352, .044), (.0352, -.044)], sides=48, edge=.0008)
    for s in (-1, 1):
        nut((x, Y + s * .0685, Z + .0165), UP, .017, "steel")
        for t in (-1, 1):
            bolt((x + t * .0, Y + s * .099, top + .016), UP, .015) if t > 0 else None
    grease_cup((x, Y, Z + .064), UP, 1.0)


def side(x):
    out = 1 if x > 0 else -1
    with placed((x, Y, 0), EAST):
        # an arch of one casting: web and a flange on either edge
        band(lancet(.006, .09), lancet(BAND - .006, .09), .014)
        band(lancet(0, .09), lancet(.009, .09), .046)
        band(lancet(BAND - .009, .09), lancet(BAND, .09), .046)
        # cross beam with a flat pointed arch below and a round window in each corner
        under = pointed(.838, 1.02, 14, .546)
        web = [(-HALF - .004, 1.537), (-HALF - .004, 1.02)] + under + [(HALF + .004, 1.02), (HALF + .004, 1.537)]
        plate("iron_cast", web, .014, holes=[circle(.050, 32, (s * .312, 1.432)) for s in (-1, 1)])
        lift = [(-HALF - .004, 1.02)] + [p for p in outward(under, .010) if abs(p[0]) < HALF] + [(HALF + .004, 1.02)]
        plate("iron_cast", lift + under[::-1], .040)
        box("iron_cast", (2 * HALF + .002, .011, .054), (0, 1.5415, 0), edge=.003)
        for s in (-1, 1):
            tube("iron_cast", (s * .312, 1.432, -.012), (s * .312, 1.432, .012), .058, .049, edge=.002)
            for f in (-1, 1):   # stiffening ribs beside the bearing
                plate("iron_cast", [(-.0, 1.537), (.0165, 1.537), (.004, 1.485), (-.0, 1.485)], .010, (s * .085, 0, f * .0065), turned(0, -f * pi / 2) if f > 0 else turned(0, pi / 2))
        # head: the eye for the rocker shaft on a short neck
        tip_ = tip(2 * (HALF + BAND), SPRING, (2 * HALF * SHARP + BAND) / (2 * (HALF + BAND)))
        neck = [(-.062, tip_ - .062), (-.034, tip_ - .012), (-.024, Z_ROCK - .02), (.024, Z_ROCK - .02), (.034, tip_ - .012), (.062, tip_ - .062), (0, tip_ - .012)]
        plate("iron_cast", neck, .030, edge=.004)
        lathe("iron_cast", [(.024, -.034), (.034, -.034), (.037, -.028), (.037, .028), (.034, .034), (.024, .034), (.024, -.034)], (0, Z_ROCK, 0), edge=.0015)
        lathe("bronze", [(.0183, -.040), (.029, -.040), (.029, -.0345), (.024, -.0345), (.024, .0345), (.029, .0345), (.029, .040), (.0183, .040), (.0183, -.040)], (0, Z_ROCK, 0), sides=32, edge=.0008)
    grease_cup((x, Y, Z_ROCK + .036), UP, .8)
    for s in (-1, 1):
        y = Y + s * (HALF + BAND / 2)
        box("iron_cast", (.170, .112, .018), (x, y, .009), edge=.004)
        square_turned("iron_cast", [(0, .016), (.046, .016), (.046, .034), (.040, .040), (.036, .056), (.036, .084), (.040, .090), (.040, .100), (.034, .106), (0, .106)], (x, y, 0))
        for t in (-1, 1):
            nut((x + t * .066, y, .018), UP, .020)
    bearing(x, out)


def tie(y, z, radius=.010, collar=True):
    """Rod from frame to frame with a shoulder inside and a nut outside."""
    a = STAND - .007
    lathe("iron_forged", [(0, -a - .020), (radius * .8, -a - .020), (radius * .8, -a), (radius * 1.7, -a), (radius * 1.7, -a + .010), (radius, -a + .016),
                          (radius, a - .016), (radius * 1.7, a - .010), (radius * 1.7, a), (radius * .8, a), (radius * .8, a + .020), (0, a + .020)], (0, y, z), Y90, sides=20, edge=.001)
    for s in (-1, 1):
        nut((s * (STAND + .007), y, z), towards((s, 0, 0)), .018)


KEEP = (80, 140)        # where the keeper rails hang on their two rods, degrees from the top
KEEP_R = .554


def keepers():
    """Two curved rails close to the moulds. They keep the bars in while the moulds hang over, and end where a bar may fall."""
    def spot(a, r):
        return r * math.sin(rad(a)), r * math.cos(rad(a))
    for x in (-.135, .135):
        ends = [(a, .5105 + .020 * max(0, (74 - a) / 10) ** 2) for a in range(64, 199, 2)]
        inner = [spot(a, r) for a, r in ends]
        outer = []
        for a, r in ends:
            wide = .020 if a < 150 else .020 - .008 * (a - 150) / 48
            bump = max(max(0, 1 - ((a - k) / 3.4) ** 2) for k in KEEP)
            outer.append(spot(a, r + wide + (KEEP_R + .016 - .5105 - wide) * math.sqrt(bump)))
        with placed((x, Y, Z), EAST):
            plate("iron_forged", outer + inner[::-1], .008, holes=[circle(.0092, 20, spot(k, KEEP_R)) for k in KEEP], edge=.0015)
            for k in KEEP:
                for s in (-1, 1):
                    tube("iron_forged", (*spot(k, KEEP_R), s * .004), (*spot(k, KEEP_R), s * .018), .0145, .0095, sides=20, edge=.001)
    for k in KEEP:
        y, z = spot(k, KEEP_R)
        tie(Y + y, Z + z, .009)
        for x in (-STAND, STAND):       # ears on the leg that hold the rods
            leg = leg_at(Z + z)
            near, far = sorted((leg, y))
            sign = 1 if y > leg else -1
            root = leg + sign * (BAND / 2 - .004)
            with placed((x, Y, Z + z), EAST):
                ear = [(root, -.034), (root, .034), (y - sign * .004, .0165)] + [polar(.0165, a if sign > 0 else pi - a, (y, 0)) for a in (pi / 2 - pi * i / 10 for i in range(1, 10))] + [(y - sign * .004, -.0165)]
                plate("iron_cast", ear if sign < 0 else ear[::-1], .014, holes=[circle(.0074, 16, (y, 0))])


# ------------------------------------------------------------------------------------------------ wheel

def window(r1, spoke, spring, by=0, sharp=.75):
    """One opening of the rose, pointing along +y, between two spokes; `by` makes it larger all round."""
    k, s = math.tan(rad(15)), (spoke / 2 - by) / math.cos(rad(15))
    half0, half = spring * k - spoke / 2 / math.cos(rad(15)), spring * k - s
    radius = 2 * half0 * sharp + (half - half0)
    arch = pointed(2 * half, spring, 5, radius / (2 * half))
    low = r1 - by
    foot = low * k - s
    floor = [(x, math.sqrt(low * low - x * x)) for x in (foot, foot / 2, 0, -foot / 2, -foot)]
    return arch + floor


def rose(surface, r1, r2, thick, spoke, spring, raised, bore, holes=(), at_z=0, outline=None, bead=.005):
    """Wheel disc with twelve pointed openings, each with a raised moulding."""
    def spin(line, a):
        c, s = math.cos(a), math.sin(a)
        return [(x * c - y * s, x * s + y * c) for x, y in line]
    turns = [2 * pi * i / 12 for i in range(12)]
    opening = window(r1, spoke, spring)
    plate(surface, outline or circle(r2, 96), thick, (0, 0, at_z), holes=[spin(opening, a) for a in turns] + [circle(bore, 40)] + [spin(h, a) for h in holes for a in turns], edge=.002)
    for a in turns:
        plate(surface, spin(window(r1, spoke, spring, bead), a), thick + 2 * raised, (0, 0, at_z), holes=[spin(window(r1, spoke, spring, .0002), a)], edge=.0018, rounds=1)


def rim(x):
    """Cast wheel: rose of twelve openings, flange for the moulds, hub with a key."""
    with placed((x, 0, 0), EAST):
        rose("iron_cast", .098, .377, .012, .017, .262, .004, .06, holes=[circle(.0105, 20, polar(.3475, pi / 2 + rad(15)))])
        out = lathe("iron_cast", [(.3725, -.023), (.3835, -.023), (.3835, .023), (.3725, .023), (.3725, .009), (.367, .005), (.367, -.005), (.3725, -.009), (.3725, -.023)], sides=120, rounds=1, edge=.0015)
        lathe("iron_cast", [(.0385, -.045), (.062, -.045), (.066, -.040), (.066, -.022), (.072, -.014), (.086, -.0055), (.090, -.0055), (.090, .0055), (.086, .0055), (.072, .014),
                            (.066, .022), (.066, .040), (.062, .045), (.0385, .045), (.0385, -.045)], sides=64, edge=.0015)
    return out


def mould():
    """An open mould of bronze: sloping walls, a lip all round, ribs, two feet on the rims. z points away from the axle."""
    def ring(x, y, z, corner):
        return [(a, b, z) for a, b in soft_rect(x, y, corner)]
    loft("bronze", [ring(.506, .110, .4045, .012), ring(.512, .117, .408, .015), ring(.530, .138, .489, .018), ring(.546, .156, .490, .024), ring(.546, .156, .500, .024),
                    ring(.508, .118, .500, .012), ring(.488, .094, .419, .010)], edge=.0022)
    for s in (-1, 1):
        for x in (-.232, -.09, 0, .09, .232):
            plate("bronze", [(.054, .410), (.0615, .410), (.0765, .4895), (.060, .4895)], .007, (x, 0, 0), at((0, 0, 0), Matrix(((0, 0, 1, 0), (s, 0, 0, 0), (0, 1, 0, 0), (0, 0, 0, 1)))), edge=.0015, rounds=1)
        for y in (-.030, .030):
            plate("bronze", [(.250, .410), (.2565, .410), (.2715, .4895), (.255, .4895)], .007, (0, y, 0), Matrix(((s, 0, 0, 0), (0, 0, 1, 0), (0, 1, 0, 0), (0, 0, 0, 1))), edge=.0015, rounds=1)
    for x in (-.165, .165):
        arc = [(q * math.sin(t), q * math.cos(t)) for q in (.3835,) for t in (-.222 + .444 * i / 8 for i in range(9))]
        foot = arc + [(.0835, .3925), (.0625, .3925), (.054, .400), (.054, .4085), (-.054, .4085), (-.054, .400), (-.0625, .3925), (-.0835, .3925)]
        plate("bronze", foot, .040, (x, 0, 0), Matrix(((0, 0, 1, 0), (1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 0, 1))), edge=.0018)
        for s in (-1, 1):
            t = .0725
            bolt((x, s * t, .3925), UP, .0135, "steel", washer=False)
            a = s * .1875
            with placed((x, .3725 * math.sin(a), .3725 * math.cos(a)), towards((0, -math.sin(a), -math.cos(a)))):
                plate("steel", circle(.0085, 6), .008, (0, 0, .0045), edge=.001, rounds=1)


def bar(place=(0, 0, 0), turn=None, surface="iron_forged", grow=0, z0=.4195, high=.0785):
    """A cast bar as it lies in the mould, wide side outwards."""
    def ring(x, y, z, c):
        return [(a, b, z) for a, b in soft_rect(x + grow, y + grow, c)]
    return loft(surface, [ring(.476, .083, z0, .008), ring(.485, .091, z0 + .004, .011), ring(.500, .110, z0 + high - .004, .012), ring(.492, .102, z0 + high, .010), ring(.470, .080, z0 + high - .0015, .010), ring(.440, .050, z0 + high - .004, .008)], place, turn, edge=.0015)


def axle():
    lathe("steel", [(0, -.976), (.004, -.975), (.008, -.971), (.009, -.966), (.009, -.944), (.012, -.942), (.012, -.938), (.0175, -.936), (.0175, -.881), (.0205, -.879), (.0205, -.856), (.024, -.854), (.024, -.700), (.028, -.698), (.028, -.598), (.035, -.594), (.035, -.46), (.040, -.455), (.040, -.225), (.0385, -.222),
                    (.0385, .222), (.040, .225), (.040, .455), (.035, .46), (.035, .594), (.026, .598), (.026, .652), (.012, .654), (.012, .676), (0, .678)], (0, 0, 0), Y90, sides=48, edge=.001)
    for s in (-1, 1):       # collars that keep the axle from wandering, and the keys of the two rims
        lathe("steel", [(.0405, 0), (.058, 0), (.060, .002), (.060, .018), (.058, .020), (.0405, .020), (.0405, 0)], (s * .47 - .010, 0, 0), Y90, sides=48, edge=.001)
        box("steel", (.034, .010, .011), (s * .222, 0, .0415), edge=.0015)
        with placed((s * .47, 0, 0), turned(rad(40))):
            lathe("steel", [(0, .0585), (.006, .0585), (.006, .066), (.0045, .0675), (0, .0675)], sides=16, edge=.0006)
    lathe("iron_cast", [(.0385, -.119), (.050, -.119), (.050, -.105), (.045, -.095), (.045, .095), (.050, .105), (.050, .119), (.0385, .119), (.0385, -.119)], (0, 0, 0), Y90, sides=48, edge=.0015)


def cam_line():
    """Twelve hollows between twelve round crests."""
    line = []
    for i in range(360):
        far = ((i + 15) % 30 - 15) / 12.5
        line.append(polar(.130 - .028 * (.5 + .5 * math.cos(pi * far) if abs(far) < 1 else 0), rad(i)))
    return line


def escape_line():
    """Twelve pointed teeth that lean the way they go (to the left at the top, seen from the west)."""
    line, low = [], R_ESC - .040
    for i in range(12):
        a = rad(52.5 + 30 * i)
        back = curve([(low, -15.0), (low + .009, -9.5), (low + .024, -4.4), (R_ESC, -1.0)], 4)
        line += [polar(r, a + rad(t)) for r, t in back] + [polar(R_ESC, a)]
        line += [polar(r, a + rad(t)) for r, t in ((low + .006, -4.2), (low + .0015, -4.0), (low, -2.6), (low, 3), (low, 9))]
    return line


def wheel():
    with moving("mould_wheel", (0, Y, Z), spin="x", ratio=-1 / 12, steps=12, overswing=1.5):
        axle()
        for x in (-.165, .165):
            rim(x)
        for i in range(12):
            with placed((0, 0, 0), around(30 * i)):
                mould()
        # escape wheel, held by a collar and a nut
        with placed((BEAT, 0, 0), WEST):
            rose("brass", .040, 0, .009, .0065, .098, .0015, .0177, outline=escape_line(), bead=.0025)
            lathe("brass", [(.0177, -.020), (.026, -.020), (.028, -.018), (.028, -.008), (.034, -.0045), (.034, .0045), (.028, .006), (.0265, .009), (.0177, .009), (.0177, -.020)], sides=40, edge=.0008)
            for k in range(6):
                rivet((*polar(.0312, k * pi / 3), .0045), radius=.0022, surface="steel")
        plate("steel", circle(.027, 6), .013, (BEAT - .0275, 0, 0), Y90, edge=.0015)
        ratchet()
        # cam for the stopper
        with placed((CAM, 0, 0), EAST):
            plate("steel", cam_line(), .013, holes=[circle(.026, 32)] + [circle(.0135, 20, polar(.074, rad(30 * k))) for k in range(12)], edge=.0018)
            lathe("iron_cast", [(.026, -.026), (.042, -.026), (.044, -.024), (.044, -.012), (.050, -.0075), (.050, .0075), (.044, .012), (.044, .024), (.042, .026), (.026, .026), (.026, -.026)], sides=40, edge=.001)
        nut((.654, 0, 0), E_, .030, "steel")


def bars():
    """Seven bars on their way round: from white over red to dark. Each is a node round the same axle, so that the
    game can take it one step on and change its glow."""
    def soft(z, grow, surface, high):
        return loft(surface, [[(a, b, z) for a, b in soft_rect(.468 - grow, .078 - grow, .008)], [(a, b, z + high) for a, b in soft_rect(.464 - grow, .074 - grow, .007)]], edge=.0008)
    looks = (("hot", 0, None), ("hot", 0, None), ("fire", 0, None), ("hot_red", 0, None), ("iron_forged", 0, "hot_red"), ("iron_forged", .034, "hot_red"), ("iron_forged", 0, None))
    for i, (skin, less, heart) in enumerate(looks):
        with moving(f"bar_{i}", (0, Y, Z), spin="x", ratio=-1 / 12, steps=12, step=i, heat=round(max(0, 1 - i / 6), 2)):
            with placed((0, 0, 0), around(30 * i)):
                if i:
                    bar(surface=skin)
                    if heart:       # the edges go dark first
                        soft(.4945, less, heart, .0018)
                else:               # still filling: a flat pool, with rings where the stream goes in
                    def ring(x, y, z, c):
                        return [(a, b, z) for a, b in soft_rect(x, y, c)]
                    loft(skin, [ring(.480, .086, .4205, .010), ring(.5045, .1135, .487, .012), ring(.499, .109, .4855, .010)], edge=0)
                    lathe(skin, [(.036, -.001), (.030, .0018), (.024, 0), (.019, .0022), (.014, .0002), (0, .0002)], (0, -.020, .4858), sides=32)
    with moving("bar_out", (0, 2.02, 1.0), slide="y", amount=.6):
        # it lies on its wide side
        with placed((0, 0, .498), turned(pi)):
            bar()


def stream():
    """From the lip into the mould on top: flat on the lip, round while it falls."""
    lip, end = V((0, 1.524, 2.224)), 2.1045
    with moving("stream", tuple(lip), shows="stopper"):
        rings = []
        for i in range(15):
            t = i / 14
            y, z = .074 * t ** .62, (end - lip.z) * t ** 1.55
            wide, thick = .0145 * (1 - t) ** 2.0 + .0088 - .002 * t, .0078 - .0008 * t
            d = V((0, .074 * .62 * max(t, .03) ** -.38, (end - lip.z) * 1.55 * t ** .55)).normalized()
            n = V((0, -d.z, d.y))
            rings.append([tuple(V((0, y, z)) + V((1, 0, 0)) * wide * math.cos(a) + n * thick * math.sin(a)) for a in (2 * pi * k / 20 for k in range(20))])
        loft("hot", rings, edge=0)
    mark("light_1", (0, 1.70, 2.20))


# ------------------------------------------------------------------------------------------------ drive end and clock

TOOTH = rad(2)                 # where the click rests in the ratchet, seen from the west


def ratchet():
    """24 teeth, steep behind; the click falls in after each half swing."""
    with placed((CLICK, 0, 0), WEST):
        line = []
        for i in range(24):
            a = TOOTH + 2 * pi * i / 24
            line += [polar(.0855, a - .002), polar(.100, a + .012), polar(.0995, a + .030)] + [polar(.0995 - .014 * t, a + .030 + (2 * pi / 24 - .036) * t) for t in (.35, .7)]
        plate("steel", line, .012, holes=[circle(.0283, 32)] + [circle(.0105, 20, polar(.062, 2 * pi * i / 12)) for i in range(12)], edge=.001)
        lathe("steel", [(.0282, -.022), (.043, -.022), (.045, -.020), (.045, .020), (.043, .022), (.0282, .022), (.0282, -.022)], sides=40, edge=.001)
    with placed((CLICK - .016, 0, 0), turned(rad(-60))):
        lathe("steel", [(0, .044), (.006, .044), (.006, .051), (.0045, .0525), (0, .0525)], sides=16, edge=.0006)


def click():
    """It turns on the southern lower pillar and lies in the ratchet by its own weight."""
    pivot, touch = V((.150, 1.516 - Z)), V(polar(.0874, TOOTH - .012))
    with moving("click", (CLICK, Y - pivot.x, 1.516), swing="x", amount=7, steps=24):
        with placed((0, 0, 0), WEST):
            d = touch - pivot
            n = V((-d.y, d.x)).normalized()
            up = d.normalized()
            tip_ = [d + up * 0, d - V(polar(1, TOOTH)) * -.012, d + n * -.017 - up * .012]
            body = [tuple(tip_[0]), tuple(tip_[1])] + curve([tuple(tip_[1]), tuple(d * .62 - n * .019), tuple(d * .3 - n * .017), polar(.022, math.atan2(-n.y, -n.x))], 6)[1:-1]
            a0 = math.atan2(-n.y, -n.x)
            body += [polar(.022, a0 - (2 * pi - pi) * i / 12) for i in range(13)] + curve([polar(.022, a0 - pi), tuple(d * .35 + n * .011), tuple(d * .7 + n * .004), tuple(tip_[0])], 6)[1:-1]
            tube("steel", (0, 0, -.019), (0, 0, .019), .0126, .006, sides=28)
            plate("iron_forged", body, .010, holes=[circle(.0129, 24)], edge=.0012)
            lathe("bronze", [(.0128, -.012), (.0185, -.012), (.0185, .012), (.0128, .012), (.0128, -.012)], sides=28, edge=.0008)


def drive_end():
    # bevel wheel, loose on the axle, with the spring cage behind it
    with moving("bevel_wheel", (APEX, Y, Z), spin="x", ratio=-1 / 12):
        with placed((0, 0, 0), turned(0, -pi / 2)):
            bevel_wheel("bronze", 48, 12, .006, .026, .0245, .007, hub=.040)
            z0 = .036 + 1.25 * .006 * .97 + .007
            for a, b in ((z0 - .001, z0 + .005), (z0 + .052, z0 + .057)):
                tube("brass", (0, 0, a), (0, 0, b), .080, .0245, sides=64, edge=.001)
            for k in range(8):
                lathe("brass", [(.004, 0), (.0028, .006), (.0028, .018), (.0042, .0235), (.0028, .029), (.0028, .041), (.004, .047)],
                      (*polar(.074, k * pi / 4 + .2), z0 + .005), sides=12)
                rivet((*polar(.074, k * pi / 4 + .2), z0 + .057), radius=.0045, surface="steel")
            turns, count = 6.5, 170
            line = [(*polar(.0285 + .0375 * i / count, 2 * pi * turns * i / count), z0 + .0285) for i in range(count + 1)]
            sweep("steel", line, rect(.0016, .036))
    # pinion on the head of the upright shaft
    with moving("bevel_pinion", (APEX, Y, Z), spin="z", ratio=1 / 3):
        with placed((0, 0, 0), turned(pi)):         # it stands below the meeting point
            bevel_wheel("steel", 12, 48, .006, .026, .0115, .004, phase=pi / 12, hub=.022, hub_long=.012)
            lathe("steel", [(0, .124), (.0085, .124), (.0115, .128), (.0115, .300), (0, .300)], sides=32, edge=.001)
            lathe("steel", [(.0117, .231), (.022, .231), (.022, .243), (.0117, .243), (.0117, .231)], sides=32, edge=.001)
            lathe("iron_cast", [(.0117, .296), (.023, .296), (.025, .300), (.025, .322), (.030, .330), (.046, .335), (.048, .337), (.048, .3485), (.046, .350), (0, .350)], sides=40, edge=.001)
            for k in range(4):
                bolt((*polar(.037, k * pi / 2 + .4), .3355), DOWN, .0095, "steel")


def clock_plate():
    """The front plate of the movement on four turned pillars, and the bar inside the frame that carries the upper two."""
    spread = ((-.150, 1.516), (.150, 1.516), (-.098, Z_ANCHOR), (.098, Z_ANCHOR))
    half = .36
    with placed((-STAND, Y, 0), WEST):      # bar across the west frame
        reach = leg_at(Z_ANCHOR) - BAND / 2 + .003
        line = [(-reach, Z_ANCHOR - .030), (-reach + .05, Z_ANCHOR - .013), (-.13, Z_ANCHOR - .015), (-.06, Z_ANCHOR - .015), (0, Z_ANCHOR - .024)]
        low = curve(line, 5)
        plate("iron_cast", low + [(-x, y) for x, y in low[-2::-1]] + [(x, 2 * Z_ANCHOR - y) for x, y in ([(-x, y) for x, y in low] + low[-2::-1])], .014,
              holes=[circle(.0105, 20, (0, Z_ANCHOR))])
        for s in (-1, 1):
            lathe("iron_cast", [(.0, -.010), (.018, -.010), (.018, .010), (0, .010)], (s * .098, Z_ANCHOR, 0), sides=32, edge=.0015)
        lathe("bronze", [(.0072, -.014), (.017, -.014), (.017, -.0075), (.0105, -.0075), (.0105, .0075), (.017, .0075), (.017, .014), (.0072, .014), (.0072, -.014)], (0, Z_ANCHOR, 0), sides=28, edge=.0008)
        for s in (-1, 1):
            lathe("iron_cast", [(0, -.0105), (.018, -.0105), (.018, .0105), (0, .0105)], (s * .150, 1.516, 0), sides=32, edge=.0015)
    a, b = -STAND - .0105, PLATE + .007
    long = a - b
    shape = [(0, 0), (.0135, 0), (.0135, .008), (.0085, .013), (.0085, .020), (.0115, .024), (.0075, .032), (.0068, long * .32), (.0095, long * .45), (.0125, long * .5)]
    shape += [(r, long - z) for r, z in reversed(shape[:-1])]
    with placed((0, Y, 0)):
        for y, z in spread:
            lathe("steel", shape, (a if z < 1.6 else a + .0005, y, z), W_, sides=28, edge=.0007)
            nut((b - .014, y, z), W_, .015, "steel")
            nut((-STAND + .0105, y, z), E_, .015, "steel")
    with placed((PLATE, Y, 0), WEST):
        za = Z_ANCHOR
        out = curve([(0, 1.352), (-.022, 1.355), (-.036, 1.372), (-.036, 1.44), (-.062, 1.482), (-.110, 1.493), (-.150, 1.492)], 5)[1:] + [polar(.024, t, (-.150, 1.516)) for t in (rad(-110 - 25 * i) for i in range(0, 6))]
        out += curve([(-.157, 1.548), (-.128, 1.62), (-.116, 1.72), (-.119, za - .020)], 6) + [polar(.024, t, (-.098, za)) for t in (rad(-160 - 22 * i) for i in range(1, 5))]
        out += curve([(-.092, za + .026), (-.050, za + .046), (-.018, za + .085), (0, za + .125)], 6)[:-1]
        outer = out + [(0, za + .125)] + [(-x, y) for x, y in reversed(out)] + [(0, 1.352)]
        # openings: a round one for the axle's boss stays, a pointed one above and a pair below
        upper = pointed(.150, 1.735, 8, .60)
        upper = [p for p in upper] + [(-x, y) for x, y in curve([(-.075, 1.72), (-.074, 1.690), (-.052, 1.672), (-.025, 1.668), (0, 1.674)], 5)] + curve([(-.075, 1.72), (-.074, 1.690), (-.052, 1.672), (-.025, 1.668), (0, 1.674)], 5)[::-1][1:]
        pair = [curve([(s * .094, 1.655), (s * .060, 1.632), (s * .047, 1.600), (s * .030, 1.572), (s * .018, 1.553), (s * .070, 1.535), (s * .122, 1.545), (s * .112, 1.60), (s * .094, 1.655)], 4)[:-1] for s in (-1, 1)]
        plate("iron_cast", outer, .014, holes=[upper, *pair, circle(.0245, 28, (0, Z)), circle(.0105, 20, (0, za))], edge=.0025)
        lathe("bronze", [(.0207, -.012), (.033, -.012), (.033, -.0075), (.0245, -.0075), (.0245, .0075), (.032, .0075), (.032, .010), (.0207, .010), (.0207, -.012)], (0, Z, 0), sides=36, edge=.0008)
        lathe("bronze", [(.0072, -.012), (.017, -.012), (.017, -.0075), (.0105, -.0075), (.0105, .0075), (.017, .0075), (.017, .012), (.0072, .012), (.0072, -.012)], (0, za, 0), sides=28, edge=.0008)
    # bearing arm for the pinion shaft
    arm = APEX - PLATE - .007
    with placed((APEX, Y, 1.405)):
        eye = [polar(.026, t) for t in (rad(-115 + 230 * i / 16) for i in range(17))]
        plate("iron_cast", eye + [(-arm + .010, .015), (-arm + .004, .026), (-arm + .004, -.026), (-arm + .010, -.015)], .016, holes=[circle(.0165, 24)], edge=.002)
        lathe("bronze", [(.0118, -.014), (.022, -.014), (.022, -.0085), (.0165, -.0085), (.0165, .0085), (.022, .0085), (.022, .011), (.0118, .011), (.0118, -.014)], sides=28, edge=.0007)
        box("iron_cast", (.009, .056, .078), (-arm + .0045, 0, -.006), edge=.002)
        plate("iron_cast", curve([(-arm + .008, -.042), (-arm + .020, -.026), (-arm + .050, -.012), (-.024, -.0075)], 5) + [(-arm + .008, -.0075)], .009, turn=X90, edge=.0015)
        for y in (-.017, .017):
            bolt((-arm - .014, y, -.028), W_, .011, "steel")
            bolt((-arm - .014, y, .020), W_, .011, "steel")


def anchor_line():
    """The anchor: two nibs with sloping faces, round their own pivot, and slim curved arms. Pivot at (0, 0), y up."""
    pivot, slope = V((0, D_ANCHOR)), .0048

    def polar_of(angle, r):
        d = V(polar(r, rad(angle))) - pivot
        return d.length, math.degrees(math.atan2(d.y, d.x))
    out = []
    # right side: the tooth comes from below, meets the outer corner first
    (ra, ta), (rb, tb) = polar_of(47.8, R_ESC + slope + .0009), polar_of(57.2, R_ESC - slope + .0009)
    right = curve([(ra, -18), (ra * .95, -7), (.112, 7), (.075, 18), (.043, 28), (.0235, 50)], 5)
    inside = curve([(.0235, -55), (.043, -3), (.075, 2), (.106, -7), (rb * .985, -16), (rb, -23)], 5)
    out += [polar(.0235, rad(t)) for t in (-90, -76)] + [polar(r, rad(t)) for r, t in inside] + [polar(rb, rad(t)) for t in (-26, -31)] + [polar(rb, rad(tb))]
    out += [polar(ra, rad(ta))] + [polar(ra, rad(t)) for t in (-32, -26, -21)] + [polar(r, rad(t)) for r, t in right]
    (ra, ta), (rb, tb) = polar_of(122.8, R_ESC + slope), polar_of(132.2, R_ESC - slope)
    out += [polar(.0235, rad(t)) for t in (62, 76, 90, 104, 118)]
    outer = curve([(.0235, 130), (.043, 152), (.075, 162), (.112, 173), (rb * .95, 187), (rb, 198)], 5)
    inner = curve([(ra, 203), (ra * .985, 196), (.106, 187), (.075, 178), (.043, 183), (.0235, 235)], 5)
    out += [polar(r, rad(t)) for r, t in outer] + [polar(rb, rad(t)) for t in (201, 206, 212)] + [polar(rb, rad(tb))]
    out += [polar(ra, rad(ta))] + [polar(ra, rad(t)) for t in (211, 206)] + [polar(r, rad(t)) for r, t in inner] + [polar(.0235, rad(256))]
    return out


def clock():
    with moving("anchor", (BEAT, Y, Z_ANCHOR), swing="x", amount=5, steps=12):
        with placed((0, 0, 0), WEST):
            plate("steel", anchor_line(), .011, holes=[circle(.0072, 20)], edge=.0012)
            lathe("brass", [(.0072, -.013), (.013, -.013), (.0145, -.011), (.0145, .013), (.013, .015), (.0072, .015), (.0072, -.013)], sides=28, edge=.0007)
            lathe("steel", [(0, -.386), (.007, -.386), (.007, .066), (.005, .067), (.005, .080), (0, .081)], sides=24, edge=.0006)
            lathe("steel", [(.007, -.349), (.0105, -.347), (.0105, -.053), (.007, -.051)], sides=24)
    with moving("pendulum", (PEND, Y, Z_ANCHOR), swing="x", amount=5, steps=12):
        with placed((0, 0, 0), WEST):
            lathe("brass", [(.0072, -.012), (.017, -.012), (.019, -.010), (.019, .010), (.017, .012), (.0072, .012), (.0072, -.012)], sides=32, edge=.0008)
            lathe("brass", [(0, .012), (.014, .012), (.014, .017), (.011, .021), (.005, .0235), (.005, .027), (.0065, .030), (.005, .034), (0, .036)], sides=24, edge=.0006)
        lathe("brass", [(0, -.068), (.0075, -.068), (.0085, -.064), (.0085, -.052), (.0065, -.046), (.0075, -.030), (.0095, -.012), (0, -.012)], sides=24, edge=.0006)
        # the rod opens into two pointed arches, where the axle goes through
        with placed((0, 0, -D_ANCHOR), WEST):
            def vesica(by):
                arch = pointed(.104 + 2 * by, 0, 12, (.104 * 1.15 + by) / (.104 + 2 * by))
                return arch + [(x, -y) for x, y in arch[-2:0:-1]]
            plate("steel", vesica(.009), .0065, holes=[vesica(0)], edge=.0012)
            for s in (-1, 1):
                plate("brass", vesica(.0062), .002, (0, 0, s * .0036), holes=[vesica(.0028)], edge=.0004)
        high = tip(.104, 0, 1.15) + .006
        for a, b in ((-.058, -D_ANCHOR + high), (-D_ANCHOR - high, -.800)):
            box("steel", (.0045, .0115, a - b), (0, 0, (a + b) / 2), edge=.0012, grain=2)
        for z in (-.063, -.788):
            rivet((-.0085 if z > -.1 else -.0066, 0, z), W_, .0032, "steel")
        # bob: a bronze lens, with a gear raised on its face
        with placed((0, 0, -.900), WEST):
            half = [(.1015, .0032), (.099, .0055), (.092, .0075), (.090, .0062), (.086, .0068), (.070, .0125), (.050, .0175), (.047, .0168), (.044, .0185), (.022, .0215), (0, .0222)]
            lathe("bronze", [(r, -z) for r, z in reversed(half)] + half, sides=72)
            teeth = []
            for i in range(12):
                a = 2 * pi * i / 12
                teeth += [polar(r, a + rad(t)) for r, t in ((.0285, -9.5), (.037, -5.5), (.037, 5.5), (.0285, 9.5))]
            for s in (-1, 1):
                plate("brass", teeth, .007, (0, 0, s * .0195), holes=[circle(.020, 24)], edge=.0012)
                lathe("brass", [(0, 0), (.0125, 0), (.0125, .003), (.008, .0065), (0, .0075)], (0, 0, s * .0215), turned(pi) if s < 0 else None, sides=24, edge=.0006)
        lathe("brass", [(0, .092), (.0105, .092), (.0105, .100), (.0075, .104), (.0066, .130), (0, .130)], (0, 0, -.900), sides=24, edge=.0006)
        lathe("steel", [(0, -.150), (.0035, -.150), (.004, -.147), (.004, -.09), (0, -.09)], (0, 0, -.900), sides=16)
        for z, r in ((-.128, .015), (-.139, .012)):
            plate("brass", [polar(r * (1 if k % 2 else .93), k * pi / 24) for k in range(48)], .009 if r > .013 else .006, (0, 0, -.900 + z), edge=.0005)


# ------------------------------------------------------------------------------------------------ stopper

def stopper():
    line = cam_line()
    roll = .020
    lift = min(h for h in (i / 5000 for i in range(570, 900)) if min(math.dist((0, h), p) for p in line) >= roll)
    leg = leg_at(1.80)
    pivot, tip_y, tip_z = (Y + leg, 1.800), Y, Z + lift + .0004
    # follower: from a stud in the leg to the roller on the cam
    a = STAND + .007
    lathe("steel", [(0, -.034), (.0085, -.034), (.0085, 0), (.019, 0), (.019, .004), (.0145, .010), (.0145, CAM - a - .0165), (.0098, CAM - a - .016), (.0098, CAM - a + .016), (.006, CAM - a + .017), (.006, CAM - a + .032), (0, CAM - a + .032)], (a, *pivot), E_, sides=24, edge=.0008)
    nut((STAND - .007, *pivot), W_, .018)
    nut((CAM + .0162, *pivot), E_, .015, "steel")
    lathe("iron_cast", [(0, -.0095), (.021, -.0095), (.021, .0095), (0, .0095)], (STAND, *pivot), E_, sides=32, edge=.0015)
    d = V((tip_y - pivot[0], tip_z - pivot[1]))
    angle, long = math.atan2(d.y, d.x), d.length
    share = (Y_PUSH - pivot[0]) / d.x
    push_low = pivot[1] + d.y * share
    with moving("follower", (CAM, *pivot), swing="x", amount=-round(math.degrees(.028 / long), 2), steps=12):
        with placed((0, 0, 0), EAST @ turned(0, 0, angle)):
            shape = two_eyes(.024, .013, long, .55)
            for s in (-1, 1):
                plate("iron_forged", shape, .006, (0, 0, s * .0125), holes=[circle(.0099, 20), circle(.0052, 16, (long, 0)), circle(.0052, 16, (long * share, 0))] if s else None, edge=.0014)
            lathe("bronze", [(.0099, -.0094), (.019, -.0094), (.019, .0094), (.0099, .0094), (.0099, -.0094)], sides=24, edge=.0007)
            lathe("steel", [(.0053, -.009), (.010, -.009), (.010, -.0075), (roll - .0015, -.0075), (roll, -.006), (roll, .006), (roll - .0015, .0075), (.010, .0075), (.010, .009), (.0053, .009), (.0053, -.009)], (long, 0, 0), sides=32)
            for q in (long, long * share):
                lathe("steel", [(0, -.0195), (.008, -.0195), (.008, -.0155), (.0051, -.0155), (.0051, .0158), (.0075, .0158), (.0075, .0182), (0, .0195)], (q, 0, 0), sides=20, edge=.0006)
    # push rod with an adjusting nut
    top = Z_ROCK
    with moving("push_rod", (CAM, Y_PUSH, push_low), slide="z", amount=round(.028 * share, 4), steps=12):
        h = top - push_low
        lathe("steel", [(0, .010), (.009, .010), (.009, .030), (.0065, .036), (.0065, h * .40), (.0055, h * .40), (.0055, h * .52), (.0065, h * .52), (.0065, h - .036), (.009, h - .030), (.009, h - .010), (0, h - .010)], sides=20, edge=.0006)
        for z in (0, h):
            with placed((0, 0, z), EAST):
                lathe("steel", [(.0052, -.009), (.0085, -.009), (.0125, -.006), (.0125, .006), (.0085, .009), (.0052, .009), (.0052, -.009)], sides=24, edge=.0008)
        plate("brass", circle(.0125, 6), .042, (0, 0, h * .46), edge=.0012)
        for s in (-1, 1):
            plate("steel", circle(.0115, 6), .007, (0, 0, h * .46 + s * .0252), edge=.0008)
    # rocker shaft with its two arms and the weight that opens the stopper
    fall = .028 * share / (Y_PUSH - Y)
    with moving("stopper_lever", (0, Y, Z_ROCK), swing="x", amount=round(math.degrees(fall), 2), steps=12):
        lathe("steel", [(0, -.602), (.016, -.602), (.018, -.600), (.018, .652), (.012, .654), (.012, .668), (0, .668)], turn=Y90, sides=28, edge=.0008)
        for x in (-.592, .588):
            lathe("steel", [(.0181, -.007), (.029, -.007), (.029, .007), (.0181, .007), (.0181, -.007)], (x, 0, 0), Y90, sides=28, edge=.001)
        with placed((CAM, 0, 0), EAST):
            for s in (-1, 1):
                plate("iron_forged", two_eyes(.032, .013, Y_PUSH - Y, .55), .006, (0, 0, s * .0125), holes=[circle(.0182, 24), circle(.0052, 16, (Y_PUSH - Y, 0))], edge=.0014)
            tube("iron_forged", (0, 0, -.020), (0, 0, .020), .0285, .0182, edge=.001)
            lathe("steel", [(0, -.0195), (.008, -.0195), (.008, -.0155), (.0051, -.0155), (.0051, .0158), (.0075, .0158), (.0075, .0182), (0, .0195)], (Y_PUSH - Y, 0, 0), sides=20, edge=.0006)
        with placed((0, 0, 0), EAST):
            reach = Y - Y_STOP
            for s in (-1, 1):
                plate("iron_forged", two_eyes(.036, .014, reach, .60), .007, (0, 0, s * .0095), turned(0, pi), holes=[circle(.0182, 24), circle(.0062, 16, (reach, 0))], edge=.0016)
            lathe("iron_forged", [(.0182, -.034), (.031, -.034), (.033, -.032), (.033, .032), (.031, .034), (.0182, .034), (.0182, -.034)], sides=36, edge=.001)
            lathe("steel", [(0, -.018), (.0095, -.018), (.0095, -.0135), (.0061, -.0135), (.0061, .0138), (.009, .0138), (.009, .0165), (0, .018)], (-reach, 0, 0), sides=20, edge=.0006)
            lathe("steel", [(0, -.0135), (.007, -.0135), (.007, .0135), (0, .0135)], (-reach * .5, 0, 0), sides=16, edge=.0006)
            tube("iron_forged", (-reach * .5, 0, -.0062), (-reach * .5, 0, .0062), .012, .0068, sides=20, edge=.0008)
        # tail with a turned weight, held by a wing screw
        lathe("iron_forged", [(0, .030), (.0135, .030), (.0135, .040), (.0095, .046), (.0095, .262), (.0125, .266), (.0125, .272), (.006, .279), (0, .281)], turn=towards((0, 1, 0)), sides=24, edge=.0008)
        lathe("iron_cast", [(.0097, .150), (.022, .150), (.024, .154), (.024, .160), (.036, .166), (.046, .178), (.049, .192), (.046, .206), (.036, .218), (.024, .224), (.024, .230), (.022, .234), (.0097, .234), (.0097, .150)], turn=towards((0, 1, 0)), sides=48, edge=.0008)
    # stopper rod: a clay head on an iron rod, hung in the lever
    foot = 2.251 + fall * (Y - Y_STOP)
    with moving("stopper_rod", (0, Y_STOP, Z_ROCK), slide="z", amount=round(-fall * (Y - Y_STOP), 4), steps=12):
        with placed((0, 0, 0), EAST):
            lathe("iron_forged", [(.0062, -.0058), (.0145, -.0058), (.0145, .0058), (.0062, .0058), (.0062, -.0058)], sides=24, edge=.0008)
        z = foot - Z_ROCK
        lathe("iron_forged", [(0, z + .050), (.0085, z + .050), (.0085, -.024), (.0055, -.012), (0, -.012)], sides=20, edge=.0006)
        lathe("lime", [(0, z), (.012, z + .001), (.022, z + .006), (.030, z + .016), (.034, z + .030), (.034, z + .058), (.030, z + .070), (.020, z + .078), (0, z + .078)], sides=32, edge=.002)
        lathe("iron_forged", [(.0085, z + .076), (.0205, z + .076), (.0205, z + .083), (.012, z + .088), (.0085, z + .088)], sides=24, edge=.0008)


def make():
    for x in (-STAND, STAND):
        side(x)
    for y in (Y - HALF - BAND / 2, Y + HALF + BAND / 2):
        tie(y, .62, .011)
    keepers()
    wheel()
    bars()
    stream()
    click()
    drive_end()
    clock_plate()
    clock()
    stopper()
