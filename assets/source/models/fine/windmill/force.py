"""The works that go through the tower: the upright shaft with its wallower above and the great spur wheel in the foot,
the lay shaft and the drive shaft that leaves in the west, and the governor.

The great spur wheel turns once in two rounds of the drive shaft. In the west its pinion sits on the lay shaft, which
goes down to a pair of bevel wheels at the height of the drive shaft. In the south-east a small pinion spins the governor:
when the mill runs away its balls fly out and lift the sleeve, the long lever tips on its post and its short arm draws the
band tight round the drum under the great wheel.
"""
from hearth import drive
from parts.shared import *
from power.common import claws
from windmill.sizes import *

DRUM, DRUM_Z = .345, 2.965
HEAD, SLEEVE = 3.03, 2.500                  # where the governor's arms hang, the middle of its sleeve
BEAM_LOW = FLOOR - .045 - .26               # underside of the floor beams


def rose(start, end, count, bar, spring=.62, off=0.0, steps=5):
    """Openings of a wheel like the lights of a rose window: long, between straight bars, pointed towards the rim."""
    out = []
    for i in range(count):
        a, half = 2 * pi * (i + off) / count, pi / count
        mid = start + (end - start) * spring
        lim = lambda r: r * math.sin(half) - bar / 2            # half the width between two bars
        side_ = [(start + .02 + (mid - start - .02) * q / 2, 0) for q in range(3)]
        line = [(r, lim(r) if q else lim(r) * .55) for q, (r, _) in enumerate(side_)]
        w = lim(mid)
        for q in range(1, steps + 1):
            t = q / steps
            line.append((mid + (end - mid) * math.sin(t * pi / 2) ** .92, w * (1 - t ** 1.9) + .0008))
        line = [(start, lim(start) * .3)] + line
        ring = line + [(r, -h) for r, h in reversed(line)]
        out.append(flat([(r * math.cos(a) - h * math.sin(a), r * math.sin(a) + h * math.cos(a)) for r, h in ring])[::-1])
    return out


def toothed(teeth, module, phase=0.0):
    """The outline of a spur wheel."""
    r = teeth * module / 2
    flank = ((-.60, r - 1.2 * module), (-.47, r - .1 * module), (-.22, r + .95 * module), (.22, r + .95 * module), (.47, r - .1 * module), (.60, r - 1.2 * module))
    return [(q * math.cos(a), q * math.sin(a)) for i in range(teeth) for f, q in flank for a in (2 * pi * i / teeth + phase + pi / teeth * f,)]


def spur(teeth, thick, z, phase=0.0, bore=.05, hub=.1, high=.2, lights=8, bar=.05, rim=.075, tooth="iron_forged", web="iron_cast"):
    """A spur wheel: a toothed ring riveted on a cast web with pointed openings."""
    r = teeth * MODULE / 2
    root = r - 1.2 * MODULE
    with placed((0, 0, z)):
        plate(tooth, toothed(teeth, MODULE, phase), thick, holes=[circle(root - .035, 72)], edge=.003, rounds=1)
        lights_ = rose(hub + .03, root - rim - .02, lights, bar)
        small = [circle(bar * .55, 10, (q * math.cos(a), q * math.sin(a))) for i in range(lights) for q, a in ((root - rim - .03 - bar * .45, 2 * pi * (i + .5) / lights),)]
        plate(web, circle(root - .0355, 96), thick * .34, holes=lights_ + (small if bar > .03 else []), edge=.004, rounds=1)
        for s in (-1, 1):                               # a flange on which the ring sits, with its rivets
            lathe(web, [(root - rim, s * thick * .15), (root - rim, s * thick * .36), (root - rim + .008, s * thick * .42), (root - .036, s * thick * .42)][::s], sides=72)
            n = lights * 3
            for i in range(n):
                a = 2 * pi * (i + .5) / n
                drive.rivet(((root - rim * .72) * math.cos(a), (root - rim * .72) * math.sin(a), s * thick * .42), None if s > 0 else turned(pi), .011)
        h = high / 2
        lathe(web, [(bore, -h), (hub * .86, -h), (hub * .92, -h + .012), (hub, -thick * .5), (hub + .03, -thick * .17), (hub + .03, thick * .17), (hub, thick * .5), (hub * .92, h - .012), (hub * .86, h), (bore, h)], sides=32)


