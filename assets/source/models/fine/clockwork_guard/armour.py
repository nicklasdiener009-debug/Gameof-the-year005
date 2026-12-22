"""What the guard's areas share: where its joints lie, and the few shapes its body is made of.

Joints (x east, y north, z up); the guard looks south, so its left is east (side +1)."""
import math

from kit import *

SHOULDER, ELBOW_DOWN, FORE_DOWN = (.212, 0, 1.470), .300, .268
OPEN_UPPER, OPEN_FORE = math.radians(8), math.radians(10)      # how far the arms stand from the body
BEND = math.radians(-62)
HIP, KNEE, ANKLE = (.102, 0, .985), (.114, 0, .555), (.124, 0, .105)
WAIST, NECK, HEAD = 1.115, 1.555, 1.625
KEY = (0, .200, 1.360)


def elbow(side):
    return (side * (SHOULDER[0] + ELBOW_DOWN * math.sin(OPEN_UPPER)), 0, SHOULDER[2] - ELBOW_DOWN * math.cos(OPEN_UPPER))


def fore_turn(side):
    """How a forearm stands: both a little open, the right one raised forward to hold the glaive."""
    return turned(BEND if side < 0 else 0, 0, 0) @ turned(0, -side * OPEN_FORE, 0)


def wrist(side):
    return tuple(V(elbow(side)) + fore_turn(side) @ V((0, 0, -FORE_DOWN)))


GRIP = tuple(V(wrist(-1)) + fore_turn(-1) @ V((0, 0, -.068)) + V((-.014, 0, 0)))       # where the right hand holds the glaive


def mix(stops, s):
    """Straight lines through [(s, value, ...)]."""
    for a, b in zip(stops, stops[1:]):
        if s <= b[0]:
            f = (s - a[0]) / (b[0] - a[0])
            return [p + (q - p) * f for p, q in zip(a[1:], b[1:])]
    return list(stops[-1][1:])


def shell(stops, low, high, a0=-180, a1=180, flutes=0, ridge=.0045, thick=.004, trim=.0038, rows=8, per=6, surface="steel"):
    """A plate round an upright axis. stops: [(s, half width east, half depth north, middle north)] from the bottom (s 0)
    to the top (s 1). low, high: its edges as heights, numbers or f(angle in degrees); angle 0 looks south, 90 east.
    flutes: ridges side by side. trim: radius of the gilded edge."""
    whole = a1 - a0 >= 359
    count = max(10, (flutes or 4) * per, int((a1 - a0) / 7))
    f_low, f_high = (v if callable(v) else (lambda a, v=v: v) for v in (low, high))
    columns = count if whole else count + 1

    def point(i, s, inward):
        a = a0 + (a1 - a0) * i / count
        rx, ry, cy = mix(stops, s)
        extra = ridge * abs(math.sin(math.pi * flutes * i / count)) ** .6 if flutes else 0
        t = math.radians(a)
        z = f_low(a) + (f_high(a) - f_low(a)) * s
        r = extra - inward
        return V(((rx + r) * math.sin(t), cy - (ry + r) * math.cos(t), z))
    points = [point(i, j / rows, d) for d in (0, thick) for i in range(columns) for j in range(rows + 1)]
    n, half = rows + 1, columns * (rows + 1)
    faces = []
    for i in range(count):
        k = (i + 1) % columns
        for j in range(rows):
            faces.append((i * n + j, k * n + j, k * n + j + 1, i * n + j + 1))
            faces.append((half + i * n + j, half + i * n + j + 1, half + k * n + j + 1, half + k * n + j))
        faces.append((i * n, half + i * n, half + k * n, k * n))
        faces.append((i * n + rows, k * n + rows, half + k * n + rows, half + i * n + rows))
    if not whole:
        for i, turn in ((0, False), (columns - 1, True)):
            for j in range(rows):
                f = (i * n + j, i * n + j + 1, half + i * n + j + 1, half + i * n + j)
                faces.append(f[::-1] if turn else f)
    thing = finish(raw(points, faces), surface, None, .0009, rounds=1, sharp=50)
    if trim:
        for s in (0, 1):
            line = [point(i, s, thick / 2) for i in range(columns)]
            sweep("gold", line, trim, closed=whole, round_=-1)
        if not whole:
            for i in (0, count):
                sweep("gold", [point(i, j / rows, thick / 2) for j in range(rows + 1)], trim * .8, round_=-1)
    return thing


def ball(place, r, surface="steel"):
    lathe(surface, [(0, -r)] + [(r * math.cos(t), r * math.sin(t)) for t in (-math.pi / 2 + math.pi * i / 10 for i in range(1, 10))] + [(0, r)], place, sides=20)


def spring(a, b, radius, wire=.0035, turns=9, surface="iron_forged"):
    a, b = V(a), V(b)
    way = (b - a).normalized()
    u = way.orthogonal().normalized()
    v = way.cross(u)
    steps = int(turns * 12)
    sweep(surface, [a.lerp(b, i / steps) + (u * math.cos(2 * math.pi * turns * i / steps) + v * math.sin(2 * math.pi * turns * i / steps)) * radius
                    for i in range(steps + 1)], wire, round_=-1)
    for p, q in ((a, a - way * .012), (b, b + way * .012)):
        rod(surface, p - way * .004, q, radius + wire, sides=12, edge=.001)


def piston(a, b, r=.009):
    """A rod sliding in a sleeve, with a collar and an eye at each end."""
    a, b = V(a), V(b)
    mid = a.lerp(b, .55)
    rod("bronze", a, mid, r, sides=12, edge=.0012)
    rod("steel", mid, b, r * .55, sides=10, edge=0)
    rod("gold", mid - (b - a).normalized() * .008, mid, r * 1.25, sides=12, edge=.001)
    for p in (a, b):
        ball(p, r * 1.15, "iron_forged")


def wheel(place, way, teeth, r, thick=.008, surface="bronze"):
    """A small toothed wheel whose axle points `way`."""
    with placed(place, towards(way)):
        line = [(q * math.cos(a), q * math.sin(a)) for i in range(teeth) for f, q in ((-.34, r - .0045), (-.15, r + .0025), (.15, r + .0025), (.34, r - .0045))
                for a in (2 * math.pi * (i + f) / teeth,)]
        inner = r - .012
        holes = []
        if inner > .016:
            for k in range(6):
                a = math.pi / 3 * k
                holes.append([(q * math.cos(a + t), q * math.sin(a + t)) for q, t in ((.011, .52), (inner * .9, .09), (inner, .26), (inner, .80), (inner * .9, .96))])
        plate(surface, line, thick, holes=holes, edge=0)
        lathe("gold", [(0, -thick), (.008, -thick), (.009, -thick * .7), (.009, thick * .7), (.008, thick), (.004, thick * 1.5), (0, thick * 1.6)], sides=12)


def diamond(place, way, size, surface="gold"):
    """A four-pointed star nailed on a plate."""
    with placed(place, towards(way)):
        plate(surface, [(0, size), (size * .26, size * .26), (size * .7, 0), (size * .26, -size * .26), (0, -size), (-size * .26, -size * .26), (-size * .7, 0), (-size * .26, size * .26)], .003, edge=0)
