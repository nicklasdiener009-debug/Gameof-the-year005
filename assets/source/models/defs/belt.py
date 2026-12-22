"""One metre of Rope Belt, and the leg that carries it. Belts run along y; the running surface is at z = 0
of the belt piece, so the port height is the top of the belt."""
import math

import numpy as np

from kit.shapes import STRIP, unit, vec
from kit.textures import H, PPM, W



W0, W1, LOW, HIGH = .385, .475, -.14, .10     # a side board: inside, outside, underside, top


# --- shapes along a path: every belt piece has the same cross-section, so the joints always fit ------------

class Path:
    """at(s) = (place, direction to the right, direction of travel) at s metres; u(s) = metres on the texture."""

    def __init__(self, at, length, steps=1, worn=None):
        self.at, self.length, self.steps, self.k = at, length, steps, (worn or length) / length

    def cuts(self, a, b, steps):
        return [a + (b - a) * i / steps for i in range(steps + 1)]


def line(a, b):
    """Straight on from a to b; the cross-section stays upright, also on a slope."""
    a, b = vec(*a), vec(*b)
    t = unit(b - a)
    return Path(lambda s: (a + t * s, unit(np.cross(t, (0, 0, 1))), t), float(np.linalg.norm(b - a)))


def quad(m, pts, normals, strip, us, vs, tint=(1, 1, 1)):
    """One face with its place on the texture strip given in metres (u) and as a share of the strip (v)."""
    top, h = STRIP[strip]
    pts, normals = np.asarray(pts, float), np.asarray(normals, float)
    uv = np.array([(u * PPM / W, 1 - (top + 4 + v * (h - 8)) / H) for u, v in zip(us, vs)])
    if np.dot(np.cross(pts[1] - pts[0], pts[2] - pts[0]) + np.cross(pts[2] - pts[0], pts[-1] - pts[0]), normals.sum(0)) < 0:
        pts, normals, uv = pts[::-1], normals[::-1], uv[::-1]
    col = np.repeat(np.clip(np.asarray(tint, float), 0, 1)[None], len(pts), 0)
    m._node.faces.append((pts @ m.mat.T + m.off, uv, normals @ m.mat.T, col))


def sweep(m, path, profile, strip, a=0., b=None, steps=None, tint=(1, 1, 1), caps=False, skip=(), shift=(0, 0),
          origin=(0, 0, 0), light=(), long=()):
    """Draws a cross-section [(right, up), ...] along the path. skip = edges nobody sees, light = worn edges.
    The cross-section may also be a function of s. long = edges that stay straight from end to end."""
    b = path.length if b is None else b
    cuts = path.cuts(a, b, steps or path.steps)
    frames = [path.at(s) for s in cuts]
    shape = [profile(s) for s in cuts] if callable(profile) else [profile] * len(cuts)
    profile = shape[0]
    mid, o, h = np.mean(profile, 0), vec(*origin), STRIP[strip][1] / PPM

    def spot(f, q):
        return f[0] + f[1] * q[0] + vec(0, 0, q[1]) - o
    n = len(profile)
    for i in range(n):
        if i in skip:
            continue
        p, q = np.array(profile[i]), np.array(profile[(i + 1) % n])
        e = q - p
        out = np.array([e[1], -e[0]])
        out = -out if np.dot(out, (p + q) / 2 - mid) < 0 else out
        span = min(1, np.linalg.norm(e) / h)
        v0 = (1 - span) * ((shift[1] + i * .37) % 1)
        row = list(zip(cuts, frames, shape))
        for (s0, f0, g0), (s1, f1, g1) in [(row[0], row[-1])] if i in long else zip(row, row[1:]):
            j = (i + 1) % n
            nn = []
            for f in (f0, f1):
                w = f[1] * out[0] + vec(0, 0, out[1])
                nn.append(unit(w - f[2] * np.dot(w, f[2])))
            u0, u1 = shift[0] + s0 * path.k, shift[0] + s1 * path.k
            quad(m, [spot(f0, g0[i]), spot(f1, g1[i]), spot(f1, g1[j]), spot(f0, g0[j])], [nn[0], nn[1], nn[1], nn[0]], strip,
                 (u0, u1, u1, u0), (v0, v0, v0 + span, v0 + span), np.asarray(tint) * (1.2 if i in light else 1))
    if caps:
        end = "endgrain" if strip.startswith("oak") else strip
        for f, g, s in ((frames[0], shape[0], -1), (frames[-1], shape[-1], 1)):
            m.face(orient([spot(f, q) for q in g], f[2] * s), end, (0, 0, 1), tint, centre=end == "endgrain")


def orient(pts, want):
    return pts if np.dot(np.cross(pts[1] - pts[0], pts[2] - pts[0]), want) > 0 else pts[::-1]


def worn(path, s, side):
    """How far a side board bulges outwards at s and how deep its upper edge is worn, in metres. Nothing at both
    ends of a piece, so that every joint fits; in between each metre and side has its own amount."""
    count = max(1, round(path.length))
    k = min(count - 1, int(s / path.length * count))
    wave = math.sin(math.pi * (s / path.length * count - k)) ** 2
    if path.length < .9 or s < 1e-6 or s > path.length - 1e-6:
        return 0., 0.
    pick = (k * 2 + (side > 0)) % 5
    return wave * (.024, .019, .027, .016, .022)[pick], wave * (.015, .024, .012, .021, .017)[pick]


def boards(m, path, side, a=0., b=None, high=HIGH, caps=None, shift=None, under=True):
    """One side board, a little bowed, its upper edge worn by hands and goods."""
    if not m.near(1):
        x0, x1 = side * W0, side * W1
        return sweep(m, path, [(x0, LOW), (x1, LOW), (x1, high), (x0, high)], "oak", a, b, caps=bool(caps), skip=(0,),
                     shift=shift or (.55 * side + .8, .3 + .2 * side))
    c = .02

    def profile(s):
        out, low = worn(path, s, side)
        return [(side * W0, LOW), (side * (W1 + out * .6), LOW), (side * (W1 + out), high - c - low), (side * (W1 + out - c), high - low),
                (side * W0, high - low * .8)]
    whole = 2 * max(1, round(path.length)) if path.length > .9 else 1
    sweep(m, path, profile, "oak", a, b, max(path.steps, whole), caps=True if caps is None else caps,
          shift=shift or (.55 * side + .8, .3 + .2 * side), light=(2, 3), skip=() if under else (0,), long=() if path.steps > 1 else (0,))


def strap(m, path, s, side, high=HIGH):
    """Heavy iron strap around a side board, with a nail in it."""
    g, w = (.014, .046) if m.near(1) else (.008, .04)
    out, low = worn(path, s, side) if m.near(1) else (0, 0)
    x0, x1 = side * (W0 - .008), side * (W1 + out + g)
    p = [(x0, LOW - g), (x1, LOW - g), (x1, high + g - low), (x0, high + g - low)]
    sweep(m, path, p, "iron", s - w, s + w, steps=1, caps=m.near(1), skip=(0,) if m.near(1) else (0, 3), shift=(.3 * side + s, .2))
    if m.near(1):
        q, r, _ = path.at(s)
        nail(m, q + r * x1 + vec(0, 0, -.02), r * side, .03, .02)


