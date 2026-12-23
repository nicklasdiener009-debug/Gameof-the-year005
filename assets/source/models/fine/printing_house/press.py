"""The two screw presses, west and east, each the same machine; only the sides are changed, so that both show their gears
outwards and their screws the same way.

What carries what: two forged pointed arches stand one behind the other on a stone sill and are tied by the head, a
pierced iron beam that holds the bronze nut. The screw turns in this nut and presses the platen down; the head takes the
push and hands it to the four legs, which are held in the sill under the rails: so the force runs round in a ring.
Over the tip of the arches sits the star wheel. It stays at its height; the square neck of the screw slides in its hub.
An iron rod from the great cam (drive.py) swings it by 80 degrees, and the steep thread with four starts makes 7 cm of it.

The bed runs on two steel rails, south for the ink and the paper, in under the platen, out in the north where the sheet is
taken off. Two leather girths draw it, wound on a drum under the rails. The drum's pinion is turned by a toothed sector,
over a pair of wheels, and the sector's arm feels the groove of the cam on the lay shaft. In the south two rollers on a carriage go over the type; a lever
pushes them. The oak frames that turn and lift the sheet hold it by its edge with bronze clips and lie round the type
like a picture frame, so they can come up again without the sheet.
"""
from printing_house import moves
from printing_house.tools import *
from printing_house.light import slim

SOOT = []
CLEAR = 1.42                            # between the legs
SPRING = 2.02
ARCHES = (-.20, .20)                    # y of the two arches from the middle of the press
RAIL = .30                              # x of the rails
TOP_RAIL = .905
OUTER, INNER = .60, .60                 # x of the sector on the outer side and of the feed rod on the inner side, from the press's middle
INKX, LEVX, LIFTX = .53, .675, .680     # the ink rod and its lever, outer side; the rod of the lifting frame, inner side
HEAD = (2.12, 2.36)
END = {-1: "w", 1: "e"}


def law(name, side, **does):
    word = f"{name}_{END[side]}"
    return by_law(word, lambda T: moves.ROUND[name](side, T), **does)


# ------------------------------------------------------------------------------------------------ what stands still

def sill():
    """Stone under the legs, and the iron cross piece that carries the rails under the platen."""
    f = P.FLOOR
    for x in (-1, 1):
        prism("stone_cut", rect(.34, .78), f - .08, f + .05, .008).matrix_world @= at((x * (CLEAR / 2 + .045), 0, 0))
        stack("stone_cut", [(0, f + .05), (0, f + .13), (.015, f + .145), (.020, f + .165), (.040, f + .185)], .28, .70, (x * (CLEAR / 2 + .045), 0, 0), edge=.005)
    # the winter: two low beams from leg to leg, under which rods and drum run through
    low, high = TOP_RAIL - .215, TOP_RAIL - .045
    w = CLEAR / 2 - .012
    under_ = [(x, low + .075 * math.sqrt(max(0, 1 - (x / (w - .06)) ** 2))) for x in [(w - .06) * (i / 8 - 1) for i in range(17)]]
    for y in (-.20, .20):
        plate("iron_cast", flat([(-w, low - .05)] + under_ + [(w, low - .05), (w, high), (-w, high)]), .050, (0, y, 0), FRONT, holes=[circle(.030, 20, (x, high - .052)) for x in (-.52, -.13, .13, .52)], edge=.004)
        for x in (-1, 1):
            for z in (low + .02, high - .05):
                nut((x * (w - .045), y + math.copysign(.025, y), z), towards((0, y, 0)), .026)
    for x in (-.46, 0, .46):
        box("iron_cast", (.05, .36, .045), (x, 0, high - .030))


def legs():
    f = P.FLOOR + .185
    for y in ARCHES:
        with placed((0, y, f), QUARTER):
            forged_arch(CLEAR, 0, SPRING - f, .060, .082, (0, 0, 0), sharp=.92, twisted=(1.24, 1.58), collar_=.72, slim=.70)
    # ties between the two arches, turned like spindles, and a crown of leaves on their tip
    r = CLEAR * .92
    for a in (28, 47):
        t = math.radians(a)
        x, z = r * math.cos(t) - (r - CLEAR / 2) + .030, SPRING + r * math.sin(t) + .018
        for s in (-1, 1):
            lathe("iron_forged", [(0, -.205), (.013, -.205), (.013, -.150), (.021, -.140), (.013, -.128), (.011, -.05), (.020, -.012), (.020, .012), (.011, .05), (.013, .128), (.021, .140), (.013, .150), (.013, .205), (0, .205)],
                  (s * x, 0, z), towards((0, 1, 0)), sides=14)
            for y in (-1, 1):
                nut((s * x, y * .232, z), towards((0, y, 0)), .022)


TIP = tip(CLEAR, SPRING, .92)


def head():
    """The beam with the nut: two pierced plates between the legs, tied by bolts, the bronze nut hanging between them."""
    w, (a, b) = CLEAR / 2 + .002, HEAD
    line = [(-w, a - .10), (-w + .055, a - .085)] + [(x, a - .06 + .05 * math.cos(pi * x / (2 * w))) for x in [(-w + .10) + (2 * w - .20) * i / 14 for i in range(15)]] + [(w - .055, a - .085), (w, a - .10), (w, b + .03), (w - .08, b), (-w + .08, b), (-w, b + .03)]
    holes = []
    for x in (.245, .335, .425, .515, .605):                      # a row of lancets, lower towards the legs
        up = pointed(.062, b - .085, 6, 1.0)
        for s in (-1, 1):
            foot = a - .035 + .05 * math.cos(pi * x / (2 * w)) + (.012 if x < .5 else .02)
            holes.append(flat([(s * x - .031, foot), (s * x + .031, foot)] + [(s * x + p, z) for p, z in up[::-1]]))
    for y in ARCHES:
        plate("iron_cast", flat(line), .034, (0, y, 0), FRONT, holes=holes, edge=.003)
        plate("bronze", [(-w + .02, b - .014), (w - .02, b - .014), (w - .02, b + .002), (-w + .02, b + .002)], .058, (0, y, 0), FRONT, edge=.003)
        for s in (-1, 1):
            for z in (a - .035, b - .04):
                bolt((s * (w - .055), y + math.copysign(.017, y), z), towards((0, y, 0)), .026)
    for s in (-1, 1):
        for x in (.19,):
            rod("iron_forged", (s * x, -.19, a + .15), (s * x, .19, a + .15), .012, 10)
    # the nut: a stout bronze bell held by its flange
    lathe("bronze", [(.078, a - .135), (.112, a - .135), (.118, a - .128), (.118, a - .105), (.108, a - .095), (.108, a + .02), (.118, a + .03), (.180, a + .04), (.184, a + .05), (.184, a + .075), (.178, a + .083), (.130, a + .092),
                     (.122, b - .02), (.128, b), (.128, b + .035), (.112, b + .055), (.078, b + .055), (.078, a - .135)], sides=40)
    for y in ARCHES:
        box("iron_forged", (.30, .030, .035), (0, math.copysign(abs(y) - .030, y), a + .022))
    for i in range(6):
        q = pi / 6 + pi / 3 * i
        bolt((.156 * math.cos(q), .156 * math.sin(q), a + .083), None, .020, "steel")
    oil_cup((.09, -.09, b + .040), 1.1)


