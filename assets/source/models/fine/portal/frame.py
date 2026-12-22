"""What holds the ring and what one walks on: the two raking buttresses with their feet that take the shafts, the sill,
the open stone stairs of nine steps on both sides with the hollow under the great ring, and the crown with its star."""
from portal.common import *
from kit import *

WIDE = 2.7                      # half the width of the stairs


def buttress(s):
    turn = turned(0, 0, 0 if s > 0 else pi)
    with placed((0, 0, 0), turn):
        # the raking body in two steps with a pointed opening, drawn looking north: x outwards, y up
        outline = [(6.55, 2.3), (8.8, 2.3), (8.8, 3.3), (8.55, 3.7), (8.25, 5.6), (8.0, 6.0), (7.65, 8.1), (7.15, 9.3), (6.6, 9.8),
                   (6.97, 7.6), (7.0, 6.9), (6.97, 6.0), (6.8, 5.0), (6.4, 3.9), (5.9, 3.0), (5.3, 2.3)]
        hole = [(6.95, 2.8), (8.15, 2.8), (7.95, 4.6), (7.55, 6.1), (7.12, 7.0), (7.08, 4.6)]
        plate("stone_cut", outline, .7, (0, 0, 0), X90, holes=[hole], edge=.03)
        for y in (-.36, .36):
            sweep("gold", [(x, y, z) for x, z in hole + hole[:1]], .035, round_=1)
            sweep("stone_cut", [(x + .02, y, z) for x, z in outline[1:9]], .07, round_=1)
        # the foot: a block over the shaft, open for it, with a gilded pointed frame outside
        for y in (-.62, .62):
            block = box("stone_cut", (2.0, .44, 2.3), (7.65, y, 1.15), edge=.05)
            cut(block, rod("stone_cut", (SHAFT_X, y - .4, SHAFT), (SHAFT_X, y + .4, SHAFT), .13, sides=16))
            stack("stone_cut", [(0, 0), (0, .3), (.08, .5)], 2.3, .62, (7.65, y, 0))
        box("stone_cut", (2.2, 1.75, .26), (7.65, 0, 2.3), edge=.06)
        box("stone_cut", (1.7, 1.5, .22), (7.6, 0, 2.52), edge=.06)
        box("gold", (2.24, 1.79, .06), (7.65, 0, 2.3), edge=.015)
        box("stone_cut", (1.0, .8, .5), (7.0, 0, .25), edge=.05)
        pointed_frame("gold", .84, 1.6, .08, .1, (8.66, 0, .5), turned(0, 0, pi / 2) @ X90, steps=10)
        # pinnacles: a tall one on the shoulder, a smaller one on the foot
        for x, z, high, wide in ((7.35, 8.6, 4.8, .68), (8.45, 3.4, 3.4, .5)):
            stack("stone_cut", [(0, 0), (0, high * .34), (-.06, high * .37), (-.06, high * .42)], wide, wide, (x, 0, z))
            lathe("enamel_blue", [(wide * .62, 0), (wide * .08, high * .5), (0, high * .51)], (x, 0, z + high * .42), turned(0, 0, pi / 4), 4)
            for k in range(4):
                with placed((x, 0, z + high * .34), turned(0, 0, k * pi / 2)):
                    plate("stone_cut", [(-wide * .55, 0), (wide * .55, 0), (0, high * .17)], .06, (0, -wide * .58, 0), X90)
                    plate("gold", [(p, q + high * .055) for p, q in star(wide * .14, .4)], .02, (0, -wide * .62, 0), X90, edge=0)
                a = k * pi / 2 + pi / 4
                sweep("gold", [(x + wide * .44 * math.cos(a), wide * .44 * math.sin(a), z + high * .42), (x, 0, z + high * .92)], .022, round_=1)
            lathe("gold", [(0, 0), (.1, .08), (.04, .2), (.14, .34), (.03, .48), (0, high * .12 + .3)], (x, 0, z + high * .9), sides=10)


def tread(y, z, deep):
    box("stone_cut", (2 * WIDE - .2, deep + .03, .12), (0, y, z - .06), edge=.03)
    box("gold", (2 * WIDE - .3, .02, .025), (0, y + math.copysign(deep / 2 + .012, y), z - .03), edge=0)


