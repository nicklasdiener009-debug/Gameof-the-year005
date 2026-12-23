"""Measures of the Trip Mill that its areas share, and how the hammer and the count lever follow what lifts them.
Metres; y north, z up. T counts turns of the drive shaft; the upper shaft turns +1 round +x for each, so a pin comes up
in the north, passes over the top to the south and lets go there.
"""
import math

pi, rad = math.pi, math.radians

Y = -2.005                      # the hammer, the anvil and the ways out to both sides
HIGH = 3.0                      # the upper shaft
PORTAL = 2.70                   # x of the two portals
ARMS = 1.10                     # x of the upper bearings, on the long arms of the tower

# the tower: middles of its four posts
PX, PS, PN, POST = 1.10, .80, 2.90, .17
FACE = PS - POST / 2            # front of the posts
PLINTH, LOW, MID, RAIL, PLATE = .36, .44, 2.83, 3.92, 5.30       # top of the stone, middles of sill, arm, upper rail and plate
ARCH, SPRING = .94, 2.70        # the tall opening: clear width, where it begins to bend

# the helve, drawn as it lies when the hammer is down
PIVOT = (1.50, 2.68)
HEAD_Z = 2.15
SLOPE = math.atan2(PIVOT[1] - HEAD_Z, PIVOT[0] - Y)
TAIL = 1.02                     # from the pivot to the box of stones
ON_ANVIL = 1.070                # lower face of the hammer when it is down

# the striking wheel
PINS, PIN_R, PIN = 4, .50, .026     # number, their circle, their own radius
WHEEL_X = .310                  # east of the helve: from the south-west one looks at its pins
FROM, UNTIL = rad(25), rad(80)      # a pin takes the helve along between these angles
SHOE = HIGH + PIN_R * math.sin(FROM) + PIN      # lower face of the lifting shoe when the hammer is down
START = .52                     # share of a blow that is gone at T 0: the hammer is nearly at the top


def spread(y, z, a):
    """A place on the helve when it is lifted by a (radians)."""
    dy, dz = y - PIVOT[0], z - PIVOT[1]
    return PIVOT[0] + dy * math.cos(a) + dz * math.sin(a), PIVOT[1] - dy * math.sin(a) + dz * math.cos(a)


def _back(y, z, a):
    return spread(y, z, -a)


def _solve(f):
    low, high = 0.0, .5
    for _ in range(40):
        middle = (low + high) / 2
        low, high = (middle, high) if f(middle) < 0 else (low, middle)
    return high


def on_face(t):
    """The lift with which the flat face of the shoe lies on a pin at angle t."""
    y, z = PIN_R * math.cos(t), HIGH + PIN_R * math.sin(t)
    return _solve(lambda a: SHOE - PIN - _back(y, z, a)[1])


TOP = on_face(UNTIL)
TOE = _back(PIN_R * math.cos(UNTIL), HIGH + PIN_R * math.sin(UNTIL), TOP)[0]        # the shoe ends here


def on_toe(t):
    """The lift with which the end of the shoe still lies on a pin that slips out from under it."""
    y, z = PIN_R * math.cos(t), HIGH + PIN_R * math.sin(t)
    py = _back(y, z, TOP)[0]
    if abs(py - TOE) >= PIN:
        return 0.0
    drop = math.sqrt(PIN * PIN - (py - TOE) ** 2)
    return _solve(lambda q: SHOE - drop - _back(y, z, q)[1])


FALL, REBOUND = .10, .035       # share of a blow that the free fall takes; how far it springs back


def lift(T):
    """How far the helve is lifted, in radians."""
    u = (T * PINS + START) % 1                       # 0: the pin touches the shoe
    t = FROM + u * 2 * pi / PINS
    if t <= UNTIL:
        return on_face(t)
    s = (t - UNTIL) / (2 * pi / PINS) / FALL
    if s < 1:
        return max(TOP * (1 - s * s), on_toe(t))
    s = (s - 1) * FALL / .07
    return TOP * REBOUND * 4 * s * (1 - s) if s < 1 else 0.0


PIN_0 = FROM + START * 2 * pi / PINS                 # where the pins stand at T 0
LIFT_0 = lift(0)

# the count wheel over the arch: 36 teeth, driven by 12; one round in twelve blows
COUNT_Z, TRAIN_X = 4.55, .80
MODULE = TRAIN_X / 24
COUNT_Y = .545                  # middle of its rim
NOTCH_R, NOTCH = .475, .034     # the notched edge and the depth of a notch
LEVER = (-.80, 4.97)            # x, z of the lever's pin
NOSE_R = .014
NOSE_A = rad(126)               # the nose lies on the edge about here
FLY_Y = (PS + PN) / 2           # the tower's middle


def edge(a):
    """Radius of the notched edge, a: angle on the wheel. A notch: one steep and one long side."""
    q = (a * 12 / (2 * pi)) % 1
    if q < .10:
        return NOTCH_R - NOTCH * (q / .10)
    if q < .20:
        return NOTCH_R - NOTCH
    if q < .55:
        return NOTCH_R - NOTCH * (1 - (q - .20) / .35)
    return NOTCH_R


def lever(T, turn):
    """Angle by which the lever is lifted, turn(T) being the turn of the count wheel round y seen from the south, clockwise."""
    ax, az = LEVER
    nx, nz = NOTCH_R * math.cos(NOSE_A) - ax, COUNT_Z + NOTCH_R * math.sin(NOSE_A) - az
    way = turn(T)

    def free(q):                            # smallest distance of the nose from the edge, less its radius
        x = ax + nx * math.cos(q) - nz * math.sin(q)
        z = az + nx * math.sin(q) + nz * math.cos(q) - COUNT_Z
        r, a = math.hypot(x, z), math.atan2(z, x)
        near = 9
        for i in range(-6, 7):
            b = a + i * .008
            e = edge(b + way)
            near = min(near, math.hypot(r * math.cos(a) - e * math.cos(b), r * math.sin(a) - e * math.sin(b)) * (1 if r > e else -1))
        return near - NOSE_R
    low, high = -.12, .15
    for _ in range(26):
        m = (low + high) / 2
        low, high = (m, high) if free(m) < 0 else (low, m)
    return high
