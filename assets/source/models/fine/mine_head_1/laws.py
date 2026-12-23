"""Numbers of the Timber Mine Head and where everything is at a given turn. No shapes here: body and moves both ask this file.

The force: drive shaft, bevel wheels 16 : 32, lay shaft to the south, pinion 12 on the great gear 72 (one round in twelve
turns). Its crank pin pushes a rack up and down through a long rod. The rack rolls a pinion of 12 teeth on the axle of
the rope wheel one way and back again, so nothing has to be reversed. Two ropes are wound on the wheel the opposite way
round: one bucket goes up as the other goes down, both by radius times angle of the wheel.
The ore: a bucket hangs on a hinge at its inner lower edge. Near the top its roller runs into a curved track that lays
it over, the ore falls into the hopper and slides down the chute. A gate with four fingers lets one lump through in every
turn of the shaft, so they lie .8 m apart on the belt.

T counts turns of the drive shaft. x east, y north, z up, metres. side: 1 the bucket in the east, -1 the one in the west.
"""
import math

pi = math.pi
SHAFT = 1.5
YB = -1.2                                   # the plane of the rope wheel and of the ropes
PERIOD = 12

# ---- gears
BEVEL = (16, 32, .014)                      # teeth on the drive shaft, on the lay shaft, module
LAY = -16 / 32                              # turns of the lay shaft round +y
GEAR_Y = -2.10                              # plane of the great gear and its pinion
SMALL, GREAT, MODULE = 12, 72, .020
CRANK_Z = SHAFT + (SMALL + GREAT) * MODULE / 2
CRANK = 1 / PERIOD
START = -2 * pi * 2.5 / PERIOD              # where the crank stands at T 0; at 0 it points up

# ---- crank, rod, rack, rope wheel
AXLE = 6.30                                 # height of the rope wheel's axle
ROPE_R, ROPE = 1.1, .025                    # radius on which the ropes lie, half the thickness of a rope
RACK_TEETH, RACK_M = 12, .032
RACK_R = RACK_TEETH * RACK_M / 2
RACK_Y = -2.215                             # plane of rod and rack
JOINT = -1.25                               # the joint of rod and rack, seen from the rack's own middle
ROD = AXLE + JOINT - CRANK_Z
LIFT = 5.30                                 # way of a bucket
THROW = LIFT / 2 * RACK_R / ROPE_R

# ---- buckets. Heights are those of the hinge.
LANE, APART = 1.1, .03                      # x of a bucket's rope, how far north or south of the wheel's plane it hangs
TOP = 3.97
LOW = TOP - LIFT
HINGE = .70                                 # x of the hinge
EYE = 1.62                                  # the rope begins this far above the hinge
ROLLER = (.29, .245)                        # the roller on the crank of the hinge, outwards and up from it
OVER, FULL = 1.05, math.radians(118)        # the bucket tips on the last OVER metres, by so much

# ---- chute. s runs down its floor from the point under the wheel, n stands on it.
C, S = .8, .6
MOUTH = 3.05
FOOT = 3.31                                 # s where the chute ends over the belt
GATE, GATE_UP = 1.85, .44                   # s and n of the gate's axle
LUMP = .150                                 # half the size of a lump of ore
BELT_WAY = .8                               # metres of belt in a turn
BELT_FROM = 1.195                           # y where the belt begins

# ---- gate
GAP = pi / 4 - math.atan2(S, C) + .08       # where the first finger points: so that a lump lies in the middle between two
ARM, ARM_AT = .130, math.radians(-34)       # arm that carries the pawl, and the way it points at mid stroke
ECC_X = .50


def crank(T):
    return START + 2 * pi * T / PERIOD


def rack(T):
    """How far the rack stands above its middle place."""
    a = crank(T)
    return THROW * math.cos(a) + math.sqrt(ROD ** 2 - (THROW * math.sin(a)) ** 2) - ROD


def rod(T):
    """The crank pin (x, z) and the lean of the rod to the east as it goes up."""
    a = crank(T)
    return THROW * math.sin(a), CRANK_Z + THROW * math.cos(a), -math.asin(THROW * math.sin(a) / ROD)


def wheel(T):
    """Angle of the rope wheel round +y: positive lets the east side down."""
    return -rack(T) / RACK_R


def hinge(T, side):
    """Height of a bucket's hinge."""
    return (TOP + LOW) / 2 - side * wheel(T) * ROPE_R


def tilt(h):
    """How far a bucket is laid over when its hinge is at this height: gently at first, then evenly."""
    x, soft = min(1, max(0, (h - TOP + OVER) / OVER)), .35
    k = 1 / (1 - soft / 2)
    return FULL * (k * x * x / 2 / soft if x < soft else k * (x - soft / 2))


