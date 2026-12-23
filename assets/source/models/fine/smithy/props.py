"""Concept models of the weapon and armour smithy: the place where players forge and change swords, axes and armour.
Each prop stands at its own middle with its front to the south (-y); set.py arranges them. x east, y north, z up.
"""
from kit import *
from hearth.frame import forged, loft
from hearth.props import tongs, rock


def ellipse(z, rx, ry, cx=0, cy=0, n=28):
    return [(cx + rx * math.cos(2 * pi * i / n), cy + ry * math.sin(2 * pi * i / n), z) for i in range(n)]


def hoop(z, r, high=.035):
    lathe("iron_forged", [(r - .004, z - high / 2), (r + .007, z - high / 2), (r + .008, z + high / 2), (r - .004, z + high / 2)], sides=40, edge=.001)
    for i in range(6):
        a = i * pi / 3 + .3
        rivet(((r + .007) * math.cos(a), (r + .007) * math.sin(a), z), towards((math.cos(a), math.sin(a), 0)), .009)


def hammer(place, turn=None, long=.40, head=.13):
    """Lies along y: the head at 0, the handle to -y."""
    with placed(place, turn):
        box("iron_forged", (head, .045, .045), edge=.008)
        lathe("steel", [(0, 0), (.026, 0), (.024, .018), (0, .02)], (head / 2 - .004, 0, 0), Y90, 16)
        rod("oak", (0, 0, 0), (0, -long, 0), .016, edge=.004)


# ------------------------------------------------------------------------------------------------ anvil

def anvil():
    lathe("bark", [(0, 0), (.33, 0), (.29, .08), (.265, .30), (.275, .52), (0, .52)], sides=40)
    lathe("oak", [(0, .52), (.262, .52), (.255, .535), (0, .535)], sides=40, edge=.003)
    hoop(.11, .285, .05)
    hoop(.45, .272)
    # body with a slender waist, its side outline in x, z
    side = [(-.22, 0), (-.14, 0), (-.10, .035), (.10, .035), (.14, 0), (.22, 0), (.21, .045), (.11, .085), (.085, .14),
            (.13, .185), (.19, .205), (-.27, .205), (-.19, .17), (-.095, .14), (-.11, .085), (-.21, .045)]
    with placed((0, 0, .535)):
        plate("iron_cast", side, .12, turn=X90, edge=.008)
        for s in (-1, 1):
            box("iron_cast", (.085, .20, .035), (s * .175, 0, .0175), edge=.008)
            bolt((s * .185, -.075, .035), size=.022)
            bolt((s * .185, .075, .035), size=.022)
        top = box("steel", (.46, .14, .055), (-.04, 0, .232), edge=.006)
        cut(top, box("steel", (.028, .028, .12), (-.21, 0, .23), edge=0))
        rings = []
        for i in range(10):
            t = i / 9
            r = .068 * (1 - t ** 1.7) + .006
            x, z = .185 + .30 * t, .257 - r * .95 + .012 * t * t
            rings.append([(x, r * 1.05 * math.cos(a), z + r * .95 * math.sin(a)) for a in (2 * pi * j / 20 for j in range(20))])
        loft("steel", rings, edge=0)
    hammer((-.12, .02, .818), turned(0, 0, -.5), .36, .12)
    # a blade fresh from the fire lies over the face
    forged([(-.02, -.02, .806), (.20, -.03, .806), (.36, -.035, .806)], (0, 1, 0), lambda t: .038 * (1 - max(0, t - .75) * 3.4), .009, "hot_red")
    forged([(-.02, -.02, .806), (-.16, -.012, .806)], (0, 1, 0), .022, .009, "iron_forged")
    mark("light_1", (.18, -.05, .95))
    tongs((.27, -.22, .02), turned(.22, .0, -.3), .72)
    for _ in range(26):
        a, r = dice().random() * 6.3, .34 + dice().random() * .35
        rock(.02 + dice().random() * .02) if False else box("iron_cast", (.022, .017, .004), (r * math.cos(a), r * math.sin(a), .003), turned(0, 0, a * 3), edge=0)


# ------------------------------------------------------------------------------------------------ hearth and bellows

