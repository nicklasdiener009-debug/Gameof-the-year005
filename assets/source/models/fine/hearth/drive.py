"""The drive on the west side: main shaft, two leather bellows with their crank, the air pipe, the shafts to the mould wheel.

How it runs: the main shaft turns (1 turn of it is the measure of every `ratio`). Its 24-tooth pinion drives the 72-tooth
wheel on the crank, so the crank makes one turn in three. Each crank pin runs in the level slot of a crosshead, which can
only slide up and down on two guide rods and so lifts and sinks its bellows evenly: a true sine, no slanting rods.
Three pairs of bevel wheels take the force down, along under the machine and up again to the mould wheel, at a third of the speed.

Extras of the nodes. T = turns of the main shaft:
    spin="x", ratio                         turned by 360 * ratio * T degrees round its own x
    slide="z", amount, ratio, phase         moved by amount * (sin(2 pi (ratio * T + phase)) - sin(2 pi * phase))
    stretch="z", length (at rest) + these   scale z = 1 + that same way / length; the node stands on the still end
"""
import kit
from kit import *

SHAFT = 1.5
CRANK = 2.35
BX, BY = -2.15, .75             # middle of a bellows, north; south is the same turned half round
THROW = .12
REST = pi / 3                   # the crank's place in the rest pose
MODULE = (CRANK - SHAFT) / 48
NECK = .245                     # radius of the leather under its hoops
STILL, MOVING = .475, 1.925     # faces of the end plates that hold the leather, upper one at mid stroke
WHEEL_X = -2.585
FRAMES = (-2.42, -1.88)
GUIDES = (.33, 1.17)
PIPE = .075
RISER = (-1.62, -.45)
FLANGE = V((-1.240, -.15, 2.98))       # the branch of the air ring ends here, its pipe middle stands at x -1.10
UPRIGHT_X, UPRIGHT_Y, HANDOVER = -.736, 1.62, 1.27     # the upright shaft of wheel.py ends here in half a coupling
LAY = .56                       # height of the low shaft
SOLE = .30
BEARINGS = ((-2.7, 0), (-1.35, 0), (1.165, SOLE), (2.7, 0))      # x, and what the stand stands on

SOOT = [((-1.0, -.15, 2.95), .75, .55), ((0, -.1, 1.95), 1.15, .6)]

YZ = Matrix(((0, 0, 1, 0), (1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 0, 1)))      # drawn x, y become y, z; thickness along x
UP, DOWN = Matrix(), towards((0, 0, -1))


# ------------------------------------------------------------------------------------------------ small things

def box(*a, **more):
    return kit.box(*a, **{"rounds": 1, **more})


def plate(*a, **more):
    return kit.plate(*a, **{"rounds": 1, **more})


def gear(*a, **more):
    """As in the kit, its hub and raised rings without the extra round edges."""
    whole = kit.lathe
    kit.lathe = lambda surface, profile, place=(0, 0, 0), turn=None, sides=48, edge=0, **c: whole(surface, profile, place, turn, min(72, sides), 0, **c)
    try:
        return kit.gear(*a, **{"rounds": 1, **more})
    finally:
        kit.lathe = whole


def _block(outline, low, high, edge):
    """A bolt head or nut: straight sides, chamfered top."""
    n, reach = len(outline), max(abs(x) for x, _ in outline) * edge
    points = [(x, y, z) for z in (low, high - reach) for x, y in outline] + [(x * (1 - edge), y * (1 - edge), high) for x, y in outline]
    return raw(points, [(k * n + i, k * n + (i + 1) % n, (k + 1) * n + (i + 1) % n, (k + 1) * n + i) for k in (0, 1) for i in range(n)] + [tuple(range(2 * n, 3 * n))])


def _fixing(kind, outline, low, high, edge, here, size, surface):
    kit._repeat((kind, size, surface), lambda: finish(_block(outline, low * size, high * size, edge), surface, edge=0), here)


def bolt(place, turn=None, size=.03, surface="iron_forged", washer=True):
    """As in the kit, with fewer faces: there are hundreds."""
    here = at(place, turn) @ turned(0, 0, dice().random() * 6)
    if washer:
        _fixing("disc", circle(size * .95, 12), 0, .16, .06, here, size, surface)
    _fixing("top", rect(size, size), .14 if washer else 0, .78, .14, here, size, surface)


def nut(place, turn=None, size=.03, surface="iron_forged"):
    here = at(place, turn) @ turned(0, 0, dice().random() * 6)
    _fixing("disc", circle(size * .95, 12), 0, .16, .06, here, size, surface)
    _fixing("six", circle(size * .62, 6), .14, .76, .12, here, size, surface)
    _fixing("rest", circle(size * .3, 8), .74, 1.06, .2, here, size, surface)


def rivet(place, turn=None, radius=.014, surface="iron_forged"):
    r = radius
    kit._repeat(("button", r, surface), lambda: lathe(surface, [(r, 0), (r * .92, r * .36), (r * .6, r * .68), (0, r * .84)], sides=10), at(place, turn))


def smooth(a, b, x):
    t = min(1, max(0, (x - a) / (b - a)))
    return t * t * (3 - 2 * t)


def bent(points, radius, steps=10):
    """A line through these points with round bends."""
    points = [V(p) for p in points]
    out = [points[0]]
    for before, p, after in zip(points, points[1:], points[2:]):
        a, b = (before - p).normalized(), (after - p).normalized()
        half = a.angle(b) / 2
        far, middle = radius / math.tan(half), p + (a + b).normalized() * radius / math.sin(half)
        u, v = p + a * far - middle, p + b * far - middle
        turn = u.angle(v)
        out += [middle + (u * math.sin(turn * (1 - q / steps)) + v * math.sin(turn * q / steps)) / math.sin(turn) for q in range(steps + 1)]
    return out + [points[-1]]


def hull(discs, steps=20):
    """The outline round some discs (x, y, radius): eyes, webs, levers."""
    cloud = sorted({(round(x + r * math.cos(2 * pi * i / (4 * steps)), 6), round(y + r * math.sin(2 * pi * i / (4 * steps)), 6))
                    for x, y, r in discs for i in range(4 * steps)})

    def half(line):
        out = []
        for p in line:
            while len(out) > 1 and (out[-1][0] - out[-2][0]) * (p[1] - out[-2][1]) - (out[-1][1] - out[-2][1]) * (p[0] - out[-2][0]) <= 0:
                out.pop()
            out.append(p)
        return out[:-1]
    return half(cloud) + half(cloud[::-1])


def long_hole(half, high, steps=10):
    """A level slot with round ends."""
    r = high / 2
    return [(half - r + r * math.cos(a), r * math.sin(a)) for a in (-pi / 2 + pi * i / steps for i in range(steps + 1))] + \
           [(-half + r + r * math.cos(a), r * math.sin(a)) for a in (pi / 2 + pi * i / steps for i in range(steps + 1))]


def grease_cup(place, turn=None, size=1.0):
    s = size
    lathe("brass", [(0, 0), (.009 * s, 0), (.009 * s, .010 * s), (.007 * s, .013 * s), (.007 * s, .020 * s), (.017 * s, .027 * s), (.020 * s, .034 * s),
                    (.020 * s, .050 * s), (.023 * s, .052 * s), (.023 * s, .060 * s), (.018 * s, .065 * s), (.008 * s, .070 * s), (.0055 * s, .074 * s),
                    (.0075 * s, .080 * s), (.005 * s, .086 * s), (0, .087 * s)], place, turn, 16)


