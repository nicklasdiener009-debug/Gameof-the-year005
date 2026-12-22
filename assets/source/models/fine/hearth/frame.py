"""The oak frame of the hearth, its platform, ladder and slate roof, the tools, the slag cart and the key part."""
import kit
from kit import *

SOOT = [((0, -.15, 6.35), .85, .9), ((0, -.95, 4.35), .95, .7), ((0, -.15, 5.1), 1.0, .6),
        ((1.6, -.15, .62), .42, .8), ((1.52, .65, .55), .40, .9)]

AX = -.15                       # the furnace stands at y -0.15
PX, PS, PN = 1.45, -1.95, 1.05  # the posts
FLOOR, PLANK = 3.75, .045
BED = FLOOR - PLANK             # top of the beams under the planks
HOLE = (-.395, .525)            # opening for the lift's frame and, on the east, its drive chain
YZ = Matrix(((0, 0, 1, 0), (1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 0, 1)))  # a plate's x, y become y, z
QUARTER = turned(0, 0, pi / 4)
LEAD = "iron_cast"


# ------------------------------------------------------------------------------------------------ helpers

def _light(make_):
    """One step in the round edges is enough here: there are two thousand parts, and most are small."""
    def made(*a, **more):
        more.setdefault("rounds", 1)
        return make_(*a, **more)
    return made


box, plate, lathe, rod, tube, sweep = map(_light, (box, plate, lathe, rod, tube, sweep))


def loft(surface, rings, closed=False, caps=True, **more):
    """A skin over rings of points, all with the same count."""
    n, m = len(rings[0]), len(rings)
    faces = [(i * n + q, i * n + (q + 1) % n, (i + 1) % m * n + (q + 1) % n, (i + 1) % m * n + q)
             for i in range(m if closed else m - 1) for q in range(n)]
    if caps and not closed:
        faces += [tuple(range(n - 1, -1, -1)), tuple(range((m - 1) * n, m * n))]
    mesh = raw([p for ring in rings for p in ring], faces)
    shape = bmesh.new()
    shape.from_mesh(mesh)
    bmesh.ops.recalc_face_normals(shape, faces=shape.faces)
    shape.to_mesh(mesh)
    shape.free()
    return finish(mesh, surface, **more)


def eight(w, h, c):
    """A square section with its corners taken off by c."""
    x, y = w / 2, h / 2
    return [(x - c, -y), (x, -y + c), (x, y - c), (x - c, y), (-x + c, y), (-x, y - c), (-x, -y + c), (-x + c, -y)]


def timber(surface, a, b, w, h, clear=(), c=.021, fine=.0035, run=.03):
    """Square timber from a to b. The corners are chamfered in the `clear` stretches only and run out before a joint."""
    a, b = V(a), V(b)
    long, turn = (b - a).length, towards(b - a)
    steps = [(0, fine)]
    for t0, t1 in clear:
        steps += [(t0, fine), (t0 + run, c), (t1 - run, c), (t1, fine)]
    steps.append((long, fine))
    return loft(surface, [[(x, y, z) for x, y in eight(w, h, e)] for z, e in steps], place=at(a, turn), edge=0, grain=2)


def bolt(place, turn=None, size=.03, surface="iron_forged", washer=True):
    """The kit's bolt with fewer corners; there are hundreds of small ones here."""
    here = at(place, turn) @ turned(0, 0, dice().random() * 6)
    if washer:
        r = size * .95
        kit._repeat(("disc", size), lambda: lathe(surface, [(r, 0), (r, size * .11), (r * .92, size * .16), (0, size * .16)], sides=14), here)
    kit._repeat(("square", size), lambda: lathe(surface, [(size * .70, size * .1), (size * .70, size * .62), (size * .56, size * .76), (0, size * .76)], (0, 0, 0), QUARTER, sides=4), here)


def nut(place, turn=None, size=.03, surface="iron_forged"):
    r = size * .95
    here = at(place, turn) @ turned(0, 0, dice().random() * 6)
    kit._repeat(("disc", size), lambda: lathe(surface, [(r, 0), (r, size * .11), (r * .92, size * .16), (0, size * .16)], sides=14), here)
    kit._repeat(("six", size), lambda: lathe(surface, [(size * .62, size * .1), (size * .62, size * .66), (size * .52, size * .76), (0, size * .76)], sides=6), here)
    kit._repeat(("thread", size), lambda: lathe(surface, [(size * .3, size * .7), (size * .3, size * .98), (size * .22, size * 1.06), (0, size * 1.06)], sides=10), here)


def rivet(place, turn=None, radius=.014, surface="iron_forged"):
    kit._repeat(("dome", radius, surface), lambda: lathe(surface, [(radius, 0), (radius * .86, radius * .48), (radius * .48, radius * .78), (0, radius * .86)], sides=10), at(place, turn))


def shell(surface, outline, thick, place, **more):
    """One slate: a thin plate on z 0 with its edges dressed at a slant, as a slater's knife leaves them."""
    n, bite = len(outline), .0028
    inner = []
    for i, p in enumerate(outline):
        a, b = (V(p) - V(outline[i - 1])).normalized(), (V(outline[(i + 1) % n]) - V(p)).normalized()
        na, nb = V((-a.y, a.x)), V((-b.y, b.x))
        inner.append(V(p) + (na + nb) * bite / max(.4, 1 + na.dot(nb)))
    rings = [[(x, y, 0) for x, y in outline], [(x, y, thick) for x, y in inner]]
    return loft(surface, rings, place=place, edge=0, **more)


def slab(surface, outline, thick, place=None, edge=.002, rounds=1, **more):
    """A thin flat piece lying on z 0: laths and sheets."""
    n = len(outline)
    points = [(x, y, z) for z in (0, thick) for x, y in outline]
    faces = [tuple(range(n - 1, -1, -1)), tuple(range(n, 2 * n))] + [(q, (q + 1) % n, (q + 1) % n + n, q + n) for q in range(n)]
    return finish(raw(points, faces), surface, place, edge, rounds, **more)


def clip(line, a, b, c):
    """Keeps the side where a x + b y <= c."""
    out = []
    for i, p in enumerate(line):
        q = line[i - 1]
        dp, dq = a * p[0] + b * p[1] - c, a * q[0] + b * q[1] - c
        if (dp <= 0) != (dq <= 0):
            t = dq / (dq - dp)
            out.append((q[0] + (p[0] - q[0]) * t, q[1] + (p[1] - q[1]) * t))
        if dp <= 0:
            out.append(p)
    return out


def peg(place, out, radius=.011):
    kit._repeat(("peg", radius), lambda: lathe("oak_dark", [(radius, -.003), (radius, .004), (radius * .7, .008), (0, .008)], sides=8), at(place, towards(out)))


def squared(surface, profile, place=(0, 0, 0), edge=.003, rounds=1):
    """Like lathe, with a square plan: (half width, height)."""
    return lathe(surface, [(r * math.sqrt(2), z) for r, z in profile], place, QUARTER, sides=4, edge=edge, rounds=rounds)


def twisted(surface, a, b, wide, turns):
    long, turn = (V(b) - V(a)).length, towards(V(b) - V(a))
    n = max(6, round(turns * 12))
    rings = []
    for i in range(n + 1):
        q = 2 * pi * turns * i / n
        rings.append([(x * math.cos(q) - y * math.sin(q), x * math.sin(q) + y * math.cos(q), long * i / n) for x, y in rect(wide, wide)])
    return loft(surface, rings, place=at(a, turn), edge=0, grain=2)


