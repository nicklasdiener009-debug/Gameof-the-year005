"""What a machine gets when it is upgraded, for any machine: build the base, then these on top of it.

Level 2 (steel, iron straps, brick panels): panel, braces, heart. Level 3 adds bronze: ribs and pipe.
"""
from parts.machine import *


def panel(x, y, wide, high=1.1, turn=0.0, z=0.0):
    """A brick wall under a pointed arch of stone, bound with iron, facing -y before it is turned."""
    with placed((x, y, z), turned(0, 0, turn)):
        kit.box("stone_cut", (wide + .16, .24, .16), (0, 0, .08), edge=.012)
        kit.flat_wall("brick_fire", wide, high, .14, .085, .25, (0, 0, .16))
        kit.pointed_stones("stone_cut", wide - .10, .0, .11, .18, (0, 0, .16 + high), sharp=.9, stones=5)
        for s in (-1, 1):
            kit.box("iron_forged", (.06, .19, high + .06), (s * (wide / 2 + .02), 0, .16 + high / 2), edge=.006)
            for q in (.3, .8):
                kit.rivet((s * (wide / 2 + .02), -.10, .16 + high * q), towards((0, -1, 0)), .018)


def braces(a, b, c, d, thick=.016):
    """Two crossed steel rods over the four corners a, b (bottom) and c, d (top), with a ring where they cross."""
    a, b, c, d = map(V, (a, b, c, d))
    for p, q in ((a, c), (b, d)):
        rod("steel", p, q, thick, 10, edge=.002)
    middle = (a + b + c + d) / 4
    way = (b - a).cross(d - a).normalized()
    lathe("iron_forged", [(.045, -.03), (.085, -.03), (.085, .03), (.045, .03), (.045, -.03)], middle, towards(way), 20)
    for p in (a, b, c, d):
        kit.box("iron_forged", (.11, .11, .11), p, edge=.02)


def heart(place, size=1.0):
    """The key part in its cage: a glowing core in three bronze hoops on a forged foot."""
    s = size
    with placed(place):
        lathe("iron_forged", [(0, -.42 * s), (.14 * s, -.42 * s), (.13 * s, -.38 * s), (.045 * s, -.32 * s), (.035 * s, -.20 * s), (.07 * s, -.18 * s), (0, -.17 * s)], sides=24)
        lathe("heart", [(0, -.10 * s), (.07 * s, -.075 * s), (.10 * s, 0), (.07 * s, .075 * s), (0, .10 * s)], sides=16)
        for turn in (Matrix(), Y90, X90):
            tube("bronze", (turn @ V((0, 0, -.012 * s))), (turn @ V((0, 0, .012 * s))), .19 * s, .165 * s, 40, .003)
        lathe("bronze", [(0, .18 * s), (.035 * s, .19 * s), (.02 * s, .23 * s), (.045 * s, .26 * s), (0, .33 * s)], sides=16)


def ribs(x, y0, y1, z, rise=.7, thick=.035):
    """Bronze ribs of a vault: pointed arches from x to -x at y0 and y1, two crossing ones between them."""
    def arch(p, q):
        p, q = V(p), V(q)
        points = [p.lerp(q, t / 20) + V((0, 0, rise * (1 - abs(2 * t / 20 - 1) ** 1.8))) for t in range(21)]
        kit.sweep("bronze", points, thick, edge=0)
    for y in (y0, y1):
        arch((-x, y, z), (x, y, z))
    arch((-x, y0, z), (x, y1, z))
    arch((x, y0, z), (-x, y1, z))
    for y in (y0, y1):
        for s in (-1, 1):
            lathe("bronze", [(0, -.14), (.03, -.11), (.065, -.02), (.065, .02), (.03, .06), (0, .16)], (s * x, y, z), sides=14)


def pipe(points, radius=.055):
    """A copper pipe along the points, with bronze collars and a valve wheel half way."""
    points = [V(p) for p in points]
    for a, b in zip(points, points[1:]):
        rod("copper_old", a, b, radius, 16, edge=0)
        way = (b - a).normalized()
        lathe("bronze", [(radius, -.04), (radius + .03, -.04), (radius + .03, .04), (radius, .04)], a, towards(way), 20)
    a, b = points[len(points) // 2 - 1], points[len(points) // 2]
    middle, way = (a + b) / 2, (b - a).normalized()
    out = way.orthogonal().normalized()
    rod("iron_forged", middle, middle + out * (radius + .14), .018, 8, edge=0)
    lathe("bronze", [(.10, -.015), (.13, -.015), (.13, .015), (.10, .015), (.10, -.015)], middle + out * (radius + .14), towards(out), 24)