def collar(x, y, z, axis, radius, wide=.022, more=.016, surface="steel"):
    """A set collar with its screw, in the middle of a shaft along this axis."""
    d = V(axis)
    p = V((x, y, z))
    r = radius + more
    lathe(surface, [(radius - .002, -wide / 2), (r - .004, -wide / 2), (r, -wide / 2 + .004), (r, wide / 2 - .004), (r - .004, wide / 2), (radius - .002, wide / 2)], p, towards(d), 24)
    side = V((0, -1, 0)) if abs(d.y) < .5 else V((-1, 0, 0))
    bolt(p + side * (r - .001), towards(side), .010, "steel", washer=False)


# ------------------------------------------------------------------------------------------------ bevel wheels

def bevel(surface, teeth, mate, module, apex, out, to_mate, gap=False, bore=.016, share=.32, hub=None):
    """A bevel wheel with straight teeth that all run to the point where both axles cross.
    `out` looks from there along its own axle to the wheel, `to_mate` along the axle of the other one.
    One of a pair has a tooth on the touching line, the other a gap there."""
    cone = math.atan2(teeth, mate)
    far = module * teeth / 2 / math.sin(cone)
    near = 1 - share
    s, c = math.sin(cone), math.cos(cone)

    def spot(h, a, k=1.0):
        r, z = (far * s + h * c) * k, (far * c - h * s) * k
        return (r * math.cos(a), r * math.sin(a), z * 1.0)
    flank = ((-.66, -1.2), (-.50, -.3), (-.36, .4), (-.20, 1), (.20, 1), (.36, .4), (.50, -.3), (.66, -1.2))
    line = [(h * module, 2 * pi / teeth * (i + (.5 if gap else 0)) + pi / teeth * f) for i in range(teeth) for f, h in flank]
    n, deep = len(line), -2.7 * module
    points = [spot(h, a) for h, a in line] + [spot(h, a, near) for h, a in line] + \
             [spot(deep, a) for _, a in line] + [spot(deep, a, near) for _, a in line]
    faces = []
    for i in range(n):
        j = (i + 1) % n
        faces += [(i, j, n + j, n + i), (2 * n + i, 2 * n + j, j, i), (n + i, n + j, 3 * n + j, 3 * n + i), (3 * n + i, 3 * n + j, 2 * n + j, 2 * n + i)]
    z = V(out).normalized()
    x = V(to_mate).normalized()
    turn = Matrix((x, z.cross(x), z)).transposed().to_4x4()
    with placed(apex, turn):
        mesh = raw(points, faces)
        shape = bmesh.new()
        shape.from_mesh(mesh)
        bmesh.ops.recalc_face_normals(shape, faces=shape.faces)
        shape.to_mesh(mesh)
        shape.free()
        finish(mesh, surface, edge=0, grain=2)
        r1, z1 = spot(deep, 0)[0], spot(deep, 0)[2]
        r0, z0 = spot(deep, 0, near)[0], spot(deep, 0, near)[2]
        hub = hub or max(bore * 1.75, r1 * .42)
        back = z1 + .016
        # a dished web from the toothed ring to the hub
        lathe(surface, [(bore, z0 - .002), (hub * .86, z0 - .002), (hub, z0 + .003), (hub, z0 + .006), (r0 + .001, z0 + .004), (r1 + .002, z1 - .002), (r1 - .004, z1 + .002),
                        (hub + .006, z1 + .001), (hub, z1 + .006), (hub, back - .003), (hub - .003, back), (bore, back), (bore, z0 - .002)], sides=32)
        bolt((0, -hub, back - .008), towards((0, -1, 0)), .008, "steel", washer=False)
    return far


# ------------------------------------------------------------------------------------------------ main shaft

def sprocket(x):
    """The chain wheel for the lift: 24 teeth, pitch radius 0.20, rollers of 0.028."""
    teeth, r, roll = 24, .20, .0143
    step, line = 2 * pi / teeth, []
    for i in range(teeth):
        a = i * step
        for q in range(5):      # the seat of a roller
            b = pi + math.radians(62) * (q / 2 - 1)
            line.append((a, r + roll * math.cos(b), -roll * math.sin(b)))
        line += [(a + step / 2, r + .0135, -.0045), (a + step / 2, r + .0135, .0045)]
    outline = [(p * math.cos(a) - q * math.sin(a), p * math.sin(a) + q * math.cos(a)) for a, p, q in line]
    holes = []
    for i in range(6):                          # pointed windows, tips to the hub
        c, s_ = math.cos(pi / 3 * i), math.sin(pi / 3 * i)
        lying = [(-.030, .010), (-.022, 0), (.022, 0), (.030, .010), *pointed(.060, .018, 7, 1.0)[::-1]]
        holes.append([((.150 - v) * c - u * s_, (.150 - v) * s_ + u * c) for u, v in lying])
    with placed((x, 0, 0), Y90):
        plate("iron_cast", outline, .0105, holes=holes + [circle(.045, 40)], edge=.0014)
        for s in (-1, 1):
            tube("iron_cast", (0, 0, s * .00525 - .003), (0, 0, s * .00525 + .003), .172, .158, 60, 0)
        lathe("iron_cast", [(.044, -.036), (.066, -.036), (.071, -.031), (.071, -.013), (.080, -.005), (.080, .005), (.071, .013), (.071, .031), (.066, .036), (.044, .036), (.044, -.036)], sides=24)
        for i in range(2):
            bolt((.071 * math.cos(i * pi / 2), .071 * math.sin(i * pi / 2), .022), towards((math.cos(i * pi / 2), math.sin(i * pi / 2), 0)), .012, "steel", washer=False)


def coupling(side):
    """Half a flanged coupling, its face at x = 3."""
    with placed((side * 3, 0, 0), towards((-side, 0, 0))):
        lathe("iron_cast", [(0, .012), (.030, .012), (.034, 0), (.094, 0), (.100, .005), (.100, .024), (.095, .029), (.082, .030), (.076, .034), (.069, .044), (.066, .056),
                            (.066, .112), (.070, .114), (.070, .126), (.065, .131), (.045, .131)], sides=64)
        for i in range(6):
            a = 2 * pi * i / 6
            nut((.084 * math.cos(a), .084 * math.sin(a), .0295), UP, .016)
        bolt((0, .066, .085), towards((0, 1, 0)), .014, "steel", washer=False)
        box("steel", (.012, .012, .062), (.045, 0, .150), edge=.0015)


def main_shaft():
    with moving("main_shaft", (0, 0, SHAFT), spin="x", ratio=1.0):
        line = [(0, -2.985), (.043, -2.985), (.045, -2.98), (.045, 2.98), (.043, 2.985), (0, 2.985)]
        lathe("steel", line, turn=Y90, sides=32)
        for side in (-1, 1):
            coupling(side)
        for x, _ in BEARINGS:
            for s in (-1, 1):
                if (x, s) != (-2.7, 1):         # there the pinion's hub does it
                    collar(x + s * .071, 0, 0, (1, 0, 0), .045, .018)
        gear("steel", 24, MODULE, .05, (WHEEL_X, 0, 0), Y90, spokes=0, bore=.0445, hub=.078)
        for q in range(6):                      # turned face and pins of the pinion
            a = pi * q / 3
            rivet((WHEEL_X - .025, .13 * math.cos(a), .13 * math.sin(a)), towards((-1, 0, 0)), .012, "bronze")
        for s in (-1, 1):
            tube("steel", (WHEEL_X + s * .025 - .002, 0, 0), (WHEEL_X + s * .025 + .002, 0, 0), .178, .166, 60, 0)
        sprocket(.62)
        bevel("bronze", 20, 20, .0085, (UPRIGHT_X, 0, 0), (-1, 0, 0), (0, 0, -1), bore=.0445, hub=.058)


