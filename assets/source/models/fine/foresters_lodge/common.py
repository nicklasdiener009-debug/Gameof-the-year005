"""What the four areas of the lodge share: nodes that stand where moves.py has them, small bearings, ropes, colours."""
import kit
from foresters_lodge import moves as m
from hearth.drive import small_bearing
from parts.house import *
from parts.machine import *


def own(name):
    """A moving node of the lodge, built where it stands when the drive begins."""
    place = m.place(name)[0]
    return moving(name, place.translation, place.to_3x3().to_4x4(), worked=1)


def calm():
    """Eight surfaces are the limit: the dark oak of pegs and drums is oak here."""
    for thing, _ in kit.parts:
        if thing.name.startswith("oak_dark"):
            thing.name = "oak"
    bpy.data.materials.get("oak") or bpy.data.materials.new("oak")


def pillow(x, y, z, way, low=0.0, bore=.026, wide=.085, stone=True):
    """A small bearing on an oak post: forged eye with a bronze bush. way: the direction of its shaft."""
    foot = low
    if stone:
        stack("stone_cut", [(0, low), (0, low + .07), (.012, low + .085), (.020, low + .10)], wide + .10, wide + .10, (x, y, 0), rounds=1)
        foot = low + .10
    top = z - bore - .034
    if top - foot > .05:
        timber("oak", (x, y, foot), (x, y, top), wide, wide, .010, min(.05, (top - foot) * .2))
    turn = turned(0, 0, 0) if abs(way[1]) > .5 else turned(0, 0, pi / 2)
    with placed((x, y, z), turn):                           # the shaft runs along y here
        r = bore + .021
        plate("iron_forged", [(-.070, -bore - .034), (.070, -bore - .034), (.070, -bore - .022), (r + .004, -bore - .012)] + [(r * math.cos(a), r * math.sin(a)) for a in (pi * i / 12 for i in range(13))] + [(-r - .004, -bore - .012), (-.070, -bore - .022)],
              .050, turn=X90, holes=[circle(bore + .008, 24)], edge=.003, rounds=1)
        lathe("bronze", [(bore, -.031), (bore + .013, -.031), (bore + .013, -.026), (bore + .008, -.025), (bore + .008, .025), (bore + .013, .026), (bore + .013, .031), (bore, .031), (bore, -.031)], turn=X90, sides=24)
        for s in (-1, 1):
            bolt((s * .058, 0, -bore - .022), None, .016)


def cord(a, b, radius=.011, sides=8):
    """Rope of rawhide."""
    rod("leather", a, b, radius, sides, edge=0)


def pulley(surface, radius, wide, place, turn, spokes=5, bore=.045, hub=.075):
    """A light wheel for a flat strap: rim a little higher in the middle, flat curved spokes."""
    with placed(place, turn):
        w = wide / 2
        lathe(surface, [(radius - .022, -w), (radius - .004, -w), (radius, 0), (radius - .004, w), (radius - .022, w), (radius - .022, -w)], sides=64)
        if spokes:
            curved_spokes(spokes, hub * .8, radius - .016, .014, bend=.42, slim=.022, wide=(.044, .056))
        else:
            tube(surface, (0, 0, -w * .8), (0, 0, w * .8), radius - .016, bore, 32, edge=0)
        lathe(surface, [(bore, -w * 1.1), (hub * .9, -w * 1.1), (hub, -w * .9), (hub, w * .9), (hub * .9, w * 1.1), (bore, w * 1.1), (bore, -w * 1.1)], sides=28, edge=.002)
