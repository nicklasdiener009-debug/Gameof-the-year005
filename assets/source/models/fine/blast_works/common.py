"""Where things stand in the Great Blast Works, and a few shapes several of its areas use. Metres, x east, y north.

The furnace stands in the middle, the two blowing houses west and east, the casting floor north, the goods come in
from the south. Force: the shaft from the side turns a pinion, that a great wheel on the crank (1 turn in 4), the crank
rocks the beam, the beam pumps both cylinders, their air goes through the eight flying pipes into the furnace.
Extras: the casting table steps a twelfth every 4 turns; the ladle rides its ring rail once in that time.
"""
import kit
from parts.machine import *
from blast_works.thrift import diet, spare

spare(globals())
# near twins drawn as one surface
SAME = {"iron_cast": "iron_forged", "steel": "iron_forged", "leather": "iron_forged", "copper_old": "bronze", "brick_fire": "brick_laid",
        "oak_dark": "oak", "slate": "iron_forged", "fire": "hot_red", "heart": "hot_red", "glass_red": "hot_red", "glass_blue": "hot_red", "glass_gold": "hot_red", "liquid": "iron_forged"}

SIDES = (-1, 1)
EAVE = 12.2
# beam engine (s = -1 west, 1 east)
BEAM_X, WHEEL_X = 12.0, 13.5
PIVOT = 10.4
PIN_A = 2.2                     # from the pivot to the pin of the connecting rod
CRANK_Y, CRANK_Z = -2.2, 1.5 + math.sqrt(3.6 ** 2 - 2.2 ** 2)
THROW = .55
ROD = PIVOT - CRANK_Z
END_A = 4.4                     # from the pivot to the ends of the beam
LINK = 1.3
CYL_TOP = 6.4
# casting floor
TABLE = V((0, 8.8, 0))
MOULD_R = 2.8
RAIL_Z = 5.7


def light():
    """Less where it is not seen; a building of 30 m needs no points for shade every 9 cm. Call last in make()."""
    diet(SAME, small=.6, grid=2.5)


def polar(r, a, z=0.0):
    return V((r * math.cos(a), r * math.sin(a), z))


def ring(surface, r, z, wide, high, sides=64, **more):
    """A band round the z axis with chamfered corners."""
    c = min(wide, high) * .25
    a, b = r - wide / 2, r + wide / 2
    line = [(a, z), (b - c, z), (b, z + c), (b, z + high - c), (b - c, z + high), (a, z + high), (a, z)]
    return lathe(surface, line, sides=sides, **more)


def pier(x, y, high, wide=.7, low=0.0, surface="stone_cut", shafts=True):
    """A clustered gothic pier: stepped foot, a core with four slim shafts, a bound middle and a capital."""
    w = wide
    stack(surface, [(0, 0), (0, .28), (.05, .33), (.05, .55), (.13, .66)], w * 1.45, w * 1.45, (x, y, low))
    stack(surface, [(0, .6), (0, high - .42)], w * .72, w * .72, (x, y, low))
    if shafts:
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            px, py = x + dx * w * .40, y + dy * w * .40
            lathe(surface, [(w * .2, 0), (w * .2, .07), (w * .13, .14), (w * .13, high - 1.14), (w * .19, high - 1.02)], (px, py, low + .6), sides=12)
    ring_z = low + high * .52
    stack("iron_forged", [(0, 0), (0, .09)], w * 1.06, w * 1.06, (x, y, ring_z), edge=.008)
    stack(surface, [(.1, 0), (.02, .14), (0, .18), (0, .28), (.04, .3), (-.02, .34), (-.02, .42)], w * 1.22, w * 1.22, (x, y, low + high - .42))


def pinnacle(x, y, z, high, wide, gilt=True):
    stack("stone_cut", [(0, 0), (0, high * .3), (-.05, high * .33), (-.05, high * .37), (.02, high * .4)], wide, wide, (x, y, z))
    lathe("slate", [(wide * .52, 0), (wide * .06, high * .55), (0, high * .56)], (x, y, z + high * .4), turned(0, 0, pi / 4), 4)
    if gilt:
        lathe("gold", [(0, 0), (wide * .1, .04), (wide * .04, .1), (wide * .13, .17), (wide * .03, .25), (0, high * .14 + .2)], (x, y, z + high * .9), sides=10)
    for k in range(4):
        with placed((x, y, z + high * .3), turned(0, 0, k * pi / 2)):
            plate("stone_cut", [(-wide * .5, 0), (wide * .5, 0), (0, high * .22)], .05, (0, -wide * .55, 0), X90)


def lantern(x, y, z, s=1.0):
    """A small hanging lantern; z is its middle."""
    for k in range(6):
        p = polar(.13 * s, k * pi / 3)
        rod("iron_forged", (x + p.x, y + p.y, z - .2 * s), (x + p.x, y + p.y, z + .2 * s), .012 * s, sides=6)
    lathe("iron_forged", [(0, -.28), (.1, -.24), (.16, -.2), (.13, -.18), (0, -.18)], (x, y, z), sides=12) if s == 1 else None
    lathe("iron_forged", [(0, .2), (.17, .2), (.05, .34), (.02, .42), (0, .43)], (x, y, z), sides=12)
    lathe("heart", [(0, -.12), (.07, -.06), (.07, .04), (0, .13)], (x, y, z), sides=10)
