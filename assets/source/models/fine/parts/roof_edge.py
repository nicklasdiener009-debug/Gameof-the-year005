"""Edge of a roof, 4 m wide along x. z 0 is the top of the wall, y 0 the middle of the wall; the roof rises at 50
degrees from the wall to the ridge at y 2 and hangs over to -y by 0.5 m. Its mirror image closes the roof.

Rafters stand 0.50 apart, so the spacing goes on in the next part. An oak fascia carries the copper gutter; the pipe
ends 3.85 m lower, one storey, beside the wall's right post.
"""
from parts.shared import *

STEP = .50
PITCH = math.radians(50)
UP, OUT = math.sin(PITCH), math.cos(PITCH)
T = math.tan(PITCH)
C = .030                                 # underside of the rafters: z = y * T + C
WIDE, DEEP = .100, .160 / OUT            # rafter: width, height measured upright
TAIL = -.50
SLOPE = turned(PITCH)                    # its y runs up the roof, its z out of it
FASCIA = TAIL - .031                     # outside of the fascia
PIPE = 1.72                              # x of the pipe
GR = .064                                # gutter: radius and middle
G, GZ = FASCIA - GR - .007, -.462
WALL = -.252                             # y of the pipe at the wall


def on(x, s, n):
    """A place on the roof: x, metres up the slope from y 0, metres out of the upper side of the rafters."""
    return (x, s * OUT - n * UP, s * UP + n * OUT + C + DEEP)


def rafter(x):
    """Rafter with a seat cut on the wall's head beam, nailed through forged cleats."""
    def low(y):
        return y * T + C
    line = [(TAIL, low(TAIL) + DEEP), (TAIL, low(TAIL) + .070)]
    # Its underside starts with a hollow behind the fascia.
    line += [(TAIL + .060 * math.sin(t), low(TAIL) + .070 - .020 * (1 - math.cos(t))) for t in (pi / 2 * i / 5 for i in range(1, 6))]
    line += [(TAIL + .075, low(TAIL + .075)), (-.121, low(-.121)), (-.121, .001), (-C / T, .001), (1.980, low(1.980)), (1.980, low(1.980) + DEEP)]
    plate("oak", flat(line), WIDE, (x, 0, 0), SIDE, edge=.006, rounds=1, grain=1)
    for s in (-1, 1):
        # Cleat: a foot on the beam, a leaf up the rafter.
        leaf = [(-.050, .001), (.040, .001), (.040, .030), (.052, .078), (.020, .120), (-.006, .070), (-.030, .034)]
        plate("iron_forged", leaf, .006, (x + s * (WIDE / 2 + .003), 0, 0), SIDE, edge=.0015, rounds=1)
        box("iron_forged", (.052, .090, .006), (x + s * (WIDE / 2 + .032), -.005, .0035), edge=.0015, rounds=1)
        nail((x + s * (WIDE / 2 + .036), -.005, .0065), (0, 0, 1), .014)
        for y, z in ((.004, .036), (.024, .086)):
            nail((x + s * (WIDE / 2 + .006), y, z), (s, 0, 0), .013)
        peg((x + s * WIDE / 2, 1.93, low(1.93) + DEEP * .5), (s, 0, 0), .012)


LONG, SLATE, THICK, SHOW = .30, 4 / 18, .009, .145
TILT = math.asin((THICK + .0008) / SHOW)
FIRST = (TAIL - .085) / OUT              # tail of the lowest row
BASE = .026                              # upper side of the battens


