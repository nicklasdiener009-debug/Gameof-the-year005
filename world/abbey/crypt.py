"""The crypt (four halls), the bell tower and the graveyard."""
from kit import *
from kit import raw
from shared import FACING, block, face, lantern, pierced, reveal, stairheads, strip
from stage import dresses, piece


# ------------------------------------------------------------------------------------------------ helpers

def skin(surface, rows, ring=False):
    """A bent sheet through rows of points, seen from the side where rows x points is up; its picture is laid in metres."""
    n, m = len(rows), len(rows[0])
    points = [V(p) for row in rows for p in row]
    wide = m if ring else m - 1
    mesh = raw(points, [(i * m + j, i * m + (j + 1) % m, (i + 1) * m + (j + 1) % m, (i + 1) * m + j) for i in range(n - 1) for j in range(wide)])
    layer = mesh.uv_layers.new(name="UVMap")
    v = [0.0]
    for a, b in zip(rows, rows[1:]):
        v.append(v[-1] + sum((V(p) - V(q)).length for p, q in zip(a, b)) / m)
    u = []
    for row in rows:
        run = [0.0]
        for j in range(wide):
            run.append(run[-1] + (V(row[(j + 1) % m]) - V(row[j])).length)
        u.append([x - run[-1] / 2 for x in run])
    k = 0
    for i in range(n - 1):
        for j in range(wide):
            for a, b in ((i, j), (i, j + 1), (i + 1, j + 1), (i + 1, j)):
                layer.data[k].uv = (u[a][b], v[a])
                k += 1
    return finish(mesh, surface, edge=0, uv=False)


def rib(surface, path, outline):
    """A moulding along a path that stands in one upright plane. outline: (aside, out of the vault), against the clock."""
    path = [V(p) for p in path]
    flat = V((path[-1].x - path[0].x, path[-1].y - path[0].y, 0)).normalized()
    side = flat.cross(V((0, 0, 1)))
    rows = []
    for i, p in enumerate(path):
        d = (path[min(i + 1, len(path) - 1)] - path[max(i - 1, 0)]).normalized()
        rows.append([p + side * a + side.cross(d) * b for a, b in outline])
    return skin(surface, rows, ring=True)


def bow(steps, sharp=.75):
    """Half a low pointed arch from its foot to its tip, both ways 0..1."""
    r = sharp
    end = math.acos((r - .5) / r)
    return [((r - r * math.cos(end * i / steps)) / .5, math.sin(end * i / steps) / math.sin(end)) for i in range(steps + 1)]


def low_arch(wide, spring, rise, steps, middle=0.0):
    """A low pointed arch, up on the left, over the tip, down on the right."""
    left = [(middle - wide / 2 + wide / 2 * t, spring + rise * h) for t, h in bow(steps)]
    return left + [(2 * middle - x, z) for x, z in reversed(left[:-1])]


def ring_stones(surface, line, band, thick, y, joint=.006, edge=.008):
    """Wedge stones along an arch line (x, z); one stone for each piece of the line."""
    out = outward(line, band)
    top = len(line) // 2
    out[top] = (line[top][0], line[top][1] + band * 1.05)
    for a, b, c, d in zip(line, line[1:], out[1:], out):
        along = (V(b) - V(a)).normalized() * joint / 2
        plate(surface, [(a[0] + along.x, a[1] + along.y), (b[0] - along.x, b[1] - along.y), (c[0] - along.x, c[1] - along.y), (d[0] + along.x, d[1] + along.y)][::-1],
              thick, (0, y, 0), X90, edge=edge, rounds=1)


