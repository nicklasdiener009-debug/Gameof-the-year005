"""Concept pieces of the drowned salt mine (docs/plan/world-art/expeditions): what stands above its twelve adits and
in its galleries. The stopped clock is here too: the winding wheel over the shaft is a clock's great wheel."""
import math
import random

from church import cog
from kit import box, beam, lathe, mark, pi, placed, turned
from shared import block, face, lantern
from stage import piece
from village import barrel, blob, round_, spar

DARK, PALE = "oak_dark", "oak"


def crystals(at, level, seed, size=1.0):
    """A cluster of six-sided salt crystals."""
    d = random.Random(seed)
    for _ in range((9, 5, 2, 0)[level]):
        r, h = d.uniform(.05, .13) * size, d.uniform(.25, .75) * size
        lathe("salt", [(r, -.1), (r * .9, h * .75), (0, h)], (at[0] + d.uniform(-.25, .25) * size, at[1] + d.uniform(-.25, .25) * size, at[2]),
              turned(d.uniform(-.6, .6), d.uniform(-.6, .6), d.random() * 6), sides=6 if level < 2 else 4)


def crag(surface, middle, size, level, seed):
    """Rock built of tilted beds that stick out unevenly."""
    d = random.Random(seed)
    n = (6, 5, 3, 1)[level]
    for k in range(n):
        z = middle[2] - size[2] / 2 + size[2] * (k + .5) / n
        blob(surface, (size[0] * d.uniform(.93, 1.02), size[1] * d.uniform(.92, 1.02), size[2] / n * 1.75), (middle[0] + d.uniform(-.05, .05), middle[1] + d.uniform(-.05, .05), z),
             turned(d.uniform(-.03, .03), d.uniform(-.03, .03), d.uniform(-.07, .07)), level, square=.5, rough=.09, sides=((18, 7), (12, 5), (8, 4), (6, 3))[level])


@piece(tris=(9000, 3000, 500, 60))
def headframe(level):
    """The frame over the middle shaft, 7 x 7 m, 12 m high: the cage hangs from a great clock wheel; winding takes 45 s."""
    for sx in (-1, 1):
        for sy in (-1, 1):
            spar(DARK, (sx * 3.2, sy * 2.6, 0), (sx * 1.0, sy * 1.1, 10.0), .42, .42, level, .03)
        for z, q in ((3.0, .83), (6.6, .56)):
            spar(DARK, (sx * 3.2 * q + sx * .1, -2.6 * q - .1, z), (sx * 3.2 * q + sx * .1, 2.6 * q + .1, z), .22, .28, level)
    for sy in (-1, 1):
        for z, q in ((3.0, .83), (6.6, .56)):
            spar(DARK, (-3.2 * q, sy * 2.6 * q + sy * .1, z), (3.2 * q, sy * 2.6 * q + sy * .1, z), .22, .28, level)
        if level < 2:
            spar(DARK, (-2.7, sy * 2.3, 1.2), (1.8, sy * 1.75, 6.3), .16, .18, level)
            spar(DARK, (-1.2, sy * 1.2, 9.8), (1.2, sy * 1.2, 9.8), .3, .36, level)
    if level < 3:
        cog("bronze", 48, .09, .16, (0, 0, 9.8), turned(pi / 2), spokes=12 if level < 2 else 0, fine=1 if level == 0 else 0)
        round_("iron_forged", (0, -1.3, 9.8), (0, 1.3, 9.8), .12, (12, 8, 6)[level])
        round_("rope", (-2.1, 0, 9.8), (-2.1, 0, 2.6), .03, 6), round_("rope", (2.1, 0, 9.8), (7.0, 0, 1.6), .03, 6)
        with placed((-2.1 + .9, 0, 0)):                        # the cage
            for x in (-.85, .85):
                for y in (-.7, .7):
                    spar("iron_forged", (x, y, .2), (x, y, 2.4), .07, .07, level, 0)
            for z in (.2, 2.4):
                for y in (-.7, .7):
                    spar("iron_forged", (-.85, y, z), (.85, y, z), .08, .08, level, 0)
                for x in (-.85, .85):
                    spar("iron_forged", (x, -.7, z), (x, .7, z), .08, .08, level, 0)
            box(PALE, (1.7, 1.4, .08), (0, 0, .2), edge=0)
            beam("iron_forged", (-.85, 0, 2.4), (-.9, 0, 2.6), .06, edge=0)
    lantern((2.6, -2.35, 2.6), min(level, 1) if level < 2 else 2)


