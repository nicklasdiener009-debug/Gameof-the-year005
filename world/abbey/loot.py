"""Loot containers and lively set pieces of the extraction maps, and what each place gets.

Containers carry the loot tier of content/extra/loot.json (1..5): the richer, the more it shows from afar. A set piece
tells what happened at a place and gives cover. Sizes are rough collision boxes (width, depth, height; None stops nobody).
`python loot.py` writes loot_places.json from the three maps' own place lists."""
import json
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.modules.setdefault("loot", sys.modules[__name__])
import stage  # noqa: E402,F401
from clutter import broken_cart, crate  # noqa: E402
from kit import beam, box, lathe, mark, pi, placed, turned  # noqa: E402
from mine import crystals  # noqa: E402
from shared import face, lantern  # noqa: E402
from stage import piece  # noqa: E402
from village import barrel, blob, sack, spar  # noqa: E402

DARK, PALE = "oak_dark", "oak"
ANY = (200000, 200000, 200000, 200000)          # concept pieces: limits come when they are cut into game pieces
SIZES = {}


def thing(size):
    def keep(make):
        SIZES[make.__name__] = size
        return piece(tris=ANY)(make)
    return keep


def coins(x, y, z, n, spread=.15):
    for k in range(n):
        lathe("brass", [(0, 0), (.035, 0), (.035, .012), (0, .012)], (x + spread * math.sin(k * 2.4) * (k % 5) / 4, y + spread * math.cos(k * 2.4) * (k % 3) / 2, z + .004 * (k % 4)), sides=10)


@thing((1.3, .9, .9))
def loot_sacks(level):
    """Tier 1: a heap of sacks and a basket."""
    for x, y, z, t in ((-.35, .05, .2, .2), (.3, .1, .2, -.4), (0, -.1, .55, .9)):
        sack((.65, .45, .4), (x, y, z), turned(0, 0, t), 0)
    lathe(PALE, [(.16, 0), (.24, .26), (.26, .28), (.22, .28)], (.42, -.3, 0), sides=14)


@thing((1.2, .9, .8))
def loot_crate(level):
    """Tier 2: a supply crate, its lid pushed off."""
    crate((0, 0, 0), (1.0, .7, .7), .05, 0)
    with placed((.45, .1, .62), turned(0, .9, .05)):
        box(PALE, (.8, .72, .05), (0, 0, 0), edge=.008)


@thing((1.1, .65, .85))
def loot_chest(level):
    """Tier 3: an iron-bound chest, open, coin showing."""
    box(DARK, (1.0, .6, .45), (0, 0, .225), edge=.02)
    for a in (-.38, 0, .38):
        box("iron_forged", (.07, .63, .47), (a, 0, .235), edge=.005)
    with placed((0, .3, .46), turned(-1.25)):
        box(DARK, (1.0, .6, .1), (0, -.3, .05), edge=.02)
    face("iron_cast", (-.46, -.26, .452), (.46, -.26, .452), (.46, .26, .452), (-.46, .26, .452))
    coins(0, -.05, .456, 30, .3)
    mark("light", (0, -.2, .75), glow="amber", watts=4)


@thing((1.4, .7, 1.9))
def loot_cabinet(level):
    """Tier 4: a clockmaker's cabinet of drawers: machine parts and drawings."""
    box(DARK, (1.3, .55, 1.6), (0, 0, .85), edge=.02)
    box(PALE, (1.45, .65, .1), (0, 0, 1.7), edge=.02)
    for i in range(4):
        for k in range(4):
            x, z, out = -.45 + .3 * i, .25 + .34 * k, .2 if (i, k) == (2, 1) else 0
            box(PALE, (.27, .03 + out, .3), (x, -.29 - out / 2, z), edge=.006)
            box("brass", (.05, .03, .03), (x, -.32 - out, z), edge=0)
    lathe("bronze", [(.2, 0), (.2, .03), (.15, .03), (.15, 0)], (0, -.02, 1.98), turned(pi / 2), sides=24)
    for long, a in ((.13, -.73), (.09, -.06)):
        beam("iron_forged", (0, -.05, 1.98), (long * math.sin(a), -.05, 1.98 + long * math.cos(a)), .016, .008, edge=0)


