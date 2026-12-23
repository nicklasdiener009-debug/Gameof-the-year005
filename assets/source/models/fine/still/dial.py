"""The dial of twelve flasks under the worm. It lies level round the tower and steps on like the hand of a clock.

The upright shaft beside the tower turns once in two rounds of the main shaft and carries an arm with one pin. The pin
enters a slot of the star, takes it a twelfth of a round further and leaves it; the round shield on the same shaft then
lies in a hollow of the star and holds it still. So the wheel rests for 7 twelfths of the time and moves for 5.
The way of the star follows from these places and nothing else, see `stepped`.

At -45 degrees the worm drips into a flask. Half a round later, at 135 degrees, the roller on the flask's crank has climbed
the fixed rail and has tipped the flask over the funnel of the way out; on the next step it comes upright again.
Eight cone rollers on the tower's beam carry the wheel, its hub ring runs round the stem.

Nodes that are no wheels: flask_i and fill_i go round with the dial and tip, fill_i also rises; drop and pour fall. See
moves.py, which takes all its curves from here.
"""
from still.common import *

N = 12
CENTRE = 1.50                           # from the tower's middle to the driver's shaft, which stands in the south
PIN_R = CENTRE * math.sin(pi / N)
STAR = CENTRE * math.cos(pi / N)
PIN = .030
Z_STAR, Z_WHEEL, Z_HANG = 3.42, 3.535, 3.60     # the star, the arms above it, the trunnions of the flasks
HANG = 2.15                             # radius on which they hang
FULL, TIP = rad(-45), rad(135)          # under the worm, over the funnel
OVER = rad(128)
CRANK = .535                            # trunnion to roller: longer than the flask reaches, so no flask meets the rail
LEAN = -OVER / 2                        # the crank leans out, so that the rail stays under the wheel's arms
FUNNEL = TOWER + polar(2.52, TIP)
WAY = -1 if DRIVER > 0 else 1           # the dial turns against its driver


def stepped(T):
    """Steps the dial has made after T rounds of the main shaft: at T 0 it rests, at T 1 it is half way through a step."""
    x = T * abs(DRIVER)
    whole = math.floor(x)
    a = 2 * pi * (x - whole - .5)
    if abs(a) >= pi / 2 - pi / N:
        return whole + (0 if a < 0 else 1)
    b = math.atan2(PIN_R * math.sin(a), CENTRE - PIN_R * math.cos(a))
    return whole + .5 + b / (2 * pi / N)


def tipped(step):
    """How far a flask is tipped, 0 to 1, that stands `step` steps after the worm's place."""
    d = abs((step - N / 2 + N / 2) % N - N / 2)
    return smooth(.92, .10, d) if d < .92 else 0.0


def smooth(a, b, x):
    t = min(1, max(0, (x - a) / (b - a)))
    return t * t * (3 - 2 * t)


def flask_place(step):
    """Place of a flask that has made so many steps since it stood under the worm: its trunnion, x outwards."""
    a = FULL + WAY * step * 2 * pi / N
    return at(polar(HANG, a, Z_HANG), turned(0, 0, a)) @ turned(0, OVER * tipped(step), 0)


# ------------------------------------------------------------------------------------------------ the wheel

def star_outline():
    """Twelve slots, and between them hollows for the shield. A slot stands half a step beside the line of the shafts."""
    out = []
    shield = CENTRE - STAR * .985 + .055
    first = -pi / 2 - pi / N
    for i in range(N):
        a = first + 2 * pi * i / N
        c, s = V((math.cos(a), math.sin(a))), V((-math.sin(a), math.cos(a)))
        deep = CENTRE - PIN_R - PIN - .004
        w = PIN + .002
        out += [tuple(c * STAR - s * (w + .012)), tuple(c * (STAR - .02) - s * w)]
        out += [tuple(c * (deep + PIN) + s * w * math.sin(t) - c * w * math.cos(t)) for t in (-pi / 2 + pi * k / 8 for k in range(9))]
        out += [tuple(c * (STAR - .02) + s * w), tuple(c * STAR + s * (w + .012))]
        b = a + pi / N
        m = V((math.cos(b), math.sin(b))) * CENTRE
        half = 1.9
        n = 10
        for k in range(n + 1):           # against the hollow's own middle, so that the outline keeps its way
            t = b + pi + half - 2 * half * k / n
            p = m + V((math.cos(t), math.sin(t))) * SHIELD
            if p.length < STAR * .985 and abs(((math.atan2(p.y, p.x) - b + pi) % (2 * pi)) - pi) < pi / N - (w + .035) / STAR:
                out.append(tuple(p))
    return out


SHIELD = .285                           # radius of the shield and of the hollows


