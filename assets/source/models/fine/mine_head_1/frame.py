"""What stands still: the shaft mouth, the two pointed oak frames with their flying legs, the slim frame of the clockwork,
rails and tipping tracks, the straw hood, ladder and brake lever."""
from hearth.drive import bolt
from mine_head_1.laws import *
from parts.machine import *

PLANES = (-1.90, -.50)                      # the two pointed frames, south and north
CLEAR, SPRING, SHARP = 3.20, 5.20, .95      # the large arch
POST, THICK = .18, .15                      # width and depth of its timbers
FOOT_Z = .34
IN_SPRING, IN_SHARP, IN_BAND = 4.00, .68, .125      # the inner arch, which carries the axle
PX = CLEAR / 2 + POST / 2
FEET = (2.98, (-3.05, 1.42))                # where the flying legs stand
MID_X, MID_Y = .44, (-1.80, -.60)           # posts of the clockwork's frame
COPING = .44                                # top of the shaft mouth
PIT = -1.50
RAIL_Y, RAIL_TOP = .571, 5.53
TRACK_Y = .572
SPIN = X90                                  # stands a wheel up: round -y, its zero to the east, a quarter up


def bearing(x, y, z, r, deep=.10, wide=.085, cup=True):
    """A forged strap over a bronze shell, bolted on the timber below it, for an axle that runs south to north."""
    drop = r + .038
    arc = lambda q, a0, a1: [(q * math.cos(a), q * math.sin(a)) for a in (a0 + (a1 - a0) * i / 14 for i in range(15))]
    plate("iron_forged", flat([(-wide - .02, -drop), (wide + .02, -drop), (wide + .02, -drop + .012), (r + .024, -drop + .020)] + arc(r + .022, 0, pi) + [(-r - .024, -drop + .020), (-wide - .02, -drop + .012)]),
          deep * .62, (x, y, z), FRONT, holes=[circle(r + .010, 32)], edge=.003)
    lathe("bronze", [(r + .001, -deep / 2), (r + .017, -deep / 2), (r + .017, -deep * .36), (r + .010, -deep * .36), (r + .010, deep * .36), (r + .017, deep * .36), (r + .017, deep / 2), (r + .001, deep / 2), (r + .001, -deep / 2)], (x, y, z), SPIN, sides=32)
    for s in (-1, 1):
        bolt((x + s * (wide - .002), y, z - drop + .012), None, .020)
    if cup:
        oil_cup((x, y, z + r + .020), .8)


def panel(surface, corners, thick, edge=.003):
    """A board with these four corners (turning left as one looks at its face), `thick` to the back."""
    c = [V(p) for p in corners]
    n = ((c[2] - c[0]).cross(c[3] - c[1])).normalized()
    points = [p - n * thick for p in c] + c
    return finish(raw(points, [(3, 2, 1, 0), (4, 5, 6, 7)] + [(i, (i + 1) % 4, 4 + (i + 1) % 4, 4 + i) for i in range(4)]), surface, None, edge, rounds=1, sharp=20)


def arc(radius, low=0.0, high=None, steps=16, side=1):
    """Points (x, z) on the curve of the large arch, `radius` from its middle, from the angle low up to high."""
    r = CLEAR * SHARP
    c = r - CLEAR / 2
    top = math.acos(c / radius)
    return [(side * (radius * math.cos(a) - c), SPRING + radius * math.sin(a)) for a in (low + ((top if high is None else high) - low) * i / steps for i in range(steps + 1))]


ROUND_R = CLEAR * SHARP


# ------------------------------------------------------------------------------------------------ shaft mouth

