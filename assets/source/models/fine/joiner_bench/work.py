"""Above and beside the bench: the lifted shaft with the peg drum, the three mallets, and the rod that swings the scroll plate.

The drum is built like that of a barrel organ: brass pegs carry iron bridges. While a bridge passes under the roller of a
horn, it holds the mallet up; where the bridge ends, the mallet falls. The sheave in the west lifts and lowers a long rod,
its bell crank pushes the link, the link swings the plate."""
import kit
from joiner_bench.house import VX
from hearth.drive import YZ, bevel, bent, box, hull, lathe, nail, nut, plate, rivet, tube
from joiner_bench import motion as m
from joiner_bench.slim import slim
from workshops.portal import lifted_shaft
from workshops.shared import *

BODY = .385
FLOOR = .045


# ------------------------------------------------------------------------------------------------ on the shaft

def bridge(x, a, b, steps, wide=.052):
    """Iron strip on brass pegs. a, b: turns of the drive between which it passes the roller."""
    line = m.track(plan_of(x), a, b, steps)
    rings = []
    for i, p in enumerate(line):
        q, r = line[max(0, i - 1)], line[min(steps, i + 1)]
        d = V((r[0] - q[0], r[1] - q[1])).normalized()
        n = V((-d.y, d.x))
        if n.dot(V(p)) > 0:
            n = -n
        thick = .008
        inner = V(p) + n * thick
        rings.append([(x - wide / 2, *p), (x + wide / 2, *p), (x + wide / 2, *inner), (x - wide / 2, *inner)])
    loft("iron_forged", rings, edge=.0012, rounds=1, grain=0)
    # pegs, .10 apart along the drum's skin, and one right under each end
    around = [math.atan2(p[1], p[0]) for p in line]
    for i in range(1, len(around)):
        while around[i] - around[i - 1] > pi:
            around[i] -= 2 * pi
        while around[i] - around[i - 1] < -pi:
            around[i] += 2 * pi
    total = around[-1] - around[0]
    count = max(1, round(abs(total) * BODY / .115))
    for k in range(count + 1):
        t = around[0] + math.copysign(.018, total) + (total - 2 * math.copysign(.018, total)) * k / count
        i = min(range(len(line)), key=lambda j: abs(around[j] - t))
        reach = math.hypot(*line[i]) - .006
        if reach - BODY < .03:
            continue
        u = V((0, math.cos(t), math.sin(t)))
        for s in (-1, 1) if reach - BODY > .10 and k in (0, count) else (0,):
            at_ = V((x + s * .014, 0, 0))
            lathe("brass", [(.017, 0), (.017, .004), (.0105, .010), (.0085, .020), (.0075, reach - BODY - .010), (.0095, reach - BODY)], at_ + u * BODY, towards(u), 10)


def plan_of(x):
    return next(k["plan"] for k in m.MALLETS if k["x"] == x)


def drum():
    long = 1.0
    for i in range(24):                              # staves
        a = 2 * pi * (i + .5) / 24
        wide = 2 * BODY * math.tan(pi / 24)
        box("oak", (long, wide - .0015, .030), (0, (BODY - .015) * math.cos(a), (BODY - .015) * math.sin(a)), turned(a - pi / 2), edge=0, grain=0)
    for x in (-.482, -.335, -.1125, .1125, .335, .482):
        w = .018 if abs(x) > .4 else .009
        lathe("iron_forged", [(BODY - .004, x - w), (BODY + .0055, x - w), (BODY + .0055, x + w), (BODY - .004, x + w)], turn=Y90, sides=48)
    for s in (-1, 1):
        with placed((s * .455, 0, 0), Y90):
            lathe("oak_dark", [(.290, -.022), (.352, -.022), (.352, .022), (.290, .022), (.290, -.022)], sides=48, edge=.003)
            curved_spokes(6, .060, .312, .016, z=s * .026, bend=.40, slim=.030, wide=(.050, .080), rivets=.009, side=s)
            lathe("iron_forged", [(.040, -.050), (.072, -.050), (.080, -.042), (.080, .042), (.072, .050), (.040, .050), (.040, -.050)], sides=28)
            wedge((0, .053, s * .02), (0, 0, s), (0, 1, 0), .115, .020, .012)
    for k in m.MALLETS:
        steps = [p for p in k["plan"]]
        first = steps[0][1]
        last = steps[-1]
        bridge(k["x"], last[1] + .035, 1 + first, 64)
        if len(steps) > 2:
            bridge(k["x"], steps[1][1] + .012, steps[2][1], 16)
        # the holes of other tunes
        busy = [((last[1] + .03) % 1, first)] + ([(steps[1][1], steps[2][1])] if len(steps) > 2 else [])
        for i in range(48):
            u = (i + .5) / 48
            if any((a <= u <= b) if a < b else (u >= a or u <= b) for a, b in busy):
                continue
            t = -2 * pi * u
            for off in (-.03, .03):
                d = V((0, math.cos(t), math.sin(t)))
                kit._repeat(("hole", 1), lambda: lathe("iron_cast", [(.0075, 0), (0, 0)], sides=8), at(V((k["x"] + off, 0, 0)) + d * (BODY + .0006), towards(d)))


