"""Sizes that the areas share, and the mechanism as plain numbers (no Blender needed). u: turns of the drive, 0 to 1.

One turn: 0 the ring lies open, the parts slide in; .16 to .35 it closes; the light mallet falls at .36, the middle one
at .42, the heavy one at .48, the light one once more at .53; from .60 all rise; .65 to .84 the ring opens and sinks.
"""
import math

pi = math.pi
BY = -1.2                           # middle of the round bench, x 0
TOP = 1.0                           # goods lie here
HIGH = 3.0                          # upper shaft, y 0
PORTAL = 3.72
CHEEK = .80                         # the two frames that carry shaft, mallets and buffers
RING = 1.2                          # outer radius of the bench
WHEEL_AXIS = 4.42                   # middle of the great wheel in the tower's gable
HEART_Y = -.76                      # face of the board the key part hangs on
LAMP_X, LAMP_TOP = 2.02, 3.30       # the two work lanterns

# ---- jaws: closed at rest pose; open they stand SLIDE further out and SINK lower
JAWS = [pi / 12 + pi / 6 * k for k in range(12)]
SLIDE, SINK = .22, .26
TIP = .385                          # inner face when closed
ROD = .70                           # radius of the round pin that goes through the scroll plate, closed
PLATE = .42                         # height of the scroll plate
LUG = 1.10                          # its ear, in the west

# ---- west eccentric, rod, bell crank, link
ECC_X = 1.14
ECC = .17
PIVOT = (.30, .95)                  # y, z of the bell crank's pin
ARM_1, ARM_2 = .30, .57
ROD_LONG = math.hypot(.0, HIGH - .95)
LINK_LONG = 1.5


def eccentric(u):
    a = 2 * pi * u + pi / 2
    return ECC * math.cos(a), HIGH + ECC * math.sin(a)


def crank_angle(u):
    """Turn of the bell crank round +x; 0 with one arm level to the south and the other straight down."""
    ey, ez = eccentric(u)
    dy, dz = ey - PIVOT[0], ez - PIVOT[1]
    d = math.hypot(dy, dz)
    c = (d * d + ARM_1 ** 2 - ROD_LONG ** 2) / (2 * d * ARM_1)
    a = math.atan2(dz, dy) + math.acos(max(-1, min(1, c)))      # the arm that points south
    return a - pi


def crank_ends(u):
    """(y, z) of both pins."""
    a = crank_angle(u)
    one = (PIVOT[0] - ARM_1 * math.cos(a), PIVOT[1] - ARM_1 * math.sin(a))
    two = (PIVOT[0] + ARM_2 * math.sin(a), PIVOT[1] - ARM_2 * math.cos(a))
    return one, two


def rod_lean(u):
    """Turn round x of the eccentric's rod about the eccentric's middle; 0 is hanging straight down."""
    (ay, az), _ = crank_ends(u)
    ey, ez = eccentric(u)
    return math.atan2(ay - ey, ez - az)


def lug(a):
    return -LUG * math.cos(a), BY - LUG * math.sin(a)


def plate_angle(u):
    """Turn of the scroll plate round +z, from the length of the link."""
    _, (by, bz) = crank_ends(u)

    def off(a):
        x, y = lug(a)
        return math.dist((x, y, PLATE), (-ECC_X, by, bz)) - LINK_LONG
    low, high = -.75, .75               # a larger angle takes the ear south, away from the crank
    for _ in range(50):
        mid = (low + high) / 2
        low, high = (mid, high) if off(mid) < 0 else (low, mid)
    return (low + high) / 2


_A = [plate_angle(i / 360) for i in range(360)]
SHUT_AT, OPEN_AT = plate_angle(.5), plate_angle(0)          # the two ends of the swing


def ramp(t, bend=.16):
    """0 to 1, straight in the middle, rounded at both ends."""
    t = min(1, max(0, t))
    k = 1 / (1 - bend)
    if t < bend:
        return k * t * t / (2 * bend)
    if t > 1 - bend:
        return 1 - k * (1 - t) ** 2 / (2 * bend)
    return k * (t - bend / 2)


def opened(a):
    """How far the ring is open at this angle of the plate: 0 shut, 1 open."""
    t = (a - OPEN_AT) / (SHUT_AT - OPEN_AT)
    return 1 - ramp((t - .22) / .56)


def jaw(u):
    return opened(plate_angle(u))


# ---- mallets: x, width, depth and height of the head, then falls and lifts as (begin, end, from, to) in shares of LIFT
HINGE = (.75, 2.15)
LIFT = .190                         # radians
HEAD_Z = 1.24                       # lower face of a lying head
ROLLER = .032
ROLL = (-.31, .85)                  # the horn's roller seen from the hinge, mallet lying
FALL = .055
MALLETS = [
    dict(name="light", x=-.225, wide=.130, deep=.25, high=.34, plan=[("fall", .36, 1), ("rise", .435, .505, 0, .36), ("fall", .53, .36), ("rise", .60, .80, 0, 1)]),
    dict(name="heavy", x=0.0, wide=.215, deep=.31, high=.46, plan=[("fall", .48, 1), ("rise", .60, .82, 0, 1)]),
    dict(name="middle", x=.225, wide=.160, deep=.28, high=.40, plan=[("fall", .42, 1), ("rise", .60, .81, 0, 1)]),
]


