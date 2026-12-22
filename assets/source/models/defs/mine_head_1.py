"""Timber Mine Head, 7 x 7 m, 9 m high.

Ore comes out of the ground in full view. The drive shaft turns a cog wheel with a huge snail cam on its axle. The
cam lifts a rod, slowly, and lets it fall; the rod is a rack that turns the rope wheel on the crooked headframe.
The rope hauls an iron-bound tub out of the shaft. Two bent rails lean the tub over at the top, so that it pours the
ore into the chute, and a box of stones hangs on the other end of the rope. Below the wheel a fly with four
paddles slows the fall, as in a striking clock.

The other models also use some of the helpers here: mesh_angles, cog, ground, key_cage, axle.
"""
import math

import numpy as np

from kit.shapes import vec

from .shaping_bench import bow, curved, lantern, niche

XW, YR, ZW, RW = -1.5, -1.95, 7.2, 1.5      # rope wheel: middle, height, where the rope lies
ARC, SWING = 3.2, 28.0                      # the rails of the tub: radius, degrees below and above level
LEAN = -8.0                                 # the tub leans back when it is down
YB, Z0 = -1.65, .62                         # middle of the tub when it is down
YP, ZP = YB + ARC * math.cos(math.radians(SWING)), Z0 + ARC * math.sin(math.radians(SWING))   # middle of the arc
RISE = 2 * ARC * math.sin(math.radians(SWING))
RP, LIFT = .4, .4 * RISE / RW               # small wheel on the axle of the rope wheel; way of the rack
TURN = math.degrees(RISE / RW)
YC, ZC, XC, XG = -1.5, 1.4, -1.55, -1.15    # cam: north, height; where the cam and its cog wheel sit
CAM0, ROLL = .30, .11                       # smallest radius of the cam; roller of the rod
FLOOR = .19                                 # boards on which the ore lies in the tub
HOOK = .88                                  # the hook hangs this much above the middle of the tub
STEP = dict(turns=.25, phase=0.)            # one haul in four turns of the shaft


def mesh_angles(alpha, teeth1, teeth2):
    """How far to turn two wheels so that a tooth of the first falls in a gap of the second.
    alpha = direction from the first axle to the second, in degrees."""
    p1, p2 = 360 / teeth1, 360 / teeth2
    return alpha % p1, (alpha + 180 - p2 / 2) % p2


def cog(m, r, teeth, width, turn, spokes=3, hub=.13):
    """A gear on an axle along x, turned so that its teeth meet; a plain wheel from further away."""
    with m.at((0, 0, 0), (1, 0, 0), turn):
        if m.near(1):
            m.gear(r, teeth, width, "x", spokes=spokes, hub=hub)
            return
        m.ring(max(0, r - .16), r + .02, width, 22 if r > .5 else 12, "oak", "x")
        for i in range(2 if r > .5 else 0):
            a = math.pi * i / 2
            e = vec(0, math.cos(a), math.sin(a)) * (r - .1)
            m.beam(-e, e, .1, width * .7, up=(1, 0, 0))


def ground(m, w, d, strip="rock", tint=(.60, .52, .42)):
    """Trodden earth with a kerb of stone blocks."""
    m.box((w - .1, d - .1, .1), (0, 0, .05), strip, tint=tint, skip="z", bevel=.03)
    if m.near(2):
        for s in (-1, 1):
            m.box((w - .04, .26, .16), (0, s * (d / 2 - .15), .08), "masonry", along="x", bevel=.03, skip="z")
            m.box((.26, d - .56, .16), (s * (w / 2 - .15), 0, .08), "masonry", along="y", bevel=.03, skip="z")


def key_cage(m, x, y, foot=1.0):
    """The key part turns in an iron cage on a stone foot; raiders can see it."""
    z = foot + .38
    m.box((.5, .5, foot), (x, y, foot / 2), "masonry", along="x", skip="z", bevel=.02)
    m.box((.56, .56, .08), (x, y, foot + .02), "iron")
    if m.near(2):
        with m.part("key_part", (x, y, z), motion="spin", axis="z", turns=.5):
            m.tube((0, 0, -.28), (0, 0, .3), .03, sides=6, strip="iron")
            m.tube((0, 0, -.13), (0, 0, 0), .08, .17, 10, "bronze")
            m.tube((0, 0, 0), (0, 0, .13), .17, .08, 10, "bronze")
            if m.near(1):
                m.ring(.16, .2, .05, 14, "bronze", "z")
                for i in range(8):
                    with m.at((0, 0, 0), (0, 0, 1), i * 45):
                        m.box((.06, .04, .05), (.215, 0, 0), "bronze", bevel=0)
        for sx in (-1, 1):
            for sy in (-1, 1):
                m.box((.035, .035, .62), (x + sx * .24, y + sy * .24, z), "iron", along="z", bevel=0)
        m.box((.56, .56, .06), (x, y, z + .34), "iron")
        m.tube((x, y, z + .37), (x, y, z + .48), .16, .03, 8, "iron")
    m.point("slot_key_part", (x, y, z), (0, -1, 0))


