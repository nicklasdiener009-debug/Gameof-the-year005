"""Measures of the Carving Shop that several areas share, and the pieces that come again: columns, hangers, pulleys, belts.

The house has three bays side by side: wheels in the west, the copying engine in the middle, the saw in the east. The
drive shaft goes through at z 1.5. A broad belt lifts its force to the line shaft under the roof, and from there every bay
takes its own by a leather belt on stepped pulleys. Slabs go from east to west on a track of oak plates.

One round of the work lasts ROUND turns of the shaft: the tools go down through 16, up again through 5, and while they
wait above for 3 the slabs move on by one bay. The still picture is at turn 8 of a round.
"""
import kit
from kit import *
from hearth.drive import bent, box, collar, hull, lathe, nail, nut, oil_cup, plate, rivet, stack, tube, twist, wedge  # noqa: F401
from parts.shared import FRONT, SIDE, bracket, clipped, flat, many, mitred, scroll, timber  # noqa: F401

LINES = (-3.45, -.7835, 1.8835, 4.55)               # the columns stand on these, from west to east
WHEELS, COPY, SAW = -2.1168, .55, 3.2167            # middles of the bays
STEP = 2.6667                                       # from one bay to the next
SOUTH, MID, NORTH = -3.95, 0.0, 3.55                # rows of columns
FLOOR, HEAD, SPRING = .18, 3.72, 4.0                # floor, top of the capitals, top of the valley beams
SHAFT, LINE = 1.5, 3.56                             # heights of the drive shaft and of the line shaft
FAST = 1.5                                          # turns of the line shaft for one of the drive shaft
FACE, BED = -2.16, 1.22                             # south face of a slab, and what it stands on
LONG, HIGH, DEEP = 1.50, .90, .26                   # a slab
ROUND, REST = 24, 8
DOWN_, UP_ = 16 / 24, 21 / 24                       # shares of a round at which the tools are down, and up again

UP, DOWN = Matrix(), towards((0, 0, -1))
YZ = Matrix(((0, 0, 1, 0), (1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 0, 1)))      # drawn x, y become y, z; thickness along x


def soft(t):
    t = min(1, max(0, t))
    return t * t * (3 - 2 * t)


def lowered(u):
    """How far the tools are down at the share u of a round, 0 to 1. Even on the way down, soft at the turns."""
    if u < DOWN_:
        t, e = u / DOWN_, .05
        t = t * t / (2 * e) if t < e else (1 - e) - (1 - t) ** 2 / (2 * e) if t > 1 - e else t - e / 2
        return t / (1 - e)
    return 1 - soft((u - DOWN_) / (UP_ - DOWN_))


def moved_on(u):
    """How far the slabs have gone on to the next bay, 0 to 1."""
    return soft((u - UP_ - .012) / (1 - UP_ - .024))


def ring(surface, r, z, wide, high):
    """A half round bead round z."""
    lathe(surface, [(r - .002, z - high / 2), (r + wide * .7, z - high * .42), (r + wide, z), (r + wide * .7, z + high * .42), (r - .002, z + high / 2)], sides=20)


def leaf(surface, r, z, high, wide, out):
    """A stiff leaf that grows up and curls outwards, its foot at (r, z)."""
    rows = [(0, 0, .55), (.10, .30, .9), (.22, .58, 1), (.48, .84, .86), (.80, .98, .55), (1.0, .93, .25), (1.02, .80, .10)]
    points, faces = [], []
    for o, h, w in rows:
        x, q, hw = r + o * out, z + h * high, w * wide / 2
        points += [(x, -hw, q), (x + .10 * wide + .003, 0, q), (x, hw, q)]
    for i in range(len(rows) - 1):
        a = i * 3
        faces += [(a, a + 1, a + 4, a + 3), (a + 1, a + 2, a + 5, a + 4), (a + 3, a + 5, a + 2, a)]
    finish(raw(points, faces + [(0, 2, 1), (len(points) - 3, len(points) - 2, len(points) - 1)]), surface, edge=0)


def _capital():
    for i in range(8):
        with placed(turn=turned(0, 0, pi / 4 * i)):
            leaf("gold", .062, -.235, .165, .056, .052)
    for i in range(8):
        with placed(turn=turned(0, 0, pi / 4 * (i + .5))):
            leaf("gold", .060, -.235, .105, .046, .030)


