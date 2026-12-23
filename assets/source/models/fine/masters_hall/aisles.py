"""The four aisles, one for each belt, that run into the hall from the south like the fingers of a hand. Slim stone piers,
pointed arches of bronze, open sides with benches, a tiled roof with a gilded crest, a pointed gable with a small rose
over each opening. The outer two bend towards the middle."""
from masters_hall.common import *

spare(globals(), FINE)

HW, EAVE_, RIDGE = 2.35, 3.3, 5.5


def section(n=7):
    """The roof line across an aisle, from the left eave over the ridge: (across, height)."""
    half = []
    for i in range(n + 1):
        t = i / n
        half.append((-(HW + .15) * (1 - t), EAVE_ + (RIDGE - EAVE_) * (t * .55 + .45 * t * t)))
    return half + [(-x, z) for x, z in half[-2::-1]]


def line_of(number):
    """Middle line of an aisle as points, with the facet it ends at."""
    start, bend, f = AISLES[number]
    start = V((start[0], start[1] + .28, 0))
    a = rad(30 * f)
    normal, far = V((math.cos(a), math.sin(a), 0)), polar(A, a)
    pts = [start] + ([V((bend[0], bend[1], 0))] if bend else [])
    way = (V((*STATIONS[number], 0)) - pts[-1]).normalized() if bend else V((0, 1, 0))
    end = pts[-1] + way * ((far - pts[-1]).dot(normal) / way.dot(normal))
    return pts + [end], normal, far


def frames(number):
    """Stations along the aisle: (point, across) where ribs stand, about 2.4 m apart."""
    pts, normal, far = line_of(number)
    out = []
    for i in range(len(pts) - 1):
        a, b = pts[i], pts[i + 1]
        way = (b - a).normalized()
        side = V((way.y, -way.x, 0))
        long = (b - a).length
        n = max(1, round(long / 2.45))
        for j in range(n + (1 if i == len(pts) - 2 else 0)):
            s = side
            if j == 0 and i:                    # the mitred rib at the bend
                d = (a - pts[i - 1]).normalized()
                before = V((d.y, -d.x, 0))
                s = (before + side).normalized() / math.cos(before.angle(side) / 2)
            out.append((a + way * (long * j / n), s))
    way = (pts[-1] - pts[-2]).normalized()

    def at_end(p):
        return p + way * ((far - p).dot(normal) / way.dot(normal) - .18 / abs(way.dot(normal)))
    return out, at_end


