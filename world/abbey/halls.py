"""The cloister and the three halls: infirmary, workshop, brewhouse.

The halls are one family: bays of about 4 m between pilasters, the old arcade sunk to its shoulders along their foot, one
roof in three steps (a long slope over the rooms, a row of small windows, a steep roof over the middle way). What tells
them apart stands on that roof and inside. Every ashlar bay is 3.2 m of its picture wide or ends behind a pilaster.
"""
from kit import *
from kit import raw
from shared import arch_for, block, face, opening, paved, pierced, reveal, stairheads, strip, wall_parts
from stage import dresses, piece

PALE, WALL, SLATE, OAK, DARK, IRON = "stone_cut", "ashlar", "slate_laid", "oak", "oak_dark", "iron_forged"
TOP = 5.0               # where walls end and roofs begin, seen from outside
HALF = 19.45            # half the width of the halls' roof before it is stretched
EAVE = .45              # how far roofs stand out
WIDE = 17.2             # width of the cloister's roofs before they are stretched


# ------------------------------------------------------------------------------------------------ helpers

def bx(level, surface, size, middle, turn=None, edge=.012, **more):
    """A block with a worn edge near by and a sharp one from far."""
    return box(surface, size, middle, turn, edge=edge if level == 0 else 0, rounds=1, **more)


def lerp(a, b, t):
    return V(a) + (V(b) - V(a)) * t


def slope(level, a, b, c, d, step=.4):
    """A slate roof from its eave a-b up to d-c, in courses that lie one over the other."""
    a, b, c, d = map(V, (a, b, c, d))
    along = (c - d if (b - a).length < .01 else b - a).normalized()
    normal = along.cross(((d - a) if (d - a).length > (c - b).length else (c - b))).normalized()
    up = normal.cross(along)
    long = (d - a).dot(up)
    rows = max(1, round(long / (step * (1, 4)[level]))) if level < 2 else 1
    lift = normal * (.028 if level == 0 else .05)
    for k in range(rows):
        p, q, r, s = lerp(a, d, k / rows), lerp(b, c, k / rows), lerp(b, c, (k + 1) / rows), lerp(a, d, (k + 1) / rows)
        if level < 2:
            p, q = p + lift, q + lift
        points = [x for x, y in ((p, q), (q, r), (r, s), (s, p)) if (x - y).length > 1e-4]
        if len(points) < 3:
            continue
        mesh = raw(points, [tuple(range(len(points)))])
        layer = mesh.uv_layers.new(name="UVMap")
        for loop in mesh.loops:
            x = points[loop.vertex_index]
            layer.data[loop.index].uv = (x.dot(along), (x - a).dot(up) / long * rows * step * ((1, 4)[level] if level < 2 else round(long / step)))
        finish(mesh, SLATE, edge=0, uv=False)
        if level == 0 and (q - p).length > .01:
            face("slate", p - lift, q - lift, q, p)


def cog(surface, r, teeth, thick, middle, turn=None, spokes=6, level=0, hub=None, rim=None, edge=0):
    """A light gear: `r` is its outer radius; cheaper than the kit's, for what hangs high or lies far."""
    if level > 1:                               # two faces and no rim
        with placed(middle, turn):
            n = 9 if level == 2 else 5
            for s in (-1, 1):
                face(surface, *[(x, y * s, s * thick / 2) for x, y in circle(r * .95, n)])
        return
    high = min(.16 * r, 3.0 * r / teeth)
    if level:
        teeth, spokes = min(teeth, 14), min(spokes, 6)
    outline = [(q * math.cos(a), q * math.sin(a)) for i in range(teeth)
               for q, f in ((r - high, -.33), (r, -.19), (r, .19), (r - high, .33)) for a in (2 * pi * (i + f) / teeth,)]
    inner, hub, holes = r - high - (rim or .13 * r), hub or .2 * r, []
    bows = (5, 1)[level]
    for i in range(spokes):
        a, b = 2 * pi * i / spokes, 2 * pi * (i + 1) / spokes
        half = .045 * r
        o, n = math.asin(half / inner), math.asin(min(.9, half / hub))
        holes.append([(inner * math.cos(t), inner * math.sin(t)) for k in range(bows + 1) for t in (a + o + (b - a - 2 * o) * k / bows,)]
                     + [(hub * 1.02 * math.cos(t), hub * 1.02 * math.sin(t)) for t in ((b - n, a + n) if b - n > a + n else ((a + b) / 2,))])
    with placed(middle, turn):
        plate(surface, outline, thick, holes=holes, edge=edge)
        if level == 0:
            lathe(surface, [(0, -thick * .9), (hub * .7, -thick * .9), (hub * .8, -thick * .5), (hub * .8, thick * .5), (hub * .7, thick * .9), (0, thick * .9)], sides=12)


def lancet(level, x, sill, spring, wide, y, band=.14, bars=True):
    """A tall blind window laid on a wall whose face is at `y` and looks to -y."""
    steps = (6, 3, 1, 1)[level]
    face("slate", *[(x + a, y - .012, b) for a, b in [(-wide / 2, sill), (wide / 2, sill), *pointed(wide, spring, steps)[::-1]]])
    if level > 1:
        return
    pointed_frame(PALE, wide, spring - sill, band, .16, (x, y - .05, sill), X90, steps=steps, edge=.012 if level == 0 else 0, rounds=1)
    bx(level, PALE, (wide + 2 * band + .1, .26, .13), (x, y - .06, sill - .06))
    if bars and level == 0:
        for k in range(1, int((spring - sill) / .55) + 1):
            box(IRON, (wide, .03, .03), (x, y - .03, sill + k * .55), edge=0)
        box(IRON, (.03, .03, spring - sill + wide * .8), (x, y - .035, (sill + spring + wide * .8) / 2), edge=0)


def cornice(level, x0, x1, y=0.0, z=TOP, corbels=.8):
    """The stone ledge a roof rests on, along a wall whose face at `y` looks to -y."""
    out = .34
    if level == 3:
        return
    strip(PALE, [(y + .1, z - .30), (y - .10, z - .30), (y - .14, z - .22), (y - out + .06, z - .14), (y - out, z - .10), (y - out, z + .03), (y + .1, z + .03)][:: 1 if level < 2 else 3], x0, x1, ends=False)
    if level == 0:
        n = round((x1 - x0) / corbels)
        for k in range(n):
            x = x0 + (x1 - x0) * (k + .5) / n
            plate(PALE, [(0, 0), (.10, -.26), (.16, -.28), (.25, -.12), (.25, 0)], .2, (x, y, z - .15), turned(0, 0, pi) @ Matrix(((0, 0, 1, 0), (1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 0, 1))), edge=.012, rounds=1)


def mould(surface, outline, x0, x1):
    """A moulding that goes up along the side that looks to -y, with its two ends shut."""
    strip(surface, outline, x0, x1, ends=False)
    face(surface, *[(x0, y, z) for y, z in outline])
    face(surface, *[(x1, y, z) for y, z in outline[::-1]])


def links(level, a, b, link=.15, wire=.014):
    """A chain whose links have eight corners; a bar from afar."""
    a, b = V(a), V(b)
    if level:
        return rod(IRON, a, b, wire * 1.4, sides=3, edge=0)
    n = max(1, round((b - a).length / (link * .74)))
    w, h = link * .27, link * .24
    oval = [(w * math.cos(pi * k / 3), 0, h + w * math.sin(pi * k / 3)) for k in range(4)]
    oval += [(-x, 0, -z) for x, _, z in oval]
    for k in range(n):
        sweep(IRON, oval, circle(wire, 4), lerp(a, b, (k + .5) / n), (b - a).to_track_quat("Z", "Y").to_matrix().to_4x4() @ turned(0, 0, pi / 2 * (k % 2)), closed=True)


def ridge(level, x0, x1, z, teeth=True):
    if level > 1:
        return
    strip("slate", [(-.24, z - .20), (-.07, z + .06), (.07, z + .06), (.24, z - .20)], x0, x1, ends=False)
    if teeth and level == 0:                    # a crest like the rim of a gear
        n = round((x1 - x0) / .5)
        for k in range(n):
            box("slate", (.24, .06, .17), (x0 + (x1 - x0) * (k + .5) / n, 0, z + .12), edge=0)


def moved(line, x):
    return [(a + x, b) for a, b in line]


# ------------------------------------------------------------------------------------------------ outer walls

@piece(tris=(1900, 380, 75, 15))
def hall_bay(level, long=4.0):
    """Outer wall between two pilasters: below, the old arcade stands in the ground to its shoulders; above, two blind lancets."""
    w, t, s = long / 2, .4, 2.24
    if level > 1:
        block(WALL, (-w, -t, 0), (w, t, TOP), leave="de" + "w" * (level == 3) + "u")
        for x in (-.56, .56):
            if level == 2:
                lancet(2, x, 2.75, 3.8, .62, -t)
                face("rubble", *[(x * 1.75 + a, -t - .012, b) for a, b in ((-.75, 0), (.75, 0), (.55, .85), (0, 1.3), (-.55, .85))])
        return
    steps = (6, 2)[level]
    for side in (-1, 1):
        x0, x1 = sorted((0, side * w))
        x = side * w / 2
        low = [(x - .75, 0), *moved(pointed(1.5, .06, steps), x), (x + .75, 0)]
        pierced(WALL, x0, x1, 0, s, low, -t, -1)
        reveal(PALE, low, -t, -t + .16)
        face("rubble", *[(a, -t + .16, b) for a, b in low[::-1]])
        if level == 0:
            pointed_stones(PALE, 1.5, .06, .2, .13, (x, -t - .02, 0), stones=5, edge=0, joint=.012)
        else:
            pointed_frame(PALE, 1.5, .06, .2, .13, (x, -t - .02, 0), X90, steps=steps, edge=0)
        x = side * .56
        high = [(x - .31, 2.75), *moved(pointed(.62, 3.8, steps), x), (x + .31, 2.75)]
        pierced(WALL, x0, x1, s, TOP, high, -t, -1)
        reveal(PALE, high, -t, -t + .2)
        face("slate", *[(a, -t + .2, b) for a, b in high[::-1]])
        pointed_frame(PALE, .62, 1.05, .13, .12, (x, -t - .02, 2.75), X90, steps=steps, edge=0)
        bx(level, PALE, (1.0, .22, .12), (x, -t - .02, 2.69))
        if level == 0:
            for k in range(3):
                box(IRON, (.62, .03, .03), (x, -t + .14, 3.08 + k * .38), edge=0)
            box(IRON, (.03, .03, 1.5), (x, -t + .14, 3.5), edge=0)
    # The heads of the drowned pillars, just out of the earth.
    bx(level, PALE, (.46, .24, .16), (0, -t - .02, .10), edge=.02)
    strip(PALE, [(-t, s - .10), (-t - .06, s - .06), (-t - .12, s + .01), (-t - .12, s + .07), (-t, s + .15)], -w, w, ends=False)
    face(WALL, (w, t, 0), (-w, t, 0), (-w, t, TOP), (w, t, TOP))
    strip(PALE, [(t, s + .16), (t + .07, s + .10), (t + .07, s + .02), (t, s - .06)], -w, w, ends=False)


@piece(tris=(420, 130, 20, 8))
def pilaster(level):
    """Hides the joints of the bays: a flat buttress with one step and a little gable."""
    if level > 1:
        return block(WALL, (-.28, -.53, 0), (.28, -.3, 4.72), leave="dn")
    bx(level, PALE, (.72, .3, .30), (0, -.40, .15), edge=.02)
    block(WALL, (-.28, -.53, .3), (.28, -.3, 2.2), leave="dnu")
    plate(PALE, [(-.53, 0), (-.3, 0), (-.3, .22), (-.50, .06), (-.55, .06), (-.55, 0)], .62, (0, 0, 2.2), Matrix(((0, 0, 1, 0), (1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 0, 1))), edge=.01 if level == 0 else 0, rounds=1)
    block(WALL, (-.22, -.49, 2.3), (.22, -.3, 4.0), leave="dnu")
    plate(PALE, [(-.27, 0), (.27, 0), (.27, .10), (0, .62), (-.27, .10)], .2, (0, -.44, 4.0), X90, edge=.012 if level == 0 else 0, rounds=1)


@piece(tris=(900, 330, 60, 14))
def corner_pier(level):
    """The corner of a house: a square pier with a small pinnacle. Its middle is .4 m inside both faces."""
    r = .52
    if level < 2:
        bx(level, PALE, (2 * r + .08, 2 * r + .08, .34), (0, 0, .17), edge=.02)
        bx(level, PALE, (2 * r + .08, 2 * r + .08, .14), (0, 0, 2.27), edge=.03)
    block(WALL, (-r, -r, 0), (r, r, 5.3), leave="du")
    if level < 3:
        bx(level, PALE, (2 * r + .16, 2 * r + .16, .16), (0, 0, 5.36), edge=.03)
        for k in range(4 if level < 2 else 0):
            pointed_frame(PALE, .5, .55, .1, .1, tuple(turned(0, 0, k * pi / 2) @ V((0, -.40, 5.44))), turned(0, 0, k * pi / 2) @ X90, steps=(4, 2)[level], edge=0)
        block(WALL, (-.38, -.38, 5.4), (.38, .38, 6.5), leave="du")
        bx(level, PALE, (.92, .92, .1), (0, 0, 6.54), edge=.02)
    lathe(PALE, [(.52, 6.58), (.12, 7.9), (.08, 7.95), (0, 7.95)] if level < 2 else [(.52, 6.5), (0, 8)] if level == 2 else [(.7, 5.3), (0, 7.9)], turn=turned(0, 0, pi / 4), sides=4)
    if level < 2:
        lathe("bronze", [(.05, 7.9), (.15, 8.02), (.17, 8.12), (.1, 8.22), (.03, 8.28), (.02, 8.6), (0, 8.6)], sides=(10, 6)[level])


@piece(tris=(300, 90, 12, 4))
def inner_bay(level, long=3.2):
    """A wall between rooms: calm, with a foot and a moulded band above the heads of the people."""
    w, t = long / 2, .25
    block(WALL, (-w, -t, 0), (w, t, TOP), leave="duew" if level else "du")
    if level < 2:
        for side in (0, pi):
            with placed(turn=turned(0, 0, side)):
                (mould if level == 0 else strip)(PALE, [(-t - .05, 0), (-t - .05, .22), (-t, .30)], -w, w)
                (mould if level == 0 else strip)(PALE, [(-t, 2.24), (-t - .07, 2.30), (-t - .07, 2.38), (-t, 2.44)], -w, w)


