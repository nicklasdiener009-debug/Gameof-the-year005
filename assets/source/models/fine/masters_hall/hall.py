"""The walls of the hall: twelve clustered piers of stone, an open pointed arch in every facet so that one sees in, and
above it a stained window 5 m high, each with the sign of one craft in gold. To the north the great door.

The piers carry the eave ring and the gilded ribs of the crown (crown.py)."""
from masters_hall.common import *

spare(globals(), FINE)

HALF = SIDE_ / 2
ARCH_W, ARCH_SPRING, ARCH_SHARP = SIDE_ - .62, 2.6, .66
SILL, WIN_W, WIN_SPRING, WIN_SHARP = 6.0, 4.3, 8.0, .62


def pier(k):
    a = rad(30 * k + 15)
    with placed(polar(R, a), turned(0, 0, a)):
        lathe("stone_cut", [(0, 0), (.62, 0), (.62, .22), (.54, .30), (.54, .55), (.46, .66), (.36, .72)], sides=8, edge=.012, rounds=1)
        lathe("stone_cut", [(.31, .7), (.31, 10.45)], sides=8, edge=0)
        for i in range(4):                      # four slim shafts round the core
            q = pi / 4 + pi / 2 * i
            x, y = .34 * math.cos(q), .34 * math.sin(q)
            lathe("stone_cut", [(.135, .55), (.10, .72), (.095, .8), (.095, ARCH_SPRING - .2), (.13, ARCH_SPRING - .13), (.11, ARCH_SPRING), (.17, ARCH_SPRING + .22), (.17, ARCH_SPRING + .3), (.095, ARCH_SPRING + .36),
                                (.095, 10.1), (.13, 10.18), (.11, 10.24), (.17, 10.45)], (x, y, 0), sides=10)
        for z in (1.6, 5.75, 8.0):
            lathe("bronze", [(.33, -.05), (.47, -.035), (.47, .035), (.33, .05)], (0, 0, z), sides=16)
        lathe("stone_cut", [(.36, 10.4), (.44, 10.6), (.56, 10.75), (.56, 11.0), (0, 11.0)], sides=8, edge=.01, rounds=1)
        # buttress: two stepped fins outwards, each with a gabled cap
        for low, high, deep in ((0, 3.6, 1.05), (3.6, 7.6, .78), (7.6, 10.6, .55)):
            plate("stone_cut", [(.3, low), (deep, low), (deep, high - .55), (.3, high)], .36, turn=FRONT, edge=.012)
            beam("bronze", (deep + .01, 0, high - .55), (.3, 0, high + .02), .46, .07, edge=.006)


def lancet(x0, w, low, spring, sharp, surface, thick=.02, y=0.0, steps=8):
    line = [(x0 + p, q) for p, q in arch_outline(w, low, spring, sharp, steps)]
    plate(surface, line, thick, (0, y, 0), FRONT, edge=0)


def moulding(x0, w, low, spring, sharp, section, surface, y=0.0, steps=14):
    line = [(x0 - w / 2, y, low)] + [(x0 + p, y, q) for p, q in pointed(w, spring, steps, sharp)] + [(x0 + w / 2, y, low)]
    sweep(surface, line, section, edge=0)


def ring(surface, x, z, r, wire, y=0.0, sides=32):
    sweep(surface, [(x + r * math.cos(2 * pi * i / sides), y, z + r * math.sin(2 * pi * i / sides)) for i in range(sides)], wire, closed=True, round_=1)


