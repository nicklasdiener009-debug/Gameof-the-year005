"""The nave over the loom: ten slim posts on dressed stone, pointed arches between them, a steep roof of single green
shingles with four lucarnes on each side, an open gable in the south, a boarded one with a wheel window in the north.
The two southern bays stand open, so that one sees the loom from the south and the west; the two northern ones have two
tall lights each, leaded. The shaft goes through the open second bay.
"""
from parts import wall
from parts.shared import SIDE, FRONT, many, arch_outline, flat, clipped
from weaving_shed.plan import *
from weaving_shed.shapes import *
from workshops.shared import *

YZ = drive.YZ
INNER, OUTER = PX - POST / 2, PX + POST / 2
GREEN = "oak_green"
C = 1 / math.hypot(1, SLOPE)
S = SLOPE * C                                       # sine and cosine of the slope
LONG = (EAVE) / C                                   # length of a rafter's face
LUCARNES = (-2.0, 0.0, 2.0, 4.0)
LW, LFRONT, LTOP = .400, 1.92, 5.60                 # half width of a lucarne, x of its front, its ridge


def on(s, d, y, n=0.0):
    """A point on the east (s 1) or west roof: d metres down from the ridge, n above the shingles."""
    return V((s * (d * C + n * S), y, RIDGE - d * S + n * C))


def slope(s):
    """x runs along y, y up the slope, z out of the roof."""
    x = V((0, s, 0))
    up = V((-s * C, 0, S))
    return Matrix((x, up, x.cross(up))).transposed().to_4x4()


# ------------------------------------------------------------------------------------------------ frame

def plinths():
    for s in (-1, 1):
        for y in PY:
            foot_stone(s * PX, y, .34, .30, .30)
            stopped("oak", POST, POST, .34, PLATE - .14, .020, .10, (s * PX, y, 0))
            drive.band(POST, POST, .036, (s * PX, y, .40))
            carve_head(s * PX, y)
        # low kerb of dressed stone between the posts
        for a, b in zip(PY, PY[1:]):
            n = 3
            w = (b - a - .30) / n
            for i in range(n):
                stack("stone_cut", [(0, 0), (0, .17), (.012, .20), (.030, .215)], .22, w - .006, (s * PX, a + .15 + w * (i + .5), 0), edge=.005)


def floor():
    """Flags of stone, laid in rows with open joints."""
    stones, x = [], -PX + .125
    y = PY[0] - .12
    end = PY[-1] - .12
    while y < end - .05:
        deep = min(dice().uniform(.42, .58), end - y)
        if end - y - deep < .2:
            deep = end - y
        x = -PX + .115
        while x < PX - .12:
            w = dice().uniform(.48, .82)
            if PX - .115 - x - w < .3:
                w = PX - .115 - x
            h, c = dice().uniform(.030, .036), .007
            g = .004
            p = [(x + g, y + g), (x + w - g, y + g), (x + w - g, y + deep - g), (x + g, y + deep - g)]
            m = V((x + w / 2, y + deep / 2))
            low = [V((a, b, .0)) for a, b in p]
            mid_ = [V((a, b, h - c)) for a, b in p]
            top = [V((a + math.copysign(c, m.x - a), b + math.copysign(c, m.y - b), h + dice().uniform(-.001, .001))) for a, b in p]
            f = [(8, 9, 10, 11)] + [(i * 4 + q, i * 4 + (q + 1) % 4, i * 4 + 4 + (q + 1) % 4, i * 4 + 4 + q) for i in (0, 1) for q in range(4)]
            stones.append((low + mid_ + top, f))
            x += w
        y += deep
    pieces("stone_cut", stones)


def carve_head(x, y):
    """A moulded collar under the plate, cut from the post itself."""
    z = PLATE - .50
    stack("oak", [(.004, z), (-.012, z + .018), (-.012, z + .034), (.0, z + .050), (-.018, z + .072), (-.018, z + .088), (.004, z + .100)], POST, POST, (x, y, 0), edge=.002)


def beams():
    for s in (-1, 1):
        carved((s * PX, PY[0] - .20, PLATE - .07), (s * PX, NORTH - .10, PLATE - .07), .15, .14)
        for a, b in zip(PY, PY[1:]):                # braces that make a pointed arch in each bay
            for p, w in ((a + POST / 2, 1), (b - POST / 2, -1)):
                brace((s * PX, p, PLATE - 1.02), (0, w, 0), PLATE - .14, .92, .090, .070, 1.30)
        for y in PY:
            for t in (-1, 1):
                peg((s * PX + t * .085, y, PLATE - .20), (t, 0, 0), .011)
    for y in PY:
        half = PX - .076
        hewn_beam((-half, y, PLATE - .085), (half, y, PLATE - .085), .12, .15, ((.50, 2 * half - .50),), .015, None, [(0, .2, .3, 1.6, .003), (2, -.3, 2.2, 3.7, .003)])
        for s in (-1, 1):
            brace((s * (PX - POST / 2), y, PLATE - .82), (-s, 0, 0), PLATE - .16, .6, .080, .062, .98)
            # forged strap that ties beam and plate together
            plate("iron_forged", [(-.018, -.20), (.018, -.20), (.024, -.16), (.018, -.02), (.018, .078), (-.018, .078), (-.018, -.02), (-.024, -.16)], .006, (s * (PX + .078), y, PLATE - .075), YZ, edge=.001, rounds=1)
            for q in (-.17, -.06, .04):
                bolt((s * (PX + .081), y, PLATE - .075 + q), towards((s, 0, 0)), .018)


