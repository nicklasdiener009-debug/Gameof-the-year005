"""The stand under a drive shaft, which runs along y at height 1.5: stone foot, oak post with two braces, and an open
bearing of oak with bronze shells under a forged strap."""
from parts.shared import *

HIGH, REST = 1.5, .074                  # the shaft's middle; what the bearing leaves free


def make():
    pad = [[(q * .5 * w, r * .5 * d, z) for q, r in ((-1, -1), (1, -1), (1, 1), (-1, 1))] for z, w, d in ((0, .62, .24), (.070, .62, .24), (.092, .58, .20))]
    finish(raw([p for r in pad for p in r], [(0, 3, 2, 1), (8, 9, 10, 11)] + [(i * 4 + q, i * 4 + (q + 1) % 4, i * 4 + 4 + (q + 1) % 4, i * 4 + 4 + q) for i in range(2) for q in range(4)]), "stone_cut", None, .006, rounds=1, sharp=20)
    timber("oak", (-.27, 0, .145), (.27, 0, .145), .12, .11, .012, .05)
    timber("oak", (0, 0, .195), (0, 0, HIGH - .165), .110, .100, .014, .10)
    for s in (-1, 1):                   # braces that make a pointed arch with the post
        outer, inner = [], []
        for i in range(9):
            t = pi / 2 * i / 8
            outer.append((s * (.250 - .200 * math.sin(t) ** 1.0), .195 + .50 * (1 - math.cos(t)) ** .9 + .02))
            inner.append((s * (.250 - .062 - .150 * math.sin(t)), .195 + .42 * (1 - math.cos(t)) ** .9 + .0))
        line = outer + inner[::-1]
        plate("oak", line if s < 0 else line[::-1], .058, turn=FRONT, edge=.004, rounds=1)
    band = [(-.060, -.055), (.060, -.055), (.060, .055), (-.060, .055)]
    for z in (.235, HIGH - .215):
        plate("iron_forged", band, .032, (0, 0, z), holes=[[(x * .925, y * .92) for x, y in band]], edge=.0015, rounds=1)
        for s in (-1, 1):
            nail((0, s * .055, z), (0, s, 0), .014)
    # the head: a hollow for the shells, carved shoulders
    hollow = [(REST * math.cos(a), HIGH + REST * math.sin(a)) for a in (-pi * i / 14 for i in range(15))]
    shoulder = [(.055, HIGH - .170), (.075, HIGH - .160), (.092, HIGH - .130), (.120, HIGH - .118), (.135, HIGH - .100), (.150, HIGH - .070), (.150, HIGH - .004)]
    plate("oak", [(-.055, HIGH - .170)] + shoulder + hollow + [(-x, z) for x, z in shoulder[:0:-1]], .110, turn=FRONT, edge=.004, rounds=1)
    lathe("bronze", [(.0685, -.060), (.0760, -.060), (.0760, .060), (.0685, .060), (.0685, -.060)], (0, 0, HIGH), towards((0, 1, 0)), sides=28)
    # the strap over the shaft, held by two bolts
    arc = lambda r: [(r * math.cos(a), HIGH + r * math.sin(a)) for a in (.10 + (pi - .20) * i / 14 for i in range(15))]
    plate("iron_forged", [(.148, HIGH - .003), (.148, HIGH + .007)] + arc(.0850) + [(-.148, HIGH + .007), (-.148, HIGH - .003)] + arc(.0765)[::-1], .050, turn=FRONT, edge=.0015, rounds=1)
    for s in (-1, 1):
        bolt((s * .122, 0, HIGH + .007), None, .026)
    # a small oil cup on top
    lathe("bronze", [(0, .083), (.009, .083), (.009, .092), (.018, .098), (.021, .108), (.021, .122), (.017, .122), (.016, .108), (0, .106)], (0, 0, HIGH), sides=16)
