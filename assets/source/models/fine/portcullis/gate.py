"""What moves in the portcullis: two grates, one behind the other, that slide past each other, their weights and their clockwork.

`open` runs from 0 to 1. The front grate hangs on two chains and rises 3.00 m, from the ground to above the lintel. The back
one shuts the upper half and rises 1.50 m: on its foot sit two pinions, each between a rack on the front grate and one that
stands still in the groove. So the front grate drags the back one after it at half its own speed, and both arrive together.

The chains lie on two wheels of a common shaft at z 4.60 (.159 m: three turns). On the same shaft two smaller wheels carry the
weights in the piers; these go down 2.25 m while the gate goes up. Bevel wheels take the turning to a great wheel of 96
teeth in the middle of the screen, and from there to a fly in the west and to an escape wheel of twelve pointed teeth in
the east. Its anchor lets the gate fall in 72 clicks.

State wedged (wedged.py): `open` stands at 1/6. An iron wedge sits in the eastern groove, the front grate hangs askew on it.
The chains stand in the groove and the slots at full length; there nobody sees how long they are.
"""
from parts.shared import *
from portcullis.light import chain, gear, rivet
from portcullis.frame import FACE, GROOVE, SLOT_LOW, SLOT_X

UP = 3.0
SHAFT = 4.60
BIG, SMALL = UP / (6 * pi), 2.25 / (6 * pi)     # chain wheels
FRONT_Y, BACK_Y = -.150, -.045
HALF = 1.05                                     # half the width of the grates
XS = [-.84 + .21 * i for i in range(9)]
FOOT_F, TOP_F, FOOT_B, TOP_B = .006, 1.55, 1.506, 3.03
CHAIN_X = 1.088
M = .01
WHEEL = V((0, .150, SHAFT - .60))
OUT = (.52, math.sqrt(.54 ** 2 - .52 ** 2))
ESCAPE, FLY = V((OUT[0], .150, WHEEL.z + OUT[1])), V((-OUT[0], .150, WHEEL.z + OUT[1]))
ANCHOR = V((ESCAPE.x, .185, ESCAPE.z + .225))
CLICKS = 72
WEDGED = 1 / 6


def point(x, z, long, wide=.055):
    """A forged point: four hollow faces, a collar where it is welded on."""
    rows = [(.030, long - .004), (.034, long * .84), (.031, long * .66), (.014, long * .22), (.002, 0)]
    points = [p for h, q in rows for p in ((-h, 0, q), (0, -h * .55, q), (h, 0, q), (0, h * .55, q))]
    faces = [(4 * i + q, 4 * i + (q + 1) % 4, 4 * i + 4 + (q + 1) % 4, 4 * i + 4 + q) for i in range(4) for q in range(4)] + [(0, 3, 2, 1), (16, 17, 18, 19)]
    mesh = raw([(x + a, b, z + c) for a, b, c in points], faces)
    shape = bmesh.new()
    shape.from_mesh(mesh)
    bmesh.ops.recalc_face_normals(shape, faces=shape.faces)
    shape.to_mesh(mesh)
    shape.free()
    finish(mesh, "steel", edge=.0015, rounds=1, grain=2)
    box("iron_forged", (wide + .012, .030, .024), (x, 0, z + long), edge=.004, rounds=1)


def grate(low, top, long):
    """Flat bars riveted crosswise: upright ones in front, level ones behind. y 0 lies between them."""
    levels = [low + long + .035, top - .030]
    n = 4
    zs = [levels[0] + (levels[1] - levels[0]) * i / n for i in range(n + 1)]
    for x in XS:
        box("iron_forged", (.052, .012, top - low - long), (x, -.0065, (top + low + long) / 2), edge=.003, rounds=1)
        point(x, low, long)
        for z in zs:
            rivet((x, -.0125, z), towards((0, -1, 0)), .015)
            rivet((x, .0125, z), towards((0, 1, 0)), .012)
    for s in (-1, 1):                                   # stiles, thicker, they run in the groove
        box("iron_forged", (.062, .026, top - low - .02), (s * (HALF - .031), 0, (top + low + .02) / 2), edge=.003, rounds=1)
        for z in zs:
            rivet((s * (HALF - .040), -.0135, z), towards((0, -1, 0)), .014)
    for i, z in enumerate(zs):
        thick = .070 if i in (0, n) else .046
        box("iron_forged", (2 * HALF - .03, .012, thick), (0, .0060, z), edge=.003, rounds=1)
    return zs