def column(x, y, foot=FLOOR, stone=.42, twin=0, high=HEAD):
    """Slim column of four thin iron shafts round a stouter one, tied by gilded rings, under a gilded capital."""
    with placed((x, y, 0)):
        low = foot + stone
        stack("stone_cut", [(0, foot), (0, foot + .10), (.018, foot + .125), (.018, low - .075), (.034, low - .05), (.034, low - .022), (.048, low)], .36, .36, edge=.006)
        lathe("gold", [(0, low - .002), (.128, low - .002), (.132, low + .010), (.128, low + .026), (.108, low + .034), (.100, low + .052), (.108, low + .066), (.104, low + .080), (.086, low + .088), (0, low + .088)], sides=32)
        between = [low + .16 + (high - low - .52) * i / 6 for i in range(7)]
        coarse(lathe("iron_cast", [(.050, low + .08)] + [(.050, z) for z in between] + [(.050, high - .06)], sides=20))
        rings = [low + .30, (low + high) / 2 - .10, (low + high) / 2 + .10, high - .42] if not twin else [low + .30, 2.35, high - .42]
        for i in range(4):
            a = pi / 4 + pi / 2 * i
            c = V((.066 * math.cos(a), .066 * math.sin(a), 0))
            coarse(lathe("iron_cast", [(.0215, low + .08)] + [(.0215, z) for z in between] + [(.0215, high - .24)], c, sides=12))
        for z in rings:
            lathe("gold", [(.030, z - .019), (.089, z - .019), (.094, z - .012), (.091, z - .006), (.098, z), (.091, z + .006), (.094, z + .012), (.089, z + .019), (.030, z + .019)], sides=24)
        z = high
        lathe("iron_cast", [(.050, z - .245), (.062, z - .235), (.066, z - .18), (.078, z - .11), (.100, z - .062), (.100, z - .05), (0, z - .05)], sides=24)
        lathe("gold", [(.045, z - .262), (.090, z - .262), (.096, z - .250), (.090, z - .238), (.045, z - .238)], sides=24)
        with placed((0, 0, z)):
            _capital()
        stack("iron_cast", [(.030, z - .062), (.012, z - .050), (0, z - .034), (0, z - .008), (.006, z)], .27, .27, edge=.002)
        for s in (-1, 1):
            for wide, place in (((.27, .006, .010), (0, s * .1365, z - .020)), ((.006, .27, .010), (s * .1365, 0, z - .020))):
                box("gold", wide, place, edge=.002)


def pulley(surface, r, wide, x=0, spokes=5, bore=.03, crown=.004):
    """A belt pulley round x: a rim a little higher in the middle, curved spokes, a hub with a wedge."""
    with placed((x, 0, 0), Y90):
        w = wide / 2
        lathe(surface, [(r - .014, -w), (r, -w), (r + crown, 0), (r, w), (r - .014, w), (r - .016, 0), (r - .014, -w)], sides=40)
        hub = bore + .022
        lathe("iron_forged", [(bore, -w * .8), (hub, -w * .8), (hub, w * .8), (bore, w * .8), (bore, -w * .8)], sides=20)
        if r - .016 - hub > .03:
            for i in range(spokes):
                a = 2 * pi * i / spokes
                line = [((hub - .004 + (r - .012 - hub) * t) * math.cos(a + .5 * t * t), (hub - .004 + (r - .012 - hub) * t) * math.sin(a + .5 * t * t), 0) for t in (0, .25, .5, .75, 1)]
                sweep("iron_forged", line, [(-.007, -w * .35), (.007, -w * .35), (.007, w * .35), (-.007, w * .35)])
        else:
            lathe(surface, [(hub - .002, -w * .7), (r - .010, -w * .7), (r - .010, w * .7), (hub - .002, w * .7)], sides=32)
        wedge((0, bore + .004, 0), (0, 0, 1), (0, 1, 0), wide + .02, .016, .010)


def tangents(a, ra, b, rb):
    """The line of an open belt round two pulleys, drawn in a plane: closed, thirty odd points."""
    ax, ay = a
    bx, by = b
    d, way = math.hypot(bx - ax, by - ay), math.atan2(by - ay, bx - ax)
    off = math.acos((ra - rb) / d)
    line = []
    for (cx, cy), r, t0, t1 in (((ax, ay), ra, way + off, way + 2 * pi - off), ((bx, by), rb, way - off, way + off)):
        line += [(cx + r * math.cos(t0 + (t1 - t0) * i / 14), cy + r * math.sin(t0 + (t1 - t0) * i / 14)) for i in range(15)]
    return line


def belt(x, a, ra, b, rb, wide=.07, thick=.006):
    """A leather belt round two pulleys in the plane y, z at x. It looks the same everywhere, so it does not have to move;
    its laced joint lies out of sight on the smaller pulley."""
    line = tangents(a, ra + thick / 2 + .003, b, rb + thick / 2 + .003)
    long = []
    for p, q in zip(line, line[1:] + line[:1]):
        n = max(1, round(math.dist(p, q) / .25))
        long += [(x, p[0] + (q[0] - p[0]) * i / n, p[1] + (q[1] - p[1]) * i / n) for i in range(n)]
    sweep("leather", long, rect(wide, thick), closed=True)


