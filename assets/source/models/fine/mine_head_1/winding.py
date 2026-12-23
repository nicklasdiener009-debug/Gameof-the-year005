"""What the force goes through: drive shaft, lay shaft, great gear, rod, rack, rope wheel with its ropes, the two buckets,
and what hangs on the great axle: brake and bell."""
from mathutils import Matrix

from hearth.drive import bolt
from mine_head_1 import moves
from mine_head_1.frame import MID_X, PLANES, RAIL_Y, SPIN, TRACK_Y
from mine_head_1.laws import *
from parts.machine import *

BRAKE_Y = -.80
PIECE, PIECES, FIXED = .80, 7, .64                      # the rope above a bucket: lengths of it, so that it can go up without stretching
LAY_TWIST = .16                             # metres in which its strands go round once


def node(name, **does):
    """A moving part whose place comes from laws.py: built round its own middle, set where it stands at T 0. Without a word
    in its extras a node would count as still."""
    does["law"] = "mine_head_1"
    here = moves.special(name, does, Matrix()).at(0)[0]
    return moving(name, here.translation, here.to_3x3().to_4x4(), **does)


def rope(points, radius, turns, sides=9):
    """A rope of three strands along these points."""
    section = [(q * math.cos(a), q * math.sin(a)) for a in (2 * pi * i / sides for i in range(sides)) for q in (radius * (.93 + .10 * math.cos(3 * a)),)]
    return drawn("rope", points, section, lambda t: 1, lambda t: 2 * pi * turns * t)


# ------------------------------------------------------------------------------------------------ on the ground

def shafts():
    with moving("main_shaft", (0, 0, SHAFT), spin="x", ratio=-1.0):
        shaft(3.5, (-3.265, -.78, .78, 3.265))
        bevel("iron_forged", 16, 32, .014, (0, 0, 0), (1, 0, 0), (0, -1, 0), bore=.044, hub=.064)
        # the eccentric that works the gate of the chute
        with placed((ECC_X, 0, 0), YZ):
            plate("iron_forged", circle(.158, 40, (0, ECC)), .040, holes=[circle(.046, 24)], edge=.003)
            for k in (-1, 1):
                tube("iron_forged", (0, 0, k * .031 - .012), (0, 0, k * .031 + .012), .070, .046, 24, .002)
            wedge((0, -.052, 0), (0, 0, 1), (0, 1, 0), .090, .016, .010)
    for x in (-3.265, 3.265):
        stand(x, 0, braced=True, sign=False)
    for x in (-.78, .78):
        stand(x, 0, braced=False, sign=False)
    with moving("lay_shaft", (0, 0, SHAFT), spin="y", ratio=LAY):
        bevel("bronze", 32, 16, .014, (0, 0, 0), (0, -1, 0), (1, 0, 0), gap=True, bore=.030, hub=.070)
        lathe("steel", [(0, .080), (.030, .080), (.032, .083), (.032, 2.175), (.028, 2.180), (0, 2.180)], (0, 0, 0), X90, sides=28)
        gear("iron_forged", SMALL, MODULE, .078, (0, GEAR_Y, 0), SPIN, spokes=0, hub=.062, bore=.031, phase=pi / 12)
        for y in (-.525, -.675, -1.725, -1.875):
            collar(0, y, 0, (0, 1, 0), .032, .022, .012)
    # great gear with the crank pin
    with moving("great_gear", (0, GEAR_Y, CRANK_Z), spin="y", ratio=CRANK):
        gear("iron_forged", GREAT, MODULE, .055, (0, 0, 0), SPIN, spokes=6, hub=.115, bore=.029, rim=.052)
        lathe("steel", [(0, -1.60), (.026, -1.60), (.030, -1.596), (.030, .062), (.026, .066), (0, .066)], (0, 0, 0), SPIN, sides=28)
        for y in (.225, 1.425, 1.575):
            collar(0, y, 0, (0, 1, 0), .030, .022, .012)
        pin = (THROW * math.sin(START), THROW * math.cos(START))
        far = V(pin).normalized()
        front = -.0275
        plate("iron_forged", hull([(0, 0, .085), (*pin, .058)], 12), .020, (0, front - .010, 0), FRONT, holes=[circle(.030, 28)], edge=.003)
        for r in (.20, .33):
            for s in (-1, 1):
                rivet((far.x * r - far.y * s * .035, front - .020, far.y * r + far.x * s * .035), towards((0, -1, 0)), .013)
        a0 = math.atan2(-far.y, -far.x)                          # a weight that holds rod and rack in balance
        ring = [(q * math.cos(a0 + b), q * math.sin(a0 + b)) for q, line in ((.605, [-.42 + .84 * i / 12 for i in range(13)]), (.40, [.36 - .72 * i / 12 for i in range(13)])) for b in line]
        plate("iron_forged", ring, .034, (0, front - .017, 0), FRONT, edge=.005)
        for b in (-.26, 0, .26):
            bolt((.50 * math.cos(a0 + b), front - .034, .50 * math.sin(a0 + b)), towards((0, -1, 0)), .024)
        y = RACK_Y - GEAR_Y
        lathe("steel", [(0, 0), (.024, 0), (.024, -y - front * -1 + .030), (.021, -y - front * -1 + .033), (0, -y - front * -1 + .033)], (pin[0], front, pin[1]), X90, sides=24)
        lathe("iron_forged", [(.022, 0), (.040, 0), (.040, .010), (.030, .016), (.022, .016)], (pin[0], y - .024, pin[1]), X90, sides=20)
    with node("rod"):
        half = [(-.020, .050), (-.024, .20), (-.036, ROD * .30), (-.040, ROD * .5), (-.036, ROD * .70), (-.024, ROD - .20), (-.020, ROD - .045)]
        plate("iron_forged", [(-x, z) for x, z in half[::1]] + half[::-1], .026, (0, 0, 0), FRONT, edge=.004)
        for z, r in ((0, .056), (ROD, .046)):
            tube("iron_forged", (0, -.019, z), (0, .019, z), r, .031 if z == 0 else .026, 32, .003)
            tube("bronze", (0, -.021, z), (0, .021, z), .032 if z == 0 else .027, .0245 if z == 0 else .0165, 28, .0015)
        for z in (.11, ROD - .11):
            box("iron_forged", (.056, .034, .030), (0, 0, z), edge=.003)


