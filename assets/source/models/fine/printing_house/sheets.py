"""The drying line: one endless chain, 50 m long, that carries 50 clips on an iron rail from the presses up under the roof
and round, down again to the stacking table, and empty back along the west wall.

The rail is a T with its foot up side down; each clip hangs on two small wheels that run on the foot, and the chain under it
draws them all. The chain has links of one eye each, so it bends to all sides. Six toothed wheels turn it round the level
corners; the one over the main shaft in the west drives (drive.py). In the presses' hall crooked posts hold the rail,
higher up it hangs on rods from the ribs, along the walls it lies on scrolled brackets.

Behind the presses a sheet is held into an open clip, one after the other from west and east, so that from there on every
clip is full. In the north a frame like those of the presses lays each sheet on the finished pile; after six the pile is
pushed on to the belt. Here are also the ends of the belts.
"""
from parts import belt_end, belt_trestle
from printing_house import moves
from printing_house.tools import *

FOOT = .060                             # from the chain up to the rail's foot
COUNT = P.CLIPS * P.EACH


def link():
    """From its own pin back to the next one: an eye above, an eye below."""
    half = P.LINK / 2
    sections = []
    for x, w, z in ((-half - .012, .006, -.0045), (-half, .0125, -.0045), (-half + .014, .010, -.0045), (-half + .032, .0065, -.002), (half - .032, .0065, .002), (half - .014, .010, .0045), (half, .0125, .0045), (half + .012, .006, .0045)):
        sections.append([(x, -w, z - .004), (x, w, z - .004), (x, w, z + .004), (x, -w, z + .004)])
    return loft("steel", sections)


def pin():
    return lathe("steel", [(0, -.018), (.007, -.018), (.0085, -.008), (.0085, .010), (.0055, .018), (0, .018)], sides=6)


def chain_line():
    """The chain in stretches that keep their shape while they go on by one link: straight ones and corners are long,
    where the way begins to climb they are short."""
    at_ = [(i + .5) * P.LINK for i in range(COUNT)]
    spots = [P.spot(s) for s in at_]

    def differs(a, b):
        return ((spots[b % COUNT][1] - spots[a][1] + pi) % (2 * pi) - pi, spots[b % COUNT][2] - spots[a][2])
    groups, now = [], [0]
    for i in range(1, COUNT):
        w, c = differs(i - 1, i)
        w0, _ = differs(now[0], now[0] + 1)
        most = 14 if abs(c) < .004 else 2
        if len(now) >= most or abs(w - w0) > .02:
            groups.append(now)
            now = []
        now.append(i)
    groups.append(now)
    for n, group in enumerate(groups):
        middle = (group[0] + group[-1] + 1) / 2 * P.LINK
        place = P.link_place(middle)
        with moving(f"run_{n + 1}", place.translation[:], place.to_3x3().to_4x4(), middle=middle):
            back = place.inverted()
            many(link, [back @ P.link_place(at_[i]) for i in group])
            many(pin, [back @ P.link_place(at_[i] + P.LINK / 2) for i in group])


def rail():
    t = [(-.022, 0), (.022, 0), (.022, .005), (.0045, .0075), (.0045, .036), (-.0045, .036), (-.0045, .0075), (-.022, .005)]
    long, rings = P.CLIPS, []
    count = 420
    steps = [long * i / count for i in range(count)]
    keep = [steps[0]]
    for s in steps[1:]:                                           # fewer rings where it runs straight
        a, b = P.spot(keep[-1]), P.spot(s)
        if abs((b[1] - a[1] + pi) % (2 * pi) - pi) > .10 or abs(b[2] - a[2]) > .05 or s - keep[-1] > .9:
            keep.append(s)
    for s in keep:
        p, w, c = P.spot(s)
        m = at(p, turned(0, 0, w)) @ turned(0, -c, 0)
        rings.append([(m @ V((0, x, z + FOOT)))[:] for x, z in t])
    pieces = 24                                                   # bars of two metres, joined by a fish plate
    n = len(rings)
    for k in range(pieces):
        a, b = round(n * k / pieces), round(n * (k + 1) / pieces)
        loft("iron_forged", [rings[i % n] for i in range(a, b + 1)], grain=1)
        p, w, c = P.spot(keep[a])
        with placed(p, turned(0, 0, w) @ turned(0, -c, 0)):
            for y in (-1, 1):
                box("iron_forged", (.11, .005, .020), (0, y * .007, FOOT + .024), edge=.0015)
                for x in (-.035, .035):
                    rivet((x, y * .0095, FOOT + .024), towards((0, y, 0)), .005)


