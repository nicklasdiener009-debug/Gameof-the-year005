"""The Charcoal Clamp, 9 x 9 m, 5 high, stage 1. No drive shaft. x east, y north, z up.

A dome of turf on a stone ring, over logs that stand close together. Two belts end in the porches in the south, where the
goods go in under an iron door; the porch in the north gives out what is done. A mast in the west carries the lid of the crown.
States: `banked` closed and dark, `burning` lid up and embers in every vent, `drawn` the turf over the north porch taken
off, so that one sees the black stack, and a heap raked out beside the belt.
"""
import random

from blast_works.thrift import diet
from parts.house import barrel, paving
from parts.machine import *

STATES = ("banked", "burning", "drawn")
SAME = {"steel": "iron_forged", "bronze": "iron_forged", "oak_dark": "oak"}
R, FOOT, HIGH = 3.25, .9, 2.85              # of the dome: half its width, the stone ring, the turf above that
MOUTHS = ((-2.5, -1, -2.95), (2.5, -1, -2.95), (0, 1, 3.45))        # x, side it looks to, y of its face
WIDE, SPRING = 1.06, 1.42
OPEN = .60                                  # half the angle of the part that is taken off
CROWN = FOOT + HIGH * .93
SOOT = [((0, 0, CROWN + .2), 1.0, .8), ((0, 2.3, 2.4), 1.5, 1.0), ((-1.2, 2.3, 1.6), .9, 1.0), ((1.2, 2.3, 1.6), .9, 1.0), ((-1.75, 3.62, .2), 1.0, 1.0)]      # place, how far, how much
MAST = V((-3.95, -.25))
JIB = 4.78


def dome(z):
    return R * math.sqrt(max(0.0, 1 - ((z - FOOT) / HIGH) ** 2))


def in_porch(x, y, z, more=0.0):
    return any(abs(x - mx) < WIDE / 2 + .20 + more and y * side > .98 for mx, side, _ in MOUTHS) and z < tip(WIDE, SPRING) + .12


def in_part(a):
    return abs((a - pi / 2 + pi) % (2 * pi) - pi) < OPEN


def shell(low, high, part):
    """Turf in courses between two heights, of the part that comes off or of all the rest."""
    course = .31
    for c in range(int((high - low) / course)):
        z0 = low + c * course
        z1 = z0 + course * .92
        r = dome((z0 + z1) / 2)
        n = max(10, int(2 * pi * r / .52))
        for i in range(n):
            a = 2 * pi * (i + .5 * (c % 2)) / n
            if in_part(a) != part or in_porch(r * math.cos(a), r * math.sin(a), z0, .06):
                continue
            out = r + dice().uniform(-.02, .025)
            lean = math.atan2(dome(z0) - dome(z1), z1 - z0)
            box("earth", (2 * pi * r / n * .90, .10, (z1 - z0) / math.cos(lean)), (out * math.cos(a), out * math.sin(a), (z0 + z1) / 2),
                turned(0, 0, a - pi / 2) @ turned(lean), edge=.028)


def core():
    """What lies under the turf. In the north it stands back, so that there is room for the stack."""
    heights = [FOOT + (CROWN - FOOT) * i / 16 for i in range(17)]
    lathe("earth", [(dome(z) - .03, z) for z in heights] + [(0, CROWN)], sides=56, start=pi / 2 + OPEN, end=pi / 2 - OPEN + 2 * pi)
    lathe("earth", [(max(dome(z) - .62, .2), z) for z in heights] + [(0, CROWN)], sides=14, start=pi / 2 - OPEN - .02, end=pi / 2 + OPEN + .02)
    for s in (-1, 1):           # the two cut faces beside it
        a = pi / 2 + s * OPEN
        outline = [(.2, FOOT)] + [(dome(z) - .03, z) for z in heights]
        plate("earth", outline, .04, (0, 0, 0), turned(0, 0, a) @ X90)
    lathe("earth", [(R - .25, 0), (R - .25, FOOT + .02), (0, FOOT + .02)], sides=48)


