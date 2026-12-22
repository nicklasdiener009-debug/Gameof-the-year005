"""The furnace: stone sole, forged kerb, riveted crucible, air ring, brick shaft, stack and lantern crown.

The arcade between sole (z .30) and kerb (z 2.28) is arcade.py. Everything is written round the furnace axis, which
stands at (0, -.15). Angles run from the east over the north, so the tap looks to 90 degrees, the charging door to
-90. Piers and straps stand at 22.5 + 45 n, what goes through the wall lies between them.

Floor plate, crucible, spouts and air ring are drawn .30 lower than they stand and lifted together (LIFT)."""
import kit
from kit import *
from mathutils import noise

MIDDLE = (0, -.15, 0)


def _round(r, angle, z):
    return r * math.cos(angle), r * math.sin(angle) - .15, z


def _wall(angle, z):
    """A place on the face of the brick shaft."""
    return _round(.862 - .1333 * (z - 3.275), angle, z)


def _stain(spot, angle, z, long, wide=.17):
    """Soot that ran down a wall: close patches that grow smaller, dark at the top."""
    n = max(3, round(long / .05))
    return [(spot(angle + .012 * math.sin(2.3 * i + 9 * angle), z - long * i / n), wide * (1 - .45 * i / n), 1 - .25 * i / n) for i in range(n + 1)]


def _smoke(spot, angle, z, high, wide, thin):
    """Soot that rose from an opening: broad where it starts."""
    n = max(3, round(high / .06))
    return [(spot(angle, z + high * i / n), wide + (thin - wide) * i / n, 1 - .15 * i / n) for i in range(n + 1)]


def _iron(angle, z):
    return _round(.938, angle, z)


SOOT = [((0, -1.15, 4.75), .75, .6), ((0, -.95, 4.35), .5, .7), ((0, -.15, 6.75), .62, .95), ((0, .85, 2.72), .42, .9),
        ((1.0, -.15, 2.62), .4, .85), ((0, -.15, 2.3), .62, .75)]
for _a in (-.16, 0, .16):                                                                               # the tap's smoke, up the crucible, and what ran down beside it
    SOOT += _smoke(_iron, pi / 2 + _a, 2.80, .40 - abs(_a), .30, .18)
for _a in (-.17, .02, .18):
    SOOT += _stain(_iron, pi / 2 + _a, 2.64, .28 + _a) + _stain(_iron, _a, 2.50, .16)
SOOT += _smoke(_iron, 0, 2.68, .30, .24, .14)
for _a in (pi / 4, 3 * pi / 4, 5 * pi / 4, 7 * pi / 4):                                                 # peepholes
    SOOT += _smoke(_wall, _a, 3.68, .40, .25, .11) + _stain(_wall, _a - .06, 3.49, .17, .13) + _stain(_wall, _a + .07, 3.49, .10, .12)
for _s in (-1, 1):                                                                                      # charging door: round the arch, up to the cornice
    SOOT += [(_wall(-pi / 2 + _s * _x / .74, z), .22, 1) for _x, z in ((.27, 4.06), (.27, 4.13), (.27, 4.20), (.27, 4.27), (.27, 4.34), (.25, 4.41), (.21, 4.48), (.17, 4.55), (.12, 4.62), (.06, 4.69), (.02, 4.76))]
SOOT += [(_round(.72, -pi / 2 + _a, 4.83), .20, .95) for _a in (-.12, 0, .12)]
for _a, _long in ((-.33, .20), (-.17, .50), (.05, .28), (.22, .44), (.36, .16)):                        # and down from its sill
    SOOT += _stain(_wall, -pi / 2 + _a, 4.02, _long)
SOOT += [(_round(1.06, pi / 16 * i, 3.30), .32, .80 if i % 2 else .66) for i in range(32)]                # the air ring, dull all round
SOOT += [(_round(1.10, pi / 4 * i + d, 3.28), .22, 1) for i in range(8) for d in (-.06, .06)]            # dark at its sleeves
SOOT += [(_round(1.10, pi / 4 * i, 3.13), .20, 1) for i in range(8)] + [(_round(.99, pi / 4 * i, 2.99), .20, 1) for i in range(8)]
SOOT += [(_round(1.10, pi / 4 * (i + .5), 3.28), .24, 1) for i in range(8)]                             # and at flanges and bands

for _i in range(-6, 7):                                                                                 # dark behind the wheel, so that its hours can be read
    SOOT += [(_iron(pi / 2 + .13 * _i, z), .34, 1) for z in (2.20, 2.42, 2.64, 2.84)]

EIGHTH = pi / 4
COLUMNS = [EIGHTH * (i + .5) for i in range(8)]
BETWEEN = [EIGHTH * i for i in range(8)]
SOUTH, EAST, NORTH, WEST = -pi / 2, 0, pi / 2, pi

LIFT = .30
SHAFT = (3.275, 4.775, .86, .66)      # from, to, radius below, radius above
STACK = (4.945, 6.445, .50, .38)
COURSE = .075


# ---------------------------------------------------------------------------------------------- small helpers

def wide_at(part, z):
    low, high, r0, r1 = part
    return r0 + (r1 - r0) * (z - low) / (high - low)


def lean(part):
    low, high, r0, r1 = part
    return math.atan2(r0 - r1, high - low)


def facing(angle, out=0, z=0, tilt=0):
    """A place on the wall: x to the right as seen from outside, y up, z out of the wall."""
    n = V((math.cos(angle) * math.cos(tilt), math.sin(angle) * math.cos(tilt), math.sin(tilt)))
    right = V((-math.sin(angle), math.cos(angle), 0))
    up = n.cross(right)
    turn = Matrix((right, up, n)).transposed().to_4x4()
    return Matrix.Translation((math.cos(angle) * out, math.sin(angle) * out, z)) @ turn


def on_wall(angle, out=0, z=0, tilt=0):
    m = facing(angle, out, z, tilt)
    return placed(m.translation, m.to_3x3().to_4x4())


def polar(r, angle, z=0):
    return V((r * math.cos(angle), r * math.sin(angle), z))


def around(wide, spring, steps, by):
    """The pointed arch that runs round another one at the same distance everywhere, the tip too."""
    return pointed(wide + 2 * by, spring, steps, (wide + by) / (wide + 2 * by))


def loft(surface, sections, place=None, edge=.003, closed=False, along=False, **more):
    """Outlines with the same number of points, joined one after the other."""
    n, k = len(sections), len(sections[0])
    points = [p for s in sections for p in s]
    faces = [(i * k + q, i * k + (q + 1) % k, (i + 1) % n * k + (q + 1) % k, (i + 1) % n * k + q)
             for i in range(n if closed else n - 1) for q in range(k)]
    if not closed:
        faces += [tuple(range(k - 1, -1, -1)), tuple(range((n - 1) * k, n * k))]
    mesh = raw(points, faces)
    if along:                            # the scan runs along the bar, not through it from six sides
        layer = mesh.uv_layers.new(name="UVMap")
        round_, run, du, dv = [0], [0], dice().random() * 5, dice().random() * 5
        for q in range(k):
            round_.append(round_[-1] + math.dist(sections[0][q], sections[0][(q + 1) % k]))
        for i in range(n):
            run.append(run[-1] + math.dist(sections[i][0], sections[(i + 1) % n][0]))
        c = 0
        for i in range(n if closed else n - 1):
            for q in range(k):
                for a, b in ((i, q), (i, q + 1), (i + 1, q + 1), (i + 1, q)):
                    layer.data[c].uv = (round_[b] + du, run[a] + dv)
                    c += 1
        more["uv"] = False
    shape = bmesh.new()
    shape.from_mesh(mesh)
    bmesh.ops.recalc_face_normals(shape, faces=shape.faces)
    shape.to_mesh(mesh)
    shape.free()
    return finish(mesh, surface, place, edge, **more)


def sector(surface, profile, a, b, steps=6, edge=.003, **more):
    """A closed outline (radius, z) carried from angle a to b: one stone of a ring, one length of hoop."""
    half = (b - a) / 2
    turns = [-half + 2 * half * i / steps for i in range(steps + 1)]
    return loft(surface, [[(r * math.cos(t), r * math.sin(t), z) for r, z in profile] for t in turns],
                turned(0, 0, (a + b) / 2), edge, **more)


