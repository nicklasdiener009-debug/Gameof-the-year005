"""Wall of a building: 4 m wide along x, 4 m high, its middle plane at y 0, the outside looks to -y.

Stone plinth, oak frame with pegged joints, brick below and round the window, lime above, one pointed window of
dressed stone with lead lights and iron bars. Timbers for things to hang on: x -1.92, -0.70, 0.70, 1.92, and the
rail at z 1.40 to 1.54.
"""
from parts.shared import *

D = .16                                  # timber through the wall
POST, STUD = 1.92, .70
SILL, RAIL, TOP = (.45, .61), (1.40, 1.54), (3.84, 4.0)
WIDE, LOW, SPRING, BAND = .74, 1.84, 2.74, .115     # window


def timber(a, b, wide, deep=D, **more):
    """Post or beam in the plane of the wall."""
    a, b = V((a[0], 0, a[1])), V((b[0], 0, b[1]))
    turn = Matrix() if abs(a.x - b.x) < 1e-6 else Y90
    size = (wide, deep, (b - a).length)
    return box("oak", size, (a + b) / 2, turn, edge=.005, grain=2, **more)


def pegs(x, z, across, out=D / 2):
    """Two pegs through a joint, at both faces of the wall."""
    for s in (-1, 1):
        for d in (-1, 1):
            peg((x + (d * .036 if across else 0), s * out, z + (0 if across else d * .036)), (0, s, 0))


def bricks(x0, x1, z0, z1, hole=None):
    """Brick panel in lime. hole: closed outline (x, z) that is kept free; bricks at it are cut to fit."""
    panel = box("lime", (x1 - x0, .088, z1 - z0), ((x0 + x1) / 2, 0, (z0 + z1) / 2), edge=0)
    rows = round((z1 - z0) / .073)
    row, joint = (z1 - z0) / rows, .009
    n = max(1, round((x1 - x0) / .225))
    each = (x1 - x0) / n
    if hole:
        cut(panel, plate("lime", hole, .5, turn=FRONT, edge=0))
    tool = hole and plate("lime", hole, .5, turn=FRONT, edge=0)
    line = hole and hole + hole[:1]
    for r in range(rows):
        x = x0 - (each / 2 if r % 2 else 0)
        while x < x1 - 1e-6:
            a, b = max(x, x0) + joint / 2, min(x + each, x1) - joint / 2
            x += each
            c, d = z0 + r * row + joint / 2, z0 + (r + 1) * row - joint / 2
            if hole:
                shape = [(a, c), (b, c), (b, d), (a, d)]
                share = clipped(shape, hole)
                share = area(share) / area(shape) if share else 0
                if share > .86:
                    continue
            thing = box("brick_fire", (b - a, .108 + dice().uniform(-.002, .002), d - c), ((a + b) / 2, 0, (c + d) / 2), edge=.005, rounds=1, grain=0)
            if hole and share > 0:
                away = thing.modifiers.new("cut", "BOOLEAN")
                away.operation, away.solver, away.object = "DIFFERENCE", "EXACT", tool
                thing.modifiers.move(1, 0)
    if hole:
        parts[:] = [(t, k) for t, k in parts if t is not tool]


def bay(a, b):
    """Side field between two uprights: brick below, a pointed arch of two curved braces above."""
    bricks(a, b, SILL[1], RAIL[0])
    middle, wide = (a + b) / 2, b - a
    mid = 2.72
    timber((a, mid), (b, mid), .10, .14)
    for x, s in ((a, 1), (b, -1)):
        pegs(x - s * .03, mid, False)
    for z0, z1 in ((RAIL[1], mid - .05), (mid + .05, TOP[0])):
        box("lime", (wide - .001, .104, z1 - z0 - .001), (middle, 0, (z0 + z1) / 2), edge=.002)
    # Braces: they rise along the uprights and meet under the top plate.
    band, z0 = .095, mid + .052
    outer, r, top = quarter(wide / 2, TOP[0] - .002 - z0, 18)
    inner = [(band + (r - band) * (1 - math.cos(t)), (r - band) * math.sin(t)) for t in (top * i / 18 for i in range(24))]
    inner = [p for p in inner if p[0] < wide / 2 - .0015]
    f = r - band
    y = math.sqrt(max(0, f * f - (f + band - wide / 2 + .0015) ** 2))
    inner.append((wide / 2 - .0015, y))
    for s in (-1, 1):
        ring = [(x, y_ + (outer[-1][1] - outer[0][1])) for x, y_ in outer]
        ring[-1] = (wide / 2 - .0015, ring[-1][1])
        shape = flat(inner + ring[::-1])
        shape = [((x if s > 0 else wide - x) + a, y_ + z0) for x, y_ in shape]
        plate("oak", shape, .132, turn=FRONT, edge=.004, grain=1)
        for d in (-1, 1):
            peg((a + .045 if s > 0 else b - .045, d * .066, z0 + .10), (0, d, 0), .010)
            peg((middle - s * .085, d * .066, TOP[0] - .125), (0, d, 0), .010)


