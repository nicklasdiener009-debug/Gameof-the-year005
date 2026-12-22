"""Railing, 2 m along x, standing on z 0, its middle line at y 0; the handrail lies at 1.05.

All forged: square posts 1 m apart (the row goes on in the next piece) with a collar and a flame, a row of slim pointed
arches between two flat bars. Where two arches stand side by side a collar binds their legs.
"""
from parts.shared import *

LOW, HIGH, TOP = .100, .935, 1.050
SPRING = .765


def post(x):
    timber("iron_forged", (x, 0, .008), (x, 0, TOP - .012), .022, .022, .0035, .16, edge=.0015)
    # Foot: a square plate drawn out to four points, each nailed.
    ring = []
    for i in range(4):
        a = pi / 4 + pi / 2 * i
        ring += [(q * math.cos(a + d), q * math.sin(a + d)) for d, q in ((-.30, .036), (0, .066), (.30, .036))]
    plate("iron_forged", ring, .008, (x, 0, .004), edge=.0015, rounds=1)
    for i in range(4):
        a = pi / 4 + pi / 2 * i
        nail((x + .044 * math.cos(a), .044 * math.sin(a), .008), (0, 0, 1), .011)
    for z, h in ((.030, .044), (.52, .030)):
        box("iron_forged", (.034, .034, h), (x, 0, z + (0 if h < .04 else 0)), edge=.005, rounds=1)
    for z in (LOW, HIGH):                # collars where the flat bars pass
        box("iron_forged", (.032, .032, .034), (x, 0, z), edge=.004, rounds=1)
    lathe("iron_forged", [(.0135, 0), (.0135, .006), (.007, .012), (.0135, .030), (.0125, .046), (.005, .080), (0, .098)], (x, 0, TOP - .001), turned(0, 0, pi / 4), sides=8)


def make():
    ends = (-1.0, 1.0)
    for x in (-.5, .5):
        post(x)
    for z in (LOW, HIGH):
        timber("iron_forged", (ends[0], 0, z), (ends[1], 0, z), .012, .022, 0, edge=.002)
    # Handrail: flat, its two edges rolled down.
    half = [(0, .006), (.013, .006), (.0175, .003), (.0185, -.002), (.0165, -.0065), (.0125, -.007), (.0115, -.003), (0, -.003)]
    section = flat([(p, z) for p, z in half] + [(-p, z) for p, z in half[-2:0:-1]])
    plate("iron_forged", section, 2.0, (0, 0, TOP - .006), SIDE, edge=0, grain=2)
    n = 16
    each = 2.0 / n
    wire = rect(.007, .012)
    arch = pointed(each - .0085, SPRING, 6, 1.05)
    for i in range(n):
        x = -1 + each * (i + .5)
        near = [min(abs(x + s * each / 2 - p) for p in (-.5, .5)) < .01 for s in (-1, 1)]
        line = [(-each / 2 + .00425, LOW + .011)] + arch + [(each / 2 - .00425, LOW + .011)]
        if near[0] or near[1]:           # beside a post the leg keeps off by the post's half
            s = -1 if near[0] else 1
            line = [(p + (-s * .0085 if p * s > 0 and z <= SPRING + .001 else -s * .0085 * max(0, p * s) / (each / 2)), z) for p, z in line]
        sweep("iron_forged", [(x + p, 0, z) for p, z in line], wire)
        top = max(z for _, z in line)
        rod("iron_forged", (x, 0, top + .002), (x, 0, HIGH - .010), .0045, 6, edge=0)
        lathe("iron_forged", [(.004, 0), (.0095, .008), (.0095, .014), (.004, .022)], (x, 0, top + .004), sides=6)
        if 0 < i and not near[0]:
            for z in (.42, SPRING - .020):
                box("iron_forged", (.022, .018, .020), (x - each / 2, 0, z), edge=.003, rounds=1)
