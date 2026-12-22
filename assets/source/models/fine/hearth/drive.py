"""The drive on the west side: main shaft, two leather bellows with their crank, the air pipe, the shafts to the mould wheel.

How it runs: the main shaft turns, seen from the west with the clock (1 turn of it is the measure of every `ratio`). Its 24-tooth pinion drives the 72-tooth
wheel on the crank, so the crank makes one turn in three. Each crank pin runs in the level slot of a crosshead, which can
only slide up and down on two legs of the bellows' own frame and so lifts and sinks its bellows evenly: a true sine, no
slanting rods. Three pairs of bevel wheels take the force down, along under the machine and up to the height of the dial, a
fourth lays it level again: the cross shaft hands over a third of a turn per turn of the main shaft. The pair on the dial's
own axle (dial.py, 1 to 4) makes one step of it, a twelfth of a turn.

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
BOARD = .336                    # radius of the oak boards
FOLD, RIDGE = .246, .338        # radius of the leather under its hoops and at the edge of a fold
STILL, MOVING = .475, 1.925     # faces of the boards that hold the leather, upper one at mid stroke
WHEEL_X = -2.585
FRAMES = (-2.42, -1.88)         # the two arches that carry the crank
OUT = .42                       # from the middle of a bellows to the legs of its frame
LEG_Y, LEG_X = .036, .040       # a leg that guides: its size in y and x
GUIDES = (BY - OUT, BY + OUT)
SPRING, SHARP = 2.55, .95       # where the arches over the bellows begin to bend, and how steep they are
PIPE = .075
CHEST = (-1.66, -.47)           # the wind chest, the riser stands on it
FLANGE = V((-1.238, -.15, 3.28))       # the branch of the air ring ends here, looking west
TAKE_X = -1.34                  # here the force for the dial leaves the main shaft
DIAL = V((-.75, 1.10, 1.80))    # the upright shaft and the cross shaft meet here
HANDOVER = -.60                 # face of the half coupling on the cross shaft
LAY = .56                       # height of the low shaft
POST_X = -.645                  # forged post beside the upright shaft
SOLE = .30
END = 2.765                     # the outer stands, close behind the couplings
BEARINGS = ((-END, 0), (-1.52, 0), (1.165, SOLE), (END, 0))      # x, and what the stand stands on

# Smoke on what stands near the furnace, on the wind pipe and its joints; hands and smoke on the furnace side of the bellows.
SOOT = [((-1.0, -.15, 3.25), .75, .9), ((0, -.1, 1.95), 1.15, .6)] + \
       [((CHEST[0] + .03, CHEST[1] + .03, .5 + .3 * i), .42, .62 + .035 * i) for i in range(10)] + \
       [((CHEST[0], CHEST[1], z), .28, 1) for z in (.44, .62, .92, 1.185, 1.375, 1.72, 2.08, 3.06)] + \
       [((BX + .10, y * (BY - .36), .5 + .28 * i), .64, 1) for y in (-1, 1) for i in range(6)] + \
       [((BX - .10, y * (BY - .34), 1.92), .34, .8) for y in (-1, 1)]

YZ = Matrix(((0, 0, 1, 0), (1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 0, 1)))      # drawn x, y become y, z; thickness along x
UP, DOWN = Matrix(), towards((0, 0, -1))


# ------------------------------------------------------------------------------------------------ small things

def box(*a, **more):
    return kit.box(*a, **{"rounds": 1, **more})


def plate(*a, **more):
    return kit.plate(*a, **{"rounds": 1, **more})


def lathe(surface, profile, place=(0, 0, 0), turn=None, sides=48, edge=0, **more):
    """As in the kit; small ones need fewer sides."""
    wide = max(r for r, _ in profile)
    return kit.lathe(surface, profile, place, turn, min(sides, 16 if wide < .03 else 24 if wide < .08 else 28 if wide < .13 else 48), edge, **{"rounds": 1, **more})


def tube(*a, **more):
    return kit.tube(*a, **{"rounds": 1, **more})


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
    """Square nut on a washer, the end of its bolt riveted over."""
    here = at(place, turn) @ turned(0, 0, dice().random() * 6)
    _fixing("disc", circle(size * .95, 12), 0, .16, .06, here, size, surface)
    _fixing("four", rect(size * 1.1, size * 1.1), .14, .72, .10, here, size, surface)
    _fixing("rest", circle(size * .3, 8), .70, .98, .25, here, size, surface)


def nail(place, turn=None, size=.016, surface="iron_forged"):
    """Forged nail: a low four-sided rose head."""
    def head():
        s, h = size / 2, size * .42
        points = [(x * s, y * s, z) for z, k in ((0, 1), (h * .30, 1)) for x, y in ((-k, -k), (k, -k), (k, k), (-k, k))] + [(0, 0, h)]
        faces = [(i, (i + 1) % 4, 4 + (i + 1) % 4, 4 + i) for i in range(4)] + [(4 + i, 4 + (i + 1) % 4, 8) for i in range(4)]
        return finish(raw(points, faces), surface, edge=0, sharp=20)
    kit._repeat(("nail", size, surface), head, at(place, turn) @ turned(0, 0, dice().uniform(-.2, .2)))


def wedge(place, along, flat, long=.075, high=.018, thick=.008, surface="iron_forged"):
    """A wedge driven through a slot. along: the way it was driven, flat: the way its broad sides look."""
    x, z = V(along).normalized(), V(flat).normalized()
    turn = Matrix((x, z.cross(x), z)).transposed().to_4x4()
    h, l = high / 2, long / 2
    plate(surface, [(-l, -h), (l, -h), (l, h * .1), (-l + .006, h * 1.25), (-l, h * 1.1)], thick, place, turn, edge=.0015)


def stack(surface, profile, wide, deep, place=(0, 0, 0), turn=None, **more):
    """A squared block with mouldings. profile: [(how far its sides stand back, height), ...] from the bottom up."""
    points = [(sx * (wide / 2 - b), sy * (deep / 2 - b), z) for b, z in profile for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    n = len(profile)
    faces = [(3, 2, 1, 0), tuple(range(4 * n - 4, 4 * n))] + [(4 * k + i, 4 * k + (i + 1) % 4, 4 * k + 4 + (i + 1) % 4, 4 * k + 4 + i) for k in range(n - 1) for i in range(4)]
    return finish(raw(points, faces), surface, at(place, turn), **{"edge": .004, "rounds": 1, "sharp": 20, **more})


def stopped(surface, wide, deep, low, high, off=.022, stop=.05, place=(0, 0, 0), turn=None):
    """A post whose corners are cut off between two stops."""
    points, rings = [], ((low, .0015), (low + stop, .0015), (low + stop + off * 1.4, off), (high - stop - off * 1.4, off), (high - stop, .0015), (high, .0015))
    for z, c in rings:
        x, y = wide / 2, deep / 2
        points += [(p, q, z) for p, q in ((-x + c, -y), (x - c, -y), (x, -y + c), (x, y - c), (x - c, y), (-x + c, y), (-x, y - c), (-x, -y + c))]
    n = len(rings)
    faces = [tuple(range(7, -1, -1)), tuple(range(8 * n - 8, 8 * n))] + [(8 * k + i, 8 * k + (i + 1) % 8, 8 * k + 8 + (i + 1) % 8, 8 * k + 8 + i) for k in range(n - 1) for i in range(8)]
    return finish(raw(points, faces), surface, at(place, turn), edge=.0025, rounds=1, grain=2, sharp=20)


def foot_stone(x, y, high, wide=.15, deep=.15, low=0):
    stack("stone_cut", [(0, low), (0, low + high * .62), (.012, low + high * .74), (.012, low + high * .82), (.022, low + high)], wide, deep, (x, y, 0), edge=.005)


def band(wide, deep, high, place, thick=.006, nails=True):
    """A flat collar round a squared post, nailed."""
    plate("iron_forged", rect(wide + 2 * thick, deep + 2 * thick), high, place, holes=[rect(wide - .001, deep - .001)], edge=.0018)
    if nails:
        x, y, z = place
        for s in (-1, 1):
            for t in (-1, 1):
                nail((x + s * (wide / 2 + thick), y + t * deep * .28, z), towards((s, 0, 0)), .013)
                nail((x + t * wide * .24, y + s * (deep / 2 + thick), z), towards((0, s, 0)), .013)


def twist(surface, a, b, wide, turns=1.0, plain=.22, steps=56):
    """A square bar, plain at both ends and twisted between."""
    a, b, rings = V(a), V(b), []
    for i in range(steps + 1):
        t = i / steps
        w = 2 * pi * turns * smooth(plain * .8, 1 - plain * .8, t)
        rings += [a.lerp(b, t) + V((wide * .7071 * math.cos(w + pi / 4 + pi / 2 * k), wide * .7071 * math.sin(w + pi / 4 + pi / 2 * k), 0)) for k in range(4)]
    faces = [(3, 2, 1, 0), tuple(range(4 * steps, 4 * steps + 4))] + [(4 * i + k, 4 * i + (k + 1) % 4, 4 * i + 4 + (k + 1) % 4, 4 * i + 4 + k) for i in range(steps) for k in range(4)]
    finish(raw(rings, faces), surface, edge=.0015, rounds=1, grain=2, sharp=50)


def arch_bar(clear, foot, spring, high, thick, place, turn, sharp=1.0, flare=.016, surface="iron_forged", edge=.004):
    """A pointed arch forged from one flat bar, its feet drawn out a little."""
    line = pointed(clear, spring, 18, sharp)
    w = clear / 2
    inner = [(-w, foot)] + line + [(w, foot)]
    outer = [(-w - high - flare, foot), (-w - high - flare * .7, foot + .02), (-w - high - flare * .2, foot + .07), (-w - high, foot + .13)] + outward(line, high)
    outer += [(-x, y) for x, y in outer[3::-1]]
    plate(surface, outer + inner[::-1], thick, place, turn, edge=edge)


def forged_arch(clear, foot, spring, thick, deep, place, sharp=1.0, twisted=None, collar_=None, stout=1.42, slim=.62):
    """A pointed arch in y, z, forged from two square bars that meet under its crown: stout at the foot, true to size
    from z .60 to the spring, drawn slimmer up to the tip. thick: its size along x, deep: across the arch.
    twisted: (from, to) one turn of twist between two swellings; collar_: height of a forged collar."""
    line = pointed(clear, spring, 12, sharp)
    half = line[:13]
    rows = []                                                    # (y, z, way out, share of size, turn)
    out = V((-1, 0))
    y = -clear / 2 - deep / 2
    for z, k in ((foot, stout), (foot + .05, stout * .985), (foot + .11, stout * .93), (.34, 1.21), (.46, 1.08), (.60, 1.0)):
        rows.append((y, z, out, k, 0))

    def swell(z):
        return [(y, z + a, out, k, 0) for a, k in ((-.017, 1), (-.011, 1.30), (.011, 1.30), (.017, 1))]
    if twisted:
        low, high = twisted
        rows += swell(low) + [(y, low + .03 + (high - low - .06) * i / 16, out, .98, 2 * pi * i / 16) for i in range(17)] + swell(high)
    if collar_:
        rows += swell(collar_)
    rows.append((y, spring - .10, out, 1, 0))
    for i, p in enumerate(half):
        q = (V(half[min(i + 1, 12)]) - V(half[max(i - 1, 0)])).normalized() if i else V((0, 1))
        n = V((-q.y, q.x))
        c = V(p) + n * deep / 2
        rows.append((c.x, c.y, n, 1 + (slim - 1) * i / 12, 0))
    c = .10                                                      # corners knocked off by the hammer
    corner = [(-.5 + c, -.5), (.5 - c, -.5), (.5, -.5 + c), (.5, .5 - c), (.5 - c, .5), (-.5 + c, .5), (-.5, .5 - c), (-.5, -.5 + c)]
    with placed(place):
        for s in (-1, 1):
            points = []
            for y, z, n, k, w in rows:
                for u, v in corner:
                    u, v = u * thick * k, v * deep * k
                    u, v = u * math.cos(w) - v * math.sin(w), u * math.sin(w) + v * math.cos(w)
                    points.append((u, s * (y + n.x * v), z + n.y * v))
            m = len(rows)
            faces = [tuple(range(7, -1, -1)), tuple(range(8 * m - 8, 8 * m))] + [(8 * k + i, 8 * k + (i + 1) % 8, 8 * k + 8 + (i + 1) % 8, 8 * k + 8 + i) for k in range(m - 1) for i in range(8)]
            mesh = raw(points, faces)
            shape = bmesh.new()
            shape.from_mesh(mesh)
            bmesh.ops.recalc_face_normals(shape, faces=shape.faces)
            shape.to_mesh(mesh)
            shape.free()
            finish(mesh, "iron_forged", edge=0, grain=2)


def curved_spokes(count, inner, outer, thick, z=0, bend=.42, slim=.026, wide=(.044, .080), rivets=0, side=1, start=0, surface="iron_forged"):
    """Flat spokes, forged to a curve, their ends drawn wide. Round z."""
    for i in range(count):
        a0, left, right = start + 2 * pi * i / count, [], []
        def spot(u):
            r, a = inner + (outer - inner) * u, a0 + bend * u ** 1.7
            return V((r * math.cos(a), r * math.sin(a)))
        for q in range(19):
            u = q / 18
            half = (slim + (wide[0] - slim) * (1 - u) ** 5 + (wide[1] - slim) * smooth(.68, 1, u)) / 2
            d = (spot(min(1, u + .01)) - spot(max(0, u - .01))).normalized()
            p = spot(u)
            if u == 1:                                           # the end follows the rim
                turn = math.atan2(p.y, p.x)
                e = half / outer
                right.append((outer * math.cos(turn - e), outer * math.sin(turn - e)))
                left.append((outer * math.cos(turn + e), outer * math.sin(turn + e)))
            else:
                right.append((p.x + d.y * half, p.y - d.x * half))
                left.append((p.x - d.y * half, p.y + d.x * half))
        plate(surface, right + left[::-1], thick, (0, 0, z), edge=.003)
        if rivets:
            turn = math.atan2(spot(1).y, spot(1).x)
            for e in (-1, 1):
                r = outer - .016
                rivet((r * math.cos(turn + e * .024 / r), r * math.sin(turn + e * .024 / r), z + side * thick / 2), UP if side > 0 else DOWN, rivets)


def rivet(place, turn=None, radius=.014, surface="iron_forged"):
    r = radius
    kit._repeat(("button", r, surface), lambda: lathe(surface, [(r, 0), (r * .92, r * .36), (r * .6, r * .68), (0, r * .84)], sides=8), at(place, turn))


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


def hull(discs, steps=12):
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


def oil_cup(place, size=1.0):
    """A small open cup for tallow."""
    s = size
    lathe("bronze", [(0, 0), (.011 * s, 0), (.011 * s, .012 * s), (.015 * s, .018 * s), (.022 * s, .032 * s), (.024 * s, .046 * s), (.021 * s, .047 * s), (.018 * s, .032 * s), (0, .026 * s)], place, sides=16)


def collar(x, y, z, axis, radius, wide=.022, more=.013):
    """A forged ring on a shaft, held by a wedge between them."""
    d = V(axis)
    p = V((x, y, z))
    r = radius + more
    lathe("iron_forged", [(radius - .003, -wide / 2), (r - .003, -wide / 2), (r, -wide / 2 + .003), (r, wide / 2 - .003), (r - .003, wide / 2), (radius - .003, wide / 2)], p, towards(d), 20)
    side = V((0, -1, 0)) if abs(d.y) < .5 else V((-1, 0, 0))
    wedge(p + side * (radius + more * .45), d, side.cross(d), wide + .008, more * .8, .012)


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
    flank = ((-.64, -1.2), (-.45, 0), (-.20, 1), (.20, 1), (.45, 0), (.64, -1.2))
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
        bolt((0, -hub, back - .008), towards((0, -1, 0)), .008, "iron_forged", washer=False)
    return far


# ------------------------------------------------------------------------------------------------ main shaft

def sprocket(x):
    """The chain wheel for the lift: 24 teeth, pitch radius 0.20, rollers of 0.028."""
    teeth, r, roll = 24, .20, .0143
    step, line = 2 * pi / teeth, []
    for i in range(teeth):
        a = i * step
        for q in range(3):      # the seat of a roller
            b = pi + math.radians(62) * (q - 1)
            line.append((a, r + roll * math.cos(b), -roll * math.sin(b)))
        line += [(a + step / 2, r + .0135, -.0045), (a + step / 2, r + .0135, .0045)]
    outline = [(p * math.cos(a) - q * math.sin(a), p * math.sin(a) + q * math.cos(a)) for a, p, q in line]
    with placed((x, 0, 0), Y90):
        plate("iron_forged", outline, .0105, holes=[circle(.146, 64)], edge=.0014)
        for s in (-1, 1):
            tube("iron_forged", (0, 0, s * .0062 - .004), (0, 0, s * .0062 + .004), .172, .144, 60, .0015)
        curved_spokes(5, .055, .152, .012, bend=.55, slim=.020, wide=(.040, .050))
        lathe("iron_forged", [(.040, -.036), (.060, -.036), (.066, -.030), (.066, -.012), (.074, -.009), (.074, .009), (.066, .012), (.066, .030), (.060, .036), (.040, .036), (.040, -.036)], sides=24)
        for a in (.4, .4 + pi):
            wedge((.052 * math.cos(a), .052 * math.sin(a), 0), (0, 0, 1), (math.cos(a), math.sin(a), 0), .100, .018, .012)


def coupling(side, half=3):
    """Half a claw coupling. Three claws reach through the line x = `half`, where the machine ends, into the gaps of the neighbour's half, which is the
    same piece turned by half a gap: our east end fits the west end of the next machine. Open, so that one sees it."""
    root, reach, wide = .026, .026, pi / 3 - .10                 # floor of the gaps, how far claws go through the line, their width
    with placed((side * half, 0, 0), towards((-side, 0, 0))):
        lathe("iron_forged", [(0, root - .012), (.030, root - .012), (.0365, root - .006), (.0365, root), (.052, root), (.101, root), (.105, root + .004), (.105, root + .026), (.101, root + .030), (.074, root + .034),
                              (.068, root + .044), (.068, .108), (.074, .111), (.076, .116), (.076, .130), (.073, .134), (.040, .134)], sides=36)
        for i in range(3):
            a = pi / 2 + 2 * pi * i / 3 + (0 if side > 0 else pi / 3)
            points = []
            for z, slim, lip in ((root + .003, 0, 0), (.004 - reach, .02, 0), (-reach, .06, .004)):      # drawn slimmer to the front, its edges broken
                for r, way in ((.056 + lip, 1), (.103 - lip, -1)):
                    points += [(r * math.cos(a + way * t), r * math.sin(a + way * t), z) for t in ((slim - wide / 2) * (1 - 2 * q / 4) for q in range(5))]
            mesh = raw(points, [tuple(range(10)), tuple(range(20, 30))] + [(k * 10 + q, k * 10 + (q + 1) % 10, k * 10 + 10 + (q + 1) % 10, k * 10 + 10 + q) for k in (0, 1) for q in range(10)])
            shape = bmesh.new()
            shape.from_mesh(mesh)
            bmesh.ops.recalc_face_normals(shape, faces=shape.faces)
            shape.to_mesh(mesh)
            shape.free()
            finish(mesh, "iron_forged", edge=.0025, rounds=1)
        for s in (-1, 1):
            wedge((0, s * .050, .124), (0, 0, -1), (0, s, 0), .072, .022, .013)


def main_shaft():
    """Forged with eight sides, round and bright only where it runs."""
    with moving("main_shaft", (0, 0, SHAFT), spin="x", ratio=-1.0):
        turns = [(x - .0725, x + .0725) for x, _ in BEARINGS]
        edges = [-2.96] + [e for pair in turns for e in pair] + [2.96]
        for a, b in zip(edges[::2], edges[1::2]):
            r = .0465
            lathe("iron_forged", [(0, a), (r - .003, a), (r, a + .004), (r, b - .004), (r - .003, b), (0, b)], turn=Y90 @ turned(0, 0, pi / 8), sides=8, edge=.0025, rounds=1)
        for a, b in turns:
            lathe("steel", [(.045, a - .002), (.045, b + .002)], turn=Y90, sides=32)
        for side in (-1, 1):
            coupling(side)
        for x, _ in BEARINGS:
            for s in (-1, 1):
                if abs(x + s * .1) < 2.8:       # outside the couplings' hubs do it
                    tight = (x, s) == (-1.52, 1)         # the bevel wheel is close there
                    collar(x + s * (.089 if tight else .097), 0, 0, (1, 0, 0), .046, .026 if tight else .030, .009 if tight else .015)
        gear("iron_forged", 24, MODULE, .05, (WHEEL_X, 0, 0), Y90, spokes=0, bore=.043, hub=.078)
        with placed((WHEEL_X, 0, 0), Y90):
            for s in (-1, 1):
                tube("iron_forged", (0, 0, s * .026 - .004), (0, 0, s * .026 + .004), .180, .150, 48, .002)
                for i in range(8):
                    a = pi / 4 * i
                    rivet((.165 * math.cos(a), .165 * math.sin(a), s * .030), UP if s > 0 else DOWN, .009)
            wedge((0, .052, 0), (0, 0, 1), (0, 1, 0), .088, .020, .012)
        sprocket(.62)
        bevel("bronze", 20, 20, .0085, (TAKE_X, 0, 0), (1, 0, 0), (0, 0, -1), bore=.044, hub=.060)


def curved_brace(y, z, side, thick=.055):
    """Half a pointed arch of oak from the sill at y up to the post at z; drawn in y, z."""
    low, inner, reach = .205, .083, y - .083
    line = [(reach * math.cos(t), (z - low) * math.sin(t)) for t in (pi / 2 * i / 12 for i in range(13))]
    out = [(inner + p, low + q) for p, q in line] + [(inner - .004, z)]
    back = [(inner - .004, z - .085)] + [(inner + max(0, reach - .062) * math.cos(t), low + (z - low - .075) * math.sin(t)) for t in (pi / 2 * i / 12 for i in range(12, -1, -1))]
    outline = out + back
    plate("oak", [(side * a, b) for a, b in outline][::side], thick, turn=YZ, edge=.005)


def stand(x, foot, braced=None, sign=None):
    """Oak post on carved stone, with a carved head; the bronze shells are held by a forged strap, two pins and their wedges.
    foot: height it stands on. braced: with a sill and two curved braces. sign: with the guild's sign."""
    head, low = SHAFT - .165, foot + (.30 if x == -1.52 else .22)
    wide, deep = .104, .165
    with placed((x, 0, 0)):
        braced = abs(x) > 2 if braced is None else braced
        if braced:                                               # room for a sill with two curved braces
            stack("stone_cut", [(0, 0), (0, .058), (.014, .074), (.014, .10)], .20, .84, edge=.006)
            end = [(-.375, .172), (-.372, .150), (-.352, .138), (-.340, .118), (-.318, .100)]
            plate("oak", end + [(-p, q) for p, q in end[::-1]] + [(.375, .204), (.369, .210), (-.369, .210), (-.375, .204)], .130, turn=YZ, edge=.005)
            low = .208
            for s in (-1, 1):
                curved_brace(.315, .86, s)
                for q, z in ((.285, .178), (.050, .80)):         # pegs
                    for t in (-1, 1):
                        rod("oak_dark", (t * (.0645 if z < .3 else .0515), s * q, z), (t * (.071 if z < .3 else .058), s * q, z), .008, 8, 0)
        elif foot or x != -1.52:
            stack("stone_cut", [(0, foot), (0, foot + .075), (.010, foot + .090), (.010, foot + .105), (.020, foot + .125), (.020, low - .015), (.024, low)], .185, .30, edge=.005)
        else:                                                    # shared with the footstep of the upright shaft
            for z0, z1 in ((0, .150), (.153, low)):
                stack("stone_cut", [(0 if z0 == 0 else .010, z0), (0 if z0 == 0 else .010, z1 - .02), (.006 if z0 == 0 else .026, z1)], .345, .34, (.084, 0, 0), edge=.005)
        stopped("oak", wide, deep, low, head + .01, stop=.075 if head - low > .9 else .06)
        band(wide, deep, .034, (0, 0, low + .032))
        band(wide, deep, .034, (0, 0, head - .030))
        # the carved head
        side = [(-.215, SHAFT - .052), (-.215, SHAFT - .078), (-.200, SHAFT - .086), (-.196, SHAFT - .104), (-.182, SHAFT - .124), (-.160, SHAFT - .135), (-.156, SHAFT - .150), (-.146, head)]
        shell = [(.061 * math.cos(a), SHAFT + .061 * math.sin(a)) for a in (-.37 - (pi - .74) * i / 14 for i in range(15))]
        plate("oak", side + [(-p, q) for p, q in side[::-1]] + [(.212, SHAFT - .022), (.0575, SHAFT - .022)] + shell[1:-1] + [(-.0575, SHAFT - .022), (-.212, SHAFT - .022)], .118, turn=YZ, edge=.005, grain=1)
        for s in (-1, 1):
            for t in (-1, 1):
                rod("oak_dark", (s * .0585, t * .040, head + .045), (s * .0645, t * .040, head + .045), .009, 8, 0)
        if x == -END if sign is None else sign:                                            # the guild's sign: a small gear nailed on the post
            with placed((-wide / 2, 0, 1.12), towards((-1, 0, 0))):
                plate("brass", [(q * math.cos(a), q * math.sin(a)) for i in range(12) for f, q in ((-.3, .026), (-.17, .034), (.17, .034), (.3, .026)) for a in (2 * pi * (i + f) / 12,)], .004, (0, 0, .002), holes=[circle(.0045, 10)], edge=.001)
                tube("brass", (0, 0, .003), (0, 0, .0055), .021, .017, 24, .0006)
                nail((0, 0, .004), UP, .012)
        # shells, strap, pins
        for s in (-1, 1):
            lathe("bronze", [(.0455, 0), (.066, 0), (.068, .002), (.068, .007), (.066, .009), (.0455, .009), (.0455, 0)], (s * .060 - (.009 if s < 0 else 0), 0, SHAFT), Y90, 32)
        lathe("bronze", [(.0455, -.061), (.0605, -.061), (.0605, .061), (.0455, .061), (.0455, -.061)], (0, 0, SHAFT), Y90, 32)
        def omega(r, k):
            return [(-.170, SHAFT - .022 + k), (-r - .012, SHAFT - .022 + k), (-r - .001, SHAFT - .010 + k * .6)] + [(-r * math.cos(a), SHAFT + r * math.sin(a)) for a in (.12 + (pi - .24) * i / 16 for i in range(17))] + \
                   [(r + .001, SHAFT - .010 + k * .6), (r + .012, SHAFT - .022 + k), (.170, SHAFT - .022 + k)]
        plate("iron_forged", omega(.0705, .009) + omega(.0610, 0)[::-1], .058, turn=YZ, edge=.002)
        for s in (-1, 1):
            y = s * .128
            box("iron_forged", (.018, .018, .195), (0, y, SHAFT - .100), edge=.002)
            box("iron_forged", (.030, .030, .013), (0, y, SHAFT - .0065), edge=.004)
            plate("iron_forged", rect(.044, .040), .005, (0, y, head - .003), edge=.001)
            wedge((0, y, head - .016), (1, 0, 0), (0, 1, 0), .088, .018, .007)
        oil_cup((0, 0, SHAFT + .069), 1.0)


