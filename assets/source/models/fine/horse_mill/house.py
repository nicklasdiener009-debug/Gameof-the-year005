"""The open house over the ring: eight oak posts on carved stones, curved braces, a ring beam, the two ties that carry the
wheels, rafters, and the open crown of forged ribs over the wheel.

It stands like this: the ring beam lies on the heads of the posts, the ties lie on the ring beam and hang in their middle
from the king post, the rafters stand on the ring beam and lean against an eight-sided ring of oak. Over this ring the roof
is open: light falls on the crown wheel, and from above one sees it turn. Eight ribs rise from the ring to the king post.
"""
from hearth import drive
from hearth import frame as smith
from horse_mill.sizes import *
from parts.shared import *

T8 = math.tan(pi / 8)
UP = V((0, 0, 1))
DEEP, BOARD = .20, .022                      # rafters measured upright, thickness of the roof boards


def side(k):
    """Side k seen from the middle: x looks out, y runs along it. 0 east, 2 north, 4 west, 6 south."""
    return placed((0, 0, 0), turned(0, 0, pi / 4 * k))


def corner(k):
    return placed((0, 0, 0), turned(0, 0, pi / 4 * (k + .5)))


def length(surface, profile, k, edge=.004, short=0.0, sides=T8):
    """A bar along side k that meets its neighbours in a mitre. profile: [(distance from the middle, height)]."""
    with side(k):
        n = len(profile)
        points = [(r, -r * sides + short, z) for r, z in profile] + [(r, r * sides - short, z) for r, z in profile]
        mesh = raw(points, [tuple(range(n)), tuple(range(2 * n - 1, n - 1, -1))] + [(q, q + n, (q + 1) % n + n, (q + 1) % n) for q in range(n)])
        shape = bmesh.new()
        shape.from_mesh(mesh)
        bmesh.ops.recalc_face_normals(shape, faces=shape.faces)
        shape.to_mesh(mesh)
        shape.free()
        return finish(mesh, surface, None, edge, rounds=1, grain=1)


def chamfered(r, z, wide, high, c):
    """Section of a bar around r with its edges taken off."""
    a, b, p, q = r - wide / 2, r + wide / 2, z, z + high
    return [(a, p + c), (a + c, p), (b - c, p), (b, p + c), (b, q - c), (b - c, q), (a + c, q), (a, q - c)]


# ------------------------------------------------------------------------------------------------ below the roof

def post(k):
    with corner(k), placed((CORNER, 0, 0)):
        smith.squared("stone_cut", [(0, 0), (.235, 0), (.235, .150), (.222, .172), (.198, .180), (.186, .200), (.170, .262), (.164, .330), (.170, .346), (.170, .372), (.150, .400), (0, .400)], (0, 0, 0), .006)
        drive.stopped("oak", .185, .185, .400, 2.44, .026, .13)
        smith.squared("iron_forged", [(.0905, .404), (.1005, .404), (.1005, .455), (.0905, .455), (.0905, .404)], edge=.002)
        for s in (-1, 1):                    # straps out of the stone, nailed to the oak
            for t in (0, 1):
                place, turn = ((0, s * .0965, 0), FRONT) if t else ((s * .0965, 0, 0), SIDE)
                leaf = [(-.020, .392), (.020, .392), (.017, .640), (.028, .668), (.024, .700), (0, .752), (-.024, .700), (-.028, .668), (-.017, .640)]
                plate("iron_forged", leaf, .008, place, turn, edge=.0015, rounds=1)
                way = V((0, s, 0)) if t else V((s, 0, 0))
                for z in (.52, .60, .69):
                    drive.nail(way * .1005 + UP * z, towards(way), .020)
        # carved head: a hollow and a round, wide enough for both beams that meet on it
        drive.stack("oak_dark", [(.050, 2.415), (.050, 2.440), (.040, 2.450), (.040, 2.466), (.048, 2.476), (.044, 2.505), (.026, 2.545), (.006, 2.575), (0, 2.582), (0, BEAM[0])], .290, .330)
        drive.band(.185, .185, .032, (0, 0, 2.372), .006)


def braces(k):
    with side(k):
        for s in (-1, 1):
            smith.brace((APOTHEM, s * (APOTHEM * T8 - .090), 1.70), (0, -s, 0), BEAM[0], None, .110, .080, R=1.30)


