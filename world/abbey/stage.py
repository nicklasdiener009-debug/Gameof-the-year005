"""What the makers of pieces and layouts work with.

    @piece(tris=(1500, 300, 60, 12))
    def wall_bay(level, high=5.0): ...          parts of kit.py; its foot in the middle at 0, 0, 0

    @dresses("mill")
    def mill(place, put): put(wall_bay, (x, north, up), turn=90, stretch=(1.1, 1, 1), high=5.0)

Directions here and in the pieces: x east, y north, z up, metres, from the middle of the building's floor. `turn` is in
degrees against the clock as seen from above. A wall piece runs along x and looks to -y (its outer side); its middle is on y = 0.
"""
import importlib
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[1] / "assets/source/models/fine")]
MODULES = ("shared", "church", "crypt", "halls", "village", "dressing", "clutter", "mine", "road", "rooms", "loot", "bigmap", "mineworks", "mineroofs", "mineclimbs", "interiors")
PIECES, DRESSED = {}, {}


def piece(tris=(1500, 300, 60, 12), levels=4):
    """tris: the most triangles of each level."""
    def keep(make):
        make.tris, make.module = tris, make.__module__
        assert make.__name__ not in PIECES, make.__name__
        PIECES[make.__name__] = make
        return make
    return keep


def dresses(*names):
    def keep(make):
        for name in names:
            DRESSED[name] = make
        return make
    return keep


def key(name, numbers):
    return name + "".join(f"-{k}{v}" for k, v in sorted(numbers.items()))


def load(modules=MODULES):
    for name in modules:
        if (HERE / f"{name}.py").exists():
            importlib.import_module(name)


def layout(names=None):
    """{building: [(piece, numbers, place, turn, stretch)]} for the buildings asked for that have a layout."""
    import record
    out = {}
    above, below = record.places()
    for place in above + below:
        if place.name in DRESSED and (not names or place.name in names):
            mine = out[place.name] = []

            def put(what, at, turn=0.0, stretch=(1, 1, 1), **numbers):
                mine.append((what.__name__, {k: round(v, 3) if isinstance(v, float) else v for k, v in numbers.items()}, tuple(map(float, at)), float(turn), tuple(map(float, stretch))))
            DRESSED[place.name](place, put)
            if "dressing" in sys.modules:
                sys.modules["dressing"].dress(place, put)
    return out, {p.name: p for p in above + below}
