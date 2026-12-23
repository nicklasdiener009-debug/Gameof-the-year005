"""What turns in the frame. The way of the force: each half of the drive shaft carries a wheel of 48 teeth, a great wheel of
96 takes it up beside the bed, a pinion of 24 gives it to the crank above the tool. That one crank shaft reaches from the
west side to the east side: over the goods it joins both halves of the drive. Its crank lifts and sinks the ram, an
eccentric on it draws the chain under the goods on by a ratchet.
"""
from shaping_bench import laws as l
from hearth import drive
from parts.shared import *
from hearth.drive import YZ, bolt, box, curved_spokes, gear, hull, lathe, nut, plate, rivet, tube, wedge

WHEELS = 1.50                           # how far out the three wheels stand
ROD_X = .700                            # the feed rod, clear of the oak posts
RATCHET = .610
PAWL = .135                             # its pivot, from the axle
LEAD = math.radians(55)                 # and so far before the rocker's arm
BITE = math.radians(40)                 # from there to its tip
TOOTH = .080                            # where it pushes, from the axle


def angles():
    """How the teeth stand at rest: a tooth of one wheel meets a gap of the next."""
    def seen(y, z):
        return math.atan2(y, -z)        # as the wheel's own drawing counts angles
    a1, a2 = seen(l.WHEEL_Y, l.WHEEL_Z - l.SHAFT), seen(-l.WHEEL_Y, l.CRANK - l.WHEEL_Z)
    step = [2 * pi / n for n in l.TEETH]
    great = a1 + pi + step[1] / 2
    off = ((a2 - great) / step[1]) % 1
    return a1, great, a2 + pi + (off + .5) * step[2]


def ring(surface, teeth, module, thick, inner, phase):
    """The toothed ring of a large wheel, without spokes."""
    r = teeth * module / 2
    top, root = r + module, r - 1.25 * module
    flank = ((-.62, root), (-.50, r - .3 * module), (-.36, r + .45 * module), (-.22, top), (.22, top), (.36, r + .45 * module), (.50, r - .3 * module), (.62, root))
    line = [(q * math.cos(a), q * math.sin(a)) for i in range(teeth) for f, q in flank for a in (2 * pi * i / teeth + phase + pi / teeth * f,)]
    plate(surface, line, thick, holes=[circle(inner, 96)], edge=.002)
    for s in (-1, 1):
        tube(surface, (0, 0, s * thick / 2 - .003), (0, 0, s * thick / 2 + .004), root - .004, inner + .004, 96, .0015)


def wheel(teeth, thick, band, spokes, bore, hub, phase, bend, long=.075):
    """Forged wheel with curved spokes, its hub held by two wedges."""
    r = teeth * l.MODULE / 2
    inner = r - 1.25 * l.MODULE - band
    ring("iron_forged", teeth, l.MODULE, thick, inner, phase)
    curved_spokes(spokes, hub - .012, inner + band * .55, thick * .5, bend=bend, slim=.030, wide=(.060, .085), rivets=.009, side=1)
    lathe("iron_forged", [(bore, -long / 2), (hub - .004, -long / 2), (hub, -long / 2 + .004), (hub, -.016), (hub + .012, -.012), (hub + .012, .012), (hub, .016), (hub, long / 2 - .004), (hub - .004, long / 2), (bore, long / 2), (bore, -long / 2)], sides=32)
    for a in (.7, .7 + pi):
        wedge(((bore + .009) * math.cos(a), (bore + .009) * math.sin(a), 0), (0, 0, 1), (math.cos(a), math.sin(a), 0), long + .030, .018, .012)