def tracery(k):
    """A forged ring with a pierced quatrefoil in each corner between post, brace and beam: it touches all three."""
    r, away = .159, APOTHEM * T8 - .0925 / math.cos(pi / 8)
    hole = []
    for i in range(4):
        a = pi / 2 * i + pi / 4
        hole += [(.066 * math.cos(a) + .062 * math.cos(a + t), .066 * math.sin(a) + .062 * math.sin(a + t)) for t in (1.95 * (2 * j / 8 - 1) for j in range(9))]
    with side(k):
        for s in (-1, 1):
            place = (APOTHEM, s * (away - r), BEAM[0] - r)
            plate("iron_forged", circle(r - .012, 32), .009, place, SIDE, holes=[flat(hole)], edge=0)
            tube("iron_forged", V(place) - V((.011, 0, 0)), V(place) + V((.011, 0, 0)), r, r - .013, 32, .002, rounds=1)
            for t in (-1, 1):
                lathe("bronze", [(.017, 0), (.014, .006), (.007, .009), (0, .010)], V(place) + V((t * .0045, 0, 0)), towards((t, 0, 0)), sides=10)


def ring_beam(k):
    length("oak", chamfered(APOTHEM, BEAM[0], .150, BEAM[1] - BEAM[0], .016), k, .003)
    with side(k):                            # an angle of flat iron over each joint, inside and out
        for s in (-1, 1):
            for r, out in ((APOTHEM + .0775, 1), (APOTHEM - .0775, -1)):
                end = r * T8
                shape = [(0, -.019), (.24, -.019), (.262, -.030), (.300, 0), (.262, .030), (.24, .019), (0, .019)]
                plate("iron_forged", [(s * (end - x), z) for x, z in shape][::-s], .006, (r + out * .0005, 0, BEAM[0] + .09), SIDE, edge=.0012, rounds=1)
                for x in (.07, .16, .25):
                    drive.nail((r + out * .0035, s * (end - x), BEAM[0] + .09), towards((out, 0, 0)), .018)


def ties():
    """Two long ties, carved in the west where they reach into the gablet, cut to the slope of the roof in the east."""
    wide, (low, high) = .150, TIE
    end, tall = smith.carved_end(high - low), high - low
    x0, x1 = GABLE_FRONT + .10, APOTHEM + .075
    slope = lambda x: roof(x) - BOARD - .012
    cut_ = next(x / 1000 for x in range(3000, 4200) if slope(x / 1000) < high)
    line = [(x0 + p, low + q) for p, q in end[::-1]] + [(x1, low), (x1, slope(x1)), (cut_, high)]
    for s in (-1, 1):
        plate("oak", line[::-1] if area(line) < 0 else line, wide, (0, s * TIE_Y, 0), FRONT, edge=.006, rounds=1, grain=0)
        for x in (-APOTHEM, APOTHEM):        # bolts through both timbers
            drive.nut((x, s * TIE_Y, BEAM[0] - .001), towards((0, 0, -1)), .026)
            if x < 0:
                drive.bolt((x, s * TIE_Y, high), None, .028)
    # the cross piece that holds the head of the turning post, bronze in its middle
    inner = TIE_Y - wide / 2
    plate("oak_dark", rect(.26, 2 * inner - .001), .150, (0, 0, low + .078), holes=[circle(.062, 32)], edge=.005, rounds=1, grain=1)
    lathe("bronze", [(.0405, low - .012), (.092, low - .012), (.092, low + .002), (.062, low + .004), (.062, low + .152), (.084, low + .153), (.084, low + .165), (.0405, low + .165), (.0405, low - .012)], sides=32)
    for s in (-1, 1):
        for t in (-1, 1):
            peg((t * .06, s * (TIE_Y + wide / 2), low + .078), (0, s, 0), .013, .008)
    # the saddle that the king post holds
    timber("oak", (0, -TIE_Y - .17, high + .065), (0, TIE_Y + .17, high + .065), .150, .130, .014, .22)
    for s in (-1, 1):                        # forged stirrups round tie and saddle
        for x in (-.052, .052):
            for t in (-1, 1):
                rod("iron_forged", (x * 1.75, s * TIE_Y + t * (wide / 2 + .011), low - .012), (x * 1.75, s * TIE_Y + t * (wide / 2 + .011), high + .150), .0095, 10, edge=0)
                drive.nut((x * 1.75, s * TIE_Y + t * (wide / 2 + .011), high + .1435), None, .022)
        for x in (-.091, .091):
            box("iron_forged", (.036, wide + .060, .012), (x, s * TIE_Y, low - .007), edge=.002, rounds=1)
            box("iron_forged", (.036, wide + .060, .012), (x, s * TIE_Y, high + .1365), edge=.002, rounds=1)


