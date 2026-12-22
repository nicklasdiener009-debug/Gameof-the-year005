"""Designed buildings and landmarks of the big extraction map. A building's walls are exactly the walls of its shell
(shells.walls), so what stops a body and what is seen can't drift apart; roofs and ornament are above heads. A landmark
brings its own solid boxes (LANDMARKS). Every place has its own `scene_...` piece for pictures."""
import json
import math
import random
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import stage  # noqa: E402,F401
import shells  # noqa: E402
from clutter import crate  # noqa: E402
from church import cog  # noqa: E402
from kit import beam, box, lathe, mark, pi, placed, turned  # noqa: E402
from loot import beast_cage, camp_tent, trade_stall, gallows_post  # noqa: E402
from mine import crag  # noqa: E402
from shared import block, face, lantern  # noqa: E402
from stage import piece  # noqa: E402
from village import barrel, blob, round_, sack, spar  # noqa: E402

DARK, PALE = "oak_dark", "oak"
ANY = (10 ** 7,) * 4                            # concept pieces: limits come when they are cut into game pieces


def design(make):
    return piece(tris=ANY)(make)


# Parts every building is made of. --------------------------------------------------------------------------------------

def walls(w, d, high, surface, plinth="stone_cut"):
    """The shell's walls with a timber frame and lintel at each door, a lamp over it."""
    doors = ["S", "N"] if w >= d else ["W", "E"]
    solid, _ = shells.walls({"x": 0, "y": 0, "w": w, "d": d, "doors": doors})
    for x0, y0, x1, y1 in solid:
        block(surface, (x0, y0, 0), (x1, y1, high))
        block(plinth, (x0 - .06, y0 - .06, 0), (x1 + .06, y1 + .06, .35), leave="d")
    for side in doors:
        turn = {"S": 0, "N": 180, "W": -90, "E": 90}[side]
        with placed(turn=turned(0, 0, math.radians(turn))):
            y = -(d if side in "SN" else w) / 2
            for s in (-1, 1):
                spar(DARK, (s * 1.05, y - .36, 0), (s * 1.05, y - .36, 2.5), .22, .16, 0, .012, out=(0, 1, 0))
            spar(DARK, (-1.3, y - .36, 2.55), (1.3, y - .36, 2.55), .18, .3, 0, .012)
            block(surface, (-1.0, y - .3, 2.6), (1.0, y + .3, high))
            lantern((1.45, y - .5, 2.25), 1, watts=40)


def windows(w, d, z, every=3.0):
    """Lit slits high in the walls."""
    for s, long, at in ((-1, w, d / 2), (1, w, d / 2), (-1, d, w / 2), (1, d, w / 2)):
        turn = 0 if long == w else pi / 2
        for k in range(max(1, int(long / every))):
            u = -long / 2 + long * (k + .5) / max(1, int(long / every))
            if abs(u) < 1.6 and z < 3.2:
                continue
            with placed(turn=turned(0, 0, turn)):
                y = s * (at + .31)
                box("stone_cut", (.75, .06, 1.15), (u, y, z), edge=0)
                box("amber" if (k + int(s)) % 3 == 0 else "iron_cast", (.5, .02, .9), (u, y + s * .035, z), edge=0)


def gable(w, d, eave, rise, roof, wall, over=.5):
    """A roof with its ridge along the longer side."""
    along = w >= d
    with placed(turn=turned(0, 0, 0 if along else pi / 2)):
        a, b = (w / 2, d / 2) if along else (d / 2, w / 2)
        for s in (-1, 1):
            face(roof, *[(-a - over, s * (b + over), eave - .25), (a + over, s * (b + over), eave - .25), (a + over, 0, eave + rise), (-a - over, 0, eave + rise)][::-s])
            face(DARK, *[(-a - over, s * (b + over), eave - .33), (a + over, s * (b + over), eave - .33), (a + over, 0, eave + rise - .08), (-a - over, 0, eave + rise - .08)][::s])
            for x in (-a - over, a + over):
                spar(DARK, (x, s * (b + over), eave - .29), (x, 0, eave + rise), .14, .22, 0, .01)
        for x in (-a, a):
            face(wall, *[(x, -b, eave), (x, b, eave), (x, 0, eave + rise - .15)][::(1 if x > 0 else -1)])
        spar(DARK, (-a - over, 0, eave + rise + .05), (a + over, 0, eave + rise + .05), .24, .2, 0, .02)