def turned_in(side, out, up, h):
    """A point of a bucket (outwards and up from the hinge, upright) where it is when the hinge is at h: (x, z)."""
    a = tilt(h)
    return side * (HINGE + out * math.cos(a) - up * math.sin(a)), h + out * math.sin(a) + up * math.cos(a)


def track(steps=40, before=.30):
    """The line of the roller, (x, z) for the east: straight up, then over to the middle."""
    return [turned_in(1, *ROLLER, TOP - OVER - before)] + [turned_in(1, *ROLLER, TOP - OVER + OVER * i / steps) for i in range(steps + 1)]


def on_chute(s, n):
    """(y, z) of a point s down the chute and n above its floor."""
    return YB + s * C + n * S, MOUTH - s * S + n * C


# ------------------------------------------------------------------------------------------------ the gate

GATE_AT = on_chute(GATE, GATE_UP)
_way = (GATE_AT[0] + ARM * math.cos(ARM_AT), GATE_AT[1] + ARM * math.sin(ARM_AT) - SHAFT)
PULL = math.hypot(*_way)                    # length of the rod between eccentric and arm
ECC = ARM * math.sin(math.radians(47))      # how far the eccentric stands off the shaft


def eccentric(T):
    """Its middle (y, z)."""
    a = -2 * pi * T
    return -ECC * math.sin(a), SHAFT + ECC * math.cos(a)


def arm(T):
    """Angle of the arm round +x, counted from north: where the rod's length and the arm's length meet."""
    y, z = eccentric(T)
    dy, dz = GATE_AT[0] - y, GATE_AT[1] - z
    far, way = math.hypot(dy, dz), math.atan2(-dz, -dy)
    inner = math.acos((far * far + ARM * ARM - PULL * PULL) / (2 * far * ARM))
    return way + inner


_arms = [arm(i / 720) for i in range(720)]
ARM_HIGH, ARM_LOW = max(_arms), min(_arms)
UP_FROM, UP_TO = _arms.index(ARM_LOW) / 720, _arms.index(ARM_HIGH) / 720     # the arm pushes between these


def gate(T):
    """Quarter turns the gate has made: it goes on with the arm while that rises, and stands while it sinks."""
    t = (T - UP_FROM) % 1
    whole = math.floor(T - UP_FROM)
    if t < (UP_TO - UP_FROM) % 1:
        return whole + max(0, (arm(T) - ARM_HIGH) / (pi / 2) + 1)
    return whole + 1


def pawl_lift(T):
    """0 while the pawl pushes, up to 1 as it slides back over a tooth."""
    t, up = (T - UP_FROM) % 1, (UP_TO - UP_FROM) % 1
    if t < up:
        return 0
    k = (t - up) / (1 - up) * 2 % 1         # two teeth in every stroke
    return math.sin(pi * k) ** 2


# ------------------------------------------------------------------------------------------------ the ore

TIP = {1: -START / (2 * pi) * PERIOD, -1: -START / (2 * pi) * PERIOD + PERIOD / 2}     # T when a bucket is highest
IN_BUCKET = [(.40 + .166 * math.cos(a), .240, .166 * math.sin(a)) for a in (.2, .2 + 2 * pi / 3, .2 + 4 * pi / 3)] + \
            [(.40 + .166 * math.cos(a), .565, .166 * math.sin(a)) for a in (1.25, 1.25 + 2 * pi / 3, 1.25 + 4 * pi / 3)]
                                            # outwards, up, north from the hinge: two layers of three
ORDER = sorted(range(6), key=lambda i: -IN_BUCKET[i][1] * 3 + IN_BUCKET[i][0])        # the top ones by the lip go first
FIRST = .500                                # from the lump under the gate back to the next one
NEXT = .325                                 # and between those that wait
FILLED = (-4.70, -4.15)                     # turns before the tip in which a bucket is full again, still in the dark


def waiting(k, T0):
    """s of a lump that waits k places before the gate."""
    return GATE if k == 0 else GATE - FIRST - NEXT * (k - 1)


def ease(t):
    t = min(1, max(0, t))
    return t * t * (3 - 2 * t)


