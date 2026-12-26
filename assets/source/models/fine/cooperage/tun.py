"""The great tun on its tall stand in the north-west, under a shingled spire: the liquid comes up to it from the south,
runs down from it through the copper pipe into the measure, and leaves in the north."""
from cooperage.const import *
from hearth.frame import brace as curved_brace
from parts.house import barrel, cover, coarse
from parts.shared import peg, timber
from workshops.shared import *

X, Y = TUN
LOW, TOP = TUN_LOW, TUN_HIGH
PX, PY = .86, .86               # half the stand
EAVE, APEX, WIDE = TOP + .10, 5.72, 1.27       # the spire: its eaves, tip, radius at the eaves
SIDES = 8


def stand():
    top = LOW - .02
    for sx in (-1, 1):
        for sy in (-1, 1):
            x, y = X + sx * PX, Y + sy * PY
            box("stone_cut", (.40, .40, .13), (x, y, .065), edge=.02)
            box("stone_cut", (.30, .30, .12), (x, y, .19), edge=.02)
            timber("oak", (x, y, .25), (x, y, top - .20), .20, .20, .032, .2)
            box("iron_forged", (.222, .222, .08), (x, y, .30), edge=.003)
            curved_brace((x - sx * .10, y, 1.35), (-sx, 0, 0), top - .20, .7, .12, .10)
            curved_brace((x, y - sy * .10, 1.35), (0, -sy, 0), top - .20, .7, .12, .10)
    for s in (-1, 1):
        carved((X - PX - .16, Y + s * PY, top - .11), (X + PX + .16, Y + s * PY, top - .11), .17, .18)
        carved((X + s * PX, Y - PY - .16, top - .11), (X + s * PX, Y + PY + .16, top - .11), .17, .175)
    for i in range(-2, 3):
        timber("oak_dark", (X + i * .33, Y - PY, top - .02), (X + i * .33, Y + PY, top - .02), .20, .08, .01)


def bulge(z):
    return TUN_R * (1 - .17 * (2 * (z - LOW) / (TOP - LOW) - 1) ** 2)


def cask():
    barrel((X, Y, LOW + .02), radius=TUN_R, high=TOP - LOW - .02, staves=30)
    for z in (LOW + .06, LOW + .52, TOP - .70, TOP - .16):
        a, b = bulge(z - .045) + .004, bulge(z + .045) + .004
        lathe("iron_forged", [(a - .01, z - .045), (a + .018, z - .045), (b + .018, z + .045), (b - .01, z + .045)], (X, Y, 0), sides=60)
        for i in range(10):
            t = 2 * pi * i / 10 + .2
            r = bulge(z) + .022
            rivet((X + r * math.cos(t), Y + r * math.sin(t), z), towards((math.cos(t), math.sin(t), 0)), .022)
    # the dial on the south face: how full the tun stands, its pointer geared by a toothed rim
    z = LOW + 1.08
    yf = Y - bulge(z) - .005
    with placed((X + .12, yf, z), X90):
        lathe("oak_dark", [(0, -.08), (.31, -.08), (.31, .03), (0, .03)], sides=32)
        gear("brass", 36, .0165, .035, (0, 0, .045), spokes=0, bore=.235, hub=.245, rim=.01)
        lathe("lime", [(0, .03), (.24, .03), (.24, .045), (0, .045)], sides=40)
        for i in range(12):
            a = 2 * pi * i / 12
            box("iron_forged", (.014, .05, .008), (.19 * math.sin(a), .19 * math.cos(a), .048), turned(0, 0, -a), edge=.001)
        box("iron_forged", (.022, .21, .010), (.052, .065, .058), turned(0, 0, -.68), edge=.002)
        lathe("brass", [(0, .05), (.035, .05), (.028, .07), (0, .075)], sides=20)
    # a brass tap low on the south-west
    t = math.radians(232)
    r = bulge(LOW + .30)
    p = V((X + r * math.cos(t), Y + r * math.sin(t), LOW + .30))
    out = V((math.cos(t), math.sin(t), 0))
    rod("brass", p - out * .05, p + out * .20, .045, 12)
    rod("brass", p + out * .14 + V((0, 0, .01)), p + out * .14 + V((0, 0, -.14)), .032, 12)
    rod("brass", p + out * .14, p + out * .14 + V((0, 0, .14)), .016, 8)
    with placed(p + out * .14 + V((0, 0, .14))):
        lathe("iron_forged", [(.058, -.010), (.078, -.010), (.078, .010), (.058, .010), (.058, -.010)], sides=20)
        for k in range(2):
            box("iron_forged", (.13, .014, .012), (0, 0, 0), turned(0, 0, pi / 2 * k), edge=.002)


def spire():
    """Eight steep shingled faces, lead-black ridges, a gear and a spike on top."""
    step = 2 * pi / SIDES
    apothem = WIDE * math.cos(step / 2)
    side = 2 * WIDE * math.sin(step / 2)
    rise = APEX - EAVE
    long = math.hypot(apothem, rise)
    for k in range(SIDES):
        a = k * step
        out = V((math.cos(a), math.sin(a), 0))
        along = V((-math.sin(a), math.cos(a), 0))
        up = (V((0, 0, rise)) - out * apothem) / long
        plane = Matrix((along, up, along.cross(up))).transposed().to_4x4()
        plane.translation = V((X, Y, EAVE)) + out * apothem
        outline = [(-side / 2, -.02), (side / 2, -.02), (0, long)]
        cover("green", plane, outline, seed=20 + k)
        plate("oak_dark", [(-side / 2, 0), (side / 2, 0), (0, long - .02)], .03, turn=plane @ at((0, 0, -.015)), edge=0, grain=0)
        # the ridge between two faces, a flat bar from the eave to the tip
        c = a + step / 2
        foot = V((X + WIDE * 1.012 * math.cos(c), Y + WIDE * 1.012 * math.sin(c), EAVE))
        forged([foot + V((math.cos(c), math.sin(c), 0)) * .05 + V((0, 0, .03)), foot + V((0, 0, .045)), V((X, Y, APEX + .05))],
               (-math.sin(c), math.cos(c), 0), .055, .022)
        lathe("iron_forged", [(0, -.03), (.035, -.015), (.02, .02), (.008, .07), (0, .10)], foot + V((math.cos(c), math.sin(c), 0)) * .05 + V((0, 0, .03)), sides=8)
    # ring under the eaves, rafters' ends sit on it
    for k in range(SIDES):
        a, b = k * step + step / 2, (k + 1) * step + step / 2
        r = WIDE - .10
        timber("oak", (X + r * math.cos(a), Y + r * math.sin(a), EAVE - .04), (X + r * math.cos(b), Y + r * math.sin(b), EAVE - .04), .09, .10, .012)
    lathe("iron_forged", [(.10, -.12), (.085, -.06), (.035, 0), (.03, .03), (.07, .06), (.025, .11), (.012, .20), (0, .30)], (X, Y, APEX), sides=16)
    with placed((X, Y, APEX + .15), X90):
        gear("brass", 12, .016, .018, spokes=0, bore=.011, hub=.02)


def make():
    stand()
    cask()
    spire()
    fold()