def cog(surface, teeth, r, thick, place=(0, 0, 0), turn=None, spokes=0, tooth=None, edge=0, phase=0.0, bore=.14):
    """A light gear for things seen from some way off."""
    tooth = tooth or 2.2 * r / teeth
    outline = [(q * math.cos(a), q * math.sin(a)) for i in range(teeth) for f, q in ((-.28, r), (-.17, r + tooth), (.17, r + tooth), (.28, r))
               for a in (2 * pi * (i + f) / teeth + phase,)]
    holes = []
    if spokes:
        inner, hub, w = r * .80, r * .26, r * .07
        for i in range(spokes):
            a, b = 2 * pi * i / spokes, 2 * pi * (i + 1) / spokes
            n = max(2, 16 // spokes)
            da, db = math.asin(w / inner), math.asin(w / hub)
            holes.append([(inner * math.cos(q), inner * math.sin(q)) for q in (a + da + (b - a - 2 * da) * j / n for j in range(n + 1))]
                         + [(hub * math.cos(q), hub * math.sin(q)) for q in (b - db, (a + b) / 2, a + db)])
    elif bore:
        holes = [circle(r * bore, 8)]
    return plate(surface, outline, thick, place, turn, holes=holes, edge=edge, rounds=1)


def disc(surface, teeth, r, thick, place=(0, 0, 0), turn=None, spokes=0):
    """What is left of a gear from further off."""
    return lathe(surface, [(r, -thick / 2), (r, thick / 2), (0, thick / 2)], place, turn, sides=6)


def dial(r, level, place=(0, 0, 0), turn=None, body=None, raised="bronze", thick=.05, strokes=True):
    """A clock's face, z out of it, y up: ring, twelve strokes, hands at seven minutes to twelve."""
    n = (48, 24, 12, 8)[level]
    with placed(place, turn):
        if body:
            lathe(body, [(r, -.02), (r, 0), (0, 0)], sides=n)
        if level > 2:
            return
        for a, b in ((1.0, .93), (.66, .62)) if level < 2 else ((1.0, .9),):
            lathe(raised, [(a * r, 0), (a * r, thick), (b * r, thick), (b * r, 0)], sides=n, edge=0)
        if strokes and level < 2:
            for k in range(12):
                a = pi / 2 - k * pi / 6
                many = 3 if k == 0 else 2 if k % 3 == 0 else 1
                for q in range(many):
                    off = (q - (many - 1) / 2) * r * .085
                    x, y = math.cos(a) * r * .795, math.sin(a) * r * .795
                    box(raised, (r * .2, r * .045, thick), (x - math.sin(a) * off, y + math.cos(a) * off, thick / 2), turned(0, 0, a), edge=0)
        if level < 2:
            for minutes, long, wide in ((53 / 60, .88, .05), (11.883 / 12, .56, .085)):
                a = pi / 2 - 2 * pi * minutes
                w, l = wide * r, long * r
                plate(raised, [(-.18 * r, -w * .5), (0, -w * .7), (l * .72, -w * .45), (l * .76, -w * 1.1), (l, 0), (l * .76, w * 1.1), (l * .72, w * .45), (0, w * .7), (-.18 * r, w * .5)],
                      thick * .8, (0, 0, thick * (1.5 if long > .7 else 1.0)), turned(0, 0, a), edge=0)
            lathe(raised, [(.09 * r, 0), (.09 * r, thick * 2), (.05 * r, thick * 2.6), (0, thick * 2.6)], sides=n // 4)


def candle(at_, high=.2, r=.035, lit=True, sides=8):
    x, y, z = at_
    lathe("lime", [(r * 1.25, z), (r, z + .02), (r * .95, z + high), (0, z + high - .01)], (x, y, 0), sides=sides)
    if lit:
        lathe("amber", [(.001, z + high), (.013, z + high + .02), (.001, z + high + .06)], (x, y, 0), sides=5)


def skull(at_, turn=0.0, size=1.0, fine=True):
    """Looks to -y."""
    with placed(at_, turned(0, 0, turn) @ Matrix.Diagonal((size, size, size, 1))):
        lathe("lime", [(.045, .05), (.078, .09), (.083, .14), (.06, .195), (0, .215)], (0, 0, 0), Matrix.Diagonal((1, 1.22, 1, 1)), sides=8 if fine else 5)
        if fine:
            box("lime", (.085, .08, .10), (0, -.055, .05), edge=0)
            for s in (-1, 1):
                lathe("iron_cast", [(.021, 0), (0, .004)], (s * .031, -.094, .122), X90, sides=6)


# ------------------------------------------------------------------------------------------------ the crypt: what carries

CROWN, LOW = 6.4, 4.85        # tips of the vaults; the boxes of the roofs begin at 6.5 and 4.5
SPRING, LOW_SPRING = 2.55, 2.47


@piece(tris=(9000, 1900, 375, 90))
def crypt_vault(level, e=5.0, w=5.0, n=5.0, s=5.0, spring=SPRING, crown=CROWN, foot=.52, corbel=False):
    """The vault that spreads from one pillar (or corbel) to the level ridges round it: ribs of ashlar, webs of rubble.
    e, w, n, s: how far it reaches; 0 leaves that half out."""
    line = bow((10, 5, 3, 2)[level])
    main = [(.15, .05), (-.15, .05), (-.15, -.10), (-.055, -.25), (.055, -.25), (.15, -.10)]
    small = [(a * .7, .05 if b > 0 else b * .72) for a, b in main]
    done = set()
    for sx, x in ((1, e), (-1, w)):
        for sy, y in ((1, n), (-1, s)):
            if not x or not y:
                continue
            ends = [(x, 0), (x, y / 2), (x, y), (x / 2, y), (0, y)] if level < 3 else [(x, 0), (x, y), (0, y)]
            ends = [V((sx * a, sy * b, 0)) for a, b in ends]
            lines = [[q.normalized() * foot + (q - q.normalized() * foot) * t + V((0, 0, spring + (crown - spring) * h)) for t, h in line] for q in ends]
            for a, b in zip(lines, lines[1:]):
                rows = [[p, (p + q) / 2, q] if level == 0 else [p, q] for p, q in zip(a, b)]
                skin("rubble", [r[::-1] for r in rows] if sx * sy > 0 else rows)
            if level > 1:
                continue
            for k, (q, path) in enumerate(zip(ends, lines)):
                mark_ = (round(q.x, 2), round(q.y, 2))
                if mark_ in done or (level == 1 and k % 2):
                    continue
                done.add(mark_)
                rib("ashlar", path, small if k % 2 else main)
            if level == 0:              # half of the ridge rib; the neighbour has the other half
                for (xa, ya), (xb, yb) in (((x - .11, 0), (x, y)), ((0, y - .11), (x, y))):
                    xs, ys = sorted((sx * xa, sx * xb)), sorted((sy * ya, sy * yb))
                    block("ashlar", (xs[0], ys[0], crown - .13), (xs[1], ys[1], crown + .02), leave="u")
    if level < 2 and e and n:           # one boss for each crossing: a stone gear with a bronze eye
        cog("stone_cut", 12, .34, .22, (e, n, crown - .12), edge=.01 if level == 0 else 0, bore=0)
        if level == 0:
            lathe("bronze", [(0, -.05), (.10, -.035), (.15, 0)], (e, n, crown - .23), sides=12)
    if corbel and level < 3:
        r = foot + .30
        lathe("ashlar", [(.05, spring - .74), (.16, spring - .70), (.2, spring - .58), (.17, spring - .5), (r * .62, spring - .3), (r * .92, spring - .14), (r, spring - .12), (r, spring), (0, spring + .01)],
              sides=(16, 10, 6)[level])


@piece(tris=(2600, 700, 150, 30))
def crypt_pier(level):
    """1.8 m square and 2.55 m high: a round drum with four corner shafts on a plinth, a capital with a square slab."""
    h, c = SPRING, .90
    k = .16
    slab = [(-c, -c + k), (-c + k, -c), (c - k, -c), (c, -c + k), (c, c - k), (c - k, c), (-c + k, c), (-c, c - k)]
    if level == 3:
        return block("ashlar", (-.82, -.82, 0), (.82, .82, h), leave="d")
    fine = level == 0
    plate("ashlar", [(a * 1.03, b * 1.03) for a, b in slab], .30, (0, 0, .15), edge=.02 if fine else 0)
    plate("ashlar", slab, .16, (0, 0, h - .08), edge=.02 if fine else 0)
    block("ashlar", (-.66, -.66, h), (.66, .66, h + .34), leave="d")      # the block the ribs spring from
    n = (24, 14, 7)[level]
    base = [(.87, .30), (.89, .35), (.87, .41), (.79, .44), (.80, .50), (.755, .54)] if fine else [(.87, .30), (.755, .54)]
    head = [(.74, h - .62), (.79, h - .60), (.79, h - .54), (.745, h - .52), (.78, h - .36), (.90, h - .20), (.93, h - .16)] if fine else [(.74, h - .55), (.90, h - .16)]
    lathe("ashlar", base + head, sides=n)
    for a in (-1, 1) if level < 2 else ():
        for b in (-1, 1):
            r = .14
            low = [(r * 1.42, .28), (r * 1.45, .36), (r * 1.1, .40), (r * 1.18, .46), (r, .50)] if fine else [(r * 1.3, .28), (r, .5)]
            top = [(r, h - .56), (r * 1.25, h - .54), (r * 1.25, h - .49), (r, h - .47), (r * 1.15, h - .34), (r * 1.65, h - .16)] if fine else [(r, h - .47), (r * 1.6, h - .16)]
            lathe("stone_cut", low + top, (a * .715, b * .715, 0), sides=(12, 7, 5)[level])


@piece(tris=(7200, 1500, 240, 48))
def crypt_wall(level, kind="bones"):
    """10 m of the wall, 6.4 m high (the lower halls hide its top): damp foot, calm rubble, above it niches of the dead,
    shelves of clock parts, a drain's mouth or wheels of the great clock. Looks to -y; its seen face is 30 cm before its middle."""
    f, top = -.3, CROWN
    face("rubble", (5, .3, 0), (-5, .3, 0), (-5, .3, top), (5, .3, top))
    if level == 3:
        return face("rubble", (-5, f, 0), (5, f, 0), (5, f, top), (-5, f, top))
    face("rubble", (-5, f, 0), (5, f, 0), (5, f, 2.3), (-5, f, 2.3))
    for s in (-1, 1):
        face("rubble", *[(s * 5, s * y, z) for y, z in ((f, 0), (.3, 0), (.3, top), (f, top))])
    fine = level == 0
    n = 8 if fine else 1
    for k in range(n):
        a, b = -5 + 10 * k / n, -5 + 10 * (k + 1) / n
        with placed((0, dice().uniform(-.01, .01) if fine else 0, 0)):
            strip("slate", [(f, 0), (f - .12, 0), (f - .12, .46), (f - .02, .60), (f, .60)][1:], a + .004 * fine, b - .004 * fine, ends=fine)
    strip("ashlar", [(f, 2.18), (f - .10, 2.27), (f - .10, 2.35), (f, 2.40)], -5, 5, ends=False)
    for s in (-1, 1):                   # half a flat pier at each end, under the vault's corbel
        x0, x1 = sorted((s * 5, s * 4.62))
        block("ashlar", (x0, f - .13, .0), (x1, f, 4.3), leave="nd" + ("e" if s > 0 else "w"))
        if fine:
            block("stone_cut", (x0, f - .17, 2.18), (x1 if s < 0 else 5, f, 2.42), leave="n")
    steps = (4, 2, 1)[level]

    def niche(x0, x1, middle, wide, sill, spring, sharp, deep, high_at=top):
        over = pointed(wide, spring, steps, sharp)
        hole = [(-wide / 2, sill), *over, (wide / 2, sill)]
        hole = [(x + middle, z) for x, z in hole]
        pierced("rubble", x0, x1, 2.3, high_at, hole, f, -1)
        reveal("ashlar", hole, f, f + deep)
        face("ashlar", (middle - wide / 2, f, sill), (middle + wide / 2, f, sill), (middle + wide / 2, f + deep, sill), (middle - wide / 2, f + deep, sill))
        tall = tip(wide, spring, sharp)
        face("rubble", (middle - wide / 2, f + deep, sill), (middle + wide / 2, f + deep, sill), (middle + wide / 2, f + deep, tall), (middle - wide / 2, f + deep, tall))
        if level < 2:
            ring_stones("ashlar", [(x + middle, z) for x, z in over], .17, .08, f - .025, edge=.008 if fine else 0)
            for s in (-1, 1):
                box("ashlar", (.17, .08, spring - sill), (middle + s * (wide / 2 + .085), f - .025, (sill + spring) / 2), edge=.008 if fine else 0, rounds=1)
            box("ashlar", (wide + .44, .16, .12), (middle, f - .02, sill - .05), edge=.012 if fine else 0, rounds=1)

    if kind in ("bones", "parts"):
        for k in range(4):
            x0 = -5 + 2.5 * k
            middle = (-3.45, -1.15, 1.15, 3.45)[k]
            x0, x1 = (-5, -2.3, 0, 2.3)[k], (-2.3, 0, 2.3, 5)[k]
            wide, sill = 1.5, 2.62
            niche(x0, x1, middle, wide, sill, 3.25, .8, .5)
            if level > 1:
                continue
            if kind == "bones":
                for row in range(2 if fine else 0):         # ends of long bones, skulls on them
                    for q in range(7 - row):
                        x, z = middle + (q - (6 - row) / 2) * .2, sill + .07 + row * .14
                        out = dice().uniform(0, .07)
                        rod("lime", (x, f + .45, z), (x, f + .10 + out, z), .072, sides=6, edge=0)
                if not fine:
                    box("lime", (1.4, .3, .24), (middle, f + .28, sill + .12), edge=0)
                for q in range(6):
                    if dice().random() < .9:
                        skull((middle + (q - 2.5) * .215 + dice().uniform(-.02, .02), f + .22, sill + .22), dice().uniform(-.4, .4), 1.08, fine)
                if fine:
                    for q in range(4):
                        if dice().random() < .8:
                            skull((middle + (q - 1.5) * .22, f + .27, sill + .42), dice().uniform(-.6, .6), 1.0, fine)
            else:
                box("oak_dark", (wide - .02, .40, .05), (middle, f + .27, 3.28), edge=.006 if fine else 0, rounds=1)
                for s in (-1, 1):
                    box("oak_dark", (.05, .36, .10), (middle + s * .6, f + .27, 3.21), edge=0)
                for shelf in (sill, 3.305):
                    x = middle - .62
                    while x < middle + .50:
                        r = dice().choice((.13, .15, .18, .21))
                        if shelf > 3 and abs(x + r - middle) > .45:
                            r = .11
                        what = dice().random()
                        metal = dice().choice(("bronze", "iron_forged", "bronze"))
                        if what < .6:
                            (cog if fine else disc)(metal, 10, r * .84, .05, (x + r, f + dice().uniform(.16, .30), shelf + r + .015), X90 @ turned(dice().uniform(-.12, .12), 0, dice().random()), spokes=4 if fine and r > .15 else 0)
                        elif what < .8:                     # a weight with its ring
                            lathe("iron_cast", [(r * .7, shelf), (r * .72, shelf + r * 1.5), (r * .3, shelf + r * 1.75), (0, shelf + r * 1.75)], (x + r, f + .24, 0), sides=8 if fine else 5)
                        else:                               # a stack of discs
                            for q in range(2 if fine else 1):
                                lathe(metal, [(r * (.9 - .2 * q), shelf + .05 * q), (r * (.9 - .2 * q), shelf + .05 * q + .045), (0, shelf + .05 * q + .045)], (x + r, f + .24, 0), sides=8 if fine else 5)
                        x += 2 * r + .05
        return
    if kind == "drain":
        niche(-5, 5, 0, 1.9, 2.55, 3.0, .7, .55)
        if level < 2:
            for q in range(7 if fine else 4):
                x = -.8 + 1.6 * q / (6 if fine else 3)
                rod("iron_forged", (x, f + .14, 2.55), (x, f + .14, 3.0 + 1.25 * (1 - (x / .95) ** 2) ** .62), .022, sides=6 if fine else 4, edge=0)
            for z in (2.85, 3.35, 3.8)[:3 if fine else 1]:
                half = .93 if z < 3.1 else .93 * (1 - ((z - 3.0) / 1.3) ** 2) ** .6
                box("iron_forged", (2 * half, .05, .035), (0, f + .14, z), edge=0)
        return
    # Two wheels of the great clock in a round pit in the wall, the small one turns the large one.
    z, r, x = 3.98, 1.36, -.55
    n = (28, 16, 8)[level]
    hole = [(x + (r + .27) * math.cos(a), z + (r + .27) * math.sin(a)) for a in (-pi / 2 - pi / n - (2 * pi - 2 * pi / n) * k / n for k in range(n + 1))]
    pierced("rubble", -5, 5, 2.3, top, hole, f, -1)
    reveal("ashlar", hole, f, f + .5)
    face("ashlar", *[(a, f + .5, b) for a, b in hole[::-1]])
    if level > 1:
        lathe("bronze", [(r, 0), (r, .1), (0, .1)], (x, f + .1, z), X90, sides=10)
        return
    ring_stones("ashlar", hole, .20, .09, f - .03, edge=.008 if fine else 0)
    cog("bronze", 32 if fine else 16, r, .13, (x, f + .10, z), X90, spokes=6, tooth=.10, edge=.006 if fine else 0)
    lathe("iron_forged", [(.34, 0), (.34, .16), (.2, .2), (.12, .2), (.12, .32), (0, .33)], (x, f + .10, z), X90, sides=16 if fine else 8)
    small = .46
    away = r + small + .09
    sx, sz = x + away * math.cos(-.32), z + away * math.sin(-.32)
    cog("iron_forged", 11 if fine else 8, small, .13, (sx, f - .10, sz), X90, spokes=4 if fine else 0, tooth=.10, phase=.1, edge=.006 if fine else 0)
    lathe("iron_forged", [(.15, -.2), (.15, .12), (.07, .13), (.07, .22), (0, .22)], (sx, f - .1, sz), X90, sides=10)
    if fine:
        # An iron strap holds the axles.
        beam("iron_forged", (sx - .02, f - .27, sz - .72), (sx - .02, f - .27, sz + .72), .10, .035)
        for s in (-1, 1):
            beam("iron_forged", (sx - .02, f - .27, sz + s * .70), (sx - .02, f + .02, sz + s * .78), .10, .035)
            bolt((sx - .02, f - .02, sz + s * .86), X90, .06)


@piece(tris=(9000, 2200, 400, 90))
def crypt_screen(level):
    """The three arches between the hall and a crypt_vault, 26 m wide, their two pillars left to `pier`. Looks to the hall (-y)."""
    t, top = .4, CROWN
    steps = (9, 5, 2, 1)[level]
    for x0, x1, a, b in ((-13, -5, -12.9, -5.5), (-5, 5, -4.5, 4.5), (5, 13, 5.5, 12.9)):
        over = low_arch(b - a, LOW_SPRING, 2.15 if b - a > 8 else 1.95, steps, (a + b) / 2)
        hole = [(a, 0), *over, (b, 0)]
        for y, s in ((-t, -1), (t, 1)):
            pierced("rubble", x0, x1, 0, top, hole, y, s)
            if level < 2:
                ring_stones("ashlar", over, .34, .12, y + s * .03, edge=.01 if level == 0 else 0)
        reveal("ashlar", hole, -t, t)
        if level == 0:                  # an inner order of the arch
            rib("ashlar", [((a + b) / 2 + (x - (a + b) / 2) * .992, 0, z - .02) for x, z in over], [(.17, .05), (-.17, .05), (-.17, -.05), (-.08, -.14), (.08, -.14), (.17, -.05)])
    if level > 2:
        return
    strip("ashlar", [(-t, 4.62), (-t - .10, 4.72), (-t - .10, 4.80), (-t, 4.86)], -13, 13, ends=False)
    if level < 2:
        # The hour of this hall's keepers: a stone dial over the middle, hour strokes over the sides.
        dial(.62, level, (0, -t - .02, 5.62), X90, body="stone_cut", raised="ashlar", thick=.06)
        for s in (-1, 1):
            for k in range(3):
                box("ashlar", (.12, .07, .62), (s * 6.2 + (k - 1) * .3, -t - .02, 5.62), edge=.01 if level == 0 else 0, rounds=1)


@piece(tris=(12000, 2000, 400, 90))
def drain_mouth(level):
    """The deep arch between the hall and the drain, with the sluice of iron drawn up into it. It looks to the hall (-y), its
    face stands on y = 0 and it reaches 7.6 m back."""
    deep, half = 7.6, 11.9
    steps = (12, 6, 3, 1)[level]
    over = low_arch(2 * half, 2.1, 1.95, steps)
    hole = [(-half, 0), *over, (half, 0)]
    pierced("rubble", -12, 12, 0, CROWN, hole, 0, -1)
    pierced("rubble", -12, 12, 0, 4.95, hole, deep, 1)
    reveal("rubble", hole, 0, deep)
    if level > 2:
        return
    for y in (.0, 2.6, 5.2, deep) if level < 2 else ():
        path = [(x * (1 if 0 < y < deep else 1), y, z) for x, z in over]
        rib("ashlar", path, [(.32, .05), (-.32, .05), (-.32, -.09), (-.16, -.20), (.16, -.20), (.32, -.09)])
    if level < 2:
        ring_stones("ashlar", over, .36, .14, -.03, edge=.01 if level == 0 else 0)
    block("ashlar", (-half, .1, 0), (half, .7, .10), leave="d")
    # The sluice.
    y = 1.4
    n = (29, 15, 0)[level]
    height = lambda x: max(z0 + (z1 - z0) * (x - x0) / (x1 - x0) for (x0, z0), (x1, z1) in zip(over, over[1:]) if x0 - 1e-6 <= x <= x1 + 1e-6)
    for k in range(n):
        x = -7 + 14 * k / (n - 1)
        beam("iron_forged", (x, y, 3.02), (x, y, height(x)), .07, .05, edge=0)
        if level == 0:
            lathe("iron_forged", [(0, -.17), (.05, 0)], (x, y, 3.03), turned(0, 0, pi / 4), sides=4)
    for z, w in ((3.12, 7.1), (3.62, 7.1)) if n else ():
        box("iron_forged", (2 * w, .09, .09), (0, y - .05, z), edge=0)
    if level == 0:
        for k in range(n):
            for z in (3.12, 3.62):
                rivet((-7 + 14 * k / (n - 1), y - .095, z), X90, .026)
        for x in (-4.5, 4.5):
            chain("iron_forged", (x, y - .15, 3.62), (x, y - .15, height(x)), .16, .018)


@piece(tris=(14000, 3000, 500, 60))
def clock_pit(level):
    """The hole in the crypt's crypt_vault, 10 x 20 m, over the way out: a stone ring, the shaft of the great clock above it with
    its last wheels, and the end of the chain. The day falls through it. Its foot is the floor."""
    z, high = CROWN, 13.0
    n = (24, 16, 8, 6)[level]
    hole = [(3.7 * math.cos(a), 6.6 * math.sin(a)) for a in (2 * pi * (k + .5) / n for k in range(n))]
    plate("rubble", [(-5, -10), (5, -10), (5, 10), (-5, 10)], .1, (0, 0, z + .05), holes=[hole], edge=0)
    skin("rubble", [[(x, y, q) for x, y in hole] for q in (high, z)], ring=True)
    face("slate", *[(x, y, high) for x, y in hole[::-1]])
    if level > 2:
        return
    ring = [(1.09 * x, 1.055 * y) for x, y in hole]
    low = [(1.02 * x, 1.012 * y) for x, y in hole]
    skin("ashlar", [[(*p, q) for p in line] for line, q in ((ring, z), (ring, z - .16), (low, z - .30), (hole, z - .30), (hole, z + .5))][::-1], ring=True)
    if level > 1:
        return
    fine = level == 0
    for q in (8.4, 10.7) if fine else (8.4,):
        skin("ashlar", [[(x * s, y * s, h) for x, y in hole] for s, h in ((1, q), (.93, q + .12), (.93, q + .3), (1, q + .36))][::-1], ring=True)
    # Wheels that were left on their shafts.
    for y, x, r, h, teeth in ((-3.3, -1.5, 2.1, 8.9, 32), (3.4, 1.7, 1.55, 9.7, 24), (3.4, 1.7, .5, 9.7, 10)):
        off = .0 if r > 1 else -.35
        cog("bronze" if r > 1 else "iron_forged", teeth if fine else teeth // 2, r, .18, (x, y + off, h), X90, spokes=6 if r > 1 else 0, tooth=.13, edge=.008 if fine else 0)
        lathe("iron_forged", [(r * .22, -.2), (r * .22, .2), (.1, .22)], (x, y + off, h), X90, sides=12 if fine else 6)
    for y, x, h in ((-3.3, -1.5, 8.9), (3.4, 1.7, 9.7)):
        rod("iron_forged", (x, y - 1.2, h), (x, y + 1.2, h), .09, sides=8, edge=0)
        for s in (-1, 1):
            beam("oak_dark", (-3.7, y + s * 1.0, h - .22), (3.7, y + s * 1.0, h - .22), .30, .26, edge=.012 if fine else 0)
    # The end of the chain, torn off.
    count, long = (12, 6)[level], (13 - 5.75)
    for k in range(count):
        size = long / count
        oval = [(size * .30 * math.cos(a), 0, (size * .33 if math.sin(a) >= 0 else -size * .33) + size * .30 * math.sin(a)) for a in (2 * pi * i / 10 for i in range(10))]
        sweep("iron_forged", oval, circle(.052, 6), (0, 0, 13 - size * (k + .5)), turned(0, 0, pi / 2 * (k % 2) + .3), closed=True)
    mark("light", (0, 0, 9.2), glow="amber", watts=420)
    mark("light", (0, 0, 5.4), glow="amber", watts=60)


@piece(tris=(200, 60, 24, 2))
def crypt_floor(level):
    """10 x 10 m of flags between bands of dressed stone that run from pillar to pillar."""
    if level == 3:
        return face("paving", (-5, -5, .03), (5, -5, .03), (5, 5, .03), (-5, 5, .03))
    face("paving", (-4.6, -4.6, .03), (4.6, -4.6, .03), (4.6, 4.6, .03), (-4.6, 4.6, .03))
    for k in range(4):
        with placed((0, 0, 0), turned(0, 0, k * pi / 2)):
            face("ashlar", (-5, -5, .036), (5, -5, .036), (4.6, -4.6, .036), (-4.6, -4.6, .036))
            if level == 0:
                face("ashlar", (4.6, -4.6, .036), (4.6, -4.6, 0), (-4.6, -4.6, 0), (-4.6, -4.6, .036))
                face("ashlar", (-5, -5, 0), (5, -5, 0), (5, -5, .036), (-5, -5, .036))


@piece(tris=(1500, 300, 60, 12))
def drain_floor(level):
    """7 m of the drain, 22.8 m wide: dark water between raised kerbs, a way of flags on both sides."""
    face("slate", (-5.1, -3.5, .026), (5.1, -3.5, .026), (5.1, 3.5, .026), (-5.1, 3.5, .026))
    for s in (-1, 1):
        a, b = sorted((s * 5.6, s * 11.5))
        face("paving", (a, -3.5, .03), (b, -3.5, .03), (b, 3.5, .03), (a, 3.5, .03))
        n = (5, 1, 1, 1)[level]
        for k in range(n):
            y0, y1 = -3.5 + 7 * k / n, -3.5 + 7 * (k + 1) / n
            if level < 2:
                box("ashlar", (.56 + dice().uniform(-.02, .02) * (level == 0), y1 - y0 - .012 * (level == 0), .14), (s * 5.33, (y0 + y1) / 2, .045), edge=.02 if level == 0 else 0)
            else:
                face("ashlar", *sorted_quad(s * 5.05, s * 5.6, y0, y1, .11))


def sorted_quad(xa, xb, ya, yb, z):
    a, b = sorted((xa, xb))
    return (a, ya, z), (b, ya, z), (b, yb, z), (a, yb, z)


@piece(tris=(2600, 680, 110, 12))
def keeper_tomb(level, long=2.6, deep=1.2, high=1.1):
    """A clock keeper's tomb: a chest with a blind arcade, a pale lid with a dial carved on it."""
    x, y = long / 2, deep / 2
    if level == 3:
        return block("stone_cut", (-x, -y, 0), (x, y, high), leave="d")
    fine = level == 0
    edge = .012 if fine else 0
    box("ashlar", (long, deep, .16), (0, 0, .08), edge=edge)
    block("ashlar", (-x + .12, -y + .12, .16), (x - .12, y - .12, high - .2), leave="ud")
    # Edges of the lid worn pale: it can be jumped.
    out = lambda d: [(-x + d, -y + d), (x - d, -y + d), (x - d, y - d), (-x + d, y - d)]
    rows = [(.13, high - .28), (.02, high - .19), (.0, high - .17), (.0, high - .06), (.05, high - .025)]
    if not fine:
        rows = rows[::2]
    skin("stone_cut", [[(*p, z) for p in out(d)] for d, z in rows], ring=True)
    face("stone_cut", *[(*p, high - .025) for p in out(rows[-1][0])])
    if level > 1:
        return
    with placed((0, 0, high - .027), turned(0, 0, pi / 2)):
        dial(min(deep, long) * .40, level, raised="stone_cut", thick=.022)
        if fine:                        # strokes for the hours of his service
            for k in range(4):
                for s in (-1, 1):
                    if long > 2.3:
                        box("stone_cut", (.30, .035, .02), (0, s * (.66 + k * .09), .01), edge=0)
    z0, z1 = .16, high - .28
    for turn, wide, off in ((0, long - .24, y - .12), (pi / 2, deep - .24, x - .12), (pi, long - .24, y - .12), (-pi / 2, deep - .24, x - .12)):
        with placed((0, 0, 0), turned(0, 0, turn)):
            n = round(wide / .45)
            for k in range(n if fine else 0):
                span = wide / n
                with placed((-wide / 2 + span * (k + .5), -off, z0 + .01)):
                    r = span - .09
                    inner = [(-r / 2, 0), *pointed(r, .28, 3, .8), (r / 2, 0)]
                    top = z1 - z0 - .01
                    plate("ashlar", [(-span / 2, 0), *inner, (span / 2, 0), (span / 2, top), (-span / 2, top)], .05, (0, -.02, 0), X90, edge=0)
            if fine:
                box("stone_cut", (.12, .12, z1 - z0), (wide / 2, -off, (z0 + z1) / 2), edge=edge, rounds=1)


@piece(tris=(16000, 3000, 400, 70))
def high_altar(level):
    """The altar of the clock on its step (16 x 10 m, 45 cm), with a dial of bronze instead of an image. y = 0 is the middle of the step."""
    fine = level == 0
    x, y, s = 8, 5, .45
    out = lambda d: [(-x + d, -y + d), (x - d, -y + d), (x - d, y - d), (-x + d, y - d)]
    skin("ashlar", [[(*p, z) for p in out(d)] for d, z in ((.0, 0), (0, .10), (.07, .13), (.07, s - .15))], ring=True)
    skin("stone_cut", [[(*p, z) for p in out(d)] for d, z in ((.07, s - .15), (.0, s - .11), (.0, s - .03), (.03, s), (.5, s))], ring=True)
    face("paving", *[(*p, s) for p in out(.5)])
    a, b, h = 2.0, 1.0, 1.55
    if level == 3:
        return block("ashlar", (-a, -b, s), (a, b, h), leave="d")
    with placed((0, 0, s)):
        t = h - s
        box("ashlar", (2 * a, 2 * b, .14), (0, 0, .07), edge=.012 * fine)
        block("ashlar", (-a + .14, -b + .14, .14), (a - .14, b - .14, t - .2), leave="ud")
        box("slate", (2 * a + .06, 2 * b + .06, .14), (0, 0, t - .07), edge=.02 * fine)
        box("ashlar", (2 * a - .12, 2 * b - .12, .10), (0, 0, t - .19), edge=.03 * fine)
        if level < 2:
            for turn, wide, off in ((0, 2 * a - .28, b - .14), (pi / 2, 2 * b - .28, a - .14), (pi, 2 * a - .28, b - .14), (-pi / 2, 2 * b - .28, a - .14)):
                with placed((0, 0, 0), turned(0, 0, turn)):
                    n = round(wide / .62)
                    for k in range(n + 1):
                        xk = -wide / 2 + wide * k / n
                        lathe("stone_cut", [(.08, .14), (.08, .2), (.05, .24), (.05, t - .42), (.09, t - .30), (.09, t - .24)] if fine else [(.06, .14), (.06, t - .24)], (xk, -off, 0), sides=10 if fine else 5)
                        if k < n and fine:
                            r = wide / n - .10
                            pointed_frame("ashlar", r - .02, .46, .06, .10, (xk + wide / n / 2, -off - .02, .14), X90, sharp=.8, steps=4, edge=0)
                            cog("bronze", 12, .13, .05, (xk + wide / n / 2, -off - .02, .52), X90, spokes=4)
        # The dial, on a foot of carved stone.
        plate("stone_cut", [(-.95, 0), (.95, 0), (.70, .22), (.50, .48), (-.50, .48), (-.70, .22)], .46, (0, 0, t), X90 @ turned(0, 0, 0), edge=.015 * fine)
        middle = t + 1.52
        lathe("slate", [(1.18, -.07), (1.18, .07)], (0, 0, middle), X90, sides=(48, 24, 12)[level])
        for turn in (X90, turned(0, 0, pi) @ X90):
            with placed((0, 0, middle), turn):
                lathe("slate", [(1.18, .07), (0, .07)], sides=(48, 24, 12)[level])
                dial(1.12, level, (0, 0, .07), raised="bronze", thick=.045)
        if level < 2:
            cog("bronze", 36 if fine else 18, 1.20, .12, (0, 0, middle), X90, tooth=.09, bore=0, edge=.006 * fine)
        for q in range(6 if level < 2 else 0):
            xk = (-1.75, -1.55, -1.32, 1.36, 1.58, 1.78)[q]
            yk = (-.6, -.3, -.7, -.62, -.25, -.66)[q]
            high = (.34, .22, .16, .24, .36, .15)[q]
            candle((xk, yk, t), high, lit=True, sides=8 if fine else 5)
            candle((xk * .97, -yk, t), high * .8, lit=q % 2 == 0, sides=8 if fine else 5)
        mark("light", (-1.5, -.6, t + .5), glow="amber", watts=16)
        mark("light", (1.5, -.6, t + .5), glow="amber", watts=16)


@piece(tris=(3300, 830, 100, 24))
def wheel_lamp(level, up=3.0):
    """A wheel of the clock hung flat on a chain, six lanterns round it. 0 is the lamp's spot in the plan; the chain goes `up`."""
    fine = level == 0
    z = -.36
    if level == 3:
        lathe("iron_forged", [(.5, z), (0, z)], sides=6)
        return beam("iron_forged", (0, 0, z), (0, 0, up), .03, edge=0)
    if level > 1:
        lathe("iron_forged", [(.5, z - .03), (.5, z + .03), (.4, z + .03), (.4, z - .03), (.5, z - .03)], sides=8 if level == 2 else 5)
        beam("iron_forged", (0, 0, z), (0, 0, up), .03, edge=0)
        return
    cog("iron_forged", 24 if fine else 12, .50, .045, (0, 0, z), spokes=6, tooth=.06, edge=.004 if fine else 0)
    for k in range(6):
        a = 2 * pi * (k + .5) / 6
        x, y = .45 * math.cos(a), .45 * math.sin(a)
        with placed((x, y, z + .03), turned(0, 0, a)):
            lathe("amber", [(.035, .02), (.045, .05), (.035, .15), (0, .16)], sides=6)
            if fine:
                for b in (0, 1, 2, 3):
                    q = pi / 4 + b * pi / 2
                    beam("iron_forged", (.066 * math.cos(q), .066 * math.sin(q), 0), (.066 * math.cos(q), .066 * math.sin(q), .19), .011, edge=0)
            lathe("iron_forged", [(.09, .185), (.085, .20), (.02, .27), (0, .28)], sides=8 if fine else 4)
            lathe("iron_forged", [(.085, 0), (.085, .018), (0, .018)], sides=8 if fine else 4)
    for k in range(3):
        a = 2 * pi * k / 3
        beam("iron_forged", (.40 * math.cos(a), .40 * math.sin(a), z), (.03 * math.cos(a), .03 * math.sin(a), .42), .018, edge=0)
    lathe("iron_forged", [(0, .36), (.05, .38), (.06, .43), (.03, .47), (0, .48)], sides=8)
    size = .24
    count = round((up - .45) / size)
    size = (up - .45) / count
    for k in range(count if fine else 0):
        oval = [(size * .24 * math.cos(a), 0, (size * .34 if math.sin(a) >= 0 else -size * .34) + size * .26 * math.sin(a)) for a in (2 * pi * i / 8 for i in range(8))]
        sweep("iron_forged", oval, circle(.014, 4), (0, 0, .45 + size * (k + .5)), turned(0, 0, pi / 2 * (k % 2)), closed=True)
    if not fine:
        beam("iron_forged", (0, 0, .45), (0, 0, up), .03, edge=0)


# ------------------------------------------------------------------------------------------------ the crypt: where all stands

def lamps(place, put, up):
    for kind, _, _, at_ in place.spots:
        if kind == "lamp":
            put(wheel_lamp, (at_[0] / 1000 - place.x, at_[2] / 1000 - place.z, at_[1] / 1000), up=up)


def pillars(place):
    for one in place.things:
        if one["what"] == "box" and one["kind"] == "pillar":
            x0, y0, x1, y1, *_ = one["at"]
            yield (x0 + x1) / 2, (y0 + y1) / 2, x1 - x0


def tombs(place, put):
    for one in place.things:
        if one["what"] == "cover" and one["high"] < 1.2:
            long, deep = abs(one["long"]), one["deep"]
            size = 2.6 if long > 2.2 else 2.0
            put(keeper_tomb, (*one["at"], 0), 0 if one["long"] > 0 else 90, (long / size, deep / 1.2, 1), long=size)


@dresses("crypt_hall")
def crypt_hall(place, put):
    west, east, south, north = -60, 60, -35, 35
    k = 0
    for one in place.things:
        if one["what"] != "box" or one["kind"] != "stone":
            continue
        x0, y0, x1, y1, *_ = one["at"]
        along = x1 - x0 > y1 - y0
        middle = ((x0 + x1) / 2, (y0 + y1) / 2)
        # The side that looks into the crypt.
        inside = lambda x, y: (abs(x) < 60 and abs(y) < 35) or (abs(x) < 12 and -213 < y < 0) or (abs(x) < 170 and -6 < y < 20)
        if along:
            side = "N" if inside(middle[0], y1 + .5) else "S"
        else:
            side = "E" if inside(x1 + .5, middle[1]) else "W"
        a, b = (x0, x1) if along else (y0, y1)
        long = b - a
        whole = int(long / 10)
        rest = long - whole * 10
        cuts = [10.0] * whole + ([rest] if rest > .5 else []) if rest < .5 or rest >= 7.5 else [long / max(1, round(long / 10))] * max(1, round(long / 10))
        if long == 15:
            cuts = [7.5, 7.5]
        if (a + b) > 0:                 # full bays begin at the outer end
            cuts = cuts[::-1]
        drain = max(abs(x0), abs(x1)) <= 12
        for wide in cuts:
            at_ = a + wide / 2
            a += wide
            k += 1
            kind = "drain" if drain else ("bones", "parts", "bones", "gear", "parts")[k % 5]
            if kind == "gear" and (abs(at_) > 60 or long < 20):
                kind = "bones"
            if drain and k % 2:
                kind = "bones"
            put(crypt_wall, (at_, middle[1], 0) if along else (middle[0], at_, 0), FACING[side], (wide / 10, 1, 1), kind=kind)
    spots = list(pillars(place))
    for x, y, wide in spots:
        put(crypt_pier, (x, y, 0), 0, (wide / 1.8, wide / 1.8, 1))
        put(crypt_vault, (x, y, 0))
    xs, ys = sorted({round(x, 2) for x, _, _ in spots}), sorted({round(y, 2) for _, y, _ in spots})
    half = dict(n=4.4, s=0, spring=4.9, foot=.34, corbel=True)
    for x in [west, *xs, east]:
        put(crypt_vault, (x, south + .6, 0), 0, **half)
        put(crypt_vault, (x, north - .6, 0), 180, **half)
    for y in ys:
        put(crypt_vault, (west + .6, y, 0), -90, **half)
        put(crypt_vault, (east - .6, y, 0), 90, **half)
    put(clock_pit, (0, 0, 0))
    for k in range(12):
        for m in range(7):
            put(crypt_floor, (-55 + 10 * k, -30 + 10 * m, 0), 90 * ((k * 3 + m * 5) % 4))
    for side in (-1, 1):
        put(crypt_screen, (side * 59.8, 7, 0), 90 if side < 0 else -90)
    put(drain_mouth, (0, -34.4, 0), 180)
    tombs(place, put)
    for one in place.things:
        if one["what"] == "box" and one["kind"] == "floor":
            x0, y0, x1, y1, *_ = one["at"]
            put(high_altar, ((x0 + x1) / 2, (y0 + y1) / 2, 0))
    lamps(place, put, 3.0)
    stairheads(place, put, up=True)


@dresses("west_vault", "east_vault")
def side_vault(place, put):
    hall = 1 if place.x < 0 else -1             # which way the great hall lies
    low = dict(spring=LOW_SPRING, crown=LOW, foot=.46)
    for x, y, wide in pillars(place):
        put(crypt_pier, (x, y, 0), 0, (wide / 1.8, wide / 1.8, LOW_SPRING / SPRING))
        for side, turn in ((1, 0), (-1, 180)):
            if x * hall < 45 or side != hall:
                put(crypt_vault, (x, y, 0), turn, e=10.0, w=0, **low)
        if x * hall < 45:
            for side in (-1, 1):
                if y * side > 0:
                    put(crypt_vault, (x, side * 12.4, 0), 180 if side > 0 else 0, e=10.0, w=10.0, n=2.4, s=0, spring=3.5, crown=LOW, foot=.3, corbel=True)
    for side in (-1, 1):                        # the last corbels stand at the screen
        put(crypt_vault, (hall * 50, side * 12.4, 0), 180 if side > 0 else 0, e=10.0, w=10.0, n=2.4, s=0, spring=3.5, crown=LOW, foot=.3, corbel=True)
    for k in range(11):
        for y, deep in ((-9, 8), (0, 10), (9, 8)):
            put(crypt_floor, (hall * (-55 + 10 * k), y, 0), 0, (1, deep / 10, 1))
    tombs(place, put)
    lamps(place, put, 3.0)


@dresses("flooded_tunnel")
def flooded_tunnel(place, put):
    low = dict(spring=LOW_SPRING, crown=LOW, foot=.46)
    south = 0
    for x, y, wide in pillars(place):
        put(crypt_pier, (x, y, 0), 0, (wide / 1.8, wide / 1.8, LOW_SPRING / SPRING))
        put(crypt_vault, (x, y, 0), 0 if x > 0 else 180, e=2.95, w=8.5, n=7.0, s=7.0, **low)
        south = min(south, y - 7)
    for x in (-8.5, 8.5):
        put(crypt_vault, (x, -104.4, 0), 0, (.85, 1, 1), e=10.0, w=10.0, n=2.4, s=0, spring=3.5, crown=LOW, foot=.3, corbel=True)
    for k in range(25):
        y = south + 3.5 + 7 * k
        if k < 2:
            for x in (-5.75, 5.75):
                put(crypt_floor, (x, y, 0), 0, (1.15, .7, 1))
        else:
            put(drain_floor, (0, y, 0), 180 * (k % 2))
    for x in (-5.75, 5.75):
        put(crypt_floor, (x, south - 1.5, 0), 0, (1.15, .3, 1))
    tombs(place, put)
    lamps(place, put, 3.0)


# ------------------------------------------------------------------------------------------------ houses of stone: tower, tombs, chapel

def side_wall(half, out, thick, high, holes, blinds=(), recess=0.0, end=0.0, surface="ashlar", deep=.22, level=0, inner="ashlar", dark="rubble"):
    """One side of a square house, looking to -y; its outer face stands at y = -out. holes and blinds are lines x, z of
    openings right through and of niches; the outer face may lie `recess` back and stop `end` before the corners."""
    y0, y1 = -out + recess, -out + thick
    middle = lambda hole: (hole[0][0] + hole[-1][0]) / 2
    for lines, y, side, reach in ((sorted([*holes, *blinds], key=middle), y0, -1, half - end), (sorted(holes, key=middle), y1, 1, half - thick)):
        cuts = [-reach] + [(a[-1][0] + b[0][0]) / 2 for a, b in zip(lines, lines[1:])] + [reach]
        for x0, x1, hole in zip(cuts, cuts[1:], lines or [None]):
            what = surface if side < 0 else inner
            if hole:
                pierced(what, x0, x1, 0, high, hole, y, side)
            else:
                face(what, *[(side * -x, y, z) for x, z in ((x0, 0), (x1, 0), (x1, high), (x0, high))])
    for hole in holes:
        reveal("stone_cut", hole, y0, y1)
        if hole[0][1] > .01:
            (a, z), (b, _) = hole[0], hole[-1]
            face("stone_cut", (a, y0, z), (b, y0, z), (b, y1, z), (a, y1, z))
    for hole in blinds:
        reveal("stone_cut", [*hole, hole[0]] if hole[0][1] > .01 else hole, y0, y0 + deep)
        face(dark, *[(x, y0 + deep, z) for x, z in hole[::-1]])


def arch_line(x, wide, sill, spring, sharp, steps):
    return [(x - wide / 2, sill), *((x + a, b) for a, b in pointed(wide, spring, steps, sharp)), (x + wide / 2, sill)]


def surround(hole, y, band=.24, thick=.12, level=0, surface="stone_cut", foot=True):
    """Dressed stones round an opening: wedges along its arch, long and short blocks up its sides."""
    if level > 1:
        return
    fine = level == 0
    ring_stones(surface, hole[1:-1], band, thick, y, edge=.01 if fine else 0)
    z0, z1 = hole[0][1], hole[1][1]
    n = max(1, round((z1 - z0) / .45)) if fine else 1
    for s, x in ((-1, hole[0][0]), (1, hole[-1][0])):
        for k in range(n):
            a, b = z0 + (z1 - z0) * k / n, z0 + (z1 - z0) * (k + 1) / n
            deep = band * (1.0 if k % 2 or n == 1 else .7)
            box(surface, (deep, thick, b - a - .008 * fine), (x + s * deep / 2, y, (a + b) / 2), edge=.01 if fine else 0, rounds=1)


def ring(surface, x, y, profile):
    """A moulding round a square house. profile: (out from the house, z), from the bottom up on the outer side."""
    skin(surface, [[(-x - o, -y - o, z), (x + o, -y - o, z), (x + o, y + o, z), (-x - o, y + o, z)] for o, z in profile], ring=True)


SIDES = (("S", 0, 0, 1), ("E", pi / 2, 1, 0), ("N", pi, 0, 1), ("W", -pi / 2, 1, 0))
TX, TY, WIDE = 5.5, 6.5, 1.3                # half the bell tower, the width of its corner buttresses


def strokes(surface, n, place, high=.42, level=0, turn=None):
    """An hour in upright strokes, in threes."""
    with placed(place, turn):
        wide = [k * .15 + (k // 3) * .13 for k in range(n)]
        for x in wide:
            box(surface, (.075, .09, high), (x - wide[-1] / 2, 0, 0), edge=.01 if level == 0 else 0, rounds=1)


@piece(tris=(33000, 6500, 700, 120))
def tower_storey(level, foot=False):
    """One storey of the bell tower with its four walls, 4.3 m: buttresses on the corners, the fields between them a hand
    deeper, a row of small arches and a string course on top. foot: the lowest one with its two doors."""
    fine, high = level == 0, 4.3
    steps = (6, 3, 2, 1)[level]
    if level == 3:
        block("ashlar", (-TX, -TY, 0), (TX, TY, high), leave="ud")
        for x, y, turn in ((0, -TY, 0), (0, TY, pi), (TX, 0, pi / 2), (-TX, 0, -pi / 2)) if not foot else ():
            with placed((x, y, 0), turned(0, 0, turn)):
                plate("ashlar", [(-.7, 1), (.7, 1), (.7, 2.6), (0, 3.5), (-.7, 2.6)], .02, (0, -.02, 0), X90, edge=0)
        return
    for side, turn, half, out in ((s, t, TY if e else TX, TX if e else TY) for s, t, e, _ in SIDES):
        with placed((0, 0, 0), turned(0, 0, turn)):
            field = half - WIDE
            holes, blinds = [], []
            if foot:
                x = {"N": -3.0, "W": 3.5}.get(side)
                if x is not None:
                    holes = [arch_line(x, 1.8, 0, 1.95, 1.0, steps)]
            else:
                holes = [arch_line(0, 1.4, 1.0, 2.35, .85, steps)]
                blinds = [arch_line(s * q, 1.05, 1.0, 2.35, 1.0, steps) for s in (-1, 1) for q in ((2.55,) if half < 6 else (2.3, 4.05))]
            side_wall(half, out, 1.0, high, holes, blinds if level < 2 else (), recess=.2, end=WIDE, level=level)
            for s in (-1, 1):                       # the two halves of buttresses on this side
                a, b = s * field, s * (half + .135)
                x0, x1 = sorted((a, b))
                face("ashlar", (x0, -out - .135, 0), (x1, -out - .135, 0), (x1, -out - .135, high), (x0, -out - .135, high))
                q = [(a, -out - .135, 0), (a, -out + .2, 0), (a, -out + .2, high), (a, -out - .135, high)]
                face("ashlar", *(q if s < 0 else q[::-1]))
                if level < 2 and not foot:
                    with placed(((a + b) / 2, -out - .16, 0)):
                        pointed_frame("stone_cut", .72, 1.55, .10, .07, (0, 0, .9), X90, sharp=1.0, steps=steps, edge=.01 if fine else 0, rounds=1)
                        if fine:
                            cog("stone_cut", 12, .20, .07, (0, 0, 2.62), X90, spokes=4)
            if level > 1:
                continue
            if foot:
                at_, free = -field, []
                for hole in holes:
                    free.append((at_, hole[0][0] - .3))
                    at_ = hole[-1][0] + .3
                for a, b in [*free, (at_, field)]:
                    strip("stone_cut", [(-out + .02, 0), (-out + .02, .62), (-out + .2, .78)], a, b)
            # The row of small arches under the string course.
            n = round(2 * field / .70)
            wide = 2 * field / n
            line = [(field, 3.95), (-field, 3.95)]
            for k in range(n):
                m = -field + wide * (k + .5)
                r = wide - .16
                line += [(m - wide / 2, 3.46), (m - r / 2, 3.46), *[(m + x, z) for x, z in low_arch(r, 3.52, .27, 3 if fine else 1)], (m + r / 2, 3.46)]
            line.append((field, 3.46))
            plate("stone_cut", line, .20, (0, -out + .1, 0), X90, edge=0)
            for hole in holes:
                if foot:
                    surround(hole, -out + .17, .30, level=level)
                    surround(hole, -out + 1.03, .30, level=level)
                    lantern((hole[0][0] + .9, -out + 1.28, 3.62), level)
                    strokes("stone_cut", 9, (0 if side == "N" else -1.2, -out + .18, 2.85), level=level)
                    continue
                surround(hole, -out + .17, .22, level=level)
                surround(hole, -out + 1.03, .22, level=level)
                if side in "NS":
                    lantern((0, -out + 1.28, 3.55), level)
                box("stone_cut", (2.0, .34, .16), (0, -out + .16, .93), edge=.012 if fine else 0, rounds=1)
                # The head of the window: a wheel over a bar. The opening of the plan ends below it.
                y, r = -out + .45, .40
                box("stone_cut", (1.4, .22, .13), (0, y, 2.265), edge=0)
                cog("stone_cut", 12, r, .16, (0, y, 2.86), X90, spokes=6, tooth=.075, edge=.01 if fine else 0)
                for s in (-1, 1):
                    plate("stone_cut", [(s * a, b) for a, b in ((.70, 2.30), (.70, 2.75), (.44, 2.72), (.36, 2.50), (.12, 2.30))][::s], .13, (0, y, 0), X90, edge=0)
            for hole in blinds:
                surround(hole, -out + .18, .15, .08, level=level)
                if fine:
                    x = (hole[0][0] + hole[-1][0]) / 2
                    box("stone_cut", (.10, .12, 1.5), (x, -out + .36, 1.75), edge=0)
                    cog("stone_cut", 8, .24, .10, (x, -out + .36, 2.68), X90, spokes=4)
    if level < 2:
        if foot:
            for _, turn, e, _ in SIDES:             # plinths of the buttresses
                half, out = (TY, TX) if e else (TX, TY)
                with placed((0, 0, 0), turned(0, 0, turn)):
                    for q in (-1, 1):
                        x0, x1 = sorted((q * (half - WIDE - .02), q * (half + .135)))
                        strip("stone_cut", [(-out + .02, 0), (-out - .135, 0), (-out - .135, .60), (-out - .135, .72)], x0, x1)
        ring("stone_cut", TX, TY, [(-.2, 3.95), (.15, 3.95), (.17, 4.0), (.28, 4.10), (.28, 4.18), (.14, 4.30), (-.2, 4.32)])
    else:
        ring("ashlar", TX, TY, [(-.2, 3.95), (.26, 4.05), (.14, 4.3), (-.2, 4.3)])


@piece(tris=(16000, 3500, 500, 60))
def tower_crown(level):
    """The parapet of the bell tower, 1.1 m high and a metre thick, on a table of corbels. 0 is the floor behind it."""
    fine, high = level == 0, 1.1
    o = .27
    if level == 3:
        return block("ashlar", (-TX, -TY, -.3), (TX, TY, high), leave="d")
    ring("ashlar", TX, TY, [(-.2, -.10), (o - .06, -.10), (o, -.04), (o, high - .22)] if level < 2 else [(0, -.3), (o, -.1), (o, high - .22)])
    # Coping, worn pale: it can be jumped.
    top = [(o, high - .24), (o + .10, high - .20), (o + .10, high - .12), (o + .02, high - .02), (-.5, high), (-.93, high - .02), (-1.02, high - .10), (-1.02, high - .20), (-1.0, high - .22)]
    ring("stone_cut", TX, TY, top if level < 2 else top[1::2])
    ring("ashlar", TX, TY, [(-1.0, high - .15), (-1.0, 0)])
    if level > 1:
        return
    for _, turn, e, _ in SIDES:
        half, out = (TY, TX) if e else (TX, TY)
        with placed((0, 0, 0), turned(0, 0, turn)):
            n = round(2 * half / (.62 if fine else 1.24))
            for k in range(n):
                x = -half + 2 * half * (k + .5) / n
                strip("stone_cut", [(-out + .15, -.62), (-out - .12, -.62), (-out - .16, -.50), (-out - o + .02, -.28), (-out - o + .02, -.10)], x - .13, x + .13)
            n = 2 * round(half / 1.35) + 1 if fine else 0
            for k in range(n):                      # panels with wheels
                x = -half + 2 * half * (k + .5) / n
                w, h = 2 * half / n - .28, .62
                if fine:
                    plate("stone_cut", [(x - w / 2, .10), (x + w / 2, .10), (x + w / 2, .10 + h), (x - w / 2, .10 + h)], .07, (0, -out - o - .02, 0), X90,
                          holes=[[(x - w / 2 + .09, .19), (x + w / 2 - .09, .19), (x + w / 2 - .09, .01 + h), (x - w / 2 + .09, .01 + h)]], edge=0)
                cog("stone_cut", 12 if fine else 8, .17, .08, (x, -out - o - .02, .41), X90, spokes=4 if fine else 0, tooth=.045)
            for x in (-half * .5, half * .5):       # spouts
                strip("stone_cut", [(-out - o, -.02), (-out - 1.05, .10), (-out - 1.08, .20), (-out - 1.0, .26), (-out - o, .24)], x - .13, x + .13)


BEAM = 4.78                                 # middle of the oak beams under the tower's roof, over its top floor


@piece(tris=(16500, 3000, 500, 60))
def bell_frame(level):
    """Four posts on the corners of the parapet, a wide pointed arch of oak on every side, the beams that carry the bell.
    0 is the floor of the tower's top."""
    fine = level == 0
    e = .014 if fine else 0
    px, py, foot, plate_ = TX - .5, TY - .5, 1.08, BEAM
    for x in (-px, px):
        for y in (-py, py):
            if level < 2:
                box("ashlar", (1.0, 1.0, 1.0), (x, y, foot + .5), edge=.03 * fine, rounds=1)
                lathe("stone_cut", [(.76, foot + .96), (.79, foot + 1.02), (.79, foot + 1.10), (.42, foot + 1.32)], (x, y, 0), turned(0, 0, pi / 4), sides=4)
                box("iron_forged", (.56, .56, .10), (x, y, foot + 1.42), edge=0)
            beam("oak_dark", (x, y, foot), (x, y, plate_), .50 if level < 3 else .8, edge=e)
    if level == 3:
        return block("oak_dark", (-px - .3, -py - .3, plate_ - .3), (px + .3, py + .3, plate_ + .2))
    for s in (-1, 1):
        beam("oak_dark", (-px - .5, s * py, plate_), (px + .5, s * py, plate_), .46, .46, edge=e)
        beam("oak_dark", (s * px, -py - .5, plate_ - .08), (s * px, py + .5, plate_ - .08), .44, .44, edge=e)
    steps = (8, 4, 2)[level]
    for turn, half, out in ((0, px, py), (pi, px, py), (pi / 2, py, px), (-pi / 2, py, px)):
        with placed((0, 0, 0), turned(0, 0, turn)):
            arch = [(x, -out, z) for x, z in low_arch(2 * half - .4, 2.15, plate_ - .46 - 2.15, steps)]
            rib("oak_dark", arch, [(.15, .30), (-.15, .30), (-.15, 0), (-.09, -.06), (.09, -.06), (.15, 0)])
            if level > 1:
                continue
            for s in (-1, 1):
                for q in (.62, .42, .24):           # struts between arch and beam
                    x = s * half * q
                    z = min((abs(a - x), b) for a, _, b in arch)[1]
                    beam("oak_dark", (x, -out, z + .1), (x, -out, plate_ - .1), .16, .18, edge=0)
                if fine:
                    for z in (2.4, 2.75):
                        bolt((s * (half - .02), -out - .25, z), X90, .07)
                    for z in (plate_ - .1, plate_ + .1):
                        bolt((s * (half - .1), -out - .24, z), X90, .07)
    # Two girders across carry the bearings of the bell.
    gy = 1.75
    for y in (-gy, gy):
        beam("oak_dark", (-px - .3, y, plate_ + .46), (px + .3, y, plate_ + .46), .42, .50, edge=e)
        if level < 2:
            box("iron_forged", (.44, .46, .10), (0, y, plate_ + .19), edge=0)
            box("iron_forged", (.34, .34, .40), (0, y, plate_ + .06), edge=e)
            for s in (-1, 1):
                box("iron_forged", (.10, .47, .62), (s * .30, y, plate_ + .42), edge=0)
                beam("oak_dark", (s * (px - .2), y, plate_ - .9), (s * (px - 1.5), y, plate_ + .3), .20, .22, edge=0)
                beam("oak_dark", (s * px, y, plate_ - .1), (s * px, y, plate_ - 1.15), .24, .24, edge=e)


@piece(tris=(16000, 3500, 500, 60))
def great_bell(level):
    """The bell with its beam and wheel. 0 is the floor below it; its mouth hangs over the heads of people."""
    fine = level == 0
    z = 2.22
    out = [(1.27, 0), (1.32, .05), (1.30, .13), (1.19, .28), (1.21, .31), (1.21, .35), (1.16, .37), (1.02, .62), (.92, .95), (.86, 1.25), (.83, 1.46), (.85, 1.48), (.85, 1.53), (.82, 1.55),
           (.81, 1.66), (.83, 1.68), (.83, 1.72), (.79, 1.74), (.72, 1.90), (.55, 2.03), (.30, 2.09), (0, 2.11)]
    inner = [(0, 1.92), (.55, 1.86), (.72, 1.5), (.82, .95), (1.05, .35), (1.27, 0)]
    lathe("bronze", [(r, z + q) for r, q in inner + (out[1:] if fine else out[1::3] + [out[-1]] if level < 3 else [out[1], out[-1]])][1 if level < 3 else 5:], sides=(56, 28, 14, 7)[level])
    axis = BEAM + .06
    if level == 3:
        return
    for a in range(4 if level < 2 else 0):          # the crown it hangs by
        q = a * pi / 2 + pi / 4
        path = [(.34 * math.cos(q), .34 * math.sin(q), z + 2.0), (.42 * math.cos(q), .42 * math.sin(q), z + 2.2), (.26 * math.cos(q), .26 * math.sin(q), z + 2.42), (.05 * math.cos(q), .05 * math.sin(q), z + 2.42)]
        sweep("bronze", path, circle(.07, 8 if fine else 5))
    beam("oak_dark", (0, -1.52, axis), (0, 1.52, axis), .52, .52, edge=.02 if fine else 0)
    if level > 1:
        return
    rod("iron_forged", (0, -1.95, axis), (0, 1.95, axis), .08, sides=12, edge=0)
    for y in (-.62, .62):
        box("iron_forged", (.60, .10, .60), (0, y, axis), edge=0)
        for s in (-1, 1):
            beam("iron_forged", (s * .28, y, axis - .2), (s * .24, y * .45, z + 1.98), .08, .03, edge=0)
    # The clapper, and a ring of strokes on the bell: twelve hours.
    rod("iron_forged", (0, 0, z + 1.9), (0, 0, z + .3), .05, sides=8, edge=0)
    lathe("iron_forged", [(0, z - .12), (.07, z - .08), (.07, z + .12), (.19, z + .26), (.19, z + .42), (.06, z + .62)], sides=14 if fine else 7)
    for k in range(12):
        a = k * pi / 6
        with placed((0, 0, z + 1.12), turned(0, 0, a)):
            for q in range(3 if k == 0 else 2 if k % 3 == 0 else 1):
                box("bronze", (.05, .05, .24), (.892, (q - .5) * .10, 0), turned(0, -.12, 0), edge=0)
    # The wheel the rope runs over.
    cog("oak_dark", 40 if fine else 20, 1.42, .13, (0, 1.30, axis), X90, spokes=8, tooth=.07, edge=.008 if fine else 0)
    for s in (-1, 1):
        lathe("iron_forged", [(.36, .0), (.36, .03), (0, .04)], (0, 1.30 + s * .07, axis), X90 if s < 0 else turned(-pi / 2), sides=16)
    rod("rope", (1.49, 1.30, axis), (1.49, 1.30, 2.05), .025, sides=6, edge=0)
    # The hammer of the clock.
    beam("iron_forged", (-1.9, -.2, 4.4), (-1.52, 0, z + .55), .07, .05, edge=0)
    rod("iron_forged", (-1.70, 0, z + .42), (-1.36, 0, z + .36), .13, sides=12)
    beam("iron_forged", (-1.9, -.2, 4.4), (-1.9, -1.75, 5.3), .06, .04, edge=0)


ROOF = [(6.05, 7.05, 4.80), (4.65, 5.42, 5.72), (3.72, 4.33, 7.05), (2.80, 3.25, 9.0), (1.85, 2.15, 11.0), (.90, 1.02, 13.0), (.15, .15, 14.6)]
TORN = {(0, 2, 6), (0, 2, 7), (0, 3, 6), (0, 3, 7), (0, 1, 7), (1, 1, 0), (1, 2, 0), (1, 2, 1), (1, 3, 0), (1, 1, 1), (2, 3, 3), (2, 3, 4), (2, 2, 3)}     # side, course, place: slates that are gone
BARE = {(0, 2, 7), (0, 3, 7), (0, 2, 6), (1, 2, 0), (1, 3, 0), (2, 3, 3)}                                     # and boards with them


@piece(tris=(16000, 3000, 500, 60))
def tower_roof(level):
    """The pointed slate roof over the bell, to be stood on the frame; its boards and rafters are seen from below, and
    from outside where the slates are gone."""
    fine = level == 0
    square = lambda x, y, z: [(-x, -y, z), (x, -y, z), (x, y, z), (-x, y, z)]
    line = ROOF if level < 2 else ROOF[::2]
    for k in range(4):                              # each side by itself, so that its slates run level
        rows = [[square(*r)[k], square(*r)[(k + 1) % 4]] for r in line]
        if level > 1:
            skin("slate_laid", rows)
            if level == 2:
                skin("oak_dark", [[(x * .985, y * .985, z - .16) for x, y, z in row[::-1]] for row in rows])
            continue
        for c, (low, up) in enumerate(zip(rows, rows[1:])):
            gone = [{q for a, b, q in store if (a, b) == (k, c)} for store in (TORN, BARE)]
            for what, away, sink in (("slate_laid", gone[0], 0), ("oak_dark", gone[1], .07), ("oak_dark", gone[1], .16)):
                start = 0
                for q in range(9):
                    if q == 8 or q in away:
                        if q > start:
                            spot = lambda row, t: tuple(V(row[0]).lerp(V(row[1]), t) * 1.0 - V((0, 0, sink)))
                            # A torn edge is not cut straight.
                            jag = lambda t, n: t + ((.028 if n % 2 else -.02) if 0 < t < 1 and away else 0)
                            four = [spot(low, jag(start / 8, c + start)), spot(low, jag(q / 8, c + q)), spot(up, jag(q / 8, c + q + 1)), spot(up, jag(start / 8, c + start + 1))]
                            face(what, *(four if sink < .1 else four[::-1]))
                        start = q + 1
    if level == 3:
        return
    x, y, z = ROOF[0]
    skin("oak_dark", [square(x, y, z - .16), square(x + .02, y + .02, z - .16), square(x + .02, y + .02, z)], ring=True)
    if level > 1:
        return
    for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
        bare = 2 if (sx, sy) == (1, -1) else None
        path = [V((sx * a, sy * b, c + .02)) for a, b, c in ROOF]
        for piece_ in ([path] if bare is None else [path[:2], path[4:]]):
            rib("slate", piece_, [(.11, 0), (.07, .09), (-.07, .09), (-.11, 0)][::-1])
        rib("oak_dark", [p - V((sx * .12, sy * .12, .24)) for p in path[:-1]], [(.09, .1), (-.09, .1), (-.09, -.1), (.09, -.1)])
    for k in range(4):
        turn = k * pi / 2
        for q in (-.72, -.48, -.24, 0, .24, .48, .72) if fine else (-.5, 0, .5):
            path = []
            for a, b, c in ROOF[:-1]:
                w, d = (b, a) if k % 2 else (a, b)
                path.append((q * w, -d + .14, c - .27))
            with placed((0, 0, 0), turned(0, 0, turn)):
                for p, r in zip(path, path[1:]):
                    beam("oak_dark", p, r, .13, .15, edge=0)
    for a, b, c in ROOF[2:4]:                     # collars
        for s in (-1, 1):
            beam("oak_dark", (-a + .2, s * (b - .35), c - .40), (a - .2, s * (b - .35), c - .40), .18, .22, edge=0)
            beam("oak_dark", (s * (a - .35), -b + .2, c - .40), (s * (a - .35), b - .2, c - .40), .18, .22, edge=0)
    lathe("bronze", [(.30, 14.25), (.32, 14.35), (.16, 14.6), (.07, 14.8), (.13, 14.9), (.13, 14.97), (.05, 15.07), (.04, 16.25), (0, 16.45)], sides=16 if fine else 8)
    cog("bronze", 12, .40, .07, (0, 0, 15.6), X90, spokes=4, tooth=.11, edge=.006 if fine else 0)


@piece(tris=(9000, 2200, 400, 60))
def dial_gable(level):
    """A gable of oak in the tower's roof with the clock's face, 3.3 m wide. Looks to -y; 0 is under its middle, on the frame's beam."""
    fine = level == 0
    w, sill, eave, top, back = 2.15, .10, 2.25, 5.2, 4.6
    front = [(-w, sill), (w, sill), (w, eave), (0, top - .12), (-w, eave)]
    plate("oak_dark", front, .14, (0, .07, 0), X90, edge=0)
    for s in (-1, 1):
        q = [(s * w, 0, sill), (s * w, back, sill), (s * w, back, eave), (s * w, 0, eave)]
        face("oak_dark", *(q if s > 0 else q[::-1]))
        ex, ez = w + .42, eave - .55
        rows = [[(s * ex, -.38, ez), (s * ex, back, ez)], [(s * ex * .55, -.38, ez + (top - ez) * .41), (s * ex * .55, back, ez + (top - ez) * .41)], [(0, -.38, top), (0, back, top)]]
        skin("slate_laid", rows if s > 0 else [r[::-1] for r in rows])
        under = [[(x, y, z - .13) for x, y, z in r] for r in rows]
        skin("oak_dark", [r[::-1] for r in under] if s > 0 else under)
        if level < 2:                               # barge boards
            for a, b in zip(rows, rows[1:]):
                beam("oak_dark", V(a[0]) + V((0, 0, -.16)), V(b[0]) + V((0, 0, -.16)), .09, .34, edge=0)
            beam("oak_dark", (s * (w - .1), -.06, sill), (s * (w - .1), -.06, eave), .24, .20, edge=.012 * fine)
            beam("oak_dark", (s * 1.75, -.30, ez + .55), (s * w, -.02, ez - .35), .12, edge=0)
    with placed((0, -.02, 2.28), X90):
        n = (64, 32, 16, 8)[level]
        lathe("slate", [(1.55, 0), (1.55, .07), (0, .07)], sides=n)
        if level < 3:
            lathe("bronze", [(1.68, -.02), (1.68, .13), (1.55, .16), (1.50, .07)], sides=n)
            dial(1.47, min(level, 2), (0, 0, .07), raised="bronze", thick=.05)
    if level < 2:
        beam("oak_dark", (-w - .1, -.08, sill + .12), (w + .1, -.08, sill + .12), .26, .26, edge=.012 * fine)
        lathe("bronze", [(.10, top - .1), (.12, top + .02), (.05, top + .12), (.03, top + .55), (0, top + .7)], (0, -.36, 0), sides=10 if fine else 6)


@piece(tris=(2600, 700, 120, 12))
def tower_stair(level):
    """Fourteen steps of oak, 1.8 m wide, up 4.3 m to the north, boarded in at the sides. 0 is the middle of the lowest edge."""
    n, wide, high, tread = 14, .9, 4.3, .5
    rise = high / n
    long = n * tread
    if level == 3:
        for q in ([(wide, 0, 0), (wide, long, 0), (wide, long, high)], [(-wide, long, 0), (-wide, 0, 0), (-wide, long, high)]):
            face("oak_dark", *q)
        face("oak_dark", (-wide, 0, 0), (wide, 0, 0), (wide, long, high), (-wide, long, high))
        return face("oak_dark", (wide, long, 0), (-wide, long, 0), (-wide, long, high), (wide, long, high))
    for k in range(n):
        y, z = k * tread, (k + 1) * rise
        if level < 2:
            box("oak", (2 * wide + .04, tread + .05, .07), (0, y + tread / 2 - .025, z - .035), edge=.010 if level == 0 else 0, rounds=1, grain=0)
            face("oak_dark", (-wide, y + .02, z - rise), (wide, y + .02, z - rise), (wide, y + .02, z - .06), (-wide, y + .02, z - .06))
            if level == 0:
                box("iron_forged", (2 * wide - .1, .05, .012), (0, y + .02, z + .002), edge=0)
        else:
            block("oak_dark", (-wide, y, z - rise), (wide, y + tread, z), leave="dnew")
        for s in (-1, 1):
            x = s * (wide - .02 - (.012 if level == 0 and k % 2 else 0))
            q = [(x, y, 0), (x, y + tread, 0), (x, y + tread, z), (x, y, z)]
            face("oak_dark", *(q if s > 0 else q[::-1]))
    face("oak_dark", (wide, long, 0), (-wide, long, 0), (-wide, long, high), (wide, long, high))
    if level < 2:
        for s in (-1, 1):
            x = s * (wide + .02)
            beam("oak_dark", (x, .35, .05), (x, long - .05, high - .32), .08, .30, edge=0)
            for y in (2.4, 4.7, long - .1):
                beam("oak_dark", (x, y, 0), (x, y, y / long * high - .15), .10, .14, edge=.008 if level == 0 else 0)


@piece(tris=(4200, 1000, 160, 12))
def tower_floor(level, hole=0.5):
    """A floor of the bell tower, 9 x 11 m between the walls, its top at 0: planks on beams, open over the stairs.
    hole: the west edge of the opening, from the middle; it is 1.8 m wide and runs from 3.3 m south to 3.7 m north."""
    x0, x1, y0, y1 = hole, hole + 1.8, -3.3, 3.7
    w, d = 4.5, 5.5
    parts_ = [(-w, x0, y0, y1), (x1, w, y0, y1), (-w, w, -d, y0), (-w, w, y1, d)]
    if level == 3:
        for a, b, c, e in parts_:
            face("oak_dark", *sorted_quad(a, b, c, e, 0))
        return
    n = (24, 1, 1)[level]
    for k in range(n):
        ya, yb = -d + 2 * d * k / n, -d + 2 * d * (k + 1) / n
        if n == 1:
            for a, b, c, e in parts_:
                block("oak", (a, c, -.07), (b, e, 0), leave="nsew")
            break
        cuts = [(-w, w)] if yb <= y0 + .06 or ya >= y1 - .06 else [(-w, x0), (x1, w)]
        for a, b in cuts:
            if b - a > .05:
                box("oak", (b - a, yb - ya - .012, .07), ((a + b) / 2, (ya + yb) / 2, -.035 + dice().uniform(-.004, .002)), edge=.008, rounds=1, grain=0)
    e = .012 if level == 0 else 0
    for y in (-4.9, -3.42, -1.7, 0, 1.75, 3.82, 5.0) if level < 2 else (-3.42, 0, 3.82):
        for a, b in [(-w, w)] if y < y0 or y > y1 else [(-w, x0), (x1, w)]:
            if b - a > .3:
                beam("oak_dark", (a, y, -.24), (b, y, -.24), .24, .34 if level < 2 else .3, edge=e)
                if level == 0:
                    for q in (a, b):
                        if abs(q) == w:
                            box("stone_cut", (.42, .32, .20), (q * .955, y, -.51), edge=.02, rounds=1)
    for x in (x0 - .09, x1 + .09):                  # the timbers along the opening
        if abs(x) < w - .05:
            beam("oak_dark", (x, y0 - .1, -.19), (x, y1 + .1, -.19), .18, .38, edge=e)
    for x in (-2.9, 3.0) if level == 0 else ():     # floor joists
        if x1 + .2 < x or x < x0 - .2:
            beam("oak_dark", (x, -d, -.13), (x, d, -.13), .16, .14, edge=0)


@piece(tris=(1700, 380, 70, 12))
def churchyard_wall(level):
    """5 m of the wall round a yard, 1.9 m high: stretched to 1.6 and 2.2. Half a metre of rubble, a foot and a pitched coping
    of ashlar, a flat buttress on its first end. Its outer side looks to -y."""
    fine, h = level == 0, 1.9
    if level == 3:
        return block("rubble", (-2.5, -.25, 0), (2.5, .25, h - .06), leave="d")
    block("rubble", (-2.5, -.25, 0), (2.5, .25, h - .24), leave="ud")
    for s in (-1, 1):
        with placed((0, 0, 0), turned(0, 0, 0 if s < 0 else pi)):
            strip("ashlar", [(-.25 - .09, 0), (-.25 - .09, .34), (-.25, .46)], -2.5, 2.5, ends=False)
    if level < 2:
        box("ashlar", (.62, .74, h - .20), (-2.5 + .31, 0, (h - .20) / 2), edge=.015 * fine)
    n = (6, 1, 1)[level]
    for k in range(n):
        a, b = -2.5 + 5 * k / n, -2.5 + 5 * (k + 1) / n
        plate("ashlar", [(-.36, 0), (.36, 0), (.36, .08), (.09, .26), (-.09, .26), (-.36, .08)], b - a - .01 * fine, ((a + b) / 2, 0, h - .26), turned(0, 0, pi / 2) @ X90, edge=.014 * fine, rounds=1)


@piece(tris=(3000, 700, 120, 20))
def churchyard_pillar(level):
    """A pillar beside a gate, 80 cm square, with a small dial towards the road and a stone gear on its cap."""
    fine = level == 0
    e = .02 * fine
    if level == 3:
        return block("ashlar", (-.38, -.38, 0), (.38, .38, 2.9), leave="d")
    box("ashlar", (.76, .76, .40), (0, 0, .20), edge=e)
    block("ashlar", (-.33, -.33, .4), (.33, .33, 2.46), leave="ud")
    if level < 2:
        ring("ashlar", .33, .33, [(0, 2.28), (.06, 2.34), (.06, 2.40), (0, 2.46)])
        for turn in (0, pi):
            with placed((0, 0, 0), turned(0, 0, turn)):
                pointed_frame("stone_cut", .42, 1.02, .07, .05, (0, -.335, .62), X90, sharp=1.0, steps=4 if fine else 1, edge=0)
                dial(.17, 0 if fine else 2, (0, -.33, 1.66), X90, raised="stone_cut", thick=.03, strokes=False)
    skin("ashlar", [[(-r, -r, z), (r, -r, z), (r, r, z), (-r, r, z)] for r, z in ((.33, 2.44), (.50, 2.50), (.50, 2.60), (.13, 2.98), (.10, 3.02), (0, 3.02))], ring=True)
    if level < 2:
        cog("stone_cut", 12, .24, .14, (0, 0, 3.27), X90, spokes=4 if fine else 0, tooth=.065, edge=.01 * fine)


@piece(tris=(1500, 380, 80, 12))
def stone_stack(level):
    """Dressed stones that were brought for the tower and never laid: 3 x 0.8 x 1.2 m, pale on top."""
    if level == 3:
        return block("stone_cut", (-1.5, -.4, 0), (1.5, .4, 1.2), leave="d")
    rows = (((-1.46, -.62, .0), (-.58, .34, .02), (.38, 1.46, -.02)), ((-1.42, -.30, .02), (-.26, .72, -.02), (.76, 1.44, .02)), ((-1.45, -.72, -.02), (-.68, .52, .01), (.56, 1.42, -.01)))
    block("stone_cut", (-1.4, -.33, 0), (1.4, .33, 1.17), leave="d")
    z = 0
    for k, (row, high) in enumerate(zip(rows, (.44, .40, .36))):
        for a, b, off in row if level < 2 else ((row[0][0], row[-1][1], 0),):
            box("stone_cut", (b - a - .015, .76 + (.02 if k == 0 else 0), high - .012), ((a + b) / 2, off, z + high / 2), edge=.022 if level == 0 else 0, rounds=2)
        z += high
    if level == 0:                                  # one is a carved piece of a window, one has its lifting iron
        cog("stone_cut", 12, .26, .06, (-.18, -.40, .62), X90, spokes=6, tooth=.06)
        sweep("iron_forged", [(.95 + .10 * math.cos(a), 0, 1.20 + .13 * math.sin(a)) for a in (pi * i / 6 for i in range(7))], circle(.018, 6))


def churchyard(place, put):
    """The wall round a yard, with pillars at its gates."""
    for one in place.things:
        if one["what"] != "wall" or one["thick"] != .5 or "side" not in one:
            continue
        x0, y0, x1, y1 = one["at"]
        along = abs(x1 - x0) > abs(y1 - y0)
        start, end, middle = (x0, x1, y0) if along else (y0, y1, x0)
        spot = (lambda s: (s, middle, 0)) if along else (lambda s: (middle, s, 0))
        turn, high = FACING[one["side"]], one["high"]
        cuts = [start]
        for where, wide, *_ in one["gaps"]:
            cuts += [where - wide / 2, where + wide / 2]
            for s in (-1, 1):
                put(churchyard_pillar, spot(where + s * (wide / 2 + .26)), turn)
        cuts.append(end)
        for a, b in zip(cuts[::2], cuts[1::2]):
            n = max(1, round((b - a) / 5))
            for k in range(n):
                put(churchyard_wall, spot(a + (b - a) * (k + .5) / n), turn, ((b - a) / n / 5, 1, high / 1.9))


@dresses("bell_tower")
def bell_tower(place, put):
    churchyard(place, put)
    home = next(one["room"] for one in place.things if one["what"] == "wall" and one["thick"] == 1.0)
    x, y = (home[0] + home[2]) / 2, (home[1] + home[3]) / 2
    put(tower_storey, (x, y, 0), foot=True)
    for one in place.things:
        if one["what"] == "wall" and one["thick"] == 1.0 and one["side"] == "N" and one["y"]:
            if one["high"] > 2:
                put(tower_storey, (x, y, one["y"]))
            else:
                top = one["y"]
        elif one["what"] == "slab" and one["kind"] == "floor":
            put(tower_floor, (x, y, one["at"][5]), hole=one["hole"][0] - x)
        elif one["what"] == "stairs":
            put(tower_stair, (*one["at"], one["y"]))
        elif one["what"] == "cover":
            put(stone_stack, (*one["at"], 0), 0 if one["long"] > 0 else 90, (abs(one["long"]) / 3, 1, 1))
    put(tower_crown, (x, y, top))
    for part in (bell_frame, great_bell, tower_roof):
        put(part, (x, y, top))
    for s in (-1, 1):
        put(dial_gable, (x + s * 5.6, y, top + BEAM), 90 * s)
    stairheads(place, put)


# ------------------------------------------------------------------------------------------------ the graveyard

def gravestone(level, outline):
    if level == 3:
        return block("stone_cut", (-.46, -.10, 0), (.46, .10, 1.05), leave="d")
    e = .014 if level == 0 else 0
    if level < 2:
        box("stone_cut", (1.12, .44, .15), (0, 0, .065), edge=e, rounds=1)
    plate("stone_cut", outline, .22, (0, 0, 0), X90, edge=e * 1.3, rounds=2)


@piece(tris=(1300, 350, 70, 12))
def grave_dial(level):
    """Half a dial: the hours that were left to him."""
    n = (10, 6, 3, 1)[level]
    gravestone(level, [(-.48, 0), (.48, 0), *[(.50 * math.cos(a), .60 + .50 * math.sin(a)) for a in (pi * k / (2 * n) for k in range(2 * n + 1))]])
    if level < 2:
        for y in (-.12,):
            for k in range(7):
                a = pi * k / 6
                box("stone_cut", (.13, .035, .05), (.375 * math.cos(a), y, .60 + .375 * math.sin(a)), turned(0, -a, 0), edge=0)
            lathe("stone_cut", [(.10, 0), (.08, .035), (0, .04)], (0, y + .01, .60), X90, sides=12 if level == 0 else 6)
            beam("stone_cut", (0, y - .01, .60), (.27 * math.cos(2.2), y - .01, .60 + .27 * math.sin(2.2)), .04, .03, edge=0)
            box("stone_cut", (.62, .04, .035), (0, y, .40), edge=0)
            box("stone_cut", (.44, .04, .03), (0, y, .31), edge=0)


@piece(tris=(1300, 350, 70, 12))
def grave_pointed(level):
    steps = (7, 4, 2, 1)[level]
    gravestone(level, [(-.47, 0), (.47, 0), *[(x, z) for x, z in low_arch(.94, .56, .66, steps)][::-1]])
    if level == 0:
        pointed_frame("stone_cut", .60, .42, .055, .05, (0, -.12, .20), X90, sharp=.8, steps=steps, edge=0)
    if level < 2:
        cog("stone_cut", 12 if level == 0 else 8, .15, .06, (0, -.12, .66), X90, spokes=4 if level == 0 else 0, tooth=.045)
        for z in (.44, .36, .28):
            box("stone_cut", (.40, .035, .03), (0, -.115, z), edge=0)


@piece(tris=(1300, 350, 70, 12))
def grave_cross(level):
    """Two hands of a clock as a cross in its ring."""
    if level == 3:
        return gravestone(3, [])
    fine = level == 0
    e = .012 * fine
    z, r = .66, .44
    n = (20, 12, 3)[level]
    if level < 2:
        box("stone_cut", (1.10, .44, .15), (0, 0, .065), edge=e, rounds=1)
        box("stone_cut", (.80, .32, .16), (0, 0, .20), edge=e, rounds=1)
    if level == 2:
        lathe("stone_cut", [(r, -.08), (r, .08), (0, .08)], (0, 0, z), X90, sides=7)
    else:
        lathe("stone_cut", [(r - .13, -.08), (r, -.08), (r, .08), (r - .13, .08), (r - .13, -.08)], (0, 0, z), X90, sides=n, edge=e)
    if level < 2:
        for turn in (X90, turned(0, 0, pi) @ X90):
            lathe("stone_cut", [(r - .1, .045), (0, .045)], (0, 0, z), turn, sides=n)
    plate("stone_cut", [(-.09, .1), (.09, .1), (.07, .84), (.17, .90), (0, 1.22), (-.17, .90), (-.07, .84)], .21, (0, 0, 0), X90, edge=e)       # the long hand
    plate("stone_cut", [(-.60, z), (-.40, z - .13), (-.36, z - .07), (.36, z - .07), (.46, z - .10), (.46, z + .10), (.36, z + .07), (-.36, z + .07), (-.40, z + .13)], .20, (0, 0, 0), X90, edge=e)
    if level < 2:
        lathe("stone_cut", [(.12, -.13), (.12, .13), (.05, .15), (0, .15)], (0, 0, z), X90, sides=12 if fine else 6, edge=0)


@piece(tris=(1300, 350, 70, 12))
def grave_broken(level):
    gravestone(level, [(-.47, 0), (.47, 0), (.47, .66), (.40, .80), (.33, .955), (.22, .975), (.12, 1.06), (.02, 1.03), (-.08, 1.12), (-.26, 1.10), (-.38, 1.13), (-.47, 1.08)])
    if level < 2:
        lathe("stone_cut", [(.30, 0), (.30, .035), (.25, .035), (.25, 0)], (-.06, -.11, .66), X90, sides=20 if level == 0 else 10)
        beam("stone_cut", (-.06, -.13, .66), (-.10, -.13, .90), .045, .03, edge=0)
        for z in (.30, .23):
            box("stone_cut", (.5, .035, .03), (-.05, -.115, z), edge=0)
        plate("stone_cut", [(0, 0), (.42, .05), (.36, .24), (.10, .30), (-.05, .16)], .10, (.02, -.62, .04), turned(.04, .03, .5), edge=.012 if level == 0 else 0)


@piece(tris=(700, 140, 24, 2))
def grave_path(level):
    """5 m of a cobbled path, 2.6 m wide, between edging stones."""
    face("cobble", (-2.5, -1.2, .03), (2.5, -1.2, .03), (2.5, 1.2, .03), (-2.5, 1.2, .03))
    n = (7, 1)[min(level, 1)]
    for s in (-1, 1) if level < 3 else ():
        for k in range(n):
            a, b = -2.5 + 5 * k / n, -2.5 + 5 * (k + 1) / n
            if level < 2:
                box("ashlar", (b - a - .015, .2, .12), ((a + b) / 2, s * 1.2, .015), edge=.02 if level == 0 else 0, rounds=1)
            else:
                face("ashlar", *sorted_quad(a, b, s * 1.1, s * 1.3, .07))


def stone_house(level, x, y, high, top, doors, lancets, thick=.7, dial_=0.0, dial_at=0.0, courses=16, ribs=3, timber=False):
    """A house of ashlar under a pitched stone roof, its ridge north to south, its gables coped. x, y: half its size.
    doors: {side: (where, wide, tall)}; lancets: {side: [where ...]} blind windows above a person's height."""
    fine = level == 0
    steps = (6, 3, 2, 1)[level]
    slope = lambda z: x * (top - z) / (top - high)         # half the width of the gable at a height
    over = .34
    if level == 3:
        block("ashlar", (-x, -y, 0), (x, y, high), leave="ud")
        for s in (-1, 1):
            q = [(s * (x + over), -y, high - over * (top - high) / x), (s * (x + over), y, high - over * (top - high) / x), (0, y, top), (0, -y, top)]
            face("slate_laid", *(q if s > 0 else q[::-1]))
            q = [(-x, s * y, high), (x, s * y, high), (0, s * y, top)]
            face("ashlar", *(q if s < 0 else q[::-1]))
        return
    for side, turn, e, _ in SIDES:
        half, out = (y, x) if e else (x, y)
        with placed((0, 0, 0), turned(0, 0, turn)):
            holes, sills = [], []
            if side in doors:
                where, wide, tall = doors[side]
                spring = max(1.95, tall - wide * .8)
                holes = [arch_line(where, wide, 0, spring, .8, steps)]
            for where in lancets.get(side, ()):
                sills.append(arch_line(where, .9, 2.45, high - 1.35, 1.0, steps))
            side_wall(half, out, thick, high, holes, sills if level < 2 else (), level=level, dark="slate", deep=.25)
            if level < 2:
                pieces, at_ = [], -half - .1
                for hole in holes:
                    pieces.append((at_, hole[0][0] - .32))
                    at_ = hole[-1][0] + .32
                for a, b in [*pieces, (at_, half + .1)]:
                    strip("stone_cut", [(-out - .12, 0), (-out - .12, .52), (-out, .68)], a, b)
                for s in (-1, 1):                   # flat buttresses on the corners
                    a, b = sorted((s * (half + .13), s * (half - .75)))
                    block("ashlar", (a, -out - .13, 0), (b, -out, high - .42), leave="nd")
                    if fine:
                        strip("stone_cut", [(-out - .2, high - .46), (-out - .2, high - .38), (-out, high - .12)], a - .04, b + .04)
                for hole in holes:
                    wide = hole[-1][0] - hole[0][0]
                    surround(hole, -out - .05, .32, .16, level=level)
                    surround(hole, -out + thick + .02, .28, .10, level=level)
                    middle = (hole[0][0] + hole[-1][0]) / 2
                    lantern((middle, -out + thick + .28, min(high - .3, max(z for _, z in hole) + .1)), level)
                    if fine:                        # a second, thin order outside
                        line = outward(hole[1:-1], .40)
                        rib("ashlar", [(a, -out - .06, b) for a, b in line], [(.10, .05), (-.10, .05), (-.10, -.03), (.10, -.03)])
                for hole in sills:
                    surround(hole, -out - .02, .16, .08, level=level)
                    middle = (hole[0][0] + hole[-1][0]) / 2
                    box("stone_cut", (1.3, .22, .12), (middle, -out - .04, 2.40), edge=.01 * fine)
                    if fine:
                        box("stone_cut", (.09, .10, high - 1.35 - 2.45 + .35), (middle, -out + .17, (2.45 + high - 1.0) / 2), edge=0)
                        cog("stone_cut", 8, .19, .09, (middle, -out + .17, high - .98), X90, spokes=4)
                        for z in (2.85, 3.25, 3.65):
                            if z < high - 1.2:
                                box("iron_forged", (.9, .03, .03), (middle, -out + .20, z), edge=0)
            if e:
                continue
            # The gable.
            face("ashlar", (-x, -y, high), (x, -y, high), (0, -y, top))
            inner = slope(high) - thick
            face("ashlar", (inner, -y + thick, high), (-inner, -y + thick, high), (0, -y + thick, top - .5))
            if level < 2:
                strip("stone_cut", [(-y, high - .10), (-y - .11, high), (-y - .11, high + .09), (-y, high + .16)], -x - .1, x + .1)
            for s in (-1, 1):                       # coping of the gable, with a kneeler at its foot
                a, b = V((s * (x + .30), -y + .16, high - .16)), V((0, -y + .16, top + .16))
                n = (max(4, round((b - a).length / .9)), 1, 1)[level]
                for k in range(n):
                    p, q = a + (b - a) * k / n, a + (b - a) * (k + 1) / n
                    d = (b - a).normalized() * .006 * fine
                    beam("stone_cut", p + d, q - d, .62, .26, roll=0, edge=.016 * fine, rounds=1) if level < 2 else beam("stone_cut", p, q, .5, .24, edge=0)
                if level < 2:
                    box("stone_cut", (.62, .66, .42), (s * (x + .22), -y + .16, high - .16), edge=.02 * fine, rounds=1)
            if level < 2:
                cog("stone_cut", 12, .30, .20, (0, -y + .16, top + .66), X90, spokes=4 if fine else 0, tooth=.09, edge=.012 * fine)
                box("stone_cut", (.44, .56, .34), (0, -y + .16, top + .20), edge=.02 * fine)
            if side == "S" and dial_ and level < 3:
                with placed((0, -y, dial_at)):
                    lathe("stone_cut", [(dial_ * 1.18, -.02), (dial_ * 1.18, .10), (dial_ * 1.06, .16), (dial_ * 1.0, .06), (0, .06)], (0, 0, 0), X90, sides=(40, 20, 10)[level])
                    dial(dial_, level, (0, -.05, 0), X90, raised="bronze", thick=.05)
    # Roof: courses of stone slates, each lying on the one below.
    n = courses if fine else 1
    foot = high - over * (top - high) / x
    y0, y1 = -y + .3, y - .3
    for s in (-1, 1):
        for k in range(n):
            a, b = k / n, (k + 1) / n
            lift = .045 if fine else 0
            rows = [((x + over) * (1 - a), foot + (top - foot) * a + lift - (.05 if fine else 0)), ((x + over) * (1 - a), foot + (top - foot) * a + lift), ((x + over) * (1 - b), foot + (top - foot) * b)]
            rows = rows if fine else rows[1:]
            rows = [[(s * u, y0, z), (s * u, y1, z)] for u, z in rows]
            skin("slate_laid", rows if s > 0 else [r[::-1] for r in rows])
        q = [(s * (x + over), y0, foot - .12), (0, y0, top - .16), (0, y1, top - .16), (s * (x + over), y1, foot - .12)]
        face("oak_dark" if timber else "rubble", *(q if s < 0 else q[::-1]))
        if level < 2:                               # corbels under the eaves
            q = [(s * (x + over), y0, foot - .12), (s * (x + over), y1, foot - .12), (s * (x + over), y1, foot), (s * (x + over), y0, foot)]
            face("stone_cut", *(q if s > 0 else q[::-1]))
            m = round((y1 - y0) / .8) if fine else 0
            for k in range(m):
                box("stone_cut", (.34, .22, .24), (s * (x + .10), y0 + (y1 - y0) * (k + .5) / m, foot - .05), edge=.02, rounds=1)
    if level > 1:
        return
    m = round((y1 - y0) / .8) if fine else 1        # ridge
    for k in range(m):
        a, b = y0 + (y1 - y0) * k / m, y0 + (y1 - y0) * (k + 1) / m
        plate("stone_cut", [(-.24, -.16), (-.18, -.20), (0, .0), (.18, -.20), (.24, -.16), (.06, .12), (-.06, .12)], b - a - .01 * fine, (0, (a + b) / 2, top + .03), X90, edge=.01 * fine, rounds=1)
    # Inside: pointed ribs of stone or trusses of oak.
    what = "oak_dark" if timber else "ashlar"
    for k in range(ribs):
        yk = -y + thick + (2 * y - 2 * thick) * (k + .5) / ribs
        wide = 2 * (x - thick)
        rise = (top - high) * .72 + high - 2.6
        arch = [(a, yk, b) for a, b in low_arch(wide, 2.6, rise, (9, 4)[level])]
        inside = [(math.copysign(min(abs(a), max(0, slope(b + .25) - .28) if b > high else abs(a)), a) if a else 0, yk, b) for a, _, b in arch]
        rib(what, inside, [(.17, .05), (-.17, .05), (-.17, -.16), (-.08, -.26), (.08, -.26), (.17, -.16)])
        for s in (-1, 1):
            lathe("stone_cut", [(.04, 2.05), (.12, 2.10), (.24, 2.45), (.26, 2.6), (0, 2.62)], (s * (x - thick), yk, 0), sides=10 if fine else 6)
        if timber:
            z = high + .25
            beam(what, (-slope(z) + .4, yk, z), (slope(z) - .4, yk, z), .26, .30, edge=.012 * fine)
            beam(what, (0, yk, z), (0, yk, top - .4), .22, edge=0)
            for s in (-1, 1):
                beam(what, (s * (slope(high) - .5), yk, high + .05), (0, yk, top - .42), .22, .22, edge=0)
    if timber:
        for s in (-1, 1):
            for q in (.33, .66):
                z = high + (top - high) * q
                beam(what, (s * (slope(z) - .32), y0, z - .12), (s * (slope(z) - .32), y1, z - .12), .18, .20, edge=0)


@piece(tris=(19000, 4500, 700, 60))
def keeper_house(level):
    """The house over a keeper's keeper_tomb, 10 x 10 m, walls 4 m high and 70 cm thick, its door to the south."""
    stone_house(level, 5, 5, 4.0, 8.9, {"S": (0, 1.8, 2.4)}, {"E": (-2.4, 0, 2.4), "W": (-2.4, 0, 2.4), "N": (-2.0, 2.0)}, dial_=.72, dial_at=5.75, courses=14, ribs=3)


@piece(tris=(30000, 5500, 800, 60))
def chapel(level):
    """The chapel of the graveyard, 14 x 12 m, walls 5 m high, doors to the south, east and west."""
    stone_house(level, 7, 6, 5.0, 12.4, {"S": (0, 2.4, 3.0), "E": (0, 1.6, 2.3), "W": (0, 1.6, 2.3)},
                {"S": (-3.7, 3.7), "E": (-3.4, 3.4), "W": (-3.4, 3.4), "N": (-3.6, 0, 3.6)}, dial_=1.45, dial_at=8.0, courses=20, ribs=4, timber=True)
    if level < 2:                                   # the hour of the graveyard, and the old face on the inner wall
        strokes("stone_cut", 12, (0, -6.03, 5.75), .50, level)
        dial(1.25, level, (0, 5.28, 4.0), X90, body="slate", raised="bronze")


@dresses("graveyard")
def graveyard(place, put):
    churchyard(place, put)
    shapes = (grave_dial, grave_pointed, grave_cross, grave_pointed, grave_dial, grave_broken)
    k = 0
    houses = set()
    for one in place.things:
        if one["what"] == "cover" and one["deep"] < .5:
            k += 1
            x, y = one["at"]
            put(shapes[(k * 7 + k // 6) % 6], (x, y, 0), ((k * 37) % 7 - 3) * .7)
        elif one["what"] == "cover":
            put(keeper_tomb, (*one["at"], 0), 0, (one["long"] / 2.6, one["deep"] / 1.2, one["high"] / 1.1), long=2.6)
        elif one["what"] == "wall" and one["thick"] == .7:
            houses.add(one["room"])
    for x0, y0, x1, y1 in sorted(houses):
        x, y, wide, deep = (x0 + x1) / 2, (y0 + y1) / 2, x1 - x0, y1 - y0
        put(keeper_house if wide < 12 else chapel, (x, y, 0))
        for a in (-1, 1) if wide > 12 else (0,):
            for b in (-1, 1) if wide > 12 else (0,):
                n = 2 if wide > 12 else 1
                put(crypt_floor, (x + a * wide / 4, y + b * deep / 4, 0), 0, ((wide - .6) / n / 10, (deep - .6) / n / 10, 1))
    # Paths from the gates to the chapel and the tombs, clear of the graves.
    for k in range(8):
        put(grave_path, (0, -25.3 + 5 * k, 0), 90)
    for s in (-1, 1):
        for k in range(11):
            put(grave_path, (s * (1.3 + 53.5 * (k + .5) / 11), -1.4, 0), 0 if s > 0 else 180, (53.5 / 55, 1, 1))
        put(grave_path, (s * 33.2, 3.9, 0), 90, (1.6, 1, 1))
