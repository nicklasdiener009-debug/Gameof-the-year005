"""The tripwire with bells: two cleft oak stakes, a twisted wire at ankle height, three small bells.

How it runs: in the west the wire goes under a roller and up onto a drum; a ratchet of twelve teeth and a click keep it
taut, a cross key winds it. In the east it holds the lower end of a lever that hangs in a forged arm. A coiled spring draws
that end the other way, to the stake. A foot against the wire pulls the lever over, the spring throws it back, and the
head of the lever shakes three curls of flat steel with a bell on each, which go on trembling for a while.

Everything lies in one upright plane before the stakes, y LINE. Seen from half a metre: every part has its true size, the
wire three strands, a bell 34 mm across. All three states together stay under 12,000 triangles.

States: ready; ringing (lever, spring, wire and bells move, see moves.py); cut (the wire lies in two loose curls, the
spring has pulled itself together and drawn the lever over)."""
import kit
from kit import *
from hearth.drive import hull
from parts.shared import flat as clean

POST = 1.945
LINE = -.052
WIRE = .170                             # height of the wire's middle
ROLL = (-1.882, WIRE + .0135)           # the roller, x and z
DRUM = (-1.9165, .322)
PIVOT = (1.752, .336)                   # the lever hangs here
ARM = PIVOT[1] - WIRE                   # from there down to the wire
HEAD = .082                             # and up to the bar with the curls
HOOK = 1.918                            # where the spring holds on to the stake
GONE = 17.0                             # degrees the lever leans when the wire is cut
SEATS = (-.072, 0, .072)                # the curls on the bar
STATES = "ready ringing cut"


def lathe(surface, profile, place=(0, 0, 0), turn=None, sides=12, edge=0, **more):
    return kit.lathe(surface, profile, place, turn, sides, edge, **more)


def plate(*a, **more):
    return kit.plate(*a, **{"rounds": 1, "edge": .0008, **more})


def front(x, z, y=0.0):
    """Drawn x to the right, y up, z towards the south."""
    return placed((x, LINE - y, z), X90)


def stake(s, cleft, high):
    """Cleft, not sawn: five uneven faces that taper a little. An iron shoe with a tread carries it, a ring holds its head."""
    rings = []
    for z, k, lean_ in ((.052, .90, 0), (.075, 1.0, 0), (.20, .985, .0012), (.33, .97, -.0008), (high - .016, .95, .001), (high, .80, .001)):
        rings.append([(x * k + lean_ + dice().uniform(-.0009, .0009), y * k, z) for x, y in cleft])
    n = len(cleft)
    faces = [(i * n + q, i * n + (q + 1) % n, (i + 1) * n + (q + 1) % n, (i + 1) * n + q) for i in range(len(rings) - 1) for q in range(n)]
    faces += [tuple(range(n - 1, -1, -1)), tuple(range(n * (len(rings) - 1), n * len(rings)))]
    with placed((s * POST, 0, 0)):
        finish(raw([p for r in rings for p in r], faces), "oak", edge=.0018, rounds=1, grain=2, sharp=20)
        # ring round the head, driven on hot
        z = high - .040
        sweep("iron_forged", [(x * .985, y * .985, z) for x, y in cleft], [(-.0010, -.009), (.0022, -.009), (.0022, .009), (-.0010, .009)], closed=True)
        # shoe: two cheeks that end in a point, a socket, the tread, the spike that goes into the ground
        for f in (-1, 1):
            y = f * .0315
            shape = [(-.019, 0), (.019, 0), (.019, .050), (.008, .066), (0, .108), (-.008, .066), (-.019, .050)]
            plate("iron_forged", shape, .0035, (0, y, .030), X90)
            for q in (.028, .074):
                stud((0, y + f * .0016, .030 + q), (0, f, 0), .0046)
        kit.lathe("iron_forged", [(0, .026), (.034, .028), (.044, .036), (.046, .060), (.041, .060), (.030, .044), (0, .044)], (0, 0, 0), turned(0, 0, pi / 4), 4, .0010, rounds=1)
        box("iron_forged", (.094, .022, .0065), (-s * .014, 0, .0275), edge=.0012, rounds=1)          # a tread for the heel
        kit.lathe("iron_forged", [(0, 0), (.011, 0), (.017, .026), (0, .026)], (0, 0, 0), turned(0, 0, pi / 4), 4, .0008, rounds=1)
        for i in range(5):                          # the earth it was trodden into
            a = i * 1.257 + dice().uniform(-.3, .3)
            clod(.034 * math.cos(a), .034 * math.sin(a), dice().uniform(.017, .026))


