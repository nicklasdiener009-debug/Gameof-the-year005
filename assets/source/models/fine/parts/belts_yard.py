"""Both belts to the hearth, for pictures: ore comes in along x 0 from the south, bars go out to the north.

The joints lie at y -2.5 and 2.5, the edges of the hearth's footprint, and on every metre from there.
"""
from parts import belt_end, belt_straight, belt_trestle
from parts.shared import *
from hearth.props import heap, lump


def row(name, first, last, legs, surface, early=.45, late=.45):
    """A belt whose joints lie on every metre from y `first` to y `last`, with a drum beyond both. 0: no drum there."""
    if early:
        with placed((0, first, 0), turned(0, 0, pi)):
            belt_end.make(f"{name}_start", surface, early, start=True)
    for i in range(round(last - first)):
        with placed((0, first + i, 0)):
            belt_straight.make(f"{name}_{i + 1}", surface)
    if late:
        with placed((0, last, 0)):
            belt_end.make(f"{name}_end", surface, late)
    for y in legs:
        with placed((0, y, 0)):
            belt_trestle.make()


def bar(heat):
    """Cast bar, 0.50 x 0.11 x 0.08, wide side down. A cooling one is dark outside, the glow is left in its seams."""
    def ring(z, less):
        x, y, c = .055 - less, .25 - less, .010
        return [(x - c, -y, z), (x, c - y, z), (x, y - c, z), (x - c, y, z), (c - x, y, z), (-x, y - c, z), (-x, c - y, z), (c - x, -y, z)]
    rows = [ring(0, .003), ring(.004, 0), ring(.074, .013), ring(.080, .019), ring(.080, .026), ring(.0765, .030)]
    n = len(rows)
    mesh = raw([p for r in rows for p in r], [tuple(range(7, -1, -1)), tuple(range(8 * n - 8, 8 * n))]
               + [(i * 8 + q, i * 8 + (q + 1) % 8, i * 8 + 8 + (q + 1) % 8, i * 8 + 8 + q) for i in range(n - 1) for q in range(8)])
    finish(mesh, "iron_cast", None, 0, grain=1)
    # The edges go dark first, the middle of each face last.
    def field(x, y, place, turn):
        plate("hot_red", [(-x, -y), (x, -y), (x * 1.12, 0), (x, y), (-x, y), (-x * 1.12, 0)], .0014, place, turn, edge=0)
    if heat:
        field(.012 + .010 * heat, .10 + .11 * heat, (0, 0, .0766), None)
    if heat > .5:
        lean = math.atan2(.013, .070)
        for s in (-1, 1):
            field(.024, .215, (s * .0487, 0, .038), turned(0, s * (pi / 2 - lean)))
    teeth = [(q * math.cos(a), q * math.sin(a)) for i in range(8) for f, q in ((-.3, .013), (-.18, .0175), (.18, .0175), (.3, .013)) for a in (2 * pi * (i + f) / 8,)]
    plate("iron_cast", teeth, .004, (0, 0, .0785), holes=[circle(.006, 10)], edge=0)        # the maker's gear


def make():
    row("belt_in", -5.5, -2.5, (-5.75, -4.75, -3.25), "oak", late=0)               # hearth/belts.py goes on from here
    row("belt_out", 2.5, 5.5, (3.25, 4.25, 5.75), "iron_forged", early=0)
    d = dice()
    # A stream of ore as the carts tip it: long heaps with thin places between. One node for each stretch,
    # which the belt carries on.
    first, each = -5.60, .326
    ground = lambda x, y: 0
    for k in range(10):
        full = (.95, .75, 1, .55, .9, 1, .5, .85, .95, .6)[k]
        sizes = [.040 + .080 * d.random() ** 1.7 for _ in range(round(19 * full))] + [d.uniform(.11, .14)] * (1 + (full > .8))

        def spot(r):
            return d.triangular(-.245 + r, .245 - r, 0), d.uniform(-.5, .5) * (each - .01)
        with moving(f"ore_{k + 1}", (0, first + each * (k + .5), 1.0), slide="y", way=1):
            for place, size in heap(sizes, spot, ground):
                lump(place - V((0, 0, size * .06)), size)
    for i, (y, heat) in enumerate(((2.80, 1), (3.60, .4), (4.40, 0), (5.20, 0))):
        with moving(f"bar_out_{i + 1}", (d.uniform(-.012, .012), y, 1.0), turned(0, 0, d.uniform(-.03, .03)), slide="y", way=1, heat=heat):
            bar(heat)
