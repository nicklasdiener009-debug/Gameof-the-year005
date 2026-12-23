"""The reaping beam: two carriages on the rails, a light bridge of pointed arches between them, the reel, the knife and the
tray for the ears. All of it is built where it stands at the start of a round, see plan.py."""
from farmstead.plan import *

WHEELS = (("south", -BASE), ("north", BASE))
SILL = (.545, .645)                     # underside and top of the carriage's sill, above the axles
PULLEY, PULLEY_X = .105, 5.010
KNIFE_Y, BACK_Y = -.060, .055           # the blades, and the iron bar that carries them behind
ENDS = 4.86                             # half the width of the reel
FINGERS, BLADE = 88, .110               # pointed blades and their distance


def make():
    axle = RAIL + WHEEL
    with moving("beam", (0, START, 0), beam="frame"):
        for s in (-1, 1):
            carriage(s, axle)
        bridge()
        hangers()
        fixed_bar()
    for name, y in WHEELS:
        with moving(f"{name}_wheels", (0, START + y, axle), beam="rolls"):
            for s in (-1, 1):
                wheel(s, name == "south")
    with moving("reel", (0, START, AXIS), beam="rolls"):
        reel()
    with moving("knife", (0, START + KNIFE_Y, KNIFE), beam="knife"):
        knife()
    up = KNIFE - .650
    with moving("knife_lever", (4.930, START - BASE + .180, .650), beam="lever", up=round(up, 4)):
        lever(up, axle)
    tilt = at((0, START + HINGE[0], HINGE[1]), turned(tips(START)))
    with moving("tray", tilt.translation, turned(tips(START)), beam="tray"):
        tray()
    with moving("load", tilt.translation, turned(tips(START)), beam="load"):
        load()
    fewer()


def carriage(s, axle):
    x = s * FRAME_X
    timber("oak", (x, -BASE - .16, sum(SILL) / 2), (x, -OFF + .055, sum(SILL) / 2), .072, SILL[1] - SILL[0], .010, .05)
    for y in (-BASE, BASE):                                     # forged boxes below the sill in which the axles turn
        line = [(-.075, SILL[0] - axle), (.075, SILL[0] - axle), (.060, SILL[0] - axle - .020), (.036, -.012)] + [(.036 * math.cos(t), -.012 + .030 * math.sin(t)) for t in (-pi * i / 8 for i in range(1, 8))] + [(-.036, -.012), (-.060, SILL[0] - axle - .020)]
        plate("iron_forged", line[::-1], .056, (x, y, axle), SIDE, holes=[circle(.021, 18)], edge=.003, rounds=1)
        bush((x, y, axle), .0165, .060, more=.005)
        for q in (-.055, .055):
            bolt((x, y + q, SILL[1]), None, .018)
    # a pointed arch of oak carries the reel and, on a slim post, the bridge
    clear, spring, sharp, wood = .560, .180, 1.0, .062
    pointed_frame("oak", clear, spring, wood, .060, (x, 0, SILL[1]), SIDE, sharp=sharp, steps=12, edge=.005, rounds=1, grain=1)
    crown = SILL[1] + tip(clear, spring, sharp)
    # the reel's bearing sits on a cross rail between both timbers
    half = clear / 2 - .012 if AXIS - SILL[1] < spring else next(abs(q) for q, z in pointed(clear, spring, 60, sharp) if z + SILL[1] >= AXIS - .06)
    timber("oak", (x, -half - .02, AXIS - .072), (x, half + .02, AXIS - .072), .050, .062, .006, .03)
    line = [(-.085, -.041), (.085, -.041), (.085, -.028), (.046, -.020)] + [(.046 * math.cos(t), .046 * math.sin(t)) for t in (pi * i / 12 for i in range(1, 12))] + [(-.046, -.020), (-.085, -.028)]
    plate("iron_forged", line, .044, (x, 0, AXIS), SIDE, holes=[circle(.030, 20)], edge=.003, rounds=1)
    bush((x, 0, AXIS), .0205, .048, more=.0095)
    for q in (-.068, .068):
        bolt((x, q, AXIS - .028), None, .016)
    oil_cup((x, 0, AXIS + .045), .7)
    timber("oak", (x, 0, crown + .01), (x, 0, CREST + .02), .066, .072, .009, .05)
    stack("oak", [(0, 0), (-.008, .012), (-.008, .024), (.006, .038), (.012, .060), (.031, .150)], .066, .072, (x, 0, CREST + .02), edge=.003)
    for z in (crown + .075, CHORD + .075):
        band(.066, .072, .026, (x, 0, z), .005)
    # the slot in which the pin of the chain runs up and down
    y, low, high = -OFF, NORTH[1] - R - .055, NORTH[1] + R + .055
    timber("oak", (x, y, SILL[1] - .10), (x, y, high + .060), .060, .062, .008, .05)
    stack("oak", [(0, 0), (.010, .020), (.028, .055)], .060, .062, (x, y, high + .060), edge=.003)
    slot = [(-.0185, low + .030)] + [(.0185 * math.cos(t), low + .030 + .0185 * math.sin(t)) for t in (pi + pi * i / 8 for i in range(1, 8))] + [(.0185, low + .030), (.0185, high - .030)] + [(.0185 * math.cos(t), high - .030 + .0185 * math.sin(t)) for t in (pi * i / 8 for i in range(1, 8))] + [(-.0185, high - .030)]
    outer = [(-.046, low - .030), (0, low - .062), (.046, low - .030), (.040, low + .02), (.040, high - .02), (.046, high + .030), (0, high + .062), (-.046, high + .030), (-.040, high - .02), (-.040, low + .02)]
    plate("iron_forged", outer, .014, (s * SLOT_X, y, 0), SIDE, holes=[flat(slot)], edge=.0025, rounds=1)
    for z in (low - .022, high + .022):
        rod("iron_forged", (s * 5.198, y, z), (s * (SLOT_X - .006), y, z), .013, 14)
        bolt((s * (SLOT_X + .007), y, z), towards((s, 0, 0)), .018)
    # two forged stays keep the slot upright
    for z, q in ((high + .02, .02), (low, .0)):
        a, b = V((x, y - .030, z)), V((x, .150 if q else .25, z + (.10 if q else -.10)))
        sweep("iron_forged", [a, b], rect(.022, .010), edge=.0015)
    # the small belt from the wheel to the reel
    strap(s * PULLEY_X, (-BASE, axle, PULLEY), (0, AXIS, PULLEY), .040, .005)
    # knees from the post to the bridge
    sweep("oak", [(s * (FRAME_X - .030 - .30 * (1 - math.cos(t))), 0, CHORD - .335 + .30 * math.sin(t)) for t in (pi / 2 * i / 8 for i in range(9))], rect(.040, .044), edge=.004, rounds=1)