def clod(x, y, size):
    shape = bmesh.new()
    bmesh.ops.create_icosphere(shape, subdivisions=1, radius=1)
    for v in shape.verts:
        v.co = V((x + v.co.x * size * dice().uniform(.8, 1.2), y + v.co.y * size * dice().uniform(.8, 1.2), max(0, v.co.z * size * .52)))
    mesh = bpy.data.meshes.new("part")
    shape.to_mesh(mesh)
    shape.free()
    finish(mesh, "cobble", edge=0)


def stud(place, way, r, surface="iron_forged"):
    kit._repeat(("stud", r, surface), lambda: kit.lathe(surface, [(r, 0), (r * .8, r * .5), (0, r * .75)], sides=6), at(place, towards(way)))


# ------------------------------------------------------------------------------------------------ west: roller and drum

def west():
    with front(0, 0):
        x, z = ROLL
        dx, dz = DRUM
        # one forged plate carries both; it is bent off the stake by the thickness of a washer
        shape = hull([(dx - .004, dz, .036), (dx + .004, dz - .06, .022)], 3)
        plate("iron_forged", shape, .004, (0, 0, -.0165), holes=[], edge=.0012)
        plate("iron_forged", hull([(dx, dz - .065, .015), (x, z, .0125)], 3), .004, (0, 0, -.0163), edge=0)
        for px, pz in ((dx - .024, dz + .020), (dx - .018, dz - .066)):
            stud((px, pz, -.0146), (0, 0, 1), .0055)
        # roller: a waisted wheel on a stud
        lathe("steel", [(.0125, -.0065), (.0165, -.006), (.0165, -.0045), (.0118, -.0012), (.0118, .0012), (.0165, .0045), (.0165, .006), (.0125, .0065), (0, .0065)], (x, z, 0), sides=14)
        lathe("iron_forged", [(.0035, -.0150), (.0035, .0066), (.0068, .0068), (.0068, .0095), (.0045, .0115), (0, .0118)], (x, z, 0), sides=8)
        # drum with five rounds of wire on it
        r = .0168
        coils = [(r + .0018 + .0019 * math.cos(t), -.0076 + .0038 * k + .0019 * math.sin(t)) for k in range(5) for t in (-1.4, .3)]
        lathe("iron_forged", coils, (dx, dz, 0), sides=14)
        for q in (-.0115, .0098):
            lathe("bronze", [(0, q), (.0265, q), (.0265, q + .0018), (0, q + .0018)], (dx, dz, 0), sides=14)
        rod("iron_forged", (dx, dz, -.015), (dx, dz, .022), .0058, 10, 0)
        # ratchet: twelve teeth, steep on the side the click holds
        n, teeth = 12, []
        for i in range(n):
            a = 2 * pi * i / n
            teeth += [((.0325) * math.cos(a), .0325 * math.sin(a)), (.0262 * math.cos(a + .035), .0262 * math.sin(a + .035)), (.0290 * math.cos(a + .28), .0290 * math.sin(a + .28))]
        plate("steel", teeth, .0034, (dx, dz, .0140), edge=0)
        # click, held down by a strip of spring steel
        a = math.radians(60)
        tipx, tipz = dx + .0285 * math.cos(a), dz + .0285 * math.sin(a)
        px, pz = dx + .040, dz + .052
        d = V((px - tipx, pz - tipz)).normalized()
        n_ = V((-d.y, d.x))
        e = V((px, pz))
        t0 = V((tipx, tipz))
        plate("steel", clean([t0 - n_ * .0010, e - d * .004 - n_ * .0062, e + d * .0058 - n_ * .003, e + d * .0058 + n_ * .003, e - d * .004 + n_ * .0062, t0 + d * .010 + n_ * .0042, t0 + n_ * .0032]), .0034, (0, 0, .0140), edge=.0006)
        lathe("iron_forged", [(.0036, -.015), (.0036, .0122), (.0036, .0158), (.0062, .0160), (.0050, .0188), (0, .0196)], (px, pz, 0), sides=8)
        plate("iron_forged", hull([(px, pz, .0100), (dx + .010, dz + .024, .012)], 3), .004, (0, 0, -.0167), edge=0)
        sweep("steel", [(dx - .024, dz + .044, .0140), (dx - .006, dz + .058, .0140), (dx + .014, dz + .060, .0140), (dx + .031, dz + .0475, .0140)], [(-.0004, -.0016), (.0004, -.0016), (.0004, .0016), (-.0004, .0016)])
        rod("iron_forged", (dx - .024, dz + .044, -.0165), (dx - .024, dz + .044, .0165), .0030, 8, 0)
        plate("iron_forged", hull([(dx - .024, dz + .044, .0070), (dx - .010, dz + .024, .012)], 3), .004, (0, 0, -.0169), edge=0)
        # square end with its cross key
        kit.lathe("iron_forged", [(.0062, .0158), (.0062, .0290), (.0045, .0305), (0, .0305)], (dx, dz, 0), sides=4)
        for k in (.35, .35 + pi):
            u = V((math.cos(k), math.sin(k), 0))
            sweep("iron_forged", [V((dx, dz, .0245)) + u * q for q in (.003, .012, .024, .030)], .0026, round_=-1)
            lathe("iron_forged", [(0, -.0042), (.0042, -.001), (.0030, .0036), (0, .0046)], V((dx, dz, .0245)) + u * .031, towards(u), 8)
        # the wire on its way: under the roller and up to the drum
        q = .0135
        turn = [(x - q * math.sin(t), z - q * math.cos(t), 0) for t in [pi / 2 * i / 5 for i in range(6)]]
        cord([(x + .004, z - q, 0)] + turn[1:] + [(x - q, (z + dz) / 2, 0), (dx + .0207, dz, 0)], .0105)