def brace(foot, side, below, reach, wide=.10, thick=.075, R=1.05):
    """Half a pointed arch from a post's face up to the underside of a beam. foot: the point on the face where its
    middle line leaves; side: level direction away from the post; below: height of the beam's underside."""
    foot, side = V(foot), V(side)
    a0 = .22
    cu, cz = R * math.cos(a0), foot.z - R * math.sin(a0)
    rise = below - foot.z
    across = side.cross(V((0, 0, 1)))
    fibres = [(R + x, y) for x, y in eight(wide, thick, .0035)]
    inside = [(R + x, y) for x, y in eight(wide, thick, .015)]
    rings, n = [], 18
    ends = [0, .10, .16] + [.16 + .68 * i / n for i in range(1, n)] + [.84, .90, 1]
    for t in ends:
        k = 0 if t <= .10 or t >= .90 else 1
        ring = []
        for (r0, y0), (r1, y1) in zip(fibres, inside):
            r, y = r0 + (r1 - r0) * k, y0 + (y1 - y0) * k
            first = math.acos(min(1, cu / r)) * (1 if r >= cu else 0)
            last = math.asin((below - cz) / r)
            q = first + (last - first) * t
            ring.append(V((foot.x, foot.y, 0)) + side * (cu - r * math.cos(q)) + across * y + V((0, 0, cz + r * math.sin(q))))
        rings.append(ring)
    loft("oak", rings, edge=0, grain=2)
    top = math.asin((below - cz) / R)
    for q in (a0 + .075, top - .055):
        for s in (-1, 1):
            peg(V((foot.x, foot.y, cz + R * math.sin(q))) + side * (cu - R * math.cos(q)) + across * s * thick / 2, across * s)


def rosette(place, out, bore=.0125):
    """The little flange where a round bar ends on a face."""
    lathe("iron_forged", [(bore * .8, 0), (.030, 0), (.030, .005), (.019, .009), (.017, .018), (bore, .021)], place, towards(out), sides=14)


# ------------------------------------------------------------------------------------------------ frame

def posts():
    for x in (-PX, PX):
        for y in (PS, PN):
            top = 4.700 if y == PS else 4.95
            high = 4.58 - .30
            timber("oak", (x, y, .30), (x, y, top), .16, .16, ((.32, 2.42), (3.50, high - .06)))
            # stone pad, cast shoe with a moulded foot, bolts down into the pad
            squared("stone_cut", [(0, 0), (.20, 0), (.20, .13), (.175, .17), (0, .17)], (x, y, 0), .006)
            squared("iron_cast", [(0, .17), (.150, .17), (.150, .192), (.142, .198), (.112, .205), (.100, .225), (.096, .262), (.104, .270), (.104, .284), (.094, .292),
                                  (.091, .300), (.091, .50), (.097, .506), (.097, .528), (.091, .534), (.0805, .534), (.0805, .30), (0, .30)], (x, y, 0), .002)
            for a in (-1, 1):
                for b in (-1, 1):
                    bolt((x + a * .127, y + b * .127, .193), size=.022)
                bolt((x + a * .091, y, .42), towards((a, 0, 0)), .026)
                nut((x, y + a * .091, .37), towards((0, a, 0)), .024)
            if y == PS:     # the front posts end under the eaves with a cap
                squared("iron_forged", [(0, 4.700), (.088, 4.700), (.088, 4.706), (.050, 4.720), (0, 4.722)], (x, y, 0), .0015)


def beams():
    low = BED - .16
    mid = BED - .08
    for y in (PS, PN):
        timber("oak", (-1.37, y, mid), (1.37, y, mid), .12, .16, ((.80, 1.94),), .014)
        for x in (-PX, PX):
            s = 1 if x > 0 else -1
            for q in (-.03, .03):
                for f in (-1, 1):
                    peg((x + q, y + f * .08, mid + q), (0, f, 0))
            brace((s * 1.37, y, 2.92), (-s, 0, 0), low, .7)
    for x in (-PX, PX):
        for z, w, h in ((mid, .12, .16), (4.64, .10, .12)):
            length = PN - PS - .16
            timber("oak", (x, PS + .08, z), (x, PN - .08, z), w, h, ((.80, length - .80),) if z == mid else ((.40, length - .10),), .014)
            for y in (PS, PN):
                for q in (-.025, .025):
                    for f in (-1, 1):
                        peg((x + f * .08, y + q, z - q), (f, 0, 0))
        for y, s in ((PS, 1), (PN, -1)):
            brace((x, y + s * .08, 2.92), (0, s, 0), low, .7)
    # the joist along the inner side of the south floor
    timber("oak", (-1.39, -1.205, BED - .07), (1.39, -1.205, BED - .07), .08, .14, ((.06, 2.72),), .010)
    for x in (-1.51, 1.51):
        for q in (-.02, .02):
            peg((x, -1.205 + q, BED - .07 + q), (x, 0, 0), .009)
    # wall plates under the rafters
    for x in (-PX, PX):
        timber("oak", (x, -1.70, 5.01), (x, 1.40, 5.01), .12, .12, ((.18, 2.5),), .012)
        timber("oak", (x, -1.60, 4.70), (x, -1.60, 4.95), .10, .10, ((.03, .22),), .012)
        for q in (-.03, .03):
            for f in (-1, 1):
                peg((x + f * .06, PN + q, 4.975), (f, 0, 0), .009)
        for y in (-1.60, 1.30):
            for q in (-.025, .025):
                peg((x + math.copysign(.06, x), y + q, 5.01 + q), (x, 0, 0), .009)
    timber("oak", (-1.39, 1.30, 5.01), (1.39, 1.30, 5.01), .12, .12, ((.12, 2.66),), .012)
    # the front plate is hollowed a little below, there the bucket lift turns
    under = [(.62 * math.cos(pi - pi * i / 16), -.06 + .045 * math.sin(pi * i / 16)) for i in range(17)]
    plate("oak", [(-1.39, .06), (-1.39, -.06)] + under + [(1.39, -.06), (1.39, .06)], .12, (0, -1.60, 5.01), X90, edge=.006, grain=0)


def tie_rod(a, b, shift, share=.62):
    """Two rods and a turnbuckle between lugs on the posts' inner faces. a south and low or high, b north."""
    a, b = V(a), V(b)
    d = (b - a).normalized()
    for p, s in ((a, 1), (b, -1)):
        face = V((p.x, p.y, p.z))
        # plate on the post, lug with a pin, forked eye
        box("iron_forged", (.105, .010, .19), face + V((0, s * .005, 0)), edge=.003)
        for q in (-.068, .068):
            for w in (-.030, .030):
                bolt(face + V((w, s * .010, q)), towards((0, s, 0)), .017)
        eye = face + V((shift, s * .052, 0))
        way = d * s
        lug = [(0, -.032), (.040, -.026)] + [(.043 + .026 * math.cos(t), .026 * math.sin(t)) for t in (-pi / 2 + pi * i / 10 for i in range(11))] + [(.040, .026), (0, .032)]
        plate("iron_forged", [(s * u, v) for u, v in lug][::s], .012, face + V((shift, s * .009, 0)), YZ, edge=.002)
        for f in (-1, 1):
            ang = math.atan2(way.z, way.y)
            ring = [(.020 * math.cos(ang + t), .020 * math.sin(ang + t)) for t in (pi / 2 + pi * i / 10 for i in range(11))]
            n = V((-math.sin(ang), math.cos(ang)))
            tail = V((math.cos(ang), math.sin(ang))) * .075
            ring += [tuple(tail - n * .011), tuple(tail + n * .011)]
            plate("iron_forged", ring, .007, eye + V((f * .0105, 0, 0)), YZ, edge=.0015)
        lathe("iron_forged", [(0, 0), (.011, 0), (.017, .004), (.017, .009), (.0085, .010), (.0085, .040), (.012, .041), (.012, .045), (0, .045)], eye + V((-.0225, 0, 0)), Y90, sides=16, edge=.001)
        lathe("iron_forged", [(0, 0), (.013, .0), (.017, .004), (.017, .022), (.011, .030), (0, .030)], eye + way * .066, towards(way), sides=16, edge=.001)
    a, b = a + V((shift, .052, 0)), b + V((shift, -.052, 0))
    m = a + (b - a) * share
    rod("iron_forged", a + d * .08, m - d * .045, .0105, sides=14)
    rod("iron_forged", m + d * .045, b - d * .08, .0105, sides=14)
    # turnbuckle: two eyes joined by two bars
    turn = towards(d)
    with placed(m, turn):
        body = [(-.026, -.105), (.026, -.105), (.030, -.085), (.030, .085), (.026, .105), (-.026, .105), (-.030, .085), (-.030, -.085)]
        plate("iron_forged", body, .020, (0, 0, 0), X90, holes=[[(-.017, -.055), (-.017, .055), (-.010, .068), (.010, .068), (.017, .055), (.017, -.055), (.010, -.068), (-.010, -.068)]], edge=.004)
        for s in (-1, 1):
            lathe("iron_forged", [(.0105, 0), (.019, 0), (.019, .012), (.0105, .012)], (0, 0, s * .111 - .006), sides=6, edge=.0015)


