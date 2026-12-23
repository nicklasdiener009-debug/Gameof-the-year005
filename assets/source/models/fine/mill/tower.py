"""The striking tower: an oak frame on a stone foot with brick between its timbers. The tall arch in the south lets the
helve out; on both sides the frame is open above a low wall, so that one sees the helve turn on its journals. Two long
arms reach out of the frame to carry the upper shaft. Behind the louvres of the upper storey stands the train of the fly."""
from mill.const import *
from mill.light import lighten
from parts import wall
from parts.shared import arch_outline, flat
from workshops.shared import *
from hearth.drive import YZ, box, lathe, nail, plate, rivet, tube
from hearth.frame import end_grain

MIDY = FLY_Y
HALF = {0: (MIDY - PS, PX), 1: (PX, MIDY - PS), 2: (PN - MIDY, PX), 3: (PX, MIDY - PS)}      # from the middle to the wall, half its width
BRICK = -.040                    # face of the bricks, seen from the middle of the posts; the wall looks to -y
IN_ = POST / 2


def side(k):
    """0 south, 1 east, 2 north, 3 west: x runs to the right seen from outside, y inwards, 0 in the plane of the posts."""
    return at((0, MIDY, 0), turned(0, 0, k * pi / 2)) @ at((0, -HALF[k][0], 0))


def bricks(x0, x1, z0, z1, holes=()):
    plate("brick_laid", [(x0, z0), (x1, z0), (x1, z1), (x0, z1)], .110, (0, BRICK + .055, 0), X90, holes=holes, edge=0, grain=1)


def stud(x, z0, z1, w=.110):
    """A lesser upright, flush with the posts."""
    hewn_beam((x, -.0245, z0), (x, -.0245, z1), w, .120, ((.10, z1 - z0 - .10),) if z1 - z0 > .5 else (), .012)
    for z in (z0 + .035, z1 - .035):
        for s in (-1, 1):
            peg((x + s * .022, -.0845, z + s * .012), (0, -1, 0))


def cross(z, x0, x1, high=.140, clear=True):
    a, b = V((x0, -.010, z)), V((x1, -.010, z))
    long = x1 - x0
    hewn_beam(a, b, .150, high, ((.14, long - .14),) if clear else (), .016)


def pegs(x, z):
    """Two pins where a beam is held in a post."""
    for s in (-1, 1):
        for q in (-1, 1):
            peg((s * (x - .030 * (1 + q * .5)), -IN_, z + q * .030), (0, -1, 0))


def lancet(x, low, wide, spring):
    """A small window: stone frame with a sloping sill, lead lights in it."""
    with placed((x, 0, 0)):
        pointed_frame("stone_cut", wide, spring - low, .062, .150, (0, -.004, low), X90, edge=.007, rounds=1)
        plate("stone_cut", [(-.115, 0), (.07, 0), (.07, .062), (-.06, .062), (-.115, .038)], wide + .20, (0, 0, low - .060), wall.SIDE, edge=.004, rounds=1, grain=2)
        shape = [(p, z) for p, z in arch_outline(wide, low, spring)]
        plate("brass", shape, .004, (0, .030, 0), X90, edge=0)
        step = wide / 2
        for i in range(-12, 16):
            for d in (-1, 1):
                a, b = V((-wide / 2, low + i * step)), V((wide / 2, low + (i + 2) * step))
                if d < 0:
                    a, b = V((wide / 2, a.y)), V((-wide / 2, b.y))
                inside = [t / 40 for t in range(41) if wall.within(a.lerp(b, t / 40), shape)]
                if len(inside) > 3:
                    p, q = a.lerp(b, inside[0]), a.lerp(b, inside[-1])
                    beam("iron_cast", (p.x, .024, p.y), (q.x, .024, q.y), .007, .009, edge=0)
        for z in (low + .30 * (spring - low), low + .85 * (spring - low)):
            box("iron_forged", (wide, .010, .014), (0, .014, z), edge=0)


