"""How the Carving Shop moves, see ../moves.py. T counts turns of the drive shaft; a round of the work lasts ROUND of them.

The places come from the same sums the parts are drawn with: linkage.py for the engine and the saw, drive.py for the
track and the scrapers."""
import math

import bpy
from mathutils import Matrix

from carving_shop import carriage as c, copier, figure, linkage as k, saw, uncut
from carving_shop.common import BED, HIGH, ROUND, STEP, lowered, moved_on
from moves import Row, moved

pi = math.pi
PERIOD = ROUND
_places = {}


def engine(u):
    u = round(u % 1, 9)
    if u not in _places:
        _places[u] = copier.links(u)
    return _places[u]


def shrunk(does, u):
    """How much of a course is left."""
    low, high = figure.TIP * does["number"] / uncut.COURSES, figure.TIP * (does["number"] + 1) / uncut.COURSES
    if u > 1 - 1 / 512:
        return 1.0
    tool = k.reached()[min(1023, int(u * 1024))]
    return min(1, max(0, (tool - .004 - low) / (high - low)))


def link_place(kind, s):
    """The place of a link of the track or of a scraper after s metres."""
    return {"track": c.plate_place, "flight": c.flight_place, "step": c.step_place}[kind](s)


BELTS = 1 / 3                               # metres a belt runs in one turn, for the film


def belts(name, does, rest, film):
    """The bits of the game's belts that belong to the house, as in ../hearth/moves.py."""
    if not film:
        if "radius" in does and "pitch" not in does:
            return Row(name, 1, lambda u: (moved(rest, axis="x", angle=does["way"] * 2 * pi * u), 1.0))
        way = .1 * does["way"]
        return Row(name, 1 / 8, (lambda u: (moved(rest, axis="x", angle=way / does["radius"] * u), 1.0)) if "radius" in does else (lambda u: (moved(rest, y=way * u), 1.0)))
    if "radius" in does:
        angle, lap = does["way"] / does["radius"], does.get("pitch", 1e9)
        return Row(name, 24, lambda u: (moved(rest, axis="x", angle=angle * (24 * u * BELTS % lap)), 1.0))
    return Row(name, 24, lambda u: (moved(rest, y=does["way"] * (24 * u * BELTS % does["pitch"])), 1.0))


def special(name, does, rest, film=True):
    def row(place, turns=ROUND, phase=k.NOW):
        return Row(name, turns, place, phase)
    if does.get("swings") == "engine":
        if name == "strap":
            return row(lambda u: (engine(u)[name], copier.strap_long(u) / does["length"]))
        return row(lambda u: (engine(u)[name], 1.0))
    if does.get("stretches") == "course":
        return row(lambda u: (rest, shrunk(does, u)))
    if does.get("goes") == "carved":        # finished it goes on into the case, where nobody sees it change
        return row(lambda u: (moved(rest, x=-STEP * moved_on(u)), 1.0))
    if does.get("goes") == "plain":
        return row(lambda u: (moved(rest, x=-STEP * moved_on(u)), 1.0))
    if does.get("goes") == "block":
        return row(lambda u: (moved(rest, y=-saw.ON * moved_on(u)), 1.0))
    if does.get("stretches") == "saw":      # the stone in a cut that the blade has not reached
        return row(lambda u: (rest, 1.0 if u > 1 - 1 / 512 else min(1.0, max(0.0, (k.lowest(u) - BED) / HIGH))))
    if does.get("swings") == "saw_screws":
        return row(lambda u: (Matrix.Translation(rest.translation) @ Matrix.Rotation(-k.swing(u), 4, "Y"), 1.0))
    if does.get("swings") == "saw_frame":
        return row(lambda u: (Matrix.Translation((k.saw(u)[0], saw.Y, k.saw(u)[1])), 1.0))
    if does.get("swings") == "saw_nut":
        return row(lambda u: (Matrix.Translation((k.saw(u)[0] + does["side"] * k.APART, saw.Y + does["row"] * saw.PAIR, k.saw(u)[1] + k.NUT))
                              @ Matrix.Rotation(2 * pi * (lowered(u) - lowered(k.NOW)) * 36, 4, "Z"), 1.0))
    if does.get("swings") == "saw_rod":
        return row(lambda u: (saw.rod_place(u), 1.0))
    if "rocks" in does:
        turn = does["amount"] * pi / 180
        return Row(name, 1 / does["ratio"], lambda u: (moved(rest, axis=does["rocks"], angle=turn * .5 * (1 - math.cos(2 * pi * u))), 1.0), does["phase"])
    if does.get("loops") == "drum":         # a sixth of a turn for each plate
        return row(lambda u: (moved(rest, axis="y", angle=-9 * pi / 3 * (moved_on(u) - moved_on(k.NOW))), 1.0))
    if "way" in does:
        return belts(name, does, rest, film)
    if "swing" in does:                     # the balance of the key part
        return Row(name, 1, lambda u: (moved(rest, axis=does["swing"], angle=math.radians(does["amount"]) * math.sin(2 * pi * u)), 1.0))
    return None


def split(thing, film=True):
    """The track, the scrapers: one link is made, here it becomes as many as the round has."""
    kind = thing.get("loops")
    if kind not in ("track", "flight", "step"):
        return None
    count, name = thing["count"], thing.name.split(".")[0]
    if kind == "track":
        turns = ROUND * count / 9
    else:
        long = (c.FLOOR_RUN if kind == "flight" else c.CLIMB).long
        turns = ROUND * count / round(ROUND * count * c.SCRAPES / long)       # a whole number of links in a round of the work

        def place(u):
            return link_place(kind, u * long), 1.0
    out = []
    for i in range(count):
        new = thing.copy()
        new.name = f"{name}_{i + 1}"
        for key in list(new.keys()):
            del new[key]
        if kind == "track":                 # it goes by bays, so only every ninth plate is the same way later
            row = Row(f"{name}_{i % 9 + 1}", turns, ninth(count, i % 9), (i // 9 * 9 / count + k.NOW * 9 / count) % 1)
        else:
            row = Row(name, turns, place, i / count)
        new.matrix_world = row.at(0)[0]
        bpy.context.scene.collection.objects.link(new)
        out.append((new, row))
    bpy.data.objects.remove(thing)
    return out


def ninth(count, i):
    """The way of the track again, begun i plates further on."""
    def there(u):
        whole = math.floor(u * count / 9 + 1e-9)
        return link_place("track", c.PLATE * (i + 9 * (whole + moved_on(u * count / 9 - whole)))), 1.0
    return there