def dial(x, y, z, r, face_="lime"):
    """A clock face on a wall looking to -y, stopped at seven minutes to twelve."""
    lathe(face_, [(r * .9, 0), (0, .02)], (x, y, z), turned(pi / 2), sides=36)
    lathe("bronze", [(r, 0), (r, .12), (r * .88, .12), (r * .88, 0)], (x, y, z), turned(pi / 2), sides=36)
    for k in range(12):
        a = k * pi / 6
        box("iron_forged", (r * .07, .04, r * .16), (x + r * .72 * math.sin(a), y - .08, z + r * .72 * math.cos(a)), turned(0, a), edge=0)
    for long, a, t in ((r * .75, -.73, .06), (r * .5, -.06, .09)):
        beam("iron_forged", (x, y - .12, z), (x + long * math.sin(a), y - .12, z + long * math.cos(a)), r * t, .02, edge=0)


def chimney(x, y, z, high, r=.55):
    block("brick_fire", (x - r, y - r, z), (x + r, y + r, z + high))
    block("stone_cut", (x - r - .15, y - r - .15, z + high), (x + r + .15, y + r + .15, z + high + .25))
    mark("smoke", (x, y, z + high + .4))


# The buildings, one per kind of shell. ---------------------------------------------------------------------------------

def house(w, d):
    walls(w, d, 3.4, "lime", "rubble")
    for x in (-w / 2, -w / 6, w / 6, w / 2):
        for y in (-d / 2 - .31, d / 2 + .31):
            if abs(x) > 1.2:
                spar(DARK, (x, y, 0), (x, y, 3.4), .2, .08, 0, .008, out=(0, 1, 0))
    for y in (-d / 2 - .31, d / 2 + .31):
        spar(DARK, (-w / 2, y, 3.35), (w / 2, y, 3.35), .1, .24, 0, .008)
    windows(w, d, 1.9)
    gable(w, d, 3.4, min(w, d) * .5, "thatch", "lime")
    chimney(w / 2 - 1.2, 0, 3.4, min(w, d) * .5 + .9, .4)


def inn(w, d):
    walls(w, d, 5.4, "lime", "rubble")
    block(DARK, (-w / 2 - .34, -d / 2 - .34, 2.85), (w / 2 + .34, d / 2 + .34, 3.1))
    windows(w, d, 1.9), windows(w, d, 4.2)
    gable(w, d, 5.4, min(w, d) * .55, "thatch", "lime")
    chimney(-w / 2 + 1.3, 0, 5.4, min(w, d) * .55 + 1.0)
    beam("iron_forged", (w / 2 - 1.2, -d / 2 - .3, 3.5), (w / 2 - 1.2, -d / 2 - 1.4, 3.5), .08, edge=0)
    box(DARK, (.1, .9, .8), (w / 2 - 1.2, -d / 2 - 1.0, 2.95), edge=.02)
    lathe("bronze", [(.26, 0), (.26, .03), (.18, .03), (.18, 0)], (w / 2 - 1.14, -d / 2 - 1.0, 2.95), turned(0, pi / 2), sides=20)


def stable(w, d):
    walls(w, d, 3.0, "rubble")
    for k in range(int(w / 2.4)):
        x = -w / 2 + 1.2 + 2.4 * k
        box(PALE, (1.4, .08, .9), (x, -d / 2 - .34, 2.3), edge=.01) if abs(x) > 1.6 else None
    gable(w, d, 3.0, min(w, d) * .4, "shingle_old", PALE, .8)


def shed(w, d):
    walls(w, d, 2.8, PALE)
    gable(w, d, 2.8, min(w, d) * .32, "shingle_old", PALE, .7)


def hut(w, d):
    walls(w, d, 3.0, "rubble")
    windows(w, d, 1.9, 2.6)
    gable(w, d, 3.0, min(w, d) * .55, "slate_laid", "rubble")
    chimney(w / 2 - 1.0, 0, 3.0, min(w, d) * .55 + .7, .35)


def lodge(w, d):
    walls(w, d, 4.0, "ashlar")
    windows(w, d, 2.4)
    gable(w, d, 4.0, min(w, d) * .6, "slate_laid", "ashlar")
    dial(0, -d / 2 - .34, 3.4, .65)
    chimney(-w / 2 + 1.0, 0, 4.0, min(w, d) * .6 + .8, .4)


