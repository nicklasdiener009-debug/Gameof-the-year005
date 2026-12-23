"""Walls, openings and helpers that every building of the abbey uses."""
from kit import *
from kit import raw
from stage import piece

BAYS = (4.0, 2.0, 1.0, .5)
FACING = {"S": 0, "E": 90, "N": 180, "W": -90}      # the turn that lets a piece's outer side (-y) look this way


def face(surface, *points, metres=None):
    """One flat polygon, seen from where its points run against the clock; its picture runs on over neighbours."""
    points = [V(p) for p in points]
    normal = sum(((points[i] - points[0]).cross(points[i + 1] - points[0]) for i in range(1, len(points) - 1)), V()).normalized()
    mesh = raw(points, [tuple(range(len(points)))])
    up = V((0, 0, 1)) if abs(normal.z) < .9 else V((0, 1, 0))
    across = up.cross(normal).normalized()
    up = normal.cross(across)
    layer = mesh.uv_layers.new(name="UVMap")
    for loop in mesh.loops:
        p = points[loop.vertex_index]
        layer.data[loop.index].uv = (p.dot(across), p.dot(up))
    return finish(mesh, surface, edge=0, uv=False)


def block(surface, low, high, leave=""):
    """A plain body of masonry whose picture is laid in metres. leave: sides left out, of "wensdu"."""
    (x0, y0, z0), (x1, y1, z1) = low, high
    sides = dict(s=((x0, y0, z0), (x1, y0, z0), (x1, y0, z1), (x0, y0, z1)), n=((x1, y1, z0), (x0, y1, z0), (x0, y1, z1), (x1, y1, z1)),
                 e=((x1, y0, z0), (x1, y1, z0), (x1, y1, z1), (x1, y0, z1)), w=((x0, y1, z0), (x0, y0, z0), (x0, y0, z1), (x0, y1, z1)),
                 u=((x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)), d=((x0, y1, z0), (x1, y1, z0), (x1, y0, z0), (x0, y0, z0)))
    for side, points in sides.items():
        if side not in leave:
            face(surface, *points)


def strip(surface, outline, x0, x1, ends=True):
    """A moulding: an outline in y, z (running against the clock as seen from +x) drawn out along x."""
    for (ya, za), (yb, zb) in zip(outline, outline[1:]):
        face(surface, (x0, ya, za), (x1, ya, za), (x1, yb, zb), (x0, yb, zb))
    if ends:
        face(surface, *[(x1, y, z) for y, z in outline])
        face(surface, *[(x0, y, z) for y, z in outline[::-1]])


def pierced(surface, x0, x1, z0, z1, hole, y, side):
    """A flat wall face at `y` with a hole: side -1 looks to -y, 1 to +y. `hole` is a line x, z from its left foot over the top
    to its right foot; the feet may stand on z0 or higher (a window)."""
    left = [(x0, z0), *([(hole[0][0], z0)] if hole[0][1] <= z0 + 1e-6 else [])]
    mid = len(hole) // 2
    ring_l = [(x0, z0), hole[0], *hole[1:mid + 1], (hole[mid][0], z1), (x0, z1)]
    ring_r = [hole[mid], *hole[mid + 1:], (x1, z0), (x1, z1), (hole[mid][0], z1)]
    if hole[0][1] > z0 + 1e-6:
        ring_l = [(x0, z0), (hole[mid][0], z0), (hole[mid][0], hole[0][1]), *ring_l[1:]]
        ring_r = [*ring_r[:-3], (hole[mid][0], hole[-1][1]), (hole[mid][0], z0), *ring_r[-3:]]
    del left
    for ring in (ring_l, ring_r):
        clean = [p for i, p in enumerate(ring) if math.dist(p, ring[i - 1]) > 1e-5]
        # ring_l runs with the clock as seen from -y, and so does ring_r
        points = [V((x, y, z)) for x, z in clean]
        thing = raw(points, [tuple(range(len(points)))])
        if thing.polygons[0].normal.y * side < 0:
            thing.flip_normals()
        layer = thing.uv_layers.new(name="UVMap")
        for loop in thing.loops:
            p = points[loop.vertex_index]
            layer.data[loop.index].uv = (p.x if side < 0 else -p.x, p.z)
        finish(thing, surface, edge=0, uv=False)


