"""Two pointed arches of oak, one on each side of the wheel, held upright by four curved buttresses.

A beam across each arch carries the bearings of the two upper rollers, on which the wheel hangs, and the launder. Forged
brackets on the limbs carry the lower rollers. Below the crown hangs the curved rail that tips the buckets."""
import kit
from hearth import drive
from power.common import *
from water_intake import sizes as s

box, plate, lathe, tube, nail, bolt, rivet = drive.box, drive.plate, drive.lathe, drive.tube, drive.nail, drive.bolt, drive.rivet
R = s.CLEAR                             # radius of the inner edge
TOP = math.acos(.5)                     # angle at which the limbs meet, seen from the middle of their round


def on_limb(a, r=R):
    """Point of a limb (out from the middle, up) at the angle a above its spring."""
    return r * math.cos(a) - R / 2, s.SPRING + r * math.sin(a)


def side(shape, y_sign, surface, thick, x, **more):
    """A plate drawn in (outwards, up), set up across x on the north (1) or south (-1) side."""
    line = [(y_sign * y, z) for y, z in shape]
    if area(flat(line)) < 0:
        line = line[::-1]
    return plate(surface, line, thick, (x, 0, 0), SIDE, **more)


def bent_timber(inner, outer, thick, place, turn, edge):
    """A curved timber between two lines of the same count, drawn in x, y; its grain follows the bend."""
    n, half = len(inner), thick / 2
    points = [(*p, z) for a, b in zip(inner, outer) for p, z in ((a, -half), (b, -half), (b, half), (a, half))]
    faces = [(0, 1, 2, 3), tuple(range(4 * n - 1, 4 * n - 5, -1))] + [(4 * i + k, 4 * i + 4 + k, 4 * i + 4 + (k + 1) % 4, 4 * i + (k + 1) % 4) for i in range(n - 1) for k in range(4)]
    mesh = raw(points, faces)
    shape = bmesh.new()
    shape.from_mesh(mesh)
    bmesh.ops.recalc_face_normals(shape, faces=shape.faces)
    shape.to_mesh(mesh)
    shape.free()
    run = [0]
    for i in range(1, n):
        run.append(run[-1] + math.dist(inner[i], inner[i - 1]))
    du, dv, wide = dice().random() * 5, dice().random() * 5, math.dist(inner[0], outer[0])
    layer = mesh.uv_layers.new(name="UVMap")
    for face in mesh.polygons:
        for loop in face.loop_indices:
            i = mesh.loops[loop].vertex_index
            cheek = abs(face.normal.z) > .7
            layer.data[loop].uv = ((wide * (i % 4 in (1, 2)) if cheek else mesh.vertices[i].co.z) + du, run[i // 4] + dv)
    return finish(mesh, "oak", at(place, turn), edge, rounds=1, uv=False)


def evenly(line, n):
    """The same line with n points at even distances."""
    line = [V(p) for p in line]
    run = [0]
    for a, b in zip(line, line[1:]):
        run.append(run[-1] + (b - a).length)
    out, k = [], 0
    for i in range(n):
        r = run[-1] * i / (n - 1)
        while k < len(line) - 2 and run[k + 1] < r:
            k += 1
        p = line[k].lerp(line[k + 1], (r - run[k]) / (run[k + 1] - run[k]))
        out.append((p.x, p.y))
    return out


def limb(x, q):
    """Three curved timbers one above the other, their joints cut slantwise and bound with iron."""
    ends = (0, .235, .620, 1.0)
    w, step = s.BAND, .22
    for k in range(3):
        a, b = TOP * ends[k], TOP * ends[k + 1]
        slant = .040
        lift_a, lift_b = (0 if k == 0 else slant), (0 if k == 2 else slant)
        n = 20
        inner = [on_limb(a - lift_a / 2 + .0002 + (b - a + lift_a / 2 - lift_b / 2) * i / n) for i in range(n + 1)]
        outer = [on_limb(a + lift_a / 2 + .0002 + (b - a - lift_a / 2 + lift_b / 2) * i / n, R + w) for i in range(n + 1)]
        if k == 0:
            inner, outer = [(R / 2, s.FOOT + .014)] + inner, [(R / 2 + w, s.FOOT + .014)] + outer
        if k == 2:
            inner = [p for p in inner if p[0] > .102] + [(.102, on_limb(math.acos((R / 2 + .102) / R))[1])]
            outer = [p for p in outer if p[0] > .102] + [(.102, on_limb(math.acos((R / 2 + .102) / (R + w)), R + w)[1])]
        inner, outer = ([(q * p, z) for p, z in evenly(c, 15)] for c in (inner, outer))
        bent_timber(inner, outer, s.THICK, (x, 0, 0), SIDE, .009)
        if k:                           # the joint: a long forged strap on each cheek and two bands round the timber
            for t in (-1, 1):
                strap_ = [on_limb(a + d, R + w / 2 + e) for d, e in ((-.105, 0), (-.092, .030), (-.070, .016), (0, .034), (.070, .016), (.092, .030), (.105, 0), (.092, -.030), (.070, -.016), (0, -.034), (-.070, -.016), (-.092, -.030))]
                side(strap_, q, "iron_forged", .008, x + t * (s.THICK / 2 + .004), edge=.0015)
                for d in (-.082, -.035, 0, .035, .082):
                    y, z = on_limb(a + d, R + w / 2)
                    nail((x + t * (s.THICK / 2 + .008), q * y, z), towards((t, 0, 0)), .024)
            for d in (-.052, .052):
                hoop(x, q, a + d)
    hoop(x, q, None, s.FOOT + .10)


def hoop(x, q, a=None, z=0):
    """A band round the limb, closed by a wedge on its outer face."""
    y, z = (R / 2 + s.BAND / 2, z) if a is None else on_limb(a, R + s.BAND / 2)
    turn = turned(-q * (a or 0) * -1) if a is not None else Matrix()
    wide, deep = s.BAND + .003, s.THICK + .003
    plate("iron_forged", rect(deep + .014, wide + .014), .042, (x, q * y, z), turn, holes=[rect(deep, wide)], edge=.0015)


def foot(x, q):
    y = R / 2 + s.BAND / 2
    for z0, z1, wide, deep in ((s.PAVE, .36, .40, .50), (.363, s.FOOT, .32, .41)):
        drive.stack("stone_cut", [(0, z0), (0, z1 - .050), (.016, z1 - .022), (.022, z1)], wide, deep, (x, q * y, 0), edge=.006)
    box("iron_forged", (s.THICK + .06, s.BAND + .06, .014), (x, q * y, s.FOOT + .007), edge=.003)


def collar(x):
    """The beam across the arch, its tenons through the limbs, with two curved braces that close it to a smaller arch."""
    z0, z1 = s.COLLAR - .20, s.COLLAR
    half = s.limb((z0 + z1) / 2) + .02
    timber("oak", (x, -half, (z0 + z1) / 2), (x, half, (z0 + z1) / 2), .130, .20, .014, .16)
    for q in (-1, 1):
        y = s.limb((z0 + z1) / 2) + s.BAND * 1.16
        box("oak", (.050, .15, .110), (x, q * (y + .062), (z0 + z1) / 2), edge=.004)        # tenon and its wedge
        box("oak_dark", (.125, .022, .050), (x, q * (y + .052), (z0 + z1) / 2 + .01), edge=.003)
        a, b = V((s.limb(4.45) + .02, 4.45)), V((.70, z0))
        c = V((1.92, z0 - .06))
        line = [a.lerp(c, t).lerp(c.lerp(b, t), t) for t in (i / 14 for i in range(15))]
        line = [(p.x, p.y) for p in line]
        back = outward(line, -.105)
        back = [(p, min(h, z0)) for p, h in back]
        back = [(min(p, s.limb(h) + .02), h) for p, h in back]
        bent_timber([(q * p, h) for p, h in line], [(q * p, h) for p, h in back], .085, (x, 0, 0), SIDE, .007)
        for t in (-1, 1):
            for k in (1, 11):
                p = (V(line[k]) + V(back[k])) / 2
                peg((x + t * .0425, q * p.x, p.y), (t, 0, 0), .013, .006)
        r = s.TRACK - s.ROLLER
        bearing((x, q * r * math.sin(s.HANG), s.MIDDLE + r * math.cos(s.HANG)), "x", .040, .110, s.MIDDLE + r * math.cos(s.HANG) - z1)


def bracket_(x, q):
    """A forged bracket on the limb: a bar for the bearing, one along the timber, half a pointed arch between them."""
    r = s.TRACK - s.ROLLER
    y, z = r * math.sin(s.GUIDE), s.MIDDLE + r * math.cos(s.GUIDE)
    top, low, end = z - .100, z - .92, y - .125
    wall = [(s.limb(top + (low - top) * i / 8), top + (low - top) * i / 8) for i in range(9)]
    curve = lambda off: [((wall[-1][0] - .012) - off - (wall[-1][0] - .012 - off - end) * (1 - math.cos(u)), low + (top - .045 - off * .4 - low) * math.sin(u)) for u in (pi / 2 * i / 14 for i in range(15))]
    out = [(end, top)] + wall + curve(0) + [(end, top - .045)]
    arch_ = [(wall[-1][0] - .012 - (wall[-1][0] - .012 - end) * (1 - math.cos(u)) + .040 * math.cos(u), low + (top - .045 - low) * math.sin(u) + .045 * math.sin(u)) for u in (pi / 2 * i / 24 for i in range(25))]
    arch_ = [p for p in arch_ if p[1] < top - .050 and p[0] < s.limb(p[1]) - .055]
    line = [(arch_[-1][0] + .02, top - .045)] + [(s.limb(top - .045) - .045, top - .045)] + [(s.limb(h) - .045, h) for h in (top - .10 - k * .07 for k in range(9)) if h > arch_[0][1]] + arch_
    line = flat(line)
    line = [(q * a, b) for a, b in line]
    side(out, q, "iron_forged", .060, x, holes=[line], edge=.003)
    for k in (1, 4):
        a, b = wall[k]
        bolt((x, q * (a - .048), b), towards((0, -q, 0)), .030)
    for t in (-1, 1):                   # ears lap round the timber
        for b in (top - .06, low + .16):
            a = s.limb(b)
            side([(a - .020, b - .026), (a + .150, b - .020), (a + .175, b), (a + .150, b + .020), (a - .020, b + .026)], q, "iron_forged", .010, x + t * (s.THICK / 2 + .005), edge=.0015)
            for e in (.055, .130):
                nail((x + t * (s.THICK / 2 + .010), q * (a + e), b), towards((t, 0, 0)), .022)
    for t in (-1, 1):
        box("iron_forged", (.050, .060, .052), (x + t * .054, q * (s.limb(top - .06) - .012), top - .06), edge=.002)
        box("iron_forged", (.050, .050, .052), (x + t * .054, q * (s.limb(low + .16) - .012), low + .16), edge=.002)
    bearing((x, q * y, z), "x", .040, .110, .100)


HEAD, OUT = 3.96, 2.86                  # where a buttress meets its limb, how far out it stands


def buttress(t, q):
    """Half a pointed arch of oak, from a stone beside the shaft's way up to the limb."""
    y = q * (s.limb(HEAD - .15) + s.BAND / 2 + .01)
    x0 = s.ARCH + s.THICK / 2
    low = .56
    line = quarter(OUT - x0, HEAD - low, 18)[0]
    line = [(OUT - p, HEAD + h) for p, h in line]
    inner = outward(line, .165)
    inner = [(max(p, x0), h) for p, h in inner]
    bent_timber([(t * p, h) for p, h in line], [(t * p, h) for p, h in inner], .130, (0, y, 0), FRONT, .008)
    drive.stack("stone_cut", [(0, 0), (0, .30), (.030, .345), (.030, .46), (.018, .475), (.030, .520), (.040, .546)], .42, .38, (t * (OUT - .08), y, 0), edge=.006)
    box("iron_forged", (.23, .19, .014), (t * (OUT - .0825), y, low - .007), edge=.003)
    for k in (1, 9):
        p, c = V(line[k]), (V(line[k]) + V(inner[k])) / 2
        d = (V(line[k + 1]) - V(line[k - 1])).normalized()
        turn = Matrix(((t * -d.y, 0, t * d.x, 0), (0, 1, 0, 0), (d.x, 0, d.y, 0), (0, 0, 0, 1)))
        w = (V(line[k]) - V(inner[k])).length
        plate("iron_forged", rect(w + .017, .147), .040, (t * c.x, y, c.y), turn, holes=[rect(w + .003, .133)], edge=.0015)
    # a rail ties it to the limb half way down
    k = min(range(len(line)), key=lambda j: abs(line[j][1] - 2.32))
    a = V((t * (line[k][0] + inner[k][0]) / 2, y, 2.32))
    b = V((t * s.ARCH, q * (s.limb(2.32) + s.BAND / 2), 2.32))
    timber("oak", a, b, .075, .110, .010, .16)
    for e in (-1, 1):
        peg((a.x, y + e * .065, 2.32), (0, e, 0), .013, .006)
    # head: a forged knee on limb and buttress
    sweep("iron_forged", [(t * (x0 + .30), y, line[-4][1] + .004), (t * (x0 + .15), y, line[-2][1] + .004), (t * (x0 + .012), y, HEAD + .006), (t * (x0 + .006), y, HEAD + .06), (t * (x0 + .005), y, HEAD + .20)], rect(.060, .009), edge=.0015)
    for p in ((t * (x0 + .010), y, HEAD + .16), (t * (x0 + .010), y, HEAD + .09)):
        bolt(p, towards((t, 0, 0)), .026)
    bolt((t * (x0 + .15), y, line[-2][1] + .009), towards((t * .3, 0, 1)), .026)


def ties(q):
    """Between the two arches at the wheel's sides: a sill, a rail, and a pointed arch of iron between them."""
    for z in (1.06, 2.02):
        y = q * (s.limb(z) + s.BAND / 2)
        timber("oak", (-s.ARCH + s.THICK / 2, y, z), (s.ARCH - s.THICK / 2, y, z), .085, .115, .010, .08)
        for t in (-1, 1):
            for u in (-1, 1):
                peg((t * s.ARCH, y + u * 0 + q * (s.BAND / 2) * 1.0, z + u * .028), (0, q, 0), .012, .006)
    wide = 2 * (s.ARCH - s.THICK / 2) / 3
    for k in range(3):
        x = (k - 1) * wide
        y = q * (R / 2 + s.BAND / 2 - .015)
        high = 2.02 - .0575 - 1.06 - .0575
        pointed_frame("iron_forged", wide - .044, high - tip(wide - .044, 0) - .022, .022, .018, (x, y, 1.06 + .0575), FRONT, edge=.002, rounds=1)


def crown():
    """King blocks in which the limbs meet, a ridge beam between them, finials, and the rail that tips the buckets."""
    timber("oak", (-s.ARCH - .20, 0, 7.475), (s.ARCH + .20, 0, 7.475), .120, .150, .012, .10)
    for t in (-1, 1):
        x = t * s.ARCH
        lathe("oak_dark", [(0, 7.10), (.020, 7.105), (.034, 7.125), (.030, 7.150), (.022, 7.162), (.050, 7.185), (.085, 7.215), (.100, 7.225)], (x, 0, 0), sides=8, turn=turned(0, 0, pi / 8))
        plate("oak_dark", eight_(.204, .190, .030), .47, (x, 0, 7.455), edge=.004)
        for z in (7.262, 7.655):
            plate("iron_forged", eight_(.220, .206, .032), .034, (x, 0, z), holes=[eight_(.205, .191, .030)], edge=.0015)
        lathe("copper_old", [(.128, 7.690), (.132, 7.698), (.060, 7.735), (.030, 7.775), (.020, 7.800), (.036, 7.815), (.040, 7.832), (.030, 7.850), (.012, 7.862), (.009, 7.900), (0, 7.965)], (x, 0, 0), sides=8)
        for q in (-1, 1):
            nail((x + t * .102, q * .045, 7.60), towards((t, 0, 0)), .026)
        box("oak", (.022, .19, .055), (x + t * .165, 0, 7.475), edge=.003)      # the key behind the king block
    rail()


def eight_(w, h, c):
    x, y = w / 2, h / 2
    return [(x - c, -y), (x, -y + c), (x, y - c), (x - c, y), (-x + c, y), (-x, y - c), (-x, -y + c), (-x + c, -y)]


def rail():
    x = -.492
    path = [s.knob(f) for f in (-11 + 34 * i / 68 for i in range(69))]
    line = []
    for i, p in enumerate(path):
        d = (V(path[min(i + 1, 68)]) - V(path[max(i - 1, 0)])).normalized()
        f = -11 + 34 * i / 68
        away = .06 * (1 - s.smooth(-11, -6.5, f)) + .05 * s.smooth(20, 23, f)        # the ends stand clear: the roller runs in softly
        line.append((x, p[0] - d.y * (s.KNOB + .007 + away), p[1] + d.x * (s.KNOB + .007 + away)))
    sweep("steel", line, rect(.044, .014), edge=.002)
    face = -s.ARCH + s.THICK / 2
    for k in (12, 60):
        p = V(line[k])
        n = V((0, line[k - 1][2] - line[k + 1][2], line[k + 1][1] - line[k - 1][1])).normalized()
        c = p + n * .030
        sweep("iron_forged", drive.bent([p + n * .012 + V((.020, 0, 0)), p + n * .012 + V((-.05, 0, 0)), c + V((-.10, 0, 0)), V((face + .006, c.y, c.z))], .03, 4), rect(.036, .012), edge=.0015)
        plate("iron_forged", drive.hull([(-.035, 0, .022), (.035, 0, .022)], 4), .008, (face + .004, c.y, c.z), SIDE, edge=.001)
        for t in (-1, 1):
            nail((face + .008, c.y + t * .038, c.z), towards((1, 0, 0)), .018)
        rivet(p + n * .018, towards(n), .010)
    p = V(line[34])
    sweep("iron_forged", drive.bent([p + V((.0, .03, .016)), p + V((-.02, -.02, .06)), V((-.56, .0, 7.18)), V((face + .035, .0, 7.33)), V((face + .035, 0, 7.42))], .06, 5), rect(.030, .013), edge=.0015)


def make():
    for t in (-1, 1):
        x = t * s.ARCH
        for q in (-1, 1):
            foot(x, q)
            limb(x, q)
            bracket_(x, q)
            buttress(t, q)
        collar(x)
    for q in (-1, 1):
        ties(q)
    crown()