# ------------------------------------------------------------------------------------------------ platform

def bracket(place, out, long, high=.15):
    """Cast arm bolted to the beam's side, its top level with the beam: back, arm and a web with a pointed opening."""
    s = V(out)
    side = V((0, 0, 1)).cross(s)
    turn = Matrix((s, V((0, 0, 1)), s.cross(V((0, 0, 1))))).transposed().to_4x4()
    with placed(place, turn):       # x outwards, y up, z along the beam
        n = 12
        curve = [(.016 + (long - .03) * (1 - math.cos(pi / 2 * i / n)), -high + .012 + (high - .036) * math.sin(pi / 2 * i / n)) for i in range(n + 1)]
        # the web lies between the arm above and its lower edge, which is a quarter of an arch
        web = [(.008, -.010), (.008, -high + .008)] + curve + [(long - .006, -.024), (long - .006, -.010)]
        hole = [(.032, -.030), (.032, -high * .66)] + [(.032 + (long * .55) * (1 - math.cos(t)), -high * .66 + (high * .66 - .030) * math.sin(t)) for t in (pi / 2 * i / 8 for i in range(1, 9))]
        plate("iron_cast", web, .012, holes=[hole], edge=.002)
        box("iron_cast", (long, .012, .058), (long / 2, -.006, 0), edge=.003)
        box("iron_cast", (.012, high - .012, .076), (.006, -high / 2 - .006, 0), edge=.003)
        for z in (-.026, .026):
            for y in (-.040, -high + .026):
                bolt((.012, y, z), Y90, .018)


def floor():
    # east: five long planks over the brackets; the second last goes round the post
    x0, wide = 1.02, .15
    for i in range(5):
        a, b = x0 + i * wide + .0015, x0 + (i + 1) * wide - .0015
        line = [(a, -1.93), (b, -1.93), (b, .74), (a, .74)]
        if a < PX + .084 and b > PX - .084:
            l, r = PX - .084, PX + .084
            line = [(max(a, r) if b > r else a, -1.93), (b if b > r else min(b, l), -1.93)]
            if b > r:
                line = [(r, -1.93), (b, -1.93), (b, .74), (a, .74), (a, -1.866), (r, -1.866)]
            elif a < l:
                line = [(a, -1.93), (l, -1.93), (l, -1.866), (b, -1.866), (b, .74), (a, .74)]
            else:
                line = [(a, -1.866), (b, -1.866), (b, .74), (a, .74)]
        plate("oak", line, PLANK - .001, (0, 0, BED + PLANK / 2), edge=.004, grain=1)
        mid = (a + b) / 2
        for y in (-1.55, -.85, -.15, .55):
            if abs(mid - PX) < .07:
                continue
            for q in (-.04, .04):
                rivet((mid + q, y, FLOOR - .0005), radius=.008)
    # south: short planks from the beam to the joist, open where the bucket lift goes through
    def row(a, b, n, notch=False):
        w = (b - a) / n
        for i in range(n):
            p, q = a + i * w + .0015, a + (i + 1) * w - .0015
            line = [(p, -1.93), (q, -1.93), (q, -1.168), (p, -1.168)]
            edge = -PX + .084
            if notch and q <= edge:
                line = [(p, -1.866), (q, -1.866), (q, -1.168), (p, -1.168)]
            elif notch and p < edge:
                line = [(edge, -1.93), (q, -1.93), (q, -1.168), (p, -1.168), (p, -1.866), (edge, -1.866)]
            plate("oak", line, PLANK - .001, (0, 0, BED + PLANK / 2), edge=.004, grain=1)
            for y in (-1.205, -1.907):
                if y < -1.9 and notch and p < edge:
                    continue
                for k in (-.04, .04):
                    rivet(((p + q) / 2 + k, y, FLOOR - .0005), radius=.008)
    row(-1.53, HOLE[0] - .008, 7, True)
    row(HOLE[1] + .008, 1.02, 3)
    mid, clear = sum(HOLE) / 2, HOLE[1] - HOLE[0]
    box("oak", (clear + .013, .096, PLANK - .001), (mid, -1.216, BED + PLANK / 2))
    for x in (-.33, -.13, .07, .27, .46):
        rivet((x, -1.205, FLOOR - .0005), radius=.008)
    # iron kerb round the opening, screwed to the plank ends
    for s, x in zip((-1, 1), HOLE):
        box("iron_forged", (.008, .665, .085), (x + s * .004, -1.598, FLOOR - .0025), edge=.002)
        for y in (-1.86, -1.60, -1.34):
            bolt((x, y, FLOOR - .022), towards((-s, 0, 0)), .014)
    box("iron_forged", (clear + .016, .008, .085), (mid, -1.268, FLOOR - .0025), edge=.002)
    # arms
    for y in (-1.55, -.85, -.15, .55):
        bracket((PX + .06, y, BED), (1, 0, 0), .25)
        bracket((PX - .06, y, BED), (-1, 0, 0), .36)


def stanchion(x, y, high=1.05):
    r = .0115
    ball = lambda z, q: [(q * .62, z - q * .80), (q * .92, z - q * .42), (q, z), (q * .92, z + q * .42), (q * .62, z + q * .80)]
    line = [(0, 0), (.0235, 0), (.0235, .007), (.020, .011), (.016, .028), (.0135, .045), (.0185, .050), (.0185, .057), (r, .062)]
    line += [(r, .232)] + ball(.25, .016) + [(r, .268), (r, .30), (.014, .478), (.017, .482), (.017, .488)] + ball(.51, .021) + [(.017, .532), (.017, .538), (.014, .542), (r, .60)]
    line += [(r, .985), (.0165, .990), (.0165, .996)] + ball(high - .024, .024)[:-1] + [(.013, high - .003), (0, high)]
    lathe("iron_forged", line, (x, y, FLOOR), sides=12)


HEIGHTS = ((.25, .007), (.51, .009), (1.026, .0125))


def rails(points, flanges=(None, None), heights=HEIGHTS):
    """Three rails through the balls of stanchions. points: way from corner to corner."""
    for z, r in heights:
        for a, b in zip(points, points[1:]):
            rod("iron_forged", (*a, FLOOR + z), (*b, FLOOR + z), r, sides=10, edge=0)
        for p, out in zip((points[0], points[-1]), flanges):
            if out:
                rosette((*p, FLOOR + z), out, r)