def clip():
    """Two wheels on the rail's foot, a yoke, and a bar with two pegs that hold the sheet."""
    for y in (-1, 1):
        lathe("bronze", [(0, 0), (.0155, 0), (.0155, .008), (.0185, .008), (.0185, .011), (0, .011)], (0, y * .010, FOOT + .0235), towards((0, y, 0)), sides=12)
        sweep("iron_forged", [(0, y * .024, FOOT + .0235), (0, y * .034, FOOT + .010), (0, y * .034, FOOT - .014), (0, y * .010, FOOT - .034), (0, y * .006, .012)], rect(.018, .005), edge=0)
        rod("steel", (0, y * .018, FOOT + .0235), (0, y * .029, FOOT + .0235), .005, 8)
    lathe("iron_forged", [(0, -.050), (.009, -.050), (.011, -.040), (.007, -.030), (.007, -.014), (.012, -.010), (.012, .012), (0, .012)], sides=10)
    sweep("iron_forged", [(-.205, 0, -.040)] + [(x, 0, -.052) for x in (-.185, -.06, 0, .06, .185)] + [(.205, 0, -.040)], rect(.007, .012), edge=0)
    for x in (-.15, .15):
        for y in (-1, 1):                                         # a peg of oak with a spring of bronze
            plate("oak", [(-.012, -.112), (.012, -.112), (.013, -.075), (.010, -.036), (.006, -.022), (-.006, -.022), (-.010, -.036), (-.013, -.075)], .009, (x, y * .0062, 0), X90 @ turned(y * -.03), edge=0)
        tube("bronze", (x - .015, 0, -.066), (x + .015, 0, -.066), .0145, .0115, 10)


def sheets_and_clips():
    for k in range(P.CLIPS):
        with by_law(f"clip_{k}", lambda T: moves.sheet(k, T)):
            clip()
    drop = -(P.HANG + P.SHEET[1] / 2)
    for k in range(P.CLIPS):
        s = P.clip_run(k, 0) % P.CLIPS
        first = P.S_WEST if k % 2 == 0 else P.S_EAST
        with by_law(f"sheet_{k}", lambda T: moves.sheet(k, T)):
            with placed((0, 0, drop), X90):
                printed(3 if k % 2 == 0 else 8, bend=dice().choice((.014, .022, -.012)))


# ------------------------------------------------------------------------------------------------ what holds the rail

TOP = FOOT + .036


def hook(s):
    """A forged strap over the rail with an eye above."""
    p, w, c = P.spot(s)
    with placed(p, turned(0, 0, w) @ turned(0, -c, 0)):
        for y in (-1, 1):
            box("iron_forged", (.026, .005, .034), (0, y * .0075, TOP - .008), edge=.0015)
            rivet((0, y * .010, TOP - .012), towards((0, y, 0)), .006, "steel")
        box("iron_forged", (.026, .020, .010), (0, 0, TOP + .008), edge=.002)
    return p + V((0, 0, TOP + .010))


def hanger(s):
    """A rod from the roof, with a turnbuckle and a rosette."""
    p = hook(s)
    near = min(P.RIBS, key=lambda y: abs(y - p.y))
    on_rib = abs(near - p.y) < .30
    top = P.roof_at(p.x, P.BOARD + (.27 if on_rib else 0)) + .01
    rod("iron_forged", p, (p.x, p.y, top), .0075, 8)
    z = p.z + min(.55, (top - p.z) * .4)
    lathe("bronze", [(.0075, -.055), (.013, -.050), (.013, -.036), (.010, -.030), (.010, .030), (.013, .036), (.013, .050), (.0075, .055)], (p.x, p.y, z), sides=10)
    slope = math.atan2(P.roof_at(p.x + .05, P.BOARD) - P.roof_at(p.x - .05, P.BOARD), .1)
    plate("iron_forged", [(r * math.cos(a), r * math.sin(a)) for i in range(8) for r, a in ((.058, pi / 4 * i), (.036, pi / 4 * (i + .5)))], .008, (p.x, p.y, top - .010), turned(0, -slope, 0), edge=.002)


