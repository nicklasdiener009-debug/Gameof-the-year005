"""One length of conveyor, 2.5 m along y from 0 to 2.5, x middle 0, band surface at z 1.0.

The next length starts where this one ends: rollers, legs, slats and rivets keep their spacing over the joint, the
shaft at the west side has half a coupling at both ends.
Band: `scroll` moves it along y; after `pitch` metres it looks the same, so step the node back by one pitch.
"""
from parts.shared import *

LONG, PITCH = 2.5, .25
IN, OUT = .300, .345            # faces of the side beam
MID = (IN + OUT) / 2
LOW, HIGH = .875, 1.009         # oak of the side beam
AXLE = .950                     # rollers under the band
BACK, SHAFT = .800, -.365       # rollers under the returning band; line shaft on the west side
HALF = .275                     # half the band


def strip(a, b, low, out):
    """Leather band from a to b. The grain starts anew at every seam, so every pitch is the same."""
    thick, c = .010, .002
    section = [(-HALF, c), (-HALF + c, 0), (HALF - c, 0), (HALF, c), (HALF, thick - c), (HALF - c, thick), (-HALF + c, thick), (-HALF, thick - c)]
    first, last = round((a - PITCH / 2) / PITCH), round((b - PITCH / 2) / PITCH)
    seams = [PITCH / 2 + PITCH * i for i in range(first - 1, last + 2)]
    ways = {a: 0, b: 0}
    for s in seams:         # the seam shows as a small notch in the edge
        for off, notch in ((-.004, 0), (0, .005), (.004, 0), (PITCH / 2, 0)):
            if a < s + off < b:
                ways[s + off] = notch
    ys = sorted(ways)
    points = [(x - math.copysign(ways[y], x), y, low + (z if out > 0 else thick - z)) for y in ys for x, z in section]
    n, faces, at_ = len(section), [], []
    run = [0]
    for q in range(n):
        run.append(run[-1] + math.dist(section[q], section[(q + 1) % n]))
    for i in range(len(ys) - 1):
        start = math.floor((ys[i] + 1e-5 - PITCH / 2) / PITCH) * PITCH + PITCH / 2
        for q in range(n):
            faces.append((i * n + q, i * n + (q + 1) % n, (i + 1) * n + (q + 1) % n, (i + 1) * n + q))
            at_ += [(run[q], ys[i] - start), (run[q + 1], ys[i] - start), (run[q + 1], ys[i + 1] - start), (run[q], ys[i + 1] - start)]
    mesh = raw(points, [f if out < 0 else f[::1] for f in faces])
    layer = mesh.uv_layers.new(name="UVMap")
    for k, c_ in enumerate(at_):
        layer.data[k].uv = c_
    shape = bmesh.new()
    shape.from_mesh(mesh)
    if out > 0:
        bmesh.ops.reverse_faces(shape, faces=shape.faces)
    shape.to_mesh(mesh)
    shape.free()
    finish(mesh, "leather", None, 0, uv=False)


def dressing(a, b, face, out):
    """Slats with rivets over the seams, stitches along the edges."""
    flip = Matrix() if out > 0 else turned(0, pi)
    seams = [PITCH / 2 + PITCH * i for i in range(-1, 12) if a < PITCH / 2 + PITCH * i < b]
    end = HALF - .012
    shape = [(-end, 0), (-end + .012, -.017), (end - .012, -.017), (end, 0), (end - .012, .017), (-end + .012, .017)]
    many(lambda: plate("iron_forged", shape, .003, edge=.0008), [at((0, y, face + out * .0015), flip) for y in seams])
    many(lambda: lathe("iron_forged", [(.0065, 0), (.006, .0016), (.0035, .003), (0, .0034)], sides=10 if out > 0 else 6),
         [at((x * .078, y + s, face + out * .003), flip) for y in seams for x in range(-3, 4) for s in ((-.008, .008) if x % 3 == 0 else (0,))])
    if out < 0:
        return
    ys = [(i + .5) * .0125 for i in range(-1, 202)]
    ys = [y for y in ys if a < y < b and min(abs(y - s) for s in seams) > .02]
    many(lambda: box("rope", (.0030, .0088, .0016), edge=0), [(x, y, face + out * .0004) for y in ys for x in (-HALF + .020, HALF - .020)])


def roller(radius, half=.292):
    """Oak roller with iron ferrules, along x."""
    r = radius
    lathe("oak_dark", [(0, -.262), (r - .0006, -.262), (r - .0006, .262), (0, .262)], turn=Y90, sides=24)
    for s in (0, pi):
        lathe("iron_cast", [(r * .9, .258), (r, .259), (r, .280), (r * .9, .283), (r * .5, half), (0, half)], turn=Y90 @ turned(0, s), sides=24)


