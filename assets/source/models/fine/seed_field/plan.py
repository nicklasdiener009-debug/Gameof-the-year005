"""Where things stand in the Bedded Field."""
import math

SOUTH, NORTH = (-4.35, -.62), (.62, 4.40)           # the beds, along y
COLUMNS = ((-4.05, 2.50), (-1.10, 1.80), (1.10, 1.80), (4.05, 2.50))     # middle and width of each bed
SOIL = .34
ROCKERS = (-2.38, 2.38)                             # x of the two beams that lift the slat
CAM, OUT = .28, .14                                 # radius of the cam, how far it is set off
CRANK_R, CRANK_OUT = .21, .13                       # the crank that shakes the sieves
SIEVE_Y, SIEVE_Z, HUNG = 2.45, 1.90, 2.90           # sieves: their pin, their height, where their links hang
ROD = math.hypot(SIEVE_Y - .30, SIEVE_Z - 1.5)      # the long rod from the crank to the sieves


def crank(u):
    """The pin of the crank, (y, z), u turns after it stands on top."""
    return CRANK_OUT * math.sin(2 * math.pi * u), 1.5 + CRANK_OUT * math.cos(2 * math.pi * u)


def pin_y(u):
    """y of the pin at the sieves, where the long rod ends."""
    y, z = crank(u)
    return y + math.sqrt(ROD * ROD - (SIEVE_Z - z) ** 2)