def hall(w, d):
    """A foundry hall: high brick walls, a raised roof lantern that glows, two chimneys."""
    walls(w, d, 6.0, "brick_fire", "stone_cut")
    for k in range(int(w / 4) + 1):
        x = -w / 2 + k * w / int(w / 4)
        for y in (-d / 2 - .45, d / 2 + .45):
            if abs(x) > 2:
                block("stone_cut", (x - .3, y - .2, 0), (x + .3, y + .2, 5.4))
    windows(w, d, 4.0, 4.0)
    gable(w, d, 6.0, d * .3, "slate_laid", "brick_fire")
    top = 6.0 + d * .3
    block(DARK, (-w / 4, -1.2, top - .9), (w / 4, 1.2, top + .7), leave="d")
    for k in range(int(w / 4)):
        for y in (-1.22, 1.22):
            box("amber", (.9, .04, .7), (-w / 4 + 1.0 + 2 * k, y, top + .15), edge=0)
    with placed((0, 0, top + .7)):
        gable(w / 2, 2.4, 0, .8, "slate_laid", DARK, .3)
    mark("light", (0, 0, 4.0), glow="amber", watts=500)
    for x in (-w / 2 + 2, w / 2 - 2):
        chimney(x, d / 2 - 1.5, 6.0, d * .3 + 4.0, .7)
    cog("iron_cast", 24, .25, .25, (0, -d / 2 - .45, 5.0), turned(pi / 2), spokes=6, fine=1)


def depot(w, d):
    walls(w, d, 4.2, "rubble")
    windows(w, d, 2.8)
    gable(w, d, 4.2, d * .35, "shingle_old", PALE, 1.4)
    for x in (-w / 2 + 1, -w / 6, w / 6, w / 2 - 1):
        for s in (-1, 1):
            beam(DARK, (x, s * (d / 2 + .3), 3.0), (x, s * (d / 2 + 1.35), 3.95), .14, edge=0)
    beam(DARK, (w / 2, 0, 5.0), (w / 2 + 2.6, 0, 5.6), .25, edge=0)          # the loading crane
    beam("iron_forged", (w / 2 + 2.5, 0, 5.55), (w / 2 + 2.5, 0, 3.6), .04, edge=0)
    crate((w / 2 + 2.5, 0, 3.0), (.8, .8, .6), .4, 0)


def vault(w, d):
    """Squat and heavy: two great wheels at its front that two players turn at once."""
    walls(w, d, 4.0, "ashlar")
    block("stone_cut", (-w / 2 - .5, -d / 2 - .5, 4.0), (w / 2 + .5, d / 2 + .5, 4.5))
    lathe("bronze", [(min(w, d) * .36, 0), (min(w, d) * .3, 1.2), (min(w, d) * .18, 2.0), (0, 2.3)], (0, 0, 4.5), sides=24)
    for x in (-4.4, 4.4):
        cog("bronze", 30, .11, .22, (x, -d / 2 - .45, 1.75), turned(pi / 2), spokes=8, fine=1)
        round_("iron_forged", (x, -d / 2 - .75, 1.75), (x, -d / 2 - .3, 1.75), .14, 10)


def mill(w, d):
    walls(w, d, 5.0, "rubble")
    windows(w, d, 3.4)
    gable(w, d, 5.0, min(w, d) * .5, "shingle_old", PALE)
    hub = (-w / 2 - .8, 0, 2.6)
    for y in (-.35, .35):
        with placed((hub[0], y * 0, 0)):
            cog(PALE, 28, .2, .14, (y, 0, 2.6), turned(0, pi / 2), spokes=8, fine=0)
    round_("iron_forged", (-w / 2 - 1.4, 0, 2.6), (-w / 2, 0, 2.6), .18, 10)


def chapel(w, d):
    walls(w, d, 5.0, "ashlar")
    windows(w, d, 2.8, 2.8)
    gable(w, d, 5.0, min(w, d) * .75, "slate_laid", "ashlar", .35)
    y = -d / 2 - .34
    dial(0, y, 5.4, 1.1)
    top = 5.0 + min(w, d) * .75
    block("ashlar", (-1.1, -d / 2 + .2, top - 1.6), (1.1, -d / 2 + 2.4, top + 1.6))
    lathe("slate_laid", [(1.75, 0), (0, 3.6)], (0, -d / 2 + 1.3, top + 1.6), turned(0, 0, pi / 4), sides=4)
    lathe("bronze", [(.45, 0), (.3, .5), (0, .65)], (0, -d / 2 + 1.3, top + .4), sides=14)


def ruin(w, d):
    walls(w, d, 3.2, "rubble")
    d_ = random.Random(3)
    solid, _ = shells.walls({"x": 0, "y": 0, "w": w, "d": d, "doors": ["S", "N"]})
    for x0, y0, x1, y1 in solid:                                    # broken tops of what stood higher
        u = x0
        while u < x1 - .3 and x1 - x0 > y1 - y0:
            block("rubble", (u, y0, 3.2), (min(u + .8, x1), y1, 3.2 + d_.random() * 2.2), leave="d")
            u += .8
        u = y0
        while u < y1 - .3 and y1 - y0 >= x1 - x0:
            block("rubble", (x0, u, 3.2), (x1, min(u + .8, y1), 3.2 + d_.random() * 2.2), leave="d")
            u += .8