def pedestal(x, foot):
    """Cast stand with a plummer block: bronze shells, cap with two nuts, grease cup."""
    top = SHAFT - .078
    span = top - .040 - foot
    k = span / (top - .040)
    windows_at = ((.150, foot + .08 * k, foot + .40 * k), (.118, foot + .70 * k, foot + 1.07 * k))
    with placed((x, 0, 0)):
        def side(s, inset):
            """Half of the waisted outline, from the foot up."""
            return [(s * (.105 + .095 * (1 - t) ** 2.6 - inset), foot + .022 + span * t) for t in (i / 16 for i in range(17))]
        outer = side(1, 0) + side(-1, 0)[::-1]
        inner = [(a, min(max(b, foot + .034), top - .032)) for a, b in side(1, .014) + side(-1, .014)[::-1]]
        plate("iron_cast", outer, .094, turn=YZ, holes=[inner], edge=.004)
        windows = []
        for wide, low, spring in windows_at:
            windows.append([(-wide / 2, low), *pointed(wide, spring, 10, 1.3), (wide / 2, low)][::-1])
        web = [(a, min(max(b, foot + .030), top - .026)) for a, b in side(1, .010) + side(-1, .010)[::-1]]
        plate("iron_cast", web, .018, turn=YZ, holes=windows, edge=.003)
        for wide, low, spring in windows_at:
            ring = [(-wide / 2, low), *pointed(wide, spring, 10, 1.3), (wide / 2, low)]
            out = [(-wide / 2 - .010, low - .010), *outward(pointed(wide, spring, 10, 1.3), .010), (wide / 2 + .010, low - .010)]
            plate("iron_cast", out[::-1], .034, turn=YZ, holes=[ring], edge=.003)
        box("iron_cast", (.118, .46, .024), (0, 0, foot + .012), edge=.005)
        for y in (-.2125, .2125):
            bolt((0, y, foot + .024), UP, .022)
        if x == -2.7:                            # maker's plate: a gear on a round plate
            with placed((-.009, 0, foot + .645 * k), towards((-1, 0, 0))):
                lathe("brass", [(.034, 0), (.034, .003), (.031, .0045), (.029, .003), (0, .003)], sides=32)
                plate("brass", [(q * math.cos(a), q * math.sin(a)) for i in range(12) for f, q in ((-.3, .017), (-.17, .022), (.17, .022), (.3, .017)) for a in (2 * pi * (i + f) / 12,)], .003, (0, 0, .0045), holes=[circle(.010, 20)], edge=.0006)
        box("iron_cast", (.112, .27, .020), (0, 0, top - .010), edge=.004)
        for t, high in ((.645, .013), (.955, .010)):              # mouldings round the stand
            half = .105 + .095 * (1 - t) ** 2.6
            for s in (-1, 1):
                box("iron_cast", (.106, .020, high), (0, s * (half - .004), foot + .022 + span * t), edge=.004)
        # the block
        base = [(-.125, 0), (.125, 0), (.125, .020), (.088, .026), (.078, .040), (.078, .0765), (.0465, .0765)] + \
               [(.0465 * math.cos(a), .078 + .0465 * math.sin(a)) for a in (-pi * i / 14 for i in range(1, 14))] + [(-.0465, .0765), (-.078, .0765), (-.078, .040), (-.088, .026), (-.125, .020)]
        plate("iron_cast", base, .092, (0, 0, top), YZ, edge=.004)
        arc = [(.068 * math.cos(a), .068 * math.sin(a)) for a in (math.radians(12 + 156 * i / 18) for i in range(19))]
        cap = [(.0465, .0025), (.098, .0025), (.098, .020), (.071, .024)] + arc[2:-2] + [(-.071, .024), (-.098, .020), (-.098, .0025), (-.0465, .0025)] + \
              [(-.0465 * math.cos(a), .0025 + .0465 * math.sin(a)) for a in (pi * i / 14 for i in range(1, 14))]
        plate("iron_cast", cap, .084, (0, 0, SHAFT), YZ, edge=.004)
        for s in (-1, 1):
            nut((0, s * .086, SHAFT + .020), UP, .020)
            box("iron_cast", (.040, .020, .014), (0, s * .110, top + .024), edge=.004)
            lathe("bronze", [(.0455, 0), (.0585, 0), (.060, .002), (.060, .008), (.0585, .010), (.0455, .010), (.0455, 0)], (s * .046 - (.010 if s < 0 else 0), 0, SHAFT), Y90, 32)
            for y in (-.109, .109):
                bolt((s * .034, y, top + .020), UP, .013)
        lathe("bronze", [(.0455, -.046), (.0466, -.046), (.0466, .046), (.0455, .046), (.0455, -.046)], (0, 0, SHAFT), Y90, 32)
        lathe("iron_cast", [(.016, -.004), (.016, .004), (.013, .007), (0, .007)], (0, 0, SHAFT + .068), sides=24)
        grease_cup((0, 0, SHAFT + .074))


# ------------------------------------------------------------------------------------------------ bellows

def leather_shape(low, high, seam, folds=7, inner=NECK, outer=.344):
    """Pleats of soft leather between two necks. Returns radius(angle, t) and height(a, t), t 0..1 along the whole."""
    d = random.Random(int(low * 1000 + high * 3000 + seam * 10))
    neck = .036 / (high - low)
    waves = [[(k, d.uniform(.5, 1), d.random() * 2 * pi) for k in (17, 23, 31, 41)] for _ in range(folds + 1)]
    broad = [[(k, d.uniform(.4, 1), d.random() * 2 * pi) for k in (2, 3, 5, 8)] for _ in range(folds)]
    sizes = [d.uniform(-.0035, .0035) for _ in range(folds)]

    def pleat(t):
        q = (t - neck) / (1 - 2 * neck) * folds
        return (None, 0) if q <= 0 or q >= folds else (int(q), q - int(q))

    def radius(a, t):
        i, q = pleat(t)
        out = inner
        if i is not None:
            fold = math.sin(pi * q)
            soft = sum(s * math.sin(k * a + p) for k, s, p in broad[i]) / 2
            # a flank that runs out from the hoop to a soft round edge
            belly = 1.08 * fold ** 1.15 / (1 + .08 * fold ** 6)
            out += (outer - inner + sizes[i] + .0055 * soft) * belly
            # gathers: deep beside the hoop, running out towards the edge of the fold
            near = waves[i] if q < .5 else waves[i + 1]
            far = min(q, 1 - q)
            pull = smooth(.02, .13, far) * (1 - smooth(.16, .52, far))
            ripple = sum(s * math.sin(k * a + p) for k, s, p in near) / 2.0
            out += .0125 * pull * (ripple - .45 * abs(ripple))
        off = abs((a - seam + pi) % (2 * pi) - pi) * inner
        return out + .0035 * (1 - smooth(.017, .021, off))

    def height(a, t):
        i, q = pleat(t)
        z = low + (high - low) * t
        if i is not None:                                       # each fold hangs over the hoop below it
            fold = math.sin(pi * q)
            z -= (.021 + .005 * math.sin(2 * a + broad[i][0][2]) + .003 * math.sin(5 * a + broad[i][1][2])) * fold ** 1.5
        return z
    return radius, height, neck