def emblem(k, x, z, y):
    """The sign of a craft, cut out of gold plate, about .9 m."""
    def p(line, holes=()):
        plate("gold", [(x + a, z + b) for a, b in line], .04, (0, y, 0), FRONT, holes=[[(x + a, z + b) for a, b in h] for h in holes], edge=0)

    def cog(n, r, bore=.12, at_=(0, 0)):
        line = [(at_[0] + q * math.cos(a), at_[1] + q * math.sin(a)) for i in range(n) for f, q in ((-.3, r * .82), (-.17, r), (.17, r), (.3, r * .82)) for a in (2 * pi * (i + f) / n,)]
        p(line, [circle(bore, 16, at_)])
    kind = k % 12
    if kind == 0:       # hammer
        p([(-.05, -.45), (.05, -.45), (.05, .18), (.30, .18), (.30, .42), (-.24, .42), (-.34, .30), (-.24, .18), (-.05, .18)])
    elif kind == 1:     # bell
        p([(-.40, -.28), (-.30, -.18), (-.24, .08), (-.17, .28), (-.06, .34), (-.06, .44), (.06, .44), (.06, .34), (.17, .28), (.24, .08), (.30, -.18), (.40, -.28)])
        p(circle(.08, 12, (0, -.38)))
    elif kind == 2:     # wheel
        cog(12, .45, .30)
        for i in range(3):
            a = pi * i / 3
            beam("gold", (x - .31 * math.cos(a), y, z - .31 * math.sin(a)), (x + .31 * math.cos(a), y, z + .31 * math.sin(a)), .04, .05, edge=0)
    elif kind == 3:     # saw
        p([(-.46, -.02), (.40, -.02), (.40, .16), (-.46, .16)])
        p([(-.46, -.02)] + [(-.46 + .086 * i + d, -.14 if d else -.02) for i in range(10) for d in (.02, .086)][:-1] + [(.40, -.02)])
        p([(.40, -.10), (.52, -.10), (.52, .30), (.40, .30)])
    elif kind == 4:     # flask
        p([(-.10, .45), (.10, .45), (.07, .38), (.07, .12), (.30, -.08), (.36, -.26), (.22, -.42), (-.22, -.42), (-.36, -.26), (-.30, -.08), (-.07, .12), (-.07, .38)])
    elif kind == 5:     # anvil
        p([(-.48, .16), (-.18, .28), (.36, .28), (.36, .10), (.14, .04), (.12, -.20), (.30, -.34), (-.22, -.34), (-.06, -.20), (-.08, .02), (-.22, .08)])
    elif kind == 6:     # organ pipes
        for i, h in enumerate((.50, .66, .82, .66, .50)):
            cx = -.32 + .16 * i
            p([(cx - .055, -.40), (cx + .055, -.40), (cx + .055, -.40 + h), (cx, -.34 + h), (cx - .055, -.40 + h)])
    elif kind == 7:     # open book
        p([(-.46, -.20), (-.04, -.30), (-.04, .24), (-.46, .34)])
        p([(.46, -.20), (.46, .34), (.04, .24), (.04, -.30)])
    elif kind == 8:     # key
        ring("gold", x, z + .26, .15, .045, y, 20)
        p([(-.04, -.45), (.04, -.45), (.04, .12), (-.04, .12)])
        p([(.04, -.45), (.24, -.45), (.24, -.36), (.14, -.36), (.14, -.30), (.22, -.30), (.22, -.22), (.04, -.22)])
    elif kind == 9:     # compasses
        p([(-.05, .34), (.05, .34), (-.24, -.45), (-.29, -.43)])
        p([(.05, .34), (-.05, .34), (.24, -.45), (.29, -.43)])
        p(circle(.10, 14, (0, .36)), [circle(.04, 10, (0, .36))])
        p([(-.24, -.10), (.24, -.10), (.24, -.05), (-.24, -.05)])
    elif kind == 10:    # hourglass
        p([(-.30, .42), (.30, .42), (.30, .34), (.22, .32), (.04, .02), (.04, -.02), (.22, -.32), (.30, -.34), (.30, -.42), (-.30, -.42), (-.30, -.34), (-.22, -.32), (-.04, -.02), (-.04, .02), (-.22, .32), (-.30, .34)])
    else:               # star
        p([(q * math.sin(a), q * math.cos(a)) for i in range(16) for a, q in ((pi * i / 8, (.48 if i % 4 == 0 else .34 if i % 2 == 0 else .14),),)])