# ------------------------------------------------------------------------------------------------ bellows

FOLDS = 10


def leather(high, seam, seed, around=72, folds=FOLDS):
    """Thin leather over hoops, laid in sharp pleats, its lower end at z 0. Every edge of a pleat runs over a thin hoop
    and is nailed to it; between two hoops the leather falls straight to a sharp inner line. The seam lies double."""
    d = random.Random(seed)
    edge = .0065                            # an edge is as high as its hoop
    outer = [(RIDGE + d.uniform(-.016, .002) * (0 < i < folds), d.uniform(.004, .011) * (0 < i < folds), d.random() * 2 * pi) for i in range(folds + 1)]
    inner = [(FOLD + d.uniform(-.006, .016), d.uniform(-.010, .004), d.uniform(.003, .007), d.random() * 2 * pi) for _ in range(folds)]
    # its own weight presses the lower folds together and draws the upper ones out, no two alike
    level = [high * (i / folds) ** 1.16 + d.uniform(-.006, .006) * (0 < i < folds) for i in range(folds + 1)]

    def ridge(i, a):
        r, lean, p = outer[i]
        return r + .0015 * math.sin(3 * a + p), level[i] + lean * math.sin(a + p)

    def valley(i, a):
        r, z, wave, p = inner[i]
        return r + wave * math.sin(2 * a + p) + .002 * math.sin(7 * a + p), (level[i] + level[i + 1]) / 2 + z + wave * .8 * math.sin(3 * a - p)

    # lines from below: edge of a hoop, two on the slope, the inner line, two on the slope, edge of the next hoop
    shares = (0, .34, .72, 1, .72, .34, 0)
    turns = sorted([2 * pi * i / around for i in range(around)] + [(seam + q / .29) % (2 * pi) for q in (-.021, -.017, .017, .021)])
    n = len(turns)

    def spot(i, q, a):
        """Radius and height on line q of pleat i, without creases."""
        up, k = q > 3, shares[q]
        (r0, z0), (r1, z1) = ridge(i + up, a), valley(i, a)
        z0 += -edge if up else edge
        off = abs((a - seam + pi) % (2 * pi) - pi) * .29
        sag = .011 * math.sin(pi * k)                            # it hangs a little between hoop and inner line
        return r0 + (r1 - r0) * k + .0035 * (1 - smooth(.017, .021, off)), z0 + (z1 - z0) * k - sag

    lines = []
    for i in range(folds):
        dents = {}
        for up in (False, True):                                 # creases: short, sharp, never two alike
            c = d.randrange(4)
            while c < n:
                off = abs((turns[c] - seam + pi) % (2 * pi) - pi)
                if off > .16:
                    deep, reach, lean = d.uniform(.010, .024), d.choice((.4, .75, .75, 1)), d.choice((-1, 0, 0, 1))
                    for q in ((4, 5) if up else (1, 2)):
                        k = shares[q]
                        if reach > 1 - k:
                            dents[q, (c + lean * (k < .5)) % n] = deep * (1 if k > .5 else .6)
                c += d.choice((2, 2, 3, 3, 4, 6))
        for q in range(7):
            line = []
            for c, a in enumerate(turns):
                r, z = spot(i, q, a)
                deep = dents.get((q, c), 0)
                line.append(((r - deep * .6) * math.cos(a), (r - deep * .6) * math.sin(a), z + deep * (.8 if q < 3 else -.8)))
            lines.append(line)
    points = [p for line in lines for p in line]
    faces = [(k * n + i, k * n + (i + 1) % n, (k + 1) * n + (i + 1) % n, (k + 1) * n + i) for k in range(len(lines) - 1) for i in range(n)]
    mesh = raw(points, faces)
    run = [0]
    for a, b in zip(lines, lines[1:]):
        run.append(run[-1] + math.dist(a[3], b[3]))
    layer, c = mesh.uv_layers.new(name="UVMap"), 0
    du, dv = dice().random() * 3, dice().random() * 3
    for k in range(len(lines) - 1):
        for i in range(n):
            u0, u1 = turns[i] * .31, (turns[i + 1] if i + 1 < n else turns[0] + 2 * pi) * .31
            for u, v in ((u0, run[k]), (u1, run[k]), (u1, run[k + 1]), (u0, run[k + 1])):
                layer.data[c].uv = (u + du, v + dv)
                c += 1
    finish(mesh, "leather", edge=0, uv=False)
    points, faces = [], []                                       # two rows of stitches on the slopes
    for side in (-.0115, .0115):
        a = seam + side / .30
        out, across = V((math.cos(a), math.sin(a), 0)), V((-math.sin(a), math.cos(a), 0))
        for i in range(folds):
            for low, high_ in ((0, 3), (3, 6)):
                (r0, z0), (r1, z1) = spot(i, low, a), spot(i, high_, a)
                p0, p1 = out * r0 + V((0, 0, z0)), out * r1 + V((0, 0, z1))
                along, long = (p1 - p0).normalized(), (p1 - p0).length
                up = across.cross(along)
                for m in range(2):
                    here, base = p0 + along * long * (m + .5) / 2 - V((0, 0, .004)), len(points)
                    for x, r in ((-.0092, .0007), (0, .0028), (.0092, .0007)):
                        points += [here + along * x + (across * math.cos(b) + up * math.sin(b)) * r for b in (-.35, pi / 2, pi + .35)]
                    for k in range(2):                           # open below, where it lies on the leather
                        faces += [(base + k * 3 + j, base + k * 3 + j + 1, base + k * 3 + 4 + j, base + k * 3 + 3 + j) for j in range(2)]
    finish(raw(points, faces), "rope", edge=0)
    for i in range(1, folds):                                    # a square nail in every hand's breadth of a hoop
        for k in range(20):
            a = seam + 2 * pi * (k + .5) / 20 + d.uniform(-.012, .012)
            r, z = ridge(i, a)
            nail(((r - .0005) * math.cos(a), (r - .0005) * math.sin(a), z), towards((math.cos(a), math.sin(a), 0)), .0115)


