"""The fire iron: a long rake that draws what is left over out of the fire ring and pushes it on to the belt in the north.

A bevel pair of 24 : 24 takes the force down from the main shaft, a pinion of 24 turns the level wheel of 96, a pin under
that wheel runs in the cross slot of the rake's yoke. So the rake goes to and fro by .8 m in a true sine, once in four
turns of the shaft. Its four blades stand .8 m apart and hang on hinges: going out they stand and push, coming back they
lie over and slide on top. What the first has let go the second takes on, down to the end of the trough.
"""
from still.common import *

ALONG = polar(1, rad(75))
ACROSS = V((-ALONG.y, ALONG.x, 0))
TAKE = V((.20, 0, SHAFT))               # here the force leaves the main shaft
FAR = 3.83                              # the wheel's middle, metres from the bell's
MIDDLE = BELL + ALONG * FAR
DROP = meets(X, X, Z, -Z, MAIN)
CRANK = -DROP / 4
MODULE = 2 * (MIDDLE - V((TAKE.x, 0, 0))).length / 120
PIN = .40
WHEEL_Z, BAR_Z, HINGE, FLOOR = 1.335, 1.262, 1.235, 1.085
BLADES = (1.62, 2.42, 3.22, 4.02)
SOOT = [(tuple(BELL + ALONG * r + V((0, 0, 1.2))), .7, .9) for r in (1.6, 2.0, 2.4)]


def turn_at(u):
    return rad(75) + pi / 2 + math.copysign(2 * pi, CRANK) * u


def stroke(u):
    """Metres the rake stands out, -.4 to .4."""
    return PIN * math.cos(turn_at(u) - rad(75))


def lifted(u):
    """1 while it comes back."""
    speed = stroke(u + .01) - stroke(u - .01)
    return smooth(.002, -.006, speed) if speed < .002 else 0.0


def smooth(a, b, x):
    t = min(1, max(0, (x - a) / (b - a)))
    return t * t * (3 - 2 * t)


FRAME = Matrix((-ACROSS, ALONG, Z)).transposed().to_4x4()        # x to the right, y outwards


def trough():
    with placed(BELL, FRAME):
        n0, n1 = 1.40, 5.50
        w = .215
        line = [(-w - .014, .168), (-w - .014, .0), (-w + .02, -.020), (w - .02, -.020), (w + .014, .0), (w + .014, .168), (w, .168), (w, .010), (w - .02, 0), (-w + .02, 0), (-w, .010), (-w, .168)]
        long = [n0, 2.4, 3.4, 4.4, n1]
        for a, b in zip(long, long[1:]):
            loft("iron_cast", [[(x, y, FLOOR + z - .012 * (y > 5.2)) for x, z in line] for y in (a + .002, b - .002)], edge=.002)
        for y in long[1:-1]:
            for s in (-1, 1):
                box("iron_forged", (.020, .11, .12), (s * (w + .024), y, FLOOR + .075), edge=.003)
                for q in (-.032, .032):
                    bolt((s * (w + .034), y + q, FLOOR + .085), towards((s, 0, 0)), .018, washer=False)
        for s in (-1, 1):               # rolled upper edges
            rod("iron_forged", (s * (w + .007), n0, FLOOR + .168), (s * (w + .007), n1, FLOOR + .168), .011, 8)
        for y in (2.98, 4.62):          # legs: two forged feet that meet in an arch under the floor
            for s in (-1, 1):
                sweep("iron_forged", bowed([(s * .36, y, .10), (s * .345, y, .45), (s * .27, y, .82), (s * .10, y, FLOOR - .05), (0, y, FLOOR - .028)], 4), rect(.034, .020), edge=.003)
                lathe("stone_cut", [(0, 0), (.105, 0), (.105, .075), (.080, .105), (0, .105)], (s * .36, y, 0), turned(0, 0, pi / 8), 8, edge=.004)
        for y in (2.05, 4.55):          # pairs of rollers under the two flanges of the bar; the middle stays free for the blades
            for s in (-1, 1):
                box("iron_forged", (.014, .055, .092), (s * (w + .010), y, FLOOR + .182), edge=.003)
            for s in (-1, 1):
                rod("steel", (s * (w + .02), y, BAR_Z + .005), (s * .026, y, BAR_Z + .005), .011, 12)


