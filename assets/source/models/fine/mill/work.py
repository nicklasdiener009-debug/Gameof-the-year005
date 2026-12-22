"""The heart of the Trip Mill: the helve with its hammer, the lifting shoe, the striking wheel, the bearings of the helve,
the round anvil in its grate and the box of stones on the tail.

Changed from DESIGN.md: the helve passes under the upper shaft and a forged shoe on two legs rides up to the pins, so
the pins let go over the top as in a clock, and a falling helve meets no pin. No spring pole: nothing would hold its bent
end, the box of stones alone takes weight off the pins.
"""
from mill.const import *
from mill.light import lighten
from workshops.portal import upper_bearing
from workshops.shared import *
from hearth.drive import YZ, box, lathe, nail, nut, plate, rivet, tube
from hearth.frame import end_grain, hewn
from parts.shared import many

UPZ = V((0, 0, 1))
S = SLOPE
WAY = V((0, math.cos(S), math.sin(S)))           # along the helve, to the north
OVER = V((0, -math.sin(S), math.cos(S)))         # out of its upper side


def on(s, up=0.0, x=0.0):
    """A place on the helve: metres from the pivot to the north, above its middle line."""
    p = V((0, *PIVOT)) + WAY * s + OVER * up
    return V((x, p.y, p.z))


HEAD_S = -math.hypot(PIVOT[0] - Y, PIVOT[1] - HEAD_Z)
TIP, END = HEAD_S - .43, TAIL + .20
SIZES = [(TIP, .150, .165, .012), (HEAD_S - .22, .165, .190, .010), (HEAD_S + .20, .175, .215, .010), (HEAD_S + .34, .190, .235, .034), (-1.75, .222, .275, .040), (-1.30, .230, .290, .012),
         (-.62, .236, .296, .012), (-.40, .240, .300, .034), (-.22, .240, .300, .008), (.22, .235, .290, .008), (.36, .225, .275, .034), (TAIL - .22, .180, .215, .030), (END, .165, .190, .010)]


def size(s):
    for a, b in zip(SIZES, SIZES[1:]):
        if a[0] <= s <= b[0]:
            t = (s - a[0]) / (b[0] - a[0])
            return a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t
    return SIZES[-1][1:3]


def hoop(s, long=.046, thick=.008, nails=True):
    """A flat band shrunk round the helve."""
    w, h = size(s)
    with placed(on(s), towards(WAY)):
        plate("iron_forged", rect(w + 2 * thick, h + 2 * thick), long, holes=[rect(w - .002, h - .002)], edge=.002)
        if nails:
            for q in (-1, 1):
                nail((q * (w / 2 + thick), 0, 0), towards((q, 0, 0)), .016)
                nail((0, q * (h / 2 + thick), 0), towards((0, q, 0)), .016)


