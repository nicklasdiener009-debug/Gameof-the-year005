"""Sizes that the areas of the storehouse share, and small helpers. Metres; x east, y north, z up."""
import kit
from parts.house import *

SPAN, LONG = 5.20, 9.00             # over the outer faces of the frame
EAVES, PITCH = 2.98, 48             # top of the roof boards over the wall
TAN = math.tan(math.radians(PITCH))
RIDGE = EAVES + SPAN / 2 * TAN
UNDER = (BOARD + RAFTER) / math.cos(math.radians(PITCH))    # from there down to the underside of the rafters
FLOOR, FOOT = .12, .35              # flagstones, top of the stone foot
HEAD = 2.60                         # top of the posts, underside of the tie beams
FRAMES = (-4.40, -1.465, 1.465, 4.40)
POST_X, DOOR_X = 2.495, .870        # middles of the corner posts and of the posts of the middle door
LANE = 1.5                          # x of the belts
HALF = 1.365                        # half the clear width of a bay
BAYS = (-2.9325, 0, 2.9325)
SHELVES = (.390, .930)              # tops of the shelves
RACK = (1.93, 2.35)                 # x of the goods, from the aisle to the board

TURN = {"s": 0, "e": pi / 2, "n": pi, "w": -pi / 2}


def side(which):
    """Everything inside is built as if this side looked south: x along it, -y out of it."""
    return placed(turn=turned(0, 0, TURN[which]))


def under(x):
    """Underside of the rafters at this x."""
    return EAVES + (SPAN / 2 - abs(x)) * TAN - UNDER


def sprung(half, drop, band):
    """Half a flat pointed arch of even width: from the post at (0, -drop) to the middle at (half, 0), as an outline."""
    inner = [(x + band, z - band * .35) for x, z in quarter(half - band, drop - band * .35, 12)[0]]
    outer = outward(inner, band)
    outer[0] = (0, -drop)
    ring = flat([(0, -drop), (band, -drop)] + inner + [(half, 0)] + [p for p in outer[::-1] if p[0] > .001 and p[1] < 0])
    ring = ring if area(ring) > 0 else ring[::-1]
    return clipped(ring, [(0, -drop), (half - .0008, -drop), (half - .0008, 0), (0, 0)])


@contextmanager
def on(name):
    """More parts for a moving node that is already there, seen from where it stands."""
    before = dict(kit._state)
    kit._state.update(place=nodes[name][0].copy(), node=name)
    try:
        yield
    finally:
        kit._state.update(place=before["place"], node=before["node"])
