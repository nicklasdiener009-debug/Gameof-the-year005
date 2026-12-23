"""The covering: boards on the rafters, split oak shingles over them, lead on the hips, a lead apron at the ring round the
open crown, and in the west a steep gablet that keeps the rain off the bevel wheels and shows them through a pointed arch.
"""
from hearth import drive
from hearth import frame as smith
from horse_mill.house import BOARD, SIDES, T8, UP, length, side
from horse_mill.sizes import *
from parts.shared import *
from power.common import ridge

GROUND = False
LAPS = ((EAVE, BEND), (BEND, OPEN + .056))


def face(r):
    """The plane of a roof face: x runs along the eaves, y up the slope from the distance r, z looks out."""
    slope = math.atan(.47 if r <= BEND else .33)
    c, s = math.cos(slope), math.sin(slope)
    turn = Matrix(((0, -c, s, 0), (1, 0, 0, 0), (0, s, c, 0), (0, 0, 0, 1)))
    return at((r, 0, roof(r)), turn), c


def shingles(outline, place, show=.165, wide=(.13, .21), thick=.014, fancy=(), foot=True):
    """Split oak shingles over one flat face, seen only from outside. `outline` is convex and turns left; x runs along
    the eaves, y up the slope. fancy: the rows whose feet are cut to a point."""
    low, high = min(y for _, y in outline), max(y for _, y in outline)
    left, right = min(x for x, _ in outline), max(x for x, _ in outline)
    d, long = dice(), show + .075
    tilt = 1.06 * thick / show
    rows = math.ceil((high - low) / show)
    window = [(x, y - (.035 if y < low + .001 and foot else 0)) for x, y in outline]
    with placed((0, 0, 0), place):
        for k in range(rows):
            y0, x, drop = low + k * show - (.03 if foot else 0), left - d.uniform(0, .15), k in fancy
            while x < right:
                w = .150 if drop else d.uniform(*wide)
                a, b, e = x + .002, x + w - .002, y0 + (0 if drop else d.uniform(-.006, .006))
                x += w
                tail = [(a, e + w * .55), (a + w * .10, e + w * .30), ((a + b) / 2, e), (b - w * .10, e + w * .30), (b, e + w * .55)] if drop else [(a, e + d.uniform(0, .004)), (b, e + d.uniform(0, .004))]
                shape = clipped(flat(tail + [(b, y0 + long), (a, y0 + long)]), window)
                if len(shape) < 3 or area(shape) < .0012:
                    continue
                t, n = thick * d.uniform(.8, 1.1), len(shape)
                up = lambda q: max(0, y0 + long - q) * tilt
                points = [(p, q, up(q)) for p, q in shape] + [(p, q, up(q) + t) for p, q in shape]
                finish(raw(points, [tuple(range(n, 2 * n))] + [(i, (i + 1) % n, (i + 1) % n + n, i + n) for i in range(n)]), "oak_dark", None, 0, grain=1)


def boards(outline, place, wide=.19):
    """The boards below the shingles, of which one sees only the under side."""
    low, high = min(y for _, y in outline), max(y for _, y in outline)
    left, right = min(x for x, _ in outline), max(x for x, _ in outline)
    count = math.ceil((high - low) / wide)
    for i in range(count):
        a, b = low + (high - low) * i / count + .0015, low + (high - low) * (i + 1) / count - .0015
        shape = clipped([(left, a), (right, a), (right, b), (left, b)], outline)
        if len(shape) > 2:
            finish(raw([(x, y, -BOARD + (.004 if i % 2 else 0)) for x, y in shape], [tuple(range(len(shape) - 1, -1, -1))]), "oak", place, 0, grain=0)


def outlines(k, r0, r1, c):
    """The parts of face k between the distances r0 and r1, as convex outlines in its plane."""
    spot = lambda r, y: (y, (r0 - r) / c)
    if k != 4:
        return [[spot(r0, -r0 * T8), spot(r0, r0 * T8), spot(r1, r1 * T8), spot(r1, -r1 * T8)]]
    if r0 > BEND:
        turn = next(r / 1000 for r in range(4700, 3000, -1) if valley(r / 1000) <= CUT)
        right = [spot(r0, CUT), spot(r0, r0 * T8), spot(r1, r1 * T8), spot(r1, valley(r1)), spot(turn, CUT)]
        return [right, [(-x, y) for x, y in right][::-1]]
    right = [spot(r0, valley(r0)), spot(r0, r0 * T8), spot(r1, r1 * T8), spot(r1, valley(r1))]
    return [right, [(-x, y) for x, y in right][::-1]]


