"""Writes the King's Road and the salt mine as map packs (crates/terrain/PACK.md), the same game data as the abbey:
walls and cover as blocks, chest, guard and lamp spots, and the places entrance, exit, deep_exit, stairs and
stairs_down. `python export.py OUTDIR` (needs numpy and bpy). The road's land has a knee-deep river, trees, upper floors and
hills up to 12 m that stay clear of the road, the buildings and the spots. The mine's three levels lie side by side, as the abbey's crypt does."""
import json
import math
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(ROOT / "world"))
import abbey_blocks  # noqa: E402
import pack  # noqa: E402
import shells  # noqa: E402
import spotcheck  # noqa: E402
from scipy.ndimage import distance_transform_edt  # noqa: E402
import minegalleries  # noqa: E402

SIZE, CELL = 1536, 2
GROUND_AT = 40.0
UP, TALL = 3.0, 6.0                                 # the upper floor, and the walls of a house that has one
ASIDE = {1: 0, 2: 450, 3: -450}                      # how far east each level of the mine lies
KINDS = abbey_blocks.KINDS
TIMBER = {"table", "bench", "bunk", "stairs", "workbench", "trough", "crates", "casks", "counter", "shelves", "stall"}
PLANS = ROOT / "docs/plan/world-art/expeditions"


def rows(name):
    return json.loads((HERE / name).read_text("utf-8"))


def slug(name):
    return name.lower().replace("'", "").replace(" ", "_")


class Out:
    def __init__(self):
        self.blocks, self.spots, self.places = [], [], []

    def box(self, kind, x0, z0, x1, z1, y0, y1):
        if min(x1 - x0, z1 - z0, y1 - y0) > .01:
            self.blocks.append((KINDS.index(kind), [round(v * 1000) for v in (x0, y0 + GROUND_AT, z0, x1, y1 + GROUND_AT, z1)]))

    def thing(self, name, x0, z0, x1, z1, high):
        self.box("timber" if name in TIMBER else "cover", x0, z0, x1, z1, 0, high)

    def spot(self, kind, place, tier, x, z):
        self.spots.append((kind, slug(place), tier, [round(v * 1000) for v in (x, GROUND_AT, z)]))

    def place(self, kind, x, z):
        self.places.append((kind, round(x * 1000), round(z * 1000)))

    def bytes(self):
        data = b"FFBL" + (1).to_bytes(2, "little") + pack.many(map(pack.text, KINDS))
        data += pack.many(bytes([k]) + pack.signed(at) for k, at in self.blocks)
        return data + pack.many(pack.text(k) + pack.text(n) + bytes([t]) + pack.signed(at) for k, n, t, at in self.spots)


def loot(out, map_, at, models=True):
    """Chests where the loot list has containers, cover where it has a set piece, a guard by each rich place."""
    best = {}
    for r in rows("loot_spots.json"):
        if r["map"] != map_:
            continue
        x, z = at(r["place"], r["x"], r["z"])
        if "tier" in r:
            out.spot("chest", r["place"], r["tier"], x, z)
            if r["tier"] >= 3 and r["tier"] > best.get(r["place"], (0,))[0]:
                best[r["place"]] = (r["tier"], x, z)
        elif models:
            from loot import SIZES
            w, d, h = SIZES[r["piece"]]
            a, b = (w, d) if r["turn"] % 180 < 45 or r["turn"] % 180 > 135 else (d, w)
            out.thing(r["piece"], x - a / 2, z - b / 2, x + a / 2, z + b / 2, h)
    return best


def guards(out, best):
    """Two metres beside the richest chest of a place, on whichever side is free."""
    for place, (tier, x, z) in best.items():
        for dx, dz in ((2, 0), (-2, 0), (0, 2), (0, -2)):
            body = (x + dx - .4, z + dz - .4, x + dx + .4, z + dz + .4)
            if not any(at[0] < body[2] * 1000 and at[3] > body[0] * 1000 and at[2] < body[3] * 1000 and at[5] > body[1] * 1000
                       and at[1] < (GROUND_AT + 1.8) * 1000 for _, at in out.blocks):
                out.spot("guard", place, tier, x + dx, z + dz)
                break


