"""The stand under a pipe that runs along y at height 2.5: stone foot, oak post, a carved head with two braces and a forged
cradle in which the pipe lies."""
from parts.shared import *

HIGH, REST = 2.5, .2015                 # the pipe's middle; its radius with a little room
HEAD = HIGH - REST - .009               # top of the beam


def make():
    pad = [[(q * .5 * w, r * .5 * w, z) for q, r in ((-1, -1), (1, -1), (1, 1), (-1, 1))] for z, w in ((0, .34), (.085, .34), (.112, .27))]
    finish(raw([p for r in pad for p in r], [(0, 3, 2, 1), (8, 9, 10, 11)] + [(i * 4 + q, i * 4 + (q + 1) % 4, i * 4 + 4 + (q + 1) % 4, i * 4 + 4 + q) for i in range(2) for q in range(4)]), "stone_cut", None, .006, rounds=1, sharp=20)
    beam_ = HEAD - .085
    timber("oak", (0, 0, .110), (0, 0, beam_), .115, .115, .016, .16)
    shoe(0, 0, .115, .115, .112, .12)
    timber("oak", (-.27, 0, HEAD - .0425), (.27, 0, HEAD - .0425), .105, .085, .011, .05)
    for s in (-1, 1):                   # two braces make a pointed arch upside down: they carry the head
        line, back = [], []
        for i in range(11):
            t = i / 10
            line.append((s * (.0575 + .180 * t ** 1.9), beam_ - .33 * (1 - t)))
            back.append((s * (.0575 + .055 * min(1, t * 3) + .125 * t ** 1.9), beam_ - .33 * (1 - t) - .012 * (1 - t)))
        shape = flat([(s * .0575, beam_), (s * .0575, beam_ - .33)] + back[1:-1] + [(s * .232, beam_ - .012), (s * .232, beam_)])
        plate("oak", shape if s > 0 else shape[::-1], .056, turn=FRONT, edge=.005, rounds=1)
        for t in (-1, 1):
            peg((s * .080, t * .028, beam_ - .20), (0, t, 0), .008, .004)
    band = [(-.0600, -.0600), (.0600, -.0600), (.0600, .0600), (-.0600, .0600)]
    plate("iron_forged", band, .036, (0, 0, beam_ - .37), holes=[[(x * .945, y * .945) for x, y in band]], edge=.0015, rounds=1)
    # The cradle: one flat bar, bent round under the pipe, its ends rolled outwards.
    arc = [(REST * math.cos(a), REST * math.sin(a)) for a in (pi + pi * i / 24 for i in range(25))]
    ends = [(-REST - .030, .044), (-REST - .020, .056), (-REST - .006, .050), (-REST, .030)]
    path = ends + arc + [(-x, z) for x, z in ends[::-1]]
    sweep("iron_forged", [(x, 0, HIGH + z - .0035) for x, z in path], rect(.052, .007), edge=.0015)
    for s in (-1, 1):                   # stays from the beam to its sides
        sweep("iron_forged", [(s * .245, 0, HEAD), (s * .243, 0, HEAD + .050), (s * .228, 0, HEAD + .105), (s * (REST + .004), 0, HIGH - .058)], rect(.030, .012), edge=.002)
        plate("iron_forged", [(-.030, -.034), (.022, -.034), (.022, .034), (-.030, .034)], .007, (s * .240, 0, HEAD + .0035), edge=.0015, rounds=1)
        for t in (-1, 1):
            nail((s * .236, t * .024, HEAD + .007), (0, 0, 1), .012)