def railing():
    y = -1.905
    for x in (-.93, -.46, .59, .98):
        stanchion(x, y)
    e = 1.725
    rails([(-1.37, y), (1.37, y)], ((1, 0, 0), (-1, 0, 0)), HEIGHTS[:2])
    rails([(1.53, y), (e, y)], ((1, 0, 0), None), HEIGHTS[:2])
    # the hand rail runs over the caps of the front posts and is held there by a short turned foot
    rails([(-PX, y), (e, y)], heights=HEIGHTS[2:])
    for x in (-PX, PX):
        lathe("iron_forged", [(0, 4.710), (.030, 4.710), (.030, 4.724), (.018, 4.729), (.012, 4.744), (.0149, 4.757), (.0221, 4.766), (.024, 4.776), (.0221, 4.786), (.0149, 4.795), (0, 4.800)], (x, y, 0), sides=14)
    rails([(e, y), (e, -1.45)])
    rails([(e, -.91), (e, .70)])
    rails([(e, .70), (1.06, .70)])
    for p in ((e, y), (e, -1.45), (e, -.91), (e, -.37), (e, .16), (e, .70), (1.06, .70)):
        stanchion(*p)
    # west end: under the side beam
    for q in (-1.225, -1.55):
        lathe("iron_forged", [(0, 0), (.036, 0), (.036, .006), (.024, .010), (.016, .028), (.0115, .045), (.0115, .232), (.016, .243), (.016, .257), (.0115, .268), (.0115, .49), (.019, .50), (.019, .52),
                              (.0115, .53), (.0115, .795), (.016, .802), (.024, .818), (.034, .822), (.034, .83), (0, .83)], (-PX, q, FLOOR), sides=14)
    for z, r in HEIGHTS[:2]:
        rod("iron_forged", (-PX, -1.87, FLOOR + z), (-PX, -1.225, FLOOR + z), r, sides=10, edge=0)
        rosette((-PX, -1.87, FLOOR + z), (0, 1, 0), r)
    # toe boards
    for a, b in (((-1.366, -1.8695), (HOLE[0], -1.8695)), ((HOLE[1], -1.8695), (1.366, -1.8695)), ((1.7592, -.90), (1.7592, .72)), ((1.7592, -1.92), (1.7592, -1.46))):
        a, b = V((*a, FLOOR + .045)), V((*b, FLOOR + .045))
        box("oak", (.018, .09, (b - a).length), (a + b) / 2, towards(b - a), edge=.003)


def ladder():
    yc, half = -1.18, .205
    lean = lambda z: 2.235 - (z - 0) * (2.235 - 1.812) / FLOOR
    lo, hi = V((lean(0), 0, .0125)), V((lean(4.62), 0, 4.62))
    d = (hi - lo).normalized()
    for s in (-1, 1):
        off = V((0, yc + s * half, 0))
        a, b = lo + off, hi + off
        turn = Matrix((V((0, 1, 0)), d.cross(V((0, 1, 0))), d)).transposed().to_4x4()
        long = (b - a).length
        rings = [[(x, y, z) for x, y in eight(.036, .074, c)] for z, c in ((0, .003), (.12, .003), (.15, .010), (long - .08, .010), (long - .05, .003), (long - .012, .003), (long, .012))]
        loft("oak", rings, place=at(a, turn), edge=0, grain=2)
        # iron foot with a point, and a hook over the platform's edge
        with placed(a, turn):
            for f in (-1, 1):
                box("iron_forged", (.005, .060, .13), (f * .0205, 0, .062), edge=.0015)
                for z in (.045, .10):
                    rivet((f * .023, 0, z), towards((f, 0, 0)), .007)
            box("iron_forged", (.046, .076, .008), (0, 0, -.004), edge=.002)
        z = FLOOR - .024
        x = lean(z)
        y = yc + s * (half + .024)
        plate("iron_forged", [(1.770, -.042), (1.776, -.042), (1.776, -.008), (x + .015, -.008), (x + .015, .012), (1.770, .012)], .040, (0, y, z), X90, edge=.002)
        bolt((1.776, y, z - .026), Y90, .014)
        # a strap from that arm round the stile
        box("iron_forged", (.050, .006, .040), (x, yc + s * (half + .021), z + .002), edge=.0015)
        bolt((x, yc + s * (half + .024), z + .002), towards((0, s, 0)), .015)
    k = 0
    while .30 + k * .285 < 3.75:
        z = .30 + k * .285
        x = lean(z)
        lathe("oak", [(0, -.226), (.0130, -.226), (.0145, -.2245), (.0145, -.19), (.0165, -.16), (.0175, 0), (.0165, .16), (.0145, .19), (.0145, .2245), (.0130, .226), (0, .226)], (x, yc, z), X90, sides=12)
        if k in (0, 6, 11):    # a rod under the rung holds the stiles together
            rod("iron_forged", (x, yc - .223, z - .045), (x, yc + .223, z - .045), .006, sides=12, edge=0)
            for s in (-1, 1):
                nut((x, yc + s * .223, z - .045), towards((0, s, 0)), .015)
        k += 1


# ------------------------------------------------------------------------------------------------ roof

EAVE, EZ, TOPD = 1.80, 4.95, .455
SLOPE = math.atan(1.05 / (EAVE - .435))
C, S = math.cos(SLOPE), math.sin(SLOPE)
GAUGE, LONG, THICK, WIDE = .12, .30, .009, .22
TILT = THICK / GAUGE            # each slate lies on the one below, so all lean by this
TAIL = LONG * TILT
OVER = TAIL + THICK             # top of a tail above the battens
BATTEN, RAFTER = .022, .085


def far(y, n):
    """Distance from the stack's axis of a point y up the slope and n above the battens."""
    return EAVE + (n - OVER) * S - y * C


def up(d, n):
    """The other way round: how far up the slope that is."""
    return (EAVE + (n - OVER) * S - d) / C


def level(d, n):
    """Its height."""
    return EZ + up(d, n) * S + (n - OVER) * C


def stack(z):
    return .50 - .12 * (z - 4.8) / 1.65


