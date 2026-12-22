"""Grand workshop at Star: a travelling crane over an assembly stand with a gilt armillary half built, air receivers
and mains for the benches, a carillon in each side gable, gilt ridge crests. Posts x +-5.8 (y -6.8, -.2, 2.6);
line shaft along y at x 0, z 4.4; side gables x +-7.3, roof z = 8.46 at their ridge."""
from upgrades.kit import *


def make():
    # Geared: crane rails on the post lines, a bridge above the line shaft, trolley and hook east of it
    y = -3.0
    for x in (-5.6, 5.6):
        beam("steel", (x, -6.75, 5.45), (x, 2.6, 5.45), .16, .2)
        for py in (-6.75, -.2, 2.6):
            beam("iron_forged", (x + math.copysign(.2, x), py, 4.7), (x, py, 5.4), .1)
    for dy in (-.28, .28):
        beam("steel", (-5.6, y + dy, 5.72), (5.6, y + dy, 5.72), .14, .26)
    for x in (-5.6, 5.6):
        box("iron_cast", (.3, .95, .16), (x, y, 5.6))
        for dy in (-.32, .32):
            wheel((x, y + dy, 5.66), .13, .2, turn=Y90)
    tx = 1.7
    box("iron_cast", (.7, .8, .22), (tx, y, 5.96), edge=.03)
    wheel((tx, y - .1, 6.35), .34, .08)
    rod("steel", (tx, y - .1, 6.0), (tx, y - .1, 6.35), .05)
    chain_line((tx, y, 5.85), (tx, y, 3.5))
    ring("iron_forged", (tx, y, 3.4), .12, .03, X90)
    for dx in (-.55, .55):
        chain_line((tx, y, 3.3), (tx + dx, y, 2.83))
    # the assembly stand: a brick bed, and on it the gilt armillary half put together
    plinth(tx, y, 1.9, 1.9, .65)
    box("iron_cast", (1.5, 1.5, .14), (tx, y, .72), edge=.02)
    rod("brass", (tx, y, .75), (tx, y, 2.8), .07)
    c = (tx, y, 1.95)
    ring("brass", c, .88, .045, X90)
    ring("brass", c, .72, .035, turned(0, rad(90), 0))
    ring("brass", c, .8, .03, turned(rad(20), rad(25), 0))
    for q in (-.86, .86):
        ball("brass", (tx + q, y, 1.95), .08)
    glow(tx, y, 1.95, .26)
    wheel((tx - .72, y - .72, 1.2), .34, .07, surface="brass")
    rod("steel", (tx - .72, y - .72, .75), (tx - .72, y - .65, 1.2), .05)
    # Pumped: two air receivers lying at the back, a main along the rear and drops to the benches
    for x in (-7.2, 7.2):
        for dx in (-.9, .9):
            plinth(x + dx, 6.2, .35, 1.25, .7)
        lathe("copper", [(0, 0), (.45, .08), (.68, .3), (.68, 2.3), (.45, 2.52), (0, 2.6)], (x - 1.3, 6.2, 1.3), Y90, sides=32)
        for q in (.5, 1.3, 2.1):
            ring("bronze", (x - 1.3 + q, 6.2, 1.3), .69, .045, Y90)
        pipe([(x, 6.2, 1.95), (x, 6.2, 3.7)], .12)
        valve((x, 5.95, 2.8), .2)
    pipe([(-7.2, 6.2, 3.7), (7.2, 6.2, 3.7)], .14)
    for x in (-4.6, 4.6):
        pipe([(x, 6.2, 3.7), (x, 5.2, 3.7), (x, 5.2, 2.1)], .09)
        vessel(x, 5.2, 1.3, .27, .85, "iron_cast")
        rod("steel", (x, 5.2, .06), (x, 5.2, 1.3), .09)
        box("iron_forged", (.7, .7, .12), (x, 5.2, .06))
        valve((x, 5.05, 2.9), .14)
    # Striking: a carillon in each side gable
    for s in (-1, 1):
        x = s * 7.3
        beam("brass", (x - 1.35, -6.6, 7.05), (x + 1.35, -6.6, 7.05), .1)
        for dx in (-1.25, 1.25):
            rod("iron_forged", (x + dx, -6.6, 5.8), (x + dx, -6.6, 7.05), .04)
        for k, dx in enumerate((-.85, -.3, .25, .8)):
            r = .28 - .035 * k
            bell(x + dx, -6.6, 6.98, r)
            striker((x + dx + r + .12, -6.6, 6.35), (x + dx + r * 1.2, -6.6, 6.55), .045)
            rod("iron_forged", (x + dx + r + .12, -6.6, 6.35), (x + dx + r + .12, -6.6, 7.05), .015)
        # Star: the gilt crest and bargeboards of the side roof, a lamp at its point
        rod("brass", (x, -6.9, 8.62), (x, 6.9, 8.62), .05)
        for k in range(24):
            yy = -6.8 + k * 13.6 / 23
            rod("brass", (x, yy, 8.45), (x, yy, 8.95), .025)
            ball("brass", (x, yy, 8.97), .055, 10)
        glow(x, -6.85, 7.75, .2)
        rod("brass", (x, -6.85, 7.95), (x, -6.85, 8.55), .03)
    motif(tx, y - .97, .36, .2)
    # enamel roof panels on all three bays, heavy gilt ridges and verges, a star crown on each side ridge
    for x0, x1, eave, ridge in ((-11.0, -3.8, 5.9, 8.7), (-3.8, 3.8, 6.9, 10.0), (3.8, 11.0, 5.9, 8.7)):
        mid = (x0 + x1) / 2
        for end in (x0, x1):
            p = lambda f, y: (end + (mid - end) * f, y, eave + (ridge - eave) * f)
            for a, b in ((-6.4, -2.4), (-1.9, 2.9), (3.4, 7.4)):
                panel([p(.14, a), p(.14, b), p(.8, b), p(.8, a)], -.05, .24, .12, 1)
            if abs(mid) > 1:
                gilt((max(-10.75, min(10.75, end)), -6.95, eave + .05), (mid, -6.95, ridge - .22), .15)
        gilt((mid, -6.8, ridge - .2), (mid, 7.7, ridge - .2), .13)
    for x in (-7.4, 7.4):
        sunburst((x, -6.95, 9.15), .82, lens=.38)
        window((x, -6.95, 7.9), .65, .9)
