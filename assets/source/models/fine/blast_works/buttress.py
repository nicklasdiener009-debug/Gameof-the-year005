"""The eight flying buttresses: each a stone flyer arch from a pier of a blowing house into the belly of the furnace,
and on it, carried by little pointed struts, a riveted air pipe. Along the inner wall of each house runs the manifold
that both cylinders feed. Also the cooling water: in from the south at 2.5 m, past the hearth, out to the north."""
from blast_works.common import *
from blast_works.furnace import radius, SOOT
from blast_works.house import INNER
from kit import *
from parts import pipe_1

spare(globals())

AIR = .34
WATER_X = -7.5


def air_pipe(path, rings):
    sweep("iron_forged", path, AIR, round_=4)
    for f in rings:
        i = min(len(path) - 2, int(f * (len(path) - 1)))
        g = f * (len(path) - 1) - i
        p = path[i].lerp(path[i + 1], g)
        d = (path[i + 1] - path[i]).normalized()
        tube("iron_cast", p - d * .09, p + d * .09, AIR + .07, AIR - .02, sides=20)
        tube("gold", p - d * .025, p + d * .025, AIR + .095, AIR + .03, sides=20)


def flyer(s, ys, angle):
    a = V((s * (INNER - .2), ys, 6.6))
    end = polar(radius(10.6) - .05, angle, 10.6)
    b = V((end.x, end.y, 10.6))

    def under(f):
        p = a.lerp(b, f)
        p.z = a.z + (b.z - a.z) * math.sin(f * pi / 2)
        return p
    path = [under(i / 16) for i in range(17)]
    sweep("stone_cut", path, rect(.34, .4), edge=.03)
    sweep("stone_cut", [p - V((0, 0, .27)) for p in path], .09, round_=1)
    top_a, top_b = V((s * (INNER + .15), ys, 9.5)), polar(radius(12.7) - .25, angle, 12.7)
    line = [top_a.lerp(top_b, i / 8) for i in range(9)]
    air_pipe(line, (.03, .3, .55, .8, .97))
    for f in (.2, .42, .64):
        low, high = under(f), top_a.lerp(top_b, f)
        rod("stone_cut", low, high - V((0, 0, AIR)), .1, sides=8)
        lathe("stone_cut", [(.1, -.12), (.2, 0), (.16, .08)], high - V((0, 0, AIR + .06)), sides=8)
    for f, g in ((.2, .42), (.42, .64)):      # pointed tracery between the struts
        p, q = under(f), under(g)
        hp, hq = top_a.lerp(top_b, f) - V((0, 0, AIR)), top_a.lerp(top_b, g) - V((0, 0, AIR))
        peak = (hp + hq) / 2 - V((0, 0, .05))
        for low in (p, q):
            mid = low.lerp(peak, .5) + V((0, 0, .28))
            sweep("stone_cut", [low.lerp(mid, t).lerp(mid.lerp(peak, t), t) for t in (i / 8 for i in range(9))], .05, round_=1)
    # where it enters the brick: a gilded pointed collar
    d = (top_b - top_a).normalized()
    tube("stone_cut", top_b - d * .35, top_b + d * .3, AIR + .25, AIR, sides=16)
    tube("gold", top_b - d * .42, top_b - d * .33, AIR + .2, AIR, sides=16)


def manifold(s):
    x = s * (INNER + .6)
    path = [V((x, -5.3 + 10.6 * i / 8, 9.5)) for i in range(9)]
    air_pipe(path, (.02, .25, .5, .75, .98))
    for end in (-1, 1):
        lathe("iron_cast", [(AIR + .08, 0), (AIR, .12), (0, .3)], (x, end * 5.3, 9.5), towards((0, end, 0)), 20)
        cyl = V((s * (BEAM_X - .9), end * END_A, 5.7))
        bend = [cyl, V((s * 10.55, end * END_A, 5.7)), V((x + s * .1, end * END_A, 6.0)), V((x, end * END_A, 6.5)), V((x, end * END_A, 9.3))]
        air_pipe(bend, (.05, .55, .93))
        tube("bronze", cyl + V((s * .1, 0, 0)), cyl - V((s * .12, 0, 0)), .48, .3, sides=24)


def water():
    for y in (-12.5, 12.5):
        with placed((WATER_X, y, 2.5)):
            pipe_1.make()
    rod("copper_old", (WATER_X, -12.05, 2.5), (WATER_X, 12.05, 2.5), .2, sides=20)
    for i in range(10):
        y = -10.9 + 2.42 * i
        tube("iron_forged", (WATER_X, y - .05, 2.5), (WATER_X, y + .05, 2.5), .245, .19, sides=16)
    for y in (-11.3, -6.3, -1.6, 2.6, 6.4, 11.4):
        stack("stone_cut", [(0, 0), (0, .2), (.04, .3)], .5, .5, (WATER_X, y, 0))
        rod("iron_forged", (WATER_X, y, .3), (WATER_X, y, 2.3), .06, sides=8)
        sweep("iron_forged", [(WATER_X + .23 * math.cos(q), y, 2.5 + .23 * math.sin(q)) for q in (pi + pi * i / 8 for i in range(9))], .035, round_=1)
        for side in (-1, 1):
            sweep("iron_forged", [(WATER_X, y, 1.6), (WATER_X + side * .08, y, 2.0), (WATER_X + side * .2, y, 2.32)], .025, round_=1)
    # the branch that cools the kerb of the hearth
    sweep("copper_old", [(WATER_X, 1.1, 2.5), (-6.4, 1.1, 2.5), (-5.9, 1.1, 2.0), (-5.6, 1.1, .75), (-4.7, 1.0, .65), (-3.9, .9, .9), (-3.0, .7, .95)], .11, round_=3)
    tube("bronze", (WATER_X, 1.1, 2.5), (WATER_X + .35, 1.1, 2.5), .16, .09, sides=16)


def make():
    for s in SIDES:
        for ys, k in ((2.2, 1), (5.75, 3)):
            for t in (-1, 1):
                angle = t * k * pi / 8 if s > 0 else pi - t * k * pi / 8
                flyer(s, t * ys, angle)
        manifold(s)
    water()
    light()