def window(k):
    """Stone frame, two lancets under a rose, panes of blue and red, lead bars, the craft sign."""
    w, low = WIN_W, SILL
    sect = [(-.11, -.16), (.11, -.16), (.14, -.08), (.07, .02), (.14, .12), (.08, .17), (-.11, .17)]
    moulding(0, w + .18, low, WIN_SPRING, WIN_SHARP, sect, "stone_cut")
    moulding(0, w + .52, low, WIN_SPRING, WIN_SHARP, rect(.09, .22), "stone_cut", y=.04)
    moulding(0, w - .07, low, WIN_SPRING, WIN_SHARP, rect(.035, .10), "gold", y=.02)
    box("stone_cut", (w + .75, .52, .20), (0, .04, low - .08), edge=.02)
    box("bronze", (w + .80, .56, .045), (0, .04, low + .04), edge=.006)
    half = (w - .16) / 2
    for s in (-1, 1):
        x = s * (half / 2 + .05)
        lancet(x, half - .06, low + .06, low + 2.0, .8, "glass_blue")
        moulding(x, half - .02, low + .06, low + 2.0, .8, rect(.07, .15), "stone_cut", steps=10)
        for q in (-.5, 0, .5):
            box("iron_forged", (.025, .05, 2.3), (x + q * half * .62, 0, low + 1.2), edge=0)
        for z in (low + .75, low + 1.5):
            box("iron_forged", (half - .1, .055, .03), (x, 0, z), edge=0)
        lancet(x, .34, low + .25, low + .55, .9, "glass_red", y=.022)
    box("stone_cut", (.11, .2, 2.95), (0, 0, low + 1.5), edge=.012)
    # the rose with the sign
    cz = WIN_SPRING + 1.12
    plate("glass_red", circle(.82, 32, (0, cz)), .02, (0, .008, 0), FRONT, holes=[circle(.55, 32, (0, cz))], edge=0)
    plate("glass_blue", circle(.55, 32, (0, cz)), .02, (0, .008, 0), FRONT, edge=0)
    ring("stone_cut", 0, cz, .88, .075)
    ring("bronze", 0, cz, .58, .028, -.02)
    for i in range(12):
        a = pi / 6 * i + pi / 12
        beam("stone_cut", (.58 * math.cos(a), 0, cz + .58 * math.sin(a)), (.86 * math.cos(a), 0, cz + .86 * math.sin(a)), .045, .09, edge=0)
    emblem(k, 0, cz, .06)
    # the glass above the lancets beside the rose
    for s in (-1, 1):
        lancet(s * 1.5, .62, low + 2.35, WIN_SPRING + .35, .9, "glass_blue")
        moulding(s * 1.5, .66, low + 2.35, WIN_SPRING + .35, .9, rect(.05, .11), "stone_cut", steps=8)


def arch(k):
    """The open arch below: two orders of stone, a bronze bead and a pierced head."""
    w, sp, sh = ARCH_W, ARCH_SPRING, ARCH_SHARP
    for wide, sec, y in ((w - .02, [(-.09, -.20), (.09, -.20), (.12, -.10), (.05, 0), (.12, .10), (.09, .20), (-.09, .20)], 0), (w + .34, rect(.13, .30), .02)):
        line = [(-wide / 2, y, sp - .1)] + [(p, y, q) for p, q in pointed(wide, sp, 18, sh)] + [(wide / 2, y, sp - .1)]
        sweep("stone_cut", line, sec, edge=0)
    moulding(0, w - .28, sp, sp, sh, .03, "gold", y=.14)
    top = tip(w, sp, sh)
    # label with crockets and a finial that carries up to the sill
    line = [(p, q) for p, q in pointed(w + .72, sp, 18, sh)]
    for p, q in line[2:-2:3]:
        turned_part("gold", [(0, -.06), (.075, 0), (.03, .08), (.055, .12), (0, .2)], (p, .08, q + .05), sides=6)
    turned_part("gold", [(0, -.1), (.09, 0), (.03, .1), (.10, .22), (.02, .34), (0, .42)], (0, .12, top + .12), sides=8)
    # the arch is foiled: small arcs that meet in points towards the middle
    deep = outward(pointed(w - .16, sp, 30, sh), -.26)
    near = pointed(w - .16, sp, 30, sh)
    for i in range(0, 60, 10):
        j = i + 10
        if 25 <= i < 35:
            continue
        (x0, z0), (x1, z1), (xm, zm) = deep[i], deep[j], near[i + 5]
        sweep("stone_cut", [((1 - t) ** 2 * x0 + 2 * t * (1 - t) * (2 * xm - (x0 + x1) / 2) + t * t * x1, 0,
                             (1 - t) ** 2 * z0 + 2 * t * (1 - t) * (2 * zm - (z0 + z1) / 2) + t * t * z1) for t in (q / 8 for q in range(9))], rect(.055, .1), edge=0)
        for x, z, k in ((x0, z0, i), (x1, z1, j)):
            beam("stone_cut", (near[k][0], 0, near[k][1]), (x, 0, z), .05, .09, edge=0)
            turned_part("gold", [(0, -.07), (.05, 0), (0, .05)], (x, 0, z - .03), sides=6)