def wall_bracket(s):
    """From the side wall: a flat arm, half a pointed arch under it and a scroll."""
    p = hook(s)
    side = 1 if p.x > 0 else -1
    reach = P.WALL_IN - abs(p.x) + .02
    turn = Matrix(((-side, 0, 0, 0), (0, 0, side, 0), (0, 1, 0, 0), (0, 0, 0, 1)))
    here = at((side * P.WALL_IN, p.y, p.z + .012)) @ turn
    bracket("iron_forged", reach + .03, .46, .020, .014, here.translation[:], here.to_3x3().to_4x4())
    with placed(here.translation[:], here.to_3x3().to_4x4()):
        curl = scroll((reach * .42, -.02, 0), (0, -1, 0), (1, 0, 0), .060, 1.15, 16, .35)
        drawn("iron_forged", curl, rect(.012, .010), lambda t: 1 - .4 * t)
        plate("iron_forged", [(-.022, -.50), (.022, -.50), (.030, -.44), (.022, -.40), (.022, -.06), (.030, -.02), (.022, .05), (0, .09), (-.022, .05), (-.030, -.02), (-.022, -.06), (-.022, -.40), (-.030, -.44)], .010, (.005, 0, 0), Matrix(((0, 0, 1, 0), (0, 1, 0, 0), (-1, 0, 0, 0), (0, 0, 0, 1))), edge=.002)


def near(x=None, y=None, among=None):
    """Metres along the way nearest to this place."""
    best = min(range(0, P.CLIPS * 20), key=lambda i: math.dist(P.spot(i / 20)[0][:2], (x, y)) + (0 if among is None or among[0] <= i / 20 <= among[1] else 99))
    return best / 20


def holders():
    for x in (-3.86, -1.62, 1.62, 3.78):
        p = hook(near(x, P.Y0, (0, 9)))
        crook(p.x, p.y + .175, p.z + .012, -.175)
    for x in (1.32, -1.05, -2.6, -3.95):
        p = hook(near(x, P.YN, (36, 45)))
        crook(p.x, p.y + .175, p.z + .012, -.175)
    for y in (4.0, 2.75, 1.5, .55):
        wall_bracket(near(-P.CX - P.R, y, (44, 50)))
    wall_bracket(near(P.CX + P.R, .45, (8, 11)))
    for x in (3.3, 2.0, .7, -.6, -1.9):
        hanger(near(x, P.Y1, (10, 18)))
    for y in (.45, -.95, -2.2):
        hanger(near(P.WX - P.R, y, (18, 23)))
    for x in (-2.35, -1.1, .15, 1.4):
        hanger(near(x, P.Y2(), (22, 29)))
    for y in (-2.2, -1.0, 0.15, 1.6, 2.9, 4.0):
        hanger(near(P.EX + P.R, y, (28, 38)))


# ------------------------------------------------------------------------------------------------ the finished pile

def table():
    f, z = P.FLOOR, moves.TABLE
    a, b = P.YN + .075, 6.115
    for i in range(5):                                            # boards with gaps, in which the pusher's fingers run
        x = -.336 + .168 * i
        box("oak", (.150, b - a, .030), (x, (a + b) / 2, z - .015), edge=.004)
    for y in (a + .10, b - .16):
        timber("oak", (-.42, y, z - .070), (.42, y, z - .070), .060, .080, .010, .06)
        for s in (-1, 1):
            lathe("oak", [(0, 0), (.034, 0), (.038, .015), (.038, .07), (.028, .085), (.034, .11), (.034, .13), (.024, .15), (.030, .36), (.034, .50), (.024, .52), (.034, .54), (.034, z - .11 - f), (0, z - .11 - f)], (s * .37, y, f), sides=20)
    y, z = P.DOWN_AXLE
    for x in (-.515, .515):
        for q in (-1, 1):
            sweep("iron_forged", bent([(x, y + q * .13, f + .010), (x, y + q * .09, f + .010), (x, y + q * .026, z - .16), (x, y + q * .026, z - .045)], .05, 6), rect(.020, .028), edge=.002)
            bolt((x, y + q * .110, f + .020), None, .015)
        box("iron_forged", (.026, .13, .016), (x, y, .60), edge=.003)
        plate("bronze", hull([(-.045, -.030, .012), (.045, -.030, .012), (0, 0, .034)]), .038, (x, y, z), SIDE, holes=[circle(.016, 18)], edge=.002)
        lathe("bronze", [(0, 0), (.010, 0), (.016, .012), (.012, .028), (.016, .040), (.004, .066), (0, .068)], (x, y, z + .032), sides=12)
    # stops that keep the pile straight
    for s in (-1, 1):
        for q in (-.24, .20):
            plate("bronze", [(-.05, 0), (.05, 0), (.05, .06), (0, .11), (-.05, .06)], .006, (s * .335, P.DONE + q, moves.TABLE), SIDE, edge=.001)


