"""Glasshouse, 8 x 5 x 10 m (size and openings are our proposal). x east, y north, z up. A brick wall to the knee, over it
a light oak frame with pointed arches, walls and roof glazed in small panes in lead. The glass is a surface of its own, `glass`: thin sheets without
thickness, which the drawing lets one see through. Inside: two raised beds, a path, a water pipe with a trough, a brick stove with its flue for warmth; the belt
leaves in the north with what grew. Two panes in the roof open for air."""
import math
import random

from mathutils import Vector as V

from farmfar.yard import bucket
from parts.house import *
from parts.machine import belt_out

X, Y = 3.80, 4.75                     # half the frame
WALL, EAVES, PITCH = .75, 2.55, 38
RIDGE = EAVES + X * math.tan(math.radians(PITCH))
FRAMES = tuple(-Y + 2 * Y * i / 5 for i in range(6))


def lead(a, b):
    rod("bronze", a, b, .006, 5, edge=0)


def pane(a, b, c, d, across, up):
    """Leadwork over the four corners a (low left), b (low right), c (high right), d (high left)."""
    a, b, c, d = map(V, (a, b, c, d))
    sheet("glass", [a, b, c, d], [(0, 1, 2, 3)])
    for i in range(1, across):
        lead(a.lerp(b, i / across), d.lerp(c, i / across))
    for i in range(1, up):
        lead(a.lerp(d, i / up), b.lerp(c, i / up))


def walls():
    paving(-X - .12, X + .12, -Y - .12, Y + .12, top=.10, size=.8, seed=14)
    for y in (-Y, Y):
        for s in (-1, 1):
            flat_wall("brick_laid", X - .75, WALL - .10, .24, .085, .25, (s * (X + .75) / 2, y, .10))
    for x in (-X, X):
        flat_wall("brick_laid", 2 * Y - .2, WALL - .10, .24, .085, .25, (x, 0, .10), turned(0, 0, pi / 2))
    for x in (-X, X):
        box("stone_cut", (.34, 2 * Y + .3, .10), (x, 0, WALL + .03), edge=.014, rounds=1)
        for y in FRAMES:
            post(x, y, WALL + .08, EAVES, .14, stone=0)
        tie("oak", (x, -Y - .1, EAVES), (x, Y + .1, EAVES), .14, .14, pegs=False)
        for a, b in zip(FRAMES, FRAMES[1:]):
            with placed((x, (a + b) / 2, 0), turned(0, 0, pi / 2) @ X90):
                pointed_frame_flat("oak", b - a - .14, WALL + .08, EAVES - .85, .07, .07, 0, .8)
            pane((x, a, WALL + .08), (x, b, WALL + .08), (x, b, EAVES), (x, a, EAVES), 7, 6)
    for y in (-Y, Y):
        box("stone_cut", (X - .72, .34, .10), (-(X + .75) / 2, y, WALL + .03), edge=.014, rounds=1)
        box("stone_cut", (X - .72, .34, .10), ((X + .75) / 2, y, WALL + .03), edge=.014, rounds=1)
        for x in (-2.3, -.78, .78, 2.3):
            top = EAVES + (X - abs(x)) * math.tan(math.radians(PITCH))
            post(x, y, .10 if abs(x) < 1 else WALL + .08, top - .05, .13, stone=0, iron=abs(x) < 1)
        tie("oak", (-X, y, EAVES), (X, y, EAVES), .14, .16, pegs=False)
        for a, b in ((-X, -2.3), (-2.3, -.78), (.78, 2.3), (2.3, X)):
            pane((a, y, WALL + .08), (b, y, WALL + .08), (b, y, EAVES), (a, y, EAVES), 6, 6)
        for a, b in ((-X, -2.3), (-2.3, -.78), (-.78, .78), (.78, 2.3), (2.3, X)):
            za, zb = (EAVES + (X - abs(v)) * math.tan(math.radians(PITCH)) for v in (a, b))
            pane((a, y, EAVES), (b, y, EAVES), (b, y, zb), (a, y, za), 5, 4)
        with placed((0, y, 0), X90):                         # the doorway
            pointed_frame_flat("oak", 1.50, .10, 1.70, .12, .10, 0, .8)


