"""The mould wheel as a clock dial, facing north, under its canopy of forged bars.

How it works: the cross shaft turns all the time. Its bevel wheel sits loose on the axle and winds a flat spring in a
small cage; the spring pushes the axle. The anchor in the tip of the canopy holds one of twelve pins on the front rim and
lets the wheel go on by half a step for each half swing of the pendulum: one full swing, one step, one bar. A ratchet and
its click behind the wheel keep it from falling back. Beside the ratchet a cam with twelve hollows lifts a lever while
the wheel moves, which shuts the stopper; when a mould stands under the spout the roller falls into a hollow and the
weight opens the stopper. Two rails keep the bars in their moulds until they hang over the belt.

Seen from the north the wheel turns with the clock: hot moulds go down on the west side, the right hand of the player.

Where others touch this part:
  axle          along y at x 0, z 1.80; wheel y 1.30 to 1.80, radius 0.62
  cross shaft   along x at y 1.10, z 1.80, radius 0.018. It turns by 1/3 round x for one turn of the main shaft. It ends at
                x -0.60 in half a coupling: a forged disc of radius 0.046, four square nails on the diagonals
  spout         metal leaves the lip at LIP; the stopper falls into the trough at (0, STOP_Y, STOP_Z)
  belt          surface z 1.0, from y 1.30

Extras of the nodes: steps = how many of these moves in one turn of the mould wheel. The rest pose is the wheel standing
still with the stopper open. Follower, push rod, lever, weight and stopper rod go to their amount while the wheel moves
(shut) and back to 0; anchor and pendulum swing by the amount to both sides, together. swing is in degrees round y, from
z towards x is positive.
"""
import kit
from kit import *

Y, Z = 1.55, 1.80                   # middle of the wheel
LIP = V((0, 1.524, 2.606))           # where the metal leaves the spout
STOP_Y, STOP_Z = 1.2365, 2.632      # where the stopper meets the trough
SOOT = [((0, 1.45, 2.62), .34, .85), ((0, 1.55, 2.42), .26, .6), ((-.3, 1.55, 2.3), .25, .3), ((0, 1.2, 2.75), .22, .6)]

RIM, FACE = .4865, .215             # middle of the rim ring, its distance from the wheel's middle
HALF_SPAN = math.radians(52.5)      # the anchor spans three and a half of twelve pins
PIN = .009
Z_ANCHOR = Z + RIM / math.cos(HALF_SPAN)
REACH = RIM * math.tan(HALF_SPAN)   # from the anchor's axle to the pin it holds
Y_ANCHOR, Y_PEND = 1.826, 1.878
SWING = 2.2
WIDE, SPRING = 1.66, 1.62           # canopy: clear width, where the arch begins
FRONT_Y, BACK_Y = 1.93, 1.17
Y_HEAD, Y_TAIL = 1.20, 1.00         # the two bearings
Y_CROSS = 1.10
Y_CAM, Y_RATCHET, Y_LEVER, Y_ROD = 1.237, 1.256, 1.2245, 1.2365
BEARER = 1.66                       # height of the bar that carries the cross shaft

FRONT = Matrix(((-1, 0, 0, 0), (0, 0, 1, 0), (0, 1, 0, 0), (0, 0, 0, 1)))   # x to the right, y up, z to a player in the north
TROUGH = Matrix(((0, 1, 0, 0), (0, 0, 1, 0), (1, 0, 0, 0), (0, 0, 0, 1)))   # on the wheel: x along the axle, y along the rim, z outwards
REAR = Matrix(((-1, 0, 0, 0), (0, 0, -1, 0), (0, -1, 0, 0), (0, 0, 0, 1)))   # seen from the furnace, upside down
PINION = Matrix(((0, 0, -1, 0), (1, 0, 0, 0), (0, -1, 0, 0), (0, 0, 0, 1)))
UP, DOWN, NORTH, SOUTH = (towards(d) for d in ((0, 0, 1), (0, 0, -1), (0, 1, 0), (0, -1, 0)))
rad = math.radians


# ------------------------------------------------------------------------------------------------ shapes

def _light(shape):
    """Edges up to 3 mm need only one facet."""
    def made(*a, **more):
        if more.get("edge", 0) and more["edge"] <= .003:
            more.setdefault("rounds", 1)
        return shape(*a, **more)
    return made


def _plain(turned_part):
    """Edges up to 1 mm on turned parts are too small to see: leave them sharp."""
    def made(*a, **more):
        if more.get("edge", .002) <= .001:
            more["edge"] = 0
        return turned_part(*a, **more)
    return made


lathe, plate, tube, box, finish = map(_light, (_plain(lathe), plate, _plain(tube), box, finish))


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
    loft(surface, [ring(bore, low + back), ring(root - .001, low + back), ring(root, low + .001), outer, inner, ring(root * keep - .001, (ro + 1.25 * module * r / long) * keep),
                   ring(hub + .004 if hub + .004 < root * keep * .9 else root * keep * .9, top), ring(bore, top)], closed=True, edge=.0008 if teeth < 20 else 0, rounds=1)
    if hub_long:
        lathe(surface, [(bore, low + back - .002), (hub * 1.12, low + back - .002), (hub, low + back + .006), (hub, low + back + hub_long),
                        (bore, low + back + hub_long), (bore, low + back - .002)], sides=32, edge=.0015)


def evenly(path, step):
    """The same line with points at even distances."""
    path = [V(p) for p in path]
    run = [0]
    for a, b in zip(path, path[1:]):
        run.append(run[-1] + (b - a).length)
    count, out, k = max(2, round(run[-1] / step)), [], 0
    for i in range(count + 1):
        want = run[-1] * i / count
        while k < len(path) - 2 and run[k + 1] < want:
            k += 1
        out.append(path[k].lerp(path[k + 1], (want - run[k]) / max(1e-9, run[k + 1] - run[k])))
    return out


