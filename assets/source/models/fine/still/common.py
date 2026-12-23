"""Places, sizes and small shapes that the areas of the still share.

BELL and TOWER are the two middles. Heights: fire ring 0 to 3.05, bell 3.05 to 9.2, head to 10.9, worm 13.0 down to 5.0,
dial of flasks at 3.5, tip of the tower 17. The bell is held in three places at the height of its shoulder: by the two
raking hoists and by the mast of the stirrer.

Every wheel is a node of its own. `turning` opens one: its axis is given in the model's own directions, and what is drawn
inside is drawn in the model's own directions too, as it stands at rest.
"""
import bisect
from contextlib import contextmanager

import kit
import make
from hearth import drive
from parts.shared import *
from hearth.drive import bevel, bolt, nut, rivet, wedge

make.GRID = .32                         # a model of 15 m: shade is kept for every third of a metre, not for every hand

BELL = V((-1.4, -3.1, 0))
FEET = (V((-4.0, -6.05, 0)), V((4.0, -6.3, 0)))         # the feet of the two hoists
LEANS = (V((0, 1, 0)), (BELL - FEET[1]).normalized())   # they lean this way: north beside the bell, and towards it
AXLES = (V((-LEANS[0].y, LEANS[0].x, 0)), V((-LEANS[1].y, LEANS[1].x, 0)) * -1)      # and their axles lie this way, outwards
STUB = .72                              # from a hoist's foot to its upright shaft
STUBS = tuple(f + a * STUB for f, a in zip(FEET, AXLES))
TOWER = V((STUBS[1].x, 4.0, 0))         # one wheel on the main shaft drives tower and east hoist
SHAFT = 1.5
UP, DOWN = Matrix(), towards((0, 0, -1))
rad = math.radians


def polar(r, a, z=0.0):
    return V((r * math.cos(a), r * math.sin(a), z))


def smooth(a, b, x):
    t = min(1, max(0, (x - a) / (b - a)))
    return t * t * (3 - 2 * t)


def light(shape, most=1):
    """Fewer faces on round edges and on small turned parts: the model is large."""
    def made(*a, **more):
        more.setdefault("rounds", most)
        return shape(*a, **more)
    return made


box, plate, beam = light(kit.box), light(kit.plate), light(kit.beam)


def lathe(surface, profile, place=(0, 0, 0), turn=None, sides=48, edge=0, **more):
    wide = max(r for r, _ in profile)
    return kit.lathe(surface, profile, place, turn, min(sides, 10 if wide < .02 else 14 if wide < .05 else 20 if wide < .10 else 28 if wide < .25 else 96), edge, **{"rounds": 1, **more})


def rod(surface, a, b, radius, sides=24, edge=0, **more):
    long, turn = kit._along(a, b)
    return lathe(surface, [(0, 0), (radius, 0), (radius, long), (0, long)], a, turn, sides, edge, **more)


def gear(*a, **more):
    """As at the hearth, its teeth without round edges."""
    whole = kit.plate
    kit.plate = lambda *b, **c: whole(*b, **{**c, "edge": 0})
    try:
        return drive.gear(*a, **more)
    finally:
        kit.plate = whole


@contextmanager
def world():
    """Inside a moving node: draw in the model's own directions."""
    before, kit._state["place"] = kit._state["place"], Matrix()
    try:
        yield
    finally:
        kit._state["place"] = before


@contextmanager
def turning(name, point, axis, ratio):
    with moving(name, point, towards(axis), spin="z", ratio=ratio):
        with world():
            yield


def meets(axis1, out1, axis2, out2, ratio):
    """How the second of two bevel wheels turns, if the first turns `ratio` round axis1. out: from the point where the
    axles cross to the wheel. Gives only the way, times the size of ratio."""
    a1, o1, a2, o2 = (V(q).normalized() for q in (axis1, out1, axis2, out2))
    touch = o1 + o2
    return ratio * math.copysign(1, a1.cross(touch).dot(a2.cross(touch)))


# ------------------------------------------------------------------------------------------------ lines and skins

