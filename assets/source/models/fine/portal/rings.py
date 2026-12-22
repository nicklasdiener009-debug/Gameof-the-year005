"""The three rings of blue enamel with gold stars and their trunnions. They are built shut; "open" turns each back about
its own axis into the plane of the stone ring."""
from portal.common import *
from kit import *

# name, inner radius, outer radius, half depth, angle of the axis from east, turned by so much when shut (degrees), stars
RINGS = [("great", 5.12, 5.36, .14, pi / 2, 30.0, 36), ("middle", 2.90, 3.14, .12, pi / 6, 70.0, 24), ("small", 2.22, 2.44, .11, 5 * pi / 6, -80.0, 18)]


def enamel_ring(r0, r1, deep, stars):
    """A flat hoop in the plane y = 0 round the origin."""
    mid = (r0 + r1) / 2
    c = .03
    section = [(r0, -deep + c), (r0 + c, -deep), (r1 - c, -deep), (r1, -deep + c), (r1, deep - c), (r1 - c, deep), (r0 + c, deep), (r0, deep - c), (r0, -deep + c)]
    lathe("enamel_blue", section, turn=X90, sides=128)
    for r in (r0 + .012, r1 - .012):
        for y in (-deep, deep):
            sweep("gold", circle_path(r, y, 128, 0), .022, closed=True, round_=1)
    wide = (r1 - r0) / 2
    for i in range(stars):
        a = 2 * pi * (i + .5) / stars
        big = i % 3 == 0
        for face in (-1, 1):
            plate("gold", [(mid * math.cos(a) + p, mid * math.sin(a) + q) for p, q in star(wide * (.82 if big else .46), .32, 8 if big else 4, a)], .016, (0, face * (deep + .008), 0), X90, edge=0)
            if not big:
                for off in (-.3, .3):
                    b = a + off * pi / stars * 2
                    lathe("gold", [(.022, 0), (0, .016)], (mid * math.cos(b), face * deep, mid * math.sin(b)), towards((0, face, 0)), 6)


def trunnion(r, out, axis):
    """Pin from the ring's rim to the stone, with collars; drawn along +x from the middle, then turned."""
    with placed((0, 0, CZ), turned(0, -axis, 0)):
        long = IN + .1 - r
        rod("gold", (r - .06, 0, 0), (IN + .08, 0, 0), .065, sides=16)
        if long > 1:                    # a long pin is stiffened like the hand of a clock
            f = r + long * .55
            lathe("gold", [(.065, 0), (.11, long * .16), (.065, long * .45)], (r + .05, 0, 0), Y90, 16)
            sweep("gold", [(f + .24 * math.cos(q), 0, .24 * math.sin(q)) for q in (2 * pi * i / 24 for i in range(24))], .032, closed=True, round_=1)
            lathe("heart", [(0, -.08), (.075, 0), (0, .08)], (f, 0, 0), sides=10)
        for x, w in ((r + .02, .16), (IN - .12, .2)):
            tube("bronze", (x, 0, 0), (x + .07, 0, 0), w * .75, .06, sides=20)


def make():
    for name, r0, r1, deep, axis, shut, stars in RINGS:
        turn = turned(0, -axis, 0)          # local x lies along the axis
        with moving(f"ring_{name}", (0, 0, CZ), turn, motion="open", axis="x", amplitude=-shut):
            with placed((0, 0, 0), turned(math.radians(shut), 0, 0) @ turn.inverted()):
                enamel_ring(r0, r1, deep, stars)
                for end in (axis, axis + pi):       # the bosses that take the pins
                    with placed((0, 0, 0), turned(0, -end, 0)):
                        tube("gold", (r1 - .05, 0, 0), (r1 + .12, 0, 0), .15, .07, sides=20)
        for end in (axis, axis + pi):
            trunnion(r1, IN, end)
    mark("gate_1", (0, 0, 4.0))
    light()