def nail(m, pos, out, r=.034, high=.02):
    """Hand-forged nail head: five small faces."""
    if not m.near(1):
        return
    p, d = vec(*pos), unit(out)
    x = unit(np.cross(d, (0, 0, 1) if abs(d[2]) < .9 else (1, 0, 0)))
    y = np.cross(d, x)
    ring = [p + (x * math.cos(i * math.pi * .4) + y * math.sin(i * math.pi * .4)) * r for i in range(5)]
    for i in range(5):
        t = orient([ring[i], ring[(i + 1) % 5], p + d * high], d)
        m.face(t, "iron", x, normals=[unit(d + (q - p) * 18) if np.linalg.norm(q - p - d * high) > .001 else d for q in t])


def running(m, path, name="surface", a=0., b=None, steps=None, back=True, width=W0, low_steps=None):
    """The moving surface, and near by the way back underneath."""
    b = path.length if b is None else b
    o = path.at((a + b) / 2)[0]
    f = path.at((a + b) / 2)[2]
    axis = "xyz"[int(np.argmax(np.abs(f[:2])))]
    sign = 1 if f["xyz".index(axis)] > 0 else -1
    v = [(-width, 0), (width, 0)]
    for low, last, tint, nm, sg in ((0, 1, 1, name, sign), (.15, 0, .6, name + "_back", -sign)):
        if low and not (back and m.near(1)):
            continue
        with m.part(nm, o, last_lod=last, motion="scroll", axis=axis, sign=sg):
            cuts = path.cuts(a, b, low_steps if low and low_steps else steps or path.steps)
            for s0, s1 in zip(cuts, cuts[1:]):
                pts, nn = [], []
                for s, side in ((s0, 0), (s1, 0), (s1, 1), (s0, 1)):
                    q, r, t = path.at(s)
                    pts.append(q + r * v[side][0] - vec(0, 0, low) - o)
                    nn.append(unit(np.cross(r, t)) * (-1 if low else 1))
                u0, u1 = s0 * path.k, s1 * path.k
                quad(m, pts, nn, "belt", (u0, u1, u1, u0), (0, 0, 1, 1), (tint,) * 3)


def roller(m, path, s, name=None, low=.075, r=.058, reach=W0):
    if not m.near(1):
        return
    p, x, _ = path.at(s)
    p = p - vec(0, 0, low)
    if name:
        with m.part(name, p, last_lod=0, motion="spin", axis="x", turns=0, roll_radius=.06):
            m.tube(-x * reach, x * reach, r, sides=6, strip="oak_dark", caps=False)
    else:
        m.tube(p - x * reach, p + x * reach, r, sides=6, strip="oak_dark", caps=False)


def belt(m, path, marks, rollers, spin=True, bent=False):
    """A whole piece of belt. marks = where a strap sits, rollers = where a roller turns. bent = a curve: it
    needs its triangles for a smooth bend, so nothing is drawn that only shows from below."""
    for side in (-1, 1):
        boards(m, path, side, under=not bent)
        for s in marks if m.near(2) else ():
            strap(m, path, s, side)
        if m.near(2):
            x = side * W0
            sweep(m, path, [(x, .018), (x - side * .03, .03), (x - side * .022, .056), (x, .06)], "rope", skip=(0, 1, 3) if not m.near(1) else (0, 3) if bent else (3,))
        for s in rollers if not bent else ():
            p, r, _ = path.at(s)
            nail(m, p + r * side * W1 - vec(0, 0, .075), r * side)
    running(m, path, low_steps=2 if bent else None)
    for i, s in enumerate(rollers):
        roller(m, path, s, f"roller_{'abcdefghij'[i]}" if spin else None)
    for s in marks if m.near(1) else ():
        sweep(m, path, [(-W0, -.235), (W0, -.235), (W0, -.165), (-W0, -.165)], "oak_dark", s - .05, s + .05, steps=1, skip=(1, 3),
              shift=(.4, .5))
        p, r, t = path.at(s)
        for g in (-1, 1):
            c = p + t * g * .05 - vec(0, 0, .2)
            m.face(orient([c - r * W0 - vec(0, 0, .035), c + r * W0 - vec(0, 0, .035), c + r * W0 + vec(0, 0, .035),
                           c - r * W0 + vec(0, 0, .035)], t * g), "oak_dark", r, shift=(.2, .3))


def far(m, path):
    """At the horizon: one dark trough."""
    sweep(m, path, [(-W1, -.14), (W1, -.14), (W1, .05), (-W1, .05)], "belt", skip=(0,))


def make(m, length=1):
    """Straight piece, with the origin in its middle."""
    path = line((0, -length / 2, 0), (0, length / 2, 0))
    if m.lod == 3:
        return far(m, path)
    belt(m, path, [i + .5 for i in range(length)], [i / 2 + .25 for i in range(2 * length)])


def make_leg(m):
    """Trestle for a belt whose surface lies 1 m above the ground. Origin on the ground."""
    top = .86
    for s in (-1, 1):
        a, b = vec(s * .52, 0, .02), vec(s * .40, 0, top)
        if m.near(2):
            m.beam(a, b, .13, strip="oak", bevel=0, skip="xX")
        else:                                       # three sides are enough
            ring = [vec(.075 * math.cos(t), .075 * math.sin(t), 0) for t in (math.pi / 2, math.pi * 7 / 6, math.pi * 11 / 6)]
            for i in range(3):
                p, q = ring[i], ring[(i + 1) % 3]
                m.face(orient([a + p, a + q, b + q, b + p], p + q), "oak", (0, 0, 1), (.85, .85, .85))
        if m.near(1):
            m.box((.27, .25, .13), (s * .52, 0, .06), "stone", tint=(.70, .67, .62), bevel=0, skip="z", taper=.84)
            m.box((.172, .172, .06), (s * .431, 0, .64), "iron", along="x", bevel=0, skip="zZ")
            m.beam((-s * .46, s * .026, .24), (s * .41, s * .026, .72), .05, .09, "oak_dark", bevel=0, skip="xX")
    if m.near(1):
        m.box((1.06, .14, .13), (0, 0, top - .07), "oak_dark", along="x", bevel=0, skip="Z")
        m.face([vec(-.03, -.0525, .45), vec(.03, -.0525, .45), vec(.03, -.0525, .51), vec(-.03, -.0525, .51)], "iron", (1, 0, 0))
    elif m.near(2):
        for s in (-1, 1):
            m.face(orient([vec(-.5, s * .066, .72), vec(.5, s * .066, .72), vec(.5, s * .066, .86), vec(-.5, s * .066, .86)],
                          (0, s, 0)), "oak_dark", (1, 0, 0))


