"""One metre of copper pipe along y from -0.5 to 0.5, its middle at height 0. The game lays one after the other.

A sheet of copper, bent round and soldered, with a slender window on each side in which the liquid is seen running. At the
joint each piece brings half of an iron collar over a leather ring; a wedge on top draws the two together.
"""
from parts.shared import *

R, WALL = .200, .010                    # outside of the copper, its thickness
SLIT, HIGH = .335, .046                 # half the length and half the height of a window
WATER = R - .016                        # where the liquid is seen
ROUND = towards((0, 1, 0))              # stands a lathe up along the pipe


def window(grow=0.0, steps=8):
    """The outline of a window, (y, z): a lancet that lies on its side, pointed at both ends."""
    tip_, high, long = SLIT + grow * 1.6, HIGH + grow, .115
    end = [(tip_ - long + long * k / steps, high * (1 - (k / steps) ** 1.8)) for k in range(steps + 1)]
    right = [(y, -z) for y, z in end] + [(y, z) for y, z in end[-2::-1]]
    return right + [(-y, -z) for y, z in right]


def on_copper(y, z, side, r):
    return side * math.sqrt(r * r - z * z), y, z


def make():
    copper = lathe("copper_old", [(R - WALL, -.4995), (R, -.4995), (R, -.447), (R + .006, -.440), (R + .008, -.430), (R + .006, -.420), (R, -.413),
                              (R, .413), (R + .006, .420), (R + .008, .430), (R + .006, .440), (R, .447), (R, .4995), (R - WALL, .4995), (R - WALL, -.4995)], turn=ROUND, sides=48)
    # one tool for both windows, straight through
    cut(copper, plate("copper_old", window(), .6, turn=SIDE, edge=0))
    for s in (-1, 1):
        # what runs inside: a strip of the round, longer than its window
        a = math.asin((HIGH + .022) / WATER)
        steps, ends = [a * (2 * k / 8 - 1) for k in range(9)], (-SLIT - .02, SLIT + .02)
        points = [(s * WATER * math.cos(t), y, WATER * math.sin(t)) for y in ends for t in steps]
        faces = [(k, k + 1, k + 10, k + 9)[::-s] for k in range(8)]
        finish(raw(points, faces), "liquid", edge=0)
        # frame of drawn bronze, soldered round the window
        line = window(.005)
        line = [p for k, p in enumerate(line) if math.dist(p, line[k - 1]) > 1e-4]
        sweep("bronze", [on_copper(y, z, s, R + .002) for y, z in finer_line(line)], [(.0065 * math.cos(q), .0065 * math.sin(q)) for q in (2 * pi * k / 8 for k in range(8))], closed=True)
        # three staples guard it, each held by a rivet above and below
        for y in (-.150, 0, .150):
            path = [(s * (R + .011) * math.cos(t), y, (R + .011) * math.sin(t)) for t in (.40 * (2 * k / 8 - 1) for k in range(9))]
            sweep("iron_forged", path, rect(.011, .005), edge=.001)
            for t in (-.355, .355):
                way = (math.cos(t), 0, math.sin(t))
                rivet((s * way[0] * (R + .0125), y, way[2] * (R + .0125)), towards((s * way[0], 0, way[2])), .0065)
        # half a collar with its leather, the lug on top and the wedge through it
        line = [(R, .455), (R + .024, .455), (R + .028, .460), (R + .028, .492), (R + .024, .4965), (R, .4965)]
        lathe("iron_forged", line if s > 0 else [(r, -y) for r, y in line[::-1]], turn=ROUND, sides=40)
        line = [(R, .4965), (R + .021, .4965), (R + .021, .5), (R, .5)]
        lathe("leather", line if s > 0 else [(r, -y) for r, y in line[::-1]], turn=ROUND, sides=40)
        lug = [(-.030, R + .020), (.030, R + .020), (.026, R + .050), (.012, R + .066), (-.012, R + .066), (-.026, R + .050)]
        plate("iron_forged", lug, .014, (0, s * .482, 0), FRONT, holes=[[(x * .0085, R + .043 + z * .011) for x, z in ((-1, -1), (1, -1), (1, 1), (-1, 1))]], edge=.002)
        box("bronze", (.0155, .046, .0195), (0, s * .477, R + .043), edge=.002)
    # the seam below, folded over
    box("copper_old", (.030, .80, .006), (0, 0, -R - .001), edge=.002)
    # an arrow that says where it runs
    line = [(-.0065, -.075), (.0065, -.075), (.0065, .015), (.026, .008), (0, .078), (-.026, .008), (-.0065, .015)]
    plate("bronze", line, .006, (0, 0, R + .0015), edge=.0015)
    for y in (-.055, .030):
        rivet((0, y, R + .0045), None, .0055)


def finer_line(line, most=.03):
    """More points on the long sides, so that the frame follows the round of the pipe evenly."""
    out = []
    for k, a in enumerate(line):
        b = line[(k + 1) % len(line)]
        n = max(1, round(math.dist(a, b) / most))
        out += [(a[0] + (b[0] - a[0]) * i / n, a[1] + (b[1] - a[1]) * i / n) for i in range(n)]
    return out
