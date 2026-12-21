"""Farmstead, 12 x 12 m, 6 m high: a thatched barn behind field strips. Cams on the drive shaft lift four
flails that thresh the crop above the belt; a crank wheel pushes a harvest cart up and down between the strips."""
import math

from kit.shapes import unit, vec

from .mine_head_1 import axle, cog, ground, key_cage, mesh_angles

EAVES, RIDGE, MID, SPAN = 2.95, 5.75, .8, 5.7
FLAIL_Y, FLAIL_Z, LOBE = -1.15, 1.87, .52       # pivot of the flails, reach of a cam
CART_X, PIN = -2.9, .7


def make(m):
    if m.lod == 3:
        m.box((8.4, 4.8, 2.9), (0, MID, 1.5), "planks", skip="z")
        m.roof(9.0, SPAN, EAVES, RIDGE, "dig", pos=(0, MID, 0))
        for x in (-4.6, 2.2):
            m.box((2.4 if x < 0 else 6.0, 3.6, .6), (x, -3.9, .3), "thatch", tint=(.75, .85, .4), skip="z")
        return
    ground(m, 12, 12, tint=(.50, .42, .32))
    axle(m, -6, 6, (-5.6, -1.75, 1.75, 5.6))
    flails(m)
    cart(m)
    barn(m)
    stores(m)
    fields(m)
    key_cage(m, 5.2, -1.1)
    m.signal((5.55, -5.55, .1), 3.4, side=-1)
    m.point("slot_tool", (0, 2.2, 1.6), (0, -1, 0))
    m.point("slot_drive", (CART_X, .5, 1.5), (0, 1, 0))
    m.point("slot_mount", (4.5, 2.2, 1.0), (1, 0, 0))


def flails(m):
    """Every cam has two lobes, so each flail falls twice per turn, the four of them one after the other."""
    rest = FLAIL_Z - .07 - 1.5                      # underside of a resting flail above the shaft
    lift = math.degrees(math.asin((LOBE - rest) / -FLAIL_Y))
    for i, x in enumerate((-.9, -.3, .3, .9)):
        start = 45 * i
        with m.part(f"cam_{i + 1}", (x, 0, 1.5), motion="spin", axis="x", turns=1.0):
            m.tube((-.09, 0, 0), (.09, 0, 0), .17, sides=10, strip="oak")
            for k in (0, 180):
                with m.at((0, 0, 0), (1, 0, 0), start + k):
                    m.box((.15, LOBE - .1, .15), (0, (LOBE + .1) / 2, 0), "oak_dark", along="y")
                    m.band((.15, .15), (0, LOBE - .06, 0), .07, "y")
        with m.part(f"flail_{i + 1}", (x, FLAIL_Y, FLAIL_Z), motion="swing", axis="x", turns=2.0, amplitude=lift,
                    phase=float((2 * start - 90) % 360)):
            m.box((.13, 3.75, .14), (0, 1.75, 0), "oak", along="y")
            m.box((.16, .34, .02), (0, -FLAIL_Y, -.075), "iron", bevel=0)
            m.band((.13, .14), (0, .12, 0), .08, "y")
            m.band((.13, .14), (0, 3.36, 0), .08, "y")
            m.box((.09, .09, .44), (0, 3.45, -.25), "oak_dark", along="z")
            m.box((.22, .5, .2), (0, 3.45, -.55), "oak_dark", along="y")
            for y in (-.16, .16):
                m.band((.22, .2), (0, 3.45 + y, -.55), .05, "y")
    # frame with the pivots
    m.tube((-1.3, FLAIL_Y, FLAIL_Z), (1.3, FLAIL_Y, FLAIL_Z), .045, sides=8, strip="iron")
    for x in (-1.3, 1.3):
        m.box((.2, .2, FLAIL_Z + .1), (x, FLAIL_Y, FLAIL_Z / 2 + .15), "oak", along="z", skip="z")
        m.beam((x, FLAIL_Y - .05, .7), (x, FLAIL_Y - .5, .12), .12, .12)
    m.box((2.8, .16, .16), (0, FLAIL_Y, 1.1), "oak", along="x")
    # threshing table: slopes to the belt, straw on top
    a, b = vec(0, 1.75, 1.16), vec(0, 2.95, 1.05)
    m.beam(a, b, 2.3, .09, "planks")
    for s in (-1, 1):
        m.beam(a + (s * 1.18, 0, .1), b + (s * 1.18, 0, .1), .08, .34)
        m.beam((s * 1.14, 2.9, 1.16), (s * .5, 3.35, 1.16), .07, .3)     # funnel to the belt
        for y in (1.85, 2.8):
            m.box((.13, .13, .98), (s * 1.08, y, .6), "oak_dark", along="z", skip="z")
    if m.near(2):
        for i in range(12 if m.near(1) else 3):
            r = m.rand()
            with m.at((-.95 + 1.9 * (i + .5) / (12 if m.near(1) else 3), 2.3 + (r[0] - .5) * .5, 1.16), (0, 0, 1), r[1] * 60 - 30):
                m.box((.3, .8, .07), strip="thatch", along="x", bevel=0, taper=.7, skip="z")
    m.belt_stub(0, 2.95, 6, legs=(3.3, 5.6))
    for y in (3.9, 4.75, 5.5) if m.near(1) else ():
        sheaf(m, vec(0, y, 1.13), .5)


