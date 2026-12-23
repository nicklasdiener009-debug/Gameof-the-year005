"""How the alarm bell moves, see ../moves.py. Here T counts seconds since the bell began to ring, because all of it runs in the state
`ringing` only: a ratio of 1 is one round a second.

The bell swings once to and fro in three seconds, 68 degrees to each side. The clapper stays behind and meets the bow on the side
the bell comes from. A hammer falls whenever the bell hangs straight, one after the other.
"""
import math

from mathutils import Matrix, Vector

from alarm_bell import shutters, works
from alarm_bell.bell import WHEEL_R
from alarm_bell.frame import AXLE
from moves import Row, moved

pi, rad = math.pi, math.radians
PERIOD = 144
SWING, ROUND = rad(68), 3.0
STEP = works.TURN / works.CAMS              # seconds from pin to pin


def bell_angle(u):
    return SWING * math.sin(2 * pi * u)


def clapper_angle(u):
    """Against the bell: it lies on the bow on one side until the bell comes back, then flies over."""
    most, t = rad(18.2), (u + .19) % 1
    side = 1 if t < .5 else -1
    v = (t % .5) / .5
    fly = min(1, v / .30)
    return side * most * (-math.cos(pi * fly) if fly < 1 else 1 - .05 * math.exp(-16 * (v - .30)) * abs(math.sin(40 * (v - .30))))


def lift(u):
    """How far a lever has been lifted, 0 to 1, u since the pin let go. The pin takes it slowly up, the spring throws it back."""
    fall = .055
    if u < fall:
        return 1 - (u / fall) ** 2
    if u < fall + .10:
        return .06 * math.sin(pi * (u - fall) / .10)
    return works_angle(u) / works.LIFT


def works_angle(u):
    """Angle of the lever on its pin: the pin is u of a step on its way to where it lets go."""
    a = works.LET_GO + 2 * pi / works.CAMS * (1 - u)                # the drum turns against the angle: it comes from below
    p = works.DRUM + Vector((0, math.cos(a), math.sin(a))) * works.PIN_R - works.LEVER
    return max(0.0, min(works.LIFT, math.atan2(p.z, p.y) - works.ENTRY)) if p.length <= works.SHORT + 1e-4 else 0.0


def hammer_angle(t):
    """The lever's long end and the hammer's tail go the same way."""
    return math.asin(works.LONG * math.sin(t) / works.TAIL)


def special(name, does, rest, film=True):
    if name == "bell_swinging":
        return Row(name, ROUND, lambda u: (moved(rest, axis="y", angle=bell_angle(u)), 1.0))
    if name == "clapper_swinging":
        axle = Matrix.Translation((0, 0, AXLE))
        return Row(name, ROUND, lambda u: (axle @ Matrix.Rotation(bell_angle(u), 4, "Y") @ axle.inverted() @ moved(rest, axis="y", angle=clapper_angle(u)), 1.0))
    if name == "bell_rope_swinging":
        return Row(name, ROUND, lambda u: (moved(rest, z=(WHEEL_R - .012) * bell_angle(u)), 1.0))
    if name.startswith("shutter_") and does.get("once"):
        ring = name.startswith("shutter_ring")
        turn = -rad(shutters.SWING) * shutters.PIN_T / shutters.RING_T if ring else rad(shutters.SWING)
        if film:                        # open once, stay open, shut again as the film ends, so that it loops without a jump
            return Row(name, PERIOD, lambda u: (moved(rest, axis="z", angle=turn * opened(min(u, 1 - u) * PERIOD)), 1.0))
        return Row(name, 1.0, lambda u: (moved(rest, axis="z", angle=turn * opened(u)), 1.0))
    if "row" in does:
        phase = (.5 * does["row"]) % 1
        kind = name[:-len("_1_ringing")]
        if kind == "lever":
            return Row(name, STEP, lambda u: (moved(rest, axis="x", angle=lift(u) * works.LIFT), 1.0), phase)
        if kind == "hammer":
            return Row(name, STEP, lambda u: (moved(rest, axis="x", angle=hammer_angle(lift(u) * works.LIFT)), 1.0), phase)

        def rod(u):
            t = lift(u) * works.LIFT
            off = Vector((rest.translation.x, 0, 0))
            a, b = works.lever_end(t) + off, works.tail_end(hammer_angle(t)) + off
            return Matrix.Translation(a) @ Matrix.Rotation(math.atan2(-(b - a).y, (b - a).z), 4, "X"), 1.0
        return Row(name, STEP, rod, phase)
    return None


def opened(u):
    """The shutters fly open and spring back a little at the end."""
    t = u / .7
    return t * t * (3 - 2 * t) * 1.0 if t < 1 else 1 - .03 * math.sin(pi * min(1, (t - 1) / .25)) if t < 1.25 else 1.0


def split(thing, film=True):
    return None
