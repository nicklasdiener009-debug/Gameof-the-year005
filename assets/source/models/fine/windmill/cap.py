"""The cap: a pointed hood of slates on eight posts, open between them, so that one sees the brake wheel take the wallower
along. It stands on two long beams that run out to the tail wheel and rests on the curb with a ring of rollers. All of it
is built round the axis of the tower, so that it could turn."""
from hearth import drive
from hearth.frame import band, carved, forged
from parts.shared import *
from windmill.cover import cover
from windmill.sizes import *

GROUND = False
K = 1 / math.cos(pi / 8)
LOW_ = SHEERS - SHEER_HIGH                  # underside of the beams
PLATE = 20.62                               # underside of the ring on the posts
# the hood: radius to the middle of a side, height
HOOD = [(2.30, 20.72), (2.02, 20.98), (1.76, 21.38), (1.45, 22.02), (1.12, 22.78), (.78, 23.62), (.44, 24.46), (.15, 25.12)]
TIE = V((0, 0, 1))


def ring(r, k, z=0.0):
    a = pi / 4 * (k + .5)
    return V((r * K * math.cos(a), r * K * math.sin(a), z))


def rollers():
    """Sixteen iron rollers in a cage between the curb and the ring under the beams."""
    r, z = 1.60, CURB + .070
    tube("iron_forged", (0, 0, LOW_ - .020), (0, 0, LOW_), 1.72, 1.46, 72, 0)
    for q in (1.525, 1.675):
        coarse(tube("iron_forged", (0, 0, z - .016), (0, 0, z + .016), q + .004, q - .004, 64, 0), 2)
    for i in range(16):
        with placed((0, 0, 0), turned(0, 0, 2 * pi * (i + .5) / 16)):
            lathe("steel", [(0, -.062), (.060, -.062), (.0695, -.054), (.0695, .054), (.060, .062), (0, .062)], (r, 0, z), Y90, sides=20)
            rod("iron_forged", (r - .095, 0, z), (r + .095, 0, z), .014, 10, 0)


def frame():
    mid = (SHEERS + LOW_) / 2
    w = .18
    for s in (-1, 1):
        carved((s * SHEER, -CAP - .46, mid), (s * SHEER, TAIL.y + .42, mid), w, SHEER_HIGH)
        for t in (-1, 1):                                   # what crosses them: housed pieces, held by straps
            carved(*((V((s * (SHEER + w / 2), t * SHEER, mid)), V((s * (CAP + .20), t * SHEER, mid)))), .16, SHEER_HIGH, (False, True))
        timber("oak", (s * .985, -SHEER + .08, mid), (s * .985, SHEER - .08, mid), .15, SHEER_HIGH, .014, .08)
    for y in (-CAP, -SHEER, SHEER, CAP, 3.05, TAIL.y):
        timber("oak", (-SHEER + w / 2, y, mid), (SHEER - w / 2, y, mid), .15, SHEER_HIGH - .02, .014, .10)
        for s in (-1, 1):
            for q in (-.05, .05):
                peg((s * (SHEER + w / 2), y + q * .6, mid + q), (s, 0, 0), .014, .006) if abs(y) != SHEER else None
    for s in (-1, 1):                                       # slanting pieces between the feet of the posts
        for t in (-1, 1):
            a, b = V((s * (SHEER + .10), t * (CAP - .09), mid)), V((s * (CAP - .09), t * (SHEER + .10), mid))
            timber("oak", a, b, .14, SHEER_HIGH - .02, .014, .10)
    for k in range(8):
        p = ring(CAP, k)
        turn = turned(0, 0, pi / 4 * (k + .5))
        with placed(p, turn):
            drive.stopped("oak", .165, .165, SHEERS, PLATE, off=.024, stop=.14)
            for z in (SHEERS + .10, 18.42, 19.36):
                if z != 18.42:
                    drive.band(.165, .165, .045, (0, 0, z), nails=z < 18)
    # the ring they carry
    for k in range(8):
        with placed((0, 0, 0), turned(0, 0, pi / 4 * k)):
            r1, r0 = CAP + .10, CAP - .12
            plate("oak", [(r0, -r0 * HALF + .001), (r1, -r1 * HALF + .001), (r1, r1 * HALF - .001), (r0, r0 * HALF - .001)], EAVES - PLATE, (0, 0, (PLATE + EAVES) / 2), edge=.010, rounds=1, grain=1)
            r2 = r1 + .05
            plate("oak_dark", [(r1 - .05, -(r1 - .05) * HALF), (r2, -r2 * HALF + .001), (r2, r2 * HALF - .001), (r1 - .05, (r1 - .05) * HALF)], .05, (0, 0, EAVES + .026), edge=.008, rounds=1, grain=1)


