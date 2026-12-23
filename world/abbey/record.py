"""Runs the plan of the buildings (world/abbey_blocks.py) and keeps what each box is meant to be.

The boxes stop a body; the models are only seen. Both come from the same plan, so they can't drift apart: a wall
that is moved there takes its stones, its windows and its roof along. Metres; x east, z north, y up, as in the plan.
"""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "world"))
import abbey_blocks as plan  # noqa: E402

ASIDE = -480            # how far the crypt lies from what it is under, as in build_abbey.py


class Recorded(plan.Place):
    """A place of the plan that also writes down its walls, stairs and covers as such."""

    def __init__(self, *a, **k):
        super().__init__(*a, **k)
        self.things = []
        self._inside = 0        # > 0 while a thing that is written down puts its own boxes

    def _whole(self, what, **about):
        self.things.append({"what": what, "first": len(self.blocks), **about})
        self._inside += 1
        return len(self.things) - 1

    def _done(self, k):
        self._inside -= 1
        self.things[k]["last"] = len(self.blocks)

    def box(self, kind, x0, z0, x1, z1, y0, y1):
        if not self._inside:
            k = self._whole("box", kind=kind, at=(x0, z0, x1, z1, y0, y1))
            super().box(kind, x0, z0, x1, z1, y0, y1)
            return self._done(k)
        return super().box(kind, x0, z0, x1, z1, y0, y1)

    def _keep(self, name, about, *a, **k):
        if self._inside:
            return getattr(super(), name)(*a, **k)
        one = self._whole(name, **about)
        out = getattr(super(), name)(*a, **k)
        self._done(one)
        return out

    def wall(self, x0, z0, x1, z1, high, gaps=(), thick=.6, y=0.0, kind="wall"):
        return self._keep("wall", dict(at=(x0, z0, x1, z1), high=high, gaps=[(*g, 0)[:4] for g in sorted(gaps)], thick=thick, y=y, kind=kind),
                          x0, z0, x1, z1, high, gaps, thick, y, kind)

    def cover(self, *at, long=2.0, deep=.8, high=plan.COVER, kind="cover"):
        for one in at:
            x, z, length = (*one, long)[:3]
            self._keep("cover", dict(at=(x, z), long=length, deep=deep, high=high, kind=kind), one, long=long, deep=deep, high=high, kind=kind)

    def slab(self, kind, x0, z0, x1, z1, y0, y1, hole=None):
        return self._keep("slab", dict(kind=kind, at=(x0, z0, x1, z1, y0, y1), hole=hole), kind, x0, z0, x1, z1, y0, y1, hole)

    def stairs(self, x, z, way, high, wide=1.6, y=0.0):
        return self._keep("stairs", dict(at=(x, z), way=way, high=high, wide=wide, y=y), x, z, way, high, wide, y)

    def room(self, x0, z0, x1, z1, high, doors, thick=.6, y=0.0, kind="wall"):
        """As in the plan, but its corners are known: `ends` says where a wall meets another at each end."""
        first = len(self.things)
        super().room(x0, z0, x1, z1, high, doors, thick, y, kind)
        for side, wall in zip("NSEW", self.things[first:]):
            wall["side"], wall["room"] = side, (x0, z0, x1, z1)

    def house(self, x0, z0, x1, z1, doors, upper=False, high=3.2):
        first = len(self.things)
        super().house(x0, z0, x1, z1, doors, upper, high)
        for one in self.things[first:]:
            one["house"] = (x0, z0, x1, z1, upper, high)

    def stairhead(self, x=0.0, z=0.0, open_="S", deep=4.0):
        self._keep("stairhead", dict(at=(x, z), open=open_, deep=deep), x, z, open_, deep)


def places():
    """Every building and hall of the plan, with its boxes, spots and things; heights count from its own floor."""
    data = json.loads((ROOT / "docs/plan/world-art/map/expedition.json").read_text("utf-8"))
    above = [Recorded(one, 0.0) for one in data["buildings"]]
    for one in above:
        plan.SHAPES[one.name](one)
    below = [Recorded(one, 0.0, ASIDE) for one in data["crypt"]]
    plan.crypt(below)
    for one in data["stairs"]:
        below[0].stairhead(one["x"] - below[0].x, one["z"] + ASIDE - below[0].z, "NS")
    return above, below
