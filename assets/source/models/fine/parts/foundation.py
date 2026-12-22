"""Floor of a building, 4 x 4 m and 0.30 m high, its middle at 0, 0 and its top at z 0.

A border of dressed stones, inside it flagstones in half bond. Iron cramps set in lead hold the border together; at
the edge there are half cramps, which meet the halves of the next floor. The edge shows two courses, the upper one
standing out over a hollow moulding.
"""
from parts.shared import *

H, GAP, RIM = 2.0, .004, .40             # half the side; joint; width of the border


def border():
    """Four stones to a side; every side holds the corner at its left end."""
    long = (2 * H - RIM) / 4
    for i in range(4):
        with placed(turn=turned(0, 0, i * pi / 2)):
            for k in range(4):
                a = -H + long * k
                sink = dice().uniform(0, .0012)
                box("stone_cut", (long - GAP, RIM - GAP, .100), (a + long / 2, -H + RIM / 2, -.050 - sink), edge=.010, rounds=2, grain=0)
                if k:
                    cramp(a, -H + .145, 0, big=.95)
                else:
                    cramp(-H + RIM - .13, -H + RIM, 0, turned(0, 0, pi / 2), .95)
            # Half cramps at the edge, two to a side.
            for x in (-1.0 + .18, 1.0 - .18):
                plate("iron_forged", [(-.010, 0), (.010, 0), (.024, .076), (-.024, .076)], .010, (x, -H, -.0038), edge=.0012, rounds=1)
            # Lower course with its hollow.
            back, front = -H + .30, H - .045
            line = [(-.24, -.300), (0, -.300), (0, -.142)] + [(.030 * (1 - math.cos(t)), -.142 + .034 * math.sin(t)) for t in (pi / 2 * j / 5 for j in range(1, 6))] + [(.030, -.1005), (-.24, -.1005)]
            cuts = [-front, -1.18, -.40, .40, 1.18, front]
            for j, (a, b) in enumerate(zip(cuts, cuts[1:])):
                mitred("stone_cut", line, a + GAP / 2 * (j > 0), b - GAP / 2 * (j < 4), j == 0, j == 4, (0, -front, 0), edge=.005)


def make():
    border()
    reach = H - RIM
    box("lime", (2 * reach + .30, 2 * reach + .30, .16), (0, 0, -.185), edge=0)
    rows, long = 6, .90
    row = 2 * reach / rows
    for r in range(rows):
        x = -reach - (.25 if r % 2 else .70)
        while x < reach - .001:
            a, b = max(x, -reach), min(x + long, reach)
            x += long
            if b - a < .05:
                continue
            place = ((a + b) / 2, -reach + row * (r + .5), -.0505 - dice().uniform(0, .0025))
            box("stone_cut", (b - a - GAP * 1.2, row - GAP * 1.2, .098), place, turned(dice().uniform(-.0014, .0014), dice().uniform(-.0014, .0014)), edge=.007, rounds=2, grain=dice().choice((0, 1)))
