"""What the joiners need: racks between the posts, planes, augers, templates, a saw, a stack of boards, shavings; the two
lanterns and the key part in its cage."""
import kit
from hearth.drive import box, hull, lathe, nail, nut, plate, rivet, tube
from joiner_bench import motion as m
from joiner_bench.house import BEAM, PX, ROWS, under
from parts.shared import flat
from workshops.shared import *

OUT = .0825                                 # face of a post from its middle


def rack(s, y0, y1):
    """Two rails pegged between two posts, tools on their outer side. Drawn as seen by someone who stands outside: p
    runs to the right, q up, z towards the viewer."""
    x = s * PX
    here = Matrix(((0, 0, s, x), (s, 0, 0, (y0 + y1) / 2), (0, 1, 0, 0), (0, 0, 0, 1)))
    half = (y1 - y0) / 2 - OUT
    with placed((0, 0, 0), here):
        for q, high in ((1.32, .085), (1.93, .085)):
            loft("oak", [[(z, a + q, b) if False else (z, q + a, b) for a, b in eight(high, .045, c)] for z, c in ((-half, .002), (-half + .06, .002), (-half + .09, .010), (half - .09, .010), (half - .06, .002), (half, .002))], edge=0, grain=0)
        for t in (-1, 1):
            for q in (1.32, 1.93):
                peg((t * (half + .035), q, OUT), (0, 0, 1), .010)
        shelf_ = half * .42
        box("oak", (2 * shelf_, .024, .150), (0, 1.375, .075), edge=.003)      # the lower rail bears a shelf
        for t in (-1, 1):
            forged([(t * shelf_ * .8, 1.29, .026), (t * shelf_ * .8, 1.32, .040), (t * shelf_ * .8, 1.350, .085), (t * shelf_ * .8, 1.3625, .140)], (1, 0, 0), .022, .008)
        return half


def on_rack(s, y0, y1):
    return Matrix(((0, 0, s, s * PX), (s, 0, 0, (y0 + y1) / 2), (0, 1, 0, 0), (0, 0, 0, 1)))


def hook(p, q, z=.0225):
    """A forged nail that a tool hangs on."""
    rod("iron_forged", (p, q, z - .002), (p, q + .006, z + .040), .0035, 6, edge=0)
    rod("iron_forged", (p, q + .006, z + .038), (p, q + .018, z + .042), .0035, 6, edge=0)


def plane(p, long=.36, turn=0.0):
    """A wooden plane on the shelf: stock, iron, wedge, horn."""
    with placed((p, 1.387, .075), turned(0, turn)):
        w = .058
        plate("oak", [(-long / 2, 0), (long / 2, 0), (long / 2, .058), (long * .12, .066), (-long / 2 + .02, .062), (-long / 2, .050)], w, edge=.003)
        plate("steel", [(-.028, .010), (-.022, .010), (.030, .128), (.022, .132)], w * .62, (.03, 0, 0), edge=.0008)
        plate("oak_dark", [(-.018, .030), (.012, .064), (.036, .118), (.024, .118)], w * .55, (.03, 0, 0), edge=.002) if False else plate("oak_dark", [(-.004, .045), (.014, .050), (.052, .112), (.040, .122)], w * .55, (.03, 0, 0), edge=.002)
        lathe("oak_dark", [(0, 0), (.013, 0), (.010, .018), (.016, .046), (.012, .064), (0, .070)], (-long / 2 + .055, .058, 0), towards((-.25, 1, 0)), sides=12)


def auger(p, q, long=.46):
    """A T-shaped auger hanging by its handle from two nails."""
    for t in (-1, 1):
        hook(p + t * .05, q - .022)
    with placed((p, q, .045)):
        lathe("oak_dark", [(0, -.15), (.010, -.148), (.014, -.11), (.012, -.03), (.017, 0), (.012, .03), (.014, .11), (.010, .148), (0, .15)], turn=Y90, sides=12)
        lathe("steel", [(.007, 0), (.006, long * .5), (.006, long * .55)], turn=X90, sides=8)
        rings = []
        for i in range(29):
            t = i / 28
            a = 2 * pi * 4.5 * t
            r, b = .013 * (1 - .75 * max(0, (t - .85) / .15)), .0032
            c, s = math.cos(a), math.sin(a)
            rings.append([(u * c - v * s, -long * (.5 + .5 * t), u * s + v * c) for u, v in ((-r, -b), (r, -b), (r, b), (-r, b))])
        loft("steel", rings, edge=0, grain=1)


