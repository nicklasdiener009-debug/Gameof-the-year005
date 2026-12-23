"""What the far_shapes.py of the farm, store and hall buildings share: walls, roofs, fences and the openings, which come
from content/data. Metres; x east, y north, z up."""
import json
import math
from pathlib import Path

DATA = Path(__file__).resolve().parents[5] / "content" / "data" / "machines"


def points(name):
    """The openings of a building as the game's data gives them, which counts x east, height, y north in centimetres."""
    for file in sorted(DATA.glob("*.json")):
        for thing in json.loads(file.read_text()):
            if thing["id"] == name:
                out = {}
                for port in thing["ports"]:
                    x, z, y = (v / 100 for v in port["pos_cm"])
                    out["port_" + ("drive" if port["id"] == "drive" else port["id"])] = ((x, y, z), {})
                return out
    raise KeyError(name)


def near(area, node, low, high, size):
    """How far the surface of a part may move in level 0. A building is large and seen from further off than a small
    machine, so it may move more; very small parts that cannot be told apart go."""
    if size < .002:
        return None
    return .002 if max(high - low) < .25 else .004


def walls(d, west, south, east, north, low, high, leave="d", **more):
    d.box((west, south, low), (east, north, high), leave, reach=.08, deep=.3, **more)


def gable(d, middle, half, long, eaves, pitch, over=.4, along="y", ends=.3, gables=True, lift=0):
    """A saddle roof whose ridge runs along x or y. half: from the ridge to the wall, long: over the walls.
    lift: how far tiles lie above the boards, so that the pictures show them and not the wood below."""
    t = math.tan(math.radians(pitch))
    ridge, low, out, far = eaves + half * t + lift, eaves - over * t + lift, half + over, long / 2 + ends
    cx, cy = middle

    def at(across, up, z):
        return (cx + across, cy + up, z) if along == "y" else (cx - up, cy + across, z)
    for s in (-1, 1):
        d.face(*[at(s * out, -far, low), at(s * out, far, low), at(0, far, ridge), at(0, -far, ridge)][::s], reach=.12, deep=.3)
        under = [at(s * out, -far, low - .09), at(s * out, far, low - .09), at(0, far, ridge - .09), at(0, -far, ridge - .09)]
        d.face(*under[::-s], reach=.05, deep=.2)
        if gables:
            d.face(*[at(-half, s * long / 2, eaves), at(half, s * long / 2, eaves), at(0, s * long / 2, ridge)][::-s], reach=.08, deep=.3)
            back = [at(-half, s * (long / 2 - .08), eaves), at(half, s * (long / 2 - .08), eaves), at(0, s * (long / 2 - .08), ridge - .09)]
            d.face(*back[::s], reach=.05, deep=.2)


def hip(d, middle, half, eaves, pitch, over=.2, lift=0):
    """A four-sided pointed roof over a square."""
    t = math.tan(math.radians(pitch))
    cx, cy = middle
    out, low, top = half + over, eaves - over * t + lift, (cx, cy, eaves + half * t + lift)
    ring = [(cx - out, cy - out, low), (cx + out, cy - out, low), (cx + out, cy + out, low), (cx - out, cy + out, low)]
    for i in range(4):
        d.face(ring[i], ring[(i + 1) % 4], top, reach=.1, deep=.3)


def band(d, line, low, high):
    """An upright thin wall along a line of points (x, y), as for a fence, seen from both sides."""
    for a, b in zip(line, line[1:]):
        d.face((*a, low), (*b, low), (*b, high), (*a, high), both=True, reach=.1, deep=.2)


def plain(d, west, south, east, north, z):
    d.face((west, south, z), (east, south, z), (east, north, z), (west, north, z), reach=.06, deep=.2)
