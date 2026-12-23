"""Concept pieces of the King's Road (docs/plan/world-art/expeditions): the guarded wagons, the toll bridge where they
stop, and the inn. Each wagon wears the king's sign, a crown over a clock ring."""
import math

from clutter import crate
from kit import box, beam, lathe, pi, placed, turned
from shared import block, face, lantern
from stage import piece
from village import LEAN, barrel, blob, door_bay, gable_wall, ground_bay, round_, spar, thatch_bay, upper_bay, window_bay

DARK, PALE = "oak_dark", "oak"


def wheel(x, y, r, level):
    n = (20, 12, 8)[min(level, 2)]
    for k in range(n):
        a, b = 2 * pi * k / n, 2 * pi * (k + 1) / n
        for q, surface, w in ((r, DARK, .12), (r + .045, "iron_forged", .03)):
            spar(surface, (x + q * math.cos(a), y, r + q * math.sin(a)), (x + q * math.cos(b), y, r + q * math.sin(b)), .14, w, max(level, 1), 0, out=(0, 1, 0))
    if level < 2:
        for k in range(10):
            a = 2 * pi * k / 10
            beam(PALE, (x, y, r), (x + r * math.cos(a), y, r + r * math.sin(a)), .07, edge=0)
        round_("iron_forged", (x, y - .12, r), (x, y + .12, r), .1, 8)


@piece(tris=(14000, 4000, 500, 60))
def guard_wagon(level):
    """A guarded wagon, 4.6 x 2.2 x 3 m: an iron-bound strongroom on wheels with a driver's bench and a slit on each side."""
    for y in (-1.02, 1.02):
        wheel(-1.45, y, .66, level), wheel(1.35, y, .56, level)
    box(DARK, (4.5, 1.7, .22), (0, 0, .9), edge=.02 if level == 0 else 0)
    box(PALE, (3.3, 2.0, 1.45), (-.55, 0, 1.73), edge=.02 if level == 0 else 0)
    # A barrelled roof of dark leather.
    n = (10, 6, 3)[min(level, 2)]
    ring = [(1.12 * math.cos(pi * k / n), 2.44 + .55 * math.sin(pi * k / n)) for k in range(n + 1)]
    for (ya, za), (yb, zb) in zip(ring, ring[1:]):
        face("leather", (-2.3, ya, za), (-2.3, yb, zb), (1.2, yb, zb), (1.2, ya, za))
        face("leather", (-2.3, ya, za - .03), (1.2, ya, za - .03), (1.2, yb, zb - .03), (-2.3, yb, zb - .03))
    face(DARK, *[(1.1, y, z) for y, z in ring])
    face(DARK, *[(-2.2, y, z) for y, z in ring[::-1]])
    if level < 3:
        for x in (-2.18, -1.36, -.55, .26, 1.08):               # iron bands
            for y in (-1.02, 1.02):
                box("iron_forged", (.09, .04, 1.5), (x, y, 1.73), edge=0)
        for z in (1.08, 2.38):
            for y in (-1.02, 1.02):
                box("iron_forged", (3.36, .045, .1), (-.55, y, z), edge=0)
        for y in (-1.035, 1.035):
            box("iron_cast", (.55, .03, .12), (-.95, y, 1.95), edge=0)        # arrow slit
            s = 1 if y > 0 else -1
            lathe("bronze", [(.27, 0), (.27, .02), (.21, .02), (.21, 0)], (.0, y, 1.6), turned(-s * pi / 2), sides=20)
            for k, h in ((-1, .14), (0, .2), (1, .14)):
                box("bronze", (.06, .02, h), (.13 * k, y + s * .01, 1.92 + h / 2), edge=0)
        box("iron_forged", (.06, .5, .6), (-2.22, 0, 1.6), edge=0)
        box("bronze", (.05, .14, .18), (-2.26, 0, 1.55), edge=0)
    box(PALE, (.6, 1.7, .08), (1.55, 0, 1.5), edge=0), box(DARK, (.08, 1.7, .5), (1.88, 0, 1.3), turned(0, .25), edge=0)
    for y in (-.38, .38):
        spar(DARK, (2.2, y, .75), (4.2, y, .62), .1, .1, level, .01)
    lantern((1.35, -1.25, 2.3), min(level, 1) if level < 2 else 2)


