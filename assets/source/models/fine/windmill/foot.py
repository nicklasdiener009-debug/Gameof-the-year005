"""The foot of the windmill: a round wall of single stones on four deep arches, with a buttress between each two.

Everything of a quarter is drawn looking north through its arch: x across, y in, z up. The wall is thick, so its stones
are flat on their beds and joints and only bowed in front and behind. Each arch has two rings of wedge stones, the inner
one set back, with a slender column in the corner between them. The wall carries the first floor and, on corbels, the
bridge of oak beams on which the shafts of the works turn. Under the bridge a man walks upright.
"""
from hearth import drive, dial
from parts.shared import *
from windmill.sizes import *

HALF_ARCH = ARCH / 2
R1, R2, R3 = 2 * HALF_ARCH, 2 * HALF_ARCH + .22, 2 * HALF_ARCH + .44      # radii of the arch lines round the far springing point
BACK = .17                                  # how far the inner ring stands back
PAVED = .06


def arch_x(rho, z):
    """Half the width at height z of the line with radius rho."""
    if z <= SPRING:
        return rho - HALF_ARCH
    left = rho * rho - (z - SPRING) ** 2
    return math.sqrt(left) - HALF_ARCH if left > HALF_ARCH ** 2 else 0


def deep(x, r_out, r_in):
    """Where a line that meets the outer face at x comes out inside: straight in beside the arch, pointing to the axis
    where two quarters meet."""
    a = 1.25
    end = max(a + .01, r_out / math.sqrt(2))
    return x if x < a else a + (x - a) * (r_in / math.sqrt(2) - a) / (end - a)


def stone(rows, r_out, r_in, mirror=1, edge=.007, seen=(0, 1)):
    """One stone from rows of (z, x from, x to), bowed in front and behind. seen: 0 its front, 1 its back; a face that
    lies in the wall is left out."""
    n, m = len(rows), 3
    points = []
    for front in (True, False):
        for z, x0, x1 in rows:
            r = (r_out(z) if callable(r_out) else r_out) if front else r_in
            for i in range(m):
                x = x0 + (x1 - x0) * i / (m - 1)
                x = x if front else deep(x, r_out(z) if callable(r_out) else r_out, r_in)
                points.append((mirror * x, -math.sqrt(max(0, r * r - x * x)), z))
    k = n * m
    faces = [(q + j * m + i, q + j * m + i + 1, q + j * m + m + i + 1, q + j * m + m + i) for q in (k * f for f in seen) for j in range(n - 1) for i in range(m - 1)]
    rim = [i for i in range(m)] + [j * m + m - 1 for j in range(1, n)] + [(n - 1) * m + i for i in range(m - 2, -1, -1)] + [j * m for j in range(n - 2, 0, -1)]
    faces += [(a, b, b + k, a + k) for a, b in zip(rim, rim[1:] + rim[:1])]
    x = sum(r[1] + r[2] for r in rows) / 2 / n
    return coarse(solid(points, faces, "stone_cut", None, edge, math.asin(mirror * x / outer(2)), sharp=40, grain=0), 2)


def voussoir(rho0, rho1, t0, t1, r_out, r_in, mirror, edge=.006):
    """A wedge stone of an arch between the angles t0 and t1; below the springing line t is minus the depth in metres."""
    def spot(rho, t):
        return (rho - HALF_ARCH, SPRING + t) if t <= 0 else (rho * math.cos(t) - HALF_ARCH, SPRING + rho * math.sin(t))
    ring = [spot(rho0, t) for t in (t0, (t0 + t1) / 2, t1)] + [spot(rho1, t) for t in (t1, (t0 + t1) / 2, t0)]
    ring = [(max(.002, x), z) for x, z in ring]
    points = [(mirror * x, -math.sqrt(r * r - x * x), z) for r in (r_out, r_in) for x, z in ring]
    faces = [(0, 1, 4, 5), (1, 2, 3, 4)] + [(i, (i + 1) % 6, (i + 1) % 6 + 6, i + 6) for i in (0, 1, 2, 5)]      # its back lies in the wall
    if rho0 == R1:
        faces += [(6, 7, 10, 11), (7, 8, 9, 10)]
    return coarse(solid(points, faces, "stone_cut", None, edge, math.atan2(mirror * ring[0][0], outer(2)), sharp=40, grain=0), 1.6)