def main_roof():
    for k in range(SIDES):
        with side(k):
            for r0, r1 in LAPS:
                place, c = face((r0 + r1) / 2)
                place = at((r0, 0, roof(r0)), place.to_3x3().to_4x4())
                for i, line in enumerate(outlines(k, r0, r1, c)):
                    boards(line, place)
                    first = r0 == EAVE
                    rows = (2, 3) if first else (3, 4) if k != 4 else ()
                    shingles(line, place, fancy=rows, foot=first)
    normal = lambda k, r: turned(0, 0, pi / 4 * k) @ V((.47 if r < BEND else .33, 0, 1))
    for k in range(SIDES):
        way = V((math.cos(pi / 4 * (k + .5)), math.sin(pi / 4 * (k + .5)), 0))
        for r0, r1 in LAPS:
            r0 = r0 + .02 if r0 == EAVE else r0
            n1, n2 = normal(k, (r0 + r1) / 2), normal(k + 1, (r0 + r1) / 2)
            a, b = (way * r / math.cos(pi / 8) + UP * (roof(r) + .030) for r in (r0, r1))
            ridge(a, b, n1, n2, wing=.085, each=.46)
        low = way * (EAVE + .045) / math.cos(pi / 8) + UP * (roof(EAVE + .045) + .062)      # a small bud closes the hip
        lathe("bronze", [(0, -.030), (.020, -.026), (.027, -.012), (.027, 0), (.034, .012), (.028, .034), (.012, .050), (.015, .058), (0, .068)], low, towards(way + UP * .1), sides=14)
    for k in range(SIDES):                              # apron at the ring
        r = OPEN + .054
        length("iron_forged", [(r, roof(r) + .012), (r + .110, roof(r + .110) + .040), (r + .110, roof(r + .110) + .047), (r + .012, roof(r) + .030), (r + .006, roof(r) + .085), (r, roof(r) + .085)], k, .001)


def eaves():
    """A moulded board before the ends of the rafters; in the west it leaves the gablet free."""
    z = roof(EAVE) - BOARD
    line = [(EAVE - .034, z - .092), (EAVE - .022, z - .100), (EAVE - .010, z - .094), (EAVE - .010, z - .030), (EAVE + .004, z - .016), (EAVE + .004, z + BOARD + .016), (EAVE - .034, z + BOARD + .004)]
    for k in range(SIDES):
        if k != 4:
            length("oak", line, k, .002)
            continue
        with side(k):
            for s in (-1, 1):
                n = len(line)
                points = [(r, s * CUT, q) for r, q in line] + [(r, s * r * T8, q) for r, q in line]
                mesh = raw(points, [tuple(range(n)), tuple(range(2 * n - 1, n - 1, -1))] + [(q, q + n, (q + 1) % n + n, (q + 1) % n) for q in range(n)])
                shape = bmesh.new()
                shape.from_mesh(mesh)
                bmesh.ops.recalc_face_normals(shape, faces=shape.faces)
                shape.to_mesh(mesh)
                shape.free()
                finish(mesh, "oak", None, .002, rounds=1, grain=1)


# ------------------------------------------------------------------------------------------------ the gablet

FOOT = .555                                             # its rafters stand on plates this far from the middle
OUTER_X = -GABLE_FRONT                                  # drawn with x to the west, as side 4 is


def gable_z(y, less=0.0):
    return GABLE_RIDGE - abs(y) * GABLE_STEEP - less


def gablet():
    slope = math.atan(GABLE_STEEP)
    c, s_ = math.cos(slope), math.sin(slope)
    back = OPEN + .056
    meets = next(r / 1000 for r in range(4700, 3000, -1) if valley(r / 1000) <= GABLE_HALF)
    thick = BOARD
    with side(4):
        for s in (-1, 1):
            # x runs along the eaves, y up to the ridge, z out
            along = V((-s, 0, 0))
            up = V((0, -s * c, s_))
            out = along.cross(up)
            place = at((0, s * GABLE_HALF, gable_z(GABLE_HALF)), Matrix((along, up, out)).transposed().to_4x4())
            spot = lambda x, y: (-s * x, (GABLE_HALF - y) / c)
            line = [spot(OUTER_X, GABLE_HALF), spot(meets, GABLE_HALF), spot(BEND, valley(BEND)), spot(back, valley(back)), spot(back, 0), spot(OUTER_X, 0)]
            line = line if area(line) > 0 else line[::-1]
            boards(line, place, .16)
            shingles(line, place, show=.140, wide=(.11, .17), thick=.012, fancy=(1, 2))
            # rafters in pairs, pegged together under the ridge
            for x in (4.70, 4.24, 3.78, 3.32):
                top = gable_z(0, thick)
                y0 = GABLE_HALF - .030 if x > 4.2 else FOOT + .07
                y0 = min(y0, valley(x) - .05) if x < meets else y0
                shape = [(0, top), (0, top - .115), (y0, gable_z(y0, thick + .088)), (y0, gable_z(y0, thick))]
                shape = [(s * y, z) for y, z in shape]
                plate("oak", shape if area(shape) > 0 else shape[::-1], .055, (x, 0, 0), SIDE, edge=.003, rounds=1, grain=0)
            # wall plate on the ties, and the cheek between it and the main roof
            timber("oak", (3.30, s * FOOT, TIE[1] - .015), (OUTER_X - .115, s * FOOT, TIE[1] - .015), .105, .090, .010, .10)
            cheek = [(EAVE - .040, roof(EAVE) - .10), (EAVE - .040, gable_z(CUT, thick) - .004), (4.10, gable_z(CUT, thick) - .004), (4.10, roof(4.10) - .10)]
            plate("oak", cheek if area(cheek) > 0 else cheek[::-1], .022, (0, s * (CUT + .013), 0), FRONT, edge=.002, rounds=1, grain=0)
            valley_lead(s, meets)
            barge(s, c)
        ridge((OUTER_X + .02, 0, GABLE_RIDGE + .026), (back + .01, 0, GABLE_RIDGE + .026), (0, GABLE_STEEP, 1), (0, -GABLE_STEEP, 1), wing=.075, each=.40)
        front()


