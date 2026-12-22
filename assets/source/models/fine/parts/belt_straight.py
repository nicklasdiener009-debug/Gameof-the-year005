"""One metre of belt along y, from y 0 to 1, x middle 0; the goods lie at z 1.0. 0.8 m wide over all.

Slats riveted on two leather straps run between oak cheeks with a forged guard rail. Pieces join in the middle of a gap
between two slats, so rows of any length stay in step. Nothing here stands on the floor: see belt_trestle.py.

Moving: belt_top runs +y, belt_back runs -y. Both look the same after `pitch` metres, so the program moves them by
way * (run modulo pitch), never further and never to the other side. Ends of a row: belt_end.py.
"""
from parts.shared import *

PITCH = .10
R = PITCH * 8 / (2 * pi)                 # drum radius at the outer face of the strap: 8 slats go once round
THICK, HALF = .024, .305                 # slat: thickness, half its length
TOP = 1.0
AXLE = TOP - THICK - R                   # height of the drum's axle
IN, OUT = .334, .376                     # faces of the cheeks
TALL = .100                              # half the height of a cheek
STRAP, STRAP_WIDE = .200, .070           # middle and width of a strap
RAIL = 1.082                             # middle of the guard rail


def one_slat(surface, seen=True):
    """Slat as forged: thick in the middle, drawn down to all sides. Its underside lies at z 0. On the returning run
    it is simpler and open where it faces the strap."""
    if not seen:
        w, h, x = .0432, THICK, HALF
        points = [(q * x, r * k, z) for q in (-1, 1) for r, k, z in ((-1, w, 0), (-1, w - .006, h), (1, w - .006, h), (1, w, 0))]
        return finish(raw(points, [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (0, 3, 2, 1), (4, 5, 6, 7)]), surface, None, 0, grain=0)
    if surface == "oak":
        c, d = .007, .005
    else:
        c, d = .012, .009
    def ring(x, less):
        w, h = .0432 - less, THICK - less * .8
        return [(x, -w, 0), (x, w, 0), (x, w, h - d), (x, w - c, h), (x, c - w, h), (x, -w, h - d)]
    rows = [ring(-HALF, .006), ring(-HALF + .009, 0), ring(HALF - .009, 0), ring(HALF, .006)]
    points = [p for r in rows for p in r]
    faces = [(5, 4, 3, 2, 1, 0), (18, 19, 20, 21, 22, 23)]
    faces += [(i * 6 + q, i * 6 + (q + 1) % 6, i * 6 + 6 + (q + 1) % 6, i * 6 + 6 + q) for i in range(3) for q in range(6)]
    mesh = raw(points, faces)
    shape = bmesh.new()
    shape.from_mesh(mesh)
    bmesh.ops.recalc_face_normals(shape, faces=shape.faces)
    shape.to_mesh(mesh)
    shape.free()
    return finish(mesh, surface, None, 0, grain=0)


def slats(places, surface="iron_forged", seen=True):
    """Slats with their rivets. A place is a turn whose z looks away from the strap."""
    places = list(places)
    many(lambda: one_slat(surface, seen), places)
    dome = [(.0085, 0), (.0062, .0030), (0, .0040)] if seen else [(.0085, 0), (0, .0040)]
    many(lambda: lathe("bronze" if surface == "oak" else "iron_forged", dome, sides=6 if seen else 4),
         [p @ at((s * STRAP, y, THICK - .0002)) for p in places for s in (-1, 1) for y in (-.018, .018)])
    if surface == "oak":                 # iron shoes keep the ends from splitting
        o = [(-.0444, .0005), (.0444, .0005), (.0444, .0195), (.0370, .0254), (-.0370, .0254), (-.0444, .0195)]
        many(lambda: plate("iron_forged", o, .018, edge=0), [p @ at((s * (HALF - .022), 0, 0), SIDE) for p in places for s in (-1, 1)])


def over(y):
    """Place of a slat on the upper run."""
    return at((0, y, TOP - THICK))


def under(y):
    """Place of a slat on the returning run, its back down."""
    return at((0, y, AXLE - R), turned(pi))