def mouth():
    """Two wells lined with dressed stone, a pier between them that carries the clockwork, a coping round both."""
    x1, y0, y1, t = 1.545, YB - .66, YB + .66, .17
    top = COPING - .09
    seen = ((PIT, top - .46 - PIT, 0), (top - .46, .46, .008))      # deeper down the stones are plain
    for y, turn in ((y0 - t / 2, 0), (y1 + t / 2, pi)):
        for z, high, edge_ in seen:
            flat_wall("stone_cut", 2 * (x1 + t), high, t, .23, .46, (0, y, z), turned(0, 0, turn), edge=edge_)
    for s in (-1, 1):
        for z, high, edge_ in seen:
            flat_wall("stone_cut", y1 - y0, high, t, .23, .42, (s * (x1 + t / 2), (y0 + y1) / 2, z), turned(0, 0, s * pi / 2), edge=edge_)
            flat_wall("stone_cut", y1 - y0, high, .14, .23, .42, (s * .47, (y0 + y1) / 2, z), turned(0, 0, -s * pi / 2), edge=edge_)
    box("oak_dark", (2 * x1, y1 - y0, .04), (0, (y0 + y1) / 2, PIT - .02), edge=0)
    # coping: long stones with a sloped outer edge
    z, h, over = COPING - .09, .09, .035
    for y, s in ((y0, -1), (y1, 1)):
        n = 6
        for i in range(n):
            a, b = (2 * (x1 + t + over)) * (i / n - .5) + .003, (2 * (x1 + t + over)) * ((i + 1) / n - .5) - .003
            line = [(-.012, 0), (t + over, 0), (t + over, h * .55), (t + over - .03, h), (-.012, h)]
            plate("stone_cut", [(s * p, q) for p, q in line][::s], b - a, ((a + b) / 2, y, z), YZ, edge=.007)
    for s in (-1, 1):
        for i in range(3):
            a, b = y0 + .014 + (y1 - y0 - .028) * i / 3 + .003, y0 + .014 + (y1 - y0 - .028) * (i + 1) / 3 - .003
            line = [(-.012, 0), (t + over, 0), (t + over, h * .55), (t + over - .03, h), (-.012, h)]
            plate("stone_cut", [(s * p, q) for p, q in line][::s], b - a, (s * x1, (a + b) / 2, z), FRONT, edge=.007)
            box("stone_cut", (.545, b - a, h), (s * .2755, (a + b) / 2, z + h / 2), edge=.007)
        for i in range(5):                                        # cramps on the joints of the coping
            cramp((2 * (x1 + t + over)) * ((i + 1) / 6 - .5), (y0 - .10) if s < 0 else (y1 + .10), COPING, big=.7)


# ------------------------------------------------------------------------------------------------ the oak