def rafter(s, y, a, b, wide=.062, deep=.105, tail=False):
    """From d = a to d = b down the slope, its upper face lies under the battens."""
    top, low = -.058, -.058 - deep
    p = [on(s, a, y, top), on(s, a, y, low), on(s, b, y, low), on(s, b, y, top)]
    if tail:
        p = [on(s, a, y, top), on(s, a, y, low), on(s, b - .16, y, low), on(s, b - .10, y, low + .014), on(s, b - .05, y, low + .042), on(s, b - .02, y, low + .070), on(s, b, y, low + .072), on(s, b, y, top)]
    n = len(p)
    points = [q + V((0, d * wide / 2, 0)) for d in (-1, 1) for q in p]
    return points, [tuple(range(n)), tuple(range(2 * n - 1, n - 1, -1))] + [(i, (i + 1) % n, (i + 1) % n + n, i + n) for i in range(n)]


def fixed(solids, surface, grain):
    thing = pieces(surface, solids, grain)
    shape = bmesh.new()
    shape.from_mesh(thing.data)
    bmesh.ops.recalc_face_normals(shape, faces=shape.faces)
    shape.to_mesh(thing.data)
    shape.free()
    return thing


def rafters():
    ys = [SOUTH + .045] + [round(-3.25 + .5 * i, 3) for i in range(18)] + [NORTH - .045]
    foot = LONG - .045
    for s in (-1, 1):
        for y in ys:
            # each rafter its own timber, the grain along it
            a, b = on(s, .035 if s < 0 else .035, y, -.110), on(s, foot, y, -.110)
            timber_rafter(s, y, foot)
        # battens
        rows = []
        d = .06
        while d < LONG:
            for y0, y1 in spans(s, d):
                m = on(s, d, (y0 + y1) / 2, -.046)
                rows.append(solid((.036, y1 - y0, .022), m, Matrix(((s * C, 0, s * S), (0, 1, 0), (-S, 0, C))).to_4x4()))
            d += GAUGE
        pieces("oak", rows, 1)
    # collars with curved braces under them, on every pair over a post and at both ends
    for y in (SOUTH + .045, *PY, NORTH - .045):
        yy = y if y in (SOUTH + .045, NORTH - .045) else y + .22 * (1 if y < 5 else -1)
        yy = min(ys, key=lambda q: abs(q - yy))
        z = 5.62
        half = (RIDGE - z) / SLOPE - .10
        box("oak", (2 * half, .050, .100), (0, yy + .058 * (1 if y < 1 else -1), z), edge=.004, rounds=1, grain=0)
        for t in (-1, 1):
            peg((t * (half - .06), yy + (.084 if y < 1 else -.084), z), (0, 1 if y < 1 else -1, 0), .010)
    # ridge tree under the rafters' heads
    box("oak", (.055, NORTH - SOUTH - .10, .150), (0, (NORTH + SOUTH) / 2, RIDGE - .058 / C - .115), edge=.004, rounds=1, grain=1)


def timber_rafter(s, y, foot):
    p, faces = rafter(s, y, .02, foot, tail=True)
    # turned so that its length is z: then the grain runs along it
    m = at(on(s, 0, y), towards(on(s, 1, y) - on(s, 0, y)))
    back = m.inverted()
    mesh = raw([back @ q for q in p], faces)
    shape = bmesh.new()
    shape.from_mesh(mesh)
    bmesh.ops.recalc_face_normals(shape, faces=shape.faces)
    shape.to_mesh(mesh)
    shape.free()
    uncut(finish(mesh, "oak", m, .003, 1, grain=2))


# ------------------------------------------------------------------------------------------------ shingles

GAUGE, WIDE, THICK = .170, .185, .013
D0, D1 = (RIDGE - LTOP) / S, (LFRONT + .02) / C     # where a lucarne's ridge meets the roof, where its front stands


