"""The house of the great clock: the same places and measures as the plain house in unreal/Make/factory_parts/clock.py
(which still draws the hands), in cut stone, oak, clay tiles, slate and brass.

One function for each part; `ruin` and `dials` stand from the start, the others come with the five great deliveries.
Metres x east, y north, z up, from the middle of the floor.
"""
import math

from kit import X90, box, gear, lathe, placed, pointed, pointed_frame, pointed_stones, rod, tip, turned, flat_wall
from parts.house import gable_roof, hip_roof

pi = math.pi
# As in clock.py: half the foundations, their height, half the tower, where its walls end, the middle of its faces.
EAST, NORTH, PLINTH = 11.0, 9.0, 2.0
TOWER, TOP, FACE_UP, FACE = 3.5, 26.0, 21.0, 2.6
THICK = .7


def side(k):
    """Turns what is built on the south side (looking to -y) to the k-th side."""
    return placed(turn=turned(0, 0, k * pi / 2))


def arch_hole(wide, spring, at=0.0):
    """Whether a stone at x, z stays beside a pointed opening that stands on the ground."""
    def keep(x, z):
        x = abs(x - at)
        half = wide / 2
        if z < spring:
            return x > half + .12
        r = wide
        return x > half + .12 or math.hypot(x + r - half, z - spring) > r + .12
    return keep


def doorway(wide, spring, y, depth, below=0.0):
    """Jambs of long stones, the arch of wedge stones and a sill. below: the floor lies so much under the wall."""
    for s in (-1, 1):
        for i in range(round(spring / .5)):
            long = .42 if i % 2 else .28
            box("lime", (long, depth, spring / round(spring / .5) - .012), (s * (wide / 2 + long / 2), y, (i + .5) * spring / round(spring / .5)), edge=.02)
    pointed_stones("lime", wide, spring, .38, depth, (0, y, 0), stones=8)
    if below:
        for s in (-1, 1):
            box("lime", (.42, depth, below - .012), (s * (wide / 2 + .21), y, -below / 2), edge=.02)
    box("stone_cut", (wide + .9, depth + .3, .16), (0, y - .1, .06 - below), edge=.02)


def walls(x, y, low, high, door=None, course=.5, long=1.05, below=0.0):
    """Four walls of single stones round a room of half width x and half depth y; doors on the south and north."""
    tall = high - low
    for k in range(4):
        wide, out = (2 * x, y) if k % 2 == 0 else (2 * y - 2 * THICK, x)
        keep = arch_hole(*door) if door and k % 2 == 0 else None
        with side(k):
            flat_wall("stone_cut", wide, tall, THICK, course, long, (0, -(out - THICK / 2), low), keep=keep, edge=.018, joint=.012, rough=.012)
            if door and k % 2 == 0:
                with placed((0, 0, low)):
                    doorway(door[0], door[1], -(out - THICK / 2), THICK + .16, below)


def band(x, y, z, high=.28, out=.14):
    """A string course of pale stone right round."""
    for k in range(4):
        wide, at = (x, y) if k % 2 == 0 else (y, x)
        with side(k):
            n = max(1, round(2 * (wide + out) / 1.3))
            each = 2 * (wide + out) / n
            for i in range(n):
                box("lime", (each - .012, THICK, high), (-wide - out + (i + .5) * each, -(at - THICK / 2 + out), z), edge=.035)


def buttress(x, y, levels):
    """A stepped pier: (from, half width, height) for each step, each with a sloped cap."""
    for low, half, high in levels:
        rows = max(1, round(high / .6))
        for i in range(rows):
            box("stone_cut", (2 * half - (.04 if i % 2 else 0), 2 * half - (0 if i % 2 else .04), high / rows - .014), (x, y, low + (i + .5) * high / rows), edge=.03)
        box("lime", (2 * half + .12, 2 * half + .12, .16), (x, y, low + high + .02), edge=.05)


