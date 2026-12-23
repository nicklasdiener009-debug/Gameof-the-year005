"""State `felted` of the alarm bell: someone has wrapped the clapper and tied the hammers, all else rests."""
from alarm_bell import bell, works
from alarm_bell.frame import AXLE
from kit import moving
from alarm_bell.light import slim

GROUND = False


@slim()
def make():
    with moving("clapper_felted", (0, 0, AXLE - .30), state="felted"):
        bell.clapper(True)
    with moving("hammers_tied", (0, 0, 0), state="felted"):
        works.tied()