def quarter_wall():
    """The wall on both sides of one arch, up to the buttresses."""
    g, d = .0022, dice()
    for s in (-1, 1):
        # plinth: two courses, the upper one with a sloped top
        for z0, z1, more in ((0, .30, .17), (.30, .52, .09)):
            r = lambda z, a=more, e=z1: outer(z) + a - (.05 if z > e - .04 else 0)
            end = r(z0) / math.sqrt(2) - g
            cuts = [HALF_ARCH, 1.50 if z0 else 1.70, end]
            for a, b in zip(cuts, cuts[1:]):
                stone([(z0 + g, a + g, b - g), (z1 - .05, a + g, b - g), (z1 - g, a + g, b - g)], r, INSIDE, s)
        z, row = .52, 0
        rows = 10
        high = (FOOT_TOP - z) / rows
        while row < rows:
            z0, z1 = z + row * high, z + (row + 1) * high
            end = outer((z0 + z1) / 2) / math.sqrt(2) - g
            first = arch_x(R3, z0)
            long = end - first
            n = max(1, round(long / .58))
            cuts = [first + long * (i + (.0 if i in (0, n) else (.22 if row % 2 else -.18))) / n for i in range(n + 1)]
            off = d.uniform(-.004, .004)
            # the wall's inner skin, longer stones; what lies between is never seen
            line = [(h, arch_x(R2, h) + g, (INSIDE + .10) / math.sqrt(2) - g) for h in (z0 + g + (z1 - z0 - 2 * g) * q / 2 for q in range(3))]
            stone(line, INSIDE + .10, INSIDE, s, seen=(1,))
            for i, (a, b) in enumerate(zip(cuts, cuts[1:])):
                steps = 2 if i == 0 and z1 > SPRING and arch_x(R3, z0) > 0 else 1
                line = []
                for q in range(steps + 1):
                    h = z0 + g + (z1 - z0 - 2 * g) * q / steps
                    line.append((h, arch_x(R3, h) + g if i == 0 else a + g, (b if i < n - 1 else outer(h) / math.sqrt(2)) - g))
                if i == 0 and first < .15 and s > 0 and arch_x(R3, z0) == 0:      # one stone over the tip for both sides
                    line = [(h, -b + g, x1) for h, x0, x1 in line]
                elif i == 0 and arch_x(R3, z0) == 0:
                    continue
                stone(line, lambda h, o=off: outer(h) + o, outer(z0) - .16, s, seen=(0,))
            row += 1
        # the two rings, below the springing line in the same way
        for rho0, rho1, out, count in ((R1, R2, -BACK, 7), (R2, R3, .012, 8)):
            top = math.acos(HALF_ARCH / ((rho0 + rho1) / 2))
            turns = [-(SPRING - .52) * (1 - i / 4) for i in range(4)] + [top * i / count for i in range(count + 1)]
            for a, b in zip(turns, turns[1:]):
                e = g / (1 if b <= 0 else rho0)
                voussoir(rho0 + (g if rho0 > R1 else 0), rho1 - g, a + e, b - e if b < top else top + .06, outer(2.6) + out, INSIDE if out < 0 else outer(2.6) - .26, s)
        # hood over the arch, ending on a small carved stop
        line = [(rho * math.cos(t) - HALF_ARCH, SPRING + rho * math.sin(t)) for rho in (R3 + .045,) for i in range(13) for t in (math.acos(HALF_ARCH / rho) * i / 12,)]
        shape = [(-.045, -.03), (.045, -.03), (.045, .025), (.015, .075), (-.045, .035)]
        path = [(s * x, -math.sqrt((outer(z) + .012) ** 2 - x * x), z) for x, z in line]
        bow(path, .09, .085)
        x, y, z = path[0]
        drive.stack("stone_cut", [(.045, -.16), (.02, -.12), (.012, -.06), (0, -.03), (0, .0)], .13, .15, (x, y + .01, z), turned(0, 0, math.atan2(x, -y)), edge=.008)
        column(s)


