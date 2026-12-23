"""The iris of the raid gate: twelve pointed blades on each side, their toothed rings, pinions and carriers.

A shape of one twelfth of a round can't leave the way free without a ring of 1.42 times its size, however it is cut.
So the eye is laid in two halves, front and back: from the south twelve blades of steel are seen, and in the gaps
between them the twelve that belong to the north. One blade shuts a twenty-fourth of the round and a lap of 1.6 degrees.

    Drawn round the middle of the ring, the eye shut, for a blade whose pivot P lies on the line of angle 0:
    inner edge   an arc of radius STOW from the middle to the rim. Turned by OPEN about P it lies on the free round.
    outer edge   the same arc, turned by LAP_WIDE about the middle.

All points meet in the middle, so nothing stays open there. In its own half every blade leans by LEAN: its point lies
at the middle plane, its root 34 mm out. Two neighbours of one half overlap only while the outer one is .95 m nearer to
its own point, so they keep 12 mm from middle to middle in every position, with 7 mm of steel. The halves never touch.

How it runs: each axle comes out through the carrier and holds a pinion of 24 teeth. All twelve stand in one toothed
ring of 360 teeth, 5.04 m across, which runs on twelve rollers. The ring turns by a fifteenth of what the blades turn.
drive.py turns both rings.

Extras: motion="open", axis, amplitude in degrees; 0 is shut, 1 is open."""
import kit
from kit import *
from parts.shared import many
from raid_gate.common import lighten


GROUND = False
MIDDLE = 3.02                           # height of the middle of the ring
SILL = 1.42                             # top of the sill: from here up the way is 3.6 wide and 4.0 high
FREE = 2.41                             # radius of the free round
STOW = 2.418
MODULE = .014
RING, PINION = 360, 24
RP = MODULE * (RING + PINION) / 2       # the pivots' circle, 2.688
OPEN = 2 * math.asin(STOW / 2 / RP)     # 53.46 degrees
LAP_WIDE = math.radians(16.6)
LEAN = .0126                            # how far a blade leans out, by its length
THICK = .007
FRONT_AT, BACK_AT = math.radians(82.5), math.radians(97.5)      # one pivot of each half, angles seen from the south
CARRIER = (.052, .074)                  # faces of the carrier, from the middle plane outwards
GEARS = (.082, .112)                    # faces of all wheels that stand in the ring
SOOT = [((2.05 * math.cos(a), y, MIDDLE + 2.05 * math.sin(a)), .95, .42) for a in (pi / 9 * i for i in range(18)) for y in (-.12, .12)] + \
       [((2.62 * math.cos(a), y, MIDDLE + 2.62 * math.sin(a)), .30, .8) for a in (pi / 12 * (i + .5) for i in range(24)) for y in (-.09, .09)]        # grease

_q = V((RP, 0)) + Matrix.Rotation(-OPEN, 2) @ V((-RP, 0))       # the middle of the inner edge's arc
_way = math.atan2(_q.y, _q.x)


def edge(r, wide=0.0):
    """The angle of the inner edge at distance r from the middle; `wide` further on lies the outer one."""
    return _way - math.acos(min(1, r / 2 / STOW)) - wide


def polar(r, a, z=0):
    return V((r * math.cos(a), r * math.sin(a), z))


def seen(side, a=0.0):
    """Turns a drawing so that its x points outwards at angle a, its z out of the gate: side 1 to the south, -1 to the
    north. In the north everything is drawn as in a mirror, y the other way: both halves turn in the same sense."""
    x = V((math.cos(a), 0, math.sin(a)))
    z = V((0, -side, 0))
    return Matrix((x, z.cross(x), z)).transposed().to_4x4()


def pivots(side):
    """The angles of the twelve pivots of one half."""
    return [(FRONT_AT if side > 0 else BACK_AT) + k * pi / 6 for k in range(12)]


# ------------------------------------------------------------------------------------------------ one blade

EYE = .125