def crown():
    """On the tip: the bearing of the star wheel, a turned socket on four curled feet."""
    z, s = TIP + .03, P.STAR_Z
    lathe("iron_forged", [(.050, z + .010), (.118, z + .010), (.124, z + .018), (.118, z + .034), (.084, z + .045), (.074, z + .075), (.074, s - .125), (.086, s - .115), (.105, s - .108), (.105, s - .088), (.050, s - .088), (.050, z + .010)], sides=32)
    lathe("bronze", [(.050, s - .088), (.092, s - .088), (.092, s - .072), (.050, s - .072), (.050, s - .088)], sides=32)
    for sy in (-1, 1):
        for sx in (-1, 1):
            path = [V((sx * .055, sy * .060, z + .055)), V((sx * .090, sy * .115, z + .060)), V((sx * .120, sy * .165, z + .030)), V((sx * .135, sy * .200, z - .02))]
            path = bent(path, .03, 5)
            sweep("iron_forged", path, rect(.034, .014), edge=.002)
    for y in ARCHES:
        box("iron_forged", (.30, .070, .012), (0, y, z - .010 + .012))


def track():
    """The rails on two oak beams, the beams on forged arches; rollers for the girths at both ends."""
    a, b = P.SOUTH - .50, P.NORTH + .47
    for s in (-1, 1):
        timber("oak", (s * RAIL, a, TOP_RAIL - .085), (s * RAIL, b, TOP_RAIL - .085), .080, .105, .012, .10)
        rail = [(-.020, 0), (.020, 0), (.020, .008), (.009, .013), (.009, .024), (.014, .030), (-.014, .030), (-.009, .024), (-.009, .013), (-.020, .008)]
        sweep("steel", [(s * RAIL, a, TOP_RAIL - .032), (s * RAIL, b, TOP_RAIL - .032)], rail, edge=0)
        for y in [a + .10 + .42 * i for i in range(int((b - a) / .42) + 1)]:
            for t in (-1, 1):
                box("iron_forged", (.022, .030, .008), (s * RAIL + t * .024, y, TOP_RAIL - .028), edge=.002)
                bolt((s * RAIL + t * .030, y, TOP_RAIL - .024), None, .012, washer=False)
        for y, way in ((a, -1), (b, 1)):                          # a stop at the end, curled over
            path = [(s * RAIL, y - way * .05, TOP_RAIL + .003), (s * RAIL, y - way * .01, TOP_RAIL + .003)] + [tuple(p) for p in scroll((s * RAIL, y, TOP_RAIL + .004), (0, way, 0), (0, 0, 1), .024, .85, 10, .5)]
            sweep("iron_forged", path, rect(.034, .008), edge=.001)
    f, h = P.FLOOR, TOP_RAIL - .139
    for y in (P.SOUTH - .30, P.SOUTH + .42, P.SOUTH + .98, P.NORTH + .30):     # legs: pointed arches across
        pointed_frame("iron_forged", 2 * RAIL - .06, .16, .030, .034, (0, y, f + .02), X90, sharp=.80, steps=12, edge=.003, rounds=1)
        box("iron_forged", (2 * RAIL + .10, .040, .016), (0, y, h + .008 - .002), edge=.003)
        t = tip(2 * RAIL - .06, .16, .80) + .03
        lathe("iron_forged", [(.0, 0), (.016, 0), (.012, .02), (.020, .035), (.012, .05), (.014, h - f - .02 - t), (0, h - f - .02 - t)], (0, y, f + .02 + t - .004), sides=12)
        for s in (-1, 1):
            box("iron_forged", (.085, .10, .020), (s * (RAIL - .015), y, f + .010), edge=.004)
            for q in (-1, 1):
                bolt((s * (RAIL - .015), y + q * .034, f + .020), None, .016)
            drawn("iron_forged", scroll((s * (RAIL - .014), y, f + .36), (0, 0, 1), (-s, 0, 0), .062, 1.0, 14, .3), rect(.030, .009), lambda q: 1 - .4 * q)
    for y in (a + .05, b - .05):
        for s in (-1, 1):
            box("iron_forged", (.012, .055, .16), (s * (RAIL - .046), y, TOP_RAIL - .11), edge=.003)
        lathe("oak_dark", [(0, -.235), (.030, -.235), (.036, -.225), (.036, .225), (.030, .235), (0, .235)], (0, y, TOP_RAIL - .085), Y90, sides=16)
        rod("steel", (-.26, y, TOP_RAIL - .085), (.26, y, TOP_RAIL - .085), .010, 10)
    # the girths, from the drum to both ends
    z = P.DRUM[1] + P.DRUM_R + .004
    for x, y in ((-.12, a + .05), (.12, b - .05)):
        up = TOP_RAIL - .085 + .038
        way = 1 if y > P.DRUM[0] else -1
        line = [(x, P.DRUM[0], z), (x, P.DRUM[0] + way * .25, z - .004), (x, y - way * .02, up - .078)]
        line += [(x, y + way * .039 * math.sin(t), up - .038 - .039 * math.cos(t)) for t in (pi * i / 8 for i in range(1, 8))]
        line += [(x, y - way * .02, up + .001), (x, y - way * .34, up + .006)]
        sweep("leather", line, rect(.085, .005), edge=0)