def stack():
    """Logs burnt black, standing in four tiers."""
    for t in range(4):
        z0, z1 = FOOT + .04 + t * .66, FOOT + t * .66 + (.66 if t < 3 else .46)
        r0, r1 = dome(z0) - .24, dome(z1) - .24
        n = int(2 * OPEN * r0 / .205)
        for i in range(n + 1):
            a = pi / 2 - OPEN + .05 + (2 * OPEN - .1) * i / n + dice().uniform(-.008, .008)
            low = V((r0 * math.cos(a), r0 * math.sin(a), z0))
            if in_porch(low.x, low.y, z0, -.05):
                if t < 2:
                    continue
                low = low.lerp(V((r1 * math.cos(a), r1 * math.sin(a), z1)), .45)       # it stands on the vault of the porch
            up = dice().uniform(-.05, .03)
            rod("slate", low, (r1 * math.cos(a), r1 * math.sin(a), z1 + up), dice().uniform(.085, .105), sides=9, edge=.006)


def porches():
    for x, side, y in MOUTHS:
        deep = 1.9 if side < 0 else .85
        with placed((x, y, 0), turned(0, 0, 0 if side < 0 else pi)):
            for s in (-1, 1):
                with placed((s * (WIDE / 2 + .13), deep / 2, 0), turned(0, 0, pi / 2)):
                    flat_wall("stone_cut", deep, SPRING, .26, .236, .5, edge=.014)
            for k in range(max(1, round(deep / .48))):
                pointed_stones("stone_cut", WIDE, SPRING, .26, .46, (0, .24 + k * .48, 0), stones=5, edge=.014)
            box("stone_cut", (.20, .52, .30), (0, .24, tip(WIDE, SPRING) + .16), edge=.02)
            # an iron door that hangs in slots over the goods
            plate("iron_forged", [(-WIDE / 2 + .02, 1.46)] + pointed(WIDE - .04, 1.47, 8) + [(WIDE / 2 - .02, 1.46)], .035, (0, .40, 0), X90, edge=.004)
            for z in (1.52, 1.86):
                half = WIDE / 2 - .03 if z < 1.6 else .36
                box("iron_forged", (half * 2, .03, .05), (0, .372, z), edge=.004)
                for q in (-.7, 0, .7):
                    rivet((q * half, .355, z), towards((0, -1, 0)), .016)
            plate("slate", rect(WIDE, 1.5), .03, (0, .74, .75), X90, edge=0)
    # vents through the turf, with a cap on an iron pin
    for z, n in ((1.42, 14), (2.35, 12), (3.0, 8)):
        r = dome(z) + .06
        for i in range(n):
            a = 2 * pi * (i + .5) / n
            if in_porch(r * math.cos(a), r * math.sin(a), z, .15) or in_part(a):
                continue
            d = V((math.cos(a), math.sin(a), (z - FOOT) * .30)).normalized()
            p = V((r * math.cos(a), r * math.sin(a), z))
            tube("iron_forged", p - d * .2, p + d * .15, .125, .088, sides=18)
            VENTS.append((p, d))
            q = p + d * .27 + V((0, 0, .05))
            lathe("iron_forged", [(0, 0), (.14, 0), (.03, .07), (0, .08)], q, towards(d), sides=14)
            rod("iron_forged", p + d * .13 + V((0, 0, .10)), q, .010, sides=6)


VENTS = []