def axle(m, x0, x1, bearings, foot=.1):
    """The drive shaft from port to port, and its bearings on the ground. """
    with m.part("drive_shaft", (0, 0, 1.5), motion="spin", axis="x", turns=1.0):
        m.tube((x0, 0, 0), (x1, 0, 0), .1, sides=12, strip="oak_dark")
        for x in (x0 + .07, x1 - .07) if m.near(1) else ():
            m.ring(.095, .116, .07, 12, "iron", "x", z=x)
    for x in bearings:
        m.bearing((x, 0, 1.5), "x", .1, foot=foot)


def stroke(t):
    """The heavy stroke of the parts: up until .68 of a turn, falling until .84, then at rest."""
    t %= 1
    if t < .68:
        return (t / .68) ** 2 * (3 - 2 * t / .68)
    return 1 - min(1, (t - .68) / .16) ** 2


def tub_at(s, y, z):
    """Where a point of the tub is when the haul stands at s (0 = down, 1 = up). y, z = from its middle, upright."""
    f = math.radians(-SWING + 2 * SWING * s)
    a = math.radians(LEAN + 2 * SWING * s)
    return (YP - ARC * math.cos(f) + y * math.cos(a) + z * math.sin(a), ZP + ARC * math.sin(f) - y * math.sin(a) + z * math.cos(a))


def in_tub(s, y, z):
    """The other way round."""
    y0, z0 = tub_at(s, 0, 0)
    a = math.radians(LEAN + 2 * SWING * s)
    y, z = y - y0, z - z0
    return y * math.cos(a) - z * math.sin(a), y * math.sin(a) + z * math.cos(a)


def make(m):
    if m.lod == 3:
        for s in (-1, 1):
            m.beam((-XW + s * 1.6 - .1, YR, .2), (-XW - s * .2, YR, 7.6), .4, .5, "oak_dark", skip="xX")
        rim = [vec(-XW + 1.62 * math.cos((i + .5) * math.pi / 4), YR, ZW + 1.62 * math.sin((i + .5) * math.pi / 4)) for i in range(8)]
        for d, pts in ((-.05, rim), (.05, rim[::-1])):
            m.face([p + (0, d, 0) for p in pts], "oak_dark", (0, 0, 1))
        m.box((1.9, 1.9, 1), (0, -1.8, .5), "masonry", skip="z")
        return
    collar(m)
    tub(m)
    rope_wheel(m)
    drive(m)
    counterweight(m)
    headframe(m)
    mirror(m)
    m.paving(-3.46, 3.46, -3.46, 3.46, size=1.3)
    chute(m)
    shed(m)
    m.signal((3.3, -1.12, .1), 3.6, side=-1)
    m.point("slot_tool", (0, -2.9, 1.1), (0, -1, 0))
    m.point("slot_drive", (2.3, .4, 1.6), (0, 1, 0))
    m.point("slot_mount", (3.3, -.6, 1.0), (1, 0, 0))


def mirror(m):
    """Swaps east and west of all that stands so far, so that the tub and the chute lie open to the west."""
    for n in m.nodes:
        n.origin = n.origin * (-1, 1, 1)
        n.faces = [tuple(np.asarray(v)[::-1] * k for v, k in zip(f, ((-1, 1, 1), 1, (-1, 1, 1), 1))) for f in n.faces]
        if n.motion and n.motion["axis"] != "x" and n.motion["motion"] in ("spin", "swing"):
            n.motion["amplitude"] *= -1


def way(m):
    """The ore waits in the dark, rides up in the tub, pours over its lip and slides down to the belt."""
    out = [(0, YB, .12, {"at": 0.})]
    for t in (.05, .17, .28, .39, .50, .60):
        y, z = tub_at(stroke(t), .02 + .1 * stroke(t), FLOOR + .01)
        out.append((0, y, z, {"at": t}))
    out.append((0, *tub_at(1, .46, .46), {"at": .66}))          # over the lip
    n = len(SLIDE)
    for i, (y, z) in enumerate(SLIDE):
        out.append((0, y + (.12 if i == 0 else 0), z + .035 - (.10 if i == 0 else 0), {"at": round(.69 + .22 * i / (n - 1), 3)}))
    m.way([], out)


