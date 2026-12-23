"""The tower: eight oak posts that lean together, rails between them, fields of shingles, and long pointed windows
without glass through which one follows the upright shaft from the foot to the cap."""
from hearth import drive
from parts.shared import *
from power.common import ridge
from windmill.cover import cover
from windmill.force import toothed
from windmill.sizes import *

GROUND = False
POST = .155                                 # how far a post covers each of its two sides
PROUD = .050                                # and how far it stands out over the boards
RAILS = (8.15, 10.80, 14.10)                # middles of the rails
SKIRT = 5.74                                # the skirt roof ends here
# windows: foot, springing line, clear width, sharpness, for the lower and the upper half of the tower
LOWER, UPPER = (6.30, 9.30, .76, 1.25), (11.75, 15.45, .56, 1.35)
SMALL, DOOR = (13.75, 15.45, .56, 1.35), (GALLERY + .02, 12.72, .78, 1.0)
CASE = .085                                 # width of a window's frame


def openings(k):
    """The windows of a side; the door to the gallery looks north."""
    return () if k % 2 else (LOWER, DOOR, SMALL) if k == 2 else (LOWER, UPPER)


def posts():
    for k in range(8):
        a0, a1 = pi / 4 * k, pi / 4 * (k + 1)
        n0, n1 = V((math.cos(a0), math.sin(a0), 0)), V((math.cos(a1), math.sin(a1), 0))
        t0, t1 = V((n0.y, -n0.x, 0)), V((-n1.y, n1.x, 0))            # from the corner along both sides
        c = .012
        tip_ = (n0 + n1).normalized()
        line = [t0 * POST, t0 * POST - n0 * .17, -tip_ * .30, t1 * POST - n1 * .17, t1 * POST, t1 * c, t0 * c]
        for z0, z1 in ((LOW, 10.80), (10.804, HIGH)):
            coarse(section("oak", corner(k, z0, PROUD), corner(k, z1, PROUD), line, line, edge=.010, grain=2), 3)
        # forged straps over the joint and at the head and foot
        for z in (10.62, 10.98, 16.62, 8.15, 14.10):
            for n, t in ((n0, t0), (n1, t1)):
                p = corner(k, z, PROUD)
                lean = turned(0, 0, math.atan2(n.y, n.x)) @ turned(0, -SLOPE, 0)
                kit.box("iron_forged", (.008, POST, .050), p + t * POST / 2 + n * .004, lean, edge=0)
                for q in (.045, .118):
                    drive.nail(tuple(p + t * q + n * .008), towards(n), .022)


def rails():
    """Between the posts, over the shingles; the shingles below end under them."""
    for z in RAILS:
        for k in range(8):
            if k % 2 == 0 and any(f < z < tip(w, s, h) + .1 for f, s, w, h in openings(k)):
                continue
            with placed_side(k, z):
                w = inner(z) * HALF - POST + .012
                shape = [(-.02, -.075), (.052, -.075), (.060, -.060), (.052, .040), (.030, .075), (-.02, .075)]
                section("oak", (-w, 0, 0), (w, 0, 0), [V((0, y, o)) for o, y in shape], [V((0, y, o)) for o, y in shape], edge=.006)
                for s in (-1, 1):
                    for q in (.05, .11):
                        peg((s * (w + q - .012 + .012), 0, PROUD), (0, 0, 1), .014, .006)


def placed_side(k, z=LOW, out=0.0):
    m = side(k, z, out)
    return placed(m.to_translation(), m.to_3x3().to_4x4())


def fields():
    """Boards behind and shingles on each side, up to the frames of the windows."""
    top = up(LOW, HIGH - .10)
    for k in range(8):
        with placed_side(k):
            half = lambda y: (inner(LOW) - y * math.sin(SLOPE)) * HALF
            holes, frames = [], []
            for f, s, w, h in openings(k):
                y0, y1 = up(LOW, f), up(LOW, s)
                holes.append(arch_outline(w + .02, y0, y1, h, 8))
                frames.append((y0, y1, w + 2 * CASE - .05, h))
            coarse(plate("oak_dark", [(-half(0) + .02, 0), (half(0) - .02, 0), (half(top) - .02, top), (-half(top) + .02, top)], .030, (0, 0, -.017), holes=holes, edge=0), 9)

            def free(y):
                for y0, y1, w, h in frames:
                    if y0 - .10 < y < y1:
                        return w / 2
                    if y1 <= y < tip(w, y1, h):
                        r = w * h
                        return max(0, math.sqrt(r * r - (y - y1) ** 2) - (r - w / 2))
                return 0
            left, right = (lambda y: -half(y) + POST - .025), (lambda y: half(y) - POST + .025)
            stops = [up(LOW, SKIRT) - .02] + [up(LOW, z) for z in RAILS] + [top - .12]
            if k % 2:
                for i, (a, b) in enumerate(zip(stops, stops[1:])):
                    cover("oak_dark", left, right, a + (.055 if i else 0), b - .03, tail="point", seed=k * 10 + i)
            else:
                cuts = [stops[0], up(LOW, 10.80), stops[-1]]
                for i, (a, b) in enumerate(zip(cuts, cuts[1:])):
                    cover("oak_dark", left, right, a + (.055 if i else 0), b - .03, window=free, seed=k * 10 + i)


