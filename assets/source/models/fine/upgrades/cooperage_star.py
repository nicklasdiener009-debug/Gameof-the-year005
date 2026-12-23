"""Cooper's filling house at Star: a screw hoop press, a steam bending box with its boiler, a hoop-driving ring of
trip mallets, gilt hoops and an enamelled head on the great cask. Vault under side z 4..5.2; cask axis x -2.15, z 1.45."""
from upgrades.kit import *


def cask(x, y, z, r=.42, h=.95, gilt=False):
    lathe("oak", [(0, 0), (r * .82, 0), (r, h * .5), (r * .82, h), (0, h)], (x, y, z), sides=24, edge=.006)
    for q, k in ((.06, .84), (.28, .96), (.72, .96), (.94, .84)):
        ring("brass" if gilt else "iron_forged", (x, y, z + h * q), r * k + .012, .022)


def make():
    # Geared: screw press that drives the hoops home
    x, y = 2.15, -3.4
    box("iron_cast", (1.25, 1.1, .3), (x, y, .24), edge=.025)
    for dx in (-.54, .54):
        rod("steel", (x + dx, y, .1), (x + dx, y, 3.05), .08)
    box("iron_forged", (1.34, .28, .24), (x, y, 2.95), edge=.02)
    cask(x, y, .38)
    ring("steel", (x, y, 1.4), .44, .035)
    box("iron_cast", (.9, .8, .14), (x, y, 1.48), edge=.02)
    for dx in (-.54, .54):
        box("brass", (.22, .2, .16), (x + dx, y, 1.48), edge=.015)
    rod("steel", (x, y, 1.5), (x, y, 3.3), .075)
    for k in range(10):
        ring("steel", (x, y, 1.62 + k * .11), .082, .018)
    ring("iron_forged", (x, y, 3.32), .42, .035)
    for a in (0, pi / 2):
        rod("iron_forged", (x - .42 * math.cos(a), y - .42 * math.sin(a), 3.32), (x + .42 * math.cos(a), y + .42 * math.sin(a), 3.32), .025)
    for k in range(5):          # spare hoops
        ring("iron_forged", (2.4, -1.85, .13 + k * .055), .46, .026)
    # Pumped: steam bending box on trestles, its copper boiler behind
    x = 2.35
    for yy in (1.55, 3.0):
        for dx in (-.34, .34):
            beam("oak_dark", (x + dx * 1.3, yy, .11), (x + dx, yy, .85), .1)
        box("oak_dark", (.85, .14, .1), (x, yy, .88))
    box("oak", (.66, 2.2, .55), (x, 2.3, 1.2), edge=.02)
    for yy in (1.35, 2.3, 3.25):
        box("iron_forged", (.7, .07, .59), (x, yy, 1.2), edge=.006)
    for k in (-1, 0, 1):        # staves, one end still in the box
        pipe([(x + k * .16, 1.3, 1.15), (x + k * .16, .95, 1.15)], .045, "oak", False)
    plinth(x, 4.35, .95, .95, .5, .08)
    vessel(x, 4.35, .58, .42, 1.35)
    pipe([(x, 4.35, 1.9), (x, 4.35, 2.2), (x, 2.9, 2.2), (x, 2.9, 1.45)], .07)
    pipe([(x, 2.9, 2.2), (x, 1.7, 2.2), (x, 1.7, 1.45)], .05)
    valve((x - .5, 4.15, 1.3), .15, turned(0, rad(90), 0))
    pipe([(x - .48, 4.15, 1.3), (x - .25, 4.3, 1.3)], .035)
    # Striking: a ring of trip mallets about a cask, and their bell
    x, y = -1.75, -3.5
    cask(x, y, .1)
    for dx, dy in ((-.62, -.62), (.62, -.62), (.62, .62), (-.62, .62)):
        rod("brass", (x + dx, y + dy, .1), (x + dx, y + dy, 2.45), .045)
    for z in (1.75, 2.4):
        for s in (-1, 1):
            beam("brass", (x - .62, y + s * .62, z), (x + .62, y + s * .62, z), .07)
            beam("brass", (x + s * .62, y - .62, z), (x + s * .62, y + .62, z), .07)
    for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1)):
        a = V((x + dx * .62, y + dy * .62, 1.75))
        b = V((x + dx * .4, y + dy * .4, 1.25))
        beam("oak", a, b, .07)
        box("iron_forged", (.17, .17, .2), b, edge=.015)
    beam("brass", (x - .62, y, 2.4), (x + .62, y, 2.4), .07)
    bell(x, y, 2.38, .24)
    # Star: gilt hoops on the great cask, an enamelled head, the dial in the south arch, lamps
    for yy, r in ((2.15, 1.25), (3.3, 1.29), (4.35, 1.19)):
        ring("brass", (-2.15, yy, 1.45), r, .04, X90, 64)
    motif(-2.15, 1.72, 1.45, .48)
    rod("brass", (-2.15, 1.7, 1.45), (-2.15, 2.2, 1.45), .1)
    rod("brass", (0, -5.34, 4.95), (0, -5.34, 5.25), .05)
    dial(0, -5.34, 4.6, .45)
    for s in (-1, 1):
        rod("brass", (s * 1.6, -5.3, 4.3), (s * 1.6, -5.3, 4.95), .02)
        glow(s * 1.6, -5.3, 4.2, .15)
    # enamel panels on the cask roof, gilt rims at both heads, lit head windows, a sunburst over the door
    def vault(y, deg, off=.2):
        r = 2.98 + .24 * (1 - (y / 5.4) ** 2) + off
        return V((r * math.cos(rad(deg)), y, 2.55 + r * math.sin(rad(deg))))

    for side, bays in ((0, ((-5.05, -2.9), (-2.4, -.25), (.25, 2.4), (2.9, 5.05))), (1, ((.25, 2.4), (2.9, 5.05)))):
        for a, b in bays:
            for lo, hi in ((24, 48), (48, 74)):
                d0, d1 = (180 - lo, 180 - hi) if side else (lo, hi)
                panel([vault(a, d0, .2), vault(b, d0, .2), vault(b, d1, .2), vault(a, d1, .2)], -.14, .04, .07, 1)
    for y in (-5.36, 5.36):
        rim = [vault(y, a, .0) for a in range(0, 181, 9)]
        for p, q in zip(rim, rim[1:]):
            rod("brass", p, q, .14, sides=10)
    for x in (-1.3, 1.3):
        window((x, 5.37, 3.9), .75, 1.45)
    sunburst((0, -5.22, 4.62), .95, lens=.05, rays=16)