@piece(tris=(30000, 8000, 900, 80))
def inn(level):
    """The road's inn, 11 x 6 m, two floors under thatch: windows to climb through on every side, two doors."""
    front = (("ground", 2.0), ("window", 2.2), ("door", 2.6), ("window", 2.2), ("ground", 2.0))
    for turn, y in ((0, -3.0), (pi, 3.0)):
        with placed((0, y, 0), turned(0, 0, turn)):
            x = -5.5
            for what, long in front:
                with placed((x + long / 2, 0, 0)):
                    if what == "door":
                        door_bay(level)
                    elif what == "window":
                        window_bay(level)
                    else:
                        ground_bay(level, "cross")
                x += long
            x = -5.5
            for k, (what, long) in enumerate(front):
                with placed((x + long / 2, 0, 3.2)):
                    if k % 2:
                        window_bay(level, upper=True)
                    else:
                        upper_bay(level, ("point", "arch", "cross")[k % 3])
                x += long
    for turn, x in ((pi / 2, 5.5), (-pi / 2, -5.5)):
        with placed((x, 0, 0), turned(0, 0, turn)):
            for k in range(3):
                with placed((-2 + 2 * k, 0, 0)):
                    ground_bay(level, "brace" if k != 1 else "arch")
                with placed((-2 + 2 * k, 0, 3.2)):
                    upper_bay(level, "arch")
    span = 6 + 2 * LEAN
    for k in range(4):
        with placed((-5.5 + 2.75 * (k + .5), 0, 5.9)):
            thatch_bay(level, span=span, long=2.75)
    with placed((0, 0, 5.9)):
        gable_wall(5.5 + LEAN, span, 1.2, level, "arch")
        with placed(turn=turned(0, 0, pi)):
            gable_wall(5.5 + LEAN, span, 1.2, level, "studs")
    if level < 2:                                               # the sign on its arm
        beam("iron_forged", (3.9, -3.2, 3.05), (3.9, -4.3, 3.05), .06, edge=0)
        box(DARK, (.09, .8, .62), (3.9, -3.9, 2.6), edge=.015)
        lathe("bronze", [(.2, 0), (.2, .03), (.14, .03), (.14, 0)], (3.95, -3.9, 2.6), turned(0, pi / 2), sides=18)


@piece(tris=(12000, 4000, 500, 60))
def toll_bridge(level):
    """The toll bridge, 14 x 5 m over two arches, its barrier and the toll keeper's hut at its eastern end."""
    with placed((0, 0, 2.2)):                                   # over the river; z 0 is the water
        steps = (12, 7, 4, 2)[level]
        for x in (-7.0, -.5, 6.0):
            block("rubble", (x, -2.5, -2.2), (x + 1.0, 2.5, 0), leave="d")
        for x0 in (-6.0, .5):
            line = [(x0 + 5.5 * (1 - math.cos(pi * k / steps)) / 2, -1.9 + 1.5 * math.sin(pi * k / steps)) for k in range(steps + 1)]
            for (xa, za), (xb, zb) in zip(line, line[1:]):
                face("stone_cut", (xa, -2.5, za), (xa, 2.5, za), (xb, 2.5, zb), (xb, -2.5, zb))
                for y, s in ((-2.5, 1), (2.5, -1)):
                    face("ashlar", *[(xa, y, za), (xb, y, zb), (xb, y, 0), (xa, y, 0)][::s])
        block("paving", (-7, -2.5, -.02), (7, 2.5, .12))
        for y in (-2.5, 2.2):
            block("ashlar", (-7, y, .12), (7, y + .3, 1.1))
            for x in (-6.9, -3.5, 0, 3.5, 6.9):
                box("stone_cut", (.46, .46, 1.45), (x, y + .15, .84), edge=.03 if level == 0 else 0)
        spar(PALE, (3.4, -2.3, 1.15), (3.4, 1.0, 1.5), .16, .16, level, .02)
        spar(DARK, (3.4, -2.3, 0), (3.4, -2.3, 1.35), .26, .26, level, .02)
        box("iron_cast", (.34, .3, .34), (3.4, -2.55, 1.1), edge=0)
        block("rubble", (4.4, 2.5, -2.2), (7.0, 5.0, 2.7), leave="d")
        for s in (-1, 1):
            face("shingle_old", *[(4.1, 3.75 + s * 1.6, 2.6), (7.3, 3.75 + s * 1.6, 2.6), (7.3, 3.75, 4.2), (4.1, 3.75, 4.2)][::-s])
        for x, s in ((4.4, -1), (7.0, 1)):
            face(DARK, *[(x, 2.5, 2.7), (x, 5.0, 2.7), (x, 3.75, 4.15)][::s])
        face("iron_cast", (5.3, 2.49, .12), (6.1, 2.49, .12), (6.1, 2.49, 2.1), (5.3, 2.49, 2.1))
        lantern((4.7, 2.2, 2.2), min(level, 1) if level < 2 else 2)
        crate((-5.9, 1.6, .12), (.9, .9, .8), .2, level)
