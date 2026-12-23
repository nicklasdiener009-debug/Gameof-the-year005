"""The copying engine in the middle bay: a double pantograph with one feeler and four chisels, see linkage.py for its sums.

What carries what: an iron girder of pointed arches lies between the columns' beams. From it hang two brackets with the
axle O of the pantographs, the shelf with the small gilded master, the lever and its cam. Nothing stands on the floor, so
the slab can come and go below.

The way of the force: a belt from the line shaft turns the worm, the worm the wheel on the cam shaft, 24 to 1, the cam
lifts the lever, the lever the strap, the strap the feeler bar. The crank for the strokes comes from drive.py.

The stone: a slab with four niches. What is not cut yet fills them, see uncut.py."""
from carving_shop import figure, linkage as k
from carving_shop.common import *
from hearth.dial import two_eyes

STEEL, LINK = .030, .010                            # width and thickness of the arms


def frame_turn(phi, way=(1, 0)):
    """The turn of a link that lies in the leaning frame and runs along `way` (east, down); its z looks at the stone."""
    (ry, rz), (ny, nz) = k.plane(phi)
    x = V((way[0], way[1] * ry, way[1] * rz)).normalized()
    z = V((0, ny, nz))
    return Matrix((x, z.cross(x), z)).transposed().to_4x4()


def in_frame(a, b, n, phi):
    """Place and turn of a link from a to b, both (x, r) in the frame."""
    return at(V(k.point(a[0], a[1], n, phi)) + V((COPY, 0, 0)), frame_turn(phi, (b[0] - a[0], b[1] - a[1])))


def links(u):
    """{name: place} of all that swings, at the share u of a round."""
    x, r, phi = k.engine(u)
    out = {}
    for name, s in (("west", -1), ("east", 1)):
        o, f, p = (s * k.HALF, 0), (s * k.HALF + x, r), (s * k.HALF + 2 * x, 2 * r)
        b = k.elbow(o[0], p[0], 2 * r, s)
        m1, m2 = ((o[0] + b[0]) / 2, b[1] / 2), ((b[0] + p[0]) / 2, (b[1] + p[1]) / 2)
        out[f"arm_{name}"] = in_frame(o, b, 0, phi)
        out[f"fore_arm_{name}"] = in_frame(b, p, -.017, phi)
        out[f"link_{name}"] = in_frame(m1, f, -.017, phi)
        out[f"fore_link_{name}"] = in_frame(m2, f, 0, phi)
    out["frame_axle"] = at((COPY, k.OY, k.OZ), frame_turn(phi))
    out["feeler_bar"] = at(V(k.point(x, r, 0, phi)) + V((COPY, 0, 0)), frame_turn(phi))
    out["chisel_bar"] = at(V(k.point(2 * x, 2 * r, 0, phi)) + V((COPY, 0, 0)), frame_turn(phi))
    # rod from the crank's pin to the end of the feeler bar
    px, pz = k.pin(u)
    a, b = V((COPY + px, k.KY - .160, pz)), V(k.point(x + k.EYE, r, k.ROD_N, phi)) + V((COPY, 0, 0))
    d = (b - a).normalized()
    z = (V((0, 1, 0)) - d * d.y).normalized()
    out["feeler_rod"] = at(a, Matrix((d, z.cross(d), z)).transposed().to_4x4())
    # strap from the head of the lever to the middle of the bar
    top = V((COPY, k.LEVER_Y, k.LEVER_Z))
    low = V(k.point(x, r, 0, phi)) + V((COPY, 0, .03))
    d = (top - low).normalized()
    side = (V((1, 0, 0)) - d * d.x).normalized()
    out["strap"] = at(low, Matrix((side, d.cross(side), d)).transposed().to_4x4())
    out["lever"] = at((COPY + k.PIVOT, k.LEVER_Y, k.LEVER_Z), turned(0, k.lever_angle(u), 0))
    a = -2 * pi * u
    out["cam"] = at((COPY + k.PIVOT - k.CAM_AT, k.LEVER_Y, k.CAM_Z), turned(0, -a, 0))
    return out


def strap_long(u):
    x, r, phi = k.engine(u)
    return (V((0, k.LEVER_Y, k.LEVER_Z)) - V(k.point(x, r, 0, phi)) - V((0, 0, .03))).length


