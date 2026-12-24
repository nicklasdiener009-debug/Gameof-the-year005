"""The simple shapes of the glasshouse for greater distances, see ../far.py: the brick band, the glass walls and both slopes."""
from glasshouse.body import EAVES, PITCH, RIDGE, SILL, X, Y, math
from parts.auto_far import near

SIZE, GRID, OWN, INSIDE, POINTS = 2048, 1.5, {}, {}, {}


class Marks(dict):
    def get(self, name, default=None):
        return name if name.startswith(("port_", "way_", "smoke_")) else default


MARKS = Marks()


def shapes(d):
    more = dict(reach=.12, deep=.45)
    x, y = X + .15, Y + .15
    d.box((-x, -y, 0), (x, y, SILL), "ud", **more)
    around, inner = [(-x, -y), (x, -y), (x, y), (-x, y)], [(-X, -Y), (X, -Y), (X, Y), (-X, Y)]
    for i in range(4):                  # the sill
        j = (i + 1) % 4
        d.face(*((*p, SILL) for p in (around[i], around[j], inner[j], inner[i])), **more)
    x, y = X + .06, Y + .06
    for s in (-1, 1):
        wall = [(s * x, -s * y, SILL), (s * x, s * y, SILL), (s * x, s * y, EAVES), (s * x, -s * y, EAVES)]
        d.face(*wall, **more)
        end = [(-s * -x, s * y, SILL), (s * -x, s * y, SILL), (s * -x, s * y, EAVES), (0, s * y, RIDGE), (s * x, s * y, EAVES)]
        d.face(*end, **more)
        low, out = EAVES - .12 * math.tan(PITCH) + .06, X + .12
        slope = [(s * out, -s * (y + .06), low), (s * out, s * (y + .06), low), (0, s * (y + .06), RIDGE + .08), (0, -s * (y + .06), RIDGE + .08)]
        d.face(*slope, **more)
    d.bar([(0, -y - .1, RIDGE + .12), (0, y + .1, RIDGE + .12)], .2, .2, reach=.1)


LEVELS = {1: (shapes, 8500, 1, .012), 2: (shapes, 1500, 2, .04), 3: (shapes, 0, 1, 0)}
