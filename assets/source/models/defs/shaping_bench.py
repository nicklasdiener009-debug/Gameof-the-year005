"""Shaping Bench, 5 x 7 m, 5 m high: a frame saw. Eccentrics lift the saw frame while a log rides through."""
from .shop_parts import eccentric, far, floor, key_cage, mount, plank_pile, shed

SAW, LOW = -.6, .83         # the countershaft: how far north, how high


def make(m):
    if m.lod == 3:
        far(m, 5, 7, 3.15, 4.75, "wood")
        return
    floor(m, 5, 7)
    shed(m, 5, 7, (-3.15, -1.15, 1.15, 3.15) if m.near(2) else (-3.15, 3.15), 3.15, 4.75, "wood")
    drive(m)
    saw(m)
    bench(m)
    key_cage(m, 1.72, -2.55)
    mount(m, 2.36, -2.1)
    m.signal((2.4, -3.3, 3.1), 1.7, side=-1)
    m.point("slot_tool", (0, SAW, 1.75), (0, -1, 0))
    m.point("slot_drive", (-1.6, 0, 1.5), (-1, 0, 0))


def drive(m):
    with m.part("drive_shaft", (0, 0, 1.5), motion="spin", axis="x", turns=1.0):
        m.tube((-2.5, 0, 0), (2.5, 0, 0), .1, sides=12, strip="oak_dark")
        if m.near(1):
            for x in (-2.42, 2.42):
                m.ring(.095, .115, .06, 12, "iron", "x", z=x)
        with m.at((-1.6, 0, 0), (1, 0, 0), 3.16):       # turned so that a tooth meets a gap of the pinion
            m.gear(.592, 24, .13, "x", peg=.07, spokes=3)
    for x in (-2.12, 2.12):
        m.bearing((x, 0, 1.5), "x", .1, foot=.14)
    with m.part("saw_shaft", (0, SAW, LOW), motion="spin", axis="x", turns=-2.0):
        m.tube((-1.95, 0, 0), (1.3, 0, 0), .075, sides=10, strip="oak_dark")
        with m.at((-1.6, 0, 0), (1, 0, 0), 3.16):
            m.gear(.292, 12, .15, "x", peg=.07, spokes=2, hub=.11)
        for x in (-.78, .78):
            eccentric(m, x, .22, .15, 180)
    for x in (-1.88, 1.22):
        m.bearing((x, SAW, LOW), "x", .075, foot=.14)


def saw(m):
    """The frame hangs on the two eccentrics, each running in an iron-shod yoke. Drawn at its lowest."""
    with m.part("saw_frame", (0, SAW, LOW - .15), motion="slide", axis="z", turns=-2.0, amplitude=.30, phase=180.):
        for s in (-1, 1):
            x = s * .78
            for t in (-1, 1):
                m.box((.1, .86, .09), (x, 0, t * .27), "oak_dark", along="y")
                if m.near(1):
                    m.box((.08, .1, .45), (x, t * .385, 0), "oak_dark", along="z")
                if m.near(1):
                    m.box((.09, .6, .012), (x, 0, t * .224), "iron", bevel=0)
            m.box((.1, .13, 1.85), (x, 0, .315 + .925), "oak", along="z")
            m.box((.1, .13, .12), (x, 0, -.375), "oak", along="z")
        for z in (-.45, 2.12):
            m.box((1.72, .14, .14), (0, 0, z), "oak", along="x")
            for s in (-1, 1):
                m.band((.14, .14), (s * .62, 0, z), .06, "x")
        for x in (-.13, 0, .13) if m.near(2) else ():
            m.box((.012, .13, 2.45), (x, 0, .84), "iron", tint=(1, 1, 1), along="z", bevel=0, vary=0)
            for z in (-.34, 2.0):
                if m.near(1):
                    m.box((.05, .05, .1), (x, 0, z), "iron", bevel=.006)
        for i in range(8 if m.near(1) else 0):      # teeth on the side the log comes from
            for x in (-.13, 0, .13):
                m.face([(x - .008, -.064, .3 + i * .09), (x + .008, -.064, .3 + i * .09), (x, -.1, .34 + i * .09)],
                       "iron", (0, 0, 1))
                m.face([(x, -.1, .34 + i * .09), (x + .008, -.064, .3 + i * .09), (x + .008, -.064, .39 + i * .09)], "iron", (0, 0, 1))
                m.face([(x - .008, -.064, .3 + i * .09), (x, -.1, .34 + i * .09), (x - .008, -.064, .39 + i * .09)], "iron", (0, 0, 1))
    # the guides: two posts on each side, between which the frame slides
    for s in (-1, 1):
        for t in (-1, 1):
            m.box((.14, .14, 2.95), (s * .99, SAW + t * .30, 1.6), "oak", along="z", skip="zZ")
            if m.near(1):
                m.box((.2, .06, 1.0), (s * .84, SAW + t * .10, 2.2), "oak_dark", along="z")
                m.box((.12, .2, .12), (s * .97, SAW + t * .19, 2.05), "oak_dark", along="y")
        m.box((.16, .8, .16), (s * .99, SAW, 3.0), "oak_dark", along="y")


