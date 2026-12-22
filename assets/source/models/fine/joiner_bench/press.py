"""The screw press over the way out: an oak frame, a bronze nut, a steep screw of four threads, a brass hand wheel.

The second eccentric of the upper shaft swings the wheel through 95 degrees, so the platen goes down and up by 8 cm; it
never comes below z 1.65. By hand the pin is drawn from the wheel and the grips are used."""
from hearth.drive import YZ, box, hull, lathe, nail, nut, plate, rivet, tube
from hearth.frame import tusk
from joiner_bench import motion as m
from joiner_bench.slim import slim
from joiner_bench.moves import press_ends
from joiner_bench.work import fork
from parts.shared import shoe
from hearth.frame import hewn
from workshops.shared import *

Y = m.PRESS_Y
SIDE_X = .575
HEAD = (2.36, 2.56)                         # the head beam
LOW = 1.655                                 # lower face of the platen at its lowest


def frame_():
    for s in (-1, 1):
        x = s * SIDE_X
        stack("stone_cut", [(0, 0), (0, .12), (.012, .14), (.012, .155), (.026, .18)], .22, .62, (x, Y, 0), edge=.005)
        end = [(-.27, .245), (-.265, .225), (-.245, .215), (-.235, .195), (-.215, .180)]
        plate("oak", end + [(-p, q) for p, q in end[::-1]] + [(.27, .275), (.262, .283), (-.262, .283), (-.27, .275)], .120, (x, Y, 0), YZ, edge=.004)
        stopped("oak", .105, .135, .283, 2.70, .016, .12, (x, Y, 0))
        stack("oak", [(.008, 2.695), (-.012, 2.708), (-.012, 2.728), (.006, 2.742), (.034, 2.772), (.050, 2.80), (.0522, 2.805)], .105, .135, (x, Y, 0), edge=.003)
        for t in (-1, 1):                    # braces on the sill
            line = [(x, Y + t * .235, .280), (x, Y + t * .215, .40), (x, Y + t * .165, .52), (x, Y + t * .070, .66)]
            forged(line, (1, 0, 0), drawn(.034, 1.35, .15), .014)
            nail((x, Y + t * .074, .645), towards((0, t, 0)), .015)
        drive.band(.105, .135, .030, (x, Y, .315))
        drive.band(.105, .135, .030, (x, Y, HEAD[0] - .045))
        # iron runner for the platen
        plate("steel", rect(.040, .52), .008, (s * (SIDE_X - .0565), Y, 1.90), turned(0, 0, pi / 2) @ turned(pi / 2), edge=.0015)
        for z in (1.68, 2.12):
            nail((s * (SIDE_X - .061), Y, z), towards((-s, 0, 0)), .014)
        brace((s * (SIDE_X - .0525), Y, 2.02), (-s, 0, 0), HEAD[0], .2, .062, .060, .48)
        tusk((s * (SIDE_X + .0525), Y, sum(HEAD) / 2), (s, 0, 0), .050, .110, .080)
    a = SIDE_X - .0525
    # bed under the belt, wedged like the head
    hewn_beam((-a, Y, .600), (a, Y, .600), .11, .12, ((.08, 2 * a - .08),), .012)
    for s in (-1, 1):
        tusk((s * (SIDE_X + .0525), Y, .600), (s, 0, 0), .045, .075, .075)
        box("oak", (.045, .10, .108), (s * .355, Y, .714), edge=.004)          # the belt's cheeks stand on it
    z = sum(HEAD) / 2
    hewn_beam((-a, Y, z), (a, Y, z), .165, HEAD[1] - HEAD[0], ((.07, a - .16), (a + .16, 2 * a - .07)), .014)
    # nut: bronze with a flange below, held by four bolts and two flat irons over the beam
    lathe("bronze", [(.0365, HEAD[0] - .040), (.062, HEAD[0] - .040), (.070, HEAD[0] - .034), (.070, HEAD[0] - .016), (.098, HEAD[0] - .012), (.098, HEAD[0]), (.0365, HEAD[0])], (0, Y, 0), sides=32, edge=.001)
    lathe("bronze", [(.0365, HEAD[1]), (.078, HEAD[1]), (.078, HEAD[1] + .012), (.060, HEAD[1] + .018), (.056, HEAD[1] + .050), (.050, HEAD[1] + .058), (.0365, HEAD[1] + .058)], (0, Y, 0), sides=32, edge=.001)
    for s in (-1, 1):
        for t in (-1, 1):
            nut((s * .062, Y + t * .062, HEAD[0] - .012), towards((0, 0, -1)), .018)
        x = s * .135
        for t in (-1, 1):
            plate("iron_forged", [(-.018, HEAD[0] - .01), (.018, HEAD[0] - .01), (.018, HEAD[1] + .006), (-.018, HEAD[1] + .006)], .007, (x, Y + t * .0865, 0), X90, edge=.0015)
            nail((x, Y + t * .090, z), towards((0, t, 0)), .016)
        for q in (HEAD[0] - .0045, HEAD[1] + .0045):
            box("iron_forged", (.036, .180, .008), (x, Y, q), edge=.0015)