def sheave(x, throw, phase):
    """An eccentric: a cast disc with three pointed openings, wedged on the shaft out of its middle."""
    r = throw + .062
    with placed((x, throw * math.cos(phase), throw * math.sin(phase))):
        holes, back = [], phase + pi
        for i in (-1, 0, 1):
            a = phase + i * .95
            c, n = V((math.cos(a), math.sin(a))), V((-math.sin(a), math.cos(a)))
            arch = [(-.036, 0)] + pointed(.072, .035, 6) + [(.036, 0)] if r > .26 else [(-.026, 0)] + pointed(.052, .025, 6) + [(.026, 0)]
            holes.append([tuple(c * (r * .36 + q) + n * p) for p, q in arch])
        shaft = [(-throw * math.cos(phase) + .045 * math.cos(t), -throw * math.sin(phase) + .045 * math.sin(t)) for t in (2 * pi * i / 24 for i in range(24))]
        plate("iron_cast", circle(r, 64), .044, turn=YZ, holes=holes + [shaft], edge=.002)
        for s in (-1, 1):
            tube("iron_cast", (s * .022, 0, 0), (s * .027, 0, 0), r + .008, r - .030, 64, .0012)
            with placed((s * .039, -throw * math.cos(phase), -throw * math.sin(phase))):
                lathe("iron_cast", [(.045, -.014), (.072, -.014), (.072, .014), (.045, .014), (.045, -.014)], turn=Y90, sides=28, edge=.002)


def carried():
    drum()
    for s in (-1, 1):
        for q in (.695, .905):
            collar(s * q, 0, 0, (1, 0, 0), .046, .030, .015)
    sheave(-m.ECC_X, m.ECC, pi / 2)
    sheave(m.ECC_X, m.PRESS_ECC, m.PRESS_AT)
    # the bevel wheel that drives the great wheel in the gable, see house.py
    bevel("bronze", 18, 18, .012, (VX, 0, 0), (-1, 0, 0), (0, 0, 1), bore=.0465)


# ------------------------------------------------------------------------------------------------ the two frames