def bays():
    """In each bay two curved braces that meet in a point, below them a rail and a few forged bars. The front bay lets
    the windshaft through, and those beside the tail its beams."""
    clear = 2 * CAP * HALF - .168
    spring = PLATE - tip(clear, 0, 1.0) - .10
    for k in range(8):
        a = pi / 4 * k
        with placed((CAP * math.cos(a), CAP * math.sin(a), 0), turned(0, 0, a + pi / 2)):     # x along the bay, out to -y
            line = pointed(clear, spring, 12, 1.0)
            over = [(-clear / 2, PLATE - .002), (0, PLATE - .002)]
            m = len(line) // 2
            band_ = outward(line, .105)
            for s in (-1, 1):
                out = [p for p in band_[:m + 1] if p[0] > -clear / 2 + .001 and p[1] < PLATE - .004]
                first = next(i for i, p in enumerate(band_) if p[0] > -clear / 2 + .001)
                p, q = band_[first - 1] if first else line[0], band_[first]
                shape = line[:m] + [(-.001, line[m][1]), (-.001, PLATE - .003)] + ([(out[-1][0] + .02, PLATE - .003)] if out else []) + out[::-1] + [(-clear / 2, out[0][1] - .16)]
                shape = flat([(-s * x, z) for x, z in shape])
                plate("oak", shape if s > 0 else shape[::-1], .085, (0, 0, 0), FRONT, edge=.007, rounds=1, grain=1)
                peg((s * (clear / 2 - .035), -.0425, spring + .10), (0, -1, 0), .013, .006)
            if k == 6:
                continue
            top = 18.36
            timber("oak", (-clear / 2 - .01, 0, top), (clear / 2 + .01, 0, top), .075, .060, .010, .06)
            for z in (SHEERS + .06, top - .16):
                forged([(-clear / 2, 0, z), (clear / 2, 0, z)], (0, 1, 0), .022, .009, edge=0)
            n = 8
            w = clear / n
            for i in range(n + 1):
                x = -clear / 2 + w * i
                if 0 < i < n:
                    kit.box("iron_forged", (.011, .011, top - .15 - SHEERS - .06), (x, 0, (top - .15 + SHEERS + .06) / 2), edge=0)
                    band((x, 0, SHEERS + .32), TIE, (1, 0, 0), .011, .011, .028, .005)
                if i < n:
                    forged([(x + w / 2 + p, 0, q) for p, q in [(-w / 2 + .004, top - .165)] + pointed(w - .008, top - .155, 4, .85) + [(w / 2 - .004, top - .165)]], (0, 1, 0), .010, .007, edge=0)


def hood():
    run = 0
    for i, ((r0, z0), (r1, z1)) in enumerate(zip(HOOD, HOOD[1:])):
        slope, long = math.atan2(z1 - z0, r0 - r1), math.hypot(z1 - z0, r0 - r1)
        rows = max(1, round(long / .235))
        for k in range(8):
            with placed((0, 0, 0), turned(0, 0, pi / 4 * k + pi / 2)):
                with placed((0, -r0, z0), turned(slope)):
                    half = lambda y: (r0 - y * math.cos(slope)) * HALF
                    coarse(plate("oak_dark", [(-half(0), 0), (half(0), 0), (half(long), long), (-half(long), long)], .024, (0, 0, -.014), edge=0), 5)
                    cover("slate", lambda y: -half(y), half, -.03 if i == 0 else -.012, long - (.0 if i < len(HOOD) - 2 else .02), wide=.21, show=(long + .02) / rows, thick=.010, tail="point", seed=run * 8 + k)
        run += 1
    for k in range(8):                                      # hips of lead with a roll, on it small forged leaves
        line = [ring(r + .014, k, z + .012) for r, z in HOOD]
        a = pi / 4 * (k + .5)
        out, across = V((math.cos(a), math.sin(a), 0)), V((-math.sin(a), math.cos(a), 0))
        shape = [(-.075, -.026), (-.022, .004), (-.016, .026), (0, .036), (.016, .026), (.022, .004), (.075, -.026), (.0, -.006)]
        rings = []
        for i, p in enumerate(line):
            way = (line[min(i + 1, len(line) - 1)] - line[max(i - 1, 0)]).normalized()
            n = across.cross(way)
            n = n if n.dot(out) > 0 else -n
            slim = 1 if i < len(line) - 2 else .75
            rings.append([p + across * x * slim + n * y for x, y in shape])
        m = len(shape)
        faces = [(i * m + q, i * m + (q + 1) % m, (i + 1) * m + (q + 1) % m, (i + 1) * m + q) for i in range(len(rings) - 1) for q in range(m)]
        solid([p for r in rings for p in r], faces + [tuple(range(m)), tuple(range(len(faces) - 0 - 0, len(faces)))][:1] + [tuple(range((len(rings) - 1) * m, len(rings) * m))], "iron_cast", None, 0)
        for i in (1, 2, 3, 4, 5):
            for t in ((.5,) if i < 5 else (.4,)):
                p = line[i].lerp(line[i + 1], t)
                way = (line[i + 1] - line[i]).normalized()
                n = across.cross(way)
                n = n if n.dot(out) > 0 else -n
                turn = Matrix((n, way, n.cross(way))).transposed().to_4x4()
                big = 1.15 - .10 * i
                leaf = [(.02, -.05), (.07, -.035), (.115, .010), (.135, .060), (.110, .095), (.085, .075), (.088, .045), (.060, .030), (.045, .075), (.02, .10)]
                plate("iron_forged", [(x * big, y * big) for x, y in leaf], .016, p, turn, edge=.003, rounds=1)