def cord(path, step=.0128, turns_every=.100, thick=.0027):
    """Three strands of wire twisted round each other: a three-sided section that turns as it goes along."""
    points = [V(p) for p in path]
    run = [0]
    for a, b in zip(points, points[1:]):
        run.append(run[-1] + (b - a).length)
    count = max(2, round(run[-1] / step))
    out, k = [], 0
    for i in range(count + 1):
        want = run[-1] * i / count
        while k < len(points) - 2 and run[k + 1] < want:
            k += 1
        out.append(points[k].lerp(points[k + 1], (want - run[k]) / max(1e-9, run[k + 1] - run[k])))
    side, rings = None, []
    for i, p in enumerate(out):
        d = (out[min(i + 1, count)] - out[max(i - 1, 0)]).normalized()
        if side is None:
            side = d.cross(V((0, 0, 1)) if abs(d.z) < .8 else V((0, 1, 0))).normalized()
        side = (side - d * side.dot(d)).normalized()
        up = side.cross(d)
        a = 2 * pi * run[-1] * i / count / turns_every
        c, s = math.cos(a), math.sin(a)
        rings.append([p + side * (x * c - y * s) + up * (x * s + y * c) for x, y in circle(thick, 3)])
    mesh = raw([p for r in rings for p in r], [(i * 3 + q, i * 3 + (q + 1) % 3, (i + 1) * 3 + (q + 1) % 3, (i + 1) * 3 + q) for i in range(count) for q in range(3)] + [(2, 1, 0), (3 * count, 3 * count + 1, 3 * count + 2)])
    shape = bmesh.new()
    shape.from_mesh(mesh)
    bmesh.ops.recalc_face_normals(shape, faces=shape.faces)
    shape.to_mesh(mesh)
    shape.free()
    return finish(mesh, "iron_forged", edge=0, grain=0)


