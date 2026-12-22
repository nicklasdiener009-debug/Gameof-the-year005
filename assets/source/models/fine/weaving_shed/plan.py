"""Weaving Shed: the numbers that its areas share, and how its loom moves, as plain functions of the shaft.

The loom, seen from the west, y to the north:

    creel (y -3.9, a rosette of twelve bobbins over the box in which the belt ends)
      -> brass comb high under the gable -> over a roller -> flat under the roof to the north -> down
      -> back beam -> southwards through the four frames, the reed, to the breast beam -> cloth roller in the south.

So the harp stands before the house, and the cloth grows on the side where the player stands. What changed from DESIGN.md:
the warp turns round at the north end, for a level warp is what lets frames rise and fall; the bobbins stand in a rosette
that does not turn (a turning one would twist the threads to a rope), each bobbin turns for itself; the house is only as
wide as the loom, the creels and the portals stand outside it.

One turn of the drive: the upper shaft makes one turn the other way, two picks: the shuttle flies east, the reed
beats, the shuttle flies west, the reed beats. Everything is moved by that shaft:
  * four pairs of cams lift the levers and with them the frames (their weight brings them down). Frames far from the cloth
    rise further, so that all threads lie in two planes where the shuttle flies.
  * two tracks with two lobes lead a roller on each sword of the hanging sley: to the cloth and back, both forced.
  * an arm on the sley's rocking bar pulls a long rod: at each beat a pawl takes the ratchet on the cloth roller on by one of
    48 teeth, 24 turns for one turn of the roller.
"""
import math

from mathutils import Matrix, Vector

pi = math.pi
HIGH = 3.0                              # the upper shaft
PORTAL = 3.85

# the house
PX, PY, POST = 2.35, (-3.0, -1.0, 1.0, 3.0, 5.0), .17
RIDGE, SLOPE = 6.70, 1.19               # top of the shingles at x 0, how much they fall in a metre
EAVE = 2.86                             # x of the edge of the shingles
SOUTH, NORTH = -3.62, 5.62              # ends of the roof
PLATE = 3.68                            # top of the wall plates
SKIN = .235                             # upright, from the shingles' top to the underside of the rafters


def roof(x):
    return RIDGE - SLOPE * abs(x)


# The loom stands this far south of the shaft's cams, near the open gable: longer levers, a longer arm to the sley's track.
SOUTHWARD = .70

# the threads
COUNT = 96
WARP = [(-1.17 + 2.34 * i / (COUNT - 1)) for i in range(COUNT)]
CREEL = (2.42, -3.9, 2.64)              # middle of the eastern rosette, a little inside its belt (2.5); the western one is its mirror image
COMB = (-2.62, 4.50)
GAP = (COMB[0] - .012, COMB[1] + .034)   # where the threads lie between its teeth
BELT = 2.5
TOP_ROLL = (-2.44, 4.56, .075)          # y, z, radius
BACK_ROLL = (2.60, 4.36, .050)
BACK_BEAM = (2.60, 2.10, .050)
LEVEL = 2.15                            # height of the closed warp
LEASE = 1.10 - SOUTHWARD                            # the lease rods; from here to the cloth the threads move
FELL = -1.44 - SOUTHWARD                            # where the reed lays the thread
BREAST = (-1.74 - SOUTHWARD, 2.09, .06)
ROLL = (-1.80 - SOUTHWARD, 1.25, .26)               # cloth roller
TEETH = 48

# the loom's frame
LX = 1.74                               # its side frames
FORE, MAIN, NEAR, BACK = -1.80 - SOUTHWARD, -1.22 - SOUTHWARD, .80, 2.60       # y of its posts
PIVOT = (MAIN, 4.0)                     # the sley hangs from here

# frames
FRAMES = tuple(y - SOUTHWARD for y in (-.40, -.56, -.72, -.88))
TRAVEL = [.245 * (y - FELL) for y in FRAMES]
LEVER = (NEAR, 3.21)                    # y, z of the bar on which the levers turn
CAM_LOW, ROLLER = .105, .040
LIFT = [t * NEAR / (NEAR - y) for t, y in zip(TRAVEL, FRAMES)]
SEAT = [HIGH + CAM_LOW + ROLLER + l / 2 - LEVER[1] for l in LIFT]     # height of the roller over the lever's line
CAM_X = [.36 + .27 * k for k in range(4)]

