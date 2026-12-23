"""The pipes, all at height 2.5 as outside, each with windows in which the liquid is seen running.

in 1, x -5.5   water: north, then east behind the bell into the well of the tower; a branch with a valve to the copper pan
in 2, x 2.0    the second liquid, from the south into the pan
out 1, x -5.5  the warm water from the end of the worm's gutter, west and then north
out 2, x 2.0   what the flasks pour into the funnel, straight to the north
"""
from parts import pipe_leg
from still.common import *
from still import worm

R, HIGH = .200, 2.50


def window(p, way):
    """A pointed window on both sides of a level pipe, framed with bronze, three staples over it."""
    side = Z.cross(way).normalized()
    long, high = .33, .052
    top = [(-long + 2 * long * k / 14, high * (1 - abs(2 * k / 14 - 1) ** 2.2)) for k in range(15)]
    line = top + [(y, -z) for y, z in top[-2:0:-1]]

    def on(y, z, s, r):
        return p + way * y + side * s * math.sqrt(r * r - z * z) + Z * z
    for s in (-1, 1):
        sweep("bronze", [on(y, z, s, R + .003) for y, z in line], .0085, closed=True, round_=0)
        mesh = raw([on(y, z, s, R + .0035) for y, z in line], [tuple(range(len(line)))[::s]])
        finish(mesh, "liquid", edge=0)
        for y in (-.15, 0, .15):
            sweep("iron_forged", [on(y, z, s, R + .013) for z in (-.070, -.035, 0, .035, .070)], rect(.012, .006))


def run(points, legs=(), windows=(), bend=.36, collars=1.0, surface="copper_old"):
    """A pipe along these points with round bends, iron collars about every metre."""
    line = drive.bent(points, bend, 7) if len(points) > 2 else [V(p) for p in points]
    line = [p for k, p in enumerate(line) if k == 0 or (p - line[k - 1]).length > .004]
    sweep(surface, line, R, round_=6)
    long = [0]
    for a, b in zip(line, line[1:]):
        long.append(long[-1] + (b - a).length)
    n = max(1, round(long[-1] / collars))

    def spot(s):
        k = max(j for j in range(len(line) - 1) if long[j] <= s + 1e-9)
        d = (line[k + 1] - line[k]).normalized()
        return line[k] + d * (s - long[k]), d
    for k in range(n + 1):
        p, d = spot(min(long[-1] - .012, max(.012, long[-1] * k / n)))
        ring_on(p, d, R, .044, .018, "iron_forged", sides=28)
        if abs(d.z) < .1:
            box("iron_forged", (.030, .030, .060), p + Z * (R + .030), Matrix.Rotation(math.atan2(d.y, d.x), 4, "Z"), edge=.003)
            box("bronze", (.014, .070, .018), p + Z * (R + .040), Matrix.Rotation(math.atan2(d.y, d.x), 4, "Z"), edge=.002)
    for x, y, a in legs:
        with placed((x, y, 0), turned(0, 0, a)):
            pipe_leg.make()
    for x, y, a in windows:
        window(V((x, y, HIGH)), polar(1, a + pi / 2))


def valve(p, way):
    """A bronze body with a hand wheel on top."""
    with placed(p, towards(way)):
        lathe("bronze", [(R, -.17), (R + .05, -.17), (R + .05, -.14), (R + .02, -.13), (R + .045, -.05), (R + .05, 0), (R + .045, .05), (R + .02, .13), (R + .05, .14), (R + .05, .17), (R, .17)], sides=28)
    with placed(p):
        lathe("bronze", [(.085, R), (.085, R + .08), (.055, R + .10), (.040, R + .16), (.030, R + .17), (0, R + .17)], sides=20)
        rod("steel", (0, 0, R + .16), (0, 0, R + .33), .012, 10)
        with placed((0, 0, R + .31)):
            sweep("iron_forged", [polar(.15 + .012 * (k % 4 == 0), 2 * pi * k / 24) for k in range(24)], .012, closed=True, round_=0)
            for k in range(3):
                beam("iron_forged", polar(.15, pi / 3 * k), polar(.15, pi / 3 * k + pi), .018, .010, edge=.002)
            lathe("iron_forged", [(0, -.02), (.030, -.02), (.030, .02), (0, .03)], sides=12)