def crown():
    tube("iron_forged", (0, 0, CROWN - .12), (0, 0, CROWN + .26), .60, .50, sides=36)
    lathe("iron_forged", [(.60, CROWN + .18), (.66, CROWN + .20), (.66, CROWN + .26), (.60, CROWN + .27)], sides=36)
    for i in range(6):
        a = 2 * pi * i / 6
        rivet((.60 * math.cos(a), .60 * math.sin(a), CROWN + .10), towards((math.cos(a), math.sin(a), 0)), .022)
    x, y = MAST
    box("stone_cut", (.74, .74, .26), (x, y, .13), edge=.03)
    beam("oak", (x, y, .26), (x, y, 4.94), .24, edge=.02)
    for foot in ((x + .12, y + 1.45), (x + .12, y - 1.45)):
        beam("oak", (*foot, 0), (x, y, 2.9), .13, edge=.012)
        box("stone_cut", (.34, .34, .12), (*foot, .06), edge=.02)
    beam("oak", (x - .32, y * 1.08, JIB), (.28, -.02, JIB), .17, .21, edge=.015)
    beam("oak", (x, y, 3.35), (-2.35, y * .6, JIB - .08), .12, edge=.012)
    for z in (3.35, JIB):
        for w in (-1, 1):
            nut((x, y + w * .125, z), towards((0, w, 0)), .035)
    for q in (0, x + .30):          # two sheaves in the jib
        way = q / x if q else 0
        tube("iron_forged", (q, y * way - .03, JIB - .19), (q, y * way + .03, JIB - .19), .11, .03, sides=20)
        for w in (-1, 1):
            box("iron_forged", (.05, .014, .28), (q, y * way + w * .05, JIB - .15), edge=.002)
    # the winch on the mast: a drum, a crank, a ratchet
    with placed((x + .30, y, 1.25)):
        for w in (-1, 1):
            box("iron_forged", (.36, .025, .20), (-.02, w * .20, 0), edge=.004)
        rod("oak", (0, -.18, 0), (0, .18, 0), .075, sides=16)
        gear("iron_forged", 18, .016, .025, (0, -.24, 0), X90, spokes=0)
        rod("iron_forged", (0, -.34, 0), (0, .22, 0), .018, sides=10)
        rod("iron_forged", (0, -.33, 0), (0, -.33, .30), .014, sides=8)
        rod("oak", (0, -.33, .30), (0, -.50, .30), .024, sides=10)
        for k in range(5):
            tube("rope", (0, -.12 + k * .055, 0), (0, -.075 + k * .055, 0), .094, .07, sides=16)
    rod("rope", (x + .37, y, 1.27), (x + .39, y, JIB - .16), .014, sides=8)
    rod("rope", (x + .30, y, JIB - .08), (0, 0, JIB - .08), .014, sides=8)


def lid(z):
    """Lid of the crown at this height, and the rope that carries it."""
    lathe("iron_forged", [(.64, z), (.66, z + .03), (.60, z + .06), (.22, z + .20), (.05, z + .23), (0, z + .23)], sides=28)
    lathe("iron_forged", [(0, z), (.64, z)], sides=28)
    for i in range(3):
        a = 2 * pi * i / 3
        rod("iron_forged", (.40 * math.cos(a), .40 * math.sin(a), z + .12), (0, 0, z + .42), .012, sides=6)
    rod("rope", (0, 0, z + .42), (0, 0, JIB - .20), .014, sides=8)