def rack_():
    p = pi * RACK_M
    n = 6
    back, root, face = RACK_R + .112, RACK_R + 1.25 * RACK_M, RACK_R - RACK_M
    with node("rack"):
        line = [(back, -1.06), (back, 1.00), (back - .030, 1.03), (root + .012, 1.03), (root, 1.00)]
        for k in range(n - 1, -n - 1, -1):
            c = (k + .5) * p
            for z, x in ((.31 * p, root), (.25 * p, RACK_R + .3 * RACK_M), (.17 * p, RACK_R - .5 * RACK_M), (.115 * p, face), (-.115 * p, face), (-.17 * p, RACK_R - .5 * RACK_M), (-.25 * p, RACK_R + .3 * RACK_M), (-.31 * p, root)):
                line.append((x, c + z))
        line.append((root, -1.06))
        plate("iron_forged", line[::-1] if area(line) < 0 else line, .050, (0, 0, 0), FRONT, edge=.002)
        for s in (-1, 1):                                         # two cheeks lead over to the middle, where the rod takes hold
            plate("iron_forged", hull([(0, JOINT, .042), (.268, -1.045, .034), (.268, -.96, .030)], 10), .012, (0, s * .0312, 0), FRONT, holes=[circle(.0165, 20, (0, JOINT))], edge=.003)
            for z in (-1.02, -.975):
                rivet((.268, s * .0372, z), towards((0, s, 0)), .011)
        rod("steel", (0, -.048, JOINT), (0, .048, JOINT), .016, 20)
        for s in (-1, 1):
            lathe("iron_forged", [(0, 0), (.026, 0), (.026, .006), (.016, .011), (0, .011)], (0, s * .038, JOINT), towards((0, s, 0)), sides=16)
    # its guides, on a forged plate on the south crown block
    y0 = PLANES[0] - .0875
    plate("iron_forged", [(.115, 5.945), (.235, 5.86), (.375, 5.86), (.385, 6.0), (.375, 6.30), (.360, 6.78), (.300, 6.83), (.240, 6.78), (.232, 6.235), (.115, 6.205)], .014, (0, y0 - .007, 0), FRONT, edge=.003)
    for x, z in ((.150, 5.985), (.150, 6.165), (.196, 6.10)):
        bolt((x, y0 - .014, z), towards((0, -1, 0)), .020)
    for z in (5.90, 6.72):
        a, b = y0 - .013, RACK_Y - .026
        box("iron_forged", (.034, a - b + .012, .066), (back + .018, (a + b - .012) / 2, z), edge=.003)
        box("bronze", (.070, .012, .060), (back - .034, RACK_Y + .032, z), edge=.002)
        box("bronze", (.070, .010, .060), (back - .034, RACK_Y - .031, z), edge=.002)
        plate("iron_forged", [(-.080, -.030), (.040, -.030), (.040, .030), (-.080, .030), (-.095, 0)], .010, (back, RACK_Y - .0415, z), FRONT, edge=.002)
        nail((back + .020, RACK_Y - .0465, z), (0, -1, 0), .018)
        box("iron_forged", (.028, a - RACK_Y - .036, .040), (back - .034, (a + RACK_Y + .036) / 2, z), edge=.002)
    # a roller takes the thrust of the teeth
    z = AXLE
    rod("steel", (back + .042, y0, z), (back + .042, RACK_Y - .050, z), .012, 16)
    tube("bronze", (back + .042, RACK_Y - .028, z), (back + .042, RACK_Y + .028, z), .0415, .012, 28, .003)
    for y in (RACK_Y - .040, RACK_Y + .040):
        plate("iron_forged", hull([(back + .042, z, .024), (back + .052, z + .10, .016)], 8), .008, (0, y, 0), FRONT, edge=.002)
    box("iron_forged", (.022, y0 - RACK_Y + .046, .022), (back + .052, (y0 + RACK_Y - .046) / 2, z + .10), edge=.002)