def leather(low, high, seam, folds=7, around=96, rows=10):
    """The leather with its sewn seam, seen from its lower end at z 0, and a thin hoop in each fold."""
    radius, height, neck = leather_shape(low, high, seam, folds)
    turns = [2 * pi * i / around for i in range(around)]
    for s in (-.021, -.017, .017, .021):                        # points where the seam's edge steps
        turns.append((seam + s / NECK) % (2 * pi))
    turns = sorted(turns)
    n = len(turns)
    heights = [0, neck * .5] + [neck + (1 - 2 * neck) * (i + q / rows) / folds for i in range(folds) for q in range(rows)] + [1 - neck, 1 - neck * .5, 1]
    points = [(radius(a, t) * math.cos(a), radius(a, t) * math.sin(a), height(a, t)) for t in heights for a in turns]
    faces = [(k * n + i, k * n + (i + 1) % n, (k + 1) * n + (i + 1) % n, (k + 1) * n + i) for k in range(len(heights) - 1) for i in range(n)]
    mesh = raw(points, faces)
    run = [0]
    for k in range(1, len(heights)):
        run.append(run[-1] + math.dist((radius(1, heights[k]), height(1, heights[k])), (radius(1, heights[k - 1]), height(1, heights[k - 1]))))
    layer, c = mesh.uv_layers.new(name="UVMap"), 0
    du, dv = dice().random() * 3, dice().random() * 3
    for k in range(len(heights) - 1):
        for i in range(n):
            u0, u1 = turns[i] * .31, (turns[i + 1] if i + 1 < n else turns[0] + 2 * pi) * .31
            for u, v in ((u0, run[k]), (u1, run[k]), (u1, run[k + 1]), (u0, run[k + 1])):
                layer.data[c].uv = (u + du, v + dv)
                c += 1
    finish(mesh, "leather", edge=0, uv=False)
    # two rows of stitches, one drop-shaped thread after the other
    points, faces = [], []
    for side in (-.0115, .0115):
        a = seam + side / .30
        way, t, last = 0, neck * 1.1, None
        while t < 1 - neck * 1.1:
            here = V((radius(a, t) * math.cos(a), radius(a, t) * math.sin(a), height(a, t)))
            if last is not None:
                way += (here - last).length
            last = here
            if way > .023:
                way = 0
                before, after = (V((radius(a, t + e), 0, height(a, t + e))) for e in (-.0006, .0006))
                d = (after - before).normalized()
                along = V((d.x * math.cos(a), d.x * math.sin(a), d.z))
                across = V((-math.sin(a), math.cos(a), 0))
                up, base = across.cross(along), len(points)
                for x, r in ((-.0078, .0007), (0, .0026), (.0078, .0007)):
                    points += [here + along * x + (across * math.cos(b) + up * math.sin(b)) * r for b in (2 * pi * j / 4 for j in range(4))]
                for k in range(2):
                    faces += [(base + k * 4 + j, base + k * 4 + (j + 1) % 4, base + k * 4 + 4 + (j + 1) % 4, base + k * 4 + 4 + j) for j in range(4)]
                faces += [tuple(base + j for j in range(3, -1, -1)), tuple(base + 8 + j for j in range(4))]
            t += .0004
    finish(raw(points, faces), "rope", edge=0)
    def high_at(t):
        return low + (high - low) * t
    for i in range(1, folds):                                   # the hoops, each drawn tight with a small screw
        t = neck + (1 - 2 * neck) * i / folds
        r = NECK + .0055
        lathe("iron_forged", [(r + .0055 * math.cos(b), .0065 * math.sin(b)) for b in (2 * pi * j / 6 for j in range(7))], (0, 0, high_at(t)), sides=48)
        a = seam + math.radians(16)
        with placed((0, 0, high_at(t)), turned(0, 0, a)):
            for s in (-1, 1):
                box("iron_forged", (.022, .006, .014), (r + .013, s * .007, 0), edge=.0015)
            rod("steel", (r + .016, -.018, 0), (r + .016, .018, 0), .003, 10, 0)
            for s in (-1, 1):
                plate("steel", circle(.0062, 6), .005, (r + .016, s * .0125, 0), X90, edge=.0006)


def lugged(radius=.362, lug=.044):
    """Round end plate with an eye on each side for the guide rods, drawn round its middle."""
    out = (GUIDES[1] - GUIDES[0]) / 2
    line = []
    for s in (1, -1):
        base = pi / 2 if s > 0 else -pi / 2
        line += [(radius * math.cos(a), radius * math.sin(a)) for a in (base - pi / 2 + (pi / 2 - .24) * i / 18 for i in range(19))]
        line += [(lug * math.cos(a), s * out + lug * math.sin(a)) for a in (base - pi / 2 + pi * i / 14 for i in range(15))]
        line += [(radius * math.cos(a), radius * math.sin(a)) for a in (base + .24 + (pi / 2 - .24) * i / 18 for i in range(18))]
    return line


def neck_band(z, up, seam):
    """The strap that holds the end of the leather on the collar of an end plate."""
    r, mid = NECK, z + up * .018
    lathe("iron_forged", [(r - .001, mid - .011), (r + .007, mid - .011), (r + .0085, mid - .0095), (r + .0085, mid + .0095), (r + .007, mid + .011), (r - .001, mid + .011)], sides=64)
    with placed((0, 0, mid), turned(0, 0, seam + math.radians(16))):
        for s in (-1, 1):
            box("iron_forged", (.030, .006, .022), (r + .020, s * .009, 0), edge=.0015)
        nut((r + .024, .012, 0), towards((0, 1, 0)), .012)
        bolt((r + .024, -.012, 0), towards((0, -1, 0)), .012)


def end_plate(z, up):
    """An end plate whose face towards the leather lies at z; up +1 for the lower one."""
    thick = .022
    mid = z - up * thick / 2
    out = (GUIDES[1] - GUIDES[0]) / 2
    plate("iron_cast", lugged(), thick, (0, 0, mid), holes=[circle(.022, 24, (0, s * out)) for s in (-1, 1)], edge=.004)
    # the collar under the leather, a raised rim, ribs to the middle
    lathe("iron_cast", [(.194, z - up * .002), (NECK - .0025, z - up * .002), (NECK - .0025, z + up * .036), (NECK - .009, z + up * .040), (.198, z + up * .040), (.194, z - up * .002)][::up], sides=64)
    back = z - up * thick
    lathe("iron_cast", [(.336, back + up * .002), (.336, back - up * .007), (.340, back - up * .011), (.350, back - up * .011), (.354, back - up * .007), (.354, back + up * .002)][::-up], sides=64)
    for s in (-1, 1):
        lathe("iron_cast", [(.024, back + up * .001), (.040, back + up * .001), (.036, back - up * .018), (.024, back - up * .018)][::-up], (0, s * out, 0), sides=32)


