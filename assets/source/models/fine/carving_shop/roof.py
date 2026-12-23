"""The three roof lights: hoods of slate that rise from a low pointed arch in the south to a tall one in the north, where a
window of stained glass fills the whole end. So the bays get the even light of the north, and from the street one looks
through the open front against the bright windows.

Every cross section is a true pointed arch of two circles over the same width; only its height grows, slowly at first and
then steeper. Ribs of oak carry boards, on them lie slates in rows of equal height, clipped at the ridge under a lead roll with
gilded leaves. Between two hoods runs a gutter of lead on the beam of the columns, outside one of copper."""
from carving_shop.common import *

HALF = 1.25                                 # half the width of a hood over its boards
Y0, Y1 = -4.25, 3.72                        # its open end and the end over the window
LOW, RISE, POWER = 1.74, 1.86, 1.9
GLASS_Y = 3.50


def peak(y):
    """Height of the ridge over the springing."""
    t = min(1, max(0, (y - Y0) / (Y1 - Y0)))
    return LOW + RISE * t ** POWER


def on(s, y, n=0.0, side=1):
    """A place s metres up the slope from the gutter, n out of the boards. side 1 east, -1 west; x from the bay's middle."""
    h = peak(y)
    r = (h * h + HALF * HALF) / (2 * HALF)
    top = math.asin(h / r)
    t = min(s / r, top)
    q = r + n
    return V((side * (q * math.cos(t) - (r - HALF)), y, SPRING + q * math.sin(t))) if t < top or n <= 0 else \
        V((side * max(0, q * math.cos(t) - (r - HALF)), y, SPRING + q * math.sin(t)))


def slope(y):
    h = peak(y)
    r = (h * h + HALF * HALF) / (2 * HALF)
    return r * math.asin(h / r)


def section(y, n=0.0, steps=14):
    """The whole arch at y as (x, z), from west over the tip to east, n out of the boards."""
    h = peak(y)
    r = (h * h + HALF * HALF) / (2 * HALF)
    c, q = r - HALF, r + n
    top = math.acos(c / q)
    west = [(-(q * math.cos(top * i / steps) - c), SPRING + q * math.sin(top * i / steps)) for i in range(steps + 1)]
    return west + [(-x, z) for x, z in west[-2::-1]]


def slates(side):
    d = dice()
    row, wide, long = .165, .205, .30
    groups = [([], []) for _ in range(16)]
    for i in range(int(slope(Y1) / row) + 1):
        s = -.03 + i * row
        count = round((Y1 - Y0 + .06) / wide)
        for j in range(count + i % 2):
            y = Y0 - .03 + (j + .5 - .5 * (i % 2)) * wide
            a, b = max(Y0 - .03, y - wide / 2 + .0022), min(Y1 + .03, y + wide / 2 - .0022)
            top = slope(min(Y1, max(Y0, y)))
            if b - a < .03 or s > top - .03:
                continue
            m, lift = (a + b) / 2, d.uniform(.018, .026)
            low = s + d.uniform(-.004, .004)
            shape = [(a, low + .055), (m - .035, low + .008), (m, low), (m + .035, low + .008), (b, low + .055), (b, low + long), (a, low + long)]
            points, faces = groups[d.randrange(16)]
            base = len(points)
            for down in (0, .009):
                for p, q in shape[:5 if down else 7]:
                    k_ = min(1, (q - low) / long)
                    points.append(on(max(q, 0) if q < top else top, p, lift * (1 - k_) + .004 - down, side) - V((0, 0, max(0, -q))))
            f = [tuple(range(base, base + 7))] + [(base + 7 + q, base + 8 + q, base + 1 + q, base + q) for q in range(4)]
            f += [(base + 7, base, base + 6), (base + 11, base + 5, base + 4)]
            faces += f if side > 0 else [t[::-1] for t in f]
    for points, faces in groups:
        coarse(finish(raw(points, faces), "slate", edge=0, grain=2))


def boards(side):
    """Seen from below: boards limed white, so that the light of the window comes down to the work."""
    n, m = 30, 14
    ys = [Y0 + (Y1 - Y0) * i / n for i in range(n + 1)]
    points = [on(slope(y) * j / m, y, -.018, side) for y in ys for j in range(m + 1)]
    faces = [(i * (m + 1) + j, i * (m + 1) + j + 1, (i + 1) * (m + 1) + j + 1, (i + 1) * (m + 1) + j) for i in range(n) for j in range(m)]
    mesh = raw(points, faces)
    if sum(f.normal.z for f in mesh.polygons) > 0:
        mesh.flip_normals()
    coarse(finish(mesh, "lime", edge=0, grain=1))


def rib(y, deep, thick, surface="oak", out=-.022, sharp=.004):
    a, b = section(y, out), section(y, out - deep)
    coarse(plate(surface, flat(a + b[::-1])[::-1], thick, (0, y, 0), FRONT, edge=sharp, rounds=1, grain=1))