# ------------------------------------------------------------------------------------------------ east: arm, lever, spring, bells

def east():
    """The forged arm with the fork for the lever, and the stud the spring holds on to."""
    px, pz = PIVOT
    with front(0, 0):
        edge_ = POST - .030
        plate("iron_forged", [(edge_ + .004, pz - .058), (edge_ + .013, pz - .070), (edge_ + .022, pz - .058), (edge_ + .024, pz + .030), (edge_ + .013, pz + .046), (edge_ + .002, pz + .030)], .0038, (0, 0, -.0165), edge=.0010)
        for q in (-.052, .026):
            stud((edge_ + .013, pz + q, -.0147), (0, 0, 1), .0052)
        for z in (-.0062, .0062):                   # two bars, the lever between them
            line = [(edge_ + .014, pz - .010), (edge_ - .045, pz - .009), (px + .030, pz - .0055)] + [(px + .0105 * math.cos(t), pz + .0105 * math.sin(t)) for t in [math.radians(-40 - 280 * i / 6) for i in range(7)]] + [(px + .030, pz + .0055), (edge_ - .045, pz + .009), (edge_ + .014, pz + .010)]
            plate("iron_forged", clean(line), .0026, (0, 0, z), edge=.0007 if z > 0 else 0)
        lathe("iron_forged", [(.007, -.0165), (.007, .0075), (.0055, .010), (0, .010)], (edge_ + .008, pz, 0), sides=8)
        lathe("steel", [(0, -.0100), (.0062, -.0098), (.0062, -.0077), (.0034, -.0074), (.0034, .0074), (.0062, .0077), (.0062, .0098), (0, .0105)], (px, pz, 0), sides=8)
        # a thin stay under the arm, rolled up at its end
        stay = [(edge_ + .010, pz - .050), (edge_ - .004, pz - .046), (edge_ - .030, pz - .034), (edge_ - .060, pz - .016), (px + .080, pz - .0085)]
        sweep("iron_forged", [(x, z, 0) for x, z in stay], .0024, round_=-1)
        # stud for the spring
        lathe("iron_forged", [(.0052, -.0315), (.0052, .0030), (.0075, .0040), (.0075, .0065), (.0050, .0082), (0, .0085)], (HOOK + .004, WIRE, 0), sides=8)


def hang(offset, lean):
    """Where the end of a curl stands, seen from the pivot: the lever leans by `lean` radians (its foot to the east)."""
    x, z = offset + .0215, HEAD + .012
    return x * math.cos(lean) - z * math.sin(lean), x * math.sin(lean) + z * math.cos(lean)


def bell():
    """Seen from the hook it hangs on, 38 mm down to the lip."""
    sweep("steel", [(.0042 * math.cos(t), 0, -.0040 + .0042 * math.sin(t)) for t in [2 * pi * i / 5 for i in range(5)]], circle(.0011, 3), closed=True)
    lathe("brass", [(0, -.0074), (.0030, -.0080), (.0092, -.0116), (.0108, -.0180), (.0120, -.0262), (.0172, -.0362), (.0166, -.0376), (.0092, -.0200), (0, -.0140)][::-1], sides=11)
    lathe("iron_forged", [(0, -.0390), (.0040, -.0350), (.0012, -.0305), (0, -.0150)], sides=5)