def collar(m):
    """Stone mouth of the shaft: the ground stays whole, so the depth is a black well inside a high collar."""
    cy, inner, outer, top = -1.8, .72, .98, .92
    for i in range(4):
        with m.at((0, cy, 0), (0, 0, 1), i * 90):
            w = 2 * outer
            m.face([vec(-outer, -outer, .1), vec(outer, -outer, .1), vec(outer - .05, -outer + .05, top - .1), vec(-outer + .05, -outer + .05, top - .1)],
                   "masonry", (1, 0, 0))
            m.face([vec(inner, -inner, .1), vec(-inner, -inner, .1), vec(-inner, -inner, .55), vec(inner, -inner, .55)], "masonry", (1, 0, 0), (.04, .04, .04))
            m.face([vec(inner, -inner, .55), vec(-inner, -inner, .55), vec(-inner, -inner, top), vec(inner, -inner, top)], "planks", (0, 0, 1), (.5, .4, .32))
            n = 3 if m.near(1) else 1
            for k in range(n):          # twelve crooked kerb stones, like the teeth of a wheel
                q = m.rand()
                c = .72 + .24 * q[0]
                lw = (w - .3) / n
                with m.at((-outer - .02 + lw * (k + .5), -(inner + outer) / 2 - .02, top - .02), (q[1] - .5, q[2] - .5, .3), 3 * q[3]):
                    m.box((lw - .025, .36 + .05 * q[4], .2 + .05 * (k == 1)), (0, 0, 0), "stone", along="x", bevel=.035, vary=0,
                          tint=(c, c * .96, c * .9), skip="" if m.near(1) else "z")
            m.stones(2, 1.7, .2, .7, (0, -outer + .035, 0))
            if m.near(2):
                m.box((.16, .16, 1.0), (-outer - .0, -outer - .0, .55), "oak_dark", along="z", skip="z")
                m.band((.16, .16), (-outer, -outer, .82), .07, "z")
    m.face([vec(x * inner, cy + y * inner, .12) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))], "rock", (1, 0, 0), (.012, .012, .014))
    m.soot((0, cy, .1), 1.05, .97)


def tub(m):
    pivot = (0, YP, ZP)

    def b(x, y, z):                 # a point of the tub, as it hangs when it is down
        y, z = tub_at(0, y, z)
        return vec(x, y - YP, z - ZP)
    with m.part("tub", pivot, motion="swing", axis="x", amplitude=-2 * SWING, **STEP):
        o = b(0, 0, 0)
        with m.at(o, (1, 0, 0), -LEAN):
            lo, hi, r0, r1 = -.42, .42, .42, .54
            m.tube((0, 0, lo), (0, 0, hi), r0, r1, 14, "planks", cap="planks", tint=(.85, .74, .62)) if not m.near(2) else None
            if m.near(2):
                m.tube((0, 0, lo), (0, 0, hi), r0, r1, 14, "planks", caps=False, tint=(1.5, 1.2, .95), vary=0)
                m.tube((0, 0, lo + .08), (0, 0, hi), r0 - .05, r1 - .06, 14, "planks", caps=False, inside=True, tint=(.8, .66, .55))
                m.tube((0, 0, lo - .0), (0, 0, lo + .07), r0 - .03, sides=14, strip="iron")
                m.tube((0, 0, FLOOR - .02), (0, 0, FLOOR), r0, sides=14, strip="planks", caps="far", cap="planks", tint=(.6, .5, .42))
                m.ring(r1 - .07, r1 + .035, .09, 14, "iron", "z", z=hi)
            if m.near(1):
                for z in (-.3, .08):
                    r = r0 + (r1 - r0) * (z - lo) / (hi - lo)
                    m.tube((0, 0, z - .05), (0, 0, z + .05), r + .012, r + .026, 14, "iron", caps=False, around=True)
                    for i in range(5):
                        a = i * math.tau / 5 + .22
                        m.bolt(((r + .02) * math.cos(a), (r + .02) * math.sin(a), z), (math.cos(a), math.sin(a), 0), .03)
                for i in range(4):
                    a = i * math.pi / 2 + math.pi / 4
                    m.beam((r0 * math.cos(a), r0 * math.sin(a), lo + .02), ((r1 + .02) * math.cos(a), (r1 + .02) * math.sin(a), hi), .1, .03, "iron",
                           up=(math.cos(a), math.sin(a), 0), bevel=0)
            if m.near(2):           # iron arm with a roller on both sides, and the bow on which the hook runs
                path = [in_tub(i / 6, YR, Z0 + HOOK + RISE * i / 6) for i in range(7)]
                for s in (-1, 1):
                    m.tube((s * .44, 0, 0), (s * .74, 0, 0), .045, sides=6, strip="iron")
                    m.tube((s * .61, 0, 0), (s * .72, 0, 0), .10, sides=12, strip="bronze")
                    m.beam((s * .56, 0, -.02), (s * .07, *path[0]), .05, .09, "iron", up=(0, 1, 0), bevel=0)
                    m.beam((s * .5, -.25, .2), (s * .07, *path[-1]), .05, .09, "iron", up=(0, 1, 0), bevel=0)
                p = path if m.near(1) else path[::3]
                for u, v in zip(p, p[1:]):
                    m.tube((0, *u), (0, *v), .034, sides=6, strip="iron", vary=0)
                for u in (path[0], path[-1]):
                    m.tube((-.1, *u), (.1, *u), .05, sides=6, strip="iron")
    with m.part("rope", (0, YR, Z0 + HOOK), motion="slide", axis="z", amplitude=RISE, **STEP):
        m.tube((0, 0, .3), (0, 0, RISE + .06), .045, sides=7, strip="rope", caps=False, vary=0)
        if m.near(2):
            for i in range(6):          # the ring that runs on the bow
                a, c = (math.pi * (k / 3) for k in (i, i + 1))
                m.tube((.095 * math.cos(a), 0, .04 + .095 * math.sin(a)), (.095 * math.cos(c), 0, .04 + .095 * math.sin(c)), .025, sides=5, strip="iron", caps=False)
            m.tube((0, 0, .12), (0, 0, .34), .035, .06, 8, "iron")
            m.tube((0, 0, .34), (0, 0, .52), .065, .055, 7, "rope")
    m.tube((0, YR, Z0 + HOOK + RISE), (0, YR, ZW), .045, sides=7, strip="rope", caps=False, vary=0)
    # the bent rails
    r = ARC + .185
    for s in (-1, 1):
        n = 9 if m.near(1) else 5 if m.near(2) else 3
        pts = [(s * .665, YP - r * math.cos(f), ZP + r * math.sin(f)) for f in (math.radians(-33 + 69 * i / (n - 1)) for i in range(n))]
        if m.near(1):
            curved(m, pts, .15, .17, side=(1, 0, 0), strip="oak_dark", tint=(1.25, 1.1, 1), vary=.1)
            k = (ARC + .092) / r
            curved(m, [(s * .665, YP + (y - YP) * k, ZP + (z - ZP) * k) for _, y, z in pts], .1, .02, side=(1, 0, 0), strip="iron", vary=0, ends=False)
        else:
            for a, c in zip(pts, pts[1:]):
                m.beam(a, c, .15, .17, "oak_dark", up=(1, 0, 0), bevel=0)


