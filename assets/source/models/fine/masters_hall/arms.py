"""The ring rail and its six arms.

The rail hangs from the twelve piers, 9 m up. On it stand six carriages, one over each place where something is fetched:
the four belts, the varnish vat and the belt that leaves. Each arm has two long joints in one upright plane towards the
middle: the upper arm of two flat bars with a counterweight, the fore arm one bar between them, the gripper always
hanging. In eight turns of the shaft it fetches one part, sets it into the great work and swings back (moves.py); the six
follow each other a sixth apart."""
from masters_hall.common import *

spare(globals(), FINE)

L1 = L2 = 3.8
SHOULDER = (RAIL_R, 8.0)                    # out, high
PICK, PLACE, OVER = (8.6, 1.95), (3.2, 3.6), (5.6, 5.8)
# arm: where it stands round the middle, degrees
ARMS = {1: math.degrees(math.atan2(-2.25 - CY, -7.36)) % 360, 2: math.degrees(math.atan2(-6.9, -5)) % 360,
        3: math.degrees(math.atan2(-6.9, 5)) % 360, 4: math.degrees(math.atan2(-4.25, 7.36)) % 360, 5: 90.0, 6: 180.0}


def smooth(t):
    t = min(1, max(0, t))
    return t * t * (3 - 2 * t)


def wrist(u):
    """Where the wrist is, u of a trip: rest on the part, over, set it in, back."""
    if u < .10:
        t = 0
    elif u < .48:
        t = smooth((u - .10) / .38)
    elif u < .58:
        t = 1
    elif u < .94:
        t = 1 - smooth((u - .58) / .36)
    else:
        t = 0
    return tuple((1 - t) ** 2 * PICK[i] + 2 * t * (1 - t) * OVER[i] + t * t * PLACE[i] for i in range(2))


def joints(u):
    """Elbow and wrist, the elbow bending outwards."""
    w = wrist(u)
    dr, dz = w[0] - SHOULDER[0], w[1] - SHOULDER[1]
    d = math.hypot(dr, dz)
    h = math.sqrt(L1 * L1 - d * d / 4)
    elbow = (SHOULDER[0] + dr / 2 - dz / d * h, SHOULDER[1] + dz / 2 + dr / d * h)
    return elbow, w


def pose(kind, number, u):
    """Place of a node of an arm: its x looks outwards along the arm's plane."""
    a = rad(ARMS[number])
    elbow, w = joints(u)
    if kind == "upper_arm":
        at_, to = SHOULDER, elbow
    elif kind == "fore_arm":
        at_, to = elbow, w
    else:
        at_, to = w, (w[0] + 1, w[1])
    theta = math.atan2(to[1] - at_[1], to[0] - at_[0])
    return Matrix.Translation(polar(at_[0], a, at_[1])) @ turned(0, 0, a) @ turned(0, -theta, 0)


def moved_node(kind, number):
    m = pose(kind, number, ((number - 1) / 6) % 1)
    return moving(f"{kind}_{number}", m.to_translation(), m.to_3x3().to_4x4(), arm=number)


def pin(r, wide, surface="steel"):
    rod(surface, (0, -wide, 0), (0, wide, 0), r, 10)
    for s in (-1, 1):
        lathe("gold", [(r * 1.9, 0), (r * 1.9, .03), (r, .07), (0, .08)], (0, s * wide, 0), towards((0, s, 0)), 12)


def bar(long, y, big, small):
    """A flat bar from 0 to long along x with round eyes, pierced by pointed slots."""
    n = 8
    line = [(big * math.cos(a), big * math.sin(a)) for a in (rad(40) + rad(280) * i / n for i in range(n + 1))]
    line += [(long / 2, -small * .8)] + [(long + small * math.cos(a), small * math.sin(a)) for a in (rad(-140) + rad(280) * i / n for i in range(n + 1))] + [(long / 2, small * .8)]
    holes = []
    for k in range(3):
        a, b = big * 1.4 + (long - big * 2.6) * k / 3, big * 1.4 + (long - big * 2.6) * (k + .85) / 3
        h = small * .42
        holes.append([(a, 0), (a + (b - a) * .25, -h), ((a + b) / 2, -h * 1.05), (b, 0), ((a + b) / 2, h * 1.05), (a + (b - a) * .25, h)])
    plate("iron_forged", line, .07, (0, y, 0), FRONT, holes=holes, edge=0)
    sweep("gold", [(0, y, big * .7), (long / 2, y, small * .86), (long, y, small * .8)], .018, round_=1)


