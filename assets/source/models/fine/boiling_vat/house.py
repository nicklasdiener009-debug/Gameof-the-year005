"""The nave: ten slim posts, tie beams, a slate roof with a louvred lantern, the three copper bells on chains, the pipes."""
import kit
from workshops.shared import *
from parts.shared import many, timber
from boiling_vat.const import *
from boiling_vat.slim import slim

SOOT = [((0, y, 8.6), 1.6, .5) for y in VATS]
PX, PZ = -2.5, 2.5                      # the pipe ports


def frame_():
    for x in (-POST_X, POST_X):
        s = 1 if x > 0 else -1
        for y in POSTS_Y:
            foot_stone(x, y, .42, .36, .36)
            stopped("oak_dark", .22, .22, .40, EAVE - .20, off=.035, stop=.18, place=(x, y, 0))
        timber("oak_dark", (x, -7.95, EAVE - .10), (x, 7.95, EAVE - .10), .20, .20, chamfer=.03)
        for i, y in enumerate(POSTS_Y):
            for d in (-1, 1):
                if 0 <= i + (d > 0) - 1 < len(POSTS_Y) - 1:
                    brace((x, y + d * .11, 4.55), (0, d, 0), EAVE - .20, .75, .09, .07)
            brace((x - s * .11, y, 4.55), (-s, 0, 0), EAVE - .20, .75, .09, .07)
    for y in POSTS_Y:
        timber("oak_dark", (-POST_X - .3, y, EAVE + .10), (POST_X + .3, y, EAVE + .10), .18, .20, chamfer=.028)
        for s in (-1, 1):
            timber("oak_dark", (s * 4.25, y, EAVE + .10), (s * .50, y, TOP - .12), .13, .15, chamfer=.02)
        timber("oak_dark", (-2.3, y, 7.30), (2.3, y, 7.30), .12, .15, chamfer=.02)
        timber("oak_dark", (0, y, 7.37), (0, y, TOP - .2), .14, .14, chamfer=.02) if y in (POSTS_Y[0], POSTS_Y[-1]) else None
        for s in (-1, 1):
            timber("oak_dark", (s * .55, y, TOP - .2), (s * .55, y, TOP + .25), .11, .11)
    for y in (POSTS_Y[0], POSTS_Y[-1]):     # the open gables: curved struts
        for s in (-1, 1):
            forged([(s * x, y, z) for x, z in ((3.0, 5.58), (2.55, 6.35), (1.6, 6.95), (.35, 7.22))], (0, 1, 0), .09, .06, "oak_dark")
    for s in (-1, 1):                       # the beams from which the bells hang
        timber("oak_dark", (s * .92, POSTS_Y[0], 5.67), (s * .92, POSTS_Y[3], 5.67), .14, .16, chamfer=.022)
    for y in (*VATS, 0.0):                  # bearings of the upright shafts
        box("oak", (1.72, .16, .10), (0, y - .13, 5.62), edge=.01)
        box("iron_cast", (.20, .24, .07), (0, y, 5.69), edge=.006)
        tube("bronze", (0, y, 5.64), (0, y, 5.76), .085, .052, sides=16)
        for s in (-1, 1):
            bolt((s * .075, y - .09, 5.725), None, .022)
    for y in (POSTS_Y[1], POSTS_Y[2], -5.2):    # bearings under the ridge
        if y == -5.2:
            timber("oak", (-2.3, y, 7.30), (2.3, y, 7.30), .10, .12)
        for s in (-1, 1):
            forged([(s * .09, y, 7.27), (s * .075, y, ZR - .02)], (0, 1, 0), .06, .018)
        box("iron_cast", (.20, .10, .06), (0, y, ZR - .085), edge=.006)
        tube("bronze", (0, y - .06, ZR), (0, y + .06, ZR), .075, .046, sides=16)
        tube("iron_forged", (0, y - .025, ZR), (0, y + .025, ZR), .092, .074, sides=16)


