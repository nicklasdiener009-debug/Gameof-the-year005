"""How the copying engine and the saw move, as plain sums. The areas draw their parts from it, moves.py moves them with it.

The copying engine is a double pantograph that hangs from a level axle at O and leans against the stone by its own
weight. On each side an arm OB and an arm BP, both ARM long; from their middles two short links meet in F, so that F is
always the middle between O and P. The two sides are tied by two bars, one from F to F with the feeler, one from P to P
with four chisels. As the whole frame also swings about O, the feeler's tip is the middle between O and a chisel's tip in
all three directions: the master is the work at half its size, and what the feeler goes over, all four chisels cut.

What moves it: a crank draws the feeler bar to and fro through a long rod. A leather strap from the round head of a lever
holds it up; under the lever turns a cam, once in a round of the work, and lets it down stroke by stroke.
What the feeler finds then decides how far the frame leans: this is solved here for every place of the crank.

u is the share of a round. Points are x from the middle of the bay, y, z."""
import math
from functools import lru_cache

from carving_shop import figure
from carving_shop.common import BED, COPY, FACE, HIGH, LINES, REST, ROUND, SAW, lowered

pi = math.pi
OY, OZ, HALF = -2.15, 3.25, .34             # the axle O, and how far from the middle the two pantographs hang
ARM, PINS = 1.03, .24                       # an arm; how far a chisel's tip stands before the plane of the frame
FOOT = BED + .06                            # foot of the figures
PITCH = LONG_ = .37                         # from figure to figure
KX, KY, KZ = LINES[2], -2.03, 2.50          # the crank shaft between middle and east bay
THROW, EYE, ROD_N = .090, .40, .045         # crank of the engine; where its rod takes the bar; its layer in the frame
PIVOT, HEAD_R, CAM_AT = .90, .90, .42       # lever: its pin, the radius of its round head, where the cam's roller sits
LEVER_Z, LEVER_Y = 4.02, -2.27
ROLL, CAM_Z = .030, LEVER_Z - .030 - .200
HIGH_, LOW_ = 1.268, 1.715                  # free length of the strap, tools up and tools down
ROD = KX - COPY - EYE + .013


def turn_of(u):
    """Angle of the crank shaft, seen from the south against the clock: the shaft turns once for each turn of the drive."""
    return -2 * pi * ROUND * u


def strap_length(u):
    return HIGH_ + (LOW_ - HIGH_) * lowered(u)


def lever_angle(u):
    """Lift of the lever's head, up is more."""
    return ((HIGH_ + LOW_) / 2 - strap_length(u)) / HEAD_R


def plane(phi):
    """Down along the frame, and out of it towards the stone, as (y, z)."""
    return (-math.sin(phi), -math.cos(phi)), (math.cos(phi), -math.sin(phi))


def point(x, r, n, phi):
    (ry, rz), (ny, nz) = plane(phi)
    return x, OY + r * ry + n * ny, OZ + r * rz + n * nz


def pin(u, throw=THROW, more=0.0):
    a = turn_of(u) + more
    return KX - COPY + throw * math.cos(a), KZ + throw * math.sin(a)


@lru_cache(None)
def engine(u):
    """(x and r of F in the frame, lean of the frame)."""
    x, r, phi = 0.0, .62, .17
    px, pz = pin(u)
    strap = strap_length(u)
    for _ in range(7):
        for _ in range(4):                              # rod and strap have their length: two steps of Newton are plenty
            f = []
            for dx, dr in ((0, 0), (1e-5, 0), (0, 1e-5)):
                ex, ey, ez = point(x + dx + EYE, r + dr, ROD_N, phi)
                fx, fy, fz = point(x + dx, r + dr, 0, phi)
                f.append((math.dist((ex, ez), (px, pz)) - ROD, math.dist((fx, fy, fz + .03), (0, LEVER_Y, LEVER_Z)) - strap))
            a, b = ((f[1][0] - f[0][0]) / 1e-5, (f[2][0] - f[0][0]) / 1e-5), ((f[1][1] - f[0][1]) / 1e-5, (f[2][1] - f[0][1]) / 1e-5)
            det = a[0] * b[1] - a[1] * b[0]
            x -= (f[0][0] * b[1] - f[0][1] * a[1]) / det
            r -= (a[0] * f[0][1] - b[0] * f[0][0]) / det
        lo, hi = -.1, .5                                # the frame falls against the stone
        for _ in range(26):
            phi = (lo + hi) / 2
            tx, ty, tz = point(2 * x, 2 * r, PINS, phi)
            if ty > FACE + figure.depth(tx, tz - FOOT, True):
                lo = phi
            else:
                hi = phi
    return x, r, phi