def teeth(m, r, count, width, peg, axis, strip="iron", shift=0):
    """Teeth on a rim: count of them on the pitch circle r, the first one at `shift` degrees."""
    k = "xyz".index(axis)
    a = np.eye(3)[k]
    for i in range(count):
        with m.at((0, 0, 0), a, i * 360 / count + shift):
            size, pos = [0, 0, peg * 1.25], [0, 0, r + .005]
            size[k], size[1 - k] = width, math.tau * r / count * .46
            m.box(size, pos, strip, along="z", bevel=0, taper=.72, skip="z")


def rope_wheel(m):
    big, small = 48, 12
    rt = RW + .08                   # pitch circle of the teeth
    with m.part("rope_wheel", (XW, YR, ZW), motion="swing", axis="y", amplitude=-TURN, **STEP):
        m.tube((0, -.62, 0), (0, .92, 0), .095, sides=10, strip="iron")
        if m.near(2):
            m.tube((0, -.09, 0), (0, .065, 0), RW + .03, sides=28, strip="rope", caps=False, around=True)
            m.ring(RW - .15, RW + .09, .06, 28, "oak_dark", "y", z=.09, joints=True)
        # the toothed ring in front
        if m.near(1):
            m.ring(RW - .17, rt - .05, .15, 36, "oak", "y", z=-.17, joints=True)
            with m.at((0, -.17, 0)):
                teeth(m, rt, big, .11, .10, "y")
        else:
            m.ring(RW - .16, rt + .04, .17, 26 if m.near(2) else 20, "oak", "y", z=-.14)
        for i in range(6 if m.near(1) else 4 if m.near(2) else 2):       # arms, bent like the spokes of a clock wheel
            n = 6 if m.near(1) else 4
            a = i * math.tau / n + .3
            if not m.near(2):
                e = vec(math.cos(a * 1), 0, math.sin(a * 1)) * RW
                m.beam(-e * .95, e * .95, .2, .1, "oak_dark", up=(0, 1, 0))
                continue
            pts = [(rr * math.cos(a + tw), -.1, rr * math.sin(a + tw)) for rr, tw in ((.12, 0), (.5, .10), (.9, .11), (1.2, .06), (1.42, 0))]
            curved(m, pts, .15, [.24, .2, .17, .16, .2], side=(0, 1, 0), strip="oak_dark", tint=(1.2, 1.05, .95))
            if m.near(1):
                e = vec(math.cos(a), 0, math.sin(a))
                m.bolt(e * 1.36 + (0, -.26, 0), (0, -1, 0), .045)
                m.bolt(e * .34 + (0, -.26, 0), (0, -1, 0), .035)
        if m.near(2):
            m.tube((0, -.30, 0), (0, .1, 0), .27, sides=12, strip="oak")
            m.tube((0, -.33, 0), (0, -.30, 0), .20, sides=12, strip="bronze")
            m.tube((0, .32, 0), (0, .58, 0), RP - .06, sides=12, strip="iron")
        if m.near(1):
            with m.at((0, YC - YR, 0)):         # small wheel that meets the rack
                teeth(m, RP - .02, 12, .2, .08, "y")
        elif m.near(2):
            m.tube((0, .35, 0), (0, .55, 0), RP, sides=12, strip="iron")
    # the fly that slows the fall
    if m.near(2):
        rs = rt * small / big
        with m.part("fly", (XW, YR - .17, ZW - rt - rs), motion="swing", axis="y", amplitude=TURN * big / small, **STEP):
            m.tube((0, -.72, 0), (0, .75, 0), .05, sides=8, strip="iron")
            m.tube((0, -.07, 0), (0, .07, 0), rs - .05, sides=12, strip="iron")
            if m.near(1):
                teeth(m, rs - .02, 12, .13, .09, "y", shift=15)
            for i in range(4):
                with m.at((0, -.60, 0), (0, 1, 0), i * 90 + 20):
                    m.beam((0, 0, 0), (0, 0, .6), .05, .06, "oak_dark", bevel=0)
                    with m.at((0, 0, .44), (0, 0, 1), 28):
                        m.box((.30, .03, .34), (0, 0, 0), "planks", along="z", bevel=0, tint=(.9, .7, .5), taper=1)
                        if m.near(1):
                            m.box((.32, .045, .04), (0, 0, .13), "iron", bevel=0)
            m.tube((0, -.69, 0), (0, -.55, 0), .10, sides=8, strip="bronze")


