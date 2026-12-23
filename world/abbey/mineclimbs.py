"""The mine's ways between levels: the ladder shaft (its head and its foot, DEEP apart) and the ramp, a slope of
RAMP metres with its winding drum. `ladder_head`, `ladder_foot` and `ramp` start at their upper or own floor and run
north; `cut_ladder` and `cut_ramp` show them from the side."""
import math
import random
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import stage  # noqa: E402,F401
from bigmap import DARK, PALE, design  # noqa: E402
from church import cog  # noqa: E402
from kit import beam, box, lathe, mark, pi, placed, turned  # noqa: E402
from mine import crag, crystals  # noqa: E402
from minegalleries import DEEP, RAMP  # noqa: E402
from shared import block, lantern  # noqa: E402
from village import barrel, spar  # noqa: E402


def post(x, y, z0, z1, thick=.24):
    spar(DARK, (x, y, z0), (x, y, z1), thick, thick, 0, .012, out=(0, 1, 0))


def ladder(y, z0, z1):
    """Two rails and a rung every 30 cm, leaning a little."""
    lean = .9
    for s in (-1, 1):
        spar(PALE, (s * .32, y - lean, z0), (s * .32, y, z1), .1, .08, 0, .008, out=(0, 1, 0))
    for k in range(1, int((z1 - z0) / .3)):
        t = k * .3 / (z1 - z0)
        beam(PALE, (-.32, y - lean * (1 - t), z0 + k * .3), (.32, y - lean * (1 - t), z0 + k * .3), .045, edge=0)


@design
def ladder_head(level):
    """A shaft 2 x 2 m in the floor, curbed and railed on three sides, open to the south; a windlass for the loads."""
    box("iron_cast", (2.0, 2.0, .02), (0, 0, .02), edge=0)
    for s in (-1, 1):
        block(DARK, (s * 1.0 - .14, -1.14, 0), (s * 1.0 + .14, 1.14, .22))
        for y in (-1.0, 1.0):
            post(s * 1.0, y, 0, 1.15, .14)
        beam(PALE, (s * 1.0, -1.0, 1.05), (s * 1.0, 1.0, 1.05), .09, edge=0)
    block(DARK, (-1.14, .86, 0), (1.14, 1.14, .22))
    beam(PALE, (-1.0, 1.0, 1.05), (1.0, 1.0, 1.05), .09, edge=0)
    ladder(.9, -.4, 1.1)
    for x in (-1.45, 1.45):
        post(x, .2, 0, 2.3, .2)
    spar(DARK, (-1.6, .2, 2.35), (1.6, .2, 2.35), .2, .22, 0, .012)
    cog(PALE, 18, .08, .1, (1.62, .2, 2.35), turned(0, pi / 2), spokes=6, fine=0)
    beam("iron_forged", (0, .2, 2.3), (0, .2, .5), .03, edge=0)
    barrel((0, .2, .2), 0, r=.2, high=.35, turn=1)
    lantern((-1.45, -.15, 1.9), 1, watts=80)


@design
def ladder_foot(level):
    """The same ladder seen from below: it climbs into its timbered shaft."""
    ladder(.9, 0, DEEP)
    for s in (-1, 1):
        for y in (-1.0, 1.0):
            post(s * 1.0, y, 3.2, DEEP)
    for z in range(4, DEEP + 1, 2):
        for y in (-1.0, 1.0):
            spar(DARK, (-1.0, y, z), (1.0, y, z), .14, .18, 0, .01)
        for s in (-1, 1):
            spar(DARK, (s * 1.0, -1.0, z), (s * 1.0, 1.0, z), .14, .18, 0, .01)
    lantern((.8, .6, 2.4), 1, watts=80)
    crystals((-1.3, .8, 0), 0, 4, 1.5)


def slope(walls_both=True):
    """The ramp from (0, 0, 0) north and down to (0, RAMP, -DEEP)."""
    fall = DEEP / RAMP
    d = random.Random(5)
    beam(DARK, (0, 0, -.12), (0, RAMP, -DEEP - .12), 3.6, .14, edge=0)
    for k in range(1, int(RAMP / .6)):                              # cleats to walk on
        y = k * .6
        box(PALE, (3.4, .12, .07), (0, y, -y * fall), turned(-math.atan(fall)), edge=0)
    for x in (-.45, .45):
        beam("iron_forged", (x, 0, .06), (x, RAMP, -DEEP + .06), .08, edge=0)
    for k in range(int(RAMP / 4) + 1):
        y = k * 4.0
        z = -y * fall
        for s in (-1, 1):
            post(s * 1.75, y, z, z + 3.0)
        spar(DARK, (-2.0, y, z + 3.1), (2.0, y, z + 3.1), .26, .3, 0, .02)
        if k % 2:
            lantern((-1.45, y, z + 2.3), 1, watts=90)
        for s in (-1, 1) if walls_both else (1,):
            crag("rock", (s * 2.45, y + 2, z - fall * 2 + 1.5), (1.1, 4.3, 3.9 + d.random() * .5), 0, d.randrange(999))
        crag("rock", (0, y + 2, z - fall * 2 + 4.0), (5.2 if walls_both else 2.0, 4.3, .9), 0, d.randrange(999)) if walls_both else None
    for x in (-1.3, 1.3):                                           # the winding drum over the head of the slope
        post(x, -1.2, 0, 1.5, .26)
    lathe(PALE, [(.45, 0), (.45, 2.2)], (-1.1, -1.2, 1.3), turned(0, pi / 2), sides=16)
    cog("iron_cast", 22, .09, .14, (1.55, -1.2, 1.3), turned(0, pi / 2), spokes=6, fine=1)
    beam("iron_forged", (0, -.8, 1.55), (0, 9.0, -9.0 * fall + .6), .04, edge=0)
    with placed((0, 9.6, -9.6 * fall), turned(-math.atan(fall))):
        stage.PIECES["ore_cart"](0)


@design
def ramp(level):
    slope()


@design
def cut_ladder(level):
    """Both levels in section: rock floors, the shaft between."""
    for z, piece_ in ((0, "ladder_head"), (-DEEP, "ladder_foot")):
        for x0, x1 in ((-6, -1.14), (1.14, 6)):
            block("rock", (x0, -.6, z - 1.4), (x1, 2.6, z), leave="")
        block("rock", (-1.14, 1.14, z - 1.4), (1.14, 2.6, z))
        with placed((0, 0, z)):
            stage.PIECES[piece_](0)
    block("rock", (-6, 2.6, -DEEP - 1.4), (6, 3.2, 3.4))


@design
def cut_ramp(level):
    """The ramp with its west wall taken away, between the two floors."""
    with placed((0, 0, 0), turned(0, 0, 0)):
        slope(walls_both=False)
    block("rock", (-2.2, -7, -1.4), (3.0, 0, -.12))
    block("rock", (-2.2, RAMP, -DEEP - 1.4), (3.0, RAMP + 7, -DEEP - .12))
    mark("light", (-6, RAMP / 2, 0), glow="amber", watts=2500)