def eight(z0, z1, r0, r1, surface="oak_dark"):
    """A length of the oak shaft, eight-sided; r is half its width over the flats."""
    k = 1 / math.cos(pi / 8)
    lathe(surface, [(0, z0), (r0 * k - .01, z0), (r0 * k, z0 + .012), (r1 * k, z1 - .012), (r1 * k - .01, z1), (0, z1)], turn=turned(0, 0, pi / 8), sides=8, edge=.006, rounds=1, sharp=30)


def wide(z):
    return .150 - .0022 * (z - 3)


def upright():
    with moving("upright", (0, 0, 0), spin="z", ratio=UPRIGHT):
        lathe("steel", [(0, 2.80), (.046, 2.80), (.046, 2.905), (0, 2.905)], sides=24)
        lathe("iron_cast", [(.045, 2.86), (.10, 2.86), (.115, 2.875), (.12, DRUM_Z - .070), (DRUM - .012, DRUM_Z - .070), (DRUM, DRUM_Z - .062), (DRUM, DRUM_Z + .052), (DRUM - .012, DRUM_Z + .060), (DRUM - .035, DRUM_Z + .060), (DRUM - .05, DRUM_Z + .02), (.20, DRUM_Z), (.17, 3.06), (0, 3.06)], sides=56)
        spur(GREAT, .115, GREAT_Z, bore=.12, hub=.235, high=.27, lights=12, bar=.052, rim=.09)
        for i in range(4):                              # oak wedges that centre the wheel on the shaft
            a = pi / 4 + pi / 2 * i
            drive.wedge((.172 * math.cos(a), .172 * math.sin(a), GREAT_Z + .15), (0, 0, -1), (math.cos(a), math.sin(a), 0), .13, .075, .030, "oak")
        joint = 9.05
        eight(3.06, joint, wide(3), wide(joint))
        eight(joint + .002, 17.98, wide(joint), wide(18))
        # the joint: four forged straps, held by three hoops
        for i in range(4):
            a = pi / 2 * i
            r = wide(joint) + .007
            kit.box("iron_forged", (.014, .062, 1.10), (r * math.cos(a), r * math.sin(a), joint), turned(0, 0, a), edge=.003, rounds=1)
            for z in (-.46, -.28, .28, .46):
                drive.nut(((r + .007) * math.cos(a), (r + .007) * math.sin(a), joint + z), towards((math.cos(a), math.sin(a), 0)), .030)
        for z, more in ((joint - .37, .016), (joint, .016), (joint + .37, .016), (3.42, 0), (3.95, 0), (6.4, 0), (11.75, 0), (14.4, 0), (17.6, 0)):
            r = (wide(z) + more) / math.cos(pi / 8)
            lathe("iron_forged", [(r - .012, z - .032), (r + .004, z - .032), (r + .009, z - .026), (r + .009, z + .026), (r + .004, z + .032), (r - .012, z + .032)], turn=turned(0, 0, pi / 8), sides=8, edge=.002, rounds=1, sharp=30)
        for z in (4.86, 11.02):                         # bright where it runs in the floors
            lathe("steel", [(wide(z) * .9, z - .10), (wide(z) * 1.075, z - .10), (wide(z) * 1.075, z + .10), (wide(z) * .9, z + .10)], sides=40)
        wallower()
        lathe("steel", [(0, 17.9), (.060, 17.9), (.060, 18.52), (0, 18.52)], sides=24)


def wallower():
    """Forty teeth of iron on a cast wheel, at the head of the upright shaft; it looks up to the brake wheel."""
    long = .19
    points, faces = cone_wheel(WALLOWER, CONE_2, FAR, long, COG)
    with placed(CROSS, turned(pi) @ turned(0, 0, pi / WALLOWER)):
        solid([p for t in points for p in t], [tuple(i * 12 + q for q in f) for i in range(WALLOWER) for f in faces], "iron_forged", None, 0)
        s, c, m = math.sin(CONE_2), math.cos(CONE_2), COG
        spot = lambda d, h: (d * s + h * m * d / FAR * c, d * c - h * m * d / FAR * s)
        a, b, a2, b2 = spot(FAR, -1.1), spot(FAR - long, -1.1), spot(FAR, -2.6), spot(FAR - long, -2.4)
        lathe("iron_forged", [a, a2, b2, b, a], sides=80)
        z = (a2[1] + b2[1]) / 2
        r = (a2[0] + b2[0]) / 2
        plate("iron_cast", circle(r + .035, 64), .040, (0, 0, z), holes=rose(.17, r - .05, 8, .055), edge=.004, rounds=1)
        lathe("iron_cast", [(.055, z - .10), (.13, z - .10), (.14, z - .09), (.145, z - .03), (.17, z - .018), (.17, z + .018), (.145, z + .03), (.14, z + .12), (.13, z + .13), (.055, z + .13)], sides=32)


