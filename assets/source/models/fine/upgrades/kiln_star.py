"""Kiln at Star: a second flue stack with a damper, bellows that feed the fire, a hot-blast ring, firing bells
under the eave, gilt ribs, a pyrometer dial. Round body r about 1.8..2.1, eave r 2.75 at z 3.5."""
from upgrades.kit import *

# (r, z) on the roof's hips, measured; eave to chimney
HIPS = {0: [3.564, 3.704, 3.839, 4.014, 4.214, 4.463, 4.782, 5.076, 5.423, 5.796], 30: [3.634, 3.796, 3.948, 4.131, 4.365, 4.651, 4.991, 5.34, 5.75, 5.83], 60: [3.685, 3.859, 4.028, 4.241, 4.498, 4.803, 5.173, 5.521, 5.821, 5.876], 90: [3.674, 3.868, 4.058, 4.271, 4.531, 4.847, 5.204, 5.584, 5.828, 5.905], 120: [3.687, 3.861, 4.029, 4.241, 4.503, 4.807, 5.173, 5.519, 5.821, 5.876], 150: [3.635, 3.795, 3.947, 4.133, 4.364, 4.65, 4.993, 5.34, 5.75, 5.83], 180: [3.56, 3.706, 3.842, 4.013, 4.215, 4.462, 4.785, 5.076, 5.423, 5.796], 210: [3.416, 3.631, 3.755, 3.903, 4.313, 4.313, 4.588, 4.819, 5.09, 5.575], 240: [None, 3.585, 3.693, 3.827, 4.005, 4.196, 4.445, 4.661, 4.913, 5.272], 270: [None, 3.575, 3.669, 3.81, 3.966, 4.228, 4.475, 4.692, 4.853, 5.18], 300: [None, 3.587, 3.694, 3.83, 4.006, 4.2, 4.445, 4.663, 4.913, 5.281], 330: [3.416, 3.634, 3.752, 3.9, 4.313, 4.313, 4.572, 4.818, 5.091, 5.575]}
RADII = (2.45, 2.2, 2.0, 1.8, 1.6, 1.4, 1.2, 1.05, .9, .72)


def spot(deg, r, z):
    return V((math.cos(rad(deg)) * r, math.sin(rad(deg)) * r, z))