def ordered(points):
    """Points of an outline round the middle whose hollows were drawn against its way."""
    return points


def wheel():
    with moving("dial", (0, 0, Z_WHEEL), spin="z", ratio=round(WAY * abs(DRIVER) / N, 6), steps=N):
        with placed((0, 0, -Z_WHEEL)):
            outline = star_outline()
            plate("iron_forged", outline, .040, (0, 0, Z_STAR), holes=[circle(.985, 64)], edge=.004)
            lathe("bronze", [(.985, Z_STAR - .034), (1.030, Z_STAR - .034), (1.030, Z_STAR + .020), (1.045, Z_STAR + .024), (1.045, Z_WHEEL + .040), (1.020, Z_WHEEL + .055), (.985, Z_WHEEL + .055), (.985, Z_STAR - .034)], sides=72)
            r = 1.60                    # inside the reach of a tipping flask's foot: the outer ring, moulded, with a toothed lower edge like a crown
            lathe("bronze", [(r - .045, Z_WHEEL - .020), (r + .045, Z_WHEEL - .020), (r + .055, Z_WHEEL - .010), (r + .055, Z_WHEEL + .012), (r + .040, Z_WHEEL + .020), (r + .034, Z_WHEEL + .040), (r - .034, Z_WHEEL + .040), (r - .045, Z_WHEEL + .028), (r - .045, Z_WHEEL - .020)], sides=96)
            for i in range(N):
                a = FULL + 2 * pi * i / N
                with placed(turn=turned(0, 0, a)):
                    # a forked arm: two bars that part like a pointed arch and take the flask between them
                    plate("iron_forged", [(1.03, -.045), (1.20, -.024), (1.40, -.020), (r, -.036), (r, .036), (1.40, .020), (1.20, .024), (1.03, .045)], .026, (0, 0, Z_WHEEL + .012), edge=.004)
                    for s in (-1, 1):
                        # it parts on the ring itself, so that the flask can swing through between the two
                        path = [(r, s * .02, Z_WHEEL + .02), (r, s * .262, Z_WHEEL + .02), (HANG - .08, s * .262, Z_HANG), (HANG + .05, s * .262, Z_HANG)]
                        for a_, b_ in zip(path, path[1:]):
                            beam("iron_forged", a_, b_, .020, .042, edge=.002)
                        bush((HANG, s * .262, Z_HANG), Y, .013, .034, .013)
                    bolt((1.09, 0, Z_WHEEL + .025), UP, .024)
                    bolt((r, 0, Z_WHEEL + .038), UP, .024)
                    number_plate(i, r)


ROMAN = ("XII", "I", "II", "III", "IIII", "V", "VI", "VII", "VIII", "IX", "X", "XI")


def number_plate(i, r):
    """Between two flasks a small shield of white enamel, leaning outwards, with the number of the hour."""
    with placed(turn=turned(0, 0, pi / N)):
        with placed((r + .050, 0, Z_WHEEL + .030), turned(0, 0, pi / 2) @ turned(rad(-14), 0, 0) @ X90):
            shape = [(x * 1.4, z * 1.35) for x, z in ((-.085, 0), (.085, 0), (.098, .10), (.080, .185), (0, .262), (-.080, .185), (-.098, .10))]
            plate("bronze", shape, .014, edge=.003)
            plate("enamel_white", [(x * .86, .016 + z * .87) for x, z in shape], .008, (0, 0, .008), edge=.002)
            word = ROMAN[i]
            wide = {"I": .033, "V": .066, "X": .066}
            x = -sum(wide[c] for c in word) / 2
            for c in word:
                m = x + wide[c] / 2
                x += wide[c]
                for a, b in {"I": ((0, 0),), "V": ((-.026, 0), (.026, 0)), "X": ((-.024, .024), (.024, -.024))}[c]:
                    beam("iron_forged", (m + a, .218, .0125), (m + b, .082, .0125), .014, .005, edge=0)
        beam("bronze", (r - .02, 0, Z_WHEEL + .035), (r + .078, 0, Z_WHEEL + .14), .012, .030, edge=.002)


def flask_line(grow=0.0):
    return [(0, -.44), (.085, -.437), (.150, -.405), (.192, -.340), (.205, -.260), (.192, -.180), (.150, -.110), (.095, -.055), (.066, .000), (.060, .070), (.060, .150), (.082, .185)]


