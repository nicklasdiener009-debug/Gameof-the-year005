"""Add-on parts for the four upgrade tiers, set around a machine without touching it (concept: nothing moves here).

1 Geared:   brick piers, a great iron wheel in a steel yoke on each front pier.
2 Pumped:   copper drums on the rear piers, bronze risers, headers and handwheels.
3 Striking: a brass bell-cote over each drum, striped banners on brass arms.
4 Star:     gilt and blue enamel: star dial, orrery on the highest point, glass lanterns on every tall end.

A machine module gives a dict (see build) and the tier; tiers add up. s scales all parts.
"""
from kit import *

BLUE, GLASS = "liquid", "heart"


def ball(surface, place, r, sides=24):
    lathe(surface, [(r * math.sin(pi * i / 10), -r * math.cos(pi * i / 10)) for i in range(11)], place.translation, sides=sides)


def ring(surface, middle, r, wire, turn=None):
    sweep(surface, [(r * math.cos(a), r * math.sin(a), 0) for a in (2 * pi * i / 48 for i in range(48))], wire, middle, turn, closed=True, round_=2)


def cone(surface, place, r, high, sides=8, turn=None):
    lathe(surface, [(0, 0), (r, 0), (r, high * .08), (r * .45, high * .45), (0, high)], place, turn, sides=sides, edge=.004)


def star(surface, middle, r, points=8, thick=.04, inner=.42):
    """A flat star facing south."""
    line = [((r if i % 2 == 0 else r * inner) * math.sin(pi * i / points), (r if i % 2 == 0 else r * inner) * math.cos(pi * i / points)) for i in range(2 * points)]
    plate(surface, line[::-1], thick, middle, X90, edge=.004)


# ---------------------------------------------------------------- 1 Geared

def pier(x, y, high, s):
    w = .34 * s
    box("stone_cut", (w * 1.45, w * 1.45, .3 * s), (x, y, .15 * s), edge=.02)
    box("brick_laid", (w, w, high - .3 * s), (x, y, (high + .3 * s) / 2), edge=.008)
    for z in (high * .36, high * .68):
        box("iron_forged", (w * 1.08, w * 1.08, .07 * s), (x, y, z), edge=.006)
    box("stone_cut", (w * 1.32, w * 1.32, .14 * s), (x, y, high + .07 * s), edge=.02)


def wheel(x, y, high, s):
    """A great wheel in a steel yoke on a front pier. Gives the height of the yoke's top."""
    r = .62 * s
    base = high + .14 * s
    hub = base + r + .17 * s
    top = hub + r + .2 * s
    for side in (-1, 1):
        beam("steel", (x + side * .16 * s, y + .14 * s, base), (x, y + .14 * s, hub), .06 * s)
    beam("steel", (x, y + .14 * s, hub), (x, y + .14 * s, top), .07 * s)
    beam("steel", (x, y + .14 * s, top), (x, y, top), .07 * s)
    rod("steel", (x, y - .09 * s, hub), (x, y + .17 * s, hub), .05 * s)
    gear("iron_forged", 30, 2 * r / 30, .08 * s, (x, y, hub), X90, spokes=6, bore=.05 * s)
    ring("steel", (x, y - .05 * s, hub), r * .55, .018 * s, X90)
    cone("iron_forged", (x, y, top + .03 * s), .07 * s, .28 * s)
    return top + .03 * s


# ---------------------------------------------------------------- 2 Pumped

def handwheel(middle, r, s):
    ring("bronze", middle, r, .022 * s, X90)
    for i in range(3):
        a = pi * i / 3
        d = V((math.cos(a) * r, 0, math.sin(a) * r))
        rod("bronze", V(middle) - d, V(middle) + d, .012 * s)
    ball("brass", at(middle), .045 * s)


