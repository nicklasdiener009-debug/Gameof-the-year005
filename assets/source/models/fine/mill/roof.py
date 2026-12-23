"""The steep tile roof of the tower and on it the open lantern where the fly whirls. Single clay tiles with drawn tails,
half-round hip tiles laid in lime, rafters whose feet are cut in a curve."""
from mill.const import *
from mill.light import lighten
from hearth.frame import clip, end_grain, shell
from workshops.shared import *
from hearth.drive import YZ, box, lathe, nail, plate, rivet, tube
from parts.shared import many

E, EAVE = 1.40, 5.20                             # half the roof at its lower edge, and the height of that edge
PITCH = rad(55)
CURB = .40                                       # half the lantern's foot
LAY = .012                                       # thickness of a tile


def face(k, half, z, pitch):
    """x along the eaves, y up the slope, z out of it; its origin is the middle of the lower edge."""
    return at((0, FLY_Y, z), turned(0, 0, k * pi / 2)) @ at((0, -half, 0), turned(pitch))


def tiles(half, z, pitch, top, wide, show, long, seed=0):
    c = math.cos(pitch)
    for k in range(4):
        with placed((0, 0, 0), face(k, half, z, pitch)):
            tilt = math.asin((LAY + .001) / show)
            rows = int((top - .04) / show) + 1
            shapes = []
            for r in range(rows):
                d = -.045 + r * show
                n = int(half / wide) + 2
                for i in range(-n, n + 1):
                    x = (i + .5 * (r % 2)) * wide
                    w = wide / 2 - .0018
                    line = [(-w, long), (-w, .040), (-w * .45, .010), (0, 0), (w * .45, .010), (w, .040), (w, long)][::-1]
                    line = [(x + p, d + q) for p, q in line][::-1]
                    line = [p for p in line]
                    for s in (-1, 1):
                        line = clip(line, s, c, half - .012)
                        if len(line) < 3:
                            break
                    line = clip(line, 0, 1, top) if len(line) >= 3 else line
                    if len(line) < 3 or max(p[0] for p in line) - min(p[0] for p in line) < .02 or max(p[1] for p in line) - min(p[1] for p in line) < .02:
                        continue
                    line = [(p - x, q - d) for p, q in line]
                    place = at((x, d, LAY + .003 + dice().uniform(0, .0015)), turned(-tilt, dice().uniform(-.006, .006), dice().uniform(-.012, .012)))
                    shell("tile_clay", line, LAY, place, grain=1)


def hips(half, z, pitch, top, r=.052, each=.235):
    """Half-round tiles over the hips, each lapping over the one below."""
    c, s = math.cos(pitch), math.sin(pitch)
    for k in range(4):
        turn = turned(0, 0, k * pi / 2)
        a = V((-half - .012, -half - .012, z - .005))
        b = V((-half + top * c, -half + top * c, z + top * s))
        t = (b - a).normalized()
        out = V((-s, -s, 2 * c)).normalized()
        out = (out - t * out.dot(t)).normalized()
        side = t.cross(out)
        long = (b - a).length
        n = max(1, round(long / each))
        with placed((0, FLY_Y, 0), turn):
            base = Matrix((side, out, t)).transposed().to_4x4()
            for i in range(n):
                p = a + t * (long * i / n)
                r0, r1, l = r, r * .80, long / n + (.030 if i < n - 1 else 0)
                arc = [pi * q / 8 - .28 * (1 - q / 4) for q in range(9)]
                rings = []
                for zz, q in ((0, r0), (l, r1)):
                    rings.append([(q * math.cos(v), q * math.sin(v) - .012, zz) for v in arc] + [((q - .011) * math.cos(v), (q - .011) * math.sin(v) - .012, zz) for v in arc[::-1]])
                from hearth.frame import loft
                loft("tile_clay", rings, place=at(p, base @ turned(0, 0, dice().uniform(-.03, .03))), edge=.002, grain=2)
            # a small turned bud ends each hip below
            lathe("tile_clay", [(0, -.018), (r * .98, -.018), (r * 1.02, -.006), (r * 1.02, .010), (r * .9, .016), (0, .016)], a + t * .010 - out * .012, base, sides=20)