def hammer():
    """The head hangs upright when it is down. Cast body, a steel die in a dovetail below."""
    low = ON_ANVIL
    with placed((0, Y, 0)):
        stack("steel", [(.012, low), (0, low + .014), (0, low + .085), (.030, low + .118)], .400, .380, edge=.004)
        stack("iron_cast", [(.004, low + .112), (.004, low + .150), (0, low + .165), (0, low + .215), (.008, low + .228), (.050, low + .300), (.058, low + .325)], .400, .380, edge=.005)
        for s in (-1, 1):                        # the key that holds the die in its dovetail
            key((s * .125, -.186, low + .128), (0, 1, 0), (0, 0, 1), .115, .030, .014)
        w, d = .270, .256
        body = stack("iron_cast", [(-.008, low + .322), (0, low + .335), (0, 1.885), (-.010, 1.900), (-.010, 1.925), (-.030, 1.955)], w, d, edge=.006, sharp=12)
        # a pointed panel sunk into each side
        high, foot = 1.60, low + .385
        tools = [plate("iron_cast", [(-.080, foot)] + pointed(.160, high, 9) + [(.080, foot)], .036, (0, q * d / 2, 0), X90, edge=0) for q in (-1, 1)]
        tools += [plate("iron_cast", [(-.074, foot)] + pointed(.148, high, 9) + [(.074, foot)], .036, (q * w / 2, 0, 0), turned(0, 0, pi / 2) @ X90, edge=0) for q in (-1, 1)]
        cut(body, *tools)
        # the eye round the helve
        for s in (-1, 1):
            plate("iron_cast", [(-.195, 1.950), (.195, 1.950), (.205, 1.985), (.205, 2.300), (.180, 2.345), (-.180, 2.345), (-.205, 2.300), (-.205, 1.985)], .070, (s * .1235, 0, 0), YZ, edge=.006)
        stack("iron_cast", [(.010, 1.940), (0, 1.955), (0, 1.992), (.020, 2.020)], .318, .410, edge=.005)
        stack("iron_cast", [(.012, 2.275), (0, 2.290), (0, 2.362), (.010, 2.378), (.060, 2.392), (.085, 2.420), (.100, 2.424)], .318, .410, edge=.005)
        lathe("iron_forged", [(.050, 2.420), (.050, 2.434), (.030, 2.442), (.020, 2.458), (.030, 2.474), (.030, 2.490), (.014, 2.520), (0, 2.545)], sides=24)
        for z in (1.972, 2.325):                 # two hoops hold the eye together
            plate("iron_forged", rect(.346, .438), .034, (0, 0, z), holes=[rect(.317, .409)], edge=.002)
            for s in (-1, 1):
                for q in (-.115, .115):
                    rivet((s * .173, q, z), towards((s, 0, 0)), .011)
                rivet((s * .10, -.219, z), towards((0, -1, 0)), .011)
        # each cheek: a drawn strap with a pointed leaf up and down, clenched through the eye, and a raised edge
        for s in (-1, 1):
            leaf = [(-.030, 2.010), (0, 1.990), (.030, 2.010), (.022, 2.060), (.022, 2.110), (.050, 2.128), (.135, 2.128), (.158, 2.150), (.135, 2.172), (.050, 2.172), (.022, 2.190), (.022, 2.240), (.030, 2.290), (0, 2.310),
                    (-.030, 2.290), (-.022, 2.240), (-.022, 2.190), (-.050, 2.172), (-.135, 2.172), (-.158, 2.150), (-.135, 2.128), (-.050, 2.128), (-.022, 2.110), (-.022, 2.060)]
            plate("iron_forged", leaf, .011, (s * .164, 0, 0), YZ, edge=.0025)
            for q, z in ((0, 2.150), (-.125, 2.150), (.125, 2.150), (0, 2.022), (0, 2.278)):
                nut((s * .169, q, z), towards((s, 0, 0)), .026 if q or z != 2.150 else .036)
        # the guild's gear on the front
        with placed((0, -d / 2 + .018, 1.47), X90):
            plate("brass", [(q * math.cos(a), q * math.sin(a)) for i in range(12) for f, q in ((-.3, .045), (-.17, .058), (.17, .058), (.3, .045)) for a in (2 * pi * (i + f) / 12,)], .008, (0, 0, .004), holes=[circle(.009, 12)], edge=.0015)
            tube("brass", (0, 0, .006), (0, 0, .011), .036, .028, 24, .001)
            nail((0, 0, .008), None, .020)
    # wedges over and under the helve, and the one through its nose
    for s in (-.055, .055):
        key(on(HEAD_S - .215, .098, s), WAY, (1, 0, 0), .17, .030, .036)
    for u, high in ((.128, .050), (-.121, .036)):              # packing of oak that fills the eye
        box("oak_dark", (.176, .395, high), on(HEAD_S, u), turned(S), edge=.004, grain=1)
    box("oak_dark", (.045, .040, .330), on(HEAD_S - .295), towards(OVER), edge=.004)
    box("iron_forged", (.17, .012, .20), on(HEAD_S - .262), towards(OVER), edge=.002)