# ------------------------------------------------------------------------------------------------ roofs of the halls

def hall_line():
    """Half the outline of the halls' roof: eave, foot of the middle wall, its top, the steep eave, the ridge (y, z)."""
    return (HALF, TOP + .06), (4.95, 10.86), (4.95, 11.9), (5.35, 11.72), (0, 17.6)


@piece(tris=(2600, 700, 60, 14))
def hall_roof(level, long=4.0):
    """One bay of the whole roof, 39 m from eave to eave: x along the ridge."""
    w = long / 2
    eave, foot, head, high, top = hall_line()
    for turn in (0, pi):
        with placed(turn=turned(0, 0, turn)):
            slope(level, (-w, -eave[0], eave[1]), (w, -eave[0], eave[1]), (w, -foot[0], foot[1]), (-w, -foot[0], foot[1]))
            slope(level, (-w, -high[0], high[1]), (w, -high[0], high[1]), (w, 0, top[1]), (-w, 0, top[1]))
            face(WALL, (-w, -foot[0], foot[1] - .3), (w, -foot[0], foot[1] - .3), (w, -head[0], head[1]), (-w, -head[0], head[1]))
            if level < 3:
                cornice(level, -w, w, y=-(HALF - EAVE))
                face(DARK, (-w, -high[0], high[1]), (-w, -foot[0], high[1]), (w, -foot[0], high[1]), (w, -high[0], high[1]))
            if level < 2:
                # The first row of slates lies single and thick, as one sees it from the ground.
                n = (16, 4)[level]
                up = math.atan2(foot[1] - eave[1], eave[0] - foot[0])
                for y, z, tilt in ((eave[0], eave[1], up), (high[0], high[1], math.atan2(top[1] - high[1], high[0]))):
                    for k in range(n):
                        box("slate", (long / n - .012, .42, .035), (-w + long * (k + .5) / n, -y + .15, z + .15 * math.tan(tilt) + .045 + (k * 7 % 3) * .004), turned(tilt), edge=0)
                strip(PALE, [(-foot[0], foot[1] - .02), (-foot[0] - .10, foot[1] - .02), (-foot[0] - .07, foot[1] + .14), (-foot[0], foot[1] + .18)], -w, w, ends=False)
                for x in (-1, 1):
                    face("slate", *[(x + a, -foot[0] - .01, b) for a, b in ((-.55, 11.12), (.55, 11.12), (.55, 11.45), (0, 11.72), (-.55, 11.45))])
                    for k in range(4):              # louvres that let the warm air out
                        bx(1, DARK, (1.08, .16, .03), (x, -foot[0] - .05, 11.17 + k * .115), turned(-.7))
                    for side in (-1, 1):
                        bx(1, PALE, (.12, .16, .6), (x + side * .6, -foot[0] - .03, 11.38))
    ridge(level, -w, w, top[1])


@piece(tris=(12000, 1700, 120, 30))
def hall_gable(level):
    """The end of a hall above its wall. Like a wall: x along it, outer side to -y, its middle on y = 0. As wide as hall_roof."""
    eave, foot, head, high, top = hall_line()
    up, edge = .30, HALF - .5
    right = [(edge, TOP), (edge, eave[1] + .2 + up), (foot[0] + .15, foot[1] + up), (foot[0] + .15, head[1] + .15), (0, top[1] + up)]
    line = right + [(-x, z) for x, z in right[-2::-1]]
    face(WALL, *[(x, -.4, z) for x, z in line])
    face(WALL, *[(x, .4, z) for x, z in line[::-1]])
    for (xa, za), (xb, zb) in zip(line, line[1:]):
        if level > 1 or abs(xa - xb) < .01:
            face(WALL, (xa, -.4, za), (xa, .4, za), (xb, .4, zb), (xb, -.4, zb))
            continue
        a, b = V((xa, 0, za)), V((xb, 0, zb))
        if level == 0:                              # coping of single stones, each a little over the last
            n = round((b - a).length / .9)
            for k in range(n):
                p, q = lerp(a, b, k / n), lerp(a, b, (k + 1) / n)
                d = (q - p).normalized()
                beam(PALE, p + d * .004, q - d * .004, .20, 1.08, edge=.02, rounds=1)
        else:
            beam(PALE, a, b, .20, 1.08, edge=0)
    if level > 2:
        return
    cornice(level, -edge, edge, y=-.4)
    for side in (-1, 1):
        for x, spring in ((7.6, 8.0), (10.9, 6.9), (14.2, 6.05)):
            lancet(level, side * x, 5.55, spring, .9, -.4, band=.18)
        lancet(level, side * 1.75, 6.2, 9.0, 1.0, -.4, band=.2)
        if level < 2:
            bx(level, PALE, (1.1, 1.14, .5), (side * (edge - .3), 0, TOP + .40), edge=.03)         # kneelers
            bx(level, PALE, (.7, 1.14, .36), (side * (foot[0] + .1), 0, 12.05), edge=.03)
            cog(PALE, .5, 10, .14, (side * 3.7, -.45, 10.6), X90, 5, level + 1 if level else 0)
    lancet(level, 0, 6.2, 9.7, 1.1, -.4, band=.2)
    if level < 2:
        strip(PALE, [(-.4, 11.45), (-.5, 11.5), (-.52, 11.62), (-.4, 11.74)], -5, 5, ends=False)
        bx(level, PALE, (.5, .9, .9), (0, 0, top[1] + .55), edge=.04)
        cog("bronze", .62, 12, .1, (0, 0, top[1] + 1.65), X90, 6, level)
        rod("bronze", (0, 0, top[1] + .9), (0, 0, top[1] + 1.1), .06, sides=8, edge=0)


@piece(tris=(3200, 650, 60, 8))
def gear_rose(level, radius=1.6):
    """A rose window: a gear with twelve spokes over dark glass, on a wall whose face is at y = 0."""
    if level == 3:
        return face("slate", *[(x, -.05, z) for x, z in circle(radius, 6)])
    lathe("slate", [(radius * .98, 0), (0, .02)] if level < 2 else [(radius, 0), (0, .06)], turn=X90, sides=(32, 12, 10)[level])
    if level == 2:
        return lathe(PALE, [(radius + .15, 0), (radius + .1, .12), (radius - .15, .02)], turn=X90, sides=10)
    lathe(PALE, [(radius + .06, 0), (radius + .30, 0), (radius + .30, .10), (radius + .22, .16), (radius + .06, .16), (radius, .06), (radius + .06, 0)], turn=X90, sides=(40, 12)[level])
    cog(PALE, radius, 24, .12, (0, -.06, 0), X90, 12, level, hub=radius * .24, rim=.13)
    if level == 0:
        cog("bronze", radius * .30, 12, .12, (0, -.14, 0), X90, 6, 0)
        for k in range(12):
            a = pi / 12 * (2 * k + 1)
            tube(PALE, (radius * .62 * math.cos(a), -.03, radius * .62 * math.sin(a)), (radius * .62 * math.cos(a), -.11, radius * .62 * math.sin(a)), .19, .13, sides=12, edge=0)


@piece(tris=(5000, 900, 90, 16))
def door_gable(level, rise=.4):
    """A gable over a door in a long side, standing on the cornice; its little roof runs back into the big one, which rises by `rise`."""
    half, z, peak, y = 2.75, TOP - .02, 8.6, -.36
    deep = (peak - TOP) / rise
    line = [(-half, z), (half, z), (half, z + .55), (0, peak + .12), (-half, z + .55)]
    face(WALL, *[(a, y, b) for a, b in line])
    face(WALL, *[(a, y + .5, b) for a, b in line[::-1]])
    for side in (-1, 1):
        eave, top = V((side * (half + .1), y + .3, z + .42)), V((0, y + .3, peak - .08))
        back = V((0, (peak - .08 - TOP) / rise - .3, peak - .08))
        foot = V((side * (half + .1), .42 / rise - .3, z + .42))
        slope(level, *((foot, eave, top, back) if side < 0 else (eave, foot, back, top)))
        face(WALL, (side * half, y, z), (side * half, y + 1.3 if side > 0 else y, z), (side * half, y + 1.3, z + .5), (side * half, y, z + .5)) if side > 0 else face(WALL, (-half, y + 1.3, z), (-half, y, z), (-half, y, z + .5), (-half, y + 1.3, z + .5))
        if level < 2:
            a, b = V((side * (half + .06), y + .18, z + .56)), V((0, y + .18, peak + .13))
            n = (5, 1)[level]
            for k in range(n):
                p, q = lerp(a, b, k / n), lerp(a, b, (k + 1) / n)
                d = (q - p).normalized() * .004
                beam(PALE, p + d, q - d, .17, .72, edge=.018 if level == 0 else 0, rounds=1)
            bx(level, PALE, (.62, .78, .36), (side * (half - .05), y + .18, z + .42), edge=.03)
    if level < 2:
        with placed((0, y, 6.75)):
            gear_rose(1 if level else 0, radius=.8)
        mould(PALE, [(y, z), (y - .06, z), (y - .06, z + .14), (y, z + .2)], -half, half)
        bx(level, PALE, (.34, .6, .5), (0, y + .18, peak + .3), edge=.03)
        lathe("bronze", [(.05, 0), (.13, .1), (.15, .2), (.09, .3), (.025, .36), (.015, .8), (0, .8)], (0, y + .18, peak + .5), sides=(10, 5)[level])


@piece(tris=(1000, 350, 40, 6))
def lucarne(level, rise=.4):
    """A small gabled hatch in a long roof that climbs by `rise`; its front stands at y = 0, where the roof's height is z 0."""
    w, eave, top = .62, .72, 1.45
    deep = lambda z: z / rise
    if level < 3:
        face(DARK, (-w, 0, -.1), (w, 0, -.1), (w, 0, eave), (0, 0, top), (-w, 0, eave))
    for s in (-1, 1):
        a, b = V((s * (w + .2), -.22, eave - .16)), V((s * (w + .2), deep(eave - .16), eave - .16))
        c, d = V((0, deep(top + .04), top + .04)), V((0, -.22, top + .04))
        slope(max(level, 1) if level else 0, *((a, b, c, d) if s > 0 else (b, a, d, c)))
        cheek = [(s * w, 0, -.1), (s * w, deep(eave), eave), (s * w, 0, eave)]
        if level < 3:
            face("slate", *(cheek if s > 0 else cheek[::-1]))
        if level < 2:
            beam(OAK, a + V((0, .03, -.02)), d + V((0, .03, -.02)), .05, .17, edge=.008 if level == 0 else 0, rounds=1)
            bx(level, OAK, (.12, .12, eave + .1), (s * (w - .05), -.03, eave / 2 - .05), edge=.01)
    if level < 2:
        bx(level, OAK, (2 * w + .16, .16, .10), (0, -.05, -.02), edge=.01)
        for k in range((6, 2)[level]):
            bx(1, OAK, (2 * w - .2, .14, .025), (0, -.03, .10 + k * (.105 if level == 0 else .3)), turned(-.7), grain=0)
        cog("bronze", .19, 10, .04, (0, -.04, .98), X90, 4, level, hub=.05)


# ------------------------------------------------------------------------------------------------ what tells the halls apart from afar

@piece(tris=(3000, 1000, 120, 24))
def ridge_spire(level):
    """The infirmary's: an open bell stage with eight slender posts and a slate needle, over the ridge. z 0 is the ridge."""
    if level == 3:
        lathe("slate", [(1.1, -1.6), (.9, 2.4), (1.2, 2.5), (0, 9)], sides=5)
        return
    if level == 2:
        lathe("slate", [(1.75, -1.7), (1.18, .1), (.75, .3), (.75, 2.35)], turn=turned(0, 0, pi / 4), sides=4)
        lathe("slate", [(.8, 2.4), (1.38, 2.62), (.80, 3.8), (.28, 6.9), (0, 8.5)], sides=8)
        return lathe("bronze", [(.1, 8.4), (.3, 9.3), (0, 10.0)], sides=4)
    n = (8, 8, 6)[level]
    e = turned(0, 0, pi / 8)
    lathe("slate", [(1.75, -1.7), (1.25, -.2), (1.18, .1)], turn=turned(0, 0, pi / 4), sides=4)
    lathe(PALE if level else DARK, [(1.12, 0), (1.22, .06), (1.22, .24), (1.05, .30), (0, .30)], turn=e, sides=n)
    lathe(DARK, [(0, 2.35), (1.0, 2.35), (1.25, 2.55), (1.25, 2.7), (1.0, 2.7)], turn=e, sides=n)
    lathe("slate", [(1.38, 2.62), (1.02, 3.05), (.80, 3.8), (.55, 5.2), (.28, 6.9), (.07, 8.3), (0, 8.3)][:: 1 if level < 2 else 2], turn=e, sides=n)
    if level == 2:
        return
    for k in range(8):
        a = pi / 4 * k + pi / 8
        x, y = math.cos(a), math.sin(a)
        rod(DARK, (x * .95, y * .95, .3), (x * .95, y * .95, 2.35), .085, sides=(8, 4)[level], edge=0)
        with placed((math.cos(a + pi / 8) * .89, math.sin(a + pi / 8) * .89, 0), turned(0, 0, a + pi / 8 + pi / 2)):
            line = pointed(.58, 1.55, (4, 2)[level], .85)
            plate(DARK, [(-.36, 1.5), *line, (.36, 1.5), (.36, 2.4), (-.36, 2.4)], .09, turn=X90, edge=0)
            if level == 0:
                bx(0, DARK, (.62, .06, .08), (0, 0, .85), edge=.01)
        if level == 0:
            for r, z, s in ((1.0, 3.12, .16), (.79, 3.86, .13)):           # slates' hips
                beam("slate", (x * r, y * r, z), (x * (.55 if z > 3.5 else .80), y * (.55 if z > 3.5 else .80), 5.2 if z > 3.5 else 3.8), .07, edge=0)
            beam("slate", (x * .55, y * .55, 5.2), (x * .06, y * .06, 8.3), .06, edge=0)
    lathe("bronze", [(.50, .95), (.47, 1.02), (.36, 1.3), (.31, 1.65), (.2, 1.8), (0, 1.84)], sides=(20, 8)[level])
    rod(IRON, (0, 0, 1.8), (0, 0, 2.4), .04, sides=6, edge=0)
    lathe("bronze", [(.05, 8.2), (.17, 8.35), (.2, 8.48), (.13, 8.62), (.03, 8.7), (.02, 10.0), (0, 10.0)], sides=(12, 6)[level])
    cog("bronze", .34, 12, .05, (0, 0, 9.35), X90, 4, level)
    plate("bronze", [(-.75, -.03), (.45, -.03), (.45, -.12), (.85, 0), (.45, .12), (.45, .03), (-.75, .03)], .03, (0, 0, 9.35), turned(0, 0, .6) @ X90, edge=0)


