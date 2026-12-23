"""The furnace: eight clustered piers with pointed arches round the hearth, the brick stack with its stone ribs and
gilded hoops, and the crown of twelve gilded flames round the mouth. The fire is seen through every arch."""
from blast_works.common import *
from kit import *

spare(globals())

R = 4.45                        # circle of the piers
SPRING, TOP = 3.3, 6.0
CHORD = 2 * R * math.sin(pi / 8)
WIDE = CHORD - .85
FACE = R * math.cos(pi / 8)
# outside of the stack: (radius, height)
LINE = [(4.75, 6.4), (4.95, 7.6), (4.92, 9.0), (4.55, 11.5), (3.95, 14.5), (3.4, 17.8), (2.95, 21.0), (2.6, 24.0), (2.4, 26.4), (2.45, 27.0), (2.72, 27.9)]
SOOT = [((0, 0, 28.0), 4.5, .9), ((0, 0, 4.6), 5.0, .65), ((0, 4.4, 3.4), 2.2, .8)]


def radius(z):
    for (r0, z0), (r1, z1) in zip(LINE, LINE[1:]):
        if z0 <= z <= z1:
            return r0 + (r1 - r0) * (z - z0) / (z1 - z0)
    return LINE[-1][0] if z > 20 else LINE[0][0]


def arcade():
    # the stepped round sole, with a drain towards the tap
    lathe("stone_cut", [(0, 0), (5.45, 0), (5.45, .2), (5.2, .22), (5.2, .38), (4.9, .4), (0, .4)], sides=48)
    for k in range(8):
        a = pi / 8 + k * pi / 4
        with placed(polar(R, a, .4), turned(0, 0, a)):
            pier(0, 0, SPRING - .4, .72)
            stack("stone_cut", [(0, 0), (0, TOP - SPRING - .5)], .62, .62, (0, 0, SPRING - .4))
            # a set-off buttress slab in front of each pier, running up past the cornice
            plate("stone_cut", [(.3, 0), (.85, 0), (.85, 1.6), (.7, 1.9), (.7, 3.6), (.5, 4.0), (.5, 5.2), (.3, 5.9)], .3, (0, 0, 0), X90)
            pinnacle(.3, 0, 5.75, 2.2, .34)
    for k in range(8):
        a = k * pi / 4                  # middle of an opening
        with placed(polar(FACE, a), turned(0, 0, a + pi / 2)):      # x along the side, -y outwards
            line = pointed(WIDE, SPRING, 16)
            half = CHORD / 2 - .24
            plate("brick_laid", [(-half, SPRING), *line, (half, SPRING), (half, TOP), (-half, TOP)], .42, (0, .03, 0), X90)
            pointed_stones("stone_cut", WIDE, SPRING, .26, .52, (0, 0, 0), stones=8)
            pointed_stones("stone_cut", WIDE - .34, SPRING, .16, .22, (0, -.1, 0), stones=6)
            # hood mould and its finial
            path = [(x, -.3, y) for x, y in outward(pointed(WIDE, SPRING, 16), .33)]
            sweep("stone_cut", path, .055, round_=1)
            z = tip(WIDE, SPRING)
            lathe("gold", [(0, 0), (.09, .06), (.04, .14), (.11, .26), (0, .5)], (0, -.3, z + .36), sides=10)
    # the cornice over the arches: two mouldings and a gilded line between
    lathe("stone_cut", [(4.2, TOP), (4.95, TOP), (5.1, TOP + .18), (5.1, TOP + .32), (4.8, TOP + .42), (4.2, TOP + .42)], sides=64)
    ring("gold", 5.1, TOP + .2, .06, .07)
    for k in range(48):
        a = 2 * pi * (k + .5) / 48
        box("stone_cut", (.16, .14, .16), polar(4.96, a, TOP - .02), turned(0, 0, a))