def window():
    outer = flat([(-WIDE / 2 - BAND, LOW - .10), (WIDE / 2 + BAND, LOW - .10)] + outward(pointed(WIDE, SPRING, 16), BAND)[::-1])
    bricks(-STUD + .07, STUD - .07, RAIL[1], TOP[0], [(x * 1.006, z) for x, z in outer])
    deep = .20
    pointed_stones("stone_cut", WIDE, SPRING, BAND, deep, stones=6, edge=.006)
    rows, g = 4, .004
    for i in range(rows):
        a, b = LOW + (SPRING - LOW) * i / rows, LOW + (SPRING - LOW) * (i + 1) / rows
        for s in (-1, 1):
            box("stone_cut", (BAND, deep, b - a - g), (s * (WIDE + BAND) / 2, 0, (a + b) / 2), edge=.006)
    # Mortar core, so that no light comes through the joints.
    core = flat([(-WIDE / 2 - BAND + .006, LOW - .02)] + outward(pointed(WIDE, SPRING, 16), BAND - .006) + [(WIDE / 2 + BAND - .006, LOW - .02)])
    near = [(-WIDE / 2 - .006, LOW - .02)] + outward(pointed(WIDE, SPRING, 16), .006) + [(WIDE / 2 + .006, LOW - .02)]
    plate("lime", core + near[::-1], .12, turn=FRONT, edge=0)
    # Sill with a slope and a drip, cut from one stone.
    line = [(-.100, LOW - .10), (.100, LOW - .10), (.100, LOW - .002), (.03, LOW - .002), (-.150, LOW - .030), (-.150, LOW - .060), (-.138, LOW - .066), (-.128, LOW - .060), (-.100, LOW - .078)]
    plate("stone_cut", line, WIDE + 2 * BAND, (0, 0, 0), SIDE, edge=.004, grain=2)
    # Hood mould that throws the rain off, on two small stops.
    back = deep / 2
    curve = outward(pointed(WIDE, SPRING, 20), BAND - .018)
    sweep("stone_cut", [(x, -back - .010, z) for x, z in [(-WIDE / 2 - BAND + .018, SPRING - .06)] + curve + [(WIDE / 2 + BAND - .018, SPRING - .06)]], rect(.034, .028), edge=.006)
    for s in (-1, 1):
        lathe("stone_cut", [(0, 0), (.026, 0), (.028, .012), (.018, .026), (0, .034)], (s * (WIDE / 2 + BAND - .018), -back, SPRING - .075), towards((0, -1, 0)), sides=20, edge=.002)
    # Iron frame in the middle of the stone, with a mullion that splits into two small arches.
    W = WIDE - .004
    b = .022
    hole = [(-W / 2 + b, LOW + b), (W / 2 - b, LOW + b)] + outward(pointed(W, SPRING, 18), -b)[::-1]
    plate("iron_forged", arch_outline(W, LOW, SPRING, steps=18), .030, turn=FRONT, holes=[flat(hole)], edge=.002)
    half = W / 2
    small = pointed(half, SPRING, 12)
    for s in (-1, 1):
        sweep("iron_forged", [(x + s * half / 2, 0, z) for x, z in small], rect(.014, .026), edge=.0015)
    sweep("iron_forged", [(x, 0, z) for x, z in ((0, LOW), (0, SPRING))], rect(.014, .026), edge=.0015)
    ring_z, ring_r = SPRING + .559 * W, .238 * W        # touches the big arch and both small ones
    sweep("iron_forged", [(ring_r * math.cos(t), 0, ring_z + ring_r * math.sin(t)) for t in (2 * pi * i / 32 for i in range(32))], rect(.012, .026), closed=True, edge=.0015)
    # Lead lights.
    dx, dz = W / 8, W / 8 * 1.45
    full = arch_outline(W - .036, LOW + .018, SPRING, steps=16)
    panes = []
    for i in range(-5, 6):
        for k in range(0, 24):
            if (i + k) % 2:
                continue
            x, z = i * dx, LOW + k * dz
            whole = [(x - dx, z), (x, z - dz), (x + dx, z), (x, z + dz)]
            for shape in halves(whole):
                shape = clipped(shape, full)
                if shape and area(shape) > 2e-4:
                    panes.append(shape)
    for shape in panes:
        mx, mz = sum(p[0] for p in shape) / len(shape), sum(p[1] for p in shape) / len(shape)
        plate("steel", [(x - mx, z - mz) for x, z in shape], .003, (mx, 0, mz), FRONT @ turned(dice().uniform(-.022, .022), dice().uniform(-.022, .022)), edge=0)
    for d in (-1, 1):
        for k in range(-16, 28):
            # Lines x = d * (z - z0) * dx / dz, cut to the frame.
            z0 = LOW + 2 * k * dz * .5
            if k % 2:
                continue
            a, b = V((-W, z0 - d * W * dz / dx)), V((W, z0 + d * W * dz / dx))
            inside = [t / 400 for t in range(401) if within(a.lerp(b, t / 400), full)]
            if len(inside) > 4:
                a, b = a.lerp(b, inside[0]), a.lerp(b, inside[-1])
                sweep("iron_cast", [(a.x, 0, a.y), (b.x, 0, b.y)], [(-.0045, -.004), (-.002, -.0058), (.002, -.0058), (.0045, -.004), (.0045, .004), (.002, .0058), (-.002, .0058), (-.0045, .004)])
    # Bars outside the glass: uprights with spear heads through three flats that are let into the stone.
    y = -.052
    flats = [LOW + .10, LOW + .10 + .37, LOW + .10 + .74]
    for z in flats:
        box("iron_forged", (WIDE + .010, .012, .030), (0, y, z), edge=.002)
    for i in range(5):
        x = (i - 2) * WIDE / 5.0
        head = SPRING + (.40, .30, .02)[abs(i - 2)] - (.02 if i == 2 else 0)
        rod("iron_forged", (x, y, LOW - .012), (x, y, head), .0075, 12)
        lathe("iron_forged", [(.0075, 0), (.012, .004), (.012, .010), (.008, .015), (.009, .022), (.014, .040), (.010, .062), (0, .095)], (x, y, head - .002), sides=12)
        for z in flats:
            lathe("iron_forged", [(.0075, -.019), (.0125, -.0165), (.0125, -.015), (.0125, .015), (.0125, .0165), (.0075, .019)], (x, y, z), sides=14)
        lathe("iron_forged", [(.014, 0), (.013, .006), (.0075, .010)], (x, y, LOW - .016), sides=14)