def thread(z0, z1, r0=.0275, r1=.0350, starts=4, steps_each=.012):
    """A steep screw of several threads: right-handed, LEAD metres a turn."""
    n = max(2, round((z1 - z0) / steps_each))
    rings = []
    for i in range(n + 1):
        z = z0 + (z1 - z0) * i / n
        t = 2 * pi * z / m.LEAD
        ring = []
        for k in range(starts):
            for f, r in ((-.30, r0), (-.20, r1), (.20, r1), (.30, r0)):
                a = t + 2 * pi * (k + f) / starts
                ring.append((r * math.cos(a), r * math.sin(a), z))
        rings.append(ring)
    return loft("steel", rings, edge=0, grain=2, sharp=25)


def screw():
    t = m.press_angle(0)
    with moving("press_screw", (0, Y, m.WHEEL_Z + t / (2 * pi) * m.LEAD), turned(0, 0, t), press=1):
        low = LOW + .118 - (m.WHEEL_Z + m.PRESS_LOW / (2 * pi) * m.LEAD)           # seat on the platen, seen from the wheel
        thread(low + .10, -.055)
        lathe("steel", [(0, low), (.030, low), (.034, low + .006), (.034, low + .030), (.026, low + .038), (.026, low + .052), (.040, low + .060), (.040, low + .085), (.030, low + .10), (0, low + .10)], sides=24, edge=.001)
        lathe("steel", [(.0300, -.060), (.0300, .036), (.024, .044), (.024, .060), (0, .060)], sides=20)
        # brass wheel
        R = .455
        rim = [(R - .017, -.010), (R - .010, -.019), (R + .006, -.021), (R + .016, -.012), (R + .018, 0), (R + .016, .012), (R + .006, .021), (R - .010, .019), (R - .017, .010), (R - .017, -.010)]
        lathe("brass", rim, sides=72)
        lathe("brass", [(.030, -.034), (.058, -.034), (.064, -.028), (.064, .010), (.050, .022), (.044, .036), (.030, .036), (.030, -.034)], sides=32, edge=.001)
        curved_spokes(6, .050, R - .012, .014, bend=0, slim=.026, wide=(.046, .060), surface="brass")
        nut((0, 0, .040), None, .042)
        for i in range(6):
            a = pi / 6 + pi / 3 * i
            c = (R * math.cos(a), R * math.sin(a), .016)
            lathe("oak_dark", [(0, .004), (.012, .004), (.010, .014), (.0145, .040), (.0155, .062), (.0110, .088), (.0125, .098), (.008, .107), (0, .109)], c, sides=12)
        # pin of the rod: an eye on the first spoke
        lathe("iron_forged", [(0, -.014), (.026, -.014), (.026, .010), (.014, .013), (.014, .052), (0, .052)], (m.PIN, 0, 0), sides=16)
    with moving("platen", (0, Y, LOW + m.platen(0)), press=1):
        hewn("oak", [(z, .30, .062, c) for z, c in ((-.47, .003), (-.455, .010), (.455, .010), (.47, .003))], at((0, 0, .043), turned(0, pi / 2) @ turned(0, 0, pi / 2)))
        box("iron_forged", (.86, .29, .012), (0, 0, .006), edge=.003)
        for s in (-1, 1):
            box("iron_forged", (.036, .31, .010), (s * .30, 0, .0785), edge=.002)
            for t in (-1, 1):
                nut((s * .30, t * .115, .083), None, .022)
                plate("steel", [(0, .0), (.034, .0), (.034, .012), (.020, .085), (0, .125)], .010, (s * .470, t * .029, .008), X90 if s > 0 else turned(0, 0, pi) @ X90, edge=.0015)
        lathe("bronze", [(0, .074), (.080, .074), (.080, .088), (.056, .096), (.056, .134), (.050, .140), (.0355, .140), (.0355, .118), (0, .118)], sides=32, edge=.001)
        for a in range(4):
            nail((.068 * math.cos(pi / 4 + a * pi / 2), .068 * math.sin(pi / 4 + a * pi / 2), .088), None, .013)


