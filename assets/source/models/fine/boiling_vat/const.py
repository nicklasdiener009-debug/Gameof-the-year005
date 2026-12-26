"""Sizes that the areas share (metres; x east, y north, z up)."""
import math

pi = math.pi
VATS = (-4.9, -1.75, 1.75)          # y of the three vats, south to north
RIM, SURF = 1.99, 1.80              # top of a vat, top of the liquid
R_VAT, R_RING = 1.40, 1.50
ZR = 6.9                            # the shaft under the ridge
CROWN = (24, 36, 48)                # teeth on the three upright shafts, all driven by 12
SIDE = (1, 1, 1)                    # which side of its crossing each 12 wheel sits (+1 north)
MOD = .04
WY, WZ, WR = 4.35, 2.47, .92        # ladle wheel: axle and circle of the pins
LADLES = 12
BASIN = (3.36, 5.36, 1.75)          # y from, to, rim
IN_A, IN_B = (2.5, -7.45, 1.0), (.95, -6.05, 2.05)     # sloping belts: foot and top (x mirrored)
CHUTE = ((5.53, 2.36), (6.55, 1.08))                    # y, z
BELT_OUT = 6.45                      # where the belt to the north starts
EAVE, TOP = 3.60, 8.50            # springing and tip of the great pointed arches
WHEEL_Y = -7.42                     # the great vapour wheel before the south gable
CHIM = (2.95, 2.6)                   # the stack, east of the third vat
POSTS_Y = (-7.2, -3.35, .95, 4.6, 7.7)
POST_X = 3.9