# ------------------------------------------------------------------------------------------------ rope wheel

def rope_wheel():
    with node("rope_wheel"):
        south, north = -1.085, 1.035
        lathe("steel", [(0, south), (.036, south), (.040, south + .004), (.040, north - .004), (.036, north), (0, north)], (0, 0, 0), towards((0, 1, 0)), sides=32)
        n = 12
        for i in range(n):                                        # felloes, spokes, and pointed arches of iron between them
            a, step = 2 * pi * i / n, 2 * pi / n
            with placed((0, 0, 0), turned(0, -a, 0)):
                lathe("oak", [(.945, -.168), (1.076, -.168), (1.076, .168), (.945, .168), (.945, -.168)], (0, 0, 0), SPIN, sides=5, start=-step / 2 + .0012, end=step / 2 - .0012, edge=.002)
                timber("oak", (.120, 0, 0), (.947, 0, 0), .078, .056, .010, .07)
                for s in (-1, 1):
                    band_ = [(.940, -.050), (.957, -.066), (.957, .066), (.940, .050), (.895, .036), (.835, .0), (.895, -.036)]
                    plate("iron_forged", band_, .006, (0, s * .042, 0), FRONT, edge=.0015)
                    for x in (.88, .93):
                        rivet((x, s * .045, 0), towards((0, s, 0)), .009)
                    line = []
                    for k in range(11):
                        t = pi / 3 * k / 10
                        r, b = .52 + .42 * math.sin(t) / math.sin(pi / 3), s * step / 2 * (1 - math.cos(t)) / .5
                        line.append((r * math.cos(b), 0, r * math.sin(b)))
                    line[0] = (line[0][0], 0, s * .024)
                    sweep("iron_forged", line, [(-.006, -.017), (.006, -.017), (.006, .017), (-.006, .017)], edge=.0015, rounds=1)
        for s in (-1, 1):
            tube("iron_forged", (0, s * .180 - .007, 0), (0, s * .180 + .007, 0), 1.160, 1.000, 96, .003)
            for i in range(24):
                a = 2 * pi * (i + .5) / 24
                rivet((1.036 * math.cos(a), s * .187, 1.036 * math.sin(a)), towards((0, s, 0)), .012)
            lathe("iron_forged", [(.039, .036), (.200, .036), (.206, .041), (.206, .048), (.110, .060), (.086, .078), (.082, .125), (.074, .132), (.039, .132)], (0, 0, 0), towards((0, s, 0)), sides=40)
            for i in range(12):
                a = 2 * pi * i / 12
                bolt((.165 * math.cos(a), s * .052, .165 * math.sin(a)), towards((0, s, 0)), .020)
            wedge((.041, s * .105, 0), (0, 1, 0), (1, 0, 0), .090, .018, .010)
            for k in range(3):                                    # its rope, wound on three times
                y = s * (APART + .050 * k)
                steps, turns_ = 210, round(2 * pi * ROPE_R / LAY_TWIST)
                rope([(ROPE_R * math.cos(2 * pi * i / steps), y, ROPE_R * math.sin(2 * pi * i / steps)) for i in range(steps + 1)], ROPE, turns_)
        # the pinion for the rack
        gear("bronze", RACK_TEETH, RACK_M, .072, (0, RACK_Y - YB, 0), SPIN, spokes=0, hub=.085, bore=.039)
        lathe("iron_forged", [(.039, 0), (.066, 0), (.066, .012), (.058, .018), (.039, .018)], (0, RACK_Y - YB + .060, 0), towards((0, 1, 0)), sides=24)
        wedge((0, south + .012, .0), (0, 0, 1), (0, 1, 0), .110, .016, .008)
        # the brake drum and the arm that works the bell
        y = BRAKE_Y - YB
        lathe("iron_forged", [(.039, y - .050), (.075, y - .050), (.080, y - .044), (.080, y - .012), (.262, y - .010), (.262, y - .044), (.272, y - .044), (.272, y + .044), (.262, y + .044), (.262, y + .010), (.080, y + .012), (.080, y + .044), (.075, y + .050), (.039, y + .050)], (0, 0, 0), towards((0, 1, 0)), sides=64)
        y = BELL[1] - YB
        plate("iron_forged", hull([(0, 0, .062), (0, STRIKER, .017)], 10), .014, (0, y, 0), FRONT, holes=[circle(.0395, 24)], edge=.002)
        rod("steel", (0, y - .020, STRIKER), (0, y + .020, STRIKER), STRIKE_R, 16)