def make():
    a1, great, a3 = angles()
    for s, side in ((-1, "west"), (1, "east")):
        with moving(f"main_shaft_{side}", (0, 0, l.SHAFT), spin="x", ratio=-1.0):
            half_shaft(s)
            with placed((s * WHEELS, 0, 0), Y90):
                wheel(l.TEETH[0], .052, .034, 5, .045, .082, a1, .42)
        with moving(f"great_wheel_{side}", (0, l.WHEEL_Y, l.WHEEL_Z), spin="x", ratio=l.TEETH[0] / l.TEETH[1]):
            with placed((s * WHEELS, 0, 0), Y90):
                wheel(l.TEETH[1], .046, .040, 8, .034, .072, great, .50, .080)
            lathe("steel", [(0, s * 1.5 - .185), (.030, s * 1.5 - .185), (.034, s * 1.5 - .181), (.034, s * 1.5 + .181), (.030, s * 1.5 + .185), (0, s * 1.5 + .185)], turn=Y90, sides=28)
            for q in (-1, 1):
                drive.collar(s * WHEELS + q * .163, 0, 0, (1, 0, 0), .034, .016, .012)
    crank(a3)
    ram()
    feed()


def half_shaft(s):
    """From the coupling to behind the second iron arch, eight-sided, round in its bearings."""
    turns = [(1.318, 1.425), (1.565, 1.675), (2.1275, 2.2725)]
    r = .0465
    for a, b in ((1.425, 1.565), (1.675, 2.1275), (2.2725, 2.46)):
        a, b = sorted((s * a, s * b))
        lathe("iron_forged", [(0, a), (r - .003, a), (r, a + .004), (r, b - .004), (r - .003, b), (0, b)], turn=Y90 @ turned(0, 0, pi / 8), sides=8, edge=.0025, rounds=1)
    for a, b in turns:
        a, b = sorted((s * a, s * b))
        lathe("steel", [(0, a), (.045, a), (.045, b), (0, b)], turn=Y90, sides=32)
    drive.coupling(s, 2.5)
    for x in (2.200 - .097, 1.620 + .062, 1.3305):
        drive.collar(s * x, 0, 0, (1, 0, 0), .046, .024 if x < 2 else .030, .015)


def crank(phase):
    """One forged shaft across the whole machine; the crank in its middle."""
    with moving("crank", (0, 0, l.CRANK), spin="x", ratio=-l.RATIO):
        for s in (-1, 1):
            a, b = sorted((s * .052, s * 1.700))
            lathe("steel", [(0, a), (.042, a), (.045, a + .003), (.045, b - .003), (.042, b), (0, b)], turn=Y90, sides=32)
            # webs with a counterweight, so that the ram hangs in balance
            web = hull([(0, 0, .072), (0, l.THROW, .046)], 10)
            plate("iron_forged", web, .034, (s * .057, 0, 0), YZ, edge=.004)
            low = [(.170 * math.cos(a), .170 * math.sin(a)) for a in (-pi * .5 + 1.05 * (i / 10 * 2 - 1) for i in range(11))]
            plate("iron_forged", low + [(-.060, -.030), (.060, -.030)][::-1], .046, (s * .063, 0, 0), YZ, edge=.004)
            rivet((s * .086, 0, -.115), towards((s, 0, 0)), .014)
            lathe("iron_forged", [(.028, 0), (.040, 0), (.040, .010), (.034, .016), (0, .018)], (s * .073, 0, l.THROW), towards((s, 0, 0)), 20)
            with placed((s * WHEELS, 0, 0), Y90):
                r = l.TEETH[2] * l.MODULE / 2
                gear("iron_forged", l.TEETH[2], l.MODULE, .056, spokes=0, bore=.045, hub=.085, phase=phase)
                for q in (-1, 1):
                    tube("iron_forged", (0, 0, q * .028 - .004), (0, 0, q * .028 + .004), r - .035, r - .070, 40, .002)
                wedge((0, .052, 0), (0, 0, 1), (0, 1, 0), .118, .020, .012)
            for x in (.350, 1.318, 1.682):
                drive.collar(s * x, 0, 0, (1, 0, 0), .045, .026, .014)
        rod("steel", (-.076, 0, l.THROW), (.076, 0, l.THROW), .0285, 28)
        # the eccentric that works the feed: a disc set beside the middle of the shaft
        y, z, _ = l.feed_rod(0)
        z -= l.CRANK
        with placed((ROD_X, y, z), Y90):
            lathe("iron_forged", [(.030, -.018), (.134, -.018), (.134, -.012), (.127, -.012), (.127, .012), (.134, .012), (.134, .018), (.030, .018)], sides=48)
        with placed((ROD_X, 0, 0), Y90):
            lathe("iron_forged", [(.045, .016), (.066, .016), (.066, .046), (.062, .050), (.045, .050)], sides=28)
        wedge((ROD_X + .034, 0, -.055), (1, 0, 0), (0, 0, -1), .050, .018, .012)
    # the connecting rod, seen from the crank pin: it hangs down from here
    y, z, _ = l.rod(0)
    with moving("connecting_rod", (0, y, z), runs="rod"):
        for h, r, bore in ((0, .052, .0285), (-l.ROD, .046, .024)):
            plate("iron_forged", hull([(0, h, r + .010), (0, h + (.085 if h < 0 else -.085), .026)], 10), .050, turn=YZ, holes=[circle(r - .008, 32, (0, h))], edge=.003)
            lathe("bronze", [(bore + .0004, -.030), (r - .002, -.030), (r - .002, -.024), (r - .008, -.024), (r - .008, .024), (r - .002, .024), (r - .002, .030), (bore + .0004, .030), (bore + .0004, -.030)], (0, 0, h), Y90, 32)
        line = [(.024, -.09), (.017, -.16), (.015, -l.ROD / 2), (.017, .16 - l.ROD), (.023, .09 - l.ROD)]
        plate("iron_forged", line + [(-a, b) for a, b in line[::-1]], .034, turn=YZ, edge=.005)
        for h in (-.115, .115 - l.ROD):                          # wedges that tighten the shells
            wedge((0, 0, h), (1, 0, 0), (0, 0, 1), .085, .022, .010)
        drive.oil_cup((0, 0, .060), .7)