def reveal(surface, hole, y0, y1):
    """The inner sides of a hole through a wall."""
    for (xa, za), (xb, zb) in zip(hole, hole[1:]):
        face(surface, (xa, y1, za), (xa, y0, za), (xb, y0, zb), (xb, y1, zb))


def spread(long, sizes=BAYS):
    """How a length is filled: (size of the bay, number, stretch) with the least stretching, few bays first."""
    best = None
    for size in sizes:
        for n in {max(1, int(long / size)), max(1, int(long / size) + 1)}:
            off = abs(math.log(long / (n * size)))
            cost = max(0, off - .12) * 10 + off + n * size / max(long, .01) * 0 + .02 * n
            if best is None or cost < best[0]:
                best = cost, size, n, long / (n * size)
    return best[1:]


def wall_parts(wall, margin=.5, sizes=BAYS):
    """What a wall of the plan is made of, each with its middle (x, north), turn and length:
    ("plain", at, turn, size, stretch) and ("gap", at, turn, (wide, tall, sill)). A gap's piece also covers `margin` on both sides."""
    x0, y0, x1, y1 = wall["at"]
    along = abs(x1 - x0) > abs(y1 - y0)
    turn = FACING[wall["side"]] if "side" in wall else (0 if along else 90)
    start, end, middle = (x0, x1, y0) if along else (y0, y1, x0)
    point = (lambda s: (s, middle)) if along else (lambda s: (middle, s))
    at, out = start, []

    def plain(a, b):
        if b - a > .02:
            size, n, stretch = spread(b - a, sizes)
            for k in range(n):
                out.append(("plain", point(a + (b - a) * (k + .5) / n), turn, size, stretch))
    for where, wide, tall, sill in wall["gaps"]:
        plain(at, where - wide / 2 - margin)
        out.append(("gap", point(where), turn, (wide, tall, sill)))
        at = where + wide / 2 + margin
    plain(at, end)
    return out


# ------------------------------------------------------------------------------------------------ pieces of walls

@piece(tris=(300, 90, 40, 12))
def masonry(level, long=4.0, high=4.0, thick=.8, surface="ashlar", foot=0.0, top="flat"):
    """A plain bay. foot: height of a plinth on its outer side, sunk into the ground. top: "flat", or "coped" with a pale ridge."""
    w, t = long / 2, thick / 2
    cap = .16 if top == "coped" else 0
    block(surface, (-w, -t, 0), (w, t, high - cap), leave="d" + ("u" if cap else ""))
    if foot and level < 3:
        d = .10
        strip("stone_cut", [(-t - d, 0), (-t - d, foot - .12), (-t, foot)], -w, w, ends=False)
        face("stone_cut", (w, -t - d, 0), (w, -t, 0), (w, -t, foot), (w, -t - d, foot - .12))
        face("stone_cut", (-w, -t, 0), (-w, -t - d, 0), (-w, -t - d, foot - .12), (-w, -t, foot))
    if cap:
        o = .06 if level < 3 else 0
        n = max(1, round(long / 1.0)) if level == 0 else 1
        for k in range(n):
            a, b = -w + long * k / n, -w + long * (k + 1) / n
            plate("stone_cut", [(-t - o, 0), (t + o, 0), (t + o, .07), (.06, cap), (-.06, cap), (-t - o, .07)], b - a - (.006 if level == 0 else 0), ((a + b) / 2, 0, high - cap),
                  turned(0, 0, pi / 2) @ X90, edge=.008 if level == 0 else 0, rounds=1)


def arch_for(wide, tall, high):
    """Springing height and sharpness of the arch that is seen over an opening of the plan: from 1.95 m up it may leave
    the opening, so that low doors get a proper point too."""
    for sharp in (1.0, .85, .7, .6):
        if max(1.95, tall - wide) + tip(wide, 0, sharp) < high - .3:
            return max(1.95, min(tall - .2, high - .35 - tip(wide, 0, sharp))) if tall > 2.0 else tall, sharp
    return None