def hearth():
    # the basin of the melt, raised on a brick kerb, and the coals round it
    lathe("brick_fire", [(2.5, .4), (2.9, .4), (2.9, 1.05), (2.75, 1.15), (2.5, 1.15), (2.5, .4)], sides=40)
    lathe("hot", [(0, .95), (1.2, 1.0), (2.5, .92)], sides=32)
    ring("iron_cast", 2.9, .85, .1, .14, 40)
    rnd = dice()
    for i in range(170):
        a, r = rnd.random() * 2 * pi, rnd.uniform(3.0, 3.7)
        if abs(a - 1.5 * pi) < .25 or abs(a - .5 * pi) < .2:
            continue
        s = rnd.uniform(.14, .3)
        box(rnd.choice(("fire", "hot_red", "slate", "slate", "slate")), (s, s, s * .7), polar(r, a, .4 + s * .3),
            turned(rnd.random(), rnd.random(), rnd.random()), edge=s * .25, rounds=1)
    # the charge: a low heap of glowing lumps over the melt, with tongues of flame standing out of it
    for i in range(230):
        a, r = rnd.random() * 2 * pi, 2.2 * rnd.random() ** .6
        s = rnd.uniform(.16, .42) * (1.15 - r / 3.5)
        box(rnd.choice(("hot_red", "hot_red", "slate", "slate", "fire", "hot")), (s, s * .8, s * .7), polar(r, a, 1.0 + 1.1 * (1 - r / 2.3) ** 1.3 + rnd.uniform(-.08, .1)),
            turned(rnd.random() * 3, rnd.random() * 3, rnd.random() * 3), edge=s * .28, rounds=1)
    for i in range(16):
        a, r = i * 2.4, .25 + .1 * i
        high = 2.1 - .085 * i
        with placed(polar(r, a, 1.3), turned(0, 0, a * 1.7)):
            plate("fire" if i % 3 == 0 else "hot_red", flame(high, high * .34), .03, turn=X90, edge=0)
    # the belly of brick above the fire, seen from below, and the glowing throat
    lathe("brick_fire", [(1.6, 6.5), (2.6, 4.6), (2.9, 4.7), (4.2, 6.1)], sides=40)
    lathe("hot_red", [(0, 6.6), (1.6, 6.5)], sides=24)
    ring("iron_cast", 2.75, 4.5, .16, .22, 40)
    for k in range(8):
        a = k * pi / 4 + pi / 8
        sweep("iron_forged", [polar(2.75, a, 4.6), polar(3.4, a, 5.0), polar(4.2, a, 4.2)], .06, round_=1)
    mark("fire_1", (0, 0, 1.4))
    # the tap on the north side: a stone spout with an iron runner down to the ladle
    y0, y1 = 2.85, 6.0
    for s in SIDES:
        beam("iron_cast", (s * .2, y0, 3.32), (s * .2, y1, 2.98), .07, .24)
    beam("iron_cast", (0, y0, 3.2), (0, y1, 2.86), .44, .07)
    beam("hot", (0, y0, 3.27), (0, y1 - .02, 2.93), .3, .05, edge=0)
    for s in SIDES:
        sweep("iron_forged", [(s * .24, y1 - .5, 3.0), (s * 1.2, 4.6, 4.4), (s * 1.62, 4.1, 4.5)], .045, round_=1)