def straps(a, b, low):
    """The two straps from y a to y b, their lower face at `low`."""
    for s in (-1, 1):
        sweep("leather", [(s * STRAP, a, low + .0035), (s * STRAP, b, low + .0035)], rect(STRAP_WIDE, .007))


def fish(y, way, sides=(-1, 1)):
    """Half of the iron that ties two cheeks together; the other half comes with the next piece."""
    shape = [(0, -.030), (.058, -.024), (.072, -.030), (.096, 0), (.072, .030), (.058, .024), (0, .030)]
    for s in sides:
        plate("iron_forged", [(way * p, q) for p, q in shape][::way], .006, (s * (OUT + .003), y, AXLE - .010), SIDE, edge=.0015, rounds=1)
        for p in (.026, .070):
            nail((s * (OUT + .006), y + way * p, AXLE - .010), (s, 0, 0), .013)


def guard_post(y, sides=(-1, 1)):
    """Forged post: a leaf nailed on the cheek, a slim flat above it, a collar that holds the rail."""
    low = AXLE - .062
    line = [(0, 0), (.012, .016), (.019, .034), (.017, .056), (.0105, .074), (.0105, .092), (.0085, .110), (.0085, RAIL + .010 - low), (.0125, RAIL + .021 - low)]
    shape = line + [(-x, z) for x, z in line[:0:-1]]
    for s in sides:
        plate("iron_forged", shape, .008, (s * (OUT + .004), y, low), SIDE, edge=.002, rounds=1)
        for z in (.036, .083):
            nail((s * (OUT + .008), y, low + z), (s, 0, 0), .013)
        box("iron_forged", (.023, .017, .034), (s * (OUT - .0005), y, RAIL), edge=.003, rounds=1)


def guard(a, b):
    for s in (-1, 1):
        timber("iron_forged", (s * (OUT - .0045), a, RAIL), (s * (OUT - .0045), b, RAIL), .009, .024, 0, edge=.002)


def upper_roller(y):
    """Oak roller under the straps, its iron pins in the cheeks."""
    z, r = TOP - THICK - .007 - .036, .036
    lathe("oak_dark", [(0, -.312), (.022, -.312), (r, -.300), (r, .300), (.022, .312), (0, .312)], (0, y, z), Y90, sides=10)
    for s in (-1, 1):
        rod("iron_forged", (s * .311, y, z), (s * (IN + .002), y, z), .009, 8, edge=0)


def lower_roller(y):
    """Thin roller that carries the returning slats, in two hangers on the cheeks."""
    z = AXLE - R - THICK - .012 - .0045      # the rivets pass over it
    rod("iron_forged", (-IN + .004, y, z), (IN - .004, y, z), .012, 8, edge=0)
    up = AXLE - .045 - z
    side_ = [(.020 * math.cos(t), .020 * math.sin(t)) for t in (-pi / 2 + pi * .72 * i / 4 for i in range(5))] + [(.010, .036), (.010, up - .022), (.017, up - .006), (0, up + .016)]
    shape = side_ + [(-x, q) for x, q in side_[-2:0:-1]]
    for s in (-1, 1):
        plate("iron_forged", shape, .006, (s * (IN - .003), y, z), SIDE, edge=.0015, rounds=1)
        nail((s * (IN - .006), y, z + up - .010), (-s, 0, 0), .011)


def make(name="belt", surface="iron_forged"):
    centres = [PITCH * (i + .5) for i in range(10)]
    with moving(f"{name}_top", slide="y", way=1, pitch=PITCH):
        slats([over(y) for y in centres], surface)
        straps(0, 1, TOP - THICK - .007)
    with moving(f"{name}_back", slide="y", way=-1, pitch=PITCH):
        slats([under(y) for y in centres], surface, seen=False)
        straps(0, 1, AXLE - R)
    for s in (-1, 1):
        timber("oak", (s * (IN + OUT) / 2, 0, AXLE), (s * (IN + OUT) / 2, 1, AXLE), OUT - IN, 2 * TALL, .010, .13, times=1.5)
    guard(0, 1)
    guard_post(.5)
    fish(0, 1)
    fish(1, -1)
    for y in (.25, .75):
        upper_roller(y)
    lower_roller(.5)