def upper_floor(out, r, floors):
    """The stair, the boards at UP round its hole, and what stands up there."""
    cx, cz, turn = floors["stair"]
    ux, uz = round(math.cos(math.radians(turn))), round(math.sin(math.radians(turn)))

    def along(a, b, y0, y1, kind):
        """The part of the stair's strip from a to b metres along the climb, from its middle."""
        xs = sorted((cx + ux * a - abs(uz) * .6, cx + ux * b + abs(uz) * .6))
        zs = sorted((cz + uz * a - abs(ux) * .6, cz + uz * b + abs(ux) * .6))
        if kind is None:
            return xs[0], zs[0], xs[1], zs[1]
        out.box(kind, xs[0], zs[0], xs[1], zs[1], y0, y1)
    # The foot on a whole half metre, so that no step's edge lies where a walking body's edge does, and at least a
    # metre clear of the wall behind it (walls are .6 thick), so that a body can get onto the first step.
    u, at, mid, half = (ux, cx, r["x"], r["w"] / 2) if ux else (uz, cz, r["y"], r["d"] / 2)
    start = max(round((u * at - 1.3) * 2) / 2, math.ceil((u * mid - half + 1.3) * 2) / 2)
    cx, cz = (u * (start + 1.3), cz) if ux else (cx, u * (start + 1.3))
    for k in range(6):                                  # steps of .5 by .5, what a body walks up
        along(-1.3 + .5 * k, -1.3 + .5 * (k + 1), 0, .5 * (k + 1), "stairs")
    x0, z0, x1, z1 = along(-1.8, 1.7, 0, 0, None)         # head room for a body on the lowest steps
    a, b, c, d = r["x"] - r["w"] / 2, r["y"] - r["d"] / 2, r["x"] + r["w"] / 2, r["y"] + r["d"] / 2
    for p in ((a, b, x0, d), (x1, b, c, d), (x0, b, x1, z0), (x0, z1, x1, d)):
        out.box("floor", *p, UP - .2, UP)
    for name, x0, z0, x1, z1, high in floors["upper"]:
        out.box("timber" if name in TIMBER else "cover", x0, z0, x1, z1, UP, UP + min(high, TALL - UP - .2))


def river_line():
    return [(-150, -224), (-125, -90), (-140, 46 * math.sin(-140 / 190)), (-165, 100), (-140, 224)]


def woods(out):
    """Trees where nothing else is: rows of (kind, x and z in cm from the map's south-west corner, turn, size)."""
    rng = np.random.default_rng(7)
    step = 7
    taken = [(at[0] / 1000 - 5, at[2] / 1000 - 5, at[3] / 1000 + 5, at[5] / 1000 + 5) for _, at in out.blocks]
    spots = [(s[3][0] / 1000, s[3][2] / 1000, 5) for s in out.spots] + [(x / 1000, z / 1000, 10) for _, x, z in out.places]
    trees = []
    for gx in range(-620, 620, step):
        for gz in range(-214, 214, step):
            x, z = gx + rng.uniform(1, step - 1), gz + rng.uniform(1, step - 1)
            # woods in drifts: thick here, open there
            if rng.random() > .2 + .25 * math.sin(x / 47) * math.cos(z / 31) or abs(z - 46 * math.sin(x / 190)) < 9:
                continue
            if spotcheck.near_line((x, z), river_line()) < 9 or any(a < x < c and b < z < d for a, b, c, d in taken):
                continue
            if any(math.dist((x, z), (p, q)) < r for p, q, r in spots):
                continue
            kind = [p[0] for p in pack.PROPS].index(("oak", "pine", "birch", "oak", "dead_tree")[int(rng.integers(5))])
            trees.append((kind, round((x + SIZE / 2) * 100), round((z + SIZE / 2) * 100), int(rng.integers(256)), int(rng.integers(120, 190))))
    return np.array(trees, np.int64)