def lever(lean=0.0, edge=.0008):
    """Drawn in the plane, its pivot at 0. lean turns it, foot to the east. Without the bells."""
    with placed(turn=X90 @ turned(0, 0, lean)):
        half = [(.0072, -.012), (.0046, -.030), (.0040, -ARM + .030), (.0060, -ARM + .008)]
        foot = [(.0068 * math.cos(t), -ARM + .0068 * math.sin(t)) for t in [math.radians(20 - 220 * i / 7) for i in range(8)]]
        head = [(-.0044, HEAD - .010), (-.0050, .030), (-.0088, .006), (-.0088, -.006)]
        line = [(x, y) for x, y in half] + foot + [(-x, y) for x, y in half[::-1]] + head[::-1] + [(-x, y) for x, y in head]
        plate("steel", clean(line), .0052, edge=edge)
        # the bar with the curls: a bow with a drop at each end
        bar_ = [(x, HEAD - .004 - .010 * (x / .084) ** 2, 0) for x in [-.084 + .042 * i for i in range(5)]]
        sweep("iron_forged", bar_, [(-.0028, -.0036), (.0028, -.0036), (.0028, .0036), (-.0028, .0036)])
        for x in SEATS:
            z = HEAD - .004 - .010 * (x / .084) ** 2
            rod("iron_forged", (x, z, 0), (x, z + .0100, 0), .0022, 6, 0)
            middle = V((x, HEAD + .0165, 0))
            strip = []
            for i in range(15):                     # from the stud outwards, one and a half rounds, then out to the hook
                t = -pi / 2 - 2 * pi * 1.62 * i / 14
                r = .0042 + .0122 * (i / 14) ** 1.1
                strip.append(middle + V((r * math.cos(t), r * math.sin(t), 0)))
            end = V((x + .0215, HEAD + .012, 0))
            strip += [strip[-1].lerp(end, .35) + V((0, .0042, 0)), strip[-1].lerp(end, .8) + V((0, .0036, 0)), end + V((0, .0002, 0))]
            strip[0] = V((x, z + .0095, 0))
            sweep("steel", strip, [(-.0005, -.0026), (.0005, 0), (-.0005, .0026)])


def spring(long, rounds=12, steps=8):
    """A coil along z from 0 (its hook on the stake) to `long`, a straight eye at each end."""
    r, a, b = .0125, .020, long - .020
    path = [(0, 0, .0010), (.0055, 0, .006), (0, 0, .0125), (r * .6, 0, a - .002)]
    path += [(r * math.cos(t), r * math.sin(t), a + (b - a) * i / (rounds * steps)) for i in range(rounds * steps + 1) for t in (2 * pi * i / steps,)]
    path += [(r * .6, 0, b + .002), (0, 0, long - .0125), (-.0055, 0, long - .006), (0, 0, long - .0010)]
    sweep("steel", path, circle(.0015, 3), round_=0)


WEST_WAY = Matrix(((0, 0, -1, 0), (0, 1, 0, 0), (1, 0, 0, 0), (0, 0, 0, 1)))        # z looks west
EAST_WAY = Matrix(((0, 0, 1, 0), (0, 1, 0, 0), (-1, 0, 0, 0), (0, 0, 0, 1)))        # z looks east


