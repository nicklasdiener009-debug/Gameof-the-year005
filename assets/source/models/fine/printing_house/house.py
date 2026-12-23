"""The house under the book: a stone floor, two low side walls of brick between stone buttresses, four corner piers with
clustered shafts that carry the pages, and the north wall with its tall leaded window. The south side is open from pier to
pier.

What carries what: the ribs of the roof stand on corbels in the side walls, a buttress stands outside against each of them.
Only in the middle, where the drive shaft goes through, there is none: a pointed arch leads the load round the opening.
In the north the belt leaves through a low pointed door under the window.
"""
from hearth.arcade import stone, upright
from printing_house.tools import *
from printing_house.light import slim

F = P.FLOOR
SILL, TOP = .66, 2.92                   # top of the plinth, underside of the moulded course on the walls
IN, OUT = P.WALL_IN, P.WALL_OUT
MID = (IN + OUT) / 2
SOUTH, NORTH = -6.02, 6.10              # ends of the side walls
PIER = (5.34, 6.32)                     # middle of a corner pier
GATE = 1.16                             # opening for the shaft
WALL_Y = (6.14, 6.46)                   # the north wall
WINDOW, SPRING_W, SILL_W = 3.36, 4.02, 2.86
DOOR = (1.24, 1.32)
YZ = Matrix(((0, 0, 1, 0), (1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 0, 1)))
SOOT = []


# slots in the floor, (x0, x1, y0, y1), in which the great spur wheel and the two outer cams run
PITS = [(1.08, 1.22, -.37, .37), (-3.70, -3.60, -.24, .24), (3.60, 3.70, -.24, .24)]


def cut_round(flag, holes):
    """What is left of a flag (x0, x1, y0, y1) round the holes."""
    left = [flag]
    for h0, h1, k0, k1 in holes:
        new = []
        for x0, x1, y0, y1 in left:
            if h0 >= x1 or h1 <= x0 or k0 >= y1 or k1 <= y0:
                new.append((x0, x1, y0, y1))
                continue
            a, b = max(x0, h0), min(x1, h1)
            new += [p for p in ((x0, a, y0, y1), (b, x1, y0, y1), (a, b, y0, max(y0, k0)), (a, b, min(y1, k1), y1)) if p[1] - p[0] > .03 and p[3] - p[2] > .03]
        left = new
    return left


def floor():
    """Flags of a hand's thickness, laid in rows of uneven length, a border of long stones round them."""
    n = dice()
    out_x, out_y = 5.96, 6.96
    b = .34
    for s in (-1, 1):
        for long, across in ((out_x, False), (out_y - b, True)):
            q = -long
            while q < long - .01:
                e = min(long, q + n.uniform(1.0, 1.6))
                if long - e < .5:
                    e = long
                w = F - .008 + n.uniform(-.002, .002)
                if across:
                    stack("stone_cut", [(0, 0), (0, w * .7), (.018, w)], b - .006, e - q - .005, (s * (out_x - b / 2), (q + e) / 2, 0), edge=0)
                else:
                    stack("stone_cut", [(0, 0), (0, w * .7), (.018, w)], e - q - .005, b - .006, ((q + e) / 2, s * (out_y - b / 2), 0), edge=0)
                q = e
    y = -out_y + b
    while y < out_y - b - .01:
        d = min(n.uniform(.62, .86), out_y - b - y)
        if out_y - b - y - d < .4:
            d = out_y - b - y
        x = -out_x + b - n.uniform(0, .5)
        while x < out_x - b - .01:
            e = x + n.uniform(.75, 1.35)
            if out_x - b - e < .4:
                e = out_x - b
            a = max(x, -out_x + b)
            z, tilt = F - .025 + n.uniform(-.0025, .0015), turned(n.uniform(-.0015, .0015), n.uniform(-.0015, .0015))
            for p0, p1, q0, q1 in cut_round((a + .003, e - .003, y + .003, y + d - .003), PITS):
                box("stone_cut", (p1 - p0, q1 - q0, .05), ((p0 + p1) / 2, (q0 + q1) / 2, z), tilt, edge=.006)
            x = e
        y += d
    for x0, x1, y0, y1 in PITS:                         # an iron rim round every pit
        for x in (x0 - .012, x1 + .012):
            box("iron_forged", (.024, y1 - y0 + .048, .012), (x, (y0 + y1) / 2, F - .003), edge=.002)
        for y in (y0 - .012, y1 + .012):
            box("iron_forged", (x1 - x0, .024, .012), ((x0 + x1) / 2, y, F - .003), edge=.002)


