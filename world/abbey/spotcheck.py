"""Checks loot_spots.json: no spot in a wall, in water, on a road or off the ground. loot.py places by the same rules.

What is known differs from map to map:
- big map: its size, the river, brook, leat, lakes and gorge as drawn for the world plan (world-art/extraction/map.py
  in the project files; control points copied below), its road and rail. The abbey stands in its lake and is checked
  against the abbey plan's walls instead, with the church's middle on the abbey's point: an assumption until the
  2 km plan places it. Other places have rough shells (shells.py).
- King's Road: its size, the road and the river from expedition_more.py, rough shells.
- salt mine: a rough rock chamber round every room, open towards its links. No water (the flood comes in the round).

`python spotcheck.py` (needs the abbey models' Python) exits 1 when a spot fails."""
import json
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

# name: (half width to keep clear, line)
WATER = {
    "river": (26, [(-40, 1545), (110, 1525), (235, 1470), (390, 1440), (560, 1380), (690, 1275), (790, 1170), (880, 1090), (1000, 1050),
                   (1150, 985), (1225, 870), (1330, 730), (1420, 620), (1500, 520), (1585, 420), (1665, 300), (1700, 160), (1775, -40)]),
    "brook": (10, [(640, -20), (700, 160), (765, 330), (790, 470), (830, 560), (930, 650), (1050, 700), (1180, 760), (1255, 830)]),
    "leat": (8, [(690, 1275), (560, 1180), (400, 1175), (268, 1140), (300, 1000), (400, 860), (470, 780), (620, 700), (790, 480)]),
    "road": (8, [(-30, 645), (140, 620), (290, 550), (420, 520), (600, 510), (820, 575), (1010, 610), (1180, 640), (1340, 715), (1500, 690), (1700, 720), (1850, 685), (2030, 690)]),
    "rail": (6, [(1870, 1720), (1830, 1580), (1770, 1420), (1790, 1230), (1720, 1070), (1720, 980), (1760, 860), (1880, 720), (1925, 560), (1940, 420), (2030, 310)]),
}
LAKES = [(1000, 1050, 205, 170), (1330, 1180, 92, 80), (470, 735, 105, 62)]
ABBEY, CHURCH = (1000, 1050), (0, 18)                           # the abbey's point, the church's middle in its plan
_walls = None


def near_line(p, line):
    best = math.inf
    for (ax, ay), (bx, by) in zip(line, line[1:]):
        dx, dy = bx - ax, by - ay
        t = max(0.0, min(1.0, ((p[0] - ax) * dx + (p[1] - ay) * dy) / (dx * dx + dy * dy)))
        best = min(best, math.dist(p, (ax + t * dx, ay + t * dy)))
    return best


def abbey_walls():
    global _walls
    if _walls is None:
        import record
        from check import solid
        _walls = []
        for place in record.places()[0]:
            _, low, high, stands = solid(place)
            for lo, hi, floor in zip(low, high, stands):
                if not floor and lo[2] < 1.5:
                    x, y = place.x - CHURCH[0] + ABBEY[0], place.z - CHURCH[1] + ABBEY[1]
                    _walls.append((float(lo[0]) + x, float(lo[1]) + y, float(hi[0]) + x, float(hi[1]) + y))
    return _walls


def terrain(map_, place, x, y, r):
    """Why water, a road, the edge or the abbey's walls forbid a thing of radius r at x, y (north or z), or None."""
    if map_ == "extraction":
        if not (r < x < 2000 - r and r < y < 2000 - r):
            return "off the map"
        if place == "Sunken Abbey":
            if any(x0 - r < x < x1 + r and y0 - r < y < y1 + r for x0, y0, x1, y1 in abbey_walls()):
                return "in a wall"
        else:
            if any(((x - cx) / (rx * 1.1 + r)) ** 2 + ((y - cy) / (ry * 1.1 + r)) ** 2 < 1 for cx, cy, rx, ry in LAKES):
                return "in a lake"
        for name, (half, line) in WATER.items():
            if place == "Sunken Abbey" and name == "river":
                continue
            wide = 72 if name == "river" and y < 660 else half     # the gorge
            if near_line((x, y), line) < wide + r:
                return "in the gorge" if wide == 72 else f"on the {name}" if name in ("road", "rail") else f"in the {name}"
    elif map_ == "kings_road":
        if not (-620 + r < x < 620 - r and -210 + r < y < 210 - r):
            return "off the map"
        if abs(y - 46 * math.sin(x / 190)) < 7 + r:
            return "on the road"
        if near_line((x, y), [(-150, -224), (-125, -90), (-140, 46 * math.sin(-140 / 190)), (-165, 100), (-140, 224)]) < 10 + r:
            return "in the river"
    return None


def wrong(map_, place, x, y, r, level=None, shells=()):
    """As terrain(), and the walls and doorways of the rough shells (shells.py)."""
    why = terrain(map_, place, x, y, r)
    if why:
        return why
    from shells import walls
    for shell in shells:
        if shell["map"] != map_ or shell.get("level") != level or abs(x - shell["x"]) > shell["w"] / 2 + r + 1 or abs(y - shell["y"]) > shell["d"] / 2 + r + 1:
            continue
        solid, clear = walls(shell)
        for boxes, what in ((solid, "in a wall"), (clear, "in a doorway")):
            if any(x0 - r < x < x1 + r and y0 - r < y < y1 + r for x0, y0, x1, y1 in boxes):
                return what
    return None


def main():
    from loot import room_of
    rows = json.loads((HERE / "loot_spots.json").read_text("utf-8"))
    shells = json.loads((HERE / "building_shells.json").read_text("utf-8"))
    bad = [(row, why) for row in rows if (why := wrong(row["map"], row["place"], row["x"], row.get("y", row.get("z")), room_of(row["piece"]), row.get("level"), shells))]
    for k, shell in enumerate(shells):                          # walls stand on dry ground and don't run into each other
        x, y, w, d = shell["x"], shell["y"], shell["w"], shell["d"]
        if shell["map"] != "salt_mine" and shell["kind"] != "landmark" and any(terrain(shell["map"], shell["place"], x + u * w / 2, y + v * d / 2, 0) for u in (-1, 0, 1) for v in (-1, 0, 1)):
            bad.append(({"map": shell["map"], "piece": shell["kind"], "place": shell["place"], "x": x, "y": y}, "stands in water, on a road or off the map"))
        if shell["kind"] != "landmark" and len(shell["doors"]) < 2 or any(o["kind"] != "landmark" and shell["kind"] != "landmark" and o["map"] == shell["map"] and o.get("level") == shell.get("level") and abs(x - o["x"]) < (w + o["w"]) / 2 and abs(y - o["y"]) < (d + o["d"]) / 2 for o in shells[k + 1:]):
            bad.append(({"map": shell["map"], "piece": shell["kind"], "place": shell["place"], "x": x, "y": y}, "overlaps another or has under two doors"))
    for i, a in enumerate(rows):
        for b in rows[i + 1:]:
            if (a["map"], a.get("level")) == (b["map"], b.get("level")) and math.dist(
                    (a["x"], a.get("y", a.get("z"))), (b["x"], b.get("y", b.get("z")))) < room_of(a["piece"]) + room_of(b["piece"]):
                bad.append((a, f"touches a {b['piece']}"))
    for row, why in bad:
        print(f"{row['map']}: {row['piece']} at {row['place']} ({row['x']}, {row.get('y', row.get('z'))}) {why}")
    print(f"{len(rows)} spots, {len(bad)} faults")
    return bool(bad)


if __name__ == "__main__":
    sys.exit(main())
