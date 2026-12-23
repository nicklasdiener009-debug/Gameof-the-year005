"""The block under a tool that strikes or presses: an oak stump in iron hoops, on it a forked anvil. The fork lets the
chain with its dogs through; the steel ways of the bed lie on its two horns."""
from hearth import drive
from parts.shared import *
from hearth.drive import box, nail, plate, wedge

LOW, SPLIT, TOP = .110, .500, .986


def make(surface="iron_cast"):
    drive.stopped("oak_dark", .380, .330, LOW + .002, SPLIT, .030, .07)
    for z in (LOW + .050, SPLIT - .045):
        drive.band(.380, .330, .034, (0, 0, z), .007)
    half = [(.215, SPLIT), (.215, SPLIT + .028), (.170, SPLIT + .050), (.142, SPLIT + .100), (.142, SPLIT + .240), (.165, SPLIT + .330), (.236, TOP - .070), (.246, TOP - .055), (.246, TOP),
            (.036, TOP), (.036, .690), (.030, .672), (.018, .662)]
    plate(surface, half + [(-x, z) for x, z in half[::-1]], .210, turn=FRONT, edge=.006)
    for s in (-1, 1):
        for t in (-1, 1):
            drive.bolt((t * .188, s * .072, SPLIT + .040), towards((t * .45, 0, 1)), .022)
        # a wedge through the foot holds it on the stump
        box("iron_forged", (.050, .012, .140), (0, s * .172, SPLIT - .010), edge=.002)
        nail((0, s * .178, SPLIT - .055), towards((0, s, 0)), .016)
        wedge((0, s * .180, SPLIT + .034), (1, 0, 0), (0, s, 0), .110, .022, .010)