@piece(tris=(4000, 1100, 120, 20))
def kiln_cowl(level):
    """The brewhouse's: a kiln's steep roof with a turned hood that shows its back to the wind. z 0 is the ridge."""
    if level == 3:
        block(DARK, (-1.8, -1.8, -2.4), (1.8, 1.8, 1.0), leave="du")
        lathe("slate", [(2.8, 1), (.7, 6.4), (0, 8.6)], turn=turned(0, 0, pi / 4), sides=4)
        return
    r = 1.8
    if level == 2:
        block(DARK, (-r, -r, -2.6), (r, r, 1.0), leave="du")
        lathe("slate", [(3.18, .98), (2.55, 1.55), (1.44, 4.0), (1.0, 5.6)], turn=turned(0, 0, pi / 4), sides=4)
        lathe("bronze", [(1.12, 5.5), (.8, 5.9), (.5, 7.4), (.1, 8.5)], (.15, 0, 0), sides=6)
        return
    block(DARK, (-r, -r, -2.6), (r, r, 1.0), leave="du")
    if level < 2:
        for k in range(4):
            with placed(turn=turned(0, 0, k * pi / 2)):
                for x in (-r + .06, 0, r - .10):
                    bx(level, OAK, (.2, .14, 3.6), (x, -r - .03, -.8), edge=.015)
                bx(level, OAK, (2 * r + .3, .24, .2), (0, -r - .06, .94), edge=.015)
                for x in (-.9, .9):
                    for j in range(9 if level == 0 else 3):
                        bx(1, DARK, (1.55, .26, .04), (x, -r - .02, -.98 + j * (.2 if level == 0 else .6)), turned(-.75))
    # The kiln's roof, a little hollow like a bell, in single courses.
    line = [(r + .45, .98), (r + .02, 1.55), (1.42, 2.6), (1.02, 4.0), (.72, 5.6)]
    for k in range(4):
        with placed(turn=turned(0, 0, k * pi / 2)):
            for (ra, za), (rb, zb) in zip(line, line[1:]):
                slope(level, (-ra, -ra, za), (ra, -ra, za), (rb, -rb, zb), (-rb, -rb, zb), step=.4)
            if level == 0:
                for (ra, za), (rb, zb) in zip(line, line[1:]):
                    beam("slate", (ra, -ra, za + .04), (rb, -rb, zb + .04), .12, edge=0)
    lathe("bronze", [(1.12, 5.5), (1.12, 5.66), (.86, 5.74), (.80, 5.9)], sides=(24, 10, 6)[level])
    # The hood: a leaning cone, open to one side, with a vane that turns it.
    with placed((0, 0, 5.85), turned(0, 0, .5)):
        n = (20, 10, 6)[level]
        points, m = [], 5
        for i in range(n + 1):
            a = -2.35 + 4.7 * i / n
            for q in range(m + 1):
                f = q / m
                rr = .86 * (1 - f) ** .8 * (1 + .12 * math.sin(f * pi)) + .03
                points.append((rr * math.cos(a) + .55 * f * f, rr * math.sin(a), f * 2.7))
        faces = [(i * (m + 1) + q, (i + 1) * (m + 1) + q, (i + 1) * (m + 1) + q + 1, i * (m + 1) + q + 1) for i in range(n) for q in range(m)]
        finish(raw(points, faces), "bronze", edge=0)
        finish(raw([(x * .96, y * .96, z) for x, y, z in points], [f[::-1] for f in faces]), "slate", edge=0)
        if level < 2:
            for s in (0, n):
                sweep("bronze", [points[s * (m + 1) + q] for q in range(m + 1)], .045, round_=0 if level else 1)
            beam(IRON, (.4, 0, 2.55), (-1.9, 0, 2.75), .05, edge=0)
            plate("copper", [(0, 0), (-.75, .16), (-.75, -.30), (-.3, -.24)], .025, (-1.25, 0, 2.70), X90, edge=0)
            cog("bronze", .22, 10, .05, (.56, 0, 2.95), X90, 0, level, hub=.05)


@piece(tris=(9000, 2200, 200, 30))
def hoist_house(level):
    """The workshop's: a hoist house of oak in front of the gable with a great tread wheel, its jib, its chain and a load.
    The wall's face is at y = 0; z counts from the ground."""
    z0, z1, w, y0 = 6.0, 10.2, 2.45, -2.5
    if level == 3:
        block(DARK, (-w, y0, z0), (w, 0, z1), leave="nu")
        for s in (-1, 1):
            face(SLATE, *[(s * a, b, c) for a, b, c in ((w + .3, y0 - .3, z1), (w + .3, 0, z1), (0, 0, 12), (0, y0 - .3, 12))][::s])
        return
    if level == 2:
        block(DARK, (-w, y0, z0 - .3), (w, 0, z0 + .08), leave="n")
        for s in (-1, 1):
            block(DARK, (s * (w - .14) - .14, y0, z0), (s * (w - .14) + .14, y0 + .28, z1), leave="ud")
            beam(DARK, (s * (w - .14), y0 + .2, z0 - .25), (s * (w - .14), -.12, 5.05), .24, edge=0)
            face(SLATE, *[(s * a, b, c) for a, b, c in ((w + .3, y0 - .4, z1 - .1), (w + .3, 0, z1 - .1), (0, 0, 12), (0, y0 - .4, 12))][::s])
            cog(OAK, 1.88, 12, .1, (0, -1.35 + s * .42, 8.12), X90, 0, 2)
        block(DARK, (-w, y0, z1 - .1), (w, y0 + .28, z1 + .15), leave="n")
        beam(DARK, (0, 0, z1 + .55), (0, y0 - 1.45, z1 + .55), .3, edge=0)
        beam(IRON, (0, y0 - 1.47, z1 + .4), (0, y0 - 1.47, 5.3), .04, edge=0)
        return cog("bronze", .72, 12, .12, (0, y0 - 1.47, 4.62), Y90, 0, 2)
    timber = lambda a, b, wide, high=None: beam(DARK, a, b, wide, high, edge=.015 if level == 0 else 0, rounds=1)
    for s in (-1, 1):
        for y in (y0 + .14, -.14):
            timber((s * (w - .14), y, z0), (s * (w - .14), y, z1), .28)
        timber((s * (w - .14), y0 - .1, z0 - .15), (s * (w - .14), 0, z0 - .15), .3)
        timber((s * (w - .14), y0 + .2, z0 - .25), (s * (w - .14), -.12, 4.15 + .9), .24)                 # struts down to the wall
        bx(level, PALE, (.5, .34, .4), (s * (w - .14), -.14, 4.98), edge=.03)
        timber((s * (w - .14), y0 - .1, z1), (s * (w - .14), 0, z1), .26)
        if level < 2:
            timber((s * (w - .14), y0 + .14, z0 + .95), (s * (w - .14), -.14, z0 + .95), .14)
            for y in (y0 + .14,):
                sweep(DARK, [(s * (w - .28), y, z1 - 1.1), (s * (w - .42), y, z1 - .62), (s * (w - .75), y, z1 - .28), (s * (w - 1.25), y, z1 - .13)], rect(.18, .16), round_=0)
        slope(level, *([(s * (w + .35), y0 - .4, z1 - .1), (s * (w + .35), 0, z1 - .1), (0, 0, 12.0), (0, y0 - .4, 12.0)][::1] if s > 0 else
                       [(s * (w + .35), 0, z1 - .1), (s * (w + .35), y0 - .4, z1 - .1), (0, y0 - .4, 12.0), (0, 0, 12.0)]))
        if level < 2:
            timber((s * (w + .36), y0 - .36, z1 - .12), (0, y0 - .36, 11.99), .08, .26)
    timber((-w, y0 + .14, z1 + .02), (w, y0 + .14, z1 + .02), .28)
    timber((-w, y0 + .14, z0 - .13), (w, y0 + .14, z0 - .13), .3)
    for k in range((9, 1)[level > 0]):
        n = (9, 1)[level > 0]
        bx(1, OAK, (2 * w / n - .015, -y0 - .1, .08), (-w + 2 * w * (k + .5) / n, y0 / 2, z0 + .04), grain=1)
    face("slate", (-w, -.02, z0), (w, -.02, z0), (w, -.02, z1), (0, -.02, 11.9), (-w, -.02, z1))
    # The wheel one walks in, and the drum on its axle.
    r, m, y = 1.88, V((0, -1.35, 8.12)), .42
    for s in (-1, 1):
        with placed(m + V((0, s * y, 0)), X90):
            if level < 2:
                cog(OAK, r, 40 if level == 0 else 16, .10, (0, 0, 0), None, 8, level, hub=.26, rim=.2)
            else:
                plate(OAK, circle(r, 12), .1, holes=[circle(r * .82, 10)], edge=0)
    n = (28, 10, 6)[level]
    for k in range(n if level < 2 else 0):
        a = 2 * pi * k / n
        bx(1, OAK, (.12 if level else .30, 2 * y, .035), tuple(m + V((math.cos(a) * 1.60, 0, math.sin(a) * 1.60))), turned(0, 0, 0) @ turned(0, -a + pi / 2, 0))
    rod(IRON, (0, y0 - .25, m.z), (0, 0, m.z), .09, sides=10, edge=0)
    for s in (-1, 1):
        timber((s * (w - .14), y0 + .14, m.z), (s * .1, y0 + .14, m.z), .2)
    if level < 2:
        cog("bronze", .52, 14, .1, (0, y0 - .12, m.z), X90, 5, level)
        cog("bronze", .30, 9, .1, (0, y0 - .12, m.z + .78), X90, 4, level)
    # Jib, pulley, chain and a bronze wheel on its way up.
    tip_ = y0 - 1.25
    timber((0, 0, z1 + .55), (0, tip_ - .2, z1 + .55), .28, .34)
    timber((0, y0 + .1, z1 - .55), (0, tip_ + .35, z1 + .36), .18)
    if level < 2:
        tube("bronze", (-.06, tip_, z1 + .18), (.06, tip_, z1 + .18), .24, .07, sides=(20, 8)[level], edge=0)
        for s in (-1, 1):
            bx(level, IRON, (.03, .12, .5), (s * .09, tip_, z1 + .26))
        if level == 0:
            links(level, (0, tip_ - .22, z1 + .15), (0, tip_ - .22, 5.55), .17, .017)
        else:
            rod(IRON, (0, tip_ - .22, z1 + .15), (0, tip_ - .22, 5.55), .025, sides=4, edge=0)
        sweep(IRON, [(0, tip_ - .22, 5.6), (0, tip_ - .10, 5.45), (0, tip_ - .12, 5.28), (0, tip_ - .25, 5.24), (0, tip_ - .34, 5.34)], .028, round_=0)
        cog("bronze", .72, 18, .12, (0, tip_ - .22, 4.62), Y90, 6, level)


# ------------------------------------------------------------------------------------------------ inside

@piece(tris=(3600, 700, 80, 2))
def beam_ceiling(level, span=8.0, long=4.0, braces=True):
    """Boards on joists on one great beam across the room (along y) at x = -long / 2; z 0 is the underside of the roof."""
    w, s = long / 2, span / 2
    if level == 3:
        return face(DARK, (-w, s, -.05), (w, s, -.05), (w, -s, -.05), (-w, -s, -.05))
    n = (13, 4, 1)[level]
    for k in range(n):
        x0 = -w + long * k / n
        x1, z = x0 + long / n - (.012 if level == 0 else 0), -.03 - .008 * (k * 5 % 3)
        du = k * .37
        mesh = raw([(x0, s, z), (x1, s, z), (x1, -s, z), (x0, -s, z)], [(0, 1, 2, 3)])
        layer = mesh.uv_layers.new(name="UVMap")
        for loop, uv in zip(layer.data, ((du, s + du), (du + x1 - x0, s + du), (du + x1 - x0, du - s), (du, du - s))):
            loop.uv = uv
        finish(mesh, OAK, edge=0, uv=False)
    many = round(span / (.8 if level < 2 else 4))
    for k in range(many):
        bx(1, DARK, (long, .14, .2), (0, -s + span * (k + .5) / many, -.14), grain=0)
    bx(level, DARK, (.36, span, .42), (-w, 0, -.38), edge=.03, grain=1)
    if braces and level < 2:
        for e in (-1, 1):
            bx(level, DARK, (.24, .2, 1.3), (-w, e * (s - .10), -1.2), edge=.02)
            bx(level, PALE, (.36, .30, .24), (-w, e * (s - .15), -1.9), edge=.05)
            m = (7, 3)[level]
            path = [(-w, e * (s - .16 - 1.34 * (1 - math.cos(k / m * pi / 2))), -1.72 + 1.16 * math.sin(k / m * pi / 2)) for k in range(m + 1)]
            sweep(DARK, path, rect(.2, .22), round_=0)
            if level == 0:
                for q in (.35, 1.0):
                    rivet((-w - .185, e * (s - q), -.38), towards((-1, 0, 0)), .03)
                    rivet((-w + .185, e * (s - q), -.38), towards((1, 0, 0)), .03)


@piece(tris=(3000, 500, 70, 10))
def drying_rack(level):
    """Poles under the ceiling with bundles hung up to dry: herbs for the sick, hops for the beer. z 0 is the ceiling."""
    low = -.75
    if level == 3:
        return block("thatch", (-1.5, -.3, low - .55), (1.5, .3, low), leave="u")
    for y in (-.32, .32):
        rod(OAK, (-1.7, y, low), (1.7, y, low), .032, sides=(8, 4, 3)[level], edge=0) if level < 2 else None
        if level < 2:
            for x in (-1.4, 1.4):
                beam("rope", (x, y, low), (x, y * .5, -.05), .022, edge=0)
        n = (9, 5, 3)[level]
        for k in range(n):
            x = -1.5 + 3.0 * (k + .5) / n
            size = dice().uniform(.8, 1.25) if level < 2 else 2.0
            what = "thatch" if (k + (y > 0)) % 4 else "shingle_old"
            lathe(what, [(0, low - .56 * size), (.13 * size, low - .50 * size), (.15 * size, low - .36 * size), (.045 * size, low - .10), (.06 * size, low + .03), (0, low + .05)][:: 1 if level == 0 else 2] + ([(0, low)] if level else []),
                  (x, y, 0), turned(0, 0, dice().random() * 3), sides=(9, 5, 3)[level])
            if level == 0:
                tube("leather", (x, y, low - .125), (x, y, low - .085), .055 * size, .04 * size, sides=7, edge=0)
                for q in range(5):
                    a = dice().random() * 2 * pi
                    p = V((x + math.cos(a) * .08 * size, y + math.sin(a) * .08 * size, low - .42 * size))
                    d = V((math.cos(a) * .09, math.sin(a) * .09, -.17))
                    e = V((-math.sin(a), math.cos(a), 0)) * .022
                    finish(raw([p - e, p + e, p + d], [(0, 1, 2), (2, 1, 0)]), "thatch", edge=0)


