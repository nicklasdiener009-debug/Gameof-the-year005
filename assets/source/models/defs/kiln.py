"""Draught Kiln, 6 x 6 m, 9 m high: a beehive of brick. An eccentric on the drive shaft moves a long rod,
which opens and closes the lid on the chimney, so that the fire gets its draught."""
import math

from kit.shapes import vec

from .mine_head_1 import axle, ground, key_cage

PROFILE = ((.1, 2.06), (.85, 2.06), (1.6, 2.04), (2.35, 2.0), (3.0, 1.9), (3.6, 1.72), (4.2, 1.47), (4.75, 1.17),
           (5.25, .86), (5.75, .68), (6.5, .62), (7.2, .60))
TOP = 7.42              # rim of the chimney
STROKE = .40            # twice the eccentricity
ROD_X = -2.5


def make(m):
    if m.lod == 3:
        m.tube((0, 0, 0), (0, 0, 3), 2.05, 1.9, 16, "brick", caps=False, around=True)
        m.tube((0, 0, 3), (0, 0, 5.6), 1.9, .7, 16, "brick", caps=False, around=True)
        m.box((1.1, 1.1, 2.3), (0, 0, 6.5), "brick", skip="z")
        m.roof(4.6, 2.0, 2.4, 3.3, "fire", pos=(0, -1.95, 0))
        return
    ground(m, 6, 6)
    beehive(m)
    doors(m)
    draught(m)
    porch(m)
    pipe(m)
    key_cage(m, 2.45, 2.45, .9)
    m.signal((2.62, -2.72, .1), 3.6, side=-1)
    m.soot((0, 0, TOP + .3), 2.0, .7)
    for x in (-1.5, 1.5):
        m.soot((x, -1.9, 2.0), .9)
    m.point("smoke_1", (0, 0, TOP + .3), (0, 0, 1))
    m.point("fire_1", (0, -2.35, 1.0), (0, -1, 0))
    m.point("slot_tool", (0, -2.2, 1.5), (0, -1, 0))
    m.point("slot_drive", (ROD_X, -.6, 1.5), (0, -1, 0))
    m.point("slot_mount", (2.4, .9, 1.0), (1, 0, 0))


def beehive(m):
    rows = PROFILE if m.near(1) else PROFILE[::2] + PROFILE[-1:]
    if not m.near(2):
        rows = (PROFILE[0], PROFILE[4], PROFILE[8], PROFILE[-1])
    for (z0, r0), (z1, r1) in zip(rows, rows[1:]):
        m.tube((0, 0, z0), (0, 0, z1), r0, r1, 26 if r0 > 1 else 16, "brick", caps=False, around=True, vary=0)
    if m.near(2):           # stone foot and iron hoops
        m.tube((0, 0, .08), (0, 0, .42), 2.2, 2.14, 26, "plaster", caps=False, around=True, tint=(.66, .63, .58))
        m.tube((0, 0, .42), (0, 0, .46), 2.14, 2.05, 26, "plaster", caps=False, around=True, tint=(.72, .69, .64))
        for z, r in ((2.3, 2.02), (3.6, 1.73), (4.75, 1.18), (5.75, .69)):
            m.tube((0, 0, z - .05), (0, 0, z + .05), r + .035, r + .015, 26 if r > 1 else 16, "iron", caps=False, around=True)
            for a in (-60, 30, 120, 210) if m.near(1) else ():
                d = vec(math.cos(math.radians(a)), math.sin(math.radians(a)), 0)
                with m.at(d * (r + .05) + (0, 0, z), (0, 0, 1), a):
                    m.box((.07, .16, .16), (0, 0, 0), "iron", bevel=.01)
                m.bolt(d * (r + .09) + (0, 0, z), d, .03)
    # rim of the chimney
    m.tube((0, 0, 7.12), (0, 0, TOP - .06), .74, .78, 16, "stone", tint=(.62, .6, .56), around=True)
    m.ring(.42, .7, .1, 16, "brick", "z", z=TOP - .03)
    if m.near(2):
        m.tube((0, 0, TOP - .05), (0, 0, TOP - .04), .46, .46, 12, "ember")
    # glowing stoke holes, in a stone frame
    for a in (-90, -18, 36, 126, 162, 216):
        d = vec(math.cos(math.radians(a)), math.sin(math.radians(a)), 0)
        with m.at(d * 2.06 + (0, 0, .5), (0, 0, 1), a + 90):
            if m.near(2):
                m.box((.34, .04, .34), (0, -.075, .2), "ember", bevel=0, vary=0, along="x")
            if m.near(1):
                m.voussoirs(.17, .28, .13, count=5, thick=.12)
                for s in (-1, 1):
                    m.box((.12, .16, .3), (s * .23, -.05, .13), "stone", tint=(.6, .57, .52), skip="Yz")
                m.box((.6, .2, .08), (0, -.08, -.03), "stone", tint=(.6, .57, .52), skip="Y")
                for x in (-.08, .08):
                    m.box((.025, .025, .34), (x, -.11, .2), "iron", along="z", bevel=0)
        if m.near(1):
            m.soot(d * 2.1 + (0, 0, 1.0), .55, .6)