# ------------------------------------------------------------------------------------------------ buckets

BOTTOM, BRIM, LOWER, UPPER = .030, .740, .330, .402       # a bucket: heights above the hinge, radius below and above
MID = LANE - HINGE


def around(z):
    return LOWER + (UPPER - LOWER) * (z - BOTTOM) / (BRIM - BOTTOM)


def bail(s):
    """The forged frame that hangs on the rope, slides on the rails and carries the hinge of the bucket."""
    with node(f"bail_{'east' if s > 0 else 'west'}", side=s):
        half = .520
        rod("iron_forged", (s * .440, -half, -.002), (s * .440, half, -.002), .014, 12)             # the bucket sits on this
        for q in (-1, 1):
            y = q * half
            plate("iron_forged", hull([(0, 0, .027), (s * .440, 0, .025)], 10), .016, (0, y, 0), FRONT, holes=[circle(.0125, 16)], edge=.002)
            sweep("iron_forged", bent([(s * .012, y, .010), (s * .10, y, .20), (s * (MID - .012), y, .46)], .25, 6), [(-.006, -.013), (.006, -.013), (.006, .013), (-.006, .013)], edge=.0015, rounds=1)
            for z in (.0, .64):                                   # shoes that run on the rail
                box("iron_forged", (.086, .012, .110), (s * MID, q * (RAIL_Y - .0215), z + .055), edge=.002)
                for t in (-1, 1):
                    box("bronze", (.011, .030, .105), (s * MID + t * .0345, q * (RAIL_Y - .007), z + .055), edge=.002)
                for t in (.02, .09):
                    rivet((s * MID, q * (half - .010), z + t), towards((0, -q, 0)), .008)
        inner = [(-half + .010, -.02)] + pointed(2 * half - .020, .62, 14, .95) + [(half - .010, -.02)]
        outer = [(-half - .012, -.02)] + outward(pointed(2 * half - .020, .62, 14, .95), .022) + [(half + .012, -.02)]
        plate("iron_forged", outer + inner[::-1], .040, (s * MID, 0, 0), YZ, edge=.003)
        top = tip(2 * half - .020, .62, .95)
        plate("iron_forged", [(-.050, top - .055), (0, top - .085), (.050, top - .055), (.030, top + .015), (.022, top + .050), (0, top + .062), (-.022, top + .050), (-.030, top + .015)], .050, (s * MID, 0, 0), YZ, holes=[circle(.013, 14, (0, top + .030))], edge=.003)
        # shackle, thimble, and the rope laid back and bound
        z = top + .030
        sweep("iron_forged", [(s * MID + .044 * math.cos(a), 0, z + .010 + .044 * math.sin(a) * (1 if math.sin(a) < 0 else 1.5)) for a in (2 * pi * i / 20 for i in range(20))], .009, closed=True, round_=1)
        high = EYE - z
        c = z + .062
        rope([(s * MID + .032 * math.sin(a), 0, c + .034 - .046 * math.cos(a)) for a in (2.6 * (2 * i / 20 - 1) for i in range(21))], ROPE * .85, 1)
        lathe("rope", [(.018, EYE - .055), (.036, EYE - .050), (.038, EYE - .04), (.036, EYE + .075), (.027, EYE + .095), (.020, EYE + .10)], (s * MID, 0, 0), sides=16)
        rope([(s * MID, 0, EYE - .03 + (FIXED + .03) * i / 25) for i in range(26)], ROPE, FIXED / LAY_TWIST)