def bow(path, wide, out):
    """A moulded stone rib along a path on the wall: wide across it, standing out by `out`."""
    points, n = [], len(path)
    shape = [(-.5, -.25), (-.5, .45), (-.12, 1.0), (.18, 1.0), (.5, .60), (.5, -.25)]
    for i, p in enumerate(path):
        p, way = V(p), (V(path[min(i + 1, n - 1)]) - V(path[max(0, i - 1)])).normalized()
        front = V((p.x, p.y, 0)).normalized()
        side_ = way.cross(front).normalized()
        if side_.z < 0 and i < n - 1 or side_.z < 0:
            side_ = -side_
        points += [p + side_ * a * wide + front * b * out for a, b in shape]
    m = len(shape)
    for part in range(3):                               # three lengths
        a, b = [0, 4, 8, n - 1][part], [0, 4, 8, n - 1][part + 1]
        some = points[a * m:(b + 1) * m]
        k = b - a + 1
        faces = [(i * m + q, i * m + (q + 1) % m, (i + 1) * m + (q + 1) % m, (i + 1) * m + q) for i in range(k - 1) for q in range(m)]
        solid(some, faces + [tuple(range(m)), tuple(range((k - 1) * m, k * m))], "stone_cut", None, .004, grain=2)


def column(s):
    """A slender column in the corner between the rings, its line carried on round the arch."""
    x = R2 - HALF_ARCH - .068
    r = outer(2.6) - BACK + .072
    y = -math.sqrt(r * r - x * x)
    low, high = .52, SPRING
    lathe("stone_cut", [(.080, low), (.080, low + .07), (.066, low + .085), (.074, low + .105), (.072, low + .125), (.052, low + .15), (.048, low + .17), (.047, high - .24), (.056, high - .235), (.056, high - .215),
                        (.047, high - .20), (.052, high - .14), (.068, high - .085), (.082, high - .07), (.082, high - .01), (.03, high - .01)], (s * x, y, 0), sides=14)
    rho = R2 - .068
    top = math.acos(HALF_ARCH / rho)
    path = []
    for i in range(15):
        a = rho * math.cos(top * i / 14) - HALF_ARCH
        path.append((s * max(a, .001), -math.sqrt(r * r - a * a), SPRING - .012 + rho * math.sin(top * i / 14)))
    sweep("stone_cut", path, circle(.046, 8))