# ------------------------------------------------------------------------------------------------ the timbers of the roof

def rafter(place, turn, r1, wide, grow=1.0):
    """One rafter in the plane x, z of its place, from the eaves up to r1. grow: a hip is longer than its side is deep."""
    top = lambda r: roof(r) - BOARD - .001
    line = [(EAVE - .035, top(EAVE - .035)), (BEND, top(BEND)), (r1, top(r1)), (r1, top(r1) - DEEP), (BEND, top(BEND) - DEEP), (APOTHEM - .075, BEAM[1]), (APOTHEM + .078, BEAM[1])]
    tail = [(APOTHEM + .10 + (EAVE - .035 - APOTHEM - .10) * t, BEAM[1] + .000 + (top(EAVE - .035) - .075 - BEAM[1]) * t + .030 * math.sin(pi * t)) for t in (i / 8 for i in range(9))]
    line = flat([(r * grow, z) for r, z in line + tail])
    with placed(place, turn):
        plate("oak", line if area(line) > 0 else line[::-1], wide, (0, 0, 0), FRONT, edge=.004, rounds=1, grain=0)


OFFSETS = (0, .62, 1.24)


def rafters():
    grow = 1 / math.cos(pi / 8)
    for k in range(SIDES):
        rafter((0, 0, 0), turned(0, 0, pi / 4 * (k + .5)), OPEN + .055, .095, grow)
        for y in sorted({q * s for q in OFFSETS for s in (-1, 1)}):
            if k == 4 and abs(y) < .75:
                continue
            up = max(OPEN + .055, abs(y) / T8 + .14)
            with side(k):
                rafter((0, y, 0), None, up, .070)


RING = (roof(OPEN) - .235, roof(OPEN) + .130)    # under and upper side of the ring round the opening
CROWN_LINE = [(OPEN + .012, RING[1] + .020), (OPEN - .010, RING[1] + .110), (OPEN - .120, RING[1] + .250), (1.66, RING[1] + .400), (1.20, RING[1] + .500), (.72, RING[1] + .585), (.36, RING[1] + .685), (.115, RING[1] + .830)]


def soft(line, steps=5):
    """A smooth line through all these points."""
    out = []
    for i in range(len(line) - 1):
        a, b, c, d = (V(line[max(0, min(len(line) - 1, j))]) for j in (i - 1, i, i + 1, i + 2))
        out += [.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3) for t in (q / steps for q in range(steps))]
    return out + [V(line[-1])]


def opening():
    """The ring that the rafters press on, capped with lead, and a cresting of forged points on it."""
    low, high = RING
    for k in range(SIDES):
        length("oak", chamfered(OPEN, low, .105, high - low, .012), k, .003)
        length("iron_forged", [(OPEN - .066, high + .001), (OPEN + .066, high + .001), (OPEN + .074, high - .014), (OPEN + .080, high - .013), (OPEN + .070, high + .009), (OPEN, high + .022), (OPEN - .070, high + .009), (OPEN - .080, high - .013), (OPEN - .074, high - .014)], k, 0)
        half = OPEN * T8 - .045
        n = 8
        w = 2 * half / n
        with side(k):
            for z in (.030, .062):
                box("iron_forged", (.008, 2 * half, .010), (OPEN, 0, high + z), edge=0)
            for i in range(n):               # small arches that end in a point, a bead between them
                y = -half + w * (i + .5)
                line = [(y - w / 2 + .004, high + .062)] + [(y + p, q) for p, q in pointed(w - .008, high + .066, 4, 1.0)] + [(y + w / 2 - .004, high + .062)]
                smith.forged([V((OPEN, p, q)) for p, q in line], (1, 0, 0), .010, .007, edge=0)
                peak = high + .066 + (w - .008) * .866
                smith.loft("iron_forged", [[(OPEN + p * r, y + q * r, z) for p, q in ((1, 0), (0, 1), (-1, 0), (0, -1))] for z, r in ((peak - .004, .004), (peak + .016, .011), (peak + .052, .001))], edge=0)
            for s in (-1, 1):                # flat angles over the joints of the ring
                shape = [(0, -.017), (.17, -.017), (.19, -.026), (.225, 0), (.19, .026), (.17, .017), (0, .017)]
                end = (OPEN - .0555) * T8
                plate("iron_forged", [(s * (end - p), q) for p, q in shape][::-s], .006, (OPEN - .0555, 0, low + .085), SIDE, edge=.0012, rounds=1)
                for p in (.06, .15):
                    drive.nail((OPEN - .0585, s * (end - p), low + .085), towards((-1, 0, 0)), .017)


