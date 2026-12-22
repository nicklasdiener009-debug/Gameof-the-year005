"""Joiner's Bench, 9 x 10 m, 6 m high: three mallets lifted by eccentrics on the shaft, an auger and a crane."""
import math

from .shop_parts import eccentric, far, floor, key_cage, mount, plank_pile, shed


def make(m):
    if m.lod == 3:
        far(m, 9, 10, 3.75, 5.8, "store")
        return
    floor(m, 9, 10)
    shed(m, 9, 10, (-4.6, -1.7, 1.7, 4.6) if m.near(2) else (-4.6, 0, 4.6), 3.75, 5.8, "store", brace=.8)
    drive(m)
    mallets(m)
    auger(m)
    crane(m)
    goods(m)
    key_cage(m, 0, -4.1)
    mount(m, 4.36, -2.6)
    m.signal((4.4, -4.75, 3.7), 2.0, side=-1)
    m.point("slot_tool", (0, 1.5, 1.45), (0, -1, 0))
    m.point("slot_drive", (-3.75, 0, 1.5), (-1, 0, 0))
    # hoist beam out of the south gable, the mark of this machine
    m.beam((0, -4.96, 5.1), (0, -3.2, 5.1), .16, .2, "oak_dark")
    if m.near(2):
        m.box((.1, .16, .26), (0, -4.86, 4.88), "oak_dark", along="z")
        with m.at((0, -4.86, 4.8)):
            m.ring(.03, .13, .05, 12, "iron", "x")
        for s in (-1, 1):
            m.tube((0, -4.86 + s * .115, 4.8), (0, -4.86 + s * .1, 4.0 if s < 0 else 3.4), .018, sides=5, strip="rope", caps=False)
        m.tube((0, -4.96, 4.0), (0, -4.96, 3.82), .03, .05, 6, "iron")


def drive(m):
    with m.part("drive_shaft", (0, 0, 1.5), motion="spin", axis="x", turns=1.0):
        m.tube((-4.5, 0, 0), (4.5, 0, 0), .1, sides=12, strip="oak_dark")
        for x in (-4.42, -1.9, 1.9, 4.42):
            if m.near(1):
                m.ring(.095, .115, .06, 12, "iron", "x", z=x)
        for i, x in enumerate((-.75, 0, .75)):
            eccentric(m, x, .24, .11, 120 * i, .16)
        with m.at((-3.75, 0, 0)):
            m.gear(.62, 24, .1, "x", face=1, spokes=3)
    for x in (-4.05, -1.5, 1.5, 4.05):
        m.bearing((x, 0, 1.5), "x", .1, foot=.14)


def mallets(m):
    """Long arms, hinged in the south. The eccentric under each arm lifts it; the mallet falls by its weight."""
    hinge, z = -1.3, 1.5 + .24 - .11 + .08
    lift = math.degrees(math.atan(.22 / 1.3))
    for i, x in enumerate((-.75, 0, .75)):
        with m.part(f"mallet_{i + 1}", (x, hinge, z), motion="swing", axis="x", turns=1.0, amplitude=lift, phase=120. * i):
            m.box((.13, 3.05, .16), (0, 1.375, 0), "oak", along="y")
            m.box((.14, .4, .014), (0, 1.3, -.085), "iron", bevel=0)
            m.box((.12, .12, .34), (0, 2.8, -.12), "oak_dark", along="z")
            m.box((.34, .34, .34), (0, 2.8, -.36), "oak", along="z", bevel=.03)
            for dz in (-.24, -.47):
                m.band((.34, .34), (0, 2.8, dz), .05, "z")
            m.band((.13, .16), (0, 2.55, 0), .06, "y")
            m.tube((-.11, 0, 0), (.11, 0, 0), .05, sides=8, strip="iron")
        for s in (-1, 1):
            m.box((.08, .22, z + .02), (x + s * .15, hinge, (z + .3) / 2), "oak_dark", along="z", skip="z")
    m.box((2.2, .24, .16), (0, hinge, .3), "oak_dark", along="x")
    # rest bar, so that nobody walks into the arms
    if m.near(2):
        for s in (-1, 1):
            m.box((.12, .12, 2.1), (s * 1.18, .75, 1.19), "oak", along="z", skip="z")
        m.box((2.6, .12, .14), (0, .75, 2.3), "oak", along="x")


def auger(m):
    """Crown wheel on the shaft, lantern wheel on a spindle to the north, spoon bit into a beam."""
    r = .31
    x = -3.75 + .05 + .045 + r - .03
    with m.part("auger", (x, .62, 1.5), motion="spin", axis="y", turns=2.0):
        m.tube((0, -.25, 0), (0, 1.25, 0), .075, sides=10, strip="oak_dark")
        m.lantern(r, 12, .2, "y")
        m.tube((0, 1.2, 0), (0, 1.4, 0), .085, .05, 8, "iron")
        m.tube((0, 1.4, 0), (0, 1.95, 0), .03, sides=6, strip="iron")
        if m.near(1):
            for k in range(8):
                with m.at((0, 1.45 + k * .055, 0), (0, 1, 0), k * 55):
                    m.box((.13, .02, .035), (0, 0, 0), "iron", bevel=0)
    m.bearing((x, 1.35, 1.5), "y", .075, foot=.14)
    # the beam that is bored, on trestles
    m.box((1.5, .26, .3), (x, 2.55, 1.5), "oak", along="x")
    for s in (-1, 1):
        m.box((.14, .4, .1), (x + s * .5, 2.55, 1.3), "oak_dark", along="y")
        for t in (-1, 1):
            m.beam((x + s * .5, 2.55 + t * .3, .14), (x + s * .5, 2.55 + t * .1, 1.26), .1, strip="oak_dark")
        if m.near(1):
            m.box((.06, .3, .03), (x + s * .5, 2.55, 1.665), "iron", bevel=.005)
    if m.near(1):
        for i in range(3):
            m.tube((x + (-.3, .28, .42)[i], 2.41, 1.5), (x + (-.3, .28, .42)[i], 2.425, 1.5), .04, sides=8, strip="iron", tint=(.2, .2, .2))
        m.tube((x, 2.2, .13), (x, 2.2, .24), .3, .05, 9, "thatch", caps=False, tint=(1, .93, .8))


