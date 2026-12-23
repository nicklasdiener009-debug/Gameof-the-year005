"""The south front: two piers and a wide pointed arch before the furnace, over it a gable with a rose window of
stained glass that the fire lights from behind. The three belts go in below. The key part's place is on the east pier."""
from blast_works.common import *
from kit import *

spare(globals())

Y = -5.6
HALF = 4.65
SPRING, SHARP = 5.6, .68
ROSE, R = 14.0, 2.25


def circle_of(r, thick, y, surface, sides=64, z=ROSE):
    sweep(surface, [(r * math.cos(q), y, z + r * math.sin(q)) for q in (2 * pi * i / sides for i in range(sides))], thick, closed=True, round_=2)


def petal(k, r0, r1, spread, n=8):
    """A pointed petal between two radii, round angle k, as an outline (x, z) about the rose."""
    out = []
    for side in (-1, 1):
        for i in range(n + 1):
            f = i / n if side < 0 else 1 - i / n
            r = r0 + (r1 - r0) * f
            w = spread * math.sin(pi * min(.98, f) ** 1.6) ** .7 if f < 1 else 0
            a = k + side * w
            out.append((r * math.cos(a), r * math.sin(a)))
    return flat(out)


def rose():
    lathe("stone_cut", [(R, 0), (R + .08, -.18), (R + .24, -.3), (R + .38, -.18), (R + .42, .1), (R, .14)], (0, Y, ROSE), X90, 64)
    circle_of(R + .16, .045, Y - .3, "gold")
    plate("slate", circle(R, 64), .04, (0, Y + .14, ROSE), X90)
    for k in range(12):
        a = k * pi / 6 + pi / 12
        tone = ("glass_red", "glass_blue")[k % 2]
        shape = petal(a, .62, 1.72, .22)
        plate(tone, shape, .03, (0, Y, ROSE), X90, edge=0)
        sweep("stone_cut", [(x, Y - .05, ROSE + z) for x, z in shape], .045, closed=True, round_=1)
        b = k * pi / 6
        eye = (1.93 * math.cos(b), ROSE + 1.93 * math.sin(b))
        plate("glass_gold", circle(.24, 20, eye), .03, (0, Y, 0), X90, edge=0)
        circle_of_at = [(eye[0] + .26 * math.cos(q), Y - .05, eye[1] + .26 * math.sin(q)) for q in (2 * pi * i / 20 for i in range(20))]
        sweep("stone_cut", circle_of_at, .045, closed=True, round_=1)
        rod("iron_forged", (.55 * math.cos(b), Y - .03, ROSE + .55 * math.sin(b)), (1.7 * math.cos(b), Y - .03, ROSE + 1.7 * math.sin(b)), .035, sides=8)
        lathe("gold", [(.1, 0), (.06, .06), (0, .08)], (1.71 * math.cos(b), Y - .06, ROSE + 1.71 * math.sin(b)), X90, 10)
    circle_of(.58, .09, Y - .05, "stone_cut", 32)
    gear("gold", 24, .042, .07, (0, Y - .09, ROSE), X90, spokes=6, bore=.07)
    lathe("hot_red", [(0, 0), (.3, 0), (0, .12)], (0, Y + .1, ROSE), X90, 24)


def make():
    for s in SIDES:
        pier(s * HALF, Y, 11.0, .9)
        plate("stone_cut", [(0, 0), (.3, 0), (.3, 2.6), (.22, 3.2), (.22, 6.0), (.12, 6.7), (.12, 9.0), (0, 10.0)], .5, (s * (HALF + .3), Y, 0), turned(0, 0, 0 if s > 0 else pi) @ X90)
        pinnacle(s * HALF, Y, 11.2, 5.6, .7)
    wide = 2 * HALF - .75
    line = pointed(wide, SPRING, 20, SHARP)
    pointed_stones("stone_cut", wide, SPRING, .34, .66, (0, Y, 0), sharp=SHARP, stones=13)
    pointed_stones("stone_cut", wide - .46, SPRING, .2, .3, (0, Y - .1, 0), sharp=SHARP, stones=11)
    sweep("gold", [(x, Y - .36, z) for x, z in outward(line, .4)], .05, round_=1)
    half = HALF - .25
    wall = [(-half, SPRING), *outward(line, .3)[1:-1], (half, SPRING), (half, 11.0), (0, 19.8), (-half, 11.0)]
    plate("brick_laid", wall, .34, (0, Y + .04, 0), X90, holes=[circle(R + .2, 48, (0, ROSE))])
    rose()
    for s in SIDES:                     # raking copings with crockets, and a blind lancet on each shoulder
        a, b = V((s * (HALF - .1), Y, 11.0)), V((0, Y, 20.0))
        beam("stone_cut", a, b, .6, .34)
        beam("gold", a + V((0, -.32, -.14)), b + V((0, -.32, -.14)), .07, .07)
        for i in range(1, 10):
            p = a.lerp(b, i / 10)
            lathe("stone_cut", [(.07, 0), (.17, .2), (.08, .3), (0, .55)], p + V((s * .22, 0, .12)), turned(0, s * .8, 0), 6)
        with placed((s * 3.05, Y - .15, 10.9)):
            pointed_frame("stone_cut", .5, 1.0, .09, .12, turn=X90, steps=8)
    pointed_frame("stone_cut", .7, .75, .12, .2, (0, Y - .16, 16.9), X90, steps=8)
    plate("hot_red", [(-.35, 0), (.35, 0), *pointed(.7, .75, 8)[::-1]], .05, (0, Y - .12, 16.9), X90)
    lathe("stone_cut", [(.28, 0), (.36, .2), (.14, .35), (.1, .8), (.24, 1.0), (0, 1.15)], (0, Y, 19.85), sides=8)
    lathe("gold", [(0, 1.1), (.18, 1.3), (.06, 1.55), (.3, 2.0), (.05, 2.35), (.03, 3.1), (0, 3.15)], (0, Y, 19.85), sides=12)
    # the key part's place: a little gilded cage seat on a bracket of the east pier, at a person's eye
    with placed((HALF, Y - .75, 1.5)):
        box("bronze", (.42, .42, .07), (0, 0, -.2), edge=.02)
        sweep("iron_forged", [(0, .32, -.75), (0, .12, -.55), (0, 0, -.22)], .035, round_=1)
        for k in range(4):
            a = k * pi / 2 + pi / 4
            sweep("gold", [(.24 * math.cos(a), .24 * math.sin(a), -.18), (.22 * math.cos(a), .22 * math.sin(a), .12), (0, 0, .34)], .014, round_=1)
        mark("slot_key_part", (0, 0, 0))
    light()