def tower(w, d):
    """The tolling tower: 30 m, a dial on each side, the bell behind open arches."""
    walls(w, d, 12.0, "ashlar")
    windows(w, d, 4.5), windows(w, d, 8.5)
    for z in (6.0, 12.0, 19.0):
        block("stone_cut", (-w / 2 - .6, -d / 2 - .6, z), (w / 2 + .6, d / 2 + .6, z + .45))
    block("ashlar", (-w / 2 + .5, -d / 2 + .5, 12.4), (w / 2 - .5, d / 2 - .5, 19.0))
    for k in range(4):
        with placed(turn=turned(0, 0, k * pi / 2)):
            dial(0, -d / 2 + .46, 15.7, 2.4)
    for x in (-w / 2 + 1, 0, w / 2 - 1):
        for y in (-d / 2 + 1, 0, d / 2 - 1):
            if x or y:
                block("ashlar", (x - .45, y - .45, 19.4), (x + .45, y + .45, 23.4))
    block("stone_cut", (-w / 2 + .3, -d / 2 + .3, 23.4), (w / 2 - .3, d / 2 - .3, 24.0))
    lathe("bronze", [(1.9, 0), (1.55, .3), (1.2, 2.2), (.5, 2.8), (0, 2.9)], (0, 0, 19.9), sides=24)
    mark("light", (0, -3, 21), glow="amber", watts=900)
    lathe("slate_laid", [(w * .66, 0), (w * .3, 3.6), (0, 8.5)], (0, 0, 24.0), turned(0, 0, pi / 4), sides=4)
    lathe("bronze", [(.3, 0), (.12, .8), (0, 2.2)], (0, 0, 32.3), sides=8)


def barn(w, d):
    walls(w, d, 4.0, PALE, "rubble")
    gable(w, d, 4.0, min(w, d) * .45, "thatch", PALE, .8)
    box(DARK, (2.0, .1, 1.4), (0, -d / 2 - .36, 3.5), edge=.02)
    beam(DARK, (0, -d / 2 - .3, 4.9), (0, -d / 2 - 1.3, 4.9), .18, edge=0)


def gatehouse(w, d):
    walls(w, d, 5.5, "ashlar")
    windows(w, d, 2.2)
    block("stone_cut", (-w / 2 - .5, -d / 2 - .5, 5.5), (w / 2 + .5, d / 2 + .5, 5.9))
    for x in range(int(w)):
        if x % 2 == 0:
            for y in (-d / 2 - .45, d / 2 + .05):
                block("ashlar", (-w / 2 + x, y, 5.9), (-w / 2 + x + 1.0, y + .4, 6.8))
    for y in range(int(d)):
        if y % 2 == 0:
            for x in (-w / 2 - .45, w / 2 + .05):
                block("ashlar", (x, -d / 2 + y, 5.9), (x + .4, -d / 2 + y + 1.0, 6.8))
    dial(0, -d / 2 - .34, 4.4, .9)


def watchtower(w, d):
    walls(w, d, 9.0, "rubble", "stone_cut")
    windows(w, d, 4.5), windows(w, d, 7.2)
    block(DARK, (-w / 2 - 1, -d / 2 - 1, 9.0), (w / 2 + 1, d / 2 + 1, 9.3))
    for x in (-w / 2 - .85, 0, w / 2 + .85):
        for y in (-d / 2 - .85, 0, d / 2 + .85):
            if x or y:
                spar(DARK, (x, y, 9.3), (x, y, 11.8), .3, .3, 0, .012, out=(0, 1, 0))
    for y in (-d / 2 - .9, d / 2 + .9):
        spar(PALE, (-w / 2 - .9, y, 10.3), (w / 2 + .9, y, 10.3), .1, .18, 0, .01)
    lathe("shingle_old", [(w * .85, 0), (0, 3.2)], (0, 0, 11.7), turned(0, 0, pi / 4), sides=4)
    lantern((0, -d / 2 - 1.1, 10.8), 1, watts=200)


KINDS = {"barn": barn, "gatehouse": gatehouse, "watchtower": watchtower, "house": house, "inn": inn, "stable": stable, "shed": shed, "hut": hut, "lodge": lodge, "hall": hall, "depot": depot,
         "vault": vault, "mill": mill, "chapel": chapel, "ruin": ruin, "tower": tower}


# Landmarks: what a place is known by from far off. Metres from the place's point; (solid boxes are x0, y0, x1, y1).