@thing((1.9, 1.2, 1.3))
def loot_strongroom(level):
    """Tier 5: the master's strongbox on its step, lit, seen from across a room."""
    box("stone_cut", (1.8, 1.1, .2), (0, 0, .1), edge=.03)
    box("iron_cast", (1.3, .8, .7), (0, 0, .55), edge=.05)
    for a in (-.5, -.17, .17, .5):
        box("brass", (.08, .84, .74), (a, 0, .56), edge=.008)
    lathe("brass", [(.22, 0), (.22, .05), (.14, .06), (0, .06)], (0, -.41, .55), turned(pi / 2), sides=24)
    for k in range(8):
        a = k * pi / 4
        beam("iron_forged", (0, -.47, .55), (.2 * math.cos(a), -.47, .55 + .2 * math.sin(a)), .02, edge=0)
    coins(-.62, -.45, .2, 24, .2), coins(.6, -.47, .2, 16, .18)
    for s in (-1, 1):
        lantern((s * .8, .3, 1.15), 0, watts=25)
        beam("iron_forged", (s * .8, .3, .2), (s * .8, .3, 1.03), .035, edge=0)


@thing((3.2, 2.6, 2.0))
def camp_tent(level):
    """A raiders' camp: a leather tent, a fire that still burns, a rack and their packs."""
    for s in (-1, 1):
        face("leather", *[(-1.6, s * 1.1, 0), (.2, s * 1.1, 0), (.2, 0, 1.6), (-1.6, 0, 1.6)][::-s])
        face("rope", *[(-1.6, s * 1.08, 0), (.2, s * 1.08, 0), (.2, 0, 1.57), (-1.6, 0, 1.57)][::s])
    for x in (-1.6, .2):
        beam(PALE, (x, 0, 0), (x, 0, 1.75), .06, edge=0)
    for k in range(9):
        a = k * 2 * pi / 9
        blob("rubble", (.2, .16, .12), (1.3 + .4 * math.cos(a), .4 * math.sin(a), .04), turned(0, 0, a), 1, square=.6, rough=.02, sides=(7, 4))
    for r, h in ((.16, .5), (.09, .7), (.11, .35)):
        lathe("fire", [(r, 0), (r * .7, h * .4), (0, h)], (1.3 + r - .12, r * .5, .06), sides=7)
    mark("light", (1.3, 0, .8), glow="amber", watts=110)
    for y in (-1.2, -.5):
        beam(DARK, (.8, y, 0), (.8, y, 1.1), .07, edge=0)
    beam(DARK, (.8, -1.25, 1.05), (.8, -.45, 1.05), .05, edge=0)
    for k in range(3):
        box("leather", (.04, .16, .45), (.8, -1.05 + .2 * k, .8), edge=0)
    sack((.6, .4, .3), (.6, 1.0, .15), turned(0, 0, .5), 0)


@thing((3.6, 2.6, 1.4))
def spilled_cart(level):
    """A cart that tipped and lost its load: a chest burst open on the road."""
    broken_cart(0)
    with placed((.9, -1.0, 0), turned(0, 0, .5)):
        loot_chest(0)
    coins(1.5, -1.3, .01, 40, .45)
    for x, y in ((-1.4, -1.0), (-.9, -1.2)):
        barrel((x, y, 0), 0, r=.25, high=.55, turn=x)


