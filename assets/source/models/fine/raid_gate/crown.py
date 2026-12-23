"""The point of the arch: a round drum with a dial on each side, and the bell over it.

The dial has 24 marks for the hours of the day and one hand; a band of copper marks the hours in which a team may be raided.
The hand is motion="level": the game sends the share of the day that has passed, midnight stands on top. Behind the
pierced dial its small clockwork is seen. The bell hangs in two pointed bows of iron; it rings when a raid begins.

States: ready (the bell hangs still), ringing (it swings, the clapper follows)."""
import kit
from kit import *
from hearth.arcade import leaf, stone, upright, whole
from hearth.drive import stack
from hearth.dial import forged
from raid_gate.drive import facing
from raid_gate.iris import cog, polar, stud
from raid_gate.common import lighten


GROUND = False
DIAL = 7.44                             # height of its middle
FACE = .735                             # face of the dial, from the middle plane
R = .540
BELL = 8.660                            # height of the bell's axle
SOOT = [((0, y, 6.85), .5, .55) for y in (-.6, .6)] + [((0, 0, 8.05), .45, .6)]


def drum():
    """A drum of stone in two rings, cut into the point of the arch; a row of leaves runs round the edge of each face."""
    with placed((0, 0, DIAL)):
        lathe("stone_cut", [(0, -.700), (.545, -.700), (.600, -.700), (.612, -.690), (.614, -.664), (.600, -.646), (.584, -.620), (.578, -.580), (.596, -.560), (.600, -.540), (.590, -.525),
                            (.540, -.500), (.540, .500), (.590, .525), (.600, .540), (.596, .560), (.578, .580), (.584, .620), (.600, .646), (.614, .664), (.612, .690), (.600, .700), (.545, .700), (0, .700)], turn=X90, sides=72)
        for side in (1, -1):
            with placed(turn=facing(side)):
                for i in range(24):
                    a = (i + .5) * pi / 12
                    lathe("stone_cut", [(.022, 0), (.020, .010), (.012, .016), (0, .018)], (*polar(.586, a).xy, .598), towards(polar(.45, a, .9)), 8)


def clock(side):
    with placed((0, 0, DIAL), facing(side)):
        z = FACE
        # case ring, moulded, on three lugs
        lathe("bronze", [(R + .006, z - .040), (R + .040, z - .040), (R + .046, z - .030), (R + .040, z - .016), (R + .044, z - .002), (R + .040, z + .012), (R + .028, z + .020), (R + .018, z + .016), (R + .010, z + .024), (R - .002, z + .020), (R - .006, z + .004), (R - .006, z - .040)], sides=96)
        lathe("slate", [(0, z - .034), (R, z - .034)], sides=48)
        # the ring of hours: dark field between two bright lines, 24 marks
        plate("iron_cast", circle(R - .004, 96), .006, (0, 0, z - .001), holes=[circle(.385, 72)], edge=0)
        for r0, r1 in ((.379, .393), (.512, .522)):
            tube("brass", (0, 0, z - .002), (0, 0, z + .006), r1, r0, 96, .0012)
        for i in range(24):
            a = pi / 2 - i * pi / 12
            c, s = math.cos(a), math.sin(a)
            if i % 6 == 0:                                       # a pointed star of four rays
                line = [(q * math.cos(t), q * math.sin(t)) for k in range(8) for q, t in ((.012 if k % 2 else (.060 if k % 4 == 0 else .036), k * pi / 4),)]
                spot_ = .453
            elif i % 2 == 0:                                     # a lancet
                line, spot_ = [(-.046, 0), (-.022, -.0125), (.026, -.0085), (.050, 0), (.026, .0085), (-.022, .0125)], .453
            else:
                line, spot_ = [(-.018, 0), (0, -.012), (.018, 0), (0, .012)], .478
            plate("brass", [(spot_ * c + x * c - y * s, spot_ * s + x * s + y * c) for x, y in line], .007, (0, 0, z + .004), edge=.0012, rounds=1)
        # the hours of raids: a band from the eighteenth to the twenty-second
        a0, a1 = pi / 2 - 18 * pi / 12, pi / 2 - 22 * pi / 12
        arc = [a0 + (a1 - a0) * i / 24 for i in range(25)]
        plate("copper", [polar(.418, a).xy for a in arc] + [polar(.397, a).xy for a in arc[::-1]], .005, (0, 0, z + .003), edge=.001, rounds=1)
        # the pierced middle and the clockwork behind it
        for i in range(12):
            a = i * pi / 6
            line = [(.080, -.010), (.210, -.0055), (.300, -.012), (.382, -.030), (.382, .030), (.300, .012), (.210, .0055), (.080, .010)]
            plate("iron_forged", [(x * math.cos(a) - y * math.sin(a), x * math.sin(a) + y * math.cos(a)) for x, y in line], .006, (0, 0, z - .002), edge=.0015, rounds=1)
        tube("iron_forged", (0, 0, z - .006), (0, 0, z + .003), .105, .060, 40, .0015)
        cog("bronze", 96, .008, 6, .050, .012, z - .026, module=.0066, rim=2.4, edge=0, ring=False)
        with placed((.21, .125, 0)):
            cog("brass", 36, .008, 6, .022, .008, z - .031, module=.0066, rim=1.6, edge=0, ring=False)


