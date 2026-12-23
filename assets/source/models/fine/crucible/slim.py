"""Fewer triangles for this machine alone, called at the end of every area's make().

make.py cuts a part longer than .18 every .09, so that shade can fall off along it; in this hall of long timbers and wide
boards that was most of the 880,000 triangles. A part handed over at a sixth of its size and scaled up again is cut
every .54. Round edges get one step instead of two, and the smallest none."""
import kit
from mathutils import Matrix

K = 6.0


def slim():
    done = {}
    for thing, _ in kit.parts:
        mesh = thing.data
        if not mesh.vertices:
            continue
        xs = [[v.co[i] for v in mesh.vertices] for i in range(3)]
        size = max((max(c) - min(c)) * s for c, s in zip(xs, thing.matrix_world.to_scale()))
        for bevel in [m for m in thing.modifiers if m.type == "BEVEL"]:
            if bevel.width < .0032 or size < .09:
                thing.modifiers.remove(bevel)
            else:
                bevel.segments = 1
        if size > .18:
            if mesh not in done:
                done[mesh] = copy = mesh.copy()
                copy.transform(Matrix.Scale(1 / K, 4))
            thing.data = done[mesh]
            thing.matrix_world = thing.matrix_world @ Matrix.Scale(K, 4)
            for bevel in [m for m in thing.modifiers if m.type == "BEVEL"]:
                bevel.width /= K
