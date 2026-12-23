"""How the Clockwork Assembler moves, see ../moves.py. One round of eight turns sets one movement together:
0 to .4 the slowest part arrives (the springs) while the others wait, .4 to .6 all arms swing over at once, .6 to .75
the ram presses, .65 to 1 the queues close up, .75 to .95 the arms go back and the movement rides out north."""
import math

from mathutils import Matrix

from clockwork_assembler import body
from moves import Row, moved
from parts.machine import belt_moves

PERIOD = 8
pi = math.pi


def ramp(u, a, b):
    return min(1.0, max(0.0, (u - a) / (b - a)))


def ease(u, a, b):
    t = ramp(u, a, b)
    return t * t * (3 - 2 * t)


def angle(u):
    return pi * (ease(u, .4, .6) - ease(u, .76, .96))


def shift(rest, x=0.0, y=0.0, z=0.0):
    return Matrix.Translation((x, y, z)) @ rest


def special(name, does, rest, film=True):
    row = lambda key, place: Row(key, PERIOD, place)
    for i, (k, c, t) in enumerate(body.ARMS):
        pivot, turn, r = body.arm_frame(i)
        if name == f"arm_{k}":
            return row(name, lambda u: (moved(rest, axis="y", angle=-angle(u)), 1.0))
        if name == f"hand_{k}":
            return row(name, lambda u, r=r: (moved(rest, x=r * (math.cos(angle(u)) - 1), z=r * math.sin(angle(u))), 1.0))
        if name == f"pinion_{k}":
            return row(name, lambda u: (moved(rest, axis="y", angle=2 * angle(u)), 1.0))
        if name == f"held_{k}":
            out = (c - t).normalized()

            def held(u, out=out, r=r, k=k):
                a = angle(min(u, .6))
                d = r * (math.cos(a) - 1)
                if k == "s":            # arrives from the edge
                    back = -2.8 * (1 - ramp(u, 0, .4))
                    return shift(rest, out.x * d, out.y * d + back, r * math.sin(a)), 1.0 if u < .65 else 0.0
                return shift(rest, out.x * d, out.y * d, r * math.sin(a)), 1.0 if u < .65 else 0.0
            return row(name, held)
    if name.startswith("queue_"):
        k = int(name.rsplit("_", 1)[1])
        start = rest.translation.y
        goal = body.ARMS[0][1].y - body.PITCH * (k - 1)
        # the last one comes in over the edge
        return row(name, lambda u: (shift(rest, y=(goal - start) * ramp(u, .65, 1.0)), 1.0 if k < 5 or u >= .65 else 0.0))
    if name == "product":
        way = 6.0 - body.TABLE.y - .5
        return row(name, lambda u: (shift(rest, y=way * ramp(u, .76, .99)), 1.0 if .62 <= u < .995 else 0.0))
    if name == "ram":
        down = body.RAM - body.TABLE.z - .42
        return row(name, lambda u: (shift(rest, z=-down * (ease(u, .6, .66) - ease(u, .68, .76))), 1.0))
    if name.startswith("flag_"):
        def up(u, k=name[-1]):
            if k == "s":
                return 1 - ease(u, .36, .4) + ease(u, .65, .7)
            return 0.0
        return row(name, lambda u: (shift(rest, z=.6 * up(u)), 1.0))
    return belt_moves(name, does, rest, film)


def split(thing, film=True):
    return None