def lay():
    with moving("lay_shaft", (LAY_X, 0, 0), spin="z", ratio=LAY):
        lathe("steel", [(0, .958), (.050, .958), (.050, 4.745), (0, 4.745)], sides=28)
        for z0, z1 in ((2.02, 2.34), (2.82, 3.06), (3.40, 4.62)):
            lathe("iron_forged", [(.05, z0), (.056, z0), (.060, z0 + .006), (.060, z1 - .006), (.056, z1), (.05, z1)], sides=8, turn=turned(0, 0, pi / 8))
        spur(PINION, .135, GREAT_Z, pi / PINION, bore=.052, hub=.105, high=.26, lights=8, bar=.036, rim=.065, tooth="bronze")
        drive.bevel("iron_forged", BEVEL, BEVEL, BEVEL_MODULE, (0, 0, SHAFT), (0, 0, 1), (-1, 0, 0), bore=.050, hub=.095)
        for z in (1.045, 2.80, 2.32):
            drive.collar(0, 0, z, (0, 0, 1), .050, .03, .018)
        for a in (0, pi):
            drive.wedge((.066 * math.cos(a), .066 * math.sin(a), GREAT_Z), (0, 0, -1), (math.cos(a), math.sin(a), 0), .32, .030, .018)


def shaft():
    with moving("drive_shaft", (0, 0, SHAFT), spin="x", ratio=DRIVE):
        near = LAY_X - BEVEL * BEVEL_MODULE / 2 + .07
        runs = [(-2.62 - .0725, -2.62 + .0725), (-5.28 - .0725, -5.28 + .0725)]
        edges = [near] + [e for a, b in runs for e in (b, a)] + [-5.90]
        for b, a in zip(edges[::2], edges[1::2]):
            r = .0465
            lathe("iron_forged", [(0, a), (r - .003, a), (r, a + .004), (r, b - .004), (r - .003, b), (0, b)], turn=Y90 @ turned(0, 0, pi / 8), sides=8, edge=.0025, rounds=1)
        for a, b in runs:
            lathe("steel", [(.045, a - .002), (.045, b + .002)], turn=Y90, sides=32)
            for x in (a - .026, b + .026):
                drive.collar(x, 0, 0, (1, 0, 0), .046, .03, .015)
        drive.bevel("bronze", BEVEL, BEVEL, BEVEL_MODULE, (LAY_X, 0, 0), (-1, 0, 0), (0, 0, 1), gap=True, bore=.045, hub=.080)
        claws((-6, 0, 0), (-1, 0, 0))


