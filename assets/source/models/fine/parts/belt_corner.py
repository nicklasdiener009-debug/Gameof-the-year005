"""Sharp corner of a belt: twelve oak rollers fanned round the inner corner, thin inside and thick outside.

Goods come from the south at (0, -0.5) and leave at (0.5 s, 0), s 1 for the right hand, -1 for the left. On the way they
follow a quarter circle of 0.5 m round the inner corner (0.5 s, -0.5). A roller is a cone whose point lies on the upright
line through that corner, so its upper edge is level and everywhere as fast as the goods: nothing slips. A leather band
below presses on all of them and turns them. The belts before and after stop with their own ends, see belt_end.py.

The two hands are drawn separately, not mirrored, so that their faces look outwards.
"""
from parts.belt_straight import *

COUNT, MIDDLE = 12, .5
LEAN = .056                                  # half the angle of a cone
INNER, OUTER = MIDDLE - OUT, MIDDLE + OUT    # the cheeks, seen from the inner corner
FROM, TO = MIDDLE - IN + .012, MIDDLE + IN - .012
RADIUS = MIDDLE * math.sin(LEAN)             # of a roller where the goods' middle runs
RUN = COUNT * 2                              # steps of a bent bar


class Fan:
    """Places of the corner for one hand: q 0 where goods come in, 1 where they leave."""

    def __init__(self, s):
        self.s = s

    def angle(self, q):
        return pi - q * pi / 2 if self.s > 0 else q * pi / 2

    def out(self, q):
        return V((math.cos(self.angle(q)), math.sin(self.angle(q)), 0))

    def spot(self, r, q, z=0.0):
        return V((MIDDLE * self.s, -MIDDLE, z)) + self.out(q) * r

    def arc(self, r, z, a=0.0, b=1.0, steps=RUN):
        return [self.spot(r, a + (b - a) * i / steps, z) for i in range(steps + 1)]

    def frame(self, q):
        """The straight belt's own directions at this place: y the way of the goods, x to their right."""
        way = Matrix.Rotation(self.angle(q) - (pi if self.s > 0 else 0), 4, "Z")
        return Matrix.Translation(self.spot(MIDDLE, q)) @ way


def roller():
    """Oak cone with an iron tyre at both ends, its axis along z, its point at 0."""
    k = math.tan(LEAN)
    a, b = FROM / math.cos(LEAN), (TO - .004) / math.cos(LEAN)
    lathe("oak", [(0, a), (a * k - .002, a), (a * k, a + .003), (b * k, b - .004), (b * k - .004, b), (0, b)], sides=16)
    for m, w in ((a + .030, .010), (b - .034, .013)):
        lathe("iron_forged", [((m - w) * k - .001, m - w), ((m - w) * k + .0014, m - w + .001), ((m + w) * k + .0014, m + w - .001), ((m + w) * k - .001, m + w)], sides=16)
    m = b - .034
    many(lambda: lathe("iron_forged", [(.0052, 0), (.0030, .0020), (0, .0026)], sides=5),
         [at((m * k * math.cos(t), m * k * math.sin(t), m), towards((math.cos(t), math.sin(t), -k))) @ at((0, 0, .0012)) for t in (pi / 4 * i for i in range(8))])
    rod("iron_forged", (0, 0, a - .030), (0, 0, b + .028), .0075, 8, edge=0)


