"""The train of wheels: main shaft with its stands, the two side shafts, the mast of the stirrer, the heart.

The main shaft goes straight through from west to east at height 1.5 and turns -1 round +x. It gives its force away four
times, each time by a pair of bevel wheels:
    west side shaft, x -4.72   24 : 48, south to the foot of the west hoist
    mast, x -1.40              24 : 48, up to the level shaft of the stirrer (bell.py)
    fire iron, x .20           24 : 24, down (rake.py)
    east side shaft, x 4.37    24 : 48, south to the east hoist and north to dial and pump of the tower
At a hoist a short upright shaft takes the side shaft's force down, because the hoists stand askew: 24 : 24 and 24 : 48.
The heart sits in its cage beside the shaft, on its own small wheel of 48: it sets the pace.
"""
from parts import shaft_leg
from still.common import *

ENDS = 7.265                            # the outer stands, close behind the couplings
BEARINGS = (-ENDS, -5.60, -3.05, 1.20, 3.30, 5.55, ENDS)
FINE = .0085
HEART = V((2.55, -.36, SHAFT))          # the heart's middle
YZ = drive.YZ
SOOT = [((BELL.x, -.2, 2.6), .9, .5)]


def main_shaft():
    with moving("main_shaft", (0, 0, SHAFT), spin="x", ratio=MAIN):
        turns = [(x - .0725, x + .0725) for x in BEARINGS]
        edges = [-7.46] + [e for pair in turns for e in pair] + [7.46]
        for a, b in zip(edges[::2], edges[1::2]):
            kit.lathe("iron_forged", [(0, a), (.0465, a), (.0465, b), (0, b)], turn=Y90 @ turned(0, 0, pi / 8), sides=8, edge=.0025, rounds=1)
        for a, b in turns:
            lathe("steel", [(.045, a - .002), (.045, b + .002)], turn=Y90, sides=32)
        for s in (-1, 1):
            with placed((s * 4.5, 0, 0)):
                drive.coupling(s)
        for x in BEARINGS:
            for s in (-1, 1):
                if abs(x + s * .1) < 7.3:
                    drive.collar(x + s * .097, 0, 0, (1, 0, 0), .046, .030, .015)
        for x in (SIDES[0], BELL.x, .20, SIDES[1]):
            bevel("bronze", 24, 24 if x == .20 else 48, FINE, (x, 0, 0), (1, 0, 0), (0, 0, 1) if x == BELL.x else (0, 0, -1) if x == .20 else (0, 1, 0), bore=.044, hub=.060)
        gear("iron_forged", 24, .010, .036, (HEART.x + .235, 0, 0), Y90, spokes=0, bore=.044, hub=.068, phase=pi / 2)


def side_shafts():
    for i in (0, 1):
        x, end = SIDES[i], STUBS[i].y
        for name, way, ratio, far in (("south", -1, SOUTH, -end), ("north", 1, NORTH, 3.40)):
            if i == 0 and name == "north":
                continue
            with moving(f"side_{i + 1}_{name}", (x, 0, SHAFT), spin="y", ratio=ratio):
                bevel("iron_forged", 48, 24, FINE, (0, 0, 0), (0, way, 0), (1, 0, 0), gap=True, bore=.036, hub=.070)
                if way < 0:
                    eight("iron_forged", (0, -.075, 0), (0, -far + .075, 0), .038)
                    bevel("bronze", 24, 24, .0095, (0, -far, 0), (0, 1, 0), (0, 0, -1), bore=.036, hub=.064)
                    legs = (-.62, -3.60)
                else:
                    eight("iron_forged", (0, .075, 0), (0, far, 0), .034)
                    bevel("bronze", 24, 24, .012, (0, 2.5, 0), (0, -1, 0), (0, 0, 1), gap=True, bore=.033, hub=.064)
                    legs = (.62, 2.02)
                for y in legs:
                    drive.collar(0, y - .12, 0, (0, 1, 0), .036, .026, .013)
            for y in legs:
                with placed((x, y, 0)):
                    shaft_leg.make()
        with moving(f"stub_{i + 1}", (x, end, SHAFT), spin="z", ratio=STUBBED):
            with placed((0, 0, -SHAFT)):
                low = FOOT_Z + (.06 if STUB_OUT[i].z > 0 else -.22)
                eight("iron_forged", (0, 0, low), (0, 0, SHAFT - .07), .030)
                bevel("iron_forged", 24, 24, .0095, (0, 0, SHAFT), (0, 0, -1), (0, 1, 0), gap=True, bore=.029, hub=.058)
                bevel("bronze", 24, 48, .0095, (0, 0, FOOT_Z), STUB_OUT[i], -AXLES[i], bore=.029, hub=.056)
        stub_stand(i)