def ruin():
    """What stands from the start: the old foundations and the tower of the stopped clock."""
    box("cobble", (2 * EAST - .6, 2 * NORTH - .6, 5.7), (0, 0, -1.15), edge=.05)
    for k in range(4):
        x, y = (EAST, NORTH) if k % 2 == 0 else (NORTH, EAST)
        with side(k):
            flat_wall("stone_cut", 2 * x - (0 if k % 2 == 0 else 1.0), 5.8, .5, .58, 1.5, (0, -(y - .25), -4.0), edge=.04, joint=.02, rough=.03)
    band(EAST, NORTH, PLINTH - .1, .2, .08)
    walls(TOWER, TOWER, PLINTH, TOP, door=(2.3, 2.6), course=.52, long=1.1)
    for z in (PLINTH + 9.0, PLINTH + 15.4, TOP - .05):
        band(TOWER, TOWER, z, .24, .1)
    # A tall slit of a window in every face, under the clock.
    for k in range(4):
        with side(k):
            for z in (8.0, 13.2):
                box("iron_forged", (.34, .1, 1.6), (0, -(TOWER - .02), z + .8), edge=.02)
                pointed_frame("lime", .34, 1.6, .2, .16, (0, -(TOWER + .03), z), X90)
                box("lime", (.9, .3, .14), (0, -(TOWER + .06), z - .05), edge=.03)
    for e in (-1, 1):
        for n in (-1, 1):
            buttress(e * TOWER, n * TOWER, ((PLINTH, .75, 9.0), (PLINTH + 9.0, .6, 7.0), (PLINTH + 16.0, .45, 7.7)))
    # The broken crown.
    for i, (e, n, high) in enumerate(((-3, -3, 1.6), (-1, -3, .7), (3, -1, 1.1), (3, 3, 2.1), (0, 3, .5), (-3, 1, .9))):
        rows = max(1, round(high / .45))
        for r in range(rows):
            less = .12 * r + .03 * (i % 3)
            box("stone_cut", (.95 - less, .7, high / rows - .012), (e + less / 3 * (1 if r % 2 else -1), n, TOP + .1 + (r + .5) * high / rows), turned(0, 0, .05 * (i - 3) * r), edge=.05)


def ring(radius, wide, out, surface, thick=.08, sides=64):
    """A flat ring on the face, standing `out` of the tower."""
    lathe(surface, [(radius - wide, 0), (radius, 0), (radius - .02, thick), (radius - wide + .02, thick), (radius - wide, 0)],
          (0, -(TOWER + out), FACE_UP), X90, sides=sides, edge=.004)


def on_dial(radius, angle, size, out, surface="iron_forged", edge=.008):
    """A bar that points to the middle, `angle` clockwise from noon."""
    at = (math.sin(angle) * radius, -(TOWER + out), FACE_UP + math.cos(angle) * radius)
    box(surface, size, at, turned(0, angle, 0), edge=edge)


def dials():
    """The four faces: a moulded brass rim, a white enamel dial, hour bars, minute studs and the pin of the hands.
    Nothing stands further out than .24 but the pin: the hands of clock.py turn from .27."""
    for k in range(4):
        with side(k):
            lathe("enamel_white", [(0, 0), (FACE, 0), (FACE, .14), (0, .14)], (0, -TOWER, FACE_UP), X90, sides=72, edge=.004)
            ring(FACE + .34, .2, .02, "brass", .2)
            ring(FACE + .16, .16, .02, "iron_forged", .15)
            ring(FACE - .02, .05, .14, "brass", .04)
            ring(FACE - .66, .035, .14, "brass", .025)
            for hour in range(12):
                long, half = (.55, .2) if hour % 3 == 0 else (.36, .11)
                on_dial(FACE - .12 - long / 2, pi / 6 * hour, (half, .08, long), .17)
            for minute in range(60):
                if minute % 5:
                    on_dial(FACE - .17, pi / 30 * minute, (.035, .05, .11), .155, edge=.004)
            gear("brass", 36, .025, .05, (0, -(TOWER + .17), FACE_UP), X90, spokes=6, bore=.1)
            lathe("brass", [(0, 0), (.2, 0), (.2, .24), (.11, .34), (.06, .4), (0, .42)], (0, -(TOWER + .14), FACE_UP), X90, sides=32)
            # A stone hood over the dial.
            pointed_frame("lime", 2 * (FACE + .45), 0, .22, .34, (0, -(TOWER + .12), FACE_UP + .2), X90, sharp=.62, steps=12)