def governor():
    """Two bronze balls on hinged arms, joined by links to a sleeve that slides on the spindle."""
    lean = math.radians(40)
    arm, link = .40, .255
    reach = lambda q: (.045 + q * math.sin(lean), HEAD - q * math.cos(lean))
    with moving("governor", tuple(GOV), spin="z", ratio=GOVERNOR):
        lathe("steel", [(0, 2.375), (.019, 2.375), (.019, 4.70), (0, 4.70)], sides=16)
        r = SMALL * MODULE / 2
        plate("bronze", toothed(SMALL, MODULE, GOV_A + pi), .13, (0, 0, GREAT_Z), holes=[circle(.018, 16)], edge=.003, rounds=1)
        for s in (-1, 1):
            lathe("bronze", [(.018, s * .062), (.075, s * .062), (.075, s * .075), (.045, s * .085), (.040, s * .115), (.018, s * .115)][::s], (0, 0, GREAT_Z), sides=24)
        lathe("bronze", [(.018, HEAD - .035), (.030, HEAD - .035), (.036, HEAD - .02), (.036, HEAD + .02), (.030, HEAD + .035), (.022, HEAD + .06), (.018, HEAD + .06)], sides=20)
        lathe("bronze", [(.020, SLEEVE - .055), (.046, SLEEVE - .055), (.046, SLEEVE - .040), (.030, SLEEVE - .034), (.030, SLEEVE - .008), (.046, SLEEVE - .002), (.046, SLEEVE + .012), (.030, SLEEVE + .022), (.030, SLEEVE + .060), (.020, SLEEVE + .066)], sides=24)
        for s in (-1, 1):
            with placed((0, 0, 0), turned(0, 0, GOV_A + pi / 2 + (pi if s > 0 else 0))):
                kit.box("bronze", (.036, .030, .034), (.044, 0, HEAD), edge=.004, rounds=1)
                x1, z1 = reach(arm)
                for y in (-.0205, .0205):
                    plate("iron_forged", hull([(.045, HEAD, .014), (*reach(arm * .55), .010)], 4), .008, (0, y, 0), FRONT, edge=.0015, rounds=1)
                rod("iron_forged", (reach(arm * .5)[0], 0, reach(arm * .5)[1]), (x1, 0, z1), .0105, 10, 0)
                for q in (.0, arm * .52):
                    p = reach(q)
                    rod("steel", (p[0], -.030, p[1]), (p[0], .030, p[1]), .0075, 10, 0)
                ball = .078
                lathe("bronze", [(ball * math.sin(t), -ball * math.cos(t)) for t in (pi * i / 12 for i in range(13))], (x1, 0, z1), towards((math.sin(lean), 0, -math.cos(lean))), sides=24)
                lathe("bronze", [(0, ball - .004), (.016, ball - .002), (.018, ball + .008), (.010, ball + .016), (0, ball + .019)], (x1, 0, z1), towards((math.sin(lean), 0, -math.cos(lean))), sides=12)
                p = reach(arm * .52)
                kit.box("bronze", (.022, .024, .026), (.040, 0, SLEEVE + .036), edge=.003, rounds=1)
                for y in (-.0165, .0165):
                    plate("iron_forged", hull([(*p, .011), (.044, SLEEVE + .036, .011)], 4), .006, (0, y, 0), FRONT, edge=.001, rounds=1)
                rod("steel", (.044, -.022, SLEEVE + .036), (.044, .022, SLEEVE + .036), .006, 8, 0)


hull = drive.hull


def bearings():
    """What stands still: footstep, shells, hangers."""
    # footstep of the upright shaft, on the pair of beams
    plate("iron_cast", drive.hull([(x, y, .05) for x in (-.24, .24) for y in (-.18, .18)], 3), .030, (0, 0, BRIDGE + .015), edge=.004, rounds=1)
    lathe("iron_cast", [(.13, BRIDGE + .028), (.115, BRIDGE + .040), (.085, BRIDGE + .060), (.075, BRIDGE + .13), (.068, BRIDGE + .142), (.050, BRIDGE + .142), (.050, BRIDGE + .09), (0, BRIDGE + .09)], sides=32)
    for x in (-.235, .235):
        for y in (-.175, .175):
            drive.nut((x, y, BRIDGE + .030), None, .034)
    # shells in the floors: bronze in an iron frame
    for z, low in ((4.86, .06), (11.02, .06)):
        r = wide(z) * 1.075
        lathe("bronze", [(r, z - .055), (r + .028, z - .055), (r + .028, z + .055), (r, z + .055), (r, z - .055)], sides=40)
        lathe("iron_cast", [(r + .027, z - .045), (r + .045, z - .045), (r + .055, z - .03), (r + .055, z + .03), (r + .045, z + .045), (r + .027, z + .045)], sides=40)
    lathe("bronze", [(.050, BEAM_LOW - .035), (.085, BEAM_LOW - .035), (.10, BEAM_LOW - .02), (.10, BEAM_LOW + .058), (.050, BEAM_LOW + .058)], (LAY_X, 0, 0), sides=24)
    # governor: a shell under the floor beam, a pierced plate under the bridge beam
    lathe("bronze", [(.0195, -.05), (.040, -.05), (.046, -.035), (.075, -.012), (.075, 0), (.0195, 0)], (GOV.x, GOV.y, BEAM_LOW), sides=20)
    under = BRIDGE - .28
    x1 = abs(LAY_X) + .07
    plate("iron_forged", drive.hull([(GOV.x, GOV.y, .055), (x1, GOV.y - .26, .035), (x1, GOV.y + .26, .035)], 6), .016, (0, 0, under - .008),
          holes=[[(GOV.x + .16, GOV.y - .045), (x1 - .13, GOV.y - .20), (x1 - .13, GOV.y + .20), (GOV.x + .16, GOV.y + .045)]], edge=.003, rounds=1)
    for s in (-1, 1):
        for q in (0, -.075):
            drive.bolt((x1 + q * .8, GOV.y + s * .26 * (1 + q), under - .016), turned(pi), .026)
    lathe("bronze", [(0, under - .018), (.030, under - .018), (.042, under - .008), (.042, under + .010), (.032, under + .022), (.0195, under + .022)], (GOV.x, GOV.y, 0), sides=20)


