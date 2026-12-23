"""What a machine gets when it is upgraded. Nothing stands beside the machine: every piece sits on its own timbers.

Pictures are made with grow.py, which makes the machine taller and repaints its roof. Level 2 adds forged collars on
the posts and the key part hung in front. Level 3 turns the collars to bronze, doubles them and crowns the roof.
"""
from parts.machine import *


def collar(x, y, z, wide, deep, metal):
    """A band round a post with a lip above and below and a rivet on the two long faces."""
    kit.box(metal, (wide + .045, deep + .045, .16), (x, y, z), edge=.008)
    for dz in (-.095, .095):
        kit.box(metal, (wide + .075, deep + .075, .035), (x, y, z + dz), edge=.006)
    for s in (-1, 1):
        kit.rivet((x, y + s * (deep / 2 + .023), z), towards((0, s, 0)), .03, "bronze" if metal != "bronze" else "iron_forged")


def hung_heart(x, y, z, size, face, metal="iron_forged"):
    """The key part, hung from a forged arm that comes out of the frame behind it. face: how far back the frame is."""
    s = size
    top = z + .55 * s
    rod(metal, (x, y + face, top), (x, y - .02, top), .035 * s, 10, edge=.002)
    kit.sweep(metal, [(x, y + face, top - .42 * s), (x, y + face * .45, top - .3 * s), (x, y + .03, top - .02)], .022 * s)
    rod(metal, (x, y, top), (x, y, z + .2 * s), .014 * s, 8, edge=0)
    lathe("heart", [(0, -.12 * s), (.085 * s, -.09 * s), (.12 * s, 0), (.085 * s, .09 * s), (0, .12 * s)], (x, y, z), sides=16)
    for turn in (Matrix(), Y90, X90):
        tube("bronze", V((x, y, z)) + turn @ V((0, 0, -.016 * s)), V((x, y, z)) + turn @ V((0, 0, .016 * s)), .23 * s, .19 * s, 40, .003)
    lathe("bronze", [(0, -.34 * s), (.03 * s, -.28 * s), (.015 * s, -.23 * s), (0, -.22 * s)], (x, y, z), sides=12)


def spire(x, y, z, size=1.0):
    """A bronze finial with a wheel, for the end of a ridge."""
    s = size
    lathe("bronze", [(.11 * s, 0), (.05 * s, .12 * s), (.035 * s, .34 * s), (.08 * s, .4 * s), (.02 * s, .46 * s), (.012 * s, .9 * s), (0, .92 * s)], (x, y, z), sides=12)
    gear("bronze", 16, .024 * s, .035 * s, (x, y, z + .66 * s), X90, spokes=6, bore=.02 * s)
    lathe("brass", [(0, -.045 * s), (.045 * s, 0), (0, .045 * s)], (x, y, z + .95 * s), sides=10)


def posts(xs, ys, heights, wide, deep, metal):
    for x in xs:
        for y in ys:
            for z in heights:
                collar(x, y, z, wide, deep, metal)


def drum(y, z0, z1, radius, hoop="iron_forged"):
    """A new length of a furnace's stack: a riveted iron drum with a hoop at every half metre."""
    lathe("iron_cast", [(0, z0), (radius, z0), (radius, z1), (0, z1)], (0, y, 0), sides=32)
    count = max(2, round((z1 - z0) / .5) + 1)
    for i in range(count):
        z = z0 + (z1 - z0) * i / (count - 1)
        lathe(hoop, [(radius, z - .045), (radius + .035, z - .035), (radius + .035, z + .035), (radius, z + .045)], (0, y, 0), sides=32)
        for k in range(20):
            a = 2 * pi * (k + .5 * (i % 2)) / 20
            kit.rivet(((radius + .005) * math.cos(a), y + (radius + .005) * math.sin(a), z + .12), towards((math.cos(a), math.sin(a), 0)), .022)