# ------------------------------------------------------------------------------------------------ side walls

def run_of(profile, side, a, b, surface="stone_cut", each=1.1, edge=.005):
    """Moulded stones along a side wall; the profile's x stands out from the wall's middle, outwards."""
    n = dice()
    y = a
    while y < b - .01:
        e = min(b, y + n.uniform(each * .8, each * 1.25))
        if b - e < each * .4:
            e = b
        loft(surface, [[(side * (MID + x), q, z) for x, z in profile] for q in (y + .002, e - .002)], edge=edge, grain=1)
        y = e


PLINTH = [(-.19, F), (.235, F), (.235, F + .20), (.225, F + .225), (.205, F + .235), (.205, SILL - .10), (.200, SILL - .07), (.180, SILL - .045), (.172, SILL), (-.19, SILL)]
COURSE = [(-.19, TOP), (.19, TOP), (.205, TOP + .012), (.225, TOP + .035), (.232, TOP + .060), (.232, TOP + .085), (.195, TOP + .125), (-.19, TOP + .125)]


def lancet(side, y, wide=.44, low=1.20, spring=2.05):
    """A slim window: stone frame of single pieces, leaded panes."""
    t = tip(wide, spring)
    with placed((side * MID, y, 0), turned(0, 0, side * pi / 2)):          # its outside looks to -y
        for d, w, band_w in ((-.150, wide, .085), (.140, wide, .070)):
            pointed_stones("stone_cut", w, spring, band_w, .10, (0, d, 0), stones=4)
            for s in (-1, 1):
                q, k = low, 3
                h = (spring - low) / k
                for i in range(k):
                    long = band_w + (.05 if i % 2 == 0 else 0)
                    box("stone_cut", (long, .10, h - .004), (s * (w / 2 + long / 2), d, low + h * (i + .5)), edge=.004)
        loft("stone_cut", [[(x, yy, z) for yy, z in ((-.24, low - .10), (-.24, low - .055), (-.10, low), (.20, low), (.20, low - .10), (-.19, low - .10))] for x in (-wide / 2 - .13, wide / 2 + .13)], edge=.005, grain=0)
        glazing(wide - .02, low, spring, 0, 4)


def glazing(wide, low, spring, y, across, cusp=1.0, warm=.25):
    """Leaded lights: small upright panes in lead, some of them golden, iron bars before them."""
    full = arch_outline(wide, low, spring, cusp, 10)
    plate("lead", full, .012, (0, y, 0), FRONT, holes=[flat(arch_outline(wide - .036, low + .018, spring, cusp, 10))], edge=0)
    n = dice()
    high = tip(wide, spring, cusp)
    dx = wide / across
    dz = dx * 1.5
    rows = int((high - low) / dz) + 1
    for r in range(rows):
        for c in range(across):
            x0, z0 = -wide / 2 + dx * c, low + dz * r
            shape = clipped([(x0 + .004, z0 + .004), (x0 + dx - .004, z0 + .004), (x0 + dx - .004, z0 + dz - .004), (x0 + .004, z0 + dz - .004)], full)
            if shape and area(shape) > 4e-4:
                mx, mz = sum(p[0] for p in shape) / len(shape), sum(p[1] for p in shape) / len(shape)
                name = "glass_gold" if n.random() < warm else "glass"
                plate(name, [(p - mx, z - mz) for p, z in shape], .004, (mx, y, mz), FRONT @ turned(n.uniform(-.02, .02), n.uniform(-.02, .02)), edge=0)
    came = [(-.005, -.007), (.005, -.007), (.005, .007), (-.005, .007)]
    r_ = wide * cusp
    for c in range(1, across):
        x = -wide / 2 + dx * c
        top = spring + math.sqrt(max(0, r_ * r_ - (abs(x) + r_ - wide / 2) ** 2))
        kit.sweep("lead", [(x, y, low), (x, y, top - .004)], came)
    for r in range(1, rows):
        z = low + dz * r
        half = wide / 2 if z <= spring else math.sqrt(max(0, r_ * r_ - (z - spring) ** 2)) - (r_ - wide / 2)
        if half > .02:
            kit.sweep("lead", [(-half, y, z), (half, y, z)], came)


