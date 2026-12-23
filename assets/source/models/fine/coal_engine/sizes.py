"""The numbers of the Coal Fire Engine, and where every joint stands at a given turn of the drive shaft.

The beam rocks in the plane x = 0. In that plane a point is (y, z). One crank angle settles everything: crank pin, the
connecting rod's upper eye and with it the beam's angle, the links of the parallel motion, plug rod and pump rod.
Everything here is plain arithmetic, so that the shapes and moves.py share it.
"""
import math

pi = math.pi
hypot = math.hypot

# The train: 112 teeth on the great wheel's rim, 56 on the drive shaft, module 50 mm, so two turns for one stroke.
MODULE, GREAT, SMALL = .05, 112, 56
SHAFT = (0.0, 1.5)
AXLE_Z = 3.05
AXLE = (math.sqrt((MODULE * (GREAT + SMALL) / 2) ** 2 - (AXLE_Z - SHAFT[1]) ** 2), AXLE_Z)     # (3.904, 3.05)
RATIO = SMALL / GREAT
TURNS = 2                       # a round of the crank, in turns of the drive shaft
WHEEL_X = -1.70                 # plane of both wheels

# The beam
PIVOT = (0.0, 9.20)
ARM = 3.96                      # from the pivot to either end pin
THROW = .95
ROD = 6.1503                    # connecting rod, between its eyes: the beam then swings as far up as down
START = math.radians(38)        # the crank's angle at T 0

# Parallel motion: a parallelogram E B C P below the southern arm, its corner C held by a radius rod to F.
HALF = ARM / 2
LINK = 1.35
RADIUS = HALF ** 2 / (ARM - HALF)
FIX = (-3.880, PIVOT[1] - LINK)

# Rods that hang from the beam between its two cheeks and run straight in guides
PLUG, PLUG_LINK, PLUG_Y = 2.85, 1.15, -2.808
PUMP, PUMP_LINK, PUMP_Y = 1.25, .95, 1.232

CYL_Y = -3.880                 # middle of the cylinder

# Valve gear: two arbors between the piers, their levers pushed by tappets on the plug rod
ARBOR_Y = -2.35
LEVER = .40
SWING = math.radians(24)
ARBORS = (4.35, 3.60)


def meet(a, ra, b, rb, side):
    """The point ra from a and rb from b, left (+1) or right (-1) of the way from a to b."""
    dy, dz = b[0] - a[0], b[1] - a[1]
    d = hypot(dy, dz)
    k = (ra * ra - rb * rb + d * d) / (2 * d)
    h = side * math.sqrt(ra * ra - k * k)
    return a[0] + (k * dy - h * dz) / d, a[1] + (k * dz + h * dy) / d


def pose(u):
    """All joints after the share u of a round: angles in radians, turning from north to up (round +x)."""
    phi = START + 2 * pi * u
    pin = AXLE[0] + THROW * math.cos(phi), AXLE[1] + THROW * math.sin(phi)
    n = meet(PIVOT, ARM, pin, ROD, 1)
    beam = math.atan2(n[1] - PIVOT[1], n[0] - PIVOT[0])
    on = lambda far: (PIVOT[0] + far * math.cos(beam), PIVOT[1] + far * math.sin(beam))
    e, b = on(-ARM), on(-HALF)
    c = meet(b, LINK, FIX, RADIUS, 1)
    p = e[0] + c[0] - b[0], e[1] + c[1] - b[1]
    hang = lambda far, long, y: (lambda g: (g, (y, g[1] - math.sqrt(long ** 2 - (g[0] - y) ** 2))))(on(far))
    g, plug = hang(-PLUG, PLUG_LINK, PLUG_Y)
    q, pump = hang(PUMP, PUMP_LINK, PUMP_Y)
    down = lambda a, z: math.atan2(z[0] - a[0], a[1] - z[1])        # how far a link leans, 0 when it hangs plumb
    return dict(phi=phi, pin=pin, n=n, beam=beam, e=e, b=b, c=c, p=p, g=g, plug=plug, q=q, pump=pump,
                rod=down(n, pin), link=down(e, p), plug_link=down(g, plug), pump_link=down(q, pump),
                bar=math.atan2(c[1] - p[1], c[0] - p[0]), radius=math.atan2(c[1] - FIX[1], c[0] - FIX[0]))


STEPS = 720
_plug = [pose(i / STEPS)["plug"][1] for i in range(STEPS)]
PLUG_LOW, PLUG_HIGH = min(_plug), max(_plug)


def lever(u):
    """Angle of a valve lever. The upper tappet, coming down, pushes it to -SWING just as the plug rod is lowest; the
    lower one lifts it to +SWING at the top. Between the two it stays where it was left."""
    reach = LEVER * math.sin(SWING)
    at = lambda i: _plug[i % STEPS]
    i = u % 1 * STEPS
    k = int(i)
    z = at(k) + (at(k + 1) - at(k)) * (i - k)
    top = z - PLUG_LOW - reach                      # the tip is never above the upper tappet
    low = z - PLUG_HIGH + reach                     # nor below the lower one
    rising = pose(u + .002)["plug"][1] > pose(u - .002)["plug"][1]
    tip = max(-reach, low) if rising else min(reach, top)
    return math.asin(max(-1, min(1, tip / LEVER)))


STARTS = pose(0)
VALVE_ARM, VALVE_X = .62, .34   # the arm on the arbor that lifts a valve, and how far beside the middle
