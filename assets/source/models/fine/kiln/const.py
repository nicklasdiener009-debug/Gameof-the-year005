"""What all parts of the Draught Kiln share: its measures, its twelve sides, the oven's motion.

The chapter house: twelve sides round the point C, which lies .25 north of the middle, so that the ways from the two belts
(x -1.5 and 1.5) have room for their soft bend of 30 degrees into the doors at 240 and 300 degrees. Way out at 90 degrees.

Changed from the first design, and why:
- The shaft is not lifted but lowered: a fire can't have a shaft through its middle, and over the vault it would be 5 m up. So
  the two pairs of 36-tooth wheels stand upside down: they take the force into the undercroft (z .55), under the turning floor, and
  up again in the east. There it drives the floor (pinion 12 on crown wheel 144) and, through a mitre pair, a shaft to the south
  that works the oven: a crank wheel (14 on 42), a rocking lever with the pusher ram, and a beam that lifts the fire door.
- No lifting shutters and no cam ring: they hid the work, and the cam rail read as a stair to nowhere. The bays in front stand
  open, the south one wide; iron leaves stay at the back; the gallery is flat.
- Slate on the vault, for the roof colour tells the kind of machine; the chimney above it is of moulded brick.
- The cowl is a smoke jack: the draught turns a fan of twelve vanes.
"""
from contextlib import contextmanager

import kit

from workshops.shared import *
from parts import shared as ps

UP = V((0, 0, 1))
YC = .25
C = V((0, YC, 0))
SIDES = [pi / 6 * k for k in range(12)]             # middles of the sides, counted from the east
CORNERS = [pi / 6 * (k + .5) for k in range(12)]
INS, OUTS = (240, 300), (90,)                       # degrees
SHUT = [1, 2, 4, 5]                 # fixed iron leaves, at the back only
WIDE = 9                            # the open bay in the south
WIDE_HALF, WIDE_SPRING = .43, 1.55
T15, C15 = math.tan(pi / 12), math.cos(pi / 12)

A = 2.0                             # face of the brick wall, from the middle of the kiln to the middle of a side
SILL, SPRING, HALF = .93, 1.60, .36  # doors
TIP = tip(2 * HALF, SPRING)          # 2.22
WALL_TOP = 3.42
SLOT = (2.47, 3.40)                 # the slit in which a stem goes up
SHUTTER = 1.897                     # middle of the shutters, from the middle of the kiln
FLOOR = .986                        # the fire bricks of the turning floor; the ribs between them end at .991

LOW = .55                           # height of the low shaft, its y is YC
GAP = math.hypot(YC, SHAFT - LOW)   # between the shafts of a pair of wheels
SLANT = math.atan2(YC, SHAFT - LOW)
WHEEL = 2.560                       # x of the pairs
FRAME = 2.425                       # x of the forged portal
RING_Z = 2.372                      # middle of the gallery's floor ring
RAIL = 2.118                        # radius of its hand rail

# the oven: places in y (north) and z
CRANK_Y, CRANK_Z, CRANK, DOOR_CRANK = -2.45, .998, .135, .060
PIVOT_Z, RAM_Z = .30, 1.75          # of the rocking lever; height of the ram
BEAM_Y, BEAM_Z, BEAM_OUT, BEAM_IN = -1.75, 2.10, .70, 1.34
PULL = BEAM_Z - CRANK_Z             # length of the pull rod
DOOR_Y = YC - .66


def oven(u):
    """The oven after u of the crank wheel's turn (3 turns of the shaft): angle of the pin, lean of the lever, where the
    lower and upper end of the pull rod are (y, z), and the tilt of the beam (positive: its inner end is up)."""
    a = pi - 2 * pi * u
    lean = math.atan2(CRANK * math.cos(a), CRANK_Z - PIVOT_Z + CRANK * math.sin(a))
    low = (CRANK_Y + DOOR_CRANK * math.cos(a - pi / 2), CRANK_Z + DOOR_CRANK * math.sin(a - pi / 2))
    end = lambda g: (BEAM_Y - BEAM_OUT * math.cos(g), BEAM_Z - BEAM_OUT * math.sin(g))
    g0, g1 = -.5, .5            # the further the inner end is up, the lower the outer one
    for _ in range(40):
        g = (g0 + g1) / 2
        g0, g1 = (g, g1) if math.dist(end(g), low) > PULL else (g0, g)
    return a, lean, low, end(g), g


def polar(r, a, z=0):
    return V((r * math.cos(a), YC + r * math.sin(a), z))


def side(a, r=0.0, z=0.0):
    """A place on a side: x to the right as seen from outside, y inwards, z up. Stand plates up with X90."""
    return at(polar(r, a, z), turned(0, 0, a + pi / 2))


def twelve(surface, profile, only=None, edge=.004, **more):
    """A ring of twelve straight lengths, one on each side. profile: closed line of (distance from the middle, z)."""
    for k in only if only is not None else range(12):
        a = SIDES[k]
        lathe(surface, [(r / C15, z) for r, z in profile], C, sides=1, start=a - pi / 12, end=a + pi / 12, edge=edge, rounds=1, **more)


def piece(surface, points, faces, uv):
    """A small part whose faces and places in the scan are given, without round edges. Up to .18 m it stays as it is."""
    mesh = raw(points, faces)
    layer = mesh.uv_layers.new(name="UVMap")
    du, dv, k = dice().random() * 5, dice().random() * 5, 0
    for face in faces:
        for i in face:
            layer.data[k].uv = (uv[i][0] + du, uv[i][1] + dv)
            k += 1
    return finish(mesh, surface, edge=0, uv=False)


def closed(surface, points, faces, edge=0, **more):
    """A part from points and faces in any direction; its faces are turned outwards here."""
    mesh = raw(points, faces)
    shape = bmesh.new()
    shape.from_mesh(mesh)
    bmesh.ops.recalc_face_normals(shape, faces=shape.faces)
    shape.to_mesh(mesh)
    shape.free()
    return finish(mesh, surface, edge=edge, rounds=1, **more)


def rings(surface, sections, edge=0, round_=False, **more):
    """A skin over outlines with the same number of points, with a lid at both ends, or closed to a ring."""
    n, k = len(sections[0]), len(sections)
    faces = [(i * n + q, i * n + (q + 1) % n, (i + 1) % k * n + (q + 1) % n, (i + 1) % k * n + q) for i in range(k if round_ else k - 1) for q in range(n)]
    if not round_:
        faces += [tuple(range(n)), tuple(range(k * n - n, k * n))]
    return closed(surface, [p for s in sections for p in s], faces, edge, **more)


def only(thing, keep):
    """Takes faces away that nobody can see. keep(normal, middle) in the part's own directions."""
    shape = bmesh.new()
    shape.from_mesh(thing.data)
    shape.normal_update()
    bmesh.ops.delete(shape, geom=[f for f in shape.faces if not keep(f.normal, f.calc_center_median())], context="FACES")
    shape.to_mesh(thing.data)
    shape.free()
    return thing


@contextmanager
def whole(name, origin, **does):
    """A moving part that turns about origin, its pieces given in the machine's own places."""
    with moving(name, origin, **does), placed(tuple(-c for c in origin)):
        yield


def thrift(least=.0055):
    """At the end of an area's make(): every round edge in one step, and none where it is too small to see."""
    for thing, _ in kit.parts:
        for edge in [m for m in thing.modifiers if m.type == "BEVEL"]:
            if edge.width < least:
                thing.modifiers.remove(edge)
            else:
                edge.segments = 1
