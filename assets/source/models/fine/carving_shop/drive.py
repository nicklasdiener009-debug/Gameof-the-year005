"""The drive of the Carving Shop: main shaft, the broad belt up to the line shaft, the crank shaft between middle and east bay.

The main shaft goes through the house at 1.5 m, between the twin columns, which hold its bearings. In the middle bay a broad
belt lifts the force to the line shaft, one and a half times as fast. From there three belts go off on stepped pulleys:
to the worm of the engine's cam (copier.py), to the grinding wheels (wheels.py), and to a short shaft whose pair of bevel
wheels turns the crank shaft: one stroke of saw and engine for every turn of the drive. The scraper takes its belt from the
main shaft itself."""
from carving_shop import carriage, linkage as k
from carving_shop.common import *
from hearth.drive import bevel, coupling

UP_X = -.42                                 # the belt between the shafts
STEP_X, COUNTER_Y = 1.30, -.80
STEPS = (.12, .16, .20)


def main_shaft():
    with moving("main_shaft", (0, 0, SHAFT), spin="x", ratio=-1.0):
        bearings = [LINES[0] - .86, LINES[0] + .28, LINES[1], LINES[2], LINES[3]]
        edges = [-4.96] + [e for x in bearings for e in (x - .075, x + .075)] + [4.96]
        for a, b in zip(edges[::2], edges[1::2]):
            r = .0465
            lathe("iron_forged", [(0, a), (r - .003, a), (r, a + .004), (r, b - .004), (r - .003, b), (0, b)], turn=Y90 @ turned(0, 0, pi / 8), sides=8, edge=.0025, rounds=1)
        for x in bearings:
            lathe("steel", [(.045, x - .077), (.045, x + .077)], turn=Y90, sides=32)
            for s in (-1, 1):
                collar(x + s * .097, 0, 0, (1, 0, 0), .046, .030, .015)
        for s in (-1, 1):
            with placed((s * 2, 0, 0)):
                coupling(s)
        pulley("oak", .36, .14, UP_X, 6, .046)
        pulley("oak", .08 * 1.5, .075, carriage.DUST_X - .44, bore=.046)
    r = carriage.CLIMB.b
    belt(carriage.DUST_X - .44, (0, SHAFT), .12, (r.x, r.y), .24, .06)
    belt(UP_X, (0, SHAFT), .36, (0, LINE), .24, .12, .007)


def held(x):
    """The bearings of both shafts between a pair of columns: iron bridges from ring to ring."""
    for z, r, wide in ((SHAFT, .046, .09), (LINE, .030, .07)):
        if z == LINE and x == LINES[3]:
            continue
        for s in (-1, 1):
            shape = [(-.115, -.045), (.115, -.045), (.115, .045), (-.115, .045)]
            box("iron_forged", (.022, .30, .070), (x + s * .100, 0, z - r - .055), edge=.004)
        box("iron_forged", (.24, .13, .020), (x, 0, z - r - .052), edge=.003)
        bearing(x, 0, z, r, wide)
        oil_cup((x, 0, z + r + .030), .9)


def line_shaft():
    with moving("line_shaft", (0, 0, LINE), spin="x", ratio=-FAST):
        rod("steel", (-1.24, 0, 0), (2.06, 0, 0), .030, 20, edge=.002)
        for x in (LINES[1], LINES[2]):
            for s in (-1, 1):
                collar(x + s * .062, 0, 0, (1, 0, 0), .030, .022, .012)
        pulley("oak", .24, .14, UP_X, 5, .030)
        for i, r in enumerate(STEPS):
            pulley("oak", r, .072, STEP_X + (i - 1) * .078, bore=.030)
        pulley("oak", .12, .075, COPY + k.PIVOT - k.CAM_AT + .50, bore=.030)
        pulley("oak", .16, .075, -1.10, bore=.030)
    belt(STEP_X, (0, LINE), STEPS[1], (COUNTER_Y, k.KZ), .24, .060)


def crank_shaft():
    bore = .024
    with moving("counter_shaft", (0, COUNTER_Y, k.KZ), spin="x", ratio=-1.0):
        rod("steel", (1.10, 0, 0), (k.KX - .075, 0, 0), .022, 18, edge=.002)
        for i, r in enumerate(STEPS):
            pulley("oak", .40 - r, .072, STEP_X + (i - 1) * .078, bore=.022)
        bevel("bronze", 24, 24, .0068, (k.KX, 0, 0), (-1, 0, 0), (0, -1, 0), bore=.022, hub=.040)
    with moving("crank_shaft", (k.KX, k.KY, k.KZ), spin="y", ratio=1.0):
        north = COUNTER_Y - k.KY
        bevel("bronze", 24, 24, .0068, (0, north, 0), (0, -1, 0), (-1, 0, 0), gap=True, bore=bore, hub=.042)
        rod("steel", (0, .075, 0), (0, north - .075, 0), bore, 20, edge=.002)
        # two webs: the pin of the saw between them, that of the engine before the front one, on the other side
        a, b = V((-k.SAW_THROW, 0, 0)), V((k.THROW, 0, 0))
        with placed((0, .058, 0), X90):
            plate("iron_forged", hull([(0, 0, .046), (a.x, 0, .032), (.055, 0, .050)]), .030, edge=.004)
        with placed((0, -.050, 0), X90):
            plate("iron_forged", hull([(a.x, 0, .032), (b.x, 0, .026)]), .024, edge=.004)
            lathe("gold", [(0, .011), (.030, .011), (.030, .016), (.022, .022), (0, .024)], (a.x, 0, 0), sides=18)
        rod("steel", (a.x, -.055, 0), (a.x, .060, 0), .0125, 16, edge=0)
        rod("steel", (b.x, -.050, 0), (b.x, -.182, 0), .0118, 16, edge=0)
        lathe("gold", [(0, 0), (.017, 0), (.017, .006), (.010, .011), (0, .012)], (b.x, -.182, 0), towards((0, -1, 0)), sides=16)
        for y in (.40, 1.0):
            for s in (-1, 1):
                collar(0, y + s * .046, 0, (0, 1, 0), bore, .018, .012)
    for y in (.40, 1.0):
        with placed((k.KX, k.KY + y, 0), turned(0, 0, pi / 2)):
            hanger(0, 0, HEAD, k.KZ, bore, .055, .18, .022)
    # the counter shaft hangs in two forks of its own, from bars between the columns' beam and the girder
    for x in (1.13, 1.52):
        hanger(x, COUNTER_Y, 3.86, k.KZ, .022, .050, .16, .020)
    for s in (-1, 1):
        timber("iron_forged", (LINES[1] + .08, COUNTER_Y + s * .19, 3.885), (LINES[2] - .08, COUNTER_Y + s * .19, 3.885), .040, .050, .005, .10)


def make():
    main_shaft()
    line_shaft()
    crank_shaft()
    for x in LINES[1:]:
        held(x)
    mark("slot_drive", (-4.9, 0, SHAFT))


from carving_shop.slim import lighten  # noqa: E402
make = lighten(make)