def flask(i):
    """A blown flask in a bronze collar with two pins; on the south pin a crank with a roller for the rail."""
    place = flask_place(i)
    with moving(f"flask_{i}", place.translation, place.to_3x3().to_4x4(), step=i):
        lathe("glass_clear", flask_line(), sides=24)
        lathe("bronze", [(.086, -.045), (.080, -.020), (.072, .0), (.080, .022), (.092, .026), (.092, -.030), (.104, -.046), (.086, -.045)], sides=24)
        lathe("bronze", [(.060, .150), (.068, .150), (.088, .183), (.088, .192), (.080, .192), (.060, .158), (.060, .150)], sides=20)
        for k in range(4):              # slim straps down to a foot ring
            a = pi / 4 + pi / 2 * k
            sweep("bronze", [polar(r + .005, a, z) for r, z in flask_line()[2:9]], [(-.010, -.002), (.010, -.002), (.010, .003), (-.010, .003)])
        lathe("bronze", [(.070, -.462), (.120, -.458), (.126, -.446), (.126, -.420), (.118, -.418), (.080, -.442)], sides=24)
        for s in (-1, 1):
            rod("bronze", (0, s * .085, 0), (0, s * .290, 0), .0125, 12)
        with placed((0, -.292, 0), turned(0, LEAN, 0)):
            plate("iron_forged", drive.hull([(0, 0, .024), (0, -CRANK, .014)], 5), .010, (0, 0, 0), X90, edge=.002)
        roller = turned(0, LEAN, 0) @ V((0, 0, -CRANK))
        rod("bronze", roller + V((0, -.294, 0)), roller + V((0, -.328, 0)), .017, 14)
    with moving(f"fill_{i}", (place @ V((0, 0, -.425))), place.to_3x3().to_4x4(), step=i, height=.30):
        lathe("liquid", [(0, 0), (.082, .003), (.142, .034), (.182, .092), (.193, .165), (.182, .236), (.158, .285), (.150, .287), (0, .285)], sides=20)


def rail_point(step):
    """A point of the rail, where the roller of the flask at this step lies against it, and the flask's trunnion there."""
    place = flask_place(step)
    lean = turned(0, LEAN, 0)
    c = place @ (lean @ V((0, 0, -CRANK)) + V((0, -.311, 0)))
    # beside the roller, across the crank, on the side that pushes
    return c + place.to_3x3() @ (lean @ V((-1, 0, 0))) * .029, place


def rail():
    """The fixed rail: it follows the roller, so that the flask must tip. Carried by two posts beside the funnel."""
    points = [rail_point(N / 2 - 1.5 + 3.0 * k / 40)[0] for k in range(41)]
    sweep("steel", points, .011, round_=0)
    for k in (8, 32):
        p, place = rail_point(N / 2 - 1.5 + 3.0 * k / 40)
        axis = place @ V((0, -.311, 0))
        under = p + (p - axis).normalized() * .09           # out of the way of the cranks
        foot = polar(math.hypot(under.x, under.y) + .08, math.atan2(under.y, under.x))
        top = V((foot.x, foot.y, under.z - .14))
        rod("iron_forged", foot + Z * .10, top, .022, 12)
        lathe("stone_cut", [(0, 0), (.13, 0), (.13, .07), (.10, .10), (0, .10)], foot, sides=16)
        sweep("iron_forged", bowed([top, top.lerp(under, .5) + Z * .03, under, p + (under - p) * .1], 5), .013, round_=0)
        ring_on(top - Z * .10, Z, .022, .05, .012, "bronze", sides=16)


def funnel():
    """The way out: a copper funnel over which the flasks tip. Its pipe goes on in pipes.py."""
    with placed(FUNNEL - TOWER):
        lathe("copper", [(.075, 2.60), (.085, 2.70), (.14, 2.79), (.27, 2.91), (.330, 3.00), (.345, 3.06), (.360, 3.065), (.362, 3.05), (.345, 2.99), (.285, 2.895), (.155, 2.77), (.105, 2.69), (.100, 2.60)][::-1], sides=36)
        lathe("bronze", [(.340, 3.045), (.362, 3.040), (.372, 3.055), (.366, 3.075), (.345, 3.080), (.335, 3.065)], sides=36)
        lathe("liquid", [(.105, 2.76), (0, 2.755)], sides=20)


