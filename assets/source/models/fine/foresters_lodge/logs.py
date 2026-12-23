"""The trunks on their way through the lodge: ten of them, each of three logs that lie end to end until the saw parts them."""
from foresters_lodge.common import *


def make():
    for k in range(m.LIVES):
        for j in range(3):
            with own(f"log_{k}_{j + 1}"):
                log(k, j)
    calm()


def log(k, j):
    """Bark with its ridges, the sawn ends with wood and a rim of bark. x along the log. The shape of the whole trunk comes
    from one function, so that its three logs fit."""
    d = random.Random(k * 7 + 3)
    waves = [(d.uniform(0, 6.3), d.uniform(2.0, 5.0), d.uniform(0, 6.3)) for _ in range(3)]
    sides, rows = 18, 5

    def spot(x, i, less=1.0):
        a = 2 * pi * i / sides
        r = m.THICK - .0055 + .0022 * math.sin(2 * a + waves[0][0] + waves[0][1] * x) + .0022 * math.sin(3 * a + waves[1][0] - waves[1][1] * x) + (.0030 if (i * 7 + int(x * 9 + 9) * 5) % 4 == 0 else -.0010)
        return (x - (j - 1) * m.PIECE, r * less * math.cos(a), r * less * math.sin(a))
    x0, x1 = (j - 1.5) * m.PIECE + .0007, (j - .5) * m.PIECE - .0007
    points = [spot(x0 + (x1 - x0) * r / rows, i) for r in range(rows + 1) for i in range(sides)]
    faces = [(r * sides + i, r * sides + (i + 1) % sides, r * sides + sides + (i + 1) % sides, r * sides + sides + i) for r in range(rows) for i in range(sides)]
    coarse(finish(raw(points, faces), "bark", None, 0, grain=0))
    for x, way in ((x0, -1), (x1, 1)):
        ring = [spot(x, i) for i in range(sides)] + [spot(x, i, .945) for i in range(sides)]
        quads = [(i, i + sides, (i + 1) % sides + sides, (i + 1) % sides) for i in range(sides)]
        coarse(finish(raw(ring, quads if way < 0 else [f[::-1] for f in quads]), "bark", None, 0))
        disc = [V(spot(x, i, .945)) for i in range(sides)]
        coarse(finish(raw(disc, [tuple(range(sides))[::way]]), "oak", None, 0))
    # stubs of sawn off branches
    if (k + j) % 3 == 0:
        a, x = d.uniform(0, 6.28), d.uniform(-.15, .15)
        way = V((.0, math.cos(a), math.sin(a)))
        p = V((x, 0, 0)) + way * (m.THICK - .012)
        lathe("bark", [(.034, -.004), (.028, .006), (.026, .012)], p, towards(way), sides=9)
        lathe("oak", [(.026, .0118), (0, .012)], p, towards(way), sides=9)