def slope(s):
    a, b = V((s * 4.30, 0, EAVE + .14)), V((s * .52, 0, TOP))
    up = (b - a).normalized()
    out = V((s * up.z, 0, -s * up.x)).normalized()
    out = out if out.z > 0 else -out
    turn = Matrix((V((0, 1, 0)), up, out)).transposed().to_4x4()
    if turn.determinant() < 0:
        turn = Matrix((V((0, -1, 0)), up, out)).transposed().to_4x4()
    long = (b - a).length
    rows, cols = int(long / .27), 58
    wide = 15.9 / cols
    places = []
    r = random.Random(11 + s)
    for i in range(rows):
        for k in range(cols + (i % 2 == 0)):
            y = -7.95 + wide * (k + (.5 if i % 2 else 0))
            y = min(7.85, max(-7.85, y))
            p = a + up * (.19 + i * long / rows) + out * (.10 + r.uniform(0, .006))
            places.append(Matrix.Translation((p.x, y, p.z)) @ turn @ turned(.055, 0, r.uniform(-.02, .02)))
    w, h = wide / 2 - .005, .20
    many(lambda: box("slate", (2 * w, 2 * h + .06, .014), edge=0), places)
    for y in [-7.9 + i * 1.975 for i in range(9)]:      # rafters' purlins carry the slates
        pass
    for f in (.03, .34, .66, .97):
        p = a + up * (long * f) + out * .045
        timber("oak_dark", (p.x, -7.9, p.z), (p.x, 7.9, p.z), .08, .06, turn=Matrix((out.cross(V((0, 1, 0))), out, V((0, 1, 0)))).transposed().to_4x4())
    for y in (-7.97, 7.97):                  # barge boards
        forged([a + V((0, y, -.02)) + out * .09 + up * (long * i / 2) for i in range(3)], (0, 1, 0), .05, .24, "oak")


def lantern():
    a, b = -6.2, 4.0
    for s in (-1, 1):
        timber("oak", (s * .55, a, TOP + .26), (s * .55, b, TOP + .26), .12, .10)
        timber("oak", (s * .55, a, 9.95), (s * .55, b, 9.95), .12, .10)
        for i in range(9):
            y = a + i * (b - a) / 8
            box("oak", (.11, .11, .62), (s * .55, y, 9.66), edge=.008)
        for z in (9.52, 9.68, 9.84):
            box("oak_dark", (.025, b - a, .15), (s * .57, (a + b) / 2, z), turned(0, s * .75, 0), edge=.003)
    places = []
    for s in (-1, 1):
        for i in range(3):
            for k in range(44):
                places.append(Matrix.Translation((s * (.72 - i * .235), a - .1 + .2375 * (k + .5 * (i % 2)), 10.04 + i * .19 + .002 * (k % 3))) @ turned(0, s * .68, 0))
    many(lambda: box("slate", (.31, .225, .014), edge=0), places)
    timber("oak_dark", (0, a - .15, 10.55), (0, b + .15, 10.55), .12, .10)
    for y in (a, b):
        plate("oak", [(-.55, 0), (.55, 0), (0, .55)], .05, (0, y, 9.98), X90, edge=.008)
        rod("iron_forged", (0, y, 10.55), (0, y, 10.98), .018, sides=8)
        lathe("copper", [(0, 0), (.06, .03), (.07, .07), (.04, .11), (0, .12)], (0, y, 10.68), sides=12)
    mark("smoke_1", (0, -1.0, 10.4))


def bell(y):
    outer = [(1.30, 3.65), (1.32, 3.70), (1.25, 3.76), (1.19, 3.98), (1.02, 4.30), (.72, 4.62), (.42, 4.85), (.27, 5.05), (.22, 5.32)]
    inner = [(r - .03, z) for r, z in outer[::-1]]
    inner[-1] = (1.26, 3.66)
    lathe("copper", outer + inner + [outer[0]], (0, y, 0), sides=36)
    for r, z in ((1.305, 3.70), (1.035, 4.30), (.245, 5.20)):
        lathe("iron_forged", [(r - .012, z - .03), (r + .012, z - .03), (r + .022, z), (r + .012, z + .03), (r - .012, z + .03)], (0, y, 0), sides=36)
    for q in range(12):
        a = 2 * pi * q / 12
        sweep("iron_forged", [(math.cos(a) * (r + .008), y + math.sin(a) * (r + .008), z) for r, z in outer[2:]], .012, round_=0)
        rivet((math.cos(a) * 1.325, y + math.sin(a) * 1.325, 3.70), towards((math.cos(a), math.sin(a), 0)), .024, "bronze")
    for sx in (-1, 1):
        for sy in (-1, 1):
            p = (sx * .92, y + sy * .92, 3.74)
            tube("iron_forged", (p[0], p[1] - .02, p[2] + .02), (p[0], p[1] + .02, p[2] + .02), .045, .028, sides=10)
            links(p[0], p[1], 3.78, 5.59)


