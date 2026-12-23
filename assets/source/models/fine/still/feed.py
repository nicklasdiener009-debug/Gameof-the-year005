"""What brings the goods: both belts, and two bucket hoists that lean from the belts' ends against the shoulder of the bell.

A belt drops its goods into a round cast boot. Copper buckets on two leather straps scoop them up there, carry them on the upper,
outer side of the hoist, go over the wheel at the top and tip into the copper chute that leads to the door in the bell.
Each hoist is two oak stringers that stand on the boot and are tied to the hoop of the bell, held apart by forged pointed
hoops through which the buckets run. The west one leans north beside the bell, so that nothing stands before the glass. The east one leans further and has a half arch from the cornice under it.

Lower axle: a quarter round for one of the main shaft, see common.py. A bucket passes in a round and a half.
"""
from parts import belt_end, belt_straight, belt_trestle
from still.common import *
from hearth import furnace, props

RW = .240                               # radius of the band on its wheels
FAR, HEAD_Z = (2.234, (BELL - FEET[1]).length - 3.073), 9.05      # the upper axle: how far beyond the foot, how high; the east one both so that 15 buckets pass in 24 turns
DOOR = (rad(195), rad(330))
BUCKET = .60                            # about how far the buckets stand apart
OFF = .235                              # from the middle of the hoist to the middle of a stringer
SOOT = []


class Hoist:
    """The round of the band in its own plane: s towards the bell, z up."""

    def __init__(self, i):
        self.i, self.foot, self.to, self.axle = i, FEET[i], LEANS[i], AXLES[i]
        self.low, self.high = V((0, FOOT_Z)), V((FAR[i], HEAD_Z))
        self.mouth = self.foot + self.to * (FAR[i] + .70)       # the middle of the chute's mouth
        self.w = (self.high - self.low).normalized()
        self.n = V((-self.w.y, self.w.x))                       # the upper side
        self.run = (self.high - self.low).length
        self.long = 2 * self.run + 2 * pi * RW
        self.count = round(self.long / BUCKET)
        self.gap = self.long / self.count
        self.speed = abs(FOOTS[i]) * 2 * pi * RW

    def world(self, p, side_=0.0):
        return self.foot + self.to * p[0] + Z * p[1] + self.axle * side_

    def turn(self, way, out):
        """x along the axle, y the way it goes, z out of the band."""
        y, z = self.to * way.x + Z * way.y, self.to * out.x + Z * out.y
        return Matrix((y.cross(z), y, z)).transposed().to_4x4()

    def at(self, s):
        """Point, way and outside after s metres, from the beginning of the way up."""
        s %= self.long
        r, w, n = RW, self.w, self.n
        if s < self.run:
            return self.low + n * r + w * s, w, n
        s -= self.run
        if s < pi * r:
            c, a = self.high, s / r
        elif s < pi * r + self.run:
            s -= pi * r
            return self.high - n * r - w * s, -w, -n
        else:
            c, a = self.low, (s - pi * r - self.run) / r + pi
        out = n * math.cos(a) + w * math.sin(a)
        return c + out * r, w * math.cos(a) - n * math.sin(a), out

    def bucket_place(self, s):
        p, way, out = self.at(s)
        return at(self.world(p), self.turn(way, out))

    def load_place(self, s):
        """Lies in its bucket up to the head, falls into the chute, slides through the door and drops into the brew."""
        s %= self.long
        tips = self.run + RW * 1.75
        if s <= tips:
            return self.bucket_place(s), 1.0 if s > -.0 + .02 else 0.0
        t = (s - tips) / self.speed / 1.9
        if t >= 1:
            return self.bucket_place(s), 1.0 if s > self.long - .20 else 0.0
        a = DOOR[self.i]
        start = self.bucket_place(tips)
        c = start @ V((0, 0, .10))
        line = [c, self.mouth + Z * 8.40, BELL + polar(2.19, a, 8.09), BELL + polar(1.55, a, 7.56), BELL + polar(1.38, a, 7.10), BELL + polar(1.30, a, BREW - .15)]
        when = (0, .22, .36, .60, .72, 1.0)
        k = max(j for j in range(6) if when[j] <= t)
        k = min(k, 4)
        f = (t - when[k]) / (when[k + 1] - when[k])
        p = line[k].lerp(line[k + 1], f * f if k in (0, 4) else f)
        return Matrix.Translation(p) @ start.to_3x3().to_4x4() @ turned(2.2 * t) @ Matrix.Translation((0, 0, -.09)), 1.0

    def knock(self, u):
        """The flap over the throat swings up while a load goes by. u counts buckets, the first of which stands at 0."""
        x = u * self.gap
        tips = (self.run + RW * 1.75) % self.gap
        t = ((x - tips) % self.gap) / self.speed / 1.9
        return smooth(.22, .34, t) * (1 - smooth(.50, .70, t))