def roof():
    for s in (-1, 1):
        for i, y in enumerate(FRAMES):
            beam("oak", (s * (X + .12), y, EAVES - .03), (0, y, RIDGE), .10, .14, edge=.008)
            brace((s * (X - .07), y, EAVES - .07), (-s, 0), .85, .75, .08, .06)
        for a, b in zip(FRAMES, FRAMES[1:]):
            for k in range(1, 4):
                y = a + (b - a) * k / 4
                beam("oak", (s * X, y, EAVES), (0, y, RIDGE), .035, .05, edge=.002)
            for k in range(1, 9):
                u = k / 9
                x, z = s * X * (1 - u), EAVES + (RIDGE - EAVES) * u + .03
                lead((x, a, z), (x, b, z))
        beam("oak", (s * X * .5, -Y - .1, (EAVES + RIDGE) / 2 - .09), (s * X * .5, Y + .1, (EAVES + RIDGE) / 2 - .09), .10, .12, edge=.008)
    beam("oak", (0, -Y - .15, RIDGE + .02), (0, Y + .15, RIDGE + .02), .14, .18, edge=.012)
    half_round("tile_clay", (0, -Y - .15, RIDGE + .13), (0, Y + .15, RIDGE + .13))
    for y in (-Y - .12, Y + .12):
        lathe("bronze", [(0, 0), (.08, .06), (.025, .14), (.05, .22), (0, .40)], (0, y, RIDGE + .12), sides=12)
    for k, y in enumerate((-2.85, 1.0)):                     # two vents in the western slope
        t = math.radians(PITCH)
        x0, z0 = -.55, RIDGE - .55 * math.tan(t) + .17          # a finger above the roof bars it rests on
        with moving(f"vent_{k + 1}", (x0 + .45, y, z0 + .35), turned(0, -t), motion="open", axis="y", amplitude=35):
            for q in (-.55, .55):
                beam("oak_dark", (0, q, 0), (-.95, q, 0), .06, .05, edge=.004)
            for x in (0, -.95):
                beam("oak_dark", (x, -.55, 0), (x, .55, 0), .06, .05, edge=.004)
            pane((-.95, -.55, 0), (0, -.55, 0), (0, .55, 0), (-.95, .55, 0), 5, 5)


def leaf_tuft(points, faces, p, d, size):
    for k in range(7):
        a = 2 * pi * k / 7 + d.random()
        e, s = V((math.cos(a), math.sin(a), 0)), V((-math.sin(a), math.cos(a), 0))
        tip_ = p + e * size * d.uniform(.6, 1.0) + V((0, 0, size * d.uniform(.5, 1.3)))
        mid = p.lerp(tip_, .55) + V((0, 0, size * .25))
        n = len(points)
        points += [p, mid + s * size * .22, tip_, mid - s * size * .22]
        faces.append((n, n + 1, n + 2, n + 3))


def beds():
    d = random.Random(21)
    for s in (-1, 1):
        x0, x1 = sorted((s * .95, s * 3.25))
        for x in (x0, x1):
            box("oak", (.08, 7.4, .42), (x, -.35, .31), edge=.010, rounds=1)
        for y in (-4.05, -1.6, .9, 3.35):
            box("oak", (x1 - x0 + .10, .09, .46), ((x0 + x1) / 2, y, .33), edge=.010, rounds=1)
        box("earth", (x1 - x0 - .06, 7.36, .30), ((x0 + x1) / 2, -.35, .28), edge=.020, rounds=1)
        points, faces = [], []
        for i in range(17):
            y = -3.8 + i * .43
            for j in range(4):
                x = x0 + .30 + j * (x1 - x0 - .6) / 3
                p = V((x + d.uniform(-.07, .07), y + d.uniform(-.07, .07), .43))
                size = .14 + .20 * (i / 17) + d.uniform(-.03, .03)
                leaf_tuft(points, faces, p, d, size)
                if i > 9:
                    rod("straw", p, p + V((0, 0, size * 2.0)), .006, 5)
                    for k in range(3):
                        lathe("straw", [(0, -.03), (.022, -.008), (.018, .022), (0, .034)], p + V((d.uniform(-.07, .07), d.uniform(-.07, .07), size * (1.3 + .25 * k))), sides=8)
        coarse(sheet("linen" if False else "straw", points, faces))
    for k in range(7):                                       # vines on strings at the western wall
        y = -3.9 + k * 1.2
        path = [V((-3.55 + .06 * math.sin(i * 1.7 + k), y + .09 * math.cos(i * 1.3), .45 + i * .24)) for i in range(9)]
        sweep("oak", path, circle(.012, 5))
        points, faces = [], []
        for p in path[1:]:
            leaf_tuft(points, faces, p, d, .11)
        coarse(sheet("straw", points, faces))


