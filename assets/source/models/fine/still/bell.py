"""The great bell: 24 bronze ribs, clear panes in lead between them, the brew and its stirrer inside.

It stands in the bronze kerb of the fire ring and carries the copper head on its collar. The ribs carry, the panes only
close: every pane is a thin bent plate of its own that lies in lead cames, each row ending in pointed heads. The hoop at the
shoulder holds the bell against the wind; hoists and mast reach for it. Two fields above the hoop are bronze doors, one for
each hoist; through a bronze plate on the north side the level shaft comes in.

The stirrer hangs on a bevel wheel under the collar: main shaft 24 : 48 mast 24 : 24 level shaft 12 : 36 stirrer, one round in
six of the main shaft. Its two arches skim just inside the glass and draw their leaves through the brew.

Nodes that are no wheels: bubble_i swell on the brew and burst (stretch), rise_i climb behind the glass, see moves.py.
"""
from still.common import *

RIBS = 24
STEP = 2 * pi / RIBS
SPLIT = (4.22, 5.10, 5.98, 7.95, 8.45)  # feet of the pointed cames
DOORS = (13, 22)                        # fields 195 and 330 degrees
GLAND = 6                               # 90 degrees, where the level shaft comes in
SOOT = [(tuple(BELL + polar(2.15, rad(30 * i), 3.40)), .5, .45) for i in range(12)]


def half_field(z):
    """Half the angle between two ribs that is free at this height."""
    return STEP / 2 - .020 * rib_size(z) / bell_r(z)


def rib_size(z):
    return .62 + .38 * min(1, bell_r(z) / 2.3)


def head(u):
    """The line of a pointed arch over a field, 0 at both ribs, 1 in the middle."""
    x = abs(2 * u - 1)
    c = .55                             # the middles of its two bends lie beyond the middle
    r = 1 + c
    top = math.sqrt(r * r - c * c)
    return math.sqrt(max(0, r * r - (x + c) ** 2)) / top


def rise(z):
    return bell_r(z) * STEP * .62


def lines():
    """Lower and upper line of every row: (function of u, is it lead)."""
    def bowed_(z):
        return lambda u: z + rise(z) * head(u)

    def level(z):
        return lambda u: z
    below = [level(GLASS[0])] + [bowed_(z) for z in SPLIT[:3]] + [level(HOOP)]
    above = [level(HOOP)] + [bowed_(z) for z in SPLIT[3:]] + [level(GLASS[1])]
    return list(zip(below, below[1:])) + list(zip(above, above[1:]))


def sheet(surface, i, low, high, across=6, up=5, thick=.005, out=0.0, inset=.004, tilt=(0, 0)):
    """A bent plate that fills a field between two lines. thick 0: only its face, for glass, whose edges lie in the lead
    and whose second face would only make it milky."""
    mid = STEP * i
    grid = {}
    for side_ in (0, 1):
        for q in range(across + 1):
            u = q / across
            u = .02 + .96 * u
            a0, a1 = low(u) + inset, high(u) - inset
            for k in range(up + 1):
                z = a0 + (a1 - a0) * k / up
                a = mid + (2 * u - 1) * (half_field(z) + .002)
                lean = tilt[0] * (2 * u - 1) + tilt[1] * (2 * k / up - 1)
                grid[side_, q, k] = on_bell(a, z, out + lean + (side_ - .5) * thick)
    number = {key: n for n, key in enumerate(grid)}
    faces = []
    for q in range(across):
        for k in range(up):
            faces.append([number[1, q, k], number[1, q + 1, k], number[1, q + 1, k + 1], number[1, q, k + 1]])
            faces.append([number[0, q, k], number[0, q, k + 1], number[0, q + 1, k + 1], number[0, q + 1, k]])
    if not thick:
        faces = faces[::2]
        grid = {key: p for key, p in grid.items() if key[0]}
        faces = [[n - len(grid) for n in f] for f in faces]
    rim = [] if not thick else [(q, 0) for q in range(across)] + [(across, k) for k in range(up)] + [(q, up) for q in range(across, 0, -1)] + [(0, k) for k in range(up, 0, -1)]
    for p, q in zip(rim, rim[1:] + rim[:1]):
        faces.append([number[0, *p], number[0, *q], number[1, *q], number[1, *p]])
    mesh = raw(list(grid.values()), faces)
    layer, du, dv = mesh.uv_layers.new(name="UVMap"), dice().random() * 5, dice().random() * 5
    for loop in mesh.loops:
        p = mesh.vertices[loop.vertex_index].co
        a = (math.atan2(p.y, p.x) - mid + pi) % (2 * pi) - pi
        layer.data[loop.index].uv = ((a * 2.3 + du) * (1 if thick else .6), (p.z + dv) * (1 if thick else .6))
    return finish(mesh, surface, edge=0, uv=False)


