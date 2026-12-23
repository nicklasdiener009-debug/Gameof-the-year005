"""The two blowing houses: a gothic arcade open on every side round the beam engine, a steep tiled roof with open
traceried gables, and a lantern on the ridge. The inner piers also take the flying buttresses."""
from blast_works.common import *
from kit import *

spare(globals())

INNER, OUTER = 9.45, 14.42
MID = (INNER + OUTER) / 2
YS = (-5.75, -2.2, 2.2, 5.75)
SPRING, PLATE = 7.6, 11.7
RIDGE = 16.4


def side(a, b, spring, top, surface="brick_laid"):
    """A bay between two piers: pointed arch of stones, brick above it up to the wall plate."""
    a, b = V(a), V(b)
    d = b - a
    wide = d.length - .5
    sharp = .72
    with placed((a + b) / 2, turned(0, 0, math.atan2(d.y, d.x))):
        line = pointed(wide, spring, 14, sharp)
        half = d.length / 2 - .2
        plate(surface, [(-half, spring), *line, (half, spring), (half, top), (-half, top)], .3, (0, 0, 0), X90)
        pointed_stones("stone_cut", wide, spring, .2, .4, sharp=sharp, stones=8)
        path = [(x, -.23, y) for x, y in outward(line, .26)]
        sweep("stone_cut", path, .045, round_=1)
        z = tip(wide, spring, sharp)
        if top - z > 1.1:               # a small round light between arch and plate
            r = min(.42, (top - z) * .28)
            mid = (z + top) / 2 + .08
            for y in (-.19, .19):
                sweep("stone_cut", [(r * math.cos(q), y, mid + r * math.sin(q)) for q in (2 * pi * i / 24 for i in range(24))], .06, closed=True, round_=1)
            plate("slate", circle(r, 24), .34, (0, 0, mid), X90)
            gear("gold", 12, r / 8, .06, (0, -.21, mid), X90, spokes=6)


def wall_plate(a, b):
    a, b = V(a), V(b)
    beam("stone_cut", a, b, .62, .24)
    beam("stone_cut", a + V((0, 0, .2)), b + V((0, 0, .2)), .78, .16)


def gable(s, y):
    """Open gable of a house: two raking copings, crockets and a traceried pointed frame."""
    w = (OUTER - INNER) / 2
    with placed((s * MID, y, PLATE + .5)):
        rise = RIDGE - PLATE - .5
        for t in SIDES:
            beam("stone_cut", (t * (w + .42), 0, -.12), (0, 0, rise + .25), .36, .26)
            for i in range(1, 7):
                f = i / 7
                p = V((t * (w + .42) * (1 - f), 0, -.12 + (rise + .37) * f))
                lathe("stone_cut", [(.05, 0), (.13, .16), (.06, .24), (0, .42)], p + V((t * .12, 0, .1)), turned(0, t * .75, 0), 6)
            pinnacle(t * (w + .25), 0, -.35, 2.0, .42)
        lathe("gold", [(0, 0), (.12, .05), (.05, .2), (.22, .5), (.05, .75), (.03, 1.2), (0, 1.25)], (0, 0, rise + .25), sides=12)
        pointed_frame("stone_cut", 2.3, .5, .16, .22, (0, 0, .05), X90, steps=12)
        for t in SIDES:
            pointed_frame("stone_cut", 1.0, .5, .09, .16, (t * .58, 0, .05), X90, steps=8)
        for r, z in ((.34, 1.9),):
            sweep("stone_cut", [(r * math.cos(q), 0, z + r * math.sin(q)) for q in (2 * pi * i / 24 for i in range(24))], .065, closed=True, round_=1)
        box("stone_cut", (2 * w + .7, .34, .2), (0, 0, -.1))


