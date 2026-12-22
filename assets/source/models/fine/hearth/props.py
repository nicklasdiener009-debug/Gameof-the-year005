"""Signs of work round the hearth, few and light: scale and ash under the tap with the shovel left in it, a tub to
quench the tongs in, finished bars stacked beside the belt. Also the broken ore that lift and belt carry.
"""
import kit
from kit import *

SOOT = [((-1.12, 1.95, .14), .34, .75), ((-1.45, 2.15, .02), .30, .5), ((1.22, 1.66, .04), .26, .8)]


# ------------------------------------------------------------------------------------------------ ore

def rock(size, seed=None):
    """A lump of broken ore with its middle at 0, `size` long: a few uneven faces where it split, every edge and
    corner between them knocked round on the way. Mostly red ironstone, some grey rock, now and then a piece that is
    nearly metal."""
    d = dice()
    seed = d.randrange(12) if seed is None else seed
    surface = d.choices(("brick_fire", "slate", "iron_forged"), (.64, .25, .11 if size < .08 else 0))[0]

    def build():
        rnd = random.Random(seed * 7919 + 5)
        shape = bmesh.new()
        bmesh.ops.create_cube(shape, size=2.6)
        ways, tries = [], 0
        while len(ways) < 9:
            tries += 1                                          # asks for less the longer it takes
            n = V((rnd.gauss(0, 1), rnd.gauss(0, 1), rnd.gauss(0, 1))).normalized()
            if all(n.dot(m) < .36 + tries * .004 for m in ways):
                ways.append(n)
                bmesh.ops.bisect_plane(shape, geom=shape.verts[:] + shape.edges[:] + shape.faces[:], plane_co=n * rnd.uniform(.52, .78), plane_no=n, clear_outer=True)
                bmesh.ops.holes_fill(shape, edges=[e for e in shape.edges if e.is_boundary], sides=0)
        bmesh.ops.remove_doubles(shape, verts=shape.verts, dist=.25)
        bmesh.ops.dissolve_limit(shape, angle_limit=.12, verts=shape.verts, edges=shape.edges)
        for v in shape.verts:
            v.co *= rnd.uniform(.84, 1.08)
        bmesh.ops.bevel(shape, geom=shape.edges[:] + shape.verts[:], offset=.125, segments=1, profile=.5, affect="EDGES", clamp_overlap=True)
        bmesh.ops.remove_doubles(shape, verts=shape.verts, dist=.03)
        bmesh.ops.poke(shape, faces=[f for f in shape.faces if f.calc_area() > .45])
        bmesh.ops.triangulate(shape, faces=shape.faces)
        for v in shape.verts:
            v.co *= rnd.uniform(.94, 1.025)
        bmesh.ops.recalc_face_normals(shape, faces=shape.faces)
        stretch = (1, rnd.uniform(.72, .95), rnd.uniform(.58, .82))
        for i in range(3):
            low, high = min(v.co[i] for v in shape.verts), max(v.co[i] for v in shape.verts)
            for v in shape.verts:
                v.co[i] = ((v.co[i] - low) / (high - low) - .5) * stretch[i]
        mesh = bpy.data.meshes.new("part")
        shape.to_mesh(mesh)
        shape.free()
        return finish(mesh, surface, edge=0)
    return kit._repeat(("rock", seed, surface), build, Matrix.Diagonal((size, size, size, 1)))


def lump(place, size, seed=None):
    """One lying any way round."""
    d = dice()
    with placed(place, turned(d.random() * 6, d.random() * 6, d.random() * 6)):
        rock(size, seed)


def heap(sizes, spot, floor=lambda x, y: 0, tries=14):
    """Lumps thrown one after the other, each comes to rest where it finds the lowest place. spot() gives a place to
    try. Returns [(place, size)]; the largest go first."""
    lying = []
    for size in sorted(sizes, reverse=True):
        r, best = size * .42, None
        for _ in range(tries):
            x, y = spot(r)
            z = floor(x, y) + r
            for q, s in lying:
                near = (r + s * .42) * .93
                far = math.hypot(x - q.x, y - q.y)
                if far < near:
                    z = max(z, q.z + math.sqrt(near * near - far * far))
            if best is None or z < best.z:
                best = V((x, y, z))
        lying.append((best, size))
    return lying


# ------------------------------------------------------------------------------------------------ things on the ground

def slope(r):
    """The outline of a heap from its edge (1) to its top (0)."""
    return (1 - r ** 1.5) ** 1.4


