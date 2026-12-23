"""The bucket wheel: two pierced iron rings with 24 copper buckets between them, and no spokes. Bronze teeth on the inside of
each ring take the force of the shaft's pinions; beside them runs a smooth rail on which the wheel hangs over its rollers.

A bucket swings on its pin and stays upright of its own weight. The lever on its west end trails behind the pin: the curved
rail at the top presses it down and tips the bucket over the launder.
"""
import kit
from hearth import drive
from hearth.frame import loft
from power.common import *
from water_intake import sizes as s

box, plate, lathe, tube, nail, bolt, rivet = drive.box, drive.plate, drive.lathe, drive.tube, drive.nail, drive.bolt, drive.rivet
UP, DOWN = Matrix(), turned(pi)
INNER, OUTER = 2.735, 3.325             # the pierced ring, between the toothed one and the tyre
EACH = 2 * pi / s.CUPS


def ray(r, a):
    return r * math.cos(a), r * math.sin(a)


def arc(r, a, b, n):
    return [ray(r, a + (b - a) * i / n) for i in range(n + 1)]


def lancet(a, low, high, wide):
    """A pointed hole whose tip looks outwards."""
    line = [(-wide / 2, low), (-wide / 2 + .012, low - .012), (wide / 2 - .012, low - .012), (wide / 2, low)] + pointed(wide, high - tip(wide, 0, .82), 6, .82)[::-1]
    return [(v * math.cos(a) - u * math.sin(a), v * math.sin(a) + u * math.cos(a)) for u, v in flat(line)]


def ring(t):
    """One side of the wheel, t: east or west. Drawn round z, z looks out; in this frame angle 0 is the wheel's lowest point."""
    x, thick = t * s.RIM, .040
    out = UP if t > 0 else DOWN
    for k in range(12):                 # twelve cast pieces, two buckets each
        a, b = EACH * 2 * k - EACH / 2 + .0006, EACH * 2 * (k + 1) - EACH / 2 - .0006
        holes = []
        for q in range(2):
            m = EACH * (2 * k + q)
            for u in (-1, 1):
                holes.append(lancet(m + u * EACH * .25, 2.80, 3.118, .285))
                holes.append(circle(.042, 10, ray(3.175, m + u * EACH * .40)))
        plate("iron_cast", arc(OUTER, a, b, 12) + arc(INNER, b, a, 10), thick, (0, 0, x), holes=holes, edge=.004)
        # where two pieces meet: a forged fish plate, riveted through
        with placed((0, 0, x + t * (thick / 2 + .005)), turned(0, 0, a)):
            line = [(2.775, -.030), (3.05, -.018), (3.15, -.040), (3.285, -.040), (3.285, .040), (3.15, .040), (3.05, .018), (2.775, .030)]
            plate("iron_forged", line, .010, edge=.002)
            for r in (2.80, 3.17, 3.255):
                for y in ((0,) if r < 3 else (-.022, .022)):
                    rivet((r, y, t * .005), out, .011)
    # tyre and inner ring: narrow bands that stand out on both sides
    for r0, r1, w in ((3.300, 3.340, .076), (2.722, 2.772, .070)):
        lathe("iron_forged", [(r0, x - w / 2), (r1 - .004, x - w / 2), (r1, x - w / 2 + .004), (r1, x + w / 2 - .004), (r1 - .004, x + w / 2), (r0, x + w / 2), (r0, x - w / 2)], sides=144, edge=0)
    # toothed ring in twelve bronze segments
    m, n = s.MODULE, s.RING // 12
    r = s.PITCH
    flank = ((-.62, r + 1.25 * m), (-.50, r + .3 * m), (-.36, r - .45 * m), (-.22, r - m), (.22, r - m), (.36, r - .45 * m), (.50, r + .3 * m), (.62, r + 1.25 * m))
    step = 2 * pi / s.RING
    for k in range(12):
        teeth = [ray(q, step * (n * k + i + .5 + f / 2)) for i in range(n) for f, q in flank]
        a, b = step * n * k + .0004, step * n * (k + 1) - .0004
        plate("bronze", [ray(r + 1.25 * m, a)] + teeth + [ray(r + 1.25 * m, b)] + arc(2.725, b, a, 10), .052, (0, 0, t * s.TEETH), edge=0)
        for i in range(5):
            c = a + (b - a) * (i + .5) / 5
            bolt((*ray(2.655, c), t * (s.TEETH + .026)), out, .022)
    # lugs carry the toothed ring on the pierced one; the rail is an angle of forged iron before it
    lathe("iron_forged", [(2.640, t * .418), (2.740, t * .418), (2.740, t * .437), (2.640, t * .437), (2.640, t * .418)], sides=96, edge=0)
    a, b = s.RAIL - .030, s.RAIL + .030
    line = [(s.TRACK, a), (s.TRACK, b), (s.TRACK + .016, b), (s.TRACK + .016, a + .012), (s.TRACK + .048, a + .010), (s.TRACK + .048, a), (s.TRACK, a)]
    lathe("steel", line if t > 0 else [(p, -q) for p, q in line[::-1]], sides=120, edge=0)


