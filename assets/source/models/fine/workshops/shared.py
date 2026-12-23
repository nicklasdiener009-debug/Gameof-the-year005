"""What the workshop machines share: the drive shaft that runs through them, its stands, the heart in its cage.

The smith's and carpenter's shapes come from the hearth, so that every machine looks as if one guild had built it:

    from workshops.shared import *

    hewn_beam brace carved forged curl drawn band key twisted peg      oak and forged bars (hearth/frame.py)
    wedge collar oil_cup bevel curved_spokes stopped stack twist forged_arch foot_stone small_bearing (hearth/drive.py)
"""
from hearth import drive, frame
from hearth.drive import (bevel, collar, curved_spokes, foot_stone, forged_arch, oil_cup, small_bearing, stack, stopped,
                          twist, wedge)
from hearth.frame import band, brace, carved, curl, drawn, eight, forged, hewn_beam, key, loft, peg, thin_end, twisted
from kit import *

SHAFT = 1.5                     # height of the drive shaft


def main_shaft(half, bearings, carried=None, name="main_shaft"):
    """The shaft from west (-half) to east (half) at y 0, with a claw coupling at each end. bearings: the x of its
    bearings, without the two outer ones, which stand .235 inside the ends. carried(): gears, cams and collars that
    turn with it; x runs along the shaft, 0, 0, 0 is the middle of the machine at the shaft's height."""
    places = [-half + .235, *sorted(bearings), half - .235]
    with moving(name, (0, 0, SHAFT), spin="x", ratio=-1.0):
        edges = [-half + .04] + [e for x in places for e in (x - .0725, x + .0725)] + [half - .04]
        for a, b in zip(edges[::2], edges[1::2]):
            r = .0465
            lathe("iron_forged", [(0, a), (r - .003, a), (r, a + .004), (r, b - .004), (r - .003, b), (0, b)], turn=Y90 @ turned(0, 0, pi / 8), sides=8, edge=.0025, rounds=1)
        for x in places:
            lathe("steel", [(.045, x - .0745), (.045, x + .0745)], turn=Y90, sides=32)
        for x in places[1:-1]:
            for s in (-1, 1):
                collar(x + s * .097, 0, 0, (1, 0, 0), .046, .030, .015)
        for s in (-1, 1):
            with placed((s * (half - 3), 0, 0)):
                drive.coupling(s)
        if carried:
            carried()
    for x in (places[0], places[-1]):
        outer_stand(x)
    return places


def outer_stand(x):
    """The oak stand with two curved braces on a stone foot, close behind a coupling."""
    s = -1 if x < 0 else 1
    with placed((x - s * drive.END, 0, 0)):
        drive.stand(s * drive.END, 0)


def inner_stand(x, foot=0.0):
    """A stand on the floor, or a slim one on a stone base whose top lies at `foot` (over 0)."""
    x0 = 2.1 if not foot else 1.165
    with placed((x - x0, 0, 0)):
        drive.stand(x0, foot)


def heart(face, turn=0.0):
    """The key part in its cage. face: the point on a post's flat side that its strap covers, at the height of the
    heart; turn: 0 when that side looks west, a quarter (pi / 2) when it looks south."""
    behind = V((1.37, frame.PS, frame.KEY[2]))
    with placed(face, turned(0, 0, turn)), placed(-behind):
        frame.key_cage()
        frame.key_clock()
