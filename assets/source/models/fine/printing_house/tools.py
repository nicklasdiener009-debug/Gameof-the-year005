"""Shapes that several areas of the printing house share: things that move by the laws of plan.py, screws, cams with a
groove, crooks that carry the rail, printed sheets."""
import sys

import kit
from kit import *
from hearth.drive import (box, plate, lathe, tube, gear, bolt, nut, nail, wedge, stack, stopped, band, twist, forged_arch, curved_spokes,
                          rivet, bent, hull, long_hole, oil_cup, collar, bevel, arch_bar, smooth)
from parts.shared import SIDE, FRONT, many, flat, timber, bracket, drawn, scroll, mitred, shoe, peg, finer, clipped, area, arch_outline
from printing_house import plan as P

QUARTER = turned(0, 0, pi / 2)
if "make" in sys.modules:               # a hall of 14 m needs shade points only every 20 cm, not every 9
    sys.modules["make"].GRID = .20
SW, SE = -1, 1


def rod(surface, a, b, radius, sides=16, edge=0, **more):
    return kit.rod(surface, a, b, radius, sides, edge, **more)


def sweep(surface, path, section, **more):
    return kit.sweep(surface, path, section, **{"round_": 2, **more})


@contextmanager
def by_law(name, place, **does):
    """A moving node that stands where the law puts it at T 0. `place` is the function of T that moves.py uses too. It may
    be opened again to add to it."""
    m = place(0)
    if name in nodes:
        with placed(m.translation[:], m.to_3x3().to_4x4()):
            kit._state["node"] = name
            try:
                yield
            finally:
                kit._state["node"] = ""
        return
    with moving(name, m.translation[:], m.to_3x3().to_4x4(), law=1, **does):
        yield


def loft(surface, rings, closed=False, caps=True, edge=0, **more):
    n, m = len(rings[0]), len(rings)
    faces = [(i * n + q, i * n + (q + 1) % n, (i + 1) % m * n + (q + 1) % n, (i + 1) % m * n + q) for i in range(m if closed else m - 1) for q in range(n)]
    if caps and not closed:
        faces += [tuple(range(n - 1, -1, -1)), tuple(range((m - 1) * n, m * n))]
    mesh = raw([p for ring in rings for p in ring], faces)
    shape = bmesh.new()
    shape.from_mesh(mesh)
    bmesh.ops.recalc_face_normals(shape, faces=shape.faces)
    shape.to_mesh(mesh)
    shape.free()
    return finish(mesh, surface, edge=edge, **{"rounds": 1, **more})


def prism(surface, outline, low, high, edge=.004, **more):
    """An outline in x, y stood up from low to high."""
    return loft(surface, [[(x, y, z) for x, y in outline] for z in (low, high)], edge=edge, **more)


def screw(surface, radius, lead, starts, low, high, deep=.011, around=40):
    """A thread with several starts round z. Its flanks are square with broken edges, as a press screw is cut."""
    pitch = lead / starts
    rows = max(4, round((high - low) / pitch * 8))
    points, faces = [], []

    def out(share):
        share %= 1
        k = min(1, max(0, (abs(share - .5) - .20) / .07))
        return radius - deep * k
    for i in range(rows + 1):
        z = low + (high - low) * i / rows
        run = min(1, (z - low) / pitch, (high - z) / pitch)
        for q in range(around):
            a = 2 * pi * q / around
            r = out((z / lead - q / around) * starts)
            r = radius - deep + (r - radius + deep) * run
            points.append((r * math.cos(a), r * math.sin(a), z))
    for i in range(rows):
        for q in range(around):
            r = (q + 1) % around
            faces.append((i * around + q, i * around + r, (i + 1) * around + r, (i + 1) * around + q))
    faces += [tuple(range(around - 1, -1, -1)), tuple(range(rows * around, (rows + 1) * around))]
    return finish(raw(points, faces), surface, edge=0, grain=2)


