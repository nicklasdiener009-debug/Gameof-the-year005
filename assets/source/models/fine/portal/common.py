"""Where things stand in the World Portal. Metres, x east, y north, z up; the way goes through along y.

A ring of twelve keystones stands in the plane y = 0 between two raking buttresses. Inside it ten leaves fold against a
twelve-sided frame and a sill leaf sinks into the floor (leaves.py).
On both faces of the stone ring toothed hoops carry the seven planets. The shaft enters each buttress foot, goes by
bevel wheels out to an upright shaft at every corner, and worms on those turn the pinions of the hoops.
"""
import kit
import make as builder
from parts.machine import *

builder.GRID = .6                       # a building of 20 m: shade needs no points every 9 cm

CZ = 6.9                                # middle of the ring
IN, OUT = 5.75, 6.95                    # stone ring
FLOOR = 1.8
HOOP_R = (6.84, 6.66, 6.48, 6.30)       # from the one next to the stone outwards
HOOP_Y = (.58, .69, .80, .91)
PINION = 48
HINGE = 5.52                            # middle of the ring to the hinge shafts of the leaves
SEG = HINGE / 3
FOLD = 87                               # degrees each part of a leaf turns from shut
SPREAD = .08                            # the folded parts stand this much further apart
SLAT = 1.02
T15, T30 = math.tan(pi / 12), math.tan(pi / 6)
WEDGES = [-45 + 30 * i for i in range(10)]     # angle of each leaf's middle; the two below are the sill leaf
TEETH = 432
SHAFT_X, SHAFT_Y = 7.4, 2.0             # the upright shafts of the worms
PIN_X = 6.9                             # axles of the pinions
# face (-1 south), hoop, side (-1 west), above the middle or below, how many turns of the upright shaft per turn of the pinion
DRIVES = [(-1, 0, -1, 1, 4), (-1, 1, -1, -1, 8), (-1, 2, 1, 1, 12), (-1, 3, 1, -1, 24),
          (1, 0, -1, 1, 6), (1, 1, 1, 1, 3), (1, 2, -1, -1, 24)]


def at_angle(r, a, y=0.0):
    """A point of the ring: angle from east, upwards."""
    return V((r * math.cos(a), y, CZ + r * math.sin(a)))


def circle_path(r, y=0.0, n=96, z=CZ):
    return [V((r * math.cos(a), y, z + r * math.sin(a))) for a in (2 * pi * i / n for i in range(n))]


def star(r, inner=.42, points=8, turn=pi / 2):
    return [((r if i % 2 == 0 else r * inner * (1 if i % 4 == 1 else 1.0)) * math.cos(turn + pi * i / points),
             (r if i % 2 == 0 else r * inner) * math.sin(turn + pi * i / points)) for i in range(2 * points)]


ALIKE = {"iron_cast": "iron_forged", "oak": "iron_forged", "oak_dark": "iron_forged", "enamel_white": "steel"}     # few surfaces


def light():
    import bpy
    for thing, _ in kit.parts:
        if thing.name.split(".")[0] in ALIKE:           # the name says the surface when the parts are joined
            thing.name = ALIKE[thing.name.split(".")[0]]
        for i, m in enumerate(thing.data.materials):
            if m and m.name in ALIKE:
                thing.data.materials[i] = bpy.data.materials.get(ALIKE[m.name]) or bpy.data.materials.new(ALIKE[m.name])
        for m in thing.modifiers:
            if m.type == "BEVEL":
                m.segments = 1
