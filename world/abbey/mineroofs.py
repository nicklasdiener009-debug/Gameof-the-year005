"""The mine's ceilings, the 4 m gallery length it repeats, and views from inside."""
import math
import random
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import stage  # noqa: E402
import mineworks  # noqa: E402
from bigmap import DARK, design  # noqa: E402
from kit import box, mark, placed, turned  # noqa: E402
from mine import crag, crystals  # noqa: E402
from shared import block, lantern  # noqa: E402
from village import spar  # noqa: E402

HIGH = mineworks.HIGH


def rock_of(level):
    return "salt" if level == 3 else "rock"


def ceiling(shell):
    """Uneven rock overhead on four great beams."""
    high = HIGH.get(shell["place"], 6.6)
    surface = rock_of(shell["level"])
    d = random.Random(shell["place"] + "roof")
    block(surface, (-11.4, -11.4, high + 1.0), (11.4, 11.4, high + 1.6))
    for i in range(6):
        for j in range(6):
            x, y = -9.4 + 3.76 * i, -9.4 + 3.76 * j
            crag(surface, (x, y, high + .7 + d.random() * .3), (4.4, 4.4, 1.2 + d.random() * .7), 1, d.randrange(999))
    for y in (-7.0, -2.4, 2.4, 7.0):
        spar(DARK, (-10.8, y, high - .15), (10.8, y, high - .15), .34, .4, 0, .02)


def gallery(surface, level):
    """4 m of gallery running north, 3.5 m clear and 3.2 m high."""
    block(surface, (-2.2, -2, -.3), (2.2, 2, 0), leave="d")
    for s in (-1, 1):
        crag(surface, (s * 2.3, 0, 1.7), (1.1, 4.1, 3.6), level, 31 + s)
        spar(DARK, (s * 1.65, -1.9, 0), (s * 1.6, -1.9, 3.0), .24, .24, level, .02, out=(0, 1, 0))
        box("iron_forged", (.08, 4.0, .07), (s * .45, 0, .09), edge=0)
    spar(DARK, (-1.85, -1.9, 3.1), (1.85, -1.9, 3.1), .26, .3, level, .02)
    crag(surface, (0, 0, 3.8), (5.0, 4.1, 1.1), level, 77)
    for k in range(6):
        box(DARK, (1.4, .22, .06), (0, -1.65 + .66 * k, .03), edge=.01)
    crystals((-1.6, .8, 0), level, 9, 1.2)


@design
def gallery_rock(level):
    gallery("rock", level)


@design
def gallery_salt(level):
    gallery("salt", level)


def inside(name):
    """A chamber with its ceiling and a stretch of gallery beyond every door."""
    shell = next(s for s in mineworks.chambers() if s["place"] == name)
    stage.PIECES[mineworks.scene_name(name)](0)
    ceiling(shell)
    for way in shell["doors"]:
        with placed((0, 0, 0), turned(0, 0, math.radians({"N": 0, "S": 180, "W": 90, "E": -90}[way]))):
            for k in range(5 if way == "N" else 3):
                with placed((0, 13.2 + 4 * k, 0)):
                    gallery(rock_of(shell["level"]), 1)
                if k % 2:
                    lantern((1.3, 13 + 4 * k, 2.2), 1, watts=60)
    for x in (-5.5, 5.5):
        for y in (-5.5, 5.5):
            lantern((x, y, 4.2), 0, watts=220 if shell["level"] < 3 else 70)
    mark("light", (0, -6, 5.0), glow="amber", watts=500 if shell["level"] < 3 else 120)


for name_ in ("Stables", "Winding hall", "Brine works", "Crystal cave", "Bunkhouse", "Salt cathedral"):
    def make(level, name=name_):
        inside(name)
    make.__name__ = "inside_" + mineworks.scene_name(name_)[5:]
    design(make)
