"""The stone bridge that carries the beam, with the gallery at its pivot and the stands of both axles.

Two walls stand side by side, each with one tall pointed arch; the beam's trunnions lie on their crowns and the rods of
pump and valve gear run down in the gap between them. Beside it the stone stands of the great axle and the drive shaft.
"""

from . import sizes as s
from .shapes import *

X, THICK = .93, .50                     # middle and thickness of a wall
CLEAR, SPRING, BAND = 3.40, 5.0, .36
TOP, CORNICE = 8.50, 8.75

def outer(z):
    """Half the length of a wall: two weathered set-offs."""
    return 2.92 if z < 2.78 else 2.92 - .30 * (z - 2.78) / .30 if z < 3.08 else 2.62 if z < 5.66 else 2.62 - .20 * (z - 5.66) / .22 if z < 5.88 else 2.42

def make():
    for t in (-1, 1):
        wall(t)
    cross()
    stands()
    floor()
    hatch()
    lean()

def wall(t):
    turn = turned(0, 0, pi / 2)
    with placed((t * X, 0, 0), turn):
        for q in (-1, 1):
            stack("stone_cut", [(0, 0), (0, .20), (.05, .28), (.05, .30)], 1.44, THICK + .20, (q * 2.30, 0, 0), edge=.012)
        pierced_wall("stone_cut", THICK, .58, .30, TOP, CLEAR, SPRING, BAND, outer, stones=7, long=1.05)
        # cornice and pinnacles
        for q in (-1, 1):
            mould = [(0, 0), (.06, .04), (.06, .09), (.14, .17), (.14, .25), (-THICK / 2, .25), (-THICK / 2, 0)]
            mitred("stone_cut", mould, -2.42, 2.42, place=(0, -q * THICK / 2, TOP), turn=turned(0, 0, 0 if q > 0 else pi), edge=.008)
            mitred("stone_cut", mould, -THICK / 2, THICK / 2, place=(q * 2.42, 0, TOP), turn=turned(0, 0, q * pi / 2), edge=.008)
            pinnacle(q * 2.18)
        # a slim shaft at each side of the opening, going on as a roll round the arch
        for f in (-1, 1):
            y = f * (THICK / 2 + .015)
            r, at_ = .052, CLEAR / 2 + .075
            for q in (-1, 1):
                lathe("stone_cut", [(.095, .30), (.095, .36), (.075, .40), (.080, .44), (r, .47), (r, SPRING - .20), (.062, SPRING - .19), (.062, SPRING - .165), (r, SPRING - .155), (.060, SPRING - .09), (.092, SPRING - .035), (.092, SPRING)],
                      (q * at_, y, 0), sides=11)
                box("stone_cut", (.21, .21, .05), (q * at_, y, SPRING + .02), edge=.008, rounds=1)
            line = [(p, y, z) for p, z in outward(pointed(CLEAR, SPRING + .045, 12), .075)]
            sweep("stone_cut", line, circle(.048, 10))
            line = [(p, y, z) for p, z in outward(pointed(CLEAR, SPRING, 12), BAND + .02)]
            sweep("stone_cut", line, [(-.045, -.03), (.045, -.03), (.045, .0), (.0, .045), (-.045, .045)])
        # a rose let into the stone on each side of the crown
        for q in (-1, 1):
            for f in (-1, 1):
                rose((q * 1.86, f * (THICK / 2), 7.78), f)
    bearing((t * X, 0, s.PIVOT[1]), "x", .105, .34, s.PIVOT[1] - CORNICE)

PIT = (-2.08, -1.32, -1.62, 6.95)       # the two wheels dip into a slot of the floor

def floor():
    """Flagstones, with a kerb round the slot for the wheels."""
    a, b, c, d = PIT
    flags(-4.75, a - .15, -2.42, 5.62)
    flags(b + .15, 1.55, -5.55, 5.62)
    flags(a - .15, b + .15, -5.55, c - .15)
    for x in (a - .075, b + .075):
        for i in range(6):
            y0, y1 = c - .15 + (d - c + .30) * i / 6, c - .15 + (d - c + .30) * (i + 1) / 6
            box("stone_cut", (.15, y1 - y0 - .006, .14), (x, (y0 + y1) / 2, .07), edge=.012, rounds=1)
    for y in (c - .075, d + .075):
        box("stone_cut", (b - a - .006, .15, .14), ((a + b) / 2, y, .07), edge=.012, rounds=1)

def pinnacle(y):
    with placed((y, 0, CORNICE)):
        stack("stone_cut", [(0, 0), (0, .10), (.045, .14), (.045, .48), (.015, .52), (.015, .57)], .36, .36, edge=.008)
        lathe("stone_cut", [(.20, .57), (.025, 1.22), (.025, 1.24), (.055, 1.27), (.060, 1.30), (.035, 1.34), (.0, 1.40)], turn=turned(0, 0, pi / 4), sides=4, edge=.006, rounds=1, sharp=50)
        for a in range(4):                      # small gables on its four sides
            with placed(turn=turned(0, 0, pi / 2 * a)):
                plate("stone_cut", [(-.13, .50), (.13, .50), (0, .78)], .05, (0, -.165, 0), FRONT, edge=.006, rounds=1)

