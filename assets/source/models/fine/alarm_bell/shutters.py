"""The eye below the bell: a level ring with twelve shutters of bronze, the same as the iris of the raid gate.

The ring hangs at z 4.62 on four forged brackets between the legs, below the lowest point the swinging bell reaches
(z 5.01). The middle line of every shutter is an arc as round as the circle of their pins: turned by 60 degrees round its pin a
shutter lies on that circle, and the way is free, 1.9 m wide. A small pinion sits on every pin; all twelve are turned
by one toothed ring, and this by a shaft that comes up from the works.

In the states ready and felted they are shut, in `ringing` they open once.
"""
from parts.shared import *
from alarm_bell.light import gear, rivet
from alarm_bell.frame import LEG, out
from alarm_bell.light import slim

Z = 4.62
PINS = 1.20                                 # circle of the pins
M, RING_T, PIN_T = .02, 108, 12             # toothed ring and pinions: 1.08 + .12
SHAFT = 3 * pi / 4                          # where the shaft from the works comes up
SWING = -60
LOW = -.130                                  # the shutters lie under the ring, each dipping from its pin, so that it passes under the next pin
TILT = (math.radians(-2.2), math.radians(-1.84))


def blade():
    """Seen from its pin, the middle of the ring lies in the west."""
    c = V((-PINS / 2, -PINS * math.sqrt(3) / 2))

    def point(t, w):
        a = pi / 3 + pi / 3 * t
        return c.x + (PINS + w) * math.cos(a), c.y + (PINS + w) * math.sin(a)

    def half(t):
        far = pi / 6 * (1 - max(0, t))
        w = 2 * PINS * math.sin(far) * pi / 6 * math.cos(far) * .50          # shut, they meet edge to edge
        return w * (1 if t >= 0 else math.sqrt(max(0, 1 - (t / .16) ** 2)))
    ts = [-.16, -.14, -.10, -.05] + [i / 14 for i in range(14)] + [.975]
    outline = [point(t, half(t)) for t in ts] + [point(t, -half(t)) for t in reversed(ts)]
    tilt = turned(*TILT, 0)
    plate("bronze", flat(outline)[::-1], .007, (0, 0, LOW), tilt, edge=.0015, rounds=1)
    with placed((0, 0, LOW), tilt):                    # below, where one looks up at it: a rib, a gilded edge, a pierced eye
        for w0, big, surface in ((0, .0055, "bronze"), (-.80, .004, "gold"), (.80, .004, "gold")):
            sweep(surface, [(*point(t, w0 * half(t)), -.0045) for t in ([i / 14 for i in range(14)] if not w0 else [.03 + i / 14 for i in range(13)])], big, round_=0)
        for t in (.12, .30, .48):
            lathe("gold", [(.016, 0), (.016, .003), (.008, .005), (0, .006)], (*point(t, .42 * half(t)), -.0035), turned(pi), sides=12)
            lathe("gold", [(.016, 0), (.016, .003), (.008, .005), (0, .006)], (*point(t, -.42 * half(t)), -.0035), turned(pi), sides=12)
    lathe("bronze", [(0, LOW - .009), (.030, LOW - .008), (.046, LOW - .004), (.050, LOW), (.050, -.044), (0, -.044)], sides=24)


def pinion():
    rod("steel", (0, 0, -.050), (0, 0, .088), .020, 20)
    gear("gold", PIN_T, M, .024, (0, 0, .036), spokes=0, bore=.019, hub=.055, phase=pi / PIN_T)
    nut((0, 0, .062), size=.034, surface="steel")


def pins(start=0):
    return [(i, i * pi / 6 + start) for i in range(12)]