def slates():
    lay = SLOPE @ turned(-TILT)
    rise = LONG * math.sin(TILT)
    holes, ends, r = [], (2.0 - .012) / OUT, 0
    while FIRST + r * SHOW + .10 < ends:
        tail = FIRST + r * SHOW
        size = min(LONG, ends - tail)
        for i in range(19 if r % 2 else 18):
            a, b = -2 + (i - .5 * (r % 2)) * SLATE, -2 + (i + 1 - .5 * (r % 2)) * SLATE
            a, b = max(a, -2), min(b, 2)
            w = b - a - .003
            c = .022 if w > .15 else .010
            shape = [(-w / 2 + c, 0), (w / 2 - c, 0), (w / 2, c), (w / 2, size), (-w / 2, size), (-w / 2, c)]
            place = on((a + b) / 2, tail + dice().uniform(-.0035, .0025), BASE + rise + THICK / 2 + dice().uniform(0, .0006))
            plate("slate", shape, THICK - .0004, place, lay @ turned(0, 0, dice().uniform(-.005, .005)), edge=.0014, rounds=1, grain=1)
            if size == LONG and r % 3 == 0:
                holes.append(((a + b) / 2, tail + LONG - .015))
        r += 1
    # The short row under the lowest one.
    for i in range(19):
        a, b = max(-2 + (i - .5) * SLATE, -2), min(-2 + (i + .5) * SLATE, 2)
        w = (b - a) / 2 - .0015
        plate("slate", [(-w, 0), (w, 0), (w, .150), (-w, .150)], THICK - .0004, on((a + b) / 2, FIRST, BASE + rise - THICK / 2 - .0008), lay, edge=.0014, rounds=1, grain=1)
    # Pegs: they hang over the battens. Seen only from inside, so every third row has them.
    many(lambda: lathe("oak_dark", [(0, -.030), (.0040, -.028), (.0050, .006), (0, .007)], sides=4), [at(on(x, s, BASE + .004), SLOPE) for x, s in holes])
    r = 0
    while FIRST + r * SHOW + LONG < ends + .02:
        box("oak", (4.0, .034, .0255), on(0, FIRST + r * SHOW + LONG - .032, .0128), SLOPE, edge=.002, rounds=1, grain=0)
        r += 1
    h = BASE + rise - THICK * 1.5 - .002 - .128 * math.sin(TILT)
    box("oak", (4.0, .040, h), on(0, FIRST + .135, h / 2), SLOPE, edge=.002, rounds=1, grain=0)


def fascia():
    """Board before the rafters' ends, its lower edge moulded."""
    top, low = TAIL * T + C + DEEP - .012, TAIL * T + C + .030
    line = [(TAIL - .001, low), (TAIL - .001, top), (FASCIA, top - .030), (FASCIA, low + .034), (FASCIA + .006, low + .028)]
    line += [(FASCIA + .006 + .016 * (1 - math.cos(t)), low + .028 - .028 * math.sin(t)) for t in (pi / 2 * i / 5 for i in range(1, 6))]
    for s in (-1, 1):
        plate("oak", flat(line), 2 - .002, (s, 0, 0), SIDE, edge=.0025, rounds=1, grain=2)


def gutter():
    """Half-round copper gutter with a rolled front edge, on forged straps nailed to the fascia."""
    r, t = GR, .0025
    def bowl(q, n=18):
        return [(q * math.cos(a), q * math.sin(a)) for a in (pi + pi * i / n for i in range(n + 1))]
    outer, inner = bowl(r), bowl(r - t)
    ring = [(-r, 0)] + outer + [(r, .016), (r - t, .016)] + inner[::-1]
    plate("copper", flat(ring), 4.0 - .004, (0, G, GZ), SIDE, edge=0, grain=2)
    rod("copper", (-1.998, G - r - .003, GZ + .002), (1.998, G - r - .003, GZ + .002), .0065, 10, edge=0)
    for s in (-1, 1):                    # ends, folded over
        plate("copper", flat(bowl(r + .004) + [(r + .004, .004), (-r - .004, .004)]), .004, (s * 1.996, G, GZ), SIDE, edge=.001, rounds=1)
    for x in (-1, 0, 1):                 # soldered laps
        band = [(q * math.cos(a), q * math.sin(a)) for q, turns in ((r + .0020, range(19)), (r - .0005, range(18, -1, -1))) for a in (pi + pi * i / 18 for i in turns)]
        plate("copper", band, .036, (x + .125, G, GZ), SIDE, edge=0)
    for i in range(8):
        x = -2 + STEP * (i + .5)
        q, back = r + .0055, FASCIA - .0030
        path = [(x, back, GZ + .118), (x, back, GZ + .030), (x, back - .002, GZ + .006)]
        path += [(x, G + q * math.cos(a), GZ + q * math.sin(a)) for a in (-pi * k / 14 for k in range(1, 15))]
        path += scroll((x, G - q - .003, GZ + .010), (0, 0, 1), (0, -1, 0), .011, .8, 7, .6)      # the front end is rolled
        drawn("iron_forged", path, [(-.0025, -.014), (.0025, -.014), (.0025, .014), (-.0025, .014)], lambda t: 1 - .35 * max(0, t - .6) / .4)
        for z in (.050, .092):
            nail((x, back - .0025, GZ + z), (0, -1, 0), .013)


