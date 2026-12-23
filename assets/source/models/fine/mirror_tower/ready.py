"""The state ready: the wheel with its six bright mirrors turns once in 24 seconds, the pointer of the dial with it; the
shutters of the lanterns are up and the flames burn."""
from mirror_tower.common import *
from mirror_tower.common import few


def make():
    with moving("wheel_ready", (0, 0, WHEEL_Z), state="ready", states="ready alarm smoked", runs="state", spin="z", ratio=1 / 24):
        wheel()
        with placed((0, 0, -WHEEL_Z)):
            for k in range(6):
                with placed(*mirror_place(k)):
                    mirror("brass")
    with moving("pointer_ready", DIAL, TILT, state="ready", runs="state", spin="z", ratio=1 / 24):
        pointer()
    with moving("pinion_ready", PINION_AT, state="ready", runs="state", spin="z", ratio=-8 / 24):
        pinion()
    with moving("small_ready", SMALL_AT, TILT, state="ready", runs="state", spin="z", ratio=-4 / 24):
        dial_pinion()
    with moving("flames", (0, 0, 0), state="ready alarm"):
        for p in lantern_places():
            lathe("fire", [(0, -.12), (.055, -.07), (.06, 0), (.025, .09), (0, .16)], p, sides=10)
    with moving("shutters_up", (0, 0, 0), state="ready"):
        for p in lantern_places():
            with placed(p + V((0, 0, .07))):
                shutter()
    few()