HOISTS = tuple(Hoist(i) for i in range(2))


# ------------------------------------------------------------------------------------------------ buckets

def bucket():
    """Bent from one sheet of copper, with an iron lip; two bolts hold it on the band. Zero: the band's outer face."""
    w = .115
    side_ = [(-.115, .004), (.105, .004), (.128, .165), (.030, .180), (-.070, .120)]
    k = [(y * .93, .004 + (z - .004) * .95 + .004) for y, z in side_]
    outer = [[(x, y, z) for y, z in side_] for x in (-w, w)]
    inner = [[(x, y, z) for y, z in k] for x in (-w + .008, w - .008)]
    points = [p for r in outer + inner for p in r]
    walls = [(0, 1), (3, 4), (4, 0)]    # back, front and floor; the mouth lies between points 1, 2 and 3
    faces = [(0, 4, 3, 2, 1), (5, 6, 7, 8, 9), (10, 11, 12, 13, 14), (15, 19, 18, 17, 16)]
    for a, b in walls:
        faces += [(a, b, b + 5, a + 5), (a + 10, a + 15, b + 15, b + 10)]
    for a, b in ((1, 2), (2, 3)):       # rims of the two sides
        faces += [(a, b, b + 10, a + 10), (a + 5, a + 15, b + 15, b + 5)]
    faces += [(1, 11, 16, 6), (3, 8, 18, 13)]
    mesh = raw(points, faces)
    shape = bmesh.new()
    shape.from_mesh(mesh)
    bmesh.ops.recalc_face_normals(shape, faces=shape.faces)
    shape.to_mesh(mesh)
    shape.free()
    finish(mesh, "copper_old", edge=0)
    box("iron_forged", (2 * w + .012, .030, .008), (0, .022, .180), turned(rad(9), 0, 0), edge=0)
    for x in (-.070, .070):
        box("iron_forged", (.026, .026, .012), (x, -.06, .012), edge=0)
        for y in (-.02,):
            box("iron_forged", (.014, .10, .005), (x, .045 + y, .176), turned(rad(-32), 0, 0), edge=0)


def lumps(seed):
    d = random.Random(seed)
    for k in range(5):
        furnace.coal((d.uniform(-.040, .040), d.uniform(-.030, .045), d.uniform(.070, .105)), d.uniform(.036, .050), "lime", k % 5)


def buckets(h):
    for k in range(h.count):
        s = h.gap * k
        place = h.bucket_place(s)
        turn = place.to_3x3().to_4x4()
        with moving(f"bucket_{h.i}_{k}", place.translation, turn, hoist=h.i, share=round(s / h.long, 6)):
            bucket()
        with moving(f"load_{h.i}_{k}", place.translation, turn, hoist=h.i, share=round(s / h.long, 6)):
            lumps(h.i * 100)


# ------------------------------------------------------------------------------------------------ the hoist