def bent(thing, radius, step=.05):
    """Rolls a flat plate (x along the wall, y up, z out) onto a cylinder that faces +x of its own place."""
    shape = bmesh.new()
    shape.from_mesh(thing.data)
    low, high = min(v.co.x for v in shape.verts), max(v.co.x for v in shape.verts)
    for i in range(1, math.ceil((high - low) / step)):
        bmesh.ops.bisect_plane(shape, geom=shape.verts[:] + shape.edges[:] + shape.faces[:], dist=1e-5, plane_no=(1, 0, 0),
                               plane_co=(low + step * i, 0, 0))
    for v in shape.verts:
        t, r = v.co.x / radius, radius + v.co.z
        v.co = (r * math.cos(t), r * math.sin(t), v.co.y)
    shape.normal_update()
    shape.to_mesh(thing.data)
    shape.free()
    return thing


def stud(place, turn, radius=.011):
    """A rivet light enough to come by the hundred."""
    kit._repeat(("stud", radius), lambda: lathe("iron_forged", [(radius, 0), (radius * .78, radius * .5), (0, radius * .82)], sides=8 if radius > .008 else 6),
                at(place, turn))


def wall_stud(angle, r, z, radius=.011):
    stud(polar(r, angle, z), towards(polar(1, angle)), radius)


def simple(count_before):
    """One face for each round edge is enough on small things."""
    for thing, _ in parts[count_before:]:
        for m in thing.modifiers:
            if m.type == "BEVEL":
                m.segments = 1


def _capped(outline, low, high, edge):
    """A forged head: straight sides and a hammered, chamfered top."""
    inner = [(x * (1 - edge), y * (1 - edge)) for x, y in outline]
    n, reach = len(outline), max(abs(x) for x, _ in outline) * edge
    points = [(x, y, low) for x, y in outline] + [(x, y, high - reach) for x, y in outline] + [(x, y, high) for x, y in inner]
    return raw(points, [(k * n + i, k * n + (i + 1) % n, (k + 1) * n + (i + 1) % n, (k + 1) * n + i) for k in (0, 1) for i in range(n)] + [tuple(range(2 * n, 3 * n))])


def bolt(place, turn=None, size=.03, surface="iron_forged"):
    """A square nail head, by hand: never two quite alike."""
    here = at(place, turn) @ turned(dice().uniform(-.05, .05), dice().uniform(-.05, .05), dice().uniform(-.3, .3))
    w = size * .62
    kind = dice().randrange(3)
    line = [(-w, -w * .94), (w * .96, -w), (w, w * .95), (-w * .95, w)] if kind else [(-w * .96, -w), (w, -w * .97), (w * .94, w), (-w, w * .92)]
    kit._repeat(("nail", size, surface, kind), lambda: finish(_capped(line, -size * .08, size * (.42 + .05 * kind), .34), surface, edge=0), here)


def nut(place, turn=None, size=.03, surface="iron_forged"):
    """A square nut on a square washer, the end of its bolt burred over."""
    here = at(place, turn) @ turned(0, 0, dice().uniform(-.3, .3))
    kit._repeat(("square washer", size), lambda: box("iron_forged", (size * 1.7, size * 1.7, size * .16), (0, 0, size * .08), edge=0), here)
    kit._repeat(("square nut", size, surface), lambda: finish(_capped(rect(size * 1.08, size * 1.08), size * .15, size * .72, .15), surface, edge=0), here)
    kit._repeat(("burred end", size, surface), lambda: finish(_capped(circle(size * .3, 6), size * .7, size * .98, .4), surface, edge=0), here)


def through(surface, a, b, radius, size):
    """A bolt right through: head at a, nut at b."""
    d = V(b) - V(a)
    rod(surface, a, b, radius, sides=12, edge=0)
    bolt(a, towards(-d), size)
    nut(b, towards(d), size)


def key(place, turn, wide, thick, long, down=.5):
    """A wedge driven along -y of `turn`: thicker end up and burred by the hammer. x its width, z its thickness."""
    with placed(place, turn):
        rings = [(-long * down, .62, .8), (long * (1 - down) - .008, 1, 1), (long * (1 - down) - .002, 1.14, 1.12), (long * (1 - down), 1.0, .9)]
        loft("iron_forged", [[(x * wide / 2 * w, y, z * thick / 2 * t) for x, z in ((-1, -1), (1, -1), (1, 1), (-1, 1))] for y, w, t in rings], edge=0)


def flat_bar(path, widths, thick, across, surface="iron_forged", edge=.0015):
    """Flat iron along a path, wider or narrower as it goes; `across` is the direction of its width."""
    path, across = [V(p) for p in path], V(across).normalized()
    rings = []
    for i, p in enumerate(path):
        d = (path[min(i + 1, len(path) - 1)] - path[max(0, i - 1)]).normalized()
        n = across.cross(d).normalized()
        w = widths(i / (len(path) - 1)) if callable(widths) else widths
        t = thick(i / (len(path) - 1)) if callable(thick) else thick
        rings.append([p + across * w / 2 * a + n * t / 2 * b for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))])
    return loft(surface, rings, edge=edge)


def curl(middle, size, start, turns, flip=1, steps=22, least=.16):
    """The points of a scroll in x, z, from outside to its eye."""
    out = []
    for i in range(steps + 1):
        t = i / steps
        a, r = start + flip * turns * 2 * pi * t, size * (least + (1 - least) * (1 - t) ** 1.1)
        out.append(V((middle[0] + r * math.cos(a), 0, middle[1] + r * math.sin(a))))
    return out


# ---------------------------------------------------------------------------------------------- sole

def octagon_course(surface, outer, inner, z0, z1, each, shift, chamfer=0, joint=.004, edge=.005):
    """One course of dressed stones along the eight sides, mitred at the corners."""
    for side in range(8):
        with placed(turn=turned(0, 0, side * EIGHTH)):
            t, half = math.tan(pi / 8), joint / 2
            run = 2 * outer * t
            count = max(1, round(run / each))
            cuts = [-1 + 2 * i / count for i in range(count + 1)]
            if shift and count > 1:
                cuts = [-1] + [-1 + 2 * (i + .5) / count for i in range(count)] + [1]
            for a, b in zip(cuts, cuts[1:]):
                def end(c, s):
                    # outer ends follow the mitre, inner joints stand square to the side
                    def across(r):
                        y = c * r * t if abs(c) == 1 else c * inner * t
                        return y + s * half * (1.08 if abs(c) == 1 else 1)
                    line = [(outer, z0 + half), (outer, z1 - chamfer), (outer - chamfer, z1), (inner + half, z1), (inner + half, z0 + half)]
                    if not chamfer:
                        line.pop(1)
                    return [(r, across(r), z) for r, z in line]
                loft(surface, [end(a, 1), end(b, -1)], edge=edge)


def sole():
    octagon_course("stone_cut", 1.25, 1.09, 0, .148, .52, False, edge=.006)
    octagon_course("stone_cut", 1.235, .89, .148, .30, .52, True, chamfer=.028, edge=.006)
    octagon_course("stone_cut", .89, .60, .22, .30, .37, False)
    before = len(parts)
    for i, r in enumerate((.60, .465, .33, .195)):
        octagon_course("brick_fire", r, r - .135 if r > .2 else .02, .23, .296, .165, i % 2, edge=0)
    simple(before)
    lathe("lime", [(1.22, .27), (0, .27)], sides=8, turn=turned(0, 0, pi / 8))


# ---------------------------------------------------------------------------------------------- kerb

