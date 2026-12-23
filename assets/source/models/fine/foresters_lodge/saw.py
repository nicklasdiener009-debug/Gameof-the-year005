"""The saw: a frame that runs up and down between the legs of a pointed oak arch, and the bed that feeds it.

The crank below (body.py) turns three times as fast as the shaft and lifts the frame by its rod. An arm on the frame's link
rocks a ratchet; its shaft carries two pinions that draw the bed north, tooth by tooth, into the blade. A weight on a
rope draws the bed back. In the south the cup on the bevel shaft takes hold of the cone on the fifth roller, a strap
hands its turning on to the others, and they carry the trunk west until it touches the stop. The west end of the bed
is hinged: at the end of the cut its tail runs up on a wedge, so it tips the log over onto the ramp.
"""
from foresters_lodge.common import *

HALF = .580                                 # from the middle of the frame to the inside of its posts
POST, SLIM = .060, .070
TOP = 1.180                                 # upper beam above the pin
LEG = .120                                  # width of the arch's legs along y, they are .14 thick
ARMS = (-.290, .345)                        # the two long beams of the bed, seen from its middle
ARM = 1.2125                                # their height
E1, W1 = 2.170, -.300                       # ends of the bed
RAILS = (.830, 2.095)                       # x of the rails below it


def make():
    guide()
    frame()
    rod_()
    bed()
    rollers()
    tipper()
    rails()
    feed()
    calm()


def guide():
    """The pointed arch: its legs stand on stone, iron lips on them keep the frame in its plane."""
    clear, spring, sharp = 2 * (HALF + POST + .008), 2.38, .82
    line = pointed(clear, spring, 14, sharp)
    half = len(line) // 2
    outer = outward(line, LEG)
    low = .222
    for s in (-1, 1):
        inner = [(-clear / 2, low)] + line[:half + 1]
        out = [(-clear / 2 - LEG, low)] + [p for p in outer[:half + 1] if p[0] < -.002]
        crest = out[-1][1] + LEG * .10
        inner[-1] = (-.0012, inner[-1][1])
        shape = inner + [(-.0012, crest)] + out[::-1]
        shape = flat([(-s * y, z) for y, z in shape])
        plate("oak", shape if area(shape) > 0 else shape[::-1], .140, (m.SASH, m.SAW, 0), SIDE, edge=.007, rounds=2, grain=1)
        y = m.SAW + s * (clear / 2)
        for x in (-.060, .060):                             # lips
            box("iron_forged", (.010, .052, 1.62), (m.SASH + x * .84, y - s * .014, 1.52), edge=.002, rounds=1)
        for z in (.80, 1.16, 1.52, 1.88, 2.24):
            for x in (-1, 1):
                nail((m.SASH + x * .070, y + s * .030, z), (x, 0, 0), .016)
                plate("iron_forged", rect(.090, .036), .005, (m.SASH + x * .0725, y + s * .030, z), SIDE, edge=.0015)
        shoe(m.SASH, y + s * LEG / 2, .140, LEG, low, .13)
    # braces up to the collar of the roof's frame, wedge at the tip
    z = tip(clear, spring, sharp)
    plate("iron_forged", [(-.10, z - .16), (0, z - .035), (.10, z - .16), (.13, z - .02), (0, z + .13), (-.13, z - .02)], .008, (m.SASH + .074, m.SAW, 0), SIDE, edge=.002)
    for y, q in ((-.075, -.05), (.075, -.05), (0, .06)):
        rivet((m.SASH + .078, m.SAW + y, z + q), towards((1, 0, 0)), .011)