def stairs(face):
    run, rise = .2, FLOOR / 9
    for i in range(9):
        y = face * (3.0 - run * i - run / 2)
        tread(y, rise * (i + 1), run)
        if i < 6:       # solid masonry under the lower steps, clear of the planets further in
            box("stone_cut", (2 * WIDE - .34, run - .006, rise * (i + 1) - .09), (0, y, (rise * (i + 1) - .09) / 2), edge=.012)
    for x in (-WIDE, -.9, .9, WIDE):     # slim stringers under the treads
        a, b = V((x, face * 2.96, .04)), V((x, face * 1.2, FLOOR - .1))
        beam("iron_cast", a, b, .12, .14)
    for x in (-WIDE - .03, WIDE + .03):  # balustrade: posts, a rail, pointed arches between
        posts = [V((x, face * (2.92 - .43 * i), FLOOR * (2.92 - 2.92 + .43 * i) / 1.8 + .12)) for i in range(5)]
        for i, p in enumerate(posts):
            rod("iron_forged", p - V((0, 0, .08)), p + V((0, 0, .95)), .03, sides=8)
            lathe("gold", [(.045, 0), (.02, .06), (.06, .11), (0, .24)], p + V((0, 0, .95)), sides=8)
        sweep("gold", [p + V((0, 0, .9)) for p in posts], .032, round_=1)
        for p, q in zip(posts, posts[1:]):
            m = (p + q) / 2 + V((0, 0, .82))
            for e in (p, q):
                sweep("iron_forged", [e + V((0, 0, .45)), e.lerp(m, .35) + V((0, 0, .26)), m], .014, round_=1)


def landing():
    # two decks beside the hollow, bridges before and behind it, and the dish in which the great ring turns
    for s in (-1, 1):
        box("stone_cut", (WIDE - 1.7, 2.4, .12), (s * (1.7 + (WIDE - 1.7) / 2 - .05), 0, FLOOR - .06), edge=.02)
        box("stone_cut", (3.4, .28, .12), (0, s * 1.06, FLOOR - .06), edge=.02)
    plate("enamel_blue", [(-1.66, -.94), (1.66, -.94), (1.66, .94), (-1.66, .94)], .05, (0, 0, 1.40), edge=0)
    for r in (.55, 1.0, 1.5):
        sweep("gold", [(r * math.cos(q), r * .6 * math.sin(q), 1.43) for q in (2 * pi * i / 48 for i in range(48))], .016, closed=True, round_=1)
    for k in range(12):
        a = k * pi / 6
        plate("gold", [(p + 1.25 * math.cos(a), q + .75 * math.sin(a)) for p, q in star(.1, .35)], .012, (0, 0, 1.43), edge=0)
    for z in (1.40, FLOOR - .1):          # the bearing of the great ring's lower pin
        tube("bronze", (0, 0, z), (0, 0, z + .1), .2, .07, sides=20)
    for s in (-1, 1):
        box("gold", (3.4, .03, .3), (0, s * .93, 1.66), edge=.008)
        box("gold", (.03, 1.86, .3), (s * 1.68, 0, 1.66), edge=.008)
    # iron posts under the landing and the block that bears the ring
    for x in (-WIDE, -1.7, 1.7, WIDE):
        for y in (-.38, .38):
            stack("iron_forged", [(0, 0), (0, .1), (.04, .16), (.04, FLOOR - .1)], .2, .2, (x, y, 0))
    box("stone_cut", (2.4, .9, .28), (0, 0, .1), edge=.05)


def crown():
    z = CZ + OUT
    stack("slate", [(0, 0), (0, .3), (-.08, .38), (-.08, .5)], 1.1, .8, (0, 0, z - .12))
    for face in (-1, 1):
        plate("gold", [(-.8, 0), (.8, 0), (0, 1.55)], .08, (0, face * .4, z + .3), X90, holes=[[(-.48, .18), (.48, .18), (0, 1.1)]], edge=.015)
        plate("gold", [(p, q) for p, q in star(.3, .36)], .05, (0, face * .4, z + .72), X90, edge=.01)
    for s in (-1, 1):
        lathe("gold", [(.1, 0), (.14, .2), (.05, .34), (.03, 1.2), (0, 1.25)], (s * .72, 0, z + .3), sides=10)
    lathe("gold", [(.24, 0), (.12, .4), (.08, 2.0), (.14, 2.15), (.05, 2.3), (.04, 3.0)], (0, 0, z + .35), sides=16)
    mid = z + 4.15                               # the great star: two wheels of rays and a heart, in a gilded hoop
    for turn in (X90, turned(0, 0, pi / 2) @ X90):
        plate("gold", star(1.0, .22), .06, (0, 0, mid), turn, edge=.012)
    for turn in (X90,):
        for face in (-.05, .05):
            plate("gold", star(.62, .34, 8, pi / 2 + pi / 8), .05, (0, face, mid), turn, edge=.01)
    sweep("gold", circle_path(.66, 0, 48, mid), .04, closed=True, round_=1)
    lathe("heart", [(0, -.3), (.2, -.2), (.28, 0), (.2, .2), (0, .3)], (0, 0, mid), sides=16)
    lathe("gold", [(.05, 0), (0, .55)], (0, 0, mid + .95), sides=8)
    mark("light_1", (0, 0, mid))


def make():
    for s in (-1, 1):
        buttress(s)
        stairs(s)
    landing()
    crown()
    light()