# ------------------------------------------------------------------------------------------------ the frame

def link(long, holes=(), wide=STEEL, taper=.78):
    """A steel arm with an eye at each end, swelling round every pin; thin bronze rings lie round the eyes."""
    spots = sorted([0, long, *holes])
    top = []
    for i, x in enumerate(spots):
        r = wide * .78
        if i:
            m, w = (spots[i - 1] + x) / 2, wide / 2 * taper
            top += [(spots[i - 1] + wide * 1.5, w * 1.08), (m, w), (x - wide * 1.5, w * 1.08)]
        a0, a1 = (pi, pi / 2 - .75) if i == 0 else (pi / 2 + .75, 0) if i == len(spots) - 1 else (pi / 2 + .75, pi / 2 - .75)
        top += [(x + r * math.cos(a0 + (a1 - a0) * q / 6), r * math.sin(a0 + (a1 - a0) * q / 6)) for q in range(7)]
    outline = flat(top + [(x, -y) for x, y in reversed(top)])
    plate("steel", outline[::-1], LINK, edge=.0015)
    for x in spots:
        lathe("brass", [(.0085, -LINK / 2 - .0022), (.0175, -LINK / 2 - .0022), (.0185, -LINK / 2), (.0185, LINK / 2), (.0175, LINK / 2 + .0022), (.0085, LINK / 2 + .0022)], (x, 0, 0), sides=20)


def pin_(x, r, low, high, big=.0075, surface="steel"):
    """A pin through the frame's layers with a gilded knob in front. In the axes of a bar: x east, y down the frame."""
    rod(surface, (x, r, low), (x, r, high), big, 12, edge=0)
    lathe("gold", [(0, low - .013), (.006, low - .012), (.0105, low - .007), (.0115, low - .002), (.0085, low + .001), (0, low + .001)], (x, r, 0), sides=14)


def feeler_bar():
    """Its zero is the middle of the bar, z towards the master."""
    h = k.HALF
    line = [(-h - .024, 0), (-h, .020), (-h + .05, .012), (-.06, .011), (0, .020), (.06, .011), (h - .05, .012), (h, .020), (k.EYE, .013), (k.EYE + .018, 0)]
    plate("steel", line[::-1] + [(x, -y) for x, y in line[1:-1]], .010, (0, 0, .018), edge=.0015)
    for s in (-1, 1):
        pin_(s * h, 0, -.026, .024)
    pin_(k.EYE, 0, .010, k.ROD_N + .010)
    lathe("brass", [(0, .008), (.020, .008), (.022, .012), (.022, .027), (.016, .031), (.012, .040), (.012, .056), (.0085, .062), (.0065, .070), (0, .070)], sides=20)
    # the feeler: a slender steel finger with a round end
    tip = k.PINS / 2
    lathe("steel", [(0, .06), (.0062, .062), (.0045, .085), (.0032, tip - .008), (.0040, tip - .004), (.0028, tip - .0008), (0, tip)], sides=14)
    # the loop for the strap
    sweep("iron_forged", [(-.022, 0, .018), (-.022, -.016, .009), (-.018, -.030, 0), (0, -.034, 0), (.018, -.030, 0), (.022, -.016, .009), (.022, 0, .018)], .0045, round_=0)