def bearing(x, y, z, way=1, size=1.0, bore=.020):
    """Small bronze bearing with a cap and two nuts, for an axle along x."""
    s = size
    line = [(-.062 * s, -.040 * s), (.062 * s, -.040 * s), (.062 * s, -.012 * s), (.036 * s, 0)] + [(.036 * s * math.cos(t), .036 * s * math.sin(t)) for t in (pi * i / 8 for i in range(1, 8))] + [(-.036 * s, 0), (-.062 * s, -.012 * s)]
    plate("bronze", flat(line), .040 * s, (x, y, z), SIDE, holes=[circle(bore, 20)], edge=.002)
    for q in (-1, 1):
        nut((x, y + q * .050 * s, z - .012 * s), None, .013 * s)


def under(o):
    """The drum's and the sector's bearings, between the rails and outside of them."""
    f = P.FLOOR
    y, z = P.DRUM
    for x in (-.40, .40):
        # an A of forged bar over the axle
        for q in (-1, 1):
            sweep("iron_forged", bent([(x, y + q * .30, f + .012), (x, y + q * .235, f + .012), (x, y + q * .050, z - .055)], .03, 5), rect(.022, .038), edge=.003)
            bolt((x, y + q * .272, f + .023), None, .018)
        bearing(x, y, z, size=1.25, bore=.024)
        box("iron_forged", (.050, .17, .016), (x, y, z - .056), edge=.003)
    y, z = P.IDLER
    for x in (o * .475, o * .665):                                # its post stands on the floor, south of the drum
        sweep("iron_forged", bent([(x, y - .42, f + .012), (x, y - .37, f + .012), (x, y - .36, z - .14), (x, y - .06, z - .02), (x, y, z - .02)], .08, 6), rect(.020, .034), edge=.003)
        bolt((x, y - .40, f + .024), None, .018)
        bearing(x, y, z, size=.95, bore=.016)
    y, z = P.SECTOR
    for x in (o * (OUTER - .070), o * (OUTER + .070)):
        plate("iron_forged", [(-.12, f), (.12, f), (.12, f + .015), (.045, f + .030), (.034, z), (.024, z + .030), (0, z + .038), (-.024, z + .030), (-.034, z), (-.045, f + .030), (-.12, f + .015)], .022, (x, y, 0), SIDE, holes=[circle(.018, 20, (0, z))], edge=.002)
        for q in (-1, 1):
            bolt((x, y + q * .085, f + .015), None, .018)


def feed_stand(o):
    """Carries the axle of the feed frame and the wheel that turns it."""
    y, z = P.FEED_AXLE
    zw, f = P.FEED_WHEEL[1], P.FLOOR
    for x in (-.515, .515):
        for q in (-1, 1):
            sweep("iron_forged", bent([(x, y + q * .20, f + .010), (x, y + q * .15, f + .010), (x, y + q * .030, zw - .22), (x, y + q * .026, z - .05)], .06, 6), rect(.020, .030), edge=.002)
            bolt((x, y + q * .175, f + .020), None, .016)
        for h in (.36, zw - .22):
            box("iron_forged", (.026, .30 - .26 * (h - f) / (zw - .22 - f) + .03, .018), (x, y, h), edge=.003)
        bearing(x, y, z, size=.95, bore=.016)
        lathe("bronze", [(0, 0), (.010, 0), (.016, .012), (.012, .028), (.016, .040), (.004, .066), (0, .068)], (x, y, z + .034), sides=12)
    x = -o * .515
    bearing(x, y, zw, size=.95, bore=.016)
    # ears that guide the rack
    for q in (-.13, .13):
        xg = -o * (INNER + .036)                        # in the plane of the rack, clear of the great wheel
        box("bronze", (.030, .030, .052), (xg, y + q, P.LAY), edge=.003)
        rod("iron_forged", (xg, y + q, f), (xg, y + q, P.LAY - .02), .011, 10)
        lathe("iron_forged", [(0, 0), (.040, 0), (.038, .010), (.012, .020)], (xg, y + q, f), sides=14)


def lift_stand(o):
    y, z = P.LIFT_AXLE
    for x in (-o * .515, o * .56):                      # the outer one stands clear of the ink cam
        for q in (-1, 1):
            sweep("iron_forged", bent([(x, y + q * .13 - .05, P.FLOOR + .010), (x, y + q * .09 - .05, P.FLOOR + .010), (x, y + q * .026, z - .16), (x, y + q * .026, z - .045)], .05, 6), rect(.020, .028), edge=.002)
            bolt((x, y + q * .110 - .05, P.FLOOR + .020), None, .015)
        box("iron_forged", (.026, .16, .016), (x, y - .012, .60), edge=.003)
        bearing(x, y, z, size=.95, bore=.016)
        lathe("bronze", [(0, 0), (.010, 0), (.016, .012), (.012, .028), (.016, .040), (.004, .066), (0, .068)], (x, y, z + .034), sides=12)


def pile_table():
    """The oak table with the pile of paper, between the belt's end and the feed frame."""
    y, w, d = P.PILE - .02, .84, .90
    top = P.TYPE - .155
    f = P.FLOOR
    for i in range(5):
        a = d / 5
        box("oak", (w, a - .003, .034), (0, y - d / 2 + a * (i + .5), top - .017), edge=.003)
    for s in (-1, 1):
        timber("oak", (s * (w / 2 - .06), y - d / 2 + .03, top - .080), (s * (w / 2 - .06), y + d / 2 - .03, top - .080), .050, .090, .010, .08)
        for q in (-1, 1):
            leg = (s * (w / 2 - .06), y + q * (d / 2 - .09))
            lathe("oak", [(0, 0), (.036, 0), (.040, .015), (.040, .07), (.030, .085), (.036, .11), (.036, .13), (.026, .15), (.032, .36), (.036, .50), (.026, .52), (.036, .54), (.036, top - .125 - f), (0, top - .125 - f)], (*leg, f), sides=20)
        side_ = [(-.10, 0), (.10, 0), (.10, .10), (.075, .13), (.05, .10), (0, .16), (-.05, .10), (-.075, .13), (-.10, .10)]
        plate("bronze", side_, .010, (s * (w / 2 - .035), y, top), SIDE, edge=.002)       # cheeks that keep the pile straight
    n = dice()
    z = top
    while z < P.TYPE - .008:                                      # the pile: quires, each a little out of line
        t = min(n.uniform(.010, .020), P.TYPE - .003 - z)
        box("paper", (P.SHEET[0] + n.uniform(-.004, .004), P.SHEET[1] + n.uniform(-.004, .004), t - .0010), (n.uniform(-.004, .004), P.PILE + n.uniform(-.005, .005), z + t / 2), turned(0, 0, n.uniform(-.008, .008)), edge=.0008)
        z += t


