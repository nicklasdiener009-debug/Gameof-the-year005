"""Wall Store, 4 x 4 m, 4 m high: a squat stone tower under a tiled roof. Bricks and iron come in through two
arches; the heap inside and the pointer on the front rise with the stock."""
from defs.storehouse import barrel
from kit.shapes import vec

W, D, TOP = 1.86, 1.62, 2.3        # half width, half depth (behind the porch), height of the walls
RISE = 1.0                         # how far the stock rises from empty to full


def make(m):
    if m.lod == 3:
        m.box((3.7, 3.4, 2.4), (0, 0, 1.2), "masonry", skip="z")
        m.roof(3.9, 3.8, 2.95, 3.85, "store")
        for x in (-1.8, 1.8):
            p = [vec(x, 1.75, 2.35), vec(x, -1.75, 2.35), vec(x, -1.75, 2.95), vec(x, 0, 3.8), vec(x, 1.75, 2.95)]
            m.face(p if x < 0 else p[::-1], "plaster", (0, 1, 0))
        return
    m.box((3.96, 3.96, .14), (0, 0, .07), "masonry", bevel=.03, skip="z", along="x")
    tower(m)
    roof(m)
    stock(m)
    for x in (-1, 1):
        m.belt_stub(x, -2, -.95, legs=(-1.84,) if m.near(1) else ())
    gauge(m)
    m.signal((1.72, -1.77, 1.62), 2.1, side=-1)
    if m.near(1):       # iron holders on the wall
        for z in (1.72, 2.12):
            m.box((.15, .16, .05), (1.72, -1.72, z), "iron")
    if m.near(1):       # mortar tubs and spare stones by the west wall
        barrel(m, (0, -1.8, .14), .2, .5)


def tower(m):
    z0, h, t = .14, TOP - .14, .36
    for x in (-1, 1):
        with m.at((x * (W / 2), -D, z0)):
            m.arch(W, h, 1.04, 1.16, t, trim_out=.05)
            # the belt runs through the arch; below it the wall is closed
            m.box((1.04, t - .08, .68), (x * .07, t / 2, .34), "masonry", along="x", bevel=0, skip="xXz")
    for s in (-1, 1):
        m.box((t, 2 * D, h), (s * (W - t / 2), 0, z0 + h / 2), "masonry", along="y", bevel=0, skip="yz")
    m.box((2 * W, t, h), (0, D - t / 2, z0 + h / 2), "masonry", along="x", bevel=0, skip="z")
    for sx in (-1, 1):
        for sy in (-1, 1):
            m.quoins(sx * W, sy * D, z0, TOP, sx, sy)
    # coping, and the four corner piers that carry the roof
    for s in (-1, 1):
        m.box((2 * W + .1, .46, .1), (0, s * (D - .18), TOP + .05), "stone", tint=(.68, .66, .62), bevel=.02, along="x")
        m.box((.46, 2 * D - .8, .1), (s * (W - .18), 0, TOP + .05), "stone", tint=(.68, .66, .62), bevel=.02, along="y")
        for t2 in (-1, 1):
            m.box((.42, .42, .5), (s * (W - .2), t2 * (D - .2), TOP + .35), "masonry", bevel=.02, skip="zZ", along="x")
        if m.near(2):       # iron bands with wall anchors
            m.box((.03, 2 * D - .5, .09), (s * (W + .012), 0, 1.75), "iron", along="y", bevel=.005)
            for y in (-1.0, 0, 1.0):
                m.bolt((s * (W + .02), y, 1.75), (s, 0, 0), .045)
    if m.near(2):
        m.box((2 * W - .6, .03, .09), (0, D + .012, 1.75), "iron", along="x", bevel=.005)
        for x in (-1.1, 0, 1.1):
            m.bolt((x, D + .02, 1.75), (0, 1, 0), .045)


def roof(m):
    e = 2.88
    for s in (-1, 1):
        m.beam((-1.9, s * (D - .16), e), (1.9, s * (D - .16), e), .18, .18)
        m.beam((s * (W - .18), -1.75, e + .02), (s * (W - .18), 1.75, e + .02), .16, .16)
        m.beam((s * (W - .18), 0, e), (s * (W - .18), 0, 3.66), .13, .13)
        for t in (-1, 1):
            m.beam((s * (W - .18), t * 1.72, e + .0), (s * (W - .18), 0, 3.62), .12, .14)
            if m.near(2):
                x = s * (W - .18)
                for d in (-.03, .03):
                    tri = [vec(x + d, 0, e + .05), vec(x + d, t * 1.6, e + .05), vec(x + d, 0, 3.62)]
                    if (t > 0) != (d > 0):
                        tri.reverse()
                    m.face(tri, "plaster", (0, 1, 0), shift=(m.rand()[0], .5))
    m.roof(3.9, 3.76, 2.9, 3.82, "store")


def stock(m):
    """Drawn empty. The heap stands on the floor of the store and is pushed up through it."""
    foot = .62
    m.box((2 * W - .72, 2 * D - .72, .08), (0, 0, .5), "planks", along="x")
    with m.part("stock", (0, 0, foot), last_lod=1, motion="level", axis="z", amplitude=RISE):
        w, d = 2 * W - .78, 1.9
        y = .24
        m.box((w, d, .7), (0, y, .33), "brick", along="x", bevel=0, skip="z")
        if m.near(2):       # stepped pile, highest at the back
            m.box((w - .5, d - .7, .2), (0, y + .3, .78), "brick", along="x", bevel=0, skip="z")
            m.box((w - 1.3, d - 1.3, .2), (-.2, y + .5, .98), "brick", along="x", bevel=0, skip="z")
        if m.near(1):
            for i in range(26):
                r = m.rand()
                lay = 0 if i < 12 else 1 if i < 20 else 2
                x0, y0, z = ((-1.35, -.6, .68), (-1.0, .0, .88), (-.85, .4, 1.08))[lay]
                x1, y1 = ((1.35, -.28), (1.0, .35), (.45, 1.0))[lay]
                with m.at((x0 + (x1 - x0) * r[0], y0 + (y1 - y0) * r[1], z + .04), deg=r[2] * 180):
                    m.box((.25, .12, .08), (0, 0, 0), "brick", bevel=.006, skip="z", tint=(1, .95 - .2 * r[3], .9 - .2 * r[3]))
            for i in range(7):      # iron on top
                m.box((.1, .7, .06), (.55 + (i % 4) * .13, .75, .91 + .065 * (i // 4)), "iron", along="y", bevel=0, skip="z")


def gauge(m):
    """Board on the pier between the arches; the pointer shows the stock without looking inside."""
    y = -D - .05
    if m.near(2):
        m.box((.3, .06, RISE + .34), (0, y, .72 + RISE / 2), "oak_dark", along="z")
    if m.near(1):
        for i in range(6):
            m.box((.2 if i % 5 else .28, .02, .025), (0, y - .035, .72 + RISE * i / 5), "bronze", bevel=0)
        for z in (.62, .82 + RISE):
            m.box((.36, .09, .06), (0, y, z), "iron")
    with m.part("gauge_pointer", (0, y - .06, .72), last_lod=1, motion="level", axis="z", amplitude=RISE):
        m.box((.34, .04, .1), (0, 0, 0), "cloth", along="x", vary=0, bevel=.01)
        if m.near(1):
            m.tube((0, .0, 0), (0, -.04, 0), .04, sides=8, strip="iron")


MODELS = {"wall_store": (make, "wall_store")}
