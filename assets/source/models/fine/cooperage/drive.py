"""The force: the lifted shaft with its two portals, a pair of bevels and a pair of spurs up to the cam shaft, and at the
south end of the cam shaft the great brass wheel that carries it over the three lifts."""
from cooperage.const import *
from workshops.portal import lifted_shaft
from workshops.shared import *


def spur(phase):
    with placed(turn=X90):
        gear("iron_forged", 24, (CAM - HIGH) / 24 * .985, .08, spokes=6, bore=.056, phase=phase)


def on_the_upper_shaft():
    drive.bevel("iron_forged", 24, 24, .02, (0, 0, 0), (-1, 0, 0), (0, 1, 0), bore=.048)


def camshaft():
    with moving("cam_shaft", (0, 0, CAM), spin="y", ratio=-1.0):
        rod("iron_forged", (0, -4.86, 0), (0, 1.2, 0), .055, 12)
        with placed((0, .55, 0)):
            spur(pi / 24)
        for name, (y, _, _) in STROKES.items():
            line = [(lobe(name, a) * math.cos(a), lobe(name, a) * math.sin(a)) for a in (2 * pi * i / 64 for i in range(64))]
            plate("steel", line, .09, (0, y, 0), X90, edge=.006)
            collar(0, y + .085, 0, (0, 1, 0), .055, .034, .016)
        # the great wheel: its weight carries the shaft over the lifts
        with placed((0, -4.72, 0), X90):
            gear("brass", 36, .027, .055, spokes=0, bore=.40, hub=.38, rim=.02)
            curved_spokes(6, .085, .42, .030, bend=.5, slim=.036, wide=(.055, .085), surface="brass")
            lathe("bronze", [(.056, -.07), (.10, -.07), (.115, -.05), (.115, .05), (.10, .07), (.056, .07), (.056, -.07)], sides=32)
            for i in range(6):
                a = 2 * pi * (i + .5) / 6
                for s in (-1, 1):
                    rivet((.445 * math.cos(a), .445 * math.sin(a), s * .028), towards((0, 0, s)), .016)
        lathe("brass", [(0, 0), (.075, 0), (.070, .025), (.035, .05), (.02, .09), (0, .10)], (0, -4.86, 0), towards((0, -1, 0)), sides=20)
    with moving("stub", (0, 0, HIGH), spin="y", ratio=1.0):
        rod("iron_forged", (0, .19, 0), (0, .66, 0), .045, 8)
        drive.bevel("bronze", 24, 24, .02, (0, 0, 0), (0, 1, 0), (-1, 0, 0), gap=True, bore=.046)
        with placed((0, .55, 0)):
            spur(0)
    lathe("bronze", [(.048, -.04), (.085, -.04), (.085, .04), (.048, .04), (.048, -.04)], (0, .38, HIGH), X90, 20)
    for s in (-1, 1):                       # the stub's bearing hangs from a cross bar on the two beams
        forged([(s * .075, .38, HIGH), (s * .20, .38, HIGH + .04), (s * .62, .38, BEAM_Z - .10), (s * BEAM_X, .38, BEAM_Z - .075)], (0, 1, 0), .06, .028)


def make():
    lifted_shaft(3.5, HIGH, 1.7, carried=on_the_upper_shaft)
    camshaft()
    for s, port in ((-1, "port_drive"), (1, "port_drive_2")):
        mark(port, (s * 3.5, 0, SHAFT))
    mark("slot_drive", (-3.2, 0, SHAFT))
    fold()