def ink_works(o):
    """The ink duct over the bed's way: a copper trough with a bronze roller in it, on two posts, fed by a pipe from the
    floor. The rollers of the carriage wait against it. Two round bars guide the carriage over the bed."""
    y, z = P.INK[0], P.TYPE + .24
    f = P.FLOOR
    a, b = P.INK[1] - .16, P.INK[0] + .17
    for x in (-.53, .53):
        rod("steel", (x, a, P.TYPE + .075), (x, b, P.TYPE + .075), .013, 12)
        for q in (a, b):
            lathe("iron_forged", [(0, 0), (.055, 0), (.055, .010), (.024, .026), (.017, .05), (.014, .50), (.022, .515), (.022, .535), (.014, .55), (.014, P.TYPE + .055 - f), (0, P.TYPE + .055 - f)], (x, q, f), sides=14)
            lathe("bronze", [(0, -.026), (.030, -.022), (.034, 0), (.030, .022), (0, .026)], (x, q, P.TYPE + .075), towards((0, 1, 0)), sides=14)
    for x in (-.53, .53):                                         # posts of the duct grow out of the rear rests
        sweep("iron_forged", bent([(x, b, P.TYPE + .09), (x, b, z + .06), (x, y + .05, z + .13)], .05, 6), rect(.020, .020), edge=.003)
        plate("bronze", hull([(0, 0, .060), (.075, .055, .022)]), .014, (x, y, z), SIDE, holes=[circle(.013, 16)], edge=.002)
        drawn("iron_forged", scroll((x, y + .05, z + .13), (0, -1, 0), (0, 0, -1), .040, 1.0, 12, .35), rect(.020, .012), lambda t: 1 - .4 * t)
    trough = [(.075 * math.cos(t), .010 + .075 * math.sin(t)) for t in (pi + pi * i / 14 for i in range(15))]
    ring = [(-.080, .055)] + [(-.075, .010)] + trough[1:-1] + [(.075, .010), (.082, .070), (.078, .070), (.071, .010)] + [(p * .945, .010 + (q - .010) * .945) for p, q in trough[::-1][1:-1]] + [(-.071, .010), (-.076, .055)]
    plate("copper", flat(ring), .94, (0, y, z), SIDE, edge=0)
    for x in (-.47, .47):
        plate("copper", [(-.084, .072), (-.080, .010)] + trough[1:-1] + [(.080, .010), (.084, .072)], .006, (x, y, z), SIDE, edge=.001)
    box("liquid", (.93, .135, .004), (0, y, z + .038), edge=0)
    lathe("bronze", [(0, -.465), (.030, -.465), (.052, -.455), (.052, .455), (.030, .465), (0, .465)], (0, y, z + .030), Y90, sides=24)
    rod("steel", (-.56, y, z + .030), (.56, y, z + .030), .010, 10)
    # pipe out of the floor, a cock with a key, a swan's neck over the edge of the trough
    x = -o * .665
    path = bent([(x, y + .02, f), (x, y + .02, z + .25), (-o * .40, y + .02, z + .25), (-o * .40, y + .02, z + .085)], .075, 8)
    sweep("copper", path, .021, round_=3)
    for h in (f + .02, .62, z + .10):
        lathe("bronze", [(.021, -.020), (.030, -.018), (.033, -.010), (.033, .010), (.030, .018), (.021, .020)], (x, y + .02, h), sides=16)
    with placed((x, y + .02, .92)):
        lathe("bronze", [(.021, -.050), (.030, -.046), (.030, -.032), (.040, -.020), (.040, .020), (.030, .032), (.030, .046), (.021, .050)], sides=18)
        rod("bronze", (0, 0, 0), (-o * .075, 0, 0), .016, 14)
        plate("bronze", hull([(0, 0, .014), (0, .070, .009)]), .010, (-o * .080, 0, 0), SIDE, edge=.002)
    lathe("iron_forged", [(.022, 0), (.060, 0), (.058, .008), (.030, .016), (.022, .016)], (x, y + .02, f), sides=20)


def lever_rest(o):
    y, z = P.INKPIVOT
    x = o * LEVX
    plate("iron_forged", [(-.13, P.FLOOR), (.13, P.FLOOR), (.13, P.FLOOR + .016), (.050, P.FLOOR + .040), (.026, z - .06), (.032, z), (.022, z + .026), (0, z + .034), (-.022, z + .026), (-.032, z), (-.026, z - .06), (-.050, P.FLOOR + .040), (-.13, P.FLOOR + .016)],
          .020, (x, y, 0), SIDE, holes=[circle(.017, 18, (0, z))], edge=.003)
    for q in (-1, 1):
        bolt((x, y + q * .095, P.FLOOR + .016), None, .018)


# ------------------------------------------------------------------------------------------------ what moves

def star_wheel(side):
    """Six rays like church candles round a pierced ring, a grip at each end; one ray holds the pin of the rod."""
    with law("star", side):
        lathe("bronze", [(.030, -.070), (.066, -.070), (.080, -.060), (.080, -.030), (.066, -.020), (.066, .020), (.080, .030), (.080, .052), (.060, .066), (.030, .066), (.030, -.070)], sides=36)
        ring = [(.400 * math.cos(pi * i / 36), .400 * math.sin(pi * i / 36)) for i in range(72)]
        plate("iron_forged", ring, .022, holes=[circle(.352, 72)], edge=.003)
        tube("bronze", (0, 0, .010), (0, 0, .017), .390, .362, 72, .0015)
        for i in range(12):                                       # a star of twelve points in the ring
            a = 2 * pi * i / 12
            c, n = V((math.cos(a), math.sin(a))), V((-math.sin(a), math.cos(a)))
            long = .356 if i % 2 == 0 else .27
            shape = [c * .070 - n * .026, c * .16 - n * .017, c * long - n * .007, c * long + n * .007, c * .16 + n * .017, c * .070 + n * .026]
            plate("iron_forged", [p[:] for p in shape], .016 if i % 2 == 0 else .012, edge=.003)
        for i in range(6):                                        # wedges of bronze between the rays
            a = 2 * pi * (i + .5) / 6
            rivet((.376 * math.cos(a), .376 * math.sin(a), .017), None, .010, "steel")
        for i in range(6):
            a = 2 * pi * i / 6
            with placed((0, 0, 0), turned(0, 0, a) @ Y90):
                lathe("iron_forged", [(0, .340), (.018, .340), (.018, .405), (.013, .415), (.011, .47), (0, .47)], sides=14)
                lathe("oak", [(.010, .455), (.017, .458), (.021, .475), (.017, .52), (.021, .565), (.018, .585), (.010, .590)], sides=14)
                lathe("bronze", [(0, .588), (.012, .588), (.014, .596), (.010, .606), (0, .609)], sides=12)
        p = P.star_pin(side, P.round_of(side, 0)) - V((side * P.PRESS, P.UNDER))
        z = P.ROD_Z[side > 0] - P.STAR_Z
        rod("steel", (p.x, p.y, min(z, 0) - (.030 if z < 0 else 0)), (p.x, p.y, max(z, 0) + (.030 if z > 0 else 0)), .015, 14)
        plate("iron_forged", hull([(p.x, p.y, .034), (p.x * .45, p.y * .45, .022)]), .020, (0, 0, .004), edge=.003)


