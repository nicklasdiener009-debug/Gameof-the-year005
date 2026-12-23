"""The lifted shaft: in the west and in the east a pair of equal wheels one above the other in a pointed iron portal takes
the force over the heads and down again, so that belts can pass through the middle of a machine.

    lifted_shaft(half, high, x_portal, bearings=(), carried=None)

The low shafts lie at 1.5 between the edges (half) and the portals (x_portal), the upper one at `high` between them. The
wheels have 36 teeth each, so the upper shaft turns +1 and both low ones -1 round +x for a turn of the drive.
carried(): what turns with the upper shaft, 0, 0, 0 on its axis. The upper bearings between the portals, at `bearings`,
belong to the machine's own frame: `upper_bearing(x, high)` gives shells and strap, on a beam whose top is at high - .10.
"""
from workshops.shared import *

TEETH = 36


def _wheel(half_tooth):
    """Forged ring on curved arms, round the x axis. half_tooth: turned by half a tooth, for the partner above."""
    def draw(gap):
        m = gap / TEETH
        r = gap / 2
        rim = r - 1.25 * m
        with placed(turn=Y90):
            gear("iron_forged", TEETH, m, .060, spokes=0, bore=rim - .062, hub=rim - .050, phase=pi / TEETH if half_tooth else 0, rounds=1)
            curved_spokes(6, .070, rim - .040, .016, bend=.40, slim=.038, wide=(.060, .095))
            lathe("iron_forged", [(.040, -.050), (.080, -.050), (.088, -.042), (.088, .042), (.080, .050), (.040, .050), (.040, -.050)], sides=32)
            wedge((0, .058, 0), (0, 0, 1), (0, 1, 0), .125, .022, .013)
    return draw


def upper_bearing(x, high):
    """Bronze shells under a forged strap; its seat, the top of a beam or bracket, lies .10 below the axis."""
    with placed((x, 0, high)):
        lathe("bronze", [(.0455, -.055), (.062, -.055), (.062, .055), (.0455, .055), (.0455, -.055)], turn=Y90, sides=28)
        block = [(-.115, -.100), (.115, -.100), (.115, -.052), (.098, -.028), (.0625, -.022)]
        block += [(.0625 * math.cos(a), .0625 * math.sin(a)) for a in (-.36 - (pi - .72) * i / 10 for i in range(11))] + [(-.0625, -.022), (-.098, -.028), (-.115, -.052)]
        yz = drive.YZ
        plate("iron_cast", block, .090, turn=yz, edge=.004)
        arc = lambda r: [(r * math.cos(a), r * math.sin(a)) for a in (.05 + (pi - .10) * i / 14 for i in range(15))]
        plate("iron_forged", [(.112, -.030), (.112, -.018), (.074, -.018)] + arc(.0705) + [(-.074, -.018), (-.112, -.018), (-.112, -.030)] + arc(.0625)[::-1], .050, turn=yz, edge=.002)
        for s in (-1, 1):
            nut((0, s * .096, -.018), None, .022)
        oil_cup((0, 0, .068), .9)


def _portal(x, side, high):
    """Two pointed arches of forged bar, one on each side of the wheels, tied together; the upper bearing hangs in both
    tips, the lower one stands on a cross bar. side: -1 west, 1 east."""
    r = (high - SHAFT) / 2
    clear = 2 * r + .30
    peak = high + (high - SHAFT) / 2 + .16
    sharp = 1.0
    spring = peak - clear * math.sqrt(3) / 2
    for off in (-.17, .17):
        with placed((x + off, 0, 0)):
            line = [(-clear / 2, .16)] + [(-clear / 2, .16 + (spring - .16) * i / 8) for i in range(1, 8)] + pointed(clear, spring, 14, sharp) + \
                   [(clear / 2, spring - (spring - .16) * i / 8) for i in range(1, 9)]
            forged([(0, y, z) for y, z in line], (1, 0, 0), .052, .026)
            for s in (-1, 1):
                foot_stone(0, s * clear / 2, .160, .20, .20)
                forged([(0, s * (clear / 2 - .013), .175), (0, s * (clear / 2 + .10), .167)], (1, 0, 0), .070, .012)
            # cross bars that carry the bearings, their ends wedged through the legs
            for z in (SHAFT - .115, high - .115):
                half = clear / 2 if z < spring else _inside(clear, spring, z)
                box("iron_forged", (.040, 2 * half + .12, .030), (0, 0, z), edge=.003)
                for s in (-1, 1):
                    wedge((0, s * (half + .035), z), (0, 0, -1), (1, 0, 0), .080, .018, .009)
                for s in (-1, 1):           # small curved struts under the bar
                    if z < spring:
                        forged([(0, s * (half - .012), z - .30), (0, s * (half - .030), z - .16), (0, s * (half - .10), z - .06), (0, s * (half - .24), z - .017)], (1, 0, 0), .026, .012)
            upper_bearing(0, SHAFT)
            upper_bearing(0, high)
    for s in (-1, 1):
        for z in (.62, spring):
            box("iron_forged", (.34, .030, .026), (x, s * clear / 2, z), edge=.003)
            for off in (-.17, .17):
                band((x + off, s * clear / 2, z), (0, 0, 1), (1, 0, 0), .056, .030, .040, .006)
    lathe("iron_forged", [(0, -.03), (.022, -.03), (.026, -.022), (.016, .0), (.014, .02), (.022, .035), (.024, .048), (.016, .075), (.006, .13), (0, .20)], (x, 0, peak + .02), sides=16)
    box("iron_forged", (.38, .040, .024), (x, 0, peak - .006), edge=.003)


def _inside(clear, spring, z):
    """Half the clear width of the arch at height z."""
    return math.sqrt(max(0, clear * clear - (z - spring) ** 2)) - clear / 2


def lifted_shaft(half, high, x_portal, bearings=(), carried=None):
    gap = high - SHAFT
    low, up = _wheel(False), _wheel(True)
    for s, name in ((-1, "shaft_west"), (1, "shaft_east")):
        outer, inner = s * (half - .04), s * (x_portal - .26)
        rest = s * (half - .235)
        with moving(name, (0, 0, SHAFT), spin="x", ratio=-1.0):
            lathe("iron_forged", [(0, min(outer, inner)), (.0465, min(outer, inner)), (.0465, max(outer, inner)), (0, max(outer, inner))], turn=Y90 @ turned(0, 0, pi / 8), sides=8, edge=.0025, rounds=1)
            for x in (rest, s * x_portal - .17, s * x_portal + .17):
                lathe("steel", [(.045 + .0012, x - .060), (.045 + .0012, x + .060)], turn=Y90, sides=28)
            with placed((s * (half - 3), 0, 0)):
                drive.coupling(s)
            with placed((s * x_portal, 0, 0)):
                low(gap)
        outer_stand(rest)
        _portal(s * x_portal, s, high)
    with moving("upper_shaft", (0, 0, high), spin="x", ratio=1.0):
        end = x_portal + .26
        lathe("iron_forged", [(0, -end), (.0465, -end), (.0465, end), (0, end)], turn=Y90 @ turned(0, 0, pi / 8), sides=8, edge=.0025, rounds=1)
        for x in (-x_portal - .17, -x_portal + .17, x_portal - .17, x_portal + .17, *bearings):
            lathe("steel", [(.0462, x - .060), (.0462, x + .060)], turn=Y90, sides=28)
        for s in (-1, 1):
            with placed((s * x_portal, 0, 0)):
                up(gap)
        if carried:
            carried()
    for x in bearings:
        upper_bearing(x, high)