def bellows(name, off, phase):
    """One bellows with frame and crosshead, for the north side. off: the way it stands above mid stroke."""
    seam = pi + .55 if name == "north" else -.55 + 0            # seams look to the south-west in both
    does = dict(amount=THROW, ratio=-1 / 3, phase=phase)
    with placed((BX, 0, 0), None if name == "north" else turned(0, 0, pi)):
        guides()
        with placed((0, BY, 0)):
            end_plate(STILL, 1)
            neck_band(STILL, 1, seam)
            for i in range(8):                                   # ribs from the air chest to the rim
                a = 2 * pi * (i + .5) / 8
                rib = [(.095, 0), (.330, 0), (.330, -.012), (.17, -.030), (.095, -.075)]
                plate("iron_cast", rib[::-1], .012, (0, 0, STILL - .022), turned(0, 0, a) @ X90, edge=.002)
            for s in (-1, 1):                                    # pinch screws on the guide rods
                y = s * (GUIDES[1] - GUIDES[0]) / 2
                bolt((-.043, y, STILL - .011), towards((-1, 0, 0)), .013)
        with moving(f"bellows_{name}_pleats", (0, BY, STILL), stretch="z", length=MOVING + off - STILL, **does):
            leather(0, MOVING + off - STILL, seam)
        with moving(f"bellows_{name}_plate", (0, BY, MOVING + off), slide="z", **does):
            end_plate(0, -1)
            neck_band(0, -1, seam)
            crosshead(CRANK - MOVING, seam)


def crosshead(z, seam):
    """What sits on the moving plate: ribs, two air flaps, the pull rod and the slotted beam on the guide rods. z: height of the slot."""
    top, out = .022, (GUIDES[1] - GUIDES[0]) / 2
    lathe("iron_cast", [(0, top - .002), (.078, top - .002), (.078, top + .006), (.058, top + .014), (.040, top + .032), (.034, top + .046), (0, top + .046)], sides=24)
    for i in range(6):
        a = 2 * pi * (i + .5) / 6
        plate("iron_cast", [(.034, 0), (.334, 0), (.334, .010), (.16, .018), (.040, .044)], .012, (0, 0, top), turned(0, 0, a) @ X90, edge=.002)
    for s in (-1, 1):                                            # air comes in under leather flaps
        with placed((s * .175, 0, top)):
            lathe("bronze", [(.0, -.002), (.062, -.002), (.062, .004), (.058, .007), (.046, .007), (.044, .004), (0, .004)], sides=32)
            plate("leather", hull([(0, 0, .050), (-s * .0, .060, .026)]), .006, (0, 0, .0105), edge=.002)
            plate("iron_forged", circle(.034, 32), .004, (0, 0, .0155), edge=.001)
            box("iron_forged", (.056, .018, .005), (0, .068, .016), edge=.0015)
            for t in (-1, 1):
                rivet((t * .018, .068, .0185), UP, .006)
            rivet((0, 0, .0175), UP, .009, "bronze")
    # pull rod
    lathe("steel", [(0, top + .04), (.016, top + .04), (.016, top + .10), (.0125, top + .115), (.0125, z - .075), (.016, z - .062), (.016, z + .07), (.014, z + .073), (0, z + .073)], sides=24)
    plate("iron_forged", circle(.027, 6), .020, (0, 0, top + .057), edge=.002)
    for s in (-1, 1):
        plate("iron_forged", circle(.026, 6), .018, (0, 0, z + s * .052), edge=.002)
    # three blocks on the back of the beam
    face = -.052
    for y, bore in ((-out, .0265), (0, .016), (out, .0265)):
        r = .040 if y else .034
        shape = [(-r * .80, 0), (r * .80, 0)]
        with placed((0, y, z)):
            lathe("iron_cast", [(bore, -.043), (r - .004, -.043), (r, -.039), (r, .039), (r - .004, .043), (bore, .043), (bore, -.043)], sides=24)
            box("iron_cast", (-face - r * .6, .088 if y else .070, .062), ((face - r * .6) / 2, 0, 0), edge=.004)
            if y:
                lathe("bronze", [(.0205, -.056), (.032, -.056), (.034, -.053), (.034, -.045), (.0265, -.043), (.0265, .043), (.034, .045), (.034, .053), (.032, .056), (.0205, .056), (.0205, -.056)], sides=32)
            for t in (-1, 1):
                bolt((face - .024, t * (.030 if y else .024), 0), towards((-1, 0, 0)), .015)
    # the beam, drawn with y from the shaft's middle line
    def depth(y):
        """Half its height: full round the slot, slimmer to the outer end."""
        return .062 if y < .10 else .062 - .022 * smooth(.10, .34, y)
    end = GUIDES[1] + .056
    ys = [-.150 + .37 * i / 12 for i in range(13)] + [.22 + (end - .03 - .22) * i / 20 for i in range(1, 21)]
    low = [(y, -depth(y)) for y in ys]
    nose = [(-.150 - .062 * math.sin(a), -.062 * math.cos(a)) for a in (pi - pi * i / 12 for i in range(1, 12))]
    tail = [(end - .03 + .0, -depth(1)), (end, -depth(1) + .03), (end, depth(1) - .03)]
    outline = low + tail[1:] + [(y, -h) for y, h in low[::-1]] + nose
    holes = [long_hole(.166, .068)]
    for a, b in ((.40, .52), (.55, .67), (.83, .95), (.98, 1.10)):      # pointed openings lying on their side
        lying = pointed(.034, (b - a) - .040, 8, 1.2)
        holes.append([(a + y, x) for x, y in [(-.017, 0), *lying, (.017, 0)]])
    with placed((-.064, -BY, z), YZ):
        plate("iron_forged", outline, .024, holes=holes, edge=.0035)
        plate("bronze", long_hole(.174, .084), .032, holes=[long_hole(.157, .053)], edge=.002)
        for s in (-1, 1):
            for y in (-.10, 0, .10):
                rivet((y, s * .0505, -.012), DOWN, .0065)


def guides():
    """Two turned guide rods with feet, for one side."""
    for y in GUIDES:
        lathe("steel", [(0, .03), (.0200, .03), (.0200, 2.600), (0, 2.600)], (0, y, 0), sides=32)
        lathe("iron_cast", [(0, 0), (.066, 0), (.068, .003), (.068, .015), (.064, .019), (.050, .021), (.040, .030), (.033, .050), (.031, .075), (.035, .080), (.035, .092), (.031, .097), (.0195, .097)],
              (0, y, 0), sides=32)
        for i in range(3):
            a = pi / 2 + 2 * pi * i / 3
            bolt((.0535 * math.cos(a), y + .0535 * math.sin(a), .0195), UP, .013)
        nut((0, y, 2.657), UP, .034)
        rod("steel", (0, y, 2.59), (0, y, 2.66), .013)


# ------------------------------------------------------------------------------------------------ crank and its frame