def front():
    """The open end: a carved oak arch with a gilded roll on both edges and a row of small gilded arches hung below it."""
    rib(Y0 + .02, .17, .075, "oak", .012, .006)
    beaded((0, Y0 - .020, 0), None, section(Y0 + .02, -.150, 18), .013)
    beaded((0, Y0 - .020, 0), None, section(Y0 + .02, -.006, 18), .011)
    # pierced fringe
    h = peak(Y0)
    r = (h * h + HALF * HALF) / (2 * HALF) - .165
    top = math.acos((r + .165 - HALF) / r)
    n = 9
    for side in (-1, 1):
        for i in range(n):
            t0, t1 = top * i / n, top * (i + 1) / n
            line = []
            for q in range(9):
                t = t0 + (t1 - t0) * q / 8
                drop = .085 * (abs(q / 4 - 1)) ** 1.6 + .008
                line.append((side * ((r - drop) * math.cos(t) - (r + .165 - HALF)), 0, SPRING + (r - drop) * math.sin(t)))
            sweep("gold", [(x, Y0 + .02, z) for x, _, z in line], [(-.006, -.010), (.006, -.010), (.006, .010), (-.006, .010)], edge=0)
            if i:
                x, z = line[0][0], line[0][2]
                lathe("gold", [(0, -.017), (.011, -.010), (.015, 0), (.011, .010), (0, .017)], (x, Y0 + .02, z), sides=10)


def ridge():
    n = 26
    line = [V((0, Y0 - .06 + (Y1 + .10 - Y0) * i / n, 0)) for i in range(n + 1)]
    for p in line:
        p.z = SPRING + peak(p.y) + .030
    sweep("lead", line, .034, round_=0)
    for s in (-1, 1):                       # its wings on the slates
        points = []
        for p in line:
            y = min(Y1 + .04, max(Y0 - .04, p.y))
            t = slope(y)
            points += [on(t, y, .034, s), on(t - .13, y, .030, s) + V((0, p.y - y, 0))]
        faces = [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(n)]
        finish(raw(points, faces if s < 0 else [f[::-1] for f in faces]), "lead", edge=0)
    # gilded leaves that climb the ridge, larger the higher they stand
    count = 12
    for i in range(count):
        t = (i + .6) / count
        y = Y0 + (Y1 - Y0) * t
        z = SPRING + peak(y) + .055
        up = math.atan2(peak(y + .05) - peak(y - .05), .1)
        big = .75 + .75 * t
        with placed((0, y, z), turned(up, 0, 0)):
            crocket(.10 * big)
        lathe("gold", [(.030, -.016), (.040, -.016), (.044, 0), (.040, .016), (.030, .016)], (0, y - .02, z - .026), turned(up - pi / 2, 0, 0), sides=14)


def crocket(h):
    """A leaf that leans back to the south and rolls over at its tip."""
    rows = [(0, 0, .30), (.05, .40, .36), (.0, .75, .46), (-.16, 1.02, .50), (-.38, 1.10, .40), (-.55, .98, .26), (-.56, .82, .12)]
    points, faces = [], []
    for y, z, w in rows:
        points += [(-w * h / 2, y * h, z * h), (0, (y + .13) * h, (z + .05) * h), (w * h / 2, y * h, z * h)]
    for i in range(len(rows) - 1):
        a = 3 * i
        faces += [(a, a + 3, a + 4, a + 1), (a + 1, a + 4, a + 5, a + 2), (a, a + 2, a + 5, a + 3)]
    m = len(points)
    finish(raw(points, faces + [(0, 1, 2), (m - 1, m - 2, m - 3)]), "gold", edge=0)


def finial():
    z = SPRING + peak(Y1) + .03
    top = 7.99 - z
    y = Y1 - .02
    lathe("gold", [(0, 0), (.052, 0), (.058, .012), (.046, .030), (.024, .045), (.020, top * .30), (.044, top * .38), (.050, top * .46), (.040, top * .54), (.016, top * .60), (.012, top * .70), (.020, top * .74), (.012, top * .79), (.004, top), (0, top)], (0, y, z), sides=18)
    lathe("gold", [(0, 0), (.026, .0), (.030, .02), (.014, .04), (.018, .07), (.004, .17), (0, .172)], (0, Y0 - .03, SPRING + peak(Y0) + .055), sides=14)


# ------------------------------------------------------------------------------------------------ the window

SILL = 3.085
LIGHT, LIGHT_SPRING = .99, 5.02
ROSE_Z, ROSE_R = 6.37, .425