def front(parts_only=False):
    """Its zero is the ground. The pointed arch in bronze goes on in the back grate: shut, both together show it whole."""
    zs = grate(FOOT_F, TOP_F, .150)
    for s in (-1, 1):
        x = s * .875
        box("bronze", (.046, .010, TOP_F - .23), (x - s * .0, -.0175, (TOP_F + .23) / 2 - .01), edge=.003, rounds=1)
        for q in (-1, 1):
            box("gold", (.006, .013, TOP_F - .23), (x + q * .023, -.0175, (TOP_F + .23) / 2 - .01), edge=.002, rounds=1)
        for z in (.36, .72, 1.08, 1.44):
            rivet((x, -.0225, z), towards((0, -1, 0)), .012, "gold")
        # rack on the stile, and the eye for the chain
        rack(s * 1.040, .036, FOOT_F + .02, TOP_F, 1)
        box("steel", (.045, .030, .060), (s * 1.070, 0, TOP_F - .035), edge=.004, rounds=1)
    for x in (XS[2], XS[6]):                            # two gilded gears where the bars cross
        gear("gold", 12, .0088, .012, (x, -.020, zs[2]), X90, spokes=0, bore=.010, hub=.022)
    box("steel", (2 * HALF - .15, .010, .030), (0, -.0185, zs[0]), edge=.003, rounds=1)


def rack(x, y, low, top, side):
    """Teeth along a stile, towards `side` in y."""
    m, count = .0060, int((top - low) / (pi * .0060))
    pitch = pi * m
    line = [(0, low)]
    for i in range(count):
        z = low + pitch * i
        line += [(.004, z + pitch * .10), (.004 + 2.0 * m, z + pitch * .34), (.004 + 2.0 * m, z + pitch * .66), (.004, z + pitch * .90)]
    line += [(0, low + pitch * count)]
    line = [(y + side * (q - .010), z) for q, z in line]
    plate("steel", line if side < 0 else line[::-1], .016, (x, 0, 0), SIDE, edge=0)


def back():
    zs = grate(FOOT_B, TOP_B, .110)
    arch = pointed(1.75, FOOT_B + .13, 14, .93)
    top_ = max(z for _, z in arch)
    line = [(-.875, FOOT_B + .10)] + [(x, min(z, TOP_B - .02)) for x, z in arch] + [(.875, FOOT_B + .10)]
    sweep("bronze", [(x, -.0175, z) for x, z in line], rect(.046, .010), edge=.002, rounds=1)
    for q in (-.023, .023):
        sweep("gold", [(x, -.0205, z) for x, z in outward(line, q)], .0042, round_=0)
    z = zs[2] + .02
    with placed((0, -.0225, z), X90):
        gear("gold", 24, .0135, .014, spokes=6, bore=.030, hub=.055, rim=.020)
        gear("steel", 12, .0095, .010, (0, 0, .010), spokes=0, bore=.012, hub=.028)
    for s in (-1, 1):                                   # the pinions that take it along
        box("steel", (.050, .012, .090), (s * 1.045, .010, FOOT_B + .030), edge=.003, rounds=1)
        gear("steel", 12, .0060, .014, (s * 1.066, -.049, FOOT_B + .008), Y90, spokes=0, bore=.008, hub=.014)
        rod("steel", (s * 1.030, -.049, FOOT_B + .008), (s * 1.080, -.049, FOOT_B + .008), .008, 10, edge=0)
        box("steel", (.012, .070, .030), (s * 1.036, -.020, FOOT_B + .008), edge=.002, rounds=1)