def kings_road():
    plan = json.loads((PLANS / "kings-road.json").read_text("utf-8"))
    out = Out()
    inside = [r for r in rows("interiors.json") if r["map"] == "kings_road"]
    for r in rows("building_shells.json"):
        if r["map"] != "kings_road":
            continue
        floors = next((i for i in inside if i["place"] == r["place"] and "upper" in i and abs(i["stair"][0] - r["x"]) < r["w"] / 2
                       and abs(i["stair"][1] - r["y"]) < r["d"] / 2), None)
        high = TALL if floors else 3.4
        if floors:
            upper_floor(out, r, floors)
        solid, _ = shells.walls(r)
        for x0, z0, x1, z1 in solid:
            out.box("wall", x0, z0, x1, z1, 0, high)
        out.box("roof", r["x"] - r["w"] / 2 - .4, r["y"] - r["d"] / 2 - .4, r["x"] + r["w"] / 2 + .4, r["y"] + r["d"] / 2 + .4, high, high + .3)
        for side in r["doors"]:
            dx, dz = minegalleries.STEP[side]
            out.spot("lamp", r["place"], 1, r["x"] + dx * (r["w"] / 2 - .6), r["y"] + dz * (r["d"] / 2 - .6))
    for r in inside:
        for name, x0, z0, x1, z1, high in r["cover"]:
            if name != "stairs":                    # the stair is built by upper_floor
                out.thing(name, x0, z0, x1, z1, high)
    best = loot(out, "kings_road", lambda place, x, z: (x, z))
    guards(out, best)
    for p in plan["starts"]:
        out.place("entrance", p["x"], p["z"])
    for p in plan["possible_exits"]:
        out.place("exit", p["x"], p["z"])
    for p in plan["places"]:
        out.place(slug(p["name"]), p["x"], p["z"])
    road = [(x, 46 * math.sin(x / 190)) for x in range(-618, 619, 6)]
    return out, road


def salt_mine(models=True, surface=False):
    mine = minegalleries.PLAN
    out, dug = Out(), rows("mine_galleries.json")
    level_of = {r["name"]: r["level"] for r in mine["rooms"].values()}
    for level, runs in dug["walls"].items():
        for x0, z0, x1, z1 in runs:
            out.box("stone", x0 + ASIDE[int(level)], z0, x1 + ASIDE[int(level)], z1, 0, 4.0)
    cells = minegalleries.dig()[0]
    for level, open_ in cells.items():                    # the galleries' ceiling, in as few boxes as rows allow
        left = {c for c in open_ if not minegalleries.inside(c, level, 0)}
        while left:
            x, z = min(left, key=lambda c: (c[1], c[0]))
            w = 1
            while (x + w, z) in left:
                w += 1
            d = 1
            while all((x + i, z + d) in left for i in range(w)):
                d += 1
            left -= {(x + i, z + j) for i in range(w) for j in range(d)}
            out.box("roof", x + ASIDE[level], z, x + w + ASIDE[level], z + d, 3.6, 4.0)
    for s in shells.mine_rooms():
        east = ASIDE[s["level"]]
        solid, _ = shells.walls(s)
        high = 13.0 if s["place"] == "Winding hall" else 6.6
        for x0, z0, x1, z1 in solid:
            out.box("stone", x0 + east, z0, x1 + east, z1, 0, high)
        out.box("roof", s["x"] - 11 + east, s["y"] - 11, s["x"] + 11 + east, s["y"] + 11, high, high + .6)
        for sx in (-6, 6):
            out.spot("lamp", s["place"], 1, s["x"] + sx + east, s["y"] + sx)
    for r in rows("mine_cover.json"):
        for name, x0, z0, x1, z1, high in r["cover"]:
            if name != "cage":                            # one steps into it
                out.thing(name, x0 + ASIDE[r["level"]], z0, x1 + ASIDE[r["level"]], z1, high)
    best = loot(out, "salt_mine", lambda place, x, z: (x + ASIDE[level_of[place]], z), models)
    guards(out, best)
    for e in dug["exits"]:
        x, z = e["x"] + ASIDE[e["level"]], e["y"]
        if e["kind"] == "cage":
            out.place("deep_exit", x, z)
        else:                                             # one comes and goes by the same adits
            dx, dz = minegalleries.STEP[e["way"]]
            # With surface stairs the exit is at the chamber end of the
            # 18 m adit, beyond the reach of a player using the stairs.
            if surface:
                out.place("adit", x - 2 * dx, z - 2 * dz)
                out.place("exit", x - 16 * dx, z - 16 * dz)
            else:
                out.place("entrance", x - 3 * dx, z - 3 * dz)
                out.place("exit", x - 1.5 * dx, z - 1.5 * dz)
    for c in dug["connectors"]:
        upper, lower = c["levels"]
        out.place("stairs", c["x"] + ASIDE[upper], c["y"])
        out.place("stairs_down", c["x2"] + ASIDE[lower], c["y2"])
    for level in (3, 2):                                  # the deep level fills with water first
        rooms = [r for r in mine["rooms"].values() if r["level"] == level]
        for kind, end, more in (("flood_from", min, -27), ("flood_to", max, 27)):
            out.place(kind, end(r["x"] for r in rooms) + more + ASIDE[level], end(r["z"] for r in rooms) + more)
    for r in mine["rooms"].values():
        out.place(slug(r["name"]), r["x"] + ASIDE[r["level"]], r["z"])
    return out, []


