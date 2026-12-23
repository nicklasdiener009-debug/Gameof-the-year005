"""The turning floor, the great work on it and what turns it.

The floor is a wheel of 144 teeth, 9 m across, that runs on twelve rollers. Two pinions of 24 teeth hold it from west
and east. Each pinion shaft carries a star with four slots; a pin disc beside it, turned once in eight turns of the main
shaft by a pair of bevel wheels (16 and 128), moves the star a quarter turn and holds it still the rest of the time. So
the floor steps a twenty-fourth of a round, like a dial (moves.py).

On the floor stands a tower clock being built: four gilded posts, the great wheels of going and striking train, a
pendulum, a peal of bells under the cap, a rank of organ pipes at its back."""
from hearth.drive import bevel as bevel_wheel
from masters_hall.common import *

spare(globals(), FINE)

FP = 4.45                                   # pitch radius of the floor wheel
M = 2 * FP / 144
PR = 24 * M / 2                             # the pinion
PX = math.sqrt((FP + PR) ** 2 - CY ** 2)    # both pinions stand on the shaft's line
CENTRE = .9                                 # from star to pin disc
DX = PX + CENTRE
BM = .012                                   # bevel module
XB = 64 * BM                                # pitch radius of the great bevel wheel
ZB = SHAFT - 8 * BM                         # its plane


def cog(n, m, bore, phase=0.0):
    r = n * m / 2
    return [(q * math.cos(a), q * math.sin(a)) for i in range(n) for f, q in ((-.55, r - 1.2 * m), (-.25, r + m), (.25, r + m), (.55, r - 1.2 * m))
            for a in (2 * pi * i / n + phase + pi / n * f,)]


def deck():
    plate("oak", circle(FP - .12, 96), .10, (0, 0, TOP_FLOOR - .06), edge=.008)
    for r0, r1, surface, z in ((4.0, 4.2, "bronze", .004), (2.75, 2.85, "gold", .004), (4.24, 4.34, "gold", .004)):
        plate(surface, circle(r1, 96), .02, (0, 0, TOP_FLOOR + z), holes=[circle(r0, 96)], edge=0)
    for i in range(24):                         # the hours
        a = 2 * pi * i / 24
        with placed((0, 0, 0), turned(0, 0, a)):
            beam("gold", (2.85, 0, TOP_FLOOR + .002), (4.0, 0, TOP_FLOOR + .002), .03 if i % 2 else .07, .016, edge=0)
            plate("gold", [(3.55, 0), (3.72, .11), (3.95, 0), (3.72, -.11)], .022, (0, 0, TOP_FLOOR + .004), edge=0) if i % 2 == 0 else None
    plate("iron_cast", cog(144, M, 0), .14, (0, 0, .55), holes=[circle(FP - .25, 96)], edge=0)
    tube("bronze", (0, 0, .62), (0, 0, .80), FP - .10, FP - .28, 96, .012)
    for i in range(12):
        a = 2 * pi * i / 12
        beam("iron_forged", (0, 0, .66), ((FP - .2) * math.cos(a), (FP - .2) * math.sin(a), .66), .14, .16, edge=.01)
    lathe("iron_forged", [(0, .35), (.45, .35), (.45, .75), (.3, .82), (0, .82)], sides=24)


def wheel(x, y, z, n, r, thick, spokes, surface="bronze"):
    """A spoked wheel of the work, standing in x, z."""
    gear(surface, n, 2 * r / n, thick, (x, y, z), X90, spokes=spokes, bore=.06, rounds=1)