def wheel(s, driven):
    """An iron wheel with one rim, that keeps it on the rail; the southern one drives the reel, and in the east the knife."""
    x = s * RAIL_X
    with placed((x, 0, 0), Y90):
        k = s
        line = [(.100, -.026), (WHEEL, -.026), (WHEEL, .020), (WHEEL + .018, .023), (WHEEL + .018, .032), (.100, .032), (.100, -.026)]
        line = [(r, -k * z) for r, z in line]
        lathe("iron_forged", line if k < 0 else line[::-1], sides=40, edge=.002, rounds=1)
        curved_spokes(6, .030, .108, .014, bend=.0, slim=.016, wide=(.024, .030))
        lathe("iron_forged", [(.016, -.034), (.034, -.034), (.038, -.028), (.038, .028), (.034, .034), (.016, .034)], sides=24)
    a, b = sorted((s * (4.955 if driven else 5.040), s * (FRAME_X + .058)))
    rod("steel", (a, 0, 0), (b, 0, 0), .0165, 16)
    collar(s * (FRAME_X + .046), 0, 0, (1, 0, 0), .0165, .016, .010)
    if driven:
        pulley(s * PULLEY_X, PULLEY, .046, bore=.0165)
        if s > 0:                                               # three waves on a bronze disc
            wave_disc(4.965)


def wave_disc(x):
    n, r0, r1, half = 48, .040, .074, .006
    points, faces = [], []
    for i in range(n):
        a = 2 * pi * i / n                                      # measured in y, z from the south, where the lever's fork stands
        for r in (r0, r1):
            for q in (-half, half):
                points.append((x + q + wave(a) * (r - .018) / (r1 - .018), r * math.cos(a), r * math.sin(a)))
    for i in range(n):
        k, m = 4 * i, 4 * ((i + 1) % n)
        faces += [(k, k + 2, m + 2, m), (k + 1, m + 1, m + 3, k + 3), (k + 2, k + 3, m + 3, m + 2), (k, m, m + 1, k + 1)]
    mesh = raw(points, faces)
    shape = bmesh.new()
    shape.from_mesh(mesh)
    bmesh.ops.recalc_face_normals(shape, faces=shape.faces)
    shape.to_mesh(mesh)
    shape.free()
    coarse(finish(mesh, "bronze", None, 0, sharp=50))
    lathe("bronze", [(.016, -.018), (.032, -.018), (.032, .018), (.016, .018)], (x, 0, 0), Y90, sides=24)