def roof():
    low, high = -BATTEN - RAFTER, -BATTEN
    courses = int(up(TOPD, .02) / GAUGE) + 1
    for k in range(4):          # south, east, north, west
        with placed((0, AX, 0), turned(0, 0, k * pi / 2)), placed((0, -EAVE + OVER * S, EZ - OVER * C), turned(SLOPE)):
            for x in (0, .36, -.36, .74, -.74, 1.12, -1.12, 1.47, -1.47):
                if k == 0 and x == 0:
                    continue    # the head of the bucket lift needs this place
                end = max(.500, abs(x) + .055)
                tail = [(.020, high), (.020, high - .030), (.032, high - .034)]
                tail += [(.032 + .075 * math.sin(t), high - .034 - (RAFTER - .034) * (1 - math.cos(t))) for t in (pi / 2 * i / 6 for i in range(1, 7))]
                line = tail + [(up(end, low), low), (up(end, high), high)]
                plate("oak", line, .060, (x, 0, 0), YZ, edge=.004, rounds=1, grain=0)
            # eaves board with a tilted top, then a batten under the head of every course
            def lath(y, high_, thick, off=0.0):
                a, b = far(y - high_ / 2, 0) - .012, far(y + high_ / 2, 0) - .012
                slab("oak", [(-a, y - high_ / 2), (a, y - high_ / 2), (b, y + high_ / 2), (-b, y + high_ / 2)], thick, at((0, 0, -BATTEN)), edge=0, grain=0)
            lath(.045, .055, BATTEN + .008)
            for i in range(-1, courses):
                head = min(i * GAUGE + LONG, up(TOPD, 0))
                if head - .03 > .10 and (head < up(TOPD, 0) - .001 or i == courses - 1 or i * GAUGE + LONG - GAUGE < up(TOPD, 0)):
                    lath(head - .036, .032, BATTEN - .0015)
            for i in range(-1, courses):
                base = i * GAUGE
                pointy = i in (4, 5, 9, 10)
                half = far(max(base, 0), OVER)
                n = int(half / WIDE) + 2
                for j in range(-n, n + 1):
                    m = (j + .5 * (i % 2)) * WIDE
                    w = WIDE / 2 - .0012
                    if pointy:
                        line = [(m - w, .052), (m - w * .62, .021), (m, 0), (m + w * .62, .021), (m + w, .052)]
                    else:
                        line = [(m - w, .012), (m - w + .012, 0), (m + w - .012, 0), (m + w, .012)]
                    line += [(m + w, LONG), (m - w, LONG)]
                    if base < 0:
                        line = clip(line, 0, -1, base)
                    line = clip(line, 0, 1, up(TOPD, .02) - base)
                    for s in (-1, 1):
                        line = clip(line, s, C, far(base, OVER) - .004)
                    if len(line) < 3 or max(p[0] for p in line) - min(p[0] for p in line) < .035 or max(p[1] for p in line) - min(p[1] for p in line) < .03:
                        continue
                    lift = dice().uniform(0, .0007)
                    shell("slate", line, THICK - .0008, at((0, base, TAIL + lift), turned(-math.asin(TILT))), grain=1)
                    head = max(p[1] for p in line)
                    mid = [p[0] for p in line if p[1] > head - .001]
                    if head > LONG - .001 and max(mid) - min(mid) > .06:
                        kit._repeat(("slate peg",), lambda: lathe("oak_dark", [(0, 0), (.0045, 0), (.0055, .034)], sides=4),
                                    at(((min(mid) + max(mid)) / 2, base + LONG - .0135, -.032)))
            # lead over the hips and round the top
            y0, y1 = -.004, up(.455, OVER)
            for s in (-1, 1):
                line = [(s * far(y0, OVER), y0), (s * far(y1, OVER), y1), (s * (far(y1, OVER) - .085), y1), (s * (far(y0, OVER) - .085), y0)]
                slab(LEAD, line[::s], .003, at((0, 0, OVER + .0015)), edge=0, grain=1)
            y0 = up(.625, OVER)
            a, b = far(y0, OVER) + .002, far(y1, OVER) + .002
            slab(LEAD, [(-a, y0), (a, y0), (b, y1), (-b, y1)], .003, at((0, 0, OVER + .005)), edge=0, grain=0)
        # hip rafter, and the lead roll on top of the hip
        with placed((0, AX, 0), turned(0, 0, k * pi / 2)):
            n = -BATTEN - .022
            for_line = lambda d, n: V((d, -d, level(d, n)))
            deep = .105
            down = V((0, 0, -deep / 2 / math.cos(math.atan(math.tan(SLOPE) / math.sqrt(2)))))
            timber("oak", for_line(1.755, n) + down, for_line(.515, n) + down, .064, deep, ((.10, 2.0),), .010)
            a, b = for_line(1.802, OVER + .012), for_line(.50, OVER + .012)
            way = towards(b - a)
            lathe(LEAD, [(0, -.012), (.014, -.010), (.023, 0), (.023, (b - a).length), (0, (b - a).length)], a, way, sides=16, edge=.001)
            for q in (.13, .40, .67, .93):
                p = a + (b - a) * q
                tube("iron_forged", p, p + (b - a).normalized() * .026, .0265, .021, sides=14, edge=0)
        # cast curb on which the rafters lean round the stack
        with placed((0, AX, 0), turned(0, 0, k * pi / 2)):
            mid = level(.483, (low + high) / 2) - .005
            box("iron_cast", (.966, .028, .125), (0, -.484, mid), edge=.004)
            for x in (-.42, -.30, .30, .42):
                bolt((x, -.470, mid), towards((0, 1, 0)), .018)
    collar()


def collar():
    """Lead from the square of the roof up to the round stack, held by a band with a bolt."""
    n = 64

    def square(h, z):
        return [(h / max(abs(math.cos(t)), abs(math.sin(t))) * math.cos(t), h / max(abs(math.cos(t)), abs(math.sin(t))) * math.sin(t), z) for t in (2 * pi * i / n for i in range(n))]

    def ring(r, z):
        return [(r * math.cos(t), r * math.sin(t), z) for t in (2 * pi * i / n for i in range(n))]

    def between(a, b, q, z):
        return [(p[0] + (o[0] - p[0]) * q, p[1] + (o[1] - p[1]) * q, z) for p, o in zip(a, b)]
    outer = [(.53, .012), (.49, .013)]
    foot = [square(d, level(d, OVER + e)) for d, e in outer]
    z0, z1 = foot[1][0][2], 6.115
    r1 = stack(z1) + .016
    a, b = square(.49, 0), ring(r1, 0)
    rise = [between(a, b, math.sin(q * pi / 2), z0 + (z1 - z0) * q ** 1.6) for q in (i / 7 for i in range(1, 8))]
    rings = foot + rise + [ring(stack(6.20) + .016, 6.20), ring(stack(6.206) + .008, 6.206), ring(stack(6.1) + .008, 6.1), square(.470, level(.470, OVER + .008))]
    with placed((0, AX, 0)):
        loft(LEAD, rings, closed=True, edge=0, grain=2)
        r = lambda z: stack(z) + .016
        lathe("iron_forged", [(r(6.13), 6.13), (r(6.13) + .006, 6.13), (r(6.17) + .006, 6.17), (r(6.17), 6.17)], sides=72, edge=.001)
        x = r(6.15)
        for s in (-1, 1):   # the ears of the band, drawn together at the south
            box("iron_forged", (.007, .034, .038), (s * .012, -x - .019, 6.15), edge=.002)
            nut((s * .0155, -x - .022, 6.15), towards((s, 0, 0)), .014)
        rod("iron_forged", (-.012, -x - .022, 6.15), (.012, -x - .022, 6.15), .005, sides=10, edge=0)


# ------------------------------------------------------------------------------------------------ tools and slag