def lights():
    """The openings in the tracery as closed outlines turning left: two tall lights, the rose, a small eye."""
    out = []
    for s in (-1, 1):
        m = s * (LIGHT / 2 + .035)
        out.append(("light", [(m + x, z) for x, z in flat([(-LIGHT / 2, SILL + .09), (LIGHT / 2, SILL + .09)] + pointed(LIGHT, LIGHT_SPRING, 9, 1.25)[::-1])]))
    out.append(("rose", circle(ROSE_R, 48, (0, ROSE_Z))))
    out.append(("eye", circle(.125, 20, (0, 6.985))))
    return out


def leaded(outline, bay, x0):
    """Lozenges in lead. The rim is coloured, the field pale; a medallion of colour hangs in the middle of each light."""
    a, b = .165, .270
    xs, zs = [p[0] for p in outline], [p[1] for p in outline]
    main, second = (("glass_blue", "glass_gold"), ("glass_red", "glass_gold"), ("glass_green", "glass_gold"))[bay]
    middle = ((min(xs) + max(xs)) / 2, 4.55)
    window = outline
    panes = {}
    leads = []
    i0 = int(min(xs) / a * 2) - 2
    for i in range(i0, int(max(xs) / a * 2) + 3):
        for j in range(int(min(zs) / b * 2) - 1, int(max(zs) / b * 2) + 2):
            if (i + j) % 2:
                continue
            c = (i * a / 2, j * b / 2)
            shape = clipped([(c[0] - a / 2, c[1]), (c[0], c[1] - b / 2), (c[0] + a / 2, c[1]), (c[0], c[1] + b / 2)], window)
            if len(shape) < 3 or abs(area_(shape)) < 1e-4:
                continue
            whole = abs(area_(shape)) > .49 * a * b
            dx, dz = (c[0] - middle[0]) / a, (c[1] - middle[1]) / b
            ringed = abs(dx) + abs(dz)
            low = abs(c[1] - 3.62) < .02 or abs(c[1] - 5.40) < .02
            colour = main if not whole else second if ringed < .1 else main if ringed < 1.1 else second if ringed < 2.1 or low else "glass"
            shrink = [(c0 + (p - c0) * .985, c1 + (q - c1) * .985) for c0, c1 in ((sum(p for p, _ in shape) / len(shape), sum(q for _, q in shape) / len(shape)),) for p, q in shape]
            panes.setdefault((colour, dice().randrange(3)), []).append(shrink)
            for p, q in zip(shape, shape[1:] + shape[:1]):
                if abs(p[0] - q[0]) > 1e-3 and abs(abs((p[1] - q[1]) / (p[0] - q[0])) - b / a) < .02 and q[1] > p[1]:
                    leads.append((p, q))
    for (colour, _), shapes in panes.items():
        points, faces = [], []
        for shape in shapes:
            tilt = dice().uniform(-.012, .012)
            n, base, c0 = len(shape), len(points), sum(p for p, _ in shape) / len(shape)
            points += [(p, GLASS_Y - .003 + (p - c0) * tilt, q) for p, q in shape] + [(p, GLASS_Y + .003 + (p - c0) * tilt, q) for p, q in shape]
            faces += [tuple(range(base, base + n)), tuple(range(base + 2 * n - 1, base + n - 1, -1))]
        coarse(finish(raw(points, faces), colour, edge=0))
    points, faces = [], []
    for p, q in leads:
        d = (V(q) - V(p)).normalized()
        n = V((-d.y, d.x)) * .0055
        base = len(points)
        for c in (p, q):
            points += [(c[0] + n.x, GLASS_Y, c[1] + n.y), (c[0], GLASS_Y - .0085, c[1]), (c[0] - n.x, GLASS_Y, c[1] - n.y), (c[0], GLASS_Y + .0085, c[1])]
        faces += [(base + e, base + (e + 1) % 4, base + 4 + (e + 1) % 4, base + 4 + e) for e in range(4)]
    coarse(finish(raw(points, faces), "lead", edge=0))


def area_(shape):
    return sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(shape, shape[1:] + shape[:1])) / 2


def rose(bay):
    """A wheel of twelve petals in the guild's colours, its hub a gilded gear."""
    main = ("glass_blue", "glass_red", "glass_green")[bay]
    c = (0, ROSE_Z)
    for i in range(12):
        t = pi / 6 * i
        with placed((0, GLASS_Y, ROSE_Z), X90 @ turned(0, 0, t)):
            petal = [(.135, -.020), (.27, -.062), (.345, -.070), (.395, -.045), (.410, 0), (.395, .045), (.345, .070), (.27, .062), (.135, .020)]
            coarse(plate(main if i % 2 else "glass_gold", petal, .006, edge=0))
            sweep("lead", [(x, y, 0) for x, y in petal], .0065, closed=True, round_=-1)
            wedge_ = [(.415 * math.cos(pi / 12), .415 * math.sin(pi / 12)), (.355, .076), (.285, .068), (.285 * math.cos(pi / 6) + .068 * math.sin(pi / 6), .285 * math.sin(pi / 6) - .068 * math.cos(pi / 6)), (.355 * math.cos(pi / 6) + .076 * math.sin(pi / 6), .355 * math.sin(pi / 6) - .076 * math.cos(pi / 6))]
            plate("glass", wedge_, .005, edge=0)
    with placed((0, GLASS_Y, ROSE_Z), X90):
        gear("gold", 24, .0095, .030, spokes=0, bore=.060)
        lathe("glass_red", [(0, -.003), (.062, -.003), (.062, .003), (0, .003)], sides=24)
        lathe("glass", [(.10, -.002), (.42, -.002), (.42, .001), (.10, .001)], (0, 0, -.012), sides=48)