def wave(a):
    """How far the disc's edge stands aside at this angle when the beam is where it was built."""
    return WAVE_SHARE * STROKE * math.sin(WAVES * a)


WAVE_SHARE = .62


def reel():
    """Six light slats round an iron axle, in four lengths, with pointed spiders at the ends of each."""
    rod("iron_forged", (-5.225, 0, 0), (5.225, 0, 0), .0205, 16)
    cuts = [-ENDS] + [h + q * .048 for h in HANGERS for q in (-1, 1)] + [ENDS]
    for s in (-1, 1):
        pulley(s * PULLEY_X, PULLEY, .046, bore=.0205)
    for a, b in zip(cuts[::2], cuts[1::2]):
        for x in (a + .045, b - .045):
            star = []
            for k in range(6):
                t = pi / 3 * k + pi / 6
                for d, r in ((-.42, .062), (-.075, .13), (-.032, REEL - .040), (.032, REEL - .040), (.075, .13), (.42, .062)):
                    star.append((r * math.cos(t + d), r * math.sin(t + d)))
            plate("iron_forged", flat(star), .008, (x, 0, 0), Y90, holes=[circle(.020, 14)], edge=.0015, rounds=1)
            tube("iron_forged", (x - .006, 0, 0), (x + .006, 0, 0), .212, .200, 36, 0)
            lathe("iron_forged", [(.020, -.022), (.036, -.022), (.038, -.018), (.038, .018), (.036, .022), (.020, .022)], (x, 0, 0), Y90, sides=20)
        for k in range(6):
            with placed(turn=turned(pi / 3 * k + pi / 6)):
                # a slat with a thin iron lip; it stands a little aslant like a hand that gathers
                box("oak", (b - a, .068, .014), ((a + b) / 2, .004, REEL - .034), turned(-.42), edge=.003, rounds=1, grain=0)
                for x in (a + .045, b - .045):
                    bolt((x, .001, REEL - .026), turned(-.42), .014)


def bridge():
    """Two slim chords of oak, between them a board pierced with pointed arches; an iron band under the lower chord takes the pull."""
    long = FRAME_X - .034
    for z, h in ((CHORD, .078), (CREST, .066)):
        timber("oak", (-long, 0, z), (long, 0, z), .062, h, .009, .06)
    box("iron_forged", (2 * long - .30, .040, .008), (0, 0, CHORD - .043), edge=.0015, rounds=1)
    low, high = CHORD + .038, CREST - .032
    bays = 12
    each = 2 * long / bays
    for i in range(bays):
        x0, x1 = -long + each * i + .001, -long + each * (i + 1) - .001
        m = (x0 + x1) / 2
        holes = [arch_hole(each / 3 - .040, .026, .125, m + q * each / 3, 1.0, 5) for q in (-1, 0, 1)]
        plate("oak", [(x0, 0), (x1, 0), (x1, high - low), (x0, high - low)], .026, (0, 0, low), FRONT, holes=holes, edge=.004, rounds=1, grain=1)
        if i:
            for q in (-1, 1):                                   # iron straps over every joint
                box("iron_forged", (.030, .006, CREST - CHORD + .02), (x0, q * .034, (CREST + CHORD) / 2), edge=.0015, rounds=1)
                for z in (CHORD, CREST):
                    nail((x0, q * .037, z), (0, q, 0), .014)


def hangers():
    """Flat iron hangers from the bridge: they hold the reel's axle between its lengths, and end in a foot that carries knife and tray."""
    for x in HANGERS:
        line = [(-.022, CHORD - .02), (-.018, AXIS + .07), (-.040, AXIS + .02), (-.040, AXIS - .02), (-.018, AXIS - .07), (-.016, .93), (.030, .850), (.030, .764), (.315, .764), (.330, .775), (.330, .792), (.090, .800), (.062, .850), (.016, .940), (.018, AXIS - .07), (.040, AXIS - .02), (.040, AXIS + .02), (.018, AXIS + .07), (.022, CHORD - .02)]
        plate("iron_forged", line, .016, (x, 0, 0), SIDE, holes=[circle(.0255, 16, (0, AXIS))], edge=.002, rounds=1)
        bush((x, 0, AXIS), .0205, .024, more=.005)
        for q in (-1, 1):
            box("iron_forged", (.050, .007, .110), (x, q * .0345, CHORD - .005), edge=.0015, rounds=1)
            bolt((x, q * .038, CHORD + .015), towards((0, q, 0)), .016)