def kerb():
    """Two forged rings on the cornice, each of eight lengths, scarfed over each other: they carry crucible and floor."""
    z = 1.980
    for i in range(8):
        a = EIGHTH * i
        g = .0012
        sector("iron_forged", [(.80, z), (1.040, z), (1.044, z + .004), (1.043, z + .030), (1.038, z + .035), (.80, z + .035)], a - EIGHTH / 2 + g, a + EIGHTH / 2 - g, 5, edge=.002)
        sector("iron_forged", [(.862, z + .0355), (1.014, z + .0355), (1.018, z + .040), (1.017, z + .094), (1.012, z + .0995), (.862, z + .0995)], a + g, a + EIGHTH - g, 5, edge=.002)
        for s in (-1, 1):
            bolt(polar(1.0285, a + EIGHTH / 2 + s * .033, z + .0355), towards((0, 0, 1), a), size=.018)
            with on_wall(a + s * .036, 1.0175, z + .068):
                bolt((0, 0, 0), size=.024)
    sector("iron_forged", [(.80, z + .0355), (.860, z + .0355), (.860, z + .070), (.80, z + .070)], 0, 2 * pi, 64, edge=0)


def rosette(surface, teeth, module, thick, bore):
    """A small gear for show: toothed plate with a raised hub."""
    r = teeth * module / 2
    outline = [(q * math.cos(a), q * math.sin(a)) for i in range(teeth) for f, q in ((-.56, r - 1.2 * module), (-.26, r + module), (.26, r + module), (.56, r - 1.2 * module))
               for a in (2 * pi * i / teeth + pi / teeth * f,)]
    plate(surface, outline, thick, edge=module * .12, rounds=1, holes=[circle(bore, 16)])
    h = thick / 2
    lathe(surface, [(bore, -h * 1.5), (bore * 1.6, -h * 1.5), (bore * 1.8, -h), (bore * 1.8, h), (bore * 1.6, h * 1.5), (bore, h * 1.5), (bore, -h * 1.5)], sides=20)


# ---------------------------------------------------------------------------------------------- under the crucible

def floor_plate():
    """The cast floor with its round drop door, seen from below."""
    lathe("iron_cast", [(.38, 2.052), (.856, 2.052), (.856, 2.078), (.38, 2.078), (.38, 2.052)], sides=32, edge=.002)
    lathe("iron_cast", [(.380, 2.052), (.380, 2.004), (.386, 1.998), (.420, 1.998), (.428, 2.006), (.432, 2.040), (.446, 2.052), (.380, 2.052)], sides=32)
    for a in COLUMNS:
        with placed(turn=turned(0, 0, a) @ X90):
            plate("iron_cast", [(.434, 2.052), (.798, 2.052), (.798, 1.985), (.765, 1.985), (.70, 2.012), (.56, 2.020), (.434, 2.012)], .014, edge=0)
    lathe("hot_red", [(0, 2.062), (.379, 2.062)], sides=32)
    # the door: dished, with a hub and six ribs, a hair of glow round it
    lathe("iron_cast", [(0, 1.988), (.030, 1.988), (.040, 1.994), (.046, 2.012), (.300, 2.018), (.335, 2.008), (.365, 2.004), (.3745, 2.010), (.3745, 2.045), (0, 2.045), (0, 1.988)], sides=32)
    for i in range(6):
        a = pi / 3 * i
        with placed(turn=turned(0, 0, a) @ X90):
            plate("iron_cast", [(.040, 2.018), (.330, 2.018), (.330, 2.004), (.18, 1.998), (.040, 1.990)], .012, edge=.002)
    # hinge at the west
    for y in (-.052, .052):
        with placed((-.425, y, 0), X90):
            plate("iron_forged", [(-.045, 2.050), (.012, 2.050), (.012, 2.0), (-.004, 1.966), (-.022, 1.960), (-.038, 1.968), (-.045, 1.99)], .014, edge=.002)
    rod("steel", (-.446, -.075, 1.980), (-.446, .075, 1.980), .009, sides=16)
    tube("iron_forged", (-.446, -.043, 1.980), (-.446, .043, 1.980), .019, .0095, sides=20)
    sweep("iron_forged", [(-.446, 0, 1.965), (-.400, 0, 1.985), (-.36, 0, 1.990), (-.24, 0, 2.000), (-.07, 0, 1.988)], [(-.022, -.005), (.022, -.005), (.022, .005), (-.022, .005)], edge=.0015)
    for x in (-.32, -.22, -.13):
        bolt((x, 0, 1.994 if x < -.2 else 1.988), turned(pi), size=.016)
    # latch at the east: a turning bar under the rim, pulled by a chain
    rod("steel", (.402, .10, 1.965), (.402, .10, 2.000), .010, sides=16)
    nut((.402, .10, 1.969), turned(pi), size=.022)
    with placed((.402, .10, 1.985), turned(0, 0, math.radians(-128))):
        plate("iron_forged", [(-.13, -.012), (-.02, -.018), (.02, -.018), (.13, -.014), (.142, 0), (.13, .014), (.02, .018), (-.02, .018), (-.13, .012)], .010, edge=.002)
    end = V((.402, .10, 1.985)) + V((math.cos(math.radians(52)), math.sin(math.radians(52)), 0)) * .118
    chain("iron_forged", end - V((0, 0, .004)), end - V((0, 0, .26)), link=.034, wire=.0036)
    ring = [end + V((.028 * math.cos(t), 0, -.29 + .028 * math.sin(t))) for t in (2 * pi * i / 24 for i in range(24))]
    sweep("iron_forged", ring, .005, closed=True, round_=1)


# ---------------------------------------------------------------------------------------------- crucible

WALL0, WALL1 = .930, .936
STRAP = .944


def tight(a, r, z, high, thick=.010, reach=.044, gap=.026):
    """The two bent-up ends of a hoop at angle a, a tie through both of them, and the wedge that draws them together."""
    with placed(polar(r, a, z), turned(0, 0, a)):
        for s in (-1, 1):
            y = s * (gap / 2 + thick / 2)
            with placed((0, y, 0), X90):
                plate("iron_forged", [(-.006, -high * .5), (reach * .55, -high * .56), (reach, -high * .62), (reach * 1.06, 0), (reach, high * .62), (reach * .55, high * .56), (-.006, high * .5)], thick, edge=.002)
        y, x = gap / 2 + thick, reach * .56
        loft("iron_forged", [[(x + p * .0045, q, k * high * .20) for p, k in ((-1, -1), (1, -1), (1, 1), (-1, 1))] for q in (-y - .004, y + .024)], edge=.001)
        box("iron_forged", (.017, .008, high * .58), (x, -y - .004, 0), edge=.002)
        key((x, y + .0075, dice().uniform(-.003, .003)), X90, .020, .010, high * 1.65, .46)


def strap_section(r, z, h, thick, slope):
    """Flat iron, its outer edges broken; it leans with the wall."""
    c = .0022
    return [(r + (z - y) * slope + x, y) for x, y in ((0, z - h), (thick - c, z - h), (thick, z - h + c), (thick, z - h + 3 * c), (thick, z + h - 3 * c), (thick, z + h - c), (thick - c, z + h), (0, z + h))]


def hoop(r, z, high, a=0, thick=.008, slope=0, gap=.026, steps=48):
    """A flat iron hoop open at angle a, or in several lengths when a holds several angles, the smallest first."""
    h = high / 2
    joints = a if isinstance(a, tuple) else (a,)
    off = math.asin((gap / 2 + .001) / r)
    for i, b in enumerate(joints):
        end = joints[i + 1] if i + 1 < len(joints) else joints[0] + 2 * pi
        n = max(6, round(steps * (end - b) / 2 / pi))
        rings = []
        for k in range(n + 1):
            t = b + off + (end - b - 2 * off) * k / n
            wide = h * (1 + .05 * noise.noise(V((math.cos(t) * 3, math.sin(t) * 3, z * 3))))     # hammered: never quite the same width
            out = thick * (1 + .10 * noise.noise(V((math.cos(t) * 3, math.sin(t) * 3, z * 7))))
            rings.append([tuple(polar(q, t, y)) for q, y in strap_section(r, z, wide, out, slope)])
        loft("iron_forged", rings, edge=0, along=True)
        tight(b, r, z, high, gap=gap)


iron_ring = hoop


def near(a, b, by):
    return abs((a - b + pi) % (2 * pi) - pi) < by


def beaten(r, a, z):
    """The skin of the crucible: plates beaten by hand, so it lies up to 4 mm inside its true round."""
    p = polar(1, a, z)
    return r - .0042 * min(1, max(0, .5 + 1.0 * noise.noise(p * 5.5) + .35 * noise.noise(p * 13)))