def timbers():
    c, s = math.cos(PITCH), math.sin(PITCH)
    top = (E - CURB) / c
    for k in range(4):
        with placed((0, 0, 0), face(k, E, EAVE, PITCH)):
            # boards under the tiles
            for i in range(9):
                a, b = i * top / 9, (i + 1) * top / 9
                w0, w1 = E - a * c - .012, E - b * c - .012
                plate("oak_dark", [(-w0, a + .002), (w0, a + .002), (w1, b - .002), (-w1, b - .002)], .020, (0, 0, -.012), edge=0, grain=0)
            high = .095
            for x in (-1.10, -.78, -.46, .46, .78, 1.10) if k == 0 else (-1.08, -.72, -.36, 0, .36, .72, 1.08):
                end = min(top, (E - abs(x)) / c) - .05
                foot = [(.030, -.024), (.030, -.050)] + [(.034 + .075 * math.sin(t), -.052 - (high - .030) * (1 - math.cos(t))) for t in (pi / 2 * i / 5 for i in range(1, 6))]
                plate("oak", foot + [(end, -.022 - high), (end, -.024)], .070, (x, 0, 0), YZ, edge=.003, grain=0)
        # hip rafter
        with placed((0, FLY_Y, 0), turned(0, 0, k * pi / 2)):
            a, b = V((-E + .06, -E + .06, EAVE + .06 * s / c)), V((-CURB, -CURB, EAVE + (E - CURB) * s / c))
            down = V((0, 0, -.120))
            hewn_beam(a + down, b + down, .085, .115, (), .010)
    # curb round the foot of the lantern, a lead skirt over the tiles
    z = EAVE + (E - CURB) * s / c
    for k in range(4):
        with placed((0, 0, 0), face(k, E, EAVE, PITCH)):
            w = CURB + .13 * c
            plate("iron_cast", [(-w, top - .13), (w, top - .13), (CURB, top + .005), (-CURB, top + .005)], .004, (0, 0, .034), edge=0)
        with placed((0, FLY_Y, 0), turned(0, 0, k * pi / 2)):
            box("oak", (2 * CURB + (.0 if k % 2 else -.10), .055, .150), (0, -CURB + .0275, z + .070), edge=.004)
            plate("iron_cast", [(-CURB - .006, z - .005), (-CURB - .003, z + .11), (-CURB, z + .11), (-CURB, z - .005)], 2 * CURB + .012, (0, 0, 0), YZ, edge=0)
    return z + .145


def lantern(foot):
    """Four slim posts, a pointed opening on each side, a cap with a forged finial."""
    p, top, w = CURB - .045, 7.300, .066
    with placed((0, FLY_Y, 0)):
        for i in range(8):                       # a boarded floor with a hole for the arbor
            x = -CURB + .055 + (2 * CURB - .11) * (i + .5) / 8
            for s in (-1, 1):
                a = .045 if abs(x) < .06 else 0
                box("oak_dark", (.092, CURB - .055 - a, .018), (x, s * (CURB - .055 + a) / 2, foot - .02), edge=.001, grain=1)
        for x in (-1, 1):
            for y in (-1, 1):
                box("oak", (w + .034, w + .034, .040), (x * p, y * p, foot + .018), edge=.007)
                hewn_beam((x * p, y * p, foot + .03), (x * p, y * p, top - .04), w, w, ((.10, top - foot - .30),), .012)
        for k in range(4):
            with placed((0, 0, 0), turned(0, 0, k * pi / 2)):
                half = p - w / 2
                carved((-p - .085, -p, top - .010), (p + .085, -p, top - .010), .062, .072)
                # the arch: two curved pieces between post and plate
                spring = top - .046 - .25
                line = pointed(2 * half - .004, 0, 12, .60)
                k_ = .245 / line[12][1]
                inner = [(x, spring + z * k_) for x, z in line]
                for s in (-1, 1):
                    curve = inner[:13] if s < 0 else inner[12:][::-1]
                    shape = curve + [(0, top - .046), (s * half, top - .046)]
                    shape = [(x, z) for x, z in shape]
                    shape[0] = (s * half, spring)
                    plate("oak", shape if s > 0 else shape[::-1], .038, (0, -p, 0), X90, edge=.003, grain=0)
                # a low rail of forged pointed bars
                q = foot + .080
                box("iron_forged", (2 * half, .010, .016), (0, -p, q), edge=.001)
                for i in range(1, 8):
                    x = -half + 2 * half * i / 8
                    plate("iron_forged", [(-.005, foot), (.005, foot), (.005, q + .030), (.010, q + .040), (0, q + .075), (-.010, q + .040), (-.005, q + .030)], .007, (x, -p, 0), X90, edge=0)
        # bar for the upper eye of the fly
        box("iron_forged", (2 * p + .03, .030, .012), (0, 0, 7.243), edge=.002)
    half, z, pitch = .525, 7.285, rad(45)
    c, s = math.cos(pitch), math.sin(pitch)
    high = half / c
    for k in range(4):
        with placed((0, 0, 0), face(k, half, z, pitch)):
            plate("oak_dark", [(-half + .01, .004), (half - .01, .004), (0, high - .02)], .018, (0, 0, -.011), edge=0, grain=0)
            for x in (-.27, 0, .27):
                box("oak", (.040, .20, .045), (x, .115, -.042), edge=.003, grain=1)
    tiles(half, z, pitch, high - .02, .125, .105, .165)
    hips(half, z, pitch, high - .03, .036, .19)
    tip_ = z + half * s / c
    lathe("iron_cast", [(.100, tip_ - .085), (.085, tip_ - .055), (.040, tip_ - .008), (.026, tip_ + .010), (0, tip_ + .010)], (0, FLY_Y, 0), sides=28)
    lathe("iron_forged", [(.018, tip_ + .005), (.011, tip_ + .020), (.011, tip_ + .034), (.024, tip_ + .046), (.024, tip_ + .056), (.010, tip_ + .070), (.006, tip_ + .095), (0, 7.988)], (0, FLY_Y, 0), sides=16)


def make():
    foot = timbers()
    c = math.cos(PITCH)
    tiles(E, EAVE, PITCH, (E - CURB) / c - .02, .168, .148, .255)
    hips(E, EAVE, PITCH, (E - CURB) / c - .05)
    lantern(foot)
    lighten()