def chisel():
    """One tool, its edge at PINS over the plane of the frame, z towards the stone. The holder is brass, tightened by a ring
    screw; the shank eight sided, the blade a gouge."""
    tip = k.PINS
    stack("brass", [(.004, .006), (0, .010), (0, .040), (.004, .044)], .046, .052, edge=.002)
    lathe("brass", [(0, .040), (.017, .042), (.020, .048), (.017, .056), (.0135, .060), (.0135, .080), (.017, .084), (.017, .092), (.012, .098), (0, .098)], sides=20)
    lathe("steel", [(0, -.030), (.0085, -.029), (.0095, -.022), (.0095, tip - .100), (.0060, tip - .085), (.0052, tip - .050), (0, tip - .050)], turn=turned(0, 0, pi / 8), sides=8, edge=0)
    lathe("oak_dark", [(0, -.092), (.011, -.090), (.0150, -.078), (.0145, -.062), (.0115, -.042), (.0125, -.030), (0, -.030)], sides=14)
    lathe("brass", [(.010, -.036), (.0140, -.036), (.0140, -.027), (.010, -.027)], sides=14)
    points, n = [], 6
    for z, w, d in ((tip - .056, .0052, .0045), (tip - .030, .0115, .0022), (tip - .004, .0125, .0014), (tip, .0118, .0002)):
        arc = [((w * math.sin(1.1 * (i / (n / 2) - 1))) / math.sin(1.1), .0045 - .0085 * math.cos(1.1 * (i / (n / 2) - 1))) for i in range(n + 1)]
        points += [(x, y, z) for x, y in arc] + [(x * .86, y + d + .0012, z) for x, y in arc[::-1]]
    m = 2 * n + 2
    faces = [(i * m + q, i * m + (q + 1) % m, i * m + m + (q + 1) % m, i * m + m + q) for i in range(3) for q in range(m)] + [tuple(range(m - 1, -1, -1)), tuple(range(3 * m, 4 * m))]
    finish(raw(points, faces), "steel", edge=0)
    sweep("brass", [(.0230, 0, .025), (.040, 0, .025)], .0035, round_=0)        # the screw that holds it
    sweep("brass", [(.040 + .009 - .009 * math.cos(t), .009 * math.sin(t), .025) for t in (2 * pi * i / 14 for i in range(14))], .0024, closed=True, round_=-1)


def chisel_bar():
    end = 1.5 * k.PITCH + .06
    line = [(-end, 0), (-end + .012, .017), (-k.HALF - .04, .014), (-k.HALF, .025), (-k.HALF + .04, .015), (0, .013), (k.HALF - .04, .015), (k.HALF, .025), (k.HALF + .04, .014), (end - .012, .017), (end, 0)]
    plate("steel", line[::-1] + [(x, -y) for x, y in line[1:-1]], .012, (0, 0, .018), edge=.002)
    for s in (-1, 1):
        pin_(s * k.HALF, 0, -.026, .026, .009)
        lathe("gold", [(0, 0), (.009, .001), (.012, .010), (.006, .018), (.009, .024), (0, .034)], (s * end, 0, .018), towards((s, 0, 0)), sides=12)
    for i in range(4):
        with placed(((i - 1.5) * k.PITCH, 0, 0)):
            chisel()


def frame_axle():
    """The level axle turns in its brackets; at each end a block carries the pin on which an arm hangs."""
    rod("steel", (-.52, 0, 0), (.52, 0, 0), .0145, 20, edge=.002)
    for s in (-1, 1):
        with placed((s * k.HALF, 0, 0)):
            stack("brass", [(.004, -.022), (0, -.018), (0, .018), (.004, .022)], .056, .056, edge=.002)
            pin_(0, 0, -.034, .02, .009)
            lathe("brass", [(.0135, -.040), (.021, -.040), (.023, -.036), (.023, .036), (.021, .040), (.0135, .040)], turn=Y90, sides=20)


def pantograph():
    long = {"arm": (k.ARM, (k.ARM / 2,)), "fore_arm": (k.ARM, (k.ARM / 2,)), "link": (k.ARM / 2, ()), "fore_link": (k.ARM / 2, ())}
    for name, place in links(k.NOW).items():
        kind = name.rsplit("_", 1)[0]
        if name.endswith(("_west", "_east")):
            with moving(name, place.translation, place.to_3x3().to_4x4(), swings="engine"):
                link(*long[kind])
                if kind == "arm":                                   # the pin of the elbow, and in the middle that of the link
                    pin_(k.ARM, 0, -.028, .010)
                    pin_(k.ARM / 2, 0, -.028, .010)
                elif kind == "fore_arm":
                    pin_(k.ARM / 2, 0, -.012, .028)
        elif name in ("feeler_bar", "chisel_bar", "frame_axle"):
            with moving(name, place.translation, place.to_3x3().to_4x4(), swings="engine"):
                globals()[name]()
        elif name == "feeler_rod":
            with moving(name, place.translation, place.to_3x3().to_4x4(), swings="engine"):
                line = [(0, .013), (.05, .0085), (k.ROD * .5, .0115), (k.ROD - .05, .0085), (k.ROD, .012)]
                r = k.ROD
                outline = [(-.004, .021), (.025, .016), (.06, .0085), (r / 2, .012), (r - .05, .008), (r - .012, .015), (r + .012, .012), (r + .018, 0)]
                plate("steel", [(-.022, 0)] + outline + [(x, -y) for x, y in reversed(outline[:-1])], .010, edge=.0015)
                lathe("brass", [(.012, -.009), (.021, -.009), (.023, -.006), (.023, .006), (.021, .009), (.012, .009)], sides=20)
                lathe("brass", [(.008, -.007), (.014, -.007), (.014, .007), (.008, .007)], (r, 0, 0), sides=16)
                oil_cup((.0, -.020, 0), .55)
        elif name == "strap":
            long_ = strap_long(k.NOW)
            with moving(name, place.translation, place.to_3x3().to_4x4(), swings="engine", length=round(long_, 5)):
                box("leather", (.030, .0045, long_), (0, 0, long_ / 2), edge=.001)
    # a buckle where the strap takes the bar would be drawn out with it, so it hangs on the bar


