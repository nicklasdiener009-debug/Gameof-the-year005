"""The measures of the forester's lodge and how everything in it moves, see ../moves.py. T counts turns of the drive shaft.

The program wheel takes 24 turns for a round (worm with two threads, 48 teeth). In that time the crane fetches one trunk
from the rack and the saw makes three logs of it, each in a cycle of 8 turns: rollers push the trunk on to its stop, the bed
feeds it into the blade, the west end of the bed tips the log onto the ramp, the bed goes back. Ten trunks are on their way
at the same time, seven of them on the rack, so a single log is back at its beginning after ten rounds.

Nothing here is guessed where a part holds another: rods, levers, ropes and cams are worked out from their lengths, and
the scripts that build them cut the cam tracks from the same functions.
"""
import math

from mathutils import Matrix, Vector

from moves import Row

pi, V = math.pi, Vector
ROUND, CYCLE, LIVES = 24, 8, 10

# the trunk
THICK, PIECE = .160, .566                   # radius, length of a log; a trunk is three of them
LONG = 1.5 * PIECE                          # half a trunk
# the saw. It stands in the plane x SASH, the blade a little further west
SAW, BLADE, SASH = 1.70, .290, .380         # y of the crank, x of blade and frame
TEETH, DEEP = 1.650, .085                   # y of the teeth, how far the blade reaches behind them
START, END = 1.450, 1.840                   # y of the trunk before and after the cut
REST = 1.420                                # height of its middle on the bed
CRANK, THROW, ROD, FAST = .360, .160, .560, 3.0
# the crane
MAST, REACH = (3.94, START), 2.60
CARRY, PICK = 2.000, .950                   # heights of the trunk's middle: over the shaft, in the rack
LAID = MAST[0] - REACH                      # x of the trunk's middle where the crane lays it
HEAD = 3.060                                # where the rope leaves the wheel in the jib
HOOK = .600                                 # from the trunk's middle up to the end of the rope
# the program wheel and its two levers
WHEEL, PITCH = (3.10, .590), .500           # its axle, its pitch radius
PINION, SECTOR = .150, .400                 # on the mast, on the slewing lever
SLEW, ARM = (3.5097, 1.1074), .500          # pivot of the slewing lever, length to its roller
HOIST, ARM2, PULL = (2.850, 1.150), .450, .850   # pivot of the hoisting lever, to its roller, to the ropes
TURN2 = math.radians(198)                  # from the arm with the ropes to the arm with the roller
ANCHOR = (3.560, 1.760)                     # where the ropes are fast
# the rack
STEP, FIRST, FALL = .335, 3.120, .055       # from trunk to trunk, x of the one that waits first, slope
ROLLER = (.767 + 2 * .566) / (2 * pi * 8)   # radius of the rollers in the bed: eight turns for a trunk
RUN = 2 * (2 * pi * ROLLER)                 # metres they push in a turn of the shaft


def soft(a, b, t):
    t = min(1, max(0, (t - a) / (b - a)))
    return t * t * (3 - 2 * t)


def easy(a, b, t):
    """As soft, without a jerk at either end."""
    t = min(1, max(0, (t - a) / (b - a)))
    return t * t * t * (t * (6 * t - 15) + 10)


# ------------------------------------------------------------------------------------------------ the crane

def slew(T):
    """Angle of the jib: 0 west over the bed, a quarter turn south over the rack."""
    T %= ROUND
    return pi / 2 * (easy(.8, 5.6, T) - easy(9.3, 19.6, T))


def height(T):
    """Of the middle of the trunk that hangs in the tongs or would."""
    T %= ROUND
    T = T if T > 2 else T + ROUND
    up = REST + (CARRY - REST) * soft(23.5, 25.0, T) if T > 23.2 else 0
    if up:
        return up
    if T > 15:
        return CARRY + (REST - CARRY) * soft(21.6, 23.2, T)
    return CARRY + (PICK - CARRY) * (soft(5.0, 6.8, T) - soft(7.1, 9.3, T))


def grip(T):
    """1 open, 0 shut."""
    T %= ROUND
    return 1 - soft(6.8, 7.05, T) + soft(23.2, 23.45, T)


def over(T):
    a = slew(T)
    return V((MAST[0] - REACH * math.cos(a), MAST[1] - REACH * math.sin(a), height(T)))


def lever(T):
    """How far the slewing lever is turned from its middle place."""
    return -(slew(T) - pi / 4) * PINION / SECTOR