@thing((3.4, 1.6, 2.7))
def trade_stall(level):
    """A trader's stall: counter with wares, a cloth roof on four posts."""
    box(PALE, (3.0, .9, .1), (0, 0, 1.0), edge=.01)
    for k in range(9):
        box(PALE, (.31, .04, .9), (-1.36 + .34 * k, -.42, .48), edge=.006)
    for x in (-1.55, 1.55):
        for y, h in ((-.55, 2.3), (.55, 2.65)):
            beam(DARK, (x, y, 0), (x, y, h), .09, edge=0)
    for k in range(8):
        a, b = -1.7 + .425 * k, -1.7 + .425 * (k + 1)
        face("leather" if k % 2 else "rope", (a, -.8, 2.22), (b, -.8, 2.22), (b, .65, 2.68), (a, .65, 2.68))
        face("leather" if k % 2 else "rope", (a, -.8, 2.22), (a, -.82, 2.0), ((a + b) / 2, -.82, 1.9), (b, -.82, 2.0), (b, -.8, 2.22))
    for k in range(6):
        x = -1.2 + .46 * k
        lathe("brick_fire" if k % 2 else "copper", [(0, 0), (.1, 0), (.13, .09), (.07, .2), (.08, .23)], (x, -.05 + .2 * (k % 3 - 1), 1.05), sides=12)
    lantern((1.3, -.5, 1.9), 0, watts=30)


@thing((2.6, 2.0, 1.9))
def beast_cage(level):
    """A cage that something broke out of: two bars bent wide, straw and bones."""
    box(DARK, (2.4, 1.8, .14), (0, 0, .07), edge=.02)
    box(DARK, (2.5, 1.9, .12), (0, 0, 1.84), edge=.02)
    for k in range(11):
        x = -1.15 + .23 * k
        for y in (-.85, .85):
            if y < 0 and 4 <= k <= 6:
                out = -.5 if k == 5 else -.25
                beam("iron_forged", (x, y, .14), (x + .25 * (k - 5), y + out, .8), .035, edge=0)
                beam("iron_forged", (x + .25 * (k - 5), y + out, .8), (x + .35 * (k - 5), y + out - .1, 1.1), .035, edge=0)
                beam("iron_forged", (x, y, 1.78), (x, y, 1.45), .035, edge=0)
            else:
                beam("iron_forged", (x, y, .14), (x, y, 1.78), .035, edge=0)
    for x in (-1.18, 1.18):
        for k in range(1, 7):
            beam("iron_forged", (x, -.85 + .24 * k, .14), (x, -.85 + .24 * k, 1.78), .035, edge=0)
    for k in range(40):
        a = k * 2.4
        beam("thatch", (math.sin(a) * (k % 7) / 7, math.cos(a) * (k % 5) / 8, .15), (math.sin(a) * (k % 7) / 7 + .25 * math.cos(a * 3), math.cos(a) * (k % 5) / 8 + .25 * math.sin(a * 3), .17), .015, edge=0)
    for k in range(6):
        beam("lime", (-.8 + .1 * k, .3 - .12 * (k % 3), .18), (-.55 + .1 * k, .2 + .09 * (k % 4), .18), .035, edge=0)


@thing((1.4, 1.4, 3.6))
def gallows_post(level):
    """A crossroad post: arms that point three ways and a lantern cage, a landmark from far off."""
    blob("rubble", (1.3, 1.3, .5), (0, 0, .1), None, 0, square=.6, rough=.05, sides=(16, 9))
    spar(DARK, (0, 0, 0), (0, 0, 3.6), .24, .24, 0, .02, out=(0, 1, 0))
    for z, a in ((2.3, 0), (2.65, 2.2), (3.0, 4.1)):
        with placed((0, 0, z), turned(0, 0, a)):
            box(PALE, (1.0, .06, .22), (.55, 0, 0), edge=.01)
    spar(DARK, (0, 0, 3.45), (0, -1.0, 3.45), .14, .14, 0, .01)
    beam("iron_forged", (0, -.9, 3.4), (0, -.9, 2.95), .02, edge=0)
    lantern((0, -.9, 2.75), 0, watts=60)