def band(h):
    line = [h.at(h.long * k / 200) for k in range(200)]
    pts = []
    for p, _, out in line:
        pts.append((h.world(p), h.to * out.x + Z * out.y))
    pts = [pts[k] for k in range(200) if k % 6 == 0 or line[k][1].dot(line[(k + 1) % 200][1]) < .9999 or line[k][1].dot(line[k - 1][1]) < .9999]
    for c in (-.070, .070):
        loft("leather", [[p + h.axle * (c + x) + o * z for x, z in ((-.024, 0), (-.024, -.008), (.024, -.008), (.024, 0))] for p, o in pts], closed=True)


def wheels(h):
    for name, c, big in (("foot", h.low, False), ("head", h.high, True)):
        with turning(f"hoist_{h.i}_{name}", h.world(c), h.axle, FOOTS[h.i]):
            with placed(h.world(c), towards(h.axle)):
                for s in (-1, 1):
                    tube("oak", (0, 0, s * .070 - .026), (0, 0, s * .070 + .026), RW - .009, RW - .060, 32, .002, rounds=1)
                    tube("iron_forged", (0, 0, s * .099 - .003), (0, 0, s * .099 + .003), RW + .012, RW - .045, 32, 0)
                    for k in range(6):
                        a = pi / 3 * k
                        beam("iron_forged", polar(.03, a, s * .086), polar(RW - .03, a, s * .086), .030, .010, edge=.002)
                for k in range(8):
                    box("oak", (.018, .080, .15), polar(RW - .020, pi / 4 * k), turned(0, 0, pi / 4 * k), edge=.002)
                lathe("iron_forged", [(.026, -.12), (.048, -.115), (.048, .115), (.026, .12)], sides=20)
                end = STUB - .06 if not big else .36
                eight("iron_forged", (0, 0, -.36 if big else -.66), (0, 0, end), .030)
            if not big:
                apex = STUBS[h.i] + Z * FOOT_Z
                bevel("iron_forged", 48, 24, .0095, apex, -h.axle, STUB_OUT[h.i], gap=True, bore=.029, hub=.060)


def boot(h):
    """A round cast bin on a stone, its lip pulled out under the belt's end."""
    with placed(h.foot):
        lathe("stone_cut", [(0, -.02), (.70, -.02), (.70, .085), (.685, .105), (0, .105)], turn=turned(0, 0, pi / 8), sides=8, edge=.006)
        lathe("iron_cast", [(.40, .105), (.46, .115), (.53, .22), (.560, .40), (.565, .78), (.560, .84), (.585, .865), (.600, .90), (.592, .925), (.572, .925), (.560, .895), (.535, .86), (.535, .40), (.44, .20), (.30, .16), (0, .16)], sides=48)
        for z in (.42, .76):
            lathe("iron_forged", [(.560, z - .020), (.575, z - .018), (.575, z + .018), (.560, z + .020)], sides=48)
        for k in range(10):
            a = 2 * pi * (k + .5) / 10
            with placed(polar(.55, a, .11), turned(0, 0, a)):
                plate("iron_cast", [(0, 0), (.075, 0), (.030, .10), (.018, .28), (0, .30)], .018, turn=X90, edge=.003)
        for s in (-1, 1):
            c = h.axle * s
            bush(c * .59 + Z * FOOT_Z, c, .031, .075, .030)
        d = random.Random(3 + h.i)
        lathe("lime", [(.535, .50), (.40, .56), (.22, .50), (0, .46)], sides=20)
        for k in range(46):
            r, a = .47 * math.sqrt(d.random()), d.random() * 6.3
            if abs(polar(r, a).dot(h.axle)) > .22 or r > .40:
                furnace.coal(polar(r, a, .56 + d.uniform(0, .07)), d.uniform(.035, .062), "lime", k % 5)
        # the lip to the belt
        y = -7.5 + (.65 if h.i == 0 else .45) + .155 - h.foot.y
        x = (-4.0 if h.i == 0 else 4.0) - h.foot.x
        plate("iron_forged", [(x - .25, y - .035), (x + .25, y - .035), (.27, -.50), (-.27, -.50)], .010, (0, 0, .934), edge=.002)
        for a, b in (((x - .25, y - .035), (-.27, -.50)), ((x + .25, y - .035), (.27, -.50))):
            beam("iron_forged", (*a, .975), (*b, .965), .008, .085, edge=.002)