def side(s, first, last):
    """One side beam: oak between two iron strips."""
    a, b = 0, LONG
    finer(box("oak", (OUT - IN, b - a, HIGH - LOW - .006), (s * MID, (a + b) / 2, (LOW + .006 + HIGH) / 2), edge=.003, grain=1), 1.7)
    box("iron_forged", (.070, b - a, .006), (s * .316, (a + b) / 2, HIGH + .003), edge=.002, grain=1)       # leans in over the band's edge
    box("iron_forged", (.051, b - a, .006), (s * (MID + .001), (a + b) / 2, LOW + .003), edge=.002, grain=1)
    for i in range(10):     # countersunk screws in the upper strip
        y = PITCH * (i + .5) + .0625
        if y < b:
            lathe("steel", [(.0065, 0), (.0062, .0009), (0, .0011)], (s * MID, y, HIGH + .006), sides=12)
            box("iron_cast", (.0115, .0014, .0004), (s * MID, y, HIGH + .0071), turned(0, 0, dice().random() * 3), edge=0)
    # Ends: a pointed half plate each side of the joint, both halves make one lens.
    for y, way in ((a, 1), (b, -1)):
        shape = [(0, -.056), (.048, -.056), (.066, -.044), (.080, -.024), (.087, 0), (.080, .024), (.066, .044), (.048, .056), (0, .056)]
        plate("iron_forged", [(way * p, q) for p, q in shape], .005, (s * (OUT + .0025), y, .945), SIDE, edge=.0015)
        for z in (-.036, .036):
            bolt((s * (OUT + .005), y + way * .028, .945 + z), towards((s, 0, 0)), size=.013)
        rivet((s * (OUT + .005), y + way * .070, .945), towards((s, 0, 0)), .006)


def leg(y):
    """Cast leg: a pointed arch between two slender uprights, feet and saddles bolted."""
    lo, hi, inner, outer, bar, wide = .018, .867, .305, .340, .745, .61
    curve = pointed(wide, .20, 22)
    line = [(-outer, lo), (-inner, lo)] + curve + [(inner, lo), (outer, lo), (outer, hi), (inner, hi), (inner, bar + .03), (inner - .012, bar + .008), (inner - .03, bar)]
    line += [(-inner + .03, bar), (-inner + .012, bar + .008), (-inner, bar + .03), (-inner, hi), (-outer, hi)]
    holes = []
    back = outward(pointed(wide, .20, 60), .024)
    for s in (-1, 1):
        cut_ = [(x, z) for x, z in back[:61] if x > -inner + .010 and z < bar - .030]
        cut_ = [(-inner + .002, cut_[0][1]), *cut_, (cut_[-1][0], bar - .022), (-inner + .002, bar - .022)]
        holes.append(flat([(-s * x, z) for x, z in cut_]))
    plate("iron_cast", flat(line), .016, (0, y, 0), FRONT, holes=holes, edge=.002)
    # Flange along the inner edge, as cast iron needs it.
    sweep("iron_cast", [(x, y, z) for x, z in [(-inner, lo)] + pointed(wide, .20, 16) + [(inner, lo)]], rect(.007, .044), edge=.002)
    # Rose at the tip.
    top = tip(wide, .20)
    for s in (-1, 1):
        lathe("iron_cast", [(.021, 0), (.021, .004), (.015, .007), (.008, .007), (.006, .010), (0, .011)], (0, y + s * .008, top + .012), towards((0, s, 0)), sides=20, edge=.0008)
    for s in (-1, 1):
        x = s * MID
        box("iron_cast", (.082, .150, .012), (x, y, .006), edge=.004)
        box("iron_cast", (.060, .062, .010), (x, y, .016), edge=.004)
        for t in (-1, 1):
            plate("iron_cast", [(t * .008, .012), (t * .030, .012), (t * .026, .020), (t * .014, .050), (t * .008, .095)][::t], .010, (x, y, 0), SIDE, edge=.002)
            bolt((x, y + t * .052, .012), size=.018)
        box("iron_cast", (.050, .130, .008), (x, y, .871), edge=.002)
        for t in (-1, 1):
            bolt((x, y + t * .050, .867), towards((0, 0, -1)), size=.012)
            # Knee between leg and beam.
            bracket("iron_forged", .190, .230, .013, .010, (x, y + t * .008, .8665), SIDE if t > 0 else turned(0, 0, pi) @ SIDE, bar=.009)
            bolt((x, y + t * .175, .8575), towards((0, 0, -1)), size=.011)
            bolt((x, y + t * .0165, .672), towards((0, t, 0)), size=.010)
    # Bearing of the line shaft, bolted to the west upright.
    box("iron_cast", (.012, .040, .070), (-.3455, y, BACK), edge=.002)
    tube("iron_cast", (SHAFT, y - .017, BACK), (SHAFT, y + .017, BACK), .020, .015, 24)
    tube("bronze", (SHAFT, y - .021, BACK), (SHAFT, y + .021, BACK), .0155, .0112, 24, edge=.001)
    for z in (-.027, .027):
        bolt((-.3515, y, BACK + z), towards((-1, 0, 0)), size=.010)
    lathe("bronze", [(.004, 0), (.004, .006), (.007, .008), (.007, .016), (.005, .019), (0, .020)], (SHAFT, y, BACK + .019), sides=12)


