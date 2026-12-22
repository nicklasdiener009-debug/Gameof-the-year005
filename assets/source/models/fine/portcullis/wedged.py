"""State `wedged` of the portcullis: an iron wedge in the eastern groove, the front grate half a metre up and askew on it.
The game holds `open` at 1/6 meanwhile, for the weights and the clockwork, see gate.py."""
from portcullis.gate import *

GROUND = False


def make():
    # askew by a finger: the east side lies on the wedge, the west has slid on
    lean = turned(0, math.atan2(-.022, 2.1))
    with moving("grate_front_wedged", (0, FRONT_Y, UP * WEDGED), lean, state="wedged"):
        front()
    with moving("grate_back_wedged", (0, BACK_Y, UP / 2 * WEDGED), state="wedged"):
        back()
    with moving("wedge", (0, 0, 0), state="wedged"):
        wedge()
