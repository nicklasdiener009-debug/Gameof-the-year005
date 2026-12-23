"""The abbey church: a nave open to the sky under its ribs, two roofed aisles, a vaulted choir, and the clock that fell in it.

Heights that several pieces share stand here. The box walls end at 12 m; everything above is only seen.
"""
from random import Random

from mathutils.geometry import tessellate_polygon

from kit import *
from kit import raw
from shared import block, lantern, opening, paved, reveal, stairheads, wall_parts
from stage import dresses, piece

T = .7                  # half the thickness of the outer walls
EAVE = 12.6             # top of the outer walls, foot of the gables and roofs
CAPITAL = 6.6           # where the arches from pillar to pillar begin
UPPER = 13.0            # foot of the clerestory
HEAD = 21.0             # its top, where it still stands
SPAN = 25.8             # clear width between the pillars of the nave
SPRING, SHARP = 9.5, .6  # the ribs over it
APEX = 29.4             # tip of the great gables
SLOPE = (APEX - HEAD - .4) / 15.2


def per_metre(area, more=1.0):
    """The limits of DESIGN.md for a wall bay, for a piece that covers so many square metres."""
    return tuple(int(n * area / 16 * more) for n in (1500, 300, 60, 12))


# ------------------------------------------------------------------------------------------------ shapes

def many(surface, polygons):
    """Flat polygons as one part, each with its picture laid in metres as `face` lays it."""
    points, faces, uv = [], [], []
    for polygon in polygons:
        polygon = [V(p) for p in polygon]
        normal = sum(((polygon[i] - polygon[0]).cross(polygon[i + 1] - polygon[0]) for i in range(1, len(polygon) - 1)), V())
        if normal.length < 1e-9:
            continue
        normal.normalize()
        up = V((0, 0, 1)) if abs(normal.z) < .9 else V((0, 1, 0))
        across = up.cross(normal).normalized()
        up = normal.cross(across)
        faces.append(tuple(range(len(points), len(points) + len(polygon))))
        points += polygon
        uv += [(p.dot(across), p.dot(up)) for p in polygon]
    if not faces:
        return None
    mesh = raw(points, faces)
    mesh.uv_layers.new(name="UVMap").data.foreach_set("uv", [c for one in uv for c in one])
    return finish(mesh, surface, edge=0, uv=False)


def sheet(surface, outline, y, side, holes=()):
    """A flat face of any outline (x, z) at `y` with holes, looking to -y (side -1) or +y."""
    rings = [[V((x, z, 0)) for x, z in ring] for ring in (outline, *holes)]
    points = [p for ring in rings for p in ring]
    faces = []
    for a, b, c in tessellate_polygon(rings):
        turn = (points[b] - points[a]).cross(points[c] - points[a]).z
        if abs(turn) > 1e-9:
            faces.append((a, b, c) if turn * -side > 0 else (a, c, b))
    mesh = raw([(p.x, y, p.y) for p in points], faces)
    layer = mesh.uv_layers.new(name="UVMap")
    for loop in mesh.loops:
        p = points[loop.vertex_index]
        layer.data[loop.index].uv = (-side * p.x, p.y)
    return finish(mesh, surface, edge=0, uv=False)


def area_of(ring):
    return sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(ring, ring[1:] + ring[:1])) / 2


def body(surface, outline, y0, y1, holes=(), rim="", leave=None):
    """A wall of any outline. rim: surface of its edges; leave(a, b) True leaves an edge without one."""
    sheet(surface, outline, y0, -1, holes)
    sheet(surface, outline, y1, 1, holes)
    edges = []
    for ring, way in ((outline, 1), *((h, -1) for h in holes)):
        ring = list(ring)
        if area_of(ring) * way < 0:
            ring.reverse()
        for a, b in zip(ring, ring[1:] + ring[:1]):
            if not (leave and leave(a, b)) and math.dist(a, b) > 1e-4:
                edges.append([(a[0], y0, a[1]), (b[0], y0, b[1]), (b[0], y1, b[1]), (a[0], y1, a[1])])
    many(rim or surface, edges)


def less(section, level):
    """Fewer points of a moulding for the further levels."""
    want = (len(section), 4, 3, 2)[level]
    if want >= len(section):
        return section
    return [section[round(i * (len(section) - 1) / (want - 1))] for i in range(want)]


def mould(surface, line, section, side=-1, stones=0, closed=False, ring=False, gap=0.0, turn=None):
    """A moulding along a line (x, z). section: [(outwards, proud)]: to the left of the line, and out of the wall towards
    the viewer at -y (side -1) or +y. closed: the section is a whole bar; ring: the line returns to its start.
    stones: in how many parts it is made, each with its own tone."""
    line = [V((x, z)) for x, z in line]
    long = len(line)
    off = []
    for i in range(long):
        a = line[i] - line[i - 1] if ring or i else line[1] - line[0]
        b = line[(i + 1) % long] - line[i] if ring or i < long - 1 else line[-1] - line[-2]
        a, b = a.normalized(), b.normalized()
        na, nb = V((-a.y, a.x)), V((-b.y, b.x))
        m = (na + nb).normalized() if (na + nb).length > 1e-6 else na
        off.append(m / max(.45, m.dot(na)))
    last = long if ring else long - 1
    each = max(1, round(last / stones)) if stones else last
    outline = section + section[:1] if closed else section
    count = len(outline)
    run = [0]
    for a, b in zip(outline, outline[1:]):
        run.append(run[-1] + math.dist(a, b))
    for first in range(0, last, each):
        ids = [i % long for i in range(first, min(first + each, last) + 1)]
        points, way = [], [0]
        for k, i in enumerate(ids):
            shift = V((0, 0))
            if gap and stones:
                if k == 0:
                    shift = (line[ids[1]] - line[i]).normalized() * gap / 2
                elif k == len(ids) - 1:
                    shift = (line[ids[-2]] - line[i]).normalized() * gap / 2
            if k:
                way.append(way[-1] + (line[i] - line[ids[k - 1]]).length)
            for o, proud in outline:
                p = line[i] + off[i] * o + shift
                points.append((p.x, side * proud, p.y))
        faces, uvs = [], []
        du, dv = dice().random() * 5, dice().random() * 5
        for k in range(len(ids) - 1):
            for q in range(count - 1):
                quad = [(k, q), (k + 1, q), (k + 1, q + 1), (k, q + 1)]
                if side > 0:
                    quad.reverse()
                faces.append(tuple(a * count + b for a, b in quad))
                uvs += [(run[b] + du, way[a] + dv) for a, b in quad]
        if closed and not ring:
            for k, turn_ in ((0, 1), (len(ids) - 1, -1)):
                if stones and not gap and 0 < first + k < last:
                    continue
                cap = list(range(count - 1))[::-turn_ * side * -1]
                faces.append(tuple(k * count + b for b in cap))
                uvs += [(outline[b][0] + du, outline[b][1] + dv) for b in cap]
        mesh = raw(points, faces)
        mesh.uv_layers.new(name="UVMap").data.foreach_set("uv", [c for one in uvs for c in one])
        finish(mesh, surface, turn, edge=0, uv=False)


def bar(wide, back, front, level):
    """The section of a tracery bar whose middle runs on the line: a chamfered rib standing out of the glass."""
    w = wide / 2
    if level > 1:
        return [(-w, back), (-w, front), (w, front), (w, back)]
    return [(-w, back), (-w, back + (front - back) * .45), (-w * .35, front), (w * .35, front), (w, back + (front - back) * .45), (w, back)]


def ring_line(radius, middle, sides):
    """A circle that runs so that `outwards` is outwards."""
    return [(middle[0] + radius * math.sin(2 * pi * i / sides), middle[1] + radius * math.cos(2 * pi * i / sides)) for i in range(sides)]


def clipped(polygon, region):
    """What of a polygon lies in a convex region that runs against the clock."""
    for a, b in zip(region, region[1:] + region[:1]):
        out = []
        inside = lambda p: (b[0] - a[0]) * (p[1] - a[1]) - (b[1] - a[1]) * (p[0] - a[0])
        for p, q in zip(polygon, polygon[1:] + polygon[:1]):
            u, v = inside(p), inside(q)
            if u >= 0:
                out.append(p)
            if u * v < 0:
                t = u / (u - v)
                out.append((p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t))
        polygon = out
        if len(polygon) < 3:
            return []
    return polygon


def glass(region, y, side, level, keep=None, broken=.08, wide=.30, high=.42, seed=1, dark=True):
    """Leaded glass: small panes, each leaning a little its own way, on a dark ground; some are gone."""
    if area_of(region) < 0:
        region = region[::-1]
    if level:
        sheet("slate", region, y, side)
        return
    if dark:
        sheet("iron_cast", region, y - side * .035, side)
    luck = Random(seed)
    xs, zs = [p[0] for p in region], [p[1] for p in region]
    panes = []
    lead = .012
    holes = [(luck.uniform(min(xs), max(xs)), luck.uniform(min(zs), max(zs)), luck.uniform(.2, .75)) for _ in range(round(broken * 40))]
    for i in range(int((max(xs) - min(xs)) / (wide / 2)) + 3):
        for j in range(int((max(zs) - min(zs)) / high) + 3):
            x, z = min(xs) + i * wide / 2, min(zs) + (j + (i % 2) / 2) * high
            if (keep and not keep(x, z)) or luck.random() < broken * .5 or any(math.dist((x, z), h[:2]) < h[2] for h in holes):
                continue
            pane = clipped([(x - wide / 2 + lead, z), (x, z - high / 2 + lead), (x + wide / 2 - lead, z), (x, z + high / 2 - lead)], region)
            if len(pane) > 2 and abs(area_of(pane)) > .002:
                a, b = luck.gauss(0, .035), luck.gauss(0, .035)
                points = [(p, y + (p - x) * a + (q - z) * b, q) for p, q in pane]
                panes.append(points if side < 0 else points[::-1])
    for k in range(3):
        many("slate", panes[k::3])


def ragged(a, b, seed=1, course=.40, long=.65):
    """The broken end of masonry from a to b (x, z), in the steps of its courses; without its two ends."""
    luck, out = Random(seed), []
    n = max(1, round(abs(b[1] - a[1]) / course))
    x, z = a
    for k in range(n):
        t = (k + 1) / n
        to = a[0] + (b[0] - a[0]) * t + (luck.uniform(-.5, .5) * long if k < n - 1 else 0)
        to = min(max(to, min(a[0], b[0])), max(a[0], b[0]))
        if b[1] > a[1]:
            out += [(x, a[1] + (b[1] - a[1]) * t), (to, a[1] + (b[1] - a[1]) * t)]
        else:
            out += [(to, z), (to, a[1] + (b[1] - a[1]) * t)]
        x, z = to, a[1] + (b[1] - a[1]) * t
    return [p for i, p in enumerate(out) if (i == 0 or math.dist(p, out[i - 1]) > 1e-4) and math.dist(p, a) > 1e-4 and math.dist(p, b) > 1e-4]


def drawn(surface, outline, x0, x1, ends=True):
    """An outline in y, z (against the clock as seen from +x) drawn out along x."""
    many(surface, [[(x0, ya, za), (x1, ya, za), (x1, yb, zb), (x0, yb, zb)] for (ya, za), (yb, zb) in zip(outline, outline[1:])])
    if ends:
        ring = [V((y, z, 0)) for y, z in outline]
        for x, way in ((x1, 1), (x0, -1)):
            faces = []
            for a, b, c in tessellate_polygon([ring]):
                turn = (ring[b] - ring[a]).cross(ring[c] - ring[a]).z
                if abs(turn) > 1e-9:
                    faces.append([(x, ring[i].x, ring[i].y) for i in ((a, b, c) if turn * way > 0 else (a, c, b))])
            many(surface, faces)


def course(level, x0, x1, z, y=-T, side=-1, deep=.14, high=.24, surface="stone_cut"):
    """A string course: sloping top, hollow below, in stones of about a metre and a quarter."""
    if level > 2:
        return
    out = [(0, 0), (deep * .35, high * .15), (deep * .55, high * .42), (deep, high * .5), (deep, high * .66), (0, high)]
    out = less(out, level) if level else out
    if level == 1:
        out = [(0, 0), (deep, high * .45), (deep, high * .66), (0, high)]
    n = max(1, round((x1 - x0) / 1.25)) if level == 0 else 1
    for k in range(n):
        a, b = x0 + (x1 - x0) * k / n, x0 + (x1 - x0) * (k + 1) / n
        rows = [[(a, y + side * p, z + q), (b, y + side * p, z + q), (b, y + side * r, z + s), (a, y + side * r, z + s)] for (p, q), (r, s) in zip(out, out[1:])]
        many(surface, rows if side < 0 else [r[::-1] for r in rows])
    for x, way in ((x0, 1), (x1, -1)):
        ring = [(x, y + side * p, z + q) for p, q in out]
        many(surface, [ring[::-1] if way * side < 0 else ring])


def column(surface, x, y, z0, z1, r, sides=8, foot=0.0, head=0.0, start=0.0):
    """A shaft with a moulded foot and head of these heights."""
    line = [(r, z0)]
    if foot:
        line = [(r * 1.55, z0), (r * 1.55, z0 + foot * .45), (r * 1.2, z0 + foot * .62), (r * 1.35, z0 + foot * .8), (r, z0 + foot)]
    if head:
        line += [(r, z1 - head), (r * 1.25, z1 - head * .94), (r * 1.02, z1 - head * .86), (r * 1.1, z1 - head * .6), (r * 1.65, z1 - head * .28), (r * 1.7, z1)]
    else:
        line += [(r, z1)]
    lathe(surface, line, (x, y, 0), sides=sides, start=start, end=start + 2 * pi)


def eight(surface, profile, place=(0, 0, 0), heights=None):
    """A tower of eight flat sides: [(radius, z)]. heights: the top of each side, for a broken one."""
    n = pi / 8
    corner = [V((math.cos(n + pi / 4 * k), math.sin(n + pi / 4 * k), 0)) for k in range(9)]
    here, up = V(place), V((0, 0, 1))
    faces = [[here + corner[k] * r0 + up * z0, here + corner[k + 1] * r0 + up * z0, here + corner[k + 1] * r1 + up * z1, here + corner[k] * r1 + up * z1]
             for (r0, z0), (r1, z1) in zip(profile, profile[1:]) for k in range(8)]
    if heights:
        r0, z0 = profile[-1]
        for k in range(8):
            a, b, h, g = here + corner[k] * r0, here + corner[k + 1] * r0, heights[k], heights[(k + 1) % 8]
            faces += [[a + up * z0, b + up * z0, b + up * h, a + up * h], [a + up * h, b + up * h, here + up * h]]
            side = [b + up * h, b + up * g, here + up * g, here + up * h]
            faces.append(side if g < h else side[::-1])
    many(surface, faces)


def strokes(surface, middle, r0, r1, wide, y, side, count=12, thick=.05, edge=0.0, tips=True):
    """The hour strokes round a dial that stands in x, z."""
    for k in range(count):
        a = 2 * pi * k / count
        d, q = V((math.sin(a), math.cos(a))), V((math.cos(a), -math.sin(a)))
        ring = [d * r0 + q * wide * .32, d * r0 - q * wide * .32, d * r1 - q * wide / 2, d * (r1 + wide * .6), d * r1 + q * wide / 2] if tips else [d * r0 + q * wide / 2, d * r0 - q * wide / 2, d * r1 - q * wide / 2, d * r1 + q * wide / 2]
        plate(surface, [(p.x + middle[0], p.y + middle[1]) for p in ring], thick, (0, y, 0), X90, edge=edge, rounds=1)


