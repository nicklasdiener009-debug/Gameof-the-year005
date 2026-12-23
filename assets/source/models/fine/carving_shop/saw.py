"""The frame saw in the east bay, which takes slabs off a block of marble.

Two blades without teeth hang in one frame: two oak arms, a stretcher that keeps them apart, and over it a steel rod with
a turnbuckle that draws the blades taut. The frame hangs level in four long screws, which swing like a pendulum from a
cross beam under the roof. A rod from the crank shaft (drive.py) pushes the western pair to and fro. Four bronze nuts carry
the frame and climb down the screws while it works. Sand and water run from a copper box into both cuts: the sand does the
cutting.

The front blade planes the rough face, the back one parts the slab from the block. When a slab has gone on, the block
moves forward out of its wet house by the thickness of a slab."""
from carving_shop import linkage as k
from carving_shop.common import *
from carving_shop.copier import girder

Y = -2.03
FRONT_CUT, BACK_CUT = FACE - .010, FACE + DEEP + .010
PAIR = .125                                 # the screws of a pair stand so far before and behind the frame
SCREW = 2.51
PITCH_ = .024
BLOCK = .92                                 # what is left of the block, north of the slab
ON = DEEP + .020                            # how far it moves forward


def screws():
    a = k.swing(k.NOW)
    for name, s in (("west", -1), ("east", 1)):
        with moving(f"screws_{name}", (SAW + s * k.APART, Y, k.HANG), turned(0, -a, 0), swings="saw_screws"):
            rod("steel", (0, -PAIR - .06, 0), (0, PAIR + .06, 0), .014, 14, edge=0)
            for t in (-1, 1):
                line = [(0, -SCREW), (.007, -SCREW), (.0115, -SCREW + .012)]
                z = -SCREW + .10
                line += [(.0115, z - .004)]
                while z < -.92:
                    line += [(.0098, z), (.0130, z + PITCH_ / 2)]
                    z += PITCH_
                line += [(.0115, z), (.0115, -.05), (.020, -.040), (.020, .024), (0, .024)]
                lathe("steel", line, (0, t * PAIR, 0), sides=9)
                lathe("gold", [(0, .022), (.013, .022), (.016, .030), (.010, .040), (0, .046)], (0, t * PAIR, 0), sides=12)
                lathe("bronze", [(.011, -SCREW + .02), (.022, -SCREW + .02), (.022, -SCREW + .055), (.011, -SCREW + .055)], (0, t * PAIR, 0), sides=12)
            box("iron_forged", (.022, 2 * PAIR, .020), (0, 0, -SCREW + .0375), edge=.003)
            if s < 0:                                                # here the rod of the crank takes hold
                z = -k.TAKE
                for t in (-1, 1):
                    lathe("iron_forged", [(.012, z - .022), (.024, z - .022), (.026, z - .018), (.026, z + .018), (.024, z + .022), (.012, z + .022)], (0, t * PAIR, 0), sides=16)
                rod("steel", (0, -PAIR, z), (0, PAIR, z), .0125, 14, edge=0)


