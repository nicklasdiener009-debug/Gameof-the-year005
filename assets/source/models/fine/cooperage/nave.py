"""What carries the works: two oak beams on eight posts, over them pointed arches of forged bar from whose tips the cam
shaft hangs, and at the south end a steep shingled gable that shelters the great wheel. Open on all sides."""
from cooperage.const import *
from hearth.frame import brace as curved_brace, twisted as twisted_bar
from parts.house import gable_roof
from parts.shared import peg, timber
from workshops.shared import *

POSTS = (-4.85, -3.20, -.80, 1.22)
BEARINGS = (-4.50, -3.25, -2.12, -1.0, 1.0)
SOUTH = -5.34


def posts():
    under = BEAM_Z - BEAM_HIGH / 2
    for s in (-1, 1):
        x = s * BEAM_X
        for y in POSTS:
            box("stone_cut", (.30, .30, .11), (x, y, .055), edge=.015)
            timber("oak", (x, y, .11), (x, y, under), .15, .15, .022, .16)
            for z, h in ((.11, .07), (under - .05, .03)):
                box("iron_forged", (.166, .166, h), (x, y, z + h / 2), edge=.003)
            for way in (-1, 1):
                if SOUTH + .3 < y + way * .55 < 1.25 and not (y == -3.20 and way < 0 and s < 0):
                    curved_brace((x, y + way * .075, 2.95), (0, way, 0), under, .55, .10, .08)
        # the beam, carved ends proud of the last posts
        carved((x, SOUTH, BEAM_Z), (x, 1.45, BEAM_Z), .14, BEAM_HIGH)
        for y in POSTS:
            for d in (-.035, .035):
                peg((x + s * .070, y + d, BEAM_Z - .01), (s, 0, 0), .014)


def nave():
    foot = BEAM_Z + BEAM_HIGH / 2
    clear, spring, sharp = 2 * BEAM_X - .03, foot + .07, .80
    line = pointed(clear, spring, 14, sharp)
    peak = max(z for _, z in line)
    for y in BEARINGS:
        rib = [(x, y, z) for x, z in [(-clear / 2, foot - .01)] + line + [(clear / 2, foot - .01)]]
        forged(rib, (0, 1, 0), .10, .072, surface="oak", edge=.008)
        for i in (4, len(rib) - 5):                                  # iron hoops round the bent wood
            way = (V(rib[i + 1]) - V(rib[i - 1])).normalized()
            band(rib[i], way, (0, 1, 0), .112, .084, .05, .007)
        for s in (-1, 1):
            box("iron_forged", (.17, .14, .06), (s * BEAM_X, y, foot + .028), edge=.004)
            for d in (-.042, .042):
                nut((s * BEAM_X + .072 * s, y + d * .6, foot + .03), towards((s, 0, 0)), .02)
            forged([(s * .80, y, foot + .42), (s * .66, y, foot + .28), (s * .66, y, foot + .16), (s * .72, y, foot + .14), (s * .74, y, foot + .20)], (0, 1, 0), .022, .012)
        # the hanger and the bearing
        twisted_bar("iron_forged", (0, y, CAM + .10), (0, y, peak - .02), .042, 1.5)
        lathe("bronze", [(.058, -.065), (.095, -.065), (.105, -.05), (.105, .05), (.095, .065), (.058, .065), (.058, -.065)], (0, y, CAM), X90, 24)
        band((0, y, CAM + .115), (0, 0, 1), (0, 1, 0), .06, .06, .04, .012)
        lathe("iron_forged", [(0, -.03), (.03, -.02), (.018, .01), (.028, .035), (.02, .06), (.006, .10), (0, .17)], (0, y, peak + .04), sides=12)
    timber("oak", (0, BEARINGS[0] - .16, peak + .01), (0, BEARINGS[-1] + .16, peak + .01), .085, .085, .014, .05)


def gable():
    """Steep shingles over the great wheel, open to the front so that the wheel is seen under a pointed arch."""
    eaves, pitch, span, mid = 4.05, 57, 2.02, -4.92
    with placed((0, mid, 0), turned(0, 0, pi / 2)):
        ridge = gable_roof("green", .66, span, eaves, pitch, over=.30, ends=.20, step=.45, seed=7)
    foot = BEAM_Z + BEAM_HIGH / 2
    for s in (-1, 1):
        x = s * BEAM_X
        for y in (-5.20, -4.62):                  # short stone-black oak struts from beam to wall plate
            timber("oak", (x, y, foot), (x, y, eaves + .06), .11, .11, .014, .06)
        timber("oak_dark", (x, SOUTH, eaves + .10), (x, -4.45, eaves + .10), .13, .12, .016)
    for y in (-5.20, -4.62):
        pointed_frame("oak", 1.30, .04, .085, .08, (0, y, foot), X90, sharp=.84, steps=14, edge=.008)
    for y, s in ((mid - .53, -1), (mid + .53, 1)):      # a forged spike at each end of the ridge
        lathe("iron_forged", [(0, -.06), (.035, -.05), (.02, .02), (.05, .07), (.02, .12), (.012, .22), (0, .30)], (0, y, ridge + .02), sides=12)
    return ridge


def make():
    posts()
    nave()
    gable()
    # a lantern on a bracket beside the crown
    y = -3.20
    forged([(-BEAM_X - .07, y, 3.30), (-1.06, y, 3.36), (-1.17, y, 3.32), (-1.17, y, 3.27)], (0, 1, 0), .03, .016)
    forged([(-BEAM_X - .07, y, 3.02), (-1.01, y, 3.18), (-1.05, y, 3.34)], (0, 1, 0), .025, .012)
    from parts.house import lantern
    lantern((-1.17, y, 3.28), 2, hang=.14, big=1.15)
    # the key part on the front post of the west, looking at the player
    heart((-BEAM_X, POSTS[0] - .075, 2.20), pi / 2)
    mark("slot_key_part", (-BEAM_X + .10, -5.245, 2.20))
    fold()