def looks():
    """What is there only in one of the states, or in two."""
    with moving("states_mark", (0, 0, .5), states=" ".join(STATES)):
        box("earth", (.1, .1, .1))
    with moving("turf_on", state="banked burning"):
        shell(FOOT + .04, CROWN - .05, True)
        top = [CROWN - .45 + .45 * i / 5 for i in range(6)]          # up to the crown, where no whole turf fits
        lathe("earth", [(dome(z) - .02, z) for z in top] + [(.45, CROWN)], sides=14, start=pi / 2 - OPEN, end=pi / 2 + OPEN)
    with moving("lid_down", state="banked"):
        lid(CROWN + .27)
    with moving("lid_up", state="burning drawn"):
        lid(CROWN + .55)
    with moving("embers", state="burning"):
        for p, d in VENTS:
            rod("hot_red", p, p + d * .05, .087, sides=14)
        lathe("hot_red", [(.50, CROWN + .02), (.30, CROWN + .08), (0, CROWN + .11)], sides=24)
        for x, side, y in MOUTHS:           # light under the doors
            plate("hot_red", rect(WIDE - .06, .34), .02, (x, y - side * .70, 1.24), X90, edge=0)
    with moving("raked", state="drawn"):
        lathe("hot_red", [(.50, CROWN - .10), (0, CROWN - .06)], sides=20)
        d = random.Random(5)
        for k in range(46):                 # what was raked out, west of the belt
            a, r = d.uniform(0, 2 * pi), .72 * math.sqrt(d.random())
            z = .06 + (.72 - r) * .55 * d.random()
            e = V((math.cos(3 * a), math.sin(3 * a), d.uniform(-.25, .25))) * d.uniform(.10, .20)
            c = V((-1.75 + r * math.cos(a), 3.62 + r * math.sin(a) * .8, z))
            rod("slate", c - e, c + e, d.uniform(.05, .085), sides=8, edge=.005)
        for k in range(9):                  # turf laid aside in the east
            box("earth", (.46, .30, .10), (1.75 + .5 * (k % 3) - .1 * (k // 6), 3.45 + .34 * (k // 3) - .12 * (k // 6), .06 + .10 * (k // 6)), turned(0, 0, d.uniform(-.2, .2)), edge=.02)


def yard():
    for x, side, y in MOUTHS:
        with placed((x, 0, 0)):
            low, high = sorted((y, side * 4.45))
            paving(-.95, .95, low + (.02 if side > 0 else 0), high - (.02 if side < 0 else 0), top=.05, size=.6, seed=int(x + 9), border=.2)
    belt_in("belt_in_1", -2.5, -4.5, 1.75)
    belt_in("belt_in_2", 2.5, -4.5, 1.75)
    belt_out("belt_out_1", 0, 4.5, 1.25)
    for row, n in enumerate((7, 6, 5)):     # logs for the next time
        for i in range(n):
            y, z = -.95 + .235 * i + .118 * row, .13 + .195 * row
            x = dice().uniform(-.04, .04)
            rod("bark", (3.52 + x, y, z), (4.42 + x, y, z), .112, sides=10)
            for q in (3.519, 4.421):
                rod("oak", (q + x, y, z), (q + x + (.004 if q > 4 else -.004), y, z), .096, sides=10, edge=0)
    for y in (-1.12, .74):
        rod("oak", (3.97, y, 0), (3.97, y, .78), .04, sides=8)
    # ladder to the crown, rake and shovel, a barrel of water against a fire that breaks out
    with placed(turn=turned(0, 0, .62)):
        foot, head = V((4.22, 0, .02)), V((2.42, 0, 3.32))
        for w in (-.20, .20):
            rod("oak", foot + V((0, w, 0)), head + V((0, w, 0)), .035, sides=8)
        for k in range(11):
            p = foot.lerp(head, (k + .7) / 11.4)
            rod("oak", p + V((0, -.24, 0)), p + V((0, .24, 0)), .020, sides=8)
    barrel((-3.55, 1.95, 0), .30, .82)
    rod("oak", (-1.05, 4.0, .02), (-1.18, 3.05, 1.75), .020, sides=8)
    box("iron_forged", (.44, .03, .05), (-1.05, 4.0, .04), edge=.004)
    for k in range(6):
        rod("iron_forged", (-1.24 + .076 * k, 4.0, .05), (-1.24 + .076 * k, 4.07, .02), .009, sides=6)


def make():
    VENTS.clear()
    round_wall("stone_cut", lambda t: (R + .12 - .08 * t, FOOT * t), 4, 34, deep=.36, edge=.014,
               leave=lambda a, z: in_porch(R * math.cos(a), R * math.sin(a), z, .08))
    core()
    stack()
    porches()
    shell(FOOT + .04, CROWN - .05, False)
    crown()
    looks()
    yard()
    for i, (x, side, y) in enumerate(MOUTHS[:2]):
        mark(f"port_belt_in_{i + 1}", (x, -4.5, 1.0))
        mark(f"way_in_{i + 1}_1", (x, -3.0, 1.0), wait=1)
        mark(f"way_in_{i + 1}_2", (x, -2.3, 1.0), at=.1)
    mark("port_belt_out_1", (0, 4.5, 1.0))
    mark("way_out_1_1", (0, 2.8, 1.0), at=.1)
    mark("smoke_1", (0, 0, CROWN + .35))
    diet(SAME, small=.2, thin=.004, grid=.35)
