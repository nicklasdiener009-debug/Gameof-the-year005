"""The salt mine's chambers: rock walls exactly where the shells stand, and in each chamber what its name promises.
Furniture keeps off the two ways through the middle and off every loot spot; its boxes go to mine_cover.json."""
import json
import math
import random
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import stage  # noqa: E402,F401
import shells  # noqa: E402
import rooms  # noqa: E402
from bigmap import DARK, PALE, design  # noqa: E402
from church import cog  # noqa: E402
from clutter import crate  # noqa: E402
from kit import beam, box, lathe, mark, pi, placed, turned  # noqa: E402
from mine import crag, crystals  # noqa: E402
from shared import block, lantern  # noqa: E402
from village import barrel, sack, spar  # noqa: E402

PIECES = stage.PIECES
HIGH = {"Winding hall": 13.0}                  # the headframe stands 12 m; every other chamber 6.6 to the ceiling


def at(x, y, turn=0):
    return placed((x, y, 0), turned(0, 0, math.radians(turn)))


def ready(name):
    def put(k):
        PIECES[name](0)
    return put


def furn(kind, *numbers):
    def put(k):
        rooms.MADE[kind](0, 0, *numbers)
    return put


def barrels(k):
    for i, (x, y) in enumerate(((0, 0), (.75, .1), (.3, .7))):
        barrel((x - .35, y - .3, 0), 0, r=.33, high=.8, turn=i + k)


def stall(k):
    for s in (-1, 1):
        for y in (-1.4, 1.4):
            spar(DARK, (s * 1.3, y, 0), (s * 1.3, y, 1.5), .16, .16, 0, .012, out=(0, 1, 0))
        for z in (.7, 1.3):
            spar(PALE, (s * 1.3, -1.4, z), (s * 1.3, 1.4, z), .1, .14, 0, .008)
    box("thatch", (2.2, 1.2, .18), (0, .6, .09), edge=.06)
    box(DARK, (1.8, .4, .35), (0, -1.2, .7), edge=.02)


def anvil(k):
    block(DARK, (-.35, -.35, 0), (.35, .35, .55))
    box("iron_forged", (1.0, .34, .26), (0, 0, .7), edge=.03)
    lathe("iron_forged", [(.15, 0), (0, .45)], (.5, 0, .72), turned(0, pi / 2), sides=10)


def pillar(k):
    crag("salt", (0, 0, 3.2), (2.2, 2.2, 7.0), 0, 40 + k)
    crystals((1.1, -.8, 0), 0, 3 + k, 2.0)


def cluster(k):
    for i in range(4):
        crystals((math.cos(i * 1.7) * .8, math.sin(i * 1.7) * .8, 0), 0, 60 + i + k, 3.2 - .4 * i)
    mark("light", (0, 0, 1.6), glow="pale_glow", watts=120)


def altar(k):
    block("ashlar", (-1.2, -.5, 0), (1.2, .5, 1.0))
    lathe("bronze", [(.7, 0), (.7, .1), (.6, .1), (.6, 0)], (0, .3, 2.0), turned(pi / 2), sides=28)
    lathe("lime", [(.6, 0), (0, .02)], (0, .3, 2.0), turned(pi / 2), sides=28)
    for long, a in ((.45, -.73), (.3, -.06)):
        beam("iron_forged", (0, .24, 2.0), (long * math.sin(a), .24, 2.0 + long * math.cos(a)), .05, edge=0)
    for x in (-.9, .9):
        rooms.candle(x, 0, 1.0)


def lamps(k):
    rooms.shelves(0, .3, 2.6, 4, 21 + k)
    for x in (-.9, 0, .9):
        lantern((x, -.25, 1.25), 0, watts=25)


def cage(k):
    for x in (-1.1, 1.1):
        for y in (-1.1, 1.1):
            spar("iron_forged", (x, y, 0), (x, y, 5.5), .14, .14, 0, .01, out=(0, 1, 0))
    for z in (.1, 2.4):
        block(PALE, (-1.15, -1.15, z), (1.15, 1.15, z + .12))
    cog("iron_cast", 24, .1, .3, (0, 0, 5.6), turned(pi / 2), spokes=6, fine=1)


def spoil(k):
    PIECES["rubble_heap"](0)


