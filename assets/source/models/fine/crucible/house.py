"""Two brick chimneys with their bridge, the slate roof over the lift, the key part, the floor's kerbs and flues."""
from hearth import frame
from workshops.shared import *
from parts.shared import many
from crucible.slim import slim

CY = 3.45
SOOT = [((-1.55, CY, 11.4), 1.3, 1.0), ((1.55, CY, 11.4), 1.3, 1.0)]


def chimney(x):
    high = 11.35
    for k, (z0, z1, w) in enumerate(((.55, 3.4, .92), (3.4, 6.4, .80), (6.4, 9.2, .72), (9.2, high, .66))):
        courses = int((z1 - z0) / .095)
        h = (z1 - z0) / courses
        long, short = [], []
        for c in range(courses):
            z = z0 + h * (c + .5)
            off = w / 6 if c % 2 else -w / 6
            for side in range(4):
                r = turned(0, 0, side * pi / 2)
                t = at((x, CY, z)) @ r
                a = -w / 2
                cuts = [a, -w / 6 + off, w / 6 + off, w / 2 - .11]
                for i, (p, q) in enumerate(zip(cuts, cuts[1:])):
                    q_ = q - .008
                    if q_ - p > .04:
                        long.append(t @ at(((p + q_) / 2, -w / 2 + .055, 0)) @ Matrix.Diagonal(((q_ - p), 1, 1, 1)))
        many(lambda: box("brick_fire", (1.0, .11, h - .009), (0, 0, 0), edge=0), long)
        box("brick_fire", (w - .10, w - .10, z1 - z0), (x, CY, (z0 + z1) / 2), edge=0)
        box("stone_cut", (w + .10, w + .10, .10), (x, CY, z1), edge=.02)
    for i, (z, w) in enumerate(((.0, 1.15), (.28, 1.04))):
        box("stone_cut", (w, w, .28 if i == 0 else .26), (x, CY, z + .14), edge=.025)
    box("stone_cut", (.86, .86, .14), (x, CY, high + .16), edge=.03)
    tube("iron_forged", (x, CY, high + .20), (x, CY, high + .45), .22, .18, 16)
    lathe("iron_forged", [(.32, high + .55), (.02, high + .64)], (x, CY, 0), sides=16)
    for a in range(4):
        t = a * pi / 2 + pi / 4
        rod("iron_forged", (x + .2 * math.cos(t), CY + .2 * math.sin(t), high + .42), (x + .2 * math.cos(t), CY + .2 * math.sin(t), high + .58), .012, 6, edge=0)
    for z in (2.2, 4.9, 7.0, 10.3):
        w = .92 if z < 3.4 else .80 if z < 6.4 else .72 if z < 9.2 else .66
        for s in (-1, 1):
            box("iron_forged", (w + .03, .02, .06), (x, CY + s * (w / 2 + .008), z), edge=0)
            box("iron_forged", (.02, w + .03, .06), (x + s * (w / 2 + .008), CY, z), edge=0)


def bridge():
    wide, spring, band_ = 2.36, 6.9, .28
    pointed_stones("stone_cut", wide, spring, band_, .46, (0, CY, 0), sharp=.78, stones=9)
    top = tip(wide, spring, .78) + band_
    for i in range(9):
        x = -1.35 + .30 * (i + .5)
        box("stone_cut", (.29, .56, .16), (x, CY, top + .08), edge=.02)
    for i in range(7):
        x = -1.05 + .35 * i
        rod("iron_forged", (x, CY - .24, top + .16), (x, CY - .24, top + .55), .016, 8, edge=0)
    beam("iron_forged", (-1.2, CY - .24, top + .55), (1.2, CY - .24, top + .55), .05, .03)


def flues():
    """Low covered brick ducts from the pit back to the chimneys."""
    for s in (-1, 1):
        for a, b in (((s * .62, -.62), (s * 1.36, .1)), ((s * 1.36, .1), (s * 1.36, 2.9))):
            a, b = V((*a, .14)), V((*b, .14))
            beam("brick_fire", a, b, .26, .26, edge=.02)
            n = max(1, int((b - a).length / .26))
            for i in range(n):
                beam("stone_cut", a.lerp(b, i / n + .008) + V((0, 0, .16)), a.lerp(b, (i + 1) / n - .008) + V((0, 0, .16)), .34, .06, edge=.012)


def roof():
    xs, ys = (2.55, 5.28), (-4.55, -.62)
    eave, ridge, mid = 6.85, 8.45, (xs[0] + xs[1]) / 2
    for x in xs:
        for y in ys:
            box("stone_cut", (.34, .34, .22), (x, y, .11), edge=.025)
            hewn_beam_ = beam("oak", (x, y, .22), (x, y, eave), .18, .18, edge=.014)
            for s in (1 if y == ys[0] else -1,):
                forged([(x, y, eave - .85), (x, y + s * .25, eave - .35), (x, y + s * .75, eave - .08)], (1, 0, 0), .07, .05, )
        beam("oak", (x, ys[0] - .2, eave), (x, ys[1] + .2, eave), .16, .18, edge=.012)
    for y in (ys[0], (ys[0] + ys[1]) / 2, ys[1]):
        beam("oak", (xs[0] - .1, y, eave + .08), (xs[1] + .1, y, eave + .08), .12, .14, edge=.01)
        for x in xs:
            beam("oak", (x + (-.12 if x == xs[0] else .12), y, eave + .06), (mid, y, ridge), .10, .12, edge=.01)
        beam("oak", (mid, y, eave + .1), (mid, y, ridge), .09, .09, edge=.008)
    beam("oak", (mid, ys[0] - .3, ridge), (mid, ys[1] + .3, ridge), .10, .14, edge=.01)
    # slates, course by course
    half = mid - xs[0] + .17
    rise = ridge - eave - .02
    slope = math.hypot(half, rise)
    rows = 13
    d = dice()
    for s in (-1, 1):
        pitch = math.atan2(rise, half)
        for r in range(rows):
            f = (r + .5) / rows
            x = mid + s * half * (1 - f)
            z = eave + .12 + rise * f
            places = []
            n = 19
            w = (ys[1] - ys[0] + .6) / n
            for i in range(n - r % 2):
                y = ys[0] - .3 + w * (i + .5 + .5 * (r % 2))
                places.append(at((x, y, z + d.uniform(-.004, .004)), turned(0, s * (pitch - .07), d.uniform(-.015, .015))))
            many(lambda: plate("slate", [(-slope / rows * .9, -w * .48), (slope / rows * .55, -w * .48), (slope / rows * .9, 0), (slope / rows * .55, w * .48), (-slope / rows * .9, w * .48)][::1], .016, edge=0), places)
    many(lambda: lathe("iron_forged", [(.055, -.17), (.055, .17)], turn=X90, sides=8), [(mid, ys[0] - .2 + .34 * i, ridge + .15) for i in range(13)])
    for y in (ys[0] - .32, ys[1] + .32):
        lathe("iron_forged", [(0, 0), (.03, .02), (.012, .09), (.028, .17), (.008, .3), (0, .55)], (mid, y, ridge + .12), sides=8)


def make():
    for x in (-1.55, 1.55):
        chimney(x)
    bridge()
    flues()
    roof()
    heart((2.55, -4.64, frame.KEY[2]), pi / 2)
    slim()