def cam_curve(n):
    """Outline of the snail cam, so that a roller above it follows the heavy stroke exactly."""
    t = np.arange(1440) / 1440
    d = CAM0 + ROLL + LIFT * np.array([stroke(v) for v in t])
    a = math.pi / 2 + math.tau * t
    py, pz = d * np.cos(a), d * np.sin(a)
    out = []
    for i in range(n):
        f = math.pi / 2 + math.tau * i / n
        along, off = py * math.cos(f) + pz * math.sin(f), py * math.sin(f) - pz * math.cos(f)
        ok = (np.abs(off) < ROLL) & (along > 0)
        out.append((f, float(np.min(along[ok] - np.sqrt(ROLL ** 2 - off[ok] ** 2)))))
    return out


def drive(m):
    small, big = 12, 48
    d = math.hypot(YC, ZC - 1.5)
    a1, a2 = mesh_angles(math.degrees(math.atan2(ZC - 1.5, YC)), small, big)
    axle(m, -3.5, 3.5, (-3.0, 3.1) if m.near(2) else ())
    if m.near(2):
        with m.part("pinion", (XG, 0, 1.5), motion="spin", axis="x", turns=1.0):
            with m.at((0, 0, 0), (1, 0, 0), a1):
                r = d * small / (small + big)
                m.tube((-.09, 0, 0), (.09, 0, 0), r - .045, sides=12, strip="iron")
                for i in range(small if m.near(1) else 0):
                    with m.at((0, 0, 0), (1, 0, 0), i * 30):
                        m.box((.17, .1, .06), (0, r - .0, 0), "iron", bevel=0, along="x", skip="y")
    with m.part("cam", (XC, YC, ZC), motion="spin", axis="x", turns=-.25):
        with m.at((XG - XC, 0, 0), (1, 0, 0), a2):
            if m.near(1):
                r = d * big / (small + big)
                m.ring(r - .2, r - .045, .15, 36, "oak", "x", joints=True)
                teeth(m, r, big, .1, .08, "x", "oak_dark", 90)
                for i in range(3):
                    with m.at((0, 0, 0), (1, 0, 0), 60 * i):
                        m.box((.11, 2 * r - .3, .17), (0, 0, 0), "oak_dark", along="y", bevel=0, skip="yY")
            else:
                m.ring(.98, d * .8 + .03, .14, 20, "oak", "x")
                for i in range(2):
                    with m.at((0, 0, 0), (1, 0, 0), 90 * i + 40):
                        m.box((.1, 2.1, .14), (0, 0, 0), "oak_dark", along="y", bevel=0)
        m.tube((-.46, 0, 0), (.58, 0, 0), .09, sides=10, strip="iron")
        n = 29 if m.near(1) else 15 if m.near(2) else 6
        c = cam_curve(n)
        q = m.rand()
        for (f, r), (g, s) in zip(c, c[1:] + c[:1]):
            if g < f:
                g += math.tau
            for x, sg in ((-.085, -1), (.085, 1)):
                def pt(ang, rad):
                    return vec(x, rad * math.cos(ang), rad * math.sin(ang))
                for lo, hi, strip, up in ((0, .11, "oak", 0), (.11, 0, "iron", .012)) if m.near(1) else ((0, 0, "oak", 0),):
                    inner = (r - lo if strip == "iron" else 0, s - lo if strip == "iron" else 0)
                    outer = (r - (hi if strip == "oak" and lo == 0 else 0), s - (hi if strip == "oak" and lo == 0 else 0))
                    p = [pt(f, inner[0]), pt(f, outer[0]), pt(g, outer[1]), pt(g, inner[1])] if inner[0] else [vec(x, 0, 0), pt(f, outer[0]), pt(g, outer[1])]
                    p = [v + (sg * up, 0, 0) for v in p]
                    m.face(p if sg > 0 else p[::-1], strip, (0, 1, 0), (1.0, .92, .82) if strip == "oak" else (1, 1, 1), shift=(q[4], q[5]))
            w = .097
            a, b = (vec(0, rr * math.cos(t), rr * math.sin(t)) for t, rr in ((f, r), (g, s)))
            m.face([a + (-w, 0, 0), b + (-w, 0, 0), b + (w, 0, 0), a + (w, 0, 0)][::-1], "iron", b - a, shift=(q[6] + f, q[7]))
        if m.near(1):
            for i in range(6):
                f, r = c[i * 5 + 3]
                m.bolt((-.1, (r - .055) * math.cos(f), (r - .055) * math.sin(f)), (-1, 0, 0), .032)
        if m.near(2):
            m.tube((-.16, 0, 0), (.13, 0, 0), .19, sides=12, strip="oak_dark")
            m.tube((-.19, 0, 0), (-.16, 0, 0), .15, sides=12, strip="bronze")
    m.bearing((XC - .33, YC, ZC), "x", .09, foot=.1)
    # the rod: roller, straight bar, a cranked piece, and the rack
    xr = XW + RP
    foot = ZC + CAM0 + ROLL
    zk = 4.02
    pitch = math.tau * RP / 12
    with m.part("rack", (XC, YC, foot), motion="slide", axis="z", amplitude=LIFT, **STEP):
        if m.near(2):
            m.tube((-.10, 0, 0), (.10, 0, 0), ROLL, sides=12, strip="bronze")
            m.tube((-.17, 0, 0), (.17, 0, 0), .04, sides=6, strip="iron")
            for s in (-1, 1):
                m.box((.035, .15, .42), (s * .13, 0, .12), "iron", along="z", bevel=0)
        m.box((.2, .19, zk - foot - .16), (0, 0, (zk - foot + .3) / 2), "oak", along="z", tint=(1, .93, .84))
        m.beam((-.14, 0, zk - foot), (xr - XC + .14, 0, zk - foot), .19, .22, "oak_dark", up=(0, 0, 1))
        m.band((.19, .22), (.02, 0, zk - foot), .08, "x")
        x, top = xr - XC + .115, ZW + .2 - foot
        m.box((.13, .15, top - zk + foot), (x, 0, (top + zk - foot) / 2), "oak", along="z", tint=(1, .93, .84), bevel=.015)
        if m.near(1):
            m.box((.03, .12, LIFT + .5), (x - .07, 0, ZW - foot - LIFT / 2), "iron", bevel=0)
            for k in range(-5, 2):
                m.box((.1, .13, .085), (x - .125, 0, ZW - foot + pitch * (k - .5)), "iron", bevel=0, skip="X")
            m.beam((-.02, 0, zk - foot - .62), (xr - XC + .1, 0, zk - foot - .1), .1, .1, "oak_dark", bevel=0)


