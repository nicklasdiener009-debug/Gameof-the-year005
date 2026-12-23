"""Measures that the parts of the hall share.

The twelve-sided hall stands with its middle 2 m north of the middle of the floor, a facet to the south and one to the
north. Facet k looks towards 30 k degrees, the piers stand between the facets."""
from blast_works.thrift import diet, spare
from parts.machine import *

FINE = 1.0
spare(globals(), FINE)
# near twins drawn as one surface
SAME = {"oak_dark": "oak", "steel": "iron_forged", "leather": "iron_forged", "iron_cast": "iron_forged", "lead": "iron_forged",
        "copper": "bronze", "brass": "bronze", "heart": "glass_red", "fire": "glass_red", "liquid": "glass_red"}


def light():
    """Less where it is not seen; a building of 38 m needs no points for shade every 9 cm. Call last in make()."""
    diet(SAME, small=.6, thin=.01, grid=2.5)

CY = 2.0                                    # middle of the hall, north
R = 11.0                                    # the piers' circle
A = R * math.cos(pi / 12)                   # middle of a facet from the middle
SIDE_ = 2 * R * math.sin(pi / 12)           # length of a facet
EAVE = 11.0
RAIL_R, RAIL_Z = 7.0, 9.0                   # the ring rail of the arms
TOP_FLOOR = .9                              # surface of the turning floor


def polar(r, a, z=0.0):
    return V((r * math.cos(a), CY + r * math.sin(a), z))


def facet(k):
    """Place and turn of facet k: x along it, y out of the hall, z up, 0 in the middle of the facet on the ground."""
    a = rad(30 * k)
    return polar(A, a), turned(0, 0, a - pi / 2)


def rad(d):
    return d * pi / 180


def box(*a, **more):
    import kit
    return kit.box(*a, **{"rounds": 1, **more})


def turned_part(surface, profile, place=(0, 0, 0), sides=16, turn=None, **more):
    return lathe(surface, profile, place, turn, sides, **more)


# The four aisles: their middle lines, from the opening to the facet they run into.
STATIONS = {1: (-7.36, -2.25), 2: (-5.0, -4.9), 3: (5.0, -4.9), 4: (7.36, -2.25)}
BEND_Y = -7.6
AISLES = {1: ((-14.5, -15.0), (-14.5, BEND_Y), 7), 2: ((-5.0, -15.0), None, 8), 3: ((5.0, -15.0), None, 10), 4: ((14.5, -15.0), (14.5, BEND_Y), 11)}