def wall_plate(a, b, low, high, r):
    """One plate of the crucible between two straps."""
    n, m = 11, max(3, round((high - low) / .055))
    points = [polar(beaten(r, a + (b - a) * i / n, low + (high - low) * k / m), a + (b - a) * i / n, low + (high - low) * k / m) for k in range(m + 1) for i in range(n + 1)]
    points += [polar(r - .008, a + (b - a) * i / n, low) for i in range(n + 1)]
    w = n + 1
    faces = [(k * w + i, k * w + i + 1, (k + 1) * w + i + 1, (k + 1) * w + i) for k in range(m) for i in range(n)]
    faces += [((m + 1) * w + i, (m + 1) * w + i + 1, i + 1, i) for i in range(n)]
    mesh = raw(points, faces)
    layer, du, dv = mesh.uv_layers.new(name="UVMap"), dice().random() * 5, dice().random() * 5
    for corner in mesh.loops:
        p = mesh.vertices[corner.vertex_index].co
        layer.data[corner.index].uv = (p.z + p.xy.length + du, near_angle(p, (a + b) / 2) * r + dv)
    finish(mesh, "iron_forged", edge=0, uv=False)


def near_angle(p, middle):
    return (math.atan2(p.y, p.x) - middle + pi) % (2 * pi) - pi


def strap(a, low, high):
    """Flat iron up the wall: drawn out into a fishtail at both ends, a square nail in every hand's breadth."""
    rings, rows = [], 15
    zs = [low, low + .006, low + .030, low + .055, low + .085] + [low + .085 + (high - low - .17) * i / 6 for i in range(1, 6)] + [high - .085, high - .055, high - .030, high - .006, high]
    for z in zs:
        e = min(z - low, high - z)
        w = .031 + .026 * max(0, 1 - e / .085) ** 1.6 + .0012 * noise.noise(V((a, z * 9, 0)))
        out = STRAP + .001 * noise.noise(V((a, z * 7, 4))) - .0025 * max(0, 1 - e / .04)
        ts = [w * k / 2 / STRAP for k in (-2, -1, 0, 1, 2)]
        dip = .016 if e < 1e-6 else 0                    # the end is cut to a flat arrow
        s = 1 if z < (low + high) / 2 else -1
        rings.append([tuple(polar(out, a + t, z + s * dip * (1 - abs(t * STRAP) / w))) for t in ts] + [tuple(polar(.927, a + t, z + s * dip * (1 - abs(t * STRAP) / w))) for t in ts[::-1]])
    loft("iron_forged", rings, edge=.0015)


LAP, RIM = 2.575, 2.862         # the two hoops


def crucible():
    lathe("iron_forged", [(.905, 2.084), (.905, 2.946)], sides=60)          # a closed shell behind the plates
    for i in range(8):
        a, b = COLUMNS[i], COLUMNS[i] + EIGHTH
        wall_plate(a, b, 2.082, LAP + .01, WALL0)
        wall_plate(a, b, LAP - .021, 2.950, WALL1)
    # foot: angle iron, riveted to plates and kerb
    lathe("iron_forged", [(.922, 2.0805), (1.004, 2.0805), (1.004, 2.092), (.952, 2.092), (.943, 2.099), (.942, 2.146), (.939, 2.150), (.922, 2.150), (.922, 2.0805)], sides=60)
    lathe("iron_forged", [(.78, 2.946), (.930, 2.946), (.930, 2.914), (.948, 2.914), (.953, 2.920), (.954, 2.940), (.962, 2.948), (.964, 2.958), (.960, 2.968), (.948, 2.974), (.78, 2.975), (.78, 2.946)], sides=60)
    for i in range(32):
        a = 2 * pi * (i + .5) / 32 + dice().uniform(-.004, .004)
        if any(near(a, c, .06) for c in (NORTH, EAST)):
            continue
        bolt(polar(.978, a, 2.092), size=.022)
    for i in range(56):
        a = 2 * pi * (i + .5) / 56 + dice().uniform(-.004, .004)
        wall_stud(a, .942, 2.122 + dice().uniform(-.002, .002), .0115)
    for a in COLUMNS:
        strap(a, 2.156, 2.911)
        for z in [2.182, 2.275, 2.368, 2.461, 2.645, 2.715, 2.785, 2.888]:
            if 2.6 < z < 2.8 and any(near(a, COLUMNS[k], .1) for k in (0, 2, 4, 6)):
                continue                                 # here the bracket of the air ring sits
            for s in ((-1, 1) if z in (2.182, 2.888) else (0,)):
                with on_wall(a + s * .030 / STRAP, STRAP - (.001 if s else 0), z):
                    bolt((dice().uniform(-.002, .002), dice().uniform(-.003, .003), 0), size=.020)
        for z in (LAP, RIM):
            with on_wall(a, STRAP + .008, z):
                bolt((0, 0, 0), size=.024)
    for i in range(64):                      # one row along the lap joint, one under the rim
        a = 2 * pi * (i + .5) / 64 + dice().uniform(-.004, .004)
        if any(near(a, c, .046) for c in COLUMNS):
            continue
        z = 2.822 + dice().uniform(-.002, .002)
        wall_stud(a, beaten(WALL1, a, z), z, .010)
        if not any(near(a, c, .17) for c in (NORTH, EAST)):
            z = LAP - .053 + dice().uniform(-.002, .002)
            wall_stud(a, beaten(WALL0, a, z), z, .010)
    hoop(STRAP, LAP, .048, (COLUMNS[0] + .17, COLUMNS[4] + .17))
    hoop(STRAP, RIM, .044, (COLUMNS[0] + .17, COLUMNS[4] + .17))
    # the guild's shield, looking to the south-west
    with on_wall(5 * EIGHTH, WALL0, 2.335):
        def shield(w):
            tip_ = [(x, -y) for x, y in pointed(2 * w, 0, 8, 1.0)]
            return [(-w, w * .75), (0, w * .92), (w, w * .75)] + tip_[::-1]
        plate("iron_forged", shield(.078)[::-1], .012, (0, 0, .003), edge=.003)
        plate("iron_forged", shield(.078)[::-1], .005, (0, 0, .0115), holes=[shield(.068)], edge=.0012)
        with placed((0, -.012, .011)):
            rosette("bronze", 12, .0072, .008, .012)
        for x, y in ((-.060, .044), (.060, .044), (0, -.104)):
            bolt((x, y, .009), size=.011)


# ---------------------------------------------------------------------------------------------- tap and slag spout

