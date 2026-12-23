"""Shingles and slates for the tower and the hood: single pieces in courses, each with its foot standing off the one
below, cut to the outline of the field and round one window."""
from parts.shared import *
from windmill.sizes import coarse


def cover(surface, left, right, low, high, wide=.25, show=.27, thick=.014, window=None, tail="point", lift=.0, seed=1):
    """Covers a field of a flat face, x along the courses, y up the slope, z out. left(y), right(y): its sides.
    window(y): half the width that stays free round x = 0 (0 where there is none)."""
    d = random.Random(seed)
    long, rows = show * 1.22, math.ceil((high - low) / show - .02)
    for k in range(rows):
        y0 = low + k * show
        a0, b0 = left(y0), right(y0)
        n = max(1, round((b0 - a0) / wide))
        w = (b0 - a0) / n
        cuts = [a0 + w * (i + (.5 if k % 2 else 0)) for i in range(n + 1)]
        cuts = [a0] + [c for c in cuts if a0 + .05 < c < b0 - .05] + [b0]
        for i, (a, b) in enumerate(zip(cuts, cuts[1:])):
            e, y1 = y0 + d.uniform(-.006, .006) * (k > 0), min(high, y0 + long)
            f = b - a
            if tail == "point" and f > wide * .6:
                foot = [(a, e + f * .20), (a + f * .28, e), (b - f * .28, e), (b, e + f * .20)]
            elif tail == "round" and f > wide * .6:
                foot = [(a, e + f * .30), (a + f * .15, e + f * .09), (a + f * .5, e), (b - f * .15, e + f * .09), (b, e + f * .30)]
            else:
                foot = [(a, e), (b, e)]
            shape = foot + [(b, y1), (a, y1)]
            bounds = [((left(low), low), (left(high), high), 1), ((right(low), low), (right(high), high), -1)]
            for p, q, s in bounds:
                shape = side_of(shape, p, q, s)
            halves = [shape]
            if window and (window(y0) > 0 or window(y1) > 0):
                w0, w1 = window(y0), window(y1)
                halves = [side_of(shape, (w0, y0), (w1, y1), 1), side_of(shape, (-w0, y0), (-w1, y1), -1)]
            for part in halves:
                part = flat(part) if len(part) > 2 else []
                if len(part) < 3 or area(part) < .0025:
                    continue
                g, t = .0022, thick * d.uniform(.8, 1.15)
                m = sum(x for x, _ in part) / len(part)
                part = [(x + (g if x < m else -g), y) for x, y in part]
                z = lambda y: lift + thick * 1.25 * (1 - (y - y0) / long) + d.uniform(-.0008, .0008)
                c = len(part)
                points = [(x, y, z(y) + t) for x, y in part] + [(x, y, z(y) - .004) for x, y in part]
                faces = [tuple(range(c))] + [(q, q + c, (q + 1) % c + c, (q + 1) % c) for q in range(c) if part[q][1] < y1 - .002 or part[(q + 1) % c][1] < y1 - .002]
                coarse(finish(raw(points, faces), surface, None, 0, grain=1), 2)


def side_of(shape, p, q, s):
    """What of a shape lies right (s = 1) or left (s = -1) of the line from p up to q."""
    out = []
    v = [s * ((x - p[0]) * (q[1] - p[1]) - (y - p[1]) * (q[0] - p[0])) for x, y in shape]
    for i, a in enumerate(shape):
        b, va, vb = shape[(i + 1) % len(shape)], v[i], v[(i + 1) % len(shape)]
        if va >= 0:
            out.append(a)
        if va * vb < 0:
            f = va / (va - vb)
            out.append((a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f))
    return out
