"""The mill's four tiers: a second pair of stones and a sack hoist; a grain lift by air; a bolting sifter with
its knocker bells; gilt, enamel and glass. Tower walls x -1.35..1.15, y .45..3.25; belts x +-(1.7..2.35)."""
from upgrades.kit import *


def build(tier):
    great_stone()
    geared(tier)
    if tier >= 2:
        pumped()
        tall_cyclone()
    if tier >= 3:
        striking()
        great_bells()
    if tier >= 4:
        gilded()


def geared(tier):
    # second pair of stones on an iron-bracketed loft off the east wall, above the belt
    x, y = 2.1, 2.25
    for yy in (y - .7, y + .7):
        beam("steel", (1.12, yy, 2.55), (2.8, yy, 2.55), .1, .12)
        beam("steel", (1.14, yy, 1.75), (2.62, yy, 2.5), .08)
    box("oak", (1.55, 1.55, .08), (2.05, y, 2.65))
    plinth(x, y, .95, .95, .34, 2.69)
    for z, r in ((3.14, .6), (3.4, .57)):
        lathe("stone_cut", [(0, -.11), (r, -.11), (r, .11), (0, .11)], (x, y, z), sides=40, edge=.015)
        ring("iron_forged", (x, y, z), r + .012, .028)
    rod("steel", (x, y, 3.5), (x, y, 4.42), .045)
    wheel((x, y, 4.0), .36, turn=None)
    wheel((x - .42, y, 4.2), .2)
    rod("steel", (1.12, y, 4.2), (x - .34, y, 4.2), .04)
    for dx in (-.5, .5):          # hopper frame
        for dy in (-.55, .55):
            rod("iron_forged", (x + dx, y + dy, 2.69), (x + dx, y + dy, 4.45), .025)
    for q in (-.55, .55):
        beam("iron_forged", (x - .5, y + q, 4.45), (x + .5, y + q, 4.45), .05)
    lathe("oak_dark", [(.09, -.05), (.15, -.05), (.52, .55), (.46, .55), (.09, .03)], (x, y, 4.45), sides=4, edge=.008, start=pi / 4, end=2 * pi + pi / 4)
    # sack hoist: jib off the west wall, winch wheel, chain and sack above the belt
    y = 1.6
    beam("steel", (-1.1, y, 4.75), (-2.75, y, 4.75), .12, .14)
    beam("steel", (-1.1, y, 3.85), (-2.45, y, 4.7), .08)
    wheel((-2.65, y, 4.56), .2, .09)
    wheel((-1.55, y - .14, 4.3), .34, .06)
    rod("steel", (-1.1, y - .14, 4.3), (-1.55, y - .14, 4.3), .04)
    chain_line((-2.65, y, 4.4), (-2.65, y, 3.0))
    ring("iron_forged", (-2.65, y, 2.92), .08, .018, X90)
    lathe("linen", [(0, 0), (.25, .03), (.3, .25), (.25, .5), (.08, .65), (.11, .76), (0, .76)], (-2.65, y, 2.1), sides=20)
    ring("rope", (-2.65, y, 2.75), .09, .02)


def pumped():
    # air pump in the north-west corner, riser to a cyclone high on the west wall
    x, y = -2.9, 2.85
    plinth(x, y, .85, .85, .55)
    vessel(x, y, .55, .34, 1.25)
    rod("steel", (x, y, 1.8), (x, y, 2.35), .05)
    beam("iron_forged", (x, y, 2.35), (-1.1, y, 2.55), .09, .12)
    ball("brass", (x, y, 2.35), .09)
    pipe([(x - .3, y, .8), (x - .4, y, .8), (x - .4, y, 5.35), (-1.9, y, 5.35), (-1.9, 2.4, 5.1)], .09)
    for z in (2.6, 3.9):
        valve((x - .4, y - .16, z), .15)
    lathe("copper", [(0, -.75), (.1, -.7), (.34, -.15), (.34, .35), (.2, .48), (0, .48)], (-1.85, 2.4, 4.65), sides=28)
    pipe([(-1.85, 2.4, 3.95), (-1.85, 2.4, 3.55), (-1.1, 2.4, 3.3)], .08)
    beam("iron_forged", (-1.1, 2.4, 4.6), (-1.6, 2.4, 4.6), .07)
    # a bronze blast pipe up the east side to the hopper floor
    pipe([(2.78, 1.45, 2.72), (2.78, 1.45, 4.9), (1.12, 1.45, 4.9)], .09)
    for z in (3.3, 4.2):
        valve((2.78, 1.27, z), .17)
    # spout from the loft stones to the north-east, with a gate valve
    pipe([(2.45, 2.55, 3.0), (2.95, 2.75, 2.6), (2.95, 2.75, 1.95)], .1)
    valve((2.95, 2.57, 2.25), .14)


