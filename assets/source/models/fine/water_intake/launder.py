"""The way of the water: a copper hopper inside the wheel takes what the buckets pour, an open launder leads it past the west
arch to a standpipe with a strainer under a small slated spire, and from its foot the pipe leaves to the north."""
from hearth import dial, drive
from hearth.frame import loft
from power.common import *
from water_intake import sizes as s
from water_intake.moves import fall

box, plate, lathe, tube, nail, bolt, rivet = drive.box, drive.plate, drive.lathe, drive.tube, drive.nail, drive.bolt, drive.rivet
WIDE, DEEP = .180, .235                 # half width at the lip and depth of the launder
X, Y = s.TOWER
HEAD, EAVE = 5.25, 6.06                 # rim of the basin, eaves of the spire
RADIUS = .205


def way():
    """The middle line of the launder's floor, and how far along it each point lies (0 to 1)."""
    flat_ = drive.bent([V((*p, 0)) for p in s.LAUNDER], .75, 14)
    fine = [flat_[0]]
    for a, b in zip(flat_, flat_[1:]):
        n = max(1, round((b - a).length / .12))
        fine += [a.lerp(b, k / n) for k in range(1, n + 1)]
    run = [0]
    for a, b in zip(fine, fine[1:]):
        run.append(run[-1] + (b - a).length)
    return [V((p.x, p.y, s.channel(r / run[-1]))) for p, r in zip(fine, run)], run


def section(grow=0.0):
    """Half round below with upright sides: (across, up) from one lip to the other."""
    w = WIDE + grow
    return [(-w, DEEP), (-w, .150)] + [(-w * math.cos(a), .150 - (.150 + grow) * math.sin(a)) for a in (pi * k / 12 for k in range(1, 12))] + [(w, .150), (w, DEEP)]


def across(path, i):
    d = (path[min(i + 1, len(path) - 1)] - path[max(i - 1, 0)])
    return V((d.y, -d.x, 0)).normalized()


def skin(path, line, surface, **more):
    return loft(surface, [[p + across(path, i) * u + V((0, 0, v)) for u, v in line] for i, p in enumerate(path)], **{"edge": 0, "grain": 0, **more})


def channel():
    path, run = way()
    skin(path, section() + section(-.004)[::-1], "copper_old")
    for q in (-1, 1):                   # an oak rail under each rolled lip carries the sheet
        side_ = [p + across(path, i) * q * (WIDE + .024) + V((0, 0, DEEP - .030)) for i, p in enumerate(path)]
        sweep("oak", side_[:-4], rect(.042, .066), edge=.003, rounds=1)
        sweep("copper", [p + across(path, i) * q * WIDE + V((0, 0, DEEP + .004)) for i, p in enumerate(path)], .010, round_=1)
    # water
    line = [(-WIDE + .008, .125), (WIDE - .008, .125), (WIDE - .012, .110), (-WIDE + .012, .110)]
    skin(path, line, "liquid")
    # forged cradles under it, a pointed drop on each
    n = 9
    for k in range(1, n + 1):
        i = min(range(len(path)), key=lambda j: abs(run[j] - run[-1] * (k - .55) / n))
        p, a = path[i], across(path, i)
        if abs(p.x) < s.ARCH + .10 and p.y < 1:
            continue
        d = V((-a.y, a.x, 0))
        line = [(-WIDE - .050, DEEP + .002), (-WIDE - .050, .150)] + [(-(WIDE + .050) * math.cos(t), .150 - .162 * math.sin(t)) for t in (pi * j / 14 for j in range(1, 14))] + [(WIDE + .050, .150), (WIDE + .050, DEEP + .002)]
        sweep("iron_forged", [p + a * u + V((0, 0, v)) for u, v in line], rect(.034, .008), edge=0)
        sweep("iron_forged", [p + a * u + V((0, 0, DEEP + .008)) for u in (-WIDE - .054, 0, WIDE + .054)], rect(.026, .010), edge=0)
        for q in (-1, 1):
            nail(p + a * q * (WIDE + .054) + V((0, 0, DEEP - .030)), towards(a * q), .022)
        lathe("iron_forged", [(0, -.062), (.006, -.050), (.016, -.036), (.010, -.024), (.018, -.012), (.018, .0)], p + V((0, 0, -.012)), sides=10)
    return path, run