def board(z, up, seam):
    """A round board of four oak planks whose inner face lies at z; up +1 for the lower one. The leather is nailed on its edge."""
    thick, r = .034, BOARD
    mid, ys = z - up * thick / 2, (-r, -.172, 0, .172, r)
    for a, b in zip(ys, ys[1:]):
        a, b = a + .0015, b - .0015
        a, b = max(a, -r + .001), min(b, r - .001)
        rim = [(math.sqrt(max(0, r * r - y * y)), y) for y in (a + (b - a) * i / 10 for i in range(11))]
        plate("oak", rim + [(-x, y) for x, y in rim[::-1]], thick, (0, 0, mid), edge=.003, grain=0)
    lathe("leather", [(r + .0005, mid - thick / 2 + .003), (r + .004, mid - thick / 2 + .002), (r + .0045, mid), (r + .004, mid + thick / 2 - .0005), (r - .012, mid + up * thick / 2 + up * .001)], sides=64)
    lathe("iron_forged", [(r + .003, mid - .009), (r + .0072, mid - .009), (r + .0078, mid - .0075), (r + .0078, mid + .0075), (r + .0072, mid + .009), (r + .003, mid + .009)], sides=64)
    for i in range(28):
        a = seam + 2 * pi * (i + .5) / 28
        nail(((r + .0074) * math.cos(a), (r + .0074) * math.sin(a), mid), towards((math.cos(a), math.sin(a), 0)), .013)


