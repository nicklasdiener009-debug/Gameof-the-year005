"""Cart Yard, what stands on the ground: the paved drive, two stone platforms at the height of the belts, the posts of the hall,
the bins for the goods with their rising boards.

Goods on their way in: the belt ends at the southern platform, at y -7.7. From there they roll on by themselves, over rollers
that lie in the floor, into the sorting hood in the middle. It has a chute on each side; they lead down into the bins in the
west and the east, whose floor lies .6 m lower. A bin fills up behind its board, and the board rises with the goods.
"""
from cart_stop.roof import *

DECK = .935                         # top of the platforms; the rollers stand out .065 and lie as high as the belts
IN_Y, OUT_Y = -7.64, 5.80           # outer edges of the platforms
INNER = 1.90                        # x of the posts at the drive, and half the width of the southern platform
BINS = ((1, -6.75), (1, -4.65), (-1, -6.75))        # side, middle of the bay
BIN_LOW, BOARD_HIGH = .36, 1.19
BOARD_X = 3.90
EDGE_Y = 3.53                       # faces of the platforms at the drive


def drive():
    """Wheel tracks of long stones where the carts roll, rows of setts between them, a kerb. All nearly level with the ground."""
    d = random.Random(3)
    tracks = (-.70, .70)
    half = .21
    n = 9
    for y in tracks:
        for i in range(n):
            a, b = -5.5 + 11 * i / n, -5.5 + 11 * (i + 1) / n
            box("stone_cut", (b - a - .010, 2 * half - .008, .030), ((a + b) / 2, y, .014 - d.uniform(0, .002)), edge=.008, rounds=1, grain=0)
    for s in (-1, 1):
        for i in range(10):
            a, b = -5.5 + 11 * i / 10, -5.5 + 11 * (i + 1) / 10
            box("stone_cut", (b - a - .008, .16, .040), ((a + b) / 2, s * 3.43, .020), edge=.012, rounds=1, grain=0)
    groups = [([], []) for _ in range(8)]
    for low, high in ((-3.35, -.91), (-.49, .49), (.91, 3.35)):
        rows = round((high - low) / .205)
        for r in range(rows):
            y0, y1 = low + (high - low) * r / rows + .005, low + (high - low) * (r + 1) / rows - .005
            x = -5.5 + (d.uniform(-.25, 0) if r else 0)
            while x < 5.5:
                wide = d.uniform(.26, .40)
                a, b = max(-5.5, x) + .005, min(5.5, x + wide) - .005
                x += wide
                if b - a < .07:
                    continue
                points, faces = groups[d.randrange(8)]
                k, z, c, tilt = len(points), .026 + d.uniform(-.004, .004), .022, d.uniform(-.003, .003)
                points += [(p, q, 0) for p, q in ((a, y0), (b, y0), (b, y1), (a, y1))]
                points += [(p, q, z - .015) for p, q in ((a, y0), (b, y0), (b, y1), (a, y1))]
                points += [(a + c, y0 + c, z + tilt), (b - c, y0 + c, z - tilt), (b - c, y1 - c, z - tilt), (a + c, y1 - c, z + tilt)]
                faces += [(k + 8, k + 9, k + 10, k + 11)] + [(k + o + q, k + o + (q + 1) % 4, k + o + 4 + (q + 1) % 4, k + o + 4 + q) for o in (0, 4) for q in range(4)]
    for points, faces in groups:
        coarse(sheet("stone_cut", points, faces))


def stone_face(a, b, high, course=.30, long=.62, cap=.11, out=.035, thick=.24):
    """A wall of dressed stone from a to b, whose outside lies to the right of the way; a rounded capping stone on it."""
    a, b = V((*a, 0)), V((*b, 0))
    way = b - a
    wide = way.length
    turn = turned(0, 0, math.atan2(way.y, way.x))
    with placed(tuple((a + b) / 2), turn):
        flat_wall("stone_cut", wide, high - cap, thick, course, long, (0, thick / 2, 0), edge=.007)
        n = max(1, round(wide / 1.05))
        for i in range(n):
            box("stone_cut", (wide / n - .006, thick + .10 + out, cap), (-wide / 2 + wide * (i + .5) / n, (thick + .10 - out) / 2, high - cap / 2), edge=.014, rounds=2, grain=0)


