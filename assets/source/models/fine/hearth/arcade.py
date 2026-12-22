"""The arcade under the furnace: eight carved piers with pointed arches, the cornice, the iron ring that holds the
thrust, and the ash pan.

Stands on the sole (z .30) and carries the kerb of the furnace (z 2.28). Angles as in furnace.py: piers at
22.5 + 45 n, openings between them. A side of the arcade is drawn looking east: x out of the wall, y along it, z up.
Every stone is its own piece with its own joints; faces are a little uneven and always inwards of the true line, so
that no stone reaches into the next."""
import kit
from kit import *
from mathutils import noise
from hearth.furnace import MIDDLE, EIGHTH, COLUMNS, BETWEEN, polar, coal, iron_ring, stud, wall_stud, facing

SOOT = [((0, -.15, 2.35), .88, .85), ((0, -.15, .42), .56, 1.9)] + \
       [((.93 * math.cos(a), .93 * math.sin(a) - .15, 1.98), .30, .55) for a in BETWEEN] + \
       [((.80 * math.cos(a), .80 * math.sin(a) - .15, z), .26, 1) for a in BETWEEN for z in (1.52, 1.70, 1.86, 2.02)]      # smoke on the inside of the arches

R = .95                                 # the piers' circle
FOOT, SPRING, WALL_TOP, BED, TOP = .30, 1.345, 2.055, 2.130, 2.280
HALF = R * math.sin(pi / 8)             # half a side, from middle to pier
FACE = R * math.cos(pi / 8)             # middle of the wall's thickness, from the axis
WIDE = 2 * HALF - .17                   # clear width between the piers
BEND = WIDE * .92                       # radius of the arches
OFF = BEND - WIDE / 2                   # their middles stand this far beyond the middle of the opening
INNER, OUTER = .075, .150               # the two orders, from the opening outwards
GAP = .0026


# ---------------------------------------------------------------------------------------------- one stone

def lump(rnd, middle, along, size):
    """What a knock takes out: a rough ball, longer along the edge."""
    ball = bmesh.new()
    bmesh.ops.create_icosphere(ball, subdivisions=1, radius=1)
    turn = V(along).to_track_quat("X", "Z").to_matrix()
    shift = V((rnd.random(), rnd.random(), rnd.random())) * 50
    for v in ball.verts:
        q = v.co * (1 + .55 * noise.noise(v.co * 1.7 + shift))
        v.co = V(middle) + turn @ V((q.x * size * rnd.uniform(1.5, 1.6), q.y * size, q.z * size))
    ball.verts.index_update()
    got = [v.co[:] for v in ball.verts], [[v.index for v in f.verts] for f in ball.faces]
    ball.free()
    return got


