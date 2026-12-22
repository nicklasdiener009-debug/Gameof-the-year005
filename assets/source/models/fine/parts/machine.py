"""What every machine needs, in one place: import from here, not from another machine.

    from parts.machine import *        also brings kit and parts.shared

Shaft at height 1.5 from west to east:
    with moving("main_shaft", (0, 0, SHAFT), spin="x", ratio=-1.0):
        shaft(2.5, (-2.265, 2.265))                 half the width of the machine, places of the bearings
    for x in (-2.265, 2.265):
        stand(x, 0, braced=True)                    posts with bronze shells; braced ones are .84 m long along y
Belts, whose surface lies at height 1.0:
    belt_in("belt_in_1", 0, -3.5, .85)              x and y of the opening, how far it reaches in: .45 + n * .10
    belt_out("belt_out_1", 0, 3.5, .85)
A belt gives nodes that move by themselves when the machine's moves.py hands them on, see `belt_moves`.
"""
from hearth.drive import (SHAFT, YZ, arch_bar, band, bent, bevel, board, collar, coupling, curved_spokes, foot_stone, footstep, forged_arch, hull, leather,
                          long_hole, oil_cup, small_bearing, stack, stand, stopped, twist, wedge)
from hearth.frame import carved, curl, drawn as drawn_end, forged, key, tusk
from parts import belt_end, belt_trestle, moves as belt_rules
from parts.shared import *

BELT_WAY = .8        # metres a belt end runs in one turn of the shaft: goods lie that far apart


def shaft(half, bearings, close=()):
    """Eight-sided forged shaft with both couplings, round and bright in its bearings. Stands inside moving(...) at height
    SHAFT. close: bearings without rings beside them, where a wheel is near."""
    turns = [(x - .0725, x + .0725) for x in sorted(bearings)]
    edges = [.04 - half] + [e for pair in turns for e in pair] + [half - .04]
    r = .0465
    for a, b in zip(edges[::2], edges[1::2]):
        lathe("iron_forged", [(0, a), (r - .003, a), (r, a + .004), (r, b - .004), (r - .003, b), (0, b)], turn=Y90 @ turned(0, 0, pi / 8), sides=8, edge=.0025, rounds=1)
    for a, b in turns:
        lathe("steel", [(.045, a - .002), (.045, b + .002)], turn=Y90, sides=32)
    for side in (-1, 1):
        coupling(side, half)
    for x in bearings:
        for s in (-1, 1):
            if x not in close and abs(x + s * .1) < half - .2:          # outside, the hubs of the couplings do it
                collar(x + s * .097, 0, 0, (1, 0, 0), .046, .030, .015)


def belt_in(name, x, y, long=.45, surface="oak", north=True, trestle=True):
    """The last piece of a belt that arrives, from the opening at x, y. north: it runs north, otherwise south."""
    with placed((x, y, 0), None if north else turned(0, 0, pi)):
        belt_end.make(name, surface, long)
        if trestle:
            with placed((0, .15, 0)):
                belt_trestle.make()


def belt_out(name, x, y, long=.45, surface="oak", north=True, trestle=True):
    """The first piece of a belt that leaves through the opening at x, y."""
    with placed((x, y, 0), turned(0, 0, pi) if north else None):
        belt_end.make(name, surface, long, start=True)
        if trestle:
            with placed((0, .15, 0)):
                belt_trestle.make()


def belt_moves(name, does, rest, film=True):
    """The Row of a node that belongs to a belt, None for others. For special() in a machine's moves.py. The end of a belt
    inside a machine runs by the shaft."""
    row = belt_rules.special(name, does, rest, film)
    if row:
        row.turns *= belt_rules.LONG / BELT_WAY
    return row
