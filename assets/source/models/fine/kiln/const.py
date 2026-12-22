"""What all parts of the Draught Kiln share: its measures, its twelve sides, the wave of the cam ring.

The chapter house: twelve sides round the point C, which lies .25 north of the middle, so that the ways from the two belts
(x -1.5 and 1.5) have room for their soft bend of 30 degrees into the doors at 240 and 300 degrees. Way out at 90 degrees.

Changed from the first design, and why:
- The shaft is not lifted but lowered: a fire can't have a shaft through its middle, and over the vault it would be 5 m up. So
  the two pairs of 36-tooth wheels stand upside down: they take the force into the undercroft (z .55), under the turning floor, and
  up again in the east. There it also drives the floor (pinion 12 on crown wheel 144) and, on the west side, an upright shaft
  that turns the cam ring (pinion 12 on 288 teeth). Both low shafts at the edges turn -1, the one in between +1.
- The shutters rise in a slot inside the wall, like a portcullis, so that the carved frames stay free. Each has a stem with a
  roller that rides on the cam ring outside: a round gallery of forged lancets that swells to a wave .78 m high.
- Slate on the vault, for the roof colour tells the kind of machine; the chimney above it is of moulded brick.
- The cowl is a smoke jack: the draught turns a fan of twelve vanes.
"""
from workshops.shared import *
from parts import shared as ps

UP = V((0, 0, 1))
YC = .25
C = V((0, YC, 0))
SIDES = [pi / 6 * k for k in range(12)]             # middles of the sides, counted from the east
CORNERS = [pi / 6 * (k + .5) for k in range(12)]
INS, OUTS = (240, 300), (90,)                       # degrees
SHUT = [k for k in range(12) if k * 30 not in INS + OUTS]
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
UPRIGHT = 2.2 * (1 + 12 / 288)      # the upright shaft stands this far west of the middle

RING = 2.2                          # pitch radius of the cam ring
RING_Z = 2.372                      # middle of its toothed rim
RAIL = 2.118                        # radius of the wave, where the rollers run
ROLLER, REST, LIFT = .034, 2.556, .78
CREST, RISE = math.radians(12), math.radians(54)    # half of the flat top, and how long the wave rises
CREST_AT = math.radians(270)        # where the crest stands at rest


def soft(t):
    t = min(1, max(0, t))
    return t * t * (3 - 2 * t)


def wave(a):
    """How far a roller is lifted, 0 to 1, a radians away from the middle of the crest."""
    a = abs((a + pi) % (2 * pi) - pi)
    return 1 - soft((a - CREST) / RISE)


def rail(a):
    """Upper face of the rail there: a roller's radius below its axis, square to the slope."""
    d = .002
    slope = (wave(a + d) - wave(a - d)) * LIFT / (2 * d * RAIL)
    return REST + LIFT * wave(a) - ROLLER * math.sqrt(1 + slope * slope)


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