# name: (width, depth, height, make)
THINGS = {
    "cart": (2.0, 1.4, 1.2, ready("ore_cart")), "crates": (1.8, 1.8, 1.4, ready("crate_stack")), "row": (2.4, 1.2, 1.1, ready("barrel_row")),
    "rubble": (3.0, 3.0, 1.0, spoil), "winch": (4.0, 4.0, 2.5, ready("winch_house")), "pump": (4.4, 2.6, 3.4, ready("brine_wheel")),
    "head": (7.0, 6.0, 12.0, ready("headframe")), "stall": (2.8, 3.0, 1.5, stall), "anvil": (1.4, .8, .9, anvil),
    "hearth": (2.6, 1.0, 2.6, furn("hearth", 2.2)), "table": (2.2, 1.0, .85, furn("table", 2.2)), "bench": (2.0, .4, .5, furn("bench", 2.0)),
    "bunk": (2.0, 1.0, 1.8, furn("bunk")), "shelves": (2.6, .7, 2.0, furn("shelves", 2.6, 4, 5)), "chest": (1.1, .7, .8, furn("chest")),
    "barrels": (1.6, 1.4, .9, barrels), "pillar": (2.4, 2.4, 6.5, pillar), "cluster": (2.4, 2.4, 1.8, cluster), "altar": (2.6, 1.2, 2.8, altar),
    "lamps": (2.8, .8, 2.0, lamps), "cage": (2.5, 2.5, 5.8, cage),
}
# chamber name: what stands in it, in the order of its sixteen places
WANTED = {
    "Stables": ["stall"] * 6 + ["barrels", "crates", "cart"], "Smithy": ["hearth", "anvil", "anvil", "table", "barrels", "crates", "cart"],
    "Tally office": ["table", "table", "shelves", "shelves", "bench", "bench", "chest", "barrels"],
    "Chapel": ["altar"] + ["bench"] * 8, "Rope store": ["shelves", "shelves", "row", "barrels", "crates", "shelves", "row"],
    "Bunkhouse": ["bunk"] * 8 + ["table", "bench", "chest"], "Winding hall": ["head", "winch", "cart", "crates", "row"],
    "Brine works": ["pump", "pump", "row", "barrels", "cluster"], "Lamp room": ["lamps"] * 4 + ["table", "barrels", "crates"],
    "Pick store": ["shelves", "shelves", "crates", "crates", "table", "cart"], "Old face": ["rubble", "rubble", "rubble", "cart", "cluster", "crates"],
    "Pump room": ["pump", "winch", "row", "barrels"], "Cart junction": ["cart"] * 5 + ["crates", "rubble"],
    "Shaft foot": ["cage", "winch", "cart", "crates", "barrels"], "Salt cathedral": ["pillar"] * 8 + ["altar", "cluster"],
    "Drowned gallery": ["cluster", "cart", "rubble", "crates", "barrels", "cluster"],
    "Master's strongroom": ["chest", "chest", "shelves", "shelves", "table", "lamps", "crates"],
    "Crystal cave": ["cluster"] * 9 + ["pillar"] * 2,
}
ADIT = ["cart", "crates", "rubble", "barrels", "cluster", "cart", "row"]
# Off the ways through the middle (|x| or |y| under 1.6 m stays free).
PLACES = [(sx * x, sy * y) for x, y in ((5.2, 5.2), (8.2, 4.4), (4.4, 8.2), (8.3, 8.3)) for sx, sy in ((-1, 1), (1, -1), (1, 1), (-1, -1))]


def fill(name):
    """What every worked chamber has lying about besides."""
    if name in ("Crystal cave", "Salt cathedral", "Master's strongroom", "Chapel"):
        return ["rubble", "cluster"]
    return ["crates", "barrels", "rubble", "row", "cart", "crates"]


def ways(shell):
    """Cart rails from every way out to the middle, flat enough to walk over, and grit along the walls."""
    for side in shell["doors"]:
        with at(0, 0, {"S": 0, "N": 180, "W": -90, "E": 90}[side]):
            for x in (-.45, .45):
                box("iron_forged", (.08, 11.0, .07), (x, -5.5, .09), edge=0)
            for k in range(16):
                box(DARK, (1.4, .22, .06), (0, -10.6 + .7 * k, .03), edge=.01)
    d = random.Random(shell["place"] + "grit")
    for _ in range(140):
        u, v = d.uniform(-10.4, 10.4), d.choice((-1, 1)) * (10.4 - abs(d.gauss(0, 1.1)))
        x, y = (u, v) if d.random() < .5 else (v, u)
        if abs(x) > 1.6 and abs(y) > 1.6:
            r = d.uniform(.08, .3)
            box("salt" if shell["level"] == 3 else "rock", (r, r * 1.3, r * .7), (x, y, r * .2), turned(d.random(), d.random(), d.random() * 6), edge=0)


def spots_of(name):
    rows = json.loads((HERE / "loot_spots.json").read_text("utf-8"))
    return [r for r in rows if r["map"] == "salt_mine" and r["place"] == name]