def hand():
    """One shaft carries both hands; on the north side it is seen from behind and runs the other way round its dial, so
    the northern hand hangs on a wheel of its own."""
    for side, name in ((1, "front"), (-1, "back")):
        with moving("hand_" + name, (0, -side * FACE, DIAL), motion="level", axis="y", amplitude=360 * side):
            with placed(turn=facing(side)):
                rod("steel", (0, 0, -.030), (0, 0, .034), .012, 14, 0)
                line = [(-.016, -.150), (-.034, -.180), (0, -.235), (.034, -.180), (.016, -.150), (.011, -.05), (.026, 0), (.013, .05), (.010, .20), (.036, .262), (.012, .300), (.007, .345), (0, .455), (-.007, .345), (-.012, .300), (-.036, .262), (-.010, .20), (-.013, .05), (-.026, 0), (-.011, -.05)]
                plate("brass", line, .008, (0, 0, .020), holes=[[(0, .225), (.015, .262), (0, .290), (-.015, .262)]], edge=.002, rounds=1)
                lathe("brass", [(.030, .023), (.030, .030), (.022, .036), (.013, .037), (.011, .044), (0, .046)], sides=20)


# ------------------------------------------------------------------------------------------------ the bell

def bellcote():
    low = DIAL + .575
    stack("stone_cut", [(.030, low - .100), (.030, low), (.012, low + .012), (0, low + .030), (0, low + .062), (.020, low + .085)], .84, .98, sharp=25)
    foot = low + .080
    wide, spring = .50, 8.40
    r = wide * 1.02
    for f in (-1, 1):
        y = f * .235
        for s in (-1, 1):
            line = [(s * (wide / 2 + .012), y, foot), (s * (wide / 2 + .012), y, spring)]
            c = r - wide / 2
            up = math.acos(c / (r + .012))
            line += [(s * ((r + .012) * math.cos(up * i / 12) - c), y, spring + (r + .012) * math.sin(up * i / 12)) for i in range(1, 13)]
            forged("iron_forged", line, .036, .026, step=.04, shape=lambda t: (1 - .30 * t, 1 - .25 * t))
            stack("iron_forged", [(0, foot - .002), (0, foot + .012), (.022, foot + .030), (.026, foot + .060)], .11, .10, (s * (wide / 2 + .012), y, 0), sharp=25)
        # the bar with the bearing
        reach = math.sqrt(r * r - (BELL - spring) ** 2) - (r - wide / 2) + .010
        forged("iron_forged", [(x, y, BELL - .030) for x in (-reach, 0, reach)], .024, .020, step=.05)
        with placed((0, y, BELL), X90):
            lathe("bronze", [(.017, -.020), (.034, -.020), (.034, .020), (.017, .020)], sides=20)
        # a scroll on each shoulder of the bow
        for s in (-1, 1):
            p = V((s * .275, y, 8.30))
            sweep("iron_forged", [p + V((s * (.052 - .052 * math.cos(t) * (1 - t / 10)), 0, .052 * math.sin(t) * (1 - t / 10) + .03)) for t in [i * .55 for i in range(-1, 13)]], .0075, round_=0)
    top = spring + math.sqrt((r + .012) ** 2 - (r - wide / 2) ** 2)
    forged("iron_forged", [(0, y, top - .004) for y in (-.262, 0, .262)], .040, .018, across=(1, 0, 0), step=.05)
    lathe("iron_forged", [(.030, top), (.034, top + .010), (.020, top + .020), (.013, top + .050), (.026, top + .070), (.030, top + .086), (.018, top + .104), (.006, top + .150), (0, 8.992)], sides=10)


def bell(name, **does):
    """Cast bronze, hung by its crown on a stock of iron; drawn from its axle down."""
    with moving("bell_" + name, (0, 0, BELL), **does):
        rod("steel", (0, -.262, 0), (0, .262, 0), .0165, 16, .001)
        box("iron_forged", (.062, .300, .052), (0, 0, .012), edge=.006, rounds=1)
        for y in (-.055, .055):
            tube("iron_forged", (0, y - .010, .012), (0, y + .010, .012), .050, .036, 20, .002)
            sweep("bronze", [(.030 * math.cos(t), y, -.060 + .030 * math.sin(t)) for t in [2 * pi * i / 16 for i in range(16)]], .0095, closed=True, round_=0)
        out = [(0, -.082), (.060, -.082), (.092, -.090), (.110, -.106), (.118, -.130), (.122, -.170), (.128, -.215), (.138, -.262), (.155, -.305), (.178, -.340), (.196, -.360), (.200, -.374), (.194, -.384)]
        inner = [(.180, -.380), (.164, -.350), (.142, -.310), (.124, -.262), (.112, -.200), (.104, -.130), (.086, -.108), (0, -.100)]
        lathe("bronze", (out + inner)[::-1], sides=48)
        for z, r in ((-.128, .1185), (-.140, .1195), (-.318, .1635), (-.330, .1715)):
            tube("bronze", (0, 0, z - .003), (0, 0, z + .003), r + .005, r - .004, 48, .0015)
    more = {**does, "phase": .06, "amount": 34} if does.get("swing") else does
    with moving("clapper_" + name, (0, 0, BELL - .118), **more):
        rod("iron_forged", (0, 0, .010), (0, 0, -.200), .0085, 10, 0)
        lathe("iron_forged", [(0, -.275), (.014, -.270), (.024, -.250), (.030, -.225), (.024, -.200), (.012, -.180), (0, -.175)], sides=14)


def make():
    drum()
    for side in (1, -1):
        clock(side)
    hand()
    bellcote()
    bell("ready", states="ready ringing", state="ready")
    bell("ringing", state="ringing", runs="state", swing="y", amount=38, turns=1.6)
    lighten()
