"""Roof of the storehouse: clay tile, its ridge from south to north; the loft behind the hatch in the south."""
from storehouse.sizes import *

LOFT = HEAD + .245                  # top of its planks
END = -1.51


def make():
    with placed(turn=turned(0, 0, pi / 2)):
        gable_roof("tile", LONG, SPAN, EAVES, PITCH, over=.55, ends=.45, most=13000)
    for x in (-1.75, -.875, 0, .875, 1.75):
        timber("oak", (x, -4.30, HEAD + .13), (x, FRAMES[1] + .02, HEAD + .13), .09, .14, .008, .10)
    planks(-2.12, 2.12, -4.28, END, LOFT, .045, .20, "x", nails=False)
    crate((-.62, -3.55, LOFT), (.66, .46, .44), .15, seed=2)
    crate((-.60, -3.55, LOFT + .46), (.50, .40, .34), -.10, seed=3)
    barrel((.55, -3.60, LOFT), .24, .62)
    barrel((.98, -3.20, LOFT), .22, .56)
