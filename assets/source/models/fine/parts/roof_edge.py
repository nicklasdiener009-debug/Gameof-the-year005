"""Edge of a roof, 4 m wide along x. z 0 is the top of the wall, y 0 the middle of the wall; the roof rises at 45
degrees from the wall to the ridge at y 2 and hangs over to -y by 0.5 m. Its mirror image closes the roof.

Rafters stand 0.667 apart, so the spacing goes on in the next part. The pipe ends 3.85 m lower, one storey.
"""
from parts.shared import *

STEP = 4 / 6
C = .020                                 # underside of the rafters: z = y + C
DEEP = .170                              # their height, measured upright
TAIL = -.50
Q = math.sqrt(.5)
SLOPE = turned(pi / 4)                   # its y runs up the roof, its z out of it
PIPE = 1.75                              # x of the pipe
G, GZ, GR = -.585, -.372, .066           # gutter: middle and radius
WALL = -.160                             # y of the pipe at the wall


def on(x, s, n):
    """A place on the roof: x, metres up the slope from y 0, metres out of the upper side of the rafters."""
    return (x, (s - n) * Q, (s + n) * Q + C + DEEP)


def rafter(x):
    """Rafter with a seat on the wall and a shaped end."""
    def low(y):
        return y + C
    t = TAIL
    end = [(t, low(t) + DEEP - .004), (t, low(t) + .098), (t + .012, low(t) + .090), (t + .012, low(t) + .080)]
    for i in range(9):                   # hollow, then round, as a carpenter ends a rafter
        a = pi / 2 * i / 8
        end.append((t + .012 + .055 * math.sin(a), low(t) + .080 - .055 * (1 - math.cos(a)) * .55))
    a0 = end[-1]
    for i in range(1, 9):
        a = pi / 2 * i / 8
        end.append((a0[0] + .012 + .060 * (1 - math.cos(a)), a0[1] - .010 - .042 * math.sin(a)))
    last = end[-1]
    line = end + [(last[0] + .05, low(last[0] + .05)), (-.081, low(-.081)), (-.081, .001), (-C + .001, .001), (1.980, low(1.980)), (1.980, low(1.980) + DEEP), (t + .004, low(t) + DEEP)]
    plate("oak", flat(line), .080, (x, 0, 0), SIDE, edge=.004, grain=1)
    for s in (-1, 1):                    # iron cleats hold it on the wall
        plate("iron_forged", [(-.055, .001), (.055, .001), (.055, .040), (.040, .060), (.004, .085), (-.055, .040)], .005, (x + s * .0425, 0, 0), SIDE, edge=.001)
        box("iron_forged", (.050, .110, .005), (x + s * .065, 0, .0035), edge=.001)
        bolt((x + s * .070, 0, .006), size=.014)
        for y, z in ((-.030, .030), (.028, .040)):
            bolt((x + s * .045, y, z), towards((s, 0, 0)), size=.013, washer=False)
    for s in (-1, 1):
        peg((x + s * .040, 1.93, 1.93 + C + .085), (s, 0, 0), .010)