def buttress():
    """Drawn like the wall, standing out to -y. Stepped back twice, with a gabled head."""
    wide = .50
    # (from, to, how far it stands out below, above, width)
    base = outer(2.5) - .05
    steps = [(0, .30, .80, .80, .68), (.30, .52, .80, .72, .60)]
    steps += [(.52 + .42 * i, .94 + .42 * i, .56, .56, wide) for i in range(3)]
    steps += [(1.78, 2.06, .60, .33, wide + .05)] + [(2.06 + .40 * i, 2.46 + .40 * i, .33, .33, wide - .06) for i in range(3)]
    for i, (z0, z1, a, b, w) in enumerate(steps):
        g = .0025
        rows = [(z0 + g, a), (z1 - g, b)] if a == b else [(z0 + g, a), (z0 + (.17 if i < 2 else .07), a), (z1 - g, b)]
        points = [(x * w / 2, -base + (.13 if out < 0 else -out + .05), z) for z, out_ in rows for x, out in ((-1, -1), (-1, out_), (1, out_), (1, -1))]
        n = len(rows)
        solid(points, [(3, 2, 1, 0), tuple(range(4 * n - 4, 4 * n))] + [(k * 4 + q, k * 4 + (q + 1) % 4, k * 4 + 4 + (q + 1) % 4, k * 4 + 4 + q) for k in range(n - 1) for q in range(4)], "stone_cut", None, .008, grain=0)
    # head: a small gable that dies into the wall
    w, z0 = wide - .02, 3.262
    front, back = -base - .33 + .02, -base + .16
    points = [(x, y, z) for y in (front, back) for x, z in ((-w / 2, z0), (w / 2, z0), (w / 2, z0 + .10), (0, z0 + .62), (-w / 2, z0 + .10))]
    solid(points, [(0, 1, 2, 3, 4), (5, 6, 7, 8, 9)] + [(q, (q + 1) % 5, (q + 1) % 5 + 5, q + 5) for q in range(5)], "stone_cut", None, .008)
    for s in (-1, 1):                                   # copings
        a, b = V((s * (w / 2 + .035), 0, z0 + .055)), V((0, 0, z0 + .665))
        n = V((s * (b.z - a.z), 0, -(b.x - a.x) * s)).normalized() * .055
        n = V((abs(n.x) * s, 0, abs(n.z)))
        solid([p + V((0, y, 0)) for y in (front - .045, back + .02) for p in (a, a + n, b + V((0, 0, .075)), b)], [(0, 1, 2, 3), (4, 5, 6, 7)] + [(q, (q + 1) % 4, (q + 1) % 4 + 4, q + 4) for q in range(4)], "stone_cut", None, .006)
    drive.stack("stone_cut", [(.03, 0), (0, .05), (0, .10), (.035, .14), (.022, .19), (.022, .22), (.075, .40)], .17, .17, (0, front + .04, z0 + .70), turned(0, 0, pi / 4), edge=.005)


def cornice():
    """Corbels and a moulded ring of stones that carries the tower's sills."""
    n = 24
    r = outer(FOOT_TOP)
    line = [(r - .30, FOOT_TOP + .004), (r + .05, FOOT_TOP + .004), (r + .07, FOOT_TOP + .03), (r + .07, FOOT_TOP + .06), (r + .13, FOOT_TOP + .12), (r + .20, FOOT_TOP + .155), (r + .20, FOOT_TOP + .235), (r + .17, FOOT_TOP + .265), (r - .30, FOOT_TOP + .30), (r - .30, FOOT_TOP + .004)]
    for i in range(n):
        a, b = 2 * pi * i / n + .0009, 2 * pi * (i + 1) / n - .0009
        m, k = len(line) - 1, 3
        points = [(q * math.cos(t), q * math.sin(t), z) for j in range(k) for t in (a + (b - a) * j / (k - 1),) for q, z in line[:-1]]
        faces = [(j * m + q, j * m + (q + 1) % m, (j + 1) * m + (q + 1) % m, (j + 1) * m + q) for j in range(k - 1) for q in range(m)]
        coarse(solid(points, faces + [tuple(range(m)), tuple(range((k - 1) * m, k * m))], "stone_cut", None, .005, (a + b) / 2, sharp=30), 2)
        with placed((0, 0, 0), turned(0, 0, (a + b) / 2)):
            z = FOOT_TOP
            plate("stone_cut", [(-.06, -.26), (.035, -.26), (.055, -.235), (.05, -.20), (.065, -.15), (.10, -.10), (.15, -.075), (.15, .115), (.12, .115), (.06, .055), (-.06, .0)], .15, (r, 0, z), FRONT, edge=.006)


