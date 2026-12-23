"""Where the axles and pins of the Blackfire engine stand, metres. All axles run along x."""
import math

PIVOT_Y, PIVOT_Z = -1.0, 19.0
ARM, THROW = 7.0, 2.0
M, PINION, WHEEL = .24, 16, 48
CRANK_Y = 6.0
CRANK_Z = 1.5 + math.sqrt((M * (PINION + WHEEL) / 2) ** 2 - CRANK_Y ** 2)
ROD = PIVOT_Z - CRANK_Z
SIDES = {"a": (-10.0, 0.0), "b": (-5.2, .25), "c": (5.2, .5), "d": (10.0, .75)}   # x of a beam, its crank in rounds


def pin(u):
    a = 2 * math.pi * u
    return CRANK_Y + THROW * math.cos(a), CRANK_Z + THROW * math.sin(a)


def beam(u):
    """Tilt of a beam, rear end up positive, that keeps its connecting rod its length."""
    y, z = pin(u)
    low, high = -.8, .8
    for _ in range(40):
        t = (low + high) / 2
        far = math.hypot(PIVOT_Y + ARM * math.cos(t) - y, PIVOT_Z + ARM * math.sin(t) - z)
        low, high = (t, high) if far < ROD else (low, t)
    return t


def lean(u):
    y, z = pin(u)
    t = beam(u)
    return math.atan2(PIVOT_Z + ARM * math.sin(t) - z, PIVOT_Y + ARM * math.cos(t) - y)