def windows():
    for k in range(0, 8, 2):
        for number, (f, s, w, h) in enumerate(openings(k)):
            with placed_side(k, f):
                y = up(f, s)
                # the frame: two jambs, two curved timbers that meet over the tip
                for thick, band, out, name in ((.16, CASE, .0, "oak"),):
                    line = pointed(w, y, 10, h)
                    outside = outward(line, band)
                    m = len(line) // 2
                    for t in (-1, 1):
                        inner_ = [(-w / 2, 0)] + line[:m + 1]
                        outer_ = [(-w / 2 - band, 0)] + [p for p in outside[:m + 1] if p[0] < -.002]
                        top_y = outer_[-1][1] + (outer_[-1][1] - outer_[-2][1]) * (-.001 - outer_[-1][0]) / (outer_[-1][0] - outer_[-2][0])
                        shape = inner_[:-1] + [(-.001, inner_[-1][1]), (-.001, top_y)] + outer_[::-1]
                        shape = flat([(-t * x, q) for x, q in shape])
                        plate(name, shape if t > 0 else shape[::-1], thick, (0, 0, out), edge=.007, rounds=1, grain=1)
                # a hood of forged iron over it, a sill below
                rib = outward(pointed(w, y, 10, h), band + .004)
                sweep("iron_forged", [(x, q, .080) for x, q in rib], rect(.010, .050), edge=0)
                mitred("oak", [(-.05, -.05), (.115, -.05), (.125, -.035), (.125, -.012), (.09, .0), (-.05, .010)], -w / 2 - band - .03, w / 2 + band + .03, False, False, (0, 0, 0), towards_sill(), edge=.004)
                if (f, s, w, h) == DOOR:
                    door(w, y, h)
                else:
                    tracery(w, y, h, up(f, s) > 3.2 or number == 0)


def towards_sill():
    """From a drawing with out to -y and up z to one with out z and up y."""
    return Matrix(((1, 0, 0, 0), (0, 0, 1, 0), (0, -1, 0, 0), (0, 0, 0, 1)))


def tracery(w, y, h, bars):
    """Thin forged bars: a mullion, two small arches and a ring in the head, saddle bars across."""
    z = -.01
    low = y - .02
    small = w / 2
    head = tip(small - .012, low, 1.0)
    kit.box("iron_forged", (.022, low + .02, .034), (0, (low + .02) / 2, z), edge=0)
    for s in (-1, 1):
        line = pointed(small - .004, low, 6, 1.0)
        sweep("iron_forged", [(x + s * small / 2, q, z) for x, q in line], rect(.030, .016), edge=0)
    r = w * .155
    middle = (head + tip(w, y, h) - .02) / 2 + .01
    sweep("iron_forged", [(r * math.cos(a), middle - r * .10 + r * math.sin(a), z) for a in (2 * pi * i / 20 for i in range(20))], rect(.028, .014), closed=True, edge=0)
    n = 4
    for i in range(1, n + 1):
        q = low * i / (n + .4)
        kit.box("iron_forged", (w + .01, .016, .012), (0, q, z + .020), edge=0)
        kit.box("iron_forged", (.034, .034, .012), (0, q, z + .030), edge=.002, rounds=1)


def door(w, y, h):
    """Oak boards behind the frame, two long hinges, a ring."""
    shape = arch_outline(w - .006, .035, y, h, 10)
    n = 4
    for i in range(n):
        a, b = -w / 2 + w * i / n + .0025, -w / 2 + w * (i + 1) / n - .0025
        plate("oak", clipped(shape, [(a, 0), (b, 0), (b, 3), (a, 3)]), .036, (0, 0, -.03), edge=.003, rounds=1, grain=1)
    for q in (.36, y - .10):
        line = [(-w / 2 + .01, -.024), (w * .20, -.012), (w * .26, -.030), (w * .34, 0), (w * .26, .030), (w * .20, .012), (-w / 2 + .01, .024)]
        plate("iron_forged", line, .007, (0, q, -.0085), edge=.001, rounds=1)
        for x in (-.32, -.16, .02):
            drive.nail((x, q, -.005), None, .020)
    sweep("iron_forged", [(w * .33 + .042 * math.cos(a), y * .52 + .042 * math.sin(a), .004) for a in (2 * pi * i / 18 for i in range(18))], .0062, closed=True, round_=0)
    plate("iron_forged", drive.hull([(w * .33, y * .52 - .07, .018), (w * .33, y * .52 + .075, .022)], 4), .007, (0, 0, -.0085), edge=.001, rounds=1)