def make(name, s):
    fan = Fan(s)
    middle, tall = AXLE, 2 * TALL
    for i in range(COUNT):
        q = (i + .5) / COUNT
        axis = fan.out(q) * math.cos(LEAN) + V((0, 0, -math.sin(LEAN)))
        with moving(f"{name}_roller_{i + 1}", (MIDDLE * s, -MIDDLE, TOP), towards(axis), spin="z", way=s, radius=round(RADIUS, 5), eighth=1):
            roller()
        # its two bearings: a bronze eye in a forged seat on each cheek
        for r, w in ((OUTER - (OUT - IN) - .004, -1), (INNER + (OUT - IN) + .003, 1)):
            z = TOP - r * math.tan(LEAN) / 1.0
            lathe("bronze", [(.0078, -.006), (.0150, -.006), (.0165, -.003), (.0165, .003), (.0150, .006), (.0078, .006), (.0078, -.006)] if w < 0 else [(.0078, -.004), (.0118, -.004), (.0118, .004), (.0078, .004), (.0078, -.004)],
                  tuple(fan.spot(r, q, z)), towards(fan.out(q)), sides=12)
    # cheeks bent from oak under steam, bound with iron
    for r in ((INNER + INNER + OUT - IN) / 2, OUTER - (OUT - IN) / 2):
        high = 0 if r > MIDDLE else -.012
        sweep("oak", fan.arc(r, middle + high), rect(OUT - IN, tall), edge=.004)
    for q in (.25, .75):
        for z in (middle,):
            sweep("iron_forged", fan.arc(OUTER + .0025, z, q - .035, q + .035, 3), rect(.005, tall + .010), edge=.0012)
            for t in (-1, 1):
                nail(tuple(fan.spot(OUTER + .005, q, z + t * .070)), fan.out(q), .014)
    # what stands in the inner corner: a turned post that hangs from the cheek, with the guild's wheel on it
    hub = V((MIDDLE * s, -MIDDLE, 0))
    z0, z1 = AXLE - TALL - .040, AXLE + TALL + .012
    lathe("oak_dark", [(0, z0 - .075), (.012, z0 - .072), (.021, z0 - .055), (.016, z0 - .034), (.030, z0 - .026), (.062, z0 - .010), (.070, z0 + .010), (.070, z0 + .030), (.098, z0 + .046), (.098, z1 - .016), (.106, z1 - .010), (.106, z1), (0, z1)], tuple(hub), sides=32, edge=.0015)
    with placed(tuple(hub + V((0, 0, z1)))):
        plate("bronze", [(r * math.cos(b), r * math.sin(b)) for i in range(12) for f, r in ((-.30, .076), (-.17, .092), (.17, .092), (.30, .076)) for b in (2 * pi * (i + f) / 12,)], .010, (0, 0, .005), edge=.0015)
        lathe("iron_forged", [(.050, .010), (.050, .014), (.034, .018), (.020, .020), (.020, .030), (.012, .036), (0, .037)], sides=24)
    # leather band under the rollers, on it two small idlers; flat irons carry hub and cheek
    r = MIDDLE + .13
    sweep("leather", fan.arc(r, TOP - 2 * r * math.tan(LEAN) - .0045), rect(.085, .007), edge=0)
    for q in (.16, .5, .84):
        a, b = fan.spot(.060, q, AXLE - TALL - .004), fan.spot(OUTER - .006, q, AXLE - TALL - .004)
        timber("iron_forged", a, b, .040, .009, 0, edge=.002)
        nail(tuple(fan.spot(OUTER - .030, q, AXLE - TALL - .0085)), (0, 0, -1), .014)
        with placed(tuple(fan.spot(r, q)), turned(0, 0, fan.angle(q))):
            z = TOP - 2 * r * math.tan(LEAN) - .008 - .017
            lathe("oak_dark", [(0, -.046), (.017, -.046), (.017, .046), (0, .046)], (0, 0, z), Y90, sides=10)
            for t in (-1, 1):
                plate("iron_forged", [(-.014, AXLE - TALL - .004), (.014, AXLE - TALL - .004), (.010, z + .010), (0, z + .016), (-.010, z + .010)], .005, (t * .052, 0, 0), SIDE, edge=0)
    # guard rail with its posts, only outside: the hub guides the inner side
    sweep("iron_forged", fan.arc(OUTER - .0045, RAIL), rect(.009, .024), edge=.002)
    for q in (1 / 6, .5, 5 / 6):
        with placed((0, 0, 0), fan.frame(q)):
            guard_post(0, (-s,))
    for q, w in ((0, 1), (1, -1)):
        with placed((0, 0, 0), fan.frame(q)):
            fish(0, w, (-s,))