def wheel():
    with moving("wheel", (0, 0, s.MIDDLE), spin="x", ratio=-1 / 12):
        with placed((0, 0, 0), Y90):
            for t in (-1, 1):
                ring(t)
            for i in range(s.CUPS):
                a = EACH * (i + .5)             # spreaders keep the two sides apart, between the buckets
                p = ray(2.750, a)          # inside only: an outer one would hit the hanging buckets at the wheel's sides
                for r_, w in ((p, .0125),):
                    rod("iron_forged", (*r_, -.432), (*r_, .432), w, 10, 0)
                    for t in (-1, 1):
                        kit._repeat(("boss",), lambda: lathe("iron_forged", [(.012, 0), (.026, 0), (.024, .010), (.019, .014), (.019, .020), (0, .023)], sides=10), at((*r_, t * .4205), UP if t > 0 else DOWN))
                c = ray(s.PINS, EACH * i)       # eyes for the pins
                for t in (-1, 1):
                    kit._repeat(("eye",), lambda: tube("bronze", (0, 0, -.036), (0, 0, .036), .040, .0195, 20, 0), at((*c, t * s.RIM)))


def shell(grow=0.0):
    """The section of a bucket (north, up), seen from its pin."""
    w, g = .185 - grow, grow
    return [(-w - .012 + g, -.060), (-w, -.110), (-w + .004, -.290), (-w + .030, -.365), (-w + .085, -.420 + g), (0, -.440 + g),
            (w - .085, -.420 + g), (w - .030, -.365), (w - .004, -.290), (w, -.110), (w + .012 - g, -.060)]


