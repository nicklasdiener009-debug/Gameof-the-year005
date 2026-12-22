"""Numbers and small helpers that the areas of the farmstead share. x east, y north, z up, metres.

The way of the force. The main shaft crosses the yard between field and barn. At each end its pinion turns a wheel twice as
large; beside that wheel an endless chain runs over the field's edge and back. One link of the chain carries a pin, the pin
stands in an upright slot of the beam's carriage: so a chain that always runs one way draws the beam to and fro. The
carriage's wheels turn the reel by a small belt and push the knife by a waved disc. Four flat belts on the main shaft turn
the screw in the gutter, the lift and the threshing drum.

The way of the goods. The knife takes the ears on the way south, the reel lays them in the tray behind it. Back in the north
the tray's arms meet two posts, the tray tips, the ears slide down into the stone gutter. The screw brings them to the
middle from both sides, the lift carries them into the barn, the drum beats them, a chute lays them on the belt.
"""
import math

from parts.house import *
from parts.machine import *

ROUND = 24                              # turns of the main shaft for one round of the beam
# the chain: its wheels have ten teeth, the northern one turns half as fast as the main shaft
PITCH, TEETH, RUN = .078, 10, 55        # length of a link, teeth of its wheels, links in a straight run
R = PITCH * TEETH / (2 * pi)
MODULE, SMALL, LARGE = .0208, 20, 40    # main shaft to chain wheel
NORTH = (-.50, SHAFT - math.sqrt((MODULE * (SMALL + LARGE) / 2) ** 2 - .50 ** 2))     # y, z of the northern chain wheel
SOUTH = (NORTH[0] - RUN * PITCH, NORTH[1])
LINKS = 2 * RUN + TEETH
CHAIN_X, GEAR_X, END_X = 5.36, 5.54, 5.765
BEARINGS = (-END_X, -2.0, 2.0, END_X)
# the beam. Its own middle stands OFF south of the pin
LAST = -.90                             # y of its middle at the northern end
OFF = LAST - NORTH[0] - R
RAIL_X, RAIL, WHEEL, BASE = 5.09, .32, .16, .32         # middle and top of the rail, radius of the wheels, half their distance
FRAME_X, SLOT_X = 5.17, 5.250
AXIS, REEL = 1.225, .335                # the reel: height, radius
KNIFE = .800                            # height of the blades; no stalk reaches higher than CROP
CROP = .745
CHORD, CREST = 1.66, 2.12               # the bridge above the reel
HINGE = (.285, .835)                    # of the tray, seen from the beam's middle
TIPS, ARM = .20, .24                    # the last way north in which the tray tips; how far below the hinge the post holds its arm
HANGERS = (-2.44, 0, 2.44)
WAVES, STROKE = 3, .024                 # of the disc that pushes the knife
# gutter, lift, drum
SCREW, GUTTER_X, SCREW_R, SCREW_PITCH = (.42, .22), 4.98, .138, .30
LOW, HIGH = (.80, .245), (2.75, 2.28)   # axles of the lift
LIFT = math.dist(LOW, HIGH)
SLOPE = math.atan2(HIGH[1] - LOW[1], HIGH[0] - LOW[0])
STEP = LIFT / 7                         # from cleat to cleat; the lift goes on by one in a turn of the shaft
LIFT_R = STEP / pi
DRUM, DRUM_R = (3.30, 2.00), .36
CHUTE = ((3.42, 1.55), (4.37, 1.075))
BELT = 1.65                             # length of the belt that leaves
DRUM_TURNS, SCREW_TURNS = 1.5, .5
# the barn
FACE, REAR, WEST, EAST = 1.75, 5.45, -5.35, 3.15
EAVES, PITCHED = 2.95, 50


def way(s):
    """Middle and direction of the chain after s links, from the top of the northern wheel south, round and back:
    (y, z, angle), the angle from y towards z."""
    s %= LINKS
    half = TEETH / 2
    if s < RUN:
        return NORTH[0] - s * PITCH, NORTH[1] + R, pi
    if s < RUN + half:
        a = (s - RUN) / half * pi
        return SOUTH[0] - R * math.sin(a), SOUTH[1] + R * math.cos(a), pi + a
    if s < 2 * RUN + half:
        return SOUTH[0] + (s - RUN - half) * PITCH, SOUTH[1] - R, 0
    a = (s - 2 * RUN - half) / half * pi
    return NORTH[0] + R * math.sin(a), NORTH[1] - R * math.cos(a), a


def beam_y(u):
    """Where the middle of the beam stands after the share u of a round."""
    return way(u * LINKS)[0] + OFF


START = beam_y(0)                       # where it is built


def tips(y):
    """Angle of the tray while the beam stands at y: a post holds its arm back."""
    return -math.atan2(max(0.0, y - (LAST - TIPS)), ARM)