def rollers(y0, y1, half=.33):
    """Rollers in the floor from y0 to y1: oak on iron axles, in two iron cheeks. Their tops lie at 1.0."""
    r, n = .036, max(2, round((y1 - y0) / .125))
    for i in range(n):
        y = y0 + (y1 - y0) * (i + .5) / n
        lathe("oak", [(0, -half), (r - .003, -half), (r, -half + .004), (r, half - .004), (r - .003, half), (0, half)], (0, y, 1 - r), Y90, sides=12)
        for s in (-1, 1):
            tube("iron_forged", (s * (half - .05), y, 1 - r), (s * (half - .025), y, 1 - r), r + .0012, r - .004, 12, edge=0)
            box("iron_forged", (.030, .016, .016), (s * (half + .014), y, 1 - r), edge=0)
    for s in (-1, 1):
        box("iron_forged", (.012, y1 - y0, .11), (s * (half + .030), (y0 + y1) / 2, .950), edge=.003, rounds=1)
        box("oak", (.075, y1 - y0, .13), (s * (half + .078), (y0 + y1) / 2, .945), edge=.006, rounds=1)


def platforms():
    d = DECK
    # south: a pier of stone between the bins, planks on it
    stone_face((-INNER, IN_Y), (INNER, IN_Y), d)
    stone_face((INNER, -EDGE_Y), (-INNER, -EDGE_Y), d)
    for s in (-1, 1):
        a, b = (s * (INNER - .05), IN_Y + .24), (s * (INNER - .05), -EDGE_Y - .24)
        stone_face(*((a, b) if s > 0 else (b, a)), d - .11, cap=.10, out=0, thick=.20)
        x0, x1 = sorted((s * .45, s * (INNER - .02)))
        for y0, y1 in ((IN_Y + .33, HOOD_S - .43), (HOOD_S + .43, -EDGE_Y - .33)):      # open where the chutes lie
            planks(x0, x1, y0, y1, d, .045, .20)
    box("oak_dark", (.86, -EDGE_Y - IN_Y - .5, .04), (0, (IN_Y - EDGE_Y) / 2, d - .09), edge=0)
    # north: stone all round
    w = HALL
    stone_face((w, EDGE_Y), (NICHE + .60, EDGE_Y), d)
    stone_face((NICHE - .60, EDGE_Y), (-w, EDGE_Y), d)
    stone_face((w, OUT_Y), (-w, OUT_Y), d)
    stone_face((-w, OUT_Y - .24), (-w, EDGE_Y + .24), d)
    stone_face((w, EDGE_Y + .24), (w, 4.36), d)
    stone_face((w, 5.40), (w, OUT_Y - .24), d)
    for s in (-1, 1):
        x0, x1 = sorted((s * .45, s * (w - .33)))
        planks(x0, x1, EDGE_Y + .33, OUT_Y - .33, d, .045, .20, along="x")
    box("oak_dark", (.86, OUT_Y - EDGE_Y - .5, .04), (0, (EDGE_Y + OUT_Y) / 2, d - .09), edge=0)
    steps()
    niche()
    for y0, y1 in ((IN_Y + .02, HOOD_S - .56), (HOOD_S + .56, -EDGE_Y - .02), (EDGE_Y + .02, HOOD_N - .50), (HOOD_N + .50, OUT_Y - .02)):
        rollers(y0, y1)
    # an iron-bound oak fender where carts come near
    for s in (-1, 1):
        for x0, x1 in ((-INNER + .12, INNER - .12),) if s < 0 else ((-w + .02, NICHE - .66), (NICHE + .66, w - .02)):
            n = max(1, round((x1 - x0) / 1.6))
            timber("oak_dark", (x0, s * (EDGE_Y - .032), .55), (x1, s * (EDGE_Y - .032), .55), .064, .15, .012, .05)
            for i in range(n + 1):
                x = x0 + .12 + (x1 - x0 - .24) * i / n
                rivet((x, s * (EDGE_Y - .064), .55), towards((0, -s, 0)), radius=.020)


NICHE = -1.02                       # x of the water trough in the face of the northern platform
HOOD_S, HOOD_N = -5.55, 4.72        # y of the hoods in which goods change their place


def steps():
    """Four stone steps in the east, sunk into the northern platform."""
    y, w = 4.88, 1.02
    for i in range(4):
        high = DECK * (4 - i) / 5
        x = HALL - .84 + .28 * i
        box("stone_cut", (.30, w, high), (x, y, high / 2), edge=.012, rounds=2, grain=1)
    for s in (-1, 1):
        box("stone_cut", (1.06, .16, DECK - .01), (HALL - .50, y + s * (w / 2 + .082), (DECK - .01) / 2), edge=.010, rounds=1, grain=0)