def groove_cam(line, thick, reach=None, hub=.05, bore=.02, wide=.044, back="iron_forged", face="bronze", spokes=6):
    """A cam round z: a pierced iron disc with two bronze rails on its upper side, the groove for the roller between them.
    `line` is the middle of the groove."""
    n = len(line)
    normal = []
    for i, p in enumerate(line):
        d = (V(line[(i + 1) % n]) - V(line[i - 1])).normalized()
        normal.append(V((d.y, -d.x)))
    if sum(V(p).dot(q) for p, q in zip(line, normal)) < 0:
        normal = [-q for q in normal]

    def moved_(by):
        return [(p[0] + q.x * by, p[1] + q.y * by) for p, q in zip(line, normal)]
    h, w = wide / 2, .020
    far = max(math.hypot(*p) for p in line) + h + w
    near = min(math.hypot(*p) for p in line) - h - w
    disc = thick * .45
    holes = [circle(bore, 24)]
    a0, b0 = hub * 1.25, near - .02
    if b0 - a0 > .05:                                             # openings like church windows between the spokes
        for i in range(spokes):
            a = 2 * pi * (i + .5) / spokes
            half = pi / spokes - .030 / b0
            ring = [(b0 * math.cos(a + half * (k / 3 - 1)), b0 * math.sin(a + half * (k / 3 - 1))) for k in range(7)]
            ring += [(a0 * 1.25 * math.cos(a + half * .5), a0 * 1.25 * math.sin(a + half * .5)), (a0 * math.cos(a), a0 * math.sin(a)), (a0 * 1.25 * math.cos(a - half * .5), a0 * 1.25 * math.sin(a - half * .5))]
            holes.append(ring)
    plate(back, circle(reach or far, 72), disc, (0, 0, disc / 2), holes=holes, edge=.002)
    for outer, inner in ((moved_(h + w), moved_(h)), (moved_(-h), moved_(-h - w))):
        plate(face, outer, thick - disc, (0, 0, disc + (thick - disc) / 2), holes=[inner], edge=.0015)
    for i in range(0, n, max(1, n // 16)):
        q = V(line[i]) + normal[i] * (h + w / 2)
        rivet((q.x, q.y, thick), None, .006, "steel")
    lathe(back, [(bore, -thick * .4), (hub * .9, -thick * .4), (hub, -thick * .2), (hub, thick * 1.1), (hub * .9, thick * 1.3), (bore, thick * 1.3), (bore, -thick * .4)], sides=24)


def crook(x, y, high, reach, foot=P.FLOOR, thick=.034):
    """A forged post like a shepherd's crook: it stands beside the line and holds the rail from above.
    reach: from the post to the rail along y; high: underside of the crook over the rail."""
    s = 1 if reach > 0 else -1
    a = abs(reach) / 2
    path = [V((x, y, foot + .10 + (high - a - foot - .10) * i / 12)) for i in range(13)]
    path += [V((x, y + s * a * (1 - math.cos(t)), high - a + a * math.sin(t) * 1.35)) for t in (pi * i / 14 for i in range(1, 15))]
    tail = scroll(path[-1] + V((0, 0, -.004)), (0, 0, -1), (0, s, 0), .034, 1.1, 14, .45)
    long = len(path) + len(tail)
    drawn("iron_forged", path + tail, [(thick / 2 * p, thick / 2 * q) for p, q in ((-1, -.6), (-.6, -1), (.6, -1), (1, -.6), (1, .6), (.6, 1), (-.6, 1), (-1, .6))],
          lambda t: 1.0 - .52 * max(0, t - 12 / long) / (1 - 12 / long))
    lathe("iron_forged", [(0, 0), (.085, 0), (.085, .010), (.060, .018), (.034, .040), (.030, .085), (.026, .110), (0, .110)], (x, y, foot), sides=20)
    for i in range(4):
        q = pi / 4 + pi / 2 * i
        bolt((x + .064 * math.cos(q), y + .064 * math.sin(q), foot + .015), None, .016)
    for z in (foot + .62, (foot + high) * .5, high - a - .04):
        lathe("iron_forged", [(.014, -.018), (.024, -.018), (.028, -.012), (.028, .012), (.024, .018), (.014, .018)], (x, y, z), sides=12)
    # a leaf that grows out of the bend
    leaf_ = [V((x, y + s * a * (1 - math.cos(t)) * .1 - s * .010, high - a - .02 + .05 * t)) for t in (0,)]
    curl = scroll((x, y - s * .012, high - a + .02), (0, 0, 1), (0, -s, 0), .050, .95, 14, .35)
    drawn("iron_forged", leaf_ + curl, rect(.016, .008), lambda t: 1 - .5 * t)


# ------------------------------------------------------------------------------------------------ sheets

def paper(wide=P.SHEET[0], high=P.SHEET[1], bend=0.0, thick=.0012):
    """A sheet in x, y with its middle at 0, printed side up (z). bend: how far its middle stands back."""
    nx, ny = (6, 5) if bend else (1, 1)
    points, faces = [], []

    def z(x, y):
        return bend * ((2 * x / wide) ** 2 - .4 + .5 * (2 * y / high) * (2 * x / wide) * .4) if bend else 0
    for side_ in (1, -1):
        for j in range(ny + 1):
            for i in range(nx + 1):
                x, y = wide * (i / nx - .5), high * (j / ny - .5)
                points.append((x, y, z(x, y) + side_ * thick / 2))
    n = (nx + 1) * (ny + 1)
    for j in range(ny):
        for i in range(nx):
            a = j * (nx + 1) + i
            faces += [(a, a + 1, a + nx + 2, a + nx + 1), (n + a, n + a + nx + 1, n + a + nx + 2, n + a + 1)]
    rim = [i for i in range(nx + 1)] + [j * (nx + 1) + nx for j in range(1, ny + 1)] + [ny * (nx + 1) + i for i in range(nx - 1, -1, -1)] + [j * (nx + 1) for j in range(ny - 1, 0, -1)]
    faces += [(rim[k], n + rim[k], n + rim[(k + 1) % len(rim)], rim[(k + 1) % len(rim)]) for k in range(len(rim))]
    finish(raw(points, faces), "paper", edge=0)
    return z


def page(seed, z=lambda x, y: 0, up=.0010, side_=1, ink="iron_cast", wide=P.SHEET[0], high=P.SHEET[1], raised=0.0):
    """What is printed: two columns of lines broken into words, a red initial, now and then a woodcut. Lies on `side_` of a
    sheet; with `raised` it is the type that prints it."""
    rnd = random.Random(seed * 131 + 7)
    points, faces, red = [], [], ([], [])

    def patch(x0, x1, y0, y1, store=None):
        ps, fs = store or (points, faces)
        steps = max(1, int((x1 - x0) / .10)) if not raised else 1
        for k in range(steps):
            a, b = x0 + (x1 - x0) * k / steps, x0 + (x1 - x0) * (k + 1) / steps
            i = len(ps)
            low = [(x, y, z(x, y) + side_ * up) for x, y in ((a, y0), (b, y0), (b, y1), (a, y1))]
            if raised:
                ps += [(x, y, q - raised) for x, y, q in low] + low
                fs += [(i + 4, i + 5, i + 6, i + 7)] + [(i + q, i + (q + 1) % 4, i + 4 + (q + 1) % 4, i + 4 + q) for q in range(4)]
            else:
                ps += low
                fs.append((i, i + 1, i + 2, i + 3)[::side_])
    rows, col, gap = 22, wide * .385, wide * .05
    top = high / 2 - .075
    line = (high - .15) / rows
    patch(-col * .72, col * .72, top + .012, top + .030)          # the head line
    wood = rnd.random() < .45
    where = rnd.choice((-1, 1))
    for c in (-1, 1):
        left = -gap / 2 - col if c < 0 else gap / 2
        for r in range(rows):
            y1 = top - line * r - .012
            x = left
            if c == -1 and r < 4:                                # room for the initial
                x += .085
            if wood and c == where and 6 <= r < 15:
                continue
            end = left + col * (rnd.uniform(.35, .8) if rnd.random() < .12 else 1)
            while x < end - .02:
                long = min(rnd.choice((.022, .036, .050, .068)), end - x)
                patch(x, x + long, y1 - line * .52, y1)
                x += long + .009
    x0, y1 = -gap / 2 - col, top - .012
    for a, b, c, d in ((0, .070, 0, .010), (0, .070, .088, .098), (0, .010, .010, .088), (.060, .070, .010, .088), (.026, .044, .022, .076)):
        patch(x0 + a, x0 + b, y1 - d, y1 - c, red)
    if wood:                                                      # a woodcut: a gear in a frame
        left = -gap / 2 - col if where < 0 else gap / 2
        hi, lo = top - line * 6 - .012, top - line * 15 + .010
        for a, b, c, d in ((left, left + col, hi - .007, hi), (left, left + col, lo, lo + .007), (left, left + .007, lo, hi), (left + col - .007, left + col, lo, hi)):
            patch(a, b, c, d)
        mx, my, q = left + col / 2, (hi + lo) / 2, min(col, hi - lo) * .40
        base = len(points)
        teeth = [(mx + r * math.cos(a), my + r * math.sin(a)) for i in range(12) for f, r in ((-.3, .8), (-.18, 1), (.18, 1), (.3, .8)) for a in (2 * pi * (i + f) / 12,) for r in (r * q,)]
        inner = [(mx + q * .52 * math.cos(2 * pi * i / 48 - .15), my + q * .52 * math.sin(2 * pi * i / 48 - .15)) for i in range(48)]
        points += [(x, y, z(x, y) + side_ * up) for x, y in teeth + inner]
        faces += [(base + i, base + (i + 1) % 48, base + 48 + (i + 1) % 48, base + 48 + i)[::side_] for i in range(48)]
    finish(raw(points, faces), ink, edge=0)
    finish(raw(*red), "bronze" if raised else "brick_fire", edge=0)


def printed(seed, bend=.018):
    """A dry page as it hangs in the line, printed on its face; the ink shows through a little on its back."""
    z = paper(bend=bend)
    page(seed, z)
    page(seed + 50, z, side_=-1, ink="lead")