def louvre(x, low, wide, spring):
    """A pointed opening with oak slats, as in a belfry."""
    with placed((x, 0, 0)):
        pointed_frame("oak", wide, spring - low, .055, .135, (0, -.022, low), X90, edge=.006, rounds=1)
        plate("oak", [(-.125, 0), (.05, 0), (.05, .055), (-.09, .055), (-.125, .040)], wide + .16, (0, 0, low - .055), wall.SIDE, edge=.004, rounds=1, grain=2)
        top = tip(wide, spring)
        n = int((top - low - .06) / .085)
        for i in range(n):
            z = low + .05 + .085 * i
            w = 2 * wall.reach(z + .02, wide, spring, .012)
            if w > .10:
                box("oak_dark", (w, .105, .014), (0, -.012, z), turned(.62), edge=.002, grain=0)


def plinth():
    """Two courses of dressed stone, the upper one set back; the gap in the south is the way in."""
    x, y0, y1 = PX + .125, PS - .125, PN + .125
    for low, high, back in ((0, .200, 0), (.204, PLINTH, .018)):
        for k in range(4):
            deep, half = HALF[k]
            out, half = deep + .125 - back, half + .125 - back
            with placed((0, MIDY, 0), turned(0, 0, k * pi / 2)):
                end = half - (.25 if low else 0)                         # courses hold the corners in turn
                a0 = -half + (.25 if not low else 0)
                spans = [(a0, end)] if k else [(a0, -ARCH / 2), (ARCH / 2, end)]
                for a, b in spans:
                    n = max(1, round((b - a) / .52))
                    for i in range(n):
                        p, q = a + (b - a) * i / n, a + (b - a) * (i + 1) / n
                        profile = [(0, low), (0, high)] if not low else [(0, low), (0, high - .035), (.030, high)]
                        outline = [(-out, low), (-out, profile[-2][1] if low else high), (-out + (.030 if low else 0), high), (-out + .25, high), (-out + .25, low)]
                        plate("stone_cut", flat(outline), q - p - .004, ((p + q) / 2, 0, 0), wall.SIDE, edge=.006, rounds=1, grain=2)
    # floor of the tower: flags, a step at the arch
    for i in range(4):
        for j in range(4):
            wx, wy = (2 * PX - .25) / 4, (PN - PS - .25) / 4
            box("stone_cut", (wx - .005, wy - .005, .06), (-PX + .125 + wx * (i + .5), PS + .125 + wy * (j + .5), .028 + dice().uniform(-.002, .002)), edge=.005, grain=0)
    box("stone_cut", (ARCH - .006, .30, .075), (0, PS - .02, .0375), edge=.010, grain=0)


def frame():
    low, top = PLINTH, PLATE - .080
    for x in (-PX, PX):
        for y in (PS, PN):
            box("stone_cut", (.25, .25, .03), (x, y, low + .012), edge=.006)
            clear = ((MID - low - 1.95, MID - low - .30), (MID - low + .22, RAIL - low - .20), (RAIL - low + .20, top - low - .25))
            hewn_beam((x, y, low + .027), (x, y, top), POST, POST, clear, .024,
                      cracks=((0, .2, .4, 2.1, .003), (3, -.25, 1.2, 2.9, .0035), (2, .1, .8, 2.4, .003)))
            for s, t in ((1 if x > 0 else -1, 0), (0, 1 if y > MIDY else -1)):              # shoe with a drawn point
                shape = [(-.088, 0), (.088, 0), (.088, .10), (.040, .125), (0, .215), (-.040, .125), (-.088, .10)]
                with placed((x + s * (IN_ + .003), y + t * (IN_ + .003), low + .03), turned(0, 0, pi / 2 if s else 0) @ X90):
                    plate("iron_forged", shape, .007, edge=.0015)
                for p, z in ((-.055, .055), (.055, .055), (0, .165)):
                    nail((x + s * (IN_ + .0065) + (p if t else 0), y + t * (IN_ + .0065) + (p if s else 0), low + .03 + z), towards((s, t, 0)), .017)
    # plates on top, crossing at the corners, their ends carved
    for x in (-PX, PX):
        carved((x, PS - .13, PLATE), (x, PN + .13, PLATE), .150, .160)
    for y in (PS, PN):
        carved((-PX - .13, y, PLATE), (PX + .13, y, PLATE), .148, .158)
    # the arms: beams of the side walls that run out to the south through the posts
    for x in (-PX, PX):
        carved((x, -.215, MID), (x, PN - IN_ + .01, MID), .130, .140, (True, False))
        brace((x, FACE, 2.05), (0, -1, 0), MID - .070, .5, .105, .080)
        # strap that ties the arm to its post, round the front
        for q in (-1, 1):
            plate("iron_forged", [(-.30, -.022), (.10, -.022), (.135, 0), (.10, .022), (-.30, .022), (-.335, 0)], .007, (x + q * .0685, PS - .20, MID + .02), YZ, edge=.0015)
            for p in (-.29, -.16):
                nail((x + q * .072, PS - .20 + p, MID + .02), towards((q, 0, 0)), .016)