def sides():
    """Both edges of a blade from the point to the root, the same number of points each."""
    rim, n = FREE + .012, 34
    rs = [rim * (i / n) ** .85 for i in range(n + 1)]
    inner, outer = [polar(r, edge(r)).xy for r in rs], [polar(r, edge(r, LAP_WIDE)).xy for r in rs]
    p = V((RP, 0))
    inner += [p + V((math.cos(t), math.sin(t))) * EYE for t in (math.radians(118 - 13 * i) for i in range(9))]
    last, low = outer[-1], p + V((math.cos(math.radians(-78)), math.sin(math.radians(-78)))) * EYE
    outer += [last.lerp(low, i / 5) for i in range(1, 6)] + [p + V((math.cos(t), math.sin(t))) * EYE for t in (math.radians(-60 + 20 * i) for i in range(4))]
    return inner, outer


def lean(x):
    return THICK / 2 + .001 + LEAN * x


def flat(surface, stations, mirror, grain=1.0):
    """A thin body from rows of points (x, y, z), each row once round it. Seen from the pivot."""
    n, k = len(stations), len(stations[0])
    points = [(x - RP, mirror * y, z) for row in stations for x, y, z in row]
    faces = [(i * k + q, i * k + (q + 1) % k, (i + 1) * k + (q + 1) % k, (i + 1) * k + q) for i in range(n - 1) for q in range(k)]
    faces += [tuple(range(k - 1, -1, -1)), tuple(range((n - 1) * k, n * k))]
    mesh = raw(points, faces)
    layer = mesh.uv_layers.new(name="UVMap")
    run = [0]
    for a, b in zip(stations, stations[1:]):
        run.append(run[-1] + math.dist(a[k // 4], b[k // 4]))
    du, dv, c = dice().random() * 5, dice().random() * 5, 0
    for i in range(n - 1):
        across = [[0], [0]]
        for w, row in zip(across, (stations[i], stations[i + 1])):
            for q in range(k):
                w.append(w[-1] + math.dist(row[q], row[(q + 1) % k]))
        for q in range(k):
            for s, t in ((0, q), (0, q + 1), (1, q + 1), (1, q)):
                layer.data[c].uv = ((across[s][t] - across[s][k // 4]) * grain + du, run[i + s] + dv)
                c += 1
    for row in (stations[0][::-1], stations[-1]):
        for p in row:
            layer.data[c].uv = (p[0] + du, p[1] + dv)
            c += 1
    shape = bmesh.new()
    shape.from_mesh(mesh)
    bmesh.ops.remove_doubles(shape, verts=shape.verts, dist=1e-6)
    bmesh.ops.recalc_face_normals(shape, faces=shape.faces)
    shape.to_mesh(mesh)
    shape.free()
    return finish(mesh, surface, edge=0, uv=False)


def blade(mirror):
    """Ground from one plate: hollow in the middle, both edges drawn to a finger's breadth of bright slope."""
    inner, outer = sides()
    rows, back = [], []
    for a, b in zip(inner, outer):
        wide = (b - a).length
        way = (b - a) / wide if wide > 1e-6 else V((0, -1))
        slope, half = min(.034, wide * .30), min(THICK / 2, .0008 + wide * .035)

        def spot(at_, up):
            p = a + way * at_
            return (p.x, p.y, lean(p.x) + up)
        sink = min(.0016, wide * .004)
        thin = min(.0007, half)
        rows.append([spot(0, thin), spot(slope, half), spot(slope + (wide - 2 * slope) * .22, half - sink * .75), spot(wide / 2, half - sink),
                     spot(wide - slope - (wide - 2 * slope) * .22, half - sink * .75), spot(wide - slope, half), spot(wide, thin), spot(wide, 0), spot(0, 0)])
        back.append([spot(0, 0), spot(wide, 0), spot(wide, -thin), spot(wide - slope, -half), spot(slope, -half), spot(0, -thin)])
    flat("steel", rows, mirror)
    flat("iron_forged", back, mirror)               # left black from the forge: from the other side it lies between bright ones
    badge(mirror)
    # a line of bronze let in along the inner edge, which ends in a drop
    line = []
    for i in range(5, 35):
        a, b = inner[i], outer[i]
        wide = (b - a).length
        way, off = (b - a) / wide, min(.075, wide * .30 + .006)
        half = .0055 * min(1, (i - 4) / 6) * (1 if i < 34 else .4)
        ring = []
        for s, up in ((-1, -.0010), (-1, .0004), (1, .0004), (1, -.0010)):
            p = a + way * (off + s * half)
            ring.append((p.x, p.y, lean(p.x) + THICK / 2 + up))
        line.append(ring)
    flat("bronze", line, mirror)


def badge(mirror):
    """The guild's wheel let into the blade in bronze, flush but for a hair: a ring of twelve teeth round a pointed star."""
    r = 1.93
    a, b = polar(r, edge(r)).xy, polar(r, edge(r, LAP_WIDE)).xy
    p = a.lerp(b, .53)
    with placed((p.x - RP, mirror * p.y, lean(p.x) + THICK / 2 - .0014), turned(0, -math.atan(LEAN), 0)):
        plate("bronze", teeth_line(12, .0135), .0018, (0, 0, 0), holes=[circle(.0555, 36)], edge=0)
        star = [(q * math.cos(t), q * math.sin(t)) for k in range(12) for q, t in ((.047 if k % 2 else .016, k * pi / 6),)]
        plate("bronze", star, .0018, (0, 0, 0), edge=0)


def ground(x):
    """Height of a blade's outer face over its root."""
    return lean(x) + THICK / 2


def root(mirror):
    """A forged leaf riveted on the root carries the axle: a round eye that runs out along the blade in three thorns."""
    z = ground(RP) - .0015
    thorns = ((math.radians(203), .72, .50), (math.radians(166), .40, .34), (math.radians(240), .40, .34))
    line = []
    for i in range(60):
        t = 2 * pi * i / 60
        r = .098
        for way, long, wide in thorns:
            r = max(r, .098 + (long - .098) * max(0, 1 - abs(t - way) / wide) ** 2.3)
        line.append((r * math.cos(t), mirror * r * math.sin(t)))
    with placed((0, 0, z), turned(0, -math.atan(LEAN), 0)):
        plate("iron_forged", line[::mirror], .0070, (0, 0, .0035), edge=.0022, rounds=1)
        for (way, long, _), spots in zip(thorns, ((.13, .24, .37), (.13, .22), (.13, .22))):
            for f in spots:
                stud((f * math.cos(way), mirror * f * math.sin(way), .0054), None, .0095 if f < .3 else .007)
    with placed((0, 0, 0)):
        lathe("steel", [(0, z), (.034, z), (.034, .149), (.031, .152), (0, .152)], sides=20)
        for a in range(6):
            stud(polar(.074, a * pi / 3 + .3, z + .0085), None, .0085)


def stud(place, turn=None, r=.01, surface="iron_forged"):
    kit._repeat(("stud", r, surface), lambda: lathe(surface, [(r, -.001), (r * .92, r * .34), (r * .58, r * .62), (0, r * .74)], sides=6), at(place, turn))


# ------------------------------------------------------------------------------------------------ wheels

def teeth_line(teeth, module=MODULE, phase=0.0):
    r = teeth * module / 2
    flank = ((-.64, r - 1.2 * module), (-.22, r + .95 * module), (.22, r + .95 * module), (.64, r - 1.2 * module))
    return [(q * math.cos(a), q * math.sin(a)) for i in range(teeth) for f, q in flank for a in (2 * pi * i / teeth + phase + pi / teeth * f,)]


def petal(low, high, half, steps=7):
    """An opening between two spokes, along +x: round at the hub, a pointed arch at the rim. half: half its angle."""
    k = math.sin(half) * .96
    wide = 2 * k * high / (1 + 1.6 * k)             # as broad as the sector where the pointed end begins
    rise = min(high - low, wide * .8)
    spring = high - rise
    r = (wide * wide / 4 + rise * rise) / wide
    top = math.asin(min(1, rise / r))
    left = [(spring + r * math.sin(top * i / steps), r * math.cos(top * i / steps) - (r - wide / 2)) for i in range(steps + 1)]
    foot = low * math.sin(half) * .80
    return [(low, -foot), *[(x, -y) for x, y in left], *left[-2::-1], (low, foot)]


def cog(surface, teeth, thick, spokes, hub, bore, z=0.0, module=MODULE, rim=2.6, phase=0.0, edge=.0014, ring=True):
    """A wheel round z between z and z + thick, its spokes parted by pointed openings, a raised rib on its rim."""
    r = teeth * module / 2
    inner = r - 1.2 * module - rim * module
    holes = []
    for i in range(spokes):
        a = 2 * pi * (i + .5) / spokes
        c, s = math.cos(a), math.sin(a)
        holes.append([(x * c - y * s, x * s + y * c) for x, y in petal(hub * 1.3, inner, pi / spokes * .86, 4)])
    plate(surface, teeth_line(teeth, module, phase), thick, (0, 0, z + thick / 2), holes=holes or [circle(bore, 14)], edge=edge if teeth > 40 else 0, rounds=1)
    if ring:
        w = rim * module
        lathe(surface, [(inner + w * .25, z + thick - .001), (inner + w * .35, z + thick + .004), (inner + w * .75, z + thick + .004), (inner + w * .85, z + thick - .001)], sides=min(40, teeth))
    lathe(surface, [(bore, z - .003), (hub * .9, z - .003), (hub, z), (hub, z + thick + .006), (hub * .92, z + thick + .010), (hub * .74, z + thick + .010), (hub * .70, z + thick + .016), (bore, z + thick + .016)], sides=14)


def cap(z, r=.030, surface="iron_forged"):
    """The end of an axle: a square head with a wedge through it."""
    lathe(surface, [(r * 1.5, z), (r * 1.5, z + .005), (r * 1.2, z + .009), (0, z + .009)], sides=20)
    with placed((0, 0, z + .009), turned(0, 0, .4)):
        box(surface, (r * 1.15, r * 1.15, r * .7), (0, 0, r * .35), edge=.003, rounds=1)


def blades():
    for side in (1, -1):
        for k, a in enumerate(pivots(side)):
            spot = polar(RP, a)
            with moving(f"blade_{'front' if side > 0 else 'back'}_{k + 1}", (spot.x, 0, MIDDLE + spot.y), motion="open", axis="y", amplitude=round(-math.degrees(OPEN), 3)):
                with placed(turn=seen(side, a)):
                    blade(side)
                    root(side)
                    cog("bronze", PINION, GEARS[1] - GEARS[0], 6, .050, .034, GEARS[0], rim=1.7)
                    lathe("iron_forged", [(.034, .138), (.044, .138), (.044, .146), (.034, .148)], sides=20)
                    cap(.146)


# ------------------------------------------------------------------------------------------------ the toothed rings

def rings():
    """In lengths of 30 degrees that are lapped and riveted; the teeth are cut in one round."""
    low, high = GEARS
    for side in (1, -1):
        with moving("toothed_ring_" + ("front" if side > 0 else "back"), (0, 0, MIDDLE), motion="open", axis="y", amplitude=round(math.degrees(OPEN) / 15, 4)):
            with placed(turn=seen(side)):
                r = 2.476
                line = teeth_line(RING)
                n = len(line)
                back = [(r * math.cos(math.atan2(y, x)), r * math.sin(math.atan2(y, x))) for x, y in line]
                points = [(x, y, z) for ring, z in ((line, low), (line, high), (back, high), (back, low)) for x, y in ring]
                finish(raw(points, [(q * n + i, q * n + (i + 1) % n, (q + 1) % 4 * n + (i + 1) % n, (q + 1) % 4 * n + i) for q in range(4) for i in range(n)]), "bronze", edge=0)
                lathe("bronze", [(2.4245, low - .0015), (2.480, low - .0015), (2.480, high), (2.500, high), (2.500, high + .012), (2.496, high + .014), (2.480, high + .014), (2.476, high + .017), (2.470, high + .021),
                                 (2.462, high + .021), (2.458, high + .016), (2.446, high + .013), (2.440, high + .018), (2.432, high + .020), (2.426, high + .016), (2.4245, high + .010), (2.4245, low - .0015)], sides=128)
                for k in range(12):
                    a = k * pi / 6 + pi / 12 + FRONT_AT
                    with placed(turn=turned(0, 0, a * side)):          # a rosette stands over every joint
                        lathe("brass", [(0, high + .031), (.006, high + .030), (.010, high + .025), (.017, high + .024), (.021, high + .019), (.021, high + .012), (0, high + .012)], (2.452, 0, 0), sides=12)
                    for q in range(1, 6):
                        stud(polar(2.452, (a + q * pi / 36) * side, high + .0135), None, .0075, "brass")


# ------------------------------------------------------------------------------------------------ the carriers

HOOP = 3.05
def clear(p, a, side):
    """Nothing tall may stand where a great wheel of drive.py runs just over the carrier. p is drawn in a length turned
    by a; as each side draws it, the wheel stands west of the top in front and, mirrored, under the middle behind."""
    far = MODULE * (RING + 84) / 2
    wheel = V((math.cos(math.radians(97.5)), math.sin(math.radians(97.5)))) * side * far
    return (Matrix.Rotation(a, 2) @ p - wheel).length > .64


def leaf_window():
    """The opening between two axles, middle on +x: a long leaf with a point at each end, bent with the ring."""
    half, low, high, back = math.radians(7.35), 2.600, 2.905, 2.752
    upper = [(back + (high - back) * math.sin(pi * i / 20) ** .75, half * (1 - i / 10)) for i in range(21)]
    lower = [(back - (back - low) * math.sin(pi * i / 20) ** .75, half * (i / 10 - 1)) for i in range(1, 20)]
    return upper, lower


def carriers():
    """Two flat rings of iron, each in twelve lengths with an axle in the middle of each, and a hoop round both."""
    low, high = CARRIER
    for side in (1, -1):
        with placed((0, 0, MIDDLE), seen(side)):
            for a in pivots(side):
                a *= side
                hidden = MIDDLE + 2.35 * math.sin(a * side) < SILL - .25
                half, gap = pi / 12, .0008
                outer = HOOP - .012
                if MIDDLE + outer * math.sin(a * side) < .35:
                    outer = 2.94
                steps = 10
                with placed(turn=turned(0, 0, a)):
                    # the length reaches from the middle of one opening to the middle of the next, so its ends are two thin bands
                    upper, lower = leaf_window()
                    if hidden:
                        ring = [(outer, -half + 2 * half * i / steps) for i in range(steps + 1)] + [(2.430, half - 2 * half * i / steps) for i in range(steps + 1)]
                        plate("iron_forged", [polar(r, t).xy for r, t in ring], high - low, (0, 0, (low + high) / 2), edge=0)
                        continue
                    ring = [(outer, -half + gap + 2 * (half - gap) * i / steps) for i in range(steps + 1)]
                    window = [(r, t) for r, t in upper if t <= 1e-9]                           # high side, middle to the far end
                    right = [(r, t + half) for r, t in window] + [(r, t + half) for r, t in lower if t < -1e-9] + [(2.600, half)]
                    left = [(r, -t) for r, t in right[::-1]]
                    right[0], right[-1] = (right[0][0], half - gap), (right[-1][0], half - gap)
                    left[0], left[-1] = (left[0][0], gap - half), (left[-1][0], gap - half)
                    ring += right + [(2.430, half - gap - 2 * (half - gap) * i / steps) for i in range(steps + 1)] + left
                    plate("iron_forged", [polar(r, t).xy for r, t in ring], high - low, (0, 0, (low + high) / 2), edge=.003, rounds=1)
                    # raised lines along the opening
                    for s in (-1, 1):
                        path = [polar(r + (.011 if r > 2.752 else -.011 if r < 2.751 else 0), s * t, high + .001) for r, t in right[1:-1]]
                        path = path[:9] + [polar(2.752, s * (half - math.radians(7.65)), high + .001)] + path[-9:]
                        sweep("bronze", path, .0042, round_=-1)
                    # the bearing
                    with placed((RP, 0, 0)):
                        lathe("iron_forged", [(.098, high - .002), (.096, high + .003), (.074, high + .0045), (.0345, high + .0045)], sides=32)
                        lathe("bronze", [(.049, high + .004), (.047, high + .0068), (.0345, high + .0068)], sides=24)
                        for q in range(8):
                            stud(polar(.086, q * pi / 4 + pi / 8, high + .003), None, .0065)
                    # a forged leaf from the bearing to the hoop, and one to each side along the band
                    if not hidden:
                        for w in (-1, 1):
                            leaf_ = [(0, .017), (.05, .020), (.12, .010), (.20, .018), (.27, 0), (.20, -.018), (.12, -.010), (.05, -.020), (0, -.017)]
                            with placed((RP, 0, high + .002), turned(0, 0, w * math.radians(52))):
                                plate("iron_forged", [(x + .080, y) for x, y in leaf_][::-1], .0055, edge=.0016, rounds=1)
                                if clear(V((RP, 0)) + Matrix.Rotation(w * math.radians(52), 2) @ V((.285, 0)), a, side):
                                    stud((.285, 0, .0026), None, .008)
                    # an oil way: a small pipe with a cup leads over the outer band to the bearing
                    if math.sin(a * side) > -.45 and clear(V((2.935, .030)), a, side):
                        lathe("brass", [(0, 0), (.010, 0), (.010, .014), (.017, .022), (.020, .036), (.017, .037), (.012, .026), (0, .022)], (2.935, .030, high), towards((0, 0, 1)), sides=14)
                        sweep("copper", [(2.935, .030, high + .0038), (2.87, .034, high + .0038), (2.80, .012, high + .0038), (2.775, 0, high + .003)], .0036, round_=0)
                    # roller at the joint, its fork riveted over both lengths
                    if not clear(V((2.5535, 0)), a + half, side):
                        continue                               # the great wheel takes this roller's place
                    with placed(turn=turned(0, 0, half)):
                        band_ = [(2.440, -.052), (2.468, -.066), (2.560, -.060), (2.592, -.030), (2.592, .030), (2.560, .060), (2.468, .066), (2.440, .052)]
                        plate("iron_forged", band_, .0050, (0, 0, high + .0024), edge=.0015, rounds=1)
                        for y in (-.044, .044):
                            if clear(V((2.558, y)), a + half, side):
                                stud((2.558, y, high + .0048), None, .007)
                        x, z = 2.5535, GEARS[1]
                        rod("steel", (x, 0, high), (x, 0, z + .022), .0095, 14, 0)
                        lathe("steel", [(.0095, z), (.050, z + .0005), (.0530, z + .0005), (.0530, z + .0143), (.060, z + .0150), (.060, z + .017), (.057, z + .019), (.034, z + .017), (.030, z + .021), (.0095, z + .021)], (x, 0, 0), sides=32)
                        lathe("iron_forged", [(.017, z + .021), (.017, z + .025), (.010, z + .029), (0, z + .030)], (x, 0, 0), sides=6)
                        # strap over the outer band
                        plate("iron_forged", [(2.918, -.040), (2.966, -.075), (outer - .004, -.060), (outer - .004, .060), (2.966, .075), (2.918, .040)], .0055, (0, 0, high + .0026), edge=.0015, rounds=1)
                        for x, y in ((2.985, -.045), (2.985, .045), (2.940, 0)):
                            if clear(V((x, y)), a + half, side):
                                stud((x, y, high + .0053), None, .0085)
    # the hoop, open below where the stone of the sill holds the ring
    a, b = math.radians(-62), math.radians(242)
    line = [(HOOP - .012, -high - .004), (HOOP, -high - .004), (HOOP, high + .004), (HOOP - .012, high + .004), (HOOP - .012, -high - .004)]
    with placed((0, 0, MIDDLE), seen(1)):
        lathe("iron_forged", line, sides=150, start=a, end=b)
        for t in range(-3, 14):                          # distance pieces between the two rings, behind the blades
            q = math.radians(22.5 + 15 * t)
            if -1.0 < q < 4.15:
                rod("iron_forged", polar(3.022, q, -low), polar(3.022, q, low), .010, 10, 0)


def make():
    blades()
    rings()
    carriers()
    lighten()