def rack():
    x, y0, y1 = PX, .34, .97
    # upper rail from the post to a turned iron standard, hooks on it, and a tray for the points below
    top = 1.98
    box("oak", (.05, y1 - y0 - .02, .085), (x, (y0 + y1) / 2 + .01, top), edge=.008)
    box("iron_forged", (.10, .008, .12), (x, y1 - .004, top), edge=.002)
    for s in (-1, 1):
        box("iron_forged", (.008, .13, .05), (x + s * .029, y1 - .068, top), edge=.002)
        for q in (.045, .10):
            bolt((x + s * .033, y1 - q, top), towards((s, 0, 0)), .014)
    lathe("iron_forged", [(0, 0), (.075, 0), (.075, .010), (.045, .018), (.026, .040), (.020, .075), (.026, .082), (.026, .094), (.0155, .102), (.0140, .60), (.021, .607), (.021, .640), (.0140, .647), (.0135, 1.20), (.021, 1.208), (.025, 1.225), (.021, 1.242),
                          (.0135, 1.25), (.0135, 1.90), (.024, 1.912), (.024, 1.9375), (.013, 1.9375), (.013, 2.0225), (.024, 2.0225), (.024, 2.030), (.012, 2.040), (.020, 2.056), (.024, 2.074), (.018, 2.092), (0, 2.100)], (x, y0 + .035, 0), sides=24, edge=0)
    for q in (0, 1, 2):
        a = 2 * pi * q / 3 + .3
        bolt((x + .058 * math.cos(a), y0 + .035 + .058 * math.sin(a), .010), size=.013)
    # lower iron with a notch for each
    z, places = .62, [.52, .67, .82]
    front = x + .105
    line = [(x - .008, y0 + .055), (front, y0 + .055)]
    for p in places:
        line += [(front, p - .020), (front - .020, p - .012), (front - .040, p - .012), (front - .052, p), (front - .040, p + .012), (front - .020, p + .012), (front, p + .020)]
    line += [(front, y1 - .05), (x + .06, y1), (x - .05, y1), (x - .05, y1 - .05)]
    plate("iron_forged", line, .010, (0, 0, z), edge=.002)
    box("iron_forged", (.12, .008, .06), (x + .005, y1 - .004, z - .034), edge=.002)
    for s in (-.035, .045):
        bolt((x + s, y1 - .008, z - .036), towards((0, -1, 0)), .015)
    # hooks and irons
    hang = x + .064
    for i, p in enumerate(places):
        hook = [(x + .025, p, top + .012), (x + .045, p, top + .012), (x + .058, p, top + .006), (x + .066, p, top - .008), (x + .074, p, top - .010), (x + .082, p, top + .002), (x + .084, p, top + .018)]
        sweep("iron_forged", hook, .005, round_=1)
        lathe("iron_forged", [(0, 0), (.014, 0), (.014, .004), (.006, .007)], (x + .025, p, top + .012), Y90, sides=16, edge=.0008)
        eye = V((x + .070, p, top - .036))
        with placed(eye):
            ring = [(0, .026 * math.sin(t), .026 * math.cos(t)) for t in (2 * pi * q / 24 for q in range(24))]
            sweep("iron_forged", ring, .0055, closed=True, round_=1)
            lathe("iron_forged", [(0, 0), (.008, .002), (.0125, .010), (.0125, .016), (.008, .022), (.008, .04)], (0, 0, -.063), sides=16)
            lathe("oak_dark", [(0, 0), (.012, 0), (.0165, .015), (.0145, .06), (.017, .14), (.0145, .20), (.0115, .215), (0, .215)], (0, 0, -.278), sides=20, edge=.001)
            for q in (-.284, -.069):
                lathe("iron_forged", [(0, 0), (.0135, 0), (.0135, .007), (0, .007)], (0, 0, q), sides=20, edge=.001)
            twisted("iron_forged", (0, 0, -.44), (0, 0, -.284), .013, 1.5)
            rod("iron_forged", (0, 0, -1.33), (0, 0, -.44), .0075, sides=14, edge=0)
            lathe("iron_forged", [(.0075, 0), (.0115, .004), (.0115, .012), (.0075, .016)], (0, 0, -.448), sides=16)
            if i == 0:      # poker with a side hook
                lathe("iron_forged", [(0, 0), (.002, .01), (.0085, .10), (.0075, .13)], (0, 0, -1.46), sides=14)
                sweep("iron_forged", [(0, 0, -1.30), (.010, 0, -1.325), (.03, 0, -1.342), (.046, 0, -1.330), (.052, 0, -1.305)], .006, round_=1)
            elif i == 1:    # rake
                box("iron_forged", (.090, .125, .008), (.034, 0, -1.335), edge=.002)
                lathe("iron_forged", [(.0075, 0), (.014, 0), (.014, .012), (.0075, .03)], (0, 0, -1.331), sides=16, edge=.001)
            else:           # skimmer, a dished plate with holes
                holes = [circle(.0045, 10, (.028 * math.cos(q), .028 * math.sin(q))) for q in (2 * pi * h / 6 for h in range(6))] + [circle(.0045, 10)]
                plate("iron_forged", circle(.056, 40), .006, (.007, 0, -1.385), Y90, holes=holes, edge=.0015)
                box("iron_forged", (.006, .018, .07), (.0008, 0, -1.33), edge=.001)
                for q in (-1.345, -1.365):
                    rivet((-.002, 0, q + .02), towards((-1, 0, 0)), .005)


def slag_cart():
    yc, gauge = AX, .30
    x0, x1 = 1.275, 2.535
    for i in range(5):
        x = x0 + .09 + i * (x1 - x0 - .18) / 4
        box("oak_dark", (.10, .50, .050), (x, yc, .025), edge=.006)
        for s in (-1, 1):
            for q in (-.030, .030):
                bolt((x, yc + s * gauge / 2 + q, .056), size=.011, washer=False)
                box("iron_forged", (.022, .020, .006), (x, yc + s * gauge / 2 + q, .053), edge=.001)
    rail = [(-.022, 0), (.022, 0), (.022, .005), (.005, .009), (.005, .026), (.011, .030), (.011, .040), (-.011, .040), (-.011, .030), (-.005, .026), (-.005, .009), (-.022, .005)]
    for s in (-1, 1):
        y = yc + s * gauge / 2
        plate("steel", rail, x1 - x0, ((x0 + x1) / 2, y, .050), YZ, edge=.0015, grain=2)
        for x, q in ((x0 + .02, 1), (x1 - .02, -1)):       # stops
            plate("iron_forged", [(0, 0), (.045 * q, 0), (.012 * q, .075), (0, .075)][::q], .022, (x - q * .012, y, .090), X90, edge=.003)
    r, wheel_x = .070, .150
    deck = .090 + r
    with moving("slag_cart", (1.575, yc, 0), slide="x", amount=.55):
        for a in (-1, 1):
            rod("steel", (a * wheel_x, -gauge / 2 - .045, deck), (a * wheel_x, gauge / 2 + .045, deck), .011, sides=16)
            for s in (-1, 1):
                with placed((a * wheel_x, s * gauge / 2, deck), turned(-s * pi / 2)):   # z looks outwards
                    lathe("iron_cast", [(.011, -.024), (.024, -.024), (.024, -.012), (.052, -.006), (.058, -.0205), (.081, -.0205), (.083, -.0165), (.081, -.013), (r + .001, -.0125), (r, .014), (.058, .014), (.054, .004), (.024, .004), (.024, .020), (.011, .020), (.011, -.024)], sides=32)
                    lathe("iron_forged", [(0, .040), (.017, .040), (.017, .046), (.010, .050), (0, .050)], sides=16)
                # axle box in a horn plate that hangs from the side beam
                y = s * (gauge / 2 + .032)
                plate("iron_forged", [(-.045, .075), (-.020, .020), (-.022, -.020), (.022, -.020), (.020, .020), (.045, .075)], .010, (a * wheel_x, y, deck), X90, edge=.002)
                for q in (-.028, .028):
                    bolt((a * wheel_x + q, y + s * .005, deck + .063), towards((0, s, 0)), .011)
        for s in (-1, 1):
            box("iron_forged", (.48, .012, .038), (0, s * (gauge / 2 + .021), deck + .062), edge=.002)
        for a in (-1, 1):
            box("iron_forged", (.012, gauge + .030, .038), (a * .234, 0, deck + .062), edge=.002)
            lathe("iron_cast", [(0, 0), (.026, 0), (.026, .006), (.013, .012), (.013, .030), (.030, .036), (.030, .044), (.024, .048), (0, .049)], (a * .240, 0, deck + .062), Y90 if a > 0 else turned(0, -pi / 2), sides=24, edge=.001)
        # the tub: four riveted plates that lean out, a rolled rim, straps on the corners
        base, top = deck + .083, deck + .375
        lx, ly, ux, uy = .185, .140, .275, .200
        ring = lambda x, y, z: [(x, y, z), (-x, y, z), (-x, -y, z), (x, -y, z)]
        t = .007
        loft("iron_forged", [ring(lx, ly, base), ring(ux, uy, top), ring(ux - t, uy - t, top), ring(lx - t, ly - t, base + t)], edge=.002)
        for s in (-1, 1):
            box("iron_forged", (.40, .030, .012), (0, s * .125, base - .004), edge=.002)
        rim = []
        for cx, cy, q in ((ux, uy, 0), (-ux, uy, 1), (-ux, -uy, 2), (ux, -uy, 3)):
            rim += [(cx - math.copysign(.02, cx) + .022 * math.cos(q * pi / 2 + v), cy - math.copysign(.02, cy) + .022 * math.sin(q * pi / 2 + v), top) for v in (pi / 2 * h / 5 for h in range(6))]
        sweep("iron_forged", rim, .0085, closed=True, round_=2)
        for sx in (-1, 1):
            for sy in (-1, 1):
                a, b = V((sx * lx, sy * ly, base + .005)), V((sx * ux, sy * uy, top - .012))
                w = .034
                for along, out in ((V((-sx, 0, 0)), V((0, sy, 0))), (V((0, -sy, 0)), V((sx, 0, 0)))):
                    slope = (b - a).normalized()
                    n = along.cross(slope).normalized()
                    n = n if n.dot(out) > 0 else -n
                    loft("iron_forged", [[p, p + along * w, p + along * w + n * .005, p + n * .005] for p in (a, b)], edge=.0012, grain=2)
                    for q in (.08, .30, .52, .74, .93):
                        rivet(a + (b - a) * q + along * .019 + n * .005, towards(n), .0065)
        # slag: still red under a broken crust
        fill = top - .055
        fx, fy = ux - .026, uy - .022
        box("hot_red", (2 * fx, 2 * fy, .02), (0, 0, fill - .016), edge=.004)
        crust(fx, fy, fill - .006)
        # handle to the east
        for s in (-1, 1):
            sweep("iron_forged", [(ux - .045, s * .12, top - .15), (ux + .03, s * .12, top - .135), (ux + .10, s * .12, top - .05), (ux + .135, s * .12, top + .03)], .009, round_=2)
            plate("iron_forged", circle(.024, 20), .006, (ux - .044, s * .12, top - .150), towards((1, 0, -.3)), edge=.0015)
        rod("oak_dark", (ux + .135, -.105, top + .03), (ux + .135, .105, top + .03), .0155, sides=20, edge=.003)
        rod("iron_forged", (ux + .135, -.145, top + .03), (ux + .135, .145, top + .03), .0095, sides=16)
        for s in (-1, 1):
            lathe("iron_forged", [(.0095, 0), (.016, .003), (.018, .010), (.014, .018), (0, .021)], (ux + .135, s * .136, top + .03), towards((0, s, 0)), sides=16)


