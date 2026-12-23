"""What stands in the racks behind the fill boards: crates, barrels and hide sacks, different in every place."""
from storehouse.sizes import *


def hide(place, size, turn, seed):
    """A sack of hide, tied with a thong."""
    before = len(parts)
    sack(place, size, turn, "leather", seed)
    for thing, _ in parts[before:]:
        if thing.data.materials[0].name != "leather":
            thing.data.materials[0] = bpy.data.materials["leather"]


def fill(kind, x, z, seed):
    """One place of the rack, 1.28 m wide and .48 m high, its middle at x."""
    y, d = -(RACK[0] + RACK[1]) / 2, random.Random(seed)
    if kind == "crates":
        crate((x - .33, y, z), (.58, .39, .42), d.uniform(-.03, .03), seed=seed)
        crate((x + .30, y, z), (.52, .38, .36), d.uniform(-.04, .04), seed=seed + 1)
    elif kind == "barrels":
        for i in (-1, 0, 1):
            barrel((x + i * .41, y - .01, z), .185, .455, staves=12)
    elif kind == "lying":
        for i in (-1, 0, 1):
            barrel((x + i * .415, y, z + .018), .190, .40, pi / 2, staves=12)
        for s in (-1, 1):               # two slats with chocks keep them from rolling
            box("oak_dark", (1.24, .035, .018), (x, y + s * .12, z + .009), edge=.002, rounds=1, grain=0)
    elif kind == "sacks":
        for i, f in ((-1, .37), (0, .385), (1, .36)):
            hide((x + i * .40, y + d.uniform(-.01, .01), z), f, d.uniform(-.4, .4) + (pi if i else 0), seed + i)


PLACES = {"e": ("crates", "barrels", "sacks", "crates", "lying", "crates", "barrels", "sacks", "crates", "lying", "crates", "barrels"),
          "w": ("sacks", "crates", "crates", "lying", "barrels", "crates", "crates", "sacks", "lying", "crates", "sacks", "barrels")}


def make():
    for w, kinds in PLACES.items():
        with side(w):
            for i, kind in enumerate(kinds):
                m = BAYS[i // 4] + (.685 if i % 2 else -.685)
                fill(kind, m, SHELVES[i // 2 % 2], 11 * i + ord(w))