def angle(a, b):
    return math.atan2(b[1] - a[1], b[0] - a[0])


ARM_AT = angle(SLEW, WHEEL) + math.radians(26)


def roller(T):
    a = ARM_AT + lever(T)
    return V((SLEW[0] + ARM * math.cos(a), SLEW[1] + ARM * math.sin(a)))


def rope(b):
    """Length of the ropes at the hoisting lever, which go there and back twice."""
    e = V((HOIST[0] + PULL * math.cos(b), HOIST[1] + PULL * math.sin(b)))
    return 2 * ((e - V(ANCHOR)).length + (e - V(MAST)).length)


LOW_AT = math.radians(50)
SHORT = rope(LOW_AT)


def hoist(T):
    """Angle of the arm with the ropes: they are as much longer here as the trunk hangs higher."""
    need, a, b = SHORT + height(T) - PICK, LOW_AT, LOW_AT + math.radians(40)
    for _ in range(40):
        m = (a + b) / 2
        a, b = (m, b) if rope(m) < need else (a, m)
    return a


def roller2(T):
    a = hoist(T) + TURN2
    return V((HOIST[0] + ARM2 * math.cos(a), HOIST[1] + ARM2 * math.sin(a)))


def track(where, count=288):
    """The line that a roller draws on the turning program wheel: this is how its cam is cut."""
    out = []
    for i in range(count):
        T = ROUND * i / count
        p, a = where(T) - V(WHEEL), -2 * pi * T / ROUND
        out.append((p.x * math.cos(a) - p.y * math.sin(a), p.x * math.sin(a) + p.y * math.cos(a)))
    return out


# ------------------------------------------------------------------------------------------------ the saw

def sash(T):
    """Height of the pin in the lower beam of the saw frame, and the place of the crank pin."""
    a = -2 * pi * FAST * T
    y, z = -THROW * math.sin(a), CRANK + THROW * math.cos(a)
    return z + math.sqrt(ROD * ROD - y * y), y, z


FEEDS, TIPS, BACK = (2.0, 6.0), (5.95, 6.35), (6.65, 7.2)


def feed(T):
    """y of the bed's middle."""
    u = T % CYCLE
    a, b = FEEDS
    t = min(1, max(0, (u - a) / (b - a)))
    run = t + .04 * math.sin(2 * pi * t) / 2                # starts and ends a little softer
    return START + (END - START) * (run - soft(*BACK, u))


TILT = math.radians(22)
HINGE = (.345, 1.190)                       # of the tipping end: north of the bed's middle, height


def tilt(T):
    u = T % CYCLE
    return TILT * (soft(*TIPS, u) - soft(6.75, 7.2, u))


SHIFTS = (LAID - (BLADE - PIECE / 2 + PIECE), PIECE, PIECE)


def pushed(T):
    """How far the rollers have moved the trunk west in this round."""
    T %= ROUND
    out = 0
    for k, far in enumerate(SHIFTS):
        out += min(far, max(0, (T - CYCLE * k - .2) * RUN))
    return out


def spin(T):
    return pushed(T) / ROLLER


# the ratchet that feeds the bed
RACK = .090                                 # radius of its pinions
AXLE = (SAW + .020, .980)                   # y and height of their shaft
KICK, LINK, PIN = .340, .120, -.300         # arm, link, y of the link's pin on the saw frame against its middle


def kick(T):
    """Angle of the ratchet's arm (0 south, more is up) and the end of the arm."""
    z = sash(T)[0]
    p, c = V((SAW + PIN, z)), V(AXLE)
    d = (p - c).length
    a = math.atan2(p.y - c.y, c.x - p.x)
    b = math.acos(max(-1, min(1, (d * d + KICK * KICK - LINK * LINK) / (2 * d * KICK))))
    a -= b
    return a, V((c.x - KICK * math.cos(a), c.y + KICK * math.sin(a))), p


# ------------------------------------------------------------------------------------------------ rack and logs

def waits(k):
    """x of the trunk that has k - 1 others before it; 0 is the place where the crane takes it."""
    return MAST[0] if k == 0 else FIRST - STEP * (k - 1)


def lies(x):
    return PICK + FALL * (MAST[0] - x)


def trip(T):
    """1 while nothing lies in the saddle of the rack: the catch lets the next one pass and holds the others."""
    T %= ROUND
    return soft(7.3, 7.9, T) - soft(9.25, 9.55, T)