def bearing(x, y, z, r, wide=.07, turn=None):
    """Bronze bush in an iron block round x, cap and two nuts on top."""
    with placed((x, y, z), turn):
        lathe("bronze", [(r + .0005, -wide * .62), (r + .016, -wide * .62), (r + .016, wide * .62), (r + .0005, wide * .62), (r + .0005, -wide * .62)], turn=Y90, sides=24)
        o = r + .032
        line = [(-o - .034, -.012), (-o - .034, .008), (-o, .012)] + [(-o * math.cos(t), o * math.sin(t)) for t in (.28 + (pi - .56) * i / 10 for i in range(11))] + [(o, .012), (o + .034, .008), (o + .034, -.012), (o * .8, -o * .75), (0, -o), (-o * .8, -o * .75)]
        plate("iron_forged", line[::-1], wide, turn=YZ, holes=[circle(r + .014, 24)], edge=.003)
        for s in (-1, 1):
            nut((0, s * (o + .017), .008), UP, .018)


def hanger(x, y, top, z, r, wide=.055, reach=.17, bar=.022):
    """A drop hanger: a pointed fork of forged bars that holds a bearing for a shaft along x at height z, bolted up at top."""
    drop = top - z
    with placed((x, y, z)):
        for s in (-1, 1):
            line = [(s * (r + .060), -.006), (s * (r + .085), .03)] + [(s * (r + .085 + (reach - r - .085) * math.sin(pi / 2 * t)), .03 + (drop - .045) * t) for t in (.15, .3, .45, .6, .75, .9, 1)]
            sweep("iron_forged", [(0, a, b) for a, b in line], rect(wide * .8, bar) if False else [(-bar / 2, -wide * .4), (bar / 2, -wide * .4), (bar / 2, wide * .4), (-bar / 2, wide * .4)], edge=.002)
            nut((0, s * (reach + .045), drop - .012), DOWN, .022)
        box("iron_forged", (wide * 1.15, 2 * reach + .15, .012), (0, 0, drop - .006), edge=.002)
        ring_ = min(.10, drop * .30)
        if drop > .3:
            tube("gold", (-.006, 0, drop - .02 - ring_), (.006, 0, drop - .02 - ring_), ring_ * .62, ring_ * .50, 24)
        bearing(0, 0, 0, r, wide)


def beaded(place, turn, line, r=.011, surface="gold"):
    """A thin gilded roll along a line in the plane x, z of this place."""
    points = [line[0]]
    for a, b in zip(line, line[1:]):                    # a long straight piece still needs its shade
        n = max(1, round(math.dist(a, b) / .30))
        points += [(a[0] + (b[0] - a[0]) * i / n, a[1] + (b[1] - a[1]) * i / n) for i in range(1, n + 1)]
    line = points
    with placed(place, turn):
        coarse(sweep(surface, [(x, 0, z) for x, z in line], r, round_=-1))


def veined(thing, middle=(1.39, 1.62), room=.46):
    """The scan of marble shows a floor of slabs. A block out of one piece takes its picture from inside a single one."""
    layer = thing.data.uv_layers["UVMap"].data
    us, vs = [q.uv[0] for q in layer], [q.uv[1] for q in layer]
    a, b, c, d = min(us), max(us), min(vs), max(vs)
    k = min(1, room / max(b - a, d - c, 1e-6))
    ru, rv = (room - (b - a) * k) / 2, (room - (d - c) * k) / 2
    su, sv = dice().uniform(-ru, ru), dice().uniform(-rv, rv)
    for q in layer:
        q.uv = (middle[0] + (q.uv[0] - (a + b) / 2) * k + su, middle[1] + (q.uv[1] - (c + d) / 2) * k + sv)
    return thing


def coarse(thing):
    """make.py cuts everything that is longer than a hand into pieces, so that shade can fall off along it. For what comes by
    the thousand, or is small in one way, that is wasted: drawn fifty times smaller and placed fifty times larger it stays whole."""
    thing.data.transform(Matrix.Scale(1 / 50, 4))
    thing.matrix_world = thing.matrix_world @ Matrix.Scale(50, 4)
    for m in thing.modifiers:
        m.width /= 50
    return thing


def closed(points, faces):
    """A solid from its points and faces, all of them looking outwards."""
    mesh, shape = raw(points, faces), bmesh.new()
    shape.from_mesh(mesh)
    bmesh.ops.recalc_face_normals(shape, faces=shape.faces)
    shape.to_mesh(mesh)
    shape.free()
    return mesh
