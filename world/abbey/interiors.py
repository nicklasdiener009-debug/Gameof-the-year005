"""What stands inside every building of the big map and the King's Road. Furniture goes against the walls, then into the
middle; the way from door to door (WAY metres) and every loot spot stay free. `python interiors.py` writes
interiors.json (the boxes) and checks that each building can be walked through and every piece walked up to."""
import json
import math
import random
import sys
from collections import deque
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import stage  # noqa: E402,F401
import shells  # noqa: E402
import rooms  # noqa: E402
import mineworks  # noqa: E402
from bigmap import DARK, PALE, design  # noqa: E402
from church import cog  # noqa: E402
from clutter import crate  # noqa: E402
from kit import beam, box, lathe, mark, pi, placed, turned  # noqa: E402
from shared import block, lantern  # noqa: E402
from village import barrel, sack, spar  # noqa: E402

WAY, THICK, BODY = 2.0, shells.THICK, .3
UP, FOOT, TOP = 3.0, .6, .8                # the upper floor's height; free ground at a stair's foot and at its head
FLOOR_OF = {"hall": "paving", "vault": "paving", "chapel": "paving", "tower": "paving", "ruin": "rubble", "stable": "thatch", "barn": "thatch"}


def straw(k):
    box("thatch", (1.4, 1.0, .55), (0, 0, .28), edge=.09)
    box("thatch", (.9, .7, .4), (.1, .05, .74), turned(0, 0, .3), edge=.08)


def trough(k):
    block(DARK, (-1.0, -.25, .25), (1.0, .25, .6))
    for x in (-.8, .8):
        block(DARK, (x - .06, -.25, 0), (x + .06, .25, .25))


def furnace(k):
    block("brick_fire", (-1.2, -.75, 0), (1.2, .75, 1.7))
    block("brick_fire", (-.5, -.4, 1.7), (.5, .6, 4.2))
    box("amber", (.7, .03, .55), (0, -.76, .65), edge=0)
    mark("light", (0, -1.3, 1.0), glow="fire", watts=160)


def moulds(k):
    for x, r in ((-.75, .42), (.25, .55)):
        lathe("rubble", [(r, 0), (r * .9, .5), (r * .5, 1.0), (r * .15, 1.15), (0, 1.15)], (x, 0, 0), sides=14)
    lathe("bronze", [(.3, 0), (.24, .1), (.2, .35), (.08, .46), (0, .47)], (.95, -.15, 0), sides=14)


def millstones(k):
    block(DARK, (-.9, -.9, 0), (.9, .9, .5))
    for z in (.5, .82):
        lathe("ashlar", [(.8, 0), (.8, .28), (.1, .3), (.1, 0)], (0, 0, z), sides=22)
    spar(DARK, (0, 0, 1.0), (0, 0, 3.6), .2, .2, 0, .012, out=(0, 1, 0))
    cog(PALE, 30, .06, .12, (0, 0, 3.5), spokes=8, fine=1)


def gears(k):
    for x, z, t in ((-.55, .75, 26), (.55, 1.25, 18), (.5, .4, 12)):
        cog("bronze", t, .055, .14, (x, .1, z), turned(pi / 2), spokes=6, fine=1)
    block(DARK, (-1.2, .18, 0), (1.2, .34, 1.9))


def stairs(k):
    """A steep stair along the wall up to the floor above, 2.4 m long."""
    for i in range(12):
        x = -1.2 + .2 * i
        block(DARK, (x, -.5, .24 * i), (x + .26, .5, .24 * i + .06))
    for y in (-.52, .52):
        beam(DARK, (-1.2, y, .1), (1.2, y, 2.9), .1, edge=.01)


def bench_work(k):
    rooms.table(0, 0, 2.0, .8, .9)
    mineworks.anvil(k) if k % 2 else box("iron_cast", (.4, .25, .3), (.5, 0, 1.08), edge=.03)
    for x in (-.7, -.3):
        box("iron_forged", (.08, .4, .05), (x, 0, .95), turned(0, 0, x * 2), edge=0)


def made(kind, *numbers):
    w, d, h = rooms.SIZES[kind](numbers)

    def put(k):
        rooms.MADE[kind](0, d / 2 if kind in ("shelves", "hearth") else 0, *numbers)
    return w, d, h, put


def casks(k):
    for i, x in enumerate((-.4, .4)):
        barrel((x, 0, 0), 0, r=.36, high=.9, turn=i + k)


def boxes_(k):
    crate((-.3, 0, 0), (.9, .8, .7), .06 * (k % 3), 0)
    crate((-.3, .02, .7), (.6, .6, .5), -.2, 0)
    crate((.55, 0, 0), (.6, .7, .55), -.1, 0)