# ------------------------------------------------------------------------------------------------ lever, cam and worm

def lever():
    """Zero at its pin. To the west a head in the shape of a quarter wheel, along which the strap rolls."""
    r, a = k.HEAD_R, k.CAM_AT
    with placed(turn=turned(0, 0, 0) @ X90):
        # the beam: two gilded edged flats that open like a lancet
        outline = [(-r + .05, .016), (-r * .72, .030), (-a, .034), (-.10, .030), (0, .036), (.05, .030), (.09, .013)]
        plate("iron_forged", [(x, y) for x, y in outline] + [(x, -y) for x, y in reversed(outline)], .016, holes=[flat([(-r + .10, 0), (-r * .75, .014), (-a - .07, .017), (-a - .05, 0), (-a - .07, -.017), (-r * .75, -.014)]), flat([(-a + .05, 0), (-a + .08, .017), (-.12, .015), (-.06, 0), (-.12, -.015), (-a + .08, -.017)])], edge=.002)
        head = [(-r * math.cos(t), r * math.sin(t)) for t in (-.36 + .72 * i / 12 for i in range(13))]
        inside = [(-(r - .026) * math.cos(t), (r - .026) * math.sin(t)) for t in (.36 - .72 * i / 12 for i in range(13))]
        plate("iron_forged", head + inside, .034, edge=.002)
        for s in (-1, 1):                                          # two curved arms from the beam to the ends of the head
            line = [(-r * .60, s * .024), (-r * .75, s * .10), (-r * .86, s * .215), (-r * .925, s * .305)]
            sweep("iron_forged", [(x, y, 0) for x, y in line], rect(.012, .016), edge=.001)
        beam_ = [(-(r - .030) * math.cos(t), (r - .030) * math.sin(t), .0175) for t in (-.34 + .68 * i / 10 for i in range(11))]
        sweep("gold", beam_, .0035, round_=-1)
        lathe("brass", [(.012, -.026), (.030, -.026), (.034, -.020), (.034, .020), (.030, .026), (.012, .026)], sides=24)
        lathe("steel", [(0, -.030), (.0125, -.030), (.0125, .030), (0, .030)], sides=16)
        # the roller under it
        with placed((-a, -k.ROLL - .012, 0)):
            lathe("steel", [(.006, -.010), (k.ROLL, -.010), (k.ROLL, .010), (.006, .010)], sides=24)
            rod("brass", (0, 0, -.022), (0, 0, .022), .008, 12, edge=0)
        for s in (-1, 1):
            plate("iron_forged", two_eyes(.013, .013, .045), .005, (-a, -k.ROLL - .012, s * .0165), turned(0, 0, pi / 2), edge=.001)
    # the strap lies on the head up to its nail
    sweep("leather", [(-(r + .003) * math.cos(t), 0, (r + .003) * math.sin(t)) for t in (-.02 + .36 * i / 8 for i in range(9))], [(-.0022, -.015), (.0022, -.015), (.0022, .015), (-.0022, .015)] if False else rect(.0045, .030))