def shell():
    outer = [(r, z) for r, z in LINE]
    inner = [(r - .42, z) for r, z in LINE[::-1]]
    lathe("brick_laid", outer + inner[:5], sides=64)
    lathe("hot_red", [(0, 26.2), (2.1, 26.4)], sides=32)
    mark("smoke_1", (0, 0, 28.2))
    # eight stone ribs up the piers' lines, stepped thinner as they rise
    zs = [LINE[0][1]] + [z for _, z in LINE[1:-2]] + [26.4]
    for k in range(8):
        a = pi / 8 + k * pi / 4
        for lo, hi, w, d in ((0, 3, .38, .30), (3, 6, .30, .24), (6, len(zs) - 1, .22, .18)):
            path = [polar(radius(z) + d * .3, a, z) for z in zs[lo:hi + 1]]
            sweep("stone_cut", path, [(-w / 2, -d / 2), (w / 2, -d / 2), (w / 2, d * .2), (w * .22, d / 2), (-w * .22, d / 2), (-w / 2, d * .2)])
        for z in (zs[3], zs[6]):
            pinnacle(*polar(radius(z) + .2, a, z - .5)[:], 1.5, .3, False)
    # gilded hoops: a broad band with two fine lines, unequally spaced
    for z, wide in ((8.1, .42), (11.0, .2), (14.6, .36), (19.0, .18), (22.6, .3)):
        r = radius(z)
        ring("iron_forged", r + .03, z, .1, wide)
        for dz in (0, wide - .06):
            ring("gold", r + .085, z + dz, .06, .06)
        for k in range(24):
            a = 2 * pi * k / 24
            lathe("gold", [(.07, 0), (.04, .04), (0, .05)], polar(r + .075, a, z + wide / 2), towards(polar(1, a)), 8)
    # small glowing lancets low in the belly, between the ribs
    for k in range(8):
        a = k * pi / 4
        z = 12.2
        r = radius(z + .6)
        with placed(polar(r + .04, a, z), turned(0, 0, a + pi / 2)):
            plate("hot_red", [(-.26, 0), (.26, 0), *pointed(.52, .9, 8)[::-1]][:], .08, (0, .06, 0), X90)
            pointed_frame("stone_cut", .52, .9, .17, .34, (0, .02, 0), X90, steps=8)
            box("stone_cut", (1.0, .42, .16), (0, 0, -.06))
            rod("iron_forged", (0, -.02, 0), (0, -.02, 1.3), .025, sides=8)
    # the collar under the mouth
    lathe("stone_cut", [(2.3, 26.3), (2.75, 26.5), (2.95, 26.8), (2.95, 27.05), (2.55, 27.2)], sides=64)
    ring("gold", 2.95, 26.88, .08, .1)
    for k in range(24):
        a = 2 * pi * (k + .5) / 24
        plate("stone_cut", [(0, 0), (.45, 0), (.4, -.2), (0, -.7)], .14, polar(2.45, a, 26.55), turned(0, 0, a) @ X90)
    ring("iron_forged", 2.72, 27.9, .14, .2)


def flame(high, wide):
    """Outline of a tongue of flame, x across, y up."""
    side = [(.30, 0), (.48, .14), (.50, .28), (.38, .42), (.20, .52), (.16, .64), (.24, .76), (.20, .88), (.04, 1.0),
            (.10, .84), (.02, .72), (-.10, .62), (-.12, .50), (-.02, .40), (-.02, .32), (-.14, .36), (-.22, .50), (-.38, .46),
            (-.34, .34), (-.46, .24), (-.44, .10), (-.30, 0)]
    return [(x * wide, y * high) for x, y in side]


def crown():
    for k in range(12):
        a = 2 * pi * k / 12
        high, wide = (3.7, 1.25) if k % 2 == 0 else (2.5, .95)
        with placed(polar(2.72, a, 28.05), turned(0, 0, a + pi / 2) @ turned(.09, 0, 0)):
            line = flame(high, wide)
            plate("gold", line, .09, (0, 0, 0), X90, holes=[[(x * .42 + .02 * wide, y * .45 + .1 * high) for x, y in flame(high, wide)]] if k % 2 == 0 else (), edge=.012)
            path = [(x * wide, -.06, y * high) for x, y in ((.02, 0), (.16, .2), (.1, .36), (-.02, .5), (.04, .7), (.14, .86))]
            sweep("gold", path, .035, round_=1)
    ring("gold", 2.72, 28.1, .1, .14)


def make():
    arcade()
    hearth()
    shell()
    crown()
    light()
