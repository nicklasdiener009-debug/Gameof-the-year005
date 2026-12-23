"""Pieces of a team's own defences: the Battlement, a chest-high wall with two gaps to shoot through, and the two
traps that lie on the ground, the Spike Bed and the Snare. Their solid parts are those of content/source/build.py."""
import math

WALL, LOW, TOP, GAP = .4, 1.1, 1.8, .5     # thickness, breast wall, merlons, width of a gap
MERLON = (4 - 2 * GAP) / 3


def battlement(m):
    merlons = (-2 + MERLON / 2, 0, 2 - MERLON / 2)
    if m.lod >= 2:
        m.box((4, WALL, LOW), (0, 0, LOW / 2), "masonry", skip="z", along="x")
        for x in merlons:
            m.box((MERLON, WALL, TOP - LOW), (x, 0, (LOW + TOP) / 2), "masonry", skip="z", along="x")
        return
    m.box((4, .36, LOW - .1), (0, 0, (LOW - .1) / 2), "masonry", along="x", bevel=.02, skip="z")
    m.box((4, WALL, .1), (0, 0, LOW - .05), "stone", along="x", bevel=.025)                     # the sill under the gaps
    for x in merlons:
        m.box((MERLON, .36, TOP - LOW - .1), (x, 0, (LOW + TOP - .1) / 2), "masonry", along="x", bevel=.02, skip="z")
        m.box((MERLON, WALL, .1), (x, 0, TOP - .05), "stone", along="x", bevel=.03)             # capstone


def spikes(m):
    if m.lod == 3:
        m.box((1.9, 1.9, .02), (0, 0, .01), "oak_dark", skip="z")
        return
    for x in (-.64, 0, .64):                  # three boards, a little apart
        m.box((.58, 1.92, .03), (x, 0, .015), "planks", along="y", bevel=.008, skip="z", tint=(.75, .7, .62))
    step = 1 if m.near(1) else 2
    for i in range(0, 7, step):
        for j in range(0, 7, step):
            x, y = -.75 + .25 * i + .06 * (j % 2), -.78 + .26 * j
            m.tube((x, y, .03), (x + .012 * ((i + j) % 3 - 1), y, .099), .016, .001, 4, "iron", caps=False)


def snare(m):
    if m.lod >= 2:                            # thin rope would vanish: a flat mark
        m.face([(-.3, -.3, .02), (.3, -.3, .02), (.3, .3, .02), (-.3, .3, .02)], "rope", (1, 0, 0))
        return
    if m.lod == 1:                            # a flat loop with a hole in it
        out, inner = ((.36, 0), (0, .36), (-.36, 0), (0, -.36)), ((.27, 0), (0, .27), (-.27, 0), (0, -.27))
        for i in range(4):
            j = (i + 1) % 4
            m.face([(*out[i], .03), (*out[j], .03), (*inner[j], .03), (*inner[i], .03)], "rope", (1, 0, 0))
        return
    n = 12
    ring = [(.34 * math.cos(2 * math.pi * i / n), .34 * math.sin(2 * math.pi * i / n), .03) for i in range(n)]
    for a, b in zip(ring, ring[1:] + ring[:1]):
        m.tube(a, b, .022, sides=5, strip="rope", caps=False)
    m.tube((.34, 0, .03), (.44, .3, .03), .018, sides=5, strip="rope", caps=False)              # the line to the peg
    m.tube((.44, .3, 0), (.44, .3, .095), .03, .022, 6, "oak_dark")
    m.box((.14, .14, .025), (0, 0, .013), "oak_dark", bevel=.006, skip="z")                     # the trigger board


MODELS = {
    "battlement": (battlement, "battlement"),
    "spike_bed": (spikes, "spike_bed"),
    "snare": (snare, "snare"),
}