def all_states():
    px, pz = PIVOT
    pivot = (px, LINE, pz)
    long = HOOK - px
    # ready: everything still
    with moving("wire_ready", (ROLL[0], LINE, WIRE), states=STATES, state="ready"):
        cord([(.004, 0, 0), (px - ROLL[0] - .006, 0, 0)])
        eye(px - ROLL[0])
    with moving("lever_ready", pivot, state="ready"):
        lever()
        for x in SEATS:
            hx, hz = hang(x, 0)
            with placed((hx, 0, hz)):
                bell()
    with moving("spring_ready", (HOOK, LINE, WIRE), WEST_WAY, state="ready"):
        spring(long)
    # ringing: the same parts, each with its own way
    with moving("wire_ringing", (ROLL[0], LINE, WIRE), EAST_WAY, state="ringing", runs="state", tremble="wire", length=round(px - ROLL[0], 4)):
        cord([(0, 0, .004), (0, 0, px - ROLL[0])], .060)
    with moving("lever_ringing", pivot, state="ringing", runs="state", tremble="lever"):
        lever(0, 0)
    for i, x in enumerate(SEATS):
        hx, hz = hang(x, 0)
        with moving(f"bell_ringing_{i + 1}", (px + hx, LINE, pz + hz), state="ringing", runs="state", tremble="bell", number=i, far_x=round(hx, 5), far_z=round(hz, 5)):
            bell()
    with moving("spring_ringing", (HOOK, LINE, WIRE), WEST_WAY, state="ringing", runs="state", tremble="spring", length=round(long, 4)):
        spring(long, steps=6)
    # cut
    lean = math.radians(GONE)
    foot = (px + ARM * math.sin(lean), pz - ARM * math.cos(lean))
    with moving("lever_cut", pivot, state="cut"):
        lever(lean, 0)
        for x in SEATS:
            hx, hz = hang(x, lean)
            with placed((hx, 0, hz)):
                bell()
    a, b = V((HOOK, 0, WIRE)), V((foot[0], 0, foot[1]))
    way = (b - a).normalized()
    up = way.cross(V((0, 1, 0)))
    with moving("spring_cut", (HOOK, LINE, WIRE), Matrix((up, V((0, 1, 0)), way)).transposed().to_4x4(), state="cut"):
        spring((b - a).length, steps=7)
    with moving("wire_cut", (0, 0, 0), state="cut"):
        x, z = ROLL[0], WIRE
        cord(curve([(x + .002, LINE, z), (x + .05, LINE + .002, z - .006), (x + .11, LINE + .012, .115), (x + .165, -.030, .040), (x + .24, -.012, .0035), (x + .34, .034, .0035), (x + .42, .078, .0035), (x + .52, .070, .0035),
                    (x + .545, .010, .0040), (x + .49, -.050, .0040), (x + .42, -.040, .0075), (x + .41, .020, .0095), (x + .49, .058, .0085), (x + .60, .030, .0035), (x + .70, -.040, .0035), (x + .82, -.070, .0035), (x + .90, -.030, .010), (x + .885, .018, .028), (x + .845, .010, .040)], 3), .016)
        fx, fz = foot
        cord(curve([(fx - .004, LINE, fz), (fx - .020, LINE, fz - .020), (fx - .035, LINE + .004, .070), (fx - .060, LINE + .012, .012), (fx - .12, -.020, .0035), (fx - .21, .040, .0035), (fx - .30, .066, .0035), (fx - .365, .020, .0035),
                    (fx - .33, -.046, .0040), (fx - .25, -.060, .0040), (fx - .215, -.010, .0075), (fx - .27, .045, .0080), (fx - .38, .060, .0040), (fx - .50, .004, .0035), (fx - .60, -.052, .0035), (fx - .69, -.030, .014), (fx - .70, .012, .032), (fx - .665, .018, .044)], 3), .016)


def eye(x):
    """The wire's end: twice through the eye of the lever, then wound back round itself."""
    ring = [(x + .0052 * math.cos(t), .0046 * math.sin(t), .0012 * math.cos(2 * t)) for t in [2 * pi * i / 10 for i in range(8)]]
    sweep("iron_forged", ring, circle(.0012, 3), closed=True)
    sweep("iron_forged", [(x - .008 - .0034 * i / 6, .0036 * math.cos(i * pi / 3), .0036 * math.sin(i * pi / 3)) for i in range(25)], circle(.0012, 3))


def curve(points, steps=5):
    out = []
    for i in range(len(points) - 1):
        a, b, c, d = (V(points[max(0, min(len(points) - 1, i + k))]) for k in (-1, 0, 1, 2))
        out += [((b * 2) + (c - a) * t + (a * 2 - b * 5 + c * 4 - d) * t * t + (b * 3 - a - c * 3 + d) * t ** 3) / 2 for t in [s / steps for s in range(steps)]]
    return out + [V(points[-1])]


def make():
    stake(-1, [(-.034, -.028), (.012, -.030), (.031, -.012), (.028, .022), (-.006, .031), (-.033, .016)], .452)
    stake(1, [(-.030, -.030), (.020, -.029), (.033, .004), (.022, .029), (-.018, .030), (-.032, .006)], .428)
    west()
    east()
    all_states()