def roof_over(w, d, eave, ridge, level):
    over = .45
    for s in (-1, 1):
        face("shingle_old", *[(-w - over, s * (d + over), eave - .2), (w + over, s * (d + over), eave - .2), (w + over, 0, ridge), (-w - over, 0, ridge)][::-s])
        face("oak_dark", *[(-w - over, s * (d + over), eave - .28), (w + over, s * (d + over), eave - .28), (w + over, 0, ridge - .08), (-w - over, 0, ridge - .08)][::s])
    for x in (-w, w):
        face("oak", *[(x, -d, eave), (x, d, eave), (x, 0, ridge - .12)][::(1 if x > 0 else -1)])
        if level < 2:
            for s in (-1, 1):
                spar(DARK, (x + .5 * (1 if x > 0 else -1), s * (d + over), eave - .24), (x + .5 * (1 if x > 0 else -1), 0, ridge - .02), .1, .2, level)


@piece(tris=(7000, 2400, 400, 60))
def winch_house(level):
    """6 x 5 m beside the headframe: the drum that winds the cage, open towards the shaft so its noise carries."""
    block("rubble", (-3, -2.5, 0), (-2.6, 2.5, 3.0), leave="d")
    for y in (-2.5, 2.1):
        block("rubble", (-2.6, y, 0), (1.4, y + .4, 3.0), leave="dw")
    for y in (-2.3, 2.3):
        spar(DARK, (2.8, y, 0), (2.8, y, 3.0), .3, .3, level)
    spar(DARK, (2.8, -2.6, 3.0), (2.8, 2.6, 3.0), .26, .3, level)
    roof_over(3, 2.5, 3.1, 5.0, level)
    if level < 3:
        with placed((.2, 0, 1.35)):
            round_("iron_forged", (0, -1.5, 0), (0, 1.5, 0), .1, 8)
            round_(PALE, (0, -.9, 0), (0, .9, 0), .62, (18, 12, 8)[level])
            for y in (-.95, .95):
                cog("bronze", 36, .045, .09, (0, y, 0), turned(pi / 2), spokes=6 if level < 2 else 0)
            cog("bronze", 14, .045, .12, (.98, 1.08, -.35), turned(pi / 2), spokes=0)
            for y in (-1.35, 1.35):
                box("stone_cut", (.5, .3, 1.35), (0, y, -.68), edge=.02 if level == 0 else 0)
    lantern((1.7, -1.9, 2.3), min(level, 1) if level < 2 else 2)


@piece(tris=(5000, 1800, 300, 40))
def adit(level):
    """One of the twelve ways in: a timbered mouth 2.6 m wide in a rock face, a bell and an amber lamp, a rail out."""
    for s in (-1, 1):
        crag("rock", (s * 2.5, .9, 1.5), (2.4, 2.6, 3.6), level, 3 + s)
        for y in (0, .9, 1.8):
            spar(DARK, (s * 1.3, y, 0), (s * 1.12, y, 2.7), .24, .26, level, .02)
    crag("rock", (0, 1.3, 4.1), (6.4, 3.0, 2.2), level, 9)
    for y in (0, .9, 1.8):
        spar(DARK, (-1.45, y, 2.82), (1.45, y, 2.82), .26, .28, level, .02)
    face("oak_dark", (-1.2, 2.3, 0), (1.2, 2.3, 0), (1.2, 2.3, 2.7), (-1.2, 2.3, 2.7))
    if level < 2:
        for x in (-.35, .35):
            spar("iron_forged", (x, -3.0, .08), (x, 2.2, .08), .06, .08, level, 0)
        for k in range(10):
            spar(PALE, (-.62, -2.8 + .52 * k, .025), (.62, -2.8 + .52 * k, .025), .18, .05, level, .006)
        for k in range(5):                                      # planks above the mouth, one for each tally
            box(PALE, (.42, .06, .5 - .04 * (k % 2)), (-.9 + .45 * k, -.16, 3.18), turned(0, .04 * (k - 2)), edge=0)
        lathe("bronze", [(.02, 0), (.09, -.04), (.12, -.2), (.2, -.3), (.17, -.3)], (1.0, -.3, 2.6), sides=12)
    lantern((-1.05, -.02, 2.25), min(level, 1) if level < 2 else 2)


