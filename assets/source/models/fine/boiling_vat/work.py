"""The goods' ways and what works on them: sloping belts in, rakes in the vats, ladle wheel, chute, belt out."""
from workshops.shared import *
from hearth.drive import YZ
from boiling_vat.const import *
from boiling_vat.slim import slim

WIDE, PITCH = .70, .16


def belt(name, a, b, legs=()):
    """A slat belt from a to b (tops of the slats). The slats run towards b."""
    a, b = V(a), V(b)
    d = b - a
    long = d.length
    turn = d.to_track_quat("Y", "Z").to_matrix().to_4x4()
    with placed(a, turn):
        for s in (-1, 1):
            box("oak_dark", (.07, long, .17), (s * (WIDE / 2 + .035), long / 2, -.06), edge=.008)
            box("iron_forged", (.012, long, .035), (s * (WIDE / 2 + .006), long / 2, .03), edge=.002)
            for y in [.12 + i * .42 for i in range(int((long - .2) / .42) + 1)]:
                rivet((s * (WIDE / 2 + .07), y, -.06), towards((s, 0, 0)), .018)
        for y in (.0, long):
            rod("oak", (-WIDE / 2 + .01, y, -.075), (WIDE / 2 - .01, y, -.075), .062, sides=14)
            rod("iron_forged", (-WIDE / 2 - .11, y, -.075), (WIDE / 2 + .11, y, -.075), .018, sides=8)
        box("leather", (WIDE - .05, long, .012), (0, long / 2, -.145), edge=.002)
    n = int(long / PITCH)
    with moving(name, a, turn, way=1, pitch=PITCH):
        for i in range(n):
            box("oak", (WIDE - .015, PITCH - .02, .028), (0, (i + .5) * PITCH, -.016), edge=.006)
            box("iron_forged", (WIDE - .06, .022, .018), (0, (i + .5) * PITCH + .04, .006), edge=.002)
    for t in legs:
        p = a + d * t
        for s in (-1, 1):
            x = p.x + s * (turn @ V((WIDE / 2 + .035, 0, 0))).x
            y = p.y + s * (turn @ V((WIDE / 2 + .035, 0, 0))).y
            foot_stone(x, y, .14, .17, .17)
            beam("oak_dark", (x, y, .12), (x, y, p.z - .09), .085, edge=.008)


def rake(i):
    y, teeth = VATS[i], CROWN[i]
    with moving(f"rake_{i + 1}", (0, y, 0), spin="z", ratio=-SIDE[i] * 12 / teeth):
        rod("iron_forged", (0, 0, 1.5), (0, 0, ZR - .12), .05, sides=10)
        lathe("iron_forged", [(.05, 2.33), (.13, 2.35), (.14, 2.39), (.14, 2.50), (.10, 2.54), (.05, 2.56)], sides=16)
        for q in range(4):
            with placed(turn=turned(0, 0, pi / 2 * q + .4)):
                forged([(.10, 0, 2.42), (.4, 0, 2.48), (.75, 0, 2.48), (1.06, 0, 2.42)], (0, 1, 0), .05, .035)
                forged([(.05, 0, 2.90), (.16, 0, 2.72), (.42, 0, 2.52), (.72, 0, 2.46)], (0, 1, 0), .022, .016)
                for r, w in ((.52, .26), (.91, .30)):
                    shape = [(-w / 2, -.26), (-w * .3, -.33), (w * .3, -.33), (w / 2, -.26), (w / 2, .42), (-w / 2, .42)]
                    plate("oak", shape, .035, (r, 0, 1.97), X90, edge=.006)
                    for s in (-.3, .3):
                        box("iron_forged", (.028, .055, .34), (r + s * w, 0, 2.34), edge=.003)
                        rivet((r + s * w, -.03, 2.3), towards((0, -1, 0)), .014)


def ladle_wheel():
    with moving("ladle_wheel", (0, WY, WZ), spin="x", ratio=-.25):
        rod("iron_forged", (-.86, 0, 0), (.86, 0, 0), .045, sides=10)
        for s in (-.22, .22):
            with placed((s, 0, 0), YZ):
                tube("oak_dark", (0, 0, -.025), (0, 0, .025), WR + .045, WR - .035, sides=48)
                tube("iron_forged", (0, 0, -.015), (0, 0, .015), WR + .06, WR + .045, sides=48)
                lathe("iron_cast", [(.045, -.05), (.12, -.05), (.13, -.03), (.13, .03), (.12, .05), (.045, .05)], sides=20)
                for k in range(6):
                    a = 2 * pi * k / 6 + pi / 12
                    beam("oak_dark", (.1 * math.cos(a), .1 * math.sin(a), 0), ((WR - .02) * math.cos(a), (WR - .02) * math.sin(a), 0), .05, .035, edge=.006)
                for k in range(LADLES):
                    a = 2 * pi * k / LADLES
                    rivet((WR * math.cos(a), WR * math.sin(a), .028 if s > 0 else -.028), towards((0, 0, 1 if s > 0 else -1)), .03, "bronze")
    for k in range(LADLES):
        a = 2 * pi * k / LADLES
        pin = (0, WY + WR * math.cos(a), WZ + WR * math.sin(a))
        with moving(f"ladle_{k + 1}", pin, ladle=a):
            rod("iron_forged", (-.20, 0, 0), (.20, 0, 0), .014, sides=8)
            for s in (-1, 1):
                forged([(s * .13, 0, .01), (s * .145, 0, -.08), (s * .14, 0, -.14)], (0, 1, 0), .03, .012)
            def sc(line):
                return [(y * 1.1, -.13 + (z + .13) * 1.1) for y, z in line]
            body = [(-.128, -.13), (-.105, -.215), (-.055, -.245), (.055, -.245), (.105, -.215), (.128, -.13)]
            cup = [(-.15, -.13), *body, (.15, -.13), (.125, -.23), (.065, -.27), (-.065, -.27), (-.125, -.23)]
            plate("copper", sc(cup), .34, (0, 0, 0), YZ, edge=.004)
            for s in (-.176, .176):
                plate("copper", sc([(-.15, -.13), (.15, -.13), (.125, -.23), (.065, -.27), (-.065, -.27), (-.125, -.23)]), .014, (s, 0, 0), YZ, edge=.003)
            box("brass", (.38, .024, .024), (0, .163, -.132), edge=.004)
    for s in (-1, 1):                       # A frames that carry the axle
        x = s * .76
        for y in (WY - .75, WY + .75):
            foot_stone(x, y, .2, .2, .2)
            beam("oak_dark", (x, y, .17), (x, WY + (y - WY) * .06, WZ - .08), .11, .10, edge=.01)
        beam("oak_dark", (x, WY - .50, 1.0), (x, WY + .50, 1.0), .08, edge=.008)
        box("iron_cast", (.12, .24, .07), (x, WY, WZ - .085), edge=.008)
        tube("bronze", (x - .05, WY, WZ), (x + .05, WY, WZ), .072, .046, sides=20)
        for y in (-.085, .085):
            bolt((x, WY + y, WZ - .048), None, .024)