def window(bay):
    y = GLASS_Y
    h = section(y, -.115, 16)
    outline = flat([(h[0][0], SILL)] + h + [(h[-1][0], SILL)])[::-1]
    holes = lights()
    plate("stone_cut", outline, .13, (0, y, 0), FRONT, holes=[o for _, o in holes], edge=.010, rounds=1)
    for kind, o in holes:
        for s in (-1, 1):
            beaded((0, y + s * .060, 0), None, [(p, q) for p, q in o] + [o[0]], .0085 if kind != "eye" else .006)
    for kind, o in holes[:2]:
        leaded(o, bay, 0)
        m = (min(p[0] for p in o) + max(p[0] for p in o)) / 2
        for z in (3.85, 4.45, 5.05):                                    # iron bars that carry the lead
            box("iron_forged", (LIGHT + .02, .012, .016), (m, y - .020, z), edge=.002)
    rose(bay)
    with placed((0, y, 6.985), X90):
        lathe("glass_gold", [(0, -.003), (.126, -.003), (.126, .003), (0, .003)], sides=20)
    # sill, and the oak arch that closes the hood
    rib(y, .100, .20, "oak", -.020, .006)
    rib(Y1 - .03, .11, .06, "oak", .010, .006)
    for s in (0,):
        beaded((0, Y1 + .008, 0), None, section(Y1 - .03, -.090, 18), .012)


def gutters():
    for i, x in enumerate(LINES):
        if i in (1, 2):
            line = [(-.080, .10), (-.072, .012), (-.05, 0), (.05, 0), (.072, .012), (.080, .10), (.074, .10), (.066, .018), (.046, .006), (-.046, .006), (-.066, .018), (-.074, .10)]
            sweep("lead", [(x, Y0 - .06, SPRING + .012), (x, 0, SPRING + .020), (x, Y1, SPRING + .028)], [(p, q) for p, q in line], edge=0)
            spout = [V((x, Y0 - .02, SPRING + .02)), V((x, Y0 - .10, SPRING + .03)), V((x, Y0 - .17, SPRING + .045)), V((x, Y0 - .23, SPRING + .03))]
            for p in spout:
                p.y = max(p.y, -4.49)
            sweep("gold", spout, .038, round_=0)
            lathe("gold", [(.030, -.012), (.050, -.012), (.054, 0), (.050, .012), (.030, .012)], (x, Y0 - .08, SPRING + .025), X90, sides=18)
        else:
            s = -1 if i == 0 else 1
            c = x + s * -.083 + s * .075 + s * .005
            r = .060
            arc = [(r * math.cos(t), r * math.sin(t)) for t in (pi + pi * q / 8 for q in range(9))]
            arc = arc + [((r - .005) * math.cos(t), (r - .005) * math.sin(t)) for t in (2 * pi - pi * q / 8 for q in range(9))]
            sweep("copper_old", [(c + s * .02, Y0, SPRING + .015), (c + s * .02, Y1, SPRING - .010)], arc, edge=0)
            sweep("copper_old", [(c + s * .02 + s * r, Y0, SPRING + .017), (c + s * .02 + s * r, Y1, SPRING - .008)], .008, round_=0)
            for q in range(9):
                y = Y0 + .25 + q * (Y1 - Y0 - .5) / 8
                sweep("iron_forged", [(c + s * .02 + (r + .004) * math.cos(t), y, SPRING + .003 + (r + .004) * math.sin(t)) for t in (pi + pi * e / 8 for e in range(9))], rect(.004, .024) if False else [(-.012, -.002), (.012, -.002), (.012, .002), (-.012, .002)])


def make():
    for bay, x in enumerate((WHEELS, COPY, SAW)):
        with placed((x, 0, 0)):
            for side in (-1, 1):
                slates(side)
                boards(side)
            front()
            for y in (-2.75, -1.35, .05, 1.45, 2.55):
                rib(y, .10, .060)
            window(bay)
            ridge()
            finial()
    gutters()


from carving_shop.slim import lighten  # noqa: E402
make = lighten(make)