BAYS = [(-5.22, 1), (-3.3, 2), (-1.42, 1), (1.42, 1), (3.3, 2), (5.22, 1)]


def side_wall(side):
    lights = []
    for y, count in BAYS:
        lights += [y] if count == 1 else [y - .42, y + .42]
    w = .44
    holes = [flat([(y + x, z) for x, z in arch_outline(w + .10, 1.13, 2.05, 1.0, 8)]) for y in lights]
    gate = GATE + .10
    t = 1.30
    for a, b in ((SOUTH, -gate / 2), (gate / 2, NORTH)):
        inside = [h for h, y in zip(holes, lights) if a < y < b]
        s = 1 if a > 0 else -1
        # the wall, its end cut round the pointed opening in the middle
        arch_ = [(x, z) for x, z in arch_outline(gate, SILL, t, 1.0, 10) if x * s > -.001]
        arch_ = sorted(arch_, key=lambda p: p[1])
        arch_ = [(s * gate / 2, SILL)] + [p for p in arch_ if p[1] > SILL + .001] + [(0, TOP)]
        far = NORTH if s > 0 else SOUTH
        shape = flat(arch_ + [(far, TOP), (far, SILL)])
        if area(shape) < 0:
            shape = shape[::-1]
        plate("brick_laid", shape, OUT - IN - .05, (side * (MID + .015), 0, 0), YZ, holes=inside, edge=0, grain=1)
        plate("lime", shape, .030, (side * (IN + .014), 0, 0), YZ, holes=inside, edge=0)       # whitewashed plaster inside
    for y in lights:
        lancet(side, y)
    run_of(PLINTH, side, SOUTH, -GATE / 2 - .16)
    run_of(PLINTH, side, GATE / 2 + .16, NORTH)
    run_of(COURSE, side, SOUTH, NORTH)
    for y in P.RIBS:
        if y:
            buttress(side, y)
    shaft_gate(side, t)


def buttress(side, y):
    """Set back twice, with sloping weatherings; its stones go round the corner in turn."""
    n = dice()
    wide = .50
    steps = ((F, .62, .300), (.62, 1.72, .262), (1.72, 2.80, .175))
    for a, b, deep in steps:
        rows = max(1, round((b - a) / .27))
        h = (b - a) / rows
        for i in range(rows):
            cut_ = (.20 if i % 2 else -.02) * wide
            for x0, x1 in ((-wide / 2, cut_), (cut_, wide / 2)):
                box("stone_cut", (deep + .02 + n.uniform(-.002, .002), x1 - x0 - .004, h - .004), (side * (OUT - .02 + deep / 2), y + (x0 + x1) / 2, a + h * (i + .5)), edge=.006)
    for z, d0, d1, w in ((.62, .300, .262, wide), (1.72, .262, .175, wide), (2.80, .175, .0, wide)):
        shape = [(OUT - .02, z), (OUT + d0 + .022, z), (OUT + d0 + .022, z + .030), (OUT + d0 + .010, z + .045), (OUT + d1 - .005, z + .05 + (d0 - d1) * 1.35), (OUT - .02, z + .05 + (d0 - d1) * 1.35)]
        loft("stone_cut", [[(side * x, q, h) for x, h in shape] for q in (y - w / 2 - .018, y + w / 2 + .018)], edge=.005, grain=1)