def fixed_bar():
    """The bar behind the knife with a pointed finger between every two blades, a smooth board over which the ears come into the tray."""
    long = FRAME_X - .036
    box("iron_forged", (2 * long, .034, .024), (0, BACK_Y - .012, KNIFE - .022), edge=.003, rounds=1)
    finger = lambda: coarse(finish(raw([(-.010, .02, -.004), (.010, .02, -.004), (.010, .02, .006), (-.010, .02, .006), (-.007, -.09, -.004), (.007, -.09, -.004), (0, -.135, .003)],
                                       [(0, 1, 2, 3), (0, 4, 5, 1), (3, 2, 5, 4)[::1], (4, 6, 5), (0, 3, 4), (1, 5, 2), (4, 5, 6)]), "iron_forged", None, 0))
    many(finger, [((i - FINGERS / 2 + .5) * BLADE, BACK_Y - .012, KNIFE - .018) for i in range(FINGERS)])
    # the board, bent a little upwards at its northern edge
    points = [(BACK_Y - .030, KNIFE + .012), (.10, KNIFE + .010), (.19, KNIFE + .022), (HINGE[0] - .020, KNIFE + .050)]
    cuts = [-ENDS] + [h + q * .012 for h in HANGERS for q in (-1, 1)] + [ENDS]
    for a, b in zip(cuts[::2], cuts[1::2]):
        ring = points + [(y, z - .009) for y, z in points[::-1]]
        plate("oak", ring[::-1], b - a, ((a + b) / 2, 0, 0), SIDE, edge=.002, rounds=1, grain=2)
    # the rail that carries the hinges of the tray, held at both ends by the carriages
    y, z = HINGE
    rod("iron_forged", (-long, y, z), (long, y, z), .0095, 12)
    for s in (-1, 1):
        plate("iron_forged", hull([(-OFF * .52, SILL[1] + .015, .022), (y, z, .024)], 8), .010, (s * (long - .004), 0, 0), SIDE, edge=.002, rounds=1)
        plate("iron_forged", hull([(-.03, SILL[1] + .015, .022), (BACK_Y - .012, KNIFE - .022, .022)], 8), .010, (s * (long - .004), 0, 0), SIDE, edge=.002, rounds=1)
    for x in HANGERS:
        lathe("iron_forged", [(.009, -.012), (.017, -.012), (.017, .012), (.009, .012)], (x, y, z), Y90, sides=16)
        sweep("iron_forged", bent([(x, .305, .784), (x, y + .018, .800), (x, y + .004, z - .014)], .012, 3), rect(.014, .010), edge=.001)


def knife():
    """Pointed blades with two edges, riveted on a flat bar: they slide to and fro over the fingers."""
    box("iron_forged", (FINGERS * BLADE - .06, .030, .006), (0, .052, .004), edge=.001, rounds=1)
    w = BLADE / 2 - .004
    blade = lambda: coarse(finish(raw([(-w, .040, 0), (w, .040, 0), (w * .82, -.015, 0), (0, -.085, 0), (-w * .82, -.015, 0), (0, .040, .008), (0, -.070, .005)],
                                      [(0, 4, 3, 2, 1), (0, 5, 6, 4), (4, 6, 3), (3, 6, 2), (2, 6, 5, 1), (0, 1, 5)]), "steel", None, 0, sharp=12))
    many(blade, [((i - FINGERS / 2 + 1) * BLADE, 0, .002) for i in range(FINGERS - 1)])
    many(lambda: coarse(lathe("bronze", [(.007, 0), (.005, .004), (0, .005)], sides=6)), [((i - FINGERS / 2 + 1) * BLADE, .052, .007) for i in range(FINGERS - 1)])
    # its eastern end reaches the lever
    box("iron_forged", (.150, .024, .008), (FINGERS / 2 * BLADE + .015, .052, .003), edge=.0015, rounds=1)