def sheaf(m, p, size, turn=90):
    """Bundle of straw tied in the middle, lying down."""
    with m.at(p, (0, 0, 1), turn):
        m.tube((-size / 2, 0, 0), (0, 0, 0), size * .27, size * .17, 7, "thatch", around=True)
        m.tube((0, 0, 0), (size / 2, 0, 0), size * .17, size * .27, 7, "thatch", around=True)
        m.ring(size * .16, size * .2, size * .1, 7, "rope", "x")


def cart(m):
    """Pinion 12 teeth, crank wheel 36 teeth; the pin slides in an upright slot of the frame on the cart."""
    small, large = mesh_angles(180, 12, 36)
    y0, x = -1.2, CART_X + .2
    if m.near(2):
        with m.part("pinion", (CART_X, 0, 1.5), motion="spin", axis="x", turns=1.0):
            cog(m, .3, 12, .18, small)
    with m.part("crank_wheel", (CART_X, y0, 1.5), motion="spin", axis="x", turns=-1 / 3):
        cog(m, .9, 36, .13, large)
        m.tube((-.45, 0, 0), (.09, 0, 0), .07, sides=10, strip="iron")
        if m.near(2):
            m.tube((0, PIN, 0), (.30, PIN, 0), .055, sides=8, strip="iron")
            m.box((.03, .26, .26), (.075, PIN, 0), "iron")
    m.bearing((CART_X - .34, y0, 1.5), "x", .07, foot=.1)
    m.box((.2, .2, 1.3), (CART_X - .34, .55, .75), "oak_dark", along="z", skip="z") if m.near(1) else None
    # frame and cart, drawn at the southern end
    with m.part("harvest_cart", (x, y0 - PIN, .30), motion="slide", axis="y", turns=-1 / 3, amplitude=2 * PIN, phase=90.0):
        for s in (-1, 1):
            m.box((.12, .12, 2.05), (0, s * .12, 1.13), "oak_dark", along="z")
            m.box((.13, .42, .1), (0, 0, 1.2 + s * .95), "iron", along="y", bevel=.01)
        m.box((.14, 2.1, .14), (0, -.75, .12), "oak", along="y")
        m.beam((0, -.9, .2), (0, -.16, 1.0), .1, .1)
        with m.at((0, -1.95, 0)):
            m.box((.78, 1.35, .08), (0, 0, .22), "planks", along="y")
            for s in (-1, 1):
                m.box((.08, 1.5, .12), (s * .3, 0, .06), "oak_dark", along="y")
                for z in (.38, .58):
                    m.beam((s * (.40 + (z - .38) * .3), -.68, z), (s * (.40 + (z - .38) * .3), .68, z), .04, .14, "oak")
                for y in (-.62, .62):
                    m.beam((s * .38, y, .2), (s * .48, y, .74), .06, .07, "oak_dark")
                m.beam((-.4, s * .66, .45), (.4, s * .66, .45), .04, .3, "planks")
            if m.near(1):
                for y in (-.38, 0, .38):
                    for k in (-1, 1):
                        sheaf(m, vec(k * .17, y, .42 + .1 * (y == 0)), .62)
                sheaf(m, vec(0, -.15, .66), .62)
            else:
                m.box((.7, 1.2, .4), (0, 0, .45), "thatch", along="y", taper=.7, skip="z")
    # track: two rails on sleepers
    for s in (-1, 1):
        m.box((.09, 5.2, .09), (x + s * .3, -2.95, .245), "oak_dark", along="y")
        m.box((.05, 5.2, .02), (x + s * .3, -2.95, .295), "iron", along="y", bevel=0)
    for i in range(9 if m.near(1) else 0):
        m.box((.95, .16, .1), (x, -5.4 + i * .61, .16), "oak", along="x", skip="z")