@piece(tris=(1900, 480, 40, 8))
def hall_lamp(level, watts=320):
    """A forged ring with a lantern under it, on a chain from the ceiling. z 0 is the flame."""
    if level > 1:
        rod(IRON, (0, 0, .3), (0, 0, 2.4), .02, sides=3, edge=0) if level == 2 else None
        return lathe("amber", [(.13, -.15), (.13, .15), (0, .3)], sides=4) if level == 2 else face("amber", (-.13, 0, -.15), (.13, 0, -.15), (.13, 0, .15), (-.13, 0, .15))
    box("amber", (.15, .15, .26), (0, 0, 0), edge=0)
    for a in range(4):
        x, y = math.cos(pi / 4 + a * pi / 2), math.sin(pi / 4 + a * pi / 2)
        beam(IRON, (x * .17, y * .17, -.2), (x * .17, y * .17, .2), .022, edge=0)
        beam(IRON, (x * .17, y * .17, .2), (x * .03, y * .03, .42), .02, edge=0)
        beam(IRON, (x * .42, y * .42, .55), (0, 0, .95), .018, edge=0)
    bx(level, IRON, (.32, .32, .035), (0, 0, -.2), edge=.006)
    lathe(IRON, [(.26, .19), (.25, .23), (.09, .36), (.05, .44), (0, .44)], sides=(12, 6)[level])
    cog(IRON, .48, 16, .05, (0, 0, .55), None, 4, level, hub=.08, rim=.06)
    if level == 0:
        links(level, (0, 0, .9), (0, 0, 2.4), .12, .011)
    else:
        rod(IRON, (0, 0, .9), (0, 0, 2.4), .02, sides=4, edge=0)
    if watts:
        mark("light", (0, 0, -.32), glow="amber", watts=watts)


def pillow(surface, size, middle, turn=None, level=0, square=.45, ears=False):
    """Something stuffed: a round-edged cushion or a sack."""
    if level > 1:
        x, y, z = (q * .47 for q in size)
        with placed(middle, turn):
            return block(surface, (-x, -y, -z), (x, y, z), leave="d")
    n, m = ((14, 8), (8, 4))[level]
    pw = lambda v, e: math.copysign(abs(v) ** e, v)
    points = [(size[0] / 2 * pw(math.cos(b), square) * pw(math.cos(a), square), size[1] / 2 * pw(math.cos(b), square) * pw(math.sin(a), square), size[2] / 2 * pw(math.sin(b), .8))
              for b in (-pi / 2 + pi * j / m for j in range(m + 1)) for a in (2 * pi * i / n for i in range(n))]
    faces = [(j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i) for j in range(m) for i in range(n)]
    mesh = raw(points, faces)
    shape = bmesh_of(mesh)
    thing = finish(shape, surface, at(middle, turn), edge=0)
    if ears and level == 0:
        for e in (-1, 1):
            with placed(middle, turn):
                lathe(surface, [(.03, 0), (.045, .03), (.10, .12), (0, .10)], (size[0] / 2 - .03, e * size[1] * .2, 0), Y90, sides=6)
    return thing


def bmesh_of(mesh):
    import bmesh
    shape = bmesh.new()
    shape.from_mesh(mesh)
    bmesh.ops.remove_doubles(shape, verts=shape.verts, dist=1e-5)
    shape.to_mesh(mesh)
    shape.free()
    return mesh


def canopy(level):
    """Linen gathered on a hoop over a sick bed, all of it above the heads of those who jump on the bed."""
    top, low = 4.0, 2.95
    if level == 2:
        return lathe("lime", [(.55, low), (.12, top)], sides=5)
    n, folds = (40, 12)[level], (10, 6)[level]
    points, rings = [], ((.95, low), (.90, low + .10), (.62, 3.35), (.28, 3.70), (.11, top))
    for q, (r, z) in enumerate(rings):
        for i in range(n):
            a = 2 * pi * i / n
            deep = (.075, .065, .06, .035, .01)[q] * math.cos(a * folds)
            points.append((math.cos(a) * (r + deep), math.sin(a) * (r * .62 + deep), z + (.035 * math.cos(a * 4) if q == 0 else 0)))
    faces = [(q * n + i, q * n + (i + 1) % n, (q + 1) * n + (i + 1) % n, (q + 1) * n + i) for q in range(len(rings) - 1) for i in range(n)]
    finish(raw(points, faces), "lime", edge=0, sharp=80)
    finish(raw([(x * .97, y * .97, z) for x, y, z in points], [f[::-1] for f in faces]), "lime", edge=0)
    sweep(DARK, [(math.cos(2 * pi * i / 24) * .93, math.sin(2 * pi * i / 24) * .58, low + .10) for i in range(0, 24, (1, 3)[level])], .022, closed=True, round_=0)
    lathe("bronze", [(.13, top - .06), (.15, top - .02), (.05, top + .08), (.02, top + .25)], sides=(12, 5)[level])


@piece(tris=(4400, 800, 60, 12))
def sick_bed(level):
    """A sick bed, 2 m along x, its head at +x: turned posts, linen, a folded blanket."""
    if level == 3:
        return block("lime", (-1, -.45, 0), (1, .45, .76), leave="d")
    canopy(level)
    if level == 2:
        block(DARK, (-1, -.45, 0), (1, .45, .55), leave="d")
        block("lime", (-.95, -.42, .55), (.95, .42, .76), leave="d")
        return block(DARK, (.92, -.45, .55), (1, .45, .95), leave="d")
    for x, high in ((-.95, .92), (.95, .95)):
        for y in (-.40, .40):
            if level == 0:
                lathe(DARK, [(0, 0), (.05, 0), (.05, .22), (.035, .26), (.05, .30), (.05, .74), (.03, .78), (.05, .83), (.045, .89), (0, high)], (x, y, 0), sides=10)
            elif level == 1:
                box(DARK, (.09, .09, high), (x, y, high / 2), edge=0)
        bx(level, OAK, (.05, .74, .62), (x, 0, .50), edge=.01)
    for y in (-.42, .42):
        bx(level, DARK, (1.84, .05, .36), (0, y, .38), edge=.01)
        bx(level, DARK, (1.84, .04, .1), (0, y * .95, .1), edge=.01)
    if level < 2:
        for y in (-.36, .36):                    # what lies under the bed closes it below
            for x in (-.6, 0, .6):
                bx(level, OAK, (.5, .10, .2), (x, y, .13), edge=.02)
    pillow("lime", (1.86, .84, .28), (0, 0, .62), level=level, square=.25)
    pillow("lime", (.42, .66, .18), (.68, 0, .78), turned(0, -.12), level, .45)
    for k in range(3 if level == 0 else 1):
        pillow("rope", (1.0 - .10 * k, .92 - .012 * k, .16), (-.42 + .02 * k, 0, .72 + .022 * k), level=min(level + (k > 0), 3), square=.18)


@piece(tris=(5600, 1100, 110, 12))
def jar_shelf(level):
    """Two shelves of jars above the heads, on a wall whose face is at y = 0 and looks to -y; a night light between them."""
    if level == 3:
        return block(DARK, (-1.5, -.34, 2.1), (1.5, 0, 2.18), leave="n")
    for z in (2.12, 2.72):
        bx(level, OAK, (3.0, .36, .05), (0, -.18, z), edge=.01, grain=0)
        for x in (-1.2, 0, 1.2) if level < 2 else ():
            sweep(IRON, [(x, -.01, z - .26), (x, -.05, z - .16), (x, -.16, z - .06), (x, -.32, z - .035)], rect(.03, .02), round_=0)
    if level == 2:
        for z in (2.3, 2.9):
            block("lime", (-1.3, -.28, z - .15), (1.3, -.06, z + .06), leave="dn")
        return
    kinds = [("lime", [(0, 0), (.08, 0), (.105, .06), (.105, .18), (.06, .24), (.075, .28), (0, .28)]),
             ("brick_fire", [(0, 0), (.07, 0), (.12, .10), (.10, .20), (.05, .25), (.06, .28), (0, .27)]),
             ("bronze", [(0, 0), (.07, 0), (.07, .20), (.08, .21), (.08, .25), (.02, .28), (0, .31)]),
             ("slate", [(0, 0), (.09, 0), (.10, .12), (.035, .20), (.03, .32), (.04, .33), (0, .33)]),
             ("copper", [(0, 0), (.10, 0), (.12, .08), (.09, .16), (.04, .19), (.012, .24), (0, .24)])]
    for q, z in enumerate((2.145, 2.745)):
        x = -1.36
        while x < 1.36:
            k = dice().randrange(len(kinds))
            if q == 0 and abs(x - .15) < .22:
                x = .42
            size = dice().uniform(.85, 1.25)
            lathe(kinds[k][0], [(r * size, h * size) for r, h in kinds[k][1]][:: 1 if level == 0 else 2], (x, -.18 + dice().uniform(-.03, .03), z), sides=(12, 5)[level])
            x += .25 + .02 * dice().random() if level == 0 else .4
    lathe("amber", [(0, 0), (.035, 0), (.035, .16), (0, .2)], (.15, -.2, 2.16), sides=6)
    lathe("bronze", [(0, 0), (.10, .01), (.11, .035), (0, .02)], (.15, -.2, 2.145), sides=(14, 6)[level])
    mark("light", (.15, -.75, 2.45), glow="amber", watts=120)


@piece(tris=(3800, 600, 60, 12))
def medicine_chest(level):
    """Cover in the infirmary's middle way, 2 x 0.8 x 1.2: a chest of small drawers with a pale top one can jump on."""
    if level == 3:
        return block(DARK, (-1, -.4, 0), (1, .4, 1.2), leave="d")
    block(DARK, (-.96, -.36, .1), (.96, .36, 1.1), leave="d")
    bx(level, DARK, (2.0, .8, .14), (0, 0, .07), edge=.02, grain=0)
    bx(level, PALE, (2.06, .86, .09), (0, 0, 1.155), edge=.02)
    if level == 2:
        return
    for turn in (0, pi):
        with placed(turn=turned(0, 0, turn)):
            for row, (z, high, n) in enumerate(((.30, .28, 3), (.60, .24, 5), (.88, .24, 5))):
                for k in range(n):
                    wide = 1.84 / n
                    x = -.92 + wide * (k + .5)
                    bx(level, OAK, (wide - .035, .04, high - .03), (x, -.37, z), edge=.008, grain=0)
                    if level == 0:
                        lathe("bronze", [(.012, 0), (.012, .02), (.026, .03), (.02, .045), (0, .05)], (x, -.39, z), X90, sides=8)
    if level == 0:
        for x in (-.97, .97):
            bx(0, OAK, (.04, .5, .72), (x, 0, .6), edge=.01)
            sweep(IRON, [(x * 1.02, -.14, .78), (x * 1.05, -.12, .70), (x * 1.05, .12, .70), (x * 1.02, .14, .78)], .012, round_=0)


@piece(tris=(6500, 1300, 70, 12))
def work_bench(level):
    """A clockmaker's bench, 4 x 1.2 x 1.0: a thick pale top with clock parts on it, drawers, a shelf below."""
    if level == 3:
        block(OAK, (-2, -.6, .86), (2, .6, 1.0))
        return block(DARK, (-1.9, -.5, 0), (1.9, .5, .86), leave="du")
    if level == 2:
        block(OAK, (-2, -.6, .88), (2, .6, 1.0))
        block(DARK, (-1.9, -.53, .58), (1.9, .53, .88), leave="u")
        block(DARK, (-1.9, -.53, .1), (1.9, .53, .3))
        for x in (-1.85, 1.75):
            block(DARK, (x, -.5, 0), (x + .1, .5, .6), leave="ud")
        return cog("bronze", .40, 6, .035, (-1.15, -.08, 1.03), None, 0, 3)
    n = (5, 1, 1)[level]
    for k in range(n):
        bx(level, OAK, (4.0, 1.2 / n - .006, .11), (0, -.6 + 1.2 * (k + .5) / n, .945), edge=.012, grain=0)
    for x in (-1.82, -.0, 1.82):
        for y in (-.46, .46):
            bx(level, DARK, (.17, .17, .9), (x, y, .45), edge=.015)
    for y in (-.50, .50):
        bx(level, DARK, (3.8, .06, .30), (0, y, .74), edge=.01, grain=0)
    for x in (-1.86, 1.86):
        bx(level, DARK, (.06, 1.0, .30), (x, 0, .74), edge=.01, grain=1)
        bx(level, DARK, (.08, 1.0, .20), (x, 0, .22), edge=.01, grain=1)
    bx(level, DARK, (3.84, 1.06, .16), (0, 0, .22), edge=.015, grain=0)
    if level == 2:
        return
    for turn in (0, pi):
        with placed(turn=turned(0, 0, turn)):
            for k in range(6):
                x = -1.5 + .6 * k
                bx(level, OAK, (.50, .05, .2), (x, -.525, .75), edge=.01, grain=0)
                if level == 0:
                    sweep(IRON, [(x - .06, -.545, .76), (x - .05, -.58, .74), (x + .05, -.58, .74), (x + .06, -.545, .76)], .008, round_=0)
    # On the top, no higher than a hand, so that one can stand there: wheels laid out in the order of their train.
    z = 1.0
    cog("bronze", .40, 28, .035, (-1.15, -.08, z + .03), None, 6, level)
    cog("bronze", .23, 16, .035, (-.52, .10, z + .03), None, 5, level)
    cog("steel" if level == 0 else IRON, .15, 12, .05, (-.16, -.14, z + .035), None, 0, level, hub=.05)
    rod(IRON, (.15, .30, z + .04), (1.25, .38, z + .04), .032, sides=(10, 5)[level], edge=0)
    if level == 0:
        for x in (.35, 1.05):
            lathe("bronze", [(.03, -.05), (.06, -.05), (.06, .05), (.03, .05)], (x, .315 + (x - .15) * .073, z + .06), Y90, sides=14)
        plate("bronze", circle(.30, 28), .02, (.75, -.22, z + .015), holes=[circle(.17, 20)], edge=0)
        for k in range(12):
            a = k * pi / 6
            box(DARK, (.08, .014, .006), (.75 + math.cos(a) * .235, -.22 + math.sin(a) * .235, z + .028), turned(0, 0, a), edge=0)
        for k in range(5):
            bx(0, OAK, (.20, .028, .028), (1.38 + k * .02, -.42 + k * .09, z + .016), turned(0, 0, .1 * k), edge=.006)
            beam(IRON, (1.47 + k * .02, -.41 + k * .1, z + .016), (1.66 + k * .02, -.39 + k * .115, z + .012), .014, edge=0)
        bx(0, IRON, (.14, .30, .13), (-1.82, .32, z + .07), edge=.015)
        rod(IRON, (-1.96, .32, z + .09), (-1.70, .32, z + .09), .02, sides=8, edge=0)
        for x, r in ((-1.2, .16), (-.9, .13), (.7, .17), (1.0, .12)):
            cog("bronze", r, 12, .06, (x, -.30, .34), None, 4, 1)
        for x in (-.4, .3, 1.4):
            bx(0, OAK, (.4, .36, .22), (x, .24, .41), edge=.01)
    lathe("amber", [(0, 0), (.03, 0), (.03, .08), (0, .11)], (1.75, .42, z + .02), sides=6)
    lathe("bronze", [(0, 0), (.09, .008), (.10, .03), (0, .02)], (1.75, .42, z), sides=(12, 6)[level])
    mark("light", (1.2, 0, z + 1.0), glow="amber", watts=150)