def stone(points, faces, place=None, clips=(), mirror=None, edge=.0045, chips=.5, rough=.0026, grid=.055, big=.011, seen=None, rounds=2, sharp=35):
    """A dressed stone. clips: (point, normal) of planes, what lies beyond goes. mirror: normal of an upright plane
    through the axis where the stone turns the corner. chips: how many knocks on edges that `seen(point)` accepts."""
    rnd = dice()
    mesh = raw(points, faces)
    shape = bmesh.new()
    shape.from_mesh(mesh)

    def everything():
        return shape.verts[:] + shape.edges[:] + shape.faces[:]
    for co, no in clips:
        got = bmesh.ops.bisect_plane(shape, geom=everything(), dist=1e-6, plane_co=co, plane_no=no, clear_outer=True)
        rim = [e for e in got["geom_cut"] if isinstance(e, bmesh.types.BMEdge)]
        if rim:
            bmesh.ops.holes_fill(shape, edges=rim)
    if mirror:
        no = V(mirror)
        bmesh.ops.bisect_plane(shape, geom=everything(), dist=1e-6, plane_co=(0, 0, 0), plane_no=no, clear_outer=True)
        twin = bmesh.ops.duplicate(shape, geom=everything())["geom"]
        for v in twin:
            if isinstance(v, bmesh.types.BMVert):
                v.co -= no * (2 * v.co.dot(no))
        bmesh.ops.remove_doubles(shape, verts=shape.verts, dist=2e-5)
    shift = V((rnd.random(), rnd.random(), rnd.random())) * 90

    def uneven(points_):
        shape.normal_update()
        sink = [(v, v.normal * rough * min(1, max(0, .5 + .9 * noise.noise(v.co * 13 + shift)))) for v in points_]
        for v, by in sink:
            v.co -= by
    bmesh.ops.recalc_face_normals(shape, faces=shape.faces)
    corners = set(shape.verts)
    uneven(corners)
    low = [min(v.co[i] for v in shape.verts) for i in range(3)]
    high = [max(v.co[i] for v in shape.verts) for i in range(3)]
    size = [b - a for a, b in zip(low, high)]
    for i in range(3):                  # large stones are cut where make.py would cut them again
        steps = int(size[i] / .09) if max(size) > .18 else round(size[i] / grid)
        way = V([float(i == k) for k in range(3)])
        for s in range(1, steps):
            bmesh.ops.bisect_plane(shape, geom=everything(), dist=2e-4, plane_co=way * (low[i] + size[i] * s / steps), plane_no=way)
    uneven([v for v in shape.verts if v not in corners])
    shape.normal_update()
    edges = [e for e in shape.edges if len(e.link_faces) == 2 and e.is_convex and e.calc_face_angle(0) > .9 and
             (seen is None or seen((e.verts[0].co + e.verts[1].co) / 2))]
    count = int(chips) + (rnd.random() < chips % 1)
    balls = []
    if edges and count:
        for e in rnd.choices(edges, [e.calc_length() for e in edges], k=count):
            n = (e.link_faces[0].normal + e.link_faces[1].normal).normalized()
            size = big * rnd.choice((.6, .7, .8, 1, 1.35))
            balls.append(lump(rnd, e.verts[0].co.lerp(e.verts[1].co, rnd.random()) + n * size * .52, e.verts[1].co - e.verts[0].co, size))
    shape.to_mesh(mesh)
    shape.free()
    thing = finish(mesh, "stone_cut", place, edge, rounds, sharp=sharp)
    for ps, fs in balls:
        tool = finish(raw(ps, fs), "stone_cut", place, edge=0)
        parts.pop()
        tool["tool"] = True
        away = thing.modifiers.new("chip", "BOOLEAN")           # after the round edges, so that the knock stays rough
        away.operation, away.solver, away.object = "DIFFERENCE", "EXACT", tool
    return thing


def whole():
    """A knock now and then breaks the sum and the stone is lost: such a stone keeps its edges."""
    bpy.context.view_layer.update()
    seen = bpy.context.evaluated_depsgraph_get()
    for thing, _ in parts:
        knocks = [m for m in thing.modifiers if m.type == "BOOLEAN"]
        if knocks:
            size = [max(v.co[i] for v in m.vertices) - min(v.co[i] for v in m.vertices) if len(m.vertices) else 0 for m in (thing.data, thing.evaluated_get(seen).data) for i in range(3)]
            if any(abs(size[i] - size[i + 3]) > .02 for i in range(3)):
                for m in knocks:
                    thing.modifiers.remove(m)


def skin(sections):
    n, k = len(sections), len(sections[0])
    faces = [(i * k + q, i * k + (q + 1) % k, (i + 1) * k + (q + 1) % k, (i + 1) * k + q) for i in range(n - 1) for q in range(k)]
    return [p for s in sections for p in s], faces + [tuple(range(k - 1, -1, -1)), tuple(range((n - 1) * k, n * k))]


def upright(outline, low, high):
    return skin([[(x, y, z) for x, y in outline] for z in (low, high)])


def one(surface, build, place=None, key=None):
    """What `build` makes becomes one piece: carved out of one block."""
    def join():
        before, start = kit._state["place"], len(parts)
        kit._state["place"] = Matrix()
        build()
        kit._state["place"] = before
        whole = bmesh.new()
        for thing, _ in parts[start:]:
            part = thing.data.copy()
            part.transform(thing.matrix_world)
            whole.from_mesh(part)
            bpy.data.objects.remove(thing)
        del parts[start:]
        mesh = bpy.data.meshes.new("part")
        whole.to_mesh(mesh)
        whole.free()
        return finish(mesh, surface, edge=0, uv=False)
    if key:
        return kit._repeat(key, join, place or Matrix())
    thing = join()
    thing.matrix_world = kit._state["place"] @ (place or Matrix())
    return thing


# ---------------------------------------------------------------------------------------------- piers

SHAFTS = [i * pi / 2 for i in range(4)]
STEP, THIN = .088, .043                 # four slim shafts, this far from the middle of the pier