def ram():
    """The crosshead that every tool hangs on; it runs on the two steel guides."""
    with moving("ram", (0, 0, l.PIN), runs="ram"):
        rod("steel", (-.080, 0, 0), (.080, 0, 0), .0235, 24)
        top = [(.405, -.112), (.250, -.106), (.120, -.080), (.075, -.070)]
        low = [(.405, -.168), (.250, -.180), (.120, -.205), (.060, -.212)]
        side = low[::-1] + top
        for s in (-1, 1):
            plate("iron_forged", hull([(0, 0, .044), (-.050, -.125, .012), (.050, -.125, .012)], 10), .018, (s * .050, 0, 0), YZ, edge=.003)
            lathe("iron_forged", [(.0235, 0), (.036, 0), (.036, .010), (.030, .015), (0, .015)], (s * .060, 0, 0), towards((s, 0, 0)), 20)
            shoes(s, -.235, .075)
            for z in (-.125, -.155):
                rivet((s * .390, -.026, z), towards((0, -1, 0)), .010)
                rivet((s * .390, .026, z), towards((0, 1, 0)), .010)
        plate("iron_forged", side + [(-x, z) for x, z in side[::-1]], .052, turn=FRONT, holes=[[(s * a, b) for a, b in ((.115, -.112), (.330, -.125), (.330, -.155), (.115, -.178))][::s] for s in (-1, 1)], edge=.004)
        # the socket: the shank of a tool is held in it by one wedge
        ring_ = [(x * .058, y * .058) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        plate("iron_forged", ring_, .100, (0, 0, -.255), holes=[rect(.071, .071)], edge=.004)
        for z in (-.215, -.298):
            plate("iron_forged", rect(.136, .136), .014, (0, 0, z), holes=[rect(.071, .071)], edge=.003)
        wedge((0, 0, -.258), (0, 1, 0), (1, 0, 0), .190, .030, .012)


def shoes(s, low, high, reach=.407):
    """Bronze shoes round a steel guide, in a forged holder. Heights from the node they belong to."""
    z, h = (low + high) / 2, high - low
    box("iron_forged", (.436 - reach, .078, h), ((.436 + reach) / 2 * s, 0, z), edge=.003)
    box("bronze", (.0065, .052, h + .010), (s * .4395, 0, z), edge=.001)
    for q in (-1, 1):
        box("bronze", (.034, .006, h + .010), (s * .453, q * .0236, z), edge=.001)
        box("iron_forged", (.040, .012, h - .010), (s * .451, q * .0330, z), edge=.002)
        for t in (-1, 1):
            rivet((s * .451, q * .039, z + t * (h / 2 - .035)), towards((0, q, 0)), .008)


# ------------------------------------------------------------------------------------------------ the feed

def sprocket(long, x=0):
    """Chain wheel of twelve teeth with an oak pulley for the leather band on each side."""
    r, roll, line, step = l.R, .0105, [], 2 * pi / 12
    for i in range(12):
        a = i * step
        spots = [(r + roll * math.cos(b), -roll * math.sin(b)) for b in (pi + math.radians(66) * (q - 2) / 2 for q in range(5))]
        line += [(p * math.cos(a) - q * math.sin(a), p * math.sin(a) + q * math.cos(a)) for p, q in spots]
        a += step / 2
        line += [((r + .008) * math.cos(a + q), (r + .008) * math.sin(a + q)) for q in (-.045, .045)]
    with placed((x, 0, 0), Y90):
        plate("iron_forged", line, .010, holes=[circle(.018, 24)], edge=.0012)
    lathe("iron_forged", [(.018, -.036), (.034, -.036), (.034, .036), (.018, .036)], turn=Y90, sides=24)
    for s in (-1, 1):
        a, b = .042, .228
        lathe("oak", [(.020, a), (.112, a), (.120, a + .006), (.120, b - .006), (.112, b), (.105, b - .010), (.050, b - .010), (.044, b + .012), (.020, b + .012)] if s > 0 else
              [(.020, -b - .012), (.044, -b - .012), (.050, -b + .010), (.105, -b + .010), (.112, -b), (.120, -b + .006), (.120, -a - .006), (.112, -a), (.020, -a)], turn=Y90, sides=40)
        for x in (.070, .200):
            tube("iron_forged", (s * x - .007, 0, 0), (s * x + .007, 0, 0), .1207, .117, 40, 0)
        wedge((s * .236, 0, .026), (s, 0, 0), (0, 0, 1), .036, .012, .009)
    a, b = -.540, long
    lathe("steel", [(0, a), (.016, a), (.018, a + .002), (.018, b - .002), (.016, b), (0, b)], turn=Y90, sides=24)
    drive.collar(-.529, 0, 0, (1, 0, 0), .018, .010, .012)
    if long < .6:
        drive.collar(.529, 0, 0, (1, 0, 0), .018, .010, .012)


def pawl_tip():
    """The tip as seen from the pawl's pivot, in the directions of the rocker at angle 0."""
    a = -LEAD - BITE
    return TOOTH * math.cos(a) - PAWL * math.cos(LEAD), TOOTH * math.sin(a) + PAWL * math.sin(LEAD)


def claw(tip, thick=.018):
    """A pawl from its pivot to the tip, drawn in y, z."""
    d = V((tip[0], tip[1])).normalized()
    n = V((-d.y, d.x))
    e = V(tip)
    shape = hull([(0, 0, .0165), (d.x * .025, d.y * .025, .0150)], 8)
    plate("iron_forged", shape, thick, turn=YZ, holes=[circle(.0075, 14)], edge=.002)
    line = [d * .014 + n * .013, d * .014 - n * .013, e - d * .016 - n * .008, e - n * .002, e + n * .005, e - d * .016 + n * .010]
    plate("iron_forged", [p[:] for p in line], thick - .001, turn=YZ, edge=.0015)


FACE = l.ENGAGED - LEAD - BITE          # angle of a tooth's steep side at rest
HOLD = FACE - 7 * 2 * pi / 24           # angle of the tooth on which the second pawl rests


def hold_place():
    a = HOLD + BITE
    return PAWL * math.cos(a), PAWL * math.sin(a)


def feed():
    for name, y in (("south_end", -l.END), ("south", -l.MID), ("north_end", l.END)):
        with moving(f"axle_{name}", (0, y, l.AXLE), runs="axle"):
            sprocket(.540)
    with moving("axle_north", (0, l.MID, l.AXLE), runs="axle"):
        sprocket(.745)
        # the ratchet wheel: 24 teeth, their steep sides look back
        line = []
        for i in range(24):
            a = FACE - 2 * pi * i / 24
            for r, off in ((.0700, .004), (.0890, -.002), (.0880, -.030), (.0700, -.245)):
                line.append((r * math.cos(a + off), r * math.sin(a + off)))
        plate("steel", line[::-1], .022, (RATCHET, 0, 0), YZ, holes=[circle(.018, 24)], edge=.0012)
        lathe("iron_forged", [(.018, RATCHET - .026), (.038, RATCHET - .026), (.038, RATCHET + .026), (.018, RATCHET + .026)], turn=Y90, sides=24)
        wedge((RATCHET, .026, 0), (1, 0, 0), (0, 1, 0), .066, .014, .010)
        drive.collar(.736, 0, 0, (1, 0, 0), .018, .012, .010)
    # rocker: at angle 0 its arm points north
    with moving("feed_rocker", (0, l.MID, l.AXLE), runs="rocker"):
        x = .664
        py, pz = PAWL * math.cos(LEAD), -PAWL * math.sin(LEAD)
        shape = hull([(0, 0, .036), (l.ARM, 0, .018)], 10)
        plate("iron_forged", shape, .014, (x, 0, 0), YZ, holes=[circle(.026, 24)], edge=.002)
        plate("iron_forged", hull([(0, 0, .034), (py, pz, .016)], 10), .012, (x - .0125, 0, 0), YZ, holes=[circle(.026, 24)], edge=.002)
        lathe("bronze", [(.0184, -.030), (.027, -.030), (.027, .034), (.0184, .034), (.0184, -.030)], (x + .006, 0, 0), Y90, 24)
        rod("steel", (x, l.ARM, 0), (.726, l.ARM, 0), .0105, 16)
        lathe("iron_forged", [(.010, 0), (.018, 0), (.018, .007), (0, .009)], (.718, l.ARM, 0), Y90, 16)
        rod("steel", (x, py, pz), (RATCHET - .016, py, pz), .0072, 14)
        lathe("iron_forged", [(0, -.008), (.013, -.007), (.013, 0), (.006, 0)], (RATCHET - .011, py, pz), Y90, 14)
    with moving("feed_pawl", (0, l.MID, l.AXLE), runs="pawl"):
        with placed((RATCHET, 0, 0)):
            claw(pawl_tip())
    y, z = hold_place()
    with moving("feed_catch", (0, l.MID + y, l.AXLE + z), runs="catch"):
        with placed((RATCHET, 0, 0)):
            claw((TOOTH * math.cos(HOLD) - y, TOOTH * math.sin(HOLD) - z))
    # what holds the second pawl: a forged foot on the bed, a spring of steel on its back
    y += l.MID
    z += l.AXLE
    plate("iron_forged", [(-.040, .955), (.040, .955), (.030, .962), (.016, z - .004), (.012, z + .012), (-.012, z + .012), (-.016, z - .004), (-.030, .962)], .012, (.560, y, 0), YZ, edge=.002)
    box("iron_forged", (.090, .084, .010), (.520, y, .960), edge=.002)
    for q in (-1, 1):
        bolt((.488, y + q * .026, .965), None, .015)
    rod("steel", (.556, y, z), (RATCHET + .014, y, z), .0072, 14)
    lathe("iron_forged", [(.006, 0), (.013, 0), (.013, .006), (0, .008)], (RATCHET + .011, y, z), Y90, 14)
    # feed rod: from the strap round the eccentric down to the rocker
    y, z, _ = l.feed_rod(0)
    with moving("feed_rod", (ROD_X, y, z), runs="feed_rod"):
        lathe("bronze", [(.1275, -.011), (.138, -.011), (.138, .011), (.1275, .011), (.1275, -.011)], turn=Y90, sides=48)
        for s in (-1, 1):
            half = [(.160 * math.cos(a), .160 * math.sin(a)) for a in (.03 + (pi - .06) * i / 20 for i in range(21))]
            inner = [(.1375 * math.cos(a), .1375 * math.sin(a)) for a in (.035 + (pi - .07) * i / 20 for i in range(20, -1, -1))]
            ears = [(-.160, .024), (-.192, .024), (-.192, .004)]
            shape = [(.192, .004), (.192, .024), (.160, .024)] + half[3:-3] + ears + inner
            plate("iron_forged", [(a * s, b * s) for a, b in shape], .022, turn=YZ, edge=.002)
        for q in (-1, 1):
            rod("iron_forged", (0, q * .176, -.034), (0, q * .176, .036), .0060, 10)
            for t in (-1, 1):
                nut((0, q * .176, t * .024), towards((0, 0, t)), .013)
        L = l.FEED_ROD
        line = [(.034, -.154), (.020, -.200), (.013, -.34), (.0125, -L / 2), (.013, .20 - L), (.018, .020 - L)]
        plate("iron_forged", line + [(-a, b) for a, b in line[::-1]], .018, turn=YZ, edge=.003)
        for h in (-L * .36, -L * .68):                           # forged swellings
            box("iron_forged", (.026, .034, .020), (0, 0, h), edge=.004)
        plate("iron_forged", circle(.030, 24, (0, -L)), .022, turn=YZ, holes=[circle(.0160, 18, (0, -L))], edge=.002)
        lathe("bronze", [(.0107, -.013), (.0165, -.013), (.0165, .013), (.0107, .013), (.0107, -.013)], (0, 0, -L), Y90, 18)
    bands()
    chain_()


def bands():
    """Leather bands over the pulleys; leather looks the same everywhere, so they need no movement of their own."""
    r = .1246
    for s in (-1, 1):
        a, b = l.MID, l.END
        line = [(s * a + (r * math.sin(t)) * s, r * math.cos(t)) for t in (pi + pi * i / 12 for i in range(13))]
        line += [(s * b + (r * math.sin(t)) * s, r * math.cos(t)) for t in (pi * i / 12 for i in range(13))]
        for t in (-1, 1):
            sweep("leather", [(t * .135, y, l.AXLE + z) for y, z in line], rect(.180, .0074), closed=True)


def piece(outer):
    """One link, its middle at 0, y the way it runs."""
    x, h = (.0165 if outer else .0118), l.LINK / 2
    for s in (-1, 1):
        plate("iron_forged", hull([(-h, 0, .0100), (h, 0, .0100)], 2), .0042, (s * x, 0, 0), YZ, edge=0)
    if outer:
        for y in (-h, h):
            lathe("steel", [(0, -.0205), (.0045, -.0205), (.0045, .0205), (0, .0205)], (0, y, 0), Y90, 8)
    else:
        for y in (-h, h):
            lathe("steel", [(0, -.0095), (.0092, -.0095), (.0092, .0095), (0, .0095)], (0, y, 0), Y90, 10)


def put(s):
    y, z, t = l.link(s)
    return at((0, y, z), turned(t))


def stiff():
    """Links that stay on one of the two straight runs for a whole step, and those that go round an end."""
    a, b = l.fed(0) * 2, l.fed(2 * pi) * 2
    half = l.LINKS // 2
    top = range(math.ceil(-a), math.floor(half - 7 - b) + 1)
    back = range(half + math.ceil(-a), half + math.floor(half - 7 - b) + 1)
    known = {i % l.LINKS for i in (*top, *back)}
    return top, back, [i for i in range(l.LINKS) if i not in known]


def chain_():
    top, back, single = stiff()
    start = l.fed(0) * l.STEP
    for name, run, way in (("feed_chain_top", top, 1), ("feed_chain_back", back, -1)):
        with moving(name, (0, 0, 0), runs="chain", way=way):
            for outer in (0, 1):
                before = len(parts)
                piece(outer)
                mine = [parts.pop() for _ in range(len(parts) - before)]
                for thing, node in mine:
                    for i in run:
                        if i % 2 == outer:
                            new = bpy.data.objects.new(thing.name, thing.data)
                            bpy.context.scene.collection.objects.link(new)
                            new.matrix_world = put(i * l.LINK + start) @ thing.matrix_world
                            parts.append((new, node))
    for n, i in enumerate(single):
        with moving(f"feed_link_{n + 1}", put(i * l.LINK + start).translation, runs="link", number=i):
            piece(i % 2)
    for k in range(l.DOGS):
        with moving(f"feed_dog_{k + 1}", (0, 0, 0), runs="dog", number=k):
            h = l.LINK / 2
            plate("steel", [(-.030, .009), (h - .001, .009), (h, .011), (h, .030), (h - .003, .031), (h - .010, .031), (-.030, .013)], .044, turn=YZ, edge=.0015)