def spout(angle, z0, far, z1, half, glow, slag=False):
    """A cast mouth on the crucible and a lipped trough lined with clay. Metal runs at z0 at the wall, z1 at `far`."""
    s = half / .085
    with on_wall(angle, 0, 0):
        w, low = .132 * s, z0 - .150 * s
        low = max(low, 2.165)
        top = tip(2 * w, z0 + .02) if not slag else tip(2 * w, z0 + .03)
        face = [(-w, low)] + pointed(2 * w, min(z0 + .02, 2.532 - (top - z0 - .02)), 10) + [(w, low)]
        mouth = .062 * s
        hole = [(-mouth, z0 - .026)] + pointed(2 * mouth, z0 + .010, 8) + [(mouth, z0 - .026)]
        plate("iron_cast", face, .046, (0, 0, .941), holes=[hole], edge=.004)
        rim = [(-mouth - .001, z0 - .02)] + around(2 * mouth, z0 + .010, 8, .001) + [(mouth + .001, z0 - .02)]
        sweep("iron_cast", [(x, y, .964) for x, y in rim], [(0, -.006), (0, .012), (.006, .016), (.012, .012), (.018, -.006)][::1], edge=.001)
        for x, y in [(-w * .80, low + .024), (w * .80, low + .024), (-w * .78, z0 + .035), (w * .78, z0 + .035)]:
            bolt((x, y, .964), size=.019 * (s * .5 + .5))
        # clay in the mouth, the hole in it and what glows behind
        plate("brick_fire", hole, .022, (0, 0, .947), holes=[circle(.026 * s, 16, (0, z0 + .012))], edge=.003)
        plate(glow, circle(.04 * s, 12, (0, z0 + .012)), .003, (0, 0, .934), edge=0)

        steps = [(.955, 0, 1), (far - .16, .74, .84), (far - .035, .955, .74), (far - .008, .99, .72), (far + .004, 1.07, .71)]

        def line(k):
            out, share, narrow = steps[k]
            return out, z0 + (z1 - z0) * share, narrow

        def along(points, first=0, last=len(steps)):
            made = []
            for k in range(first, last):
                out, z, narrow = line(k)
                made.append([(x * narrow * s, z + y * s, out) for x, y in points])
            return made
        shell = [(-.097, .046), (-.097, .036), (-.085, .034), (-.080, -.030), (-.060, -.052), (.060, -.052), (.080, -.030), (.085, .034), (.097, .036), (.097, .046),
                 (.074, .046), (.070, -.024), (.054, -.042), (-.054, -.042), (-.070, -.024), (-.074, .046)]
        loft("iron_forged", along(shell), edge=.0015)
        clay = [(-.0735, .040), (-.0695, -.0235), (-.0535, -.0415), (.0535, -.0415), (.0695, -.0235), (.0735, .040), (.054, .038), (.042, .004), (.024, -.014), (0, -.019), (-.024, -.014), (-.042, .004), (-.054, .038)]
        loft("brick_fire", along(clay), edge=.002)
        level = -.004
        metal = [(-.036, level - .001), (-.022, level + .003), (0, level + .004), (.022, level + .003), (.036, level - .001), (.022, -.0125), (0, -.0175), (-.022, -.0125)]
        run = [[(x * .72 * s, z0 + (y + .003) * s, .936) for x, y in metal]] + along(metal)
        if not slag:                       # over the lip, where the stream takes over
            out, z, narrow = line(len(steps) - 1)
            run.append([(x * narrow * .9, z - .012 + y * .8, out + .010) for x, y in metal])
        loft(glow, run, edge=0)
        # two bands hold trough and lining, the foremost one carries the bracket
        for q in (.30, .80):
            out = .955 + (far - .955) * q
            share, narrow = q * .93, 1 - .22 * q
            z = z0 + (z1 - z0) * share
            band = [(-.103, .053), (-.103, .032), (-.091, .030), (-.086, -.032), (-.063, -.058), (.063, -.058), (.086, -.032), (.091, .030), (.103, .032), (.103, .053),
                    (.097, .0465), (.097, .0355), (.0855, .0335), (.0805, -.0305), (.0605, -.0525), (-.0605, -.0525), (-.0805, -.0305), (-.0855, .0335), (-.097, .0355), (-.097, .0465)]
            loft("iron_forged", [[(x * narrow * s, z + y * s - (o - out) * (z0 - z1) / (far - .955), o) for x, y in band] for o in (out - .014, out + .014)], edge=.001)
    # bracket: a flat bar, nailed to the wall below, that bows out under the trough and ends in a scroll
    with placed(turn=turned(0, 0, angle)):
        end = .955 + (far - .955) * .80

        def under(out):
            q = (out - .955) / (far - .955)
            return z0 + (z1 - z0) * q * .93 - .058 * s
        low = 2.168 if slag else 2.250
        t = .009
        foot = STRAP + .028 if not slag else STRAP + .024
        c = under(end) - .5 * t
        line = [(foot, 0, low + .004), (foot, 0, low + .028)]
        for i in range(1, 11):
            a = pi / 2 * i / 10
            line.append((foot + (end + .015 - foot) * (1 - math.cos(a)), 0, low + .028 + (c - low - .028) * math.sin(a)))
        size = .024 * s
        line += [(p.x, 0, p.z) for p in curl((end + .02, c - size), size, pi / 2, .95, -1, 13)]
        flat_bar(line, lambda q: .034 + .020 * max(0, 1 - q / .09), lambda q: t if q < .6 else t * (1.5 - .85 * q), (0, 1, 0))
    with on_wall(angle, foot + t / 2, low + .018):
        bolt((0, 0, 0), size=.018)


# ---------------------------------------------------------------------------------------------- air ring

RING, RING_Z, PIPE = 1.10, 2.98, .085


def flange(surface, outer, inner, thick, bolts, size, ring, turn_by=0, sides=24):
    """A flange pair round z, their joint at z 0, with a thin leather between."""
    for s in (-1, 1):
        lathe(surface, [(outer - .004, s * .001), (outer, s * .003), (outer, s * (thick - .002)), (outer - .002, s * thick), (inner + .012, s * thick), (inner + .004, s * (thick + .006)), (inner + .002, s * (thick + .014)),
                        (inner - .004, s * (thick + .014))][::s], sides=sides)
    lathe("leather", [(outer - .005, -.0015), (outer - .005, .0015)], sides=sides)
    for i in range(bolts):
        a = 2 * pi * i / bolts + turn_by
        x, y = ring * math.cos(a), ring * math.sin(a)
        bolt((x, y, -thick), turned(pi), size=size)
        nut((x, y, thick), size=size)


def arc(a, b, n):
    return [polar(RING, a + (b - a) * i / n, RING_Z) for i in range(n + 1)]


def air_ring():
    joints = [COLUMNS[i] for i in (1, 3, 5, 7)]
    for i, a in enumerate(joints):
        b = a + pi / 2
        gap = .004 / RING
        sweep("bronze", arc(a + gap, b - gap, 20), PIPE, round_=7)
        with placed(polar(RING, a, RING_Z), towards(polar(1, a + pi / 2))):
            flange("iron_forged", .124, PIPE, .014, 8, .016, .106, turn_by=pi / 8, sides=36)
    for a in BETWEEN:
        elbow(a)
    for a in (COLUMNS[0], COLUMNS[2], COLUMNS[4], COLUMNS[6]):
        saddle(a)
    # the branch where the bellows blow in
    with on_wall(WEST, 0, RING_Z):
        lathe("bronze", [(.084, RING + .02), (.084, RING + .075), (.081, RING + .085), (.078, RING + .092), (.076, RING + .124)], sides=36)
        lathe("iron_forged", [(.080, RING + .070), (.088, RING + .072), (.091, RING + .078), (.088, RING + .084), (.078, RING + .086)], sides=36)
        out = RING + .138
        lathe("iron_forged", [(.072, out), (.118, out), (.120, out - .002), (.120, out - .012), (.118, out - .014), (.090, out - .014), (.082, out - .020), (.078, out - .030), (.070, out - .030)][::-1], sides=36)


def elbow(a):
    """Cast sleeve on the ring, a flange below it, the bend, and the flange on the crucible."""
    w = .066 / RING
    sweep("bronze", arc(a - w, a + w, 2), PIPE + .008, round_=6)
    for s in (-1, 1):
        t = a + s * w
        with placed(polar(RING, t, RING_Z), towards(polar(1, t + pi / 2))):
            lathe("iron_forged", [(PIPE, -.008), (PIPE + .011, -.007), (PIPE + .014, 0), (PIPE + .011, .007), (PIPE, .008)], sides=24)
    q = .041
    with placed(turn=turned(0, 0, a)):
        with placed((RING, 0, 0)):
            lathe("bronze", [(q, 2.842), (q, 2.862), (q + .004, 2.876), (q + .016, 2.892), (q + .028, 2.915)], sides=24)
            with placed((0, 0, 2.830)):
                flange("iron_forged", .076, q, .011, 4, .013, .0625, turn_by=pi / 4)
        z, bend = 2.690, .100
        turn = [(RING - bend + bend * math.cos(t), 0, z + bend - bend * math.sin(t)) for t in [pi / 2 * i / 8 for i in range(9)]]
        sweep("bronze", [(RING, 0, 2.822)] + turn + [(.958, 0, z)], q, round_=4)
    with on_wall(a, 0, z):
        # nozzle flange, bedded on a round pad on the plates
        lathe("iron_cast", [(.086, .926), (.086, .944), (.083, .947), (0, .947)], sides=24)
        lathe("iron_forged", [(.078, .9475), (.080, .950), (.080, .958), (.078, .960), (.056, .960), (.050, .964), (.046, .974), (.040, .974)], sides=24)
        for i in range(4):
            t = pi / 4 + i * pi / 2
            nut((.0655 * math.cos(t), .0655 * math.sin(t), .960), size=.014)