def foundations():
    """One: the first new stones where the old ones lay, and the hoist that brought them."""
    for k in range(4):
        x, y = (EAST - .4, NORTH - .4) if k % 2 == 0 else (NORTH - .4, EAST - .4)
        wide = 2 * x if k % 2 == 0 else 2 * x - 2
        keep = (lambda u, z: abs(u) > 2.0) if k % 2 == 0 else None
        with side(k):
            flat_wall("stone_cut", wide, 1.2, 1.0, .4, 1.2, (0, -(y - .5), PLINTH), keep=keep, edge=.035, joint=.016, rough=.02)
    x, y = EAST - 2.5, -NORTH + 2.5
    box("oak_dark", (.4, .4, 11.0), (x, y, PLINTH + 5.5), edge=.04)
    box("oak", (5.4, .3, .4), (x - 1.4, y, PLINTH + 10.8), edge=.035)
    for dx in (-1.9, 1.0):
        length = math.hypot(dx, 2.0)
        box("oak", (.18, .22, length), (x + dx / 2, y, PLINTH + 9.6), turned(0, math.atan2(dx, 2.0), 0), edge=.02)
    for dx, dy in ((1, 1), (1, -1), (-1, 1), (-1, -1)):
        box("oak", (.2, .2, 2.0), (x + dx * .55, y + dy * .55, PLINTH + .8), turned(dy * .6, -dx * .6, 0), edge=.02)
    gear("iron_forged", 40, .022, .08, (x - 3.8, y, PLINTH + 10.45), X90, spokes=6, bore=.05)
    rod("rope", (x - 4.24, y, PLINTH + 5.2), (x - 4.24, y, PLINTH + 10.45), .035, 8)
    box("lime", (1.0, .8, .7), (x - 4.24, y, PLINTH + 4.55), edge=.05)
    for s in (-.35, .35):
        rod("rope", (x - 4.24, y, PLINTH + 5.4), (x - 4.24 + s, y, PLINTH + 4.9), .02, 6)
    rod("iron_forged", (x, y - .4, PLINTH + 1.2), (x, y + .4, PLINTH + 1.2), .28, 16)


def hall():
    """Two: walls, buttresses and a roof over the hall round the tower."""
    x, y = EAST - .8, NORTH - .8
    walls(x, y, PLINTH + 1.2, 10.0, door=(3.0, 2.6), course=.54, long=1.25, below=1.2)
    band(x, y, 10.0, .3, .16)
    for at in (-9.0, -5.0, 5.0, 9.0):
        for s in (-1, 1):
            buttress(at, s * y, ((PLINTH, .45, 4.0), (PLINTH + 4.0, .34, 2.6)))
    mid, span = (TOWER + x + .5) / 2, x + .5 - TOWER
    pitch = math.degrees(math.atan(4.5 / (span / 2)))
    for e in (-1, 1):
        with placed((e * mid, 0, 0), turned(0, 0, pi / 2)):
            gable_roof("tile", 2 * y + .4, span, 10.1, pitch, over=.35, ends=.45, most=14000, step=1.0, wood="oak_dark", seed=3 + e)
        for s in (-1, 1):       # the gable end: stones up to the slopes, a beam under them and a round window
            with placed((e * mid, s * (y - .25), 10.15)):
                flat_wall("stone_cut", span, 4.4, .4, .45, .9, keep=lambda u, z: abs(u) < (1 - (z + .2) / 4.5) * span / 2 and math.hypot(u, z - 1.5) > .75, edge=.02, joint=.012)
                lathe("lime", [(.62, -.25), (.92, -.25), (.92, .25), (.62, .25), (.62, -.25)], (0, 0, 1.5), X90, sides=32, edge=.01)
                box("glass_gold", (1.3, .05, 1.3), (0, 0, 1.5), edge=0)
                box("oak_dark", (span + .3, .55, .24), (0, 0, -.05), edge=.03)