def hanger(y, s, driven=False):
    """Holds a roller of the returning band under the beam."""
    x = s * MID
    arch = pointed(.076, 0, 8)
    shape = [(-.038, .067), (.038, .067)] + [(-p, -q) for p, q in reversed(arch)][::-1]
    plate("iron_cast", flat(shape), .010, (x, y, BACK), SIDE, edge=.002)
    box("iron_cast", (.046, .110, .007), (x, y, .8715), edge=.002)
    for t in (-1, 1):
        bolt((x, y + t * .046, .868), towards((0, 0, -1)), size=.012, washer=False)
    lathe("bronze", [(.0112, -.009), (.018, -.009), (.018, .009), (.0112, .009), (.0112, -.009)] if driven else [(.018, .004), (.018, .010), (.013, .013), (0, .014)], (x, y, BACK), towards((s, 0, 0)), sides=24, edge=.001)


def make(name="belt", first=False, last=False):
    """first / last close the band over a drum where a row of belts begins or ends."""
    a, b = (.14 if first else 0), (LONG - .14 if last else LONG)
    with moving(f"{name}_band", scroll="y", way=1, pitch=PITCH):
        strip(a, b, .990, 1)
        dressing(a, b, 1.0, 1)
    with moving(f"{name}_back", scroll="y", way=-1, pitch=PITCH):
        strip(a, b, .835, -1)
        dressing(a, b, .835, -1)
    for on, y, s in ((first, a, -1), (last, b, 1)):
        if on:
            bend = [(0, y + s * .0775 * math.sin(t), .9175 + .0775 * math.cos(t)) for t in (pi * i / 20 for i in range(21))]
            sweep("leather", bend, rect(HALF * 2, .010), edge=.002)
            with placed((0, y, .9175)):
                roller(.0725)
                rod("steel", (-.36, 0, 0), (.36, 0, 0), .014)
                for t in (-1, 1):
                    lathe("iron_cast", [(0, 0), (.036, 0), (.036, .005), (.026, .008), (.024, .012), (0, .013)], (t * OUT, 0, 0), towards((t, 0, 0)), sides=28)
                    lathe("bronze", [(.020, .010), (.020, .018), (.015, .021), (.006, .022), (0, .023)], (t * OUT, 0, 0), towards((t, 0, 0)), sides=24)
    for s in (-1, 1):
        side(s, first, last)
    for i in range(10):
        y = PITCH * (i + .5)
        if a + .05 < y < b - .05:
            with placed((0, y, AXLE)):
                roller(.0395)
                rod("steel", (-OUT - .004, 0, 0), (OUT + .004, 0, 0), .010, 16)
                for s in (-1, 1):
                    with placed((s * OUT, 0, 0), towards((s, 0, 0), pi / 2)):
                        lathe("iron_cast", [(0, 0), (.031, 0), (.031, .004), (.029, .006), (.020, .008), (.018, .018), (.0125, .019)], sides=28)
                        lathe("bronze", [(.014, .012), (.014, .021), (.011, .024), (.005, .025), (.004, .028), (0, .029)], sides=20)
                        for k in range(3):
                            t = 2 * pi * k / 3 + pi / 2
                            rivet((.0255 * math.cos(t), .0255 * math.sin(t), .0060), radius=.0042)
    for y in (.25, 1.25, 2.25):         # tie rods between the beams
        rod("iron_forged", (-OUT, y, .918), (OUT, y, .918), .008, 12)
        for s in (-1, 1):
            nut((s * OUT, y, .918), towards((s, 0, 0)), size=.017)
    for y in (.625, 1.875):
        leg(y)
    drive = 1.5625
    for y in (.3125, .9375, drive, 2.1875):
        for s in (-1, 1):
            hanger(y, s, y == drive and s < 0)
        if y != drive:
            with placed((0, y, BACK)):
                roller(.0315)
                rod("steel", (-MID, 0, 0), (MID, 0, 0), .010, 16)
    r = .030
    with moving(f"{name}_roll", (0, drive, BACK), spin="x", ratio=1):
        roller(.0315)
        rod("steel", (SHAFT + r - .008, 0, 0), (MID, 0, 0), .010, 16)
        bevel_wheel("bronze", 20, r, .014, (SHAFT + r, 0, 0), towards((-1, 0, 0)))
    with moving(f"{name}_shaft", (SHAFT, 0, BACK), spin="y", ratio=1):
        rod("steel", (0, 0, 0), (0, LONG, 0), .011, 20)
        bevel_wheel("bronze", 20, r, .014, (0, drive - r, 0), towards((0, 1, 0), pi / 20))
        for y, s in ((0, 1), (LONG, -1)):
            lathe("iron_cast", [(0, 0), (.029, 0), (.029, .009), (.027, .011), (.018, .012), (.016, .030), (0, .031)], (0, y, 0), towards((0, s, 0)), sides=28, edge=.001)
            for k in range(4):
                t = pi / 2 * (k + .5)
                nut((.0225 * math.cos(t), y + s * .011, .0225 * math.sin(t)), towards((0, s, 0)), size=.0075)
        for y in (.625, 1.875):
            for s in (-1, 1):
                tube("steel", (0, y + s * .0215, 0), (0, y + s * .0295, 0), .017, .0105, 20, edge=.001)