def crust(fx, fy, z):
    """Cooled skin in pieces: a grid with moved corners, each piece pulled in a little, so that the glow shows between."""
    nx, ny = 6, 4
    spots = {}
    for i in range(nx + 1):
        for j in range(ny + 1):
            mx = 0 if i in (0, nx) else dice().uniform(-.036, .036)
            my = 0 if j in (0, ny) else dice().uniform(-.036, .036)
            spots[i, j] = V((-fx + 2 * fx * i / nx + mx, -fy + 2 * fy * j / ny + my))
    for i in range(nx):
        for j in range(ny):
            ring = [spots[i, j], spots[i + 1, j], spots[i + 1, j + 1], spots[i, j + 1]]
            mid = sum(ring, V((0, 0))) / 4
            wide = []
            for a, b in zip(ring, ring[1:] + ring[:1]):     # broken edges
                wide += [a, (a + b) / 2 + V((dice().uniform(-.011, .011), dice().uniform(-.011, .011)))]
            pull = dice().uniform(.84, .93)
            slab("slate", [tuple(mid + (p - mid) * pull) for p in wide], dice().uniform(.014, .024), at((0, 0, z - .004), turned(dice().uniform(-.05, .05), dice().uniform(-.05, .05))), edge=.004, rounds=2)


# ------------------------------------------------------------------------------------------------ the key part

KEY = (1.05, -2.05, 1.65)


def key_cage():
    with placed(KEY):
        n, h = 8, .205
        # cup and cap, cast, with a bronze gear between bars and cap
        lathe("iron_cast", [(0, -.300), (.012, -.298), (.020, -.285), (.014, -.272), (.024, -.262), (.036, -.258), (.036, -.250), (.050, -.240), (.105, -.228), (.150, -.222), (.158, -.216), (.158, -.204), (.150, -.200), (.112, -.200), (.104, -.206), (0, -.206)], sides=48)
        lathe("iron_cast", [(0, .206), (.104, .206), (.112, .200), (.150, .200), (.158, .204), (.158, .216), (.150, .222), (.120, .230), (.075, .262), (.045, .300), (.030, .318), (.030, .326), (0, .326)], sides=48)
        wheel("bronze", 16, .005, .010, (0, 0, .333))
        lathe("bronze", [(0, .336), (.020, .336), (.020, .344), (.009, .350), (.009, .358), (.018, .366), (.021, .378), (.015, .392), (.005, .404), (0, .412)], sides=24)
        for z in (-.198, .198):
            tube("bronze", (0, 0, z - .004), (0, 0, z + .004), .156, .118, sides=64)
        line = [(.139 + .036 * math.sin(pi * i / 14), -h + 2 * h * i / 14) for i in range(15)]
        for i in range(n):
            a = 2 * pi * (i + .5) / n
            sweep("iron_forged", [(r * math.cos(a), r * math.sin(a), z) for r, z in line], .0055, round_=1)
            for s in (-1, 1):   # small collars where a bar goes into its ring
                lathe("iron_forged", [(.0055, 0), (.0105, 0), (.0105, .006), (.0055, .010)], (.1400 * math.cos(a), .1400 * math.sin(a), s * .194), towards((0, 0, -s)), sides=14)
        for z in (-.112, .112):     # two hoops, clear of the wheels behind them
            r = .139 + .036 * math.sin(pi * (z + h) / 2 / h) + .0055
            tube("iron_forged", (0, 0, z - .0045), (0, 0, z + .0045), r + .005, r - .0005, sides=48, edge=.001)
            for i in range(n):
                a = 2 * pi * (i + .5) / n
                rivet(((r + .005) * math.cos(a), (r + .005) * math.sin(a), z), towards((math.cos(a), math.sin(a), 0)), .0045)
        # two forged arms to the post, one above and one below, ending on one long plate
        face = V((1.37 - KEY[0], PS - KEY[1], 0))
        box("iron_forged", (.010, .070, .60), face + V((-.005, 0, 0)), edge=.003)
        for z in (-.265, -.13, .13, .265):
            bolt(face + V((-.010, 0, z)), towards((-1, 0, 0)), .020)
        d = V((face.x, face.y, 0)).normalized()
        for s in (-1, 1):
            start = d * .154 + V((0, 0, s * .210))
            end = face + V((-.010, 0, s * .210))
            flat = [(-.004, -.012), (.004, -.012), (.004, .012), (-.004, .012)]
            sweep("iron_forged", [start, (start + end) / 2, end], flat, edge=.0015)
            # stay in the shape of a quarter arch
            low = face + V((-.010, 0, s * .075))
            path = [low + V(((start.x + .02 - low.x) * (1 - math.cos(t)), (start.y - low.y) * (1 - math.cos(t)), (s * .2 - s * .075) * math.sin(t))) for t in (pi / 2 * i / 10 for i in range(11))]
            path = [p + V((-.006, 0, 0)) for p in path]
            sweep("iron_forged", path, .005, round_=1)
            for p, out in ((path[0] + V((.006, 0, s * .012)), (-1, 0, 0)), (path[-1] + V((-.02, 0, 0)), None)):
                if out:     # a clip holds its foot on the plate
                    box("iron_forged", (.012, .026, .016), p + V((-.006, 0, 0)), edge=.0025)
        mark("light_1", (0, 0, 0))