def halves(shape):
    """Panes at the mullion are cut by it."""
    if min(x for x, _ in shape) < -1e-6 and max(x for x, _ in shape) > 1e-6:
        big = 9
        return [clipped(shape, [(-big, -big), (0, -big), (0, big), (-big, big)]), clipped(shape, [(0, -big), (big, -big), (big, big), (0, big)])]
    return [shape]


def within(p, shape):
    return all((b[0] - a[0]) * (p[1] - a[1]) - (b[1] - a[1]) * (p[0] - a[0]) >= 0 for a, b in zip(shape, shape[1:] + shape[:1]))


def make():
    n = 4
    for c, (z0, z1, half) in enumerate(((0, .205, .110), (.205, .385, .100))):
        count = n + c
        for i in range(count):
            a, b = -2 + 4 * i / count, -2 + 4 * (i + 1) / count
            box("stone_cut", (b - a - .004, 2 * half, z1 - z0 - .004), ((a + b) / 2, 0, (z0 + z1) / 2), edge=.007, grain=0)
    cap = [(-.112, .387), (.112, .387), (.112, .418), (.084, .449), (-.084, .449), (-.112, .418)]
    for i in range(n):
        plate("stone_cut", cap, 1 - .004, (-1.5 + i, 0, 0), SIDE, edge=.005, grain=2)
    timber((-2, sum(SILL) / 2), (2, sum(SILL) / 2), SILL[1] - SILL[0])
    timber((-2, sum(TOP) / 2), (2, sum(TOP) / 2), TOP[1] - TOP[0])
    g = .001
    for x, wide in ((-POST, .16), (-STUD, .14), (STUD, .14), (POST, .16)):
        timber((x, SILL[1] + g), (x, TOP[0] - g), wide)
        for z in (SILL[1] - .055, TOP[0] + .055):
            pegs(x, z, True)
    r = sum(RAIL) / 2
    for a, b in ((-POST + .08, -STUD - .07), (-STUD + .07, STUD - .07), (STUD + .07, POST - .08)):
        timber((a + g, r), (b - g, r), RAIL[1] - RAIL[0])
        for x in (a - .035, b + .035):
            pegs(x, r, False)
    bay(-POST + .08, -STUD - .07)
    bay(STUD + .07, POST - .08)
    bricks(-STUD + .07, STUD - .07, SILL[1], RAIL[0])
    window()
    # Iron straps tie the corner posts to sill and top plate.
    for s in (-1, 1):
        for y in (-1, 1):
            for low, high in ((SILL[0] + .03, .735), (3.62, TOP[1] - .03)):
                strap(s * (POST + .02), y, low, high)


def strap(x, y, low, high):
    """Flat iron with pointed ends on the face of a joint."""
    w = .020
    shape = [(-w, low + .03), (0, low), (w, low + .03), (w, high - .03), (0, high), (-w, high - .03)]
    plate("iron_forged", shape, .006, (x, y * (D / 2 + .003), 0), FRONT, edge=.0015)
    for z in (low + .05, high - .05, (low + high) / 2 + (.02 if low < 1 else -.02)):
        bolt((x, y * (D / 2 + .006), z), towards((0, y, 0)), size=.016)
