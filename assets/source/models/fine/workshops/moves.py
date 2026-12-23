"""Movements that several workshop machines share. A machine's own moves.py asks here for what it doesn't know itself:

    from workshops.moves import shared
    def special(name, does, rest, film=True):
        ...
        return shared(name, does, rest, film)
"""
import math

from moves import Row, moved

pi, rad = math.pi, math.radians
PERIOD = 1


def soft(t):
    t = min(1, max(0, t))
    return t * t * (3 - 2 * t)


def strike(u, up=.68, down=.80, bounce=.03):
    """A thing that a cam lifts and lets fall: 0 lying, 1 highest. Slowly up, free fall, a small dead rebound, rest."""
    if u < up:
        return soft(u / up) if up else 1
    if u < down:
        return 1 - ((u - up) / (down - up)) ** 2
    t = (u - down) / .08
    return bounce * 4 * t * (1 - t) if t < 1 else 0.0


def dwell(u, count, moving_share=.35):
    """Turns done after u of one step of a wheel that goes on by 1 / count and then stands: 0 to 1 / count."""
    return soft(u / moving_share) / count if u < moving_share else 1 / count


def shared(name, does, rest, film=True):
    if name == "heart_balance":
        return Row(name, 1, lambda u: (moved(rest, axis=does["swing"], angle=rad(does["amount"]) * math.sin(2 * pi * u)), 1.0))
    if "swing" in does and "amount" in does and "ratio" in does:      # to and fro on a crank, degrees
        ratio, phase = does["ratio"], does.get("phase", 0)
        return Row(name, 1 / abs(ratio), lambda u: (moved(rest, axis=does["swing"], angle=rad(does["amount"]) * (math.sin(2 * pi * (u + phase)) - math.sin(2 * pi * phase))), 1.0))
    if "strikes" in does:                                             # lifted by a cam, falls: degrees round an axis, or metres up
        ratio, phase = does["ratio"], does.get("phase", 0)
        lift = lambda u: does["amount"] * strike((u + phase) % 1)
        first = lift(0)
        if does["strikes"] == "up":
            return Row(name, 1 / abs(ratio), lambda u: (moved(rest, z=lift(u) - first), 1.0))
        return Row(name, 1 / abs(ratio), lambda u: (moved(rest, axis=does["strikes"], angle=rad(lift(u) - first)), 1.0))
    if "way" in does:           # a belt end that belongs to the machine: one slat for an eighth of a turn, like the hearth's
        if "radius" in does and "pitch" not in does:
            return Row(name, 1, lambda u: (moved(rest, axis="x", angle=does["way"] * 2 * pi * u), 1.0))
        way = does["pitch"] * does["way"]
        if "radius" in does:
            return Row(name, 1 / 8, lambda u: (moved(rest, axis="x", angle=way / does["radius"] * u), 1.0))
        return Row(name, 1 / 8, lambda u: (moved(rest, y=way * u), 1.0))
    return None


def split(thing, film=True):
    return None