@piece(tris=(4500, 1200, 90, 8))
def wall_gears(level):
    """Unfinished wheels on pegs, above the heads, on a wall whose face is at y = 0 and looks to -y."""
    if level == 3:
        return face("bronze", *[(x - .4, -.12, z + 3.4) for x, z in circle(.85, 6)])
    bx(level, DARK, (4.0, .10, .22), (0, -.05, 4.28), edge=.015, grain=0)
    bx(level, DARK, (4.0, .10, .16), (0, -.05, 2.42), edge=.015, grain=0)
    for x, z, r, teeth, spokes, surface in ((-1.15, 3.36, .84, 32, 6, "bronze"), (.10, 3.62, .52, 20, 5, IRON), (.42, 2.82, .34, 14, 4, "bronze"), (1.30, 3.42, .70, 26, 8, OAK), (1.62, 2.55, .20, 10, 0, "bronze"))[:5 if level < 2 else 4]:
        cog(surface, r, teeth, .07, (x, -.17, z), X90, spokes, level)
        if level < 2:
            rod(IRON, (x, 0, z), (x, -.30, z), .035, sides=(10, 4)[level], edge=0)
            if level == 0:
                beam(IRON, (x, -.03, z), (x, -.03, 4.3), .03, edge=0)
    if level == 0:                          # patterns and tools on the lower rail
        for k in range(7):
            x = -1.85 + k * .2
            beam(OAK, (x, -.12, 2.38), (x, -.12, 2.24), .03, edge=.005)
            beam(IRON, (x, -.12, 2.24), (x, -.12, 2.06), .018, edge=0)


@piece(tris=(13000, 1900, 220, 16))
def great_frame(level):
    """The wheel nobody finished: a double rim of oak, 5 m wide, a third of it still open, hung flat under the ceiling.
    z 0 is the ceiling; its lowest point is 2.35 m below."""
    z, r = -1.95, 2.45
    n = 12
    if level == 3:
        return lathe(OAK, [(r - .3, z), (r, z)], sides=7, start=.6, end=2 * pi)
    done = 8 if level < 2 else 1
    for k in range(done):
        a0, a1 = (2 * pi * k / n, 2 * pi * (k + 1) / n) if level < 2 else (0, 2 * pi * 8 / n)
        m = (4, 2, 8)[level]
        ring = lambda ra, rb, g: [(ra * math.cos(t), ra * math.sin(t)) for i in range(m + 1) for t in (a0 + g + (a1 - a0 - 2 * g) * i / m,)] + \
                                 [(rb * math.cos(t), rb * math.sin(t)) for i in range(m, -1, -1) for t in (a0 + g + (a1 - a0 - 2 * g) * i / m,)]
        for h in (-.16, .16) if level < 2 else (0,):
            plate(OAK if k % 3 else DARK, ring(r, r - .34, .003), .12, (0, 0, z + h), edge=.012 if level == 0 else 0, rounds=1)
        if level < 2:
            for q in range((4, 1)[level]):                       # wooden teeth, driven in one by one
                t = a0 + (a1 - a0) * (q + .5) / (4, 1)[level]
                bx(level, OAK, (.3, .15, .2), ((r + .07) * math.cos(t), (r + .07) * math.sin(t), z), turned(0, 0, t), edge=.02)
        if level == 0:
            for t in (a0 + .05, a1 - .05):
                bolt(((r - .17) * math.cos(t), (r - .17) * math.sin(t), z - .22), turned(pi), .045)
    for k in range(6):
        t = 2 * pi * k / 6
        long = r - .2 if k < 5 else 1.35
        p = V((math.cos(t), math.sin(t), 0))
        beam(DARK, p * .3 + V((0, 0, z)), p * long + V((0, 0, z)), .2, .16, edge=.015 if level == 0 else 0, rounds=1)
    lathe("bronze", [(.12, z - .30), (.36, z - .30), (.42, z - .22), (.42, z + .22), (.36, z + .30), (.12, z + .30)], sides=(24, 12, 6)[level])
    rod(IRON, (0, 0, z - .38), (0, 0, -.1), .10, sides=(12, 6, 4)[level], edge=0)
    if level < 2:
        for t in (0, 2 * pi / 3, 4 * pi / 3 - .6):
            x, y = (r - .17) * math.cos(t), (r - .17) * math.sin(t)
            if level == 0:
                links(level, (x, y, z + .2), (x, y, -.1), .15, .014)
            else:
                rod(IRON, (x, y, z + .2), (x, y, -.1), .02, sides=3, edge=0)
        if level == 0:                      # clamps and the next felloe, tied on
            with placed((0, 0, z - .16), turned(0, 0, 2 * pi * 8.6 / n)):
                plate(OAK, [(r * math.cos(t), r * math.sin(t)) for t in (0, .13, .26, .39)] + [((r - .34) * math.cos(t), (r - .34) * math.sin(t)) for t in (.39, .26, .13, 0)], .12, edge=.012)
                for t in (.08, .31):
                    beam("rope", ((r - .17) * math.cos(t), (r - .17) * math.sin(t), 0), ((r - .17) * math.cos(t), (r - .17) * math.sin(t), 2.05), .022, edge=0)


@piece(tris=(3400, 600, 60, 12))
def clock_case(level):
    """Cover in the workshop, 3 x 0.8 x 1.2: strapped cases of finished works; the lids are pale with wear."""
    if level == 3:
        return block(DARK, (-1.5, -.4, 0), (1.5, .4, 1.2), leave="d")
    if level == 2:
        for x in (-1.5, .02):
            block(DARK, (x, -.39, 0), (x + 1.48, .39, 1.11), leave="du")
            block(OAK, (x, -.42, 1.11), (x + 1.48, .42, 1.19))
        return
    for x, wide in ((-.76, 1.46), (.76, 1.46)):
        block(DARK, (x - wide / 2 + .04, -.34, .08), (x + wide / 2 - .04, .34, 1.1), leave="d")
        n = (3, 1, 1)[level]
        for s in (-1, 1):
            for k in range(n):
                bx(level, DARK, (wide, .05, .9 / n - .012), (x, s * .37, .16 + .9 * (k + .5) / n), edge=.01, grain=0)
            for e in (-1, 1) if level < 2 else ():
                bx(level, OAK, (.16, .06, .96), (x + e * (wide / 2 - .10), s * .40, .62), edge=.01)
                bx(level, IRON, (.05, .02, 1.02), (x + e * .3, s * .41, .62), edge=0)
        for e in (-1, 1):
            bx(level, DARK, (.05, .72, .9), (x + e * (wide / 2 - .025), 0, .61), edge=.01, grain=1)
        for k in range((4, 1, 1)[level]):
            m = (4, 1, 1)[level]
            bx(level, OAK, (wide + .02, .82 / m - .006, .08), (x, -.41 + .82 * (k + .5) / m, 1.15), edge=.014, grain=0)
        for y in (-.26, .26):
            bx(level, DARK, (wide - .1, .14, .12), (x, y, .06), edge=.01, grain=0)
    if level == 0:
        cog("bronze", .27, 14, .05, (-.76, -.42, .62), X90, 6, 0)
        cog("bronze", .27, 14, .05, (.76, .42, .62), X90, 6, 0)
        for x in (-.46, .46):
            box(IRON, (.05, .86, .012), (x - .3 * (1 if x > 0 else -1) * -1, 0, 1.196), edge=0)


@piece(tris=(3000, 900, 120, 16))
def vat(level):
    """An oak vat in its cradle of posts, 3 x 3 x 2.6, with a copper hat."""
    if level == 3:
        block(DARK, (-1.45, -1.45, 0), (1.45, 1.45, 2.5), leave="d")
        return
    if level == 2:
        lathe(OAK, [(1.46, .2), (1.36, 2.45)], sides=8)
        block(PALE, (-1.5, -1.5, 0), (1.5, 1.5, .26), leave="d")
        block(DARK, (-1.48, -1.48, 2.44), (1.48, 1.48, 2.64))
        for x in (-1.48, 1.22):
            for y in (-1.48, 1.22):
                block(DARK, (x, y, .26), (x + .26, y + .26, 2.44), leave="ud")
        return lathe("copper", [(1.04, 2.6), (.4, 3.04), (.15, 3.3)], sides=6)
    sides = (32, 14, 8)[level]
    block(PALE, (-1.5, -1.5, 0), (1.5, 1.5, .26), leave="d")
    r0, r1, z0, z1 = 1.46, 1.36, .3, 2.45
    if level == 0:
        lathe(DARK, [(r0 - .03, z0), (r1 - .03, z1 - .06), (0, z1 - .06)], sides=32)
        for k in range(sides):                       # single staves with open joints
            a, g = 2 * pi * k / sides, .10 / sides
            b = a + 2 * pi / sides
            p = [((r + o) * math.cos(t), (r + o) * math.sin(t), z) for t in (a + g, (a + b) / 2, b - g) for r, z, o in ((r0, z0, 0), (r1, z1, 0))]
            q = [((r - .05) * math.cos(t), (r - .05) * math.sin(t), z) for t in (a + g, b - g) for r, z in ((r0, z0), (r1, z1))]
            finish(raw(p + q, [(0, 2, 3, 1), (2, 4, 5, 3), (0, 1, 7, 6), (4, 8, 9, 5), (1, 3, 5, 9, 7)]), OAK, edge=0, grain=2)
    else:
        lathe(OAK, [(r0, z0), (r1, z1), (0, z1)], sides=sides)
    for z in (.48, .74, 1.45, 2.0, 2.3) if level < 2 else ():
        r = r0 + (r1 - r0) * (z - z0) / (z1 - z0) + .004
        lathe(IRON, [(r - .02, z - .045), (r + .015, z - .045), (r + .012, z + .045), (r - .02, z + .045)], sides=sides)
    for x in (-1, 1):
        for y in (-1, 1):
            bx(level, DARK, (.27, .27, 2.36), (x * 1.35, y * 1.35, 1.42), edge=.025)
            if level < 2:
                for d in ((0, -y), (-x, 0)):
                    beam(DARK, (x * 1.35 + d[0] * .1, y * 1.35 + d[1] * .1, 2.02), (x * 1.35 + d[0] * .52, y * 1.35 + d[1] * .52, 2.46), .11, edge=.01 if level == 0 else 0, rounds=1)
    for s in (-1, 1):
        bx(level, DARK, (2.98, .2, .2), (0, s * 1.37, 2.56), edge=.02, grain=0)
        bx(level, DARK, (.2, 2.98, .18), (s * 1.37, 0, 2.55), edge=.02, grain=1)
    n = (20, 10, 6)[level]
    lathe("copper", [(1.02, 2.44), (1.04, 2.5), (.98, 2.56), (.72, 2.82), (.36, 3.04), (.18, 3.18), (.15, 3.3)], sides=n)
    if level < 2:
        lathe("copper", [(.15, 3.24), (.23, 3.24), (.23, 3.32), (.15, 3.32)], sides=n)
    if level == 0:                          # tap and gauge towards both sides
        for s in (-1, 1):
            rod("bronze", (.3, s * 1.40, .62), (.3, s * 1.56, .62), .045, sides=10, edge=0)
            rod("bronze", (.3, s * 1.53, .54), (.3, s * 1.53, .74), .022, sides=8, edge=0)
            box("bronze", (.14, .02, .03), (.3, s * 1.53, .75), edge=0)


