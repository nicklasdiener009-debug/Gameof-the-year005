"""The seven planets and what drives them: toothed hoops on both faces of the stone ring, each with a pinion on its rim,
an axle out to a worm wheel and a worm on an upright shaft; the shafts get their turns from the side ports."""
from portal.common import *
from kit import *
from parts.machine import coupling

# planet: (distance from the middle, distance from the face plane, size, stuff)
PLANETS = {(-1, 0): (6.735, 1.05, .20, "gold"), (-1, 1): (6.373, 1.50, .20, "enamel_white"), (-1, 2): (6.735, 1.50, .14, "bronze"), (-1, 3): (6.373, 1.05, .14, "heart"),
           (1, 0): (6.735, 1.50, .15, "bronze"), (1, 1): (6.373, 1.05, .18, "gold"), (1, 2): (6.735, 1.05, .13, "enamel_white")}
START = {(-1, 0): 58, (-1, 1): 122, (-1, 2): 200, (-1, 3): 335, (1, 0): 40, (1, 1): 150, (1, 2): 255}


def module(hoop):
    return 2 * HOOP_R[hoop] / TEETH


def toothed(r, m, thick, y):
    flank = ((-.62, -1.2), (-.42, -.2), (-.22, 1), (.22, 1), (.42, -.2), (.62, -1.2))
    outline = [((r + h * m) * math.cos(a), (r + h * m) * math.sin(a)) for i in range(TEETH) for f, h in flank for a in (2 * pi * (i + f * .5) / TEETH,)]
    plate("bronze", outline, thick, (0, y, CZ), X90, holes=[circle(r - .065, 144)], edge=0)


def ratio(face, hoop):
    """Turns of the hoop for one of the drive shaft."""
    n = next(d[4] for d in DRIVES if d[0] == face and d[1] == hoop)
    return PINION / (n * TEETH)


def hoop(face, k):
    r, y = HOOP_R[k], face * HOOP_Y[k]
    dist, out, size, stuff = PLANETS[face, k]
    with moving(f"hoop_{'s' if face < 0 else 'n'}_{k + 1}", (0, y, CZ), spin="y", ratio=ratio(face, k)):
        with placed((0, -y, -CZ)):
            toothed(r, module(k), .07, y)
            a = math.radians(START[face, k])
            # the arm: in from the hoop, then out past the other hoops to the planet
            root = at_angle(r - .05, a, y)
            elbow = at_angle(dist, a, y + face * .05)
            end = at_angle(dist, a, face * out)
            beam("gold", root, at_angle(dist - .04, a, y), .07, .045, edge=.012)
            rod("gold", at_angle(dist, a, y - face * .03), end, .028, sides=8)
            lathe("bronze", [(0, -.04), (.038, 0), (0, .04)], elbow, towards((0, face, 0)), 12)
            lathe(stuff, [(0, -size)] + [(size * math.cos(q), size * math.sin(q)) for q in (-pi / 2 + pi * i / 10 for i in range(1, 10))] + [(0, size)], end, sides=20)
            if stuff != "heart":
                sweep("gold", [end + V((size * 1.01 * math.cos(q), 0, size * 1.01 * math.sin(q))) for q in (2 * pi * i / 24 for i in range(24))], .012, closed=True, round_=1)
            if (face, k) in ((-1, 0), (1, 1)):           # two of them wear a ring
                lathe("gold", [(size * 1.25, -.008), (size * 1.75, -.008), (size * 1.75, .008), (size * 1.25, .008), (size * 1.25, -.008)], end, turned(.45, .25, 0), 32)
            if (face, k) == (-1, 2):                     # and one has a moon
                p = end + V((0, 0, size + .14))
                rod("gold", end, p, .01, sides=6)
                lathe("enamel_white", [(0, -.055), (.055, 0), (0, .055)], p, sides=10)


def drive(face, k, side, up, n):
    r = HOOP_R[k]
    m = module(k)
    reach = r + PINION * m / 2
    a = math.acos(PIN_X / reach)
    a = (a if up > 0 else -a) if side > 0 else (pi - a if up > 0 else pi + a)
    p = at_angle(reach, a)
    y, far = face * HOOP_Y[k], face * SHAFT_Y
    turns = -ratio(face, k) * TEETH / PINION
    with moving(f"pinion_{'s' if face < 0 else 'n'}_{k + 1}", (p.x, y, p.z), spin="y", ratio=turns):
        gear("gold", PINION, m, .07, turn=X90, spokes=6, bore=.06, hub=.12, rim=.07, phase=(a + pi + pi / PINION) % (2 * pi / PINION))
        rod("steel", (0, -face * .09, 0), (0, far - y + face * .1, 0), .05, sides=12)
        gear("bronze", 24, .035, .09, (0, far - y, 0), X90, spokes=4, bore=.06, hub=.1)
    # bearing of the axle on an arm from the upright shaft's post
    by = far - face * .2
    tube("iron_forged", (p.x, by - .08, p.z), (p.x, by + .08, p.z), .12, .052, sides=16)
    beam("iron_forged", (p.x, by, p.z - .11), (side * SHAFT_X, by, p.z - .5), .07, .1)