def slates():
    long, wide, thick, show = .30, 4 / 18, .009, .125
    tilt = math.asin((thick + .0008) / show)
    lay = SLOPE @ turned(-tilt)
    first = -.80                         # tail of the lowest row
    base = .026                          # upper side of the battens
    rise = long * math.sin(tilt)
    rows = 0
    holes, ends = [], (2.0 - .012) / Q
    r = 0
    while first + r * show + .10 < ends:
        tail = first + r * show
        size = min(long, ends - tail)
        for i in range(19 if r % 2 else 18):
            a, b = -2 + (i - .5 * (r % 2)) * wide, -2 + (i + 1 - .5 * (r % 2)) * wide
            a, b = max(a, -2), min(b, 2)
            w = b - a - .003
            c = .022 if w > .15 else .010
            shape = [(-w / 2 + c, 0), (w / 2 - c, 0), (w / 2, c), (w / 2, size), (-w / 2, size), (-w / 2, c)]
            lift = dice().uniform(0, .0006)
            place = on((a + b) / 2, tail + dice().uniform(-.0015, .0015), base + rise + thick / 2 + lift)
            plate("slate", shape, thick - .0004, place, lay @ turned(0, 0, dice().uniform(-.003, .003)), edge=.0012, rounds=1, grain=1)
            if size == long:
                holes.append(((a + b) / 2, tail + long - .015))
        r += 1
    # The short row under the lowest one.
    for i in range(18):
        a, b = -2 + (i - .5) * wide, -2 + (i + .5) * wide
        a, b = max(a, -2), min(b, 2)
        plate("slate", [(-(b - a) / 2 + .0015, 0), ((b - a) / 2 - .0015, 0), ((b - a) / 2 - .0015, .175), (-(b - a) / 2 + .0015, .175)], thick - .0004,
              on((a + b) / 2, first, base + rise - thick / 2 - .0008), lay, edge=.0012, rounds=1, grain=1)
    a, b = 2 - wide / 2, 2
    plate("slate", rect(b - a - .003, .175), thick - .0004, on((a + b) / 2, first + .0875 * math.cos(tilt), base + rise - thick / 2 - .0008 - .0875 * math.sin(tilt)), lay, edge=.0012, rounds=1, grain=1)
    # Pegs: they hang over the battens.
    many(lambda: lathe("oak_dark", [(0, -.030), (.0035, -.029), (.0048, .006), (0, .007)], sides=5), [at(on(x, s, base + .004), SLOPE) for x, s in holes])
    # Battens under every head.
    r = 0
    while first + r * show + long < ends + .02:
        s = first + r * show + long - .032
        box("oak", (4.0, .034, .0255), on(0, s, .0128), SLOPE, edge=.002, rounds=1, grain=0)
        r += 1
    for s, h in ((first + .100, base + rise - thick * 1.5 - .002 - .100 * math.sin(tilt)), ):
        box("oak", (4.0, .050, h), on(0, s, h / 2), SLOPE, edge=.002, rounds=1, grain=0)


def gutter():
    """Half-round copper gutter with a rolled front edge, on iron straps under every rafter's end."""
    r, t = GR, .0025
    def bowl(q):
        return [(q * math.cos(a), q * math.sin(a)) for a in (pi + pi * i / 24 for i in range(25))]
    outer, inner = bowl(r), bowl(r - t)
    ring = [(-r, .0)] + outer + [(r, .020), (r - t, .020)] + inner[::-1]
    plate("copper", flat(ring), 4.0 - .004, (0, G, GZ), SIDE, edge=0, grain=2)
    rod("copper", (-1.998, G - r - .003, GZ + .002), (1.998, G - r - .003, GZ + .002), .0065, 14)
    for s in (-1, 1):                    # ends, folded over
        plate("copper", flat(bowl(r + .004) + [(r + .004, .004), (-r - .004, .004)]), .004, (s * 1.996, G, GZ), SIDE, edge=.001)
    for x in (-2 / 3, 2 / 3):            # soldered laps with rivets
        band = [(q * math.cos(a), q * math.sin(a)) for q, turns in ((r + .0018, range(25)), (r - .0005, range(24, -1, -1))) for a in (pi + pi * i / 24 for i in turns)]
        plate("copper", band, .040, (x, G, GZ), SIDE, edge=0)
        for i in range(1, 8):
            a = pi + pi * i / 8
            for s in (-.011, .011):
                rivet((x + s, G + (r + .0018) * math.cos(a), GZ + (r + .0018) * math.sin(a)), towards((0, math.cos(a), math.sin(a))), .0042, "copper")
    for i in range(6):
        x = -2 + STEP * (i + .5)
        q = r + .0055
        path = [(TAIL - .0035, TAIL + C + DEEP - .012), (TAIL - .0035, GZ + .012)]
        path = [(x, y, z) for y, z in path] + [(x, G + q * math.cos(a), GZ + q * math.sin(a)) for a in (-pi * k / 20 for k in range(0, 21))]
        lead = path[2][1]
        path[1] = (x, TAIL - .0035, GZ + .040)
        path[2] = (x, lead, GZ + .006)
        end = path[-1]
        path += [(x, end[1] - .004, GZ + .008), (x, G - r - .004, GZ + .0125), (x, G - r + .008, GZ + .0115)]
        sweep("iron_forged", path, [(-.0022, -.014), (.0022, -.014), (.0022, .014), (-.0022, .014)], edge=.0008)
        for z in (TAIL + C + DEEP - .028, TAIL + C + DEEP - .058):
            bolt((x, TAIL - .0057, z), towards((0, -1, 0)), size=.011)