def saddle(path):
    """An oak block between launder and collar beam, and iron over it."""
    for t in (-1, 1):
        x = t * s.ARCH
        if x > path[0].x + .1:
            continue
        i = min(range(len(path)), key=lambda j: abs(path[j].x - x) + (path[j].y > 1) * 9)
        p = path[i]
        w = WIDE + .050
        cup = [(-(WIDE + .001) * math.cos(a), .150 - .152 * math.sin(a)) for a in (pi * k / 14 for k in range(15))]
        z = s.COLLAR - p.z + .001
        plate("oak_dark", flat([(w, z), (w + .03, z + .02), (w + .03, DEEP - .068), (WIDE + .001, DEEP - .068)] + cup[::-1] + [(-WIDE - .001, DEEP - .068), (-w - .03, DEEP - .068), (-w - .03, z + .02), (-w, z)])[::-1], .115, (p.x, p.y, p.z), SIDE, edge=.004)


def hopper(path):
    """Below the tipping buckets the launder widens to a hopper with a high back, so that nothing is spilt."""
    z = s.channel(0)
    low, top = z + DEEP, 6.150
    x0, x1, y0, y1 = -.292, .292, -.56, .60
    c = path[0].y
    a = [(x0, c - WIDE), (x1, c - WIDE), (x1, c + WIDE), (x0, c + WIDE)]
    b = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
    t = .005
    for i in range(4):
        j = (i + 1) % 4
        ring = [V((*a[i], low - .004)), V((*a[j], low - .004)), V((*b[j], top)), V((*b[i], top))]
        n = (ring[1] - ring[0]).cross(ring[3] - ring[0]).normalized() * t
        finish(raw([p - n / 2 for p in ring] + [p + n / 2 for p in ring], [(3, 2, 1, 0), (4, 5, 6, 7)] + [(k, (k + 1) % 4, (k + 1) % 4 + 4, k + 4) for k in range(4)]), "copper_old", edge=0)
        rod("bronze", ring[0], ring[3], .009, 8, 0)
    sweep("bronze", drive.bent([V((*p, top)) for p in b] + [V((*b[0], top))], .03, 3)[:-1], .011, closed=True, round_=1)
    # the closed end of the launder in the east
    plate("copper_old", [(c + u, v) for u, v in section(.002)], .008, (path[0].x + .004, 0, z), SIDE, edge=0)
    # iron stays carry the hopper from both collar beams
    for t in (-1, 1):
        for y in (y0 + .10, y1 - .10):
            u = (y - (c + math.copysign(WIDE, y - c))) / ((y0 if y < c else y1) - (c + math.copysign(WIDE, y - c)))
            h = low + (top - low) * u
            sweep("iron_forged", drive.bent([V((t * .30, y, h)), V((t * .42, y, h - .015)), V((t * (s.ARCH - .02), y, s.COLLAR + .012)), V((t * (s.ARCH + .055), y, s.COLLAR + .0055))], .05, 5), rect(.040, .010), edge=0)
            bolt((t * (s.ARCH + .015), y, s.COLLAR + .012), None, .026)
            rivet((t * .30, y, h + .003), towards((-t, 0, .2)), .010)
    # the bar on which hopper and launder lie in the east
    for y in (c - WIDE - .024, c + WIDE + .024):
        timber("oak", (path[0].x - .02, y, z + DEEP - .030), (s.ARCH + .062, y, z + DEEP - .030), .042, .066, .004, .02)
        box("oak_dark", (.110, .050, z + DEEP - .063 - s.COLLAR), (s.ARCH, y, (z + DEEP - .063 + s.COLLAR) / 2), edge=.003)


def pier(path):
    """A slim forged post on the buttress in the north-west; its forked head holds the launder half way."""
    y = s.limb(3.81) + s.BAND / 2 + .01
    i = min(range(len(path)), key=lambda j: abs(path[j].y - y))
    p, a = path[i], across(path, i)
    # height of the buttress there
    x0, out, head, low = s.ARCH + s.THICK / 2, 2.86, 3.96, .56
    line = [(out - q, head + h) for q, h in quarter(out - x0, head - low, 60)[0]]
    z = min(line, key=lambda c: abs(c[0] + p.x))[1]
    foot = V((p.x, y, z))
    top = p.z - .30
    box("iron_forged", (.10, .10, .16), foot + V((0, 0, .015)), edge=.004)
    drive.twist("iron_forged", foot + V((0, 0, .06)), (p.x, y, top - .02), .042, 1.5)
    lathe("iron_forged", [(0, -.05), (.030, -.05), (.040, -.035), (.040, -.020), (.030, -.010), (.030, .010), (0, .010)], (p.x, y, top), sides=16)
    for q in (-1, 1):
        e = p + a * q * (WIDE + .054)
        sweep("iron_forged", drive.bent([V((p.x, y, top)), V((p.x, y, top)) + a * q * .10 + V((0, 0, .05)), V((e.x, e.y, p.z + .02)), V((e.x, e.y, p.z + DEEP - .01))], .08, 6), rect(.032, .014), edge=0)
        nail(V((e.x, e.y, p.z + DEEP - .035)) + a * q * .007, towards(a * q), .024)