def forge_hearth():
    for y, turn in ((-.55, 0), (.55, pi)):
        flat_wall("slate", 1.30, .74, .16, .185, .34, (0, y, 0), turned(0, 0, turn))
    for x, turn in ((-.57, -pi / 2), (.57, pi / 2)):
        flat_wall("slate", .94, .74, .16, .185, .32, (x, 0, 0), turned(0, 0, turn))
    box("slate", (1.0, .95, .10), (0, 0, .66), edge=0)
    for y in (-.56, .56):
        box("stone_cut", (1.42, .22, .085), (0, y, .782), edge=.014)
    for x in (-.60, .60):
        box("stone_cut", (.22, .895, .085), (x, 0, .782), edge=.014)
    for _ in range(260):
        a, r = dice().random() * 6.3, dice().random() ** .6
        x, y = .42 * r * math.cos(a), .38 * r * math.sin(a)
        z = .725 + .085 * (1 - r * r) + dice().random() * .018
        s = .035 + dice().random() * .035
        glow = "fire" if r < .45 and dice().random() < .55 else "hot_red" if r < .7 and dice().random() < .4 else "slate"
        box(glow, (s, s * .75, s * .6), (x, y, z), turned(dice().random(), dice().random(), dice().random() * 6), edge=s * .2, rounds=1)
    mark("fire_1", (0, -.05, 1.02))
    forged([(.62, -.30, .84), (.22, -.10, .84), (.02, -.03, .82)], (0, 0, 1), .014, .014)
    # four slender posts carry a tall pointed hood
    for x in (-.66, .66):
        for y in (-.62, .62):
            if y > 0:
                box("iron_forged", (.045, .045, 1.04), (x, y, 1.34), edge=.005)

    def square(z, w, d, cy=.08):
        return [(-w, cy - d, z), (w, cy - d, z), (w, cy + d, z), (-w, cy + d, z)]
    loft("iron_cast", [square(1.72, .70, .55), square(1.86, .60, .48, .12), square(2.45, .17, .17, .22), square(3.15, .14, .14, .22)], caps=False, edge=.006)
    for z, w, d, cy in ((1.72, .71, .56, .08), (1.86, .61, .49, .12), (2.45, .18, .18, .22), (3.15, .15, .15, .22)):
        ring = square(z, w, d, cy)
        for p, q in zip(ring, ring[1:] + ring[:1]):
            beam("iron_forged", p, q, .03)
    for p, q in zip(square(1.72, .70, .55), square(1.86, .60, .48, .12)):
        beam("iron_forged", p, q, .026)
    for p, q in zip(square(1.86, .60, .48, .12), square(2.45, .17, .17, .22)):
        beam("iron_forged", p, q, .022)
    for i in range(9):
        rivet((-.60 + i * .15, -.485, 1.72), towards((0, -1, 0)), .012)
    bellows((-1.30, 0, .72))
    tube("iron_forged", (-.86, 0, .70), (-.40, 0, .70), .045, .028)


def bellows(place):
    """Two pear-shaped oak boards, the nozzle to the east, pleated leather between them."""
    def pear(z0, lift, k=1.0):
        line = []
        for i in range(32):
            a = 2 * pi * i / 32
            c = math.cos(a)
            x = -.12 + .46 * c
            y = .30 * math.sin(a) * (1 - .42 * (c + 1)) * k
            line.append((x, y, z0 + lift * (.34 - x) / .80))
        return line
    with placed(place):
        loft("leather", [pear(-.02 + .004 * i, -.09 + .045 * i, .86 if i % 2 else 1.02) for i in range(9)], caps=False, edge=0)
        for z, lift in ((-.055, -.09), (.012, .27)):
            loft("oak_dark", [pear(z, lift, 1.06), pear(z + .035, lift, 1.06)], edge=.006)
            for p in pear(z + .035, lift, .95)[::2]:
                rivet(p, towards((0, 0, 1)), .011)
        lathe("brass", [(0, 0), (.075, 0), (.06, .07), (.04, .16), (0, .16)], (.33, 0, -.02), Y90, 24, .002)
        # legs and the lever with its chain
        for x in (-.35, .20):
            for y in (-.16, .16):
                beam("oak_dark", (x, y * 1.35, -.72), (x, y * .7, -.08), .055)
        box("oak_dark", (.07, .50, .07), (-.35, 0, -.12))
        box("oak_dark", (.07, .07, 1.62), (-.30, .36, .09), edge=.008)
        beam("oak", (-.78, .0, .92), (.0, .52, .72), .045)
        chain("iron_forged", (-.55, .02, .24), (-.64, .09, .87))
        chain("iron_forged", (-.78, .0, .90), (-.80, .0, .45))
        tube("oak", (-.80, -.07, .43), (-.80, .07, .43), .024, .012)


