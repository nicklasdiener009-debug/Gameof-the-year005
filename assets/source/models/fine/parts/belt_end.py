"""End of a belt: it joins the metre pieces at y 0 and goes round a drum at y `long`. Its nose reaches y long + 0.155.

The same piece starts a belt when it is turned half round; make(start=True) then hands the two slats at the top and the
bottom of the drum to the other run, so that no slat jumps when the program steps back.

Moving: _top and _back as in belt_straight.py. _turn carries the slats round the drum: it turns by run / radius and
looks the same after an eighth of a turn. _drum turns by run / radius for ever.
`long` is 0.45 + n * 0.10.
"""
from parts.belt_straight import *


def around(y, angle):
    """Place of a slat on the drum: angle 0 on top, a quarter at the nose."""
    return at((0, y, AXLE), turned(-angle)) @ at((0, 0, R))


def drum():
    """Two oak wheels with iron tyres on a forged axle, eight staves between them: one for each slat."""
    r = R - .0100
    rod("iron_forged", (-.398, 0, 0), (.398, 0, 0), .0155, 12, edge=.002, rounds=1)
    for s in (-1, 1):
        lathe("oak_dark", [(0, -.046), (.040, -.046), (.044, -.034), (r - .022, -.034), (r - .014, -.042), (r - .003, -.042), (r - .003, .042), (r - .014, .042), (r - .022, .034), (.044, .034), (.040, .046), (0, .046)], (s * STRAP, 0, 0), Y90, sides=20)
        for q in (-.036, .036):
            tube("iron_forged", (s * STRAP + q - .008, 0, 0), (s * STRAP + q + .008, 0, 0), r, r - .006, 20, edge=0)
    for i in range(8):
        a = 2 * pi * (i + .5) / 8
        rod("iron_forged", (-STRAP + .03, .085 * math.sin(a), .085 * math.cos(a)), (STRAP - .03, .085 * math.sin(a), .085 * math.cos(a)), .009, 6, edge=0)


def cheek(s, long):
    """Oak cheek that ends in a pointed nose, bound with iron."""
    nose = [(long + y, z) for z, y in pointed(2 * TALL, 0, 8, .80)]
    x = s * (IN + OUT) / 2
    finer(plate("oak", flat([(0, -TALL)] + nose + [(0, TALL)]), OUT - IN, (x, 0, AXLE), SIDE, edge=.0035, rounds=1, grain=0), 1.5)
    line = [(long - .085, -TALL - .0022)] + outward(nose, .0022) + [(long - .085, TALL + .0022)]
    sweep("iron_forged", [(x, y, AXLE + z) for y, z in line], rect(OUT - IN + .001, .0050), edge=0)
    for t in (-1, 1):
        nail((x, long - .066, AXLE + t * (TALL + .0045)), (0, 0, t), .013)


def bearing(s, long):
    """Forged plate with four drawn points, a bronze bush in it, a wedge that keeps the axle in place."""
    star = []
    for i in range(4):
        a = pi / 2 * i
        for d, q in ((-.36, .040), (-.11, .058), (0, .076), (.11, .058), (.36, .040)):
            star.append((q * math.cos(a + d), q * math.sin(a + d)))
    plate("iron_forged", star, .006, (s * (OUT + .003), long, AXLE), SIDE, edge=.0015, rounds=1)
    for i in range(4):
        a = pi / 2 * i
        nail((s * (OUT + .006), long + .056 * math.cos(a), AXLE + .056 * math.sin(a)), (s, 0, 0), .011)
    lathe("bronze", [(.0158, .012), (.024, .012), (.029, .008), (.029, .004)], (s * OUT, long, AXLE), towards((s, 0, 0)), sides=16)


def make(name="belt_end", surface="iron_forged", long=.45, start=False):
    count = round((long - .05) / PITCH)          # slats between the joint and the drum
    top = [PITCH * (i + .5) for i in range(count + (1 if start else 0))]
    back = [PITCH * (i + .5) for i in range(count + (0 if start else 1))]
    ways = (-1, 1) if start else (1, -1)
    with moving(f"{name}_top", slide="y", way=ways[0], pitch=PITCH):
        slats([over(y) for y in top], surface)
        straps(0, long if start else long - PITCH, TOP - THICK - .007)
    with moving(f"{name}_back", slide="y", way=ways[1], pitch=PITCH):
        slats([under(y) for y in back], surface, seen=False)
        straps(0, long - PITCH if start else long, AXLE - R)
    # Straps round the drum don't move: leather looks the same everywhere. They lie a hair lower than the moving ones.
    q = R - .0044
    bend = [(long - PITCH - .004, q)] + [(long + q * math.sin(t), q * math.cos(t)) for t in (pi * i / 14 for i in range(15))] + [(long - PITCH - .004, -q)]
    for s in (-1, 1):
        sweep("leather", [(s * STRAP, y, AXLE + z) for y, z in bend], rect(STRAP_WIDE - .001, .006))
    with moving(f"{name}_turn", (0, long, AXLE), spin="x", way=-ways[0], radius=round(R, 4), pitch=PITCH):
        with placed((0, -long, -AXLE)):
            slats([around(long, pi / 4 * (i + (1 if start else 0))) for i in range(4)], surface)
    with moving(f"{name}_drum", (0, long, AXLE), spin="x", way=-ways[0], radius=round(R, 4)):
        drum()
    for s in (-1, 1):
        cheek(s, long)
        bearing(s, long)
        # Outside its last post the guard rail is twisted by a quarter and rolled into a scroll.
        x, last, bar = s * (OUT - .0045), long - .095, long + .055
        timber("iron_forged", (x, 0, RAIL), (x, last, RAIL), .009, .024, 0, edge=.002)
        roll = [V((x, last + (bar - .03 - last) * i / 6, RAIL)) for i in range(7)] + scroll((x, bar, RAIL), (0, 1, 0), (0, 0, -1), .034, 1.30, 16, .36)
        flat_ = 6 / (len(roll) - 1)
        drawn("iron_forged", roll, rect(.024, .009), lambda t: 1.0 - .42 * max(0, t - flat_), lambda t: pi / 2 * max(0, 1 - t / flat_))
    posts = [long - .095 - .5 * i for i in range(int((long - .15) / .5) + 1)]
    for y in posts:
        guard_post(y)
    fish(0, 1)
    for i in range(int(long / .5 + .1) + 1):
        y = .25 + .5 * i
        if y < long - R - .04:
            upper_roller(y)
    y = .5
    while y < long - .10:
        lower_roller(y)
        y += 1