def brake_band():
    """The band round the drum, its post and the lever from the governor's sleeve."""
    pull = V((GOV.x - .55, GOV.y + .165, 0)).normalized()                # level way from the post to the governor
    touch = math.atan2(pull.x, -pull.y)                                  # here the drawn end leaves the drum
    hold = GOV_A + .06
    n = 44
    span = [touch + .0 + (hold + 2 * pi - touch) * i / n for i in range(n + 1)]
    for surface, r0, r1 in (("leather", DRUM + .004, DRUM + .010), ("iron_forged", DRUM + .010, DRUM + .0155)):
        r = (r0 + r1) / 2
        sweep(surface, [(r * math.cos(a), r * math.sin(a), DRUM_Z - .003) for a in span], rect(r1 - r0, .066), edge=.0012, rounds=1)
    post = V((.55, -.165, 0))
    # the fixed end on a flat bar that stands on the beam
    p = V(((DRUM + .030) * math.cos(hold), (DRUM + .030) * math.sin(hold), 0))
    kit.box("iron_forged", (.028, .050, DRUM_Z + .04 - BRIDGE), p + V((0, 0, (DRUM_Z + .04 + BRIDGE) / 2)), turned(0, 0, hold), edge=.003, rounds=1)
    kit.box("iron_forged", (.11, .10, .012), p + V((0, 0, BRIDGE + .006)), turned(0, 0, 0), edge=.002, rounds=1)
    drive.rivet(p + V((.015 * math.cos(hold), .015 * math.sin(hold), DRUM_Z)), towards((math.cos(hold), math.sin(hold), 0)), .014)
    # the post: two cheeks on a foot
    top, low = 3.085, BRIDGE
    across = V((0, 0, 1)).cross(pull)
    with placed(post, turned(0, 0, math.atan2(pull.y, pull.x))):        # x now looks to the governor
        plate("iron_forged", rect(.14, .13), .014, (0, 0, low + .007), edge=.002, rounds=1)
        for s in (-1, 1):
            plate("iron_forged", drive.hull([(-.035, low + .016, .012), (.035, low + .016, .012), (0, top, .022)], 5), .010, (0, s * .024, 0), FRONT, edge=.002, rounds=1)
            for t in (-1, 1):
                drive.bolt((t * .050, s * .048, low + .014), None, .018)
        rod("steel", (0, -.040, top), (0, .040, top), .010, 12, 0)
        far = (V((GOV.x, GOV.y, 0)) - post).length
        line = drive.bent([(-.010, 0, top - .01), (.13, 0, top - .02), (.27, 0, SLEEVE - .021), (far - .062, 0, SLEEVE - .021)], .07, 5)
        sweep("iron_forged", line, rect(.014, .030), edge=.002, rounds=1)
        plate("iron_forged", drive.hull([(0, top, .024), (0, DRUM_Z, .014)], 5), .016, (0, 0, 0), FRONT, edge=.002, rounds=1)
        fork = [(far + .041 * math.cos(a), .041 * math.sin(a), SLEEVE - .021) for a in (pi * .22 + pi * 1.56 * i / 14 for i in range(15))]
        sweep("iron_forged", fork, rect(.014, .014), edge=.002, rounds=1)
        rod("steel", (0, -.018, DRUM_Z), (0, .018, DRUM_Z), .007, 10, 0)
    a = V(((DRUM + .013) * math.cos(touch), (DRUM + .013) * math.sin(touch), DRUM_Z))
    b = post + V((0, 0, DRUM_Z))
    rod("iron_forged", a, b - pull * .03, .0085, 10, 0)
    kit.box("iron_forged", (.040, .020, .024), b - pull * .02, turned(0, 0, math.atan2(pull.y, pull.x)), edge=.002, rounds=1)
    kit.box("iron_forged", (.060, .022, .050), a + V((0, 0, -.003)) + pull * .01, turned(0, 0, math.atan2(pull.y, pull.x)), edge=.003, rounds=1)


def make():
    upright()
    lay()
    shaft()
    governor()
    bearings()
    brake_band()
