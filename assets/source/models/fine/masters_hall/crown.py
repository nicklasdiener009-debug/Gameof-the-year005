"""The crown: from the twelve piers the gilded ribs rise in half pointed arches to an open ring with a lantern. Low
between them stand panes of stained glass, above it is open. Outside, round the foot of the ribs, a gallery with a
railing and twelve pinnacles."""
from masters_hall.common import *

spare(globals(), FINE)

TOP_R, TOP_Z, LOW_Z = 2.2, 16.15, 11.05


def curve(s):
    """Radius and height of a rib, s from 0 at the eave to 1 at the crown ring."""
    a = s * pi / 2 * .7
    k = (1 - math.cos(a)) / (1 - math.cos(pi / 2 * .7))
    h = math.sin(a) / math.sin(pi / 2 * .7)
    return R - .1 - (R - .1 - TOP_R) * k, LOW_Z + (TOP_Z - LOW_Z) * h


def point(s, a, out=0.0, up=0.0):
    r, z = curve(s)
    return polar(r + out, a, z + up)


def band(s, wire, surface, up=0.0):
    pts = [point(s, rad(30 * k + 15), up=up) for k in range(12)]
    for i in range(12):
        beam(surface, pts[i], pts[(i + 1) % 12], wire, wire * 1.3, edge=.008)


def ribs():
    n = 20
    for k in range(12):
        a = rad(30 * k + 15)
        sweep("bronze", [point(i / n, a) for i in range(n + 1)], rect(.20, .26), edge=.008)
        sweep("gold", [point(i / n, a, up=.19) for i in range(n + 1)], .055, round_=2)
        for i in range(2, n - 1, 3):
            r, z = curve(i / n)
            turned_part("gold", [(0, 0), (.09, .08), (.03, .18), (.07, .25), (0, .38)], point(i / n, a, up=.20), sides=6)
        # a second, finer rib in the middle of each field
        b = rad(30 * k)
        sweep("gold", [point(.42 + .58 * i / 10, b) for i in range(11)], .045, round_=1)
        # the fork that joins it to the two ribs beside it
        for d in (-1, 1):
            sweep("gold", [point(.05 + .37 * i / 10, rad(30 * k + d * 15 * (1 - math.sin(pi / 2 * i / 10)))) for i in range(11)], .045, round_=1)
    band(.02, .14, "bronze")
    band(.42, .09, "gold")
    band(.74, .07, "gold")


def panes():
    """Coloured glass in the low fields, pointed at the top, leaded."""
    n = 6
    for k in range(12):
        for d, surface in ((-1, "glass_blue"), (1, "glass_blue")):
            a0, a1 = rad(30 * k + d * 14.2), rad(30 * k + d * .6)
            pts, faces = [], []
            for i in range(n + 1):
                t = i / n
                s0, s1 = .03, .40
                inner = a0 + (a1 - a0) * (t ** 2) * .9          # the forked rib cuts the field to a point
                pts += [point(s0 + (s1 - s0) * t, inner, -.02), point(s0 + (s1 - s0) * t, a1, -.02)]
            faces = [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(n)]
            finish(raw(pts, faces), "glass_red" if (k + (d > 0)) % 2 else surface, edge=0)
        for s in (.14, .27):
            beam("iron_forged", point(s, rad(30 * k - 12)), point(s, rad(30 * k + 12)), .03, .03, edge=0)


def gallery():
    out = R + .85
    for k in range(12):
        place, turn = facet(k)
        a0, a1 = rad(30 * k - 15), rad(30 * k + 15)
        q = [polar(R - .15, a0, 0), polar(out, a0, 0), polar(out, a1, 0), polar(R - .15, a1, 0)]
        plate("stone_cut", [(p.x, p.y) for p in q], .14, (0, 0, 11.14), edge=.015)
        beam("gold", polar(out + .02, a0, 11.12), polar(out + .02, a1, 11.12), .05, .09, edge=.006)
        for i in range(1, 4):                   # corbels
            with placed(place, turn):
                x = (i / 4 - .5) * SIDE_
                plate("stone_cut", [(0, 0), (0, -.55), (.18, -.5), (.34, -.3), (.62, -.16), (.66, 0)], .2, (x, .2, 11.07), turned(0, 0, pi / 2) @ X90, edge=.015)
        # railing: posts, a handrail, pointed arches
        p0, p1 = polar(out - .1, a0, 11.2), polar(out - .1, a1, 11.2)
        for h, w in ((.08, .04), (.86, .03), (1.0, .07)):
            beam("iron_forged" if h < .9 else "bronze", p0 + V((0, 0, h)), p1 + V((0, 0, h)), w, .045, edge=0)
        for i in range(9):
            p = p0.lerp(p1, i / 9)
            rod("iron_forged", p, p + V((0, 0, .86)), .022, 6, edge=0)
            d = (p1 - p0) / 9
            sweep("iron_forged", [p + d * t + V((0, 0, .5 + .34 * (1 - (2 * t - 1) ** 2) ** .8)) for t in (j / 8 for j in range(9))], rect(.02, .025), edge=0)
        turned_part("gold", [(0, 0), (.08, 0), (.08, 1.05), (.12, 1.12), (.04, 1.2), (.09, 1.32), (0, 1.55)], p0, sides=8)