def window(wide, spring, y, at, up):
    """A tall pointed window of coloured glass with stone frame, mullions and sill, on the south side at distance y."""
    top = tip(wide, spring)
    glass = [(-wide / 2, 0)] + pointed(wide, spring, 10) + [(wide / 2, 0)]
    with placed((at, -y, up)):
        for surface, low, high, keep in (("glass_blue", 0, spring * .5, 1), ("glass_red", spring * .5, spring, 1)):
            box(surface, (wide, .05, high - low), (0, -.03, (low + high) / 2), edge=0)
        from kit import plate
        head = [p for p in pointed(wide, spring, 12) if p[1] >= spring - 1e-6]
        plate("glass_gold", head, .05, (0, -.03, 0), X90, edge=0)
        pointed_frame("lime", wide, spring, .24, .26, (0, -.06, 0), X90, steps=10)
        for x in (-wide / 6, wide / 6):
            box("iron_forged", (.06, .08, spring), (x, -.07, spring / 2), edge=.008)
        for z in (spring * .25, spring * .5, spring * .75, spring):
            box("iron_forged", (wide, .08, .05), (0, -.07, z), edge=.008)
        box("lime", (wide + .6, .4, .2), (0, -.1, -.1), edge=.04)


def windows():
    """Three: coloured light in the hall, and lamps before the doors."""
    x, y = EAST - .8, NORTH - .8
    for k in range(4):
        with side(k):
            places, out = ((-7.0, -3.0, 3.0, 7.0), y) if k % 2 == 0 else ((-4.5, 0.0, 4.5), x)
            for at in places:
                window(1.6, 3.4, out + .02, at, 4.4)
    for e in (-1, 1):
        for n in (-1, 1):
            at = (e * 2.6, n * NORTH)
            lathe("stone_cut", [(0, 0), (.34, 0), (.3, .22), (.2, .3), (0, .3)], (*at, PLINTH), sides=8)
            rod("iron_forged", (*at, PLINTH + .3), (*at, PLINTH + 2.45), .07, 10)
            box("brass", (.46, .46, .06), (*at, PLINTH + 2.45), edge=.01)
            box("glass_gold", (.3, .3, .42), (*at, PLINTH + 2.69), edge=.01)
            for a in (-.18, .18):
                for b in (-.18, .18):
                    rod("brass", (at[0] + a, at[1] + b, PLINTH + 2.45), (at[0] + a, at[1] + b, PLINTH + 2.92), .022, 6)
            lathe("brass", [(0, 0), (.36, 0), (.14, .2), (.05, .26), (.07, .34), (0, .4)], (*at, PLINTH + 2.92), sides=8)


def bell(x, size):
    """A bronze bell hung from the beam at height TOP + 3."""
    profile = [(.78, 0), (.85, .06), (.72, .2), (.56, .6), (.47, 1.1), (.4, 1.38), (.22, 1.5), (0, 1.52)]
    low = TOP + 2.85 - 1.52 * size
    lathe("bronze", [(r * size, z * size) for r, z in profile], (x, 0, low), sides=32, edge=.006)
    lathe("iron_forged", [(0, -.12), (.11, -.05), (.06, .1), (0, .12)], (x, 0, low + .05), sides=12)
    box("iron_forged", (.14, .34, .3), (x, 0, TOP + 2.98), edge=.02)