def collar_on_ring(a):
    """Where a pipe goes into the fire ring's wall, above a pier."""
    out = polar(1, a)
    flange(BELL + out * 2.635 + Z * HIGH, out, R, .06, .022, 10, "iron_forged", .022, 28)


def make():
    q = pi / 2
    # water in, past the bell and behind it to the well
    lip = TOWER + polar(.90, rad(214))
    stop = TOWER + polar(1.50, rad(214))
    run([(-5.5, -7.5, HIGH), (-5.5, 1.75, HIGH), (2.35, 1.75, HIGH), (stop.x, stop.y, HIGH)], bend=.45,
        legs=((-5.5, -6.6, 0), (-5.5, -2.45, 0), (-5.2 + .9, 1.75, q), (1.30, 1.75, q)), windows=((-5.5, -7.0, 0), (-5.5, -5.0, 0), (-3.3, 1.75, q)))
    d = (lip - stop).normalized()       # it narrows to a bronze spout that bends over the rim
    s = V((stop.x, stop.y, HIGH))
    with placed(s, towards(d)):
        lathe("bronze", [(R, -.05), (R + .04, -.045), (R + .04, -.01), (R + .012, .0), (R + .004, .03), (R - .05, .10), (.095, .15), (.090, .19)], sides=28)
    line = bowed([s + d * .16, s + d * .34, s + d * .52 - Z * .05, s + d * .62 - Z * .20, s + d * .64 - Z * .36], 5)
    drawn("copper_old", line, circle(.088, 16), lambda t: 1 - .15 * t)
    ring_on(line[-1], Z, .074, .05, .014, sides=20)
    e = line[-1]
    loft("liquid", [[V((e.x, e.y, z)) + polar(r, 2 * pi * k / 10) for k in range(10)] for z, r in ((e.z + .01, .068), (1.95, .050), (1.74, .066))], caps=False)
    y = BELL.y
    lathe("bronze", [(R, -.10), (R + .035, -.09), (R + .045, 0), (R + .035, .09), (R, .10)], (-5.5, y, HIGH), towards(Y), 28)
    run([(-5.5 + .18, y, HIGH), (BELL.x - 2.40, y, HIGH)], collars=.7)
    valve(V((-4.62, y, HIGH)), X)
    collar_on_ring(pi)
    # the second liquid
    run([(2.0, -7.5, HIGH), (2.0, y, HIGH), (BELL.x + 2.40, y, HIGH)], legs=((2.0, -6.6, 0),), windows=((2.0, -7.0, 0), (2.0, -5.5, 0)))
    collar_on_ring(0)
    # warm water out
    e = worm.worm(worm.GUTTER) + worm.frame_at(worm.GUTTER)[0] * .10 + TOWER
    a = math.atan2(e.y - TOWER.y, e.x - TOWER.x)
    far = TOWER + polar(2.75, a)
    line = bowed([e - Z * .16, e - Z * .38 + polar(.06, a), TOWER + polar(1.75, a, e.z - .62), TOWER + polar(2.45, a, e.z - .85), TOWER + polar(2.72, a, e.z - 1.25), TOWER + polar(2.75, a, 3.35), TOWER + polar(2.75, a, 2.62)], 5)
    sweep("copper_old", line, .085, round_=3)
    for k in (4, 14, 26):
        ring_on(line[k], line[k + 1] - line[k], .085, .045, .012, "bronze", sides=20)
    lathe("copper_old", [(.085, 2.86), (.10, 2.82), (.20, 2.72), (.205, 2.60), (.20, 2.5), (0, 2.42)][::-1], (far.x, far.y, 0), sides=28)
    ring_on(V((far.x, far.y, 2.71)), Z, R, .05, .016, "bronze", sides=28)
    run([(far.x, far.y, HIGH), (.9, 5.05, HIGH), (-5.5, 5.05, HIGH), (-5.5, 7.5, HIGH)], bend=.40, legs=((-1.6, 5.05, q), (-5.5, 6.9, 0)), windows=((-2.5, 5.05, q), (-5.5, 6.3, 0)))
    # the finished liquid
    f = TOWER + polar(2.52, rad(135))
    run([(f.x, f.y, 2.68), (f.x, f.y, HIGH - .001), (2.0, 6.55, HIGH), (2.0, 7.5, HIGH)], bend=.16, legs=((2.0, 6.75, 0),), windows=((2.0, 7.12, 0),), collars=.8)


from still.slim import lighten  # noqa: E402
make = lighten(make)