def forged(surface, path, wide, thick, across=(0, 1, 0), ends=("cut", "cut"), marks=.0007, step=.026, shape=None):
    """Flat bar drawn out by hand along a line: `wide` lies along `across`, its faces are a little uneven from the hammer.
    ends: cut, flare (wider and thinner), point (drawn out). shape(0..1) gives factors for both sizes."""
    path = evenly(path, step)
    long, across, rings = sum((b - a).length for a, b in zip(path, path[1:])), V(across), []
    soft = [[dice().uniform(-marks, marks) for _ in range(4)] for _ in range(len(path) // 3 + 3)]     # long gentle waves
    run = 0
    for i, p in enumerate(path):
        d = (path[min(i + 1, len(path) - 1)] - path[max(i - 1, 0)]).normalized()
        run += (p - path[i - 1]).length if i else 0
        n = across.cross(d).normalized()
        a = d.cross(n)
        fw, ft = shape(run / long) if shape else (1, 1)
        for end, far in zip(ends, (run, long - run)):
            near = max(0, 1 - far / min(.07, long * .4))
            if end == "flare":
                fw, ft = fw * (1 + .45 * near ** 2), ft * (1 - .35 * near)
            elif end == "point":
                fw, ft = fw * (1 - .78 * near ** 1.4), ft * (1 - .5 * near)
        t = (1 - math.cos(pi * (i % 3) / 3)) / 2
        off = [a_ + (b_ - a_) * t for a_, b_ in zip(soft[i // 3], soft[i // 3 + 1])]
        x0, x1, y0, y1 = -wide * fw / 2 + off[0] * .5, wide * fw / 2 + off[1] * .5, -thick * ft / 2 + off[2], thick * ft / 2 + off[3]
        c = min(.0032, (y1 - y0) * .26, (x1 - x0) * .26)
        rings.append([p + a * x + n * y for x, y in ((x0 + c, y0), (x1 - c, y0), (x1, y0 + c), (x1, y1 - c), (x1 - c, y1), (x0 + c, y1), (x0, y1 - c), (x0, y0 + c))])
    m, count = len(rings), 8
    faces = [(i * 8 + q, i * 8 + (q + 1) % 8, (i + 1) * 8 + (q + 1) % 8, (i + 1) * 8 + q) for i in range(m - 1) for q in range(8)]
    faces += [tuple(range(7, -1, -1)), tuple(range((m - 1) * 8, m * 8))]
    mesh = raw([p for ring in rings for p in ring], faces)
    layer, du, dv, k = mesh.uv_layers.new(name="UVMap"), dice().random() * 5, dice().random() * 5, 0
    round_ = [0, wide * .9, wide * .95, wide * .95 + thick * .7, wide + thick * .7, 1.9 * wide + thick * .7, 1.95 * wide + thick * .7, 1.95 * wide + 1.4 * thick, 2 * wide + 1.4 * thick]
    for i in range(m - 1):
        for q in range(count):
            for u, v in ((q, i), (q + 1, i), (q + 1, i + 1), (q, i + 1)):
                uv = (round_[u] + du, long * v / (m - 1) + dv)
                layer.data[k].uv = uv[::-1] if surface == "steel" else uv       # the marks of the file run along the bar
                k += 1
    for ring in (rings[0][::-1], rings[-1]):
        for p in ring:
            layer.data[k].uv = ((p - ring[0]).dot(across) + du, (p - ring[0]).length + dv)
            k += 1
    body = bmesh.new()
    body.from_mesh(mesh)
    bmesh.ops.recalc_face_normals(body, faces=body.faces)
    body.to_mesh(mesh)
    body.free()
    return finish(mesh, surface, edge=0, uv=False)


def collar(place, turn, inner, high=.024, thick=.007, wedge=0):
    """A band of iron laid hot round bars that lie together; it shrinks tight. z runs along the bars, inner = clear size
    in x and y. wedge -1 or 1 drives a wedge in on that side of x."""
    x, y = inner
    with placed(place, turn):
        plate("iron_forged", soft_rect(x + 2 * thick, y + 2 * thick, thick * .6, 1), high, holes=[rect(x, y)], edge=.0018)
        box("iron_forged", (thick * .55, y * .55, high * .9), (-(wedge or 1) * (x / 2 + thick * 1.02), 0, 0), edge=.0015)     # the lapped end
        if wedge:
            h = high * 2.3
            points = [(wedge * (x / 2 - .001), -h / 2), (wedge * (x / 2 + .0015), -h / 2), (wedge * (x / 2 + .006), h / 2), (wedge * (x / 2 - .001), h / 2)]
            plate("steel", points, y * .42, turn=X90, edge=.0008)


def cotter(place, turn, through, size=.018):
    """A square-headed stud through two bars, held behind by a wedge. z looks out of the front face."""
    with placed(place, turn):
        lathe("iron_forged", [(0, 0), (size * .86, 0), (size * .80, size * .42), (size * .42, size * .66), (0, size * .70)], turn=turned(0, 0, pi / 4), sides=4, edge=.0008)
        rod("iron_forged", (0, 0, -through - size * 1.35), (0, 0, .001), size * .36, sides=12, edge=.001)
        z = -through - size * .30
        plate("iron_forged", [(-size * .95, -size * .30), (size * 1.05, -size * .30), (size * 1.05, size * .30), (-size * .95, size * .10)], size * .26, (0, 0, z), X90, edge=.0006)


def nail(place, turn=None, size=.012, surface="iron_forged"):
    """Square nail or rivet head, four hammer strokes."""
    here = at(place, turn) @ turned(0, 0, pi / 4 + dice().uniform(-.12, .12))
    kit._repeat(("nail", size, surface), lambda: lathe(surface, [(size * .72, -.0005), (size * .70, size * .22), (size * .30, size * .46), (0, size * .48)], sides=4, edge=.0006), here)


def crook(place, side_, tail, radius=.085, turns=1.45, wide=.026, thick=.010):
    """A bar that runs up along a post, bends outwards and rolls up. The place is where it leaves the post."""
    line = [(0, 0, -tail * (1 - i / 6)) for i in range(6)]
    for i in range(61):
        t = i / 60
        a, r = pi - 2 * pi * turns * t, radius * (1 - t) ** .85 + .011
        line.append((side_ * (radius + .011 + r * math.cos(a)), 0, r * math.sin(a)))
    with placed(place):
        forged("iron_forged", line, wide, thick, ends=("flare", "cut"), step=.0085, marks=.0003, shape=lambda t: (1 - .25 * t, 1 - .42 * t))
    t = .5 / turns * 1.5            # lowest point of the first round
    r = radius * (1 - t) ** .85 + .011
    return V(place) + V((side_ * (radius + .011), 0, -r))


# ------------------------------------------------------------------------------------------------ canopy

BAR, DEEP = .022, .054


def half_arch(by, foot, side_=1, y=0):
    """One side of the canopy from its foot to the tip, `by` outside the clear opening."""
    r = WIDE + by
    a = math.acos((WIDE / 2) / r)
    return [(side_ * (WIDE / 2 + by), y, foot), (side_ * (WIDE / 2 + by), y, SPRING)] + \
           [(side_ * (r * math.cos(a * i / 40) - WIDE / 2), y, SPRING + r * math.sin(a * i / 40)) for i in range(1, 41)]


def arch_at(z, by=0):
    """How far out the arch stands at this height and how much it leans in."""
    if z <= SPRING:
        return WIDE / 2 + by, 0
    a = math.asin((z - SPRING) / (WIDE + by))
    return (WIDE + by) * math.cos(a) - WIDE / 2, a


TIP = SPRING + math.sqrt((WIDE + BAR / 2) ** 2 - (WIDE / 2) ** 2)
TIES = (.62, 1.39, 1.97, 2.45)


def canopy():
    for y in (FRONT_Y, BACK_Y):
        front = y == FRONT_Y
        for s in (-1, 1):
            forged("iron_forged", half_arch(BAR / 2, .215, s, y), DEEP, BAR, marks=.0009)
            if front:                       # a round bar in the inner corner, held by collars
                sweep("iron_forged", evenly(half_arch(-.0085, .235, s, y), .05), .0085, round_=2)
                for z in (.40, 1.02, 1.64, 2.24, 2.72):
                    x, a = arch_at(z, .003)
                    collar((s * x, y, z), turned(0, -s * a), (BAR + .018, DEEP + .001), .024, .006, wedge=0)
            # foot: a forged shoe on a carved stone
            x = s * (WIDE / 2 + BAR / 2)
            lathe("stone_cut", [(0, 0), (.150, 0), (.150, .105), (.138, .118), (.126, .122), (.122, .132), (.128, .146), (.128, .160), (.104, .190), (0, .190)], (x, y, 0), turned(0, 0, pi / 4), sides=4, edge=.005)
            plate("iron_forged", soft_rect(.112, .122, .012), .012, (x, y, .196), edge=.003)
            lathe("iron_forged", [(0, 0), (.054, 0), (.050, .012), (.040, .034), (0, .040)], (x, y, .200), turned(0, 0, pi / 4), sides=4, edge=.003)
            for t in (-1, 1):
                for q in (-1, 1):
                    nail((x + t * .044, y + q * .049, .202), size=.013)
    for s in (-1, 1):
        for z in TIES:                      # bars from arch to arch, lying outside, each end drawn out
            x, a = arch_at(z, BAR)
            with placed((s * x, 0, z), turned(0, -s * a)):
                forged("iron_forged", [(s * .006, BACK_Y - .066, 0), (s * .006, FRONT_Y + .066, 0)], .034, .012, (0, 0, 1), ends=("point", "point"))
                for y in (BACK_Y, FRONT_Y):
                    cotter((s * .0118, y + (.006 if y == BACK_Y else -.006), 0), towards((s, 0, 0)), .012 + BAR + (.017 if y == FRONT_Y else 0), .018)
    # the tip: two cheeks, ridge bar and a twisted spike on the front
    for y in (FRONT_Y, BACK_Y):
        for t in (-1, 1):
            line = [(-.105, -.078), (-.058, -.043), (0, -.026), (.058, -.043), (.105, -.078), (.098, -.042), (.050, -.006), (0, .040), (-.050, -.006), (-.098, -.042)]
            with placed((0, y + t * (DEEP / 2 + .003), TIP), FRONT):
                plate("iron_forged", line, .006, edge=.0015)
            for x in (-.066, 0, .066):
                nail((x, y + t * (DEEP / 2 + .006), TIP - .036 + (.038 if x == 0 else 0)), NORTH if t > 0 else SOUTH, .012)
    forged("iron_forged", [(0, BACK_Y - .02, TIP - .030), (0, FRONT_Y + .02, TIP - .030)], .026, .013, (1, 0, 0))
    rings = []
    for z, r, t in ((.010, .024, 0), (.040, .021, 0), (.046, .030, 0), (.058, .030, 0), (.064, .019, 0)) + tuple((.064 + .11 * i / 10, .019 - .004 * i / 10, pi * i / 10) for i in range(1, 11)) + \
            ((.180, .024, pi), (.192, .024, pi), (.198, .013, pi), (.225, .016, pi), (.300, .008, pi), (.372, .0015, pi)):
        rings.append([(*polar(r, pi / 4 + k * pi / 2 + t), z) for k in range(4)])
    loft("iron_forged", rings, (0, FRONT_Y, TIP), edge=.0015)
    tracery()


def tracery():
    """What hangs in the tip: the bar that carries the anchor, with the guild's wheel in a ring above it as its strut."""
    y, zb = FRONT_Y, Z_ANCHOR
    for s in (-1, 1):
        out, a = arch_at(zb - .045, -.017)
        lean = V((-s * math.sin(a), 0, math.cos(a)))
        foot = V((s * out, y, zb - .045)) - lean * .035
        line = [foot - lean * .05, foot, foot + lean * .03 + V((-s * .010, 0, .002))]
        line = curve([tuple(p) for p in line] + [(s * .40, y, zb - .010), (s * .22, y, zb + .004), (s * .03, y, zb)], 6)
        forged("iron_forged", line, .036, .013, ends=("flare", "cut"), step=.02)
        cx, ca = arch_at(foot.z - .02, -.006)
        collar((s * cx, y, foot.z - .02), turned(0, -s * ca), (BAR + .034, DEEP + .001), .022, .006)
    with placed((0, y, zb), FRONT):
        lathe("iron_forged", [(.017, -.021), (.038, -.021), (.040, -.018), (.040, .018), (.038, .021), (.017, .021), (.017, -.021)], sides=40, edge=.0015)
        lathe("bronze", [(.0112, -.026), (.022, -.026), (.022, -.0215), (.017, -.0215), (.017, .0215), (.024, .0215), (.024, .026), (.0112, .026), (.0112, -.026)], sides=32, edge=.001)
    # a yoke bent from one bar holds the back end of the anchor's axle
    yb = 1.786
    line = [(-.052, y - .004, 0), (-.052, yb + .02, 0)] + [(-.032 + .02 * math.cos(a), yb + .02 + .02 * math.sin(a), 0) for a in (pi + pi / 2 * i / 5 for i in range(1, 6))]
    line += [(-x, q, z) for x, q, z in line[::-1]]
    with placed((0, 0, zb + .024)):
        forged("iron_forged", line, .020, .009, (0, 0, 1), step=.012, marks=.0004)
        for s in (-1, 1):
            box("iron_forged", (.010, .042, .052), (s * .053, y + .002, -.014), edge=.002)
            nail((s * .0578, y - .010, 0), towards((s, 0, 0)), .012)
    with placed((0, yb, zb), FRONT):
        eye = [polar(.028, rad(-218 + 256 * k / 16)) for k in range(17)]
        plate("iron_forged", eye + [(.018, .036), (-.018, .036)], .0086, holes=[circle(.0165, 24)], edge=.0015)
        lathe("bronze", [(.0112, -.010), (.019, -.010), (.021, -.008), (.021, .008), (.019, .010), (.0112, .010), (.0112, -.010)], sides=32, edge=.001)
    # ring and wheel
    zr = zb + .238
    ring = [(.110 * math.cos(2 * pi * i / 40), y, zr + .110 * math.sin(2 * pi * i / 40)) for i in range(41)]
    forged("iron_forged", ring, .026, .011, step=.017, marks=.0005)
    forged("iron_forged", [(0, y, zb + .038), (0, y, zr - .112)], .024, .016, ends=("flare", "flare"))
    collar((0, y, zr - .116), None, (.016, .027), .018, .005)
    forged("iron_forged", [(0, y, zr + .112), (0, y, TIP - .020)], .024, .016, ends=("flare", "cut"))
    with placed((0, y, zr), FRONT):
        teeth = []
        for i in range(12):
            teeth += [polar(r, 2 * pi * i / 12 + rad(t)) for r, t in ((.082, -8.0), (.094, -6.2), (.1045, -3.2), (.1045, 3.2), (.094, 6.2), (.082, 8.0))]
        holes = []
        for i in range(6):
            a = 2 * pi * i / 6 + pi / 6
            c, s = math.cos(a), math.sin(a)
            holes.append([(p * c - q * s, p * s + q * c) for p, q in lancet(.027, .067, .032, 5)])
        plate("bronze", teeth, .010, holes=holes, edge=.0015)
        for s in (-1, 1):
            tube("bronze", (0, 0, s * .0045), (0, 0, s * .0085), .0785, .0715, 48, edge=.0012)
            lathe("bronze", [(0, 0), (.019, 0), (.021, .003), (.017, .005), (.010, .010), (0, .011)], (0, 0, s * .0045), turned(pi) if s < 0 else None, sides=24, edge=.0008)
    for s in (-1, 1):                       # two scrolls stand on the bar and prop the ring
        line = []
        for i in range(50):
            t = i / 49
            a, r = -pi * .5 + 2 * pi * 1.25 * t, .034 * t ** .8 + .007
            line.append((s * (.205 - r * math.cos(a) * 1), y, zb + .058 + r * math.sin(a)))
        end = V(line[-1])
        line += curve([tuple(end), (s * .165, y, zb + .125), (s * .128, y, zr - .065), (s * .1165, y, zr - .015), (s * .1170, y, zr + .012)], 6)[1:]
        forged("iron_forged", line, .022, .008, step=.0065, marks=.0002, ends=("cut", "point"), shape=lambda t: (1, .6 + .4 * min(1, t * 1.6)))
    # the bar in the arch behind, with the post of the stopper's lever
    y, z = BACK_Y, LEVER_Z - .075
    for s in (-1, 1):
        out, a = arch_at(z - .03, -.0065)
        lean = V((-s * math.sin(a), 0, math.cos(a)))
        foot = V((s * out, y, z - .03))
        forged("iron_forged", curve([tuple(foot - lean * .085), tuple(foot - lean * .02), tuple(foot + lean * .022 + V((-s * .012, 0, 0))), (s * .16, y, z), (s * .0, y, z + .002)], 6), .034, .012, ends=("flare", "cut"), step=.02)
        cx, ca = arch_at(foot.z - .045, .005)
        collar((s * cx, y, foot.z - .045), turned(0, -s * ca), (BAR + .012, DEEP + .001), .022, .006)


# ------------------------------------------------------------------------------------------------ stand behind the wheel

def bearing(y, wide, thick):
    """A forged eye with a bronze shell and a horn for the grease."""
    with placed((0, y, Z), FRONT):
        h = wide / 2
        lathe("iron_forged", [(.045, -h), (.070, -h), (.074, -h + .004), (.074, h - .004), (.070, h), (.045, h), (.045, -h)], sides=56, edge=.002)
        b = thick / 2
        lathe("bronze", [(.0304, -b), (.050, -b), (.052, -b + .002), (.052, -h - .0003), (.045, -h - .0003), (.045, h + .0003), (.052, h + .0003), (.052, b - .002), (.050, b), (.0304, b), (.0304, -b)], sides=48, edge=.0008)
        loft("bronze", [[(*[c * k for c in (math.cos(t), math.sin(t))], z) for t in (2 * pi * q / 16 for q in range(16))] for k, z in ((.008, .070), (.008, .084), (.006, .088), (.010, .096), (.013, .110), (.0115, .110), (.007, .100), (.0005, .099))],
             turn=turned(-pi / 2), edge=0)


def leg(half, spring, foot, y_head, y_foot, s):
    """One leg: up from its foot and in a half pointed arch to the bearing."""
    top, r = 1.742, None
    r = ((half - .052) ** 2 + (top - spring) ** 2) / (2 * (half - .052))
    a = math.asin((top - spring) / r)
    line = [(half, foot), (half, spring)] + [(half - r + r * math.cos(a * i / 20), spring + r * math.sin(a * i / 20)) for i in range(1, 21)]
    return [(s * x, y_foot + (y_head - y_foot) * min(1, max(0, (z - foot) / (spring - foot))), z) for x, z in line]


def stand():
    bearing(Y_HEAD, .042, .050)
    bearing(Y_TAIL, .042, .049)
    for s in (-1, 1):
        forged("iron_forged", leg(.36, 1.02, .19, Y_HEAD, Y_HEAD, s), .042, .026, marks=.0009)
        forged("iron_forged", leg(.165, 1.38, .325, Y_TAIL, .955, s), .038, .022, marks=.0009)
        lathe("stone_cut", [(0, 0), (.125, 0), (.125, .110), (.112, .124), (.104, .127), (.104, .140), (.086, .165), (0, .165)], (s * .36, 1.205, 0), turned(0, 0, pi / 4), sides=4, edge=.005)
        plate("iron_forged", soft_rect(.106, .092, .010), .012, (s * .36, 1.205, .171), edge=.003)
        lathe("iron_forged", [(0, 0), (.042, 0), (.038, .012), (.032, .030), (0, .034)], (s * .36, Y_HEAD, .175), turned(0, 0, pi / 4), sides=4, edge=.003)
        for t in (-1, 1):
            nail((s * .36 + t * .040, 1.205 + t * .034, .177), size=.013)
        # the legs behind stand on the sole
        plate("iron_forged", soft_rect(.088, .066, .010), .014, (s * .165, .955, .309), edge=.003)
        for t in (-1, 1):
            nail((s * .165 + t * .032, .955, .316), size=.013)
        # stays from the bearer to the legs behind
        forged("iron_forged", curve([(s * .115, 1.150, BEARER), (s * .115, 1.120, BEARER - .010), (s * .122, 1.050, 1.585), (s * .124, 1.020, 1.560), (s * .124, 1.020, 1.520)], 5), .024, .009, (1, 0, 0), step=.015, ends=("flare", "flare"), marks=.0004)
        nail((s * .124, 1.0245, 1.532), NORTH, .010)
    # low cross bar in each frame, let in between the legs
    for y, half, z in ((Y_HEAD, .347, .62), (.968, .154, .62)):
        forged("iron_forged", [(-half, y, z), (half, y, z)], .030, .012, ends=("flare", "flare"))
    forged("iron_forged", [(-.349, Y_HEAD, 1.02)] + [(x, Y_HEAD, 1.02 + .10 * (1 - (x / .349) ** 2)) for x in (-.24, -.12, 0, .12, .24)] + [(.349, Y_HEAD, 1.02)], .030, .012, ends=("flare", "flare"))
    # the bearer goes from leg to leg of the canopy, through both, and is wedged outside
    y, end = 1.158, WIDE / 2 - .004
    forged("iron_forged", [(-end, y, BEARER), (end, y, BEARER)], .040, .014, (0, 0, 1), ends=("flare", "flare"))
    for s in (-1, 1):
        x = s * (WIDE / 2 + BAR / 2)
        box("iron_forged", (.070, .012, .026), (x + s * .008, y, BEARER), edge=.002)
        plate("steel", [(-.030, -.0050), (.034, -.0050), (.034, .0050), (-.030, .0020)], .008, (x + s * (BAR / 2 + .0065), y, BEARER), turned(0, 0, pi / 2) @ X90 @ turned(0, 0, pi / 2) @ X90, edge=.0008)
        cotter((s * front_leg(BEARER), 1.2215, BEARER), NORTH, .070, .016)
    # horn plates on the front bearing: for the roller lever and for the click
    for pivot in (FOLLOW, CLICK):
        long = V(pivot).length
        with placed((0, 1.212, Z), FRONT @ turned(0, 0, math.atan2(pivot[1], pivot[0]))):
            plate("iron_forged", two_eyes(.066, .018, long, .62), .012, holes=[circle(.046, 32), circle(.007, 12, (long, 0))], edge=.002)
    # two cocks carry the cross shaft
    for x in (-.245, -.505):
        line = curve([(x, 1.1465, BEARER - .018), (x, 1.1465, BEARER + .020), (x, 1.143, BEARER + .040), (x, 1.112, BEARER + .070), (x, Y_CROSS, BEARER + .090), (x, Y_CROSS, Z - .026)], 6)
        forged("iron_forged", line, .034, .013, (1, 0, 0), step=.013, ends=("flare", "cut"), marks=.0005)
        nail((x - .008, 1.1402, BEARER - .006), SOUTH, .011)
        nail((x + .009, 1.1402, BEARER + .010), SOUTH, .011)
        with placed((x, Y_CROSS, Z), Y90):
            lathe("iron_forged", [(.0255, -.019), (.036, -.019), (.038, -.017), (.038, .017), (.036, .019), (.0255, .019), (.0255, -.019)], sides=40, edge=.0015)
            lathe("bronze", [(.0183, -.0245), (.028, -.0245), (.030, -.023), (.030, -.0193), (.0255, -.0193), (.0255, .0193), (.030, .0193), (.030, .023), (.028, .0245), (.0183, .0245), (.0183, -.0245)], sides=32, edge=.0008)


def front_leg(z):
    """How far out the front leg stands at this height."""
    line = leg(.36, 1.02, .19, 0, 0, 1)
    for a, b in zip(line, line[1:]):
        if a[2] <= z <= b[2]:
            return a[0] + (b[0] - a[0]) * (z - a[2]) / (b[2] - a[2])


# ------------------------------------------------------------------------------------------------ wheel

def lancet(r0, r1, wide, steps=7, by=0):
    """One opening of the rose along +x: narrow foot near the middle, pointed towards the rim. `by` makes it larger."""
    w = wide + 2 * by
    line, high = pointed(w, 0, steps, (wide + by) / w), tip(w, 0, (wide + by) / w)
    k = high - (r1 + by)
    return [(r0 - by, -wide * .17 - by)] + [(z - k, x) for x, z in line] + [(r0 - by, wide * .17 + by)]


def spun(line, a):
    c, s = math.cos(a), math.sin(a)
    return [(x * c - y * s, x * s + y * c) for x, y in line]


def rim(z, front):
    hours = [pi / 2 + i * pi / 6 for i in range(12)]
    opening = (.142, .449, .124)
    holes = [spun(lancet(*opening), a) for a in hours] + [circle(.019, 16, polar(.418, a + pi / 12)) for a in hours]
    plate("iron_forged", circle(.478, 96), .012, (0, 0, z), holes=holes + [circle(.05, 32)], edge=.002)
    s = 1 if front else -1
    face = turned(0 if front else pi)
    for a in hours:                         # a raised edge round each opening
        plate("iron_forged", spun(lancet(*opening, by=.0055), a), .004, (0, 0, z + s * .0078), holes=[spun(lancet(*opening, by=.0002), a)], edge=.0014)
        if front:
            tube("iron_forged", (*polar(.418, a + pi / 12), z + .005), (*polar(.418, a + pi / 12), z + .0098), .0245, .0192, sides=20, edge=.001)
    tube("iron_forged", (0, 0, z - .015), (0, 0, z + .015), .505, .468, 96, edge=.0025)
    tube("bronze", (0, 0, z - .012), (0, 0, z + .012), .130, .106, 72, edge=.002)
    for i, a in enumerate(hours):
        rivet((*polar(.118, a), z + s * .012), face, .0055, "iron_forged")
        nail((*polar(RIM, a + pi / 12), z + s * .015), face @ turned(0, 0, (a + pi / 12) * s), .013)


def pins():
    """Twelve steel pins on the front rim, 7.5 degrees behind each mould's middle: the anchor holds them one by one."""
    for i in range(12):
        a = pi / 2 - rad(30 * i + 7.5)
        with placed((*polar(RIM, a), 0)):
            lathe("iron_forged", [(.0085, FACE + .0145), (.0155, FACE + .0145), (.0145, FACE + .020), (.0092, FACE + .022), (.0085, FACE + .022)], sides=20)
            lathe("steel", [(0, FACE + .010), (PIN, FACE + .010), (PIN, FACE + .070), (PIN - .002, FACE + .0725), (0, FACE + .0725)], sides=20, edge=.0006)


STROKES = {"I": [(0, 0)], "V": [(-.0047, .0047), (.0047, -.0047)], "X": [(-.0058, .0058), (.0058, -.0058)]}


def number(word, z):
    """The mould's number, struck on its bracket."""
    widths = [{"I": .0098, "V": .0180, "X": .0185}[c] for c in word]
    x = -sum(widths) / 2
    for c, w in zip(word, widths):
        for low, high in STROKES[c]:
            lo, hi = x + w / 2 + (low if c == "X" else high * -0 + (0 if c == "V" else low)), x + w / 2 + (high if c == "X" else -low if c == "V" else high)
            plate("bronze", [(lo - .0019, -.0155), (lo + .0019, -.0155), (hi + .0019, .0155), (hi - .0019, .0155)], .0028, (0, 0, z), edge=.0004)
        x += w


def mould(i):
    """An open mould of bronze: sloping walls, a thin lip all round, ribs, metal that ran over. z points away from the axle."""
    def ring(x, y, z, corner):
        return [(a, b, z) for a, b in soft_rect(x, y, corner)]
    loft("bronze", [ring(.444, .092, .5225, .012), ring(.454, .103, .527, .015), ring(.473, .139, .6055, .018), ring(.496, .166, .6075, .024), ring(.500, .170, .6105, .026), ring(.499, .169, .6155, .026),
                    ring(.468, .137, .6165, .014), ring(.444, .100, .540, .010)], edge=.0014)
    for s in (-1, 1):
        for x in (-.15, -.05, .05, .15):
            plate("bronze", [(.048, .530), (.0550, .530), (.0745, .6075), (.0672, .6075), (.0660, .600)], .007, (x, 0, 0), Matrix(((0, 0, 1, 0), (s, 0, 0, 0), (0, 1, 0, 0), (0, 0, 0, 1))), edge=.0015)
        # foot on the rim, bracket under the lip, two rivets in the mould and two in the rim
        x = s * FACE
        arc = [(.504 * math.sin(t), .504 * math.cos(t)) for t in (-.10 + .20 * k / 6 for k in range(7))]
        plate("bronze", arc + [(.044, .526), (-.044, .526)], .028, (x, 0, 0), Matrix(((0, 0, 1, 0), (1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 0, 1))), edge=.0015)
        side_ = Matrix(((0, 0, s, 0), (s, 0, 0, 0), (0, 1, 0, 0), (0, 0, 0, 1)))        # x along the rim, y outwards, z out of the wheel's face
        with placed((0, 0, 0), side_):
            line = [(-.024, .446), (0, .432), (.024, .446), (.033, .470), (.040, .502), (.045, .530), (.045, .556), (.030, .572), (0, .588), (-.030, .572), (-.045, .556), (-.045, .530), (-.040, .502), (-.033, .470)]
            plate("iron_forged", line, .007, (0, 0, .2458), edge=.0018)
            box("iron_forged", (.054, .040, .0135), (0, .484, .2365), edge=.001)
            box("iron_forged", (.072, .024, .0135), (0, .5485, .2362), edge=.001)
            for q in (-1, 1):
                nail((q * .0335, .551, .2492), size=.0115)
            nail((0, .457, .2492), size=.0125)
            if s > 0:
                with placed((0, .512, 0)):
                    number(("XII", "I", "II", "III", "IIII", "V", "VI", "VII", "VIII", "IX", "X", "XI")[i], .2500)
    # metal that ran over the lip and froze
    r = random.Random(40 + i)
    for _ in range(r.choice((1, 2, 2, 3))):
        s, x, long, w = r.choice((-1, 1)), r.uniform(-.17, .17), r.uniform(.25, .95), r.uniform(.005, .010)
        path = [(s * .069, .6168), (s * .080, .6170), (s * .0866, .6135), (s * .0866, .6085)]
        path += [(s * (.0800 - .0135 * t), .600 - .062 * t) for t in (long * k / 5 for k in range(6))]
        rings = []
        for k, (y, z) in enumerate(path):
            t = k / (len(path) - 1)
            size = w * (.75 + .25 * math.sin(k * 1.7 + i)) * (1.25 if .8 < t < 1 else 1) * (.55 if k in (0, len(path) - 1) else 1)
            a, b = path[max(0, k - 1)], path[min(len(path) - 1, k + 1)]
            d = V((b[0] - a[0], b[1] - a[1])).normalized()
            n = V((d.y, -d.x)) * (1 if s < 0 else -1)
            n = -n if n.dot(V((s * .5, .5))) < 0 else n
            rings.append([(x + size * math.cos(q) + .002 * math.sin(k + i), y + n.x * size * .42 * math.sin(q), z + n.y * size * .42 * math.sin(q)) for q in (2 * pi * j / 10 for j in range(10))])
        loft("iron_forged", rings, edge=0)


def skin(surface, wide, z, ripple=.0009, seed=0, nx=30, ny=8):
    """The upper face of a cast bar: flow rings that ran out from where the stream went in."""
    long, points = wide[0], []
    for i in range(nx + 1):
        for j in range(ny + 1):
            u, v = 2 * i / nx - 1, 2 * j / ny - 1
            x, y = u * long / 2, v * wide[1] / 2
            far = math.hypot(x + .02, y * 1.6)
            edge = min(1, 4 * (1 - abs(u)) * nx / 12, 3 * (1 - abs(v)))
            points.append((x, y, z + edge * (ripple * math.sin(far * 170 + seed + .8 * math.sin(y * 60 + seed)) - .0016 * (1 - (abs(v)) ** 4) + ripple)))
    faces = [(i * (ny + 1) + j, (i + 1) * (ny + 1) + j, (i + 1) * (ny + 1) + j + 1, i * (ny + 1) + j + 1) for i in range(nx) for j in range(ny)]
    return finish(raw(points, faces), surface, edge=0)


def bar(surface="iron_forged", heart=None, less=0, seed=0):
    """A cast bar as it lies in the mould, wide side outwards. `heart` still glows in the middle of its face."""
    def ring(x, y, z, c):
        return [(a, b, z) for a, b in soft_rect(x, y, c)]
    loft(surface, [ring(.430, .085, .5412, .008), ring(.440, .096, .5445, .010), ring(.4605, .1255, .603, .012), ring(.456, .121, .6065, .011)], edge=.0012)
    skin(surface, (.448, .112), .6064, seed=seed)
    if heart:
        around_ = soft_rect(.440 - less, .104 - less, .03 if less else .012, 6)
        points = [tuple(p) for p in evenly([(a, b, 0) for a, b in around_ + around_[:1]], .010)[:-1]]
        n, wave = len(points), .0035 if less else 0
        points = [(a + wave * math.sin(b * 90 + seed), b + wave * math.sin(a * 55 + seed) + wave * .5 * math.sin(a * 130), .6071) for a, b, _ in points]
        low = [(a * 1.01, b * 1.02, z - .0025) for a, b, z in points]
        finish(raw(low + points, [(k, (k + 1) % n, (k + 1) % n + n, k + n) for k in range(n)] + [tuple(range(n, 2 * n))]), heart, edge=0)


def wheel():
    with moving("mould_wheel", (0, Y, Z), spin="y", ratio=-1 / 12, steps=12, overswing=1.5):
        with placed((0, 0, 0), FRONT):
            # axle, thicker where it carries; the wheel is held on it by a wedge through its nose
            lathe("steel", [(0, .925 - Y), (.021, .925 - Y), (.026, .930 - Y), (.026, .952 - Y), (.030, .955 - Y), (.030, 1.231 - Y), (.036, 1.234 - Y), (.036, .262), (.0255, .266), (.0255, .318), (.022, .324), (0, .326)], sides=48, edge=.001)
            tube("iron_forged", (0, 0, .955 - Y), (0, 0, .973 - Y), .045, .0302, 40, edge=.0015)
            for z, front in ((-FACE, False), (FACE, True)):
                rim(z, front)
            pins()
            lathe("iron_forged", [(.0362, -.252), (.056, -.252), (.060, -.248), (.060, -.226), (.068, -.222), (.068, -.204), (.054, -.196), (.050, -.18), (.050, .18), (.054, .196), (.068, .204), (.068, .222), (.060, .226), (.060, .250), (.056, .254), (.0362, .254), (.0362, -.252)], sides=56, edge=.0015)
            lathe("bronze", [(.0258, .254), (.044, .254), (.047, .257), (.047, .263), (.042, .268), (.0258, .268), (.0258, .254)], sides=48, edge=.001)
            plate("iron_forged", [(-.050, -.0085), (.054, -.0110), (.054, .0110), (-.050, .0085)], .012, (0, 0, .2745), edge=.0018)
            for i in range(12):
                a = pi / 2 + (i + .5) * pi / 6
                rod("iron_forged", (*polar(RIM, a), -FACE), (*polar(RIM, a), FACE), .009, sides=14, edge=0)
                with placed((0, 0, 0), turned(0, 0, -rad(30 * i)) @ Matrix(((0, 1, 0, 0), (0, 0, 1, 0), (1, 0, 0, 0), (0, 0, 0, 1)))):
                    mould(i)
            ratchet()
            with placed((0, 0, Y_CAM - Y)):
                plate("steel", cam_line(), .010, holes=[circle(.035, 32)] + [circle(.013, 16, polar(.072, rad(30 * k + 15))) for k in range(12)], edge=.0014)


def bars():
    """Six bars on their way down: white, orange, red, then only the middle glows, then dark. Each is a node round the
    same axle, so that the game can take it one step on and change its glow."""
    looks = (("hot", None, 0), ("hot", None, 0), ("hot_red", "hot", .030), ("hot_red", None, 0), ("iron_forged", "hot_red", .012), ("iron_forged", "hot_red", .066))
    for i, (surface, heart, less) in enumerate(looks):
        with moving(f"bar_{i}", (0, Y, Z), spin="y", ratio=-1 / 12, steps=12, step=i, heat=round(1 - i / 6, 2)):
            with placed((0, 0, 0), FRONT @ turned(0, 0, -rad(30 * i)) @ Matrix(((0, 1, 0, 0), (0, 0, 1, 0), (1, 0, 0, 0), (0, 0, 0, 1)))):
                if i:
                    bar(surface, heart, less, seed=i)
                else:                       # still filling
                    def ring(x, y, z, c):
                        return [(a, b, z) for a, b in soft_rect(x, y, c)]
                    loft(surface, [ring(.438, .094, .5425, .010), ring(.4575, .1235, .594, .012), ring(.452, .118, .5927, .010)], edge=0)
    with moving("bar_out", (0, 2.16, 1.0), slide="y", amount=.6, heat=.0):
        with placed((0, 0, .6075), Matrix(((0, 1, 0, 0), (1, 0, 0, 0), (0, 0, -1, 0), (0, 0, 0, 1)))):
            bar(seed=9)


def stream():
    """From the lip into the mould on top: flat on the lip, round while it falls."""
    end, out = Z + .5925, Y - .005 - LIP.y
    with moving("stream", tuple(LIP), shows="stopper"):
        rings = []
        for i in range(15):
            t = i / 14
            y, z = out * t ** .62, (end - LIP.z) * t ** 1.55
            wide, thick = .0165 * (1 - t) ** 2.0 + .0092 - .002 * t, .0080 - .0008 * t
            d = V((0, out * .62 * max(t, .03) ** -.38, (end - LIP.z) * 1.55 * t ** .55)).normalized()
            n = V((0, -d.z, d.y))
            rings.append([tuple(V((0, y, z)) + V((1, 0, 0)) * wide * math.cos(a) + n * thick * math.sin(a)) for a in (2 * pi * k / 18 for k in range(18))])
        loft("hot", rings, edge=0)
        lathe("hot", [(.038, -.001), (.031, .0018), (.024, 0), (.018, .0024), (.0135, .0002), (0, .0002)], (0, out, end - LIP.z), sides=28)
    mark("light_dial", (0, 1.60, 2.50))


# ------------------------------------------------------------------------------------------------ rails that keep the bars in

def keepers():
    def spot(a, r):
        return r * math.sin(rad(a)), r * math.cos(rad(a))
    r0, wide = .6335, .020
    for y in (1.43, 1.67):
        line = [(-r * math.sin(rad(a)), y, Z + r * math.cos(rad(a))) for a in range(52, 165, 3) for r in (r0 + wide / 2 + .028 * max(0, (66 - a) / 14) ** 2 + .004 * max(0, (a - 152) / 12) ** 2,)]
        forged("iron_forged", line, .010, wide, ends=("point", "point"), marks=.0004, step=.022)
        for z in (TIES[1], TIES[2]):        # arms from the side bars, bent round and riveted at both ends
            out, a = arch_at(z, BAR)
            r = r0 + wide / 2
            x = math.sqrt(r * r - (z - Z) ** 2)
            q = 1 if y > 1.5 else -1
            y1, out = y + q * .0095, out - .0052
            line = [(-x + .012, y1, z), (-x - .03, y1, z), (-(out - .030), y1, z)] + [(-(out - .030 + .030 * math.sin(t)), y1 + q * (.030 - .030 * math.cos(t)), z) for t in (pi / 2 * k / 6 for k in range(1, 7))] + [(-out, y1 + q * .085, z)]
            forged("iron_forged", line, .026, .009, (0, 0, 1), ends=("flare", "flare"), step=.014, marks=.0004)
            nail((-x, y1 + q * .0045, z), NORTH if q > 0 else SOUTH, .012)
            nail((-out + .0045, y1 + q * .055, z), towards((1, 0, 0)), .012)


# ------------------------------------------------------------------------------------------------ drive behind the wheel

def cam_line():
    """Twelve hollows between twelve round crests."""
    line = []
    for i in range(0, 360, 2):
        far = ((i + 15) % 30 - 15) / 12.5
        line.append(polar(.118 - CAM_DEEP * (.5 + .5 * math.cos(pi * far) if abs(far) < 1 else 0), rad(i)))
    return line


CAM_DEEP, ROLL = .010, .015
LIFT = min(h for h in (i / 5000 for i in range(500, 800)) if min(math.dist((0, h), p) for p in cam_line()) >= ROLL) + .0004
FOLLOW, CLICK = (.140, LIFT), (-.150, -.104)
ROD, LEVER, WEIGHT = -.30, -.15, -.52       # to the left of the middle: push rod, pivot of the stopper's lever, weight
LEVER_Z = 2.87
SHARE = (FOLLOW[0] - ROD) / FOLLOW[0]
PUSH = CAM_DEEP * SHARE                     # how far the push rod goes
DROP = PUSH * -LEVER / (LEVER - ROD)
TOOTH = rad(2)


def ratchet():
    """24 teeth, steep behind; the click falls in after each half step."""
    with placed((0, 0, Y_RATCHET - Y)):
        line = []
        for i in range(24):
            a = TOOTH + 2 * pi * i / 24
            line += [polar(.0855, a - .002), polar(.100, a + .012), polar(.0995, a + .030)] + [polar(.0995 - .014 * t, a + .030 + (2 * pi / 24 - .036) * t) for t in (.35, .7)]
        plate("steel", [(-x, y) for x, y in line], .010, holes=[circle(.035, 32)] + [circle(.0105, 16, polar(.066, 2 * pi * i / 12)) for i in range(12)], edge=.001)
        lathe("iron_forged", [(.0362, .0052), (.050, .0052), (.052, .008), (.052, .018), (.050, .020), (.0362, .020), (.0362, .0052)], sides=36, edge=.001)


def click():
    """It turns on a stud in the horn plate and leans into the ratchet by its own weight."""
    pivot, touch = V((-CLICK[0], CLICK[1])), V(polar(.0874, TOOTH - .012))
    with placed((-CLICK[0], 0, Z + CLICK[1]), FRONT):
        lathe("steel", [(0, 1.200), (.0068, 1.200), (.0068, 1.2185), (.011, 1.2185), (.011, 1.246), (.0068, 1.247), (.0068, 1.271), (.0055, 1.273), (0, 1.273)], sides=20, edge=.0006)
        plate("steel", [(-.012, -.0016), (.014, -.0024), (.014, .0024), (-.012, .0016)], .004, (0, 0, 1.2675), edge=.0004)
    with moving("click", (-CLICK[0], Y_RATCHET, Z + CLICK[1]), swing="y", amount=-7, steps=24):
        with placed((0, 0, 0), FRONT):
            d = touch - pivot
            n = V((-d.y, d.x)).normalized()
            up = d.normalized()
            tip_ = [d, d + V(polar(1, TOOTH)) * .012, d + n * -.017 - up * .012]
            a0 = math.atan2(-n.y, -n.x)
            body = [tuple(tip_[0]), tuple(tip_[1])] + curve([tuple(tip_[1]), tuple(d * .62 - n * .019), tuple(d * .3 - n * .017), polar(.022, a0)], 6)[1:-1]
            body += [polar(.022, a0 - pi * i / 12) for i in range(13)] + curve([polar(.022, a0 - pi), tuple(d * .35 + n * .011), tuple(d * .7 + n * .004), tuple(tip_[0])], 6)[1:-1]
            plate("iron_forged", [(-x, y) for x, y in body], .010, holes=[circle(.0118, 24)], edge=.0012)
            tube("bronze", (0, 0, -.0085), (0, 0, .0085), .0118, .007, 24, edge=.0006)


def drive():
    with moving("bevel_wheel", (0, Y_CROSS, Z), spin="y", ratio=-1 / 12):
        with placed((0, 0, 0), REAR):
            bevel_wheel("bronze", 48, 12, .006, .026, .0305, .005, hub=.044)
            z0 = .036 + 1.25 * .006 * .97 + .005
            tube("bronze", (0, 0, z0 + .0195), (0, 0, z0 + .0235), .084, .068, 64, edge=.0008)
            for k in range(6):
                a = k * pi / 3 + .2
                rod("steel", (*polar(.077, a), z0 - .001), (*polar(.077, a), z0 + .0245), .0042, sides=12, edge=.0006)
            turns, count = 5.5, 150
            sweep("steel", [(*polar(.0315 + .0405 * i / count, 2 * pi * turns * i / count), z0 + .0098) for i in range(count + 1)], rect(.0016, .015))
    with moving("cross_shaft", (0, Y_CROSS, Z), spin="x", ratio=1 / 3):
        with placed((0, 0, 0), PINION):
            bevel_wheel("steel", 12, 48, .006, .026, .0180, .004, phase=pi / 12, hub=.024, hub_long=.012)
            lathe("steel", [(0, .108), (.015, .108), (.018, .111), (.018, .590), (0, .590)], sides=32, edge=.001)
            for z in (.2045, .5315):        # rings that keep the shaft in its place, each with a small wedge
                tube("iron_forged", (0, 0, z), (0, 0, z + .014), .030, .0181, 32, edge=.0015)
                box("steel", (.007, .005, .026), (.0195, 0, z + .007), edge=.0008)
            lathe("iron_forged", [(.0181, .546), (.030, .546), (.033, .549), (.033, .574), (.040, .579), (.046, .583), (.046, .597), (.043, .5995), (0, .5995)], sides=40, edge=.0008)
            box("steel", (.007, .005, .030), (.0195, 0, .548), edge=.0008)
            for k in range(4):
                nail((*polar(.0385, pi / 4 + k * pi / 2), .5795), DOWN, .010)


# ------------------------------------------------------------------------------------------------ anchor and pendulum

def anchor_line():
    """The anchor, seen from the north, round its own axle. Both arms bow out past the pins; the left one lays a toe over the
    pin that comes up, the right one a hook under the pin that goes down. Their faces are arcs round the axle, so a held pin
    stands still while the pendulum swings on."""
    line_at = pi / 2 - HALF_SPAN
    past = .0045            # hanging still, toe and hook reach this far over the middle of a pin

    def spot(side_, far, by):
        a = line_at + math.asin(max(-1, min(1, by / far)))
        return side_ * far * math.sin(a), -far * math.cos(a)
    middle = lambda f: .020 + .062 * math.sin(pi * min(1, f / .62) ** .75 * .86)      # how far the arm bows out
    toe, hook = REACH - PIN - .0003, REACH + PIN + .0003

    def arm(side_, end):
        """Both edges of one arm, drawn along its middle line, from the axle outwards."""
        run = [(side_ * .0, .004), (side_ * .046, -.006)] + [spot(side_, f, middle(f)) for f in (.12 + (end - .12) * i / 7 for i in range(8))]
        line = evenly([(x, y, 0) for x, y in curve(run, 5)], .022)
        outer, inner = [], []
        for i, p in enumerate(line):
            d = (line[min(len(line) - 1, i + 1)] - line[max(0, i - 1)]).normalized()
            n = V((-d.y, d.x, 0)) * side_
            h = .0165 - .0070 * min(1, i / (len(line) - 1) * 1.1)
            outer.append((p + n * h)[:2])
            inner.append((p - n * h)[:2])
        return outer, inner
    outer, inner = arm(-1, toe)
    out = [(0, .022)] + outer[1:]
    out += [spot(-1, toe, b) for b in (.040, .020, .004, -past)]
    out += [spot(-1, toe - .004, -past - .0035), spot(-1, toe - .012, -past + .002), spot(-1, toe - .022, .010), spot(-1, toe - .034, .022)]
    out += [p for p in inner[-3::-1] if p[0] < -.024]
    outer, inner = arm(1, hook + .010)
    out += [(0, -.034)] + [p for p in inner[:-2] if p[0] > .024]
    out += [spot(1, hook - .003, .0345), spot(1, hook, .030), spot(1, hook, .008), spot(1, hook, -past)]
    out += [spot(1, hook + .004, -past - .0035), spot(1, hook + .012, -past + .002), spot(1, hook + .021, .016), spot(1, hook + .022, .030)]
    return out + outer[:0:-1]


def clock():
    with moving("anchor", (0, Y_ANCHOR, Z_ANCHOR), swing="y", amount=SWING, steps=12):
        with placed((0, 0, 0), FRONT):
            plate("steel", anchor_line(), .012, holes=[circle(.0109, 20)], edge=.0018)
            lathe("bronze", [(.0109, -.014), (.022, -.014), (.024, -.012), (.024, .012), (.022, .014), (.0109, .014), (.0109, -.014)], sides=32, edge=.001)
            lathe("steel", [(0, 1.770 - Y_ANCHOR), (.009, 1.770 - Y_ANCHOR), (.011, 1.772 - Y_ANCHOR), (.011, 1.960 - Y_ANCHOR), (.007, 1.964 - Y_ANCHOR), (0, 1.965 - Y_ANCHOR)], sides=24, edge=.0006)
            box("steel", (.022, .0042, .004), (0, 0, 1.9592 - Y_ANCHOR), turned(0, 0, .5), edge=.0006)
    drop = Z_ANCHOR - Z
    with moving("pendulum", (0, Y_PEND, Z_ANCHOR), swing="y", amount=SWING, steps=12):
        with placed((0, 0, 0), FRONT):
            lathe("bronze", [(.0112, -.013), (.021, -.013), (.023, -.011), (.023, .011), (.021, .013), (.0112, .013), (.0112, -.013)], sides=32, edge=.001)
            box("steel", (.050, .0050, .004), (0, .012, .0148), turned(0, 0, .12), edge=.0006)      # wedge
            # the ring: a twelve-pointed rim, open in the middle, so that the axle's nose shows
            teeth = []
            for i in range(24):
                teeth += [polar(r, 2 * pi * i / 24 + rad(t)) for r, t in ((.119, -5.2), (.131, -2.6), (.131, 2.6), (.119, 5.2))]
            with placed((0, -drop, 0)):
                plate("bronze", teeth, .010, holes=[circle(.094, 64)], edge=.0014)
                lathe("bronze", [(.0940, -.0065), (.0975, -.0085), (.104, -.0085), (.106, -.0065), (.106, .0065), (.104, .0085), (.0975, .0085), (.0940, .0065), (.0940, -.0065)], sides=72, edge=.0008)
        # a slim flat bar, drawn out wider at both ends
        forged("steel", [(0, 0, -.018), (0, 0, -drop + .1265)], .021, .0075, (1, 0, 0), marks=.0003, step=.03,
               shape=lambda t: (.52 + .48 * abs(2 * t - 1) ** 3, 1 + .5 * abs(2 * t - 1) ** 4))
        plate("bronze", [(0, .030), (.0125, 0), (0, -.030), (-.0125, 0)], .0115, (0, 0, -drop * .47), X90, edge=.0012)
        collar((0, 0, -drop + .1395), None, (.0225, .0125), .014, .0045)
        # below the ring: a screw to set the beat, and a drawn point
        low = -drop - .118
        lathe("steel", [(0, .004), (.0055, .004), (.0055, -.080), (0, -.080)], (0, 0, low), DOWN @ DOWN, sides=16, edge=.0004)
        lathe("bronze", [(0, -.052), (.012, -.052), (.0165, -.048), (.0165, -.036), (.012, -.032), (0, -.032)], (0, 0, low), sides=20, edge=.0008)
        rings = [[(*polar(r, pi / 4 + k * pi / 2), low + z) for k in range(4)] for r, z in ((.0115, -.066), (.0150, -.078), (.0130, -.090), (.0060, -.130), (.0012, -.165))]
        loft("steel", rings, edge=.0008)


# ------------------------------------------------------------------------------------------------ stopper

def stopper():
    # roller lever on the cam
    long = FOLLOW[0] - ROD
    with placed((-FOLLOW[0], 0, Z + FOLLOW[1]), FRONT):
        lathe("steel", [(0, 1.200), (.0068, 1.200), (.0068, 1.2425), (.0055, 1.2440), (0, 1.2440)], sides=20, edge=.0006)
        plate("steel", [(-.013, -.0016), (.015, -.0024), (.015, .0024), (-.013, .0016)], .004, (0, 0, 1.2378), edge=.0004)
    with moving("follower", (-FOLLOW[0], Y_LEVER, Z + FOLLOW[1]), swing="y", amount=-round(math.degrees(CAM_DEEP / FOLLOW[0]), 2), steps=12):
        with placed((0, 0, 0), FRONT):
            plate("iron_forged", two_eyes(.021, .0135, long, .62), .008, turn=turned(0, pi), holes=[circle(.011, 20)], edge=.0016)
            tube("bronze", (0, 0, -.0052), (0, 0, .0090), .0125, .007, 24, edge=.0006)
            lathe("steel", [(0, .0045), (.0095, .0045), (.0095, .0075), (ROLL - .001, .0078), (ROLL, .0088), (ROLL, .0165), (ROLL - .001, .0175), (.007, .0175), (.006, .0195), (0, .0195)], (-FOLLOW[0], 0, 0), sides=28, edge=.0004)
            lathe("steel", [(0, -.0065), (.007, -.0065), (.007, -.0042), (.0048, -.0040), (.0048, .0190), (0, .0190)], (-long, 0, 0), sides=16, edge=.0004)
    # push rod: round iron with an eye at both ends
    low, high = Z + FOLLOW[1], LEVER_Z
    with moving("push_rod", (-ROD, Y_ROD, low), slide="z", amount=round(PUSH, 4), steps=12):
        h = high - low
        lathe("iron_forged", [(0, .008), (.0085, .008), (.0085, .026), (.0055, .040), (.0055, h - .040), (.0085, h - .026), (.0085, h - .008), (0, h - .008)], sides=16, edge=.0006)
        for z in (0, h):
            tube("iron_forged", (0, -.0060, z), (0, .0050, z), .0130, .0052, 20, edge=.0012)
        # a slotted joint with two wedges sets its length
        box("iron_forged", (.022, .010, .070), (0, 0, h * .33), edge=.002)
        for q in (-.016, .016):
            plate("steel", [(-.020, -.0030), (.022, -.0050), (.022, .0050), (-.020, .0030)], .016, (0, 0, h * .33 + q), X90, edge=.0006)
    # lever above, on a post that stands on the bar of the arch behind
    x, y = -LEVER, BACK_Y
    plate("iron_forged", [(-.030, -.074), (.030, -.074), (.014, -.045), (.012, -.015)] + [polar(.022, rad(-50 + 280 * k / 14)) for k in range(15)] + [(-.012, -.015), (-.014, -.045)], .016, (x, y, LEVER_Z), FRONT, holes=[circle(.008, 16)], edge=.002)
    with placed((x, 0, LEVER_Z), FRONT):
        lathe("steel", [(0, y - .016), (.014, y - .016), (.014, y - .008), (.008, y - .008), (.008, y + .008), (.0135, y + .008), (.0135, 1.2175), (.0078, 1.218), (.0078, 1.2435), (.006, 1.245), (0, 1.245)], sides=20, edge=.0006)
        plate("steel", [(-.014, -.0018), (.016, -.0026), (.016, .0026), (-.014, .0018)], .004, (0, 0, 1.2385), turned(0, 0, .3), edge=.0004)
    angle = round(math.degrees(math.asin(PUSH / (LEVER - ROD))), 2)
    with moving("stopper_lever", (x, Y_LEVER, LEVER_Z), swing="y", amount=-angle, steps=12):
        with placed((0, 0, 0), FRONT):
            r = -LEVER
            far = LEVER - WEIGHT
            up = [(r + .015, -.012), (r + .015, .012), (.10, .014), (.026, .020), (0, .025), (-.026, .021), (-.15, .016), (-far * .75, .012), (-far - .014, .017), (-far - .022, .010),
                  (-far - .012, .002), (-far, -.006), (-far + .016, -.004), (-far * .75, -.004), (-.15, -.015), (-.026, -.021), (0, -.025), (.026, -.020), (.10, -.013)]
            plate("iron_forged", up, .008, holes=[circle(.0122, 20)], edge=.0016)
            tube("bronze", (0, 0, -.0062), (0, 0, .0090), .0135, .008, 24, edge=.0006)
            for q in (r, ROD - LEVER):
                lathe("steel", [(0, -.0065), (.0075, -.0065), (.0075, -.0042), (.0050, -.0040), (.0050, .0205), (0, .0205)], (q, 0, 0), sides=16, edge=.0004)
    # the weight that opens it: a stone in an iron strap
    with moving("stopper_weight", (-WEIGHT, Y_LEVER, LEVER_Z + .002), slide="z", amount=round(-PUSH * (LEVER - WEIGHT) / (LEVER - ROD) * -1, 4), steps=12):
        sweep("iron_forged", [(0, .013 * math.cos(a), -.008 + .013 * math.sin(a)) for a in (2 * pi * k / 20 for k in range(20))], .0032, closed=True, round_=0)
        rod("iron_forged", (0, 0, -.020), (0, 0, -.075), .0045, sides=12)
        lathe("iron_forged", [(0, -.026), (.008, -.026), (.009, -.020), (0, -.017)], sides=12)
        lathe("stone_cut", [(0, -.185), (.028, -.183), (.041, -.170), (.046, -.140), (.044, -.105), (.034, -.080), (.022, -.073), (0, -.072)], sides=28, edge=.002)
        for turn in (0, pi / 2):
            line = [(r, -.1287 + z) for r, z in ((0, .0590), (.024, .0565), (.0365, .046), (.0465, .0230), (.0487, -.012), (.0435, -.0425), (.030, -.0565), (0, -.0585))]
            forged("iron_forged", [(p * math.cos(turn), p * math.sin(turn), z) for p, z in curve(line, 3)] + [(-p * math.cos(turn), -p * math.sin(turn), z) for p, z in curve(line, 3)[::-1][1:]], .014, .0035, (-math.sin(turn), math.cos(turn), 0), marks=.0002, step=.011)
    # stopper rod: a clay head on an iron rod
    foot = STOP_Z + DROP + .001 - LEVER_Z
    with moving("stopper_rod", (0, Y_ROD, LEVER_Z), slide="z", amount=-round(DROP, 4), steps=12):
        tube("iron_forged", (0, -.0060, 0), (0, .0050, 0), .0135, .0052, 20, edge=.0012)
        lathe("iron_forged", [(0, foot + .05), (.0075, foot + .05), (.0075, -.026), (.0085, -.020), (.0085, -.009), (0, -.009)], sides=16, edge=.0006)
        lathe("lime", [(0, foot), (.012, foot + .001), (.022, foot + .006), (.029, foot + .016), (.032, foot + .030), (.031, foot + .056), (.026, foot + .068), (0, foot + .074)], sides=28, edge=.002)
        lathe("iron_forged", [(.0075, foot + .070), (.019, foot + .070), (.019, foot + .077), (.011, foot + .083), (.0075, foot + .083)], sides=20, edge=.0008)


# ------------------------------------------------------------------------------------------------ what the scrolls carry

def lantern(place):
    """A small lantern of horn and iron, hung on the cool side."""
    with placed(place):
        sweep("iron_forged", [(0, .011 * math.cos(a), .003 + .017 * math.sin(a)) for a in (2 * pi * k / 24 for k in range(24))], .0028, closed=True, round_=0)
        chain("iron_forged", (0, 0, -.012), (0, 0, -.075), .036, .0028)
    x, y, z = place
    with placed((x, y, z - .075)):
        sweep("iron_forged", [(.012 * math.cos(a), 0, -.004 + .012 * math.sin(a)) for a in (2 * pi * k / 20 for k in range(20))], .0028, closed=True, round_=0)
        lathe("iron_forged", [(0, -.012), (.007, -.014), (.012, -.022), (.011, -.028), (.020, -.040), (.040, -.062), (.062, -.074), (.062, -.079), (.050, -.079), (0, -.060)][::-1], turn=turned(0, 0, pi / 4), sides=4, edge=.0014)
        for s in (-1, 1):
            for t in (-1, 1):
                rod("iron_forged", (s * .032, t * .032, -.200), (s * .032, t * .032, -.072), .0038, sides=10, edge=0)
        for zz in (-.082, -.196):
            plate("iron_forged", soft_rect(.074, .074, .006, 2), .006, (0, 0, zz), holes=[soft_rect(.056, .056, .004, 1)], edge=.0012)
        for a in range(4):
            with placed((0, 0, 0), turned(0, 0, a * pi / 2)):
                plate("iron_forged", [(-.029, -.084), (-.029, -.128)] + [(p, q - .128) for p, q in pointed(.050, 0, 6)] + [(.029, -.128), (.029, -.084)], .003, (0, -.032, 0), X90, edge=.0006)
        lathe("iron_forged", [(0, -.212), (.010, -.210), (.018, -.204), (.050, -.200), (.050, -.194), (0, -.192)], turn=turned(0, 0, pi / 4), sides=4, edge=.0012)
        lathe("lime", [(0, -.194), (.012, -.194), (.012, -.150), (.009, -.147), (0, -.148)], sides=16, edge=.001)
        lathe("fire", [(0, -.146), (.0042, -.141), (.0055, -.134), (.0038, -.122), (0, -.108)], sides=12)
    mark("light_lantern", (x, y, z - .20))


def skimmer(place):
    """The iron with which the smith draws the slag off the mould on top."""
    with placed(place):
        sweep("iron_forged", [(0, .012 * math.cos(a), .001 + .017 * math.sin(a)) for a in (2 * pi * k / 24 for k in range(24))], .0035, closed=True, round_=0)
        loft("iron_forged", [[(*polar(r, pi / 4 + k * pi / 2 + t), z) for k in range(4)] for r, z, t in [(.006, -.013, 0), (.0085, -.05, 0), (.0095, -.14, 0)] + [(.0085, -.15 - .16 * i / 14, pi * 1.5 * i / 14) for i in range(15)] + [(.0095, -.33, pi * 1.5), (.0080, -.72, pi * 1.5), (.0085, -.80, pi * 1.5)]], edge=.0012)
        with placed((0, .004, -.860), FRONT):       # a flat pierced disc with a turned-up rim
            holes = [circle(.0065, 10)] + [circle(.0065, 10, polar(r, 2 * pi * (k + .5 * (n > 6)) / n)) for r, n in ((.022, 6), (.041, 10)) for k in range(n)]
            plate("iron_forged", circle(.060, 40), .004, holes=holes, edge=.001)
            lathe("iron_forged", [(.058, -.002), (.062, -.001), (.067, .008), (.0645, .009), (.059, .002), (.058, -.002)], sides=40)
            box("iron_forged", (.022, .040, .005), (0, .046, -.0035), edge=.0015)


def carried():
    for s, hang in ((1, lantern), (-1, skimmer)):
        x = s * (WIDE / 2 + BAR + .005)
        spot = crook((x, FRONT_Y, 1.52), s, .22)
        for z in (1.32, 1.475):
            collar((s * (WIDE / 2 + BAR / 2 - .004), FRONT_Y, z), None, (BAR + .028, DEEP + .001), .020, .006, wedge=0)
        hang(tuple(spot + V((0, 0, -.008))))


def make():
    canopy()
    stand()
    keepers()
    wheel()
    bars()
    stream()
    drive()
    click()
    clock()
    stopper()
    carried()