def slope_path():
    return line((0, -.5, 0), (0, .5, .5))


def make_slope(m):
    """One metre measured level, .5 m up. Origin at the middle of the length, at the height of the LOWER end:
    the surface runs from (y -.5, z 0) to (y .5, z .5). The ends are upright, so it meets level pieces."""
    path = slope_path()
    path.k = 1 / path.length            # the slats keep their beat from piece to piece
    if m.lod == 3:
        return far(m, path)
    mid = path.length / 2
    belt(m, path, [mid], [mid / 2, mid * 1.5])


def make_curve(m, turn=1):
    """Quarter turn, middle line radius 1 m. Origin in the middle of the start edge; it starts northwards and
    ends at (1, 1) eastwards, with turn = -1 at (-1, 1) westwards. 1.571 m of way carry 1.5 m of texture, so
    the slats meet."""
    def at(s):
        c, z = math.cos(s), math.sin(s)
        return vec((1 - c) * turn, z, 0), vec(c, -z * turn, 0), vec(z * turn, c, 0)
    path = Path(at, math.pi / 2, (6, 3, 3, 2)[m.lod], 1.5)
    if m.lod == 3:
        return far(m, path)
    q = math.pi / 2
    belt(m, path, [q * .5] if m.near(1) else [], [q * .25, q * .75], spin=False, bent=True)


# --- splitter and merger, 2 x 2 m --------------------------------------------------------------------------

def cog(m, r, teeth, width, axis, peg=.05, turn=0, sides=12, strip="oak", tooth="oak_dark", cap=None, z=0, hub=.05,
        caps=True, fine=True):
    """Small solid cog wheel around the pivot. r = pitch circle. turn = angle of the first tooth."""
    k = "xyz".index(axis)
    ax, ex, ey = (np.eye(3)[(k + j) % 3] for j in range(3))
    c = ax * z
    m.tube(c - ax * width / 2, c + ax * width / 2, r - peg * .5 if m.near(2) else r, sides=sides, strip=strip, around=True,
           caps=caps if m.near(1) else caps and "far", cap=cap or "endgrain", vary=.1)
    if hub and m.near(1):
        m.tube(c - ax * (width / 2 + .025), c + ax * (width / 2 + .025), hub, sides=6, strip="iron")
    if m.near(2):
        cut_teeth(m, r, teeth, width * .8, axis, peg, turn, tooth, z, fine)