def frames():
    hy, hz = m.HINGE
    for s in (-1, 1):
        x = s * m.CHEEK
        for y, wide, high in ((0, .165, 2.80), (1.05, .135, 2.13)):
            stack("stone_cut", [(0, 0), (0, FLOOR + .13), (.012, FLOOR + .15), (.012, FLOOR + .165), (.028, FLOOR + .195)], .235, wide + .11, (x, y, 0), edge=.005)
            stopped("oak", .125, wide, FLOOR + .195, high, .018, .34, (x, y, 0))
            drive.band(.125, wide, .034, (x, y, FLOOR + .235))
        # head of the front post: a carved bolster under the bearing
        side = [(-.205, 2.90), (-.205, 2.872), (-.192, 2.864), (-.188, 2.846), (-.172, 2.826), (-.146, 2.814), (-.140, 2.798), (-.125, 2.780), (-.085, 2.772)]
        plate("oak", side + [(-p, q) for p, q in side[::-1]], .140, (x, 0, 0), YZ, edge=.004, grain=1)
        drive.band(.125, .165, .030, (x, 0, 2.735))
        # rail that carries hinge and buffers, with a half arch from each post
        hewn_beam((x, .083, 1.865), (x, .982, 1.865), .095, .130, ((.10, .80),), .012)
        frame.tusk((x, 1.05 + .0675, 1.865), (0, 1, 0), .042, .080, .075)
        brace((x, .0825, 1.38), (0, 1, 0), 1.800, .4, .075, .060, .62)
        brace((x, .9825, 1.38), (0, -1, 0), 1.800, .4, .075, .060, .62)
        # iron stand of the hinge axle
        foot = [(-.115, 0), (.115, 0), (.115, .014), (.060, .022), (.030, .060), (.026, .150), (.044, .192)]
        arc = [(.046 * math.cos(t), .220 + .046 * math.sin(t)) for t in (-.6 + (pi + 1.2) * i / 12 for i in range(13))]
        plate("iron_forged", foot + arc + [(-p, q) for p, q in foot[:1:-1]] + [(-.115, .014)], .050, (x, hy, 1.930), YZ, edge=.003)
        for q in (-.088, .088):
            nut((x, hy + q, 1.944), None, .022)
        tube("bronze", (x - .032, hy, hz), (x + .032, hy, hz), .031, .0205, 24, .001)
        # head of the rear post
        stack("oak", [(.010, 2.125), (-.012, 2.14), (-.012, 2.165), (.006, 2.180), (.040, 2.215), (.062, 2.245), (.0665, 2.250)], .135, .135, (x, 1.05, 0), edge=.003)
    rod("steel", (-m.CHEEK - .055, hy, hz), (m.CHEEK + .055, hy, hz), .0205, 24, rounds=1)
    for s in (-1, 1):                                              # broad brass caps over the ends of the pivot
        lathe("brass", [(0, 0), (.072, 0), (.072, .016), (.050, .024), (.030, .030), (0, .032)], (s * (m.CHEEK + .058), hy, hz), towards((s, 0, 0)), 24)
    for s in (-1, 1):
        wedge((s * (m.CHEEK + .042), hy, hz), (0, 0, -1), (1, 0, 0), .075, .016, .008)
    # tie between the rear posts, under it two small braces
    hewn_beam((-m.CHEEK + .0625, 1.05, 2.02), (m.CHEEK - .0625, 1.05, 2.02), .09, .12, ((.12, 2 * m.CHEEK - .245),), .012)
    for s in (-1, 1):
        for q in (-.02, .02):
            peg((s * m.CHEEK + s * q, 1.05 - .0675, 2.02 + q), (0, -1, 0), .009)
    # buffer beam: the helves come to lie on leather
    y = .33
    hewn_beam((-m.CHEEK + .0475, y, 1.862), (m.CHEEK - .0475, y, 1.862), .10, .115, ((.10, 2 * m.CHEEK - .195),), .012)
    for s in (-1, 1):
        frame.tusk((s * (m.CHEEK + .0475), y, 1.862), (s, 0, 0), .05, .07, .07)
    for k in m.MALLETS:
        a, high = lean(k), sizes(k)[1]
        z = hz - (hy - y) * math.tan(a) - high / 2 / math.cos(a) - .001
        w = sizes(k)[0] + .035
        with placed((k["x"], y, 0)):
            for i in range(3):
                t = (z - 1.9195) / 3
                box("leather", (w - .004 * i, .085, t - .0006), (0, (i - 1) * -.0015, 1.9195 + t * (i + .5)), edge=.002)
            for s in (-1, 1):
                nail((s * (w / 2 + .012), 0, 1.9195), None, .016)


# ------------------------------------------------------------------------------------------------ the mallets

def sizes(k):
    return {"light": (.076, .100), "middle": (.090, .118), "heavy": (.108, .138)}[k["name"]]


def eye_z(k):
    return m.HEAD_Z + .55 * k["high"]


REACH = m.HINGE[0] - m.BY


def lean(k):
    return math.atan2(m.HINGE[1] - eye_z(k), REACH)