def saddle(a):
    """Forged bracket on a strap of the crucible: a leaf on the wall, an arm that takes the pipe in its bend, and a
    scroll under it that holds the arm up."""
    r = PIPE + .001
    wall = STRAP + .0075
    with placed(turn=turned(0, 0, a)):
        t, wide = .011, .034
        hold = r + .0072 + t / 2
        seat = [(RING + hold * math.cos(q), 0, RING_Z + hold * math.sin(q)) for q in [math.radians(-150 + 15.625 * i) for i in range(9)]]
        leaf = [(wall, 0, 2.616), (wall, 0, 2.640), (wall, 0, 2.700), (wall, 0, 2.770), (wall, 0, 2.812), (wall + .005, 0, 2.836), (wall + .016, 0, 2.858)]
        out = V((math.cos(math.radians(-25)), 0, math.sin(math.radians(-25))))
        flat_bar(leaf + seat + [tuple(V(seat[-1]) + V((out.x * .012 + .006, 0, .014)))], lambda q: wide + .026 * max(0, 1 - q / .10), lambda q: t if q < .85 else t * (2.4 - 1.65 * q), (0, 1, 0))
        # scroll: from the leaf's foot out and up under the seat, both ends rolled in
        s0, top = .026, RING_Z - hold - t / 2 - .0045
        eye = curl((wall + t / 2 + .0055 + s0, 2.668), s0, pi, 1.05, 1, 13)[::-1]
        end = curl((RING + .012, top - .024), .024, pi / 2, 1.0, -1, 13)
        bow = []
        p0, p1 = V((wall + t / 2 + .0055, 0, 2.700)), V((RING - .006, 0, top))
        for i in range(1, 10):
            q = i / 10
            c0, c1 = p0 + V((.004, 0, .070)), p1 - V((.075, 0, .000))
            bow.append(p0 * (1 - q) ** 3 + c0 * 3 * q * (1 - q) ** 2 + c1 * 3 * q * q * (1 - q) + p1 * q ** 3)
        flat_bar([(p.x, 0, p.z) for p in eye + bow + end], .026, .008, (0, 1, 0))
        for z in (2.627, 2.768):
            with on_wall(0, wall + t / 2, z):
                bolt((0, 0, 0), size=.020)
    # band round the pipe, lying in the cradle, drawn tight with one bolt on the outer side
    with placed(turn=turned(0, 0, a)):
        c = r + .0035
        gap = .16
        band = [(RING + c * math.cos(t), 0, RING_Z + c * math.sin(t)) for t in [-.55 + gap + (2 * pi - 2 * gap) * i / 32 for i in range(33)]]
        sweep("iron_forged", band, [(-.0035, -.015), (.0035, -.015), (.0035, .015), (-.0035, .015)], edge=.001)
        with placed((RING, 0, RING_Z), turned(0, .55, 0)):
            for s in (-1, 1):
                box("iron_forged", (.036, .030, .007), (c + .014, 0, s * (c * math.sin(gap) + .002)), edge=.0015)
            z = c * math.sin(gap) + .0055
            through("steel", (c + .019, 0, -z), (c + .019, 0, z), .004, .012)


# ---------------------------------------------------------------------------------------------- brick shaft

def bricks(part, stones, openings=(), deep=.06):
    """Courses of wedge bricks, each its own brick. openings: (angle, half width, z from, z to, tools)."""
    low, high, r0, r1 = part
    count = round((high - low) / COURSE)
    row = (high - low) / count
    for c in range(count):
        z0, z1 = low + row * c + .002, low + row * (c + 1) - .002
        a0, a1 = wide_at(part, z0), wide_at(part, z1)
        n = stones(c) if callable(stones) else stones
        for i in range(n):
            a = 2 * pi * (i + .5 * (c % 2)) / n
            half = pi / n - .002 / a0
            off = dice().uniform(-.0015, .0015)
            c0 = .0035                                    # chamfer of the edges you see
            def ring(r, z, h):
                return [(r * math.cos(t), r * math.sin(t), z) for t in (-h, 0, h)]
            grow = (a1 - a0) / (z1 - z0) * c0
            r0_, r1_ = a0 + off, a1 + off
            rows_ = [ring(r0_ - deep, z0, half), ring(r0_ - c0, z0, half), ring(r0_ + grow, z0 + c0, half - c0 / a0), ring(r1_ - grow, z1 - c0, half - c0 / a1), ring(r1_ - c0, z1, half), ring(r1_ - deep, z1, half)]
            points = [p for row_ in rows_ for p in row_]
            faces = [(k * 3 + q, k * 3 + q + 1, ((k + 1) % 6) * 3 + q + 1, ((k + 1) % 6) * 3 + q) for k in range(6) for q in (0, 1)]
            faces += [(3, 6, 9, 12), (0, 3, 12, 15), (14, 11, 8, 5), (17, 14, 5, 2)]
            if not any(near(a, angle, half + w / a1) and z1 > b and z0 < u for angle, w, b, u, _ in openings):
                del faces[10:12]                          # nobody sees the back
            tools = [t for angle, w, b, u, ts in openings if near(a, angle, half + w / a1) and z1 > b and z0 < u for t in ts]
            brick = finish(raw(points, faces), "brick_fire", turned(0, 0, a), edge=0, grain=1)
            g, m = pi / n, .0085                          # lime behind the joints, one patch for each brick
            back = [[polar(q - m, t, z) for q, z in ((a0, z0 - .002), (a1, z1 + .002))] for t in (-g, 0, g)]
            if tools:
                solid = [(a0 - m, z0 - .002), (a1 - m, z1 + .002), (a1 - .03, z1 + .002), (a0 - .03, z0 - .002)]
                patch = loft("lime", [[tuple(polar(q, t, z)) for q, z in solid] for t in (-g, 0, g)], turned(0, 0, a), edge=0)
                cut(brick, *tools)
                cut(patch, *tools)
            else:
                finish(raw([p for pair in back for p in pair], [(0, 2, 3, 1), (2, 4, 5, 3)]), "lime", turned(0, 0, a), edge=0)


PEEP_Z = 3.500          # sill of the peepholes
DOOR_LOW, DOOR_WIDE = 4.05, .40
DOOR_SPRING = 4.65 - (tip(DOOR_WIDE, 0))
DOOR_OUT = .770         # front of the door frame, from the axis


def shape_tool(outline, m, thick=.5):
    kit._state["place"], before = kit._state["place"] @ m, kit._state["place"]
    tool = plate("iron_cast", outline, thick, edge=0)
    kit._state["place"] = before
    return tool