def ramp():
    """The way of a log's middle from the bed to the belt: [(y, z)]. The first piece is its lift with the tipping end."""
    h, c, s = V((END + HINGE[0], HINGE[1])), math.cos(TILT), math.sin(TILT)
    high = REST - HINGE[1]
    lifted = h + V((-HINGE[0] * c + high * s, HINGE[0] * s + high * c))
    edge = h + V((high * s, high * c))
    return [lifted, edge, V((edge.x + .07, 1.372)), V((3.46, 1.180)), V((3.56, 1.162)), V((3.80, 1.160))]


WAY = ramp()
LENGTHS = [(b - a).length for a, b in zip(WAY, WAY[1:])]


def rolled(s):
    for a, b, long in zip(WAY, WAY[1:], LENGTHS):
        if s <= long:
            return a.lerp(b, s / long)
        s -= long
    return WAY[-1]


GONE = 7.62                                 # of a cycle: the log is behind the leather of the marking box


def leaves(u):
    """Middle (y, z) of a log that is tipped, and how far it has rolled; u: turns of the cycle, from TIPS on."""
    a = tilt(u) if u < 6.5 else TILT
    if a < TILT - 1e-6:
        h, high = V((END + HINGE[0], HINGE[1])), REST - HINGE[1]
        return h + V((-HINGE[0] * math.cos(a) + high * math.sin(a), HINGE[0] * math.sin(a) + high * math.cos(a))), 0
    t = (u - TIPS[1]) / (GONE - TIPS[1])
    s = sum(LENGTHS) * min(1, .55 * t * t + .45 * t)
    return rolled(s), s


def log(j, t):
    """Place and stretch of a log. j: 0 to 2 from the end that is sawn first; t: turns since its trunk came into the store."""
    t %= ROUND * LIVES
    period, T = divmod(t, ROUND)
    seven = LIVES - 2                       # the round in which the crane takes the trunk
    shown, roll, yaw, off = 1.0, 0.0, pi / 2, (j - 1) * PIECE
    if period < seven or T < 6.8 and period == seven:
        k = seven - period
        if period == seven:
            x = waits(0)
        elif k == 1:                        # let go by the catch
            s = min(1, max(0, (T - 7.95) / 1.35))
            x = waits(1) + (waits(0) - waits(1)) * s * s * (1.7 - .7 * s)
        else:
            x = waits(k) + (waits(k - 1) - waits(k)) * soft(9.55, 10.8, T)
        spot = V((x, MAST[1] - REACH, lies(x)))
        if period == 0 and T < 1 or t < 0:
            shown = 0.0
        roll = (x - waits(0)) / THICK
    elif period == seven:
        spot, yaw = (over(T), slew(T)) if T < 23.2 else (V((LAID, START, REST)), 0.0)
    else:
        u, mine = T - CYCLE * j, CYCLE * j + TIPS[0]
        yaw = 0.0
        if T < mine:
            spot = V((LAID - pushed(T), feed(T), REST))
        elif u < GONE:
            (y, z), way = leaves(u)
            spot, roll = V((BLADE - PIECE / 2 - off, y, z)), -way / THICK
        else:
            spot, shown = V((waits(seven), MAST[1] - REACH, lies(waits(seven)))), 0.0
            yaw = pi / 2
    turn = Matrix.Rotation(yaw, 4, "Z") @ Matrix.Rotation(roll, 4, "X")
    return Matrix.Translation(spot) @ turn @ Matrix.Translation((off, 0, 0)), shown


# ------------------------------------------------------------------------------------------------ all nodes

def at(x, y, z, axis=None, a=0.0):
    out = Matrix.Translation((x, y, z))
    return out @ Matrix.Rotation(a, 4, axis) if axis else out


def between(a, b):
    """A rope from a to b: its place with z along it."""
    a, b = V(a), V(b)
    return Matrix.Translation(a) @ (b - a).to_track_quat("Z", "Y").to_matrix().to_4x4(), (b - a).length


LEVER2 = .900                              # height of the hoisting lever
TONGS = .340                                # pivot of the tongs above the trunk's middle
OPEN = math.radians(12)


def rope_end(T):
    b = hoist(T)
    return V((HOIST[0] + PULL * math.cos(b), HOIST[1] + PULL * math.sin(b), LEVER2))


def _rope(a, T):
    place, long = between(a, rope_end(T))
    return place, long


WEIGHT = .62                                # height of the bed's weight while the bed is in the south
PULLEY = .935                              # y where its rope goes down