def cut_teeth(m, r, teeth, w, axis, peg=.05, turn=0, tooth="oak_dark", z=0, fine=True):
    """The teeth alone. fine = with flat tips of end grain, otherwise simple wedges."""
    k = "xyz".index(axis)
    ax, ex, ey = (np.eye(3)[(k + j) % 3] for j in range(3))
    c, half = ax * z, math.pi * r / teeth * .5
    for t in range(teeth):
        a = 2 * math.pi * t / teeth + math.radians(turn)
        d, tang = ex * math.cos(a) + ey * math.sin(a), ey * math.cos(a) - ex * math.sin(a)
        low, top = c + d * (r - peg * .6), c + d * (r + peg * .5)
        foot = [low + tang * half * f + ax * w / 2 * g for f, g in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        tip = [top + tang * half * f * .6 + ax * w / 2 * g for f, g in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        shade = (.95 - .25 * ((t * 7) % 5) / 5,) * 3
        if m.near(1) and fine:
            m.face(orient(tip, d), "endgrain", tang, shade, centre=True)
            for i, out in ((0, -ax), (1, tang), (2, ax), (3, -tang)):
                j = (i + 1) % 4
                m.face(orient([foot[i], foot[j], tip[j], tip[i]], out), tooth, d, shade)
        else:                   # a simple wedge
            p, q = (tip[0] + tip[1]) / 2, (tip[2] + tip[3]) / 2
            m.face(orient([foot[0], foot[3], q, p], -tang), tooth, d, shade)
            m.face(orient([foot[1], foot[2], q, p], tang), tooth, d, shade)
            if m.near(1):
                m.face(orient([foot[0], foot[1], p], -ax), tooth, d, shade)
                m.face(orient([foot[3], foot[2], q], ax), tooth, d, shade)


def post(m, x, y, z0, z1, w=.11, strip="oak"):
    if m.near(2):
        return m.box((w, w, z1 - z0), (x, y, (z0 + z1) / 2), strip, along="z", bevel=.012 if m.near(1) and w > .12 else 0, skip="zZ" if z1 < 1 else "z")
    ring = [vec(math.cos(t), math.sin(t), 0) * w * .62 + vec(x, y, 0) for t in (math.pi / 2, math.pi * 7 / 6, math.pi * 11 / 6)]
    up = vec(0, 0, 1)
    for i in range(3):
        p, q = ring[i], ring[(i + 1) % 3]
        m.face(orient([p + up * z0, q + up * z0, q + up * z1, p + up * z1], p + q - 2 * vec(x, y, 0)), strip, up, (.8, .8, .8))


def pointed(m, hole, spring, y, flat=1., w=.07, h=.09, strip="oak_dark"):
    """Two curved braces that meet in a point, in the plane y."""
    pts = [vec(x, y, spring + (z - spring) * flat) for x, z in m.arc(hole, spring, True, 6 if m.near(1) else 2)]
    for a, b in zip(pts, pts[1:]):
        over = unit(b - a) * h * .16                    # the pieces overlap, so no joint gapes
        m.beam(a - over, b + over, w, h, strip, bevel=0, skip="xX", vary=.1)
    return pts[len(pts) // 2]


def trestle(m, deg, sill=True):
    """Two posts and a pointed arch that carry one end of a belt."""
    with m.at((0, 0, 0), (0, 0, 1), deg):
        for s in (-1, 1):
            post(m, s * .42, -.9, 0, .862, .1)
            if m.near(1):
                m.box((.2, .2, .13), (s * .42, -.9, .065), "stone", tint=(.74, .71, .66), bevel=.02, skip="z", taper=.86)
        if m.near(2):
            top = pointed(m, .76, .1, -.9)
            if sill and m.near(1):
                m.box((.94, .085, .09), (0, -.9, .80), "oak", along="x", bevel=0, skip="Z")
                m.box((.06, .08, .14), tuple(top), "iron", along="z", bevel=0)


def stub(m, a, b, name):
    """Short level belt from a to b (x, y) at 1 m height."""
    path = line((*a, 1), (*b, 1))
    running(m, path, name)
    return path


def short_boards(m, a, b, sides=(-1, 1), strap_at=None):
    """Side boards along a short level belt from a to b."""
    path = line((*a, 1), (*b, 1))
    for s in sides:
        if m.near(2):
            boards(m, path, s)
        else:
            sweep(m, path, [(s * W0, LOW), (s * W1, LOW), (s * W1, HIGH), (s * W0, HIGH)], "oak", skip=(0, 3))
        if m.near(1):
            strap(m, path, path.length / 2 if strap_at is None else strap_at, s)
    return path


DISC, RING, PINION = .79, .75, .25          # turntable, pitch circles of the two cog wheels
AT = (RING + PINION) / 2 ** .5              # the small cog wheel stands in the south-west corner
AXLE_A, AXLE_B = (-.9, .735), (-AT, .629)   # y, z of the belt drum and of the second axle


def port_marks(m, flow, sides):
    """The empty ports of a piece without ports in the game data, with the names the machines use."""
    for i, (x, y) in enumerate(sides):
        m.point(f"port_belt_{flow}_{i + 1}", (x, y, 1), (x, y, 0))


def crown(m):
    """Two pointed arches cross high over the table; the wheel of the guild sits where they meet."""
    for deg in (45, 135):
        with m.at((0, 0, 0), (0, 0, 1), deg):
            for s in (-1, 1) if m.near(2) else ():
                m.box((.13, .14, .56), (s * .86, 0, 1.19), "oak", along="z", bevel=.016 if m.near(1) else 0, skip="z", taper=.86)
                if m.near(1):
                    m.box((.155, .165, .06), (s * .86, 0, 1.17), "iron", bevel=0)
                    m.box((.16, .16, .07), (s * .86, 0, 1.47), "oak_dark", along="x", bevel=.012)
            if m.near(2):
                pointed(m, 1.72, 1.46, 0, flat=.42, w=.10, h=.12, strip="oak")
    if m.near(2):
        with m.at((0, 0, 2.15)):
            cog(m, .27, 12, .08, "z", .09, hub=0, strip="oak_dark", tooth="oak")
            m.tube((0, 0, .04), (0, 0, .2), .085, .012, 8, "bronze", caps=False)
            if m.near(1):
                m.tube((0, 0, -.21), (0, 0, -.04), .03, .10, 8, "iron", caps=False)


def make_splitter(m):
    """Goods Splitter: goods ride on to a slowly turning round table under a crown of four bent timbers and leave on
    three sides in turn. The table is flat, so nothing stands in their way. Surface 1 m above the ground, 2 x 2 m.
    Ports: belt_in_1 south; belt_out_1 west, belt_out_2 north, belt_out_3 east. way_in_1 leads to the middle of the
    table, way_out_1, 2, 3 from there to the exit with the same number."""
    port_marks(m, "in", [(0, -1)])
    port_marks(m, "out", [(-1, 0), (0, 1), (1, 0)])
    m.way([(0, -.75, 1, {"wait": True}), (0, 0, 1)], [(0, 0, 1), (-.75, 0, 1)])
    m.way([], [(0, 0, 1), (0, .75, 1)], way_out=2)
    m.way([], [(0, 0, 1), (.75, 0, 1)], way_out=3)
    if m.lod == 3:
        m.box((.8, .8, .85), (0, 0, .43), "oak_dark", skip="zZ", tint=(.5, .5, .5))
        m.box((2, .95, .2), (0, 0, .95), "belt", skip="z")
        m.box((.95, 2, .2), (0, 0, .951), "belt", skip="zxX")
        return
    for k, (dx, dy) in enumerate(((0, -1), (1, 0), (0, 1), (-1, 0))):
        far_end, near_end = (dx, dy), (dx * .69, dy * .69)
        trestle(m, 90 * k, sill=False)
        way = (far_end, near_end) if k == 0 else (near_end, far_end)
        path = stub(m, *way, f"surface_{'senw'[k]}")
        short_boards(m, *way)
        if k == 0:
            roller(m, path, .1)
        with m.at((0, 0, 0), (0, 0, 1), 90 * k + 45):           # board across the corner
            if m.near(2):
                m.box((.34, .06, .19), (0, -.838, 1.03), "oak_dark", along="x", bevel=0, skip="xX" if m.near(1) else "xXz")
            if m.near(1):
                m.box((.35, .075, .03), (0, -.838, 1.125), "iron", along="x", bevel=0, skip="zxX")
    turntable(m)
    crown(m)
    if m.near(1):                                               # what carries the table
        for k in range(2):
            with m.at((0, 0, 0), (0, 0, 1), 90 * k):
                m.box((1.74, .14, .13), (0, 0, .07 + .02 * k), "oak_dark", along="x", bevel=0, skip="z")
        for k in range(4):
            with m.at((0, 0, 0), (0, 0, 1), 90 * k + 45):
                m.beam((.5, 0, .1), (.1, 0, .6), .09, strip="oak", bevel=0, skip="xX")
    m.tube((0, 0, 0), (0, 0, .78), .13, sides=8, strip="oak", caps=False)
    splitter_drive(m)


def turntable(m):
    with m.part("turntable", (0, 0, 1), motion="spin", axis="z", turns=.25):
        n = 6 if m.near(1) else 3 if m.near(2) else 2
        for k in range(4):                      # four fields of boards, each laid its own way
            ring = [vec(DISC * math.cos(t), DISC * math.sin(t), .004) for t in
                    [math.pi / 2 * (k + .5 + i / n) for i in range(n + 1)]]
            t = math.pi / 2 * (k + 1)
            m.face([vec(0, 0, .004)] + ring, "planks", (-math.sin(t), math.cos(t), 0), (1, .95, .9) if k % 2 else (.8, .76, .72),
                   shift=(.23 * k, .1))
        m.tube((0, 0, -.05), (0, 0, .004), DISC, sides=24 if m.near(2) else 20, strip="iron", caps=False, around=True)
        if m.near(2):
            m.face([vec(DISC * math.cos(-t * math.pi / 6), DISC * math.sin(-t * math.pi / 6), -.05) for t in range(12)],
                   "planks", (1, 0, 0), (.5, .47, .43))
        if m.near(1):
            m.face([vec(RING * math.cos(-t * math.pi / 6), RING * math.sin(-t * math.pi / 6), -.215) for t in range(12)],
                   "planks", (0, 1, 0), (.5, .47, .43))
            m.tube((0, 0, -.16), (0, 0, -.05), .56, sides=12, strip="oak_dark", caps=False)
        with m.at((0, 0, -.19)):
            if m.near(2):
                cog(m, RING, 36 if m.near(1) else 18, .06, "z", .055, sides=24, hub=0, caps=False)
        for k in range(4):
            with m.at((0, 0, 0), (0, 0, 1), 90 * k + 45):
                m.box((.56, .085, .03), (.47, 0, -.007), "iron", along="x", bevel=0, skip="zyY" if m.near(1) else "zxXyY")
        if m.near(2):               # the mark of the guild, let into the boards
            with m.at((0, 0, -.005)):
                cog(m, .20, 12, .03, "z", .07, hub=0, strip="iron", tooth="iron", cap="iron", fine=False)
            if m.near(1):
                m.tube((0, 0, .01), (0, 0, .013), .075, .07, 8, "bronze", caps="far")


def splitter_drive(m):
    """The way back of the incoming belt turns a drum; two small cog wheels and pegs lead its turn to the upright
    shaft whose twelve teeth drive the thirty-six of the table."""
    x = -AT + .12
    phi = math.degrees(math.atan2(AXLE_B[1] - AXLE_A[1], AXLE_B[0] - AXLE_A[0]))
    with m.part("cog_shaft", (-AT, -AT, .81), motion="spin", axis="z", turns=-.75):
        if m.near(2):
            m.tube((0, 0, -.72), (0, 0, .15), .04, sides=8, strip="oak_dark", caps="far")
            cog(m, PINION, 12, .07, "z", .055, turn=15, sides=16, hub=.07)
        if m.near(1):
            m.tube((0, 0, -.345), (0, 0, -.305), .15, sides=12, strip="oak", around=True)
            turn = (phi + 15 + 90) % 30 + 15
            for i in range(12):
                a = math.radians(30 * i + turn)
                m.tube((.12 * math.cos(a), .12 * math.sin(a), -.31), (.12 * math.cos(a), .12 * math.sin(a), -.265), .013, sides=4,
                       strip="iron", caps=False)
    if m.near(1):
        m.box((.24, .24, .11), (-AT, -AT, .055), "stone", tint=(.74, .71, .66), bevel=.02 if m.near(1) else 0, skip="z", taper=.86)
    if m.near(1):
        with m.at((0, 0, 0), (0, 0, 1), 45):            # iron arm that holds the head of the shaft
            m.box((.06, .24, .03), (0, -.94, .925), "iron", along="y", bevel=0)
        with m.part("belt_drum", (0, AXLE_A[0], AXLE_A[1]), last_lod=0, motion="spin", axis="x", turns=.75):
            m.tube((-.35, 0, 0), (.35, 0, 0), .112, sides=10, strip="oak")
            m.tube((-.64, 0, 0), (.48, 0, 0), .028, sides=6, strip="iron")
            cog(m, .11, 12, .045, "x", .03, turn=phi, z=x, hub=.045, fine=False)
        with m.part("second_axle", (0, AXLE_B[0], AXLE_B[1]), last_lod=0, motion="spin", axis="x", turns=-.75):
            m.tube((-.64, 0, 0), (-.36, 0, 0), .028, sides=6, strip="iron")
            cog(m, .11, 12, .045, "x", .03, turn=phi + 15, z=x, hub=.045, fine=False)
        m.box((.06, .30, .10), (-.42, -.735, AXLE_B[1]), "oak_dark", along="y", bevel=0)


GANTRY, COGS, PITCH = .77, .695, .19        # merger: y of the gantry, x of its cog wheels, their pitch circle
FLARE, BEND = .85, .42                      # middle and radius of the curved guides


def make_merger(m):
    """Goods Merger: curved guides lead three belts into one, a slow gear roller under a pointed gantry spaces the goods.
    Surface 1 m above the ground, 2 x 2 m. The reverse of the splitter, ports in the same order:
    belt_in_1 west, belt_in_2 south, belt_in_3 east; belt_out_1 north. way_in_1, 2, 3 lead from the entrance with
    the same number to the middle, way_out_1 from there under the gear roller to the exit."""
    port_marks(m, "in", [(-1, 0), (0, -1), (1, 0)])
    port_marks(m, "out", [(0, 1)])
    m.way([(-.75, 0, 1, {"wait": True}), (0, 0, 1)], [(0, 0, 1), (0, .75, 1)])
    m.way([(0, -.75, 1, {"wait": True}), (0, 0, 1)], [], way_in=2)
    m.way([(.75, 0, 1, {"wait": True}), (0, 0, 1)], [], way_in=3)
    if m.lod == 3:
        m.box((.95, 2, .2), (0, 0, .95), "belt", skip="z")
        m.box((2, .95, .2), (0, 0, .951), "belt", skip="zyY")
        m.box((1.2, .15, 1.9), (0, GANTRY, .95), "oak", skip="zxX", tint=(.6, .6, .6))
        return
    for deg in (0, 90, 270):
        trestle(m, deg)
    main = stub(m, (0, -1), (0, 1), "surface_n")
    for s in (.1, .6, 1.4):
        roller(m, main, s)
    for t, name in ((-1, "w"), (1, "e")):
        path = stub(m, (t, 0), (t * W0, 0), f"surface_{name}")
        roller(m, path, .1)
        # low boards on the south side, meeting in a corner post
        short_boards(m, (t, 0), (t * W0, 0), (-t,), .25)
        short_boards(m, (t, 0), (t * .83, 0), (t,))
        if m.near(2):
            m.box((.15, .15, .34), (t * .435, -.435, 1.0), "oak_dark", along="z", bevel=.02 if m.near(1) else 0)
            if m.near(1):
                m.box((.165, .165, .05), (t * .435, -.435, 1.15), "iron", bevel=0)
        guide(m, t)
    short_boards(m, (0, -1), (0, -W0), strap_at=.25)
    short_boards(m, (0, .83), (0, 1))
    gantry(m)


def guide(m, t):
    """One half of the funnel: a tall curved guide of oak, shod with iron, and the boards below it."""
    def at(s):
        a = s / BEND
        r = vec(math.sin(a) * t, math.cos(a), 0)                # from the belt towards the middle of the bend
        return vec(t * FLARE, FLARE, 1) - r * BEND, r, vec(-math.cos(a) * t, math.sin(a), 0)
    path = Path(at, BEND * math.pi / 2, (6, 3, 1, 1)[m.lod])
    sweep(m, path, [(0, -.12), (.05, -.12), (.05, .30), (0, .30)], "oak", caps=m.near(2), shift=(.3 + .5 * t, .3), skip=(0,))
    if m.near(2):
        sweep(m, path, [(-.012, .225), (.062, .225), (.062, .312), (-.012, .312)], "iron", caps=m.near(1), skip=() if m.near(1) else (0,))
    if m.near(1):
        sweep(m, path, [(-.012, .01), (0, .01), (0, .07), (-.012, .07)], "iron", skip=(1,))
        for i in range(4):
            p, r, _ = path.at(path.length * (i + .5) / 4)
            nail(m, p - r * .012 + vec(0, 0, .268), -r, .024, .016)
            nail(m, p + r * .062 + vec(0, 0, .268), r, .024, .016)
        for e in (.03, path.length - .03):          # posts at both ends
            p, r, _ = path.at(e)
            c = p + r * .055
            m.box((.10, .10, .52), (c[0], c[1], 1.10), "oak_dark", along="z", bevel=0, skip="Z")
            m.tube((c[0], c[1], 1.36), (c[0], c[1], 1.44), .0705, .004, sides=4, strip="iron", caps=False, turn=45)
    cuts = path.cuts(0, path.length, path.steps)
    ring = [path.at(s)[0] + path.at(s)[1] * .02 for s in cuts] + [vec(t * W0, W0, 1)]
    m.face(orient([p - vec(0, 0, .012) for p in ring], vec(0, 0, 1)), "planks", (t, 1, 0), (.85, .8, .75))
    if m.near(1):
        m.face(orient([p - vec(0, 0, .1) for p in ring], vec(0, 0, -1)), "planks", (t, 1, 0), (.5, .47, .43))


def gantry(m):
    zs = [.735 + 2 * PITCH * i for i in range(3)]
    for s in (-1, 1):
        post(m, s * .575, GANTRY, 0, 1.78, .125)
        if m.near(1):
            m.box((.25, .25, .15), (s * .575, GANTRY, .075), "stone", tint=(.74, .71, .66), bevel=.02 if m.near(1) else 0, skip="z", taper=.86)
            m.box((.141, .141, .06), (s * .575, GANTRY, 1.66), "iron", bevel=0)
            m.box((.07, .13, .13), (s * .492, GANTRY + .1, .90), "oak_dark", bevel=0)
            m.box((.16, .19, .05), (s * .575, GANTRY, 1.79), "iron", bevel=0)
    if m.near(2):
        m.box((1.1, .1, .11), (0, GANTRY, .50), "oak_dark", along="x", bevel=0)
        top = pointed(m, 1.19, 1.82, GANTRY, flat=.8, w=.11, h=.12, strip="oak")
        m.box((.1, .14, .2), tuple(top + vec(0, 0, .02)), "iron", along="z", bevel=0)
        if m.near(1):
            m.tube(top + vec(0, 0, .1), top + vec(0, 0, .24), .05, .006, 6, "bronze", caps=False)
    else:
        m.box((1.3, .12, .3), (0, GANTRY, 1.93), "oak", along="x", skip="z", taper=.4)
    # belt drum below, then three equal cog wheels one above the other up to the roller
    with m.part("belt_drum", (0, GANTRY, zs[0]), motion="spin", axis="x", turns=.25):
        if m.near(2):
            m.tube((-.35, 0, 0), (.35, 0, 0), .112, sides=10, strip="oak", caps=m.near(1))
        if m.near(1):
            m.tube((-.66, 0, 0), (.75, 0, 0), .03, sides=6, strip="iron")
        if m.near(2):
            cog(m, PITCH, 12, .06, "x", .055, z=COGS)
    with m.part("idler", (0, GANTRY, zs[1]), motion="spin", axis="x", turns=-.25):
        if m.near(1):
            m.tube((.52, 0, 0), (.75, 0, 0), .03, sides=6, strip="iron")
        if m.near(2):
            cog(m, PITCH, 12, .06, "x", .055, turn=15, z=COGS, strip="oak_dark", tooth="oak")
    with m.part("gear_roller", (0, GANTRY, zs[2]), motion="spin", axis="x", turns=.25):
        m.tube((-.47, 0, 0), (.47, 0, 0), .115, sides=12, strip="oak", caps=m.near(1))
        if m.near(1):
            m.tube((-.68, 0, 0), (.75, 0, 0), .03, sides=6, strip="iron")
            for x in (-.3, .3):
                m.tube((x - .03, 0, 0), (x + .03, 0, 0), .127, sides=12, strip="iron", caps=False)
        for i in range(12 if m.near(2) else 0):
            with m.at((0, 0, 0), (1, 0, 0), 30 * i):
                for x in (-.385, 0, .385) if m.near(1) else (0,):
                    m.box((.15 if m.near(1) else .9, .045, .085), (x, 0, .145), "oak_dark", along="x", bevel=0, skip="z" if m.near(1) else "zxX", vary=.1)
        cog(m, PITCH, 12, .06, "x", .055, z=COGS)


# --- Rope Lift, a tower of 2 x 2 m ---------------------------------------------------------------------------
# Trays hang from two endless ropes and stay level. They rise in the south half, take the goods off a comb of
# oak, go over the head wheel and lay the goods on a second comb in the north half, where the belt takes them.
# In: south, belt surface 1 m above the origin of the foot. Out: north, 1 m above the origin of the head.

WHEEL, ROPE, HANG = .5, .52, .34            # rope circle, x of the ropes, tray below the rope
SIDE, FOOT_AXLE, HEAD_AXLE = .86, 1.0, 1.5
TEETH_X = .605


def rope_line(m, pts, name="rope", r=.021):
    """Two ropes along points (y, z), in the direction they run."""
    pts = [vec(0, *p) for p in pts]
    n = 5 if m.near(1) else 3
    with m.part(name, (0, 0, 0), last_lod=1, motion="scroll", axis="z", sign=1):
        for x in (-ROPE, ROPE):
            way = 0
            for k, (a, b) in enumerate(zip(pts, pts[1:])):
                step = np.linalg.norm(b - a)

                def out(j, p):
                    t = unit((pts[min(p + 1, len(pts) - 1)] - pts[max(p - 1, 0)]))
                    c = 2 * math.pi * j / n
                    return vec(1, 0, 0) * math.cos(c) + np.cross(t, (1, 0, 0)) * math.sin(c)
                for j in range(n):
                    d = [out(j, k), out(j, k + 1), out(j + 1, k + 1), out(j + 1, k)]
                    e = [a, b, b, a]
                    quad(m, [vec(x, 0, 0) + q + w * r for q, w in zip(e, d)], d, "rope", (way, way + step, way + step, way),
                         (j / n, j / n, (j + 1) / n, (j + 1) / n))
                way += step


def mesh(phi, turn, n1, n2):
    """Angle of the first tooth of wheel 2, which lies in direction phi from wheel 1."""
    p = ((phi - turn) / (360 / n1)) % 1
    return phi + 180 - (.5 - p) * 360 / n2


def rope_wheels(m, z, name, axle=.80):
    """Two wheels on one axle; the eastern one has 48 teeth beside the rope."""
    with m.part(name, (0, 0, z), motion="spin", axis="x", turns=-.25):
        m.tube((-axle, 0, 0), (axle, 0, 0), .045, sides=8, strip="iron", caps=False)
        for s in (-1, 1):
            x, w = (.56, .16) if s > 0 else (-ROPE, .08)
            with m.at((x, 0, 0)):
                m.ring(.375, WHEEL - .02, w, 24 if m.near(1) else 20, "oak", "x", joints=True)
                for k in range(3):
                    a = math.pi * k / 3
                    d = vec(0, math.cos(a), math.sin(a)) * .40
                    m.beam(-d, d, .075, .07, "oak_dark", up=(1, 0, 0), bevel=0, skip="xX")
                m.tube((-w / 2 - .02, 0, 0), (w / 2 + .02, 0, 0), .10, sides=10, strip="oak_dark")
            if m.near(1):
                for g in (-1, 1):                       # iron cheeks keep the rope on its way
                    m.tube((s * ROPE + g * .034 - .006, 0, 0), (s * ROPE + g * .034 + .006, 0, 0), WHEEL + .012, sides=24,
                           strip="iron", caps=False, around=True)
        if m.near(2):
            cut_teeth(m, WHEEL, 48 if m.near(1) else 24, .06, "x", .045, 0, z=TEETH_X, fine=False)


def lift_drive(m, y, axle, teeth):
    """End roller of the belt, idler and wheel: the wheels pass their turn on through 12 and `teeth` teeth."""
    one = WHEEL / 48
    p, big, small = vec(y, .925), WHEEL + teeth * one, (12 + teeth) * one
    o = vec(0, axle)
    d = np.linalg.norm(p - o)
    e = (p - o) / d
    along = (big ** 2 - small ** 2 + d * d) / (2 * d)
    off = math.sqrt(max(0, big ** 2 - along ** 2))
    side = vec(-e[1], e[0])
    side = side if side[1] < 0 else -side           # the idler hangs on the lower side
    q = o + e * along + side * off
    phi1 = math.degrees(math.atan2(*(q - o)[::-1]))
    phi2 = math.degrees(math.atan2(*(p - q)[::-1]))
    t1 = mesh(phi1, 0, 48, teeth)
    t2 = mesh(phi2, t1, teeth, 12)
    r = teeth * one
    with m.part("idler", (0, *q), motion="spin", axis="x", turns=.25 * 48 / teeth):
        cog(m, r, teeth, .06, "x", .045, t1, z=TEETH_X, strip="oak_dark", tooth="oak", fine=False, hub=.045)
        if m.near(1):
            m.tube((TEETH_X, 0, 0), (.74, 0, 0), .03, sides=6, strip="iron")
    with m.part("belt_roller", (0, *p), motion="spin", axis="x", turns=-1.0):
        if m.near(1):
            m.tube((-W0, 0, 0), (W0, 0, 0), .066, sides=8, strip="oak_dark", caps=False)
            m.tube((-.5, 0, 0), (.72, 0, 0), .028, sides=6, strip="iron")
        cog(m, 12 * one, 12, .06, "x", .045, t2, z=TEETH_X, fine=False, hub=.045)
    return q


def comb(m, y, out):
    """Oak comb between the fingers of the trays. out = side of the belt, -1 south, 1 north."""
    m.box((.075, .60, .07), (0, y + out * .03, .955), "oak_dark", along="y", bevel=0)
    for d in (-.24, -.08, .08, .24) if m.near(2) else ():
        m.box((.64, .06, .045), (0, y + d, .978), "oak", along="x", bevel=.008 if m.near(1) else 0)


def frame(m, z, skip="", arches="SNEW", skip_arch=""):
    """One metre of the tower: four posts, a ring of beams and a pointed arch on every side."""
    for x in (-SIDE, SIDE):
        for y in (-SIDE, SIDE):
            tower_post(m, x, y, z, z + 1)
    for k, name in enumerate("SENW"):
        with m.at((0, 0, z), (0, 0, 1), 90 * k):
            if name not in skip and m.near(3):
                m.box((1.60, .11, .13), (0, -SIDE, .065), "oak_dark", along="x", bevel=.012 if m.near(1) else 0,
                      skip="xX" if m.near(2) else "xXzZY")
            if name in arches and m.near(2):
                top = pointed(m, 1.50, .20, -SIDE, flat=.56, w=.075, h=.10, strip="oak")
                if m.near(1):
                    m.box((.08, .10, .15), tuple(top + vec(0, 0, .0)), "iron", along="z", bevel=0)


def tower_post(m, x, y, z0, z1):
    if m.near(2):
        c = .035 if m.near(1) else 0                # a little longer, as round edges draw the ends in
        m.box((.15, .15, z1 - z0 + 2 * c), (x, y, (z0 + z1) / 2), "oak", along="z", bevel=.016 if c else 0, skip="zZ", taper=.999)
        if m.near(1):
            m.box((.168, .168, .07), (x, y, z0 + .20), "iron", along="x", bevel=0)
            sx, sy = np.sign(x), np.sign(y)
            nail(m, (x + sx * .084, y, z0 + .20), (sx, 0, 0), .024, .014)
            nail(m, (x, y + sy * .084, z0 + .20), (0, sy, 0), .024, .014)
    else:
        post(m, x, y, z0, z1, .15)


def axle_beam(m, z):
    """Side beams that carry the axle, with bronze where it turns."""
    for s in (-1, 1):
        if m.near(3):
            m.box((.12, 1.60, .19), (s * SIDE, 0, z), "oak", along="y", bevel=.014 if m.near(1) else 0, skip="yY")
        if m.near(1):
            m.tube((s * .74, 0, z), (s * .945, 0, z), .078, sides=8, strip="bronze")
            for t in (-1, 1):
                m.box((.136, .05, .206), (s * SIDE, t * .17, z), "iron", along="z", bevel=0)


def port(m, y, name):
    """The end of a belt at the tower: y = -1 goods come in, y = 1 goods go out. Both run north."""
    s = np.sign(y)
    way = ((0, y), (0, y * .82)) if s < 0 else ((0, y * .82), (0, y))
    stub(m, *way, name)
    short_boards(m, (0, min(y, y * .775)), (0, max(y, y * .775)))
    if m.near(2):
        m.box((1.60, .10, .11), (0, s * SIDE, .79), "oak_dark", along="x", bevel=0, skip="xX")


def make_foot(m):
    """Lowest 2 m of the lift. The tower above it starts at 2 m."""
    if m.lod == 3:
        frame(m, 0)
        return m.box((.95, .3, .2), (0, -.85, .95), "belt", skip="zY")
    frame(m, 0, arches="")
    frame(m, 1, skip="SEW")
    axle_beam(m, FOOT_AXLE)
    for x in (-SIDE, SIDE):
        for y in (-SIDE, SIDE):
            if m.near(2):
                m.box((.27, .27, .16), (x, y, .08), "stone", tint=(.74, .71, .66), bevel=.022 if m.near(1) else 0, skip="z", taper=.88)
        if m.near(2):
            for t in (-1, 1):
                m.beam((x, t * .78, .16), (x, t * .10, .92), .08, .11, "oak_dark", bevel=0, skip="xX")
    port(m, -1, "surface_in")
    comb(m, -WHEEL, -1)
    m.box((.075, .09, .93), (0, -WHEEL, .465), "oak", along="z", bevel=0, skip="zZ")
    if m.near(1):
        m.box((.2, .22, .05), (0, -WHEEL, .025), "stone", bevel=0, skip="z")
    rope_wheels(m, FOOT_AXLE, "foot_wheel")
    n = 12 if m.near(1) else 6 if m.near(2) else 3
    rope_line(m, [(WHEEL, 2.0)] + [(WHEEL * math.cos(math.pi * i / n), FOOT_AXLE - WHEEL * math.sin(math.pi * i / n)) for i in range(n + 1)] + [(-WHEEL, 2.0)])
    if m.near(2):
        q = lift_drive(m, -.85, FOOT_AXLE, 12)
        gear_board(m, q)
    m.point("port_in", (0, -1, 1), (0, -1, 0))


def gear_board(m, q):
    """Board on the east side that holds the axles of the small wheels."""
    s = np.sign(q[0])
    if m.near(1):
        m.box((.07, .80, .13), (.70, s * .46, q[1]), "oak_dark", along="y", bevel=.01)
        for y in (s * .10, s * .80):
            m.box((.22, .07, .09), (.77, y, q[1]), "oak", along="x", bevel=0)


def make_mid(m):
    """One metre of tower, to be stacked."""
    frame(m, 0)
    if m.near(3):
        rope_line(m, [(-WHEEL, 0), (-WHEEL, 1)], "rope_up")
        rope_line(m, [(WHEEL, 1), (WHEEL, 0)], "rope_down")


def make_head(m):
    """Top of the lift. The belt leaves in the north, 1 m above the origin."""
    if m.lod == 3:
        for x in (-SIDE, SIDE):
            for y in (-SIDE, SIDE):
                post(m, x, y, 0, 2.4, .15)
        m.box((.95, .3, .2), (0, .85, .95), "belt", skip="zy")
    else:
        frame(m, 0)
        frame(m, 1, skip="N", arches="SN")
        for x in (-SIDE, SIDE):
            for y in (-SIDE, SIDE):
                tower_post(m, x, y, 2, 2.36)
            m.box((.17, 1.90, .15), (x, 0, 2.40), "oak_dark", along="y", bevel=.014 if m.near(1) else 0)
            if m.near(2):
                for t in (-1, 1):
                    m.beam((x, t * .80, 1.86), (x, t * .32, 2.34), .075, .10, "oak_dark", bevel=0, skip="xX")
                    m.beam((x, t * .80, 1.12), (x, t * .14, 1.44), .075, .10, "oak_dark", bevel=0, skip="xX")
        axle_beam(m, HEAD_AXLE)
        port(m, 1, "surface_out")
        comb(m, WHEEL, 1)
        if m.near(2):
            m.beam((0, .84, .10), (0, .56, .94), .07, .09, "oak", bevel=0, skip="xX")
        rope_wheels(m, HEAD_AXLE, "head_wheel")
        n = 12 if m.near(1) else 6 if m.near(2) else 3
        rope_line(m, [(-WHEEL, 0)] + [(-WHEEL * math.cos(math.pi * i / n), HEAD_AXLE + WHEEL * math.sin(math.pi * i / n)) for i in range(n + 1)] + [(WHEEL, 0)])
        if m.near(2):
            q = lift_drive(m, .85, HEAD_AXLE, 24)
            gear_board(m, q)
        for s in (-1, 1):                               # gables, boarded, with the mark of the guild
            y = s * .86
            tri = [vec(-.92, y, 2.42), vec(.92, y, 2.42), vec(0, y, 3.22)]
            for f in (-1, 1) if m.near(2) else (s,):
                m.face(orient(tri, (0, f, 0)), "planks", (0, 0, 1), (.8, .76, .7) if f == s else (.45, .42, .38))
            if m.near(2):
                m.box((1.86, .13, .13), (0, y, 2.41), "oak", along="x", bevel=.012 if m.near(1) else 0)
                for t in (-1, 1):
                    m.beam((t * 1.0, s * .985, 2.36), (0, s * .985, 3.27), .05, .13, "oak_dark", bevel=0)
            if m.near(1):
                with m.at((0, y + s * .02, 2.74)):
                    cog(m, .17, 12, .06, "y", .05, hub=0, strip="oak_dark", tooth="oak")
                    m.tube((0, -.045, 0), (0, .045, 0), .07, sides=8, strip="bronze")
    with m.at((0, 0, 0), (0, 0, 1), 90):
        m.roof(1.94, 2.0, 2.40, 3.27, "wood", course=.25, thick=.035)
    m.point("port_out", (0, 1, 1), (0, 1, 0))


def make_tray(m):
    """Hooked tray of the lift; origin = middle of the carrying surface. The engine moves it along the ropes:
    up at y = -.5, down at y = .5, always level, rope clamps .34 above the origin."""
    if not m.near(2):
        return m.box((.80, .46, .05), (0, 0, -.03), "oak_dark", along="x", skip="zxXyY" if m.lod == 3 else "xX")
    m.tube((-ROPE - .03, 0, HANG), (ROPE + .03, 0, HANG), .022, sides=6, strip="iron", caps=m.near(1))
    for s in (-1, 1):
        if m.near(1):
            m.box((.05, .07, .10), (s * ROPE, 0, HANG), "iron", along="z", bevel=0)
            m.tube((s * .37 - .03, 0, HANG), (s * .37 + .03, 0, HANG), .04, sides=6, strip="iron")
        for t in (-1, 1) if m.near(1) else (0,):        # hook of bent iron
            m.beam((s * .37, 0, HANG), (s * .37, t * .19, -.02), .014, .035, "iron", bevel=0, up=(1, 0, 0), skip="xX")
        m.box((.05, .46, .05), (s * .37, 0, -.025), "oak_dark", along="y", bevel=0)
        for d in (-.16, 0, .16) if m.near(2) else (0,):
            m.box((.30, .05, .035), (s * .205, d, -.0175), "oak", along="x", bevel=0, skip="X" if s > 0 else "x")


def make_shaft(m):
    """Two metres of Oak Driveshaft with its bearing post. Origin on the ground, axle at 1.5 m along x."""
    with m.part("shaft", (0, 0, 1.5), last_lod=1, motion="spin", axis="x", turns=1.0):
        m.tube((-1, 0, 0), (1, 0, 0), .1, sides=10, strip="oak_dark", caps=m.lod == 0, vary=0)
        for x in (-.94, .94):
            if m.near(1):
                m.ring(.095, .118, .08, 10, "iron", "x", z=x)
    if m.near(3):
        m.bearing((0, 0, 1.5), "x", .1, foot=0)


MODELS = {"belt_1": (make, None), "belt_4": (lambda m: make(m, 4), None), "belt_leg": (make_leg, None), "belt_1_slope": (make_slope, None),
          "belt_1_curve": (make_curve, None), "belt_1_curve_left": (lambda m: make_curve(m, -1), None), "splitter": (make_splitter, None), "merger": (make_merger, None),
          "lift_1_foot": (make_foot, None), "lift_1_mid": (make_mid, None), "lift_1_head": (make_head, None),
          "lift_1_tray": (make_tray, None),
          "shaft_1": (make_shaft, None)}