def doors(m):
    """Two doorways in the south for the goods and the fuel, one in the north."""
    for x, y, turn, back in ((-1.5, -1.98, 0, .17), (1.5, -1.98, 0, .17), (0, 2.24, 180, .17)):
        with m.at((x, y, .1), deg=turn):
            m.arch(1.42 if turn == 0 else 1.7, 2.15, .96, 1.3, .7, back=False)
            for s in (-1, 1):
                m.box((.02, .7, 2.15), (s * (.70 if turn == 0 else .84), .35, 1.075), "masonry", along="y", bevel=0, skip="zyY")
            m.box((1.56 if turn == 0 else 1.84, .82, .12), (0, .37, 2.2), "stone", tint=(.64, .62, .58), bevel=.03)
            m.box((.96, .1, .74), (0, .1, .37), "masonry", along="x", bevel=0, skip="xXzY")
            # the brick wall lies just behind the doorway: fire below, darkness above
            m.box((1.0, .04, .42), (0, back, .98), "ember", bevel=0, vary=0, skip="xXzZY", along="x")
            m.box((1.0, .04, .62), (0, back, 1.5), "rock", bevel=0, vary=0, skip="xXzZY", tint=(.10, .06, .05))
    m.belt_stub(-1.5, -3, -1.83, legs=(-2.75,))
    m.belt_stub(1.5, -3, -1.83, legs=(-2.75,))
    m.belt_stub(0, 2.1, 3, legs=(2.75,))
    # iron door for the lining (tool slot), between the two doorways
    with m.at((0, -2.03, 1.62)):
        m.box((.82, .14, .72), (0, -.02, 0), "bronze", bevel=.012)
        m.box((.66, .06, .56), (0, -.1, 0), "iron", bevel=.01)
        if m.near(1):
            for z in (-.17, .17):
                m.box((.6, .03, .06), (.04, -.14, z), "iron", bevel=.005)
                for i in range(3):
                    m.bolt((-.15 + i * .18, -.155, z), (0, -1, 0), .022)
            m.tube((.37, -.13, -.25), (.37, -.13, .25), .03, sides=8, strip="iron")
            m.beam((-.24, -.14, -.02), (-.24, -.2, -.02), .04, .12, "iron")


