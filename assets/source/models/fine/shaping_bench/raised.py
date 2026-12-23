"""The taller bench's gear train: the crank stands higher, so two more wheels carry the force from each great wheel up to
the pinion on the crank. Three meshes turn the crank the same way round as one did, so its laws stay as they are.
"""
from shaping_bench import laws as l
from shaping_bench import train
from hearth.drive import YZ, box, hull, lathe, plate, rivet
from parts.shared import *

CRANK = 3.75                            # the crank's height before anything is raised (grow.py moves the laws)
IDLER = {.8: 32, 1.6: 48}               # teeth of the two wheels for each rise


def radius(teeth):
    return teeth * l.MODULE / 2


def places(up):
    """Middles (y, z) of the great wheel, the two new wheels and the raised pinion: a zigzag, as narrow as it can be."""
    t = IDLER[up]
    g, p = (l.WHEEL_Y, l.WHEEL_Z), (0.0, CRANK + up)
    one, two, three = radius(96) + radius(t), 2 * radius(t), radius(t) + radius(24)
    best = None
    for i in range(3600):
        a = 2 * pi * i / 3600
        u = (g[0] + one * math.cos(a), g[1] + one * math.sin(a))
        dy, dz = p[0] - u[0], p[1] - u[1]
        d = math.hypot(dy, dz)
        if not abs(two - three) < d < two + three:
            continue
        along = (two * two - three * three + d * d) / (2 * d)
        across = math.sqrt(two * two - along * along)
        for q in (-1, 1):
            v = (u[0] + (along * dy - q * across * dz) / d, u[1] + (along * dz + q * across * dy) / d)
            # wheels that don't mesh keep clear of each other and of the axles
            if math.dist(u, p) < radius(t) + .09 or math.dist(v, g) < radius(t) + radius(96) + .06 or v[1] < u[1]:
                continue
            wide = max(abs(u[0]) + radius(t), abs(v[0]) + radius(t))
            if best is None or wide < best[0]:
                best = wide, u, v
    return g, best[1], best[2], p


def phases(spots, teeth):
    """How the teeth stand, so that a tooth of one wheel meets a gap of the next."""
    def seen(a, b):
        return math.atan2(b[0] - a[0], -(b[1] - a[1]))
    phase = train.angles()[1]
    out = [phase]
    for i in range(1, len(spots)):
        d = seen(spots[i - 1], spots[i])
        off = ((d - out[-1]) / (2 * pi / teeth[i - 1])) % 1
        out.append(d + pi + (off + .5) * 2 * pi / teeth[i])
    return out


def make(up, metal):
    t = IDLER[up]
    spots = places(up)
    turned_to = phases(spots, (96, t, t, 24))
    for s, side in ((-1, "west"), (1, "east")):
        for n, sign in ((1, -1), (2, 1)):
            y, z = spots[n]
            with moving(f"idler_{n}_{side}", (0, y, z), spin="x", ratio=sign * l.TEETH[0] / t):
                with placed((s * train.WHEELS, 0, 0), Y90):
                    train.wheel(t, .046, .034, 6 if t == 32 else 8, .034, .070, turned_to[n], .45, .080)
                lathe("steel", [(0, s * 1.5 - .205), (.030, s * 1.5 - .205), (.034, s * 1.5 - .201), (.034, s * 1.5 + .201),
                                (.030, s * 1.5 + .205), (0, s * 1.5 + .205)], turn=Y90, sides=28)
        # a forged strap on each side of the wheels holds the four axles at their distances
        for x in (1.318, 1.682):
            for a, b in zip(spots, spots[1:]):
                plate(metal, hull([(a[0], a[1], .075), (b[0], b[1], .075)], 10), .022, (s * x, 0, 0), YZ, edge=.004)
            for y, z in spots[1:3]:
                lathe("iron_forged", [(.034, -.030), (.066, -.030), (.066, .030), (.034, .030), (.034, -.030)], (s * x, y, z), Y90, 24)
                for q in range(4):
                    a = pi / 4 + q * pi / 2
                    rivet((s * (x + .016), y + .052 * math.cos(a), z + .052 * math.sin(a)), towards((1, 0, 0)), .009)