def make():
    # Geared: second flue stack at the north-east, brick, iron banded, with a sliding damper
    x = y = 2.32
    plinth(x, y, .8, .8, .5)
    box("brick_laid", (.56, .56, 6.3), (x, y, 3.65), edge=.01)
    for z in (1.4, 2.6, 3.8, 5.0, 6.2):
        box("iron_forged", (.61, .61, .07), (x, y, z), edge=.006)
    box("stone_cut", (.72, .72, .16), (x, y, 6.88), edge=.02)
    box("steel", (.95, .4, .05), (x - .12, y, 7.02), edge=.006)          # damper plate, drawn half open
    box("stone_cut", (.66, .66, .12), (x, y, 7.1), edge=.02)
    lathe("iron_forged", [(.2, 0), (.24, 0), (.24, .5), (.2, .5)], (x, y, 7.16), sides=20)
    lathe("iron_forged", [(0, .78), (.34, .6), (.3, .57), (0, .7)], (x, y, 7.16), sides=20)
    for dx in (-.19, .19):
        rod("iron_forged", (x + dx, y, 7.6), (x + dx, y, 7.82), .02)
    chain_line((x - .55, y, 7.0), (x - .55, y, 4.4))
    lathe("iron_cast", [(0, -.14), (.09, -.12), (.09, .06), (0, .08)], (x - .55, y, 4.3), sides=12)
    pipe([(x - .2, y - .2, 1.6), (1.4, 1.4, 1.6)], .24, "brick_laid", False)
    ring("iron_forged", (1.7, 1.7, 1.6), .25, .03, turned(rad(90), 0, rad(135)))
    # and dampers on the tall chimney: an iron collar with two weighted levers
    ring("iron_forged", (0, 0, 7.05), .36, .06)
    for s in (-1, 1):
        rod("steel", (s * .3, 0, 7.05), (s * 1.0, 0, 7.05), .03)
        ball("iron_cast", (s * 1.0, 0, 7.05), .11)
        chain_line((s * .78, 0, 7.0), (s * .78, 0, 5.95))
    # Pumped: a pair of bellows at the north-west, and a bronze blast ring round the body
    for i, (bx, by) in enumerate(((-2.55, 1.75), (-1.95, 2.45))):
        aim = V((-bx, -by, 0)).normalized()
        turn = turned(0, 0, math.atan2(aim.y, aim.x))
        high = (.62, .9)[i]
        box("oak_dark", (.7, .52, .12), (bx, by, .3), turn)
        for dx in (-.25, .25):
            for dy in (-.18, .18):
                rod("iron_forged", V((bx, by, 0)) + turn @ V((dx, dy, .03)), V((bx, by, 0)) + turn @ V((dx, dy, .28)), .03)
        n = 5
        for k in range(n):
            box("leather", (.62 - .08 * (k % 2), .46 - .08 * (k % 2), (high - .36) / n + .01), (bx, by, .36 + (k + .5) * (high - .36) / n), turn, edge=.015)
        box("oak", (.7, .52, .09), (bx, by, high + .04), turn)
        pipe([V((bx, by, .42)) + aim * .3, V((bx, by, .42)) + aim * .72, V((bx, by, .42)) + aim * 1.15], .09)
        rod("steel", (bx, by, high), (bx, by, 1.4), .035)
    beam("iron_forged", (-2.55, 1.75, 1.42), (-1.95, 2.45, 1.42), .08, .1)
    rod("iron_forged", (-2.25, 2.1, 1.42), (-2.25, 2.1, 0.03), .05)
    path = [spot(a, 2.28, 3.14) for a in range(0, 361, 30)]
    pipe(path, .065, flange=False)
    for a in range(30, 360, 60):
        pipe([spot(a, 2.28, 3.14), spot(a, 1.8, 3.14)], .045)
    for a in (210, 330):
        valve(spot(a, 2.42, 3.14), .12, turned(rad(90), 0, rad(a + 90)))
    pipe([(-2.55, 1.75, .42), (-2.55, 1.75 - .42, .42)], .05)
    # Striking: a ring of firing bells under the eave, with one hammer
    for a in range(225, 316, 18):
        p = spot(a, 2.55, 3.36)
        rod("iron_forged", p, p + V((0, 0, .14)), .016)
        bell(p.x, p.y, p.z, .1 + .015 * ((a - 225) // 18 % 3))
    pipe([spot(a, 2.55, 3.45) for a in range(220, 321, 20)], .022, "brass")
    for a in (220, 320):
        pipe([spot(a, 2.55, 3.45), spot(a, 2.0, 3.45)], .022, "brass")
    striker(spot(207, 2.4, 3.0), spot(216, 2.55, 3.18))
    rod("iron_forged", spot(207, 2.4, 3.0), spot(207, 2.0, 3.0), .03)
    # Star: gilt ribs and a gilt crown of sparks on the chimney, spy glasses, the pyrometer
    for a in range(0, 360, 30):
        pts = [spot(a, r, z + .01) for r, z in zip(RADII, HIPS[a]) if z]
        for p, q in zip(pts, pts[1:]):
            rod("brass", p, q, .028, sides=10)
        glow(*(pts[0] + V((0, 0, .06))), .065)
    ring("brass", (0, 0, 8.05), .34, .04)
    for a in range(0, 360, 45):
        star("brass", spot(a, .42, 8.08), .09, .02, 4, .3, turned(rad(90), 0, rad(a + 90)))
    for a in (240, 300):
        glow(*spot(a, 2.36, 3.14), .12)
    rod("brass", (0, -1.7, 2.82), (0, -2.45, 2.82), .05)
    dial(0, -2.5, 2.82, .32)
    # enamel sectors on every other side of the roof, lit roof windows, and a gilt flame crown round the chimney
    def side(a, i):
        return spot(a, RADII[i], HIPS[a][i])

    for a in range(0, 360, 60):
        b = (a + 30) % 360
        for i, j in ((1, 3), (3, 5), (5, 7)):
            if HIPS[a][i] and HIPS[b][i]:
                panel([side(a, i), side(b, i), side(b, j), side(a, j)], -.14, .12, .06, 0)
    for a in (195, 255, 315):
        p = spot(a, 1.98, 4.1)
        turn = turned(0, 0, rad(a + 90)) @ turned(rad(52))
        window(p, .42, .75, turn)
    for i in range(12):
        a = 30 * i
        tall = i % 2 == 0
        p, q, t = spot(a, .34, 7.95), spot(a, .72, 8.3), spot(a, .9 if tall else .8, 8.92 if tall else 8.55)
        beam("brass", p, q, .15, .07)
        beam("brass", q, t, .11, .06)
        ball(GLASS, t, .075 if tall else .06, 12)
    ring("brass", (0, 0, 7.95), .4, .09)
    ring("brass", spot(0, 0, 8.3), .72, .045)