def feet():
    for a in SHAFTS:
        lathe("stone_cut", [(0, -.003), (.088, -.003), (.089, .044), (.086, .052), (.079, .057), (.075, .064), (.074, .072), (.0785, .085), (.071, .098), (.063, .101), (.060, .106),
                            (.0605, .114), (.0665, .121), (.065, .131), (.050, .138), (0, .138)], polar(STEP, a), sides=18)


def leaf():
    """A stiff leaf that grows up the bell and curls over under the slab."""
    rib = [(.044, .022, .009, .005), (.0475, .046, .0135, .008), (.053, .068, .0170, .010), (.063, .086, .0185, .012), (.076, .096, .0175, .014), (.087, .097, .0155, .015), (.0915, .090, .0130, .013), (.090, .081, .0090, .009), (.084, .076, .003, .003)]
    ring = []
    for i, (r, z, w, t) in enumerate(rib):
        a, b = rib[max(0, i - 1)], rib[min(len(rib) - 1, i + 1)]
        d = V((b[0] - a[0], b[1] - a[1])).normalized()
        n = V((d.y, -d.x))              # out of the bell
        ring.append([(r + n.x * h, y, z + n.y * h) for y, h in ((-w, 0), (-w * .62, t * .75), (0, t * .95), (w * .62, t * .75), (w, 0), (0, -t * .3))])
    mesh = raw(*skin(ring))
    shape = bmesh.new()
    shape.from_mesh(mesh)
    bmesh.ops.recalc_face_normals(shape, faces=shape.faces)
    shape.to_mesh(mesh)
    shape.free()
    return finish(mesh, "stone_cut", edge=0)


def heads():
    for a in SHAFTS:
        lathe("stone_cut", [(0, 0), (.046, 0), (.054, .004), (.056, .010), (.052, .016), (.045, .019), (.0445, .030), (.048, .062), (.058, .092), (.072, .108), (.076, .114), (.076, .118), (.085, .123),
                            (.087, .130), (.086, .153), (0, .153)], polar(STEP, a), sides=18)
        for i in range(-2, 3):
            leaf().matrix_world = at(polar(STEP, a), turned(0, 0, a + i * EIGHTH))


def core(low, high):
    """The stem of the pier: hollows in its four sides, where the shafts stand free."""
    line, half = [], .078
    for a in SHAFTS:
        c = polar(STEP, a)
        wide = math.acos((STEP - half) / (THIN + .006))
        for t in [pi - wide + 2 * wide * i / 6 for i in range(7)][::-1]:
            line.append((c + polar(THIN + .006, a + t)).xy)
        for x, y in ((half, .066), (.066, half)):
            line.append((x * math.cos(a) - y * math.sin(a), x * math.sin(a) + y * math.cos(a)))
    stone(*upright(line, low, high), edge=.0035, chips=.5, big=.010, grid=.12, rounds=1)


def pier():
    """Round z, its outer side to +x. Lime beds lie where it carries the arches."""
    lathe("lime", [(.128, SPRING - .008), (.128, SPRING + .006)], sides=16)
    outside = lambda p: p.x > -.05
    stone(*upright(circle(.176, 8, start=pi / 8), FOOT - .002, FOOT + .100), edge=.008, grid=.17, rounds=1, chips=3.5, big=.024, seen=lambda p: outside(p) and p.z > FOOT + .03)
    foot, head = FOOT + .100, SPRING - .045
    one("stone_cut", feet, at((0, 0, foot)), ("feet",))
    one("stone_cut", heads, at((0, 0, head - .150)), ("heads",))
    middle = (foot + .138 + head - .150) / 2
    core(foot + .05, middle - GAP / 2)
    core(middle + GAP / 2, head - .06)
    long = middle - foot - .138
    for a in SHAFTS:
        c = polar(STEP, a)
        for z0, z1 in ((foot + .1385, middle - .001), (middle + .001, head - .150)):
            stone(*upright([(p[0] + c.x, p[1] + c.y) for p in circle(THIN, 18)], z0, z1), edge=0, chips=0, rough=.0018, grid=.10)
        # collar over the joint, its lap forged down at the side
        with placed(c + V((0, 0, middle)), turned(0, 0, a + .9)):
            lathe("iron_forged", [(THIN - .001, -.013), (THIN + .004, -.013), (THIN + .006, -.010), (THIN + .006, .010), (THIN + .004, .013), (THIN - .001, .013)], sides=18)
            box("iron_forged", (.006, .022, .022), (THIN + .007, 0, 0), edge=.002)
            stud((THIN + .0098, 0, 0), towards((1, 0, 0)), .005)
    stone(*upright(circle(.170, 8, start=pi / 8), head + .001, SPRING - .001), edge=.007, grid=.17, rounds=1, chips=2.6, big=.018, seen=outside)