def frame():
    """Zero in the middle between the blades at the height of their edge."""
    arm, top = .90, 1.30
    x, z = k.saw(k.NOW)
    with moving("saw_frame", (x, Y, z), swings="saw_frame"):
        for y in (FRONT_CUT - Y, BACK_CUT - Y):
            line = [(-arm - .05, .005), (-arm + .02, .003), (arm - .02, .003), (arm + .05, .005), (arm + .05, .095), (arm - .05, .098), (0, .088), (-arm + .05, .098), (-arm - .05, .095)]
            plate("steel", line, .0045, (0, y, 0), FRONT, edge=.0008)
        for s in (-1, 1):
            # arm: broad where the stretcher meets it, slim at both ends, with a carved head
            side = [(-.026, .02), (-.036, .10), (-.036, .22), (-.030, .30), (-.030, .80), (-.044, .92), (-.044, 1.04), (-.030, 1.14), (-.026, 1.235), (-.034, 1.25), (-.020, 1.272), (0, top)]
            plate("oak", [(p * s, q) for p, q in (side + [(-p, q) for p, q in side[-2::-1]])][::-s], .072, (s * arm, 0, 0), FRONT, edge=.005, grain=1)
            box("gold", (.076, .078, .012), (s * arm, 0, 1.243), edge=.002)
            # iron head for the blades
            wide = BACK_CUT - FRONT_CUT
            box("iron_forged", (.052, wide + .05, .046), (s * arm, 0, .050), edge=.004)
            for t in (-1, 1):
                box("iron_forged", (.060, .022, .100), (s * arm, t * wide / 2 + t * .013, .050), edge=.004)
                nut((s * arm, t * (wide / 2 + .024), .066), towards((0, t, 0)), .020)
                nut((s * arm, t * (wide / 2 + .024), .030), towards((0, t, 0)), .016)
            for q in (.14, .27):
                box("iron_forged", (.082 if q < .2 else .080, .080, .022), (s * arm, 0, q), edge=.002)
            # arms to the nuts: a cross with trunnions on both sides
            sweep("iron_forged", [(s * (arm + .030), 0, k.NUT + .060), (s * (arm + .075), 0, k.NUT + .045), (s * k.APART, 0, k.NUT)], rect(.034, .016), edge=.002)
            sweep("iron_forged", [(s * (arm + .030), 0, k.NUT - .010), (s * k.APART, 0, k.NUT - .006)], rect(.034, .016), edge=.002)
            rod("steel", (s * k.APART, -PAIR + .034, k.NUT), (s * k.APART, PAIR - .034, k.NUT), .011, 12, edge=0)
            lathe("iron_forged", [(0, -.024), (.024, -.022), (.026, 0), (.024, .022), (0, .024)], (s * k.APART, 0, k.NUT), X90, sides=16)
            for t in (-1, 1):
                tube("iron_forged", (s * k.APART, t * PAIR, k.NUT - .012), (s * k.APART, t * PAIR, k.NUT + .012), .038, .030, 20, .0015)
        # stretcher: a shallow pointed bow
        low = [(-arm + .040, .925)] + [(p, .925 + .075 * (1 - abs(p) / .86) ** .8) for p in (-.8, -.6, -.4, -.2, -.05, 0, .05, .2, .4, .6, .8)] + [(arm - .040, .925)]
        up = [(p, q + .062 + .016 * (abs(p) / .86) ** 2) for p, q in low]
        plate("oak", low + up[::-1], .050, turn=FRONT, edge=.005, grain=0)
        lathe("gold", [(0, -.029), (.020, -.029), (.024, -.026), (.024, .026), (.020, .029), (0, .029)], (0, 0, 1.034), X90, sides=6)
        # the rod that draws it taut
        for s in (-1, 1):
            rod("steel", (s * .05, 0, 1.19), (s * (arm + .055), 0, 1.19), .0085, 12, edge=0)
            nut((s * (arm + .032), 0, 1.19), towards((s, 0, 0)), .022)
        for t in (-1, 1):
            box("brass", (.17, .008, .012), (0, t * .016, 1.19), edge=.002)
        for s in (-1, 1):
            lathe("brass", [(.008, -.016), (.021, -.016), (.021, .016), (.008, .016)], (s * .075, 0, 1.19), Y90, sides=6, edge=.002)


def nuts():
    x, z = k.saw(k.NOW)
    i = 0
    for s in (-1, 1):
        for t in (-1, 1):
            i += 1
            with moving(f"saw_nut_{i}", (x + s * k.APART, Y + t * PAIR, z + k.NUT), swings="saw_nut", side=s, row=t):
                gear("bronze", 12, .0052, .010, spokes=0, bore=.0135)
                lathe("bronze", [(.0135, -.030), (.024, -.030), (.027, -.026), (.027, .026), (.024, .030), (.0135, .030)], sides=16)