def mallet(k):
    hy, hz = m.HINGE
    w, h = sizes(k)
    a = lean(k)
    with moving("mallet_" + k["name"], (k["x"], hy, hz), turned(-m.LIFT * m.raised(k["plan"], 0)), mallet=1):
        along = turned(a) @ X90                                   # local z runs down the helve to the south, y up
        far = REACH / math.cos(a)
        end = far + k["deep"] / 2 + .075
        # helve, thick at the hinge, slim before the head
        rows = [(.045, w * 1.12, h * 1.05, .004), (.30, w * 1.12, h * 1.05, .010), (.62, w, h, .016), (far - k["deep"] / 2 - .16, w * .86, h * .84, .016), (far - k["deep"] / 2 - .03, w * .86, h * .84, .006), (end - .008, w * .82, h * .80, .004), (end, w * .74, h * .74, .004)]
        loft("oak", [[(x, y, z) for x, y in eight(p, q, c)] for z, p, q, c in rows], place=along, edge=.0015, grain=2)
        with placed(turn=along):
            for z, p, q in ((.105, w * 1.12, h * 1.05), (.275, w * 1.12, h * 1.05), (far - k["deep"] / 2 - .055, w * .86, h * .84)):
                band((0, 0, z), (0, 0, 1), (1, 0, 0), p, q, .024, .0045)
            # an iron flitch along the top of the arm, pinned through: it reads from afar
            box("steel", (w * .34, .007, far - .46), (0, h * .43 + .004, .30 + (far - .46) / 2), edge=.0015)
            key((0, 0, far + k["deep"] / 2 + .040), (0, -1, 0), (0, 0, 1), h + .055, .024, .011)
        head(k)
        # cast hub with a socket for the helve and a fork root for the horn
        wide = w + .034
        lathe("iron_cast", [(.021, -wide / 2 - .012), (.046, -wide / 2 - .012), (.052, -wide / 2), (.052, wide / 2), (.046, wide / 2 + .012), (.021, wide / 2 + .012), (.021, -wide / 2 - .012)], turn=Y90, sides=28, edge=.002)
        with placed(turn=along):
            for s in (-1, 1):
                cheek = [(-h * .62, .0), (-h * .62, .06), (-h * .44, .27), (-h * .20, .335), (h * .20, .335), (h * .44, .27), (h * .62, .06), (h * .62, 0)]
                plate("iron_forged", cheek, .008, (s * (w * .56 + .005), 0, 0), YZ, edge=.002)
                for z in (.155, .215, .305):
                    nail((s * (w * .56 + .009), 0, z), towards((s, 0, 0)), .016)
        # horn: a forged bar up to the roller, its end split into a fork
        ry, rz = m.ROLL
        top = V((0, ry, rz))
        d = top.normalized()
        bow = [V((0, 0, .03)), V((0, .035, .16)), V((0, .030, .32)), V((0, -.030, .50)), V((0, -.135, .67)), top - d * .125]
        forged(smooth_line(bow), (1, 0, 0), lambda t: .044 - .012 * t, lambda t: .030 - .010 * t)
        way = (top - bow[-2]).normalized()
        for s in (-1, 1):
            forged(smooth_line([top - d * .135 + V((s * .010, 0, 0)), top - d * .100 + V((s * .022, 0, 0)), top - d * .060 + V((s * .0365, 0, 0)), top + V((s * .0365, 0, 0)) + d * .018]), (0, d.z, -d.y), .024, .009)
        band(top - d * .128, d, (1, 0, 0), .036, .024, .022, .004)
        rod("steel", top + V((-.046, 0, 0)), top + V((.046, 0, 0)), .0085, 12, edge=0)
        tube("steel", top + V((-.029, 0, 0)), top + V((.029, 0, 0)), m.ROLLER, .0085, 24, .002)
        # stay that ties the horn to the helve
        p = bow[3] + V((0, -.010, 0))
        q = V((0, -.56 * math.cos(a), -.56 * math.sin(a))) + V((0, -math.sin(a), math.cos(a))) * h * .52
        rod("iron_forged", p, q, .008, 10, edge=0)
        band(q + (p - q).normalized() * .02, p - q, (1, 0, 0), .018, .018, .03, .003)
        with placed(turn=along):
            band((0, 0, .56), (0, 0, 1), (1, 0, 0), w * 1.03, h * 1.02, .030, .0045)


def smooth_line(points, steps=5):
    """A round line through all points."""
    p = [V(points[0]) * 2 - V(points[1])] + [V(q) for q in points] + [V(points[-1]) * 2 - V(points[-2])]
    out = []
    for i in range(1, len(p) - 2):
        for j in range(steps):
            t = j / steps
            out.append(.5 * (2 * p[i] + (p[i + 1] - p[i - 1]) * t + (2 * p[i - 1] - 5 * p[i] + 4 * p[i + 1] - p[i + 2]) * t * t + (3 * p[i] - p[i - 1] - 3 * p[i + 1] + p[i + 2]) * t ** 3))
    return out + [p[-2]]