def bucket(s):
    with node(f"bucket_{'east' if s > 0 else 'west'}", side=s):
        with placed((s * MID, 0, 0)):
            n, thick = 16, .028
            for i in range(n):
                a = 2 * pi * i / n
                lathe("oak", [(LOWER - thick, BOTTOM), (LOWER, BOTTOM), (UPPER, BRIM), (UPPER - thick, BRIM), (LOWER - thick, BOTTOM)], sides=3, start=a + .0045, end=a + 2 * pi / n - .0045, edge=.004, rounds=1)
            lathe("oak_dark", [(0, BOTTOM + .015), (LOWER - .010, BOTTOM + .015), (LOWER - .010, BOTTOM + .050), (0, BOTTOM + .050)], sides=32)
            for z, w in ((BOTTOM + .040, .050), (.270, .042), (.510, .042)):
                r0, r1 = around(z - w / 2), around(z + w / 2)
                lathe("iron_forged", [(r0 - .004, z - w / 2), (r0 + .006, z - w / 2), (r1 + .006, z + w / 2), (r1 - .004, z + w / 2)], sides=40, edge=.0015)
                for i in range(8):
                    a = pi / 8 + pi / 4 * i
                    rivet(((around(z) + .005) * math.cos(a), (around(z) + .005) * math.sin(a), z), towards((math.cos(a), math.sin(a), 0)), .010)
            lathe("iron_forged", [(UPPER - thick - .006, BRIM - .035), (UPPER - thick - .006, BRIM + .008), (UPPER + .009, BRIM + .008), (UPPER + .009, BRIM - .035), (UPPER - .001, BRIM - .040)], sides=48, edge=.0015)
        # two straps from the hinge up the side that pours, and under the bottom to the far side
        for y in (-.115, .115):
            off = lambda r: math.sqrt(r * r - y * y)
            side = [(s * (MID - off(around(z) + .010)), y, z) for z in (BOTTOM + .01, .18, .36, .54, BRIM - .02)]
            sweep("iron_forged", [(s * .012, y, .008)] + side, [(-.018, -.004), (.018, -.004), (.018, .004), (-.018, .004)], edge=.0015, rounds=1)
            tube("iron_forged", (0, y - .024, 0), (0, y + .024, 0), .0235, .0130, 24, .002)
            box("iron_forged", (.54, .036, .008), (s * .300, y, BOTTOM - .005), edge=.0015)
            for z in (.16, .39, .60):
                rivet((s * (MID - off(around(z) + .015)), y, z), towards((-s, 0, .0)), .010)
        # the hinge goes through the eyes of the frame; outside them a crank on each end has the roller for the track
        rod("steel", (0, -.550, 0), (0, .550, 0), .0125, 16)
        x, z = ROLLER
        for q in (-1, 1):
            plate("iron_forged", hull([(0, 0, .028), (s * x, z, .021)], 10), .010, (0, q * .541, 0), FRONT, edge=.002)
            wedge((s * .012, q * .549, .012), (s, 0, .4), (0, q, 0), .040, .010, .005)
            rod("steel", (s * x, q * .536, z), (s * x, q * (TRACK_Y + .012), z), .0110, 16)
            tube("bronze", (s * x, q * (TRACK_Y - .012), z), (s * x, q * (TRACK_Y + .010), z), .0265, .011, 24, .002)
            for y in (.060, .170, .270):                          # keys that hold the bucket's eyes on the hinge
                collar(0, q * y, 0, (0, 1, 0), .0125, .014, .008)