@piece(tris=(3400, 900, 90, 12))
def vat_pipes(level):
    """Copper from hat to hat over two vats 6 m apart (their middles at x = -3 and 3), with a wheel to shut it, a coil and a
    small lamp. Stands on the vats' hats at z 3.25."""
    r, z = .12, 4.15
    if level == 3:
        return block("copper", (-3, -.1, z - .1), (3, .1, z + .1))
    if level == 2:
        for x in (-3, 3):
            beam("copper", (x, 0, 3.2), (x, 0, z), .22, edge=0)
        beam("copper", (-3.1, 0, z), (3.1, 0, z), .22, edge=0)
        beam("copper", (0, 0, z), (0, 0, z + .85), .2, edge=0)
        return lathe("copper", [(.12, 3.6), (.45, 4.0), (.45, 4.3), (.12, 4.5)], sides=6)
    n = (3, 0, 0)[level]
    line = [(-3, 0, 3.2), (-3, 0, z - .3), (-2.93, 0, z - .11), (-2.72, 0, z), (2.72, 0, z), (2.93, 0, z - .11), (3, 0, z - .3), (3, 0, 3.2)]
    sweep("copper", line, r, round_=n)
    for x, y, zz, turn in ((-3, 0, 3.72, None), (3, 0, 3.72, None), (-1.5, 0, z, Y90), (1.5, 0, z, Y90), (-2.5, 0, z, Y90), (2.5, 0, z, Y90)) if level < 2 else ():
        lathe("bronze", [(r, -.04), (r + .07, -.04), (r + .07, .04), (r, .04)], (x, y, zz), turn, sides=(16, 6)[level])
    sweep("copper", [(0, 0, z), (0, 0, z + .5), (0, 0, z + .9)], .1, round_=n)
    if level < 2:
        lathe("copper", [(.10, -.55), (.16, -.50), (.42, -.34), (.46, -.1), (.46, .12), (.40, .26), (.12, .36)], (0, 0, z), sides=(24, 10)[level])
        with placed((-.85, 0, z)):
            lathe("bronze", [(r, -.12), (.2, -.10), (.2, .10), (r, .12)], turn=Y90, sides=(14, 6)[level])
            rod("bronze", (0, 0, 0), (0, -.42, 0), .035, sides=8, edge=0)
            cog(IRON, .24, 12, .035, (0, -.42, 0), X90, 4, level)
        # The worm that cools what boils.
        turns, m = (5, 3)[level], (12, 5)[level]
        sweep("copper", [(1.05 + .06 + .68 * k / (turns * m), .27 * math.cos(2 * pi * k / m), z + .27 * math.sin(2 * pi * k / m)) for k in range(turns * m + 1)], .034, round_=0 if level else 0)
        for x in (-2.0, 2.0):
            for s in (-.14, .14):
                beam(IRON, (x, s, z), (x, s, 5.0), .025, edge=0)
            beam(IRON, (x, -.15, z - .13), (x, .15, z - .13), .03, edge=0)
        box("amber", (.10, .10, .17), (0, -.75, 3.42), edge=0)
        for a, b in ((-1, -1), (-1, 1), (1, -1), (1, 1)) if level == 0 else ():
            beam(IRON, (a * .07, -.75 + b * .07, 3.31), (a * .07, -.75 + b * .07, 3.54), .014, edge=0)
        box(IRON, (.17, .17, .02), (0, -.75, 3.30), edge=0)
        lathe(IRON, [(.13, 3.53), (.03, 3.63), (.012, 3.66)], (0, -.75, 0), sides=(8, 4)[level])
        rod(IRON, (0, -.75, 3.64), (0, -.75, 5.0), .012, sides=4, edge=0)
    mark("light", (0, -.9, 3.1), glow="amber", watts=320)


@piece(tris=(5200, 900, 100, 14))
def malt_sacks(level):
    """Cover in the brewhouse, 3 x 0.8 x 1.2: sacks of malt on a pallet, boards on top."""
    if level == 3:
        return block("rope", (-1.5, -.4, 0), (1.5, .4, 1.18), leave="d")
    if level == 2:
        for row in range(3):
            pillow("rope", (3.1, .9, .36), (0, 0, .32 + row * .315), level=2)
        block(DARK, (-1.5, -.4, 0), (1.5, .4, .13), leave="d")
        return block(OAK, (-1.45, -.37, 1.15), (1.45, .37, 1.2), leave="d")
    for y in (-.3, 0, .3):
        bx(level, DARK, (3.0, .1, .09), (0, y, .05), edge=.01, grain=0)
    for k in range((9, 1, 1)[level]):
        n = (9, 1, 1)[level]
        bx(level, OAK, (3.0 / n - .04 * (n > 1), .8, .035), (-1.5 + 3.0 * (k + .5) / n, 0, .115), edge=.006, grain=1)
    for row in range(3):
        many = 3 if row % 2 == 0 else 4
        for k in range(many):
            wide = 3.0 / many
            x = -1.5 + wide * (k + .5)
            pillow("rope", (wide + .03, .90 + .03 * dice().random(), .42), (x, .02 * (k % 2) - .01, .32 + row * .315), turned(0, 0, dice().uniform(-.04, .04)), level, .38)
            if level == 0:
                for s in (-1, 1):                   # seams along both ends
                    beam("leather", (x - wide * .34, s * .438, .32 + row * .315), (x + wide * .34, s * .438, .32 + row * .315), .02, edge=0)
    for k in range((2, 1, 1)[level]):
        n = (2, 1, 1)[level]
        bx(level, OAK, (2.9, .74 / n - .02, .045), (0, -.37 + .74 * (k + .5) / n, 1.18), edge=.012, grain=0)


# ------------------------------------------------------------------------------------------------ the cloister

SPRING, CROWN = 2.75, 4.55


@piece(tris=(5200, 1000, 130, 20))
def walk_arch(level):
    """From pillar to pillar, 6 m along x: a wide pointed arch; above the heads an iron tie and half a gear that stands on it."""
    t, half = .28, 2.6
    steps = (9, 5, 2, 1)[level]
    line = pointed(2 * half, 0, steps, .56)
    rise = tip(2 * half, 0, .56)
    line = [(x, SPRING + z / rise * (CROWN - SPRING)) for x, z in line]
    for y, s in ((-t, -1), (t, 1)):
        pierced(WALL, -3, 3, SPRING, TOP, line, y, s)
    reveal(PALE, line, -t, t)
    if level > 2:
        return
    if level == 2:
        plate(PALE, [(1.35 * math.cos(a), 1.35 * math.sin(a)) for a in (pi * k / 6 for k in range(7))] + [(1.1 * math.cos(a), 1.1 * math.sin(a)) for a in (pi * k / 6 for k in range(6, -1, -1))], .16, (0, 0, 3.08), X90, edge=0)
        return
    band = outward(line, .24)
    band = [(line[0][0] - .24, SPRING), *band[1:-1], (line[-1][0] + .24, SPRING)]
    mid = len(line) // 2
    band[mid] = (0, CROWN + .30)
    for s in (-1, 1):
        plate(PALE, band + line[::-1], .11, (0, s * (t + .025), 0), X90, edge=.014 if level == 0 else 0, rounds=1)
    within = outward(line, -.11)
    within = [(line[0][0] + .11, SPRING), *within[1:-1], (line[-1][0] - .11, SPRING)]
    within[mid] = (0, CROWN - .13)
    plate(PALE, line + within[::-1], .24, turn=X90, edge=.012 if level == 0 else 0, rounds=1)       # the inner order
    # The tie, and on it half a gear with its twelve hours, two small wheels in the haunches.
    z, r = 3.08, 1.34
    rod(IRON, (-half - .05, 0, z), (half + .05, 0, z), .035, sides=(8, 4)[level], edge=0)
    teeth = 14 if level == 0 else 9
    outer = [(q * math.cos(a), q * math.sin(a)) for i in range(teeth) for q, f in ((r - .10, .17), (r, .31), (r, .69), (r - .10, .83)) for a in (pi * (i + f) / teeth,)]
    ends = [((r - .10), 0), *outer, (-(r - .10), 0)]
    m = (18, 8)[level]
    ring = [((r - .27) * math.cos(a), (r - .27) * math.sin(a)) for a in (pi - pi * k / m for k in range(m + 1))]
    plate(PALE, ends + ring, .16, (0, 0, z), X90, edge=.01 if level == 0 else 0, rounds=1)
    hub = [(.24 * math.cos(pi * k / 8), .24 * math.sin(pi * k / 8)) for k in range(9)]
    plate(PALE, hub, .2, (0, 0, z), X90, edge=.012 if level == 0 else 0, rounds=1)
    for k in range(1, 6):
        a = pi * k / 6
        beam(PALE, (.2 * math.cos(a), 0, z + .2 * math.sin(a)), ((r - .2) * math.cos(a), 0, z + (r - .2) * math.sin(a)), .075, .11, edge=.01 if level == 0 else 0, rounds=1)
    for s in (-1, 1):
        cog("bronze", .40, 12, .07, (s * 1.68, 0, z + .36), X90, 5, level)
        beam(PALE, (s * 1.66, 0, z + .70), (s * 1.60, 0, z + 1.12), .07, .11, edge=0)


@piece(tris=(4200, 900, 110, 20))
def walk_pillar(level, foot=1.1):
    """A pillar of the walk, 0.8 m square over all: four slender shafts round a core, on the wall (foot 1.1) or the ground."""
    if level == 3:
        return block(PALE, (-.36, -.36, foot), (.36, .36, TOP), leave="du")
    low = foot if foot else .02
    bx(level, PALE, (.80, .80, .16), (0, 0, low - (.07 if foot else 0) + .02), edge=.025)
    base, cap = low + .10, 2.36
    n = (14, 7, 4)[level]
    for x, y in ((-1, -1), (-1, 1), (1, -1), (1, 1)):
        p = (x * .255, y * .255, 0)
        if level == 2:
            lathe(PALE, [(.13, base), (.13, SPRING)], p, turned(0, 0, pi / 4), sides=n)
            continue
        lathe(PALE, [(.145, base), (.145, base + .03), (.142, base + .07), (.118, base + .09), (.122, base + .13), (.130, base + .155), (.105, base + .19), (.105, cap),
                     (.128, cap + .02), (.128, cap + .05), (.108, cap + .07), (.118, cap + .18), (.145, cap + .27)][:: 1 if level == 0 else 3] + [(.145, cap + .27)] * (level == 1), p, sides=n)
        if level == 0:                      # a ring of bronze round the shafts at half height
            z = (base + cap) / 2
            lathe(PALE, [(.105, z - .06), (.132, z - .04), (.132, z + .04), (.105, z + .06)], p, sides=n)
    lathe(PALE, [(.20, base), (.20, SPRING)], turn=turned(0, 0, pi / 4) if level else None, sides=(10, 4, 4)[level])
    bx(level, PALE, (.82, .82, .13), (0, 0, SPRING - .055), edge=.03)
    # The pier above, between two arches, with a thin shaft that carries the roof.
    block(WALL, (-.37, -.37, SPRING), (.37, .37, TOP), leave="du")
    if level < 2:
        for k in range(4):
            with placed(turn=turned(0, 0, k * pi / 2)):
                rod(PALE, (0, -.39, SPRING), (0, -.39, 4.6), .075, sides=(10, 5)[level], edge=0)
                bx(level, PALE, (.24, .16, .14), (0, -.43, 4.66), edge=.03)


@piece(tris=(420, 120, 24, 10))
def garden_wall(level, long=4.0):
    """The wall round the garden, 1.1 m high: plain below, with a broad pale top that shows it can be jumped."""
    w = long / 2
    block(WALL, (-w, -.25, 0), (w, .25, .985), leave="d" + "u" * (level == 3))
    if level == 3:
        return face(PALE, (-w, -.3, 1.0), (w, -.3, 1.0), (w, .3, 1.0), (-w, .3, 1.0))
    n = (4, 1, 1)[level]
    for k in range(n):
        bx(level, PALE, (long / n - .006, .74, .14), (-w + long * (k + .5) / n, 0, 1.03), edge=.03)
    if level < 2:
        for s in (0, pi):
            with placed(turn=turned(0, 0, s)):
                mould(PALE, [(-.33, 0), (-.33, .2), (-.25, .29)], -w, w)


@piece(tris=(1500, 300, 40, 8))
def walk_roof(level, long=4.0):
    """One bay of the roofs round the cloister, x along the ridge, the walls' faces at y = +-8.15."""
    w, h, top = long / 2, WIDE / 2, 9.4
    for turn in (0, pi):
        with placed(turn=turned(0, 0, turn)):
            slope(level, (-w, -h, TOP + .06), (w, -h, TOP + .06), (w, 0, top), (-w, 0, top))
            cornice(level, -w, w, y=-(h - EAVE))
            if level < 2:
                n = (16, 4)[level]
                up = math.atan2(top - TOP - .06, h)
                for k in range(n):
                    box("slate", (long / n - .012, .42, .035), (-w + long * (k + .5) / n, -h + .15, TOP + .06 + .15 * math.tan(up) + .045 + (k * 7 % 3) * .004), turned(up), edge=0)
    ridge(level, -w, w, top)


@piece(tris=(6000, 1000, 60, 12))
def walk_corner(level):
    """Where two of those roofs meet; the outer corner is at -x, -y. A square of 17.2 m round 0, 0."""
    h, z, top = WIDE / 2, TOP + .06, 9.4
    slope(level, (-h, -h, z), (h, -h, z), (h, 0, top), (0, 0, top))
    slope(level, (-h, h, z), (-h, -h, z), (0, 0, top), (0, h, top))
    slope(level, (h, h, z), (h, h, z), (0, 0, top), (h, 0, top))
    slope(level, (h, h, z), (h, h, z), (0, h, top), (0, 0, top))
    if level > 2:
        return
    face_ = h - EAVE
    cornice(level, -h + .1, h, y=-face_)
    with placed(turn=turned(0, 0, -pi / 2)):
        cornice(level, -h, h - .1, y=-face_)
    if level == 2:
        return
    up, n = math.atan2(top - z, h), (68, 12)[level]
    for turn in (0, -pi / 2):
        with placed(turn=turned(0, 0, turn)):
            for k in range(n):
                x = -h + WIDE * (k + .5) / n
                box("slate", (WIDE / n - .012, .42, .035), (x, -h + .15, z + .15 * math.tan(up) + .045 + (k * 7 % 3) * .004), turned(up), edge=0)
    beam("slate", (-h, -h, z + .1), (0, 0, top + .06), .3, .14, edge=0)
    with placed((h / 2, 0, 0)):
        ridge(level, -h / 2, h / 2, top)
    with placed((0, h / 2, 0), turned(0, 0, pi / 2)):
        ridge(level, -h / 2, h / 2, top)
    lathe(PALE, [(.34, top - .3), (.34, top + .22), (.24, top + .3), (.10, top + .75), (0, top + .75)], sides=(12, 6)[level])
    cog("bronze", .42, 12, .08, (0, 0, top + 1.15), turned(0, 0, pi / 4) @ X90, 6, level)


