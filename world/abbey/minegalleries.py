"""The salt mine's galleries: one per link of the plan, dug on a 1 m grid from door to door round every other chamber.
Walls stand exactly where open ground ends. Ladders and ramps join the levels, adits lead out from the outer chambers and
the cage from the shaft foot. `python minegalleries.py` writes mine_galleries.json, draws a plan per level (needs
pillow) and checks that every chamber and loot spot can be walked to from daylight, and that no single link is the only way."""
import heapq
import json
import math
import sys
from collections import deque
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import shells  # noqa: E402

PLAN = json.loads((shells.PLANS / "salt-mine.json").read_text("utf-8"))
ROOMS = PLAN["rooms"]
HALF, WIDE, ADIT_LONG = 11, 4, 18          # half a chamber, a gallery's width, how far an adit runs out
RAMP, DEEP = 28, 12                        # a ramp's length on the plan, the drop from one level to the next
STEP = {"N": (0, 1), "S": (0, -1), "E": (1, 0), "W": (-1, 0)}
SHELL = {r["place"]: r for r in shells.mine_rooms()}


def side(a, b):
    dx, dy = ROOMS[b]["x"] - ROOMS[a]["x"], ROOMS[b]["z"] - ROOMS[a]["z"]
    return ("E" if dx > 0 else "W") if abs(dx) > abs(dy) else ("N" if dy > 0 else "S")


def front(key, way, far=4):
    """The point `far` metres outside a chamber's door."""
    return (ROOMS[key]["x"] + STEP[way][0] * (HALF + far), ROOMS[key]["z"] + STEP[way][1] * (HALF + far))


def inside(cell, level, margin):
    """Is the 1 m cell within `margin` of a chamber of this level?"""
    x, y = cell[0] + .5, cell[1] + .5
    return any(r["level"] == level and abs(x - r["x"]) < HALF + margin and abs(y - r["z"]) < HALF + margin for r in ROOMS.values())


def route(start, goal, level, dug):
    """A* from cell to cell: straight where it can, round chambers, along what is dug already rather than beside it."""
    blocked = {}

    def free(c):
        if c not in blocked:
            blocked[c] = inside(c, level, WIDE / 2 + .5) or max(abs(c[0]), abs(c[1])) > 190
        return not blocked[c]
    best = {(start, None): 0}
    queue = [(0, 0, start, None, None)]
    came = {}
    while queue:
        _, cost, cell, way, back = heapq.heappop(queue)
        if (cell, way) in came:
            continue
        came[(cell, way)] = back
        if cell == goal:
            path, key = [], (cell, way)
            while key:
                path.append(key[0])
                key = came[key]
            return path[::-1]
        for d in STEP.values():
            n = (cell[0] + d[0], cell[1] + d[1])
            if not free(n) and n != goal:
                continue
            c = cost + (.8 if n in dug else 1) + (6 if way and d != way else 0)
            if c < best.get((n, d), 1e18):
                best[(n, d)] = c
                heapq.heappush(queue, (c + .8 * (abs(n[0] - goal[0]) + abs(n[1] - goal[1])), c, n, d, (cell, way)))
    raise SystemExit(f"no way on level {level} from {start} to {goal}")


