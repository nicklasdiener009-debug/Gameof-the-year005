"""Sizes several areas share, and where the tipping gear stands at a turn of the shaft."""
import math

pi = math.pi
AXLE_Z = 3.70               # the pot tips round a line along y through (0, AXLE_Z)
POT_Y = -1.10
QR = 1.00                   # pitch radius of the quadrant
MOD = 2 * QR / 72
UP = 3.00                   # upper shaft
CRANK = (1.90, 3.00)        # x, z of the crank disc's axis
THROW, ROD = .40, 1.30
PIN_Z = 2.58                # pin of the rack
MID = CRANK[0] - math.sqrt(ROD ** 2 - (CRANK[1] - PIN_Z) ** 2)
WHEEL = (-1.80, -1.10)      # middle of the mould wheel
CTR = (1.50, 3.00)          # countershaft of the bellows: y, z
BELLOWS = (-.62, 0.0, .62)
ECC = .12
LIFT_HEAD = (-1.452, 6.282)     # y, z of the lift's top axle
CHAIN_X, CHAIN_R = 4.174, (.24, .10)
HINGE = (1.00, 1.75)        # y, z of the bellows' hinge
ARM = .50                   # hinge to the rod's foot
OPEN = .36                  # middle opening, radians


def tip(u):
    """u: share of the three turns. Gives crank pin (x, z), rack pin x, tilt of the pot (radians round +y)."""
    a = 2 * pi * u
    cx, cz = CRANK[0] + THROW * math.cos(a), CRANK[1] - THROW * math.sin(a)
    x = cx - math.sqrt(ROD ** 2 - (cz - PIN_Z) ** 2)
    return (cx, cz), x, -(x - MID) / QR


def lip(tilt, side):
    """Where the lip of the pot (side -1 west, 1 east) is."""
    x, z = side * .84, .58
    c, s = math.cos(tilt), math.sin(tilt)
    return (x * c + z * s, POT_Y, AXLE_Z - x * s + z * c)


def bellow(u, i):
    """Turns u of the countershaft (ratio -1): eccentric (dy, dz) and opening of bellows i."""
    a = -2 * pi * u + 2 * pi * i / 3
    dy, dz = ECC * math.cos(a), ECC * math.sin(a)
    return dy, dz, OPEN + math.asin(dz / ARM)