def came(i, line, wide=.012, high=.008, surface="lead"):
    """Lead along a line of a field: a flat round-backed bar that shows on both sides."""
    path = [(STEP * i + (2 * u - 1) * half_field(line(u)) * 1.02, line(u)) for u in (0, .12, .26, .40, .5, .60, .74, .88, 1)]
    rings = []
    for k, (a, z) in enumerate(path):
        p, q = path[max(0, k - 1)], path[min(len(path) - 1, k + 1)]
        way = (on_bell(*q) - on_bell(*p)).normalized()
        n = bell_way(a, z)
        side_ = n.cross(way)
        c = on_bell(a, z)
        rings.append([c + side_ * x + n * y for x, y in ((-wide, 0), (-wide * .55, high), (wide * .55, high), (wide, 0), (wide * .55, -high), (-wide * .55, -high))])
    loft(surface, rings, caps=False)


def panes():
    rows = lines()
    for i in range(RIBS):
        for k, (low, high) in enumerate(rows):
            if k == 4 and i in DOORS:
                door(i, low, high)
            elif k == 6 and i == GLAND:
                gland(i, low, high)
            else:
                d = dice()
                sheet("glass_clear", i, low, high, up=6 if k == 3 else 4, thick=0, tilt=(d.uniform(-.004, .004), d.uniform(-.004, .004)))
            if k in (0, 1, 2, 4, 5):
                came(i, high)
                if not (k == 4 and i in DOORS):
                    z = high(.5)
                    rivet(on_bell(STEP * i, z, .006), towards(bell_way(STEP * i, z)), .015, "lead")


def ribs():
    """Cast bronze: a web that the panes lie against, a round bead in front."""
    zs = [GLASS[0] - .02 + (GLASS[1] + .05 - GLASS[0]) * k / 28 for k in range(29)]
    line = [(-.016, -.050), (.016, -.050), (.020, -.012), (.031, -.008), (.031, .008), (.018, .013), (.013, .030), (0, .037), (-.013, .030), (-.018, .013), (-.031, .008), (-.031, -.008), (-.020, -.012)]
    for i in range(RIBS):
        a = STEP * (i + .5)
        across, rings = polar(1, a + pi / 2), []
        for z in zs:
            n, k = bell_way(a, z), rib_size(z)
            rings.append([on_bell(a, z) + across * x * k + n * y * k for x, y in line])
        loft("bronze", rings)
        # a foot like a leaf in the kerb, a small collar where it swells most
        n = bell_way(a, 3.42)
        with placed(on_bell(a, 3.40, .012), Matrix((across, Z, n)).transposed().to_4x4()):
            plate("bronze", [(-.052, 0), (.052, 0), (.050, .05), (.024, .10), (.012, .17), (0, .215), (-.012, .17), (-.024, .10), (-.050, .05)], .030, (0, 0, .012), edge=.006)
        for z in (5.60,):
            n = bell_way(a, z)
            turn = Matrix((across, n.cross(across), n)).transposed().to_4x4()
            box("bronze", (.078, .040, .070), on_bell(a, z, .004), turn, edge=.008)


def hoop():
    """The bronze band of the shoulder, a finger in front of it the forged ring that hoists and mast hold."""
    r = bell_r(HOOP)
    lathe("bronze", [(r - .035, HOOP - .030), (r + .020, HOOP - .034), (r + .034, HOOP - .026), (r + .034, HOOP - .014), (r + .026, HOOP - .008), (r + .024, HOOP + .008), (r + .030, HOOP + .014), (r + .028, HOOP + .026), (r + .008, HOOP + .032), (r - .045, HOOP + .030), (r - .035, HOOP - .030)], sides=96)
    o = r + .085
    lathe("iron_forged", [(o, HOOP - .030), (o + .016, HOOP - .030), (o + .018, HOOP - .026), (o + .018, HOOP + .026), (o + .016, HOOP + .030), (o, HOOP + .030), (o, HOOP - .030)], sides=96)
    for i in range(RIBS):
        a = STEP * (i + .5)
        with placed(polar(r + .02, a, HOOP), turned(0, 0, a)):
            box("bronze", (.070, .034, .040), (.034, 0, 0), edge=.005)
            rivet((.083, 0, 0), towards(X), .014)