@thing((1.6, 1.0, 1.0))
def ore_cart(level):
    """A salt cart on a short length of rail, heaped."""
    for y in (-.35, .35):
        spar("iron_forged", (-1.3, y, .06), (1.3, y, .06), .05, .08, 0, 0)
    for k in range(5):
        spar(DARK, (-1.1 + .55 * k, -.55, .025), (-1.1 + .55 * k, .55, .025), .16, .05, 0, .005)
    box(DARK, (1.3, .9, .55), (0, 0, .6), edge=.03)
    for x in (-.45, .45):
        box("iron_forged", (.07, .94, .58), (x, 0, .6), edge=0)
        for y in (-.42, .42):
            lathe("iron_cast", [(0, 0), (.19, 0), (.19, .07), (0, .07)], (x, y + (.035 if y > 0 else .035), .27), turned(pi / 2), sides=16)
    crystals((0, 0, .85), 0, 4, 1.2)


SETS = ("camp_tent", "spilled_cart", "trade_stall", "beast_cage", "gallows_post", "ore_cart")
TIERS = ("loot_sacks", "loot_crate", "loot_chest", "loot_cabinet", "loot_strongroom")

# The places of the big map (names from the world plan's places.json): richest container's tier, how many, set pieces.
BIG = {
    "Sunken Abbey": (5, 14, ("camp_tent",)), "The Fallen Hand": (3, 6, ("spilled_cart",)), "Tolling Tower": (4, 6, ("camp_tent",)),
    "Drowned Foundry": (4, 10, ("ore_cart", "ore_cart")), "Hanging Market": (3, 10, ("trade_stall", "trade_stall", "trade_stall")),
    "Sleeping Giant": (5, 4, ("camp_tent",)), "Rail Yard": (3, 8, ("ore_cart", "spilled_cart")), "Gear Vault": (5, 3, ()),
    "Pendulum Cut": (2, 3, ()), "Dial Mere": (4, 4, ()), "Bellfounders' Village": (3, 9, ("trade_stall", "spilled_cart")),
    "Toll Bridge Inn": (3, 8, ("spilled_cart", "trade_stall")), "Orrery Hill": (4, 3, ("camp_tent",)), "Charcoal Woods": (2, 6, ("camp_tent",)),
    "Broken Aqueduct": (2, 3, ()), "Keywinders' Graveyard": (3, 6, ()), "Salt Caves": (2, 4, ("ore_cart",)),
    "Gallows Crossroad": (2, 2, ("gallows_post", "spilled_cart")), "Hour Stones": (2, 2, ()), "Leaning Mill": (2, 4, ("spilled_cart",)),
    "Beast Pens": (3, 4, ("beast_cage", "beast_cage", "beast_cage")), "Watch Ruin": (2, 2, ("camp_tent",)),
    "Tinkers' Camp": (2, 4, ("camp_tent", "trade_stall")), "Ferry Steps": (1, 3, ("spilled_cart",)),
}
ROAD = {"Farm": ("spilled_cart",), "Watchtower": ("camp_tent",), "Toll bridge": ("trade_stall", "gallows_post"), "Chapel": (),
        "Mill": ("spilled_cart",), "Customs house": (), "Inn yard": ("trade_stall", "spilled_cart"), "Camp": ("camp_tent", "beast_cage"),
        "Gatehouse": ("gallows_post",)}


def spread(best, count):
    """One of the best; the rest mostly two tiers and one tier below it."""
    out = [best]
    for k in range(1, count):
        out.append(max(1, best - (1, 2, 2, 3)[k % 4]))
    return {TIERS[t - 1]: out.count(t) for t in sorted(set(out))}


def places():
    plans = HERE.parents[1] / "docs/plan/world-art/expeditions"
    road = json.loads((plans / "kings-road.json").read_text("utf-8"))
    mine = json.loads((plans / "salt-mine.json").read_text("utf-8"))
    out = {"extraction": {n: {"containers": spread(t, c), "sets": list(s)} for n, (t, c, s) in BIG.items()},
           "kings_road": {p["name"]: {"containers": spread(p["loot_tier"], p["loot_tier"] + 2), "sets": list(ROAD[p["name"]])} for p in road["places"]},
           "salt_mine": {r["name"]: {"containers": spread(r["tier"], 2 if r["tier"] < 3 else 3), "sets": ["ore_cart"] if "junction" in r["name"] or "face" in r["name"] else []}
                         for r in mine["rooms"].values()}}
    return out