def laid(shell):
    """(thing, x, y, turn, w, d, h) of a chamber, from its middle."""
    name = shell["place"]
    taken = [(r["x"] - shell["x"], r["z"] - shell["y"]) for r in spots_of(name)]
    spots = list(PLACES)
    random.Random(name).shuffle(spots)
    out = []
    for thing in WANTED.get(name, ADIT) + fill(name):
        w, d, h, _ = THINGS[thing]
        for x, y in spots:
            turn = (0 if y > 0 else 180) if abs(y) >= abs(x) else (-90 if x > 0 else 90)
            a, b = (w, d) if turn in (0, 180) else (d, w)
            x_ = max(-10.3 + a / 2, min(10.3 - a / 2, x))
            y_ = max(-10.3 + b / 2, min(10.3 - b / 2, y))
            if (abs(x_) - a / 2 < 1.3 or abs(y_) - b / 2 < 1.3) and thing != "head":
                continue
            if any(abs(x_ - p) < a / 2 + .9 and abs(y_ - q) < b / 2 + .9 for p, q in taken):
                continue
            if any(abs(x_ - o[1]) < (a + o[4]) / 2 + .2 and abs(y_ - o[2]) < (b + o[5]) / 2 + .2 for o in out):
                continue
            out.append((thing, x_, y_, turn, a, b, h))
            spots.remove((x, y))
            break
    return out


def chamber(shell):
    """Floor, rock walls on the shell's walls, timber at every way out, the furniture and its lamps."""
    block("salt" if shell["level"] == 3 else "rock", (-11.3, -11.3, -.3), (11.3, 11.3, 0), leave="d")
    solid, _ = shells.walls({**shell, "x": 0, "y": 0})
    d = random.Random(shell["place"])
    face_ = "salt" if shell["level"] == 3 else "rock"
    for x0, y0, x1, y1 in solid:
        wide, deep = x1 - x0, y1 - y0
        n = max(1, round(max(wide, deep) / 2.6))
        for k in range(n):
            u = (k + .5) / n
            x, y = (x0 + wide * u, (y0 + y1) / 2) if wide > deep else ((x0 + x1) / 2, y0 + deep * u)
            high = HIGH.get(shell["place"], 6.6) + .8 + d.random() * .8
            crag(face_, (x, y, high / 2), (wide / n + .2 if wide > deep else 1.0, deep / n + .2 if deep >= wide else 1.0, high), 0, d.randrange(999))
            if k % 3 == 1:
                crystals((x * .93, y * .93, 0), 0, d.randrange(999), 1.6)
    for side in shell["doors"]:
        with at(0, 0, {"S": 0, "N": 180, "W": -90, "E": 90}[side]):
            for s in (-1, 1):
                spar(DARK, (s * 1.15, -10.45, 0), (s * 1.05, -10.45, 3.0), .3, .3, 0, .02, out=(0, 1, 0))
            spar(DARK, (-1.45, -10.45, 3.1), (1.45, -10.45, 3.1), .3, .34, 0, .02)
            lantern((1.35, -10.1, 2.4), 1, watts=60)
            top = HIGH.get(shell["place"], 6.6) + 1.2
            crag(face_, (0, -11, (3.4 + top) / 2), (2.9, 1.0, top - 3.4), 0, d.randrange(999))
    ways(shell)
    for k, (thing, x, y, turn, *_) in enumerate(laid(shell)):
        with at(x, y, turn):
            THINGS[thing][3](k)
    mark("light", (0, 0, 5.0), glow="amber", watts=900 if shell["level"] < 3 else 450)


def chambers():
    return [s for s in shells.mine_rooms()]


def scene_name(name):
    return "mine_" + "".join(c for c in name.lower().replace(" ", "_") if c.isalnum() or c == "_")


for shell_ in chambers():
    def make(level, shell=shell_):
        chamber(shell)
        for r in spots_of(shell["place"]):
            if r["piece"] in PIECES:
                with at(r["x"] - shell["x"], r["z"] - shell["y"], r["turn"]):
                    PIECES[r["piece"]](0)
    make.__name__ = scene_name(shell_["place"])
    design(make)

if __name__ == "__main__":
    rows = [{"place": s["place"], "level": s["level"], "cover": [[t, round(s["x"] + x - a / 2, 2), round(s["y"] + y - b / 2, 2), round(s["x"] + x + a / 2, 2), round(s["y"] + y + b / 2, 2), h]
                                                                  for t, x, y, _, a, b, h in laid(s)]} for s in chambers()]
    (HERE / "mine_cover.json").write_text("[\n" + ",\n".join(json.dumps(r) for r in rows) + "\n]\n", "utf-8")
    for r, s in zip(rows, chambers()):
        short = len(WANTED.get(s["place"], ADIT) + fill(s["place"])) - len(r["cover"])
        if short:
            print(s["place"], "without", short, "of its things")
    print(sum(len(r["cover"]) for r in rows), "things in", len(rows), "chambers")