def paving():
    """Flags in rings, going out through the arches."""
    d = random.Random(3)
    rings = [(.0, .42, 1), (.42, 1.02, 7), (1.02, 1.66, 13), (1.66, INSIDE - .01, 18)]
    for r0, r1, n in rings:
        for i in range(n):
            a, b = 2 * pi * i / n, 2 * pi * (i + 1) / n
            flag([(q * math.cos(t), q * math.sin(t)) for q, turns in ((r1 - .004, (a, b)), (r0 + .004, (b, a))) for t in (turns[0] + (turns[1] - turns[0]) * j / 3 + (.004 / max(q, .2)) * (1 - 2 * j / 3) * (1 if turns[1] > turns[0] else -1) for j in range(4))] if r0 else circle(r1 - .004, 14), PAVED - d.uniform(0, .004), (a + b) / 2)
    for k in range(4):                                  # thresholds
        with placed((0, 0, 0), turned(0, 0, pi / 2 * k)):
            for i in range(3):
                x0, x1 = -HALF_ARCH + ARCH * i / 3 + .004, -HALF_ARCH + ARCH * (i + 1) / 3 - .004
                edge_ = [(x, -math.sqrt((INSIDE - .0) ** 2 - x * x)) for x in (x0 + (x1 - x0) * j / 3 for j in range(4))]
                out = [(x, -math.sqrt((outer(0) + .17) ** 2 - x * x)) for x in (x1 + (x0 - x1) * j / 3 for j in range(4))]
                flag(edge_ + out, PAVED - d.uniform(0, .004))


def flag(outline, top, look=0):
    n = len(outline)
    coarse(solid([(x, y, z) for z in (0, top) for x, y in outline], [tuple(range(n, 2 * n))] + [(i, (i + 1) % n, (i + 1) % n + n, i + n) for i in range(n)], "stone_cut", None, .005, look, sharp=60), 2)


def bridge():
    """Two beams from pier to pier on corbels, and between them a pair that carries the upright shaft. The top lies at
    BRIDGE, the underside high enough to walk under."""
    high, wide = .28, .20
    mid = BRIDGE - high / 2
    end = math.sqrt((INSIDE - .015) ** 2 - (abs(LAY_X) + wide / 2) ** 2)
    for s in (-1, 1):
        timber("oak", (s * abs(LAY_X), -end, mid), (s * abs(LAY_X), end, mid), wide, high, .022, .18)
        for t in (-1, 1):
            with placed((0, 0, 0), turned(0, 0, math.atan2(t * (end - .06), s * abs(LAY_X)))):
                z = BRIDGE - high
                plate("stone_cut", [(INSIDE + .02, z - .40), (INSIDE - .04, z - .40), (INSIDE - .06, z - .36), (INSIDE - .05, z - .30), (INSIDE - .10, z - .20), (INSIDE - .20, z - .12), (INSIDE - .34, z - .085), (INSIDE - .36, z - .07), (INSIDE - .36, z - .003), (INSIDE + .02, z - .003)][::-1], .34, (0, 0, 0), FRONT, edge=.007)
    reach = abs(LAY_X) - wide / 2 - .002
    for s in (-1, 1):
        y = s * .165
        timber("oak", (-reach, y, mid), (reach, y, mid), .15, high, .018, .16)
        for t in (-1, 1):                               # forged stirrups over the cross beams
            x = t * abs(LAY_X)
            for f in (-1, 1):
                sweep("iron_forged", drive.bent([(x - t * .52, y + f * .082, mid - .02), (x - t * .115, y + f * .082, mid - .02), (x - t * .115, y + f * .082, BRIDGE + .006), (x + t * .098, y + f * .082, BRIDGE + .006)], .02, 3), rect(.012, .040), edge=.0015, rounds=1)
                for q in (.24, .46):
                    drive.bolt((x - t * q, y + f * .088, mid - .02), towards((0, f, 0)), .022)
    # oak keys between the pair
    for x in (-.95, -.42, .42, .95):
        kit.box("oak_dark", (.12, .18, .16), (x, 0, mid), edge=.004, rounds=1)
        for s in (-1, 1):
            for z in (-.045, .045):
                peg((x, s * .240, mid + z), (0, s, 0), .013, .006)
    lay = (LAY_X, 0)                                    # the lay shaft's middle bearing sits on its beam and below it
    for z, t in ((BRIDGE, 1), (BRIDGE - high, -1)):
        lathe("iron_cast", [(.052, 0), (.135, 0), (.135, .022), (.125, .028), (.082, .034), (.076, .072), (.052, .072), (.052, 0)], (*lay, z), None if t > 0 else turned(pi), sides=24)
        for a in range(4):
            drive.bolt((lay[0] + .108 * math.cos(pi / 4 + pi / 2 * a), lay[1] + .108 * math.sin(pi / 4 + pi / 2 * a), z + t * .024), None if t > 0 else turned(pi), .022)


