"""Shaping bench: its main sizes and how its movements hang together. Numbers only, no shapes.

phi is the angle of the overhead crank, 0 with its pin on top, growing as it runs. One round of it is one stroke. After a
stroke comes the rest number n round phi = pi + 2 pi n; `gone` counts these rests.
"""
import math

pi = math.pi
SHAFT, CRANK = 1.5, 3.75                # heights of the drive shaft and of the crank
TEETH, MODULE = (48, 96, 24), .0185     # on the shaft, great wheel, on the crank
RATIO = TEETH[0] / TEETH[2]             # rounds of the crank for one of the shaft
THROW, ROD = .20, .74                   # crank and connecting rod
PIN = CRANK - THROW - ROD               # height of the ram's pin when the ram stands lowest
_a, _b, _d = (TEETH[0] + TEETH[1]) * MODULE / 2, (TEETH[1] + TEETH[2]) * MODULE / 2, CRANK - SHAFT
WHEEL_Z = SHAFT + (_d * _d + _a * _a - _b * _b) / (2 * _d)
WHEEL_Y = math.sqrt(_a * _a - (WHEEL_Z - SHAFT) ** 2)

# The feed: a chain with dogs under the goods, drawn on by a ratchet a sixth of a round of its wheels at each stroke.
R = .116                                # pitch radius of the chain wheels, twelve teeth
LINK = 2 * pi * R / 12                  # of the chain, measured on that circle
STEP = 2 * LINK
STROKES, DOGS = 6, 16                   # strokes until a dog stands where the next one was; how many dogs
PITCH = STROKES * STEP                  # from one good to the next
LINKS = 2 * STROKES * DOGS
SPAN = (LINKS - 12) / 2 * LINK          # from the south chain wheel to the north one
END = SPAN / 2
CHAIN = .987                            # height of the middle of the upper run
AXLE = CHAIN - R
MID = -END + 62 * LINK                  # the wheels in the middle stand so far north and south
TURNS = STROKES / RATIO                 # turns of the shaft after which everything looks the same

ARM, SLACK = .140, math.radians(6)      # rocker of the ratchet, its idle way
ECC = ARM * math.sin((pi / 3 + SLACK) / 2)      # throw of the eccentric
EARLY = math.radians(20)                # so much sooner than the ram: the goods lie still before the tool is down
FEED_ROD = math.sqrt(MID ** 2 + (CRANK - AXLE) ** 2 - ARM ** 2)


def ram(phi):
    """How far the ram stands above its lowest place, 0 to .40."""
    return CRANK + THROW * math.cos(phi) - math.sqrt(ROD ** 2 - (THROW * math.sin(phi)) ** 2) - PIN


def rod(phi):
    """Crank pin (y, z) and the lean of the connecting rod."""
    return THROW * math.sin(phi), CRANK + THROW * math.cos(phi), -math.asin(THROW * math.sin(phi) / ROD)


def eccentric(phi):
    """Middle of the eccentric (y, z)."""
    return -ECC * math.cos(phi + EARLY), CRANK + ECC * math.sin(phi + EARLY)


def rocker(phi):
    """Angle of the rocker's arm, from north over up. It points south, the rod pulls it up."""
    y, z = eccentric(phi)
    y, z = y - MID, z - AXLE
    d = math.hypot(y, z)
    return math.atan2(z, y) + math.acos((ARM ** 2 + d * d - FEED_ROD ** 2) / (2 * ARM * d))


def feed_rod(phi):
    """Upper end of the feed rod (y, z) and its lean, 0 when it hangs straight down."""
    y, z = eccentric(phi)
    t = rocker(phi)
    return y, z, math.atan2(MID + ARM * math.cos(t) - y, z - AXLE - ARM * math.sin(t))


_all = [2 * pi * i / 7200 for i in range(7200)]
LOW = max(_all, key=rocker) - 2 * pi    # where the rocker starts to pull, a little before the ram is half up
HIGH = min(_all, key=rocker)            # where the goods come to rest
ENGAGED = rocker(HIGH) + pi / 3         # the rocker's angle at which the pawl reaches its tooth


def fed(phi):
    """Steps the chain has made."""
    n = math.floor((phi - LOW) / (2 * pi))
    p = phi - 2 * pi * n
    return n + (1.0 if p >= HIGH else min(1, max(0, (ENGAGED - rocker(p)) / (pi / 3))))


def gone(phi):
    """The same, 0 at rest number 0."""
    return fed(phi) - 1


def pawl(phi):
    """How far the pawl is lifted by the teeth it slides back over, 0 to 1."""
    p = (phi - LOW) % (2 * pi) + LOW
    off = rocker(p) - (ENGAGED if p < HIGH else rocker(HIGH))
    return max(0, off) / (pi / 12) % 1 if off > 1e-6 else 0


def catch(phi):
    """The same for the pawl that keeps the wheel from running back: four teeth go by in a step."""
    f = fed(phi) * 4 % 1
    return f if 1e-6 < f < 1 - 1e-6 else 0