def fields():
    w = PX - IN_
    # south: two studs beside the arch, a rail over it, one behind the axle of the count wheel
    with placed((0, 0, 0), side(0)):
        for s in (-1, 1):
            stud(s * TRAIN_X, PLINTH + .02, RAIL - .070)
            stud(s * TRAIN_X, RAIL + .070, COUNT_Z - .070)
            stud(s * TRAIN_X, COUNT_Z + .070, PLATE - .078)
        cross(RAIL, -w, w)
        cross(COUNT_Z, -w, w)
        pegs(PX, RAIL)
        pegs(PX, COUNT_Z)
        arch = [(-w, PLINTH), (-ARCH / 2 - .12, PLINTH)] + outward(pointed(ARCH, SPRING, 14), .12) + [(ARCH / 2 + .12, PLINTH), (w, PLINTH), (w, RAIL), (-w, RAIL)]
        plate("brick_laid", flat(arch)[::-1], .110, (0, BRICK + .055, 0), X90, edge=0, grain=1)
        bricks(-w, w, RAIL, PLATE)
        before, wall.SILL = wall.SILL, PLINTH + .004
        for s in (-1, 1):
            wall.jamb(s * ARCH / 2, s, SPRING)
        wall.SILL = before
        wall.orders(0, ARCH, SPRING)
    for k in (1, 3):
        half = HALF[k][1] - IN_
        with placed((0, 0, 0), side(k)):
            sill = 1.18
            bricks(-half, half, PLINTH, sill)
            coping = [(-.105, sill), (.085, sill), (.085, sill + .050), (0, sill + .075), (-.075, sill + .050), (-.105, sill + .030)]
            for i in range(3):
                plate("stone_cut", coping, 2 * half / 3 - .004, (-half + 2 * half * (i + .5) / 3, 0, 0), wall.SIDE, edge=.005, rounds=1, grain=2)
            for s in (-1, 1):                    # both halves of the wide pointed arch under the arm
                brace((s * half, 0, 1.70), (-s, 0, 0), MID - .070, .9, .115, .095, 1.46)
            cross(RAIL, -half, half)
            pegs(HALF[k][1], RAIL)
            pegs(HALF[k][1], MID)
            for s in (-1, 1):
                stud(s * .52, MID + .070, RAIL - .070, .10)
            lancets = [(0, MID + .22, .30, MID + .52)]
            bricks(-half, half, MID, RAIL, [arch_outline(q[2] + .05, q[1] - .03, q[3]) for q in lancets])
            for q in lancets:
                lancet(*q)
            belfry(half)
    with placed((0, 0, 0), side(2)):
        cross(MID, -w, w)
        cross(RAIL, -w, w)
        pegs(PX, RAIL)
        pegs(PX, MID)
        wide, spring = .86, 1.52
        for s in (-1, 1):
            stud(s * .72, PLINTH + .02, MID - .070)
        bricks(-w, w, PLINTH, MID, [arch_outline(wide + .10, PLINTH - .02 + .03, spring)])
        pointed_stones("stone_cut", wide, spring, .115, .170, (0, -.012, 0), stones=5, joint=.004, edge=.008)
        for s in (-1, 1):
            for i in range(3):
                z0, each = PLINTH + .004, (spring - PLINTH - .004) / 3
                b = .115 + (.060 if i % 2 == 0 else 0)
                box("stone_cut", (b, .170, each - .004), (s * (wide / 2 + b / 2), -.012, z0 + each * (i + .5)), edge=.007, grain=0)
        door(wide, spring)
        stud(0, MID + .070, RAIL - .070, .10)
        bricks(-w, w, MID, RAIL)
        for s in (-1, 1):                        # curved braces in the field over the door
            brace((s * (PX - IN_), -.022, 3.11), (-s, 0, 0), RAIL - .070, .5, .095, .085, 1.05)
        belfry(w)