@design
def fallen_hand(level):
    """The great clock's minute hand, 260 m, across the gorge: a bronze deck to walk over, its ring and its counterweight."""
    n = 40
    for k in range(n):
        a, b = -110 + 220 * k / n, -110 + 220 * (k + 1) / n
        wa, wb = 5.0 - 3.4 * k / n, 5.0 - 3.4 * (k + 1) / n
        face("bronze", (a, -wa, 1.2), (b, -wb, 1.2), (b, wb, 1.2), (a, wa, 1.2))
        for s in (-1, 1):
            face("bronze", *[(a, s * wa, -.2), (b, s * wb, -.2), (b, s * wb, 1.2), (a, s * wa, 1.2)][::-s])
            if k % 2 == 0:
                beam("iron_forged", (a, s * (wa - .15), 1.2), (a, s * (wa - .15), 2.1), .16, edge=0)
        box("stone_cut", (.25, 2 * wa - .6, .06), (a, 0, 1.22), edge=0)
    for x, r, t in ((-126, 16, 56), (123, 13, 44)):
        cog("bronze", t, r * 2 / t, 1.4, (x, 0, .9), spokes=8, fine=1)
    for s in (-1, 1):
        face("bronze", *[(110, s * 1.6, 1.2), (130, 0, 1.2), (110, 0, 1.2)][::s])


@design
def sleeping_giant(level):
    """A clockwork giant half buried in its hill: head and raised hand out of the earth, the chest hatch its treasure."""
    blob("rock", (44, 30, 8), (0, 6, -1.6), None, 0, square=1, rough=.045, sides=(48, 28))
    blob("bronze", (15, 11, 9), (0, 2, 5.5), None, 0, square=.45, sides=(28, 16))          # chest
    blob("bronze", (7, 7, 7.5), (0, -6.5, 8.0), turned(.45), 0, square=.55, sides=(22, 14))  # head, fallen forward
    for x in (-1.6, 1.6):
        cog("iron_forged", 20, .09, .5, (x, -10.0, 8.3), turned(pi / 2 + .45), spokes=6, fine=1)
        box("amber", (.5, .1, .5), (x, -10.25, 8.3), turned(.45), edge=0)
    mark("light", (0, -12, 8), glow="amber", watts=900)
    for k in range(5):
        box("iron_cast", (4.2 - .3 * k, .5, .5), (0, -9.3 + .2 * k, 5.6 - .65 * k), turned(.45), edge=.05)
    cog("bronze", 44, .14, .5, (0, -3.8, 6.4), turned(pi / 2 - .15), spokes=10, fine=1)     # the hatch
    for s in (-1, 1):
        lathe("iron_forged", [(2.6, 0), (2.6, 2), (1.6, 2.6)], (s * 8.6, 2, 6.0), turned(0, s * pi / 2), sides=20)
        blob("bronze", (6, 6, 5), (s * 9.5, 2, 6.5), None, 0, square=.5, sides=(20, 12))
    beam("bronze", (10.5, 1, 6.5), (16, -6, 3.0), 2.6, edge=.2)
    beam("bronze", (16, -6, 3.0), (17, -8, 13.0), 2.2, edge=.2)
    blob("bronze", (3.6, 2.0, 3.0), (17.2, -8.2, 14.0), None, 0, square=.45, sides=(18, 10))
    for k in range(4):
        beam("bronze", (15.9 + .85 * k, -8.2, 15.0), (15.6 + 1.05 * k, -8.8, 18.6 - abs(k - 1.5)), .62, edge=.1)
    for x, y in ((-14, -6), (-18, 8), (12, 12), (-8, 14)):
        cog("iron_forged", 26, .2, .5, (x, y, 1.2), turned(1.1, .2, x), spokes=6, fine=1)


@design
def hanging_market(level):
    """Stalls on chains over the river between two gantry towers; a cut chain drops a stall."""
    for x in (-32, 32):
        for y in (-3.5, 3.5):
            block("rubble", (x - 1.2, y - 1.2, -3), (x + 1.2, y + 1.2, 4))
            spar(DARK, (x, y, 4), (x, y * .4, 16), .8, .8, 0, .05)
        spar(DARK, (x, -3.0, 16), (x, 3.0, 16), .7, .8, 0, .05)
        cog("iron_forged", 30, .13, .5, (x, 0, 16.9), turned(pi / 2), spokes=8, fine=1)
    for y in (-1.6, 1.6):
        pts = [(-32 + 64 * k / 24, y, 16.4 - 4.5 * math.sin(pi * k / 24)) for k in range(25)]
        for a, b in zip(pts, pts[1:]):
            beam("iron_forged", a, b, .22, edge=0)
        for k in range(1, 24, 1):
            x, _, z = pts[k]
            if abs(x) < 29:
                beam("iron_forged", (x, y, z), (x, y * 1.3, 3.2), .07, edge=0)
    for k in range(20):
        a = -30 + 3 * k
        block(PALE, (a, -2.6, 2.9), (a + 2.9, 2.6, 3.1))
    for k, x in enumerate((-22, -12, -1, 10, 21)):
        with placed((x, .8 if k % 2 else -.8, 3.1), turned(0, 0, 0 if k % 2 == 0 else pi)):
            trade_stall(0)


