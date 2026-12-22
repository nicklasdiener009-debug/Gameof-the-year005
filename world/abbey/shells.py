"""Rough building shells for the places of the three extraction maps that have no plan yet, so that loot and fights
know where walls stand. The abbey has its own plan (world/abbey_blocks.py) and gets none here.

A shell is a rectangle of walls 0.6 m thick with two door gaps or more; a salt mine room is a chamber of rock open
towards every room it is linked with. All axis-aligned, metres, in the map's own axes (x east; second axis north, the
file's `y` on the big map and `z` on the others). These are placeholders for whoever lays out a place."""
import json
import math
from pathlib import Path

HERE = Path(__file__).resolve().parent
PLANS = HERE.parents[1] / "docs/plan/world-art/expeditions"
THICK, DOOR = .6, 2.0

# place: what stands there, as (kind, width, depth, how many)
BIG = {
    "Tolling Tower": [("tower", 10, 10, 1), ("hut", 8, 6, 1)], "Drowned Foundry": [("hall", 22, 12, 2), ("shed", 10, 7, 1)],
    "Sleeping Giant": [("hut", 8, 6, 2)], "Rail Yard": [("depot", 20, 9, 1), ("shed", 9, 6, 2)], "Gear Vault": [("vault", 14, 12, 1)],
    "Orrery Hill": [("lodge", 10, 8, 1)], "Bellfounders' Village": [("house", 10, 7, 5)], "Toll Bridge Inn": [("inn", 11, 6, 1), ("stable", 12, 6, 1)],
    "Leaning Mill": [("mill", 9, 8, 1)], "Watch Ruin": [("ruin", 8, 8, 1)], "Keywinders' Graveyard": [("chapel", 8, 11, 1)],
    "Tinkers' Camp": [("shed", 7, 5, 1)], "Ferry Steps": [("hut", 6, 5, 1)],
}
ROAD = {"Farm": [("house", 11, 7, 1), ("barn", 12, 8, 1)], "Watchtower": [("tower", 8, 8, 1)], "Toll bridge": [("hut", 6, 5, 1)],
        "Chapel": [("chapel", 8, 12, 1)], "Mill": [("mill", 9, 8, 1)], "Customs house": [("house", 14, 9, 1)],
        "Inn yard": [("inn", 11, 6, 1), ("stable", 12, 6, 1)], "Gatehouse": [("gatehouse", 9, 7, 2)]}


def big_and_road(big_map):
    """[{map, place, kind, x, y, w, d, doors}]: placed round each place, clear of water, roads and each other."""
    from spotcheck import terrain
    road = json.loads((PLANS / "kings-road.json").read_text("utf-8"))
    centres = {"kings_road": {p["name"]: (p["x"], p["z"]) for p in road["places"]}}
    wanted = {"kings_road": ROAD}
    if big_map:
        centres["extraction"] = {p["name"]: (p["x"], p["y"]) for p in big_map["places"]}
        wanted["extraction"] = BIG
    out = []
    if big_map:                                                 # what a place is known by stands on its point
        from bigmap import LANDMARKS
        for place, (_, solid, (dx, dy)) in LANDMARKS.items():
            x, y = centres["extraction"][place]
            x, y = x + dx, y + dy
            reach = [max([abs(b[i]) for b in solid] + [4]) for i in (0, 1)] if solid else [4, 4]
            reach = [max([reach[0]] + [abs(b[2]) for b in solid]), max([reach[1]] + [abs(b[3]) for b in solid])]
            out.append({"map": "extraction", "place": place, "kind": "landmark", "x": x, "y": y, "w": 2 * reach[0], "d": 2 * reach[1], "doors": [],
                        "solid": [[round(x + a, 2), round(y + b, 2), round(x + c, 2), round(y + d_, 2)] for a, b, c, d_ in solid]})
    for map_, places in wanted.items():
        for place, rows in places.items():
            cx, cy = centres[map_][place]
            for k, (kind, w, d) in enumerate((kind, w, d) for kind, w, d, n in rows for _ in range(n)):
                for go in range(3000):
                    a, q = (k + go * .29) * 2.399963 + len(place), 6 + 7 * k % 19 + go * .03
                    x, y = round(cx + q * math.cos(a), 1), round(cy + q * math.sin(a), 1)
                    edge = [(x + u * w / 2, y + v * d / 2) for u in (-1, -.5, 0, .5, 1) for v in (-1, -.5, 0, .5, 1)]
                    if all(not terrain(map_, place, px, py, 1.0) for px, py in edge) and all(
                            abs(x - o["x"]) > (w + o["w"]) / 2 + 4 or abs(y - o["y"]) > (d + o["d"]) / 2 + 4 for o in out if o["map"] == map_):
                        break
                else:
                    raise SystemExit(f"{map_}: no room for a {kind} at {place}")
                out.append({"map": map_, "place": place, "kind": kind, "x": x, "y": y, "w": w, "d": d, "doors": ["S", "N"] if w >= d else ["W", "E"]})
    return out


def outward(x, y):
    return ("E" if x > 0 else "W") if abs(x) > abs(y) else ("N" if y > 0 else "S")


def mine_rooms():
    mine = json.loads((PLANS / "salt-mine.json").read_text("utf-8"))
    rooms = mine["rooms"]
    out = []
    for key, room in rooms.items():
        doors = []
        for link in mine["links"]:
            if key in (link["from"], link["to"]):
                other = rooms.get(link["to"] if link["from"] == key else link["from"])
                if other:
                    dx, dz = other["x"] - room["x"], other["z"] - room["z"]
                    doors.append(("E" if dx > 0 else "W") if abs(dx) > abs(dz) else ("N" if dz > 0 else "S"))
        doors = sorted(set(doors)) or ["N", "S"]
        if len(doors) < 2:                                      # never a dead end
            doors.append({"N": "S", "S": "N", "E": "W", "W": "E"}[doors[0]])
        if key in mine["possible_exits"]:                       # the way out to daylight, on the side away from the shaft
            doors = sorted(set(doors) | {outward(room["x"], room["z"])})
        out.append({"map": "salt_mine", "place": room["name"], "kind": "chamber", "x": room["x"], "y": room["z"], "w": 22, "d": 22,
                    "doors": doors, "level": room["level"]})
    return out


def walls(shell):
    """The wall pieces (x0, y0, x1, y1) of one shell, and the ground in front of its doors that stays clear."""
    if "solid" in shell:
        return [tuple(b) for b in shell["solid"]], []
    x, y, w, d = shell["x"], shell["y"], shell["w"], shell["d"]
    solid, clear = [], []
    for side in "SNWE":
        along, long = (x, w) if side in "SN" else (y, d)
        at = y - d / 2 if side == "S" else y + d / 2 if side == "N" else x - w / 2 if side == "W" else x + w / 2
        spans = [(along - long / 2, along + long / 2)]
        if side in shell["doors"]:
            spans = [(along - long / 2, along - DOOR / 2), (along + DOOR / 2, along + long / 2)]
            box = (along - DOOR / 2, at - 1.0, along + DOOR / 2, at + 1.0)
            clear.append(box if side in "SN" else (box[1], box[0], box[3], box[2]))
        for a, b in spans:
            box = (a, at - THICK / 2, b, at + THICK / 2)
            solid.append(box if side in "SN" else (box[1], box[0], box[3], box[2]))
    return solid, clear


def all_shells(big_map=None):
    return big_and_road(big_map) + mine_rooms()
