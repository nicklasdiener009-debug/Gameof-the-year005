"""Wall of a building: 4 m wide along x, 4 m high, its middle plane at y 0, the outside looks to -y.

Two oak posts and a head beam carry it; carved stone and brick only fill the frame. make() has one large pointed
window with stone tracery and lead lights, make(window=False) two blind arches. Inside it is limed between the timbers.
Things hang on the posts: x -1.92 and 1.92, their outside at y -0.12.
"""
from parts.shared import *

POST, WIDE, DEEP = 1.92, .16, .24        # posts: place, width, depth
IN = POST - WIDE / 2                     # the filling reaches from -IN to IN
FOOT, SILL = .60, .70                    # stone foot, top of its sloping course
COURSE, HEAD = 3.50, 3.72                # moulded course, head beam above it
FACE = -.075                             # outside of the bricks
FIELDS = {True: ((0, 1.50, 1.90),), False: ((-.92, 1.04, 2.26), (.92, 1.04, 2.26))}      # middle, clear width, springing
BANDS = .205                             # width of the two stone orders


def joint(x, z, across):
    """Two pegs through a joint, seen on both faces."""
    for s in (-1, 1):
        for d in (-1, 1):
            peg((x + d * .034 if across else x + d * .022, s * DEEP / 2, z + (d * .022 if across else d * .045)), (0, s, 0), .013, .007)


def frame():
    for s in (-1, 1):
        x = s * POST
        box("stone_cut", (WIDE - .003, .34, .13), (x, 0, .065), edge=.008, rounds=1)
        timber("oak", (x, 0, .131), (x, 0, HEAD), WIDE, DEEP, .020, .30)
        shoe(x, 0, WIDE, DEEP, .132, .15, faces=(0, 2))
        joint(x, HEAD - .075, False)
        joint(x, HEAD + .10, True)
    timber("oak", (-2, 0, (HEAD + 4) / 2), (2, 0, (HEAD + 4) / 2), DEEP, 4 - HEAD, .024, .26)


def foot():
    for c, half in enumerate((.170, .158)):
        n, shift = 5, (-.11, .11)[c]
        cuts = [-IN + 2 * IN * i / n + (shift if 0 < i < n else 0) for i in range(n + 1)]
        for a, b in zip(cuts, cuts[1:]):
            box("stone_cut", (b - a - .004, 2 * half, .296), ((a + b) / 2, 0, .15 + .3 * c), edge=.008, rounds=1, grain=0)
    for low, high, deep in ((.004, SILL - .02, .22), (COURSE + .01, HEAD - .01, .20)):      # mortar core: no light through the joints
        box("lime", (2 * IN - .02, deep, high - low), (0, 0, (low + high) / 2), edge=0)
    slope = [(-.195, FOOT), (.13, FOOT), (.13, SILL), (-.125, SILL), (-.195, FOOT + .040)]
    course = [(-.13, COURSE), (.125, COURSE), (.125, HEAD - .002), (-.185, HEAD - .002), (-.185, HEAD - .075), (-.172, HEAD - .088)]
    course += [(-.172 + .040 * math.sin(t), HEAD - .088 - .062 * (1 - math.cos(t))) for t in (pi / 2 * i / 5 for i in range(1, 6))] + [(-.140, COURSE + .062), (-.140, COURSE + .028)]
    for i in range(4):
        x = -IN + 2 * IN * (i + .5) / 4
        for line in (slope, course):
            plate("stone_cut", line, IN / 2 - .004, (x, 0, 0), SIDE, edge=.004, rounds=1, grain=2)


def reach(z, wide, spring, more):
    """Half the width of a pointed opening at height z, `more` further out; 0 above it."""
    if z < spring:
        return wide / 2 + more
    left = (wide + more) ** 2 - (z - spring) ** 2
    return max(0, math.sqrt(left) - wide / 2) if left > 0 else 0


def brickwork(x0, x1, z0, z1, face, thick, spans):
    """Bricks, a long and a short one in turn. spans(z) gives the stretches that are free of stone at that height."""
    rows = round((z1 - z0) / .0755)
    row = (z1 - z0) / rows
    long, short = .238, .120
    for c in range(rows):
        z, k = z0 + (c + .5) * row, 0
        free = spans(z)
        x = x0 - (.0595 if c % 2 else 0) - (0 if c % 2 else .0)
        while x < x1:
            a, b = max(x, x0), min(x + (long if (k + c) % 2 == 0 else short), x1)
            x += long if (k + c) % 2 == 0 else short
            k += 1
            for p, q in free:
                u, v = max(a, p), min(b, q)
                if v - u > .030:
                    out = dice().uniform(-.0025, .0025)
                    box("brick_fire", (v - u - .009, thick, row - .009), ((u + v) / 2, face + thick / 2 + out, z), turned(0, 0, dice().uniform(-.004, .004)), edge=.005, rounds=1, grain=0)