def drum(x, y, high, s):
    """A copper pressure drum with a domed head on a rear pier. Gives the height of its top."""
    z, r, h = high + .14 * s, .3 * s, .95 * s
    lathe("copper", [(0, 0), (r * .8, 0), (r, .1 * s), (r, h - .2 * s), (r * .85, h - .06 * s), (r * .4, h), (0, h)], (x, y, z), sides=32)
    for q in (.16, .5, .78):
        ring("bronze", (x, y, z + h * q), r + .005, .025 * s)
    rod("bronze", (x, y - r - .1 * s, z + .42 * s), (x, y - r * .9, z + .42 * s), .045 * s)
    handwheel((x, y - r - .12 * s, z + .42 * s), .17 * s, s)
    return z + h


def main_pipe(a, b, s, valve=True):
    a, b = V(a), V(b)
    rod("bronze", a, b, .075 * s)
    long = (b - a).length
    turn = towards(b - a)
    for i in range(int(long / (1.3 * s)) + 2):
        q = min(1, i * 1.3 * s / long)
        lathe("bronze", [(.074 * s, -.04 * s), (.11 * s, -.04 * s), (.11 * s, .04 * s), (.074 * s, .04 * s)], a.lerp(b, q), turn, sides=24, edge=.004)
    for end in (a, b):
        ball("bronze", at(end), .11 * s)
    if valve:
        m = (a + b) / 2
        ball("brass", at(m), .14 * s)
        rod("bronze", m, m + V((0, 0, .32 * s)), .03 * s)
        ring("bronze", m + V((0, 0, .32 * s)), .17 * s, .022 * s)
        for i in range(2):
            d = V((.17 * s, 0, 0)) if i else V((0, .17 * s, 0))
            rod("bronze", m + V((0, 0, .32 * s)) - d, m + V((0, 0, .32 * s)) + d, .012 * s)


def riser(x, y, side, high, s):
    """A pipe up the outer face of a pier from a foot valve."""
    px = x + side * .26 * s
    rod("bronze", (px, y, .2 * s), (px, y, high - .25 * s), .055 * s)
    rod("bronze", (px, y, high - .25 * s), (x, y, high - .25 * s), .055 * s)
    ball("bronze", at((px, y, high - .25 * s)), .085 * s)
    ball("brass", at((px, y, 1.1 * s)), .11 * s)
    rod("bronze", (px, y - .25 * s, 1.1 * s), (px, y, 1.1 * s), .025 * s)
    handwheel((px, y - .26 * s, 1.1 * s), .14 * s, s)
    ball("bronze", at((px, y, .2 * s)), .1 * s)
    box("stone_cut", (.26 * s, .26 * s, .12 * s), (px, y, .06 * s), edge=.01)


# ---------------------------------------------------------------- 3 Striking

def bell(x, y, z, r):
    """Hangs from z."""
    lathe("bronze", [(r, -r * 1.7), (r * 1.03, -r * 1.6), (r * .8, -r * 1.35), (r * .62, -r * .7), (r * .55, -r * .3), (r * .35, -r * .12), (0, -r * .1),
                     ], (x, y, z), sides=32)
    ring("brass", (x, y, z - r * 1.6), r * 1.02, r * .07)
    rod("brass", (x, y, z - r * .15), (x, y, z), r * .14)
    ball("iron_forged", at((x, y, z - r * 1.75)), r * .2)


def bellcote(x, y, z, s):
    """Four brass posts, a bell, a striker on an arm and a pointed blue cap. Gives the height of the tip."""
    w, h = .27 * s, .82 * s
    box("brass", (w * 2.4, w * 2.4, .09 * s), (x, y, z + .045 * s), edge=.01)
    for a in (-w, w):
        for b in (-w, w):
            rod("brass", (x + a, y + b, z), (x + a, y + b, z + h), .032 * s)
    box("brass", (w * 2.5, w * 2.5, .09 * s), (x, y, z + h), edge=.01)
    bell(x, y, z + h, .2 * s)
    rod("iron_forged", (x + w, y - w, z + .3 * s), (x + .24 * s, y - .05 * s, z + .5 * s), .018 * s)
    box("iron_forged", (.09 * s, .07 * s, .07 * s), (x + .235 * s, y - .05 * s, z + .52 * s), edge=.008)
    cone(BLUE, (x, y, z + h + .04 * s), w * 1.75, .62 * s, 4, turned(0, 0, pi / 4))
    ball("brass", at((x, y, z + h + .68 * s)), .055 * s)
    return z + h + .7 * s