@piece(tris=(6000, 900, 120, 40))
def opening(level, wide=2.0, tall=2.6, sill=0.0, high=5.0, thick=.8, surface="ashlar", out=False, foot=0.0, margin=.5):
    """A door or window in masonry with `margin` of wall on both sides. out: leads outdoors, so its inner side has the
    pale surround and the amber lamp (rule 4 of DESIGN.md); otherwise its edges are plain."""
    t, w = thick / 2, wide / 2 + margin
    found = arch_for(wide, tall, high)
    steps = (7, 4, 2, 1)[level]
    if found:
        spring, sharp = found
        if sill:
            spring = max(spring, sill + .8)
        over = pointed(wide, spring, steps, sharp)
        top = tip(wide, spring, sharp)
    else:
        over, top = [(-wide / 2, tall), (0, tall), (wide / 2, tall)], tall
    hole = [(-wide / 2, sill), *over, (wide / 2, sill)]
    pierced(surface, -w, w, 0, high, hole, -t, -1)
    pierced(surface, -w, w, 0, high, hole, t, 1)
    reveal("stone_cut", hole, -t, t)
    face(surface, (w, -t, 0), (w, t, 0), (w, t, high), (w, -t, high))
    face(surface, (-w, t, 0), (-w, -t, 0), (-w, -t, high), (-w, t, high))
    face(surface, (-w, -t, high), (w, -t, high), (w, t, high), (-w, t, high))
    if sill:
        box("stone_cut", (wide + .3, thick + .16, .14), (0, 0, sill - .06), edge=.012 if level == 0 else 0, rounds=1)
    if level > 1:
        return
    band = min(margin - .08, .30)
    for side in ((-1, 1) if out else (-1,)):
        y = side * (t + .03)
        if found:
            pointed_stones("stone_cut", wide, spring, band, .10, (0, y, 0), sharp=sharp, stones=(7, 3)[level], edge=.008 if level == 0 else 0, joint=.006)
            # The keystone closes the point.
            plate("stone_cut", [(-.09, top - .02), (0, top - .10), (.09, top - .02), (.12, top + band * 1.15), (-.12, top + band * 1.15)], .13, (0, y, 0), X90, edge=.008 if level == 0 else 0, rounds=1)
        else:
            box("stone_cut", (wide + 2 * band, .10, band), (0, y, tall + band / 2), edge=.008 if level == 0 else 0)
            spring = tall
        n = max(1, round((spring - sill) / .42)) if level == 0 else 1
        for s in (-1, 1):
            for k in range(n):
                a, b = sill + (spring - sill) * k / n, sill + (spring - sill) * (k + 1) / n
                deep = band * (1.0 if k % 2 else .72) if n > 1 else band
                box("stone_cut", (deep, .10, b - a - .006), (s * (wide / 2 + deep / 2), y, (a + b) / 2), edge=.008 if level == 0 else 0, rounds=1)
    if out and top + .1 < high:
        lantern((0, t + .28, max(2.35, min(top + .12, high - .1))), level)


def lantern(at_, level, glow="amber", watts=60):
    """A small forged lantern on an arm from the wall behind it (towards -y)."""
    x, y, z = at_
    if level > 1:
        return
    beam("iron_forged", (x, y - .30, z + .24), (x, y + .02, z + .24), .025, edge=0)
    box(glow, (.10, .10, .17), (x, y, z), edge=0)
    if level == 0:
        for a, b in ((-1, -1), (-1, 1), (1, -1), (1, 1)):
            beam("iron_forged", (x + a * .07, y + b * .07, z - .11), (x + a * .07, y + b * .07, z + .11), .014, edge=0)
    box("iron_forged", (.17, .17, .02), (x, y, z - .12), edge=0)
    lathe("iron_forged", [(.13, z + .10), (.03, z + .20), (.012, z + .24)], (x, y, 0), sides=8 if level == 0 else 4)
    mark("light", (x, y + .15, z), glow=glow, watts=watts)


@piece(tris=(200, 40, 12, 2))
def paved(level, long=4.0, wide=4.0, surface="paving"):
    """A floor of flags, 3 cm over the land. Its picture runs on when pieces lie every 3.2 m, so lay it without stretching."""
    block(surface, (-long / 2, -wide / 2, 0), (long / 2, wide / 2, .03), leave="d" if level < 2 else "dnsew")