def lump(side, number, t, film=True):
    """Where a lump is, t turns after its bucket stood highest: x, y, z, its turn round y and round x, its size 0 to 1."""
    t = (t + PERIOD / 2 + 1) % PERIOD - PERIOD / 2 - 1            # from -7 to 5, then see below
    if t < FILLED[0]:                                             # the last lumps are still on the chute
        t += PERIOD
    out, up, north = IN_BUCKET[number]
    late = ORDER.index(number)
    T0 = TIP[side]
    leaves = -.72 + .17 * late                                    # starts to slide in the bucket
    drops = leaves + .22                                          # passes the lip
    ride = t
    y0 = YB + side * APART
    if ride < leaves:
        h = hinge(T0 + ride, side)
        x, z = turned_in(side, out, up, h)
        size = ease((ride - FILLED[0]) / (FILLED[1] - FILLED[0]) * 2 - late / 6)
        return x, y0 + north, z, side * -tilt(h), 0.0, size
    if ride < drops:                                              # along the wall that has become the floor
        k = ((ride - leaves) / (drops - leaves)) ** 1.6
        h = hinge(T0 + ride, side)
        x, z = turned_in(side, out + (.20 - out) * k, up + (.82 - up) * k, h)
        return x, y0 + north * (1 - .35 * k), z, side * (-tilt(h) - 1.2 * k), 0.0, 1.0
    # the gate takes a lump at a whole number of turns after the first one
    step = math.floor(T0 + 1.0 - UP_FROM) + UP_FROM - T0          # t at which a stroke of the gate begins
    h = hinge(T0 + drops, side)
    x0, z0 = turned_in(side, .20, .82, h)
    lean = side * (-tilt(h) - 1.2)
    y1 = y0 + north * .65
    place = waiting(late + 1, T0)
    lands = drops + .30
    rests = lands + .30 + .05 * late
    n = LUMP
    s0 = (y1 - YB - n * S) / C + .10
    floor_y, floor_z = on_chute(s0, n + .01)
    if ride < lands:
        k = (ride - drops) / (lands - drops)
        return x0 * (1 - k) - side * .10 * math.sin(pi * k), y1 + (floor_y - y1) * k, z0 + (floor_z - z0) * (.25 * k + .75 * k * k), lean, -1.0 * k, 1.0

    def moved_on(T):
        """Places the queue has gone on since the first stroke that took one of this load."""
        return sum(min(1.0, max(0.0, gate(T0 + T) - gate(T0 + step + i))) for i in range(late + 1))
    if ride < rests:
        k = (ride - lands) / (rests - lands)
        s = s0 + (queue(late, moved_on(rests)) - s0) * (k * .5 + ease(k) * .5)
        y, z = on_chute(s, n)
        return 0.0, y, z, lean, -1.0 - (s - s0) / n, 1.0
    out_at = step + late + 1.0                                    # the stroke that lets it out begins
    base = -1.0 - (queue(late, moved_on(rests)) - s0) / n
    if ride < out_at:
        s = queue(late, moved_on(ride))
        y, z = on_chute(s, n)
        return 0.0, y, z, lean, base - (s - queue(late, moved_on(rests))) / n, 1.0
    slide, turn = ride - out_at, base - (GATE - queue(late, moved_on(rests))) / n
    lasts = 1.05
    if slide < lasts:
        k = slide / lasts
        s = GATE + (FOOT - .02 - GATE) * k ** 1.32
        y, z = on_chute(s, n)
        return 0.0, y, z, lean, turn - (s - GATE) / n * .55, 1.0
    # on the belt: the game draws what lies there itself, the film has the goods
    turn -= (FOOT - .02 - GATE) / n * .55
    y, z = belt(slide - lasts)
    return 0.0, y, z, lean, turn, 1.0 if not film and slide < lasts + .06 else 0.0


LANDS = (UP_FROM + 1.05) % 1                                      # share of a turn at which a lump comes to the belt


def belt(t):
    """(y, z) of a lump t turns after it left the chute."""
    y, z = on_chute(FOOT - .02, LUMP)
    return y + BELT_WAY * t, max(1.0 + LUMP * .84, z - 1.3 * t - 6 * t * t)


def queue(late, gone):
    """s of the lump number `late` of its load after the queue has gone on by so many places."""
    k = late + 1 - gone
    if k >= 1:
        return waiting(1, 0) - NEXT * (k - 1)
    return GATE - FIRST * max(0, k)


# ------------------------------------------------------------------------------------------------ bell

BELL = (0, -.21, 5.90)                      # where its clapper hangs
STRIKER, STRIKE_R = .20, .016               # arm on the axle that pushes the clapper, radius of its end
_reach = LIFT / 2 / ROPE_R                  # largest angle of the wheel
CLAP = AXLE + STRIKER * math.cos(_reach) - STRIKE_R + math.tan(math.radians(15)) * STRIKER * math.sin(_reach)


def clapper(T):
    """Its angle round +y. The arm on the axle comes down on one end of its cross bar when a bucket is at the top."""
    a = wheel(T)
    x, z = STRIKER * math.sin(a), AXLE + STRIKER * math.cos(a) - STRIKE_R
    if z >= CLAP or math.cos(a) > 0:
        return 0.0
    return math.atan((CLAP - z) / x)
