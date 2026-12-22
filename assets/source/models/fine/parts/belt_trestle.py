"""Trestle that carries a belt, its middle at y 0. Put one at most every 1.6 m, at a quarter of a metre piece, so that
it keeps clear of the rollers and of the joints.

Two oak posts on stone pads, a beam pegged into them, and two curved braces that make a pointed arch under it.
"""
from parts.belt_straight import *

WIDE, DEEP = .062, .084                  # post
X = OUT - WIDE / 2                       # middle of a post, its outside in one plane with the cheek
SEAT = AXLE - TALL                       # underside of the cheeks
BEAM = (.560, .650)                      # beam under the returning slats


def make():
    inner = X - WIDE / 2
    for s in (-1, 1):
        # Pad with a sloping top, cut from one stone.
        pad = [[(q * .5 * w, r * .5 * d, z) for q, r in ((-1, -1), (1, -1), (1, 1), (-1, 1))] for z, w, d in ((0, .150, .200), (.052, .150, .200), (.072, .108, .140))]
        mesh = raw([p for r in pad for p in r], [(0, 3, 2, 1), (8, 9, 10, 11)] + [(i * 4 + q, i * 4 + (q + 1) % 4, i * 4 + 4 + (q + 1) % 4, i * 4 + 4 + q) for i in range(2) for q in range(4)])
        finish(mesh, "stone_cut", at((s * (.398 - .075), 0, 0)), .005, rounds=1, sharp=20)
        timber("oak", (s * X, 0, .070), (s * X, 0, SEAT), WIDE, DEEP, .010, .13, times=1.6)
        # Shoe: forged straps that end in a point, on all four sides.
        for turn_, w, off in ((SIDE, DEEP, WIDE / 2), (FRONT, WIDE, DEEP / 2)):
            for t in (-1, 1):
                h = w / 2 + .004
                shape = [(-h, 0), (h, 0), (h, .048), (h * .45, .058), (0, .092), (-h * .45, .058), (-h, .048)]
                place = (s * X + t * (off + .0025), 0, .072) if turn_ is SIDE else (s * X, t * (off + .0025), .072)
                plate("iron_forged", shape, .005, place, turn_, edge=.0015, rounds=1)
                way = (t, 0, 0) if turn_ is SIDE else (0, t, 0)
                nail(V(place) + V(way) * .0025 + V((0, 0, .036)), way, .012)
        # Strap that ties the cheek to the post.
        low, high = SEAT - .105, AXLE + .070
        line = [(0, low), (.014, low + .018), (.018, low + .036), (.011, low + .052), (.011, SEAT - .018), (.017, SEAT), (.011, SEAT + .018), (.011, high - .052), (.018, high - .036), (.014, high - .018), (0, high)]
        plate("iron_forged", line + [(-y, z) for y, z in line[-2:0:-1]], .006, (s * (OUT + .003), 0, 0), SIDE, edge=.0015, rounds=1)
        for z in (low + .034, SEAT - .034, SEAT + .034, high - .034):
            nail((s * (OUT + .006), 0, z), (s, 0, 0), .013)
        # Pegs through the tenons of the beam.
        for t in (-1, 1):
            for z in (BEAM[0] + .026, BEAM[1] - .026):
                peg((s * X + s * (.010 if z > .6 else -.008), t * DEEP / 2, z), (0, t, 0), .0085, .005)
    timber("oak", (-inner, 0, sum(BEAM) / 2), (inner, 0, sum(BEAM) / 2), .056, BEAM[1] - BEAM[0], .009, .07, times=1.6)
    # Braces: from the posts to the middle of the beam, where they meet in a point.
    band, foot = .046, BEAM[0] - .315
    outer, r, top = quarter(inner, .315, 9)
    outer = [(x, z + .315) for x, z in outer]
    away = outward(outer, -band)
    inside = [p for p in away if p[0] < inner - .001]
    cut_ = away[len(inside)] if len(inside) < len(away) else away[-1]
    p, q = V(inside[-1]), V(cut_)
    tip_ = p.lerp(q, (inner - .001 - p.x) / max(1e-6, q.x - p.x)) if q.x > p.x else p
    for s in (-1, 1):
        shape = flat([(0, 0)] + outer[1:-1] + [(inner - .001, .315), (inner - .001, tip_.y)] + inside[::-1])
        plate("oak", [(s * (x - inner), foot + z) for x, z in shape][::-s], .044, turn=FRONT, edge=.005, rounds=1, grain=1)
        for t in (-1, 1):
            peg((s * (inner - .024), t * .022, foot + .060), (0, t, 0), .0075, .004)
            peg((s * .062, t * .022, BEAM[0] - .030), (0, t, 0), .0075, .004)