def counterweight(m):
    x, top = XW - RW, Z0 + HOOK + RISE
    with m.part("counterweight", (x, YR, top), motion="slide", axis="z", amplitude=-RISE, **STEP):
        m.tube((0, 0, 0), (0, 0, RISE + .06), .045, sides=7, strip="rope", caps=False, vary=0)
        if m.near(2):
            m.tube((0, 0, -.16), (0, 0, .06), .05, .05, 8, "iron")
            m.tube((0, 0, .06), (0, 0, .24), .065, .055, 7, "rope")
            for s in (-1, 1):
                m.beam((0, s * .02, -.1), (0, s * .25, -.42), .05, .05, "iron", bevel=0)
                m.box((.07, .05, .92), (0, s * .27, -.84), "iron", along="z", bevel=0)
        for i in range(3 if m.near(1) else 1):          # three blocks of stone in an iron stirrup
            n = 3 if m.near(1) else 1
            h = .75 / n
            c = .8 - .1 * (i % 2)
            m.box((.46 - .03 * (i % 2), .48, h - .01), (.01 * (i - 1), 0, -1.27 + h * (i + .5)), "stone", along="x", bevel=.035, tint=(c, c * .96, c * .9), vary=0)
        if m.near(2):
            m.box((.5, .6, .06), (0, 0, -1.29), "iron", bevel=0)
    m.tube((x, YR, top), (x, YR, ZW), .045, sides=7, strip="rope", caps=False, vary=0)


# one leg stands close to the shaft, so that the tub lies open to the south-west
FEET = ((-3.12, -3.12), (1.22, -3.15), (-3.05, .85), (2.95, 1.45))     # east and west (before mirror), front and back
HEAD = (-2.47, -1.17)                       # how far north the two sheers stand at the wheel