def barn(m):
    s0, s1 = MID - SPAN / 2 + .4, MID + SPAN / 2 - .4
    xs = (-4.2, -1.45, 1.45, 4.2)
    for x in xs:
        for y in (s0, s1):
            m.box((.25, .25, EAVES - .15), (x, y, EAVES / 2 + .05), "oak", along="z", skip="zZ")
            m.box((.4, .4, .22), (x, y, .2), "stone", tint=(.62, .6, .56), bevel=.03, skip="z")
            m.band((.25, .25), (x, y, .65), .07, "z")
            m.band((.25, .25), (x, y, 2.1), .07, "z")
            for t in (-1, 1) if m.near(2) else ():
                if abs(x + t * .7) < 4.3 and (m.near(1) or y == s0):
                    m.beam((x, y, 2.2), (x + t * .7, y, EAVES - .06), .13, .14)
        m.beam((x, s0 - .15, EAVES + .04), (x, s1 + .15, EAVES + .04), .2, .22)
        m.beam((x, MID, EAVES), (x, MID, RIDGE - .22), .18)
        for t in (-1, 1):
            m.beam((x, MID + t * (SPAN / 2 - .2), EAVES), (x, MID, RIDGE - .28), .14, .19)
            if m.near(2):
                m.beam((x, MID + t * .1, EAVES + .4), (x, MID + t * 1.15, EAVES + 1.45), .12, .13)
    for y in (s0, s1):
        m.beam((-4.45, y, EAVES), (4.45, y, EAVES), .22, .24)
    for t in (-1, 1) if m.near(1) else ():
        m.beam((-4.4, MID + t * 1.4, EAVES + 1.16), (4.4, MID + t * 1.4, EAVES + 1.16), .11, .13, "oak_dark")
        for i in range(7):
            x = -3.6 + i * 1.2
            m.beam((x, MID + t * (SPAN / 2 - .15), EAVES + .02), (x, MID, RIDGE - .16), .08, .1, "oak_dark")
    # walls: boards on the gable ends (low, the shaft passes above) and on the north side beside the belt
    n = 4 if m.near(1) else 1
    for x in (-4.2, 4.2):
        for i in range(n):
            m.box((.05, s1 - s0 - .24, 1.1 / n - .012), (x, (s0 + s1) / 2, .16 + 1.1 * (i + .5) / n), "oak" if n > 1 else "planks",
                  along="y", vary=.3)
        m.box((.13, s1 - s0 - .24, .09), (x, (s0 + s1) / 2, 1.3), "oak_dark", along="y")
        if m.near(3):       # plaster in the gable, both sides
            for t in (-1, 1):
                for d in (-.04, .04):
                    tri = [vec(x + d, MID, EAVES + .1), vec(x + d, MID + t * 2.5, EAVES + .1), vec(x + d, MID, RIDGE - .3)]
                    if (t > 0) != (d > 0):
                        tri.reverse()
                    m.face(tri, "plaster", (0, 1, 0), shift=(m.rand()[0], .5))
    for s in (-1, 1):
        for i in range(n * 2 if m.near(1) else 1):
            k = n * 2 if m.near(1) else 1
            m.box((2.55, .05, 2.55 / k - .012), (s * 2.83, s1, .18 + 2.55 * (i + .5) / k), "oak" if k > 1 else "planks", along="x",
                  vary=.3)
    m.roof(9.1, SPAN, EAVES, RIDGE, "dig", course=.42, pos=(0, MID, 0))


def stores(m):
    """Hay in the east bay, sacks and a barrel in the west bay."""
    if m.near(1):
        for x, y, z in ((2.35, 2.5, .1), (3.35, 2.5, .1), (2.4, 1.75, .1), (3.4, 1.72, .1), (2.75, 2.45, .62), (3.7, 2.4, .62),
                        (3.2, 2.45, 1.14)):
            r = m.rand()
            with m.at((x, y, z + .25), (0, 0, 1), r[0] * 10 - 5):
                m.box((.94, .62, .5), strip="thatch", along="x", bevel=.04, vary=.2)
                for k in (-.24, .24):
                    m.box((.035, .65, .53), (k, 0, 0), "rope", along="y", bevel=0)
        for x, y in ((-3.6, 2.6), (-3.05, 2.7), (-3.4, 2.05)):
            with m.at((x, y, .1), (0, 0, 1), m.rand()[0] * 90):
                m.tube((0, 0, 0), (0, 0, .42), .24, .25, 8, "plaster", around=True, tint=(.72, .60, .42), caps=False)
                m.tube((0, 0, .42), (0, 0, .62), .25, .08, 8, "plaster", around=True, tint=(.72, .60, .42), caps=False)
                m.tube((0, 0, .60), (0, 0, .74), .07, .12, 8, "plaster", around=True, tint=(.72, .60, .42))
        for z0, z1, r0, r1 in ((.1, .55, .27, .33), (.55, 1.0, .33, .27)):
            m.tube((-2.1, 2.6, z0), (-2.1, 2.6, z1), r0, r1, 14, "planks")
        for z, r in ((.2, .29), (.42, .325), (.68, .325), (.9, .29)):
            with m.at((-2.1, 2.6, z)):
                m.ring(r - .01, r + .015, .05, 14, "iron", "z")
    elif m.near(2):
        m.box((2.0, 1.4, 1.1), (3.0, 2.2, .65), "thatch", along="x", skip="z")


