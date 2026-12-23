"""How the Timber Mine Head moves, see ../moves.py; the laws themselves stand in laws.py."""
import math

from mathutils import Matrix

import kit
from mine_head_1 import laws
from moves import Row
from parts.machine import belt_moves

PERIOD = laws.PERIOD


def at(x, y, z, angle=0.0, axis="Y"):
    return Matrix.Translation((x, y, z)) @ Matrix.Rotation(angle, 4, axis)


def special(name, does, rest, film=True):
    side, L = does.get("side", 0), laws
    lane = L.YB + side * L.APART

    def row(place, turns=PERIOD):
        return Row(name, turns, lambda u: place(u * turns))
    if name == "rope_wheel":
        return row(lambda T: (at(0, L.YB, L.AXLE, L.wheel(T)), 1.0))
    if name == "rack":
        return row(lambda T: (at(0, L.RACK_Y, L.AXLE + L.rack(T)), 1.0))
    if name == "rod":
        return row(lambda T: (at(L.rod(T)[0], L.RACK_Y, L.rod(T)[1], L.rod(T)[2]), 1.0))
    if name.startswith("bail_"):
        return row(lambda T: (at(side * L.HINGE, lane, L.hinge(T, side)), 1.0))
    if name.startswith("bucket_"):
        return row(lambda T: (at(side * L.HINGE, lane, L.hinge(T, side), -side * L.tilt(L.hinge(T, side))), 1.0))
    if name.startswith("rope_"):        # a length of rope: it goes up with the bucket and ends where the wheel takes it over
        def place(T):
            z = L.hinge(T, side) + L.EYE + does["above"]
            return at(side * L.LANE, lane, min(z, L.AXLE - .001)), min(1.0, max(0.0, (L.AXLE - z) / does["length"]))
        return row(place)
    if name.startswith("ore_"):
        def place(T):
            x, y, z, lean, roll, size = L.lump(side, does["number"], T - L.TIP[side], film)
            return at(x, y, z, roll, "X") @ Matrix.Rotation(lean, 4, "Y"), size
        return row(place)
    if name.startswith("goods_"):       # on the belt, for the film
        def place(T):
            y, z = L.belt((T - L.LANDS) % 1 + does["number"])
            return at(0, y, z), 1.0 if film and y < 3.5 - L.LUMP else 0.0
        return row(place, 1)
    if name == "gate":
        return row(lambda T: (at(0, *L.GATE_AT, pi_half * L.gate(T), "X"), 1.0), 4)
    if name == "gate_arm":
        return row(lambda T: (at(0, *L.GATE_AT, L.arm(T), "X"), 1.0), 1)
    if name == "gate_pawl":
        x, r, a = does["pin"]
        return row(lambda T: (at(0, *L.GATE_AT, L.arm(T), "X") @ kit.at((x, r * math.cos(a), r * math.sin(a))) @ kit.turned(-.32 * L.pawl_lift(T)), 1.0), 1)
    if name == "gate_rod":
        def place(T):
            y, z = L.eccentric(T)
            a = L.arm(T)
            dy, dz = L.GATE_AT[0] + L.ARM * math.cos(a) - y, L.GATE_AT[1] + L.ARM * math.sin(a) - z
            return at(L.ECC_X, y, z, math.atan2(-dy, dz), "X"), 1.0
        return row(place, 1)
    if name == "clapper":
        return row(lambda T: (at(L.BELL[0], L.BELL[1], L.CLAP, L.clapper(T)), 1.0))
    return belt_moves(name, does, rest, film)


pi_half = math.pi / 2


def split(thing, film=True):
    return None
