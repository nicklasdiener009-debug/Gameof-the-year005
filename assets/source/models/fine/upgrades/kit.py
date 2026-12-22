"""Small shared pieces for the upgrade concepts (nothing moves here). Each machine draws its own upgrades in its own
module, inside its own size: x east, y north (front and goods in at -y), z up.

Tier language: Geared iron, steel, brick; Pumped bronze pipes and valves; Striking brass bells and strikers;
Star gilt (brass), dark blue enamel ("liquid"), star dials and glowing glass ("heart"). The one shared Star
sign is motif(): a gilt eight-point star on a blue disc.
"""
from kit import *

BLUE, GLASS = "liquid", "heart"


def rad(a):
    return math.radians(a)


def ball(surface, p, r, sides=20):
    lathe(surface, [(r * math.sin(pi * i / 10), -r * math.cos(pi * i / 10)) for i in range(11)], p, sides=sides)


def ring(surface, middle, r, wire, turn=None, sides=48):
    sweep(surface, [(r * math.cos(a), r * math.sin(a), 0) for a in (2 * pi * i / sides for i in range(sides))], wire, middle,
          turn, closed=True, round_=2)


def star(surface, middle, r, thick=.03, points=8, inner=.42, turn=X90):
    line = [((r if i % 2 == 0 else r * inner) * math.sin(pi * i / points), (r if i % 2 == 0 else r * inner) * math.cos(pi * i / points))
            for i in range(2 * points)]
    plate(surface, line[::-1], thick, middle, turn, edge=.004)


def motif(x, y, z, r=.22):
    """The shared Star sign, facing -y; its back is at y + .03."""
    plate(BLUE, circle(r, 40), .06, (x, y, z), X90, edge=.008)
    ring("brass", (x, y - .03, z), r, r * .09, X90)
    star("brass", (x, y - .045, z), r * .8, .025)


def pipe(points, r=.06, surface="bronze", flange=True):
    """A pipe along straight runs, with a knuckle at each turn and flanges at the ends."""
    points = [V(p) for p in points]
    for a, b in zip(points, points[1:]):
        rod(surface, a, b, r, sides=16)
    for p in points[1:-1]:
        ball(surface, p, r * 1.25, 14)
    if flange:
        for a, b in ((points[0], points[1]), (points[-1], points[-2])):
            d = (b - a).normalized()
            rod(surface, a, a + d * r * .8, r * 1.55, sides=16)


def valve(p, r=.13, turn=X90):
    """A handwheel; its axle points along the turned z."""
    ring("bronze", p, r, r * .13, turn, 32)
    m = turn if turn is not None else Matrix()
    for i in range(3):
        d = m @ V((math.cos(pi * i / 3) * r, math.sin(pi * i / 3) * r, 0))
        rod("bronze", V(p) - d, V(p) + d, r * .07)
    ball("brass", p, r * .25, 12)
    rod("bronze", p, V(p) - m @ V((0, 0, r * 1.3)), r * .12)


def vessel(x, y, z, r, h, surface="copper", bands="bronze"):
    """A domed drum standing on z."""
    lathe(surface, [(0, 0), (r * .85, 0), (r, r * .2), (r, h - r * .5), (r * .8, h - r * .15), (r * .3, h), (0, h)], (x, y, z), sides=32)
    for q in (.2, .55):
        ring(bands, (x, y, z + h * q), r + .004, .025)


def bell(x, y, z, r, surface="brass"):
    """Hangs with its crown at z."""
    lathe(surface, [(r, -r * 1.7), (r * 1.03, -r * 1.6), (r * .8, -r * 1.35), (r * .62, -r * .7), (r * .55, -r * .3), (r * .35, -r * .12), (0, -r * .1)],
          (x, y, z), sides=28)
    ring("bronze", (x, y, z - r * 1.6), r * 1.02, r * .07)
    rod("iron_forged", (x, y, z - r * .2), (x, y, z), r * .16)
    rod("iron_forged", (x, y, z - r * .2), (x, y, z - r * 1.7), r * .05)
    ball("iron_forged", (x, y, z - r * 1.75), r * .18, 12)


def striker(pivot, head, r=.06):
    """A hammer on an arm, at rest beside its bell."""
    beam("iron_forged", pivot, head, r * .5)
    rod("brass", V(head) - V((0, r, 0)), V(head) + V((0, r, 0)), r, sides=14)
    ball("iron_forged", pivot, r * .8, 12)


def glow(x, y, z, r):
    """A glass globe in a gilt cradle; z is its middle."""
    ball(GLASS, (x, y, z), r, 24)
    ring("brass", (x, y, z), r * 1.02, r * .09)
    ring("brass", (x, y, z), r * 1.02, r * .09, X90)
    lathe("brass", [(0, -r * 1.35), (r * .6, -r * 1.35), (r * .5, -r * .9), (0, -r * .9)], (x, y, z), sides=12, edge=.003)


def wheel(p, r, thick=.07, teeth=None, turn=X90, surface="iron_forged"):
    gear(surface, teeth or max(12, int(r * 40)), 2 * r / (teeth or max(12, int(r * 40))), thick, p, turn, spokes=6, bore=.035)


def plinth(x, y, w, d, h, z=0.0):
    """A brick foot with a stone cap."""
    box("brick_laid", (w, d, h - .08), (x, y, z + (h - .08) / 2), edge=.008)
    box("stone_cut", (w + .07, d + .07, .08), (x, y, z + h - .04), edge=.012)


def chain_line(a, b, surface="iron_forged"):
    chain(surface, a, b, link=.09, wire=.012)


def dial(x, y, z, r):
    """A dial face, blue enamel with gilt marks and one hand, facing -y."""
    plate(BLUE, circle(r, 48), .07, (x, y, z), X90, edge=.008)
    ring("brass", (x, y - .035, z), r, r * .07, X90)
    ring("brass", (x, y - .035, z), r * .62, r * .02, X90)
    for i in range(12):
        a = pi / 6 * i
        rod("brass", (x + math.sin(a) * r * .72, y - .045, z + math.cos(a) * r * .72), (x + math.sin(a) * r * .92, y - .045, z + math.cos(a) * r * .92), r * .03)
    beam("brass", (x, y - .075, z), (x + r * .4, y - .075, z + r * .45), r * .07, .02)
    ball("brass", (x, y - .075, z), r * .09, 12)
