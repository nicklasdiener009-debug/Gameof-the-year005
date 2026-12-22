"""Railing, 4 m along x, standing on z 0, its middle line at y 0, 1.05 m high.

Turned iron posts 1 m apart (the row goes on in the next piece), thin rods that end in pointed arches, an oak handrail
on a flat iron.
"""
from parts.shared import *

LOW, HIGH, TOP = .110, .960, 1.050


def make():
    posts = (-1.5, -.5, .5, 1.5)
    for x in posts:
        turned_post("iron_cast", HIGH - .004, .0145, (x, 0, .008), foot=2.2)
        plate("iron_forged", [(.052 * math.cos(t), .052 * math.sin(t)) for t in (2 * pi * i / 32 for i in range(32))], .008, (x, 0, .004), edge=.0015)
        for i in range(4):
            t = pi / 4 + pi / 2 * i
            bolt((x + .042 * math.cos(t), .042 * math.sin(t), .008), size=.0105)
        lathe("iron_cast", [(.0145, -.017), (.021, -.013), (.022, 0), (.021, .013), (.0145, .017)], (x, 0, LOW), sides=20)
    # Lower rail and the flat iron under the handrail.
    box("iron_forged", (3.996, .010, .016), (0, 0, LOW), edge=.002, grain=0)
    box("iron_forged", (3.996, .034, .006), (0, 0, HIGH + .007), edge=.0015, grain=0)
    # Handrail: a moulded section, made of two lengths with a slanting joint over a post.
    z = HIGH + .010
    half = [(.018, 0), (.0215, .004), (.0215, .012), (.028, .019), (.033, .029), (.033, .041), (.029, .053), (.021, .062), (.010, .0665)]
    section = half + [(0, .0675)] + [(-x, y) for x, y in half[::-1]]
    for a, b in ((-1.998, .4985), (.5015, 1.998)):
        finer(plate("oak", section, b - a, ((a + b) / 2, 0, z), SIDE, edge=.0012, grain=2), 2.2)
    for s in (-1, 1):                    # iron sleeves at the ends, two of them make the joint to the next piece
        plate("iron_forged", outward(section + section[:1], -.002)[:-1], .036, (s * 1.9815, 0, z), SIDE, edge=.001, rounds=1)
        for t in (-1, 1):
            rivet((s * 1.9815, t * .0348, z + .035), towards((0, t, 0)), .0055)
    for i in range(16):
        x = -2 + (i + .5) * .25
        if min(abs(x - p) for p in posts) > .05:
            lathe("steel", [(.007, 0), (.0065, .0012), (0, .0014)], (x, 0, HIGH + .004), towards((0, 0, -1)), sides=12)
    # Rods: eight fields in a metre; each pair ends in a pointed arch, a ring sits in the gap above.
    each, spring = .125, .765
    wire = .0062
    for i in range(32):
        x = -2 + each * (i + .5)
        rod("iron_forged", (x, 0, LOW + .004), (x, 0, spring), wire, 12, edge=0)
        for z_, s in ((LOW + .008, 1), (spring - .010, 0)):
            lathe("iron_forged", [(wire, 0), (wire * 1.7, .002), (wire * 1.7, .007), (wire, .010)], (x, 0, z_), sides=12)
        lathe("iron_forged", [(wire, -.045), (wire * 1.35, -.041), (wire * 1.35, -.035), (wire * 1.05, -.030), (wire * 1.9, -.012), (wire * 2.15, 0), (wire * 1.9, .012), (wire * 1.05, .030), (wire * 1.35, .035), (wire * 1.35, .041), (wire, .045)],
              (x, 0, .455), sides=14)
        lathe("iron_forged", [(.0085, 0), (.0085, .003), (.004, .006), (0, .0065)], (x, 0, LOW - .008), towards((0, 0, -1)), sides=12)
    arch = pointed(each, spring, 9, 1.05)
    top = max(q for _, q in arch)
    for i in range(32):
        x = -2 + each * i
        line = arch
        if i == 0:
            continue
        if min(abs(x - p) for p in posts) < .01:
            continue
        sweep("iron_forged", [(x + p, 0, q) for p, q in line], wire * .92, edge=0, round_=1)
        lathe("iron_forged", [(wire * .9, 0), (wire * 1.5, .003), (wire, .008), (wire * .9, HIGH + .004 - top)], (x, 0, top), sides=10)
