"""What the animal yards share: woven hurdles, iron rails, straw on the ground, buckets."""
import math
import random

from mathutils import Vector as V

from parts.house import *


def wattle(path, high=.90, seed=1, step=.30, z0=0.0):
    """A fence of pointed stakes with rods woven round them, along a line of points (x, y)."""
    d, stakes = random.Random(seed), []
    for a, b in zip(path, path[1:]):
        a, b = V((*a, z0)), V((*b, z0))
        n = max(1, round((b - a).length / step))
        stakes += [a.lerp(b, i / n) for i in range(n)]
    stakes.append(V((*path[-1], z0)))
    for p in stakes:
        coarse(rod("oak", p, p + V((0, 0, high + d.uniform(-.01, .03))), .019, 7, 0))
        coarse(lathe("oak", [(.019, 0), (.0, .05)], p + V((0, 0, high + .02)), sides=7))
    rows = int((high - .12) / .052)
    for r in range(rows):
        z, line = .07 + .052 * r, []
        for i, p in enumerate(stakes):
            way = (stakes[min(i + 1, len(stakes) - 1)] - stakes[max(i - 1, 0)]).normalized()
            side = V((-way.y, way.x, 0))
            line.append(p + side * (.026 * (-1) ** (i + r)) + V((0, 0, z + d.uniform(-.006, .006))))
        coarse(sweep("oak_dark" if r % 3 == 0 else "oak", line, circle(.0125, 6)))


def rails(path, high=1.0, step=.18, z0=0.0):
    """Upright iron bars with pointed heads between two flat rails."""
    for a, b in zip(path, path[1:]):
        a, b = V((*a, z0)), V((*b, z0))
        for z in (.14, high - .12):
            beam("iron_forged", a + V((0, 0, z)), b + V((0, 0, z)), .016, .040, edge=.003)
        n = max(1, round((b - a).length / step))
        for i in range(n + 1):
            p = a.lerp(b, i / n)
            coarse(rod("iron_forged", p, p + V((0, 0, high)), .011, 6, 0))
            coarse(lathe("iron_forged", [(.011, 0), (.022, .025), (0, .085)], p + V((0, 0, high)), sides=4))


def straw_litter(x0, x1, y0, y1, count=600, z=.0, seed=3):
    d, points, faces = random.Random(seed), [], []
    for _ in range(count):
        p = V((d.uniform(x0, x1), d.uniform(y0, y1), z + d.uniform(.002, .014)))
        a = d.uniform(0, 2 * pi)
        way, side = V((math.cos(a), math.sin(a), d.uniform(-.1, .1))) * d.uniform(.05, .12), V((-math.sin(a), math.cos(a), 0)) * .004
        k = len(points)
        points += [p - side, p + side, p + way + side * .3, p + way - side * .3]
        faces.append((k, k + 1, k + 2, k + 3))
    coarse(sheet("straw", points, faces))


def bucket(x, y, z=0.0, big=1.0):
    lathe("oak", [(.0, .0), (.11, 0), (.135, .26), (.118, .262), (.098, .03), (0, .03)], (x, y, z), turned(), sides=16, edge=.003) if big == 1.0 else None
    for h in (.05, .20):
        lathe("iron_forged", [(.11 + h * .10, h), (.118 + h * .10, h), (.118 + h * .10, h + .025), (.11 + h * .10, h + .025)], (x, y, z), sides=16)
    sweep("iron_forged", [(x + .13 * math.cos(t), y, z + .26 + .11 * math.sin(t)) for t in (pi * i / 10 for i in range(11))], circle(.007, 6))