def frame():
    with own("sash"):
        for z, high in ((0, .090), (TOP, .100)):
            timber("oak", (0, -HALF - POST, z), (0, HALF + POST, z), SLIM, high, .010, .16)
        for s in (-1, 1):
            y = s * (HALF + POST / 2)
            timber("oak", (0, y, .045), (0, y, TOP - .05), SLIM - .008, POST, .009, .10)
            for z in (0, TOP):                              # forged corners
                k = 1 if z else -1
                for x in (-1, 1):
                    shape = [(0, 0), (-.20, 0), (-.225, -.021), (-.20, -.042), (-.052, -.042), (-.042, -.052), (-.042, -.20), (-.021, -.225), (0, -.20)]
                    shape = [(s * p, k * q) for p, q in shape]
                    plate("iron_forged", shape if area(shape) > 0 else shape[::-1], .006, (x * (SLIM / 2 + .003), s * (HALF + POST - .008), z + k * .034), SIDE, edge=.0015, rounds=1)
                    for p, q in ((-.17, -.021), (-.021, -.17), (-.021, -.021)):
                        rivet((x * (SLIM / 2 + .006), s * (HALF + POST - .008) + s * p, z + k * .034 + k * q), towards((x, 0, 0)), .008)
        # the blade between two hooks, strained by a wedge above
        x, y0 = m.BLADE - m.SASH, m.TEETH - m.SAW
        low, high, n = .085, TOP - .105, 34
        each = (high - low) / n
        edge_ = [p for i in range(n) for p in ((y0 + .014, low + each * i), (y0, low + each * (i + .35)))] + [(y0 + .014, high)]
        plate("steel", [(y0 + m.DEEP, low), (y0 + m.DEEP, high)] + edge_[::-1], .005, (x, 0, 0), SIDE, edge=0)
        mid = y0 + .052
        for z, k in ((low, 1), (high, -1)):
            for q in (-1, 1):
                plate("iron_forged", [(mid - .036, k * -.050), (mid + .034, k * -.050), (mid + .034, k * .030), (mid, k * .055), (mid - .030, k * .030)][::k], .006, (x + q * .006, 0, z), SIDE, edge=.0015)
            for y in (mid - .018, mid + .018):
                rivet((x - .009, y, z + k * .012), towards((-1, 0, 0)), .008)
        for z, k, beam_ in ((low - .044, -1, 0), (high + .044, 1, TOP)):    # each hook goes round its beam
            up = beam_ + k * (.050 if beam_ else .045)
            line = bent([(x, mid, z), (x, mid, up + k * .012), (.050, mid, up + k * .012), (.050, mid, beam_ - k * .005)], .018, 4)
            sweep("iron_forged", line, rect(.040, .013), edge=.002)
        wedge((-.012, mid, TOP + .053), (0, 1, 0), (0, 0, 1), .150, .040, .012)
        # eye for the rod
        for s in (-1, 1):
            plate("iron_forged", [(-.050, .040), (-.050, -.045), (-.030, -.062), (.030, -.062), (.050, -.045), (.050, .040)], .012, (s * (SLIM / 2 + .006), 0, 0), SIDE, holes=[circle(.020, 20)], edge=.002)
        rod("steel", (-.056, 0, 0), (.056, 0, 0), .020, 20)
        box("iron_forged", (.044, .100, .004), (0, 0, -.047), edge=.001)
        # pin of the ratchet's link
        rod("steel", (.030, m.PIN, 0), (.195, m.PIN, 0), .010, 12)
        lathe("iron_forged", [(.010, 0), (.026, 0), (.026, .008), (.010, .010)], (SLIM / 2, m.PIN, 0), Y90, sides=16)


def rod_():
    with own("rod"):
        # Below an eye round the pin of the crank, above a fork round the lower beam.
        lathe("iron_forged", [(.030, -.026), (.050, -.026), (.050, .026), (.030, .026), (.030, -.026)], turn=Y90, sides=32, edge=.003)
        lathe("bronze", [(.024, -.029), (.034, -.029), (.034, .029), (.024, .029), (.024, -.029)], turn=Y90, sides=28)
        neck = m.ROD - .150
        timber("iron_forged", (0, 0, .046), (0, 0, neck), .024, .040, .006, .03)
        for s in (-1, 1):
            x = s * (SLIM / 2 + .020)
            sweep("iron_forged", bent([(0, 0, neck - .012), (x, 0, neck + .030), (x, 0, m.ROD + .010)], .030, 4), rect(.012, .040), edge=.002)
            plate("iron_forged", circle(.038, 24), .013, (x, 0, m.ROD), SIDE, holes=[circle(.0195, 20)], edge=.002)
        band(.026, .044, .030, (0, 0, neck - .030), .006, nails=False)
        rivet((.0, -.024, .30), towards((0, -1, 0)), .006)


# ------------------------------------------------------------------------------------------------ the bed

def spool():
    """Outline of a roller along its axis: hollow, so that the trunk lies in it."""
    out = []
    for i in range(13):
        y = -.180 + .360 * i / 12
        out.append((m.ROLLER + .86 * (m.THICK - math.sqrt(m.THICK ** 2 - min(abs(y), .105) ** 2)), y))
    return out


LOW = m.REST - m.THICK - m.ROLLER           # axles of the rollers