def niche():
    """A trough in a pointed niche: water for the horses, from a spout with a bronze mouth. A cask on the platform feeds it."""
    y, w = EDGE_Y, 1.20
    with placed((NICHE, 0, 0)):
        box("stone_cut", (w + .1, .10, DECK - .02), (0, y + .62, (DECK - .02) / 2), edge=0, grain=0)
        for s in (-1, 1):
            box("stone_cut", (.05, .58, DECK - .03), (s * (w / 2 + .015), y + .31, (DECK - .03) / 2), edge=0, grain=2)
        r = [(0, 0)] + pointed(w, .52, 10, .56) + [(0, 0)]
        line = flat([(-w / 2 - .002, DECK - .006), (-w / 2 - .002, .50)] + [(x * .999, .50 + (z - .52) * .70) for x, z in r[1:-1]] + [(w / 2 + .002, .50), (w / 2 + .002, DECK - .006)])
        plate("stone_cut", line if area(line) > 0 else line[::-1], .22, (0, y + .11, 0), X90, edge=.008, rounds=1, grain=0)
        # the basin: four walls and the water, which is only dark and smooth
        for s in (-1, 1):
            box("stone_cut", (.10, .56, .46), (s * (w / 2 - .06), y + .30, .23), edge=.016, rounds=2, grain=1)
        box("stone_cut", (w - .02, .11, .46), (0, y + .035, .23), edge=.018, rounds=2, grain=0)
        box("iron_forged", (w - .2, .50, .02), (0, y + .33, .385), edge=0)
        path = [(0, y + .60, .66), (0, y + .46, .66), (0, y + .40, .65), (0, y + .365, .62), (0, y + .355, .58)]
        sweep("iron_forged", path, .017, round_=0)
        lathe("bronze", [(.016, 0), (.026, .004), (.028, .020), (.019, .036), (.017, .036)], (0, y + .355, .555), sides=14, edge=0)
        tube("bronze", (0, y + .56, .66), (0, y + .575, .66), .045, .016, 16)


def posts():
    top = HIGH - UNDER - .20                                # underside of the plates over the drive
    side = EAVES - UNDER
    for s in (-1, 1):
        for y in FRAMES:
            at_drive = abs(y) == POST_Y
            if y < 0:
                post(s * POST_X, y, 0, top if at_drive else side - .20, .20, stone=.32)
            else:
                post(s * NORTH_X, y + (.06 if at_drive else 0), DECK, top if at_drive else side - .20, .20, stone=.10)
        # plates: along the eaves of the hall, along the drive with an end that hangs out over the way in
        for a, b in ((SOUTH - .36, -POST_Y + .06), (POST_Y - .06, NORTH + .36)):
            x = s * (POST_X if a < 0 else NORTH_X)
            timber("oak", (x, a, side - .10), (x, b, side - .10), .18, .20, .014, .20)
        y = s * (POST_Y + (.06 if s > 0 else 0))
        timber("oak", (-OUT_ - .30, y, top + .10), (OUT_ + .30, y, top + .10), .18, .20, .016, .20)
        for x in (-INNER, INNER):
            post(x, s * (POST_Y + .06), DECK if s > 0 else DECK - .12, top, .17, stone=.10 if s > 0 else .20)
        for t in (-1, 1):
            hanging(t * OUT_, y, top)
            foot_x = NORTH_X if s > 0 else POST_X
            brace((t * (foot_x + .10), y, top), (t, 0), .72, .78, .12, .085)          # carries the end
            brace((t * (foot_x - .10), y, top), (-t, 0), .85, .80, .11, .075)
            brace((t * (INNER + .085), y, top), (t, 0), .85, .80, .11, .075)
            brace((t * (INNER - .085), y, top), (-t, 0), 1.25, .95, .12, .075)
    for s in (-1, 1):                                       # braces under the eaves of the hall
        for a, b in ((SOUTH, 1), (-5.70, -1), (-5.70, 1), (-POST_Y, -1), (POST_Y + .06, 1), (NORTH, -1)):
            x = s * (POST_X if a < 0 else NORTH_X)
            brace((x, a + b * .10, side - .20), (0, b), .60, .52, .09, .065)


def hanging(x, y, top):
    """A carved post that hangs from the plate over the way in and takes the foot of the arch."""
    timber("oak", (x, y, top + .20), (x, y, top - .24), .17, .17, .016, .10)
    lathe("oak_dark", [(0, -.17), (.018, -.165), (.040, -.13), (.030, -.10), (.058, -.07), (.070, -.035), (.060, -.012), (.085, 0), (0, .002)], (x, y, top - .24), sides=16, edge=0)


