"""Tool for iron: a drop hammer. The ram lifts the heavy head by a pair of tongs. At the top two trip irons open the tongs, the
head falls freely and strikes just after the bar has come to rest; the ram follows, its tongs snap over the barb again.
"""
from shaping_bench import block, goods
from shaping_bench import laws as l
from shaping_bench.train import shoes
from hearth import drive
from parts.shared import *
from hearth.drive import bent, bolt, box, lathe, plate, rivet

FLAT = .022                             # thickness of the beaten iron
FACE = 1.0 + FLAT
BARB = 1.898                            # underside of the barb on the head
PIVOT = l.PIN - .420                    # of the tongs
OPEN = .13                              # how far they open, radians
ARM_X, ARM_Z = .300, .115               # the end of a tong's upper arm, from the pivot
IRON = [(-.052, .001), (.052, .001), (.060, .009), (.060, .049), (.052, .057), (-.052, .057), (-.060, .049), (-.060, .009)]


def make():
    block.make()
    buffers()
    head()
    tongs()
    trips()
    goods.line(raw, beaten, hit=l.HIT)


def head():
    with moving("hammer_head", (0, 0, 0), runs="head"):
        box("steel", (.250, .1205, .070), (0, 0, FACE + .035), edge=.004)
        tail = [(.085, 0), (.066, .034), (-.066, .034), (-.085, 0)]          # dovetail with its wedge
        plate("steel", tail[::-1], .1205, (0, 0, FACE + .069), FRONT, edge=.002)
        low = FACE + .076
        side = [(.136, low), (.146, low + .012), (.146, low + .085), (.128, low + .110), (.116, low + .400), (.130, low + .420), (.130, low + .462), (.112, low + .480), (.060, low + .522)]
        plate("iron_cast", [(-x, z) for x, z in side[::-1]] + side, .180, turn=FRONT, edge=.008)
        for low_, high_ in ((1.180, 1.330), (1.470, 1.620)):
            z = (low_ + high_) / 2
            for s in (-1, 1):
                arm = [(.095, -.042), (.200, -.026), (.409, -.022), (.409, .022), (.200, .026), (.095, .042)]
                plate("iron_forged", [(s * x, q) for x, q in arm][::s], .044, (0, 0, z), FRONT, edge=.003)
                shoes(s, low_, high_)
                for q in (-1, 1):
                    rivet((s * .175, q * .022, z), towards((0, q, 0)), .011)
        # guild's mark, cast on both faces
        for q in (-1, 1):
            with placed((0, q * .090, low + .245), towards((0, q, 0))):
                plate("bronze", [(r * math.cos(a), r * math.sin(a)) for i in range(12) for f, r in ((-.3, .046), (-.17, .058), (.17, .058), (.3, .046)) for a in (2 * pi * (i + f) / 12,)], .008, (0, 0, .003), holes=[circle(.022, 20)], edge=.001)
        top = low + .515
        drive.stopped("iron_forged", .062, .062, top, BARB - .110, .012, .03)
        lathe("iron_forged", [(0, BARB - .112), (.044, BARB - .112), (.044, BARB - .092), (.030, BARB - .080), (.0155, BARB - .062), (.0155, BARB), (.055, BARB + .002), (.055, BARB + .012), (.012, BARB + .087), (0, BARB + .090)], sides=28)


