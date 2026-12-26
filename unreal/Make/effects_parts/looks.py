"""The numbers of every effect: how many pieces its mesh has, how large it gets, and its colours.

Lengths are centimetres, times seconds. Used by Make/effects.py and by preview.py.
"""
PERIOD = 4096.0
# Metres a second, of a storm. The meshes are made as large as smoke gets in it.
STRONG_WIND = 5.0

# seconds: how long a puff lives. mouth: the opening it comes from. dense: how much it hides at most.
PUFFS = {
    # Coal and charcoal smoke from a chimney: dark and brownish, few large puffs.
    "smoke": {"count": 10, "seconds": 7.5, "mouth": 16.0, "rise": 760.0, "small": 48.0, "large": 215.0, "dense": 0.80,
              "tint": (0.185, 0.165, 0.15), "fire": (0.0, 0.0, 0.0)},
    # Quenching, boiling, tanning: white, and soon gone.
    "steam": {"count": 8, "seconds": 3.2, "mouth": 20.0, "rise": 300.0, "small": 32.0, "large": 105.0, "dense": 0.42,
              "tint": (0.92, 0.94, 0.96), "fire": (0.0, 0.0, 0.0)},
    # Crushers, mills and saws: low and brown, so that goods stay in sight.
    "dust": {"count": 6, "seconds": 2.6, "mouth": 34.0, "rise": 60.0, "small": 26.0, "large": 85.0, "dense": 0.26,
             "tint": (0.60, 0.50, 0.38), "fire": (0.0, 0.0, 0.0)},
}
FLAMES = {
    "fire": {"flames": 3, "embers": 5, "wide": 30.0, "high": 95.0, "rim": (3.2, 0.62, 0.07), "core": (7.5, 3.6, 1.05)},
}
SPARKS = {
    "sparks": {"count": 22, "fast": 330.0, "spread": 0.05, "rim": (2.4, 0.42, 0.04), "core": (14.0, 7.5, 2.6)},
}
# Around the eye. box: how far they reach in all, half to each side.
AIR = {
    "rain": {"streaks": 1900, "rings": 300, "box": 1500.0},
    "leaves": {"leaves": 240, "specks": 160, "box": 1900.0},
}

# Rings on the water around who swims. AFFPeople puts them there. reach: metres to each side, of the widest.
WATER = {
    "ripple": {"seconds": 2.6, "reach": 3.2},
}


def lives(seconds):
    """How often a puff is born before the clock starts anew: a whole number, or all of them would jump then."""
    return float(round(PERIOD / seconds))


def copies(count, level):
    """Which pieces a level still has, as (own number, how much wider): half as many each time, and larger."""
    step = 2 ** level
    kept = range(0, count, step)
    return [(n / count, 1.0 + 0.22 * level) for n in kept]