def spindle(side):
    """The screw: polished steel, its square neck reaching up through the star wheel and ending in a flame."""
    with law("spindle", side):
        a, b = HEAD
        z0 = P.TYPE + .075 + .16 + P.DROP                         # where the thread begins over the platen's boss
        screw("steel", .076, P.LEAD, 4, z0 + .02, TIP - .05)
        lathe("steel", [(0, z0 - .12), (.050, z0 - .12), (.050, z0 - .03), (.085, z0 - .02), (.092, z0 - .008), (.092, z0 + .010), (.085, z0 + .022), (0, z0 + .022)], sides=32)
        lathe("steel", [(0, TIP - .06), (.052, TIP - .05), (.046, TIP - .03), (.046, P.STAR_Z - .09), (0, P.STAR_Z - .09)], sides=24)
        box("steel", (.050, .050, .30), (0, 0, P.STAR_Z + .02), edge=.004)
        lathe("bronze", [(0, 0), (.034, 0), (.040, .010), (.030, .024), (.020, .034), (.028, .050), (.034, .072), (.026, .100), (.010, .136), (0, .150)], (0, 0, P.STAR_Z + .168), sides=20)
        for i in range(4):                                        # holes for the hand bar in the boss
            q = pi / 2 * i + .4
            lathe("iron_cast", [(.017, 0), (.022, 0), (.022, .006), (.017, .006)], (.090 * math.cos(q), .090 * math.sin(q), z0), towards((math.cos(q), math.sin(q), 0)), sides=14)


def platen(side):
    """A cast plate, ribbed on its back towards the boss, hanging on two bars that slide in the head."""
    with law("platen", side):
        low = P.TYPE + .004 + P.DROP
        x, y = P.SHEET[0] / 2 + .05, P.SHEET[1] / 2 + .015
        stack("iron_cast", [(.008, low), (0, low + .008), (0, low + .040), (.010, low + .048), (.030, low + .054)], 2 * x, 2 * y, edge=.002)
        boss = low + .054
        for i in range(8):                                        # ribs run up to the boss
            q = 2 * pi * i / 8
            far = min(x / max(abs(math.cos(q)), 1e-6), y / max(abs(math.sin(q)), 1e-6)) - .05
            with placed((0, 0, boss), turned(0, 0, q)):
                plate("iron_cast", [(.05, -.004), (far, -.004), (far, .010), (far * .6, .022), (.13, .052), (.095, .105), (.05, .105)], .020, turn=X90, edge=.003)
        lathe("iron_cast", [(0, boss - .002), (.150, boss - .002), (.140, boss + .012), (.108, boss + .030), (.100, boss + .085), (.112, boss + .098), (.112, boss + .118), (.060, boss + .118), (.055, boss + .06), (0, boss + .06)], sides=36)
        for i in range(8):
            q = 2 * pi * (i + .5) / 8
            bolt((.132 * math.cos(q), .132 * math.sin(q), boss + .010), None, .014, "steel")
        for s in (-1, 1):                                         # bars that keep it from turning
            for t in (-1, 1):
                p = (s * .27, t * .16)
                lathe("steel", [(0, 0), (.028, 0), (.028, .018), (.018, .026), (.0135, .034), (.0135, HEAD[1] + .16 - boss), (0, HEAD[1] + .165 - boss)], (*p, boss - .004), sides=14)
                lathe("bronze", [(0, 0), (.020, 0), (.022, .010), (.012, .022), (0, .026)], (*p, HEAD[1] + .158), sides=12)
    # their guides in the head
    for s in (-1, 1):
        for t in (-1, 1):
            tube("bronze", (side * P.PRESS + s * .27, P.UNDER + t * .16, HEAD[0] + .05), (side * P.PRESS + s * .27, P.UNDER + t * .16, HEAD[1] + .025), .024, .014, 16)
        box("iron_cast", (.070, .37, .030), (side * P.PRESS + s * .27, P.UNDER, HEAD[1] - .03), edge=.004)


def bed(side):
    """An iron table on four wheels, on it the type: metal letters locked with oak wedges in a steel frame."""
    with law("bed", side):
        w, d = P.BED
        t = P.TYPE
        stack("iron_cast", [(.010, t - .142), (0, t - .134), (0, t - .112), (.006, t - .104)], w, d, edge=.002)
        for s in (-1, 1):
            box("iron_cast", (.030, d - .06, .040), (s * .40, 0, t - .155))
            for q in (-1, 1):
                lathe("steel", [(0, -.016), (.030, -.016), (.030, .010), (.040, .010), (.040, .017), (0, .017)], (s * RAIL, q * .34, TOP_RAIL + .030), Y90 if s < 0 else turned(0, -pi / 2), sides=20)
                box("iron_cast", (.018, .090, .058), (s * (RAIL + .045), q * .34, t - .160), edge=.004)
                lathe("bronze", [(0, 0), (.016, 0), (.014, .008), (0, .012)], (s * (RAIL + .054), q * .34, TOP_RAIL + .030), towards((s, 0, 0)), sides=12)
        # chase
        a, b = P.SHEET[0] / 2 + .008, P.SHEET[1] / 2 + .008
        z = t - .104
        plate("steel", rect(2 * a + .070, 2 * b + .060), .052, (0, 0, z + .026), holes=[rect(2 * a, 2 * b)], edge=.003)
        box("lead", (2 * a - .002, 2 * b - .002, .093), (0, 0, z + .0465), edge=0)
        for i in range(7):                                        # wedges in pairs along two sides
            y = -.33 + .11 * i
            plate("oak", [(-.045, -.005), (.045, -.009), (.045, .009), (-.045, .005)], .020, (a - .006, y, z + .096), QUARTER, edge=.002)
        for i in range(5):
            plate("oak", [(-.045, -.005), (.045, -.009), (.045, .009), (-.045, .005)], .020, (-.24 + .12 * i, -b + .006, z + .096), edge=.002)
        page(3 if side < 0 else 8, up=t, ink="steel", raised=.012, wide=P.SHEET[0])
        for s in (-1, 1):                                         # corner straps of the chase
            for q in (-1, 1):
                plate("bronze", [(0, 0), (.075, 0), (.060, .020), (.020, .020), (.020, .060), (0, .075)], .006, (s * (a + .032), q * (b + .027), z + .055), turned(0, 0, {(1, 1): pi, (-1, 1): -pi / 2, (-1, -1): 0, (1, -1): pi / 2}[(s, q)]), edge=.001)