def collar_():
    """The neck of the bell: a moulded bronze ring that closes the ribs and carries the head."""
    z = GLASS[1]
    r = bell_r(z)
    lathe("bronze", [(r - .06, z - .02), (r + .045, z - .028), (r + .060, z - .016), (r + .060, z + .004), (r + .046, z + .012), (r + .038, z + .030), (r + .040, z + .075), (r + .060, z + .095), (r + .095, z + .105), (r + .105, z + .118), (r + .105, z + .158), (r + .095, z + .170), (r - .06, z + .170), (r - .06, z - .02)], sides=96)
    for i in range(RIBS):
        a = STEP * (i + .5)
        with placed(polar(r + .036, a, z + .052), towards(polar(1, a))):
            lathe("bronze", [(.030, 0), (.028, .010), (.016, .012), (.013, .020), (0, .023)], sides=12)


def door(i, low, high):
    """A charging door: a bronze plate that fills its field, a copper throat in it that rises to the hoist's chute."""
    a = STEP * i
    sheet("bronze", i, low, high, up=5, thick=.020)
    across = polar(1, a + pi / 2)
    d = (polar(1, a) * .72 + Z * .60).normalized()
    up = d.cross(across) * -1
    c = polar(1.60, a, 7.60)
    corners = ((-1, -1), (1, -1), (1, 1), (-1, 1))

    def ring(s, w, h):
        return [c + d * s + across * x * w + up * y * h for x, y in corners]
    loft("copper_old", [ring(0, .148, .120), ring(.78, .160, .140), ring(.78, .150, .130), ring(.02, .138, .110)], caps=False, edge=.004)
    for s, w in ((.24, .155), (.50, .160), (.76, .166)):
        h = w - .024
        loft("iron_forged", [ring(s - .016, w - .010, h - .010), ring(s - .016, w + .008, h + .008), ring(s + .016, w + .008, h + .008), ring(s + .016, w - .010, h - .010)], closed=True, edge=.003)
    for x in (-1, 1):                   # two small stays from the plate
        rod("iron_forged", on_bell(a + x * .075, 7.86, .01), c + d * .50 + across * x * .16 + up * .13, .011, 8)


def gland(i, low, high):
    a = STEP * i
    sheet("bronze", i, low, high, up=5, thick=.020)
    y = bell_r(LEVEL)
    bush((0, y + .05, LEVEL), Y, .030, .20, .034)
    for k in range(6):
        t = 2 * pi * k / 6
        bolt((.050 * math.cos(t), y + .148, LEVEL + .050 * math.sin(t)), towards(Y), .013, washer=False)


def brew():
    """It stands a hand deep behind the glass; the stirrer draws a hollow round itself."""
    zs = [3.42, 3.6, 3.9, 4.2, 4.5, 4.8, BREW - .03]
    line = [(bell_r(z) - .060, z) for z in zs] + [(bell_r(BREW) - .075, BREW + .004), (bell_r(BREW) - .13, BREW - .012), (2.0, BREW - .004), (1.6, BREW), (1.2, BREW - .006), (.8, BREW - .022), (.45, BREW - .055), (.2, BREW - .12), (.05, BREW - .20)]
    lathe("liquid", line, sides=72)
    # froth that the stirrer leaves along the glass
    d = dice()
    rings = []
    for k in range(64):
        a = 2 * pi * k / 64
        r, w, h = bell_r(BREW) - .070, d.uniform(.03, .11), d.uniform(.008, .026)
        rings.append([polar(r, a, BREW - .01), polar(r - .004, a, BREW + h), polar(r - w * .5, a, BREW + h * .9), polar(r - w, a, BREW - .012)])
    loft("lime", rings, closed=True)


def bubbles():
    d = random.Random(12)
    for i in range(9):
        a, r, big = 2.39996 * i + .3, 1.95 - .11 * i, d.uniform(.075, .150)
        with moving(f"bubble_{i}", tuple(polar(r, a, BREW - .008)), swell=big, share=round(i * .37 % 1, 3)):
            lathe("glass_clear", [(big, 0), (big * .97, big * .22), (big * .80, big * .52), (big * .48, big * .76), (0, big * .86)], sides=18)
            lathe("lime", [(big * .985, 0), (big * 1.05, .004), (big * 1.10, 0)], sides=18)
    for i in range(20):
        a, big = rad(150 + 11.6 * i + d.uniform(-4, 4)), d.uniform(.022, .060)
        with moving(f"rise_{i}", tuple(on_bell(a, 3.6, -.17)), climb=round(a, 5), share=round(i * .618 % 1, 3)):
            lathe("glass_clear", [(0, -big), (big * .5, -big * .87), (big * .87, -big * .5), (big, 0), (big * .87, big * .5), (big * .5, big * .87), (0, big)], sides=14)
            lathe("lime", [(big * .35, big * .955), (big * .50, big * .88), (big * .62, big * .80)][::-1], sides=10)