def sacks(k):
    for x, y, z, t in ((-.3, 0, .2, .2), (.3, .05, .2, -.4), (0, 0, .55, .9)):
        sack((.65, .45, .4), (x, y, z), turned(0, 0, t), 0)


# name: (width along the wall, depth, height, make)
THINGS = {
    "hearth": made("hearth", 1.8), "shelves": made("shelves", 1.8, 4, 7), "bunk": made("bunk"), "chest": made("chest"),
    "table": made("table", 1.8, .9), "bench": made("bench", 1.6), "counter": made("counter", 2.4),
    "casks": (1.6, .8, .9, casks), "crates": (1.8, .9, 1.2, boxes_), "sacks": (1.3, .7, .8, sacks), "straw": (1.5, 1.1, .9, straw),
    "trough": (2.0, .55, .6, trough), "furnace": (2.4, 1.5, 4.2, furnace), "moulds": (2.4, 1.1, 1.15, moulds),
    "millstones": (1.9, 1.9, 3.6, millstones), "gears": (2.4, .7, 2.0, gears), "stairs": (2.6, 1.1, 2.9, stairs),
    "workbench": (2.2, .9, 1.2, bench_work), "anvil": (1.4, .8, .9, mineworks.anvil), "altar": (2.6, 1.2, 2.8, mineworks.altar),
}
# kind: (against the walls, in the order wanted; in the middle of the floor)
KINDS = {
    "house": (["hearth", "bunk", "shelves", "chest", "bunk", "casks"], ["table", "bench"]),
    "inn": (["hearth", "counter", "casks", "shelves", "casks", "stairs", "chest"], ["table", "bench", "table", "bench"]),
    "stable": (["straw", "trough", "straw", "trough", "sacks", "casks"], []),
    "barn": (["straw", "straw", "sacks", "crates", "straw", "sacks", "stairs"], ["straw"]),
    "shed": (["workbench", "crates", "casks", "sacks", "shelves"], []),
    "hut": (["hearth", "bunk", "chest", "casks"], ["table"]),
    "lodge": (["hearth", "shelves", "gears", "shelves", "chest", "bunk"], ["table", "table"]),
    "hall": (["furnace", "furnace", "moulds", "workbench", "crates", "anvil", "casks", "sacks", "moulds", "crates", "workbench"], ["anvil", "moulds", "crates", "casks"]),
    "depot": (["crates", "crates", "casks", "sacks", "crates", "shelves", "casks", "sacks"], ["crates", "crates"]),
    "vault": (["gears", "gears", "chest", "chest", "gears", "shelves", "chest", "gears"], ["table"]),
    "mill": (["sacks", "sacks", "stairs", "crates", "sacks", "shelves"], ["millstones"]),
    "chapel": (["altar", "bench", "bench", "bench", "bench", "bench", "chest"], ["bench", "bench"]),
    "ruin": (["crates", "sacks", "casks", "chest"], []),
    "tower": (["stairs", "gears", "gears", "workbench", "chest", "casks"], []),
    "watchtower": (["stairs", "bunk", "chest", "casks", "shelves"], ["table"]),
    "gatehouse": (["stairs", "bunk", "casks", "chest", "shelves", "hearth"], ["table"]),
}
# a place whose rooms have their own story: (kind, place) replaces the list of the kind
OWN = {
    ("house", "Bellfounders' Village"): (["furnace", "moulds", "hearth", "bunk", "shelves", "casks"], ["table"]),
    ("house", "Customs house"): (["counter", "shelves", "shelves", "chest", "crates", "shelves", "chest", "crates"], ["table", "bench", "table"]),
    ("chapel", "Keywinders' Graveyard"): (["altar", "shelves", "chest", "shelves", "bench", "bench", "bench"], []),
    ("shed", "Tinkers' Camp"): (["workbench", "gears", "anvil", "crates", "shelves"], []),
    ("shed", "Rail Yard"): (["crates", "casks", "gears", "workbench", "crates"], []),
    ("hut", "Toll bridge"): (["counter", "chest", "casks", "shelves"], []),
    ("hut", "Ferry Steps"): (["bench", "casks", "sacks", "chest"], []),
}


def buildings():
    """The buildings with a number where a place has several of a kind."""
    seen = {}
    for s in json.loads((HERE / "building_shells.json").read_text("utf-8")):
        if s["kind"] in ("chamber", "landmark"):
            continue
        kind = "watchtower" if s["kind"] == "tower" and s["w"] < 9 else s["kind"]
        key = (s["map"], s["place"], kind)
        seen[key] = seen.get(key, 0) + 1
        yield {**s, "kind": kind, "nr": seen[key]}


