"""Where copper pipes branch: a round vessel with one opening on each side, 2 x 2 m, the middle of the pipes at height 1.0.

Every opening may take in or give out, so all four sides are the same and nothing points anywhere. The vessel is beaten from
three sheets: a belt with the four necks and four round windows, a cover above and a bowl below, screwed together over leather
rings. Its lower hoop rests on four forged legs with pointed arches between them. The ends are those of pipe_1.

It is drawn sparingly, as many of it may stand in one yard: rings round one middle have the same number of sides, so that
their edges meet, and faces that nobody can see, below hoops and rings, are left out.
"""
from hearth.drive import bent
from parts import pipe_1
from parts.pipe_1 import ROUND, WALL
from parts.shared import *

HIGH, BALL, PIPE = 1.0, .580, pipe_1.R      # middle of the pipes, outside of the vessel, outside of a pipe
SEAM = .388                                 # how far above and below the middle the sheets meet
NECK, EYE, FRAME = .236, .140, .178         # radius of a neck at the vessel, of a window, of the window's frame
STONE = .115                                # top of the stone foot
END = 1.0 - .5                              # from the end of pipe_1 to ours
AROUND, THIN = 24, 18                       # sides of the vessel, sides of the pipes


def make():
    foot()
    legs()
    with placed((0, 0, HIGH)):
        vessel()
        for k in range(4):
            with placed(turn=turned(0, 0, pi / 2 * k)):
                branch()
                window()


def ball(lat, a=0.0, r=BALL):
    """A point on the vessel: height and direction as angles."""
    return V((r * math.cos(lat) * math.cos(a), r * math.cos(lat) * math.sin(a), r * math.sin(lat)))


def arc(a, b, r=BALL, steps=16):
    return [(r * math.cos(t), r * math.sin(t)) for t in (a + (b - a) * i / steps for i in range(steps + 1))]


def vessel():
    top = math.asin((SEAM - .008) / BALL)
    belt = lathe("copper_old", arc(-top, top, steps=6) + arc(top, -top, BALL - WALL, 3) + [arc(-top, top)[0]], sides=AROUND)
    # openings for the windows and the necks, their rims are hidden
    tools = [rod("copper_old", ball(0, pi / 4 + pi / 2 * k, .3), ball(0, pi / 4 + pi / 2 * k, .8), EYE + .008, 12, edge=0) for k in range(4)]
    cut(belt, *tools, *(rod("copper_old", ball(0, a, -.8), ball(0, a, .8), PIPE + .006, 12, edge=0) for a in (0, pi / 2)))
    low = math.asin((SEAM + .010) / BALL)
    for s in (-1, 1):
        with placed(turn=turned(pi, 0, 0) if s < 0 else None):
            lathe("copper_old", arc(low, pi / 2 - .10, steps=4), sides=AROUND)
            lathe("copper_old", [(.425, SEAM - .013), (.468, SEAM - .012), (.468, SEAM - .003)], sides=AROUND)
            lathe("leather", [(.464, SEAM - .003), (.464, SEAM + .004)], sides=AROUND)
            lathe("iron_forged", [(.462, SEAM + .004), (.472, SEAM + .004), (.472, SEAM + .018), (.405, SEAM + .020)], sides=AROUND)
            count = 16 if s > 0 else 8                      # the lower hoop also lies on the stand
            for k in range(count):
                a = 2 * pi / count * (k + .5)
                box("iron_forged", (.028, .028, .020), (.442 * math.cos(a), .442 * math.sin(a), SEAM + .026), turned(0, 0, a + dice().uniform(-.4, .4)), edge=0)
            # forged straps from the hoop to a cap
            for k in range(4):
                strap(pi / 4 + pi / 2 * k, low + .025, 1.40, (.96, 1.22), 5)
            lathe("iron_forged", [(.112, BALL * math.cos(.19) - .004), (.108, BALL * math.cos(.19) + .008), (.050, BALL + .012), (0, BALL + .016)], sides=16)
    with placed((0, 0, BALL)):              # a cock lets the air out, its handle has four arms like the vessel
        lathe("bronze", [(.044, .014), (.044, .024), (.024, .034), (.018, .052), (.030, .064), (.034, .080), (.030, .096), (.017, .106), (.015, .124), (.022, .130), (.022, .142), (.012, .152), (0, .154)], sides=10)
        for k in range(2):
            line = [(-.082, .136), (-.074, .142), (-.050, .137), (0, .134), (.050, .137), (.074, .142), (.082, .136)]
            sweep("bronze", [(x * math.cos(a), x * math.sin(a), z) for x, z in line for a in (pi / 4 + pi / 2 * k,)], rect(.015, .010), edge=.002)
    # and a plug below lets the vessel run empty
    lathe("bronze", [(0, -BALL - .062), (.014, -BALL - .062), (.018, -BALL - .056), (.018, -BALL - .040), (.032, -BALL - .036), (.032, -BALL - .012)], sides=20)