def orders(x, wide, spring):
    """Pointed arch in two stepped rings of single stones, with a roll at the inner edge and a hood that sheds rain."""
    n = 8 if wide > 1.2 else 6
    with placed((x, 0, 0)):
        pointed_stones("stone_cut", wide, spring, .100, .160, (0, 0, 0), stones=n, joint=.003, edge=.008)
        pointed_stones("stone_cut", wide + .206, spring, .102, .230, (0, -.015, 0), sharp=(wide + .103) / (wide + .206), stones=n, joint=.003, edge=.010)
        roll = pointed(wide, spring, 16)
        sweep("stone_cut", [(p, -.086, z) for p, z in outward(roll, .006)], .018, round_=1)
        hood = [(-.030, -.024), (.030, -.024), (.030, .004), (.006, .026), (-.030, .026)]
        curve = outward(roll, BANDS + .014)
        for s in (-1, 1):                # two halves that meet in the point
            half = [(p, z) for p, z in curve[:len(roll) // 2 + 1]]
            half[-1] = (-.001, half[-1][1])
            sweep("stone_cut", [(-s * p, -.150, z) for p, z in half], [(q * (1 if s < 0 else -1), r) for q, r in hood], edge=.005, rounds=1)
            # Its stop: a small bud.
            lathe("stone_cut", [(0, -.052), (.012, -.046), (.026, -.026), (.030, -.006), (.024, .008), (.034, .012), (.034, .020), (0, .020)], (s * (wide / 2 + BANDS + .014), -.150, spring - .018), sides=12)


def jamb(x, s, spring):
    """Stones beside an opening and the slim shaft in front of them, with foot and capital."""
    n = 5
    each = (spring - SILL) / n
    for i in range(n):
        w = .200 if i % 2 else .285
        box("stone_cut", (w, .230, each - .004), (x + s * w / 2, -.005, SILL + each * (i + .5)), edge=.007, rounds=1)
    h = spring - SILL
    line = [(0, 0), (.070, 0), (.070, .045), (.060, .055), (.066, .070), (.066, .082), (.050, .098), (.052, .108), (.043, .118), (.043, h - .172), (.052, h - .168), (.052, h - .154), (.043, h - .150),
            (.046, h - .115), (.056, h - .078), (.072, h - .052), (.078, h - .044), (.078, h - .002), (0, h - .002)]
    lathe("stone_cut", line, (x + s * .074, -.118, SILL), sides=18)


def tracery(x, wide, spring):
    """Two lights and a rose of twelve petals, cut from slabs of stone; lead lights behind them."""
    low, high = SILL + .075, tip(wide, spring)
    sill = [(-.150, SILL + .001), (.10, SILL + .001), (.10, low + .010), (-.02, low + .010), (-.150, SILL + .030)]
    plate("stone_cut", sill, wide - .004, (x, 0, 0), SIDE, edge=.005, rounds=1, grain=2)
    post = .058                          # stone between the two lights and beside them
    light = wide / 2 - post * 1.5
    start, up, big = spring - .125, spring + .745, .345
    arch = pointed(light, start, 12)
    holes, lights = [], []
    for s in (-1, 1):
        q = s * (post + light) / 2
        shape = flat([(q + p, z) for p, z in [(-light / 2, low + .045)] + arch + [(light / 2, low + .045)]])
        holes.append(shape)
        lights.append(shape[::-1])
    petals = []
    r0, r1, w = .118, big - .026, .098
    bud = pointed(w, 0, 6)
    top = tip(w, 0)
    for i in range(12):
        t = pi / 2 + i * pi / 6
        shape = [(r0, -w * .20)] + [(r1 - top + z, p) for p, z in bud] + [(r0, w * .20)]
        petals.append([(p * math.cos(t) - q * math.sin(t), up + p * math.sin(t) + q * math.cos(t)) for p, q in shape])
    outline = flat([(-wide / 2 - .02, low)] + outward(pointed(wide, spring, 18), .02) + [(wide / 2 + .02, low)])
    with placed((x, 0, 0)):
        plate("stone_cut", outline, .096, (0, .018, 0), FRONT, holes=holes + petals, edge=.010, rounds=2)
        for s in (-1, 1):                # rolls round the lights, a shaft on the mullion, a ring round the rose
            q = s * (post + light) / 2
            line = [(-light / 2 - .013, low + .02)] + outward(arch, .013) + [(light / 2 + .013, low + .02)]
            sweep("stone_cut", [(q + p, -.032, z) for p, z in line], .010, round_=0)
        lathe("stone_cut", [(0, 0), (.030, 0), (.030, .030), (.024, .040), (.018, .050), (.018, start - low - .055), (.026, start - low - .050), (.020, start - low - .040), (.030, start - low), (.030, start - low + .012), (0, start - low + .012)], (0, -.036, low + .004), sides=14)
        lathe("stone_cut", [(big - .012, 0), (big - .012, .006), (big - .002, .015), (big + .010, .015), (big + .018, .006), (big + .018, 0)], (0, -.028, up), towards((0, -1, 0)), sides=48)
        lathe("stone_cut", [(.098, 0), (.098, .008), (.088, .016), (0, .016)], (0, -.028, up), towards((0, -1, 0)), sides=32)
        gear("bronze", 16, .0088, .012, (0, -.050, up), FRONT, spokes=6, bore=.012, hub=.024, rim=.012)
        y = .040
        for shape in lights:
            lead(shape, light, low + .045, y)
        for shape in petals:             # one pane to a petal
            m = V((sum(p for p, _ in shape) / len(shape), sum(z for _, z in shape) / len(shape)))
            pane([(p + (p - m.x) * .06, z + (z - m.y) * .06) for p, z in shape][::-1], y, .015)
        # Saddle bars carry the lead; they are let into the stone.
        for s in (-1, 1):
            q = s * (post + light) / 2
            for z in (low + .045 + .29, low + .045 + .60, start + .06):
                box("iron_forged", (light + .02, .010, .018), (q, y - .014, z), edge=.002, rounds=1)


def pane(shape, y, tilt=.022):
    """A pane, never quite in line with its neighbours. The kit has no glass yet: polished steel and brass stand for it."""
    mx, mz = sum(p[0] for p in shape) / len(shape), sum(p[1] for p in shape) / len(shape)
    name = "brass" if dice().random() < .80 else "steel"
    plate(name, [(p - mx, z - mz) for p, z in shape], .003, (mx, y, mz), FRONT @ turned(dice().uniform(-tilt, tilt), dice().uniform(-tilt, tilt)), edge=0)


def lead(full, wide, low, y):
    """Lozenges set in lead, cut to the light's outline (turning left)."""
    middle = sum(p[0] for p in full[:1] + full[-1:]) / 2
    dx = wide / 6
    dz = dx * 1.5
    top = max(z for _, z in full)
    for i in range(-3, 4):
        for k in range(int((top - low) / dz) + 2):
            if (i + k) % 2:
                continue
            px, pz = middle + i * dx, low + k * dz
            shape = clipped([(px - dx, pz), (px, pz - dz), (px + dx, pz), (px, pz + dz)], full)
            if shape and area(shape) > 1.5e-4:
                pane(shape, y)
    came = [(-.0045, -.004), (-.002, -.0058), (.002, -.0058), (.0045, -.004), (.0045, .004), (-.0045, .004)]
    for d in (-1, 1):
        for k in range(-8, 24, 2):
            z0 = low + k * dz
            a, b = V((middle - wide, z0 - d * wide * dz / dx)), V((middle + wide, z0 + d * wide * dz / dx))
            inside = [t / 300 for t in range(301) if within(a.lerp(b, t / 300), full)]
            if len(inside) > 5:
                a, b = a.lerp(b, inside[0]), a.lerp(b, inside[-1])
                sweep("iron_cast", [(a.x, y, a.y), (b.x, y, b.y)], came)


def within(p, shape):
    return all((b[0] - a[0]) * (p[1] - a[1]) - (b[1] - a[1]) * (p[0] - a[0]) >= 0 for a, b in zip(shape, shape[1:] + shape[:1]))


def make(window=True):
    fields = FIELDS[window]
    frame()
    foot()

    def spans(z):
        cuts = sorted((x - reach(z, w, s, .13), x + reach(z, w, s, .13)) for x, w, s in fields if reach(z, w, s, .13) > 0)
        ends = [-IN] + [q for c in cuts for q in c] + [IN]
        return list(zip(ends[::2], ends[1::2]))
    brickwork(-IN, IN, SILL, COURSE, FACE, .090, spans)
    holes = [flat([(x - w / 2 - .06, SILL + .01)] + [(x + p, z) for p, z in outward(pointed(w, s, 16), .06)] + [(x + w / 2 + .06, SILL + .01)]) for x, w, s in fields]
    slab = [(-IN, SILL), (IN, SILL), (IN, COURSE), (-IN, COURSE)]
    plate("lime", slab, .080, (0, FACE + .009 + .040, 0), FRONT, holes=holes, edge=0)       # mortar, a little behind the bricks
    plate("lime", slab, .080, (0, .061, 0), FRONT, holes=holes if window else (), edge=0)       # plaster inside
    for x, w, s in fields:
        for side_ in (-1, 1):
            jamb(x + side_ * w / 2, side_, s)
        orders(x, w, s)
        if window:
            tracery(x, w, s)
        else:
            top = tip(w, s)
            brickwork(x - w / 2 - .02, x + w / 2 + .02, SILL, top + .03, -.010, .060, lambda z: [(x - reach(z, w, s, .03), x + reach(z, w, s, .03))])
            back = flat([(x - w / 2 - .055, SILL)] + [(x + p, z) for p, z in outward(pointed(w, s, 16), .055)] + [(x + w / 2 + .055, SILL)])
            plate("lime", back, .030, (0, .014, 0), FRONT, edge=0)
