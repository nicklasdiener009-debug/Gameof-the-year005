"""Numbers of the water intake, in metres, and the curves that more than one file needs.

The wheel is a ring without spokes, so that the drive shaft can run straight through it, over the middle of the well. Two
pinions on the shaft work in teeth on the inside of the ring, at its lowest place; the ring hangs over two pairs of rollers.
Everything turns the same way: 15 teeth in 180 give 1 : 12, the rollers turn 5/6 round for one of the shaft.
"""
import math

SHAFT = 1.5
MODULE, PINION, RING = .028, 15, 180
PITCH = RING * MODULE / 2                               # 2.52
MIDDLE = SHAFT - PINION * MODULE / 2 + PITCH            # height of the wheel's middle: 3.81
CUPS, PINS = 24, 3.20                                   # buckets, radius of the circle of their pins
RIM, TEETH, RAIL = .400, .462, .520                     # how far from the middle: pierced ring, toothed ring, rail for the rollers
TRACK = 2.585                                           # inner radius of the rail
ROLLER = TRACK / 10                                     # 1/12 * 10 = 5/6 round
HANG, GUIDE = math.radians(30), math.radians(110)       # where the rollers stand, from the top

WATER, WELL, WALL, KERB = .62, 2.25, 2.60, .80          # level, inner and outer radius, height of the well head
PAVE = .10
ARCH, THICK, BAND = .780, .150, .230                    # the two oak arches: how far from the middle, along x, across the grain
CLEAR, SPRING, FOOT = 7.0, 1.30, .74                    # clear width, where they start to bend, top of the foot stone
COLLAR = 5.72                                           # top of the beam that carries the rollers and the launder
BEAM = 1.00                                             # the beams over the well stand so far from the middle

LEVER, KNOB, TRAIL = .200, .030, math.radians(35)       # the lever that tips a bucket trails behind the pin; its small roller
FULL = math.radians(106)
TOWER = (-2.5, 4.12)
LAUNDER = [(.27, .05), (-1.30, .05), (TOWER[0] + .10, TOWER[1] - .25)]


def smooth(a, b, x):
    t = min(1, max(0, (x - a) / (b - a)))
    return t * t * (3 - 2 * t)


def tilt(f):
    """How far a bucket is tipped (round x, its mouth to the south) when its pin stands f degrees past the top."""
    f = (f + 180) % 360 - 180
    return FULL * (smooth(-6, 5, f) - smooth(8, 21, f))


def pin(f):
    """Place of the pin f degrees past the top: (north, up)."""
    a = math.radians(f)
    return PINS * math.sin(a), MIDDLE + PINS * math.cos(a)


def knob(f):
    """Middle of the small roller on the lever; a curved rail above it presses it down."""
    (y, z), a = pin(f), TRAIL - tilt(f)
    return y - LEVER * math.cos(a), z + LEVER * math.sin(a)


def lip(f):
    """Where the water leaves the bucket."""
    (y, z), a = pin(f), tilt(f)
    p, q = -.170, -.065
    return y + p * math.cos(a) - q * math.sin(a), z + p * math.sin(a) + q * math.cos(a)


def fill(f):
    """The share of water in a bucket: it fills in the well, comes up full and is empty again past the top."""
    f = f % 360
    if f < 180:
        return 1 - smooth(-3, 6, f)
    return 1.0 if 185 < f < 357 else smooth(180, 185, f) if f <= 185 else 1 - smooth(-3, 6, f - 360)


def limb(z):
    """Inner edge of an arch at this height: how far it stands from the middle."""
    return CLEAR / 2 if z < SPRING else math.sqrt(CLEAR ** 2 - (z - SPRING) ** 2) - CLEAR / 2


def channel(share):
    """Height of the launder's floor along its way, 0 to 1."""
    return 5.765 - .47 * share