def cog(surface, teeth, module, thick, place=(0, 0, 0), turn=None, spokes=0, hub=None, rim=None, bore=0.0, fine=0):
    """A toothed wheel round z with few triangles: for wheels that are ornament or lie far above. fine 1 gives it round edges."""
    r = teeth * module / 2
    outline = [(q * math.cos(a), q * math.sin(a)) for i in range(teeth) for f, q in ((-.30, r - 1.1 * module), (-.15, r + module), (.15, r + module), (.30, r - 1.1 * module))
               for a in (2 * pi * (i + f) / teeth,)]
    hub, inner, holes = hub or r * .24, r - (rim or module * 2.2) - module, []
    if spokes:
        w = max(.03, r * .06)
        bend = max(1, round(12 / spokes))
        for i in range(spokes):
            a, b = 2 * pi * i / spokes, 2 * pi * (i + 1) / spokes
            d1, d0 = math.asin(w / inner), math.asin(min(.9, w / hub / 1.1))
            hole = [(inner * math.cos(q), inner * math.sin(q)) for j in range(bend + 1) for q in (a + d1 + (b - a - 2 * d1) * j / bend,)]
            holes.append([*hole, *((hub * 1.1 * math.cos(q), hub * 1.1 * math.sin(q)) for q in (b - d0, a + d0))])
    with placed(place, turn):
        plate(surface, outline, thick, holes=holes, edge=.008 if fine else 0, rounds=1)
        if not bore:
            sides = max(8, min(24, teeth // 2))
            lathe(surface, [(hub, -thick * .8), (hub, thick * .8), (hub * .5, thick * 1.0), (0, thick * 1.0)], sides=sides)
            lathe(surface, [(0, -thick * 1.0), (hub * .5, -thick * 1.0), (hub, -thick * .8)], sides=sides)


# ------------------------------------------------------------------------------------------------ outer walls

def sunk_arches(level, x0, x1):
    """The old arcade of the ground floor, now in the earth to its shoulders: crossing pointed arches, tips at 1.8 m."""
    if level > 1:
        return
    n = max(2, round((x1 - x0) / 1.25))
    step = (x1 - x0) / n
    wide = 2 * step - .2
    for k in range(n + 1):
        x = x0 + step * k
        line = [(x + a, b) for a, b in pointed(wide, -.35, (5, 3)[level], 1.0)]
        # Only what is above the ground and between the ends of the bay.
        line = [p for p in line if p[1] > -.5 and x0 - .01 <= p[0] <= x1 + .01]
        if len(line) > 1:
            front = T + (.10 if k % 2 else .075)
            mould("stone_cut", line, [(0, T), (0, front - .02), (.03, front), (.15, front), (.18, front - .03), (.18, T)] if level == 0 else [(0, T), (.04, front), (.18, T)], stones=len(line) // 2 if level == 0 else 0)
    course(level, x0, x1, 2.2)


def arch_hole(wide, spring, sharp, steps, sill):
    return [(-wide / 2, sill), *pointed(wide, spring, steps, sharp), (wide / 2, sill)]


@piece(tris=per_metre(126))
def great_window(level, broken=0):
    """Ten metres of outer wall with one tall window. A body fits through its middle light only (1.6 wide, 3 to 7 m)."""
    steps = (12, 6, 3, 2)[level]
    clear, spring, sharp, sill = 4.4, 7.0, .8, 3.0
    line = pointed(clear, spring, steps, sharp)
    inner = [(-clear / 2, sill), *line, (clear / 2, sill)]
    light = .8
    wall = [(-5, 0), (5, 0), (5, EAVE), (-5, EAVE)]
    for side, back, deep in ((-1, .22, .56), (1, .42, .38)):
        orders = [(0, back), (0, back + .16), (.05, back + .22), (.16, back + .22), (.16, back + .30), (.24, T - .06), (.36, T - .06), (.44, T)]
        if side > 0:
            orders = [(0, back), (0, back + .14), (.06, back + .18), (.18, back + .18), (.30, T)]
        width = orders[-1][0]
        hole = outward(line, width)
        hole = [(hole[0][0], sill - .32), *hole, (hole[-1][0], sill - .32)]
        sheet("ashlar", wall, side * T, side, [hole])
        jamb = [(-clear / 2, sill - .32), *line, (clear / 2, sill - .32)]
        mould("stone_cut", jamb, less(orders, level), side, stones=(steps + 1) if level == 0 else 0)
        # The sloping sill.
        w = clear / 2 + width
        slope = [[(-w, side * T, sill - .32), (w, side * T, sill - .32), (w, side * back, sill), (-w, side * back, sill)]]
        many("stone_cut", slope if side < 0 else [s[::-1] for s in slope])
        if level < 2:
            hood = outward(line, width + .02)
            hood = [(hood[0][0], spring - .5), *hood, (hood[-1][0], spring - .5)]
            mould("stone_cut", hood, less([(0, T), (0, T + .13), (.08, T + .15), (.17, T)], level), side, stones=(steps + 1) if level == 0 else 0)
            if level == 0:
                for s in (-1, 1):       # small gears end the hood
                    plate("stone_cut", [((.13 if i % 2 else .19) * math.cos(pi * i / 8), (.13 if i % 2 else .19) * math.sin(pi * i / 8)) for i in range(16)], .16, (s * (w + .10), side * (T + .06), spring - .58), X90, edge=0)
        # Glass either side of the open light and in the head.
        if level < 3:
            if level == 0:
                for x0, x1 in ((-clear / 2, -light - .1), (light + .1, clear / 2)):
                    glass([(x0, sill), (x1, sill), (x1, 7.05), (x0, 7.05)], side * back, side, 0, broken=.09 + .12 * broken, seed=3 + broken * 5 + side + int(x0 > 0) * 11)
            if level:
                for part in ([(-clear / 2, sill), (-light, sill), (-light, 7.0), (-clear / 2, 7.0)], [(light, sill), (clear / 2, sill), (clear / 2, 7.0), (light, 7.0)]):
                    sheet("slate", part, side * back, side)
        else:
            for part in ([(-clear / 2, sill), (-light, sill), (-light, 7.0), (-clear / 2, 7.0)], [(light, sill), (clear / 2, sill), (clear / 2, 7.0), (light, 7.0)], [(-clear / 2, 7.0), *line, (clear / 2, 7.0)]):
                sheet("ashlar", part, side * back, side)
        # Tracery: two bars, two pointed heads and a gear of twelve in the point.
        if level < 2:
            front = back + (.20 if side < 0 else .16)
            lines = [((s * .92, sill), (s * .92, 7.55)) for s in (-1, 1)] + [((-.92, 7.08), (.92, 7.08))]
            for a, b in lines:
                mould("stone_cut", [a, b], bar(.24, back - .05, front, level), side)
            for s in (-1, 1):
                small = [(s * 1.53 + a, b) for a, b in pointed(1.22, 7.0, (5, 2)[level], 1.0)]
                mould("stone_cut", small, bar(.13, back - .05, front - .05, level), side)
            c = (0, 8.72)
            sides = (24, 12)[level]
            mould("stone_cut", ring_line(1.10, c, sides), bar(.19, back - .05, front, level), side, ring=True)
            if level == 0:
                mould("stone_cut", ring_line(.30, c, 12), bar(.12, back - .05, front - .03, level), side, ring=True)
                for k in range(12):
                    if broken and k in (3, 4, 8):
                        continue
                    a = 2 * pi * (k + .5) / 12
                    d = V((math.sin(a), math.cos(a)))
                    mould("stone_cut", [(d.x * .3, c[1] + d.y * .3), (d.x * 1.03, c[1] + d.y * 1.03)], bar(.085, back - .05, front - .06, 1), side)
                for z in (4.1, 5.2, 6.3):                       # iron bars that hold the glass
                    for s in (-1, 1):
                        beam("iron_forged", (s * 1.0, side * (back + .04), z), (s * clear / 2, side * (back + .04), z), .035, edge=0)
    # The head has lost its glass and is open: nobody gets up there, and the aisles need its light.
    if level < 3:
        reveal("stone_cut", [(-clear / 2, 7.0), *line, (clear / 2, 7.0)], -.22, .42)
        for a, b in ((-clear / 2, -light), (light, clear / 2)):
            many("stone_cut", [[(a, -.22, 7.0), (b, -.22, 7.0), (b, .42, 7.0), (a, .42, 7.0)]])
        if level == 0:
            for side in (-1, 1):
                region = [(-clear / 2, 7.05), (clear / 2, 7.05), *line[::-1][1:-1]]
                glass(region, side * (.22 if side < 0 else .42), side, 0, lambda x, z: math.dist((x, z), (0, 8.72)) > 1.25, broken=.55, seed=7 + side, dark=False)
    # The open light, right through the wall.
    head = [(-light, 6.35), (-light * .82, 6.72), (-light * .45, 6.93), (0, 7.02), (light * .45, 6.93), (light * .82, 6.72), (light, 6.35)] if level < 2 else [(-light, 7.0), (light, 7.0)]
    through = [(-light, sill), *head, (light, sill)]
    reveal("stone_cut" if level < 3 else "ashlar", through, -.22, .42)
    if level < 3:
        many("stone_cut", [[(-light, -.22, sill), (light, -.22, sill), (light, .42, sill), (-light, .42, sill)]])
    if level < 2:
        for y, side in ((-.40, -1), (.55, 1)):
            for s in (-1, 1):
                corner = [(s * light, 7.0), *[p for p in head if p[0] * s >= -1e-6]]
                sheet("stone_cut", corner, y, side)
    if level < 3:
        sunk_arches(level, -5, 5)
        course(level, -5, 5, 11.35, T, 1, .16, .3)


@piece(tris=per_metre(63))
def blank_bay(level):
    """Five metres of outer wall without a way through: a blind window of two lights, the sunken arches, a corbel table."""
    wall = [(-2.5, 0), (2.5, 0), (2.5, EAVE), (-2.5, EAVE)]
    steps = (9, 5, 2, 1)[level]
    clear, spring, sharp, sill, back = 2.3, 7.4, .9, 3.4, .36
    line = pointed(clear, spring, steps, sharp)
    if level == 3:
        sheet("ashlar", wall, -T, -1), sheet("ashlar", wall, T, 1)
        return
    orders = less([(0, back), (0, back + .12), (.05, back + .17), (.16, back + .17), (.24, T)], level)
    hole = outward(line, .24)
    hole = [(hole[0][0], sill - .25), *hole, (hole[-1][0], sill - .25)]
    for side in (-1, 1):
        sheet("ashlar", wall, side * T, side, [hole])
        mould("stone_cut", [(-clear / 2, sill - .25), *line, (clear / 2, sill - .25)], orders, side, stones=steps + 1 if level == 0 else 0)
        w = clear / 2 + .24
        slope = [[(-w, side * T, sill - .25), (w, side * T, sill - .25), (w, side * back, sill), (-w, side * back, sill)]]
        many("stone_cut", slope if side < 0 else [s[::-1] for s in slope])
        region = [(-clear / 2, sill), *line, (clear / 2, sill)]
        if side < 0:
            glass(region, side * back, side, level, broken=.12)
        else:
            sheet("ashlar", region, side * back, side)
        if level < 2:
            front = back + .15
            mould("stone_cut", [(0, sill), (0, 7.55)], bar(.18, back - .05, front, level), side)
            for s in (-1, 1):
                mould("stone_cut", [(s * .57 + a, b) for a, b in pointed(1.14, 7.0, (5, 2)[level], 1.0)], bar(.13, back - .05, front - .03, level), side)
            mould("stone_cut", ring_line(.36, (0, 8.52), (12, 8)[level]), bar(.12, back - .05, front - .03, level), side, ring=True)
            hood = outward(line, .26)
            mould("stone_cut", hood, less([(0, T), (0, T + .12), (.12, T + .12), (.17, T)], level), side, stones=steps if level == 0 else 0)
    sunk_arches(level, -2.5, 2.5)
    course(level, -2.5, 2.5, 11.35, T, 1, .16, .3)


@piece(tris=(1700, 260, 70, 14))
def buttress(level):
    """Stands where two bays meet: flat at its foot, where people walk, and stepping out on a corbel above their heads."""
    w = .62
    lower = [(-T, 0), (-T - .13, 0), (-T - .13, 2.45), (-T - .20, 2.55), (-T - .24, 2.75), (-T - .46, 3.05), (-T - .62, 3.15), (-T - .62, 7.1), (-T, 7.1)]
    upper = [(-T, 7.1), (-T - .42, 7.1), (-T - .42, 10.9), (-T, 10.9)]
    if level > 1:
        lower = [lower[0], lower[1], (-T - .13, 2.45), (-T - .62, 3.15), lower[-2], lower[-1]]
    if level == 3:
        drawn("ashlar", [(-T, 0), (-T - .13, 2.45), (-T - .62, 3.15), (-T - .5, 7.6), (-T, 12)], -w, w)
        return
    rows = lambda outline: outline[::-1]                     # seen from +x with y to the right, its outline runs with the clock
    drawn("ashlar", rows(lower), -w, w)
    drawn("ashlar", rows(upper), -w + .1, w - .1)
    # Sloping offsets with a drip, and a small gable on top.
    for z, deep, by, wide in ((7.1, .62, .42, w), (10.9, .42, 0.0, w - .1)):
        o = .05
        drawn("stone_cut", rows([(-T, z), (-T - deep - o, z), (-T - deep - o, z + .10), (-T - by, z + .62), (-T, z + .62)]), -wide - o, wide + o)
    if level < 2:
        for z, deep in ((3.15, .62),):
            course(level, -w - .06, w + .06, z, -T - deep, -1, .06, .2)
        # A blind slit with a pointed head on the upper part.
        line = pointed(.42, 9.7, (4, 2)[level], 1.0)
        mould("stone_cut", [(-.21, 8.1), *line, (.21, 8.1)], less([(0, T + .42), (0, T + .48), (.07, T + .48), (.10, T + .42)], level), -1)
        strokes("bronze", (0, 6.1), .10, .24, .05, -T - .64, -1, 12 if level == 0 else 6, .05, tips=False)
        lathe("bronze", [(0, 0), (.09, 0), (.06, .07), (0, .08)], (0, -T - .62, 6.1), X90, sides=8)


@piece(tris=(9000, 1800, 300, 60))
def pinnacle(level):
    """A corner of the outer walls: the corner stones, and from the eaves on a small tower with a pointed cap."""
    o = .12
    if level == 3:
        for p, q in (((-1.6, -.2), (.2, -.2)), ((.2, -.2), (.2, 1.6))):
            many("ashlar", [[(*p, 0), (*q, 0), (*q, 12.5), (*p, 12.5)]])
        lathe("ashlar", [(1.08, 11.8), (1.08, 16.4), (0, 20.4)], (-.55, .55, 0), sides=6)
        return
    # An L round the corner; its corner is the outer corner of the building, at 0, 0, the building at -x, +y.
    for a, b, z0, z1 in ((o, 1.5, 0, 2.3), (.34, 1.7, 3.0, 11.0)):
        block("ashlar", (-b, -a, z0), (a, 0, z1), leave="d" if z0 < 1 else "")
        block("ashlar", (0, -0.0, z0), (a, b, z1), leave="ds" if z0 < 1 else "s")
    if level < 3:
        for a, b, z0, z1, c, d in ((o, 1.5, 2.3, 3.0, .34, 1.7), (.40, 1.76, 11.0, 11.9, .05, 1.4)):
            low = [(-b, 0), (-b, -a), (a, -a), (a, b), (0, b)]
            top = [(-d, 0), (-d, -c), (c, -c), (c, d), (0, d)]
            many("stone_cut", [[(*p, z0), (*q, z0), (*r, z1), (*s, z1)] for p, q, r, s in zip(low, low[1:], top[1:], top)] + [[(*p, z0) for p in low[::-1]]])
    # The small tower stands on the corner of the walls.
    n = pi / 8
    with placed((-.55, .55, 0)):
        eight("stone_cut", [(.95, 11.8), (1.25, 12.5), (1.25, 12.8), (1.08, 12.8)])
        eight("ashlar", [(1.08, 12.8), (1.08, 16.2)])
        eight("stone_cut", [(1.08, 16.2), (1.28, 16.35), (1.28, 16.55), (1.0, 16.8), (.05, 20.4)])
        if level < 2:
            for k in range(8):
                with placed((0, 0, 0), turned(0, 0, pi / 4 * k)):
                    line = pointed(.44, 15.1, (4, 2)[level], 1.0)
                    y = -1.08 * math.cos(n)
                    mould("stone_cut", [(-.22, 13.2), *line, (.22, 13.2)], [(0, -y), (0, -y + .07), (.08, -y + .07), (.11, -y)], -1)
                    sheet("slate", [(-.22, 13.2), *line, (.22, 13.2)], y - .012, -1)
                    if level == 0:          # knobs up the ridges of the cap
                        for j in range(5):
                            t = (j + .6) / 5.4
                            r = 1.0 + (.06 - 1.0) * t
                            box("stone_cut", (.12, .16, .12), (math.sin(n) * r * 1.0, -math.cos(n) * r - .02, 16.8 + 3.6 * t), turned(.5, 0, n), edge=.03, rounds=1)
            rod("bronze", (0, 0, 20.3), (0, 0, 21.1), .03, sides=6, edge=0)
            cog("bronze", 12, .05, .05, (0, 0, 21.3), X90, spokes=0)


@piece(tris=(12000, 2500, 500, 95))
def portal(level, gallery=0):
    """One of the four great doors: ten metres of wall, 5 x 5 clear, stepped jambs with shafts, a tympanum with the wheel.
    gallery: a floor runs across it inside at 4.5 m, so its lamps hang beside the door instead of over it."""
    steps = (14, 7, 3, 2)[level]
    half, top = 2.5, 5.0
    spring, sharp = 5.05, .78
    line = pointed(5.0, spring, steps, sharp)
    wall = [(-5, 0), (5, 0), (5, EAVE), (-5, EAVE)]
    orders = [(0, .16), (0, .30), (.04, .36), (.12, .36), (.17, .42), (.17, .50), (.21, .56), (.29, .56), (.34, .62), (.34, T), (.42, T + .08), (.62, T + .08), (.70, T)]
    wide = orders[-1][0]
    hole = outward(line, wide)
    left = [(-5, 0), (-half - wide, 0), *hole, (half + wide, 0), (5, 0), (5, EAVE), (-5, EAVE)]
    sheet("ashlar", left, -T, -1)
    if level < 3:
        mould("stone_cut", [(-half, spring), *line[1:-1], (half, spring)], less(orders, level), -1, stones=steps if level == 0 else 0)
        for s in (-1, 1):
            jamb = [(-half, 0), (-half, spring)] if s < 0 else [(half, spring), (half, 0)]
            plan = [(0, .16), (0, .32), (.17, .32), (.17, .52), (.34, .52), (.34, T + .08), (.62, T + .08), (.70, T)]
            mould("stone_cut", jamb, plan if level < 2 else less(plan, level), -1)
            if level < 2:
                for x, y in ((half + .085, .41), (half + .255, .61)):
                    column("stone_cut", s * x, -y, 0, spring + .02, .075, (8, 5)[level], .5 if level == 0 else 0, .45 if level == 0 else 0)
                box("stone_cut", (.80, .74, .16), (s * (half + .34), -.49, spring + .02), edge=.02 if level == 0 else 0)
    # The tympanum closes the arch above the clear height, on a lintel of three stones.
    region = [(-half, top), *line, (half, top)]
    sheet("ashlar", region, -.16, -1)
    sheet("ashlar", [(-5, 0), (-half, 0), (-half, top), (half, top), (half, 0), (5, 0), (5, EAVE), (-5, EAVE)], T, 1)
    if level > 1:
        many("ashlar", [[(-half, .7, 0), (-half, -.4, 0), (-half, -.4, top), (-half, .7, top)], [(half, -.4, 0), (half, .7, 0), (half, .7, top), (half, -.4, top)], [(-half, .7, top), (-half, -.4, top), (half, -.4, top), (half, .7, top)]])
    else:
        many("stone_cut", [[(-half, .7, 0), (-half, -.16, 0), (-half, -.16, top), (-half, .7, top)], [(half, -.16, 0), (half, .7, 0), (half, .7, top), (half, -.16, top)], [(-half, .7, top), (-half, -.22, top), (half, -.22, top), (half, .7, top)]])
        for a, b in ((-half, -.85), (-.85, .85), (.85, half)):
            box("stone_cut", (b - a - .008, .14, .46), ((a + b) / 2, -.20, top + .23), edge=.015 if level == 0 else 0, rounds=1)
        with placed((0, -.22, 6.72)):
            cog("bronze", 24, .088, .10, turn=X90, spokes=12 if level == 0 else 0, hub=.2)
            strokes("stone_cut", (0, 0), 1.24, 1.44, .10, .02, -1, 12, .08)
            tube("stone_cut", (0, .06, 0), (0, -.02, 0), 1.62, 1.52, sides=(36, 18)[level], edge=0)
        # The steep gable over the door, and its small wheel window.
        for s in (-1, 1):
            a, b = (-3.95, 6.9), (0, 12.05)
            run = [a, b] if s < 0 else [b, (3.95, 6.9)]
            mould("stone_cut", run, [(-.02, T), (-.02, T + .22), (.10, T + .26), (.30, T + .26), (.40, T + .14), (.40, T)] if level == 0 else [(0, T), (0, T + .24), (.32, T + .24), (.40, T)], -1, stones=0)
            box("stone_cut", (.62, .5, .5), (s * 3.98, -T - .10, 6.75), edge=.04 if level == 0 else 0)
            column("stone_cut", s * 3.98, -T - .10, 7.0, 9.4, .17, (8, 5)[level], .3, .35)
            lathe("stone_cut", [(.30, 9.4), (.30, 9.5), (.02, 10.9), (0, 10.9)], (s * 3.98, -T - .10, 0), sides=(8, 5)[level])
            lathe("stone_cut", [(.05, 6.0), (.16, 6.35), (.30, 6.5)], (s * 3.98, -T - .10, 0), sides=(8, 5)[level])
            if level == 0:
                for k in range(8):
                    t = (k + .8) / 8.6
                    box("stone_cut", (.20, .24, .17), (s * (3.95 * (1 - t) + .30), -T - .14, 6.9 + 5.15 * t + .30), turned(0, s * .92, 0), edge=.05, rounds=1)
        mould("stone_cut", ring_line(.50, (0, 10.35), (20, 10)[level]), bar(.16, T, T + .12, level), -1, ring=True)
        strokes("stone_cut", (0, 10.35), .16, .44, .07, -T - .04, -1, 12 if level == 0 else 6, .08, tips=False)
    # Inside: a pale surround with two amber lamps, the sign of a way out.
    if level < 2:
        band = .55
        for s in (-1, 1):
            n = 10 if level == 0 else 1
            for k in range(n):
                deep = band * (1 if k % 2 or n == 1 else .74)
                box("lime", (deep, .10, top / n - .006), (s * (half + deep / 2), T + .04, top * (k + .5) / n), edge=.015 if level == 0 else 0, rounds=1)
        n = 9 if level == 0 else 1
        for k in range(n):
            a, b = -half - band + (5 + 2 * band) * k / n, -half - band + (5 + 2 * band) * (k + 1) / n
            box("lime", (b - a - .006, .12, .55), ((a + b) / 2, T + .05, top + .275), edge=.015 if level == 0 else 0, rounds=1)
        course(level, -half - band - .1, half + band + .1, top + .56, T, 1, .2, .22)
        for s in (-1, 1):
            lantern((s * 3.4, T + .32, 3.3) if gallery else (s * 1.7, T + .32, top + 1.1), level, watts=110)
        mould("stone_cut", pointed(5.6, 6.6, steps, .7), less([(0, T), (0, T + .10), (.07, T + .13), (.26, T + .13), (.32, T)], level), 1, stones=steps if level == 0 else 0)
        course(level, -5, 5, 11.35, T, 1, .16, .3)
        for a, b in ((-5, -half - wide), (half + wide, 5)):
            course(level, a, b, 2.2)
        block("paving", (-half, -T - .1, 0), (half, T, .03), leave="d")


# ------------------------------------------------------------------------------------------------ gables

def gable_line(level, lost):
    """The outline of a whole front above the eaves, from its left foot; `lost`: its right shoulder has come down."""
    aisle = [(-35, EAVE), (-35, 13.4), (-25.15, 19.9), (-15.2, 13.4)]
    nave = [(-15.2, HEAD + .4), (0, APEX)]
    rest = [(15.2, HEAD + .4), (15.2, 13.4)]
    if lost:
        a, b = (5.2, APEX - 5.2 * SLOPE), (15.2, 15.2)
        rest = [a, *(ragged(a, b, 11, .45, 1.6) if level < 2 else []), b, (15.2, 13.4)]
    return [*aisle, *nave, *rest, (25.15, 19.9), (35, 13.4), (35, EAVE)]


@piece(tris=(28000, 6500, 1700, 120))
def great_gable(level, lost=0):
    """A whole front above the eaves, 70 m: the gable of the nave between those of the aisles. The dial hangs on it."""
    D = .6
    steps = (8, 4, 2, 1)[level]
    high = [(-11.9, 14.2, 19.0, 1.3), (-9.6, 14.2, 20.2, 1.5), (-7.2, 14.2, 21.4, 1.5)]
    if not lost:
        high += [(-x, a, b, w) for x, a, b, w in high]
    else:
        high += [(7.2, 14.2, 18.4, 1.5)]
    high += [(s * 25.15 + d, 13.4, 16.3 + (.9 if d == 0 else 0), 1.2) for s in (-1, 1) for d in (-2.0, 0, 2.0)]
    small = [(0, 23.6, 25.9, 1.1), (-1.9, 23.6, 25.0, 1.0), (1.9, 23.6, 25.0, 1.0)]      # open lights above the dial
    holes, lines = [], []
    for x, sill, spring, wide in high:
        line = [(x + a, b) for a, b in pointed(wide, spring, steps, 1.0)]
        lines.append((x, sill, wide, line))
        holes.append([(x - wide / 2, sill), *line, (x + wide / 2, sill)])
    through = []
    for x, sill, spring, wide in small:
        through.append([(x - wide / 2, sill), *[(x + a, b) for a, b in pointed(wide, spring, steps, 1.0)], (x + wide / 2, sill)])
    outline = gable_line(level, lost)
    if level == 3:
        body("ashlar", outline, -D, D, through, leave=lambda a, b: a[1] == b[1] == EAVE)
        return
    body("ashlar", outline, -D, D, holes + through, leave=lambda a, b: a[1] == b[1] == EAVE or any(a in h for h in holes))
    for (x, sill, wide, line), hole in zip(lines, holes):
        for side in (-1, 1):
            back = D - .34
            path = [(x - wide / 2, sill), *line, (x + wide / 2, sill)]
            if side < 0 and level < 2:
                glass(hole, side * back, side, level, broken=.15, seed=int(x * 10), wide=.36, high=.5)
            else:
                sheet("slate" if side < 0 else "ashlar", hole, side * back, side)
            mould("stone_cut", path, less([(0, back), (0, D), (.0, D + .08), (.16, D + .08), (.22, D)], level), side, stones=steps + 1 if level == 0 else 0)
            many("stone_cut", [[(x - wide / 2, side * D, sill), (x + wide / 2, side * D, sill), (x + wide / 2, side * back, sill + .12), (x - wide / 2, side * back, sill + .12)][::-side]])
            if level == 0 and wide > 1.4:
                mould("stone_cut", [(x, sill), (x, line[0][1] + .2)], bar(.13, back - .03, back + .13, 1), side)
                for s in (-1, 1):
                    mould("stone_cut", [(x + s * wide / 4 + a, b) for a, b in pointed(wide / 2, line[0][1] - .3, 4, 1.0)], bar(.10, back - .03, back + .11, 1), side)
    if level < 2:
        for hole in through:
            for side in (-1, 1):
                mould("stone_cut", hole, [(0, D - .1), (0, D + .09), (.17, D + .09), (.23, D)], side, stones=5 if level == 0 else 0)
    # Copings on all slopes that still stand.
    slopes = [((-35.3, 13.2), (-25.15, 19.9)), ((-25.15, 19.9), (-15.2, 13.4)), ((15.2, 13.4), (25.15, 19.9)), ((25.15, 19.9), (35.3, 13.2)), ((-15.4, HEAD + .29), (0, APEX))]
    slopes.append(((0, APEX), (5.0, APEX - 5.0 * SLOPE)) if lost else ((0, APEX), (15.4, HEAD + .29)))
    for a, b in slopes:
        n = max(1, round(math.dist(a, b) / 1.15)) if level == 0 else 1
        run = [(a[0] + (b[0] - a[0]) * k / n, a[1] + (b[1] - a[1]) * k / n) for k in range(n + 1)]
        cope = [(0, D), (-.10, D), (-.10, D + .10), (.12, D + .16), (.22, D + .16), (.42, .12), (.42, -.12), (.22, -D - .16), (.12, -D - .16), (-.10, -D - .10), (-.10, -D), (0, -D)]
        if level:
            cope = [(-.05, D), (.16, D + .16), (.42, 0), (.16, -D - .16), (-.05, -D)]
        mould("stone_cut", run, cope, -1, stones=n)
        if level == 0:                  # knobs, one to every second stone
            for p, q in zip(run[1::2], run[2::2]):
                t = math.atan2(b[1] - a[1], b[0] - a[0])
                box("stone_cut", (.30, .20, .26), (p[0] - math.sin(t) * .5, 0, p[1] + math.cos(t) * .5), turned(0, -t + .5, 0), edge=.07, rounds=1)
    # Cornice at the eaves, a band of small gears under the dial.
    course(level, -35, 35, EAVE - .35, -T, -1, .34, .5)
    drawn("stone_cut", [(-T, EAVE + .15), (T, EAVE + .15), (D, EAVE + .4), (-D, EAVE + .4)][::1] + [(-T, EAVE + .15)], -35, 35, ends=False)
    course(level, -15, 15, EAVE + .1, T, 1, .2, .4)
    course(level, -14.4, 14.4 if not lost else 7.4, 22.75, -D, -1, .16, .3)
    # Turrets on both shoulders of the nave.
    for s in (-1, 1):
        fallen = lost and s > 0
        with placed((s * 15.2, 0, 0)):
            n = pi / 8
            top = 23.4
            eight("stone_cut", [(.62, 11.2), (.9, 11.6), (1.34, 12.3), (1.34, 12.9), (1.2, 12.9)])
            if fallen:
                eight("ashlar", [(1.2, 12.9), (1.2, 13.4)], heights=(14.0, 14.4, 15.8, 16.6, 15.8, 14.8, 14.8, 14.0))
                continue
            eight("ashlar", [(1.2, 12.9), (1.2, top)])
            eight("stone_cut", [(1.2, top), (1.46, top + .2), (1.46, top + .45), (1.12, top + .7), (.06, top + 5.2)])
            for z in (16.4, 19.9):
                eight("stone_cut", [(1.2, z), (1.34, z + .12), (1.34, z + .22), (1.2, z + .34)])
            if level < 2:
                for k in range(8):
                    with placed((0, 0, 0), turned(0, 0, pi / 4 * k)):
                        y = -1.2 * math.cos(n)
                        for z0, z1 in ((20.6, 22.2),) if level else ((13.4, 15.2), (17.1, 18.7), (20.6, 22.2)):
                            line = pointed(.5, z1, (4, 2)[level], 1.0)
                            mould("stone_cut", [(-.25, z0), *line, (.25, z0)], [(0, -y), (0, -y + .08), (.09, -y + .08), (.12, -y)], -1)
                            sheet("slate", [(-.25, z0), *line, (.25, z0)], y - .012, -1)
                        if level == 0:
                            for j in range(6):
                                t = (j + .6) / 6.4
                                r = 1.12 + (.07 - 1.12) * t
                                box("stone_cut", (.13, .18, .14), (math.sin(n) * r, -math.cos(n) * r - .02, top + .7 + 4.5 * t), turned(.5, 0, n), edge=.035, rounds=1)
                rod("bronze", (0, 0, top + 5.1), (0, 0, top + 6.0), .035, sides=6, edge=0)
                cog("bronze", 12, .06, .06, (0, 0, top + 6.25), X90, spokes=0)
    if level < 2:           # the sign on the tip
        column("stone_cut", 0, 0, APEX + .1, APEX + 1.2, .16, 8, .3, .3)
        cog("bronze", 12, .13, .12, (0, 0, APEX + 2.0), X90, spokes=6 if level == 0 else 0)
        cog("bronze", 12, .09, .10, (-25.15, 0, 21.0), X90, spokes=6 if level == 0 else 0)
        cog("bronze", 12, .09, .10, (25.15, 0, 21.0), X90, spokes=6 if level == 0 else 0)
        for s in (-1, 1):
            column("stone_cut", s * 25.15, 0, 20.0, 20.6, .12, 8, 0, .2)
    # On the inner side a wheel window of twelve spokes, blind: the back of the dial.
    c = (0, 18.0)
    n = (48, 24, 12)[level]
    if level < 2:
        glass([(c[0] + 3.9 * math.cos(2 * pi * i / 24), c[1] + 3.9 * math.sin(2 * pi * i / 24)) for i in range(24)], D + .06, 1, level, broken=.10, seed=9, wide=.42, high=.6)
    else:
        sheet("slate", ring_line(3.9, c, n), D + .06, 1)
    mould("stone_cut", ring_line(4.0, c, n), less([(-.18, D), (-.18, D + .22), (0, D + .34), (.22, D + .34), (.30, D + .2), (.42, D + .2), (.5, D)], level), 1, ring=True, stones=24 if level == 0 else 0)
    if level < 2:
        mould("stone_cut", ring_line(1.0, c, (24, 12)[level]), bar(.3, D, D + .30, level), 1, ring=True)
        for k in range(12):
            a = 2 * pi * k / 12
            d = V((math.sin(a), math.cos(a)))
            mould("stone_cut", [(d.x * 1.0, c[1] + d.y * 1.0), (d.x * 3.86, c[1] + d.y * 3.86)], bar(.20, D, D + .26, level), 1)
            if level == 0:
                b = a + pi / 12
                e = V((math.sin(b), math.cos(b)))
                turn = V((e.y, -e.x))
                span = 2 * 3.15 * math.sin(pi / 12)
                line = [V((c[0], c[1])) + e * (3.15 + h) + turn * q for q, h in pointed(span, 0, 4, .72)]
                mould("stone_cut", [tuple(p) for p in line], bar(.13, D, D + .2, 1), 1)
                box("stone_cut", (.34, .26, .34), (4.55 * d.x, D + .13, c[1] + 4.55 * d.y), turned(0, a, 0), edge=.03, rounds=1)


@piece(tris=(14000, 2800, 450, 60))
def dial(level):
    """The clock face of a gable, eight metres across, stopped at seven minutes to twelve. Its middle is at 0, 0, 0; it looks to -y."""
    flat = X90
    if level > 1:
        n = (20, 10)[level - 2]
        ring = lambda q: [(q * math.sin(2 * pi * i / n), q * math.cos(2 * pi * i / n)) for i in range(n)]
        if level == 2:
            sheet("slate", ring(3.7), -.12, -1)
            many("bronze", [[(a[0], 0, a[1]), (a[0], -.26, a[1]), (b[0], -.26, b[1]), (b[0], 0, b[1])] for a, b in zip(ring(4.2), ring(4.2)[1:] + ring(4.2)[:1])])
        sheet("bronze", ring(4.2), -.26, -1, [ring(3.5)])
        parts_ = [[], []]
        for k in range(12):
            a = 2 * pi * k / 12
            d, q = V((math.sin(a), math.cos(a))), V((math.cos(a), -math.sin(a))) * (.18 if k % 3 else .28)
            parts_[0].append([(p.x, -.2, p.y) for p in (d * 2.3 - q * .6, d * 2.3 + q * .6, d * 3.25 + q, d * 3.25 - q)])
        for a, long, wide in ((11.883 / 12 * 2 * pi, 2.15, .24), (53 / 60 * 2 * pi, 3.38, .18)):
            d, q = V((math.sin(a), math.cos(a))), V((math.cos(a), -math.sin(a))) * wide
            parts_[1].append([(p.x, -.35, p.y) for p in (d * -.7 - q, d * -.7 + q, d * long + q * .3, d * long - q * .3)])
        many("lime" if level == 2 else "bronze", [p[::-1] if (V(p[1]) - V(p[0])).cross(V(p[2]) - V(p[0])).y > 0 else p for p in parts_[0]])
        many("bronze", [p[::-1] if (V(p[1]) - V(p[0])).cross(V(p[2]) - V(p[0])).y > 0 else p for p in parts_[1]])
        return
    back = "slate" if level < 3 else "bronze"
    lathe(back, [(3.62, 0), (3.62, .12), (0, .12)], turn=flat, sides=(64, 32, 16, 12)[level])
    teeth = 60
    module = 8.0 / teeth
    if level < 2:
        # A ring with sixty teeth, a tooth to the minute, in twelve cast parts.
        for k in range(12):
            a0, a1 = 2 * pi * k / 12, 2 * pi * (k + 1) / 12
            outline = []
            for i in range(5):
                m = a0 + (i + .5) * (a1 - a0) / 5
                t = 2 * pi / teeth
                for f, r in ((-.5, 4.02), (-.27, 4.04), (-.16, 4.30), (.16, 4.30), (.27, 4.04)) if level == 0 else ((-.5, 4.02), (-.2, 4.28), (.2, 4.28)):
                    outline.append((r * math.cos(m + f * t), r * math.sin(m + f * t)))
            outline.append((4.02 * math.cos(a1), 4.02 * math.sin(a1)))
            many_ = (6, 2)[level]
            outline += [(3.6 * math.cos(a1 - (a1 - a0) * q / many_), 3.6 * math.sin(a1 - (a1 - a0) * q / many_)) for q in range(many_ + 1)]
            plate("bronze", outline, .26, (0, -.13, 0), flat, edge=.012 if level == 0 else 0, rounds=1)
            if level == 0:
                a = a0
                with placed((3.82 * math.sin(a), -.26, 3.82 * math.cos(a)), X90):
                    lathe("iron_forged", [(.07, 0), (.06, .04), (0, .05)], sides=8)
    else:
        lathe("bronze", [(3.55, .12), (3.55, .26), (4.2, .26), (4.2, 0)], turn=flat, sides=(24, 12)[level - 2])
    if level < 3:
        n = (64, 32, 16)[level]
        for r0, r1, h in ((3.40, 3.52, .17), (2.06, 2.16, .17), (.92, 1.04, .17)):
            lathe("bronze", [(r0, .12), (r0, h), (r1, h), (r1, .12)], turn=flat, sides=n)
    # The hours: twelve pale strokes, the one at the top double.
    for k in range(12):
        a = 2 * pi * k / 12
        for off in ((-.17, .17) if k == 0 else (0,)):
            with placed((0, 0, 0), turned(0, a, 0)):
                w = .17 if k % 3 else .24
                if k == 0:
                    w = .2
                r0 = 2.3 if k % 3 else 2.24
                plate("lime" if level < 3 else "bronze", [(off - w * .55, r0), (off + w * .55, r0), (off + w, 3.18), (off, 3.34), (off - w, 3.18)], .10, (0, -.15, 0), flat, edge=.012 if level == 0 else 0, rounds=1)
    if level == 0:
        for k in range(60):
            if k % 5:
                a = 2 * pi * k / 60
                box("lime", (.06, .06, .16), (3.27 * math.sin(a), -.14, 3.27 * math.cos(a)), turned(0, a, 0), edge=0)
        for k in range(12):         # rays of the inner field
            with placed((0, 0, 0), turned(0, 2 * pi * (k + .5) / 12, 0)):
                plate("bronze", [(-.05, 1.05), (.05, 1.05), (0, 1.95)], .05, (0, -.14, 0), flat, edge=0)
    # Seen from outside, x to the right: the hands stand at 11:53.
    minute, hour = 53 / 60 * 2 * pi, (11 + 53 / 60) / 12 * 2 * pi
    for angle, long, wide, y in ((hour, 2.15, .30, .30), (minute, 3.38, .22, .40)):
        with placed((0, -y, 0), turned(0, angle, 0)):
            shape = [(-wide * .5, -.75), (wide * .5, -.75), (wide * .62, long * .55), (wide * 1.35, long * .68), (wide * .5, long * .80), (0, long), (-wide * .5, long * .80), (-wide * 1.35, long * .68), (-wide * .62, long * .55)]
            plate("bronze", shape, .07, (0, 0, 0), flat, edge=.015 if level == 0 else 0, rounds=1)
            if level < 2:
                lathe("bronze", [(.30, -.035), (.30, .035), (0, .035)], (0, 0, -.75), flat, sides=(20, 10)[level])
                plate("iron_forged", [(-.03, -.5), (.03, -.5), (.02, long * .8), (-.02, long * .8)], .03, (0, -.045, 0), flat, edge=0)
    if level < 2:
        cog("bronze", 12, .085, .12, (0, -.50, 0), flat, spokes=0)
        lathe("iron_forged", [(.36, .1), (.36, .58), (.22, .66), (0, .68)], turn=flat, sides=(24, 10)[level])


# ------------------------------------------------------------------------------------------------ inside: pillars, arches, ribs

@piece(tris=(4200, 800, 160, 40))
def nave_pillar(level):
    """A clustered pillar; +x is the side of the nave, where its shaft runs up to the ribs."""
    if level == 3:
        block("ashlar", (-1, -1, 0), (1, 1, 12.4), leave="du")
        return
    # Foot: a square block with cut corners, two mouldings.
    c, h = 1.08, .30
    ring = lambda r, k: [(r, -k), (r, k), (k, r), (-k, r), (-r, k), (-r, -k), (-k, -r), (k, -r)]
    def step(surface, r0, r1, z0, z1, k0, k1):
        a, b = ring(r0, k0), ring(r1, k1)
        many(surface, [[(*a[i], z0), (*a[(i + 1) % 8], z0), (*b[(i + 1) % 8], z1), (*b[i], z1)] for i in range(8)])
    step("stone_cut", c, c, 0, .55, .86, .86)
    step("stone_cut", c, .98, .55, .68, .86, .80)
    step("stone_cut", .98, .98, .68, .95, .80, .80)
    step("stone_cut", .98, .90, .95, 1.10, .80, .74)
    # The core, and shafts before it: four large ones, eight thin ones in the corners.
    step("ashlar", .90, .90, 1.10, 12.6, .74, .74)
    sides = (12, 6, 4)[level]
    detail = level == 0
    ends = {0: SPRING, 90: CAPITAL, 180: 11.2, 270: CAPITAL}
    for angle, top in ends.items():
        a = math.radians(angle)
        d, q = V((math.cos(a), math.sin(a))), V((-math.sin(a), math.cos(a)))
        column("stone_cut", d.x * .84, d.y * .84, 1.0, top, .23, sides, .30 if level < 2 else 0, .62 if level < 2 else 0)
        if level < 2:
            box("stone_cut", (.62, .92, .16), (*(d * .86), top + .06), turned(0, 0, a), edge=.02 if detail else 0, rounds=1)
        if level < 2:
            for s in (-1, 1):
                p = d * .84 + q * s * .38
                column("stone_cut", p.x, p.y, 1.0, top, .105, (8, 4)[level], .24 if detail else 0, .5 if detail else 0)
        if detail:
            for z in (3.9,) if top < 8 else (3.9, 6.9):        # rings that hold the shafts to the core
                box("stone_cut", (.50, 1.08, .14), (*(d * .86), z), turned(0, 0, a), edge=.05, rounds=2)
    if level < 2:           # what the nave's shaft carries on above, up to the clerestory
        step("stone_cut", .98, .98, 12.3, 12.6, .80, .80)


WALL = .55               # half the thickness of the walls on the pillars


def arch_wall(level, long, line, stones):
    """The wall between two pillars above their capitals: `line` is the edge of the arch."""
    half = long / 2
    orders = [(0, .16), (.05, .24), (.12, .24), (.16, .32), (.16, .38), (.22, .45), (.32, .45), (.38, WALL)]
    wide = orders[-1][0]
    hole = outward(line, wide)
    hole[0], hole[-1] = (hole[0][0], CAPITAL), (hole[-1][0], CAPITAL)
    ring = [(-half, CAPITAL), *hole, (half, CAPITAL), (half, UPPER), (-half, UPPER)]
    for side in (-1, 1):
        sheet("ashlar", ring, side * WALL, side)
        mould("stone_cut" if level < 3 else "ashlar", line, less(orders, level), side, stones=stones if level == 0 else 0)
        if level < 2:
            hood = outward(line, wide + .03)
            mould("stone_cut", hood, less([(0, WALL), (0, WALL + .10), (.10, WALL + .13), (.18, WALL)], level), side, stones=stones if level == 0 else 0)
        course(level, -half, half, 12.35, side * WALL, side, .20, .42)
    many("stone_cut" if level < 3 else "ashlar", [[(a[0], .16, a[1]), (a[0], -.16, a[1]), (b[0], -.16, b[1]), (b[0], .16, b[1])] for a, b in zip(line, line[1:])])


@piece(tris=per_metre(52))
def nave_arcade(level):
    """One arch from pillar to pillar, 8 m, with the wall over it up to the clerestory; along x."""
    line = pointed(5.8, CAPITAL + .1, (14, 6, 3, 2)[level], .86)
    arch_wall(level, 8.0, line, 14)
    if level < 2:           # a wheel in each corner over the arch
        for side in (-1, 1):
            for s in (-1, 1):
                mould("stone_cut", ring_line(.52, (s * 2.95, 10.9), (16, 8)[level]), bar(.14, WALL, WALL + .10, 1), side, ring=True)
                if level == 0:
                    strokes("stone_cut", (s * 2.95, 10.9), .14, .46, .09, side * (WALL + .02), side, 12, .06, tips=False)


@piece(tris=per_metre(104))
def crossing_arch(level):
    """The wide arch of 16 m where the way from door to door crosses the nave."""
    flat = pointed(13.8, 0, (22, 9, 5, 3)[level], .62)
    line = [(x, CAPITAL + .1 + z * .605) for x, z in flat]
    arch_wall(level, 16.0, line, 22)
    if level < 2:
        for side in (-1, 1):
            for s in (-1, 1):
                mould("stone_cut", ring_line(.95, (s * 6.6, 10.95), (24, 10)[level]), bar(.18, WALL, WALL + .12, 1), side, ring=True)
                cog("bronze", 12, .098, .07, (s * 6.6, side * (WALL + .05), 10.95), X90, spokes=6 if level == 0 else 0)


@piece(tris=per_metre(64))
def clerestory(level, state=0):
    """The upper wall of the nave, 8 m, with its window open to the sky. state: 0 whole, 1 down on its right, 2 only stumps."""
    steps = (12, 6, 3, 2)[level]
    clear, spring, sharp, sill = 4.6, 16.9, .84, 14.3
    line = pointed(clear, spring, steps, sharp)
    path = [(-clear / 2, sill), *line, (clear / 2, sill)]
    W = WALL
    orders = less([(0, .20), (.06, .28), (.14, .28), (.18, .36), (.18, .42), (.30, W)], level)
    wide = orders[-1][0]
    hole = outward(line, wide)
    hole = [(hole[0][0], sill - .25), *hole, (hole[-1][0], sill - .25)]
    left, right = [(-4, UPPER), (-4, HEAD)], [(4, HEAD), (4, UPPER)]
    course_ = (.45, .45, .9, 1.6)[level]
    if state == 0:
        parts_, seen = [([(-4, UPPER), (4, UPPER), (4, HEAD), (-4, HEAD)], [hole])], [path]
    else:
        a = 1 + (steps + 1 if state == 1 else max(1, steps // 3))       # how many points of the opening are left on each side
        b = 1 + (max(1, steps // 4) if state == 1 else 1)
        up_l, up_r = hole[a], hole[-1 - b]
        top_l = (-4, HEAD) if state == 1 else (-4, 18.7)
        top_r = (4, 16.6) if state == 1 else (4, 17.9)
        end = (hole[a][0] + .1, HEAD - .3) if state == 1 else (hole[a][0], hole[a][1] + .5)
        broken_l = [*ragged(end, up_l, 5, course_, .3)[::-1]]
        ring = [(-4, UPPER), (4, UPPER), top_r, *ragged(top_r, (up_r[0], up_r[1] + .5), 7, course_, .8), (up_r[0], up_r[1] + .5), up_r,
                *hole[len(hole) - b:], *hole[:a + 1], *broken_l, end, *ragged(end, top_l, 8, course_, .8), top_l]
        clean = [p for i, p in enumerate(ring) if math.dist(p, ring[i - 1]) > 1e-3]
        parts_, seen = [(clean, [])], [path[:a + 1], path[-1 - b:]]
    if level == 3:
        for outline, holes in parts_:
            sheet("ashlar", outline, -W, -1, holes), sheet("ashlar", outline, W, 1, holes)
            many("ashlar", [[(p[0], -W, p[1]), (q[0], -W, q[1]), (q[0], W, q[1]), (p[0], W, p[1])] for p, q in ((outline[2], outline[3]),)])
        return
    dress = "stone_cut" if level < 3 else "ashlar"
    for outline, holes in parts_:
        body("ashlar", outline, -W, W, holes, leave=lambda p, q: p in hole and q in hole or abs(p[1] - q[1]) < 1e-6 and p[1] == UPPER)
    for run in seen:
        if len(run) < 2:
            continue
        for side in (-1, 1):
            mould(dress, run, orders, side, stones=len(run) - 1 if level == 0 else 0)
        many(dress, [[(p[0], .2, p[1]), (p[0], -.2, p[1]), (q[0], -.2, q[1]), (q[0], .2, q[1])] for p, q in zip(run, run[1:])])
        if state:               # the broken end of the dressed stones
            p = run[-1] if run[0][1] <= sill + 1e-3 and run is seen[0] else run[0]
            many(dress, [[(p[0] - wide, -W, p[1]), (p[0] + .02, -W, p[1]), (p[0] + .02, W, p[1]), (p[0] - wide, W, p[1])] if run is seen[0] else
                         [(p[0] - .02, -W, p[1]), (p[0] + wide, -W, p[1]), (p[0] + wide, W, p[1]), (p[0] - .02, W, p[1])]])
    w = clear / 2 + wide
    many(dress, [[(-w, -W, sill - .25), (w, -W, sill - .25), (w, 0, sill), (-w, 0, sill)], [(w, W, sill - .25), (-w, W, sill - .25), (-w, 0, sill), (w, 0, sill)]])
    if level < 2:
        both = lambda wide_, deep: [(-wide_ / 2, -deep * .4), (-wide_ / 2, deep * .4), (-wide_ * .2, deep), (wide_ * .2, deep), (wide_ / 2, deep * .4), (wide_ / 2, -deep * .4), (wide_ * .2, -deep), (-wide_ * .2, -deep)]
        bars = [(both(.24, .2))]
        ends = {0: (17.4,) * 3, 1: (17.4, 16.2, 15.1), 2: (15.9, 14.9, 15.4)}[state]
        for x, z in zip((-.77, .77, 0), ends[:2]):
            mould("stone_cut", [(x, sill - .1), (x, z)], bars[0], -1, closed=True)
        if state == 0:
            for x in (-1.53, 0, 1.53):
                mould("stone_cut", [(x + p, q) for p, q in pointed(1.5, spring - .1, (5, 2)[level], .9)], both(.16, .15), -1, closed=True)
            mould("stone_cut", ring_line(.78, (0, 19.0), (20, 10)[level]), both(.18, .18), -1, closed=True, ring=True)
            if level == 0:
                for k in range(12):
                    t = 2 * pi * k / 12
                    d = V((math.sin(t), math.cos(t)))
                    mould("stone_cut", [(d.x * .2, 19.0 + d.y * .2), (d.x * .74, 19.0 + d.y * .74)], bar(.07, -.08, .08, 2), -1, closed=True)
        elif state == 1:
            mould("stone_cut", [(-1.53 + p, q) for p, q in pointed(1.5, spring - .1, (5, 2)[level], .9)], both(.16, .15), -1, closed=True)
        for side in (-1, 1):
            course(level, -4, 4, UPPER + .02, side * W, side, .12, .25)
    if state == 0 and level < 3:
        for side in (-1, 1):
            course(level, -4, 4, HEAD - .5, side * W, side, .26, .45)


@piece(tris=(5200, 1000, 240, 56))
def nave_rib(level, left=1.0, right=1.0):
    """A pointed rib over the nave, from pillar to pillar along x, with what is left of the vault's shoulders on it.
    left, right: how much of each half still stands."""
    steps = (20, 10, 5, 3)[level]
    line = pointed(SPAN, SPRING, steps, SHARP)
    w = .44
    section = [(0, -.14), (0, .14), (.10, .20), (.16, .20), (.24, w - .06), (.34, w), (1.0, w), (1.0, -w), (.34, -w), (.24, -w + .06), (.16, -.20), (.10, -.20)]
    if level:
        section = [(0, -.2), (0, .2), (.3, w), (1.0, w), (1.0, -w), (.3, -w)]
    if level == 3:
        section = [(0, 0), (1.0, w), (1.0, -w)]
    surface = "stone_cut" if level < 3 else "ashlar"
    if left == right == 1:
        runs = [line]
    else:
        a, b = max(2, round(steps * left)), max(2, round(steps * right))
        runs = [line[:a + 1], line[-1 - b:]]
    for k, run in enumerate(runs):
        mould(surface, run, section, -1, stones=len(run) - 1 if level == 0 else 0, closed=True, gap=.012 if level == 0 else 0)
        if len(runs) == 2 and level < 2:        # the last stone hangs on by its iron, turned a little
            p, q = (run[-1], run[-2]) if k == 0 else (run[0], run[1])
            d = (V(p) - V(q)).normalized()
            n = V((-d.y, d.x)) * (1 if k == 0 else -1)
            m = V(p) + d * .32 + n * .42
            with placed((m.x, .03, m.y), turned(0, -math.atan2(d.y, d.x) + .10, .06)):
                plate(surface, [(-.28, -.38), (.12, -.38), (.30, -.05), (.14, .20), (.22, .46), (-.28, .46)], .80, turn=X90, edge=.03 if level == 0 else 0, rounds=1)
            for s in (-1, 1):
                m2 = V(p) + n * .72
                beam("iron_forged", (m2.x - d.x * .4, s * (w + .02), m2.y - d.y * .4), (m2.x + d.x * .7, s * (w + .03), m2.y + d.y * .7), .07, .03, edge=0)
    # The shoulders: masonry between rib and wall, broken off in steps.
    outer = outward(line, .98)
    count = max(1, round(steps * .46))
    for s in (-1, 1):
        if (left if s < 0 else right) < .4:
            continue
        rim = [p for p in outer[:count + 1] if p[1] > SPRING + .3]
        tip_ = rim[-1]
        foot, wall = (-13.6, rim[0][1]), (-13.6, 18.9 if s < 0 else 17.6)
        ring = [foot, *rim, *(ragged(tip_, wall, 4 + s, (.45, .8, 1.6, 9)[level], .9) if level < 3 else []), wall]
        ring = [(x * -s, z) for x, z in ring]
        body("ashlar", ring, -.30, .30)
    if left == right == 1 and level < 2:        # the stone in the tip, with a bronze wheel under it
        top = tip(SPAN, SPRING, SHARP)
        lathe("stone_cut", [(0, -.22), (.30, -.22), (.55, 0), (.62, .3), (.62, .8), (0, .8)], (0, 0, top), sides=(16, 8)[level])
        cog("bronze", 12, .065, .06, (0, 0, top - .26), spokes=0)


@piece(tris=(300, 90, 40, 12))
def low_wall(level, high=4.0, thick=.6):
    """Two metres of the walls of the sacristy, which stand free under the high ceiling, with a coping."""
    t = thick / 2
    block("ashlar", (-1, -t, 0), (1, t, high - (.2 if level < 3 else 0)), leave="d" + ("u" if level < 3 else ""))
    if level < 3:
        for side in (-1, 1):
            course(level, -1, 1, high - .62, side * t, side, .08, .18)
            many("stone_cut", [[(-1, side * (t + .1), .42), (1, side * (t + .1), .42), (1, side * t, .54), (-1, side * t, .54)][::-side], [(-1, side * (t + .1), 0), (1, side * (t + .1), 0), (1, side * (t + .1), .42), (-1, side * (t + .1), .42)][::-side]])
        for k in range(2 if level == 0 else 1):
            a, b = (-1 + k, k) if level == 0 else (-1, 1)
            drawn("stone_cut", [(-t - .07, high - .2), (t + .07, high - .2), (t + .07, high - .11), (0, high), (-t - .07, high - .11), (-t - .07, high - .2)], a + .003, b - .003, ends=level == 0)


@piece(tris=(1600, 420, 150, 60))
def choir_vault(level):
    """One bay of 8 m of the vault of the choir, x across: a long pointed vault cut by a small one over each window."""
    r = SPAN * SHARP
    c = r - SPAN / 2
    lift = .35          # the webs lie on the backs of the ribs
    small = pointed(8.0, 13.1, (10, 5, 3, 1)[level], .86)
    tall = lambda z: math.sqrt(max(0, r * r - (z - SPRING) ** 2)) - c       # half the width of the long vault at a height
    top = tip(SPAN, SPRING, SHARP)
    m = (6, 3, 2, 1)[level]
    webs, sides = [], []
    lines = []
    for y, z in small:
        x0 = tall(z)
        row = []
        for k in range(m + 1):          # from the groin up to the ridge
            h = z + (top - z) * math.sin(pi / 2 * k / m)
            row.append((tall(h) if k < m else 0, y, h + lift))
        lines.append((row, x0, y, z + lift))
    for (ra, xa, ya, za), (rb, xb, yb, zb) in zip(lines, lines[1:]):
        for s in (-1, 1):
            for (p, q), (u, v) in zip(zip(ra, ra[1:]), zip(rb, rb[1:])):
                quad = [(s * p[0], *p[1:]), (s * u[0], *u[1:]), (s * v[0], *v[1:]), (s * q[0], *q[1:])]
                webs.append(quad if s < 0 else quad[::-1])
            quad = [(s * 13.5, ya, za), (s * 13.5, yb, zb), (s * xb, yb, zb), (s * xa, ya, za)]
            sides.append(quad if s < 0 else quad[::-1])
    if level == 3:
        many("ashlar", webs + sides)
        return
    many("lime", webs), many("lime", sides)
    if level < 2:           # the groins and the ridge carry thin ribs
        for s in (-1, 1):
            for half in (lines[:len(lines) // 2 + 1], lines[len(lines) // 2:]):
                path = [(s * x, y, z - .08) for _, x, y, z in half]
                sweep("stone_cut", path, [(-.13, -.16), (.13, -.16), (.13, .16), (-.13, .16)])
        beam("stone_cut", (0, -4, top + .26), (0, 4, top + .26), .30, .26, edge=0)
        lathe("stone_cut", [(0, -.15), (.4, -.1), (.55, .15), (.55, .4), (0, .4)], (0, 0, top), sides=(12, 6)[level])


@piece(tris=(5200, 1200, 260, 80))
def choir_front(level):
    """Where the vault begins: the arch between nave and choir with the wall over it, broken off at the top on one side; looks to -y."""
    steps = (20, 10, 5, 3)[level]
    line = pointed(SPAN, SPRING, steps, SHARP)
    outer = outward(line, .9)
    outer[0], outer[-1] = (outer[0][0], SPRING + .2), (outer[-1][0], SPRING + .2)
    up = lambda x: APEX - .55 - abs(x) * SLOPE
    a, b = (4.0, up(4.0) - .2), (13.6, 19.0)
    ring = [(-13.6, SPRING + .2), *outer, (13.6, SPRING + .2), b, *(ragged(a, b, 21, (.45, .9, 1.8, 9)[level], 1.4)[::-1] if level < 3 else []), a, (0, up(0)), (-13.6, up(13.6))]
    body("ashlar", ring, -.45, .45, leave=lambda p, q: p in outer and q in outer)
    section = [(0, -.2), (0, .2), (.12, .28), (.2, .28), (.3, .5), (.5, .5), (.6, .62), (.85, .62), (.95, .45), (.95, -.45), (.4, -.45)]
    mould("stone_cut" if level < 3 else "ashlar", line, section if level == 0 else [(0, -.3), (0, .3), (.5, .6), (.95, .45), (.95, -.45)] if level < 3 else [(0, .3), (.95, .45), (.5, -.45)], -1, stones=2 * steps if level == 0 else 0, closed=True)
    if level < 2:           # a wheel in relief over the tip of the arch would hide in the roof; a band of strokes follows the arch
        n = 24
        long = pointed(SPAN, SPRING, n, SHARP)
        for p, q in list(zip(long, long[1:]))[3:-3:1 if level == 0 else 3]:
            d = (V(q) - V(p)).normalized()
            m = (V(p) + V(q)) / 2 + V((-d.y, d.x)) * 1.45
            if m.y < up(m.x) - .6 and not (m.x > 5 and m.y > 24):
                box("stone_cut", (.16, .10, .62), (m.x, -.48, m.y), turned(0, -math.atan2(d.y, d.x), 0), edge=.02 if level == 0 else 0, rounds=1)


# ------------------------------------------------------------------------------------------------ roofs and floors

@piece(tris=(9000, 1700, 260, 40))
def slate_roof(level, long=10.0, half=10.2, rise=6.3, hole=0):
    """A pitched roof of slates along x: its eaves at z 0, `half` to each side. hole: a part of its -y side has fallen in."""
    t = .16
    slope = math.hypot(half, rise)
    down = V((0, -half, -rise)).normalized()
    point = lambda x, s, side, up=0.0: V((x, side * half * (1 - s / slope), rise * s / slope)) + V((0, side * rise, half)).normalized() * up
    for side in (-1, 1):
        if hole and side < 0 and level < 3:
            # The edge of the hole runs in steps of single slates.
            luck = Random(5)
            n = (14, 7, 4)[level]
            ring = []
            for k in range(n):
                a = 2 * pi * k / n
                ring.append((.4 + 2.9 * math.cos(a) * luck.uniform(.72, 1.12), slope * .52 + 2.7 * math.sin(a) * luck.uniform(.72, 1.12)))
            if level < 2:           # squared off along the slates
                square = []
                for p, q in zip(ring, ring[1:] + ring[:1]):
                    square += [p, (q[0], p[1])]
                ring = square
            rings = [[(-long / 2, 0), (long / 2, 0), (long / 2, slope), (-long / 2, slope)], ring]
        else:
            ring, rings = [], [[(-long / 2, 0), (long / 2, 0), (long / 2, slope), (-long / 2, slope)]]
        flat = [V((*p, 0)) for r in rings for p in r]
        tris = tessellate_polygon([[V((*p, 0)) for p in r] for r in rings])
        for up, way, surface in ((t, 1, "slate_laid"), (0, -1, "oak_dark"))[:2 if level < 3 else 1]:
            faces = []
            for tri in tris:
                pts = [point(flat[i].x, flat[i].y, side, up) for i in tri]
                nrm = (pts[1] - pts[0]).cross(pts[2] - pts[0])
                if nrm.length > 1e-9:
                    faces.append(pts if nrm.z * way > 0 else pts[::-1])
            many(surface, faces)
        if ring:
            edge = []
            for p, q in zip(ring, ring[1:] + ring[:1]):
                a, b, c, d = point(*p, side, t), point(*q, side, t), point(*q, side), point(*p, side)
                edge += [[a, b, c, d], [d, c, b, a]]
            many("slate", edge)
        # Eaves: a row of thick slates, a moulded cornice under it on corbels.
        n = round(long / .5) if level == 0 else 1
        if level < 3:
            luck = Random(3)
            for k in range(n):
                a, b = -long / 2 + long * k / n, -long / 2 + long * (k + 1) / n
                o = luck.uniform(-.03, .05)
                pts = [point(a + .01, -.16 - o, side, .02), point(b - .01, -.16 - o, side, .02), point(b - .01, .5, side, t + .03), point(a + .01, .5, side, t + .03)]
                pts2 = [point(a + .01, -.16 - o, side, .08), point(b - .01, -.16 - o, side, .08)]
                many("slate", [q if side < 0 else q[::-1] for q in ([pts2[0], pts2[1], pts[2], pts[3]], [pts[0], pts[1], pts2[1], pts2[0]])])
            with placed((0, side * (half - .16), 0), turned(0, 0, 0 if side < 0 else pi)):
                course(level, -long / 2, long / 2, -.42, .25, -1, .34, .42)
                if level < 2:
                    m = round(long / .84)
                    for k in range(m):
                        x = -long / 2 + long * (k + .5) / m
                        if level == 0:
                            plate("stone_cut", [(.25, -.42), (.05, -.42), (.0, -.5), (.10, -.72), (.25, -.80)], .26, (x, 0, 0), turned(0, 0, pi / 2) @ X90 @ turned(0, pi, 0) @ turned(0, pi, 0), edge=.015, rounds=1)
                        else:
                            box("stone_cut", (.26, .2, .34), (x, .15, -.6), edge=0)
        # Slates that slipped or lie crooked, so that the light catches them.
        if level == 0:
            luck = Random(int(half * 7) + side + hole)
            loose = []
            for k in range(round(long * slope / 5)):
                x, s = luck.uniform(-long / 2 + .4, long / 2 - .4), luck.uniform(.8, slope - .6)
                if ring and math.dist((x, s), (.4, slope * .52)) < 3.6:
                    continue
                a = luck.uniform(-.25, .25)
                w, h = .16, .24
                quad = [(-w, -h), (w, -h), (w, h), (-w, h)]
                loose.append([point(x + u * math.cos(a) - v * math.sin(a), s + u * math.sin(a) + v * math.cos(a), side, t + (.055 if v < 0 else .012)) for u, v in quad][::1 if side < 0 else -1])
            many("slate", loose)
    # Ridge: stones with a small upright crest.
    if level < 3:
        n = round(long / .8) if level == 0 else 1
        for k in range(n):
            a, b = -long / 2 + long * k / n, -long / 2 + long * (k + 1) / n
            h = t / math.cos(math.atan2(rise, half))
            e = .32
            lean = e * rise / half
            many("stone_cut", [[(a, -e, rise + h - lean + .05), (b - .01, -e, rise + h - lean + .05), (b - .01, 0, rise + h + .10), (a, 0, rise + h + .10)],
                               [(b - .01, e, rise + h - lean + .05), (a, e, rise + h - lean + .05), (a, 0, rise + h + .10), (b - .01, 0, rise + h + .10)],
                               [(a, -e, rise + h - lean - .03), (b - .01, -e, rise + h - lean - .03), (b - .01, -e, rise + h - lean + .05), (a, -e, rise + h - lean + .05)],
                               [(b - .01, e, rise + h - lean - .03), (a, e, rise + h - lean - .03), (a, e, rise + h - lean + .05), (b - .01, e, rise + h - lean + .05)]])
            if level == 0:
                plate("stone_cut", [(-.17, 0), (.17, 0), (.10, .14), (0, .30), (-.10, .14)], .08, ((a + b) / 2, 0, rise + h + .06), X90, edge=.012, rounds=1)
    if hole and level < 2:              # rafters over the hole, some snapped
        for k, (s0, s1) in enumerate(((.3, .95), (.3, .95), (.3, .52), (.62, .95), (.3, .95), (.3, .95))):
            x = -2.7 + k * 1.15
            beam("oak_dark", point(x, slope * s0, -1, -.10), point(x, slope * s1, -1, -.10), .16, .22, edge=.012 if level == 0 else 0)
        if level == 0:
            for j in range(9):
                s = slope * .52 - 2.4 + j * .6
                a, b = (-3.0, .1 if j % 3 else 1.4) if j % 2 else (1.6 if j % 4 else -.8, 3.4)
                beam("oak_dark", point(a, s, -1, .03), point(b, s, -1, .03), .07, .04, edge=0)


@piece(tris=(5000, 800, 220, 24))
def aisle_ceiling(level, hole=0, beam_=1):
    """8 m of the oak ceiling of an aisle, y across (18.6 m), its beam from pillar to outer wall. z 0 is the floor below.
    hole: under the hole of the roof the panels are gone. beam_ 0: no main beam, where no pillar carries one. +y is the side of the pillars."""
    half, z = 9.3, 11.98
    rows, cells = 6, 4
    panels = []
    for i in range(rows):
        for j in range(cells):
            if hole and level < 3 and 1 <= i <= 4 and not (i, j) in ((1, 0), (4, 3), (1, 3)):
                continue
            x0, x1 = -4 + 8 * j / cells, -4 + 8 * (j + 1) / cells
            y0, y1 = -half + 2 * half * i / rows, -half + 2 * half * (i + 1) / rows
            panels.append([(x0, y1, z), (x1, y1, z), (x1, y0, z), (x0, y0, z)])
    if level == 3:
        many("oak_dark", [[(-4, half, z), (4, half, z), (4, -half, z), (-4, -half, z)]])
        block("oak_dark", (-.25, -half, 11.2), (.25, half, z), leave="uns")
        return
    many("lime", panels)
    e = .012 if level == 0 else 0
    # The main beam, two timbers side by side, on arched braces with a pendant wheel at its middle.
    for s in (-1, 1) if beam_ else ():
        box("oak_dark", (.24, 2 * half, .62), (s * .135, 0, 11.33), edge=e, rounds=1)
    for s in (-1, 1) if beam_ else ():
        n = (8, 4, 2)[level]
        inner = [(half - 3.4 * (1 - math.cos(pi / 2 * k / n)), 8.0 + 2.85 * math.sin(pi / 2 * k / n)) for k in range(n + 1)]
        plate("oak_dark", [(s * a, b) for a, b in [(half, 11.03), *inner, (half - 3.7, 11.03)]], .30, (0, 0, 0), turned(0, 0, pi / 2) @ X90, edge=e, rounds=1)
        box("stone_cut", (.62, .34, .5), (0, s * (half - .12), 7.78), edge=.04 if level == 0 else 0)
    for i in range(1, rows):
        y = -half + 2 * half * i / rows
        box("oak_dark", (8, .26, .34), (0, y, 11.80), edge=e, rounds=1)
    for j in range(1 if level < 2 else 4, cells * (2 if level == 0 else 1)):
        x = -4 + 8 * j / (cells * (2 if level == 0 else 1))
        if abs(x) > .3:
            wide = .15
            spans = [(-half, half)] if not (hole and abs(x) < 3) else [(-half, -4.4), (3.6, half)]
            for a, b in spans:
                box("oak_dark", (wide, b - a, .18), (x, (a + b) / 2, 11.89), edge=0)
    box("oak_dark", (.34, 2 * half, .3), (-4 + .17, 0, 11.83), edge=0)
    if level < 2:
        with placed((0, 0, 10.98 if beam_ else 11.6)):
            lathe("oak_dark", [(0, -.5), (.10, -.42), (.22, -.2), (.26, 0), (.26, .1)], sides=(12, 6)[level])
            cog("bronze", 12, .10, .07, (0, 0, -.03), spokes=0)
        for s in (-1, 1) if beam_ else (-1,):
            block("oak_dark", (-4, s * half - .14, 11.0), (4, s * half + .14, 11.6), leave="ew")
        if level == 0 and beam_:
            for y in (-6, -3, 3, 6):
                for s in (-1, 1):
                    bolt((s * .255, y, 11.33), Y90 if s > 0 else turned(0, -pi / 2), .07)


@piece(tris=(3000, 600, 180, 24))
def gallery_floor(level, long=8.0, deep=15.6, beams=(0.0,), open_=0):
    """The west gallery: flags on oak, its top at z 0. x along, y across: the open edge at -y. Its beams run on to the pillars.
    open_: 1 or -1 leaves out the way of the stairs on that side of its middle."""
    w, h = long / 2, deep / 2
    # The hole: 2.4 wide, 7.5 long, 2.4 m from the outer wall (+y); the piece of the end is 17.6 m long.
    hole = None
    if open_:
        a, b = (-2.3, 5.2) if open_ > 0 else (-5.2, 2.3)
        hole = (a, h - 4.8, b, h - 2.4)
    spans = [(-w, -h, w, h)] if not hole else [(-w, -h, w, hole[1]), (-w, hole[3], w, h), (-w, hole[1], hole[0], hole[3]), (hole[2], hole[1], w, hole[3])]
    for x0, y0, x1, y1 in spans:
        many("paving", [[(x0, y0, 0), (x1, y0, 0), (x1, y1, 0), (x0, y1, 0)]])
        if level < 3:
            many("oak_dark", [[(x0, y1, -.12), (x1, y1, -.12), (x1, y0, -.12), (x0, y0, -.12)]])
    if hole and level < 3:
        x0, y0, x1, y1 = hole
        many("stone_cut", [[(x0, y1, 0), (x0, y0, 0), (x0, y0, -.4), (x0, y1, -.4)][::-1], [(x1, y0, 0), (x1, y1, 0), (x1, y1, -.4), (x1, y0, -.4)][::-1],
                           [(x0, y0, 0), (x1, y0, 0), (x1, y0, -.4), (x0, y0, -.4)][::-1], [(x1, y1, 0), (x0, y1, 0), (x0, y1, -.4), (x1, y1, -.4)][::-1]])
    if level == 3:
        many("oak_dark", [[(-w, -h, -.4), (w, -h, -.4), (w, -h, 0), (-w, -h, 0)]])
        return
    e = .012 if level == 0 else 0
    n = round(deep / (.78 if level == 0 else 2.6))
    for k in range(n):                  # joists along the church
        y = -h + deep * (k + .5) / n
        cuts = [(-w, w)]
        if hole and hole[1] - .1 < y < hole[3] + .1:
            cuts = [(-w, hole[0]), (hole[2], w)]
        for a, b in cuts:
            block("oak_dark", (a, y - .09, -.36), (b, y + .09, -.12), leave="uew")
    for x in beams:                     # the great beams go on to the pillars and rest in them
        cut_ = hole and hole[0] < x < hole[2]
        to = hole[1] - .02 if cut_ else h
        box("oak_dark", (.42, to + h + 2.9, .54), (x, (to - h - 2.9) / 2, -.62), edge=e, rounds=1)
        for y, s in ((-h - 2.9, 1), (h, -1)):
            if cut_ and s < 0:
                continue
            q = (7, 3, 1)[level]
            arch = [(s * 1.9 * (1 - math.cos(pi / 2 * i / q)), -2.3 + 1.45 * math.sin(pi / 2 * i / q)) for i in range(q + 1)]
            if -2.3 + 4.5 > 1.95:
                plate("oak_dark", [(y + a, b) for a, b in [(0, -.88), *arch, (s * 2.1, -.88)]], .26, (x, 0, 0), turned(0, 0, pi / 2) @ X90, edge=e, rounds=1)
                box("stone_cut", (.5, .3, .22), (x, y + s * .13, -2.40), edge=.03 if level == 0 else 0)
    # The edge: a moulded stone string under the rail.
    course(level, -w, w, -.42, -h, -1, .14, .42)
    many("oak_dark", [[(-w, -h, -.4), (w, -h, -.4), (w, -h, 0), (-w, -h, 0)]])


@piece(tris=(2600, 500, 90, 16))
def gallery_rail(level):
    """Four metres of the pierced stone rail, 1.1 m high; both sides alike. One can shoot over it, not through it."""
    h, t = 1.1, .2
    if level == 3:
        block("stone_cut", (-2, -.17, 0), (2, .17, h), leave="d")
        return
    e = .015 if level == 0 else 0
    cap = [(-t, h - .14), (t, h - .14), (t, h - .05), (t - .07, h), (-t + .07, h), (-t, h - .05), (-t, h - .14)]
    for k in range(3 if level == 0 else 1):
        n = 3 if level == 0 else 1
        drawn("lime", cap, -2 + 4 * k / n + .003, -2 + 4 * (k + 1) / n - .003)
    block("stone_cut", (-2, -.18, 0), (2, .18, .16), leave="d")
    if level == 2:
        block("stone_cut", (-2, -.10, .16), (2, .10, h - .14), leave="ud")
        return
    # Panels: a pointed pair and a small wheel, cut right through a slab; the bars stand in front of it.
    count = 6
    step = 4 / count
    holes = []
    q = (4, 2)[level]
    for k in range(count):
        x = -2 + step * (k + .5)
        for s in (-1, 1):
            holes.append([(x + s * .135 - .055, .285), *[(x + s * .135 + a, b) for a, b in pointed(.11, .62, q, 1.0)], (x + s * .135 + .055, .285)])
        if level == 0:
            holes.append(circle(.055, 8, (x, .83)))
    body("stone_cut", [(-2, .16), (2, .16), (2, h - .14), (-2, h - .14)], -.07, .07, holes, leave=lambda a, b: abs(a[0]) == 2 or abs(a[1] - b[1]) < 1e-6 and a[1] in (.16, h - .14))
    for k in range(count + 1):
        x = -2 + step * k
        w = .055
        for s in (-1, 1):
            if k == 0 and s < 0 or k == count and s > 0:
                continue
        a, b = max(-2, x - w), min(2, x + w)
        block("stone_cut", (a, -.15, .16), (b, .15, h - .14), leave="ud")
        if k < count and level == 0:
            for side in (-1, 1):
                mould("stone_cut", [(x + step / 2 + p, q_) for p, q_ in pointed(step - .12, .55, 4, .8)], [(0, .07), (0, .13), (.06, .13), (.06, .07)], side)


@piece(tris=(2600, 600, 200, 60))
def gallery_stairs(level):
    """Fifteen steps of 0.3 to the gallery, 2.4 m wide, solid to the ground, going up to +y from 0, 0, 0."""
    n = 15
    w = 1.2
    if level == 3:
        many("ashlar", [[(-w, 0, .1), (w, 0, .1), (w, 7.4, 4.5), (-w, 7.4, 4.5)], [(w, 0, 0), (w, 7.5, 0), (w, 7.5, 4.5)], [(-w, 7.5, 0), (-w, 0, 0), (-w, 7.5, 4.5)], [(w, 7.5, 0), (-w, 7.5, 0), (-w, 7.5, 4.5), (w, 7.5, 4.5)]])
        return
    steps, edge = [], []
    outline = [(0, 0)]
    for k in range(n):
        y, z = k * .5, (k + 1) * .3
        if level == 0:
            block("stone_cut", (-w, y - .03, z - .07), (w, y + .5, z), leave="n")
            steps.append([(-w, y, z - .3), (w, y, z - .3), (w, y, z - .07), (-w, y, z - .07)])
        elif level < 3 or k % 3 == 2:
            j = 0 if level < 3 else 2
            steps.append([(-w, y - j * .5, z - .3 * (j + 1)), (w, y - j * .5, z - .3 * (j + 1)), (w, y - j * .5, z), (-w, y - j * .5, z)])
            steps.append([(-w, y - j * .5, z), (w, y - j * .5, z), (w, y + .5, z), (-w, y + .5, z)])
        outline += [(y, z), (y + .5, z)]
    many("stone_cut" if level < 3 else "ashlar", steps)
    outline = [p for i, p in enumerate(outline) if i == 0 or p != outline[i - 1]] + [(7.5, 0)]
    with placed((0, 0, 0), turned(0, 0, pi / 2)):
        sheet("ashlar", outline, w - .0, 1), sheet("ashlar", outline, -w + .0, -1)
    many("ashlar", [[(w, 7.5, 0), (-w, 7.5, 0), (-w, 7.5, 4.5), (w, 7.5, 4.5)]])
    if level == 0:          # a moulded string follows the steps on both sides
        for s in (-1, 1):
            for k in range(3, 12, 5):
                with placed((s * w, k * .5 + .9, 0), turned(0, 0, s * pi / 2)):
                    top = (k + 1) * .3 - .35
                    if top > .7:
                        wide = 1.5
                        spring = max(.2, top - 1.0)
                        mould("stone_cut", [(-wide / 2, 0), *pointed(wide, spring, 6, .62), (wide / 2, 0)], [(0, 0), (0, .06), (.12, .06), (.16, 0)], -1, stones=7)


# ------------------------------------------------------------------------------------------------ things that stand about

@piece(tris=(5000, 900, 160, 24))
def pew(level):
    """Two benches back to back, 6 m, 0.9 high: the pale worn rail on top says that one can jump it."""
    if level > 1:
        block("oak_dark", (-3, -.33, 0), (3, .33, .45), leave="d"), block("oak_dark", (-3, -.08, .45), (3, .08, .9), leave="d")
        return
    e = .008 if level == 0 else 0
    box("lime", (6.0, .20, .07), (0, 0, .865), edge=.02 if level == 0 else 0)
    parts_ = 5
    for k in range(parts_ + 1):
        x = -2.95 + 5.9 * k / parts_
        end = k in (0, parts_)
        w = .10 if end else .07
        shape = [(-.33, 0), (.33, 0), (.33, .44), (.24, .50), (.14, .60), (.12, .83), (-.12, .83), (-.14, .60), (-.24, .50), (-.33, .44)]
        if end and level == 0:
            shape = [(-.34, 0), (.34, 0), (.34, .10), (.30, .14), (.30, .42), (.33, .48), (.27, .56), (.16, .60), (.13, .72), (.13, .83), (-.13, .83), (-.13, .72), (-.16, .60), (-.27, .56), (-.33, .48), (-.30, .42), (-.30, .14), (-.34, .10)]
        plate("oak_dark", shape, w, (x, 0, 0), turned(0, 0, pi / 2) @ X90, edge=e, rounds=1)
        if end and level == 0:
            s = -1 if k == 0 else 1
            cog("bronze", 12, .026, .03, (x + s * .055, 0, .34), Y90, spokes=0)
    for s in (-1, 1):
        box("oak_dark", (5.9, .27, .05), (0, s * .19, .435), edge=.01 if level == 0 else 0, rounds=1)
        box("oak_dark", (5.9, .04, .26), (0, s * .24, .20), edge=e, rounds=1)
        if level < 2:
            box("oak_dark", (5.9, .05, .10), (0, s * .075, .77), edge=e, rounds=1)
    box("oak_dark", (5.9, .05, .40), (0, 0, .64), edge=0)
    if level == 0:
        for k in range(parts_):
            for j in range(4):
                x = -2.95 + 5.9 * (k + (j + .5) / 4) / parts_
                for s in (-1, 1):
                    box("oak_dark", (.05, .03, .22), (x, s * .038, .60), edge=0)


@piece(tris=(3000, 600, 120, 24))
def fallen_stones(level, long=3.0):
    """Stones of the vault where they fell: a length of rib, a capital and wall blocks, 1.5 deep, 1.6 high. Dark to its top."""
    w, d = long / 2, .75
    if level == 3:
        block("ashlar", (-w, -d, 0), (w, d, 1.5), leave="d")
        return
    e = .045 if level == 0 else 0
    luck = Random(int(long * 10))

    def stone(x0, x1, y0, y1, z0, z1, turn=0.0, lean=0.0):
        # A block with knocked corners.
        a, b, c = (x1 - x0) / 2, (y1 - y0) / 2, z1 - z0
        k = [luck.uniform(.06, .24) for _ in range(4)] if level < 2 else [.1] * 4
        ring = [(-a + k[0], -b), (a - k[1], -b), (a, -b + k[1]), (a, b - k[2]), (a - k[2], b), (-a + k[3], b), (-a, b - k[3]), (-a, -b + k[0])]
        plate("stone_cut" if luck.random() < .5 else "slate", ring, c, ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2), turned(lean, 0, turn), edge=e, rounds=2)
    if long > 2.5:
        stone(-w, -.07, -d, d, 0, .84, .0), stone(-.04, w, -d, d - .05, 0, .87, .02)
        stone(-w + .06, .45, -d + .10, d - .06, .83, 1.48, -.05, .02)
    else:
        stone(-w, .3, -d, d, 0, .78), stone(.32, w, -d + .04, d, 0, .92, .02)
        stone(-w + .08, .30, -d + .08, d - .06, .77, 1.50, .06, .02)
    # A length of the rib leans on them, with its moulding.
    r = (.56, w - .02)
    section = [(-.62, 0), (-.62, .64), (-.44, .68), (-.36, .70), (-.16, .74), (-.12, .84), (.12, .84), (.16, .74), (.36, .70), (.44, .68), (.62, .64), (.62, 0)]
    if long < 2.5:
        r = (.34, w - .02)
    n = 2 if long > 2.5 and level == 0 else 1
    base = .86 if long > 2.5 else .90
    scale = .80 if long > 2.5 else .78
    for k in range(n):
        a, b = r[0] + (r[1] - r[0]) * k / n, r[0] + (r[1] - r[0]) * (k + 1) / n
        plate("stone_cut", [(x, z * scale) for x, z in (section if level < 2 else section[::3] + section[-1:])], b - a - .015, ((a + b) / 2, .02, base), turned(0, 0, pi / 2) @ X90, edge=.02 if level == 0 else 0, rounds=1)
    if level < 2:           # chips on the floor, low enough to walk over
        for k in range((14, 5)[level]):
            s = luck.choice((-1, 1))
            size = luck.uniform(.06, .13)
            x, y = luck.uniform(-w - .3, w + .3), s * (d + luck.uniform(.08, .5))
            box("stone_cut" if k % 2 else "ashlar", (size * 1.6, size * 1.2, size * .7), (x, y, size * .3), turned(luck.uniform(-.3, .3), luck.uniform(-.3, .3), luck.uniform(0, 3)), edge=size * .2 if level == 0 else 0, rounds=1)


@piece(tris=(7500, 1200, 200, 24))
def altar(level):
    """The stone altar, 4 x 1.6 m, 1.45 high from the floor of the nave; it stands on the step of the choir."""
    if level == 3:
        block("stone_cut", (-2, -.8, 0), (2, .8, 1.45), leave="d")
        return
    e = .012 if level == 0 else 0
    block("stone_cut", (-1.95, -.75, .40), (1.95, .75, .62), leave="d")
    block("ashlar", (-1.80, -.60, .62), (1.80, .60, 1.24), leave="ud")
    box("lime", (4.0, 1.6, .13), (0, 0, 1.385), edge=.03 if level == 0 else 0)
    box("stone_cut", (3.86, 1.46, .09), (0, 0, 1.28), edge=e)
    if level > 1:
        return
    for turn, wide, deep, count in ((0, 3.6, .60, 6), (pi, 3.6, .60, 6), (pi / 2, 1.2, 1.80, 2), (-pi / 2, 1.2, 1.80, 2)):
        with placed((0, 0, 0), turned(0, 0, turn)):
            step = wide / count
            for k in range(count + 1):
                column("stone_cut", -wide / 2 + step * k, -deep - .045, .62, 1.24, .045, (8, 4)[level], .10 if level == 0 else 0, .12 if level == 0 else 0)
            for k in range(count):
                x = -wide / 2 + step * (k + .5)
                mould("stone_cut", [(x + a, b) for a, b in pointed(step - .10, .86, (5, 2)[level], .75)], [(0, deep), (0, deep + .07), (.05, deep + .07), (.07, deep)], -1)
    for x in (-1.5, -.9, -.3, .3, .9, 1.5) if level == 0 else ():
        cog("bronze", 12, .014, .03, (x, -.62, .86), X90, spokes=0)
        cog("bronze", 12, .014, .03, (x, .62, .86), X90, spokes=0)


@piece(tris=(3000, 400, 60, 12))
def choir_step(level):
    """The raised floor of the choir, 20 x 12 m and 0.45 high, with a pale edge."""
    x, y, h = 10, 6, .45
    block("paving", (-x + .5, -y + .5, 0), (x - .5, y - .5, h), leave="dnsew")
    if level == 3:
        block("paving", (-x, -y, 0), (x, y, h - .01), leave="d")
        return
    e = .02 if level == 0 else 0
    for s in (-1, 1):
        for along, half, off in ((True, x, y), (False, y - .5, x)):
            n = round(half * 2 / 1.25) if level == 0 else 1
            for k in range(n):
                a = -half + 2 * half * (k + .5) / n
                long = 2 * half / n - .006
                size, at_ = ((long, .5, .16), (a, s * (off - .25), h - .08)) if along else ((.5, long, .16), (s * (off - .25), a, h - .08))
                box("lime", size, at_, edge=e, rounds=1)
    block("stone_cut", (-x + .06, -y + .06, 0), (x - .06, y - .06, h - .02), leave="d")


@piece(tris=(2600, 700, 200, 60))
def floor_dial(level):
    """The dial in the floor round the way down, 22 m across: twelve strokes and two rings of bronze laid between the flags."""
    if level == 3:
        lathe("stone_cut", [(10.9, .04), (9.9, .04)], sides=20)
        return
    n = (96, 40, 18)[level]
    for r0, r1, surface, z in ((10.3, 11.0, "stone_cut", .042), (7.3, 7.7, "stone_cut", .042), (10.55, 10.75, "bronze", .05), (7.45, 7.55, "bronze", .05)):
        lathe(surface, [(r1, z), (r0, z)], sides=n)
    for k in range(12):
        with placed((0, 0, 0), turned(0, 0, -2 * pi * k / 12)):
            for off in ((-.32, .32) if k == 0 else (0,)):
                w = .30 if k % 3 else .40
                ring = [(off - w * .6, 7.9), (off + w * .6, 7.9), (off + w, 9.7), (off, 10.15), (off - w, 9.7)] if k else [(off - .16, 7.9), (off + .16, 7.9), (off + .26, 9.7), (off, 10.15), (off - .26, 9.7)]
                many("lime", [[(x, y, .045) for x, y in ring]])
            if level == 0:
                for j in range(1, 5):
                    a = 2 * pi * j / 60
                    many("bronze", [[(10.0 * math.sin(a) + p, 10.0 * math.cos(a) + q, .044) for p, q in ((-.05, -.05), (.05, -.05), (.05, .05), (-.05, .05))]])


# ------------------------------------------------------------------------------------------------ the clock that fell

@piece(tris=(20000, 3000, 500, 60))
def great_wheel(level):
    """The great wheel of the clock, 96 teeth, 11.8 m, in twelve cast parts on oak and iron; two parts are gone.
    It stands in x, z with its axle at 0, 0, 0; the barrel for the chain is behind it, at +y."""
    teeth, module = 96, .12
    r = teeth * module / 2
    top, root, inner = r + module, r - 1.2 * module, r - .62
    gone = (2, 3)                       # parts of the rim that are lost, counted from the right against the clock
    if level == 3:
        for side in (-1, 1):
            quads = [[(q * math.cos(a), side * .1, q * math.sin(a)) for q, a in ((r, a0), (r, a1), (inner - .1, a1), (inner - .1, a0))] for k in range(12) if k not in gone for a0, a1 in ((2 * pi * k / 12, 2 * pi * (k + 1) / 12),)]
            for k in range(3):
                a = pi * k / 3 + .2
                d, q = V((math.cos(a), 0, math.sin(a))) * inner, V((-math.sin(a), 0, math.cos(a))) * .2
                quads.append([d + q, -d + q, -d - q, d - q])
            many("bronze", [p if (V(p[1]) - V(p[0])).cross(V(p[2]) - V(p[0])).y * side > 0 else p[::-1] for p in quads])
        return
    for k in range(12):
        if k in gone:
            continue
        a0, a1 = 2 * pi * k / 12, 2 * pi * (k + 1) / 12
        outline = []
        for i in range(8):
            t = 2 * pi / teeth
            m = a0 + (i + .5) * t
            shape = ((-.5, root), (-.30, root + .02), (-.24, r), (-.12, top), (.12, top), (.24, r), (.30, root + .02)) if level == 0 else ((-.5, root), (0, top)) if level == 1 else ((-.5, r),)[: 1 if i % 4 == 0 else 0]
            outline += [(q * math.cos(m + f * t), q * math.sin(m + f * t)) for f, q in shape]
        outline.append((root * math.cos(a1), root * math.sin(a1)))
        n = (8, 2, 1)[level]
        end = 0
        if k == 1:                      # the broken end of the last part
            outline = outline[:-22] if level == 0 else outline
            end = .19 if level == 0 else 0
        if k == 4:
            outline = outline[14:] if level == 0 else outline
        outline += [(inner * math.cos(a1 - end - (a1 - a0 - end) * q / n), inner * math.sin(a1 - end - (a1 - a0 - end) * q / n)) for q in range(n + 1)]
        plate("bronze", outline, .20, turn=X90, edge=.012 if level == 0 else 0, rounds=1)
        if level < 2:                   # joint plates with their bolts
            for side in (-1, 1):
                if (k - 1) % 12 in gone:
                    continue
                m = r - .40
                plate("iron_forged", [(m - .17, -.34), (m + .17, -.34), (m + .17, .34), (m - .17, .34)], .05, (0, side * .125, 0), turned(0, -a0, 0) @ X90, edge=.01 if level == 0 else 0, rounds=1)
                if level == 0:
                    for u in (-.22, .22):
                        for v in (-.09, .09):
                            q = V((m + v, u))
                            x, z = q.x * math.cos(a0) - q.y * math.sin(a0), q.x * math.sin(a0) + q.y * math.cos(a0)
                            lathe("iron_forged", [(.045, 0), (.04, .035), (0, .045)], (x, side * .15, z), X90 if side < 0 else turned(-pi / 2), sides=6)
    # A second ring with pins inside the rim lifts the hammers of the bell.
    sides = (72, 20, 12)[level]
    if level < 2:
        start, end = 2 * pi * 4 / 12, 2 * pi * 14 / 12
        for y in (-.17, .17)[:2 - level]:
            with placed((0, y, 0), X90):
                lathe("iron_forged", [(3.95, -.03), (4.15, -.03), (4.15, .03), (3.95, .03), (3.95, -.03)], sides=sides, start=start, end=end)
        if level == 0:
            for k in range(30):
                a = start + (end - start) * (k + .5) / 30
                rod("bronze", (4.05 * math.cos(a), -.32, 4.05 * math.sin(a)), (4.05 * math.cos(a), .32, 4.05 * math.sin(a)), .035, sides=8, edge=0)
    # Twelve oak spokes in iron shoes; three are snapped.
    short = {2: .52, 3: .30, 8: .74}
    for k in range(12):
        a = 2 * pi * (k + .5) / 12
        far = (inner + .12) * short.get(k, 1.0)
        d = V((math.cos(a), 0, math.sin(a)))
        with placed((0, 0, 0), turned(0, -a, 0)):
            w0, w1 = .21, .13
            if k in short:
                tip_ = [(far, w1 * .9), (far + .35, w1 * .3), (far + .1, 0), (far + .28, -w1 * .5), (far - .05, -w1)]
            else:
                tip_ = [(far, w1), (far, -w1)]
            plate("oak_dark", [(.62, -w0), *tip_[::-1], (.62, w0)], .20, turn=X90, edge=.015 if level == 0 else 0, rounds=1)
            if level == 0:
                for side in (-1, 1):
                    plate("iron_forged", [(.6, -.16), (1.7, -.05), (1.85, 0), (1.7, .05), (.6, .16)], .035, (0, side * .115, 0), X90, edge=0)
                    if k not in short:
                        plate("iron_forged", [(far - .75, 0), (far - .6, -.06), (far + .1, -.20), (far + .1, .20), (far - .6, .06)], .035, (0, side * .118, 0), X90, edge=0)
                    if level == 0:
                        for x in (.85, 1.2, 1.55):
                            lathe("bronze", [(.035, 0), (.025, .025), (0, .03)], (x, side * .132, 0), X90 if side < 0 else turned(-pi / 2), sides=6)
    # Hub, axle, and the barrel that the chain ran on.
    n = (40, 12, 5)[level]
    with placed((0, 0, 0), X90):        # z of this place looks to -y
        lathe("bronze", [(0, .34), (.36, .34), (.42, .28), (.42, .20), (.86, .20), (.95, .13), (.95, -.13), (.86, -.20), (0, -.20)], sides=n)
        lathe("iron_forged", [(0, -2.15), (.17, -2.15), (.19, -2.1), (.19, .95), (.15, 1.0), (0, 1.0)], sides=max(4, n // 2))
        lathe("oak_dark", [(.19, -1.55), (.50, -1.55), (.50, -.45), (.19, -.45)], sides=n)
        for z in (-1.60, -.42) if level < 2 else ():
            lathe("iron_forged", [(.19, z - .04), (.68, z - .04), (.68, z + .04), (.19, z + .04)], sides=n)
        if level < 2:
            cog("bronze", 12, .075, .09, (0, 0, .62), spokes=0)
    if level < 2:
        turns = (5, 3)[level]
        path = [(.56 * math.cos(t), .60 + .78 * t / (2 * pi * turns), .56 * math.sin(t)) for t in (2 * pi * turns * i / (turns * (14, 5)[level]) for i in range(turns * (14, 5)[level] + 1))]
        sweep("iron_forged", path, .07 if level else [(-.07, -.05), (.07, -.05), (.07, .05), (-.07, .05)])
    # It hangs from the stone where the ribs cross: two iron straps either side of the wheel, held together by a yoke.
    lift = 7.6
    for y in (-.72, 1.85):
        beam("iron_forged", (0, y, -.35), (0, y * .55, lift - .6), .26, .07, edge=.01 if level == 0 else 0)
        if level < 2:
            tube("iron_forged", (0, y - .07, 0), (0, y + .07, 0), .36, .18, sides=(20, 10)[level], edge=0)
    if level < 2:
        beam("iron_forged", (0, -.60, lift - .6), (0, 1.25, lift - .6), .16, .16, edge=.01 if level == 0 else 0)
        sweep("iron_forged", [(0, .3 + .26 * math.sin(t), lift - .3 - .26 * math.cos(t)) for t in (2 * pi * i / (16, 6)[level] for i in range((16, 6)[level]))], [(-.06, -.06), (.06, -.06), (.06, .06), (-.06, .06)], closed=True)
        rod("iron_forged", (0, .3, lift - .1), (0, 0, lift + .5), .09, sides=8, edge=0)


@piece(tris=(16000, 2600, 260, 40))
def weight(level, high=8.4):
    """The weight of the clock, a bronze drum 2.4 m tall on its last chain. 0, 0, 0 is its lowest point; the chain goes up to `high`."""
    n = (48, 16, 10, 4)[level]
    drum = [(0, 0), (.10, .02), (.16, .10), (.34, .20), (.62, .30), (.80, .36), (.86, .42), (.86, .54), (.80, .58), (.78, .62), (.78, 1.86), (.80, 1.90), (.86, 1.94), (.86, 2.06), (.80, 2.12), (.60, 2.20), (.30, 2.28), (.12, 2.40), (0, 2.40)]
    if level > 1:
        drum = [(0, 0), (.82, .38), (.82, 2.06), (.2, 2.36), (0, 2.36)]
    lathe("bronze", drum, sides=n)
    if level > 1:
        lathe("iron_forged" if level < 3 else "bronze", [(.07, 2.3), (.07, high)], sides=4)
        return
    # Bands, twelve strokes round it, and a ring of teeth: it was wound up by a pinion.
    for z in (.72, 1.76):
        lathe("iron_forged", [(.78, z - .06), (.81, z - .06), (.81, z + .06), (.78, z + .06)], sides=n)
    for k in range(12):
        a = 2 * pi * k / 12
        with placed((0, 0, 0), turned(0, 0, a)):
            plate("brass", [(-.045, .92), (.045, .92), (.07, 1.44), (0, 1.56), (-.07, 1.44)], .06, (0, -.79, 0), X90, edge=.008 if level == 0 else 0, rounds=1)
            if level == 0:
                for z in (.72, 1.76):
                    for t in (-.13, .13):
                        lathe("iron_forged", [(.03, 0), (.022, .02), (0, .025)], (.81 * math.sin(t), -.81 * math.cos(t), z), X90 @ turned(0, t), sides=6)
    cog("bronze", 48, .0375, .08, (0, 0, .48), spokes=0, bore=.5) if level == 0 else None
    # The eye and the chain.
    ring = [(.17 * math.cos(t), 0, 2.52 + .17 * math.sin(t)) for t in (2 * pi * i / (16, 8)[level] for i in range((16, 8)[level]))]
    sweep("iron_forged", ring, .045, closed=True, round_=(1, -2)[level])
    link, wire = .46, .038
    count = round((high - 2.62) / (link * .74))
    for k in range(count):
        with placed((0, 0, 2.62 + (high - 2.62) * (k + .5) / count), turned(0, 0, pi / 2 * (k % 2))):
            w, h = link * .27, link * .23
            m = (6, 2)[level]
            oval = [(w * math.cos(t), 0, h + w * math.sin(t)) for t in (pi * i / m for i in range(m + 1))]
            oval += [(-x, 0, -z) for x, _, z in oval]
            sweep("iron_forged", oval, wire if level == 0 else [(-wire, -wire), (wire, -wire), (wire, wire), (-wire, wire)], closed=True, round_=-1)


@piece(tris=(9000, 1600, 260, 40))
def wreck(level):
    """Smaller wheels of the clock and a bent shaft, as they lie in the broken walls; the foot of the large one at 0, 0, 0."""
    shaft = [(-4.2, .25, 1.35), (-2.0, .22, 1.62), (0, .2, 1.75), (1.6, .25, 1.95), (2.7, .35, 2.45), (3.4, .5, 3.25)]
    if level == 3:
        plate("bronze", circle(1.75, 10), .14, (0, 0, 1.7), turned(pi / 2 - .12), edge=0)
        return
    with placed((0, 0, 1.75), turned(pi / 2 - .10)):
        if level < 2:
            cog("bronze", 48, .072, .13, spokes=6, hub=.36, rim=.17) if level == 0 else plate("bronze", circle(1.75, 24), .13, holes=[circle(1.42, 16)], edge=0)
            if level:
                for k in range(3):
                    box("bronze", (2.9, .16, .10), (0, 0, 0), turned(0, 0, pi * k / 3), edge=0)
        else:
            plate("bronze", circle(1.75, 14), .13, holes=[circle(1.40, 10)], edge=0)
    sweep("iron_forged", shaft, .10 if level == 0 else [(-.09, -.09), (.09, -.09), (.09, .09), (-.09, .09)])
    if level < 2:
        with placed((2.05, .3, 2.12), turned(0, pi / 2 - .5, .1)):
            cog("bronze", 24, .055, .12, spokes=0 if level else 6, hub=.2)
        with placed((-2.75, .2, 1.52), turned(0, pi / 2 - .12, 0)):
            cog("iron_forged", 12, .085, .26, spokes=0)
            lathe("iron_forged", [(.1, .3), (.24, .3), (.24, .36), (.1, .36)], sides=(16, 8)[level])


@piece(tris=(3600, 800, 160, 24))
def crown(level, drop=3.0):
    """A wheel of the clock hung as a lamp, twelve candles on its teeth; 0, 0, 0 is where its chain is fixed, `drop` above the wheel."""
    if level > 1:
        for y in (-.02, .02)[:1]:
            tube("bronze", (0, 0, -drop - .05), (0, 0, -drop + .05), 1.15, 1.0, sides=(12, 6)[level - 2], edge=0) if level == 2 else box("bronze", (2, 2, .08), (0, 0, -drop), edge=0)
        return
    with placed((0, 0, -drop)):
        cog("bronze", 36, .06, .06, spokes=6 if level == 0 else 0, hub=.2, rim=.10)
        for k in range(12):
            a = 2 * pi * k / 12
            x, y = 1.10 * math.cos(a), 1.10 * math.sin(a)
            lathe("iron_forged", [(.02, .0), (.075, .05), (.075, .07), (0, .07)], (x, y, 0), sides=(8, 4)[level])
            lathe("lime", [(.03, .07), (.03, .25), (0, .25)], (x, y, 0), sides=(8, 4)[level])
            lathe("fire", [(0, .25), (.018, .28), (0, .36)], (x, y, 0), sides=(6, 3)[level])
        for k in range(3):
            a = 2 * pi * k / 3
            rod("iron_forged", (.95 * math.cos(a), .95 * math.sin(a), .03), (0, 0, .9), .014, sides=(5, 3)[level], edge=0)
        lathe("bronze", [(0, .8), (.06, .84), (.06, .92), (0, .96)], sides=8)
        rod("iron_forged", (0, 0, .9), (0, 0, drop), .016, sides=(6, 3)[level], edge=0)
    mark("light", (0, 0, .45 - drop), glow="fire", watts=260)


# ------------------------------------------------------------------------------------------------ the layout

@dresses("abbey_church")
def abbey_church(place, put):
    w, d = place.w, place.d
    outer = {t["side"]: t for t in place.things if t["what"] == "wall" and t["thick"] > 1}
    turn_of = {"S": 0, "E": 90, "N": 180, "W": -90}
    for side, wall in outer.items():
        x0, y0, x1, y1 = wall["at"]
        level = side in "NS"
        end = w if level else d
        spot = (lambda s: (s, y0, 0)) if level else (lambda s: (x0, s, 0))
        turn = turn_of[side]
        ways = []                       # what is taken along the wall: (from, to)
        for where, wide, tall, sill in wall["gaps"]:
            if wide == 5:
                put(portal, spot(where), turn, gallery=int(side == "W"))
                ways.append((where - 5, where + 5))
            elif sill:
                put(great_window, spot(where), turn, broken=int(round(abs(where)) % 20 == 5 and side == "W" or abs(where) == 25 and side == "E"))
                ways.append((where - 5, where + 5))
            else:
                put(opening, spot(where), turn, wide=wide, tall=tall, high=EAVE, thick=2 * T, out=True)
                ways.append((where - wide / 2 - .5, where + wide / 2 + .5))
        ways.sort()
        seams, at_ = set(), -end
        for a, b in [*ways, (end, end)]:
            if a - at_ > .1:
                n = max(1, round((a - at_) / 5))
                for k in range(n):
                    put(blank_bay, spot(at_ + (a - at_) * (k + .5) / n), turn, ((a - at_) / n / 5, 1, 1))
                    seams.add(round(at_ + (a - at_) * k / n, 3))
            seams.add(round(a, 3))
            at_ = b
            seams.add(round(b, 3))
        for s in seams:
            if abs(s) < end - 2 and not (level and -28 < s < -24):
                put(buttress, spot(s), turn)
    for x, y, turn in ((w, -d, 0), (w, d, 90), (-w, d, 180), (-w, -d, 270)):
        put(pinnacle, (x, y, 0), turn)
    # Both fronts. The south one has lost its eastern shoulder.
    for y, turn, lost in ((-d + T, 0, 1), (d - T, 180, 0)):
        put(great_gable, (0, y, 0), turn, lost=lost)
        put(dial, (0, y + (-.6 if turn == 0 else .6), 18.0), turn)
    # Roofs over the aisles; one part of each has fallen in, and its ceiling with it.
    holes = {-1: (1, 4, 8), 1: (2, 5, 7)}
    count, long = 11, (2 * d - 1.2) / 11
    for s in (-1, 1):
        for k in range(count):
            y = -d + .6 + long * (k + .5)
            put(slate_roof, (s * 25.15, y, EAVE + .25), 90 if s > 0 else -90, (long / 10, 1, 1), hole=int(k in holes[s]))
    choir = (30.9, d - .6)
    for k in range(2):
        long = (choir[1] - choir[0]) / 2
        put(slate_roof, (0, choir[0] + long * (k + .5), HEAD - .05), 90, long=round(long, 2), half=15.1, rise=round(15.1 * SLOPE, 2))
    # Pillars and what stands on them.
    rows = sorted({(b["at"][0] + b["at"][2]) / 2 for b in place.things if b["what"] == "box" and b["kind"] == "pillar"})
    ys = sorted({round((b["at"][1] + b["at"][3]) / 2, 3) for b in place.things if b["what"] == "box" and b["kind"] == "pillar"})
    wall_end = d - 2 * T
    states = {-1: {-51: 0, -44: 1, -36: 0, -28: 2, -20: 1, -12: 0, -4: 0, 4: 2, 12: 0, 20: 1, 28: 0}, 1: {-51: 2, -44: 2, -36: 1, -28: 0, -20: 0, -12: 1, -4: 0, 4: 0, 12: 2, 20: 0, 28: 0}}
    for x in rows:
        s = 1 if x > 0 else -1
        turn = 180 if s > 0 else 0
        along = 90 if s > 0 else -90
        for y in ys:
            put(nave_pillar, (x, y, 0), turn)
        for a, b in zip([-wall_end, *ys], [*ys, wall_end]):
            long, m = b - a, (a + b) / 2
            if long > 12:
                put(crossing_arch, (x, m, 0), along, (long / 16, 1, 1))
                for k in (-1, 1):
                    put(clerestory, (x, m + k * long / 4, 0), along, (long / 16, 1, 1), state=states[s].get(round(m + k * long / 4), 0))
            else:
                put(nave_arcade, (x, m, 0), along, (long / 8, 1, 1))
                put(clerestory, (x, m, 0), along, (long / 8, 1, 1), state=states[s].get(round(m), 0))
        # The oak ceiling of the aisle: a beam to every pillar and to the middle of the wide arch.
        lines = sorted([*ys, 0.0])
        edges = [-wall_end, *[(a + b) / 2 for a, b in zip(lines, lines[1:])], wall_end]
        for a, b in zip(edges, edges[1:]):
            m = (a + b) / 2
            fallen = any(abs(m - (-d + .6 + (2 * d - 1.2) / 11 * (k + .5))) < 4 for k in holes[s])
            put(aisle_ceiling, (s * 24.3, m, 0), along, ((b - a) / 8, 1, 1), hole=int(fallen), beam_=int(abs(m) > 4))
        for y in (-40.0, -24.0, 24.0, 40.0):
            if not (s > 0 and y == 40.0):
                put(crown, (s * 24.3, y, 10.6), drop=3.0)
    for y in (-12, 12):                 # and lower ones under the gallery, clear of a head by a metre
        put(crown, (-25.8, y, 4.1), drop=1.0)
    whole = dict(left=1.0, right=1.0)
    for y in ys:
        kind = {-48: dict(left=.45, right=.6), -40: whole, -32: dict(left=.75, right=.3), -24: whole, -16: dict(left=.45, right=.6), -8: whole, 8: whole, 16: dict(left=.75, right=.3), 24: whole}.get(round(y), whole)
        if round(y) != 32:
            put(nave_rib, (0, y, 0), 180 if round(y) in (-32, -48) else 0, **kind)
    put(choir_front, (0, 32, 0))
    for a, b in ((32, 40), (40, 48), (48, wall_end)):
        put(choir_vault, (0, (a + b) / 2, 0), 0, (1, (b - a) / 8, 1))
    # Two ribs cross over the middle and carry the wheel.
    wide, deep = SPAN / 2, 8.0
    for s in (-1, 1):
        put(nave_rib, (0, 0, 0), s * math.degrees(math.atan2(deep, wide)), (math.hypot(wide, deep) / wide, 1, 1), **whole)
    put(great_wheel, (0, -1.0, 17.0))
    put(weight, (0, 0, 5.15), high=11.45)
    put(wreck, (14, 21.2, 14.35), 78)
    put(wreck, (-14, -28.6, 14.25), 97)
    put(wreck, (-22.5, -9.9, 15.0), -60)
    # The gallery in the west.
    lift = next(t["high"] for t in place.things if t["what"] == "stairs")
    for y in range(-32, 33, 8):
        put(gallery_floor, (-25.8, y, lift), 90)
    for s in (-1, 1):
        put(gallery_floor, (-25.8, s * 44.8, lift), 90, long=17.6, beams=(s * -4.8, s * 3.2), open_=s)
    for one in place.things:
        if one["what"] == "stairs":
            put(gallery_stairs, (*one["at"], one["y"]), 0 if one["way"] == "N" else 180)
        elif one["what"] == "wall" and one["y"] > 1:
            for part, at_, turn, *rest in wall_parts(one, margin=0, sizes=(4.0,)):
                if part == "plain":
                    put(gallery_rail, (*at_, one["y"]), turn, (rest[1], 1, 1))
        elif one["what"] == "wall" and one["kind"] == "stone":
            for part, at_, turn, *rest in wall_parts(one, sizes=(2.0,)):
                if part == "plain":
                    put(low_wall, (*at_, 0), turn, (rest[1], 1, 1), high=one["high"], thick=one["thick"])
                else:
                    wide_, tall, sill = rest[0]
                    put(opening, (*at_, 0), turn, wide=wide_, tall=tall, high=one["high"], thick=one["thick"])
        elif one["what"] == "cover":
            long_, turn = abs(one["long"]), 0 if one["long"] > 0 else 90
            if one["kind"] == "timber":
                put(pew, (*one["at"], 0), turn)
            elif one["deep"] == 1.6:
                put(altar, (*one["at"], 0), turn)
            else:
                put(fallen_stones, (*one["at"], 0), turn + (180 if one["at"][0] > 0 else 0), long=float(long_))
        elif one["what"] == "box" and one["kind"] == "floor":
            a = one["at"]
            put(choir_step, ((a[0] + a[2]) / 2, (a[1] + a[3]) / 2, 0))
    # Floor: flags in fields of 9.6 m, so that their pattern runs on.
    for i in range(7):
        x = -(w - 2 * T) + 9.6 * (i + .5)
        for j in range(12):
            y = -wall_end + 9.6 * j
            deep = min(9.6, wall_end - y)
            if deep > .1:
                put(paved, (x, y + deep / 2, 0), long=9.6, wide=round(deep, 2))
    put(floor_dial, (0, 0, 0))
    stairheads(place, put)