def places():
    """{node: (turns of a round, place(T))}; place gives a matrix and a length, whose share of the length at 0 is the stretch."""
    out = {}
    out["crane"] = 24, lambda T: (at(*MAST, 0, "Z", slew(T)), 1)
    out["tongs"] = 24, lambda T: (Matrix.Translation(over(T)) @ Matrix.Rotation(slew(T), 4, "Z"), 1)
    for name, s in (("tong_north", 1), ("tong_south", -1)):
        out[name] = 24, lambda T, s=s: (Matrix.Translation(over(T)) @ Matrix.Rotation(slew(T), 4, "Z") @ at(0, 0, TONGS, "X", s * OPEN * grip(T)), 1)
    out["hoist_rope"] = 24, lambda T: (Matrix.Translation(over(T)) @ Matrix.Rotation(slew(T), 4, "Z") @ Matrix.Translation((0, 0, HOOK)), HEAD - height(T) - HOOK)
    out["slew_lever"] = 24, lambda T: (at(*SLEW, 0, "Z", lever(T)), 1)
    out["hoist_lever"] = 24, lambda T: (at(*HOIST, LEVER2, "Z", hoist(T)), 1)
    out["rope_fast"] = 24, lambda T: _rope((*ANCHOR, LEVER2), T)
    out["rope_mast"] = 24, lambda T: _rope((*MAST, LEVER2), T)
    out["sash"] = 1 / FAST, lambda T: (at(SASH, SAW, sash(T)[0]), 1)

    def rod(T):
        z, y, low = sash(T)
        return at(SASH, SAW + y, low, "X", math.atan2(y, z - low)), 1
    out["rod"] = 1 / FAST, rod
    out["ratchet_arm"] = 1 / FAST, lambda T: (at(SASH + .16, *AXLE, "X", -kick(T)[0]), 1)

    def link(T):
        _, e, p = kick(T)
        return at(SASH + .16, e.x, e.y, "X", math.atan2(e.x - p.x, p.y - e.y)), 1
    out["ratchet_link"] = 1 / FAST, link
    out["bed"] = CYCLE, lambda T: (at(0, feed(T), 0), 1)
    out["tipper"] = CYCLE, lambda T: (at(0, feed(T) + HINGE[0], HINGE[1], "X", -tilt(T)), 1)
    out["feed_shaft"] = CYCLE, lambda T: (at(0, *AXLE, "X", (feed(T) - START) / RACK), 1)
    out["bed_weight"] = CYCLE, lambda T: (at(0, PULLEY, WEIGHT + feed(T) - START), 1)
    out["bed_pins"] = CYCLE, lambda T: (at(0, feed(T), 0), 1)
    out["bed_rope"] = CYCLE, lambda T: (Matrix.Translation((0, .981, 1.235)) @ Matrix.Rotation(-pi / 2, 4, "X"), feed(T) - .290 - .050 - .981)
    out["weight_rope"] = CYCLE, lambda T: (at(0, PULLEY, WEIGHT + feed(T) - START), 1.19 - WEIGHT - feed(T) + START)
    for i in range(6):
        out[f"roller_{i + 1}"] = 24, lambda T, i=i: (at(ROLLERS[i], feed(T), REST - THICK - ROLLER, "Y", -spin(T)), 1)
    out["saddle"] = 24, lambda T: (at(3.560, MAST[1] - REACH, SADDLE, "Y", -math.radians(7) * trip(T)), 1)
    out["catch"] = 24, lambda T: (at(FIRST - .005, MAST[1] - REACH, CATCH, "Y", math.radians(30) * trip(T)), 1)
    for k in range(LIVES):
        for j in range(3):
            out[f"log_{k}_{j + 1}"] = ROUND * LIVES, lambda T, j=j: log(j, T)
    return out


ROLLERS = (.360, .690, 1.020, 1.350, 1.680, 2.010)
SADDLE, CATCH = .700, .770
PLACES = places()


def phase(name):
    return int(name.split("_")[1]) / LIVES if name.startswith("log_") else 0.0


def place(name, T=0.0):
    turns, where = PLACES[name]
    return where(T + phase(name) * turns)


def special(name, does, rest, film=True):
    if "worked" not in does:
        from parts.machine import belt_moves
        return belt_moves(name, does, rest, film)
    turns, where = PLACES[name]
    if name.startswith("log_"):
        return Row("log_" + name[-1], turns, lambda u: where(u * turns), phase(name))
    long = where(0)[1]
    return Row(name, turns, lambda u: ((p := where(u * turns))[0], p[1] / long))


def split(thing, film=True):
    return None