def leaf(place, turn, long, wide, thick=.012, surface="bronze"):
    """A pierced leaf: the blade of the stirrer."""
    out = [(0, 0), (wide * .5, long * .25), (wide * .55, long * .5), (wide * .35, long * .78), (0, long), (-wide * .35, long * .78), (-wide * .55, long * .5), (-wide * .5, long * .25)]
    hole = [(x * .52, long * .22 + y * .55) for x, y in out]
    plate(surface, out, thick, place, turn, holes=[hole], edge=.003)


def stirrer():
    with moving("stirrer", (0, 0, 0), spin="z", ratio=STIR):
        eight("bronze", (0, 0, 3.6), (0, 0, LEVEL - .02), .040)
        bevel("bronze", 36, 12, .016, (0, 0, LEVEL), (0, 0, -1), (0, 1, 0), bore=.036, hub=.075)
        path = bowed([(.05, 0, 7.62), (.42, 0, 7.42), (1.02, 0, 6.90), (1.55, 0, 6.25), (1.92, 0, 5.62), (2.10, 0, 5.05), (2.10, 0, 4.55), (1.86, 0, 4.05)], 5)
        for k in range(4):
            with placed(turn=turned(0, 0, pi / 2 * k)):
                drawn("bronze", path, rect(.016, .070), lambda t: 1.15 - .45 * t, edge=.003)
                # a second, lower bar meets it: together a pointed arch with a round eye in its corner
                beam("bronze", (.05, 0, 6.05), (1.66, 0, 6.05), .014, .040, edge=.003)
                drawn("bronze", bowed([(.05, 0, 5.35), (.40, 0, 5.42), (.80, 0, 5.66), (1.10, 0, 6.03)], 5), rect(.014, .036), lambda t: 1.0, edge=.003)
                tube("bronze", (.78, -.010, 6.42), (.78, .010, 6.42), .355, .325, 32, .003, rounds=1)
                for t in range(6):
                    c = pi / 3 * t + pi / 6
                    beam("bronze", (.78 + .06 * math.cos(c), 0, 6.42 + .06 * math.sin(c)), (.78 + .33 * math.cos(c), 0, 6.42 + .33 * math.sin(c)), .010, .016, edge=.002)
                tube("bronze", (.78, -.012, 6.42), (.78, .012, 6.42), .070, .040, 16, .003, rounds=1)
                for r, high in ((.70, .52), (1.20, .60), (1.70, .52)):
                    rod("bronze", (r, 0, 6.05), (r, 0, BREW + high * .5), .010, 8)
                    leaf((r, 0, BREW + high * .62), at(turn=turned(0, 0, .5)) @ X90 @ turned(0, 0, pi), high * .95, .20)
        for z, r in ((7.62, .085), (6.05, .080), (5.35, .070)):
            lathe("bronze", [(.036, z - .075), (r * .8, z - .070), (r, z - .040), (r * 1.1, z), (r, z + .040), (r * .8, z + .070), (.036, z + .075)], sides=20)


def level_shaft():
    """From the mast through the gland to the stirrer, 12 teeth at its south end, 24 at its north end."""
    n = -BELL.y
    with moving("level_shaft", (0, 0, LEVEL), spin="y", ratio=LEVELS):
        with placed((0, 0, -LEVEL)):
            eight("iron_forged", (0, .06, LEVEL), (0, n - .07, LEVEL), .030)
            bevel("bronze", 12, 36, .016, (0, 0, LEVEL), (0, 1, 0), (0, 0, -1), gap=True, bore=.028, hub=.050)
            bevel("iron_forged", 24, 24, .0095, (0, n, LEVEL), (0, -1, 0), (0, 0, -1), gap=True, bore=.028, hub=.055)
            drive.collar(0, bell_r(LEVEL) + .185, LEVEL, (0, 1, 0), .030, .024, .012)
    # inside, the shaft's nose and the stirrer hang in one forged bridle under the collar
    for s in (-1, 1):
        drawn("iron_forged", bowed([(s * .93, 0, 8.93), (s * .62, 0, 8.86), (s * .33, 0, 8.80), (s * .08, 0, 8.78)], 5), rect(.050, .016), lambda t: 1 - .2 * t, edge=.003)
    lathe("bronze", [(0, 8.76), (.060, 8.76), (.066, 8.77), (.066, 8.81), (.045, 8.83), (.020, 8.86), (0, 8.87)], sides=20)
    rod("iron_forged", (0, 0, LEVEL + .03), (0, 0, 8.77), .022, 12)


def make():
    with placed(BELL):
        panes()
        ribs()
        hoop()
        collar_()
        brew()
        bubbles()
        stirrer()
        level_shaft()


from still.slim import lighten  # noqa: E402
make = lighten(make)
