"""The heart of the kiln: the fire in the middle with its lifting door, the turning floor round it with its twelve places for
goods, the iron leaves at the back and the flat gallery. T = turns of the drive shaft: the floor turns 1/12.
"""
from kiln.const import *

SOOT = [((0, YC, 2.1), 1.0, .8)] + [(tuple(polar(1.90, SIDES[k], 1.9)), .5, .6) for k in range(12)]
CORE = .60


def core():
    """A twelve-sided hearth of cast plates with a lancet in each side, full of glowing coal."""
    for s in (-1, 1):               # its stone foot leaves the shaft a way through
        for t in ((-1, 1) if s < 0 else (0,)):      # in the south a slot for the shaft to the oven
            box("stone_cut", (.36 if t else .86, .27, .70), (t * .25, YC + s * .275, .35), edge=.010, rounds=1)
    twelve("stone_cut", [(.05, .700), (.575, .700), (.590, .715), (.590, .800), (.05, .800)], edge=.004)
    wide, low, high = 2 * CORE * T15, .800, 2.02
    for k in range(12):
        with placed(turn=side(SIDES[k], CORE)):
            top = 1.42 if k == WIDE else 1.62    # in the south lower, under the stoke hole of the ram
            hole = ps.arch_outline(.170, 1.07, top, 1.1, 6)
            holes = [hole] + ([[(-.085, 1.665), (.085, 1.665), (.085, 1.835), (-.085, 1.835)]] if k == WIDE else [])
            only(plate("iron_cast", [(-wide / 2, low), (wide / 2, low), (wide / 2, high), (-wide / 2, high)], .026, (0, .013, 0), X90, holes=holes, edge=0), lambda n, m: n.z > -.5 and abs(m.x) < wide / 2 - .002)
            rim_ = [(x, 0, z) for x, z in ps.arch_outline(.186, 1.062, top, 1.1, 6)]
            sweep("iron_cast", rim_, [(-.007, -.007), (.007, -.007), (.004, .007), (-.004, .007)], closed=True, edge=0)
            for z in (1.22, 1.42) if k == WIDE else (1.22, 1.42, 1.62):
                box("iron_forged", (.176, .010, .010), (0, .012, z), edge=0)
        rod("iron_cast", polar(CORE / C15, CORNERS[k], low), polar(CORE / C15, CORNERS[k], high), .017, 10, edge=0)
    lathe("fire", [(.545, 1.02), (.545, 1.96)], C, sides=24)
    twelve("iron_cast", [(.53, high), (.625, high), (.640, high + .015), (.640, high + .040), (.600, high + .062), (.53, high + .062)], edge=.003)
    twelve("iron_cast", [(.53, .985), (.622, .985), (.634, 1.000), (.622, 1.020), (.53, 1.020)], edge=.003)
    rnd = random.Random(3)
    for i in range(46):             # the heap on top
        a, r = rnd.random() * 2 * pi, .50 * math.sqrt(rnd.random())
        lump(polar(r, a, high + .06 + .20 * (1 - r / .55) + rnd.uniform(-.02, .02)), rnd.uniform(.07, .13), rnd.choice(("fire", "hot_red", "iron_cast")), rnd)
    lathe("hot_red", [(.53, high + .05), (.30, high + .15), (0, high + .22)], C, sides=16)


def lump(place, size, surface, rnd):
    ball = bmesh.new()
    bmesh.ops.create_icosphere(ball, subdivisions=1, radius=size / 2)
    for v in ball.verts:
        v.co *= rnd.uniform(.72, 1.1)
        v.co.z *= .8
    mesh = bpy.data.meshes.new("lump")
    ball.to_mesh(mesh)
    ball.free()
    return finish(mesh, surface, at(place, turned(rnd.random() * 6, rnd.random() * 6, rnd.random() * 6)), edge=0)


def crown():
    """The crown wheel: 144 teeth that all run to the middle of the kiln at the height of the low shaft, on a flat ring."""
    m, r0, r1 = .0175, 1.180, 1.264
    line = 12 * m / 2 / (144 * m / 2)               # height of the touching line over the low shaft, for each metre out
    for i in range(144):
        a = 2 * pi / 144 * i
        points = []
        for r in (r0, r1):
            k = r / (144 * m / 2)
            z = LOW + r * line
            for h, w in ((-1.0, .20), (0, .45), (1.25, .66)):       # its crest looks down
                for s in (-1, 1):
                    points.append((r * math.cos(a + s * w * pi / 144), r * math.sin(a + s * w * pi / 144), z + h * m * k))
        faces = [(0, 1, 7, 6), (2, 0, 6, 8), (4, 2, 8, 10), (1, 3, 9, 7), (3, 5, 11, 9), (0, 2, 4, 5, 3, 1), (6, 7, 9, 11, 10, 8)]
        closed("iron_cast", points, faces)
    z0, z1 = LOW + r0 * line + 1.2 * m * r0 / 1.26, LOW + r1 * line + 1.2 * m * r1 / 1.26
    lathe("iron_cast", [(r0 - .010, z0), (r1 + .004, z1), (r1 + .004, z1 + .022), (r0 - .010, z1 + .022), (r0 - .010, z0)], sides=48)