def ink_carriage(side):
    o = side
    with law("inkcar", side):
        z = P.TYPE + moves.INK_R
        for x in (-.485, .485):
            plate("bronze", hull([(-.085, z, .024), (.085, z, .024), (0, z + .085, .026)]), .014, (x, 0, 0), SIDE, holes=[circle(.012, 14, (-.085, z)), circle(.012, 14, (.085, z)), circle(.018, 16, (0, z + .035))], edge=.002)
            tube("bronze", (x + math.copysign(.045, x), -.075, P.TYPE + .075), (x + math.copysign(.045, x), .075, P.TYPE + .075), .026, .0135, 18)
            box("bronze", (.040, .075, .016), (x + math.copysign(.020, x), 0, P.TYPE + .075), edge=.002)
        rod("steel", (-.485, 0, z + .085), (.485, 0, z + .085), .012, 12)
        for x in (-.30, 0, .30):
            lathe("bronze", [(.012, -.018), (.020, -.014), (.020, .014), (.012, .018)], (x, 0, z + .085), Y90, sides=12)
        rod("steel", (o * .485, 0, P.INK_TOP), (o * (LEVX + .025), 0, P.INK_TOP), .012, 12)       # the pin for the lever
        plate("bronze", hull([(0, z + .085, .022), (0, P.INK_TOP, .022)]), .014, (o * .500, 0, 0), SIDE, edge=.002)
    for k in (1, 2):
        with law(f"inkroll{k}", side):
            lathe("leather", [(0, -.415), (.045, -.415), (moves.INK_R, -.405), (moves.INK_R, .405), (.045, .415), (0, .415)], turn=Y90, sides=28)
            rod("steel", (-.500, 0, 0), (.500, 0, 0), .0115, 12)
            for s in (-1, 1):
                lathe("bronze", [(.012, 0), (.040, 0), (.036, .012), (.012, .016)], (s * .415, 0, 0), towards((s, 0, 0)), sides=20)


def ink_drive(side):
    o = side
    x = o * LEVX
    with law("inklever", side):
        up = P.INK_TOP - P.INKPIVOT[1]
        far = math.hypot(up, P.INK[1] - P.INKPIVOT[0]) + .02
        half = [(.036, -.02), (.034, .06), (.030, .19), (.026, .30), (.019, .45), (.020, .70), (.026, .82), (.026, far + .010), (.014, far + .034), (0, far + .040)]
        shape = half + [(-p, q) for p, q in half[::-1][1:]] + [(-.024, -.034), (0, -.042), (.024, -.034)]
        slot = lambda a, b, r: [(r * math.cos(t), b + r * math.sin(t)) for t in (pi * i / 8 for i in range(9))] + [(r * math.cos(t), a + r * math.sin(t)) for t in (pi + pi * i / 8 for i in range(9))]
        low = P.LAY - P.INKPIVOT[1]
        plate("iron_forged", shape, .016, (x, 0, 0), SIDE, holes=[circle(.016, 16), slot(low - .006, low / math.cos(.56) + .010, .0125), slot(up - .010, far, .0125)], edge=.003)
        rod("steel", (x - .040, 0, 0), (x + .040, 0, 0), .015, 14)
        for s in (-1, 1):
            lathe("bronze", [(.015, 0), (.030, 0), (.028, .010), (.015, .012)], (x + s * .010, 0, 0), towards((s, 0, 0)), sides=16)
    with law("inkrod", side):
        # flat bar to the lay shaft; its fork rides on the shaft and carries the roller of the cam
        x = o * INKX
        fork_rod(x, INK_LONG, INKCAM)
        rod("steel", (x - o * .02, 0, 0), (o * (LEVX + .025), 0, 0), .012, 12)
        lathe("bronze", [(.012, -.012), (.026, -.012), (.026, .012), (.012, .012)], (x + o * .02, 0, 0), Y90, sides=16)
        roller(x, INK_LONG, -o)


INK_LONG = -max(P.ink_pin(0)[0], P.ink_pin(.07)[0]) - .145
FEED_LONG = -P.FEED_WHEEL[0] - .240
INKCAM, FEEDCAM, LIFTCAM, BEDCAM = (.150, .420), (.150, .250), (.140, .215), (.24, .52)


def fork_rod(x, long, lifts, along="y", wide=.034, thick=.014):
    """A bar from its pin at 0 to the roller, then a slot in which the cam's shaft slides. The roller stands towards +x
    of the bar where `x` says so."""
    low, high = lifts
    end = long + high + .05
    half = [(-.030, 0), (0, .030), (.06, wide / 2 - .002), (long * .5, wide / 2 + .004), (long - .10, wide / 2 - .002), (long - .02, .036), (long + low - .06, .052), (end, .052), (end + .035, .030)]
    shape = half + [(p, -q) for p, q in half[::-1][:-1]]
    slot = [(long + low - .035, -.026), (end - .010, -.026), (end - .010, .026), (long + low - .035, .026)]
    plate("iron_forged", flat(shape), thick, (x, 0, 0), SIDE, holes=[circle(.012, 14), slot], edge=.002)


