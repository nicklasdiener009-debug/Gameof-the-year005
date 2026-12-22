"""Crucible furnace at Star: an ingot trip hammer, blowing cylinders with a hot-blast stove, the tap bell in the arch
between the chimneys, gilt chimney crowns. Chimneys x +-1.55, y 3.5; arch crown z 8.9."""
from upgrades.kit import *


def make():
    # Geared: trip hammer for the ingots in the east yard
    x, y = 4.55, 2.4
    plinth(x, y - 1.0, .85, .7, .55)
    box("iron_cast", (.42, .34, .32), (x, y - 1.0, .71), edge=.03)
    for yy in (y + .15, y + .65):
        plinth(x, yy, 1.2, .3, .3)
    for dx in (-.42, .42):
        beam("steel", (x + dx, y + .4, .2), (x + dx * .6, y + .4, 2.1), .13)
    rod("steel", (x - .4, y + .4, 1.55), (x + .4, y + .4, 1.55), .07)
    beam("oak_dark", (x, y + 1.25, 1.42), (x, y - 1.0, 1.66), .18, .2)
    box("iron_forged", (.34, .34, .52), (x, y - 1.0, 1.4), edge=.03)
    wheel((x, y + 1.55, 1.1), .55, .1, turn=Y90)
    for dx in (-.2, .2):
        beam("iron_forged", (x + dx, y + 1.55, .03), (x + dx, y + 1.55, 1.1), .1)
    rod("steel", (x - .25, y + 1.55, 1.1), (x + .25, y + 1.55, 1.1), .05)
    # Pumped: two blowing cylinders in the north-west, a hot-blast stove behind the furnace
    for by in (2.2, 4.1):
        plinth(-4.55, by, 1.3, 1.3, .6)
        vessel(-4.55, by, .6, .55, 2.0, "iron_cast")
        rod("steel", (-4.55, by, 2.6), (-4.55, by, 3.5), .07)
        pipe([(-4.55, by, 1.15), (-3.85, by, 1.15), (-3.85, by, 3.9)], .13)
        valve((-3.85, by - .2, 2.2), .18)
    beam("iron_forged", (-4.55, 2.2, 3.5), (-4.55, 4.1, 3.5), .12, .18)
    pipe([(-3.85, 2.2, 3.9), (-3.85, 4.1, 3.9)], .16)
    pipe([(-3.85, 4.1, 3.9), (-3.85, 4.8, 3.9), (-.6, 4.8, 3.9)], .16)
    plinth(0, 4.75, 1.45, 1.35, .7)
    lathe("brick_laid", [(0, 0), (.64, 0), (.64, 4.3), (0, 4.3)], (0, 4.75, .7), sides=32)
    for z in (1.2, 2.3, 3.4, 4.5):
        ring("iron_forged", (0, 4.75, z), .655, .045)
    lathe("copper", [(0, 0), (.68, 0), (.66, .2), (.45, .55), (.15, .72), (0, .74)], (0, 4.75, 5.0), sides=32)
    pipe([(0, 4.75, 5.7), (0, 4.75, 6.2), (0, 2.6, 6.2), (0, 2.2, 5.9)], .17)
    pipe([(0, 2.2, 5.9), (.9, 2.2, 5.9), (.9, 1.0, 5.0)], .1)
    # Striking: the tap bell under the arch, and its swinging beam
    rod("iron_forged", (0, 3.5, 8.45), (0, 3.5, 9.0), .06)
    bell(0, 3.5, 8.5, .55, "brass")
    for s in (-1, 1):
        rod("iron_forged", (s * .85, 3.45, 7.0), (s * .85, 3.45, 8.0), .03)
        beam("iron_forged", (s * 1.2, 3.5, 8.0), (s * .82, 3.45, 8.0), .07)
        beam("iron_forged", (s * 1.2, 3.5, 7.0), (s * .82, 3.45, 7.0), .07)
    beam("oak", (-.95, 3.45, 7.55), (-.62, 3.45, 7.55), .16)
    beam("iron_forged", (-.95, 3.45, 7.55), (-.82, 3.45, 7.55), .2)
    # Star: gilt crowns and bands on the chimneys, the heat dial on the bridge, glass
    for s in (-1, 1):
        cx = s * 1.55
        for z in (10.6, 11.0):
            for a, b in (((-.4, -.42), (.4, -.42)), ((.4, -.42), (.4, .42)), ((.4, .42), (-.4, .42)), ((-.4, .42), (-.4, -.42))):
                beam("brass", (cx + a[0], 3.5 + a[1], z), (cx + b[0], 3.5 + b[1], z), .07)
        box(BLUE, (.74, .05, .33), (cx, 3.08, 10.8), edge=.008)
        star("brass", (cx, 3.04, 10.8), .14, .02, 4, .3)
        glow(cx, 3.02, 8.2, .17)
        rod("brass", (cx, 3.02, 8.0), (cx, 3.2, 8.0), .03)
    beam("brass", (0, 3.15, 9.15), (0, 3.15, 9.6), .08)
    beam("brass", (0, 3.15, 9.15), (0, 3.5, 9.15), .08)
    dial(0, 3.08, 10.0, .65)
    # great gilt coronets on the chimneys, lit chimney windows, and an enamel roof with gilt ridge over the lift
    for s in (-1, 1):
        cx = s * 1.55
        for i in range(10):
            a = pi * i / 5
            p = V((cx + .52 * math.cos(a), 3.5 + .52 * math.sin(a), 11.0))
            q = V((cx + .95 * math.cos(a), 3.5 + .95 * math.sin(a), 11.8))
            beam("brass", p, q, .17, .08)
            ball(GLASS, q, .12, 12)
        for z, r in ((11.0, .56), (11.35, .7)):
            ring("brass", (cx, 3.5, z), r, .09)
        for i in range(4):
            a = pi / 2 * i + pi / 4
            rod("brass", (cx, 3.5, 11.0), (cx + .56 * math.cos(a), 3.5 + .56 * math.sin(a), 11.0), .05)
        window((cx, 3.02, 9.5), .5, 1.25)
    mid = 3.915
    z = lambda x: 8.58 - 1.6 / 1.365 * abs(x - mid)
    for s in (-1, 1):
        e, t = mid + s * 1.27, mid + s * .18
        panel([(e, -4.75, z(e)), (e, -.42, z(e)), (t, -.42, z(t)), (t, -4.75, z(t))], -.05, .2, .09, 2)
    gilt((mid, -5.0, 8.75), (mid, -.3, 8.75), .15)
    sunburst((mid, -4.95, 7.9), .72, lens=.45)
    rod("brass", (mid, -4.9, 8.5), (mid, -4.9, 8.75), .08)
