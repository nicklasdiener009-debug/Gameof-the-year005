"""The state alarm: the wheel stands, each mirror turns on its post until all six look to one bearing, the pointer swings
there too, and the shutters fall and rise twice a second."""
from mirror_tower.common import *
from mirror_tower.common import few


def make():
    with moving("pinion_alarm", PINION_AT, state="alarm"):
        pinion()
    with moving("small_alarm", SMALL_AT, TILT, state="alarm"):
        dial_pinion()
    with moving("wheel_alarm", (0, 0, WHEEL_Z), state="alarm"):
        wheel()
    for k in range(6):
        place, turn = mirror_place(k)
        # its hollow looks inwards at rest, towards ANGLES[k] + 180
        turn_by = (BEARING - ANGLES[k] - 180 + 180) % 360 - 180
        with moving(f"mirror_{k + 1}_alarm", place, turn, state="alarm", runs="state", once=True, swing_by=turn_by):
            mirror("brass")
    with moving("pointer_alarm", DIAL, TILT, state="alarm", runs="state", once=True, swing_by=BEARING):
        pointer()
    for i, p in enumerate(lantern_places()):
        with moving(f"shutter_{i + 1}_alarm", p + V((0, 0, -.05)), state="alarm", runs="state", slide="z", amount=.1, ratio=2.0, phase=i * .5 % 1):
            shutter()
    few()