def shaft_gate(side, spring):
    """The arch round the shaft, with a stone under the bearing."""
    with placed((side * MID, 0, 0), turned(0, 0, side * pi / 2)):
        for d, w, b in ((-.165, GATE, .16), (.150, GATE, .11), (-.215, GATE + .02, .07)):
            pointed_stones("stone_cut", w, spring, b, .11 if d != -.215 else .05, (0, d, 0), stones=6)
            for s in (-1, 1):
                k = 3
                h = (spring - SILL) / k
                for i in range(k):
                    long = b + (.07 if i % 2 == 0 and d != -.215 else 0)
                    box("stone_cut", (long, .11 if d != -.215 else .05, h - .004), (s * (w / 2 + long / 2), d, SILL + h * (i + .5)), edge=.004)
        for s in (-1, 1):
            loft("stone_cut", [[(s * x, -y, z) for y, z in PLINTH] for x in (GATE / 2 - .02, GATE / 2 + .158)], edge=.005, grain=0)
        # threshold and the block that carries the bearing, set back in three steps
        loft("stone_cut", [[(x, -y, z) for y, z in ((-.19, F), (.225, F), (.225, SILL - .26), (.19, SILL - .22), (-.19, SILL - .22))] for x in (-GATE / 2 + .024, GATE / 2 - .024)], edge=.006, grain=0)
        top = P.SHAFT - .107
        stack("stone_cut", [(0, SILL - .22), (0, .72), (.030, .80), (.055, .86), (.060, 1.16), (.050, 1.22), (.020, 1.29), (.015, top)], .36, .26, (0, 0, 0), edge=.006)


# ------------------------------------------------------------------------------------------------ corner piers

def pier(sx, sy):
    """Eight-sided core with four slim shafts, a foot that spreads, a capital with leaves, and the block on which the
    pages stand."""
    x, y = sx * PIER[0], sy * PIER[1]
    with placed((x, y, 0)):
        stack("stone_cut", [(0, F - .02), (0, F + .20), (.020, F + .23), (.035, F + .25), (.035, F + .42), (.055, F + .45)], .80, .80, edge=.007)
        base, cap = F + .45, 2.52
        n = dice()
        z = base
        while z < cap - .02:                                      # drums of the core
            h = min(n.uniform(.42, .56), cap - z)
            if cap - z - h < .25:
                h = cap - z
            stone(*upright(circle(.245, 8, start=pi / 8), z + .002, z + h - .002), edge=.006, chips=1.2, big=.016, rounds=1, grid=.17)
            z += h
        for i in range(4):
            a = pi / 2 * i
            c = V((.255 * math.cos(a), .255 * math.sin(a), 0))
            lathe("stone_cut", [(.0, base), (.105, base), (.107, base + .045), (.098, base + .062), (.084, base + .070), (.080, base + .085), (.088, base + .100), (.082, base + .120), (.066, base + .130), (.062, base + .150), (.062, cap - .02), (0, cap - .02)], c, sides=20)
            lathe("stone_cut", [(.060, 1.50), (.078, 1.505), (.084, 1.525), (.084, 1.555), (.078, 1.575), (.060, 1.580)], c, sides=20)
            for k in range(8):                                    # capital: stiff leaves that curl over
                leaf(c, a + 2 * pi * k / 8, cap)
            lathe("stone_cut", [(.060, cap - .02), (.074, cap - .012), (.076, cap), (.068, cap + .012), (.064, cap + .03), (.070, cap + .10), (.095, cap + .16), (.120, cap + .19), (0, cap + .19)], c, sides=20)
        prism("stone_cut", circle(.25, 8, start=pi / 8), cap, cap + .19, .004)
        stack("stone_cut", [(.050, cap + .19), (.012, cap + .215), (0, cap + .235), (0, cap + .285), (.012, cap + .295)], .84, .80, edge=.005)
        # springer: cut to the lie of the pages
        top = [(q, P.roof_at(q, P.BOARD + .012 + 9 * .054) - .004) for q in (4.92, 5.1, 5.3, 5.5, 5.72)]
        shape = [(sx * q - x, z) for q, z in top] + [(sx * 5.72 - x, cap + .295), (sx * 4.94 - x, cap + .295)]
        plate("stone_cut", shape, .56, (0, sy * (6.36 - PIER[1]), 0), FRONT, edge=.007)