def finial():
    """Lead and gilded bronze at the tip, with a small vane that shows where the wind stands."""
    z = HOOD[-1][1]
    lathe("iron_cast", [(.205, z - .09), (.200, z - .02), (.150, z + .03), (.090, z + .07), (.060, z + .13), (.055, z + .17), (0, z + .17)], sides=16)
    lathe("bronze", [(0, z + .16), (.060, z + .16), (.070, z + .175), (.045, z + .20), (.060, z + .225), (.082, z + .26), (.082, z + .29), (.060, z + .325), (.030, z + .35), (.018, z + .39), (.012, z + .60), (.006, z + .69), (0, z + .74)], sides=20)
    with placed((0, 0, z + .50), SIDE):                     # x north, y up: the arrow looks into the wind
        plate("brass", [(-.27, 0), (-.17, .045), (-.185, .010), (.09, .010), (.16, .060), (.27, .075), (.215, .0), (.27, -.075), (.16, -.060), (.09, -.010), (-.185, -.010), (-.17, -.045)][::-1], .008, edge=.001, rounds=1)
        lathe("brass", [(.012, -.03), (.024, -.025), (.024, .025), (.012, .03)], (0, 0, 0), X90, sides=12)


def tail():
    """Two braced posts that carry the axle of the tail wheel, and boards to walk there."""
    top = TAIL.z + .11
    for s in (-1, 1):
        x = s * SHEER
        with placed((x, TAIL.y, 0)):
            drive.stopped("oak", .13, .15, SHEERS, top, off=.018, stop=.12)
            drive.band(.13, .15, .045, (0, 0, SHEERS + .08))
            drive.band(.13, .15, .040, (0, 0, top - .035))
            lathe("oak_dark", [(.092, top), (.092, top + .02), (.05, top + .05), (0, top + .13)], turn=turned(0, 0, pi / 4), sides=4, edge=.003, rounds=1)
            # the shells of the axle
            lathe("bronze", [(.0265, -.085), (.050, -.085), (.056, -.080), (.056, -.066), (.056, .066), (.056, .080), (.050, .085), (.0265, .085)], (0, 0, TAIL.z), Y90, sides=24)
        # half a pointed arch between beam and post, towards the cap
        reach, high = 1.05, 1.66
        line, _, _ = quarter(reach, high, 12)
        out = outward(line, .10)
        low = TAIL.y - .076 - reach
        shape = line + [(reach, .13)] + [p for p in out[::-1] if p[0] < reach - .02]
        plate("oak", flat([(low + p, SHEERS + high + q) for p, q in shape])[::-1], .085, (x, 0, 0), SIDE, edge=.006, rounds=1, grain=1)
        for q, z in ((low + .0, .12), (TAIL.y - .12, high + .03)):
            for t in (-1, 1):
                peg((x + t * .0425, q, SHEERS + z), (t, 0, 0), .013, .006)
    for i in range(5):
        a = -.46 + .92 * i / 5
        coarse(kit.box("oak", (.178, TAIL.y - CAP - .30, .034), (a + .092, (TAIL.y + CAP + .16) / 2, SHEERS + .008), edge=0), 1.6)


def make():
    rollers()
    frame()
    bays()
    hood()
    finial()
    tail()
