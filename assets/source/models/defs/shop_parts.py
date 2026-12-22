"""Pieces that the long open sheds share: floor, timber frame with roof, key part cage, mount bracket."""
from kit.shapes import vec


def floor(m, w, d):
    """Rammed earth inside a stone kerb."""
    m.box((w - .1, d - .1, .14), (0, 0, .07), "rock", tint=(.62, .55, .46), skip="z", bevel=.03)
    if m.near(1):
        for s in (-1, 1):
            m.box((w - .04, .28, .2), (0, s * (d / 2 - .16), .1), "masonry", bevel=.03, skip="z")
            m.box((.28, d - .6, .2), (s * (w / 2 - .16), 0, .1), "masonry", bevel=.03, skip="z")


def far(m, w, d, eaves, ridge, kind, strip="oak_dark"):
    """The whole shed for the horizon."""
    m.box((w - .6, d - .8, eaves), (0, 0, eaves / 2), strip, skip="zZ")
    with m.at((0, 0, 0), (0, 0, 1), 90):
        m.roof(d - .04, w - .16, eaves, ridge, kind)


def shed(m, w, d, ys, eaves, ridge, kind, brace=.7, thick=.24):
    """Open shed with its ridge along y. ys = where posts and tie beams stand."""
    xp, end = w / 2 - .32, ys[-1]
    for y in ys:
        for sx in (-1, 1):
            x = sx * xp
            m.box((thick, thick, eaves - .3), (x, y, .18 + (eaves - .3) / 2), "oak", along="z", skip="zZ")
            m.box((.38, .38, .2), (x, y, .24), "stone", tint=(.62, .6, .56), bevel=.03, skip="z")
            m.band((thick, thick), (x, y, .62), .07, "z")
            m.band((thick, thick), (x, y, eaves - .75), .07, "z")
            if m.near(2):
                m.beam((x, y, eaves - .15 - brace), (x - sx * brace, y, eaves - .12), .12, .14)
                sy = 1 if y < 0 else -1
                m.beam((x, y, eaves - .15 - brace), (x, y + sy * brace, eaves - .12), .12, .14)
                m.bolt((x, y - sy * thick / 2, eaves - .3), (0, -sy, 0))
        m.beam((-w / 2 + .2, y, eaves - .04), (w / 2 - .2, y, eaves - .04), .2, .22)
        if m.near(2):       # king post with struts
            rise = ridge - eaves
            m.beam((0, y, eaves), (0, y, ridge - .14), .16, .16)
            for t in (-1, 1):
                m.beam((t * .08, y, eaves + .22), (t * w * .24, y, eaves + rise * .52 - .16), .12, .13)
    for sx in (-1, 1):
        m.beam((sx * xp, -d / 2 + .1, eaves - .05), (sx * xp, d / 2 - .1, eaves - .05), .2, .22)
        if m.near(2):
            m.beam((sx * w * .24, -d / 2 + .12, eaves + (ridge - eaves) * .52 - .16),
                   (sx * w * .24, d / 2 - .12, eaves + (ridge - eaves) * .52 - .16), .13, .15, "oak_dark")
    for s in (-1, 1):       # gables: rafters and plaster
        y = s * end
        for t in (-1, 1):
            if m.near(3):
                m.beam((t * (w / 2 - .22), y, eaves - .1), (0, y, ridge - .2), .15, .2)
            for off in (-.05, .05):
                tri = [vec(0, y + off, eaves + .1), vec(t * (w / 2 - .4), y + off, eaves + .1), vec(0, y + off, ridge - .25)]
                if (t > 0) != (off < 0):
                    tri.reverse()
                m.face(tri, "plaster", (1, 0, 0), shift=(m.rand()[0], .5))
    if m.near(1):           # rafters under the shingles
        n = round(d / 1.1)
        for i in range(1, n):
            y = -d / 2 + d * i / n
            for t in (-1, 1):
                m.beam((t * (w / 2 - .35), y, eaves - .02), (0, y, ridge - .18), .09, .11, "oak_dark")
    with m.at((0, 0, 0), (0, 0, 1), 90):
        m.roof(d - .04, w - .16, eaves, ridge, kind)