@lru_cache(None)
def reached():
    """How high over the figures' foot the chisels have come at each of 1024 steps of the way down."""
    out, low = [], 9
    for i in range(1024):
        u = i / 1024
        if u < DOWN + .01:
            x, r, phi = engine(u)
            low = min(low, point(0, 2 * r, PINS, phi)[2] - FOOT)
        out.append(low)
    return out


DOWN = 16 / 24


def elbow(ox, px, r, side):
    """The pin B of one side, in the frame: outwards of the line from O to P."""
    dx, dr = px - ox, r
    d = math.hypot(dx, dr)
    h = math.sqrt(ARM * ARM - d * d / 4)
    return (ox + px) / 2 + side * h * dr / d, r / 2 - side * h * dx / d


def cam_line(steps=360):
    """Outline of the cam round its shaft, seen from the south, as it stands at the start of a round."""
    middle = (PIVOT - CAM_AT, CAM_Z)
    pitch = []
    for i in range(steps):
        u = i / steps
        a = lever_angle(u)
        roller = (PIVOT - CAM_AT * math.cos(a) + ROLL * math.sin(a), LEVER_Z + CAM_AT * math.sin(a) - ROLL * 1.0 - .012)
        x, z = roller[0] - middle[0], roller[1] - middle[1]
        t = 2 * pi * u                                  # the cam turns by -t, seen from its own side the roller goes by t
        pitch.append((x * math.cos(t) - z * math.sin(t), x * math.sin(t) + z * math.cos(t)))
    out = []
    for i, (x, z) in enumerate(pitch):
        (ax, az), (bx, bz) = pitch[i - 1], pitch[(i + 1) % steps]
        d = math.hypot(bx - ax, bz - az)
        out.append((x - (bz - az) / d * ROLL, z + (bx - ax) / d * ROLL))
    return out


# ------------------------------------------------------------------------------------------------ the saw

HANG, APART = 3.72, 1.05                    # pins of the four hanging screws, half their distance
TAKE = HANG - KZ                            # where the rod takes hold of them
SAW_THROW = .088
SAW_ROD = SAW - APART - KX
NUT = .15                                   # the nuts sit so far above the teeth
BLADE_TOP, BLADE_LOW = BED + HIGH + .07, BED + .028


@lru_cache(None)
def swing(u):
    """Lean of the hanging screws, their feet to the east is more."""
    a = turn_of(u) + pi
    px, pz = KX + SAW_THROW * math.cos(a), KZ + SAW_THROW * math.sin(a)
    lo, hi = -.2, .2
    for _ in range(30):
        t = (lo + hi) / 2
        if math.hypot(SAW - APART + TAKE * math.sin(t) - px, HANG - TAKE * math.cos(t) - pz) < SAW_ROD:
            lo = t
        else:
            hi = t
    return t


def blade(u):
    """Height of the teeth when the saw hangs straight."""
    return BLADE_TOP + (BLADE_LOW - BLADE_TOP) * lowered(u)


def lowest(u):
    """How low the teeth have been in this round."""
    return blade(min(u, DOWN))


def saw(u):
    """Where the saw is, from its middle and the height of its teeth 0: always level, on a slight arc."""
    long = HANG - NUT - blade(u)
    return SAW + long * math.sin(swing(u)), HANG - NUT - long * math.cos(swing(u))


NOW = REST / ROUND
