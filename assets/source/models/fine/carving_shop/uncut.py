"""Stone that is still to be cut: an area of its own, so that it throws no shade on what comes out from under it.

In the engine's slab it fills the four niches in thin courses; each sinks away as the chisels pass its height. Under the
saw it is the rough front of the slab and the stone in the cut behind it, both as high as the blades have not yet come."""
from carving_shop import figure, linkage as k, saw
from carving_shop.common import *

COURSES = 10


def course(i):
    a, b = figure.TIP * i / COURSES, figure.TIP * (i + 1) / COURSES
    rim = figure.outline(20)
    for n in range(4):
        part = clipped([(u * .998, v) for u, v in rim][::-1], [(-1, a), (1, a), (1, b), (-1, b)])
        if len(part) < 3:
            continue
        veined(plate("marble", [(u, v - a) for u, v in part], figure.GROUND - .006, ((n - 1.5) * k.PITCH, FACE + .0012 + (figure.GROUND - .006) / 2, 0), FRONT, edge=0))


def make():
    for i in range(COURSES):
        with moving(f"course_{i + 1}", (COPY, 0, k.FOOT + figure.TIP * i / COURSES), stretches="course", number=i):
            course(i)
    with moving("slab_plain", (SAW, FACE + DEEP / 2, BED), goes="plain"):
        saw.rough("marble", (LONG, DEEP, HIGH), (0, 0, HIGH / 2), 0, 3)
    with moving("kerf", (SAW, saw.BACK_CUT, BED), stretches="saw"):
        veined(box("marble", (LONG - .02, .021, HIGH), (0, 0, HIGH / 2), edge=0))
    with moving("crust", (SAW, FACE - .010, BED), stretches="saw"):
        saw.rough("marble", (LONG, .034, HIGH), (0, -.008, HIGH / 2), .016, 9)


from carving_shop.slim import lighten  # noqa: E402
make = lighten(make)