def stub_stand(i):
    """A stone foot and a forged fork that hold the short upright shaft and the end of the hoist's axle."""
    p, out = STUBS[i], AXLES[i]
    side = Z.cross(out)
    with placed(p):
        lathe("stone_cut", [(0, 0), (.27, 0), (.27, .12), (.235, .165), (0, .165)], out * .10, turned(0, 0, math.atan2(out.y, out.x) + pi / 8), 8, edge=.006)
        for z in ((.50 if STUB_OUT[i].z < 0 else 1.04), 1.24):
            bush((0, 0, z), Z, .031, .060, .022)
            sweep("iron_forged", bowed([out * .045 + Z * z, out * .12 + Z * z, out * .225 + Z * (z - .03)], 4), rect(.040, .022), edge=.003)
        beam("iron_forged", out * .24 + Z * .16, out * .24 + Z * 1.36, .046, .046, edge=.005)
        lathe("iron_forged", [(.034, 0), (.026, .02), (.012, .035), (.016, .05), (0, .085)], out * .24 + Z * 1.36, turned(0, 0, pi / 4), 8)
        lathe("bronze", [(0, .165), (.055, .165), (.055, .185), (.040, .20), (.040, .23), (0, .23)], sides=16) if STUB_OUT[i].z < 0 else None


def mast():
    """Two forged uprights tied by pointed arches, with the stirrer's shaft between them; it holds the bell in the north."""
    x, y = BELL.x, 0
    with moving("mast_shaft", (x, y, SHAFT), spin="z", ratio=MAST):
        with placed((0, 0, -SHAFT)):
            eight("iron_forged", (0, 0, SHAFT + .07), (0, 0, LEVEL - .07), .034)
            bevel("iron_forged", 48, 24, FINE, (0, 0, SHAFT), (0, 0, 1), (1, 0, 0), gap=True, bore=.033, hub=.072)
            bevel("bronze", 24, 24, .0095, (0, 0, LEVEL), (0, 0, -1), (0, -1, 0), bore=.033, hub=.060)
            for z in (2.52, 4.52, 6.52):
                drive.collar(0, 0, z, (0, 0, 1), .034, .026, .013)
    back, half = .27, .20               # the uprights stand north of the shafts
    with placed((x, back, 0)):
        for s in (-1, 1):
            drive.stack("stone_cut", [(0, 0), (0, .16), (.018, .20), (.018, .24), (.035, .30)], .26, .30, (s * half, 0, 0), edge=.006)
            timber("iron_forged", (s * half, 0, .30), (s * half, 0, 8.95), .042, .060, .008, .10)
            lathe("bronze", [(.036, 0), (.044, .01), (.030, .03), (.016, .05), (.026, .075), (.020, .105), (.006, .17), (0, .18)], (s * half, 0, 8.95), sides=12)
        for k in range(6):
            z = 2.05 + 1.12 * k
            with placed((0, 0, z)):
                pointed_frame("iron_forged", 2 * half - .044, .52, .020, .016, turn=X90, steps=8, edge=.002, rounds=1)
            tube("iron_forged", (0, -.008, z + .20), (0, .008, z + .20), .100, .082, 20, 0)
        for z in (2.40, 4.40, 6.40, 8.20):   # arms with a bush each
            for s in (-1, 1):
                sweep("iron_forged", bowed([(s * half, -.02, z), (s * half * .9, -.11, z), (s * .075, -back + .045, z), (s * .045, -back, z)], 4), rect(.034, .016), edge=.002)
            bush((0, -back, z), Z, .035, .055, .020)
        # the level shaft's bearing
        for s in (-1, 1):
            sweep("iron_forged", bowed([(s * half, -.02, 8.80), (s * half * .95, -.30, 8.83), (s * .10, -.62, 8.72), (s * .035, -.66, LEVEL + .045)], 5), rect(.030, .016), edge=.002)
        bush((0, -.66, LEVEL), Y, .031, .06, .022)
        # two struts to the bell's hoop, each with a stay under it
        r = bell_r(HOOP) + .100
        for s in (-1, 1):
            q = BELL + polar(r, pi / 2 - s * .13, HOOP) - V((x, back, 0))
            beam("iron_forged", (s * half, -.02, HOOP), q, .022, .044, edge=.003)
            rod("iron_forged", (s * half, -.02, HOOP - .80), q, .013, 8)
            with placed(q, turned(0, 0, pi / 2 - s * .13)):
                box("iron_forged", (.050, .085, .085), (.004, 0, 0), edge=.005)
                bolt((.030, .02, .02), towards(X), .018, washer=False)
        plate("bronze", [(q_ * math.cos(a), q_ * math.sin(a)) for i in range(12) for f, q_ in ((-.3, .105), (-.17, .135), (.17, .135), (.3, .105)) for a in (2 * pi * (i + f) / 12,)], .014, (0, 0, 8.98), X90, holes=[circle(.055, 24)], edge=.002)
        box("iron_forged", (2 * half, .030, .030), (0, 0, 8.86), edge=.003)