def chain_wheel(x, r, surface="steel"):
    """A wheel with pockets for the links between two gilded rims."""
    lathe(surface, [(.030, -.018), (r * .55, -.012), (r - .016, -.012), (r - .014, 0), (r - .016, .012), (r * .55, .012), (.030, .018)], (x, 0, 0), Y90, sides=36)
    for s in (-1, 1):
        lathe("gold", [(r - .030, s * .014 - .003), (r + .008, s * .014 - .003), (r + .008, s * .014 + .003), (r - .030, s * .014 + .003), (r - .030, s * .014 - .003)], (x, 0, 0), Y90, sides=48)
    for i in range(12):
        a = pi / 6 * i
        box(surface, (.020, .018, .014), (x, (r - .010) * math.cos(a), (r - .010) * math.sin(a)), turned(a), edge=.003, rounds=1)


def shaft():
    rod("steel", (-SLOT_X - .10, 0, 0), (SLOT_X + .10, 0, 0), .024, 24)
    for s in (-1, 1):
        chain_wheel(s * CHAIN_X, BIG)
        chain_wheel(s * SLOT_X, SMALL)
        lathe("steel", [(.024, -.020), (.042, -.020), (.042, .020), (.024, .020)], (s * .62, 0, 0), Y90, sides=24, edge=.002)
    with placed((.088, 0, 0), turned(0, -pi / 2)):      # bevel wheel
        bevel()


def bevel():
    """24 teeth, its pitch circle .08 at z .008, the teeth look up z."""
    lathe("gold", [(.020, -.030), (.040, -.030), (.044, -.012), (.078, -.004), (.084, .002), (.062, .024), (.020, .018)], sides=48)
    many(lambda: finish(raw([(.058, -.0045, .022), (.058, .0045, .022), (.086, -.0065, -.002), (.086, .0065, -.002), (.064, -.0022, .030), (.064, .0022, .030), (.0935, -.0035, .006), (.0935, .0035, .006)],
                            [(0, 2, 3, 1), (4, 5, 7, 6), (0, 4, 6, 2), (1, 3, 7, 5), (2, 6, 7, 3), (0, 1, 5, 4)]), "gold", edge=0), [turned(0, 0, 2 * pi * i / 24) for i in range(24)])


def top_axle():
    """Takes the turning from the shaft to the great wheel."""
    with placed((0, .088 - .150, 0), turned(pi / 2)):
        bevel()
    rod("steel", (0, -.07, 0), (0, .060, 0), .015, 16)
    gear("steel", 24, M, .026, (0, 0, 0), X90, spokes=0, bore=.015, hub=.045, phase=pi / 24)


def great_wheel():
    gear("gold", 96, M, .024, (0, 0, 0), X90, spokes=12, bore=.018, hub=.080, rim=.026, hub_surface="steel")
    for s in (-1, 1):
        gear("steel", 12, .012, .008, (0, s * .024, 0), X90, spokes=0, bore=.018, hub=.036)
    rod("steel", (0, -.055, 0), (0, .060, 0), .018, 18)


def escape_wheel():
    n = 12
    saw = []
    for i in range(n):
        for f, q in ((0, .165), (.05, .163), (.16, .126), (.80, .118)):
            a = 2 * pi * (i + f) / n
            saw.append((q * math.cos(a), q * math.sin(a)))
    holes = [[(q * math.cos(m + d), q * math.sin(m + d)) for q, d in ((.048, -.30), (.100, -.40), (.106, 0), (.100, .40), (.048, .30))] for m in (pi / 3 * i for i in range(6))]
    plate("bronze", saw, .012, (0, .035, 0), X90, holes=holes + [circle(.012, 12)], edge=.002, rounds=1)
    gear("steel", 12, M, .034, (0, 0, 0), X90, spokes=0, bore=.012, hub=.030, phase=0)
    rod("steel", (0, -.035, 0), (0, .060, 0), .012, 14)