# ------------------------------------------------------------------------------------------------ quench trough

def trough():
    long, deep = 1.10, .44
    with placed((0, 0, .22)):
        for i, z in enumerate((.055, .162, .269)):
            for s in (-1, 1):
                box("oak", (long + .03 * i, .042, .104), (0, s * (deep / 2 + .012 * i), z), turned(-s * .11, 0, 0), edge=.006, grain=0)
                box("oak", (.042, deep + .02 * i, .104), (s * (long / 2 - .03 + .008 * i), 0, z), edge=.006, grain=1)
        box("oak_dark", (long - .06, deep, .04), (0, 0, .02))
        box("slate", (long - .09, deep - .01, .008), (0, 0, .255), edge=0)
        for x in (-.40, .40):
            for s in (-1, 1):
                beam("iron_forged", (x, s * (deep / 2 + .012), -.01), (x, s * (deep / 2 + .062), .325), .05, .012)
                for z in (.055, .162, .269):
                    rivet((x, s * (deep / 2 + .024 + .12 * z), z), towards((0, s, 0)), .012)
            box("oak_dark", (.10, deep + .16, .09), (x, 0, -.045), edge=.01)
            for s in (-1, 1):
                beam("oak_dark", (x, s * .30, -.22), (x, s * .20, -.06), .07)
    tongs((-.30, .02, .50), turned(.05, .5, .1))


# ------------------------------------------------------------------------------------------------ grinding wheel

def grinder():
    hub = .74
    for y in (-.17, .17):
        for x in (-.34, .34):
            beam("oak_dark", (x * 1.35, y * 1.6, 0), (x * .62, y, hub + .02), .065)
        box("oak", (.60, .075, .075), (0, y, hub), edge=.008)
        beam("oak_dark", (-.40, y * 1.4, .25), (.40, y * 1.4, .25), .05)
        tube("iron_forged", (0, y - .05, hub + .055), (0, y + .05, hub + .055), .035, .018)
    with moving("wheel", (0, 0, hub + .055), spin="y", ratio=.5):
        lathe("stone_cut", [(.03, -.055), (.385, -.055), (.40, -.04), (.40, .04), (.385, .055), (.03, .055), (.03, -.055)], turn=X90, sides=72, edge=.004)
        rod("iron_forged", (0, -.27, 0), (0, .25, 0), .017)
        for s in (-1, 1):
            tube("iron_forged", (0, s * .055, 0), (0, s * .075, 0), .09, .02)
        forged([(0, -.265, 0), (.13, -.275, -.07)], (0, 1, 0), .016, .03)
        rod("oak", (.13, -.27, -.07), (.13, -.40, -.07), .02, edge=.005)
    # the wet trough under the stone
    for s in (-1, 1):
        box("oak", (.66, .028, .17), (0, s * .10, .375), edge=.005)
        box("oak", (.028, .20, .17), (s * .32, 0, .375), edge=.005)
    box("oak_dark", (.64, .20, .028), (0, 0, .30))
    box("slate", (.61, .17, .008), (0, 0, .405), edge=0)
    beam("iron_forged", (-.50, -.05, .80), (-.30, -.05, .86), .025, .06)


# ------------------------------------------------------------------------------------------------ weapons