def big_frame(y, s):
    """One pointed frame: two posts, two curved timbers that meet under the ridge, the inner arch with its crown block."""
    for t in (-1, 1):
        stack("stone_cut", [(0, 0), (0, .20), (.018, .235), (.018, .275), (.036, FOOT_Z)], .36, .33, (t * PX, y, 0), edge=.007)
        stopped("oak", POST, THICK, FOOT_Z, SPRING + .002, .020, .10, (t * PX, y, 0))
        shoe(t * PX, y, POST, THICK, FOOT_Z, .13)
        # the curved timber stands on the post, a fork of iron holds the joint
        shape = arc(ROUND_R, side=t)
        out = arc(ROUND_R + POST, side=t)
        cut_ = [p for p in out if t * p[0] > .002] + [(t * .002, out[-1][1])]
        shape = [p for p in shape if t * p[0] > .002] + [(t * .002, shape[-1][1])]
        line = shape + cut_[::-1]
        plate("oak", line if t < 0 else line[::-1], THICK, (0, y, 0), FRONT, edge=.006, grain=1)
        for z in (SPRING - .22, SPRING + .20):
            x = t * PX if z < SPRING else t * (sum(p[0] for p in (arc(ROUND_R, .065, .066, 1)[0], arc(ROUND_R + POST, .062, .063, 1)[0])) / 2)
            band(POST, THICK, .036, (x, y, z), .007)
        for q in (-1, 1):
            box("iron_forged", (.034, .007, .46), (t * PX - t * .004, y + q * (THICK / 2 + .0035), SPRING), edge=.0015)
    # crown: a boss over the joint, below it a drop
    tip_z = arc(ROUND_R)[-1][1]
    plate("oak_dark", [(0, tip_z - .20), (.045, tip_z - .15), (.075, tip_z - .02), (.13, tip_z - .02), (.13, tip_z + .06), (.06, tip_z + .16), (-.06, tip_z + .16), (-.13, tip_z + .06), (-.13, tip_z - .02), (-.075, tip_z - .02), (-.045, tip_z - .15)], THICK + .05, (0, y, 0), FRONT, edge=.006)
    for x in (-.085, .085):
        peg((x, y + s * (THICK / 2 + .025), tip_z + .03), (0, s, 0), .014)
    # inner arch
    inner = pointed(CLEAR, IN_SPRING, 18, IN_SHARP)
    outer = outward(pointed(CLEAR, IN_SPRING, 18, IN_SHARP), IN_BAND)
    half = len(inner) // 2
    for t in (-1, 1):
        a = [(-.0015 if i == half else p[0], p[1]) for i, p in enumerate(inner[:half + 1])]
        b = [p for p in outer[:half + 1] if p[0] < -.002]
        crest = b[-1][1] + (b[-1][1] - b[-2][1]) * (-.0015 - b[-1][0]) / (b[-1][0] - b[-2][0])
        foot = [(-CLEAR / 2 - .07, IN_SPRING - .10), (-CLEAR / 2, IN_SPRING - .10)]
        b = [(-CLEAR / 2 - .07, IN_SPRING + .02)] + [p for p in b if p[0] > -CLEAR / 2 - .07]
        shape = flat(foot + a + [(-.0015, crest)] + b[::-1])
        plate("oak", [(-t * x, z) for x, z in shape][::-t], .105, (0, y, 0), FRONT, edge=.005, grain=0)
        # a corbel under its foot, pegged to the post
        plate("oak_dark", [(t * -x, z) for x, z in ((-CLEAR / 2 - .001, IN_SPRING - .36), (-CLEAR / 2 + .03, IN_SPRING - .33), (-CLEAR / 2 + .05, IN_SPRING - .24), (-CLEAR / 2 + .095, IN_SPRING - .14), (-CLEAR / 2 + .095, IN_SPRING - .102), (-CLEAR / 2 - .001, IN_SPRING - .102))][::-t], .105, (0, y, 0), FRONT, edge=.005)
        for z in (IN_SPRING - .29, IN_SPRING - .19):
            peg((t * (CLEAR / 2 - .03), y + s * .0525, z), (0, s, 0), .011)
        for q in (-1, 1):                                         # a stirrup ties arch and post
            box("iron_forged", (.30, .008, .038), (t * (CLEAR / 2 + .02), y + q * (THICK / 2 + .004), IN_SPRING + .16), edge=.0015)
            for x in (.11, .0, -.10):
                nail((t * (CLEAR / 2 + .02 + x), y + q * (THICK / 2 + .008), IN_SPRING + .16), (0, q, 0), .016)
    # crown block with the bearing of the great axle
    low, top = tip(CLEAR, IN_SPRING, IN_SHARP) - .16, AXLE - .078
    block = [(0, low - .05), (.05, low), (.17, low + .02), (.21, low + .07), (.21, top - .055), (.18, top - .03), (.18, top)]
    plate("oak_dark", block + [(-x, z) for x, z in block[:0:-1]], .175, (0, y, 0), FRONT, edge=.006)
    bearing(0, y, AXLE, .040, .20, .135)
    for t in (-1, 1):
        for z in (low + .065, top - .085):
            peg((t * .165, y + s * .0875, z), (0, s, 0), .012)