def arm(number):
    with moved_node("upper_arm", number):
        for s in (-1, 1):
            bar(L1, s * .2, .27, .2)
        for x in (1.33, 2.65):
            rod("bronze", (x, -.2, 0), (x, .2, 0), .035, 8)
        pin(.07, .42)
        gear("bronze", 48, .013, .06, (0, .28, 0), X90, spokes=6, bore=.07, rounds=1)
        rod("iron_forged", (-.1, 0, 0), (-.5, 0, 0), .05, 8)
        lathe("iron_cast", [(0, -.14), (.17, -.11), (.22, 0), (.17, .11), (0, .14)], (-.55, 0, 0), Y90, 16)
        lathe("gold", [(.223, -.02), (.235, 0), (.223, .02)], (-.55, 0, 0), Y90, 16)
    with moved_node("fore_arm", number):
        bar(L2, 0, .2, .14)
        pin(.055, .26)
        gear("gold", 36, .012, .045, (0, -.09, 0), X90, spokes=4, bore=.06, rounds=1)
        for s in (-1, 1):
            beam("steel", (.5, s * .06, -.15), (L2 - .45, s * .06, -.08), .022, .022, edge=0)
    with moved_node("hand", number):
        pin(.04, .11)
        rod("bronze", (0, 0, -.02), (0, 0, -.42), .05, 10)
        lathe("gold", [(.06, -.46), (.13, -.42), (.13, -.36), (.06, -.3)], sides=12)
        for i in range(3):
            a = 2 * pi * i / 3 + pi / 6
            u = V((math.cos(a), math.sin(a), 0))
            sweep("iron_forged", [u * .08 + V((0, 0, -.44)), u * .27 + V((0, 0, -.58)), u * .31 + V((0, 0, -.74)), u * .26 + V((0, 0, -.86))], .028, round_=1)
    with moving(f"load_{number}", pose("hand", number, ((number - 1) / 6) % 1).to_translation(), turned(0, 0, rad(ARMS[number])), arm=number):
        kind = (number - 1) % 3
        if kind == 0:
            gear("gold", 24, .021, .1, (0, 0, -.8), spokes=4, bore=.05, rounds=1)
        elif kind == 1:
            lathe("bronze", [(.25, -.95), (.22, -.9), (.16, -.78), (.12, -.66), (0, -.62)], sides=20)
        else:
            box("oak", (.42, .42, .28), (0, 0, -.8), edge=.02)
            for x in (-.13, .13):
                box("bronze", (.04, .44, .30), (x, 0, -.8), edge=.006)
    # the carriage on the rail
    a = rad(ARMS[number])
    with placed(polar(RAIL_R, a), turned(0, 0, a)):
        for s in (-1, 1):
            line = [(-.12, SHOULDER[1] - .14), (.12, SHOULDER[1] - .14), (.16, RAIL_Z - .3), (.46, RAIL_Z + .05), (.4, RAIL_Z + .42), (0, RAIL_Z + .62), (-.4, RAIL_Z + .42), (-.46, RAIL_Z + .05), (-.16, RAIL_Z - .3)]
            plate("bronze", line, .06, (0, s * .38, 0), FRONT, holes=[circle(.085, 12, (0, SHOULDER[1]))], edge=0)
            sweep("gold", [(x, s * .415, z) for x, z in line[2:]], .016, round_=1)
        for x in (-.3, .3):
            rod("steel", (x, -.38, RAIL_Z + .29), (x, .38, RAIL_Z + .29), .03, 8)
        turned_part("gold", [(0, RAIL_Z + .6), (.09, RAIL_Z + .66), (.03, RAIL_Z + .78), (0, RAIL_Z + 1.0)], sides=8)


def rail():
    with placed((0, CY, 0)):
        for r, z, w, h in ((RAIL_R, RAIL_Z, .16, .2), (RAIL_R + .34, RAIL_Z + .02, .05, .08), (RAIL_R - .34, RAIL_Z + .02, .05, .08)):
            sweep("bronze" if w > .1 else "gold", [(r * math.cos(2 * pi * i / 96), r * math.sin(2 * pi * i / 96), z) for i in range(96)], rect(w, h), closed=True, edge=.008 if w > .1 else 0)
        for k in range(12):
            a = rad(30 * k + 15)
            u = V((math.cos(a), math.sin(a), 0))
            out, inner = u * (R - .35) + V((0, 0, 9.95)), u * RAIL_R + V((0, 0, 9.95))
            beam("bronze", out, inner, .12, .17, edge=.01)
            rod("bronze", inner, u * RAIL_R + V((0, 0, RAIL_Z)), .07, 8)
            sweep("gold", [u * (R - .35 - 2.6 * (1 - math.cos(t))) + V((0, 0, 8.2 + 1.7 * math.sin(t))) for t in (pi / 2 * i / 8 for i in range(9))], .04, round_=1)
            beam("iron_forged", inner + V((0, 0, .05)), u * (R - .35) + V((0, 0, 10.55)), .06, .06, edge=0)
            turned_part("gold", [(0, -.14), (.1, 0), (.04, .1), (0, .22)], inner + V((0, 0, .1)), sides=8)


def make():
    rail()
    for number in ARMS:
        arm(number)
    mark("slot_tool", polar(8.6, rad(ARMS[2]), 1.2))
    light()