def head(k):
    """Stands upright when the mallet lies. The light one is oak, the middle one oak with broad iron, the heavy one cast."""
    wx, wy, hh = k["wide"], k["deep"], k["high"]
    z0 = m.HEAD_Z - m.HINGE[1]
    heavy = k["name"] == "heavy"
    with placed((0, -REACH, z0)):
        rows = [(.014, .94, .014), (.055, .97, .018), (hh * .5, 1.0, .026), (hh - .050, .95, .020), (hh - .012, .90, .016), (hh, .84, .012)]
        surface = "iron_cast" if heavy else "oak"
        loft(surface, [[(x, y, z) for x, y in eight(wx * s, wy * s, c)] for z, s, c in rows], edge=.003, grain=2)
        box("leather", (wx * .92, wy * .93, .016), (0, 0, .008), edge=.004)
        bands = ((.050, .030), (hh - .050, .026)) if k["name"] == "light" else ((.055, .044), (hh - .062, .040)) if not heavy else ((.040, .022), (hh - .040, .022))
        for z, high in bands:
            s = .985 if z < hh / 2 else .955
            o, i = eight(wx * s + .010, wy * s + .010, .024), eight(wx * s - .010, wy * s - .010, .020)
            plate("iron_forged" if not heavy else "steel", o, high, (0, 0, z), holes=[i], edge=.002)
            if not heavy:
                for t in (-1, 1):
                    for q in (-.28, .28):
                        nail((t * (wx * s / 2 + .005), q * wy, z), towards((t, 0, 0)), .014)
                    nail((0, t * (wy * s / 2 + .005), z), towards((0, t, 0)), .014)
        if heavy:                                                  # a ring to lift it by
            sweep("iron_forged", [(0, .030 * math.cos(t), hh + .036 + .030 * math.sin(t)) for t in (2 * pi * i / 16 for i in range(16))], .0055, closed=True, round_=1)
            lathe("iron_forged", [(.016, hh), (.014, hh + .010), (.009, hh + .014), (0, hh + .015)], sides=14)


# ------------------------------------------------------------------------------------------------ from the shaft to the scroll plate

def rods():
    y, z = m.eccentric(0)
    r = m.ECC + .062
    with moving("long_rod", (-m.ECC_X, y, z), turned(m.rod_lean(0)), rod=1):
        tube("bronze", (-.020, 0, 0), (.020, 0, 0), r + .006, r + .001, 64, .001)
        tube("iron_forged", (-.017, 0, 0), (.017, 0, 0), r + .030, r + .006, 64, .002)
        for s in (-1, 1):                                          # ears of the split strap
            box("iron_forged", (.034, .040, .052), (0, s * (r + .042), 0), edge=.003)
            nut((0, s * (r + .046), .026), None, .020)
            nut((0, s * (r + .046), -.026), towards((0, 0, -1)), .020)
        low = -m.ROD_LONG
        plate("iron_forged", [(-.115, -r - .012), (-.055, -r - .040), (-.026, -r - .085), (-.018, -r - .14), (.018, -r - .14), (.026, -r - .085), (.055, -r - .040), (.115, -r - .012), (.06, -r - .022), (0, -r - .027), (-.06, -r - .022)], .030, turn=YZ, edge=.003)
        twist("iron_forged", (0, 0, -r - .12), (0, 0, low + .10), .026, 2.0, .20, 48)
        band((0, 0, -r - .135), (0, 0, 1), (1, 0, 0), .032, .034, .026, .003)
        fork(V((0, 0, low)), V((0, 0, 1)), V((1, 0, 0)))
    y, z = m.PIVOT
    with moving("bell_crank", (-m.ECC_X, y, z), turned(m.crank_angle(0)), crank=1):
        plate("iron_forged", hull([(0, 0, .052), (-m.ARM_1, 0, .026)], 6), .022, turn=YZ, edge=.003)
        plate("iron_forged", hull([(0, 0, .052), (0, -m.ARM_2, .026)], 6), .022, turn=YZ, edge=.003)
        forged([(0, -.20 * math.cos(t) * 1.0, -.20 * math.sin(t)) for t in (pi / 2 * i / 8 for i in range(9))], (1, 0, 0), .018, .016)
        tube("bronze", (-.036, 0, 0), (.036, 0, 0), .034, .0205, 24, .0015)
        tube("iron_forged", (-.030, 0, 0), (.030, 0, 0), .046, .033, 24, .0015)
        for p in ((0, -m.ARM_1, 0), (0, 0, -m.ARM_2)):
            pin(V(p))
    # its axle: from the rail of the frame to a forged standard outside
    rail = z - .005
    hewn_beam((-m.CHEEK, .083, rail), (-m.CHEEK, .982, rail), .080, .105, ((.10, .80),), .010)
    rod("steel", (-m.CHEEK - .060, y, z), (-m.ECC_X - .160, y, z), .020, 20, rounds=1)
    x = -m.ECC_X - .115
    with placed((x, y, 0)):
        foot_stone(0, 0, .15, .19, .19, FLOOR)
        twist("iron_forged", (0, 0, FLOOR + .14), (0, 0, z - .040), .032, 1.0, .25, 40)
        band((0, 0, FLOOR + .165), (0, 0, 1), (1, 0, 0), .036, .036, .030, .005)
        tube("iron_forged", (-.022, 0, z), (.022, 0, z), .042, .0205, 24, .002)
    wedge((x - .032, y, z), (0, 0, -1), (1, 0, 0), .065, .014, .007)
    with placed((-m.CHEEK - .040, y, z), towards((-1, 0, 0))):
        plate("iron_forged", hull([(0, 0, .046), (-.085, 0, .02), (.085, 0, .02)], 5), .012, (0, 0, .006), turned(0, 0, pi / 2), edge=.002)
        for q in (-.078, .078):
            nut((0, q, .012), None, .018)
    # link
    from joiner_bench.moves import link_ends
    a, b = map(V, link_ends(0))
    with moving("link", a, link=1):
        d = b - a
        way = d.normalized()
        fork(V((0, 0, 0)), way, V((1, 0, 0)))
        forged([way * .085, way * .20, way * (d.length - .26), way * (d.length - .165)], (0, 0, 1), .030, .016)
        up = V((0, 0, 1))
        fork(d, -way, up, .150)
        rod("steel", d - up * .034, d + up * .034, .0135, 16, edge=.001, rounds=1)
        lathe("iron_forged", [(.020, 0), (.020, .008), (.012, .012), (0, .012)], d + up * .030, sides=14)