def banner(x, y, side, top, s, cloth="linen"):
    """A long swallow-tailed banner on a brass arm in front of a front pier, reaching to the inside."""
    w, h = .52 * s, 1.75 * s
    yy = y - .28 * s
    rod("brass", (x, y, top), (x, yy, top), .03 * s)
    rod("brass", (x - w * .62, yy, top), (x + w * .62, yy, top), .028 * s)
    for q in (-1, 1):
        ball("brass", at((x + q * w * .62, yy, top)), .05 * s)
    outline = [(-w / 2, 0), (-w / 2, -h), (0, -h * .82), (w / 2, -h), (w / 2, 0)]
    plate(cloth, outline, .016, (x, yy, top - .02), X90, edge=.002)
    for q in (-1, 1):
        box("brass", (.035 * s, .02, h * .97), (x + q * w * .43, yy - .012, top - h * .5), edge=.003)
    star("brass", (x, yy - .016, top - h * .36), .17 * s, 8, .014)


# ---------------------------------------------------------------- 4 Star

def lantern(x, y, z, s):
    """A faceted glowing glass in a gilt cage with a star on top, standing on z."""
    lathe("brass", [(0, 0), (.13 * s, 0), (.13 * s, .05 * s), (.05 * s, .1 * s), (.05 * s, .16 * s), (.15 * s, .2 * s), (0, .2 * s)], (x, y, z), sides=8, edge=.004)
    lathe(GLASS, [(0, .2), (.12, .2), (.17, .36), (.12, .54), (0, .54)] and [(r * s, h * s) for r, h in ((0, .2), (.12, .2), (.17, .36), (.12, .54), (0, .54))], (x, y, z), sides=8)
    for i in range(4):
        a = pi / 4 + pi / 2 * i
        c, d = math.cos(a), math.sin(a)
        sweep("brass", [(x + c * r * s, y + d * r * s, z + h * s) for r, h in ((.13, .19), (.185, .36), (.13, .55))], .016 * s)
    cone("brass", (x, y, z + .53 * s), .17 * s, .34 * s)
    rod("brass", (x, y, z + .8 * s), (x, y, z + 1.0 * s), .012 * s)
    star("brass", (x, y, z + 1.08 * s), .12 * s, 8, .025 * s)


def dial(x, y, z, r, back, hang=None, cross=None):
    """The star dial, facing south, held by two arms that run back to y = back.
    cross: half width of a bar that joins the arms' ends to what stands beside them; hang: z of the beam it hangs from."""
    for q in (-1, 1):
        beam("brass", (x + q * r * .45, y + .02, z), (x + q * r * .45, back, z), .07)
        beam("brass", (x + q * r * .45, y + .02, z - r * .7), (x + q * r * .45, back, z - r * .1), .05)
    if cross:
        beam("brass", (x - cross, back, z), (x + cross, back, z), .09)
    if hang:
        for q in (-1, 1):
            rod("brass", (x + q * r * .3, y, z + r * .9), (x + q * r * .3, y, hang), .035)
    plate(BLUE, circle(r, 64), .08, (x, y, z), X90, edge=.01)
    for q, wire in ((1.0, .065), (.72, .025), (.3, .025)):
        ring("brass", (x, y - .05, z), r * q, r * wire, X90)
    for i in range(12):
        a = pi / 6 * i
        long = 1.42 if i % 3 == 0 else 1.24
        c, d = math.sin(a), math.cos(a)
        line = [(c * r * 1.02 - d * r * .09, d * r * 1.02 + c * r * .09), (c * r * long, d * r * long), (c * r * 1.02 + d * r * .09, d * r * 1.02 - c * r * .09)]
        plate("brass", line, .04, (x, y, z), X90, edge=.004)
        ball("brass", at((x + r * .86 * math.sin(a + pi / 12), y - .06, z + r * .86 * math.cos(a + pi / 12))), r * .035)
    star("brass", (x, y - .065, z), r * .68, 8, .03, .3)
    ball(GLASS, at((x, y - .09, z)), r * .17)
    beam("steel", (x, y - .12, z), (x + r * .42, y - .12, z + r * .46), r * .05, .02)
    ball("brass", at((x + r * .42, y - .12, z + r * .46)), r * .07)