def stringer_point(h, along, side_, off=0.0):
    p = h.low + h.w * along + h.n * off
    return h.world(p, side_)


def frame(h):
    turn = h.turn(h.w, h.n)
    begin, end = .24, h.run + .36
    for s in (-1, 1):
        a, b = stringer_point(h, begin, s * OFF), stringer_point(h, end, s * OFF)
        side_, up = h.axle, h.to * h.n.x + Z * h.n.y
        way = (b - a).normalized()
        timber("oak", a, b, .070, .150, .014, .16, turn=Matrix((side_, way.cross(side_), way)).transposed().to_4x4(), times=1.3)
        # a forged shoe on the rim of the boot
        c = stringer_point(h, begin + .02, s * OFF)
        box("iron_forged", (.090, .19, .172), c, turn, edge=.005)
        for q in (-1, 1):
            rod("iron_forged", c + up * q * .06, V((c.x, c.y, .90)) + (h.to * q * .10), .020, 10)
        # bearing of the head: a bronze bush in an iron eye on the timber
        top = stringer_point(h, h.run, s * OFF)
        bush(top, h.axle, .031, .100, .030)
        box("iron_forged", (.082, .20, .162), top, turn, edge=.004)
        with placed(b, turn @ X90 @ turned(0, 0, 0)):
            pass
        lathe("iron_forged", [(.065, 0), (.050, .02), (.030, .035), (.016, .075), (.022, .095), (.012, .13), (0, .16)], b, towards(way) @ turned(0, 0, pi / 4), 4)
    n = 6
    for k in range(n + 1):              # pointed hoops over the way up, flat ties behind the way down
        y = 1.35 + (h.run - 2.15) * k / n
        with placed(h.world(h.low + h.w * y), turn):
            inner = pointed(2 * OFF - .030, .27, 6, .62)
            path = [(-OFF + .045, 0, -.06), (-OFF + .015, 0, .03)] + [(x, 0, z + .0) for x, z in inner] + [(OFF - .015, 0, .03), (OFF - .045, 0, -.06)]
            path = [(x, y_, z + .0) for x, y_, z in path]
            sweep("iron_forged", path[1:-1], rect(.028, .012), edge=.002)
            for s in (-1, 1):
                box("iron_forged", (.012, .055, .156), (s * (OFF - .040), 0, 0), edge=.002)
                bolt((s * (OFF - .047), 0, .040), towards((-s, 0, 0)), .016, washer=False)
            drop = -RW - .235
            for s in (-1, 1):
                rod("iron_forged", (s * (OFF - .01), 0, -.07), (s * (OFF - .04), 0, drop), .010, 8)
            box("iron_forged", (2 * OFF - .06, .034, .012), (0, 0, drop), edge=.002)
            if k % 2 == 0:              # an idle roller under the loaded band
                rod("oak", (-.17, 0, RW - .055), (.17, 0, RW - .055), .042, 14, .002)
                rod("steel", (-OFF, 0, RW - .055), (OFF, 0, RW - .055), .010, 8)
                for s in (-1, 1):
                    box("iron_forged", (.010, .036, .22), (s * (OFF - .045), 0, .10), edge=.002)