def arch_frame(x, out):
    """Slender pointed frame over the shaft that carries a crank bearing. out: the side its ribs look to."""
    wide, band, spring = .60, .064, 1.714
    line = pointed(wide, spring, 18)
    with placed((x, 0, 0), YZ):
        inner = [(-wide / 2, .02)] + line + [(wide / 2, .02)]
        outer = [(-wide / 2 - band - .036, .02), (-wide / 2 - band - .030, .06), (-wide / 2 - band - .010, .16), (-wide / 2 - band, .30)] + outward(line, band) + \
                [(wide / 2 + band, .30), (wide / 2 + band + .010, .16), (wide / 2 + band + .030, .06), (wide / 2 + band + .036, .02)]
        plate("iron_cast", outer + inner[::-1], .016, edge=.003)
        # flanges along both edges
        edge_in = [(-wide / 2, .02)] + line + [(wide / 2, .02)]
        edge_in2 = [(-wide / 2 - .011, .02)] + outward(line, .011) + [(wide / 2 + .011, .02)]
        plate("iron_cast", edge_in2 + edge_in[::-1], .046, edge=.003)
        rim = outer[:4] + outward(line, band) + outer[-4:]
        rim2 = [(p + (.011 if p < 0 else -.011), q) for p, q in outer[:4]] + outward(line, band - .011) + [(p - .011, q) for p, q in outer[-4:]]
        plate("iron_cast", rim + rim2[::-1], .046, edge=.003)
        for s in (-1, 1):
            box("iron_cast", (.150, .020, .086), (s * (wide / 2 + band / 2 + .012), .010, 0), edge=.004)
            for t in (-1, 1):
                bolt((s * (wide / 2 + band / 2 + .012) + s * .012, .020, t * .032), towards((0, 1, 0)), .014)
            # a cross rib where the arch springs
            box("iron_cast", (band - .010, .012, .044), (s * (wide / 2 + band / 2), spring - .06, 0), edge=.002)
            box("iron_cast", (band - .010, .012, .044), (s * (wide / 2 + band / 2), .90, 0), edge=.002)
    with placed((x, 0, CRANK)):                                  # the bearing on its tip
        half = .036
        lower = [(-.092, -.002), (-.092, -.022), (-.070, -.034), (-.055, -.075), (.055, -.075), (.070, -.034), (.092, -.022), (.092, -.002), (.036, -.002)] + \
                [(.036 * math.cos(a), .036 * math.sin(a)) for a in (-pi * i / 14 for i in range(1, 14))] + [(-.036, -.002)]
        plate("iron_cast", lower, half * 2, turn=YZ, edge=.004)
        upper = [(.036, .002), (.092, .002), (.092, .018), (.060, .022)] + [(.056 * math.cos(a), .056 * math.sin(a)) for a in (math.radians(28 + 124 * i / 14) for i in range(15))] + \
                [(-.060, .022), (-.092, .018), (-.092, .002), (-.036, .002)] + [(-.036 * math.cos(a), .036 * math.sin(a)) for a in (pi * i / 14 for i in range(1, 14))]
        plate("iron_cast", upper, half * 1.8, turn=YZ, edge=.004)
        lathe("bronze", [(.0325, -.046), (.044, -.046), (.046, -.044), (.046, -.036), (.0362, -.036), (.0362, .036), (.046, .036), (.046, .044), (.044, .046), (.0325, .046), (.0325, -.046)], turn=Y90, sides=32)
        for s in (-1, 1):
            nut((0, s * .076, .0175), UP, .016)
        grease_cup((0, 0, .054), size=.9)


def frame():
    for x in FRAMES:
        arch_frame(x, 1)
    for s in (-1, 1):                                            # ties between the two frames, through a block on the guide rod
        y = s * GUIDES[0]
        for z in (.30, 1.70):
            rod("iron_forged", (FRAMES[0] - .030, y, z), (FRAMES[1] + .030, y, z), .011, 20)
            box("iron_cast", (.062, .058, .046), (BX, y, z), edge=.006)
            tube("iron_cast", (BX, y, z - .032), (BX, y, z + .032), .030, .0195, 32, .003)
            for x, d in ((FRAMES[0] - .008, -1), (FRAMES[1] + .008, 1)):
                nut((x, y, z), towards((d, 0, 0)), .020)
                nut((x - d * .016, y, z), towards((-d, 0, 0)), .020)
    # top beam: a flanged casting over all four guide rods, its lower edge two flat pointed arches
    z, end = 2.62, GUIDES[1] + .055
    with placed((BX, 0, 0)):
        low = []
        for i in range(61):
            y = -end + 2 * end * i / 60
            near = min(abs(abs(y) - g) for g in GUIDES)
            low.append((y, z - .010 - .028 * (1 - smooth(.035, .16, near)) if abs(y) <= end else z))
        plate("iron_cast", low + [(end, z + .024), (-end, z + .024)], .014, turn=YZ, edge=.003)
        box("iron_cast", (.070, 2 * end, .012), (0, 0, z + .025), edge=.004)
        for s in (-1, 1):
            for g in GUIDES:
                lathe("iron_cast", [(.013, z - .040), (.032, z - .040), (.034, z - .037), (.030, z - .028), (.030, z + .022), (.034, z + .0305), (.034, z + .034), (.032, z + .0365), (.013, z + .0365), (.013, z - .040)], (0, s * g, 0), sides=24)
    for s in (-1, 1):                                            # stays from the beam down to the shoulders of both frames
        for x in FRAMES:
            d = 1 if x > BX else -1
            a, b = V((BX + d * .012, s * .235, z + .015)), V((x - d * .012, s * .235, 2.132))
            sweep("iron_forged", bent([a, a + V((d * .085, 0, 0)), V((b.x, b.y, b.z + .10)), b + V((0, 0, -.060))], .05, 6), rect(.028, .008), edge=.0015)
            bolt((x - d * .016, s * .235, 2.078), towards((-d, 0, 0)), .014)
            bolt((BX + d * .048, s * .235, z + .010), DOWN, .012)


def crank():
    pin = V((0, math.cos(REST) * THROW, math.sin(REST) * THROW))
    with moving("crank", (0, 0, CRANK), spin="x", ratio=-1 / 3):
        gear("iron_cast", 72, MODULE, .046, (WHEEL_X, 0, 0), Y90, spokes=6, hub=.085, bore=.0315, rim=.038, phase=pi / 72)
        for i in range(6):                       # a rib along each spoke, front and back
            with placed((WHEEL_X, 0, 0), Y90 @ turned(0, 0, pi / 3 * i)):
                for s in (-1, 1):
                    plate("iron_cast", [(.082, -.021), (.30, -.014), (.560, -.017), (.560, .017), (.30, .014), (.082, .021)], .012, (0, 0, s * .027), turned(), edge=.003)
                    plate("iron_cast", circle(.010, 12), .008, (.545, 0, s * .036), edge=.002)
        lathe("bronze", [(.0315, -.052), (.046, -.052), (.050, -.046), (.050, -.036), (.0315, -.036)], (WHEEL_X, 0, 0), Y90, 40)
        lathe("steel", [(0, WHEEL_X - .066), (.028, WHEEL_X - .066), (.032, WHEEL_X - .062), (.032, BX - .096), (0, BX - .096)], turn=Y90, sides=24)
        lathe("steel", [(0, BX + .096), (.032, BX + .096), (.032, FRAMES[1] + .066), (.028, FRAMES[1] + .070), (0, FRAMES[1] + .070)], turn=Y90, sides=24)
        plate("iron_forged", circle(.030, 6), .016, (WHEEL_X - .058, 0, 0), Y90, edge=.002)
        collar(FRAMES[0] + .058, 0, 0, (1, 0, 0), .032, .018, .013)
        collar(FRAMES[1] - .058, 0, 0, (1, 0, 0), .032, .018, .013)
        collar(FRAMES[1] + .058, 0, 0, (1, 0, 0), .032, .018, .013)
        for x, thick, ends in ((BX - .105, .026, (0, 1)), (BX, .050, (-1, 1)), (BX + .105, .026, (0, -1))):
            discs = [(e * pin.y, e * pin.z, .038) for e in ends if e] + [(0, 0, .050)]
            if len(ends) == 2 and 0 in ends:                     # a weight opposite the pin
                e = ends[1]
                discs = [(e * pin.y, e * pin.z, .038), (0, 0, .054), (-e * pin.y * .28, -e * pin.z * .28, .054)]
            plate("iron_forged", hull(discs), thick, (x, 0, 0), YZ, edge=.005)
            for e in ends:
                if e:
                    lathe("steel", [(0, 0), (.022, 0), (.022, .003), (.018, .0045), (0, .0045)], (x + (thick / 2 if x > BX else -thick / 2), e * pin.y, e * pin.z), towards((1 if x > BX else -1, 0, 0)), 28) if x != BX else None
        for s in (-1, 1):
            a, b = sorted((BX + s * .095, BX + s * .022))
            rod("steel", (a, -s * pin.y, -s * pin.z), (b, -s * pin.y, -s * pin.z), .019, 28, 0)
            tube("bronze", (BX + s * .064 - .019, -s * pin.y, -s * pin.z), (BX + s * .064 + .019, -s * pin.y, -s * pin.z), .0258, .0188, 36, .002)


