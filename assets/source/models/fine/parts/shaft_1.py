"""One metre of the oak drive shaft, along y from -0.5 to 0.5, its middle at height 0. The game lays one after the other.

An eight-sided oak beam, shrunk into forged rings. At the joint each piece brings half of an iron sleeve, with a wedge
through sleeve and oak that hands the force on. The end of a machine's shaft carries a claw coupling of its own.
"""
from parts.shared import *

R = .056                                # half its width over the flats


def make():
    along = towards((0, 1, 0))
    with moving("shaft", (0, 0, 0), spin="y", ratio=-1.0):
        eight = [(R / math.cos(pi / 8) * math.cos(a), R / math.cos(pi / 8) * math.sin(a)) for a in (pi / 4 * i + pi / 8 for i in range(8))]
        plate("oak", eight, 1.0, turn=along, edge=0, grain=2)
        for s in (-1, 1):
            # half a sleeve: thick at the joint, drawn out thin towards the oak
            line = [(.0610, .372), (.0665, .374), (.0680, .380), (.0690, .440), (.0750, .448), (.0750, .4985), (.0735, .5), (.0560, .5)]
            lathe("iron_forged", line if s > 0 else [(r, -y) for r, y in line[::-1]], turn=along, sides=24)
            for k in range(2):                              # rivets through the thin end, a wedge through the thick one
                a = pi * k + pi / 2
                rivet((.068 * math.cos(a), s * .398, .068 * math.sin(a)), towards((math.cos(a), 0, math.sin(a))), .009)
            loft_wedge(s)
        for y in (-.17, .17):                               # rings that keep the oak from splitting
            lathe("iron_forged", [(.0600, y - .017), (.0660, y - .016), (.0672, y - .012), (.0672, y + .012), (.0660, y + .016), (.0600, y + .017)], turn=along, sides=16)
        with placed((0, 0, 0), along):                      # the guild's mark: it shows that the shaft turns
            for a in (0, pi):
                with placed((R * math.cos(a) * 1.0, R * math.sin(a), 0), towards((math.cos(a), math.sin(a), 0))):
                    plate("bronze", [(q * math.cos(b), q * math.sin(b)) for i in range(12) for f, q in ((-.3, .017), (-.17, .0225), (.17, .0225), (.3, .017)) for b in (2 * pi * (i + f) / 12,)], .004, (0, 0, .002), edge=0)


def loft_wedge(s):
    """A forged wedge, longer than the sleeve is thick; its heads stand out on both sides."""
    rows = [(-.092, .0085), (-.088, .0105), (.088, .0145), (.094, .0125)]
    points = [(x, s * .474 + y, z) for x, w in rows for y, z in ((-.0065, -w), (.0065, -w), (.0065, w), (-.0065, w))]
    faces = [(0, 1, 2, 3), (15, 14, 13, 12)] + [(k * 4 + q, k * 4 + 4 + q, k * 4 + 4 + (q + 1) % 4, k * 4 + (q + 1) % 4) for k in range(3) for q in range(4)]
    mesh = raw(points, faces)
    shape = bmesh.new()
    shape.from_mesh(mesh)
    bmesh.ops.recalc_face_normals(shape, faces=shape.faces)
    shape.to_mesh(mesh)
    shape.free()
    finish(mesh, "steel", edge=.0015, rounds=1)