def leg_eye(y, z, high, west=.0):
    """A squared eye round a leg of the frame, 3 mm free."""
    x0, x1, h = -LEG_X / 2 - .018 - west, LEG_X / 2 + .018, LEG_Y / 2 + .018
    plate("iron_forged", [(x0, -h), (x1, -h), (x1, h), (x0, h)], high, (0, y, z), holes=[rect(LEG_X + .006, LEG_Y + .006)], edge=.003)


def bellows(name, off, phase):
    """One bellows with frame and crosshead, for the north side. off: the way it stands above mid stroke."""
    seam = pi + .55 if name == "north" else -.55 + 0            # seams look to the south-west in both
    does = dict(amount=THROW, ratio=1 / 3, phase=phase)
    with placed((BX, 0, 0), None if name == "north" else turned(0, 0, pi)):
        cage()
        with placed((0, BY, 0)):
            board(STILL, 1, seam)
        with moving(f"bellows_{name}_pleats", (0, BY, STILL), stretch="z", length=MOVING + off - STILL, **does):
            leather(MOVING + off - STILL, seam, 3 if name == "north" else 8)
        with moving(f"bellows_{name}_plate", (0, BY, MOVING + off), slide="z", **does):
            board(0, -1, seam)
            crosshead(CRANK - MOVING)


