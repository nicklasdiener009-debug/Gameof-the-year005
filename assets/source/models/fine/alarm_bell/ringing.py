"""State `ringing` of the alarm bell: the bell in full swing, the works running, the shutters open. The same parts as in the
other areas, once more as nodes that move, see moves.py."""
from alarm_bell import bell, shutters, works
from alarm_bell.frame import AXLE
from kit import moving
from alarm_bell.light import slim

GROUND = False


@slim()
def make():
    extras = dict(state="ringing", runs="state")
    bell.hanging("_swinging", ratio=1 / 3, **extras)
    with moving("clapper_swinging", (0, 0, AXLE - .30), ratio=1 / 3, **extras):
        bell.clapper()
    shutters.iris("_opening", once=True, ratio=1.0, **extras)
    works.moving_parts("_ringing", True, **extras)