def sword(place, turn=None, blade=.82, wide=.052, guard="bar", pommel="disc", tier="iron_forged", grip=.15):
    """Point down, the guard at z 0."""
    with placed(place, turn):
        rings = []
        for t, k in ((0, 1), (.5, .88), (.82, .68), (.94, .40), (1, .02)):
            w, z = wide * k / 2, -blade * t
            rings.append([(-w, 0, z), (0, -.0062 * max(k, .2), z), (w, 0, z), (0, .0062 * max(k, .2), z)])
        loft("steel", rings, edge=0)
        box("iron_forged", (.008, .012, blade * .6), (0, 0, -blade * .31), edge=.001)
        if guard == "bar":
            box(tier, (.21, .026, .024), (0, 0, .012), edge=.006)
        elif guard == "drop":
            forged([(x, 0, .012 - .05 * (abs(x) / .12) ** 2) for x in (-.12, -.08, -.04, 0, .04, .08, .12)], (0, 1, 0), .022, .018, tier)
        else:
            forged([(x, 0, .012 + .055 * (abs(x) / .11) ** 3) for x in (-.11, -.075, -.038, 0, .038, .075, .11)], (0, 1, 0), .022, .017, tier)
        lathe("leather", [(0, .02), (.0175, .02), (.019, .02 + grip * .45), (.0145, .02 + grip), (0, .02 + grip)], sides=20)
        for i in range(8):
            tube("leather", (0, 0, .03 + i * grip / 9), (0, 0, .036 + i * grip / 9), .0205, .015, 20, .001)
        z = .02 + grip
        if pommel == "disc":
            rod(tier, (0, -.016, z + .032), (0, .016, z + .032), .034, edge=.006)
            rivet((0, -.016, z + .032), towards((0, -1, 0)), .012, "brass")
        elif pommel == "ball":
            lathe(tier, [(0, 0), (.015, 0), (.031, .022), (.031, .042), (.015, .062), (0, .064)], (0, 0, z), sides=24, edge=.002)
        else:
            loft(tier, [ellipse(z, .014, .012, n=4), ellipse(z + .045, .036, .018, n=4), ellipse(z + .062, .010, .008, n=4)], edge=.004)


def axe(place, turn=None, long=.78, kind="bearded", tier="iron_forged"):
    """Head up, the end of the shaft at z 0."""
    with placed(place, turn):
        forged([(0, 0, 0), (.006, 0, long * .5), (0, 0, long)], (0, 1, 0), .028, lambda t: .040 - .006 * math.sin(pi * t), "oak", edge=.008)
        for z in (.03, .06, .09, .12, .15):
            box("leather", (.046, .036, .022), (0, 0, z), edge=.008)
        head = {"bearded": [(.028, .045), (.09, .035), (.17, .075), (.19, .0), (.175, -.11), (.13, -.155), (.11, -.07), (.028, -.045)],
                "broad": [(.028, .035), (.10, .06), (.15, .135), (.19, .05), (.20, -.04), (.155, -.135), (.10, -.06), (.028, -.035)],
                "small": [(.028, .032), (.11, .05), (.14, .0), (.12, -.07), (.028, -.032)]}[kind]
        plate("steel", head, .016, (0, 0, long - .07), X90, edge=.005)
        box(tier, (.07, .048, .11), (0, 0, long - .07), edge=.01)
        box(tier, (.05, .03, .05), (-.05, 0, long - .07), edge=.006)


def rack():
    for x in (-.78, .78):
        box("oak_dark", (.10, .52, .07), (x, 0, .035), edge=.012)
        box("oak_dark", (.075, .075, 1.42), (x, .08, .76), edge=.008)
        beam("oak_dark", (x, -.20, .07), (x, .05, .55), .05)
        lathe("iron_forged", [(0, 0), (.055, 0), (.03, .07), (.012, .13), (0, .14)], (x, .08, 1.47), sides=4, edge=.004)
    for z in (.20, 1.16, 1.36):
        box("oak", (1.56, .05, .08), (0, .08, z), edge=.008, grain=0)
        for x in (-.74, .74):
            bolt((x, .052, z), towards((0, -1, 0)), .022)
    for i in range(10):
        x = -.69 + i * .153
        rod("iron_forged", (x, .06, 1.16), (x, -.07, 1.175), .009)
    kit_ = (("bar", "disc", "iron_forged", .80, .050), ("drop", "ball", "steel", .92, .044), ("horn", "point", "bronze", .72, .058), ("drop", "disc", "brass", 1.00, .050))
    for i, (guard, pommel, tier, blade, wide) in enumerate(kit_):
        sword((-.60 + i * .23, -.035, 1.19), None, blade, wide, guard, pommel, tier, .15 if i != 3 else .21)
    for x, kind, tier, long in ((.34, "bearded", "iron_forged", 1.10), (.58, "broad", "bronze", 1.28)):
        axe((x, -.05, .24), None, long, kind, tier)


# ------------------------------------------------------------------------------------------------ armour stand

def shell(surface, rows, **more):
    """rows: (z, rx, ry, cy)."""
    loft(surface, [ellipse(z, rx, ry, 0, cy) for z, rx, ry, cy in rows], caps=False, edge=0, **more)


def band(z, rx, ry, cy=0, surface="iron_forged", wire=.008):
    sweep(surface, ellipse(z, rx, ry, 0, cy, 40), wire, closed=True, round_=1)