def peephole(a):
    tilt = lean(SHAFT)
    w = .112
    with on_wall(a, wide_at(SHAFT, PEEP_Z + .10), PEEP_Z + .10, tilt):
        spring = .012
        inner = [(-w / 2, -.10)] + pointed(w, spring, 6) + [(w / 2, -.10)]
        lip = [(-w / 2 - .034, -.138)] + around(w, spring, 6, .034) + [(w / 2 + .034, -.138)]
        sleeve = [(-w / 2 - .010, -.110)] + around(w, spring, 6, .010) + [(w / 2 + .010, -.110)]
        plate("iron_cast", sleeve, .17, (0, 0, -.080), holes=[inner], edge=.002)
        plate("iron_cast", lip, .018, (0, 0, .005), holes=[inner], edge=.003)
        bead = [(-w / 2 - .002, -.10)] + around(w, spring, 6, .002) + [(w / 2 + .002, -.10)]
        sweep("iron_cast", [(x, y, .013) for x, y in bead], [(0, 0), (0, .005), (.005, .008), (.010, 0)], edge=0)
        for x, y in ((-.071, -.120), (.071, -.120), (-.072, .020), (.072, .020)):
            bolt((x, y, .014), size=.014)
        for x in (-.019, .019):
            rod("iron_forged", (x, -.105, -.045), (x, .085, -.045), .0055, sides=8, edge=0)
        # sill
        box("iron_cast", (w + .078, .016, .040), (0, -.137, .016), edge=.004)
        # shutter on a pin at the right, standing open
        x0, out = w / 2 + .026, .026
        rod("steel", (x0, -.112, out), (x0, .036, out), .0045, sides=8, edge=0)
        for y in (-.112, .036):
            lathe("steel", [(0, -.004), (.006, -.003), (.0075, 0), (.006, .003), (0, .004)], (x0, y, out), X90, sides=8)
        for y in (-.098, .022):
            tube("iron_cast", (x0, y - .007, out), (x0, y + .007, out), .009, .0045, sides=8, edge=.001)
            box("iron_cast", (.012, .014, .014), (x0, y, out - .010), edge=.002)
        with placed((x0, 0, out), turned(0, math.radians(118), 0)):
            grow = .012
            leaf = [(x - x0 + .006 * (x > 0), y) for x, y in [(-w / 2 - grow, -.105)] + around(w, spring, 6, grow) + [(w / 2 + grow, -.105)]]
            plate("iron_forged", leaf, .007, (0, 0, 0), edge=.0015)
            for y in (-.081, .005):
                plate("iron_forged", [(-.004, -.007), (-.098, -.006), (-.108, -.010), (-.120, 0), (-.108, .010), (-.098, .006), (-.004, .007)][::-1], .005, (0, y, .006), edge=.001)
                tube("iron_forged", (0, y - .008, 0), (0, y + .008, 0), .009, .0045, sides=8, edge=.001)
                for x in (-.030, -.068, -.106):
                    stud((x, y, .0085), None, .005)
            lathe("iron_forged", [(.009, .003), (.006, .007), (.0045, .014), (.006, .019), (.011, .024), (.012, .029), (.008, .034), (0, .036)], (-.100, -.038, 0), sides=8)


def door():
    """The frame of the charging door: a cast mouth through the wall, front ring, sill on two brackets."""
    with on_wall(SOUTH, 0, 0):
        inner = [(-DOOR_WIDE / 2, DOOR_LOW)] + pointed(DOOR_WIDE, DOOR_SPRING, 14) + [(DOOR_WIDE / 2, DOOR_LOW)]

        def grown(by):
            return [(-DOOR_WIDE / 2 - by, DOOR_LOW - by)] + around(DOOR_WIDE, DOOR_SPRING, 14, by) + [(DOOR_WIDE / 2 + by, DOOR_LOW - by)]
        plate("iron_cast", grown(.022), .260, (0, 0, DOOR_OUT - .140), holes=[inner], edge=.003)
        plate("iron_cast", grown(.060), .022, (0, 0, DOOR_OUT - .011), holes=[inner], edge=.004)
        for by, z in ((.056, 0), (.004, 0)):
            line = [(-DOOR_WIDE / 2 - by, DOOR_LOW)] + around(DOOR_WIDE, DOOR_SPRING, 14, by) + [(DOOR_WIDE / 2 + by, DOOR_LOW)]
            sweep("iron_cast", [(x, y, DOOR_OUT) for x, y in line], [(-.006, -.004), (-.006, .004), (-.002, .009), (.002, .009), (.006, .004), (.006, -.004)], edge=0)
        side = [(s * (DOOR_WIDE / 2 + .031), y) for s in (-1, 1) for y in (DOOR_LOW + .05, DOOR_LOW + .16, DOOR_LOW + .27)]
        ring = around(DOOR_WIDE, DOOR_SPRING, 14, .031)
        for x, y in side + [ring[7], ring[-8]]:
            bolt((x, y, DOOR_OUT), size=.021)
        # sill, moulded, the full width of the ring
        half = DOOR_WIDE / 2 + .072
        section = [(DOOR_LOW - .006, .60), (DOOR_LOW - .006, DOOR_OUT + .040), (DOOR_LOW - .012, DOOR_OUT + .048), (DOOR_LOW - .024, DOOR_OUT + .048), (DOOR_LOW - .032, DOOR_OUT + .038), (DOOR_LOW - .042, DOOR_OUT + .022), (DOOR_LOW - .046, DOOR_OUT + .010), (DOOR_LOW - .046, .60)]
        loft("iron_cast", [[(x, y, z) for y, z in section] for x in (-half, half)], edge=.003)
    for s in (-1, 1):
        with placed((s * .19, 0, 0), turned(0, 0, SOUTH) @ X90):
            top = DOOR_LOW - .046
            r = wide_at(SHAFT, top - .10) * math.cos(.19 / .74 * 1.02)
            curve = [(r + .018 + (DOOR_OUT - r) * t, top - .17 + .150 * (1 - math.sqrt(1 - t * t))) for t in [i / 8 for i in range(9)]]
            plate("iron_cast", [(r - .03, top - .17)] + curve + [(DOOR_OUT + .018, top), (r - .03, top)], .018, edge=.003)


def door_hoop(z):
    """A hoop that the door cuts: its ends are drawn against ears cast on the frame."""
    r, high = wide_at(SHAFT, z) + .002, .046
    side = DOOR_WIDE / 2 + .022                   # where the side of the frame stands at this height
    if z > DOOR_SPRING:
        side = math.sqrt((DOOR_WIDE + .022) ** 2 - (z - DOOR_SPRING) ** 2) - DOOR_WIDE / 2
    a = math.asin((side + .105) / r)
    slope, h = math.tan(lean(SHAFT)), high / 2
    sector("iron_forged", strap_section(r, z, h, .008, slope), SOUTH + a, SOUTH + 2 * pi - a, 40, edge=0, along=True)
    for s in (-1, 1):
        t = SOUTH + s * a
        n, d = polar(1, t), polar(-s, t + pi / 2)                       # out of the wall, along it to the door
        with placed(polar(r, t, z), turned(0, 0, t)):
            with placed((0, s * .005, 0), X90):
                plate("iron_forged", [(-.004, -h), (.034, -h), (.046, -h * .5), (.046, h * .5), (.034, h), (-.004, h)], .010, edge=.002)
        start, end = polar(r + .026, t, z) - d * .010, polar(r + .026, t, z) + d * .048
        rod("steel", start, end + d * .004, .0065, sides=12, edge=0)
        turn = Matrix((d.normalized().cross(V((0, 0, 1))) * s, V((0, 0, 1)), d.normalized() * s)).transposed().to_4x4()
        key(start + d * .004, turn, .020, .011, .078, .46)
        box("iron_forged", (.015, .015, .008), start - d * .004, towards(d), edge=.002)
        inside = s * (side - .008)
        face = [end + n * .020, end - n * .034]
        outline = [face[0].xy, face[1].xy, V((inside, face[1].y + .004)), V((inside, face[0].y - .004))]
        plate("iron_cast", outline if s < 0 else outline[::-1], high, (0, 0, z), edge=.003)


def string_course():
    """Twelve moulded stones where the shaft ends and the stack begins."""
    z = SHAFT[1]
    line = [(.44, z + .001), (.668, z + .001), (.682, z + .006), (.700, z + .020), (.706, z + .034), (.716, z + .036), (.728, z + .042), (.732, z + .054), (.732, z + .074), (.726, z + .082),
            (.700, z + .092), (.560, z + .140), (.530, z + .150), (.518, z + .158), (.516, z + .169), (.44, z + .169)]
    for i in range(16):
        a = 2 * pi * (i + .5) / 16
        half = pi / 16 - .002 / .7
        sector("stone_cut", line, a - half, a + half, 2, edge=.003, sharp=30, rounds=1)


def string_lime():
    """Lime a finger's breadth behind the faces of the string course, so that no fire shows through its joints."""
    z = SHAFT[1]
    lathe("lime", [(.640, z + .002), (.688, z + .032), (.716, z + .050), (.716, z + .072), (.560, z + .128), (.506, z + .164)], sides=24)