def lump_shape(rnd, size):
    shape = bmesh.new()
    bmesh.ops.create_cube(shape, size=2.6)
    ways, tries = [], 0
    while len(ways) < 11:
        tries += 1
        n = V((rnd.gauss(0, 1), rnd.gauss(0, 1), rnd.gauss(0, 1))).normalized()
        if all(n.dot(m) < .42 + tries * .004 for m in ways):
            ways.append(n)
            bmesh.ops.bisect_plane(shape, geom=shape.verts[:] + shape.edges[:] + shape.faces[:], plane_co=n * rnd.uniform(.80, .98), plane_no=n, clear_outer=True)
            bmesh.ops.holes_fill(shape, edges=[e for e in shape.edges if e.is_boundary], sides=0)
    bmesh.ops.remove_doubles(shape, verts=shape.verts, dist=.16)
    bmesh.ops.dissolve_limit(shape, angle_limit=.10, verts=shape.verts, edges=shape.edges)
    for v in shape.verts:
        v.co *= size * min(1, 1.06 / v.co.length)
    bmesh.ops.recalc_face_normals(shape, faces=shape.faces)
    mesh = bpy.data.meshes.new("part")
    shape.to_mesh(mesh)
    shape.free()
    return mesh


def ore():
    """Twelve lumps that ride, fall and slide, and three more on the belt for the film."""
    def one():                                                    # all alike: a lump on the belt takes the place of one from the chute
        finish(lump_shape(random.Random(5), LUMP), "stone_cut", edge=.010, rounds=2, sharp=12)
    for s in (-1, 1):
        for i in range(6):
            with node(f"ore_{'east' if s > 0 else 'west'}_{i + 1}", side=s, number=i):
                one()
    for i in range(3):
        with node(f"goods_{i + 1}", number=i):
            one()


def ropes():
    for s in (-1, 1):
        for i in range(PIECES):
            with node(f"rope_{'east' if s > 0 else 'west'}_{i + 1}", side=s, above=round(FIXED + PIECE * i, 4), length=PIECE):
                rope([(0, 0, PIECE * k / 30) for k in range(31)], ROPE, PIECE / LAY_TWIST)


# ------------------------------------------------------------------------------------------------ brake and bell

