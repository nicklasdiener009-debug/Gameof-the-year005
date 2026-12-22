"""Pieces for sketches of the large mine heads: tapering towers, rope wheels, winch drums, pointed stone bases."""
from parts.upgrade import *


def tower(w0, d0, w1, d1, z0, z1, storeys, post=.26):
    """Four leaning oak posts from w0 x d0 at z0 to w1 x d1 at z1, braced in every storey."""
    def corner(t, sx, sy):
        return V((sx * (w0 + (w1 - w0) * t) / 2, sy * (d0 + (d1 - d0) * t) / 2, z0 + (z1 - z0) * t))
    round_ = ((-1, -1), (1, -1), (1, 1), (-1, 1))
    for i in range(storeys):
        a, b = i / storeys, (i + 1) / storeys
        for k, (sx, sy) in enumerate(round_):
            next_ = round_[(k + 1) % 4]
            kit.beam("oak", corner(a, sx, sy), corner(b, sx, sy), post, edge=.015)
            kit.beam("oak", corner(b, sx, sy), corner(b, *next_), post * .7, edge=.012)
            braces(corner(a, sx, sy), corner(a, *next_), corner(b, *next_), corner(b, sx, sy), .022)


def sheave(x, y, z, r):
    """A great rope wheel on an axle that runs west to east, its two ropes hanging."""
    for q in (-.09, .09):
        tube("iron_forged", (x + q - .02, y, z), (x + q + .02, y, z), r, r - .12, 64, .008)
    for i in range(10):
        a = 2 * pi * i / 10
        rod("oak_dark", (x, y, z), (x, y + (r - .1) * math.cos(a), z + (r - .1) * math.sin(a)), .05, 8)
    rod("steel", (x - .45, y, z), (x + .45, y, z), .09, 16)
    lathe("bronze", [(0, -.16), (.2, -.16), (.22, 0), (.2, .16), (0, .16)], (x, y, z), Y90, sides=24)
    for s in (-1, 1):
        rod("rope", (x, y + s * (r - .05), z), (x, y + s * (r - .05), .4), .035, 8)


def drum(y, z, r, wide):
    """The winch: an oak drum wound with rope, a great gear at each end, the drive shaft's pinion below."""
    lathe("oak_dark", [(0, -wide / 2), (r, -wide / 2), (r * .92, 0), (r, wide / 2), (0, wide / 2)], (0, y, z), Y90, sides=48)
    for k in range(int(wide * .5 / .09)):
        tube("rope", (-wide * .25 + k * .09, y, z), (-wide * .25 + k * .09 + .075, y, z), r + .03, r - .08, 48, .02)
    for s in (-1, 1):
        kit.gear("iron_forged", 48, (r + .45) / 24, .14, (s * (wide / 2 + .12), y, z), Y90, spokes=8)
        for t in (-1, 1):
            kit.beam("oak", (s * (wide / 2 + .34), y + t * (r + .3), 0), (s * (wide / 2 + .34), y, z), .22, edge=.015)
    rod("steel", (-wide / 2 - .5, y, z), (wide / 2 + .5, y, z), .1, 16)


def arcade(w, d, high):
    """A stone foot with a pointed arch on every side."""
    for sx in (-1, 1):
        for sy in (-1, 1):
            kit.box("stone_cut", (.7, .7, high), (sx * w / 2, sy * d / 2, high / 2), edge=.04)
    for s in (-1, 1):
        kit.pointed_stones("stone_cut", w - .7, 0, .3, .45, (0, s * d / 2, high * .45), sharp=.85, stones=9)
        kit.pointed_stones("stone_cut", d - .7, 0, .3, .45, (s * w / 2, 0, high * .45), turned(0, 0, pi / 2), sharp=.85, stones=9)


def outlet(y):
    """Hopper, chute and belt out to the north."""
    kit.plate("oak", [(-.8, 0), (.8, 0), (.45, -.8), (-.45, -.8)], 1.4, (0, y - 2.6, 3.0), X90, edge=.01)
    kit.beam("oak_dark", (0, y - 2.0, 2.3), (0, y - 1.1, 1.15), .7, .08, edge=.01)
    belt_out("belt_out_1", 0, y, 1.45)


def shaft_in(half):
    with moving("main_shaft", (0, 0, SHAFT), spin="x", ratio=-1.0):
        shaft(half, (-half + .3, half - .3))
    for x in (-half + .3, half - .3):
        stand(x, 0, braced=True)