def aisle(number):
    stations, at_end = frames(number)
    sec = section()

    def spot(i, across, z):
        p, side = stations[i]
        q = p + side * across
        if i == len(stations) - 1:
            q = at_end(q)
        return V((q.x, q.y, z))
    last = len(stations) - 1
    for i in range(last):
        for j in range(len(sec) - 1):
            (x0, z0), (x1, z1) = sec[j], sec[j + 1]
            top = [spot(i, x0, z0), spot(i + 1, x0, z0), spot(i + 1, x1, z1), spot(i, x1, z1)]
            pts = top + [p - V((0, 0, .09)) for p in top]
            finish(raw(pts, [(0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)]), "tile_laid", edge=0)
        beam("gold", spot(i, 0, RIDGE + .06), spot(i + 1, 0, RIDGE + .06), .08, .10, edge=.006)
        for t in (.2, .4, .6, .8):
            p = spot(i, 0, RIDGE + .1).lerp(spot(i + 1, 0, RIDGE + .1), t)
            turned_part("gold", [(0, 0), (.07, .08), (.02, .17), (.05, .24), (0, .36)], p, sides=6)
        for s in (-1, 1):
            a, b = spot(i, s * (HW + .17), EAVE_ - .04), spot(i + 1, s * (HW + .17), EAVE_ - .04)
            beam("bronze", a, b, .11, .13, edge=.008)
            beam("stone_cut", spot(i, s * HW, EAVE_ - .22), spot(i + 1, s * HW, EAVE_ - .22), .2, .22, edge=.015)
            # a hanging tracery of two small pointed arches under the beam
            a, b = spot(i, s * HW, 0), spot(i + 1, s * HW, 0)
            for h in range(3):
                c, d = a.lerp(b, h / 3), a.lerp(b, (h + 1) / 3)
                sweep("iron_forged", [c.lerp(d, t) + V((0, 0, 2.5 + .52 * (1 - abs(2 * t - 1) ** 1.7))) for t in (j / 10 for j in range(11))], rect(.035, .045), edge=0)
                rod("iron_forged", c.lerp(d, .5) + V((0, 0, 3.0)), c.lerp(d, .5) + V((0, 0, 3.15)), .014, 6, edge=0)
            beam("stone_cut", a + V((0, 0, .06)), b + V((0, 0, .06)), .34, .12, edge=.012)
            # bench along the side, not at the end where the arms reach
            if i < last - 1:
                c, d = spot(i, s * (HW - .42), .5), spot(i + 1, s * (HW - .42), .5)
                e, f = c.lerp(d, .12), c.lerp(d, .88)
                if s * (1 if number < 3 else -1) < 0:
                    beam("oak", e, f, .46, .07, edge=.012)
                    for g in (e.lerp(f, .08), e.lerp(f, .92)):
                        beam("oak_dark", V((g.x, g.y, 0)), V((g.x, g.y, .47)), .30, .10, edge=.01)
                    back = V((stations[i][1].x, stations[i][1].y, 0)) * s * .24
                    beam("oak", e + back + V((0, 0, .48)), f + back + V((0, 0, .48)), .05, .12, edge=.008)
    for i in range(len(stations)):
        p, side = stations[i]
        for s in (-1, 1):
            foot = spot(i, s * HW, 0)
            turned_part("stone_cut", [(0, 0), (.24, 0), (.24, .14), (.17, .24), (.13, .34), (.105, .4), (.105, 2.9), (.15, 2.98), (.13, 3.04), (.2, 3.2), (.2, 3.34), (0, 3.34)], foot, sides=8, edge=0)
            turned_part("gold", [(0, 0), (.13, .03), (.045, .12), (.09, .28), (.015, .5), (0, .68)], foot + V((0, 0, 3.42)), sides=8)
        sweep("bronze", [spot(i, x, z - .2) for x, z in [(-HW, EAVE_ + .1)] + sec[1:-1] + [(HW, EAVE_ + .1)]], rect(.13, .15), edge=.006)
    # the gable over the opening
    p, side = stations[0]
    with placed((p.x, p.y + .06, 0)):
        for wide, sp, sec_, surface in ((2 * HW, 2.55, rect(.20, .12), "stone_cut"), (2 * HW - .3, 2.55, .04, "gold")):
            sweep(surface, [(x, 0, z) for x, z in pointed(wide, sp, 18, .66)], sec_, edge=0)
        for s in (-1, 1):
            beam("stone_cut", (s * (HW + .15), 0, EAVE_), (0, 0, RIDGE + .35), .14, .22, edge=.015)
            beam("gold", (s * (HW + .22), 0, EAVE_ + .06), (0, 0, RIDGE + .46), .04, .24, edge=.005)
        cz = 5.0 - .42
        plate("glass_blue", circle(.34, 24, (0, cz)), .02, (0, .01, 0), FRONT, edge=0)
        sweep("gold", [(.37 * math.cos(2 * pi * i / 24), 0, cz + .37 * math.sin(2 * pi * i / 24)) for i in range(24)], .04, closed=True, round_=1)
        for i in range(6):
            q = pi / 3 * i
            beam("gold", (0, 0, cz), (.36 * math.cos(q), 0, cz + .36 * math.sin(q)), .025, .03, edge=0)
        turned_part("gold", [(0, 0), (.11, .07), (.04, .2), (.1, .34), (0, .6)], (0, 0, RIDGE + .42), sides=8)
    mark(f"way_in_{number}_1", (p.x, p.y, 1.0), wait=True)
    mark(f"way_in_{number}_2", (*STATIONS[number], 1.0), at=0.0)


def make():
    for number in (1, 2, 3, 4):
        aisle(number)
    light()