# Exact spots. ----------------------------------------------------------------------------------------------------------

def room_of(piece_name):
    size = SIZES[piece_name]
    return math.hypot(size[0], size[1]) / 2


def spots(out, big_map=None, shells=()):
    """A spot for every container and set piece: spread round its place, none touching another. `turn` faces it to the
    middle of the place (0: its front looks south). No spot falls where spotcheck.py knows of water, a road, the gorge,
    the map's edge or an abbey wall."""
    from spotcheck import wrong
    plans = HERE.parents[1] / "docs/plan/world-art/expeditions"
    road = json.loads((plans / "kings-road.json").read_text("utf-8"))
    mine = json.loads((plans / "salt-mine.json").read_text("utf-8"))
    where = {"kings_road": {p["name"]: (p["x"], p["z"], 24.0, 60.0, None) for p in road["places"]},
             "salt_mine": {r["name"]: (r["x"], r["z"], 9.0, 14.0, r["level"]) for r in mine["rooms"].values()}}
    if big_map:
        where["extraction"] = {p["name"]: (p["x"], p["y"], min(p["r"] * .7, 90.0), p["r"] * 1.3, None) for p in big_map["places"]}
    rows = []
    for name, places_ in where.items():
        taken = []
        for place, (cx, cy, reach, most, level) in places_.items():
            mine_ = out[name][place]
            wanted = [(s, None) for s in mine_["sets"]] + [(c, TIERS.index(c) + 1) for c, n in mine_["containers"].items() for _ in range(n)]
            wanted.sort(key=lambda w: -room_of(w[0]))
            for k, (what, tier) in enumerate(wanted):
                for go in range(1500):
                    # The richest lie near the middle, the poorest near the rim.
                    a = (k + go * .37) * 2.399963 + len(place)
                    part = .12 + .88 * (1 - (tier or 3) / 6)
                    q = min(most, reach * part * (.6 + .4 * ((k * 7 + go) % 10) / 10) + most * go / 1200)
                    x, y = round(cx + q * math.cos(a), 1), round(cy + q * math.sin(a), 1)
                    if not wrong(name, place, x, y, room_of(what), level, shells) and all(math.dist((x, y), (u, v)) > room_of(what) + r + .8 for u, v, r, l in taken if l == level):
                        break
                else:
                    raise SystemExit(f"{name}: no room for {what} at {place}")
                taken.append((x, y, room_of(what), level))
                row = {"map": name, "place": place, "piece": what, "x": x, "turn": round(math.degrees(math.atan2(cx - x, y - cy))) % 360}
                row["y" if name == "extraction" else "z"] = y
                if tier:
                    row["tier"] = tier
                if level:
                    row["level"] = level
                rows.append(row)
    return rows


if __name__ == "__main__":
    out = places()
    out["sizes"] = {n: SIZES[n] for n in (*TIERS, *SETS)}
    (HERE / "loot_places.json").write_text(json.dumps(out, separators=(",", ":")) + "\n", "utf-8")
    # The big map's place list is not in the repository yet: give its file to get its spots too.
    big = json.loads(Path(sys.argv[1]).read_text("utf-8")) if len(sys.argv) > 1 else None
    from shells import all_shells
    shells = all_shells(big)
    (HERE / "building_shells.json").write_text("[\n" + ",\n".join(json.dumps(r, separators=(",", ":")) for r in shells) + "\n]\n", "utf-8")
    rows = spots(out, big, shells)
    (HERE / "loot_spots.json").write_text("[\n" + ",\n".join(json.dumps(r, separators=(",", ":")) for r in rows) + "\n]\n", "utf-8")
    for name in ("extraction", "kings_road", "salt_mine"):
        print(name, sum(r["map"] == name for r in rows), "spots")