def cam():
    """Zero in the plane of the lever, y along its shaft to the north: the cam of brass, and on the other end the wheel of the worm."""
    line = [(x, z) for x, z in k.cam_line()][::3]
    with placed(turn=X90):                                          # drawn x, y become x, z; its z looks south
        plate("brass", line, .018, holes=[[(x * .62 + .0, z * .62) for x, z in line[8:-8:6]]] if False else [circle(.022, 20)], edge=.0015)
        for q in (.80,):                                            # a fine gilded line that follows the edge
            sweep("gold", [(x * q, z * q, .0095) for x, z in line[::2]], .0028, closed=True, round_=-2)
        for t in range(5):                                          # pierced: five eyes that grow with the cam
            i = 24 + t * 14
            x, z = line[i % len(line)]
            tube("gold", (x * .48, z * .48, -.012), (x * .48, z * .48, .012), .10 * math.hypot(x, z) + .008, .10 * math.hypot(x, z) + .004, 20, 0)
        lathe("brass", [(.018, -.034), (.034, -.034), (.038, -.028), (.038, .020), (.034, .026), (.018, .026)], sides=24)
        rod("steel", (0, 0, .045), (0, 0, -.64), .0185, 20, edge=.002)
        lathe("gold", [(0, .060), (.008, .058), (.013, .050), (.013, .044), (0, .044)], sides=14)
        gear("bronze", 24, .012, .032, (0, 0, -.55), spokes=6, bore=.0185, hub=.042, rim=.020)


WORM_Y = k.LEVER_Y + .55
WORM_Z = k.CAM_Z + .144 + .030


def worm():
    """Zero on its axle, which runs west to east: one start, a pitch of a tooth."""
    pitch, r = pi * .012, .030
    rod("steel", (-.30, 0, 0), (.62, 0, 0), .0150, 16, edge=.002)
    lathe("bronze", [(.014, -.085), (r - .013, -.085), (r - .013, .085), (.014, .085)], turn=Y90, sides=20)
    turns = 4.4
    n = round(turns * 18)
    line = [(pitch * (turns * i / n - turns / 2), (r - .002) * math.sin(2 * pi * turns * i / n - pi * turns), (r - .002) * math.cos(2 * pi * turns * i / n - pi * turns)) for i in range(n + 1)]
    sweep("bronze", line, [(-.0085, -.0135), (.0085, -.0135), (.0085, .0135), (-.0085, .0135)] if False else [(-.012, -.007), (-.012, .007), (.012, .004), (.012, -.004)], round_=0)
    pulley("oak", .18, .075, .50, bore=.015)
    for x in (-.17, .24):
        lathe("iron_forged", [(.014, -.010), (.026, -.010), (.028, -.006), (.028, .006), (.026, .010), (.014, .010)], (x, 0, 0), Y90, sides=16)


def works():
    now = links(k.NOW)
    with moving("lever", now["lever"].translation, now["lever"].to_3x3().to_4x4(), swings="engine"):
        lever()
    with moving("cam", now["cam"].translation, now["cam"].to_3x3().to_4x4(), swings="engine"):
        cam()
    with moving("worm", (COPY + k.PIVOT - k.CAM_AT, WORM_Y, WORM_Z), spin="x", ratio=-1.0):
        worm()
    belt(COPY + k.PIVOT - k.CAM_AT + .50, (MID, LINE), .12, (WORM_Y, WORM_Z), .18, .065)


# ------------------------------------------------------------------------------------------------ what carries it

