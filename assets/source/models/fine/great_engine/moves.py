"""Shafts and the rose spin; each beam, rod and piston follows its own crank pin, a quarter round after the last."""
from mathutils import Matrix

from moves import Row
from great_engine import sizes as s


def at(rest, y, z, angle):
    return Matrix.Translation((rest.translation.x, y, z)) @ Matrix.Rotation(angle, 4, "X") @ rest.to_3x3().to_4x4()


def special(name, does, rest, film=True):
    part, _, side = name.partition("_")
    if side not in s.SIDES:
        return None
    lead = s.SIDES[side][1]
    if part == "beam":
        return Row(name, 3, lambda u: (at(rest, s.PIVOT_Y, s.PIVOT_Z, s.beam(u + lead)), 1.0))
    if part == "pitman":
        def place(u):
            y, z = s.pin(u + lead)
            return at(rest, y, z, s.lean(u + lead) - s.lean(lead)), 1.0
        return Row(name, 3, place)
    if part == "piston":
        return Row(name, 3, lambda u: (Matrix.Translation((0, 0, -s.ARM * (s.beam(u + lead) - s.beam(lead)))) @ rest, 1.0))
    return None


def split(thing, film=True):
    return None