def rollers():
    for i, x in enumerate(m.ROLLERS):
        with own(f"roller_{i + 1}"):
            line = spool()
            lathe("oak", [(0, -.180)] + line + [(0, .180)], turn=turned(-pi / 2), sides=28)
            for s in (-1, 1):
                r = line[0][0]
                lathe("iron_forged", [(r - .012, s * .172 - .010), (r + .002, s * .172 - .010), (r + .002, s * .172 + .010), (r - .012, s * .172 + .010)], turn=turned(-pi / 2), sides=28)
            for k in range(6):                              # iron teeth bite the bark
                a = pi / 3 * k
                for y in (-.05, .0, .05):
                    rr = m.ROLLER + .86 * (m.THICK - math.sqrt(m.THICK ** 2 - y * y))
                    nail(((rr - .001) * math.cos(a), y, (rr - .001) * math.sin(a)), (math.cos(a), 0, math.sin(a)), .007)
            south = -.560 if i == 4 else -.322
            lathe("steel", [(0, south), (.013, south), (.013, .378), (0, .378)], turn=turned(-pi / 2), sides=16)
            lathe("iron_forged", [(.012, .226), (.034, .226), (.034, .230), (.030, .232), (.030, .262), (.034, .264), (.034, .268), (.012, .268)], turn=turned(-pi / 2), sides=24)
            if i == 4:                                      # the cone
                lathe("iron_forged", [(.012, -.606), (.0480, -.606), (.0640, -.546), (.0640, -.530), (.026, -.520), (.026, -.480), (.012, -.478)], turn=turned(-pi / 2), sides=28)


def bed():
    with own("bed"):
        for y in ARMS:
            timber("oak", (.300, y, ARM), (E1, y, ARM), .050, .085, .008, .05)
            s = -1 if y < 0 else 1
            for x in m.ROLLERS:
                tube("bronze", (x, y - .029, LOW), (x, y + .029, LOW), .021, .0128, 20, edge=.0015)
                plate("iron_forged", hull([(-.036, 0, .010), (0, 0, .027), (.036, 0, .010)], 6), .005, (x, y + s * .0275, LOW), X90, holes=[circle(.0205, 16)], edge=.0015, rounds=1)
                for q in (-.036, .036):
                    rivet((x + q, y + s * .030, LOW), towards((0, s, 0)), .006)
        for x in (.520, 1.185, 2.145):
            timber("oak", (x, ARMS[0], ARM - .010 if x > 2 else 1.150), (x, ARMS[1], ARM - .010 if x > 2 else 1.150), .050, .060 if x > 2 else .040, .007, .06)
        # west arms of iron through the frame, joined at the end, with the stop for the trunk
        for y in ARMS:
            timber("iron_forged", (W1 - .012, y, ARM), (.335, y, ARM), .018, .060, 0, edge=.003)
        for y in ARMS:
            box("iron_forged", (.110, .058, .010), (.350, y, ARM + .046), edge=.002, rounds=1)
            for x in (.32, .38):
                nail((x, y, ARM + .051), (0, 0, 1), .014)
        timber("iron_forged", (W1 - .006, ARMS[0], ARM), (W1 - .006, ARMS[1], ARM), .012, .060, 0, edge=.002)
        # the strap that joins the rollers
        a, b, r = m.ROLLERS[0], m.ROLLERS[-1], .0325
        line = [(a - r * math.sin(t), LOW - r * math.cos(t)) for t in (pi * i / 10 for i in range(11))] + [(b + r * math.sin(t), LOW + r * math.cos(t)) for t in (pi * i / 10 for i in range(11))]
        sweep("leather", [(x, .247, z) for x, z in line], rect(.028, .004), closed=True)
        # racks below, on hangers
        for x in RAILS:
            x += .075
            n, pitch = 38, 2 * pi * m.RACK / 36
            z = m.AXLE[1] + m.RACK
            y0 = m.AXLE[0] - m.START - .345
            teeth = [p for i in range(n) for p in ((y0 + pitch * i, z + .008), (y0 + pitch * (i + .22), z - .007), (y0 + pitch * (i + .45), z - .007), (y0 + pitch * (i + .67), z + .008))]
            top = z + .024
            plate("iron_forged", [(y0 + pitch * n, top), (y0, top)] + teeth, .024, (x, 0, 0), SIDE, edge=0)
            for y in (ARMS[0], ARMS[1] - .035):
                plate("iron_forged", rect(.040, ARM - .040 - top + .02), .008, (x + .014, y, (ARM - .040 + top) / 2), SIDE, edge=.0015)
            for y in (ARMS[0], ARMS[1]):                    # shoes that slide on the rail
                box("bronze", (.050, .060, .012), (x - .075, y, 1.164), edge=.002)
        # guide posts, forged, so that the trunk can't roll off
        for x in (.62, 1.52, 2.10):
            for y in ARMS:
                s = 1 if y > 0 else -1
                sweep("iron_forged", bent([(x, y + s * .030, 1.18), (x, y + s * .030, 1.33), (x, y + s * .065, 1.42)], .06, 5), rect(.026, .010), edge=.002)
        # eye for the rope of the weight
        sweep("iron_forged", [(2.10 + .016 * math.cos(t), ARMS[0] - .040 + .016 * math.sin(t), 1.235) for t in (2 * pi * i / 14 for i in range(14))], .004, closed=True, round_=0)