def girder(x0, x1, y, low, high, deep=.09):
    """An iron girder between two column beams: two flanges, between them pointed arches, gilded on their edges."""
    long, tall = x1 - x0, high - low
    for z in (low, high):
        box("iron_forged", (long, deep, .016), ((x0 + x1) / 2, y, z + (.008 if z == low else -.008)), edge=.003)
    count = round(long / .30)
    each = long / count
    ring_ = [(-long / 2, .014), (long / 2, .014), (long / 2, tall - .014), (-long / 2, tall - .014)]
    holes = []
    for i in range(count):
        m = -long / 2 + each * (i + .5)
        w = each - .030
        holes.append([(m + x, z) for x, z in flat([(-w / 2, .036), (w / 2, .036)] + pointed(w, .06, 7, ((tall - .10) ** 2 + (w / 2) ** 2) / w / w)[::-1])])
    plate("iron_forged", ring_, .014, ((x0 + x1) / 2, y, low), FRONT, holes=holes, edge=.0015)
    for hole in holes:
        sweep("gold", [((x0 + x1) / 2 + a, y - .0085, low + b) for a, b in hole], .0045, closed=True, round_=-2)
    for i in range(count + 1):
        m = x0 + each * i
        if 0 < i < count:
            rivet((m, y, low - .000), DOWN, .010, "gold")
    for s, x in ((1, x0), (-1, x1)):                                # feet on the beams
        plate("iron_forged", [(0, -.03), (s * .012, -.03), (s * .012, tall + .02), (0, tall + .02)][::s], deep + .06, (x, y, low), FRONT, edge=.002)
        for t in (-1, 1):
            for z in (low + .03, high - .03):
                nut((x + s * .012, y + t * .058, z), towards((s, 0, 0)), .020)


G_Y, G_LOW, G_HIGH = -1.93, 3.56, 3.94


def carried():
    x0, x1 = LINES[1] + .10, LINES[2] - .10
    girder(x0, x1, G_Y, G_LOW, G_HIGH)
    for s in (-1, 1):                                               # brackets with the axle O
        x = COPY + s * .47
        line = [(-.22 + .045, .0), (-.22 - .035, .0), (-.22 - .035, .02), (-.20, .10), (-.085, .30), (-.045, .31), (-.045, .0 + .60), (.045, .60), (.045, .255), (-.09, .20)]
        out = [(-.252, -.020), (-.236, -.034), (-.204, -.034), (-.188, -.020), (-.182, .010), (-.150, .075), (-.080, .165), (.045, .270), (.045, .685), (-.045, .685), (-.045, .330), (-.150, .235), (-.225, .120), (-.252, .040)]
        plate("iron_forged", out, .026, (x, G_Y, k.OZ), YZ, holes=[circle(.0148, 16, (k.OY - G_Y, 0)), [(-.150, .115), (-.085, .195), (-.050, .235), (-.050, .285), (-.105, .235), (-.165, .160)]], edge=.0025)
        lathe("bronze", [(.0148, -.026), (.025, -.026), (.027, -.022), (.027, .022), (.025, .026), (.0148, .026)], (x, k.OY, k.OZ), Y90, sides=20)
        oil_cup((x, k.OY, k.OZ + .024), .6)
        for z in (G_LOW + .05, G_HIGH - .07):
            nut((x + .013, G_Y, z), towards((1, 0, 0)), .022)
    # the lever's pin, the cam shaft and the worm lie in plates across the girder
    px = COPY + k.PIVOT
    for y in (k.LEVER_Y - .045, k.LEVER_Y + .045):
        plate("iron_forged", [(-.045, -.36), (.045, -.36), (.045, -.08), (.032, .03), (0, .055), (-.032, .03), (-.045, -.08)], .012, (px, y, k.LEVER_Z), FRONT, holes=[circle(.0125, 14)], edge=.002)
        lathe("gold", [(0, 0), (.020, 0), (.020, .004), (.012, .009), (0, .010)], (px, y + (-.006 if y < k.LEVER_Y else .006), k.LEVER_Z), towards((0, -1 if y < k.LEVER_Y else 1, 0)), sides=16)
    box("iron_forged", (.090, k.LEVER_Y * 0 + .40, .014), (px, -2.12, k.LEVER_Z - .365), edge=.002)
    box("iron_forged", (.050, .40, .030), (px, -2.12, k.LEVER_Z - .385), edge=.003)
    cx = COPY + k.PIVOT - k.CAM_AT
    for y in (-2.17, WORM_Y - .06, WORM_Y + .07):
        with placed((cx, y, k.CAM_Z)):
            lathe("bronze", [(.0188, -.022), (.032, -.022), (.034, -.018), (.034, .018), (.032, .022), (.0188, .022)], turn=X90, sides=20)
            plate("iron_forged", [(-.045, -.045), (.045, -.045), (.045, .02), (.030, .040), (-.030, .040), (-.045, .02)], .024, turn=FRONT, holes=[circle(.030, 18)], edge=.002)
    for x in (-1, 1):
        box("iron_forged", (.026, .64, .020), (cx + x * .055, -1.90, k.CAM_Z - .042), edge=.002)
    for x in (cx - .24, cx + .31):
        bearing(x, WORM_Y, WORM_Z, .015, .04)
        sweep("iron_forged", [(x, WORM_Y, WORM_Z - .04), (x, WORM_Y, WORM_Z - .12), (x, WORM_Y - .05, WORM_Z - .20), (x, G_Y + .02, G_LOW + .06)], rect(.030, .012), edge=.001)
    # the shelf of the master, on two rods
    mz = (k.OZ + k.FOOT) / 2
    my = (k.OY + FACE) / 2
    for s in (-1, 1):
        x = COPY + s * .115
        rod("iron_forged", (x, my + .110, mz - .05), (x, my + .110, G_LOW + .02), .0085, 12, edge=0)
        sweep("iron_forged", [(x, my + .110, G_LOW - .26), (x, my + .113, G_LOW - .16), (x, my + .15, G_LOW - .05), (x, G_Y, G_LOW + .004)], .0085, round_=0)
        for z in (mz + .20, G_LOW - .30):
            lathe("gold", [(.008, -.010), (.013, -.010), (.016, 0), (.013, .010), (.008, .010)], (x, my + .110, z), sides=14)