def hole(d, y, more=0.0):
    """Inside the opening of a lucarne: a gable seen on the slope."""
    if not D0 < d < D1:
        return False
    # its own roof meets the big one along a valley: half as wide as it has come out
    t = (d - D0) / (D1 - D0)
    return any(abs(y - c) < min(LW - .01, (LW + .05) * t) + more for c in LUCARNES)


def spans(s, d):
    """What is left of a batten beside the lucarnes."""
    ends, out = [SOUTH + .01], []
    for c in LUCARNES:
        if D0 + .02 < d < D1:
            t = (d - D0) / (D1 - D0)
            w = min(LW + .01, (LW + .06) * t)
            ends += [c - w, c + w]
    ends.append(NORTH - .01)
    return list(zip(ends[::2], ends[1::2]))


def shingles():
    rows = int((LONG + .02) / GAUGE) + 1
    tilt = THICK / GAUGE
    for s in (-1, 1):
        turn = slope(s)
        solids = []
        for i in range(rows):
            tail = LONG + .012 - i * GAUGE                   # lower edge, metres from the ridge
            head = max(.004, tail - GAUGE * 2.0)
            if tail < .05:
                continue
            shaped = i % 9 in (4, 5, 6)                      # three rows with pointed tails, then six plain ones
            count = round((NORTH - SOUTH) / WIDE)
            each = (NORTH - SOUTH) / count
            for j in range(-1, count + 1):
                m = SOUTH + each * (j + .5 + .5 * (i % 2))
                half = each / 2 - .0016 - dice().random() * .0012
                a, b = max(SOUTH, m - half), min(NORTH, m + half)
                if b - a < .02 or any(hole(tail - q, m + e * half * .7) for q in (.02, .12) for e in (-1, 0, 1)):
                    continue
                low = tail + (0 if shaped else dice().uniform(-.006, .004))
                lift = dice().uniform(0, .0020)
                mid = (a + b) / 2
                front = [(a, .050), (a + (b - a) * .22, .014), (mid, 0), (b - (b - a) * .22, .014), (b, .050)] if shaped and b - a > .1 else [(a, .004), (a + .008, 0), (b - .008, 0), (b, .004)]
                # up the slope from the tail; the tail lies on the row below
                up = lambda y, q, h: on(s, low - q, y, h)
                n0 = lambda q: -.030 + (THICK * 1.9) * (1 - q / (GAUGE * 2.0)) + lift
                top = [up(y, q, n0(q) + THICK * .8) for y, q in front] + [up(b, low - head, n0(low - head) + .004), up(a, low - head, n0(low - head) + .004)]
                under = [up(y, q - .003, n0(q)) for y, q in front]
                k = len(front)
                points = top + under
                faces = [tuple(range(len(top)))] + [(q, k + 2 + q, k + 3 + q, q + 1) for q in range(k - 1)]
                faces += [(k - 1, k + 2 + k - 1, k), (0, k + 1, k + 2)]
                faces.append((k + 2, k + 1, k, 2 * k + 1))   # the underside, seen between the battens
                solids.append((points, faces))
        # in ten groups, each a little different in the light
        dice().shuffle(solids)
        n = 5
        for g in range(n):
            part = solids[g::n]
            thing = pieces(GREEN, part, None)
            face_up(thing, s)
            shingle_grain(thing, s)


def face_up(thing, s):
    """Top faces outwards, the rest follows."""
    out = V((s * S, 0, C))
    for face in thing.data.polygons:
        if len(face.vertices) > 5 or abs(face.normal.dot(out)) > .8:
            pass
    shape = bmesh.new()
    shape.from_mesh(thing.data)
    shape.normal_update()
    for f in shape.faces:
        d = f.normal.dot(out)
        big = len(f.verts) >= 6
        if big and d < 0:
            f.normal_flip()
        elif not big and abs(d) > .8 and d > 0:
            f.normal_flip()                                  # the underside looks down
        elif abs(d) <= .8:
            m = f.calc_center_median()
            way = V((-s * -C, 0, -S)) * .0 + f.normal
            low = V((s * C, 0, -S))
            if abs(f.normal.dot(low)) > .3 and f.normal.dot(low) < 0:
                f.normal_flip()
    shape.to_mesh(thing.data)
    shape.free()


def shingle_grain(thing, s):
    """The grain of split oak runs down the slope."""
    layer = thing.data.uv_layers.active
    down = V((s * C, 0, -S))
    shift = {}
    island = {}
    # corners of one shingle are neighbours in the list of faces
    for face in thing.data.polygons:
        if len(face.vertices) >= 6:
            key_ = (dice().random() * 5, dice().random() * 5)
        for loop in face.loop_indices:
            p = thing.data.vertices[thing.data.loops[loop].vertex_index].co * 100
            layer.data[loop].uv = (p.y + key_[0], p.dot(down) + key_[1])