def cage():
    """Two forged arches crossed over a bellows. The legs north and south of it are its guides."""
    clear = 2 * OUT - LEG_Y
    with placed((0, BY, 0)):
        for turn in (None, turned(0, 0, pi / 2)):
            with placed(turn=turn):
                forged_arch(clear, .155, SPRING, LEG_X, LEG_Y, (0, 0, 0), SHARP, twisted=(.96, 1.34))
        for s in (-1, 1):
            foot_stone(s * OUT, 0, .150)
            if s > 0:
                foot_stone(0, OUT, .150)
            for x, y in ((s * (OUT + .004), 0), (0, s * (OUT + .004))):
                box("iron_forged", (.082, .074, .014) if x else (.074, .082, .014), (x, y, .157), edge=.003)
            for low, high in ((MOVING - THROW - .012, MOVING + THROW + .066), (CRANK - THROW - .064, CRANK + THROW + .064)):
                box("steel", (LEG_X + .0010, LEG_Y + .0010, high - low), (0, s * OUT, (low + high) / 2), edge=.003)      # bright where the eyes run
        top = tip(clear, SPRING, SHARP)
        # the crown: a forged boss over the crossing, a flower below, a spike above
        stack("iron_forged", [(.010, top - .020), (0, top - .010), (0, top + .050), (.012, top + .062), (.020, top + .064)], .086, .086, edge=.003)
        lathe("iron_forged", [(0, top - .075), (.006, top - .072), (.011, top - .060), (.008, top - .048), (.016, top - .040), (.030, top - .026), (.032, top - .016), (0, top - .016)], sides=16)
        lathe("iron_forged", [(0, top + .062), (.024, top + .062), (.026, top + .068), (.014, top + .080), (.012, top + .090), (.021, top + .102), (.022, top + .112), (.014, top + .134), (.006, top + .175), (.002, top + .235), (0, top + .238)], sides=16)
        # collars where the arches begin
        for x, y in ((OUT, 0), (-OUT, 0), (0, OUT), (0, -OUT)):
            a, b = (LEG_Y, LEG_X) if x else (LEG_X, LEG_Y)
            band(a, b, .026, (x, y, SPRING + .012), .007, nails=False)
        # the bearer of the lower board: a ring with four arms, wedged behind the legs
        z = STILL - .034 - .014
        tube("iron_forged", (0, 0, z - .014), (0, 0, z + .013), .140, .104, 40, .003)
        for i in range(4):
            with placed((0, 0, z), turned(0, 0, pi / 2 * i)):
                far, k = (OUT + .055), .013
                plate("iron_forged", [(.130, -.024), (.20, -.015), (.340, -.015), (.385, -.026), (.400, -.026), (.400, -.010), (far, -.010), (far, .010), (.400, .010), (.400, .026), (.385, .026), (.340, .015), (.20, .015), (.130, .024)], 2 * k, edge=.003)
                wedge((OUT + LEG_Y * .555 + .010, 0, .002), (0, 0, -1), (0, 1, 0), .072, .017, .008)
                nail((.30, 0, -k), DOWN, .014)


def crosshead(z):
    """What sits on the moving board: straps, two air flaps, the pull rod and the slotted beam on the legs. z: height of the slot."""
    top = .034
    # the long strap with an eye on each leg
    half = [(0, -.044), (.060, -.036), (.090, -.020), (.250, -.017), (.330, -.026), (OUT - LEG_Y / 2 - .014, -.030)]
    side = half + [(p, -q) for p, q in half[::-1]]
    plate("iron_forged", [(p, q) for p, q in side] + [(-p, q) for p, q in (half + [(p, -q) for p, q in half[::-1]])[::-1] if p], .012, (0, 0, top + .006), turned(0, 0, pi / 2), edge=.003)
    for s in (-1, 1):
        leg_eye(s * OUT, top + .004, .056)
        for y in (.125, .200, .290):
            nail((0, s * y, top + .012), UP, .017)
        plate("oak", [(-.022, -.205), (.022, -.205), (.022, .205), (-.022, .205)], .020, (s * .245, 0, top + .010), edge=.004)      # battens
        for y in (-.17, -.085, .0, .085, .17):
            nail((s * .245, y, top + .020), UP, .013)
        with placed((s * .150, 0, top)):                         # air comes in under leather flaps
            lathe("bronze", [(0, -.002), (.058, -.002), (.058, .003), (.055, .005), (0, .005)], sides=32)
            plate("leather", hull([(0, 0, .047), (0, .066, .024)]), .006, (0, 0, .0085), edge=.002)
            strap = [(-.007, -.030), (0, -.040), (.007, -.030), (.006, .030), (.016, .060), (.010, .086), (-.010, .086), (-.016, .060), (-.006, .030)]
            plate("iron_forged", strap, .004, (0, 0, .0135), edge=.001)
            for y in (-.020, .012):
                nail((0, y, .0155), UP, .009)
            nail((0, .068, .0155), UP, .013)
    stack("iron_forged", [(0, top + .010), (0, top + .024), (.012, top + .034), (.016, top + .060), (.018, top + .060)], .072, .072, edge=.003)
    twist("iron_forged", (0, 0, top + .05), (0, 0, z - .03), .026, 1.5)
    # three blocks on the back of the beam
    for y in (-OUT, OUT):
        with placed((0, y, z)):
            leg_eye(0, 0, .096, .014)
            for t in (-1, 1):
                plate("bronze", rect(LEG_X + .026, LEG_Y + .026), .006, (0, 0, t * .050), holes=[rect(LEG_X + .003, LEG_Y + .003)], edge=.0015)
                nail((-.076, t * .020, 0), towards((-1, 0, 0)), .019)
    box("iron_forged", (.072, .058, .070), (-.016, 0, z), edge=.004)
    box("iron_forged", (.022, .022, .075), (0, 0, z + .062), edge=.002)
    wedge((0, 0, z + .046), (0, 1, 0), (1, 0, 0), .082, .020, .008)
    for t in (-1, 1):
        nail((-.076, t * .018, z), towards((-1, 0, 0)), .017)

    # the beam, drawn with y from the shaft's middle line: a flat bar, wide round the slot, drawn slim, broad again at each eye
    def depth(y):
        eyes = sum(math.exp(-((y - g) / .040) ** 2) for g in (GUIDES[0], BY, GUIDES[1]))
        return .062 if y < .10 else .062 - .042 * smooth(.10, .30, y) + min(1, eyes) * .018 * smooth(.2, .32, y)
    end = GUIDES[1] + .070
    ys = [-.150 + .37 * i / 12 for i in range(13)] + [.22 + (end - .22) * i / 44 for i in range(1, 45)]
    low = [(y, -depth(y)) for y in ys]
    nose = [(-.150 - .062 * math.sin(a), -.062 * math.cos(a)) for a in (pi - pi * i / 12 for i in range(1, 12))]
    outline = low + [(end + .016, 0)] + [(y, -h) for y, h in low[::-1]] + nose
    with placed((-.064, -BY, z), YZ):
        plate("iron_forged", outline, .024, holes=[long_hole(.166, .068)], edge=.0035)
        plate("bronze", long_hole(.174, .084), .032, holes=[long_hole(.157, .053)], edge=.002)
        for s in (-1, 1):
            for y in (-.10, 0, .10):
                rivet((y, s * .0505, -.012), DOWN, .0065)