# ------------------------------------------------------------------------------------------------ master and slab

def relief(surface, size, place):
    points, faces = figure.skin(size, 40 if size == 1 else 34, 100 if size == 1 else 84)
    mesh = raw(points, faces)
    thing = finish(mesh, surface, at(place), edge=0, grain=2)
    if surface == "marble":
        veined(thing)


def master():
    """The small gilded figure, half as high as those in the stone, in a frame of its own."""
    z, y = (k.OZ + k.FOOT) / 2, (k.OY + FACE) / 2
    with placed((COPY, y, z)):
        relief("gold", .5, (0, 0, 0))
        rim = [(u / 2, v / 2) for u, v in figure.outline(10)]
        w = figure.WIDE / 2
        out = [(-w - .012, -.012), (w + .012, -.012)] + outward(rim, .012)[::-1]
        plate("oak_dark", flat(out), .050, (0, .0255, 0), FRONT, holes=[flat([(u * .999, v * .999 + .0002) for u, v in rim[::-1]])], edge=.0015)
        plate("oak_dark", flat(out), .008, (0, .058, 0), FRONT, edge=.001)
        beaded((0, -.001, 0), None, outward(rim, .007), .0035)
        stack("oak_dark", [(.012, -.040), (.004, -.030), (0, -.022), (0, -.013), (.004, -.011)], .25, .15, (0, .050, 0), edge=.0015)
        for s in (-1, 1):
            box("iron_forged", (.022, .05, .008), (s * .115, .095, -.045), edge=.0015)
            box("iron_forged", (.040, .010, .020), (s * .098, .098, .20), edge=.0015)


def slab(surface="marble"):
    """The large block with its four niches; zero at the middle of its foot, the front at y FACE."""
    thick = DEEP - figure.GROUND - .004
    veined(box(surface, (LONG, thick, HIGH), (0, FACE + DEEP - thick / 2, HIGH / 2), edge=.004))
    # the front: one skin with four openings
    rim = figure.outline(12)
    up = k.FOOT - BED
    holes = [flat([(u + (i - 1.5) * k.PITCH, v + up) for u, v in rim])[::-1] for i in range(4)]
    veined(plate(surface, rect(LONG, HIGH), figure.GROUND + .004, (0, FACE + (figure.GROUND + .004) / 2, HIGH / 2), FRONT, holes=[[(u, v - HIGH / 2) for u, v in h] for h in holes], edge=.002))
    for i in range(4):
        relief(surface, 1, ((i - 1.5) * k.PITCH, FACE + .0004, up))


def make():
    pantograph()
    works()
    carried()
    master()
    with moving("slab_carved", (COPY, 0, BED), goes="carved"):
        slab()
    mark("slot_tool", (COPY, k.OY - .1, 2.05))


from carving_shop.slim import lighten  # noqa: E402
make = lighten(make)