def rod_():
    r = m.PRESS_ECC + .062
    t = m.press_angle(0)
    lean, hinge = m.press_strap(0, t)
    with moving("press_strap", (m.ECC_X, *m.press_eccentric(0)), turned(lean), press=1):
        tube("bronze", (-.020, 0, 0), (.020, 0, 0), r + .006, r + .001, 72, .001)
        tube("iron_forged", (-.017, 0, 0), (.017, 0, 0), r + .030, r + .006, 72, .002)
        for s in (-1, 1):
            box("iron_forged", (.034, .052, .040), (0, 0, s * (r + .042)), edge=.003)
            nut((0, .026, s * (r + .046)), towards((0, 1, 0)), .020)
            nut((0, -.026, s * (r + .046)), towards((0, -1, 0)), .020)
        plate("iron_forged", [(r + .012, -.115), (r + .040, -.050), (m.HINGED - .02, -.026), (m.HINGED + .012, -.026), (m.HINGED + .012, .026), (m.HINGED - .02, .026), (r + .040, .050), (r + .012, .115), (r + .024, .05), (r + .027, 0), (r + .024, -.05)], .026, turn=YZ, edge=.003)
        rod("steel", (0, m.HINGED, -.046), (0, m.HINGED, .046), .0125, 14, edge=.001, rounds=1)
    a, b = map(V, press_ends(0))
    d = b - a
    way = d.normalized()
    up = (V((0, 0, 1)) - way * way.z).normalized()
    with moving("press_rod", a, press=1):
        for s in (-1, 1):
            plate("iron_forged", hull([(0, 0, .026), (.080, 0, .016)], 6), .010, up * s * .034, Matrix((way, up.cross(way), up)).transposed().to_4x4(), edge=.002)
        box("iron_forged", (.040, .034, .078), way * .092, Matrix((way, up.cross(way), up)).transposed().to_4x4(), edge=.004)
        loft("iron_forged", [[(x, y, z) for x, y in eight(w, w, w * .28)] for z, w in ((.10, .034), (.16, .026), (d.length * .5, .034), (d.length - .16, .026), (d.length - .03, .030))], place=at((0, 0, 0), towards(way)), edge=0, grain=2)
        lathe("bronze", [(.0142, -.020), (.032, -.020), (.036, -.010), (.036, .010), (.032, .020), (.0142, .020), (.0142, -.020)], d + V((0, 0, .034)) * 1.0, sides=24, edge=.001)
    # what holds the eye down on its pin goes with the wheel


def make():
    frame_()
    screw()
    rod_()
    slim()
