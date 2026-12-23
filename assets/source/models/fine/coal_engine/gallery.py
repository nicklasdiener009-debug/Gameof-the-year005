"""The gallery at the beam's pivot, with its ladder.

Two spring beams go south from the bridge to a pair of cast columns: they hold the fixed ends of the radius rods, and with
the outer stringers they carry the floor. Forged half arches bring the stringers' load into the bridge.
"""
from hearth import frame

from . import sizes as s
from .bridge import THICK, X
from .shapes import *

WALL = X + THICK / 2                    # outer face of the bridge
FLOOR = 7.60
OUT, SOUTH, NORTH = 1.98, -5.12, 2.42   # outer stringer, ends of the gallery
COLUMN = (1.72, -5.0)
LADDER = 1.25

def make():
    gallery()
    ladder()
    lean()

def bracket_(x, y, t):
    """A forged half arch from the wall out to the stringer."""
    bracket("iron_forged", OUT - x + .04, 1.15, .050, .055, (t * x, y, FLOOR - .245), fit((t, 0, 0), (0, 0, 1), (0, -t, 0)), edge=.004)

def gallery():
    x0, y0 = COLUMN
    for t in (-1, 1):
        # cast column on its stone
        stack("stone_cut", [(0, 0), (0, .26), (.05, .34), (.05, .42)], .50, .50, (t * x0, y0, 0), edge=.010)
        lathe("iron_cast", [(0, .42), (.155, .42), (.155, .47), (.125, .50), (.135, .54), (.105, .58), (.105, .64), (.088, .70), (.082, 3.0), (.082, 3.55), (.105, 3.57), (.112, 3.61), (.105, 3.65), (.080, 3.67), (.074, 6.50), (.095, 6.52), (.095, 6.56),
                            (.076, 6.58), (.085, 6.72), (.130, 6.86), (.150, 6.90), (.150, 6.94), (0, 6.94)], (t * x0, y0, 0), sides=20)
        box("iron_cast", (.34, .34, .06), (t * x0, y0, 6.97), edge=.008, rounds=1)
        for q in (-1, 1):                       # spandrels under the cross beam
            reach = .95 if q * t < 0 else .30
            bracket("iron_cast", reach, .95 if q * t < 0 else .40, .045, .05, (t * x0 + q * .075, y0, 7.0), fit((q, 0, 0), UP, (0, -q, 0)), edge=.004)
        # the spring beam, let into the bridge
        chamfered("oak", (t * X, -2.30, FLOOR - .16), (t * X, SOUTH, FLOOR - .16), .20, .26, .022, .25)
        stack("stone_cut", [(.16, 0), (.10, .10), (0, .24), (0, .30)], .34, .50, (t * X, -2.46, FLOOR - .59), edge=.008)
        chamfered("oak", (t * OUT, NORTH + .10, FLOOR - .16), (t * OUT, SOUTH, FLOOR - .16), .12, .20, .016, .20)
        for y in (-2.05, 2.05):
            bracket_(WALL, y, t)
            box("oak", (OUT - WALL + .06, .12, .10), (t * (OUT + WALL - .06) / 2, y, FLOOR - .19), edge=.006, rounds=1)
        for y in (-3.05, -3.85, -4.62):
            box("oak", (OUT - X - .16, .11, .16), (t * (OUT + X + .04) / 2, y, FLOOR - .16), edge=.006, rounds=1)
        for y in (-1.0, .0, 1.0):
            box("oak", (OUT - WALL - .06, .11, .16), (t * (OUT + WALL - .06) / 2, y, FLOOR - .16), edge=.006, rounds=1)
        # planks
        for k in range(4):
            wide = (OUT + .10 - WALL - .02) / 4
            x = WALL + .02 + wide * (k + .5)
            joints = [NORTH + .06, .0 - .5 * (k % 2), -2.44, -3.45 - .4 * (k % 2), -4.50]
            for a, b in zip(joints, joints[1:]):
                box("oak", (wide - .008, a - b - .006, .040), (t * x, (a + b) / 2, FLOOR - .020 + dice().uniform(-.002, .002)), edge=.004, rounds=1)
        for a, b in ((-2.46, -3.45), (-3.45, -4.50)):         # the board on the spring beam
            box("oak", (.30, a - b - .006, .040), (t * (X + .10), (a + b) / 2, FLOOR - .010), edge=.004, rounds=1)
        # the fixed end of a radius rod: a bearing on the spring beam
        with placed((t * (X - .02), s.FIX[0], 0)):
            bearing((0, 0, s.FIX[1]), "x", .046, .13, s.FIX[1] - FLOOR + .02)
        pin_x(.045, .285, s.FIX[0], s.FIX[1], x=t * .735, cap=.018)
    frame.carved((-2.22, y0, 7.17), (2.22, y0, 7.17), .20, .34)
    wide = (abs(SOUTH) + .08 - 4.50) / 4
    for k in range(4):
        y = -4.50 - wide * (k + .5)
        for a, b in ((-OUT - .10, -.35 * (k % 2)), (-.35 * (k % 2), OUT + .10)):
            box("oak", (b - a - .006, wide - .008, .040), ((a + b) / 2, y, FLOOR - .020 + dice().uniform(-.002, .002)), edge=.004, rounds=1)
    # railing round the outside, with a gap at the ladder
    x = OUT + .03
    run = lambda a, b, n: [(a[0] + (b[0] - a[0]) * i / n, a[1] + (b[1] - a[1]) * i / n) for i in range(n + 1)]
    with placed((0, 0, FLOOR - frame.FLOOR)):
        south = SOUTH - .02
        line = run((-WALL - .03, NORTH), (-x, NORTH), 1)[:-1] + run((-x, NORTH), (-x, south), 6)[:-1] + run((-x, south), (x, south), 4)[:-1] + run((x, south), (x, LADDER - .36), 5)
        frame.railing_run(line)
        frame.railing_run([(x, LADDER + .36), (x, NORTH), (WALL + .03, NORTH)])

def ladder():
    """Oak stringers with forged rungs, stayed against the pier half way up."""
    foot, top, half = V((3.12, LADDER, 0)), V((OUT + .16, LADDER, FLOOR)), .21
    way = (top - foot).normalized()
    end = foot + way * ((FLOOR + 1.0) / way.z)
    for q in (-1, 1):
        off = V((0, q * half, 0))
        timber("oak", foot + off + way * .02, end + off, .040, .085, .008, .10)
        stack("stone_cut", [(0, 0), (0, .07), (.02, .10)], .30, .22, (foot.x + .02, LADDER + q * half, 0), edge=.006)
    n = 26
    for i in range(1, n):
        p = foot + way * (FLOOR / way.z * i / n)
        rod("iron_forged", p - V((0, half + .012, 0)), p + V((0, half + .012, 0)), .014, 8, edge=0)
    p = foot + way * (4.3 / way.z)
    for q in (-1, 1):
        a = p + V((-.03, q * half, 0))
        sweep("iron_forged", bent([a, a + V((-.35, 0, 0)), (WALL + .02, 1.95 + q * .12, 4.3)], .15, 5), rect(.030, .014), edge=.002, rounds=1)
        box("iron_forged", (.014, .14, .11), (WALL + .007, 1.95 + q * .12, 4.3), edge=.003, rounds=1)