def bins():
    """Bays in the side walls: goods behind a rising board, above it an arcade through which the raised board shows."""
    for s in (-1, 1):
        x = s * POST_X
        # a foot of stone under the whole wall, and the floor of the bins
        for y0, y1 in ((SOUTH + .18, -5.88), (-5.52, -POST_Y - .18)):
            box("stone_cut", (.26, y1 - y0, .31), (x, (y0 + y1) / 2, .155), edge=.010, rounds=1, grain=1)
        x0, x1 = sorted((s * (INNER + .02), s * (POST_X - .13)))
        box("oak_dark", (x1 - x0, 4.10, .05), ((x0 + x1) / 2, -5.70, .33), edge=0)
        # the ends in the south and at the drive: oak boards in a frame, a blind arch on them
        for y, out in ((SOUTH, -1), (-POST_Y, 1)):
            w = POST_X - INNER - .185 if out > 0 else POST_X - INNER - .12
            mid = s * ((POST_X - .10 + INNER + .085) / 2 if out > 0 else (POST_X - .10 + INNER - .02) / 2)
            with placed((mid, y, 0), turned(0, 0, 0 if out < 0 else pi)):
                high = 2.05 if out > 0 else 1.62
                box("stone_cut", (w, .22, .31), (0, 0, .155), edge=.010, rounds=1, grain=0)
                boards([(-w / 2, .31), (w / 2, .31), (w / 2, high), (-w / 2, high)], at((0, -.005, 0), X90), .030, .18, seed=int(y * 10 + s + 90))
                timber("oak", (-w / 2, 0, high + .055), (w / 2, 0, high + .055), .13, .11, .012, .06)
                with placed((0, -.030, 0), X90):
                    pointed_frame_flat("oak", w - .01, .31, high - tip(w, 0, .75) - .015, .075, .05, 0, .75)
        inner_wall(s)
    for n, (s, y) in enumerate(BINS):
        bay(n + 1, s, y)
    hatch()


def inner_wall(s):
    """A low rail between platform and bin, open where the chute of the hood goes through."""
    x = s * (INNER - .06)
    for y0, y1 in ((IN_Y + .30, HOOD_S - .55), (HOOD_S + .55, -EDGE_Y - .35)):
        for z in (DECK + .48, DECK + .92):
            timber("oak", (x, y0, z), (x, y1, z), .055, .075, .010, .06)
        for y in (y0 + .03, (y0 + y1) / 2, y1 - .03):
            timber("oak", (x, y, DECK - .10), (x, y, DECK + 1.0), .075, .075, .010, .08)


def bay(n, s, y):
    x, w = s * POST_X, 1.88
    with placed((0, y, 0), None if s > 0 else turned(0, 0, pi)):
        x = POST_X
        timber("oak", (x, -w / 2 - .02, .355), (x, w / 2 + .02, .355), .19, .09, .012, .06)              # sill
        timber("oak", (x, -w / 2 - .02, 1.63), (x, w / 2 + .02, 1.63), .15, .10, .012, .06)               # rail
        count, each = 5, w / 5
        top = EAVES - UNDER - .20
        for i in range(count):                                                                             # the arcade
            with placed((x, -w / 2 + each * (i + .5), 0), turned(0, 0, pi / 2) @ X90):
                pointed_frame_flat("oak", each + .012, 1.68, top - tip(each, 0, .9) + .005, .030, .050, 0, .9)
        for q in (-1, 1):                                                                                  # iron guides
            for a in (0, .045):
                box("iron_forged", (.007, .05, 2.36), (BOARD_X - .0225 + a, q * (w / 2 - .02), 1.55), edge=.0015, rounds=1)
            box("iron_forged", (.045, .006, 2.36), (BOARD_X, q * (w / 2 + .006), 1.55), edge=0)
        fill_board(f"fill_{n}", w - .05, BOARD_HIGH, BOARD_HIGH, (BOARD_X, 0, BIN_LOW + .045), SIDE)
        for i in range(2, 6):                                                                              # bronze marks on a post tell the share
            box("bronze", (.006, .09 if i == 5 else .05, .014), (POST_X + .103, w / 2 + .11, BIN_LOW + .05 + BOARD_HIGH * i / 5), edge=0)


def hatch():
    """The northern bay in the west: no bin but the way out to the loading stage, a pointed door frame in boards."""
    x, y, w = -POST_X, -4.65, 1.88
    with placed((x, y, 0), turned(0, 0, -pi / 2)):
        flat_wall("stone_cut", w, DECK - .33, .20, .30, .60, (0, 0, .31), edge=.007)
        top = EAVES - UNDER - .20
        outline = [(-w / 2, DECK), (w / 2, DECK), (w / 2, top), (-w / 2, top)]
        boards(outline, at((0, -.02, 0), X90), .032, .18, holes=[arch_hole(1.16, DECK - .1, 1.45, sharp=.80, more=.05)], seed=8)
        pointed_frame("oak", 1.16, 1.45 - DECK, .10, .12, (0, 0, DECK), X90, sharp=.80, steps=8, edge=.007, rounds=1)
    x0, x1 = -POST_X + .1, -INNER - .02
    planks(x0, x1, -5.58, -3.76, DECK, .045, .20, along="x")
    box("oak_dark", (.05, 1.3, .55), (x1 - .03, -4.65, .62), edge=0)
    for y in (-5.62, -3.74):
        box("oak_dark", (x1 - x0, .035, DECK - .36), ((x0 + x1) / 2, y, (DECK + .33) / 2), edge=0)


def make():
    drive()
    platforms()
    posts()
    bins()
