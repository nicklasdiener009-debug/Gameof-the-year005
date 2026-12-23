"""The numbers of the windmill, and the few shapes that several of its areas share.

x east, y north, z up, metres from the middle of the footprint. All that belongs to the cap is built round the upright
middle axis of the tower. The way of the force and its speeds, in rounds for one round of the drive shaft:

    sails and windshaft 1/3 | brake wheel 60 : wallower 40 | upright shaft 1/2 | great spur wheel 72 : pinion 36 |
    lay shaft -1 | bevel wheels 24 : 24 | drive shaft -1 (round +x), out in the west
    beside it: great spur wheel 72 : 12 | governor -3
"""
import math

from kit import *

SAILS, UPRIGHT, LAY, DRIVE, GOVERNOR = 1 / 3, 1 / 2, -1.0, -1.0, -3.0
SHAFT = 1.5

# The foot of stone: a round wall with four arches, buttresses between them.
FOOT_TOP = 4.72                             # under the cornice
INSIDE = 2.36                               # its inner radius
ARCH, SPRING, BAND = 1.90, 2.25, .26        # clear width of the inner arch, where it bends, depth of a ring of stones
FLOOR = 5.05                                # top of the first floor


def outer(z):
    """Radius of the wall's outer face."""
    return 3.10 - .045 * z


# The tower: eight sides. Side k looks along 45 * k degrees, 0 is east, 6 south.
LOW, HIGH = 5.05, 17.05
IN_LOW, IN_HIGH = 2.42, 1.56                # from the axis to the middle of a side at these heights
SLOPE = math.atan((IN_LOW - IN_HIGH) / (HIGH - LOW))
HALF = math.tan(pi / 8)                     # half a side for an inner radius of 1
GALLERY, REACH = 11.15, 3.36                # top of the gallery's planks, its inner radius


def inner(z):
    return IN_LOW + (IN_HIGH - IN_LOW) * (z - LOW) / (HIGH - LOW)


def corner(k, z, more=0.0):
    """A corner of the tower at height z: k + 1/2 eighths of a round."""
    a, r = pi / 4 * (k + .5), (inner(z) + more) / math.cos(pi / 8)
    return V((r * math.cos(a), r * math.sin(a), z))


def side(k, z=LOW, out=0.0):
    """Lays a drawing on side k: x along the side (to the left seen from inside), y up the slope from height z, z out."""
    a = pi / 4 * k
    x, n = V((-math.sin(a), math.cos(a), 0)), V((math.cos(a), math.sin(a), 0))
    y = V((0, 0, 1)) * math.cos(SLOPE) - n * math.sin(SLOPE)
    face = x.cross(y)
    turn = Matrix((x, y, face)).transposed().to_4x4()
    return at(n * inner(z) + V((0, 0, z)) + face * out, turn)


def up(z0, z):
    """How far up the slope height z lies above z0."""
    return (z - z0) / math.cos(SLOPE)


# The cap.
CURB = 17.28                                # top of the ring that lies on the tower
RACK, RACK_TEETH, RACK_MODULE = 1.80, 100, .036     # its toothed ring: pitch radius
SHEER, SHEERS, SHEER_HIGH = .74, 17.66, .22      # the two long beams of the cap: beside the middle, their top, their height
CAP = SHEER / HALF                          # inner radius of the cap's eight posts
EAVES = 20.86                               # underside of the hood's foot
TILT = math.radians(8)
CROSS = V((0, 0, 19.15))                    # here the windshaft crosses the axis of the tower
WIND = V((0, -math.cos(TILT), math.sin(TILT)))       # the way the windshaft looks
AXLE = turned(pi / 2 - TILT)                # its z is WIND, its y the way up in the plane of the sails
HUB = 3.42                                  # from CROSS to the plane of the sails
TIP = 5.90                                  # the furthest point of a sail

# Brake wheel and wallower: a pair of bevel wheels whose axles cross at 98 degrees.
BRAKE, WALLOWER = 60, 40
BRAKE_R = 1.05
COG = 2 * BRAKE_R / BRAKE                   # module
BETWEEN = pi / 2 + TILT
CONE_1 = math.atan2(math.sin(BETWEEN), WALLOWER / BRAKE + math.cos(BETWEEN))
CONE_2 = BETWEEN - CONE_1
FAR = BRAKE_R / math.sin(CONE_1)            # from CROSS to the outer end of the pitch line