# ---------------------------------------------------------------------------------------------- arches and wall

def mitre(s):
    return V((-math.sin(pi / 8), s * math.cos(pi / 8), 0))


def flat(s):
    """The corner over each pier is taken off here; a roll stands before it."""
    n = V((math.cos(pi / 8), s * math.sin(pi / 8), 0))
    return n * (R + .073), n


def hollow(a, b, way, steps=4):
    """Quarter hollow between two points of a moulding, sunk towards `way`."""
    out = []
    for i in range(steps + 1):
        t = i / steps
        dip = math.sin(pi * t) * .30 * math.dist(a, b)
        out.append((a[0] + (b[0] - a[0]) * t + way[0] * dip, a[1] + (b[1] - a[1]) * t + way[1] * dip))
    return out


def both(line):
    """One half of a moulding (from the opening outwards) and its twin on the inner side of the wall."""
    return line + [(r, -d) for r, d in reversed(line)]


ROLL = [(.0135 - .0135 * math.cos(t), .050 + .0135 * math.sin(t)) for t in [math.radians(q) for q in (-20, 35, 90, 145)]]
FIRST = both([(.004, .036)] + ROLL + hollow((.030, .054), (.044, .075), (.7, -.7), 2) + [(INNER - GAP / 2, .075)])
SECOND = both([(INNER + GAP / 2, .078)] + hollow((INNER + .006, .082), (INNER + .030, .108), (.7, -.7), 3) + [(INNER + .037, .110), (OUTER - GAP / 2, .110)])
SPREAD = [(r if r < OUTER - .01 else OUTER + .10, d) for r, d in SECOND]


def wedge_stone(line, s, t0, t1, first=False, last=False, corner=False, **more):
    """A stone of an arch: the moulding `line` carried from angle t0 to t1 of the arch; the last one ends at the middle."""
    rings = []
    push = dice().uniform(-.0015, .0015)
    for i in range(3):
        ring = []
        for r, d in line:
            q = BEND + r
            a = t0 + (0 if first else GAP / 2 / q)
            b = (math.acos(OFF / q) - GAP / 2 / q) if last else t1 - GAP / 2 / q
            t = a + (b - a) * i / 2
            ring.append((FACE + d + push, s * (q * math.cos(t) - OFF), SPRING + q * math.sin(t)))
        rings.append(ring)
    clips = [flat(s)]
    if not corner:
        clips.append((mitre(s) * (-GAP / 2), mitre(s)))
    return stone(*skin(rings), clips=clips, mirror=mitre(s) if corner else None, edge=.0035, rounds=1, sharp=52, seen=lambda p: p.x > FACE + .04, grid=.12, **more)


SET = math.radians(25)                  # up to here two neighbouring arches grow out of common stones


def reach(h):
    """Half the width of the arch at height h above the springing, outside of both orders."""
    q = BEND + OUTER + GAP
    return math.sqrt(max(0, q * q - h * h)) - OFF


def wall_stone(h0, h1, near_, corner=True, s=1, deep=.095):
    """A stone over a pier, round the corner. near_(h): where it begins, from the middle of the opening."""
    rings = []
    for i in range(6):
        h = h0 + (h1 - h0) * i / 5
        a, z = near_(h), SPRING + h
        rings.append([(FACE - deep, s * a, z), (FACE + deep, s * a, z), (FACE + deep, s * (HALF + .12), z), (FACE - deep, s * (HALF + .12), z)])
    return stone(*skin(rings), clips=[flat(s)], mirror=mitre(s), edge=.005, rounds=1, chips=1.1, big=.016, seen=lambda p: p.x > FACE)