def ties(h):
    """Four forged struts to the hoop of the bell; for the east hoist a half arch from the cornice as well."""
    r = bell_r(HOOP) + .100
    y = (HOOP - FOOT_Z) / h.w.y
    here = stringer_point(h, y, 0) - BELL
    a = math.atan2(here.y, here.x)
    near = 1 if h.axle.dot(here) < 0 else -1            # the hoist beside the bell is tied from that side only: no strut crosses its buckets
    for s in (-1, 1):
        end = BELL + polar(r, a + s * .16 * (1 if h.axle.dot(polar(1, a + pi / 2)) > 0 else -1), HOOP)
        for off in (0, 1):
            start = stringer_point(h, y + (0 if off == 0 else -.75), (near if h.i == 0 else s) * OFF, -.07)
            if off == 0:
                beam("iron_forged", start, end, .022, .044, edge=.003)
                ring_on(start.lerp(end, .5), end - start, .024, .05, .008, "bronze", sides=14)
            else:
                rod("iron_forged", start, end, .013, 8)
        with placed(end, turned(0, 0, math.atan2(end.y - BELL.y, end.x - BELL.x))):
            box("iron_forged", (.050, .085, .085), (.004, 0, 0), edge=.005)
            bolt((.030, .022, .022), towards(X), .018, washer=False)
            bolt((.030, -.022, -.022), towards(X), .018, washer=False)
    if h.i == 1:
        for s in (-1, 1):
            foot = BELL + polar(2.60, a, 3.10) + h.axle * s * .24
            y = 4.6
            top = stringer_point(h, y, s * (OFF - .01), -.08)
            line = [foot, foot + V((0, 0, .55)) - h.to * .10, foot.lerp(top, .42) + V((0, 0, .60)), foot.lerp(top, .78) + V((0, 0, .32)), top]
            drawn("iron_forged", bowed(line, 6), rect(.026, .060), lambda t: 1.1 - .35 * t, edge=.003)
            m = foot.lerp(top, .5)
            for k, f in enumerate((.35, .60)):
                q = V(bowed(line, 6)[int(24 * f)])
                sweep("iron_forged", bowed([q, q.lerp(top, .5) - V((0, 0, .32)), stringer_point(h, y - 1.0 - .4 * (1 - k), s * (OFF - .01), -.08)], 5), .011, round_=0)
        for f in (.30, .62):
            q = [V(bowed([BELL + polar(2.60, a, 3.10) + h.axle * s * .24, BELL + polar(2.60, a, 3.65) - h.to * .10 + h.axle * s * .24, (BELL + polar(2.60, a, 3.10) + h.axle * s * .24).lerp(stringer_point(h, 4.6, s * (OFF - .01), -.08), .42) + V((0, 0, .60)), (BELL + polar(2.60, a, 3.10) + h.axle * s * .24).lerp(stringer_point(h, 4.6, s * (OFF - .01), -.08), .78) + V((0, 0, .32)), stringer_point(h, 4.6, s * (OFF - .01), -.08)], 6)[int(24 * f)]) for s in (-1, 1)]
            rod("iron_forged", q[0], q[1], .012, 8)
        plate("iron_forged", rect(.10, .66), .022, BELL + polar(2.60, a, 3.075), turned(0, 0, a), edge=.004)


