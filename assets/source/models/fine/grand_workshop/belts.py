"""The workshop's own light belts: long runs of slats, oak cheeks and a guard rail, few triangles a metre. All slats that
run the same way are one moving node."""
from parts.shared import *

PITCH = .10
HEADING = {"n": 0.0, "e": -pi / 2, "w": pi / 2}


def slat():
    """One oak slat across the belt, its two long edges chamfered."""
    line = [(-.043, 0), (.043, 0), (.043, .016), (.034, .024), (-.034, .024), (-.043, .016)]
    points = [(x, y, z) for x in (-.305, .305) for y, z in line]
    faces = [(5, 4, 3, 2, 1, 0), (6, 7, 8, 9, 10, 11)] + [(i, (i + 1) % 6, (i + 1) % 6 + 6, i + 6) for i in range(6)]
    return finish(raw(points, faces), "oak", None, 0, grain=0)


def slats(way, runs):
    """way: "n", "e" or "w". runs: (x, y of the start, metres)."""
    turn = turned(0, 0, HEADING[way])
    back = turn.inverted()
    with moving(f"belt_top_{way}", turn=turn, slide="y", way=1, pitch=PITCH):
        places = []
        for x, y, long in runs:
            start = back @ V((x, y, 0))
            places += [at((start.x, start.y + PITCH * (i + .5), .976)) for i in range(round(long / PITCH))]
        many(slat, places)
    for x, y, long in runs:
        frame(x, y, long, HEADING[way])


def frame(x, y, long, heading):
    with placed((x, y, 0), turned(0, 0, heading)):
        for s in (-1, 1):
            timber("oak", (s * .355, 0, .935), (s * .355, long, .935), .042, .20, .010, rounds=1)
            timber("iron_forged", (s * .36, 0, 1.082), (s * .36, long, 1.082), .012, .026, 0, edge=.002, rounds=1)
            box("leather", (.07, long, .007), (s * .2, long / 2, .972), edge=0)
        for y_ in (.04, long - .04):
            rod("oak_dark", (-.33, y_, .925), (.33, y_, .925), .046, 8, edge=0)
        count = max(1, math.ceil(long / 1.3))
        for i in range(count):
            p = long * (i + .5) / count
            for s in (-1, 1):
                timber("oak_dark", (s * .36, p, 0), (s * .36, p, .84), .09, .09, .012, rounds=1)
                box("iron_forged", (.014, .03, .06), (s * .375, p, 1.05), edge=0)
            box("oak_dark", (.64, .07, .07), (0, p, .36), edge=.006, rounds=1)