def armour():
    for a in (0, pi / 2):
        box("oak_dark", (.74, .085, .065), (0, 0, .033 + a * .02), turned(0, 0, a + pi / 4), edge=.012)
    box("oak_dark", (.07, .07, 1.62), (0, .03, .84), edge=.008)
    beam("oak_dark", (-.30, .03, 1.42), (.30, .03, 1.42), .055)
    # body: padded coat below, mail skirt, breastplate, plate skirt
    shell("linen", [(.86, .19, .135, 0), (1.10, .16, .11, 0), (1.45, .19, .12, 0)])
    shell("iron_cast", [(.74, .215, .165, 0), (.98, .175, .125, 0)])
    for i in range(4):
        z = .99 - i * .055
        shell("steel", [(z - .065, .185 + i * .016, .14 + i * .012, 0), (z, .168 + i * .015, .125 + i * .011, 0)])
        band(z - .065, .187 + i * .016, .142 + i * .012, wire=.005)
    shell("steel", [(.99, .165, .12, 0), (1.12, .155, .115, -.004), (1.27, .20, .158, -.012), (1.40, .215, .145, -.008), (1.48, .165, .095, 0), (1.53, .085, .075, 0)])
    band(.99, .17, .125, wire=.012)
    band(1.53, .087, .077, wire=.012)
    forged([(0, -.135, 1.02), (0, -.128, 1.14), (0, -.176, 1.28), (0, -.159, 1.40), (0, -.102, 1.49)], (1, 0, 0), .014, .012)
    box("leather", (.37, .27, .055), (0, 0, 1.015), edge=.02)
    box("brass", (.07, .018, .06), (0, -.142, 1.015), edge=.008)
    # arms: shoulder plates in three laps, plate to the wrist
    for s in (-1, 1):
        for i in range(3):
            lathe("steel", [(.118 - i * .012, -.045), (.105 - i * .011, .005), (.065 - i * .008, .045), (0, .062)], (s * (.23 + i * .035), 0, 1.45 - i * .062), turned(0, s * (.35 + .2 * i), 0), 28, 0)
        for a, b, r0, r1 in (((.29, 0, 1.36), (.35, -.01, 1.12), .060, .046), ((.355, -.012, 1.09), (.38, -.05, .84), .054, .036)):
            a, b = V((s * a[0], a[1], a[2])), V((s * b[0], b[1], b[2]))
            rod("steel", a, b, (r0 + r1) / 2)
            for p in (a, b):
                lathe("iron_forged", [(r0 - .006, -.012), (r0 + .004, -.012), (r0 + .004, .012), (r0 - .006, .012)], p, towards(b - a), 24, .002)
        lathe("steel", [(0, -.01), (.058, 0), (.035, .028), (0, .04)], (s * .356, -.055, 1.11), X90, 20, 0)
        box("leather", (.065, .075, .12), (s * .385, -.055, .77), edge=.025)
    # head: a closed helm with a narrow sight and a ridge
    lathe("steel", [(.105, 1.585), (.118, 1.66), (.115, 1.76), (.092, 1.825), (.05, 1.868), (0, 1.885)], sides=40)
    lathe("iron_cast", [(0, 1.59), (.10, 1.59)], sides=40)
    band(1.59, .107, .107, wire=.009)
    band(1.715, .119, .119, wire=.007)
    for s in (-1, 1):
        box("slate", (.070, .03, .014), (s * .043, -.110, 1.74), turned(0, 0, s * .36), edge=0)
        for i in range(3):
            box("slate", (.008, .03, .04), (s * (.025 + i * .02), -.113 + i * .005, 1.65), turned(0, 0, s * .2 * (i + 1)), edge=0)
    forged([(0, -.122, 1.60), (0, -.125, 1.72), (0, -.103, 1.815), (0, -.05, 1.87), (0, 0, 1.895), (0, .08, 1.855), (0, .115, 1.77)], (1, 0, 0), .016, .012, "brass")
    # legs on their own two stakes in front of the foot
    for s in (-1, 1):
        x = s * .17
        rod("oak", (x, -.12, .03), (x, -.10, .70), .022)
        for z0, z1, r0, r1 in ((.11, .43, .046, .066), (.50, .72, .060, .082)):
            lathe("steel", [(r0, z0), ((r0 + r1) / 2 + .008, (z0 + z1) / 2 + .04), (r1, z1)], (x, -.11, 0), sides=28)
            band_r = [(z0, r0), (z1, r1)]
            for z, r in band_r:
                sweep("iron_forged", ellipse(z, r + .002, r + .002, x, -.11, 32), .006, closed=True, round_=1)
        lathe("steel", [(0, -.01), (.064, 0), (.04, .03), (0, .045)], (x, -.155, .465), X90, 20, 0)
        box("leather", (.095, .22, .075), (x, -.15, .075), edge=.03)