def brake():
    """An iron band lined with leather lies round the drum. Its ends are drawn together by a lever; the line hangs by the post."""
    y, r = BRAKE_Y, .276
    a0, a1 = -pi / 2 + .30, 3 * pi / 2 - .30
    line = [(r * math.cos(a), r * math.sin(a)) for a in (a0 + (a1 - a0) * i / 48 for i in range(49))]
    flat_ = lambda w, h: [(-w, -h), (w, -h), (w, h), (-w, h)]
    sweep("leather", [(p * (r + .003) / r, y, AXLE + q * (r + .003) / r) for p, q in line], flat_(.032, .003), edge=0)
    ends = [(line[0][0] - .012, line[0][1] - .070)], [(line[-1][0] + .012, line[-1][1] - .070)]
    outer = [(p * (r + .009) / r, q * (r + .009) / r) for p, q in line]
    sweep("iron_forged", [(p, y, AXLE + q) for p, q in ends[0] + outer + ends[1]], flat_(.003, .034), edge=.001, rounds=1)
    z = AXLE + ends[0][0][1]
    x0, x1 = ends[1][0][0], ends[0][0][0]
    lever = hull([(x0, z, .020), (x1, z, .026), (x1 + .12, z - .012, .017)], 8)
    plate("iron_forged", lever, .014, (0, y, 0), FRONT, edge=.002)
    plate("iron_forged", [(x1 + .08, z - .029), (1.50, z - .095), (1.525, z - .085), (1.52, z - .068), (x1 + .08, z + .010)], .014, (0, y, 0), FRONT, edge=.002)
    rod("steel", (x1, y - .045, z), (x1, PLANES[1] - .080, z), .012, 16)                         # its pivot, held by the crown block
    rod("steel", (x0, y - .042, z), (x0, y + .042, z), .009, 12)
    plate("iron_forged", hull([(x1, z, .026), (x1 + .02, z + .13, .034)], 8), .010, (0, PLANES[1] - .092, 0), FRONT, edge=.002)
    for t in (.10, .15):
        bolt((x1 + .02, PLANES[1] - .097, z + t), towards((0, -1, 0)), .016)
    x = 1.505
    low = 1.38
    sweep("rope", [(x, y, z - .085), (x, y, 4.4), (x + .004, y, 3.0), (x, y, low)], .0085, edge=0, round_=1)
    lathe("oak_dark", [(0, low - .13), (.014, low - .125), (.021, low - .09), (.016, low - .03), (.012, low), (0, low + .002)], (x, y, 0), sides=14)
    lathe("rope", [(.006, z - .125), (.013, z - .12), (.013, z - .085), (.006, z - .08)], (x, y, 0), sides=10)


def bell():
    """Two strokes in every round, when a bucket is at the top: the arm on the axle rocks the cross bar of the clapper."""
    x, y, z = BELL[0], BELL[1], CLAP
    crown, mouth_ = z - .085, z - .345
    lathe("bronze", [(0, crown - .012), (.036, crown - .014), (.050, crown - .030), (.058, crown - .10), (.078, mouth_ + .070), (.112, mouth_ + .012), (.120, mouth_ + .004), (.130, mouth_), (.136, mouth_ + .010), (.124, mouth_ + .036), (.094, mouth_ + .090),
                     (.076, crown - .10), (.068, crown - .030), (.054, crown - .004), (.030, crown), (0, crown)], (x, y, 0), sides=48)
    lathe("bronze", [(.0935, mouth_ + .092), (.0985, mouth_ + .094), (.0965, mouth_ + .102), (.0905, mouth_ + .104)], (x, y, 0), sides=48)
    for q in (-1, 1):
        plate("iron_forged", hull([(0, z, .022), (0, crown + .012, .034)], 8), .008, (x, y + q * .036, 0), FRONT, edge=.0015)
    box("iron_forged", (.090, .092, .012), (x, y, crown + .005), edge=.002)
    rod("steel", (x, y - .046, z), (x, y + .046, z), .008, 12)
    for s in (-1, 1):
        sweep("iron_forged", bent([(s * .13, PLANES[1] + .094, 5.97), (s * .13, y - .14, 5.97 + .05), (s * .030, y - .037, crown + .006)], .05, 5), [(-.012, -.005), (.012, -.005), (.012, .005), (-.012, .005)], edge=.0015, rounds=1)
        plate("iron_forged", hull([(0, -.03, .018), (0, .03, .018)], 6), .008, (s * .13, PLANES[1] + .0915, 5.97), FRONT, edge=.0015)
        nail((s * .13, PLANES[1] + .0955, 6.0), (0, 1, 0), .014)
    with node("clapper"):
        plate("iron_forged", [(-.150, -.012), (.150, -.012), (.155, -.006), (.150, 0), (-.150, 0), (-.155, -.006)], .030, (0, 0, 0), FRONT, edge=.001)
        lathe("iron_forged", [(0, -.318), (.012, -.314), (.021, -.296), (.016, -.276), (.006, -.262), (.005, -.012), (0, -.012)], sides=14)
        tube("iron_forged", (0, -.020, 0), (0, .020, 0), .014, .008, 16, .001)


def make():
    shafts()
    rack_()
    rope_wheel()
    for s in (-1, 1):
        bail(s)
        bucket(s)
    ropes()
    ore()
    brake()
    bell()
