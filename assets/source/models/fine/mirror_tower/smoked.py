"""The state smoked: all stands, the mirrors are black with soot, the lanterns are out."""
from mirror_tower.common import *
from mirror_tower.common import few


def make():
    with moving("pinion_smoked", PINION_AT, state="smoked"):
        pinion()
    with moving("small_smoked", SMALL_AT, TILT, state="smoked"):
        dial_pinion()
    with moving("shutters_up_smoked", (0, 0, 0), state="smoked"):
        for p in lantern_places():
            with placed(p + V((0, 0, .07))):
                shutter()
    with moving("wheel_smoked", (0, 0, WHEEL_Z), state="smoked"):
        wheel()
    for k in range(6):
        with moving(f"mirror_{k + 1}_smoked", *mirror_place(k), state="smoked"):
            mirror("iron_cast", "lead")
    with moving("pointer_smoked", DIAL, TILT, state="smoked"):
        pointer()
    few()
