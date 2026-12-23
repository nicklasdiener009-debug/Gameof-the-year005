"""Story things and signs of life, laid over every building so that it does not stand empty.

Fight rules hold: what lies on the ground or on cover is at most 12 cm high, what hangs on a wall stays above 1.9 m or
within 12 cm of the wall, birds sit on wall tops. check.py judges these like any other piece."""
import math
import random

from kit import X90, beam, box, lathe, mark, pi, turned
from shared import face
from stage import piece
from village import blob

# Ground litter. ------------------------------------------------------------------------------------- at most .12 high

KINDS = ("stones", "bones", "leaves", "shards", "papers", "gear")


@piece(tris=(1400, 350, 40, 2))
def litter(level, kind="stones"):
    """A patch about 1.2 m wide of what an abandoned place collects."""
    if level == 3:
        return face("rubble", (-.3, -.3, .02), (.3, -.3, .02), (.3, .3, .02), (-.3, .3, .02))
    d = random.Random(KINDS.index(kind) * 7 + 3)
    at = lambda r=.6: (d.uniform(-r, r), d.uniform(-r, r))
    n = lambda most: max(1, most // (1, 2, 4)[level])
    if kind == "stones":
        for _ in range(n(14)):
            s = d.uniform(.05, .2)
            blob("rubble", (s, s * .8, s * .5), (*at(), s * .2), turned(0, 0, d.random() * 6), 1, square=.6, rough=.02, sides=(7, 4))
    elif kind == "bones":
        for _ in range(n(9)):
            x, y = at(.45)
            a, long = d.random() * 6, d.uniform(.12, .34)
            beam("lime", (x, y, .03), (x + long * math.cos(a), y + long * math.sin(a), .03), .028, edge=0)
        x, y = at(.3)
        blob("lime", (.17, .2, .13), (x, y, .055), turned(.2, 0, d.random() * 6), 1, square=1, sides=(9, 6))
    elif kind in ("leaves", "papers"):
        for k in range(n(36 if kind == "leaves" else 11)):
            x, y = at(.7 if kind == "leaves" else .5)
            a, s = d.random() * 6, d.uniform(.04, .08) if kind == "leaves" else d.uniform(.10, .15)
            corners = [(s, 0), (0, s * .6), (-s, 0), (0, -s * .6)] if kind == "leaves" else [(s, s * .7), (-s, s * .7), (-s, -s * .7), (s, -s * .7)]
            face("thatch" if kind == "leaves" else "lime", *[(x + u * math.cos(a) - v * math.sin(a), y + u * math.sin(a) + v * math.cos(a), .012 + .002 * (k % 9)) for u, v in corners])
        if kind == "papers":
            box("leather", (.22, .30, .07), (*at(.3), .04), turned(0, 0, d.random() * 6))
    elif kind == "shards":
        lathe("brick_fire", [(.02, 0), (.11, .02), (.13, .07), (.11, .09)], (*at(.3), 0), sides=(10, 6, 5)[level], end=4.2)
        for _ in range(n(12)):
            x, y = at(.5)
            face("brick_fire", (x, y, .02), (x + d.uniform(.04, .1), y + d.uniform(-.03, .03), .035), (x + d.uniform(-.02, .05), y + d.uniform(.04, .09), .02))
    else:                                       # dropped tools: a spade, a hammer, a coil of rope, a loose cog
        beam("oak", (-.5, .1, .03), (.35, .25, .03), .045, edge=0)
        box("iron_forged", (.2, .17, .02), (.45, .268, .02), turned(0, 0, .17))
        beam("oak", (.0, -.35, .03), (.3, -.45, .03), .04, edge=0)
        box("iron_forged", (.07, .15, .07), (.31, -.453, .04), turned(0, 0, -.32))
        for r, z in ((.19, .025), (.16, .06), (.13, .03)):
            lathe("rope", [(r - .02, z - .022), (r + .02, z), (r - .02, z + .022), (r - .05, z)], (-.3, -.3, 0), sides=(16, 8, 6)[level])
        lathe("bronze", [(.05, 0), (.16, 0), (.16, .04), (.05, .04)], (.4, -.05, 0), sides=(14, 8, 6)[level])


@piece(tris=(2200, 600, 80, 4))
def camp(level):
    """A cold camp of someone who came before: a ring of stones round ash, a bedroll, a pot and a pack on the ground."""
    if level == 3:
        return face("rubble", (-.4, -.4, .02), (.4, -.4, .02), (.4, .4, .02), (-.4, .4, .02))
    for k in range((11, 7, 5)[level]):
        a = 2 * pi * k / (11, 7, 5)[level]
        blob("rubble", (.18, .14, .11), (.36 * math.cos(a), .36 * math.sin(a), .035), turned(0, 0, a), 1, square=.6, rough=.015, sides=(7, 4))
    face("iron_cast", *[(.28 * math.cos(k * pi / 4), .28 * math.sin(k * pi / 4), .015) for k in range(8)])
    for a in (.3, 1.7, 2.6):
        beam("iron_cast", (-.22 * math.cos(a), -.22 * math.sin(a), .045), (.22 * math.cos(a), .22 * math.sin(a), .065), .05, edge=0)
    box("amber", (.07, .05, .025), (.05, -.02, .035))
    mark("light", (0, 0, .3), glow="amber", watts=15)
    box("leather", (1.8, .68, .06), (.1, 1.05, .03), edge=.02)
    blob("rope", (.3, .6, .12), (-.75, 1.05, .06), None, 1, square=.6, sides=(9, 5))
    box("rope", (.62, .66, .05), (.55, 1.05, .085), edge=.015)
    lathe("copper", [(0, 0), (.13, 0), (.16, .08), (.14, .12), (.12, .11)], (.75, -.1, 0), sides=(12, 8, 6)[level])
    blob("leather", (.5, .36, .12), (-.8, -.3, .05), turned(0, 0, .5), 1, square=.5, sides=(9, 5))


@piece(tris=(700, 200, 30, 2))
def offerings(level):
    """On top of cover: candles that someone still lights, a book left open, a cloth."""
    if level == 3:
        return face("lime", (-.1, -.1, .02), (.1, -.1, .02), (.1, .1, .02), (-.1, .1, .02))
    for x, y, r, h in ((-.22, .08, .035, .10), (-.14, -.05, .028, .07), (-.29, -.04, .024, .05)):
        lathe("lime", [(r * 1.15, 0), (r * .9, h), (0, h)], (x, y, 0), sides=(6, 6, 4)[level])
        box("amber", (.014, .014, .022), (x, y, h + .01))
    mark("light", (-.2, 0, .25), glow="amber", watts=8)
    for s in (-1, 1):
        box("lime", (.14, .2, .02), (.2 + s * .072, 0, .03), turned(0, -s * .1, .25))
    face("leather", (.05, -.14, .006), (.37, -.06, .006), (.33, .14, .006), (.01, .06, .006))


@piece(tris=(1600, 420, 30, 2))
def vine(level, high=2.6):
    """A dry climber on a wall: y = 0 is the wall's face, it looks to -y and stays within 10 cm of it."""
    if level == 3:
        return face("thatch", (-.25, -.03, 0), (.25, -.03, 0), (.1, -.03, high * .7), (-.1, -.03, high * .7))
    d = random.Random(int(high * 10))
    for stem in range((3, 2, 1)[level]):
        x, z = d.uniform(-.25, .25), 0.0
        while z < high * (1 - .2 * stem):
            nx, nz = max(-.4, min(.4, x + d.uniform(-.22, .22))), z + .35
            beam("oak_dark", (x, -.025, z), (nx, -.025, nz), .035 - .008 * stem, edge=0)
            for _ in range((9, 4, 2)[level]):
                u, w, s = nx + d.uniform(-.24, .24), nz - d.uniform(0, .35), d.uniform(.04, .085) * (1, 1.4, 2)[level]
                face("thatch", (u - s, -.06, w), (u, -.09, w - s * .7), (u + s, -.06, w), (u, -.05, w + s * .7))
            x, z = nx, nz


@piece(tris=(400, 130, 20, 2))
def banner(level, torn=0):
    """A faded cloth with the clock's ring, on a rod; z = 0 is the rod, it hangs 1.3 m. y = 0 is the wall's face."""
    cloth = ("leather", "rope")[torn % 2]
    if level == 3:
        return face(cloth, (-.4, -.06, -1.2), (.4, -.06, -1.2), (.4, -.06, 0), (-.4, -.06, 0))
    beam("iron_forged", (-.55, -.08, 0), (.55, -.08, 0), .035, edge=0)
    for x in (-.5, .5):
        beam("iron_forged", (x, 0, 0), (x, -.09, 0), .03, edge=0)
    ends = ((-1.3, -1.05, -1.28, -.9, -1.18), (-1.0, -1.25, -.8, -1.3, -1.1))[torn % 2]
    for k in range(4):
        a, b = -.42 + .21 * k, -.42 + .21 * (k + 1)
        face(cloth, (a, -.085, ends[k]), (b, -.065 - .02 * (k % 2), ends[k + 1]), (b, -.065 - .02 * (k % 2), 0), (a, -.085, 0))
    if level == 0:
        lathe("bronze", [(.20, 0), (.20, .012), (.16, .012), (.16, 0)], (0, -.09, -.5), X90, sides=20)
        for long, a in ((.13, 2.3), (.09, 1.6)):
            beam("bronze", (0, -.1, -.5), (long * math.cos(a), -.1, -.5 + long * math.sin(a)), .018, .006, edge=0)


@piece(tris=(900, 250, 24, 2))
def hanging(level, drop=1.2, holds="cage"):
    """A chain from an iron arm with a cage, a hook or a bell; z = 0 is the arm, y = 0 the wall's face."""
    if level == 3:
        return face("iron_forged", (-.1, -.2, -drop - .2), (.1, -.2, -drop - .2), (.1, -.2, -drop + .2), (-.1, -.2, -drop + .2))
    beam("iron_forged", (0, 0, 0), (0, -.24, 0), .045, edge=0)
    n = max(2, round(drop / (.09, .2, .6)[level]))
    for k in range(n):
        box("iron_forged", (.035, .012, drop / n * 1.05) if k % 2 else (.012, .035, drop / n * 1.05), (0, -.2, -drop * (k + .5) / n), edge=0)
    if holds == "hook":
        for a, b in (((0, 0), (0, -.14)), ((0, -.14), (.09, -.17)), ((.09, -.17), (.11, -.07))):
            beam("iron_forged", (a[0], -.2, a[1] - drop), (b[0], -.2, b[1] - drop), .035, edge=0)
    elif holds == "bell":
        lathe("bronze", [(.02, 0), (.07, -.03), (.09, -.14), (.14, -.21), (.12, -.21)], (0, -.2, -drop), sides=(16, 9, 6)[level])
    else:
        for z in (0, -.34):
            lathe("iron_forged", [(.13, z - drop), (.15, z - drop - .025), (.13, z - drop - .05)], (0, -.2, 0), sides=(12, 7, 5)[level])
        for k in range((8, 5, 4)[level]):
            a = 2 * pi * k / (8, 5, 4)[level]
            x, y = .13 * math.cos(a), -.2 + .13 * math.sin(a)
            beam("iron_forged", (x, y, -drop), (x, y, -drop - .36), .016, edge=0)
            beam("iron_forged", (x, y, -drop), (0, -.2, -drop + .08), .016, edge=0)


@piece(tris=(300, 90, 16, 2))
def crow(level):
    """A crow of black iron-grey that sits on a wall; its feet at z = 0, it looks to -y."""
    if level == 3:
        return face("iron_cast", (-.1, 0, 0), (.1, 0, 0), (0, 0, .22), (-.05, 0, .18))
    n = ((10, 6), (7, 4), (5, 3))[level]
    blob("iron_cast", (.14, .30, .17), (0, .02, .15), turned(-.35), 1, square=1, sides=n)
    blob("iron_cast", (.11, .12, .11), (0, -.12, .26), None, 1, square=1, sides=n)
    beam("oak", (0, -.17, .26), (0, -.25, .24), .028, edge=0)
    face("iron_cast", (-.05, .14, .13), (.05, .14, .13), (.07, .34, .07), (-.07, .34, .07))
    if level < 2:
        for x in (-.035, .035):
            beam("oak", (x, 0, .09), (x, 0, 0), .014, edge=0)


# Where they go. ------------------------------------------------------------------------------------------------------

def dress(place, put):
    from check import solid
    kinds, low, high, stands = solid(place)
    d = random.Random(sum(map(ord, place.name)) * 31)

    def inside(x, y, z, near=0.0):
        return bool(((low[:, 0] - near < x) & (high[:, 0] + near > x) & (low[:, 1] - near < y) & (high[:, 1] + near > y) & (low[:, 2] < z) & (high[:, 2] > z)).any())

    def floor(x, y):
        on = stands & (low[:, 0] < x) & (high[:, 0] > x) & (low[:, 1] < y) & (high[:, 1] > y) & (high[:, 2] < .7)
        return float(high[on, 2].max()) if on.any() else 0.0

    def flat(x, y, z):
        return all(abs(floor(x + u, y + v) - z) < .03 for u in (-.75, 0, .75) for v in (-.75, 0, .75))

    faces = []
    for i in range(len(kinds)):
        lo, hi = low[i], high[i]
        if stands[i]:
            if kinds[i] not in ("floor", "stairs") and .5 < hi[2] < 1.35:
                w, h = hi[0] - lo[0], hi[1] - lo[1]
                if d.random() < .45 and min(w, h) > .5:
                    at = (lo[0] + w / 2 + d.uniform(-.2, .2) * w, lo[1] + h / 2 + d.uniform(-.1, .1) * h, hi[2])
                    if not inside(at[0], at[1], at[2] + .2):
                        put(offerings, at, d.choice((0, 90, 180, 270)))
            continue
        if lo[2] > .3 or hi[2] < 2.4:
            continue
        axis = 0 if hi[0] - lo[0] >= hi[1] - lo[1] else 1
        if hi[axis] - lo[axis] < 1.6:
            continue
        for side, turn in ((-1, (0, -90)[axis]), (1, (180, 90)[axis])):
            faces.append((axis, side, turn, lo, hi))
        if d.random() < .2:                                                             # a bird on top
            x, y = d.uniform(lo[0] + .1, hi[0] - .1), d.uniform(lo[1] + .1, hi[1] - .1)
            if not inside(x, y, hi[2] + .2):
                put(crow, (x, y, hi[2]), d.uniform(0, 360))

    for axis, side, turn, lo, hi in faces:
        other = 1 - axis
        line = hi[other] if side > 0 else lo[other]
        n = max(1, int((hi[axis] - lo[axis]) // 2.6))
        for k in range(n):
            q = lo[axis] + (hi[axis] - lo[axis]) * (k + .5) / n + d.uniform(-.3, .3)

            def point(off, z):
                p = [0.0, 0.0, z]
                p[axis], p[other] = q, line + side * off
                return tuple(p)
            foot = point(.5, 0)
            if inside(foot[0], foot[1], 1.0):
                continue                                                                # this face is buried
            up = floor(foot[0], foot[1])
            roll, top = d.random(), float(hi[2])
            high_by = stands & (low[:, 0] < foot[0] + .8) & (high[:, 0] > foot[0] - .8) & (low[:, 1] < foot[1] + .8) & (high[:, 1] > foot[1] - .8) & (high[:, 2] < top - .5)
            if high_by.any() and high[high_by, 2].max() > up + .2:
                roll = 1.0                                                      # stairs or a step near: nothing on this stretch
            if roll < .16:
                put(vine, point(0, up), turn, high=d.choice((1.8, 2.6)) if top - up > 2.8 else 1.8)
            elif roll < .25 and top - up >= 3.6:
                put(banner, point(0, min(top - .15, up + 3.5)), turn, torn=d.randrange(2))
            elif roll < .33 and top - up >= 3.6:
                drop = .9
                put(hanging, point(0, min(top - .15, up + 3.6)), turn, drop=drop, holds=d.choice(("cage", "hook", "bell")))
            if d.random() < .75:
                at = point(.55, up)
                if not inside(at[0], at[1], up + .3, .1) and flat(at[0], at[1], up):
                    put(litter, at, d.uniform(0, 360), kind=d.choice(KINDS))

    # Loose things over the open floor, and one cold camp.
    x0, y0 = low[:, 0].min(), low[:, 1].min()
    x1, y1 = high[:, 0].max(), high[:, 1].max()
    camps = []
    for i in range(int((x1 - x0) // 3)):
        for j in range(int((y1 - y0) // 3)):
            x, y = x0 + 3 * (i + d.random()), y0 + 3 * (j + d.random())
            z = floor(x, y)
            if inside(x, y, z + .3, .7) or not flat(x, y, z):
                continue
            if not inside(x, y, z + .3, 2.0) and (i + j) % 3 == 0:
                camps.append((x, y, z))
            if d.random() < .55:
                put(litter, (x, y, z), d.uniform(0, 360), kind=d.choice(("stones", "leaves", "leaves", "papers", "bones", "shards", "gear")))
    for at in d.sample(camps, min(len(camps), 2 if len(camps) > 30 else 1)):
        put(camp, at, d.uniform(0, 360))