def first_floor():
    """Beams let into the wall, trimmers for the bearings, and boards."""
    top = FLOOR - .045
    y, high = abs(GOV.y), .26
    end = math.sqrt((INSIDE - .01) ** 2 - (y + .10) ** 2)
    mid = top - high / 2
    for s in (-1, 1):
        timber("oak", (-end, s * y, mid), (end, s * y, mid), .19, high, .02, .20)
    for x, w in ((LAY_X, .16), (-.215, .13), (.215, .13), (1.35, .13)):
        timber("oak", (x, -y + .096, mid + .02), (x, y - .096, mid + .02), w, high - .06, .015, .12)
        for s in (-1, 1):
            for q in (-1, 1):
                peg((x + q * .03, s * (y + .095), mid + .03), (0, s, 0), .013, .006)
    r = INSIDE - .012
    n = 17
    trap = V((1, 1, 0)).normalized() * 1.95
    for i in range(n):                                  # boards run north, with the trap for the ladder
        x0, x1 = -r + 2 * r * i / n + .003, -r + 2 * r * (i + 1) / n - .003
        runs = [(-9, 9)]
        if abs(x0 + x1) / 2 < .20:
            runs = [(-9, -.19), (.19, 9)]
        elif abs((x0 + x1) / 2 - trap.x) < .36:
            runs = [(-9, trap.y - .36), (trap.y + .36, 9)]
        for a, b in runs:
            shape = clipped(circle(r, 48), [(x0, a), (x1, a), (x1, b), (x0, b)])
            if len(shape) > 2 and area(shape) > .02:
                coarse(plate("oak", shape, .042, (0, 0, FLOOR - .021), edge=0, grain=1), 1.6)


def ladder():
    """Up to the trap in the north-east, beside the pier."""
    way = V((1, 1, 0)).normalized()
    across = V((-1, 1, 0)).normalized()
    a, b = way * 1.64 + V((0, 0, PAVED)), way * 1.96 + V((0, 0, FLOOR + .95))
    turn = Matrix((across, (b - a).normalized().cross(across), (b - a).normalized())).transposed().to_4x4()
    for s in (-1, 1):
        timber("oak", a + across * s * .21, b + across * s * .21, .040, .075, .008, .06, turn=turn)
    n = 21
    for i in range(1, n):
        p = a.lerp(b, i / n * .93)
        rod("oak_dark", p - across * .232, p + across * .232, .0155, 8, 0)


def make():
    for k in range(4):
        with placed((0, 0, 0), turned(0, 0, pi / 2 * k)):
            quarter_wall()
        with placed((0, 0, 0), turned(0, 0, pi / 2 * k + pi / 4)):
            buttress()
    cornice()
    paving()
    bridge()
    first_floor()
    ladder()
    drive.stand(-2.62, 0)
    drive.stand(-5.28, 0)
    # the footstep of the lay shaft
    drive.stack("stone_cut", [(0, PAVED), (0, .20), (.03, .24), (.05, .27), (.05, .78), (.02, .84), (.02, .92)], .36, .36, (LAY_X, 0, 0), edge=.006)
    lathe("iron_cast", [(0, .92), (.125, .92), (.125, .938), (.085, .945), (.076, 1.0), (.070, 1.012), (.052, 1.012), (.052, .955), (0, .955)], (LAY_X, 0, 0), sides=24)
    # a lantern in the east arch, on a hook under the bridge beam
    dial.lantern((abs(LAY_X), .75, BRIDGE - .28 - .012))


def lamp_name():
    """The hearth's lantern calls its mark light_lantern; ours is light_1."""
    for i, (name, place, extras) in enumerate(marks):
        if name == "light_lantern":
            marks[i] = ("light_1", place, extras)


_make = make


def make():
    _make()
    lamp_name()