def mound(place, wide, deep, high, turn=0, surface="stone_cut", seed=0):
    """A low heap of ash, thrown shovel by shovel, with crumbs that rolled off its edge."""
    rnd = random.Random(seed)
    phase = [rnd.uniform(0, 6) for _ in range(4)]
    points, faces, rings, n = [], [], (1, .90, .74, .56, .38, .18), 26
    edge_ = [1 + .10 * math.sin(4 * pi * i / n + phase[0]) + .07 * math.sin(6 * pi * i / n + phase[1]) + rnd.uniform(-.06, .06) for i in range(n)]
    for r in rings:
        for i in range(n):
            a, q = 2 * pi * i / n, r * (1 + (edge_[i] - 1) * r)
            z = high * slope(r) * (1 + .22 * math.sin(2 * a + phase[2]) * r + .14 * math.sin(3 * a + phase[3]) * r) + (rnd.uniform(-.06, .06) * high if r < 1 else -.002)
            points.append((wide * q * math.cos(a), deep * q * math.sin(a), z))
    points.append((0, 0, high * .97))
    for k in range(len(rings) - 1):
        faces += [(k * n + i, k * n + (i + 1) % n, (k + 1) * n + (i + 1) % n, (k + 1) * n + i) for i in range(n)]
    last = (len(rings) - 1) * n
    faces += [(last + i, last + (i + 1) % n, last + n) for i in range(n)]
    with placed(place, turned(0, 0, turn)):
        finish(raw(points, faces), surface, edge=0)
        for _ in range(round(wide * 90)):
            a, r, s = rnd.uniform(0, 2 * pi), rnd.uniform(.80, 1.22), rnd.uniform(.010, .030)
            def crumb():
                return finish(raw([(.5, 0, 0), (-.1, .45, 0), (-.5, 0, 0), (0, -.42, 0), (.08, .05, .42), (-.2, -.1, .36)],
                                  [(0, 1, 4), (1, 5, 4), (1, 2, 5), (2, 3, 5), (3, 4, 5), (3, 0, 4)]), surface, edge=0)
            kit._repeat(("crumb", surface), crumb, at((wide * r * math.cos(a), deep * r * math.sin(a), high * slope(min(1, r))), turned(0, 0, rnd.uniform(0, 6))) @ Matrix.Diagonal((s, s, s, 1)))


def scale(middle, wide, deep, count, height=lambda x, y: 0):
    """Flakes and drops of iron that sprang off, most of them close in."""
    d = dice()
    for _ in range(count):
        a, r = d.random() * 2 * pi, d.random() ** .8
        x, y = middle[0] + wide * r * math.cos(a), middle[1] + deep * r * math.sin(a)
        s = d.uniform(.012, .034)
        line = [(s * d.uniform(.6, 1) * math.cos(q), s * d.uniform(.5, .9) * math.sin(q)) for q in (2 * pi * i / 5 for i in range(5))]
        low, top = [(*p, -.002) for p in line], [(p[0] * .8, p[1] * .8, .0045) for p in line]
        finish(raw(low + top, [(5, 6, 7, 8, 9)] + [(i, (i + 1) % 5, (i + 1) % 5 + 5, i + 5) for i in range(5)]), "iron_cast" if d.random() < .7 else "slate",
               at((x, y, height(x, y) + .005), turned(d.uniform(-.25, .25), d.uniform(-.25, .25), d.random() * 6)), edge=0)