def core_lime(up):
    """Lime in the middle of the wall, a finger behind every face, so that no light comes through the joints."""
    q = BEND + .008
    arch_ = [(q * math.cos(up * i / 14) - OFF, SPRING + q * math.sin(up * i / 14)) for i in range(14)] + [(0, SPRING + math.sqrt(q * q - OFF * OFF))]
    arch_ += [(-y, z) for y, z in arch_[-2::-1]]
    around = Matrix(((0, 0, 1), (1, 0, 0), (0, 1, 0))).to_4x4()
    plate("lime", arch_ + [(-HALF, SPRING + .001), (-HALF, WALL_TOP), (HALF, WALL_TOP), (HALF, SPRING + .001)], .030, (FACE, 0, 0), around, edge=0)


def side():
    up = math.acos(OFF / BEND)
    core_lime(up)
    for s in (-1, 1):
        for i in range(5):
            wedge_stone(FIRST, s, up * i / 5, up * (i + 1) / 5, i == 0, i == 4, chips=.35, big=.012)
        for i in range(4):
            wedge_stone(SECOND, s, SET + (up - SET) * i / 4, SET + (up - SET) * (i + 1) / 4, False, i == 3, chips=.6, big=.015)
    for i in range(2):
        wedge_stone(SPREAD, 1, SET * i / 2, SET * (i + 1) / 2, i == 0, corner=True, chips=0)
    h, courses = GAP / 2, (.300, .440, .575, WALL_TOP - SPRING)
    wall_stone(courses[0], courses[1] - h, reach)
    wall_stone(courses[1] + h, courses[2] - h, reach)
    end = .165
    wall_stone(courses[2] + h, courses[3] - h, lambda _: end + h)
    # the stone over the tip, cut out for it
    rings = []
    for i in range(13):
        y = -(end - h) + 2 * (end - h) * i / 12
        q = BEND + OUTER + GAP
        z = max(courses[2] + h, math.sqrt(q * q - (abs(y) + OFF) ** 2))
        rings.append([(FACE + .095, y, SPRING + z), (FACE - .095, y, SPRING + z), (FACE - .095, y, SPRING + courses[3] - h), (FACE + .095, y, SPRING + courses[3] - h)])
    stone(*skin(rings), rounds=1, chips=1.1, big=.016, seen=lambda p: p.x > FACE)


def roll(a):
    """The round line that runs up from the front shaft to the cornice, in three lengths."""
    cuts = (SPRING, SPRING + .300, SPRING + .575, WALL_TOP + .016)
    for z0, z1 in zip(cuts, cuts[1:]):
        c = polar(R + .063, a)
        stone(*upright([(c.x + x, c.y + y) for x, y in circle(.030, 14)], z0 + .0008, z1 - .0008), edge=0, chips=0, rough=.0016, grid=.10)
    with placed(polar(R + .063, a, SPRING)):
        lathe("stone_cut", [(.030, 0), (.040, 0), (.041, .008), (.038, .014), (.033, .017), (.034, .024), (.030, .029)], sides=20)


# ---------------------------------------------------------------------------------------------- cornice

def ring_of(line, count, turn, **more):
    for i in range(count):
        half = pi / count
        rings = []
        for k in range(4):
            t = half * (k / 1.5 - 1)
            rings.append([(r * math.cos(t * (1 - GAP / 2 / r / half)), r * math.sin(t * (1 - GAP / 2 / r / half)), z) for r, z in line])
        stone(*skin(rings), turned(0, 0, turn + 2 * half * i), rounds=1, sharp=45, seen=lambda p: p.x > .97, grid=.13, **more)


def flower():
    """A ball held by four petals, as masons set them into a hollow."""
    for i in range(4):
        rings = [[(math.cos(t) * r * f, math.sin(t) * r * f, z) for t in (-.62, 0, .62) for r in (1,)] + [(.002, 0, z * .3)] for r_, z in ((0, 0),) for f, r_, z in ((.026, 0, .001), (.025, 0, .009))]
        rings.append([(.012 * math.cos(t), .012 * math.sin(t), .013) for t in (-.62, 0, .62)] + [(.002, 0, .010)])
        mesh = raw(*skin(rings))
        finish(mesh, "stone_cut", turned(0, 0, i * pi / 2), edge=0)
    lathe("stone_cut", [(.0115, .006), (.0125, .012), (.0100, .018), (.0055, .0215), (0, .0225)], sides=12)