def heart():
    """The key part: a beating heart of amber light in a small bronze cage on a stone post, geared to the shaft."""
    x, y, z = HEART
    with placed((x, y, 0)):
        drive.stack("stone_cut", [(0, 0), (0, .14), (.016, .18), (.030, .20), (.075, .24), (.075, 1.02), (.060, 1.05), (.030, 1.09), (.022, 1.12), (.022, 1.17), (.035, 1.20)], .42, .42, edge=.005)
        for i in range(4):
            with placed(turn=turned(0, 0, pi / 2 * i)):
                pointed_frame("stone_cut", .13, .42, .020, .014, (0, -.142, .34), X90, steps=6, edge=.003, rounds=1)
        lathe("bronze", [(0, 1.20), (.150, 1.20), (.156, 1.21), (.156, 1.235), (.140, 1.245), (.125, 1.26), (.05, 1.285), (0, 1.285)], sides=32)
        for i in range(8):
            a = pi / 4 * i + pi / 8
            path = [polar(r, a, h) for r, h in ((.128, 1.25), (.140, 1.36), (.142, 1.50), (.132, 1.62), (.100, 1.72), (.055, 1.79), (.015, 1.835))]
            drawn("bronze", bowed(path, 3), rect(.010, .016), lambda t: 1.1 - .4 * t, edge=.002)
        for h, r in ((1.42, .143), (1.60, .137)):
            lathe("bronze", [(r - .006, h - .007), (r + .006, h - .007), (r + .006, h + .007), (r - .006, h + .007), (r - .006, h - .007)], sides=32)
        lathe("bronze", [(0, 1.80), (.030, 1.81), (.034, 1.83), (.016, 1.85), (.022, 1.875), (.012, 1.91), (0, 1.955)], sides=14)
        rod("bronze", (0, 0, 1.28), (0, 0, 1.40), .012, 10)
        # the heart: twelve ribs of light in a girdle
        n = 12
        rings = [[polar(r * (1 + .10 * (k % 2)), 2 * pi * k / (2 * n), h) for k in range(2 * n)] for r, h in ((.010, 1.395), (.045, 1.425), (.068, 1.475), (.072, 1.52), (.055, 1.57), (.025, 1.605), (.004, 1.615))]
        loft("heart", rings)
        lathe("gold", [(.076, 1.488), (.084, 1.488), (.084, 1.504), (.076, 1.504), (.076, 1.488)], sides=24)
        mark("slot_key_part", (0, 0, 1.50))
        # its axle to the wheel on the shaft
        rod("steel", (.140, 0, SHAFT), (.300, 0, SHAFT), .016, 12)
        bush((.150, 0, SHAFT), X, .017, .034, .014)
    with moving("heart_wheel", (x + .235, y, z), spin="x", ratio=-MAIN / 2):
        gear("bronze", 48, .010, .026, turn=Y90, spokes=6, bore=.016, hub=.038, phase=pi / 48 - pi / 48)
    mark("slot_drive", (-5.0, 0, SHAFT))
    mark("slot_tool", (BELL.x, -.45, 8.55))
    mark("slot_mount", (x, y - .25, 1.0))


def make():
    main_shaft()
    for x in BEARINGS:
        drive.stand(x, 0)
    side_shafts()
    mast()
    heart()


from still.slim import lighten  # noqa: E402
make = lighten(make)