def pusher():
    with by_law("pusher", lambda T: moves.pusher(0, T)):
        y, z = P.DONE - P.SHEET[1] / 2 - .014, moves.TABLE
        for x in (-.252, -.084, .084, .252):
            plate("bronze", [(-.008, -.055), (.020, -.055), (.012, .050), (.0, .066), (-.008, .050)], .010, (x, y, z), SIDE, edge=.002)
        box("iron_forged", (.56, .030, .022), (0, y + .006, z - .060), edge=.003)
        teeth, m = [], .010
        for i in range(-31, 1):
            c = i * pi * m
            teeth += [(c - .78 * m, -1.2 * m), (c - .40 * m, m), (c + .40 * m, m), (c + .78 * m, -1.2 * m)]
        plate("steel", flat([(teeth[0][0] - .01, -.030), (teeth[0][0] - .01, -1.2 * m)] + teeth + [(teeth[-1][0] + .02, -1.2 * m), (teeth[-1][0] + .02, -.030)]), .018, (0, y, z - .095), SIDE @ turned(pi), edge=.001)
    for k in (0, 1, 2, 3):
        with by_law(f"bundle_{k}", lambda T: moves.bundle(k, T)[0]):
            n = dice()
            for i in range(6):
                box("paper", (P.SHEET[0] + n.uniform(-.003, .003), P.SHEET[1] + n.uniform(-.003, .003), .0052), (n.uniform(-.006, .006), n.uniform(-.006, .006), .003 + .006 * i), turned(0, 0, n.uniform(-.018, .018)), edge=0)
            with placed((0, 0, .0355)):
                page(3 + 5 * (k % 2), up=.0004)


def down_frame():
    from printing_house.press import frame_for
    frame_for(0, "down_frame")
    with by_law("down_frame", lambda T: moves.down_frame(0, T)):
        a = math.radians(20)
        eye = (-P.LEVER * math.cos(a), -P.LEVER * math.sin(a))
        plate("iron_forged", hull([(0, 0, .030), (*eye, .020)]), .016, (.555, 0, 0), SIDE, holes=[circle(.0155, 16), circle(.010, 12, eye)], edge=.002)
    with by_law("down_sheet", lambda T: moves.down_sheet(0, T)):
        printed(3, bend=0)


def belts():
    for x in (-P.PRESS, P.PRESS):
        with placed((x, -7, 0)):
            belt_end.make(f"belt_in_{'w' if x < 0 else 'e'}", "oak", 1.25)
            for y in (.15, 1.0):
                with placed((0, y, 0)):
                    belt_trestle.make()
    with placed((0, 7, 0), turned(0, 0, pi)):
        belt_end.make("belt_out", "oak", .75, start=True)
        with placed((0, .35, 0)):
            belt_trestle.make()
    for i, x in enumerate((-P.PRESS, P.PRESS)):
        mark(f"way_in_{i + 1}_1", (x, -7, 1.0))
        mark(f"way_in_{i + 1}_2", (x, -5.75, 1.0))
    mark("way_out_1_1", (0, 6.25, 1.0))
    mark("way_out_1_2", (0, 7, 1.0))


def make():
    chain_line()
    rail()
    holders()
    sheets_and_clips()
    table()
    pusher()
    down_frame()
    belts()