# ------------------------------------------------------------------------------------------------ crank and its frame

def crank_arch(x):
    """Pointed forged frame over the shaft; the crank's bearing sits on its tip."""
    forged_arch(.60, .140, 1.714, .034, .046, (x, 0, 0), collar_=1.15, stout=1.4, slim=.74)
    for s in (-1, 1):
        box("iron_forged", (.074, .092, .014), (x, s * .328, .137), edge=.003)
        with placed((x, s * .323, 1.70)):
            band(.034, .046, .030, (0, 0, 0), .007, nails=False)
    with placed((x, 0, CRANK)):
        half = .034
        lower = [(-.100, -.002), (-.100, -.020), (-.074, -.030), (-.050, -.052), (-.060, -.115), (-.030, -.090), (.030, -.090), (.060, -.115), (.050, -.052), (.074, -.030), (.100, -.020), (.100, -.002), (.036, -.002)] + \
                [(.036 * math.cos(a), .036 * math.sin(a)) for a in (-pi * i / 14 for i in range(1, 14))] + [(-.036, -.002)]
        plate("iron_forged", lower, half * 2, turn=YZ, edge=.004)
        def omega(r, k):
            return [(-.100, k), (-r - .012, k), (-r - .001, .010 + k)] + [(-r * math.cos(a), r * math.sin(a)) for a in (.36 + (pi - .72) * i / 14 for i in range(15))] + [(r + .001, .010 + k), (r + .012, k), (.100, k)]
        plate("iron_forged", omega(.046, .008) + omega(.038, 0)[::-1], .046, turn=YZ, edge=.002)
        lathe("bronze", [(.0325, -.046), (.044, -.046), (.046, -.044), (.046, -.036), (.0378, -.036), (.0378, .036), (.046, .036), (.046, .044), (.044, .046), (.0325, .046), (.0325, -.046)], turn=Y90, sides=32)
        for s in (-1, 1):
            box("iron_forged", (.015, .015, .078), (0, s * .082, -.012), edge=.002)
            box("iron_forged", (.024, .024, .010), (0, s * .082, .013), edge=.003)
            wedge((0, s * .082, -.036), (1, 0, 0), (0, 1, 0), .092, .014, .006)
        oil_cup((0, 0, .045), .8)


def frame():
    for x in FRAMES:
        crank_arch(x)
    for s in (-1, 1):
        y = s * GUIDES[0]
        for i in range(2):                                       # a kerb of two stones under both arches and the leg between
            stack("stone_cut", [(0, 0), (0, .092), (.012, .110), (.012, .130)], .362, .160, (-2.53 + .1815 + .365 * i, y, 0), edge=.005)
        box("stone_cut", (.082, .090, .020), (BX, y, .140), edge=.004)
        for z in (.62, 1.68):                                    # flat ties through both arches, a collar on the leg between
            plate("iron_forged", [(-.330, -.008), (-.318, -.012), (.318, -.012), (.330, -.008), (.330, .008), (.318, .012), (-.318, .012), (-.330, .008)], .008, (BX, y - s * .024, z), X90, edge=.0015)
            band(LEG_X, LEG_Y + .016, .040, (BX, y - s * .008, z), .007, nails=False)
            for x, d in ((FRAMES[0], -1), (FRAMES[1], 1)):
                band(.034, .070, .034, (x, y - s * .014, z), .006, nails=False)
                wedge((x + d * .031, y - s * .024, z), (0, 0, -1), (1, 0, 0), .070, .016, .008)


def crank():
    pin = V((0, math.cos(REST) * THROW, math.sin(REST) * THROW))
    with moving("crank", (0, 0, CRANK), spin="x", ratio=1 / 3):
        ring = 72 * MODULE / 2
        with placed((WHEEL_X, 0, 0), Y90):                       # a forged ring with teeth, curved flat spokes riveted on, a hub of two discs
            root, half = ring - 1.25 * MODULE, .023
            flank = ((-.62, root), (-.50, ring - .3 * MODULE), (-.36, ring + .45 * MODULE), (-.22, ring + MODULE), (.22, ring + MODULE), (.36, ring + .45 * MODULE), (.50, ring - .3 * MODULE), (.62, root))
            teeth = [(q * math.cos(a), q * math.sin(a)) for i in range(72) for f, q in flank for a in (2 * pi * i / 72 + pi / 72 + pi / 72 * f,)]
            plate("iron_forged", teeth, 2 * half, holes=[circle(root - .024, 72)], edge=.002)
            tube("iron_forged", (0, 0, -.008), (0, 0, .008), root - .020, root - .070, 72, .002)
            curved_spokes(8, .050, root - .026, .014, z=-.015, bend=.62, slim=.034, wide=(.042, .105), rivets=.010, side=-1)
            for s in (-1, 1):
                z = -.015 + s * .012
                tube("iron_forged", (0, 0, z - .005), (0, 0, z + .005), .112, .030, 48, .002)
                for i in range(8):
                    a = pi / 4 * i + .05
                    rivet((.088 * math.cos(a), .088 * math.sin(a), z + s * .005), UP if s > 0 else DOWN, .010)
            lathe("iron_forged", [(.030, -.052), (.050, -.052), (.056, -.046), (.060, -.030), (.060, .010), (.054, .034), (.050, .040), (.030, .040), (.030, -.052)], sides=32)
            for a in (.3, .3 + pi):
                wedge((.040 * math.cos(a), .040 * math.sin(a), -.010), (0, 0, 1), (math.cos(a), math.sin(a), 0), .116, .018, .010)
        for a, b in ((WHEEL_X - .070, BX - .096), (BX + .096, FRAMES[1] + .094)):
            lathe("iron_forged", [(0, a), (.026, a), (.0315, a + .006), (.0315, b - .001), (0, b)], turn=Y90, sides=24)
        for x in FRAMES:
            lathe("steel", [(.0322, -.056), (.0322, .056)], (x, 0, 0), Y90, 24)
        collar(FRAMES[0] + .070, 0, 0, (1, 0, 0), .032, .018, .012)
        collar(FRAMES[1] - .070, 0, 0, (1, 0, 0), .032, .018, .012)
        collar(FRAMES[1] + .070, 0, 0, (1, 0, 0), .032, .018, .012)
        for x, thick, ends in ((BX - .105, .026, (0, 1)), (BX, .050, (-1, 1)), (BX + .105, .026, (0, -1))):
            discs = [(e * pin.y, e * pin.z, .038) for e in ends if e] + [(0, 0, .050)]
            if len(ends) == 2 and 0 in ends:                     # a weight opposite the pin
                e = ends[1]
                discs = [(e * pin.y, e * pin.z, .038), (0, 0, .054), (-e * pin.y * .28, -e * pin.z * .28, .054)]
            plate("iron_forged", hull(discs), thick, (x, 0, 0), YZ, edge=.005)
            for e in ends:
                if e and x != BX:
                    d = 1 if x > BX else -1
                    rivet((x + d * thick / 2, e * pin.y, e * pin.z), towards((d, 0, 0)), .022)
        for s in (-1, 1):
            a, b = sorted((BX + s * .095, BX + s * .022))
            rod("steel", (a, -s * pin.y, -s * pin.z), (b, -s * pin.y, -s * pin.z), .019, 28, 0)
            tube("bronze", (BX + s * .064 - .019, -s * pin.y, -s * pin.z), (BX + s * .064 + .019, -s * pin.y, -s * pin.z), .0258, .0188, 36, .002)