def ring():
    """What stands still: the round frame, its lower plate that holds the pins, a graceful outer ring."""
    with placed((0, 0, Z)):
        lathe("bronze", [(1.150, -.036), (1.440, -.036), (1.440, -.022), (1.150, -.022), (1.150, -.036)], sides=96, edge=.003, rounds=1)
        lathe("steel", [(1.405, -.036), (1.440, -.036), (1.446, -.024), (1.446, .050), (1.440, .062), (1.405, .062), (1.405, -.036)], sides=96, edge=.003, rounds=1)
        for z, r in ((-.022, 1.449), (.052, 1.449)):
            lathe("gold", [(r - .006, z - .013), (r + .004, z - .008), (r + .007, z), (r + .004, z + .008), (r - .006, z + .013)], sides=96)
        for i in range(36):                             # a row of small pointed arches in relief round the outside
            a = (i + .5) * pi / 18
            if i % 3 == 1:
                rivet((1.446 * math.cos(a), 1.446 * math.sin(a), .014), towards((math.cos(a), math.sin(a), 0)), .012)
        for _, a in pins(pi / 12):                      # rollers on which the toothed ring lies
            c = V((math.cos(a), math.sin(a), 0))
            if abs(a - SHAFT) < .01:
                continue
            lathe("steel", [(0, -.024), (.026, -.024), (.026, .010), (.034, .012), (.034, .022), (.022, .028), (0, .028)], c * 1.178, sides=20, edge=.0015)
        for _, a in pins():                             # a cock over every pinion, from the frame to the pin
            with placed((0, 0, .076), turned(0, 0, a)):
                shape = [(1.410, -.055), (1.410, .055), (1.360, .038), (1.25, .030)] + [(PINS + .038 * math.cos(t), .038 * math.sin(t)) for t in (pi / 2 + .5 + (pi - 1.0) * q / 8 for q in range(9))] + [(1.25, -.030), (1.360, -.038)]
                plate("steel", flat(shape)[::-1], .010, holes=[circle(.018, 16, (PINS, 0))], edge=.002, rounds=1)
                box("steel", (.022, .080, .066), (1.394, 0, -.036), edge=.002, rounds=1)
                rivet((1.385, .030, .005), None, .009)
                rivet((1.385, -.030, .005), None, .009)
    for i in range(4):                                  # brackets from the legs
        a = pi / 4 + i * pi / 2
        leg = out(Z) * math.sqrt(2) - .155
        with placed((0, 0, 0), turned(0, 0, a)):
            line = quarter(leg - 1.44, .62)[0]
            forked = i == 1                             # the north-western arm is in two flats, the bell rope runs between
            for q in (-.038, .038) if forked else (0,):
                sweep("steel", [(leg - x, q, Z - .045 + y) for x, y in line], rect(.020, .022 if forked else .060), edge=.003, rounds=1)
                beam("steel", (1.44, q, Z + .0), (leg + .02, q, Z + .0), .022 if forked else .056, .036, edge=.004)
            for z in (Z - .01, Z - .60):                # shoes round the inner corner of the leg
                for t in (-1, 1):
                    with placed((out(z) * math.sqrt(2), 0, z), turned(0, 0, pi + t * pi / 4)):
                        box("steel", (.010, .215, .22), (LEG / 2 + .007, 0, 0), turned(0, .11), edge=.003, rounds=1)
                        for q in (-.06, .06):
                            for w in (-.065, .065):
                                rivet((LEG / 2 + .012 + .11 * w, q, w), towards((1, 0, 0)), .012)


def toothed_ring():
    """Outer teeth, two hoops, twelve small pointed windows between them."""
    gear_ = [(q * math.cos(a), q * math.sin(a)) for i in range(RING_T) for f, q in
             ((-.62, 1.055), (-.50, 1.074), (-.36, 1.089), (-.22, 1.10), (.22, 1.10), (.36, 1.089), (.50, 1.074), (.62, 1.055)) for a in (2 * pi * i / RING_T + pi / RING_T * f,)]
    plate("steel", gear_, .022, (0, 0, .036), holes=[circle(1.005, 96)], edge=.002, rounds=1)
    lathe("gold", [(1.012, .046), (1.030, .046), (1.030, .052), (1.012, .052), (1.012, .046)], sides=96)


def iris(name, **extras):
    with moving("shutter_ring" + name, (0, 0, Z), **extras):
        toothed_ring()
    for i, a in pins():
        with moving(f"shutter_{i + 1}{name}", (PINS * math.cos(a), PINS * math.sin(a), Z), turned(0, 0, a), **extras):
            blade()
            pinion()


@slim()
def make():
    ring()
    iris("", state="ready felted")