def square(c):
    return [(c[0] + i, c[1] + j) for i in range(-WIDE // 2, WIDE // 2) for j in range(-WIDE // 2, WIDE // 2)]


def line(a, b):
    n = max(abs(b[0] - a[0]), abs(b[1] - a[1]))
    return [(round(a[0] + (b[0] - a[0]) * k / n), round(a[1] + (b[1] - a[1]) * k / n)) for k in range(n + 1)] if n else [a]


def dig(skip=None):
    """(cells per level, connectors, exits, gallery paths). `skip` leaves one link out, for the check."""
    cells, paths, connectors, exits = {1: set(), 2: set(), 3: set()}, [], [], []

    def lay(level, path, key):
        for c in path:
            cells[level].update(square(c))
        paths.append({"link": key, "level": level, "path": path})

    def leg(key, way, level, goal, name):
        door, out = front(key, way, 0), front(key, way)
        lay(level, line(door, out)[:-1] + route(out, goal, level, cells[level]), name)
    for i, link in enumerate(PLAN["links"]):
        a, b = link["from"], link["to"]
        if i == skip:
            continue
        la, lb = ROOMS[a]["level"], ROOMS[b]["level"]
        da, db = front(a, side(a, b)), front(b, side(b, a))
        name = f"{a}-{b}"
        if la == lb:
            path = route(da, db, la, cells[la])
            lay(la, line(front(a, side(a, b), 0), da)[:-1] + path + line(db, front(b, side(b, a), 0))[1:], name)
        elif link["kind"] == "ladder":              # straight down at the nearest free spot between the two doors
            mid = ((da[0] + db[0]) // 2, (da[1] + db[1]) // 2)
            spot = min(((mid[0] + i_, mid[1] + j) for i_ in range(-30, 31, 2) for j in range(-30, 31, 2)
                        if not inside((mid[0] + i_, mid[1] + j), la, 4) and not inside((mid[0] + i_, mid[1] + j), lb, 4)),
                       key=lambda c: math.dist(c, mid))
            leg(a, side(a, b), la, spot, name)
            leg(b, side(b, a), lb, spot, name)
            connectors.append({"link": name, "kind": "ladder", "x": spot[0], "y": spot[1], "x2": spot[0], "y2": spot[1], "levels": [la, lb]})
        else:                                       # a ramp: a straight slope between two points, RAMP metres apart
            def clear(p, q):
                return all(not inside(c, level, 3) for c in line(p, q) for level in (la, lb))
            mid = ((da[0] + db[0]) // 2, (da[1] + db[1]) // 2)
            runs = [((x, y), (x + dx * RAMP, y + dy * RAMP)) for x in range(mid[0] - 40, mid[0] + 41, 2) for y in range(mid[1] - 40, mid[1] + 41, 2)
                    for dx, dy in STEP.values()]
            top, foot = min((r for r in runs if clear(*r)), key=lambda r: math.dist(r[0], da) + math.dist(r[1], db))
            leg(a, side(a, b), la, top, name)
            leg(b, side(b, a), lb, foot, name)
            connectors.append({"link": name, "kind": "ramp", "x": top[0], "y": top[1], "x2": foot[0], "y2": foot[1], "levels": [la, lb]})
    for key in PLAN["possible_exits"]:
        way = shells.outward(ROOMS[key]["x"], ROOMS[key]["z"])
        lay(1, line(front(key, way, 0), front(key, way, ADIT_LONG)), f"{key}-out")
        x, y = front(key, way, ADIT_LONG)
        exits.append({"room": key, "kind": "adit", "x": x, "y": y, "way": way, "level": 1})
    for key in PLAN["cage"]["from"]:
        exits.append({"room": key, "kind": "cage", "x": ROOMS[key]["x"], "y": ROOMS[key]["z"], "level": ROOMS[key]["level"]})
    return cells, connectors, exits, paths


def walls(cells, level):
    """Merged runs of wall (x0, y0, x1, y1) along every edge where a gallery ends in rock."""
    edges = {}
    for x, y in cells:
        if inside((x, y), level, 0):
            continue
        for way, (dx, dy) in STEP.items():
            n = (x + dx, y + dy)
            if n not in cells and not inside(n, level, 0):
                if dx:
                    edges.setdefault(("v", x + (dx > 0), dx), []).append(y)
                else:
                    edges.setdefault(("h", y + (dy > 0), dy), []).append(x)
    out = []
    for (kind, at, sign), spots in edges.items():
        spots.sort()
        start = last = spots[0]
        for s in spots[1:] + [None]:
            if s is None or s != last + 1:
                lo, hi = sorted((at, at + .5 * sign))
                out.append((lo, start, hi, last + 1) if kind == "v" else (start, lo, last + 1, hi))
                start = s
            last = s
    return out


def walkable(level, cells, cover):
    """Open cells of one level for a body: galleries and chambers, without walls and furniture."""
    open_ = {c for c in cells if not inside(c, level, 0)}
    for name, shell in SHELL.items():
        if shell["level"] != level:
            continue
        solid, _ = shells.walls(shell)
        boxes = list(solid) + [tuple(t[1:5]) for t in cover.get(name, ())]
        room = {(x, y) for x in range(shell["x"] - HALF, shell["x"] + HALF) for y in range(shell["y"] - HALF, shell["y"] + HALF)}
        for x0, y0, x1, y1 in boxes:
            room -= {(x, y) for x in range(math.floor(x0), math.ceil(x1)) for y in range(math.floor(y0), math.ceil(y1)) if x0 < x + .5 < x1 and y0 < y + .5 < y1}
        open_ |= room
        for way in shell["doors"]:                  # the doorway itself, 2 m wide through the wall
            x, y = shell["x"] + STEP[way][0] * HALF, shell["y"] + STEP[way][1] * HALF
            if (x + 2 * STEP[way][0], y + 2 * STEP[way][1]) in cells or any((i, j) in cells for i in range(x - 1, x + 1) for j in range(y - 1, y + 1)):
                open_ |= {(i, j) for i in range(x - 1, x + 1) for j in range(y - 1, y + 1)}
    return open_


def reach(dug, cover):
    """Cells (level, x, y) a body can walk to from any adit's daylight end."""
    cells, connectors, exits, _ = dug
    ground = {level: walkable(level, cells[level], cover) for level in cells}
    jumps = {}
    for c in connectors:
        a, b = (c["levels"][0], c["x"], c["y"]), (c["levels"][1], c["x2"], c["y2"])
        jumps.setdefault(a, []).append(b)
        jumps.setdefault(b, []).append(a)
    queue = deque((1, e["x"] - (e["way"] == "E"), e["y"] - (e["way"] == "N")) for e in exits if e["kind"] == "adit")
    seen = set(queue)
    while queue:
        level, x, y = queue.popleft()
        for n in [(level, x + dx, y + dy) for dx, dy in STEP.values()] + jumps.get((level, x, y), []):
            if n not in seen and (n[1], n[2]) in ground[n[0]]:
                seen.add(n)
                queue.append(n)
    return seen


def cover_of():
    return {r["place"]: r["cover"] for r in json.loads((HERE / "mine_cover.json").read_text("utf-8"))}


def lost(seen, dug):
    """What cannot be reached."""
    out = []
    for name, shell in SHELL.items():
        if sum((shell["level"], x, y) in seen for x in range(shell["x"] - HALF, shell["x"] + HALF) for y in range(shell["y"] - HALF, shell["y"] + HALF)) < 200:
            out.append(name)
    for r in json.loads((HERE / "loot_spots.json").read_text("utf-8")):
        if r["map"] == "salt_mine":
            level = SHELL[r["place"]]["level"]
            if not any((level, math.floor(r["x"]) + i, math.floor(r["z"]) + j) in seen for i in range(-2, 3) for j in range(-2, 3)):
                out.append(f"{r['piece']} at {r['place']}")
    out += [f"exit {e['room']}" for e in dug[2] if not any((e["level"], e["x"] + i, e["y"] + j) in seen for i in range(-2, 3) for j in range(-2, 3))]
    return out


def draw(dug, level, path):
    from PIL import Image, ImageDraw
    k = 3
    img = Image.new("RGB", (400 * k, 400 * k), (52, 44, 38))
    d = ImageDraw.Draw(img)
    at = lambda x, y: ((x + 200) * k, (200 - y) * k)
    for x, y in dug[0][level]:
        d.rectangle([at(x, y + 1), at(x + 1, y)], fill=(176, 158, 130))
    for name, s in SHELL.items():
        if s["level"] == level:
            d.rectangle([at(s["x"] - HALF, s["y"] + HALF), at(s["x"] + HALF, s["y"] - HALF)], fill=(214, 198, 168), outline=(20, 16, 14), width=3)
            d.text((at(s["x"], s["y"])[0] - 3 * len(name), at(s["x"], s["y"])[1] - 5), name, fill=(20, 16, 14))
    for c in dug[1]:
        if level in c["levels"]:
            if c["kind"] == "ramp":
                d.line([at(c["x"], c["y"]), at(c["x2"], c["y2"])], fill=(90, 150, 220), width=5)
            top = level == c["levels"][0]
            x, y = at(c["x"], c["y"]) if top else at(c["x2"], c["y2"])
            d.ellipse([x - 8, y - 8, x + 8, y + 8], fill=(90, 150, 220))
            d.text((x + 10, y - 6), f"{c['kind']} {'down' if level == min(c['levels']) else 'up'}", fill=(190, 220, 255))
    for e in dug[2]:
        if e["level"] == level:
            x, y = at(e["x"], e["y"])
            d.ellipse([x - 9, y - 9, x + 9, y + 9], fill=(110, 210, 110))
            d.text((x - 24, y + 11), "daylight" if e["kind"] == "adit" else "cage up", fill=(190, 255, 190))
    d.text((12, 12), f"salt mine, level {level}", fill=(255, 255, 255))
    img.save(path, quality=90)


if __name__ == "__main__":
    dug, cover = dig(), cover_of()
    seen = reach(dug, cover)
    faults = lost(seen, dug)
    print("lost:", faults or "nothing")
    alone = []
    for i, link in enumerate(PLAN["links"]):
        one = dig(skip=i) if "--full" in sys.argv else None
        if one and lost(reach(one, cover), one):
            alone.append(f"{link['from']}-{link['to']}")
    if "--full" in sys.argv:
        print("only way:", alone or "no link")
    row = lambda items: "[\n" + ",\n".join(json.dumps(i) for i in items) + "\n]"
    levels = {str(n): [[round(v, 1) for v in w] for w in walls(dug[0][n], n)] for n in (1, 2, 3)}
    (HERE / "mine_galleries.json").write_text('{"walls": {\n' + ",\n".join(f'"{n}": {json.dumps(w)}' for n, w in levels.items())
                                              + '\n},\n"connectors": ' + row(dug[1]) + ',\n"exits": ' + row(dug[2]) + "\n}\n", "utf-8")
    if len(sys.argv) > 1 and sys.argv[1] != "--full":
        for n in (1, 2, 3):
            draw(dug, n, f"{sys.argv[1]}/level{n}.jpg")
    sys.exit(1 if faults or alone else 0)