def leg(x, y, sx, sy):
    """A flying leg: from the corner stone up in a curve against the post."""
    a, b = V((sx * FEET[0], FEET[1][0 if sy < 0 else 1], .30)), V((x + sx * .085, y + sy * .05, 4.42))
    way = b - a
    points = []
    for i in range(17):
        t = i / 16
        out = V((sx * .62, sy * .62, 0)).normalized()
        points.append(a + way * t + (out * .30 + V((0, 0, .20))) * 4 * t * (1 - t) * .62)
    # the frame of a sweep starts level, so the timber keeps its sides upright
    sweep("oak", points, [(-.055, -.0675), (.055, -.0675), (.055, .0675), (-.055, .0675)], edge=.008, rounds=1)
    turn = math.atan2(points[1].y - points[0].y, points[1].x - points[0].x)
    stack("stone_cut", [(0, 0), (0, .17), (.02, .205), (.02, .235), (.05, .30)], .37, .37, (a.x, a.y, 0), turned(0, 0, turn), edge=.007)
    for i, w in ((1, .040), (15, .036)):
        d = (points[i + 1] - points[i - 1]).normalized()
        side = d.cross(V((0, 0, 1))).normalized()
        m = Matrix((side, side.cross(d) * -1, d)).transposed().to_4x4()
        with placed(points[i], m):
            plate("iron_forged", rect(.124, .149), w, holes=[rect(.109, .134)], edge=.002)
            for q in (-1, 1):
                nail((q * .062, 0, 0), (q, 0, 0), .016)
    # its head is let into a shoulder on the post
    c = points[-1]
    box("oak_dark", (.05, .15, .16), (x + sx * (POST / 2 + .02), y, c.z + .02), edge=.006)
    for z in (-.04, .06):
        peg((x + sx * (POST / 2 + .045), y, c.z + .02 + z), (sx, 0, 0), .013)


def ties():
    """What joins the two frames, from south to north."""
    y0, y1 = PLANES[0] + THICK / 2, PLANES[1] - THICK / 2
    for t in (-1, 1):
        for z, high in ((2.35, .13), (4.62, .14)):
            timber("oak", (t * PX, y0 - .001, z), (t * PX, y1 + .001, z), .085, high, .011, .07)
            for y, s in ((y0, 1), (y1, -1)):
                bracket("oak", .24, .30, .052, .055, (t * PX, y, z - high / 2), SIDE if s > 0 else turned(0, 0, -pi / 2) @ X90, edge=.004)
                peg((t * (PX + POST / 2), y - s * .035, z), (t, 0, 0), .014)
                peg((t * (PX + .028), y + s * .026, z - high / 2 - .20), (t, 0, 0), .009)
    top = arc(ROUND_R)[-1][1] + .160 + .055
    timber("oak", (0, PLANES[0] - .58, top), (0, PLANES[1] + .52, top), .10, .11, .010, .05)       # ridge
    # girts from the posts to the clockwork: the rails are bolted to them
    for y in PLANES:
        for t in (-1, 1):
            timber("oak", (t * (MID_X - .055), y, 2.72), (t * (CLEAR / 2 + .001), y, 2.72), .085, .115, .009, .05)
            q = 1 if y < YB else -1
            bolt((t * MID_X, y - q * .0425, 2.72), towards((0, -q, 0)), .024)