def spots_in(s):
    """Loot spots inside the building, from its middle."""
    rows = json.loads((HERE / "loot_spots.json").read_text("utf-8"))
    return [(r["x"] - s["x"], r.get("z", r.get("y")) - s["y"]) for r in rows
            if r["map"] == s["map"] and abs(r["x"] - s["x"]) < s["w"] / 2 and abs(r.get("z", r.get("y")) - s["y"]) < s["d"] / 2]


# what piles up in a building besides, the longer its walls the more; more floor, more in the middle
MORE = {"stable": ["straw", "sacks"], "barn": ["sacks", "straw"], "chapel": ["bench", "chest"], "house": ["sacks", "casks", "crates"],
        "vault": ["chest", "gears", "crates"], "tower": ["crates", "sacks", "casks"]}


def wanted(s):
    walls_, middle = OWN.get((s["kind"], s["place"]), KINDS[s["kind"]])
    more = MORE.get(s["kind"], ["crates", "casks", "sacks"])
    n = max(3, (s["w"] + s["d"] - 10) // 2)
    floor = max(0, (s["w"] * s["d"] - 60) // 30)
    return walls_ + [more[i % len(more)] for i in range(n)], middle + [more[i % len(more)] for i in range(floor if s["kind"] != "ruin" else 0)]


# kind: what stands upstairs (against the walls, in the middle)
ABOVE = {
    "inn": (["bunk", "bunk", "chest", "bunk", "shelves", "bunk", "chest", "bunk"], ["table", "bench"]),
    "barn": (["straw", "straw", "sacks", "straw", "crates", "straw", "sacks", "straw"], ["straw", "sacks"]),
    "mill": (["sacks", "sacks", "crates", "sacks", "casks", "sacks"], ["sacks", "crates"]),
    "tower": (["workbench", "gears", "gears", "chest", "gears", "shelves", "crates"], ["moulds", "table"]),
    "watchtower": (["bunk", "bunk", "chest", "casks", "shelves", "crates"], ["table", "bench"]),
    "gatehouse": (["bunk", "bunk", "chest", "casks", "shelves", "crates"], ["table", "bench"]),
}


def ends(t):
    """The free ground (foot, head) of a stair placed by `laid`."""
    _, x, y, turn, *_ = t
    ux, uy = round(math.cos(math.radians(turn))), round(math.sin(math.radians(turn)))
    out = []
    for far in (-(1.3 + FOOT / 2), 1.3 + TOP / 2):
        cx, cy, long = x + ux * far, y + uy * far, FOOT if far < 0 else TOP
        a, b = (long, 1.1) if ux else (1.1, long)
        out.append((cx - a / 2, cy - b / 2, cx + a / 2, cy + b / 2))
    return out


def upstairs(s):
    """(the stair, what stands above), or (None, [])."""
    stair = next((t for t in laid(s) if t[0] == "stairs"), None)
    if not stair:
        return None, []
    hole = tuple(stair[4:8])
    x0, y0, x1, y1 = ends(stair)[1]
    return stair, place(s, *ABOVE[s["kind"]], [hole, (x0 - .7, y0 - .7, x1 + .7, y1 + .7)])   # room to step off and turn


def laid(s):
    """(thing, x, y, turn, x0, y0, x1, y1) of a building, from its middle."""
    hw, hd = s["w"] / 2 - THICK / 2, s["d"] / 2 - THICK / 2
    taken = [(x - .5, y - .5, x + .5, y + .5) for x, y in spots_in(s)]
    taken.append((-WAY / 2, -hd, WAY / 2, hd) if "S" in s["doors"] else (-hw, -WAY / 2, hw, WAY / 2))
    wall_list, middle = wanted(s)
    return place(s, sorted(wall_list, key=lambda t: t != "stairs"), middle, taken)          # a stair takes its wall first


def place(s, wall_list, middle, taken):
    """`wall_list` against the walls and `middle` on the floor, keeping off the boxes in `taken`."""
    hw, hd = s["w"] / 2 - THICK / 2, s["d"] / 2 - THICK / 2
    ns = "S" in s["doors"]
    taken = list(taken)
    d_ = random.Random(f"{s['place']}{s['kind']}{s['nr']}")
    out = []

    def fits(box_, gap):
        x0, y0, x1, y1 = box_
        return (x0 >= -hw - .001 and x1 <= hw + .001 and y0 >= -hd - .001 and y1 <= hd + .001
                and not any(x0 < b[2] + gap and x1 > b[0] - gap and y0 < b[3] + gap and y1 > b[1] - gap for b in taken))

    def add(thing, x, y, turn, box_):
        taken.append(box_)
        out.append((thing, x, y, turn, *(round(v, 2) for v in box_)))
    # walls: far wall first (where the first and biggest thing is seen from a door), then round
    sides = ["W", "E", "N", "S"] if ns else ["N", "S", "E", "W"]
    d_.shuffle(sides)
    for thing in wall_list:
        w, d, h, _ = THINGS[thing]
        for side in sides:
            turn = {"N": 0, "S": 180, "E": -90, "W": 90}[side]
            a, b = (w, d) if side in "NS" else (d, w)
            run = hw - a / 2 if side in "NS" else hd - b / 2
            if run < 0:
                continue
            steps = [run - .2 * k for k in range(int(run * 10) + 1)]
            if d_.random() < .5:
                steps = [-u for u in steps]
            for u in steps:
                x, y = (u, (hd - b / 2) * (1 if side == "N" else -1)) if side in "NS" else ((hw - a / 2) * (1 if side == "E" else -1), u)
                box_ = (x - a / 2, y - b / 2, x + a / 2, y + b / 2)
                if thing == "stairs":
                    t = (thing, x, y, turn)
                    ok = fits(box_, .12) and all(fits(e, 0) for e in ends(t))
                else:
                    ok = fits(box_, .12)
                if ok:
                    add(thing, x, y, turn, box_)
                    if thing == "stairs":
                        taken.extend(ends((thing, x, y, turn)))
                    break
            else:
                continue
            sides.append(sides.pop(sides.index(side)))
            break
    for thing in middle:
        w, d, h, _ = THINGS[thing]
        turn = 0 if ns else 90
        a, b = (w, d) if ns else (d, w)
        places = sorted(((x / 4, y / 4) for x in range(int(-hw * 4), int(hw * 4) + 1) for y in range(int(-hd * 4), int(hd * 4) + 1)),
                        key=lambda p: (abs(p[0] if ns else p[1]) - 2.2) ** 2 + (p[1] if ns else p[0]) ** 2 / 4)
        for x, y in places:
            box_ = (x - a / 2, y - b / 2, x + a / 2, y + b / 2)
            if fits(box_, .1 if thing == "bench" else .55):
                add(thing, x, y, turn, box_)
                break
    return out


def walk(s, things, head=None):
    """What is wrong in walking one floor: 0.1 m cells, a body of BODY radius, from the first door, or from the
    head of the stair (`head`, a box)."""
    hw, hd = s["w"] / 2 - THICK / 2, s["d"] / 2 - THICK / 2
    k = 10

    def free(c):
        x, y = c[0] / k, c[1] / k
        in_door = any(abs(x if side in "SN" else y) <= shells.DOOR / 2 - BODY and abs(abs(y if side in "SN" else x) - (hd if side in "SN" else hw)) <= 1
                      for side in s["doors"])
        if head:
            in_door = False
        if not in_door and (abs(x) > hw - BODY or abs(y) > hd - BODY):
            return False
        return not any(t[4] - BODY < x < t[6] + BODY and t[5] - BODY < y < t[7] + BODY for t in things)
    door = {"S": (0, -hd), "N": (0, hd), "W": (-hw, 0), "E": (hw, 0)}
    start = tuple(round(v * k) for v in (((head[0] + head[2]) / 2, (head[1] + head[3]) / 2) if head else door[s["doors"][0]]))
    seen, queue = {start}, deque([start])
    while queue:
        x, y = queue.popleft()
        for n in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
            if n not in seen and free(n):
                seen.add(n)
                queue.append(n)
    faults = [] if free(start) else ["no room at the head of the stair"]
    faults += [f"door {side} shut off" for side in s["doors"] if not head and tuple(round(v * k) for v in door[side]) not in seen]
    reach = BODY + .45
    faults += [f"{t[0]} out of reach" for t in things
               if not any(t[4] - reach < x / k < t[6] + reach and t[5] - reach < y / k < t[7] + reach for x, y in seen)]
    return faults


def dress(s):
    """A rug, grit and straw on the floor, a lamp on two walls: nothing a body would feel."""
    d_ = random.Random(f"{s['place']}{s['kind']}{s['nr']}dress")
    hw, hd = s["w"] / 2 - THICK / 2, s["d"] / 2 - THICK / 2
    if s["kind"] in ("house", "hut", "lodge", "inn", "chapel", "gatehouse", "watchtower"):
        a, b = (1.6, min(3.0, 2 * hd - 1)) if "S" in s["doors"] else (min(3.0, 2 * hw - 1), 1.6)
        box("leather", (a, b, .02), (0, 0, .012), edge=0)
        box("thatch", (a - .3, b - .3, .022), (0, 0, .014), edge=0)
    for _ in range(int(s["w"] * s["d"])):
        x, y, r = d_.uniform(-hw, hw), d_.uniform(-hd, hd), d_.uniform(.04, .13)
        box(d_.choice(("thatch", "rubble", PALE)), (r * 2.2, r * .5, .02), (x, y, .012), turned(0, 0, d_.random() * 6), edge=0)
    for x in (-hw + .25, hw - .25):
        lantern((x, 0 if "S" in s["doors"] else hd * .5, 1.35), 1, watts=25)


def cut_above(s):
    """The upper floor: its boards round the stair hole, walls at 1.5 m, the stair coming up."""
    stair, things = upstairs(s)
    hw, hd = s["w"] / 2, s["d"] / 2
    x0, y0, x1, y1 = stair[4:8]
    for a, b, c, d in ((-hw, -hd, x0, hd), (x1, -hd, hw, hd), (x0, -hd, x1, y0), (x0, y1, x1, hd)):
        if c - a > .01 and d - b > .01:
            block(PALE, (a, b, -.2), (c, d, 0), leave="")
    solid, _ = shells.walls({**s, "x": 0, "y": 0, "doors": []})
    surface = {"barn": "oak", "inn": "lime"}.get(s["kind"], "rubble")
    for a, b, c, d in solid:
        block(surface, (a, b, 0), (c, d, 1.5))
    with placed((0, 0, -UP + .1)), mineworks.at(stair[1], stair[2], stair[3]):
        THINGS["stairs"][3](0)
    for k, (thing, x, y, turn, *_) in enumerate(things):
        with mineworks.at(x, y, turn):
            THINGS[thing][3](k + 1)


def cut(s):
    """The building with walls at 1.5 m and no roof, furnished."""
    solid, _ = shells.walls({**s, "x": 0, "y": 0})
    block(FLOOR_OF.get(s["kind"], PALE), (-s["w"] / 2, -s["d"] / 2, -.25), (s["w"] / 2, s["d"] / 2, 0), leave="d")
    surface = {"hall": "brick_fire", "shed": "oak", "barn": "oak", "house": "lime", "inn": "lime"}.get(s["kind"], "rubble")
    for x0, y0, x1, y1 in solid:
        block(surface, (x0, y0, 0), (x1, y1, 1.5))
    dress(s)
    for k, (thing, x, y, turn, *_) in enumerate(laid(s)):
        with mineworks.at(x, y, turn):
            THINGS[thing][3](k)


def name_of(s):
    place = "".join(c for c in s["place"].lower().replace(" ", "_") if c.isalnum() or c == "_")
    return f"int_{place}_{s['kind']}" + (f"_{s['nr']}" if s["nr"] > 1 else "")


for building in buildings():
    def make(level, s=building):
        cut(s)
    make.__name__ = name_of(building)
    design(make)
    if building["kind"] in ABOVE:
        def make_up(level, s=building):
            cut_above(s)
        make_up.__name__ = name_of(building) + "_upper"
        design(make_up)

if __name__ == "__main__":
    rows, faults, short = [], [], 0
    for s in buildings():
        things = laid(s)
        short += len(sum(wanted(s), [])) - len(things)
        faults += [f"{name_of(s)}: {f}" for f in walk(s, things)]
        world = lambda floor: [[t[0], round(s["x"] + t[4], 2), round(s["y"] + t[5], 2), round(s["x"] + t[6], 2), round(s["y"] + t[7], 2), THINGS[t[0]][2]] for t in floor]
        rows.append({"map": s["map"], "place": s["place"], "kind": s["kind"], "nr": s["nr"], "cover": world(things)})
        if s["kind"] in ABOVE:
            stair, above = upstairs(s)
            if not stair:
                faults.append(f"{name_of(s)}: no stair")
                continue
            faults += [f"{name_of(s)} upstairs: {f}" for f in walk(s, above + [stair], head=ends(stair)[1])]
            rows[-1].update(up=UP, stair=[stair[1] + s["x"], stair[2] + s["y"], stair[3]], upper=world(above))
    (HERE / "interiors.json").write_text("[\n" + ",\n".join(json.dumps(r) for r in rows) + "\n]\n", "utf-8")
    print(len(rows), "buildings,", sum("upper" in r for r in rows), "upper floors,", sum(len(r["cover"]) + len(r.get("upper", ())) for r in rows), "pieces,", short, "wanted pieces did not fit")
    print("faults:", faults or "none")
    sys.exit(1 if faults else 0)