def frame_for(side, name):
    """An oak frame that holds a sheet by its far edge; it lies round the type and turns on its axle. Seen lying along y."""
    w, far = P.SHEET[0] / 2 + .060, P.GAP + P.SHEET[1] + .020
    with law(name, side) if side else by_law(name, lambda T: moves.down_frame(0, T)):
        rod("steel", (-.56, 0, 0), (.56, 0, 0), .0155, 14)
        for s in (-1, 1):
            # an arm: round the axle with an iron eye, slim and slightly bowed, drawn finer to its end
            line = [(-.030, .0), (0, .024), (.05, .019), (.20, .021), (.42, .016), (.70, .0125), (far, .012), (far + .012, 0)]
            shape = line + [(p, -q) for p, q in line[::-1][1:-1]]
            plate("oak", flat(shape), .022, (s * w, 0, .0), SIDE, edge=.004, grain=1)
            tube("bronze", (s * w - .017, 0, 0), (s * w + .017, 0, 0), .030, .015, 18)
            plate("bronze", [(-.012, -.013), (.030, -.013), (.030, .013), (-.012, .013)], .026, (s * w, far - .020, 0), SIDE, edge=.002)
        lathe("oak", [(0, -w), (.010, -w), (.012, -w * .7), (.010, -w * .68), (.0125, 0), (.010, w * .68), (.012, w * .7), (.010, w), (0, w)], (0, far, 0), Y90, sides=12)
        lathe("oak", [(0, -w), (.013, -w), (.016, -.02), (.016, .02), (.013, w), (0, w)], (0, .062, 0), Y90, sides=12)
        for x in (-.24, -.12, 0, .12, .24):                       # clips: a bronze finger that a spring presses down
            tube("bronze", (x - .011, far, 0), (x + .011, far, 0), .017, .010, 12)
            z = -.006 if name == "down_frame" else (.0 if name == "feedframe" else .006)
            for q in (-1, 1):
                sweep("bronze", [(x, far, q * .013), (x, far - .022, q * .010 + z), (x, far - .046, q * .003 + z), (x, far - .056, q * .008 + z)], rect(.018, .003), edge=0)
            box("bronze", (.016, .046, .006), (x, .088, 0), edge=.0015)


def feed_drive(side):
    o = side
    x = -o * INNER
    with law("feedframe", side):
        gear("bronze", 24, P.FEED_M, .024, (x, 0, 0), Y90, spokes=0, bore=.0155, hub=.034, phase=0)
    with law("feedwheel", side):
        gear("bronze", 48, P.FEED_M, .022, (x, 0, 0), Y90, spokes=6, bore=.0155, hub=.040, phase=pi / 48)
        gear("steel", 12, P.RACK_M, .030, (x - o * .032, 0, 0), Y90, spokes=0, bore=.0155, hub=.030)
        rod("steel", (-o * .47, 0, 0), (x - o * .060, 0, 0), .015, 14)
    with law("feedrod", side):
        # rack at its south end, the long bar, the fork on the lay shaft
        xr = x - o * .032
        teeth = []
        m = P.RACK_M
        for i in range(-9, 10):
            c = (i + .5) * pi * m
            teeth += [(c - .78 * m, -1.2 * m), (c - .40 * m, m), (c + .40 * m, m), (c + .78 * m, -1.2 * m)]
        bar = [(teeth[0][0] - .02, -.030)] + [(teeth[0][0] - .02, -1.2 * m)] + teeth + [(teeth[-1][0] + .02, -1.2 * m), (teeth[-1][0] + .02, -.030)]
        plate("steel", flat(bar), .028, (xr, 0, P.FEED_WHEEL[1] - P.RACK - P.LAY), SIDE, edge=.001)
        fork_rod(x, FEED_LONG, FEEDCAM)
        roller(x, FEED_LONG, o)


def roller(x, at_y, way, r=.0205):
    """The roller that runs in a groove: hardened steel on a pin through the rod."""
    rod("steel", (x - way * .012, at_y, 0), (x + way * .040, at_y, 0), .009, 10)
    lathe("steel", [(0, 0), (r, 0), (r, .0165), (0, .0165)], (x + way * .024, at_y, 0), towards((way, 0, 0)), sides=20)


def lift_drive(side):
    o = side
    with law("liftframe", side):
        a = math.radians(20)
        eye = (-P.LEVER * math.cos(a), P.LEVER * math.sin(a))
        plate("iron_forged", hull([(0, 0, .030), (*eye, .020)]), .016, (-o * (LIFTX - .024), 0, 0), SIDE, holes=[circle(.0155, 16), circle(.010, 12, eye)], edge=.002)
        rod("steel", (-o * .54, 0, 0), (-o * (LIFTX - .005), 0, 0), .0155, 14)
    with law("liftrod", side):
        x = -o * LIFTX
        long = LIFT_LONG
        fork_rod(x, long, LIFTCAM, wide=.024, thick=.010)
        rod("steel", (x - .025, 0, 0), (x + .025, 0, 0), .0095, 12)
        roller(x, long, -o, .017)


LIFT_LONG = min((P.lift_pin(i / 200) - V((0, P.LAY))).length for i in range(200)) - .140