# ------------------------------------------------------------------------------------------------ workbench

def bench():
    top = .88
    for i, y in enumerate((-.22, 0, .22)):
        box("oak", (1.80, .212, .085), (0, y, top), edge=.008, grain=0)
    for x in (-.78, .78):
        for y in (-.24, .24):
            beam("oak_dark", (x * 1.06, y * 1.12, 0), (x, y, top - .04), .085)
        box("oak_dark", (.06, .52, .06), (x, 0, .22))
    box("oak_dark", (1.55, .06, .07), (0, 0, .22), grain=0)
    for x in (-.82, .82):
        for y in (-.22, .22):
            bolt((x, y, top + .043), size=.022)
    # tool wall
    for x in (-.84, .84):
        box("oak_dark", (.07, .07, 1.02), (x, .36, top + .50))
    for i in range(5):
        box("oak", (1.62, .03, .152), (0, .385, top + .24 + i * .157), edge=.006, grain=0)
    box("oak_dark", (1.86, .11, .07), (0, .36, top + 1.04), edge=.012)
    for i, (x, long) in enumerate(((-.68, .34), (-.53, .28), (-.39, .24))):
        hammer((x, .345, top + .76), turned(pi / 2), long, .12 - i * .018)
        rod("iron_forged", (x + .03, .38, top + .73), (x + .03, .32, top + .73), .007)
    for x, long in ((-.22, .50), (-.08, .42)):
        tongs((x, .34, top + .74 - long), turned(0, 0, 0), long)
    for i in range(5):
        x, long = .08 + i * .065, .30 - i * .025
        rod("steel", (x, .35, top + .74), (x, .35, top + .74 - long), .008 + .001 * (i % 3), 8)
        rod("oak", (x, .35, top + .74), (x, .35, top + .84), .016, 12, .005)
    # spare parts to change a weapon with: guards, pommels, grips
    for i, tier in enumerate(("iron_forged", "steel", "bronze", "brass")):
        x = .47 + i * .11
        box(tier, (.085, .022, .02), (x, .355, top + .66), turned(0, i * .1, 0), edge=.006)
        box(tier, (.02, .022, .05), (x, .355, top + .66), edge=.006)
        lathe(tier, [(0, 0), (.018, 0), (.032, .02), (.02, .045), (0, .048)], (x, .355, top + .48), sides=20, edge=.002)
        lathe("leather", [(0, 0), (.017, 0), (.015, .15), (0, .15)], (x, .355, top + .24), sides=14)
    # vice, an unfinished blade, a helm in work, leather roll
    with placed((-.66, -.30, top + .04)):
        for y in (-.035, .035):
            box("iron_cast", (.13, .035, .14), (0, y, .085), edge=.008)
        rod("iron_forged", (0, -.12, .05), (0, .06, .05), .016)
        rod("iron_forged", (-.07, -.115, .05), (.07, -.115, .05), .007)
    sword((-.05, -.10, top + .052), turned(pi / 2, 0, 0) @ turned(0, pi / 2 - .06, 0), .70, .05, "bar", "disc", "steel")
    lathe("steel", [(.105, 0), (.11, .045), (.085, .11), (.045, .14), (0, .15)], (.52, .05, top + .05), sides=32)
    lathe("iron_forged", [(.10, 0), (.16, 0), (.16, .008), (.10, .016)], (.52, .05, top + .048), sides=32)
    rod("leather", (.30, .18, top + .085), (.80, .24, top + .085), .042, edge=.008)
    hammer((.20, -.14, top + .066), turned(0, 0, 2.2), .30, .10)
    for i in range(9):
        rivet((-.34 + dice().random() * .16, .10 + dice().random() * .1, top + .043), radius=.012, surface="brass")
    box("oak", (.34, .30, .16), (.25, 0, .30), edge=.012)
    for i in range(5):
        forged([(-.55 + i * .03, -.18, .265 + i * .002), (-.15 + i * .03, .18, .265)], (0, 0, 1), .014, .03)
