"""What shuts the way: ten folding leaves of blue enamel and a sill leaf of five slats that drops into the floor.

A leaf is one twelfth of a turn, from the middle of the ring to a hinge shaft on a twelve-sided frame. It folds in three
like a screen (the outer part hinged on the frame, the next on it, the point on that) and lies open as a packet 1.9 m
deep against the frame, on the north side. Every point of it only moves outwards within its own slice, so no two leaves
can meet. The two twelfths below the middle are one sill leaf, five slats behind one another that sink through a slot in
the bottom keystones under the floor. Shut, the joints make three rings of blue enamel with gold stars; open, nothing
stands within 5 m of the middle above the floor.
"""
from portal.common import *
from kit import *

GOLD = .012


def quad(phi, pts, thick, y, surface="enamel_blue", edge=.006):
    """A flat piece; pts are (outwards, sideways) seen from the middle of the ring along the angle phi."""
    c, s = math.cos(phi), math.sin(phi)
    plate(surface, [(u * c - v * s, u * s + v * c) for u, v in pts], thick, (0, y, CZ), X90, edge=edge)


def spot(phi, u, v, y):
    return V((u * math.cos(phi) - v * math.sin(phi), y, CZ + u * math.sin(phi) + v * math.cos(phi)))


def skin(phi, pts, y0, thick, star_at=()):
    """The panel with a gold bead round it and stars, on both faces."""
    quad(phi, pts, thick, y0)
    cu, cv = (sum(p[i] for p in pts) / len(pts) for i in (0, 1))
    inner = []
    for u, v in pts:
        du, dv = cu - u, cv - v
        f = min(.45, .06 / max(.01, math.hypot(du, dv)))
        inner.append((u + du * f, v + dv * f))
    for face in (-1, 1):
        y = y0 + face * thick / 2
        sweep("gold", [spot(phi, u, v, y) for u, v in inner], GOLD, closed=True, round_=0)
        for u, v, r, n in star_at:
            c, s = math.cos(phi), math.sin(phi)
            plate("gold", [(u * c - v * s + p, u * s + v * c + q) for p, q in star(r, .34 if n == 8 else .3, n)], .008,
                  (0, y + face * .002, CZ), X90, edge=0)


def leaf(i, phi):
    for k in range(3):
        out, far = HINGE - k * SEG, HINGE - (k + 1) * SEG
        ua, ub = max(.008, far + .045), out - (.012 if k == 0 else .045)
        with moving(f"leaf_{i}_{k + 1}", spot(phi, out, 0, 0), motion="open", wedge=round(math.degrees(phi)), seg=k):
            with placed(-spot(phi, out, 0, 0)):
                half = lambda u: max(.004, u * T15 - .002)
                pts = [(ua, -half(ua)), (ub, -half(ub)), (ub, half(ub)), (ua, half(ua))]
                mid = (ua + ub) / 2
                big = (mid + .15, 0, (.34, .25, .15)[k], 8)
                small = [(mid - .5 + .32 * j, side * half(mid - .5 + .32 * j) * .55, .07, 4) for side, j in ((1, 0), (-1, 1), (1, 2), (-1, 3))]
                skin(phi, pts, 0, .04, [big] + (small[:(4, 3, 0)[k]]))
                # the hinge pin that covers the joint to the part further out; on the outer part it is the shaft on the frame
                w = out * T15 - (.2 if k == 0 else .022)
                rod("bronze", spot(phi, out, -w, 0), spot(phi, out, w, 0), .05, sides=12)
                for v in (-w + .12, -w / 3, w / 3, w - .12):
                    tube("gold", spot(phi, out, v - .06, 0), spot(phi, out, v + .06, 0), .056, .04, sides=8)
                if k == 2:          # its share of the great star in the middle
                    for face in (-1, 1):
                        for r, a, t in ((.62, .0, .006), (.34, .012, .006)):
                            pts = [(.004, 0)] + [(r * math.cos(q), r * math.sin(q)) for q in (-pi / 12 + .004 + (pi / 6 - .008) * j / 4 for j in range(5))]
                            quad(phi, pts, t, face * (.024 + a), "gold" if r > .5 else "heart", edge=0)


def sill():
    """The five slats of the two lower twelfths; 0 reaches to the floor, 4 ends in the point."""
    phi = -pi / 2
    deep = CZ - FLOOR               # middle of the ring down to the floor
    for j in range(5):
        ub = deep - j * SLAT + (.0 if j == 0 else .03)
        ua = max(.02, deep - (j + 1) * SLAT)
        y = (-.16, -.08, 0, .08, .16)[j]
        half = lambda u: max(.004, min(u * T30 - .002, 2.62))
        with moving(f"slat_{j + 1}", (0, y, CZ), motion="open", axis="z", rise=round(-(deep + .04 - max(0, deep - (j + 1) * SLAT)), 3)):
            with placed((0, -y, -CZ)):
                bend = [u for u in (2.62 / T30,) if ua < u < ub]
                pts = [(u, -half(u)) for u in [ua] + bend + [ub]] + [(u, half(u)) for u in [ub] + bend[::-1] + [ua]]
                mid = (ua + ub) / 2
                stars = [(mid, 0, (.3, .26, .22, .16, .08)[j], 8)]
                stars += [(mid + q, s * half(mid) * f, .075, 4) for s in (-1, 1) for f, q in ((.35, .22), (.68, -.2)) if j < 3]
                skin(phi, pts, y, .044, stars)
                if j == 4:
                    for face in (-1, 1):
                        for r, a in ((.62, .0), (.34, .012)):
                            star_pts = [(.004, 0)] + [(r * math.cos(q), r * math.sin(q)) for q in (-pi / 6 + .02 + (pi / 3 - .04) * k / 8 for k in range(9))]
                            quad(phi, star_pts, .006, y + face * (.026 + a), "gold" if r > .5 else "heart", edge=0)


def frame():
    """The twelve-sided frame inside the stone that carries the hinge shafts, with bearings and bevel wheels at its corners."""
    u = HINGE + .075
    for i in range(10):
        phi = math.radians(WEDGES[i])
        w = u * T15
        arc = [((IN + .07) * math.cos(q), (IN + .07) * math.sin(q)) for q in (pi / 12 - pi / 6 * j / 8 for j in range(9))]
        quad(phi, [(u, -w), (u, w)] + arc, .3, 0, "bronze", edge=.012)
        for y in (-.16, .16):
            sweep("gold", [spot(phi, u + .02, -w + .02, y), spot(phi, u + .02, w - .02, y)], .022, round_=1)
        for side in (-1, 1):
            p = spot(phi, u + .09, side * (w - .12), 0)
            rod("iron_forged", p - V((0, .24, 0)), p + V((0, .24, 0)), .07, sides=10)
            for y in (-.24, .24):
                lathe("gold", [(.075, 0), (.03, .05), (0, .06)], p + V((0, y, 0)), towards((0, y, 0)), 8)


def make():
    for i, deg in enumerate(WEDGES):
        leaf(i + 1, math.radians(deg))
    sill()
    frame()
    mark("gate_1", (0, 0, 4.0))
    light()