# ------------------------------------------------------------------------------------------------ air

def joint(place, way, wide=.116, both=True, radius=PIPE, count=4):
    """Two bolted flanges with leather between them; the joint lies at `place`."""
    with placed(place, towards(way)):
        for s in ((-1, 1) if both else (-1,)):
            line = [(radius - .002, .002), (wide - .002, .002), (wide, .004), (wide, .014), (wide - .003, .017), (radius + .016, .017), (radius + .010, .022), (radius + .008, .034), (radius - .002, .036)]
            lathe("iron_forged", [(r, s * z) for r, z in line][::s], sides=32)
        tube("leather", (0, 0, -.002), (0, 0, .002), wide - .005, radius, 40, 0)
        for i in range(count):
            a = 2 * pi * (i + .5) / count
            p = ((radius + wide + .008) / 2 * math.cos(a), (radius + wide + .008) / 2 * math.sin(a))
            bolt((*p, -.017), DOWN, .015)
            if both:
                nut((*p, .017), UP, .015)


def sleeve(place, way, radius=PIPE):
    """Where one length of pipe is pushed into the next: a forged band over the joint."""
    lathe("iron_forged", [(radius - .001, -.022), (radius + .007, -.022), (radius + .009, -.019), (radius + .009, .019), (radius + .007, .022), (radius - .001, .022)], place, towards(way), 32)


def chest():
    """The wind chest: oak staves in two hoops, on a stone. Both bellows blow into it, the riser stands on its lid."""
    x, y = CHEST
    r, n, low, high = .128, 10, .068, .405
    with placed((x, y, 0)):
        plate("stone_cut", circle(.150, 8, start=pi / 8), .068, (0, 0, .034), edge=.008)
        for i in range(n):
            with placed(turn=turned(0, 0, 2 * pi * i / n)):
                w = 2 * r * math.tan(pi / n)
                k = (r - .024) / r
                plate("oak", [(r, -w / 2 + .001), (r + .004, 0), (r, w / 2 - .001), (r - .024, w / 2 * k - .001), (r - .024, -w / 2 * k + .001)], high - low, (0, 0, (low + high) / 2), edge=.002, grain=2)
        plate("oak", circle(r - .022, 20), .020, (0, 0, high - .020), edge=.002, grain=0)
        for z in (.100, .372):
            plate("iron_forged", circle((r + .010) / math.cos(pi / 20), 20), .024, (0, 0, z), holes=[circle((r + .002) / math.cos(pi / 20), 20)], edge=.002)
        lathe("iron_forged", [(PIPE - .002, high - .012), (.103, high - .012), (.103, high - .004), (.092, high), (.084, high + .012), (.082, high + .040), (PIPE - .002, high + .042)], sides=32)
        for i in range(6):
            a = 2 * pi * (i + .5) / 6
            nail((.096 * math.cos(a), .096 * math.sin(a), high - .003), UP, .012)


def air():
    x, y = CHEST
    low, foot = .24, .012
    for way in ([(BX, BY, .400), (BX, BY, low), (-1.715, .40, low), (-1.715, -.18, low), (x - .02, y + .09, low)],
                [(BX, -BY, .400), (BX, -BY, low), (x - .09, y - .05, low)]):
        sweep("iron_forged", bent(way, .115, 6), PIPE, round_=4)
        s = way[0]
        lathe("iron_forged", [(PIPE - .001, .345), (PIPE + .006, .347), (PIPE + .010, .372), (.103, .398), (.103, .4405), (.098, .4405)], (s[0], s[1], 0), sides=32)
        a, b = V(way[-2]), V(way[-1])
        d = (b - a).normalized()
        end = V((x, y, low)) - d * .134                          # a nailed rosette where it enters the chest
        lathe("iron_forged", [(PIPE - .001, -.026), (PIPE + .006, -.026), (PIPE + .010, -.010), (.098, -.003), (.098, .012), (PIPE - .001, .012)], end, towards(d), 32)
        for a, b in zip(way[1:], way[2:]):
            a, b = V(a), V(b)
            if (b - a).length > .45:
                sleeve(a.lerp(b, .5), b - a)
    pipe_rest(-1.715, .22, low)
    chest()
    sweep("bronze", bent([(x, y, .40), (x, y, FLANGE.z), (x, FLANGE.y, FLANGE.z), FLANGE - V((.004, 0, 0))], .125, 9), PIPE, round_=5)
    joint(FLANGE, (1, 0, 0), wide=.120, both=False, count=6)
    with placed(FLANGE, towards((1, 0, 0))):                    # their nuts, behind the flange of the ring
        for i in range(6):
            a = 2 * pi * (i + .5) / 6
            nut((.1015 * math.cos(a), .1015 * math.sin(a), .016), UP, .0125)
    for z in (.92, 2.08, 3.06):                                  # beads where the lengths of copper sheet are lapped
        lathe("iron_forged", [(PIPE - .001, -.014), (PIPE + .005, -.013), (PIPE + .009, -.006), (PIPE + .009, .006), (PIPE + .005, .013), (PIPE - .001, .014)], (x, y, z), sides=32)
    valve((x, y, 1.28))
    for z in (.62, 1.72):                                        # held by the leg of the crank's frame
        with placed((x, y, z)):
            leg = V((FRAMES[1] - x + .017, -.323 - y, 0))
            tube("iron_forged", (0, 0, -.015), (0, 0, .015), PIPE + .006, PIPE - .001, 40, .0015)
            d = leg.normalized()
            sweep("iron_forged", [d * (PIPE + .003), leg + V((.012, 0, 0))], rect(.010, .030), edge=.002)
            box("iron_forged", (.010, .044, .086), (leg.x + .005, leg.y, 0), edge=.002)
            for t in (-1, 1):
                nail((leg.x + .010, leg.y, t * .030), towards((1, 0, 0)), .016)
            e = V((-d.y, d.x, 0))
            for t in (-1, 1):
                box("iron_forged", (.024, .008, .030), e * t * (PIPE + .016), turned(0, 0, math.atan2(e.y, e.x)), edge=.0015)
                nut(e * t * (PIPE + .018) - d * .004, towards(-d), .010)


def pipe_rest(x, y, high):
    """A small oak chock under the long pipe, with a forged strap over it."""
    r = PIPE + .001
    cup = [(-.105, 0), (.105, 0), (.105, .040), (.092, .052), (.088, high - .055)] + [(r * math.cos(a), high + r * math.sin(a)) for a in (-math.radians(48 + 84 * i / 12) for i in range(13))] + [(-.088, high - .055), (-.092, .052), (-.105, .040)]
    plate("oak", cup, .070, (x, y, 0), X90, edge=.004)
    tube("iron_forged", (x, y - .014, high), (x, y + .014, high), PIPE + .006, PIPE - .001, 40, .0015)
    for s in (-1, 1):
        box("iron_forged", (.006, .028, .100), (x + s * .083, y, high - .058), turned(0, -s * .07, 0), edge=.0015)
        nail((x + s * .0905, y, high - .085), towards((s, 0, 0)), .013)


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
            rod("iron_forged", (0, .02, 0), (0, -.037, 0), .010, 20)
            with placed((0, -.0225, 0), X90):
                plate("iron_forged", hull([(0, 0, .019), (.118 * d.x, .118 * d.z, .010)]), .008, edge=.002)
            plate("iron_forged", rect(.020, .020), .008, (0, -.0325, 0), X90, edge=.0015)
            lathe("iron_forged", [(0, .100), (.0095, .100), (.0085, .120), (.0065, .140), (.0065, .185), (.009, .192), (.014, .200), (.016, .211), (.014, .222), (.008, .229), (0, .231)], (0, -.0225, 0), towards(d), 24)