def door():
    """The great door to the north: a tall portal, its two leaves standing open outwards, a gable over it."""
    w, sp = 3.6, 3.5
    for wide, y, sec in ((w + .1, .1, .12), (w + .5, .28, .14), (w + .95, .46, .16)):
        line = [(-wide / 2, y, 0)] + [(p, y, q) for p, q in pointed(wide, sp, 18, .7)] + [(wide / 2, y, 0)]
        sweep("stone_cut", line, rect(sec * 1.5, .24), edge=0)
    moulding(0, w - .08, 0, sp, .7, .035, "gold", y=.2)
    peak = tip(w + 1.2, sp, .7)
    for s in (-1, 1):
        beam("stone_cut", (s * 2.6, .5, sp + .4), (0, .5, peak + .9), .22, .30, edge=.02)
        beam("gold", (s * 2.66, .5, sp + .5), (0, .5, peak + 1.02), .07, .34, edge=.008)
    turned_part("gold", [(0, 0), (.14, .05), (.05, .2), (.15, .4), (.03, .6), (0, .85)], (0, .5, peak + .95), sides=8)
    for s in (-1, 1):
        with placed((s * w / 2, .55, 0), turned(0, 0, rad(90 - s * 14))):
            leaf = [(.0, .06), (w / 2, .06)] + [(w / 2, sp + 2.0), (w / 4, sp + 1.3), (0, sp)]
            plate("oak_dark", leaf, .11, turn=FRONT, edge=.012)
            for i in range(1, 6):
                box("oak", (.02, .13, sp), (w / 2 * i / 6, 0, sp / 2 + .1), edge=.004)
            for z in (.55, 2.0, 3.45):
                for t in (-1, 1):
                    plate("bronze", [(0, -.08), (w * .36, -.04), (w * .42, 0), (w * .36, .04), (0, .08)], .02, (0, t * .07, z), FRONT, edge=.004)
                    for j in range(4):
                        nail((.18 + .36 * j, t * .082, z), (0, t, 0), .05, "gold")


def make():
    for k in range(12):
        pier(k)
    for k in range(12):
        place, turn = facet(k)
        with placed(place, turn):
            if k == 3:
                door()
                cz = 9.2
                plate("glass_blue", circle(.95, 32, (0, cz)), .02, (0, .008, 0), FRONT, edge=0)
                ring("stone_cut", 0, cz, 1.02, .11)
                for i in range(12):
                    a = pi / 6 * i
                    beam("gold", (.3 * math.cos(a), .02, cz + .3 * math.sin(a)), (.98 * math.cos(a), .02, cz + .98 * math.sin(a)), .035, .06, edge=0)
                emblem(2, 0, cz, .07)
            else:
                arch(k)
                window(k)
            # eave: frieze with a toothed band, the cornice
            box("stone_cut", (SIDE_ - .5, .34, .36), (0, -.02, 10.74), edge=.015)
            box("bronze", (SIDE_ - .2, .46, .07), (0, .02, 10.52), edge=.008)
            box("stone_cut", (SIDE_ + .1, .60, .14), (0, .08, 10.99), edge=.02)
            for i in range(12):
                box("gold", (.14, .05, .14), ((i - 5.5) * (SIDE_ - .9) / 12, .165, 10.74), turned(0, pi / 4, 0), edge=.012)
            # plinth of the open sides
            if k not in (3, 7, 8, 10, 11, 5):
                box("stone_cut", (SIDE_ - 1.0, .46, .16), (0, 0, .08), edge=.02)
    light()


SOOT = []
