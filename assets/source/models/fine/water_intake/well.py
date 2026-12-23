"""The paved floor, the well head of 24 carved sides over the spring, the water in it, and a brass staff that shows its height."""
from hearth import drive
from power.common import *
from water_intake import sizes as s

SIDES = 24
box, plate, lathe, tube, nail, bolt, rivet = drive.box, drive.plate, drive.lathe, drive.tube, drive.nail, drive.bolt, drive.rivet


def polar(r, a, z=0.0):
    return V((r * math.cos(a), r * math.sin(a), z))


def block(ring_low, ring_high, surface="stone_cut", edge=.006, **more):
    """A stone between two outlines that turn left, the lower and the upper one."""
    n = len(ring_low)
    faces = [tuple(range(n - 1, -1, -1)), tuple(range(n, 2 * n))] + [(i, (i + 1) % n, (i + 1) % n + n, i + n) for i in range(n)]
    return finish(raw([*ring_low, *ring_high], faces), surface, None, edge, rounds=1, **more)


def paving():
    """Two rings of wedge-shaped slabs. The feet of the arches stand on slabs of their own size."""
    d = random.Random(11)
    for r0, r1, n, off in ((s.WALL - .10, 3.24, 28, 0), (3.24, 4.06, 32, .5)):
        for i in range(n):
            a, b = 2 * pi * (i + off) / n, 2 * pi * (i + 1 + off) / n
            g, top = .0025, s.PAVE - d.uniform(0, .004)
            rim = r1 > 4
            bow = lambda q, z: [polar(q, a + g / q + (b - a - 2 * g / q) * k / 4, z) for k in range(5)]
            line = lambda q0, q1, z: bow(q1, z) + bow(q0, z)[::-1]
            low = line(r0 + g, r1 - g, 0)
            if rim:             # the outer edge is sloped
                block(low, line(r0 + g, r1 - g, .066), edge=0, grain=0)
                block(line(r0 + g, r1 - g, .066), line(r0 + g, r1 - .034, top), edge=.005, grain=0)
            else:
                block(low, line(r0 + g, r1 - g, top), edge=.005, grain=0)


def well_head():
    """Each side is a slab with two sunk lancets between slim corner shafts, under a coping of 24 mitred stones."""
    half = pi / SIDES
    flat_ = s.WALL * math.cos(half)
    side = 2 * s.WALL * math.sin(half)
    z0, z1, z2 = s.PAVE, s.PAVE + .13, s.KERB - .155
    for i in range(SIDES):
        a = 2 * pi * (i + .5) / SIDES
        ring = lambda r_in, r_out, z: [polar(r_in / math.cos(half), a - half + .001, z), polar(r_out / math.cos(half), a - half + .001, z), polar(r_out / math.cos(half), a + half - .001, z), polar(r_in / math.cos(half), a + half - .001, z)]
        block(ring(s.WELL, flat_ + .075, z0), ring(s.WELL, flat_ + .075, z0 + .075), grain=0)
        block(ring(s.WELL, flat_ + .072, z0 + .077), ring(s.WELL, flat_ + .012, z1), grain=0)
        # the slab, its face dressed back behind the tracery
        block(ring(s.WELL, flat_ - .050, z1 + .002), ring(s.WELL, flat_ - .050, z2), grain=0)
        with placed(polar(flat_ - .026, a, z1 + .002), turned(0, 0, a + pi / 2)):
            high, wide = z2 - z1 - .002, side - .004
            holes = []
            for t in (-1, 1):
                w = (wide - .165) / 2
                line = arch_outline(w, .035, high - .045 - (tip(w, 0, .95)), .95, 7)
                holes.append([(x + t * (w / 2 + .022), y) for x, y in line])
            plate("stone_cut", [(-wide / 2, 0), (wide / 2, 0), (wide / 2, high), (-wide / 2, high)], .052, (0, 0, 0), FRONT, holes=holes, edge=.007)
        # coping: a hollow below, a round nose, its top falling to the outside
        rows = [(flat_ + .002, z2 + .002), (flat_ + .020, z2 + .030), (flat_ + .060, z2 + .055), (flat_ + .070, z2 + .070), (flat_ + .070, s.KERB - .040), (flat_ + .052, s.KERB - .012), (flat_ + .015, s.KERB)]
        line = [(s.WELL - .012, z2 + .002)] + rows + [(s.WELL + .010, s.KERB), (s.WELL - .012, s.KERB - .022)]
        n, points = len(line), []
        for t in (-1, 1):
            points += [polar(r / math.cos(half), a + t * (half - .0016 / r), z) for r, z in line]
        finish(raw(points, [tuple(range(n)), tuple(range(2 * n - 1, n - 1, -1))] + [(k, k + n, (k + 1) % n + n, (k + 1) % n) for k in range(n)]), "stone_cut", None, .004, rounds=1, grain=0)
        if i % 2:                                       # a cramp set in lead over every second joint
            cramp(*polar(flat_ - .165, a + half, s.KERB + .0005), turned(0, 0, a + half + pi / 2), .8)
        # corner shaft with a turned foot and head
        at_ = polar(flat_ / math.cos(half) + .006, a + half, 0)
        lathe("stone_cut", [(0, z1), (.044, z1), (.044, z1 + .018), (.036, z1 + .026), (.040, z1 + .036), (.026, z1 + .052), (.024, z1 + .070), (.024, z2 - .075), (.030, z2 - .068), (.024, z2 - .058), (.030, z2 - .035), (.045, z2 - .012), (.045, z2), (0, z2)], at_, sides=12)


def water():
    """The level of the spring, and small rings where it wells up."""
    lathe("liquid", [(0, s.WATER), (.8, s.WATER), (1.5, s.WATER), (s.WELL + .012, s.WATER)][::-1], sides=48)


def staff():
    """A brass staff in the well, on the south-west side: the water stands at one of its marks."""
    a = math.radians(214)
    with placed(polar(s.WELL - .035, a), turned(0, 0, a + pi / 2)):
        plate("brass", [(-.032, .30), (.032, .30), (.032, 1.18), (.044, 1.205), (0, 1.29), (-.044, 1.205), (-.032, 1.18)], .010, (0, .0, 0), FRONT, edge=.0015)
        for k in range(17):
            z = .34 + .05 * k
            long = .046 if k % 5 == 0 else .026
            box("oak_dark", (long, .003, .007), ((long - .056) / 2, .0055, z), edge=0)
        rod("steel", (0, .012, .30), (0, .012, 1.20), .004, 8, 0)
        box("iron_forged", (.050, .17, .014), (0, -.080, s.KERB + .008), edge=.002)
        for y in (-.060, -.125):
            nail((0, y, s.KERB + .015), None, .020)
        with moving("float", (0, .012, s.WATER), bobs="float"):
            lathe("copper", [(.006, -.030), (.030, -.026), (.046, -.010), (.050, .004), (.046, .018), (.030, .032), (.012, .038), (.006, .038), (.006, -.030)], sides=24)
            plate("bronze", [(-.040, -.002), (0, -.010), (.040, -.002), (.040, .006), (0, .016), (-.040, .006)], .004, (0, .008, .060), FRONT, edge=0)
            tube("bronze", (0, 0, .036), (0, 0, .080), .007, .0045, 10, 0)


def make():
    paving()
    well_head()
    water()
    staff()