def pipe():
    r = .040
    x, low = PIPE, GZ - GR
    lathe("copper", [(r - .004, -.175), (r + .0035, -.175), (r + .0055, -.170), (r + .0035, -.165), (r + .003, -.120), (r + .012, -.085), (r + .016, -.030), (r + .021, -.024), (r + .021, -.017), (r + .013, -.012), (r + .010, .010), (r - .002, .010)], (x, G, low), sides=36, edge=.0008)
    top, wall, bottom = (G, low - .160), WALL, -3.85
    dy = wall - top[0]
    path = [(top[0], top[1])]
    def bend(p, a0, a1, radius, side):
        """Arc: directions a0 to a1, measured from straight down towards the wall."""
        out = []
        for k in range(1, 9):
            a, b = a0 + (a1 - a0) * (k - 1) / 8, a0 + (a1 - a0) * k / 8
            m, s = (a + b) / 2, abs(a1 - a0) * radius / 8
            p = (p[0] + s * math.sin(m), p[1] - s * math.cos(m))
            out.append(p)
        return out
    a, R = math.radians(52), .13
    path.append((path[-1][0], path[-1][1] - .03))
    path += bend(path[-1], 0, a, R, 1)
    across = 2 * R * (1 - math.cos(a))
    run = (dy - across) / math.sin(a)
    path.append((path[-1][0] + run * math.sin(a), path[-1][1] - run * math.cos(a)))
    path += bend(path[-1], a, 0, R, 1)
    knee = path[-1][1]
    path.append((wall, knee - .05))
    sweep("copper", [(x, y, z) for y, z in path], r, edge=0, round_=10)
    cuts = [knee - .03, -1.55, -2.55, bottom + .16]
    for i, (a_, b_) in enumerate(zip(cuts, cuts[1:])):       # each length stands in the socket of the next
        rod("copper", (x, wall, b_ - .03), (x, wall, a_), r if i % 2 == 0 else r + .0002, 32, edge=0)
        lathe("copper", [(r, -.085), (r + .003, -.083), (r + .003, -.012), (r + .0075, -.008), (r + .0085, -.003), (r + .0075, .002), (r + .001, .005)], (x, wall, a_ + (0 if i else -.0)), sides=32)
    shoe = [(wall, bottom + .165)] + [(wall, bottom + .13)]
    shoe += bend(shoe[-1], 0, -math.radians(62), .10, 1)
    shoe.append((shoe[-1][0] - .055, shoe[-1][1] - .029))
    sweep("copper", [(x, y, z) for y, z in shoe], r + .0012, edge=.001, round_=10)
    lathe("copper", [(r, -.03), (r + .004, -.028), (r + .004, .012), (r + .0085, .016), (r + .0085, .024), (r, .028)], (x, wall, bottom + .15), sides=32)
    # Iron clips with an arm to the corner post.
    for z in (-1.22, -2.25, -3.34):
        tube("iron_forged", (x, wall, z - .015), (x, wall, z + .015), r + .0055, r, 36, edge=.001)
        for s in (-1, 1):
            box("iron_forged", (.005, .024, .030), (x - s * .0035, wall - r - .0145, z), edge=.001)
        bolt((x + .001, wall - r - .017, z), towards((1, 0, 0)), size=.011)
        sweep("iron_forged", [(x + r + .002, wall + .004, z), (1.835, wall + .004, z), (1.858, wall + .016, z), (1.866, -.0835, z - .0), (1.900, -.0832, z)][:4], rect(.005, .026), edge=.001)
        box("iron_forged", (.062, .005, .052), (1.881, -.0825, z), edge=.001)
        for q in (-.014, .014):
            bolt((1.894, -.085, z + q), towards((0, -1, 0)), size=.010)


def make():
    for i in range(6):
        rafter(-2 + STEP * (i + .5))
    # Boards on the wall between the rafters keep wind and birds out.
    edges = [-1.998] + [v for i in range(6) for v in (-2 + STEP * (i + .5) - .041, -2 + STEP * (i + .5) + .041)] + [1.998]
    for a, b in zip(edges[::2], edges[1::2]):
        box("oak", (b - a, .016, .116), ((a + b) / 2, -.071, .059), edge=.002, grain=0)
    # Half the ridge board: the other half belongs to the roof's other side.
    box("oak", (4.0, .019, .215), (0, 1.990, 1.980 + C + .072), edge=.003, grain=0)
    slates()
    gutter()
    pipe()