def orrery(x, y, z, s):
    """A gilt orrery on a stem that stands on z."""
    lathe("brass", [(0, -.12), (.2, -.12), (.2, .0), (.09, .1), (0, .1)] and [(r * s, h * s) for r, h in ((0, -.12), (.2, -.12), (.2, 0), (.09, .1), (0, .1))], (x, y, z), sides=12, edge=.006)
    c = V((x, y, z + 1.05 * s))
    rod("brass", (x, y, z), c, .045 * s)
    ball(GLASS, at(c), .24 * s, 32)
    for q, turn, a in ((.45, turned(rad(68), 0, rad(15)), .6), (.66, turned(rad(105), rad(22), 0), 2.5), (.88, turned(rad(12), rad(-10), 0), 4.3)):
        ring("brass", c, q * s, .028 * s, turn)
        p = c + turn @ V((math.cos(a) * q * s, math.sin(a) * q * s, 0))
        ball(BLUE, at(p), .1 * s)
        ring("brass", p, .13 * s, .012 * s, turn)
    ring("brass", c, .88 * s, .02 * s, X90)
    rod("brass", c + V((0, 0, .2 * s)), c + V((0, 0, 1.15 * s)), .022 * s)
    star("brass", c + V((0, 0, 1.25 * s)), .2 * s, 8, .04 * s)


def rad(a):
    return math.radians(a)


# ----------------------------------------------------------------

def build(m, tier):
    """m: x, front, rear (y of the piers), high (their height), s, crown [(x,y,z,s)], dials [(x,y,z,r,back)],
    header (z of the pipes, default under the pier top)."""
    s, high = m.get("s", 1.0), m["high"]
    for side in (-1, 1):
        x = side * m["x"]
        for y in (m["front"], m["rear"]):
            pier(x, y, high, s)
        top = wheel(x, m["front"], high, s)
        rear = high + .14 * s
        if tier >= 2:
            rear = drum(x, m["rear"], high, s)
            z = m.get("header", high - .4 * s)
            main_pipe((x, m["front"] + .2 * s, z), (x, m["rear"] - .2 * s, z), s, m.get("valves", True))
            for y in (m["front"], m["rear"]):
                riser(x, y, side, z + .25 * s, s)
        if tier >= 3:
            rear = bellcote(x, m["rear"], rear, s)
            banner(x, m["front"] - .17 * s, side, high - .12 * s, s, BLUE if tier >= 4 else "linen")
        if tier >= 4:
            lantern(x, m["front"], top + .2 * s, s)
            lantern(x, m["rear"], rear, s)
    if tier >= 2:
        main_pipe((-m["x"], m["rear"], high - .25 * s), (m["x"], m["rear"], high - .25 * s), s, False) if m.get("back", True) else None
    if tier >= 3:
        for x, y, z, r in m.get("bells", []):
            bellcote(x, y, z, r)
    if tier >= 4:
        for c in m["crown"]:
            orrery(*c)
        for d in m["dials"]:
            dial(*d)