def lever(up, axle):
    """Upright lever between the waved disc and the knife. Its middle is its pivot; it swings along the beam."""
    down = .650 - axle
    sweep("iron_forged", bent([(0, -.18 + KNIFE_Y + BASE + .052, up - .004), (0, .02, up - .05), (0, 0, 0), (0, -.02, -down + .04), (0, -.075, -down)], .03, 4), rect(.012, .020), edge=.0015)
    lathe("iron_forged", [(.004, -.016), (.018, -.016), (.018, .016), (.004, .016)], (0, 0, 0), X90, sides=16)


def tray():
    """A shallow trough of thin boards on iron ribs. Its arms with their weights keep it level; two posts beside the rails hold them back."""
    wide, long = .325, ENDS - .02
    floor_ = [(.004, .006), (.020, -.026), (.170, -.040), (.290, -.012), (wide, .050)]
    for (y0, z0), (y1, z1) in zip(floor_[1:], floor_[2:]):
        t = math.atan2(z1 - z0, y1 - y0)
        d = math.dist((y0, z0), (y1, z1))
        n = 4
        for i in range(n):
            a, b = -long + 2 * long * i / n, -long + 2 * long * (i + 1) / n
            box("oak", (b - a - .002, d - .001, .009), ((a + b) / 2, (y0 + y1) / 2 - .0045 * -math.sin(t), (z0 + z1) / 2 - .0045 * math.cos(t)), turned(t), edge=.002, rounds=1, grain=0)
    ribs = [-long + .008, *[h + q * .62 for h in (-3.65, -1.22, 1.22, 3.65) for q in (-1, 1)], long - .008]
    for x in ribs:
        line = [(-.012, -.004), (.010, -.040), (.170, -.058), (.298, -.028), (wide + .012, .048), (wide + .002, .054), (.285, -.012), (.170, -.043), (.022, -.028), (.010, .010), (-.006, .012)]
        plate("iron_forged", line, .012, (x, 0, 0), SIDE, edge=.0015, rounds=1)
    for s in (-1, 1):                                           # closed ends and the arms
        plate("oak", [(.012, -.020), (.170, -.036), (.288, -.008), (wide - .004, .050), (.300, .085), (.06, .085), (.006, .030)], .014, (s * (long - .022), 0, 0), SIDE, edge=.003, rounds=1, grain=0)
        x = s * (RAIL_X - .115)
        tube("iron_forged", (x - .012, 0, 0), (x + .012, 0, 0), .020, .010, 16, .0015)
        plate("iron_forged", [(-.010, -.012), (-.008, -ARM - .020), (.008, -ARM - .020), (.010, -.012)], .010, (x, 0, 0), SIDE, edge=.0015, rounds=1)
        lathe("iron_forged", [(0, -.030), (.018, -.026), (.030, -.012), (.033, 0), (.030, .012), (.018, .026), (0, .030)], (x, 0, -ARM - .046), sides=16)
        a, b = sorted((x, s * (long - .01)))
        rod("iron_forged", (a, .040, -.024), (b, .040, -.024), .008, 8)
        sweep("iron_forged", [(x, .040, -.024), (x, .004, -.010)], rect(.010, .016), edge=.001)


def load():
    """Cut ears in the tray; the heap grows from its floor as the beam goes south."""
    d = random.Random(5)
    long = ENDS - .10
    n, points, faces = 44, [], []
    ys = [(.035, -.022), (.085, .012), (.150, .030), (.215, .026), (.265, .008), (.296, -.004)]
    for i in range(n + 1):
        for y, z in ys:
            points.append((-long + 2 * long * i / n, y, z + (d.uniform(-.014, .014) if y not in (ys[0][0], ys[-1][0]) else 0) - (.02 if i in (0, n) else 0)))
    m = len(ys)
    faces = [(i * m + j, (i + 1) * m + j, (i + 1) * m + j + 1, i * m + j + 1) for i in range(n) for j in range(m - 1)]
    coarse(sheet("straw", points, faces, grain=1))
    points, faces = [], []
    for i in range(420):
        x, y = d.uniform(-long, long), d.uniform(.08, .24)
        a = d.gauss(pi / 2, .5)
        h = V((math.cos(a), math.sin(a), 0)) * d.uniform(.07, .11)
        up = d.uniform(-.02, .035)
        p, q = V((x, y, .030)) - h, V((x, y, .040)) + h + V((0, 0, up))
        q.y, p.y = min(q.y, .315), max(p.y, .02)
        q.z = max(q.z, .06 if q.y > .29 else .02)
        ear(points, faces, p, q, .005, .012, .08)
    coarse(sheet("straw", points, faces, grain=1))