def tower():
    """A copper standpipe on a stone of eight sides, bound with rings; its basin on top is open below the spire."""
    with placed((X, Y, 0)):
        eighth = turned(0, 0, pi / 8)
        for line in ([(0, 0), (.50, 0), (.50, .22), (.455, .27), (0, .27)], [(0, .272), (.43, .272), (.43, .60), (.445, .615), (.445, .665), (.385, .72), (0, .72)]):
            lathe("stone_cut", line, turn=eighth, sides=8, edge=.007)
        for k in range(8):              # a lancet cut into each side of the stone
            a = pi / 4 * k
            f = .43 * math.cos(pi / 8)
            with placed((f * math.cos(a), f * math.sin(a), .300), turned(0, 0, a + pi / 2)):
                pointed_frame("stone_cut", .17, .12, .034, .018, (0, -.006, 0), FRONT, edge=.004, rounds=1, steps=7)
        r = RADIUS
        lathe("bronze", [(r - .01, .72), (.335, .72), (.335, .745), (.31, .755), (.265, .80), (.235, .86), (r + .014, .90), (r + .010, .93), (r - .01, .93)], sides=48)
        for k in range(8):
            a = pi / 4 * k
            bolt((.305 * math.cos(a), .305 * math.sin(a), .752), None, .030)
        lathe("copper_old", [(r - .012, .90), (r, .90), (r, 4.51), (r + .02, 4.57), (.30, 4.71), (.385, 4.87), (.405, 4.99), (.405, HEAD - .02), (.392, HEAD - .02), (.392, 4.99), (.372, 4.88), (.285, 4.72), (r - .012, 4.59)], sides=48)
        for z in (1.45, 3.15, 3.95):
            lathe("iron_forged", [(r - .001, z - .024), (r + .007, z - .023), (r + .007, z + .023), (r - .001, z + .024)], sides=40)
        for z in (.98, 2.02, 2.98, 4.47):
            lathe("bronze", [(r - .002, z - .020), (r + .009, z - .018), (r + .014, z - .007), (r + .014, z + .007), (r + .009, z + .018), (r - .002, z + .020)], sides=40)
        for z in (4.91, HEAD - .045):
            q = .400 if z < 5.0 else .405
            lathe("iron_forged", [(q - .006, z - .022), (q + .008, z - .021), (q + .008, z + .021), (q - .006, z + .022)], sides=48)
        tube("bronze", (0, 0, HEAD - .022), (0, 0, HEAD), .418, .386, 48, .003)
        lathe("liquid", [(0, 4.99), (.39, 4.99)][::-1], sides=32)
        for k in range(-5, 6):          # the strainer: bronze bars across the basin
            h = math.sqrt(.39 ** 2 - (k * .062) ** 2)
            rod("bronze", (k * .062, -h, 5.045), (k * .062, h, 5.045), .007, 8, 0)
        # tee and pipe to the opening
        n = r + .055
        with placed((0, 0, 2.5), towards((0, 1, 0))):
            lathe("bronze", [(PIPE_R - .004, .10), (n, .15), (n - .012, .20), (PIPE_R + .012, .24), (PIPE_R + .012, .27), (PIPE_R - .004, .27)], sides=40)
        for q in (-1, 1):
            lathe("bronze", [(r - .002, 2.5 + q * .290 - .025), (r + .016, 2.5 + q * .290 - .020), (r + .016, 2.5 + q * .290 + .020), (r - .002, 2.5 + q * .290 + .025)], sides=40)
        lathe("bronze", [(r - .002, 2.23), (r + .010, 2.24), (r + .010, 2.76), (r - .002, 2.77)], sides=48)
        lathe("copper_old", [(PIPE_R, .20), (PIPE_R, 5 - Y - .15)], (0, 0, 2.5), towards((0, 1, 0)), sides=48)
    pipe_end((X, 5, 2.5), (0, 1, 0))
    spire()