def steps():
    for y0, y1, z in ((PN + .125, PN + .345, .235), (PN + .345, PN + .565, .115)):
        for s in (-1, 1):
            box("stone_cut", (.60, y1 - y0 - .003, z), (s * .302, (y0 + y1) / 2, z / 2), edge=.008, grain=0)


def door(wide, spring):
    """Boards on two forged hinges, through which the miller comes at the box of stones."""
    n = 5
    y = .010
    for i in range(n):
        a, b = -wide / 2 + wide * i / n + .002, -wide / 2 + wide * (i + 1) / n - .002
        shape = [(a, PLINTH + .015), (b, PLINTH + .015)] + [(x, wall_top(x, wide, spring)) for x in (b, (a + b) / 2, a)]
        plate("oak", shape, .032, (0, y + .016 + dice().uniform(-.001, .001), 0), X90, edge=.004, grain=1)
    for z in (.72, 1.40):
        line = [(-wide / 2 + .01, z, 0), (0, z, 0), (.20, z, 0)]
        forged([(p, y - .004, q) for p, q, _ in line], (0, 0, 1), lambda t: .046 - .022 * t, .007)
        for s in (-1, 1):
            c = curl((.20, z), 0, .040, .95, s, 14)
            forged([(p, y - .004, q) for p, q in [(.17, z), (.20, z)] + c], (0, 1, 0), .008, thin_end(.011))
        for p in (-.36, -.20, -.04, .12):
            nail((p, y - .0075, z), X90, .017)
    tube("iron_forged", (.31, y - .016, 1.07), (.31, y - .024, 1.07), .042, .032, 20, .001)
    plate("iron_forged", [(-.022, -.06), (0, -.085), (.022, -.06), (.022, .06), (0, .085), (-.022, .06)], .005, (.31, y - .003, 1.10), X90, edge=.001)


def wall_top(x, wide, spring):
    return spring + math.sqrt(max(0, wide * wide - (abs(x) + wide / 2) ** 2)) - .004


def belfry(half):
    """Twin openings with oak slats in the upper storey."""
    low, wide = RAIL + .22, .46
    spring = 4.62
    gap = .32
    bricks(-half, half, RAIL, PLATE, [[(s * gap + p, z) for p, z in arch_outline(wide + .04, low - .03, spring)] for s in (-1, 1)])
    stud(0, RAIL + .070, PLATE - .078, .10)
    for s in (-1, 1):
        louvre(s * gap, low, wide, spring)


def inside():
    """What carries the train behind the louvres."""
    y = 1.55
    for q in (y, 2.45):
        hewn_beam((-PX + .05, q, 4.03), (PX - .05, q, 4.03), .11, .13, (), .012)
    for i in range(9):
        x = -.94 + .235 * i
        if abs(x) > .05:
            box("oak", (.228, 1.15, .028), (x, 2.0, 4.109), edge=.002, grain=1)
    box("oak", (.10, .10, COUNT_Z - 4.123 - .040), (TRAIN_X, y, (4.123 + COUNT_Z - .040) / 2), edge=.004)
    box("oak", (.10, .10, COUNT_Z - 4.123 - .036), (.40, FLY_Y, (4.123 + COUNT_Z - .036) / 2), edge=.004)
    for q in (FLY_Y,):
        hewn_beam((-PX + .05, q + .085, 5.42), (PX - .05, q + .085, 5.42), .09, .11, (), .012)


def things():
    """The key part on the west post of the front, a small lantern on the east one."""
    heart((-PX - IN_, PS, 2.20))


def make():
    plinth()
    steps()
    frame()
    fields()
    inside()
    things()
    lighten()