def draught(m):
    axle(m, -3, 3, (-2.8, 2.8))
    m.tube((-2.12, 0, 1.5), (-1.9, 0, 1.5), .2, sides=12, strip="iron")
    m.tube((1.9, 0, 1.5), (2.12, 0, 1.5), .2, sides=12, strip="iron")
    # eccentric: a round disc whose middle lies beside the shaft; it starts pointing down
    e, r = STROKE / 2, .36
    with m.part("eccentric", (ROD_X, 0, 1.5), motion="spin", axis="x", turns=1.0):
        m.tube((-.06, 0, -e), (.06, 0, -e), r, sides=20, strip="bronze", around=True)
        if m.near(1):
            m.tube((-.09, 0, 0), (.09, 0, 0), .15, sides=12, strip="iron")
    # frame around the disc, with the rod, drawn at its lowest place
    lid_x, length = -.66, -.66 - ROD_X
    angle = math.degrees(math.asin(STROKE / length))
    low = 1.5 - e
    arm = TOP + .16 - math.sin(math.radians(angle)) * length     # height of the west end of the lever when low
    with m.part("draught_rod", (ROD_X, 0, low), motion="slide", axis="z", turns=1.0, amplitude=STROKE, phase=270.0):
        for s in (-1, 1):
            m.box((.12, 1.36, .1), (0, 0, s * (r + .05)), "oak_dark", along="y")
            m.box((.14, .1, .84), (0, s * .63, 0), "iron", along="z", bevel=.01)
        m.box((.1, .1, arm - low - r - .1), (0, 0, (arm - low + r + .1) / 2), "oak", along="z")
        for z in (r + .22, 2.4, arm - low - .12):
            m.band((.1, .1), (0, 0, z), .08, "z")
        for s in (-1, 1):
            m.box((.02, .1, .3), (s * .055, 0, arm - low - .05), "iron", along="z", bevel=0)
    # guides for the frame and the rod
    for z, reach in ((2.62, 2.0), (4.2, 1.45), (5.6, .68)):
        for s in (-1, 1):
            m.beam((ROD_X - .16, s * .1, z), (-reach + .1, s * .1, z), .07, .12, "oak_dark")
        if m.near(1):
            m.box((.05, .3, .14), (ROD_X - .14, 0, z), "iron", bevel=.006)
            m.beam((ROD_X + .15, 0, z - .06), (-reach + .02 - .25 * (z > 4), 0, z - .75), .09, .1, "oak_dark")
    # lever and lid: hinged at the west rim of the chimney, drawn with the lid open
    m.bearing((lid_x - .02, .24, TOP + .16), "y", .04) if m.near(1) else None
    with m.part("draught_lid", (lid_x, 0, TOP + .16), motion="swing", axis="y", turns=1.0, amplitude=angle, phase=270.0):
        with m.at((0, 0, 0), (0, 1, 0), -angle):
            m.beam((-length - .1, 0, 0), (1.3, 0, 0), .11, .13, "oak")
            m.band((.11, .13), (-length + .12, 0, 0), .08, "x")
            m.band((.11, .13), (-.15, 0, 0), .08, "x")
            m.tube((.66, 0, -.14), (.66, 0, -.08), .62, sides=16, strip="iron")
            m.tube((.66, 0, -.08), (.66, 0, -.05), .56, .4, sides=16, strip="iron")
            m.tube((0, -.16, 0), (0, .16, 0), .04, sides=8, strip="iron")
            m.tube((-length, -.12, 0), (-length, .12, 0), .03, sides=8, strip="iron")


def porch(m):
    """Slate roof over the south side, where goods and fuel go in."""
    y0, eaves, ridge = -1.95, 2.52, 3.42
    for x in (-2.32, 2.32):
        m.box((.2, .2, 2.4), (x, -2.78, 1.3), "oak", along="z", skip="z")
        m.box((.32, .32, .2), (x, -2.78, .2), "stone", tint=(.62, .6, .56), bevel=.03, skip="z")
        m.band((.2, .2), (x, -2.78, .62), .06, "z")
        m.beam((x, -2.94, eaves), (x, -.98, eaves), .16, .18)
        if m.near(2):
            s = 1 if x < 0 else -1
            m.beam((x, -2.78, 1.95), (x + s * .5, -2.78, eaves - .05), .11, .13)
            m.beam((x, y0, eaves), (x, y0, ridge - .1), .13)
            for t in (-1, 1):
                m.beam((x, y0 + t * .88, eaves), (x, y0, ridge - .16), .11, .13)
    m.beam((-2.5, -2.78, eaves + .02), (2.5, -2.78, eaves + .02), .16, .2)
    m.roof(4.9, 2.0, eaves, ridge, "fire", pos=(0, y0, 0))
    # small slate roof over the way out
    if m.near(3):
        for s in (-1, 1):
            m.beam((s * .85, 2.2, 2.5), (s * .85, 2.92, 2.5), .12, .14)
            m.beam((s * .85, 2.86, 2.5), (s * .85, 2.3, 1.9), .1, .1)
        with m.at((0, 2.46, 0)):
            m.roof(1.95, .98, 2.52, 2.95, "fire")


def pipe(m):
    """Copper pipe that takes the tar and fumes to the north side."""
    x, z = -1.5, 2.5
    m.tube((x, 1.1, z), (x, 3, z), .15, sides=12, strip="bronze", caps=True)
    for y in (1.55, 2.3, 2.95):
        if m.near(2):
            m.tube((x, y - .04, z), (x, y + .04, z), .21, sides=12, strip="bronze")
    m.box((.16, .16, 2.2), (x, 2.6, 1.2), "oak_dark", along="z", skip="z")
    m.box((.4, .14, .1), (x, 2.6, 2.29), "oak_dark")


MODELS = {"kiln": (make, "kiln")}