def bow_saw(p, q):
    """A frame saw: two curved cheeks, a stretcher, the blade, a twisted cord with its toggle."""
    hook(p, q + .006)
    with placed((p, q, .034)):
        for t in (-1, 1):
            line = [(t * (.245 + .030 * math.sin(pi * i / 8)), .055 - .36 * i / 8, 0) for i in range(9)]
            forged(line, (0, 0, 1), .022, lambda u: .024 + .012 * math.sin(pi * u), surface="oak")
        box("oak", (.52, .022, .016), (0, -.125, 0), edge=.003)
        plate("steel", [(-.25, -.312), (.25, -.312)] + [(.25 - .5 * i / 40, -.284 - (.006 if i % 2 else 0)) for i in range(41)], .0016, edge=0) if False else \
            plate("steel", [(.25 - .5 * i / 40, -.318 - (.007 if i % 2 else 0)) for i in range(41)] + [(-.25, -.290), (.25, -.290)], .0016, edge=0)
        for off in (-1, 1):
            sweep("rope", [(-.245 + .49 * i / 24, .036 + .0035 * math.cos(2 * pi * i / 5 + off * pi / 2), .0035 * math.sin(2 * pi * i / 5 + off * pi / 2)) for i in range(25)], .0028, round_=0)
        box("oak_dark", (.012, .150, .006), (0, -.030, .008), edge=.001)


def template(p, q, kind):
    """Thin patterns that the joiners lay on the wood: an arch, a wheel, a jaw of this very bench."""
    hook(p, q - .004)
    with placed((p, q, .034)):
        if kind == "arch":
            line = pointed(.26, 0, 9)
            plate("oak", flat([(x, y - .245) for x, y in outward(line, .040)[::-1]] + [(x, y - .245) for x, y in line]), .009, edge=.001)
        elif kind == "wheel":
            r = .135
            teeth = [(k * math.cos(a), k * math.sin(a) - r) for i in range(24) for f, k in ((-.30, r - .012), (-.16, r + .008), (.16, r + .008), (.30, r - .012)) for a in (2 * pi * (i + f) / 24,)]
            holes = [[((.066 + .030 * math.cos(b)) * math.cos(a) - .030 * math.sin(b) * math.sin(a), (.066 + .030 * math.cos(b)) * math.sin(a) + .030 * math.sin(b) * math.cos(a) - r) for b in (2 * pi * i / 12 for i in range(12))] for a in (2 * pi * k / 6 for k in range(6))]
            plate("oak", teeth, .009, holes=holes + [circle(.009, 10, (0, -.013))], edge=0)
        else:
            plate("oak", [(-.17, -.25), (.14, -.25), (.14, -.20)] + [(.02 + .12 * (1 - t), -.20 + .20 * (.5 - .5 * math.cos(pi * t))) for t in (i / 8 for i in range(1, 9))] + [(-.17, 0)], .009, edge=.001)


def square(p, q):
    hook(p, q - .010)
    with placed((p, q, .032)):
        box("oak_dark", (.030, .20, .016), (-.012, -.100, 0), edge=.002)
        plate("steel", [(-.027, -.03), (.24, -.03), (.24, 0), (-.027, 0)], .003, edge=.0006)


def boards():
    """Sawn boards on two bearers, west of the first belt."""
    d = dice()
    x0, y0 = -3.72, -2.86
    for y in (-.85, .85):
        box("oak", (.52, .09, .08), (x0, y0 + y, .04), edge=.005)
    for r in range(5):
        for i in range(3 if r < 4 else 2):
            x = x0 - .165 + .165 * i + d.uniform(-.006, .006)
            long = d.uniform(2.05, 2.35)
            box("oak", (.150, long, .030), (x, y0 + d.uniform(-.05, .05), .080 + .015 + r * .046), turned(0, 0, d.uniform(-.008, .008)), edge=.0025, rounds=1)
        if r < 4:
            for y in (-.8, 0, .8):
                box("oak", (.50, .022, .015), (x0, y0 + y, .080 + .0375 + r * .046), edge=0)