def strap(a, low, high, rivets, steps, wide=.036):
    sweep("iron_forged", [ball(low + (high - low) * i / steps, a, BALL + .0045) for i in range(steps + 1)], rect(wide, .009))
    for lat in rivets:
        rivet(ball(lat, a, BALL + .008), towards(ball(lat, a)), .010, "bronze")


def branch():
    """One neck with its pipe, along +y. Its end is that of pipe_1: collar, leather, lug and wedge."""
    lathe("copper_old", [(NECK, .526), (.212, .592), (PIPE, .645), (PIPE, END + .413), (PIPE + .008, END + .430), (PIPE, .9995), (PIPE - WALL, .9995), (PIPE - WALL, .520)], turn=ROUND, sides=THIN)
    lathe("bronze", [(PIPE - .001, .636), (PIPE + .013, .658), (PIPE - .001, .680)], turn=ROUND, sides=THIN)
    # a ring of flat iron holds the neck to the vessel
    spot = lambda t, r: (r * math.sin(t), r * math.cos(t))
    a, b = math.asin(.226 / BALL), math.asin(.268 / BALL)
    lathe("iron_forged", [spot(b, BALL - .006), spot(b, BALL + .009), spot(a, BALL + .010)], turn=ROUND, sides=THIN)
    for k in range(8):
        t, q = a * .45 + b * .55, 2 * pi * (k + .5) / 8
        way = V((math.sin(t) * math.cos(q), math.cos(t), math.sin(t) * math.sin(q)))
        rivet(way * (BALL + .0085), towards(way), .011, "bronze")
    lathe("iron_forged", [(PIPE, END + .455), (PIPE + .028, END + .456), (PIPE + .028, END + .4955), (PIPE, END + .4965)], turn=ROUND, sides=THIN)
    lathe("leather", [(PIPE + .023, END + .4960), (PIPE, 1.0)], turn=ROUND, sides=THIN)
    lug = [(-.030, PIPE + .020), (.030, PIPE + .020), (.026, PIPE + .050), (.012, PIPE + .066), (-.012, PIPE + .066), (-.026, PIPE + .050)]
    plate("iron_forged", lug, .014, (0, END + .482, 0), FRONT, edge=0)
    box("bronze", (.0155, .046, .0195), (0, END + .477, PIPE + .043), edge=0)       # its wedge
    box("copper_old", (.030, .225, .008), (0, .795, -PIPE - .002), edge=0)          # the seam of the sheet, folded over


