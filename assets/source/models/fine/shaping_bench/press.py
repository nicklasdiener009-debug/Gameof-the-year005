"""Tool for clay blocks and bales: a toggle press. The ram's stem comes down between two pairs of long links and pushes their
knees straight: the further down, the slower and stronger the platen. One block is stamped in each stroke.
"""
from shaping_bench import block, goods
from shaping_bench import laws as l
from shaping_bench.train import shoes
from hearth import drive
from parts.shared import *
from hearth.drive import YZ, bent, bolt, box, hull, lathe, plate, rivet, wedge

HIGH, WIDE = .065, .232                 # a block
FOOT = l.AZ - 2 * l.KNEE                # height of the platen's pins at the lowest
SPIN = towards((0, 1, 0))


def make():
    block.make("iron_forged")
    yoke()
    links()
    platen()
    walls()
    goods.line(lump, stamped, single=True, hit=l.PRESS)


def pin(x, z, half, radius=.013):
    rod("steel", (x, -half, z), (x, half, z), radius, 18)
    for s in (-1, 1):
        lathe("iron_forged", [(0, 0), (radius + .008, 0), (radius + .008, .006), (radius + .002, .010), (0, .010)], (x, s * (half - .004), z), towards((0, s, 0)), 18)


def yoke():
    """What the links push against: two forged plates between oak bars that are let into the posts."""
    out = [(.060, 2.440), (.095, 2.414), (.125, 2.406), (.160, 2.416), (.260, 2.442), (.380, 2.424), (.468, 2.392), (.468, 2.492), (.060, 2.492)]
    shape = out[:-1] + [(-x, z) for x, z in out[-2::-1]]
    for q in (-1, 1):
        plate("iron_forged", shape, .015, (0, q * .0455, 0), FRONT, holes=[circle(.0125, 18, (s * l.AX, l.AZ)) for s in (-1, 1)], edge=.003)
    for s in (-1, 1):
        pin(s * l.AX, l.AZ, .064)
        lathe("bronze", [(.0135, -.0560), (.022, -.0560), (.022, -.0525), (.0135, -.0525)], (s * l.AX, 0, l.AZ), SPIN, 18)
        x = s * .509
        timber("oak_dark", (x, -.302, 2.442), (x, .302, 2.442), .056, .116, .008, .09)
        for q in (-1, 1):
            box("iron_forged", (.012, .062, .100), (s * .474, q * .053, 2.442), edge=.002)
            for z in (2.415, 2.470):
                bolt((s * .468, q * .070, z), towards((-s, 0, 0)), .014)
            # forged corners carry the thrust into the posts
            sweep("iron_forged", bent([(s * .509, q * .150, 2.503), (s * .509, q * .297, 2.503), (s * .509, q * .297, 2.640)], .020, 4), rect(.044, .009), edge=.002)
            bolt((s * .509, q * .205, 2.507), None, .018)
            bolt((s * .520, q * .292, 2.600), towards((0, -q, 0)), .018)


def bar(high, r0, r1, slim, thick, y=0.0, bush=.013):
    """A forged link hanging from 0 to -high, eyes at both ends with bronze in them."""
    for h, r in ((0, r0), (-high, r1)):
        plate("iron_forged", circle(r, 28, (0, h)), thick + .001, (0, y, 0), FRONT, holes=[circle(bush + .005, 20, (0, h))], edge=.002)
        lathe("bronze", [(bush + .0004, -thick / 2 - .001), (bush + .006, -thick / 2 - .001), (bush + .006, thick / 2 + .001), (bush + .0004, thick / 2 + .001), (bush + .0004, -thick / 2 - .001)], (0, y, h), SPIN, 18)
    side = [(r0 * .72, -r0 * .62), (slim * 1.1, -r0 * 2.0), (slim, -high / 2), (slim * 1.1, -high + r1 * 2.0), (r1 * .72, -high + r1 * .62)]
    plate("iron_forged", side[::-1] + [(-x, z) for x, z in side], thick - .001, (0, y, 0), FRONT, edge=.003)


def links():
    for s, name in ((-1, "west"), (1, "east")):
        with moving(f"press_upper_{name}", (s * l.AX, 0, l.AZ), runs="upper", side=s):
            for q in (-1, 1):
                bar(l.KNEE, .028, .028, .015, .012, q * .0225)
            pin(0, -l.KNEE, .054)
        with moving(f"press_lower_{name}", (s * l.AX, 0, l.AZ - l.KNEE), runs="lower", side=s):
            for q in (-1, 1):
                bar(l.KNEE, .028, .030, .015, .012, q * .0385)
        with moving(f"press_push_{name}", (s * l.AX, 0, l.AZ - l.KNEE), runs="push", side=s):
            bar(l.PUSH, .026, .0195, .012, .018, bush=.0105)
    with moving("press_stem", (0, 0, 0), runs="ram"):
        box("iron_forged", (.068, .068, .130), (0, 0, l.PIN - .280), edge=.003)
        plate("iron_forged", rect(.084, .072), .020, (0, 0, l.PIN - .335), edge=.003)
        for q in (-1, 1):
            side = [(.034, l.PIN - .330), (.030, l.PIN - .420), (.024, 2.10), (.024, l.STEM + .090), (.046, l.STEM + .030), (.046, l.STEM - .014), (.034, l.STEM - .028)]
            plate("iron_forged", [(-x, z) for x, z in side[::-1]] + side, .010, (0, q * .0165, 0), FRONT, edge=.002)
        for z in (2.36, 2.12, 1.88):                             # distance pieces between both cheeks
            box("iron_forged", (.034, .024, .030), (0, 0, z), edge=.002)
            for q in (-1, 1):
                rivet((0, q * .0215, z), towards((0, q, 0)), .008)
        for s in (-1, 1):
            rod("steel", (s * l.CX, -.024, l.STEM), (s * l.CX, .024, l.STEM), .0103, 16)


