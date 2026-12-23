"""Boiling vat at Star: a filter press, two tall copper condensers fed from the hoods, boil bells, gilded hoods and a
dial in the south gable. Vats and hoods at y -5, -1.8, 1.8; hood lip r 1.1 at z 4.15; roof z = 9.8 - .96 |x|."""
from upgrades.kit import *

VATS = (-5.0, -1.8, 1.8)
HOOD = ((4.17, 1.08), (4.28, 1.05), (4.45, .88), (4.6, .73), (4.8, .48), (5.3, .22))


def make():
    # Geared: an iron filter press with its screw at the north-east
    x, y = 2.75, 6.1
    for yy in (y - 1.05, y + 1.05):
        plinth(x, yy, 1.3, .35, .45)
        box("iron_cast", (1.15, .16, 1.25), (x, yy, 1.05), edge=.02)
    for dx in (-.5, .5):
        rod("steel", (x + dx, y - 1.1, 1.35), (x + dx, y + 1.1, 1.35), .055)
    for k in range(11):
        yy = y - .75 + k * .13
        box("iron_forged" if k % 2 else "linen", (.9, .1 if k % 2 else .05, .9), (x, yy, 1.05), edge=.008)
    rod("steel", (x, y + .6, 1.05), (x, y + 1.55, 1.05), .07)
    wheel((x, y + 1.5, 1.05), .48, .08)
    box("oak", (.8, 2.1, .1), (x, y, .28))
    for dy in (-.7, .7):
        box("oak_dark", (.8, .12, .24), (x, y + dy, .12))
    # Pumped: two copper condensers on the east side take the vapour from the hoods
    for cy, hoods in ((-3.4, (-5.0, -1.8)), (3.15, (1.8,))):
        cx = 2.85
        plinth(cx, cy, 1.25, 1.25, .5)
        lathe("copper", [(0, 0), (.5, 0), (.56, .15), (.56, 3.5), (.42, 3.85), (.15, 4.0), (0, 4.0)], (cx, cy, .5), sides=32)
        for z in (.8, 1.6, 2.4, 3.2, 3.95):
            ring("bronze", (cx, cy, z), .575, .04)
        for h in hoods:
            pipe([(.7, h, 4.6), (1.75, h, 4.75), (1.75, cy, 4.75), (cx, cy, 4.75), (cx, cy, 4.45)], .13)
        pipe([(cx + .5, cy, 1.0), (cx + .95, cy, 1.0), (cx + .95, cy, .06)], .08)
        valve((cx + .95, cy - .2, .75), .15)
        # Star: a glass in each condenser that shows the boil
        for z in (1.95, 2.8):
            glow(cx + .56, cy, z, .15)
        ring("brass", (cx, cy, 3.6), .59, .05)
    # Striking: a boil bell beside each hood, hung from the tie beam, with its hammer
    for v in VATS:
        rod("iron_forged", (2.05, v + .7, 3.95), (2.05, v + .7, 5.55), .025)
        beam("iron_forged", (2.05, v + .7, 5.55), (0, v + .7, 5.55), .07)
        bell(2.05, v + .7, 3.97, .24)
        beam("iron_forged", (2.05, v + .7, 4.4), (2.05, v + 1.15, 4.4), .06)
        striker((2.05, v + 1.15, 4.4), (2.05, v + .99, 3.72), .07)
    # Star: gilt and enamel hoods
    for v in VATS:
        ring("brass", (0, v, 4.16), 1.1, .05)
        lathe(BLUE, [(1.07, 4.2), (1.075, 4.2), (.985, 4.36), (.975, 4.36)], (0, v, 0), sides=48)
        ring("brass", (0, v, 4.37), .985, .03)
        for i in range(8):
            a = pi / 4 * i + pi / 8
            pts = [(math.cos(a) * (r + .01), v + math.sin(a) * (r + .01), z) for z, r in HOOD[2:]]
            for p, q in zip(pts, pts[1:]):
                rod("brass", p, q, .022, sides=8)
    for s in (-1, 1):
        rod("brass", (0, -7.9, 9.82), (s * 4.3, -7.9, 5.68), .06)
        glow(s * 4.3, -7.82, 5.5, .14)
    beam("brass", (0, -7.25, 7.3), (0, -7.75, 7.3), .14)
    dial(0, -7.8, 7.3, .85)
    # big enamel roof panels, a gilt ridge and verges, lit gable windows and the great glass retort on the ridge
    z = lambda x: 9.8 - .96 * abs(x)
    for s in (-1, 1):
        for a, b in ((-7.5, -2.8), (-2.4, 2.4), (2.8, 7.5)):
            panel([(s * 3.95, a, z(3.95)), (s * 3.95, b, z(3.95)), (s * 1.35, b, z(1.35)), (s * 1.35, a, z(1.35))], -.05, .2, .1, 1)
        gilt((0, -7.78, 9.84), (s * 4.25, -7.78, 5.76), .14)
        gilt((s * 4.25, -7.78, 5.72), (s * 4.25, 7.78, 5.72), .1)
        window((s * 1.7, -7.75, 6.75), .8, 1.35)
        rod("iron_forged", (s * 1.7, -7.75, 7.4), (s * 1.7, -7.75, 8.2), .05)
    y = -7.2
    lathe("copper", [(0, 0), (.36, .02), (.3, .3), (0, .32)], (0, y, 9.65), sides=24)
    ball(GLASS, (0, y, 10.35), .5, 32)
    for t in (X90, turned(0, rad(90), 0)):
        ring("brass", (0, y, 10.35), .52, .05, t)
    ring("brass", (0, y, 10.35), .52, .05)
    pipe([(0, y, 10.75), (0, y, 10.86), (0, y + 1.3, 10.86), (0, y + 1.3, 9.7)], .07, "brass")
