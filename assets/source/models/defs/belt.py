"""One metre of Rope Belt, and the leg that carries it. Belts run along y; the running surface is at z = 0
of the belt piece, so the port height is the top of the belt."""


def make(m):
    if m.lod == 3:
        m.box((.95, 1, .2), (0, 0, -.1), "belt", along="y", skip="zyY", bevel=0, vary=0)
        return
    for s in (-1, 1):
        m.box((.09, 1, .24), (s * .43, 0, -.02), "oak", along="y", skip="yY", bevel=.014, vary=0, shift=(.13 * s, .3))
        m.band((.09, .24), (s * .43, 0, -.02), .06, "y")
        if m.near(1):
            for y in (-.25, .25):
                m.bolt((s * .475, y, -.085), (s, 0, 0), .034)
            m.beam((s * .37, -.5, .035), (s * .37, .5, .035), .03, .03, "rope", bevel=0, skip="xX", vary=0)
    if m.near(1):
        m.box((.78, .1, .07), (0, 0, -.2), "oak_dark", along="x", skip="xX")
    if m.near(2):
        for y in (-.25, .25):
            with m.part(f"roller_{'a' if y < 0 else 'b'}", (0, y, -.075), last_lod=0, motion="spin", axis="x", turns=0,
                        roll_radius=.06):
                m.tube((-.385, 0, 0), (.385, 0, 0), .058, sides=8, strip="oak_dark", caps=False)
    if m.near(3):
        with m.part("surface", (0, 0, 0), last_lod=1, motion="scroll", axis="y"):
            m.surface(.77, 1.0)
        if m.near(1):       # the way back underneath
            with m.part("surface_back", (0, 0, -.15), last_lod=0, motion="scroll", axis="y", sign=-1):
                m.face([(-.37, .5, 0), (.37, .5, 0), (.37, -.5, 0), (-.37, -.5, 0)], "belt", (0, 1, 0), (.6, .6, .6))


def make_leg(m):
    """Trestle for a belt whose surface lies 1 m above the ground. Origin on the ground."""
    top = .86
    for s in (-1, 1):
        m.beam((s * .52, 0, .02), (s * .40, 0, top), .13, strip="oak")
        if m.near(2):
            m.box((.26, .26, .12), (s * .52, 0, .06), "stone", tint=(.62, .6, .56), bevel=.03, skip="z")
            m.band((.13, .13), (s * .43, 0, .68), .05, "z")
    if m.near(3):
        m.box((1.06, .13, .13), (0, 0, top - .07), "oak_dark", along="x")
    if m.near(2):
        for s in (-1, 1):
            m.beam((-s * .46, s * .035, .24), (s * .41, s * .035, .72), .05, .09, "oak_dark")
        m.bolt((0, -.07, .48), (0, -1, 0), .035)


def make_shaft(m):
    """Two metres of Oak Driveshaft with its bearing post. Origin on the ground, axle at 1.5 m along x."""
    with m.part("shaft", (0, 0, 1.5), last_lod=1, motion="spin", axis="x", turns=1.0):
        m.tube((-1, 0, 0), (1, 0, 0), .1, sides=10, strip="oak_dark", caps=m.lod == 0, vary=0)
        for x in (-.94, .94):
            if m.near(1):
                m.ring(.095, .118, .08, 10, "iron", "x", z=x)
    if m.near(3):
        m.bearing((0, 0, 1.5), "x", .1, foot=0)


MODELS = {"belt_1": (make, None), "belt_leg": (make_leg, None), "shaft_1": (make_shaft, None)}