def pin(p):
    """A steel pin across, its ends riveted over washers."""
    rod("steel", p - V((.036, 0, 0)), p + V((.036, 0, 0)), .0135, 14, edge=.001, rounds=1)


def fork(p, way, across, long=.070):
    """The forked end of a rod: p is the middle of its pin, `way` leads from there along the rod."""
    way, across = V(way).normalized(), V(across).normalized()
    turn = Matrix((way, across.cross(way), across)).transposed().to_4x4()
    for s in (-1, 1):
        plate("iron_forged", hull([(0, 0, .024), (long, 0, .015)], 6), .009, p + across * s * .019, turn, holes=[circle(.0136, 12)], edge=.002)
    box("iron_forged", (.036, .032, .047), p + way * (long + .012), turn, edge=.004)


GUIDE = -.70                                # y of the comb that leads the arms
TEETH = (-.335, -.118, .118, .335)          # one iron bar each side of every arm


def guide():
    """A comb that stands on the bench: two posts in the fields between two jaws, a sill and a head, and between them
    iron bars in which each arm rises and falls."""
    low, high = 1.50, 2.30
    for s in (-1, 1):
        x = s * m.CHEEK
        box("iron_forged", (.17, .15, .020), (x, GUIDE, 1.010), edge=.003)
        stopped("oak", .105, .095, 1.02, high, .014, .10, (x, GUIDE, 0))
        for z in (1.06, high - .10):
            drive.band(.105, .095, .030, (x, GUIDE, z))
        brace((x - s * .0525, GUIDE, 2.02), (-s, 0, 0), high, .22, .060, .055, .55)
    for z, tall in ((low, .075), (high + .055, .110)):
        hewn_beam((-m.CHEEK - .09, GUIDE, z), (m.CHEEK + .09, GUIDE, z), .085, tall, ((.14, 2 * m.CHEEK + .04),), .012)
        for x in TEETH:
            box("iron_forged", (.050, .100, .014), (x, GUIDE, z + (tall / 2 if z < 2 else -tall / 2)), edge=.002)
    for x in TEETH:
        rod("steel", (x, GUIDE, low), (x, GUIDE, high + .05), .016, 12, edge=0)


def make():
    guide()
    lifted_shaft(4.5, m.HIGH, m.PORTAL, (-m.CHEEK, m.CHEEK), carried)
    frames()
    for k in m.MALLETS:
        mallet(k)
    rods()
    slim()