def bells():
    """Four: the bells above the clock and the spire over them."""
    for e in (-1, 0, 1):
        for n in (-1, 0, 1):
            if e or n:
                big = .42 if e and n else .28
                box("lime", (big * 2 + .2, big * 2 + .2, .24), (e * 3.1, n * 3.1, TOP + .12), edge=.05)
                box("stone_cut", (big * 2, big * 2, 3.55) if e and n else (big * 1.6, big * 1.6, 3.55), (e * 3.1, n * 3.1, TOP + 2.0), edge=.09)
                box("lime", (big * 2 + .2, big * 2 + .2, .24), (e * 3.1, n * 3.1, TOP + 3.88), edge=.05)
    for k in range(4):
        with side(k):
            for x in (-1.55, 1.55):
                pointed_frame("lime", 2.5, 2.4, .3, .45, (x, -3.1, TOP), X90, sharp=.85, steps=10)
    box("oak_dark", (6.4, .36, .34), (0, 0, TOP + 3.3), edge=.04)
    for x, size in ((-1.9, .9), (0.0, 1.15), (1.9, .9)):
        bell(x, size)
    box("lime", (7.9, 7.9, .26), (0, 0, TOP + 4.13), edge=.07)
    box("stone_cut", (7.6, 7.6, .4), (0, 0, TOP + 4.42), edge=.05)
    hip_roof("slate", 7.0, 7.0, TOP + 4.75, 68.5, over=.55, most=26000, step=1.0, wood="oak_dark", seed=9, top=.25)
    ridge = TOP + 4.75 + 3.5 * math.tan(math.radians(68.5))
    lathe("brass", [(0, 0), (.3, 0), (.34, .14), (.16, .3), (.11, 1.3), (.3, 1.55), (.3, 1.75), (.09, 2.0), (.04, 2.9), (0, 2.95)], (0, 0, ridge - .5), sides=24)


def heavens():
    """Five: the Clock of Heavens. A toothed ring of the zodiac round each face, the sun on the spire and banners."""
    for k in range(4):
        with side(k):
            ring(FACE + .78, .1, .04, "brass", .12)
            ring(FACE + .5, .06, .04, "brass", .1)
            for i in range(12):
                a = pi / 6 * (i + .5)
                at = (math.sin(a) * (FACE + .63), -(TOWER + .1), FACE_UP + math.cos(a) * (FACE + .63))
                lathe("gold", [(0, 0), (.13, 0), (.13, .05), (.07, .09), (0, .1)], at, X90, sides=6 + i % 3 * 2)
            for x in (-2.55, 2.55):
                rod("brass", (x - .62, -(TOWER + .42), 16.85), (x + .62, -(TOWER + .42), 16.85), .06, 10)
                from kit import plate
                cloth = [(-.5, -5.0), (0, -4.4), (.5, -5.0), (.5, 0), (-.5, 0)]
                plate("linen", cloth, .04, (x, -(TOWER + .42), 16.8), X90, edge=.004)
                for dz in (-.25, -.5, -3.9):
                    box("gold", (1.0, .05, .09), (x, -(TOWER + .45), 16.8 + dz), edge=.008)
                gear("gold", 16, .05, .06, (x, -(TOWER + .46), 14.6), X90, spokes=4, bore=.05)
    top = TOP + 4.6 + 9.0 + 2.5
    lathe("gold", [(0, 0), (.25, .05), (.62, .35), (.75, .75), (.62, 1.15), (.25, 1.4), (0, 1.45)], (0, 0, top - .1), sides=40)
    for i in range(12):
        a = pi / 6 * i
        long = 1.15 if i % 2 == 0 else .75
        rod("gold", (math.cos(a) * .6, math.sin(a) * .6, top + .65), (math.cos(a) * (.6 + long), math.sin(a) * (.6 + long), top + .65), .07, 8)
        lathe("gold", [(0, -.14), (.13, 0), (0, .14)], (math.cos(a) * (.7 + long), math.sin(a) * (.7 + long), top + .65), sides=8)


PARTS = {f.__name__: f for f in (ruin, dials, foundations, hall, windows, bells, heavens)}