def connecting_rod():
    place, long = rod_place(k.NOW), k.SAW_ROD
    with moving("saw_rod", place.translation, place.to_3x3().to_4x4(), swings="saw_rod"):
        outline = [(-.026, 0), (-.018, .020), (0, .027), (.018, .021), (.045, .012), (long / 2, .015), (long - .045, .012), (long - .018, .019), (long, .024), (long + .018, .018), (long + .025, 0)]
        plate("iron_forged", outline + [(x, -y) for x, y in outline[-2:0:-1]], .024, edge=.003)
        for x in (0, long):
            lathe("bronze", [(.0125, -.018), (.021, -.018), (.021, .018), (.0125, .018)], (x, 0, 0), sides=16)


def rod_place(u):
    a = k.turn_of(u) + pi
    p = V((k.KX + k.SAW_THROW * math.cos(a), Y, k.KZ + k.SAW_THROW * math.sin(a)))
    s = k.swing(u)
    q = V((SAW - k.APART + k.TAKE * math.sin(s), Y, k.HANG - k.TAKE * math.cos(s)))
    d = (q - p).normalized()
    z = V((0, 1, 0))
    return at(p, Matrix((d, z.cross(d), z)).transposed().to_4x4())


def rough(surface, size, place, front=.010, key=0):
    """A block as it comes from the quarry: its faces broken by the pick, sawn above and below."""
    from mathutils import noise
    x, y, z = size
    shape = bmesh.new()
    bmesh.ops.create_cube(shape, size=1)
    for v in shape.verts:
        v.co = V((v.co.x * x, v.co.y * y, v.co.z * z))
    for i, step in ((0, .11), (1, .11), (2, .10)):
        n = int(size[i] / step)
        for q in range(1, n):
            w = V([float(i == j) for j in range(3)])
            bmesh.ops.bisect_plane(shape, geom=shape.verts[:] + shape.edges[:] + shape.faces[:], dist=1e-5, plane_co=w * (-size[i] / 2 + size[i] * q / n), plane_no=w)
    for v in shape.verts:
        q = noise.noise(v.co * 6 + V((key, 0, 0))) * .6 + noise.noise(v.co * 17 + V((0, key, 0))) * .5
        way = V((0, 0, 0))
        if abs(abs(v.co.x) - x / 2) < 1e-4:
            way += V((math.copysign(1, v.co.x), 0, 0))
        if abs(v.co.y + y / 2) < 1e-4 and front:
            way += V((0, -front / .012, 0))
        v.co += way * (q - .5) * .012
    mesh = bpy.data.meshes.new("rough")
    shape.to_mesh(mesh)
    shape.free()
    return veined(finish(mesh, surface, at(place), .006, rounds=1, sharp=50))


def stone():
    """The block. What is cut off it stands in uncut.py."""
    with moving("block", (SAW, BACK_CUT + .007, BED), goes="block"):
        rough("marble", (LONG, BLOCK, HIGH), (0, BLOCK / 2, HIGH / 2), 0, 3)