def pipe():
    r = .040
    x, low = PIPE, GZ - GR
    lathe("copper", [(r - .004, -.175), (r + .0035, -.175), (r + .0055, -.170), (r + .0035, -.165), (r + .003, -.120), (r + .012, -.085), (r + .016, -.030), (r + .021, -.024), (r + .021, -.017), (r + .013, -.012), (r + .010, .010), (r - .002, .010)], (x, G, low), sides=20, edge=.0008)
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
    sweep("copper", [(x, y, z) for y, z in path], r, edge=0, round_=4)
    cuts = [knee - .03, -1.55, -2.55, bottom + .16]
    for i, (a_, b_) in enumerate(zip(cuts, cuts[1:])):       # each length stands in the socket of the next
        rod("copper", (x, wall, b_ - .03), (x, wall, a_), r if i % 2 == 0 else r + .0002, 18, edge=0)
        lathe("copper", [(r, -.085), (r + .003, -.083), (r + .003, -.012), (r + .0075, -.008), (r + .0085, -.003), (r + .0075, .002), (r + .001, .005)], (x, wall, a_ + (0 if i else -.0)), sides=20)
    shoe = [(wall, bottom + .165)] + [(wall, bottom + .13)]
    shoe += bend(shoe[-1], 0, -math.radians(62), .10, 1)
    shoe.append((shoe[-1][0] - .055, shoe[-1][1] - .029))
    sweep("copper", [(x, y, z) for y, z in shoe], r + .0012, edge=.001, round_=4)
    lathe("copper", [(r, -.03), (r + .004, -.028), (r + .004, .012), (r + .0085, .016), (r + .0085, .024), (r, .028)], (x, wall, bottom + .15), sides=20)
    # Iron clips with an arm to the corner post.
    for z in (-1.22, -2.25, -3.34):
        tube("iron_forged", (x, wall, z - .015), (x, wall, z + .015), r + .0055, r, 20, edge=0)
        for s in (-1, 1):
            box("iron_forged", (.005, .024, .030), (x - s * .0045, wall - r - .0145, z), edge=.001, rounds=1)
        # A wedge through both ears draws the clip shut.
        plate("iron_forged", [(-.004, -.024), (.004, -.024), (.0065, .026), (-.0065, .026)], .020, (x, wall - r - .017, z), edge=.001, rounds=1)
        # Arm: from the back of the clip to the post, its end drawn out to a leaf.
        post = -.1235
        sweep("iron_forged", [(x + .010, wall + r + .008, z), (x + .060, wall + r + .008, z), (1.850, post - .012, z), (1.872, post, z), (1.890, post, z)], rect(.006, .028), edge=.001, rounds=1)
        leaf = [(-.036, -.014), (-.012, -.026), (.012, -.026), (.052, 0), (.012, .026), (-.012, .026), (-.036, .014)]
        plate("iron_forged", leaf, .006, (1.912, post, z), FRONT, edge=.0015, rounds=1)
        for p, q in ((-.004, .012), (-.004, -.012), (.026, 0)):
            nail((1.912 + p, post - .003, z + q), (0, -1, 0), .012)


def make():
    for i in range(8):
        rafter(-2 + STEP * (i + .5))
    # Boards on the wall between the rafters keep wind and birds out.
    edges = [-1.998] + [v for i in range(8) for v in (-2 + STEP * (i + .5) - WIDE / 2 - .001, -2 + STEP * (i + .5) + WIDE / 2 + .001)] + [1.998]
    for a, b in zip(edges[::2], edges[1::2]):
        box("oak", (b - a, .020, .140), ((a + b) / 2, -.095, .071), edge=.002, rounds=1, grain=0)
    # Half the ridge board: the other half belongs to the roof's other side.
    box("oak", (4.0, .019, .270), (0, 1.990, 1.980 * T + C + .105), edge=.003, rounds=1, grain=0)
    fascia()
    slates()
    gutter()
    pipe()
