"""Belts, the cross belt, the lift with its chute and funnel. Goods: in over z 1.0, out over z 1.0."""
from workshops.shared import *
from parts.shared import many
from crucible.slim import slim

SOOT = []
PITCH = .16
HW = .34


def belt(name, a, b, flights=False, legs=True, cheeks=True):
    """Slat belt from a to b (top face of the slats). The slats move by one pitch and look the same again."""
    a, b = V(a), V(b)
    long = (b - a).length
    y = (b - a).normalized()
    x = y.cross(V((0, 0, 1))).normalized()
    z = x.cross(y)
    turn = Matrix((x, y, z)).transposed().to_4x4()
    n = int(long / PITCH) - 1
    with moving(name, a, turn, slide="y", way=1, pitch=PITCH):
        many(lambda: box("iron_forged", (2 * HW - .08, PITCH - .02, .022), (0, 0, -.011), edge=0), [(0, PITCH * (i + .5), 0) for i in range(n)])
        if flights:
            many(lambda: box("iron_forged", (2 * HW - .12, .022, .11), (0, 0, .05), edge=0), [(0, PITCH * (i + .5), 0) for i in range(0, n, 3)])
    with placed(a, turn):
        for s in (-1, 1):
            if cheeks:
                box("oak", (.055, long, .17), (s * (HW + .005), long / 2, -.075), edge=.006)
                box("iron_forged", (.008, long, .022), (s * (HW + .034), long / 2, -.02), edge=0)
                for i in range(int(long / .6) + 1):
                    rivet((s * (HW + .038), .1 + .6 * i, -.02), towards((s, 0, 0)), .013)
        for q in (.06, long - .09):
            rod("iron_forged", (-HW - .07, q, -.09), (HW + .07, q, -.09), .024, 10, edge=0)
            rod("oak_dark", (-HW + .09, q, -.09), (HW - .09, q, -.09), .062, 14, edge=0)
    if legs:
        k = max(2, int(long / 1.5) + 1)
        for i in range(k):
            p = a + y * (.2 + (long - .4) * i / (k - 1))
            for s in (-1, 1):
                q = p + x * s * (HW + .005)
                beam("oak", (q.x, q.y, .07), (q.x, q.y, p.z - .15), .09, .09, edge=.008)
                box("stone_cut", (.18, .18, .09), (q.x, q.y, .045), edge=.012)
            beam("iron_forged", p + x * -(HW + .02) - V((0, 0, .55)), p + x * (HW + .02) - V((0, 0, .55)), .03, .03, edge=0)


def chute(a, b, wide=.40, deep=.16):
    """Open iron trough from a to b, with straps round it."""
    a, b = V(a), V(b)
    w = wide / 2
    sweep("iron_cast", [a, b], [(-w, deep), (-w, 0), (w, 0), (w, deep), (w - .025, deep), (w - .025, .025), (-w + .025, .025), (-w + .025, deep)], edge=0)
    for i in range(1, 6):
        p = a.lerp(b, i / 6)
        d = (b - a).normalized() * .025
        sweep("iron_forged", [p - d, p + d], [(-w - .012, deep + .012), (-w - .012, -.012), (w + .012, -.012), (w + .012, deep + .012), (w, deep + .012), (w, 0), (-w, 0), (-w, deep + .012)], edge=0)


def make():
    for i, x in enumerate((-3.5, 0.0, 3.5)):
        belt(f"belt_in_{i + 1}", (x, -5.5, 1.0), (x, -4.36, 1.0))
        if i == 2:
            chute((3.5, -4.36, .98), (3.66, -4.08, .92), .46)
            continue
        # pointed guide board that turns the charge onto the cross belt
        forged([(x - .34, -3.99, 1.09), (x - .10, -3.82, 1.09), (x + .26, -3.70, 1.09)], (0, 0, 1), .15, .012)
    belt("cross", (-3.9, -4.0, 1.0), (3.34, -4.0, 1.0))
    # lift in the east
    foot, head = (3.78, -3.85, .80), (3.78, -1.50, 6.40)
    belt("lift", foot, head, flights=True, legs=False)
    chute((3.34, -4.0, .98), (3.38, -3.99, .92), .46)
    for x in (3.30, 4.26):
        for y, z in ((-3.05, 2.45), (-2.10, 4.55)):
            beam("oak", (x, y + .12, 0), (x, y + .12, z), .12, .12, edge=.01)
            box("stone_cut", (.24, .24, .10), (x, y + .12, .05), edge=.012)
        beam("iron_forged", (x, -2.93, .3), (x, -1.98, 3.9), .03, .03, edge=0)
    for y, z in ((-2.93, 2.40), (-1.98, 4.50)):
        beam("oak", (3.24, y, z), (4.32, y, z), .10, .14, edge=.01)
    # hopper under the head turns the charge west into the chute that drops it into the pot
    for y, z, t in ((-1.14, 6.35, .03),):
        box("iron_cast", (.62, t, .62), (3.78, y, z - .05), edge=.006)
    box("iron_cast", (.03, .52, .62), (4.105, -1.40, 6.30), edge=.006)
    chute((3.75, -1.22, 5.90), (.52, -1.14, 5.40), .46)
    lathe("iron_cast", [(.15, 4.97), (.175, 4.97), (.46, 5.42), (.50, 5.57), (.47, 5.57), (.43, 5.44), (.15, 5.01), (.15, 4.97)], (.05, POT, 0), sides=20)
    tube("iron_forged", (.05, POT, 5.39), (.05, POT, 5.45), .475, .43, 20, edge=0)
    # the funnel hangs on two bent bars from the chimney side
    for s in (-1, 1):
        forged([(s * .40, POT + .25, 5.42), (s * .60, -.20, 5.70), (s * .72, .80, 5.20), (s * .58, .92, 3.55)], (1, 0, 0), .060, .035)
    # out: ingots west, slag east
    belt("belt_out_1", (-3.0, -.18, 1.0), (-3.0, 5.43, 1.0))
    belt("belt_out_2", (3.0, -.55, 1.0), (3.0, 5.43, 1.0))
    chute((-2.72, -.53, 1.30), (-3.0, -.14, 1.04), .40, .10)
    chute((.82, POT, 2.02), (2.10, -.92, 1.52), .34)
    chute((2.05, -.93, 1.52), (2.98, -.40, 1.05), .34)
    for p in ((1.25, POT + .02, 1.82), (2.10, -.92, 1.49)):
        beam("iron_forged", (p[0], p[1] - .2, 0), (p[0], p[1] - .2, p[2]), .05, .05, edge=.004)
        beam("iron_forged", (p[0], p[1] - .22, p[2] - .01), (p[0], p[1] + .2, p[2] - .01), .045, .025, edge=0)
    slim()


POT = -1.10