def table():
    """What the block stands on north of the track, and the wet house it comes out of."""
    y0, y1 = -1.755, -.50
    for x in (-.62, -.21, .21, .62):
        box("steel", (.05, y1 - y0, .030), (SAW + x, (y0 + y1) / 2, BED - .015), edge=.004)
    for y in (y0 + .05, y1 - .05):
        box("iron_cast", (1.56, .07, .11), (SAW, y, BED - .085), edge=.006)
        for s in (-1, 1):
            out = .72 if s > 0 else -.36           # the west legs stand clear of the climbing trough
            post = [(-.075, 0), (.075, 0), (.070, .03), (.040, .07), (.030, .20), (.026, .80), (.034, .90), (.075, .93)]
            plate("iron_cast", [(-.075, .93), (-.034, .90), (-.026, .80), (-.030, .20), (-.040, .07), (-.070, .03)] + post, .06, (SAW + out, y, FLOOR), FRONT, edge=.006)
            lathe("gold", [(.030, -.012), (.046, -.012), (.050, 0), (.046, .012), (.030, .012)], (SAW + out, y, FLOOR + .55), sides=4, turn=turned(0, 0, pi / 4))
    # the house: oak on an iron frame, its roof one more small hood, leather strips before the opening
    a, b, w, low, spring = -1.24, -.46, .88, BED - .20, 1.86
    peak = .93
    sharp = (peak ** 2 + w ** 2) / (2 * w) / (2 * w)
    line = pointed(2 * w, spring, 10, sharp)
    for y in (a, b):
        hole = flat([(-w + .070, BED + .01), (w - .070, BED + .01)] + [(x * (1 - .070 / w), z - .055) for x, z in line[::-1]]) if y == a else None
        plate("oak", flat([(-w, low), (w, low)] + line[::-1]), .045, (SAW, y, 0), FRONT, holes=[hole] if hole else (), edge=.005, grain=1)
        beaded((SAW, y - .024, 0), None, [(-w, low)] + line + [(w, low)], .009)
    for s in (-1, 1):
        for i in range(5):
            z0 = low + (spring - low) * i / 5
            box("oak", (.028, b - a, (spring - low) / 5 - .003), (SAW + s * (w - .016), (a + b) / 2, z0 + (spring - low) / 10), edge=.003, grain=1)
    for i in range(len(line) - 1):
        (x0, z0), (x1, z1) = line[i], line[i + 1]
        d = V((x1 - x0, z1 - z0))
        box("lead", (d.length + .004, b - a + .10, .012), (SAW + (x0 + x1) / 2, (a + b) / 2, (z0 + z1) / 2 + .010), turned(0, -math.atan2(d.y, d.x), 0), edge=.002, grain=1)
    sweep("gold", [(SAW, a - .06, spring + peak + .022), (SAW, b + .06, spring + peak + .022)], .016, round_=0)
    n = 11
    for i in range(n):
        x = -w + .085 + (2 * w - .17) * (i + .5) / n
        top = spring - .05 + math.sqrt(max(0, (w * 2 * sharp) ** 2 - (abs(x) + w * 2 * sharp - w) ** 2)) * .97
        z = min(top - .05, BED + HIGH + .012)
        box("leather", ((2 * w - .17) / n - .004, .005, top - z), (SAW + x, a + .030 + .006 * (i % 2), (top + z) / 2), edge=.001)


def water():
    """The copper box with sand and water on the cross beam, and its two spouts."""
    with placed((SAW, Y, 0)):
        stack("copper_old", [(.030, 3.44), (.006, 3.54), (0, 3.55), (0, 3.70), (-.008, 3.71), (-.008, 3.725), (0, 3.73)], .34, .26, edge=.003)
        for s in (-1, 1):
            rod("iron_forged", (s * .15, 0, 3.65), (s * .15, 0, 3.90), .008, 10, edge=0)
            y = s * (BACK_CUT - FRONT_CUT) / 2
            sweep("copper", [(0, s * .06, 3.47), (0, s * .075, 3.34), (0, y + s * .06, 3.10), (0, y + s * .065, 2.75), (0, y + s * .03, 2.45), (0, y, 2.36)], .010, round_=1)
            lathe("brass", [(.009, -.012), (.017, -.012), (.017, .012), (.009, .012)], (0, y + s * .0645, 2.80), sides=12)
            sweep("brass", [(-.025, y + s * .064, 2.80), (.025, y + s * .064, 2.80)], .004, round_=0)


def make():
    x0, x1 = LINES[2] + .10, LINES[3] - .10
    girder(x0, x1, Y, 3.80, 4.06, .16)
    for s in (-1, 1):                                               # eyes for the pins of the screws
        for t in (-1, 1):
            y = Y + t * (PAIR + .045)
            plate("iron_forged", [(-.045, .082), (-.045, .070), (-.022, .02)] + [(.022 * math.cos(a), .022 * math.sin(a)) for a in (pi + pi * i / 8 for i in range(9))] + [(.022, .02), (.045, .070), (.045, .082)], .020, (SAW + s * k.APART, y, k.HANG), FRONT, holes=[circle(.0142, 14)], edge=.002)
    screws()
    frame()
    nuts()
    connecting_rod()
    stone()
    table()
    water()


from carving_shop.slim import lighten  # noqa: E402
make = lighten(make)