@design
def aqueduct(level):
    """A high walk on arches, broken in the middle: long views, no cover."""
    for k in range(10):
        x = -45 + 10 * k
        if k == 5:
            blob("rubble", (7, 6, 2.6), (x + 1, -1, .4), None, 0, square=.6, rough=.25, sides=(18, 10))
            continue
        block("ashlar", (x - 1, -1.6, 0), (x + 1, 1.6, 9))
    for k in range(9):
        if k in (4, 5):
            continue
        x0, x1 = -44 + 10 * k, -36 + 10 * k
        line = [(x0 + (x1 - x0) * (1 - math.cos(pi * i / 8)) / 2, 6 + 2.6 * math.sin(pi * i / 8)) for i in range(9)]
        for (xa, za), (xb, zb) in zip(line, line[1:]):
            face("stone_cut", (xa, -1.6, za), (xa, 1.6, za), (xb, 1.6, zb), (xb, -1.6, zb))
            for y, s in ((-1.6, 1), (1.6, -1)):
                face("ashlar", *[(xa, y, za), (xb, y, zb), (xb, y, 9.4), (xa, y, 9.4)][::s])
        block("paving", (x0 - 1, -1.6, 9.4), (x1 + 1, 1.6, 9.7))
        for y in (-1.6, 1.2):
            block("ashlar", (x0 - 1, y, 9.7), (x1 + 1, y + .4, 10.4))


@design
def pendulum_cut(level):
    """A rock passage with a swinging weight: cross on the beat."""
    for s in (-1, 1):
        for k in range(5):
            crag("rock", (-14 + 7 * k, s * 6.5, 3.5 + (k % 2)), (7.4, 5.5, 8 + 2 * (k % 2)), 0, 11 * k + s + 5)
    spar(DARK, (0, -6.5, 10.5), (0, 6.5, 10.5), 1.0, 1.1, 0, .08)
    cog("bronze", 30, .14, .6, (0, 0, 10.5), turned(0, pi / 2), spokes=8, fine=1)
    beam("iron_forged", (0, 0, 10.5), (0, 2.2, 2.9), .3, edge=0)
    lathe("iron_cast", [(0, 0), (1.9, .15), (1.9, .55), (0, .7)], (-.35, 2.2, 2.2), turned(0, pi / 2), sides=28)
    lathe("bronze", [(1.2, 0), (1.2, .8), (.9, .8), (.9, 0)], (-.4, 2.2, 2.2), turned(0, pi / 2), sides=28)


@design
def dial_mere(level):
    """A clock face on the bed of a shallow lake; its hand sweeps and uncovers hatches."""
    lathe("iron_cast", [(34, .01), (0, .02)], sides=72)
    lathe("stone_cut", [(24, 0), (24, .35), (21.5, .35), (21.5, 0)], sides=72)
    lathe("paving", [(21.5, .12), (0, .13)], sides=72)
    for k in range(12):
        a = k * pi / 6
        with placed((0, 0, 0), turned(0, 0, -a)):
            box("stone_cut", (1.1, 3.6, .5), (0, 18.5, .3), edge=.08)
            if k % 3 == 1:
                box("bronze", (2.2, 2.2, .25), (0, 12.0, .25), edge=.06)
                box("pale_glow", (1.5, 1.5, .05), (0, 12.0, .39), edge=0)
    with placed((0, 0, 0), turned(0, 0, .73)):
        beam("bronze", (0, -3, .75), (0, 19.5, .75), 1.2, .45, edge=.1)
    lathe("bronze", [(2.0, 0), (2.0, 1.0), (.8, 1.7), (0, 1.8)], (0, 0, .2), sides=28)


@design
def hour_stones(level):
    """Twelve standing stones round a gnomon: a sundial that casts over all of them."""
    for k in range(12):
        a = k * pi / 6
        x, y = 13 * math.sin(a), 13 * math.cos(a)
        with placed((x, y, 0), turned(0, 0, -a)):
            box("ashlar", (1.5, .9, 3.6 + .5 * (k % 3 == 0)), (0, 0, 1.8), turned(.02 * (k % 3 - 1), .03 * (k % 2)), edge=.14)
            for i in range(1 + k % 4):
                box("bronze", (.09, .06, .8), (-.3 + .2 * i, -.48, 2.4), edge=0)
    lathe("paving", [(9, .03), (0, .05)], sides=48)
    face("bronze", (.12, -3.2, .05), (.12, 1.6, .05), (.12, 1.6, 4.2))
    face("bronze", (-.12, -3.2, .05), (-.12, 1.6, 4.2), (-.12, 1.6, .05))
    face("bronze", (-.12, -3.2, .05), (.12, -3.2, .05), (.12, 1.6, 4.2), (-.12, 1.6, 4.2))