def basket():
    """A tub with pegs for the bench, at the feet of the eastern frame."""
    with placed((1.28, .62, .045)):
        lathe("oak", [(0, .012), (.140, .012), (.140, 0), (.158, 0), (.182, .250), (.168, .250), (.147, .030), (0, .030)], sides=14, edge=.002)
        for z, r in ((.060, .1635), (.195, .1770)):
            tube("iron_forged", (0, 0, z - .011), (0, 0, z + .011), r + .004, r - .004, 28, .001)
        d = dice()
        for i in range(34):
            a, r = d.uniform(0, 2 * pi), .125 * math.sqrt(d.random())
            z = .20 + .035 * (1 - r / .13) + d.uniform(0, .02)
            way = V((d.uniform(-1, 1), d.uniform(-1, 1), d.uniform(-.25, .35))).normalized()
            kit._repeat(("spare", 1), lambda: lathe("oak", [(0, -.045), (.008, -.045), (.0095, -.02), (.0085, .040), (0, .045)], sides=6), at((r * math.cos(a), r * math.sin(a), z), towards(way)))


def shavings():
    """Curls from the planes, swept together under the rack and lost beside the bench."""
    d = dice()

    def curl_():
        rings = []
        for i in range(12):
            a = 2 * pi * 1.4 * i / 11
            r = .010 + .0045 * i / 11
            rings.append([(-.011 + .010 * i / 11, r * math.cos(a), r * math.sin(a)), (.011 + .010 * i / 11, r * math.cos(a), r * math.sin(a))])
        return finish(raw([p for ring in rings for p in ring], [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(11)]), "straw", edge=0)
    spots = [(-3.42 + d.gauss(0, .16), 2.8 + d.gauss(0, .45), 0) for _ in range(46)] + [(.98 + d.gauss(0, .10), .55 + d.gauss(0, .15), .045) for _ in range(16)] + \
            [(3.42 + d.gauss(0, .16), -2.8 + d.gauss(0, .45), 0) for _ in range(34)]
    for x, y, z in spots:
        k = d.uniform(.7, 1.5)
        kit._repeat(("curl", 1), curl_, at((x, y, z + .012 * k), turned(0, d.uniform(-.3, .3), d.uniform(0, 6))) @ Matrix.Diagonal((k, k, k, 1)))


def lantern(x, y, number):
    """An iron lantern with horn panes on a chain from the hammer beam's nose."""
    top = BEAM[0]
    z = 2.42
    rod("iron_forged", (x, y, top - .05), (x, y, top), .006, 8, edge=0)
    chain("iron_forged", (x, y, z + .285), (x, y, top - .045), .046, .0040)
    with placed((x, y, z)):
        lathe("iron_forged", [(0, -.018), (.012, -.012), (.050, 0), (.088, 0), (.088, .012), (0, .012)], sides=6, edge=.001)
        lathe("iron_forged", [(.094, .196), (.094, .204), (.050, .236), (.022, .250), (.016, .272), (.008, .280), (0, .281)], sides=6, edge=.001)
        for i in range(6):
            a = pi / 3 * i
            c = V((.080 * math.cos(a), .080 * math.sin(a), 0))
            box("iron_forged", (.009, .009, .188), c + V((0, 0, .104)), turned(0, 0, a), edge=.001)
            with placed(turn=turned(0, 0, a + pi / 6)):
                plate("iron_forged", [(-.038, .150), (-.038, .196), (.038, .196), (.038, .150)] + pointed(.066, .130, 5)[::-1], .004, (.0695, 0, 0), turned(0, 0, pi / 2) @ X90, edge=0)
        lathe("hot", [(0, .034), (.010, .040), (.013, .058), (.007, .086), (0, .104)], sides=10)
        lathe("iron_cast", [(0, .012), (.022, .012), (.018, .032), (0, .034)], sides=12)
        mark(f"light_{number}", (0, 0, .07))


def make():
    a, b = ROWS[2], ROWS[3]
    rack(-1, a, b)
    with placed((0, 0, 0), on_rack(-1, a, b)):
        plane(-.40, .42), plane(.02, .30, .12), plane(.36, .22, -.2)
        bow_saw(-.86, 1.955), auger(-.36, 1.93, .50), auger(-.02, 1.93, .42)
        template(.36, 1.93, "arch"), template(.74, 1.93, "wheel"), square(1.02, 1.93)
    a, b = ROWS[0], ROWS[1]
    rack(1, a, b)
    with placed((0, 0, 0), on_rack(1, a, b)):
        plane(-.30, .36, .1), plane(.22, .46)
        template(-.98, 1.93, "jaw"), template(-.58, 1.93, "wheel"), auger(-.20, 1.93, .40), auger(.14, 1.93, .48), auger(.48, 1.93, .36)
        bow_saw(.96, 1.955)
    boards()
    basket()
    shavings()
    lantern(-2.02, -1.45, 1)
    lantern(2.02, -1.45, 2)
    heart((-PX, ROWS[0] - OUT, 1.95), pi / 2)