def clock_frame():
    """Four slim posts on the pier between the wells. They carry lay shaft, great gear, hopper and chute."""
    for y, s, top in ((MID_Y[0], -1, 3.40), (MID_Y[1], 1, 2.96)):
        for t in (-1, 1):
            stack("stone_cut", [(0, COPING - .001), (0, COPING + .05), (.012, COPING + .075), (.012, COPING + .095)], .165, .165, (t * MID_X, y, 0), edge=.005)
            stopped("oak", .11, .11, COPING + .094, top, .014, .07, (t * MID_X, y, 0))
            band(.11, .11, .030, (t * MID_X, y, COPING + .13), .006)
        for z, r in ((SHAFT, .032), (CRANK_Z, .030)):            # beams under the two axles
            low = z - r - .038 - .0525
            timber("oak", (-MID_X + .054, y, low), (MID_X - .054, y, low), .100, .105, .009, .05)
            for t in (-1, 1):
                peg((t * (MID_X - .01), y + s * .055, low), (0, s, 0), .011)
            bearing(0, y, z, r, .115, .092)
        # a pointed arch below, both braces of oak
        foot = SHAFT - .175 - .42
        line = pointed(2 * (MID_X - .055), foot, 10, .72)
        lifted = SHAFT - .175 - tip(2 * (MID_X - .055), foot, .72) - .012
        for t in (-1, 1):
            a = [(-t * abs(x) if i < 11 else 0, z + lifted) for i, (x, z) in enumerate(line[:11])]
            w = MID_X - .0555
            shape = [(-t * w, foot + lifted - .06)] + [(-t * (abs(x) * .86), z - .05) for x, z in a[1:]] + [(0, SHAFT - .1755), (-t * .10, SHAFT - .1755)] + [(-t * min(w, abs(x) * 1.02 + .012), z + .02) for x, z in a[-3:0:-1]] + [(-t * w, foot + lifted + .06)]
            plate("oak", flat(shape)[::t], .05, (0, y, 0), FRONT, edge=.004, grain=0)
    for t in (-1, 1):
        for z in (1.02, 2.10):
            timber("oak", (t * MID_X, MID_Y[0] + .054, z), (t * MID_X, MID_Y[1] - .054, z), .060, .085, .008, .05)
            for y, s in ((MID_Y[0], 1), (MID_Y[1], -1)):
                peg((t * (MID_X + .055), y + s * .01, z), (t, 0, 0), .010)


# ------------------------------------------------------------------------------------------------ rails and tipping tracks

def rails():
    for s in (-1, 1):
        lane = YB + s * APART
        for q in (-1, 1):
            y = lane + q * RAIL_Y
            timber("iron_forged", (s * LANE, y, PIT + .02), (s * LANE, y, RAIL_TOP), .052, .026, 0, edge=.003)
            plane = PLANES[0] if q < 0 else PLANES[1]
            for z, face in ((2.72, .0425), (5.46, .0525), (COPING - .045, None)):
                near = plane - q * face if face else YB + q * .648
                gap = abs(near - (y + q * .013))
                box("iron_forged", (.044, gap, .070), (s * LANE, (near + y + q * .013) / 2, z), edge=.002)    # held from behind, its front is free
                nail((s * LANE, y - q * .013, z), (0, -q, 0), .010)