def window():
    """A round window in the corner between two necks, in which the liquid is seen."""
    way = ball(0, pi / 4)
    with placed(turn=towards(way)):                                                 # its x runs level, its y up
        deep = lambda r, off=0.0: math.sqrt((BALL + off) ** 2 - r * r)
        rings = [[(r * math.cos(t), r * math.sin(t), deep(r, -.016)) for t in (2 * pi * i / 24 for i in range(24))] for r in (.156, .105, .053)]
        points = [p for ring in rings for p in ring] + [(0, 0, deep(0, -.016))]
        faces = [(k * 24 + i, k * 24 + (i + 1) % 24, k * 24 + 24 + (i + 1) % 24, k * 24 + 24 + i) for k in range(2) for i in range(24)] + [(48 + i, 48 + (i + 1) % 24, 72) for i in range(24)]
        finish(raw(points, faces), "liquid", edge=0, grain=0)
        lathe("bronze", [(FRAME, deep(FRAME) - .006), (FRAME - .003, deep(FRAME) + .012), (EYE + .004, deep(EYE) + .012), (EYE - .002, deep(EYE) - .012)], sides=20)
        for k in range(8):
            t = pi / 4 * (k + .5)
            spot = V((.160 * math.cos(t), .160 * math.sin(t), deep(.160)))
            rivet(spot * ((BALL + .0105) / BALL), towards(spot), .0095)
        for x in (-.066, 0, .066):                                                  # three staples guard it, as on a pipe
            high = math.sqrt((EYE + .015) ** 2 - x * x)
            sweep("iron_forged", [(x, y, math.sqrt((BALL + .019) ** 2 - x * x - y * y)) for y in (high * (2 * i / 3 - 1) for i in range(4))], rect(.012, .008))
    edge, top = math.asin((FRAME - .004) / BALL), math.asin((SEAM - .020) / BALL)
    for s in (-1, 1):
        strap(pi / 4, s * edge, s * top, (s * (edge + .085), s * (top - .085)), 3)


def legs():
    """Four legs of flat iron with a ring round them; the arches between them carry the hoop in the middle of each side."""
    top = HIGH - SEAM - .019
    for k in range(4):
        with placed(turn=turned(0, 0, pi / 2 * k + pi / 4)):
            line = [(.446, top - .004), (.446, top - .090), (.352, .345), (.352, .270), (.462, STONE + .006)]
            sweep("iron_forged", bent([(x, 0, z) for x, z in line], .08, 3), rect(.034, .020))
            box("iron_forged", (.050, .058, .010), (.446, 0, top - .004), edge=0)
            box("iron_forged", (.084, .066, .010), (.462, 0, STONE + .005), edge=0)
            for t in (-1, 1):
                nail((.478, t * .021, STONE + .010), (0, 0, 1), .014)
            rivet((.366, 0, .302), towards((1, 0, 0)), .010, "bronze")
        for t in (-1, 1):                   # half a pointed arch, from the leg to the middle of a side
            line, bow = [], math.radians(66)
            for i in range(6):
                f = bow * i / 5
                share = (1 - math.cos(f)) / (1 - math.cos(bow))
                a, r = pi / 2 * k + t * (pi / 4 * (1 - share) + .012 * share), .354 + .092 * share
                line.append((r * math.cos(a), r * math.sin(a), .315 + (top - .012 - .315) * math.sin(f) / math.sin(bow)))
            sweep("iron_forged", line, rect(.018, .012))
        with placed(turn=turned(0, 0, pi / 2 * k)):         # where two halves meet: a small keystone under the hoop
            box("iron_forged", (.040, .046, .018), (.446, 0, top - .009), edge=0)
    lathe("iron_forged", [(.328, .288), (.342, .288), (.342, .316), (.328, .316), (.328, .288)], sides=AROUND)


def foot():
    """A low round of cut stone: eight wedges and a middle."""
    inner, r = .200, .600
    for k in range(8):
        a, b = pi / 4 * k, pi / 4 * (k + 1)
        ring = lambda q, n: [(q * math.cos(t), q * math.sin(t)) for t in (a + .002 / q + (b - a - .004 / q) * i / n for i in range(n + 1))]
        high = STONE - dice().uniform(0, .003)
        plate("stone_cut", ring(r, 3) + ring(inner, 1)[::-1], high, (0, 0, high / 2), edge=.010, rounds=1)
    plate("stone_cut", circle(inner - .003, 16), STONE, (0, 0, STONE / 2), edge=.008, rounds=1)