def shoe_stand():
    """The shoe that the pins lift: hardened face on a flat iron, two legs down to the helve's east side."""
    x = .148
    a, b = TOE, .470
    # face with a lip that keeps the pins from running off
    plate("steel", [(a + .010, SHOE), (b, SHOE), (b, SHOE + .022), (a, SHOE + .022), (a, SHOE + .010)], .118, (.209, 0, 0), YZ, edge=.0025)
    plate("iron_forged", [(a + .02, SHOE + .022), (b + .055, SHOE + .022), (b + .055, SHOE + .034), (a + .02, SHOE + .034)], .140, (.201, 0, 0), YZ, edge=.002)
    for y in (.06, .20, .34):
        rivet((.232, y, SHOE + .034), None, .010)
    rib = [(a + .06, SHOE + .034), (b + .05, SHOE + .034), (b + .05, SHOE + .090), (.36, SHOE + .086), (.14, SHOE + .052)]
    plate("iron_forged", rib, .014, (x, 0, 0), YZ, edge=.002)
    top = V((x, .490, SHOE + .030))
    front = [on(-1.36, -.02, x), on(-1.345, .10, x), V((x, .235, 2.84)), V((x, .345, 3.02)), V((x, .440, 3.16)), top + V((0, -.012, .04))]
    back = [on(-.60, -.02, x), on(-.625, .10, x), V((x, .800, 2.84)), V((x, .665, 3.02)), V((x, .555, 3.16)), top + V((0, .012, .04))]
    for line in (front, back):
        forged(_bend(line), (1, 0, 0), .030, drawn(.044, 1.35, .14))
    p, q = V((x, .330, 2.985)), V((x, .700, 2.985))
    forged([p, p.lerp(q, .5) + UPZ * .012, q], (1, 0, 0), .020, .026)
    for r, s_ in ((p, -1), (q, -1), (p, 1), (q, 1)):
        rivet(r + V((s_ * .016, 0, 0)), towards((s_, 0, 0)), .012)
    for s in (-1.36, -.60):                      # feet: a pad on the helve, a strap round it, two nuts
        w, h = size(s)
        box("iron_forged", (.022, .115, .19), on(s, -.02, w / 2 + .0095), turned(S), edge=.003)
        hoop(s, .040, .0065, False)
        for u in (-.075, .060):
            nut(on(s + (.030 if u < 0 else -.030), u, x + .014), towards((1, 0, 0)), .024)


def _bend(points, steps=5):
    from hearth.dial import curve
    return curve(points, steps)


def helve():
    with moving("helve", (0, *PIVOT), turned(-LIFT_0), lifts="helve"):
        with placed((0, -PIVOT[0], -PIVOT[1])):
            iron = [HEAD_S, -1.36, -.60, 0, TAIL]
            still = lambda z, f: 0 if min(abs(z + TIP - s) for s in iron) < .24 else 1
            hewn("oak", [(s - TIP, w, h, c) for s, w, h, c in SIZES], at(on(TIP), towards(WAY)), still,
                 cracks=((2, .25, 1.05, 2.05, .0035), (0, -.3, .9, 2.3, .003), (1, .2, .7, 1.5, .003)))
            with placed(on(END), towards(WAY)):
                end_grain((0, 0, 0), None, .145, .170, 3)
            for s in (HEAD_S + .36, HEAD_S + .92, -1.86, -.98, .34, TAIL - .20):
                hoop(s)
            hammer()
            shoe_stand()
            # cast collar with the two journals the helve turns on
            with placed((0, *PIVOT), turned(S)):
                w, h = size(0)
                plate("iron_cast", rect(w + .076, h + .076), .200, turn=X90, holes=[rect(w - .001, h - .001)], edge=.008)
                for y in (-.085, .085):
                    plate("iron_cast", rect(w + .100, h + .100), .030, (0, y, 0), X90, holes=[rect(w + .070, h + .070)], edge=.005)
                for s in (-1, 1):
                    lathe("iron_cast", [(.092, w / 2 + .034), (.092, w / 2 + .050), (.066, w / 2 + .078), (.060, .300), (0, .300)], turn=Y90 if s > 0 else turned(0, -pi / 2), sides=32)
                    lathe("steel", [(.045, .290), (.045, .466), (.040, .470), (0, .470)], turn=Y90 if s > 0 else turned(0, -pi / 2), sides=28)
                for q in (-.06, .06):
                    key((q, -.112, h / 2 + .006), (0, 1, 0), (0, 0, 1), .10, .030, .014)
            # pin for the box of stones
            z = tail_pin()
            rod("iron_forged", (-.135, z[0], z[1]), (.135, z[0], z[1]), .016, 14, .002)