def bar():
    """The rake itself, drawn in the middle of its stroke, where it stands at rest."""
    place = at(BELL, FRAME)
    with moving("rake", tuple(BELL + V((0, 0, BAR_Z))), FRAME, pull=PIN):
        box("iron_forged", (.044, 3.18, .034), (0, 3.11, 0), edge=.004)
        box("iron_forged", (.090, 3.14, .006), (0, 3.11, .020), edge=.001)
        y = FAR
        half = PIN + .060
        slot = [(half - .030 + .030 * math.cos(a), .030 * math.sin(a)) for a in (-pi / 2 + pi * k / 8 for k in range(9))]
        slot += [(-x, -z) for x, z in slot]
        out = [(half + .035, -.045), (half + .060, 0), (half + .035, .045), (.10, .068), (-.10, .068), (-half - .035, .045), (-half - .060, 0), (-half - .035, -.045), (-.10, -.068), (.10, -.068)]
        plate("iron_forged", out[::-1], .022, (0, y, .034), holes=[slot], edge=.003)
        lathe("iron_forged", [(0, 0), (.030, .0), (.034, .02), (.016, .06), (0, .065)], (0, 1.52, 0), towards((0, -1, 0)), 12)
    for i, r in enumerate(BLADES):
        with moving(f"rake_blade_{i}", tuple(BELL + ALONG * r + V((0, 0, HINGE))), FRAME, tooth=72):
            shape = [(-.195, -.092), (.195, -.092), (.195, -.045), (.10, -.004), (-.10, -.004), (-.195, -.045)]
            plate("iron_forged", shape, .012, (0, .0, 0), X90, edge=.003)
            tube("iron_forged", (-.10, 0, 0), (.10, 0, 0), .014, .007, 10, 0)


def wheel():
    with moving("rake_wheel", (MIDDLE.x, MIDDLE.y, WHEEL_Z), spin="z", ratio=CRANK):
        a = math.atan2(TAKE.y - MIDDLE.y, TAKE.x - MIDDLE.x)
        gear("iron_forged", 96, MODULE, .034, phase=a + pi / 96, spokes=6, hub=.085, bore=.030)
        p = polar(PIN, turn_at(0))
        lathe("iron_forged", [(0, -.026), (.052, -.026), (.052, .024), (0, .024)], p, sides=20)
        rod("steel", p - Z * .045, p, .027, 18)
    with moving("rake_drop", (TAKE.x, TAKE.y, 0), spin="z", ratio=DROP):
        eight("iron_forged", (0, 0, 1.225), (0, 0, SHAFT - .06), .032)
        bevel("bronze", 24, 24, .0085, (0, 0, SHAFT), (0, 0, -1), (1, 0, 0), gap=True, bore=.030, hub=.058)
        a = math.atan2(MIDDLE.y - TAKE.y, MIDDLE.x - TAKE.x)
        gear("bronze", 24, MODULE, .044, (0, 0, WHEEL_Z), phase=a, spokes=0, bore=.030, hub=.058)
    # a bridge of two oak posts and a forged beam over the wheel; its stub axle hangs from the beam
    way = polar(1, rad(-4))
    a, b = MIDDLE - way * .92, MIDDLE + way * 1.02
    for p in (a, b):
        lathe("stone_cut", [(0, 0), (.15, 0), (.15, .10), (.115, .145), (0, .145)], p, turned(0, 0, pi / 8), 8, edge=.005)
        timber("oak", p + Z * .145, p + Z * 1.66, .100, .100, .014, .12)
        shoe(p.x, p.y, .100, .100, .146, .11)
        lathe("iron_forged", [(.075, 0), (.068, .02), (.045, .035), (.020, .065), (.026, .085), (.014, .11), (0, .13)], p + Z * 1.66, turned(0, 0, pi / 4), 4)
    top = 1.44
    m = MIDDLE + Z * top
    for s in (-1, 1):
        o = V((-way.y, way.x, 0)) * s * .052
        sweep("iron_forged", [a + o + Z * top, m + o - way * .3 + Z * .05, m + o + Z * .055, m + o + way * .3 + Z * .05, b + o + Z * top], rect(.046, .012), edge=.002)
        for p in (a, b):
            bolt(p + o + Z * top + o.normalized() * .006, towards(o), .024)
    lathe("iron_forged", [(0, WHEEL_Z - .026), (.027, WHEEL_Z - .026), (.027, 1.39), (.050, 1.395), (.050, 1.51), (.030, 1.53), (0, 1.535)], MIDDLE, sides=20)
    lathe("iron_forged", [(0, WHEEL_Z - .027), (.044, WHEEL_Z - .027), (.044, WHEEL_Z - .017), (0, WHEEL_Z - .017)], MIDDLE, sides=20)
    # and the footstep of the drop shaft on an arm from the eastern post
    foot = V((TAKE.x, TAKE.y, 1.205))
    bush(foot + Z * .022, Z, .031, .05, .022)
    e = b + Z * 1.10
    sweep("iron_forged", bowed([e, e.lerp(foot, .45) + V((.02, 0, -.02)), foot - Z * .010], 5), rect(.046, .020), edge=.003)
    sweep("iron_forged", bowed([b + Z * .72, b.lerp(TAKE, .35) * 1.0 + V((0, 0, .45)), foot.lerp(e, .22) - Z * .012], 5), rect(.030, .014), edge=.002)


def left_over():
    """Dark lumps between the blades, on their way to the belt."""
    from hearth import furnace
    d = dice()
    for i in range(34):
        r = d.uniform(1.7, 5.2)
        size = d.uniform(.018, .029)
        p = BELL + ALONG * r + ACROSS * d.uniform(-.15, .15) + Z * (FLOOR + size * .55)
        furnace.coal(p, size, "slate" if r > 2.6 or i % 3 else "hot_red", i % 5)


def make():
    trough()
    bar()
    wheel()
    left_over()


from still.slim import lighten  # noqa: E402
make = lighten(make)