def ridge():
    """Two boards nailed over the ridge, a forged crest of small pointed arches on them, a finial at each end."""
    z = RIDGE + .012
    for s in (-1, 1):
        n = 5
        w = (NORTH - SOUTH + .06) / n
        for i in range(n):
            y = SOUTH - .03 + w * (i + .5)
            m = on(s, .085, y, .030)
            box("oak_dark", (.170 + (.018 if s > 0 else 0), w - .004, .020), m, Matrix(((s * C, 0, s * S), (0, 1, 0), (-S, 0, C))).to_4x4(), edge=.004, rounds=1, grain=1)
            for t in (-.4, .4):
                drive.nail(on(s, .125, y + w * t, .040), towards((s * S, 0, C)), .018)
    top = RIDGE + .052
    a, b = SOUTH + .30, NORTH - .30
    n = 34
    w = (b - a) / n
    uncut(box("iron_forged", (.018, b - a + .10, .008), (0, (a + b) / 2, top + .002), edge=0))
    for i in range(n):
        y = a + w * (i + .5)
        line = [(0, y + p, top + q) for p, q in [(-w / 2, .0)] + pointed(w - .012, .028, 4, .9) + [(w / 2, .0)]]
        uncut(forged(line, (1, 0, 0), .007, .007, edge=0))
    for i in range(n + 1):
        y = a + w * i
        if i % 2 == 0:
            lathe("iron_forged", [(0, -.01), (.006, -.01), (.006, .085), (.012, .095), (.012, .105), (.005, .120), (0, .160)], (0, y, top), sides=6)
    for y, way in ((SOUTH + .06, -1), (NORTH - .06, 1)):
        with placed((0, y, top)):
            lathe("iron_forged", [(0, -.05), (.030, -.05), (.034, -.030), (.016, .0), (.011, .05), (.022, .062), (.022, .076), (.010, .090), (.008, .15), (.018, .175), (.013, .20), (0, .247)], sides=12)
            for t in (-1, 1):
                line = [(t * .010, .050)] + curl((t * .010, .055), math.radians(90 - t * 40), .042, 1.2, -t, 16)
                forged([(p, 0, q) for p, q in line], (0, 1, 0), .012, thin_end(.006), edge=0)


thin_end = frame.thin_end


# ------------------------------------------------------------------------------------------------ lucarnes