def bed_drive(side):
    o = side
    x = o * OUTER
    with law("drum", side):
        r = P.DRUM_R
        rod("steel", (-.46, 0, 0), (.46, 0, 0), .022, 14)
        rod("steel", (o * .45, 0, 0), (o * .56, 0, 0), .020, 14)
        for s in (-1, 1):
            with placed((s * .20, 0, 0), Y90):
                plate("oak", circle(r - .020, 48), .028, holes=[circle(.022, 16)] + [[(q * math.cos(a), q * math.sin(a)) for q, a in ((.10, t - .22), (r - .085, t - .36), (r - .070, t), (r - .085, t + .36), (.10, t + .22), (.085, t))] for t in (pi / 3 * i for i in range(6))], edge=.003)
                tube("iron_forged", (0, 0, -.018), (0, 0, .018), r - .008, r - .021, 48)
                lathe("bronze", [(.022, -.030), (.050, -.030), (.056, -.018), (.056, .018), (.050, .030), (.022, .030)], sides=20)
        for i in range(24):                                       # staves
            a = 2 * pi * i / 24
            box("oak", (.46, .084, .016), (0, (r - .004) * math.sin(a), (r - .004) * math.cos(a)), turned(-a), edge=.002)
        gear("bronze", 24, .0125, .026, (o * .52, 0, 0), Y90, spokes=0, bore=.020, hub=.045)
    with law("idler", side):
        gear("bronze", 24, .0125, .026, (o * .52, 0, 0), Y90, spokes=0, bore=.016, hub=.040, phase=pi / 24)
        gear("steel", 12, 2 * P.PINION / 12, .044, (x, 0, 0), Y90, spokes=0, bore=.016, hub=.030, phase=math.atan2(P.SECTOR[1] - P.IDLER[1], P.SECTOR[0] - P.IDLER[0]) + pi / 2)
        rod("steel", (o * .46, 0, 0), (x + o * .080, 0, 0), .016, 12)
    with law("sector", side):
        m, big = 2 * P.PINION / 12, P.SECTOR_R
        toward = math.atan2(P.IDLER[1] - P.SECTOR[1], P.IDLER[0] - P.SECTOR[0])
        swing_ = -P.sector_turn(.7)
        n = round(2 * big / m)
        step = 2 * pi / n
        a0, a1 = toward - .06, toward + swing_ + .06
        teeth = []
        lo, hi = math.ceil((a0 - toward) / step), math.floor((a1 - toward) / step)
        for i in range(lo, hi + 1):
            c = toward + (i + .5) * step
            teeth += [((big + h * m) * V((math.cos(c + f * step), math.sin(c + f * step))))[:] for f, h in ((-.32, -1.25), (-.24, -.2), (-.10, 1), (.10, 1), (.24, -.2), (.32, -1.25))]
        b0, b1 = toward + lo * step, toward + (hi + 1) * step
        arc = lambda r, p, q, k=16: [(r * math.cos(p + (q - p) * i / k), r * math.sin(p + (q - p) * i / k)) for i in range(k + 1)]
        ring = [(big - 1.25 * m) * V((math.cos(b0), math.sin(b0)))] + teeth + [(big - 1.25 * m) * V((math.cos(b1), math.sin(b1)))] + arc(big - .055, b1, b0)
        plate("steel", flat([p[:] for p in ring]), .030, (x, 0, 0), SIDE, edge=.0015)
        middle = (b0 + b1) / 2
        for c in (b0 + .05, middle, b1 - .05):                    # arms from the hub to the toothed arc
            far = big - .045
            e = V((math.cos(c), math.sin(c)))
            f = V((-e.y, e.x))
            plate("iron_forged", [(e * q + f * w)[:] for q, w in ((.02, -.030), (.30, -.016), (far - .10, -.012), (far, -.030), (far, .030), (far - .10, .012), (.30, .016), (.02, .030))], .018, (x, 0, 0), SIDE, edge=.003)
        plate("iron_forged", arc(big * .60 + .014, b0 + .04, b1 - .04) + arc(big * .60 - .014, b1 - .04, b0 + .04), .012, (x, 0, 0), SIDE, edge=.002)
        a = P.ARM0
        e, f = V((math.cos(a), math.sin(a))), V((-math.sin(a), math.cos(a)))
        plate("iron_forged", hull([(0, 0, .058), (*(e * P.ARM), .030)]), .024, (x, 0, 0), SIDE, holes=[circle(.018, 18), [(e * q + f * w)[:] for q, w in ((.12, -.020), (.52, -.009), (.52, .009), (.12, .020))]], edge=.003)
        lathe("bronze", [(.018, -.040), (.044, -.040), (.050, -.030), (.050, .030), (.044, .040), (.018, .040)], (x, 0, 0), Y90, sides=24)
        rod("steel", (x - .095, 0, 0), (x + .095, 0, 0), .018, 14)
        p = e * P.ARM
        rod("steel", (x - o * .02, *p), (x + o * .050, *p), .012, 12)
        lathe("steel", [(0, 0), (.0205, 0), (.0205, .018), (0, .018)], (x + o * .034, *p), towards((o, 0, 0)), sides=20)


def star_rod(side):
    """Three and a half metres of slim bar from the star wheel to the great cam, trussed by a thin rod under it."""
    with law("starrod", side):
        long = P.STAR_ROD
        low, high = .165, .62
        half = [(-.034, 0), (-.02, .026), (.02, .028), (.10, .014), (long * .5, .020), (long - .14, .014), (long - .03, .040), (long + low - .06, .056), (long + high + .03, .056), (long + high + .07, .030)]
        shape = half + [(p, -q) for p, q in half[::-1][:-1]]
        slot = [(long + low - .045, -.030), (long + high + .010, -.030), (long + high + .010, .030), (long + low - .045, .030)]
        plate("iron_forged", flat(shape), .016, holes=[circle(.0155, 16), slot], edge=.003)
        rod("steel", (long, 0, -.030), (long, 0, .014), .011, 12)
        lathe("steel", [(0, -.032), (.0205, -.032), (.0205, -.015), (0, -.015)], (long, 0, 0), sides=20)
        lathe("bronze", [(.0155, -.018), (.030, -.018), (.030, .018), (.0155, .018)], sides=18)
        nut((0, 0, .018), None, .022)
        for a, b in ((.30, long * .5), (long * .5, long - .30)):
            rod("steel", (a, 0, -.008 if a < 1 else -.075), (b, 0, -.075 if a < 1 else -.008), .005, 8)
        lathe("iron_forged", [(0, -.085), (.010, -.080), (.008, -.05), (.013, -.02), (.013, -.006), (0, -.006)], (long * .5, 0, 0), sides=12)


def sheet_of(side):
    word = f"paper_{END[side]}"
    with by_law(word, lambda T: moves.paper(side, T)):
        paper()
    with by_law(f"print_{END[side]}", lambda T: moves.paper(side, T)):
        page(3 if side < 0 else 8, up=.0012)
        page(53 if side < 0 else 58, side_=-1, up=.0012, ink="lead")


def press(side):
    o = side
    with placed((side * P.PRESS, P.UNDER, 0)):
        sill()
        legs()
        head()
        crown()
    with placed((side * P.PRESS, 0, 0)):
        track()
        under(o)
        feed_stand(o)
        lift_stand(o)
        pile_table()
        ink_works(o)
        lever_rest(o)
    star_wheel(side)
    spindle(side)
    platen(side)
    bed(side)
    ink_carriage(side)
    ink_drive(side)
    frame_for(side, "feedframe")
    frame_for(side, "liftframe")
    feed_drive(side)
    lift_drive(side)
    bed_drive(side)
    star_rod(side)
    sheet_of(side)


@slim()
def make():
    for side in (-1, 1):
        press(side)