def bench(m):
    m.belt_stub(0, -3.5, -2.1, legs=(-3.1, -2.4))
    m.belt_stub(0, 1.95, 3.5, legs=(2.3, 3.1))
    # roller bed: two rails, open where the blades pass
    for s in (-1, 1):
        m.box((.1, 4.0, .2), (s * .46, -.07, .9), "oak", along="y")
        for y in (-1.9, -1.05, .3, 1.7):
            m.box((.12, .12, .7), (s * .46, y, .45), "oak_dark", along="z", skip="zZ")
    for y in (-1.85, -1.45, -1.05, -.2, .25, .7, 1.15, 1.6) if m.near(2) else ():
        m.tube((-.42, y, .95), (.42, y, .95), .05, sides=8, strip="oak_dark", caps=False)
    # the log on its carriage, already slit, so that the blades run free in the cuts
    with m.part("log", (0, -2.0, 1.0), last_lod=1, motion="slide", axis="y", turns=.125, amplitude=.9, phase=270.):
        for x, w in ((-.205, .12), (-.065, .10), (.065, .10), (.205, .12)):
            m.box((w, 1.8, .27), (x, .9, .165), "oak", along="y", bevel=.012, tint=(1, .97, .9))
        for s in (-1, 1):
            m.box((.07, 1.8, .24), (s * .305, .9, .165), "oak_dark", along="y", tint=(.8, .72, .65))    # bark
        for y in (.05, 1.75):       # iron dogs that hold it together, clear of the blades
            m.box((.72, .06, .03), (0, y, .015), "iron", bevel=.005)
            if m.near(1):
                for s in (-1, 1):
                    m.box((.03, .06, .3), (s * .355, y, .16), "iron", bevel=.005)
    # finished planks, sawdust, waste
    plank_pile(m, 1.55, 1.95, .14, 1.9, 5, 4)
    plank_pile(m, -1.55, 2.2, .14, 1.6, 3, 3)
    if m.near(2):
        for x, y, r, h in ((0, -.55, .42, .22), (.25, -.85, .3, .13), (-.3, -.35, .26, .12)):
            m.tube((x, y, .13), (x, y, .13 + h), r, r * .15, 10, "thatch", caps=False, tint=(1, .93, .8), vary=.1)
    for i in range(5 if m.near(1) else 3 if m.near(2) else 0):       # logs that wait
        x, z = ((-1.75, .3), (-1.42, .3), (-1.58, .59), (-1.08, .3), (-1.25, .59))[i]
        m.tube((x, -2.95, z), (x, -1.45, z), .16, sides=10, strip="oak_dark")


MODELS = {"shaping_bench": (make, "shaping_bench")}