def anchor():
    """Two pallets over the escape wheel and a short bob."""
    arms = [(-.150, -.105), (-.128, -.118), (-.100, -.048), (-.030, .002), (.030, .002), (.100, -.048), (.128, -.118), (.150, -.105), (.124, -.028), (.040, .034), (0, .042), (-.040, .034), (-.124, -.028)]
    plate("steel", arms, .012, (0, 0, 0), X90, holes=[circle(.010, 12)], edge=.002, rounds=1)
    rod("steel", (0, -.03, 0), (0, .030, 0), .010, 14)
    drawn("steel", [(0, .012, 0), (0, .012, -.20), (0, .012, -.40)], rect(.016, .006), lambda t: 1.0 - .2 * t)
    lathe("gold", [(0, -.012), (.030, -.010), (.050, 0), (.030, .010), (0, .012)], (0, .012, -.42), X90, sides=28)


def fly():
    rod("steel", (0, -.045, 0), (0, .060, 0), .011, 14)
    gear("steel", 12, M, .030, (0, 0, 0), X90, spokes=0, bore=.011, hub=.030, phase=0)
    for a in (0, pi):
        with placed((0, .038, 0), turned(0, a)):
            box("steel", (.010, .008, .09), (0, 0, .06), edge=.002, rounds=1)
            plate("bronze", [(-.040, .075), (.040, .075), (.052, .150), (0, .215), (-.052, .150)], .005, (0, 0, 0), X90 @ turned(0, 0, 0), edge=.001, rounds=1)
            rivet((0, -.004, .10), towards((0, -1, 0)), .009)


def weight():
    """Lead in a bronze jacket, like the weight of a tall clock; its zero is its lower point."""
    r = .098
    lathe("bronze", [(0, 0), (.012, .004), (.020, .022), (.014, .038), (.030, .050), (.070, .080), (r - .006, .105), (r, .115), (r, .780), (r - .006, .790), (.060, .815), (.030, .826), (0, .830)], sides=36)
    for z in (.125, .330, .565, .770):
        lathe("gold", [(r - .002, -.012), (r + .005, -.008), (r + .007, 0), (r + .005, .008), (r - .002, .012)], (0, 0, z), sides=36)
    for i in range(12):                                 # a ring of pointed arches chased into the jacket
        a = pi / 6 * i
        path = [((r + .001) * math.sin(a + x / r), -(r + .001) * math.cos(a + x / r), z) for x, z in [(-.019, .355)] + pointed(.038, .455, 4) + [(.019, .355)]]
        sweep("gold", path, .0028, round_=0)
    sweep("steel", [(.018 * math.sin(t), 0, .850 - .024 * math.cos(t)) for t in (2 * pi * i / 16 for i in range(16))], .006, closed=True, round_=0)