def pulley(x, r, wide=.075, bore=.045, turn=None, surface="oak"):
    """A flat pulley of oak with an iron hub, a little higher in the middle. Stands inside moving(...), its axle along x."""
    w = wide / 2
    with placed((x, 0, 0), Y90):
        inner = max(bore + .022, r - .035)
        lathe(surface, [(bore, -w * .55), (inner, -w * .55), (inner + .004, -w), (r - .003, -w), (r, 0), (r - .003, w), (inner + .004, w), (inner, w * .55), (bore, w * .55), (bore, -w * .55)], sides=36, edge=.0015)
        lathe("iron_forged", [(bore - .002, -w - .008), (bore + .014, -w - .008), (bore + .016, -w * .5), (bore + .016, w * .5), (bore + .014, w + .008), (bore - .002, w + .008)], sides=24)
        if r - bore > .06:
            for k in range(4):
                a = pi / 2 * k + .4
                for s in (-1, 1):
                    bolt(((bore + r) / 2 * math.cos(a), (bore + r) / 2 * math.sin(a), s * w * .55), None if s > 0 else turned(pi), .016)


def strap(x, a, b, wide=.060, thick=.006):
    """A flat leather belt round two pulleys (y, z, radius) that turn the same way. It looks the same everywhere, so it stands still."""
    (ay, az, ar), (by, bz, br) = a, b
    ar, br = ar + thick / 2, br + thick / 2
    long, t = math.dist((ay, az), (by, bz)), math.atan2(bz - az, by - ay)
    k = math.acos((ar - br) / long)
    line = [(x, ay + ar * math.cos(q), az + ar * math.sin(q)) for q in (t + k + (2 * pi - 2 * k) * i / 14 for i in range(15))]
    line += [(x, by + br * math.cos(q), bz + br * math.sin(q)) for q in (t - k + 2 * k * i / 14 for i in range(15))]
    coarse(sweep("leather", line, rect(wide, thick), closed=True))
    for s in (-1, 1):                                           # where its ends are laced together
        p = V(line[14]).lerp(V(line[15]), .5) + V((s * wide * .25, 0, 0))
        out = V((0, line[14][1] - ay, line[14][2] - az)).normalized()
        nail(p + out * thick / 2, out, .010, "bronze")


def bush(place, r, wide, turn=Y90, more=.012):
    """A bronze bush with a rim on both sides."""
    w = wide / 2
    lathe("bronze", [(r, -w - .006), (r + more + .006, -w - .006), (r + more + .006, -w), (r + more, -w), (r + more, w), (r + more + .006, w), (r + more + .006, w + .006), (r, w + .006), (r, -w - .006)], place, turn, sides=28)


def handful(long=.24, radius=.042, count=20, seed=1, tied=True):
    """Some cut ears, tied with a stalk; along x, their heads east. One part."""
    d = random.Random(seed)
    points, faces = [], []
    for i in range(count):
        a, r = 2.4 * i, radius * math.sqrt((i + .5) / count)
        y, z = r * math.cos(a), r * math.sin(a)
        ear(points, faces, V((-long / 2 + d.uniform(0, .03), y * 1.15, z)), V((long / 2 - d.uniform(0, .05), y * 1.5, z * 1.4)), .0045, .0090, .085)
    if tied:
        k = len(points)
        ring = [(q, 1.10 * radius * math.cos(t), 1.10 * radius * math.sin(t)) for q in (-.016, .010) for t in (2 * pi * j / 8 for j in range(8))]
        points += [V(p) for p in ring]
        faces += [(k + j, k + (j + 1) % 8, k + 8 + (j + 1) % 8, k + 8 + j) for j in range(8)]
    return coarse(sheet("straw", points, faces, grain=0))


def ear(points, faces, a, b, thin, thick, head):
    """A stalk from a to b, three-sided, with a pointed head of the length `head` at b."""
    way_ = (b - a).normalized()
    x = way_.cross(V((0, 0, 1)) if abs(way_.z) < .9 else V((0, 1, 0))).normalized()
    y = way_.cross(x)
    side = [x * math.cos(t) + y * math.sin(t) for t in (0, 2 * pi / 3, 4 * pi / 3)]
    k, neck = len(points), b - way_ * head
    points += [a + s * thin for s in side] + [neck + way_ * head * .3 + s * thick for s in side] + [neck, b]
    faces += [(k + q, k + (q + 1) % 3, k + 6) for q in range(3)]
    faces += [(k + 6, k + 3 + q, k + 3 + (q + 1) % 3)[::-1] for q in range(3)] + [(k + 3 + q, k + 3 + (q + 1) % 3, k + 7) for q in range(3)]


def fewer(*pairs):
    """Some surfaces of the shared parts become others, so that the whole keeps to eight. Call it last."""
    for thing, _ in parts:
        name = thing.name.split(".")[0]
        for old, new in ({"oak_dark": "oak", "steel": "iron_forged", "bark": "oak", "brass": "bronze", "rope": "leather"} | dict(pairs)).items():
            if name == old:
                thing.data.materials.clear()
                thing.data.materials.append(bpy.data.materials.get(new) or bpy.data.materials.new(new))
                thing.name = new
                break