@piece(tris=(5200, 1300, 110, 14))
def fountain(level):
    """5 x 5 x 0.9 m: a round basin in a square kerb. It ran by the clock; now it is dry, and its floor shows the hours."""
    h, r = 2.5, 2.08
    if level == 3:
        return block(PALE, (-h, -h, 0), (h, h, .88), leave="d")
    block(WALL, (-h + .08, -h + .08, 0), (h - .08, h - .08, .76), leave="du")
    for k in range(4):
        with placed(turn=turned(0, 0, k * pi / 2)):
            strip(PALE, [(-h - .02, 0), (-h - .02, .16), (-h + .08, .25)], -h - .02, h + .02, ends=False)
            if level < 2:
                for x in (-1.6, -.53, .53, 1.6):
                    pointed_frame(PALE, .72, .10, .09, .07, (x, -h + .06, .16), X90, steps=(4, 2)[level], edge=0)
                bx(level, PALE, (.42, .42, .55), (-h + .20, -h + .20, .48), edge=.02)
    n = (48, 20, 8)[level]
    plate(PALE, [(-h - .04, -h - .04), (h + .04, -h - .04), (h + .04, h + .04), (-h - .04, h + .04)], .13, (0, 0, .835), holes=[circle(r, n)], edge=.025 if level == 0 else 0, rounds=1)
    lathe("slate", [(r + .02, .79), (0, .785)], sides=n)
    if level < 2:
        for k in range(12):
            a = k * pi / 6
            deep = .5 if k % 3 == 0 else .26
            box("bronze", (deep, .09, .03), (math.cos(a) * (r - .12 - deep / 2), math.sin(a) * (r - .12 - deep / 2), .80), turned(0, 0, a), edge=0)
        for q in (r - .06, 1.42):
            tube("bronze", (0, 0, .785), (0, 0, .815), q, q - .05, sides=n, edge=0)
        if level == 0:
            for k in range(4):
                a = pi / 4 + k * pi / 2
                cog(PALE, .34, 12, .05, (math.cos(a) * 2.78, math.sin(a) * 2.78, .905), None, 6, 0)


@piece(tris=(5000, 1500, 150, 16))
def fountain_works(level):
    """The clockwork over the fountain, 0.7 m thick at its foot; z 0 is the ground, it begins on the basin's floor."""
    if level == 3:
        return lathe(PALE, [(.3, .8), (.3, 2.6), (.8, 2.9), (0, 4.6)], sides=4)
    if level == 2:
        lathe(PALE, [(.40, .78), (.2, 1.2), (.16, 2.5), (.88, 2.9), (0, 2.9)], sides=7)
        for z, q in ((1.86, .36), (2.40, .36)):
            lathe("bronze", [(q, z - .04), (q, z + .04), (0, z + .04)], sides=8)
        lathe("bronze", [(.12, 2.9), (.12, 3.6), (.36, 3.62), (.36, 4.24), (.05, 4.6), (0, 5.1)], turn=turned(0, 0, pi / 4), sides=4)
        return
    n = (24, 10, 6)[level]
    lathe(PALE, [(.40, .78), (.40, .95), (.32, 1.04), (.24, 1.10), (.20, 1.25), (.20, 1.55), (.27, 1.62), (.27, 1.70), (.12, 1.74), (.12, 2.3)], sides=8 if level < 2 else 5)
    lathe(PALE, [(.12, 2.52), (.20, 2.55), (.46, 2.68), (.86, 2.88), (.90, 2.96), (.86, 3.0), (.60, 2.90), (0, 2.84)], sides=n)
    lathe("bronze", [(.10, 2.84), (.16, 2.95), (.10, 3.05), (.10, 3.5), (.24, 3.58), (.24, 3.62), (0, 3.62)], sides=n)
    lathe("bronze", [(.36, 4.24), (.30, 4.34), (.12, 4.46), (.05, 4.62), (.08, 4.70), (.03, 4.78), (.015, 5.1), (0, 5.1)], sides=n)
    if level == 2:
        return box("bronze", (.6, .6, .66), (0, 0, 3.92), edge=0)
    cog("bronze", .36, 18, .09, (0, 0, 1.86), None, 5, level)
    cog("bronze", .27, 13, .09, (0, 0, 2.06), None, 4, level)
    cog("bronze", .36, 18, .09, (0, 0, 2.40), None, 5, level)
    bx(level, "bronze", (.5, .5, .6), (0, 0, 3.93), edge=.03)
    for k in range(4):                       # four faces, and all of them stand at seven minutes to twelve
        with placed(turn=turned(0, 0, k * pi / 2)):
            lathe("lime", [(.21, 0), (0, .012)], (0, -.252, 3.93), X90, sides=n)
            tube("bronze", (0, -.25, 3.93), (0, -.285, 3.93), .25, .20, sides=n, edge=0)
            if level == 0:
                for q in range(12):
                    a = q * pi / 6
                    box(IRON, (.035, .008, .012), (.17 * math.cos(a), -.266, 3.93 + .17 * math.sin(a)), turned(0, -a), edge=0)
                for long, a in ((.17, pi / 2 + 7 * pi / 30), (.11, pi / 2 + 7 * pi / 360)):
                    beam(IRON, (0, -.272, 3.93), (long * math.cos(a), -.272, 3.93 + long * math.sin(a)), .016, .006, edge=0)
            lathe("bronze", [(0, 0), (.035, .0), (.03, .16), (.045, .2), (0, .2)], (0, -.80, 2.94), turned(1.9), sides=(10, 4)[level])


@piece(tris=(5200, 900, 90, 12))
def herb_bed(level):
    """Cover in the garden, 4 x 1 x 1.2: a raised bed of stone; what grew there has dried."""
    block(WALL, (-1.94, -.44, 0), (1.94, .44, 1.04), leave="d")
    if level == 3:
        return face(PALE, (-2, -.5, 1.12), (2, -.5, 1.12), (2, .5, 1.12), (-2, .5, 1.12))
    for s in (-1, 1):
        for k in range((4, 1, 1)[level]):
            n = (4, 1, 1)[level]
            bx(level, PALE, (4.04 / n - .006, .24, .14), (-2.02 + 4.04 * (k + .5) / n, s * .41, 1.11), edge=.03)
        bx(level, PALE, (.24, .60, .14), (s * 1.90, 0, 1.11), edge=.03)
    if level == 2:
        return
    for x in (-1.9, -.64, .64, 1.9):
        for s in (-1, 1):
            bx(level, PALE, (.26, .12, .94), (x, s * .46, .52), edge=.02)
    for s in (-1, 1):
        bx(level, PALE, (4.04, .12, .2), (0, s * .47, .10), edge=.02)
        bx(level, PALE, (.12, .9, .2), (s * 1.96, 0, .10), edge=.02)
    pillow("rubble", (3.6, .62, .22), (0, 0, 1.06), level=level, square=.2)
    for k in range((46, 10)[level]):              # tufts of dry stalks
        x, y = dice().uniform(-1.65, 1.65), dice().uniform(-.24, .24)
        for q in range((4, 1)[level]):
            lean = V((dice().uniform(-.11, .11), dice().uniform(-.09, .09), dice().uniform(.10, .19)))
            p = V((x, y, 1.13))
            side = V((lean.y, -lean.x, 0)).normalized() * (.012 if level == 0 else .04)
            finish(raw([p - side, p + side, p + lean + side * .3, p + lean - side * .3], [(0, 1, 2, 3), (3, 2, 1, 0)]), "thatch", edge=0)


@piece(tris=(2600, 600, 60, 14))
def mason_stack(level):
    """Cover in the garden, 4 x 1 x 1.2: stones of the upper storey, half a gear of a rose window among them, stacked for a
    mason who never came."""
    if level == 3:
        return block(PALE, (-2, -.5, 0), (2, .5, 1.18), leave="d")
    if level == 2:
        for z0, z1, d in ((0, .43, .50), (.44, .79, .48), (.80, 1.2, .46)):
            block(PALE, (-1.99, -d, z0), (1.99, d, z1), leave="d")
        return
    rows = ((.0, .44, (1.05, .8, 1.2, .95)), (.44, .80, (.8, 1.25, .9, 1.05)), (.80, 1.20, (1.3, .75, 1.1, .85)))
    for q, (z0, z1, longs) in enumerate(rows):
        x, scale = -2.0, 4.0 / sum(longs)
        for k, long in enumerate(longs):
            long *= scale
            off = dice().uniform(-.03, .03)
            turn = turned(0, 0, dice().uniform(-.025, .025))
            bx(level, PALE if q == 2 or (k + q) % 3 else "rubble", (long - .03, .98 - .03 * q, z1 - z0 - .008), (x + long / 2, off, (z0 + z1) / 2), turn, edge=.035)
            if level == 0 and (k + q) % 2 == 0:           # mouldings show what they once were
                for s in (-1, 1):
                    bx(0, PALE, (long - .12, .07, .08), (x + long / 2, off + s * .49, z1 - .1), turn, edge=.03)
            x += long
    if level < 2:
        for s, x in ((-1, -.9), (1, 1.1)):
            m = (10, 5)[level]
            r = .62
            teeth = [(q * math.cos(a), q * math.sin(a)) for i in range(8) for q, f in ((r - .08, .17), (r, .31), (r, .69), (r - .08, .83)) for a in (pi * (i + f) / 8,)]
            plate(PALE, [(r - .08, 0), *teeth, (-r + .08, 0)] + [((r - .2) * math.cos(a), (r - .2) * math.sin(a)) for a in (pi - pi * k / m for k in range(m + 1))], .13, (x, s * .57, .04), turned(-s * -.10) @ X90 if s < 0 else turned(.10) @ X90, edge=.012 if level == 0 else 0, rounds=1)


@piece(tris=(4000, 1000, 60, 12))
def book_chests(level):
    """Cover in the walks, 3 x 1 x 1.2: two iron-bound chests of the guild's books, their lids pale with wear."""
    if level == 3:
        return block(DARK, (-1.5, -.5, 0), (1.5, .5, 1.18), leave="d")
    if level == 2:
        for x in (-1.48, .04):
            block(DARK, (x, -.48, 0), (x + 1.44, .48, 1.07), leave="du")
            block(OAK, (x, -.52, 1.07), (x + 1.44, .52, 1.17))
        return
    for x in (-.76, .76):
        w = .72
        block(DARK, (x - w + .03, -.45, .1), (x + w - .03, .45, 1.05), leave="d")
        bx(level, DARK, (2 * w + .02, 1.0, .16), (x, 0, .09), edge=.02, grain=0)
        for s in (-1, 1):
            for k in range((3, 1, 1)[level]):
                n = (3, 1, 1)[level]
                bx(level, OAK, (2 * w - .02, .04, .84 / n - .01), (x, s * .46, .18 + .84 * (k + .5) / n), edge=.008, grain=0)
        for k in range((3, 1, 1)[level]):
            n = (3, 1, 1)[level]
            bx(level, OAK, (2 * w + .04, 1.04 / n - .006, .10), (x, -.52 + 1.04 * (k + .5) / n, 1.12), edge=.02, grain=0)
        if level < 2:
            for e in (-.5, 0, .5):
                for s in (-1, 1):
                    bx(1, IRON, (.07, .02, .94), (x + e, s * .485, .60))
                    if level == 0:
                        for z in (.26, .50, .74, .98):
                            box(IRON, (.034, .016, .034), (x + e, s * .497, z), turned(0, pi / 4), edge=0)
                bx(1, IRON, (.07, 1.07, .012), (x + e, 0, 1.174))
            for s in (-1, 1):
                cog("bronze", .15, 10, .03, (x + .25, s * .50, .80), X90, 0, level, hub=.05)
                sweep(IRON, [(x + s * .73, -.18, .70), (x + s * .79, -.15, .62), (x + s * .79, .15, .62), (x + s * .73, .18, .70)], .018, round_=0)
    if level == 0:
        for x, y, turn, stack in ((-1.05, .12, .2, 2), (.55, -.15, -.3, 2), (.98, .2, .9, 1)):
            for k in range(stack):
                with placed((x, y, 1.18 + k * .065), turned(0, 0, turn + k * .35)):
                    bx(0, "leather", (.36, .27, .012), (0, 0, .006), edge=.004)
                    bx(0, "leather", (.36, .27, .012), (0, 0, .058), edge=.004)
                    bx(0, "leather", (.36, .014, .06), (0, -.13, .032), edge=.004)
                    box("lime", (.335, .245, .042), (0, .004, .032), edge=0)


@piece(tris=(3600, 620, 80, 12))
def timber_stack(level):
    """Cover, 4 x 1 x 1.2: squared beams for a scaffold, the worn top ones pale."""
    if level == 3:
        return block(OAK, (-2, -.5, 0), (2, .5, 1.18), leave="d")
    if level == 2:
        for row in range(4):
            block(DARK if row < 3 else OAK, (-2 + .04 * (row % 2), -.5, .03 + row * .305), (2 - .05 * (row % 3), .5, .27 + row * .305), leave="d" if row < 3 else "")
        return
    rows = 4
    for row in range(rows):
        z = .15 + row * .305
        n = (3, 3, 1)[level]
        for k in range(n):
            long = 3.96 - .10 * dice().random()
            bx(level, OAK if row == rows - 1 or (k + row) % 3 == 0 else DARK, (long, 1.0 / n - .015, .245 if row < 3 else .235), (dice().uniform(-.03, .03), -.5 + (k + .5) / n, z), edge=.02, grain=0)
        if row < rows - 1:
            for x in (-1.4, 0, 1.4):
                bx(level, DARK, (.12, .96, .06), (x, 0, z + .15), edge=.008, grain=1)
    if level < 2:
        for x in (-1.0, 1.0):                   # two ropes hold them
            for s in (-1, 1):
                beam("rope", (x, s * .515, .02), (x, s * .515, 1.19), .035, edge=0)
            beam("rope", (x, -.52, 1.195), (x, .52, 1.195), .035, edge=0)


# ------------------------------------------------------------------------------------------------ layouts