def stands_still():
    """Racks in the groove, chains, bearings, the bar that carries the axles."""
    for s in (-1, 1):
        rack(s * 1.066, -.003, FOOT_B - .06, 3.12, -1)
        box("steel", (.030, .012, 3.12 - FOOT_B + .06), (s * 1.066, .012, (3.12 + FOOT_B - .06) / 2), edge=.002, rounds=1)
        chain("iron_forged", (s * CHAIN_X, -BIG, .25), (s * CHAIN_X, -BIG, SHAFT), .062, .0068)
        chain("iron_forged", (s * SLOT_X, SMALL, SLOT_LOW + .02), (s * SLOT_X, SMALL, SHAFT), .052, .0058)
        for r, x in ((BIG, CHAIN_X), (SMALL, SLOT_X)):  # and over the wheels
            n = 9
            for i in range(n):
                a = pi * (i + .5) / n
                b = pi / n
                p = V((s * x, r * math.cos(a), SHAFT + r * math.sin(a)))
                chain("iron_forged", p - V((0, -math.sin(a), math.cos(a))) * r * b * .46, p + V((0, -math.sin(a), math.cos(a))) * r * b * .46, .062, .0062)
        # bearing of the shaft on a bracket of the pier
        plate("iron_forged", [(-.075, -.12), (-.035, -.16), (.035, -.16), (.075, -.12), (.058, .040), (.030, .062), (-.030, .062), (-.058, .040)], .030, (s * .955, 0, SHAFT), SIDE, holes=[circle(.0245, 20)], edge=.003, rounds=1)
        tube("bronze", (s * .955 - .026, 0, SHAFT), (s * .955 + .026, 0, SHAFT), .036, .0245, 24)
        box("iron_forged", (.17, .15, .026), (s * 1.03, .0, SHAFT - .172), edge=.004, rounds=1)
    # bar behind the wheels with an arm up to the top axle, and short arms to the quick ones
    y = .196
    arms = [((-1.0, WHEEL.z), (1.0, WHEEL.z), .046), ((0, WHEEL.z), (0, SHAFT + .05), .040), ((ESCAPE.x, WHEEL.z), (ESCAPE.x, ANCHOR.z + .035), .034), ((FLY.x, WHEEL.z), (FLY.x, FLY.z + .035), .034)]
    for (x0, z0), (x1, z1), wide in arms:
        beam("steel", (x0, y, z0), (x1, y, z1), .012 if z0 != z1 else wide, wide if z0 != z1 else .012, edge=.003) if False else \
            box("steel", (abs(x1 - x0) or wide, .012, abs(z1 - z0) or wide), ((x0 + x1) / 2, y, (z0 + z1) / 2), edge=.003, rounds=1)
    for p, r in ((WHEEL, .050), (V((0, 0, SHAFT)), .036), (ESCAPE, .032), (FLY, .032), (ANCHOR, .028)):
        lathe("gold", [(r * .35, -.010), (r, -.010), (r, .008), (r * .8, .012), (r * .35, .012)], (p.x, y, p.z), towards((0, 1, 0)), sides=24)


def wedge():
    """An iron wedge driven down between the stile and the edge of the pier, its head beaten broad, and a second, smaller one."""
    with placed((.955, -.212, .790), turned(.05, .09)):
        shape = [(-.016, -.34), (.020, -.34), (.046, .06), (.052, .150), (.064, .166), (.052, .186), (-.050, .186), (-.066, .164), (-.052, .150), (-.046, .06)]
        plate("steel", shape, .056, (0, 0, 0), X90, edge=.006, rounds=2)
        for z in (.158, .172):
            box("steel", (.118, .068, .008), (0, 0, z), turned(0, .04), edge=.003, rounds=1)
    with placed((.968, -.235, .560), turned(-.05, -.12)):
        plate("iron_cast", [(-.010, -.17), (.014, -.17), (.030, .05), (.036, .072), (-.034, .072), (-.028, .05)], .040, (0, 0, 0), X90, edge=.005, rounds=1)


def make():
    turn = math.degrees(6 * pi)
    door = dict(motion="open")
    with moving("grate_front", (0, FRONT_Y, 0), state="ready", states="ready wedged", axis="z", rise=UP, **door):
        front()
    with moving("grate_back", (0, BACK_Y, 0), state="ready", axis="z", rise=UP / 2, **door):
        back()
    with moving("chain_shaft", (0, 0, SHAFT), axis="x", amplitude=-turn, **door):
        shaft()
    for s, name in ((-1, "weight_west"), (1, "weight_east")):
        with moving(name, (s * SLOT_X, SMALL, 3.33), axis="z", rise=-2.25, **door):
            weight()
    with moving("top_axle", (0, .150, SHAFT), axis="y", amplitude=-turn, **door):
        top_axle()
    with moving("great_wheel", WHEEL, axis="y", amplitude=turn / 4, **door):
        great_wheel()
    with moving("escape_wheel", ESCAPE, axis="y", amplitude=-turn * 2, **door):
        escape_wheel()
    with moving("fly", FLY, axis="y", amplitude=-turn * 2, **door):
        fly()
    with moving("anchor", ANCHOR, axis="y", amplitude=5.5, clicks=CLICKS, **door):
        anchor()
    stands_still()
