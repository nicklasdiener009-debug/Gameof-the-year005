"""Rough concept, Charcoal Clamp, 8 x 8, 6 high: a turf dome kiln in a stone ring, ringed vents, a hoist. No drive shaft."""
from kit import *

SOOT = [((0, 0, 4.6), 2.2, .9), ((0, -3.1, 1.6), 1.3, .7)]
R = 2.9


def dome(z):
    """Radius of the turf dome at height z."""
    return R * math.sqrt(max(0, 1 - ((z - .9) / 3.5) ** 2))


def make():
    round_wall("stone_cut", lambda t: (3.08 - .08 * t, .95 * t), 4, 34, deep=.35, edge=.012,
               leave=lambda a, z: abs((a % (2 * pi)) - 1.5 * pi) < .27 or abs((a % (2 * pi)) - .5 * pi) < .2)
    gap = .23       # half angle of the passages through the dome at both mouths
    for a in (-pi / 2, pi / 2):
        lathe("earth", [(dome(.9 + .15 * i) - .02, .9 + .15 * i) for i in range(9)], sides=36, start=a + gap, end=a + pi - gap)
    lathe("earth", [(dome(2.1 + .15 * i) - .02, 2.1 + .15 * i) for i in range(13)] + [(.62, 4.12), (0, 4.12)], sides=72)
    lathe("earth", [(2.7, 0), (2.7, .9)], sides=72)
    # turf sods laid in courses
    for c in range(9):
        z0, z1 = .95 + c * .33, .95 + c * .33 + .29
        n = max(10, int(2 * pi * dome(z0) / .55))
        for i in range(n):
            a = 2 * pi * (i + .5 * (c % 2)) / n
            if z0 < 2.0 and abs(math.cos(a)) * dome(z0) < .65:
                continue
            sweep("earth", [(dome(z) * math.cos(a), dome(z) * math.sin(a), z) for z in (z0, (z0 + z1) / 2, z1)],
                  rect(2 * pi * dome((z0 + z1) / 2) / n * .86, .09), edge=.025)
    for z in (1.55, 2.65, 3.55):      # iron hoops with rings of vents
        r = dome(z) + .09
        if z < 2:
            for a in (-pi / 2, pi / 2):
                sweep("iron_forged", [(r * math.cos(t), r * math.sin(t), z) for t in (a + .23 + (pi - .46) * i / 36 for i in range(37))], rect(.04, .1), edge=.006)
        else:
            sweep("iron_forged", [(r * math.cos(t), r * math.sin(t), z) for t in (2 * pi * i / 72 for i in range(72))], rect(.04, .1), closed=True, edge=.006)
        n = 12 if z < 3 else 8
        for i in range(n):
            a = 2 * pi * (i + .5) / n
            if z < 2 and abs(math.cos(a)) < .3:
                continue
            d = V((math.cos(a), math.sin(a), (z - .9) * .28)).normalized()
            p = V((r * math.cos(a), r * math.sin(a), z))
            tube("iron_forged", p - d * .2, p + d * .2, .14, .09)
            rod("fire" if z < 2 else "iron_forged", p, p + d * .1, .088)
            if z >= 2:
                lathe("iron_forged", [(0, 0), (.15, 0), (.03, .08), (0, .09)], p + d * .3 + V((0, 0, .06)), towards(d, 0), sides=16)
    # crown: iron collar, a lid hung open and a low smoke crown
    tube("iron_forged", (0, 0, 4.0), (0, 0, 4.4), .72, .62, sides=48)
    lathe("fire", [(0, 4.16), (.6, 4.14)])
    for i in range(8):
        a = 2 * pi * i / 8
        sweep("iron_forged", [(.68 * math.cos(a), .68 * math.sin(a), 4.35), (.72 * math.cos(a), .72 * math.sin(a), 4.7), (.5 * math.cos(a), .5 * math.sin(a), 4.85)], .025)
        rod("iron_forged", (.68 * math.cos(a), .68 * math.sin(a), 4.4), (.82 * math.cos(a), .82 * math.sin(a), 4.62), .018)
    mark("smoke_1", (0, 0, 4.8))
    # the mouths, south and north
    for s, spring, wide in ((-1, 1.45, 1.05), (1, 1.5, .8)):
        with placed((0, s * 3.0, 0), turned(0, 0, 0 if s < 0 else pi)):
            for x in (-wide / 2 - .14, wide / 2 + .14):
                for k in range(5):
                    box("stone_cut", (.28, .7, spring / 5 - .008), (x, .25, spring / 5 * (k + .5)), edge=.015)
            pointed_stones("stone_cut", wide, spring, .28, .7, (0, .25, 0), stones=6, edge=.012)
            plate("fire", rect(wide, .7), .05, (0, .5, .57), X90)
        for k in range(5):
            rod("iron_forged", (-wide / 2, s * (3.05 + .2 * k), .9), (wide / 2, s * (3.05 + .2 * k), .9), .06)
        for x in (-wide / 2, wide / 2):
            beam("oak_dark", (x, s * 2.9, .82), (x, s * 4.0, .82), .08, .14)
            beam("oak_dark", (x, s * 3.85, 0), (x, s * 3.85, .8), .12)
    # the hoist: a mast west of the dome, a long jib over the crown, a windlass with a hand wheel
    mx, my = -3.55, -.6
    box("stone_cut", (.7, .7, .3), (mx, my, .15), edge=.03)
    beam("oak", (mx, my, .3), (mx, my, 5.75), .26, edge=.02)
    for p in ((mx + .1, my + 1.5, 0), (mx - .4, my, 0)):
        beam("oak", p, (mx, my, 3.4), .14)
    beam("oak", (mx - .35, my * 1.1, 5.55), (.1, 0, 5.75), .18, .22)
    beam("oak", (mx, my, 4.4), (-1.7, -.29, 5.6), .12)
    for x in (-.07, .07):      # cheeks of the sheave under the jib
        box("iron_forged", (.03, .12, .3), (x + .0, -.17 if x < 0 else .17, 5.55))
    rod("iron_forged", (0, -.22, 5.5), (0, .22, 5.5), .025)
    with moving("sheave", (0, 0, 5.5), swing="y", amount=42, ratio=1):
        tube("iron_forged", (0, -.05, 0), (0, .05, 0), .17, .12)
        tube("iron_forged", (0, -.07, 0), (0, .07, 0), .06, .027)
        for a in range(4):
            rod("iron_forged", (.05 * math.cos(a * pi / 2), 0, .05 * math.sin(a * pi / 2)), (.13 * math.cos(a * pi / 2), 0, .13 * math.sin(a * pi / 2)), .016)
    # the lid on its chain goes up and down as the windlass is wound
    with moving("chain", (0, 0, 5.32), stretch="z", amount=-.12, length=.14, ratio=1, phase=0):
        chain("iron_forged", (0, 0, 0), (0, 0, -.14), .08, .012)
    with moving("lid", (0, 0, 4.7), slide="z", amount=.12, ratio=1, phase=0):
        tube("iron_forged", (0, 0, 0), (0, 0, .3), .34, .3, sides=24)
        for a in range(4):
            rod("iron_forged", (.32 * math.cos(a * pi / 2), .32 * math.sin(a * pi / 2), .28), (0, 0, .48), .012)
    rod("rope", (0, 0, 5.69), (mx + .28, my, 1.75), .022)
    for y in (-.95, .52):      # bearing frames of the windlass
        for x in (.14, .42):
            beam("oak", (mx + x, my + y, 0), (mx + .28, my + y, 1.56), .1)
        box("oak", (.16, .12, .12), (mx + .28, my + y, 1.6), edge=.015)
    with moving("windlass", (mx + .28, my, 1.6), swing="x", amount=62, ratio=1):
        rod("oak_dark", (0, -.4, 0), (0, .4, 0), .11)
        rod("iron_forged", (0, -1.1, 0), (0, .62, 0), .035)
        gear("iron_forged", 24, .022, .05, (0, -.5, 0), X90, spokes=6)
        sweep("oak_dark", [(.34 * math.cos(t), -1.02, .34 * math.sin(t)) for t in (2 * pi * i / 32 for i in range(32))], .04, closed=True)
        for i in range(8):
            t = 2 * pi * i / 8
            rod("oak_dark", (0, -1.02, 0), (.42 * math.cos(t), -1.02, .42 * math.sin(t)), .025)
    # billets waiting, under the east side
    for row, n in enumerate((7, 6, 5)):
        for i in range(n):
            y, z = -1.2 + .24 * i + .12 * row, .12 + .2 * row
            rod("bark", (3.15, y - .6, z), (3.95, y - .6 + dice().uniform(-.04, .04), z), .11, sides=10)
    mark("fire_1", (0, -2.6, 1.4))