@design
def orrery(level):
    """A brass sky model: rings and worlds that show where the giant and the caravan are."""
    lathe("stone_cut", [(5.0, 0), (4.6, .6), (1.6, .9), (1.1, 3.4), (.5, 3.8), (0, 3.9)], sides=24)
    round_("brass", (0, 0, 3.6), (0, 0, 7.8), .16, 10)
    blob("amber", (1.3, 1.3, 1.3), (0, 0, 8.3), None, 0, square=1, sides=(18, 12))
    mark("light", (0, 0, 8.3), glow="amber", watts=400)
    for k, r in enumerate((2.6, 4.0, 5.6)):
        with placed((0, 0, 8.3 - .5 * k), turned(.18 * (k + 1), .1 * k, k * 1.9)):
            for i in range(60):
                a, b = 2 * pi * i / 60, 2 * pi * (i + 1) / 60
                beam("brass", (r * math.cos(a), r * math.sin(a), 0), (r * math.cos(b), r * math.sin(b), 0), .14, .06, edge=0)
            beam("brass", (0, 0, -.2), (r, 0, 0), .07, edge=0)
            blob("copper" if k != 1 else "lime", (.55 + .2 * k,) * 3, (r, 0, 0), None, 0, square=1, sides=(14, 9))


@design
def beast_pens(level):
    for k, (x, y, t) in enumerate(((-6, 0, 0), (0, 2.5, .2), (6, -1, -.35))):
        with placed((x, y, 0), turned(0, 0, t)):
            beast_cage(0)
    for k in range(17):
        x = -12 + 1.5 * k
        for y in (-7, 8):
            if not (y < 0 and 6 <= k <= 10):
                beam(PALE, (x, y, 0), (x + .1 * (k % 3 - 1), y, 1.5), .16, edge=0)
                beam(PALE, (x, y, 1.1), (x + 1.5, y, 1.1), .1, edge=0)


@design
def charcoal_woods(level):
    """Clamp kilns under turf that still smoke."""
    for k, (x, y) in enumerate(((-9, 2), (1, -5), (9, 4))):
        lathe("thatch", [(3.2, 0), (2.9, 1.2), (1.9, 2.3), (.5, 2.8), (0, 2.8)], (x, y, 0), sides=24)
        lathe("iron_cast", [(.45, 2.7), (.4, 3.1), (.28, 3.1)], (x, y, 0), sides=10)
        mark("smoke", (x, y, 3.3))
        if k != 1:
            box("amber", (.5, .08, .25), (x, y - 3.15, .3), edge=0)
            mark("light", (x, y - 3.6, .6), glow="amber", watts=60)
    d = random.Random(8)
    for _ in range(40):
        x, y = d.uniform(-20, 20), d.uniform(-16, 16)
        if all(math.dist((x, y), k) > 4.5 for k in ((-9, 2), (1, -5), (9, 4))):
            h = d.uniform(7, 11)
            lathe(DARK, [(.28, 0), (.16, h * .6), (0, h)], (x, y, 0), sides=7)
            for i in range(5):
                a, z = d.uniform(0, 6), d.uniform(h * .35, h * .8)
                beam(DARK, (x, y, z), (x + 1.6 * math.cos(a), y + 1.6 * math.sin(a), z + d.uniform(.2, 1.2)), .09, edge=0)


@design
def graveyard_field(level):
    """The keywinders' graves in rows, each with a winding key or a dial."""
    d = random.Random(12)
    for i in range(7):
        for k in range(5):
            x, y = -12 + 4 * i + d.uniform(-.3, .3), -12 + 4.5 * k
            if i == 3 and k < 3:
                continue
            with placed((x, y, 0), turned(0, 0, d.uniform(-.1, .1))):
                stage.PIECES[("grave_dial", "grave_pointed", "grave_cross", "grave_broken")[(i + k * 3) % 4]](0)


@design
def cave_mouth(level):
    """The dark way under the gorge: the mine's timbered mouth with crystals round it."""
    stage.PIECES["adit"](0)
    for x, y in ((-3.4, -1.6), (3.6, -1.2)):
        stage.PIECES["ore_cart"](0) if x > 0 else None
        with placed((x, y, 0)):
            from mine import crystals
            crystals((0, 0, 0), 0, int(abs(x) * 10), 2.2)


def ring_boxes(r, n, w, d):
    return [(r * math.sin(k * 2 * pi / n) - w / 2, r * math.cos(k * 2 * pi / n) - d / 2, r * math.sin(k * 2 * pi / n) + w / 2, r * math.cos(k * 2 * pi / n) + d / 2) for k in range(n)]


