"""Building blocks for the models. Every model is a function that adds shapes to a Model.

Axes while modelling: x = east, y = north, z = up, in metres. Origin = middle of the floor.
The same function runs once per level of detail; `m.lod` is 0 (near) to 3 (horizon), and the shapes
become simpler by themselves. Use `m.near(n)` to leave something out from level n on.
"""
import hashlib
import math

import numpy as np

from .textures import H, PPM, W, layout

STRIP = layout()
SMALL = {0: 0, 1: .03, 2: .6, 3: 0}       # shapes with less visible area (square metres) are left out
SIDES = {0: 1.0, 1: .5, 2: .38, 3: .3}       # share of the sides a round shape keeps

TILED = ("masonry", "brick")                # strips that also repeat upwards
CULL = {0: 0, 1: .001, 2: .07, 3: 0}        # smaller faces are left out

ROOF = {"dig": None, "fire": (.45, .53, .62), "wood": (.42, .60, .36), "store": (.86, .42, .28)}


def vec(*a):
    return np.array(a, float)


def unit(v):
    v = np.asarray(v, float)
    return v / (np.linalg.norm(v) or 1)


def rot(axis, deg):
    a, c, s = unit(axis), math.cos(math.radians(deg)), math.sin(math.radians(deg))
    x, y, z = a
    k = np.array([[0, -z, y], [z, 0, -x], [-y, x, 0]])
    return np.eye(3) + s * k + (1 - c) * k @ k


def _cut(pts, normals, height, level):
    """Splits a polygon at height = level into the part below and the part above."""
    out = ([], []), ([], [])
    for i in range(len(pts)):
        j = (i + 1) % len(pts)
        for k, inside in enumerate((height[i] <= level, height[i] >= level)):
            if inside:
                out[k][0].append(pts[i])
                out[k][1].append(normals[i])
        if (height[i] - level) * (height[j] - level) < 0:
            t = (level - height[i]) / (height[j] - height[i])
            for k in (0, 1):
                out[k][0].append(pts[i] + (pts[j] - pts[i]) * t)
                out[k][1].append(unit(normals[i] + (normals[j] - normals[i]) * t))
    return out


class Node:
    """One moving (or fixed) part. Its shapes are relative to `origin`, the pivot."""

    def __init__(self, name, origin=(0, 0, 0), motion=None):
        self.name, self.origin, self.motion = name, vec(*origin), motion
        self.faces = []         # (points, uvs, normals, colours)

    def triangles(self):
        return sum(len(f[0]) - 2 for f in self.faces)