def hills(x, z, far, out, road):
    """Metres of hill at every point: none by the road, the river, a building or a spot, then rising over 30 m."""
    free = far > 12
    for _, at in out.blocks:
        free &= ~((x > at[0] / 1000 - 4) & (x < at[3] / 1000 + 4) & (z > at[2] / 1000 - 4) & (z < at[5] / 1000 + 4))
    points = [(s[3][0] / 1000, s[3][2] / 1000, 6) for s in out.spots] + [(a / 1000, b / 1000, 10) for _, a, b in out.places]
    for a, b, r in points + [(a, b, 10) for a, b in road]:
        free[(x - a) ** 2 + (z - b) ** 2 < r * r] = False
    rise = np.clip(distance_transform_edt(free) * CELL / 30, 0, 1)
    shape = .7 + .6 * np.sin(x / 53 + 1.1) * np.sin(z / 37 + .4) + .4 * np.sin(x / 23) * np.sin(z / 29)
    return (7 * rise * np.maximum(shape, 0)).astype(np.float32)


def land(name, out, road):
    props = np.zeros((0, 5), np.int64)
    n = SIZE // CELL
    axis = np.arange(n, dtype=np.float32) * CELL - SIZE / 2
    x, z = axis[None, :], axis[:, None]
    h = np.full((n, n), GROUND_AT, np.float32)
    ground = np.full((n, n), pack.GROUNDS.index("pale_rock" if name == "salt_mine" else "grass"), np.uint8)
    water = np.full((n // 4, n // 4), pack.DRY, np.int32)
    if name == "kings_road":                              # cliffs all round, the road, and a river knee deep
        over = np.maximum(np.maximum(np.abs(x) - 630, np.abs(z) - 222), 0)
        h = h + np.minimum(over * 2.5, 30 + 8 * np.sin(x / 37) * np.sin(z / 29) + 5 * np.sin(x / 13 + z / 17))   # a ragged crest
        ground[over > 2] = pack.GROUNDS.index("rock")
        far = np.full((n, n), 1e9, np.float32)         # metres from the river's middle
        for (ax, az), (bx, bz) in zip(river_line(), river_line()[1:]):
            dx, dz = bx - ax, bz - az
            t = np.clip(((x - ax) * dx + (z - az) * dz) / (dx * dx + dz * dz), 0, 1)
            far = np.minimum(far, np.hypot(x - ax - t * dx, z - az - t * dz))
        bank = np.clip((far - 4) / 6, 0, 1)
        h = np.where(over == 0, h - .6 * (1 - bank), h)
        h += hills(x, z, far, out, road) * (over == 0)
        water = np.where((far[::4, ::4] < 16) & (over[::4, ::4] == 0), round((GROUND_AT - .1) * 100), pack.DRY).astype(np.int32)
        ground[(far < 5) & (over == 0)] = pack.GROUNDS.index("bed")
        props = woods(out)
        for tree in props:
            i, j = int(tree[2] // 100 // CELL), int(tree[1] // 100 // CELL)
            ground[i - 2:i + 3, j - 2:j + 3] = pack.GROUNDS.index("forest")
        for a, b in road:
            ground[(z - b) ** 2 + (x - a) ** 2 < 16] = pack.GROUNDS.index("road")
    head = {"regions": ["greatwood"], "resources": [], "site_kinds": ["expedition"],
            "sites": [(name, 0, 1, 0, 0, 700)], "starts": [0], "deposits": [], "places": out.places,
            "roads": [[(round(a * 1000), round(b * 1000)) for a, b in road]] if road else []}
    data = pack.write(head, np.round(h * 100).astype(np.int32), ground, np.ones((n // 8, n // 8), np.uint8), water, props)
    return data + out.bytes()


if __name__ == "__main__":
    target = Path(sys.argv[1])
    target.mkdir(parents=True, exist_ok=True)
    for name, make in (("kings_road", kings_road), ("salt_mine", salt_mine)):
        out, road = make()
        (target / f"{name}.ffmap").write_bytes(land(name, out, road))
        (target / f"{name}.ffblocks").write_bytes(out.bytes())
        kinds = {}
        for k, *_ in out.places:
            kinds[k] = kinds.get(k, 0) + 1
        print(name, len(out.blocks), "blocks", len(out.spots), "spots,", {k: kinds[k] for k in ("entrance", "exit", "deep_exit", "stairs", "stairs_down") if k in kinds})