def tail_pin():
    p = on(TAIL)
    return p.y, p.z


def stone_box():
    """A box of stones hangs from the tail on two straps; taking a stone out makes the blow lighter."""
    y, z = tail_pin()
    a, b = spread(y, z, LIFT_0)
    with moving("stone_box", (0, a, b), lifts="box"):
        x = .118
        wide, deep, high, top = .46, .30, .34, -.42
        for s in (-1, 1):
            lathe("iron_forged", [(.0165, -.007), (.034, -.007), (.034, .007), (.0165, .007), (.0165, -.007)], (s * x, 0, 0), Y90, sides=20)
            forged([(s * x, 0, -.030), (s * x, 0, -.20), (s * (x + .03), 0, -.30), (s * (wide / 2 + .006), 0, top + .015), (s * (wide / 2 + .006), 0, top - .15), (s * (wide / 2 + .006), 0, top - high + .02)], (0, 1, 0), drawn(.036, 1.4), .009)
            for q in (-.05, -.16, -.28):
                nail((s * (wide / 2 + .011), 0, top + q), towards((s, 0, 0)), .015)
            key((s * (x + .024), 0, 0), (0, 0, -1), (1, 0, 0), .060, .016, .008)
        with placed((0, 0, top - high)):
            for i in range(4):
                h = high / 4
                for s in (-1, 1):
                    box("oak", (wide, .024, h - .003), (0, s * (deep / 2 - .012), h * (i + .5)), edge=.002, grain=0)
                    box("oak", (.024, deep - .050, h - .003), (s * (wide / 2 - .012), 0, h * (i + .5)), edge=.002, grain=1)
            box("oak_dark", (wide - .05, deep - .05, .024), (0, 0, .014), edge=.002)
            for s in (-1, 1):
                for q in (-1, 1):
                    plate("iron_forged", [(0, 0), (.055, 0), (.055, .006), (.006, .006), (.006, .055), (0, .055)], high * .92, (s * (wide / 2 + .003), q * (deep / 2 + .003), high / 2), turned(0, 0, pi if s > 0 and q > 0 else pi / 2 if s > 0 else -pi / 2 if q > 0 else 0), edge=.001)
            from hearth.props import rock
            d = dice()
            import kit
            for i in range(9):
                p = ((i % 3 - 1) * .125 + d.uniform(-.02, .02), (i // 3 - 1) * .078, high - .045 + d.uniform(-.01, .035))
                with placed(p, turned(d.random() * 6, d.random() * 6, d.random() * 6)):
                    stone(d.uniform(.13, .16), i)


def stone(long, seed):
    rnd = random.Random(seed)
    shape = bmesh.new()
    bmesh.ops.create_icosphere(shape, subdivisions=2, radius=long / 2)
    for v in shape.verts:
        v.co *= rnd.uniform(.88, 1.06)
    for v in shape.verts:
        v.co.z *= .72
        v.co.y *= .86
    mesh = bpy.data.meshes.new("stone")
    shape.to_mesh(mesh)
    shape.free()
    finish(mesh, "stone_cut", edge=0)


def helve_stand():
    """Two oak posts with their sills in the tower carry the journals."""
    x, y, z = .400, PIVOT[0], PIVOT[1] - .100
    for s in (-1, 1):
        with placed((s * x, y, 0)):
            stack("stone_cut", [(0, 0), (0, .110), (.016, .130), (.016, .150)], .230, 1.16, edge=.006)
            carved((0, -.56, .215), (0, .56, .215), .130, .130)
            hewn_beam((0, 0, .28), (0, 0, z - .150), .130, .170, ((.70, z - .75),), .022)
            carved((0, -.24, z - .080), (0, .24, z - .080), .150, .160)
            for q in (-1, 1):
                line = [(q * (.085 + .36 * math.cos(t)), .275 + .62 * math.sin(t)) for t in (pi / 2 * i / 10 for i in range(11))]
                inner = [(q * (.085 + max(0, .36 - .058) * math.cos(t)), .275 + (.62 - .080) * math.sin(t)) for t in (pi / 2 * i / 10 for i in range(11))]
                ring = line + inner[::-1]
                plate("oak", ring[::q], .075, turn=YZ, edge=.004, grain=1)
                for zz, yy in ((.32, .405), (.835, .115)):
                    for e in (-1, 1):
                        peg((e * .0375, q * yy, zz), (e, 0, 0))
            for zz in (.36, z - .19):
                plate("iron_forged", rect(.144, .184), .036, (0, 0, zz), holes=[rect(.129, .169)], edge=.002)
        with placed((0, y, 0)):
            upper_bearing(s * x, PIVOT[1])
    hewn_beam((-x + .066, y, 1.10), (x - .066, y, 1.10), .120, .135, ((.10, .56),), .018)


def striking_wheel():
    """Forged ring with four hardened pins; 0, 0, 0 is the axis of the upper shaft, x along it."""
    outer, inner = PIN_R + .052, PIN_R - .062
    with placed((WHEEL_X, 0, 0), Y90):                   # its z looks east
        tube("bronze", (0, 0, -.025), (0, 0, .025), outer, inner, 72, .003)
        for s in (-1, 1):
            tube("brass", (0, 0, s * .026 - .002), (0, 0, s * .026 + .002), outer - .004, outer - .016, 72, .001)
            tube("brass", (0, 0, s * .026 - .002), (0, 0, s * .026 + .002), inner + .018, inner + .006, 72, .001)
        curved_spokes(8, .070, inner + .012, .018, bend=.34, slim=.026, wide=(.046, .080))
        lathe("iron_forged", [(.044, -.058), (.074, -.058), (.082, -.050), (.082, .050), (.074, .058), (.044, .058), (.044, -.058)], sides=32)
        wedge((0, .058, 0), (0, 0, 1), (0, 1, 0), .140, .022, .013)
        for i in range(24):                      # the scale of a clock: marks between the pins
            if i % 6:
                a = PIN_0 + 2 * pi * i / 24
                rivet((-math.sin(a) * PIN_R, math.cos(a) * PIN_R, -.025), towards((0, 0, -1)), .008, "brass")
    for i in range(PINS):
        a = PIN_0 + 2 * pi * i / PINS
        with placed((WHEEL_X, PIN_R * math.cos(a), PIN_R * math.sin(a)), turned(0, -pi / 2)):
            lathe("steel", [(0, -.050), (.017, -.050), (.020, -.046), (.020, -.024), (.034, -.024), (.034, .032), (.028, .040), (PIN, .040), (PIN, .134), (PIN - .004, .138), (0, .138)], sides=24)
            wedge((0, 0, -.040), (1, 0, 0), (0, 0, 1), .060, .012, .006)


def anvil():
    top = 1.0
    with placed((0, Y, 0)):
        lathe("stone_cut", [(0, 0), (.500, 0), (.500, .085), (.485, .100), (.455, .108), (.455, .160), (.440, .172), (0, .172)], turn=turned(0, 0, pi / 8), sides=8, edge=.006)
        # the oak stump under the anvil, in three hoops
        for i in range(12):
            a, b = 2 * pi * i / 12 + .008, 2 * pi * (i + 1) / 12 - .008
            r0, r1 = .400, .372
            ring = [(q * math.cos(t), q * math.sin(t)) for q, turns in ((1.0, (a, (a + b) / 2, b)), (.70, (b, a))) for t in turns]
            points = [(x * r, y * r, z) for z, r in ((.172, r0), (.560, r1)) for x, y in ring]
            n = 5
            finish(raw(points, [tuple(range(n - 1, -1, -1)), tuple(range(n, 2 * n))] + [(k, (k + 1) % n, (k + 1) % n + n, k + n) for k in range(n)]), "oak", None, .003, rounds=1, grain=2)
        for z, r in ((.225, .397), (.365, .387), (.510, .376)):
            lathe("iron_forged", [(r - .004, z - .022), (r + .009, z - .022), (r + .0075, z + .022), (r - .006, z + .022), (r - .004, z - .022)], sides=48)
            wedge((0, -r - .012, z), (1, 0, 0), (0, 1, 0), .075, .020, .010)
        # the cast anvil: foot, waist, broad face with a steel plate shrunk in
        lathe("iron_cast", [(0, .555), (.345, .555), (.350, .562), (.350, .600), (.338, .612), (.290, .628), (.225, .680), (.205, .730), (.205, .775), (.225, .815), (.268, .850), (.290, .872), (.290, .930), (.282, .940), (0, .940)], sides=56, edge=.003)
        lathe("iron_forged", [(.206, .735), (.219, .737), (.219, .768), (.206, .770)], sides=40)
        lathe("steel", [(0, .938), (.272, .938), (.276, .942), (.276, top - .010), (.268, top), (0, top)], sides=56)
        for i in range(4):                       # clamps from the anvil's foot down to the first hoop
            a = pi / 4 + pi / 2 * i
            with placed((0, 0, 0), turned(0, 0, a)):
                forged([(.318, 0, .624), (.352, 0, .622), (.366, 0, .606), (.372, 0, .560), (.386, 0, .515), (.392, 0, .440)], (0, 1, 0), drawn(.040, 1.3), .011)
                nut((.327, 0, .628), None, .024)
                nail((.392, 0, .455), towards((1, 0, 0)), .018)
        grate(top)


GX, GS, GN = .500, -.500, .430                   # edges of the table round the anvil, from the anvil's middle


def grate(top):
    """An iron table round the anvil: open bars, what is knocked off falls through into the tray."""
    h = .040
    z = top - h / 2 - .001
    rim = .030
    for s in (-1, 1):
        box("iron_forged", (rim, GN - GS, h), (s * (GX - rim / 2), (GN + GS) / 2, z), edge=.003)
    for y in (GS + rim / 2, GN - rim / 2):
        box("iron_forged", (2 * GX - 2 * rim, rim, h), (0, y, z), edge=.003)
    tube("iron_forged", (0, 0, z - h / 2), (0, 0, z + h / 2), .322, .296, 56, .003)
    many_bars, step = [], .046
    for i in range(-10, 11):
        x = i * step
        if abs(x) > GX - rim - .01:
            continue
        r = math.sqrt(max(0, .318 ** 2 - x * x)) if abs(x) < .318 else 0
        for a, b in (((GS + rim, -r), (r, GN - rim)) if r else ((GS + rim, GN - rim),)):
            if b - a > .02:
                box("iron_forged", (.013, b - a, .028), (x, (a + b) / 2, z + .003), edge=.0015)
    for x in (-1, 1):                            # legs: forged, with a half arch towards the middle
        for y, q in ((GS + .035, 1), (GN - .035, -1)):
            px = x * (GX - .030)
            stack("stone_cut", [(0, 0), (0, .050), (.010, .064)], .13, .13, (px, y, 0), edge=.004)
            forged([(px, y, .064), (px, y, .10), (px, y, .50), (px, y, z - h / 2)], (1, 0, 0), .034, drawn(.034, 1.3, .06))
            forged([(px, y + q * .016, .60), (px, y + q * .035, .74), (px, y + q * .090, .86), (px, y + q * .185, z - h / 2 - .007)], (1, 0, 0), .022, .012)
            box("iron_forged", (.046, .046, .022), (px, y, .60), edge=.002)


def make():
    helve()
    stone_box()
    helve_stand()
    anvil()
    lighten()