def coal(place, size, surface, kind):
    def build():
        mesh = bpy.data.meshes.new("part")
        shape = bmesh.new()
        bmesh.ops.create_icosphere(shape, subdivisions=2, radius=1)
        rnd = random.Random(kind)
        cuts = [(V((rnd.gauss(0, 1), rnd.gauss(0, 1), rnd.gauss(0, 1))).normalized(), rnd.uniform(.62, .85)) for _ in range(9)]
        for v in shape.verts:
            for n, d in cuts:
                over = v.co.dot(n) - d
                if over > 0:
                    v.co -= n * over
        shape.to_mesh(mesh)
        shape.free()
        return finish(mesh, surface, edge=0)
    m = at(place, turned(dice().random() * 6, dice().random() * 6, dice().random() * 6)) @ Matrix.Diagonal((size, size * dice().uniform(.7, 1), size * dice().uniform(.65, .9), 1))
    kit._repeat(("coal", surface, kind), build, m)


def fire_inside():
    """The glowing charge: seen through the peepholes and from the door."""
    lathe("hot_red", [(.50, 3.30), (.50, 3.92)], sides=32)
    for a in (EIGHTH * i for i in (1, 3, 5, 7)):
        for row in range(3):
            for i in (0, 1):
                t = a + (i + .5 * (row % 2) - .75) * .15 + dice().uniform(-.02, .02)
                kind = dice().choice(("fire", "slate", "hot_red", "hot_red", "slate"))
                coal(polar(.52, t, 3.49 + row * .10), dice().uniform(.052, .064), kind, dice().randrange(5))
    lathe("slate", [(.545, 3.90), (.50, 3.95), (.35, 3.99), (0, 4.01)], sides=32)
    n = 42
    for i in range(n):
        r, t = .47 * math.sqrt((i + .5) / n), i * 2.39996
        kind = dice().choice(("slate", "slate", "slate", "slate", "hot_red", "hot_red", "fire"))
        coal(polar(r, t, 4.015 - .10 * (r / .52) ** 2), dice().uniform(.062, .090), kind, dice().randrange(5))


def shaft():
    tilt = lean(SHAFT)
    openings = []
    w = .112
    for a in (EIGHTH * i for i in (1, 3, 5, 7)):
        hole = [(-w / 2 - .014, -.114)] + around(w, .012, 6, .014) + [(w / 2 + .014, -.114)]
        tool = shape_tool(hole, facing(a, wide_at(SHAFT, PEEP_Z + .10), PEEP_Z + .10, tilt))
        openings.append((a, w / 2 + .014, PEEP_Z - .03, PEEP_Z + .26, [tool]))
    wide = DOOR_WIDE + .052
    hole = [(-wide / 2, DOOR_LOW - .048)] + around(DOOR_WIDE, DOOR_SPRING, 10, .026) + [(wide / 2, DOOR_LOW - .048)]
    tool = shape_tool(hole, facing(SOUTH, .65, 0), .6)
    openings.append((SOUTH, wide / 2, DOOR_LOW - .06, 4.72, [tool]))
    bricks(SHAFT, 32, openings)
    inside = [(wide_at(SHAFT, z) - .20, z) for z in (3.92, 4.774)]
    lathe("brick_fire", [inside[1], inside[0]], sides=28, start=SOUTH + .42, end=SOUTH + 2 * pi - .42)
    slope = math.tan(tilt)
    for c, a in ((1, COLUMNS[4]), (7, COLUMNS[4])):
        z = SHAFT[0] + c * COURSE
        hoop(wide_at(SHAFT, z) + .002, z, .046, a, slope=slope)
    for c in (11, 17):
        door_hoop(SHAFT[0] + c * COURSE)
    for a in (EIGHTH * i for i in (1, 3, 5, 7)):
        peephole(a)
    door()
    fire_inside()


# ---------------------------------------------------------------------------------------------- stack and crown

def stack():
    string_course()
    string_lime()
    bricks(STACK, 18)
    slope = math.tan(lean(STACK))
    for c in (6, 18):
        z = STACK[0] + c * COURSE
        hoop(wide_at(STACK, z) + .002, z, .040, COLUMNS[4], slope=slope, steps=48)


def crown():
    top = STACK[1]
    # collar over the last courses, then the moulded foot
    lathe("bronze", [(.386, top - .050), (.394, top - .050), (.394, top), (.386, top)], sides=24, edge=.001)
    lathe("bronze", [(.27, top + .001), (.396, top + .001), (.404, top + .004), (.408, top + .011), (.404, top + .018), (.410, top + .022), (.418, top + .028), (.420, top + .038), (.414, top + .047), (.396, top + .052),
                     (.382, top + .058), (.374, top + .066), (.372, top + .074), (.27, top + .074), (.27, top + .001)], sides=24)
    for a in COLUMNS:
        with on_wall(a, .394, top - .026):
            bolt((0, 0, 0), size=.017)
    low, high, flat = top + .074, top + .302, .322
    side = 2 * flat * math.tan(pi / 8)
    open_, spring = .165, low + .072
    for a in BETWEEN:
        with on_wall(a, flat, 0):
            hole = [(-open_ / 2, low + .012)] + pointed(open_, spring, 6) + [(open_ / 2, low + .012)]
            plate("bronze", [(-side / 2, low), (side / 2, low), (side / 2, high), (-side / 2, high)], .012, holes=[hole], edge=.002)
            line = [(-open_ / 2, low + .008)] + pointed(open_, spring, 6) + [(open_ / 2, low + .008)]
            sweep("bronze", [(x, y, .006) for x, y in line], [(-.002, -.004), (-.002, .004), (.003, .009), (.009, .009), (.013, .004), (.013, -.004)], edge=0)
    for a in COLUMNS:
        lathe("bronze", [(0, low), (.026, low), (.026, low + .008), (.022, low + .013), (.017, low + .017), (.015, low + .024), (.014, low + .170), (.018, low + .172), (.020, low + .177), (.018, low + .182), (.015, low + .184), (.016, low + .196),
                         (.021, low + .208), (.026, low + .214), (.026, high), (0, high)], polar(flat / math.cos(pi / 8), a), sides=8)
    lathe("bronze", [(.27, high), (.380, high), (.384, high + .008), (.394, high + .012), (.400, high + .020), (.398, high + .028), (.27, high + .028), (.27, high)], sides=24)
    z = high + .028
    ogee = [(.416, z), (.420, z + .004), (.420, z + .012), (.412, z + .018), (.360, z + .026), (.300, z + .038), (.240, z + .054), (.185, z + .073), (.140, z + .094), (.100, z + .118), (.070, z + .142), (.055, z + .158), (0, z + .158)]
    lathe("iron_cast", [(0, z), (.416, z)] + ogee[1:], sides=24)
    for a in COLUMNS:
        sweep("iron_cast", [polar(r, a, h + .001) for r, h in ogee[3:-1]], .0065, round_=-1)
        stud(polar(.395, a, z + .019), None, .010)
    t = z + .156
    lathe("bronze", [(0, t), (.060, t), (.064, t + .005), (.060, t + .011), (.040, t + .014), (.022, t + .020), (.018, t + .027), (0, t + .027)], sides=20)
    with placed((0, 0, t + .066), X90):
        rosette("bronze", 12, .0068, .018, .011)
    # the mouth of the flue: glowing under a grate against sparks
    lathe("fire", [(.262, top + .01), (.20, top + .03), (0, top + .045)], sides=32)
    for i in range(-3, 4):
        x = i * .066
        h = math.sqrt(.272 ** 2 - x * x)
        box("iron_forged", (.010, 2 * h, .016), (x, 0, top + .062), edge=.002)


# ---------------------------------------------------------------------------------------------- all

def make():
    with placed(MIDDLE):
        sole()
        with placed((0, 0, LIFT)):
            kerb()
            floor_plate()
            crucible()
            spout(NORTH, 2.385, 1.67, 2.32, .085, "hot")
            spout(EAST, 2.25, 1.32, 2.205, .066, "hot_red", slag=True)
            air_ring()
        shaft()
        stack()
        crown()
        for thing, _ in parts:               # one face for each small round edge, the normals do the rest
            for m in thing.modifiers:
                if m.type == "BEVEL" and m.width < .0065:
                    m.segments = 1
        mark("fire_1", (0, .12, 4.50))
        mark("fire_2", (0, 0, 6.52))
        mark("light_1", (0, 0, 3.62))
        mark("light_2", (0, 1.25, 2.78))
        mark("smoke_1", (0, 0, 6.95))