def key_cage(m, cx, cy):
    """Iron cage on a stone foot, in which the key part turns."""
    cz = 1.42
    m.box((.5, .5, .9), (cx, cy, .6), "masonry", along="x", skip="z", bevel=.02)
    m.box((.56, .56, .08), (cx, cy, 1.08), "iron")
    with m.part("key_part", (cx, cy, cz), motion="spin", axis="z", turns=.5):
        m.tube((0, 0, -.28), (0, 0, .3), .03, sides=6, strip="iron")
        m.tube((0, 0, -.13), (0, 0, 0), .08, .17, 10, "bronze")
        m.tube((0, 0, 0), (0, 0, .13), .17, .08, 10, "bronze")
        if m.near(1):
            m.ring(.16, .2, .05, 14, "bronze", "z")
        if m.near(1):
            for i in range(8):
                with m.at((0, 0, 0), (0, 0, 1), i * 45):
                    m.box((.06, .04, .05), (.215, 0, 0), "bronze", bevel=.006)
    if m.near(2):
        for sx in (-1, 1):
            for sy in (-1, 1):
                m.box((.035, .035, .62), (cx + sx * .24, cy + sy * .24, 1.42), "iron", along="z", bevel=.006)
        m.box((.56, .56, .06), (cx, cy, 1.76), "iron")
        m.tube((cx, cy, 1.79), (cx, cy, 1.9), .16, .03, 8, "iron")
    m.point("slot_key_part", (cx, cy, cz), (0, -1, 0))


def mount(m, x, y, z=1.5):
    """Iron-bound board on the east side, where the mount part is bolted on."""
    if m.near(2):
        m.box((.08, 1.0, .8), (x, y, z), "planks", along="y")
    if m.near(1):
        for s in (-1, 1):
            m.box((.03, .08, .84), (x + .045, y + s * .36, z), "iron", along="z", bevel=.005)
            m.box((.12, .12, z + .3), (x - .08, y + s * .36, (z + .3) / 2 + .1), "oak_dark", along="z", skip="z")
            for t in (-1, 1):
                m.bolt((x + .06, y + s * .36, z + t * .3), (1, 0, 0), .03)
    m.point("slot_mount", (x + .06, y, z), (1, 0, 0))


def eccentric(m, x, r, e, deg, width=.12):
    """Round disc whose middle lies e beside the shaft, in direction deg (0 = north, 90 = up). A flat
    follower on it moves exactly like a sine wave."""
    import math
    c = vec(0, e * math.cos(math.radians(deg)), e * math.sin(math.radians(deg)))
    m.tube(c + (x - width / 2, 0, 0), c + (x + width / 2, 0, 0), r, sides=18, strip="oak")
    if m.near(1):
        with m.at(c + (x, 0, 0)):
            m.ring(r - .012, r + .001, width * .55, 18, "iron", "x")


def plank_pile(m, x, y, z, length=1.4, layers=3, across=3, along="y", strip="planks"):
    """Sawn planks in layers."""
    if not m.near(1):
        m.box((across * .2, length, layers * .07) if along == "y" else (length, across * .2, layers * .07),
              (x, y, z + layers * .035), strip, along=along)
        return
    for k in range(layers):
        for i in range(across):
            r = m.rand()
            off, slip = (i - (across - 1) / 2) * .2, (r[0] - .5) * .12
            size = (.185, length, .055) if along == "y" else (length, .185, .055)
            p = (x + off, y + slip, z + .03 + k * .062) if along == "y" else (x + slip, y + off, z + .03 + k * .062)
            m.box(size, p, "oak" if r[1] > .5 else "planks", along=along, bevel=.008)


MODELS = {}