def valley_lead(s, meets):
    """Lead in the valley between gablet and main roof."""
    line = [(r, s * valley(r), roof(r) + .030) for r in (meets - .02, BEND + .4, BEND, 2.7, OPEN + .07)]
    rings = []
    for x, y, z in line:
        rings.append([(x, y + s * .060, z + .010), (x, y, z + .006), (x, y - s * .045, z + .058), (x, y - s * .045, z + .063), (x, y, z + .012), (x, y + s * .060, z + .016)])
    smith.loft("iron_forged", rings, edge=0, grain=0)


def barge(s, c):
    """The carved board that closes the end of the shingles: a slim ogee whose edge is cut in small cusps."""
    x = OUTER_X + .012
    top = lambda y: gable_z(y) + .040
    under, n = [], 5
    for i in range(n):                                  # pointed cusps along the lower edge
        for t in (0, .25, .5, .75):
            y = .030 + (GABLE_HALF + .02 - .030) * (i + t) / n
            under.append((y, top(y) - .150 - .030 * math.sin(pi * t)))
    end = GABLE_HALF + .020
    under += [(end, top(end) - .150), (end + .022, top(end) - .135), (end + .030, top(end) - .100), (end + .018, top(end) - .060), (end + .012, top(end + .012))]
    shape = [(0, top(0) + .004), (0, top(0) - .165)] + under
    shape = [(s * y, z) for y, z in flat(shape)]
    plate("oak", shape if area(shape) > 0 else shape[::-1], .026, (x, 0, 0), SIDE, edge=.003, rounds=1, grain=0)
    for i in range(5):
        y = .10 + .14 * i
        drive.nail((x + .013, s * y, top(y) - .070), towards((1, 0, 0)), .018)


def tip_z(y, line):
    """Height of an arch at this distance from its middle."""
    return next((a[1] + (b[1] - a[1]) * (-y - a[0]) / (b[0] - a[0]) for a, b in zip(line, line[1:]) if a[0] <= -y <= b[0]), 0)


def front():
    """The pointed arch on the ends of the ties, the post of the finial and a bronze star between them."""
    x, low = 4.700, TIE[1] + .031
    wide, band = .74, .070
    spring = low + .02
    line = pointed(wide, spring, 14, .86)
    out = outward(line, band)
    ring = [(-wide / 2 - band, low), *out, (wide / 2 + band, low), (wide / 2, low), *line[::-1], (-wide / 2, low)]
    under = lambda y: gable_z(y, BOARD + .100)
    ring = [(y, min(z, under(y))) for y, z in ring]
    plate("oak_dark", flat(ring)[::-1], .070, (x + .062, 0, 0), SIDE, edge=.004, rounds=1, grain=0)
    # a horseshoe, points up, on a forged bar across the arch
    z = 3.355
    half = next(q / 1000 for q in range(0, 500) if tip_z(q / 1000, line) < z) + .012
    smith.forged([(x + .062, -half, z), (x + .062, half, z)], (0, 0, 1), smith.drawn(.018, 1.5, .1), .010)
    outer = [(.074 * math.cos(a), .080 * math.sin(a)) for a in (math.radians(-238 + 296 * i / 24) for i in range(25))]
    inner = [(.046 * math.cos(a), .054 * math.sin(a)) for a in (math.radians(52 - 284 * i / 24) for i in range(25))]
    plate("bronze", outer + inner, .012, (x + .074, 0, z), SIDE, edge=.002, rounds=1)
    for i in range(7):
        a = math.radians(-215 + 250 * i / 6)
        drive.nail((x + .080, .060 * math.cos(a), z + .067 * math.sin(a)), towards((1, 0, 0)), .011)
    # the finial: a turned post through the ridge, bronze on its tip
    top = GABLE_RIDGE + .05
    drive.stopped("oak", .064, .064, top - .270, top + .030, .010, .04, (OUTER_X + .050, 0, 0))
    lathe("bronze", [(0, top + .030), (.044, top + .030), (.046, top + .038), (.026, top + .050), (.018, top + .070), (.030, top + .084), (.038, top + .104), (.032, top + .126), (.016, top + .150), (.006, top + .190), (0, top + .215)], (OUTER_X + .050, 0, 0), sides=20)
    lathe("oak", [(0, top - .345), (.012, top - .335), (.026, top - .312), (.028, top - .292), (.020, top - .280), (.030, top - .270), (0, top - .270)], (OUTER_X + .050, 0, 0), sides=16)


def make():
    main_roof()
    eaves()
    gablet()