def skirt():
    """A little roof that throws the rain off the foot: slates on eight sides over the cornice."""
    r0, z0, r1, z1 = 2.915, 5.075, inner(SKIRT) + .012, SKIRT
    slope = math.atan2(z1 - z0, r0 - r1)
    long = math.hypot(z1 - z0, r0 - r1)
    for k in range(8):
        a = pi / 4 * k
        n = V((math.cos(a) * math.sin(slope), math.sin(a) * math.sin(slope), math.cos(slope)))
        with placed((r0 * math.cos(a), r0 * math.sin(a), z0), turned(0, 0, a + pi / 2) @ turned(slope)):
            half = lambda y: (r0 - y * math.cos(slope)) * HALF
            coarse(plate("oak_dark", [(-half(0) + .01, .0), (half(0) - .01, .0), (half(long), long), (-half(long), long)], .022, (0, 0, -.013), edge=0), 6)
            cover("slate", lambda y: -half(y), half, -.035, long, wide=.24, show=.20, thick=.010, seed=k + 100)
        m = pi / 4 * (k + 1)
        n2 = V((math.cos(m) * math.sin(slope), math.sin(m) * math.sin(slope), math.cos(slope)))
        c, f = pi / 8 + a, 1 / math.cos(pi / 8)
        d = lambda r, z: V((r * f * math.cos(c), r * f * math.sin(c), z))
        ridge(d(r0 + .030, z0 - .010), d(r1 + .045, z1 - .02), n, n2, wing=.075, each=.40)
        # lead flashing where it meets the shingles
        with placed_side(k, SKIRT):
            w = inner(SKIRT) * HALF - POST + .02
            plate("iron_cast", [(-w, -.02), (w, -.02), (w, .035), (-w, .035)], .006, (0, 0, .045), edge=0)


def floors():
    """The floor at the gallery with its bearing, seen through the windows; a ring of beams under the cap."""
    z = 11.09
    r = inner(z) - .06
    y = .24
    for s in (-1, 1):
        timber("oak", (-r + .06, s * y, z - .17), (r - .06, s * y, z - .17), .16, .24, .015, .15)
        timber("oak", (s * .27, -y + .08, z - .13), (s * .27, y - .08, z - .13), .13, .15, .0, .05)
    k = 1 / math.cos(pi / 8)
    coarse(plate("oak", circle(r * k, 8, start=pi / 8), .045, (0, 0, z - .0225), holes=[circle(.19, 16)], edge=0, grain=0), 5)
    # the sill: eight timbers on the cornice; the head: eight that carry the curb
    for z0, z1, more in ((LOW - .01, LOW + .16, .02), (HIGH, HIGH + .20, .060)):
        for k_ in range(8):
            a = pi / 4 * k_
            r1 = inner(min(z0, HIGH)) + more
            r0 = r1 - .24
            h1, h0 = r1 * HALF - .001, r0 * HALF - .001
            outline = [(r0, -h0), (r1, -h1), (r1, h1), (r0, h0)]
            plate("oak", outline, z1 - z0, (0, 0, (z0 + z1) / 2), turned(0, 0, a), edge=.008, rounds=1, grain=1)


def curb():
    """The iron ring on the tower's head: a toothed ring outside, into which the tail wheel's worm grips, and a flat rail
    on which the rollers of the cap run."""
    top = CURB
    r = RACK - 1.2 * RACK_MODULE
    plate("iron_forged", toothed(RACK_TEETH, RACK_MODULE), .11, (0, 0, WORM.z), holes=[circle(r - .004, 100)], edge=.002, rounds=1)
    lathe("iron_cast", [(r - .005, WORM.z - .05), (r + .016, WORM.z + .05), (r + .016, top - .035), (RACK + .01, top - .030), (RACK + .01, top), (1.42, top), (1.42, top - .030), (r - .03, top - .030), (r - .005, top - .06), (r - .005, WORM.z - .05)], sides=100)
    for i in range(32):
        a = 2 * pi * (i + .5) / 32
        drive.bolt((1.52 * math.cos(a), 1.52 * math.sin(a), top), None, .026, washer=False)


def make():
    curb()
    posts()
    rails()
    fields()
    windows()
    skirt()
    floors()