def leg(k, z):
    """A point of one of the four crooked legs: 0 front west, 1 front east, 2 back west, 3 back east."""
    x, y = FEET[k]
    f = (z - .3) / (ZW - .3)
    s = -1 if k % 2 == 0 else 1
    bend = math.sin(math.pi * min(1, max(0, f)))
    return vec(x + (XW - s * .02 - x) * f + s * bend * (.22 if s < 0 else .10), y + (HEAD[k // 2] - y) * f, z)


def headframe(m):
    for k in range(4):
        end = 8.25 if k in (0, 3) else 7.95
        zs = (.25, 1.6, 3.0, 4.5, 6.0, ZW, end) if m.near(1) else (.25, 2.8, end) if m.near(2) else (.25, end)
        w = [v * (.82 if k == 1 else 1) for v in (.36, .33, .3, .28, .26, .25, .21)] if m.near(1) else [.36, .32, .28, .25, .21]
        p = [leg(k, z) + (0, .13 * (1 if k % 2 else -1) * max(0, (z - 5) / 2.2) * (-1 if k > 1 else 1) * .5, 0) for z in zs]
        if m.near(1):
            curved(m, p, .26, w, side=(0, 1, 0), strip="oak_dark", tint=(1.05, .98, .92) if k in (1, 2) else (.86, .80, .75))
        else:
            for a, b in zip(p, p[1:]):
                m.beam(a, b, .24, .28, "oak_dark", up=(0, 1, 0), bevel=0, skip="xX")
        f = leg(k, .2)
        m.box((.58, .56, .34), (f[0], f[1], .24), "stone", tint=(.8, .77, .7), bevel=.045, skip="z", taper=.84)
        if m.near(1):
            for z in (.62, 2.55, 5.4):
                strap(m, k, z)
    for i, y in enumerate(HEAD):            # rope around the crossing, and the bearing on it
        if m.near(1):
            for j in range(4):
                m.box((.42 - .02 * j, .60, .06), (XW, y, ZW - .42 + j * .058), "rope", along="x", bevel=0)
        if m.near(2):
            m.box((.36, .28, .34), (XW, y, ZW), "iron", bevel=.03, vary=0)
            m.tube((XW, y - .17, ZW), (XW, y + .17, ZW), .14, sides=12, strip="bronze")
    # beams between the legs
    for z, both in ((3.25, False), (5.05, True)):
        o = vec(-.3, 0, 0)
        for k in (0, 2) if both else ():
            m.beam(leg(k, z) + o, leg(k + 1, z) - o, .2, .24, "oak")
        for k, j in ((0, 2),) + (((1, 3),) if both else ()):
            m.beam(leg(k, z - .2) + (0, -.25, 0), leg(j, z - .2) + (0, .25, 0), .17, .2, "oak_dark")
        for k in (0, 1) if m.near(1) and both else ():
            p = leg(k, z)
            m.bolt(p + (0, -.15, .04), (0, -1, 0), .045)
    if m.near(2):                           # struts bent to a pointed arch between the front legs
        z0, z1 = 3.4, 4.95
        for s, k in ((1, 0), (-1, 1)):
            a, mid = leg(k, z0) + (s * .1, 0, 0), leg(0, z1) * .5 + leg(1, z1) * .5
            c = vec(mid[0] - s * .02, a[1] + (leg(0, z1) - leg(0, z0))[1], z1)
            curved(m, bow(a, c, (-s * .16, 0, .2)), .13, .17, side=(0, 1, 0), strip="oak_dark", tint=(1.15, 1, .9))
    # bearing beams of the fly, and the guides of the rod
    zf = ZW - (RW + .08) * 1.25
    if m.near(2):
        for y in (YR - .17 - .42, YR + .42):
            m.box((.22, .2, .2), (XW, y, zf), "bronze" if m.near(1) else "iron", bevel=.02)
        fy = leg(0, 5.05)[1]
        m.box((.2, .22, .22), (XW, fy + .06, 5.17), "oak_dark", bevel=0)
        ya, yb = leg(0, 5.05)[1], leg(2, 5.05)[1]
        m.box((.16, yb - ya + .2, .18), (XW, (ya + yb) / 2, zf - .2), "oak_dark", along="y")
        xr = XW + RP + .115
        for s in (-1, 1):
            m.box((.11, yb - ya + .2, .17), (xr + s * .135, (ya + yb) / 2, 5.13), "oak", along="y")
            if m.near(1):
                m.box((.17, .1, .19), (xr, YC + s * .14, 5.13), "oak_dark", bevel=0, skip="xX")
        # lower guide: two arms from the beam on the outside
        for s in (-1, 1):
            m.box((1.3, .11, .17), (XC - .5, YC + s * .175, 3.27), "oak", along="x", bevel=0)
            if m.near(1):
                m.box((.1, .25, .19), (XC + s * .17, YC, 3.27), "oak_dark", bevel=0, skip="yY")
    lantern(m, -2.05, -3.1, 4.9)


def strap(m, k, z):
    """Iron strap around a leg."""
    a, b = leg(k, z), leg(k, z + .1)
    w = .36 - (z / 7) * .1
    m.beam(a, b, w + .02, .285, "iron", up=(0, 1, 0), bevel=0)


POST = -.70
SLIDE = [(-1.02, 3.36), (-.45, 2.84), (.2, 2.22), (.85, 1.62), (1.3, 1.24), (1.72, 1.03)]


def chute(m):
    w = .62
    p = SLIDE
    if not m.near(1):
        p = [SLIDE[0], SLIDE[3], SLIDE[5]]
    for (y0, z0), (y1, z1) in zip(p, p[1:]):
        a, b = vec(0, y0, z0 - .035), vec(0, y1, z1 - .035)
        m.beam(a, b, w + .1, .07, "oak", bevel=0, vary=.1)
        for s in (-1, 1) if m.near(2) else ():
            m.beam(a + (s * (w / 2 + .05), 0, .03), b + (s * (w / 2 + .05), 0, .03), .08, .2, "oak", bevel=.012)
    if m.near(1):
        for i in range(1, len(p) - 1):          # iron ribs and wear plates
            y, z = p[i]
            d = vec(0, p[i + 1][0] - p[i - 1][0], p[i + 1][1] - p[i - 1][1])
            d /= np.linalg.norm(d)
            u = vec(0, -d[2], d[1])
            c = vec(0, y, z)
            for s in (-1, 1):
                m.beam(c + s * vec(w / 2 + .10, 0, 0) - u * .1, c + s * vec(w / 2 + .10, 0, 0) + u * .16, .09, .025, "iron", up=(1, 0, 0), bevel=0)
            m.beam(c - u * .08 - vec(w / 2 + .11, 0, 0), c - u * .08 + vec(w / 2 + .11, 0, 0), .09, .03, "iron", up=u, bevel=0)
        with m.at((0, SLIDE[0][0] + .04, SLIDE[0][1] - .03), (1, 0, 0), -42):
            m.box((w + .14, .22, .03), (0, 0, .03), "iron", bevel=0)
    # posts of the head of the chute reach up to the bent rails, and a trestle stands behind the shaft
    top = 4.02
    r = ARC + .185
    f = math.radians(35)
    for s in (-1, 1):
        m.box((.18, .18, top), (s * .72, POST, .1 + top / 2 - .05), "oak", along="z", skip="z", tint=(.95, .85, .76))
        if m.near(2):
            m.beam((s * .69, POST + .12, top - .04), (s * .69, YP - r * math.cos(f) - .12, ZP + r * math.sin(f) - .02), .15, .17, "oak_dark")
            m.box((.4, .4, .18), (s * .72, POST, .16), "stone", bevel=.03, skip="z", tint=(.8, .77, .7)) 
            m.beam((s * .74, .95, .1), (s * .46, .95, 1.62), .14, .16, "oak_dark", up=(0, 1, 0))
        m.band((.18, .18), (s * .72, POST, 2.2), .07, "z")
        m.bolt((s * .82, POST, 3.05), (s, 0, 0), .04)
    if m.near(2):
        m.beam((-.8, POST, 2.86), (.8, POST, 2.86), .13, .15, "oak_dark")
        m.beam((-.62, .95, 1.36), (.62, .95, 1.36), .12, .13, "oak_dark")
    m.belt_stub(0, 1.52, 3.5, legs=(1.75, 3.1))
    way(m)


def shed(m):
    """Straw roof over the heap of dead rock and the timber, open on all sides; the key turns in front of it."""
    x0, x1, y0, y1 = 1.5, 3.1, 1.45, 3.0
    mid = (y0 + y1) / 2
    for x in (x0, x1):
        for y in (y0, y1):
            m.box((.17, .17, 1.95), (x, y, 1.05), "oak", along="z", skip="z")
            if m.near(1):
                m.beam((x, y, 1.5), (x, y + (.45 if y < mid else -.45), 1.98), .09, .1, "oak_dark", bevel=0)
        if m.near(2):
            m.beam((x, y0 - .22, 2.02), (x, y1 + .22, 2.02), .15, .17, "oak_dark")
            for s in (-1, 1):
                m.beam((x, mid + s * .85, 2.05), (x, mid, 3.02), .09, .12, "oak_dark", bevel=0)
    m.roof(2.05, 2.16, 1.98, 3.0, "dig", course=.52, thick=.09, pos=((x0 + x1) / 2 - .02, mid, 0))
    for i in range(3 if m.near(1) else 0):
        q = m.rand()
        m.lump(.38 + .22 * q[0], (1.8 + 1.0 * q[1], 1.8 + .9 * q[2], .27 + .2 * (i % 3 == 0)), "rock", tint=(.62, .44, .36))
    if m.near(1):
        niche(m, -2.95, -1.35, kind="dig")
    elif m.near(2):
        m.box((.7, .7, 1.0), (-2.95, -1.35, .6), "masonry", skip="zZ")
        m.box((.9, .9, .95), (-2.95, -1.35, 1.55), "thatch", taper=.1, skip="z")
    for i, (y, z) in enumerate(((2.04, .24), (2.36, .24), (2.2, .50)) if m.near(1) else ()):
        m.tube((-2.85 + .05 * i, y, z), (-1.45 + .06 * i, y + .02, z), .15, .14, 8, "oak")         # props for the galleries


MODELS = {"mine_head_1": (make, "mine_head_1")}
