"""Where the pictures of the piece by the brook are taken, in Blender and in Unreal alike."""

# Eye and target: north, east, metres above the ground of the map (114); then the lens in mm.
VIEWS = {
    "brook": ((2036.2, 1775.6, 1.65), (2049.0, 1788.4, 1.7), 24),
    "bank": ((2043.2, 1777.2, 1.1), (2047.0, 1784.6, .2), 30),
    "oak": ((2042.0, 1784.0, 1.65), (2047.6, 1786.7, 2.6), 24),
}

# Anywhere in the land, for valley.py: eye and target north, east, metres above the ground there; the lens.
LANDS = {
    "bank": ((2040, 1792, 1.7), (2012, 1800, .4), 24),
    "wood": ((1958, 1668, 1.7), (1985, 1705, 2), 24),
    "moor": ((1771, 1907, 1.7), (1797, 1938, 3), 24),
    "crags": ((2035, 1601, 1.7), (2049, 1639, 2.5), 24),
    "above": ((2110, 1912, 1.8), (2030, 1765, 0), 28),
    "iron_hills": ((2561, -240, 1.7), (2587, -209, 2), 24),
    "stonevale": ((1415, 1899, 1.7), (1429, 1936, 2), 24),
    "dyers_meadow": ((-1076, 1865, 1.7), (-1042, 1885, 2), 24),
    "tar_marsh": ((-1956.8, -1091.7, 1.9), (-1932.0, -1067.0, .8), 24),
    "greatwood": ((493, -2262, 1.7), (469, -2270, 4), 20),
}