def tongs():
    with moving("hammer_shank", (0, 0, 0), runs="ram"):
        box("iron_forged", (.068, .068, .150), (0, 0, l.PIN - .270), edge=.003)
        plate("iron_forged", rect(.090, .110), .022, (0, 0, l.PIN - .335), edge=.003)
        for q in (-1, 1):
            shape = [(-.034, l.PIN - .330), (-.030, PIVOT - .010), (-.018, PIVOT - .030), (.018, PIVOT - .030), (.030, PIVOT - .010), (.034, l.PIN - .330)]
            plate("iron_forged", shape, .012, (0, q * .034, 0), FRONT, edge=.002)
            lathe("iron_forged", [(0, 0), (.020, 0), (.020, .007), (.012, .011), (0, .011)], (0, q * .040, PIVOT), towards((0, q, 0)), 18)
            # springs of steel that keep the tongs shut
            sweep("steel", [(-q * (.026 + .150 * i / 8), q * .0135, PIVOT - .034 + .080 * (i / 8) ** 1.6) for i in range(9)], rect(.018, .004), edge=0)
        rod("steel", (0, -.046, PIVOT), (0, .046, PIVOT), .0125, 18)
    for side, name in ((1, "east"), (-1, "west")):
        y = side * .0135
        with moving(f"hammer_tongs_{name}", (0, 0, PIVOT), runs="tongs", side=side, wide=OPEN):
            with placed((0, y, 0)):
                deep = BARB - .002 - PIVOT                       # top of the hook
                outer = [(.018, -.018), (.075, -.110), (.108, -.250), (.106, -.370), (.092, deep - .006), (.062, deep - .034), (.030, deep - .036), (.018, deep - .012)]
                inner = [(.018, deep), (.060, deep), (.076, deep + .040), (.082, -.360), (.078, -.250), (.048, -.120), (-.010, -.022)]
                shape = [(side * a, b) for a, b in outer + inner]
                plate("iron_forged", shape[::-side], .022, turn=FRONT, edge=.003)
                arm = [(.012, -.020), (-.120, .012), (-ARM_X, ARM_Z - .011), (-ARM_X - .010, ARM_Z), (-ARM_X, ARM_Z + .011), (-.120, .046), (-.010, .024)]
                plate("iron_forged", [(side * a, b) for a, b in arm][::-side], .022, turn=FRONT, edge=.003)
                plate("iron_forged", circle(.027, 24), .023, turn=FRONT, holes=[circle(.0125, 18)], edge=.002)
            rod("steel", (-side * ARM_X, y, ARM_Z), (-side * ARM_X, side * .078, ARM_Z), .007, 12)
            lathe("bronze", [(.007, -.011), (.013, -.011), (.013, .011), (.007, .011), (.007, -.011)], (-side * ARM_X, side * .065, ARM_Z), towards((0, 1, 0)), 16)


def trips():
    """Fixed irons on the guides. The rollers of the tongs run against them when the ram comes up."""
    z = l.PIN + l.FALL - .420 + ARM_Z + .013 - ARM_X * OPEN
    for side in (-1, 1):
        x, y = -side * .460, side * .065
        t = -side
        for q in (-1, 1):                                        # clamp behind the guide
            box("iron_forged", (.012, .012, .060), (x + t * .030, q * .030, z + .030), edge=.002)
        box("iron_forged", (.014, .150, .050), (x + t * .025, side * .014, z + .030), edge=.002)
        plate("iron_forged", [(t * a, b) for a, b in ((.275, 0), (.330, 0), (.490, .006), (.490, .054), (.400, .040), (.290, .016), (.275, .012))][::t], .020, (0, y, z), FRONT, edge=.002)
        bolt((x + t * .032, -side * .044, z + .030), towards((t, 0, 0)), .016)


def buffers():
    """Oak blocks round the feet of the guides, leather on top: they catch the head when no iron lies under it."""
    hole = [(-.019, -.022), (.019, -.022), (.019, .022), (-.019, .022)]
    for s in (-1, 1):
        x = s * .457
        plate("oak_dark", rect(.092, .116), .168, (x, 0, 1.067), holes=[hole], edge=.005)
        for z in (1.010, 1.125):
            plate("iron_forged", rect(.104, .128), .022, (x, 0, z), holes=[rect(.091, .115)], edge=.002)
        for i in range(3):
            plate("leather", rect(.088 - .003 * i, .112 - .003 * i), .0085, (x, 0, 1.1505 + .009 * i), holes=[hole], edge=.002)


def raw():
    plate("iron_forged", IRON, l.LONG - .004, (0, 0, l.LONG / 2), edge=.004, grain=2)


def beaten():
    """Flat and broad, its edges wavy from the blows, one after each step."""
    d = random.Random(3)
    left, right = [], []
    for p in range(l.PARTS):
        for i in range(6):
            z = l.STEP * (p + i / 6) + .002
            bulge = .108 + .010 * math.sin(pi * i / 6) + d.uniform(-.001, .001)
            left.append((-bulge, z))
            right.append((bulge, z))
    left.append((-.106, l.LONG - .002))
    right.append((.106, l.LONG - .002))
    plate("iron_forged", [(x, -z) for x, z in left + right[::-1]], FLAT - .002, (0, FLAT / 2, 0), X90, edge=.004, grain=1)