def shaft_of(face, side):
    """The upright shaft of one corner: bevel wheels below, its worms, a post with three bearings."""
    x, y = side * SHAFT_X, face * SHAFT_Y
    mine = [d for d in DRIVES if d[0] == face and d[2] == side]
    heights = []
    for _, k, _, up, _ in mine:
        reach = HOOP_R[k] + PINION * module(k) / 2
        heights.append(CZ + up * reach * math.sin(math.acos(PIN_X / reach)))
    top = max(heights) + .7
    with moving(f"upright_{'s' if face < 0 else 'n'}{'w' if side < 0 else 'e'}", (x, y, SHAFT), spin="z", ratio=1.0):
        rod("steel", (0, 0, .1), (0, 0, top - SHAFT), .09, sides=8)
        lathe("bronze", [(.06, 0), (.24, 0), (.12, .14), (.06, .14)], (0, 0, .12), sides=24)
        for h in heights:           # the worm: a thread wound round the shaft
            path = [(.11 * math.cos(q), .11 * math.sin(q), h - SHAFT - .24 + .48 * q / (8 * pi)) for q in (pi * i / 8 for i in range(65))]
            sweep("bronze", path, .032, round_=1)
    px = x + side * .42
    stack("stone_cut", [(0, 0), (0, .35), (.08, .5)], .55, .55, (px, y, 0))
    lathe("iron_forged", [(.19, .45), (.19, .75), (.13, .95), (.1, top - .1), (.16, top), (0, top + .08)], (px, y, 0), sides=8)
    for z in (1.0, top * .42, top * .72):
        lathe("gold", [(.11, z), (.17, z + .05), (.17, z + .12), (.11, z + .17)], (px, y, 0), sides=12)
    lathe("gold", [(0, 0), (.09, .1), (.03, .22), (0, .6)], (px, y, top + .03), sides=10)
    for z in [2.6, top - .05] + [h - .55 for h in heights if h - .55 > 3.2]:
        beam("iron_forged", (px, y, z), (x, y, z), .08, .09)
        tube("bronze", (x, y, z - .09), (x, y, z + .09), .17, .093, sides=16)
    for z in (2.7, 7.0):            # stays back to the buttress
        sweep("iron_forged", [(px, y, z), (px, face * 1.2, z + .5), (side * 7.25, face * .35, z + .3)], .05, round_=1)


def side_shaft(side):
    """From the port: the main shaft, a bevel pair, a cross shaft under both uprights."""
    x = side * SHAFT_X
    name = "w" if side < 0 else "e"
    with moving(f"main_shaft_{name}", (side * 8.2, 0, SHAFT), spin="x", ratio=-1.0):
        rod("iron_forged", (-side * .72, 0, 0), (side * .75, 0, 0), .07, sides=8)
        lathe("bronze", [(.075, 0), (.34, 0), (.2, .17), (.075, .17)], (-side * .73, 0, 0), turned(0, side * pi / 2, 0), 24)
    with placed((side * 8.2, 0, 0)):
        coupling(side, .8)
    for bx in (side * 7.95, side * 8.65):
        stand(bx, 0, braced=True)
    with moving(f"cross_shaft_{name}", (x, 0, SHAFT), spin="y", ratio=-side * 1.0):
        rod("steel", (0, -SHAFT_Y - .1, 0), (0, SHAFT_Y + .1, 0), .055, sides=12)
        lathe("bronze", [(.06, 0), (.34, 0), (.2, .17), (.06, .17)], (0, 0, 0), Y90 if side < 0 else turned(0, -pi / 2, 0), 24)
        for face in (-1, 1):
            lathe("bronze", [(.06, 0), (.24, 0), (.12, .14), (.06, .14)], (0, face * (SHAFT_Y - .24) , 0), towards((0, face, 0)), 24)
    for face in (-1, 1):
        for y in (face * .75, face * 1.55):
            tube("bronze", (x, y - .08, SHAFT), (x, y + .08, SHAFT), .12, .058, sides=16)
            stack("iron_forged", [(0, 0), (0, .1), (.05, .16), (.05, SHAFT - .1)], .24, .2, (x, y, 0))


def make():
    for face, k, side, up, n in DRIVES:
        hoop(face, k)
        drive(face, k, side, up, n)
    for face in (-1, 1):
        for side in (-1, 1):
            shaft_of(face, side)
        for a in (pi * .5, pi * .28, pi * .72):     # guide shoes that hold the hoops to the stone
            for k in range(4 if face < 0 else 3):
                p = at_angle(HOOP_R[k] - .1, a + .03 * k, face * HOOP_Y[k])
                rod("iron_forged", (p.x, face * .4, p.z), (p.x, p.y + face * .05, p.z), .022, sides=6)
                lathe("iron_forged", [(0, -.04), (.05, -.04), (.05, .04), (0, .04)], p, towards((0, face, 0)), 10)
    for side in (-1, 1):
        side_shaft(side)
    light()
