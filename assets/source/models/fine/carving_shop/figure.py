"""The figure that is copied: a master of the guild in his hood, a wheel in his hands, in a pointed niche. One sum gives
its shape, for the small master, for the four large ones in the stone, and for the way of feeler and chisels over them.

depth(u, v): how deep the stone is cut at u from the middle line and v above the foot, in metres of the large figure."""
import math

WIDE, SPRING, TIP = .158, .565, .795        # half a niche, where its arch begins, its tip
GROUND = .118                               # depth of its back
R = ((TIP - SPRING) ** 2 + WIDE ** 2) / (2 * WIDE)


def half(v):
    """Half the width of the niche at height v."""
    if v < 0 or v > TIP:
        return 0
    return WIDE if v < SPRING else math.sqrt(max(0, R * R - (v - SPRING) ** 2)) - (R - WIDE)


def egg(u, v, cu, cv, ru, rv, high):
    q = 1 - ((u - cu) / ru) ** 2 - ((v - cv) / rv) ** 2
    return high * math.sqrt(q) if q > 0 else 0


def limb(u, v, a, b, r, high):
    (ax, ay), (bx, by) = a, b
    t = min(1, max(0, ((u - ax) * (bx - ax) + (v - ay) * (by - ay)) / ((bx - ax) ** 2 + (by - ay) ** 2)))
    d = math.hypot(u - ax - t * (bx - ax), v - ay - t * (by - ay)) / r
    return high * (.55 + .45 * math.sqrt(1 - d * d)) if d < 1 else 0


def bend(points, v):
    for (a, x), (b, y) in zip(points, points[1:]):
        if v <= b:
            t = (v - a) / (b - a)
            t = t * t * (3 - 2 * t)
            return x + (y - x) * t
    return points[-1][1]


ROBE = [(.05, .104), (.10, .096), (.22, .080), (.33, .076), (.42, .088), (.475, .098), (.515, .080), (.545, .045), (.56, 0)]


def raised(u, v):
    """How far the figure stands out of the back of its niche."""
    out = 0
    a = abs(u)
    if .012 < v < .050:
        out = .108 if a < .122 else 0
    if .05 <= v < .56:
        w = bend(ROBE, v)
        if a < w:
            q = math.sqrt(1 - (u / w) ** 2)
            low = 1 - min(1, max(0, (v - .12) / .20))
            fold = math.sin(u / w * 9.5 + .5 * math.sin(v * 9)) * .010 * low + math.sin(u / w * 17 + 1) * .003 * low
            out = max(out, .034 + .052 * q + fold * (.3 + .7 * q))
            if a < .30 * w and v < .30:                        # the robe is open in front, a long strip hangs down
                out = max(out, .092 - .004 * (a > .24 * w))
    s = 1 if u > 0 else -1
    out = max(out, limb(a, v, (.083, .462), (.092, .352), .027, .080), limb(a, v, (.092, .352), (.040, .338), .024, .099))
    out = max(out, limb(a, v, (.090, .345), (.082, .225), .022, .070) - .20 * max(0, .30 - v) * (a > .07))     # wide sleeves
    d = math.hypot(u, v - .372)                                 # the wheel
    if d < .060:
        t = math.atan2(v - .372, u)
        rim = .0555 if math.cos(12 * t) > 0 else .0480
        if d < rim:
            out = max(out, .108 if d > .037 or d < .013 or abs(math.sin(3 * t)) * d < .0052 else .088)
    out = max(out, egg(a, v, .042, .345, .017, .013, .117))     # hands on its rim
    hood = egg(u, v, 0, .606, .061, .078, .080)
    out = max(out, hood, egg(u, v, 0, .525, .070, .040, .088))
    if math.hypot(u / .040, (v - .598) / .054) < 1:             # the face lies in the hood's shade
        out = .058 + egg(u, v, 0, .592, .038, .052, .040) + egg(u, v, 0, .590, .007, .017, .012) + egg(a, v, .016, .614, .015, .005, .007) \
            - egg(a, v, .015, .603, .009, .006, .008) + egg(u, v, 0, .567, .013, .0045, .005)
        beard = egg(u, v, 0, .545, .024, .030, .040)
        out = max(out, .055 + beard) if v < .568 and beard else out
    out = max(out, egg(a, v, .030, .056, .020, .016, .112))     # tips of the shoes
    return out


def depth(u, v, round_=False):
    """round_: nothing falls away under a tool, whose edge is as broad as a finger: for the way of the chisels."""
    if round_:
        k = .009
        return min(_depth(u + a * k, v + b * k) for a, b in ((0, 0), (1, 0), (-1, 0), (0, 1), (0, -1)))
    return _depth(u, v)


def _depth(u, v):
    w = half(v)
    a = abs(u)
    if a >= w:
        return 0
    side = min(1, (w - a) / .010)
    if v < .012:
        side = min(side, v / .012)
    return max(0, (GROUND - raised(u, v)) * 1.0) * side


def skin(size=1.0, across=42, high=104):
    """The niche with its figure: points and faces, u to x, v to z, depth to y. Its rim lies in the plane y 0."""
    points, faces = [], []
    for j in range(high + 1):
        v = TIP * j / high
        w = half(min(v, TIP - .0015))
        for i in range(across + 1):
            t = 2 * i / across - 1
            u = w * (abs(t) ** .92 * (1 if t > 0 else -1))
            points.append((u * size, _depth(u, v) * size, v * size))
    n = across + 1
    for j in range(high):
        for i in range(across):
            faces.append((j * n + i, j * n + i + 1, j * n + n + i + 1, j * n + n + i))
    return points, faces


def outline(steps=12):
    """The rim of a niche, (u, v), from the foot on the left over the tip."""
    left = [(-half(v), v) for v in [0] + [SPRING + (TIP - SPRING) * math.sin(math.pi / 2 * i / steps) for i in range(steps + 1)]]
    return left + [(-u, v) for u, v in reversed(left[:-1])]