def tipper():
    """The hinged end: two hollow rollers of oak along the bed, held by a forged frame."""
    with own("tipper"):
        z = LOW - m.HINGE[1]
        for x in (-.180, .150):
            line = [(m.ROLLER + .86 * (m.THICK - math.sqrt(m.THICK ** 2 - min(abs(y), .070) ** 2)), y) for y in (-.18 + .032 * i for i in range(12))]
            lathe("oak", [(0, line[0][1])] + line + [(0, line[-1][1])], (x, -m.HINGE[0], z), turned(-pi / 2), sides=24)
            rod("steel", (x, -m.HINGE[0] - .215, z), (x, -.012, z), .011, 12)
        for y in (-m.HINGE[0] - .205, -.115):
            timber("iron_forged", (-.235, y, z), (.205, y, z), .014, .040, 0, edge=.002)
        for x in (-.232, .202):
            timber("iron_forged", (x, -m.HINGE[0] - .21, z), (x, .012, 0), .012, .036, 0, edge=.002)
            tube("iron_forged", (x - .012, 0, 0), (x + .012, 0, 0), .020, .008, 16, edge=.0015)
        plate("iron_forged", [(-m.HINGE[0] - .060, z - .02), (-m.HINGE[0] + .060, z - .02), (-m.HINGE[0] + .045, z + .16), (-m.HINGE[0] - .045, z + .16)], .008, (-.246, 0, 0), SIDE, edge=.002)
        # the tail with its small wheel, that runs up on the wedge
        sweep("iron_forged", [(-.02, -m.HINGE[0] - .205, z - .01), (-.02, -m.HINGE[0] - .205, z - .160)], rect(.030, .012), edge=.002)
        lathe("bronze", [(.006, -.011), (.030, -.011), (.030, .011), (.006, .011)], (-.02 + .020, -m.HINGE[0] - .205, z - .155), Y90, sides=20)
    with own("bed_pins"):
        rod("steel", (-.250, m.HINGE[0], m.HINGE[1]), (.224, m.HINGE[0], m.HINGE[1]), .0078, 12)