def roof(s):
    w = (OUTER - INNER) / 2 + .42
    low, rise = PLATE + .38, RIDGE - PLATE - .5
    y0, y1 = YS[0] - .05, YS[-1] + .05
    for t in SIDES:
        # a slightly hollow slope, so that the roof rises like a tent
        line = [(t * w, low), (t * w * .66, low + rise * .24), (t * w * .34, low + rise * .58), (0, low + rise)]
        for (x0, z0), (x1, z1) in zip(line, line[1:]):
            d = V((x1 - x0, 0, z1 - z0))
            n = V((-d.z, 0, d.x)).normalized() * (.07 if d.x > 0 else -.07)
            mid = V((s * MID + (x0 + x1) / 2, 0, (z0 + z1) / 2)) + n * .5
            box("slate", (d.length + .05, y1 - y0, .08), mid, turned(0, -math.atan2(d.z, d.x), 0), grain=1)
            for i in range(9):
                y = y0 + (y1 - y0) * i / 8
                beam("iron_cast", (s * MID + x0 + n.x * 1.4, y, z0 + n.z * 1.4), (s * MID + x1 + n.x * 1.4, y, z1 + n.z * 1.4), .05, .05)
        beam("oak_dark", (s * MID + t * (w - .1), y0, low - .08), (s * MID + t * (w - .1), y1, low - .08), .2, .2)
    rod("iron_forged", (s * MID, y0, low + rise + .08), (s * MID, y1, low + rise + .08), .13, sides=10)
    for i in range(15):
        y = y0 + (y1 - y0) * (i + .5) / 15
        lathe("gold", [(.05, 0), (.03, .1), (.09, .18), (0, .42)], (s * MID, y, low + rise + .18), sides=6)
    # lantern on the ridge: eight little posts, a glowing middle and a needle of a spire
    with placed((s * MID, 0, low + rise - .1)):
        stack("stone_cut", [(0, 0), (0, .5), (-.08, .6), (-.08, .7)], 1.0, 1.0)
        for k in range(8):
            p = polar(.48, k * pi / 4 + pi / 8, .7)
            rod("iron_forged", p, p + V((0, 0, 1.15)), .05, sides=8)
        lathe("hot_red", [(0, .8), (.2, 1.0), (0, 1.6)], sides=8)
        ring("gold", .52, 1.8, .12, .14, 8)
        lathe("slate", [(.64, 1.92), (.3, 2.5), (.07, 3.6), (0, 3.7)], sides=8)
        lathe("gold", [(0, 3.6), (.1, 3.7), (.04, 3.85), (0, 4.3)], sides=8)


def make():
    for s in SIDES:
        for x in (INNER, OUTER):
            for y in YS:
                pier(s * x, y, PLATE, .62)
                if abs(y) > 3:
                    pinnacle(s * x, y, PLATE + .3, 3.0 if x == OUTER else 2.4, .5)
                if x == OUTER:          # a set-off buttress on the outside
                    plate("stone_cut", [(0, 0), (.45, 0), (.45, 3.2), (.3, 3.7), (.3, 6.6), (.12, 7.2), (0, 7.4)], .42, (s * (x + .02), y, 0), turned(0, 0, 0 if s > 0 else pi) @ X90)
            for a, b in zip(YS, YS[1:]):
                side((s * x, a, 0), (s * x, b, 0), SPRING, PLATE)
            wall_plate((s * x, YS[0] - .3, PLATE), (s * x, YS[-1] + .3, PLATE))
        for y in (YS[0], YS[-1]):
            side((s * INNER, y, 0), (s * OUTER, y, 0), SPRING - .7, PLATE)
            wall_plate((s * INNER - s * .3, y, PLATE), (s * OUTER + s * .3, y, PLATE))
            gable(s, y)
        roof(s)
        # flagged floor between the piers, and the stone beds of the cylinders
        flat = [(s * INNER, YS[0]), (s * OUTER, YS[-1])]
        box("brick_laid", (OUTER - INNER + .5, 12.0, .12), (s * MID, 0, .06))
        lantern(s * MID, YS[0], 5.2, 1.6)
        rod("iron_forged", (s * MID, YS[0], 5.5), (s * MID, YS[0], tip(OUTER - INNER - .5, SPRING - .7, .72)), .02, sides=6)
    mark("light_1", (-MID, YS[0], 5.2))
    mark("light_2", (MID, YS[0], 5.2))
    light()
