"""A plain horse, only to show in pictures how large one is. The game puts its own horse where the node `horse_1` stands:
its nose looks to -y of the node, its hooves stand on the ring."""
from hearth import frame as smith
from horse_mill import horse
from horse_mill.sizes import *
from parts.shared import *

HIDE = "leather"


def skin(rows, sides=14):
    """A limb: rows of (x, y, z, half width across x, half size along the horse), square to the way."""
    line, rings = [V(r[:3]) for r in rows], []
    fine = []
    for i in range(len(rows) - 1):                      # softly through all rows
        for q in range(4):
            t = q / 4
            get = lambda j: V((*rows[max(0, min(len(rows) - 1, j))],))
            a, b, c, d = get(i - 1), get(i), get(i + 1), get(i + 2)
            fine.append(tuple(.5 * (2 * b[k] + (c[k] - a[k]) * t + (2 * a[k] - 5 * b[k] + 4 * c[k] - d[k]) * t * t + (3 * b[k] - a[k] - 3 * c[k] + d[k]) * t ** 3) for k in range(5)))
    fine.append(tuple(rows[-1]))
    for i, r in enumerate(fine):
        way = (V(fine[min(i + 1, len(fine) - 1)][:3]) - V(fine[max(i - 1, 0)][:3])).normalized()
        across = V((1, 0, 0))
        along = way.cross(across).normalized()
        rings.append([V(r[:3]) + across * r[3] * math.cos(a) + along * r[4] * math.sin(a) for a in (2 * pi * q / sides for q in range(sides))])
    return smith.loft(HIDE, rings, edge=0, grain=2)


def make():
    with placed((0, 0, 0), turned(0, 0, STAND)), moving("horse_1", (WALK, 0, FLOOR), walks=1, ratio=RATIO), placed((0, 0, -FLOOR)):
        ys = [horse.BODY[0][0] + (horse.BODY[-1][0] - horse.BODY[0][0]) * (.5 - .5 * math.cos(pi * i / 26)) for i in range(27)]
        smith.loft(HIDE, [horse.ring(min(y, horse.BODY[-1][0] - 1e-6), -.004, 28) for y in ys], edge=0, grain=1)
        # neck, head
        skin([(0, -.44, 1.20, .17, .30), (0, -.62, 1.33, .135, .255), (0, -.84, 1.54, .095, .190), (0, -1.02, 1.74, .078, .150), (0, -1.13, 1.88, .070, .118), (0, -1.16, 1.96, .050, .06)], 18)
        skin([(0, -1.04, 1.92, .060, .060), (0, -1.13, 1.88, .092, .115), (0, -1.22, 1.775, .092, .125), (0, -1.36, 1.63, .064, .086), (0, -1.48, 1.505, .056, .066), (0, -1.55, 1.44, .054, .062), (0, -1.585, 1.405, .036, .040)], 16)
        for s in (-1, 1):
            skin([(s * .045, -1.075, 1.955, .026, .020), (s * .058, -1.085, 2.02, .024, .014), (s * .056, -1.105, 2.09, .006, .005)], 8)
        # mane and tail
        skin([(0, -1.08, 1.99, .014, .035), (0, -.95, 1.90, .022, .055), (0, -.75, 1.74, .024, .060), (0, -.52, 1.60, .014, .030)], 8)
        skin([(0, .86, 1.36, .030, .030), (0, .96, 1.30, .042, .040), (0, 1.02, 1.05, .055, .050), (0, 1.02, .78, .045, .045), (0, 1.00, .56, .012, .012)], 10)
        # legs: a walk, two hooves on the ground straight below, two on their way
        f = FLOOR
        for x, y, lean, up in ((.135, -.50, -.20, 0), (-.135, -.50, .17, 0)):
            skin([(x * .9, y - .02, 1.06, .085, .150), (x, y, .86, .072, .092), (x, y + lean * .25, .62, .047, .056), (x, y + lean * .40, .52, .046, .050), (x, y + lean * .75, .30, .030, .036), (x, y + lean * .92, .165, .037, .042), (x, y + lean - .02, .105, .034, .038)], 12)
            hoof(x, y + lean - .035, f)
        for x, y, lean in ((.140, .62, .20), (-.140, .62, -.18)):
            skin([(x * .8, y - .02, 1.16, .110, .200), (x, y - .06, .92, .088, .150), (x, y + .02 + lean * .2, .70, .054, .074), (x, y + .09 + lean * .4, .55, .046, .060), (x, y + .07 + lean * .7, .33, .032, .040), (x, y + .05 + lean * .92, .170, .038, .043), (x, y + .03 + lean, .105, .035, .038)], 12)
            hoof(x, y + .012 + lean, f)


def hoof(x, y, z):
    lathe("oak_dark", [(0, z), (.066, z), (.052, z + .085), (.040, z + .100), (0, z + .100)], (x, y, 0), sides=14)