# ------------------------------------------------------------------------------------------------ to the dial

def small_bearing(place, way, bore=.0165, size=1.0, h=.017):
    """Forged eye with a bronze bush; way: the shaft's direction."""
    with placed(place, towards(way)):
        r = .036 * size
        lathe("iron_forged", [(bore + .005, -h), (r - .003, -h), (r, -h + .003), (r, h - .003), (r - .003, h), (bore + .005, h), (bore + .005, -h)], sides=24)
        lathe("bronze", [(bore, -h - .007), (bore + .009, -h - .007), (bore + .010, -h - .001), (bore + .0055, -h), (bore + .0055, h), (bore + .010, h + .001), (bore + .009, h + .007), (bore, h + .007), (bore, -h - .007)], sides=24)


def footstep(place):
    """A forged cup with a bronze pad for the lower end of an upright shaft; its rim is at `place`."""
    with placed(place):
        lathe("iron_forged", [(0, -.062), (.028, -.062), (.034, -.056), (.032, -.040), (.030, -.004), (.027, 0), (.021, 0)], sides=24)
        lathe("bronze", [(.0165, -.020), (.0215, -.020), (.0215, .003), (.024, .005), (.023, .009), (.0165, .009)], sides=24)


def arched_rest(place, way, foot):
    """A small pointed arch of flat iron on a stone, with an eye on its tip for the low shaft."""
    x, y, z = place
    turn = turned(0, 0, math.atan2(way[1], way[0]) - pi / 2)      # its plane stands across the shaft
    with placed((x, y, 0), turn):
        stack("stone_cut", [(0, foot), (0, foot + .040), (.012, foot + .055)], .190, .090, edge=.005)
        clear = .112
        spring = z - .036 - .012 - .75 * clear * .866 - .02
        arch_bar(clear, foot + .055, spring, .014, .026, (0, 0, 0), X90, .9, flare=.018, edge=.002)
        for s in (-1, 1):
            nail((s * .066, -.013, foot + .085), X90, .011)
    small_bearing(place, way)


def train():
    m, r = .0085, .016
    fine = .0065
    start, end = V((TAKE_X, 0, LAY)), V((DIAL.x, DIAL.y, LAY))
    way, long = (end - start).normalized(), (end - start).length
    # down beside the bearing
    top = .30
    with moving("train_down", (TAKE_X, 0, SHAFT), spin="z", ratio=-1.0):
        lathe("iron_forged", [(0, top + .042 - SHAFT), (r, top + .042 - SHAFT), (r, -.052), (r - .002, -.050), (0, -.050)], sides=16)
        bevel("bronze", 20, 20, m, (0, 0, 0), (0, 0, -1), (1, 0, 0), gap=True)
        bevel("iron_forged", 16, 32, m, (0, 0, LAY - SHAFT), (0, 0, 1), way)        # above the lying shaft: so the lift goes up and the dial with the clock
        collar(0, 0, 1.06 - SHAFT + .040, (0, 0, 1), r, .016, .010)
    footstep((TAKE_X, 0, top + .062))
    plate("iron_forged", rect(.092, .092), .008, (TAKE_X, 0, top + .004), edge=.002)
    for s in (-1, 1):
        for t in (-1, 1):
            nail((TAKE_X + s * .036, t * .036, top + .008), UP, .012)
    small_bearing((TAKE_X, 0, 1.06), (0, 0, 1))
    post = BEARINGS[1][0] + .052
    sweep("iron_forged", [(TAKE_X - .033, 0, 1.06), (post + .006, 0, 1.06)], rect(.030, .024), edge=.003)
    plate("iron_forged", [(-.024, -.075), (0, -.095), (.024, -.075), (.018, 0), (.024, .075), (0, .095), (-.024, .075), (-.018, 0)], .008, (post + .004, 0, 1.06), YZ, edge=.002)
    for s in (-1, 1):
        nail((post + .008, 0, 1.06 + s * .062), towards((1, 0, 0)), .017)

    # along, straight from one to the other, close over the sole
    with moving("train_lay", start, turned(0, 0, math.atan2(way.y, way.x) - pi / 2), spin="y", ratio=1 / 2):
        lathe("iron_forged", [(0, .050), (r - .002, .050), (r, .052), (r, long - .052), (r - .002, long - .050), (0, long - .050)], turn=towards((0, 1, 0)), sides=16)
        bevel("bronze", 32, 16, m, (0, 0, 0), (0, 1, 0), (0, 0, 1), gap=True, hub=.032)
        bevel("iron_forged", 16, 24, fine, (0, long, 0), (0, -1, 0), (0, 0, 1))
        for q in (.258, 1.082):
            collar(0, q, 0, (0, 1, 0), r, .016, .010)
    arched_rest(start + way * .300, way, SOLE)
    arched_rest(start + way * 1.040, way, 0)

    # up again beside a forged post
    x, y = DIAL.x, DIAL.y
    with moving("train_up", (x, y, LAY), spin="z", ratio=1 / 3):
        head = DIAL.z - LAY
        lathe("iron_forged", [(0, -.078), (r, -.078), (r, head - .038), (r - .002, head - .036), (0, head - .036)], sides=16)
        bevel("bronze", 24, 16, fine, (0, 0, 0), (0, 0, 1), -way, gap=True)
        bevel("iron_forged", 16, 16, fine, (0, 0, head), (0, 0, -1), (1, 0, 0))
        collar(0, 0, 1.12 - LAY + .040, (0, 0, 1), r, .016, .010)
    foot_stone(POST_X, y, .16, .100, .15)
    bar = V((POST_X, y, 0))
    plate("iron_forged", [(-.050, .160), (-.046, .172), (-.026, .186), (-.022, .26), (-.022, 1.70), (-.030, 1.765), (.030, 1.765), (.022, 1.70), (.022, .26), (.026, .186), (.046, .172), (.050, .160)], .018, bar, YZ, edge=.003)
    footstep((x, y, LAY - .058))
    small_bearing((x, y, 1.12), (0, 0, 1))
    small_bearing((x, y, 1.62), (0, 0, 1))
    for z, near in ((LAY - .090, .028), (1.12, .033), (1.62, .033)):      # arms with a tenon through the post
        sweep("iron_forged", [(x + near, y, z), (POST_X + .034, y, z)], rect(.020, .028), edge=.003)
        band(.018, .044, .046, (POST_X, y, z), .006, nails=False)
        wedge((POST_X + .025, y, z), (0, 0, -1), (0, 1, 0), .068, .014, .007)
    # the cross shaft, from the wheel through the head of the post to the coupling
    with moving("train_cross", DIAL, spin="x", ratio=1 / 3):
        far, thick = HANDOVER - x, .018
        lathe("iron_forged", [(0, .036), (thick - .002, .036), (thick, .038), (thick, far - .010), (0, far - .010)], turn=Y90, sides=20)
        bevel("bronze", 16, 16, fine, (0, 0, 0), (1, 0, 0), (0, 0, -1), gap=True, bore=thick)
        lathe("iron_forged", [(thick - .002, far - .017), (.043, far - .017), (.046, far - .014), (.046, far - .003), (.043, far - .0005), (0, far - .0005)], turn=Y90, sides=32)
        for k in range(4):
            a = pi / 2 * k + pi / 4
            nail((far - .017, .0365 * math.cos(a), .0365 * math.sin(a)), towards((-1, 0, 0)), .010)
    small_bearing((POST_X, y, DIAL.z), (1, 0, 0), .0185, 1.05, .015)
    for s in (-1, 1):                                            # the post opens into two cheeks round the eye
        sweep("iron_forged", [(POST_X, y + s * .022, 1.755), (POST_X, y + s * .036, 1.775), (POST_X, y + s * .038, 1.800)], rect(.018, .012), edge=.002)


def make():
    main_shaft()
    for x, low in BEARINGS:
        stand(x, low)
    up = math.sin(REST) * THROW
    bellows("north", up, REST / (2 * pi))
    bellows("south", -up, REST / (2 * pi) + .5)
    frame()
    crank()
    air()
    train()