def cornice():
    lathe("lime", [(.795, TOP - .012), (.80, TOP - .0002), (1.034, TOP - .0002), (1.040, TOP - .006)], sides=48)      # the bed of the kerb
    ring_of([(.785, WALL_TOP), (1.012, WALL_TOP), (1.020, WALL_TOP + .003), (1.028, WALL_TOP + .009), (1.044, WALL_TOP + .016), (1.0575, WALL_TOP + .020), (1.0575, BED - GAP), (.785, BED - GAP)], 16, 0, edge=.003, chips=.2)
    ring_of([(.765, BED), (1.074, BED), (1.077, BED + .004), (1.077, BED + .013), (1.072, BED + .017), (1.060, BED + .021), (1.054, BED + .030), (1.053, BED + .042), (1.058, BED + .054), (1.070, BED + .064), (1.088, BED + .070),
             (1.106, BED + .073), (1.118, BED + .078), (1.125, BED + .087), (1.126, BED + .097), (1.120, BED + .107), (1.110, BED + .112), (1.050, TOP), (.765, TOP)], 16, pi / 16, edge=.0025, chips=1.6, big=.022)
    for i in range(40):
        a = 2 * pi * (i + .5) / 40
        one("stone_cut", flower, facing(a, 1.053, BED + .041, -.12) @ turned(0, 0, pi / 4), ("flower",))


# ---------------------------------------------------------------------------------------------- ash pan

def ash_pan():
    z = FOOT
    lathe("iron_forged", [(0, z), (.385, z), (.405, z + .006), (.418, z + .018), (.448, z + .118), (.470, z + .126), (.472, z + .131), (.468, z + .135), (.444, z + .127), (.440, z + .120), (.411, z + .024), (.40, z + .014), (0, z + .010)], sides=36)
    for i in range(24):
        a = 2 * pi * (i + .5) / 24
        t = math.atan2(.03, .10)
        stud(polar(.4245, a, z + .040), towards((math.cos(a) * math.cos(t), math.sin(a) * math.cos(t), -math.sin(t))), .009)
    for a in (EIGHTH, 5 * EIGHTH, 3 * EIGHTH, 7 * EIGHTH):              # drop rings to draw it out with the hook
        with placed(polar(.4425, a, z + .090), turned(0, 0, a) @ turned(0, math.atan2(.03, .10), 0)):
            box("iron_forged", (.007, .054, .030), (.0035, 0, 0), edge=.002)
            for y in (-.019, .019):
                stud((.007, y, 0), towards((1, 0, 0)), .0055)
            sweep("iron_forged", [(.004 + .013 * math.sin(t), 0, .013 * math.cos(t)) for t in [pi * k / 8 for k in range(9)]], .0042, round_=0)
            sweep("iron_forged", [(.016 + .006 * (1 - math.cos(t)), .030 * math.sin(t), -.022 + .030 * math.cos(t)) for t in [2 * pi * k / 20 for k in range(20)]], .0045, closed=True, round_=0)
    # a deep bed, heaped in the middle: it glows from within, dead coals lie round its edge
    high = lambda r: .165 * (1 - (r / .43) ** 2) ** 1.3
    lathe("fire", [(.434, z + .080)] + [(r, z + .082 + high(r) * .86) for r in (.38, .32, .25, .17, .09)] + [(0, z + .082 + high(0) * .86)], sides=32)
    count = 190
    for i in range(count):
        r, t = .410 * math.sqrt((i + .5) / count), i * 2.39996 + dice().uniform(-.05, .05)
        kind = dice().choice(("fire", "hot_red", "hot_red", "heart", "slate") if r < .20 else ("hot_red", "hot_red", "slate", "slate") if r < .31 else ("slate",) * 9 + ("hot_red",))
        coal(polar(r, t, z + .094 + high(r) + dice().uniform(-.010, .010)), dice().uniform(.030, .052), kind, dice().randrange(5))


# ---------------------------------------------------------------------------------------------- all

def make():
    with placed(MIDDLE):
        for i, a in enumerate(COLUMNS):
            with placed(polar(R, a), turned(0, 0, a)):
                pier()
            roll(a)
        for a in BETWEEN:
            with placed(turn=turned(0, 0, a)):
                side()
        cornice()
        iron_ring(1.0585, (WALL_TOP + .020 + BED - GAP) / 2, .046, (pi * .30, pi * 1.30), thick=.012)
        ash_pan()
        whole()
        mark("light_ash", (0, 0, .75))
        mark("fire_3", (0, 0, .56))