# ------------------------------------------------------------------------------------------------ air

def joint(place, way, wide=.116, both=True, radius=PIPE):
    """Two bolted flanges with leather between them; the joint lies at `place`."""
    with placed(place, towards(way)):
        for s in ((-1, 1) if both else (-1,)):
            line = [(radius - .002, .002), (wide - .002, .002), (wide, .004), (wide, .014), (wide - .003, .017), (radius + .016, .017), (radius + .010, .022), (radius + .008, .034), (radius - .002, .036)]
            lathe("bronze", [(r, s * z) for r, z in line][::s], sides=32)
        tube("leather", (0, 0, -.002), (0, 0, .002), wide - .005, radius, 40, 0)
        for i in range(6):
            a = 2 * pi * (i + .5) / 6
            p = ((radius + wide + .008) / 2 * math.cos(a), (radius + wide + .008) / 2 * math.sin(a))
            bolt((*p, -.017), DOWN, .015)
            if both:
                nut((*p, .017), UP, .015)


def air():
    rx, ry = RISER
    low = .24
    for s in (1, -1):
        y = s * BY
        lathe("bronze", [(PIPE, .335), (PIPE + .003, .350), (.092, .375), (.094, .455), (.090, .455)], (BX, y, 0), sides=32)
        lathe("bronze", [(.093, .392), (.099, .396), (.099, .404), (.093, .408)], (BX, y, 0), sides=32)
        path = bent([(BX, y, .345), (BX, y, low), (rx, y, low), (rx, ry + s * .10, low)], .125, 9)
        sweep("bronze", path, PIPE, round_=5)
        joint((BX + .235, y, low), (1, 0, 0))
        saddle((BX + .40, y, 0), low, 0)
    joint((rx, .40, low), (0, 1, 0))
    saddle((rx, .02, 0), low, pi / 2)
    # the tee
    with placed((rx, ry, low)):
        lathe("bronze", [(PIPE - .001, -.112), (.088, -.112), (.091, -.109), (.091, -.098), (.086, -.092), (.086, .092), (.091, .098), (.091, .109), (.088, .112), (PIPE - .001, .112)], turn=X90, sides=24)
        lathe("bronze", [(.086, 0), (.086, .092), (.080, .104), (PIPE - .001, .110)], sides=24)
    joint((rx, ry, low + .165), (0, 0, 1))
    # up, and over to the ring round the furnace
    top = [(rx, ry, low), (rx, ry, FLANGE.z), (rx, FLANGE.y, FLANGE.z), FLANGE - V((.004, 0, 0))]
    sweep("bronze", bent(top, .125, 9), PIPE, round_=5)
    joint(FLANGE, (1, 0, 0), wide=.120, both=False)
    with placed(FLANGE, towards((1, 0, 0))):                    # their nuts, behind the flange of the ring
        for i in range(6):
            a = 2 * pi * (i + .5) / 6
            nut((.1015 * math.cos(a), .1015 * math.sin(a), .016), UP, .0125)
    joint((rx, ry, 2.72), (0, 0, 1))
    joint((rx, ry, 1.98), (0, 0, 1))
    valve((rx, ry, 1.28))
    for z in (1.66,):                                            # held by the frame's leg
        with placed((rx, ry, z)):
            leg = V((FRAMES[1] - rx + .023, -.345 - ry, 0))
            tube("iron_forged", (0, 0, -.016), (0, 0, .016), PIPE + .006, PIPE - .001, 40, 0)
            d = leg.normalized()
            foot = V((leg.x, leg.y, 0))
            sweep("iron_forged", [d * (PIPE + .003), foot - V((-.010, 0, 0))], rect(.010, .032), edge=.002)
            box("iron_forged", (.010, .046, .070), (leg.x + .004, leg.y, 0), edge=.002)
            for t in (-1, 1):
                bolt((leg.x + .009, leg.y, t * .024), towards((1, 0, 0)), .013)
            e = V((-d.y, d.x, 0))
            for t in (-1, 1):
                box("iron_forged", (.022, .008, .032), e * t * (PIPE + .014), turned(0, 0, math.atan2(e.y, e.x)), edge=.0015)


def saddle(place, high, turn):
    """A small cast foot under a pipe that runs along x."""
    with placed(place, turned(0, 0, turn)):
        box("iron_cast", (.060, .19, .014), (0, 0, .007), edge=.004)
        cup = [(-.030, .012), (.030, .012), (.030, high * .42), (.066, high - .046)] + \
              [((PIPE - .001) * math.cos(a), high + (PIPE - .001) * math.sin(a)) for a in (-math.radians(38 + 104 * i / 14) for i in range(15))] + [(-.066, high - .046), (-.030, high * .42)]
        plate("iron_cast", cup, .030, turn=YZ, edge=.003)
        tube("iron_forged", (-.012, 0, high), (.012, 0, high), PIPE + .005, PIPE - .001, 40, 0)
        for s in (-1, 1):
            bolt((0, s * .072, .014), UP, .016)


def valve(place):
    """Butterfly valve: a short body between flanges, spindle, lever and a notched quadrant to hold it."""
    with placed(place):
        joint((0, 0, -.095), (0, 0, 1))
        joint((0, 0, .095), (0, 0, 1))
        lathe("bronze", [(PIPE, -.062), (.086, -.056), (.094, -.034), (.094, .034), (.086, .056), (PIPE, .062)], sides=32)
        lathe("bronze", [(.093, -.006), (.098, -.004), (.098, .004), (.093, .006)], sides=32)
        for s in (-1, 1):                                        # bosses of the spindle, north and south
            lathe("bronze", [(0, .080), (.024, .080), (.024, .104), (.020, .108), (.020, .116), (.017, .120), (0, .120)], turn=towards((0, s, 0)), sides=32)
        with placed((0, -.120, 0), X90):                         # drawn x, y become x, z and thickness runs to -y
            ring = [(.128 * math.cos(a), .128 * math.sin(a)) for a in (math.radians(-8 + 106 * i / 24) for i in range(25))]
            back = [(.112 * math.cos(a), .112 * math.sin(a)) for a in (math.radians(98 - 106 * i / 24) for i in range(25))]
            plate("brass", ring + back, .006, (0, 0, .006), edge=.0012)
            for a in (0, pi / 2):
                sweep("brass", [(.018 * math.cos(a), .018 * math.sin(a), .004), (.118 * math.cos(a), .118 * math.sin(a), .004)], rect(.012, .005), edge=.001)
            plate("brass", circle(.024, 32), .007, (0, 0, .0035), edge=.001)
            for i in range(7):
                a = math.radians(3 + 14 * i)
                rivet((.120 * math.cos(a), .120 * math.sin(a), .009), UP, .0035, "steel")
        with moving("air_valve", (0, -.120, 0), swing="y", amount=70):
            a = math.radians(45)
            d = V((math.cos(a), 0, math.sin(a)))
            rod("steel", (0, .02, 0), (0, -.037, 0), .010, 20)
            with placed((0, -.0225, 0), X90):
                plate("iron_forged", hull([(0, 0, .019), (.118 * d.x, .118 * d.z, .010)]), .008, edge=.002)
            plate("steel", circle(.012, 6), .008, (0, -.0325, 0), X90, edge=.001)
            lathe("iron_forged", [(0, .100), (.0095, .100), (.0085, .120), (.0065, .140), (.0065, .185), (.009, .192), (.014, .200), (.016, .211), (.014, .222), (.008, .229), (0, .231)], (0, -.0225, 0), towards(d), 24)