def pinnacles():
    for k in range(12):
        a = rad(30 * k + 15)
        with placed(polar(R + .28, a), turned(0, 0, a)):
            box("stone_cut", (.46, .46, 1.7), (0, 0, 12.05), edge=.02)
            for i in range(4):
                with placed((0, 0, 0), turned(0, 0, pi / 2 * i)):
                    plate("bronze", [(-.28, 0), (.28, 0), (0, .55)], .06, (.235, 0, 12.75), SIDE, edge=.008)
                    plate("glass_red", arch_outline(.2, 11.5, 12.25, 1.0, 6), .02, (.236, 0, 0), SIDE, edge=0)
            turned_part("bronze", [(.3, 12.9), (.2, 13.1), (.03, 14.35)], sides=4, turn=None)
            turned_part("gold", [(0, 14.2), (.07, 14.35), (.03, 14.45), (.11, 14.58), (.02, 14.75), (0, 14.95)], sides=8)


def gables():
    """A pointed gable over every window, up into the foot of the ribs."""
    for k in range(12):
        place, turn = facet(k)
        with placed(place, turn):
            for s in (-1, 1):
                beam("bronze", (s * 1.7, .35, 11.25), (0, .35, 13.5), .13, .2, edge=.012)
                beam("gold", (s * 1.78, .35, 11.33), (0, .35, 13.66), .045, .22, edge=.006)
                for i in (1, 2, 3):
                    t = i / 4
                    turned_part("gold", [(0, 0), (.06, .06), (.02, .14), (0, .22)], (s * 1.78 * (1 - t), .35, 11.33 + 2.33 * t + .05), sides=6)
            sweep("gold", [(.42 * math.cos(2 * pi * i / 24), .35, 12.05 + .42 * math.sin(2 * pi * i / 24)) for i in range(24)], .05, closed=True, round_=1)
            for i in range(6):
                q = pi / 3 * i
                beam("bronze", (0, .35, 12.05), (.4 * math.cos(q), .35, 12.05 + .4 * math.sin(q)), .04, .05, edge=0)
            turned_part("gold", [(0, 0), (.1, .08), (.03, .2), (.1, .34), (.02, .5), (0, .7)], (0, .35, 13.55), sides=8)


def lantern():
    c = polar(0, 0)
    low = TOP_Z
    squeeze = (17.98 - low) / (17.98 - 15.6)
    with placed(c):
        def Z(z):
            return low + (z - 15.6) * squeeze
        for r, z, w in ((TOP_R, TOP_Z, .16), (TOP_R * .72, TOP_Z + .05, .07)):
            sweep("bronze", [(r * math.cos(2 * pi * i / 48), r * math.sin(2 * pi * i / 48), z) for i in range(48)], rect(w, w * 1.6), closed=True, edge=.006)
        ring_ = [(TOP_R * math.cos(2 * pi * i / 48), TOP_R * math.sin(2 * pi * i / 48), TOP_Z + .17) for i in range(48)]
        sweep("gold", ring_, .05, closed=True, round_=2)
        for k in range(12):
            a = rad(30 * k + 15)
            u = V((math.cos(a), math.sin(a), 0))
            # crown points over the ribs' ends
            turned_part("gold", [(0, 0), (.1, 0), (.06, .3), (.12, .48), (.02, .75), (0, .9)], u * TOP_R + V((0, 0, TOP_Z + .1)), sides=8)
            beam("bronze", u * 1.05 + V((0, 0, TOP_Z + .15)), u * TOP_R + V((0, 0, TOP_Z)), .07, .10, edge=.006)
            rod("gold", u * 1.0 + V((0, 0, TOP_Z + .1)), u * 1.0 + V((0, 0, Z(16.55))), .045, 8, edge=0)
            v = V((math.cos(a + pi / 6), math.sin(a + pi / 6), 0))
            sweep("gold", [u.lerp(v, t) * 1.0 + V((0, 0, Z(16.25) + .3 * (1 - abs(2 * t - 1) ** 1.6))) for t in (j / 8 for j in range(9))], .03, round_=1)
        for z in (TOP_Z + .15, Z(16.6)):
            sweep("bronze", [(1.02 * math.cos(2 * pi * i / 36), 1.02 * math.sin(2 * pi * i / 36), z) for i in range(36)], rect(.1, .12), closed=True, edge=.006)
        turned_part("bronze", [(1.2, Z(16.62)), (1.1, Z(16.7)), (.55, Z(17.0)), (.22, Z(17.3)), (.12, Z(17.45))], sides=12)
        for k in range(12):
            a = rad(30 * k)
            sweep("gold", [(r * math.cos(a), r * math.sin(a), z) for r, z in ((1.2, Z(16.64)), (1.1, Z(16.73)), (.55, Z(17.03)), (.22, Z(17.33)), (.12, Z(17.5)))], .03, round_=1)
        rod("gold", (0, 0, Z(17.3)), (0, 0, Z(17.9)), .035, 8, edge=0)
        turned_part("gold", [(0, -.14), (.14, 0), (0, .14)], (0, 0, Z(17.55)), sides=16)
        n = 12
        plate("gold", [(q * math.cos(a), q * math.sin(a)) for i in range(n) for f, q in ((-.3, .2), (-.17, .25), (.17, .25), (.3, .2)) for a in (2 * pi * (i + f) / n,)], .025, (0, 0, Z(17.6)), X90, holes=[circle(.11, 16)], edge=0)
        # the lamp
        turned_part("fire", [(0, -.45), (.3, -.25), (.38, 0), (.3, .25), (0, .5)], (0, 0, Z(16.1)), sides=12)
        rod("iron_forged", (0, 0, Z(16.55)), (0, 0, Z(17.0)), .02, 6, edge=0)
        mark("light_2", (0, 0, Z(16.1)))


def make():
    ribs()
    panes()
    gallery()
    pinnacles()
    gables()
    lantern()
    light()
