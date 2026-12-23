"""How the Weaving Shed moves, see plan.py. T counts turns of the drive shaft; two picks in a turn."""
import math

from mathutils import Matrix

from moves import Row, moved
from weaving_shed import plan
from workshops.moves import shared, split          # noqa: F401  (split is asked for by the film)

PERIOD = 24


def about_x(y, z, angle, x=0.0):
    return Matrix.Translation((x, y, z)) @ Matrix.Rotation(angle, 4, "X")


def sheet(y0, z0, y1, z1, rest_long):
    """Threads that lie along z of their node: from a still end to a moving one."""
    dy, dz = y1 - y0, z1 - z0
    return about_x(y0, z0, -math.atan2(dy, dz)), math.hypot(dy, dz) / rest_long


def special(name, does, rest, film=True):
    x = rest.translation.x
    if name in ("sley", "sley_west"):
        return Row("sley", .5, lambda u: (about_x(*plan.PIVOT, plan.sley(u / 2)), 1.0))
    if name == "shuttle":
        return Row(name, 1, lambda u: (about_x(*plan.PIVOT, plan.sley(u), plan.flight(u)), 1.0))
    if name.startswith("picker_"):
        s = -1 if name.endswith("west") else 1
        return Row(name, 1, lambda u: (about_x(*plan.PIVOT, plan.sley(u)) @ Matrix.Translation((s * plan.STICK[0], *plan.STICK[1:])) @ Matrix.Rotation(-s * plan.picker(s, u), 4, "Y"), 1.0))
    if name.startswith("frame_"):
        k = int(name[-1])
        return Row(name, 1, lambda u: (Matrix.Translation((0, plan.FRAMES[k], plan.LEVEL + plan.frame_z(k, u))), 1.0))
    if name.startswith("lever_"):
        k = int(name[-1])
        return Row(name, 1, lambda u: (about_x(*plan.LEVER, plan.lever(k, u)), 1.0))
    if name.startswith("warp_front_"):
        k = int(name[-1])
        return Row(name, 1, lambda u: sheet(plan.FELL, plan.LEVEL, plan.FRAMES[k], plan.LEVEL + plan.frame_z(k, u), does["length"]))
    if name.startswith("warp_back_"):
        k = int(name[-1])
        return Row(name, 1, lambda u: sheet(plan.LEASE, plan.LEVEL, plan.FRAMES[k], plan.LEVEL + plan.frame_z(k, u), does["length"]))
    if name == "cloth_roll":
        return Row(name, 24, lambda u: (about_x(plan.ROLL[0], plan.ROLL[1], plan.taken(24 * u)), 1.0))
    if name == "pawl_lever":
        return Row(name, .5, lambda u: (about_x(plan.ROLL[0], plan.ROLL[1], plan.pawl(u / 2), x), 1.0))
    if name == "pull_rod":
        return Row(name, .5, lambda u: (Matrix.Translation((x, plan.MAIN - plan.PULL, plan.PIVOT[1] + plan.rod_z(u / 2))), 1.0))
    return shared(name, does, rest, film)