@piece(tris=(9000, 3000, 500, 60))
def gallery_set(level):
    """One 3 m length of a salt gallery, 3.4 m wide: timber frames, pale salt walls, a plank walk over the brine."""
    for s in (-1, 1):
        crag("salt", (s * 2.2, 0, 1.4), (1.1, 3.4, 3.2), level, 17 + s)
        crystals((s * 1.65, .2 * s, .0), level, 5 + s), crystals((s * 1.75, -1.0 * s, .1), level, 8 + s, .7)
        for y in (-1.4, 1.4):
            spar(DARK, (s * 1.68, y, -.3), (s * 1.5, y, 2.6), .22, .24, level, .02)
            if level < 2:
                spar(DARK, (s * 1.55, y, 1.95), (s * .9, y, 2.66), .12, .14, level)
    crag("salt", (0, 0, 3.35), (4.6, 3.4, .8), level, 23)
    for y in (-1.4, 1.4):
        spar(DARK, (-1.85, y, 2.72), (1.85, y, 2.72), .26, .26, level, .02)
    for k in range(4 if level < 2 else 0):
        spar(DARK, (-1.2 + .8 * k, -1.55, 2.9), (-1.2 + .8 * k, 1.55, 2.9), .5, .06, level, .006)
    for k in range((10, 5, 1, 1)[level]):
        n = (10, 5, 1, 1)[level]
        spar(PALE, (-1.0, -1.5 + 3.0 * (k + .5) / n, .2), (1.0, -1.5 + 3.0 * (k + .5) / n, .2), 3.0 / n - .03, .07, level, .006)
    face("iron_cast", (-1.8, -1.55, -.02), (1.8, -1.55, -.02), (1.8, 1.55, -.02), (-1.8, 1.55, -.02))


@piece(tris=(6000, 2000, 300, 48))
def brine_wheel(level):
    """A chain pump driven by a great wheel, 4 m: while it turns the lower level floods later. Its noise gives you away."""
    for y in (-.8, .8):
        for s in (-1, 1):
            spar(DARK, (s * 2.0, y, 0), (0, y, 2.4), .24, .26, level)
    round_("iron_forged", (0, -1.2, 2.4), (0, 1.2, 2.4), .11, 8)
    if level < 3:
        for y in (-.35, .35):
            cog("oak", 30, .13, .14, (0, y, 2.4), turned(pi / 2), spokes=8 if level < 2 else 0)
        for k in range(16 if level < 2 else 8):
            a = k * pi / 8
            with placed((1.95 * math.cos(a), 0, 2.4 + 1.95 * math.sin(a)), turned(0, -a)):
                box(PALE, (.34, .56, .24), (0, 0, 0), edge=0)
    block("stone_cut", (-2.6, -1.3, 0), (2.6, -1.05, .5), leave="d"), block("stone_cut", (-2.6, 1.05, 0), (2.6, 1.3, .5), leave="d")
    face("iron_cast", (-2.6, -1.05, .28), (2.6, -1.05, .28), (2.6, 1.05, .28), (-2.6, 1.05, .28))
    lantern((0, -1.05, 1.5), min(level, 1) if level < 2 else 2)