def spire():
    """Five slim colonnettes with pointed arches between them, and a steep roof of eight sides in slate."""
    with placed((X, Y, 0)):
        n, r, high = 5, .385, .32
        for k in range(n):              # the launder comes in through the middle of one gap
            a = 2 * pi * (k + .5) / n + math.atan2(-.36, .14)
            lathe("bronze", [(0, HEAD), (.026, HEAD), (.026, HEAD + .014), (.014, HEAD + .030), (.012, HEAD + .06), (.012, EAVE - high - .065), (.018, EAVE - high - .055), (.012, EAVE - high - .040), (.022, EAVE - high - .010), (.024, EAVE - high), (0, EAVE - high)], (r * math.cos(a), r * math.sin(a), 0), sides=12)
            b, m = a + pi / n, r * math.cos(pi / n)
            wide = 2 * r * math.sin(pi / n)
            shape = [(-wide / 2, 0), (-wide / 2 + .020, 0)] + pointed(wide - .040, 0, 7, .72)[1:-1] + [(wide / 2 - .020, 0), (wide / 2, 0), (wide / 2, high), (-wide / 2, high)]
            plate("bronze", shape[::-1], .014, (m * math.cos(b), m * math.sin(b), EAVE - high), turned(0, 0, b + pi / 2) @ X90, edge=0)
        eight = turned(0, 0, pi / 8)
        lathe("oak", [(0, EAVE), (.445, EAVE), (.452, EAVE + .012), (.452, EAVE + .040), (.43, EAVE + .052), (0, EAVE + .052)], turn=eight, sides=8, edge=.003)
        high, low = 7.30, EAVE + .045
        rim = .485
        lathe("oak_dark", [(0, low + .008), (rim - .045, low + .008), (.012, high - .05), (0, high - .05)], turn=eight, sides=8)
        flat_ = rim * math.cos(pi / 8)
        slope = math.atan2(high - low, flat_)
        long, half = math.hypot(flat_, high - low), rim * math.sin(pi / 8)
        normals = []
        for k in range(8):
            a = pi / 4 * k
            with placed((flat_ * math.cos(a), flat_ * math.sin(a), low), turned(0, 0, a + pi / 2)):
                tiles("slate", [(-half, 0), (half, 0), (.012, long * .97), (-.012, long * .97)], .092, .098, .20, .006, turn=turned(slope), tail="point", loose=.002)
            normals.append(V((math.cos(a) * math.sin(slope), math.sin(a) * math.sin(slope), math.cos(slope))))
        for k in range(8):
            a = pi / 4 * k + pi / 8
            foot, tip_ = V((rim * math.cos(a), rim * math.sin(a), low)), V((.012 * math.cos(a), .012 * math.sin(a), high))
            sweep("copper_old", [foot.lerp(tip_, t) + (foot - V((0, 0, low))).normalized() * .012 + V((0, 0, .006)) for t in (0, .5, .97)], .013, round_=0)
        lathe("copper_old", [(.050, high - .13), (.056, high - .12), (.030, high - .05), (.018, high), (.034, high + .02), (.042, high + .045), (.034, high + .07), (.014, high + .09), (.010, high + .15), (.020, high + .165), (.010, high + .18), (0, high + .30)], sides=16)


def pour():
    """What falls from the bucket that is being tipped; its length changes."""
    place, _ = fall(0.0)
    with moving("fall", tuple(place.translation), turned(pi), swings="fall"):
        rings = []
        for k in range(9):
            t = k / 8
            w, d = .225 - .05 * t, .010 + .012 * t
            rings.append([(x * w + .006 * math.sin(3 * t + x * 5), y * d, .9 * t) for x, y in [(-1, 0), (-.7, -1), (0, -.7), (.7, -1), (1, 0), (.7, 1), (0, .7), (-.7, 1)]])
        loft("liquid", rings, edge=0)
    path, _ = way()
    p = path[-1]                        # and the launder's own fall into the basin
    d = (path[-1] - path[-3]).normalized()
    line = [p + d * (.13 * t) + V((0, 0, .118 - .30 * t * t)) for t in (k / 7 for k in range(8))]
    a = across(path, len(path) - 1)
    loft("liquid", [[q + a * x + V((0, 0, z)) for x, z in ((-.165, -.006), (.165, -.006), (.165, .004), (-.165, .004))] for q in line], edge=0)


def lamps():
    """Two lanterns: one under the crown of the west arch's collar, one at the shaft's way in."""
    dial.lantern((-s.ARCH, 0, s.COLLAR - .216))
    rod("iron_forged", (-s.ARCH, 0, s.COLLAR - .19), (-s.ARCH, 0, s.COLLAR - .225), .010, 8, 0)
    marks[-1] = ("light_1", *marks[-1][1:])


def make():
    path, _ = channel()
    saddle(path)
    hopper(path)
    pier(path)
    tower()
    pour()
    lamps()