def joint(s):
    """A joint of the chain (y, z) after the way s from the south end of the upper run, round and round."""
    s %= 2 * SPAN + 2 * pi * R
    if s <= SPAN:
        return s - END, CHAIN
    s -= SPAN
    if s <= pi * R:
        return END + R * math.sin(s / R), AXLE + R * math.cos(s / R)
    s -= pi * R
    if s <= SPAN:
        return END - s, AXLE - R
    s = (s - SPAN) / R
    return -END - R * math.sin(s), AXLE - R * math.cos(s)


def link(s):
    """A link whose hind joint has come this far: middle (y, z) and its turn round x."""
    (a, b), (c, d) = joint(s), joint(s + LINK)
    return (a + c) / 2, (b + d) / 2, math.atan2(d - b, c - a)


def dog(k, phi):
    """The way of the hind joint of the link that carries dog k. Its face stands over the front joint of that link: at rest
    number 0 that is two and a half steps south of the tool for dog 0."""
    return (39 + 2 * gone(phi) - 2 * STROKES * k) * LINK


# The goods are four steps long. The tool stands at y 0 and works on one step of their length in each stroke.
PARTS = 4
LONG = PARTS * STEP
FIRST = -2.5                            # rests from which one good's nodes run, `STROKES` long
BELT = .8                               # metres a belt runs in one turn of the shaft
ON, OFF = -21, 23                       # rests at which a good comes from the belt and goes to the next one


def rests(k, phi):
    """Rests since a good stood with its first part north of the tool, for the node number k: 0 is under the tool."""
    return (gone(phi) - FIRST) % STROKES + FIRST + STROKES * k


def south(k, phi):
    """y of the south end of good k."""
    g = rests(k, phi)
    y = (g - 2.5) * STEP
    # time in strokes, counted like the rests; within a rest it goes on while the good lies still
    time = phi / (2 * pi) - .5
    time += STROKES * round((g - time) / STROKES)
    turn = 1 / RATIO
    if g < ON + 1:
        y = min(y, (ON - 2.5) * STEP + BELT * turn * (time - ON))
    if g > OFF - 1:
        y = max(y, (OFF - 2.5) * STEP + BELT * turn * (time - OFF))
    return y


def on_belt(k, phi):
    """-1 before it lies on the bench, 1 behind it, 0 on it."""
    g = rests(k, phi)
    y = south(k, phi)
    return -1 if g < ON + 1 and y < (g - 2.5) * STEP - 1e-6 else 1 if g > OFF - 1 and y > (g - 2.5) * STEP + 1e-6 else 0


def blows(k, phi, hit):
    """How many parts of good k are done. hit: the angle of the crank at which the tool strikes."""
    g = rests(k, phi)
    last = math.floor((phi - hit) / (2 * pi))
    last += STROKES * round((g - last) / STROKES)
    return min(PARTS, max(0, last + 2))


def cut(k, phi, y):
    """Length of good k that has passed a tool which stands still at y, like a saw."""
    return min(LONG, max(0, south(k, phi) + LONG - y))


# The drop hammer: tongs lift its head, open at the top, and take it again below.
HIT = math.radians(85)
FALL = .40


def head(phi):
    p = phi % (2 * pi)
    if p >= pi:
        return ram(p)
    if p <= HIT:
        return FALL * (1 - (p / HIT) ** 2)
    t = (p - HIT) / math.radians(28)
    return .040 * t * (1 - t) if t < 1 else 0.0


def soft(t):
    t = min(1, max(0, t))
    return t * t * (3 - 2 * t)


TRIP = .039                             # so far below its top the ram's tongs meet the trip irons


def tongs(phi):
    """How far the tongs stand open, 0 to 1: at the top by the trip irons, below over the barb of the head."""
    p, h = math.degrees(phi) % 360, ram(phi)
    if p > 270 or p < 90:
        return max(0, 1 - (FALL - h) / TRIP)
    if p < 178:                                          # the barb is a cone that spreads the hooks
        return min(.62, max(0, .57 - 7.8 * (h - .030)))
    return .62 * (1 - soft((p - 178) / 9))


# The toggle press. Drawn for the east half in x, z: A stands still, K is the knee, B sits on the platen, C on the ram's stem.
KNEE = .50                              # both long links
AX, AZ = .125, 2.45
CX, PUSH = .022, .385                   # the short link from the stem to the knee


def _below(d):
    """Height of C when the knee stands d out of line."""
    return AZ - math.sqrt(KNEE ** 2 - d * d) - math.sqrt(PUSH ** 2 - (AX + d - CX) ** 2)


STEM = _below(0)                        # C at the lowest


def knee(phi):
    """How far the knee stands out."""
    rise = ram(phi)
    a, b = 0, PUSH + CX - AX - 1e-6
    for _ in range(50):
        m = (a + b) / 2
        a, b = (m, b) if _below(m) - STEM < rise else (a, m)
    return a


def platen(phi):
    """How far the platen stands above its lowest place."""
    return 2 * (KNEE - math.sqrt(KNEE ** 2 - knee(phi) ** 2))


PRESS = math.radians(168)