def tub(place, r=.235, h=.40):
    """Coopered: single staves, two of them longer with a hole for the hand, held by hammered hoops. Water in it."""
    n, thick = 16, .022
    with placed(place):
        for i in range(n):
            a, g = 2 * pi * i / n, math.tan(pi / n)
            high = h + (.085 if i in (0, n // 2) else dice().uniform(-.002, .002))
            bow = [(.004, r * .90), (h * .5, r * .985), (high, r * (1 if high < h + .01 else 1.012))]
            points = []
            for z, q in bow:
                w, v = q * g - .0010, (q - thick) * g - .0010
                points += [(q - thick, -v, z), (q, -w, z), (q, w, z), (q - thick, v, z)]
            faces = [(3, 2, 1, 0), (8, 9, 10, 11)] + [(k + j, k + (j + 1) % 4, k + 4 + (j + 1) % 4, k + 4 + j) for k in (0, 4) for j in range(4)]
            finish(raw(points, faces), "oak", at(turn=turned(0, 0, a)), edge=.003, rounds=1, grain=2)
        for z in (.065, h - .075):
            q = r * (.90 + .17 * z / h if z < h / 2 else .985 + .03 * (z / h - .5)) / math.cos(pi / n) + .0005
            lathe("iron_forged", [(q - .004, z - .015), (q + .003, z - .015), (q + .0045, z + .015), (q - .004, z + .015)], sides=n * 2, edge=0)
            rivet((q + .0035, 0, z), towards((1, 0, 0)), .007)
        lathe("slate", [(r * .97 - thick, h * .80), (0, h * .80)], sides=n, edge=0)


def tongs(place, turn, long=.62):
    """Two bars that cross at a rivet, with flat jaws; they lie in x, z with the jaws down."""
    from hearth.frame import forged
    with placed(place, turn):
        for s in (-1, 1):
            line = [(s * .046, long), (s * .040, long * .6), (s * .020, .20), (s * .008, .145), (-s * .008, .120), (-s * .030, .080), (-s * .028, .040), (-s * .008, .012), (-s * .006, -.040)]
            forged([(x, s * .0045, z) for x, z in line], (0, 1, 0), lambda t: .010 + .010 * max(0, t - .7), .011, edge=0)
        rivet((0, .0095, .132), towards((0, 1, 0)), .012)
        rivet((0, -.0095, .132), towards((0, -1, 0)), .012)


def shovel(tip_, handle):
    """A forged blade on an ash stick, from the point of the blade to the end of the grip."""
    a, b = V(tip_), V(handle)
    long = (b - a).length
    z = (b - a).normalized()
    x = z.cross(V((0, 0, 1))).normalized()
    with placed(a, Matrix((x, z.cross(x), z)).transposed().to_4x4()):
        rows = [(0, .062, .004), (.03, .098, .006), (.14, .108, .010), (.25, .104, .014), (.285, .050, .010), (.32, .017, .0)]
        points, faces, k = [], [], 7
        for face_ in (0, .0035):
            for h, w, lift in rows:
                points += [(w * u, face_ - lift * (1 - u * u) * 1.2 + (.016 * u ** 4 if .02 < h < .27 else 0), h) for u in (i / 3 - 1 for i in range(k))]
        m = len(rows)
        for f in (0, 1):
            for j in range(m - 1):
                for i in range(k - 1):
                    q = f * m * k + j * k + i
                    faces.append((q, q + 1, q + k + 1, q + k)[::1 if f else -1])
        ring = list(range(k)) + [j * k + k - 1 for j in range(1, m)] + list(range((m - 1) * k + k - 2, (m - 1) * k - 1, -1)) + [j * k for j in range(m - 2, 0, -1)]
        faces += [(p, q, q + m * k, p + m * k) for p, q in zip(ring, ring[1:] + ring[:1])]
        mesh = raw(points, faces)
        finish(mesh, "iron_forged", edge=0)
        lathe("iron_forged", [(.0135, .27), (.0185, .30), (.0195, .43), (.0165, .43)], sides=10)
        rod("oak", (0, 0, .30), (0, 0, long), .0155, sides=10, edge=0)
        rod("oak", (-.055, 0, long + .008), (.055, 0, long + .008), .015, sides=8, edge=.004)
        rivet((0, -.0190, .36), towards((0, -1, 0)), .006)


def stack(place, turn=0):
    """Fourteen bars crosswise on two skids, the top layer begun."""
    from parts.belts_yard import bar
    d = dice()
    with placed(place, turned(0, 0, turn)):
        for x in (-.17, .17):
            box("oak_dark", (.09, .62, .075), (x, d.uniform(-.01, .01), .0375), turned(0, 0, d.uniform(-.03, .03)), edge=.006, rounds=1)
        z = .075
        for layer, count in enumerate((4, 4, 4, 2)):
            for i in range(count):
                q = (i - 1.5) * .129 + d.uniform(-.006, .006)
                along, lean = d.uniform(-.012, .012), d.uniform(-.022, .022)
                if layer % 2 == 0:
                    here, way = (along, q, z), pi / 2 + lean
                else:
                    here, way = (q, along, z), lean
                with placed(here, turned(0, 0, way)):
                    bar(0)
            z += .080


def make():
    """Everything stands clear of the way to the dial, of the belt's legs and of the posts."""
    ash = lambda mx, my, w, h: lambda x, y: h * slope(min(1, math.hypot((x - mx) / w, (y - my) / w)))
    # ash and scale from under the tap, raked together at the west foot of the canopy, a smaller heap in the east
    mound((-1.24, 2.05, 0), .33, .27, .135, .4, "stone_cut", 3)
    mound((1.24, 1.66, 0), .21, .17, .060, .2, "stone_cut", 8)
    scale((-1.24, 2.05), .44, .36, 40, ash(-1.24, 2.05, .27, .13))
    scale((1.24, 1.66), .34, .26, 18, ash(1.24, 1.66, .17, .055))
    scale((-.52, 1.62), .16, .14, 10)
    shovel((-1.24, 2.02, .012), (-1.50, 2.20, 1.05))
    tub((-1.98, 1.80, 0))
    tongs((-1.93, 1.86, .10), turned(.10, .30, .7))
    stack((-1.05, 3.55, 0), .09)
