"""Numbers and lines of the Water Wheel that body.py and moves.py share. No Blender needed here.

Angles are degrees in the plane of the wheel, seen from the east: 0 looks north, 90 up. The drive shaft
turns -1 round +x. Its pinion runs inside the toothed ring, so the wheel turns the same way, ten times as slowly: the
top goes north, the north side comes down. There the water falls in.
"""
import math

SHAFT = 1.5                                         # height of the drive shaft, which lies at y 0
Y, AXLE = -.40, 4.15                                # the wheel's axle
OUT, IN, SOLE = 3.80, 3.38, 3.416                   # outside and inside of the rims, floor of the buckets
WEST, EAST = -.40, .62                              # middle of the two rims
MIDDLE = (WEST + EAST) / 2
RIM, ARM = .070, .085                               # how thick rims and arms are
BUCKETS, ARMS = 36, 12
PITCH = 360 / BUCKETS
OFF = 2                                             # angle at which bucket 0 starts from the floor
RING, PINION = 240, 24                              # teeth
RATIO = PINION / RING
FAR = math.hypot(Y, AXLE - SHAFT)
MODULE = 2 * FAR / (RING - PINION)
MEET = math.degrees(math.atan2(SHAFT - AXLE, -Y))   # where the pinion runs in the ring
GEAR = -.530                                        # x of both
BOARD = ((SOLE - .003, 0), (3.520, .35), (3.645, 3.4), (3.792, 8.6))     # line of a bucket: radius, angle from its start
THICK = .022                                        # of its staves
RACE = .165                                         # height of the water that runs off
LIP = (2.36, 7.235)                                 # where the trough ends: y, z
LAST = 3.36                                         # north end of the race
FILL = .055                                         # m2 of water seen from the side of a bucket


def polar(r, a):
    return r * math.cos(math.radians(a)), r * math.sin(math.radians(a))


def board(start, side=0):
    """The line of the bucket that starts at this angle; side 1: its upper face, -1: its lower one."""
    line = [polar(r, start + a) for r, a in BOARD]
    out = []
    for i, p in enumerate(line):
        a, b = line[max(0, i - 1)], line[min(len(line) - 1, i + 1)]
        x, y = b[0] - a[0], b[1] - a[1]
        k = side * THICK / 2 / math.hypot(x, y)
        out.append((p[0] - y * k, p[1] + x * k))
    return out


def below(shape, level):
    out = []
    for p, q in zip(shape, shape[1:] + shape[:1]):
        if p[1] <= level:
            out.append(p)
        if (p[1] - level) * (q[1] - level) < 0:
            t = (level - p[1]) / (q[1] - p[1])
            out.append((p[0] + (q[0] - p[0]) * t, level))
    return out


def area(shape):
    return abs(sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(shape, shape[1:] + shape[:1]))) / 2 if len(shape) > 2 else 0


def water(start, want=FILL):
    """What a bucket that starts at this angle can hold of `want`: (outline, level), y and z from the axle."""
    room = board(start, .5) + board(start + PITCH, -.5)[::-1] + [polar(SOLE, start + PITCH * (1 - i / 6)) for i in range(1, 6)]
    room = [(y * k, z * k) for y, z in room for k in [max(1, (SOLE + .003) / math.hypot(y, z))]]       # above the boards
    low, high = min(z for _, z in room), board(start, 1)[-1][1] - .008
    if high <= low or area(below(room, high)) < .0005:
        return [], low
    if area(below(room, high)) > want:
        top = high
        for _ in range(40):
            level = (low + top) / 2
            low, top = (level, top) if area(below(room, level)) < want else (low, level)
        high = low
    return below(room, high), high


FIRST = 42                                          # start of the bucket in station 0 at T 0
STATIONS = 12                                       # buckets with water in them, or running empty
FALL = 2.10                                         # y where the falling water strikes


def start(k, u=0.0):
    """Start of the bucket in station k, after the share u of the way to the next one. The stations stand still, the
    buckets go through them, one pitch in 10 / 36 turns of the drive shaft."""
    return FIRST - PITCH * (k + u)


def _under():
    """Start of a bucket whose outer edge has just passed the falling water."""
    low, high = 0, 90
    for _ in range(40):
        a = (low + high) / 2
        low, high = (a, high) if board(a)[-1][0] > FALL - Y else (low, a)
    return low


UNDER = _under()


def wet(k, u):
    """The water in station k: (outline, level). It fills while it is under the fall, for one pitch, and runs empty
    when the bucket has turned so far that it can't hold it."""
    a = start(k, u)
    share = min(1, max(0, (UNDER - a) / PITCH))
    return water(a, FILL * share) if share > .02 else ([], 0)


SPILLS = [k for k in range(STATIONS) if area(water(start(k, 1))[0]) < FILL * .98]


def fall_end(u):
    """Height at which the falling water strikes a bucket (or a rim's edge), for the share u of a pitch."""
    y, best = FALL - Y, 3.44
    low = math.sqrt(best * best - y * y)
    for k in range(-3, 6):
        line = board(start(k, u), 1)
        for (y0, z0), (y1, z1) in zip(line, line[1:]):
            if min(y0, y1) <= y <= max(y0, y1):
                low = max(low, z0 + (z1 - z0) * (y - y0) / (y1 - y0))
    return AXLE + low