# ------------------------------------------------------------------------------------------------ to the mould wheel

def step_bearing(x, y, z):
    """Bronze footstep in a cast cup, for the lower end of an upright shaft."""
    lathe("iron_cast", [(0, z), (.072, z), (.074, z + .003), (.074, z + .013), (.070, z + .017), (.046, z + .020), (.036, z + .034), (.034, z + .062), (.038, z + .067), (.038, z + .077), (.034, z + .081), (.026, z + .081)], (x, y, 0), sides=32)
    lathe("bronze", [(.0165, z + .060), (.027, z + .060), (.027, z + .086), (.024, z + .090), (.0165, z + .090)], (x, y, 0), sides=32)
    for i in range(4):
        a = pi / 4 + pi * i / 2
        bolt((x + .058 * math.cos(a), y + .058 * math.sin(a), z + .0175), UP, .013)


def small_bearing(place, way):
    """Cast ring with bronze bush and oil cup; way: the shaft's direction."""
    with placed(place, towards(way)):
        lathe("iron_cast", [(.0225, -.022), (.034, -.022), (.037, -.019), (.037, .019), (.034, .022), (.0225, .022), (.0225, -.022)], sides=24)
        lathe("bronze", [(.0165, -.029), (.027, -.029), (.029, -.027), (.029, -.022), (.023, -.020), (.023, .020), (.029, .022), (.029, .027), (.027, .029), (.0165, .029), (.0165, -.029)], sides=32)


def lay_stand(y, foot):
    """Slender stand with a pointed opening for the low shaft along y."""
    with placed((UPRIGHT_X, y, 0), X90):
        h = LAY - foot - .030
        out = [(-.070, foot + .010), (-.052, foot + .030), (-.040, foot + .10 * h + .03), (-.026, LAY - .024), (.026, LAY - .024), (.040, foot + .10 * h + .03), (.052, foot + .030), (.070, foot + .010)]
        hole = [(-.024, foot + .034), *pointed(.040, foot + .034 + h * .45, 8, 1.6), (.024, foot + .034)]
        plate("iron_cast", out[::-1], .020, holes=[hole], edge=.003)
        box("iron_cast", (.172, .014, .058), (0, foot + .007, 0), edge=.004)
        for s in (-1, 1):
            bolt((s * .071, foot + .014, 0), towards((0, 1, 0)), .014)
    small_bearing((UPRIGHT_X, y, LAY), (0, 1, 0))
    grease_cup((UPRIGHT_X, y, LAY + .034), size=.6)


def train():
    x, y, m, r = UPRIGHT_X, UPRIGHT_Y, .0085, .016
    with moving("train_down", (x, 0, SHAFT), spin="z", ratio=-1.0):
        lathe("steel", [(0, SOLE + .062 - SHAFT), (r, SOLE + .062 - SHAFT), (r, -.052), (r - .002, -.050), (0, -.050)], sides=24)
        bevel("bronze", 20, 20, m, (0, 0, 0), (0, 0, -1), (-1, 0, 0), gap=True)
        bevel("steel", 16, 32, m, (0, 0, LAY - SHAFT), (0, 0, 1), (0, 1, 0))
        collar(0, 0, .985 - SHAFT + .040, (0, 0, 1), r, .016, .010)
    step_bearing(x, 0, SOLE)
    # a turned column beside it with an arm that keeps it upright
    cx, z = x + .135, .985
    lathe("iron_cast", [(0, SOLE), (.066, SOLE), (.068, SOLE + .003), (.068, SOLE + .013), (.064, SOLE + .017), (.042, SOLE + .021), (.030, SOLE + .038), (.026, SOLE + .058), (.030, SOLE + .064), (.030, SOLE + .073), (.025, SOLE + .079),
                        (.021, SOLE + .20), (.018, z - .060), (.023, z - .055), (.026, z - .047), (.023, z - .039), (.023, z + .036), (.026, z + .042), (.020, z + .058), (.007, z + .068), (.011, z + .078), (.007, z + .088), (0, z + .089)], (cx, 0, 0), sides=32)
    for i in range(4):
        a = pi / 4 + pi * i / 2
        bolt((cx + .053 * math.cos(a), .053 * math.sin(a), SOLE + .0175), UP, .012)
    small_bearing((x, 0, z), (0, 0, 1))
    lathe("iron_cast", [(.020, z - .026), (.033, z - .026), (.035, z - .023), (.035, z + .023), (.033, z + .026), (.020, z + .026)], (cx, 0, 0), sides=32)
    sweep("iron_cast", [(cx - .031, 0, z), (x + .033, 0, z)], rect(.018, .034), edge=.003)
    bolt((cx, -.034, z), towards((0, -1, 0)), .012)

    with moving("train_lay", (x, 0, LAY), spin="y", ratio=1 / 2):
        lathe("steel", [(0, .050), (r - .002, .050), (r, .052), (r, y - .052), (r - .002, y - .050), (0, y - .050)], turn=towards((0, 1, 0)), sides=24)
        bevel("bronze", 32, 16, m, (0, 0, 0), (0, 1, 0), (0, 0, 1), gap=True, hub=.032)
        bevel("steel", 16, 24, m, (0, y, 0), (0, -1, 0), (0, 0, 1))
        for q in (.215, 1.385):
            collar(0, q, 0, (0, 1, 0), r, .016, .010)
    lay_stand(.170, SOLE)
    lay_stand(.795, SOLE)
    lay_stand(1.430, 0)
    with moving("train_up", (x, y, LAY), spin="z", ratio=1 / 3):
        head = HANDOVER - LAY
        lathe("steel", [(0, .062 - LAY), (r, .062 - LAY), (r, head - .040), (0, head - .040)], sides=24)
        bevel("bronze", 24, 16, m, (0, 0, 0), (0, 0, 1), (0, -1, 0), gap=True)
        lathe("iron_cast", [(r, head - .058), (.023, head - .058), (.025, head - .054), (.025, head - .022), (.030, head - .016), (.046, head - .0145), (.048, head - .0125), (.048, head - .0015), (.046, head - .0003), (0, head - .0003)], sides=32)
        for k in range(4):
            a = -(k * pi / 2 + .4)
            nut((.037 * math.cos(a), .037 * math.sin(a), head - .0148), DOWN, .0095, "steel")
        bolt((0, -.0245, head - .040), towards((0, -1, 0)), .008, "steel", washer=False)
    step_bearing(x, y, 0)


def make():
    main_shaft()
    for x, low in BEARINGS:
        pedestal(x, low)
    up = math.sin(REST) * THROW
    bellows("north", up, REST / (2 * pi))
    bellows("south", -up, REST / (2 * pi) + .5)
    frame()
    crank()
    air()
    train()