# Great spur wheel, pinion of the lay shaft, pinion of the governor.
GREAT, PINION, SMALL = 72, 36, 12
MODULE = 1.10 * 2 / GREAT
GREAT_Z = 3.22
LAY_X = -MODULE * (GREAT + PINION) / 2
BRIDGE = 2.70                               # top of the bridge beams, .28 high
GOV_A = math.radians(-37.5)               # a gap of the great wheel lies there
GOV = V((math.cos(GOV_A), math.sin(GOV_A), 0)) * MODULE * (GREAT + SMALL) / 2
BEVEL, BEVEL_MODULE = 24, .0205

# The tail wheel behind the cap: its axle lies along x, its force goes down a slanting shaft to a worm on the rack.
TAIL = V((0, 4.14, 19.95))
TAIL_R = 1.36
TAIL_X = .98                                # where the slanting shaft runs
WORM = V((TAIL_X, RACK + .078, 17.12))


def cone_wheel(teeth, cone, far, long, tooth, crown=.9, root=1.15, slim=.44):
    """Points and faces of the teeth of a bevel wheel, one closed block each, round z with the tip of the cone at 0. The
    teeth reach from `far` inwards by `long`; tooth: module at the outer end."""
    out = []
    for i in range(teeth):
        a, points = 2 * pi * i / teeth, []
        for d in (far, far - long):
            k = d / far
            for h, w in ((-root, slim * 1.24), (.1, slim), (crown, slim * .52)):
                r, z = d * math.sin(cone) + h * tooth * k * math.cos(cone), d * math.cos(cone) - h * tooth * k * math.sin(cone)
                for s in (-1, 1):
                    b = a + s * w * pi / teeth
                    points.append((r * math.cos(b), r * math.sin(b), z))
        out.append(points)
    # per end: 0 1 root, 2 3 middle, 4 5 crown
    faces = [(0, 1, 3, 2), (2, 3, 5, 4), (6, 8, 9, 7), (8, 10, 11, 9), (0, 2, 8, 6), (2, 4, 10, 8), (1, 7, 9, 3), (3, 9, 11, 5), (4, 5, 11, 10), (0, 6, 7, 1)]
    return out, faces


def solid(points, faces, surface, place=None, edge=0, look=None, **more):
    """A closed shape from points and faces whose order need not be right. look: the level angle its length or front has;
    make.py cuts large parts along their own axes, so parts that stand square to these stay light."""
    if look is not None:
        back = turned(0, 0, -look)
        points, place = [back @ V(p) for p in points], (place or Matrix()) @ turned(0, 0, look)
    mesh = raw(points, faces)
    shape = bmesh.new()
    shape.from_mesh(mesh)
    bmesh.ops.recalc_face_normals(shape, faces=shape.faces)
    shape.to_mesh(mesh)
    shape.free()
    return finish(mesh, surface, place, edge, **{"rounds": 1, **more})


def section(surface, a, b, first, last, **more):
    """A straight piece from a to b whose outline goes over from `first` to `last` (lists of offsets as vectors)."""
    n = len(first)
    a, b = V(a), V(b)
    faces = [tuple(range(n - 1, -1, -1)), tuple(range(n, 2 * n))] + [(i, (i + 1) % n, (i + 1) % n + n, i + n) for i in range(n)]
    return solid([a + V(p) for p in first] + [b + V(p) for p in last], faces, surface, **more)




def coarse(thing, k):
    """make.py cuts large faces every 9 cm so that shade can fall off along them. This part is cut only every k times
    that: it is broad, plain or mostly hidden."""
    thing.data.transform(Matrix.Diagonal((1 / k, 1 / k, 1 / k, 1)))
    thing.matrix_world = thing.matrix_world @ Matrix.Diagonal((k, k, k, 1))
    for m in thing.modifiers:
        if m.type == "BEVEL":
            m.width /= k
    return thing