def lucarne(s, y):
    """A light opening under its own small roof: a pointed arch cut in oak, a turned shaft in the middle that carries two
    smaller ones, no glass, so that daylight falls on the threads."""
    foot = roof(LFRONT) - .02
    clear, w = .600, LW
    x = s * LFRONT
    turn = Matrix(((0, 0, s), (s, 0, 0), (0, 1, 0))).to_4x4()                # x along y, y up, z outwards
    peak, wall_ = LTOP - .035, foot + .46
    steep = (peak - wall_) / w
    outline = [(-w, foot - .10), (w, foot - .10), (w, wall_), (0, peak), (-w, wall_)]
    low = foot + .085
    half = clear / 2 - .022
    lights = [[(p + t * (clear / 4 + .008), q) for p, q in arch_outline(half, low, foot + .36, 1.0, 6)] for t in (-1, 1)]
    eye = [(0, foot + .665 - .072), (.050, foot + .665), (0, foot + .665 + .085), (-.050, foot + .665)]
    plate("oak", outline, .040, (x, y, 0), turn, holes=[q[::-1] for q in lights] + [eye[::-1]], edge=.006, rounds=1, grain=1)
    forged([(x + s * .026, y + p, q) for p, q in outward([(-clear / 2, low - .01)] + pointed(clear, foot + .36, 8, .88) + [(clear / 2, low - .01)], .012)], (1, 0, 0), .020, .022, surface="oak_dark", edge=0)
    box("oak_dark", (.066, clear + .16, .028), (x + s * .026, y, low - .016), edge=.004, rounds=1)
    lathe("oak_dark", [(0, 0), (.022, 0), (.022, .014), (.013, .028), (.013, .235), (.022, .255), (.022, .272), (0, .272)], (x + s * .030, y, low), sides=10)
    # cheeks
    back = lambda z: (RIDGE - z) / SLOPE
    for t in (-1, 1):
        a = [(LFRONT - .020, foot - .10), (LFRONT - .020, wall_), (back(wall_) - .03, wall_), (back(foot - .10) - .03, foot - .10)]
        points = [V((s * p, y + t * (w - q), z)) for q in (0, .018) for p, z in a]
        fixed([(points, [(0, 1, 2, 3), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)])], "oak", 0)
    # its two roof sides, of shingles too; they run on under the big roof's rows
    solids = []
    over = .075
    run = math.hypot(w + over, steep * (w + over))
    cy, cz = (w + over) / run, steep * (w + over) / run
    rows = 6
    front = LFRONT + .085
    for t in (-1, 1):
        out = V((0, t * cz, cy))
        for i in range(rows):
            d1 = run - i * run / rows * .985
            d0 = max(.0, d1 - run / rows * 1.8)
            k = .170
            j = 0
            while True:
                p1 = front - k * (j - .5 * (i % 2)) if j else front
                p0 = front - k * (j + 1 - .5 * (i % 2)) + .003
                j += 1
                # each one is cut along the valley where it meets the big roof
                z_up, z_low = peak + .030 - d0 * cz, peak + .030 - d1 * cz
                b0, b1 = back(z_up) - .02, back(z_low) - .02
                if p1 < b0 + .01:
                    break
                l0, l1 = max(p0, b0), max(p0, b1)
                if l1 >= p1 - .004:
                    l1 = p1 - .004
                pts = [V((s * q, y + t * d * cy, peak + .030 - d * cz)) + out * (up + h) for h in (0, .011)
                       for q, d, up in ((l1, d1, .013), (p1, d1, .013), (p1, d0, 0), (l0, d0, 0))]
                solids.append((pts, [(0, 1, 2, 3), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]))
    fixed(solids, GREEN, 0)
    # lead in the valleys closes what the shingles leave open
    for t in (-1, 1):
        flap = []
        for d in (0, run):
            z = peak + .022 - d * cz
            flap += [(V((s * (back(z) + .10), y + t * d * cy, z)), V((s * (back(z) - (.02 if d == 0 else .10)), y + t * (d * cy + .20), z + (.02 if d == 0 else .10) * SLOPE - .024)))]
        (a0, b0), (a1, b1) = flap
        mid0, mid1 = V((s * back(peak + .022), y, peak + .012)), V((s * back(peak + .022 - run * cz), y + t * run * cy, peak + .010 - run * cz))
        down = V((0, 0, -.004))
        for q in ((mid0, a0, a1, mid1), (mid0, b0, b1, mid1)):
            fixed([(list(q) + [p + down for p in q], [(0, 1, 2, 3), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)])], "iron_forged", None)
    # and a small saddle of it behind the ridge
    top = [on(s, d, y + q, -.034) for d, q in ((D0 - .14, -.17), (D0 - .14, .17), (D0 + .15, .17), (D0 + .15, -.17))]
    fixed([(top + [p - V((0, 0, .004)) for p in top], [(0, 1, 2, 3), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)])], "iron_forged", None)
    # small barge boards and an iron point
    for t in (-1, 1):
        e = w + over + .004
        q = [(0, peak + .036), (e, peak + .036 - steep * e), (e, peak - .030 - steep * e), (0, peak - .038)]
        plate("oak_dark", [(t * a, b) for a, b in q][::-t], .022, (x + s * .080, y, 0), turn, edge=.003, rounds=1, grain=0)
    x0, x1 = back(LTOP) - .03, LFRONT + .098
    box("oak_dark", (x1 - x0, .060, .018), (s * (x0 + x1) / 2, y, peak + .060), edge=.004, rounds=1, grain=0)
    lathe("iron_forged", [(0, -.02), (.014, -.02), (.016, -.006), (.007, .01), (.006, .05), (.013, .064), (.009, .080), (0, .125)], (x + s * .070, y, peak + .070), sides=8)