def tuft(m, p):
    """One plant: a low bush of leaves with long blades that fan out, tips turning gold."""
    r = m.rand()
    green = (.52 + r[1] * .2, .74 + r[2] * .14, .28 + r[3] * .1)
    with m.at(p, (0, 0, 1), r[0] * 90):
        m.box((.26, .26, .14), (0, 0, .07), "thatch", tint=green, along="x", bevel=0, taper=.5, skip="z")
        for i in range(9):
            q = m.rand()
            a = 2 * math.pi * (i + q[0] * .7) / 9
            out, side = vec(math.cos(a), math.sin(a), 0), vec(-math.sin(a), math.cos(a), 0)
            h, lean = .46 + q[1] * .30, .05 + q[2] * .16
            foot, tip = out * .05 + (0, 0, .08), out * (.06 + lean) + (0, 0, h)
            knee = (foot + tip) / 2 - out * lean * .15
            c = vec(*green) if i % 3 else vec(.95, .84, .48)
            for pts in ((foot - side * .02, foot + side * .02, knee + side * .042, tip, knee - side * .042),):
                m.face(pts, "thatch", side, c, shift=(q[3], .4), normals=[unit(out + (0, 0, 1.2))] * 5)
                m.face(pts[::-1], "thatch", side, c * .9, shift=(q[3], .4), normals=[unit(-out + (0, 0, 1.2))] * 5)


def fields(m):
    """Raised beds with rows of a green and golden crop, so that they suit every field."""
    y0, y1 = -5.55, -2.25
    for x in (-5.25, -4.2, -1.25, -.2, .85, 1.9, 2.95, 4.0):
        m.box((.85, y1 - y0, .16), (x, (y0 + y1) / 2, .17), "rock", tint=(.34, .24, .16), along="y", skip="z", taper=.97, bevel=.03)
        for row in (-.21, .21) if m.near(1) else ():
            for i in range(9):
                r = m.rand()
                tuft(m, vec(x + row + (r[0] - .5) * .06, y0 + .2 + (y1 - y0 - .4) * i / 8, .24))
        for row in () if m.near(1) else (-.21, .21) if m.near(2) else (0,):
            n = 2 if m.near(2) else 1
            for i in range(n):
                r = m.rand()
                w = .34 if m.near(2) else .75
                long, h = (y1 - y0 - .2) / n, .52 + r[0] * .2
                green = (.62 + r[1] * .25, .80 + r[2] * .1, .34 + r[3] * .12)
                with m.at((x + row + (r[4] - .5) * .05, y0 + .1 + long * (i + .5), .24 + h / 2), (0, 0, 1), r[5] * 12 - 6):
                    m.box((w * .62, long * .8, h), strip="thatch", tint=green, along="y", bevel=0, taper=1.55, skip="z")
    if m.near(1):           # scarecrow
        x, y = 2.42, -3.4
        m.tube((x, y, .1), (x, y, 1.75), .035, sides=6, strip="oak_dark")
        m.tube((x - .55, y, 1.35), (x + .55, y, 1.35), .03, sides=6, strip="oak_dark")
        m.box((.42, .2, .6), (x, y, 1.15), "stone", tint=(.50, .33, .22), along="z", taper=.8)
        for s in (-1, 1):
            m.tube((x + s * .1, y, 1.36), (x + s * .46, y, 1.33), .09, .08, 7, "stone", tint=(.50, .33, .22))
            m.tube((x + s * .46, y, 1.33), (x + s * .62, y, 1.3), .05, .09, 6, "thatch", around=True)
        m.tube((x, y, 1.5), (x, y, 1.74), .12, .13, 8, "plaster", tint=(.8, .66, .45))
        m.tube((x, y, 1.72), (x, y, 1.75), .27, .25, 10, "thatch", around=True)
        m.tube((x, y, 1.75), (x, y, 1.98), .15, .05, 8, "thatch", around=True)


MODELS = {"farmstead": (make, "farmstead")}