def pipes():
    """In at the south port, down beside the belt, along the floor under the shaft, up again at the north port: the
    vats stay free. A riser with a cock feeds each vat from the side."""
    X, LOW, r = -3.35, .30, .08

    def flange(p, axis):
        d = V(axis)
        rod("iron_forged", V(p) - d * .025, V(p) + d * .025, .11, sides=12)

    def knee(p):
        lathe("copper", [(0, -.10), (.07, -.075), (.095, 0), (.07, .075), (0, .10)], p, sides=12)
    for y0, y1 in ((-8.0, -7.84), (7.84, 8.0)):
        rod("copper", (PX, y0, PZ), (PX, y1, PZ), r, sides=12)
        y = y1 if y0 < 0 else y0
        rod("copper", (PX, y, PZ), (X, y, PZ), r, sides=12)
        rod("copper", (X, y, PZ), (X, y, LOW), r, sides=12)
        for p in ((PX, y, PZ), (X, y, PZ), (X, y, LOW)):
            knee(p)
        flange((PX, y0 + (.02 if y0 < 0 else .14), PZ), (0, 1, 0))
        flange((X, y, 1.4), (0, 0, 1))
    rod("copper", (X, -7.84, LOW), (X, 7.84, LOW), r, sides=12)
    for y in (-6.3, -3.9, -2.6, -.7, .6, 2.6, 4.3, 6.2):
        flange((X, y, LOW), (0, 1, 0))
    for y in (-5.6, -3.3, -.9, 1.0, 3.3, 5.6):
        box("stone_cut", (.30, .20, .19), (X, y, .095), edge=.008)
    for y in VATS:
        x = -2.15
        rod("copper", (X, y, LOW), (x, y, LOW), .065, sides=10)
        rod("copper", (x, y, LOW), (x, y, 1.30), .065, sides=10)
        rod("copper", (x, y, 1.30), (-1.36, y, 1.30), .065, sides=10)
        for p in ((X, y, LOW), (x, y, LOW), (x, y, 1.30)):
            knee(p)
        tube("bronze", (-1.44, y, 1.30), (-1.37, y, 1.30), .11, .064, sides=12)
        lathe("bronze", [(0, -.11), (.08, -.09), (.095, 0), (.08, .09), (0, .11)], (x, y, .85), sides=12)
        rod("steel", (x, y, .85), (x - .28, y, .85), .018, sides=6)
        wheel = [(x - .26, y + .16 * math.cos(a), .85 + .16 * math.sin(a)) for a in (2 * pi * i / 16 for i in range(16))]
        sweep("brass", wheel, .018, closed=True, round_=0)
        for k in range(4):
            rod("brass", (x - .26, y, .85), wheel[4 * k], .011, sides=6)


def links(x, y, z0, z1):
    """A hanging chain of long links, few-sided."""
    n = round((z1 - z0) / .15)
    step = (z1 - z0) / n
    for i in range(n):
        oval = [(a, 0, b) for a, b in ((.03, -.06), (.035, 0), (.03, .06), (0, .095), (-.03, .06), (-.035, 0), (-.03, -.06), (0, -.095))]
        kit._repeat("boil_link", lambda: sweep("iron_forged", oval, .012, closed=True, round_=0), at((x, y, z0 + (i + .5) * step), turned(0, 0, pi / 2 * (i % 2))))


def make():
    frame_()
    for s in (-1, 1):
        slope(s)
    lantern()
    for y in VATS:
        bell(y)
    pipes()
    slim()