def house(place, put, skip=()):
    """Outer and inner walls. Bays of about 4 m with a pilaster at each joint; every gap of the plan gets its opening."""
    corners = set()
    for one in place.things:
        if one["what"] != "wall" or one["kind"] != "wall":
            continue
        outside = "side" in one
        margin = .6 if outside else .5
        if outside:
            corners.add(one["side"])
        size, bay = (4.0, hall_bay) if outside else (3.2, inner_bay)
        x0, y0, x1, y1 = one["at"]
        along = abs(x1 - x0) > abs(y1 - y0)
        turn = {"S": 0, "E": 90, "N": 180, "W": -90}[one["side"]] if outside else (0 if along else 90)
        start, end, still = (x0, x1, y0) if along else (y0, y1, x0)
        point = (lambda s: (s, still, 0)) if along else (lambda s: (still, s, 0))

        def run(a, b):
            n = max(1, round((b - a) / size))
            for k in range(n):
                put(bay, point(a + (b - a) * (k + .5) / n), turn, ((b - a) / n / size, 1, 1))
            for k in range(n + 1) if outside else ():
                s = a + (b - a) * k / n
                if start + 1 < s < end - 1:
                    put(pilaster, point(s), turn)
        at_ = start
        for where, wide, tall, sill in one["gaps"]:
            squeeze = 1.0
            if not outside and wide < 2:                # the narrow doors are the same piece, drawn in a little
                squeeze = wide / 2.0
            run(at_, where - wide / 2 - margin * squeeze)
            if outside:
                tall = {3: 3.4}.get(wide, tall)         # the arch above a man's head is the same for both heights
                put(opening, point(where), turn, wide=float(wide), tall=tall, sill=sill, high=TOP, thick=.8, out=True, margin=margin)
            else:
                put(opening, point(where), turn, (squeeze, 1, 1), wide=max(2.0, wide), tall=2.6 if wide <= 2 else tall, high=TOP, thick=.5, margin=margin)
            at_ = where + wide / 2 + margin * squeeze
        run(at_, end)
    x0, y0, x1, y1 = next(t["room"] for t in place.things if t["what"] == "wall" and t.get("side") == "N")
    for x, y, turn in ((x0 + .4, y0 + .4, 0), (x1 - .4, y0 + .4, 90), (x1 - .4, y1 - .4, 180), (x0 + .4, y1 - .4, -90)):
        put(corner_pier, (x, y, 0), turn)
    return x0, y0, x1, y1


def fill(put, what, x0, y0, x1, y1, nx, ny, base, z=0.0, turn=0, **numbers):
    """Rows of a piece whose size is `base` over a rectangle."""
    a, b = (x1 - x0) / nx, (y1 - y0) / ny
    for i in range(nx):
        for j in range(ny):
            put(what, (x0 + a * (i + .5), y0 + b * (j + .5), z), turn, (a / base[0], b / base[1], 1) if not turn else (b / base[0], a / base[1], 1), **numbers)


def floors(put, x0, y0, x1, y1):
    nx, ny = max(1, round((x1 - x0) / 16)), max(1, round((y1 - y0) / 6.4))
    fill(put, paved, x0, y0, x1, y1, nx, ny, (16, 6.4), long=16.0, wide=6.4)


def ceilings(put, x0, y0, x1, y1, z, bays, span, braces=True, along="x"):
    if along == "x":
        fill(put, beam_ceiling, x0, y0, x1, y1, bays, 1, (4, span), z, span=float(span), braces=braces)
    else:
        fill(put, beam_ceiling, x0, y0, x1, y1, 1, bays, (4, span), z, turn=90, span=float(span), braces=braces)


def hall(place, put, under, rooms, bays, room_bays, gates, lamps=()):
    """What the three halls share: walls, floor, ceilings, roof, gables, lamps."""
    x0, y0, x1, y1 = house(place, put)
    floors(put, x0 + .3, y0 + .3, x1 - .3, y1 - .3)
    ceilings(put, x0 + .8, -4.25, x1 - .8, 4.25, under, bays, 8)
    step = (x1 - x0) / rooms
    for k in range(rooms):
        a = x0 + .8 if k == 0 else x0 + step * k + .25
        b = x1 - .8 if k == rooms - 1 else x0 + step * (k + 1) - .25
        for low, high in ((y0 + .8, -4.75), (4.75, y1 - .8)):
            ceilings(put, a, low, b, high, under, room_bays, 12)
    wide = (y1 - y0 + 2 * EAVE) / (2 * HALF)
    fill(put, hall_roof, x0 + .3, -1, x1 - .3, 1, 12, 1, (4, 2 / wide))
    for x, turn in ((x0 + .4, -90), (x1 - .4, 90)):
        put(hall_gable, (x, 0, 0), turn, (wide, 1, 1))
    for x in (x0, x1):
        put(gear_rose, (x, 0, 13.55), -90 if x < 0 else 90)
    for x in (-18, -10, 10, 18):                                # hatches half way up the long slopes
        for side in (-1, 1):
            y = HALF - 6.4
            put(lucarne, (x, side * y * wide, TOP + .06 + 6.4 * .4), 0 if side < 0 else 180)
    for x, side in gates:
        put(door_gable, (x, side * y1, 0), 0 if side < 0 else 180)
    for kind, _, _, spot in place.spots:
        if kind == "lamp":
            put(hall_lamp, (spot[0] / 1000 - place.x, spot[2] / 1000 - place.z, 2.6))
    for x, y in lamps:
        for side in (-1, 1):
            put(hall_lamp, (x, side * y, 2.6))
    return x0, y0, x1, y1


def covers(place, kind=None):
    for one in place.things:
        if one["what"] == "cover" and kind in (None, one["kind"]):
            yield (*one["at"], 0), 0 if one["long"] > 0 else 90, abs(one["long"])


@dresses("infirmary")
def infirmary(place, put):
    x0, y0, x1, y1 = hall(place, put, 4.2, 4, 12, 3, [(0, -1)], [(x, 9.4) for x in (-18, -6, 6, 18)])
    put(ridge_spire, (0, 0, 17.6))
    for (x, y, _), turn, _ in covers(place, "timber"):
        put(sick_bed, (x, y, 0), 90 if y > 0 else -90)
    for at_, turn, _ in covers(place, "cover"):
        put(medicine_chest, at_, turn)
    for x in (-18, -6, 6, 18):
        for side in (-1, 1):
            if abs(x) == 18 and side > 0:                       # there a window opens
                put(jar_shelf, (x + 3.4 * (1 if x > 0 else -1) * -1, y1 - .8, 0), 0)
            else:
                put(jar_shelf, (x, side * (y1 - .8), 0), 0 if side > 0 else 180)
    for x in (-18, -6, 6, 18):
        for side in (-1, 1):
            put(drying_rack, (x - .2, side * 6.9, 4.2))
    stairheads(place, put)


@dresses("workshop")
def workshop(place, put):
    x0, y0, x1, y1 = hall(place, put, 5.0, 3, 11, 5, [(0, 1)], [(x, 13.4) for x in (-20, -13, -3.5, 3.5, 13, 20)])
    put(hoist_house, (x1, 0, 0), 90)
    for at_, turn, _ in covers(place, "timber"):
        put(work_bench, at_, turn if at_[1] < 0 else 180)
    for at_, turn, _ in covers(place, "cover"):
        put(clock_case, at_, turn)
    step = (x1 - x0) / 3
    for x in (x0 + step, x1 - step):                            # on both sides of the walls between the rooms
        for side in (-1, 1):
            for y in ((7.4, 15.2) if x < 0 else (11.4,)):
                for turn in (90, -90):
                    if x < 0 and (turn > 0) == (y > 10):
                        continue
                    put(wall_gears, (x + (.25 if turn > 0 else -.25), side * y, 0), turn)
    for x in (-8.6, 8.6):
        for side in (-1, 1):
            put(wall_gears, (x, side * 4.25, 0), 0 if side > 0 else 180)
    put(great_frame, (0, 0, 5.0))
    put(great_frame, (step, -15.6, 5.0), 40)


@dresses("brewhouse")
def brewhouse(place, put):
    x0, y0, x1, y1 = hall(place, put, 5.0, 3, 11, 5, [(0, 1)], [(x, 14.4) for x in (-19, -3.5, 14)])
    for x in (-9, 9):
        put(kiln_cowl, (x, 0, 17.4))
    vats = [((a[0] + a[2]) / 2, (a[1] + a[3]) / 2) for a in (t["at"] for t in place.things if t["what"] == "box" and t["kind"] == "timber")]
    for x, y in vats:
        put(vat, (x, y, 0))
    for side in (-1, 1):
        mine = sorted(x for x, y in vats if y * side > 0)
        for a, b in zip(mine[::2], mine[1::2]):
            put(vat_pipes, ((a + b) / 2, side * 10, 0), 0 if side > 0 else 180)
    for at_, turn, _ in covers(place, "cover"):
        put(malt_sacks, at_, turn)
    for x in (-21, -12.5, -5.5, 5.5, 12.5, 21):
        for side in (-1, 1):
            put(drying_rack, (x, side * 6.6, 5.0))


@dresses("cloister")
def cloister(place, put):
    x0, y0, x1, y1 = house(place, put)
    rooms = [t["at"] for t in place.things if t["what"] == "wall" and t["kind"] == "stone"]
    gx, gn, gs = max(a[2] for a in rooms), max(a[3] for a in rooms) + .25, min(a[1] for a in rooms) - .25       # the garden: 24, 17, -13
    # The wall round the garden and its pillars.
    for one in place.things:
        if one["what"] == "wall" and one["kind"] == "stone":
            a0, b0, a1, b1 = one["at"]
            along = a1 - a0 > b1 - b0
            start, end, still = (a0, a1, b0) if along else (b0, b1, a0)
            (where, wide, _, _), = one["gaps"]
            for a, b in ((start, where - wide / 2), (where + wide / 2, end)):
                n = round((b - a) / 4)
                for k in range(n):
                    s = a + (b - a) * (k + .5) / n
                    put(garden_wall, (s, still, 0) if along else (still, s, 0), 0 if along else 90, ((b - a) / n / 4, 1, 1))
    pillars = [t["at"] for t in place.things if t["what"] == "box" and t["kind"] == "pillar"]
    for a in pillars:
        put(walk_pillar, ((a[0] + a[2]) / 2, (a[1] + a[3]) / 2, 0), foot=float(a[4]))
    for y in (gs, gn):
        for x in range(-21, 22, 6):
            put(walk_arch, (x, y, 0))
    for x in (-gx, gx):
        for y in range(-10, 15, 6):
            put(walk_arch, (x, y, 0), 90)
    # Roofs: two long, two short, four corners, all with one ridge height.
    inner = .28 + 0.0
    parts = {"W": (x0, -gx + inner), "E": (gx - inner, x1), "S": (y0, gs + inner), "N": (gn - inner, y1)}
    size = {k: (a - (EAVE), b + (EAVE)) for k, (a, b) in parts.items()}
    for side in "SN":
        a, b = size[side]
        fill(put, walk_roof, size["W"][1], a, size["E"][0], b, 12, 1, (4, WIDE))
    for side in "WE":
        a, b = size[side]
        fill(put, walk_roof, a, size["S"][1], b, size["N"][0], 1, 7, (4, WIDE), turn=90)
    for ns, we, turn in (("S", "W", 0), ("S", "E", 90), ("N", "E", 180), ("N", "W", -90)):
        (a, b), (c, d) = size[we], size[ns]
        sx, sy = (b - a) / WIDE, (d - c) / WIDE
        put(walk_corner, ((a + b) / 2, (c + d) / 2, 0), turn, (sx, sy, 1) if turn in (0, 180) else (sy, sx, 1))
    for x, y, turn in ((0, y0, 0), (x1, 0, 90), (0, y1, 180), (x0, 0, -90)):
        put(door_gable, (x, y, 0), turn, (1.12, 1, 1), rise=.5)
    # Floors and ceilings of the walks and the rooms.
    floors(put, x0 + .3, y0 + .3, -gx + .4, y1 - .3)
    floors(put, gx - .4, y0 + .3, x1 - .3, y1 - .3)
    floors(put, -gx + .4, gn - .4, gx - .4, y1 - .3)
    floors(put, -gx + .4, y0 + .3, gx - .4, gs + .4)
    for a, b in ((x0 + .9, -gx + .3), (gx - .3, x1 - .9)):
        ceilings(put, a, -19.75, b, y1 - .9, TOP, 13, 12, False, "y")
    ceilings(put, -gx + .3, gn - .3, gx - .3, y1 - .9, TOP, 12, 12, False)
    fill(put, beam_ceiling, -gx + .3, -19.75, gx - .3, gs + .3, 4, 2, (4, 12), TOP, turn=90, span=12.0, braces=False)
    for a, b, n in ((x0 + .9, -22.25, 4), (-21.75, -5.25, 4), (-4.75, 4.75, 2), (5.25, 21.75, 4), (22.25, x1 - .9, 4)):
        ceilings(put, a, y0 + .9, b, -20.25, TOP, n, 12, False)
    # In the garden: paths from the four gates to the fountain, beds and stones.
    f = next(t["at"] for t in place.things if t["what"] == "box" and t["kind"] == "stone")
    fx, fy = (f[0] + f[2]) / 2, (f[1] + f[3]) / 2
    put(fountain, (fx, fy, 0))
    # fountain_works is left out: it needs a pillar box above the jumpable fountain from the world plan.
    for a, b in ((gs, f[1]), (f[3], gn)):
        put(paved, (0, (a + b) / 2, -.01), 90, ((b - a) / 12.8, 1, 1), long=12.8, wide=3.2)
    for a, b in ((-gx, f[0]), (f[2], gx)):
        for k in (0, 1):
            put(paved, (a + (b - a) * (k + .5) / 2, fy, -.01), 0, ((b - a) / 25.6, 1, 1), long=12.8, wide=3.2)
    for k, (at_, turn, long) in enumerate(covers(place, "cover")):
        put(herb_bed if k in (0, 1) else mason_stack, at_, turn)
    for at_, turn, long in covers(place, "timber"):
        put(timber_stack if long == 4 else book_chests, at_, turn)
    for y in range(-11, 30, 8):                                 # a carved wheel on the wall of the walk, bay after bay
        if y not in (-3, 5):
            put(gear_rose, (x0 + .85, y, 3.6), 90, (.56, 1, .56))
            put(gear_rose, (x1 - .85, y, 3.6), -90, (.56, 1, .56))
    for x in (-30, -22, -14, -6, 6, 14, 22, 30):
        put(gear_rose, (x, y1 - .85, 3.6), 0, (.56, 1, .56))
    for x in (-31, -18.5, -9, 9, 18.5, 31):                     # hatches in the roofs towards the garden and outwards
        for y, turn, wide in ((y1 + EAVE, 180, size["N"]), (y0 - EAVE, 0, size["S"])):
            grow = (wide[1] - wide[0]) / WIDE
            put(lucarne, (x, y - math.copysign(3.2 * grow, y), TOP + .06 + 3.2 * 4.34 / 8.6), turn, rise=.5)
    for x, y in ((-31, 0), (31, 0), (-31, 22), (31, 22), (-12, 23), (12, 23), (-12, -16.4), (12, -16.4), (0, -26), (-31, -25), (31, -25)):
        put(hall_lamp, (x, y, 2.75))