# place: (piece, solid boxes, offset from the place's point). A landmark may stand over water: they are bridges or beds.
LANDMARKS = {
    "The Fallen Hand": ("fallen_hand", [(-142, -16, -110, 16), (110, -13, 136, 13)], (0, 0)),
    "Sleeping Giant": ("sleeping_giant", [(-13, -11, 13, 13), (14, -10, 19, -4)], (0, 0)),
    "Hanging Market": ("hanging_market", [(x - 1.2, y - 1.2, x + 1.2, y + 1.2) for x in (-32, 32) for y in (-3.5, 3.5)], (0, 0)),
    "Broken Aqueduct": ("aqueduct", [(-46 + 10 * k, -1.6, -44 + 10 * k, 1.6) for k in range(10) if k != 5], (0, 0)),
    "Pendulum Cut": ("pendulum_cut", [(-18, -9.5, 18, -3.8), (-18, 3.8, 18, 9.5)], (0, 0)),
    "Dial Mere": ("dial_mere", [], (0, 0)),
    "Keywinders' Graveyard": ("graveyard_field", [(-13.5, -13, 13.5, 8)], (0, 14)),
    "Salt Caves": ("cave_mouth", [(-4, -1, 4, 3)], (0, 0)),
    "Hour Stones": ("hour_stones", ring_boxes(13, 12, 1.6, 1.6), (0, 0)),
    "Orrery Hill": ("orrery", [(-5, -5, 5, 5)], (14, 6)),
    "Beast Pens": ("beast_pens", [(-7.3, -1, -4.7, 1), (-1.4, 1.4, 1.4, 3.6), (4.6, -2.2, 7.4, .2)], (0, 0)),
    "Charcoal Woods": ("charcoal_woods", [(x - 3.2, y - 3.2, x + 3.2, y + 3.2) for x, y in ((-9, 2), (1, -5), (9, 4))], (0, 0)),
}
# Places whose picture is made of pieces that exist already.
EXTRAS = {"Gallows Crossroad": [("gallows_post", 0, 0)], "Tinkers' Camp": [("camp_tent", -7, -4), ("trade_stall", 6, -6)]}


def scene(place, level, map_="extraction"):
    """Everything of one place round its point, as laid out in building_shells.json."""
    rows = [r for r in json.loads((HERE / "building_shells.json").read_text("utf-8")) if r["map"] == map_ and r["place"] == place]
    centre = next((r for r in rows if r["kind"] == "landmark"), None)
    cx, cy = (centre["x"], centre["y"]) if centre else (rows[0]["x"], rows[0]["y"]) if rows else (0, 0)
    for r in rows:
        with placed((r["x"] - cx, r["y"] - cy, 0)):
            if r["kind"] == "landmark":
                stage.PIECES[LANDMARKS[place][0]](0)
            else:
                KINDS["watchtower" if r["kind"] == "tower" and r["w"] < 9 else r["kind"]](r["w"], r["d"])
    for name, x, y in EXTRAS.get(place, ()):
        with placed((x, y, 0)):
            stage.PIECES[name](0)


    if map_ == "kings_road":                                    # with what the loot list puts there
        for r in json.loads((HERE / "loot_spots.json").read_text("utf-8")):
            if r["map"] == map_ and r["place"] == place and r["piece"] in stage.PIECES:
                if math.dist((r["x"], r["z"]), (cx, cy)) < 30:
                    with placed((r["x"] - cx, r["z"] - cy, 0), turned(0, 0, math.radians(r["turn"]))):
                        stage.PIECES[r["piece"]](0)


def scene_name(place):
    return "scene_" + "".join(c for c in place.lower().replace(" ", "_") if c.isalpha() or c == "_")


BIG_PLACES = ("Tolling Tower", "Drowned Foundry", "Sleeping Giant", "Rail Yard", "Gear Vault", "Orrery Hill", "Bellfounders' Village",
              "Toll Bridge Inn", "Leaning Mill", "Watch Ruin", "Keywinders' Graveyard", "Tinkers' Camp", "Ferry Steps",
              *[p for p in LANDMARKS if p not in ("Sleeping Giant", "Orrery Hill", "Keywinders' Graveyard")], "Gallows Crossroad")
for place_ in BIG_PLACES:
    def make(level, place=place_):
        scene(place, level)
    make.__name__ = scene_name(place_)
    design(make)

for place_ in ("Farm", "Watchtower", "Toll bridge", "Chapel", "Mill", "Customs house", "Inn yard", "Gatehouse"):
    def make(level, place=place_):
        scene(place, level, "kings_road")
    make.__name__ = "road_" + scene_name(place_)[6:]
    design(make)