def tracks():
    """The curved channel in which the roller of a bucket runs near the top. It lays the bucket over."""
    line = track()
    lane_r = .0275
    n = len(line)
    ways = []
    for i in range(n):
        d = (V(line[min(n - 1, i + 1)]) - V(line[max(0, i - 1)])).normalized()
        ways.append(V((-d.y, d.x)))
    # its end goes on a little in the same direction, its beginning opens like a funnel
    end = V(line[-1]) + (V(line[-1]) - V(line[-2])).normalized() * .05
    line, ways = line + [tuple(end)], ways + [ways[-1]]
    wide = lambda i: lane_r + .006 + (.008 if i == 0 else 0)
    for s in (-1, 1):
        lane = YB + s * APART
        for q in (-1, 1):
            y = lane + q * TRACK_Y
            back = [(s * (p[0] + w.x * (wide(i) + .006)), p[1] + w.y * (wide(i) + .006)) for i, (p, w) in enumerate(zip(line, ways))]
            front = [(s * (p[0] - w.x * (wide(i) + .006)), p[1] - w.y * (wide(i) + .006)) for i, (p, w) in enumerate(zip(line, ways))]
            ring = back + front[::-1]
            plate("iron_forged", ring if area(ring) > 0 else ring[::-1], .006, (0, y + q * .0175, 0), FRONT, edge=.0015)
            for edge_ in (back, front):
                sweep("iron_forged", [(x, y, z) for x, z in edge_], rect(.011, .029), edge=.0015, rounds=1)
            plane = PLANES[0] + .076 if q < 0 else PLANES[1] - .076
            # forged arms from the post
            for i, z in ((4, 3.14), (12, 3.52)):
                p = V(back[i] if abs(back[i][0]) > abs(front[i][0]) else front[i])
                start = V((s * (CLEAR / 2 + .06), plane + q * -.006, z - .02))
                knee = V((s * 1.48, plane + q * -.006, z - .02))
                stop = V((p.x, y + q * .0265, p.y))
                sweep("iron_forged", bent([start, knee, V((s * (abs(p.x) + .09), y + q * .0265, p.y)), stop], .05, 5), [(-.005, -.019), (.005, -.019), (.005, .019), (-.005, .019)], edge=.0015, rounds=1)
                for x in (.045, -.03):
                    bolt((s * (CLEAR / 2 + .015 + x), plane - q * .011, z - .02), towards((0, -q, 0)), .014)
                rivet((p.x + s * .02, y + q * .031, p.y), towards((0, q, 0)), .009)
            # and a hanger from the inner arch
            x, z = back[-5]
            foot = V((x, y + q * .0265, z - .02))
            r = CLEAR * IN_SHARP
            up = IN_SPRING + math.sqrt(r * r - (abs(x) + r - CLEAR / 2) ** 2)
            hang = PLANES[0] + .059 if q < 0 else PLANES[1] - .059
            sweep("iron_forged", bent([foot, V((x, y + q * .0265, z + .35)), V((x, hang, up - .30)), V((x, hang, up + .10))], .08, 5), [(-.013, -.006), (.013, -.006), (.013, .006), (-.013, .006)], edge=.0015, rounds=1)
            bolt((x, hang - q * .006, up + .06), towards((0, -q, 0)), .014)


# ------------------------------------------------------------------------------------------------ hood, ladder