@piece(tris=(12000, 2500, 250, 60))
def stairhead(level, deep=4.0, sides="NS", up=False):
    """The small stone house over a way down into the crypt, or (up) over a way out of it: open at `sides`, its floor a
    bronze grating in the shape of a dial with the pale light of the deep below it, or the amber of the way out."""
    glow = "amber" if up else "pale_glow"
    walls = {"S": (0, -deep / 2 + .25, 0, 4.0), "N": (0, deep / 2 - .25, 180, 4.0), "E": (1.75, 0, 90, deep - 1.0), "W": (-1.75, 0, -90, deep - 1.0)}
    for side, (x, y, turn, long) in walls.items():
        with placed((x, y, 0), turned(0, 0, math.radians(turn))):
            if side not in sides:
                block("ashlar", (-long / 2, -.25, 0), (long / 2, .25, 2.8), leave="du")
                if level < 2:       # a blind arch, so that a closed side is seen as closed
                    pointed_frame("stone_cut", 1.5, 1.2, .16, .08, (0, -.28, .02), X90, sharp=.85, steps=(7, 3)[level], edge=.012 if level == 0 else 0, rounds=1)
                continue
            half, spring = 1.2, 1.95
            over = pointed(2 * half, spring, (8, 4, 2, 1)[level], .56)
            scale = (2.68 - spring) / (tip(2 * half, spring, .56) - spring)
            hole = [(-half, 0), *((a, spring + (b - spring) * scale) for a, b in over), (half, 0)]
            for y_, s in ((-.25, -1), (.25, 1)):
                pierced("ashlar", -long / 2, long / 2, 0, 2.8, hole, y_, s)
            reveal("stone_cut", hole, -.25, .25)
            for s in (-1, 1):
                face("ashlar", *[(s * long / 2, s * a, b) for a, b in ((-.25, 0), (.25, 0), (.25, 2.8), (-.25, 2.8))])
            if level < 2:
                line = outward(hole[1:-1], .2)
                plate("stone_cut", [(-half - .2, 0), *line, (half + .2, 0), *hole[::-1]], .1, (0, -.27, 0), X90, edge=.012 if level == 0 else 0, rounds=1)
    # The roof: a low stepped pyramid of stone with a bronze gear of twelve teeth as its crown.
    x, y = 2.12, deep / 2 + .12
    block("stone_cut", (-x, -y, 2.78), (x, y, 2.98))
    for a, b in (((-x + .1, -y + .1), (x - .1, -y + .1)), ((x - .1, -y + .1), (x - .1, y - .1)), ((x - .1, y - .1), (-x + .1, y - .1)), ((-x + .1, y - .1), (-x + .1, -y + .1))):
        face("ashlar", (*a, 2.98), (*b, 2.98), (0, 0, 4.3))
    if level < 2:
        gear("bronze", 12, .075, .07, (0, 0, 4.55), X90, spokes=6 if level == 0 else 0)
        rod("bronze", (0, 0, 4.1), (0, 0, 4.2), .06, sides=8, edge=0)
    # The floor: light below a grating that a body stands on.
    face(glow, *[(a * 1.45, b * (deep / 2 - .55), .02) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))])
    if level < 2:
        n = (12, 6)[level]
        for k in range(n):
            a = 2 * pi * k / n
            box("bronze", (1.42, .10, .05), (math.cos(a) * .78, math.sin(a) * .78, .05), turned(0, 0, a), edge=0)
        for r in (.28, .85, 1.42):
            tube("bronze", (0, 0, .02), (0, 0, .08), r, r - .10, sides=24 if level == 0 else 12, edge=0)
        block("iron_forged", (-1.5, -deep / 2 + .5, .0), (-1.42, deep / 2 - .5, .08), leave="d")
        block("iron_forged", (1.42, -deep / 2 + .5, .0), (1.5, deep / 2 - .5, .08), leave="d")
    mark("light", (0, 0, .9), glow=glow, watts=30)


def stairheads(place, put, up=False):
    """All ways down (or up) of a place of the plan."""
    for one in place.things:
        if one["what"] == "stairhead":
            put(stairhead, (*one["at"], 0), deep=one["deep"], sides=one["open"], up=up)
