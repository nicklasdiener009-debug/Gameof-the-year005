"""The ring of twelve keystones: dark stone, a gilded rib over every joint, mouldings at both edges and a star heart in
each stone, on both faces. The three lowest stones have a slot, into which the sill leaf sinks."""
from portal.common import *
from kit import *


def wedge_outline(r0, r1, a0, a1, n=8):
    return [(r0 * math.cos(a0 + (a1 - a0) * i / n), r0 * math.sin(a0 + (a1 - a0) * i / n)) for i in range(n + 1)] + \
           [(r1 * math.cos(a1 - (a1 - a0) * i / n), r1 * math.sin(a1 - (a1 - a0) * i / n)) for i in range(n + 1)]


def star_heart(x, z, face):
    """A gilded eight-pointed star with a glowing heart in a little cage."""
    y = face * .47
    turn = X90 if face < 0 else turned(-pi / 2, pi, 0)
    with placed((x, y, z), X90):
        pass
    plate("gold", [(p + x, q + z) for p, q in star(.34, .36)], .05, (0, y, 0), X90, edge=.012)
    plate("gold", [(p + x, q + z) for p, q in star(.2, .55, 8, pi / 2 + pi / 8)], .05, (0, y + face * .03, 0), X90, edge=.008)
    lathe("heart", [(0, -.11), (.08, -.07), (.11, 0), (.08, .07), (0, .11)], (x, y + face * .08, z), sides=12)
    for k in range(4):
        a = pi / 4 + k * pi / 2
        sweep("gold", [(x + .13 * math.cos(a), y, z + .13 * math.sin(a)), (x + .1 * math.cos(a), y + face * .17, z + .1 * math.sin(a)), (x, y + face * .22, z)], .012, round_=1)


def make():
    for k in range(12):
        mid = k * pi / 6 + pi / 2
        a0, a1 = mid - pi / 12 + .004, mid + pi / 12 - .004
        stone = plate("slate", wedge_outline(IN, OUT, a0, a1), .84, (0, 0, CZ), X90, edge=.02)
        if math.sin(mid) < -.8:
            cut(stone, box("slate", (5.5, .5, 2.2), (0, 0, .68 + 1.1), edge=0))
        for face in (-1, 1):
            # a raised pointed panel: two arcs that meet in the stone's outer middle
            line = []
            for i in range(9):
                f = i / 8
                line.append(at_angle(IN + .12 + (.62 * math.sin(f * pi / 2)), a0 + .05 + (mid - a0 - .05) * f, face * .43))
            for i in range(8, -1, -1):
                f = i / 8
                line.append(at_angle(IN + .12 + (.62 * math.sin(f * pi / 2)), a1 - .05 - (a1 - .05 - mid) * f, face * .43))
            sweep("stone_cut", line, .035, round_=1)
            p = at_angle(IN + .36, mid)
            star_heart(p.x, p.z, face)
        # the rib on the joint: across the depth inside and outside, and down both faces
        a = mid + pi / 12
        for face in (-1, 1):
            beam("gold", at_angle(IN - .02, a, face * .44), at_angle(OUT + .02, a, face * .44), .13, .08, edge=.02)
            lathe("gold", [(.12, 0), (.08, .09), (0, .11)], at_angle(IN + .08, a, face * .47), towards((0, face, 0)), 10)
        if math.sin(a) > -.9:
            beam("gold", at_angle(IN - .03, a, -.48), at_angle(IN - .03, a, .48), .13, .09, edge=.02)
        beam("gold", at_angle(OUT + .03, a, -.48), at_angle(OUT + .03, a, .48), .13, .09, edge=.02)
        if math.sin(a) > -.7:
            lathe("gold", [(.07, 0), (.12, .12), (.04, .2), (0, .52)], at_angle(OUT + .05, a), turned(0, pi / 2 - a, 0), 8)
    for face in (-1, 1):
        sweep("gold", circle_path(IN + .02, face * .43), .055, closed=True, round_=1)
        sweep("stone_cut", circle_path(OUT - .02, face * .42), .075, closed=True, round_=1)
        sweep("stone_cut", circle_path(IN + .11, face * .42), .045, closed=True, round_=1)
    light()