def spline(points):
    """A smooth function through (x, y) that never overshoots."""
    xs, ys = [p[0] for p in points], [p[1] for p in points]
    n = len(xs)
    d = [(ys[i + 1] - ys[i]) / (xs[i + 1] - xs[i]) for i in range(n - 1)]
    m = [d[0]] + [0 if d[i - 1] * d[i] <= 0 else 2 * d[i - 1] * d[i] / (d[i - 1] + d[i]) for i in range(1, n - 1)] + [d[-1]]

    def f(x):
        i = min(n - 2, max(0, bisect.bisect_right(xs, x) - 1))
        h = xs[i + 1] - xs[i]
        t = (x - xs[i]) / h
        return (2 * t ** 3 - 3 * t * t + 1) * ys[i] + (t ** 3 - 2 * t * t + t) * h * m[i] + (3 * t * t - 2 * t ** 3) * ys[i + 1] + (t ** 3 - t * t) * h * m[i + 1]
    return f


def loft(surface, rings, closed=False, caps=True, edge=0, place=None, **more):
    """Skin over rings of points; the scan runs along it."""
    k, n = len(rings[0]), len(rings)
    points = [p for r in rings for p in r]
    m = n if closed else n - 1
    faces = [(i * k + q, i * k + (q + 1) % k, (i + 1) % n * k + (q + 1) % k, (i + 1) % n * k + q) for i in range(m) for q in range(k)]
    caps = caps and not closed
    if caps:
        faces += [tuple(range(k - 1, -1, -1)), tuple(range((n - 1) * k, n * k))]
    mesh = raw(points, faces)
    layer = mesh.uv_layers.new(name="UVMap")
    wide = max(range(n), key=lambda i: math.dist(rings[i][0], rings[i][k // 2]))
    round_, run, du, dv, c = [0], [0], dice().random() * 5, dice().random() * 5, 0
    for q in range(k):
        round_.append(round_[-1] + math.dist(rings[wide][q], rings[wide][(q + 1) % k]))
    for i in range(m):
        run.append(run[-1] + (sum((V(p) for p in rings[(i + 1) % n]), V()) - sum((V(p) for p in rings[i]), V())).length / k)
    for i in range(m):
        for q in range(k):
            for a, b in ((i, q), (i, q + 1), (i + 1, q + 1), (i + 1, q)):
                layer.data[c].uv = (round_[b] + du, run[a] + dv)
                c += 1
    if caps:
        for ring in (rings[0][::-1], rings[-1]):
            for p in ring:
                layer.data[c].uv = (p[0] + p[1] * .3 + du, p[2] + p[1] + dv)
                c += 1
    shape = bmesh.new()
    shape.from_mesh(mesh)
    bmesh.ops.recalc_face_normals(shape, faces=shape.faces)
    shape.to_mesh(mesh)
    shape.free()
    return finish(mesh, surface, place, edge, uv=False, rounds=1, **more)


def bowed(points, steps=8):
    """A smooth line through these points."""
    out = []
    for i in range(len(points) - 1):
        a, b, c, d = (V(points[max(0, min(len(points) - 1, i + k))]) for k in (-1, 0, 1, 2))
        for s in range(steps):
            t = s / steps
            out.append((b * 2 + (c - a) * t + (a * 2 - b * 5 + c * 4 - d) * t * t + (b * 3 - a - c * 3 + d) * t ** 3) / 2)
    return out + [V(points[-1])]


def ring_on(place, way, radius, wide, more=.012, surface="bronze", studs=0, size=.012, sides=40):
    """A collar round a pipe or bar: a flat band between two beads."""
    w, r = wide / 2, radius
    with placed(place, towards(way)):
        lathe(surface, [(r - .003, -w), (r + more, -w), (r + more * 1.35, -w * .85), (r + more * 1.2, -w * .62), (r + more * .7, -w * .5), (r + more * .7, w * .5), (r + more * 1.2, w * .62), (r + more * 1.35, w * .85), (r + more, w), (r - .003, w)], sides=sides)
        for i in range(studs):
            a = 2 * pi * (i + .5) / studs
            rivet(polar(r + more * .7, a), towards(polar(1, a)), size, "iron_forged")


def flange(place, way, radius, out=.045, thick=.026, bolts=8, surface="iron_forged", size=.022, sides=36):
    """Two iron rings drawn together by bolts, leather between them."""
    with placed(place, towards(way)):
        for s in (-1, 1):
            a, b = s * .004, s * (.004 + thick)
            line = [(radius - .002, a), (radius + out, a), (radius + out, b * .8 + a * .2), (radius + out - .005, b), (radius + .016, b), (radius + .010, b + s * .012), (radius - .002, b + s * .014)]
            lathe(surface, line if s > 0 else line[::-1], sides=sides)
            for i in range(bolts):
                a = 2 * pi * (i + .5) / bolts
                bolt(polar(radius + out * .58, a, b), UP if s > 0 else DOWN, size, washer=False)
        lathe("leather", [(radius, -.005), (radius + out - .004, -.005), (radius + out - .004, .005), (radius, .005)], sides=sides)


def bush(place, way, bore, wide=.05, out=.022, surface="bronze"):
    """Bronze bush with a lip at both ends."""
    w = wide / 2
    with placed(place, towards(way)):
        lathe(surface, [(bore, -w), (bore + out + .006, -w), (bore + out + .006, -w + .010), (bore + out, -w + .010), (bore + out, w - .010), (bore + out + .006, w - .010), (bore + out + .006, w), (bore, w), (bore, -w)], sides=24)


def eight(surface, a, b, radius, across=None):
    """A forged shaft: eight sides, round and bright at both ends for its bearings."""
    long, turn = kit._along(a, b)
    end = min(.10, long * .2)
    with placed(a, turn):
        kit.lathe(surface, [(0, end), (radius, end), (radius, long - end), (0, long - end)], turn=turned(0, 0, pi / 8), sides=8, edge=.002, rounds=1)
        for z0, z1 in ((0, end + .001), (long - end - .001, long)):
            lathe("steel", [(0, z0), (radius * .93, z0), (radius * .93, z1), (0, z1)], sides=18)


def curl(start, out, up, size, wide, thick, turns=1.15, surface="iron_forged", lead=()):
    """A flat bar that rolls up into a scroll at its end."""
    path = [V(p) for p in lead] + scroll(start, out, up, size, turns, 14, .40)
    return drawn(surface, path, rect(wide, thick), lambda t: 1 - .45 * t)


# ------------------------------------------------------------------------------------------------ the bell's line and the train of wheels

GLASS = (3.40, 9.00)                    # where the glass begins and ends
HOOP = 7.30                             # the hoop by which hoists and mast hold the bell
BREW = 5.05                             # how high the brew stands
bell_r = spline([(3.40, 2.08), (3.9, 2.32), (4.5, 2.47), (5.1, 2.50), (5.7, 2.45), (6.3, 2.31), (6.9, 2.08), (7.5, 1.76), (8.0, 1.44), (8.5, 1.14), (8.85, .98), (9.2, .92)])
LEVEL = 8.55                            # height of the level shaft that turns the stirrer
SIDES = (STUBS[0].x, STUBS[1].x)        # x of the two side shafts
FOOT_Z = .75                            # height of the hoists' lower axles
X, Y, Z = V((1, 0, 0)), V((0, 1, 0)), V((0, 0, 1))
MAIN = -1.0
MAST = meets(X, X, Z, Z, MAIN) / 2      # main shaft 24 : 48 upright mast
LEVELS = meets(Z, -Z, Y, -Y, MAST)      # mast 24 : 24 level shaft
STIR = meets(Y, Y, Z, -Z, LEVELS) / 3   # level shaft 12 : 36 stirrer
SOUTH = meets(X, X, Y, -Y, MAIN) / 2    # main 24 : 48 side shafts to the hoists
NORTH = meets(X, X, Y, Y, MAIN) / 2     # and the one to the tower
DRIVER = meets(Y, -Y, Z, Z, NORTH)      # side shaft 24 : 24 upright shaft of the dial's driver
STUBBED = meets(Y, Y, Z, -Z, SOUTH)     # side shaft 24 : 24 upright shaft at the hoist's foot
_loads = [[w for w in (Z, -Z) if meets(Z, w, a, -a, STUBBED) * a.cross(-t).dot(Z) > 0][0] for a, t in zip(AXLES, LEANS)]
STUB_OUT = tuple(_loads)                # on which side of the axle its lower wheel sits, so that both hoists lift on their outer side
FOOTS = tuple(meets(Z, w, a, -a, STUBBED) / 2 for a, w in zip(AXLES, STUB_OUT))     # upright shaft 24 : 48 lower axle of the hoist


def on_bell(a, z, out=0.0):
    """A point on the glass, `out` metres in front of it, seen from the bell's middle."""
    d = (bell_r(z + .01) - bell_r(z - .01)) / .02
    k = 1 / math.sqrt(1 + d * d)
    return polar(bell_r(z) + out * k, a, z - out * d * k)


def bell_way(a, z):
    """The way that looks straight out of the glass."""
    return (on_bell(a, z, 1) - on_bell(a, z)).normalized()