def work():
    z0 = TOP_FLOOR
    lathe("stone_cut", [(0, z0), (2.35, z0), (2.35, z0 + .1), (2.2, z0 + .18), (2.2, z0 + .26), (0, z0 + .26)], sides=8, edge=.015, rounds=1)
    # bed of two forged rails and cross pieces
    for y in (-.75, .75):
        box("iron_forged", (3.6, .16, .24), (0, y, 1.55), edge=.015)
        for x in (-1.6, 1.6):
            plate("iron_forged", [(-.22, 0), (.22, 0), (.08, .12), (.08, .27), (-.08, .27), (-.08, .12)], .18, (x, y, 1.16), FRONT, edge=.012)
    for y in (-.75, 0, .75):
        rod("steel", (-1.8, y, 1.55), (1.8, y, 1.55), .04, 10)
    # four posts with arches between them
    for x in (-1.5, 1.5):
        for y in (-1.05, 1.05):
            lathe("gold", [(.13, 1.16), (.13, 1.3), (.075, 1.4), (.065, 5.4), (.10, 5.48), (.08, 5.55), (.13, 5.65)], (x, y, 0), sides=8)
            for z in (2.6, 4.0):
                lathe("bronze", [(.07, -.06), (.11, -.03), (.11, .03), (.07, .06)], (x, y, z), sides=12)
            turned_part("gold", [(0, 5.65), (.11, 5.72), (.04, 5.9), (.09, 6.05), (0, 6.35)], (x, y, 0), sides=8)
    for turn_, wide, off in ((Matrix(), 3.0, 1.05), (turned(0, 0, pi / 2), 2.1, 1.5)):
        for s in (-1, 1):
            with placed((0, 0, 0), turn_):
                sweep("bronze", [(x, s * off, z) for x, z in pointed(wide - .1, 3.9, 14, .7)], rect(.09, .12), edge=.006)
                sweep("gold", [(x, s * off, z) for x, z in pointed(wide - .45, 3.9, 12, .7)], .025, round_=1)
                beam("bronze", (-wide / 2, s * off, 5.55), (wide / 2, s * off, 5.55), .09, .14, edge=.01)
    # the going train between two plates of pointed outline, front and back
    for y in (-.5, .5):
        for x0, w, sp, h in ((-.55, 1.7, 3.1, 0), (.85, 1.1, 2.4, 0)):
            line = [(x0 - w / 2, 1.67)] + [(x0 + p, q) for p, q in pointed(w, sp, 12, .72)] + [(x0 + w / 2, 1.67)]
            sweep("iron_forged", [(x, y, z) for x, z in line], rect(.09, .06), edge=.006)
        for x, z, x1 in ((-.55, 2.75, -1.35), (.62, 2.75, 1.35), (.62, 3.45, .35), (-.55, 3.75, -1.1)):
            beam("iron_forged", (x, y, z), (x1, y, z - .2), .07, .05, edge=.005)
            tube("bronze", (x, y - .05, z), (x, y + .05, z), .11, .05, 16)
    wheel(-.55, -.14, 2.75, 96, .96, .09, 6)
    wheel(.62, -.14, 2.75, 24, .24, .14, 0, "steel")        # meets the great wheel: .96 + .24 apart, less their teeth
    wheel(.62, .18, 2.75, 72, .66, .08, 6)
    wheel(.62, .18, 3.53, 12, .12, .12, 0, "steel")
    wheel(.62, -.3, 3.53, 48, .42, .06, 4, "gold")
    wheel(-.55, .14, 3.75, 36, .36, .07, 4, "gold")
    for x, z in ((-.55, 2.75), (.62, 2.75), (.62, 3.53), (-.55, 3.75)):
        rod("steel", (x, -.62, z), (x, .62, z), .035, 10)
        collar(x, -.6, z, (0, 1, 0), .035, .04, .03)
    # dial at the front, not yet glazed
    cz = 4.55
    plate("gold", circle(.66, 48, (0, cz)), .05, (0, -1.12, 0), FRONT, holes=[circle(.5, 48, (0, cz))], edge=.006)
    for i in range(24):
        a = 2 * pi * i / 24
        beam("iron_forged", (.52 * math.cos(a), -1.15, cz + .52 * math.sin(a)), (.64 * math.cos(a), -1.15, cz + .64 * math.sin(a)), .025 if i % 2 else .045, .02, edge=0)
    for s in (-1, 1):
        beam("bronze", (s * .66, -1.1, cz), (s * 1.5, -1.05, cz), .05, .06, edge=.004)
    rod("steel", (0, -1.2, cz), (0, -.9, cz), .04, 10)
    for a, long, w in ((1.9, .46, .06), (-.3, .34, .09)):
        with placed((0, -1.19, cz), turned(0, -a, 0)):
            plate("iron_forged", [(-.1, -.03), (long - .14, -w / 2), (long - .08, -w), (long, 0), (long - .08, w), (long - .14, w / 2), (-.1, .03)], .015, turn=FRONT, edge=0)
    # pendulum behind
    rod("iron_forged", (0, .72, 4.9), (.0, .72, 2.0), .022, 8)
    lathe("gold", [(0, -.06), (.24, -.035), (.3, 0), (.24, .035), (0, .06)], (0, .72, 2.0), X90, 32)
    # bells under the cap
    for i, (x, r) in enumerate(((-1.0, .36), (-.3, .29), (.32, .24), (.9, .2))):
        lathe("bronze", [(r, 0), (r * .92, .06), (r * .66, r * .7), (r * .55, r * 1.25), (r * .35, r * 1.45), (0, r * 1.5)], (x, 0, 5.45 - r * 1.62), sides=24, edge=0)
        rod("iron_forged", (x, 0, 5.45 - r * .14), (x, 0, 5.55), .03, 8, edge=0)
    beam("oak_dark", (-1.55, 0, 5.55), (1.55, 0, 5.55), .16, .18, edge=.015)
    for y in (-1.05, 1.05):
        for s in (-1, 1):
            beam("gold", (s * 1.5, y, 5.65), (0, 0, 7.0), .055, .055, edge=.004)
    turned_part("gold", [(0, 6.85), (.16, 7.0), (.06, 7.15), (.12, 7.3), (0, 7.7)], sides=8)
    # organ pipes standing at the back
    for i in range(11):
        x = -1.25 + .25 * i
        h = 2.0 + 1.25 * (1 - abs(i - 5) / 5)
        r = .085 + .02 * (1 - abs(i - 5) / 5)
        lathe("lead", [(.02, 1.75), (r, 2.05), (r, 2.05 + h), (r - .012, 2.05 + h)], (x, 1.3, 0), sides=12)
        box("gold", (r * 1.2, .02, .05), (x, 1.3 - r, 2.3), edge=0)
    for z, h in ((1.72, .2), (2.5, .09)):
        box("oak_dark", (2.85, .34, h), (0, 1.3, z), edge=.02) if z < 2 else box("bronze", (2.85, .05, h), (0, 1.41, z), edge=.008)
    for x in (-1.4, 1.4):
        beam("oak_dark", (x, 1.3, 1.16), (x, 1.3, 1.72), .12, .2, edge=.012)