def rope_drive():
    """From the main shaft (pulley .11) to the ladle wheel (pulley .44): one turn in four."""
    x = 1.82
    with moving("ladle_pulley", (0, WY, WZ), spin="x", ratio=-.25):
        rod("iron_forged", (.80, 0, 0), (x + .09, 0, 0), .040, sides=10)
        with placed((x, 0, 0), YZ):
            tube("oak", (0, 0, -.045), (0, 0, .045), .44, .37, sides=48)
            for s in (-.05, .05):
                tube("iron_forged", (0, 0, s - .008), (0, 0, s + .008), .475, .41, sides=48)
            for k in range(6):
                a = 2 * pi * k / 6
                beam("oak", (.05 * math.cos(a), .05 * math.sin(a), 0), (.39 * math.cos(a), .39 * math.sin(a), 0), .05, .04, edge=.006)
            lathe("iron_cast", [(.04, -.07), (.09, -.07), (.10, -.05), (.10, .05), (.09, .07), (.04, .07)], sides=16)
    y1, z1, r1, y2, z2, r2 = 0, SHAFT, .11, WY, WZ, .44
    d = math.hypot(y2 - y1, z2 - z1)
    base, open_ = math.atan2(z2 - z1, y2 - y1), math.acos((r1 - r2) / d)
    t, u = base + open_, base - open_
    path = [(x, y1 + r1 * math.cos(a), z1 + r1 * math.sin(a)) for a in (t + (u + 2 * pi - t) * i / 12 for i in range(13))]
    path += [(x, y2 + r2 * math.cos(a), z2 + r2 * math.sin(a)) for a in (u + (t - u) * i / 16 for i in range(17))]
    sweep("rope", path, .024, closed=True, round_=1)
    x0 = 1.50
    foot_stone(x0 + .02, WY, .2, .22, .22)
    beam("oak_dark", (x0 + .02, WY, .18), (x0 + .02, WY, WZ - .08), .13, edge=.012)
    box("iron_cast", (.14, .2, .06), (x0 + .02, WY, WZ - .08), edge=.008)
    tube("bronze", (x0 - .04, WY, WZ), (x0 + .08, WY, WZ), .068, .041, sides=20)


def chute():
    (y0, z0), (y1, z1) = CHUTE
    a, b = V((0, y0, z0)), V((0, y1, z1))
    d = b - a
    with placed(a, d.to_track_quat("Y", "Z").to_matrix().to_4x4()):
        box("copper", (.70, d.length, .025), (0, d.length / 2, -.02), edge=.004)
        for s in (-1, 1):
            box("oak_dark", (.06, d.length + .04, .17), (s * .385, d.length / 2, .03), edge=.008)
            for i in range(5):
                rivet((s * .418, .15 + i * (d.length - .3) / 4, .03), towards((s, 0, 0)), .016)
        box("iron_forged", (.82, .05, .03), (0, .02, -.05), edge=.004)
    for s in (-1, 1):
        for y in (y0 + .22, y1 - .35):
            z = z0 + (z1 - z0) * (y - y0) / (y1 - y0)
            foot_stone(s * .40, y, .14, .16, .16)
            beam("oak_dark", (s * .40, y, .12), (s * .40, y, z - .04), .08, edge=.008)


def make():
    for i, s in enumerate((-1, 1)):
        a, b = (s * IN_A[0], IN_A[1], IN_A[2]), (s * IN_B[0], IN_B[1], IN_B[2])
        belt(f"slats_in_{i + 1}", a, b, (.3, .72))
        belt(f"slats_foot_{i + 1}", (s * 2.5, -7.93, 1.0), a, (.25,))
        for k, p in enumerate(((s * 2.5, -8, 1.0), a, b, (s * .7, -5.6, SURF - .1))):
            mark(f"way_in_{i + 1}_{k + 1}", p)
    belt("slats_out", (0, BELT_OUT, 1.0), (0, 7.93, 1.0), (.22, .75))
    for k, p in enumerate(((0, 5.25, 2.5), (0, CHUTE[0][0], CHUTE[0][1] + .02), (0, CHUTE[1][0], 1.06), (0, 8, 1.0))):
        mark(f"way_out_1_{k + 1}", p)
    for i in range(3):
        rake(i)
    ladle_wheel()
    rope_drive()
    chute()
    slim()