def glass(shape, wide, low, place, turn, cols=6):
    """Lozenges in lead. shape turns left, in the plane of the window. Amber panes, none quite in line; the clear ones
    between them are left open, for there is no clear glass among the surfaces and light has to reach the loom."""
    dx = wide / cols
    dz = dx * 1.5
    top = max(q for _, q in shape)
    mid = 0
    warm = []
    m = at(place, turn)
    for i in range(-cols // 2 - 1, cols // 2 + 2):
        for k in range(int((top - low) / dz) + 2):
            if (i + k) % 2:
                continue
            px, pz = mid + i * dx, low + k * dz
            pane = clipped([(px - dx, pz), (px, pz - dz), (px + dx, pz), (px, pz + dz)], shape)
            if len(pane) < 3 or dice().random() < .45:
                continue
            tx, tz = dice().uniform(-.02, .02), dice().uniform(-.02, .02)
            pts = [m @ V((p, q, (p - px) * tx + (q - pz) * tz)) for p, q in pane]
            n = len(pts)
            both = pts + [q - (m.to_3x3() @ V((0, 0, .002))) for q in pts]
            warm.append((both, [tuple(range(n)), tuple(range(2 * n - 1, n - 1, -1))]))
    if warm:
        pieces("brass", warm)
    bars = []
    span = max(p for p, _ in shape) + .001
    for d in (-1, 1):
        for k in range(-2 * cols, 60, 2):
            z0 = low + k * dz
            a, b = V((-span * 2, z0 - d * span * 2 * dz / dx)), V((span * 2, z0 + d * span * 2 * dz / dx))
            inside = [t / 200 for t in range(201) if wall.within(a.lerp(b, t / 200), shape)]
            if len(inside) > 3:
                p, q = a.lerp(b, inside[0]), a.lerp(b, inside[-1])
                bars.append([m @ V((p.x, p.y, 0)), m @ V((q.x, q.y, 0))])
    threads("iron_forged", bars, .0045, 4)


# ------------------------------------------------------------------------------------------------ walls

def window_bay(place, turn, span, sill, top, clear, spring, z_foot=.215):
    """Two tall lights between two posts: stone foot, a boarded dado, a pierced oak panel that holds the glass.
    Its x runs along the wall, y up, z outwards."""
    with placed(place, turn):
        half = span / 2
        off = clear / 2 + .050
        # dado of narrow boards behind a rail
        n = round(span / .165)
        w = span / n
        for i in range(n):
            box("oak", (w - .004, sill - z_foot - .05, .024), (-half + w * (i + .5), (sill + z_foot) / 2 - .02, 0), edge=.004, rounds=1, grain=1)
        box("oak", (span, .085, .090), (0, z_foot + .045, 0), edge=.006, rounds=1, grain=0)
        plate("oak", [(-.050, -.045), (.050, -.045), (.050, .030), (.082, .006), (.082, .030), (.040, .058), (-.050, .058)][::1], span, (0, sill, 0), Matrix(((0, 0, 1, 0), (0, 1, 0, 0), (1, 0, 0, 0), (0, 0, 0, 1))), edge=.004, rounds=1, grain=2)
        low = sill + .055
        lights = [[(p + t * off, q) for p, q in arch_outline(clear, low + .04, spring, 1.0, 9)] for t in (-1, 1)]
        eye = (0, tip(clear, spring) - .030)
        quat = [(eye[0] + .080 * (1 + .32 * math.cos(4 * a)) * math.cos(a), eye[1] + .080 * (1 + .32 * math.cos(4 * a)) * math.sin(a)) for a in (2 * pi * i / 32 for i in range(32))]
        arch_top = [(half, top), (-half, top)]
        plate("oak", [(-half, low - .01), (half, low - .01), (half, top), (-half, top)], .052, (0, 0, 0), holes=[q[::-1] for q in lights] + [quat[::-1]], edge=.007, rounds=1, grain=1)
        for t, shape in zip((-1, 1), lights):
            line = [(t * off - clear / 2, low + .02)] + [(t * off + p, q) for p, q in pointed(clear, spring, 9)] + [(t * off + clear / 2, low + .02)]
            sweep("oak", [(p, q, .030) for p, q in outward(line, .016)], .011, round_=-1)
            centred = [(p - t * off, q) for p, q in shape]
            glass(centred, clear, low + .04, (t * off, 0, -.006), Matrix(), 6)
            for z in (low + .55, low + 1.10):
                uncut(box("iron_forged", (clear + .03, .016, .010), (t * off, z, .010), edge=0))
        # a slim shaft before the mullion, with foot and capital
        h = spring - low
        lathe("oak", [(0, 0), (.026, 0), (.026, .020), (.018, .034), (.014, .046), (.014, h - .06), (.020, h - .050), (.016, h - .038), (.027, h - .008), (.027, h + .006), (0, h + .006)], (0, low, .040), turned(-pi / 2), sides=12)


def windows():
    span = 2 - POST
    for s in (-1, 1):
        turn = Matrix(((0, 0, s), (s, 0, 0), (0, 1, 0))).to_4x4()
        for y in (2.0, 4.0):
            window_bay((s * (PX + .012), y, 0), turn, span, .86, PLATE - .155, .640, 2.52)
    # north wall: a light on each side of the way out
    turn = Matrix(((-1, 0, 0), (0, 0, 1), (0, 1, 0))).to_4x4()
    for s in (-1, 1):
        a, b = .66, INNER
        with placed(((s * (a + b) / 2), PY[-1] + .012, 0), turn):
            single_light(b - a, .86, PLATE - .125, .62, 2.40, s)
        stopped("oak", .13, .15, .20, PLATE - .12, .016, .09, (s * .595, PY[-1], 0))
        foot_stone(s * .595, PY[-1], .20, .20, .22)
    # pointed door head between the two inner posts, over the belt
    clear, spring, top = 1.06, 2.42, PLATE - .125
    line = pointed(clear, spring, 10, 1.0)
    for t in (-1, 1):
        shape = [(t * .530, spring - .12)] + [(t * abs(p), q) for p, q in line[:11]] + [(0, top), (t * .530, top)]
        plate("oak", shape[::-t], .060, (0, PY[-1], 0), FRONT, edge=.006, rounds=1, grain=1)
    sweep("oak", [(p, PY[-1] + .034, q) for p, q in outward(line, .020)], .014, round_=-1)


def single_light(span, sill, top, clear, spring, s):
    half = span / 2
    n = round(span / .165)
    w = span / n
    for i in range(n):
        box("oak", (w - .004, sill - .21, .024), (-half + w * (i + .5), (sill + .215) / 2 - .02, 0), edge=.004, rounds=1, grain=1)
    stack("stone_cut", [(0, 0), (0, .17), (.012, .20), (.030, .215)], span + .04, .22, (0, 0, 0), turned(-pi / 2), edge=.005)
    box("oak", (span, .085, .090), (0, .260, 0), edge=.006, rounds=1, grain=0)
    box("oak", (span, .090, .110), (0, sill, .010), edge=.008, rounds=1, grain=0)
    low = sill + .045
    shape = arch_outline(clear, low + .05, spring, 1.0, 9)
    plate("oak", [(-half, low), (half, low), (half, top), (-half, top)], .052, holes=[shape[::-1]], edge=.007, rounds=1, grain=1)
    line = [(-clear / 2, low + .03)] + pointed(clear, spring, 9) + [(clear / 2, low + .03)]
    sweep("oak", [(p, q, .030) for p, q in outward(line, .016)], .011, round_=-1)
    glass(shape, clear, low + .05, (0, 0, -.006), Matrix(), 6)
    for z in (low + .55, low + 1.10):
        uncut(box("iron_forged", (clear + .03, .016, .010), (0, z, .010), edge=0))


# ------------------------------------------------------------------------------------------------ gables

def barge(y, way):
    """Boards along the edge of the roof with a row of pointed cusps, their feet rolled up."""
    n = 9
    d0, d1 = .0, LONG - .01
    for s in (-1, 1):
        low = []
        a, b = .16, d1 - .16
        for i in range(n):
            p, q = a + (b - a) * i / n, a + (b - a) * (i + 1) / n
            w = q - p
            low += [(p + w * .05, -.185)] + [(p + w * (.05 + .90 * t), -.185 + .058 * math.sin(pi * t) ** .75 + .026 * max(0, 1 - abs(2 * t - 1) * 3)) for t in (j / 8 for j in range(1, 8))] + [(p + w * .95, -.185)]
        shape = [(d0, -.012), (d0 + .0, -.16)] + low + [(d1 - .10, -.190), (d1 - .03, -.178), (d1 + .015, -.140), (d1 + .010, -.100), (d1 - .015, -.075), (d1 - .012, -.012)]
        pts = [on(s, d, 0, h) for d, h in shape]
        plate("oak_dark", [(p.x, p.z) for p in pts][::s * 1], .034, (0, y, 0), FRONT, edge=.004, rounds=1, grain=2)
        for i in range(1, 9):
            for h in (-.045, -.095):
                p = on(s, d1 * i / 9, y, h)
                drive.nail(p + V((0, way * .017, 0)), towards((0, way, 0)), .018)


def south_gable():
    barge(SOUTH - .018, -1)
    # the guild's wheel over the collar and two curved braces that rise to it, as a pointed arch seen against the threads
    y = SOUTH + .045
    z = 5.62
    with placed((0, y + .02, z + .36), X90):
        gear("iron_forged", 12, .024, .016, spokes=6, bore=.018, hub=.036, rounds=1)
    box("oak", (.075, .060, 1.02), (0, y + .058, z + .43), edge=.004, rounds=1, grain=2)
    for s in (-1, 1):
        p0, p1 = V((s * 2.02, 4.02)), V((s * .16, z - .05))
        mid = V((s * 1.30, 5.22))
        line = [p0 * (1 - t) ** 2 + mid * 2 * t * (1 - t) + p1 * t * t for t in (i / 10 for i in range(11))]
        forged([(p.x, y + .058, p.y) for p in line], (0, 1, 0), .050, .085, surface="oak", edge=.004)


def north_gable():
    """Boards from the tie to the ridge, a wheel window of twelve lights in them."""
    y = PY[-1]
    barge(NORTH + .018, 1)
    low = PLATE + .055
    middle, r = 4.98, .50
    under = lambda x: roof(x) - SKIN + .02
    n = 26
    w = 2 * PX / n
    for i in range(n):
        a, b = -PX + w * i + .002, -PX + w * (i + 1) - .002
        shape = [(a, low), (b, low), (b, max(low + .01, under(b))), (a, max(low + .01, under(a)))]
        if a < 0 < b:
            shape = [(a, low), (b, low), (b, under(b)), (0, under(0)), (a, under(a))]
        edge_ = r + .02
        if min(abs(a), abs(b)) < edge_:                      # cut round the wheel
            half = lambda x: math.sqrt(max(0, edge_ ** 2 - x * x))
            low_side = [(a, low), (b, low)] + [(x, middle - half(x)) for x in (b, (a + b) / 2, a)]
            high_side = [(x, middle + half(x)) for x in (a, (a + b) / 2, b)] + [(b, under(b))] + ([(0, under(0))] if a < 0 < b else []) + [(a, under(a))]
            for q in (low_side, high_side):
                q = flat(q)
                if len(q) > 2:
                    plate("oak", q, .024, (0, y, 0), FRONT, edge=.003, rounds=1, grain=1)
        else:
            plate("oak", flat(shape), .024, (0, y, 0), FRONT, edge=.003, rounds=1, grain=1)
    # the wheel: a ring, a hub, twelve pointed petals cut from one oak disc
    petals = []
    r0, r1, pw = .115, r - .055, .148
    bud = pointed(pw, 0, 5)
    peak = tip(pw, 0)
    for i in range(12):
        t = pi / 2 + i * pi / 6
        petal = [(r0, -.018)] + [(r1 - peak + z, p) for p, z in bud] + [(r0, .018)]
        petals.append([(p * math.cos(t) - q * math.sin(t), p * math.sin(t) + q * math.cos(t)) for p, q in petal])
    turn = Matrix(((-1, 0, 0), (0, 0, 1), (0, 1, 0))).to_4x4()
    with placed((0, y, middle), turn):
        plate("oak", circle(r + .03, 48), .060, holes=[q[::-1] for q in petals], edge=.006, rounds=1)
        for s in (-1, 1):
            lathe("oak_dark", [(r + .045, 0), (r + .045, .020), (r + .030, .034), (r + .005, .034), (r - .010, .018), (r - .010, 0)], (0, 0, s * .028), Matrix() if s > 0 else turned(pi), sides=48, edge=0)
            lathe("brass", [(.050, 0), (.046, .012), (.026, .022), (0, .024)], (0, 0, s * .030), Matrix() if s > 0 else turned(pi), sides=24)
        warm = []
        for q in petals:
            c = V((sum(p[0] for p in q) / len(q), sum(p[1] for p in q) / len(q)))
            big = [c + (V(p) - c) * 1.06 for p in q]
            k = len(big)
            warm.append(([V((p.x, p.y, h)) for h in (-.001, .001) for p in big], [tuple(range(k - 1, -1, -1)), tuple(range(k, 2 * k))]))
        pieces("brass", warm)


def lamp():
    """A six-sided lantern on a chain over the cloth: it lights the harp and the sley from inside the nave."""
    x, y, z = 0, TOP_ROLL[0], 3.10
    hook = UPZ_LOW
    box("iron_forged", (.030, .070, .012), (x, y, hook - .006), edge=.002)
    sweep("iron_forged", [(x, y + .016 * math.cos(a), hook - .030 + .020 * math.sin(a)) for a in (2 * pi * i / 10 for i in range(10))], .004, closed=True, round_=0)
    chain("iron_forged", (x, y, hook - .050), (x, y, z + .245), .050, .0045)
    with placed((x, y, z)):
        lathe("iron_forged", [(0, .250), (.012, .240), (.012, .215), (.030, .200), (.050, .180), (.105, .135), (.112, .128), (.105, .124), (0, .124)], sides=6)
        lathe("iron_forged", [(0, -.150), (.008, -.140), (.010, -.120), (.040, -.112), (.098, -.100), (.104, -.092), (.098, -.086), (0, -.086)], sides=6)
        for i in range(6):
            a = 2 * pi * i / 6
            u = V((math.cos(a), math.sin(a), 0))
            rod("iron_forged", u * .092 + V((0, 0, -.09)), u * .098 + V((0, 0, .128)), .0052, 6, 0)
            m = pi / 6 + a
            w = .098 * math.cos(pi / 6)
            side = V((-math.sin(m), math.cos(m), 0))
            line = [V((math.cos(m), math.sin(m), 0)) * w + side * p + V((0, 0, q)) for p, q in pointed(.088, .052, 5, 1.0)]
            forged(line, V((math.cos(m), math.sin(m), 0)), .006, .006, edge=0)
        lathe("linen", [(0, -.086), (.024, -.086), (.024, .000), (.018, .006), (0, .004)], sides=14)
        lathe("heart", [(0, .004), (.010, .014), (.015, .030), (.011, .050), (.004, .072), (0, .082)], sides=12)
        mark("light_2", (0, 0, .03))


UPZ_LOW = 4.22 - .045 - .035


def make():
    lamp()
    plinths()
    floor()
    beams()
    rafters()
    shingles()
    ridge()
    for s in (-1, 1):
        for y in LUCARNES:
            lucarne(s, y)
    windows()
    south_gable()
    north_gable()
    spare(("iron_forged", "steel", "brass", "iron_cast", "oak_dark"), 9)
    spare(("oak",), 9)
    lean()