def hood():
    """Straw in five courses on battens, bent like the arch below it, a ridge of straw bound with hazel, an iron spike."""
    y0, y1 = PLANES[0] - .60, PLANES[1] + .54
    d = random.Random(12)
    r0 = ROUND_R + POST
    low, high = .60, math.acos((ROUND_R - CLEAR / 2) / (r0 + .06)) - .02
    c = ROUND_R - CLEAR / 2
    spot = lambda r, a, t: (t * (r * math.cos(a) - c), SPRING + r * math.sin(a))
    rows = 7
    for t in (-1, 1):
        for i in range(rows + 1):
            a = low + .03 + (high - low - .06) * i / rows
            x, z = spot(r0 + .019, a, t)
            timber("oak", (x, y0 + .05, z), (x, y1 - .05, z), .040, .036, 0, turn=None)
        for y in (y0 + .09, y1 - .09, (PLANES[0] + PLANES[1]) / 2):       # rafters between the frames and at both verges
            p = [(spot(r0 - .035, a, t)) for a in (low - .02 + (high - low) * j / 10 for j in range(11))]
            sweep("oak", [(x, y, z) for x, z in p], [(-.03, -.035), (.03, -.035), (.03, .035), (-.03, .035)], edge=.004, rounds=1)
        for i in range(rows):                                     # bundles of reed, each a little longer or fuller than the next
            a0 = low - .055 + (high - low) * i / rows
            a1 = min(high + .02, a0 + (high - low) / rows * 2.0)
            count = 34
            for j in range(count):
                y = y0 + (y1 - y0) * (j + .5 + (.25 if i % 2 else -.25) * (0 < j < count - 1)) / count
                w, h = (y1 - y0) / count * d.uniform(.62, .74), d.uniform(.036, .050)
                b0, lift, twist_ = a0 + d.uniform(-.017, .017), d.uniform(-.006, .008), d.random() * 6
                path = []
                for k in range(6):
                    u = k / 5
                    x, z = spot(r0 + .140 + lift - .075 * u + .018 * math.sin(pi * u), b0 + (a1 - b0) * u, t)
                    path.append((x, y + .006 * math.sin(2 * u + twist_), z))
                section = [(w * math.sin(q), h * math.cos(q) * (1 + .16 * math.sin(4 * q + twist_))) for q in (2 * pi * m / 10 for m in range(10))]
                drawn("rope", path, section, lambda u: .80 + .35 * u if u < .4 else .94)
        for a in (low + .10, low + .37):                          # hazel rods that hold the straw down
            x, z = spot(r0 + .185, a, t)
            rod("oak_dark", (x, y0 + .02, z), (x, y1 - .02, z), .010, 8, edge=0)
    # ridge: bundles laid over the top, two rods and their crossed ties
    top = arc(r0 + .13)[-1][1]
    for j in range(30):
        y = y0 - .01 + (y1 - y0 + .02) * (j + .5) / 30
        reach = .34 + d.uniform(-.02, .02)
        path = [(reach * q, y + d.uniform(-.004, .004), top + .035 - .62 * reach * abs(q) ** 1.35 * 1.75) for q in (-1, -.66, -.33, 0, .33, .66, 1)]
        sweep("rope", path, [(.054 * math.cos(q), .040 * math.sin(q)) for q in (2 * pi * m / 10 for m in range(10))], edge=0)
    for s in (-1, 1):
        for x, z in ((.20, top - .035),):
            rod("oak_dark", (s * x, y0, z), (s * x, y1, z), .010, 8, edge=0)
        n = 8
        for j in range(n):
            a, b = y0 + (y1 - y0) * j / n, y0 + (y1 - y0) * (j + 1) / n
            rod("oak_dark", (s * .20, a if j % 2 else b, top - .030), (s * .03, b if j % 2 else a, top + .072), .007, 6, edge=0)
    for y, s in ((y0 + .16, -1), (y1 - .16, 1)):                   # iron spikes with a small gear, the guild's sign
        lathe("iron_forged", [(0, top - .02), (.030, top + .04), (.034, top + .07), (.016, top + .10), (.013, top + .16), (.024, top + .185), (.024, top + .20), (.012, top + .225), (.009, top + .40), (.002, top + .60), (0, top + .605)], (0, y, 0), sides=16)
        with placed((0, y, top + .36), FRONT):
            plate("bronze", [(q * math.cos(b), q * math.sin(b)) for i in range(12) for f, q in ((-.3, .062), (-.17, .078), (.17, .078), (.3, .062)) for b in (2 * pi * (i + f) / 12,)], .008, holes=[circle(.040, 20)], edge=.001)
            for k in range(3):
                box("bronze", (.084, .010, .007), turn=turned(0, 0, pi / 3 * k), edge=.001)


def ladder():
    """From the ground to the tie beside the great axle: the bearings want tallow."""
    foot, head = V((2.62, YB, .02)), V((PX + .155, YB, 4.95))
    way = (head - foot).normalized()
    for q in (-1, 1):
        o = V((0, q * .19, 0))
        timber("oak", foot + o, head + o, .036, .062, .006, .08)
        box("stone_cut", (.17, .15, .05), (foot.x, YB + q * .19, .025), edge=.006)
    n = 17
    for i in range(n):
        p = foot + way * (.26 + (head - foot).length * (i + .1) / n * .95)
        rod("oak_dark", p + V((0, -.205, 0)), p + V((0, .205, 0)), .0145, 10, edge=0)
    p = foot.lerp(head, .945)
    for q in (-1, 1):                                             # hooks over the tie
        sweep("iron_forged", bent([(p.x, YB + q * .19, p.z - .02), (PX + .05, YB + q * .19, 4.708), (PX - .055, YB + q * .19, 4.708), (PX - .055, YB + q * .19, 4.62)], .025, 4), [(-.012, -.004), (.012, -.004), (.012, .004), (-.012, .004)], edge=.001, rounds=1)


def make():
    mouth()
    for y, s in zip(PLANES, (-1, 1)):
        big_frame(y, s)
        for t in (-1, 1):
            leg(t * PX, y, t, s)
    ties()
    clock_frame()
    rails()
    tracks()
    hood()
    ladder()