def bucket():
    """Beaten copper, its ends let in, a bronze wire rolled into the lip, two forged straps up to the pin."""
    half, t = .262, .004
    line, inside = shell(), shell(t * 1.6)
    loft("copper", [[(x, y, z) for y, z in line + inside[::-1]] for x in (-half, half)], edge=0, grain=0)
    for q in (-1, 1):
        plate("copper", [(y * .985, z + .003) for y, z in line], .006, (q * (half - .012), 0, 0), SIDE, edge=0)
    lip = [(-half, line[0][0], -.060), (half, line[0][0], -.060), (half, line[-1][0], -.060), (-half, line[-1][0], -.060)]
    sweep("bronze", drive.bent(lip + [lip[0]], .02, 3)[:-1], .0085, closed=True, round_=0)
    for q in (-1, 1):
        x = q * (half - .055)
        band_ = [(y * 1.0, z) for y, z in line]
        out = [(y * 1.022 + math.copysign(.001, y), z - .005 * (z < -.40)) for y, z in line]
        loft("iron_forged", [[(e, y, z) for y, z in out + band_[::-1]] for e in (x - .016, x + .016)], edge=0, grain=0)
        # the hanger: a pointed fork from both lips up to the eye on the pin
        e = q * (half + .014)
        for w in (-1, 1):
            sweep("iron_forged", [(e, w * .192, -.125), (e, w * .186, -.060), (e, w * .120, -.020), (e, w * .034, .012)], rect(.022, .007), edge=0)
            rivet((e + q * .0035, w * .191, -.095), towards((q, 0, 0)), .008)
        tube("bronze", (e - .012, 0, 0), (e + .012, 0, 0), .036, .017, 20, 0)
    rod("steel", (-.480, 0, 0), (.452, 0, 0), .0175, 14, 0)
    for x in (.440,):
        tube("iron_forged", (x, 0, 0), (x + .014, 0, 0), .030, .017, 16, 0)
    # the trailing lever with its roller, keyed on the west end of the pin
    way = (-s.LEVER * math.cos(s.TRAIL), s.LEVER * math.sin(s.TRAIL))
    plate("iron_forged", drive.hull([(0, 0, .032), (*way, .017)], 5), .014, (-.462, 0, 0), SIDE, edge=.0015)
    rod("steel", (-.468, *way), (-.518, *way), .009, 10, 0)
    tube("bronze", (-.474, *way), (-.510, *way), s.KNOB, .009, 20, 0)
    kit._repeat(("knob end",), lambda: lathe("iron_forged", [(.016, 0), (.016, .005), (.008, .009), (0, .009)], sides=10), at((-.511, *way), towards((-1, 0, 0))))


def buckets():
    for i in range(s.CUPS):
        f = 360 * i / s.CUPS
        turn = turned(s.tilt(f))
        with moving(f"bucket_{i + 1:02}", (0, *s.pin(f)), turn, swings="bucket", phase=i / s.CUPS):
            bucket()
        with moving(f"water_{i + 1:02}", tuple(V((0, *s.pin(f))) + turn @ V((0, 0, -.432))), turn, swings="water", phase=i / s.CUPS):
            line = shell(.0085)
            loft("liquid", [[(x, y, z + .432) for y, z in line[1:-1]] for x in (-.246, .246)], edge=0, grain=0)


def rollers():
    """Four shafts across the inside of the wheel. On the upper two it hangs, the lower two keep it from swinging."""
    r = s.TRACK - s.ROLLER
    for name, a in (("roller_south", -s.HANG), ("roller_north", s.HANG), ("guide_south", -s.GUIDE), ("guide_north", s.GUIDE)):
        with moving(name, (0, r * math.sin(a), s.MIDDLE + r * math.cos(a)), spin="x", ratio=-5 / 6):
            lathe("steel", [(0, -.900), (.036, -.897), (.040, -.893), (.040, .893), (.036, .897), (0, .900)], turn=Y90, sides=20)
            for t in (-1, 1):
                q = s.ROLLER
                x = s.RAIL - .034
                line = [(.044, x), (q - .040, x), (q, x + .004), (q, x + .071), (q + .034, x + .076), (q + .038, x + .080), (q + .038, x + .092), (q + .032, x + .096), (q - .040, x + .096), (q - .040, x + .066), (.075, x + .058), (.075, x + .100), (.044, x + .100), (.044, x)]
                with placed((0, 0, 0), Y90):
                    body = lathe("iron_cast", line if t > 0 else [(p, -h) for p, h in line[::-1]], sides=48)
                    for k in range(6):          # pierced between hub and rim
                        c = pi / 3 * k
                        m = t * (x + .062)
                        plate("iron_forged", drive.hull([(*ray(.080, c), .020), (*ray(q - .036, c), .014)], 4), .012, (0, 0, m + t * .008), edge=.001)
                    drive.wedge((.048, 0, t * (x + .108)), (0, 1, 0), (1, 0, 0), .100, .018, .010)
                    tube("iron_forged", (0, 0, t * (x + .100)), (0, 0, t * (x + .116)), .062, .039, 20, 0)


def make():
    wheel()
    buckets()
    rollers()