def driver():
    """The upright shaft with the pin's arm and the shield, its lower bevel wheel on the way from the main shaft."""
    y = -CENTRE
    with moving("dial_driver", (0, y, SHAFT), spin="z", ratio=DRIVER):
        with placed((0, 0, -SHAFT)):
            eight("iron_forged", (0, 0, SHAFT + .07), (0, 0, Z_STAR + .085), .034)
            bevel("bronze", 24, 24, .012, (0, 0, SHAFT), (0, 0, 1), (0, 1, 0), bore=.034, hub=.064)
            # at rest the pin points away from the star; the shield is cut away where the star's corners pass
            q = -pi / 2
            cutaway = [polar(SHIELD - .003, q + pi + t) for t in (1.30 + (2 * pi - 2.6) * k / 40 for k in range(41))]
            inner = [polar(.12, q + pi + t) for t in (-1.0 + 2.0 * k / 8 for k in range(9))]
            plate("bronze", [p[:2] for p in cutaway + inner], .032, (0, 0, Z_STAR), edge=.003)
            with placed((0, 0, Z_STAR - .044), turned(0, 0, q)):
                plate("iron_forged", [(-.13, -.036), (-.08, -.050), (.06, -.045), (PIN_R - .06, -.024), (PIN_R, -.040), (PIN_R + .038, -.018), (PIN_R + .038, .018), (PIN_R, .040), (PIN_R - .06, .024), (.06, .045), (-.08, .050), (-.13, .036)], .030, edge=.004)
                rod("steel", (PIN_R, 0, 0), (PIN_R, 0, .068), PIN - .002, 20)
                lathe("iron_forged", [(0, -.05), (.052, -.05), (.056, -.04), (.056, -.016), (0, -.016)], sides=20)
            drive.collar(0, 0, SHAFT + .55, (0, 0, 1), .034, .026, .013)
    # its bearings: a bracket on the well's rim, another under the beam of the stem
    for z, out in ((RIM_, 1.10), (3.10, .96)):
        length = CENTRE - out
        with placed((0, 0, z)):
            bush((0, y, 0), Z, .035, .07, .024)
            for s in (-1, 1):
                sweep("iron_forged", bowed([(s * .16, -out + .02, 0), (s * .12, -out - length * .35, 0), (s * .055, -out - length * .75, 0), (s * .045, y, 0)], 4), rect(.040, .014), edge=.002)


RIM_ = 1.84


def rollers():
    for i in range(8):
        a = pi / 4 * i + pi / 8
        with placed(turn=turned(0, 0, a)):
            with moving(f"dial_roller_{i}", (1.007, 0, Z_STAR - .034 - .052), towards((1, 0, 0)), spin="z", ratio=round(-WAY * abs(DRIVER) / N * 1.007 / .050, 5), steps=N):
                lathe("steel", [(0, -.026), (.050, -.026), (.050, .026), (0, .026)], sides=18)
                lathe("bronze", [(0, .026), (.022, .026), (.022, .036), (0, .040)], sides=12)
            z = Z_STAR - .086
            for s in (-1, 1):
                box("iron_forged", (.090, .012, .12), (1.0, s * .064, z - .020), edge=.003)
            box("iron_forged", (.10, .14, .014), (.985, 0, z - .075), edge=.003)
            rod("steel", (1.007 - .06, 0, z), (1.007 + .05, 0, z), .010, 8)


def hand():
    """A fixed hand on the stem that points at the hour that has come, looking south-west to whoever walks up."""
    a = rad(-120)
    with placed(turn=turned(0, 0, a)):
        path = bowed([(.80, 0, 4.08), (1.05, 0, 4.19), (1.40, 0, 4.22), (1.66, 0, 4.13)], 5)
        drawn("bronze", path, rect(.012, .040), lambda t: 1.1 - .4 * t, edge=.002)
        line = [(0, 0), (.055, .07), (.026, .10), (.040, .15), (0, .23), (-.040, .15), (-.026, .10), (-.055, .07)]
        plate("bronze", line, .012, (1.66, 0, 4.135), turned(0, rad(118), 0) @ turned(0, 0, -pi / 2), edge=.002)
        lathe("bronze", [(0, 0), (.075, 0), (.075, .015), (.045, .030), (.030, .05), (0, .05)], (.775, 0, 4.08), towards(X), 20)


def drops():
    top = 4.13
    with moving("drop", tuple(polar(HANG, FULL, top)), fall=.62):
        lathe("liquid", [(0, -.030), (.014, -.022), (.018, -.008), (.013, .006), (.005, .022), (0, .034)], sides=10)
    # what runs out of the tipped flask: from its mouth down into the funnel
    mouth = flask_place(N / 2) @ V((0, 0, .185))
    end = FUNNEL - TOWER + V((0, 0, 2.80))
    start = V((end.x, end.y, mouth.z - .02))
    with moving("pour", tuple(end), length=round(start.z - end.z, 4)):
        lathe("liquid", [(0, 0), (.030, 0), (.022, (start.z - end.z) * .5), (.034, start.z - end.z), (0, start.z - end.z)], sides=12)


def make():
    with placed(TOWER):
        wheel()
        for i in range(N):
            flask(i)
        rail()
        driver()
        rollers()
        hand()
        drops()
    with placed(TOWER):
        funnel()


from still.slim import lighten  # noqa: E402
make = lighten(make)