def platen():
    with moving("press_platen", (0, 0, 0), runs="platen"):
        top = [(.409, 1.375), (.250, 1.385), (.165, 1.395), (.152, FOOT), (.125, FOOT + .030), (.098, FOOT), (.088, 1.400), (.040, 1.390)]
        low = [(.040, 1.300), (.110, 1.300), (.250, 1.325), (.409, 1.335)]
        half = low + top
        plate("iron_forged", half + [(-x, z) for x, z in half[::-1]], .056, turn=FRONT, holes=[circle(.0125, 16, (s * l.AX, FOOT)) for s in (-1, 1)], edge=.004)
        for s in (-1, 1):
            pin(s * l.AX, FOOT, .054)
            shoes(s, 1.255, 1.455)
            for q in (-1, 1):
                rivet((s * .385, q * .028, 1.355), towards((0, q, 0)), .011)
        # the stamp: a spreading foot of iron, below it a bronze plate with the ridges that part the blocks
        drive.stack("iron_forged", [(.004, 1.102), (.004, 1.116), (.050, 1.150), (.066, 1.190), (.066, 1.270), (.050, 1.302)], .236, .150, edge=.004)
        for t in (-1, 1):
            for q in (-1, 1):
                bolt((t * .096, q * .046, 1.118), None, .015)
        box("bronze", (.234, .118, .038), (0, 0, 1.0 + HIGH + .019), edge=.002)
        for q in (-1, 1):
            plate("bronze", [(-.0035, 1.090), (-.0022, 1.047), (.0022, 1.047), (.0035, 1.090)], .234, (0, q * l.STEP / 2, 0), YZ, edge=.0008)


def walls():
    """Two lined boards keep the clay in shape beside the stamp."""
    for s in (-1, 1):
        box("oak", (.016, .520, .088), (s * .131, 0, 1.046), edge=.003)
        box("steel", (.0025, .500, .080), (s * .1222, 0, 1.046), edge=0)
        for q in (-1, 1):
            y = q * .165
            sweep("iron_forged", bent([(s * .143, y, 1.080), (s * .143, y, 1.015), (s * .300, y, 1.015), (s * .400, y, .962), (s * .485, y, .962)], .018, 4), rect(.040, .008), edge=.0015)
            bolt((s * .462, y, .966), None, .020)
            for z in (1.036, 1.066):
                rivet((s * .147, y, z), towards((s, 0, 0)), .007)


def lump():
    """Clay as it was thrown into the channel."""
    n, d = l.STEP / 2 - .002, random.Random(dice().random())
    rows = []
    for i in range(7):
        z = -n + 2 * n * i / 6
        k = 1 - .10 * abs(i / 3 - 1) ** 3
        ring_ = []
        for j in range(18):
            a = pi * j / 17
            r = 1 + d.uniform(-.025, .025)
            ring_.append((.112 * k * r * math.copysign(abs(math.cos(a)) ** .55, math.cos(a)), .001 + .083 * k * min(1, r) * math.sin(a) ** .5, z))
        rows.append(ring_)
    points = [p for r in rows for p in r]
    faces = [(i * 18 + j, i * 18 + (j + 1) % 18, i * 18 + 18 + (j + 1) % 18, i * 18 + 18 + j) for i in range(6) for j in range(18)]
    faces += [tuple(range(17, -1, -1)), tuple(range(108, 126))]
    mesh = raw(points, faces)
    shape = bmesh.new()
    shape.from_mesh(mesh)
    bmesh.ops.recalc_face_normals(shape, faces=shape.faces)
    shape.to_mesh(mesh)
    shape.free()
    finish(mesh, "brick_fire", None, .004, sharp=50)


def stamped():
    """A block with the hollow that the mortar grips."""
    long = l.STEP - .008
    points, rings = [], ((0, 0, .001), (0, 0, HIGH), (.030, .024, HIGH), (.040, .032, HIGH - .010))
    for dx, dz, y in rings:
        points += [(sx * (WIDE / 2 - dx), y, sz * (long / 2 - dz)) for sx, sz in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    faces = [(0, 1, 2, 3), (12, 13, 14, 15)] + [(4 * k + i, 4 * k + (i + 1) % 4, 4 * k + 4 + (i + 1) % 4, 4 * k + 4 + i) for k in range(3) for i in range(4)]
    mesh = raw(points, faces)
    shape = bmesh.new()
    shape.from_mesh(mesh)
    bmesh.ops.recalc_face_normals(shape, faces=shape.faces)
    shape.to_mesh(mesh)
    shape.free()
    finish(mesh, "brick_fire", None, .003, rounds=1, sharp=20)