def crane(m):
    """Turns between the end of the east belt and the bench, above the shaft and the arms."""
    x, y, z, reach = 2.9, 1.2, 3.3, 2.4
    m.box((.24, .24, 3.05), (x, y, .14 + 1.525), "oak", along="z", skip="z")
    m.box((.6, .6, .14), (x, y, .2), "stone", tint=(.62, .6, .56), bevel=.03)
    m.tube((x, y, 3.15), (x, y, 3.6), .06, sides=8, strip="iron")
    for t in (0, 90, 180, 270) if m.near(2) else ():
        dx, dy = round(math.cos(math.radians(t))), round(math.sin(math.radians(t)))
        m.beam((x + dx * .55, y + dy * .55, .2), (x + dx * .1, y + dy * .1, .85), .1, strip="oak_dark")
    with m.part("crane", (x, y, z), motion="swing", axis="z", turns=.125, amplitude=99.5, phase=270.):
        with m.at((0, 0, 0), (0, 0, 1), 161):
            m.box((3.1, .16, .2), (reach / 2 - .3, 0, .06), "oak", along="x")
            m.tube((0, 0, -.12), (0, 0, .22), .15, sides=10, strip="iron")
            m.box((.4, .34, .36), (-.68, 0, -.02), "stone", tint=(.55, .53, .5), bevel=.03)
            m.band((.16, .2), (1.2, 0, .06), .06, "x")
            m.band((.16, .2), (2.05, 0, .06), .06, "x")
            m.tube((reach, 0, -.02), (reach, 0, -.42), .02, sides=5, strip="rope", caps=False)
            if m.near(2):
                with m.at((reach, 0, -.06)):
                    m.ring(.03, .1, .05, 10, "iron", "y")
            # a bundle of pegged timber in a rope sling
            for i in range(4 if m.near(2) else 1):
                dy, dz = ((-.09, -.5), (.09, -.5), (-.09, -.66), (.09, -.66))[i]
                m.box((.8, .16, .14), (reach, dy, dz), "oak", along="x")
            if m.near(1):
                for s in (-1, 1):
                    m.box((.03, .38, .34), (reach + s * .22, 0, -.58), "rope", bevel=0, along="y")
                    m.beam((reach, 0, -.12), (reach + s * .22, 0, -.41), .025, strip="rope", bevel=0)


def goods(m):
    for s in (-1, 1):
        m.belt_stub(s * 2.5, -5.0, -1.9, legs=(-4.4, -3.2, -2.2))
        # table at the end of the belt
        m.box((1.1, 1.0, .1), (s * 2.5, -1.38, .95), "planks", along="x")
        for dx in (-.45, .45):
            for dy in (-.4, .4):
                m.box((.12, .12, .78), (s * 2.5 + dx, -1.38 + dy, .52), "oak_dark", along="z", skip="zZ")
    plank_pile(m, -2.5, -1.38, 1.0, .85, 3, 4)
    for i in range(6 if m.near(1) else 2 if m.near(2) else 0):       # bundles of pegs on the other table
        m.tube((2.2 + (i % 3) * .28, -1.7, 1.1 + i // 3 * .17), (2.2 + (i % 3) * .28, -1.05, 1.1 + i // 3 * .17), .09, sides=8,
               strip="oak")
    m.belt_stub(0, 3.3, 5.0, legs=(3.7, 4.6))
    # the bench under the mallets: thick top on trestles
    m.box((2.5, 2.4, .2), (0, 2.1, .9), "oak", along="x", bevel=.03)
    for x in (-1.05, 0, 1.05):
        for y in (1.1, 3.1):
            m.box((.2, .2, .68), (x, y, .48), "oak_dark", along="z", skip="zZ")
        if m.near(2):
            m.box((.12, 2.0, .14), (x, 2.1, .32), "oak_dark", along="y")
    # a frame being knocked together: three stiles under the mallets, two rails
    top = 1.0
    for x in (-.75, 0, .75):
        m.box((.2, 1.5, .13), (x, 1.75, top + .066), "oak", along="y", tint=(1, .96, .9))
        if m.near(1):       # the peg that the mallet drives home
            m.tube((x, 1.5, top + .12), (x, 1.5, top + .165), .04, sides=8, strip="oak_dark")
    for y in (1.15, 2.3) if m.near(2) else ():
        m.box((1.9, .16, .1), (0, y, top + .14), "oak", along="x", tint=(1, .96, .9))
    # finished frames against the east side, and planks
    if m.near(2):
        for k in range(3):
            with m.at((3.55 + k * .16, 3.3, .16), (0, 1, 0), 8):
                for y in (-.6, 0, .6):
                    m.box((.08, .14, 1.7), (0, y, .85), "oak", along="z")
                for z in (.25, 1.45):
                    m.box((.06, 1.5, .14), (0, 0, z), "oak_dark", along="y")
    plank_pile(m, -2.1, 3.7, .14, 1.7, 5, 4)


MODELS = {"joiner_bench": (make, "joiner_bench")}