def turning_floor():
    """Twelve fields of fire brick between forged ribs, on a spoked iron ring; below it the crown wheel of 144 teeth."""
    inner, outer = .690, 1.715
    with moving("turning_floor", C, spin="z", ratio=1 / 12):
        crown()
        for r0, r1, z0, z1 in ((inner - .012, inner, .720, .996), (outer, outer + .014, .720, .996), (1.02, 1.30, .700, .721), (1.44, 1.56, .720, .734)):
            lathe("iron_forged", [(r0, z0), (r1, z0), (r1, z1), (r0, z1), (r0, z0)], sides=36)
        for i in range(24):
            with placed(turn=turned(0, 0, pi / 12 * i)):
                box("iron_forged", (outer - inner, .016, .150), ((inner + outer) / 2, 0, .805), edge=0)
        lathe("iron_cast", [(outer, .900), (inner, .900)], sides=36)
        cuts = [inner, .950, 1.210, 1.465, outer]
        for i in range(12):
            a0, a1 = pi / 6 * i, pi / 6 * (i + 1)
            with placed(turn=turned(0, 0, a0)):
                box("iron_forged", (outer - inner, .026, .062), ((inner + outer) / 2, 0, .960), edge=.004, rounds=1)
                for x in (.80, 1.20, 1.60):
                    ps.nail((x, 0, .991), (0, 0, 1), .014)
            for j, (r0, r1) in enumerate(zip(cuts, cuts[1:])):
                n = 2 if j < 2 else 3
                g = .016
                for q in range(n):
                    b0 = a0 + g / r0 + (a1 - a0 - 2 * g / r0) * q / n
                    b1 = a0 + g / r0 + (a1 - a0 - 2 * g / r0) * (q + 1) / n - .003 / r0
                    z = FLOOR + dice().uniform(-.003, .001)
                    c, steps = .0045, 3
                    edge_ = [(r0 + .0015, b0 + (b1 - b0) * t / steps) for t in range(steps + 1)] + [(r1 - .0015, b1 - (b1 - b0) * t / steps) for t in range(steps + 1)]
                    top_ = [(r + (c if t <= steps else -c), min(max(b, b0 + c / r), b1 - c / r)) for t, (r, b) in enumerate(edge_)]
                    w = len(edge_)
                    pts = [(r * math.cos(b), r * math.sin(b), z - c) for r, b in edge_] + [(r * math.cos(b), r * math.sin(b), z) for r, b in top_] + [(r * math.cos(b), r * math.sin(b), z - .03) for r, b in edge_]
                    faces = [tuple(range(w, 2 * w))[::-1]] + [((t + 1) % w, t, t + w, (t + 1) % w + w) for t in range(w)] + [((t + 1) % w + 2 * w, t + 2 * w, t, (t + 1) % w) for t in range(w)]
                    piece("brick_fire", pts, faces, [(x, y) for x, y, _ in pts])
        for i in range(12):         # the places for the goods: shallow iron frames with eared corners
            with placed(turn=turned(0, 0, pi / 6 * (i + .5))):
                z = FLOOR + .006
                for x in (1.045, 1.385):
                    box("iron_forged", (.024, .34, .012), (x, 0, z), edge=0)
                for y in (-.17, .17):
                    box("iron_forged", (.362, .024, .012), (1.215, y, z), edge=0)
        rnd = random.Random(11)
        for i in range(90):         # what fell off the goods: crumbs, some of them still glowing
            a, r = rnd.random() * 2 * pi, rnd.uniform(.72, 1.69)
            lump((r * math.cos(a), r * math.sin(a), FLOOR + .003), rnd.uniform(.010, .030), rnd.choice(("iron_cast", "hot_red", "iron_cast")), rnd)
    # twelve fixed rollers under its rim, on forged brackets in the piers
    for k in range(12):
        with placed(turn=side(CORNERS[k])):
            lathe("steel", [(0, -.028), (.046, -.028), (.050, -.024), (.050, .024), (.046, .028), (0, .028)], (0, -1.50, .669), X90, sides=16)
            forged([(0, -1.86, .50), (0, -1.74, .50), (0, -1.66, .52), (0, -1.60, .60), (0, -1.545, .669)], (1, 0, 0), .040, .016)
            rod("iron_forged", (0, -1.56, .669), (0, -1.455, .669), .014, 10, 0)


