"""Where the axles and pins of the oil fire engine stand, metres. All axles run along x."""
import math

PIVOT_Y, PIVOT_Z = -.5, 10.0
ARM = 3.5                        # from the pivot to either end of a beam
CRANK_Y, CRANK_Z = 3.0, 1.5 + math.sqrt(3.84 ** 2 - 3.0 ** 2)
THROW = 1.0
ROD = PIVOT_Z - CRANK_Z          # length of a connecting rod
M, PINION, WHEEL = .12, 16, 48   # one round of the great wheel in three turns of the shaft
SIDES = {"west": (-1.7, 0.0), "east": (1.7, .25)}      # x of each beam and where its crank stands, in rounds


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
    """Angle of the connecting rod seen along x."""
    y, z = pin(u)
    t = beam(u)
    return math.atan2(PIVOT_Z + ARM * math.sin(t) - z, PIVOT_Y + ARM * math.cos(t) - y)