def raised(plan, u):
    """How high a mallet stands, 0 lying to 1."""
    u %= 1
    now = 1.0
    for kind, *rest in plan:
        if kind == "fall":
            begin, high = rest
            t = (u - begin) / (FALL * math.sqrt(high))
            if t >= 1:
                b = (t - 1) / .5
                now = .035 * high * 4 * b * (1 - b) if b < 1 else 0.0
            elif t >= 0:
                now = high * (1 - t * t)
        else:
            begin, end, low, high = rest
            if u >= begin:
                now = low + (high - low) * ramp((u - begin) / (end - begin), .3)
    return now


def roller(lift):
    """(y, z) of the horn's roller, seen from the shaft."""
    a = LIFT * lift
    y, z = ROLL
    return HINGE[0] + y * math.cos(a) + z * math.sin(a), HINGE[1] - HIGH + z * math.cos(a) - y * math.sin(a)


def track(plan, a, b, steps):
    """The line of a bridge on the drum in the drum's own directions (it stands so at u 0), from u a to b."""
    middle = []
    for i in range(steps + 1):
        u = a + (b - a) * i / steps
        y, z = roller(raised(plan, u) if u < 1 or raised(plan, u % 1) else 0)
        t = -2 * pi * u
        middle.append((y * math.cos(t) - z * math.sin(t), y * math.sin(t) + z * math.cos(t)))
    out = []
    for i, p in enumerate(middle):
        q, r = middle[max(0, i - 1)], middle[min(steps, i + 1)]
        dy, dz = r[0] - q[0], r[1] - q[1]
        long = math.hypot(dy, dz)
        n = (-dz / long, dy / long)
        if n[0] * p[0] + n[1] * p[1] > 0:
            n = (-n[0], -n[1])
        out.append((p[0] + n[0] * ROLLER, p[1] + n[1] * ROLLER))
    return out


# ---- press
PRESS_Y = 2.75
PRESS_ECC = .24
WHEEL_Z = 2.93                      # middle of the brass wheel
PIN = .36                           # radius of the pin on it
LEAD = .30                          # metres a turn of the screw
HINGED = .43                       # from the middle of the eccentric to the upright pin where rod and strap meet
PRESS_AT = -.6                      # phase of its eccentric


def press_eccentric(u):
    a = 2 * pi * u + PRESS_AT
    return PRESS_ECC * math.cos(a), HIGH + PRESS_ECC * math.sin(a)


def press_pin(t):
    return PIN * math.cos(t), PRESS_Y + PIN * math.sin(t), WHEEL_Z + t / (2 * pi) * LEAD


def press_strap(u, t):
    """The strap's turn round x, and the point where it hands over to the rod."""
    (ey, ez), (_, y, z) = press_eccentric(u), press_pin(t)
    a = math.atan2(z - ez, y - ey)
    return a, (ECC_X, ey + HINGED * math.cos(a), ez + HINGED * math.sin(a))


PRESS_LONG = math.dist((ECC_X, HINGED, HIGH), (PIN, PRESS_Y, WHEEL_Z))


def press_angle(u):
    def off(t):
        return math.dist(press_pin(t), press_strap(u, t)[1]) - PRESS_LONG
    low, high = -1.35, 1.35
    for _ in range(50):
        mid = (low + high) / 2
        low, high = (mid, high) if off(mid) < 0 else (low, mid)
    return (low + high) / 2


_P = [press_angle(i / 360) for i in range(360)]
PRESS_LOW = min(_P)


def platen(u):
    """Metres the platen stands above its lowest place; the wheel at angle 0 stands at WHEEL_Z."""
    return (press_angle(u) - PRESS_LOW) / (2 * pi) * LEAD


if __name__ == "__main__":
    deg = math.degrees
    print("plate", round(deg(OPEN_AT), 1), round(deg(SHUT_AT), 1), "press", round(deg(min(_P)), 1), round(deg(max(_P)), 1), "travel", round((max(_P) - min(_P)) / 2 / pi * LEAD, 3))
    print("crank", round(deg(min(crank_angle(i / 99) for i in range(99))), 1), round(deg(max(crank_angle(i / 99) for i in range(99))), 1))
    for i in range(0, 40):
        u = i / 40
        print(f"{u:.3f} open {jaw(u):.2f} plate {deg(plate_angle(u)):6.1f}", *(f"{m['name']} {raised(m['plan'], u):.2f}" for m in MALLETS), f"press {platen(u):.3f}")