def hatch():
    """The place for a key part (slot `works`): a forged door in the pier beside the drive shaft."""
    x = -X - THICK / 2
    with placed((x, -2.27, 1.18), turned(0, 0, -pi / 2)):
        pointed_frame("stone_cut", .44, .36, .10, .07, (0, -.030, -.28), FRONT, steps=7, edge=.008, rounds=1)
        box("stone_cut", (.74, .13, .08), (0, -.035, -.32), edge=.010, rounds=1)
        plate("iron_forged", arch_outline(.43, -.28, .08, 1.0, 7), .030, (0, -.012, 0), FRONT, holes=[circle(.092, 28, (0, .03))], edge=.004, rounds=1)
        ring_of("bronze", .118, .088, 0, .016, (0, -.027, .03), FRONT, 28)
        drive.gear("brass", 22, .0072, .010, (0, -.008, .03), FRONT, spokes=5, bore=.010)
        drive.gear("bronze", 11, .0072, .010, (.095, -.004, .098), FRONT, spokes=0, bore=.008)
        for z in (-.17, .15):
            plate("iron_forged", [(-.225, -.018), (-.05, -.012), (-.02, -.022), (.01, 0), (-.02, .022), (-.05, .012), (-.225, .018)], .008, (0, -.030, z if z < 0 else .185), FRONT, edge=.002, rounds=1)
            rod("iron_forged", (-.225, -.034, (z if z < 0 else .185) - .03), (-.225, -.034, (z if z < 0 else .185) + .03), .012, 10, edge=0)
        ring_of("iron_forged", .032, .021, -.006, .006, (.15, -.045, -.10), FRONT, 14)


def rose(place, f):
    with placed(place, FRONT if f < 0 else FRONT @ turned(0, pi)):
        lathe("stone_cut", [(.235, .0), (.235, .035), (.215, .050), (.190, .050), (.175, .020), (.0, .012)], sides=32)
        for i in range(6):
            a = pi / 3 * i
            lathe("stone_cut", [(.066, .012), (.066, .034), (.050, .042), (.038, .020), (0, .018)], (.112 * math.cos(a), .112 * math.sin(a), 0), sides=12)
        lathe("bronze", [(.048, .012), (.048, .040), (.030, .058), (0, .062)], sides=14)

def cross():
    """Two arches across the gap tie the walls together."""
    clear = 2 * (X - THICK / 2)
    for q in (-1, 1):
        pierced_wall("stone_cut", .42, .46, 5.30, 7.14, clear, 5.30, .20, lambda z: clear / 2 - .002, (0, q * 2.10, 0), sharp=1.0, stones=5, edge=.006)

def stands():
    """The stands of the great axle and of the drive shaft."""
    y, z = s.AXLE
    turn = turned(0, 0, pi / 2)
    for x, wide in ((-.70, .42), (-2.42, .52)):
        foot, bore = .36, .13
        top = z - foot
        with placed((x, y, 0), turn):
            stack("stone_cut", [(0, 0), (0, .18), (.05, .26)], 1.70, wide + (.12 if x < -1 else 0), edge=.010)
            for q in (-1, 1):
                bow = [(p, h) for p, h in pointed(.72, 1.35, 7)[7:-1]]
                bow = [(max(.004, p), h) for p, h in bow]
                shape = [(.36, .263), (.74, .263), (.63, top - .292), (.004, top - .292)] + bow
                plate("stone_cut", [(q * p, h) for p, h in shape][::q], wide, turn=FRONT, edge=.012, rounds=1, grain=2)
            box("stone_cut", (1.42, wide, .285), (0, 0, top - .145), edge=.010, rounds=1, grain=0)
            box("oak_dark", (1.10, wide - .08, .07), (0, 0, top + .035), edge=.006, rounds=1)
        bearing((x, y, z), "x", bore, .30, foot - .07)
    for x, bore in ((-4.30, .0475), (-2.42, .0705), (-.93, .0705)):
        foot = .26
        with placed((x, 0, 0)):
            stack("stone_cut", [(0, 0), (0, .16), (.05, .24)], .52, .86, edge=.010)
            arched_block("stone_cut", .70, s.SHAFT[1] - foot - .08, .36, .26, .62, turn=turn, low=.24)
            box("stone_cut", (.42, .76, .08), (0, 0, s.SHAFT[1] - foot - .04), edge=.010, rounds=1)
        bearing((x, 0, s.SHAFT[1]), "x", bore, .20, foot)