def wheel(surface, teeth, m, thick, place=(0, 0, 0), turn=None, spokes=0, hub=.008, rim=.006, phase=0, edge=.0005):
    """A small clock wheel: pointed teeth and openings like church windows between thin spokes."""
    r = teeth * m / 2
    line = [(q * math.cos(a), q * math.sin(a)) for i in range(teeth)
            for f, q in ((-.60, r - 1.2 * m), (-.46, r - .1 * m), (-.17, r + .92 * m), (.17, r + .92 * m), (.46, r - .1 * m), (.60, r - 1.2 * m))
            for a in (2 * pi * i / teeth + phase + pi / teeth * f,)]
    holes, inner = [], r - 1.2 * m - rim
    for i in range(spokes):
        a, half = 2 * pi * (i + .5) / spokes, pi / spokes
        g = .0022
        hole = [(inner * math.cos(a + q), inner * math.sin(a + q)) for q in ((half - g / inner) * (k / 5 - 1) for k in range(11))]
        for q, f in ((half - g / (hub * 2.2), 2.2), (0, 1.35), (-half + g / (hub * 2.2), 2.2)):
            hole.append((hub * f * math.cos(a + q), hub * f * math.sin(a + q)))
        holes.append(hole)
    with placed(place, turn):
        plate(surface, line, thick, holes=holes, edge=edge, rounds=1)
        h = thick / 2
        lathe(surface, [(0, -h - .003), (hub * .8, -h - .003), (hub, -h - .0015), (hub, h + .0015), (hub * .8, h + .003), (0, h + .003)], sides=20)


def key_clock():
    """The heart itself: a glowing core between two skeleton plates, a wheel before and one behind it, four small
    wheels round them, a balance above."""
    m = .0035
    big, small = 48, 12
    gap = (big + small) * m / 2
    front, face = .058, .078
    # where the small wheels stand, seen from the south
    seats = [(gap * math.cos(a), gap * math.sin(a)) for a in map(math.radians, (58, 122, 238, 302))]
    with placed(KEY):
        base = -.206
        lathe("bronze", [(0, base), (.112, base), (.112, base + .006), (.104, base + .010), (.098, base + .018), (0, base + .018)], sides=48)
        lift = base + .018
        spring = .215
        half = .096
        for s in (-1, 1):       # skeleton plates like church windows
            pointed_frame("bronze", 2 * half, spring, .008, .004, (0, s * face, lift), X90, sharp=.92, steps=12, edge=.0008)
            with placed((0, s * face, 0)):
                bar = [(-half - .001, -.003), (-.014, -.0035)] + [(.011 * math.cos(t), .011 * math.sin(t)) for t in (pi + .4 + (pi - .8) * q / 8 for q in range(9))]
                bar += [(.014, -.0035), (half + .001, -.003), (half + .001, .003), (.014, .0035)] + [(.011 * math.cos(t), .011 * math.sin(t)) for t in (.4 + (pi - .8) * q / 8 for q in range(9))] + [(-.014, .0035), (-half - .001, .003)]
                plate("bronze", bar, .0035, turn=X90, edge=.0006)
                lathe("brass", [(0, 0), (.0085, 0), (.0085, .003), (.006, .005), (0, .005)], (0, s * .0017, 0), towards((0, s, 0)), sides=20)
                for x in (-half - .004, half + .004):
                    for z in (-.15, .012):
                        rivet((x, s * .002, z), towards((0, s, 0)), .0032, "steel")
                # arms that hold the small wheels, from the plate's edge
                for x, z in seats:
                    e = math.copysign(half + .001, x)
                    if z > 0:
                        r = 2 * half * .92
                        e = math.copysign(math.sqrt(r * r - (z - lift - spring) ** 2) - (r - half) + .001, x)
                    tab = V((x, 0, z))
                    box("bronze", (abs(e - x), .003, .006), ((e + x) / 2, 0, z), edge=.0006)
                    rod("bronze", (x, -.0025, z), (x, .0025, z), .0075, sides=18, edge=.0005)
                    lathe("brass", [(0, 0), (.0045, 0), (.0045, .002), (0, .003)], (x, s * .0025, z), towards((0, s, 0)), sides=12)
        for x in (-half - .004, half + .004):   # pillars between the plates
            for z in (-.15, .012):
                lathe("bronze", [(0, -.076), (.004, -.076), (.004, -.064), (.007, -.060), (.004, -.055), (.0032, 0), (.004, .055), (.007, .060), (.004, .064), (.004, .076), (0, .076)], (x, 0, z), X90, sides=12)
        # bridge from tip to tip that holds the balance
        peak = lift + tip(2 * half, spring, .92)
        box("bronze", (.012, 2 * face + .004, .004), (0, 0, peak + .010), edge=.0008)
        rod("bronze", (0, 0, peak + .005), (0, 0, peak + .012), .006, sides=16, edge=.0005)
    # the core: a ribbed drop on the arbor of the two great wheels
    with moving("heart_core", KEY, spin="y", ratio=1):
        for s, turn in ((-1, X90), (1, turned(-pi / 2))):
            lathe("heart", [(.0335, 0), (.032, .010), (.025, .021), (.014, .029), (.005, .0315), (.005, .040)], (0, 0, 0), turn, sides=20)
            rod("steel", (0, s * .036, 0), (0, s * (face + .003), 0), .003, sides=12, edge=0)
            wheel("brass", big, m, .005, (0, s * front, 0), X90, spokes=6, hub=.010, rim=.006)
            lathe("bronze", [(.003, 0), (.010, 0), (.012, .003), (.006, .012), (.003, .013)], (0, s * .034, 0), towards((0, s, 0)), sides=16)
        for q in range(10):     # ribs like the lines of a dome
            a = 2 * pi * q / 10
            sweep("bronze", [(.0365 * math.cos(t) * math.cos(a), .0375 * math.sin(t), .0365 * math.cos(t) * math.sin(a)) for t in (-1.3 + 2.6 * k / 10 for k in range(11))], .0021, round_=0)
        tube("bronze", (0, -.003, 0), (0, .003, 0), .0405, .0345, sides=40, edge=.0008)
    for i, (x, z) in enumerate(seats):
        with moving(f"heart_wheel_{i + 1}", (KEY[0] + x, KEY[1], KEY[2] + z), spin="y", ratio=-big / small):
            rod("steel", (0, -face, 0), (0, face, 0), .0026, sides=10, edge=0)
            way = math.atan2(-z, -x)
            tooth = (math.atan2(z, x) * big / (2 * pi)) % 1     # where the great wheel's teeth stand on this line
            for s in (-1, 1):   # a tooth of the small wheel looks into a gap of the great one
                wheel("steel", small, m, .007, (0, s * front, 0), X90, hub=.007, phase=way + (tooth - .5) * 2 * pi / small)
            wheel("bronze", 30, .0022, .004, (0, .040 if i % 2 else -.040, 0), X90, spokes=5, hub=.006, rim=.004, edge=0)
    # the balance hangs under the bridge
    with moving("heart_balance", (KEY[0], KEY[1], KEY[2] + peak - .012), swing="z", amount=1.2):
        tube("brass", (0, 0, -.003), (0, 0, .003), .036, .031, sides=40, edge=.0006)
        for a in (0, pi / 2):
            box("brass", (.063, .004, .003), (0, 0, 0), turned(0, 0, a), edge=.0005)
        rod("steel", (0, 0, -.018), (0, 0, .018), .002, sides=10, edge=0)
        for a in range(8):
            q = 2 * pi * a / 8 + pi / 8
            rivet((.036 * math.cos(q), .036 * math.sin(q), 0), towards((math.cos(q), math.sin(q), 0)), .003, "steel")


def make():
    posts()
    beams()
    for a, b, shift in (((-PX, PS + .08, 1.00), (-PX, PN - .08, 3.32), -.021), ((-PX, PS + .08, 3.32), (-PX, PN - .08, 1.00), .021)):
        tie_rod(a, b, shift)
    floor()
    railing()
    ladder()
    roof()
    rack()
    slag_cart()
    key_cage()
    key_clock()
