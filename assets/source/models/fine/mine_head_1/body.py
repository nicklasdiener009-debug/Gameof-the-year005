"""Timber Mine Head, 7 x 7 x 9 m. A great rope wheel turns to and fro in a pointed oak frame under a hood of straw.
Two buckets hang from it like the weights of a clock: one comes up full and is laid over into the hopper, the other goes
down for more. See laws.py for the way of the force and of the ore. x east, y north, z up, metres.
"""
from kit import mark
from mine_head_1 import chute, frame, winding
from mine_head_1.laws import *

# it is dark in the wells
SOOT = [((s * LANE, YB, z), 1.0, 1.0) for s in (-1, 1) for z in (-1.4, -1.0, -.6)]


def make():
    frame.make()
    winding.make()
    chute.make()
    mark("port_belt_out_1", (0, 3.5, 1.0))
    mark("port_drive", (-3.5, 0, SHAFT))
    mark("port_drive_2", (3.5, 0, SHAFT))
    mark("way_out_1_1", (0, 1.55, 1.0))
    mark("way_out_1_2", (0, 3.5, 1.0))
    mark("slot_tool", (0, YB, 3.0))
    mark("slot_drive", (1.6, 0, SHAFT))
    mark("slot_mount", (1.78, -1.90, 2.0))
