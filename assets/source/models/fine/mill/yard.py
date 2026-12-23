"""Signs of work: a block with spare dies, the sledge that drives the wedges, a basket for chaff, a lantern."""
import kit
from mill.const import *
from mill.light import lighten
from hearth import dial
from hearth.frame import end_grain
from mill.work import stone
from workshops.shared import *
from hearth.drive import box, lathe, plate, tube


def dies():
    """Two spare hammer faces on an oak block: a narrow one for bars, a round one for leaf."""
    with placed((-.86, -.40, 0), turned(0, 0, .16)):
        for x in (-.20, .20):
            box("oak_dark", (.09, .42, .10), (x, 0, .050), edge=.006)
        hewn_beam((-.34, 0, .215), (.34, 0, .215), .36, .23, ((.02, .66),), .020)
        for s in (-1, 1):
            end_grain((s * .3405, 0, .215), turned(0, 0, s * pi / 2) @ X90, .30, .18, 3)
        stack("steel", [(.012, .330), (0, .342), (0, .400), (.090, .470)], .30, .22, (-.17, .02, 0), edge=.004)
        lathe("steel", [(0, .330), (.098, .330), (.104, .336), (.104, .392), (.092, .404), (.060, .412), (.060, .462), (.052, .470), (0, .470)], (.16, -.01, 0), sides=32, edge=.002)


def sledge():
    """Leans in the corner between the stud and the arch."""
    a, b = V((-.93, .30, .060)), V((-.88, FACE - .012, 1.02))
    d = (b - a).normalized()
    from hearth.dial import loft
    side = d.cross(V((1, 0, 0))).normalized()
    out = side.cross(d)
    loft("oak", [[a + d * z + side * r * math.cos(t) * 1.25 + out * r * math.sin(t) for t in (2 * pi * i / 10 for i in range(10))] for z, r in ((-.02, .016), (.20, .015), (.55, .0125), (.85, .0145), (1.02, .016), (1.045, .012))], edge=0, grain=2)
    with placed(a + d * .030, towards(out)):
        w = .036
        loft("iron_forged", [[(x * k, y * k, z) for x, y in ((-w, -w), (w, -w), (w, w), (-w, w))] for z, k in ((-.105, .86), (-.098, 1), (-.060, 1), (-.035, .84), (.035, .84), (.060, 1), (.098, 1), (.105, .86))], edge=.002)


def basket():
    """Woven from split oak, half full of straw."""
    with placed((.98, -.35, 0)):
        n, rows = 20, 9
        for i in range(n):
            a = 2 * pi * i / n
            u = V((math.cos(a), math.sin(a), 0))
            forged([u * r + V((0, 0, z)) for r, z in ((.150, .006), (.185, .10), (.205, .22), (.212, .330))], V((0, 0, 1)).cross(u), .018, .004, "oak", edge=0)
        for k in range(rows):
            z = .030 + .033 * k
            r = .158 + .055 * (z / .33) ** .7
            line = [((r + .0055 * (1 if (i + k) % 2 else -1)) * math.cos(pi * i / n * 2), (r + .0055 * (1 if (i + k) % 2 else -1)) * math.sin(pi * i / n * 2), z) for i in range(n)]
            sweep("oak", line, rect(.003, .026), closed=True)
        for z in (.322, .338):
            sweep("oak_dark", [(.216 * math.cos(t), .216 * math.sin(t), z) for t in (2 * pi * i / 28 for i in range(28))], .009, closed=True, round_=0)
        for s in (-1, 1):
            sweep("oak_dark", [(s * .216, .07 * math.cos(t), .335 + .075 * math.sin(t)) for t in (pi * i / 8 for i in range(9))], .008, round_=0)
        lathe("straw", [(0, .02), (.150, .02), (.196, .235), (.150, .262), (.080, .290), (0, .300)], sides=24)
        d = dice()
        for i in range(46):
            a, r = d.random() * 7, d.uniform(0, .17)
            p = V((r * math.cos(a), r * math.sin(a), .292 - r * r * 1.4))
            q = p + V((d.uniform(-.09, .09), d.uniform(-.09, .09), d.uniform(-.004, .035)))
            beam("straw", p, q, .004, edge=0)
    for i in range(16):                          # what fell beside it
        a = dice().random() * 7
        r = dice().uniform(.24, .46)
        p = V((.98 + r * math.cos(a) * .8, -.35 + r * math.sin(a), .004))
        beam("straw", p, p + V((dice().uniform(-.07, .07), dice().uniform(-.07, .07), .004)), .004, edge=0)


def weights():
    """Stones beside the box on the tail, to make the blow lighter or heavier."""
    d = dice()
    for i, (x, y, z) in enumerate(((-.78, 2.55, .115), (-.62, 2.62, .11), (-.74, 2.38, .11), (-.69, 2.52, .215))):
        with placed((x, y, z), turned(d.uniform(-.2, .2), d.uniform(-.2, .2), d.random() * 6)):
            stone(.155, 20 + i)


def lamp():
    spot = dial.crook((PX + .02, FACE - .006, 1.62), 1, .22)
    dial.lantern(spot)
    kit.marks[:] = [("light_2" if n == "light_lantern" else n, p, e) for n, p, e in kit.marks]


def make():
    dies()
    sledge()
    basket()
    weights()
    lamp()
    lighten()