def hood_and_chute(h):
    """A copper hood over the head, open at both sides, and the chute into the throat of the door."""
    turn = h.turn(h.w, h.n)
    r = RW + .235
    rings = []
    for k in range(15):
        t = rad(20 + 128 * k / 14)
        o = h.n * math.cos(t) + h.w * math.sin(t)
        c, out = h.world(h.high + o * r), h.to * o.x + Z * o.y
        rings.append([c + h.axle * x + out * z for x, z in ((-.170, -.03), (-.165, 0), (.165, 0), (.170, -.03), (.158, -.03), (.155, -.010), (-.155, -.010), (-.158, -.03))])
    loft("copper_old", rings, edge=0)
    for k in (1, 7, 13):
        t = rad(20 + 128 * k / 14)
        o = h.n * math.cos(t) + h.w * math.sin(t)
        c, out = h.world(h.high + o * r), h.to * o.x + Z * o.y
        along = out.cross(h.axle)
        beam("iron_forged", c - h.axle * .185 + out * .006, c + h.axle * .185 + out * .006, .008, .034, edge=.002, roll=0)
        for s in (-1, 1):
            q = stringer_point(h, h.run + (.0 if k == 7 else .10 * (1 if k == 1 else -1)), s * (OFF - .03), .05 if k == 1 else -.05)
            rod("iron_forged", c + h.axle * s * .18, q, .010, 8)
    a = DOOR[h.i]
    out, across = polar(1, a), polar(1, a + pi / 2)
    d = (out * .72 + Z * .60).normalized()
    c = BELL + polar(1.60, a, 7.60) + d * .765
    up = d.cross(across) * -1

    def low(w, q):
        return [c + across * x * w + up * z * q for x, z in ((-1, -1), (1, -1), (1, 1), (-1, 1))]

    def mouth(w, half, z0, z1):
        return [h.mouth + h.to * half * y + h.axle * x * w + Z * z for x, y, z in ((-1, -1, z1), (1, -1, z1), (1, 1, z0), (-1, 1, z0))]
    rows = [low(.142, .122), mouth(.150, .17, 8.44, 8.38), mouth(.190, .235, 8.84, 8.68)]
    ways_ = [[rows[0][(j + k * f) % 4] for k in range(4)] for j in range(4) for f in (1, -1)]
    rows[0] = min(ways_, key=lambda q: sum((p - o).length for p, o in zip(q, rows[1])))         # corner goes to corner
    loft("copper", rows, caps=False)
    inner = []
    for row_ in rows:
        m = sum(row_, V()) / 4
        inner.append([p + (m - p).normalized() * .014 for p in row_])
    loft("copper_old", inner, caps=False)
    edge = rows[2]
    for p, q in zip(edge, edge[1:] + edge[:1]):
        rod("iron_forged", p, q, .011, 8)
    # a flap inside the top of the straight door throat, pushed up by what slides by
    hinge = c - d * .065 + up * .102
    with moving(f"flap_{h.i}", hinge, Matrix((across, up, across.cross(up))).transposed().to_4x4(), hoist=h.i, swing=-85):
        plate("iron_forged", [(-.122, -.196), (.122, -.196), (.122, 0), (-.122, 0)], .007, edge=.002)
        rod("iron_forged", (-.138, 0, 0), (.138, 0, 0), .008, 8)


def hoist(h):
    boot(h)
    wheels(h)
    band(h)
    frame(h)
    ties(h)
    hood_and_chute(h)
    buckets(h)


# ------------------------------------------------------------------------------------------------ belts

def belts():
    for i, long in ((0, .65), (1, .45)):
        x = -4.0 if i == 0 else 4.0
        with placed((x, -7.5, 0)):
            belt_end.make(f"belt_in_{i + 1}_end", "oak", long)
            with placed((0, .22, 0)):
                belt_trestle.make()
    for k in range(4):
        with placed((0, 3.5 + k, 0)):
            belt_straight.make(f"belt_out_{k}", "iron_forged")
            if k in (0, 1, 2, 3):
                with placed((0, .12, 0)):
                    if k % 2 == 1 or k == 3:
                        belt_trestle.make()
    with placed((0, 3.5, 0), turned(0, 0, pi)):
        belt_end.make("belt_out_start", "iron_forged", 1.25, start=True)
        with placed((0, .40, 0)):
            belt_trestle.make()


def ways():
    for h in HOISTS:
        i, x = h.i + 1, (-4.0, 4.0)[h.i]
        mark(f"way_in_{i}_1", (x, -7.5, 1.0))
        mark(f"way_in_{i}_2", (x, -6.9, 1.0), wait=True)
        a = DOOR[h.i]
        for k, p in enumerate((h.foot + Z * .60, h.world(h.at(.3)[0]), h.world(h.at(h.run)[0]), h.mouth + Z * 8.5, BELL + polar(1.55, a, 7.6), BELL + polar(1.30, a, BREW))):
            mark(f"way_in_{i}_{k + 3}", tuple(p))
    for k, p in enumerate((BELL + polar(1.45, rad(75), 1.15), BELL + polar(5.4, rad(75), 1.15), V((0, 2.4, 1.0)), V((0, 7.5, 1.0)))):
        mark(f"way_out_1_{k + 1}", tuple(p))


def make():
    belts()
    for h in HOISTS:
        hoist(h)
    ways()


from still.slim import lighten  # noqa: E402
make = lighten(make)
