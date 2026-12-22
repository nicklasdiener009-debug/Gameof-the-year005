"""Both belts of the hearth: ore comes in along x 0 from the south, bars go out to the north.

The joints lie at y -2.5 and 2.5, the edges of the hearth's footprint, and on every metre from there.
"""
from parts import belt_end, belt_straight, belt_trestle
from parts.shared import *


def row(name, first, last, legs, surface, early=.45, late=.45):
    """A belt whose joints lie on every metre from y `first` to y `last`, with a drum beyond both."""
    with placed((0, first, 0), turned(0, 0, pi)):
        belt_end.make(f"{name}_start", surface, early, start=True)
    for i in range(round(last - first)):
        with placed((0, first + i, 0)):
            belt_straight.make(f"{name}_{i + 1}", surface)
    with placed((0, last, 0)):
        belt_end.make(f"{name}_end", surface, late)
    for y in legs:
        with placed((0, y, 0)):
            belt_trestle.make()


def lump(size):
    """A broken piece of ore, lying on its flattest side."""
    d = dice()
    shape = bmesh.new()
    for _ in range(16):
        n = V((d.gauss(0, 1), d.gauss(0, 1), d.gauss(0, 1))).normalized() * size * d.uniform(.82, 1.05)
        shape.verts.new((n.x * 1.2, n.y * .95, n.z * .8))
    bmesh.ops.convex_hull(shape, input=shape.verts)
    for v in [v for v in shape.verts if not v.link_faces]:
        shape.verts.remove(v)
    seat = max(shape.faces, key=lambda f: f.calc_area())
    turn = seat.normal.rotation_difference(V((0, 0, -1))).to_matrix()
    bmesh.ops.transform(shape, matrix=turn.to_4x4(), verts=shape.verts)
    low = min(v.co.z for v in shape.verts)
    bmesh.ops.translate(shape, vec=(0, 0, -low), verts=shape.verts)
    mesh = bpy.data.meshes.new("ore")
    shape.to_mesh(mesh)
    shape.free()
    return finish(mesh, "slate" if d.random() < .62 else "iron_forged", None, .004, rounds=1, sharp=12)     # as in the lift


def bar(heat):
    """Cast bar, 0.50 x 0.11 x 0.08, wide side down. A cooling one is dark outside, the glow is left in its seams."""
    def ring(z, less):
        x, y, c = .055 - less, .25 - less, .010
        return [(x - c, -y, z), (x, c - y, z), (x, y - c, z), (x - c, y, z), (c - x, y, z), (-x, y - c, z), (-x, c - y, z), (c - x, -y, z)]
    rows = [ring(0, .003), ring(.004, 0), ring(.074, .013), ring(.080, .019), ring(.080, .026), ring(.0765, .030)]
    n = len(rows)
    mesh = raw([p for r in rows for p in r], [tuple(range(7, -1, -1)), tuple(range(8 * n - 8, 8 * n))]
               + [(i * 8 + q, i * 8 + (q + 1) % 8, i * 8 + 8 + (q + 1) % 8, i * 8 + 8 + q) for i in range(n - 1) for q in range(8)])
    finish(mesh, "iron_cast", None, 0, grain=1)
    # The edges go dark first, the middle of each face last.
    def field(x, y, place, turn):
        plate("hot_red", [(-x, -y), (x, -y), (x * 1.12, 0), (x, y), (-x, y), (-x * 1.12, 0)], .0014, place, turn, edge=0)
    if heat:
        field(.012 + .010 * heat, .10 + .11 * heat, (0, 0, .0766), None)
    if heat > .5:
        lean = math.atan2(.013, .070)
        for s in (-1, 1):
            field(.024, .215, (s * .0487, 0, .038), turned(0, s * (pi / 2 - lean)))
    teeth = [(q * math.cos(a), q * math.sin(a)) for i in range(8) for f, q in ((-.3, .013), (-.18, .0175), (.18, .0175), (.3, .013)) for a in (2 * pi * (i + f) / 8,)]
    plate("iron_cast", teeth, .004, (0, 0, .0785), holes=[circle(.006, 10)], edge=0)        # the maker's gear


def make():
    row("belt_in", -5.5, -2.5, (-5.75, -4.75, -3.25, -2.35), "oak", late=.35)      # its nose ends just before the lip of the lift's chute
    row("belt_out", 2.5, 5.5, (1.75, 3.25, 4.25, 5.75), "iron_forged", early=1.05)
    d = dice()
    heaps = [(-5.55, 3), (-4.95, 1), (-4.30, 4), (-3.62, 2), (-2.95, 3), (-2.40, 1)]
    k = 0
    for y, n in heaps:
        for i in range(n):
            k += 1
            with moving(f"ore_{k}", (d.uniform(-.05, .05) + (i % 2 - .5) * .15 * (n > 1), y + (i // 2) * .15 + d.uniform(-.02, .02), 1.0), slide="y", way=1), placed(turn=turned(0, 0, d.random() * 6)):
                lump(d.uniform(.050, .072))
    for i, (y, heat) in enumerate(((2.80, 1), (3.60, .4), (4.40, 0), (5.20, 0))):
        with moving(f"bar_out_{i + 1}", (d.uniform(-.012, .012), y, 1.0), turned(0, 0, d.uniform(-.03, .03)), slide="y", way=1, heat=heat):
            bar(heat)