def crown():
    """Eight forged ribs with bronze buds, bound by a hoop, that meet in a boss on the king post."""
    grow = 1 / math.cos(pi / 8)
    line = soft(CROWN_LINE)
    for k in range(SIDES):
        with corner(k):
            path = [V((p.x * grow, 0, p.y)) for p in line]
            smith.forged(path, (0, 1, 0), lambda t: .034 - .012 * t, lambda t: .058 - .024 * t, edge=.003)
            foot = path[0]
            box("iron_forged", (.110, .080, .014), (foot.x - .010, 0, foot.z + .003), edge=.002, rounds=1)
            for s in (-1, 1):
                drive.nail((foot.x + s * .038 - .010, .026 * s, foot.z + .010), None, .018)
            for i in (6, 11, 16, 21, 26):    # buds along the back of the rib
                p, way = path[i], (path[i + 1] - path[i - 1]).normalized()
                out = V((0, 1, 0)).cross(way)
                out = out if out.z > 0 else -out
                size = 1.15 - .012 * i
                lathe("bronze", [(.012 * size, 0), (.015 * size, .010 * size), (.010 * size, .018 * size), (.024 * size, .036 * size), (.020 * size, .054 * size), (.006 * size, .072 * size), (0, .078 * size)], p + out * (.026 - .0004 * i), towards(out - way * .55), sides=8)
    r, z = CROWN_LINE[4]
    for k in range(SIDES):                   # hoop
        length("iron_forged", [(r - .005, z - .050), (r + .005, z - .050), (r + .005, z - .022), (r - .005, z - .022)], k, .0015)
        with corner(k):
            box("iron_forged", (.030, .046, .046), (r * grow, 0, z - .036), edge=.002, rounds=1)


def king():
    foot, head = TIE[1] + .130, RING[1] + .640
    drive.stopped("oak", .130, .130, foot, head, .020, .10)
    for s in (-1, 1):                        # straps hold the saddle to the king post
        plate("iron_forged", [(-.022, TIE[1] - .004), (.022, TIE[1] - .004), (.018, 3.38), (.028, 3.41), (0, 3.48), (-.028, 3.41), (-.018, 3.38)], .008, (s * .0795, 0, 0), SIDE, edge=.0015, rounds=1)
        for z in (3.06, 3.20, 3.30, 3.40):
            drive.nail((s * .0835, 0, z), towards((s, 0, 0)), .020)
    for k in range(0, SIDES, 2):             # four struts keep it upright
        a = pi / 4 * (k + .5)
        way = V((math.cos(a), math.sin(a), 0))
        timber("oak", way * .070 + UP * 3.30, way * (OPEN - .050) / math.cos(pi / 8) + UP * (RING[0] + .075), .060, .085, .010, .12)
    drive.band(.130, .130, .034, (0, 0, head - .060), .006)
    top = CROWN_LINE[-1][1]
    lathe("bronze", [(0, head), (.090, head), (.098, head + .008), (.098, head + .024), (.078, head + .036), (.060, head + .060), (.056, top - .050), (.066, top - .036), (.122, top - .024), (.130, top - .010), (.122, top + .006), (.060, top + .016),
                     (.030, top + .024), (.024, top + .036), (.038, top + .052), (.042, top + .066), (.032, top + .084), (.014, top + .100), (.006, 4.975), (0, 4.984)], sides=24)
    assert top + .100 < 4.97, top


def make():
    for k in range(SIDES):
        post(k)
        braces(k)
        tracery(k)
        ring_beam(k)
    ties()
    rafters()
    opening()
    crown()
    king()