# sley
REED = PIVOT[1] - LEVEL
TO_BACK, TO_BEAT = .055, -.110        # its angle
ARM = (.95 + SOUTHWARD, -1.155)                      # the roller of its track, from the pivot
TRACK_X, TRACK_ROLL = 1.560, .036
RACE = 2.078
STICK = (1.635, -.033, RACE - PIVOT[1] - .235)      # pin of the eastern picking stick, from the pivot
BEAT, HOME = .47, .76                   # shares of a half turn: the reed at the cloth, the sley back again
SHUTTLE = 1.445                          # x where it rests


def soft(t):
    t = min(1, max(0, t))
    return t * t * (3 - 2 * t)


def ease(t):
    """Softer at both ends than `soft`: no jerk."""
    t = min(1, max(0, t))
    return t * t * t * (t * (6 * t - 15) + 10)


def sley(u):
    """Angle about x: at the back while the shuttle flies, at the cloth at BEAT of each half turn. It goes back faster than
    it comes: its roller sinks as it goes south, against the turning of the track, which would make a tight bend."""
    v = 2 * u % 1
    k = .5 - .5 * math.cos(pi * v / BEAT) if v < BEAT else .5 + .5 * math.cos(pi * (v - BEAT) / (HOME - BEAT)) if v < HOME else 0
    return TO_BACK + (TO_BEAT - TO_BACK) * k


def rises(k, u):
    """How high frame k stands, 0 to 1. Even ones go up in the first half turn, odd ones in the second."""
    u = (u + .5 * (k % 2) - .010 * (k // 2)) % 1
    v = 2 * u % 1
    t = ease((v - .08) / .62)
    return t if u < .5 else 1 - t


def lever(k, u):
    """Angle of the lever of frame k about x, 0 in the middle. Its tip lies to the south, so up is negative.
    The roller goes up and down by LIFT on a circle of radius NEAR."""
    return -math.asin((rises(k, u) - .5) * LIFT[k] / NEAR)


def frame_z(k, u):
    return -math.sin(lever(k, u)) * (NEAR - FRAMES[k])


def turned_yz(y, z, a):
    return y * math.cos(a) - z * math.sin(a), y * math.sin(a) + z * math.cos(a)


def lever_roller(k, u):
    y, z = turned_yz(-NEAR, SEAT[k], lever(k, u))
    return LEVER[0] + y, LEVER[1] + z - HIGH


def track_roller(u):
    y, z = turned_yz(*ARM, sley(u))
    return PIVOT[0] + y, PIVOT[1] + z - HIGH


def pitch(roller, steps):
    """The way of a roller's middle as the shaft sees it: in the directions of the cam, which turns +1 about x."""
    return [turned_yz(*roller(i / steps), -2 * pi * i / steps) for i in range(steps)]


def offset(line, by):
    """A closed line moved outwards (away from 0, 0) by this much, square to itself."""
    out, n = [], len(line)
    for i, p in enumerate(line):
        d = (Vector(line[(i + 1) % n]) - Vector(line[i - 1])).normalized()
        m = Vector((d.y, -d.x))
        m = m if m.dot(Vector(p)) > 0 else -m
        out.append((p[0] + m.x * by, p[1] + m.y * by))
    return out


def flight(u):
    """x of the shuttle."""
    v, way = 2 * u % 1, 1 if u % 1 < .5 else -1
    t = min(1, max(0, (v - .735) / .245))
    return way * SHUTTLE * (2 * (.65 * t + .35 * soft(t)) - 1)


def picker(side, u):
    """Angle of a picking stick, inwards: it throws as the shuttle leaves, gives way as it comes."""
    v, first = 2 * u % 1, u % 1 < .5
    if first == (side < 0):
        return .12 * (soft((v - .725) / .035) - soft((v - .775) / .2))
    return 0.0


PULL = .28                              # arm on the rocking bar, to the south
PAWL = .30                              # lever on the roller, to the north; the rod hangs straight between them


def rod_z(u):
    return -PULL * math.sin(sley(u))


def pawl(u):
    return math.asin(rod_z(u) / PAWL)


def taken(turns):
    """Angle of the cloth roller after so many turns: the pawl has a little empty way, then takes one tooth."""
    step = 2 * pi / TEETH
    half = math.floor(2 * turns + 1e-9)
    v = 2 * turns - half
    if v >= BEAT:
        return (half + 1) * step
    full = pawl(BEAT / 2) - pawl(0)
    return (half + max(0, min(1, (pawl(v / 2) - pawl(0) - (full - step)) / step))) * step


PER_TURN = 4 * pi / TEETH
WALK = PER_TURN * ROLL[2]               # metres of thread and cloth in a turn