def warmth_and_water():
    x, y = 2.9, 4.05                                         # the stove in the north-east corner
    flat_wall("brick_laid", .90, 1.05, .12, .085, .25, (x, y - .35, .10))
    for s in (-1, 1):
        flat_wall("brick_laid", .60, 1.05, .12, .085, .25, (x + s * .42, y, .10), turned(0, 0, pi / 2))
    box("stone_cut", (1.05, .90, .10), (x, y - .02, 1.20), edge=.016, rounds=1)
    plate("iron_cast", [(-.22, 0), (.22, 0), (.22, .25)] + [(px, z) for px, z in pointed(.44, .25, 6, .8)][::-1][1:], .04, (x, y - .43, .24), X90, edge=.008)
    box("fire", (.22, .02, .10), (x, y - .455, .36), edge=0)
    tube("iron_cast", (x, y + .1, 1.22), (x, y + .1, 5.0), .13, .10, 20)
    lathe("iron_cast", [(.13, 0), (.26, .10), (.02, .28), (0, .30)], (x, y + .1, 5.0), sides=20)
    for k in range(9):                                       # split wood beside it
        rod("oak", (1.75, 3.75 + (k % 3) * .17, .19 + (k // 3) * .15), (2.25, 3.75 + (k % 3) * .17, .19 + (k // 3) * .15), .08, 8)
    tube("copper", (-X - .2, 4.0, 1.5), (-1.4, 4.0, 1.5), .10, .075, 20)                 # water in from the west
    for px in (-X + .1, -2.6, -1.5):
        lathe("iron_forged", [(.10, -.03), (.14, -.03), (.14, .03), (.10, .03)], (px, 4.0, 1.5), Y90, sides=20)
    sweep("copper", [(-1.4, 4.0, 1.5), (-1.28, 4.0, 1.45), (-1.25, 4.0, 1.25)], circle(.075, 14))
    for s in (-1, 1):
        box("stone_cut", (1.10, .08, .42), (-1.45, 4.0 + s * .30, .55), edge=.014, rounds=1)
        box("stone_cut", (.08, .60, .42), (-1.45 + s * .55, 4.0, .55), edge=.014, rounds=1)
    box("stone_cut", (1.10, .60, .24), (-1.45, 4.0, .22), edge=.014, rounds=1)
    box("liquid", (1.0, .52, .02), (-1.45, 4.0, .68), edge=0)
    rod("copper", (0, -4.2, 2.45), (0, 4.0, 2.45), .035, 10)                              # a sprinkling line along the middle
    for y in (-3.2, -1.6, 0, 1.6, 3.2):
        for s in (-1, 1):
            rod("copper", (0, y, 2.45), (s * 1.5, y, 2.30), .018, 8)
            lathe("bronze", [(.018, 0), (.05, -.05), (0, -.055)], (s * 1.5, y, 2.30), sides=10)
        rod("iron_forged", (0, y, 2.48), (0, y, EAVES), .008, 6)


def life():
    belt_out("belt_out_1", 0, 5.0, 1.0)
    for y in (3.0, 3.45):
        basket((.45, y, .10), .24, .30)
    bucket(-.55, 2.6, .10)
    crate((-.45, 3.3, .10), (.50, .42, .34), .1, seed=4, lid=False)
    sack((.55, -3.9, .10), .55, .4, "linen", seed=2)
    barrel((-.60, -3.9, .10), .26, .70)
    for y in (-2.5, 1.2):
        lantern((0, y, 2.05), hang=.35)


def make():
    walls()
    roof()
    beds()
    warmth_and_water()
    life()