def leaf(c, a, z):
    rib = [(.066, .015, .013, .006), (.070, .055, .020, .010), (.078, .095, .025, .013), (.094, .130, .027, .016), (.114, .152, .025, .017), (.130, .154, .021, .016), (.136, .142, .016, .013), (.132, .128, .010, .009), (.124, .122, .004, .003)]
    d, s = V((math.cos(a), math.sin(a), 0)), V((-math.sin(a), math.cos(a), 0))
    rings = []
    for i, (r, h, w, t) in enumerate(rib):
        p, q = rib[max(0, i - 1)], rib[min(len(rib) - 1, i + 1)]
        e = V((q[0] - p[0], q[1] - p[1])).normalized()
        n = d * e.y + V((0, 0, -e.x))
        m = V(c) + d * r + V((0, 0, z + h))
        rings.append([(m + s * u + n * v)[:] for u, v in ((-w, 0), (-w * .6, t * .8), (0, t), (w * .6, t * .8), (w, 0), (0, -t * .3))])
    loft("stone_cut", rings)


# ------------------------------------------------------------------------------------------------ north wall

def under_pages(x):
    return P.roof_at(x, P.BOARD + .012 + 9 * .054)


def north_wall():
    y0, y1 = WALL_Y
    mid, thick = (y0 + y1) / 2, y1 - y0
    w = 4.96
    top = [(x, under_pages(x) + .02) for x in [w * (1 - i / 14) for i in range(29)] if abs(x) > .02] 
    peak = P.leaf(P.BOARD + .012 + 9 * .054)[0]
    slope = (P.leaf(P.BOARD + .5)[0] - P.leaf(P.BOARD + .5)[1])
    top = [(x, under_pages(x)) for x, _ in top if abs(x) > peak.x] 
    top.insert(len(top) // 2, (0, peak.y + peak.x * slope.y / -slope.x))
    frame = .15
    window = arch_outline(WINDOW + 2 * frame, SILL_W - .14, SPRING_W, 1.0, 20)
    window = [(x, z) for x, z in window]
    door = DOOR[0] + .26
    low = arch_outline(door, .02, DOOR[1], .90, 10)
    low = [p for p in low if p[1] > .1]
    line = [(-w, .60), (-door / 2, .60)] + [(x, z) for x, z in sorted([p for p in low if p[0] < -1e-6], key=lambda p: p[1])] + [(0, tip(door, DOOR[1], .90))] + \
           [(x, z) for x, z in sorted([p for p in low if p[0] > 1e-6], key=lambda p: -p[1])] + [(door / 2, .60), (w, .60)] + top
    plate("brick_laid", flat(line), thick - .07, (0, mid + .015, 0), FRONT, holes=[flat(window)], edge=0, grain=1)
    plate("lime", flat(line), .030, (0, y0 + .034, 0), FRONT, holes=[flat(window)], edge=0)     # whitewashed plaster inside
    # plinth and a moulded course at the height of the sill
    pl = [(-thick / 2 - .03, F), (thick / 2 + .075, F), (thick / 2 + .075, F + .20), (thick / 2 + .062, F + .232), (thick / 2 + .045, F + .24), (thick / 2 + .045, SILL - .10), (thick / 2 + .02, SILL - .05), (thick / 2 + .012, SILL), (-thick / 2 - .03, SILL)]
    co = [(-thick / 2 - .012, 2.52), (thick / 2 + .012, 2.52), (thick / 2 + .035, 2.545), (thick / 2 + .060, 2.58), (thick / 2 + .060, 2.61), (thick / 2 + .02, 2.66), (-thick / 2 - .012, 2.66)]
    n = dice()
    for s in (-1, 1):
        for profile, a in ((pl, door / 2 + .02), (co, 0)):
            q = a
            while q < w - .05:
                e = min(w, q + n.uniform(.85, 1.25))
                if w - e < .5:
                    e = w
                loft("stone_cut", [[(s * x, mid + d, z) for d, z in profile] for x in (q + .002, e - .002)], edge=.005, grain=0)
                q = e
    # the door
    for d, ww, b, t in ((thick / 2 - .03, DOOR[0], .13, .15), (thick / 2 + .035, DOOR[0] + .05, .12, .06), (-thick / 2 + .04, DOOR[0], .13, .14)):
        pointed_stones("stone_cut", ww, DOOR[1], b, t, (0, mid + d, 0), sharp=.90, stones=5)
        for s in (-1, 1):
            k = 4
            h = (DOOR[1] - F) / k
            for i in range(k):
                long = b + (.09 if i % 2 == 0 and t > .1 else 0)
                box("stone_cut", (long, t, h - .004), (s * (ww / 2 + long / 2), mid + d, F + h * (i + .5)), edge=.005)
    north_window(mid, thick)


def ring_plate(surface, r1, r0, thick, place, sides=48, edge=.004):
    return plate(surface, circle(r1, sides), thick, place, FRONT, holes=[circle(r0, sides)], edge=edge)


def north_window(mid, thick):
    """Three lights under a rose that is a wheel with twelve teeth. Jambs in single stones, a deep sloping sill."""
    w, s0, low = WINDOW, SPRING_W, SILL_W
    for d, ww, b, t in ((thick / 2 - .02, w, .15, .14), (thick / 2 + .045, w + .10, .15, .07), (-thick / 2 + .02, w, .15, .14)):
        pointed_stones("stone_cut", ww, s0, b, t, (0, mid + d, 0), stones=11)
        for s in (-1, 1):
            k = 4
            h = (s0 - low) / k
            for i in range(k):
                long = b + (.11 if i % 2 == 0 and t > .1 else 0)
                box("stone_cut", (long, t, h - .004), (s * (ww / 2 + long / 2), mid + d, low + h * (i + .5)), edge=.005)
    n = 4
    for i in range(n):
        a, b = -w / 2 - .20 + (w + .40) * i / n, -w / 2 - .20 + (w + .40) * (i + 1) / n
        loft("stone_cut", [[(x, mid + d, z) for d, z in ((-thick / 2 - .06, low - .14), (-thick / 2 - .06, low - .10), (-.07, low), (.07, low), (thick / 2 + .09, low - .10), (thick / 2 + .09, low - .14))] for x in (a + .002, b - .002)], edge=.005, grain=0)
    # tracery: three pointed lights, the middle one higher, two small eyes and the wheel
    each = w / 3
    bar = .058
    lights = [(-each, 4.02), (0, 4.42), (each, 4.02)]
    thick_t = .13
    y = mid
    for x in (-each / 2, each / 2):                               # mullions with a round shaft before and behind
        z = low
        while z < 4.0:
            e = min(4.42, z + .58)
            loft("stone_cut", [[(x + p, y + q, h) for p, q in ((-.05, -.03), (-.022, -.075), (.022, -.075), (.05, -.03), (.05, .03), (.022, .075), (-.022, .075), (-.05, .03))] for h in (z + .001, e - .001)], edge=.003, grain=2)
            z = e
        for d in (-.085, .085):
            lathe("stone_cut", [(.030, low), (.036, low + .05), (.028, low + .07), (.022, low + .10), (.022, 3.80), (.032, 3.82), (.026, 3.84), (.034, 3.90), (.040, 3.92), (.040, 3.95), (0, 3.95)], (x, y + d, 0), sides=14)
    for x, sp in lights:
        wide = each - bar if x == 0 else each - bar
        a = pointed(wide, sp, 12, .95)
        plate("stone_cut", flat(outward(a, bar) + a[::-1]), thick_t, (x, y, 0), FRONT, edge=.006)
    rose = (0, 6.02, .56)
    ring_plate("stone_cut", rose[2] + .07, rose[2], thick_t, (0, y, rose[1]), edge=.008)
    for s in (-1, 1):                                             # daggers between the lights and the wheel
        eye = (s * .78, 5.28, .235)
        ring_plate("stone_cut", eye[2] + .055, eye[2], thick_t * .92, (eye[0], y, eye[1]), 32, edge=.006)
        for i in range(4):
            a = pi / 4 + pi / 2 * i
            c = V((eye[0] + .155 * math.cos(a), eye[1] + .155 * math.sin(a)))
            ring_plate("stone_cut", .100, .072, .07, (c.x, y, c.y), 20, edge=.003)
        plate("glass_gold", circle(eye[2] + .01, 32), .005, (eye[0], y, eye[1]), FRONT, edge=0)
    for i in range(12):                                           # the wheel: twelve small lancets round a hub
        a = 2 * pi * i / 12
        e, g = V((math.cos(a), math.sin(a))), V((-math.sin(a), math.cos(a)))
        shape = [(e * q + g * u)[:] for q, u in ((.15, -.017), (.40, -.017), (.40, .017), (.15, .017))]
        plate("stone_cut", shape, .085, (0, y, rose[1]), FRONT, edge=.004)
        b = a + pi / 12
        e, g = V((math.cos(b), math.sin(b))), V((-math.sin(b), math.cos(b)))
        up = pointed(.17, .40, 6, 1.0)
        head = [(e * z + g * x)[:] for x, z in flat(outward(up, .026) + up[::-1])]
        plate("stone_cut", head, .085, (0, y, rose[1]), FRONT, edge=.003)
    ring_plate("stone_cut", .165, .105, .10, (0, y, rose[1]), 36, edge=.005)
    pane = lambda name, r0, r1, a, b: plate(name, flat([(r0 * math.cos(a), r0 * math.sin(a)), (r1 * math.cos(a), r1 * math.sin(a)), (r1 * math.cos((a + b) / 2) * 1.02, r1 * math.sin((a + b) / 2) * 1.02), (r1 * math.cos(b), r1 * math.sin(b)), (r0 * math.cos(b), r0 * math.sin(b))]), .005, (0, y, rose[1]), FRONT, edge=0)
    for i in range(12):
        a = 2 * pi * i / 12
        pane("glass_blue" if i % 2 else "glass_gold", .13, .42, a + .01, a + pi / 6 - .01)
        pane("glass", .42, rose[2] + .01, a + .005, a + pi / 6 - .005)
    plate("glass_red", circle(.115, 24), .005, (0, y, rose[1]), FRONT, edge=0)
    # what is left between them is a sheet of clear lights
    full = arch_outline(w - .01, 4.0, s0, 1.0, 20)
    holes = [circle(rose[2] + .03, 48, (0, rose[1]))] + [circle(.26, 32, (s * .78, 5.28)) for s in (-1, 1)]
    cut_low = [(-w / 2 + .01, 4.02)]
    for x, sp in lights:
        a = pointed(each - bar + .02, sp, 10, .95)
        cut_low += [(x + p, z + .012) for p, z in a]
    cut_low += [(w / 2 - .01, 4.02)]
    upper = [p for p in full if p[1] > 4.021]
    upper = sorted(upper, key=lambda p: -p[0])
    plate("glass", flat(cut_low + upper), .005, (0, y, 0), FRONT, holes=holes, edge=0)
    for a, b in (((-.60, 5.62), (-1.06, 5.52)), ((.60, 5.62), (1.06, 5.52)), ((-.50, 5.30), (-.10, 5.46)), ((.50, 5.30), (.10, 5.46)), ((0, 5.24), (0, 5.42)), ((-.78, 5.55), (-.52, 5.75)), ((.78, 5.55), (.52, 5.75)), ((-1.20, 4.92), (-1.0, 5.10)), ((1.20, 4.92), (1.0, 5.10)), ((0, 6.62), (0, 6.86))):
        kit.sweep("stone_cut", [(a[0], y, a[1]), (b[0], y, b[1])], [(-.022, -.05), (.022, -.05), (.022, .05), (-.022, .05)], edge=.004, rounds=1)
    for x, sp in lights:
        with placed((x, 0, 0)):
            glazing(each - bar + .01, low, sp, y, 5, .95, warm=.12)
            for z in (low + .42, low + .90):                      # iron bars hold the lead against the wind
                rod("iron_forged", (-each / 2, y - .022, z), (each / 2, y - .022, z), .008, 8)


@slim()
def make():
    floor()
    for side in (-1, 1):
        side_wall(side)
    for sx in (-1, 1):
        for sy in (-1, 1):
            pier(sx, sy)
    north_wall()
    mark("slot_mount", (0, 0, 0))