def rails():
    """Two iron rails on oak trestles: the bed's way north and south."""
    y0, y1 = 1.03, 2.34
    for x in RAILS:
        box("iron_forged", (.034, y1 - y0, .020), (x, (y0 + y1) / 2, 1.148), edge=.003, rounds=1)
        timber("oak", (x, y0, 1.098), (x, y1, 1.098), .070, .080, .009, .07)
        for y in (y0 + .10, y1 - .10):
            stack("stone_cut", [(0, 0), (0, .06), (.012, .085)], .19, .19, (x, y, 0), rounds=1)
            timber("oak", (x, y, .085), (x, y, 1.058), .075, .075, .010, .08)
            shoe(x, y, .075, .075, .086, .07, .005)
        for s, y in ((1, y0 + .10), (-1, y1 - .10)):
            brace((x, y + s * .0375, 1.058), (0, s), .30, .36, .050, .050)
        timber("oak", (x, y0 + .10, .30), (x, y1 - .10, .30), .055, .075, .008, .06)
    for y in (y0 + .10, y1 - .10):
        timber("oak", (RAILS[0], y, .44), (RAILS[1], y, .44), .055, .080, .008, .06)
    # the wedge that lifts the tail of the tipping end, on a bracket from the ramp's foot
    foot = m.END - .205                                     # y of the small wheel at the end of the cut
    low = LOW - .155 - .030
    line = [(foot - .20, low - .10), (foot + .10, low - .10), (foot + .10, low + .175), (foot + .05, low + .165), (foot - .055, low + .010), (foot - .20, low - .004)]
    plate("iron_forged", line, .028, (0, 0, 0), SIDE, edge=.003)
    for y in (foot - .16, foot + .07):
        timber("oak", (0, y, .10), (0, y, low - .095), .055, .055, .008, .05)
    # wheel for the rope of the weight
    x = 2.10
    for s in (-1, 1):
        plate("iron_forged", hull([(1.045, 1.105, .030), (.990, 1.190, .020)], 6), .008, (x + s * .020, 0, 0), SIDE, edge=.002)
    lathe("bronze", [(.007, -.014), (.045, -.014), (.045, -.010), (.036, -.004), (.036, .004), (.045, .010), (.045, .014), (.007, .014)], (x, m.PULLEY + .036 + .010, 1.190), Y90, sides=24)
    rod("steel", (x - .028, m.PULLEY + .046, 1.190), (x + .028, m.PULLEY + .046, 1.190), .008, 12)
    with own("bed_rope"):
        cord((x, 0, 0), (x, 0, m.place("bed_rope")[1]), .006, 7)
    with own("weight_rope"):
        cord((x, 0, 0), (x, 0, m.place("weight_rope")[1]), .006, 7)
    with own("bed_weight"):
        lathe("iron_forged", [(0, -.26), (.050, -.26), (.066, -.245), (.070, -.22), (.062, -.06), (.040, -.030), (.014, -.022), (.012, 0), (0, .002)], (x, 0, 0), sides=28)


# ------------------------------------------------------------------------------------------------ the ratchet

def feed():
    y, z = m.AXLE
    x = m.SASH + .16
    with own("feed_shaft"):
        lathe("iron_forged", [(0, x - .040), (.016, x - .040), (.016, 2.215), (0, 2.215)], turn=Y90, sides=16, edge=.002)
        for q in RAILS:
            gear("iron_forged", 36, 2 * m.RACK / 36, .022, (q + .075, 0, 0), Y90, spokes=4, bore=.015, hub=.030, rim=.014)
        n, r = 40, .125
        line = [(q * math.cos(a), q * math.sin(a)) for i in range(n) for d, q in ((0, r), (.80, r - .014)) for a in (2 * pi * (i + d) / n,)]
        with placed((x + .030, 0, 0), Y90):
            plate("iron_forged", line, .016, holes=[[(q * math.cos(t), q * math.sin(t)) for q, t in ((.092, a + .14), (.092, a + .55), (.092, a + .92), (.040, a + .80), (.040, a + .30))] for a in (pi / 3 * i for i in range(6))], edge=.0015, rounds=1)
            lathe("iron_forged", [(.015, -.016), (.030, -.016), (.030, .016), (.015, .016), (.015, -.016)], sides=20)
    with own("ratchet_arm"):
        # its zero lies south of the shaft: the arm points to -y
        arm = hull([(0, 0, .034), (-m.KICK * .55, 0, .016)], 8)
        plate("iron_forged", arm, .012, turn=SIDE, holes=[circle(.0165, 20)], edge=.002)
        timber("iron_forged", (0, -m.KICK * .45, 0), (0, -m.KICK + .012, 0), .012, .026, 0, edge=.002)
        plate("iron_forged", circle(.020, 18), .013, (0, -m.KICK, 0), SIDE, holes=[circle(.0085, 12)], edge=.0015)
        # the pawl falls into the teeth by its own weight
        q = (-.145 * math.cos(.45), .145 * math.sin(.45))
        plate("iron_forged", hull([(-.105, 0, .014), (*q, .012)], 6), .010, (.004, 0, 0), SIDE, edge=.0015)
        plate("bronze", hull([(*q, .013), (q[0] + .050, q[1] + .030, .009), (q[0] + .078, q[1] + .020, .003)], 6), .012, (.030, 0, 0), SIDE, edge=.0015)
        rod("steel", (-.004, *q), (.040, *q), .0065, 10)
    with own("ratchet_link"):
        long = m.LINK
        plate("iron_forged", hull([(0, 0, .018), (0, long, .016)], 8), .010, (-.013, 0, 0), SIDE, holes=[circle(.0105, 12), circle(.0085, 12, (0, long))], edge=.002)
        rod("steel", (-.022, 0, long), (.010, 0, long), .0082, 10)
    for q in (x + .075, 2.0):
        pillow(q, y, z, (1, 0, 0), 0, .0165, .070)