def striking():
    # bolting sifter: a sloped linen drum in a brass frame in the north-east corner
    x = 2.95
    a, b = V((x, 1.15, 1.45)), V((x, 3.05, 1.9))
    turn = towards(b - a)
    long = (b - a).length
    lathe("linen", [(0, 0), (.36, 0), (.36, long), (0, long)], a, turn, sides=8)
    for q in (0, .33, .66, 1):
        ring("brass", a.lerp(b, q), .375, .03, turn)
    for i in range(8):
        d = turn @ V((math.cos(pi / 4 * i) * .375, math.sin(pi / 4 * i) * .375, 0))
        rod("brass", a + d, b + d, .014)
    rod("steel", a - (b - a) * .08, b + (b - a) * .08, .035)
    for p in (a - (b - a) * .06, b + (b - a) * .06):
        for dx in (-.32, .32):
            beam("oak_dark", (x + dx, p.y, .05), (p.x, p.y, p.z), .08)
    box("oak", (.6, 2.3, .06), (x, 2.1, .62))
    wheel((x, .9, 1.4), .24, turn=X90, surface="brass")
    # knocker bell over the loft hopper
    pipe([(1.12, 2.25, 5.05), (2.1, 2.25, 5.35), (2.1, 1.65, 5.35)], .035, "brass")
    bell(2.1, 1.65, 5.32, .2)
    striker((2.1, 2.05, 5.0), (2.1, 1.86, 5.02))
    # watch bell on a bracket at the front west corner
    beam("brass", (-1.1, .74, 4.95), (-1.95, .3, 4.95), .06)
    beam("brass", (-1.12, .74, 4.45), (-1.8, .37, 4.9), .04)
    bell(-1.9, .32, 4.9, .23)
    striker((-1.4, .25, 4.35), (-1.68, .28, 4.52))


def great_stone():
    # Geared: a huge pale millstone in an iron cradle as the gable sign, high on the front roof
    c = V((.68, .42, 5.97))
    turn = X90
    lathe("stone_cut", [(.14, -.11), (.68, -.11), (.72, -.05), (.72, .05), (.68, .11), (.14, .11), (.14, -.11)], c, turn, sides=40)
    ring("iron_forged", c, .74, .05, X90)
    for i in range(6):
        a = pi / 3 * i
        rod("iron_forged", c + V((0, -.12, 0)), c + V((math.cos(a) * .72, -.12, math.sin(a) * .72)), .035)
    ball("iron_cast", c + V((0, -.1, 0)), .17)
    for x in (.25, 1.1):
        beam("oak_dark", (x, .5, 5.2), (x, .9, 5.45), .14)
        beam("oak_dark", (x, .9, 5.35), (x, 1.25, 6.0), .14)
        beam("steel", (x, .5, 5.2), (x, .5, 5.5), .1)


def tall_cyclone():
    # Pumped: a great copper cyclone and its fat pipe, standing high beside the roof
    x, y = -2.45, 2.55
    lathe("copper", [(0, 0), (.16, .02), (.75, 1.05), (.75, 2.15), (.5, 2.45), (0, 2.5)], (x, y, 4.3), sides=32)
    for z in (5.35, 6.4):
        ring("brass", (x, y, z), .765, .06)
    pipe([(x, y, 6.75), (x, y, 7.55), (-.9, y, 7.55), (-.9, y, 6.2)], .2, "copper")
    for z in (4.75, 6.0):
        beam("iron_forged", (-1.1, y, z), (x + .2, y, z), .1)


def great_bells():
    # Striking: two big bells on jibs that stand out from the front corners
    for s in (-1, 1):
        x = s * 2.55
        beam("oak_dark", (s * 1.2, .65, 6.05), (x + s * .2, .25, 6.05), .16)
        beam("oak_dark", (s * 1.25, .65, 5.0), (x, .28, 6.0), .11)
        rod("iron_forged", (x, .28, 5.8), (x, .28, 6.05), .05)
        bell(x, .28, 5.85, .5)


def gilded():
    # enamel on all four sides of the roof, gilt edges, lit windows and the flour master's star
    for k in range(4):
        turn = turned(0, 0, k * pi / 2)
        mid = V((0, 1.85, 0))
        quad = [mid + turn @ V(p) for p in ((-1.27, -1.27, 5.38), (1.27, -1.27, 5.38), (.52, -.52, 6.45), (-.52, -.52, 6.45))]
        panel(quad, .0, .15, .09, 0)
        if k:
            window(mid + turn @ V((0, -1.14, 5.88)), .5, .85, turn @ X90)
    sunburst((0, 1.22, 7.12), .8, rays=8, lens=.32)
    rod("brass", (0, 1.22, 6.2), (0, 1.22, 7.1), .08)
    # blue enamel and gilt round the loft stones
    x, y = 2.1, 2.25
    lathe(BLUE, [(.62, -.09), (.66, -.09), (.66, .09), (.62, .09)], (x, y, 3.14), sides=40, edge=.006)
    for z in (3.04, 3.24):
        ring("brass", (x, y, z), .665, .025)
    for i in range(8):
        a = pi / 4 * i
        ball("brass", (x + math.cos(a) * .68, y + math.sin(a) * .68, 3.14), .04)
    glow(x, y - .76, 2.95, .13)
    # a sample glass on the sifter
    glow(2.95, 1.0, 1.95, .14)
    rod("brass", (2.95, 1.0, 1.4), (2.95, 1.0, 1.8), .025)