class Model:
    def __init__(self, id, lod, fine=1.0):
        self.id, self.lod = id, lod
        self.small, self.cull = SMALL[lod] * fine, CULL[lod] * fine     # fine < 1: for small pieces
        self.nodes = [Node("body")]
        self.points = {}        # empty nodes: ports, slots, smoke, fire
        self.soots = []         # (middle, reach, strength): blackened by smoke
        self._node, self._stack, self._count = self.nodes[0], [], 0
        self.mat, self.off = np.eye(3), np.zeros(3)

    # --- where shapes go -------------------------------------------------------------------------
    def near(self, n):
        return self.lod < n

    def part(self, name, origin, last_lod=1, **motion):
        """Shapes inside `with` belong to a moving part and are placed relative to its pivot.
        Beyond `last_lod` the part stands still and joins the body."""
        moving = self.lod <= last_lod
        assert not (moving and self._stack and (np.any(self.off) or np.any(self.mat != np.eye(3)))), \
            f"{self.id}: moving part {name} inside at(): its place would be lost"
        node = Node(name, origin, motion) if moving else self._node
        if moving:
            self.nodes.append(node)
        return _Scope(self, node, np.eye(3), np.zeros(3) if moving else vec(*origin), reset=moving)

    def at(self, pos=(0, 0, 0), axis=(0, 0, 1), deg=0):
        return _Scope(self, self._node, rot(axis, deg), vec(*pos))

    def point(self, name, pos, facing=(0, 0, 1), **extras):
        self.points[name] = (vec(*pos), unit(facing), extras)

    def way(self, into, out, way_in=1, way_out=1):
        """The way goods take: from the port to the place where they change, and from there to the other port.
        A point is (x, y, z) or (x, y, z, extras). The last of `into` and the first of `out` are out of sight."""
        for word, number, points in (("in", way_in, into), ("out", way_out, out)):
            for i, p in enumerate(points):
                self.point(f"way_{word}_{number}_{i + 1}", p[:3], (0, 1, 0), **(p[3] if len(p) > 3 else {}))

    def soot(self, pos, reach, strength=.75):
        self.soots.append((vec(*pos), reach, strength))

    def rand(self):
        """The same number for the same shape, at every run."""
        self._count += 1
        h = hashlib.md5(f"{self.id}:{self._node.name}:{self._count}".encode()).digest()
        return [b / 255 for b in h]

    # --- faces -----------------------------------------------------------------------------------
    def face(self, pts, strip, along, tint=(1, 1, 1), normals=None, shift=None, dark=1.0, centre=False):
        """A flat polygon. `along` = direction in which the strip (the wood grain) runs."""
        pts = np.asarray(pts, float)
        n = np.zeros(3)
        for i in range(len(pts)):
            n += np.cross(pts[i] - pts[0], pts[(i + 1) % len(pts)] - pts[0])
        if np.linalg.norm(n) < 1e-10 or np.linalg.norm(n) / 2 < self.cull:
            return
        n = unit(n)
        u = np.asarray(along, float) - n * np.dot(along, n)
        if np.linalg.norm(u) < 1e-6:
            u = np.cross(n, (0, 0, 1) if abs(n[2]) < .9 else (0, 1, 0))
        u = unit(u)
        v = np.cross(n, u)
        if v[2] < -.01 and strip in ("masonry", "brick", "shingle", "thatch"):
            u, v = -u, -v
        a, b = pts @ u, pts @ v
        top, height = STRIP[strip]
        room, span = (height - 8) / PPM, np.ptp(b)
        scale = min(1, room / span) if span else 1
        r = shift if shift is not None else (0, 0)
        tile = height / PPM
        if strip in TILED and not centre and (span <= 6 * tile) and self.near(2):
            row = math.floor(b.min() / tile + 1e-4)
            if b.max() > (row + 1) * tile + .02:
                nn = np.repeat(n[None], len(pts), 0) if normals is None else np.asarray(normals, float)
                low, high = _cut(pts, nn, b, (row + 1) * tile)
                for p, q in (low, high):
                    if len(p) > 2:
                        self.face(p, strip, along, tint, q, shift, dark)
                return
        if centre:              # cut end of a beam: middle of one ring pattern
            a, b = a - (a.max() + a.min()) / 2, b - (b.max() + b.min()) / 2
            k = min(1, .11 / max(np.abs(a).max(), np.abs(b).max()))
            uu = (64 + 128 * int(r[0] * 16)) / W + a * k * PPM / W
            vv = top + height / 2 - b * k * PPM
        else:
            if strip in TILED and self.near(2):
                scale = 1
            uu = a * scale * PPM / W + r[0]
            if strip in TILED and self.near(2):
                vv = top + height - np.clip((b - row * tile) * PPM, 3, height - 3)
            else:
                free = (room - span * scale) * r[1]
                vv = top + height - 4 - ((b - b.min()) * scale + free) * PPM
        uv = np.stack([uu, 1 - vv / H], -1)
        nn = np.repeat(n[None], len(pts), 0) if normals is None else np.asarray(normals, float)
        col = np.repeat(np.clip(np.asarray(tint, float) * dark, 0, 1)[None], len(pts), 0)
        self._node.faces.append((pts @ self.mat.T + self.off, uv, nn @ self.mat.T, col))

    def _tint(self, tint, vary, r):
        return np.asarray(tint, float) * (1 - vary * r[2]) * (1, 1 - .05 * r[3] * bool(vary), 1 - .08 * r[3] * bool(vary))

    # --- shapes ----------------------------------------------------------------------------------
    def box(self, size, pos=(0, 0, 0), strip="oak", along=None, bevel=None, tint=(1, 1, 1), vary=.36,
            skip="", ends=None, taper=1.0, shift=None):
        """Box around `pos`. Worn edges near by, sharp ones further away. skip: sides that nobody
        sees, from x X y Y z Z (small = minus). taper: size of the top against the bottom."""
        if (strip in ("oak", "oak_dark") and along == "z" and size[2] > 1 and taper == 1 and min(size) > .09):
            size, taper = (size[0] * 1.14, size[1] * 1.14, size[2]), .86         # posts stand on a heavy foot
        big = sorted(size)[1:]
        if big[0] * big[1] < self.small:
            return
        s, p, r = vec(*size) / 2, vec(*pos), self.rand()
        ax = int(np.argmax(size)) if along is None else "xyz".index(along)
        wood = strip in ("oak", "oak_dark", "planks")
        ends = ends or ("endgrain" if wood else strip)
        tint = self._tint(tint, 0 if strip in TILED else vary, r)
        b = (min(.03, min(size) * .2) if bevel is None else bevel * 1.35) if self.lod == 0 else 0
        b = 0 if b < .007 else b            # nobody sees a rounding of a few millimetres

        def corner(sx, sy, sz, main):
            q = vec(sx, sy, sz) * s
            if b:
                for k in range(3):
                    if k != main:
                        q[k] -= b * (sx, sy, sz)[k]
            if taper != 1 and sz > 0:
                q[0] *= taper
                q[1] *= taper
            return q + p
        for k in range(3):
            i, j = (k + 1) % 3, (k + 2) % 3
            for sg in (-1, 1):
                if ("xyz"[k] if sg < 0 else "XYZ"[k]) in skip:
                    continue
                ring = []
                for a, c in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
                    sgn = [0, 0, 0]
                    sgn[k], sgn[i], sgn[j] = sg, a, c
                    ring.append(corner(*sgn, k))
                if sg < 0:
                    ring.reverse()
                g = np.zeros(3)
                g[ax if ax != k else i] = 1
                end = k == ax and (wood or ends != strip)
                self.face(ring, ends if end else strip, g, tint,
                          shift=shift or (r[4 + k] if not end else r[4 + k] * .99, r[7 + k + (sg > 0)]),
                          centre=end and ends == "endgrain")
        if not b:
            return
        light = np.clip(tint * 1.45 + .05, 0, 1.6)           # painted light on the worn edges
        for sx in (-1, 1) if b >= .025 else ():        # corners, only where the gap would be seen
            for sy in (-1, 1):
                for sz in (-1, 1):
                    if any(("xyz"[q] if g < 0 else "XYZ"[q]) in skip for q, g in enumerate((sx, sy, sz))):
                        continue
                    t = [corner(sx, sy, sz, q) for q in range(3)]
                    out = vec(sx, sy, sz)
                    self.face(t if np.dot(np.cross(t[1] - t[0], t[2] - t[0]), out) > 0 else t[::-1], strip, (1, 0, 0), light, shift=(r[4], r[5]))
        for k in range(3):          # the twelve worn edges
            i, j = (k + 1) % 3, (k + 2) % 3
            for a in (-1, 1):
                for c in (-1, 1):
                    if any(("xyz"[q] if sg < 0 else "XYZ"[q]) in skip for q, sg in ((i, a), (j, c))):
                        continue
                    sg = lambda e: [e if q == k else a if q == i else c for q in range(3)]
                    q = [corner(*sg(-1), i), corner(*sg(1), i), corner(*sg(1), j), corner(*sg(-1), j)]
                    ni, nj = np.zeros(3), np.zeros(3)
                    ni[i], nj[j] = a, c
                    nn = [ni, ni, nj, nj]
                    if a * c < 0:
                        q.reverse()
                        nn.reverse()
                    if np.dot(np.cross(q[1] - q[0], q[2] - q[0]), ni + nj) < 0:
                        q.reverse()
                        nn.reverse()
                    g = np.zeros(3)
                    g[k] = 1
                    self.face(q, strip, g, light, normals=nn, shift=(r[4], r[5]))

    def beam(self, a, b, w=.2, h=None, strip="oak", up=(0, 0, 1), **kw):
        """Beam from point a to point b, w wide and h high."""
        a, b = vec(*a), vec(*b)
        x = unit(b - a)
        if strip in ("oak", "oak_dark") and w >= .09:
            w, h = w * 1.1, (h or w) * 1.1
        if abs(np.dot(x, unit(up))) > .98:
            up = (0, 1, 0)
        y = unit(np.cross(up, x))
        z = np.cross(x, y)
        with _Scope(self, self._node, np.stack([x, y, z], 1), (a + b) / 2):
            self.box((np.linalg.norm(b - a), w, h or w), strip=strip, along="x", **kw)

    def lump(self, size, pos=(0, 0, 0), strip="rock", tint=(1, 1, 1), rough=.36, flat=.8, vary=.35):
        """Broken piece of stone, ore or coal: twenty uneven flat faces. size = width."""
        if size * size * flat < self.small:
            return
        t, q = (1 + 5 ** .5) / 2, self.rand() + self.rand()
        v = np.array([(-1, t, 0), (1, t, 0), (-1, -t, 0), (1, -t, 0), (0, -1, t), (0, 1, t), (0, -1, -t), (0, 1, -t),
                      (t, 0, -1), (t, 0, 1), (-t, 0, -1), (-t, 0, 1)]) / math.hypot(1, t)
        v = v / np.abs(v).max(1, keepdims=True) ** .6 * .84             # squarish, as stone breaks
        v = v * (1 - rough + 2 * rough * np.array(q[:12]))[:, None] * (size / 2, size / 2 * (.75 + .5 * q[12]), size / 2 * flat)
        v = v @ rot((q[13] - .5, q[14] - .5, 1), 360 * q[15]).T + vec(*pos)
        c = self._tint(tint, vary, q)
        for i, f in enumerate(((0, 11, 5), (0, 5, 1), (0, 1, 7), (0, 7, 10), (0, 10, 11), (1, 5, 9), (5, 11, 4), (11, 10, 2),
                               (10, 7, 6), (7, 1, 8), (3, 9, 4), (3, 4, 2), (3, 2, 6), (3, 6, 8), (3, 8, 9), (4, 9, 5),
                               (2, 4, 11), (6, 2, 10), (8, 6, 7), (9, 8, 1))):
            self.face([v[k] for k in f], strip, (1, .3, .2), c * (.86 + .28 * q[16 + i % 14]), shift=(q[i % 30], q[(i * 7) % 30]))

    def tube(self, a, b, r, r2=None, sides=12, strip="oak", caps=True, tint=(1, 1, 1), vary=.2,
             around=False, cap=None, inside=False, turn=0):
        """Round bar or cone from a to b. around: the strip runs around instead of along."""
        a, b = vec(*a), vec(*b)
        r2 = r if r2 is None else r2
        if 2 * max(r, r2) * max(np.linalg.norm(b - a), 2 * max(r, r2)) < self.small:
            return
        x = unit(b - a)
        y = unit(np.cross((0, 0, 1) if abs(x[2]) < .9 else (0, 1, 0), x))
        z = np.cross(x, y)
        n, q = max(4, round(sides * SIDES[self.lod])), self.rand()
        tint = self._tint(tint, vary, q)
        ang = [2 * math.pi * i / n + math.radians(turn) for i in range(n)]
        d = [y * math.cos(t) + z * math.sin(t) for t in ang]
        slope = (r - r2) / (np.linalg.norm(b - a) or 1)
        length, width = np.linalg.norm(b - a), 2 * max(r, r2) * math.sin(math.pi / n)
        top, height = STRIP[strip]
        for i in range(n):
            j = (i + 1) % n
            pts = [a + d[i] * r, a + d[j] * r, b + d[j] * r2, b + d[i] * r2]
            nn = [unit(d[i] + x * slope), unit(d[j] + x * slope), unit(d[j] + x * slope), unit(d[i] + x * slope)]
            pts, nn = pts[::-1], nn[::-1]
            # np.cross(d[i]->d[j], x) points outwards or inwards depending on handedness
            if np.dot(np.cross(pts[1] - pts[0], pts[2] - pts[0]) + np.cross(pts[2] - pts[0], pts[3] - pts[0]),
                      d[i] + d[j]) < 0:
                pts, nn = pts[::-1], nn[::-1]
            if inside:
                pts, nn = pts[::-1], [-v for v in nn[::-1]]
            tang = unit(d[j] - d[i])
            if around:
                self.face(pts, strip, tang, tint, normals=nn, shift=(q[4] + i * width * PPM / W, q[5]))
            else:
                self.face(pts, strip, x, tint, normals=nn, shift=(q[4], (q[5] + i * .37) % 1))
        if caps:
            cap = cap or ("endgrain" if strip in ("oak", "oak_dark", "planks") else strip)
            for c, rr, s in ((a, r, -1), (b, r2, 1)):
                if rr < .004 or (caps == "far" and s < 0):
                    continue
                pts = [c + v * rr for v in d]
                if np.dot(np.cross(pts[1] - pts[0], pts[2] - pts[0]), x * s) < 0:
                    pts.reverse()
                self.face(pts, cap, y, tint, shift=(q[6] * .99, q[7]), centre=cap == "endgrain")

    def ring(self, r0, r1, width, sides=16, strip="oak", axis="x", tint=(1, 1, 1), vary=.15, z=0, joints=False):
        """Flat ring (wheel rim, iron tyre) around the pivot; axis = the axle."""
        if 4 * r1 * r1 < self.small:
            return
        n, q = max(6, round(sides * SIDES[self.lod])), self.rand()
        k = "xyz".index(axis)
        i, j = (k + 1) % 3, (k + 2) % 3
        tint = self._tint(tint, vary, q)

        def at(r, t, h):
            v = np.zeros(3)
            v[i], v[j], v[k] = r * math.cos(t), r * math.sin(t), z + h
            return v
        for s in range(n):
            t0, t1 = 2 * math.pi * s / n, 2 * math.pi * (s + 1) / n
            mid = at(1, (t0 + t1) / 2, -z)
            tang = np.zeros(3)
            tang[i], tang[j] = -math.sin((t0 + t1) / 2), math.cos((t0 + t1) / 2)
            c = tint * (1 - .2 * self.rand()[0]) if joints else tint
            sh = (self.rand()[0], q[5])
            h = width / 2
            ax = np.zeros(3)
            ax[k] = 1
            for pts, want in (
                    ([at(r1, t0, -h), at(r1, t1, -h), at(r1, t1, h), at(r1, t0, h)], mid),
                    ([at(r0, t0, -h), at(r0, t1, -h), at(r0, t1, h), at(r0, t0, h)], -mid),
                    ([at(r0, t0, h), at(r0, t1, h), at(r1, t1, h), at(r1, t0, h)], ax),
                    ([at(r0, t0, -h), at(r0, t1, -h), at(r1, t1, -h), at(r1, t0, -h)], -ax)):
                if want is not mid and np.dot(want, mid) < 0 and (r0 < .01 or r1 - r0 < .06):
                    continue
                if np.dot(np.cross(pts[1] - pts[0], pts[2] - pts[0]) + np.cross(pts[2] - pts[0], pts[3] - pts[0]), want) < 0:
                    pts.reverse()
                self.face(pts, strip, tang, c, shift=sh)

    @staticmethod
    def arc(hole, spring, pointed, n):
        """The curve of a doorway from left to right, as (x, z). pointed: the arch of the guild."""
        r = hole / 2
        if not pointed:
            return [(-r * math.cos(math.pi * i / n), spring + r * math.sin(math.pi * i / n)) for i in range(n + 1)]
        half = max(1, n // 2)
        left = [(r - hole * math.cos(math.pi / 3 * i / half), spring + hole * math.sin(math.pi / 3 * i / half))
                for i in range(half + 1)]
        return left + [(-x, z) for x, z in left[-2::-1]]

    def arch(self, width, height, hole, spring, depth, pos=(0, 0, 0), strip="masonry", trim="stone",
             sides=10, back=True, trim_out=.05, pointed=False):
        """Wall in the xz plane with an arched doorway in the middle; outside looks to -y.
        pos = middle of the foot of the outside."""
        q = self.rand()
        r, n = hole / 2, max(2, round(sides * SIDES[self.lod]))
        w = width / 2
        arc = self.arc(hole, spring, pointed, n)
        with self.at(pos):
            for y, flip in ((0, False), (depth, True)):
                if flip and not back:
                    continue

                def flat(poly):
                    pts = [vec(x, y, z) for x, z in poly]
                    self.face(pts[::-1] if flip else pts, strip, (1, 0, 0), shift=(q[4], 0), normals=None)
                flat([(-w, 0), (-r, 0), (-r, spring), (-w, spring)])
                flat([(r, 0), (w, 0), (w, spring), (r, spring)])
                flat([(-w, spring), (-r, spring), (-r, height), (-w, height)])
                flat([(r, spring), (w, spring), (w, height), (r, height)])
                for (x0, z0), (x1, z1) in zip(arc, arc[1:]):
                    top = max(z0, z1) + .35
                    if self.near(1) and top < height - .2:      # one more row of corners, so that soot can fade
                        flat([(x0, z0), (x1, z1), (x1, top), (x0, top)])
                        flat([(x0, top), (x1, top), (x1, height), (x0, height)])
                        continue
                    flat([(x0, z0), (x1, z1), (x1, height), (x0, height)])
            path = [(-r, 0)] + arc + [(r, 0)]
            for (x0, z0), (x1, z1) in zip(path, path[1:]):      # inside of the doorway
                self.face([vec(x0, 0, z0), vec(x0, depth, z0), vec(x1, depth, z1), vec(x1, 0, z1)],
                          trim, (0, 1, 0), shift=(q[5], q[6]), dark=.7)
            if self.near(1):
                self.voussoirs(hole, spring, trim_out, pointed)

    def voussoirs(self, hole, spring, out=.05, pointed=False, count=9, thick=.2, front=0):
        """Wedge stones around an arch, sticking `out` from the wall, plus a keystone."""
        fine = 40
        inner = self.arc(hole - .03, spring, pointed, fine)
        outer = self.arc(hole + 2 * thick, spring, pointed, fine)
        for i in range(count):
            a0, a1 = (i + .04) / count, (i + .96) / count
            key = i == count // 2
            y0 = front - out * (1.7 if key else 1)

            def on(curve, t, grow=0):
                k = t * fine
                j = min(int(k), fine - 1)
                (x0, z0), (x1, z1) = curve[j], curve[j + 1]
                return x0 + (x1 - x0) * (k - j), z0 + (z1 - z0) * (k - j) + grow
            rim = .07 if key else 0
            mids = [on(inner, a0), on(inner, a1), on(outer, a1, rim), on(outer, a0, rim)]
            if key and pointed:                     # the top stone follows the point
                mids = [on(inner, a0), on(inner, .5), on(inner, a1), on(outer, a1, rim), on(outer, .5, rim), on(outer, a0, rim)]
            c = self._tint((.95, .92, .87), .35, q := self.rand())
            n = len(mids)
            near = [vec(x, y0, z) for x, z in mids]
            far = [vec(x, front + .02, z) for x, z in mids]
            self.face(near if n == 4 else near, "stone", (1, 0, 0), c, shift=(q[4], q[5]))
            mid = sum(near) / n
            for k in range(n):
                j = (k + 1) % n
                pts = [near[k], near[j], far[j], far[k]]
                if np.dot(np.cross(pts[1] - pts[0], pts[2] - pts[0]), sum(pts) / 4 - mid) < 0:
                    pts.reverse()
                self.face(pts, "stone", (0, 1, 0), c * .8, shift=(q[4], q[5]))

    def stones(self, count, width, z0, z1, pos=(0, 0, 0), deg=0, keep=None, out=.045):
        """Single stones that stick out of a wall which looks to -y (turned by deg). keep(x, z): may it be here?"""
        if not self.near(1):
            return
        with self.at(pos, (0, 0, 1), deg):
            for _ in range(count):
                q = self.rand()
                w, h = .2 + q[0] * .28, .19
                x = (q[1] - .5) * (width - w)
                z = z0 + .25 * round((z1 - z0) * q[2] / .25) + .125
                if keep and not keep(x, z):
                    continue
                shade = .55 + q[3] * .4
                self.box((w, .1, h), (x, .05 - out * (.3 + .5 * q[4]), z), "stone", along="x", bevel=.022,
                         tint=(shade, shade * .96, shade * .89), vary=0, skip="Y")

    def paving(self, x0, x1, y0, y1, top=.1, size=.62):
        """Uneven paving stones on dark earth."""
        self.box((x1 - x0, y1 - y0, top - .05), ((x0 + x1) / 2, (y0 + y1) / 2, (top - .05) / 2), "rock",
                 tint=(.42, .36, .27), skip="z", bevel=0)
        if not self.near(1):
            return
        rows = max(1, round((y1 - y0) / (size * .8)))
        h = (y1 - y0) / rows
        for r in range(rows):
            x = x0
            while x < x1 - .05:
                q = self.rand()
                w = size * (.75 + q[0] * .8)
                w = x1 - x if x1 - x - w < size * .5 else w
                shade = .50 + q[1] * .38
                g = .022
                with self.at((x + w / 2, y0 + h * (r + .5), 0), (q[2] - .5, q[3] - .5, 0), 1.6 * q[4]):
                    self.box((w - g * 2, h - g * 2, .07), (0, 0, top - .03 + q[5] * .02), "stone", along="x", bevel=0,
                             tint=(shade, shade * .96, shade * .88), vary=0, skip="z", taper=.95)
                x += w

    # --- ready-made parts ------------------------------------------------------------------------
    def quoins(self, x, y, z0, z1, sx, sy, size=.3):
        """Large corner stones, long and short in turn. sx, sy = which way the corner points."""
        if not self.near(1):
            return
        n = max(1, round((z1 - z0) / size))
        h = (z1 - z0) / n
        for i in range(n):
            a, b = (.42, .24) if i % 2 else (.24, .42)
            self.box((a, b, h - .02), (x - sx * (a / 2 - .035), y - sy * (b / 2 - .035), z0 + h * (i + .5)),
                     "stone", along="x", bevel=.025, tint=(.88, .85, .80), vary=.42,
                     skip="zZ" + ("x" if sx > 0 else "X") + ("y" if sy > 0 else "Y"))

    def band(self, size, pos, width=.05, axis="x"):
        """Iron strap around a beam of cross-section size; axis = the direction of the beam."""
        if not self.near(1):
            return
        s = [v * (1.1 if min(size) >= .09 else 1) for v in size]
        s.insert("xyz".index(axis), width)
        self.box([v + (.016 if k != "xyz".index(axis) else 0) for k, v in enumerate(s)], pos, "iron",
                 along="xyz"["xyz".index(axis) - 1], bevel=.004)

    def bolt(self, pos, direction, r=.028):
        if self.near(1):
            p, d = vec(*pos), unit(direction)
            self.tube(p - d * .01, p + d * .022, r, r * .6, 5, "iron", caps="far")

    def gear(self, r, teeth, width=.12, axis="x", peg=.075, face=0, spokes=4, strip="oak", tooth="oak_dark", hub=.13):
        """Wooden cog wheel around the pivot. r = pitch circle, where two wheels touch.
        face = 0: teeth outwards. +1 / -1: teeth on that side (crown wheel)."""
        k = "xyz".index(axis)
        i, j = (k + 1) % 3, (k + 2) % 3
        rim = r - peg * .55 if not face else r + .07
        self.ring(rim - .15, rim, width, max(24, teeth), strip, axis, joints=True)
        if self.near(2):
            self.ring(rim - .02, rim + .009, width * .3, max(24, teeth), "iron", axis, z=width * .28 * (-face or 1))

        def direction(t):
            v = np.zeros(3)
            v[i], v[j] = math.cos(t), math.sin(t)
            return v
        ax = np.zeros(3)
        ax[k] = 1
        for s in range(spokes):
            t = math.pi * s / spokes
            e = direction(t) * (rim - .08)
            self.beam(-e, e, .09, width * .7, strip, up=ax, bevel=.01)
            for sg in (-1, 1) if self.near(1) else ():     # bolted iron where a spoke meets the rim
                with _Scope(self, self._node, np.stack([e / np.linalg.norm(e), np.cross(ax, e / np.linalg.norm(e)), ax], 1),
                            sg * e * (rim - .11) / np.linalg.norm(e)):
                    for f in (-1, 1):
                        self.box((.2, .11, .012), (0, 0, f * (width / 2 + .004)), "iron", bevel=0, along="x",
                                 skip="Z" if f < 0 else "z")
        self.tube(-ax * width * .75, ax * width * .75, hub, sides=10, strip="oak_dark")
        if self.near(1):
            for s in (-1, 1):
                self.ring(hub - .03, hub + .012, .03, 10, "iron", axis, z=s * width * .6)
        if self.lod < 2:
            pitch = 2 * math.pi * r / teeth
            for t in range(teeth):
                a = 2 * math.pi * t / teeth
                d = direction(a)
                tang = np.cross(ax, d)
                if face:
                    c = d * r + ax * face * (width / 2 + peg * .6)
                    m = np.stack([tang, d, ax * face], 1)
                else:
                    c = d * (r + .01)
                    m = np.stack([tang, ax, d], 1)
                if np.linalg.det(m) < 0:
                    m[:, 0] *= -1
                with _Scope(self, self._node, m, c):
                    self.box((pitch * .44, width * .62 if not face else .1, peg * 1.25), strip=tooth, along="z",
                             bevel=0, taper=.78, skip="z")

    def lantern(self, r, bars, length, axis="y"):
        """Lantern pinion: two discs with round bars, the usual small wheel of a mill."""
        k = "xyz".index(axis)
        ax = np.zeros(3)
        ax[k] = 1
        for s in (-1, 1):
            c = ax * s * length / 2
            self.tube(c - ax * .035, c + ax * .035, r + .055, sides=14, strip="oak")
            if self.near(1):
                self.ring(r + .05, r + .064, .03, 14, "iron", axis, z=s * length / 2)
        if self.near(2):
            for b in range(bars):
                a = 2 * math.pi * (b + .5) / bars
                v = np.zeros(3)
                v[(k + 1) % 3], v[(k + 2) % 3] = r * math.cos(a), r * math.sin(a)
                self.tube(v - ax * length / 2, v + ax * length / 2, .028, sides=6, strip="oak_dark", caps=False)

    def bearing(self, pos, axis="x", r=.1, foot=None, strip="oak_dark"):
        """Bronze-lined block that carries a shaft; foot = height of the ground below it."""
        x, y, z = pos
        along = axis == "x"
        for s in (-1, 1):
            size = (.16, .09, .3) if along else (.09, .16, .3)
            off = (0, s * (r + .055), 0) if along else (s * (r + .055), 0, 0)
            self.box(size, vec(*pos) + off, strip, along="z")
        self.box((.17, .34, .1) if along else (.34, .17, .1), (x, y, z - r - .06), strip)
        self.box((.17, .34, .07) if along else (.34, .17, .07), (x, y, z + r + .045), "iron")
        if self.near(1):
            a = np.zeros(3)
            a["xyz".index(axis)] = .1
            self.tube(vec(*pos) - a, vec(*pos) + a, r + .025, sides=10, strip="bronze")
            for s in (-1, 1):
                self.bolt((x, y + s * .13, z + r + .08) if along else (x + s * .13, y, z + r + .08), (0, 0, 1))
        if foot is not None:
            top = z - r - .11
            self.box((.2, .2, top - foot), (x, y, (top + foot) / 2), strip, along="z")
            if self.near(2):
                for s in (-1, 1):
                    d = (0, s * .42, 0) if along else (s * .42, 0, 0)
                    self.beam(vec(x, y, foot + .04) + d, (x, y, foot + min(.6, (top - foot) * .7)), .1, strip=strip, bevel=0)

    def slope(self, length, a, b, kind="fire", course=.27, thick=.04):
        """One side of a roof, laid in separate slates. It runs from x = -length/2 to length/2; a and b are
        (y, z) of its upper and its lower edge."""
        tint = ROOF[kind]
        strip = "thatch" if tint is None else "shingle"
        tint = np.asarray(tint or (1, 1, 1))
        a, b, ex = vec(0, *a), vec(0, *b), vec(1, 0, 0)
        run = np.linalg.norm(b - a)
        down = (b - a) / run
        out = np.cross(ex, down)
        out = out if out[2] > 0 else -out

        sag = min(.17, .03 * length) if self.near(2) else 0            # an old roof hangs in the middle

        def quad(p, want, s=strip, along=ex, **kw):
            p = [v - vec(0, 0, sag * (1 - (2 * v[0] / length) ** 2)) for v in p]
            if np.dot(np.cross(p[1] - p[0], p[2] - p[0]), want) < 0:
                p = p[::-1]
            self.face(p, s, along, **kw)
        rows = max(1, round(run / course)) if self.near(1) else max(1, math.ceil(run / .74)) if self.near(3) else 1
        for r in range(rows):
            top, low = a + down * run * r / rows, a + down * run * (r + 1) / rows
            if not self.near(1):
                q = self.rand()
                quad([top - ex * length / 2, top + ex * length / 2, low + ex * length / 2, low - ex * length / 2], out,
                     tint=tint * (1 - .1 * q[1]), shift=(q[4], 0))
                continue
            x = -length / 2
            last = r == rows - 1
            while x < length / 2 - .01:
                q = self.rand()
                w = .22 + q[0] * .34
                w = length / 2 - x if length / 2 - x - w < .15 else w
                slip = (q[1] - .3) * .07 * (0 if last else 1)          # uneven lower edge
                lift = thick * (1.25 + q[2] * .7)
                shade = 1.08 - .34 * q[3] ** 2 - (.22 if q[4] > .88 else 0)
                c = tint * shade * (1, 1 - .05 * q[5], 1 - .10 * q[5])
                t = top - down * .02 + out * thick * .35
                e = low + down * (.045 * (not last) + slip) + out * lift
                p0, p1 = ex * (x + .004), ex * (x + w - .004)
                sh = (q[6], (r % 3) / 2 if strip == "shingle" else q[7])
                quad([t + p0, t + p1, e + p1, e + p0], out, tint=c, shift=sh)
                under = e - out * thick
                quad([e + p0, e + p1, under + p1, under + p0], down, tint=c * .75, shift=sh)
                if x == -length / 2 or q[8] > .55:
                    quad([t + p0, e + p0, under + p0], -ex, along=down, tint=c * .6)
                if x + w >= length / 2 - .01:
                    quad([t + p1, e + p1, under + p1], ex, along=down, tint=c * .6)
                x += w
        if self.near(1):        # board under the lower edge and boards along both ends
            for x in (-1, 1):
                p = ex * x * (length / 2 - .03) - out * .05
                self.beam(a + p, b + p, .05, .13, "oak_dark", up=out, bevel=0)
            self.beam(b - ex * length / 2 - out * .07 - down * .06, b + ex * length / 2 - out * .07 - down * .06, .05, .12, "oak_dark", bevel=0)
        if self.near(2):                                # boards, seen from below
            k = max(1, math.ceil(run / .7))
            for i in range(k):
                p, q = a + down * run * i / k - out * .02, a + down * run * (i + 1) / k - out * .02
                quad([p - ex * length / 2, p + ex * length / 2, q + ex * length / 2, q - ex * length / 2], -out, "planks",
                     tint=(.62, .56, .5))

    def roof(self, length, span, eaves, ridge, kind="fire", course=.27, thick=.04, pos=(0, 0, 0)):
        """Gable roof with the ridge along x. A chimney simply stands through it."""
        with self.at(pos):
            for side in (-1, 1):
                self.slope(length, (0, ridge), (side * span / 2, eaves), kind, course, thick)
            if self.near(2):
                sag, n = min(.17, .03 * length), 3 if self.near(1) else 2
                xs = [(length + .02) * (i / n - .5) for i in range(n + 1)]
                at = [vec(x, 0, ridge + .07 - sag * (1 - (2 * x / (length + .02)) ** 2)) for x in xs]
                for p, q in zip(at, at[1:]):
                    self.beam(p, q, .2, .09, "oak_dark", bevel=0)

    def signal(self, pos, height=1.1, side=1):
        """Pole with the arm that shows running, waiting or blocked. The arm is drawn level."""
        x, y, z = pos
        if self.near(2):
            self.box((.09, .09, height), (x, y, z + height / 2), "oak_dark", along="z")
            self.tube((x, y, z + height), (x, y, z + height + .1), .05, .01, 6, "iron")
        with self.part("signal_arm", (x, y - .07, z + height - .12), last_lod=2, motion="signal", axis="y",
                       side=side):
            self.box((.56, .035, .09), (side * .22, 0, 0), "oak", along="x")
            if self.near(2):                    # a round disc in the colour of the team
                self.tube((side * .58, -.025, 0), (side * .58, .025, 0), .15, sides=12, strip="cloth", vary=0)
                if self.near(1):
                    self.tube((side * .58, -.035, 0), (side * .58, .035, 0), .05, sides=6, strip="bronze")
            else:
                self.box((.3, .035, .3), (side * .58, 0, 0), "cloth", vary=0)
            if self.near(1):
                self.tube((0, -.03, 0), (0, .05, 0), .05, sides=8, strip="iron")

    def belt_stub(self, x, y0, y1, top=1.0, legs=()):
        """The piece of belt inside a machine, running along y. Same profile as the belt piece."""
        length, mid = abs(y1 - y0), (y0 + y1) / 2
        for s in (-1, 1):
            self.box((.09, length, .24), (x + s * .43, mid, top - .02), "oak", along="y", skip="yY" if self.lod else "")
            for yy in (min(y0, y1) + .14, max(y0, y1) - .14):
                self.band((.09, .24), (x + s * .43, yy, top - .02), axis="y")
        d = 1 if y1 > y0 else -1
        for i in range(max(1, round(length / .5))) if self.near(1) else ():
            yy = min(y0, y1) + (i + .5) * length / max(1, round(length / .5))
            self.tube((x - .42, yy, top - .085), (x + .42, yy, top - .085), .055, sides=8, strip="oak_dark", caps=False)
        with self.part(f"surface_{len(self.nodes)}", (x, mid, top), last_lod=1, motion="scroll", axis="y", sign=d):
            self.surface(.75, length)
        for yy in legs:
            for s in (-1, 1):
                self.box((.12, .12, top - .14), (x + s * .43, yy, (top - .14) / 2), "oak_dark", along="z", skip="zZ")

    def surface(self, width, length, z=0.):
        """Running surface with its top at z; u runs along y so that it can scroll."""
        top, h = STRIP["belt"]
        v0, v1 = 1 - (top + 3) / H, 1 - (top + h - 3) / H
        w, l = width / 2, length / 2
        p = np.array([(-w, -l, z), (w, -l, z), (w, l, z), (-w, l, z)])
        uv = np.array([(0, v0), (0, v1), (length * PPM / W, v1), (length * PPM / W, v0)])
        self._node.faces.append((p @ self.mat.T + self.off, uv, np.repeat(vec(0, 0, 1)[None], 4, 0) @ self.mat.T,
                                 np.ones((4, 3))))


class _Scope:
    def __init__(self, m, node, mat, off, reset=False):
        self.m, self.node = m, node
        self.mat, self.off = (mat, off) if reset else (m.mat @ mat, m.mat @ np.asarray(off, float) + m.off)

    def __enter__(self):
        self.old = self.m._node, self.m.mat, self.m.off
        self.m._node, self.m.mat, self.m.off = self.node, self.mat, self.off
        return self.m

    def __exit__(self, *a):
        self.m._node, self.m.mat, self.m.off = self.old