def shutter(k):
    """A fixed iron leaf with three lancets and the guild's wheel cut out of it, banded and nailed."""
    half = .392
    with placed(polar(SHUTTER, SIDES[k]), turned(0, 0, SIDES[k] + pi / 2)):
        low, z0 = .942, 1.60
        outline = [(-half, low)] + pointed(2 * half, z0, 10) + [(half, low)]
        holes = [[(x + dx, y) for x, y in ps.arch_outline(.082, 1.16, 1.50 + (0 if dx else .10), 1.0, 5)] for dx in (-.19, 0, .19)]
        holes.append([(r * math.cos(t), 1.885 + r * math.sin(t)) for i in range(12) for f, r in ((-.25, .050), (.25, .072)) for t in (2 * pi * (i + f) / 12,)])
        plate("iron_forged", outline, .008, (0, 0, 0), X90, holes=holes, edge=0)
        # its edge, a stout bar round the arch
        line = [(x, z) for x, z in outward(pointed(2 * half, z0, 10), -.013)]
        line = [(-half + .013, low + .01)] + line + [(half - .013, low + .01)]
        sweep("iron_forged", [(x, -.007, z) for x, z in line], rect(.024, .007), edge=0)
        box("iron_forged", (2 * half - .01, .020, .044), (0, -.002, low + .024), edge=.004, rounds=1)
        for z, w in ((1.095, half - .02), (1.720, half - .04)):
            shape = [(-w, -.014), (-w + .05, -.020), (-.05, -.013), (0, -.026), (.05, -.013), (w - .05, -.020), (w, -.014)]
            plate("iron_forged", shape + [(x, -y) for x, y in shape[::-1]], .006, (0, -.007, z), X90, edge=.001, rounds=1)
            for i in range(7):
                ps.nail((-w + .03 + (2 * w - .06) * i / 6, -.010, z), (0, -1, 0), .013)


def gallery():
    """A narrow flat walk of forged work on the buttresses: a floor ring, a level hand rail, pointed arches between."""
    foot, top, bays = RING_Z + .011, RING_Z + .30, 48
    twelve("iron_forged", [(2.07, RING_Z - .011), (2.20, RING_Z - .011), (2.20, foot), (2.07, foot), (2.07, RING_Z - .011)], edge=0)
    lathe("steel", [(RAIL - .016, top), (RAIL + .016, top), (RAIL + .012, top + .016), (RAIL - .012, top + .016), (RAIL - .016, top)], C, sides=48)
    for i in range(bays):
        a = 2 * pi * i / bays
        with placed(polar(RAIL, a), turned(0, 0, a + pi / 2)):
            reach = pi * RAIL / bays
            box("iron_forged", (.014, .014, top - foot), (0, 0, (top + foot) / 2), edge=0, grain=2)
            for s_ in (-1, 1):
                sweep("iron_forged", [(s_ * x, 0, z) for x, z in ((0, top - .11), (reach * .25, top - .045), (reach * .62, top - .012), (reach, top - .004))], rect(.009, .009), edge=0)
    for k in range(12):
        with placed(turn=side(CORNERS[k])):
            box("iron_forged", (.085, .125, .008), (0, -2.140, 2.263), edge=.002, rounds=1)
            for r in (2.093, 2.186):
                box("iron_forged", (.040, .012, RING_Z - .011 - 2.263), (0, -r, (RING_Z - .011 + 2.263) / 2), edge=.002, rounds=1)


def fire_door():
    """In the south lancet of the hearth, over the goods: an iron leaf in two guides, hung from the end of the beam."""
    y = DOOR_Y
    for s_ in (-1, 1):
        box("iron_forged", (.022, .040, .50), (s_ * .112, y + .010, 1.87), edge=.003, rounds=1)
    with whole("fire_door", (0, y, 1.75), oven="door"):
        box("iron_forged", (.200, .016, .220), (0, y, 1.750), edge=.006, rounds=1)
        box("bronze", (.170, .006, .016), (0, y - .010, 1.750), edge=0)
        for z in (1.665, 1.835):
            box("iron_cast", (.200, .024, .022), (0, y - .002, z), edge=.002, rounds=1)
            for x in (-.07, 0, .07):
                ps.nail((x, y - .014, z), (0, -1, 0), .016)
        tube("bronze", (0, y - .020, 1.75), (0, y - .008, 1.75), .056, .040, 16)
        rod("iron_forged", (0, y, 1.855), (0, y, BEAM_Z - .09), .009, 8, 0)


def make():
    core()
    turning_floor()
    for k in SHUT:
        shutter(k)
    gallery()
    fire_door()
    for i, a in enumerate((270, 30, 150)):
        mark(f"fire_{i + 1}", polar(1.15, math.radians(a), 1.75))
    thrift()