def rollers():
    for i in range(12):
        a = 2 * pi * (i + .5) / 12
        with placed((0, CY, 0), turned(0, 0, a)):
            box("stone_cut", (.5, .5, .3), (FP - .2, 0, .15), edge=.02)
            for s in (-1, 1):
                plate("iron_forged", [(-.16, 0), (.16, 0), (.06, .22), (-.06, .22)], .03, (FP - .19, s * .09, .29), FRONT, edge=.005)
            rod("steel", (FP - .19, -.12, .43), (FP - .19, .12, .43), .02, 8)
        with placed((0, CY, 0), turned(0, 0, a)):
            lathe("iron_forged", [(.022, -.06), (.05, -.06), (.05, .06), (.022, .06)], (FP - .19, 0, .43), X90, 16)


def drive(side):
    """side -1 west, 1 east."""
    name = "west" if side < 0 else "east"
    px, dx = side * PX, side * DX
    b = math.atan2(-CY, px)                                     # seen from the floor's middle
    step = 2 * pi / 144
    off = round(b / step) * step - b
    phase = b + pi - 6 * off + pi / 24
    toward = 0 if side > 0 else pi                              # from star to disc
    with moving(f"pinion_{name}", (px, 0, 0)):
        plate("steel", cog(24, M, 0, phase), .2, (0, 0, .55), holes=[circle(.07, 16)], edge=.008, rounds=1)
        lathe("iron_forged", [(.07, .40), (.16, .40), (.16, .46), (.07, .48)], sides=20)
        rod("iron_forged", (0, 0, .30), (0, 0, 1.12), .07, 12)
        # the star: four slots, four hollows in which the disc's rim holds it
        outline = []
        r_out, r_in = CENTRE * math.cos(pi / 4) + .02, CENTRE - CENTRE * math.sin(pi / 4) - .05
        for i in range(4):
            s = toward + pi / 4 + pi / 2 * i          # a slot
            u, v = V((math.cos(s), math.sin(s), 0)), V((-math.sin(s), math.cos(s), 0))
            h = s - pi / 4
            for q in range(9):                          # hollow round the disc's middle
                t = h + pi - rad(45) + rad(90) * (8 - q) / 8
                outline.append((CENTRE * math.cos(h) + .5 * math.cos(t), CENTRE * math.sin(h) + .5 * math.sin(t)))
            for p in (u * r_out - v * .055, u * r_in - v * .055, u * r_in + v * .055, u * r_out + v * .055):
                outline.append((p.x, p.y))
        plate("bronze", outline, .08, (0, 0, 1.0), edge=.008, rounds=1)
        lathe("iron_forged", [(.07, 1.04), (.14, 1.04), (.11, 1.12), (0, 1.14)], sides=16)
    with moving(f"disc_{name}", (dx, 0, 0), ratio=1 / 8, spin="z"):
        back = toward + pi                          # towards the star at the middle of its stroke
        # the pin is at the line of middles when the step is half done, T = 1
        a0 = back - pi / 4
        r = CENTRE * math.sin(pi / 4)
        rod("steel", (r * math.cos(a0), r * math.sin(a0), .93), (r * math.cos(a0), r * math.sin(a0), 1.12), .045, 12)
        beam("iron_forged", (0, 0, 1.12), (r * math.cos(a0), r * math.sin(a0), 1.12), .12, .05, edge=.008)
        locking = [(.49 * math.cos(a0 + t), .49 * math.sin(a0 + t)) for t in (rad(62) + rad(236) * i / 30 for i in range(31))] + [(.2 * math.cos(a0 + t), .2 * math.sin(a0 + t)) for t in (rad(-40), rad(0), rad(40))]
        plate("iron_forged", locking, .07, (0, 0, 1.0), edge=.008, rounds=1)
        rod("iron_forged", (0, 0, .30), (0, 0, ZB + .02), .055, 12)
        bevel_wheel("bronze", 128, 16, BM, (0, 0, SHAFT), (0, 0, -1), (-1, 0, 0), bore=.055, share=.12)
    # bearings of both uprights on one iron sole
    box("stone_cut", (1.6, .7, .30), ((px + dx) / 2, 0, .15), edge=.02)
    for x in (px, dx):
        small_bearing((x, 0, .33), (0, 0, 1), .072, 2.0)


def make():
    with moving("turning_floor", (0, CY, 0)):
        deck()
        work()
    rollers()
    for side in (-1, 1):
        drive(side)
    mark("slot_drive", (DX, 0, 1.4))
    mark("slot_mount", (0, CY, 1.2))
    light()


SOOT = []
